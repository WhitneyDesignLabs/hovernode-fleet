"""Task 26: net A2, and the mode in which it may steer. Four stand-ins, a stand-in sensor board and the real net; every way a stretch ends; that only this
mode reads a net, only net A2, and that nothing of chat's reaches it."""
import json
import re
from pathlib import Path

import pytest

from hovernode_fleet import heading, pilot, shadow, sonar
from hovernode_fleet.drive import CHAT, DriveRefused
from hovernode_fleet.moves import STEER
from hovernode_fleet.recorder import Recorder

from test_task12 import CHIPS, POS, ROOT, Robot, unplug

GOLD = json.loads((ROOT / "tests" / "data" / "nets.json").read_text())
CFG = pilot.load_config(ROOT / "config" / "pilot.json")


class Rig:
    """The robot, the board, the recording by itself and the mode, stepped as the program does it. Scott's switch is on and the handover off, unless said."""

    def __init__(self, monkeypatch, tmp_path, on=True, seconds=10, config=None, **kw):
        monkeypatch.chdir(ROOT)
        self.folder = tmp_path / "rec"
        self.r = r = Robot(monkeypatch, tmp_path, iface=10, record=Recorder(self.folder, clock=lambda: 0.0), ready=False, **kw)
        r.fleet.recorder.clock = r.fleet.clock
        r.fleet.rows_hz = 10
        self.board = sonar.StandInBoard()
        self.board.mm = [1840, 2210, 1630, 940, 0, 1180]
        self.sonar = r.fleet.sonar = sonar.Sonar(clock=lambda: r.clk.t)
        self.guard = r.fleet.guard = sonar.Guard(self.sonar, r.moves, "skid4", True)
        self.p = pilot.attach(r.fleet, config or ROOT / "config" / "pilot.json")
        assert self.p is not None and not self.p.on
        self.rows, self.n = True, 0
        r.tx(auto=False, range_us=1500)
        self.run(13)
        if on:
            self.p.set_seconds(seconds)
            self.p.set_on(True)
        self.run(0.5)

    def run(self, seconds, until=None):
        r, f = self.r, self.r.fleet
        for _ in range(int(round(seconds * 50))):
            r.run(0.02)
            for text in self.board.poll(r.clk.t):
                self.sonar.line(text, r.clk.t)
            self.n += 1
            if self.n % 5 == 0:
                f.auto_record(r.clk.t)
                self.guard.look(r.clk.t)
                if self.rows:
                    f.row_once(r.clk.t, 0.0)
                self.p.step(r.clk.t)
            if until and until():
                return True
        return False

    def hand(self, on):
        self.r.tx(auto=on)

    @property
    def runs(self):
        mv = self.p.stretch
        return mv is not None and mv.why is None and mv.begun is not None

    def go(self):
        self.hand(True)
        assert self.run(5, until=lambda: self.runs), (self.p.refused, self.p.last)
        return self.p.stretch

    def over(self, within=20):
        assert self.run(within, until=lambda: self.p.stretch is None), "it did not end"
        return self.p.last

    def recorded(self):
        self.r.fleet.recorder.close()
        return [json.loads(x) for p in sorted(self.folder.glob("*.jsonl")) for x in p.read_text().splitlines()]


@pytest.fixture
def rig(monkeypatch, tmp_path):
    return Rig(monkeypatch, tmp_path)


def still(rig, seconds=3):
    """Nothing starts again by itself, and no speed is sent."""
    r = rig.r
    n = {p: len(r.link(p).sent) for p in POS}
    rig.run(seconds)
    assert rig.p.stretch is None and not r.moves.running
    assert not [c for p in POS if CHIPS[p] in r.fleet.links for _, c in r.link(p).sent[n[p]:] if c[0] == "v"]


# ===================================================================================================================== net A2
def test_a2_answers_as_in_the_training(monkeypatch):
    import random
    monkeypatch.chdir(ROOT)
    net, r = shadow.Net("net/models/a2.json"), random.Random(7)
    assert (net.letter, net.sha, net.made) == ("a2", GOLD["sha256"]["a2"], ((0, 1, 2), 3, 2000.0, (0, 3, 6, 10)))
    x = [[r.random() for _ in range(12)] + [r.uniform(-1.5, 1.5)] for _ in range(1000)]
    assert max(abs(u - v) for row, want in zip(x, GOLD["answers"]["a2"], strict=True) for u, v in zip(net.out(row[:12]), want)) < 1e-6
    i = shadow.Inputs(net.made)
    got = [i.row(d) for d in GOLD["rows"]]
    assert got[:10] == [None] * 10 and max(abs(u - v) for g, w in zip(got[10:], GOLD["inputs_a2"], strict=True) for u, v in zip(g, w)) < 1e-9


# ============================================================================================================ the wheels' own sum
@pytest.mark.parametrize("us,want", [(1500, 0), (1520, 0), (1480, 0), (2000, 1), (1000, -1), (2100, 1), (1760, 0.5), (1240, -0.5)])
def test_a_stick_as_the_node_reads_it(us, want):
    assert pilot.share(us, 20) == pytest.approx(want)


def test_the_mix_is_the_nodes():
    """The figures of the node's own tests (host_tests.cpp)."""
    assert pilot.mix(0.5, 0.2, 0.5) == pytest.approx((0.6, 0.4)) and pilot.mix(0, 1, 0.5) == pytest.approx((0.5, -0.5))
    assert pilot.mix(0.9, 1.0, 0.5)[0] == 1 and pilot.mix(-0.9, -1.0, 0.5)[0] == -1


@pytest.mark.parametrize("steer,left,right", [(0.0, 0.398, 0.398), (0.5, 0.715, 0.082), (-0.5, 0.082, 0.715), (1.0, 1.058, -0.262)])
def test_what_the_wheels_are_told(rig, monkeypatch, steer, left, right):
    """+ is to the right: the left wheels go faster. On the wire each with its own sign."""
    monkeypatch.setattr(rig.p.own["a2"], "out", lambda x: [steer, -1.0])                 # its throttle says full back: nobody listens
    rig.go()
    rig.run(3)
    assert rig.runs
    for p in POS:
        want = (left if p[0] == "L" else right) * (-1 if p[0] == "L" else 1)
        last = [c for c in rig.r.sent(p) if c[0] == "v"][-1]
        assert float(last.split()[1]) == pytest.approx(want, abs=0.002), p
        assert rig.r.sds[p] is not None
    mean = sum(rig.r.link(p).drive.target for p in POS) / 4
    assert mean * 0.5021 == pytest.approx(0.20, abs=0.002)                          # forward at 0.20 m/s, however it steers


def test_a_wheel_near_neutral_is_told_nothing_and_goes_on(rig, monkeypatch):
    monkeypatch.setattr(rig.p.own["a2"], "out", lambda x: [0.61, 0.0])
    rig.go()
    rig.run(5)
    assert rig.runs and rig.r.link("RF").drive.target == 0.0 and rig.r.link("LF").drive.target > 0.7


# ========================================================================================================= starting and going on
def test_the_handover_switch_is_the_whole_control(rig):
    r = rig.r
    still(rig, 1)
    mv = rig.go()
    assert r.moves.running["skid4"] is mv and mv.kind == STEER and rig.p.status(r.clk.t)["who"] == "NET"
    rig.run(2)
    rig.hand(False)
    d = rig.over()
    assert d["took"] and rig.p.status(r.clk.t)["who"] == "YOU" and rig.p.status(r.clk.t)["why"] == "you took over"
    still(rig)
    rig.go()                                                                        # again, with no other button
    assert rig.p.stretch.number == mv.number + 1


def test_off_at_the_start_and_with_drive_mode_off(monkeypatch, tmp_path):
    rig = Rig(monkeypatch, tmp_path, on=False)
    rig.hand(True)
    still(rig, 5)
    assert rig.p.status(rig.r.clk.t) is None
    rig.p.set_on(True)                                                              # turned on with the handover on already: nothing goes
    still(rig, 5)
    assert rig.p.status(rig.r.clk.t)["who"] == "STANDS"
    rig.hand(False)
    rig.run(3)
    rig.r.fleet.drive_mode(False)
    rig.run(0.5)
    assert not rig.p.on
    rig.p.set_on(True)
    assert not rig.p.on                                                             # the second switch, never the first
    rig.r.fleet.drive_mode(True)
    rig.run(1)
    assert not rig.p.on


@pytest.mark.parametrize("name,act,why", [
    ("ahead", lambda g: g.board.mm.__setitem__(1, 250), r"in the way: 2[45]\d mm .*front centre.*Drive it clear first$"),
    ("side", lambda g: g.board.mm.__setitem__(0, 150), r"in the way: 1[45]\d mm .*front left"),
    ("silent", lambda g: g.board.mm.__setitem__(2, -1), "no answer|do not see"),
    ("board", lambda g: setattr(g.board, "dead", True), "no new line"),
    ("low", lambda g: g.r.tx(range_us=1000), "not MIDDLE"),
    ("high", lambda g: g.r.tx(range_us=2000), "not MIDDLE"),
    ("rule", lambda g: setattr(g.guard, "on", False), "stop rule is off"),
    ("sensor", lambda g: setattr(g.sonar, "fitted", (0, 1)), "not all three"),
    ("enable", lambda g: g.r.tx(enable=False), "enable|recent"),
])
def test_what_keeps_it_from_starting(rig, name, act, why):
    act(rig)
    rig.run(1.5)
    rig.hand(True)
    rig.run(6)
    assert re.search(why, rig.p.refused), rig.p.refused
    still(rig)
    assert "does not steer" in " ".join(t for _, _, t in rig.r.fleet.events) and rig.p.status(rig.r.clk.t)["not"] == rig.p.refused


def test_a_page_and_chat_cannot_start_a_move_while_it_steers_and_no_stretch_while_a_move_runs(rig):
    rig.go()
    for who in ("the page", CHAT):
        rig.r.moves.chat_may["skid4"] = True
        with pytest.raises(DriveRefused, match="a move is running"):
            rig.r.moves.start("straight", 0.5, 0.2, who, "page" if who != CHAT else CHAT)
    for kind in (STEER, "wiggle"):
        with pytest.raises(DriveRefused):
            rig.r.moves._check("skid4", kind, 1.0, 0.2)


# ================================================================================================================ how it ends
def fault(g):
    g.r.sds["RR"].flt = 4


ENDS = [
    ("handover", lambda g: g.hand(False), "handover|radio sticks"),
    ("enable", lambda g: g.r.tx(enable=False), "enable|input"),
    ("radio", lambda g: g.r.tx(on=False), "radio|quiet|lost|input"),
    ("switch", lambda g: g.p.set_on(False), "was turned off"),
    ("drive mode", lambda g: g.r.fleet.drive_mode(False), "drive mode was turned off|was turned off"),
    ("stop", lambda g: g.r.moves.stop("the page"), "STOP from the page"),
    ("chat's stop", lambda g: g.r.moves.stop(CHAT), "STOP from chat"),
    ("wheel gone", lambda g: unplug(g.r, "LR"), "LR"),
    ("near", lambda g: g.board.mm.__setitem__(0, 110), r"OBSTACLE STOP: 1[01]\d mm at the front .by the front left sensor"),
    ("too close", lambda g: g.board.mm.__setitem__(1, 20), "OBSTACLE STOP|too close"),
    ("no answer", lambda g: g.board.mm.__setitem__(2, -1), "do not see|no answer"),
    ("board silent", lambda g: setattr(g.board, "dead", True), "no new line from the distance sensors"),
    ("net late", lambda g: setattr(g, "rows", False), "the net's answer is late"),
    ("net fails", lambda g: setattr(g.p.own["a2"], "out", lambda x: 1 / 0), "the net gives no answer"),
    ("net says nan", lambda g: setattr(g.p.own["a2"], "out", lambda x: [float("nan"), 0]), "the net gives no answer"),
    ("range", lambda g: g.r.tx(range_us=2000), "not MIDDLE"),
    ("handover at one", lambda g: setattr(g.r.sds["RR"], "tx_auto", False), "RR: .*(handover|radio sticks)"),
    ("enable at one", lambda g: setattr(g.r.sds["LF"], "tx_enable", False), "LF: .*enable"),
    ("a hang", lambda g: g.r.sds["RF"].hang(), "RF: .*(22|hang)|RF"),
    ("restart", lambda g: g.r.sds["RF"].restart(), "RF"),
    ("dead mark", lambda g: setattr(g.r.st("LF"), "dead", {"at": 0, "text": "LF: pushed but no counts"}), "skid4 has a wheel mark"),
    ("silent node", lambda g: g.r.sds["LR"].go_silent(20), "LR"),
    ("link stuck", lambda g: setattr(g.r.link("RR"), "asleep", True), "the link to RR has not come round"),
    ("held", lambda g: setattr(g.r.sds["LF"], "stuck", True), "LF"),
    ("encoder dead", lambda g: setattr(g.r.sds["LF"], "encoder_dead", True), "LF"),
    ("time", lambda g: None, "the time limit of 10 s is up"),
]


@pytest.mark.parametrize("name,act,why", ENDS, ids=[e[0] for e in ENDS])
def test_each_way_of_ending_stops_all_four_and_nothing_starts_again(rig, name, act, why):
    r = rig.r
    mv = rig.go()
    rig.run(2)
    assert rig.runs
    t0 = r.clk.t
    act(rig)
    assert rig.run(12, until=lambda: mv.why is not None)
    assert re.search(why, mv.why), mv.why
    limit = {"handover at one": 0.7, "enable at one": 0.7, "restart": 1.0, "time": 8.2, "enable": 0.7, "radio": 2.0, "range": 0.7, "handover": 0.7, "near": 0.6, "no answer": 0.35, "board silent": 0.45, "net late": 0.45, "too close": 0.6, "a hang": 1.0, "silent node": 2.8, "link stuck": 0.95, "held": 3.6, "encoder dead": 3.6, "dead mark": 0.2}.get(name, 0.4)
    assert mv.ended - t0 <= limit, (name, mv.ended - t0)
    rig.run(0.2)
    for p in POS:
        if (name, p) not in (("wheel gone", "LR"), ("link stuck", "RR")):
            x = [t for t, c in r.link(p).sent if c == "x" and t >= t0]
            assert x and x[0] - mv.ended <= 0.1, p
    d = rig.over(5)
    assert d["number"] == mv.number and d["took"] == (name.startswith("handover"))
    still(rig, 6)                                                                   # handover still on: it stands
    if rig.p.on and not d["took"]:
        assert rig.p.status(r.clk.t)["who"] == ("YOU" if rig.p.hand == "scott" else "STANDS") and rig.p.status(r.clk.t)["why"] == mv.why
    assert not r.moves.history["skid4"]                                             # not one of the moves chat can read as asked


def test_a_wheel_s_own_stop_ends_it(rig):
    mv = rig.go()
    rig.run(1)
    rig.r.sds["RF"].inject_fault(4) if hasattr(rig.r.sds["RF"], "inject_fault") else setattr(rig.r.sds["RF"], "flt", 4)
    assert rig.run(3, until=lambda: mv.why is not None) and "RF" in mv.why, mv.why
    rig.over()
    still(rig)


def test_a_wheel_that_is_pushed_and_stands_ends_it(rig, monkeypatch):
    mv = rig.go()
    rig.run(1.5)
    w = mv.wheels[CHIPS["LF"]]
    real = mv.speed_for

    def held(chip, st, now):
        v = real(chip, st, now)
        if chip == w.chip:
            w.alive_at, w.push = min(w.alive_at, t0), 9.0
        return v
    t0 = rig.r.clk.t
    monkeypatch.setattr(mv, "speed_for", held)
    assert rig.run(5, until=lambda: mv.why is not None) and mv.why.startswith("LF was pushed") and 2.9 < mv.ended - t0 < 3.2


def test_the_time_limit_is_set_on_the_page_and_only_to_what_it_offers(monkeypatch, tmp_path):
    rig = Rig(monkeypatch, tmp_path, seconds=3)
    for bad in (61, 0, -1, 1000, None):
        rig.p.set_seconds(bad)
    assert rig.p.seconds == 3
    rig.go()
    d = rig.over()
    assert d["why"] == "the time limit of 3 s is up" and 2.9 < d["seconds"] < 3.1 and 0.25 < d["mean_m"] < 0.6


# ======================================================================================================= the stop rule with it
@pytest.mark.parametrize("sensor", [0, 1, 2])
def test_it_slows_down_and_stands_no_nearer_than_set(rig, monkeypatch, sensor):
    """A wall ahead that the robot drives at: slower on both sides by the same share, and it stands at the distance of that sensor or a little more."""
    monkeypatch.setattr(rig.p.own["a2"], "out", lambda x: [0.2, 0.0])
    mv, r, start = rig.go(), rig.r, 1000
    slow, near = [], CFG.nears[sensor]

    def closer():
        gone = sum(mv.metres(w, w.travel) for w in mv.wheels.values()) / 4 * 1000
        rig.board.mm[sensor] = max(30, round(start - gone))
        if mv.cap < mv.speed and mv.why is None:
            slow.append((mv.cap, r.link("LF").drive and r.link("LF").drive.target, r.link("RF").drive and r.link("RF").drive.target))
        return rig.p.stretch is None
    assert rig.run(15, until=closer)
    assert mv.why.startswith("OBSTACLE STOP") and near <= rig.board.mm[sensor] <= near + 75 and sonar.NAMES[sensor] in mv.why, (mv.why, rig.board.mm)
    assert min(s[0] for s in slow) < 0.3                                             # from 0.40
    ratio = [a / b for _, a, b in slow if a and b]
    assert max(ratio) - min(ratio) < 0.03                                            # the curve stays the same
    assert rig.p.last["gap_mm"][sensor] < near + 120 and not r.moves.closed["skid4"]
    still(rig)
    rig.hand(False)
    rig.run(2)
    rig.hand(True)                                                                  # it is still there
    rig.board.mm[sensor] = near + 30
    rig.run(5)
    assert "in the way" in rig.p.refused and rig.p.refused.endswith("Drive it clear first")
    rig.hand(False)
    rig.board.mm[sensor] = 1500                                                     # he has driven round it
    rig.run(2)
    assert rig.go().number > mv.number


def test_its_distances_are_its_own_and_a_straight_keeps_how_close(rig):
    """Addition 2: 20 cm ahead and 10 at the sides, whatever the page and the dial say; and a straight of the Pi goes on by "how close" for all three."""
    assert CFG.nears == {0: 100, 1: 200, 2: 100} and rig.guard.near_mm == 300
    rig.guard.set_near(400, sonar.BY_PAGE)
    rig.board.mm[:3] = [430, 900, 430]                                              # walls beside it: a straight would not start
    rig.run(2)
    assert "in the way" in rig.r.moves.in_the_way("skid4", "straight", 1.0)
    mv = rig.go()
    rig.run(3)
    assert rig.runs and mv.cap >= mv.speed                                          # nor is it slowed
    for mm in range(420, 199, -10):                                                 # nearer, bit by bit: slowed, not ended
        rig.board.mm[0] = mm
        rig.run(0.2)
    assert rig.runs and mv.cap == pytest.approx(sonar.CREEP, abs=0.12)
    rig.board.mm[1] = 200                                                           # the same straight ahead ends it
    assert rig.run(1.5, until=lambda: mv.why is not None) and re.search(r"(19|20)\d mm at the front .by the front centre sensor", mv.why)
    rig.over()
    rig.hand(False)
    rig.run(2)
    assert "in the way" in rig.r.moves.in_the_way("skid4", "straight", 1.0) and rig.guard.near_mm == 400


# ================================================================================================================ what is kept
def test_the_rows_say_who_steers_and_mark_the_corrections(rig):
    rig.go()
    rig.run(3)
    rig.hand(False)
    rig.run(8)
    rig.p.set_seconds(3)
    rig.go()
    rig.over()
    rig.run(2)
    rig.hand(False)
    rig.run(7)
    d = rig.recorded()
    by = [x["by"] for x in d if x.get("k") == "row"]
    runs = []
    for w in by:
        k = (w[0], w[2])
        if not runs or runs[-1][0] != k:
            runs.append([k, 0])
        runs[-1][1] += 1
    kinds = [k for k, n in runs]
    assert [k for k in kinds if k[0]] == [("scott", None), ("net", None), ("scott", "correction"), ("scott", None), ("net", None), ("scott", "after"), ("scott", None)], runs
    assert all(45 <= n <= 52 for k, n in runs if k[1]), runs
    net = [w for w in by if w[0] == "net"]
    assert all(-1 <= w[1] <= 1 for w in net[2:]) and all(w[1] is None for w in by if w[0] != "net")
    said = [x["e"] for x in d if x.get("k") == "machine"]
    assert any(re.search(r"stretch \d+: net A2, steering x1, same speed in turns: 0.20 m/s, 10 s at most: started. Net \w+; stop rule: ahead 20 cm, sides 10 cm", t) for t in said)
    assert any("ended after 3.0 s: the time limit of 3 s is up. Front sensors then: left 18" in t for t in said), said


def test_the_phone_s_page_is_told(rig):
    rig.r.fleet.heading = heading.Heading(rig.r.clk)
    rig.go()
    rig.run(1)
    d = heading.status(rig.r.fleet)["drive"]
    assert (d["who"], d["rule"]) == ("NET", "Stop rule: ahead 20 cm, sides 10 cm. The sides are Scott's.") and 7 < d["left"] <= 10
    rig.p.set_on(False)
    assert "drive" not in heading.status(rig.r.fleet)
    page = (ROOT / "hovernode_fleet" / "heading_phone.html").read_text(encoding="utf-8")
    assert "id=who" in page and "st.drive" in page


# ==================================================================================================== who can reach it, and what
@pytest.mark.parametrize("change", [{"speed_m_s": 0.26}, {"ahead_cm": 19}, {"sides_cm": 9}, {"speed_m_s": -0.2}, {"seconds": 61}, {"nets": {"a2": "net/models/a.json", "a3": "net/models/a3.json"}}, {"nets": {"a2": "net/models/a2.json", "a3": "net/models/b.json"}}, {"nets": {"a2": "none.json", "a3": "net/models/a3.json"}},
                                    {"nets": {"a2": "net/models/a3.json", "a3": "net/models/a2.json"}}, {"nets": {"a2": "net/models/a2.json"}}, {"nets": "net/models/a2.json"}, {"net": "net/models/a2.json"}, {"steer_gain": 0.9}, {"slow_from": 0.75}, {"stand_at": 1.1},
                                    {"steer_gain": 2}, {"more": 1}, {"speed_m_s": True}])
def test_a_wrong_file_means_the_mode_is_not_there(monkeypatch, tmp_path, change):
    monkeypatch.chdir(ROOT)
    r = Robot(monkeypatch, tmp_path, iface=10, record=Recorder(tmp_path / "rec"), ready=False)
    r.fleet.rows_hz = 10
    d = json.loads((ROOT / "config" / "pilot.json").read_text())
    (tmp_path / "p.json").write_text(json.dumps({**d, **change}))
    assert pilot.attach(r.fleet, tmp_path / "p.json") is None and r.fleet.pilot is None


def test_net_b_never_steers():
    assert pilot.LETTERS == ("a2", "a3")
    d = json.loads((ROOT / "net" / "models" / "b.json").read_text())
    assert d["net"] == "b" and json.loads((ROOT / "net" / "models" / "a2.json").read_text())["net"] == "a2"
    net = {k: shadow.Net(ROOT / "net" / "models" / f"{k}.json") for k in ("a", "b", "a2", "a3")}
    for nets in ({"b": net["b"]}, {"a2": net["b"], "a3": net["a3"]}, {"a2": net["a2"], "a3": net["b"]}, {"a2": net["a"], "a3": net["a3"]}, {**{k: net[k] for k in ("a2", "a3")}, "b": net["b"]}):
        with pytest.raises(shadow.NetError, match="only net A2 and net A3"):
            pilot.Pilot(None, "skid4", nets, CFG)


def test_only_the_program_the_page_and_the_phone_know_the_mode():
    """Not chat's face, not its way in (api.py), not its words (report.py). The start of a stretch is called in one place."""
    know = {p.stem for p in (ROOT / "hovernode_fleet").glob("*.py") if re.search(r"\bpilot\b", p.read_text(encoding="utf-8")) and p.stem != "pilot"}
    assert know <= {"__main__", "fleet", "page", "heading", "moves", "node", "drive", "sonar", "recorder", "shadow"}
    for p in [*(ROOT / "faces").glob("*.py"), ROOT / "hovernode_fleet" / "api.py", ROOT / "hovernode_fleet" / "report.py"]:
        assert not re.search(r"\bpilot\b|start_stretch|may steer|set_on\b", p.read_text(encoding="utf-8")), p.name
    calls = {p.stem: n for p in (ROOT / "hovernode_fleet").glob("*.py") if (n := len(re.findall(r"\.start_stretch\(|\.set_on\(", p.read_text(encoding="utf-8"))))}
    assert calls == {"pilot": 2, "page": 1}
    for stem in ("moves", "node", "drive", "sonar"):                                 # they name it in words, and call only what a stretch itself brings
        text = Path(ROOT / "hovernode_fleet" / f"{stem}.py").read_text(encoding="utf-8")
        assert "import pilot" not in text and "from .pilot" not in text
    text = (ROOT / "hovernode_fleet" / "pilot.py").read_text(encoding="utf-8")
    assert not re.search(r"\bRide\b|\.nets\b|\.ride\b|shadow\.load|heading", text.split('"""', 2)[2])      # not what rides along, and no heading


def test_the_shipped_figures_of_the_mix_and_the_speed():
    """What the report says of 0.20 m/s: the share of the throttle, and the fastest and slowest a wheel is told at a full steering."""
    full = 2.0 * 0.66
    left, right = pilot.mix(CFG.speed_m_s / 0.5021 / full, 1.0, CFG.mix_gain)
    assert (left * full, right * full) == pytest.approx((1.058, -0.262), abs=0.001) and left * full < pilot.WHEEL_MAX_TURNS_S
