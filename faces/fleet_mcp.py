"""fleet_mcp.py -- stdio MCP server "hovernode-fleet": chat reads the HoverNode fleet directly (fleet Task 6).

A face of the fleet program, never a door into a node. It runs on the workstation, started by the Claude desktop
app, and asks the fleet program on the Pi (hovernode-fleet.service, port 8080) over the LAN for short texts in the
page's words (hovernode_fleet/api.py). Built like Scott's other local servers (CNC-fusion-bridge x1_mcp.py): one
file, the official MCP Python SDK (mcp >= 2, MCPServer), stdio, every call logged.

Rules enforced HERE and on the Pi, not in the chat:
  - NO TOOL TAKES A RAW LINE, A DUTY, A SPEED FOR ONE WHEEL, A MODE OR A SETTING, or anything without a limit.
  - move_straight and move_pivot (Task 12, Scott's decision of 27 Dec 2026) ask the fleet program for one bounded move:
    a distance or an angle, and a speed; move_route (Task 13) for up to ten of them, one after another. The limits (config/moves.json) and every check are on the Pi, the same as for
    the page. The Pi takes them only when Scott has both switches on the page on, "Drive mode" and "chat may ask"; both are off
    after every start. The tools are always listed, because a chat app reads the list once, long before a bench
    session: while either is off they say so and nothing is sent. The transmitter's handover switch is Scott's hand on
    every move.
  - every other tool only reads, but for identify, which flashes a node's LED white for 10 s.
  - no configure tools: name, machine, position and save stay on the page, where a person confirms.
  - --read-only (here, or on the fleet program) removes identify and the moves.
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
    "HoverNode fleet (skid4 robot, Scott's wheel nodes on the Pi 'fleet-brain'). Views of the fleet program "
    "that runs on the Pi, in the same words as its web page (http://fleet-brain.local:8080): fleet_status for every node, "
    "node_events for one node's recent events, transmitter for the radio as the nodes see it, pi_health for the Pi's "
    "power and the program's memory, usb_ports for what the Pi's USB sees in each wheel's port (use it when a chip "
    "is plugged in but not on the page), recordings for the drives recorded on the page (a list, or a summary of one). If a "
    "wheel shows a FAULT or is marked 'pushed but no counts', tell Scott plainly: enable OFF before anyone lifts the robot or reaches near "
    "that wheel. If a HANG is marked, tell Scott to tell the node side. identify flashes one node's LED white for 10 s so "
    "Scott can see which board it "
    "is. ONLY move_straight, move_pivot AND move_route CAN MOVE THE ROBOT: one bounded move, or up to ten of them one after "
    "another in at most 120 s, each up to 1 m or 180 degrees, at up to 0.3 turns/s at the wheel (a pivot 0.2 to 0.66, and 0.5 is the speed that works), refused unless Scott has turned on 'Drive mode' and 'chat may ask' on the page and the "
    "transmitter's handover and enable switches are on. Ask for a move only when Scott has asked for that move in this "
    "conversation; say what you will ask before you do, never repeat a move or a route by yourself after it stopped, and call "
    "move_stop at once if Scott says stop or anything looks wrong. move_status says how a move ended. A pivot's angle "
    "is what the wheels say; the true heading is not measured. No tool here can change a setting or send a raw line. Names, machine, position and saving stay "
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


def fetch(path: str, method: str = "GET", query: dict | None = None, timeout: float = TIMEOUT_S, body: dict | None = None) -> dict:
    """One request to the fleet program. Returns its {"ok", "text"} answer, or an error text."""
    url = URL + path + ("?" + urllib.parse.urlencode(query) if query else "")
    data = json.dumps(body).encode("utf-8") if body is not None else b"" if method == "POST" else None
    req = urllib.request.Request(url, method=method, data=data, headers={"X-Fleet-Face": "mcp"} | (
        {"Content-Type": "application/json"} if body is not None else {}))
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


CHAT_M, CHAT_TURNS_S = 1.0, 0.3        # a straight move asked by chat: chat's own word of 29 Dec 2026, until it has seen a few. The page may do more


def _over_chat(distance_m, speed) -> str | None:
    """Why chat may not ask for this straight move although the page could; None if it may. What is not a number the program refuses."""
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in (distance_m, speed)):
        return None
    if abs(distance_m) <= CHAT_M and speed <= CHAT_TURNS_S:
        return None
    return f"NOT DONE: nothing was sent: a straight move asked by chat is at most {CHAT_M:g} m at {CHAT_TURNS_S:g} turns/s for now; Scott can do more on the page"


@logged
def move_straight(distance_m: float, speed: float) -> str:
    """MOVES THE ROBOT: one bounded straight move of all four wheels, then it stops by itself. distance_m: metres, + is
    forward, at most 1.0. speed: turns/s at the wheel, above 0 and at most 0.3 (about 0.15 m/s). A larger ask is
    refused, not shortened. It answers as soon as the move has started or was refused; move_status says how it ended.
    It cannot steer, see an obstacle, or do anything without a limit. It is taken only when Scott has the switches
    "Drive mode" and "chat may ask" on the page on, no wheel shows a fault, all four nodes are live and at rest, and the transmitter's enable
    and handover switches are on. The handover switch is Scott's hand on it: off stops all four wheels at once, as does
    enable off. Call it only for a move Scott has asked for. It never starts again by itself, and neither do you."""
    if why := _over_chat(distance_m, speed):
        return why
    return _text(fetch("/api/fleet/move/straight", method="POST", query={"distance_m": distance_m, "speed": speed}))


@logged
def move_pivot(angle_deg: float, speed: float) -> str:
    """MOVES THE ROBOT: turns it on the spot by one bounded angle, then it stops by itself. angle_deg: + is left
    (anticlockwise from above), at most 180 either way. speed: turns/s at the wheel, 0.2 to 0.66; use 0.5,
    the speed Scott's own turns use (slower, the tyres stick). The angle is worked out from the travel of two wheels, with a
    factor fitted to Scott's turns; the true heading is NOT measured and will differ: say so when you report it. The same conditions, limits and stops as move_straight: "Drive mode", "chat may ask", enable and handover on,
    and Scott's handover switch ends it at once. Call it only for a turn Scott has asked for."""
    return _text(fetch("/api/fleet/move/pivot", method="POST", query={"angle_deg": angle_deg, "speed": speed}))


@logged
def move_route(moves: list[dict[str, float]]) -> str:
    """MOVES THE ROBOT: up to 10 bounded moves one after another, with a rest of 1 to 3 s between them. moves: a list, each
    entry either {"distance_m": 0.5, "speed": 0.2} (straight, + is forward, at most 1.0) or {"angle_deg": 90, "speed": 0.5}
    (pivot, + is left, at most 180), speed at most 0.3 turns/s, in a pivot 0.2 to 0.66 (use 0.5). Every move is checked before the first one starts, and the
    whole route may take at most 120 s; more is refused, not shortened. It ends at the first move that does not end done,
    and move_status says which. It sees no obstacle, and turning errors add up from move to move: no heading is measured.
    The same conditions and stops as move_straight: "Drive mode", "chat may ask", enable and handover on; Scott's handover switch
    ends the whole route at once, also between two moves, and so does move_stop. Call it only for a route Scott has asked
    for, and tell Scott all its moves before you call it. It never starts again by itself, and neither do you."""
    for m in moves if isinstance(moves, list) else []:
        if isinstance(m, dict) and "distance_m" in m and (why := _over_chat(m["distance_m"], m.get("speed"))):
            return why
    return _text(fetch("/api/fleet/move/route", method="POST", body={"moves": moves}))


@logged
def move_stop() -> str:
    """STOPS the robot: ends a running move, or a whole route, and sends a stop to all four wheels, whoever asked for the move, also when
    nothing is running. Taken whatever the "chat may ask" switch says; it cannot start anything. The faster stop is always
    Scott's: handover or enable off on the transmitter."""
    return _text(fetch("/api/fleet/move/stop", method="POST"))


@logged
def move_status() -> str:
    """Read-only. The bounded moves and routes: the limits, whether chat may ask, whether one is running and how far each
    wheel is, why a move would be refused now, the last routes, and the last ten moves: who asked, what was asked, what each
    wheel did, how far apart the wheels got on the way, the stopping error and why it ended. Cannot move a wheel or change anything."""
    return _text(fetch("/api/fleet/move"))


def service_read_only() -> bool | None:
    d = fetch("/api/fleet/info")
    return d.get("read_only") if d.get("ok") else None


if __name__ == "__main__":
    ro = READ_ONLY_HERE or service_read_only() is True
    if not ro:
        server.tool()(identify)
        for tool in (move_straight, move_pivot, move_route, move_stop):
            server.tool()(tool)
    server.tool()(move_status)
    _log(f"SERVER START pid={os.getpid()} python={sys.executable} url={URL} identify and moves={'off' if ro else 'on'}")
    server.run("stdio")
