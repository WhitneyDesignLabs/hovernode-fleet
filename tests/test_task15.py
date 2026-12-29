"""Task 15: pivots as Scott drives them, the end of a move that stands still near its target, every drive recorded by itself, the chips' stop
lists in the event record, and the node's own word on its drive. Stand-ins only; no real node is in these tests."""
import json
import statistics
import time

import pytest

from hovernode_fleet import pipower, report
from hovernode_fleet.drive import DriveConfigError, DriveRefused, load_config
from hovernode_fleet.recorder import Recorder
from hovernode_fleet.standin.floor import LF_28_DEC, WHEELS, Floor
from hovernode_fleet.words import drive_reason, facts

from test_task12 import CHIPS, GEO, LIM, POS, ROOT, Robot

# Scott's clean quarter turns by radio, 29 Dec 2026, recording skid4_2026-12-29_08-53-08: mm per wheel, LF LR RF RR (as counted with 0.508 m a wheel turn)
DEMO = {90: [(350, 622, 524, 482), (370, 638, 587, 480), (415, 680, 626, 477)],
        -90: [(426, 471, 424, 468), (395, 439, 431, 462), (412, 471, 392, 437), (362, 445, 371, 458)]}
ORDER = ("LF", "LR", "RF", "RR")


def on_the_floor(monkeypatch, tmp_path, lf_deg=100.0, **kw):
    r = Robot(monkeypatch, tmp_path, iface=10)
    r.tx(range_us=1500)
    r.run(3)
    return r, Floor(r.sds, lf_deg=lf_deg, **kw)


# ===================================================================================================== the pivot
def test_the_machine_file_says_what_his_turns_say():
    """The mean of LF and RR in all his clean quarter turns, against what the file asks for one."""
    each = [(t[0] + t[3]) / 2 for ts in DEMO.values() for t in ts]
    assert statistics.mean(each) == pytest.approx(GEO.pivot_travel_m(90) * 1000, rel=0.02) and max(each) - min(each) < 45


@pytest.mark.parametrize("amount", [90, -90])
def test_on_the_stand_in_floor_a_pivot_goes_as_his_do(monkeypatch, tmp_path, amount):
    r, _ = on_the_floor(monkeypatch, tmp_path)
    r.go("pivot", amount, 0.5)
    d = r.ended()
    assert d["why"] == "done" and 2 < d["seconds"] < 4.5 and d["angle_deg"] == pytest.approx(amount, abs=2)
    for i, p in enumerate(ORDER):
        assert abs(d["wheels"][p]["did_m"]) * 1000 == pytest.approx(statistics.mean(t[i] for t in DEMO[amount]), abs=70), p


def test_all_four_are_told_the_same_speed_up_on_and_down_and_never_a_crawl(monkeypatch, tmp_path):
    r, _ = on_the_floor(monkeypatch, tmp_path)
    t0 = r.clk.t
    r.go("pivot", 180, 0.5)
    r.ended()
    told = {p: [(t - t0, abs(float(c[2:]))) for t, c in r.link(p).sent if t >= t0 and c[0] == "v" and float(c[2:])] for p in POS}
    for p, vs in told.items():
        v = [x for _, x in vs]
        assert min(v) >= LIM.pivot_end_turns_s and max(v) == 0.5 and vs[[x >= 0.5 for x in v].index(True)][0] < 1.2
        top = v.index(0.5)
        assert v[:top] == sorted(v[:top]) and v[-1] < 0.3
    rows = r.moves.traces["skid4"][-1]["wheels"]
    assert max(abs(a[3] - b[3]) for a, b in zip(rows["LF"], rows["LR"])) < 0.05        # LF stands, LR turns: the same word to both


def test_while_lf_stands_the_others_go_on_and_that_is_no_failure(monkeypatch, tmp_path):
    r, floor = on_the_floor(monkeypatch, tmp_path)
    r.go("pivot", 90, 0.5)
    floor.stuck = {"LF"}
    r.run(1.6)
    assert r.moves.running and abs(r.sds["LR"].v) > 0.3 and r.sds["LF"].v == 0
    floor.stuck = set()
    d = r.ended()
    assert d["why"] == "done" and d["angle_deg"] == pytest.approx(90, abs=3) and d["spread_m"] > 0.2


@pytest.mark.parametrize("speed,why", [(0.67, "above the limit of 0.66"), (0.19, "under the smallest of 0.2"), (0.5, None), (0.66, None)])
def test_the_pivots_own_limits(monkeypatch, tmp_path, speed, why):
    r, _ = on_the_floor(monkeypatch, tmp_path)
    if why:
        with pytest.raises(DriveRefused, match=why):
            r.go("pivot", 90, speed)
    else:
        r.go("pivot", 90, speed)
        assert r.ended()["why"] == "done" and max(abs(float(c[2:])) for p in POS for c in r.sent(p) if c[0] == "v") == speed
    with pytest.raises(DriveRefused, match="above the limit of 0.5 turns/s for a straight move"):
        r.go("straight", 0.5, 0.6)


def test_the_range_switch_still_caps_a_pivot(monkeypatch, tmp_path):
    r = Robot(monkeypatch, tmp_path, iface=10, settings={"range_lo": "0.2"})
    r.tx(range_us=1000)                              # LOW: 0.4 turns/s here
    r.run(3)
    with pytest.raises(DriveRefused, match="choose a higher range"):
        r.go("pivot", 90, 0.5)


def test_one_wheel_alone_keeps_its_lower_limit(monkeypatch, tmp_path):
    r, _ = on_the_floor(monkeypatch, tmp_path)
    assert r.fleet.drive_limit(CHIPS["LF"]) == 0.5 and r.fleet.drive_limit(CHIPS["LF"], "pivot") == 0.66
    with pytest.raises(DriveRefused):
        r.link("LF").drive_start(0.6, "page")


@pytest.mark.parametrize("v", [0, -1, "1", None, True, 3.5])
def test_a_bad_pivot_limit_is_refused(tmp_path, v):
    d = json.loads((ROOT / "config" / "drive.json").read_text(encoding="utf-8")) | {"pivot_limit_turns_s": v}
    (tmp_path / "d.json").write_text(json.dumps(d))
    with pytest.raises(DriveConfigError):
        load_config(tmp_path / "d.json")


def test_a_pivot_never_says_an_error_of_one_wheel(monkeypatch, tmp_path):
    r, _ = on_the_floor(monkeypatch, tmp_path)
    r.go("pivot", 90, 0.5)
    r.ended()
    text = r.said("move 1:")[-1]
    assert "error" not in text and "by LF and RR" in text and "LF and RR 0.4" in text and "true heading not measured" in text


# ================================================================================================ the end of a move
def test_the_floor_is_as_hard_as_the_slow_pivots_of_29_december(monkeypatch, tmp_path):
    """08:05 that day, with LF's gains of then: 7.1 to 8.0 s for a quarter turn at 0.2 turns/s, wheels standing up to 1.7 s, push up to 10 %."""
    r, _ = on_the_floor(monkeypatch, tmp_path, wheels=WHEELS | {"LF": (*LF_28_DEC, *WHEELS["LF"][4:])})
    r.go("pivot", 90, 0.2)
    r.ended(within=20)
    rows = r.moves.traces["skid4"][-1]["wheels"]["LF"]
    still = best = 0.0
    for a, b in zip(rows, rows[1:]):
        still = still + b[0] - a[0] if b[1] == a[1] and b[3] else 0.0
        best = max(best, still)
    assert best > 1.0 and 8 < max(x[4] or 0 for x in rows) < 13


def test_standing_still_close_to_the_target_is_the_end_and_what_is_missing_is_said(monkeypatch, tmp_path):
    r, floor = on_the_floor(monkeypatch, tmp_path)
    r.go("straight", 0.5, 0.2)
    mv = r.moves.running["skid4"]
    assert r.run(20, until=lambda: mv.metres_of(mv.left()) < 0.022)
    floor.stuck = set(POS)
    t0 = r.clk.t
    d = r.ended()
    assert d["why"] == "done" and 0.4 < mv.zero_at - t0 < 0.9 and 0.01 < d["short_m"] < 0.025 and not any(r.st(p).dead for p in POS)
    assert "It stood still" in r.said("move 1:")[-1] and "mm before the end" in r.said("move 1:")[-1]


def test_standing_still_further_away_is_not_done(monkeypatch, tmp_path):
    r, floor = on_the_floor(monkeypatch, tmp_path)
    r.go("straight", 0.5, 0.2)
    mv = r.moves.running["skid4"]
    assert r.run(20, until=lambda: mv.metres_of(mv.left()) < 0.06)
    floor.stuck = set(POS)
    d = r.ended()
    assert d["why"] != "done" and d["short_m"] is None and "made no way" in d["why"]


def test_a_short_move_that_never_began_is_not_near_its_end(monkeypatch, tmp_path):
    r, floor = on_the_floor(monkeypatch, tmp_path)
    floor.stuck = set(POS)
    r.go("straight", 0.03, 0.2)
    assert r.ended()["why"] != "done"


# ============================================================================================ recorded by itself
def recorded(monkeypatch, tmp_path, **kw):
    r = Robot(monkeypatch, tmp_path, iface=10, ready=False, record=Recorder(tmp_path / "rec", "test", free=kw.pop("free", lambda: 10**12)))
    r.run(5)
    return r


def closed(rec):
    t = time.time() + 5
    while rec.autos and time.time() < t:
        time.sleep(0.01)
    assert not rec.autos


def look(r, seconds):
    for _ in range(int(seconds * 10)):
        r.run(0.1)
        r.fleet.auto_record(r.clk.t)


def test_every_drive_is_recorded_from_enable_on_to_enable_off(monkeypatch, tmp_path):
    r = recorded(monkeypatch, tmp_path)
    rec = r.fleet.recorder
    r.tx(enable=False)
    r.run(3)
    look(r, 6)
    assert not rec.autos and not rec.items()
    r.tx(enable=True)
    look(r, 6)
    (a,) = rec.autos.values()
    assert a.path.name.startswith("skid4_") and a.path.name.endswith("_auto.jsonl") and rec.view("skid4") is None
    manual = r.fleet.record_start("skid4")                       # the button works beside it
    look(r, 2)
    r.fleet.record_stop("skid4")
    r.tx(enable=False)
    look(r, 8)
    closed(rec)
    s = rec.summary(a.path.name)
    assert s["header"]["auto"] is True and s["why"] == "enable went off" and set(s["nodes"]) == set(POS)
    assert not manual.endswith("_auto.jsonl") and len(rec.items()) == 2
    rows = [json.loads(ln) for ln in open(a.path, encoding="utf-8")]
    assert any(" en=0 " in d.get("l", "") for d in rows[-40:])           # its end is in it
    time.sleep(1.1)                                               # the names go by the real second, and this test's clock runs faster
    r.tx(enable=True)
    look(r, 6)
    assert rec.autos                                              # the next one


def test_no_room_is_said_once_and_does_not_disturb(monkeypatch, tmp_path):
    r = recorded(monkeypatch, tmp_path, free=lambda: 1000)
    r.tx(enable=True)
    look(r, 8)
    assert not r.fleet.recorder.autos and len(r.said("THIS DRIVE IS NOT RECORDED")) == 1


# ================================================================================ the chips' own words in the record
def test_the_stop_list_goes_into_the_event_record_at_every_attach_and_only_then(monkeypatch, tmp_path):
    r = Robot(monkeypatch, tmp_path, iface=10)

    def told():
        return [e for e in map(json.loads, open(tmp_path / "events.jsonl", encoding="utf-8")) if "at this attach the chip's stop list says" in e["text"]]
    assert sorted(e["position"] for e in told()) == sorted(POS)
    r.tx(enable=False)
    r.run(5)
    assert len(told()) == 4 and r.st("LF").stop_list
    link, gone = r.link("LF"), r.found.pop("LF")
    link.close()
    link.dead = True
    r.fleet.scan_once()
    r.found["LF"] = gone
    r.fleet.scan_once()
    assert r.link("LF") is not link
    r.run(5)
    new = told()[4:]
    assert [e["position"] for e in new] == ["LF"] and new[0]["text"].count("code=") == len(r.st("LF").stop_list) > 0


def test_why_a_wheel_is_not_armed_is_always_shown(monkeypatch, tmp_path):
    r = Robot(monkeypatch, tmp_path, iface=10)
    n = next(d for d in r.fleet.snapshot() if d["position"] == "LF")
    assert "node says" in facts(n, 0)
    n |= {"en": True, "arm": False, "mode": "ibus", "drive_says": (0.0, "not armed: throttle not at neutral")}
    assert drive_reason(n)[0].startswith("not armed: throttle not at neutral (") and drive_reason(n)[1]
    assert "throttle not at neutral" in report.fleet_status([n], 0.0, False)
    assert drive_reason(n | {"arm": True, "drive_says": (0.0, "armed")})[1] is False
    assert drive_reason(n | {"arm": True})[0].startswith("armed now; before that: not armed")
    from hovernode_fleet.protocol import Parser
    st = r.st("LF")
    st.apply(Parser().parse("# drive: not armed: waiting for the wheel to be still (reads -0.33 turns/s) | 1 s with enable on | t=6841201 ms"), 1.0, 5.0)
    assert st.drive_says == (5.0, "not armed: waiting for the wheel to be still (reads -0.33 turns/s) | 1 s with enable on")


# ================================================================================================ the packs stay in
def test_the_time_on_the_packs(tmp_path):
    (tmp_path / "up").write_text("7384.12 20000.5\n")
    assert pipower.uptime_s(tmp_path / "up") == 7384.12 and pipower.uptime_s(tmp_path / "none") is None
    assert "for 2 h 03 min" in pipower.uptime_words(7384.12) and "for 59 min" in pipower.uptime_words(3590) and "for 1 d 1 h" in pipower.uptime_words(90100)
    assert "stay in" in pipower.WARNING and "stay in, also between tests" in (ROOT / "deploy" / "README.md").read_text(encoding="utf-8")
