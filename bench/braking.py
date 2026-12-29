"""How a straight move stops, from a recording of the drive (Task 17): for every stop asked in the middle of a move of the Pi, each wheel's
speed when it was asked, how far it still went, and how long until its last count.
    python bench/braking.py <recording.jsonl> [--json]
A recording made since Task 17 keeps the count lines (50 a second) while a move runs, so the count at the moment of asking is known to
a count or two (1.5 mm each). After the node's `x` its status line comes ten times a second: the time to the last count is the moment
of the first line with the final count, so at most 0.1 s too long, never too short. Reads the file; needs no robot.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hovernode_fleet.moves import load_geometry  # noqa: E402
from hovernode_fleet.protocol import PATTERNS  # noqa: E402

WHEELS = ("LF", "RF", "LR", "RR")
STARTED = re.compile(r"^move (\d+).*? asked (straight|pivot) (\S+?)(?: m|°) at (\S+) turns/s: started")
STOPPED = re.compile(r"^(STOP from [^:]+|OBSTACLE STOP: [^:]+): ")
BEFORE_S, AFTER_S = 0.4, 3.0


def read(path, circumference):
    """[{move, kind, amount, speed, why, wheels: {LF: {...}}}] for each stop asked while a move ran."""
    wheels, points, moves, stops = {}, {p: [] for p in WHEELS}, [], []
    sent = {p: [] for p in WHEELS}
    for raw in open(path, encoding="utf-8"):
        d = json.loads(raw)
        if d.get("k") in ("header", "node"):
            for n in d.get("nodes", [d]):
                if n.get("n") in points and n.get("settings", {}).get("cpr"):
                    wheels[n["n"]] = {"F": -1, "R": 1}[n["fwd_dir"]] / n["settings"]["cpr"] * circumference      # count -> m, machine sign
        elif d.get("k") == "machine":
            if m := STARTED.match(d["e"]):
                moves.append({"move": int(m[1]), "kind": m[2], "amount": float(m[3]), "speed": float(m[4]), "at": d["m"], "over": None})
            elif (m := STOPPED.match(d["e"])) and moves and moves[-1]["over"] is None:
                stops.append({**moves[-1], "why": m[1], "asked": d["m"]})
            elif re.match(r"^move \d+.*: ended after", d["e"]) and moves:
                moves[-1]["over"] = d["m"]
        elif d.get("n") in points and "l" in d and "old" not in d:
            kind = d["l"][:1]
            m = PATTERNS[kind].match(d["l"]) if kind in "LR" else None
            if m:
                points[d["n"]].append((d["m"], int(m["ms"]) / 1000, int(m["p" if kind == "L" else "pos"])))
        elif d.get("n") in points and "Sent x" in d.get("e", ""):
            sent[d["n"]].append(d["m"])
    starts = [m["at"] for m in moves]
    out = []
    for s in stops:
        t0, end = s["asked"], min([s["asked"] + AFTER_S, *(t for t in starts if t > s["asked"])])
        rows = {}
        for p in WHEELS:
            near = [x for x in points[p] if t0 - 10 <= x[0] <= end + 0.2]
            if p not in wheels or not near:
                continue
            # the chip's clock on the Pi's: by the line that was read soonest after it was made
            off = min(m - ms for m, ms, _ in near)
            line = [(ms + off, pos * wheels[p] * (1 if s["amount"] > 0 else -1)) for _, ms, pos in near]
            a, b = at(line, t0), at(line, t0 - BEFORE_S)
            last = line[-1][1]
            still = next(t for i, (t, _) in enumerate(line) if all(v == last for _, v in line[i:]))
            x = next((t for t in sent[p] if t >= t0 - 0.2), None)
            rows[p] = {"speed_m_s": (a - b) / BEFORE_S, "after_m": last - a, "after_s": max(0.0, still - t0),
                       "x_after_s": None if x is None else x - t0}
        out.append({**{k: s[k] for k in ("move", "kind", "amount", "speed", "why")}, "wheels": rows})
    return out


def at(line, t):
    """The travel at time t, between the two nearest lines."""
    was = line[0]
    for now in line:
        if now[0] >= t:
            return now[1] if now[0] == was[0] else was[1] + (now[1] - was[1]) * (t - was[0]) / (now[0] - was[0])
        was = now
    return was[1]


def table(stops):
    lines = []
    for s in stops:
        w = s["wheels"].values()
        lines.append(f"move {s['move']}, {s['kind']} {s['amount']:+g} at {s['speed']:.2f} turns/s, {s['why']}: ran on "
                     f"{sum(r['after_m'] for r in w) / len(w) * 1000:.0f} mm on average, {max(r['after_m'] for r in w) * 1000:.0f} at most, "
                     f"last count after {max(r['after_s'] for r in w):.2f} s")
        lines += [f"    {p}: {r['speed_m_s']:.3f} m/s, then {r['after_m'] * 1000:+4.0f} mm in {r['after_s']:.2f} s"
                  + ("" if r["x_after_s"] is None else f" (x sent {r['x_after_s'] * 1000:+.0f} ms)") for p, r in s["wheels"].items()]
    return "\n".join(lines) or "no stop was asked in the middle of a move"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("recording", type=Path)
    ap.add_argument("--machine", type=Path, default=ROOT / "machines" / "skid4.json")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    stops = read(a.recording, load_geometry(a.machine).circumference_m)
    print(json.dumps(stops, indent=1) if a.json else table(stops))


if __name__ == "__main__":
    main()
