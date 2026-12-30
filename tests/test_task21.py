"""Task 21: the live view from above (bench/sensor_view.py). It draws what the program says, and never an old picture as a new one."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("sensor_view", ROOT / "bench" / "sensor_view.py")
view = importlib.util.module_from_spec(spec)
spec.loader.exec_module(view)


def test_the_robot_is_drawn_from_the_positions_file():
    d = json.loads(view.POSITIONS.read_text(encoding="utf-8"))
    s = view.shape(d)
    xs, ys = [t[0] for t in s["tyres"]], [t[1] for t in s["tyres"]]
    assert max(xs) + s["tyres"][0][2] - min(xs) == 49 and max(ys) + s["tyres"][0][3] - min(ys) == 39 and len(s["tyres"]) == 4
    at = s["at"]
    assert set(at) == {"front left", "front centre", "front right", "rear left", "rear right"}
    assert at["front left"] == {"x": -9, "y": -19.5, "dir": -30} and at["front centre"]["dir"] == 0 and at["front right"]["dir"] == 15      # the front is up
    assert (at["rear left"]["y"], at["rear left"]["dir"], at["rear right"]["dir"]) == (19.5, 197, 165)          # left stays left, turned outward


def test_what_is_drawn(monkeypatch):
    fit, far = [0, 1, 2, 3, 5], [False] * 6
    monkeypatch.setattr(view, "rows", [(10 + n / 10, [410, 0, 2130, -1, -1, 300], fit, [*far[:5], True]) for n in range(20)])
    p = {d["name"]: d for d in view.picture(11.9)}
    assert [(d["kind"], d["cm"], d["word"]) for d in p.values()] == [("steady", 41, "41"), ("none", None, "nothing"), ("steady", 213, "213"), ("bad", None, "no answer"), ("bad", None, "too close")]
    assert view.picture(14.0) == []                          # nothing for two seconds: no picture, not the last one


def test_a_false_short_reading_does_not_move_a_wedge():
    assert view.summary([600] * 15 + [160, 45, 230, 90])["cm"] == 60
