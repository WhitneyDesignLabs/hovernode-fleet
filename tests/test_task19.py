"""Task 19 Part A: places without a sensor; which reading counts; too close is let go after 20 cm the other way. Stand-ins only."""
from pathlib import Path

import pytest

from hovernode_fleet import api, sonar
from hovernode_fleet.moves import SIDES

from test_task14_bench import bench, fm  # noqa: F401  (the fixture)
from test_task17 import Seen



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
    for on in (False, True):
        for fitted, bare in (((0, 1), True), (tuple(range(6)), False)):
            words = sonar.rule_words(sonar.Guard(sonar.Sonar(fitted=fitted), None, "skid4", on))
            assert ("straight moves backwards are NOT guarded" in words) is bare


@pytest.fixture
def two(monkeypatch, tmp_path):
    seen = Seen(monkeypatch, tmp_path, rule=True)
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
    with pytest.raises(Exception, match="the way forwards is closed"):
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


# ================================================================================================= Addition 1: the count by speed
@pytest.mark.parametrize("values,slow,fast", [
    ([1300, 380, 1300, 420, 1300, 1300], 380, 1300),                  # two strays: they end a slow one if near enough, a fast one not
    ([1300, 380, 420, 395, 1300, 1300], 380, None),                   # three of six
    ([1300, 380, 420, 395, 1300, 400], 380, 380), ([1300, 1300, 390, 388, 386, 384], 384, 384),
    ([390, 390, 390, 390], 390, 390), ([390, 390, 390], 390, None), ([390, 390, 390, 390, 0, 0, 0], 390, None)])
def test_above_three_tenths_a_distance_must_show_four_times_in_six(values, slow, fast):
    s, _ = said([(v, 0, 0, 0, 0, 0) for v in values])
    assert (s.counts(0), s.counts(0, sonar.FAST)) == (slow, fast)


@pytest.mark.parametrize("speed,odd,ends", [(0.2, 250, True), (0.3, 250, True), (0.31, 250, False), (0.5, 250, False)])
def test_two_strays_in_five_lines_end_only_a_slow_straight(two, speed, odd, ends):
    two.r.go("straight", 1.0, speed)
    two.run(2)
    for mm in (odd, 1840, odd, 1840, 1840, 1840, 1840, 1840):
        n = two.sonar.lines
        two.board.mm[0] = mm
        two.run(1, until=lambda: two.sonar.lines > n)
    assert two.ended()["why"].startswith("OBSTACLE STOP") is ends


# =================================================================================================== Part C: the box on the floor
@pytest.fixture
def boxed(bench):  # noqa: F811
    """The floor program with two sensors in front and a box that comes nearer as the robot goes."""
    r, run = bench, bench.run
    r.sonar, r.board, r.box = sonar.Sonar(clock=lambda: r.clk.t, fitted=(0, 1)), sonar.StandInBoard(), 1500
    r.guard = sonar.Guard(r.sonar, r.moves, "skid4", True)
    r.fleet.sonar, r.fleet.guard = r.sonar, r.guard
    r.board.mm = [2500, 2500, -1, -1, -1, -1]
    size = r.moves.geometries["skid4"].circumference_m

    def gone():
        w = [r.fleet.wheel_now[st.chip][0] * st.machine_factor() / st.cpr * size for st in r.fleet.nodes.values()]
        return sum(w) / len(w)

    def fed(seconds):
        for _ in range(max(1, int(round(seconds * 50)))):
            run(0.02)
            r.board.mm[1] = 2500 if r.box is None else max(30, round(r.box - (gone() - r.zero) * 1000))
            for text in r.board.poll(r.clk.t):
                r.sonar.line(text, r.clk.t)
            r.guard.look(r.clk.t)
    r.zero = gone()
    r.run = fed
    fed(1)
    return r


@pytest.mark.parametrize("name,limit", [("box-0.2", 370), ("box-0.3", 370), ("box-0.5", 375)])          # the set 30 cm, and what it needs at worst at 0.2
def test_the_box_ends_it_then_no_further_then_on_and_home(boxed, name, limit):
    r = boxed
    assert fm.go(r.bench, name) == 0, r.bench.end
    d = r.moves.history["skid4"][-1]
    left = 1500 - d["mean_m"] * 1000
    assert d["why"].startswith("OBSTACLE STOP") and 300 < left < limit + 5
    r.run(3)
    assert fm.go(r.bench, "refused") == 0, r.bench.end
    assert len(r.moves.history["skid4"]) == 1
    r.box = None
    r.run(2)
    assert fm.go(r.bench, "half") == 1 and "is closed" in r.bench.end                 # nothing seen any more does not open it
    r.run(3)
    assert fm.go(r.bench, "half-back") == 0, r.bench.end
    r.run(3)
    assert fm.go(r.bench, "half") == 0, r.bench.end
    r.run(3)
    assert fm.go(r.bench, "home") == 0, r.bench.end
    assert abs(sum(m["mean_m"] for m in r.moves.history["skid4"])) < 0.03


def test_when_the_rule_fails_the_script_stops_it_and_says_so(boxed):
    boxed.guard.on = False
    assert fm.go(boxed.bench, "box-0.3") == 1 and "THE STOP RULE DID NOT END IT" in boxed.bench.end
    assert boxed.moves.history["skid4"][-1]["mean_m"] < 1.45


def test_an_ask_that_should_be_refused_and_is_not_is_stopped_at_once(boxed):
    boxed.box = None
    assert fm.go(boxed.bench, "refused") == 1 and "IT WAS TAKEN" in boxed.bench.end
    boxed.run(3)
    assert boxed.moves.history["skid4"][-1]["mean_m"] < 0.1 and SIDES["front"] == 1


def test_the_way_home_is_the_sum_of_the_straight_moves_since_a_turn():
    def mv(kind, m):
        return {"kind": kind, "mean_m": m}
    assert fm.way_home([mv("straight", 2.0), mv("pivot", 0.0), mv("straight", 1.1), mv("straight", 0.5), mv("straight", -0.5)]) == 1.1
    assert fm.way_home([]) == 0 and fm.way_home([mv("pivot", 0.0)]) == 0
