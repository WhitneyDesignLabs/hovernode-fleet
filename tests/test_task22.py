"""Task 22: the phone's browser as a heading sensor (bench/phone_heading): the angle, what is refused, and that nothing goes anywhere else."""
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

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("phone_heading", ROOT / "bench" / "phone_heading" / "server.py")
ph = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ph)


def turn(seconds=10.0, degrees=360.0, up=(0, 0, 1), t0=1000.0, hz=60):
    w = math.radians(degrees) / seconds
    return [[t0 + 1000 * k / hz, *(w * u for u in up), *up, None] for k in range(int(seconds * hz) + 1)]


def test_a_full_turn_is_360_however_the_phone_lies():
    for up in ((0, 0, 1), (0, 0, -1), (0, 1, 0), (0.6, 0, 0.8)):
        for d in (360, -360):
            t = ph.Turn(1)
            t.add(turn(degrees=d, up=up), 5.0)
            assert t.degrees == pytest.approx(d, abs=0.01) and t.live(5.5)["rate"] == pytest.approx(60, abs=1) and t.live(5.5)["age"] == 0.5


def test_a_gap_is_counted_and_nothing_is_made_up_for_it():
    t = ph.Turn(1)
    rows = turn()
    t.add(rows[:200], 1.0)
    t.add(rows[100:200], 1.1)                         # the same once more: an answer got lost
    t.add(rows[400:], 2.0)
    assert t.gaps == 1 and t.gap_s == pytest.approx(201 / 60, abs=0.01) and t.degrees == pytest.approx(360 * 399 / 600, abs=0.7)


def test_a_new_start_begins_at_zero_and_an_old_one_changes_nothing():
    b = ph.Book()
    b.rows({"run": 5, "rows": turn()})
    b.rows({"run": 6, "rows": turn(1, 10)})
    b.rows({"run": 5, "rows": turn(t0=90000)})
    assert b.live()["degrees"] == pytest.approx(10, abs=0.01)


def test_the_pages_name_no_other_address():
    for name in ph.PAGES.values():
        text = (ph.HERE / name).read_text(encoding="utf-8")
        assert not re.search(r"(https?:|wss?:)?//[a-z0-9]|@import|\bsrc=|\bhref=|url\(", re.sub(r"(?m)(^|\s)// .*$", "", text)), name
    assert "default-src 'none'" in ph.ONLY_US and "connect-src 'self'" in ph.ONLY_US


@pytest.mark.skipif(not shutil.which("openssl"), reason="no openssl here")
def test_over_tls_with_its_own_certificate(tmp_path):
    keys = ph.certificate("127.0.0.1", tmp_path / "keys")
    book = ph.Book(tmp_path / "log.jsonl")
    s = ph.serve("127.0.0.1", 0, book, keys)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        c = http.client.HTTPSConnection("127.0.0.1", s.server_address[1], timeout=10, context=ssl.create_default_context(cafile=str(keys[0])))

        def ask(way, path, body=None):
            c.request(way, path, body)
            r = c.getresponse()
            return r.status, r.read(), r.headers
        code, page, head = ask("GET", "/")
        assert code == 200 and b"Start" in page and head["Content-Security-Policy"] == ph.ONLY_US and ask("GET", "/server.py")[0] == 404
        assert json.loads(ask("GET", "/live")[1]) == {"age": None}
        for bad in ("x", "[]", "{}", '{"run":1,"rows":[[1,2]]}', '{"run":1,"rows":[[1,2,3,4,5,6,NaN,0]]}'):
            assert ask("POST", "/r", bad)[0] == 400
        assert ask("POST", "/r", json.dumps({"run": 7, "rows": turn()}))[0] == 200 and ask("POST", "/say", '{"say":"page hidden"}')[0] == 200
        assert json.loads(ask("GET", "/live")[1])["degrees"] == pytest.approx(360, abs=0.01)
        assert [("rows" in json.loads(ln)) for ln in (tmp_path / "log.jsonl").read_text().splitlines()] == [True, False]
    finally:
        s.shutdown()
