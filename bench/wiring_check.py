"""Are the six distance sensors wired to the right places? (Task 20, Part A2). Reads the running fleet program's numbers and moves nothing.

    python bench/wiring_check.py quiet              a minute with nothing near: how clean the line is, and too-short readings of each place
    python bench/wiring_check.py place "front left" something held about 30 cm in front of that place: who sees it (waits up to five
                                                    minutes for it, then measures for six seconds)
"""
from __future__ import annotations

import json
import statistics
import sys
import time
import urllib.request

SOURCE = "http://127.0.0.1:8080/api/fleet/sonar"
NAMES = ("front left", "front centre", "front right", "rear left", "rear centre", "rear right")
SHORT_MM, NEAR, WAIT_S, HOLD_S = 400, (20, 430), 300, 6        # shorter than this counts as too short; the book, held by hand

SAME_MM = 50

LOG = open(sys.argv[3], "a") if len(sys.argv) > 3 else None      # every line, for looking into it afterwards


def read() -> dict:
    return json.load(urllib.request.urlopen(SOURCE, timeout=2))


def collect(seconds: float, until=None) -> tuple[list, dict, dict]:
    """The lines of so many seconds, each once, and the counters before and after."""
    first = last = read()
    rows, end = [], time.monotonic() + seconds
    while time.monotonic() < end:
        d = read()
        if d.get("mm") and d["lines"] != last["lines"]:
            rows.append(d["mm"])
            if LOG:
                print(f"{time.time():.2f}", *d["mm"], file=LOG, flush=True)
            if until and until(rows):
                break
        last = d
        time.sleep(0.03)
    return rows, first, last


def table(rows: list) -> str:
    out = [f"  {'place':13} {'lines':>5} {'no answer':>9} {'nothing':>8} {'under 40':>8} {'2 to 43':>8}   middle, least and most cm of what was seen"]
    for i, n in enumerate(NAMES):
        v = [r[i] for r in rows]
        seen = [x for x in v if x > 0]
        far = f"{statistics.median(seen) / 10:.0f}, {min(seen) / 10:.0f} to {max(seen) / 10:.0f}" if seen else "-"
        out.append(f"  {n:13} {len(v):5} {v.count(-1):9} {v.count(0):8} {sum(x < SHORT_MM for x in seen):8} {sum(NEAR[0] <= x <= NEAR[1] for x in seen):8}   {far}")
    return "\n".join(out)


def near(row: list, i: int) -> bool:
    return NEAR[0] <= row[i] <= NEAR[1]


def verdict(rows: list, want: int) -> str:
    """Right: the asked place sees the book in most lines (a hand is not steady), and no other place shows the same distance in more than half
    of those. Somebody walking past another sensor is no wrong wire."""
    seen = [r for r in rows if near(r, want)]
    also = [NAMES[i] for i in range(6) if i != want and sum(near(r, i) and abs(r[i] - r[want]) <= SAME_MM for r in seen) > len(seen) / 2]
    if len(seen) < 0.6 * len(rows):
        return f"AGAIN: this place sees it in only {len(seen) / len(rows) * 100:.0f} % of the lines"
    return f"STOP: the same distance shows at: {', '.join(also)}" if also else "RIGHT: only this place sees it"


def main(argv: list) -> int:
    if argv[:1] == ["quiet"]:
        rows, a, b = collect(60)
        print(f"{b['lines'] - a['lines']} lines in 60 s, {b['bad'] - a['bad']} garbled, {b['missed'] - a['missed']} missed, "
              f"{b['starts'] - a['starts']} starts of the board; since the program started: {b['lines']}, {b['bad']}, {b['missed']}, {b['starts']}")
        print(table(rows))
        return 0
    want = NAMES.index(argv[1])
    start, _, _ = collect(1)
    before = {i for i in range(6) if any(near(r, i) for r in start)}

    def steady(rows, i, n):
        return len(rows) >= n and sum(near(r, i) for r in rows[-n:]) >= 0.7 * n

    def elsewhere(rows):     # 80 lines are eight seconds: somebody walking past is gone by then
        return [i for i in range(6) if i != want and i not in before and steady(rows, i, 80)]
    end = time.monotonic() + WAIT_S
    while (left := end - time.monotonic()) > 0:
        seen, _, _ = collect(left, lambda rows: steady(rows, want, 10) or elsewhere(rows))
        if not steady(seen, want, 10):
            break
        rows, _, _ = collect(HOLD_S)
        text = verdict(rows, want)
        print(f"{NAMES[want].upper()}: {text}")
        if not text.startswith("AGAIN"):
            print(table(rows))
            return 0 if text.startswith("RIGHT") else 1
    wrong = ", ".join(NAMES[i] for i in elsewhere(seen))
    print(f"{NAMES[want].upper()}: STOP: " + (f"not seen here, but steadily at: {wrong}" if wrong else f"nothing seen here in {WAIT_S} s"))
    print(table(seen[-80:]))
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
