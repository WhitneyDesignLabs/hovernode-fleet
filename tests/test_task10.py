"""Task 10: interface 7, the dead-encoder cross-check, the recorder, and the time limit of one Start.
Stand-ins and recorded lines only; no real node is in these tests."""
import json
import re
import time
from pathlib import Path

import pytest

from hovernode_fleet import api, report, words
from hovernode_fleet.deadwheel import Rule, RuleError, Watch, load_rule
from hovernode_fleet.drive import DriveConfig, DriveConfigError, DriveRefused, load_config
from hovernode_fleet.fleet import Fleet, Found
from hovernode_fleet.node import NodeLink, NodeState
from hovernode_fleet.protocol import Parser, READ_LINES, RefusedLine, build_line, stop_words
from hovernode_fleet.recorder import RecordError, Recorder
from hovernode_fleet.standin import InProcessTransport, StandIn

from test_core_standin import Clock, make, run
from test_v5 import Lines

ROOT = Path(__file__).resolve().parents[1]
WHEELS = [("FF:FF:00:00:00:01", "LF", "left", "F"), ("FF:FF:00:00:00:02", "RF", "right", "R"),
          ("FF:FF:00:00:00:03", "LR", "left", "F"), ("FF:FF:00:00:00:04", "RR", "right", "R")]
# Real lines from the skid4 chips (node repo logs of 26 Dec 2026); R_V7 is a real R line with stop= and cap= changed
HEAD = "# stops list n=3 total=40 start=26 saved=1 | newest first; duty and speeds signed as on the R line"
ITEMS = ['# stoplist i=1 n=40 boot=25 ms=661182 code=10 flt=0 duty=+0.0 vt=+0.000 v=+0.000 mode=ibus sim=0 part=- why="radio lost"',
         '# stoplist i=2 n=36 boot=21 ms=545931 code=6 flt=3 duty=+3.8 vt=+0.052 v=-1.018 mode=ibus sim=0 part=B why="speed loop fault"',
         '# stoplist i=3 n=20 boot=3 ms=20000 code=20 flt=5 duty=-21.3 vt=-0.330 v=+0.012 mode=ibus sim=0 part=- why="stalled at the driving limit"']
LOGGED = "# STOP LOGGED n=24 code=5 (stall guard) flt=0 part=- duty=-30.0 vt=-0.571 v=+0.000 | t=162920 ms"
HANG_BACK = ('# HANG: loop() stood still for 812 ms (after "serial"); speed output cut 154819 us after its last pass (pin high in 0 '
             'of 64); stopped, safe start needed')
HANG_WDT = ("# HANG with the wheel driven: reset WDT | duty -6.9 % target -1.000 speed -0.966 turns/s mode 0 | cut by the "
            "chip's own watchdog (a reset)")
ID7 = ('# id chip=D4:05:92:41:96:54 fw=v2.14a-t104 iface=7 name="LR" machine="skid4" position="LR" side=left fwd_dir=F '
       'mode=ibus unlock=0')


def r7(ms=1000, stop=0, stops=0, flt=0, cap="13.0", duty="0.0", rst="POWERON", boot=1, vt="+0.000", arm=0):
    return (f"R ms={ms} duty={duty} tgt=0.0 cap={cap} pos=-814 cps=0 tps=0.00 | A e=427 d=- | B e=423 d=- | out=pwm-ok rst={rst} "
            f"boot={boot} dir=F brk=0 in=ibus sim=0 flt={flt} stop={stop} stops={stops} vt={vt} en=1 arm={arm} ph=idle rx=ok "
            f"rxsame=5 src=radio")


class Robot:
    """Four stand-ins as skid4 in a real Fleet, stepped by hand: the links' threads are not started."""

    def __init__(self, monkeypatch, tmp_path, script="straight", iface=7, drive=None, settings=None, record=None):
        self.opened = []
        monkeypatch.setattr(NodeLink, "start", lambda link, open_first=False: link.open())
        monkeypatch.setattr(NodeLink, "alive", property(lambda link: True))
        self.clk = Clock()
        self.sds = {p: StandIn(c, name=p, machine="skid4", position=p, side=s, fwd_dir=f, script=script, clock=self.clk,
                               iface=iface, settings=settings) for c, p, s, f in WHEELS}
        found = [Found(s.chip, (lambda s=s: InProcessTransport(s, clock=self.clk, wait_s=0)), standin=True)
                 for s in self.sds.values()]
        self.fleet = Fleet([lambda: found], clock=self.clk, drive=drive, event_log=tmp_path / "events.jsonl", recorder=record)
        for s in self.sds.values():
            s.poll(self.clk.t)
        self.fleet.scan_once()

    def st(self, p) -> NodeState:
        return self.fleet.nodes[self.sds[p].chip]

    def link(self, p) -> NodeLink:
        return self.fleet.links[self.sds[p].chip]

    def run(self, seconds, until=None):
        for i in range(int(round(seconds * 50))):
            self.clk.t += 0.02
            self.fleet.beats["page"] = self.clk.t
            for link in self.fleet.links.values():
                link.service()
            if i % 5 == 0:
                self.fleet.watch_once()
            if until and until():
                return True
        return False

    def said(self, p, start):
        return [t for _, t in self.st(p).events if t.startswith(start)]


# =========================================================================================== Part A: interface 7
def test_versions_spoken_are_5_and_7_and_nothing_else():
    for iface, ok in ((5, True), (6, False), (7, True), (8, False)):
        clk = Clock()
        st = NodeState(chip="D4:05:92:41:96:54")
        link = NodeLink(Lines(["", ID7.replace("iface=7", f"iface={iface}"), r7()]), st, clock=clk)
        link.open()
        link.splitter.synced = True
        run(clk, link, 1.0)                    # Task 12: lines are held for up to 0.7 s until one is certainly live
        assert st.iface_ok is ok and (st.mode == "ibus") is ok and st.unsupported == (0 if ok else 1), iface


@pytest.mark.parametrize("line,kind", [(HEAD, "stops_head"), (ITEMS[0], "stops_item"), (ITEMS[1], "stops_item"),
                                       (ITEMS[2], "stops_item"), ("# stops end", "stops_end"), (LOGGED, "stop_logged"),
                                       (HANG_BACK, "hang"), (HANG_WDT, "hang"), (ID7, "id"), (r7(), "R")])
def test_version_7_lines_match_whole_or_are_counted_as_torn(line, kind):
    p = Parser()
    p.iface = 7
    assert p.parse(line).kind == kind
    if kind != "stops_end":
        # a hang line ends in free text, so only its start can be held to a pattern
        for cut in (line[:len(line) // 2], line[:20] + line[27:]) + (() if kind == "hang" else (line + " x",)):
            assert p.parse(cut).kind in ("torn", "other"), cut


def test_a_version_6_stop_line_without_part_is_not_guessed():
    p = Parser()
    p.iface = 7
    assert p.parse("# STOP LOGGED n=24 code=5 (stall guard) flt=0 duty=-30.0 vt=-0.571 v=+0.000 | t=162920 ms").kind == "torn"


def test_the_stop_list_is_a_read_and_the_bench_commands_are_not_on_the_list():
    assert "stops" in READ_LINES and build_line("stops").data == b"stops\n"
    for bad in ("stops ", "stops 1", "stop", "hang", "hang 200", "hang hard", "cfg set cap 30"):
        with pytest.raises(RefusedLine):
            build_line(bad, configure=True, drive_limit=0.5)


def test_a_version_5_node_is_never_asked_for_what_it_does_not_know():
    clk = Clock()
    sd, st, link, events = make(clk, iface=5, script="idle")
    run(clk, link, 12)
    sent = {t for _, t in link.sent}
    assert "stops" not in sent and "cfg get cap" not in sent and not link.need_reads
    assert words.stop_list_lines({"iface": 5}) == ["this firmware keeps no stop list"]


def test_cap_follows_the_drive_and_is_no_event():
    clk = Clock()
    sd, st, link, events = make(clk, iface=7)
    seen = set()
    for i in range(1300):
        run(clk, link, 0.02)
        seen.add(st.cap)
        if i == 300:
            sd.command("x")                                  # not armed until the stick is back at neutral
    assert seen >= {13.0, 30.0} and st.cfg["cap"] == 30
    assert not [e for e in events if "cap" in e.lower() and not e.startswith("identity")], events
    duty = words.facts({"duty": st.duty, "cap": 13.0, "cfg": st.cfg}, 0)["duty"]
    assert duty[0].endswith("(limit in force 13, saved 30)") and duty[1] is False


@pytest.mark.parametrize("code,flt,text", [(20, 5, "stalled at the driving limit"), (21, 4, "turned backwards against the drive")])
def test_codes_20_and_21_stop_without_a_fault(code, flt, text):
    clk = Clock()
    sd, st, link, events = make(clk, iface=7)
    run(clk, link, 6)
    sd._fault(code, text, flt)
    run(clk, link, 1)
    assert st.stop == code and st.flt == 0 and st.hang_at is None
    assert any(e.startswith(f"stop: {text} (not latched: ready again") for e in events)
    assert any(e.startswith(f"STOP LOGGED n=1 code={code}: {text}; fault") for e in events)
    assert not any(e.startswith("fault: ") for e in events)
    run(clk, link, 12)                                       # the stick comes back to neutral: it drives again
    assert st.arm is True


def test_every_new_code_has_words():
    assert "HUNG" in stop_words(22) and "restarted" in stop_words(23)
    assert stop_words(24) == "code 24 (not in contract v5, 7, 9 and 10)"      # version 8 is on hold: not planned on


def test_the_stop_list_is_read_whole_at_rest_and_shown():
    clk = Clock()
    sd, st, link, events = make(clk, iface=7)
    run(clk, link, 6)
    sd.command("x")                                          # a stop while it drives forward
    run(clk, link, 5)
    assert st.stop_list and st.stop_list[0]["code"] == 1 and st.stop_total == 1
    text = "\n".join(words.stop_list_lines({**st.__dict__}))
    assert "x on USB (code 1)" in text and "speed +0.5" in text       # the machine's sign: LF counts down going forward
    n = {**st.__dict__, "events": list(st.events)}
    out = report.node_events([n], "LF", 5)
    assert "stops kept in the chip: last 1 of 1" in out and "x on USB (code 1)" in out


def test_the_stop_list_is_never_asked_for_while_the_wheel_drives():
    clk = Clock()
    sd, st, link, events = make(clk, iface=7, script="straight")
    asked = []
    for _ in range(3100):
        n = len(link.sent)
        run(clk, link, 0.01)
        asked += [abs(sd.vt) + abs(sd.v) for _, t in link.sent[n:] if t == "stops"]
    assert asked and max(asked) < 0.01


def test_a_torn_stop_list_is_not_used_and_asked_for_again_three_times_at_most():
    clk = Clock()
    st = NodeState(chip="D4:05:92:41:96:54")
    now = 100.0
    p = Parser()
    p.iface = 7
    for ln in [ID7, HEAD, ITEMS[0], ITEMS[2], "# stops end"]:        # the middle one was lost
        _, ev = st.apply(p.parse(ln), now)
    assert st.stop_list is None and ev == ["the stop list came incomplete: not used"]
    for ln in [HEAD, *ITEMS, "# stops end"]:
        _, ev = st.apply(p.parse(ln), now)
    assert len(st.stop_list) == 3 and st.stop_total == 40 and ev == []
    sd, st2, link, events = make(clk, iface=7, script="idle")
    real = sd._stops_cmd
    sd._stops_cmd = lambda: sd._emit("# stops list n=2 total=2 start=1 saved=1 | newest first; duty and speeds signed as on "
                                     "the R line") or sd._emit("# stops end")
    run(clk, link, 40)
    assert sum(1 for _, t in link.sent if t == "stops") == 3 and st2.stop_list is None
    assert real


# ------------------------------------------------------------------------------------- code 22: a mark of its own
def test_a_hang_that_comes_back_is_one_event_and_a_mark_of_its_own():
    clk = Clock()
    sd, st, link, events = make(clk, iface=7)
    run(clk, link, 6)
    sd.hang()
    run(clk, link, 2)
    said = [e for e in events if e.startswith("HANG (stop code 22)")]
    assert len(said) == 1 and "Tell the node side" in said[0] and "after this program opened its port" in said[0]
    assert st.hang_at and any(m.startswith("HANG SEEN (stop code 22)") for m in report.marks(st.__dict__))
    assert any("THE NODE'S PROGRAM HUNG" in e and e.startswith("stop: ") for e in events)    # the stop is told too


def test_a_hang_that_restarts_the_chip_is_found_in_the_stop_list():
    clk = Clock()
    sd, st, link, events = make(clk, iface=7)
    run(clk, link, 26)                                        # one pass of the script: the list has been read at rest
    assert st.stop_total == 0
    run(clk, link, 9)
    sd.hang(comes_back=False)
    run(clk, link, 6)
    assert st.stop == 0 and st.rst == "WDT"
    assert len([e for e in events if e.startswith("HANG (stop code 22)")]) == 1 and st.hang_at


def test_stop_22_already_there_when_the_port_opens_is_marked():
    st = NodeState(chip="x", attached_at=100.0)
    p = Parser()
    _, ev = st.apply(p.parse(r7(stop=22, stops=1)), 100.4)
    assert ev[0].startswith("HANG (stop code 22)") and "0.4 s after this program opened its port" in ev[0]


def test_an_old_hang_in_the_list_is_shown_but_not_marked():
    st = NodeState(chip="x")
    p = Parser()
    old = ITEMS[2].replace("code=20 flt=5", "code=22 flt=0").replace("stalled at the driving limit", "program hang")
    for ln in [ID7, r7(rst="POWERON"), HEAD, ITEMS[0], ITEMS[1], old, "# stops end"]:
        _, ev = st.apply(p.parse(ln), 100.0)
    assert st.hang_at is None and ev == []
    assert "PROGRAM HANG (code 22)" in "\n".join(words.stop_list_lines(st.__dict__))


# =========================================================================================== Part B: the cross-check
def test_the_config_file_is_the_program_s_own_numbers_with_a_reason_each():
    path = ROOT / "config" / "deadwheel.json"
    assert load_rule(path) == Rule()
    d = json.loads(path.read_text(encoding="utf-8"))
    assert all(f"_{k}" in d for k in d if not k.startswith("_"))


@pytest.mark.parametrize("bad", [{"seconds": 0}, {"seconds": True}, {"push_pct": "5"}, {"counts_alive": 1}, {"second": 3},
                                 {"node_gave_up": 1}, {"others_turning": 0}, [1]])
def test_a_bad_rule_file_is_refused(tmp_path, bad):
    (tmp_path / "r.json").write_text(json.dumps(bad))
    with pytest.raises(RuleError):
        load_rule(tmp_path / "r.json")


def test_straight_run_with_one_dead_wheel_fires(monkeypatch, tmp_path):
    bot = Robot(monkeypatch, tmp_path)
    bot.sds["LF"].encoder_dead = True
    bot.run(3.5)
    t0 = bot.clk.t
    assert bot.run(10, until=lambda: bot.st("LF").dead)
    took = bot.clk.t - t0
    text = bot.st("LF").dead["text"]
    assert re.fullmatch(r"LF: pushed but no counts (for 3 s|until its own node gave up \(stop code 5\)): encoder or stuck wheel\. "
                        r"Enable OFF before lifting the robot or reaching near that wheel\.", text)
    assert took < 4.5
    assert not any(bot.st(p).dead for p in ("RF", "LR", "RR"))
    assert bot.said("LF", "WHEEL CHECK: ") == ["WHEEL CHECK: " + text]
    status = report.fleet_status(bot.fleet.snapshot(), time.time(), False)
    assert f"skid4 WARNING: {text}" in status and status.count(text) == 2


def test_at_speed_the_node_gives_up_first_and_the_timer_alone_would_miss_it(monkeypatch, tmp_path):
    """Why the rule has its second half: at 0.66 turns/s (the top of SLOW) the node's stall guard ends the push before 3 s are over."""
    bot = Robot(monkeypatch, tmp_path)
    bot.fleet.watch = Watch(Rule(node_gave_up=False))
    bot.sds["LF"].encoder_dead = True
    bot.run(20)
    assert bot.st("LF").stop == 5 and bot.st("LF").dead is None
    assert abs(bot.st("RF").speed(bot.clk.t)["wire"]) > 0.4


def test_slow_run_with_one_dead_wheel_fires_on_the_timer(monkeypatch, tmp_path):
    monkeypatch.setitem(__import__("hovernode_fleet.standin.node", fromlist=["SCRIPTS"]).SCRIPTS, "slow",
                        [(3, 0.0, 0.0), (20, 0.15, 0.15), (3, 0.0, 0.0)])
    bot = Robot(monkeypatch, tmp_path, script="slow")
    bot.sds["RR"].encoder_dead = True
    assert bot.run(14, until=lambda: bot.st("RR").dead)
    assert "for 3 s" in bot.st("RR").dead["text"]


@pytest.mark.parametrize("stalled_s", [0.5, 1.0, 1.8, 2.5])
def test_a_pivot_from_standstill_with_a_wheel_stalled_for_a_while_does_not_fire(monkeypatch, tmp_path, stalled_s):
    bot = Robot(monkeypatch, tmp_path, script="pivot")
    bot.sds["LR"].stuck = True
    bot.run(3.02 + stalled_s)
    bot.sds["LR"].stuck = False
    bot.run(20)
    assert not any(bot.st(p).dead for p in bot.sds)
    assert bot.st("LR").stop != 5


def test_the_robot_lifted_with_one_drum_missing_fires(monkeypatch, tmp_path):
    """In the air every wheel is free: three follow the stick, the one without a drum races and shows nothing."""
    bot = Robot(monkeypatch, tmp_path)
    bot.sds["RR"].encoder_dead = True
    assert bot.run(9, until=lambda: bot.st("RR").dead)
    assert bot.sds["RR"].true_v == 0 or abs(bot.sds["RR"].true_v) > 1
    assert bot.st("RR").r_tps == 0 and bot.st("RR").dead["text"].startswith("RR: pushed but no counts")


def test_a_real_wheel_held_by_hand_and_freed_does_not_fire():
    """The LF node's own lines of 26 Dec (Task 103), played at their own times, with two other wheels turning."""
    lf = NodeState(chip="LF", machine="skid4", position="LF", iface=7, connected=True, cpr=328, attached_at=0.0)
    others = [NodeState(chip=c, machine="skid4", position=c, iface=7, connected=True, attached_at=0.0) for c in ("RF", "RR")]
    p, w, longest, fired = Parser(), Watch(), 0.0, []
    for ln in (ROOT / "tests/data/lf_held_2026-12-26.txt").read_text(encoding="utf-8").splitlines():
        if ln.startswith("#"):
            continue
        d = p.parse(ln.split(" < ", 1)[1])
        now = float(d.fields["ms"]) / 1000
        lf.apply(d, now)
        for o in others:
            o.pos, o.duty, o.r_tps, o.r_at, o.stops = int(now * 100), 4.0, 0.5, now, 0
            o.l_at = None
        fired += w.step(now, [lf, *others])
        longest = max(longest, w.tracks["LF"].pushed_s if "LF" in w.tracks else 0)
    assert fired == [] and 2.0 < longest < 3.0, longest


@pytest.mark.parametrize("case", ["one other turning", "not pushed", "another machine", "flicker of 2 counts", "quiet node"])
def test_when_the_rule_stays_silent_or_still_sees_it(case):
    def node(c, machine="skid4"):
        return NodeState(chip=c, machine=machine, position=c, iface=7, connected=True, attached_at=0.0, stops=0)
    a, b, c = node("LF"), node("RF"), node("LR", "other" if case == "another machine" else "skid4")
    w, out, now = Watch(), [], 0.0
    for i in range(80):
        now += 0.1
        for n, v in ((b, 0.5), (c, 0.0 if case == "one other turning" else 0.5)):
            n.pos, n.duty, n.r_tps, n.r_at = int(now * v * 328), 4.0, v, now
        a.pos, a.r_tps = 1000 + (i % 3 if case == "flicker of 2 counts" else 0), 0.01
        a.duty = 2.0 if case == "not pushed" else 15.0
        a.r_at = 0.1 if case == "quiet node" else now
        out += w.step(now, [a, b, c])
        if out:
            break
    assert bool(out) is (case == "flicker of 2 counts"), out


def test_the_mark_goes_when_the_wheel_shows_counts_or_the_operator_clears_it(monkeypatch, tmp_path):
    bot = Robot(monkeypatch, tmp_path)
    bot.sds["LF"].encoder_dead = True
    assert bot.run(10, until=lambda: bot.st("LF").dead)
    bot.run(3)                                                # the script still drives; nothing clears it by itself
    assert bot.st("LF").dead
    bot.sds["LF"].restart()                                   # a restart is no proof: its count starts at 0 again
    bot.run(3)
    assert bot.st("LF").dead
    bot.fleet.clear_mark(bot.sds["LF"].chip, "dead")
    assert bot.st("LF").dead is None and bot.said("LF", "WHEEL CHECK: mark cleared by the operator")
    bot.run(20)
    assert bot.run(26, until=lambda: bot.st("LF").dead)       # still dead: it comes back on the next drive
    bot.sds["LF"].encoder_dead = False                        # a new drum
    assert bot.run(40, until=lambda: not bot.st("LF").dead)
    assert bot.said("LF", "WHEEL CHECK: mark cleared: it has shown counts again")


HANDOVER = {"ibus_auto": "6", "ibus_range": "0", "speed_max": "1", "mode": "ibus"}


def test_the_brain_stops_driving_that_machine_and_does_not_start_again(monkeypatch, tmp_path):
    chips = [c for c, *_ in WHEELS]
    bot = Robot(monkeypatch, tmp_path, script="idle", settings=HANDOVER, drive=DriveConfig(frozenset(chips), 0.5, 60))
    bot.run(5)
    for s in bot.sds.values():
        s.tx_auto = True
    bot.run(4)
    bot.sds["LF"].encoder_dead = True
    for c in chips:
        bot.fleet.drive_start(c, 0.3, "page")
    assert bot.run(10, until=lambda: bot.st("LF").dead)
    bot.run(0.2)
    assert all(link.drive is None for link in bot.fleet.links.values())
    # LF's own node had given up by itself just before or at the mark; the other three were stopped by the fleet
    for p in ("RF", "LR", "RR"):
        stops = bot.said(p, "brain drive: stop: ")
        assert len(stops) == 1 and "skid4 has a wheel mark (LF: pushed but no counts)" in stops[0]
        assert [t for _, t in bot.link(p).sent][-1] == "x"
    bot.run(5)
    for c in chips:
        with pytest.raises(DriveRefused, match="has a wheel mark"):
            bot.fleet.drive_start(c, 0.3, "page")
    bot.fleet.clear_mark(chips[0], "dead")
    bot.run(3)
    assert all(link.drive is None for link in bot.fleet.links.values())       # clearing starts nothing
    bot.fleet.drive_start(chips[1], 0.3, "page")


def test_a_wheel_the_radio_drives_is_sent_nothing(monkeypatch, tmp_path):
    chips = [c for c, *_ in WHEELS]
    bot = Robot(monkeypatch, tmp_path, drive=DriveConfig(frozenset(chips), 0.5))
    bot.sds["LF"].encoder_dead = True
    assert bot.run(12, until=lambda: bot.st("LF").dead)
    bot.run(3)
    sent = {t for link in bot.fleet.links.values() for _, t in link.sent}
    assert sent <= READ_LINES


# =========================================================================================== Part C: the recorder
def drive_recorded(monkeypatch, tmp_path, seconds=12, **kw):
    kw.setdefault("free", lambda: 10**12)                    # not the room of the machine the tests run on (the Pi's /tmp is small)
    rec = Recorder(tmp_path / "recordings", "abc1234", **kw)
    bot = Robot(monkeypatch, tmp_path, record=rec)
    rec.clock = bot.clk
    bot.run(26.5)                                             # one pass of the script: the settings have been read
    rec.before = {p: (bot.st(p).by_kind["R"], bot.st(p).by_kind["C"]) for p in bot.sds}
    name = bot.fleet.record_start("skid4")
    bot.sds["LF"].encoder_dead = True
    bot.run(seconds)
    return rec, bot, name


def finish(rec, bot):
    a = rec.active["skid4"]
    bot.fleet.record_stop("skid4")
    assert a.done.wait(5)
    return a


def test_a_recording_keeps_every_whole_r_and_c_line_with_the_pi_s_times(monkeypatch, tmp_path):
    rec, bot, name = drive_recorded(monkeypatch, tmp_path)
    before = {p: (bot.st(p).by_kind["R"], bot.st(p).by_kind["C"]) for p in bot.sds}
    finish(rec, bot)
    assert re.fullmatch(r"skid4_\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d\.jsonl", name)
    rows = [json.loads(x) for x in (tmp_path / "recordings" / name).read_text(encoding="utf-8").splitlines()]
    h, end = rows[0], rows[-1]
    assert h["k"] == "header" and h["machine"] == "skid4" and h["program"] == "abc1234" and end["k"] == "end"
    assert [n["n"] for n in h["nodes"]] == ["LF", "RF", "LR", "RR"]
    assert all(n["fw"] == "v2.14a-t104" and n["iface"] == 7 and n["settings"]["cap"] == 30 and n["settings"]["kp"] == 1.14
               for n in h["nodes"])
    p = Parser()
    p.iface = 7
    for d in rows[1:-1]:
        assert {"m", "w", "n"} <= set(d) and ("l" in d) != ("e" in d)
        if "l" in d:
            assert p.parse(d["l"]).kind in ("R", "C")
    ms = [d["m"] for d in rows[1:-1] if "l" in d]
    assert ms == sorted(ms) and h["mono"] <= ms[0]
    for pos in bot.sds:
        got = [sum(1 for d in rows if d.get("n") == pos and d.get("l", "").startswith(k)) for k in ("R ", "C ")]
        assert got == [b - a for a, b in zip(rec.before[pos], before[pos])] and min(got) > 5      # every one
    assert any(d.get("e", "").startswith("WHEEL CHECK: LF: pushed") for d in rows)
    assert any(d.get("e", "").startswith("stop: the stall guard") for d in rows)
    assert end["why"] == "Stop on the page" and end["lost"] == 0


def test_the_summary_says_speeds_stops_and_marks(monkeypatch, tmp_path):
    rec, bot, name = drive_recorded(monkeypatch, tmp_path)
    finish(rec, bot)
    out = api.recordings(bot.fleet, name)
    assert out["ok"] and "12 s" not in out["text"]
    t = out["text"]
    assert "0:12, " in t and "1 stop(s), 1 dead-encoder mark(s) in all" in t and "at abc1234" in t
    assert re.search(r"RF: top speed \+0\.\d\d turns/s \(machine sign", t) and "LF: top speed +0.00" in t
    assert "DEAD-ENCODER MARK: LF: pushed but no counts" in t
    lst = api.recordings(bot.fleet)["text"]
    assert lst.startswith("1 recording(s)") and name in lst and "0:12" in lst
    whole = rec.summary(name)
    p = tmp_path / "recordings" / name                        # the same summary, counted again from a file cut off short
    body = p.read_text(encoding="utf-8").splitlines()[:-1]
    (p.parent / "cut.jsonl").write_text("\n".join(body) + '\n{"m":1,"w', encoding="utf-8")
    cut = rec.summary("cut.jsonl")
    assert cut["why"] is None and {n: d["top"] for n, d in cut["nodes"].items()} == {
        n: d["top"] for n, d in whole["nodes"].items()}
    assert "cut off" in api.recordings(bot.fleet, "cut.jsonl")["text"]
    assert "no end line" in api.recordings(bot.fleet)["text"]


@pytest.mark.parametrize("kw,why", [({"limit_s": 5.0}, "the limit of"), ({"limit_bytes": 20_000}, "the limit of 0.02 MB")])
def test_a_recording_stops_by_itself(monkeypatch, tmp_path, kw, why):
    rec, bot, name = drive_recorded(monkeypatch, tmp_path, **kw)
    t_end = time.time() + 5
    while rec.active and time.time() < t_end:
        time.sleep(0.05)
    assert not rec.active and why in rec.summary(name)["why"]
    assert any(c == "skid4" and "ended: the limit" in t for _, c, t in bot.fleet.events)


def test_starting_is_refused_in_plain_words(monkeypatch, tmp_path):
    rec, bot, name = drive_recorded(monkeypatch, tmp_path, seconds=1)
    with pytest.raises(RecordError, match="already being recorded"):
        bot.fleet.record_start("skid4")
    with pytest.raises(RecordError, match="no node of other is attached"):
        bot.fleet.record_start("other")
    bot.fleet.recorder.close()
    assert rec.summary(name)["why"] == "the fleet program stopped"
    rec.free = lambda: 1000
    with pytest.raises(RecordError, match="free on the card"):
        bot.fleet.record_start("skid4")
    with pytest.raises(LookupError):
        Fleet([]).record_start("skid4")
    assert api.recordings(Fleet([]))["ok"] is False


@pytest.mark.parametrize("bad", ["../events.jsonl", "..\\events.jsonl", "/etc/passwd", "x", "", "a/b.jsonl", "%2e%2e.jsonl"])
def test_no_other_file_can_be_asked_for(tmp_path, bad):
    (tmp_path / "events.jsonl").write_text("{}")
    rec = Recorder(tmp_path / "recordings")
    (tmp_path / "recordings").mkdir()
    with pytest.raises(RecordError):
        rec.path(bad)


def test_a_slow_card_never_holds_up_a_link(monkeypatch, tmp_path):
    """The links only queue: with the writer stuck, a line is handed over at once, and what does not fit is counted."""
    monkeypatch.setattr("hovernode_fleet.recorder.QUEUE_MAX", 50)
    rec, bot, name = drive_recorded(monkeypatch, tmp_path, seconds=0.1)
    a = rec.active["skid4"]
    a._write = lambda d, real=a._write: (time.sleep(0.4), real(d))
    t0 = time.perf_counter()
    for i in range(500):
        rec.line(bot.st("RF"), r7(ms=i), i, i)
    assert time.perf_counter() - t0 < 0.3 and a.lost > 300
    del a._write
    a.q.clear()
    finish(rec, bot)
    assert rec.summary(name)["lost"] == a.lost


def test_the_file_routes(monkeypatch, tmp_path):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    rec, bot, name = drive_recorded(monkeypatch, tmp_path, seconds=3)
    app = FastAPI()
    api.register(app, bot.fleet)
    web = TestClient(app)
    assert web.get(f"/api/fleet/recordings/{name}").status_code == 400            # still running
    finish(rec, bot)
    got = web.get(f"/api/fleet/recordings/{name}")
    assert got.status_code == 200 and got.content == (tmp_path / "recordings" / name).read_bytes()
    assert name in got.headers["content-disposition"]
    assert web.get("/api/fleet/recordings/nothing.jsonl").status_code == 400
    assert web.get("/api/fleet/recordings/..%2Fevents.jsonl").status_code in (400, 404)
    assert web.get("/api/fleet/recordings", params={"name": name}).json()["ok"]
    assert web.get("/api/fleet/info").json()["ifaces"] == [5, 7, 9, 10]


# =========================================================================================== Part D: 30 s for one Start
def test_one_start_ends_by_itself_as_stop_does(monkeypatch, tmp_path):
    chip = WHEELS[0][0]
    bot = Robot(monkeypatch, tmp_path, script="idle", settings=HANDOVER, drive=DriveConfig(frozenset({chip}), 0.5))
    bot.run(5)
    bot.sds["LF"].tx_auto = True
    bot.run(4)
    bot.fleet.drive_start(chip, 0.3, "page")
    bot.run(10)
    view = next(n for n in bot.fleet.snapshot() if n["chip"] == chip)["drive"]
    assert view["seconds"] == 30 and 19.5 < view["left"] < 20.5
    bot.run(19.5)
    assert bot.link("LF").drive is not None
    t = bot.clk.t
    assert bot.run(2, until=lambda: bot.link("LF").drive is None) and bot.clk.t - t < 0.7
    bot.run(3)
    stop = bot.said("LF", "brain drive: stop: ")
    assert len(stop) == 1 and "the time limit of 30 s for one Start is up" in stop[0] and stop[0].endswith("Sent x")
    motion = [c for _, c in bot.link("LF").sent if c == "x" or c.startswith("v ")]
    assert motion.count("x") == 1 and motion[-1] == "x" and abs(bot.sds["LF"].v) < 0.01
    bot.fleet.drive_start(chip, 0.3, "page")                  # a new Start is a new 30 s
    assert bot.link("LF").drive.started == bot.clk.t


def test_the_limit_is_in_the_config_file(tmp_path):
    c = load_config(ROOT / "config" / "drive.json")
    assert c.seconds == 30 and c.limit == 0.5 and len(c.chips) == 5
    base = {"limit_turns_s": 0.5, "chips": []}
    f = tmp_path / "d.json"
    f.write_text(json.dumps(base))
    assert load_config(f).seconds == 30                       # left out: 30 s, never "no limit"
    for bad in (0, -1, 301, "30", True, None):
        f.write_text(json.dumps({**base, "start_limit_s": bad}))
        with pytest.raises(DriveConfigError):
            load_config(f)


def test_the_node_s_stop_counts_even_when_the_others_have_halted_and_a_stale_push_does_not():
    def node(c):
        return NodeState(chip=c, machine="skid4", position=c, iface=7, connected=True, attached_at=0.0, stops=0)
    a, b, c = node("LF"), node("RF"), node("LR")
    w, now, out = Watch(), 0.0, []
    for i in range(60):                      # 2 s pushed with R lines every 0.5 s, then nothing for 2 s, as an idle node does
        now += 0.1
        if i % 5 == 0 and now <= 2.2:
            a.pos, a.duty, a.r_tps, a.r_at = 1000, 25.0, 0.0, now
        for n in (b, c):
            v = 0.5 if now <= 2.4 else 0.0
            n.pos, n.duty, n.r_tps, n.r_at = int(now * v * 328), 4.0, v, now
        out += w.step(now, [a, b, c])
    assert out == [] and w.tracks["LF"].pushed_s == pytest.approx(2.0)
    a.duty, a.r_at, a.stop, a.stops = 0.0, now, 5, 1
    out = w.step(now, [a, b, c])
    assert [x[:2] for x in out] == [("LF", "mark")] and "its own node gave up (stop code 5)" in out[0][2]
