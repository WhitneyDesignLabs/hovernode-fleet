"""Task 25: two nets ride along, three since Task 26, and steer nothing. That the row-by-row inputs and the answers are those of the training (tests/data/nets.json, written by
net/check.py, which also compares whole recorded runs), what stands in the recording and on the phone's page, and that nothing that moves the robot reads it."""
import json
import random
import re
import time
from pathlib import Path

import pytest

from hovernode_fleet import heading as ph
from hovernode_fleet import shadow
from test_task22 import Clock, Phone, recording

ROOT = Path(__file__).resolve().parents[1]
GOLD = json.loads((ROOT / "tests" / "data" / "nets.json").read_text())


@pytest.fixture
def nets(monkeypatch):
    monkeypatch.chdir(ROOT)
    return shadow.load(ROOT / "config" / "shadow.json")


def test_the_answers_are_those_of_scikit_learn(nets):
    assert {k: n.sha for k, n in nets.items()} == {k: GOLD["sha256"][k] for k in shadow.LETTERS}                # trained anew: run net/check.py too
    r = random.Random(7)
    x = [[r.random() for _ in range(12)] + [r.uniform(-1.5, 1.5)] for _ in range(1000)]
    for k, n in (("a", 12), ("b", 13)):
        assert len(GOLD["answers"][k]) == 1000
        assert max(abs(u - v) for row, want in zip(x, GOLD["answers"][k]) for u, v in zip(nets[k].out(row[:n]), want)) < 1e-6


def test_the_inputs_are_those_of_the_training_row_for_row(nets):
    i, last, unknown = shadow.Inputs(nets["a"].made), None, 0
    for n, d in enumerate(GOLD["rows"]):
        x, last = i.row(d), d["y"][1] if d["y"][1] is not None else last
        if n < 10:
            assert x is None
            continue
        want = GOLD["inputs"][n - 10]
        assert max(abs(u - v) for u, v in zip(x, want[:12], strict=True)) < 1e-9 and i.rate == last
        unknown += d["y"][1] is None
        assert d["y"][1] is None or abs(i.rate / nets["b"].rate - want[12]) < 1e-9
    assert unknown > 15


def drive(tmp_path, nets, n=30, blind=()):
    clk = Clock()
    r, f, nodes = recording(tmp_path, clk)
    r.nets = nets
    p = Phone(r.heading, clk)
    name = r.start("skid4", nodes, auto=True)
    for k in range(n):
        p.go(0.1, -30, read=k not in blind)
        r.row("skid4", {"s": [700, 900, 0, 5, 5, 5], "c": [1750, 1600]}, clk.t, 0.0)
    shown = ph.status(f)["rec"]
    r.close()
    return [json.loads(ln) for ln in (tmp_path / name).read_text().splitlines()], shown


def test_the_column(tmp_path, nets):
    d, shown = drive(tmp_path, nets)
    q = [x["q"] for x in d if x["k"] == "row"]
    assert d[0]["nets"] == {k: {"file": f"{k}.json", "sha256": GOLD["sha256"][k]} for k in ("a", "b", "a2")}
    assert q[:10] == [None] * 10 and all(len(v) == 7 and all(isinstance(u, float) for u in v) and 0 < v[4] < 100 for v in q[10:])
    x = [0.35, 0.45, 1.0] * 4
    assert q[-1][:4] == [round(v, 4) for v in (*nets["a"].out(x), *nets["b"].out([*x, -30 / 60]))]
    assert q[-1][5:] == [round(v, 4) for v in nets["a2"].out(x)]
    assert shown["steer"] == [0.5, *(round(q[-1][k], 2) for k in (0, 2, 5))]


def test_without_a_rate_only_net_a_answers(tmp_path, nets):
    d, shown = drive(tmp_path, nets, blind=range(30))
    q = [x["q"] for x in d if x["k"] == "row"][-1]
    assert q[0] is not None and q[2:4] == [None, None] and shown["steer"][2] is None


def test_a_net_that_fails_costs_no_row_and_without_nets_nothing_is_there(tmp_path, nets, monkeypatch):
    monkeypatch.setattr(nets["b"], "out", lambda x: 1 / 0)
    d, shown = drive(tmp_path / "x", nets)
    rows = [x for x in d if x["k"] == "row"]
    assert len(rows) == 30 and all(x["q"] is None and x["y"] and x["s"] for x in rows) and "steer" not in shown and d[-1]["k"] == "end"
    d, shown = drive(tmp_path / "y", None)
    assert '"q"' not in json.dumps(d) and "nets" not in d[0] and "steer" not in shown


def test_two_recordings_at_once_each_have_their_own_history(tmp_path, nets):
    clk = Clock()
    r, f, nodes = recording(tmp_path, clk)
    r.nets, names = nets, []
    for k in range(20):
        if k in (0, 5):
            names.append(r.start("skid4", nodes, auto=k == 5))
        clk.t += 0.1
        r.row("skid4", {"s": [700] * 6}, clk.t, 0.0)
    r.close()
    nulls = [sum(x["q"] is None for x in map(json.loads, (tmp_path / n).read_text().splitlines()) if x["k"] == "row") for n in names]
    assert nulls == [10, 10]


@pytest.mark.parametrize("change", [None, "x", {"nets": None}, {"nets": {"a": "net/models/a.json"}}, {"nets": {"a": "net/models/a.json", "b": "none.json", "a2": "net/models/a2.json"}}, {"nets": {"a": "config/heading.json", "b": "net/models/b.json", "a2": "net/models/a2.json"}},
                                    {"nets": {"a": "net/models/a.json", "b": "net/models/b.json"}}, {"nets": {"a": "net/models/b.json", "b": "net/models/a.json", "a2": "net/models/a2.json"}}])
def test_a_bad_setting_means_no_nets(tmp_path, monkeypatch, change):
    monkeypatch.chdir(ROOT)
    p = tmp_path / "s.json"
    if change is not None:
        p.write_text(change if isinstance(change, str) else json.dumps(change))
    assert shadow.load(p) is None


@pytest.mark.parametrize("spoil", [lambda d: d["layers"].pop(), lambda d: d["layers"][0]["weights"][0].pop(), lambda d: d.update(activation="relu"),
                                   lambda d: d["inputs"].update(rate_divided_by=60.0), lambda d: d["layers"][1]["bias"].__setitem__(0, float("nan"))])
def test_a_file_that_is_no_such_net_is_refused(tmp_path, spoil):
    d = json.loads((ROOT / "net" / "models" / "a.json").read_text())
    spoil(d)
    (tmp_path / "a.json").write_text(json.dumps(d))
    with pytest.raises(shadow.NetError):
        shadow.Net(tmp_path / "a.json")


def test_nothing_that_moves_the_robot_reads_them():
    """Only the recorder makes them, only the phone's page shows them, and only the start of the program loads them. The mode in which net A2 may steer (Task 26)
    has its own copy of that one net: of this module it takes the reading of a file and the making of inputs, and nothing that rides along (test_task26.py)."""
    text = (ROOT / "hovernode_fleet" / "pilot.py").read_text(encoding="utf-8")
    assert re.findall(r"^.*import.*\bshadow\b.*$|^from \.shadow.*$", text, re.M) == ["from .shadow import Inputs, Net, NetError"]
    may = {"shadow", "recorder", "heading", "__main__", "pilot"}
    seen = 0
    for p in [*(ROOT / "hovernode_fleet").glob("*.py"), *(ROOT / "faces").glob("*.py")]:
        if p.stem not in may:
            seen += 1
            assert not re.search(r"\bshadow\b|\.nets\b|\.ride\b|\bRide\b|[\"']steer[\"']|[\"']q[\"']", p.read_text(encoding="utf-8")), p.name
    assert seen > 12
    text = (ROOT / "hovernode_fleet" / "heading.py").read_text(encoding="utf-8")
    assert not re.search(r"\bshadow\b|\.nets\b|\.ride\b|steer[\"']", text)                      # it hands state() to the page as it is
    main = (ROOT / "hovernode_fleet" / "__main__.py").read_text(encoding="utf-8")
    assert [ln.strip() for ln in main.splitlines() if "shadow." in ln and "=" in ln and "help" not in ln and "where =" not in ln] == ["recorder.nets = shadow.load(where)"]


def test_the_judge_of_a_shadow_run(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("shadow_bench", ROOT / "bench" / "shadow.py")
    b = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b)
    stick = [1.0 if 100 <= n % 200 < 120 else 0.0 for n in range(800)]
    late = [0.0] * 5 + stick[:-5]
    rows = [{"y": [-(n - 0) * 1.8, -18.0, 90, 0]} for n in range(800)]                         # a lap in 200 rows
    k, better = b.shift(late, stick, list(range(80, 140)))
    assert (k, better) == (5, 1.0)
    worst = b.places(rows, range(10, 799), late, stick)
    assert worst[0]["what"] == "0.5 s too late" and 175 <= worst[0]["at"] <= 225
    assert b.places(rows, range(10, 799), [-v for v in stick], stick)[0]["what"] == "the other way"
