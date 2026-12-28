"""Task 6 Part C: the MCP face. Every tool against the stand-ins, through the same handlers the service's routes call.

The MCP server (faces/fleet_mcp.py) is imported without the MCP SDK (the repo's venv has none): its tools are plain
functions, and `fetch` is pointed at the handlers in hovernode_fleet/api.py running over a stand-in fleet.
"""
import importlib.util
import sys
from pathlib import Path

import pytest

from hovernode_fleet import api, report
from hovernode_fleet.fleet import Fleet, Found
from hovernode_fleet.standin import InProcessTransport, StandIn

from test_core_standin import Clock, PW
from test_v5 import attach, standin_fleet, step_fleet

ROOT = Path(__file__).resolve().parent.parent


def load_face(monkeypatch, fleet, clk, argv=()):
    monkeypatch.setattr(sys, "argv", ["fleet_mcp.py", *argv])
    spec = importlib.util.spec_from_file_location("fleet_mcp_under_test", ROOT / "faces" / "fleet_mcp.py")
    face = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(face)
    monkeypatch.setattr(face, "LOGDIR", ROOT / "faces" / "logs-test")
    monkeypatch.setattr(face, "LOGFILE", ROOT / "faces" / "logs-test" / "fleet_mcp.log")

    def fetch(path, method="GET", query=None, timeout=6.0):
        q = query or {}
        if path == "/api/fleet/recordings":
            return api.recordings(fleet, q.get("name", ""))
        if path == "/api/fleet/status":
            return api.status(fleet)
        if path == "/api/fleet/events":
            return api.events(fleet, q.get("node", ""), int(q.get("n", 20)))
        if path == "/api/fleet/transmitter":
            return api.transmitter(fleet)
        if path == "/api/fleet/pi_health":
            return api.pi_health(fleet)
        if path == "/api/fleet/usb_ports":
            from test_task07 import view_21_dec_1146
            return api.usb_ports(fleet, look=lambda names: view_21_dec_1146())
        if path == "/api/fleet/info":
            return api.info(fleet)
        if path == "/api/fleet/identify" and method == "POST":
            return api.identify(fleet, q.get("node", ""), wait_s=1.0,
                                sleep=lambda s: step_fleet(clk, fleet, s))
        return {"ok": False, "text": "no such route"}
    monkeypatch.setattr(face, "fetch", fetch)
    return face


@pytest.fixture
def driving(tmp_path):
    clk, sds, fleet = standin_fleet(tmp_path)
    fleet.port_names = {"1-1.2": "LF", "1-1.3": "LR", "1-1.4": "RF", "1-1.5": "RR"}
    attach(fleet)
    step_fleet(clk, fleet, 7)                    # the stand-ins' script: forward at this point
    return clk, sds, fleet


def test_fleet_status_names_every_node_in_the_page_s_words(driving, monkeypatch):
    clk, sds, fleet = driving
    face = load_face(monkeypatch, fleet, clk)
    out = face.fleet_status()
    assert out.startswith("4 node(s), 4 live · this program speaks interface 5, 7, 9 and 10 · configure on (page only)")
    for pos, chip in [("LF", "FF:FF:00:00:00:01"), ("RF", "FF:FF:00:00:00:02"), ("LR", "FF:FF:00:00:00:03"),
                      ("RR", "FF:FF:00:00:00:04")]:
        assert f"{pos}  name standin" not in out          # names come from the stand-ins: "node"
        assert f"chip {chip}" in out
    assert out.index("\nLF ") < out.index("\nRF ") < out.index("\nLR ") < out.index("\nRR ")
    for words in ("fw v2.12b-t91, interface 5", "mode radio (ibus)", "commanding: the radio sticks",
                  "radio: frames changing", "drive: enable ON · armed", "fault: none", "speed limit: locked",
                  "machine sign", "marks: STAND-IN (not a real node)", "last stop:", "lines "):
        assert words in out, words
    assert "R ms=" not in out and "C ms=" not in out       # never a raw line


def test_node_events_by_position_chip_and_last_four(driving, monkeypatch):
    clk, sds, fleet = driving
    face = load_face(monkeypatch, fleet, clk)
    a = face.node_events("LF", 5)
    assert a.startswith("LF (FF:FF:00:00:00:01): last ") and "attached" in face.node_events("LF", 50)
    assert face.node_events("FF:FF:00:00:00:01", 5) == a and face.node_events("0001", 5) == a
    assert face.node_events("lf", 5) == a
    bad = face.node_events("XX", 5)
    assert bad.startswith("NOT DONE: no node matches 'XX'. Known: ")
    assert len(face.node_events("LF", 500).splitlines()) <= 51     # 50 at most, plus the heading


def test_transmitter_tool(driving, monkeypatch):
    clk, sds, fleet = driving
    face = load_face(monkeypatch, fleet, clk)
    out = face.transmitter()
    assert out.startswith("skid4: transmitter as the nodes see it (from ")
    assert "throttle (ch 2): +0.50" in out and "enable (ch 5): ON" in out and "signal (ch 14): 100 %" in out
    assert "a switch counts as on above 1700 us" in out and "the nodes agree" in out


def test_transmitter_tool_says_who_disagrees():
    nodes = [{"chip": "A", "position": "LF", "machine": "skid4", "connected": True, "mode": "ibus", "c_fresh": True,
              "c_rx": "ok", "ch": [1500] * 13 + [2000], "cfg": {"ibus_thr": 2}},
             {"chip": "B", "position": "RR", "machine": "skid4", "connected": True, "mode": "ibus", "c_fresh": True,
              "c_rx": "lost", "ch": [1500] * 13 + [2000], "cfg": {"ibus_thr": 2}}]
    out = report.transmitter_text(nodes)
    assert "NODES DISAGREE" in out and "link differs: RR says lost" in out


def test_pi_health_words():
    h = {"throttled": 0x50000, "temp_c": 44.0, "mem_available_mb": 578, "mem_total_mb": 904, "system_up_s": 3600,
         "program_up_s": 1800, "program_started": "2026-12-21 08:11:24", "program_rss_mb": 74.4, "load": "0.1 0.1 0.1"}
    out = report.pi_health_text(h)
    assert "0x50000 - under-voltage has occurred since boot; throttling has occurred" in out
    assert "temperature: 44.0 C" in out and "fleet program memory: 74.4 MB" in out
    assert report.throttled_words(0) == "all clear" and report.throttled_words(1) == "under-voltage NOW"
    off_pi = report.pi_health_text({"throttled": None, "throttled_error": "FileNotFoundError", "temp_c": None,
                                    "mem_available_mb": None, "system_up_s": None, "program_up_s": 5,
                                    "program_rss_mb": None})
    assert "not available (FileNotFoundError)" in off_pi


def test_pi_health_tool_runs_here(driving, monkeypatch):
    clk, sds, fleet = driving
    face = load_face(monkeypatch, fleet, clk)
    out = face.pi_health()
    assert out.startswith("power (get_throttled): ") and "fleet program up:" in out


def test_identify_tool_flashes_one_node_and_reports_its_reply(driving, monkeypatch):
    clk, sds, fleet = driving
    from hovernode_fleet.node import NodeLink
    monkeypatch.setattr(NodeLink, "alive", property(lambda self: True))   # the test steps links without threads
    face = load_face(monkeypatch, fleet, clk)
    out = face.identify("RR")
    assert out == "Identify sent to RR (FF:FF:00:00:00:04). The node replied: # identify: LED flashes white for 10 s"
    rr = next(s for s in sds if s.chip == "FF:FF:00:00:00:04")
    assert rr.identify_until > clk.t
    others = [s for s in sds if s.chip != rr.chip]
    assert all(s.identify_until < clk.t for s in others)
    assert face.identify("nobody").startswith("NOT DONE: no node matches")
    sent = [line for link in fleet.links.values() for _, line in link.sent]
    assert set(sent) <= {"id", "identify"} | {f"cfg get {k}" for k in __import__(
        "hovernode_fleet.protocol", fromlist=["CFG_READ_KEYS"]).CFG_READ_KEYS}


def test_read_only_removes_identify(tmp_path, monkeypatch):
    clk, sds, fleet = standin_fleet(tmp_path, read_only=True)
    attach(fleet)
    step_fleet(clk, fleet, 3)
    face = load_face(monkeypatch, fleet, clk)
    assert face.service_read_only() is True
    assert face.identify("LF").startswith("NOT DONE: refused: the fleet program was started with --read-only")
    assert all(s.identify_until < clk.t for s in sds)
    assert api.info(fleet)["read_only"] is True
    assert "read-only" in face.fleet_status().splitlines()[0]


def test_tools_say_plainly_they_cannot_move_a_wheel(monkeypatch, tmp_path):
    clk, sds, fleet = standin_fleet(tmp_path)
    face = load_face(monkeypatch, fleet, clk)
    for fn in (face.fleet_status, face.node_events, face.transmitter, face.pi_health, face.usb_ports,
               face.recordings, face.identify):
        assert "cannot move a wheel" in fn.__doc__.lower().replace("\n", " ").replace("    ", " "), fn.__name__
    for name in ("fleet_status", "node_events", "transmitter", "pi_health", "usb_ports", "recordings", "identify"):
        assert all(p in ("node", "n", "name") for p in __import__("inspect").signature(getattr(face, name)).parameters)


def test_the_password_never_reaches_a_tool(tmp_path, monkeypatch):
    clk = Clock()
    sd = StandIn("FF:FF:00:00:00:01", machine="skid4", position="LF", script="idle", clock=clk)
    fleet = Fleet([lambda: [Found(sd.chip, lambda: InProcessTransport(sd, clock=clk, wait_s=0), standin=True)]],
                  clock=clk)
    attach(fleet)
    step_fleet(clk, fleet, 2)
    sd.out.append(f"# wifi on (button): SETUP MODE, access point HoverNode-0001, WPA2 password {PW}, page "
                  f"http://192.168.4.1/ | motion refused while on; off after 300 s with no page activity\n")
    sd.out.append(f"# cfg wifi_pass={PW}\n")
    step_fleet(clk, fleet, 2)
    face = load_face(monkeypatch, fleet, clk)
    everything = face.fleet_status() + face.node_events("LF", 50) + face.transmitter()
    assert PW not in everything and "SETUP MODE" in everything        # the mark, not the line


def test_unreachable_service_is_said_plainly(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["fleet_mcp.py", "--url", "http://127.0.0.1:9"])
    spec = importlib.util.spec_from_file_location("fleet_mcp_unreachable", ROOT / "faces" / "fleet_mcp.py")
    face = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(face)
    monkeypatch.setattr(face, "LOGDIR", ROOT / "faces" / "logs-test")
    monkeypatch.setattr(face, "LOGFILE", ROOT / "faces" / "logs-test" / "fleet_mcp.log")
    out = face.fleet_status()
    assert out.startswith("NOT DONE: cannot reach the fleet program at http://127.0.0.1:9")


def test_a_failed_name_lookup_is_asked_once_more_and_nothing_else_is(monkeypatch):
    """Task 11: the Pi does not repeat its answer to a .local lookup within a second."""
    import io
    import socket
    import urllib.error
    monkeypatch.setattr(sys, "argv", ["fleet_mcp.py"])
    spec = importlib.util.spec_from_file_location("fleet_mcp_lookup", ROOT / "faces" / "fleet_mcp.py")
    face = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(face)
    assert face.URL == "http://fleet-brain.local:8080"
    monkeypatch.setattr(face, "LOOKUP_AGAIN_S", 0)
    calls = []

    def run(*answers):
        calls.clear()
        todo = list(answers)

        def urlopen(req, timeout):
            calls.append(req.full_url)
            a = todo.pop(0)
            if isinstance(a, Exception):
                raise a
            return io.BytesIO(a)
        monkeypatch.setattr(face.urllib.request, "urlopen", urlopen)
        return face.fetch("/api/fleet/identify", method="POST")

    lookup = urllib.error.URLError(socket.gaierror(11001, "getaddrinfo failed"))
    assert run(lookup, b'{"ok": true, "text": "here"}') == {"ok": True, "text": "here"} and len(calls) == 2
    assert not run(lookup, lookup)["ok"] and len(calls) == 2          # once more, not for ever
    assert not run(urllib.error.URLError(TimeoutError("timed out")))["ok"] and len(calls) == 1   # may have been sent


def test_usb_ports_tool(driving, monkeypatch):
    clk, sds, fleet = driving
    face = load_face(monkeypatch, fleet, clk)
    out = face.usb_ports()
    assert out.startswith("USB on the Pi, port by port") and "THE HUB AND LINUX DISAGREE" in out
