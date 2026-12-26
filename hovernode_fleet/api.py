"""A small JSON face on the fleet program, for the MCP server on the workstation (faces/fleet_mcp.py).

Every route answers {"ok": bool, "text": str}: short texts in the page's words (hovernode_fleet/report.py), never a
raw node line. Reads, plus Identify. Nothing here can move a wheel, also not with --drive: the only thing it can send a node is `identify`
(flash the LED for 10 s), and with --read-only not even that.

  GET  /api/fleet/info                     {"read_only": bool, "ifaces": [5, 7], ...}
  GET  /api/fleet/status
  GET  /api/fleet/events?node=LF&n=20
  GET  /api/fleet/transmitter
  GET  /api/fleet/pi_health
  GET  /api/fleet/usb_ports
  GET  /api/fleet/recordings               the list; ?name=... a summary of one
  GET  /api/fleet/recordings/<name>        the file itself
  POST /api/fleet/identify?node=LF         (refused with --read-only)
"""
from __future__ import annotations

import subprocess
import time

from . import report, usbview
from .fleet import Fleet
from .protocol import IFACE_WORDS, SUPPORTED_IFACES
from .recorder import RecordError

STARTED = time.time()
IDENTIFY_WAIT_S = 2.0      # how long to wait for the node's own reply before answering


def read_health() -> dict:
    """The Pi's power, temperature and memory, and this program's uptime and memory. Fields are None off a Pi."""
    h = {"program_up_s": time.time() - STARTED,
         "program_started": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(STARTED))}
    try:
        out = subprocess.run(["vcgencmd", "get_throttled"], capture_output=True, text=True, timeout=3)
        h["throttled"] = int(out.stdout.strip().split("=")[1], 16)
    except Exception as e:  # noqa: BLE001  (not a Pi, or no access to /dev/vcio)
        h["throttled"], h["throttled_error"] = None, f"{type(e).__name__}"
    try:
        with open("/sys/class/thermal/thermal_zone0/temp") as f:
            h["temp_c"] = int(f.read().strip()) / 1000
    except OSError:
        h["temp_c"] = None
    try:
        mi = {}
        with open("/proc/meminfo") as f:
            for ln in f:
                k, v = ln.split(":", 1)
                mi[k] = int(v.split()[0]) / 1024
        h["mem_available_mb"], h["mem_total_mb"] = mi.get("MemAvailable"), mi.get("MemTotal")
    except OSError:
        h["mem_available_mb"] = None
    try:
        with open("/proc/uptime") as f:
            h["system_up_s"] = float(f.read().split()[0])
        with open("/proc/loadavg") as f:
            h["load"] = " ".join(f.read().split()[:3])
    except OSError:
        h["system_up_s"] = None
    try:
        with open("/proc/self/status") as f:
            for ln in f:
                if ln.startswith("VmRSS:"):
                    h["program_rss_mb"] = int(ln.split()[1]) / 1024
    except OSError:
        h["program_rss_mb"] = None
    return h


# ------------------------------------------------------------------------- handlers (plain functions, tested)
def info(fleet: Fleet) -> dict:
    drive = ("brain drive off" if not fleet.drive else
             f"BRAIN DRIVE ON for {len(fleet.drive.chips)} chip(s), limit {fleet.drive.limit:.2f} turns/s (page only)")
    return {"ok": True, "read_only": fleet.read_only, "ifaces": list(SUPPORTED_IFACES), "nodes": len(fleet.nodes),
            "drive": bool(fleet.drive),
            "text": f"fleet program: {len(fleet.nodes)} node(s) seen, interface {IFACE_WORDS}, "
                    f"{'read-only' if fleet.read_only else 'configure on (page only)'}, {drive}"}


def status(fleet: Fleet) -> dict:
    return {"ok": True, "text": report.fleet_status(fleet.snapshot(), time.time(), fleet.read_only)}


def events(fleet: Fleet, node: str, n: int = 20) -> dict:
    try:
        return {"ok": True, "text": report.node_events(fleet.snapshot(), node, n)}
    except report.NotFound as e:
        return {"ok": False, "text": str(e)}


def transmitter(fleet: Fleet) -> dict:
    return {"ok": True, "text": report.transmitter_text(fleet.snapshot())}


def pi_health(fleet: Fleet) -> dict:
    return {"ok": True, "text": report.pi_health_text(read_health())}


def usb_ports(fleet: Fleet, look=usbview.look) -> dict:
    if not fleet.port_names:
        return {"ok": False, "text": "no port layout loaded (config/ports.json)"}
    return {"ok": True, "text": report.usb_ports_text(look(fleet.port_names), fleet.snapshot(), fleet.port_names,
                                                      time.time())}


def recordings(fleet: Fleet, name: str = "") -> dict:
    if fleet.recorder is None:
        return {"ok": False, "text": "this program was started with no folder for recordings"}
    try:
        if name:
            return {"ok": True, "text": report.recording_text(fleet.recorder.summary(name))}
        return {"ok": True, "text": report.recordings_text(fleet.recorder.items())}
    except (RecordError, OSError, ValueError, KeyError) as e:
        return {"ok": False, "text": f"{e}"}


def identify(fleet: Fleet, node: str, wait_s: float = IDENTIFY_WAIT_S, sleep=time.sleep) -> dict:
    if fleet.read_only:
        return {"ok": False, "text": "refused: the fleet program was started with --read-only (no Identify)"}
    try:
        n = report.resolve(fleet.snapshot(), node)
    except report.NotFound as e:
        return {"ok": False, "text": str(e)}
    who = f"{report.label(n)} ({n['chip']})"
    t0 = time.time()
    try:
        fleet.identify(n["chip"])
    except LookupError:
        return {"ok": False, "text": f"refused: {who} is not attached"}
    except PermissionError as e:
        return {"ok": False, "text": f"refused: {e}"}
    reply = None
    t_end = time.monotonic() + wait_s
    while time.monotonic() < t_end:
        st = fleet.nodes.get(n["chip"])
        lr = st.last_reply if st else None
        if lr and lr[0] >= t0 and "identify" in lr[1]:
            reply = lr[1]
            break
        sleep(0.05)
    if reply:
        return {"ok": True, "text": f"Identify sent to {who}. The node replied: {reply}"}
    return {"ok": True, "text": f"Identify sent to {who}. No reply within {wait_s:g} s yet; "
                                f"node_events for {report.label(n)} will show it."}


# ------------------------------------------------------------------------------------- routes on NiceGUI's app
def register(app, fleet: Fleet) -> None:
    from fastapi.responses import FileResponse, JSONResponse

    def answer(d: dict) -> JSONResponse:
        return JSONResponse(d, status_code=200 if d.get("ok") else 400)

    @app.get("/api/fleet/info")
    def _info():
        return answer(info(fleet))

    @app.get("/api/fleet/status")
    def _status():
        return answer(status(fleet))

    @app.get("/api/fleet/events")
    def _events(node: str = "", n: int = 20):
        return answer(events(fleet, node, n))

    @app.get("/api/fleet/transmitter")
    def _transmitter():
        return answer(transmitter(fleet))

    @app.get("/api/fleet/pi_health")
    def _pi_health():
        return answer(pi_health(fleet))

    @app.get("/api/fleet/usb_ports")
    def _usb_ports():
        return answer(usb_ports(fleet))

    @app.get("/api/fleet/recordings")
    def _recordings(name: str = ""):
        return answer(recordings(fleet, name))

    @app.get("/api/fleet/recordings/{name}")
    def _recording_file(name: str):
        try:
            if fleet.recorder is None:
                raise RecordError("no recordings here")
            path = fleet.recorder.path(name)
            if fleet.recorder.running(name):
                raise RecordError("still being recorded: stop it first")
        except RecordError as e:
            return answer({"ok": False, "text": str(e)})
        return FileResponse(path, media_type="application/x-ndjson", filename=name)

    if not fleet.read_only:
        @app.post("/api/fleet/identify")
        def _identify(node: str = ""):
            return answer(identify(fleet, node))

