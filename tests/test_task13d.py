"""Task 13, Part D: the numbers a bench program measures from (GET /api/fleet/facts), and the wheels-up run's own judgement."""
import importlib.util
import json

import pytest

from hovernode_fleet import api

from test_task12 import CHIPS, POS, ROOT, Robot, routes

spec = importlib.util.spec_from_file_location("wheels_up_run", ROOT / "bench" / "wheels_up_run.py")
run = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run)


@pytest.fixture
def bot(monkeypatch, tmp_path):
    return Robot(monkeypatch, tmp_path)


def test_facts_are_numbers_and_send_nothing(bot):
    n = {p: len(bot.link(p).sent) for p in POS}
    f = json.loads(json.dumps(api.facts(bot.fleet), allow_nan=False))
    assert n == {p: len(bot.link(p).sent) for p in POS}
    assert set(f["nodes"]) == set(POS) and f["drive_on"] is True and f["machines"]["skid4"]["running"] is None
    lf = f["nodes"]["LF"]
    assert lf["chip"] == CHIPS["LF"] and lf["handover"] is True and lf["enable"] is True and lf["rest"] and lf["last_v_at"] is None
    assert f["machines"]["skid4"]["chat_may"] is False


def test_the_facts_of_a_move_and_its_time_to_rest(bot):
    bot.go("straight", 0.5, 0.3)
    bot.run(2)
    f = api.facts(bot.fleet)
    m = f["machines"]["skid4"]
    assert m["running"] == 1 and m["begun"] and all(n["driven"] and n["speed"] > 0.1 for n in f["nodes"].values())
    assert all(f["now"] - n["last_v_at"] < 0.3 for n in f["nodes"].values())
    d = bot.ended()
    assert 0 < d["rest_s"] < 1.0
    f = api.facts(bot.fleet)
    assert f["machines"]["skid4"]["history"][-1]["why"] == "done"


def test_a_stop_can_be_placed_on_the_pis_clock_from_the_chips_own_list(bot):
    bot.go("straight", 2.0, 0.2)
    bot.run(3)
    f0, s = api.facts(bot.fleet), bot.sds["RF"]
    stops = s.stops
    bot.tx(enable=False)
    assert bot.run(2, until=lambda: s.stops > stops)
    t = bot.clk.t                                       # when it really happened
    bot.run(6)
    n0, n1 = f0["nodes"]["RF"], api.facts(bot.fleet)["nodes"]["RF"]
    e = [e for e in n1["stop_list"] if e["n"] > (n0["stop_total"] or 0)][-1]
    assert e["code"] == 11 and abs(n0["start_at"] + e["ms"] / 1000 - t) < 0.05


def test_the_route_is_there_and_reads(bot):
    r = routes(bot.fleet).get("/api/fleet/facts")
    assert r.status_code == 200 and set(r.json()["nodes"]) == set(POS)


def wheel(code=2, **kw):
    return {"rst": "POWERON", "same_start": True, "stops_new": 1, "codes": [code], "code": code, "after_cut_s": 0.9, "after_v_s": 1.0,
            "ran_on_m": 0.1, **kw}


def full(**kw):
    mv = {"why": "done", "still": True, "ask": "straight +0.50 m at 0.20 turns/s", "kind": "straight", "speed": 0.2, "amount": 0.5,
          "spread_m": 0.01, "last_wheel": "RF", "rest_s": 0.2, "wheels": {p: {"error_m": 0.004} for p in POS}}
    return {"t0": 0, "end": "finished", "power": ["throttled=0x0"], "moves": [mv], "route": {"why": "done", "done": 5, "of": 5, "seconds": 40},
            "lost": {"why": "the link to RR was lost", "seen_gone": True, "switch_s": 0.01,
                     "wheels": {p: wheel(2 if p == "RR" else 1) for p in POS}},
            "killed": {"new_program": True, "back_s": 12, "wheels": {p: wheel() for p in POS}, "handover_on": True, "watched_s": 30,
                       "odd": [], "refusal": "drive mode is off"}, **kw}


def test_all_good_is_all_pass():
    v = run.verdicts(full())
    assert [x[1] for x in v] == ["PASS"] * 5
    assert "| RR | 2 | 0.90 s | 1.00 s | 100 mm |" in run.table(full())


@pytest.mark.parametrize("change,item", [
    (lambda d: d["moves"][0].update(why="NOT where it was asked to go: RF 60 mm short"), "moves in step"),
    (lambda d: d["route"].update(why="move 2 of 5 did not end done"), "route of five"),
    (lambda d: d["lost"].update(seen_gone=False), "one chip's USB lost"),
    (lambda d: d["lost"]["wheels"].update(LF=wheel(2)), "one chip's USB lost"),
    (lambda d: d["lost"]["wheels"].update(RR=wheel(2, same_start=False)), "one chip's USB lost"),
    (lambda d: d["killed"]["wheels"].update(LF=wheel(2, after_cut_s=1.8)), "program killed"),
    (lambda d: d["killed"]["wheels"].update(LF={**wheel(), "stops_new": 2}), "program killed"),
    (lambda d: d["killed"].update(new_program=False), "program killed"),
    (lambda d: d["killed"].update(odd=["LF turned"]), "the restarted program starts nothing"),
    (lambda d: d["killed"].update(handover_on=False), "the restarted program starts nothing")])
def test_one_thing_wrong_is_one_fail(change, item):
    d = full()
    change(d)
    assert [x[0] for x in run.verdicts(d) if x[1] == "FAIL"] == [item]


def test_what_did_not_run_is_said():
    d = full(moves=[], route=None, lost=None, killed=None, end="ENDED EARLY: RF: fault 1")
    assert {x[1] for x in run.verdicts(d)} == {"NOT RUN"} and "RF: fault 1" in run.table(d)


def test_the_plan_is_the_directives():
    class A:
        quick = False
    ms = list(run.Run.plan(type("R", (), {"a": A})()))
    assert len(ms) == 48 and len(set(ms)) == 16 and all(ms.count(m) == 3 for m in ms)


def test_port_1_1_2_is_never_switched_off(tmp_path):
    a = type("A", (), {"ctl": None, "victim": "RR"})()
    r = run.Run(None, tmp_path, a)
    with pytest.raises(run.End):
        r.port_off({"nodes": {"RR": {"port": "1-1.2"}}}, True)


def test_stops_of_earlier_moves_are_not_taken_for_the_loss(tmp_path):
    """29 Dec: the list in the facts from before the cut was five moves old, and an old stop was taken for the answer to the cut."""
    r = run.Run(None, tmp_path / "o", None)
    n = {"boot": 1, "stop_total": 264, "last_v_at": 2650.4, "pos": 0, "factor": 1, "cpr": 328, "rst": "POWERON"}
    f0 = {"nodes": {p: dict(n) for p in run.WHEELS}, "machines": {"skid4": {"circumference_m": 0.5}}}
    lst = [{"n": 269, "ms": 50490, "code": 1}, {"n": 268, "ms": 44220, "code": 1}, {"n": 265, "ms": 30560, "code": 1}]
    f1 = {"nodes": {p: {**n, "stop_total": 269, "stop_list": lst} for p in run.WHEELS}}
    w = r.stops_after(f0, {p: 2600.0 for p in run.WHEELS}, 2650.44, f1)["LF"]
    assert w["stops_new"] == 1 and w["code"] == 1 and abs(w["after_cut_s"] - 0.05) < 0.001
