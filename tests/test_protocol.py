"""Protocol: the closed list of outgoing lines, full-pattern parsing, the setup password."""
import pytest

from hovernode_fleet import protocol
from hovernode_fleet.protocol import ALLOWED_LINES, OutLine, Parser, RefusedLine, build_line

# Real lines from S3-02 on the Pi (Task 2 report, exact).
REAL_ID = '# id chip=D4:05:92:40:EF:FC fw=v2.8-t82 iface=2 name="node" machine="" position="" side=left fwd_dir=F mode=serial'
REAL_R = ("R ms=2000 duty=0.0 tgt=0.0 cap=13.0 pos=0 cps=0 tps=0.00 | A e=0 d=- | B e=0 d=- | out=pwm-ok rst=USB "
          "boot=7 dir=F brk=0 in=serial sim=0 flt=0 stop=0 stops=0")
REAL_BOOT = ("# BOOT node-fw-v2 v2.8-t82 esp32s3 | reset USB | boot 7 | speed pin GPIO6 before setup drove it: LOW (0 of 64 "
             "samples high), output off, out signal 256 (plain GPIO) | driven low 8226 us after start | LEDC module reset")
# From the contract (section 8), v2.3 text; the same format today.
CONTRACT_L = "L 1512174 v tg=-164.0 v=-47.6 w=21 p=-2 pe=0.0 u=-4.51 I=-0.46 F fl=-"


# ------------------------------------------------------------------------------------------- writing
@pytest.mark.parametrize("cmd", sorted(ALLOWED_LINES))
def test_allowed_lines_end_in_one_lf(cmd):
    line = build_line(cmd)
    assert line.data == (cmd + "\n").encode()
    assert line.data.count(b"\n") == 1 and b"\r" not in line.data


@pytest.mark.parametrize("cmd", [
    "", " ", "\n", "\r", "\r\n", "  \t ",                       # empty lines are a stop on a node
    "k", "x", "X", "v 0.5", "v 0", "p 2", "pos 100", "wig", "rev", "stopcmp", "brakerev", "brakep",
    "brake on", "brake off", "z", "clear", "cap 13", "sim on", "s", "input",
    "cfg export", "cfg get wifi_pass", "wifi on", "cfg set name x", "cfg save",
    "id ", " id", "id\n", "id\r", "id\nk", "ID", "cfg get  cpr", "cfg get cpr\n",
])
def test_everything_else_is_refused(cmd):
    with pytest.raises(RefusedLine):
        build_line(cmd)


def test_refuses_non_text():
    with pytest.raises(RefusedLine):
        build_line(b"id")


def test_no_motion_word_on_the_list():
    motion = {"k", "v", "p", "pos", "wig", "rev", "stopcmp", "brakerev", "brakep"}
    assert not any(line.split()[0] in motion for line in ALLOWED_LINES)


def test_outline_only_from_build_line_is_what_transports_take():
    from hovernode_fleet.transport import check_outline
    with pytest.raises(TypeError):
        check_outline(b"k\n")
    with pytest.raises(TypeError):
        check_outline("k")
    assert check_outline(build_line("id")) == b"id\n"


# ------------------------------------------------------------------------------------------- reading
def test_real_lines_parse_whole():
    p = Parser()
    i = p.parse(REAL_ID)
    assert i.kind == "id" and i.fields["chip"] == "D4:05:92:40:EF:FC" and i.fields["iface"] == "2"
    assert i.fields["name"] == "node" and i.fields["machine"] == "" and i.fields["fwd_dir"] == "F"
    r = p.parse(REAL_R)
    assert r.kind == "R" and r.fields["boot"] == "7" and r.fields["mode"] == "serial" and r.fields["stops"] == "0"
    b = p.parse(REAL_BOOT)
    assert b.kind == "boot" and b.fields["boot"] == "7" and b.fields["reset"] == "USB"
    l = p.parse(CONTRACT_L)
    assert l.kind == "L" and l.fields["tg"] == "-164.0" and l.fields["v"] == "-47.6"
    assert p.parse("# cfg cpr=328").fields == {"key": "cpr", "value": "328"}


def test_crlf_is_stripped():
    assert Parser().parse(REAL_ID + "\r").kind == "id"


@pytest.mark.parametrize("torn", [
    REAL_R.replace("tps=0.00 ", ""),                 # a field lost
    REAL_R[:60],                                     # cut short
    REAL_R.replace("pos=0", "pos=", 1),
    "R ms=1203086 duty=2.4 tgt=0.0 cap=13.0 pos=-3671 cps=-88 tps=-0.27 | A e=387 d=51 | B e=386 d=51 | out=pwm-ok "
    "rst=USB boot=2 dir=F brk=0 in=serial sim=0",    # a v1 line without the three codes
    REAL_ID.replace('name="node" ', ""),
    REAL_ID.replace("fw=v2.8-t82 iface=2", "iface=2 fw=v2.8-t82"),   # fixed order
    CONTRACT_L.replace("v=-47.6", "v=47.6 x"),
    "L 1512174 v tg=-164.0 v=-47.6",
    "# BOOT node-fw-v2",
])
def test_torn_lines_are_dropped_not_half_used(torn):
    p = Parser().parse(torn)
    assert p.kind == "torn" and p.fields is None and p.text is None


def test_other_lines_counted_by_kind_not_parsed():
    p = Parser()
    for line, first in [("# stop (x)", "# stop"), ("# ? bogus", "# ?"), ("ESP-ROM:esp32s3-20210327", "(ROM banner)"),
                        ("# cfg set refused: kp: 999 is outside 0..200", "# cfg"),
                        ("# cfg get: foo is not a setting", "# cfg"), ("# BOOT held 3 s", "# BOOT held"),
                        ("# cfg kp=1.55", "# cfg"), ("garbage", "(unrecognised)")]:
        r = p.parse(line)
        assert r.kind == "other" and r.first == first and r.text is None, line


def test_code_words():
    assert protocol.fault_words(5) == "stalled at cap"
    assert protocol.stop_words(10) == "radio input lost or not valid"
    assert protocol.stop_words(11) == "enable switch or channel off"
    assert "not in contract" in protocol.stop_words(42)


# ------------------------------------------------------------------------------------------- the password
PW = "Zq7xk2Lm9pQr"   # made up for the test; a node's own is random per chip
SECRET_LINES = [
    f"# wifi on (usb): SETUP MODE, access point HoverNode-EFFC, WPA2 password {PW}, page http://192.168.4.1/ | "
    f"motion refused while on; off after 300 s with no page activity",
    f"# cfg wifi_pass={PW}",
]


@pytest.mark.parametrize("line", SECRET_LINES)
def test_password_lines_withheld(line):
    r = Parser().parse(line)
    assert r.kind == "secret" and r.text is None and PW not in repr(r)


def test_export_block_withheld_whatever_it_holds():
    p = Parser()
    block = ["# cfg export begin /settings.json 1074 bytes (the file as saved; it holds the setup password)",
             '{"schema":2,"name":"node",', f'"wifi_pass":"{PW}",', "R looks like a line", "# cfg cpr=328",
             "# cfg export end"]
    out = [p.parse(x) for x in block]
    assert all(o.kind == "secret" and o.text is None for o in out)
    assert p.parse("# cfg cpr=328").kind == "cfg"      # back to normal after the end line


def test_torn_password_line_keeps_nothing():
    # A torn copy can lose its keywords and keep the password: no raw text and no first word may survive.
    for torn in [f"# wifi oSETUP MODE, access point HoverNode-EFFC, {PW}, page http://192.168.4.1/",
                 f"{PW}, page http://192.168.4.1/ | motion refused", f"# {PW} page"]:
        r = Parser().parse(torn)
        assert r.text is None and PW not in r.first and PW not in repr(r.fields)
