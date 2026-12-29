"""Task 12: old lines are history, the brake's own list, and bounded moves for the whole machine from the page and from
chat. Four stand-ins with the radio's handover; no real node is in these tests."""
import json
import math
import re
import urllib.request
from pathlib import Path

import pytest

from hovernode_fleet import api, report
from hovernode_fleet.drive import CHAT, DriveConfig, DriveRefused, load_config
from hovernode_fleet.fleet import Fleet, Found
from hovernode_fleet.lineage import LineAge
from hovernode_fleet.moves import (Geometry, Limits, MoveConfigError, Moves, did_words, load_geometry, load_limits)
from hovernode_fleet.node import EVENTS_KEPT, NodeLink
from hovernode_fleet.recorder import Recorder
from hovernode_fleet.standin import InProcessTransport, StandIn

from test_core_standin import Clock, make, run
from test_mcp_face import load_face

ROOT = Path(__file__).resolve().parents[1]
POS = ("LF", "RF", "LR", "RR")
CHIPS = {p: f"FF:FF:00:00:00:0{i}" for i, p in enumerate(POS, 1)}
SET = {"ibus_auto": "6", "ibus_range": "7", "speed_max": "2"}       # as the robot, with the handover channel on 6
GEO = load_geometry(ROOT / "machines" / "skid4.json")
LIM = load_limits(ROOT / "config" / "moves.json")


class Robot:
    """skid4 as four stand-ins in a real Fleet with moves, stepped by hand; the page "page" is heard from while `beating`."""

    def __init__(self, monkeypatch, tmp_path, drive=True, chips=None, limits=LIM, wheels=POS, side=None, record=None,
                 settings=None, ready=True, iface=9, drive_on=True):
        monkeypatch.setattr(NodeLink, "start", lambda link, open_first=False: link.open())
        monkeypatch.setattr(NodeLink, "alive", property(lambda link: not getattr(link, "dead", False)))
        self.clk, self.beating = Clock(), True
        self.sds = {p: StandIn(CHIPS[p], name=p, machine="skid4", position=p, side=side or ("left" if p[0] == "L" else "right"),
                               fwd_dir="F" if p[0] == "L" else "R", script="idle", clock=self.clk, iface=iface,
                               settings={**SET, **(settings or {})}) for p in wheels}
        self.trs = {p: InProcessTransport(s, clock=self.clk, wait_s=0) for p, s in self.sds.items()}
        self.found = {p: Found(s.chip, (lambda p=p: self.trs[p]), standin=True) for p, s in self.sds.items()}
        cfg = DriveConfig(frozenset(CHIPS.values() if chips is None else chips), 0.5, pivot=0.66) if drive else None
        self.fleet = Fleet([lambda: list(self.found.values())], clock=self.clk, drive=cfg, event_log=tmp_path / "events.jsonl",
                           recorder=record, move_limits=limits, geometries={"skid4": GEO}, drive_on=drive_on)
        self.moves = self.fleet.all_moves
        for s in self.sds.values():
            s.poll(self.clk.t)
        self.fleet.scan_once()
        if ready:
            self.run(11)
            self.tx(auto=True)
            self.run(3)

    def tx(self, **kw):
        for s in self.sds.values():
            for k, v in kw.items():
                setattr(s, "tx_" + k, v)

    def st(self, p):
        return self.fleet.nodes[CHIPS[p]]

    def link(self, p):
        return self.fleet.links[CHIPS[p]]

    def run(self, seconds, until=None):
        for i in range(int(round(seconds * 50))):
            self.clk.t += 0.02
            if self.beating:
                self.fleet.beats["page"] = self.clk.t
            for p, s in self.sds.items():
                link = self.fleet.links.get(s.chip)
                if link is None or getattr(link, "dead", False) or getattr(link, "asleep", False):
                    continue
                try:
                    link.service()
                except Exception as e:  # noqa: BLE001  (as NodeLink._run ends)
                    link.dead = True
                    d, link.drive = link.drive, None
                    if d is not None and d.move is not None:
                        d.move.finish(f"the link to {p} was lost", self.clk.t)
                    self.fleet.event(s.chip, f"link lost: {e}")
                    link.close()
            if i % 5 == 0:
                self.fleet.watch_once()
                if self.moves:
                    self.moves.step(self.clk.t)
            if until and until():
                return True
        return False

    def go(self, kind="straight", amount=1.0, speed=0.2, who="page", **kw):
        return self.moves.start(kind, amount, speed, CHAT if who == CHAT else "the page", who, **kw)

    def ended(self, within=35):
        assert self.run(within, until=lambda: not self.moves.running), "the move did not end"
        return self.moves.history["skid4"][-1]

    def sent(self, p, since=0.0):
        return [c for t, c in self.link(p).sent if t >= since and (c[0] == "v" or c == "x")]

    def said(self, start):
        return [t for _, c, t in self.fleet.events if c == "skid4" and t.startswith(start)]

    def refused(self, match, **kw):
        n = {p: len(self.link(p).sent) for p in self.sds if CHIPS[p] in self.fleet.links}
        with pytest.raises(DriveRefused, match=match):
            self.go(**kw)
        self.run(1)
        for p, k in n.items():
            assert not [c for _, c in self.link(p).sent[k:] if c[0] == "v"], p
        assert self.said("move refused: ")
        assert not self.moves.running and not self.moves.history["skid4"]


@pytest.fixture
def bot(monkeypatch, tmp_path):
    return Robot(monkeypatch, tmp_path)


# =========================================================================================== Part A: old lines
def test_a_backlog_after_an_unplug_is_history(monkeypatch, tmp_path):
    rec = Recorder(tmp_path / "rec", "test", free=lambda: 10 ** 12)
    r = Robot(monkeypatch, tmp_path, record=rec, ready=False)
    r.run(5)
    r.fleet.record_start("skid4")
    st, seen = r.st("LF"), []
    link = r.link("LF")
    link.dead = True                                    # the cable is out: nobody reads, the chip runs on
    link.close()
    before = st.old_lines
    s = r.sds["LF"]
    r.run(4)
    s.tx_enable = False                                 # something that was so while the cable was out, and is not now
    s.step(r.clk.t)
    r.run(12)
    s.step(r.clk.t)
    s.tx_enable = True
    r.run(4)
    r.fleet.scan_once()                                 # detached
    r.fleet.scan_once()                                 # attached again: 20 s of lines come at once
    link = r.link("LF")
    real = type(st).apply
    monkeypatch.setattr(type(st), "apply", lambda self, p, now, wall=None: (
        seen.append((p.kind, int(p.fields["ms"]))) if p.kind in ("R", "C") and self is st else None, real(self, p, now, wall))[1])
    r.run(3)
    assert st.old_lines - before >= 30
    assert seen and min(ms for _, ms in seen) >= s.ms - 3 * 1000 - 600, "an old line was taken as the present"
    evs = [t for _, t in st.events]
    assert not any("enable off" in e for e in evs[-12:]), evs[-12:]
    assert any(re.search(r"stored line\(s\), up to (19|20)\.\d s old, came first: kept as history", e) for e in evs)
    r.fleet.record_stop("skid4")
    rec.close()
    lines = [json.loads(ln) for ln in open(next((tmp_path / "rec").glob("*.jsonl")), encoding="utf-8")]
    old = [d for d in lines if "old" in d]
    assert len(old) >= 30 and all(d["n"] == "LF" and 0.5 <= d["old"] <= 20.1 for d in old), sorted(d["old"] for d in old)
    summ = lines[-1]["summary"]["nodes"]["LF"]
    assert summ["old"] == len(old) and summ["R"] < 25


def feed(age, items):
    out = []
    for ms, at in items:
        out += [(item, o > 0) for item, o, _ in age.add(ms, ms, at)]
    return out


def test_line_age_first_open_burst_then_live():
    a = LineAge()
    a.opened()
    burst = [(ms, 100.0) for ms in range(1000, 21000, 500)]          # 20 s of lines in one read
    assert feed(a, burst) == []                                       # nothing certain yet
    got = feed(a, [(21000, 100.4)])
    assert [ms for ms, old in got if not old] == [20000, 20500, 21000]     # OLD_S back from the newest, no further
    assert len(got) == len(burst) + 1
    assert feed(a, [(21500, 100.9)]) == [(21500, False)]


def test_line_age_known_base_judges_at_once():
    a = LineAge()
    a.opened()
    feed(a, [(1000, 101.0), (1500, 101.5), (2000, 102.0)])
    a.opened()                                                        # a cable out from 102 to 130
    got = feed(a, [(ms, 130.0) for ms in range(2500, 30001, 500)])
    assert [ms for ms, old in got if not old] == [29500, 30000]


def test_a_chip_restarted_while_unplugged_is_not_old_for_ever():
    a = LineAge()
    a.opened()
    feed(a, [(1000, 101.0), (1500, 101.5), (2000, 102.0)])
    a.opened()                                  # power off 60 s, then up for 20 s: its clock is past the old one, but late
    got = feed(a, [(20000 + 500 * k, 180.0 + 0.5 * k) for k in range(6)])
    assert [old for _, old in got] == [True] + [False] * 5
    got = feed(a, [(300, 184.0), (800, 184.5), (1300, 185.0)])        # and a restart that is seen as one
    assert [old for _, old in got] == [False] * 3


def test_hours_unplugged_do_not_make_old_lines_young():
    a = LineAge()
    a.opened()
    feed(a, [(1000, 101.0), (1500, 101.5)])
    a.opened()
    later = 101.5 + 10 * 3600
    ms = int((later - 100.0) * 1000)
    got = feed(a, [(ms - 6000, later), (ms - 5500, later), (ms, later + 0.001), (ms + 500, later + 0.5)])
    assert got == [(ms - 6000, True), (ms - 5500, True), (ms, False), (ms + 500, False)]


def test_a_line_kept_back_for_half_a_second_is_live():
    """The chips do this now and then (bench, 27 Dec 2026): a line leaves the chip only with its next one."""
    a = LineAge()
    a.opened()
    feed(a, [(1000, 101.0), (1500, 101.5), (2000, 102.0)])
    assert feed(a, [(2500, 103.02), (3000, 103.02), (3500, 103.5)]) == [(2500, False), (3000, False), (3500, False)]


@pytest.mark.parametrize("age, told", [(1.2, 0), (3.0, 1)])
def test_a_late_line_in_mid_session_is_counted_and_told_only_if_long(age, told):
    clk = Clock()
    sd, st, link, evs = make(clk)
    run(clk, link, 5)
    n, had = st.old_lines, len([e for e in evs if "history" in str(e)])
    for _ in range(20):
        line = "R ms=1 duty=0.0 tgt=0.0"
        link._take(link.parser.parse(line), line, clk.t, 0.0, age)
        run(clk, link, 2.5)
    assert st.old_lines == n + 20
    assert (len([e for e in evs if "history" in str(e)]) > had) == bool(told)


def test_a_slow_reader_is_not_a_backlog():
    clk = Clock()
    sd, st, link, _ = make(clk)
    run(clk, link, 5)
    n = st.old_lines
    for _ in range(20):                          # the Pi busy for 0.3 s at a time
        clk.t += 0.3
        link.service()
    assert st.old_lines == n


def test_brake_events_do_not_push_out_the_others(monkeypatch, tmp_path):
    r = Robot(monkeypatch, tmp_path, ready=False)
    r.run(3)
    chip = CHIPS["LF"]
    r.fleet.event(chip, "stop: enable off (code 11; 1 since boot)")
    n, had = len(r.st("LF").events), r.st("LF").brake_changes
    for _ in range(300):
        r.fleet.event(chip, "brake on")
        r.fleet.event(chip, "brake off")
    st = r.st("LF")
    assert len(st.events) == n and n < EVENTS_KEPT and st.brake_changes == had + 600
    assert not any("brake" in t for _, _, t in r.fleet.events)
    text = report.node_events(r.fleet.snapshot(), "LF", 50)
    assert "stop: enable off" in text and f"automatic brake: {had + 600} times" in text
    logged = [json.loads(ln)["text"] for ln in open(tmp_path / "events.jsonl", encoding="utf-8")]
    assert logged.count("brake on") == 300                # the file keeps every one


# =========================================================================================== Part B: limits, geometry
def test_the_files_in_the_repo_say_scotts_limits():
    assert (LIM.speed_turns_s, LIM.distance_m, LIM.angle_deg, LIM.seconds) == (0.5, 2.0, 180, 30)
    d = json.loads((ROOT / "config" / "moves.json").read_text(encoding="utf-8"))
    assert all(len(d["_" + k]) > 30 for k in d if not k.startswith("_")), "every number has its reason"
    assert GEO.circumference_m == 0.5021 and GEO.track_m == 0.4 and GEO.pivot_track_m == 0.5387 and GEO.pivot_wheels == ("LF", "RR") and GEO.left == ("LF", "LR") and GEO.right == ("RF", "RR")
    c = load_config(ROOT / "config" / "drive.json")
    assert c.limit == 0.5 and c.pivot == LIM.pivot_speed_turns_s == 0.66 and len(c.chips) == 5


@pytest.mark.parametrize("change", [{"speed_turns_s": 0.6}, {"pivot_speed_turns_s": 0.7}, {"pivot_times": 6}, {"pivot_times_least_m": 1}, {"pivot_stall_push_pct": 25}, {"done_near_m": 0.06}, {"distance_m": 2.1}, {"angle_deg": 181}, {"seconds": 31},
                                    {"seconds": True}, {"distance_m": "2"}, {"distance_m": None}, {"speed_turns_s": float("nan")},
                                    {"extra": 1}, {"quiet_after_attach_s": 5}, {"min_speed_turns_s": 0.05}])
def test_a_limits_file_can_only_be_stricter(tmp_path, change):
    d = json.loads((ROOT / "config" / "moves.json").read_text(encoding="utf-8")) | change
    (tmp_path / "m.json").write_text(json.dumps(d))
    with pytest.raises(MoveConfigError):
        load_limits(tmp_path / "m.json")


@pytest.mark.parametrize("change", [{"track_m": 0}, {"pivot_track_m": 0.1}, {"pivot_wheels": ["LF", "XX"]}, {"pivot_wheels": []}, {"pivot_wheels": ["LF", "LF"]}, {"left": ["LF"]}, {"left": ["LF", "RF"]}, {"left": "LF"},
                                    {"tyre_circumference_m": None}])
def test_a_bad_geometry_is_refused(tmp_path, change):
    d = json.loads((ROOT / "machines" / "skid4.json").read_text(encoding="utf-8"))
    d["geometry"].update(change)
    (tmp_path / "g.json").write_text(json.dumps(d))
    with pytest.raises(MoveConfigError):
        load_geometry(tmp_path / "g.json")


def test_the_pivot_sum():
    g = Geometry("m", 0.5, 0.44, ("LF", "LR"), ("RF", "RR"), 0.44, ("LF", "LR", "RF", "RR"))
    m = g.pivot_travel_m(90)
    assert m == pytest.approx(math.pi / 2 * 0.22) and g.angle_deg({"LF": -m, "LR": -m, "RF": m, "RR": m}) == pytest.approx(90)
    g2 = Geometry("m", 0.5, 0.44, ("LF", "LR"), ("RF", "RR"), 0.66, ("LF", "RR"))
    assert g2.pivot_travel_m(90) == pytest.approx(1.5 * m)
    assert g2.angle_deg({"LF": -1.4 * m, "LR": -9, "RF": 9, "RR": 1.6 * m}) == pytest.approx(90)       # LR and RF are not asked


def test_without_its_own_numbers_a_pivot_goes_by_the_measured_track_and_all_four(tmp_path):
    d = json.loads((ROOT / "machines" / "skid4.json").read_text(encoding="utf-8"))
    del d["geometry"]["pivot_track_m"], d["geometry"]["pivot_wheels"]
    (tmp_path / "g.json").write_text(json.dumps(d))
    g = load_geometry(tmp_path / "g.json")
    assert g.pivot_track_m == g.track_m == 0.4 and set(g.pivot_wheels) == set(POS)


# ------------------------------------------------------------------------------------------- the moves themselves
@pytest.mark.parametrize("kind,amount,speed", [("straight", 0.5, 0.2), ("straight", -0.5, 0.2), ("straight", 0.5, 0.5),
                                               ("straight", 2.0, 0.5), ("straight", 0.03, 0.08), ("pivot", 90, 0.2),
                                               ("pivot", -90, 0.2), ("pivot", 180, 0.5)])
def test_a_move_goes_as_far_as_asked_and_ends(bot, kind, amount, speed):
    t0 = bot.clk.t
    need = bot.go(kind, amount, speed)["seconds"]
    d = bot.ended()
    assert d["why"] == "done" and d["still"]
    assert d["seconds"] == pytest.approx(need, abs=2.5)
    for p, w in d["wheels"].items():
        want = amount if kind == "straight" else math.radians(amount) * GEO.pivot_track_m / 2 * (-1 if p[0] == "L" else 1)
        assert w["ask_m"] == pytest.approx(want, abs=0.001)
        assert abs(w["error_m"]) < (0.012 if kind == "straight" else 0.03), (p, w)
        # one direction only, never above the asked speed and its trim, 0 first and last, then exactly one x
        vs = bot.sent(p, t0)
        wire = [float(c[2:]) for c in vs if c != "x"]
        sign = math.copysign(1, want) * (-1 if p[0] == "L" else 1)
        assert all(v * sign >= 0 and abs(v) <= min(speed + LIM.trim_turns_s, 0.5) for v in wire) and wire[0] == wire[-1] == 0
        assert vs.count("x") == 1 and vs[-1] == "x"
    if kind == "pivot":
        assert d["angle_deg"] == pytest.approx(amount, abs=6)      # wheels in the air run on a little
        assert re.search(r"asked [+-]\d+°, wheels say [+-]\d+° \(by LF and RR\), true heading not measured", did_words(d))
    bot.run(3)
    assert all(abs(s.v) < 0.01 for s in bot.sds.values())
    assert len(bot.said("move 1: the page asked")) == 2


def test_v_comes_every_250_ms_to_all_four_from_the_same_moment(bot):
    t0 = bot.clk.t
    bot.go("straight", 1.0, 0.2)
    bot.run(3)
    for p in POS:
        ts = [t for t, c in bot.link(p).sent if t >= t0 and c[0] == "v"]
        assert ts[0] - t0 <= 0.05 and all(b - a <= 0.3 for a, b in zip(ts, ts[1:])), p     # sooner when the speed changes


def test_one_at_a_time_and_the_next_one_after_it(bot):
    bot.go("straight", 0.3, 0.2)
    with pytest.raises(DriveRefused, match="a move is running: one at a time"):
        bot.go("pivot", 90, 0.2)
    assert bot.ended()["why"] == "done"
    bot.run(3)
    assert bot.go("straight", -0.3, 0.2)["number"] == 2
    assert bot.ended()["why"] == "done"


def test_only_the_last_ten_are_kept(bot):
    for _ in range(12):
        bot.go("straight", 0.03, 0.3)
        bot.ended()
        bot.run(2.5)
    assert [d["number"] for d in bot.moves.history["skid4"]] == list(range(3, 13))


# ------------------------------------------------------------------------------------------- refusals
@pytest.mark.parametrize("kind,amount,speed,why", [
    ("straight", 2.01, 0.5, "distance 2.01 m is above the limit of 2 m"), ("straight", -3, 0.5, "above the limit of 2 m"),
    ("pivot", 181, 0.5, "angle 181 degrees is above the limit of 180"), ("pivot", -200, 0.5, "above the limit of 180"),
    ("straight", 1, 0.51, "speed 0.51 turns/s is above the limit of 0.5"), ("straight", 1, 0, "above 0"),
    ("straight", 1, -0.2, "above 0"), ("straight", 1, 0.01, "under the smallest"), ("straight", 0, 0.2, "under the smallest"),
    ("pivot", 1, 0.2, "under the smallest"), ("straight", 2, 0.1, "the limit for one move is 30 s"),
    ("straight", float("nan"), 0.2, "not a number"), ("straight", float("inf"), 0.2, "not a number"),
    ("straight", None, 0.2, "not a number"), ("straight", "1", 0.2, "not a number"), ("straight", True, 0.2, "not a number"),
    ("straight", 1, float("nan"), "not a number"), ("spin", 1, 0.2, "straight or pivot")])
def test_asks_that_are_refused(bot, kind, amount, speed, why):
    for who in ("page", CHAT):
        bot.moves.chat_may["skid4"] = True
        bot.refused(why, kind=kind, amount=amount, speed=speed, who=who)


def flt(r, p, **kw):
    for k, v in kw.items():
        setattr(r.st(p), k, v)


@pytest.mark.parametrize("name,change,why", [
    ("handover off", lambda r: (r.tx(auto=False), r.run(3)), "handover switch is off"),
    ("handover off on one", lambda r: (setattr(r.sds["RR"], "tx_auto", False), r.run(3)), "RR: the handover switch is off"),
    ("enable off", lambda r: (r.tx(enable=False), r.run(3)), "the enable switch is off"),
    ("radio lost", lambda r: (r.tx(on=False), r.run(3)), "radio link"),
    ("one held by its brake", lambda r: flt(r, "LR", ph="brake-held"), "LR: the brake is held"),
    ("not armed", lambda r: flt(r, "LR", arm=False), "LR: the node is not armed yet"),
    ("fault", lambda r: flt(r, "RF", flt=3), "skid4 is held: RF shows fault 3, runaway"),
    ("serial", lambda r: flt(r, "RF", mode="serial"), "RF: the node is in mode serial"),
    ("no channel", lambda r: r.st("RF").cfg.update(ibus_auto=0), "RF: the node has no handover channel"),
    ("mark", lambda r: flt(r, "LF", dead={"at": 0, "text": "LF: pushed but no counts"}), "wheel mark"),
    ("just attached", lambda r: flt(r, "RR", attached_at=r.clk.t - 5), "RR: attached or restarted 5 s ago"),
    ("just restarted", lambda r: flt(r, "RR", restarted_at=r.clk.t - 5), "RR: attached or restarted 5 s ago"),
    ("stale", lambda r: (r.sds["LF"].go_silent(9), r.run(4)), "LF: the node is quiet"),
    ("rolling", lambda r: flt(r, "LR", r_tps=0.1), "LR: the wheel is not at rest"),
    ("side", lambda r: flt(r, "LR", side="right"), "LR: the node says side=right"),
    ("switch at attach", lambda r: flt(r, "LF", handover_at_attach=True), "already on when the node attached"),
    ("gone", lambda r: (r.found.pop("RF"), setattr(r.link("RF"), "thread", None), r.fleet.scan_once()), "RF: the node is not attached"),
    ("another wheel's place", lambda r: flt(r, "RF", position="LF"), "two nodes say they are this wheel|RF: no node"),
])
def test_start_conditions(bot, name, change, why):
    bot.moves.chat_may["skid4"] = True
    change(bot)
    for who in ("page", CHAT):
        with pytest.raises(DriveRefused, match=why):
            bot.go(who=who)
    assert bot.moves.refusal("skid4", bot.clk.t)
    assert not any(c[0] == "v" for p in POS if CHIPS[p] in bot.fleet.links for c in bot.sent(p))


@pytest.mark.parametrize("us,speed,ok", [(1000, 0.5, True), (1500, 0.5, True), (2000, 0.5, True)])
def test_every_range_of_the_robot_allows_every_speed(bot, us, speed, ok):
    bot.tx(range_us=us)
    bot.run(2)
    bot.go("straight", 0.3, speed)
    assert bot.ended()["why"] == "done"


@pytest.mark.parametrize("settings,why", [({"speed_max": "1", "range_lo": "0.3"}, r"allows 0.30 turns/s, and 0.4 is asked"),
                                          ({"speed_max": "16", "range_lo": "0.5"}, "as neutral, and a move ends at 0.08")])
def test_the_speed_range_must_fit(monkeypatch, tmp_path, settings, why):
    r = Robot(monkeypatch, tmp_path, settings=settings)
    r.refused(why, speed=0.4)


def test_all_four_must_be_there_and_on_the_list(monkeypatch, tmp_path):
    Robot(monkeypatch, tmp_path, wheels=("LF", "RF", "LR")).refused("RR: no node")
    r = Robot(monkeypatch, tmp_path, chips=[CHIPS[p] for p in ("LF", "RF", "LR")])
    r.refused("RR: this chip is not on the drive list")


def test_without_drive_or_geometry_there_are_no_moves(monkeypatch, tmp_path):
    r = Robot(monkeypatch, tmp_path, drive=False)
    assert r.moves is None and api.move(r.fleet, "straight", 0.3, 0.2)["ok"] is False
    assert "drive mode is off" in api.move_status(r.fleet)["text"] and api.move_stop(r.fleet)["ok"] is False
    assert Fleet([], drive=DriveConfig(frozenset(), 0.5), move_limits=None, geometries={"skid4": GEO}).moves is None
    assert Fleet([], drive=DriveConfig(frozenset(), 0.5), read_only=True, move_limits=LIM, geometries={"skid4": GEO}).moves is None


def test_no_wheel_of_the_machine_is_driven_alone(bot):
    with pytest.raises(DriveRefused, match="no wheel of it is driven alone"):
        bot.fleet.drive_start(CHIPS["LF"], 0.2, "page")


def test_a_page_that_is_not_heard_from_cannot_start(bot):
    bot.beating = False
    bot.run(2)
    bot.refused("not being heard from")


# ------------------------------------------------------------------------------------------- what ends it
def unplug(r, p):
    r.trs[p].gone = True


ENDS = [
    ("STOP", lambda r: r.moves.stop("the page"), "STOP from the page"),
    ("STOP by chat", lambda r: r.moves.stop(CHAT), "STOP from chat"),
    ("handover off", lambda r: r.tx(auto=False), "handover"),
    ("handover off at one node", lambda r: setattr(r.sds["RR"], "tx_auto", False), "RR: .*handover"),
    ("enable off", lambda r: r.tx(enable=False), "enable"),
    ("enable off at one node", lambda r: setattr(r.sds["LF"], "tx_enable", False), "LF: .*enable"),
    ("transmitter off", lambda r: r.tx(on=False), "radio"),
    ("radio lost at one node", lambda r: setattr(r.sds["LR"], "tx_on", False), "LR: .*radio"),
    ("a hang", lambda r: r.sds["RF"].hang(), "RF: .*(22|hang)"),
    ("a restart", lambda r: r.sds["RF"].restart(), "RF: "),
    ("a dead-encoder mark", lambda r: flt(r, "LF", dead={"at": 0, "text": "LF: pushed but no counts"}), "skid4 has a wheel mark"),
    ("a node silent", lambda r: r.sds["LR"].go_silent(20), "LR"),
    ("an unplug", lambda r: unplug(r, "RR"), "the link to RR was lost"),
    ("a link stuck", lambda r: setattr(r.link("RR"), "asleep", True), "the link to RR has not come round"),
    ("the page gone", lambda r: setattr(r, "beating", False), "^the page that started it is gone"),
    ("a wheel held", lambda r: setattr(r.sds["LF"], "stuck", True), "LF"),
    ("an encoder dead", lambda r: setattr(r.sds["LF"], "encoder_dead", True), "LF"),
]


@pytest.mark.parametrize("name,act,why", ENDS, ids=[e[0] for e in ENDS])
def test_every_end_stops_all_four_and_nothing_starts_again(bot, name, act, why):
    bot.go("straight", 2.0, 0.2)
    bot.run(3)
    assert all(abs(s.v) > 0.15 for s in bot.sds.values())
    t0 = bot.clk.t
    act(bot)
    d = bot.ended(within=12)
    assert re.search(why, d["why"]), d["why"]
    assert d["why"] != "done" and bot.clk.t - t0 < 11
    bot.tx(auto=True, enable=True, on=True)                     # everything back as it was: it must stay still
    bot.beating = True
    bot.run(6)
    for p, s in bot.sds.items():
        if name in ("a link stuck", "an unplug", "a node silent") and p in ("RR", "LR"):
            s.step(bot.clk.t)                                   # its own 1 s watchdog
        assert abs(s.v) < 0.01 and s.vt == 0, p
        cmds = bot.sent(p, t0) if CHIPS[p] in bot.fleet.links else []
        if "x" in cmds:
            assert cmds[-1] == "x" and cmds.count("x") == 1, (p, cmds)
        elif not (name in ("an unplug", "a link stuck") and p == "RR"):
            raise AssertionError(f"{p} was sent no x: {cmds}")
    assert not bot.moves.running and len(bot.moves.history["skid4"]) == 1
    assert bot.said("move 1: the page asked straight +2.00 m at 0.20 turns/s: ended after")


def test_one_wheel_stopping_stops_the_others_within_a_tenth_of_a_second(bot):
    bot.go("straight", 2.0, 0.2)
    bot.run(3)
    t0 = bot.clk.t
    bot.sds["RR"].hang()
    bot.run(1)
    ts = {p: next(t for t, c in bot.link(p).sent if t >= t0 and c == "x") - t0 for p in POS}
    assert max(ts.values()) <= 0.1, ts


def test_the_time_limit(monkeypatch, tmp_path):
    lim = Limits(**{**LIM.__dict__, "seconds": 12.0})
    r = Robot(monkeypatch, tmp_path, limits=lim)
    r.go("straight", 1.0, 0.2)
    for s in r.sds.values():
        s.cfg["range_lo"] = "0.05"                  # the driver holds it back: slower than asked
    d = r.ended()                               # all four alike: the schedule waits for them (Task 14), and the clock ends it
    assert d["why"] == "the time limit of 12 s for one move is up" and d["spread_m"] < 0.02
    r.run(4)
    for s in r.sds.values():
        s.cfg["range_lo"] = "0.33"
    r.go("straight", 1.0, 0.2)
    r.moves.running["skid4"].limits = Limits(**{**LIM.__dict__, "seconds": 6.0})     # a schedule always fits its limit
    d = r.ended()
    assert "the time limit of 6 s for one move is up" in d["why"] and d["seconds"] == pytest.approx(6, abs=0.1)
    assert 0 < d["mean_m"] < 0.9


def test_a_wheel_that_runs_past_or_backwards_ends_it(bot):
    bot.go("straight", 0.5, 0.2)
    bot.run(1)
    bot.sds["RF"].pos -= 200                        # RF counts + forward on the wire
    assert "RF turned 0.1 m the wrong way" in bot.ended()["why"]
    bot.run(3)
    bot.go("straight", 0.5, 0.2)
    bot.run(1)
    bot.sds["RF"].pos += 600
    assert "RF went 0.1 m past its target" in bot.ended()["why"]


def test_the_move_is_in_a_running_recording(monkeypatch, tmp_path):
    rec = Recorder(tmp_path / "rec", "test", free=lambda: 10 ** 12)
    r = Robot(monkeypatch, tmp_path, record=rec)
    name = r.fleet.record_start("skid4")
    r.moves.chat_may["skid4"] = True
    r.go("straight", 0.3, 0.2, who=CHAT)
    r.ended()
    with pytest.raises(DriveRefused):
        r.go("straight", 9, 0.2, who=CHAT)
    r.fleet.record_stop("skid4")
    rec.close()
    s = rec.summary(name)
    texts = [t for _, t in s["moves"]]
    assert len(texts) == 3 and "chat asked straight +0.30 m" in texts[0] and "done" in texts[1] and "LF +0." in texts[1]
    assert texts[2].startswith("move refused: chat asked straight +9.00 m")
    assert set(s["nodes"]) == set(POS) and "moves:" in report.recording_text(s)


# =========================================================================================== Part C: chat
def test_chat_may_ask_only_with_the_switch_on_and_it_is_off_at_the_start(bot):
    assert bot.moves.chat_may == {"skid4": False}
    d = api.move(bot.fleet, "straight", 0.3, 0.2)
    assert not d["ok"] and "nothing was sent" in d["text"] and "chat may ask" in d["text"]
    bot.moves.set_chat("skid4", True)
    d = api.move(bot.fleet, "straight", 0.3, 0.2)
    assert d["ok"] and "straight +0.30 m" in d["text"]
    bot.beating = False                                   # no browser at all: a chat move has no tab to be heard from
    bot.fleet.beats.clear()
    assert bot.ended()["why"] == "done"
    assert bot.moves.history["skid4"][-1]["who"] == "chat"
    text = api.move_status(bot.fleet)["text"]
    assert "Chat may ask: YES" in text and "chat asked straight +0.30 m" in text and "error" in text


def test_the_switch_turned_off_ends_a_chat_move_but_not_the_page_s(bot):
    bot.moves.set_chat("skid4", True)
    bot.go("straight", 1.0, 0.2, who=CHAT)
    bot.run(2)
    bot.moves.set_chat("skid4", False)
    assert "was turned off" in bot.ended()["why"]
    bot.run(3)
    bot.moves.set_chat("skid4", True)
    bot.go("straight", 0.3, 0.2)
    bot.run(1)
    bot.moves.set_chat("skid4", False)
    assert bot.ended()["why"] == "done"


def test_move_stop_works_with_the_switch_off_and_with_nothing_running(bot):
    bot.go("straight", 1.0, 0.2)
    bot.run(2)
    assert api.move_stop(bot.fleet)["ok"]
    assert "STOP from chat" in bot.ended()["why"]
    t0 = bot.clk.t
    d = api.move_stop(bot.fleet)
    bot.run(0.2)
    assert d["ok"] and "no move was running" in d["text"] and all(bot.sent(p, t0) == ["x"] for p in POS)


def test_the_tools(monkeypatch, bot):
    face = load_face(monkeypatch, bot.fleet, bot.clk)
    asked = []

    def fetch(path, method="GET", query=None, timeout=6.0):
        asked.append((method, path))
        q = query or {}
        return {"/api/fleet/move": lambda: api.move_status(bot.fleet),
                "/api/fleet/move/stop": lambda: api.move_stop(bot.fleet),
                "/api/fleet/move/straight": lambda: api.move(bot.fleet, "straight", q["distance_m"], q["speed"]),
                "/api/fleet/move/pivot": lambda: api.move(bot.fleet, "pivot", q["angle_deg"], q["speed"])}[path]()
    monkeypatch.setattr(face, "fetch", fetch)
    assert face.move_straight(0.3, 0.2).startswith("NOT DONE: refused, nothing was sent")
    bot.moves.set_chat("skid4", True)
    n = len(asked)
    for m, v in ((1.1, 0.2), (-1.1, 0.2), (0.5, 0.31)):                      # chat's own limit, in its face (Task 16)
        assert face.move_straight(m, v).startswith("NOT DONE") and "at most 1 m at 0.3" in face.move_straight(m, v)
        assert "at most 1 m at 0.3" in face.move_route([{"angle_deg": 90, "speed": 0.5}, {"distance_m": m, "speed": v}])
    assert len(asked) == n                                                   # not even asked
    assert "started" in face.move_pivot(30, 0.2)
    bot.run(1)
    assert "RUNNING: move 1, chat asked pivot +30°" in face.move_status()
    assert face.move_stop().startswith("STOP from chat")
    bot.ended()
    assert "true heading not measured" in face.move_status()
    assert set(m for m, p in asked if p != "/api/fleet/move") == {"POST"}
    for fn in (face.move_straight, face.move_pivot):
        doc = " ".join(fn.__doc__.split())
        assert "MOVES THE ROBOT" in doc and "handover switch" in doc and "chat may ask" in doc and "at most" in doc


def test_no_tool_takes_a_line_a_duty_or_one_wheel_s_speed(monkeypatch, bot):
    import inspect
    face = load_face(monkeypatch, bot.fleet, bot.clk)
    src = (ROOT / "faces" / "fleet_mcp.py").read_text(encoding="utf-8")
    tools = {n: list(inspect.signature(getattr(face, n)).parameters) for n in re.findall(r"^def (\w+)\(", src, re.M)
             if f"@logged\ndef {n}(" in src}
    assert tools == {"fleet_status": [], "node_events": ["node", "n"], "transmitter": [], "pi_health": [], "usb_ports": [],
                     "recordings": ["name"], "identify": ["node"], "move_straight": ["distance_m", "speed"],
                     "move_pivot": ["angle_deg", "speed"], "move_route": ["moves"], "move_stop": [], "move_status": []}


def routes(fleet):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    app = FastAPI()
    api.register(app, fleet)
    return TestClient(app)


def test_the_routes(bot, monkeypatch, tmp_path):
    web = routes(bot.fleet)
    face = {"X-Fleet-Face": "mcp"}
    bot.moves.set_chat("skid4", True)
    q = {"distance_m": 0.3, "speed": 0.2}
    assert web.post("/api/fleet/move/straight", params=q).status_code == 400 and not bot.moves.running     # no header
    assert web.get("/api/fleet/move/straight", params=q).status_code == 405
    assert web.post("/api/fleet/move/straight", params={"distance_m": 0.3}, headers=face).status_code == 422
    assert web.post("/api/fleet/move/straight", params={"distance_m": "nan", "speed": 0.2}, headers=face).status_code == 400
    assert web.post("/api/fleet/move/straight", params=q, headers=face).json()["ok"] and bot.moves.running
    assert web.post("/api/fleet/move/stop").json()["ok"]             # a stop needs no header
    assert "STOP from chat" in bot.ended()["why"]
    assert web.get("/api/fleet/move").json()["ok"] and web.get("/api/fleet/info").json()["moves"] is True
    r = Robot(monkeypatch, tmp_path / "b", drive=False, ready=False)
    web = routes(r.fleet)                                      # a program that may never drive: the three routes do not exist
    assert web.post("/api/fleet/move/straight", params=q, headers=face).status_code in (404, 405)
    assert web.post("/api/fleet/move/stop", headers=face).status_code in (404, 405)
    assert web.get("/api/fleet/move").json()["ok"]


def test_the_face_sends_the_header(monkeypatch, bot):
    face = load_face(monkeypatch, bot.fleet, bot.clk)
    src = (ROOT / "faces" / "fleet_mcp.py").read_text(encoding="utf-8")
    assert '"X-Fleet-Face": "mcp"' in src and api.FACE_HEADER == "X-Fleet-Face"
    assert urllib.request.Request("http://x/", headers={"X-Fleet-Face": "mcp"}).get_header("X-fleet-face") == "mcp"
    assert face.READ_ONLY_HERE is False


def test_the_program_builds_moves_from_its_files():
    assert isinstance(Fleet([], drive=load_config(ROOT / "config" / "drive.json"), move_limits=LIM,
                            geometries={"skid4": GEO}).moves, Moves)
