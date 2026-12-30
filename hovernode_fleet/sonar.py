"""The six distance sensors (Task 17): the board's lines read into six readings, a stand-in board, and the watch that asks for the
obstacle stop (moves.Moves.obstacle_stop).

The board (sensors/sonar6/sonar6.ino) sends one line a cycle, about 9 a second:
    S,<count>,<front left>,<front centre>,<front right>,<rear left>,<rear centre>,<rear right>[,later values]*<check>
Millimetres; 0: the sensor heard nothing; -1: the sensor does not answer. It is no node: nothing here speaks the node's protocol, and
nothing is ever sent to the board.

THE STOP RULE IS OFF unless config/sonar.json says "stop_rule_on": true: the readings are shown and end nothing. With stand-in values and
real wheels it cannot be turned on at all (__main__.py).

TOO CLOSE LOOKS LIKE NOTHING (measured 29 Dec 2026, Task 18): a book moved up to the sensor was read rightly down to about 2 cm and then as
"nothing there", the same as an open room. So a sensor that saw something near and then nothing is taken as "too close", an obstacle,
until it sees something further off again, or the robot has driven 20 cm the other way.

WHICH READING COUNTS (chat, 29 and 30 Dec 2026): the nearest distance that shows at least twice in the last five lines. Where two things stand
in view a sensor jumps between them, and the nearer one may show in only one line of five. For a straight asked at more than 0.3 turns/s it
must show four times in the last six: a noisy sensor's strays, never under 36 cm, would else end it at 40 cm for nothing. "No answer" and
"too close" count at once at any speed.

A PLACE WITH NO SENSOR is left out of the list `fitted` in config/sonar.json: its "no answer" is no obstacle, and a side with no sensor at
all is not guarded, which the page says.
"""
from __future__ import annotations

import json
import logging
import math
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from .moves import SIDES, obstacle_words

log = logging.getLogger("hovernode_fleet")

NAMES = ("front left", "front centre", "front right", "rear left", "rear centre", "rear right")
OF_SIDE = {"front": (0, 1, 2), "rear": (3, 4, 5)}
NOTHING, SILENT = 0, -1
MOST_MM = 5000            # a larger number is not one of this board's
STALE_S = 0.5             # no line for this long (about five cycles): the readings are no longer true
NEAR_MM = 150             # something nearer than this that then shows as nothing has come too close to be seen
NEAR_TWICE = 2            # ... if it was near in this many readings one after another: a single odd one is not a thing
AWAY_TIMES, AWAY_MM = 3, 100    # gone again: this many readings one after another that are further off and agree to this much
TOO_CLOSE_MM = 20         # what a sensor that is too close to something counts as
SAME_MM = 100             # which reading counts: readings within this much of each other are one thing, and it must be seen ...
SLOW, FAST = (2, 5), (4, 6)      # ... this many times in this many lines: for a straight asked at up to SLOW_SPEED turns/s, and above that
SLOW_SPEED = 0.3
LET_GO_M = 0.20           # driven this far the other way, by the wheels' counts, a thing that was too close is behind us
JUMP_M = 0.10             # counts that move more than this between two looks were not driven (a node started again)
CLEAR_MM = 50             # an obstacle is gone when it is this much further away than what it was stopped for
WHO = "the distance sensors"
STANDIN = "stand-in"
PORTS = ("/dev/serial0", "/dev/ttyS0", "/dev/ttyAMA0")      # the Pi's own serial pins. Never a USB port: those are the wheels' nodes
RETRY_S = 5.0


class SonarConfigError(ValueError):
    pass


@dataclass(frozen=True)
class Config:
    source: str | None = None                 # STANDIN, one of PORTS, or None: no panel
    stop_mm: tuple = ()                       # ((speed in turns/s, mm), ...) by rising speed: what was decided
    on: bool = False                          # whether it is used
    fitted: tuple = tuple(range(6))           # the places that have a sensor, as numbers into NAMES


def load_config(path: str | Path) -> Config:
    """Raises SonarConfigError on anything that is not exactly right: then there are no sensors at all."""
    try:
        d = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise SonarConfigError(f"{path}: {e}") from e
    if not isinstance(d, dict) or {k for k in d if not k.startswith("_")} != {"source", "fitted", "stop_mm", "stop_rule_on"}:
        raise SonarConfigError(f"{path}: it must have source, fitted, stop_mm and stop_rule_on, and nothing else")
    src, rule, on, fitted = d["source"], d["stop_mm"], d["stop_rule_on"], d["fitted"]
    if not isinstance(fitted, list) or not fitted or not all(f in NAMES for f in fitted) or len(set(fitted)) != len(fitted):
        raise SonarConfigError(f"{path}: fitted must be a list of the places that have a sensor, of: {', '.join(NAMES)}")
    fitted = tuple(sorted(NAMES.index(f) for f in fitted))
    if not isinstance(on, bool) or on and rule is None:
        raise SonarConfigError(f"{path}: stop_rule_on must be true or false, and true only with distances in stop_mm")
    if src is not None and src != STANDIN and src not in PORTS:
        raise SonarConfigError(f"{path}: source must be null, \"{STANDIN}\" or one of {', '.join(PORTS)}")
    if rule is None:
        return Config(src, fitted=fitted)
    try:
        rows = tuple(sorted((float(v), float(mm)) for v, mm in rule.items()))
        good = bool(rows) and all(0 < v <= 1 and 50 <= mm <= 2000 for v, mm in rows) and all(a[1] <= b[1] for a, b in zip(rows, rows[1:]))
    except (AttributeError, TypeError, ValueError):
        good = False
    if not good:
        raise SonarConfigError(f"{path}: stop_mm must be null, or distances of 50 to 2000 mm by speed in turns/s, not shorter for a higher speed")
    return Config(src, rows, on, fitted)


def checksum(text: str) -> str:
    x = 0
    for c in text.encode("ascii", "replace"):
        x ^= c
    return f"{x:02X}"


def make_line(count: int, mm) -> str:
    body = f"S,{count}," + ",".join(str(int(v)) for v in mm)
    return f"{body}*{checksum(body)}"


def parse_line(text: str) -> tuple[int, tuple] | None:
    """(count, six distances) or None for anything that is not a whole, true line of the board."""
    body, star, check = text.strip().rpartition("*")
    if not star or not body.startswith("S,") or checksum(body) != check:
        return None
    try:
        v = [int(x) for x in body[2:].split(",")[:7]]
    except ValueError:
        return None
    if len(v) != 7 or v[0] < 0 or not all(SILENT <= x <= MOST_MM for x in v[1:]):
        return None
    return v[0], tuple(v[1:])


def place_words(i: int, v: dict) -> str:
    """What the page and chat say of one place."""
    return "not fitted" if i not in v["fitted"] else "-" if v["mm"] is None else "too close" if v["close"][i] and v["mm"][i] == NOTHING else mm_words(v["mm"][i])


def mm_words(v: int | None) -> str:
    return "-" if v is None else "no answer" if v == SILENT else "nothing" if v == NOTHING else f"{v / 10:.0f} cm"


class Sonar:
    """The newest reading of each sensor. Fed with whole lines from one thread; read from any."""

    def __init__(self, standin: bool = False, clock=time.monotonic, fitted: tuple = tuple(range(6))):
        self.standin, self.clock, self.fitted = standin, clock, fitted
        self.mm: tuple | None = None
        self.at: float | None = None
        self.count: int | None = None
        self.lines = self.bad = self.missed = self.starts = 0
        self.last = [[] for _ in NAMES]       # the last distances of each sensor, "nothing" left out
        self.lately = [[] for _ in NAMES]     # each sensor's last readings, as many as FAST looks at
        self.close = [False] * len(NAMES)     # too close to something to see it
        self.error = ""                       # why the port is not being read
        self.on_reading = lambda now: None    # the guard

    def line(self, text: str, now: float | None = None):
        now = self.clock() if now is None else now
        if not text or text.startswith("#"):
            return
        got = parse_line(text)
        if got is None:
            self.bad += 1
            return
        n, mm = got
        if self.count is not None and n <= self.count:
            self.starts += 1                  # the board started again
        elif self.count is not None:
            self.missed += n - self.count - 1
        if not self.fresh(now):
            self.lately = [[] for _ in NAMES]     # what was seen before a gap says nothing about now
        self.count, self.mm, self.at, self.lines = n, mm, now, self.lines + 1
        for i, v in enumerate(mm):
            self.lately[i] = [*self.lately[i], v][-FAST[1]:]
            self._closeness(i, v)
        self.on_reading(now)

    def _closeness(self, i: int, v: int):
        last = self.last[i]
        if v > 0:
            self.last[i] = last = [*last, v][-AWAY_TIMES:]
            if self.close[i] and len(last) == AWAY_TIMES and min(last) >= NEAR_MM and max(last) - min(last) <= AWAY_MM:
                self.close[i] = False
        elif v == NOTHING:
            if len(last) >= NEAR_TWICE and max(last[-NEAR_TWICE:]) < NEAR_MM:
                self.close[i] = True
            if self.close[i]:
                self.last[i] = []             # stray echoes with nothing between them do not add up to "gone"

    def let_go(self, i: int):
        self.close[i], self.last[i], self.lately[i] = False, [], []

    def counts(self, i: int, seen_enough: tuple = SLOW) -> int | None:
        """The distance of this sensor that counts, or None: nothing there."""
        if self.close[i]:
            return self.mm[i] if 0 < self.mm[i] < NEAR_MM else TOO_CLOSE_MM
        times, lines = seen_enough
        seen = sorted(v for v in self.lately[i][-lines:] if v > 0)
        return next((a for a, b in zip(seen, seen[times - 1:]) if b - a <= SAME_MM), None)

    def fresh(self, now: float) -> bool:
        return self.at is not None and now - self.at <= STALE_S

    def nearest(self, side: str, now: float, seen_enough: tuple = SLOW) -> tuple[bool, int | None]:
        """(whether that side can be trusted, the nearest thing it sees in mm or None). A sensor that does not answer is not
        a clear way: then, and with no new line, the side is not trusted. A place with no sensor is not asked."""
        if not self.fresh(now):
            return False, None
        here = self.guarded(side)
        return SILENT not in (self.mm[i] for i in here), min((v for i in here if (v := self.counts(i, seen_enough)) is not None), default=None)

    def guarded(self, side: str) -> tuple:
        """The sensors this side has; none: nothing watches it."""
        return tuple(i for i in OF_SIDE[side] if i in self.fitted)

    def view(self, now: float) -> dict:
        return {"mm": self.mm if self.fresh(now) else None, "close": list(self.close), "fitted": list(self.fitted), "standin": self.standin, "age": None if self.at is None else now - self.at,
                "lines": self.lines, "bad": self.bad, "missed": self.missed, "starts": self.starts, "error": self.error}


class Guard:
    """Turns readings into the obstacle stop: a straight move is ended when the side it goes to sees something nearer than the distance for
    its speed, or cannot be trusted. Looked at with every line and ten times a second. With no distances set it does nothing."""

    def __init__(self, sonar: Sonar, moves, machine: str, stop_mm: tuple, decided: tuple = ()):
        self.sonar, self.moves, self.machine, self.stop_mm, self.decided = sonar, moves, machine, stop_mm, decided
        self.way: dict[str, tuple] = {}                # chip -> its last travel in m, + forward
        self.went = {side: 0.0 for side in SIDES}      # how far the machine has gone the other way since that side was too close
        self.held: dict[str, float | None] = {}        # side -> the distance it must be further than, to be clear again
        self.lock = threading.Lock()
        if stop_mm:
            sonar.on_reading = self.look

    def distance(self, speed: float) -> float:
        """For the next speed in the list at or above this one; above the last one it grows with the speed."""
        for v, mm in self.stop_mm:
            if speed <= v + 1e-9:
                return mm
        v, mm = self.stop_mm[-1]
        return mm * speed / v

    def _let_go(self):
        """A thing that came too close to be seen is let go once the robot has driven LET_GO_M away from it. Whoever drives."""
        fleet, geo = self.moves.fleet, self.moves.geometries[self.machine]
        steps = []
        for st in [st for st in list(fleet.nodes.values()) if st.machine == self.machine and st.position]:
            got, f = fleet.wheel_now.get(st.chip), st.machine_factor()
            if got is None or not f or not st.cpr:
                return
            at = got[0] * f / st.cpr * geo.circumference_m
            step, self.way[st.chip] = at - self.way.get(st.chip, at), at
            steps.append(step if abs(step) < JUMP_M else 0.0)
        moved = sum(steps) / len(steps) if steps else 0.0
        for side, sign in SIDES.items():
            close = [i for i in self.sonar.guarded(side) if self.sonar.close[i]]
            self.went[side] = max(0.0, self.went[side] - moved * sign) if close else 0.0
            if close and self.went[side] >= LET_GO_M:
                for i in close:
                    self.sonar.let_go(i)

    def look(self, now: float):
        if self.moves is not None:
            with self.lock:
                self._let_go()
        if not self.stop_mm or self.moves is None or not self.moves.fleet.drive_on:
            return
        with self.lock:
            mv = self.moves.running.get(self.machine)
            for side, sign in SIDES.items():
                if not self.sonar.guarded(side):
                    continue
                toward = mv is not None and mv.why is None and mv.kind == "straight" and mv.amount * sign > 0
                sure, mm = self.sonar.nearest(side, now, FAST if toward and mv.speed > SLOW_SPEED + 1e-9 else SLOW)
                limit = self.distance(mv.speed) if toward else self.stop_mm[0][1]
                near = mm is not None and mm < limit
                if near or not sure:                  # a neighbour's distance is not the cause when a sensor is silent
                    self.held[side] = max(limit, self.held.get(side) or 0)
                    (self.moves.obstacle_stop if toward else self.moves.obstacle_report)(side, mm if near else None, WHO, self.machine)
                elif side in self.held and (mm is None or mm >= self.held[side] + CLEAR_MM):
                    del self.held[side]
                    self.moves.obstacle_clear(side, "nothing near" if mm is None else f"{mm:.0f} mm now", self.machine)


# ----------------------------------------------------------------------------------------------- where the lines come from
class StandInBoard:
    """What the board would send: walls that can be moved (tests, the demo page), breathing a little so that a page is seen to live."""

    CYCLE_S = 0.105

    def __init__(self):
        self.mm = [1840, 2210, 1630, 940, 0, 1180]
        self.count, self.next, self.dead = 0, 0.0, False

    def poll(self, now: float) -> list[str]:
        if self.dead or now < self.next:
            return []
        self.next = now + self.CYCLE_S
        wave = [v if v <= 0 else max(1, round(v + 12 * math.sin(now * 0.7 + i))) for i, v in enumerate(self.mm)]
        self.count += 1
        return [make_line(self.count - 1, wave)]


class Reader:
    """The thread that feeds a Sonar, from the Pi's serial pins or from the stand-in. A port that fails is tried again; it only reads."""

    def __init__(self, sonar: Sonar, source: str, board: StandInBoard | None = None):
        self.sonar, self.source, self.board = sonar, source, board or StandInBoard()
        self._stop = threading.Event()
        self.thread = threading.Thread(target=self._run, name="sonar", daemon=True)

    def start(self):
        self.thread.start()

    def stop(self):
        self._stop.set()
        self.thread.join(timeout=2)

    def _run(self):
        while not self._stop.is_set():
            try:
                self._standin() if self.source == STANDIN else self._serial()
            except Exception as e:  # noqa: BLE001  (a sensor must never take the program down)
                if str(e) != self.sonar.error:
                    log.warning("distance sensors: %s", e)
                self.sonar.error = f"{e}"
                self._stop.wait(RETRY_S)

    def _standin(self):
        while not self._stop.wait(0.02):
            for text in self.board.poll(time.monotonic()):
                self.sonar.line(text)

    def _serial(self):
        import serial
        with serial.Serial(self.source, 115200, timeout=0.2) as s:
            self.sonar.error, buf = "", b""
            while not self._stop.is_set():
                buf += s.read(s.in_waiting or 1)
                *whole, buf = buf.split(b"\n")
                for raw in whole:
                    self.sonar.line(raw.decode("ascii", "replace").strip())
                buf = buf[-200:]                  # no line is that long: noise


def rule_words(stop_mm: tuple, decided: tuple = (), fitted: tuple = tuple(range(6))) -> str:
    """stop_mm: the rule in use, empty when it is off. decided: what the settings hold for the day it is turned on."""
    def at(rule):
        return ", ".join(f"{mm / 10:.0f} cm up to {v:g} turns/s" for v, mm in rule)
    way = {"front": "forwards", "rear": "backwards"}
    bare = "".join(f" No sensor at the {side}: straight moves {way[side]} are NOT guarded." for side, ix in OF_SIDE.items() if not set(ix) & set(fitted))
    if not stop_mm:
        return "The stop rule is OFF: nothing ends a move on these readings." + bare + (f" Decided for later: straight moves end at {at(decided)}; turns will NOT be watched." if decided else "")
    return f"The stop rule is ON: a straight move is ended at {at(stop_mm)}. Turns are NOT watched: the robot can swing into something.{bare}"


def last_words(o: dict | None) -> str:
    """What the obstacle stop last did."""
    if o is None:
        return "The obstacle stop has not ended a move since the program started."
    t = time.strftime("%H:%M:%S", time.localtime(o["wall"]))
    ran = f", the robot went {o['ran_mm']:.0f} mm on after it" if o.get("ran_mm") is not None else ""
    return f"Last obstacle stop {t}: {obstacle_words(o['side'], o)}. It ended {o['ended']}{ran}."
