"""Bounded moves for a whole machine (Task 12): `straight` a distance, `pivot` an angle, `stop`. Nothing else.

The page and the MCP face ask for the same object through the same function (Moves.start), so both meet the same checks.
A move has a distance or an angle, a speed and a time limit, each under config/moves.json; more is refused, never clipped.

How it runs. Every wheel gets its own share of travel, in counts of its own encoder, and its own Drive (drive.py) on its
own link, so the sender, the 250 ms and every stop condition are Task 9's. Each link works out its own speed from its own
count at every pass (`Move.speed_for`): the asked speed, then down a braking curve to a crawl, then 0. It never reverses.
The four links share one Move. The first link that finds a reason to stop ends it for all four (`Move.finish`), and each
of the others sends its own `x` at its next pass, 50 ms at most. Behind that stands each node's own 1 s watchdog, and in
front of it the transmitter: handover off, enable off or radio lost stops each wheel in its own node.

Nothing here opens a port or makes a line.
"""
from __future__ import annotations

import json
import math
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

from .drive import BEAT_MAX_S, CHAT, Drive, DriveRefused, NEUTRAL, range_share

KINDS = ("straight", "pivot")
MOVES_KEPT = 10
PASS_MAX_S = 0.8         # a link that has not come round for this long is stuck: the others stop
POS_MAX_S = 0.5          # while a wheel is being driven its count must be this new (L lines come 50 a second)
POS_GRACE_S = 1.0        # but not in the first second: the L lines start with the speed loop
SETTLE_S = 2.0           # after the last wheel was told 0: this long at most until the wheels are still
CLOSE_S = 3.0            # after the end: this long at most for the last counts before the move is written down


class MoveConfigError(ValueError):
    pass


# ----------------------------------------------------------------------------------------------- limits and geometry
def _number(d: dict, key: str, lo: float, hi: float, where) -> float:
    v = d.get(key)
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not lo <= v <= hi:
        raise MoveConfigError(f"{where}: {key} must be a number from {lo:g} to {hi:g}")
    return float(v)


# key: (smallest, largest) a config file may say. The first four are Scott's limits of 27 Dec 2026: a file can only lower them.
LIMIT_KEYS = {"speed_turns_s": (0.05, 0.5), "distance_m": (0.05, 2.0), "angle_deg": (5, 180), "seconds": (1, 30),
              "min_speed_turns_s": (0.03, 0.5), "min_distance_m": (0.01, 0.5), "min_angle_deg": (1, 45),
              "quiet_after_attach_s": (10, 120), "slow_down_turns_s2": (0.05, 1.0), "crawl_turns_s": (0.03, 0.2),
              "lead_s": (0.0, 0.5), "past_m": (0.02, 0.3)}


@dataclass(frozen=True)
class Limits:
    speed_turns_s: float = 0.5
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
    scrub: float                 # tyre travel really needed for a pivot / the travel by plain geometry
    left: tuple
    right: tuple

    @property
    def wheels(self) -> tuple:
        return self.left + self.right

    def pivot_travel_m(self, angle_deg: float) -> float:
        """How far each tyre goes for this angle: the left ones back and the right ones forward for a plus angle."""
        return math.radians(angle_deg) * self.track_m / 2 * self.scrub

    def angle_deg(self, left_m: float, right_m: float) -> float:
        """What the wheels say the machine turned, + is left. Not a measured heading."""
        return math.degrees((right_m - left_m) / (self.track_m * self.scrub))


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
    return Geometry(d["machine"], _number(g, "tyre_circumference_m", 0.05, 5, path), _number(g, "track_m", 0.05, 5, path),
                    _number(g, "scrub", 0.5, 3, path), tuple(left), tuple(right))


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
    speed: float = 0.0           # turns/s last worked out, magnitude
    zero: bool = False           # it has been told 0: it is there
    gone: bool = False           # its link was lost: the count is the last one known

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
    wheels: dict[str, Wheel] = field(default_factory=dict)      # chip -> Wheel
    why: str | None = None       # why it ended; None while it runs
    ended: float | None = None
    zero_at: float | None = None
    lock: threading.Lock = field(default_factory=threading.Lock)

    @property
    def ask(self) -> str:
        return ask_words(self.kind, self.amount, self.speed)

    def finish(self, why: str, now: float):
        """End it for all four wheels. The first reason is the one that is kept."""
        with self.lock:
            if self.why is None:
                self.why, self.ended = why, now

    def _counts(self, m: float, w: Wheel) -> float:
        return m / self.geometry.circumference_m * w.cpr

    def over(self, chip: str, st, now: float) -> str | None:
        """A reason of the move itself to stop, looked for by each link at every pass after its own reasons. Under the
        link's lock. "done" when every wheel was told 0 and this one is seen at rest."""
        with self.lock:
            if self.why is not None:
                return self.why
            w = self.wheels[chip]
            if now - self.started >= self.limits.seconds:
                return f"the time limit of {self.limits.seconds:g} s for one move is up"
            for o in self.wheels.values():
                if now - o.beat > PASS_MAX_S:
                    return f"the link to {o.position} has not come round for {now - o.beat:.1f} s"
            if not w.zero and now - self.started > POS_GRACE_S and now - w.pos_at > POS_MAX_S:
                return f"no new count from {w.position} for {now - w.pos_at:.1f} s"
            past = self._counts(self.limits.past_m, w)
            if w.done - abs(w.ask) > past:
                return f"{w.position} went {self.limits.past_m:g} m past its target"
            if w.done < -past:
                return f"{w.position} turned {self.limits.past_m:g} m the wrong way"
            if all(o.zero for o in self.wheels.values()):
                if self.zero_at is None:
                    self.zero_at = now
                if st.at_rest(now) and st.r_at > self.zero_at and now - self.zero_at > 0.3 or \
                        now - self.zero_at > SETTLE_S:
                    return "done"
        return None

    def speed_for(self, chip: str, st, now: float) -> float:
        """This wheel's speed now, turns/s in the machine's sign, from its newest count."""
        m = st.motion(now, 5.0)
        with self.lock:
            w = self.wheels[chip]
            w.beat = now
            if m is not None and m[3] > w.pos_at:
                w.pos, w.pos_at = m[0], m[3]
            left = (abs(w.ask) - w.done) / w.cpr                     # turns still to go
            going = m[2] if m is not None else 0.0
            if w.zero or left <= going * self.limits.lead_s or left <= 0:
                w.zero, w.speed = True, 0.0
            else:
                v = math.sqrt(2 * self.limits.slow_down_turns_s2 * left)
                w.speed = max(min(self.speed, v), self.limits.crawl_turns_s)
            return round(math.copysign(w.speed, w.ask), 3) if w.speed else 0.0

    # ------------------------------------------------------------------ what it did
    def metres(self, w: Wheel, counts: int) -> float:
        return counts / w.cpr * self.geometry.circumference_m

    def result(self) -> dict:
        with self.lock:
            rows = {}
            for w in sorted(self.wheels.values(), key=lambda w: self.geometry.wheels.index(w.position)):
                rows[w.position] = {"ask_m": self.metres(w, w.ask), "did_m": self.metres(w, w.travel),
                                    "error_m": self.metres(w, w.done - abs(w.ask)), "error_counts": w.done - abs(w.ask),
                                    "known": not w.gone}
            mean = {s: sum(rows[p]["did_m"] for p in ps) / len(ps)
                    for s, ps in (("left", self.geometry.left), ("right", self.geometry.right))}
            d = {"number": self.number, "machine": self.machine, "kind": self.kind, "amount": self.amount, "speed": self.speed,
                 "who": self.who, "ask": self.ask, "wall": self.wall, "why": self.why,
                 "seconds": (self.ended if self.ended is not None else self.started) - self.started, "wheels": rows,
                 "mean_m": sum(mean.values()) / 2, "angle_deg": self.geometry.angle_deg(mean["left"], mean["right"])}
        return d


def ask_words(kind: str, amount: float, speed: float) -> str:
    if kind == "straight":
        return f"straight {amount:+.2f} m at {speed:.2f} turns/s"
    return f"pivot {amount:+.0f}° at {speed:.2f} turns/s"


def did_words(d: dict) -> str:
    """What the wheels say was done, in one line. A heading is never claimed."""
    if d["kind"] == "straight":
        return f"asked {d['amount']:+.3f} m, wheels say {d['mean_m']:+.3f} m on average"
    return f"asked {d['amount']:+.0f}°, wheels say {d['angle_deg']:+.0f}°, true heading not measured"


def so_far_words(d: dict) -> str:
    """While it runs: no error yet."""
    return " · ".join(f"{p} {w['did_m']:+.2f} m of {w['ask_m']:+.2f}" for p, w in d["wheels"].items())


def wheel_words(d: dict) -> str:
    return " · ".join(f"{p} {w['did_m']:+.3f} m of {w['ask_m']:+.3f} (error {w['error_m'] * 1000:+.0f} mm"
                      f"{'' if w['known'] else ', LAST COUNT BEFORE ITS LINK WAS LOST'})" for p, w in d["wheels"].items())


# ----------------------------------------------------------------------------------------------- the coordinator
class Moves:
    """The moves of every machine that has a geometry. Made by the fleet only when --drive is on."""

    def __init__(self, fleet, limits: Limits, geometries: dict[str, Geometry]):
        self.fleet, self.limits, self.geometries = fleet, limits, geometries
        self.lock = threading.Lock()                      # one start at a time
        self.running: dict[str, Move] = {}
        self.history: dict[str, list] = {m: [] for m in geometries}      # oldest first; replaced whole, never changed
        self.chat_may: dict[str, bool] = {m: False for m in geometries}      # off at every start of the program
        self.count = 0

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
        if speed > lim.speed_turns_s:
            raise DriveRefused(f"speed {speed:g} turns/s is above the limit of {lim.speed_turns_s:g} turns/s")
        if speed < lim.min_speed_turns_s:
            raise DriveRefused(f"speed {speed:g} turns/s is under the smallest of {lim.min_speed_turns_s:g} turns/s")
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

    def seconds_needed(self, metres: float, speed: float, circumference: float) -> float:
        """About how long it takes: at the speed, then down the braking curve."""
        turns, a = abs(metres) / circumference, self.limits.slow_down_turns_s2
        ramp = speed * speed / (2 * a)
        return (turns - ramp) / speed + speed / a if turns > ramp else math.sqrt(2 * turns / a)

    def nodes_of(self, machine: str) -> dict[str, list]:
        out: dict[str, list] = {}
        for st in list(self.fleet.nodes.values()):
            if st.machine == machine and st.position in self.geometries[machine].wheels:
                out.setdefault(st.position, []).append(st)
        return out

    def refusal(self, machine: str, now: float, speed: float | None = None) -> str | None:
        """Why a move of this machine would be refused now, whatever its size; None if it would be taken."""
        g = self.geometries.get(machine)
        if g is None:
            return f"{machine or 'this machine'} has no geometry: it has no moves"
        if machine in self.running:
            return "a move is running: one at a time"
        nodes = self.nodes_of(machine)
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

    def _start(self, kind, amount, speed, who, owner, machine) -> dict:
        fleet, now = self.fleet, self.fleet.clock()
        if kind not in KINDS:
            raise DriveRefused("a move is straight or pivot")
        if machine not in self.geometries:
            raise DriveRefused(f"{machine} has no geometry: it has no moves")
        if owner == CHAT and not self.chat_may[machine]:
            raise DriveRefused("the switch \"chat may ask\" is off: Scott turns it on, on the page")
        amount, speed = self._numbers(kind, amount, speed)
        g = self.geometries[machine]
        travel = self._travel(g, kind, amount)
        need = self.seconds_needed(next(iter(travel.values())), speed, g.circumference_m)
        if need > self.limits.seconds:
            raise DriveRefused(f"it would take about {need:.0f} s, and the limit for one move is {self.limits.seconds:g} s: "
                               f"ask for less, or for a higher speed")
        if owner != CHAT and now - fleet.beats.get(owner, -math.inf) > BEAT_MAX_S:
            raise DriveRefused("this page is not being heard from")
        with self.lock:
            why = self.refusal(machine, now, speed)
            if why:
                raise DriveRefused(why)
            states = {p: ns[0] for p, ns in self.nodes_of(machine).items()}
            links = [fleet.links[states[p].chip] for p in sorted(states, key=lambda p: states[p].chip)]
            for p, st in states.items():
                lim = fleet.drive_limit(st.chip)
                if lim is None or speed > lim:
                    raise DriveRefused(f"{p}: config/drive.json allows " + (f"{lim:g} turns/s" if lim else "it no speed"))
            self.count += 1
            mv = Move(self.count, machine, kind, amount, speed, who, owner, now, time.time(), self.limits, g)
            for link in links:                 # all four locks, always in the order of the chip ids; the links take only their own
                link.dlock.acquire()
            try:
                for link in links:             # asked once more, now that nothing can come between
                    st = link.state
                    with link.lock:
                        why = ("it is being driven or stopped" if link.drive is not None or link.stop_asked is not None else
                               link.drive_blocked(now) or self._wheel_refusal(g, st.position, st, now, speed))
                        if why:
                            raise DriveRefused(f"{st.position}: {why}")
                        ask = round(travel[st.position] / g.circumference_m * st.cpr)
                        mv.wheels[st.chip] = Wheel(st.position, st.chip, st.machine_factor(), st.cpr, ask, st.pos, st.pos,
                                                   st.r_at, now)
                for link in links:
                    st = link.state
                    link.node_refused = link.node_stopped = None
                    link.drive = Drive(0.0, 0.0, owner, st.stops, st.restarts, now, move=mv)
                self.running[machine] = mv          # last: step() ends a move whose links do not carry it
            finally:
                for link in links:
                    link.dlock.release()
        fleet.machine_event(machine, f"move {mv.number}: {who} asked {mv.ask}: started, about {need:.0f} s")
        return {"number": mv.number, "ask": mv.ask, "seconds": need, "machine": machine}

    def stop(self, who: str, machine: str | None = None) -> str:
        """STOP: ends the move and sends one `x` to every wheel of the machine, also when no move is running."""
        machine = machine or self.only_machine()
        if machine not in self.geometries:
            raise DriveRefused(f"{machine} has no moves")
        mv = self.running.get(machine)
        why = f"STOP from {who}"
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
                + ("" if mv is not None else "; no move was running"))
        self.fleet.machine_event(machine, text)
        return text

    def set_chat(self, machine: str, on: bool):
        """The page's switch. Off also ends a move that chat asked for."""
        on = bool(on)
        if self.chat_may.get(machine) in (None, on):
            return
        self.chat_may[machine] = on
        self.fleet.machine_event(machine, f"chat may ask for moves: {'ON' if on else 'off'} (switched on the page)")
        mv = self.running.get(machine)
        if not on and mv is not None and mv.owner == CHAT:
            mv.finish("the switch \"chat may ask\" was turned off", self.fleet.clock())

    # ------------------------------------------------------------------ looking after a running one
    def step(self, now: float):
        """Ten times a second from the fleet's own thread: a link that is gone ends the move; an ended one is written down
        once its wheels are still."""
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
                        w.pos, w.pos_at = m[0], m[3]
                still = still and rest and (link.drive is None or link.drive.move is not mv)
            if still or now - mv.ended > CLOSE_S:
                d = mv.result()
                d["still"] = still
                self.history[machine] = (self.history[machine] + [d])[-MOVES_KEPT:]
                del self.running[machine]
                self.fleet.machine_event(machine, f"move {mv.number}: {mv.who} asked {mv.ask}: ended after {d['seconds']:.1f} s: "
                                                  f"{mv.why}. {did_words(d)}. {wheel_words(d)}" +
                                         ("" if still else ". NOT EVERY WHEEL WAS SEEN AT REST YET"))

    # ------------------------------------------------------------------ for the page and the MCP face
    def view(self, machine: str) -> dict:
        now = self.fleet.clock()
        mv = self.running.get(machine)
        return {"machine": machine, "chat_may": self.chat_may[machine], "refusal": self.refusal(machine, now),
                "limits": self.limits, "history": self.history[machine][::-1],
                "running": None if mv is None else
                {**mv.result(), "owner": mv.owner, "left": max(0.0, mv.limits.seconds - (now - mv.started)),
                 "ran": now - mv.started}}
