"""Task 9 Part A: the brain drive. What may be sent, to which chips, how fast, and every way it stops by itself.
The stand-in acts out the contract's section 13 (the radio-to-USB handover); no real wheel is in these tests."""
import json
import time

import pytest

from hovernode_fleet import api
from hovernode_fleet.drive import DriveConfig, DriveConfigError, DriveRefused, load_config
from hovernode_fleet.fleet import Fleet, Found
from hovernode_fleet.node import NodeLink, NodeState
from hovernode_fleet.protocol import RefusedLine, build_line, v_line
from hovernode_fleet.standin import InProcessTransport, StandIn

from test_core_standin import Clock

CHIP = "FF:FF:00:00:00:09"
EFFC = "D4:05:92:40:EF:FC"
SKID4 = ("D4:05:92:48:BD:30", "D4:05:92:41:96:54", "D4:05:92:4B:5C:74", "D4:05:92:40:13:CC")
BENCH = {"ibus_auto": "6", "ibus_range": "7", "speed_max": "16", "unlock": "true", "range_lo": "0.05",
         "range_mid": "0.5"}                       # EFFC as it is on the bench, with the handover channel on 6


class Bench:
    """One stand-in, its link, a page that is heard from (unless told not to), and the clock."""

    def __init__(self, limit=0.5, settings=None, start_auto=False, **kw):
        self.clk = Clock()
        self.sd = StandIn(CHIP, clock=self.clk, script="idle", settings={**BENCH, **(settings or {})}, **kw)
        self.sd.tx_auto = start_auto
        self.sd.poll(self.clk.t)
        self.st = NodeState(chip=CHIP, standin=True)
        self.events, self.beats, self.beating = [], {}, True
        self.tr = InProcessTransport(self.sd, clock=self.clk, wait_s=0)
        self.link = NodeLink(self.tr, self.st, clock=self.clk, on_event=lambda c, t: self.events.append(t),
                             configure=True, drive_limit=limit, beats=self.beats)
        self.link.open()

    def run(self, seconds, step=0.01):
        for _ in range(int(round(seconds / step))):
            self.clk.t += step
            if self.beating:
                self.beats["page"] = self.clk.t
            self.link.service()
        return self

    def ready(self):
        self.run(4)
        self.sd.tx_auto = True
        self.run(4)
        assert self.link.drive_blocked(self.clk.t) is None, self.link.drive_blocked(self.clk.t)
        return self

    def driving(self, target=0.2, seconds=2):
        self.ready()
        self.link.drive_start(target, "page")
        self.run(seconds)
        assert self.link.drive is not None, self.events[-3:]
        return self

    def motion(self, since=0.0):
        return [(t, c) for t, c in self.link.sent if t >= since and (c[0] == "v" or c == "x")]

    def stopped(self, reason, within=1.5):
        """Run on: the drive ended, for this reason, with exactly one x and nothing after it."""
        t0 = self.clk.t
        self.run(within)
        assert self.link.drive is None
        said = [e for e in self.events if e.startswith("brain drive: stop:")]
        assert len(said) == 1 and reason in said[0], said
        self.run(5)
        after = [c for _, c in self.motion(t0)]
        assert after.count("x") == 1 and after[-1] == "x", after
        assert abs(self.sd.v) < 0.01 and self.sd.vt == 0
        return self


# ------------------------------------------------------------------------------------------- A1 the closed list
@pytest.mark.parametrize("cmd", ["v 0.200", "v -0.200", "v 0.500", "v -0.500", "v 0.000", "x"])
def test_speed_and_stop_exist_only_with_a_drive_limit(cmd):
    for configure in (False, True):
        with pytest.raises(RefusedLine):
            build_line(cmd, configure=configure)
    assert build_line(cmd, drive_limit=0.5).data == (cmd + "\n").encode()


@pytest.mark.parametrize("cmd", ["v 0.501", "v -0.501", "v 1.600", "v 16.000", "v 0.5", "v .200", "v +0.200", "v 0.2000",
                                 "v  0.200", "v 0.200 ", " v 0.200", "V 0.200", "v", "v ", "v nan", "v inf", "v 1e-1",
                                 "v -0.000", "v 0.200\n", "v 0.200\nk", "v 0,200", "v ٠.٢٠٠", "x ", "X", "xx", "x\n", "", "k",
                                 "p 2", "p2", "pos 100", "wig", "rev", "stopcmp", "brakerev", "brakep", "brake on", "z",
                                 "clear", "dir F", "cap 20", "cfg set mode serial", "cfg set ibus_auto 6",
                                 "cfg set speed_max 1", "cfg set name LF", "cfg save", "identify", "wifi on"])
def test_nothing_else_came_with_it(cmd):
    with pytest.raises(RefusedLine):
        build_line(cmd, drive_limit=0.5)


def test_v_line_form():
    assert [v_line(x) for x in (0.2, -0.2, 0.5, 0, -0.0, -0.0004, 1 / 3)] == \
        ["v 0.200", "v -0.200", "v 0.500", "v 0.000", "v 0.000", "v 0.000", "v 0.333"]
    with pytest.raises(RefusedLine):
        build_line(v_line(float("nan")), drive_limit=0.5)


# ------------------------------------------------------------------------------------------- A2 the chips, the limit
def test_the_config_in_the_repo_is_effc_and_the_four_of_skid4_at_half_a_turn():
    c = load_config("config/drive.json")
    assert c.chips == {EFFC, *SKID4} and c.limit == 0.5              # Task 12: a machine move needs all four listed
    assert c.limit_for(EFFC.lower()) == 0.5 and c.limit_for("D4:05:92:00:00:00") is None


@pytest.mark.parametrize("bad", ["", "[]", "{}", '{"limit_turns_s": 0.5}', '{"limit_turns_s": 0.5, "chips": "all"}',
                                 '{"limit_turns_s": 0.5, "chips": ["EFFC"]}', '{"limit_turns_s": 0.5, "chips": ["*"]}',
                                 '{"limit_turns_s": "0.5", "chips": []}', '{"limit_turns_s": true, "chips": []}',
                                 '{"limit_turns_s": 0, "chips": []}', '{"limit_turns_s": -1, "chips": []}',
                                 '{"limit_turns_s": 5, "chips": []}', '{"limit_turns_s": NaN, "chips": []}'])
def test_a_bad_config_is_refused_whole(tmp_path, bad):
    p = tmp_path / "d.json"
    p.write_text(bad)
    with pytest.raises(DriveConfigError):
        load_config(p)


def test_a_chip_not_on_the_list_cannot_be_sent_a_speed_by_any_path():
    b = Bench(limit=None).run(4)
    b.sd.tx_auto = True
    b.run(4)                                       # everything else is ready for it
    assert b.link.drive_blocked(b.clk.t) == "this chip is not on the drive list"
    with pytest.raises(DriveRefused):
        b.link.drive_start(0.2, "page")
    with pytest.raises(DriveRefused):
        b.link.drive_stop("operator")
    for cmd in ("v 0.200", "x"):
        for send in (b.link.send, b.link._queue, lambda c: b.link._drive_write(c, b.clk.t)):
            with pytest.raises(RefusedLine):
                send(cmd)
    from hovernode_fleet.drive import Drive
    b.link.drive = Drive(0.2, -0.2, "page", 0, 0, b.clk.t)     # even with a drive forced in
    b.run(3)
    assert b.motion() == []


def fleet_of(chips, **kw):
    sds = [StandIn(c, script="idle", settings=BENCH) for c in chips]
    return Fleet([lambda: [Found(s.chip, (lambda s=s: InProcessTransport(s, wait_s=0.005)), standin=True)
                           for s in sds]], **kw), sds


@pytest.mark.parametrize("kw,may", [({}, False), ({"drive": DriveConfig(frozenset({CHIP}), 0.5)}, True),
                                    ({"drive": DriveConfig(frozenset({CHIP}), 0.5), "read_only": True}, False),
                                    ({"drive": DriveConfig(frozenset({EFFC}), 0.5)}, False)])
def test_only_the_switch_and_the_list_together_open_the_drive(kw, may):
    fleet, _ = fleet_of([CHIP], **kw)
    try:
        fleet.scan_once()
        assert (fleet.links[CHIP].drive_limit == 0.5) is may
        assert (fleet.snapshot()[0]["drive"] is not None) is may
        if not may:
            with pytest.raises(PermissionError):
                fleet.drive_start(CHIP, 0.2, "page")
            with pytest.raises(PermissionError):
                fleet.drive_stop(CHIP, "x")
    finally:
        fleet.stop()


@pytest.mark.parametrize("target,why", [(0.501, "above the limit"), (-0.501, "above the limit"), (16, "above the limit"),
                                        (0, "target is 0"), (0.0001, "target is 0"), (float("nan"), "not a number"),
                                        (float("inf"), "not a number"), (None, "not a number"), ("0.2", "not a number"),
                                        (True, "not a number"), (0.01, "as neutral")])
def test_targets_that_are_refused(target, why):
    b = Bench().ready()
    with pytest.raises(DriveRefused, match=why):
        b.link.drive_start(target, "page")
    b.run(2)
    assert b.motion() == []


# ------------------------------------------------------------------------------------------- A3 sending
def test_it_sends_v_every_quarter_second_and_the_wheel_follows_in_the_machine_s_sign():
    b = Bench().ready()
    t0 = b.clk.t
    b.link.drive_start(0.2, "page")
    b.run(5)
    sent = b.motion(t0)
    assert {c for _, c in sent} == {"v -0.200"}                 # fwd_dir F: forward counts down
    gaps = [b_ - a for (a, _), (b_, _) in zip(sent, sent[1:])]
    assert 18 <= len(sent) <= 21 and max(gaps) < 0.3 and min(gaps) > 0.24
    sp = b.st.speed(b.clk.t)
    assert sp["target_machine"] == pytest.approx(0.2, abs=0.01) and sp["machine"] == pytest.approx(0.2, abs=0.03)
    assert any(e.startswith("brain drive: start, target +0.200 turns/s") and "v -0.200" in e for e in b.events)
    assert [e for e in b.events if e.startswith("reply: # v")] == \
        ["reply: # v -0.200 turns/s (radio handover: USB drives)"]                    # the first one only


def test_sign_follows_fwd_dir_r():
    b = Bench(fwd_dir="R").driving(0.3)
    assert {c for _, c in b.motion()} == {"v 0.300"}


@pytest.mark.parametrize("setup,why", [
    (lambda b: setattr(b.sd, "tx_auto", False), "handover switch is off"),
    (lambda b: setattr(b.sd, "tx_enable", False), "enable switch is off"),
    (lambda b: setattr(b.sd, "tx_on", False), "radio link: LOST"),
    (lambda b: b.sd.go_silent(60), "quiet"),
    (lambda b: setattr(b.st, "setup_mode", True), "setup mode"),
])
def test_start_is_refused_until_every_condition_holds(setup, why):
    b = Bench().ready()
    setup(b)
    b.run(2.2)
    with pytest.raises(DriveRefused, match=why):
        b.link.drive_start(0.2, "page")
    b.run(3)
    assert b.motion() == []


@pytest.mark.parametrize("field,value,why", [("flt", 3, "fault 3, runaway"), ("out", "FAILED", "speed output says FAILED"),
                                             ("arm", False, "not armed"), ("en", None, "enable switch is off"),
                                             ("src", "radio", "the radio sticks have the wheel"), ("iface", 6, "identity"),
                                             ("chip_mismatch", True, "identity"), ("connected", False, "not attached"),
                                             ("ph", "brake-held", "brake is held"), ("fwd_dir", None, "forward direction")])
def test_start_is_refused_on_each_fact_of_the_status_line(field, value, why):
    b = Bench().ready()
    setattr(b.st, field, value)
    with pytest.raises(DriveRefused, match=why):
        b.link.drive_start(0.2, "page")


def test_a_node_without_a_handover_channel_or_in_serial_mode_is_never_sent_a_speed():
    for kw, why in (({"settings": {"ibus_auto": "0"}}, "no handover channel set"), ({"mode": "serial"}, "mode serial")):
        b = Bench(**kw).run(4)
        b.sd.tx_auto = True
        b.run(4)
        with pytest.raises(DriveRefused, match=why):
            b.link.drive_start(0.2, "page")
        b.run(2)
        assert b.motion() == []


def test_range_switch_that_would_make_the_target_neutral_is_refused():
    b = Bench().ready()
    b.sd.tx_range_us = 2000                      # high: 2 % of 16 turns/s is 0.32
    b.run(2.5)
    with pytest.raises(DriveRefused, match="under 0.32 turns/s as neutral"):
        b.link.drive_start(0.2, "page")
    b.link.drive_start(0.5, "page")              # above the band: taken
    b.run(1)
    assert b.link.drive is not None


def test_range_low_holds_the_target_and_the_page_can_see_it():
    b = Bench(settings={"speed_max": "1", "range_lo": "0.33"}).driving(0.5, 4)
    sp = b.st.speed(b.clk.t)
    assert sp["target_machine"] == pytest.approx(0.33, abs=0.01)          # vt= shows the hold
    assert any("held to 0.33" in e for e in b.events)


# ------------------------------------------------------------------------------------------- A3 every stop
def test_operator_stop():
    b = Bench().driving()
    b.link.drive_stop("Stop on the page")
    b.stopped("Stop on the page", 0.1)


def test_stop_always_sends_x_even_when_nothing_is_driven_from_here():
    b = Bench().run(4)                           # handover off: the radio has the wheel
    b.link.drive_stop("Stop on the page")
    b.run(0.1)
    assert [c for _, c in b.motion()] == ["x"]


def test_dead_man_page_goes_quiet():
    b = Bench().driving()
    b.beating = False
    b.stopped("the page that started it is gone", 1.1)


def test_dead_man_page_disconnects():
    b = Bench().driving()
    b.beating = False
    b.beats.pop("page")
    b.stopped("the page that started it is gone", 0.05)


def test_dead_man_another_page_does_not_keep_it_going():
    b = Bench().driving()
    b.beating = False
    for _ in range(120):
        b.beats["other"] = b.clk.t
        b.run(0.01)
    assert b.link.drive is None


def test_a_page_not_heard_from_cannot_start():
    b = Bench().ready()
    b.beating = False
    b.run(1.2)
    with pytest.raises(DriveRefused, match="not being heard from"):
        b.link.drive_start(0.2, "page")


@pytest.mark.parametrize("act,reason,node_says", [
    (lambda b: setattr(b.sd, "tx_auto", False), "handover", "node: # drive: STOP (handover)"),
    (lambda b: setattr(b.sd, "tx_enable", False), "enable switch", "node: # drive: STOP (enable off)"),
    (lambda b: setattr(b.sd, "tx_on", False), "signal lost", "node: # drive: STOP (signal lost)"),
    (lambda b: b.sd.command("x"), "x or an empty line", "stop: x or an empty line on USB (code 1"),
])
def test_the_radio_wins_and_any_stop_ends_it(act, reason, node_says):
    b = Bench().driving()
    act(b)
    b.stopped(reason)
    assert any(e.startswith(node_says) for e in b.events), b.events
    # the switch put back, everything ready again: it still does not start by itself
    b.sd.tx_auto = b.sd.tx_enable = b.sd.tx_on = True
    n = len(b.motion())
    b.run(6)
    assert len(b.motion()) == n and b.link.drive is None and b.sd.vt == 0
    assert b.link.drive_blocked(b.clk.t) is None      # and Start would be taken again
    b.link.drive_start(-0.2, "page")
    b.run(2)
    assert b.link.drive is not None and b.sd.vt == pytest.approx(0.2, abs=0.01)


def test_handover_off_stops_even_if_the_stop_is_not_reported():
    b = Bench().driving()
    b.sd._fault = lambda *a: None
    b.sd.tx_auto = False
    b.run(1.2)
    assert b.link.drive is None and b.motion()[-1][1] == "x"


def test_node_goes_quiet():
    b = Bench().driving()
    b.sd.go_silent(8)
    t0 = b.clk.t
    b.run(3)
    assert b.link.drive is None
    x = [t for t, c in b.motion(t0) if c == "x"]
    assert len(x) == 1 and x[0] - t0 < 1.7
    assert any("the node is quiet" in e for e in b.events)


def test_fault_restart_brake_and_mode():
    for act, reason in ((lambda b: setattr(b.st, "flt", 3), "fault 3, runaway"),
                        (lambda b: b.sd.restart(), "the node restarted"),
                        (lambda b: setattr(b.st, "ph", "brake-held"), "the brake is held"),
                        (lambda b: setattr(b.st, "mode", "serial"), "mode serial"),
                        (lambda b: setattr(b.st, "setup_mode", True), "setup mode")):
        b = Bench().driving()
        act(b)
        b.link.drive_step(b.clk.t) if reason != "the node restarted" else b.run(2.5)
        assert b.link.drive is None and b.motion()[-1][1] == "x"
        assert any(reason in e for e in b.events if e.startswith("brain drive: stop")), (reason, b.events[-4:])


def test_a_refused_or_dropped_v_ends_it():
    for reply in ("# refused v -0.200: the radio's handover switch (channel 6) is off: the radio owns the wheel",
                  "# v -0.200 dropped: the drive is stopped (x); it arms at 0, then the next v drives",
                  "# v: usage v <turns/s, signed, |v| <= 30>"):
        b = Bench().driving()
        b.sd._emit(reply, tearable=False)
        b.stopped("the node did not take the speed", 0.1)


def test_link_lost_while_driving_says_the_node_s_watchdog_stops_it():
    b = Bench().driving()
    b.tr.gone = True
    b.link._run()                                 # the thread's own loop, from here: ends at once
    assert b.link.drive is None
    assert any("x COULD NOT BE SENT" in e and "watchdog" in e for e in b.events)


def test_closing_the_program_sends_x_first():
    fleet, (sd,) = fleet_of([CHIP], drive=DriveConfig(frozenset({CHIP}), 0.5))
    try:
        fleet.scan_once()
        link = fleet.links[CHIP]

        def until(cond, s=8.0):
            end = time.monotonic() + s
            while time.monotonic() < end and not cond():
                fleet.page_beat("p")
                time.sleep(0.02)
            assert cond(), fleet.snapshot()[0]["drive"]
        until(lambda: fleet.nodes[CHIP].src == "radio" and not link.need_reads)
        sd.tx_auto = True
        until(lambda: fleet.snapshot()[0]["drive"]["blocked"] is None)
        fleet.drive_start(CHIP, 0.2, "p")
        until(lambda: any(c == "v -0.200" for _, c in link.sent))
        assert fleet.snapshot()[0]["drive"]["target"] == 0.2
    finally:
        fleet.stop()
    assert link.sent[-1][1] == "x"
    assert any("brain drive: stop: the link is being closed" in t for _, _, t in fleet.events)


def test_the_node_stops_by_itself_when_the_sender_dies():
    b = Bench().driving()
    b.link.drive = None                           # the sender gone without an x
    t0 = b.clk.t
    while b.sd.vt and b.clk.t - t0 < 3:
        b.run(0.01)
    assert b.clk.t - t0 < 1.3
    b.run(1)
    assert b.st.stop == 2 and b.motion(t0) == []


def test_one_sender_two_starts():
    b = Bench().driving()
    b.beats["other"] = b.clk.t
    with pytest.raises(DriveRefused, match="already being driven"):
        b.link.drive_start(-0.4, "other")
    b.run(1)
    assert {c for _, c in b.motion()} == {"v -0.200"}


# ------------------------------------------------------------------------------------------- A5 on at the attach
def test_handover_on_at_attach_is_marked_and_blocks_until_seen_off():
    b = Bench(start_auto=True).run(5)
    assert b.st.handover_at_attach and any("handover switch was ON" in e for e in b.events)
    with pytest.raises(DriveRefused, match="already on when the node attached"):
        b.link.drive_start(0.2, "page")
    b.sd.tx_auto = False
    b.run(3)
    assert not b.st.handover_at_attach
    b.sd.tx_auto = True
    b.run(3)
    assert not b.st.handover_at_attach and b.link.drive_blocked(b.clk.t) is None


def test_handover_on_at_a_restart_is_marked_too_and_off_is_not():
    b = Bench().ready()
    assert not b.st.handover_at_attach            # switched on later, by hand: no warning
    b.sd.restart()
    b.run(4)
    assert b.st.handover_at_attach


def test_settings_are_read_again_after_the_node_s_own_page_was_used():
    b = Bench(settings={"ibus_auto": "0"}).run(4)
    assert b.st.cfg["ibus_auto"] == 0
    b.st.setup_mode = True
    b.sd.cfg["ibus_auto"] = "6"
    b.sd._emit("# wifi off (page)", tearable=False)
    b.run(3)
    assert b.st.cfg["ibus_auto"] == 6


# ------------------------------------------------------------------------------------------- the MCP face and routes
def test_no_route_can_send_a_speed():
    from fastapi import FastAPI
    fleet = Fleet([], drive=DriveConfig(frozenset({CHIP}), 0.5))
    app = FastAPI()
    api.register(app, fleet)
    routes = {(r.path, tuple(sorted(r.methods))) for r in app.routes if r.path.startswith("/api/fleet")}
    assert [p for p, m in routes if "POST" in m] == ["/api/fleet/identify"]
    assert not any("drive" in p for p, _ in routes)
    src = open("faces/fleet_mcp.py", encoding="utf-8").read()
    assert "drive_start" not in src and "drive_stop" not in src
    assert "drive_start" not in open("hovernode_fleet/api.py", encoding="utf-8").read()
