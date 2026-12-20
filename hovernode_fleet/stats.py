"""The stats log: one JSON line a minute about every node and about this process (`--stats-log <file>`).

For soak runs and for looking back at a bench session. Counters only: no raw lines, so nothing here can carry the
node's setup password.
"""
from __future__ import annotations

import json
import logging
import os
import threading
import time

log = logging.getLogger("hovernode_fleet")


def _proc_status() -> dict:
    """RSS (MB), OS threads and open files for this process. Linux reads /proc; elsewhere what Python can see."""
    out = {"rss_mb": None, "threads": threading.active_count(), "open_files": None}
    try:
        with open("/proc/self/status", encoding="ascii") as f:
            for ln in f:
                if ln.startswith("VmRSS:"):
                    out["rss_mb"] = round(int(ln.split()[1]) / 1024, 2)
                elif ln.startswith("Threads:"):
                    out["threads"] = int(ln.split()[1])
        out["open_files"] = len(os.listdir("/proc/self/fd"))
    except OSError:
        pass
    return out


def record(fleet, now_wall: float | None = None) -> dict:
    """One stats record: time, the process, and per node its counters."""
    now_wall = time.time() if now_wall is None else now_wall
    t = os.times()
    rec = {"time": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(now_wall)), "unix": round(now_wall, 1),
           "proc": dict(_proc_status(), cpu_s=round(t.user + t.system, 2)),
           "browsers": getattr(fleet, "browsers", None), "nodes": []}
    for n in fleet.snapshot():
        rec["nodes"].append({
            "chip": n["chip"], "standin": n["standin"], "connected": n["connected"],
            "lines": n["lines"], "dropped": n["dropped"], "other": n["unknown"], "withheld": n["secret"],
            "boot": n["boot"], "ms": n["ms"],
            "age_s": None if n["age"] is None else round(n["age"], 2),
            "restarts": n["restarts"], "restarted": n["restarted_recently"],
            "unsupported": n.get("unsupported", 0), "stops": n.get("stops"), "mode": n.get("mode"),
        })
    return rec


def append(path: str, rec: dict):
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, separators=(",", ":")) + "\n")


class StatsLogger:
    """Appends a record to `path` every `every_s` seconds (the first one at once) until stopped."""

    def __init__(self, fleet, path: str, every_s: float = 60.0):
        self.fleet, self.path, self.every_s = fleet, path, every_s
        self._stop = threading.Event()
        self.thread = threading.Thread(target=self._run, name="stats-log", daemon=True)

    def start(self):
        self.thread.start()

    def stop(self):
        self._stop.set()

    def _run(self):
        while True:
            try:
                append(self.path, record(self.fleet))
            except Exception:                      # a full disk must not stop the fleet program
                log.exception("stats log: could not write %s", self.path)
            if self._stop.wait(self.every_s):
                return
