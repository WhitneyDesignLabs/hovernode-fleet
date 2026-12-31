"""Bounded moves for a whole machine (Task 12): `straight` a distance, `pivot` an angle, `stop`; and a route of up to ten of
them (Task 13). Nothing else.

The page and the MCP face ask for the same object through the same function (Moves.start), so both meet the same checks.
A move has a distance or an angle, a speed and a time limit, each under config/moves.json; more is refused, never clipped.

How it runs. Every wheel gets its own share of travel, in counts of its own encoder, and its own Drive (drive.py) on its
own link, so the sender, the 250 ms and every stop condition are Task 9's. A move begins with `v 0` to every wheel and goes
on only when all the nodes have taken it: a node that is not armed drops a `v`, and after any stop it arms at 0.
In step (Task 13). The machine has ONE schedule (`Profile`: how far every wheel should be at each moment). Each link works
out its wheel's speed at every pass (`Move.speed_for`): the schedule's speed, plus a bounded trim for how far its own count
is behind or ahead of the schedule. It never reverses.
On the floor (Task 14). The four wheels are tied together through the ground, and in a pivot each must first build up push. So the
schedule WAITS for the slowest wheel (`Move._advance`), and the wheels ahead of it slow down to the crawl; what ends the move is a wheel
too far behind another wheel, or one that makes no way for stall_s, not a distance behind a clock. And the move is there when the MACHINE is:
at the mean of the four wheels, then all four are told 0 at once. No wheel is driven on alone against three that stand. If the machine
stands still within done_near_m of its target, that is the end too, and what is missing is said (Task 15).
A pivot is different (Task 15): it is driven as Scott drives it by radio, and he turns well. All four wheels are told the SAME speed at
every moment, a quick ramp, a steady speed, a quick end that never crawls; none is waited for or held back. While one wheel stands, the
other three go on turning the machine, which is what breaks it loose; the longest a wheel may stand is pivot_stall_s (Task 17). How far the wheels
are apart does not end a pivot (Task 16: it adds up over a long turn with every wheel turning); a wheel that went pivot_times as far as the
turn needs of it does. How far it has
turned is read from the wheels the machine's file names (`pivot_wheels`), with the track that belongs to them (`pivot_track_m`).
The four links share one Move. The first link that finds a reason to stop ends it for all four (`Move.finish`), and each
of the others sends its own `x` at its next pass, 50 ms at most. Behind that stands each node's own 1 s watchdog, and in
front of it the transmitter: handover off, enable off or radio lost stops each wheel in its own node.

Something ahead (Task 20). A straight can be held to a lower speed while it runs (`Move.cap`, set by the distance sensors' watch): the
schedule then goes on at that speed too, and the wheels stay in step. After an obstacle stop the way that side stays closed
(`Moves.closed`) until the machine has gone 20 cm the other way or Scott opens it on the page. "Not seen any more" does not open it.

A route is a list of moves, each started by the same function with the same checks once the one before is done and written
down. It ends at the first move that does not end "done", and never goes on by itself after a stop between two moves.

Nothing here opens a port or makes a line.
"""
from __future__ import annotations

import json
import math
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

from .deadwheel import ADVICE
from .drive import BEAT_MAX_S, CHAT, Drive, DriveRefused, NEUTRAL, range_share
from .protocol import fault_text, own_stop_words
from .words import fault_mark, own_stop_lines

KINDS = ("straight", "pivot")       # what can be asked for. A third is never asked for, only begun by Scott's handover switch:
STEER = "stretch"                   # a net steers (pilot.py), forward
FORWARD = ("straight", STEER)       # what the obstacle stop watches
WAY = {"front": "forwards", "rear": "backwards"}
SIDES = {"front": 1, "rear": -1}     # the way a straight move goes when an obstacle on this side is in its way
MOVES_KEPT = 10
PASS_MAX_S = 0.8         # a link that has not come round for this long is stuck: the others stop
POS_MAX_S = 0.5          # while a wheel is being driven its count must be this new (L lines come 50 a second)
POS_GRACE_S = 1.0        # but not in the first second: the L lines start with the speed loop
SETTLE_S = 2.0           # after the last wheel was told 0: this long at most until the wheels are still
CLOSE_S = 3.0            # after the end: this long at most for the last counts before the move is written down
READY_S = 1.5            # all nodes must have taken the first `v 0` within this
ALIVE_COUNTS = 4         # counts of travel that show a wheel is counting (as counts_alive in config/deadwheel.json)
STANDS_S = 0.5           # no way made for this long: it stands. Then its push has a limit too (stall_push_pct)
NO_COUNTS_S = 0.5        # a wheel that ended a move and showed none for this long gets the "pushed but no counts" mark
DONE_LEAST_M = 0.01      # in a short move done_m is half of the way, but not less than this
TRACE_S = 0.1            # each wheel's way, speed, target and push are kept this often, for the last moves (GET /api/fleet/move/trace)
ROUTES_KEPT = 5
GAP_S = 3.0              # about what lies between two moves of a route: the last counts, the settle, the nodes armed again
NEXT_MAX_S = 6.0         # the next move of a route must have started this long after the one before was written down
# What a node may say between two moves of a route and still be waited for: it is on its way to ready after our own `x` (it
# arms again 0.5 s later, and at rest it says so only every 2 s). Anything else ends the route.
ON_ITS_WAY = ("the node is not armed yet", "waiting for the node's next status line after the stop",
              "the wheel is not at rest", "it is being driven or stopped")


class MoveConfigError(ValueError):
    pass


# ----------------------------------------------------------------------------------------------- limits and geometry
def _number(d: dict, key: str, lo: float, hi: float, where) -> float:
    v = d.get(key)
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not lo <= v <= hi:
        raise MoveConfigError(f"{where}: {key} must be a number from {lo:g} to {hi:g}")
    return float(v)


# key: (smallest, largest) a config file may say. The first four are Scott's limits of 27 Dec 2026: a file can only lower them.
# The pivot's speed: chat's word of 29 Dec 2026, what Scott's own turns use, 0.66 turns/s (his stick hard over in MIDDLE).
LIMIT_KEYS = {"speed_turns_s": (0.05, 0.5), "pivot_speed_turns_s": (0.05, 0.66), "distance_m": (0.05, 2.0), "angle_deg": (5, 180), "seconds": (1, 30),
              "min_speed_turns_s": (0.03, 0.5), "min_distance_m": (0.01, 0.5), "min_angle_deg": (1, 45),
              "quiet_after_attach_s": (10, 120), "slow_down_turns_s2": (0.05, 1.0), "crawl_turns_s": (0.03, 0.2),
              "lead_s": (0.0, 0.5), "past_m": (0.02, 0.3),
              "speed_up_turns_s2": (0.05, 1.0), "trim_turns_s": (0.0, 0.1), "trim_per_s": (0.0, 3.0),
              "trim_room_turns_s": (0.0, 0.1), "wait_m": (0.02, 0.1), "apart_m": (0.03, 0.2), "stall_s": (0.5, 3.0), "pivot_stall_s": (0.5, 3.0), "stall_push_pct": (5, 20), "done_m": (0.01, 0.2),
              "done_near_m": (0.0, 0.05), "pivot_ramp_turns_s2": (0.1, 2.0), "pivot_end_turns_s": (0.05, 0.3),
              "pivot_times": (2, 5), "pivot_times_least_m": (0.1, 0.5), "pivot_stall_push_pct": (5, 20),
              "route_moves": (1, 10), "route_seconds": (10, 180), "route_settle_s": (0.2, 5.0)}


@dataclass(frozen=True)
class Limits:
    speed_turns_s: float = 0.5
    pivot_speed_turns_s: float = 0.66
    distance_m: float = 2.0
    angle_deg: float = 180.0
    seconds: float = 30.0
    min_speed_turns_s: float = 0.08
    min_distance_m: float = 0.03
    min_angle_deg: float = 5.0
    quiet_after_attach_s: float = 10.0
    slow_down_turns_s2: float = 0.25
    crawl_turns_s: float = 0.08
    lead_s: float = 0.1
    past_m: float = 0.1
    speed_up_turns_s2: float = 0.25
    trim_turns_s: float = 0.08
    trim_per_s: float = 1.5
    trim_room_turns_s: float = 0.05
    wait_m: float = 0.06
    apart_m: float = 0.1
    stall_s: float = 2.0
    pivot_stall_s: float = 3.0
    stall_push_pct: float = 13.0
    done_m: float = 0.05
    done_near_m: float = 0.03
    pivot_ramp_turns_s2: float = 0.6
    pivot_end_turns_s: float = 0.2
    pivot_times: float = 3.0
    pivot_times_least_m: float = 0.3
    pivot_stall_push_pct: float = 20.0
    route_moves: float = 10
    route_seconds: float = 120.0
    route_settle_s: float = 0.5

    def top_speed(self, kind: str) -> float:
        return self.pivot_speed_turns_s if kind == "pivot" else self.speed_turns_s

    def least_speed(self, kind: str) -> float:
        return max(self.min_speed_turns_s, self.pivot_end_turns_s) if kind == "pivot" else self.min_speed_turns_s


def load_limits(path: str | Path) -> Limits:
    """Raises MoveConfigError on anything that is not exactly right: then there are no moves at all."""
    try:
        d = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise MoveConfigError(f"{path}: {e}") from e
    if not isinstance(d, dict):
        raise MoveConfigError(f"{path}: not an object")
    odd = [k for k in d if not k.startswith("_") and k not in LIMIT_KEYS]
    if odd:
        raise MoveConfigError(f"{path}: not known: {', '.join(odd)}")
    lim = Limits(**{k: _number(d, k, lo, hi, path) for k, (lo, hi) in LIMIT_KEYS.items()})
    if lim.min_speed_turns_s < lim.crawl_turns_s:
        raise MoveConfigError(f"{path}: min_speed_turns_s must not be under crawl_turns_s")
    return lim


@dataclass(frozen=True)
class Geometry:
    machine: str
    circumference_m: float       # of a tyre: travel in one wheel turn
    track_m: float               # centre to centre of the tyres, left to right
    left: tuple
    right: tuple
    pivot_track_m: float         # the track the machine turns as if it had: tyres that scrub sideways need more travel than track_m says
    pivot_wheels: tuple          # the wheels whose travel, taken together, says how far it has turned

    @property
    def wheels(self) -> tuple:
        return self.left + self.right

    def pivot_travel_m(self, angle_deg: float) -> float:
        """How far each tyre goes for this angle: the left ones back and the right ones forward for a plus angle."""
        return math.radians(angle_deg) * self.pivot_track_m / 2

    def angle_deg(self, did: dict) -> float:
        """What the wheels say the machine turned, + is left, from {position: metres}. Not a measured heading."""
        m = sum(-did[p] if p in self.left else did[p] for p in self.pivot_wheels) / len(self.pivot_wheels)
        return math.degrees(2 * m / self.pivot_track_m)


def load_geometry(path: str | Path) -> Geometry | None:
    """The machine's file (machines/*.json); None if it has no `geometry`: that machine has no moves."""
    try:
        d = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise MoveConfigError(f"{path}: {e}") from e
    g = d.get("geometry")
    if g is None:
        return None
    if not isinstance(g, dict):
        raise MoveConfigError(f"{path}: geometry is not an object")
    left, right = g.get("left"), g.get("right")
    if not all(isinstance(s, list) and s and all(p in d["positions"] for p in s) for s in (left, right)) or \
            len(set(left + right)) != len(left) + len(right) or set(left + right) != set(d["positions"]):
        raise MoveConfigError(f"{path}: left and right must name every position of the machine once")
    track = _number(g, "track_m", 0.05, 5, path)
    by = g.get("pivot_wheels", left + right)
    if not isinstance(by, list) or not by or len(set(by)) != len(by) or not set(by) <= set(left + right):
        raise MoveConfigError(f"{path}: pivot_wheels must name wheels of the machine, each once")
    return Geometry(d["machine"], _number(g, "tyre_circumference_m", 0.05, 5, path), track, tuple(left), tuple(right),
                    _number(g, "pivot_track_m", track * 0.5, track * 3, path) if "pivot_track_m" in g else track, tuple(by))


# ----------------------------------------------------------------------------------------------- the schedule
class Profile:
    """How far every wheel of the machine should be at each moment, in turns: from the crawl up to the cruise speed, on, down
    the braking curve to the crawl, and there. One for the whole machine. A short move never reaches the cruise speed."""

    def __init__(self, turns: float, cruise: float, up: float, down: float, crawl: float):
        self.turns, self.crawl, self.cruise, c2 = turns, crawl, cruise, crawl * crawl
        self.last = min(turns, c2 / (2 * down))                 # the last bit, at the crawl
        way = turns - self.last                                 # to go up and down in
        v2 = min(cruise * cruise, c2 + 2 * up * down / (up + down) * way)
        self.top = max(crawl, math.sqrt(v2))
        self.up, self.down = up, down
        self.t1 = (self.top - crawl) / up
        self.s1 = (v2 - c2) / (2 * up)
        flat = max(0.0, way - self.s1 - (v2 - c2) / (2 * down))
        self.t2 = self.t1 + flat / self.top
        self.s2 = self.s1 + flat
        self.t3 = self.t2 + (self.top - crawl) / down
        self.seconds = self.t3 + self.last / crawl

    def at(self, t: float) -> tuple[float, float]:
        """(turns done, turns/s) t seconds after the start."""
        if t <= 0:
            return 0.0, self.crawl
        if t < self.t1:
            return self.crawl * t + self.up * t * t / 2, self.crawl + self.up * t
        if t < self.t2:
            return self.s1 + self.top * (t - self.t1), self.top
        if t < self.t3:
            d = t - self.t2
            return self.s2 + self.top * d - self.down * d * d / 2, self.top - self.down * d
        if t < self.seconds:
            return self.turns - self.last + self.crawl * (t - self.t3), self.crawl
        return self.turns, 0.0


# ----------------------------------------------------------------------------------------------- one move
@dataclass
class Wheel:
    position: str
    chip: str
    factor: int                  # wire sign to the machine's sign
    cpr: int
    ask: int                     # counts to go, machine sign
    start: int                   # its count at the start, wire sign
    pos: int
    pos_at: float
    beat: float                  # when its link last came round
    ready: bool = False          # its node has taken the first `v 0`
    behind: float = 0.0          # turns behind the schedule at its newest count; below 0: ahead
    alive_pos: int = 0           # the count when it last showed ALIVE_COUNTS of travel, either way, and when that was
    alive_at: float = 0.0
    way: int = 0                 # the furthest it has come, in steps of ALIVE_COUNTS, and when it got there
    way_at: float = 0.0
    going: float = 0.0           # its newest measured speed, turns/s, and its push, %, both without sign
    push: float = 0.0
    trace: list = field(default_factory=list)    # [s since the start, mm done, turns/s, turns/s told, push %]
    speed: float = 0.0           # turns/s last worked out, magnitude
    zero: bool = False           # it has been told 0: it is there
    gone: bool = False           # its link was lost: the count is the last one known
    moved_at: float | None = None    # when a new count last differed from the one before
    at_end: int | None = None        # counts done when the move was ended: what comes after is the way it ran on

    def count(self, pos: int, at: float):
        if pos != self.pos:
            self.moved_at = at
        self.pos, self.pos_at = pos, at

    @property
    def travel(self) -> int:
        """Counts done, machine sign."""
        return (self.pos - self.start) * self.factor

    @property
    def done(self) -> int:
        """Counts done in the asked direction."""
        return self.travel if self.ask > 0 else -self.travel


@dataclass
class Move:
    """One running move. Made by Moves.start, ended once by finish(); never started again."""
    number: int
    machine: str
    kind: str                    # straight | pivot
    amount: float                # m or degrees, with its sign
    speed: float                 # turns/s, magnitude
    who: str                     # "chat" or "the page"
    owner: str                   # the page's id (its dead-man); CHAT has none
    started: float
    wall: float
    limits: Limits
    geometry: Geometry
    profile: Profile
    top: float                   # turns/s: no wheel is ever asked for more, trim and all
    route: tuple | None = None   # (route number, which of its moves this is, how many it has)
    wheels: dict[str, Wheel] = field(default_factory=dict)      # chip -> Wheel
    why: str | None = None       # why it ended; None while it runs
    ended: float | None = None
    zero_at: float | None = None
    begun: float | None = None   # when every node had taken the first `v 0`: the schedule's own start
    clock: float = 0.0           # s: how far the schedule has come. It stands still while it waits for a wheel
    clock_at: float = 0.0        # when that was last worked out
    rate: float = 1.0            # how fast it runs now: 1 as the clock on the wall, 0 waiting
    cap: float = math.inf        # turns/s: something is ahead, and a straight goes no faster than this now
    pace: float = 1.0            # `rate`, and slower still while the cap is under the schedule's speed
    spread: float = 0.0          # turns: the largest gap so far between the wheel furthest on and the one furthest behind
    last_wheel: str = ""         # which wheel was the one behind then
    far: float = 0.0             # turns: how far the machine had come when it last made way, and when that was
    far_at: float = 0.0
    stood: bool = False          # it stood still close to its target and was ended there
    no_counts: str | None = None     # chip of a wheel that fell behind and showed no counts
    lock: threading.Lock = field(default_factory=threading.Lock)

    @property
    def ask(self) -> str:
        return ask_words(self.kind, self.amount, self.speed)

    @property
    def title(self) -> str:
        return title_words(self.number, self.route)

    @property
    def by(self) -> list:
        """The wheels that say how far the machine has come: all of them, in a pivot those its file names."""
        return [w for w in self.wheels.values() if self.kind != "pivot" or w.position in self.geometry.pivot_wheels]

    def left(self) -> float:
        """Turns the machine still has to go; below 0: it is past its target."""
        ws = self.by
        return sum((abs(w.ask) - w.done) / w.cpr for w in ws) / len(ws)

    @property
    def near(self) -> float:
        """Turns: standing still this close to the target is the end of the move."""
        return min(self.limits.done_near_m / self.geometry.circumference_m, self.profile.turns / 4)

    def taken(self, chip: str, now: float):
        """This node has taken a `v`. The schedule starts when all of them have taken the first one, which is 0."""
        with self.lock:
            self.wheels[chip].ready = True
            if self.begun is None and all(w.ready for w in self.wheels.values()):
                self.begun = self.clock_at = self.far_at = now
                for w in self.wheels.values():
                    w.alive_pos, w.alive_at, w.way_at = w.pos, now, now

    def finish(self, why: str, now: float):
        """End it for all four wheels. The first reason is the one that is kept."""
        with self.lock:
            if self.why is None:
                self.why, self.ended = why, now
                for w in self.wheels.values():
                    w.at_end = w.travel

    def _counts(self, m: float, w: Wheel) -> float:
        return m / self.geometry.circumference_m * w.cpr

    def _off_by(self, w: Wheel) -> str | None:
        """How far this wheel is from its target, if that is more than a done move may leave."""
        m = self.metres(w, w.done - abs(w.ask))
        most = min(self.limits.done_m, max(DONE_LEAST_M, self.metres(w, abs(w.ask)) / 2))      # a wheel that never moved is not "done"
        return f"{w.position} {abs(m) * 1000:.0f} mm {'too far' if m > 0 else 'short'}" if abs(m) > most else None

    def end_words(self) -> str:
        """"done", or which wheels are not where the move asked them to be. Until Task 13 a move was done when every wheel had been
        at its target and all were at rest again. But a wheel that is there early is told 0, its node lets the brake go after
        0.5 s, and the robot can then roll it away while another wheel is still on its way: on 27 Dec 2026 RF and RR ended
        12 cm short that way, "done"."""
        if self.kind == "pivot":             # its wheels scrub, each its own way: what counts is how far the machine has turned
            m = self.metres_of(self.left())
            most = min(self.limits.done_m, max(DONE_LEAST_M, self.metres_of(self.profile.turns) / 2))
            still = [w.position for w in self.wheels.values() if self.metres(w, w.done) < DONE_LEAST_M / 2]
            deg = math.degrees(2 * abs(m) / self.geometry.pivot_track_m)
            off = [f"{deg:.0f}° {'short' if m > 0 else 'too far'}"] if abs(m) > most else [f"{p} did not turn" for p in sorted(still)]
            return f"NOT where it was asked to go: {', '.join(off)}" if off else "done"
        off = [t for w in sorted(self.wheels.values(), key=lambda w: self.geometry.wheels.index(w.position)) if (t := self._off_by(w))]
        return f"NOT where it was asked to go: {', '.join(off)}" if off else "done"

    def over(self, chip: str, st, now: float) -> str | None:
        """A reason of the move itself to stop, looked for by each link at every pass after its own reasons. Under the
        link's lock. "done" when the machine is there, this wheel is seen at rest, and no wheel is further off than done_m."""
        with self.lock:
            if self.why is not None:
                return self.why
            w = self.wheels[chip]
            if now - self.started >= self.limits.seconds:
                return f"the time limit of {self.limits.seconds:g} s for one move is up"
            for o in self.wheels.values():
                if now - o.beat > PASS_MAX_S:
                    return f"the link to {o.position} has not come round for {now - o.beat:.1f} s"
            if self.begun is None:
                if now - self.started > READY_S:
                    slow = ", ".join(sorted(o.position for o in self.wheels.values() if not o.ready))
                    return f"{slow} did not take the first v 0 within {READY_S:g} s"
                return None
            if not w.zero and now - self.begun > POS_GRACE_S and now - w.pos_at > POS_MAX_S:
                return f"no new count from {w.position} for {now - w.pos_at:.1f} s"
            past = self._counts(self.limits.past_m, w)
            if self.kind == "pivot" and self.metres_of(-self.left()) > self.limits.past_m:
                return f"the machine turned {self.limits.past_m:g} m at the wheel past its target"
            if self.kind != "pivot" and w.done - abs(w.ask) > past:
                return f"{w.position} went {self.limits.past_m:g} m past its target"
            if w.done < -past:
                return f"{w.position} turned {self.limits.past_m:g} m the wrong way"
            if not w.zero:
                stuck = "" if now - w.alive_at < NO_COUNTS_S else (f" and showed no counts for {now - w.alive_at:.1f} s: stuck, held, "
                                                                   f"or its encoder")
                ahead = min(self.wheels.values(), key=lambda o: o.behind)
                pivot, apart = self.kind == "pivot", self.limits.apart_m
                push = self.limits.pivot_stall_push_pct if pivot else self.limits.stall_push_pct
                wait = self.limits.pivot_stall_s if pivot else self.limits.stall_s
                why = None
                if pivot and self.metres(w, w.done) > max(self.limits.pivot_times * self.metres(w, abs(w.ask)), self.limits.pivot_times_least_m):
                    return (f"{w.position} went {self.metres(w, w.done):.2f} m and this turn needs {self.metres(w, abs(w.ask)):.2f} m: it has lost its grip, "
                            f"or another wheel its count")
                if not pivot and self.metres_of(w.behind - ahead.behind) > apart:
                    why = f"{w.position} fell {apart:g} m behind {ahead.position}{stuck or ': too slow to keep in step'}"
                elif now - w.way_at >= wait:
                    why = f"{w.position} was driven and made no way for {wait:g} s{stuck}"
                elif now - w.way_at >= STANDS_S and w.push >= push:
                    why = f"{w.position} was pushed with {w.push:.0f} % and made no way for {now - w.way_at:.1f} s{stuck}"
                if why and now - w.way_at >= STANDS_S and self.left() <= self.near:      # a wheel that stands so close to the end
                    self.stood, why = True, None
                    self._all_zero(now)
                if why:
                    if stuck:
                        self.no_counts = chip
                    return why
            if all(o.zero for o in self.wheels.values()):
                if st.at_rest(now) and st.r_at > self.zero_at and now - self.zero_at > 0.3 or \
                        now - self.zero_at > SETTLE_S:
                    return self.end_words()
        return None

    def speed_for(self, chip: str, st, now: float) -> float:
        """This wheel's speed now, turns/s in the machine's sign: the schedule's, trimmed by its own newest count."""
        m = st.motion(now, 5.0)
        with self.lock:
            w = self.wheels[chip]
            w.beat = now
            if m is not None and m[3] > w.pos_at:
                w.count(m[0], m[3])
            w.going, w.push = (m[2], m[1]) if m is not None else (0.0, 0.0)
            if self.begun is None:
                return 0.0                                           # `v 0`, until every node has taken it
            if abs(w.pos - w.alive_pos) >= ALIVE_COUNTS:
                w.alive_pos, w.alive_at = w.pos, now
            if w.done >= w.way + ALIVE_COUNTS:
                w.way, w.way_at = w.done, now
            if self.kind == "pivot":
                self.clock_at = now
                w.behind = -w.done / w.cpr                           # only the gaps between the wheels count
            else:
                self._advance(now)
                # The wheel against the schedule at the moment of its count, so that counts of different age compare fairly.
                w.behind = self.profile.at(self.clock - (0.0 if w.zero else self.pace * min(now - w.pos_at, POS_MAX_S)))[0] - w.done / w.cpr
            self._spread()
            self._there(now)
            v = 0.0 if w.zero else self._ask(w)
            if not w.trace or now - self.begun - w.trace[-1][0] >= TRACE_S - 0.005:
                w.trace.append([round(now - self.begun, 2), round(self.metres(w, w.done) * 1000), round(w.going, 3), round(v, 3),
                                round(m[1], 1) if m is not None else None])
            w.speed = v
            return round(math.copysign(v, w.ask), 3) if v else 0.0

    def _advance(self, now: float):
        """Under the lock: the schedule goes on, slower the further the slowest wheel is behind it: at its full pace up to half of wait_m,
        and at wait_m it stands. A wheel that must first build up its push is waited for, not left."""
        lag = self.metres_of(max(w.behind for w in self.wheels.values()))
        self.rate = max(0.0, min(1.0, 2 * (1 - lag / self.limits.wait_m)))
        v = self.profile.at(self.clock)[1]
        self.pace = self.rate * (self.cap / v if v > self.cap else 1.0)
        self.clock += max(0.0, now - self.clock_at) * self.pace
        self.clock_at = now

    def _there(self, now: float):
        """Under the lock: is the machine where it was asked to go? By the mean of its wheels: that is its distance, and its angle. Then
        all of them are told 0 together, and a wheel that is a little short or a little far stays so: its error is in the result."""
        if self.zero_at is not None:
            return
        ws, left = self.by, self.left()
        if self.profile.turns - left >= self.far + ALIVE_COUNTS / ws[0].cpr:
            self.far, self.far_at = self.profile.turns - left, now
        self.stood = left <= self.near and now - self.far_at >= STANDS_S
        if self.stood or left <= sum(w.going for w in ws) / len(ws) * self.limits.lead_s:
            self._all_zero(now)

    def _all_zero(self, now: float):
        self.zero_at = now
        for w in self.wheels.values():
            w.zero = True

    def _ask(self, w: Wheel) -> float:
        """Under the lock: this wheel's speed now, magnitude. While the schedule waits, the wheel it waits for keeps the full speed of the
        schedule (its push builds up on that), and the further a wheel is ahead of it, the nearer it goes to the crawl."""
        lim = self.limits
        if self.kind == "pivot":             # the same for all four: up the ramp, on, and down by what the MACHINE has left to turn
            end, up = lim.pivot_end_turns_s, 2 * lim.pivot_ramp_turns_s2
            v = min(self.top, self.profile.cruise, end + up / 2 * (self.clock_at - self.begun), math.sqrt(end * end + up * max(0.0, self.left())))
            return max(v, min(end, self.top))
        ws = self.wheels.values()
        lead = min(1.0, self.metres_of(max(o.behind for o in ws) - w.behind) * 2 / lim.wait_m)
        v = min(self.profile.at(self.clock)[1], self.cap) * (1 - (1 - self.rate) * lead)
        v += max(-lim.trim_turns_s, min(lim.trim_turns_s, lim.trim_per_s * w.behind))
        # the braking curve, by what the machine has left or, if that is more, this wheel: trim or not
        left = max(0.0, sum((abs(o.ask) - o.done) / o.cpr for o in ws) / len(ws), (abs(w.ask) - w.done) / w.cpr)
        v = min(v, math.sqrt(2 * lim.slow_down_turns_s2 * left), self.top, self.cap + lim.trim_room_turns_s)
        return max(v, lim.crawl_turns_s)                             # above the node's neutral, and never back

    def _spread(self):
        """Under the lock: the largest gap between two wheels, in travel along their own ways."""
        ws = self.wheels.values()
        last = max(ws, key=lambda w: w.behind)
        gap = last.behind - min(w.behind for w in ws)
        if gap > self.spread:
            self.spread, self.last_wheel = gap, last.position

    # ------------------------------------------------------------------ what it did
    def metres(self, w: Wheel, counts: int) -> float:
        return self.metres_of(counts / w.cpr)

    def metres_of(self, turns: float) -> float:
        return turns * self.geometry.circumference_m

    def _travel_m(self) -> float:
        return self.metres_of(self.profile.turns)

    def result(self) -> dict:
        with self.lock:
            rows = {}
            for w in sorted(self.wheels.values(), key=lambda w: self.geometry.wheels.index(w.position)):
                rows[w.position] = {"ask_m": self.metres(w, w.ask), "did_m": self.metres(w, w.travel),
                                    "error_m": self.metres(w, w.done - abs(w.ask)), "error_counts": w.done - abs(w.ask),
                                    "after_m": self.metres(w, w.travel - w.at_end) if w.at_end is not None else 0.0, "known": not w.gone}
            mean = {s: sum(rows[p]["did_m"] for p in ps) / len(ps)
                    for s, ps in (("left", self.geometry.left), ("right", self.geometry.right))}
            did = {p: r["did_m"] for p, r in rows.items()}
            ask = self._travel_m()
            told = self.zero_at if self.zero_at is not None else self.ended
            moved = [w.moved_at for w in self.wheels.values() if w.moved_at is not None]
            d = {"number": self.number, "machine": self.machine, "kind": self.kind, "amount": self.amount, "speed": self.speed,
                 "who": self.who, "ask": self.ask, "wall": self.wall, "why": self.why, "route": self.route, "title": self.title,
                 "spread_m": self.metres_of(self.spread), "last_wheel": self.last_wheel, "left_right_m": mean["left"] - mean["right"],
                 "seconds": (self.ended if self.ended is not None else self.started) - self.started, "wheels": rows,
                 # from the last wheel told 0 (or the stop) to the last count that still changed
                 "rest_s": max(0.0, max(moved) - told) if moved and told is not None else None,
                 "mean_m": sum(mean.values()) / 2, "angle_deg": self.geometry.angle_deg(did),
                 # a pivot: the travel it is judged by, and what was asked of it; and what was missing where it stood still
                 "by": list(self.geometry.pivot_wheels) if self.kind == "pivot" else list(self.geometry.wheels),
                 "turn_m": ask - self.metres_of(self.left()), "turn_ask_m": ask,
                 "short_m": self.metres_of(self.left()) if self.stood else None}
        return d


def ask_words(kind: str, amount: float, speed: float) -> str:
    if kind == "straight":
        return f"straight {amount:+.2f} m at {speed:.2f} turns/s"
    return f"pivot {amount:+.0f}° at {speed:.2f} turns/s"


def obstacle_words(side: str, o: dict) -> str:
    return (f"{side} sensors do not see" if o["mm"] is None else f"{o['mm']:.0f} mm at the {side}") + f" (by {o['who']})"


def closed_words(side: str, o: dict) -> str:
    """Why a way is closed after an obstacle stop, and how it is opened."""
    back = {"front": "back", "rear": "forward"}[side]
    return (f"the way {WAY[side]} is closed: the robot stopped there for something ({obstacle_words(side, o)}). It opens when the robot has gone "
            f"20 cm {back}, or with the button \"Open the way {WAY[side]}\" on the page. A turn does not open it, nor that nothing is seen any more")


def title_words(number: int, route: tuple | None) -> str:
    return f"move {number}" + (f" (route {route[0]}, {route[1]} of {route[2]})" if route else "")


def step_words(d: dict) -> str:
    """How well the wheels kept together."""
    text = f"largest spread between wheels {d['spread_m'] * 1000:.0f} mm"
    if d["last_wheel"]:
        text += f" ({d['last_wheel']} behind)"
    if d["kind"] == "straight":
        text += f", left minus right at the end {d['left_right_m'] * 1000:+.0f} mm"
    return text


def did_words(d: dict) -> str:
    """What the wheels say was done, in one line. A heading is never claimed."""
    stood = "" if d["short_m"] is None else f". It stood still {d['short_m'] * 1000:.0f} mm before the end and was ended there"
    if d["kind"] == "straight":
        return f"asked {d['amount']:+.3f} m, wheels say {d['mean_m']:+.3f} m on average{stood}"
    if d["kind"] == STEER:
        return f"the wheels say {d['mean_m']:+.2f} m and {d['angle_deg']:+.0f}°"
    return (f"asked {d['amount']:+.0f}°, wheels say {d['angle_deg']:+.0f}° (by {' and '.join(d['by']) if len(d['by']) < 4 else 'all four'}), "
            f"true heading not measured{stood}")


def so_far_words(d: dict) -> str:
    """While it runs: no error yet."""
    if d["kind"] == STEER:
        return wheel_words(d)
    if d["kind"] == "pivot":
        return " · ".join(f"{p} {w['did_m']:+.2f} m" for p, w in d["wheels"].items()) + f" · turned {d['turn_m']:.2f} m of {d['turn_ask_m']:.2f}"
    return " · ".join(f"{p} {w['did_m']:+.2f} m of {w['ask_m']:+.2f}" for p, w in d["wheels"].items())


def wheel_words(d: dict) -> str:
    if d["kind"] == STEER:
        return " · ".join(f"{p} {w['did_m']:+.2f} m{'' if w['known'] else ' (LAST COUNT BEFORE ITS LINK WAS LOST)'}" for p, w in d["wheels"].items())
    if d["kind"] == "pivot":                 # every wheel scrubs its own way: there is no error of one wheel
        return " · ".join(f"{p} {w['did_m']:+.3f} m{'' if w['known'] else ' (LAST COUNT BEFORE ITS LINK WAS LOST)'}" for p, w in d["wheels"].items()) + \
               f" · {' and '.join(d['by']) if len(d['by']) < 4 else 'all four'} {d['turn_m']:.3f} m of {d['turn_ask_m']:.3f}"
    return " · ".join(f"{p} {w['did_m']:+.3f} m of {w['ask_m']:+.3f} (error {w['error_m'] * 1000:+.0f} mm"
                      f"{'' if w['known'] else ', LAST COUNT BEFORE ITS LINK WAS LOST'})" for p, w in d["wheels"].items())


# ----------------------------------------------------------------------------------------------- a route
@dataclass
class Route:
    """Up to ten moves, one after another. Made by Moves.start_route, stepped by Moves.step, ended once."""
    number: int
    machine: str
    moves: list                  # [(kind, amount, speed)]
    who: str
    owner: str
    started: float
    wall: float
    seconds: float               # its time limit
    at: int = 0                  # how many of its moves have been started
    move: Move | None = None     # the one that runs, or the last one
    done: int = 0
    written: float | None = None     # when the last move was written down: the settle counts from here
    before: dict = field(default_factory=dict)       # chip -> (stops, restarts, handovers) when the last move started
    why: str | None = None
    ended: float | None = None
    lock: threading.Lock = field(default_factory=threading.Lock)

    def finish(self, why: str, now: float):
        with self.lock:
            if self.why is None:
                self.why, self.ended = why, now

    @property
    def ask(self) -> str:
        return route_words(self.moves)

    def result(self) -> dict:
        return {"number": self.number, "who": self.who, "ask": self.ask, "wall": self.wall, "why": self.why, "at": self.at,
                "done": self.done, "of": len(self.moves), "owner": self.owner,
                "seconds": (self.ended if self.ended is not None else self.started) - self.started}


def route_words(moves: list) -> str:
    return f"{len(moves)} move{'s' if len(moves) != 1 else ''}: " + ", ".join(ask_words(*m) for m in moves)


def route_end_words(d: dict) -> str:
    return f"{d['why']}. {d['done']} of {d['of']} moves done" + (
        f", {d['of'] - d['at']} not started" if d["of"] > d["at"] else "")


def parse_route(moves) -> list:
    """[{"distance_m": 0.5, "speed": 0.2}, {"angle_deg": 90, "speed": 0.2}] as [(kind, amount, speed)]. Raises DriveRefused."""
    if not isinstance(moves, list) or not moves:
        raise DriveRefused("a route is a list of moves")
    out = []
    for i, m in enumerate(moves, 1):
        keys = set(m) if isinstance(m, dict) else None
        if keys == {"distance_m", "speed"}:
            out.append(("straight", m["distance_m"], m["speed"]))
        elif keys == {"angle_deg", "speed"}:
            out.append(("pivot", m["angle_deg"], m["speed"]))
        else:
            raise DriveRefused(f"move {i} of the route must be distance_m and speed, or angle_deg and speed, and nothing else")
    return out


# ----------------------------------------------------------------------------------------------- the coordinator
class Moves:
    """The moves of every machine that has a geometry. Reached only while drive mode is on (Fleet.moves)."""

    def __init__(self, fleet, limits: Limits, geometries: dict[str, Geometry]):
        self.fleet, self.limits, self.geometries = fleet, limits, geometries
        self.lock = threading.Lock()                      # one start at a time
        self.running: dict[str, Move] = {}
        self.history: dict[str, list] = {m: [] for m in geometries}      # oldest first; replaced whole, never changed
        self.traces: dict[str, list] = {m: [] for m in geometries}       # the same moves, each wheel ten times a second
        self.chat_may: dict[str, bool] = {m: False for m in geometries}      # off at every start of the program
        self.count = 0
        self.routes: dict[str, Route] = {}                # the running one
        self.route_history: dict[str, list] = {m: [] for m in geometries}
        self.route_count = 0
        self.obstacles: dict[str, dict] = {m: {} for m in geometries}        # side -> {"mm", "who", "wall"}, for as long as it is reported
        self.closed: dict[str, dict] = {m: {} for m in geometries}           # side -> what stopped it there, until open_way
        self.last_obstacle: dict[str, dict | None] = {m: None for m in geometries}       # what the obstacle stop last did

    # ------------------------------------------------------------------ asking
    def only_machine(self) -> str:
        if len(self.geometries) != 1:
            raise DriveRefused("which machine? " + (", ".join(self.geometries) or "none has a geometry"))
        return next(iter(self.geometries))

    def _numbers(self, kind: str, amount, speed) -> tuple[float, float]:
        for what, v in (("the distance" if kind == "straight" else "the angle", amount), ("the speed", speed)):
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
                raise DriveRefused(f"{what} is not a number")
        lim, amount, speed = self.limits, float(amount), float(speed)
        if speed <= 0:
            raise DriveRefused("the speed must be above 0: the direction is the sign of the distance or the angle")
        what = " for a pivot" if kind == "pivot" else " for a straight move"
        if speed > lim.top_speed(kind):
            raise DriveRefused(f"speed {speed:g} turns/s is above the limit of {lim.top_speed(kind):g} turns/s{what}")
        if speed < lim.least_speed(kind):
            raise DriveRefused(f"speed {speed:g} turns/s is under the smallest of {lim.least_speed(kind):g} turns/s{what}")
        big, small, unit = ((lim.distance_m, lim.min_distance_m, "m") if kind == "straight" else
                            (lim.angle_deg, lim.min_angle_deg, "degrees"))
        what = "distance" if kind == "straight" else "angle"
        if abs(amount) > big:
            raise DriveRefused(f"{what} {amount:g} {unit} is above the limit of {big:g} {unit}")
        if abs(amount) < small:
            raise DriveRefused(f"{what} {amount:g} {unit} is under the smallest of {small:g} {unit}")
        return amount, speed

    def _travel(self, g: Geometry, kind: str, amount: float) -> dict[str, float]:
        """Metres for each wheel, machine sign."""
        if kind == "straight":
            return {p: amount for p in g.wheels}
        m = g.pivot_travel_m(amount)
        return {p: -m if p in g.left else m for p in g.wheels}

    def _profile(self, g: Geometry, kind: str, amount: float, speed: float, room: float) -> Profile:
        """The machine's schedule. `room`: the most any wheel may be asked for. The schedule keeps a little under it, so that
        a slow wheel can still be trimmed up."""
        lim = self.limits
        turns = abs(self._travel(g, kind, amount)[g.wheels[0]]) / g.circumference_m
        if kind == "pivot":
            end = min(lim.pivot_end_turns_s, room)
            return Profile(turns, max(end, min(speed, room)), lim.pivot_ramp_turns_s2, lim.pivot_ramp_turns_s2, end)
        cruise = max(lim.crawl_turns_s, min(speed, room - lim.trim_room_turns_s))
        return Profile(turns, cruise, lim.speed_up_turns_s2, lim.slow_down_turns_s2, lim.crawl_turns_s)

    def _check(self, machine: str, kind: str, amount, speed) -> tuple[float, float, Profile]:
        """The size of one move against every limit. Raises DriveRefused."""
        if kind not in KINDS:
            raise DriveRefused("a move is straight or pivot")
        if machine not in self.geometries:
            raise DriveRefused(f"{machine} has no geometry: it has no moves")
        amount, speed = self._numbers(kind, amount, speed)
        need = self._profile(self.geometries[machine], kind, amount, speed, self.limits.top_speed(kind))
        if need.seconds > self.limits.seconds:
            raise DriveRefused(f"it would take about {need.seconds:.0f} s, and the limit for one move is {self.limits.seconds:g} s: "
                               f"ask for less, or for a higher speed")
        return amount, speed, need

    def _may_ask(self, machine: str, owner: str, now: float):
        if owner == CHAT:
            if not self.chat_may.get(machine):
                raise DriveRefused("the switch \"chat may ask\" is off: Scott turns it on, on the page")
        elif now - self.fleet.beats.get(owner, -math.inf) > BEAT_MAX_S:
            raise DriveRefused("this page is not being heard from")

    def nodes_of(self, machine: str) -> dict[str, list]:
        out: dict[str, list] = {}
        for st in list(self.fleet.nodes.values()):
            if st.machine == machine and st.position in self.geometries[machine].wheels:
                out.setdefault(st.position, []).append(st)
        return out

    def refusal(self, machine: str, now: float, speed: float | None = None, route: Route | None = None) -> str | None:
        """Why a move of this machine would be refused now, whatever its size; None if it would be taken."""
        g = self.geometries.get(machine)
        if g is None:
            return f"{machine or 'this machine'} has no geometry: it has no moves"
        if not self.fleet.drive_on:
            return "drive mode is off: Scott turns it on, on the page"
        if machine in self.running:
            return "a move is running: one at a time"
        if self.routes.get(machine) is not route:
            return "a route is running: one at a time"
        nodes = self.nodes_of(machine)
        for here in nodes.values():
            hold = self.fleet.machine_hold(here[0].chip)          # a fault or a mark on one wheel holds them all: said once
            if hold:
                return hold
        for p in g.wheels:
            here = nodes.get(p, [])
            if len(here) != 1:
                return f"{p}: " + ("no node" if not here else "two nodes say they are this wheel")
            st = here[0]
            link = self.fleet.links.get(st.chip)
            if link is None or not link.alive or not st.connected:
                return f"{p}: the node is not attached"
            if link.drive is not None or link.stop_asked is not None:
                return f"{p}: it is being driven or stopped"
            with link.lock:
                why = link.drive_blocked(now) or self._wheel_refusal(g, p, st, now, speed)
            if why:
                return f"{p}: {why}"
        return None

    def _wheel_refusal(self, g: Geometry, p: str, st, now: float, speed: float | None) -> str | None:
        quiet = self.limits.quiet_after_attach_s
        since = now - max(st.attached_at if st.attached_at is not None else -math.inf,
                          st.restarted_at if st.restarted_at is not None else -math.inf)
        if since < quiet:
            return f"attached or restarted {since:.0f} s ago: moves wait {quiet:g} s"
        if st.side != ("left" if p in g.left else "right"):
            return f"the node says side={st.side}, which does not fit its position"
        if not isinstance(st.cpr, int) or isinstance(st.cpr, bool) or st.cpr <= 0:
            return "the node's counts per turn are not known"
        if not st.at_rest(now) or st.pos is None:
            return "the wheel is not at rest"
        share, top = range_share(st), st.cfg.get("speed_max")
        if share is None or isinstance(top, bool) or not isinstance(top, (int, float)):
            return "the node's speed range is not known yet"
        if self.limits.crawl_turns_s <= NEUTRAL * top * share * 1.05:
            return (f"with the speed-range switch where it is, the node takes anything under {NEUTRAL * top * share:.2f} "
                    f"turns/s as neutral, and a move ends at {self.limits.crawl_turns_s:g}: choose a lower range")
        if speed is not None and speed > top * share + 1e-9:
            return f"the speed-range switch allows {top * share:.2f} turns/s, and {speed:g} is asked: choose a higher range"
        return None

    def start(self, kind: str, amount, speed, who: str, owner: str, machine: str | None = None) -> dict:
        """The one way a move begins, for the page and for chat. Raises DriveRefused with the reason; then nothing was
        sent. Returns {"number", "ask", "seconds"}."""
        machine = machine or self.only_machine()
        try:
            return self._start(kind, amount, speed, who, owner, machine)
        except DriveRefused as e:
            plain = kind in KINDS and all(isinstance(v, (int, float)) for v in (amount, speed))
            asked = ask_words(kind, amount, speed) if plain else f"{kind} {amount} at {speed} turns/s"
            self.fleet.machine_event(machine, f"move refused: {who} asked {asked}: {e}")
            raise

    def _start(self, kind, amount, speed, who, owner, machine, route: Route | None = None) -> dict:
        fleet, now = self.fleet, self.fleet.clock()
        if machine in self.geometries:
            self._may_ask(machine, owner, now)
        amount, speed, _ = self._check(machine, kind, amount, speed)
        g = self.geometries[machine]
        travel = self._travel(g, kind, amount)
        with self.lock:
            why = self.refusal(machine, now, speed, route) or self.in_the_way(machine, kind, amount)
            if why:
                raise DriveRefused(why)
            states = {p: ns[0] for p, ns in self.nodes_of(machine).items()}
            links = [fleet.links[states[p].chip] for p in sorted(states, key=lambda p: states[p].chip)]
            room = self.limits.top_speed(kind)
            for p, st in states.items():
                lim = fleet.drive_limit(st.chip, kind)
                if lim is None or speed > lim:
                    raise DriveRefused(f"{p}: config/drive.json allows " + (f"{lim:g} turns/s" if lim else "it no speed"))
                room = min(room, lim, (range_share(st) or 0) * (st.cfg.get("speed_max") or 0))
            prof = self._profile(g, kind, amount, speed, room)
            self.count += 1
            mv = Move(self.count, machine, kind, amount, speed, who, owner, now, time.time(), self.limits, g, prof, room,
                      (route.number, route.at + 1, len(route.moves)) if route else None)
            self._hand_over(mv, links, travel, speed, now, route)
        slower = "" if prof.cruise > speed - 0.001 else f" (the machine at {prof.cruise:.2f}, so that a slow wheel can catch up)"
        near = f"; how close: {fleet.guard.near_words()}" if kind == "straight" and fleet.guard is not None else ""
        fleet.machine_event(machine, f"{mv.title}: {who} asked {mv.ask}: started, about {prof.seconds:.0f} s{slower}{near}")
        return {"number": mv.number, "ask": mv.ask, "seconds": prof.seconds, "machine": machine}

    def _hand_over(self, mv: Move, links: list, travel: dict, speed: float, now: float, route: Route | None = None):
        """Under self.lock: the move goes to its four links, or to none of them (DriveRefused)."""
        for link in links:                 # all four locks, always in the order of the chip ids; the links take only their own
            link.dlock.acquire()
        try:
            for link in links:             # asked once more, now that nothing can come between
                st = link.state
                with link.lock:
                    why = ("it is being driven or stopped" if link.drive is not None or link.stop_asked is not None else
                           link.drive_blocked(now) or self._wheel_refusal(mv.geometry, st.position, st, now, speed))
                    if why:
                        raise DriveRefused(f"{st.position}: {why}")
                    ask = round(travel[st.position] / mv.geometry.circumference_m * st.cpr)
                    mv.wheels[st.chip] = Wheel(st.position, st.chip, st.machine_factor(), st.cpr, ask, st.pos, st.pos,
                                               st.r_at, now)
            for link in links:
                st = link.state
                link.node_refused = link.node_stopped = None
                link.drive = Drive(0.0, 0.0, mv.owner, st.stops, st.restarts, now, move=mv)
            if route is not None:
                route.move, route.at, route.written = mv, route.at + 1, None
                route.before = {link.state.chip: (link.state.stops, link.state.restarts, link.state.handovers, link.state.own_count)
                                for link in links}
            self.running[mv.machine] = mv          # last: step() ends a move whose links do not carry it
        finally:
            for link in links:
                link.dlock.release()

    def start_stretch(self, make, machine: str, top: float) -> Move:
        """A net steers (pilot.py, the only caller): the checks and the way to the wheels of any move. make(number, wall time): the stretch. top: the most a wheel
        may be told. Raises DriveRefused; then nothing was sent."""
        now, g = self.fleet.clock(), self.geometries[machine]
        with self.lock:
            why = self.refusal(machine, now, top) or self.in_the_way(machine, STEER, 1.0)
            if why:
                raise DriveRefused(why)
            states = {p: ns[0] for p, ns in self.nodes_of(machine).items()}
            links = [self.fleet.links[states[p].chip] for p in sorted(states, key=lambda p: states[p].chip)]
            missing = [p for p, st in states.items() if self.fleet.drive_limit(st.chip) is None]
            if missing:
                raise DriveRefused(f"{', '.join(missing)}: not in config/drive.json")
            self.count += 1
            mv = make(self.count, time.time())
            self._hand_over(mv, links, {p: 0.0 for p in g.wheels}, top, now)
        return mv

    def start_route(self, moves: list, who: str, owner: str, machine: str | None = None) -> dict:
        """The one way a route begins, for the page and for chat. moves: [(kind, amount, speed)]. Every move is checked
        before the first one starts. Raises DriveRefused with the reason; then nothing was sent."""
        machine = machine or self.only_machine()
        try:
            return self._start_route(moves, who, owner, machine)
        except DriveRefused as e:
            self.fleet.machine_event(machine, f"route refused: {who} asked {len(moves)} move(s): {e}")
            raise

    def _start_route(self, moves, who, owner, machine) -> dict:
        lim, now = self.limits, self.fleet.clock()
        if machine not in self.geometries:
            raise DriveRefused(f"{machine} has no geometry: it has no moves")
        self._may_ask(machine, owner, now)
        if not 1 <= len(moves) <= lim.route_moves:
            raise DriveRefused(f"a route has 1 to {lim.route_moves:g} moves, and {len(moves)} are asked")
        good, need = [], GAP_S * (len(moves) - 1)
        for i, m in enumerate(moves, 1):
            try:
                amount, speed, prof = self._check(machine, *m)
            except DriveRefused as e:
                raise DriveRefused(f"move {i} of the route: {e}") from e
            good.append((m[0], amount, speed))
            need += prof.seconds
        if need > lim.route_seconds:
            raise DriveRefused(f"it would take about {need:.0f} s, and the limit for one route is {lim.route_seconds:g} s: "
                               f"ask for fewer or shorter moves")
        with self.lock:
            why = self.refusal(machine, now, max(m[2] for m in good))
            if why:
                raise DriveRefused(why)
            self.route_count += 1
            rt = Route(self.route_count, machine, good, who, owner, now, time.time(), lim.route_seconds)
            self.routes[machine] = rt
        self.fleet.machine_event(machine, f"route {rt.number}: {who} asked {rt.ask}: started, about {need:.0f} s")
        try:
            self._start(*good[0], who, owner, machine, rt)
        except DriveRefused as e:
            rt.finish(f"move 1 was refused: {e}", now)
            self._close_route(rt)
            raise
        return {"number": rt.number, "ask": rt.ask, "seconds": need, "machine": machine}

    def stop(self, who: str, machine: str | None = None) -> str:
        """STOP: ends the move and sends one `x` to every wheel of the machine, also when no move is running."""
        machine = machine or self.only_machine()
        if machine not in self.geometries:
            raise DriveRefused(f"{machine} has no moves")
        why = f"STOP from {who}"
        rt = self.routes.get(machine)
        if rt is not None:                            # the route first: then no next move can start
            rt.finish(why, self.fleet.clock())
        mv = self.running.get(machine)
        if mv is not None:
            mv.finish(why, self.fleet.clock())
        sent, missed = [], []
        for p, ns in sorted(self.nodes_of(machine).items()):
            for st in ns:
                link = self.fleet.links.get(st.chip)
                try:
                    if link is None or not st.connected:
                        raise DriveRefused("not attached")
                    link.drive_stop(why)
                    sent.append(p)
                except DriveRefused:
                    missed.append(p)
        text = (f"{why}: x to {', '.join(sent) or 'no wheel'}" + (f"; NOT TO {', '.join(missed)} (not attached)" if missed else "")
                + ("" if mv is not None else "; between two moves of a route, which ends" if rt is not None else
                   "; no move was running"))
        self.fleet.machine_event(machine, text)
        return text

    # ------------------------------------------------------------------ something in the way (Task 17)
    def in_the_way(self, machine: str, kind: str, amount: float) -> str | None:
        """Why a move of this kind and direction may not start: that way is closed after an obstacle stop, or an obstacle is reported
        there now. A pivot and the other way may."""
        for side, sign in SIDES.items():
            if kind in FORWARD and amount * sign > 0:
                if side in self.closed[machine]:
                    return closed_words(side, self.closed[machine][side])
                if side in self.obstacles[machine] and kind != STEER:       # that is by "how close"; a stretch has its own distances (sonar.Guard.blocked)
                    return f"something is in the way: {obstacle_words(side, self.obstacles[machine][side])}. A move the other way or a turn is taken"
        return None

    def open_way(self, side: str, why: str, machine: str | None = None):
        """The way that an obstacle stop closed is open again: 20 cm driven the other way, or Scott's button on the page. What the sensors
        see there now still counts (obstacles)."""
        machine = machine or self.only_machine()
        if side in self.closed[machine]:
            self.closed[machine] = {k: v for k, v in self.closed[machine].items() if k != side}
            self.fleet.machine_event(machine, f"the way {WAY[side]} is open again: {why}")

    def obstacle_report(self, side: str, mm: float | None, who: str, machine: str | None = None):
        """An obstacle is there (mm: how far; None: the sensors on that side do not see, which counts as one). Until obstacle_clear no
        straight move that way starts. Ends nothing."""
        machine = machine or self.only_machine()
        if side not in SIDES:
            raise ValueError(f"side must be one of {', '.join(SIDES)}")
        old = self.obstacles[machine].get(side)
        o = {"mm": mm, "who": who, "wall": old["wall"] if old else time.time()}
        self.obstacles[machine] = {**self.obstacles[machine], side: o}       # replaced whole: others read it without a lock
        if old is None:
            self.fleet.machine_event(machine, f"obstacle reported: {obstacle_words(side, o)}")

    def obstacle_clear(self, side: str, who: str, machine: str | None = None):
        machine = machine or self.only_machine()
        if side in self.obstacles[machine]:
            self.obstacles[machine] = {k: v for k, v in self.obstacles[machine].items() if k != side}
            self.fleet.machine_event(machine, f"obstacle no longer reported, {side}: {who}")

    def obstacle_stop(self, side: str, mm: float | None, who: str, machine: str | None = None) -> str | None:
        """The stop a distance sensor asks for: ends whatever move or route the Pi runs, for all four wheels at once, as STOP does, and
        closes the way to that side until open_way. With no move running nothing is sent: the radio may be driving. Returns
        what it ended, or None."""
        machine = machine or self.only_machine()
        self.obstacle_report(side, mm, who, machine)
        o = self.obstacles[machine][side]
        why, sent = f"OBSTACLE STOP: {obstacle_words(side, o)}", []
        with self.lock:                               # a start that is just under way ends too
            now = self.fleet.clock()
            rt, mv = self.routes.get(machine), self.running.get(machine)
            if (rt is None or rt.why is not None) and (mv is None or mv.why is not None):
                return None
            for x in (rt, mv):                        # the route first: then no next move can start
                if x is not None:
                    x.finish(why, now)
            for c in mv.wheels if mv is not None else ():
                link = self.fleet.links.get(c)
                if link is not None and link.drive is not None and link.drive.move is mv:
                    try:
                        link.drive_stop(why)
                        sent.append(mv.wheels[c].position)
                    except DriveRefused:              # its link ends the move by itself: it is written down there
                        pass
        what = mv.title + ": " + mv.ask if mv is not None else f"route {rt.number}, between two moves"
        self.last_obstacle[machine] = {"side": side, "mm": mm, "who": who, "wall": time.time(), "ended": what, "number": mv and mv.number}
        if mv is None or mv.kind != STEER:            # after a stretch Scott takes the wheels himself, and what is still seen there holds the next one back
            self.closed[machine] = {**self.closed[machine], side: self.last_obstacle[machine]}
        self.fleet.machine_event(machine, f"{why}: ended {what}" + (f": x to {', '.join(sorted(sent))}" if sent else ""))
        return what

    def fresh(self):
        """Drive mode is being turned on: "chat may ask" is a second switch, and it starts off."""
        self.chat_may = {m: False for m in self.geometries}

    def drive_off(self, why: str):
        """Drive mode was turned off: whatever runs ends. The lock: a start that is just under way ends too."""
        with self.lock:
            now = self.fleet.clock()
            for x in (*self.routes.values(), *self.running.values()):
                x.finish(why, now)
            self.fresh()

    def set_chat(self, machine: str, on: bool):
        """The page's switch. Off also ends a move that chat asked for."""
        on = bool(on)
        if self.chat_may.get(machine) in (None, on) or on and not self.fleet.drive_on:      # the second switch, never the first
            return
        self.chat_may[machine] = on
        self.fleet.machine_event(machine, f"chat may ask for moves: {'ON' if on else 'off'} (switched on the page)")
        for x in (self.routes.get(machine), self.running.get(machine)):
            if not on and x is not None and x.owner == CHAT:
                x.finish("the switch \"chat may ask\" was turned off", self.fleet.clock())

    # ------------------------------------------------------------------ looking after a running one
    def step(self, now: float):
        """Ten times a second from the fleet's own thread: a link that is gone ends the move; an ended one is written down
        once its wheels are still; then a route goes on or ends."""
        self._step_moves(now)
        for rt in list(self.routes.values()):
            self._step_route(rt, now)

    def _step_moves(self, now: float):
        for machine, mv in list(self.running.items()):
            links = {c: self.fleet.links.get(c) for c in mv.wheels}
            for c, w in mv.wheels.items():
                link = links[c]
                st = self.fleet.nodes[c]
                if link is None or not link.alive or not st.connected:
                    w.gone = True
                    mv.finish(f"the link to {w.position} was lost", now)
                elif link.drive is None or link.drive.move is not mv:
                    mv.finish(f"{w.position} is no longer driven", now)      # its link has said why already
            if mv.why is None:
                continue
            still = True
            for c, w in mv.wheels.items():
                link, st = links[c], self.fleet.nodes[c]
                if w.gone or link is None:
                    continue
                with link.lock:
                    m = st.motion(now, 5.0)
                    rest = st.at_rest(now) and st.r_at > mv.ended + 0.2
                with mv.lock:
                    if m is not None and m[3] > w.pos_at:
                        w.count(m[0], m[3])
                still = still and rest and (link.drive is None or link.drive.move is not mv)
            if still or now - mv.ended > CLOSE_S:
                with mv.lock:
                    if mv.why == "done":             # by the last counts, not by those of the moment it was told to stop
                        mv.why = mv.end_words()
                d = mv.result()
                d["still"] = still
                last = self.last_obstacle[machine]
                if last is not None and last["number"] == mv.number:       # replaced whole: the page reads it
                    self.last_obstacle[machine] = {**last, "ran_mm": max(abs(w["after_m"]) for w in d["wheels"].values()) * 1000}
                if mv.kind != STEER:
                    self.history[machine] = (self.history[machine] + [d])[-MOVES_KEPT:]
                self.traces[machine] = (self.traces[machine] + [{
                    "number": mv.number, "ask": mv.ask, "wall": mv.wall, "why": mv.why,
                    "wheels": {w.position: list(w.trace) for w in mv.wheels.values()}}])[-MOVES_KEPT:]
                if mv.no_counts and not self.fleet.nodes[mv.no_counts].dead:       # the cross-check had no time to see it
                    self.fleet.mark_dead(mv.no_counts, f"{mv.wheels[mv.no_counts].position}: pushed but no counts until the "
                                                       f"move was ended: encoder or stuck wheel. {ADVICE}")
                rt = self.routes.get(machine)
                if rt is not None and rt.move is mv:
                    rt.written = now
                del self.running[machine]
                if mv.kind == STEER:
                    mv.pilot.ended(mv, d, now)
                    self.fleet.machine_event(machine, f"{mv.title}: {did_words(d)}. {wheel_words(d)}" + ("" if still else ". NOT EVERY WHEEL WAS SEEN AT REST YET"))
                    continue
                self.fleet.machine_event(machine, f"{mv.title}: {mv.who} asked {mv.ask}: ended after {d['seconds']:.1f} s: "
                                                  f"{mv.why}. {did_words(d)}. {step_words(d)}. {wheel_words(d)}" +
                                         ("" if still else ". NOT EVERY WHEEL WAS SEEN AT REST YET"))

    def _step_route(self, rt: Route, now: float):
        mv = rt.move
        if mv is None:                       # its first move is just being started
            return
        if now - rt.started >= rt.seconds:
            rt.finish(f"the time limit of {rt.seconds:g} s for one route is up", now)
        if self.running.get(rt.machine) is mv:
            if rt.why is not None:           # the route was ended: its move ends with it
                mv.finish(rt.why, now)
            return
        if rt.why is None:
            d = self.history[rt.machine][-1]
            if d["why"] != "done" or not d["still"]:
                rt.finish(f"move {rt.at} of {len(rt.moves)} did not end done: {d['why']}" if d["why"] != "done" else
                          f"move {rt.at} of {len(rt.moves)}: not every wheel was seen at rest", now)
            else:
                rt.done = rt.at
                if rt.at == len(rt.moves):
                    rt.finish("done", now)
                else:
                    self._next_move(rt, now)
        elif mv.why == "done":
            rt.done = rt.at
        if rt.why is not None and self.running.get(rt.machine) is None:
            self._close_route(rt)

    def _next_move(self, rt: Route, now: float):
        """Between two moves: whatever would end a move ends the route here too. It waits only for nodes that are on their
        way to ready after our own `x`."""
        for c in rt.before:
            st = self.fleet.nodes[c]
            if st.flt:                        # one wheel with a fault stops the whole machine, at rest or not
                why = f"{st.position}: {fault_text(st.flt)} between two moves"
                for o in rt.before:
                    if (link := self.fleet.links.get(o)) is not None and link.drive_limit is not None:
                        link.drive_stop(why)
                return rt.finish(why, now)
        for c, (stops, restarts, handovers, own) in rt.before.items():
            st = self.fleet.nodes[c]
            # A move that ends done adds one stop to each node, our own `x` (code 1). A switch flicked off and on again
            # may never show in a channel line, but the node says it or counts it.
            what = ("restarted" if st.restarts != restarts else "saw the handover switch move" if st.handovers != handovers else
                    f"stopped by itself: {st.stop_why()}" if st.stops > stops + 1 or st.stops > stops and st.stop != 1 else None)
            if st.own_count != own and st.own_stops:                 # from interface 10 on it may be armed again already
                e = st.own_stops[-1]
                what = f"stopped by itself: {own_stop_words(e['code'], e['flt'])}"
            if what:
                return rt.finish(f"{st.position}: the node {what} between two moves", now)
        try:
            self._may_ask(rt.machine, rt.owner, now)
            why = self.refusal(rt.machine, now, rt.moves[rt.at][2], rt)
        except DriveRefused as e:
            why = str(e)
        if why is None and now - rt.written < self.limits.route_settle_s:
            return
        if why is None:
            try:
                self._start(*rt.moves[rt.at], rt.who, rt.owner, rt.machine, rt)
                return
            except DriveRefused as e:
                why = str(e)
        if not why.endswith(ON_ITS_WAY) or now - rt.written > NEXT_MAX_S:
            rt.finish(f"move {rt.at + 1} of {len(rt.moves)} could not start: {why}", now)

    def _close_route(self, rt: Route):
        d = rt.result()
        self.route_history[rt.machine] = (self.route_history[rt.machine] + [d])[-ROUTES_KEPT:]
        self.routes.pop(rt.machine, None)
        self.fleet.machine_event(rt.machine, f"route {rt.number}: {rt.who} asked {rt.ask}: ended after {d['seconds']:.1f} s: "
                                             f"{route_end_words(d)}")

    # ------------------------------------------------------------------ for the page and the MCP face
    def view(self, machine: str) -> dict:
        now = self.fleet.clock()
        mv, rt = self.running.get(machine), self.routes.get(machine)
        return {"own_stops": own_stop_lines([st.__dict__ for ns in self.nodes_of(machine).values() for st in ns]),
                "faults": [t for ns in self.nodes_of(machine).values() for st in ns if (t := fault_mark(st.__dict__))],
                "route": None if rt is None else {**rt.result(), "ran": now - rt.started,
                                                  "left": max(0.0, rt.seconds - (now - rt.started))},
                "routes": self.route_history[machine][::-1], "machine": machine, "chat_may": self.chat_may[machine], "refusal": self.refusal(machine, now),
                "obstacles": [obstacle_words(s, o) for s, o in self.obstacles[machine].items()], "last_obstacle": self.last_obstacle[machine],
                "closed": [closed_words(s, o) for s, o in self.closed[machine].items()],
                "limits": self.limits, "history": self.history[machine][::-1],
                "running": None if mv is None else
                {**mv.result(), "owner": mv.owner, "left": max(0.0, mv.limits.seconds - (now - mv.started)),
                 "ran": now - mv.started}}
