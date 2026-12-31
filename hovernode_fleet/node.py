"""One record per node, and the link that keeps it up to date.

NodeState is plain data plus `apply()`, which turns parsed lines into state and into events. NodeLink owns one
Transport: it reads, parses, applies, and asks for identity and the settings the page needs at attach and again
whenever the node has restarted. It can send nothing but what protocol.build_line() allows; with configure on
(not --read-only) that adds identify, cfg set name|machine|position|mode and cfg save. With a drive limit (--drive, and
the chip on config/drive.json) the link is also the node's one and only speed sender: see drive_step().
"""
from __future__ import annotations

import math
import threading
import time
from collections import deque
from dataclasses import dataclass, field

from . import protocol
from .drive import BEAT_MAX_S, CHAT, NET, SEND_EVERY_S, SEND_STEP, START_LIMIT_S, Drive, DriveRefused, blocked, switch_on
from .lineage import DRIFT, LineAge
from .protocol import (Parser, RUNAWAY_PART, RX_BAD, RefusedLine, STOP_LINE, V_REPLY, build_line, cfg_set_text, fault_text, fault_words,
                       not_known, rx_text, stop_words, v_line)
from .transport import LineSplitter, Transport, TransportClosed

L_FRESH_S = 1.0          # with no L line for this long, speed comes from the R line
STALE_S = 5.0            # no line at all for this long: stale. An idle R line can come one period (2 s) late
#                          (contract section 8), so a 4 s gap at idle is normal.
C_FRESH_S = 2.0          # a C line older than this no longer describes the transmitter
LATE_EVENT_S = 2.5        # a line that comes this late in the middle of a session is worth an event (R is 2 s apart at rest)
RESTART_MARK_S = 30.0    # how long the "restarted" mark stays up after a restart
READ_RETRY_S = 3.0       # ask again for what has not been answered
SEND_GAP_S = 0.03        # at most one queued line this often (the node took bursts of 7 well; we do not need more)
ASK_EVERY_S = 0.1        # the finer recording's status question: never more often (faster has not been tried on a node)
ASK_REST_S = 5.0         # not asked again this long after the node did not know the question, or did not answer it for ASK_LOST_S
ASK_LOST_S = 1.0
REPLY_WAIT_S = 3.0       # a reply to a configure command is matched to it this long
SYNC_QUIET_S = 0.3       # after an open, this long with no byte means the next byte starts a line
DEAD_S = 10.0            # attached but no byte for this long: a dead link (Task 7: a port Linux still lists can
#                          stop delivering anything without an error). Closed, an event written, picked up again.
NOT_MATCHED = ("other", "torn", "unsupported")   # kinds that do not prove the reader is in step with the node
EVENTS_KEPT = 50
BRAKES_KEPT = 20         # the automatic brake's on and off have a list of their own: hundreds came in 5 min of driving
BRAKE_EVENTS = ("brake on", "brake off")
AGED_KINDS = ("R", "C", "L", "stop_logged", "other")     # what can be history; replies and a boot are always taken

# What the core reads at attach and after every restart: identity, then the settings for placing and labelling.
ATTACH_READS = ("id",) + tuple(f"cfg get {k}" for k in protocol.CFG_READ_KEYS)
V7_READS = tuple(f"cfg get {k}" for k in protocol.CFG_READ_KEYS_V7)      # asked once `id` has said version 7 or later
# The stop list (from version 7) is asked for after the settings and after every new stop, but only from a wheel at rest: 17
# lines at once are work for the node's main loop, and nothing is worth that while it drives.
STOPS_AFTER_S = 1.0      # this long after a stop: the node has written it to its flash by then
STOPS_TRIES = 3          # a list that came torn is asked for again this often, then left until the next stop
WATCHDOG_RESETS = ("WDT", "INT_WDT", "TASK_WDT", "PANIC")
NEW_START_S = 3.0        # a chip whose clock says it started this much later than it did before has started again, whatever its boot
#                          count: that is 1 after every power-up. (A late line is lineage.OLD_S late at most; the clocks drift.)


def _cfg_value(key: str, v: str):
    """A read setting as a Python value, or the text if it is not what the key should hold."""
    if key in ("cpr", "ibus_thr", "ibus_steer", "ibus_enable", "ibus_range", "ibus_auto", "ibus_brake",
               "ibus_sw_on_us", "ibus_frozen_ms"):
        try:
            f = float(v)
            return int(f) if f == int(f) else v
        except ValueError:
            return v
    if key in ("speed_max", "range_lo", "range_mid") + protocol.CFG_READ_KEYS_V7:
        try:
            return float(v)
        except ValueError:
            return v
    if key == "unlock":
        return {"true": True, "1": True, "false": False, "0": False}.get(v, v)
    return v


@dataclass
class NodeState:
    chip: str                                 # the key: the port's USB serial number (the chip's MAC)
    source: str = ""                          # where it is attached, e.g. "serial /dev/serial/by-id/..."
    port: str | None = None                   # the USB port it was last attached on, e.g. "1-1.2" (None: not USB)
    standin: bool = False                     # a stand-in, not a real node
    connected: bool = False

    # identity, from `id`
    id_chip: str | None = None
    fw: str | None = None
    iface: int | None = None
    name: str | None = None
    machine: str | None = None
    position: str | None = None
    side: str | None = None
    fwd_dir: str | None = None
    id_mode: str | None = None
    unlock: bool | None = None
    id_at: float | None = None
    chip_mismatch: bool = False

    cpr: int | None = None
    cfg: dict = field(default_factory=dict)   # the read settings (protocol.CFG_READ_KEYS), as the node last said

    # from R lines
    mode: str | None = None
    duty: float | None = None
    cap: float | None = None
    pos: int | None = None
    brake: bool | None = None
    flt: int | None = None
    stop: int | None = None
    stops: int | None = None
    last_fault: int | None = None             # version 10: the last fault stop since the chip's start; stays when it is armed again
    faults: int | None = None                 # ... and how many there were
    tries: int | None = None                  # ... and how many of that kind within a minute (1 to 3)
    # the wheel's own stops (protocol.OWN_STOPS) seen since this program started, oldest first:
    # {"at" wall time, "mono", "code", "flt", "tries", "locked"}
    own_stops: deque = field(default_factory=lambda: deque(maxlen=EVENTS_KEPT))
    own_count: int = 0
    own_locked: int = 0                       # how many of them latched
    _own_ahead: int = 0                       # own stops told by their own line (+) or by faults= (-), and not yet by the other
    stop_at: float | None = None              # wall-clock time the current stops= count was first seen (None: at attach)
    rst: str | None = None
    boot: int | None = None
    ms: int | None = None
    sim: bool | None = None
    out: str | None = None
    r_tps: float | None = None
    r_at: float | None = None
    vt: float | None = None                   # target, wire sign, turns/s (every mode; 0 with no speed loop)
    en: bool | None = None                    # None in serial mode ('-')
    arm: bool | None = None
    ph: str | None = None
    rx: str | None = None
    rxsame: int | None = None
    src: str | None = None                    # radio | usb; None in serial and pot modes

    # from L lines (counts/s on the wire)
    l_loop: str | None = None
    l_tg: float | None = None
    l_v: float | None = None
    l_u: float | None = None                  # the push now, signed %
    l_p: int | None = None                    # the encoder's count (as pos= on the R line)
    l_at: float | None = None

    # from C lines (radio mode)
    ch: list | None = None
    c_rx: str | None = None
    c_ms: int | None = None
    c_at: float | None = None

    # the stop list kept in the chip (version 7), newest first, as last read whole; None: not read
    stop_list: list | None = None
    stop_list_at: float | None = None         # wall time of that reading
    stop_total: int | None = None             # stops since the chip's list began
    stop_start: int | None = None             # this start of the chip, counted through power-offs
    hang_at: float | None = None              # wall time a hang (stop code 22) was last seen; until the operator clears it
    hang_text: str = ""
    dead: dict | None = None                  # the dead-encoder mark {"at", "text"} (deadwheel.py, set by the fleet)

    setup_mode: bool = False                  # the node's Wi-Fi setup mode (seen from its own lines)
    unsaved: bool = False                     # a setting was changed from here and not saved since

    # health
    last_line_at: float | None = None
    attached_at: float | None = None
    restarts: int = 0
    start_at: float | None = None             # when this start of the chip was, on this program's clock (arrival minus ms=)
    start_seen: float = 0.0                   # when that was last worked out
    start_told: bool = False                  # this start of the chip is in the event record
    restarted_at: float | None = None
    restart_why: str = ""
    lines: int = 0
    dropped: int = 0                          # started like a known line, did not match it whole
    unknown: int = 0                          # lines of other kinds (counted, not parsed)
    secret: int = 0                           # lines withheld because they may carry the setup password
    unsupported: int = 0                      # data lines from a node of another interface version
    by_kind: dict = field(default_factory=dict)
    recent: list = field(default_factory=list)  # (t, text) of the last few lines that matched a safe pattern
    last_plain: tuple | None = None           # (wall time, text) of the last plain `#` line that passed the filter
    last_reply: tuple | None = None           # (wall time, text) of the last reply to a configure command
    events: deque = field(default_factory=lambda: deque(maxlen=EVENTS_KEPT))   # (wall time, text), oldest first
    brake_events: deque = field(default_factory=lambda: deque(maxlen=BRAKES_KEPT))
    brake_changes: int = 0                    # brake on/off since this program started
    old_lines: int = 0                        # lines the chip had stored while its port was closed: history, not used
    report_id: bool = True                    # put the next id reply in the events (after attach, restart, change)
    report_r: bool = True                     # put the next R line's boot facts in the events
    attach_error: str | None = None           # why the last try to attach failed (cleared by the first good line)
    attach_tries: int = 0                     # failed tries since the last good line
    attach_error_at: float | None = None      # wall time of the last failed try
    echo_open: bool | None = None             # was Linux's echo on when the port was opened (None: not known)
    echoes: int = 0                           # lines the node answered with "# ?" that this program never sent
    handovers: int = 0                        # times the node said its handover switch moved (`# handover:`)
    handover_check: bool = True               # the handover switch has not been read since the attach or restart
    handover_at_attach: bool = False          # it was on then: echoed text could be taken as a speed (request 005)

    # ------------------------------------------------------------------ derived values
    _last_ident: str = ""
    stops_tell: bool = False                  # the next whole stop list goes into the event record: one at every attach
    drive_says: tuple | None = None           # (wall time, text): the node's newest `# drive:` line, why it is armed or not
    _list_in: dict | None = None              # the stop list being read: its head and the items so far
    _list_whole: bool = False                 # the last stop list read came whole

    @property
    def iface_ok(self) -> bool | None:
        return None if self.iface is None else self.iface in protocol.SUPPORTED_IFACES

    def machine_factor(self) -> int | None:
        """Wire sign to the machine's sign (contract section 3): -1 if fwd_dir is F, +1 if R."""
        if self.fwd_dir == "F":
            return -1
        if self.fwd_dir == "R":
            return 1
        return None

    def speed(self, now: float) -> dict:
        """Measured and target speed in turns/s, wire sign and machine sign, and where they came from.
        Target: the L line's while the loop runs, else the R line's vt= (version 5: every mode)."""
        src, meas, tgt = None, None, None
        if self.l_at is not None and now - self.l_at <= L_FRESH_S and self.cpr:
            meas, tgt, src = self.l_v / self.cpr, self.l_tg / self.cpr, "L"
        elif self.r_tps is not None:
            meas, tgt, src = self.r_tps, self.vt, "R"
        f = self.machine_factor()
        return {
            "source": src,
            "wire": meas, "target_wire": tgt,
            "machine": None if meas is None or f is None else meas * f,
            "target_machine": None if tgt is None or f is None else tgt * f,
        }

    def age(self, now: float) -> float | None:
        return None if self.last_line_at is None else now - self.last_line_at

    def stale(self, now: float) -> bool:
        a = self.age(now)
        if a is None:
            return self.attached_at is not None and now - self.attached_at > STALE_S
        return a > STALE_S

    def history(self, p: protocol.Parsed, now: float):
        """A line about the past (lineage.py): counted, and it shows the link is alive. Nothing else is taken from it."""
        self.lines += 1
        self.old_lines += 1
        self.last_line_at = now
        self.by_kind[p.first or p.kind] = self.by_kind.get(p.first or p.kind, 0) + 1

    def c_fresh(self, now: float) -> bool:
        return self.c_at is not None and now - self.c_at <= C_FRESH_S

    def restarted_recently(self, now: float) -> bool:
        return self.restarted_at is not None and now - self.restarted_at <= RESTART_MARK_S

    def _handover_seen(self, on: bool | None) -> list[str]:
        """The handover switch as just read. On at the first reading after an attach or a restart: a warning that
        stays up until it has been seen off (Task 9 A5: the node's own text, echoed by Linux, could then be taken
        as a speed)."""
        if on is None:
            return []
        if self.handover_check:
            self.handover_check = False
            self.handover_at_attach = on
            return ["WARNING: the radio's handover switch was ON when this node attached: switch it off"] if on else []
        if self.handover_at_attach and not on:
            self.handover_at_attach = False
            return ["the handover switch is off now (it was on when the node attached)"]
        return []

    def motion(self, now: float, max_age: float) -> tuple[int, float, float, float] | None:
        """(encoder count, push in %, speed in turns/s, both without sign, when) from the newest L or R line;
        None if neither is newer than max_age."""
        l_at, r_at = self.l_at or -math.inf, self.r_at or -math.inf
        if now - max(l_at, r_at) > max_age:
            return None
        if l_at > r_at and self.l_p is not None:
            return self.l_p, abs(self.l_u), abs(self.l_v) / (self.cpr or 328), l_at
        return self.pos, abs(self.duty), abs(self.r_tps), r_at

    def at_rest(self, now: float) -> bool:
        """The last R line is recent, and says no push, no target and no speed."""
        return (self.r_at is not None and now - self.r_at <= 2.6 and not self.duty and not self.vt and
                not self.r_tps and (self.l_at is None or self.l_at <= self.r_at))

    def _own_stop(self, now: float, wall: float, code: int, flt: int):
        """The wheel stopped by itself. The same stop may come twice, by its own line and by faults= on the R line: whichever is first."""
        self.own_stops.append({"at": wall, "mono": now, "code": code, "flt": flt, "tries": None, "locked": False})
        self.own_count += 1

    def _own_tail(self, wall: float):
        """What only the R line says about the newest own stop: which try it was, and whether it latched."""
        e = self.own_stops[-1] if self.own_stops else None
        if e is None or wall - e["at"] > 5.0 or e["code"] == 5:
            return
        if e["flt"] == self.last_fault and self.tries and e["flt"] in protocol.LOCKS_AT_THREE:
            e["tries"] = self.tries
        if not e["locked"] and self.flt and self.flt == e["flt"]:
            e["locked"] = True
            self.own_locked += 1

    def stop_why(self) -> str:
        """The last stop in words, from the R line; version 10 also says which fault it was."""
        named = self.stop == protocol.STOP_FAULT and self.last_fault
        return stop_words(self.stop) + (f": {fault_words(self.last_fault)}" if named else "") + f" (code {self.stop})"

    def _hang(self, now: float, wall: float, how: str) -> list[str]:
        """A hang was seen: its own mark and its own event. The same one told by several lines is one event."""
        again = self.hang_at is not None and wall - self.hang_at < 5.0
        after = "" if self.attached_at is None else (f", {max(0.0, now - self.attached_at):.1f} s after this program "
                                                     f"opened its port")
        self.hang_at = wall
        if again:
            return []
        self.hang_text = f"{how}{after}"
        return [f"HANG (stop code 22): {self.hang_text}. Tell the node side (their reply 008)"]

    def _stops_read(self, now: float, wall: float) -> list[str]:
        """The end of a stop list: keep it if it came whole. A hang or a restart under drive that this program had not
        seen is an event; an old one (Task 103's bench tests are in these lists) is only shown in the list."""
        got, self._list_in = self._list_in, None
        if got is None or [e["i"] for e in got["items"]] != list(range(1, got["count"] + 1)):
            self._list_whole = False
            return ["the stop list came incomplete: not used"]
        self._list_whole = True
        known, ev = self.stop_total, []
        for e in reversed(got["items"]):
            if known is not None:
                new = e["n"] > known
            else:                           # the first reading: only what this start of the chip can have interrupted
                new = e["boot"] == got["start"] or (e["boot"] == got["start"] - 1 and self.rst in WATCHDOG_RESETS)
            if new and e["code"] == protocol.STOP_HANG:
                ev += self._hang(now, wall, "in the chip's stop list")
            elif new and e["code"] == protocol.STOP_RESTART:
                ev.append(f"in the chip's stop list: {stop_words(protocol.STOP_RESTART)} (code 23)")
        self.stop_list, self.stop_list_at = got["items"], wall
        self.stop_total, self.stop_start = got["total"], got["start"]
        if self.stops_tell:                 # the chip's own memory of its stops, kept where a new start can not push it out (node reply 020)
            self.stops_tell = False
            ev.append(f"at this attach the chip's stop list says: {len(got['items'])} kept of {got['total']}, start {got['start']}, newest first" +
                      "".join(f" | n={e['n']} boot={e['boot']} ms={e['ms']} code={e['code']} flt={e['flt']} duty={e['duty']} vt={e['vt']} v={e['v']} "
                              f"mode={e['mode']} part={e['part']}" for e in got["items"]))
        return ev

    def commander(self) -> str:
        """Who sets this wheel's speed, in plain words."""
        if self.mode == "serial":
            return "USB (serial mode)"
        if self.mode == "pot":
            return "the knob (pot mode)"
        if self.mode == "ibus":
            return {"radio": "the radio sticks", "usb": "USB v through the handover switch"}.get(self.src, "radio mode")
        return "-"

    # ------------------------------------------------------------------ applying lines
    def apply(self, p: protocol.Parsed, now: float, wall: float | None = None) -> tuple[bool, list[str]]:
        """Update from one parsed line. Returns (restarted, events): events are short texts for the event list."""
        wall = time.time() if wall is None else wall
        self.lines += 1
        self.last_line_at = now
        self.by_kind[p.first or p.kind] = self.by_kind.get(p.first or p.kind, 0) + 1
        ev: list[str] = []
        if p.kind == "torn":
            self.dropped += 1
            return False, [f"dropped a line that did not match its whole pattern ({p.torn_kind})"]
        if p.kind == "unsupported":
            self.unsupported += 1
            return False, []
        if p.kind == "secret":
            self.secret += 1
            if p.fields and p.fields.get("setup") and not self.setup_mode:
                self.setup_mode = True
                ev.append("setup mode on (its line withheld: it carries the setup password)")
            return False, ev
        if p.kind == "other":
            self.unknown += 1
            if p.fields and p.fields.get("setup") is False and self.setup_mode:
                self.setup_mode = False
                ev.append("setup mode off")
            if p.plain:
                self.last_plain = (wall, p.plain)
                if p.plain.startswith("# drive: "):
                    self.drive_says = (wall, p.plain[9:].split(" | t=")[0])
            return False, ev
        if p.text is not None:
            self.recent.append((now, p.text))
            del self.recent[:-8]
        f = p.fields
        restart = None
        if p.kind == "R":
            boot, ms = int(f["boot"]), int(f["ms"])
            if self.boot is not None and boot > self.boot:
                restart = f"boot {self.boot} -> {boot}, rst={f['rst']}"
            elif self.boot is not None and boot == self.boot and self.ms is not None and ms < self.ms:
                restart = f"ms went back ({self.ms} -> {ms}), rst={f['rst']}"
            elif self.boot is not None and boot < self.boot:
                restart = f"boot {self.boot} -> {boot} (power cycled?), rst={f['rst']}"
            elif self.start_at is not None and (now - ms / 1000 - self.start_at >
                                                NEW_START_S + DRIFT * (now - self.start_seen)):
                restart = f"its clock began later than before (power cycled while nobody read it), rst={f['rst']}"
            self.start_at, self.start_seen = now - ms / 1000, now
            first = self.stops is None or restart is not None
            if int(f["stop"]) == protocol.STOP_HANG and (first or int(f["stops"]) > self.stops):
                ev += self._hang(now, wall, "the node's program stood still with the wheel driven; it cut its speed output")
            stops, stop, flt = int(f["stops"]), int(f["stop"]), int(f["flt"])
            last, faults, tries = (None if f[k] is None else int(f[k]) for k in ("last", "faults", "tries"))
            new = 0 if first or faults is None or self.faults is None else max(0, faults - self.faults)
            self.last_fault, self.faults, self.tries = last, faults, tries
            if first:
                self._own_ahead = 0
            for _ in range(new):                                # a fault stop whose own line did not come (or not yet)
                if self._own_ahead <= 0:
                    self._own_stop(now, wall, {4: 21, 5: 20}.get(last, protocol.STOP_FAULT), last)
                self._own_ahead -= 1
            mode, brake, sim = f["mode"], f["brk"] == "1", f["sim"] == "1"
            src = None if f["src"] == "-" else f["src"]
            rx = None if f["rx"] == "-" else f["rx"]
            if not first:
                if stops > self.stops:
                    which = f": {fault_words(last)}" if stop == protocol.STOP_FAULT and last else ""
                    ev.append(f"stop: {stop_words(stop)}{which} (code {stop}; {stops} since boot)" +
                              ("; not latched: the wheel is ready again by itself at neutral and at rest"
                               if which and not flt else ""))
                    self.stop_at = wall
                if flt != self.flt:
                    ev.append(f"fault: {fault_words(flt)} (code {flt})" if flt else
                              f"fault cleared (was {fault_words(self.flt)})")
                if mode != self.mode:
                    ev.append(f"mode {self.mode} -> {mode}")
                if brake != self.brake:
                    ev.append("brake on" if brake else "brake off")
                if src != self.src and mode == self.mode:
                    ev.append(f"commanding: {src or '-'} (was {self.src or '-'})")
                if sim != self.sim:
                    ev.append("simulated wheel on" if sim else "simulated wheel off")
                if rx != self.rx and (rx in protocol.RX_BAD or self.rx in protocol.RX_BAD) and mode == self.mode:
                    ev.append(f"radio link: {rx_text(rx, None) if rx != 'same' else 'frames unchanged'}"
                              f" (was {self.rx or '-'})")
            elif restart is not None:
                self.stop_at = None
            self.boot, self.ms = boot, ms
            self.duty, self.cap = float(f["duty"]), float(f["cap"])
            self.pos = int(f["pos"])
            self.brake = brake
            self.flt, self.stop, self.stops = flt, stop, stops
            self._own_tail(wall)
            self.rst, self.mode, self.sim, self.out = f["rst"], mode, sim, f["out"]
            self.r_tps, self.r_at = float(f["tps"]), now
            if restart is not None or not self.start_told:      # why it started, for the record (node reply 015, item 5)
                self.start_told = True
                ev.append(f"chip start: reset reason {f['rst']}, boot count {boot}, {ms / 1000:.1f} s before this line" +
                          ("" if f["rst"] == "POWERON" else ": NOT A PLAIN POWER-ON"))
            if self.report_r and restart is None:
                self.report_r = False
                ev.append(f"status: boot={boot} rst={f['rst']} up {ms / 1000:.0f} s, mode {mode}, sim={f['sim']}, "
                          f"stop={stop} stops={stops}, flt={flt}, out={f['out']}")
            self.vt = float(f["vt"])
            self.en = None if f["en"] == "-" else f["en"] == "1"
            self.arm = None if f["arm"] == "-" else f["arm"] == "1"
            self.ph = None if f["ph"] == "-" else f["ph"]
            self.rx, self.src = rx, src
            self.rxsame = None if f["rxsame"] == "-" else int(f["rxsame"])
            if restart is None and mode == "ibus" and rx not in RX_BAD:
                ev += self._handover_seen(src == "usb")
        elif p.kind == "L":
            self.l_loop, self.l_tg, self.l_v, self.l_at = f["loop"], float(f["tg"]), float(f["v"]), now
            self.l_u, self.l_p = float(f["u"]), int(f["p"])
            if self.boot is not None and self.ms is not None and int(f["ms"]) < self.ms - 1000:
                restart = f"ms went back ({self.ms} -> {f['ms']})"
                self.ms = int(f["ms"])
        elif p.kind == "C":
            self.ch, self.c_rx, self.c_ms, self.c_at = f["ch"], f["rx"], int(f["ms"]), now
            if self.c_rx not in RX_BAD:
                ev += self._handover_seen(switch_on(self))
        elif p.kind == "boot":
            restart = f"boot line (boot {f['boot']}, reset {f['reset']})"
            self.boot, self.ms = int(f["boot"]), 0
        elif p.kind == "id":
            iface = int(f["iface"])
            ident = p.text[len("# id "):]
            if self.report_id or (self.id_at is not None and ident != self._last_ident):
                self.report_id = False
                ev.append(f"identity: {ident}")
            self._last_ident = ident
            if iface not in protocol.SUPPORTED_IFACES and self.iface != iface:
                ev.append(f"interface {iface}, not supported (this program speaks {protocol.IFACE_WORDS}): "
                          f"its status lines are counted, not read")
            self.id_chip, self.fw, self.iface = f["chip"], f["fw"], iface
            self.name, self.machine, self.position = f["name"], f["machine"], f["position"]
            self.side, self.fwd_dir, self.id_mode = f["side"], f["fwd_dir"], f["mode"]
            self.unlock = None if f["unlock"] is None else f["unlock"] == "1"
            self.id_at = now
            self.chip_mismatch = f["chip"] != self.chip
        elif p.kind == "cfg":
            k, v = f["key"], f["value"]
            val = _cfg_value(k, v)
            self.cfg[k] = val
            if k == "cpr" and isinstance(val, int) and 100 <= val <= 2000:
                self.cpr = val
            elif k in ("name", "machine", "position", "side", "fwd_dir"):
                setattr(self, k, v)
            if f.get("set"):
                self.unsaved = True
                self.last_reply = (wall, p.text)
        elif p.kind in ("identify", "set_refused", "saved", "save_refused"):
            self.last_reply = (wall, p.text)
            if p.kind == "saved":
                self.unsaved = False
        elif p.kind == "stop_logged":
            code, fc = int(f["code"]), self.machine_factor() or 1
            if code == protocol.STOP_HANG:
                ev += self._hang(now, wall, "the node logged it as a stop")
            if code in protocol.OWN_STOPS:
                counted = code != 5 and self.iface in protocol.FAULT_TAIL_IFACES
                if not counted or self._own_ahead >= 0:
                    self._own_stop(now, wall, code, int(f["flt"]))
                    self._own_tail(wall)
                self._own_ahead += counted
            part = RUNAWAY_PART.get(f["part"])
            ev.append(f"STOP LOGGED n={f['n']} code={code}: {f['why']}"
                      + (f"; fault {fault_words(int(f['flt']))}" if f["flt"] != "0" else "") + (f", {part}" if part else "")
                      + f"; just before it: push {float(f['duty']) * fc:+.1f} %, target {float(f['vt']) * fc:+.2f}, "
                        f"speed {float(f['v']) * fc:+.2f} turns/s")
        elif p.kind == "stops_head":
            self._list_in = {"count": int(f["count"]), "total": int(f["total"]), "start": int(f["start"]), "items": []}
        elif p.kind == "stops_item":
            if self._list_in is not None:
                e = {k: int(f[k]) for k in ("i", "n", "boot", "ms", "code", "flt")}
                e.update({k: float(f[k]) for k in ("duty", "vt", "v")}, mode=f["mode"], sim=f["sim"] == "1",
                         part=f["part"], why=f["why"])
                self._list_in["items"].append(e)
        elif p.kind == "stops_end":
            ev += self._stops_read(now, wall)
        elif p.kind == "hang":
            if f["stood"]:
                ev += self._hang(now, wall, f"the node's program stood still for {f['stood']} ms with the wheel driven")
            elif f["driven"] == "HANG":
                ev += self._hang(now, wall, f"the chip restarted out of a hang with the wheel driven (reset {f['reset']})")
            elif f["driven"]:
                ev.append(f"the chip restarted with the wheel driven (reset {f['reset']})")
            else:
                ev.append("the node's program hung at speed output 0 and the chip restarted")
        if restart:
            if p.kind != "R":                    # the next R line says how this start began
                self.start_told, self.start_at = False, None
            self.restarts += 1
            self.restarted_at = now
            self.restart_why = restart
            self.unsaved = False      # a restart loads the saved file: whatever was unsaved is gone
            self.report_id = self.report_r = True
            # the speed and radio records from before the restart no longer hold
            self.l_at = None
            self.c_at = None
            self._list_in = None
            if p.kind != "R":
                self.r_at = None
            self.handover_check = True
            ev.insert(0, f"restarted: {restart}")
            return True, ev
        return False, ev


OWN_TOP = ("pivot", "stretch")      # kinds of move with a top speed of their own, above that of one Start (moves.py)


class NodeLink:
    """Keeps one NodeState up to date from one Transport. Thread-safe snapshots through `lock`.

    Every line goes out from the link's own thread, one at a time from a queue; the page only queues.
    """

    def __init__(self, transport: Transport, state: NodeState, clock=time.monotonic, on_event=None,
                 configure: bool = False, dead_s: float = DEAD_S, drive_limit: float | None = None,
                 beats: dict | None = None, drive_seconds: float = START_LIMIT_S, drive_hold=None, on_line=None,
                 on_settings=None, asked=None, on_wheel=None):
        self.t = transport
        self.dead_s = dead_s
        self.matched = False            # a whole known line has arrived since the open: only then is anything sent
        self.open_error: Exception | None = None   # set when the thread's own open failed
        self.got_line = False           # at least one whole known line since the open
        self.state = state
        self.clock = clock
        self.lock = threading.Lock()
        self.parser = Parser()
        self.splitter = LineSplitter()
        self.on_event = on_event or (lambda node, text: None)
        self.configure = configure      # False: the reads only (--read-only)
        self.queue: deque[str] = deque()
        self.qlock = threading.Lock()
        self.need_reads: set[str] = set(ATTACH_READS)   # asked at attach and after every restart
        self.asked_at = None
        self.last_send_at = None
        self.pending: dict | None = None  # the configure command waiting for its reply
        self.readback: dict = {}        # text keys set from the page whose read-back is still to come
        self.sent = []                  # (t, text) of every line sent, for tests and the record
        self._stop = threading.Event()
        self.thread = None
        self.opened_at = self.last_data_at = None
        # brain drive (Task 9). drive_limit None: this node can be sent neither `v` nor `x`, whoever asks.
        # The page's drive mode switch sets it and takes it away again (set_drive_limit).
        self.drive_limit = drive_limit
        self.limit_ends = False           # drive mode was turned off while this wheel was being driven: `x` first, then no limit
        self.beats = beats if beats is not None else {}   # page -> when it was last heard from (kept by the fleet)
        self.drive_seconds = drive_seconds                # one Start drives this long at most
        self.drive_hold = drive_hold or (lambda since=None: None)    # the machine's own reason not to drive (the dead-encoder mark)
        self.on_line = on_line or (lambda chip, text, now, wall, old: None)    # every whole R, C and live L line (the recorder)
        self.asked = asked or (lambda: False)             # whether the finer recording wants this wheel's status now
        self.on_wheel = on_wheel or (lambda chip, pos, push, now: None)    # counts and push from every live R, L and status line
        self.ask_at: float | None = None                  # when to ask next; None: not asking
        self.ask_waits: float | None = None               # asked at, and no answer yet
        self.ages = LineAge()
        self.stored = [0, 0.0]           # the burst being read: how many old lines, the oldest one's age
        self.first_live = False
        self.on_settings = on_settings or (lambda chip: None)             # identity and settings have been read
        self.stops_want: float | None = None      # ask for the stop list from this time on; None: not wanted
        self.stops_tries = 0
        self.dlock = threading.Lock()     # guards the three below: the page asks, the link's thread acts
        self.drive: Drive | None = None
        self.stop_asked: str | None = None
        self.node_refused: str | None = None
        self.node_stopped: str | None = None      # the node's own announcement of a stop: quicker than its next R line
        self.last_x_at: float | None = None

    # -------------------------------------------------------------- what the page may ask for
    def _queue(self, cmd: str):
        build_line(cmd, configure=self.configure)       # refuse at once, before it is queued
        with self.qlock:
            self.queue.append(cmd)

    def identify(self):
        self._queue("identify")

    def set_text(self, key: str, text: str):
        """cfg set name|machine|position <text>, then read it back. Raises RefusedLine if the text breaks a rule."""
        line = cfg_set_text(key, text)
        self._queue(line)
        self._queue(f"cfg get {key}")
        self.readback[key] = True

    def set_mode(self, mode: str):
        """cfg set mode serial|ibus on a stopped node, then read it back; not saved. Raises RefusedLine with the
        reason. The node checks again that its wheel is stopped, and says so if it refuses."""
        now = self.clock()
        with self.lock:
            st, sp = self.state, self.state.speed(now)["machine"]
            if not st.connected or st.stale(now) or st.r_at is None:
                raise RefusedLine("the node is not live")
            if not st.iface_ok:
                raise RefusedLine("the node's interface version is not known or not supported")
            if self.drive is not None:
                raise RefusedLine("the brain is driving this wheel: stop it first")
            if (sp is not None and abs(sp) >= 0.02) or st.vt or st.duty:
                raise RefusedLine("the wheel is not stopped")
            if st.mode == mode:
                raise RefusedLine(f"the node is already in mode {mode}")
        self._queue(f"cfg set mode {mode}")
        self._queue("cfg get mode")
        self.readback["mode"] = True

    def save(self):
        """cfg save. The page asks for a confirm before it calls this."""
        self._queue("cfg save")

    # -------------------------------------------------------------- brain drive: the node's one speed sender
    def drive_blocked(self, now: float, target: float | None = None) -> str | None:
        """Why Start would be refused now; None if it would be taken. Call with self.lock held."""
        if self.drive_limit is None:
            return "this chip is not on the drive list"
        if self.need_reads:
            return "the node's settings are still being read"
        why = self.drive_hold() or blocked(self.state, now, target)
        if why is None and self.last_x_at is not None and self.state.r_at <= self.last_x_at + 0.1:
            why = "waiting for the node's next status line after the stop"
        return why

    def drive_start(self, target: float, owner: str):
        """Begin sending `v`. target: turns/s in the machine's sign. Raises DriveRefused with the reason."""
        with self.dlock:
            now = self.clock()
            if self.drive_limit is None:
                raise DriveRefused("this chip is not on the drive list")
            if self.drive is not None or self.stop_asked is not None or self.limit_ends:
                raise DriveRefused("it is already being driven" if self.drive else "it is just being stopped")
            if isinstance(target, bool) or not isinstance(target, (int, float)) or not math.isfinite(target):
                raise DriveRefused("the target is not a number")
            target = round(float(target), 3)
            if target == 0:
                raise DriveRefused("the target is 0: set a target first")
            if abs(target) > self.drive_limit:
                raise DriveRefused(f"{target:+.2f} is above the limit of {self.drive_limit:.2f} turns/s")
            if now - self.beats.get(owner, -math.inf) > BEAT_MAX_S:
                raise DriveRefused("this page is not being heard from")
            with self.lock:
                why = self.drive_blocked(now, target)
                if why:
                    raise DriveRefused(why)
                wire = target * self.state.machine_factor()
                d = Drive(target, wire, owner, self.state.stops, self.state.restarts, now)
            build_line(v_line(wire), drive_limit=self.drive_limit)
            self.node_refused = self.node_stopped = None
            self.drive = d
            self.on_event(self.state.chip, f"brain drive: start, target {target:+.3f} turns/s (+ is forward for the "
                                           f"machine; on the wire: {v_line(wire)})")

    def set_drive_limit(self, limit: float | None, why: str = ""):
        """Drive mode turned on (a limit) or off (None). Off ends a running drive with its `x`; from then on this link can send
        neither `v` nor `x`. A wheel that nothing here drives is sent nothing: the radio may be driving it."""
        with self.dlock:
            if limit is None and (self.drive is not None or self.stop_asked is not None):
                self.stop_asked, self.limit_ends = self.stop_asked or why, True
            else:
                self.drive_limit, self.limit_ends = limit, False

    def drive_stop(self, why: str):
        """Stop, whoever is driving. The link's thread sends one `x` at its next step (within about 50 ms), also
        when nothing is being driven from here."""
        if self.drive_limit is None:
            raise DriveRefused("this chip is not on the drive list")
        with self.dlock:
            self.stop_asked = why

    def _drive_over(self, d: Drive, now: float) -> str | None:
        """The first reason to end this drive, or None."""
        with self.lock:
            st = self.state
            if st.restarts != d.restarts:
                return "the node restarted"
            if st.flt:                       # its line can come before the stop is counted (RF, 27 Dec 2026)
                return fault_text(st.flt)
            if st.stops != d.stops:
                return f"the node stopped: {st.stop_why()}"
            if d.move is not None and self.node_stopped:
                return self.node_stopped
            hold = self.drive_hold(d.started)
            if hold:
                return hold
            if d.move is None and now - d.started >= self.drive_seconds:
                return f"the time limit of {self.drive_seconds:g} s for one Start is up"
            if d.owner not in (CHAT, NET) and now - self.beats.get(d.owner, -math.inf) > BEAT_MAX_S:
                return "the page that started it is gone (closed, hidden or cut off)"
            if self.node_refused:
                return f"the node did not take the speed: {self.node_refused}"
            if self.need_reads:
                return "the node's settings are being read again"
            return blocked(st, now, d.target or None)

    def _drive_write(self, cmd: str, now: float, top: float = 0.0):
        """top: the highest speed of the move this wheel is part of. In a pivot, and where a net steers, it may be above the limit of one Start (config/drive.json)."""
        line = build_line(cmd, drive_limit=None if self.drive_limit is None else max(self.drive_limit, top))
        self.t.write(line)
        self.sent.append((now, line.text))
        del self.sent[:-20000]

    def drive_step(self, now: float):
        """Called on every pass of the link's own thread: end the drive at the first reason, else send `v` when due."""
        if self.drive_limit is None:
            return
        with self.dlock:
            d, asked = self.drive, self.stop_asked
            self.stop_asked = None
            mv = d.move if d else None
            # a move that another wheel, STOP or the clock has ended: its reason, not what this wheel sees because of it
            why = asked or (mv.why if mv is not None else None)
            if not why and d:
                if mv is not None:
                    with self.lock:
                        d.target = mv.speed_for(self.state.chip, self.state, now)
                    d.wire = d.target * (self.state.machine_factor() or 0)
                why = self._drive_over(d, now)
                if mv is not None:
                    if why:                  # say which wheel, unless the reason is not one wheel's
                        shared = why.startswith(("the page that started it", f"{self.state.machine} "))
                        why = why if shared else f"{self.state.position}: {why}"
                    else:
                        with self.lock:
                            why = mv.over(self.state.chip, self.state, now)
                    if why:
                        mv.finish(why, now)
                        why = mv.why
            if why:
                self.drive = None
                try:
                    self._drive_x(why, d, now)
                finally:
                    if self.limit_ends:
                        self.drive_limit, self.limit_ends = None, False
            elif d and (d.last_sent is None or now - d.last_sent >= SEND_EVERY_S or mv is not None and (
                    abs(d.target - d.sent_target) >= SEND_STEP or not d.target and d.sent_target)):
                self._drive_write(v_line(d.wire), now, mv.top if mv is not None and mv.kind in OWN_TOP else 0.0)
                d.last_sent, d.sent_target = now, d.target

    def _drive_x(self, why: str, d: Drive | None, now: float):
        was = f"was {d.target:+.3f} turns/s for {now - d.started:.1f} s" if d else "nothing was being driven from here"
        try:
            self._drive_write(STOP_LINE, now)
        except Exception as e:  # noqa: BLE001
            self.on_event(self.state.chip, f"brain drive: stop: {why} ({was}). x COULD NOT BE SENT ({e}): the "
                                           f"node's own 1 s watchdog stops the wheel")
            raise
        self.last_x_at = now
        self.on_event(self.state.chip, f"brain drive: stop: {why} ({was}). Sent x")

    def _drive_reply(self, p: protocol.Parsed, text: str):
        """The node's answer to a `v`: the first is written down; a refusal or a dropped `v` ends the drive."""
        with self.dlock:
            d = self.drive
            if d is None or p.plain is None or not text.startswith(("# v ", "# v:", "# refused v")):
                return
            m = V_REPLY.match(text)
            no = "refused" in text or " dropped" in text or text.startswith("# v:")
            if not no and m is None:                                 # torn: neither a yes nor a no; the next `v` gets its own
                return
            early = d.move is not None and d.move.begun is None      # a move's first `v 0`: a node that is just arming
            if no and not (early and " dropped" in text):            # drops it, and gets the next one
                self.node_refused = text
            elif not no and d.move is not None:
                d.move.taken(self.state.chip, self.clock())
            if no and not early or not d.replied:
                d.replied = True
                self.on_event(self.state.chip, f"reply: {text}")

    # -------------------------------------------------------------- one step, used by the thread and by tests
    def open(self):
        self.t.open()
        self.splitter.reset()
        self.ages.opened()
        self.stored = [0, 0.0]
        self.first_live = False
        self.matched = self.got_line = False
        self.opened_at = self.last_data_at = self.clock()
        echo = getattr(self.t, "echo_at_open", None)
        with self.lock:
            self.state.connected = True
            self.state.attached_at = self.clock()
            self.state.report_id = self.state.report_r = True
            self.state.source = self.t.describe
            self.state.echo_open = echo
            self.state.r_at = self.state.c_at = None       # nothing from before this open counts as fresh
            self.state.handover_check = self.state.stops_tell = True
            self.state.drive_says = None
        how = "" if echo is None else ("; echo was ON at the open, set off" if echo else "; echo already off")
        self.on_event(self.state.chip, f"attached ({self.t.describe}{how})")

    def close(self):
        try:
            self.t.close()
        finally:
            with self.lock:
                self.state.connected = False
            self.on_event(self.state.chip, "detached")

    def send(self, cmd: str):
        line = build_line(cmd, configure=self.configure)   # refuses anything not on the closed list
        self.t.write(line)
        now = self.clock()
        self.sent.append((now, line.text))
        self.last_send_at = now
        if line.text not in protocol.READ_LINES:
            self.pending = {"cmd": line.text, "at": now}
            self.on_event(self.state.chip, f"sent: {line.text}")

    def _want_stops(self, at: float):
        self.stops_want, self.stops_tries = at, 0

    def _unasked(self, what: tuple, p: protocol.Parsed, now: float):
        """The node said `# ? <line>`: it got a line it does not know. If this program never sent that line, it
        came from somewhere else: Linux echoing the node's own text back to it (request 005). Version 9 also says it of a good
        line that comes within 0.2 s of a bad one (contract section 16): a configure command of ours is then not done."""
        for t in what:
            if any(t == s and now - at <= 10.0 for at, s in self.sent[-80:]):
                if self.pending is not None and self.pending["cmd"] == t:
                    self.pending = None
                    self.on_event(self.state.chip, f"NOT TAKEN by the node (it answered that it does not know it): {t}")
                return
        what = what[0]
        with self.lock:
            self.state.echoes += 1
            n = self.state.echoes
        shown = what if p.plain is not None else "(text withheld)"
        self.on_event(self.state.chip, f"the node got input this program never sent: {shown[:80]!r} "
                                       f"({n} since this program started)")

    def _reply(self, p: protocol.Parsed, now: float):
        """Match a reply to the configure command waiting for one (replies have no id: by text and time)."""
        pend = self.pending
        if pend is None or now - pend["at"] > REPLY_WAIT_S:
            return
        cmd = pend["cmd"]
        hit = (p.kind == "identify" and cmd == "identify") or \
              (p.kind in ("saved", "save_refused") and cmd == "cfg save") or \
              (p.kind == "set_refused" and cmd.startswith("cfg set ")) or \
              (p.kind == "cfg" and p.fields.get("set") and cmd.startswith(f"cfg set {p.fields['key']} "))
        if hit:
            self.pending = None
            self.on_event(self.state.chip, f"reply: {p.text}")

    def _take(self, p: protocol.Parsed, text: str, now: float, wall: float, old: float):
        """Use one line. now, wall: when it arrived. old: its age in seconds if the chip had stored it (0.0: live)."""
        if old:
            with self.lock:
                self.state.history(p, now)
            self.stored = [self.stored[0] + 1, max(self.stored[1], old)]
            if p.kind in ("R", "C"):
                self.on_line(self.state.chip, text, now, wall, old)
            elif p.kind == "stop_logged":
                self.on_event(self.state.chip, f"in its stored lines, {old:.0f} s old: {text[2:]}")
                self._want_stops(now + STOPS_AFTER_S)
            return
        if self.stored[0] and p.kind in ("R", "C", "L"):
            n, age = self.stored
            self.stored = [0, 0.0]
            # Told once for an open. Later a chip can keep a single line back for a moment: counted, not an event (68 of
            # them in an hour on 27 Dec 2026 filled the kept list), unless it is long.
            if not self.first_live:
                self.on_event(self.state.chip, f"{n} stored line(s), up to {age:.1f} s old, came first: kept as history, "
                                               f"not taken as now")
            elif age > LATE_EVENT_S:
                self.on_event(self.state.chip, f"{n} line(s) came late, up to {age:.1f} s: kept as history, not taken as now")
        if p.kind in ("R", "C", "L"):
            self.first_live = True
        if p.plain is not None and self.drive_limit is not None:
            # On a node that may be driven, its own words on arming, stops and the handover go in the record:
            # our `x` can follow its stop so closely that `stop=` only ever shows the `x`.
            if text.startswith("# handover:"):
                with self.lock:
                    self.state.handovers += 1
            if text.startswith(("# drive:", "# handover:", "# stop (watchdog)")):
                self.on_event(self.state.chip, f"node: {text}")
            self._drive_reply(p, text)
        with self.lock:
            restarted, evs = self.state.apply(p, now, wall)
            if p.kind == "id":
                self.parser.iface = self.state.iface
        if p.kind in ("R", "C", "L"):
            self.on_line(self.state.chip, text, now, wall, 0.0)
        if p.kind in ("R", "status"):
            self.on_wheel(self.state.chip, int(p.fields["pos"]), float(p.fields["duty"]), now)
        elif p.kind == "L":
            self.on_wheel(self.state.chip, int(p.fields["p"]), abs(float(p.fields["u"])), now)
        if p.kind == "status":
            self.ask_waits = None
        reading = bool(self.need_reads)
        if p.kind == "id":
            if "id" in self.need_reads and self.state.iface in protocol.STOP_LIST_IFACES:
                self.need_reads |= set(V7_READS)
                self._want_stops(now)
            self.need_reads.discard("id")
        elif p.kind == "cfg" and not p.fields.get("set"):
            self.need_reads.discard(f"cfg get {p.fields['key']}")
        elif p.kind == "stops_end":
            self.stops_want = None if self.state._list_whole else now
        elif p.kind == "stop_logged" or any(e.startswith("stop: ") for e in evs):
            if p.kind == "stop_logged":
                flt = int(p.fields["flt"]) if p.fields["code"] == "6" else 0
                self.node_stopped = fault_text(flt) if flt else f"the node stopped: {p.fields['why']} (code {p.fields['code']})"
            self._want_stops(now + STOPS_AFTER_S)
        if reading and not self.need_reads:
            self.on_settings(self.state.chip)
        # Settings changed on the node's own page are not told to us: read them again after it was used.
        if restarted or any(e == "setup mode off" or e.startswith("stop: settings changed") for e in evs):
            self.need_reads = set(ATTACH_READS)
            self.asked_at = None
        for e in evs:
            self.on_event(self.state.chip, e)
        if p.kind in ("identify", "set_refused", "saved", "save_refused", "cfg"):
            self._reply(p, now)
        if p.kind == "cfg" and not p.fields.get("set") and p.fields["key"] in self.readback:
            del self.readback[p.fields["key"]]
            self.on_event(self.state.chip, f"read back: {p.fields['key']}=\"{p.fields['value']}\"")

    def service(self) -> None:
        """Read what has arrived, apply it, and send what is due. Raises TransportClosed."""
        data = self.t.read()
        now = self.clock()
        if data:
            self.last_data_at = now
        elif now - self.last_data_at >= self.dead_s:
            raise TransportClosed(f"dead link: attached, but nothing from the node for {self.dead_s:g} s")
        elif not self.splitter.synced and now - max(self.opened_at, self.last_data_at) >= SYNC_QUIET_S:
            self.splitter.sync_on_silence()
        if data:
            for text in self.splitter.feed(data):
                p = self.parser.parse(text)
                if p.kind not in NOT_MATCHED and not self.matched:
                    self.matched = self.got_line = True
                    with self.lock:
                        self.state.attach_error, self.state.attach_tries = None, 0
                if p.kind == "other" and (what := not_known(text)):
                    if self.ask_at is not None:
                        self.ask_at, self.ask_waits = now + ASK_REST_S, None     # it is not listening: another line would keep it so
                    self._unasked(what, p, now)
                if p.kind == "boot":
                    self.ages.restarted()
                wall = time.time()
                if p.kind in AGED_KINDS and not (p.fields and "setup" in p.fields):
                    ms = int(p.fields["ms"]) if p.kind in ("R", "C", "L") else None
                    for (q, qtext, qwall), old, at in self.ages.add((p, text, wall), ms, now):
                        self._take(q, qtext, at, qwall, old)
                else:
                    self._take(p, text, now, wall, 0.0)
        for (q, qtext, qwall), old, at in self.ages.tick(now):
            self._take(q, qtext, at, qwall, old)
        if self.pending is not None and now - self.pending["at"] > REPLY_WAIT_S:
            self.on_event(self.state.chip, f"no reply to: {self.pending['cmd']}")
            self.pending = None
        self.drive_step(now)
        # Ask only once the reader is at a line start, or the reply could be thrown away as a partial first line,
        # and only once one whole known line has arrived (Task 7: nothing is sent into the echo window).
        if not self.splitter.synced or not self.matched:
            return
        if self.need_reads and (self.asked_at is None or now - self.asked_at >= READ_RETRY_S):
            self.asked_at = now
            with self.qlock:
                queued = set(self.queue)
                for line in ATTACH_READS + V7_READS:
                    if line in self.need_reads and line not in queued:
                        self.queue.append(line)
        if (self.stops_want is not None and now >= self.stops_want and not self.need_reads and self.drive is None and
                self.state.iface in protocol.STOP_LIST_IFACES and self.state.at_rest(now)):
            self.stops_tries += 1
            self.stops_want = now + READ_RETRY_S if self.stops_tries <= STOPS_TRIES else None
            if self.stops_want is not None:
                with self.qlock:
                    self.queue.append(protocol.STOPS_LINE)
        # One queued line at a time; a configure command waits until the previous one has its reply.
        if self.last_send_at is None or now - self.last_send_at >= SEND_GAP_S:
            with self.qlock:
                cmd = None
                if self.queue and not (self.pending is not None and self.queue[0] not in protocol.READ_LINES):
                    cmd = self.queue.popleft()
            if cmd is not None:
                self.send(cmd)
            else:
                self.ask_step(now)

    def ask_step(self, now: float):
        """The finer recording asks `s`, ten times a second at most, and only when nothing else is to be sent: never while the
        Pi drives this wheel (its count lines come by themselves then) and never before the node's settings have been read."""
        if not self.asked() or self.drive is not None or self.stop_asked is not None or self.need_reads or self.pending is not None:
            self.ask_at = self.ask_waits = None
            return
        if self.ask_at is None:
            self.ask_at = now
        if self.ask_waits is not None and now - self.ask_waits >= ASK_LOST_S:
            self.ask_at, self.ask_waits = now + ASK_REST_S, None
        if now < self.ask_at:
            return
        self.t.write(build_line(protocol.STATUS_LINE, asking=True))
        self.last_send_at = now
        self.ask_waits = now if self.ask_waits is None else self.ask_waits
        self.ask_at = max(self.ask_at + ASK_EVERY_S, now + ASK_EVERY_S / 2)      # on average not more often than ASK_EVERY_S

    # -------------------------------------------------------------- thread
    def start(self, open_first: bool = False):
        """Run the link in its own thread. open_first: open the port in that thread too, so a slow or stuck port
        never holds up the scan (a failed open ends the thread with `open_error` set)."""
        self.thread = threading.Thread(target=self._run, args=(open_first,), name=f"node-{self.state.chip}",
                                       daemon=True)
        self.thread.start()

    def _run(self, open_first: bool = False):
        if open_first:
            try:
                self.open()
            except Exception as e:  # noqa: BLE001
                self.open_error = e
                return
        try:
            while not self._stop.is_set():
                self.service()
            if self.drive is not None or self.stop_asked is not None:
                self.stop_asked = self.stop_asked or "the link is being closed (program stopping, or port gone)"
                self.drive_step(self.clock())
        except TransportClosed as e:
            self.on_event(self.state.chip, f"link lost: {e}")
        except Exception as e:  # keep the program up; the scan will reattach
            self.on_event(self.state.chip, f"link error: {type(e).__name__}: {e}")
        finally:
            d, self.drive = self.drive, None
            if d is not None:
                if d.move is not None:
                    d.move.finish(f"the link to {self.state.position} was lost", self.clock())
                self.on_event(self.state.chip, "brain drive: stop: the link to the node was lost. x COULD NOT BE SENT: "
                                               "the node's own 1 s watchdog stops the wheel")
            try:
                self.close()
            except Exception:
                pass

    def stop(self):
        self._stop.set()
        if self.thread:
            self.thread.join(timeout=2)

    @property
    def alive(self) -> bool:
        return self.thread is not None and self.thread.is_alive()
