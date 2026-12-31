"""How the nets that ride along did against Scott's stick (Task 25):  python bench/shadow.py RECORDING.jsonl [...]
The lap part is that of net/train.py: between the largest and the smallest heading. A recording without the nets' column, or with --again, is worked out
here from its rows, and where both are there they are compared. Steering: + is to the right, 1 is the full stick."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hovernode_fleet.shadow import AT, LETTERS as NETS, Net, Ride  # noqa: E402

BIN, APART, FEW = 15, 40, 20            # degrees of a lap in one place, between two places named, and rows a place must have
LOOK = 15                               # rows to and fro in which the same steering is looked for


def rows_of(path: Path) -> list:
    return [r for r in map(json.loads, open(path, encoding="utf-8")) if r.get("k") == "row"]


def again(rows: list) -> list:
    ride = Ride({k: Net(ROOT / "net" / "models" / f"{k}.json") for k in NETS})
    return [ride.row({k: v for k, v in r.items() if k != "q"}) for r in rows]


def laps(rows: list) -> range:
    h = [(r["y"][0], i) for i, r in enumerate(rows) if r.get("y") and r["y"][0] is not None]
    a, b = sorted((max(h, key=lambda v: (v[0], -v[1]))[1], min(h)[1]))
    return range(max(a, 10), b)


def shift(net: list, stick: list, at: list) -> tuple[int, float]:
    """How many rows later than the stick the net does the same, and how much of the squared error that takes away."""
    err = {}
    for k in range(-LOOK, LOOK + 1):
        d = [(net[i + k] - stick[i]) ** 2 for i in at if 0 <= i + k < len(net) and net[i + k] is not None]
        if len(d) >= len(at) * .9:
            err[k] = sum(d) / len(d)
    best = min(err, key=lambda k: (err[k], abs(k)))
    return best, 1 - err[best] / err[0] if err.get(0) else 0.0


def places(rows: list, part: range, net: list, stick: list) -> list:
    turned = {i: rows[i]["y"][0] for i in part if rows[i].get("y") and rows[i]["y"][0] is not None and net[i] is not None}
    way = -1 if rows[part[-1]]["y"][0] is None or rows[part[-1]]["y"][0] < 0 else 1
    bins: dict[int, list] = {}
    for i, h in turned.items():
        bins.setdefault(int(h * way % 360 // BIN), []).append(i)
    size = {b: sum(abs(net[i] - stick[i]) for i in at) / len(at) for b, at in bins.items() if len(at) >= FEW}
    out: list = []
    for b in sorted(size, key=size.get, reverse=True):
        mid = b * BIN + BIN / 2
        if len(out) == 3 or any(min(abs(mid - o["at"]), 360 - abs(mid - o["at"])) < APART for o in out):
            continue
        at = bins[b]
        n, s = (sum(v[i] for i in at) / len(at) for v in (net, stick))
        wide = sorted({j for i in at for j in range(max(part[0], i - LOOK), min(part[-1], i + LOOK) + 1)})
        k, better = shift(net, stick, wide)
        if n * s < 0 and min(abs(n), abs(s)) >= .1:
            what = "the other way"
        elif better >= .15 and abs(k) >= 2:
            what = f"{abs(k) / 10:.1f} s too {'late' if k > 0 else 'early'}"
        else:
            what = f"at the right time, but too {'little' if abs(n) < abs(s) else 'much'}"
        out.append({"at": mid, "error": round(size[b], 2), "net": round(n, 2), "scott": round(s, 2), "what": what, "rows": len(at)})
    return out


def judge(path: Path, fresh: bool = False) -> dict:
    rows, out = rows_of(path), {}
    had = any(r.get("q") for r in rows)
    q = [r.get("q") for r in rows] if had and not fresh else again(rows)
    if had:
        both = [(a, b) for a, b in zip((r.get("q") for r in rows), again(rows))]
        out["apart"] = max((abs(u - v) for a, b in both if a and b for u, v in zip(a[:4] + a[5:], b[:4] + b[5:]) if u is not None and v is not None), default=None)
        out["nulls_differ"] = sum((a is None) != (b is None) for a, b in both)
        ms = sorted(a[4] for a, _ in both if a)
        out["ms"] = {"middle": ms[len(ms) // 2], "99 of 100": ms[int(len(ms) * .99)], "longest": ms[-1]}
    step = sorted((b["m"] - a["m"]) * 1000 for a, b in zip(rows, rows[1:]))
    out["row_step_ms"] = {"middle": round(step[len(step) // 2], 1), "99 of 100": round(step[int(len(step) * .99)], 1), "longest": round(step[-1], 1), "over 110": sum(v > 110 for v in step), "of": len(step)}
    part, stick = laps(rows), [(r["c"][0] - 1500) / 500 if r.get("c") else 0.0 for r in rows]
    out["lap_rows"] = len(part)
    if any(v and len(v) < 7 for v in q):          # from before net A2 rode along
        q = again(rows)
    for k in NETS:
        net = [v and v[AT[k]] for v in q]
        d = [abs(net[i] - stick[i]) for i in part if net[i] is not None]
        out[k] = {"steering_error": round(sum(d) / len(d), 3), "places": places(rows, part, net, stick)}
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--again", action="store_true", help="work the nets out here even if the recording has them")
    a = ap.parse_args()
    for f in a.files:
        d = judge(f, a.again)
        print(f.name, "| rows of the laps", d["lap_rows"], "| step between rows, ms", d["row_step_ms"], *(["| nets, ms", d["ms"], "| Pi and this PC apart at most", d["apart"], "| rows with only one", d["nulls_differ"]] if "ms" in d else []))
        for k in NETS:
            print(f"  net {k.upper()}: steering error {d[k]['steering_error']:.3f}")
            for p in d[k]["places"]:
                print(f"     {p['at']:5.0f} degrees into the lap: error {p['error']:.2f}, net {p['net']:+.2f}, Scott {p['scott']:+.2f}: {p['what']}  ({p['rows']} rows)")
