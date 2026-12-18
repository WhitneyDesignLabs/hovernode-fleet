"""A STAND-IN for a HoverNode wheel node, for development. IT IS NOT THE FIRMWARE.

It speaks the lines the fleet core reads, with texts copied from NODE-INTERFACE.md (version 2) and from Task 2's
raw lines, and nothing more: boot lines, R lines at the contract's rates, L lines 50 a second while its wheel
turns, `id`, `cfg get` for a few keys, `# ? ...` for anything else. An empty line or `x` stops its wheel, as on a
node. Its wheel moves by itself from a small script, as if a radio drove it (`in=ibus`). Its physics is a toy.

Chip ids of stand-ins start FF:FF:, which no real chip has (a group address, never a device's MAC).
"""
from __future__ import annotations

import math
import random
import re

FW = "v2.8-t82"
TICK = 0.005          # simulation step, s
TAU = 0.15            # measured speed follows the target with this time constant
RAMP_UP, RAMP_DOWN = 1.0, 2.0   # turns/s per s, the node's radio defaults
CAP = 13.0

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
                 tear_every_s=0, restart_every_s=0):
        assert chip.upper().startswith("FF:FF:"), "stand-in chip ids start FF:FF: so they cannot pass for real ones"
        self.chip = chip.upper()
        self.cfg = {"name": name, "machine": machine, "position": position, "side": side, "fwd_dir": fwd_dir,
                    "cpr": str(cpr), "mode": "ibus"}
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
        self._boot(rst="POWERON", banner=False)

    # ------------------------------------------------------------------ state
    def _boot(self, rst="USB", banner=True):
        self.boot += 1
        self.rst = rst
        self.t0 = None               # set at the first step: ms counts from there
        self.ms = 0
        self.vt = 0.0                # ramped target, wire sign, turns/s
        self.v = 0.0                 # measured, wire sign, turns/s
        self.pos = 0.0
        self.last_r_ms = 0
        self.last_r_pos = 0
        self.next_r = 2000
        self.next_l = 0
        self.last_edge_ms = -10_000
        self.stop_code, self.stops = 0, 0
        self.held = False             # stopped by x / empty line: hold at 0 until the script is at neutral
        self.brake_until = -1
        self.armed_after_neutral = False   # safe start: needs neutral first
        if banner:
            for ln in ROM_BANNER:
                self._emit(ln, tearable=False)
        self._emit(f"# BOOT node-fw-v2 {FW} esp32s3 | reset {rst} | boot {self.boot} | speed pin GPIO6 before setup "
                   f"drove it: LOW (0 of 64 samples high), output off, out signal 256 (plain GPIO) | driven low 8226 us "
                   f"after start | LEDC module reset", tearable=False)
        self._emit('# settings: file system LittleFS on "spiffs": 16384 of 131072 bytes used', tearable=False)
        self._emit(f"# node-fw-v2 {FW} esp32s3 A=GPIO4 B=GPIO5 cpr={self.cpr} pcnt=ok | speed GPIO6 mode=pwm pwm 20000 "
                   f"Hz 11 bits on APB 80 MHz: ok | DIR GPIO7 dir=F (driven: high=F, low=R, reads high) BRAKE GPIO8 "
                   f"driven low (off) | cap=13 ramp=10%/s watchdog=1000ms", tearable=False)
        self._emit(f"# settings: file v2 (save #6) | cpr={self.cpr} kp=1.55 ki=23.80 kv=5.45 d0=0.78 kpp=6.00 "
                   f"vmax=0.50 pdz=1 slew=400 cap=13.0 ilim=0.00 kb=25.0 kbe=0.030 lgp=3.50 lgd=1500 lgw=60",
                   tearable=False)
        self._emit("# input mode ibus: serial motion commands refused; safe start (throttle to neutral to arm)",
                   tearable=False)

    def factor(self):
        return -1 if self.cfg["fwd_dir"] == "F" else 1

    def script_speed(self, t):
        """The radio's ask, machine sign, at script time t (s since this boot)."""
        t = t % self.period
        for dur, left, right in self.script:
            if t < dur:
                return left if self.cfg["side"] == "left" else right
            t -= dur
        return 0.0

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

    def command(self, c: str):
        if c in ("", "x", "X"):
            self._stop(1, "x")
            self._emit("# stop (x)")
            return
        if c == "id":
            cf = self.cfg
            self._emit(f'# id chip={self.chip} fw={FW} iface=2 name="{cf["name"]}" machine="{cf["machine"]}" '
                       f'position="{cf["position"]}" side={cf["side"]} fwd_dir={cf["fwd_dir"]} mode={cf["mode"]}',
                       crlf=True)
            return
        if c.startswith("cfg get "):
            k = c[8:]
            if k in self.cfg:
                self._emit(f"# cfg {k}={self.cfg[k]}")
            else:
                self._emit(f"# cfg get: {k} is not a setting")
            return
        self._emit(f"# ? {c}")

    def _stop(self, code, why):
        if abs(self.vt) > 0 or abs(self.v) > 0.005:
            self.stop_code, self.stops = code, self.stops + 1
        self.vt = 0.0
        self.held = True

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
        duty = 0.0 if abs(self.v) < 0.005 else min(CAP, 0.95 + abs(self.v * self.cpr) / 36.0)
        edges = int(abs(self.pos)) // 2
        d = "50" if abs(cps) > 0.5 else "-"
        dirc = "R" if self.vt > 0 or (self.vt == 0 and self.v > 0) else "F"
        brk = 1 if self.ms < self.brake_until else 0
        self._emit(f"R ms={self.ms} duty={duty:.1f} tgt=0.0 cap={CAP:.1f} pos={int(self.pos)} cps={cps:.0f} "
                   f"tps={cps / self.cpr:.2f} | A e={edges} d={d} | B e={edges} d={d} | out=pwm-ok rst={self.rst} "
                   f"boot={self.boot} dir={dirc} brk={brk} in=ibus sim=0 flt=0 stop={self.stop_code} stops={self.stops}")

    def _l_line(self):
        vc, tc = self.v * self.cpr, self.vt * self.cpr
        w = 0 if abs(vc) < 1 else min(400, 1000.0 / abs(vc) * 4)
        u = math.copysign(min(CAP, 0.95 + abs(vc) / 36.0), vc) if abs(vc) >= 1 else 0.0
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
            ask = self.script_speed(self.t_sim - self.t0) * self.factor()
            if abs(ask) < 0.02:
                self.held = False
                self.armed_after_neutral = True
            if self.held or not self.armed_after_neutral:
                ask = 0.0
            rate = RAMP_UP if abs(ask) > abs(self.vt) else RAMP_DOWN
            self.vt += max(-rate * TICK, min(rate * TICK, ask - self.vt))
            was_moving = abs(self.v) > 0.005
            self.v += (self.vt - self.v) * (TICK / TAU)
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
