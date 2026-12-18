#!/usr/bin/env python3
"""Task 2 bench script (not fleet code): the port-opening rule on Linux, and one `id` exchange.

Runs on the Pi with S3-02 on USB, battery unplugged. Sends only `id`, `s`, `cfg get cpr`, `cfg get name`,
each ending in a single LF. Never sends an empty line, a motion command or `k`.

    python3 task02_port_check.py rule   [--cycles 5]   # Part A: open by the rule, listen 6 s, close, wait 2 s
    python3 task02_port_check.py exchange               # Part B: id, s, cfg get cpr, cfg get name; 20 timed ids
    python3 task02_port_check.py plain  [--cycles 3]   # Part C: plain open, listen 6 s, close; then check by the rule
    python3 task02_port_check.py final                  # s and id, to confirm the node is left as found

Every line read is printed with its time, except lines that may carry the setup password, which are withheld.
"""
import argparse
import json
import re
import statistics
import sys
import time

import serial

PORT = "/dev/serial/by-id/usb-Espressif_USB_JTAG_serial_debug_unit_D4:05:92:40:EF:FC-if00"
CHIP = "D4:05:92:40:EF:FC"
ALLOWED = {"id", "s", "cfg get cpr", "cfg get name"}

NUM = r"-?\d+(?:\.\d+)?"
# Full-line patterns (NODE-INTERFACE.md v2, sections 2, 5 and 8). A line that starts like one of these but does not
# match it whole is counted as torn.
PAT = {
    "R": re.compile(
        r"^R ms=(?P<ms>\d+) duty=" + NUM + r" tgt=" + NUM + r" cap=" + NUM + r" pos=-?\d+ cps=-?\d+ tps=" + NUM +
        r" \| A e=\d+ d=\S+ \| B e=\d+ d=\S+ \| out=\S+ rst=(?P<rst>[A-Z_]+) boot=(?P<boot>\d+) dir=[FR] brk=[01]"
        r" in=(?P<in>serial|pot|ibus) sim=[01] flt=\d+ stop=\d+ stops=\d+$"),
    "id": re.compile(
        r'^# id chip=(?P<chip>[0-9A-F]{2}(?::[0-9A-F]{2}){5}) fw=(?P<fw>\S+) iface=(?P<iface>\d+)'
        r' name="(?P<name>[^"]*)" machine="(?P<machine>[^"]*)" position="(?P<position>[^"]*)"'
        r' side=(?P<side>left|right) fwd_dir=(?P<fwd_dir>[FR]) mode=(?P<mode>serial|pot|ibus)$'),
    "s": re.compile(
        r"^# status mode=\S+ duty=(?P<duty>" + NUM + r") tgt=" + NUM + r" cap=" + NUM + r" max=" + NUM +
        r" pos=-?\d+ dir=[FR] out=\S+ rst=(?P<rst>[A-Z_]+) boot=(?P<boot>\d+) \| loop=(?P<loop>\w+) cpr=\d+ .+"
        r" \| set=.+ \| brake=(?:off|ON) \| sg=\S+ \| in=(?P<in>serial|pot|ibus) sim=(?P<sim>[01]) wifi=\w+"
        r" \| flt=(?P<flt>\d+) stop=(?P<stop>\d+) stops=(?P<stops>\d+)$"),
    "cpr": re.compile(r"^# cfg cpr=(?P<cpr>\d+)$"),
    "name": re.compile(r'^# cfg name=(?P<name>.{1,24})$'),
    "boot": re.compile(r"^# BOOT .+$"),
}
STARTS = {"R": "R ", "id": "# id ", "s": "# status ", "cpr": "# cfg cpr", "name": "# cfg name", "boot": "# BOOT"}

T0 = time.monotonic()


def now():
    return time.monotonic() - T0


def out(text):
    print(f"{now():9.3f} {text}", flush=True)


def safe(line):
    return "[line withheld: may hold the setup password]" if re.search(r"pass|psk", line, re.I) else line


def classify(line):
    """Return (kind, match or None). kind is a key of PAT, 'other' for any other line."""
    for kind, start in STARTS.items():
        if line.startswith(start):
            return kind, PAT[kind].match(line)
    return "other", None


def open_by_rule(path=PORT):
    s = serial.Serial()
    s.port, s.baudrate, s.timeout = path, 115200, 0.02
    s.dtr = False
    s.rts = False
    s.open()
    return s


def open_plain(path=PORT):
    return serial.Serial(path, 115200, timeout=0.02)


class Reader:
    def __init__(self, s):
        self.s, self.buf = s, b""
        self.lines = []          # (t, wall, text, kind, match)
        self.torn = []

    def pump(self, secs, until=None):
        """Read for up to secs seconds. until(kind, match) -> True stops early. Returns the stopping entry."""
        end = now() + secs
        while now() < end:
            chunk = self.s.read(4096)
            if not chunk:
                continue
            self.buf += chunk
            while b"\n" in self.buf:
                raw, self.buf = self.buf.split(b"\n", 1)
                text = raw.decode("utf-8", "replace").rstrip("\r")
                if not text:
                    continue
                kind, m = classify(text)
                entry = (now(), time.time(), text, kind, m)
                self.lines.append(entry)
                if kind != "other" and m is None:
                    self.torn.append(text)
                out(("   " if m or kind == "other" else "TORN ") + "< " + safe(text))
                if until and until(kind, m):
                    return entry
        return None

    def send(self, cmd):
        assert cmd in ALLOWED and cmd.strip() == cmd and cmd, f"refused to send {cmd!r}"
        self.s.write((cmd + "\n").encode())
        self.s.flush()
        out(">> " + cmd)
        return now()

    def r_lines(self):
        return [(t, w, m) for t, w, _, k, m in self.lines if k == "R" and m]

    def stats(self):
        kinds = {}
        for *_, k, m in self.lines:
            kinds[k] = kinds.get(k, 0) + 1
        return {"lines": len(self.lines), "torn": len(self.torn), "kinds": kinds,
                "boot_lines": sum(1 for *_, k, _m in self.lines if k == "boot")}


def first_boot(reader, secs=5.0):
    """Listen until an R line arrives; return (boot, ms, wall) or None."""
    e = reader.pump(secs, until=lambda k, m: k == "R" and m is not None)
    if not e:
        return None
    return int(e[4]["boot"]), int(e[4]["ms"]), e[1]


def cycle_listen(opener, label, secs=6.0):
    t_open = time.time()
    s = opener()
    out(f"opened ({label}) dtr={s.dtr} rts={s.rts}")
    r = Reader(s)
    r.pump(secs)
    s.close()
    out(f"closed ({label})")
    rs = r.r_lines()
    return {
        "how": label, "open_wall": t_open,
        "R": [{"boot": int(m["boot"]), "ms": int(m["ms"]), "rst": m["rst"], "wall": w} for _, w, m in rs],
        **r.stats(), "torn_lines": r.torn,
    }


def cmd_rule(args):
    res = []
    for i in range(1, args.cycles + 1):
        out(f"--- Part A cycle {i}: open by the rule, read 6 s, close")
        res.append(cycle_listen(open_by_rule, "rule"))
        time.sleep(2.0)
    # ms against real time: offset = ms - wall*1000 should stay the same if the chip did not restart.
    allr = [x for c in res for x in c["R"]]
    offs = [x["ms"] - x["wall"] * 1000 for x in allr]
    summary = {
        "cycles": [{"cycle": i + 1, "boots": sorted({x["boot"] for x in c["R"]}),
                    "ms_first": c["R"][0]["ms"] if c["R"] else None, "R_lines": len(c["R"]),
                    "lines": c["lines"], "torn": c["torn"], "boot_lines": c["boot_lines"]} for i, c in enumerate(res)],
        "boot_values": sorted({x["boot"] for x in allr}),
        "ms_minus_wall_spread_ms": round(max(offs) - min(offs), 1) if offs else None,
        "total_lines": sum(c["lines"] for c in res), "total_torn": sum(c["torn"] for c in res),
        "torn_examples": [t for c in res for t in c["torn_lines"]][:3],
    }
    print("SUMMARY " + json.dumps(summary), flush=True)


def wait_for(r, kind, secs=2.0):
    e = r.pump(secs, until=lambda k, m: k == kind and m is not None)
    return e


def cmd_exchange(args):
    s = open_by_rule()
    out(f"opened (rule) dtr={s.dtr} rts={s.rts}")
    r = Reader(s)
    # Part A showed that an open by the rule restarts the chip on Linux: wait for the end of the boot lines
    # (or 3 s of nothing) before the first command.
    end = now() + 3.0
    while now() < end and not any(x[2].startswith("# input mode") for x in r.lines):
        r.pump(0.1)
    r.pump(0.3)
    raw = {}
    for cmd, kind in (("id", "id"), ("s", "s"), ("cfg get cpr", "cpr"), ("cfg get name", "name")):
        r.send(cmd)
        e = wait_for(r, kind)
        raw[cmd] = e[2] if e else None
        if e and kind == "id":
            raw["id_fields"] = e[4].groupdict()
    times = []
    for i in range(20):
        time.sleep(1.0)
        t = r.send("id")
        e = wait_for(r, "id")
        times.append(round((e[0] - t) * 1000, 1) if e else None)
    r.pump(2.5)  # make sure at least one more R line is seen
    s.close()
    out("closed (rule)")
    rs = [x[2] for x in r.lines if x[3] == "R" and x[4]]
    ok = [x for x in times if x is not None]
    f = raw.get("id_fields") or {}
    summary = {
        "raw": {k: v for k, v in raw.items() if k != "id_fields"}, "id_fields": f,
        "id_pass": f.get("chip") == CHIP and f.get("fw") == "v2.8-t82" and f.get("iface") == "2",
        "R_examples": rs[:2], "id_ms": times, "id_missing": times.count(None),
        "id_median_ms": statistics.median(ok) if ok else None, "id_worst_ms": max(ok) if ok else None,
        **r.stats(), "torn_examples": r.torn[:3],
    }
    print("SUMMARY " + json.dumps(summary), flush=True)


def cmd_plain(args):
    res = []
    for i in range(1, args.cycles + 1):
        out(f"--- Part C cycle {i}: check by the rule, then plain open 6 s, close, then check by the rule")
        s = open_by_rule()
        r = Reader(s)
        before = first_boot(r)
        s.close()
        out(f"before: {before}")
        time.sleep(1.0)
        c = cycle_listen(open_plain, "plain", secs=args.secs)
        time.sleep(1.0)
        s = open_by_rule()
        r = Reader(s)
        after = first_boot(r)
        s.close()
        out(f"after: {after}")
        boots_open = sorted({x["boot"] for x in c["R"]})
        res.append({"cycle": i, "before": before[0] if before else None, "during_open": boots_open,
                    "boot_line_while_open": c["boot_lines"], "after": after[0] if after else None,
                    "lines_while_open": c["lines"], "torn": c["torn"]})
        if after is None:
            out("node silent after the plain open: stopping here")
            break
        time.sleep(2.0)
    print("SUMMARY " + json.dumps(res), flush=True)


def cmd_final(args):
    # Part C showed the plain open leaves the chip alone on Linux and the rule open restarts it, so the final check
    # opens plainly unless --rule is given.
    s = open_by_rule() if args.rule else open_plain()
    out(f"opened ({'rule' if args.rule else 'plain'}) dtr={s.dtr} rts={s.rts}")
    r = Reader(s)
    r.pump(2.5, until=lambda k, m: k == "R" and m is not None)
    r.send("s")
    e = wait_for(r, "s")
    r.send("id")
    f = wait_for(r, "id")
    s.close()
    sm = e[4].groupdict() if e else {}
    summary = {"s": e[2] if e else None, "id": f[2] if f else None,
               "serial_mode": sm.get("in") == "serial", "loop_off": sm.get("loop") == "off",
               "duty0": sm.get("duty") in ("0.0", "0"), "boot": sm.get("boot")}
    print("SUMMARY " + json.dumps(summary), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("part", choices=["rule", "exchange", "plain", "final"])
    ap.add_argument("--cycles", type=int, default=None)
    ap.add_argument("--secs", type=float, default=6.0)
    ap.add_argument("--rule", action="store_true", help="final: open by the rule instead of plainly")
    a = ap.parse_args()
    if a.cycles is None:
        a.cycles = 5 if a.part == "rule" else 3
    {"rule": cmd_rule, "exchange": cmd_exchange, "plain": cmd_plain, "final": cmd_final}[a.part](a)


if __name__ == "__main__":
    sys.exit(main())
