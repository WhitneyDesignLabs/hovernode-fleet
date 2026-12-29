"""The node's USB text protocol, as far as the fleet program uses it (NODE-INTERFACE.md version 5, v2.12b-t91, version 7,
v2.14a-t104, version 9, v2.16-t106, and version 10, v2.17-t111).

Two jobs, and nothing else:
- read: classify each incoming line and parse it against its *full* pattern;
- write: build the only lines the fleet program may send (a closed list).

Nothing here knows about ports or threads.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# The interface versions this core speaks; a node reporting another one is counted, not parsed further. 5: the spare
# (S3-02, v2.12b). 7: v2.14a. 9: the four skid4 chips since 27 Dec 2026 (v2.16); its data lines are version 7's, its replies
# have other texts (contract section 16). 10: v2.17 (section 17): a speed-loop fault stops the wheel without latching, and the R
# line ends in last= faults= tries=. Not 6: on the chips for a morning only. Not 8: no node will ever answer it.
SUPPORTED_IFACES = (5, 7, 9, 10)
IFACE_WORDS = ", ".join(str(v) for v in SUPPORTED_IFACES[:-1]) + f" and {SUPPORTED_IFACES[-1]}"
STOP_LIST_IFACES = frozenset({7, 9, 10})  # the versions that know `stops`
FAULT_TAIL_IFACES = frozenset({10})       # the versions whose R line ends in last= faults= tries=

# --------------------------------------------------------------------------------------------------- writing
# The closed list. No `k`, no duty and no position command can be built at all. A speed (`v`) and a stop (`x`) can be
# built only with a drive limit, which exists only with --drive and only for a chip on config/drive.json (Task 9).
#
# Reads: identity, and the settings the page needs to place a node and to label the transmitter. Never wifi_pass.
CFG_READ_KEYS = ("cpr", "name", "machine", "position", "side", "fwd_dir", "mode", "speed_max", "unlock",
                 "ibus_thr", "ibus_steer", "ibus_enable", "ibus_range", "ibus_auto", "range_lo", "range_mid",
                 "ibus_brake", "ibus_sw_on_us", "ibus_frozen_ms")
# Also read from a node of version 7 or later: the saved push limit, the gains and the stall guard's numbers.
CFG_READ_KEYS_V7 = ("cap", "kp", "ki", "kv", "d0", "sgp", "sgv", "sgd")
# `stops` prints the last 16 stops. A plain read in the source too (v2.14a node-fw-v2.ino handleLine): answered before
# anything that can refuse, stop or change the drive; it does not feed the watchdog; stopListCmd only prints.
STOPS_LINE = "stops"
READ_LINES = frozenset({"id", STOPS_LINE} | {f"cfg get {k}" for k in CFG_READ_KEYS + CFG_READ_KEYS_V7})
# `s` prints one status line and changes nothing; since version 2 it does not feed the watchdog. It is not among the reads above: only the
# finer recording asks it, at most ten times a second, which the node side has tried; faster never (NODE-INTERFACE.md, section 8).
STATUS_LINE = "s"
ALLOWED_LINES = READ_LINES        # the reads; what a --read-only program can send

# Configure (off with --read-only): Identify, the three text settings, mode serial or ibus, and save (the page asks for
# a confirm before mode and save).
MODES = ("serial", "ibus")          # never pot: no machine of ours has one
CONFIGURE_FIXED = frozenset({"identify", "cfg save"} | {f"cfg set mode {m}" for m in MODES})
TEXT_KEYS = {"name": (1, 24), "machine": (0, 16), "position": (0, 16)}   # the contract's lengths
_CFG_SET_TEXT = re.compile(r"^cfg set (name|machine|position) (.*)$", re.S)
STOP_LINE = "x"
_V_LINE = re.compile(r"v (-?[0-9]{1,2}\.[0-9]{3})")


class RefusedLine(ValueError):
    """Raised for any outgoing line that is not on the closed list."""


@dataclass(frozen=True)
class OutLine:
    """An outgoing line, already checked. Only build_line() makes one."""
    text: str
    data: bytes


def text_problem(key: str, text: str) -> str | None:
    """Why `text` cannot be sent as the value of name, machine or position; None if it can.

    The node's own rules (src/cfgschema.h: length, printable ASCII, no quote or backslash), plus one of ours: no space
    at either end, because the node drops it (it trims the line and skips spaces before the value).
    """
    if key not in TEXT_KEYS:
        return f"{key} is not a text setting the fleet program may set"
    if not isinstance(text, str):
        return "not text"
    lo, hi = TEXT_KEYS[key]
    if not lo <= len(text) <= hi:
        return f"{key}: length {len(text)}, want {lo}..{hi} characters"
    for ch in text:
        if not 32 <= ord(ch) <= 126 or ch in '"\\':
            return "only printable ASCII, no quotes or backslashes"
    if text != text.strip(" "):
        return "no space at the start or the end (the node would drop it)"
    return None


def cfg_set_text(key: str, text: str) -> str:
    """The `cfg set` line for a text setting. An empty text is sent as "" (the contract's form). Raises RefusedLine."""
    why = text_problem(key, text)
    if why:
        raise RefusedLine(why)
    return f"cfg set {key} {text if text else chr(34) * 2}"


def v_line(wire_tps: float) -> str:
    """`v <turns/s, wire sign, three decimals>`; build_line() still checks it."""
    x = round(float(wire_tps), 3)
    return f"v {x if x else 0.0:.3f}"         # never "-0.000"


def build_line(cmd: str, configure: bool = False, drive_limit: float | None = None, asking: bool = False) -> OutLine:
    """The one place that builds outgoing lines: checks `cmd` against the closed list, ends it with one LF.

    configure=False: the reads only. configure=True adds identify, cfg set name|machine|position <text>, cfg set mode
    serial|ibus, cfg save.
    drive_limit (turns/s): adds `x` and `v <number>` with three decimals and a magnitude of at most the limit.
    asking: adds the status question `s`, for the finer recording (NodeLink.ask_step) and nothing else.
    """
    if not isinstance(cmd, str):
        raise RefusedLine(f"not text: {cmd!r}")
    if cmd == "" or cmd.strip() == "":
        raise RefusedLine("an empty line is a stop on a node: never sent")
    if "\n" in cmd or "\r" in cmd:
        raise RefusedLine("one line only")
    ok = cmd in READ_LINES or (asking and cmd == STATUS_LINE)
    if not ok and configure:
        if cmd in CONFIGURE_FIXED:
            ok = True
        else:
            m = _CFG_SET_TEXT.match(cmd)
            if m:
                key, value = m.group(1), m.group(2)
                text = "" if value == '""' else value
                if value == "" or text_problem(key, text):
                    raise RefusedLine(f"refused: {cmd!r}: {text_problem(key, text) or 'no value'}")
                ok = True
    if not ok and drive_limit is not None:
        m = _V_LINE.fullmatch(cmd)
        if m and abs(float(m.group(1))) > drive_limit + 1e-9:
            raise RefusedLine(f"refused: {cmd!r}: above this program's limit of {drive_limit:g} turns/s")
        ok = cmd == STOP_LINE or (m is not None and cmd != "v -0.000")
    if not ok:  # exact match: no extra spaces, no CR or LF inside, no other words
        raise RefusedLine(f"not on the closed list{'' if configure else ' (read-only)'}: {cmd!r}")
    return OutLine(cmd, (cmd + "\n").encode("ascii"))


# --------------------------------------------------------------------------------------------------- reading
NUM = r"-?\d+(?:\.\d+)?"
SNUM = r"[+-]?\d+(?:\.\d+)?"
S1, S3 = r"[+-]\d+\.\d", r"[+-]\d+\.\d{3}"        # %+.1f and %+.3f
CHIP = r"[0-9A-F]{2}(?::[0-9A-F]{2}){5}"
PH_WORDS = ("idle", "run", "brake-rev", "stop-brake", "hold", "brake-held", "fault-brake")
RX_WORDS = ("none", "lost", "frozen", "same", "ok")
_PH = "|".join(re.escape(w) for w in PH_WORDS)
_RX = "|".join(RX_WORDS)

# Full-line patterns, from the firmware's printf formats (node-fw-v2.ino, v2_cfg.ino, src/nodeiface.h, v2.12b-t91; the
# version 7 lines from v2.14a-t104: v2_stops.ino, src/stoplist.h).
PATTERNS = {
    # R ms=%lu duty=%.1f tgt=%.1f cap=%.1f pos=%d cps=%.0f tps=%.2f | A e=%lu d=%s | B e=%lu d=%s | out=%s rst=%s
    #   boot=%lu dir=%c brk=%d in=%s sim=%d flt=%d stop=%d stops=%lu
    #   + formatDriveTail: vt=%+.3f en= arm= ph= rx= rxsame= src=   ('-' where the mode has no such fact)
    #   + version 10, formatFaultTail: last=%d faults=%lu tries=%d  (there or not is checked against the version, in parse)
    "R": re.compile(
        rf"^R ms=(?P<ms>\d+) duty=(?P<duty>{NUM}) tgt=(?P<tgt>{NUM}) cap=(?P<cap>{NUM}) pos=(?P<pos>-?\d+)"
        rf" cps=(?P<cps>{NUM}) tps=(?P<tps>{NUM}) \| A e=\d+ d=\S+ \| B e=\d+ d=\S+ \| out=(?P<out>\S+)"
        rf" rst=(?P<rst>[A-Z0-9_]+) boot=(?P<boot>\d+) dir=(?P<dir>[FR]) brk=(?P<brk>[01])"
        rf" in=(?P<mode>serial|pot|ibus) sim=(?P<sim>[01]) flt=(?P<flt>\d+) stop=(?P<stop>\d+) stops=(?P<stops>\d+)"
        rf" vt=(?P<vt>[+-]\d+\.\d{{3}}) en=(?P<en>[01-]) arm=(?P<arm>[01-]) ph=(?P<ph>{_PH}|-)"
        rf" rx=(?P<rx>{_RX}|-) rxsame=(?P<rxsame>\d+|-) src=(?P<src>radio|usb|-)"
        r"(?: last=(?P<last>\d+) faults=(?P<faults>\d+) tries=(?P<tries>\d+))?$"),
    # L %lu %s tg=%.1f v=%.1f w=%.0f p=%d pe=%.1f u=%+.2f I=%+.2f %c fl=%s
    "L": re.compile(
        rf"^L (?P<ms>\d+) (?P<loop>v|pos|wig|off) tg=(?P<tg>{NUM}) v=(?P<v>{NUM}) w=(?P<w>{NUM}) p=(?P<p>-?\d+)"
        rf" pe=(?P<pe>{NUM}) u=(?P<u>{SNUM}) I=(?P<i>{SNUM}) (?P<dir>[FR]) fl=(?P<fl>\S+)$"),
    # C ms=%lu rx=%s ch=%u,%u,...   (radio mode, every ibus_line_ms; 14 channels in us, 0 before any frame)
    "C": re.compile(rf"^C ms=(?P<ms>\d+) rx=(?P<rx>{_RX}) ch=(?P<ch>\d{{1,4}}(?:,\d{{1,4}}){{13}})$"),
    # # id chip=%02X:... fw=%s iface=%d name="%s" machine="%s" position="%s" side=%s fwd_dir=%c mode=%s unlock=%d
    # (` unlock=` since version 4: optional here so that an older node still says which version it speaks)
    "id": re.compile(
        rf'^# id chip=(?P<chip>{CHIP}) fw=(?P<fw>\S+) iface=(?P<iface>\d+) name="(?P<name>[^"]*)"'
        rf' machine="(?P<machine>[^"]*)" position="(?P<position>[^"]*)" side=(?P<side>left|right)'
        rf' fwd_dir=(?P<fwd_dir>[FR]) mode=(?P<mode>serial|pot|ibus)(?: unlock=(?P<unlock>[01]))?$'),
    # # status mode=%s duty= ... | loop=%s cpr=%d <gains> | set=%s | brake=%s | sg=%s | in=%s sim=%d wifi=%s
    #   | flt=%d stop=%d stops=%lu unlock=%d        (the reply to `s`; the core does not send it, the bench tools do)
    "status": re.compile(
        rf"^# status mode=(?P<outmode>\S+) duty=(?P<duty>{NUM}) tgt=(?P<tgt>{NUM}) cap=(?P<cap>{NUM})"
        rf" max=(?P<max>{NUM}) pos=(?P<pos>-?\d+) dir=(?P<dir>[FR]) out=(?P<out>\S+) rst=(?P<rst>[A-Z0-9_]+)"
        rf" boot=(?P<boot>\d+) \| loop=(?P<loop>off|v|pos|wig) cpr=(?P<cpr>\d+) [^|]* \| set=(?P<set>[^|]*)"
        rf" \| brake=(?P<brake>off|ON) \| sg=\S+ \| in=(?P<mode>serial|pot|ibus) sim=(?P<sim>[01])"
        rf" wifi=(?P<wifi>off|on|client) \| flt=(?P<flt>\d+) stop=(?P<stop>\d+) stops=(?P<stops>\d+)"
        rf" unlock=(?P<unlock>[01])$"),
    # # cfg %s=%s   (the reply to cfg get; `cfg set` replies end in " (in use; cfg save to keep)")
    "cfg": re.compile(r"^# cfg (?P<key>[a-z_0-9]+)=(?P<value>[^\r\n]*)$"),
    # replies to the configure commands (v2_cfg.ino, node-fw-v2.ino)
    "identify": re.compile(r"^# identify: LED flashes white for 10 s$"),
    "set_refused": re.compile(r"^# cfg set refused: (?P<why>.+)$"),
    "saved": re.compile(r"^# cfg saved: (?P<path>\S+), save #(?P<save>\d+), schema (?P<schema>\d+), (?P<bytes>\d+) bytes$"),
    "save_refused": re.compile(r"^# cfg save (?:refused: (?P<why>.+)|FAILED \((?P<failed>[^)]*)\))$"),
    # # BOOT %s %s | reset %s | boot %lu | speed pin ...
    "boot": re.compile(
        r"^# BOOT (?P<fw>\S+) (?P<build>\S+) (?P<chiptype>\S+) \| reset (?P<reset>\S+) \| boot (?P<boot>\d+) \| .+$"),
    # version 7: one line when a stop is counted, and the list `stops` prints
    "stop_logged": re.compile(
        rf"^# STOP LOGGED n=(?P<n>\d+) code=(?P<code>\d+) \((?P<why>[^()]*)\) flt=(?P<flt>\d+) part=(?P<part>[A-C-])"
        rf" duty=(?P<duty>{S1}) vt=(?P<vt>{S3}) v=(?P<v>{S3}) \| t=(?P<ms>\d+) ms$"),
    "stops_head": re.compile(
        r"^# stops list n=(?P<count>\d+) total=(?P<total>\d+) start=(?P<start>\d+) saved=(?P<saved>[01])"
        r" \| newest first; duty and speeds signed as on the R line$"),
    "stops_item": re.compile(
        rf"^# stoplist i=(?P<i>\d+) n=(?P<n>\d+) boot=(?P<boot>\d+) ms=(?P<ms>\d+) code=(?P<code>\d+) flt=(?P<flt>\d+)"
        rf" duty=(?P<duty>{S1}) vt=(?P<vt>{S3}) v=(?P<v>{S3}) mode=(?P<mode>serial|pot|ibus|\?) sim=(?P<sim>[01])"
        rf" part=(?P<part>[A-C-]) why=\"(?P<why>[^\"]*)\"$"),
    "stops_end": re.compile(r"^# stops end$"),
    # version 6 and 7: the program hung (the first form: it came back by itself; the others: in the lines of a start)
    "hang": re.compile(
        rf"^# (?:HANG: loop\(\) stood still for (?P<stood>\d+) ms .+; stopped, safe start needed"
        rf"|(?P<driven>HANG|RESTART) with the wheel driven: reset (?P<reset>\S+) \| duty {S1} % target {S3} speed {S3}"
        rf" turns/s mode \d(?: \(sim\))? \| .+"
        rf"|(?P<idle>HANG) at speed output 0: loop\(\) stood still, the chip was restarted; last part finished: .+)$"),
}

# How each kind of line starts. A line that starts like one of these but does not match its whole pattern is torn.
# Order matters: the longer starts first.
STARTS = (
    ("R", "R "),
    ("L", "L "),
    ("C", "C "),
    ("id", "# id "),
    ("status", "# status "),
    ("identify", "# identify:"),
    ("set_refused", "# cfg set refused:"),
    ("saved", "# cfg saved:"),
    ("save_refused", "# cfg save "),
    ("cfg", "# cfg "),
    ("boot", "# BOOT "),
    ("stop_logged", "# STOP LOGGED "),
    ("stops_head", "# stops list "),
    ("stops_item", "# stoplist "),
    ("stops_end", "# stops end"),
    ("hang", "# HANG"),
    ("hang", "# RESTART with the wheel driven"),
)
# Kinds whose lines carry the node's data; from a node of another interface version they are counted, not parsed.
VERSIONED_KINDS = frozenset({"R", "L", "C", "status", "stop_logged", "stops_head", "stops_item", "stops_end"})

# The cfg keys whose value the fleet program reads. Any other `# cfg key=value` line is counted, not used.
CFG_KEYS = frozenset(CFG_READ_KEYS + CFG_READ_KEYS_V7)

# --- the setup password (firmware v2_wifi.ino and v2_cfg.ino) ---------------------------------------------
# 1. "# wifi on (<by>): SETUP MODE, access point <ap>, WPA2 password <pw>, page http://..." at every start of setup
#    mode (also from the BOOT button, so it can come without anything being sent);
# 2. "# cfg wifi_pass=<pw>", the reply to `cfg get wifi_pass`;
# 3. everything between "# cfg export begin ..." and "# cfg export end".
# A torn copy of (1) may have lost its keywords and kept the password, so the reader never keeps the raw text
# of any line that did not match a known safe pattern, or pass the stricter test for plain `#` lines (see Parser).
_SECRET_HINT = re.compile(r"password|wifi_pass|psk|WPA2", re.I)
_CFG_KEY_START = re.compile(r"^# cfg [a-z_0-9]+=")
EXPORT_BEGIN = "# cfg export begin"
EXPORT_END = "# cfg export end"
SETUP_ON = re.compile(r"^# wifi on \(")
SETUP_OFF = re.compile(r"^# wifi off")
# A plain `#` line is shown on the page only if none of these is in it (anything near setup mode is withheld).
_PLAIN_WITHHOLD = re.compile(r"password|wifi|psk|WPA|SETUP|access point|192\.168\.4\.|export|secret", re.I)

# --- the codes (contract section 5, source src/nodeiface.h) ------------------------------------------------
FAULT_WORDS = {
    0: "none",
    1: "count lost",
    2: "quadrature error burst",
    3: "runaway",
    4: "wrong direction",
    5: "stalled at cap",
    6: "speed output fault (restart only)",
    9: "unknown speed-loop fault",
}
STOP_WORDS = {
    0: "no stop since boot",
    1: "x or an empty line on USB",
    2: "USB watchdog (no k or motion command for 1 s)",
    3: "another USB command while a loop or test ran",
    4: "a USB brake command",
    5: "the stall guard",
    6: "a speed-loop fault",
    7: "the speed output failed, or the loop could not start",
    8: "ended by itself (p 0, or a test finished)",
    10: "radio input lost or not valid",
    11: "enable switch or channel off",
    12: "a brake input that is a stop",
    13: "settings changed",
    14: "setup mode",
    15: "the page: STOP, or a second page armed",
    16: "the page: ARM switched off",
    17: "the page: no heartbeat for 500 ms",
    18: "radio handover switch changed",
    19: "motor measure stopped itself on a finding",
    20: "stalled at the driving limit (not latched: ready again with the stick at neutral)",
    21: "turned backwards against the drive (not latched: ready again with the stick at neutral)",
    22: "THE NODE'S PROGRAM HUNG with the wheel driven (its speed output was cut)",
    23: "the chip restarted with the wheel driven",
    99: "unknown reason",
}
STOP_HANG, STOP_RESTART = 22, 23
STOP_FAULT = 6
# The stops a wheel makes by itself while it is driven: the stall guard, a speed-loop fault, stalled, turned backwards. Each has its
# fault number on the stop line; on version 10 faults= counts them all but the stall guard.
OWN_STOPS = frozenset({5, STOP_FAULT, 20, 21})
LOCKS_AT_THREE = frozenset({1, 2, 3})    # version 10: the third stop for the same one of these within a minute latches
RUNAWAY_PART = {"A": "pushed its way", "B": "gaining speed", "C": "holding speed"}     # part= of a runaway
PH_TEXT = {
    "idle": "idle",
    "run": "driving",
    "brake-rev": "braking (reversal)",
    "stop-brake": "brake after a stop",
    "hold": "brake held at neutral",
    "brake-held": "brake input held",
    "fault-brake": "stopped: fault or lost input",
}


def fault_words(code: int | None) -> str:
    if code is None:
        return "-"
    return FAULT_WORDS.get(code, f"code {code} (not in contract v{IFACE_WORDS})")


def stop_words(code: int | None) -> str:
    if code is None:
        return "-"
    return STOP_WORDS.get(code, f"code {code} (not in contract v{IFACE_WORDS})")


def own_stop_words(code: int, flt: int) -> str:
    """One of a wheel's own stops, short: the fault by its name."""
    return {5: "stall guard", 20: "stalled at the driving limit", 21: "turned backwards against the drive"}.get(code) or fault_words(flt)


def fault_text(code: int) -> str:
    """A fault for a person: its number, its words, and what a count fault means."""
    return f"fault {code}, {fault_words(code)}" + (" (its encoder can not be trusted)" if code in (1, 2) else "")


# The node's answer to a `v` while USB has the wheel, whole: taken, or dropped because the drive is not armed. Version 9 writes
# "=" before the number, so that no piece of its own text is a command.
V_REPLY = re.compile(r"^# v =?[+-]\d+\.\d{3} (?:turns/s \(radio handover: USB drives[^()]*\)|dropped: .+)$")
UNKNOWN_LINE = re.compile(r"^# \? (?P<line>.*)$")


def not_known(text: str) -> tuple[str, ...]:
    """What the node says it did not know: `# ? <line>`, and from version 9 `# ? <line> ?`. Both readings, the likelier one
    first, because the line itself may end in a question mark. Empty: `text` is no such reply."""
    m = UNKNOWN_LINE.match(text)
    if not m:
        return ()
    line = m["line"]
    return (line[:-2], line) if line.endswith(" ?") else (line,)


def rx_text(rx: str | None, rxsame_ms: int | None) -> str:
    """The radio link in the contract's sense (section 5). Never "link OK": `ok` only means frames are changing."""
    if rx is None or rx == "-":
        return "-"
    if rx == "ok":
        return "frames changing"
    if rx == "same":
        return f"unchanged for {(rxsame_ms or 0) / 1000:.1f} s"
    if rx == "lost":
        return "LOST"
    if rx == "frozen":
        return "FROZEN (frames identical while driving)"
    if rx == "none":
        return "no frame since radio mode began"
    return rx


RX_BAD = frozenset({"lost", "frozen", "none"})


# --------------------------------------------------------------------------------------------------- parser
@dataclass
class Parsed:
    kind: str                 # R, L, C, id, status, cfg, identify, set_refused, saved, save_refused, boot,
    #                           stop_logged, stops_head, stops_item, stops_end, hang, other, secret, torn, unsupported
    fields: dict | None = None
    text: str | None = None   # the raw line, kept only for lines that matched a known safe pattern
    first: str = ""           # the first word, kept for counting lines of other kinds
    torn_kind: str | None = None
    plain: str | None = None  # an `other` `#` line that passed the strict filter, as plain text for the page


# Lines of other kinds are counted by their first word, but only a word from these lists is kept: any other
# first word might be a piece of a torn line, and a torn setup-mode line can start with part of the password.
_KNOWN_REPLY_WORDS = frozenset(
    "status input loop stop drive brake settings node-fw-v2 cfg wifi sim inject identify refused v p fault clear "
    "zeroed cap STALL LOOP ? web lpdiag lpgap rq looptime preset enctest rev stopcmp brakerev brakep dir id "
    "watchdog x z k s r handover led motor speed usbstat kp ki kv d0 kpp pdz cpr".split())
_KNOWN_DATA_WORDS = frozenset({"S", "M", "P", "T", "E", "IB", "BP"})


def _first_word(line: str) -> str:
    w = line.split(" ", 2)
    if line.startswith("# ") and len(w) > 1:
        word = w[1].rstrip(":").split("=")[0]      # version 9: "# kp=1.550" was "# kp 1.550"
        return "# " + word if word in _KNOWN_REPLY_WORDS else "# (other)"
    if w[0] in _KNOWN_DATA_WORDS:
        return w[0]
    if line.startswith(("ESP-ROM:", "Build:", "rst:0x", "Saved PC:", "SPIWP:", "mode:", "load:0x", "entry 0x")):
        return "(ROM banner)"
    return "(unrecognised)"


def plain_hash_line(line: str) -> str | None:
    """A `#` line the page may show as it is: starts with a known word, printable, nothing near the setup password."""
    first = _first_word(line)
    if not first.startswith("# ") or first == "# (other)" or first == "# wifi":
        return None
    if _PLAIN_WITHHOLD.search(line) or any(not 32 <= ord(c) <= 126 for c in line):
        return None
    return line


class Parser:
    """Parses one node's lines. Keeps the little state that needs: being inside a `cfg export` block, and the
    interface version the node said it speaks (`iface`, set by the link once `id` has answered)."""

    def __init__(self):
        self.in_export = False
        self.iface: int | None = None

    def parse(self, line: str) -> Parsed:
        line = line.rstrip("\r")
        # A whole export block is secret, whatever its lines look like.
        if self.in_export:
            if line.startswith(EXPORT_END):
                self.in_export = False
            return Parsed("secret", first="(export)")
        if line.startswith(EXPORT_BEGIN):
            self.in_export = True
            return Parsed("secret", first="(export)")
        if SETUP_ON.match(line):
            return Parsed("secret", {"setup": True}, first="# wifi on")
        if line.startswith("# cfg wifi_pass") or _SECRET_HINT.search(line):
            return Parsed("secret", first="(secret)")

        if line.startswith("# BOOT held"):      # the BOOT button held 3 s or 10 s (v2_wifi.ino); not a boot line
            return Parsed("other", first="# BOOT held")
        for kind, start in STARTS:
            if not line.startswith(start):
                continue
            if kind in VERSIONED_KINDS and self.iface is not None and self.iface not in SUPPORTED_IFACES:
                return Parsed("unsupported", first=start.strip())
            if kind == "cfg" and not _CFG_KEY_START.match(line):
                break                               # "# cfg import: ...", usage lines: other
            m = PATTERNS[kind].match(line)
            if not m:
                return Parsed("torn", first=start.strip(), torn_kind=kind)
            f = m.groupdict()
            if kind == "id" and int(f["iface"]) in SUPPORTED_IFACES and f["unlock"] is None:
                return Parsed("torn", first=start.strip(), torn_kind=kind)   # they all end in unlock=
            if kind == "R" and self.iface is not None and (f["last"] is not None) != (self.iface in FAULT_TAIL_IFACES):
                return Parsed("torn", first=start.strip(), torn_kind=kind)   # cut off exactly before its last words
            if kind == "cfg":
                if f["value"].endswith(" (in use; cfg save to keep)"):
                    f["value"] = f["value"][: -len(" (in use; cfg save to keep)")]
                    f["set"] = True
                if f["key"] not in CFG_KEYS:
                    return Parsed("other", first="# cfg")
            if kind == "C":
                f["ch"] = [int(x) for x in f["ch"].split(",")]
            return Parsed(kind, f, text=line, first=start.strip())
        if SETUP_OFF.match(line):
            return Parsed("other", {"setup": False}, first="# wifi off")
        return Parsed("other", first=_first_word(line), plain=plain_hash_line(line))
