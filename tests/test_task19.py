"""Task 19 Part A: places without a sensor; which reading counts; too close is let go after 20 cm the other way. Stand-ins only."""
from pathlib import Path

import pytest

from hovernode_fleet import api, sonar

from test_task17 import Seen

BOTH = ((0.3, 300.0), (0.5, 400.0))


def said(rows, fitted=(0, 1, 2, 3, 4, 5)):
    s, out = sonar.Sonar(clock=lambda: 0, fitted=fitted), []
    for n, mm in enumerate(rows):
        s.line(sonar.make_line(n, mm), n * 0.105)
        out.append(s.nearest("front", n * 0.105))
    return s, out


@pytest.mark.parametrize("values,want", [
    ([995, 995, 995, 995, 995], 995), ([995, 995, 571, 995, 995], 995),            # one odd line is no thing
    ([995, 571, 995, 995, 571], 571), ([571, 995, 995, 995, 995, 571], 995),       # twice in five lines is; twice in six is not
    ([900, 880, 860, 840, 820], 820), ([0, 0, 2176, 0, 0], None), ([0, 700, 0, 0, 640], 640), ([700, 0, 0, 0, 590], None), ([400], None)])
def test_the_nearest_that_shows_twice_in_five_lines(values, want):
    s, out = said([(v, 0, 0, 0, 0, 0) for v in values])
    assert out[-1] == (True, want)


def test_no_answer_counts_at_once_and_an_old_line_never():
    s, out = said([(900, 0, 0, 0, 0, 0), (900, 0, 0, 0, 0, 0), (900, -1, 0, 0, 0, 0)])
    assert out[-1] == (False, 900)
    s.line(sonar.make_line(9, (400, 0, 0, 0, 0, 0)), 5.0)             # the board was away: one line is one line again
    assert s.nearest("front", 5.0) == (True, None)


def test_a_place_with_no_sensor_is_no_obstacle_and_a_side_with_none_is_said_to_be_bare():
    s, out = said([(900, 880, -1, -1, -1, -1)] * 2, fitted=(0, 1))
    assert out[-1] == (True, 880) and s.guarded("rear") == ()
    v = s.view(0.105)
    assert [sonar.place_words(i, v) for i in range(6)] == ["90 cm", "88 cm"] + ["not fitted"] * 4
    for rule in ((), BOTH):
        assert "straight moves backwards are NOT guarded" in sonar.rule_words(rule, BOTH, (0, 1)) and "NOT guarded" not in sonar.rule_words(rule, BOTH)


@pytest.fixture
def two(monkeypatch, tmp_path):
    seen = Seen(monkeypatch, tmp_path, rule=BOTH)
    seen.sonar.fitted = (0, 1)
    seen.board.mm = [1840, 0, -1, -1, -1, -1]
    seen.run(1)
    return seen


def test_with_two_in_front_it_stops_forwards_and_goes_back_unguarded(two):
    r = two.r
    r.go("straight", 1.0, 0.3)
    two.run(2)
    assert r.moves.running
    two.board.mm[1] = 280
    two.run(1)
    d = two.ended()
    assert d["why"].startswith("OBSTACLE STOP") and "front" in d["why"]
    two.run(2)
    with pytest.raises(Exception, match="in the way"):
        r.go("straight", 0.5, 0.3)
    r.go("straight", -0.5, 0.3)
    two.run(6)
    assert two.ended()["why"] == "done"
    two.board.mm[1] = -1                                              # a fitted one that falls silent
    two.run(1)
    assert r.moves.obstacles["skid4"]["front"]["mm"] is None
    r.fleet.sonar, r.fleet.guard = two.sonar, two.guard
    text = api.distances(r.fleet)["text"]
    assert "front centre no answer; front right not fitted" in text and "backwards are NOT guarded" in text


def test_too_close_is_let_go_after_twenty_centimetres_the_other_way(two):
    r = two.r
    for mm in (90, 60, 40, 0):
        two.board.mm[0] = mm
        two.run(0.25)
    assert two.sonar.close[0] and two.sonar.nearest("front", r.clk.t) == (True, sonar.TOO_CLOSE_MM)
    two.run(5)
    assert two.sonar.close[0]                                         # standing still changes nothing
    r.go("pivot", 90, 0.5)
    two.run(5)
    assert two.ended()["why"] == "done" and two.sonar.close[0]          # nor does a turn
    r.go("straight", -0.15, 0.2)
    two.run(5)
    assert two.sonar.close[0]
    r.go("straight", -0.1, 0.2)
    two.run(5)
    assert not two.sonar.close[0] and "front" not in r.moves.obstacles["skid4"]
    r.go("straight", 0.1, 0.2)
    two.run(4)
    assert two.ended()["why"] == "done"


def test_the_calm_view_says_steady_jumpy_or_nothing():
    import importlib.util
    spec = importlib.util.spec_from_file_location("sensor_view", Path(__file__).parents[1] / "bench" / "sensor_view.py")
    view = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(view)
    one_odd = view.summary([740, 736, 731, 415, 740, 736, 740, 736, 731, 740, 736])
    assert one_odd["kind"] == "steady" and one_odd["big"] == "74 cm"
    assert view.summary([0] * 15 + [900] * 3)["big"] == "nothing"
    assert view.summary([500, 1500, 2000, 0, 900, 1100])["kind"] == "jumpy"
    assert view.summary([])["big"] == "no readings"
