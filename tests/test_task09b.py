"""Task 9 Part B: the Pi's power from the page, mode serial/ibus, the frozen-radio mark; and how --drive is wired.
NO TEST HERE MAY RUN A REAL POWER COMMAND: every call passes its own `run`."""
import json
import platform
from types import SimpleNamespace

import pytest

from hovernode_fleet import __main__ as main_mod
from hovernode_fleet import api, pipower, report
from hovernode_fleet.fleet import Fleet
from hovernode_fleet.protocol import RefusedLine
from hovernode_fleet.words import FROZEN_MARK, facts, frozen_stops

from test_task09 import Bench

platform.system()      # Python looks this up once with a command (`ver` on Windows): before no_real_command, whatever runs first


@pytest.fixture(autouse=True)
def no_real_command(monkeypatch):
    def never(*a, **k):
        raise AssertionError(f"a real command was about to run: {a}")
    monkeypatch.setattr(pipower.subprocess, "run", never)


# ------------------------------------------------------------------------------------------- B2 the Pi's power
class FakeFleet:
    def __init__(self, nodes=(), read_only=False):
        self.nodes, self.read_only, self.events = list(nodes), read_only, []

    def snapshot(self):
        return self.nodes

    def event(self, chip, text):
        self.events.append(text)


def node(**kw):
    return {"chip": "FF:FF:00:00:00:09", "position": "LF", "connected": True, "stale": False,
            "speed": {"machine": 0.0}, "drive": None, **kw}


def runner(code=0, err=""):
    calls = []

    def run(cmd, **kw):
        calls.append(tuple(cmd))
        return SimpleNamespace(returncode=code, stderr=err)
    return calls, run


@pytest.mark.parametrize("action,last", [("shut down", "poweroff"), ("restart", "reboot")])
def test_power_runs_one_clean_command_and_writes_it_down(action, last):
    f = FakeFleet([node()])
    calls, run = runner()
    pipower.request(f, action, run=run)
    assert calls == [("sudo", "-n", "systemctl", last)] and f.events == [f"{action} asked for on the page"]


@pytest.mark.parametrize("n,why", [
    (node(speed={"machine": 0.3}), "is turning"), (node(speed={"machine": -0.02}), "is turning"),
    (node(drive={"target": 0.2}), "the brain is driving LF")])
def test_power_is_refused_while_a_wheel_turns_or_is_driven(n, why):
    calls, run = runner()
    with pytest.raises(pipower.PowerRefused, match=why):
        pipower.request(FakeFleet([node(), n]), "shut down", run=run)
    assert not calls


def test_power_is_refused_read_only_and_a_failure_is_told():
    calls, run = runner()
    with pytest.raises(pipower.PowerRefused, match="read-only"):
        pipower.request(FakeFleet(read_only=True), "restart", run=run)
    assert not calls
    calls, run = runner(1, "sudo: a password is required")
    f = FakeFleet()
    with pytest.raises(pipower.PowerRefused, match="a password is required"):
        pipower.request(f, "restart", run=run)
    assert f.events[-1].startswith("restart did not start")
    with pytest.raises(KeyError):
        pipower.request(f, "halt; rm", run=run)


def test_an_old_speed_from_a_lost_node_does_not_block_the_shut_down():
    assert pipower.why_not([node(connected=False, speed={"machine": 1.0})]) is None
    assert pipower.why_not([node(stale=True, speed={"machine": 1.0})]) is None


def test_the_warning_is_the_directive_s_and_only_a_pi_is_a_pi(tmp_path):
    # the rule in force since 27 Dec 2026: the Pi runs from the front pack
    assert pipower.WARNING.startswith("On the transmitter first: enable OFF and handover OFF.")
    out = " ".join(pipower.STEPS["shut down"])
    assert out.index("Shut the Pi down") < out.index("REAR pack out") < out.index("FRONT pack out")
    m = tmp_path / "model"
    assert not pipower.on_a_pi(m)
    m.write_bytes(b"Raspberry Pi 3 Model B Rev 1.2\x00")
    assert pipower.on_a_pi(m)


def test_no_power_or_mode_route_on_the_json_face():
    routes = []

    class App:
        def _add(self, path):
            routes.append(path)
            return lambda fn: fn
        get = post = _add
    api.register(App(), Fleet([]))
    assert routes and not [r for r in routes if any(w in r for w in ("power", "reboot", "shut", "restart", "mode"))]


# ------------------------------------------------------------------------------------------- B3 mode
def test_mode_to_serial_and_back_with_the_node_s_reply_and_not_saved():
    b = Bench().run(4)
    assert b.st.mode == "ibus"
    b.link.set_mode("serial")
    b.run(3)
    assert b.sd.cfg["mode"] == "serial" and b.st.mode == "serial" and b.st.cfg["mode"] == "serial"
    assert "reply: # cfg mode=serial (in use; cfg save to keep)" in b.events
    assert 'read back: mode="serial"' in b.events and b.st.unsaved
    assert b.sd.saved["mode"] == "ibus" and "cfg save" not in [t for _, t in b.link.sent]
    b.link.set_mode("ibus")
    b.run(4)
    assert b.st.mode == "ibus" and b.st.arm
    b.sd.restart()
    b.run(4)
    assert b.st.mode == "ibus" and not b.st.unsaved


def test_mode_is_refused_here_while_driving_turning_or_the_same():
    b = Bench().driving(0.3)
    with pytest.raises(RefusedLine, match="driving"):
        b.link.set_mode("serial")
    b.link.drive_stop("test")
    b.run(0.05)
    with pytest.raises(RefusedLine, match="not stopped"):
        b.link.set_mode("serial")
    b.run(5)
    with pytest.raises(RefusedLine, match="already in mode ibus"):
        b.link.set_mode("ibus")
    with pytest.raises(RefusedLine):
        b.link.set_mode("pot")
    assert not [t for _, t in b.link.sent if t.startswith("cfg set")]


def test_the_node_s_own_refusal_is_shown():
    b = Bench().run(4)
    b.sd.v = b.sd.vt = 0.5                       # turning, and the core has not heard of it yet
    b.link.set_mode("serial")
    b.link.service()
    b.run(0.2)
    assert any(e.startswith("reply: # cfg set refused: mode affects motion and") for e in b.events)
    assert b.sd.cfg["mode"] == "ibus"


def test_mode_is_refused_on_a_node_that_is_not_live():
    b = Bench().run(4)
    b.st.connected = False
    with pytest.raises(RefusedLine, match="not live"):
        b.link.set_mode("serial")


def test_mode_to_ibus_with_the_handover_switch_already_on_blocks_start():
    b = Bench(settings={"mode": "serial"}, start_auto=True).run(4)
    b.link.set_mode("ibus")
    b.run(4)
    assert b.st.mode == "ibus" and b.st.handover_at_attach
    assert "switch it off first" in b.link.drive_blocked(b.clk.t)


# ------------------------------------------------------------------------------------------- B4 the frozen-radio stop
@pytest.mark.parametrize("mode,ms,marked,said", [
    ("ibus", "3000", True, "after 3000 ms of identical frames"), ("ibus", "0", False, "off (0)"),
    ("serial", "3000", False, "after 3000 ms of identical frames")])
def test_frozen_radio_mark(mode, ms, marked, said):
    b = Bench(settings={"mode": mode, "ibus_frozen_ms": ms}).run(4)
    n = {**b.st.__dict__, "events": []}
    assert b.st.cfg["ibus_frozen_ms"] == int(ms) and frozen_stops(n) is marked
    assert facts(n, 0.0)["frozen stop"] == (said, marked)
    assert (FROZEN_MARK in report.marks(n)) is marked


def test_frozen_radio_not_read_yet_is_not_called_off():
    assert facts({"mode": "ibus", "cfg": {}}, 0.0)["frozen stop"] == ("not read yet", False)


# ------------------------------------------------------------------------------------------- how the program starts
def started(monkeypatch, tmp_path, *argv):
    """Run main() as far as the page, and return (the fleet's drive config, the page's power function)."""
    got = {}

    class F(Fleet):
        def start(self):
            got["fleet"] = self
    monkeypatch.setattr(main_mod, "Fleet", F)
    import nicegui
    from hovernode_fleet import page
    monkeypatch.setattr(page, "build", lambda fleet, layouts, power=None: got.update(power=power))
    monkeypatch.setattr(api, "register", lambda app, fleet: None)
    monkeypatch.setattr(nicegui.ui, "run", lambda **k: None)
    monkeypatch.setattr(nicegui.app, "on_shutdown", lambda f: None)
    monkeypatch.setattr(main_mod.logging, "basicConfig", lambda **k: None)
    main_mod.main(["--ports", "", "--sonar-config", "", "--heading-config", "", *argv])       # not the real sensor port, on the Pi
    return got["fleet"].drive, got["power"]


def test_drive_is_off_unless_asked_for_and_read_only_wins(monkeypatch, tmp_path):
    good = tmp_path / "drive.json"
    good.write_text(json.dumps({"limit_turns_s": 0.5, "chips": ["D4:05:92:40:EF:FC"]}))
    bad = tmp_path / "bad.json"
    bad.write_text("{")
    c = ("--no-usb", "--drive-config", str(good))
    assert started(monkeypatch, tmp_path, *c)[0] is None
    assert started(monkeypatch, tmp_path, *c, "--drive").count(None) == 1
    assert started(monkeypatch, tmp_path, *c, "--drive")[0].limit == 0.5
    assert started(monkeypatch, tmp_path, *c, "--drive", "--read-only")[0] is None
    assert started(monkeypatch, tmp_path, "--no-usb", "--drive", "--drive-config", str(bad))[0] is None
    assert started(monkeypatch, tmp_path, "--no-usb", "--drive", "--drive-config", str(tmp_path / "none"))[0] is None


def test_power_buttons_only_on_a_pi_with_real_nodes(monkeypatch, tmp_path):
    monkeypatch.setattr(pipower, "on_a_pi", lambda: True)
    assert started(monkeypatch, tmp_path)[1] is not None
    assert started(monkeypatch, tmp_path, "--no-usb")[1] is None
    monkeypatch.setattr(pipower, "on_a_pi", lambda: False)
    assert started(monkeypatch, tmp_path)[1] is None
