"""The node's USB text protocol, as far as the fleet program uses it (NODE-INTERFACE.md version 2).

Two jobs, and nothing else:
- read: classify each incoming line and parse it against its *full* pattern;
- write: build the only lines the fleet program may send (a closed list).

Nothing here knows about ports or threads.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# --------------------------------------------------------------------------------------------------- writing
# The closed list. In this stage the fleet program watches: no motion command and no `k` can be built at all.
ALLOWED_LINES = frozenset({
    "id",
    "cfg get cpr",
    "cfg get name",
    "cfg get machine",
    "cfg get position",
})


class RefusedLine(ValueError):
    """Raised for any outgoing line that is not on the closed list."""


@dataclass(frozen=True)
class OutLine:
    """An outgoing line, already checked. Only build_line() makes one."""
    text: str
    data: bytes


_BUILD_TOKEN = object()


def build_line(cmd: str) -> OutLine:
    """The one place that builds outgoing lines: checks `cmd` against the closed list, ends it with one LF."""
    if not isinstance(cmd, str):
        raise RefusedLine(f"not text: {cmd!r}")
    if cmd == "" or cmd.strip() == "":
        raise RefusedLine("an empty line is a stop on a node: never sent")
    if cmd not in ALLOWED_LINES:  # exact match: no extra spaces, no CR or LF inside, no other words
        raise RefusedLine(f"not on the closed list: {cmd!r}")
    return OutLine(cmd, (cmd + "\n").encode("ascii"))


# --------------------------------------------------------------------------------------------------- reading
NUM = r"-?\d+(?:\.\d+)?"
SNUM = r"[+-]?\d+(?:\.\d+)?"
CHIP = r"[0-9A-F]{2}(?::[0-9A-F]{2}){5}"

# Full-line patterns, from the firmware's printf formats (node-fw-v2.ino, v2_cfg.ino, src/nodeiface.h).
PATTERNS = {
    # R ms=%lu duty=%.1f tgt=%.1f cap=%.1f pos=%d cps=%.0f tps=%.2f | A e=%lu d=%s | B e=%lu d=%s | out=%s rst=%s
    #   boot=%lu dir=%c brk=%d in=%s sim=%d flt=%d stop=%d stops=%lu
    "R": re.compile(
        rf"^R ms=(?P<ms>\d+) duty=(?P<duty>{NUM}) tgt=(?P<tgt>{NUM}) cap=(?P<cap>{NUM}) pos=(?P<pos>-?\d+)"
        rf" cps=(?P<cps>{NUM}) tps=(?P<tps>{NUM}) \| A e=\d+ d=\S+ \| B e=\d+ d=\S+ \| out=(?P<out>\S+)"
        rf" rst=(?P<rst>[A-Z0-9_]+) boot=(?P<boot>\d+) dir=(?P<dir>[FR]) brk=(?P<brk>[01])"
        rf" in=(?P<mode>serial|pot|ibus) sim=(?P<sim>[01]) flt=(?P<flt>\d+) stop=(?P<stop>\d+) stops=(?P<stops>\d+)$"),
    # L %lu %s tg=%.1f v=%.1f w=%.0f p=%d pe=%.1f u=%+.2f I=%+.2f %c fl=%s
    "L": re.compile(
        rf"^L (?P<ms>\d+) (?P<loop>v|pos|wig|off) tg=(?P<tg>{NUM}) v=(?P<v>{NUM}) w=(?P<w>{NUM}) p=(?P<p>-?\d+)"
        rf" pe=(?P<pe>{NUM}) u=(?P<u>{SNUM}) I=(?P<i>{SNUM}) (?P<dir>[FR]) fl=(?P<fl>\S+)$"),
    # # id chip=%02X:... fw=%s iface=%d name="%s" machine="%s" position="%s" side=%s fwd_dir=%c mode=%s
    "id": re.compile(
        rf'^# id chip=(?P<chip>{CHIP}) fw=(?P<fw>\S+) iface=(?P<iface>\d+) name="(?P<name>[^"]*)"'
        rf' machine="(?P<machine>[^"]*)" position="(?P<position>[^"]*)" side=(?P<side>left|right)'
        rf' fwd_dir=(?P<fwd_dir>[FR]) mode=(?P<mode>serial|pot|ibus)$'),
    # # cfg %s=%s   (the reply to cfg get; `cfg set` replies end in " (in use; cfg save to keep)")
    "cfg": re.compile(r"^# cfg (?P<key>[a-z_0-9]+)=(?P<value>[^\r\n]*)$"),
    # # BOOT %s %s | reset %s | boot %lu | speed pin ...
    "boot": re.compile(
        r"^# BOOT (?P<fw>\S+) (?P<build>\S+) (?P<chiptype>\S+) \| reset (?P<reset>\S+) \| boot (?P<boot>\d+) \| .+$"),
}

# How each kind of line starts. A line that starts like one of these but does not match its whole pattern is torn.
STARTS = (
    ("R", "R "),
    ("L", "L "),
    ("id", "# id "),
    ("cfg", "# cfg "),
    ("boot", "# BOOT "),
)

# The cfg keys whose value the fleet program reads. Any other `# cfg key=value` line is counted, not used.
CFG_KEYS = frozenset({"cpr", "name", "machine", "position", "side", "fwd_dir", "mode"})

# --- the setup password (firmware v2_wifi.ino and v2_cfg.ino) ---------------------------------------------
# 1. "# wifi on (<by>): SETUP MODE, access point <ap>, WPA2 password <pw>, page http://..." at every start of setup
#    mode (also from the BOOT button, so it can come without anything being sent);
# 2. "# cfg wifi_pass=<pw>", the reply to `cfg get wifi_pass`;
# 3. everything between "# cfg export begin ..." and "# cfg export end".
# A torn copy of (1) may have lost its keywords and kept the password, so the reader never keeps the raw text
# of any line that did not match a known safe pattern (see Parser).
_SECRET_HINT = re.compile(r"password|wifi_pass|psk|WPA2", re.I)
_CFG_KEY_START = re.compile(r"^# cfg [a-z_0-9]+=")
EXPORT_BEGIN = "# cfg export begin"
EXPORT_END = "# cfg export end"
SETUP_ON = re.compile(r"^# wifi on \(")
SETUP_OFF = re.compile(r"^# wifi off")

# --- the codes (contract section 5, source src/nodeiface.h) ------------------------------------------------
FAULT_WORDS = {
    0: "none",
    1: "count lost",
    2: "quadrature error burst",
    3: "runaway",
    4: "wrong direction",
    5: "stalled at cap",
    6: "speed output fault",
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
    99: "unknown reason",
}


def fault_words(code: int | None) -> str:
    if code is None:
        return "-"
    return FAULT_WORDS.get(code, f"code {code} (not in contract v2)")


def stop_words(code: int | None) -> str:
    if code is None:
        return "-"
    return STOP_WORDS.get(code, f"code {code} (not in contract v2)")


# --------------------------------------------------------------------------------------------------- parser
@dataclass
class Parsed:
    kind: str                 # R, L, id, cfg, boot, other, secret, torn
    fields: dict | None = None
    text: str | None = None   # the raw line, kept only for lines that matched a known safe pattern
    first: str = ""           # the first word, kept for counting lines of other kinds
    torn_kind: str | None = None


# Lines of other kinds are counted by their first word, but only a word from these lists is kept: any other
# first word might be a piece of a torn line, and a torn setup-mode line can start with part of the password.
_KNOWN_REPLY_WORDS = frozenset(
    "status input loop stop drive brake settings node-fw-v2 cfg wifi sim inject identify refused v p fault clear "
    "zeroed cap STALL LOOP ? web lpdiag lpgap rq looptime preset enctest rev stopcmp brakerev brakep dir id "
    "watchdog x z k s r".split())
_KNOWN_DATA_WORDS = frozenset({"S", "M", "P", "T", "E", "IB"})


def _first_word(line: str) -> str:
    w = line.split(" ", 2)
    if line.startswith("# ") and len(w) > 1:
        word = w[1].rstrip(":")
        return "# " + word if word in _KNOWN_REPLY_WORDS else "# (other)"
    if w[0] in _KNOWN_DATA_WORDS:
        return w[0]
    if line.startswith(("ESP-ROM:", "Build:", "rst:0x", "Saved PC:", "SPIWP:", "mode:", "load:0x", "entry 0x")):
        return "(ROM banner)"
    return "(unrecognised)"


class Parser:
    """Parses one node's lines. Keeps the little state that needs: being inside a `cfg export` block."""

    def __init__(self):
        self.in_export = False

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

        if line.startswith("# BOOT held"):      # the BOOT button held 3 s (v2_wifi.ino); not a boot line
            return Parsed("other", first="# BOOT held")
        if line.startswith("# cfg ") and not _CFG_KEY_START.match(line):
            return Parsed("other", first="# cfg")   # "# cfg set refused: ...", "# cfg import: ...", usage lines
        for kind, start in STARTS:
            if line.startswith(start):
                m = PATTERNS[kind].match(line)
                if not m:
                    return Parsed("torn", first=start.strip(), torn_kind=kind)
                f = m.groupdict()
                if kind == "cfg":
                    if f["value"].endswith(" (in use; cfg save to keep)"):
                        f["value"] = f["value"][: -len(" (in use; cfg save to keep)")]
                        f["set"] = True
                    if f["key"] not in CFG_KEYS:
                        return Parsed("other", first="# cfg")
                return Parsed(kind, f, text=line, first=start.strip())
        if SETUP_OFF.match(line):
            return Parsed("other", {"setup": False}, first="# wifi off")
        return Parsed("other", first=_first_word(line))
