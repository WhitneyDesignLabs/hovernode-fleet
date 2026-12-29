"""Task 14, Addition 3: moves on the floor. The seven moves Scott made from the page on 29 Dec 2026, 07:16 to 07:25, on a stand-in floor
that is fitted to them (hovernode_fleet/standin/floor.py), and worse floors than that one. Since Task 15 that floor sticks at a crawl as the
real one does, and pivots go as Scott's do (tests/test_task15.py), so the pivots here run at 0.5. No real node is in these tests."""
import json

import pytest

from hovernode_fleet import api
from hovernode_fleet.moves import MoveConfigError, load_limits
from hovernode_fleet.standin.floor import WHEELS, Floor

from test_task12 import LIM, POS, ROOT, Robot

# number: (kind, amount, speed, where LF stood in its turn; how it ended then, and mm by LF LR RF RR)
FLOOR = {1: ("straight", 0.1, 0.2, 0), 2: ("pivot", 90, 0.5, 72), 3: ("straight", 0.1, 0.2, 44), 4: ("pivot", 90, 0.5, 116),
         5: ("pivot", -90, 0.5, 40), 6: ("pivot", -90, 0.5, 50), 7: ("pivot", -90, 0.5, 77)}


def robot(monkeypatch, tmp_path, lf_deg=100.0, **kw):
    r = Robot(monkeypatch, tmp_path, iface=10)
    r.tx(range_us=1500)                                  # MIDDLE, as it was
    r.run(3)
    return r, Floor(r.sds, lf_deg=lf_deg, **kw)


def heavier(p, pct):
    w = {**WHEELS}
    w[p] = (*w[p][:4], w[p][4] + pct, w[p][5], w[p][6] + pct, w[p][7])
    return w


def watched(r):
    """Run to the end. Returns (result, the most push of each wheel, the longest any wheel was pushed standing still)."""
    push, still, longest = {p: 0.0 for p in POS}, {p: 0.0 for p in POS}, 0.0
    while r.moves.running:
        r.run(0.1)
        for p, s in r.sds.items():
            push[p] = max(push[p], abs(s.push))
            still[p] = still[p] + 0.1 if s.vt and abs(s.v) < 0.01 else 0.0
            longest = max(longest, still[p])
    return r.moves.history["skid4"][-1], push, longest


@pytest.mark.parametrize("n", FLOOR)
def test_the_seven_moves_of_29_december(monkeypatch, tmp_path, n):
    kind, amount, speed, deg = FLOOR[n]
    r, _ = robot(monkeypatch, tmp_path, deg)
    r.go(kind, amount, speed)
    d, _, longest = watched(r)
    assert d["why"] == "done" and d["seconds"] < 6 and longest < LIM.stall_s
    if kind == "straight":
        assert all(abs(w["error_m"]) < 0.015 for w in d["wheels"].values()) and d["spread_m"] < 0.08
    else:
        assert d["angle_deg"] == pytest.approx(amount, abs=2)
    r.run(6)
    assert not r.moves.running and all(s.vt == 0 for s in r.sds.values())


@pytest.mark.parametrize("deg", range(0, 360, 60))
@pytest.mark.parametrize("amount", [90, -90])
def test_wherever_lf_stands_in_its_turn(monkeypatch, tmp_path, deg, amount):
    r, _ = robot(monkeypatch, tmp_path, deg)
    r.go("pivot", amount, 0.5)
    d, _, _ = watched(r)
    assert d["why"] == "done" and d["angle_deg"] == pytest.approx(amount, abs=2)


@pytest.mark.parametrize("p,pct", [("LF", 3), ("LR", 3), ("RF", 3), ("RR", 3)])
@pytest.mark.parametrize("amount,speed", [(180, 0.5), (-90, 0.4)])
def test_a_heavier_wheel_is_waited_for(monkeypatch, tmp_path, p, pct, amount, speed):
    r, _ = robot(monkeypatch, tmp_path, wheels=heavier(p, pct))
    r.go("pivot", amount, speed)
    d, push, _ = watched(r)
    assert d["why"] == "done" and max(push.values()) < 17


@pytest.mark.parametrize("p", POS)
@pytest.mark.parametrize("kind,amount,speed", [("pivot", 180, 0.5), ("straight", 1.0, 0.4)])
@pytest.mark.parametrize("when", ["from the start", "in mid-move"])
def test_a_wheel_held_fast_ends_it_for_all_four_in_time(monkeypatch, tmp_path, p, kind, amount, speed, when):
    r, floor = robot(monkeypatch, tmp_path)
    if when == "from the start":
        floor.stuck = {p}
    r.go(kind, amount, speed)
    if when == "in mid-move":
        r.run(1.5)
        floor.stuck = {p}
    t0 = r.clk.t
    d, push, longest = watched(r)
    assert d["why"].startswith(f"{p} ") and r.clk.t - t0 < (6 if kind == "pivot" else 5)
    most, apart = (LIM.pivot_stall_push_pct, 9) if kind == "pivot" else (LIM.stall_push_pct, LIM.apart_m)
    assert longest <= (LIM.pivot_stall_s if kind == "pivot" else LIM.stall_s) + 0.3 and push[p] < most + 1.5 and d["spread_m"] < apart + 0.01
    assert r.st(p).dead                                                       # it may as well be its encoder
    t1 = r.clk.t
    r.run(6)
    assert not [c for q in POS for t, c in r.link(q).sent if t > t1 and c[0] == "v"]


def test_a_route_with_pivots_on_the_floor(monkeypatch, tmp_path):
    r, _ = robot(monkeypatch, tmp_path)
    r.moves.start_route([("straight", 0.3, 0.2), ("pivot", 90, 0.5), ("straight", 0.3, 0.2), ("pivot", -90, 0.5)], "the page", "page")
    assert r.run(60, until=lambda: not r.moves.routes and not r.moves.running)
    assert r.moves.route_history["skid4"][-1]["why"] == "done"


def test_its_own_stop_still_ends_it_for_all_four_on_the_floor(monkeypatch, tmp_path):
    r, _ = robot(monkeypatch, tmp_path)
    r.go("pivot", 90, 0.2)
    r.run(1.5)
    t0 = r.clk.t
    r.sds["RF"].fault(1)
    d = r.ended(within=4)
    assert "RF" in d["why"] and "count lost" in d["why"]
    assert all(next(t for t, c in r.link(p).sent if t >= t0 and c == "x") - t0 < 0.3 for p in POS)
    r.run(6)
    assert all(s.armed() and s.vt == 0 for s in r.sds.values())               # armed again, and nothing drives them


@pytest.mark.parametrize("change", [{"wait_m": 0.5}, {"apart_m": 1}, {"stall_s": 10}, {"stall_push_pct": 30}, {"behind_m": 0.1}])
def test_the_new_numbers_have_bounds_and_the_old_one_is_gone(tmp_path, change):
    d = json.loads((ROOT / "config" / "moves.json").read_text(encoding="utf-8")) | change
    (tmp_path / "m.json").write_text(json.dumps(d), encoding="utf-8")
    with pytest.raises(MoveConfigError):
        load_limits(tmp_path / "m.json")
    assert (LIM.wait_m, LIM.apart_m, LIM.stall_s, LIM.stall_push_pct) == (0.06, 0.1, 2.0, 13.0)


def test_the_trace_of_the_last_moves(monkeypatch, tmp_path):
    r, _ = robot(monkeypatch, tmp_path)
    r.go("pivot", 90, 0.5)
    r.ended()
    (m,) = r.moves.traces["skid4"]
    assert set(m["wheels"]) == set(POS) and m["why"] == "done"
    for p, rows in m["wheels"].items():
        assert 25 < len(rows) < 45 and all(len(x) == 5 for x in rows)
        assert abs(rows[-1][1] - 428) < 180 and max(x[4] for x in rows) > 2.5
    assert "trace" not in json.dumps(api.facts(r.fleet)) and len(json.dumps(r.moves.traces)) < 12000
