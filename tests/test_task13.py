"""Task 13: the wheels in step, a clean start after a stop that does not latch, and a route of moves. Four stand-ins; no real
node is in these tests."""
import json
import math
import re
import urllib.request
from dataclasses import replace

import pytest

from hovernode_fleet import api, report
from hovernode_fleet.drive import CHAT, DriveRefused
from hovernode_fleet.moves import ON_ITS_WAY, MoveConfigError, Profile, load_limits, parse_route
from hovernode_fleet.recorder import Recorder

from test_mcp_face import load_face
from test_task12 import CHIPS, GEO, LIM, POS, ROOT, Robot, routes


@pytest.fixture
def bot(monkeypatch, tmp_path):
    return Robot(monkeypatch, tmp_path)


def wire(r, p, since=0.0):
    """The speeds sent to this wheel, + is forward for the machine."""
    f = -1 if p[0] == "L" else 1
    return [(t, f * float(c[2:])) for t, c in r.link(p).sent if t >= since and c[0] == "v"]


# =========================================================================================== the schedule
@pytest.mark.parametrize("turns", [0.03, 0.06, 0.2, 0.62, 2.0, 3.94])
@pytest.mark.parametrize("cruise", [0.08, 0.2, 0.45])
def test_the_schedule(turns, cruise):
    p = Profile(turns, cruise, 0.25, 0.25, 0.08)
    assert p.at(-1)[0] == p.at(0)[0] == 0 and p.at(p.seconds + 1) == (turns, 0.0)
    n, s = 4000, 0.0
    dt = p.seconds / n
    last = 0.0
    for i in range(n):
        x, v = p.at(i * dt)
        assert x >= last - 1e-9 and 0.08 - 1e-9 <= v <= cruise + 1e-9
        assert x == pytest.approx(s, abs=0.002)                    # its travel is the sum of its speed
        assert v <= math.sqrt(0.08 ** 2 + 2 * 0.25 * (turns - x)) + 1e-6     # it can always stop in what is left
        last, s = x, s + p.at((i + 0.5) * dt)[1] * dt
    assert s == pytest.approx(turns, abs=1e-3)


# =========================================================================================== in step
@pytest.mark.parametrize("kind,amount,speed", [("straight", 2.0, 0.2), ("straight", -1.0, 0.2), ("straight", 2.0, 0.5),
                                               ("pivot", 90, 0.2), ("pivot", -90, 0.5)])
def test_a_slow_wheel_is_kept_in_step(bot, kind, amount, speed):
    bot.sds["RF"].slow, bot.sds["LF"].slow = 0.02, 0.005           # RF as in Task 12
    bot.go(kind, amount, speed)
    d = bot.ended()
    assert d["why"] == "done" and d["spread_m"] < 0.015 and all(abs(w["error_m"]) < 0.012 for w in d["wheels"].values())
    assert d["last_wheel"] == "RF" and abs(d["left_right_m"]) < 0.65 if kind == "pivot" else abs(d["left_right_m"]) < 0.005
    text = bot.said("move 1:")[-1]
    assert "largest spread between wheels" in text and "(RF behind)" in text
    assert ("left minus right at the end" in text) == (kind == "straight")


def test_without_the_trim_it_would_not_be(monkeypatch, tmp_path):
    r = Robot(monkeypatch, tmp_path, limits=replace(LIM, trim_turns_s=0.0))
    r.sds["RF"].slow = 0.02
    r.go("straight", 0.5, 0.2)
    assert r.ended()["spread_m"] > 0.025


@pytest.mark.parametrize("speed", [0.08, 0.2, 0.5])
def test_the_trim_is_bounded_and_never_reverses_a_wheel(bot, speed):
    bot.go("straight", 0.6 if speed < 0.1 else 1.5, speed)
    bot.run(2)
    bot.sds["RF"].pos -= 25                       # 4 cm behind at one stroke
    bot.sds["LR"].pos -= 25                       # its wire sign is the other one: 4 cm ahead
    t0 = bot.clk.t
    bot.run(1)
    top = min(speed, 0.45) + LIM.trim_turns_s
    rf, lr = [v for _, v in wire(bot, "RF", t0 + 0.1)], [v for _, v in wire(bot, "LR", t0 + 0.1)]
    assert max(rf) <= min(top, 0.5) + 1e-9 and max(rf) > min(speed, 0.45) and min(lr) >= LIM.crawl_turns_s
    assert bot.ended()["why"] == "done"
    assert all(0 <= v <= 0.5 for p in POS for _, v in wire(bot, p))


def test_a_slow_wheel_is_waited_for(bot):
    bot.sds["LR"].slow = 0.13                                      # until Task 14 this ended the move: 0.1 m behind the schedule
    bot.go("straight", 1.0, 0.2)
    d = bot.ended()
    assert d["why"] == "done" and d["spread_m"] < 0.06 and d["last_wheel"] == "LR" and d["seconds"] > 12


def test_a_wheel_too_slow_to_keep_in_step_ends_it(bot):
    bot.sds["LR"].slow = 0.25                                      # it creeps at 0.03 turns/s, others crawl at 0.08
    bot.go("straight", 2.0, 0.2)
    d = bot.ended()
    assert d["why"].startswith("LR fell 0.1 m behind ") and d["why"].endswith(": too slow to keep in step") and d["last_wheel"] == "LR"
    assert not any(bot.st(p).dead for p in POS)                    # it counts: no mark
    assert d["spread_m"] <= 0.12


@pytest.mark.parametrize("fault", ["stuck", "encoder_dead"])
@pytest.mark.parametrize("speed", [0.2, 0.5])
def test_a_held_wheel_ends_it_soon_and_is_marked(bot, fault, speed):
    bot.go("straight", 2.0, speed)
    bot.run(3)
    t0 = bot.clk.t
    setattr(bot.sds["RR"], fault, True)
    d = bot.ended()
    assert d["why"].startswith("RR ") and "showed no counts" in d["why"] and bot.clk.t - t0 < 4
    assert d["seconds"] < 3 + 2.1
    assert bot.st("RR").dead and "Enable OFF" in bot.st("RR").dead["text"]
    setattr(bot.sds["RR"], fault, False)
    bot.run(4)
    with pytest.raises(DriveRefused, match="wheel mark"):
        bot.go()
    bot.fleet.clear_mark(CHIPS["RR"], "dead")
    bot.run(1)
    bot.go("straight", 0.3, 0.2)
    assert bot.ended()["why"] == "done"


# =========================================================================================== the start
def test_a_move_begins_with_v_0_and_waits_for_all_four(bot):
    t0 = bot.clk.t
    real = bot.sds["LR"]._v
    held = []
    bot.sds["LR"]._v = lambda c: held.append(c) if bot.clk.t - t0 < 0.6 else real(c)      # LR answers late
    bot.go("straight", 0.5, 0.2)
    bot.run(0.5)
    assert held and all(v == 0 for p in POS for _, v in wire(bot, p, t0)) and all(s.vt == 0 for s in bot.sds.values())
    assert bot.ended()["why"] == "done"
    first = {p: next(t for t, v in wire(bot, p, t0) if v) for p in POS}
    assert max(first.values()) - min(first.values()) <= 0.05


def test_a_node_that_never_takes_it_ends_the_move(bot):
    bot.sds["LR"]._v = lambda c: None
    bot.go("straight", 0.5, 0.2)
    d = bot.ended()
    assert d["why"] == "LR did not take the first v 0 within 1.5 s" and d["mean_m"] == 0
    assert all(v == 0 for p in POS for _, v in wire(bot, p))


def test_a_node_still_arming_drops_the_first_v_0_and_takes_the_next(bot):
    bot.go("straight", 0.5, 0.2)
    s = bot.sds["RF"]
    real, n = s._v, []

    def drops_once(c):
        n.append(c)
        if len(n) == 1:
            s._emit(f"# v +0.000 dropped: the drive is stopped (stalled at the driving limit); it arms at 0, then the next v drives")
        else:
            real(c)
    s._v = drops_once
    assert bot.ended()["why"] == "done" and len(n) > 2 and float(n[1][2:]) == 0


@pytest.mark.parametrize("code,text", [(20, "stalled at the driving limit"), (21, "turned backwards against the drive")])
def test_after_a_stop_that_does_not_latch_the_next_move_starts_cleanly(bot, code, text):
    bot.go("straight", 1.0, 0.2)
    bot.run(2)
    bot.sds["RR"]._fault(code, text)
    d = bot.ended()
    assert d["why"].startswith("RR: ") and f"code={code}" in d["why"].replace(f"(code {code})", f"code={code}")
    t1 = bot.clk.t
    bot.run(8)
    assert not bot.moves.running and not any(wire(bot, p, t1) for p in POS), "it tried again by itself"
    assert bot.moves.refusal("skid4", bot.clk.t) is None
    t2, n = bot.clk.t, {p: bot.sds[p].stops for p in POS}
    bot.go("straight", 0.5, 0.2)
    assert bot.ended()["why"] == "done"
    for p in POS:
        assert wire(bot, p, t2)[0][1] == 0 and bot.sds[p].stops - n[p] <= 1      # no more than our own x at the end


# =========================================================================================== a route
SQUARE = [("straight", 0.5, 0.2), ("pivot", 90, 0.2), ("straight", 0.5, 0.2), ("pivot", -90, 0.2)]


def route(r, moves=SQUARE, who="page"):
    return r.moves.start_route(moves, CHAT if who == CHAT else "the page", who)


def over(r, within=130):
    assert r.run(within, until=lambda: not r.moves.routes and not r.moves.running), "the route did not end"
    return r.moves.route_history["skid4"][-1]


def between(r, k=1):
    """Run until move k is written down and the next one has not started."""
    assert r.run(40, until=lambda: not r.moves.running and r.moves.routes["skid4"].at == k and r.moves.routes["skid4"].written)


def test_a_route_runs_its_moves_one_after_another(bot):
    d0 = route(bot)
    d = over(bot)
    assert d["why"] == "done" and (d["done"], d["at"], d["of"]) == (4, 4, 4)
    assert d["seconds"] == pytest.approx(d0["seconds"], abs=8)
    h = bot.moves.history["skid4"]
    assert [(m["kind"], m["amount"], m["speed"], m["why"]) for m in h] == [(*m, "done") for m in SQUARE]
    assert [m["route"] for m in h] == [(1, k, 4) for k in (1, 2, 3, 4)]
    assert all(b["wall"] >= a["wall"] for a, b in zip(h, h[1:]))
    assert bot.said("route 1: the page asked 4 moves: straight +0.50 m") and "4 of 4 moves done" in bot.said("route 1:")[-1]
    assert bot.said("move 3 (route 1, 3 of 4): the page asked straight")
    n = {p: len(bot.sent(p)) for p in POS}
    bot.run(8)
    assert n == {p: len(bot.sent(p)) for p in POS}
    for p in POS:                                                   # each move ends with one x of its own
        assert bot.sent(p).count("x") == 4


def test_every_wheel_rests_between_the_moves(bot):
    route(bot)
    for k in (1, 2, 3):
        between(bot, k)
        t = bot.clk.t
        assert all(s.v == 0 and s.vt == 0 for s in bot.sds.values())
        assert bot.run(8, until=lambda: bot.moves.running) and LIM.route_settle_s <= bot.clk.t - t <= 3.5
    assert over(bot)["why"] == "done"


def test_ten_moves_and_the_time_it_says(bot):
    d0 = route(bot, [("straight", 0.2 * (-1) ** k, 0.3) for k in range(10)])
    d = over(bot)
    assert d["why"] == "done" and d["done"] == 10 and d["seconds"] <= d0["seconds"] + 5
    assert len(bot.moves.history["skid4"]) == 10


@pytest.mark.parametrize("moves,why", [
    ([], "1 to 10 moves"), ([("straight", 0.1, 0.2)] * 11, "1 to 10 moves, and 11 are asked"),
    ([("straight", 0.5, 0.2), ("straight", 2.5, 0.2)], "move 2 of the route: distance 2.5 m is above the limit of 2 m"),
    ([("pivot", 200, 0.2)], "move 1 of the route: angle"), ([("straight", 0.5, 0.2), ("spin", 1, 0.2)], "move 2 .* straight or pivot"),
    ([("straight", 0.5, 0.2), ("pivot", None, 0.2)], "move 2 .* not a number"),
    ([("straight", 0.5, 0.6)], "above the limit of 0.5"), ([("straight", 2, 0.2)] * 6, "the limit for one route is 120 s")])
def test_a_route_is_refused_whole(bot, moves, why):
    with pytest.raises(DriveRefused, match=why):
        route(bot, moves)
    bot.run(3)
    assert not any(bot.sent(p) for p in POS) and not bot.moves.routes and bot.said("route refused: the page asked")


def test_a_route_needs_what_a_move_needs(bot):
    with pytest.raises(DriveRefused, match="chat may ask"):
        route(bot, who=CHAT)
    bot.tx(auto=False)
    bot.run(3)
    with pytest.raises(DriveRefused, match="handover switch is off"):
        route(bot)
    assert not any(bot.sent(p) for p in POS) and not bot.moves.routes


def test_nothing_else_starts_while_a_route_runs(bot):
    route(bot)
    for start in (lambda: bot.go(), lambda: route(bot)):
        with pytest.raises(DriveRefused, match="one at a time"):
            start()
    between(bot)
    for start in (lambda: bot.go(), lambda: route(bot)):
        with pytest.raises(DriveRefused, match="a route is running"):
            start()
    assert over(bot)["why"] == "done"


def quiet(r, p="RR"):
    r.sds[p].go_silent(20)


STOPS = [("STOP", lambda r: r.moves.stop("the page"), "STOP from the page"),
         ("STOP by chat", lambda r: r.moves.stop(CHAT), "STOP from chat"),
         ("handover off", lambda r: r.tx(auto=False), "handover"),
         ("enable off", lambda r: r.tx(enable=False), "enable|code 11"),
         ("transmitter off", lambda r: r.tx(on=False), "radio|code 10"),
         ("one node hangs", lambda r: r.sds["LF"].hang(), "LF: "),
         ("one node restarts", lambda r: r.sds["LF"].restart(), "LF: "),
         ("an unplug", lambda r: setattr(r.trs["RR"], "gone", True), "RR"),
         ("the page gone", lambda r: setattr(r, "beating", False), "page"),
         ("the page's own time", lambda r: setattr(r.moves.routes["skid4"], "seconds", 0.1), "time limit of 0.1 s for one route")]


@pytest.mark.parametrize("when", ["in a move", "between two"])
@pytest.mark.parametrize("name,act,why", STOPS, ids=[s[0] for s in STOPS])
def test_every_stop_ends_the_whole_route(bot, name, act, why, when):
    route(bot)
    between(bot)
    if when == "in a move":
        bot.run(8, until=lambda: bot.moves.running)
        bot.run(1.5)
    t0 = bot.clk.t
    act(bot)
    d = over(bot, 12)
    assert re.search(why, d["why"]), d["why"]
    # the page may be gone for 1 s before it is missed (Task 9): the next move can just have started
    assert d["done"] == 1 and d["at"] == (2 if when == "in a move" or name == "the page gone" else 1)
    bot.tx(auto=True, enable=True, on=True)                          # everything back: nothing starts again
    bot.beating = True
    t1 = bot.clk.t
    bot.run(8)
    if name == "an unplug":
        bot.sds["RR"].step(bot.clk.t)                                # its own 1 s watchdog
    assert not bot.moves.running and all(s.vt == 0 for s in bot.sds.values())
    for p in POS:
        if CHIPS[p] in bot.fleet.links:
            assert not [v for _, v in wire(bot, p, t0 if d["at"] == 1 else t1) if v], p
    assert ("not started" in bot.said("route 1:")[-1])


@pytest.mark.parametrize("sw", ["auto", "enable"])
def test_a_switch_flicked_off_and_on_between_two_moves_ends_it(bot, sw):
    """The next channel line may never show it: the node says it (handover) or counts it (enable)."""
    route(bot)
    between(bot)
    if sw == "enable":                                               # it counts a stop only once it is armed again
        bot.run(3, until=lambda: all(s.armed() for s in bot.sds.values()))
    assert not bot.moves.running
    bot.tx(**{sw: False})
    bot.run(0.04)
    bot.tx(**{sw: True})
    t0 = bot.clk.t
    d = over(bot, 12)
    assert (d["done"], d["at"]) == (1, 1) and re.search("handover switch move|code 11", d["why"]), d["why"]
    assert all(s.v == 0 for s in bot.sds.values()) and bot.clk.t - t0 < 4


def test_it_ends_at_the_first_move_that_is_not_done_and_says_which(bot):
    route(bot)
    between(bot)
    bot.run(8, until=lambda: bot.moves.running)
    bot.run(1)
    bot.sds["LF"]._fault(20, "stalled at the driving limit")
    d = over(bot, 12)
    assert d["why"].startswith("move 2 of 4 did not end done: LF: the node stopped") and (d["done"], d["at"]) == (1, 2)
    assert "1 of 4 moves done, 2 not started" in bot.said("route 1:")[-1]
    bot.run(6)
    route(bot, SQUARE[:2])                                           # and a new one starts cleanly
    assert over(bot)["why"] == "done"


def test_the_chat_switch_off_ends_a_chat_route_between_two_moves(bot):
    bot.moves.set_chat("skid4", True)
    bot.beating = False
    route(bot, who=CHAT)
    between(bot)
    bot.moves.set_chat("skid4", False)
    assert "was turned off" in over(bot, 5)["why"] and len(bot.moves.history["skid4"]) == 1


def test_what_is_waited_for_between_moves_are_words_the_program_says():
    src = "".join((ROOT / "hovernode_fleet" / f).read_text(encoding="utf-8") for f in ("drive.py", "node.py", "moves.py"))
    assert all(src.count(w) >= 2 for w in ON_ITS_WAY)


def test_a_route_is_in_the_recording(monkeypatch, tmp_path):
    rec = Recorder(tmp_path / "rec", "test", free=lambda: 10 ** 12)
    r = Robot(monkeypatch, tmp_path, record=rec)
    name = r.fleet.record_start("skid4")
    route(r, SQUARE[:2])
    over(r)
    r.fleet.record_stop("skid4")
    rec.close()
    texts = [t for _, t in rec.summary(name)["moves"]]
    assert len(texts) == 6 and texts[0].startswith("route 1: the page asked 2 moves") and "2 of 2 moves done" in texts[-1]
    assert "route 1" in report.recording_text(rec.summary(name))


@pytest.mark.parametrize("what", ["move", "route"])
def test_the_program_stopping_stops_all_four_at_once(bot, what):
    bot.go("straight", 2.0, 0.2) if what == "move" else route(bot)
    bot.run(2)
    t0 = bot.clk.t
    bot.fleet.stop()
    bot.run(0.1)
    assert all(bot.sent(p, t0)[-1] == "x" for p in POS)
    bot.run(3)
    assert "the fleet program, which is stopping" in bot.moves.history["skid4"][-1]["why"]
    assert not bot.moves.running and all(s.v == 0 and s.stop_code == 1 for s in bot.sds.values())


def test_the_program_killed_leaves_it_to_each_node_s_own_1_s_rule(bot):
    bot.go("straight", 2.0, 0.2)
    bot.run(3)
    last = {p: bot.link(p).sent[-1][0] for p in POS}
    t = {}
    while bot.clk.t < max(last.values()) + 3:                        # nobody services the links any more
        bot.clk.t += 0.02
        for p, s in bot.sds.items():
            s.step(bot.clk.t)
            if s.stop_code == 2:
                t.setdefault(p, bot.clk.t - last[p])
    assert set(t) == set(POS) and all(1.0 <= x <= 1.1 for x in t.values()), t
    assert all(s.v == 0 for s in bot.sds.values())


# =========================================================================================== the faces
GOOD = [{"distance_m": 0.5, "speed": 0.2}, {"angle_deg": 90, "speed": 0.2}]


@pytest.mark.parametrize("bad", [None, [], {}, "x", [1], [{"distance_m": 1}], [{"distance_m": 1, "speed": 0.2, "duty": 5}],
                                 [{"distance_m": 1, "angle_deg": 5, "speed": 0.2}], [{"v": 0.2}], [GOOD[0], ["v 0.2"]]])
def test_a_route_in_odd_shapes(bot, bad):
    with pytest.raises(DriveRefused):
        parse_route(bad)
    bot.moves.set_chat("skid4", True)
    d = api.move_route(bot.fleet, bad)
    assert not d["ok"] and "nothing was sent" in d["text"]
    assert parse_route(GOOD) == [("straight", 0.5, 0.2), ("pivot", 90, 0.2)]


def test_the_route_over_http(bot, monkeypatch, tmp_path):
    web, face = routes(bot.fleet), {"X-Fleet-Face": "mcp"}
    bot.moves.set_chat("skid4", True)
    url = "/api/fleet/move/route"
    assert web.post(url, json={"moves": GOOD}).status_code == 400 and not bot.moves.routes          # no header
    for body in ({"moves": GOOD, "force": 1}, GOOD, {}, {"moves": [{"distance_m": "1", "speed": 0.2}]}):
        assert web.post(url, json=body, headers=face).status_code == 400 and not bot.moves.routes
    assert web.post(url, content=b"{", headers=face).status_code in (400, 422) and not bot.moves.routes
    d = web.post(url, json={"moves": GOOD}, headers=face).json()
    assert d["ok"] and "Route 1 started: 2 moves: straight +0.50 m at 0.20 turns/s, pivot +90°" in d["text"]
    bot.run(1)
    text = web.get("/api/fleet/move").json()["text"]
    assert "ROUTE 1 RUNNING: chat asked 2 moves" in text and "move 1 of 2, 0 done" in text and "RUNNING: move 1" in text
    between(bot)
    assert "Between two moves of the route" in web.get("/api/fleet/move").json()["text"]
    assert "between two moves of a route, which ends" in web.post("/api/fleet/move/stop").json()["text"]
    assert over(bot, 3)["why"] == "STOP from chat"
    text = web.get("/api/fleet/move").json()["text"]
    assert "Last routes, newest first:" in text and "1 of 2 moves done, 1 not started" in text and "largest spread" in text
    r = Robot(monkeypatch, tmp_path / "b", drive=False, ready=False)
    assert routes(r.fleet).post(url, json={"moves": GOOD}, headers=face).status_code in (404, 405)


def test_the_route_tool(monkeypatch, bot):
    """Through the face's own fetch, to see what goes out on the wire."""
    asked = []

    class Answer:
        def __init__(self, d):
            self.d = d

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return json.dumps(self.d).encode()

    def urlopen(req, timeout):
        asked.append(req)
        return Answer(api.move_route(bot.fleet, json.loads(req.data)["moves"]))
    faked = load_face(monkeypatch, bot.fleet, bot.clk)
    src = ROOT / "faces" / "fleet_mcp.py"
    real = {"__name__": "face", "__file__": str(src)}
    exec(compile(src.read_text(encoding="utf-8"), str(src), "exec"), real)
    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(faked, "fetch", real["fetch"])
    out = faked.move_route(GOOD)
    assert out.startswith("NOT DONE: refused, nothing was sent") and "chat may ask" in out
    bot.moves.set_chat("skid4", True)
    assert faked.move_route(GOOD).startswith("Route 1 started: 2 moves")
    req = asked[0]
    assert req.full_url.endswith("/api/fleet/move/route") and req.get_method() == "POST"
    assert req.get_header("X-fleet-face") == "mcp" and req.get_header("Content-type") == "application/json"
    doc = " ".join(faked.move_route.__doc__.split())
    for words in ("MOVES THE ROBOT", "handover switch", "chat may ask", "at most", "120 s", "no heading is measured"):
        assert words in doc


@pytest.mark.parametrize("change", [{"trim_turns_s": 0.2}, {"behind_m": 1}, {"route_moves": 11}, {"route_seconds": 600}])
def test_the_new_limits_have_a_ceiling_too(tmp_path, change):
    d = json.loads((ROOT / "config" / "moves.json").read_text(encoding="utf-8")) | change
    (tmp_path / "m.json").write_text(json.dumps(d))
    with pytest.raises(MoveConfigError):
        load_limits(tmp_path / "m.json")
    assert GEO and LIM.route_moves == 10 and LIM.route_seconds == 120
