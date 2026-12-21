"""Task 5: interface version 5 in the core, the event record, configure (and --read-only), the transmitter panel."""
import json

import pytest

from hovernode_fleet import transmitter
from hovernode_fleet.fleet import Fleet, Found
from hovernode_fleet.node import NodeLink, NodeState
from hovernode_fleet.protocol import RefusedLine, build_line
from hovernode_fleet.standin import InProcessTransport, StandIn
from hovernode_fleet.transport import Transport, TransportClosed, check_outline

from test_core_standin import Clock, make, run
from test_protocol import ID_V2, R_V2, ID_S301, R_SERIAL


def configured(clock, **kw):
    sd, st, link, events = make(clock, **kw)
    link.configure = True
    return sd, st, link, events


# ------------------------------------------------------------------------------------------- reading version 5
def test_c_lines_and_the_drive_tail_reach_the_state():
    clk = Clock()
    sd, st, link, _ = make(clk)
    run(clk, link, 7)                                     # script: 3 s at neutral, then forward at 0.5
    assert st.ch is not None and len(st.ch) == 14 and st.c_rx in ("ok", "same") and st.c_fresh(clk.t)
    assert st.ch[1] in (1750, 1751) and st.ch[4] == 2000 and st.ch[13] == 2000
    assert st.mode == "ibus" and st.en is True and st.arm is True and st.ph == "run" and st.src == "radio"
    assert st.vt is not None and st.vt < -0.4            # LF, fwd_dir F: forward is negative on the wire
    assert st.commander() == "the radio sticks"


def test_serial_stand_in_has_dashes_and_no_c_lines():
    clk = Clock()
    sd, st, link, _ = make(clk, mode="serial")
    run(clk, link, 8)
    assert st.mode == "serial" and st.en is None and st.arm is None and st.ph is None and st.rx is None
    assert st.src is None and st.ch is None and st.vt == 0.0 and st.speed(clk.t)["machine"] == 0.0
    assert st.commander() == "USB (serial mode)"


def test_events_for_stop_brake_and_restart():
    clk = Clock()
    sd, st, link, events = make(clk)
    run(clk, link, 6)                                     # driving forward
    sd.command("x")
    run(clk, link, 3)
    assert any(e == "stop: x or an empty line on USB (code 1; 1 since boot)" for e in events)
    assert "brake on" in events and "brake off" in events
    assert st.stop_at is not None
    sd.restart()
    run(clk, link, 3)
    assert any(e.startswith("restarted: ") for e in events)


class Lines(Transport):
    """A transport that hands out fixed lines once, then nothing: for nodes the stand-in cannot be."""

    def __init__(self, lines):
        self.lines = [ln + "\n" for ln in lines]
        self.written = []

    describe = "test lines"

    def open(self):
        pass

    def close(self):
        pass

    def read(self):
        if self.lines:
            return self.lines.pop(0).encode()
        return b""

    def write(self, line):
        self.written.append(check_outline(line))


def test_a_node_of_another_interface_version_is_marked_and_not_parsed():
    clk = Clock()
    t = Lines(["", ID_V2] + [R_V2] * 5)
    st = NodeState(chip="D4:05:92:40:EF:FC")
    events = []
    link = NodeLink(t, st, clock=clk, on_event=lambda c, e: events.append(e))
    link.open()
    link.splitter.synced = True
    run(clk, link, 0.5)
    assert st.iface == 2 and st.iface_ok is False
    assert st.unsupported == 5 and st.dropped == 0 and st.boot is None and st.mode is None
    assert any("interface 2, not supported" in e for e in events)


def test_v5_lines_from_a_real_node_apply():
    clk = Clock()
    t = Lines(["", ID_S301, R_SERIAL])
    st = NodeState(chip="D4:05:92:48:BD:30")
    link = NodeLink(t, st, clock=clk)
    link.open()
    link.splitter.synced = True
    run(clk, link, 0.3)
    assert st.iface_ok and st.name == "LF" and st.machine == "skid4" and st.unlock is False
    assert st.boot == 27 and st.mode == "serial" and st.vt == 0.0 and st.src is None and st.dropped == 0


# ------------------------------------------------------------------------------------------- configure
def test_identify_reply_is_matched_and_recorded():
    clk = Clock()
    sd, st, link, events = configured(clk)
    run(clk, link, 1.5)
    link.identify()
    run(clk, link, 0.5)
    assert "sent: identify" in events and "reply: # identify: LED flashes white for 10 s" in events
    assert sd.identify_until > sd.ms


def test_set_name_then_read_back_then_save():
    clk = Clock()
    sd, st, link, events = configured(clk, script="idle")
    run(clk, link, 1.5)
    link.set_text("name", "left front")
    run(clk, link, 0.5)
    assert sd.cfg["name"] == "left front" and st.name == "left front" and st.unsaved
    assert "reply: # cfg name=left front (in use; cfg save to keep)" in events
    assert 'read back: name="left front"' in events
    link.set_text("machine", "")
    run(clk, link, 0.5)
    assert sd.cfg["machine"] == "" and st.machine == ""
    link.save()
    run(clk, link, 0.5)
    assert not st.unsaved and sd.saved["name"] == "left front"
    assert any(e.startswith("reply: # cfg saved: /settings.json, save #27") for e in events)


def test_unsaved_changes_are_gone_after_a_restart_and_the_core_sees_it():
    clk = Clock()
    sd, st, link, events = configured(clk, script="idle")
    run(clk, link, 1.5)
    link.set_text("position", "RR")
    run(clk, link, 0.5)
    assert st.position == "RR" and st.unsaved
    sd.restart()
    run(clk, link, 3)
    assert st.position == "LF" and not st.unsaved        # read again after the restart


def test_save_refused_while_the_wheel_is_driven_shows_the_node_s_words():
    clk = Clock()
    sd, st, link, events = configured(clk)
    run(clk, link, 6)                                     # driving forward
    link.save()
    run(clk, link, 0.3)
    assert "reply: # cfg save refused: loop off and duty 0 first (the wheel is being driven)" in events
    assert st.last_reply[1].startswith("# cfg save refused")


def test_bad_text_is_refused_before_anything_is_sent():
    clk = Clock()
    sd, st, link, events = configured(clk)
    run(clk, link, 1.5)
    n = len(link.sent)
    for key, text in [("name", ""), ("name", "x" * 25), ("position", 'L"F'), ("machine", "a\\b"),
                      ("name", " LF"), ("side", "right"), ("name", "café")]:
        with pytest.raises(RefusedLine):
            link.set_text(key, text)
    run(clk, link, 0.5)
    assert len(link.sent) == n and sd.cfg["name"] == "node"


def test_the_node_s_own_refusal_is_shown():
    clk = Clock()
    sd, st, link, events = configured(clk)
    run(clk, link, 1.5)
    # A line our own check would never let out, put straight into the stand-in, to see its refusal matched.
    cmd = "cfg set name " + "y" * 30
    sd.input((cmd + "\n").encode())
    link.pending = {"cmd": cmd, "at": clk()}
    run(clk, link, 0.3)
    assert "reply: # cfg set refused: name: length 30, want 1..24 characters" in events
    assert st.last_reply[1] == "# cfg set refused: name: length 30, want 1..24 characters"


def test_read_only_link_sends_nothing_but_reads():
    clk = Clock()
    sd, st, link, events = make(clk)                     # configure off: --read-only
    for call in (link.identify, link.save, lambda: link.set_text("name", "x")):
        with pytest.raises(RefusedLine):
            call()
    run(clk, link, 3)
    assert all(build_line(t) for _, t in link.sent)      # every line sent passes the read-only list


def test_everything_sent_while_configuring_is_on_the_closed_list():
    clk = Clock()
    sd, st, link, _ = configured(clk, tear_every=9)
    run(clk, link, 2)
    link.identify()
    link.set_text("name", "n1")
    link.set_text("position", "")
    link.save()
    run(clk, link, 4)
    sd.restart()
    run(clk, link, 4)
    sent = [t for _, t in link.sent]
    assert {"identify", "cfg set name n1", 'cfg set position ""', "cfg save"} <= set(sent)
    for t in sent:
        build_line(t, configure=True)
        assert t.split()[0] in ("id", "cfg", "identify")


# ------------------------------------------------------------------------------------------- the fleet
def standin_fleet(tmp_path, read_only=False, **kw):
    clk = Clock()
    sds = [StandIn(c, machine="skid4", position=p, side=sd, fwd_dir=f, script="skid4", clock=clk, **kw)
           for c, p, sd, f in [("FF:FF:00:00:00:01", "LF", "left", "F"), ("FF:FF:00:00:00:02", "RF", "right", "R"),
                               ("FF:FF:00:00:00:03", "LR", "left", "F"), ("FF:FF:00:00:00:04", "RR", "right", "R")]]
    found = [Found(s.chip, (lambda s=s: InProcessTransport(s, clock=clk, wait_s=0)), standin=True) for s in sds]
    fleet = Fleet([lambda: found], clock=clk, read_only=read_only, event_log=tmp_path / "events.jsonl")
    return clk, sds, fleet


def step_fleet(clk, fleet, seconds, step=0.01):
    for _ in range(int(round(seconds / step))):
        clk.t += step
        for link in list(fleet.links.values()):
            link.service()


def attach(fleet):
    # attach without threads: open each link and keep it, as scan_once would before starting its thread
    for sc in fleet.scanners:
        for f in sc():
            st = fleet.nodes.setdefault(f.chip, NodeState(chip=f.chip, standin=f.standin))
            st.port = f.port
            link = NodeLink(f.make_transport(), st, clock=fleet.clock, on_event=fleet.event,
                            configure=not fleet.read_only)
            link.open()
            fleet.links[f.chip] = link


def test_event_log_file_and_per_node_list(tmp_path):
    clk, sds, fleet = standin_fleet(tmp_path)
    attach(fleet)
    step_fleet(clk, fleet, 3)
    sds[0].restart()
    step_fleet(clk, fleet, 3)
    rows = [json.loads(x) for x in (tmp_path / "events.jsonl").read_text(encoding="utf-8").splitlines()]
    assert rows and all(set(r) == {"time", "unix", "chip", "name", "position", "text"} for r in rows)
    assert any(r["chip"] == sds[0].chip and r["text"].startswith("restarted: ") for r in rows)
    lf = fleet.nodes[sds[0].chip]
    assert any(t.startswith("restarted: ") for _, t in lf.events) and len(lf.events) <= 50
    snap = {n["chip"]: n for n in fleet.snapshot()}
    assert snap[sds[0].chip]["events"] and snap[sds[0].chip]["commander"] == "the radio sticks"


def test_fleet_refuses_configure_when_read_only(tmp_path):
    clk, sds, fleet = standin_fleet(tmp_path, read_only=True)
    fleet.links = {sds[0].chip: type("L", (), {"alive": True})()}
    with pytest.raises(PermissionError):
        fleet.identify(sds[0].chip)
    with pytest.raises(LookupError):
        Fleet([]).identify("FF:FF:00:00:00:09")


def test_transmitter_panel_names_channels_and_agrees(tmp_path):
    clk, sds, fleet = standin_fleet(tmp_path)
    attach(fleet)
    step_fleet(clk, fleet, 7)                             # forward
    p = transmitter.panel([n for n in fleet.snapshot()])
    assert sorted(p["sources"]) == ["LF", "LR", "RF", "RR"]
    roles = {c["ch"]: (c["role"], c["text"]) for c in p["channels"]}
    assert roles[1][0] == "steering" and roles[2][0] == "throttle" and roles[5] == ("enable", "ON")
    assert roles[2][1] in ("+0.50", "+0.50") and roles[14] == ("signal", "100 %")
    assert p["disagree"] == []


def test_transmitter_panel_says_which_node_disagrees(tmp_path):
    clk, sds, fleet = standin_fleet(tmp_path)
    attach(fleet)
    step_fleet(clk, fleet, 2.5)                           # the first R line (mode) comes 2 s after a boot
    nodes = fleet.snapshot()
    rr = next(n for n in nodes if n["position"] == "RR")
    rr["c_rx"] = "lost"
    rr["ch"] = list(rr["ch"])
    rr["ch"][4] = 1000                                    # its enable reads off
    p = transmitter.panel(nodes)
    texts = [t for _, t in p["disagree"]]
    assert any(t.startswith("link differs: RR says lost") for t in texts)
    assert any(t.startswith("RR reads ch 5 = 1000 us") for t in texts)
    hold = transmitter.Persist(2.0)
    assert hold.filter(p["disagree"], 10.0) == []
    assert len(hold.filter(p["disagree"], 12.1)) == len(texts)
    rr2 = dict(rr, cfg=dict(rr["cfg"], ibus_thr=3))
    p2 = transmitter.panel([n if n is not rr else rr2 for n in nodes])
    assert any("other channel settings" in t for _, t in p2["disagree"])


def test_no_radio_node_no_panel():
    assert transmitter.panel([{"chip": "D4:05:92:48:BD:30", "connected": True, "mode": "serial"}])["sources"] == []


def test_identity_and_first_status_are_events_after_attach_and_restart():
    clk = Clock()
    sd, st, link, events = make(clk, script="idle")
    run(clk, link, 3)
    ids = [e for e in events if e.startswith("identity: ")]
    assert ids == ['identity: chip=FF:FF:00:00:00:01 fw=v2.12b-t91 iface=5 name="node" machine="skid4" '
                   'position="LF" side=left fwd_dir=F mode=ibus unlock=0']
    sts = [e for e in events if e.startswith("status: ")]
    assert len(sts) == 1 and sts[0].startswith("status: boot=1 rst=POWERON")
    sd.restart()
    run(clk, link, 5)
    assert len([e for e in events if e.startswith("identity: ")]) == 2
    assert [e for e in events if e.startswith("status: ")][-1].startswith("status: boot=2 rst=SW")


# ------------------------------------------------------------------------------------------------ Task 6 Part B
def test_switch_level_and_brake_channel_are_read_and_used(tmp_path):
    from hovernode_fleet.protocol import READ_LINES
    assert "cfg get ibus_sw_on_us" in READ_LINES and "cfg get ibus_brake" in READ_LINES
    clk, sds, fleet = standin_fleet(tmp_path)
    attach(fleet)
    step_fleet(clk, fleet, 7)
    nodes = fleet.snapshot()
    assert all(n["cfg"]["ibus_sw_on_us"] == 1700 and n["cfg"]["ibus_brake"] == 0 for n in nodes)
    p = transmitter.panel(nodes)
    assert p["sw_on_read"] and set(p["sw_on"].values()) == {1700}
    assert "brake" not in [c["role"] for c in p["channels"]]        # brake channel 0: none
    # a node whose switches go on above 1600 and with a brake on channel 7
    lf = next(n for n in nodes if n["position"] == "LF")
    lf2 = dict(lf, cfg=dict(lf["cfg"], ibus_sw_on_us=1600, ibus_brake=7), ch=list(lf["ch"]))
    lf2["ch"][6] = 1650
    others = [n for n in nodes if n["position"] != "LF"]
    p1 = transmitter.panel([lf2])
    roles = {c["ch"]: (c["role"], c["text"]) for c in p1["channels"]}
    assert roles[7] == ("brake", "ON")                              # 1650 > 1600: on for this node
    assert transmitter.describe("brake", 1650, others[0]) == "off"  # 1650 < 1700: off for the others
    p2 = transmitter.panel([lf2] + others)
    texts = [t for _, t in p2["disagree"]]
    assert any("counts a switch as on above 1700 us, LF above 1600 us" in t for t in texts)
    assert any("other channel settings" in t for t in texts)


def test_card_port_in_scott_s_terms_and_a_mark_when_in_another_wheel_s_port(tmp_path):
    clk = Clock()
    sds = [StandIn(c, machine="skid4", position=pos, script="idle", clock=clk)
           for c, pos in [("FF:FF:00:00:00:01", "LF"), ("FF:FF:00:00:00:04", "RR")]]
    ports = {"FF:FF:00:00:00:01": "1-1.2", "FF:FF:00:00:00:04": "1-1.3"}     # RR's chip in the LR port
    found = [Found(s.chip, (lambda s=s: InProcessTransport(s, clock=clk, wait_s=0)), standin=True,
                   port=ports[s.chip]) for s in sds]
    fleet = Fleet([lambda: found], clock=clk, port_names={"1-1.2": "LF", "1-1.3": "LR", "1-1.4": "RF",
                                                          "1-1.5": "RR"})
    attach(fleet)
    step_fleet(clk, fleet, 4)
    by = {n["position"]: n for n in fleet.snapshot()}
    assert (by["LF"]["port"], by["LF"]["port_name"], by["LF"]["port_mismatch"]) == ("1-1.2", "LF", False)
    assert (by["RR"]["port"], by["RR"]["port_name"], by["RR"]["port_mismatch"]) == ("1-1.3", "LR", True)
    from hovernode_fleet.page import port_html
    assert port_html(by["LF"]) == "LF port <small>1-1.2</small>"
    assert port_html({"port": "1-1.9", "port_name": None}) == "port <small>1-1.9</small>"
    assert port_html({"port": None}) == ""


def test_usb_scan_takes_the_port_from_the_location(monkeypatch):
    from serial.tools import list_ports
    from hovernode_fleet import fleet as fleet_mod

    class P:
        vid, pid, serial_number, device, location = 0x303A, 0x1001, "d4:05:92:48:bd:30", "/dev/ttyACM0", "1-1.2:1.0"
    monkeypatch.setattr(list_ports, "comports", lambda: [P()])
    monkeypatch.setattr(fleet_mod, "by_id_path", lambda dev: dev)
    f = fleet_mod.scan_usb()
    assert [(x.chip, x.port) for x in f] == [("D4:05:92:48:BD:30", "1-1.2")]
