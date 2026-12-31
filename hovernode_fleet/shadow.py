"""Small nets ride along (Task 25; A2 since Task 26). SHADOW MODE: what they would have done with the sticks goes into the recording and onto the phone's
page, and nowhere else. No rule, no move and no drive reads it. The one mode in which a net may steer (pilot.py) uses Net and Inputs from here, with its own
file and its own history, never what rides along.

Trained on the workstation (net/train.py), read here from its files (net/models/), worked out in plain Python: about 1000 products a net and row.
The inputs are made from each finer row of a recording as it is written, exactly as in training: inputs() in net/train.py is the reference and
net/check.py compares the two on whole recorded runs. One difference is meant: where the heading is unknown the Pi holds the last known rate, while the
training, which knows the whole run, draws a line across.

In each finer row:  "q": [A's steering, A's throttle, B's steering, B's throttle, ms it took, A2's steering, A2's throttle], (stick in us - 1500) / 500,
steering + to the right. The last two are there since Task 26. A2 aims at the stick half a second ahead. "q" is null for the first second of a
recording, while the history fills; B's two are null as long as no rate has been known."""
from __future__ import annotations

import hashlib
import json
import logging
import math
import time
from collections import deque
from pathlib import Path

log = logging.getLogger("hovernode_fleet")

LETTERS = ("a", "b", "a2")
AT = {"a": 0, "b": 2, "a2": 5}         # where each net's two stand in "q"


class NetError(ValueError):
    """Not a net this program can work out."""


class Net:
    def __init__(self, path: str | Path):
        raw = Path(path).read_bytes()
        d = json.loads(raw)
        i = d["inputs"]
        self.letter, self.file, self.sha = d["net"], Path(path).name, hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()[:12]
        self.made = (tuple(i["sensors"]), i["window_rows"], i["far_mm"], tuple(i["lags_rows"]))
        self.rate = i["rate_divided_by"]
        self.layers = [list(zip(la["weights"], la["bias"])) for la in d["layers"]]
        if d["activation"] != "tanh, the last layer plain" or i["rows_a_second"] != 10:
            raise NetError(f"{self.file}: made for something else")
        n = len(self.made[0]) * len(self.made[3]) + (self.rate is not None)
        for la in self.layers:
            if any(len(w) != n or not all(map(math.isfinite, (*w, b))) for w, b in la):
                raise NetError(f"{self.file}: the layers do not fit")
            n = len(la)
        if n != 2:
            raise NetError(f"{self.file}: it must give steering and throttle")

    def out(self, x: list) -> list:
        *inner, last = self.layers
        for la in inner:
            x = [math.tanh(math.sumprod(w, x) + b) for w, b in la]
        return [math.sumprod(w, x) + b for w, b in last]


class Inputs:
    """The inputs of one recording, row by row."""

    def __init__(self, made: tuple):
        self.sensors, window, self.far, self.lags = made
        self.raw, self.mid, self.rate = deque(maxlen=window), deque(maxlen=max(self.lags) + 1), None

    def row(self, d: dict) -> list | None:
        """The distances of this row and of the lags before it; None while there are too few rows. The rate is kept beside it, in degrees a second."""
        self.raw.append(d.get("s"))
        now = []
        for i in self.sensors:
            v = sorted(s[i] for s in self.raw if s is not None and s[i] is not None and s[i] > 0)
            k = len(v) // 2
            now.append(min(self.far, (v[k] if len(v) % 2 else (v[k - 1] + v[k]) / 2) if v else self.far) / self.far)
        self.mid.append(now)
        y = d.get("y")
        if y and y[1] is not None:
            self.rate = y[1]
        if len(self.mid) < self.mid.maxlen:
            return None
        return [v for lag in self.lags for v in self.mid[-1 - lag]]


class Ride:
    """The nets beside one recording."""

    def __init__(self, nets: dict[str, Net]):
        self.nets, self.inputs = nets, {n.made: Inputs(n.made) for n in nets.values()}      # nets that are fed alike share a history
        self.last = None                               # for the phone's page: steering of [Scott, A, B, A2] in the newest row

    def row(self, d: dict) -> list | None:
        t0 = time.perf_counter()
        x, out = {made: i.row(d) for made, i in self.inputs.items()}, []
        if None in x.values():
            return None
        for net in self.nets.values():
            rate = self.inputs[net.made].rate
            if net.rate is None:
                out += net.out(x[net.made])
            else:
                out += net.out([*x[net.made], rate / net.rate]) if rate is not None else [None, None]
        out = [v if v is None else round(v, 4) for v in out]
        c = d.get("c")
        self.last = [None if not c else round((c[0] - 1500) / 500, 2), *(v if v is None else round(v, 2) for v in out[::2])]
        return [*out[:4], round((time.perf_counter() - t0) * 1000, 2), *out[4:]]


def load(path: str | Path) -> dict[str, Net] | None:
    """The nets named in config/shadow.json; None: off, and off too for anything that is not exactly right. The program runs without them."""
    try:
        files = json.loads(Path(path).read_text(encoding="utf-8"))["nets"]
        if files is None:
            return None
        nets = {k: Net(files[k]) for k in LETTERS}
        if len(files) != len(LETTERS) or any(k != n.letter for k, n in nets.items()):
            raise NetError(f"it must name {', '.join(LETTERS)}, each with its own file")
        for n in nets.values():
            n.out([0.0] * len(n.layers[0][0][0]))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError) as e:
        log.error("NO NETS RIDE ALONG: %s: %s", path, e)
        return None
    log.warning("THREE NETS RIDE ALONG, recorded and shown only, nothing steers by them: %s", ", ".join(f"{k} {n.sha}" for k, n in nets.items()))
    return nets
