"""The fleet: finds nodes by chip id, attaches and drops them as ports come and go, keeps one record per node."""
from __future__ import annotations

import json
import logging
import math
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .deadwheel import Rule, Watch
from .drive import DriveConfig, DriveRefused, START_LIMIT_S, not_quiet
from .moves import Geometry, Limits, Moves
from .node import BRAKE_EVENTS, NodeLink, NodeState
from .protocol import RX_BAD, fault_text, own_stop_words
from .recorder import DEAD_EVENT, RecordError, Recorder
from .transport import SerialTransport, Transport, by_id_path

log = logging.getLogger("hovernode_fleet")

NODE_VID, NODE_PID = 0x303A, 0x1001   # Espressif's own USB serial; the same on every node
ROW_WHEELS = ("LF", "RF", "LR", "RR")   # the order of the four numbers in a row of the finer recording
ROW_OLD_S = 3.0                        # a count older than this (a wheel at rest reports every 2 s) is not put in a row
WATCH_EVERY_S = 0.1                    # the dead-encoder cross-check looks this often
AUTO_TAIL_S = 3.0        # a recording that started by itself goes on this long after enable was last seen on
CLOCK_STEP_S = 2.0                     # the wall clock moved this much against the monotonic one: it was set
RETRY_MAX_S = 30.0                     # a chip that keeps failing to attach is tried at least this often


@dataclass(frozen=True)
class Found:
    chip: str
    make_transport: Callable[[], Transport]
    standin: bool = False
    port: str | None = None          # USB port, as Linux names it ("1-1.2"); None for stand-ins and unknown


def scan_usb() -> list[Found]:
    """Every node on USB, keyed by the port's serial number (the chip id). Never by port name."""
    from serial.tools import list_ports
    out = []
    for p in list_ports.comports():
        if p.vid == NODE_VID and p.pid == NODE_PID and p.serial_number:
            chip = p.serial_number.upper()
            path = by_id_path(p.device)
            port = (p.location or "").split(":")[0] or None     # "1-1.2:1.0" -> "1-1.2" (Linux)
            out.append(Found(chip, (lambda path=path: SerialTransport(path)), port=port))
    return out


def load_standins(path: str | Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def standin_pty_path(cfg: dict, chip: str) -> str:
    return str(Path(cfg.get("pty_dir", "/tmp/hovernode-standins")) / chip.replace(":", "-"))


def scan_standins_pty(cfg: dict) -> list[Found]:
    """Stand-ins served as pseudo-terminals by `python -m hovernode_fleet.standin` (Linux)."""
    out = []
    for s in cfg["standins"]:
        p = standin_pty_path(cfg, s["chip"])
        if Path(p).exists():
            out.append(Found(s["chip"], (lambda p=p: SerialTransport(p)), standin=True))
    return out


class Fleet:
    """read_only: the closed list is the reads only (no identify, no cfg set, no cfg save).
    event_log: a file that gets every event as one JSON line (the page keeps the last 50 per node)."""

    def __init__(self, scanners: list[Callable[[], list[Found]]], clock=time.monotonic, scan_every=1.0,
                 read_only: bool = False, event_log: str | Path | None = None, port_names: dict | None = None,
                 dead_s: float | None = None, drive: DriveConfig | None = None, rule: Rule | None = None,
                 recorder: Recorder | None = None, move_limits: Limits | None = None,
                 geometries: dict[str, Geometry] | None = None, drive_on: bool = True, drive_error: str = ""):
        """drive: what may be driven once drive mode is on. drive_on: whether it is on from the start; the program itself starts
        with it off, and the page's switch turns it on (drive_mode). drive_error: why there is no `drive`, for the page."""
        self.scanners = scanners
        self.clock = clock
        self.scan_every = scan_every
        self.read_only = read_only
        self.event_log = Path(event_log) if event_log else None
        self.port_names = dict(port_names or {})   # USB port -> the wheel it is for, by Scott's layout
        self.dead_s = dead_s                       # None: node.DEAD_S
        self.drive_config = None if read_only else drive  # None: this program can never drive
        self.drive_error = drive_error
        self.drive_on = bool(self.drive_config and drive_on)
        # bounded moves (moves.py): only with good limits and a machine whose geometry is known
        self.all_moves = Moves(self, move_limits, geometries) if self.drive_config and move_limits and geometries else None
        self.sonar = self.guard = None             # the distance sensors and their watch (sonar.py), set by the program
        self.heading = None                        # the phone's heading (heading.py), set by the program: recorded and shown, used by nothing that moves
        self.pilot = None                          # the mode in which a net may steer (pilot.py), set by the program
        self.watch = Watch(rule)                   # the dead-encoder cross-check (deadwheel.py)
        self.rows_hz = 0.0                         # rows a second of the finer recording (recorder.load_rows), set by the program; 0: off
        self.wheel_now: dict[str, tuple] = {}      # chip -> (counts, push %, when), from its newest live line
        self.auto_seen: dict[str, float] = {}      # machine -> when its enable was last seen on (auto_record)
        self.recorder = recorder                   # None: no folder to record into
        if recorder is not None:
            recorder.on_end = self._machine_event
        self.beats: dict[str, float] = {}          # page -> when its browser was last heard from (the dead-man)
        self.retry_at: dict[str, float] = {}       # chip -> when a chip that failed to attach is tried again
        self.last_error: dict[str, str] = {}       # chip -> the last attach error written as an event
        self.nodes: dict[str, NodeState] = {}
        self.links: dict[str, NodeLink] = {}
        self.events: list[tuple[float, str, str]] = []   # (wall time, chip, text); never raw node lines
        self.browsers = 0                                 # browsers connected to the page (set by the page)
        self.mode_lock = threading.Lock()
        self.clock_off: float | None = None               # wall clock minus monotonic clock, to see it being set
        self.lock = threading.Lock()
        self.elock = threading.Lock()
        self._stop = threading.Event()
        self.thread = None

    # ------------------------------------------------------------------ drive mode
    @property
    def drive(self) -> DriveConfig | None:
        """What may be driven now. None: drive mode is off, and no link can build a `v` or an `x`."""
        return self.drive_config if self.drive_on else None

    @property
    def moves(self) -> Moves | None:
        return self.all_moves if self.drive_on else None

    def drive_mode_refusal(self) -> str | None:
        """Why drive mode could not be turned on now; None if it could."""
        if self.drive_config is None:
            return self.drive_error or "this program was started without a drive list"
        now, seen = self.clock(), 0
        for chip, st in sorted(self.nodes.items(), key=lambda kv: kv[1].position or kv[0]):
            link = self.links.get(chip)
            with link.lock if link else threading.Lock():
                why = not_quiet(st, now)
                seen += st.connected
            if why:
                return f"{st.position or st.name or chip}: {why}"
        return None if seen else "no node is attached"

    def drive_mode(self, on: bool, who: str = "the page"):
        """The page's switch. On: only with every attached wheel at rest and the handover switch off. No port is opened or closed
        and nothing is sent. Off: always, at once; it ends a running move or drive with `x`. Raises DriveRefused."""
        on = bool(on)
        with self.mode_lock:
            if on == self.drive_on:
                return
            if on:
                why = self.drive_mode_refusal()
                if why:
                    self._mode_event(f"drive mode NOT turned on ({who} asked): {why}")
                    raise DriveRefused(why)
                if self.all_moves is not None:
                    self.all_moves.fresh()
                self.drive_on = True
                for chip, link in list(self.links.items()):
                    link.set_drive_limit(self.drive_limit(chip))
            else:
                why = f"drive mode was turned off on {who}"
                self.drive_on = False
                if self.pilot is not None:
                    self.pilot.on = False                  # no lock: its own may be held while it waits for that of the moves
                if self.all_moves is not None:
                    self.all_moves.drive_off(why)
                for link in list(self.links.values()):
                    link.set_drive_limit(None, why)
            self._mode_event(f"DRIVE MODE {'ON' if on else 'off'} (switched on {who})")

    def _mode_event(self, text: str):
        for machine in (self.all_moves.geometries if self.all_moves is not None else ["the fleet program"]):
            self.machine_event(machine, text)

    def event(self, chip: str, text: str):
        t = time.time()
        st = self.nodes.get(chip)
        with self.lock:
            if st is not None and text in BRAKE_EVENTS:      # the automatic brake: a list of its own, or it pushes the rest out
                st.brake_events.append((t, text))
                st.brake_changes += 1
            else:
                self.events.append((t, chip, text))
                del self.events[:-200]
                if st is not None:
                    st.events.append((t, text))
        log.info("%s %s", chip, text)
        if self.recorder is not None and st is not None:
            self.recorder.event(st, text, t)
        if self.event_log is not None:
            rec = {"time": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t)) + f".{int(t * 1000) % 1000:03d}",
                   "unix": round(t, 3), "chip": chip,
                   "name": st.name if st else None, "position": st.position if st else None, "text": text}
            try:
                with self.elock, open(self.event_log, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec) + "\n")
            except OSError as e:
                log.warning("event log: %s", e)

    # ------------------------------------------------------------------ the dead-encoder cross-check
    def watch_once(self):
        """One look at every wheel (deadwheel.py). A mark ends any brain drive on that machine through drive_hold():
        each driving link asks it at its next step (within about 50 ms) and sends its own x. A wheel the radio drives
        is sent nothing: a warning is all the fleet can do there."""
        for chip, what, text in self.watch.step(self.clock(), list(self.nodes.values())):
            st = self.nodes[chip]
            if what == "mark":
                self.mark_dead(chip, text)
            else:
                st.dead = None
                self.event(chip, f"{DEAD_EVENT}mark cleared: {text}")

    def mark_dead(self, chip: str, text: str):
        """The red mark "pushed but no counts": no brain drive on that machine until the wheel counts again or Scott clears it."""
        self.nodes[chip].dead = {"at": time.time(), "text": text}
        self.event(chip, DEAD_EVENT + text)

    def machine_hold(self, chip: str, since: float | None = None) -> str | None:
        """Why no wheel of this node's machine may be driven by the brain: a latched fault or a dead-encoder mark on any of them.
        `since` (a running drive's start): also any wheel's own stop after that. From interface 10 on such a stop does not latch and the
        wheel arms again by itself, so flt= alone would let the others drive on, and drive that wheel again (node reply 018)."""
        st = self.nodes.get(chip)
        if st is None or not st.machine:
            return None
        for o in list(self.nodes.values()):
            if o.machine == st.machine and o.flt:          # one wheel with a fault holds all four (node reply 013)
                return f"{st.machine} is held: {o.position or o.name or o.chip} shows {fault_text(o.flt)}"
        for o in list(self.nodes.values()):
            last = o.own_stops[-1] if since is not None and o.machine == st.machine and o.own_stops else None
            if last and last["mono"] >= since:
                return f"{st.machine} was stopped: {o.position or o.name or o.chip} stopped by itself: {own_stop_words(last['code'], last['flt'])}"
        for o in list(self.nodes.values()):
            if o.machine == st.machine and o.dead:
                return f"{st.machine} has a wheel mark ({o.dead['text'].split(':')[0]}: pushed but no counts)"
        return None

    def clear_mark(self, chip: str, which: str):
        """The operator clears a mark on the page: "dead" (the cross-check) or "hang". Sends nothing to the node."""
        st = self.nodes.get(chip)
        if st is None:
            return
        if which == "dead" and st.dead:
            st.dead = None
            self.watch.forget(chip)
            self.event(chip, f"{DEAD_EVENT}mark cleared by the operator on the page")
        elif which == "hang" and st.hang_at:
            st.hang_at, st.hang_text = None, ""
            self.event(chip, "hang mark cleared by the operator on the page")

    # ------------------------------------------------------------------ recording (listens only)
    def _machine_event(self, machine: str, text: str):
        """An event of a machine rather than of one node: in the log and the event file under the machine's name."""
        self.event(machine, text)

    def machine_event(self, machine: str, text: str):
        """The same, and in the machine's running recording too."""
        self.event(machine, text)
        if self.recorder is not None:
            self.recorder.machine_event(machine, text, time.time())

    def has_moves(self, chip: str) -> bool:
        st = self.nodes.get(chip)
        return bool(self.moves and st is not None and st.machine in self.moves.geometries)

    def record_start(self, machine: str) -> str:
        if self.recorder is None:
            raise LookupError("this program was started with no folder for recordings")
        name = self.recorder.start(machine, list(self.nodes.values()))
        self._machine_event(machine, f"recording {name} started")
        return name

    def record_stop(self, machine: str):
        if self.recorder is None:
            raise LookupError("this program was started with no folder for recordings")
        self.recorder.stop(machine)

    def auto_record(self, now: float):
        """Ten times a second: every drive is recorded by itself, whoever drives. It begins when enable goes on at any wheel of a machine
        and ends AUTO_TAIL_S after it was last seen on, so that the wheels' coming to rest is in it. A lost radio is enable off: the node goes on
        saying the last it heard (a transmitter switched off with its switches on, 29 Dec 2026). One file for one enable-on: a file that
        reached its limits, or could not be started, is not followed by another before enable was off."""
        if self.recorder is None:
            return
        on = {st.machine for st in list(self.nodes.values()) if st.machine and st.connected and st.en and st.mode == "ibus" and st.rx not in RX_BAD}
        for machine in on:
            if machine not in self.auto_seen:
                try:
                    name = self.recorder.start(machine, list(self.nodes.values()), auto=True)
                    self.machine_event(machine, f"recording {name} started by itself: enable is on")
                except RecordError as e:
                    self.machine_event(machine, f"THIS DRIVE IS NOT RECORDED by itself: {e}")
            self.auto_seen[machine] = now
        for machine, seen in list(self.auto_seen.items()):
            if machine not in on and now - seen > AUTO_TAIL_S:
                del self.auto_seen[machine]
                if self.recorder.view(machine, auto=True):
                    lost = any(st.machine == machine and st.rx in RX_BAD for st in list(self.nodes.values()))
                    self.recorder.stop(machine, "the radio went off" if lost else "enable went off", auto=True)

    def _line(self, chip: str, text: str, now: float, wall: float, old: float):
        """The count lines, 50 a second for each wheel that turns, are kept only while a move of the Pi runs: from them its stop is
        measured (bench/braking.py). In a drive by radio the status lines are kept, twice a second."""
        if text.startswith("L ") and (self.all_moves is None or self.nodes[chip].machine not in self.all_moves.running):
            return
        if self.recorder is not None:
            self.recorder.line(self.nodes[chip], text, now, wall, old)

    # ------------------------------------------------------------------ the finer recording (Task 18)
    def _rows_wanted(self, machine: str | None) -> bool:
        return self.rows_hz > 0 and self.recorder is not None and bool(machine) and self.recorder.wanted(machine)

    def _wheel(self, chip: str, pos: int, push: float, now: float):
        self.wheel_now[chip] = (pos, push, now)

    def row_once(self, now: float, wall: float):
        """One row for each machine that is being recorded: what is known of its wheels, the sticks and the distances at this moment."""
        for machine in {st.machine for st in list(self.nodes.values()) if st.machine}:
            if not self._rows_wanted(machine):
                continue
            sts = {st.position: st for st in list(self.nodes.values()) if st.machine == machine and st.connected}
            got = [self.wheel_now.get(sts[p].chip) if p in sts else None for p in ROW_WHEELS]
            got = [g if g is not None and now - g[2] <= ROW_OLD_S else None for g in got]
            heard = max((st for st in sts.values() if st.c_fresh(now) and st.ch), key=lambda st: st.c_at, default=None)
            v = self.sonar.view(now)["mm"] if self.sonar is not None and not self.sonar.standin else None     # made-up distances are not data
            mv = self.all_moves.running.get(machine) if self.all_moves is not None else None
            how = [self.guard.near_mm, self.guard.who, mv.cap if mv is not None and mv.cap < math.inf else None] if self.guard is not None else None
            d = {"p": [g and g[0] for g in got], "a": [g and round((now - g[2]) * 1000) for g in got],
                 "u": [g and g[1] for g in got], "c": heard and heard.ch[:10], "s": v,
                 "sn": self.sonar.count if v is not None else None, "h": how}
            if self.pilot is not None and self.pilot.machine == machine:
                d |= self.pilot.row(d, now)
            self.recorder.row(machine, d, now, wall)

    def _rows(self):
        due = time.monotonic()
        while not self._stop.wait(max(0.0, due - time.monotonic())):
            due = max(due + 1 / self.rows_hz, time.monotonic())
            try:
                self.row_once(self.clock(), time.time())
            except Exception:  # noqa: BLE001  (a recording must never take anything else down)
                log.exception("a row of the recording failed this once")

    def _settings(self, chip: str):
        if self.recorder is not None:
            self.recorder.node(self.nodes[chip])

    # ------------------------------------------------------------------ what the page may ask of a node
    def _link(self, chip: str) -> NodeLink:
        link = self.links.get(chip)
        if link is None or not link.alive:
            raise LookupError("not attached")
        if self.read_only:
            raise PermissionError("the program was started with --read-only")
        return link

    def identify(self, chip: str):
        self._link(chip).identify()

    def set_text(self, chip: str, key: str, text: str):
        self._link(chip).set_text(key, text)

    def set_mode(self, chip: str, mode: str):
        self._link(chip).set_mode(mode)

    def save(self, chip: str):
        self._link(chip).save()

    # ------------------------------------------------------------------ brain drive (only in drive mode)
    def drive_limit(self, chip: str, kind: str = "") -> float | None:
        return self.drive.limit_for(chip, kind) if self.drive else None

    def drive_start(self, chip: str, target: float, owner: str):
        """target: turns/s in the machine's sign; owner: the page. Raises DriveRefused, LookupError, PermissionError."""
        if self.drive_limit(chip) is None:
            raise PermissionError("this chip may not be driven (drive mode is off, or not in config/drive.json)")
        if self.has_moves(chip):
            raise DriveRefused("this wheel is part of a machine that has moves: no wheel of it is driven alone")
        self._link(chip).drive_start(target, owner)

    def drive_stop(self, chip: str, why: str):
        if self.drive_limit(chip) is None:
            raise PermissionError("this chip may not be driven (drive mode is off, or not in config/drive.json)")
        self._link(chip).drive_stop(why)

    def page_beat(self, page: str):
        self.beats[page] = self.clock()

    def page_gone(self, page: str):
        """The page's browser went away: any drive it started ends at its link's next step."""
        self.beats.pop(page, None)

    def drive_view(self, chip: str, now: float) -> dict | None:
        """What the page shows of the brain drive; None for a chip that may not be driven. Under the link's lock."""
        limit = self.drive_limit(chip)
        if limit is None:
            return None
        link = self.links.get(chip)
        d = link.drive if link else None
        return {"limit": limit, "seconds": self.drive.seconds,
                "left": max(0.0, self.drive.seconds - (now - d.started)) if d else None,
                "target": d.target if d else None, "owner": d.owner if d else None,
                "blocked": link.drive_blocked(now) if link else "the node is not attached"}

    def scan_once(self):
        """One pass: find every node, attach the new ones, drop the gone ones. An error on one chip's port never
        stops the others: each open runs in that chip's own thread, and each chip's handling is fenced."""
        found = {}
        for sc in self.scanners:
            try:
                for f in sc():
                    found.setdefault(f.chip, f)
            except Exception as e:  # a scanner failing must not take the others down
                log.warning("scan failed: %s", e)
        now = self.clock()
        for chip, link in list(self.links.items()):
            if not link.alive:
                del self.links[chip]
                try:
                    self._ended(chip, link, now)
                except Exception as e:  # noqa: BLE001
                    log.warning("%s: %s", chip, e)
        for chip, f in found.items():
            if chip in self.links or now < self.retry_at.get(chip, 0.0):
                continue
            try:
                self._attach(chip, f)
            except Exception as e:  # noqa: BLE001  (making the transport failed, or anything else)
                self._failed(chip, f"could not attach: {type(e).__name__}: {e}", now)
        # a node whose port has gone is kept on the page as disconnected; its link has already closed
        for chip, link in list(self.links.items()):
            if chip not in found:
                link.stop()
                del self.links[chip]
        for chip in list(self.retry_at):
            if chip not in found:                      # gone from USB: nothing to retry, nothing to explain
                self.retry_at.pop(chip, None)
                self.last_error.pop(chip, None)
                st = self.nodes.get(chip)
                if st is not None:
                    with self.lock:
                        st.attach_error, st.attach_tries = None, 0

    def _attach(self, chip: str, f: Found):
        with self.lock:
            st = self.nodes.get(chip)
            if st is None:
                st = self.nodes[chip] = NodeState(chip=chip, standin=f.standin)
            st.port = f.port
        kw = {} if self.dead_s is None else {"dead_s": self.dead_s}
        link = NodeLink(f.make_transport(), st, clock=self.clock, on_event=self.event,
                        configure=not self.read_only, drive_limit=self.drive_limit(chip), beats=self.beats,
                        drive_seconds=self.drive_config.seconds if self.drive_config else START_LIMIT_S,
                        drive_hold=lambda since=None: self.machine_hold(chip, since), on_line=self._line, on_settings=self._settings,
                        asked=lambda: self._rows_wanted(st.machine), on_wheel=self._wheel, **kw)
        self.links[chip] = link
        link.set_drive_limit(self.drive_limit(chip))      # again: drive mode may have been switched since the lines above
        link.start(open_first=True)

    def _ended(self, chip: str, link: NodeLink, now: float):
        """A link's thread has ended: a failed open, no whole line from the node, or a link that worked and was
        lost (that one is tried again at once)."""
        if link.open_error is not None:
            e = link.open_error
            why = f"could not open: {e.strerror if isinstance(e, OSError) and e.strerror else e}"
            if isinstance(e, PermissionError):
                why += " (the port is new: Linux may not have set its group yet)"
            self._failed(chip, why, now)
        elif not link.got_line:
            self._failed(chip, "opened, but no whole line came from the node", now)
        else:
            self.retry_at.pop(chip, None)
            self.last_error.pop(chip, None)

    def _failed(self, chip: str, why: str, now: float):
        st = self.nodes.get(chip)
        tries = 1
        if st is not None:
            with self.lock:
                st.attach_tries += 1
                st.attach_error = why
                st.attach_error_at = time.time()
                tries = st.attach_tries
        self.retry_at[chip] = now + min(RETRY_MAX_S, 2.0 ** (tries - 1))
        # one event per new reason, and a reminder on try 10 and every 50th: never one a second
        if self.last_error.get(chip) != why or tries in (10,) or tries % 50 == 0:
            self.last_error[chip] = why
            self.event(chip, f"not attached: {why}; will try again (try {tries})")

    def start(self):
        self.thread = threading.Thread(target=self._run, name="fleet-scan", daemon=True)
        self.thread.start()
        self.watcher = threading.Thread(target=self._watch, name="fleet-watch", daemon=True)
        self.watcher.start()
        if self.rows_hz > 0 and self.recorder is not None:
            threading.Thread(target=self._rows, name="fleet-rows", daemon=True).start()

    def clock_once(self):
        """The Pi has no clock of its own: it starts with the time of its last shut-down and is set over the network later. An event
        says so, or the times of a power-up could not be trusted (28 Dec 2026: 16:48 for 07:48)."""
        off = time.time() - time.monotonic()
        if self.clock_off is not None and abs(off - self.clock_off) > CLOCK_STEP_S:
            self.event("the Pi", f"its clock was set {off - self.clock_off:+.0f} s: every earlier time since its start is off by that")
        self.clock_off = off

    def _watch(self):
        while not self._stop.wait(WATCH_EVERY_S):
            self.clock_once()
            try:
                self.auto_record(self.clock())
            except Exception:  # noqa: BLE001  (a recording must never be the reason that a wheel is not watched)
                log.exception("the recording by itself failed this once")
            try:
                self.watch_once()
            except Exception:  # noqa: BLE001  (a warning must not die of one odd reading)
                log.exception("the wheel cross-check failed this once")
            try:
                if self.guard is not None:             # with no new line too: sensors that fall silent
                    self.guard.look(self.clock())
            except Exception:  # noqa: BLE001
                log.exception("looking at the distance sensors failed this once")
            try:
                if self.all_moves is not None:         # in drive mode or not: a move ended by the switch is written down too
                    self.all_moves.step(self.clock())
            except Exception:  # noqa: BLE001  (the links stop a move by themselves; this only writes it down)
                log.exception("looking after the move failed this once")
            try:
                if self.pilot is not None:
                    self.pilot.step(self.clock())
            except Exception:  # noqa: BLE001  (a running stretch is ended by the links; this only begins one)
                log.exception("the mode in which a net may steer failed this once")

    def _run(self):
        while not self._stop.is_set():
            self.scan_once()
            self._stop.wait(self.scan_every)

    def stop(self):
        for machine in [] if self.all_moves is None else {*self.all_moves.running, *self.all_moves.routes}:
            self.all_moves.stop("the fleet program, which is stopping", machine)      # all wheels at once, not link by link
        self._stop.set()
        if self.thread:
            self.thread.join(timeout=3)
        for link in list(self.links.values()):
            link.stop()
        if self.recorder is not None:
            self.recorder.close()

    def port_facts(self, st: NodeState) -> dict:
        """The node's port in Scott's terms, and whether it sits in another wheel's port (a mark only: the page
        still places a node by its own saved position)."""
        name = self.port_names.get(st.port) if st.port else None
        return {"port": st.port, "port_name": name,
                "port_mismatch": bool(name and st.position and name != st.position)}

    def snapshot(self) -> list[dict]:
        """A copy of every node's state, for the page. Taken under each link's lock."""
        now = self.clock()
        out = []
        for chip in sorted(self.nodes):
            st = self.nodes[chip]
            link = self.links.get(chip)
            lock = link.lock if link else threading.Lock()
            with lock:
                d = dict(st.__dict__)
                d["by_kind"] = dict(st.by_kind)
                d["recent"] = list(st.recent)
                with self.lock:               # events are appended under the fleet's lock
                    d["events"] = list(st.events)
                    d["brake_events"] = list(st.brake_events)
                d["own_stops"] = [dict(e) for e in st.own_stops]
                d["cfg"] = dict(st.cfg)
                d["ch"] = list(st.ch) if st.ch else None
                d["stop_list"] = list(st.stop_list) if st.stop_list is not None else None
                d["c_fresh"] = st.c_fresh(now)
                d["iface_ok"] = st.iface_ok
                d["commander"] = st.commander()
                d["speed"] = st.speed(now)
                d["age"] = st.age(now)
                d["stale"] = st.stale(now) or not st.connected
                d["restarted_recently"] = st.restarted_recently(now)
                d.update(self.port_facts(st))
                d["drive"] = self.drive_view(chip, now)
            out.append(d)
        return out
