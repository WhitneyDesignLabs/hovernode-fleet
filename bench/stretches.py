"""The stretches a net steered, out of a recording: for the comparison of settings (Task 27) and for matching film to it by the clock.
    python bench/stretches.py [--zero DEGREES] [--corners 20-92,286-12] RECORDING.jsonl [...]
One line for each stretch: clock time of its start and end, the setting, seconds, metres, how it ended. Then for each setting: metres, stretches, how often
Scott took over and how often it ended by itself, and the corners: how often the robot came through each one and in how many of these the net had the wheels
all the way, by the heading of the phone (clockwise laps, degrees to the right from the heading's zero; --zero: what to add when that zero is another one)."""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

START = re.compile(r"stretch (\d+): (.*?)(?::| steers,) [\d.]+ m/s, [\d.]+ s at most: started")
END = re.compile(r"stretch (\d+): ended after ([\d.]+) s: (.*?)\. Front sensors")
WENT = re.compile(r"stretch (\d+): the wheels say ([+-][\d.]+) m")


def read(path: Path) -> tuple[list, list]:
    """(the stretches, the rows)"""
    out, rows = {}, []
    for line in open(path, encoding="utf-8"):
        d = json.loads(line)
        if d.get("k") == "row":
            rows.append(d)
        elif d.get("k") == "machine":
            if m := START.match(d["e"]):
                out[int(m[1])] = {"n": int(m[1]), "way": m[2], "m0": d["m"], "why": "the recording ended", "s": 0.0, "m": 0.0}
            elif (m := END.match(d["e"])) and int(m[1]) in out:
                out[int(m[1])] |= {"s": float(m[2]), "why": m[3], "took": "handover" in m[3] or "radio sticks" in m[3]}
            elif (m := WENT.match(d["e"])) and int(m[1]) in out:
                out[int(m[1])]["m"] = float(m[2])
    for s in out.values():                          # the clock of the rows in which the net had the wheels
        mine = [r for r in rows if s["m0"] - 0.2 <= r["m"] <= s["m0"] + s["s"] + 6 and (r.get("by") or [None])[0] == "net"]
        s["from"], s["to"] = (mine[0]["w"], mine[0]["w"] + s["s"]) if mine else (None, None)
    return list(out.values()), rows


def corners(rows: list, where: list, zero: float) -> list:
    """Each time through a corner from its first to its last degree: (corner, whether the net had the wheels in every row of it, the time of the middle)."""
    lap, got = [], None
    for r in rows:
        got = -r["y"][0] + zero if r.get("y") and r["y"][0] is not None else got
        lap.append(got)
    known, out = [v for v in lap if v is not None], []
    for lo, hi in where:
        wide = (hi - lo) % 360
        for k in range(int(min(known) // 360) - 1, int(max(known) // 360) + 2):
            a = next((i for i, v in enumerate(lap) if v is not None and v >= lo + 360 * k), None)
            b = next((i for i, v in enumerate(lap) if v is not None and v >= lo + wide + 360 * k), None)
            if a and b and b > a:                   # it began before the corner and came out of it
                out.append((f"{lo}-{hi}", all((r.get("by") or [None])[0] == "net" for r in rows[a:b + 1]), rows[(a + b) // 2]["m"]))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("files", nargs="+")
    ap.add_argument("--zero", type=float, default=0)
    ap.add_argument("--corners", default="20-92,286-12")
    a = ap.parse_args()
    where = [tuple(map(int, c.split("-"))) for c in a.corners.split(",")]
    clock = lambda w: "-" if w is None else time.strftime("%H:%M:%S", time.localtime(w))  # noqa: E731
    for f in a.files:
        runs, rows = read(Path(f))
        print(Path(f).name)
        for s in runs:
            print(f"  {s['n']:3d}  {clock(s['from'])} to {clock(s['to'])}  {s['s']:5.1f} s {s['m']:+6.2f} m  {s['way']}  |  {'Scott took over' if s.get('took') else s['why']}")
        met = [(c, alone, next((s["way"] for s in reversed(runs) if s["m0"] <= at), "before the first stretch")) for c, alone, at in corners(rows, where, a.zero)]
        for way in dict.fromkeys(s["way"] for s in runs):
            mine = [s for s in runs if s["way"] == way]
            took = sum(bool(s.get("took")) for s in mine)
            print(f"  {way}: {len(mine)} stretches, {sum(s['m'] for s in mine):.1f} m, longest {max(s['s'] for s in mine):.0f} s; Scott took over {took} times, ended by itself {len(mine) - took} times; " +
                  "; ".join(f"corner {lo}-{hi}: {sum(al for c, al, w in met if (c, w) == (f'{lo}-{hi}', way))} of {sum((c, w) == (f'{lo}-{hi}', way) for c, _, w in met)} alone" for lo, hi in where))


if __name__ == "__main__":
    main()
