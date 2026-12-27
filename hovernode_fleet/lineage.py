"""Old lines (Task 12 Part A): which of a node's lines are about now, and which it stored while nobody read them.

A chip that runs through an unplug keeps what it would have sent and delivers it in one burst at the next open: up to 27 s
old on 26 Dec 2026. Every R, C and L line carries the chip's own clock (`ms=`), so arrival time minus `ms` is the same for
every live line and larger, by its age, for a stored one. The smallest difference seen is the base.

- The base is known (this program has read this start of the chip before): each line is judged at once.
- It is not (first open, or the chip has restarted): lines are held until one is certainly live: it came after a quiet
  spell, or the last ones came at the pace of their own clock. In radio mode that takes half a second at most. A node in
  serial mode at rest says too little; there the newest line is taken as live after HOLD_MAX_S.
No port and no thread here.
"""
from __future__ import annotations

OLD_S = 0.8            # a line this much later than its own clock says is history. Not 0.5: now and then a chip keeps one
                       # line back until its next one pushes it out, 0.5 s later in radio mode (bench, 27 Dec 2026)
QUIET_S = 0.15         # after an open, a line that comes this long after the last byte was not stored
HOLD_MAX_S = 0.7
DRIFT = 0.0002         # the base may rise this much per second: the chips' clocks run about 50 ppm off the Pi's
FORGET_S = 600.0       # not read for this long: the drift allowance is no longer small, so the base is found again
PACE_S = 0.06          # two lines whose offsets agree this well, QUIET_S apart, came at the pace of the chip's clock
MS_BACK = 50           # the chip's clock went back by more than this: it restarted, and the base with it


class LineAge:
    def __init__(self):
        self.base: float | None = None
        self.base_at = 0.0
        self.last_ms: int | None = None
        self.last_at: float | None = None      # when the last byte came, since this open
        self.held: list = []                   # (item, ms or None, when)
        self.late: tuple | None = None         # (offset, when) of the first of the late lines being judged
        self.context = 0.0                     # the age of the last timed line: a line without a clock shares it

    def opened(self):
        self.last_at, self.held, self.late, self.context = None, [], None, 0.0

    def restarted(self):
        """The chip said so itself: its clock starts again."""
        self.base = self.last_ms = self.late = None

    def _age(self, ms: int, now: float) -> float:
        off = now - ms / 1000
        self.base = off if self.base is None else min(off, self.base + DRIFT * max(0.0, now - self.base_at))
        self.base_at, self.last_ms = now, ms
        late = off - self.base
        if late <= OLD_S:
            self.late = None
        elif self.late is None or abs(self.late[0] - off) >= PACE_S:
            self.late = (off, now)
        elif now - self.late[1] >= QUIET_S:      # late, but at the pace of the chip's clock: a burst never is. The chip
            self.base, self.late, late = off, None, 0.0      # restarted while nobody read it, and this is its new clock
        self.context = late if late > OLD_S else 0.0
        return self.context

    def _release(self) -> list:
        """The held lines, judged against the newest. Before a jump back of the clock they are from an earlier start."""
        held, self.held = self.held, []
        first_live = 0
        prev = None
        for i, (_, ms, _) in enumerate(held):
            if ms is not None:
                if prev is not None and ms < prev - MS_BACK:
                    first_live = i
                prev = ms
        offs = [now - ms / 1000 for _, ms, now in held[first_live:] if ms is not None]
        self.base = min(offs) if offs else None
        out, age = [], 0.0
        for i in range(len(held) - 1, -1, -1):       # backwards: a line without a clock belongs to the next one that has it
            item, ms, now = held[i]
            if ms is not None:
                if self.last_ms is None:
                    self.last_ms, self.base_at = ms, now
                late = now - ms / 1000 - self.base if i >= first_live else max(age, OLD_S * 2)
                age = late if late > OLD_S else 0.0
            out.append((item, age, now))
        self.context = 0.0
        return out[::-1]

    def add(self, item, ms: int | None, now: float) -> list:
        """One line. Returns what may be used now: [(item, age in seconds or 0.0 for live, arrival)]."""
        gap = None if self.last_at is None else now - self.last_at
        self.last_at = now
        if ms is not None and self.last_ms is not None and ms < self.last_ms - MS_BACK:
            self.restarted()
        if self.base is not None and now - self.base_at > FORGET_S:
            self.restarted()
        if self.base is not None:
            return [(item, self._age(ms, now) if ms is not None else self.context, now)]
        self.held.append((item, ms, now))
        if ms is None:
            return []
        off = now - ms / 1000
        paced = any(m is not None and now - at >= QUIET_S and abs(at - m / 1000 - off) < PACE_S
                    for _, m, at in self.held[:-1])
        if (gap is not None and gap >= QUIET_S) or paced:
            return self._release()
        return []

    def tick(self, now: float) -> list:
        """Called on every pass: nothing certain came for too long."""
        if self.held and now - self.held[0][2] >= HOLD_MAX_S and any(ms is not None for _, ms, _ in self.held):
            return self._release()
        if self.held and self.last_at is not None and now - self.held[0][2] >= HOLD_MAX_S and \
                all(ms is None for _, ms, _ in self.held):
            held, self.held = self.held, []
            return [(item, 0.0, at) for item, _, at in held]
        return []
