"""A STAND-IN for a HoverNode wheel node, for development. IT IS NOT THE FIRMWARE.

It speaks the lines the fleet core reads, with texts copied from NODE-INTERFACE.md (version 5, v2.12b-t91) and from
real lines in the node repo's logs, and nothing more: boot lines, R lines at the contract's rates with the version 5
tail, L lines 50 a second while its wheel turns, C lines every 500 ms in radio mode, `id`, `cfg get` for the keys the
core reads, `identify`, `cfg set name|machine|position` with the node's checks, `cfg save` (refused while its wheel
is driven), `# ? ...` for anything else. An empty line or `x` stops its wheel, as on a node. In radio mode its wheel
moves by itself from a small script, as if one transmitter drove the whole machine; the script runs on the
machine's time, so every stand-in's C line shows the same sticks, and a restart does not shift it. In serial mode it
sits still, as the real skid4 chips do. Its physics is a toy.

With an `ibus_auto` channel (Task 9) it also acts out the radio-to-USB handover of the contract's section 13: `v` is
refused with the switch off, dropped while not armed, held to top speed x range share, and stopped with code 2 when it
stops coming; a switch change is a safe start with code 18. Its transmitter is then the four fields `tx_*`, which a
test or tools/task09_standin_page.py moves.

With iface=7 (Task 10) it also speaks version 7 (v2.14a-t104): cap= is 13 until its radio drive arms and the saved cap
(30) after that, `stops` prints the last 16 stops, each stop is announced with `# STOP LOGGED`, codes 20 and 21 stop
without latching, and `hang()` acts out a program hang (code 22). Two faults of a wheel can be set from outside, in any
version: `encoder_dead` (the wheel turns, the count stands still) and `stuck` (the wheel itself stands still).
In both the speed loop winds its push up from the robot's own gains, and the node's stall guard (20 %, 0.05 turns/s, 1 s)
stops it, as on the real nodes.

With iface=9 (Task 13) it speaks version 9 (v2.16-t106): the data lines of version 7, the reply texts of the contract's section 16
(`# v =+0.200 ...`, `# ? <line> ?`), 0.2 s after a line it does not know in which only `x`, `v` and pure reads are taken, and
0.7 s of good frames before it arms again after a lost radio link. `fault(1)` latches a fault, in any version up to 9, until enable
goes off and on.

With iface=10 (Task 14) it speaks version 10 (v2.17-t111, contract section 17): the R line ends in last= faults= tries=, and `fault(n)` is
a stop that does not latch: the wheel arms again with the target at 0 and the wheel at rest, and then the next `v` drives it. The third
stop for the same fault 1, 2 or 3 within a minute latches.

Chip ids of stand-ins start FF:FF:, which no real chip has (a group address, never a device's MAC).
"""
from __future__ import annotations

import math
import random
import re

FW = {5: "v2.12b-t91", 7: "v2.14a-t104", 9: "v2.16-t106", 10: "v2.17-t111"}
LINK_HOLD_MS, DEAF_MS = 700, 200      # version 9
FAULT_WHY = {1: "count lost (software - hardware = -9 counts)", 2: "quadrature burst", 3: "runaway (speed 73 counts/s, limit 68; driven its way)",
             4: "turned backwards against the drive", 5: "stalled at the driving limit"}
TRIES, TRIES_MS = 3, 60_000            # version 10, src/faulttries.h
C_EVERY_MS = 500        # ibus_line_ms default
STEER_GAIN = 0.5        # ibus_steer_gain default
SPEED_MAX = 1.0         # speed_max default (locked)
TICK = 0.005          # simulation step, s
TAU = 0.15            # measured speed follows the target with this time constant
RAMP_UP, RAMP_DOWN = 1.0, 2.0   # turns/s per s, the node's radio defaults
CAP = 13.0
# skid4's left front as measured (node reply 008): the push of a wheel that shows no speed, and its stall guard
KP, KI, KV, D0 = 1.14, 17.5, 3.99, 1.59
SGP, SGV, SGD_MS = 20.0, 0.05, 1000
STOP_TEXT = {1: "x on USB", 2: "USB watchdog", 5: "stall guard", 6: "speed loop fault", 10: "radio lost", 11: "enable off",
             13: "settings changed", 18: "handover switch", 20: "stalled at the driving limit",
             21: "turned backwards against the drive", 22: "program hang", 23: "chip restarted while driving"}

# Scripts: (seconds, left wheel machine speed, right wheel machine speed) in turns/s, repeated.
SCRIPTS = {
    "skid4": [
        (3, 0.0, 0.0),
        (6, 0.5, 0.5),     # forward
        (3, 0.0, 0.0),
        (6, -0.3, -0.3),   # reverse
        (3, 0.0, 0.0),
        (6, 0.3, -0.3),    # spin right on the spot: left forward, right back
        (3, 0.0, 0.0),
    ],
    "idle": [(10, 0.0, 0.0)],
    "straight": [(3, 0.0, 0.0), (20, 0.66, 0.66), (3, 0.0, 0.0)],
    "pivot": [(3, 0.0, 0.0), (20, 0.3, -0.3), (3, 0.0, 0.0)],
}

ROM_BANNER = [
    "ESP-ROM:esp32s3-20210327",
    "Build:Mar 27 2021",
    "rst:0x15 (USB_UART_CHIP_RESET),boot:0x2a (SPI_FAST_FLASH_BOOT)",
    "Saved PC:0x4037bdfe",
    "SPIWP:0xee",
    "mode:DIO, clock div:1",
    "load:0x3fce2820,len:0x1150",
    "load:0x403c8700,len:0x4",
    "load:0x403c8704,len:0xc24",
    "load:0x403cb700,len:0x30b4",
    "entry 0x403c88b8",
]


class StandIn:
    def __init__(self, chip, name="node", machine="", position="", side="left", fwd_dir="F", cpr=328,
                 script="idle", tear_every=0, clock=None, start_mid_line=False, seed=1,
                 tear_every_s=0, restart_every_s=0, mode="ibus", settings=None, iface=5):
        assert iface in FW, "the stand-in speaks versions 5, 7, 9 and 10"
        self.iface, self.fw = iface, FW[iface]
        assert chip.upper().startswith("FF:FF:"), "stand-in chip ids start FF:FF: so they cannot pass for real ones"
        self.chip = chip.upper()
        assert mode in ("ibus", "serial")
        self.cfg = {"name": name, "machine": machine, "position": position, "side": side, "fwd_dir": fwd_dir,
                    "cpr": str(cpr), "mode": mode, "speed_max": "1", "unlock": "false", "ibus_thr": "2",
                    "ibus_steer": "1", "ibus_enable": "5", "ibus_range": "0", "ibus_auto": "0",
                    "range_lo": "0.33", "range_mid": "0.66", "ibus_brake": "0", "ibus_sw_on_us": "1700",
                    "ibus_frozen_ms": "3000"}
        if iface >= 7:
            self.cfg.update({"cap": "30", "kp": str(KP), "ki": str(KI), "kv": str(KV), "d0": str(D0), "sgp": f"{SGP:g}",
                             "sgv": f"{SGV:g}", "sgd": str(SGD_MS), "ibus_frozen_ms": "0"})
        self.cfg.update(settings or {})
        self.stop_recs, self.stop_total, self.start_no = [], 0, 0      # the stop list: kept through a restart
        self.encoder_dead = False            # the wheel turns, its count does not
        self.stuck = False                   # the wheel stands still whatever the push
        self.floor = None                    # floor.Floor: the wheel stands on the floor, and that sets its speed and its push
        self.slow = 0.0                      # it runs this many turns/s short of its target, as RF did in Task 12
        self.saved = dict(self.cfg)   # what a restart loads
        # the transmitter's switches, as the receiver passes them on
        self.tx_on, self.tx_enable, self.tx_auto, self.tx_range_us = True, True, False, 1000
        self.tx_dials = (1311, 1133)         # channels 9 and 10, as Scott's stood on 26 Dec 2026
        self.save_no = 26
        self.identify_until = -1
        self.cpr = cpr
        self.script = SCRIPTS[script]
        self.period = sum(s[0] for s in self.script)
        self.tear_every = tear_every
        # Timetabled misbehaviour (for soak runs, so counters have a known answer): every tear_every_s seconds the
        # next tearable line is cut in half (it can never still match its pattern); every restart_every_s seconds a
        # restart. Counted in tears_done and restarts_done.
        self.tear_every_s = tear_every_s
        self.restart_every_s = restart_every_s
        self.t_start = None
        self.next_tear_at = tear_every_s
        self.next_restart_at = restart_every_s
        self.tear_next = False
        self.tears_done = 0
        self.restarts_done = 0
        self.start_mid_line = start_mid_line
        self.clock = clock
        self.rng = random.Random(seed)
        self.boot = 0
        self.out = []                 # pending output strings
        self.inbuf = b""
        self.silent_until = None
        self.line_no = 0
        self.t_sim = None
        self.ch = [0] * 14
        self.last_frame_ms = 0
        self.last_ch_change_ms = 0
        self._boot(rst="POWERON", banner=False)

    # ------------------------------------------------------------------ state
    def _boot(self, rst="USB", banner=True):
        self.boot += 1
        self.start_no += 1
        self.integral, self.push, self.stall_ms, self.true_v = 0.0, 0.0, 0, 0.0
        self.before = (0.0, 0.0, 0.0)        # push, target, speed at the start of a step: what a stop is logged with
        if hasattr(self, "saved"):
            self.cfg = dict(self.saved)   # nothing unsaved survives a restart
        self.rst = rst
        self.t0 = None               # set at the first step: ms counts from there
        self.ms = 0
        self.last_ch_change_ms = self.last_frame_ms = 0
        self.vt = 0.0                # ramped target, wire sign, turns/s
        self.v = 0.0                 # measured, wire sign, turns/s
        self.pos = 0.0
        self.last_r_ms = 0
        self.last_r_pos = 0
        self.next_r = 2000
        self.next_l = 0
        self.next_c = C_EVERY_MS
        self.last_edge_ms = -10_000
        self.stop_code, self.stops = 0, 0
        self.held = False             # stopped by x / empty line: hold at 0 until the script is at neutral
        self.brake_until = -1
        self.armed_after_neutral = False   # safe start: needs neutral first
        self.src, self.have_v, self.v_cmd, self.fed_ms = "radio", False, 0.0, 0     # the handover (section 13)
        self.link_ok = self.enabled = True
        self.flt, self.link_hold_until, self.deaf_until = 0, -1, -1
        self.last_fault, self.faults, self.tries, self.fault_ms, self.need_rest = 0, 0, 0, {}, False      # version 10
        self.why = "power-up"
        if banner:
            for ln in ROM_BANNER:
                self._emit(ln, tearable=False)
        self._emit(f"# BOOT node-fw-v2 {self.fw} esp32s3 | reset {rst} | boot {self.boot} | speed pin GPIO6 before setup "
                   f"drove it: LOW (0 of 64 samples high), output off, out signal 256 (plain GPIO) | driven low 8226 us "
                   f"after start | LEDC module reset", tearable=False)
        self._emit('# settings: file system LittleFS on "spiffs": 16384 of 131072 bytes used', tearable=False)
        self._emit(f"# node-fw-v2 {self.fw} esp32s3 A=GPIO4 B=GPIO5 cpr={self.cpr} pcnt=ok | speed GPIO6 mode=pwm pwm 20000 "
                   f"Hz 11 bits on APB 80 MHz: ok | DIR GPIO7 dir=F (driven: high=F, low=R, reads high) BRAKE GPIO8 "
                   f"driven low (off) | cap=13 ramp=10%/s watchdog=1000ms", tearable=False)
        self._emit(f"# settings: file v2 (save #6) | cpr={self.cpr} kp=1.55 ki=23.80 kv=5.45 d0=0.78 kpp=6.00 "
                   f"vmax=0.50 pdz=1 slew=400 cap=13.0 ilim=0.00 kb=25.0 kbe=0.030 lgp=3.50 lgd=1500 lgw=60",
                   tearable=False)
        if self.cfg["mode"] == "ibus":
            self._emit("# input mode ibus: serial motion commands refused; safe start (throttle to neutral to arm)",
                       tearable=False)
        else:
            self._emit("# input mode serial: v1.6 serial commands | sim off", tearable=False)

    def factor(self):
        return -1 if self.cfg["fwd_dir"] == "F" else 1

    def script_pair(self, t):
        """(left, right) machine speeds the transmitter asks for at machine time t (s)."""
        t = t % self.period
        for dur, left, right in self.script:
            if t < dur:
                return left, right
            t -= dur
        return 0.0, 0.0

    def script_speed(self, t):
        """The radio's ask for this wheel, machine sign, at machine time t."""
        if self.cfg["mode"] != "ibus":
            return 0.0
        left, right = self.script_pair(t)
        return left if self.cfg["side"] == "left" else right

    def channels(self, t):
        """The 14 channels (us) one transmitter would send for the script at machine time t. Defaults: steering on 1,
        throttle on 2, enable on 5 (on). Channel 14 is signal strength (2000 = full). The throttle flickers by 1 us,
        as Scott's FS-i6X does hands-off (contract section 5), so frames keep changing."""
        left, right = self.script_pair(t)
        thr = (left + right) / 2 / SPEED_MAX
        steer = (left - right) / 2 / (STEER_GAIN * SPEED_MAX)
        ch = [1500] * 14
        ch[0] = int(round(1500 + 500 * steer))
        ch[1] = int(round(1500 + 500 * thr)) + (int(t * 3) % 2)
        ch[2], ch[4], ch[5], ch[13] = 1000, 2000, 1000, 2000
        ch[8:10] = self.tx_dials
        for key, us in (("ibus_enable", 2000 if self.tx_enable else 1000), ("ibus_range", self.tx_range_us),
                        ("ibus_auto", 2000 if self.tx_auto else 1000)):
            if self.cfg[key] != "0":
                ch[int(self.cfg[key]) - 1] = us
        return ch

    # ------------------------------------------------------------------ the handover (contract section 13)
    def range_limit(self):
        """speed_max x the speed-range switch's share."""
        share = 1.0
        if self.cfg["ibus_range"] != "0":
            us = self.tx_range_us
            share = float(self.cfg["range_lo"] if us < 1250 else self.cfg["range_mid"]) if us <= 1750 else 1.0
        return float(self.cfg["speed_max"]) * share

    def armed(self):
        return self.armed_after_neutral and not self.held

    def _count(self, code, flt=0, part="-"):
        """One stop: the counters, and on version 7 the kept list and its line. "Enable off" at rest is not listed."""
        self.stop_code, self.stops = code, self.stops + 1
        duty, vt, v = self.before
        if self.iface < 7 or (code == 11 and duty == 0 and vt == 0 and abs(v) < 0.05):
            return
        self.stop_total += 1
        why = STOP_TEXT.get(code, "other")
        self.stop_recs.insert(0, dict(n=self.stop_total, boot=self.start_no, ms=self.ms, code=code, flt=flt, duty=duty,
                                      vt=vt, v=v, part=part, why=why, mode=self.cfg["mode"]))
        del self.stop_recs[16:]
        self._emit(f"# STOP LOGGED n={self.stop_total} code={code} ({why}) flt={flt} part={part} duty={duty:+.1f} "
                   f"vt={vt:+.3f} v={v:+.3f} | t={self.ms} ms")

    def _stops_cmd(self):
        self._emit(f"# stops list n={len(self.stop_recs)} total={self.stop_total} start={self.start_no} saved=1 | newest "
                   f"first; duty and speeds signed as on the R line")
        for i, e in enumerate(self.stop_recs, 1):
            self._emit(f"# stoplist i={i} n={e['n']} boot={e['boot']} ms={e['ms']} code={e['code']} flt={e['flt']} "
                       f"duty={e['duty']:+.1f} vt={e['vt']:+.3f} v={e['v']:+.3f} mode={e['mode']} sim=0 part={e['part']} "
                       f"why=\"{e['why']}\"")
        self._emit("# stops end")

    def hang(self, comes_back=True):
        """A program hang with the wheel driven: it comes back by itself (code 22), or the chip restarts (rst=WDT, the
        code only in the stop list)."""
        self._count(22)
        self.vt, self.v, self.held, self.armed_after_neutral, self.why = 0.0, 0.0, True, False, "program hang"
        if comes_back:
            self._emit("# HANG: loop() stood still for 812 ms (after \"serial\"); speed output cut 154819 us after its last "
                       "pass (pin high in 0 of 64); stopped, safe start needed")
        else:
            self.out.clear()
            self.restart("WDT")

    def fault(self, flt=1):
        """The speed loop latches a fault: its status line says so first, then the stop is counted and announced (RF, 27 Dec 2026)."""
        if self.iface >= 10:
            return self._fault_v10(flt)
        self.flt = flt
        self._r_line()
        self._emit(f"# LOOP FAULT: {FAULT_WHY[flt]}: duty 0, loop off")
        if self.armed():
            self._fault(6, FAULT_WHY[flt], flt)
        self.vt = 0.0

    def _fault_v10(self, flt):
        kept = [t for t in self.fault_ms.get(flt, []) if self.ms - t < TRIES_MS]
        self.last_fault, self.faults, self.tries = flt, self.faults + 1, min(TRIES, len(kept) + 1)
        lock = self.tries == TRIES and flt in (1, 2, 3)
        self.fault_ms[flt] = [] if lock else (kept + [self.ms])[-(TRIES - 1):]
        why = FAULT_WHY[flt]
        if lock:
            self.flt = flt
            self._emit(f"# LOOP FAULT: {why}: duty 0, loop off")
            self._emit(f"# LOCKED: the same fault {TRIES} times in a minute: enable off and on")
        elif flt in (1, 2, 3):
            self._emit(f"# STOP speed loop fault: {why}: duty 0, ready again with the throttle at neutral and the wheel at rest "
                       f"({self.tries} of {TRIES} in a minute)")
        if self.armed():
            self._fault({4: 21, 5: 20}.get(flt, 6), why, flt)
        self.vt, self.need_rest = 0.0, True

    def _fault(self, code, text, flt=0):
        """A stop of the radio drive: counted if it was armed or moving, once for as long as it lasts; neutral is needed again."""
        coasting = self.held and self.why == text              # stopped for this already, and still rolling
        if self.armed() or abs(self.vt) > 0 or abs(self.v) > 0.005 and not coasting:
            self._count(code, flt)
            self._emit(f"# drive: STOP ({text}): duty 0; throttle to neutral to re-arm | t={self.ms} ms")
        self.vt, self.held, self.armed_after_neutral, self.why = 0.0, True, False, text
        self.have_v, self.v_cmd = False, 0.0

    def _radio(self):
        """The radio's authority for one step: lost link, enable, handover switch, the 1 s watchdog on `v`."""
        self.link_ok = self.tx_on
        if not self.tx_on:
            if self.ms - self.last_frame_ms > 200:
                self._fault(10, "signal lost")
                if self.iface >= 9:
                    self.link_hold_until = self.ms + LINK_HOLD_MS          # counted on from the last bad moment
            return
        self.last_frame_ms = self.ms
        src = "usb" if self.cfg["ibus_auto"] != "0" and self.tx_auto else "radio"
        if src != self.src:
            self._fault(18, "handover")
            self.src, self.fed_ms = src, self.ms
            what = ("speed from USB v; the sticks are ignored for speed" if src == "usb" else
                    "speed from the radio again")
            self._emit(f"# handover: {what} (ch{self.cfg['ibus_auto']}) | t={self.ms} ms")
        if self.tx_enable != self.enabled or not self.tx_enable:
            self.enabled = self.tx_enable
            if not self.enabled:
                self._fault(11, "enable off")
            elif self.flt:
                self._emit(f"# fault cleared by the enable input (was: {FAULT_WHY[self.flt]})")
                self.flt = 0
                self.tries, self.fault_ms = 0, {}
        if self.src == "usb" and self.have_v and self.v_cmd and self.ms - self.fed_ms > 1000:
            self._emit(f"# stop (watchdog): no v or k for 1 s while USB drives (handover) | t={self.ms} ms")
            self._fault(2, "watchdog")

    def _v(self, c):
        """`v <turns/s>` in radio mode, with the firmware's replies (v2_input.ino v2Refuse)."""
        if self.cfg["mode"] != "ibus" or self.src != "usb":
            why = (f"the radio's handover switch (channel {self.cfg['ibus_auto']}) is off: the radio owns the wheel"
                   if self.cfg["ibus_auto"] != "0" else
                   "mode ibus owns the wheel (cfg set mode serial for serial motion commands)")
            self._emit(f"# refused {c}: {why}")
            return
        x, eq = float(c[2:]), "=" if self.iface >= 9 else ""
        if not self.armed():
            self._emit(f"# v {eq}{x:+.3f} dropped: the drive is stopped ({self.why}); it arms at 0, then the next v drives")
            return
        self.have_v, self.v_cmd, self.fed_ms = True, x, self.ms
        lim = self.range_limit()
        held = f"; held to {lim:.2f}" if abs(x) > lim else ""
        if held and self.iface >= 9:
            top = float(self.cfg["speed_max"])
            held = (f"; held to {lim:.2f}: range switch {'low' if self.tx_range_us < 1250 else 'middle'}, {lim / top:.2f} of speed_max {top:.2f}"
                    if lim < top else f"; held to speed_max {top:.2f}")
        self._emit(f"# v {eq}{x:+.3f} turns/s (radio handover: USB drives{held})")

    # ------------------------------------------------------------------ misbehaviour
    def restart(self, rst="SW"):
        self._boot(rst=rst, banner=True)

    def go_silent(self, seconds):
        self.silent_until = (self.t_sim or 0.0) + seconds

    def on_open(self):
        """A port opened on a running node can begin mid-line (Task 2)."""
        if self.start_mid_line:
            self.out.append("=- | out=pwm-ok rst=USB boot=13 dir=F brk=0 in=serial sim=0 flt=0 stop=0 stops=0\n")

    # ------------------------------------------------------------------ input
    def input(self, data: bytes):
        """Lines end with CR, LF or CR LF, as on a node. A lone CR at the end of the buffer waits for a possible LF."""
        self.inbuf += data
        while True:
            m = re.search(rb"\r\n|\r(?!$)|\n", self.inbuf)
            if not m:
                break
            raw, self.inbuf = self.inbuf[:m.start()], self.inbuf[m.end():]
            self.command(raw.decode("ascii", "replace").strip())

    DATA = "# R L C S M P T E IB BP B K V F G".split()       # first words of the node's own output: dropped, not a word said

    def command(self, c: str):
        if self.iface >= 9 and c not in ("", "x", "X"):
            if c.split()[0] in self.DATA or c.startswith("#"):
                self.deaf_until = self.ms + DEAF_MS
                return
            if self.ms < self.deaf_until and c not in ("id", "stops") and not c.startswith(("v ", "cfg get ")):
                self.deaf_until = self.ms + DEAF_MS
                self._emit(f"# ? {c} ?")
                return
        if c in ("", "x", "X"):
            self._stop(1, "x")
            self._emit("# stop (x)")
            return
        if c == "id":
            cf = self.cfg
            self._emit(f'# id chip={self.chip} fw={self.fw} iface={self.iface} name="{cf["name"]}" machine="{cf["machine"]}" '
                       f'position="{cf["position"]}" side={cf["side"]} fwd_dir={cf["fwd_dir"]} mode={cf["mode"]} '
                       f'unlock={int(cf["unlock"] == "true")}', crlf=True)
            return
        if c.startswith("v ") and self.cfg["mode"] == "ibus":
            self._v(c)
            return
        if c == "s":
            self._emit(f"# status mode=pwm duty={self._duty():.1f} tgt=0.0 cap={self.cap():.1f} max=13.0 pos={int(self.pos)} dir=F out=pwm-ok "
                       f"rst={self.rst} boot={self.boot} | loop=off cpr={self.cpr} kp=1.55 ki=23.80 kv=5.45 d0=0.78 kpp=6.00 vmax=0.50 pdz=1 "
                       f"slew=400 ilim=0.00 kb=25.0 kbe=0.030 lgp=3.50 lgd=1500 lgw=60 | set=file v2 (save #{self.save_no}) | brake=off | "
                       f"sg=10.0/0.20/500 | in={self.cfg['mode']} sim=0 wifi=off | flt={self.flt} stop={self.stop_code} stops={self.stops} "
                       f"unlock={int(self.cfg['unlock'] == 'true')}")
            return
        if c == "stops" and self.iface >= 7:
            self._stops_cmd()
            return
        if c == "identify":
            self.identify_until = self.ms + 10_000
            self._emit("# identify: LED flashes white for 10 s")
            return
        if c.startswith("cfg set "):
            self._cfg_set(c[8:])
            return
        if c == "cfg save":
            if abs(self.vt) > 0 or abs(self.v) > 0.005:
                self._emit("# cfg save refused: loop off and duty 0 first (the wheel is being driven)")
                return
            self.saved = dict(self.cfg)
            self.save_no += 1
            self._emit(f"# cfg saved: /settings.json, save #{self.save_no}, schema 2, 1185 bytes")
            return
        if c.startswith("cfg get "):
            k = c[8:]
            if k in self.cfg:
                self._emit(f"# cfg {k}={self.cfg[k]}")
            else:
                self._emit(f"# cfg get: {k} is not a setting")
            return
        self.deaf_until = self.ms + DEAF_MS
        self._emit(f"# ? {c} ?" if self.iface >= 9 else f"# ? {c}")

    TEXT = {"name": (1, 24), "machine": (0, 16), "position": (0, 16)}

    def _cfg_set(self, a):
        """cfg set for the three text settings and mode, with the node's checks and reply texts (v2_cfg.ino cfgSetCmd,
        src/cfgschema.h cfgSetStr, v2_input.ino v2ApplyRuntime). Any other key: refused (not in this stand-in)."""
        if " " not in a:
            self._emit('# cfg set: usage cfg set <key> <value> ("" for an empty text)')
            return
        key, val = a.split(" ", 1)
        val = val.lstrip(" ")
        if val == '""':
            val = ""
        if key == "mode":
            if val not in ("serial", "ibus"):
                self._emit("# cfg set refused: mode: the stand-in knows only serial and ibus")
            elif abs(self.vt) > 0:
                self._emit("# cfg set refused: mode affects motion and duty 1.0: stop first (x)")
            elif abs(self.v) > 0.005:
                self._emit(f"# cfg set refused: mode affects motion and the wheel is turning "
                           f"({abs(self.v) * self.cpr:.1f} counts/s): wait until it is still")
            else:
                if val != self.cfg["mode"]:
                    if self.cfg["mode"] == "ibus" and self.armed():
                        self._count(13)
                    self.cfg["mode"], self.src, self.next_c = val, "radio", self.ms + C_EVERY_MS
                    self.held, self.armed_after_neutral, self.why = True, False, "settings changed"
                    self._emit("# input mode ibus: serial motion commands refused; safe start (throttle to neutral to "
                               "arm)" if val == "ibus" else "# input mode serial: v1.6 serial commands")
                self._emit(f"# cfg mode={val} (in use; cfg save to keep)")
            return
        if key not in self.TEXT:
            self._emit(f"# cfg set refused: {key}: the stand-in sets only name, machine, position and mode")
            return
        lo, hi = self.TEXT[key]
        if not lo <= len(val) <= hi:
            self._emit(f"# cfg set refused: {key}: length {len(val)}, want {lo}..{hi} characters")
            return
        if any(not 32 <= ord(ch) <= 126 or ch in '"\\' for ch in val):
            self._emit("# cfg set refused: only printable ASCII, no quotes or backslashes")
            return
        self.cfg[key] = val
        self._emit(f"# cfg {key}={val} (in use; cfg save to keep)")

    def _stop(self, code, why):
        moving = abs(self.vt) > 0 or abs(self.v) > 0.005
        if moving or self.src == "usb" and self.armed():      # at rest too, when armed (seen on all four chips, 27 Dec 2026)
            self._count(code)
        if not moving and self.src == "usb" and self.armed():
            self.brake_until = self.ms + 500                     # not armed for as long as a fault's brake is held
        self.vt = 0.0
        self.held, self.why = True, why
        if self.src == "usb":
            self.armed_after_neutral = False
        self.have_v, self.v_cmd = False, 0.0

    # ------------------------------------------------------------------ output
    def _emit(self, text, tearable=True, crlf=False):
        self.line_no += 1
        if tearable and self.tear_next and len(text) > 30:
            self.tear_next = False
            self.tears_done += 1
            text = text[:len(text) // 2]        # cut in half: the line ends early, so it cannot match
        elif tearable and self.tear_every and self.line_no % self.tear_every == 0 and len(text) > 30:
            a = self.rng.randint(5, len(text) // 2)
            b = a + self.rng.randint(3, 12)
            text = text[:a] + text[b:]          # characters lost mid-line, as the node drops output
        self.out.append(text + ("\r\n" if crlf else "\n"))

    def _r_line(self):
        dt = max(1, self.ms - self.last_r_ms)
        cps = (self.pos - self.last_r_pos) * 1000.0 / dt
        self.last_r_ms, self.last_r_pos = self.ms, self.pos
        duty = self._duty()
        edges = int(abs(self.pos)) // 2
        d = "50" if abs(cps) > 0.5 else "-"
        dirc = "R" if self.vt > 0 or (self.vt == 0 and self.v > 0) else "F"
        brk = 1 if self.ms < self.brake_until else 0
        vt = self.vt if abs(self.vt) >= 0.0005 else 0.0
        if self.cfg["mode"] == "ibus":
            armed = self.armed_after_neutral and not self.held
            ph = "run" if (abs(self.vt) > 0 or abs(self.v) > 0.005) else ("stop-brake" if brk else "idle")
            same = self.ms - self.last_ch_change_ms
            tail = (f" vt={vt:+.3f} en={int(self.enabled and self._rx() != "lost")} arm={int(armed)} ph={ph} rx={self._rx()} "
                    f"rxsame={same} src={self.src}")
        else:
            tail = f" vt={vt:+.3f} en=- arm=- ph=- rx=- rxsame=- src=-"
        if self.iface >= 10:
            tail += f" last={self.last_fault} faults={self.faults} tries={self.tries}"
        self._emit(f"R ms={self.ms} duty={duty:.1f} tgt=0.0 cap={self.cap():.1f} pos={int(self.pos)} cps={cps:.0f} "
                   f"tps={cps / self.cpr:.2f} | A e={edges} d={d} | B e={edges} d={d} | out=pwm-ok rst={self.rst} "
                   f"boot={self.boot} dir={dirc} brk={brk} in={self.cfg['mode']} sim=0 flt={self.flt} stop={self.stop_code} "
                   f"stops={self.stops}{tail}")

    def cap(self):
        """The limit in force: on version 7 the saved cap while a radio drive is armed, else 13."""
        if self.iface >= 7 and self.cfg["mode"] == "ibus" and self.armed():
            return float(self.cfg["cap"])
        return CAP

    def _duty(self):
        """The push now, % without its sign: wound up on a wheel that shows no speed, else a toy's."""
        if self.encoder_dead or self.stuck or self.floor:
            return abs(self.push)
        return 0.0 if abs(self.v) < 0.005 else min(CAP, 0.95 + abs(self.v * self.cpr) / 36.0)

    def _blind_step(self):
        """One step of a wheel whose count stands still: its loop winds up, and the node's own stall guard ends it."""
        e = abs(self.vt)
        if not e:
            self.integral = self.push = 0.0
            self.stall_ms = 0
        else:
            self.integral = min(self.cap(), self.integral + KI * e * TICK)
            self.push = math.copysign(min(self.cap(), D0 + KV * e + KP * e + self.integral), self.vt)
            self.stall_ms = self.stall_ms + TICK * 1000 if abs(self.push) > SGP else 0
        free = max(0.0, (abs(self.push) - D0) / KV)
        self.true_v = 0.0 if self.stuck else math.copysign(free, self.vt)
        self.v = 0.0
        if self.stall_ms >= SGD_MS:
            self._emit(f"# STALL GUARD: duty {abs(self.push):.1f} % above {SGP:.1f} with speed 0.000 turns/s under {SGV:.2f} "
                       f"for {SGD_MS} ms: duty 0, ready again with the throttle at neutral")
            self._fault(5, "stall guard")
            self.integral = self.push = 0.0
            self.stall_ms = 0

    def _rx(self):
        if not self.link_ok and self.ms - self.last_frame_ms > 200:
            return "lost"
        return "same" if self.ms - self.last_ch_change_ms >= 1000 else "ok"

    def _c_line(self):
        self._emit(f"C ms={self.ms} rx={self._rx()} ch={','.join(str(v) for v in self.ch)}")

    def _l_line(self):
        vc, tc = self.v * self.cpr, self.vt * self.cpr
        w = 0 if abs(vc) < 1 else min(400, 1000.0 / abs(vc) * 4)
        u = math.copysign(min(CAP, 0.95 + abs(vc) / 36.0), vc) if abs(vc) >= 1 else 0.0
        if self.encoder_dead or self.stuck or self.floor:
            u = self.push
        dirc = "R" if vc > 0 else "F"
        self._emit(f"L {self.ms} v tg={tc:.1f} v={vc:.1f} w={w:.0f} p={int(self.pos)} pe=0.0 u={u:+.2f} "
                   f"I={u * 0.1:+.2f} {dirc} fl=-")

    def step(self, t):
        """Advance the model to time t (s), producing output on schedule."""
        if self.t_sim is None:
            self.t_sim = t
        if self.t_start is None:
            self.t_start = self.t_sim
        while self.t_sim + TICK <= t:
            self.t_sim += TICK
            up = self.t_sim - self.t_start
            if self.tear_every_s and up >= self.next_tear_at:
                self.next_tear_at += self.tear_every_s
                self.tear_next = True
            if self.restart_every_s and up >= self.next_restart_at:
                self.next_restart_at += self.restart_every_s
                self.restarts_done += 1
                self.restart()
            if self.t0 is None:
                self.t0 = self.t_sim
            self.ms = int(round((self.t_sim - self.t0) * 1000))
            self.before = (math.copysign(self._duty(), self.push or self.vt or self.v) if self._duty() else 0.0, self.vt,
                           self.v)
            mt = self.t_sim - self.t_start          # the machine's time: one transmitter for every stand-in
            if self.cfg["mode"] == "ibus":
                self._radio()
            ch = self.channels(mt) if self.tx_on else self.ch
            if ch != self.ch:
                self.ch, self.last_ch_change_ms = ch, self.ms
            neutral = 0.02
            if self.src == "usb":        # wire sign, held to the range share; under 2 % of that share is neutral
                lim = self.range_limit()
                ask = max(-lim, min(lim, self.v_cmd if self.have_v else 0.0))
                neutral = 0.02 * lim
                if abs(ask) < neutral:
                    ask = 0.0
            else:
                ask = self.script_speed(mt) * self.factor()
            ready = self.cfg["mode"] != "ibus" or (self.link_ok and self.enabled and not self.flt and self.ms >= self.link_hold_until)
            if self.need_rest and self.v == 0:
                self.need_rest = False
            if abs(ask) < neutral and ready and self.ms >= self.brake_until and not self.need_rest:
                self.held = False
                self.armed_after_neutral = True
            if self.held or not self.armed_after_neutral:
                ask = 0.0
            rate = RAMP_UP if abs(ask) > abs(self.vt) else RAMP_DOWN
            self.vt += max(-rate * TICK, min(rate * TICK, ask - self.vt))
            was_moving = abs(self.v) >= 0.003      # the step that crosses 0.003 still counts as moving
            goal = math.copysign(max(0.0, abs(self.vt) - self.slow), self.vt)
            if self.floor:
                self.floor.step(self, TICK)
            else:
                self.v += (goal - self.v) * (TICK / TAU)
            if self.encoder_dead or self.stuck:
                self._blind_step()
            if abs(self.vt) == 0 and abs(self.v) < 0.003:
                if was_moving:
                    self.brake_until = self.ms + 500   # brake_mode stop: 500 ms once still
                self.v = 0.0
            self.pos += self.v * self.cpr * TICK
            if abs(self.v) > 0.005:
                self.last_edge_ms = self.ms
            loop_on = abs(self.vt) > 0 or abs(self.v) > 0.005
            if loop_on and self.ms >= self.next_l:
                self._l_line()
                self.next_l = self.ms + 20
            # The interval follows what the wheel is doing now (contract section 5), not when the last R went out.
            every = 500 if loop_on else (100 if self.ms - self.last_edge_ms < 1000 else 2000)
            if self.ms >= self.next_r and self.ms - self.last_r_ms >= every:
                self._r_line()
            if self.cfg["mode"] == "ibus" and self.ms >= self.next_c:
                self._c_line()
                self.next_c = self.ms + C_EVERY_MS

    def poll(self, t) -> bytes:
        """Advance to time t and return what the node would have sent meanwhile."""
        self.step(t)
        data = "".join(self.out).encode()
        self.out.clear()
        if self.silent_until is not None:
            if t < self.silent_until:
                return b""
            self.silent_until = None
        return data
