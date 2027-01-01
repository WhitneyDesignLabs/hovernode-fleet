"""A net may steer (Task 26): the STEERING of net A2 or A3, slowly, a few seconds at a time, with Scott's hand on the handover switch.

Only this mode reads a net, only net A2 or A3 (a file of another net is refused), and only its steering: its throttle is thrown away. The robot goes
forward at one fixed speed (config/pilot.json, never above 0.25 m/s), or slower in a turn. The nets that ride along (shadow.py) are not read here: this has its own copy and its own history.

WHO MAY START IT. Scott alone. The switch "a net may steer" is on the fleet page only, off at every start of the program and whenever drive mode goes off;
chat's face has neither the switch nor a start. From then on the handover switch is the whole control: to the Pi, and the net steers; back, and Scott
drives, at once, by the wheels' own firmware as ever. A stretch that ended by itself is not followed by another before the handover has been seen off again.

THE WAY IT STEERS (Task 27, class Way) is three things Scott sets on the fleet page, for the next stretch on: which net; the gain its steering is multiplied
by, the product held to -1..1; and whether the speed falls in a turn: full up to a steering of `slow_from`, from there in a straight line to 0 at `stand_at`
and above, where the robot turns on the spot. That is by the steering in use, after the gain. Gain 1 and the same speed in turns is the mode of 31 Dec 2026.

HOW THE STEERING BECOMES WHEEL SPEEDS. By the sum the wheels' own firmware makes of Scott's sticks (mix(), from ibusNorm and ibusMix in the node's
ibus.h): left = throttle + gain x steering, right = throttle - gain x steering, each held to -1..1, times top speed x the MIDDLE range's share. The
throttle is the share that gives the fixed speed. bench/mix.py puts recorded sticks through the same mix() and compares with the recorded wheels.
In a sharp turn the inner wheel so turns slowly backwards, as it does under Scott's stick; the robot as a whole never goes backwards.

WHAT ENDS IT, for all four wheels at once (each link asks at every pass, 50 ms): the handover back; enable off; the radio lost; the switch or drive mode
turned off; STOP; a wheel's own stop or fault, its link gone, or a wheel that is pushed and stands; the obstacle stop (sonar.Guard, which knows this mode as a
straight move forward, with the same slowing down but with distances of its own: `ahead_cm` for the front centre sensor, `sides_cm` for the two that are turned out
and see the walls it drives along. That is less guard than a straight has: the sides are Scott's, with the hand on the switch); no new line from the sensor board for 0.3 s, a front sensor without an answer or too
close; the net's answer 0.3 s old or missing; the range switch off MIDDLE; the time limit. Slowed for something ahead, both sides slow by the same share,
so the curve stays the same. What the rule allows is a speed forward: a stretch that is already as slow as that because it turns is not slowed again, and a
turn on the spot, which goes nowhere, keeps its speed. Nothing watches the sides or the rear corners in it: they are Scott's.

A stretch is a Move (moves.py) of its own kind: it sits in the same place, so there is never a stretch and a move at once, and STOP ends it too."""
from __future__ import annotations

import json
import logging
import math
import threading
from dataclasses import dataclass, field, replace
from pathlib import Path

from .drive import C_MAX_S, NET, NEUTRAL, DriveRefused, range_share, switch_on
from .moves import ON_ITS_WAY, PASS_MAX_S, POS_GRACE_S, POS_MAX_S, READY_S, STANDS_S, STEER, TRACE_S, ALIVE_COUNTS, Move
from .protocol import RX_BAD
from .shadow import Inputs, Net, NetError
from .sonar import NAMES, OF_SIDE, SILENT, by_sensor, mm_words

log = logging.getLogger("hovernode_fleet")

LETTERS = ("a2", "a3")                 # the only nets that may steer; the first one at every start of the program
GAINS = (1.0, 1.15, 1.3)               # offered on the page
SPEED_MAX_M_S = 0.25
WHEEL_MAX_TURNS_S = 1.2                # no wheel is ever told more in this mode; at 0.20 m/s the mix itself gives 1.06 at most
LATE_S = 0.3                           # the net's answer, and the sensor board's line: this old at most
START_WAIT_S = 4.0                     # after the handover came on: the wheels come to rest and their nodes get ready
CORRECTION_S = 5.0                     # rows of Scott's driving after he took over from the net are marked for this long
STANDS_TOLD = 0.1                      # turns/s: a wheel told at least this must make way
CHOICES_S = (3, 5, 10, 60)             # time limits offered on the page


class PilotConfigError(ValueError):
    pass


@dataclass(frozen=True)
class Config:
    files: dict                        # letter -> the file
    speed_m_s: float
    seconds: float                     # time limit of one stretch at the start of the program
    steer_gain: float                  # the net's steering is multiplied by this, at the start of the program (Way)
    slow_from: float                   # the speed falls from this steering on, if it is to fall at all (Way)
    stand_at: float                    # and is 0 from this one on
    mix_gain: float                    # the nodes' ibus_steer_gain and ibus_dead_us, which the fleet does not read from them
    dead_us: float
    ahead_cm: float                    # the stop rule's distances in this mode (Task 26 Addition 2): the front centre sensor
    sides_cm: float                    # and the two outer ones, which see the walls it drives along

    @property
    def nears(self) -> dict:
        """The distance each front sensor guards, mm."""
        return {i: round(10 * (self.ahead_cm if NAMES[i] == "front centre" else self.sides_cm)) for i in OF_SIDE["front"]}

    @property
    def rule(self) -> str:
        return f"ahead {self.ahead_cm:g} cm, sides {self.sides_cm:g} cm"

    def going(self, steering: float) -> float:
        """The share of the fixed speed left at this steering, when the speed falls in a turn."""
        return max(0.0, min(1.0, (self.stand_at - abs(steering)) / (self.stand_at - self.slow_from)))


BOUNDS = {"ahead_cm": (20, 40), "sides_cm": (10, 40), "speed_m_s": (0.05, SPEED_MAX_M_S), "seconds": (1, 60), "steer_gain": (1, 1.5),
          "slow_from": (0, 0.9), "stand_at": (0.1, 1), "mix_gain": (0.1, 1), "dead_us": (0, 100)}


def load_config(path: str | Path) -> Config:
    try:
        d = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise PilotConfigError(f"{path}: {e}") from e
    if not isinstance(d, dict) or {k for k in d if not k.startswith("_")} != {"nets", *BOUNDS} or not isinstance(d["nets"], dict) or tuple(d["nets"]) != LETTERS:
        raise PilotConfigError(f"{path}: it must have nets ({', '.join(LETTERS)}) and {', '.join(BOUNDS)}, and nothing else")
    for k, (lo, hi) in BOUNDS.items():
        if isinstance(d[k], bool) or not isinstance(d[k], (int, float)) or not lo <= d[k] <= hi:
            raise PilotConfigError(f"{path}: {k} must be a number from {lo:g} to {hi:g}")
    if d["stand_at"] < d["slow_from"] + 0.1:
        raise PilotConfigError(f"{path}: stand_at must be above slow_from by 0.1 or more")
    return Config(d["nets"], **{k: float(d[k]) for k in BOUNDS})


@dataclass(frozen=True)
class Way:
    """How the net steers: one setting, whole, so that a stretch keeps the one it began with."""
    net: str
    gain: float = 1.0
    slower: bool = False               # in turns

    @property
    def words(self) -> str:
        return f"net {self.net.upper()}, steering x{self.gain:g}, {'slower' if self.slower else 'same speed'} in turns"

    def steering(self, out: float) -> float:
        return max(-1.0, min(1.0, self.gain * out))


# ----------------------------------------------------------------------------------------------- the wheels' own sum
def share(us: float, dead_us: float) -> float:
    """A stick in us as -1..1: the node's ibusNorm."""
    d = us - 1500
    return 0.0 if abs(d) <= dead_us else max(-1.0, min(1.0, (d - math.copysign(dead_us, d)) / (500 - dead_us)))


def mix(throttle: float, steering: float, gain: float) -> tuple[float, float]:
    """(left, right) as shares of the range's top speed, + forward: the node's ibusMix. Steering + is to the right."""
    return tuple(max(-1.0, min(1.0, throttle + s * gain * steering)) for s in (1, -1))


# ----------------------------------------------------------------------------------------------- one stretch
@dataclass
class Stretch(Move):
    """One time the net steers. `speed` is the fixed speed in turns/s, `limits.seconds` its time limit."""
    pilot: object = None
    way: Way | None = None
    full: float = 1.32                 # turns/s at a full stick in MIDDLE
    steering: float | None = None      # the steering in use: the net's answer times the gain
    told: dict = field(default_factory=dict)         # chip -> since when it has been told STANDS_TOLD or more
    nears: dict | None = None          # front sensor -> the distance it guards, mm (sonar.Guard)
    gap_mm: tuple | None = None        # the three front distances when it ended
    seen: bool = False                 # that it has ended has been seen (Pilot._hand)

    @property
    def took(self) -> bool:
        """Whether it was Scott's handover that ended it."""
        return self.why is not None and any(t in self.why for t in ("handover", "radio sticks"))

    @property
    def ask(self) -> str:
        return f"{self.way.words}: {self.speed * self.geometry.circumference_m:.2f} m/s, {self.limits.seconds:g} s at most"

    @property
    def title(self) -> str:
        return f"stretch {self.number}"

    def finish(self, why: str, now: float):
        if self.why is None:
            self.gap_mm = self.pilot.front_mm(now)
        super().finish(why, now)

    def end_words(self) -> str:
        return self.why or "ended"

    def over(self, chip: str, st, now: float) -> str | None:
        p = self.pilot
        with self.lock:
            if self.why is not None:
                return self.why
            w = self.wheels[chip]
            for o in self.wheels.values():
                if now - o.beat > PASS_MAX_S:
                    return f"the link to {o.position} has not come round for {now - o.beat:.1f} s"
            if not p.on:
                return "\"a net may steer\" was turned off"
            why = p.blind(now) or p.range_wrong(st)
            if why:
                return why
            if self.begun is None:
                if now - self.started > READY_S:
                    slow = ", ".join(sorted(o.position for o in self.wheels.values() if not o.ready))
                    return f"{slow} did not take the first v 0 within {READY_S:g} s"
                return None
            if now - self.begun >= self.limits.seconds:
                return f"the time limit of {self.limits.seconds:g} s is up"
            if now - self.begun > POS_GRACE_S and now - w.pos_at > POS_MAX_S and w.speed:
                return f"no new count from {w.position} for {now - w.pos_at:.1f} s"
            since = self.told.get(chip)
            if since is not None:
                stood, lim = now - max(since, w.alive_at), self.limits
                if stood >= lim.pivot_stall_s or stood >= STANDS_S and w.push >= lim.pivot_stall_push_pct:
                    self.no_counts = chip
                    return f"{w.position} was pushed with {w.push:.0f} % and made no way for {stood:.1f} s"
        return None

    def speed_for(self, chip: str, st, now: float) -> float:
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
            v = self._told(w.position, now)
            if abs(v) >= STANDS_TOLD:
                self.told.setdefault(chip, now)
            else:
                self.told.pop(chip, None)
            if not w.trace or now - self.begun - w.trace[-1][0] >= TRACE_S - 0.005:
                w.trace.append([round(now - self.begun, 2), round(self.metres(w, w.travel) * 1000), round(w.going, 3), round(v, 3),
                                round(m[1], 1) if m is not None else None])
            w.speed = abs(v)
            return v

    def _told(self, position: str, now: float) -> float:
        """Under the lock: this wheel's speed now, turns/s, + forward. Up gently at the start; slowed for something ahead by the same share on both sides, as far
        as it goes faster forward than that allows."""
        got = self.pilot.answer
        if got is None:
            return 0.0                                               # `blind` ends it in this same pass
        cfg, lim = self.pilot.cfg, self.limits
        self.steering = s = self.way.steering(got[0])
        ahead = self.speed * (cfg.going(s) if self.way.slower else 1.0)
        left, right = mix(ahead / self.full, share(1500 + 500 * s, cfg.dead_us), cfg.mix_gain)
        slow = min(1.0, (lim.crawl_turns_s + lim.speed_up_turns_s2 * (now - self.begun)) / self.speed, self.cap / ahead if ahead else 1.0)
        v = (left if position in self.geometry.left else right) * self.full * slow
        # what the node would take as neutral is told as 0: it does the same with a stick there, and drive.blocked ends a drive for it
        return 0.0 if abs(v) <= NEUTRAL * self.full * 1.1 else round(max(-self.top, min(self.top, v)), 3)

    def result(self) -> dict:
        with self.lock:
            rows = {w.position: {"ask_m": 0.0, "did_m": self.metres(w, w.travel), "error_m": 0.0, "error_counts": 0, "known": not w.gone,
                                 "after_m": self.metres(w, w.travel - w.at_end) if w.at_end is not None else 0.0}
                    for w in sorted(self.wheels.values(), key=lambda w: self.geometry.wheels.index(w.position))}
            did = {p: r["did_m"] for p, r in rows.items()}
            mean = {s: sum(did[p] for p in ps) / len(ps) for s, ps in (("left", self.geometry.left), ("right", self.geometry.right))}
            begun = self.begun if self.begun is not None else self.ended
            return {"number": self.number, "machine": self.machine, "kind": self.kind, "amount": self.amount, "speed": self.speed, "who": self.who,
                    "ask": self.ask, "wall": self.wall, "why": self.why, "route": None, "title": self.title, "wheels": rows, "mean_m": sum(mean.values()) / 2,
                    "angle_deg": self.geometry.angle_deg(did), "seconds": max(0.0, self.ended - begun) if self.ended is not None else 0.0, "gap_mm": self.gap_mm,
                    "spread_m": 0.0, "last_wheel": "", "left_right_m": mean["left"] - mean["right"], "short_m": None}


def gap_words(mm: tuple | None) -> str:
    return "not known" if mm is None else ", ".join(f"{n} {mm_words(v)}" for n, v in zip(("left", "centre", "right"), mm))


# ----------------------------------------------------------------------------------------------- the mode
class Pilot:
    """The switch, the handover watched, the net's answers row by row. `answer` is replaced whole: the links read it without a lock."""

    def __init__(self, fleet, machine: str, nets: dict, cfg: Config):
        if tuple(nets) != LETTERS or any(n.letter != k or n.rate is not None for k, n in nets.items()) or len({n.made for n in nets.values()}) != 1:
            raise NetError(f"{', '.join(n.file for n in nets.values())}: only net A2 and net A3 may steer")
        self.fleet, self.machine, self.own, self.cfg, self.made = fleet, machine, nets, cfg, nets[LETTERS[0]].made
        self.way = Way(LETTERS[0], cfg.steer_gain)    # for the next stretch on; the page sets it
        self.on, self.seconds = False, cfg.seconds
        self.answer: tuple | None = None              # (the net's steering, when, which net)
        self.inputs, self.row_at = Inputs(self.made), None
        self.hand: str | None = None                  # "scott" | "pi" by the handover switch at all four wheels; None: they do not agree, or cannot be read
        self.off_seen = False                         # the handover has been seen off since the last stretch, or since the switch here went on
        self.asked: float | None = None               # the handover came on then, and the stretch has not begun yet
        self.refused = ""                             # why it did not begin
        self.stretch: Stretch | None = None           # the running one
        self.last: dict | None = None                 # how the last one ended
        self.owed: str | None = None                  # a stretch ended and Scott has not driven since: what the rows of his driving are to be marked
        self.mark: tuple | None = None                # (until, the mark)
        self.lock = threading.RLock()                 # may be held when moves.lock is taken, never the other way round

    # ------------------------------------------------------------------ the page's switch
    def set_on(self, on: bool):
        with self.lock:
            on = bool(on) and self.fleet.drive_on      # the second switch, never the first
            if on == self.on:
                return
            self.on, self.off_seen, self.asked, self.refused = on, False, None, ""
            self.fleet.machine_event(self.machine, f"A NET MAY STEER: {'ON' if on else 'off'} (switched on the page)" + (
                f": {self.way.words}, {self.cfg.speed_m_s:.2f} m/s, {self.seconds:g} s at most, stop rule: {self.cfg.rule}" if on else ""))

    def set_seconds(self, seconds):
        with self.lock:
            if seconds in CHOICES_S and seconds != self.seconds:
                self.seconds = float(seconds)
                self.fleet.machine_event(self.machine, f"a net may steer: {self.seconds:g} s at most from the next stretch on (set on the page)")

    def set_way(self, net: str | None = None, gain: float | None = None, slower: bool | None = None):
        """What is not given stays. Only what the page offers is taken."""
        with self.lock:
            w = Way(self.way.net if net is None else net, self.way.gain if gain is None else gain, self.way.slower if slower is None else bool(slower))
            if w != self.way and w.net in LETTERS and w.gain in (*GAINS, self.cfg.steer_gain):
                self.way = w
                self.fleet.machine_event(self.machine, f"a net may steer: {w.words}, from the next stretch on (set on the page)")

    # ------------------------------------------------------------------ the net's answer, with every row of the finer recording
    def row(self, d: dict, now: float) -> dict:
        """The newest row goes into the net; what comes back is written into that row. Whatever goes wrong: no answer, which ends a stretch, and the row is written."""
        try:
            mv = self.stretch
            net = (self.way if mv is None else mv.way).net                           # a running stretch keeps the net it began with
            if self.row_at is None or now - self.row_at > LATE_S:
                self.inputs, self.answer = Inputs(self.made), None           # the history looks back by rows: after a gap it starts anew
            self.row_at = now
            x = self.inputs.row(d)
            a = self.own[net].out(x)[0] if x is not None and d.get("s") else None
            self.answer = (max(-1.0, min(1.0, a)), now, net) if a is not None and math.isfinite(a) else None
        except Exception:  # noqa: BLE001
            log.exception("the net that may steer failed in this row")
            self.answer = None
        try:
            return {"by": self._by(now)}
        except Exception:  # noqa: BLE001
            log.exception("who steers could not be written into this row")
            return {}

    def _by(self, now: float) -> list:
        with self.lock:
            self._hand(now)
            mv = self.fleet.all_moves.running.get(self.machine)
            if mv is not None and mv.why is None and mv.begun is not None:
                return ["net", None if mv.steering is None else round(mv.steering, 4), None] if mv.kind == STEER else ["pi", None, None]
            if self.hand != "scott":
                return [None, None, None]
            return ["scott", None, self.mark[1] if self.mark is not None and now <= self.mark[0] else None]

    # ------------------------------------------------------------------ what may be driven
    def _nodes(self) -> list:
        return [st for ns in self.fleet.all_moves.nodes_of(self.machine).values() for st in ns]

    def _hand(self, now: float):
        """Who has the wheels by the handover switch, as all of them see it. Going to Scott after a stretch: his next 5 s are corrections."""
        sts = [st for st in self._nodes() if st.connected]
        seen = {(switch_on(st), st.src == "usb") if st.c_at is not None and now - st.c_at <= C_MAX_S and st.rx not in RX_BAD else None for st in sts}
        self.hand = {frozenset({(True, True)}): "pi", frozenset({(False, False)}): "scott"}.get(frozenset(seen))
        mv = self.stretch
        if mv is not None and mv.why is not None and not mv.seen:       # at once, not when it is written down: that waits for the wheels to rest
            mv.seen, self.owed = True, "correction" if mv.took else "after"
        if self.hand == "scott":
            self.off_seen, self.asked = True, None
            if self.owed is not None:
                self.mark, self.owed = (now + CORRECTION_S, self.owed), None

    def front_mm(self, now: float) -> tuple | None:
        v = self.fleet.sonar.view(now) if self.fleet.sonar is not None else None
        return None if v is None or v["mm"] is None else tuple(v["mm"][i] for i in OF_SIDE["front"])

    def blind(self, now: float) -> str | None:
        """Why the net or the sensors cannot be gone by now."""
        s, a = self.fleet.sonar, self.answer
        if s is None or s.at is None or now - s.at > LATE_S:
            return f"no new line from the distance sensors for {LATE_S:g} s"
        for i in OF_SIDE["front"]:
            if s.mm[i] == SILENT:
                return f"{by_sensor(i)} gives no answer"
            if s.close[i]:
                return f"something is too close to {by_sensor(i)}"
        if a is None:
            return "the net gives no answer"
        return f"the net's answer is late ({now - a[1]:.1f} s)" if now - a[1] > LATE_S else None

    def range_wrong(self, st) -> str | None:
        mid, now = st.cfg.get("range_mid"), range_share(st)
        return None if mid is not None and now == mid else "the speed range is not MIDDLE: the net's curves would come out wrong"

    def refusal(self, now: float) -> str | None:
        """Why no stretch would begin now, but for the wheels themselves (Moves.refusal)."""
        g = self.fleet.guard
        if not self.on or not self.fleet.drive_on:
            return "\"a net may steer\" is off"
        if (a := self.answer) is not None and a[2] != self.way.net:
            return "the net gives no answer"          # the other one has just been chosen: with the next row
        if g is None or not g.on:
            return "the stop rule is off"
        if set(g.sonar.guarded("front")) != set(OF_SIDE["front"]):
            return "not all three front sensors watch"
        return self.blind(now) or g.blocked(self.cfg.nears, now) or next((why for st in self._nodes() if (why := self.range_wrong(st))), None)

    # ------------------------------------------------------------------ ten times a second, from the fleet's own thread
    def step(self, now: float):
        with self.lock:
            if self.on and not self.fleet.drive_on:
                self.set_on(False)
            self._hand(now)
            if not self.on or self.stretch is not None:
                return
            if self.hand == "pi" and self.off_seen:   # it has just come on: once, until it has been off again
                self.off_seen, self.asked, self.refused = False, now, ""
            if self.asked is None:
                return
            why = self._begin(now)
            if why is None:
                self.asked, self.refused = None, ""
            elif not why.endswith((*ON_ITS_WAY, "the net gives no answer")) or now - self.asked > START_WAIT_S:
                self.asked, self.refused = None, why
                self.fleet.machine_event(self.machine, f"the net does not steer: {why}. Handover back and on again tries anew")
            else:
                self.refused = why

    def _begin(self, now: float) -> str | None:
        why, m = self.refusal(now), self.fleet.all_moves
        if why:
            return why
        geo = m.geometries[self.machine]
        speed = self.cfg.speed_m_s / geo.circumference_m
        fulls = {round((st.cfg.get("speed_max") or 0) * (range_share(st) or 0), 4) for st in self._nodes()}
        if len(fulls) != 1:
            return "the four wheels do not have the same top speed"
        full = fulls.pop()
        top = round(speed + self.cfg.mix_gain * full, 3)
        if top > WHEEL_MAX_TURNS_S or speed > full:
            return f"a full steering would ask a wheel for {top:g} turns/s, and {WHEEL_MAX_TURNS_S:g} is the most here"

        way = self.way

        def make(number: int, wall: float) -> Stretch:
            return Stretch(number, self.machine, STEER, 1.0, speed, "the net", NET, now, wall, replace(m.limits, seconds=self.seconds), geo, None, top, pilot=self, way=way, full=full, nears=self.cfg.nears)
        try:
            self.stretch = m.start_stretch(make, self.machine, top)
        except DriveRefused as e:
            return str(e)
        self.last = None
        self.fleet.machine_event(self.machine, f"{self.stretch.title}: {self.stretch.ask}: started. Net {self.own[way.net].sha}; stop rule: {self.cfg.rule}; no wheel above {top:g} turns/s")
        return None

    def ended(self, mv: Stretch, d: dict, now: float):
        """The stretch has been written down (Moves._step_moves)."""
        with self.lock:
            self._hand(now)
            self.last, self.stretch = {**d, "took": mv.took, "stood_mm": self.front_mm(now)}, None
        self.fleet.machine_event(self.machine, f"{mv.title}: ended after {d['seconds']:.1f} s: {mv.why}. Front sensors then: {gap_words(d['gap_mm'])}; "
                                               f"standing: {gap_words(self.last['stood_mm'])}")

    # ------------------------------------------------------------------ for the two pages
    def status(self, now: float) -> dict | None:
        """What both pages show; None: the switch is off. who: NET, YOU, WAIT (it is about to begin) or STANDS."""
        if not self.on:
            return None
        mv = self.stretch
        last = {"took": mv.took, "why": mv.why} if mv is not None and mv.why is not None else self.last
        who = "NET" if mv is not None and mv.why is None else "YOU" if self.hand == "scott" else "WAIT" if self.asked is not None else "STANDS"
        why = "" if last is None else "you took over" if last["took"] else last["why"]
        return {"who": who, "why": why, "not": self.refused, "rule": f"Stop rule: {self.cfg.rule}. The sides are Scott's.", "seconds": self.seconds, "way": (self.way if mv is None else mv.way).words,
                "left": round(max(0.0, mv.limits.seconds - (now - (mv.begun or now))), 1) if who == "NET" else None}


def attach(fleet, path: str | Path) -> Pilot | None:
    """The mode of config/pilot.json for the one machine that has moves. Anything wrong: the mode is not there, and the program runs as before."""
    try:
        cfg = load_config(path)
        m = fleet.all_moves
        if m is None or len(m.geometries) != 1 or fleet.recorder is None or fleet.rows_hz != 10:
            raise PilotConfigError("it needs one machine with moves, and its recording with ten rows a second")
        fleet.pilot = Pilot(fleet, next(iter(m.geometries)), {k: Net(v) for k, v in cfg.files.items()}, cfg)
    except (PilotConfigError, NetError, OSError, ValueError, KeyError, TypeError, AttributeError, IndexError) as e:
        log.error("NO NET MAY STEER: %s", e)
        return None
    log.warning("A NET MAY STEER once Scott turns it on, on the page: %s, %.2f m/s, %g s at most. Off now", ", ".join(f"net {k.upper()} {n.sha}" for k, n in fleet.pilot.own.items()), cfg.speed_m_s, cfg.seconds)
    return fleet.pilot
