"""Task 13, Part C: interface 9, a fault on one wheel stops all four, why a chip started, the drive mode switch, "done" means at the
target. The node's lines are from its own bench logs of 27 Dec 2026 and from the v2.16 source; no real node is in these tests."""
import json
import re
import time
from pathlib import Path

import pytest

from hovernode_fleet import api, pipower, report, words
from hovernode_fleet.drive import CHAT, DriveConfig, DriveRefused
from hovernode_fleet.fleet import Fleet
from hovernode_fleet.protocol import (IFACE_WORDS, Parser, SUPPORTED_IFACES, V_REPLY, not_known)
from hovernode_fleet.node import NodeState

from test_core_standin import Clock, make, run
from test_task12 import CHIPS, GEO, LIM, POS, ROOT, Robot, routes

ID9 = ('# id chip=D4:05:92:4B:5C:74 fw=v2.16-t106 iface=9 name="RF" machine="skid4" position="RF" side=right fwd_dir=R mode=ibus '
       'unlock=0')
RF_FAULT = [
    "R ms=801365 duty=0.0 tgt=0.0 cap=13.0 pos=5910 cps=621 tps=1.89 | A e=17033 d=49 | B e=17035 d=51 | out=pwm-ok rst=POWERON "
    "boot=1 dir=R brk=0 in=ibus sim=0 flt=1 stop=0 stops=0 vt=+0.000 en=1 arm=0 ph=fault-brake rx=same rxsame=91678 src=usb",
    "# LOOP FAULT: count lost (software - hardware = -9 counts): duty 0, loop off",
    "# STOP LOGGED n=81 code=6 (speed loop fault) flt=1 part=- duty=+9.6 vt=+2.000 v=+1.905 | t=801367 ms",
    "# drive: STOP (count lost (software - hardware = -9 counts)): duty 0, brake until still; throttle to neutral to re-arm | "
    "t=801370 ms"]
R_LINE = ("R ms={ms} duty=0.0 tgt=0.0 cap=13.0 pos=0 cps=0 tps=0.00 | A e=5 d=- | B e=7 d=- | out=pwm-ok rst={rst} boot={boot} dir=F "
          "brk=0 in=ibus sim=0 flt=0 stop=0 stops=0 vt=+0.000 en=0 arm=0 ph=idle rx=ok rxsame=23 src=radio")


@pytest.fixture
def bot(monkeypatch, tmp_path):
    return Robot(monkeypatch, tmp_path)


@pytest.fixture
def off(monkeypatch, tmp_path):
    """The program as the service starts it: drive mode off, the handover switch off."""
    r = Robot(monkeypatch, tmp_path, drive_on=False, ready=False)
    r.run(12)
    return r


def feed(st, lines, t=100.0, wall=1000.0):
    parser, ev = Parser(), []
    for ln in lines:
        ev += st.apply(parser.parse(ln), t, wall)[1]
    return ev


# ================================================================================================ 1: interface 9
def test_versions_5_7_9_and_10_and_never_8():
    assert SUPPORTED_IFACES == (5, 7, 9, 10) and IFACE_WORDS == "5, 7, 9 and 10"
    st = NodeState(chip="D4:05:92:4B:5C:74")
    feed(st, [ID9])
    assert st.iface_ok is True and st.position == "RF"
    other = NodeState(chip="D4:05:92:4B:5C:74")
    feed(other, [ID9.replace("iface=9", "iface=8")])
    assert other.iface_ok is False


@pytest.mark.parametrize("text,yes", [
    ("# v =+0.200 turns/s (radio handover: USB drives)", True),
    ("# v =-0.200 turns/s (radio handover: USB drives; held to 0.33: range switch low, 0.33 of speed_max 1.00)", True),
    ("# v =+2.500 turns/s (radio handover: USB drives; held to speed_max 2.00)", True),
    ("# v +0.200 turns/s (radio handover: USB drives)", True),
    ("# v =+0.000 dropped: the drive is stopped (count lost (software - hardware = -9 counts)); it arms at 0, then the next v drives", True),
    ("# v =+0.2", False), ("# v =+0.200 turns/s (radio hando", False), ("# v =+0.200 tur USB drives)", False)])
def test_the_answers_to_a_v(text, yes):
    assert bool(V_REPLY.match(text)) is yes


def test_the_line_it_does_not_know_comes_back_with_a_mark():
    assert not_known("# ? status ?")[0] == "status" and not_known("# ? status") == ("status",)
    assert not_known("# ? v =+0.600 turns/s (radio handover: USB drives) ?")[0] == "v =+0.600 turns/s (radio handover: USB drives)"
    assert not_known("# v =+0.000 dropped: x") == ()


@pytest.mark.parametrize("iface", [7, 9, 10])
def test_a_move_on_each_version(monkeypatch, tmp_path, iface):
    r = Robot(monkeypatch, tmp_path, iface=iface)
    said = []
    for p in POS:
        s = r.sds[p]
        emit = s._emit
        s._emit = lambda text, *a, emit=emit, **k: (said.append(text), emit(text, *a, **k))[1]
    r.go("straight", 0.3, 0.2)
    assert r.ended()["why"] == "done"
    got = [t for t in said if t.startswith("# v ")]
    assert got and all(t.startswith("# v =") is (iface >= 9) for t in got)
    assert not [t for t in said if t.startswith("# ? ")]              # every line we send is a line it knows
    assert all(r.st(p).echoes == 0 for p in POS)


def test_a_command_of_ours_the_node_did_not_take_is_said(bot):
    s, link = bot.sds["LF"], bot.link("LF")
    bot.tx(auto=False)
    bot.run(2)
    s.deaf_until = s.ms + 5000                                         # noise on the line: a while in which it takes only x, v and reads
    link.identify()
    bot.run(3)
    assert any("NOT TAKEN by the node" in t for _, c, t in bot.fleet.events if c == CHIPS["LF"])
    assert s.identify_until < 0


def test_after_a_lost_link_a_node_arms_0_7_s_later_and_a_move_waits(bot):
    bot.go("straight", 1.0, 0.2)
    bot.run(2)
    bot.tx(on=False)
    assert "radio" in bot.ended()["why"]
    bot.run(2)
    bot.tx(on=True)
    bot.run(0.5)
    assert not any(s.armed() for s in bot.sds.values())
    with pytest.raises(DriveRefused):
        bot.go("straight", 0.3, 0.2)
    bot.run(3)
    bot.go("straight", 0.3, 0.2)
    assert bot.ended()["why"] == "done"


# =============================================================================================== 2: a latched fault
def test_the_real_lines_of_a_fault_are_read():
    st = NodeState(chip="D4:05:92:4B:5C:74")
    ev = feed(st, [ID9, *RF_FAULT])
    assert st.flt == 1
    assert "RF: fault 1" in words.fault_mark(st.__dict__) and ev


@pytest.mark.parametrize("bad", POS)
@pytest.mark.parametrize("code", [1, 3])
def test_a_fault_on_any_wheel_stops_all_four(bot, bad, code):
    bot.go("straight", 1.5, 0.3)
    bot.run(3)
    t0 = bot.clk.t
    bot.sds[bad].fault(code)
    d = bot.ended(within=2)
    assert f"{bad}: fault {code}," in d["why"] or f"{bad} shows fault {code}," in d["why"]
    first = {p: next(t for t, c in bot.link(p).sent if t >= t0 and c == "x") for p in POS}
    assert max(first.values()) - t0 < 0.3
    bot.run(3)
    assert all(abs(s.v) < 0.005 for s in bot.sds.values())
    text = api.move_status(bot.fleet)["text"]
    assert f"FAULT: {bad}" in text and f"fault {code}" in text
    assert f"skid4 FAULT: {bad}" in report.fleet_status(bot.fleet.snapshot(), time.time(), False)
    for who in ("page", CHAT):
        bot.moves.set_chat("skid4", True)
        with pytest.raises(DriveRefused, match=f"{bad} shows fault {code}"):
            bot.go("straight", 0.3, 0.2, who=who)
    assert not [c for p in POS for _, c in bot.link(p).sent if "clear" in c]


def test_enable_off_and_on_clears_it_and_only_then_a_move_is_taken(bot):
    bot.sds["RF"].fault(1)
    bot.run(3)
    bot.refused("RF shows fault 1")
    bot.tx(enable=False)
    bot.run(3)
    bot.tx(enable=True)
    bot.run(4)
    assert bot.st("RF").flt == 0 and not bot.moves.view("skid4")["faults"]
    bot.go("straight", 0.3, 0.2)
    assert bot.ended()["why"] == "done"


@pytest.mark.parametrize("when", ["moving", "between"])
def test_a_fault_ends_the_whole_route(bot, when):
    bot.moves.start_route([("straight", 0.4, 0.3)] * 3, "the page", "page")
    if when == "between":
        assert bot.run(30, until=lambda: bot.moves.history["skid4"] and not bot.moves.running)
    else:
        bot.run(2)
    bot.sds["LR"].fault(1)
    assert bot.run(4, until=lambda: not bot.moves.routes)
    n = len(bot.moves.history["skid4"])
    bot.run(5)
    assert len(bot.moves.history["skid4"]) == n == 1 and not bot.moves.running
    end = bot.moves.route_history["skid4"][-1]
    assert "fault 1" in json.dumps(end, default=str) and "LR" in json.dumps(end, default=str)


# =============================================================================================== 3: why a chip started
@pytest.mark.parametrize("rst", ["POWERON", "BROWNOUT"])
def test_every_start_is_in_the_record_once(rst):
    st = NodeState(chip="D4:05:92:4B:5C:74")
    ev = feed(st, [ID9, R_LINE.format(ms=2000, rst=rst, boot=1)], t=100)
    ev += feed(st, [R_LINE.format(ms=4000, rst=rst, boot=1)], t=102)
    told = [e for e in ev if e.startswith("chip start: ")]
    assert len(told) == 1 and f"reset reason {rst}, boot count 1" in told[0]
    assert ("NOT A PLAIN POWER-ON" in told[0]) is (rst != "POWERON")
    mark = words.start_mark(st.__dict__)
    assert (mark is None) is (rst == "POWERON") and (mark is None or "BROWNOUT (boot count 1)" in mark)


def test_a_power_cycle_nobody_saw_is_a_new_start_although_ms_and_boot_do_not_tell():
    st = NodeState(chip="D4:05:92:4B:5C:74")
    feed(st, [ID9, R_LINE.format(ms=5000, rst="POWERON", boot=1)], t=100)
    ev = feed(st, [R_LINE.format(ms=60_000, rst="BROWNOUT", boot=1)], t=400)     # it started 340 s after the start we knew
    assert [e for e in ev if e.startswith("chip start: reset reason BROWNOUT")] and st.restarts == 1
    ev = feed(st, [R_LINE.format(ms=3_660_000, rst="BROWNOUT", boot=1)], t=4000.4)     # an hour on: the same start
    assert not [e for e in ev if e.startswith("chip start")] and st.restarts == 1


def test_a_restart_while_we_listen_is_recorded_with_its_reason(bot):
    bot.sds["LR"].restart("BROWNOUT")
    bot.run(5)
    told = [t for _, c, t in bot.fleet.events if c == CHIPS["LR"] and t.startswith("chip start: ")]
    assert len(told) == 2 and "POWERON" in told[0] and "BROWNOUT, boot count 2" in told[1]
    on_disk = [json.loads(x) for x in Path(bot.fleet.event_log).read_text(encoding="utf-8").splitlines()]
    assert any("reset reason BROWNOUT" in json.dumps(e) for e in on_disk)


def test_the_clock_being_set_is_an_event(monkeypatch):
    f = Fleet([])
    f.clock_once()
    real = time.time
    f.clock_once()
    assert not f.events
    monkeypatch.setattr(time, "time", lambda: real() + 54_000)
    f.clock_once()
    f.clock_once()
    assert len(f.events) == 1 and "its clock was set +54000 s" in f.events[0][2]


# =============================================================================================== 4: the drive mode switch
def test_off_at_the_start_and_nothing_can_be_sent(off):
    assert off.fleet.drive_on is False and off.fleet.moves is None
    off.tx(auto=True)
    off.run(4)
    with pytest.raises(DriveRefused, match="drive mode is off"):
        off.go("straight", 0.3, 0.2)
    with pytest.raises(PermissionError):
        off.fleet.drive_start(CHIPS["LF"], 0.2, "page")
    assert all(off.link(p).drive_limit is None and off.sent(p) == [] for p in POS)
    d = api.move(off.fleet, "straight", 0.3, 0.2)
    assert d["ok"] is False and "drive mode is off" in d["error" if "error" in d else "text"]


def test_on_and_a_move_and_off_again(off):
    opened = {p: off.link(p).opened_at for p in POS}
    off.fleet.drive_mode(True)
    assert off.fleet.drive_on and all(off.link(p).drive_limit == 0.5 and off.sent(p) == [] for p in POS)      # on sends nothing
    assert opened == {p: off.link(p).opened_at for p in POS}                                                  # and opens no port
    off.tx(auto=True)
    off.run(3)
    off.go("straight", 0.3, 0.2)
    assert off.ended()["why"] == "done"
    off.fleet.drive_mode(False)
    off.run(1)
    with pytest.raises(DriveRefused, match="drive mode is off"):
        off.go("straight", 0.3, 0.2)
    assert off.said("DRIVE MODE ON (switched on the page)") and off.said("DRIVE MODE off (switched on the page)")


def test_off_ends_a_running_move_with_an_x_to_every_wheel_and_then_nothing_goes_out(bot):
    bot.go("straight", 1.5, 0.3)
    bot.run(3)
    t0 = bot.clk.t
    bot.fleet.drive_mode(False)
    d = bot.ended(within=3)
    assert "drive mode was turned off on the page" in d["why"]
    assert all(bot.sent(p, t0) == ["x"] and bot.link(p).drive_limit is None for p in POS)
    bot.run(3)
    assert all(bot.sent(p, t0) == ["x"] and abs(bot.sds[p].v) < 0.005 for p in POS)
    assert "drive mode was turned off" in api.move_status(bot.fleet)["text"]


def test_off_ends_a_route_between_two_moves(bot):
    bot.moves.start_route([("straight", 0.3, 0.3)] * 2, "the page", "page")
    assert bot.run(30, until=lambda: bot.moves.history["skid4"] and not bot.moves.running)
    bot.fleet.drive_mode(False)
    bot.run(6)
    assert len(bot.moves.history["skid4"]) == 1 and not bot.moves.routes and not bot.moves.running


@pytest.mark.parametrize("name,act,why", [
    ("handover on", lambda r: r.tx(auto=True), "the handover switch is on"),
    ("transmitter off", lambda r: r.tx(on=False), "is the transmitter on"),
    ("turning", lambda r: setattr(r.st("RR"), "r_tps", 0.2) or setattr(r.st("RR"), "at_rest", lambda now: False), "not at rest"),
    ("quiet", lambda r: r.sds["LF"].go_silent(30), "LF")])
def test_on_is_refused(off, name, act, why):
    act(off)
    off.run(0.02 if name == "turning" else 4)
    with pytest.raises(DriveRefused, match=why):
        off.fleet.drive_mode(True)
    assert off.fleet.drive_on is False and all(off.link(p).drive_limit is None for p in POS if CHIPS[p] in off.fleet.links)
    assert off.said("drive mode NOT turned on")


def test_on_needs_a_node_and_a_drive_list():
    with pytest.raises(DriveRefused, match="no node is attached"):
        Fleet([], drive=DriveConfig(frozenset(), 0.5), drive_on=False).drive_mode(True)
    with pytest.raises(DriveRefused, match="bad file"):
        Fleet([], drive=None, drive_error="bad file").drive_mode(True)
    f = Fleet([], drive=DriveConfig(frozenset(), 0.5), read_only=True)
    with pytest.raises(DriveRefused):
        f.drive_mode(True)
    assert f.drive_on is False


def test_chat_may_ask_is_a_second_switch_and_off_with_the_first(off):
    off.moves.set_chat("skid4", True)
    assert off.moves.chat_may == {"skid4": False}               # not while drive mode is off
    off.fleet.drive_mode(True)
    assert off.moves.chat_may == {"skid4": False}
    off.moves.set_chat("skid4", True)
    off.fleet.drive_mode(False)
    off.fleet.drive_mode(True)
    assert off.moves.chat_may == {"skid4": False}


def test_a_chip_attached_later_follows_the_switch(off):
    link = off.link("RR")
    link.dead = True
    link.close()
    off.fleet.drive_mode(True)
    off.fleet.links.pop(CHIPS["RR"], None)
    off.fleet.scan_once()
    assert off.link("RR").drive_limit == 0.5 and off.link("RR").drive_seconds == off.fleet.drive_config.seconds


def test_no_route_and_no_tool_can_turn_it_on(off):
    web = routes(off.fleet)
    paths = [r.path for r in web.app.routes]
    assert not [p for p in paths if "mode" in p or "drive" in p or "chat" in p]
    face = (ROOT / "faces" / "fleet_mcp.py").read_text(encoding="utf-8")
    assert "drive_mode" not in face and "drive_mode" not in (ROOT / "hovernode_fleet" / "api.py").read_text(encoding="utf-8")
    assert web.post("/api/fleet/move/straight", params={"distance_m": 0.3, "speed": 0.2}, headers={"X-Fleet-Face": "mcp"}).json()["ok"] is False
    assert not off.moves.running


def test_the_service_starts_without_drive_mode():
    unit = (ROOT / "deploy" / "hovernode-fleet.service").read_text(encoding="utf-8")
    assert re.search(r"^Environment=FLEET_EXTRA=$", unit, re.M) and "--drive" not in unit


# =============================================================================================== 5: the texts
def test_no_text_in_force_says_the_old_power_rule():
    for f in ("deploy/README.md", "deploy/drive-session.sh", "README.md", "hovernode_fleet/page.py", "hovernode_fleet/pipower.py"):
        text = " ".join((ROOT / f).read_text(encoding="utf-8").replace("#", " ").split()).lower()
        assert "enable off" in text and "every battery plug out" not in text and "batteries are out" not in text, f
    assert "enable OFF and handover OFF" in pipower.WARNING


# =============================================================================================== 6: "done" is at the target
def test_wheels_rolled_away_after_their_0_are_not_done(bot):
    """27 Dec 2026, 12:24, move 3: RF and RR were at their targets, were told 0 and let their brakes go, and the robot rolled them
    12 cm back. The move said done."""
    bot.go("pivot", 90, 0.3)
    mv = bot.moves.running["skid4"]
    assert bot.run(40, until=lambda: all(w.zero for w in mv.wheels.values()))
    for p in ("RF", "RR"):
        s = bot.sds[p]
        s.pos -= 0.116 / GEO.circumference_m * s.cpr * (1 if s.pos > 0 else -1)
    d = bot.ended()
    assert d["why"] != "done" and "NOT where it was asked to go" in d["why"]
    assert re.search(r"RF 1[01]\d mm short", d["why"]) and re.search(r"RR 1[01]\d mm short", d["why"]) and "LF" not in d["why"]


def test_no_wheel_is_told_0_before_the_others(bot):
    """Until Task 14 a wheel that was there first stood, braked, and was dragged or rolled away while the others drove on."""
    bot.sds["RF"].slow = 0.03
    bot.go("straight", 0.6, 0.3)
    mv = bot.moves.running["skid4"]
    assert bot.run(20, until=lambda: any(w.zero for w in mv.wheels.values()))
    assert all(w.zero for w in mv.wheels.values())
    d, t0 = bot.ended(), mv.zero_at
    last = {p: [t for t, c in bot.link(p).sent if c[0] == "v" and float(c[2:])][-1] for p in POS}
    assert d["why"] == "done" and max(last.values()) <= t0 + 0.05


def test_not_done_ends_a_route(bot):
    bot.moves.start_route([("straight", 0.5, 0.3), ("straight", 0.5, 0.3)], "the page", "page")
    mv = bot.moves.running["skid4"]
    assert bot.run(40, until=lambda: all(w.zero for w in mv.wheels.values()))
    s = bot.sds["LR"]
    s.pos += 0.08 / GEO.circumference_m * s.cpr * (1 if s.pos > 0 else -1)
    bot.run(8)
    assert len(bot.moves.history["skid4"]) == 1 and "LR" in bot.moves.history["skid4"][0]["why"] and not bot.moves.routes


@pytest.mark.parametrize("speed", [0.1, 0.2, 0.3, 0.45, 0.5])
@pytest.mark.parametrize("slow", [None, "RF"])
def test_a_good_move_is_still_done_well_inside_the_limit(bot, speed, slow):
    if slow:
        bot.sds[slow].slow = 0.02
    bot.go("pivot", 60, speed)
    d = bot.ended()
    assert d["why"] == "done"
    assert not re.search(r"\d+ mm (short|too far)", d["why"]) and LIM.done_m == 0.05
