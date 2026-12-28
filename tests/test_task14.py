"""Task 14: interface 10 (v2.17). A fault stop no longer latches and the wheel arms again by itself, so the Pi must end the move for all
four and never drive that wheel again by itself. The node's lines are the texts of its contract, section 17; no real node is here."""
import json
import time

import pytest

from hovernode_fleet import api, report, words
from hovernode_fleet.drive import CHAT, DriveRefused
from hovernode_fleet.node import NodeState
from hovernode_fleet.protocol import Parser

from test_task12 import CHIPS, POS, Robot

ID10 = ('# id chip=D4:05:92:4B:5C:74 fw=v2.17-t111 iface=10 name="RF" machine="skid4" position="RF" side=right fwd_dir=R mode=ibus '
        'unlock=0')
R10 = ("R ms={ms} duty=0.0 tgt=0.0 cap=30.0 pos=5910 cps=0 tps=0.00 | A e=17033 d=49 | B e=17035 d=51 | out=pwm-ok rst=POWERON boot=1 "
       "dir=R brk=0 in=ibus sim=0 flt={flt} stop={stop} stops={stops} vt=+0.000 en=1 arm={arm} ph=idle rx=same rxsame=91678 src=radio"
       " last={last} faults={faults} tries={tries}")
LOGGED = "# STOP LOGGED n=81 code={code} ({why}) flt={flt} part=- duty=+2.4 vt=+0.070 v=+0.220 | t=801367 ms"
SAID = ("# STOP speed loop fault: runaway (speed 73 counts/s, limit 68; driven its way): duty 0, ready again with the throttle at neutral "
        "and the wheel at rest (1 of 3 in a minute)")
KINDS = {1: "count lost", 2: "quadrature error burst", 3: "runaway", 4: "turned backwards", 5: "stalled"}


def r10(ms=2000, flt=0, stop=0, stops=0, arm=1, last=0, faults=0, tries=0):
    return R10.format(**locals())


class Chip:
    """One NodeState fed line by line, one second apart."""

    def __init__(self):
        self.st, self.parser, self.t, self.ev = NodeState(chip="D4:05:92:4B:5C:74"), Parser(), 100.0, []
        self.feed(ID10)
        self.parser.iface = self.st.iface

    def feed(self, *lines):
        for ln in lines:
            self.t += 0.1
            self.ev += self.st.apply(self.parser.parse(ln), self.t, 1000 + self.t)[1]
        return self.st


@pytest.fixture
def bot(monkeypatch, tmp_path):
    return Robot(monkeypatch, tmp_path, iface=10)


# ================================================================================================ the lines
def test_the_status_line_of_interface_10_is_read():
    st = Chip().feed(r10(flt=0, stop=6, stops=2, last=3, faults=2, tries=1))
    assert st.iface_ok and st.flt == 0 and st.arm is True
    assert (st.last_fault, st.faults, st.tries) == (3, 2, 1)
    assert "runaway" in words.facts(st.__dict__ | {"speed": {}}, 0)["fault"][0]


@pytest.mark.parametrize("iface,line,kind", [
    (10, r10(), "R"), (10, r10().split(" last=")[0], "torn"), (10, r10()[:-1], "torn"), (10, r10().split(" tries=")[0], "torn"),
    (9, r10(), "torn"), (9, r10().split(" last=")[0], "R"), (None, r10(), "R"), (None, r10().split(" last=")[0], "R")])
def test_the_new_words_belong_to_version_10_only(iface, line, kind):
    p = Parser()
    p.iface = iface
    assert p.parse(line).kind == kind


# ================================================================================================ the record of a wheel's own stops
@pytest.mark.parametrize("order", ["own line first", "status first", "own line lost", "status late"])
def test_one_stop_is_counted_once_whichever_line_tells_it(order):
    c = Chip()
    c.feed(r10())
    logged = LOGGED.format(code=6, why="speed loop fault", flt=3)
    after = r10(ms=2500, stop=6, stops=1, arm=0, last=3, faults=1, tries=1)
    early = r10(ms=2400, stop=0, stops=0, arm=0, last=3, faults=1, tries=1)
    c.feed(*{"own line first": [SAID, logged, after], "status first": [early, SAID, logged, after], "own line lost": [after],
             "status late": [SAID, logged, r10(ms=9000, stop=6, stops=1, last=3, faults=1, tries=1)]}[order])
    c.feed(r10(ms=9500, stop=6, stops=1, arm=1, last=3, faults=1, tries=1))
    st = c.st
    assert st.own_count == 1 and st.own_locked == 0 and st.arm is True and st.flt == 0
    e = st.own_stops[-1]
    assert (e["code"], e["flt"], e["tries"], e["locked"]) == (6, 3, 1, False)
    assert [t for t in c.ev if t.startswith("stop: ") and "runaway" in t and "not latched" in t]
    lines = words.own_stop_lines([st.__dict__])
    assert "RF 1" in lines[0] and "RF: runaway, 1 of 3 in a minute" in lines[1] and "ready again" in lines[1]


def test_two_stops_between_two_status_lines_are_two():
    c = Chip()
    c.feed(r10(), r10(ms=9000, stop=6, stops=2, last=1, faults=2, tries=2))
    assert c.st.own_count == 2


def test_the_third_locks_and_is_said_so():
    c = Chip()
    c.feed(r10())
    for k in (1, 2, 3):
        c.feed(LOGGED.format(code=6, why="speed loop fault", flt=1),
               r10(ms=2000 + k * 1000, flt=int(k == 3), stop=6, stops=k, arm=int(k < 3), last=1, faults=k, tries=k))
    assert c.st.own_count == 3 and c.st.own_locked == 1
    lines = words.own_stop_lines([c.st.__dict__])
    assert "RF 3 (1 locked)" in lines[0] and "LOCKED: enable off and on" in lines[1] and "2 of 3" in lines[2] and "LOCKED" not in lines[2]


@pytest.mark.parametrize("code,why,flt,said", [(20, "stalled at the driving limit", 5, "stalled at the driving limit"),
                                               (21, "turned backwards against the drive", 4, "turned backwards against the drive"),
                                               (5, "stall guard", 0, "stall guard")])
def test_the_stops_that_never_lock_are_in_the_record_too(code, why, flt, said):
    c = Chip()
    n = int(code != 5)
    c.feed(r10(), LOGGED.format(code=code, why=why, flt=flt), r10(ms=2500, stop=code, stops=1, last=flt, faults=n, tries=n),
           r10(ms=3500, stop=code, stops=1, last=flt, faults=n, tries=n))
    assert c.st.own_count == 1 and said in words.own_stop_lines([c.st.__dict__])[1] and " of 3" not in words.own_stop_lines([c.st.__dict__])[1]


def test_what_a_hand_or_the_pi_stops_is_not_in_the_record():
    c = Chip()
    c.feed(r10())
    for k, (code, why) in enumerate([(1, "x on USB"), (11, "enable off"), (18, "handover switch"), (10, "radio lost"), (2, "USB watchdog")], 1):
        c.feed(LOGGED.format(code=code, why=why, flt=0), r10(ms=2000 + 500 * k, stop=code, stops=k))
    assert c.st.own_count == 0 and words.own_stop_lines([c.st.__dict__]) == []


def test_a_restart_begins_the_nodes_count_again_and_keeps_ours():
    c = Chip()
    c.feed(r10(), r10(ms=9000, stop=6, stops=1, last=1, faults=1, tries=1))
    c.feed(r10(ms=300), r10(ms=2000, stop=6, stops=1, last=1, faults=1, tries=1))
    assert c.st.own_count == 2 and c.st.faults == 1


def test_scott_drives_by_radio_and_the_page_and_the_status_show_it(bot):
    bot.tx(auto=False)
    bot.run(3)
    for p, f in (("RF", 1), ("LF", 3), ("RF", 1)):
        bot.sds[p].fault(f)
        bot.run(4)
        assert bot.st(p).flt == 0 and bot.st(p).arm
    text = report.fleet_status(bot.fleet.snapshot(), time.time(), False)
    assert "LF 1, RF 2, LR 0, RR 0" in text and "RF: count lost, 2 of 3 in a minute" in text and "LF: runaway, 1 of 3" in text
    assert "FAULT:" not in text
    assert not [c for p in POS for _, c in bot.link(p).sent if c[0] in "vx"]               # nothing is sent while the radio drives


# ================================================================================================ the Pi's moves
def after(bot, t0):
    return {p: [c for t, c in bot.link(p).sent if t >= t0 and (c[0] == "v" or c == "x")] for p in POS}


@pytest.mark.parametrize("bad", POS)
@pytest.mark.parametrize("flt", [1, 3, 4, 5])
def test_any_wheels_stop_ends_the_move_for_all_four_and_nothing_drives_again(bot, bad, flt):
    bot.go("straight", 1.5, 0.3)
    bot.run(3)
    t0 = bot.clk.t
    bot.sds[bad].fault(flt)
    d = bot.ended(within=2)
    assert bad in d["why"] and KINDS[flt] in d["why"]
    first = {p: next(t for t, c in bot.link(p).sent if t >= t0 and c == "x") for p in POS}
    assert max(first.values()) - t0 < 0.3
    t1 = max(first.values()) + 0.01
    bot.run(8)
    assert all(s.armed() and abs(s.v) < 0.005 and s.flt == 0 for s in bot.sds.values())    # every wheel is ready again ...
    assert after(bot, t1) == {p: [] for p in POS}                                          # ... and is sent nothing
    text = api.move_status(bot.fleet)["text"]
    assert d["why"] in text and f"{bad} 1" in text
    bot.go("straight", 0.3, 0.2)                                                           # asked again: taken
    assert bot.ended()["why"] == "done"


@pytest.mark.parametrize("lost", ["the stop's own lines", "the status lines"])
def test_also_when_the_wheel_is_armed_again_before_we_read_of_its_stop(bot, lost):
    bot.go("straight", 1.5, 0.3)
    bot.run(3)
    s = bot.sds["RR"]
    emit = s._emit
    s._emit = lambda text, *a, **k: None if (text.startswith("R ") if lost == "the status lines" else text.startswith("# STOP")) else emit(text, *a, **k)
    t0 = bot.clk.t
    s.fault(3)
    assert bot.run(1, until=lambda: all(v[-1:] == ["x"] for v in after(bot, t0).values()))
    s._emit = emit                                                       # a move is over when every wheel is seen at rest
    d = bot.ended(within=4)
    assert "RR" in d["why"]
    bot.run(6)
    assert all(v[-1] == "x" and v.count("x") == 1 for v in after(bot, t0).values())
    assert all(abs(x.v) < 0.005 for x in bot.sds.values())


@pytest.mark.parametrize("when", ["moving", "between"])
def test_a_stop_ends_the_route_and_its_next_move_never_comes(bot, when):
    bot.moves.start_route([("straight", 0.4, 0.3)] * 3, "the page", "page")
    if when == "between":
        assert bot.run(30, until=lambda: bot.moves.history["skid4"] and not bot.moves.running)
    else:
        bot.run(2)
    bot.sds["LR"].fault(1)
    assert bot.run(5, until=lambda: not bot.moves.routes)
    bot.run(8)
    assert len(bot.moves.history["skid4"]) == 1 and not bot.moves.running
    end = json.dumps(bot.moves.route_history["skid4"][-1], default=str)
    assert "LR" in end and "count lost" in end


def test_wheels_started_one_by_one_on_the_page_stop_together_too(bot, monkeypatch):
    """Not possible on skid4, whose wheels are never driven alone; a machine without moves has this page control."""
    monkeypatch.setattr(bot.fleet, "has_moves", lambda chip: False)
    for p in POS:
        bot.fleet.drive_start(CHIPS[p], 0.2, "page")
    bot.run(3)
    t0 = bot.clk.t
    bot.sds["RF"].fault(1)
    bot.run(1)
    assert all(bot.link(p).drive is None and after(bot, t0)[p][-1] == "x" for p in POS)
    bot.run(6)
    assert all(abs(s.v) < 0.005 for s in bot.sds.values())
    bot.fleet.drive_start(CHIPS["RF"], 0.2, "page")                      # an old stop does not hold a new start
    bot.run(2)
    assert bot.link("RF").drive is not None


def test_the_third_stop_locks_and_holds_all_four_as_before(bot):
    for k in range(3):
        bot.go("straight", 1.5, 0.3)
        bot.run(3)
        bot.sds["RF"].fault(1)
        bot.ended(within=2)
        bot.run(6)
    assert bot.st("RF").flt == 1 and bot.st("RF").own_locked == 1
    for who in ("page", CHAT):
        bot.moves.set_chat("skid4", True)
        with pytest.raises(DriveRefused, match="RF shows fault 1"):
            bot.go("straight", 0.3, 0.2, who=who)
    assert "RF" in words.fault_mark(bot.st("RF").__dict__)
    bot.tx(enable=False)
    bot.run(3)
    bot.tx(enable=True)
    bot.run(4)
    bot.go("straight", 0.3, 0.2)
    assert bot.ended()["why"] == "done"
    assert not [c for p in POS for _, c in bot.link(p).sent if "clear" in c]


def test_the_numbers_for_a_bench_program(bot):
    bot.sds["RF"].fault(3)
    bot.run(3)
    n = api.facts(bot.fleet)["nodes"]
    assert (n["RF"]["last_fault"], n["RF"]["faults"], n["RF"]["own_count"], n["RF"]["iface"]) == (3, 1, 1, 10)
    assert n["LF"]["own_count"] == 0
    json.dumps(api.facts(bot.fleet))
