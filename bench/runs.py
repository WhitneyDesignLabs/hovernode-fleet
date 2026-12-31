"""The list of runs for the net (Task 24): python bench/runs.py FOLDER FILE.jsonl [--recoveries] [--shadow] [--said "..."]
Copies nothing. Reads one recording in FOLDER, writes or replaces its line in FOLDER/runs.jsonl, and prints in one line what was wrong with it."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

METRES = 0.5021 / 328                                   # one count on the floor (Task 16)
WHEELS, FORWARD = ("LF", "RF", "LR", "RR"), (-1, 1, -1, 1)      # counts are in wire sign
RANGES = ((1250, "LOW"), (1750, "MIDDLE"), (9999, "HIGH"))      # channel 7
FITTED, NEARER_MM = (0, 1, 2, 3, 5), 150


def false_short(rows: list) -> tuple[int, int]:
    """Sensor lines with a reading at least 15 cm nearer than the line before and the one after, of how many that could be judged."""
    lines = {r["sn"]: r["s"] for r in rows if r.get("s") and r.get("sn") is not None}
    k = sorted(lines)
    near = lambda v, w: w == 0 or v < w - NEARER_MM  # noqa: E731
    three = [(lines[a], lines[b], lines[c]) for a, b, c in zip(k, k[1:], k[2:]) if c - a == 2]
    return sum(any(q[i] > 0 and near(q[i], p[i]) and near(q[i], n[i]) for i in FITTED) for p, q, n in three), len(three)


def facts(path: Path) -> dict:
    d = [json.loads(ln) for ln in open(path, encoding="utf-8")]
    rows, end = [r for r in d if r.get("k") == "row"], d[-1] if d[-1].get("k") == "end" else {}
    turned = [r["y"][0] for r in rows if r.get("y") and r["y"][0] is not None]
    forward, back = [0.0] * 4, [0.0] * 4
    for a, b in zip(rows, rows[1:]):
        for i in range(4):
            if a["p"][i] is not None and b["p"][i] is not None:
                m = (b["p"][i] - a["p"][i]) * FORWARD[i] * METRES
                forward[i], back[i] = forward[i] + max(m, 0), back[i] - min(m, 0)
    seventh = [r["c"][6] for r in rows if r.get("c") and r["p"] != rows[0]["p"]]        # from its first movement on: before that the switch may still be moved
    numbers = [r["sn"] for r in rows if r.get("sn") is not None]
    bad, judged = false_short(rows)
    deg = turned[-1] if turned else None
    return {"file": path.name, "seconds": round(rows[-1]["m"] - rows[0]["m"], 1) if rows else 0, "rows": len(rows), "whole": bool(end), "lost_lines": end.get("lost"),
            "degrees": deg, "direction": None if deg is None or abs(deg) < 360 else "cw" if deg < 0 else "ccw",
            "speed_range": sorted({next(w for top, w in RANGES if v < top) for v in seventh}), "heading_from": d[0].get("heading", {}).get("source", "phone" if turned else None),
            "heading_unknown_rows": len(rows) - len(turned), "heading_gaps": end.get("heading", {}).get("gaps"),
            "sonar_lines": len(set(numbers)), "sonar_lines_missing": numbers[-1] - numbers[0] + 1 - len(set(numbers)) if numbers else None, "sonar_no_answer_rows": sum(r["s"] is None or any(r["s"][i] == -1 for i in FITTED) for r in rows),
            "sonar_false_short_share": round(bad / judged, 3) if judged else None,
            "forward_m": dict(zip(WHEELS, (round(v, 1) for v in forward))), "back_m": dict(zip(WHEELS, (round(v, 1) for v in back)))}


def words(f: dict) -> str:
    s = round(f["seconds"])
    wrong = [t for on, t in ((not f["whole"], "NO END: it is still running, or the power went"), (f["lost_lines"], f"{f['lost_lines']} lines lost"),
                             (f["heading_unknown_rows"], f"heading unknown in {f['heading_unknown_rows']} of {f['rows']} rows"), (f["heading_gaps"], f"{f['heading_gaps']} gap(s): the turn may be off"),
                             (f["sonar_lines_missing"], f"{f['sonar_lines_missing']} sensor lines in no row"), (f["sonar_no_answer_rows"], f"a sensor without an answer in {f['sonar_no_answer_rows']} rows")) if on]
    turned = "turn not known" if f["degrees"] is None else f"{f['degrees'] / 360:+.2f} turns ({f['direction']})"
    return f"{f['file']}: {s // 60}:{s % 60:02d}, {turned}, range {'/'.join(f['speed_range'])}; " + ("; ".join(wrong) or "nothing wrong")


def enter(folder: Path, f: dict):
    book = folder / "runs.jsonl"
    old = [json.loads(ln) for ln in book.read_text(encoding="utf-8").splitlines()] if book.exists() else []
    new = sorted([x for x in old if x["file"] != f["file"]] + [f], key=lambda x: x["file"])
    book.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in new), encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path)
    ap.add_argument("file")
    ap.add_argument("--recoveries", action="store_true")
    ap.add_argument("--shadow", action="store_true", help="nets rode along (Task 25): net/train.py leaves these out")
    ap.add_argument("--said", default="")
    a = ap.parse_args()
    f = facts(a.folder / a.file) | {"recoveries": a.recoveries, "said": a.said, **({"shadow": True} if a.shadow else {})}
    enter(a.folder, f)
    print(words(f))
