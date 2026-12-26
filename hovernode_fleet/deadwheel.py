"""The dead-encoder cross-check (Task 10 Part B): a wheel is pushed and shows no counts while others of its machine turn.

One node cannot tell "no encoder" from "stuck": both are a pushed wheel with no counts. The fleet sees the other
wheels. Pure rules, no port and no thread: Fleet.watch_once() feeds it NodeStates and acts on what it answers.
The numbers and their reasons are in config/deadwheel.json. It warns; it never sends anything to a node.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, fields
from pathlib import Path

SAMPLE_MAX_S = 1.0        # a push or speed older than this says nothing (R lines come every 0.5 s while a loop runs)
STEP_MAX_S = 0.6          # one sample never adds more than this (R lines come every 0.5 s; L lines 50 a second)
OTHERS_HOLD_S = 1.0       # a wheel counts as turning this long after it was last seen to turn
GAVE_UP_CODES = (5, 20)   # the stall guard; stalled at the driving limit
GAVE_UP_PUSHED_S = 0.5    # ... and the fleet itself saw it pushed at least this long
ADVICE = "Enable OFF before lifting the robot or reaching near that wheel."


class RuleError(ValueError):
    pass


@dataclass(frozen=True)
class Rule:
    push_pct: float = 5.0
    seconds: float = 3.0
    node_gave_up: bool = True
    counts_alive: int = 4
    counts_clear: int = 33
    others_turning: int = 2
    turning_turns_s: float = 0.05


RANGES = {"push_pct": (1, 50), "seconds": (0.5, 30), "counts_alive": (2, 50), "counts_clear": (4, 1000),
          "others_turning": (1, 10), "turning_turns_s": (0.01, 1)}


def load_rule(path: str | Path) -> Rule:
    """Raises RuleError on anything that is not exactly right. The program then uses the numbers above and says so:
    a bad file must not switch a warning off."""
    try:
        d = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise RuleError(f"{path}: {e}") from e
    if not isinstance(d, dict):
        raise RuleError(f"{path}: not an object")
    d = {k: v for k, v in d.items() if not k.startswith("_")}
    unknown = set(d) - {f.name for f in fields(Rule)}
    if unknown:
        raise RuleError(f"{path}: not known: {', '.join(sorted(unknown))}")
    for k, v in d.items():
        if k == "node_gave_up":
            if not isinstance(v, bool):
                raise RuleError(f"{path}: {k} must be true or false")
            continue
        lo, hi = RANGES[k]
        whole = k in ("counts_alive", "counts_clear", "others_turning")
        if isinstance(v, bool) or not isinstance(v, int if whole else (int, float)) or not lo <= v <= hi:
            raise RuleError(f"{path}: {k} must be a {'whole ' if whole else ''}number from {lo} to {hi}")
    return Rule(**d)


@dataclass
class Track:
    """What one wheel has done since its last counts."""
    pos: int                    # the count at which the time started
    life: tuple                 # (restarts, attached_at): after a restart or a new attach the count starts elsewhere
    at: float                   # the newest sample counted
    stops: int | None
    pushing: bool = False       # it said "pushed": time counts from one sample to the next, never past the last one
    pushed_s: float = 0.0
    mark_pos: int | None = None     # the count when the mark went up


class Watch:
    def __init__(self, rule: Rule | None = None):
        self.rule = rule or Rule()
        self.tracks: dict[str, Track] = {}
        self.turned: dict[str, float] = {}      # chip -> when it was last seen turning

    def forget(self, chip: str):
        """The operator cleared the mark: start again from nothing."""
        self.tracks.pop(chip, None)

    def step(self, now: float, states: list) -> list[tuple[str, str, str]]:
        """One look at every NodeState. Returns [(chip, "mark" or "clear", text)]."""
        r, out = self.rule, []
        seen = {}
        for st in states:
            m = st.motion(now, SAMPLE_MAX_S) if st.connected and st.iface_ok else None
            if m is None or m[0] is None:
                if st.chip in self.tracks:
                    self.tracks[st.chip].pushing = False
                continue
            seen[st.chip] = m
            if m[2] >= r.turning_turns_s:
                self.turned[st.chip] = now
        for st in states:
            if st.chip not in seen or not st.machine:
                continue
            pos, push, _, at = seen[st.chip]
            life = (st.restarts, st.attached_at)
            tr = self.tracks.get(st.chip)
            if tr is None or tr.life != life:
                self.tracks[st.chip] = Track(pos, life, at, st.stops, mark_pos=pos if st.dead else None)
                continue
            dt = min(at - tr.at, STEP_MAX_S) if tr.pushing and push >= r.push_pct else 0.0
            tr.at, tr.pushing = at, push >= r.push_pct
            if st.dead:
                if tr.mark_pos is None:
                    tr.mark_pos = pos
                if abs(pos - tr.mark_pos) >= r.counts_clear:
                    out.append((st.chip, "clear", "it has shown counts again"))
                    self.tracks[st.chip] = Track(pos, life, at, st.stops)
                tr.stops = st.stops
                continue
            if abs(pos - tr.pos) >= r.counts_alive:
                tr.pos, tr.pushed_s = pos, 0.0
            others = sum(1 for o in states if o.chip != st.chip and o.machine == st.machine and
                         now - self.turned.get(o.chip, -1e9) <= OTHERS_HOLD_S)
            stopped = tr.stops is not None and st.stops is not None and st.stops > tr.stops
            tr.stops = st.stops
            if others >= r.others_turning:
                tr.pushed_s += dt
            why = None
            if tr.pushed_s >= r.seconds:
                why = f"for {r.seconds:g} s"
            # pushed_s only grew while the others turned, so they need not turn still when the node's stop is heard:
            # an idle node sends its R line only every 2 s, and a driver lets go of the stick
            elif r.node_gave_up and stopped and st.stop in GAVE_UP_CODES and tr.pushed_s >= GAVE_UP_PUSHED_S:
                why = f"until its own node gave up (stop code {st.stop})"
            if why:
                who = st.position or st.name or st.chip[-5:]
                tr.mark_pos = pos
                out.append((st.chip, "mark", f"{who}: pushed but no counts {why}: encoder or stuck wheel. {ADVICE}"))
        return out
