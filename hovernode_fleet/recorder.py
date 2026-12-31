"""Record a drive (Task 10 Part C): every whole R and C line of one machine's nodes, with the Pi's own time of arrival.

The Pi only listens: nothing here sends anything. One file per recording, one JSON object per line:
  {"k": "header", ...}                  machine, start, the program's commit, the nodes with firmware and settings
  {"m": 5021.3312, "w": 1798..., "n": "LF", "l": "R ms=..."}     a node's line, exactly as it came
  {"m": ..., "w": ..., "n": "LF", "l": "R ms=...", "old": 27.3}   the same, but the chip had stored it that many seconds: it
                                        came in a burst after its port was opened. History: `m` is not when it was so
  {"k": "machine", "m": ..., "w": ..., "e": "move 3: chat asked ..."}   the machine's own events (Task 12)
  {"m": ..., "w": ..., "n": "LF", "e": "stop: ..."}              an event (stops, marks, attached, detached ...)
  {"k": "row", "m": ..., "w": ..., "p": [LF, RF, LR, RR], "a": [...], "u": [...], "c": [10 channels], "s": [6], "sn": ..., "h": [mm, who, turns/s], "y": [4]}   the finer recording
                                        (Task 18, off unless config/recording.json says so): `p` each wheel's counts as the node says them (wire
                                        sign), `a` how old each count is in ms, `u` its push in %, `c` the transmitter's first ten channels in us (9 and 10
                                        are its two dials), `h` "how close" as in force (not for a net: a stretch has its own distances, said at its start), who set it, and the speed a move is held to,
                                        `s` the six distances in mm (0 nothing, -1 no answer), `sn` the sensor board's own line number they
                                        came with (the same twice: no new line since; a jump: lines lost, or two came between rows). null where there is none
                                        `y` the heading (Task 23, heading.py; the header names its source; not there without one): [degrees turned since the recording began, + to
                                        the left; degrees a second; age of the last reading in ms; gaps so far]. The angle is that of the last reading, so
                                        of the moment m - age. Unknown (nothing for half a second): the first two are null. What was turned in a gap is lost
                                        and the angle goes on without it. Zero is the first row with a heading: `from_s` in the end line says when that was
                                        `q` what the nets that ride along would have done with the sticks (Tasks 25 and 26, shadow.py; not there without them)
                                        `by` who has the wheels in this row (Task 26, pilot.py; not there without it): ["net" | "scott" | "pi" | null, the net's
                                        steering in use, a mark]. The mark is there in the first 5 s of Scott's driving after the net's: "correction" where Scott took over
                                        from a running stretch, "after" one that had ended by itself
  {"k": "node", ...}                    a node that joined, or was read again, while recording
  {"k": "end", ...}                     why it ended, and a summary
`m` is the Pi's monotonic clock and `w` its wall clock, both in seconds, when the line was read from the port. Line the
wheels up on `m`, never on the lines' own ms= (request 004: the chips' clocks differ by about 50 ppm).

Every drive is recorded by itself too (Task 15, Fleet.auto_record): from enable on to enable off, radio or Pi, in a file of its own whose name
ends in _auto and whose header says "auto": true. The Record button works beside it: both files then get every line.

A line handed over is only put in a queue: the links' threads never wait for the SD card (one of them may be driving).
"""
from __future__ import annotations

import json
import logging
import os
import re
import shutil
import threading
import time
from collections import deque
from pathlib import Path

from .protocol import IFACE_WORDS, PATTERNS
from .shadow import Ride

log = logging.getLogger("hovernode_fleet")

FORMAT = "hovernode-recording 1"
LIMIT_S = 2 * 3600.0                  # a recording stops by itself after this long ...
LIMIT_BYTES = 100_000_000             # ... or at this size, whichever comes first
FREE_MIN_BYTES = 1_000_000_000        # no recording is started (or goes on) with less room than this on the card
WRITE_EVERY_S = 0.5
SYNC_EVERY_S = 5.0                    # to the card itself this often: what a pulled battery can cost
QUEUE_MAX = 50_000
NAME_OK = re.compile(r"[A-Za-z0-9_-]{1,80}\.jsonl")
DEAD_EVENT = "WHEEL CHECK: "          # how the dead-encoder mark's event starts (fleet.py)
HANG_EVENT = "HANG "


def load_rows(path: str | Path) -> float:
    """Rows a second of the finer recording from config/recording.json; 0: off, and off too for anything that is not exactly right."""
    try:
        v = json.loads(Path(path).read_text(encoding="utf-8"))["rows_a_second"]
        good = v is None or not isinstance(v, bool) and isinstance(v, (int, float)) and 1 <= v <= 10
    except (OSError, ValueError, KeyError, TypeError) as e:
        v, good = e, False
    if not good:
        log.error("NO FINER RECORDING: %s must have rows_a_second, null or 1 to 10: %s", path, v)
    return float(v) if good and v else 0.0


class RecordError(RuntimeError):
    """Not started, not found, or not readable, in plain words."""


def hms(seconds: float) -> str:
    s = int(round(seconds))
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def size_words(n: int) -> str:
    return f"{n / 1e6:.1f} MB" if n >= 100_000 else f"{n / 1e3:.1f} kB"


class Summary:
    """Duration, and per wheel: top speed, stops, dead-encoder marks, lines, the longest gap between R lines."""

    def __init__(self):
        self.m0 = self.m1 = None
        self.nodes: dict[str, dict] = {}
        self.moves: list = []

    def _node(self, n: str) -> dict:
        return self.nodes.setdefault(n, {"R": 0, "C": 0, "top": 0.0, "stops": [], "marks": [], "hangs": 0, "old": 0,
                                         "gap_s": 0.0, "_r": None, "_f": None})

    def feed(self, d: dict):
        if d.get("k") in ("header", "node"):
            for nd in d.get("nodes", [d]):
                f = {"F": -1, "R": 1}.get(nd.get("fwd_dir"))
                if nd.get("n"):
                    self._node(nd["n"])["_f"] = f
            if d["k"] == "header":
                self.m0 = self.m1 = d.get("mono")
            return
        if d.get("k") == "machine" and d.get("e", "").startswith(("move", "route")):
            self.moves.append([round(d["m"] - (self.m0 or d["m"]), 1), d["e"]])
            return
        if "n" not in d or "m" not in d:
            return
        self.m1 = d["m"]
        if self.m0 is None:
            self.m0 = d["m"]
        nd = self._node(d["n"])
        if "e" in d:
            e = d["e"]
            if e.startswith("stop: "):
                nd["stops"].append([round(d["m"] - self.m0, 1), e[6:]])
            elif e.startswith(DEAD_EVENT) and "pushed but no counts" in e:
                nd["marks"].append([round(d["m"] - self.m0, 1), e[len(DEAD_EVENT):]])
            elif e.startswith(HANG_EVENT):
                nd["hangs"] += 1
            return
        if "old" in d:
            nd["old"] += 1
            return
        line = d.get("l", "")
        if line.startswith("L "):
            return
        if line.startswith("C "):
            nd["C"] += 1
            return
        p = PATTERNS["R"].match(line)
        if not p:
            return
        nd["R"] += 1
        if nd["_r"] is not None:
            nd["gap_s"] = max(nd["gap_s"], round(d["m"] - nd["_r"], 2))
        nd["_r"] = d["m"]
        v = float(p["tps"]) * (nd["_f"] or 1)
        if abs(v) > abs(nd["top"]):
            nd["top"] = round(v, 2)

    def result(self) -> dict:
        return {"seconds": round((self.m1 or 0) - (self.m0 or 0), 1), "moves": self.moves[:200],
                "nodes": {n: {k: v for k, v in d.items() if not k.startswith("_")} | {"sign_known": d["_f"] is not None}
                          for n, d in self.nodes.items()}}


def node_facts(st, label: str) -> dict:
    """What a recording says of a node. The settings are the fleet's own reads: never the Wi-Fi password."""
    return {"n": label, "chip": st.chip, "name": st.name, "position": st.position, "side": st.side, "fwd_dir": st.fwd_dir,
            "fw": st.fw, "iface": st.iface, "mode": st.mode, "port": st.port, "connected": st.connected,
            "standin": st.standin, "boot": st.boot, "ms": st.ms, "stops": st.stops, "flt": st.flt,
            "settings": dict(st.cfg)}


class Active:
    """One running recording and its writer thread."""

    def __init__(self, path: Path, machine: str, states: list, commit: str, clock, limit_s: float, limit_bytes: int,
                 on_end, free=None, auto: bool = False, sensors: dict | None = None, heading=None, nets=None):
        self.path, self.machine, self.clock, self.auto = path, machine, clock, auto
        self.limit_s, self.limit_bytes, self.on_end = limit_s, limit_bytes, on_end
        self.free = free or (lambda: shutil.disk_usage(path.parent).free)
        self.q: deque = deque()
        self.lost = 0
        self.lines = 0
        self.heading, self.turned = heading, None       # heading.Heading or None; what this recording says of it
        self.ride = Ride(nets) if nets else None        # the nets that ride along: written into the rows, read by nobody else
        self.bytes = 0
        self.labels: dict[str, str] = {}
        self.sum = Summary()
        self.started, self.wall = clock(), time.time()
        self.why: str | None = None
        self.wake = threading.Event()
        self.done = threading.Event()
        self.f = open(path, "x", encoding="utf-8", newline="\n")
        self._write({"k": "header", "format": FORMAT, "machine": machine, "auto": auto,
                     "started": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(self.wall)),
                     "wall": round(self.wall, 3), "mono": round(self.started, 4), "program": commit,
                     "speaks": IFACE_WORDS, "limit_s": limit_s, "limit_bytes": limit_bytes,
                     "clock": "m = the Pi's monotonic clock, w = its wall clock, seconds, when the line was read; "
                              "line the wheels up on m, not on ms=",
                     "signs": "lines are as the node sent them (wire sign); + for the machine is wire x -1 with fwd_dir F, "
                              "x +1 with R",
                     "sensors": sensors, **self._way(), **({"nets": {k: {"file": n.file, "sha256": n.sha} for k, n in nets.items()}} if nets else {}),
                     "nodes": [node_facts(s, self.label(s)) for s in states]})
        self.f.flush()
        self.thread = threading.Thread(target=self._run, name=f"record-{machine}", daemon=True)
        self.thread.start()

    def label(self, st) -> str:
        """LF, or the chip's last four when it has no position or another chip of this recording has it."""
        if st.chip not in self.labels:
            four = st.chip.replace(":", "")[-4:]
            name = st.position or four
            self.labels[st.chip] = f"{name}-{four}" if name in self.labels.values() else name
        return self.labels[st.chip]

    def _way(self) -> dict:
        """For the first and the last line: where the heading comes from, whether it is known now, and how well its clock is matched to the Pi's."""
        if self.heading is None:
            return {}
        h = self.heading.at(self.clock())
        return {"heading": {"known": h["known"], "clock_good_to_ms": h["good_to_ms"], "clock_note": self.heading.CLOCK_NOTE,
                            "source": self.heading.SOURCE, **(self.turned or {})}}

    def turn(self, h: dict) -> list:
        """The heading for one row, counted from this recording's first row that had one."""
        s = self.turned = self.turned or {"rows": 0, "unknown_rows": 0, "from_s": None, "degrees": None, "gaps": 0, "gap_s": 0.0}
        s["rows"] += 1
        if h["known"] and s["from_s"] is None:
            s["from_s"], self.zero = round(self.clock() - self.started, 1), h
        if s["from_s"] is not None:
            s["gaps"], s["gap_s"] = h["gaps"] - self.zero["gaps"], round(h["gap_s"] - self.zero["gap_s"], 2)
        age = None if h["age"] is None else round(h["age"])
        if not h["known"]:
            s["unknown_rows"] += 1
            return [None, None, age, s["gaps"]]
        s["degrees"] = round(h["total"] - self.zero["total"], 2)
        return [s["degrees"], round(h["rate"], 1), age, s["gaps"]]

    def shadow(self, d: dict) -> list | None:
        """What the nets would have done in this row. Whatever goes wrong in there, the row is written."""
        try:
            return self.ride.row(d)
        except Exception:  # noqa: BLE001
            log.exception("the nets that ride along failed: none in the rest of this recording")
            self.ride.row = lambda d: None
            self.ride.last = None
            return None

    def put(self, d: dict):
        if self.why is not None:
            return
        if len(self.q) >= QUEUE_MAX:
            self.lost += 1
            return
        self.q.append(d)

    def stop(self, why: str):
        if self.why is None:
            self.why = why
        self.wake.set()

    def _write(self, d: dict):
        s = json.dumps(d, separators=(",", ":"), ensure_ascii=True) + "\n"
        self.f.write(s)
        self.bytes += len(s)
        self.sum.feed(d)
        if "l" in d:
            self.lines += 1

    def _drain(self):
        while self.q:
            self._write(self.q.popleft())

    def _run(self):
        synced = self.clock()
        try:
            while self.why is None:
                self.wake.wait(WRITE_EVERY_S)
                self._drain()
                self.f.flush()
                now = self.clock()
                if now - synced >= SYNC_EVERY_S:
                    synced = now
                    os.fsync(self.f.fileno())
                    if self.free() < FREE_MIN_BYTES:
                        self.stop("the card is nearly full")
                if now - self.started >= self.limit_s:
                    self.stop(f"the limit of {self.limit_s / 3600:g} h")
                elif self.bytes >= self.limit_bytes:
                    self.stop(f"the limit of {self.limit_bytes / 1e6:g} MB")
            self._drain()
            now = self.clock()
            self.sum.m1 = now
            self._write({"k": "end", "why": self.why, "m": round(now, 4), "w": round(time.time(), 3), "lines": self.lines,
                         "lost": self.lost, **self._way(), "summary": self.sum.result()})
            self.f.flush()
            os.fsync(self.f.fileno())
        except (OSError, ValueError) as e:
            self.why = f"IT COULD NOT BE WRITTEN: {e}"
            log.error("recording %s: %s", self.path.name, e)
        finally:
            try:
                self.f.close()
            except OSError:
                pass
            self.done.set()
            self.on_end(self)

    def view(self) -> dict:
        return {"name": self.path.name, "seconds": self.clock() - self.started, "bytes": self.bytes, "lines": self.lines,
                "lost": self.lost}


class Recorder:
    def __init__(self, folder: str | Path, commit: str = "not known", clock=time.monotonic, limit_s: float = LIMIT_S,
                 limit_bytes: int = LIMIT_BYTES, on_end=None, free=None):
        self.folder, self.commit, self.clock = Path(folder), commit, clock
        self.limit_s, self.limit_bytes, self.free = limit_s, limit_bytes, free
        self.on_end = on_end or (lambda machine, text: None)
        self.sensors: dict | None = None        # where the distance sensors sit (config/sonar.json), for the first line of each file
        self.heading = None                     # where the heading comes from (heading.Heading: the phone), if anything is set up
        self.nets = None                        # the nets that ride along (shadow.load), if any are set up
        self.active: dict[str, Active] = {}     # machine -> the recording its button started
        self.autos: dict[str, Active] = {}      # machine -> the one that started by itself
        self.lock = threading.Lock()
        self.cache: dict[str, tuple] = {}       # name -> ((size, mtime), facts)
        self.version = 0                        # goes up when the list of files changes

    # ---------------------------------------------------------------- start and stop (the page)
    def _of(self, machine: str) -> list:
        return [a for d in (self.active, self.autos) if (a := d.get(machine)) is not None]

    def start(self, machine: str, states: list, auto: bool = False) -> str:
        if not machine:
            raise RecordError("no machine named")
        states = [s for s in states if s.machine == machine]
        if not any(s.connected for s in states):
            raise RecordError(f"no node of {machine} is attached")
        with self.lock:
            running = self.autos if auto else self.active
            if machine in running:
                raise RecordError(f"{machine} is already being recorded")
            try:
                self.folder.mkdir(parents=True, exist_ok=True)
                room = (self.free or (lambda: shutil.disk_usage(self.folder).free))()
                if room < FREE_MIN_BYTES:
                    raise RecordError(f"only {size_words(room)} free on the card")
                base = f"{re.sub(r'[^A-Za-z0-9_-]', '_', machine)}_{time.strftime('%Y-%m-%d_%H-%M-%S')}{'_auto' if auto else ''}"
                path = self.folder / f"{base}.jsonl"
                a = Active(path, machine, states, self.commit, self.clock, self.limit_s, self.limit_bytes, self._ended,
                           self.free, auto, self.sensors, self.heading, self.nets)
            except OSError as e:
                raise RecordError(f"the file could not be made: {e}") from e
            running[machine] = a
            self.version += 1
        return path.name

    def stop(self, machine: str, why: str = "Stop on the page", auto: bool = False):
        a = (self.autos if auto else self.active).get(machine)
        if a is None:
            raise RecordError(f"{machine} is not being recorded")
        a.stop(why)

    def close(self, why: str = "the fleet program stopped"):
        for a in (*self.active.values(), *self.autos.values()):
            a.stop(why)
            a.done.wait(3)

    def _ended(self, a: Active):
        with self.lock:
            running = self.autos if a.auto else self.active
            if running.get(a.machine) is a:
                del running[a.machine]
            self.version += 1
        self.on_end(a.machine, f"recording {a.path.name} ended: {a.why} ({hms(self.clock() - a.started)}, "
                               f"{size_words(a.bytes)})")

    # ---------------------------------------------------------------- what the links and the fleet hand over
    def line(self, st, text: str, now: float, wall: float, old: float = 0.0):
        for a in self._of(st.machine or ""):
            a.put({"m": round(now, 4), "w": round(wall, 3), "n": a.label(st), "l": text} |
                  ({"old": round(old, 1)} if old else {}))

    def event(self, st, text: str, wall: float):
        for a in self._of(st.machine or ""):
            a.put({"m": round(self.clock(), 4), "w": round(wall, 3), "n": a.label(st), "e": text})

    def machine_event(self, machine: str, text: str, wall: float):
        """An event of the machine itself: a move asked for, refused, started, ended."""
        for a in self._of(machine):
            a.put({"k": "machine", "m": round(self.clock(), 4), "w": round(wall, 3), "e": text})

    def wanted(self, machine: str) -> bool:
        return bool(self._of(machine))

    def row(self, machine: str, d: dict, now: float, wall: float):
        h = self.heading.at(now) if self.heading is not None else None
        for a in self._of(machine):
            r = {"k": "row", "m": round(now, 4), "w": round(wall, 3), **d, **({"y": a.turn(h)} if h is not None else {})}
            a.put(r | {"q": a.shadow(r)} if a.ride is not None else r)

    def state(self) -> dict | None:
        """The recording that runs (the one by itself, if two do): its seconds, the degrees turned in it, its gaps, and `steer` in the newest row, Scott's and each net's;
        None: none runs."""
        a = next(iter((*self.autos.values(), *self.active.values())), None)
        return a and {"seconds": round(self.clock() - a.started, 1), "degrees": (a.turned or {}).get("degrees"), "gaps": (a.turned or {}).get("gaps", 0),
                      **({"steer": a.ride.last} if a.ride is not None and a.ride.last else {})}

    def node(self, st):
        for a in self._of(st.machine or ""):
            a.put({"k": "node", "at": round(self.clock(), 4), **node_facts(st, a.label(st))})

    def view(self, machine: str, auto: bool = False) -> dict | None:
        a = (self.autos if auto else self.active).get(machine)
        return a.view() if a else None

    # ---------------------------------------------------------------- the files
    def path(self, name: str) -> Path:
        """The file of a recording by its plain name; anything that is not one is refused (no path can get out)."""
        if not NAME_OK.fullmatch(name or ""):
            raise RecordError("no recording of that name")
        p = self.folder / name
        if not p.is_file():
            raise RecordError("no recording of that name")
        return p

    def running(self, name: str) -> bool:
        return any(a.path.name == name for a in (*self.active.values(), *self.autos.values()))

    def items(self) -> list[dict]:
        """Every recording, newest first: name, machine, started, seconds, bytes, running, whole (it has its end)."""
        if not self.folder.is_dir():
            return []
        out, live = [], {a.path.name: a for a in (*self.active.values(), *self.autos.values())}
        for p in self.folder.iterdir():
            if not NAME_OK.fullmatch(p.name):
                continue
            if p.name in live:
                a = live[p.name]
                out.append({"name": p.name, "machine": a.machine, "wall": a.wall, "seconds": self.clock() - a.started,
                            "bytes": a.bytes, "running": True, "whole": False})
                continue
            try:
                s = p.stat()
                key = (s.st_size, s.st_mtime)
                if self.cache.get(p.name, (None,))[0] != key:
                    self.cache[p.name] = (key, self._look(p, s.st_size))
                out.append({**self.cache[p.name][1], "name": p.name, "bytes": s.st_size, "running": False})
            except (OSError, ValueError, KeyError) as e:
                out.append({"name": p.name, "machine": "?", "wall": 0, "seconds": None, "bytes": 0, "running": False,
                            "whole": False, "error": str(e)})
        return sorted(out, key=lambda d: d["wall"], reverse=True)

    @staticmethod
    def _look(p: Path, size: int) -> dict:
        """The head and the tail only: a long file is not read through for the list."""
        with open(p, "rb") as f:
            head = json.loads(f.readline())
            f.seek(max(0, size - 65536))
            tail = f.read().split(b"\n")
        last = None
        for raw in reversed(tail):
            try:
                last = json.loads(raw)
                break
            except ValueError:
                continue                      # cut off in mid-line by a power cut
        last = last or head
        m = last.get("m", last.get("at", head["mono"]))
        return {"machine": head.get("machine"), "wall": head.get("wall", 0), "seconds": max(0.0, m - head["mono"]),
                "whole": last.get("k") == "end"}

    def summary(self, name: str) -> dict:
        """The header, why it ended (None: it has no end, the power went or it is running), and the summary."""
        p = self.path(name)
        s = p.stat()
        key = ("sum", s.st_size, s.st_mtime)
        hit = self.cache.get("sum:" + name)
        if hit and hit[0] == key:
            return hit[1]
        end, summ = None, Summary()
        with open(p, encoding="utf-8") as f:
            head = json.loads(f.readline())
        with open(p, "rb") as f:                                     # a whole file carries its summary in its last line
            f.seek(max(0, s.st_size - 262144))
            raw = f.read().rstrip(b"\n").rsplit(b"\n", 1)[-1]
        try:
            d = json.loads(raw)
            end = d if d.get("k") == "end" else None
        except ValueError:
            pass
        if end is None:
            with open(p, encoding="utf-8") as f:
                for ln in f:
                    try:
                        summ.feed(json.loads(ln))
                    except ValueError:
                        continue
        out = {"name": name, "bytes": s.st_size, "header": head, "why": end["why"] if end else None,
               "lost": end["lost"] if end else None, "running": self.running(name),
               **(end["summary"] if end else summ.result())}
        self.cache["sum:" + name] = (key, out)
        return out


def program_commit(root: str | Path | None = None) -> str:
    """The commit this program was started from, with a mark if the checkout had changes."""
    import subprocess
    root = Path(root or Path(__file__).resolve().parents[1])
    try:
        def git(*a):
            return subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, timeout=5).stdout.strip()
        c = git("rev-parse", "--short", "HEAD")
        return (c + (" with changes" if git("status", "--porcelain", "--untracked-files=no") else "")) or "not known"
    except (OSError, subprocess.SubprocessError):
        return "not known"
