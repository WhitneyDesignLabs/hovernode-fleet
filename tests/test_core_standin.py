"""The core against stand-ins: reading (A3), writing (A4), node state (A5), the password (A6), layout (A7),
and nodes coming and going (A2). Every misbehaviour of the stand-in is exercised."""
import time
import pytest

from hovernode_fleet.fleet import Fleet, Found
from hovernode_fleet.layout import Layout, place
from hovernode_fleet.node import NodeLink, NodeState
from hovernode_fleet.protocol import ALLOWED_LINES
from hovernode_fleet.standin import InProcessTransport, StandIn

PW = "Zq7xk2Lm9pQr"


class Clock:
    def __init__(self, t=100.0):
        self.t = t

    def __call__(self):
        return self.t


def make(clock, **kw):
    kw.setdefault("machine", "skid4")
    kw.setdefault("position", "LF")
    kw.setdefault("script", "skid4")
    sd = StandIn("FF:FF:00:00:00:01", clock=clock, **kw)
    sd.poll(clock.t)                     # boot lines go out before anyone listens
    st = NodeState(chip=sd.chip, standin=True)
    events = []
    link = NodeLink(InProcessTransport(sd, clock=clock, wait_s=0), st, clock=clock,
                    on_event=lambda c, t: events.append(t))
    link.open()
    return sd, st, link, events


def run(clock, link, seconds, step=0.01):
    for _ in range(int(round(seconds / step))):
        clock.t += step
        link.service()


# ------------------------------------------------------------------------------------------- A3 reading
def test_first_partial_line_discarded_after_open():
    clk = Clock()
    sd, st, link, _ = make(clk, start_mid_line=True)     # make() opens: the stand-in begins with a line's tail
    run(clk, link, 3)
    assert link.splitter.discarded > 0
    assert st.dropped == 0 and st.by_kind.get("(unrecognised)", 0) == 0


def test_lines_parsed_and_counted():
    clk = Clock()
    sd, st, link, _ = make(clk)
    run(clk, link, 12)
    assert st.by_kind["R"] > 5 and st.by_kind["L"] > 100
    assert st.dropped == 0
    assert st.lines == sum(st.by_kind.values())


def test_torn_lines_counted_and_dropped():
    clk = Clock()
    sd, st, link, events = make(clk, tear_every=7)
    run(clk, link, 12)
    assert st.dropped > 10
    assert any("did not match its whole pattern" in e for e in events)
    # nothing torn was used: every recent text matched a whole pattern
    from hovernode_fleet.protocol import Parser
    assert all(Parser().parse(t).kind in ("R", "L", "C", "id", "cfg", "boot") for _, t in st.recent)


def test_other_lines_counted_not_parsed():
    clk = Clock()
    sd, st, link, _ = make(clk)
    run(clk, link, 1)
    sd.command("bogus")                                  # the stand-in answers "# ? bogus"
    sd.command("x")                                      # "# stop (x)"
    run(clk, link, 0.5)
    assert st.by_kind.get("# ?") == 1 and st.by_kind.get("# stop") == 1
    assert st.unknown >= 2


# ------------------------------------------------------------------------------------------- A4 writing
def test_only_the_closed_list_is_ever_sent():
    clk = Clock()
    sd, st, link, _ = make(clk, tear_every=5)
    run(clk, link, 5)
    sd.restart()
    run(clk, link, 5)
    sd.go_silent(4)
    run(clk, link, 8)
    assert link.sent, "it should have asked for identity"
    assert all(text in ALLOWED_LINES for _, text in link.sent)


def test_link_cannot_send_a_motion_command():
    clk = Clock()
    sd, st, link, _ = make(clk)
    from hovernode_fleet.protocol import RefusedLine
    for bad in ("k", "v 0.5", "", "x", "cfg get wifi_pass", "wifi on", "cfg export"):
        with pytest.raises(RefusedLine):
            link.send(bad)


# ------------------------------------------------------------------------------------------- A5 state
def test_identity_and_cpr_at_attach():
    clk = Clock()
    sd, st, link, _ = make(clk)
    run(clk, link, 2.0)                  # Task 7: nothing is sent until a whole known line has come
    from hovernode_fleet.node import ATTACH_READS
    assert [t for _, t in link.sent] == list(ATTACH_READS)     # one at a time, id first, then the settings
    assert st.id_chip == "FF:FF:00:00:00:01" and st.fw == "v2.12b-t91" and st.iface == 5 and st.iface_ok
    assert st.unlock is False
    assert st.machine == "skid4" and st.position == "LF" and st.fwd_dir == "F" and st.cpr == 328
    assert st.cfg["ibus_thr"] == 2 and st.cfg["ibus_steer"] == 1 and st.cfg["ibus_enable"] == 5
    assert st.cfg["speed_max"] == 1.0 and st.cfg["range_lo"] == 0.33 and st.cfg["unlock"] is False
    assert not st.chip_mismatch
    n = len(link.sent)
    run(clk, link, 10)
    assert len(link.sent) == n, "no more asking once answered"


def test_speed_from_L_then_from_R_and_machine_sign():
    clk = Clock()
    sd, st, link, _ = make(clk)              # LF, fwd_dir F: forward is negative on the wire
    run(clk, link, 8)                        # script: 3 s stop, then forward at 0.5
    sp = st.speed(clk.t)
    assert sp["source"] == "L"
    assert sp["wire"] < -0.4 and sp["machine"] > 0.4        # forward
    assert sp["target_machine"] == pytest.approx(0.5, abs=0.01)
    sd.go_silent(30)                          # no L lines: after 1 s, speed comes from the last R tps=
    run(clk, link, 1.5)
    sp = st.speed(clk.t)
    assert sp["source"] == "R" and sp["machine"] > 0.4
    assert sp["target_machine"] == pytest.approx(0.5, abs=0.01)   # version 5: the target from R's vt=


def test_reverse_and_right_side_signs():
    clk = Clock()
    sd = StandIn("FF:FF:00:00:00:02", machine="skid4", position="RF", side="right", fwd_dir="R", script="skid4")
    sd.poll(clk.t)
    st = NodeState(chip=sd.chip, standin=True)
    link = NodeLink(InProcessTransport(sd, clock=clk, wait_s=0), st, clock=clk)
    link.open()
    run(clk, link, 8)
    sp = st.speed(clk.t)
    assert sp["wire"] > 0.4 and sp["machine"] > 0.4            # fwd_dir R: forward is positive on the wire
    run(clk, link, 9)                                           # reverse phase (12..18 s)
    sp = st.speed(clk.t)
    assert sp["machine"] < -0.2


def test_r_fields():
    clk = Clock()
    sd, st, link, _ = make(clk)
    run(clk, link, 8)
    assert st.mode == "ibus" and st.cap == 13.0 and st.brake is False and st.flt == 0 and st.sim is False
    assert st.boot == 1 and st.ms > 5000 and st.rst == "POWERON" and st.duty > 0


def test_r_rate_follows_the_wheel_at_once():
    # Contract section 5: 2 s idle, 500 ms while a loop runs. Moving must not wait out the idle interval.
    clk = Clock()
    sd = StandIn("FF:FF:00:00:00:01", side="left", fwd_dir="F", script="skid4")
    lines = []
    t = 0.0
    while t < 9.0:
        t += 0.005
        lines += [l for l in sd.poll(t).decode().splitlines() if l.startswith("R ")]
    ms = [int(l.split()[1][3:]) for l in lines]
    moving = [m for m, l in zip(ms, lines) if "duty=0.0" not in l]
    assert moving and moving[0] <= 3000 + 600          # the wheel starts at 3 s: an R with duty within ~0.5 s
    gaps = [b - a for a, b in zip(ms, ms[1:]) if a >= 4000]
    assert max(gaps) <= 500


def test_restart_marked_and_identity_asked_again():
    clk = Clock()
    sd, st, link, events = make(clk)
    run(clk, link, 5)
    asked = sum(1 for _, t in link.sent if t == "id")
    sd.restart()
    run(clk, link, 3)
    assert st.restarts == 1 and st.boot == 2 and st.restarted_recently(clk.t)
    assert any(e.startswith("restarted: ") and "boot 2" in e for e in events)
    assert sum(1 for _, t in link.sent if t == "id") == asked + 1
    run(clk, link, 31)
    assert not st.restarted_recently(clk.t)


def test_ms_going_back_is_a_restart():
    clk = Clock()
    sd, st, link, _ = make(clk)
    run(clk, link, 5)
    # a restart whose boot lines were lost (boot= the same, ms from 0): ms backwards alone must be caught
    sd.restart()
    sd.boot -= 1
    sd.out.clear()
    run(clk, link, 3)
    assert st.restarts == 1 and "ms went back" in st.restart_why


def test_stale_after_five_seconds_of_silence():
    clk = Clock()
    sd, st, link, _ = make(clk)
    run(clk, link, 4)
    assert not st.stale(clk.t)
    sd.go_silent(8)                # under the 10 s dead-link rule (tests/test_task07.py)
    run(clk, link, 4.5)            # an idle R line can come one 2 s period late: 4 s gaps are normal
    assert not st.stale(clk.t)
    run(clk, link, 1.0)
    assert st.stale(clk.t)
    run(clk, link, 8)
    assert not st.stale(clk.t)


def test_stop_codes_from_x():
    clk = Clock()
    sd, st, link, _ = make(clk)
    run(clk, link, 6)                      # moving forward
    sd.command("x")
    run(clk, link, 1)
    from hovernode_fleet.protocol import stop_words
    assert st.stop == 1 and st.stops == 1 and stop_words(st.stop) == "x or an empty line on USB"


def test_chip_mismatch_flagged():
    clk = Clock()
    sd = StandIn("FF:FF:00:00:00:09", script="idle")
    sd.poll(clk.t)
    st = NodeState(chip="FF:FF:00:00:00:08", standin=True)    # the port said one thing, the node another
    link = NodeLink(InProcessTransport(sd, clock=clk, wait_s=0), st, clock=clk)
    link.open()
    run(clk, link, 1)
    assert st.chip_mismatch


# ------------------------------------------------------------------------------------------- A6 the password
def test_password_never_stored_or_reported():
    clk = Clock()
    sd, st, link, events = make(clk)
    run(clk, link, 2)
    sd.out.append(f"# wifi on (button): SETUP MODE, access point HoverNode-0001, WPA2 password {PW}, page "
                  f"http://192.168.4.1/ | motion refused while on; off after 300 s with no page activity\n")
    sd.out.append(f"# cfg wifi_pass={PW}\n")
    sd.out.append("# cfg export begin /settings.json 1074 bytes (the file as saved; it holds the setup password)\n")
    sd.out.append(f'{{"name":"node","wifi_pass":"{PW}"}}\n# cfg export end\n')
    sd.out.append(f"# wifi oSETUP MODE, access point HoverNode-0001, {PW}, page\n")   # a torn copy
    sd.out.append(f"{PW}, page http://192.168.4.1/\n")
    run(clk, link, 1)
    everything = repr(st.__dict__) + repr(events) + repr(link.sent)
    assert PW not in everything
    assert st.secret >= 5 and st.setup_mode is True


# ------------------------------------------------------------------------------------------- A7 layout
def test_layout_and_unplaced():
    lay = Layout.load("machines/skid4.json")
    assert lay.cells["LF"] == (0, 0) and lay.cells["RR"] == (1, 1) and lay.rows == 2 and lay.cols == 2
    nodes = [{"chip": "a", "machine": "skid4", "position": "LF"}, {"chip": "b", "machine": "skid4", "position": "RR"},
             {"chip": "c", "machine": "", "position": ""}, {"chip": "d", "machine": "skid4", "position": "XX"},
             {"chip": "e", "machine": "tank", "position": "LF"}, {"chip": "f", "machine": "skid4", "position": "LF"}]
    placed, unplaced = place(nodes, [lay])
    assert [n["chip"] for n in placed["skid4"][(0, 0)]] == ["a", "f"]
    assert [n["chip"] for n in unplaced] == ["c", "d", "e"]


# ------------------------------------------------------------------------------------------- A2 come and go
def test_nodes_found_by_chip_attached_and_dropped():
    import time
    standins = {c: StandIn(c, script="idle") for c in ("FF:FF:00:00:00:01", "FF:FF:00:00:00:02")}
    transports = {}
    present = set(standins)

    def scanner():
        out = []
        for chip in sorted(present):
            def mk(chip=chip):
                transports[chip] = InProcessTransport(standins[chip], wait_s=0.005)
                return transports[chip]
            out.append(Found(chip, mk, standin=True))
        return out

    fleet = Fleet([scanner])
    try:
        fleet.scan_once()
        time.sleep(0.2)                   # Task 7: each port is opened in its own link's thread
        assert set(fleet.nodes) == set(standins) and all(n.connected for n in fleet.nodes.values())
        # unplug one
        present.discard("FF:FF:00:00:00:02")
        transports["FF:FF:00:00:00:02"].gone = True
        time.sleep(0.2)
        fleet.scan_once()
        assert fleet.nodes["FF:FF:00:00:00:02"].connected is False
        assert "FF:FF:00:00:00:02" not in fleet.links
        # plug it back
        present.add("FF:FF:00:00:00:02")
        fleet.scan_once()
        time.sleep(0.2)
        assert fleet.nodes["FF:FF:00:00:00:02"].connected is True
        snap = fleet.snapshot()
        assert [n["chip"] for n in snap] == sorted(standins)
    finally:
        fleet.stop()


# ------------------------------------------------------------------------------------------- the transport rule
def test_serial_open_rule_per_os(monkeypatch):
    import serial
    from hovernode_fleet.transport import SerialTransport
    calls = []

    class FakeSerial:
        def __init__(self, *a, **kw):
            calls.append(("init", a, tuple(sorted(kw))))
            self.__dict__["_open"] = bool(a)

        def __setattr__(self, k, v):
            calls.append(("set", k, v))
            self.__dict__[k] = v

        def open(self):
            calls.append(("open",))

    monkeypatch.setattr(serial, "Serial", FakeSerial)
    # Linux no longer goes through pyserial at all (Task 7: raw before the first read); tests/test_task07.py
    # checks that open on a real pty, with no DTR or RTS write.
    monkeypatch.setattr(SerialTransport, "_open_posix", lambda self: calls.append(("posix",)))
    SerialTransport("/dev/x", platform="linux").open()
    assert calls == [("posix",)]
    calls.clear()
    SerialTransport("COM12", platform="win32").open()
    order = [c for c in calls if c[0] in ("set", "open")]
    i_open = order.index(("open",))
    assert ("set", "dtr", False) in order[:i_open] and ("set", "rts", False) in order[:i_open]


# ------------------------------------------------------------------------------------------- soak helpers (Task 4)
def test_timetabled_tears_and_restarts_have_a_known_answer():
    clk = Clock()
    sd, st, link, _ = make(clk, tear_every_s=10, restart_every_s=25)
    run(clk, link, 61)
    assert sd.tears_done == 6 and sd.restarts_done == 2
    assert st.dropped == 6                      # every timetabled tear is seen and dropped, none slips through
    assert st.restarts == 2 and st.boot == 3
    assert all(t in ALLOWED_LINES for _, t in link.sent)


def test_stats_log_appends_one_json_line_per_record(tmp_path):
    import json
    from hovernode_fleet import stats

    chip = "FF:FF:00:00:00:07"
    sd = StandIn(chip, machine="skid4", position="LF", script="skid4", clock=time.monotonic)
    fleet = Fleet([lambda: [Found(chip, lambda: InProcessTransport(sd), standin=True)]])
    path = tmp_path / "stats.jsonl"
    try:
        fleet.scan_once()
        time.sleep(2.5)                         # the first R line comes 2 s after a boot
        logger = stats.StatsLogger(fleet, str(path), every_s=0.2)
        logger.start()
        time.sleep(0.5)
        logger.stop()
        logger.thread.join(2)
    finally:
        fleet.stop()
    rows = [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines()]
    assert len(rows) >= 2
    r = rows[-1]
    assert set(r) == {"time", "unix", "proc", "browsers", "nodes"}
    assert set(r["proc"]) == {"rss_mb", "cpu_s", "threads", "open_files"} and r["proc"]["cpu_s"] > 0
    (n,) = r["nodes"]
    assert set(n) == {"chip", "standin", "connected", "lines", "dropped", "other", "withheld", "boot", "ms",
                      "age_s", "restarts", "restarted", "unsupported", "stops", "mode"}
    assert n["chip"] == chip and n["connected"] and n["lines"] > 0 and n["boot"] == 1
    assert rows[-1]["unix"] >= rows[0]["unix"]
