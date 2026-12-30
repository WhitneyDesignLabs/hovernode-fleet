"""Task 20: a way that stays closed after an obstacle stop; how close is Scott's to set, on the page and with a dial; a straight slows down for what
is ahead; where the sensors sit is only in the settings. Stand-ins only."""
import json
import math

import pytest

from hovernode_fleet import api, sonar
from hovernode_fleet.moves import closed_words

from test_task12 import POS, ROOT
from test_task14_bench import bench, fm  # noqa: F401  (the fixture)
from test_task17 import AT, NO, Seen
from test_task18 import recorded
from test_task19 import boxed, two  # noqa: F401  (fixtures)

SHUT = "the way forwards is closed"


def shut(r):
    return "front" in r.moves.closed["skid4"]


def stop_it(two):  # noqa: F811
    """Drives at 0.3 until something at 30 cm stops it; then nothing is seen any more."""
    two.r.go("straight", 1.0, 0.3)
    two.run(1.5)
    two.board.mm[1] = 300
    assert two.ended()["why"].startswith("OBSTACLE STOP")
    two.board.mm[1] = 0
    two.run(3)
    assert shut(two.r) and "front" not in two.r.moves.obstacles["skid4"]


# ============================================================================================================== the closed way
def test_it_stays_closed_with_nothing_near_and_after_a_turn_and_opens_after_twenty_centimetres_back(two):  # noqa: F811
    r = two.r
    stop_it(two)
    two.run(30)
    with pytest.raises(Exception, match=SHUT):
        r.go("straight", 0.5, 0.3)
    for angle in (180, -90, 180):
        r.go("pivot", angle, 0.5)
        assert two.ended()["why"] == "done"
        two.run(2)
    assert shut(r)
    for m, closed in ((-0.12, True), (-0.12, False)):
        r.go("straight", m, 0.2)
        assert two.ended()["why"] == "done"
        two.run(2)
        assert shut(r) is closed
    assert r.said("the way forwards is open again: the robot has gone 20 cm the other way")
    r.go("straight", 0.1, 0.2)
    assert two.ended()["why"] == "done"


def test_going_on_towards_it_by_radio_starts_the_twenty_centimetres_afresh(two):  # noqa: F811
    g, r = two.guard, two.r
    stop_it(two)
    where = dict(r.fleet.wheel_now)
    size = g._size()

    def gone(m):                                                  # 2 cm at a time, as the sticks would drive it
        for _ in range(round(abs(m) / 0.02)):
            for st in r.fleet.nodes.values():
                p, u, _t = where[st.chip]
                where[st.chip] = (p + round(math.copysign(0.02, m) / size * st.cpr * st.machine_factor()), u, r.clk.t)
            r.fleet.wheel_now.update(where)
            g._gone()
    gone(-0.15)
    gone(0.10)
    gone(-0.10)
    assert shut(r)
    gone(-0.06)
    assert not shut(r)


def test_the_button_opens_it_but_not_past_something_that_is_seen(two):  # noqa: F811
    r = two.r
    stop_it(two)
    two.board.mm[1] = 280
    two.run(1)
    two.guard.open_way("front")
    assert not shut(r) and r.said("the way forwards is open again: Scott opened it on the page")
    with pytest.raises(Exception, match="something is in the way"):
        r.go("straight", 0.5, 0.3)
    two.board.mm[1] = 0
    two.run(1)
    r.go("straight", 0.1, 0.2)
    assert two.ended()["why"] == "done"


def test_a_lower_setting_does_not_open_it_and_after_the_button_it_counts(two):  # noqa: F811
    r, g = two.r, two.guard
    g.least_mm = 50
    stop_it(two)
    two.board.mm[1] = 280
    two.run(1)
    g.set_near(50, sonar.BY_PAGE)
    two.run(3)
    assert shut(r)
    g.open_way("front")
    assert not shut(r) and not r.moves.obstacles["skid4"]           # 28 cm is far enough for 5 cm
    r.go("straight", 0.1, 0.2)
    assert two.ended()["why"] == "done"


def test_chat_reads_that_it_is_closed_and_has_no_way_to_open_it_or_to_set_how_close(two):  # noqa: F811
    from fastapi import FastAPI
    r = two.r
    r.fleet.sonar, r.fleet.guard = two.sonar, two.guard
    stop_it(two)
    text = api.distances(r.fleet)["text"]
    assert "CLOSED: the way forwards is closed" in text and "20 cm back" in text and 'button "Open the way forwards"' in text
    assert "CLOSED: " in api.move_status(r.fleet)["text"] and api.distances(r.fleet)["shut"] == ["front"]
    app = FastAPI()
    api.register(app, r.fleet)
    posts = sorted(x.path for x in app.routes if "POST" in getattr(x, "methods", ()))
    assert posts and not [p for p in posts if "sonar" in p or "near" in p or "open" in p]
    assert "forward, or" in closed_words("rear", {"mm": 200, "who": "x"})


# ================================================================================================================= how close
def test_it_starts_at_thirty_and_its_least_goes_by_what_stands_out():
    def least(over, fitted=(0, 1)):
        return sonar.Guard(sonar.Sonar(fitted=fitted), None, "skid4", True, overhang=over)
    assert [least(o).least_mm for o in ((None, None), (0, None), (7.5, None), (3, 30))] == [200, 50, 130, 80]
    assert least((3, None), (0, 4)).least_mm == 200                  # a sensor at the rear, and nothing known of the rear
    g = least((0, 0))
    assert g.near_mm == 300 and "every start" in g.near_words()
    for ask, got in ((10, 50), (500, 400), (123, 120)):
        g.set_near(ask, sonar.BY_PAGE)
        assert g.near_mm == got and "on the page" in g.near_words()


def test_five_centimetres_is_within_reach_at_two_tenths():
    assert sonar.need_mm(0.2 * 0.5021) + sonar.CLOSEST_MM < sonar.NEAR_MM and sonar.need_mm(0.1) == pytest.approx(66, abs=1)
    assert sonar.need_mm(0.15) == pytest.approx(98.5, abs=1) and sonar.need_mm(0.22, sonar.FAST) == pytest.approx(202, abs=1)
    many = [sonar.need_mm(v / 100) for v in range(5, 40)]
    assert many == sorted(many)


@pytest.fixture
def dial(two):  # noqa: F811
    two.guard.least_mm, two.guard.dial, two.guard.dial_at = 50, 9, None

    def turn(us, seconds=1.5):
        for s in two.r.sds.values():
            s.tx_dials = (us, 1133)
        two.run(seconds)
        return two.guard.near_mm, two.guard.who
    two.turn = turn
    two.run(2)
    return two


def test_the_dial_counts_once_it_is_moved_and_the_last_one_moved_wins(dial):
    g, turn = dial.guard, dial.turn
    assert turn(1311) == turn(1312) == turn(1340) == (300, "")           # where it stands, and its trembling, set nothing
    assert turn(1000) == (50, sonar.BY_DIAL) and turn(2000) == (400, sonar.BY_DIAL) and turn(1500) == (220, sonar.BY_DIAL)
    assert turn(1530) == (240, sonar.BY_DIAL)                             # now it is followed
    g.set_near(100, sonar.BY_PAGE)
    assert turn(1530) == turn(1555) == (100, sonar.BY_PAGE)
    assert turn(1700, 4) == (300, sonar.BY_DIAL) and dial.r.said("how close: 30 cm, set by the dial")


def test_a_radio_that_comes_back_with_the_dial_elsewhere_sets_nothing(dial):
    dial.r.tx(on=False)
    dial.turn(1900, 6)
    dial.r.tx(on=True)
    dial.run(4)
    assert (dial.guard.near_mm, dial.guard.who) == (300, "")
    assert dial.turn(1500) == (220, sonar.BY_DIAL)


def test_the_other_dial_stays_free(dial):
    for s in dial.r.sds.values():
        s.tx_dials = (1311, 1900)
    dial.run(2)
    assert dial.guard.who == ""


# ============================================================================================================= slowing down
@pytest.mark.parametrize("near", [50, 150, 300, 400])
@pytest.mark.parametrize("speed", [0.2, 0.3, 0.5])
def test_it_creeps_up_and_never_comes_nearer_than_set(boxed, speed, near):  # noqa: F811
    r = boxed
    r.guard.least_mm = 50
    r.guard.set_near(near, sonar.BY_PAGE)
    r.moves.start("straight", 2.0, speed, "chat", "chat")
    told, going = [], []
    while r.moves.running:
        r.run(0.1)
        mv = r.moves.running.get("skid4")
        if mv is not None and mv.why is None:
            told.append(mv.cap)
            going.append(sum(w.going for w in mv.wheels.values()) / 4)
    d = r.moves.history["skid4"][-1]
    left = 1500 - d["mean_m"] * 1000
    assert d["why"].startswith("OBSTACLE STOP") and near < left < near + 85, left
    assert max(going) > min(speed, 0.45) * 0.9 and going[-1] < 0.3           # full speed in the open, slow at the end
    assert all(c == math.inf or 0.2 <= c < speed for c in told) and (speed == 0.2) == (set(told) == {math.inf})
    assert d["spread_m"] < 0.04


@pytest.mark.parametrize("comes_at", [420, 250, 230])
def test_something_that_is_there_all_at_once_stops_it_hard_or_slows_it(boxed, comes_at):  # noqa: F811
    r = boxed
    r.guard.least_mm = 50
    r.guard.set_near(50, sonar.BY_PAGE)
    r.box = None
    r.moves.start("straight", 2.0, 0.5, "chat", "chat")
    r.run(3)
    size = r.guard._size()
    at = sum(w[0] * st.machine_factor() / st.cpr * size for st in r.fleet.nodes.values() for w in [r.fleet.wheel_now[st.chip]]) / 4
    r.box = comes_at + (at - r.zero) * 1000
    t0 = r.clk.t
    while r.moves.running and r.clk.t < t0 + 15:
        r.run(0.1)
    d = r.moves.history["skid4"][-1]
    left = r.box - d["mean_m"] * 1000
    assert d["why"].startswith("OBSTACLE STOP") and left > min(50, comes_at - 208), left


def test_a_box_taken_away_lets_it_go_on_gently(boxed):  # noqa: F811
    r = boxed
    r.moves.start("straight", 2.0, 0.5, "chat", "chat")
    caps = []
    while r.moves.running:
        r.run(0.1)
        mv = r.moves.running.get("skid4")
        if mv is None or mv.why is not None:
            continue
        caps.append(mv.cap)
        if mv.cap < 0.35:
            r.box = None
    assert r.moves.history["skid4"][-1]["why"] == "done"
    after = caps[caps.index(min(caps)):]
    steps = [b - a for a, b in zip(after, after[1:]) if b < math.inf]
    assert steps and max(steps) < 0.06 and after[-1] == math.inf
    assert r.moves.history["skid4"][-1]["mean_m"] == pytest.approx(2.0, abs=0.03)


def test_with_the_rule_off_it_is_not_slowed(boxed):  # noqa: F811
    boxed.guard.on = False
    boxed.moves.start("straight", 1.0, 0.5, "chat", "chat")
    while boxed.moves.running:
        boxed.run(0.1)
        mv = boxed.moves.running.get("skid4")
        assert mv is None or mv.cap == math.inf
    assert boxed.moves.history["skid4"][-1]["why"] == "done"


def test_backwards_with_a_sensor_there_too(monkeypatch, tmp_path):
    s = Seen(monkeypatch, tmp_path)
    s.r.go("straight", -1.0, 0.5)
    s.run(2)
    s.board.mm[4] = 540
    s.run(1)
    assert s.r.moves.running["skid4"].cap < 0.5
    s.board.mm[4] = 300
    assert "rear" in s.ended()["why"]
    with pytest.raises(Exception, match="the way backwards is closed: .*20 cm forward"):
        s.r.go("straight", -0.1, 0.2)


# ================================================================================================ the settings and the recording
def test_where_the_sensors_sit_is_said_and_kept(monkeypatch, tmp_path):
    places = {"front left": AT | {"side_cm": -17, "angle_deg": 5}, "front centre": AT | {"side_cm": 2}}
    (tmp_path / "s.json").write_text(json.dumps(NO | {"sensors": places}))
    c = sonar.load_config(tmp_path / "s.json")
    assert c.fitted == (0, 1) and sonar.where_words(c.places) == ("front left: 17 cm left of the centre line, turned 5° out, 22 cm up; "
                                                                  "front centre: 2 cm right of the centre line, straight, 22 cm up")

    def with_guard(r):
        r.fleet.sonar = sonar.Sonar(clock=lambda: r.clk.t, fitted=(0, 1))
        r.fleet.guard = sonar.Guard(r.fleet.sonar, r.moves, "skid4", True, c.places)
        r.fleet.guard.set_near(250, sonar.BY_PAGE)
        r.fleet.sonar.line(sonar.make_line(5, (900, 800, 0, 0, 0, 0)))
    r, _, rows = recorded(monkeypatch, tmp_path, 10, 1, then=with_guard)
    assert all(d["h"] == [250, "on the page", None] and d["c"][8:] == [1311, 1133] for d in rows)
    new = [d for d in rows if d["sn"] is not None]                       # one line of the board, true for half a second: with its number, then neither
    assert new and all((d["sn"], d["s"][0]) == (5, 900) for d in new) and rows[-1]["sn"] is None and rows[-1]["s"] is None


def test_a_loose_sensor_is_shown_and_holds_nothing_back(monkeypatch, tmp_path):
    """Task 20, Addition 2: wired, not on its mount yet. It neither stops a move back nor, silent, refuses one; the page says so."""
    loose = {n: AT | {"guards": n.startswith("front")} for n in sonar.NAMES}
    (tmp_path / "s.json").write_text(json.dumps(NO | {"sensors": loose}))
    c = sonar.load_config(tmp_path / "s.json")
    assert (c.fitted, c.guards) == ((0, 1, 2, 3, 4, 5), (0, 1, 2)) and sonar.where_words(c.places).count("only shown") == 3
    s = Seen(monkeypatch, tmp_path, rule=True)
    s.sonar.guards = c.guards
    for mm in ([0, 0, 0, 100, 100, 100], [0, 0, 0, -1, -1, -1], [0, 0, 0, 0, 0, 0]):
        s.board.mm = mm
        s.run(1)
        s.r.go("straight", -0.3, 0.3)
        s.run(6)
        assert s.ended()["why"] == "done" and not s.r.moves.obstacles["skid4"]
        s.r.go("straight", 0.3, 0.3)
        s.run(6)
        assert s.ended()["why"] == "done"
    s.board.mm = [0, 0, 300, 100, 0, -1]
    s.run(1)
    assert set(s.r.moves.obstacles["skid4"]) == {"front"}                                # front right guards like the others
    s.r.fleet.sonar, s.r.fleet.guard = s.sonar, s.guard
    d = api.distances(s.r.fleet)
    assert "rear left 10 cm" in d["text"] and "The rear sensors are only shown: straight moves backwards are NOT guarded" in d["text"]
    s.sonar.guards = (0, 1, 2, 3)
    assert "Only shown, does not guard: rear centre. Only shown, does not guard: rear right." in sonar.rule_words(s.guard)


def test_rear_left_on_the_rear_centre_wire(tmp_path):
    """The board's rear left wire is dead: the sensor at the left rear corner hangs on the rear centre one."""
    five = {n: AT for n in sonar.NAMES if n != "rear centre"} | {"rear left": AT | {"wire": "rear centre"}}
    (tmp_path / "s.json").write_text(json.dumps(NO | {"sensors": five}))
    c = sonar.load_config(tmp_path / "s.json")
    assert (c.fitted, c.wires) == ((0, 1, 2, 3, 5), (0, 1, 2, 4, None, 5)) and "rear left: sideways not measured, straight, 22 cm up, on the board's rear centre wire" in sonar.where_words(c.places)
    s = sonar.Sonar(clock=lambda: 0, fitted=c.fitted, guards=c.guards, wires=c.wires)
    for n in range(3):
        s.line(sonar.make_line(n, (900, 880, 860, -1, 310, 700)), 0)
    assert s.mm == (900, 880, 860, 310, -1, 700) and s.nearest("rear", 0) == (True, 310)
    assert [sonar.place_words(i, s.view(0)) for i in (3, 4, 5)] == ["31 cm", "not fitted", "70 cm"]


def test_the_repo_s_settings():
    c = sonar.load_config(ROOT / "config" / "sonar.json")
    assert (c.on, c.dial, c.source) == (True, 9, "/dev/serial0")
    chat = json.loads((ROOT / "chassis" / "chassis-01-skid4-crate" / "positions.json").read_text(encoding="utf-8"))      # Task 20, Additions 4 and 5
    assert {sonar.NAMES[i]: {k: p[k] for k in sonar.PLACE} for i, p in c.places} == {n: {k: p[k] for k in sonar.PLACE} for n, p in chat["sensors"].items()}
    assert c.overhang == (chat["overhang_cm"]["front"], chat["overhang_cm"]["rear"]) == (2, 2)
    s = sonar.Sonar(fitted=c.fitted, guards=c.guards, wires=c.wires)
    g = sonar.Guard(s, None, "skid4", c.on, c.places, c.overhang, c.dial)
    assert (g.least_mm, g.near_mm) == (70, 300)
    assert c.guards == (0, 1, 2, 3, 5) and "The middle behind the robot is NOT covered" in sonar.rule_words(g)      # all on their mounts (Scott, 30 Dec)


def test_the_page_says_that_the_middle_behind_is_not_covered():
    """Task 20, Addition 3: two rear corners guard, and nothing looks straight back between them."""
    words = lambda guards: sonar.rule_words(sonar.Guard(sonar.Sonar(fitted=(0, 1, 2, 3, 5), guards=guards), None, "skid4", True))
    said = "The middle behind the robot is NOT covered"
    assert said in words((0, 1, 2, 3, 5)) and "backwards" not in words((0, 1, 2, 3, 5)) and "in front of" not in words((0, 1, 2, 3, 5))
    assert said not in words((0, 1, 2)) and "straight moves backwards are NOT guarded" in words((0, 1, 2))
    assert "The middle in front of the robot is NOT covered" in words((0, 2))


# ============================================================================================================== the floor program
def test_the_close_run(boxed):  # noqa: F811
    r = boxed
    r.guard.least_mm = 50
    assert fm.go(r.bench, "close") == 1 and "its lowest is 5" in r.bench.end and not r.moves.history["skid4"]
    r.guard.set_near(50, sonar.BY_PAGE)
    r.run(3)
    assert fm.go(r.bench, "close") == 0, r.bench.end
    assert 1500 - r.moves.history["skid4"][-1]["mean_m"] * 1000 > 50
    pace = fm.pace({"moves": r.moves.traces}, r.guard._size())
    assert [a for a, _ in pace] == [50, 40, 30, 20, 10] and pace[0][1] > 0.4 and pace[-1][1] < 0.3
    r.run(3)
    assert fm.go(r.bench, "home") == 0 and not shut(r)


def test_the_close_run_stops_itself_when_the_rule_fails(boxed):  # noqa: F811
    boxed.guard.least_mm = 50
    boxed.guard.set_near(50, sonar.BY_PAGE)
    boxed.guard.on = False
    assert fm.go(boxed.bench, "close") == 1 and "DID NOT END IT" in boxed.bench.end and len(POS) == 4
