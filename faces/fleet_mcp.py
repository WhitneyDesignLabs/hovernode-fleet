"""fleet_mcp.py -- stdio MCP server "hovernode-fleet": chat reads the HoverNode fleet directly (fleet Task 6).

A face of the fleet program, never a door into a node. It runs on the workstation, started by the Claude desktop
app, and asks the fleet program on the Pi (hovernode-fleet.service, port 8080) over the LAN for short texts in the
page's words (hovernode_fleet/api.py). Built like Scott's other local servers (CNC-fusion-bridge x1_mcp.py): one
file, the official MCP Python SDK (mcp >= 2, MCPServer), stdio, every call logged.

Rules enforced HERE and on the Pi, not in the chat:
  - NO TOOL CAN MOVE A WHEEL. There is no tool that takes a raw line, a speed, a mode or a setting. The only thing
    any tool can make a node do is flash its LED white for 10 s (identify).
  - no configure tools: name, machine, position and save stay on the page, where a person confirms.
  - --read-only (here, or on the fleet program) removes identify.
  - every tool call is logged to faces/logs/fleet_mcp.log. Nothing is ever printed to stdout (it is the MCP channel).

    python faces/fleet_mcp.py [--url http://fleet-brain.local:8080] [--read-only]
"""
from __future__ import annotations

import inspect
import json
import os
import socket
import sys
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOGDIR = HERE / "logs"
LOGFILE = LOGDIR / "fleet_mcp.log"
DEFAULT_URL = "http://fleet-brain.local:8080"     # the name follows the Pi: Ethernet or Wi-Fi, whatever DHCP gives
TIMEOUT_S = 6.0
LOOKUP_AGAIN_S = 1.2


def _arg(name: str, default=None):
    if name in sys.argv:
        i = sys.argv.index(name)
        return sys.argv[i + 1] if i + 1 < len(sys.argv) else default
    return default


URL = (_arg("--url") or os.environ.get("HOVERNODE_FLEET_URL") or DEFAULT_URL).rstrip("/")
READ_ONLY_HERE = "--read-only" in sys.argv

INSTRUCTIONS = (
    "HoverNode fleet (skid4 robot, Scott's wheel nodes on the Pi 'fleet-brain'). Read-only views of the fleet program "
    "that runs on the Pi, in the same words as its web page (http://fleet-brain.local:8080): fleet_status for every node, "
    "node_events for one node's recent events, transmitter for the radio as the nodes see it, pi_health for the Pi's "
    "power and the program's memory, usb_ports for what the Pi's USB sees in each wheel's port (use it when a chip "
    "is plugged in but not on the page), recordings for the drives recorded on the page (a list, or a summary of one). If a "
    "wheel is marked 'pushed but no counts', tell Scott plainly: enable OFF before anyone lifts the robot or reaches near "
    "that wheel. If a HANG is marked, tell Scott to tell the node side. identify flashes one node's LED white for 10 s so "
    "Scott can see which board it "
    "is. NO TOOL HERE CAN MOVE A WHEEL, change a setting or send a raw line. Names, machine, position and saving stay "
    "on the page. Speeds use the machine sign (+ is forward for the machine). 'link ok' means radio frames are "
    "changing, not that someone is driving. If pi_health shows under-voltage, tell Scott plainly.")

try:
    from mcp.server.mcpserver import MCPServer          # mcp >= 2 (as x1_mcp.py)
    server = MCPServer(name="hovernode-fleet", instructions=INSTRUCTIONS)
except ImportError:                                       # the repo's test venv has no MCP SDK: tools stay callable
    class _NoServer:
        def tool(self):
            return lambda fn: fn

        def run(self, *_):
            sys.exit("the MCP Python SDK is not installed for this Python (pip install mcp)")
    server = _NoServer()


def _log(text: str) -> None:
    try:
        LOGDIR.mkdir(exist_ok=True)
        with open(LOGFILE, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S.%f}"[:-3] + " " + text.replace("\n", "\n    ") + "\n")
    except OSError:
        pass


def _open(req, timeout: float):
    """urlopen, asked once more when only the name lookup failed. The Pi does not repeat its answer to a .local lookup
    within a second (Task 11: every second of two quick lookups failed). Nothing was sent, so asking again is safe."""
    try:
        return urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.URLError as e:
        if not isinstance(e.reason, socket.gaierror):
            raise
    time.sleep(LOOKUP_AGAIN_S)
    return urllib.request.urlopen(req, timeout=timeout)


def fetch(path: str, method: str = "GET", query: dict | None = None, timeout: float = TIMEOUT_S) -> dict:
    """One request to the fleet program. Returns its {"ok", "text"} answer, or an error text."""
    url = URL + path + ("?" + urllib.parse.urlencode(query) if query else "")
    req = urllib.request.Request(url, method=method, data=b"" if method == "POST" else None)
    try:
        with _open(req, timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode("utf-8"))
        except Exception:  # noqa: BLE001
            return {"ok": False, "text": f"the fleet program answered HTTP {e.code} for {path}"}
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return {"ok": False, "text": f"cannot reach the fleet program at {URL} ({e}). Is the Pi up and "
                                     f"hovernode-fleet.service running?"}


def logged(fn):
    """Log every tool call and its (abridged) result; never let an exception escape as a crash."""
    def wrapper(*a, **k):
        _log(f"CALL {fn.__name__} {a if a else ''}{k if k else ''}")
        try:
            out = fn(*a, **k)
        except Exception as e:  # noqa: BLE001
            out = f"ERROR in {fn.__name__}: {type(e).__name__}: {e}"
            _log(traceback.format_exc())
        _log(f"RESULT {fn.__name__}: {out[:1200]}")
        return out
    wrapper.__name__, wrapper.__doc__ = fn.__name__, fn.__doc__
    wrapper.__annotations__ = getattr(fn, "__annotations__", {})
    wrapper.__signature__ = inspect.signature(fn)
    return wrapper


def _text(d: dict) -> str:
    return d.get("text", "") if d.get("ok", False) else "NOT DONE: " + d.get("text", "(no answer)")


@server.tool()
@logged
def fleet_status() -> str:
    """Read-only. Every node the fleet program knows: position, name, chip id, firmware and interface, mode, who
    is commanding, speed and target (machine sign), duty, brake, fault, last stop with its age, radio link, drive
    (enable, armed, phase), speed limit (locked or unlocked), live/stale/disconnected, line counters, and the Pi
    USB port it is in. In the page's words. Cannot move a wheel or change anything."""
    return _text(fetch("/api/fleet/status"))


@server.tool()
@logged
def node_events(node: str, n: int = 20) -> str:
    """Read-only. The last n events (1..50) of one node, oldest first, then the last 16 stops kept in the chip itself
    (firmware v2.14a and later): attached, detached, restarted, identity, stops, faults, mode, brake, who is commanding, radio link, dropped lines, and anything sent to it and its
    replies. node = position (LF), name, chip id, or the chip id's last four hex digits (BD30). Cannot move a
    wheel or change anything."""
    return _text(fetch("/api/fleet/events", query={"node": node, "n": n}))


@server.tool()
@logged
def transmitter() -> str:
    """Read-only. The machine's radio transmitter as its nodes see it (from their C lines; radio mode only):
    throttle, steering, enable, speed range, manual/brain and brake by name from each node's own channel settings,
    the other channels in us, signal strength, the link word per node, and any disagreement between nodes.
    Cannot move a wheel or change anything."""
    return _text(fetch("/api/fleet/transmitter"))


@server.tool()
@logged
def pi_health() -> str:
    """Read-only. The Pi brain's power state (vcgencmd get_throttled, in words: under-voltage now or since boot),
    temperature, free memory, uptime, and the fleet program's uptime and memory. Cannot move a wheel or change
    anything."""
    return _text(fetch("/api/fleet/pi_health"))


@server.tool()
@logged
def usb_ports() -> str:
    """Read-only. For each of Scott's four Pi USB ports (LF, LR, RF, RR): what Linux sees there (nothing, an
    Espressif chip with its id and serial port, something else), what the USB hub itself reports (connected, and
    any change Linux has not taken), and whether the fleet program has the chip attached, with the last attach
    error. Also any Espressif chip outside the four ports, and the USB host controller's timeouts since boot.
    Use it when a chip is plugged in but not on the page. Cannot move a wheel or change anything."""
    return _text(fetch("/api/fleet/usb_ports"))


@server.tool()
@logged
def recordings(name: str = "") -> str:
    """Read-only. Drives recorded on the Pi. With no name: every recording with its length and size, newest first. With a
    name from that list: a summary of that one: duration, top speed per wheel (machine sign), stops with their times,
    any dead-encoder mark, line counts and the longest gap. Recording is started and stopped on the page, not here.
    Cannot move a wheel or change anything."""
    return _text(fetch("/api/fleet/recordings", query={"name": name} if name else None, timeout=60.0))


@logged
def identify(node: str) -> str:
    """Flash one node's LED white for 10 s, so Scott can see which board it is. Nothing else: it cannot move a
    wheel, change a setting or save anything. node = position (LF), name, chip id, or the chip id's last four hex
    digits. Refused when the fleet program runs with --read-only."""
    return _text(fetch("/api/fleet/identify", method="POST", query={"node": node}))


def service_read_only() -> bool | None:
    d = fetch("/api/fleet/info")
    return d.get("read_only") if d.get("ok") else None


if __name__ == "__main__":
    ro = READ_ONLY_HERE or service_read_only() is True
    if not ro:
        server.tool()(identify)
    _log(f"SERVER START pid={os.getpid()} python={sys.executable} url={URL} identify={'off' if ro else 'on'}")
    server.run("stdio")
