"""Where would the stop rule end a stretch that a net steers, and how fast would it let it go (Task 26 Addition 2)?
    python bench/stops.py [--ahead 20] [--sides 15,12,10] RECORDING.jsonl [...]
The sensors' lines of a recorded drive go through the rule as it is (sonar.Guard), row by row over the lap part, with a stretch that is thought to run all
the time at the speed of config/pilot.json: its wheels follow what the rule allows with the ramps of a move. After an end the next stretch begins when the
way is clear again by CLEAR_MM. The robot was really driven by Scott, on Scott's line and a little faster, so this says what the rule makes of that line, not of a net's.
The speed is taken over the way, not over the time: how long the recorded way would take at what the rule allows."""
from __future__ import annotations

import argparse
import math
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "bench")]
import shadow  # noqa: E402
from hovernode_fleet import pilot  # noqa: E402
from hovernode_fleet.moves import STEER, load_geometry, load_limits  # noqa: E402
from hovernode_fleet.sonar import CLEAR_MM, NAMES, OF_SIDE, SLOW, Guard, Sonar, need_mm  # noqa: E402

BIN = 10                               # degrees of the lap


class Replay:
    """As much of Moves as the rule asks for."""

    def __init__(self, geo, limits):
        self.geometries, self.limits, self.running, self.closed = {geo.machine: geo}, limits, {}, {geo.machine: {}}
        self.fleet = SimpleNamespace(drive_on=True, nodes={}, wheel_now={}, machine_event=lambda *a: None)
        self.ended = None

    def obstacle_stop(self, side, mm, who, machine):
        self.ended = self.ended or (who, mm)

    def obstacle_report(self, *a):
        pass

    obstacle_clear = obstacle_report


def run(rows: list, ahead: float, sides: float) -> dict:
    geo, limits = load_geometry(ROOT / "machines" / "skid4.json"), load_limits(ROOT / "config" / "moves.json")
    cfg = pilot.load_config(ROOT / "config" / "pilot.json")
    nears = {i: 10 * (ahead if NAMES[i] == "front centre" else sides) for i in OF_SIDE["front"]}
    clk, size, part = [0.0], geo.circumference_m, shadow.laps(rows)
    s, m = Sonar(clock=lambda: clk[0], fitted=(0, 1, 2, 3, 5)), Replay(geo, limits)
    g = Guard(s, m, geo.machine, True)
    s.on_reading, last, mv, went, was = None, None, None, 0.0, None
    ends, way = [], []
    signs = (-1, 1, -1, 1)
    for n, r in enumerate(rows):
        now = clk[0] = r["m"]
        if r.get("s") and r["sn"] != last:
            last = r["sn"]
            s.count, s.mm, s.at, s.lines = last, tuple(r["s"]), now, s.lines + 1
            for i, v in enumerate(s.mm):
                s.lately[i] = [*s.lately[i], v][-6:]
                s._closeness(i, v)
        at = None if None in r["p"] else sum(p * k for p, k in zip(r["p"], signs)) / 4 / 328 * size
        step, was = (0.0 if None in (at, was) else abs(at - was)), at
        if n not in part:
            continue
        why = next(((f"the {NAMES[i]} sensor", None if s.mm[i] == -1 else "too close") for i in OF_SIDE["front"] if s.mm[i] == -1 or s.close[i]), None)
        if mv is None:
            sure, _, mm, near = g.tightest("front", now, SLOW, nears)
            if why is None and sure and (mm is None or mm >= near + need_mm(0.0, SLOW) + (CLEAR_MM if ends else 0)):
                mv = SimpleNamespace(kind=STEER, amount=1.0, why=None, speed=cfg.speed_m_s / size, cap=math.inf, nears=nears, wheels={k: SimpleNamespace(going=0.0) for k in range(4)})
                m.running[geo.machine], m.ended = mv, None
        if mv is not None:
            g.look(now)
            w = mv.wheels[0]
            v = min(mv.cap, mv.speed, w.going + limits.speed_up_turns_s2 * 0.1)
            for w in mv.wheels.values():
                w.going = v
            if why or m.ended:
                deg = r["y"][0] if r.get("y") else None
                ends.append((*(why or m.ended), None if deg is None else round(-deg % 360)))
                m.running.clear()
                mv = None
            elif step > 0:
                way.append((step, v * size, r["y"][0] if r.get("y") else None, r["s"]))
    total = sum(d for d, *_ in way)
    return {"ends": ends, "m": total, "speed": total / sum(d / max(v, 0.02) for d, v, *_ in way), "crawl": sum(d for d, v, *_ in way if v <= 0.115) / total,
            "full": sum(d for d, v, *_ in way if v >= cfg.speed_m_s - 0.005) / total, "way": way}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("files", nargs="+")
    ap.add_argument("--ahead", type=float, default=20)
    ap.add_argument("--sides", default="15,12,10")
    ap.add_argument("--places", action="store_true", help="the speed by the place in the lap, all files together, for the last of --sides")
    a = ap.parse_args()
    for sides in map(float, a.sides.split(",")):
        print(f"\nahead {a.ahead:g} cm, sides {sides:g} cm\n  recording      ends   by which sensor, at what reading (at how many degrees of the lap)")
        alls, who = [], Counter()
        for f in a.files:
            d = run(shadow.rows_of(Path(f)), a.ahead, sides)
            alls.append(d)
            who.update(e[0] for e in d["ends"])
            print(f"  {Path(f).stem[6:22]}  {len(d['ends']):2d}  | mean {d['speed']:.3f} m/s, {d['full']:4.0%} of the way at full, {d['crawl']:4.0%} at a crawl | " +
                  "; ".join(f"{w[4:-7]} {'no answer' if mm is None else mm if isinstance(mm, str) else f'{mm:.0f} mm'} ({deg})" for w, mm, deg in d["ends"]))
        print("  ends:", ", ".join(map(str, sorted(len(d["ends"]) for d in alls))), "|", dict(who))
    if a.places:
        bins: dict = {}
        for d in alls:
            for step, v, deg, mm in d["way"]:
                if deg is not None:
                    bins.setdefault(int(-deg % 360 // BIN) * BIN, []).append((step, v, mm))
        for b, rows in sorted(bins.items()):
            t = sum(x[0] for x in rows)
            print(f"  {b:3d} deg  {t / len(alls) / 3:5.2f} m a lap  {t / sum(x[0] / max(x[1], .02) for x in rows):.3f} m/s")


if __name__ == "__main__":
    main()
