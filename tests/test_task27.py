"""Task 27: slower in a turn, a firmer hand, net A3, and the choice between them on the page. The stand-ins and the rig are those of Task 26."""
import json
import re

import pytest

from hovernode_fleet import heading, pilot, shadow

from test_task12 import POS, ROOT
from test_task26 import CFG, GOLD, Rig, rig, still  # noqa: F401

FULL = 2.0 * 0.66
SPEED = 0.20 / 0.5021


def says(rig, monkeypatch, steer, net="a2"):
    monkeypatch.setattr(rig.p.own[net], "out", lambda x: [steer, -1.0])


def told(rig):
    """What the four wheels are told now, + forward."""
    return {p: rig.r.link(p).drive.target for p in POS}


# ============================================================================================================ net A3
def test_a3_answers_as_in_the_training(monkeypatch):
    import random
    monkeypatch.chdir(ROOT)
    net, r = shadow.Net("net/models/a3.json"), random.Random(7)
    assert (net.letter, net.sha, net.made, net.rate) == ("a3", GOLD["sha256"]["a3"], ((0, 1, 2), 3, 2000.0, (0, 3, 6, 10)), None)
    x = [[r.random() for _ in range(12)] + [r.uniform(-1.5, 1.5)] for _ in range(1000)]
    assert max(abs(u - v) for row, want in zip(x, GOLD["answers"]["a3"], strict=True) for u, v in zip(net.out(row[:12]), want)) < 1e-6
    d = json.loads((ROOT / "net" / "models" / "a3.json").read_text())
    assert d["rows"] == 19655 and len(d["trained_on"]) == 14 and not set(d["trained_on"]) & set(d["held_back"])


# ============================================================================================================ the rule and the gain
@pytest.mark.parametrize("steer,left", [(0, 1), (0.3, 1), (0.55, 0.5), (0.8, 0), (1, 0), (0.2999, 1), (0.9, 0), (0.425, 0.75)])
def test_the_speed_falls_with_the_steering(steer, left):
    assert CFG.going(steer) == pytest.approx(left) and CFG.going(-steer) == pytest.approx(left)


@pytest.mark.parametrize("gain,out,use", [(1.3, 0.5, 0.65), (1.3, 0.8, 1), (1.3, -0.9, -1), (1.3, 1, 1), (1.0, 0.7, 0.7), (1.15, -0.4, -0.46), (1.3, 0, 0)])
def test_the_gain_and_its_cap(gain, out, use):
    assert pilot.Way("a2", gain).steering(out) == pytest.approx(use)


@pytest.mark.parametrize("out,gain,slower", [(0.0, 1.0, True), (0.3, 1.0, True), (0.55, 1.0, True), (0.8, 1.0, True), (1.0, 1.0, True), (-1.0, 1.3, True), (0.5, 1.3, True), (0.5, 1.3, False), (0.9, 1.3, False)])
def test_what_the_wheels_are_told_then(rig, monkeypatch, out, gain, slower):  # noqa: F811
    says(rig, monkeypatch, out)
    rig.p.set_way(gain=gain, slower=slower)
    mv = rig.go()
    rig.run(4)
    assert rig.runs
    s = max(-1, min(1, out * gain))
    ahead = SPEED * (min(1, max(0, (0.8 - abs(s)) / 0.5)) if slower else 1)
    turn = 0.5 * pilot.share(1500 + 500 * s, 20) * FULL
    for p, v in told(rig).items():
        want = ahead + (turn if p[0] == "L" else -turn)
        assert v == pytest.approx(0 if abs(want) <= 0.03 else want, abs=0.002), p
    assert mv.steering == pytest.approx(s) and sum(told(rig).values()) / 4 * 0.5021 <= 0.208       # a wheel near neutral is told 0, which adds a little, as in Task 26
    rig.hand(False)
    rig.over()


def test_with_both_off_every_wheel_is_told_what_it_was_told_in_task_26(rig):  # noqa: F811
    """The made-up recording through net A2, row by row, against the sum of Task 26 written out here, with and without something ahead."""
    mv, net, lim = rig.go(), rig.p.own["a2"], rig.r.moves.limits
    i, n = shadow.Inputs(net.made), 0
    for k, d in enumerate(GOLD["rows"]):
        x = i.row(d)
        if x is None:
            continue
        a = max(-1.0, min(1.0, net.out(x)[0]))
        rig.p.answer = (a, 0.0, "a2")
        for since, cap in ((0.4, float("inf")), (9.0, float("inf")), (9.0, 0.22)):
            mv.cap = cap
            slow = min(1.0, (lim.crawl_turns_s + lim.speed_up_turns_s2 * since) / mv.speed, cap / mv.speed)
            for p in POS:
                thr, st = mv.speed / FULL, 0.0 if abs(500 * a) <= 20 else (500 * a - (20 if a > 0 else -20)) / 480
                want = max(-1, min(1, thr + (0.5 if p[0] == "L" else -0.5) * st)) * FULL * slow
                assert mv._told(p, mv.begun + since) == pytest.approx(0 if abs(want) <= 0.02 * FULL * 1.1 else want, abs=0.00051)
                n += 1
    assert n > 2000


def test_something_ahead_slows_the_way_forward_and_not_a_turn_on_the_spot(rig):  # noqa: F811
    rig.p.set_way(slower=True)
    mv = rig.go()
    now = mv.begun + 9

    def four(a, cap):
        rig.p.answer, mv.cap = (a, now, "a2"), cap
        return mv._told("LF", now), mv._told("RF", now)
    for a in (0.0, 0.2, 0.3, 0.45, 0.55, 0.7, 0.79, 0.8, 1.0):
        free, held = four(a, float("inf")), four(a, 0.12)
        ahead = SPEED * CFG.going(a)
        assert sum(held) / 2 <= 0.12 + 0.03 and sum(free) / 2 == pytest.approx(ahead, abs=0.02)      # never faster forward than the rule allows
        if ahead <= 0.12:
            assert held == free                                                     # as slow as that already
        else:
            assert held[0] == pytest.approx(free[0] * 0.12 / ahead, abs=0.002)
    assert four(0.9, 0.12) == pytest.approx((0.57, -0.57), abs=0.05)


@pytest.mark.parametrize("sensor", [0, 1, 2])
def test_a_turn_on_the_spot_still_ends_at_the_front_sensors(rig, monkeypatch, sensor):  # noqa: F811
    says(rig, monkeypatch, 0.9)
    rig.p.set_way(slower=True)
    mv = rig.go()
    rig.run(2)
    rig.board.mm[sensor] = CFG.nears[sensor] - 10
    assert rig.run(1, until=lambda: mv.why is not None) and mv.why.startswith("OBSTACLE STOP")
    rig.over()


# ============================================================================================================ the choice on the page
def test_the_way_counts_from_the_next_stretch_on(rig, monkeypatch):  # noqa: F811
    says(rig, monkeypatch, 0.2)
    says(rig, monkeypatch, -0.4, "a3")
    assert rig.p.way == pilot.Way("a2", 1.0, False)                                # every start of the program: as on 31 Dec
    mv = rig.go()
    rig.run(1)
    rig.p.set_way("a3", 1.3, True)
    rig.run(2)
    assert rig.runs and mv.steering == pytest.approx(0.2) and mv.way == pilot.Way("a2", 1.0, False)
    assert rig.p.status(rig.r.clk.t)["way"] == "net A2, steering x1, same speed in turns"
    rig.hand(False)
    rig.over()
    rig.run(2)
    assert rig.p.status(rig.r.clk.t)["way"] == "net A3, steering x1.3, slower in turns"
    mv = rig.go()
    rig.run(1)
    assert mv.steering == pytest.approx(-0.52) and mv.way.net == "a3"
    rig.hand(False)
    rig.over()
    rig.run(1)
    rig.p.set_way("a2", 1.0, False)                                                # the one tap back
    rig.hand(True)                                                                  # at once after it: no answer of the other net is used
    assert rig.run(5, until=lambda: rig.runs) and rig.p.stretch.way == pilot.Way("a2", 1.0, False)
    rig.run(0.5)
    assert rig.p.stretch.steering == pytest.approx(0.2)
    d = rig.recorded()
    said = [x["e"] for x in d if x.get("k") == "machine"]
    started = [t for t in said if ": started." in t]
    assert [re.search(r"stretch \d+: (.*?): 0\.20 m/s", t)[1] for t in started] == ["net A2, steering x1, same speed in turns", "net A3, steering x1.3, slower in turns", "net A2, steering x1, same speed in turns"]
    assert [re.search(r"Net (\w+);", t)[1] for t in started] == [rig.p.own[k].sha for k in ("a2", "a3", "a2")]
    used = [x["by"][1] for x in d if x.get("k") == "row" and x["by"][0] == "net" and x["by"][1] is not None]
    assert set(used) == {0.2, -0.52}                                                # the steering in use: after the gain


def test_only_what_the_page_offers_is_taken(rig):  # noqa: F811
    for bad in ({"net": "b"}, {"net": "a"}, {"gain": 2}, {"gain": 0.5}, {"gain": 1.4}, {"net": ""}):
        rig.p.set_way(**bad)
        assert rig.p.way == pilot.Way("a2", 1.0, False)
    for g in pilot.GAINS:
        rig.p.set_way(gain=g)
        assert rig.p.way.gain == g


def test_the_stretch_is_not_ended_by_turning_on_the_spot(rig, monkeypatch):  # noqa: F811
    """Ten seconds of it: every wheel makes way, and nobody takes the turn for a fault."""
    says(rig, monkeypatch, 1.0)
    rig.p.set_way(slower=True)
    rig.p.set_seconds(60)
    rig.go()
    rig.run(10)
    assert rig.runs and told(rig) == pytest.approx({"LF": 0.66, "LR": 0.66, "RF": -0.66, "RR": -0.66}, abs=0.002)
    rig.hand(False)
    rig.over()
    still(rig)


def test_the_phone_shows_the_way_small(rig):  # noqa: F811
    rig.r.fleet.heading = heading.Heading(rig.r.clk)
    rig.p.set_way(gain=1.15)
    assert heading.status(rig.r.fleet)["drive"]["way"] == "net A2, steering x1.15, same speed in turns"
    page = (ROOT / "hovernode_fleet" / "heading_phone.html").read_text(encoding="utf-8")
    assert "id=way" in page and "w.way" in page


def test_the_page_says_when_the_pi_moves_nothing():
    from types import SimpleNamespace as N

    from hovernode_fleet.page import MovesPanel
    for drive, net, chat in ((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 1)):
        me = N(moves=N(fleet=N(drive_on=bool(drive))), pilot=N(on=bool(net)))
        assert bool(MovesPanel.nothing_moves(me, bool(chat))) == (not (drive or net or chat))


def test_the_list_of_stretches_out_of_a_recording(rig, monkeypatch):  # noqa: F811
    """bench/stretches.py, for the comparison and for the film: it reads the words the program writes."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("stretches", ROOT / "bench" / "stretches.py")
    st = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(st)
    says(rig, monkeypatch, 0.1)
    rig.p.set_seconds(3)
    rig.go()
    rig.over()
    rig.hand(False)
    rig.run(2)
    rig.p.set_way(gain=1.3, slower=True)
    rig.go()
    rig.run(1.5)
    rig.hand(False)
    rig.over()
    rig.recorded()
    (f,) = rig.folder.glob("*.jsonl")
    runs, rows = st.read(f)
    assert [s["way"] for s in runs] == ["net A2, steering x1, same speed in turns", "net A2, steering x1.3, slower in turns"]
    assert [s["took"] for s in runs] == [False, True] and runs[0]["why"] == "the time limit of 3 s is up" and 2.9 < runs[0]["s"] < 3.1 and runs[0]["m"] > 0.2
    lap = [{"y": [-d, 0, 0, 0], "by": ["net" if d < 200 else "scott", None, None], "m": d, "w": d} for d in range(0, 400, 5)]
    assert [(c, alone) for c, alone, _ in st.corners(lap, [(20, 92), (286, 12)], 0)] == [("20-92", True), ("286-12", False)]
