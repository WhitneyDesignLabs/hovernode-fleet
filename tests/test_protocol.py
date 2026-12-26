"""Protocol: the closed list of outgoing lines, full-pattern parsing (interface version 5), the setup password.

Real lines are copied exactly from the node repo's logs (CNC-fusion-bridge/projects/hoverboard-node/firmware/
node-fw-v2/logs/, read-only), with the logger's time stamp taken off. Each says which log and line it came from.
"""
import pytest

from hovernode_fleet import protocol
from hovernode_fleet.protocol import (ALLOWED_LINES, CFG_READ_KEYS, Parser, RefusedLine, build_line, cfg_set_text,
                                      text_problem)

# ---- v2.12b-t91 (interface 5), real ----------------------------------------------------------------------------
# 2026-12-20_t91_chip_S3-01.txt, "ready" section: S3-01 (LF) after its flash
ID_S301 = ('# id chip=D4:05:92:48:BD:30 fw=v2.12b-t91 iface=5 name="LF" machine="skid4" position="LF" side=left '
           'fwd_dir=F mode=serial unlock=0')
S_S301 = ("# status mode=pwm duty=0.0 tgt=0.0 cap=13.0 max=13.0 pos=0 dir=F out=pwm-ok rst=SW boot=3 | loop=off cpr=328 "
          "kp=2.60 ki=40.00 kv=9.10 d0=0.95 kpp=6.00 vmax=0.50 pdz=1 slew=400 ilim=0.00 kb=25.0 kbe=0.030 lgp=3.50 "
          "lgd=1500 lgw=60 | set=file v2 (save #27) | brake=off | sg=10.0/0.20/500 | in=serial sim=0 wifi=off | "
          "flt=0 stop=0 stops=0 unlock=0")
SAVED_S301 = "# cfg saved: /settings.json, save #27, schema 2, 1185 bytes"
# 2026-12-20_t91b_S3-02_post.log, idle in serial mode
R_SERIAL = ("R ms=2000 duty=0.0 tgt=0.0 cap=100.0 pos=0 cps=0 tps=0.00 | A e=0 d=- | B e=0 d=- | out=pwm-ok rst=SW "
            "boot=27 dir=F brk=0 in=serial sim=0 flt=0 stop=0 stops=0 vt=+0.000 en=- arm=- ph=- rx=- rxsame=- src=-")
# 2026-12-20_t91b_S3-02_hands.log line 2940, radio driving, frames changing
R_RUN_OK = ("R ms=1202197 duty=0.0 tgt=0.0 cap=100.0 pos=741 cps=0 tps=0.00 | A e=0 d=- | B e=0 d=- | out=pwm-ok rst=SW "
            "boot=26 dir=R brk=0 in=ibus sim=0 flt=0 stop=1 stops=2 vt=-0.020 en=1 arm=1 ph=run rx=ok rxsame=5 "
            "src=radio")
# same log, line 5433: driving at about 5 turns/s, frames unchanged 1.4 s
R_RUN_SAME = ("R ms=1271007 duty=32.0 tgt=0.0 cap=100.0 pos=-6132 cps=-1634 tps=-4.98 | A e=8268 d=55 | B e=8269 d=53 | "
              "out=pwm-ok rst=SW boot=26 dir=F brk=0 in=ibus sim=0 flt=0 stop=1 stops=2 vt=-6.012 en=1 arm=1 ph=run "
              "rx=same rxsame=1356 src=radio")
# same log, line 5595: brake to stop at 16 turns/s
R_BRAKE_REV = ("R ms=1274637 duty=0.0 tgt=0.0 cap=100.0 pos=-21086 cps=-5333 tps=-16.26 | A e=15745 d=65 | B e=15746 "
               "d=61 | out=pwm-ok rst=SW boot=26 dir=F brk=1 in=ibus sim=0 flt=0 stop=1 stops=2 vt=+0.000 en=1 arm=1 "
               "ph=brake-rev rx=ok rxsame=4 src=radio")
# same log, line 1795: a channel line
C_OK = "C ms=747212 rx=ok ch=1499,1501,1068,1500,1000,1000,1000,1000,1311,1133,1500,1500,1500,1000"
# same log, line 2941
L_RUN = "L 1202216 v tg=-27.3 v=0.0 w=0 p=741 pe=0.0 u=-1.48 I=-0.02 F fl=-"
# 2026-12-20_t91b_S3-02.log line 2
BOOT_V5 = ("# BOOT node-fw-v2 v2.12b-t91 esp32s3 | reset USB | boot 25 | speed pin GPIO6 before setup drove it: LOW (0 of "
           "64 samples high), output off, out signal 256 (plain GPIO) | driven low 8006 us after start | LEDC module reset")
# ---- v2.12-t91 (interface 5, the same line format), real: 2026-12-20_t91_S3-02_hands.log line 24453 and 27184
R_FAULT = ("R ms=2160040 duty=0.0 tgt=0.0 cap=100.0 pos=201471 cps=45 tps=0.14 | A e=228441 d=46 | B e=228425 d=33 | "
           "out=pwm-ok rst=SW boot=22 dir=F brk=0 in=ibus sim=0 flt=3 stop=1 stops=55 vt=+0.000 en=1 arm=0 "
           "ph=fault-brake rx=ok rxsame=4 src=radio")
C_LOST = "C ms=2822158 rx=lost ch=1500,1500,1069,1500,1000,1000,2000,1000,1311,1133,1500,1500,1500,2000"
CFG_SET_REPLY = "# cfg mode=ibus (in use; cfg save to keep)"       # line 19764
# ---- interface 4 (v2.11-t89 / v2.11b-t90): the R line's format is the same as version 5's. No v2.12 log has these.
# 2026-12-20_t90_S3-02_hands.log line 50952: the radio lost at 15 turns/s
R_LOST = ("R ms=1669141 duty=0.0 tgt=0.0 cap=100.0 pos=-139157 cps=-5000 tps=-15.24 | A e=179568 d=64 | B e=179562 "
          "d=60 | out=pwm-ok rst=SW boot=19 dir=F brk=1 in=ibus sim=0 flt=0 stop=10 stops=19 vt=+0.000 en=1 arm=0 "
          "ph=fault-brake rx=lost rxsame=807 src=radio")
# 2026-12-19_t89_S3-02_hands.log line 2535: the handover switch flipped (stop 18), USB commanding
R_USB = ("R ms=1105772 duty=0.0 tgt=0.0 cap=13.0 pos=10069 cps=0 tps=0.00 | A e=0 d=- | B e=0 d=- | out=pwm-ok rst=USB "
         "boot=4 dir=R brk=1 in=ibus sim=1 flt=0 stop=18 stops=6 vt=+0.000 en=1 arm=0 ph=fault-brake rx=ok rxsame=16 "
         "src=usb")
# 2026-12-20_t90_S3-02_hands.log line 74
IDENTIFY = "# identify: LED flashes white for 10 s"
# ---- v2.8-t82 (interface 2), real: S3-02 on the Pi (Task 2 report, exact)
ID_V2 = '# id chip=D4:05:92:40:EF:FC fw=v2.8-t82 iface=2 name="node" machine="" position="" side=left fwd_dir=F mode=serial'
R_V2 = ("R ms=2000 duty=0.0 tgt=0.0 cap=13.0 pos=0 cps=0 tps=0.00 | A e=0 d=- | B e=0 d=- | out=pwm-ok rst=USB "
        "boot=7 dir=F brk=0 in=serial sim=0 flt=0 stop=0 stops=0")


# ------------------------------------------------------------------------------------------- writing
@pytest.mark.parametrize("cmd", sorted(ALLOWED_LINES))
def test_allowed_lines_end_in_one_lf(cmd):
    line = build_line(cmd)
    assert line.data == (cmd + "\n").encode()
    assert line.data.count(b"\n") == 1 and b"\r" not in line.data


def test_the_reads_are_exactly_the_directive_s_list():
    assert ALLOWED_LINES == {"id", "stops"} | {f"cfg get {k}" for k in (
        "cpr", "name", "machine", "position", "side", "fwd_dir", "mode", "speed_max", "unlock", "ibus_thr",
        "ibus_steer", "ibus_enable", "ibus_range", "ibus_auto", "range_lo", "range_mid",
        "ibus_brake", "ibus_sw_on_us",                         # these two: Task 6 Part B
        "ibus_frozen_ms",                                      # Task 9 B4
        "cap", "kp", "ki", "kv", "d0", "sgp", "sgv", "sgd")}   # Task 10: asked of a version 7 node only
    assert "cfg get wifi_pass" not in ALLOWED_LINES


BAD = [
    "", " ", "\n", "\r", "\r\n", "  \t ",                       # empty lines are a stop on a node
    "k", "x", "X", "v 0.5", "v 0", "p 2", "pos 100", "wig", "rev", "stopcmp", "brakerev", "brakep",
    "brake on", "brake off", "z", "clear", "cap 13", "sim on", "s", "input", "inject ibus good",
    "cfg export", "cfg get wifi_pass", "wifi on", "cfg set wifi_pass abcdefgh", "cfg set kp 1", "cfg set mode pot", "cfg set mode", "cfg set mode ibus ", "cfg set mode  ibus",
    "cfg set mode IBUS", "cfg set mode serial\nk", "cfg set ibus_frozen_ms 0", "cfg set ibus_auto 6",
    "cfg set unlock true", "cfg load", "cfg defaults", "cfg factory confirm", "motor measure", "led white",
    "id ", " id", "id\n", "id\r", "id\nk", "ID", "cfg get  cpr", "cfg get cpr\n", "identify ", "cfg save ",
    "cfg set name", "cfg set name ", "cfg set name \"\"", "cfg set name " + "x" * 25, "cfg set position LFX12345678901234",
    'cfg set name a"b', "cfg set name a\\b", "cfg set name café", "cfg set name  LF", "cfg set name LF ",
    "cfg set name LF\nk", "cfg set name LF\rk", "cfg set Name LF", "cfg set  name LF",
]


@pytest.mark.parametrize("cmd", BAD)
@pytest.mark.parametrize("configure", [False, True])
def test_everything_else_is_refused(cmd, configure):
    with pytest.raises(RefusedLine):
        build_line(cmd, configure=configure)


@pytest.mark.parametrize("cmd", ["identify", "cfg save", "cfg set mode ibus", "cfg set mode serial", "cfg set name LF", "cfg set name left front 2",
                                 "cfg set machine skid4", 'cfg set machine ""', 'cfg set position ""',
                                 "cfg set position RR", "cfg set name " + "n" * 24, "cfg set position " + "p" * 16])
def test_configure_lines_only_when_configure_is_on(cmd):
    with pytest.raises(RefusedLine):
        build_line(cmd)                                  # read-only: refused
    assert build_line(cmd, configure=True).data == (cmd + "\n").encode()


def test_text_rules_are_the_node_s():
    assert text_problem("name", "") == "name: length 0, want 1..24 characters"
    assert text_problem("machine", "") is None and text_problem("position", "") is None
    assert text_problem("position", "x" * 17) == "position: length 17, want 0..16 characters"
    assert text_problem("name", 'a"b') == "only printable ASCII, no quotes or backslashes"
    assert text_problem("name", "a\tb") == "only printable ASCII, no quotes or backslashes"
    assert "space" in text_problem("name", " LF")
    assert text_problem("side", "left") is not None
    assert cfg_set_text("machine", "") == 'cfg set machine ""'
    assert cfg_set_text("name", "left front") == "cfg set name left front"
    with pytest.raises(RefusedLine):
        cfg_set_text("name", "")


def test_refuses_non_text():
    with pytest.raises(RefusedLine):
        build_line(b"id")


def test_no_motion_word_can_be_built():
    motion = {"k", "v", "p", "pos", "wig", "rev", "stopcmp", "brakerev", "brakep", "x", "brake", "inject", "sim"}
    for word in motion:
        for configure in (False, True):
            with pytest.raises(RefusedLine):
                build_line(word, configure=configure)
            with pytest.raises(RefusedLine):
                build_line(word + " 1", configure=configure)


def test_outline_only_from_build_line_is_what_transports_take():
    from hovernode_fleet.transport import check_outline
    with pytest.raises(TypeError):
        check_outline(b"k\n")
    with pytest.raises(TypeError):
        check_outline("k")
    assert check_outline(build_line("id")) == b"id\n"


# ------------------------------------------------------------------------------------------- reading
def test_real_v5_lines_parse_whole():
    p = Parser()
    i = p.parse(ID_S301).fields
    assert i["chip"] == "D4:05:92:48:BD:30" and i["fw"] == "v2.12b-t91" and i["iface"] == "5" and i["unlock"] == "0"
    assert (i["name"], i["machine"], i["position"], i["side"], i["fwd_dir"], i["mode"]) == \
        ("LF", "skid4", "LF", "left", "F", "serial")
    r = p.parse(R_SERIAL)
    assert r.kind == "R" and r.fields["boot"] == "27" and r.fields["mode"] == "serial"
    assert (r.fields["vt"], r.fields["en"], r.fields["ph"], r.fields["rx"], r.fields["src"]) == ("+0.000", "-", "-", "-", "-")
    r = p.parse(R_RUN_OK).fields
    assert (r["vt"], r["en"], r["arm"], r["ph"], r["rx"], r["rxsame"], r["src"]) == \
        ("-0.020", "1", "1", "run", "ok", "5", "radio")
    assert p.parse(R_RUN_SAME).fields["rx"] == "same" and p.parse(R_RUN_SAME).fields["rxsame"] == "1356"
    assert p.parse(R_BRAKE_REV).fields["ph"] == "brake-rev" and p.parse(R_BRAKE_REV).fields["tps"] == "-16.26"
    f = p.parse(R_FAULT).fields
    assert f["flt"] == "3" and f["ph"] == "fault-brake"
    assert p.parse(R_LOST).fields["rx"] == "lost" and p.parse(R_LOST).fields["stop"] == "10"
    u = p.parse(R_USB).fields
    assert u["src"] == "usb" and u["stop"] == "18" and u["sim"] == "1"
    c = p.parse(C_OK)
    assert c.kind == "C" and c.fields["rx"] == "ok" and c.fields["ch"][:3] == [1499, 1501, 1068] and len(c.fields["ch"]) == 14
    assert p.parse(C_LOST).fields["rx"] == "lost" and p.parse(C_LOST).fields["ch"][13] == 2000
    s = p.parse(S_S301)
    assert s.kind == "status" and s.fields["mode"] == "serial" and s.fields["loop"] == "off"
    assert (s.fields["sim"], s.fields["unlock"], s.fields["wifi"], s.fields["duty"]) == ("0", "0", "off", "0.0")
    assert p.parse(L_RUN).kind == "L" and p.parse(L_RUN).fields["tg"] == "-27.3"
    b = p.parse(BOOT_V5)
    assert b.kind == "boot" and b.fields["boot"] == "25" and b.fields["build"] == "v2.12b-t91"
    assert p.parse(IDENTIFY).kind == "identify"
    sv = p.parse(SAVED_S301)
    assert sv.kind == "saved" and sv.fields["save"] == "27"
    cs = p.parse(CFG_SET_REPLY)
    assert cs.kind == "cfg" and cs.fields == {"key": "mode", "value": "ibus", "set": True}
    assert p.parse("# cfg cpr=328").fields == {"key": "cpr", "value": "328"}
    assert p.parse("# cfg speed_max=1").fields["value"] == "1"


def test_refusals_parse_as_replies():
    # texts from the firmware's source (v2_cfg.ino cfgSetCmd and the cfg save branch; src/cfgschema.h cfgSetStr)
    p = Parser()
    r = p.parse("# cfg set refused: name: length 30, want 1..24 characters")
    assert r.kind == "set_refused" and r.fields["why"] == "name: length 30, want 1..24 characters" and r.text
    assert p.parse("# cfg set refused: only printable ASCII, no quotes or backslashes").kind == "set_refused"
    r = p.parse("# cfg save refused: loop off and duty 0 first (the wheel is being driven)")
    assert r.kind == "save_refused" and "being driven" in r.fields["why"]
    assert p.parse("# cfg save FAILED (file system)").kind == "save_refused"


def test_crlf_is_stripped():
    assert Parser().parse(ID_S301 + "\r").kind == "id"


def test_another_interface_version_is_not_parsed_further():
    p = Parser()
    # before `id` has answered, a v2.8 R line is just a line that does not match: dropped and counted
    assert p.parse(R_V2).kind == "torn"
    i = p.parse(ID_V2)
    assert i.kind == "id" and i.fields["iface"] == "2" and i.fields["unlock"] is None   # id still says who it is
    p.iface = 2
    for line in (R_V2, R_SERIAL, C_OK, L_RUN, S_S301):
        assert p.parse(line).kind == "unsupported", line
    assert p.parse(ID_S301).kind == "id"              # a reflashed node is noticed by its id
    p.iface = 5
    assert p.parse(R_SERIAL).kind == "R"


@pytest.mark.parametrize("torn", [
    R_SERIAL.replace("tps=0.00 ", ""),                 # a field lost
    R_SERIAL[:60],                                     # cut short
    R_SERIAL.replace("pos=0", "pos=", 1),
    R_SERIAL.replace(" src=-", ""),                    # a version 3 tail
    R_V2,                                              # a version 2 line: ends at stops=
    R_RUN_OK.replace("ph=run", "ph=running"),          # not a phase word
    R_RUN_OK.replace("rx=ok", "rx=good"),
    R_RUN_OK.replace("vt=-0.020", "vt=-0.02"),         # always three decimals and a sign
    R_RUN_OK.replace("vt=-0.020", "vt=0.020"),
    C_OK.replace(",1000", "", 1),                      # 13 channels
    C_OK + ",1500",                                    # 15 channels
    C_OK.replace("rx=ok ", ""),
    ID_S301.replace('name="LF" ', ""),
    ID_S301.replace(" unlock=0", ""),                  # version 5 always ends in unlock=
    ID_S301.replace("fw=v2.12b-t91 iface=5", "iface=5 fw=v2.12b-t91"),   # fixed order
    S_S301.replace(" unlock=0", ""),
    L_RUN.replace("v=0.0", "v=0.0 x"),
    "L 1512174 v tg=-164.0 v=-47.6",
    "# BOOT node-fw-v2",
    "# identify: LED flashes white for 1",
    "# cfg saved: /settings.json, save #27",
])
def test_torn_lines_are_dropped_not_half_used(torn):
    p = Parser().parse(torn)
    assert p.kind == "torn" and p.fields is None and p.text is None


def test_other_lines_counted_by_kind_not_parsed():
    p = Parser()
    for line, first in [("# stop (x)", "# stop"), ("# ? bogus", "# ?"), ("ESP-ROM:esp32s3-20210327", "(ROM banner)"),
                        ("# cfg get: foo is not a setting", "# cfg"), ("# BOOT held 3 s", "# BOOT held"),
                        ('# cfg set: usage cfg set <key> <value> ("" for an empty text)', "# cfg"),
                        ("# cfg kpp=6.00", "# cfg"), ("garbage", "(unrecognised)")]:
        r = p.parse(line)
        assert r.kind == "other" and r.first == first and r.text is None, line


def test_plain_hash_lines_for_the_card():
    p = Parser()
    # drive events: for people, not parsed (contract section 8); shown as they are
    line = "# drive: STOP (signal lost (flagged)): duty 0, brake until still; throttle to neutral to re-arm | t=563845 ms"
    assert p.parse(line).plain == line
    assert p.parse("# stop (x)").plain == "# stop (x)"
    for withheld in ["# wifi off (usb)", "# web: settings file downloaded (without the setup password)",
                     "# BOOT held 10 s: setup password back to the default (hovernode), saved; nothing else changed",
                     "# (other) thing", "# drive: something about 192.168.4.1", "# cfg kp=1.55"]:
        r = p.parse(withheld)
        assert r.plain is None, withheld


def test_code_words():
    assert protocol.fault_words(5) == "stalled at cap"
    assert protocol.stop_words(10) == "radio input lost or not valid"
    assert protocol.stop_words(11) == "enable switch or channel off"
    assert protocol.stop_words(18) == "radio handover switch changed"
    assert protocol.stop_words(19) == "motor measure stopped itself on a finding"
    assert "not in contract v5" in protocol.stop_words(42)


def test_rx_words_never_say_link_ok():
    assert protocol.rx_text("ok", 5) == "frames changing"
    assert protocol.rx_text("same", 2500) == "unchanged for 2.5 s"
    assert protocol.rx_text("lost", 800) == "LOST"
    assert "FROZEN" in protocol.rx_text("frozen", 4000)
    assert all("link ok" not in protocol.rx_text(w, 0).lower() for w in protocol.RX_WORDS)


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
    assert r.kind == "secret" and r.text is None and r.plain is None and PW not in repr(r)


def test_export_block_withheld_whatever_it_holds():
    p = Parser()
    block = ["# cfg export begin /settings.json 1074 bytes (the file as saved; it holds the setup password)",
             '{"schema":2,"name":"node",', f'"wifi_pass":"{PW}",', "R looks like a line", "# cfg cpr=328",
             "# stop (x)", "# cfg export end"]
    out = [p.parse(x) for x in block]
    assert all(o.kind == "secret" and o.text is None and o.plain is None for o in out)
    assert p.parse("# cfg cpr=328").kind == "cfg"      # back to normal after the end line


def test_torn_password_line_keeps_nothing():
    # A torn copy can lose its keywords and keep the password: no raw text and no first word may survive.
    for torn in [f"# wifi oSETUP MODE, access point HoverNode-EFFC, {PW}, page http://192.168.4.1/",
                 f"{PW}, page http://192.168.4.1/ | motion refused", f"# {PW} page",
                 f"# drive: armed{PW}, page http://192.168.4.1/", f"# stop (x){PW} access point"]:
        r = Parser().parse(torn)
        assert r.text is None and r.plain is None and PW not in r.first and PW not in repr(r.fields)
