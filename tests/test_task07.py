"""Task 7: attaching survives what happened on 21 Dec 11:38 to 11:46, the echo window is closed from our side, and
usb_ports says what the Pi's USB sees. Real threads where the property is about threads; a fake clock elsewhere."""
import os
import sys
import time

import pytest

from hovernode_fleet import api, report, usbview
from hovernode_fleet.fleet import Fleet, Found
from hovernode_fleet.node import NodeLink, NodeState
from hovernode_fleet.standin import InProcessTransport, StandIn
from hovernode_fleet.transport import TransportClosed

from test_core_standin import Clock, make, run
from test_protocol import ID_S301, R_SERIAL
from test_v5 import Lines

PORTS = {"1-1.2": "LF", "1-1.3": "LR", "1-1.4": "RF", "1-1.5": "RR"}


def chip(i):
    return f"FF:FF:00:00:00:{i:02X}"


def wait_for(cond, seconds=3.0):
    t_end = time.monotonic() + seconds
    while time.monotonic() < t_end:
        if cond():
            return True
        time.sleep(0.02)
    return cond()


class FailingOpen(InProcessTransport):
    """Open fails `fails` times with this error, then works."""
    counts: dict = {}

    def __init__(self, sd, err, fails):
        super().__init__(sd, wait_s=0.005)
        self.err, self.fails = err, fails

    def open(self):
        n = FailingOpen.counts.get(self.sd.chip, 0)
        FailingOpen.counts[self.sd.chip] = n + 1
        if n < self.fails:
            raise self.err
        super().open()


# ------------------------------------------------------------------------------------------- Part B properties
def test_many_chips_arriving_together_all_attach_within_seconds():
    sds = [StandIn(chip(i), script="idle") for i in range(1, 7)]
    fleet = Fleet([lambda: [Found(s.chip, (lambda s=s: InProcessTransport(s, wait_s=0.005)), standin=True)
                            for s in sds]])
    try:
        t0 = time.monotonic()
        fleet.scan_once()
        assert wait_for(lambda: all(n.connected and n.lines for n in fleet.nodes.values()) and len(fleet.nodes) == 6)
        assert time.monotonic() - t0 < 3.0
    finally:
        fleet.stop()


def test_permission_denied_is_retried_and_shown_as_an_event():
    FailingOpen.counts = {}
    clk = Clock()
    sd = StandIn(chip(1), script="idle")
    err = PermissionError(13, "Permission denied")
    fleet = Fleet([lambda: [Found(sd.chip, lambda: FailingOpen(sd, err, 2), standin=True)]], clock=clk)
    try:
        for _ in range(8):
            fleet.scan_once()
            time.sleep(0.1)
            clk.t += 1.0
        assert wait_for(lambda: fleet.nodes[sd.chip].connected)
        evs = [t for _, c, t in fleet.events if c == sd.chip]
        assert any(e.startswith("not attached: could not open: Permission denied (the port is new") for e in evs)
        assert any(e.startswith("attached (") for e in evs)
        assert FailingOpen.counts[sd.chip] == 3
        assert wait_for(lambda: fleet.nodes[sd.chip].attach_error is None)     # cleared by the first good line
    finally:
        fleet.stop()


def test_an_error_on_one_chip_s_port_never_stops_the_others():
    FailingOpen.counts = {}
    good = StandIn(chip(1), script="idle")
    bad_open = StandIn(chip(2), script="idle")

    def explode():
        raise RuntimeError("the transport could not be made")

    def scanner():
        return [Found(chip(3), explode, port="1-1.3"),
                Found(bad_open.chip, lambda: FailingOpen(bad_open, OSError(5, "Input/output error"), 99),
                      port="1-1.5"),
                Found(good.chip, lambda: InProcessTransport(good, wait_s=0.005), port="1-1.2")]
    fleet = Fleet([scanner], port_names=PORTS)
    try:
        fleet.scan_once()
        assert wait_for(lambda: fleet.nodes[good.chip].connected)
        assert wait_for(lambda: not fleet.links.get(bad_open.chip) or not fleet.links[bad_open.chip].alive)
        fleet.scan_once()
        snap = {n["chip"]: n for n in fleet.snapshot()}
        assert snap[chip(3)]["attach_error"].startswith("could not attach: RuntimeError: the transport could not")
        assert snap[bad_open.chip]["attach_error"] == "could not open: Input/output error"
        assert snap[good.chip]["connected"] and snap[good.chip]["attach_error"] is None
        # shown: in the MCP face's words, with the reason, in Scott's port names
        text = report.fleet_status(fleet.snapshot(), time.time(), False)
        assert "[NOT ATTACHED: could not open: Input/output error (try 1)]  port: RR port (1-1.5)" in text
        assert "[NOT ATTACHED: could not attach: RuntimeError" in text
    finally:
        fleet.stop()


def test_the_same_error_is_one_event_not_one_a_second():
    clk = Clock()
    fleet = Fleet([], clock=clk)
    fleet.nodes[chip(1)] = NodeState(chip=chip(1))
    for _ in range(20):
        fleet._failed(chip(1), "could not open: Input/output error", clk())
        clk.t += 1
    evs = [t for _, c, t in fleet.events if c == chip(1)]
    assert len(evs) == 2 and "(try 1)" in evs[0] and "(try 10)" in evs[1]
    assert fleet.retry_at[chip(1)] - clk() <= 30.0            # tried again at least every 30 s


def test_a_silent_attached_node_is_a_dead_link_and_is_picked_up_again():
    sd = StandIn(chip(1), script="idle")
    present = [True]
    fleet = Fleet([lambda: [Found(sd.chip, lambda: InProcessTransport(sd, wait_s=0.005), standin=True)]
                   if present[0] else []], dead_s=0.6)
    try:
        fleet.scan_once()
        assert wait_for(lambda: fleet.nodes[sd.chip].lines > 0)
        sd.go_silent(1.0)                    # the port stays listed, nothing comes (LF on 21 Dec 11:40)
        assert wait_for(lambda: not fleet.links[sd.chip].alive, 2.0)
        evs = [t for _, c, t in fleet.events if c == sd.chip]
        assert any(e.startswith("link lost: dead link: attached, but nothing from the node for 0.6 s") for e in evs)
        assert "detached" in evs
        for _ in range(40):                  # the scan picks it up again once lines come
            fleet.scan_once()
            if fleet.nodes[sd.chip].connected and not fleet.nodes[sd.chip].stale(fleet.clock()):
                break
            time.sleep(0.1)
        assert fleet.nodes[sd.chip].connected
        assert wait_for(lambda: fleet.nodes[sd.chip].age(fleet.clock()) < 1.0, 3.0)
    finally:
        fleet.stop()


def test_ten_seconds_is_the_default_dead_link_time():
    clk = Clock()
    sd, st, link, events = make(clk, script="idle")
    run(clk, link, 3)
    sd.go_silent(30)
    run(clk, link, 9.5)                 # 9.5 s with nothing: still attached (an idle R line can be 4 s apart)
    with pytest.raises(TransportClosed, match="nothing from the node for 10 s"):
        run(clk, link, 2)


# ------------------------------------------------------------------------------------------- Part D, our side
def test_nothing_is_sent_until_a_whole_known_line_has_come():
    clk = Clock()
    t = Lines(["junk", "# ? # BOOT node-fw-vid", "more junk", R_SERIAL, ID_S301])
    st = NodeState(chip="D4:05:92:48:BD:30")
    link = NodeLink(t, st, clock=clk)
    link.open()
    run(clk, link, 0.03)                # three lines read: the junk, the node's "?", junk again
    assert t.written == [] and not link.matched
    run(clk, link, 0.5)                 # an R line: in step with the node; now the reads go
    assert link.matched and t.written and t.written[0] == b"id\n"


def test_input_the_node_got_but_we_never_sent_is_an_event():
    clk = Clock()
    t = Lines(["", R_SERIAL, "# ? # BOOT node-fw-vid", "# ? id", R_SERIAL])
    st = NodeState(chip="D4:05:92:48:BD:30")
    events = []
    link = NodeLink(t, st, clock=clk, on_event=lambda c, e: events.append(e))
    link.open()
    run(clk, link, 0.5)
    got = [e for e in events if e.startswith("the node got input")]
    assert got == ["the node got input this program never sent: '# BOOT node-fw-vid' (1 since this program "
                   "started)"]          # "# ? id" was a line this program had sent: not counted
    assert st.echoes == 1


def test_the_password_never_rides_on_an_echo_event():
    clk = Clock()
    pw = "Zq7xk2Lm9pQr"
    t = Lines(["", R_SERIAL, f"# ? # cfg wifi_pass={pw}"])
    st = NodeState(chip="D4:05:92:48:BD:30")
    events = []
    link = NodeLink(t, st, clock=clk, on_event=lambda c, e: events.append(e))
    link.open()
    run(clk, link, 0.3)
    assert pw not in repr(events) + repr(st.__dict__)


@pytest.mark.skipif(sys.platform.startswith("win"), reason="a pty and termios: Linux (runs on the Pi)")
def test_linux_open_is_raw_with_echo_off_and_never_touches_dtr_or_rts(monkeypatch):
    import fcntl
    import pty
    import termios
    from hovernode_fleet.protocol import build_line
    from hovernode_fleet.transport import SerialTransport
    master, slave = pty.openpty()
    path = os.ttyname(slave)
    a = termios.tcgetattr(slave)
    a[3] |= termios.ECHO | termios.ICANON
    termios.tcsetattr(slave, termios.TCSANOW, a)
    calls = []
    real_ioctl = fcntl.ioctl
    monkeypatch.setattr(fcntl, "ioctl", lambda fd, req, *x: (calls.append(req), real_ioctl(fd, req, *x))[1])
    t = SerialTransport(path, platform="linux")
    t.open()
    try:
        assert t.echo_at_open is True
        lflag = termios.tcgetattr(t.fd)[3]
        assert not lflag & termios.ECHO and not lflag & termios.ICANON
        os.write(master, b"R ms=1\n")
        assert wait_for(lambda: True, 0.1)
        got = b""
        for _ in range(10):
            got += t.read()
            if got.endswith(b"\n"):
                break
        assert got == b"R ms=1\n"
        t.write(build_line("id"))
        assert os.read(master, 100) == b"id\n"        # raw: sent as is, nothing echoed back to the master
        for req in (termios.TIOCMSET, termios.TIOCMBIS, termios.TIOCMBIC):
            assert req not in calls
    finally:
        t.close()
        os.close(master)
        os.close(slave)


# ------------------------------------------------------------------------------------------- Part C: usb_ports
def k(serial=None, tty=None, vid="303a", pid="1001", **kw):
    return {"vid": vid, "pid": pid, "product": "USB JTAG/serial debug unit", "maker": "Espressif",
            "serial": serial, "tty": tty, **kw}


HUB = {"1-1": k(vid="0424", pid="9514", busnum="1", devnum="2", maxchild="5", product="", maker="")}


def view_21_dec_1146():
    """What the Pi said at 11:46 on 21 Dec (handoff/task07_from_code.md)."""
    kernel = dict(HUB, **{"1-1.2": k("D4:05:92:48:BD:30", "ttyACM0"), "1-1.4": k("D4:05:92:4B:5C:74", "ttyACM2")})
    hubs = {"1-1": {"ports": {1: dict(connect=True, enable=True, changed=False),
                              2: dict(connect=False, enable=False, changed=True),
                              3: dict(connect=True, enable=False, changed=True),
                              4: dict(connect=True, enable=True, changed=False),
                              5: dict(connect=True, enable=False, changed=True)}}}
    return {"kernel": kernel, "hubs": hubs, "timeouts": {"count": 628, "last": time.time() - 3, "last_minute": 12}}


def test_usb_ports_says_what_the_pi_said_on_21_dec():
    nodes = [{"chip": "D4:05:92:48:BD:30", "position": "LF", "connected": True, "stale": True, "age": 401.0,
              "port": "1-1.2", "port_name": "LF"},
             {"chip": "D4:05:92:4B:5C:74", "position": "RF", "connected": True, "stale": False, "age": 0.5,
              "port": "1-1.4", "port_name": "RF"},
             {"chip": "D4:05:92:40:13:CC", "position": "RR", "connected": False, "port": "1-1.5", "port_name": "RR"}]
    text = report.usb_ports_text(view_21_dec_1146(), nodes, PORTS, time.time())
    lines = text.splitlines()
    assert lines[1] == ("LF port (1-1.2): Linux: Espressif chip D4:05:92:48:BD:30 (ttyACM0) · hub: nothing connected, "
                        "A CHANGE LINUX HAS NOT TAKEN  <- disagrees with Linux · program: attached as LF, STALE "
                        "(last line 401 s ago)")
    assert lines[2].startswith("RF port (1-1.4): Linux: Espressif chip D4:05:92:4B:5C:74 (ttyACM2) · hub: connected · "
                               "program: attached as RF, live")
    assert lines[3] == ("LR port (1-1.3): Linux: nothing · hub: connected, not enabled, A CHANGE LINUX HAS NOT TAKEN  "
                        "<- disagrees with Linux")
    assert lines[4].startswith("RR port (1-1.5): Linux: nothing · hub: connected, not enabled, A CHANGE")
    assert "not on USB now: RR (D4:05:92:40:13:CC), last in RR port (1-1.5) · DISCONNECTED" in text
    assert "628 transfer timeouts since boot, 12 in the last minute" in text
    assert "THE HUB AND LINUX DISAGREE" in text and "Ports: LF, LR, RR." in text


def test_usb_ports_when_all_is_well_and_with_a_chip_outside_the_four():
    kernel = dict(HUB, **{p: k(f"D4:05:92:00:00:0{i}", f"ttyACM{i}") for i, p in enumerate(PORTS)})
    kernel["1-1.3.1"] = k("D4:05:92:00:00:99", "ttyACM9")
    kernel["1-1.1"] = k(vid="0424", pid="ec00", maker="", product="")
    hubs = {"1-1": {"ports": {n: dict(connect=True, enable=True, changed=False) for n in range(1, 6)}}}
    text = report.usb_ports_text({"kernel": kernel, "hubs": hubs, "timeouts": {"count": 0, "last": None,
                                                                                 "last_minute": 0}},
                                 [], PORTS, time.time())
    assert "DISAGREE" not in text and text.count("program: never seen this chip") == 5
    assert "also: Espressif chip D4:05:92:00:00:99 in port 1-1.3.1, not one of the four" in text
    assert "0 transfer timeouts since boot" in text


def test_usb_ports_without_access_to_the_hub_still_answers():
    kernel = dict(HUB, **{"1-1.2": k("D4:05:92:48:BD:30", "ttyACM0")})
    text = report.usb_ports_text({"kernel": kernel, "hubs": {"1-1": {"error": "no access to the hub "
                                  "(deploy/60-hovernode-hub.rules not installed)"}},
                                  "timeouts": {"error": "FileNotFoundError"}}, [], PORTS, time.time())
    assert "hub 1-1: its own view is not available (no access to the hub" in text
    assert "LF port (1-1.2): Linux: Espressif chip D4:05:92:48:BD:30 (ttyACM0) · program: never seen" in text
    assert "USB host controller log: not readable (FileNotFoundError)" in text


@pytest.mark.skipif(sys.platform.startswith("win"), reason="sysfs names hold ':' (Linux; runs on the Pi)")
def test_kernel_view_reads_sysfs(tmp_path):
    def dev(name, files, tty=None):
        d = tmp_path / name
        d.mkdir()
        for f, v in files.items():
            (d / f).write_text(v + "\n")
        if tty:
            (d / f"{name}:1.0" / "tty" / tty).mkdir(parents=True)
    dev("1-1", {"idVendor": "0424", "idProduct": "9514", "busnum": "1", "devnum": "2", "maxchild": "5"})
    dev("1-1.2", {"idVendor": "303a", "idProduct": "1001", "serial": "D4:05:92:48:BD:30",
                  "manufacturer": "Espressif"}, tty="ttyACM3")
    (tmp_path / "1-1:1.0").mkdir()
    (tmp_path / "usb1").mkdir()
    v = usbview.kernel_view(str(tmp_path))
    assert set(v) == {"1-1", "1-1.2"}
    assert v["1-1.2"]["serial"] == "D4:05:92:48:BD:30" and v["1-1.2"]["tty"] == "ttyACM3"
    assert v["1-1"]["maxchild"] == "5" and v["1-1"]["tty"] is None
    assert usbview.hub_view("1-9", v) == {"error": "Linux does not list hub 1-9"}


def test_look_asks_the_hub_again_when_a_change_is_pending(monkeypatch):
    answers = [{"ports": {2: dict(connect=True, enable=False, changed=True)}},
               {"ports": {2: dict(connect=True, enable=True, changed=False)}}]
    slept = []
    monkeypatch.setattr(usbview, "kernel_view", lambda: dict(HUB))
    monkeypatch.setattr(usbview, "hub_view", lambda hub, kernel: answers.pop(0))
    monkeypatch.setattr(usbview, "controller_timeouts", lambda: {"count": 0, "last": None, "last_minute": 0})
    v = usbview.look(PORTS, sleep=slept.append)
    assert slept == [1.5] and v["hubs"]["1-1"]["ports"][2]["changed"] is False


def test_usb_ports_route(tmp_path):
    fleet = Fleet([], port_names=PORTS)
    out = api.usb_ports(fleet, look=lambda names: view_21_dec_1146())
    assert out["ok"] and "THE HUB AND LINUX DISAGREE" in out["text"]
    assert api.usb_ports(Fleet([]))["ok"] is False


def test_usb_ports_when_linux_is_failing_to_set_chips_up():
    """21 Dec 12:54 to 13:36: the hub saw all four, Linux kept failing with protocol errors (-71)."""
    kernel = dict(HUB)
    hubs = {"1-1": {"ports": {1: dict(connect=True, enable=True, changed=False),
                              **{n: dict(connect=True, enable=False, changed=False) for n in range(2, 6)}}}}
    view = {"kernel": kernel, "hubs": hubs, "timeouts": {"count": 0, "last": None, "last_minute": 0},
            "enum_errors": {"1-1.2": 40, "1-1.3": 12, "1-1.4": 9, "1-1.5": 11}}
    text = report.usb_ports_text(view, [], PORTS, time.time())
    assert "LF port (1-1.2): Linux: nothing · hub: connected, not enabled  <- Linux failing to set it up (40 errors" in text
    assert "LINUX IS FAILING TO SET UP THE CHIPS on LF, RF, LR, RR (72 protocol errors in the last 2 min)" in text
    assert "THE HUB AND LINUX DISAGREE" not in text
