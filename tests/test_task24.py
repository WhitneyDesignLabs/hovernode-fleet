"""Task 24: what the phone's page shows of the program (heading.status), and that showing it never costs a reading. The page itself is tried in a
browser; here only that it can stop, that it stops by itself, and that it keeps two minutes of readings within what a post may hold."""
import http.client
import json
import re
import threading

import pytest

from hovernode_fleet import heading as ph
from hovernode_fleet.sonar import NAMES, SILENT, Sonar
from test_task22 import Clock, Phone, recording

PAGE = (ph.HERE / "heading_phone.html").read_text(encoding="utf-8")


@pytest.fixture
def rig(tmp_path):
    clk = Clock()
    r, f, nodes = recording(tmp_path, clk)
    f.sonar = Sonar(clock=clk, fitted=(0, 1, 2, 3, 5))
    return clk, r, f, nodes, Phone(r.heading, clk)


def seen(f, clk, mm):
    f.sonar.at = clk.t
    for i, v in enumerate(mm):
        f.sonar.lately[i] = [*f.sonar.lately[i], v]


def test_the_recording_its_time_and_its_turn(rig):
    clk, r, f, nodes, p = rig
    seen(f, clk, [500] * 6)
    assert ph.status(f) == {"rec": None, "known": False, "sensors": ""}
    r.start("skid4", nodes, auto=True)
    assert ph.status(f)["rec"] == {"seconds": 0.0, "degrees": None, "gaps": 0}
    p.go(1)
    r.row("skid4", {}, clk.t, 0.0)
    p.go(10, -72)
    p.go(1)
    r.row("skid4", {}, clk.t, 0.0)
    s = ph.status(f)
    assert s["known"] and s["rec"]["seconds"] == pytest.approx(12, abs=0.1) and s["rec"]["degrees"] == pytest.approx(-720, abs=0.1)       # two laps clockwise: minus
    r.stop("skid4", auto=True)
    r.close()
    assert ph.status(f)["rec"] is None


def test_the_sensors(rig):
    clk, r, f, nodes, p = rig
    assert ph.status(f)["sensors"] == "no data"
    fine = [500, 0, 500, 500, SILENT, 500]                                      # rear centre is not fitted, and nothing seen is an answer
    seen(f, clk, fine)
    seen(f, clk, fine)
    assert ph.status(f)["sensors"] == ""
    seen(f, clk, [SILENT, *fine[1:]])
    assert ph.status(f)["sensors"] == ""                                        # one missed answer is nothing yet
    seen(f, clk, [SILENT, *fine[1:]])
    assert ph.status(f)["sensors"] == f"{NAMES[0]}: no answer"
    clk.t += 0.6
    assert ph.status(f)["sensors"] == "no data"
    f.sonar = None
    assert ph.status(f)["sensors"] == "not set up"


@pytest.mark.parametrize("fails", [False, True])
def test_it_comes_with_each_answer_and_never_costs_a_reading(fails):
    h = ph.Heading()
    h.status = (lambda: 1 / 0) if fails else (lambda: {"rec": None, "known": True, "sensors": ""})
    s = ph.serve("127.0.0.1", 0, h, None)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        c = http.client.HTTPConnection("127.0.0.1", s.server_address[1], timeout=10)
        c.request("POST", "/r", json.dumps({"run": 1, "rows": [[1, 0, 0, 0, 0, 0, 1, None]]}))
        d = json.loads(c.getresponse().read())
        assert h.n == 1 and d["m"] > 0 and ("s" in d) is not fails
    finally:
        s.shutdown()


def test_the_page_can_stop_and_stops_by_itself():
    assert "let quiet=120000;" in PAGE and "lock.release()" in PAGE and "Stopped. The phone may sleep." in PAGE and "The Pi has not answered for two minutes." in PAGE


def test_two_minutes_of_readings_are_kept_and_one_post_holds_what_it_sends():
    most, once = (int(re.search(rf"\b{n}=(\d+)", PAGE).group(1)) for n in ("MOST", "ONCE"))
    longest = len("[-99999999999.99,-99.123456,-99.123456,-99.123456,-0.1234,-0.1234,-0.1234,-179.123],")
    assert most >= 125 * 60 and once * longest + 200 < ph.MOST_BYTES
    assert int(re.search(r"\bLOST=(\d+)", PAGE).group(1)) == ph.UNKNOWN_MS


def test_a_line_in_the_list_of_runs(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("runs", ph.HERE.parent / "bench" / "runs.py")
    runs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runs)
    rows = [{"k": "row", "m": 10 + n / 10, "p": [-328 * n, 328 * n, -328 * n, 656 * n], "c": [1500] * 6 + [1500, 1000], "sn": 100 + n,
             "s": [600, 0, 300 if n == 5 else 900, 700, -1, 800], "y": [None if n == 3 else -100.0 * n, 0.0, 90, 0]} for n in range(11)]
    lines = [{"k": "header", "heading": {"source": "phone"}}, *rows, {"k": "end", "lost": 0, "heading": {"gaps": 0}}]
    (tmp_path / "a.jsonl").write_text("\n".join(map(json.dumps, lines)))
    f = runs.facts(tmp_path / "a.jsonl")
    assert (f["seconds"], f["rows"], f["direction"], f["degrees"], f["speed_range"]) == (1.0, 11, "cw", -1000.0, ["MIDDLE"])
    assert f["heading_unknown_rows"] == 1 and f["sonar_no_answer_rows"] == 0 and f["sonar_lines_missing"] == 0 and f["sonar_false_short_share"] == round(1 / 9, 3)
    assert f["forward_m"] == {"LF": 5.0, "RF": 5.0, "LR": 5.0, "RR": 10.0} and "heading unknown in 1 of 11" in runs.words(f)
    runs.enter(tmp_path, f)
    runs.enter(tmp_path, f | {"said": "smooth"})
    runs.enter(tmp_path, f | {"file": "b.jsonl"})
    assert [(x["file"], x.get("said")) for x in map(json.loads, (tmp_path / "runs.jsonl").read_text().splitlines())] == [("a.jsonl", "smooth"), ("b.jsonl", None)]
