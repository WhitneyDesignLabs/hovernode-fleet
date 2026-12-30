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
SHORT_MM, NEAR, WAIT_S, HOLD_S = 400, (200, 400), 300, 6        # shorter than this counts as too short; "about 30 cm"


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
            if until and until(rows):
                break
        last = d
        time.sleep(0.03)
    return rows, first, last


def table(rows: list) -> str:
    out = [f"  {'place':13} {'lines':>5} {'no answer':>9} {'nothing':>8} {'under 40':>8} {'20 to 40':>8}   middle, least and most cm of what was seen"]
    for i, n in enumerate(NAMES):
        v = [r[i] for r in rows]
        seen = [x for x in v if x > 0]
        far = f"{statistics.median(seen) / 10:.0f}, {min(seen) / 10:.0f} to {max(seen) / 10:.0f}" if seen else "-"
        out.append(f"  {n:13} {len(v):5} {v.count(-1):9} {v.count(0):8} {sum(x < SHORT_MM for x in seen):8} {sum(NEAR[0] <= x <= NEAR[1] for x in seen):8}   {far}")
    return "\n".join(out)


def near(row: list, i: int) -> bool:
    return NEAR[0] <= row[i] <= NEAR[1]


def verdict(rows: list, want: int, before: tuple = ()) -> str:
    """Right: the asked place sees about 30 cm in most lines, and no other place does in more than a tenth of them.
    `before`: places that had something there already."""
    share = [sum(near(r, i) for r in rows) / len(rows) for i in range(6)]
    others = [NAMES[i] for i in range(6) if i != want and i not in before and share[i] > 0.1]
    if share[want] >= 0.8:
        return "RIGHT: only this place sees it" if not others else f"STOP: this place sees it, and so do: {', '.join(others)}"
    return f"STOP: this place sees it in only {share[want] * 100:.0f} % of the lines" + (f"; seen by: {', '.join(others)}" if others else "")


def main(argv: list) -> int:
    if argv[:1] == ["quiet"]:
        rows, a, b = collect(60)
        print(f"{b['lines'] - a['lines']} lines in 60 s, {b['bad'] - a['bad']} garbled, {b['missed'] - a['missed']} missed, "
              f"{b['starts'] - a['starts']} starts of the board; since the program started: {b['lines']}, {b['bad']}, {b['missed']}, {b['starts']}")
        print(table(rows))
        return 0
    want = NAMES.index(argv[1])
    start, _, _ = collect(1)
    before = tuple(i for i in range(6) if i != want and any(near(r, i) for r in start))

    def held(rows):          # for a second, at whichever place: a swapped wire must be found, not waited for
        return next((i for i in range(6) if i not in before and len(rows) >= 10 and all(near(r, i) for r in rows[-10:])), None)
    seen, _, _ = collect(WAIT_S, lambda rows: held(rows) is not None)
    if held(seen) is None:
        print(f"{NAMES[want].upper()}: in {WAIT_S} s no place saw anything steady at 20 to 40 cm")
        print(table(seen[-50:]))
        return 1
    rows, _, _ = collect(HOLD_S)
    text = verdict(rows, want, before)
    print(f"{NAMES[want].upper()}: {text}" + (f" (already there before: {', '.join(NAMES[i] for i in before)})" if before else ""))
    print(table(rows))
    return 0 if text.startswith("RIGHT") else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
