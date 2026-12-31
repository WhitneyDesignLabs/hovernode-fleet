"""A small JSON face on the fleet program, for the MCP server on the workstation (faces/fleet_mcp.py).

Every route answers {"ok": bool, "text": str}: short texts in the page's words (hovernode_fleet/report.py), never a
raw node line. Reads, plus Identify (not with --read-only), plus the bounded moves of Task 12: a distance or an angle and a
speed, each under config/moves.json, through moves.Moves.start as the page's own. A move is refused unless drive mode and the
switch "chat may ask" are both on: two switches on the page, off at every start. No route can turn them on, and there is none that
takes a raw line, a duty, a speed for one wheel, or anything without a limit.

  GET  /api/fleet/info                     {"read_only": bool, "ifaces": [5, 7, 9], ...}
  GET  /api/fleet/status
  GET  /api/fleet/events?node=LF&n=20
  GET  /api/fleet/transmitter
  GET  /api/fleet/pi_health
  GET  /api/fleet/usb_ports
  GET  /api/fleet/recordings               the list; ?name=... a summary of one
  GET  /api/fleet/recordings/<name>        the file itself
  POST /api/fleet/identify?node=LF         (refused with --read-only)
  GET  /api/fleet/facts                    numbers for a bench program (bench/): counts, chip clocks, stop records, how moves ended
  GET  /api/fleet/heading                  the heading from the phone, for the view from above; nothing steers by it
  GET  /api/fleet/sonar                    the six distances, the stop rule, and what the obstacle stop last did
  GET  /api/fleet/move                     limits, whether chat may ask, what runs, the last moves
  POST /api/fleet/move/straight?distance_m=0.3&speed=0.2     (in drive mode only, as the two below)
  POST /api/fleet/move/pivot?angle_deg=90&speed=0.2
  POST /api/fleet/move/route               body {"moves": [{"distance_m": 0.5, "speed": 0.2}, {"angle_deg": 90, "speed": 0.2}]}
  POST /api/fleet/move/stop                always taken, whatever the switch says; ends a whole route
The three that start something need the header X-Fleet-Face: a web page of another site cannot send it, so it cannot ask for a move
through a browser that is open on the LAN.
"""
from __future__ import annotations

import contextlib
import math
import os
import subprocess
import time

from starlette.requests import Request

from . import report, sonar, usbview
from .drive import CHAT, DriveRefused, switch_on
from .fleet import Fleet
from .moves import closed_words, parse_route
from .words import fault_mark
from .protocol import IFACE_WORDS, SUPPORTED_IFACES
from .recorder import RecordError

STARTED = time.time()
FACE_HEADER = "X-Fleet-Face"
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
    drive = ("drive mode off" if not fleet.drive else
             f"DRIVE MODE ON for {len(fleet.drive.chips)} chip(s), limit {fleet.drive.limit:.2f} turns/s; chat may ask for "
             f"bounded moves: {'YES' if fleet.moves and any(fleet.moves.chat_may.values()) else 'no'}")
    return {"ok": True, "read_only": fleet.read_only, "ifaces": list(SUPPORTED_IFACES), "nodes": len(fleet.nodes),
            "drive": bool(fleet.drive), "moves": fleet.moves is not None,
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


def facts(fleet: Fleet) -> dict:
    """What a bench program measures from, as numbers; nothing is sent. Times are the Pi's monotonic clock, which a restart of
    this program does not change; `start_at` + a stop's ms/1000 is that stop on the same clock, by the chip's own record."""
    now, nodes, m = fleet.clock(), {}, fleet.all_moves
    for chip, st in list(fleet.nodes.items()):
        link = fleet.links.get(chip)
        with link.lock if link else contextlib.nullcontext():
            mo, sp = st.motion(now, 5.0), st.speed(now)
            last_v = next((t for t, c in reversed(link.sent[-60:]) if c.startswith("v ")), None) if link else None
            nodes[st.position or chip] = {
                "chip": chip, "port": st.port, "connected": st.connected, "attached_at": st.attached_at, "cpr": st.cpr,
                "factor": st.machine_factor(), "fw": st.fw, "iface": st.iface, "iface_ok": st.iface_ok, "boot": st.boot, "rst": st.rst,
                "start_at": st.start_at, "restarts": st.restarts, "pos": mo and mo[0], "pos_at": mo and mo[3],
                "speed": sp["machine"], "target": sp["target_machine"], "rest": st.at_rest(now), "enable": st.en, "armed": st.arm,
                "src": st.src, "handover": switch_on(st) if st.c_fresh(now) else None, "handover_at_attach": st.handover_at_attach,
                "flt": st.flt, "stop": st.stop, "stops": st.stops, "stop_list": st.stop_list, "stop_total": st.stop_total,
                "last_fault": st.last_fault, "faults": st.faults, "tries": st.tries, "own_stops": list(st.own_stops), "own_count": st.own_count,
                "last_v_at": last_v, "driven": bool(link and link.drive)}
    out = {"ok": True, "pid": os.getpid(), "now": now, "wall": time.time(), "drive_on": fleet.drive_on, "nodes": nodes, "machines": {}}
    for machine, g in (m.geometries if m else {}).items():
        mv, rt = m.running.get(machine), m.routes.get(machine)
        out["machines"][machine] = {
            "circumference_m": g.circumference_m, "chat_may": m.chat_may[machine], "refusal": m.refusal(machine, now),
            "running": mv and mv.number, "begun": bool(mv and mv.begun is not None), "route": rt and rt.number,
            "history": m.history[machine], "routes": m.route_history[machine]}
    return out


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


def distances(fleet: Fleet) -> dict:
    s, g = fleet.sonar, fleet.guard
    if s is None:
        return {"ok": False, "text": "no distance sensors are set up (config/sonar.json)"}
    v = s.view(fleet.clock())
    seen = "; ".join(f"{n} {sonar.place_words(i, v)}" for i, n in enumerate(sonar.NAMES))
    mv = fleet.all_moves.running.get(g.machine)
    v |= {"near_mm": g.near_mm, "least_mm": g.least_mm, "near_by": g.who, "cap": mv.cap if mv is not None and mv.cap < math.inf else None,
          "places": {sonar.NAMES[i]: p for i, p in g.places}, "shut": sorted(fleet.all_moves.closed[g.machine])}
    return {"ok": True, **v, "text": ("STAND-IN VALUES, no sensor is attached: " if s.standin else "") + seen + ". " + sonar.rule_words(g) +
            "".join(f" CLOSED: {closed_words(*x)}." for x in fleet.all_moves.closed[g.machine].items()) + " " + sonar.last_words(fleet.all_moves.last_obstacle[g.machine])}


def heading_view(fleet: Fleet) -> dict:
    """The phone's heading for the view from above: since the running recording began, or with none running since Start on the phone."""
    if fleet.heading is None:
        return {"ok": False, "text": "no heading from a phone is set up (config/heading.json)"}
    h = fleet.heading.at(fleet.clock())
    recorded = ((fleet.recorder and fleet.recorder.state()) or {}).get("degrees")
    deg, since = (recorded, "the recording began") if recorded is not None else (h["since_start"], "Start")
    text = f"{abs(deg):.0f} degrees to the {'left' if deg >= 0 else 'right'} since {since}" if h["known"] else "HEADING UNKNOWN"
    return {"ok": True, "known": h["known"], "degrees": round(deg, 1) if h["known"] else None, "since": since, "rate": h["rate"] and round(h["rate"], 1),
            "age_ms": h["age"] and round(h["age"]), "gaps": h["gaps"], "clock_good_to_ms": h["good_to_ms"], "text": text + ". Recorded and shown only, nothing steers by it"}


NO_MOVES = "drive mode is off, so no move can be asked for (only Scott turns it on, with the switch on the page)"


def move_status(fleet: Fleet) -> dict:
    if fleet.moves is None:
        faults = [t for n in fleet.snapshot() if (t := fault_mark(n))]
        last = fleet.all_moves and [report.moves_text(fleet.all_moves.view(m)) for m in fleet.all_moves.geometries
                                    if fleet.all_moves.history[m]]            # how the last ones ended is still there to read
        return {"ok": True, "text": "\n\n".join([f"No moves: {NO_MOVES}.", *(f"FAULT: {t}" for t in faults if not last), *(last or [])])}
    return {"ok": True, "text": "\n\n".join(report.moves_text(fleet.moves.view(m)) for m in fleet.moves.geometries)}


def move(fleet: Fleet, kind: str, amount: float, speed: float) -> dict:
    """A move asked for by chat: the same function and the same checks as the page's."""
    if fleet.moves is None:
        return {"ok": False, "text": NO_MOVES}
    try:
        d = fleet.moves.start(kind, amount, speed, CHAT, CHAT)
    except DriveRefused as e:
        return {"ok": False, "text": f"refused, nothing was sent: {e}"}
    return {"ok": True, "text": f"Move {d['number']} started: {d['ask']}, about {d['seconds']:.0f} s. It ends by itself; "
                                f"move_status says how it ended, move_stop ends it now."}


def move_route(fleet: Fleet, moves) -> dict:
    """A route asked for by chat: the same function and the same checks as the page's."""
    if fleet.moves is None:
        return {"ok": False, "text": NO_MOVES}
    try:
        d = fleet.moves.start_route(parse_route(moves), CHAT, CHAT)
    except DriveRefused as e:
        return {"ok": False, "text": f"refused, nothing was sent: {e}"}
    return {"ok": True, "text": f"Route {d['number']} started: {d['ask']}, about {d['seconds']:.0f} s. It ends by itself, at the "
                                f"first move that does not end done; move_status says where it is, move_stop ends all of it now."}


def move_stop(fleet: Fleet) -> dict:
    if fleet.moves is None:
        return {"ok": False, "text": f"{NO_MOVES}; nothing is being driven from here"}
    try:
        return {"ok": True, "text": fleet.moves.stop(CHAT)}
    except DriveRefused as e:
        return {"ok": False, "text": f"STOP NOT SENT: {e}"}


# ------------------------------------------------------------------------------------- routes on NiceGUI's app
def register(app, fleet: Fleet) -> None:
    from fastapi import Body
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

    @app.get("/api/fleet/facts")
    def _facts():
        return answer(facts(fleet))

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

    @app.get("/api/fleet/heading")
    def _heading():
        return answer(heading_view(fleet))

    @app.get("/api/fleet/sonar")
    def _sonar():
        return answer(distances(fleet))

    @app.get("/api/fleet/move")
    def _move_status():
        return answer(move_status(fleet))

    @app.get("/api/fleet/move/trace")
    def _move_trace():
        """The last moves in numbers: each wheel ten times a second (Task 14)."""
        return answer({"ok": True, "rows": ["s since the start", "mm done, + the way asked", "turns/s", "turns/s told", "push %"],
                       "moves": fleet.all_moves.traces if fleet.all_moves else {}})

    if fleet.all_moves is not None:           # there in drive mode or not: with it off they say so and nothing is sent
        def faced(request: Request, do) -> JSONResponse:
            if not request.headers.get(FACE_HEADER):
                return answer({"ok": False, "text": f"refused: a move is asked for with the header {FACE_HEADER}"})
            return answer(do())

        @app.post("/api/fleet/move/straight")
        def _straight(request: Request, distance_m: float, speed: float):
            return faced(request, lambda: move(fleet, "straight", distance_m, speed))

        @app.post("/api/fleet/move/pivot")
        def _pivot(request: Request, angle_deg: float, speed: float):
            return faced(request, lambda: move(fleet, "pivot", angle_deg, speed))

        @app.post("/api/fleet/move/route")
        def _route(request: Request, body=Body(None)):
            only = isinstance(body, dict) and set(body) == {"moves"}
            return faced(request, lambda: move_route(fleet, body["moves"] if only else None))

        @app.post("/api/fleet/move/stop")
        def _move_stop():                       # no header asked: a stop is never turned away
            return answer(move_stop(fleet))

    if not fleet.read_only:
        @app.post("/api/fleet/identify")
        def _identify(node: str = ""):
            return answer(identify(fleet, node))

