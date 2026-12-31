"""Tasks 22 and 23: the phone's browser as a heading sensor (hovernode_fleet/heading.py): the angle, the clocks, what is refused, what the recording
and the view from above say of it, that nothing goes anywhere else, and that nothing that moves the robot knows of it."""
import http.client
import importlib.util
import json
import math
import re
import shutil
import ssl
import threading
from pathlib import Path

import pytest

from hovernode_fleet import heading as ph
from hovernode_fleet.api import heading_view
from hovernode_fleet.fleet import Fleet
from hovernode_fleet.recorder import Recorder

ROOT = Path(__file__).resolve().parents[1]
SENSOR, PAGE = 64e6, -3000.0                           # ms: the sensor's clock and the page's, seen from the Pi's


class Clock:
    t = 5000.0

    def __call__(self):
        return self.t


class Phone:
    """Readings 60 times a second and ten posts a second against a Heading, in made-up time. trip: ms there and back; late: ms from reading to page."""

    def __init__(self, h, clk, run=1, trip=(8, 8), late=4.0, up=(0, 0, 1)):
        self.h, self.clk, self.run, self.trip, self.late, self.up, self.epoch, self.last, self.tick = h, clk, run, trip, late, up, 0, None, 0
        self.buf = []

    def go(self, seconds, rate=0.0, post=True, read=True):
        w = math.radians(rate)
        for _ in range(round(seconds * 60)):
            self.clk.t += 1 / 60
            self.tick += 1
            if read:
                self.buf.append([self.clk.t * 1000 + SENSOR - self.late, *(w * u for u in self.up), *self.up, None])
            if post and self.tick % 6 == 0 and self.buf:
                t0 = self.clk.t * 1000 + PAGE - self.trip[0]
                m = self.h.take({"run": self.run, "rows": self.buf, "epoch": self.epoch, "trip": self.last, "lead": PAGE - SENSOR + self.late})
                self.last, self.buf = [t0, t0 + sum(self.trip), m], []


@pytest.fixture
def phone():
    clk = Clock()
    return Phone(ph.Heading(clk), clk)


@pytest.mark.parametrize("up", [(0, 0, 1), (0, 0, -1), (0, 1, 0), (0.6, 0, 0.8)])
@pytest.mark.parametrize("rate", [36, -36])
def test_a_full_turn_is_360_however_the_phone_lies(phone, up, rate):
    phone.up = up
    phone.go(1)
    phone.go(10, rate)
    phone.go(1)
    h = phone.h.at(phone.clk.t)
    assert h["known"] and h["total"] == pytest.approx(10 * rate, abs=0.01) and h["rate"] == 0 and h["gaps"] == 0


@pytest.mark.parametrize("trip,late", [((8, 8), 4), ((30, 2), 0), ((2, 60), 10)])
def test_the_clocks_are_matched_as_well_as_it_says(phone, trip, late):
    phone.trip, phone.late = trip, late
    phone.go(2)
    phone.go(0.05, post=False, read=False)
    h = phone.h.at(phone.clk.t)
    assert h["good_to_ms"] == sum(trip) / 2
    assert abs(h["age"] - 50) <= h["good_to_ms"] + 0.01                         # `late` is what cannot be seen, and it says so


def test_one_short_trip_among_long_ones_counts_and_not_for_ever(phone):
    phone.trip = (60, 60)
    phone.go(1)
    phone.trip = (3, 3)
    phone.go(0.2)
    phone.trip = (60, 60)
    phone.go(30)
    assert phone.h.at(phone.clk.t)["good_to_ms"] == 3
    phone.go(40)
    assert phone.h.at(phone.clk.t)["good_to_ms"] == 60


def test_unknown_after_half_a_second_and_a_gap_is_counted(phone):
    assert not phone.h.at(phone.clk.t)["known"]
    phone.go(2, 30)
    phone.go(0.45, 30, read=False)
    assert phone.h.at(phone.clk.t)["known"]
    phone.go(0.1, 30, read=False)
    h = phone.h.at(phone.clk.t)
    assert not h["known"] and h["age"] > 500
    phone.go(2, 30, read=False)
    phone.go(1, 30)
    h = phone.h.at(phone.clk.t)
    assert h["known"] and h["gaps"] == 1 and h["gap_s"] == pytest.approx(2.55, abs=0.05) and h["total"] == pytest.approx(88, abs=2.5)       # not 166: lost


def test_a_wifi_that_stalls_loses_nothing(phone):
    phone.go(2, 30)
    phone.go(3, 30, post=False)
    assert not phone.h.at(phone.clk.t)["known"]
    phone.go(1, 30)
    h = phone.h.at(phone.clk.t)
    assert h["known"] and h["gaps"] == 0 and h["total"] == pytest.approx(180, abs=1)


def test_the_match_holds_when_the_phone_has_slept(phone):
    global PAGE
    phone.go(2)
    old = PAGE
    try:
        phone.go(10, post=False, read=False)
        PAGE -= 10_000                                 # the page's clock stood still for ten seconds
        phone.epoch, phone.last = 1, None
        phone.go(2)
        h = phone.h.at(phone.clk.t)
        assert h["known"] and h["age"] < 120 and h["good_to_ms"] == 8 and h["gaps"] == 1
    finally:
        PAGE = old


def test_sent_twice_counts_once_and_an_old_page_changes_nothing(phone):
    phone.go(1, 90)
    before, at = phone.h.at(phone.clk.t)["total"], phone.clk.t * 1000 + SENSOR
    phone.h.take({"run": 1, "rows": [[at - 500 + k, 0, 0, 1.5, 0, 0, 1, None] for k in range(100)]})
    phone.h.take({"run": 0, "rows": [[at + k, 0, 0, 1.5, 0, 0, 1, None] for k in range(100)]})
    assert phone.h.at(phone.clk.t)["total"] == before


def test_a_new_start_goes_on_and_is_a_gap(phone):
    phone.go(2, 45)
    again = Phone(phone.h, phone.clk, run=2)
    again.go(1, 45)
    h = phone.h.at(phone.clk.t)
    assert h["total"] == pytest.approx(135, abs=2) and h["since_start"] == pytest.approx(45, abs=2) and h["gaps"] == 1


BAD = ["x", "[]", "{}", '{"run":1,"rows":[[1,2]]}', '{"run":1,"rows":[[1,2,3,4,5,6,NaN,0]]}', '{"run":1,"rows":[[1,1e300,0,0,0,0,1,0]]}', '{"run":1,"rows":[[1' + "0" * 400 + ',0,0,0,0,0,1,0]]}',
       '{"run":1,"rows":[],"trip":[5,4,1]}', '{"run":1,"rows":[],"lead":"soon"}', '{"run":Infinity,"rows":[]}', '{"run":1,"rows":' + "[" * 5000 + "]" * 5000 + "}"]


# ---------------------------------------------------------------------------------------------- the recording and the view
def recording(tmp_path, clk):
    r = Recorder(tmp_path, clock=clk, free=lambda: 1 << 40)
    r.heading = ph.Heading(clk)
    f = Fleet([], recorder=r, clock=clk)
    f.heading = r.heading
    from hovernode_fleet.node import NodeState
    st = NodeState("AA:BB")
    st.machine, st.connected = "skid4", True
    return r, f, [st]


def test_a_recording_counts_from_its_own_beginning(tmp_path):
    clk = Clock()
    r, f, nodes = recording(tmp_path, clk)
    p = Phone(r.heading, clk)
    p.go(3, 40)                                        # 120 degrees before the recording: not its business
    name = r.start("skid4", nodes, auto=True)

    def rows(n, rate, **k):
        for _ in range(n):
            p.go(0.1, rate, **k)
            r.row("skid4", {"p": [1, 2, 3, 4]}, clk.t, 0.0)
    rows(1, 0)
    rows(20, 45)
    seen = heading_view(f)
    assert seen["known"] and seen["degrees"] == pytest.approx(90, abs=5) and seen["since"] == "the recording began"
    rows(10, 45, read=False)
    assert heading_view(f)["known"] is False and heading_view(f)["degrees"] is None
    rows(10, 0)
    r.close()
    d = [json.loads(ln) for ln in (tmp_path / name).read_text().splitlines()]
    y = [x["y"] for x in d if x.get("k") == "row"]
    assert d[0]["heading"]["known"] and d[0]["heading"]["clock_good_to_ms"] == 8 and "half the shortest" in d[0]["heading"]["clock_note"]
    assert y[0][0] == 0 and y[10][1] == 45 and 0 <= y[10][2] <= 120 and y[10][3] == 0
    lost = [x for x in y if x[0] is None]
    assert 4 <= len(lost) <= 7 and all(x[1] is None and x[2] > 500 for x in lost) and y[-1][3] == 1
    e = d[-1]["heading"]
    assert e["rows"] == 41 and e["unknown_rows"] == len(lost) and e["from_s"] == pytest.approx(0.1, abs=0.01) and e["gaps"] == 1 and e["degrees"] == y[-1][0]


def test_without_a_phone_every_row_says_unknown_and_without_the_sensor_nothing(tmp_path):
    clk = Clock()
    r, f, nodes = recording(tmp_path, clk)
    name = r.start("skid4", nodes)
    r.row("skid4", {}, clk.t, 0.0)
    r.close()
    head, row, end = [json.loads(ln) for ln in (tmp_path / name).read_text().splitlines()]
    assert row["y"] == [None, None, None, 0] and head["heading"]["known"] is False and end["heading"]["unknown_rows"] == 1 and end["heading"]["from_s"] is None
    r.heading = f.heading = None
    name = r.start("other", [n for n in nodes if not setattr(n, "machine", "other")])
    r.row("other", {}, clk.t, 0.0)
    r.close()
    assert "heading" not in (tmp_path / name).read_text() and '"y"' not in (tmp_path / name).read_text() and heading_view(f)["ok"] is False


def test_the_view_never_shows_an_old_heading(monkeypatch):
    spec = importlib.util.spec_from_file_location("sensor_view", ROOT / "bench" / "sensor_view.py")
    view = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(view)
    assert view.heading(1.0) == {"known": False}
    monkeypatch.setattr(view, "way", [10.0, {"known": True, "degrees": 90.0}])
    assert view.heading(10.9)["degrees"] == 90 and view.heading(11.1) == {"known": False}
    assert "UNKNOWN" in view.ABOVE


def test_nothing_that_moves_the_robot_knows_of_it():
    for name in ("moves", "sonar", "drive", "node", "transport", "protocol", "deadwheel"):
        text = (ROOT / "hovernode_fleet" / f"{name}.py").read_text(encoding="utf-8")
        assert not re.search(r"\.heading\b|import.*\bheading\b|heading_view", text), name


# ---------------------------------------------------------------------------------------------- the page and its server
@pytest.mark.parametrize("text,port", [('{"port": 8443}', 8443), ('{"port": null}', None), ('{"port": "8443"}', None), ('{"port": 80}', None), ('{"port": true}', None), ("{}", None), ("x", None)])
def test_its_setting(tmp_path, text, port):
    (tmp_path / "h.json").write_text(text)
    assert ph.load_port(tmp_path / "h.json") == port


def test_it_never_keeps_the_program_from_starting(tmp_path, monkeypatch):
    (tmp_path / "h.json").write_text('{"port": 8443}')
    monkeypatch.setattr(ph.subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(FileNotFoundError("no openssl")))
    f = Fleet([])
    assert ph.attach(f, tmp_path / "h.json", tmp_path / "keys") is None and f.heading is None


def test_the_pages_name_no_other_address():
    for name in ph.PAGES.values():
        text = (ph.HERE / name).read_text(encoding="utf-8")
        assert not re.search(r"(https?:|wss?:)?//[a-z0-9]|@import|\bsrc=|\bhref=|url\(", re.sub(r"(?m)(^|\s)// .*$", "", text)), name
    assert "default-src 'none'" in ph.ONLY_US and "connect-src 'self'" in ph.ONLY_US


@pytest.mark.skipif(not shutil.which("openssl"), reason="no openssl here")
def test_over_tls_with_its_own_certificate(tmp_path):
    keys = ph.certificate(tmp_path / "keys")
    assert ph.certificate(tmp_path / "keys") == keys and ROOT not in ph.KEYS.parents
    h = ph.Heading(log_file=tmp_path / "log.jsonl")
    s = ph.serve("127.0.0.1", 0, h, keys)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        c = http.client.HTTPSConnection("127.0.0.1", s.server_address[1], timeout=10, context=ssl.create_default_context(cafile=str(keys[0])))

        def ask(way, path, body=None):
            c.request(way, path, body)
            r = c.getresponse()
            return r.status, r.read(), r.headers
        code, page, head = ask("GET", "/")
        assert code == 200 and b"Start" in page and head["Content-Security-Policy"] == ph.ONLY_US and ask("GET", "/heading.py")[0] == 404
        for bad in BAD:
            assert ask("POST", "/r", bad)[0] == 400, bad[:60]
        assert json.loads(ask("GET", "/live")[1])["n"] == 0
        turn = [[1000 + 1000 * k / 60, 0, 0, math.radians(36), 0, 0, 1, None] for k in range(601)]
        code, got, _ = ask("POST", "/r", json.dumps({"run": 7, "rows": turn}))
        assert code == 200 and json.loads(got)["m"] > 0 and ask("POST", "/say", '{"say":"page hidden"}')[0] == 200
        assert json.loads(ask("GET", "/live")[1])["degrees"] == pytest.approx(360, abs=0.01)
        assert [("rows" in json.loads(ln)) for ln in (tmp_path / "log.jsonl").read_text().splitlines()] == [True, False]
    finally:
        s.shutdown()
