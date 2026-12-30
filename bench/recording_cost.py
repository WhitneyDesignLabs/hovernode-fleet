"""What the finer recording costs the Pi (Task 18), against stand-in wheels on pseudo-terminals: this program's own processor time and the
size of the file, with it off and at ten rows a second. Runs ON THE PI, beside the fleet program and without touching it or any real wheel.
    .venv/bin/python bench/recording_cost.py [seconds]
Both ways run at the same time, each with its own four stand-ins. The page is not part of it: the difference between the two is the cost.
"""
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def one(hz: float, seconds: float, folder: Path):
    from hovernode_fleet.fleet import Fleet, load_standins, scan_standins_pty
    from hovernode_fleet.recorder import Recorder
    cfg = json.loads((ROOT / "config" / "standins.json").read_text(encoding="utf-8")) | {"pty_dir": str(folder / "pty")}
    for s in cfg["standins"]:
        s.pop("tear_every_s", None), s.pop("restart_every_s", None)
    (folder / "standins.json").write_text(json.dumps(cfg), encoding="utf-8")
    wheels = subprocess.Popen([sys.executable, "-m", "hovernode_fleet.standin", str(folder / "standins.json")], cwd=ROOT, stdout=subprocess.DEVNULL)
    try:
        time.sleep(3)
        at = load_standins(folder / "standins.json")
        fleet = Fleet([lambda: scan_standins_pty(at)], recorder=Recorder(folder / "rec", "cost"))
        fleet.rows_hz = hz
        fleet.start()
        time.sleep(8)
        fleet.record_start("skid4")
        time.sleep(1)
        lines, cpu, t = sum(s.lines for s in fleet.nodes.values()), time.process_time(), time.monotonic()
        time.sleep(seconds)
        cpu, t = time.process_time() - cpu, time.monotonic() - t
        lines = sum(s.lines for s in fleet.nodes.values()) - lines
        fleet.record_stop("skid4")
        fleet.stop()
        path = next((folder / "rec").glob("*.jsonl"))
        rows = [json.loads(ln) for ln in open(path, encoding="utf-8")]
        first, last = rows[0]["mono"], next(r["m"] for r in rows if r.get("k") == "end")
        mine = [r for r in rows if r.get("k") == "row"]
        ages = sorted(a for r in mine[10:] for a in r["a"] if a is not None)
        print(f"{hz:g} rows a second: {100 * cpu / t:.1f} % of one core, {lines / t:.0f} lines a second read, "
              f"{path.stat().st_size / (last - first) * 3600 / 1e6:.1f} MB an hour, {len(mine) / (last - first):.1f} rows a second written" +
              (f"; a count is {ages[len(ages) // 2]} ms old in the middle, {ages[int(len(ages) * 0.99)]} ms at most in 99 of 100" if ages else ""), flush=True)
    finally:
        wheels.terminate()


if __name__ == "__main__":
    if len(sys.argv) > 3:
        one(float(sys.argv[1]), float(sys.argv[2]), Path(sys.argv[3]))
    else:
        seconds = sys.argv[1] if len(sys.argv) > 1 else "40"
        with tempfile.TemporaryDirectory(dir=Path.home()) as a, tempfile.TemporaryDirectory(dir=Path.home()) as b:   # not /tmp: that is memory, too small
            both = [subprocess.Popen([sys.executable, __file__, hz, seconds, d]) for hz, d in (("0", a), ("10", b))]
            sys.exit(max(p.wait() for p in both))
