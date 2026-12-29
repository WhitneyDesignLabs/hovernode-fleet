"""A FLOOR for four stand-in wheels (Task 14, Addition 3): what a pivot on the floor costs each wheel, in push. IT IS NOT PHYSICS.

The stand-ins' own wheels follow their target whatever the load, as wheels in the air nearly do. On the floor they do not: in a pivot four
tyres are scrubbed sideways, each needs 5 to 11 % push, some stand still for 1 to 2 s until their speed loop has wound up enough, then jump.
This gives each stand-in the node's own speed loop (node-fw-v2.ino loopStep: feed-forward, PI, bleed) with the gains saved on that wheel, and
a load in the same unit as its push:
  stands:  it breaks loose when the push passes `drag` + HOLD
  turns:   its speed goes to (push - drag) / slope
  LF's spot (28 Dec 2026, node reply 022: it drags at one place in every turn): the load is higher there
  alone:   every other wheel that is told 0 adds to the load: the robot turns only if its wheels turn it together.
The numbers are fitted to three records and to nothing else: Scott's radio drive on the floor of 27 Dec 2026 (recording
skid4_2026-12-27_12-07-14, push against speed at 0.33 and 0.66 turns/s) and the page's moves 2 to 7 of 29 Dec 2026.
"""
from __future__ import annotations

import math

KB, KBE = 25.0, 0.03                        # the loop's bleed (kb, kbe)
MOTOR_S = 0.06                              # a wheel answers its push this fast
ALONE = 14.0                                # % more for the last wheel that pushes, a third of it for each wheel that is told 0
STRAIGHT = 0.25                             # a straight move needs this share of a pivot's load
HOLD = 0.6                                  # % more to break loose than to keep turning
RIPPLE, SLOTS = 0.08, 41                    # turns/s, either way: how much the measured speed swings while a wheel turns, so often a turn.
                                            # At a crawl the loop's bleed then throws the push away again and again, as in the traces
SPOTS = (35.0, 195.0, 268.0, 283.0)         # LF sticks here: degrees of its turn, counted from power-up on 29 Dec (traces of 08:05)
SPOT_WIDE = 8.0                             # degrees either way
# The load is not the same both ways: turning left (a plus angle) LF and RR carry it, turning right it is nearly even (both records say so).
#        kp    ki    kv    d0    turning left: % push to turn at all, % more per turn/s; turning right: the same
WHEELS = {"LF": (1.14, 17.5, 3.99, 1.59, 7.4, 8.0, 6.0, 6.0),      # LF's gains of 26 Dec, back on the wheel since 29 Dec 08:40 (node Task 117)
          "LR": (1.54, 23.6, 5.40, 1.58, 3.3, 3.0, 5.2, 5.0),
          "RF": (1.06, 16.4, 3.74, 1.35, 2.7, 3.0, 5.2, 5.0),
          "RR": (1.49, 23.0, 5.25, 1.34, 5.8, 10.0, 4.6, 6.0)}
LF_28_DEC = (0.99, 15.2, 3.46, 2.47)        # what LF had when the records of 29 Dec 07:16 to 08:06 were made
SPOT_MORE = 2.5                             # % more for LF to break loose in one of its places


class Floor:
    """Shared by the four stand-ins of one machine: `for s in standins: s.floor = floor`."""

    def __init__(self, standins: dict, lf_deg: float = 0.0, spots=SPOTS, wheels=None, stuck=()):
        self.s, self.wheels = standins, dict(wheels or WHEELS)
        self.i = {p: 0.0 for p in standins}
        self.lf0 = standins["LF"].pos - lf_deg / 360 * standins["LF"].cpr * standins["LF"].factor()
        self.spots, self.stuck = tuple(spots), set(stuck)      # stuck: held fast whatever the push
        self.stall = {p: 0.0 for p in standins}
        self.pivot = False
        for s in standins.values():
            s.floor = self

    def lf_deg(self) -> float:
        s = self.s["LF"]
        return (s.pos - self.lf0) * s.factor() / s.cpr * 360 % 360

    def _pivot(self):
        """Is the robot turning on the spot? Kept for as long as any wheel is told to turn."""
        side = {p: s.vt * s.factor() for p, s in self.s.items() if s.vt}
        if not side:
            self.pivot = False
        elif len(side) > 2:
            self.pivot = any(a * b < 0 for a in side.values() for b in side.values())

    def step(self, s, dt: float):
        """One control tick of one wheel: its push and its speed."""
        self._pivot()
        p = s.cfg["position"]
        kp, ki, kv, d0, *load = self.wheels[p]
        drag, slope = load[:2] if (s.vt * s.factor() > 0) == (s.cfg["side"] == "right") else load[2:]
        hold = HOLD + (SPOT_MORE if p == "LF" and any(abs((self.lf_deg() - d + 180) % 360 - 180) <= SPOT_WIDE for d in self.spots) else 0)
        idle = sum(1 for o, x in self.s.items() if o != p and not x.vt)
        share = 1.0 if self.pivot else STRAIGHT
        drag = d0 + (drag + ALONE * idle / 3 - d0) * share
        if not s.vt:
            self.i[p] = s.push = self.stall[p] = 0.0
            s.v -= s.v * min(1.0, dt / MOTOR_S)
            if abs(s.v) < 0.01:
                s.v = 0.0
            return
        e = s.vt - s.v - (RIPPLE * math.sin(2 * math.pi * SLOTS * s.pos / s.cpr) if self.pivot and abs(s.v) > 0.01 else 0.0)
        i = self.i[p] + ki * e * dt
        if i and (e > 0) != (i > 0) and abs(e) > KBE:
            i -= i * min(1.0, KB * dt)
        self.i[p] = i
        u = kv * s.vt + kp * e + i
        cap = s.cap()
        s.push = max(-cap, min(cap, math.copysign(d0 + abs(u), u))) if abs(u) >= 0.05 else 0.0
        way = math.copysign(1.0, s.vt)
        fwd, v = s.push * way, s.v * way
        if p in self.stuck or v < 0.01 and fwd < drag + hold * share:
            v = 0.0
        else:
            v += (max(0.0, fwd - drag) / slope - v) * min(1.0, dt / MOTOR_S)
        s.v = v * way
        self.stall[p] = self.stall[p] + dt if abs(s.push) >= cap / 2 and v < 0.03 else 0.0
        if self.stall[p] >= 2.0:            # the node's "stalled at the driving limit": code 20
            self.stall[p] = 0.0
            s.fault(5)
