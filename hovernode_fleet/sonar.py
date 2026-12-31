"""The six distance sensors (Task 17): the board's lines read into six readings, a stand-in board, and the watch that asks for the
obstacle stop (moves.Moves.obstacle_stop).

The board (sensors/sonar6/sonar6.ino) sends one line a cycle, about 9 a second:
    S,<count>,<front left>,<front centre>,<front right>,<rear left>,<rear centre>,<rear right>[,later values]*<check>
Millimetres; 0: the sensor heard nothing; -1: the sensor does not answer. It is no node: nothing here speaks the node's protocol, and
nothing is ever sent to the board.

THE STOP RULE IS OFF unless config/sonar.json says "stop_rule_on": true: the readings are shown and end nothing. With stand-in values and
real wheels it cannot be turned on at all (__main__.py). How close, the slowing down and the way that stays closed: see Guard and moves.py.

TOO CLOSE LOOKS LIKE NOTHING (measured 29 Dec 2026, Task 18): a book moved up to the sensor was read rightly down to about 2 cm and then as
"nothing there", the same as an open room. So a sensor that saw something near and then nothing is taken as "too close", an obstacle,
until it sees something further off again, or the robot has driven 20 cm the other way.

WHICH READING COUNTS (chat, 29 and 30 Dec 2026): the nearest distance that shows at least twice in the last five lines. Where two things stand
in view a sensor jumps between them, and the nearer one may show in only one line of five. For a straight asked at more than 0.3 turns/s it
must show four times in the last six: a noisy sensor's strays, never under 36 cm, would else end it at 40 cm for nothing. "No answer" and
"too close" count at once at any speed.

THE COUNT GOES BY THE SPEED OF NOW (Task 20): a straight asked at 0.5 that has been slowed to 0.3 or less counts as a slow one.

A PLACE WITH NO SENSOR is left out of `sensors` in config/sonar.json: its "no answer" is no obstacle, and a side with no sensor at
all is not guarded, which the page says. A place with "guards": false is shown and recorded, and changes no move: for a sensor that is
wired but not on its mount yet (Task 20, Addition 2). A place with "wire" is read from another place's wire on the board: since 30 Dec 2026
the board's rear left wire is dead and stays so, and the sensor on the rear centre wire sits at the left rear corner. Everything here goes by
the place; only Sonar.line knows the wires.
"""
from __future__ import annotations

import json
import logging
import math
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from .moves import FORWARD, SIDES, WAY, obstacle_words
from .protocol import RX_BAD

log = logging.getLogger("hovernode_fleet")

NAMES = ("front left", "front centre", "front right", "rear left", "rear centre", "rear right")
OF_SIDE = {"front": (0, 1, 2), "rear": (3, 4, 5)}
MIDDLE = {"front": "in front of", "rear": "behind"}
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
# Stopping (measured 29 and 30 Dec 2026, Tasks 17 and 19). The delay at worst, from something being there to the last wheel having its stop: 0.47 s when
# two lines must show it, two lines more when four must. Then it runs on: (going m/s, mm), the most seen in any run.
DELAY_S = {SLOW: 0.47, FAST: 0.68}
RUN_ON = ((0.11, 14), (0.15, 28), (0.22, 52))
CREEP = 0.2               # turns/s: it is never slowed below this; where that is still too fast it stops
FOLLOW_S = 0.9            # it starts to slow down this much earlier than it must: readings and wheels lag, and it should reach the end at CREEP
START_MM, CLOSEST_MM, MOST_NEAR_MM = 300, 50, 400      # "how close": at every start; the least, more by what stands out beyond the sensors; the most
UNKNOWN_MM = 200          # the least while nobody has measured what stands out: the robot has stood this near a box (Task 19)
BY_PAGE, BY_DIAL = "on the page", "by the dial"
DIAL_MOVED_US, DIAL_STEP_US, DIAL_SAME_US, DIAL_GAP_S = 40, 10, 100, 3.0      # it rests within 1 us
SAID_AFTER_S = 1.0        # a new setting goes into the record when it has stood for this long
LET_GO_M = 0.20           # driven this far the other way, by the wheels' counts, a thing that was too close is let go, and a closed way opens
STEP_M = 0.01             # the way is added up in steps of this much
JUMP_M = 0.10             # counts that move more than this between two looks were not driven (a node started again)
CLEAR_MM = 50             # an obstacle is gone when it is this much further away than what it was reported for
WHO = "the distance sensors"
STANDIN = "stand-in"
PORTS = ("/dev/serial0", "/dev/ttyS0", "/dev/ttyAMA0")      # the Pi's own serial pins. Never a USB port: those are the wheels' nodes
RETRY_S = 5.0


class SonarConfigError(ValueError):
    pass


@dataclass(frozen=True)
class Config:
    source: str | None = None                 # STANDIN, one of PORTS, or None: no panel
    on: bool = False                          # whether the stop rule is used
    places: tuple = ()                        # ((number into NAMES, {side_cm, angle_deg, height_cm, guards[, wire]}), ...): the places that have a sensor
    overhang: tuple = (None, None)            # cm: how far the robot itself stands out beyond the sensors, front and rear; None: not known
    dial: int | None = None                   # the transmitter's channel of the dial for "how close"

    @property
    def fitted(self) -> tuple:
        return tuple(i for i, _ in self.places)

    @property
    def guards(self) -> tuple:
        return tuple(i for i, p in self.places if p["guards"])

    @property
    def wires(self) -> tuple:
        """For each of the six places the number of its value in the board's line; None: no sensor there."""
        at = {i: NAMES.index(p.get("wire", NAMES[i])) for i, p in self.places}
        return tuple(at.get(i) for i in range(len(NAMES)))


PLACE = {"side_cm": (-60, 60), "angle_deg": (-90, 90), "height_cm": (0, 100)}


def _number(v, lo, hi) -> bool:
    return v is None or not isinstance(v, bool) and isinstance(v, (int, float)) and lo <= v <= hi


def load_config(path: str | Path) -> Config:
    """Raises SonarConfigError on anything that is not exactly right: then there are no sensors at all."""
    try:
        d = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise SonarConfigError(f"{path}: {e}") from e
    if not isinstance(d, dict) or {k for k in d if not k.startswith("_")} != {"source", "sensors", "overhang_cm", "dial_channel", "stop_rule_on"}:
        raise SonarConfigError(f"{path}: it must have source, sensors, overhang_cm, dial_channel and stop_rule_on, and nothing else")
    src, on, sensors, over, dial = d["source"], d["stop_rule_on"], d["sensors"], d["overhang_cm"], d["dial_channel"]
    if not isinstance(sensors, dict) or not sensors or not all(
            n in NAMES and isinstance(p, dict) and set(p) - {"wire"} == {*PLACE, "guards"} and p.get("wire", n) in NAMES and isinstance(p["guards"], bool) and all(_number(p[k], *PLACE[k]) for k in PLACE) for n, p in sensors.items()):
        raise SonarConfigError(f"{path}: sensors must name the places that have a sensor ({', '.join(NAMES)}), each with "
                               f"{', '.join(PLACE)}, a number or null (not measured yet), and guards, true or false; "
                               "wire, if it is there, is the place whose wire on the board it hangs on")
    if len({p.get("wire", n) for n, p in sensors.items()}) != len(sensors):
        raise SonarConfigError(f"{path}: two places cannot hang on the same wire")
    if not isinstance(over, dict) or set(over) != set(SIDES) or not all(_number(v, 0, 30) for v in over.values()):
        raise SonarConfigError(f"{path}: overhang_cm must have front and rear, each 0 to 30 or null (not measured yet)")
    if dial is not None and (isinstance(dial, bool) or not isinstance(dial, int) or not 1 <= dial <= 14):
        raise SonarConfigError(f"{path}: dial_channel must be 1 to 14, or null: no dial")
    if not isinstance(on, bool):
        raise SonarConfigError(f"{path}: stop_rule_on must be true or false")
    if src is not None and src != STANDIN and src not in PORTS:
        raise SonarConfigError(f"{path}: source must be null, \"{STANDIN}\" or one of {', '.join(PORTS)}")
    return Config(src, on, tuple(sorted(((NAMES.index(n), p) for n, p in sensors.items()), key=lambda x: x[0])), (over["front"], over["rear"]), dial)


def where_words(places: tuple) -> str:
    """Where each sensor sits, as the settings have it."""
    def one(i, p):
        side, angle, up = p["side_cm"], p["angle_deg"], p["height_cm"]
        return f"{NAMES[i]}: " + ", ".join((
            "sideways not measured" if side is None else "on the centre line" if side == 0 else f"{abs(side):g} cm {'left' if side < 0 else 'right'} of the centre line",
            "angle not measured" if angle is None else "straight" if angle == 0 else f"turned {abs(angle):g}° {'out' if angle > 0 else 'in'}",
            "height not measured" if up is None else f"{up:g} cm up")) + ("" if p["guards"] else ", only shown, does not guard") + (
                f", on the board's {p['wire']} wire" if p.get("wire", NAMES[i]) != NAMES[i] else "")
    return "; ".join(one(i, p) for i, p in places)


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

    def __init__(self, standin: bool = False, clock=time.monotonic, fitted: tuple = tuple(range(6)), guards: tuple | None = None,
                 wires: tuple = tuple(range(6))):
        self.standin, self.clock, self.fitted = standin, clock, fitted
        self.guards = guards                  # those of them a move is held back by; None: all
        self.wires = wires                    # see Config.wires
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
        n, mm = got[0], tuple(SILENT if w is None else got[1][w] for w in self.wires)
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
        """The sensors that watch this side; none: nothing does."""
        return tuple(i for i in self.there(side) if self.guards is None or i in self.guards)

    def there(self, side: str) -> tuple:
        """The sensors this side has, those that are only shown too."""
        return tuple(i for i in OF_SIDE[side] if i in self.fitted)

    def view(self, now: float) -> dict:
        return {"mm": self.mm if self.fresh(now) else None, "close": list(self.close), "fitted": list(self.fitted), "standin": self.standin, "age": None if self.at is None else now - self.at,
                "lines": self.lines, "bad": self.bad, "missed": self.missed, "starts": self.starts, "error": self.error}


def by_sensor(i: int | None) -> str:
    return WHO if i is None else f"the {NAMES[i]} sensor"


def need_mm(m_s: float, seen_enough: tuple = SLOW) -> float:
    """What the robot still goes, at worst, after something comes to this distance: the delay until every wheel has its stop, and the way it
    runs on after it."""
    rows = RUN_ON
    m_s = max(m_s, rows[0][0])
    (v0, a), (v1, b) = next(((x, y) for x, y in zip(rows, rows[1:]) if m_s <= y[0]), rows[-2:])
    return m_s * DELAY_S[seen_enough] * 1000 + a + (b - a) * (m_s - v0) / (v1 - v0)


class Guard:
    """Turns readings into two things for a straight move of the Pi, and for a stretch that a net steers (pilot.py), which counts as a straight move
    forward: the speed it may have now, and the obstacle stop. Looked at with every line and ten times a second.

    HOW CLOSE (`near_mm`) is Scott's to set, on the page or with a dial of the transmitter; whichever was moved last counts, and every start
    of the program begins at 30 cm. It is where the robot stands at the latest, counted from the sensors. The speed allowed is the highest
    from which it can still stop there; it never goes slower than CREEP for this. Where even that cannot stop in time, the move is ended,
    and so it is when that side cannot be trusted. With the rule off it does nothing.

    A STRETCH THAT A NET STEERS brings distances of its own (Task 26 Addition 2, config/pilot.json): one for the sensor that looks straight ahead and a lower one
    for the two that are turned out and see the walls it drives along. What counts then is the sensor with the least room above its own distance, and the
    setting on the page and the dial have no say. Everything else is the same rule."""

    def __init__(self, sonar: Sonar, moves, machine: str, on: bool, places: tuple = (), overhang: tuple = (None, None), dial: int | None = None):
        self.sonar, self.moves, self.machine, self.on, self.places, self.dial = sonar, moves, machine, on, places, dial
        known = [o for side, o in zip(SIDES, overhang) if sonar.guarded(side)]
        self.overhang_known = None not in known
        self.least_mm = max([CLOSEST_MM, *(math.ceil(o) * 10 + CLOSEST_MM for o in known)]) if self.overhang_known else UNKNOWN_MM
        self.near_mm, self.who, self.wall = max(START_MM, self.least_mm), "", 0.0      # who set it; "": nobody yet
        self.unsaid: float | None = None               # when it was last changed, until that is in the record
        self.dial_at, self.dial_us, self.dial_next = None, None, None      # its last line, where it rested or was last followed, and one line further
        self.steps: dict[str, float] = {}              # chip -> its last travel in m, + forward
        self.sides = {"left": 0.0, "right": 0.0}       # what each side went since that was last added up
        self.went = {side: 0.0 for side in SIDES}      # how far the machine has gone the other way since that side was too close
        self.back = {side: 0.0 for side in SIDES}      # the same since an obstacle stop closed that way
        self.held: dict[str, tuple] = {}               # side -> (how much further than its distance it must be, to be clear again; for which setting)
        self.looked: float | None = None
        self.lock = threading.RLock()
        sonar.on_reading = self.look

    # ------------------------------------------------------------------ how close
    def set_near(self, mm: float, who: str):
        """Only the page and the dial call this: chat has no way to it."""
        mm = int(round(min(MOST_NEAR_MM, max(self.least_mm, mm)) / 10) * 10)
        with self.lock:
            if (mm, who) != (self.near_mm, self.who):
                self.near_mm, self.who, self.wall, self.unsaid = mm, who, time.time(), self.sonar.clock()

    def near_words(self) -> str:
        return f"{self.near_mm / 10:.0f} cm, " + (f"set {self.who} at {time.strftime('%H:%M:%S', time.localtime(self.wall))}" if self.who else
                                                 "as at every start of the program")

    def _dial(self, now: float):
        """The dial counts once it is moved: by DIAL_MOVED_US from where it rested, on two lines one after another. Then it is followed until
        the page sets something. Where it stands when the radio is first heard, or heard again, changes nothing."""
        if self.dial is None:
            return
        heard = [st for st in list(self.moves.fleet.nodes.values()) if st.machine == self.machine and st.ch and st.c_fresh(now) and st.c_rx not in RX_BAD]
        st = max(heard, key=lambda st: st.c_at, default=None)
        if st is None or st.c_at == self.dial_at or len(st.ch) < self.dial or not 900 <= st.ch[self.dial - 1] <= 2100:
            return
        us, gap, self.dial_at = st.ch[self.dial - 1], math.inf if self.dial_at is None else st.c_at - self.dial_at, st.c_at
        if gap > DIAL_GAP_S:
            self.dial_us, self.dial_next = us, None
        elif abs(us - self.dial_us) < (DIAL_STEP_US if self.who == BY_DIAL else DIAL_MOVED_US):
            self.dial_next = None
        elif self.dial_next is None or abs(us - self.dial_next) > DIAL_SAME_US:
            self.dial_next = us
        else:
            self.dial_us, self.dial_next = us, None
            self.set_near(self.least_mm + (us - 1000) / 1000 * (MOST_NEAR_MM - self.least_mm), BY_DIAL)

    # ------------------------------------------------------------------ how far it has gone the other way
    def _gone(self):
        """What the machine went straight since the last look, whoever drives: a thing that came too close to be seen is let go, and a way
        that a stop closed is opened, once it has driven LET_GO_M away. A turn goes nowhere: its two sides go against each other."""
        fleet, geo = self.moves.fleet, self.moves.geometries[self.machine]
        step = {"left": [], "right": []}
        for st in [st for st in list(fleet.nodes.values()) if st.machine == self.machine and st.position in geo.wheels]:
            got, f = fleet.wheel_now.get(st.chip), st.machine_factor()
            if got is None or not f or not st.cpr:
                return
            at = got[0] * f / st.cpr * geo.circumference_m
            d, self.steps[st.chip] = at - self.steps.get(st.chip, at), at
            step["left" if st.position in geo.left else "right"].append(d if abs(d) < JUMP_M else 0.0)
        for side, ds in step.items():
            self.sides[side] += sum(ds) / len(ds) if ds else 0.0
        a, b = self.sides.values()
        if max(abs(a), abs(b)) < STEP_M:
            return
        moved, self.sides = (a + b) / 2 if a * b > 0 else 0.0, {"left": 0.0, "right": 0.0}
        for side, sign in SIDES.items():
            close = [i for i in self.sonar.there(side) if self.sonar.close[i]]
            self.went[side] = max(0.0, self.went[side] - moved * sign) if close else 0.0
            if close and self.went[side] >= LET_GO_M - STEP_M:
                for i in close:
                    self.sonar.let_go(i)
            shut = side in self.moves.closed[self.machine]
            self.back[side] = max(0.0, self.back[side] - moved * sign) if shut else 0.0
            if shut and self.back[side] >= LET_GO_M - STEP_M:
                self.moves.open_way(side, f"the robot has gone {LET_GO_M * 100:.0f} cm the other way", self.machine)

    def open_way(self, side: str):
        """Scott's button on the page. What the sensors see there now is looked at afresh, by the setting of now."""
        with self.lock:
            self.moves.open_way(side, "Scott opened it on the page", self.machine)
            if side in self.held:
                self.held[side] = (0.0, None)
            self.look(self.sonar.clock())

    # ------------------------------------------------------------------ the speed and the stop
    def tightest(self, side: str, now: float, count: tuple, nears: dict | None = None) -> tuple:
        """(whether that side can be trusted, the number of the sensor with the least room above its distance, what it sees in mm, its distance). With one
        distance for all, which is every straight, that is the nearest thing. nears: the distances of a stretch, by sensor. When a sensor is silent: that one."""
        here = self.sonar.guarded(side)
        if not self.sonar.fresh(now):
            return False, None, None, self.near_mm
        near = {i: self.near_mm if nears is None else nears[i] for i in here}
        dumb = next((i for i in here if self.sonar.mm[i] == SILENT), None)
        seen = [(v - near[i], v, i) for i in here if (v := self.sonar.counts(i, count)) is not None]
        if not seen:
            return dumb is None, dumb, None, self.near_mm
        _, v, i = min(seen)
        return dumb is None, i if dumb is None or v < near[i] + need_mm(0.0, count) else dumb, v, near[i]

    def blocked(self, nears: dict, now: float) -> str | None:
        """Why a stretch with these distances would be ended at once: something is there already."""
        with self.lock:
            sure, i, mm, near = self.tightest("front", now, SLOW, nears)
        if not sure:
            return f"{by_sensor(i)} gives no answer"
        return None if mm is None or mm >= near + need_mm(0.0, SLOW) else f"something is in the way: {mm:.0f} mm at the front (by {by_sensor(i)}). Drive it clear first"

    def allowed(self, mm: float, speed: float, near_mm: float | None = None) -> float:
        """The highest speed up to `speed`, turns/s, from which it can still stop at the set distance with something `mm` ahead; CREEP at least."""
        near_mm = self.near_mm if near_mm is None else near_mm
        v = speed
        while v > CREEP + 1e-9:
            m_s = v * self._size()
            if near_mm + need_mm(m_s, FAST if v > SLOW_SPEED + 1e-9 else SLOW) + (v - CREEP) * self._size() * FOLLOW_S * 1000 <= mm:
                return v
            v = round(v - 0.01, 3)
        return min(speed, CREEP)

    def _size(self) -> float:
        return self.moves.geometries[self.machine].circumference_m

    def look(self, now: float):
        if self.moves is None:
            return
        with self.lock:
            self._gone()
            self._dial(now)
            if self.unsaid is not None and now - self.unsaid >= SAID_AFTER_S:
                self.unsaid = None
                self.moves.fleet.machine_event(self.machine, f"how close: {self.near_words()}")
            passed, self.looked = min(0.5, now - self.looked) if self.looked is not None else 0.0, now
            if not self.on or not self.moves.fleet.drive_on:
                return
            mv = self.moves.running.get(self.machine)
            for side, sign in SIDES.items():
                if not self.sonar.guarded(side):
                    continue
                toward = mv is not None and mv.why is None and mv.kind in FORWARD and mv.amount * sign > 0
                count = FAST if toward and min(mv.speed, mv.cap) > SLOW_SPEED + 1e-9 else SLOW
                going = sum(w.going for w in mv.wheels.values()) / len(mv.wheels) * self._size() if toward else 0.0
                nears = getattr(mv, "nears", None) if toward else None
                sure, which, mm, at = self.tightest(side, now, count, nears)
                setting, need = self.near_mm if nears is None else tuple(nears.values()), need_mm(going, count)
                near, who = mm is not None and mm < at + need, WHO if nears is None else by_sensor(which)
                if near or not sure:                  # a neighbour's distance is not the cause when a sensor is silent
                    was, for_mm = self.held.get(side, (0.0, None))
                    self.held[side] = (max(need, was) if for_mm == setting else need, setting)
                    (self.moves.obstacle_stop if toward else self.moves.obstacle_report)(side, mm if near else None, who, self.machine)
                    continue
                if side in self.held:
                    if self.held[side][1] != setting:                   # set anew since: by the new distance
                        self.held[side] = (need, setting)
                    if mm is None or mm >= at + self.held[side][0] + CLEAR_MM:
                        del self.held[side]
                        self.moves.obstacle_clear(side, "nothing near" if mm is None else f"{mm:.0f} mm now", self.machine)
                if toward:
                    want = mv.speed if mm is None else self.allowed(mm, mv.speed, at)
                    if want > mv.cap:                 # free again: up as gently as at a start
                        want = min(want, mv.cap + self.moves.limits.speed_up_turns_s2 * passed)
                    mv.cap = math.inf if want >= mv.speed else want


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


def rule_words(g: Guard) -> str:
    bare = "".join((f" The {side} sensors are only shown" if g.sonar.there(side) else f" No sensor at the {side}") +
                   f": straight moves {WAY[side]} are NOT guarded." for side in SIDES if not g.sonar.guarded(side))
    bare += "".join(f" Only shown, does not guard: {NAMES[i]}." for side in SIDES if g.sonar.guarded(side)
                    for i in g.sonar.there(side) if i not in g.sonar.guarded(side))
    bare += "".join(f" The middle {MIDDLE[side]} the robot is NOT covered: no sensor looks straight there." for side in SIDES
                    if g.sonar.guarded(side) and NAMES.index(f"{side} centre") not in g.sonar.guarded(side))
    if not g.on:
        return "The stop rule is OFF: nothing slows or ends a move on these readings." + bare
    return (f"The stop rule is ON. How close: {g.near_words()}. A straight move of the Pi slows down for what is ahead and stops before it is nearer "
            f"than that to the sensors. Turns are NOT watched: the robot can swing into something. Driving by radio is NOT held back.{bare}")


def last_words(o: dict | None) -> str:
    """What the obstacle stop last did."""
    if o is None:
        return "The obstacle stop has not ended a move since the program started."
    t = time.strftime("%H:%M:%S", time.localtime(o["wall"]))
    ran = f", the robot went {o['ran_mm']:.0f} mm on after it" if o.get("ran_mm") is not None else ""
    return f"Last obstacle stop {t}: {obstacle_words(o['side'], o)}. It ended {o['ended']}{ran}."
