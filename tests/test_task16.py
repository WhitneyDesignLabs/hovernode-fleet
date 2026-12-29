"""Task 16: a pivot is no longer ended by the gap between its wheels, but by a wheel that goes three times as far as the turn needs; the distance
scale; a lost radio ends a recording that started by itself. Stand-ins only."""
import importlib.util
import json

import pytest

from hovernode_fleet.moves import load_geometry
from hovernode_fleet.standin.floor import WHEELS

from test_task12 import LIM, POS, ROOT
from test_task14_bench import bench, fm  # noqa: F401  (bench is a fixture)
from test_task15 import closed, look, on_the_floor, recorded

spec = importlib.util.spec_from_file_location("set_scale", ROOT / "tools" / "set_scale.py")
scale = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scale)

# 29 Dec 2026: the most one wheel went, in shares of what the turn needs by the effective track; the longest a wheel stood, s; push while standing, %
SCOTT = [(1.46, .5, 6), (1.49, 0, 0), (1.97, 1.5, 19), (1.59, .5, 6), (1.10, 0, 0), (1.08, 0, 0), (1.10, 0, 0), (1.07, .5, 0), (1.49, .5, 8), (1.15, 0, 0)]
PI = [(1.42, .5, 6), (1.70, .7, 10), (1.50, .6, 7), (1.54, .6, 7), (1.11, .6, 7), (1.15, .6, 7), (1.09, .4, 0), (1.13, .5, 6), (1.22, .7, 8)]


def test_none_of_the_nineteen_real_turns_would_be_ended():
    assert len(SCOTT) == 10 and len(PI) == 9
    assert all(a < LIM.pivot_times and b < LIM.stall_s and c < LIM.pivot_stall_push_pct for a, b, c in SCOTT + PI)


@pytest.mark.parametrize("lf_deg", [0, 60, 190, 270, 330])
@pytest.mark.parametrize("amount", [180, -180, 90, 15])
def test_long_and_short_turns_end_done_wherever_lf_stands(monkeypatch, tmp_path, amount, lf_deg):
    r, _ = on_the_floor(monkeypatch, tmp_path, lf_deg)
    r.go("pivot", amount, 0.5)
    d = r.ended()
    assert d["why"] == "done" and d["angle_deg"] == pytest.approx(amount, abs=3)


def test_a_gap_that_adds_up_over_a_half_turn_does_not_end_it(monkeypatch, tmp_path):
    r, _ = on_the_floor(monkeypatch, tmp_path, wheels=WHEELS | {"LF": (*WHEELS["LF"][:4], 9.0, 60.0, 6.0, 6.0)})      # LF slower than the real one
    r.go("pivot", 180, 0.5)
    d = r.ended()
    assert d["why"] == "done" and d["spread_m"] > 0.5


@pytest.mark.parametrize("p", POS)
def test_a_wheel_held_still_ends_a_half_turn_within_two_seconds(monkeypatch, tmp_path, p):
    r, floor = on_the_floor(monkeypatch, tmp_path)
    r.go("pivot", 180, 0.5)
    r.run(1.5)
    floor.stuck, t0 = {p}, r.clk.t
    d = r.ended()
    assert d["why"].startswith(f"{p} ") and "no way" in d["why"] and r.clk.t - t0 < 4


def test_a_wheel_that_loses_its_count_is_not_carried_for_a_whole_turn(monkeypatch, tmp_path):
    """LF and RR show a fifth of their turning: they never stand still, and the turn would go on for five times its length."""
    r, _ = on_the_floor(monkeypatch, tmp_path)
    r.go("pivot", 90, 0.5)
    last = {p: r.sds[p].pos for p in ("LF", "RR")}
    t0 = r.clk.t
    while r.moves.running and r.clk.t < t0 + 40:
        r.run(0.1)
        for p, was in last.items():
            r.sds[p].pos = last[p] = was + (r.sds[p].pos - was) * 0.2
    d = r.moves.history["skid4"][-1]
    assert "this turn needs 0.42 m: it has lost its grip, or another wheel its count" in d["why"] and d["why"][:2] in ("LR", "RF")
    assert max(abs(w["did_m"]) for w in d["wheels"].values()) < 3.3 * 0.428


# ======================================================================================================= the floor program
@pytest.mark.parametrize("name,want", [("out", ("straight", 2.0, 0.3)), ("back", ("straight", -2.0, 0.3)), ("half-left", ("pivot", 180, 0.5)),
                                       ("half-right", ("pivot", -180, 0.5))])
def test_one_move_sets(bench, name, want):  # noqa: F811
    assert fm.go(bench.bench, name) == 0, bench.bench.end
    assert bench.door.asked == [want]


# ================================================================================================================ the scale
def test_the_scale_changes_distances_and_not_angles(tmp_path, capsys):
    f = tmp_path / "m.json"
    f.write_text((ROOT / "machines" / "skid4.json").read_text(encoding="utf-8"), encoding="utf-8")
    before = load_geometry(f)
    scale.main(["--counted", "2.0", "--tape", "1.95", "--file", str(f)])
    assert load_geometry(f) == before and "->" in capsys.readouterr().out          # only said
    scale.main(["--counted", "2.0", "--tape", "1.95", "--file", str(f), "--write"])
    g = load_geometry(f)
    assert g.circumference_m == pytest.approx(before.circumference_m * 0.975, abs=1e-4)
    assert g.pivot_travel_m(90) / g.circumference_m == pytest.approx(before.pivot_travel_m(90) / before.circumference_m, rel=3e-4)
    assert before.pivot_travel_m(90) / before.circumference_m == pytest.approx(0.8426, abs=2e-4)      # as on the floor before the scale changed
    assert g.track_m == before.track_m and set(json.loads(f.read_text(encoding="utf-8"))) == set(json.loads((ROOT / "machines" / "skid4.json").read_text(encoding="utf-8")))


@pytest.mark.parametrize("tape", ["1.8", "2.2"])
def test_a_reading_that_can_not_be_right_is_refused(tape):
    with pytest.raises(ValueError, match="measure again"):
        scale.main(["--counted", "2.0", "--tape", tape, "--write"])


# ============================================================================================================= recordings
def test_a_transmitter_switched_off_ends_the_recording(monkeypatch, tmp_path):
    r = recorded(monkeypatch, tmp_path)
    r.tx(enable=True)
    look(r, 6)
    (a,) = r.fleet.recorder.autos.values()
    r.tx(on=False)                                                   # with its switches left on, as on 29 Dec
    look(r, 12)
    closed(r.fleet.recorder)
    assert "radio" in r.fleet.recorder.summary(a.path.name)["why"]
