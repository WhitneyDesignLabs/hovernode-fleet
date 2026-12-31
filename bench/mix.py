"""Do the net's steering and Scott's stick make the same curve (Task 26)?  python bench/mix.py RECORDING.jsonl [...]
The recorded sticks of a drive by radio go through the mix a net steers with (hovernode_fleet/pilot.py, config/pilot.json) and through the nodes' ramps, and
the wheel speeds that come out are held against what each node said it was told (vt) and against what its wheel did (counts). Only rows in MIDDLE.
+ is forward for the machine. "told": the node's own target at the same moment, within two rows; there it must fit. "did": over half a second, 0.3 s
later; there the floor has a say: tyres that scrub sideways turn less than told in a curve."""
from __future__ import annotations

import bisect
import json
import re
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hovernode_fleet import pilot  # noqa: E402
from hovernode_fleet.drive import NEUTRAL  # noqa: E402

WHEELS = ("LF", "RF", "LR", "RR")
TARGET = re.compile(r"^R .* vt=([+-][\d.]+) .*arm=1 .*src=radio")
UP, DOWN = 2.0, 4.0                     # turns/s a second: the nodes' ramps, 1 s to top speed 2 and 0.5 s back, the factory's


def judge(path: Path, cfg: pilot.Config) -> dict:
    lines = [json.loads(x) for x in open(path, encoding="utf-8")]
    node = {n["n"]: (n["settings"], -1 if n["fwd_dir"] == "F" else 1, n["side"] == "left") for n in lines[0]["nodes"]}
    rows, out = [d for d in lines if d.get("k") == "row"], {}
    at = [r["m"] for r in rows]
    for k, p in enumerate(WHEELS):
        s, sign, left = node[p]
        full, v, told = s["speed_max"] * s["range_mid"], 0.0, []
        good = [bool(r["c"]) and r["c"][4] > 1700 > r["c"][5] and 1250 <= r["c"][6] <= 1750 for r in rows]
        for r, ok in zip(rows, good):
            want = 0.0
            if ok:
                want = pilot.mix(pilot.share(r["c"][s["ibus_thr"] - 1], cfg.dead_us), pilot.share(r["c"][s["ibus_steer"] - 1], cfg.dead_us), cfg.steer_gain)[0 if left else 1] * full
                want = 0.0 if abs(want) < NEUTRAL * full else want
            step = .1 * (UP if abs(want) > abs(v) and want * v >= 0 else DOWN)
            v = want if abs(want - v) <= step else v + (step if want > v else -step)
            told.append(v)
        off = []
        for d in lines:
            if d.get("n") == p and "old" not in d and (m := TARGET.match(d.get("l", ""))):
                i = bisect.bisect(at, d["m"]) - 1
                if 0 <= i < len(rows) and good[i]:
                    off.append(min(abs(told[j] - float(m[1]) * sign) for j in range(max(0, i - 2), min(len(rows), i + 3))))
        x, y = [], []
        for i in range(3, len(rows) - 4):
            a, b = rows[i - 1]["p"][k], rows[i + 4]["p"][k]
            if a is not None and b is not None and all(good[i - 3:i + 5]):
                x.append(sum(told[i - 3:i + 3]) / 6)
                y.append((b - a) * sign / s["cpr"] / (at[i + 4] - at[i - 1]))
        big = [a * b > 0 for a, b in zip(x, y) if abs(a) > .15]
        out[p] = {"told_apart": round(st.median(off), 3), "told_9_of_10": round(sorted(off)[int(len(off) * .9)], 3), "lines": len(off), "same_way_pct": round(100 * sum(big) / len(big), 1),
                  "mean_told": round(st.mean(x), 3), "mean_did": round(st.mean(y), 3), "correlation": round(st.correlation(x, y), 2)}
    return out


if __name__ == "__main__":
    cfg = pilot.load_config(ROOT / "config" / "pilot.json")
    for f in sys.argv[1:]:
        print(Path(f).name)
        for p, d in judge(Path(f), cfg).items():
            print(f"  {p}: told: apart {d['told_apart']:.3f} turns/s in the middle, 9 of 10 under {d['told_9_of_10']:.3f} ({d['lines']} lines) | did: the same way in {d['same_way_pct']:.1f} %, "
                  f"mean {d['mean_told']:+.3f} told, {d['mean_did']:+.3f} done, correlation {d['correlation']:.2f}")
