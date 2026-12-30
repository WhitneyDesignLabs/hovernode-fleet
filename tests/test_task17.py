"""Task 17: three seconds for a wheel that stands in a pivot; how a straight move stops, measured from the recording; the obstacle stop, against a
stand-in sensor board; the board's line. Stand-ins only; no real node and no real sensor is in these tests."""
import importlib.util
import json
import re
import shutil
import subprocess

import pytest

from hovernode_fleet import api, sonar
from hovernode_fleet.__main__ import attach_sonar
from hovernode_fleet.moves import MoveConfigError, load_limits
from hovernode_fleet.recorder import Recorder
from hovernode_fleet.standin.floor import Floor

from test_task12 import GEO, LIM, POS, ROOT, Robot
from test_task14_bench import bench, fm  # noqa: F401  (bench is a fixture)
from test_task15 import closed, on_the_floor

spec = importlib.util.spec_from_file_location("braking", ROOT / "bench" / "braking.py")
braking = importlib.util.module_from_spec(spec)
spec.loader.exec_module(braking)

AT = {"side_cm": None, "angle_deg": 0, "height_cm": 22, "guards": True}
NO = {"source": None, "stop_rule_on": False, "sensors": {"front left": AT}, "overhang_cm": {"front": None, "rear": None}, "dial_channel": None}


# ============================================================================================================ three seconds
@pytest.mark.parametrize("p", POS)
@pytest.mark.parametrize("kind,amount,least,most", [("pivot", 180, 3.0, 4.2), ("straight", 1.0, 0.5, 3.2)])
def test_a_wheel_that_stands_ends_a_pivot_after_three_seconds_and_a_straight_as_before(monkeypatch, tmp_path, p, kind, amount, least, most):
    r, floor = on_the_floor(monkeypatch, tmp_path)
    floor.stuck = {p}
    floor.wheels[p] = (floor.wheels[p][0], 3.0, *floor.wheels[p][2:])        # its push builds up slowly: only the time can end it
    r.go(kind, amount, 0.5 if kind == "pivot" else 0.2)
    d = r.ended()
    assert d["why"].startswith(f"{p} ") and ("no way" in d["why"] or "behind" in d["why"]) and least <= d["seconds"] < most
    if kind == "pivot":
        assert "made no way for 3 s" in d["why"]


def test_lf_that_breaks_loose_after_two_and_a_half_seconds_no_longer_ends_the_turn(monkeypatch, tmp_path):
    r, floor = on_the_floor(monkeypatch, tmp_path)
    floor.stuck, slow = {"LF"}, floor.wheels["LF"]
    floor.wheels["LF"] = (slow[0], 5.0, *slow[2:])
    r.go("pivot", 90, 0.5)
    r.run(2.6)
    assert r.moves.running, r.moves.history["skid4"][-1]["why"]
    floor.stuck, floor.wheels["LF"] = set(), slow
    r.run(1.0)
    d = r.ended() if r.moves.running else r.moves.history["skid4"][-1]
    assert abs(d["wheels"]["LF"]["did_m"]) > 0.02, d["why"]


def test_the_new_number_has_bounds(tmp_path):
    d = json.loads((ROOT / "config" / "moves.json").read_text(encoding="utf-8"))
    (tmp_path / "m.json").write_text(json.dumps({**d, "pivot_stall_s": 3.5}))
    with pytest.raises(MoveConfigError, match="pivot_stall_s"):
        load_limits(tmp_path / "m.json")
    assert (LIM.stall_s, LIM.pivot_stall_s, LIM.stall_push_pct, LIM.pivot_stall_push_pct) == (2.0, 3.0, 13.0, 20.0)


# ============================================================================================================= the board's line
def test_the_line():
    line = sonar.make_line(12, (1840, 0, -1, 25, 3000, 1))
    assert re.fullmatch(r"S,12,1840,0,-1,25,3000,1\*[0-9A-F]{2}", line)
    assert sonar.parse_line(line + "\r\n") == (12, (1840, 0, -1, 25, 3000, 1))
    later = "S,12,1840,0,-1,25,3000,1,-37"                                  # room for a turn rate
    assert sonar.parse_line(f"{later}*{sonar.checksum(later)}") == (12, (1840, 0, -1, 25, 3000, 1))


def test_no_single_wrong_character_gets_through():
    line = sonar.make_line(12, (840, 0, -1, 25, 3000, 1))
    for i in range(len(line)):
        for c in "0189,-*S":
            if line[i] != c:
                assert sonar.parse_line(line[:i] + c + line[i + 1:]) is None, (i, c)
        assert sonar.parse_line(line[:i] + line[i + 1:]) is None and sonar.parse_line(line[:i]) is None


@pytest.mark.parametrize("text", ["", "S", "*", "S,1,2*00", "ESP-ROM:esp32s3-20210327", "S,1,2,3,4,5,6,x*00", "S,1,9999,0,0,0,0,0*"])
def test_other_text_is_not_a_reading(text):
    if text.startswith("S,1,9999"):
        text = text[:-1] + "*" + sonar.checksum(text[:-1])
    assert sonar.parse_line(text) is None


def test_readings_grow_old_and_a_silent_sensor_is_not_a_clear_way():
    s = sonar.Sonar(clock=lambda: 0)
    assert s.nearest("front", 0) == (False, None)
    s.line(sonar.make_line(4, (900, 0, 700, 0, 0, 0)), 9.9)
    s.line(sonar.make_line(5, (900, 0, 700, 0, 0, 0)), 10.0)
    assert s.nearest("front", 10.4) == (True, 700) and s.nearest("rear", 10.4) == (True, None)
    assert s.nearest("front", 10.6) == (False, None) and s.view(10.6)["mm"] is None
    s.line(sonar.make_line(8, (900, -1, 700, 0, 0, 0)), 11.0)
    assert s.nearest("front", 11.0) == (False, None) and s.missed == 2
    s.line(sonar.make_line(0, (900, 0, 0, 0, 0, 0)), 12.0)
    s.line("S,1,garbage", 12.0)
    s.line("# sonar6 v1, up 10 s", 12.0)
    assert (s.starts, s.bad, s.missed, s.lines) == (1, 1, 2, 4)


# ================================================================================================================ its settings
@pytest.mark.parametrize("d", [{"source": "stand-in"}, NO | {"source": "/dev/ttyACM0"}, NO | {"source": "COM11"}, NO | {"source": 1},
                               NO | {"stop_mm": {"0.3": 300}}, NO | {"x": 1}, NO | {"stop_rule_on": 1}, NO | {"sensors": {}}, NO | {"sensors": {"left": AT}},
                               NO | {"sensors": ["front left"]}, NO | {"sensors": {"front left": {"side_cm": 3}}}, NO | {"sensors": {"front left": AT | {"side_cm": "3"}}},
                               NO | {"sensors": {"front left": AT | {"angle_deg": 120}}}, NO | {"sensors": {"front left": AT | {"guards": None}}}, NO | {"sensors": {"rear left": AT | {"wire": "left"}}},
                               NO | {"sensors": {"rear left": AT | {"wire": "rear centre"}, "rear centre": AT}}, NO | {"overhang_cm": 3}, NO | {"overhang_cm": {"front": -1, "rear": None}},
                               NO | {"dial_channel": 15}, NO | {"dial_channel": True}, []])
def test_a_wrong_file_means_no_sensors(tmp_path, d):
    (tmp_path / "s.json").write_text(json.dumps(d))
    with pytest.raises(sonar.SonarConfigError):
        sonar.load_config(tmp_path / "s.json")


def test_the_repo_s_rule_and_never_on_with_stand_in_values_and_real_wheels(monkeypatch, tmp_path):
    assert sonar.load_config(ROOT / "config" / "sonar.json") .on and sonar.load_config(ROOT / "config" / "sonar.json").source == "/dev/serial0"       # on since Task 19 Part C
    r = Robot(monkeypatch, tmp_path, iface=10)
    (tmp_path / "s.json").write_text(json.dumps(NO | {"source": "stand-in", "sensors": {n: AT for n in sonar.NAMES}, "stop_rule_on": True}))
    monkeypatch.setattr(sonar.Reader, "start", lambda self: None)
    for real, rule in ((True, False), (False, True)):
        assert attach_sonar(r.fleet, tmp_path / "s.json", real) is not None and r.fleet.guard.on is rule
    (tmp_path / "s.json").write_text("{")
    r.fleet.sonar = None
    assert attach_sonar(r.fleet, tmp_path / "s.json", True) is None and r.fleet.sonar is None


# =========================================================================================================== the obstacle stop
class Seen:
    """The robot with a stand-in sensor board, looked at as the program does: with every line and ten times a second."""

    def __init__(self, monkeypatch, tmp_path, rule=True, **kw):
        self.r = r = Robot(monkeypatch, tmp_path, iface=10, **kw)
        r.tx(range_us=1500)
        self.board, self.sonar = sonar.StandInBoard(), sonar.Sonar(standin=True, clock=lambda: r.clk.t)
        self.guard = sonar.Guard(self.sonar, r.moves, "skid4", rule)
        self.closing = None                  # sensor whose wall comes nearer as the robot goes
        self.run(3)

    def run(self, seconds, until=None):
        for _ in range(int(round(seconds * 50))):
            self.r.run(0.02)
            for text in self.board.poll(self.r.clk.t):
                self.sonar.line(text, self.r.clk.t)
            self.guard.look(self.r.clk.t)
            if until and until():
                return True
        return False

    def ended(self):
        assert self.run(30, until=lambda: not self.r.moves.running), "the move did not end"
        return self.r.moves.history["skid4"][-1]


@pytest.fixture
def seen(monkeypatch, tmp_path):
    return Seen(monkeypatch, tmp_path)


def xs(r, since):
    return {p: [t for t, c in r.link(p).sent if t >= since and c == "x"] for p in POS}


@pytest.mark.parametrize("amount,sensor,speed,near", [(1.0, 0, 0.3, 250), (1.0, 2, 0.5, 450), (-1.0, 4, 0.2, 250), (1.0, 1, 0.3, -1), (1.0, None, 0.3, None)])
def test_something_near_ends_the_move_that_goes_there(seen, amount, sensor, speed, near):
    r = seen.r
    r.go("straight", amount, speed)
    seen.run(1.5)
    t0 = r.clk.t
    if sensor is None:
        seen.board.dead = True                                   # the wire to the board falls off
    else:
        seen.board.mm[sensor] = near
    d = seen.ended()
    side = "front" if amount > 0 else "rear"
    assert d["why"].startswith("OBSTACLE STOP: ") and side in d["why"] and "distance sensors" in d["why"]
    sent = xs(r, t0)
    assert all(len(v) >= 1 for v in sent.values()) and max(v[0] for v in sent.values()) - min(v[0] for v in sent.values()) <= 0.021      # all four at once
    assert min(v[0] for v in sent.values()) - t0 < (0.8 if sensor is None else 0.32 if speed <= 0.3 else 0.53)       # two lines (above 0.3 four), then the wheel's next turn
    last = r.moves.last_obstacle["skid4"]
    assert last["side"] == side and last["who"] == sonar.WHO and last["ran_mm"] < 60 and str(d["number"]) in last["ended"]
    assert last["mm"] is None if near in (-1, None) else abs(last["mm"] - near) < 20
    assert r.said("OBSTACLE STOP: ")


def test_while_it_is_reported_the_way_there_is_closed_and_the_others_are_open(seen):
    r = seen.r
    r.go("straight", 1.0, 0.3)
    seen.run(1.5)
    seen.board.mm[1] = 250
    assert "OBSTACLE" in seen.ended()["why"]
    seen.run(6)
    r_refused = pytest.raises(Exception, match="the way forwards is closed: .*2.. mm at the front .*20 cm back, or with the button")
    with r_refused:
        r.go("straight", 0.1, 0.2)
    assert not r.moves.running
    r.go("pivot", 20, 0.5)
    assert seen.ended()["why"] == "done"
    seen.run(6)
    r.go("straight", -0.25, 0.2)
    assert seen.ended()["why"] == "done"
    seen.run(6)
    assert r.said("the way forwards is open again: the robot has gone 20 cm the other way")
    seen.board.mm[1] = 380                                       # nearer than what it needs, 366, and 50: still reported
    seen.run(1)
    with pytest.raises(Exception, match="something is in the way: .*other way or a turn is taken"):
        r.go("straight", 0.1, 0.2)
    seen.board.mm[1] = 900
    seen.run(1)
    assert r.said("obstacle no longer reported, front") and not r.moves.obstacles["skid4"]
    r.go("straight", 0.1, 0.2)
    assert seen.ended()["why"] == "done"


@pytest.mark.parametrize("kind,amount,sensor", [("straight", 1.0, 4), ("straight", -1.0, 1), ("pivot", 90, 1)])
def test_a_move_away_from_it_and_a_turn_go_on(seen, kind, amount, sensor):
    seen.r.go(kind, amount, 0.5)
    seen.run(0.8)
    seen.board.mm[sensor] = 200
    assert seen.ended()["why"] == "done"


def test_a_route_ends_with_it_and_does_not_go_on(seen):
    r = seen.r
    r.moves.start_route([("straight", 0.5, 0.3), ("pivot", 20, 0.5), ("straight", 0.5, 0.3)], "the page", "page")
    seen.run(1.2)
    seen.board.mm[0] = 250
    assert seen.run(20, until=lambda: not r.moves.routes)
    rt = r.moves.route_history["skid4"][-1]
    assert rt["why"].startswith("OBSTACLE STOP") and rt["done"] == 0
    seen.run(10)
    assert len(r.moves.history["skid4"]) == 1


def test_a_route_whose_next_move_goes_there_ends_before_it(seen):
    r = seen.r
    r.moves.start_route([("straight", -0.1, 0.2), ("straight", 0.5, 0.3)], "the page", "page")
    seen.board.mm[0] = 250
    assert seen.run(30, until=lambda: not r.moves.routes)
    rt = r.moves.route_history["skid4"][-1]
    assert rt["done"] == 1 and "in the way" in rt["why"]


def test_the_call_ends_any_move_and_sends_nothing_when_the_radio_drives(seen):
    r = seen.r
    seen.guard.on = False
    r.go("pivot", 90, 0.5)
    seen.run(1)
    assert "pivot" in r.moves.obstacle_stop("front", 120, "a test")
    assert seen.ended()["why"] == "OBSTACLE STOP: 120 mm at the front (by a test)"
    seen.run(3)
    t0 = r.clk.t
    assert r.moves.obstacle_stop("rear", 90, "a test") is None
    seen.run(1)
    assert not any(xs(r, t0).values()) and set(r.moves.obstacles["skid4"]) == {"front", "rear"}
    with pytest.raises(ValueError):
        r.moves.obstacle_stop("left", 90, "a test")


def test_with_the_rule_off_nothing_ends_a_move(monkeypatch, tmp_path):
    s = Seen(monkeypatch, tmp_path, rule=False)
    s.board.mm = [100] * 6
    s.r.go("straight", 0.5, 0.3)
    assert s.ended()["why"] == "done" and not s.r.moves.obstacles["skid4"]


def test_the_three_ways_to_ask_a_stop_stop_alike(monkeypatch, tmp_path):
    ran = {}
    for name in ("page", "chat", "obstacle"):
        r, _ = on_the_floor(monkeypatch, tmp_path / name if (tmp_path / name).mkdir() is None else tmp_path)
        r.go("straight", 1.0, 0.3)
        r.run(2.5)
        r.moves.obstacle_stop("front", 200, "a test") if name == "obstacle" else r.moves.stop(name)
        ran[name] = [round(w["after_m"], 4) for w in r.ended()["wheels"].values()]
    assert ran["page"] == ran["chat"] == ran["obstacle"] and max(ran["page"]) > 0.005


def test_what_the_web_says(seen):
    r = seen.r
    r.fleet.sonar, r.fleet.guard = seen.sonar, seen.guard
    text = api.distances(r.fleet)["text"]
    assert text.startswith("STAND-IN VALUES") and "rear centre nothing" in text and "has not ended a move" in text and "is ON" in text
    r.go("straight", 1.0, 0.3)
    seen.run(1.5)
    seen.board.mm[1] = 250
    seen.ended()
    text = api.distances(r.fleet)["text"]
    assert "Last obstacle stop" in text and "mm on after it" in text
    assert "IN THE WAY: " in api.move_status(r.fleet)["text"]
    seen.guard.on = False
    assert "OFF" in api.distances(r.fleet)["text"]


# ==================================================================================================== braking, from the recording
@pytest.mark.parametrize("speed", [0.2, 0.3, 0.5])
def test_the_recording_says_how_far_it_ran_on(monkeypatch, tmp_path, speed):
    rec = Recorder(tmp_path / "rec", "test", free=lambda: 10**12)
    r = Robot(monkeypatch, tmp_path, iface=10, record=rec, ready=False)
    rec.clock = lambda: r.clk.t
    r.run(11)
    r.tx(auto=True, range_us=1500)
    r.run(3)
    Floor(r.sds, lf_deg=100)
    r.fleet.auto_record(r.clk.t)
    r.go("straight", 1.0, speed)
    r.run(3.0)
    size = GEO.circumference_m
    was = {p: s.pos for p, s in r.sds.items()}
    r.moves.stop("chat")
    r.ended()
    r.run(2)
    true = {p: (s.pos - was[p]) * s.factor() / s.cpr * size for p, s in r.sds.items()}
    r.tx(enable=False)
    for _ in range(80):
        r.run(0.1)
        r.fleet.auto_record(r.clk.t)
    closed(rec)
    path = next((tmp_path / "rec").glob("*.jsonl"))
    (s,) = braking.read(path, size)
    assert s["kind"] == "straight" and s["speed"] == speed and s["why"] == "STOP from chat"
    for p, w in s["wheels"].items():
        assert w["after_m"] == pytest.approx(true[p], abs=0.006) and 0 < w["after_s"] < 1.0, p
        assert w["speed_m_s"] == pytest.approx(min(speed, 0.45) * size, rel=0.25)
    assert "ran on" in braking.table([s])
    assert sum(1 for ln in open(path, encoding="utf-8") if '"l":"L ' in ln) > 400


def test_a_drive_by_radio_keeps_no_count_lines(monkeypatch, tmp_path):
    rec = Recorder(tmp_path / "rec", "test", free=lambda: 10**12)
    r = Robot(monkeypatch, tmp_path, iface=10, record=rec)
    r.fleet.auto_record(r.clk.t)
    r.run(3)
    rec.close()
    assert '"l":"L ' not in next((tmp_path / "rec").glob("*.jsonl")).read_text(encoding="utf-8")


# ======================================================================================================= the floor program
@pytest.mark.parametrize("name", list(fm.STOPS))
def test_stopped_in_the_middle_and_home_again(bench, name):  # noqa: F811
    assert fm.go(bench.bench, name) == 0, bench.bench.end
    d = bench.moves.history["skid4"][-1]
    assert d["why"].startswith("STOP from") and 0.48 < d["mean_m"] < 0.7
    bench.run(3)
    assert fm.go(bench.bench, "home") == 0, bench.bench.end
    back = bench.moves.history["skid4"][-1]
    assert back["mean_m"] == pytest.approx(-d["mean_m"], abs=0.02) and len(bench.door.asked) == 2


def test_no_way_home_without_a_way_out(bench):  # noqa: F811
    assert fm.go(bench.bench, "home") == 1 and bench.door.asked == []
    bench.run(3)
    bench.go("straight", -0.1, 0.2)
    bench.ended()
    bench.run(3)
    assert fm.go(bench.bench, "home") == 1 and bench.door.asked == []


# ============================================================================================== the board's program, off the board
@pytest.mark.skipif(not shutil.which("g++"), reason="no C++ compiler here")
def test_the_boards_own_program_against_simulated_sensors(tmp_path):
    exe = tmp_path / "sonar6"
    subprocess.run(["g++", "-std=c++17", "-Wall", "-I", str(ROOT / "sensors" / "sonar6" / "test"), "-o", str(exe),
                    str(ROOT / "sensors" / "sonar6" / "test" / "run.cpp")], check=True, timeout=120)
    calm(subprocess.run([str(exe)], capture_output=True, text=True, check=True, timeout=60).stdout.splitlines())
    out = subprocess.run([str(exe), "disturbed"], capture_output=True, text=True, check=True, timeout=60).stdout.splitlines()
    calm(out)                            # Task 20: dips in the echo lines, as the Pi's Wi-Fi makes them, change no distance
    first, *_, last = [int(ln.rsplit(" ", 1)[1]) for ln in out if ln.startswith("# sonar6")]
    assert first == 0 and last > 100     # it counts what it put right


def calm(out):
    assert out[0].startswith("# sonar6 v2")
    lines = [ln for ln in out if ln.startswith("S,")]
    got = [sonar.parse_line(ln) for ln in lines]
    assert None not in got and [n for n, _ in got] == list(range(len(got))) and len(got) > 90       # 10 s
    # front left 250 mm, front centre nothing in range (short wait), front right not plugged in, rear left 40 mm, rear centre nothing (a wait
    # of 200 ms), rear right a broken wire that stays high
    for n, mm in got[1:]:
        assert abs(mm[0] - 250) <= 2 and mm[1] == 0 and mm[2] == -1 and abs(mm[3] - 40) <= 2 and mm[4] == 0, (n, mm)
    assert got[1][1][5] == 0 and all(mm[5] == -1 for _, mm in got[6:])


# =================================================================================================== the tool for the sensor board
class Usb:
    def __init__(self, serial_number, vid=0x303A):
        self.serial_number, self.vid, self.device = serial_number, vid, "COM99"


def test_the_flash_tool_never_touches_a_wheels_chip():
    spec = importlib.util.spec_from_file_location("sonar_bench", ROOT / "sensors" / "sonar6" / "bench.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    spare, wheel = Usb("AA:BB:CC:00:11:22"), Usb(json.loads((ROOT / "config" / "drive.json").read_text(encoding="utf-8"))["chips"][0].lower())
    assert tool.the_chip([spare, Usb("x", vid=0x10C4)]) is spare
    for ports, why in (([], "0 ESP32"), ([spare, spare], "2 ESP32"), ([wheel], "WHEEL")):
        with pytest.raises(SystemExit, match=why):
            tool.the_chip(ports)
