"""Task 14: bench/floor_moves.py against stand-ins on the stand-in floor. No real node, no real time."""
import importlib.util
import json
from urllib.parse import parse_qs, urlsplit

import pytest

from hovernode_fleet import api
from hovernode_fleet.standin.floor import Floor

from test_task12 import POS, ROOT, Robot

spec = importlib.util.spec_from_file_location("floor_moves", ROOT / "bench" / "floor_moves.py")
fm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fm)


class Door:
    """The program's web door, on the stand-ins' clock."""

    def __init__(self, r):
        self.r, self.asked = r, []

    def call(self, method, path, body=None, timeout=3.0):
        u = urlsplit(path)
        q = {k: float(v[0]) for k, v in parse_qs(u.query).items()}
        if body is not None:
            return api.move_route(self.r.fleet, body["moves"])
        if method == "POST":
            self.asked.append((u.path.rsplit("/", 1)[1], *q.values()))
            return api.move(self.r.fleet, *self.asked[-1])
        if u.path.endswith("/sonar"):
            return api.distances(self.r.fleet)
        return {"ok": True, "moves": self.r.moves.traces}

    def facts(self):
        return json.loads(json.dumps(api.facts(self.r.fleet)))

    def stop(self):
        return api.move_stop(self.r.fleet)


@pytest.fixture
def bench(monkeypatch, tmp_path):
    r = Robot(monkeypatch, tmp_path, iface=10)
    r.tx(range_us=1500)
    r.run(3)
    r.floor = Floor(r.sds, lf_deg=100)
    r.moves.chat_may["skid4"] = True
    r.at = {}

    def sleep(s):
        r.run(s)
        for t in [t for t in r.at if r.clk.t >= t]:
            r.at.pop(t)()

    for m in (fm.time, fm.wur.time):
        monkeypatch.setattr(m, "sleep", sleep)
        monkeypatch.setattr(m, "monotonic", lambda: r.clk.t)
    r.door = Door(r)
    r.bench = fm.wur.Run(r.door, tmp_path / "out", None)
    monkeypatch.setattr(r.bench, "throttled", lambda: None)
    return r


def test_all_five(bench):
    assert fm.go(bench.bench) == 0
    assert bench.door.asked == [tuple(m) for m in fm.MOVES]
    assert [m["why"] for m in bench.bench.moves] == ["done"] * 5
    assert len(json.loads((bench.bench.out / "traces.json").read_text())["moves"]["skid4"]) == 5


@pytest.mark.parametrize("switch", ["auto", "enable"])
@pytest.mark.parametrize("off,on", [(6.5, 99), (6.5, 7.5), (2.6, 99), (2.6, 3.6)])        # in the first pivot; in the pause before it; and on again
def test_a_switch_turned_off_ends_it_all(bench, switch, off, on):
    t0 = bench.clk.t
    bench.at = {t0 + off: lambda: bench.tx(**{switch: False}), t0 + on: lambda: bench.tx(**{switch: True})}
    assert fm.go(bench.bench) == 1
    n = len(bench.door.asked)
    assert n < 5 and bench.bench.end.startswith("ENDED EARLY") and not bench.moves.running
    t = bench.clk.t
    bench.run(10)
    assert len(bench.door.asked) == n and not [c for p in POS for c in bench.sent(p, t) if c[0] == "v"]


def test_a_stuck_wheel_ends_it_all(bench):
    bench.floor.stuck = {"LF"}
    assert fm.go(bench.bench) == 1 and len(bench.door.asked) == 1 and "LF" in bench.bench.end


def test_with_a_switch_off_nothing_is_asked(bench):
    bench.moves.chat_may["skid4"] = False
    assert fm.go(bench.bench) == 1 and bench.door.asked == [] and "chat may ask" in bench.bench.end


@pytest.mark.parametrize("name", ["left", "right"])
def test_a_set_of_turns_is_one_route_and_comes_round(bench, name):            # Task 15
    assert fm.go(bench.bench, name) == 0, bench.bench.end
    ms = bench.bench.route["moves"]
    assert len(ms) == len(fm.ROUTES[name]) and sum(m["angle_deg"] for m in ms) == pytest.approx(-360 if name == "right" else 360, abs=8)


def test_the_metre_out_and_back(bench):
    assert fm.go(bench.bench, "metre") == 0
    assert bench.door.asked == [("straight", 1.0, 0.3), ("straight", -1.0, 0.3)]
    assert abs(sum(m["mean_m"] for m in bench.bench.moves)) < 0.02


def test_a_switch_off_in_a_route_of_turns_ends_it(bench):
    bench.at = {bench.clk.t + 6: lambda: bench.tx(auto=False)}
    assert fm.go(bench.bench, "left") == 1 and "ENDED EARLY" in bench.bench.end and len(bench.moves.history["skid4"]) < 4
