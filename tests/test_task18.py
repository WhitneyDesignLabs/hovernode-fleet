"""Task 18: a thing too close to a sensor is not "nothing there"; the decided distances wait with the rule off; the finer recording. Stand-ins only."""
import json

import pytest

from hovernode_fleet import node, sonar
from hovernode_fleet.protocol import ALLOWED_LINES, RefusedLine, build_line
from hovernode_fleet.recorder import Recorder, load_rows

from test_task12 import POS, ROOT, Robot
from test_task15 import closed

# what the first real sensor said on 29 Dec 2026 while Scott moved a book up to it (every third reading), and then held it there
BOOK = [206, 203, 190, 187, 184, 167, 161, 158, 144, 137, 134, 124, 120, 107, 104, 97, 90, 87, 80, 71, 74, 64, 58, 55, 45, 42, 35, 26, 20, 16, 23, 32]
HELD = [0, 0, 42, 0, 0, 0, 48, 48, 61, 0, 0, 0, 1095, 1525, 788, 1227, 501, 1055, 1627, 763, 0, 0, 0, 0]


def fed(values, i=0):
    s, out = sonar.Sonar(clock=lambda: 0), []
    for n, v in enumerate(values):
        mm = [0] * 6
        mm[i] = v
        s.line(sonar.make_line(n, mm), n * 0.105)
        out.append(s.nearest("front", n * 0.105)[1])
    return s, out


def test_the_book_that_came_too_close_stays_an_obstacle():
    s, out = fed(BOOK + HELD)
    assert out[0] is None and all(abs(a - b) <= 20 for a, b in zip(out[1:len(BOOK)], BOOK[1:])) and all(v is not None and v < sonar.NEAR_MM for v in out[len(BOOK):])
    s, out = fed(BOOK + HELD + [420, 430, 425])          # it was taken away: three readings that agree
    assert out[-1] == 420 and not any(s.close)


@pytest.mark.parametrize("values", [[0, 0, 51, 0, 0], [900, 890, 0, 0], [400, 51, 400, 0], [200, 180, 0, 0]])
def test_an_open_room_and_a_single_odd_reading_are_not_too_close(values):
    s, out = fed(values)
    assert not any(s.close) and sonar.TOO_CLOSE_MM not in out


def test_the_words_say_what_is_not_watched_and_what_waits():
    both = ((0.3, 300.0), (0.5, 400.0))
    assert "OFF" in sonar.rule_words((), both) and "30 cm up to 0.3" in sonar.rule_words((), both) and "40 cm up to 0.5" in sonar.rule_words((), both)
    assert "turns will NOT be watched" in sonar.rule_words((), both)
    assert "Turns are NOT watched" in sonar.rule_words(both, both)
    g = sonar.Guard(sonar.Sonar(), None, "skid4", both)
    assert [g.distance(v) for v in (0.2, 0.3, 0.31, 0.5)] == [300, 300, 400, 400]


# ================================================================================================= the finer recording
@pytest.mark.parametrize("text,hz", [('{"rows_a_second": 10}', 10), ('{"rows_a_second": null}', 0), ('{"rows_a_second": 20}', 0), ('{"rows_a_second": true}', 0),
                                     ('{"rows_a_second": "10"}', 0), ("{}", 0), ("[]", 0), ("{", 0)])
def test_its_setting(tmp_path, text, hz):
    (tmp_path / "r.json").write_text(text)
    assert load_rows(tmp_path / "r.json") == hz


def test_it_is_off_in_the_repo_and_the_question_is_not_among_the_reads():
    assert load_rows(ROOT / "config" / "recording.json") == 0
    assert "s" not in ALLOWED_LINES and build_line("s", asking=True).data == b"s\n"
    for kw in ({}, {"configure": True}, {"drive_limit": 0.5}):
        with pytest.raises(RefusedLine):
            build_line("s", **kw)


def recorded(monkeypatch, tmp_path, hz, seconds=4.0, then=None):
    rec = Recorder(tmp_path / "rec", "test", free=lambda: 10**12)
    r = Robot(monkeypatch, tmp_path, iface=10, record=rec)
    r.fleet.rows_hz = hz
    asked = {p: [] for p in POS}
    for p in POS:
        def write(line, p=p, real=r.link(p).t.write):
            if line.text == "s":
                asked[p].append(r.clk.t)
            return real(line)
        r.link(p).t.write = write
    r.fleet.record_start("skid4")
    if then:
        then(r)
    for _ in range(round(seconds * 10)):
        r.run(0.1)
        r.fleet.row_once(r.clk.t, 0.0)
    r.fleet.record_stop("skid4")
    closed(rec)
    rows = [d for ln in next((tmp_path / "rec").glob("*.jsonl")).read_text(encoding="utf-8").splitlines() if (d := json.loads(ln)).get("k") == "row"]
    return r, asked, rows


def test_ten_rows_a_second_while_the_sticks_drive(monkeypatch, tmp_path):
    def sticks(r):
        r.tx(auto=False)
        r.run(1)
        for s in r.sds.values():
            s.tx_throttle = 0.4
    r, asked, rows = recorded(monkeypatch, tmp_path, 10, then=sticks)
    assert len(rows) == 40
    for p in POS:
        gaps = [b - a for a, b in zip(asked[p], asked[p][1:])]
        assert 9 <= len(gaps) / sum(gaps) <= 10.05 and min(gaps) >= 0.045, p
    for d in rows[5:]:
        assert max(d["a"]) <= 160 and len(d["c"]) == 8 and d["s"] is None and None not in d["p"] + d["u"]
    assert all(st.unknown == 0 or st.echoes == 0 for st in r.fleet.nodes.values())
    r.run(2)
    assert all(asked[p][-1] < r.clk.t - 1.9 for p in POS)            # the recording is over: nothing is asked any more


def test_off_it_asks_nothing_and_writes_no_rows(monkeypatch, tmp_path):
    r, asked, rows = recorded(monkeypatch, tmp_path, 0, 2)
    assert rows == [] and not any(asked.values())


def test_nothing_is_asked_while_the_pi_drives(monkeypatch, tmp_path):
    r, asked, rows = recorded(monkeypatch, tmp_path, 10, 2, then=lambda r: r.go("straight", 1.0, 0.3))
    assert r.moves.running and not any(asked.values()) and rows[-1]["p"] != rows[5]["p"] and max(rows[-1]["a"]) <= 100


def test_a_node_that_does_not_know_the_question_is_left_alone(monkeypatch, tmp_path):
    def deaf(r):
        for s in r.sds.values():
            real = s.command
            s.command = lambda c, s=s, real=real: s._emit("# ? s ?") if c == "s" else real(c)
    r, asked, rows = recorded(monkeypatch, tmp_path, 10, 12, then=deaf)
    assert all(2 <= len(asked[p]) <= 4 and min(b - a for a, b in zip(asked[p], asked[p][1:])) >= node.ASK_REST_S - 0.2 for p in POS)
