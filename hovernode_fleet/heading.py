"""The phone's browser as the robot's heading sensor (Tasks 22 and 23). RECORDED AND SHOWN ONLY: no rule and no move uses it.

The phone lies flat on the robot with our own page open in Chrome (https://<pi>:8443). The page posts the turn rate, about 60 readings a second, four
posts a second; the angle about the upright axis is added up here, + to the left seen from above. HTTPS because a browser gives its motion sensors
only to a secure page; the certificate is made here once by openssl and its key is kept outside the repo. The page loads nothing from, and sends
nothing to, any other address (the headers forbid it to the browser as well). Anybody in the home network could post to it: one more reason that
nothing may steer by it.

Unknown: no reading for half a second. A gap: half a second or more with no reading taken at all (screen off, Chrome in the background, Start tapped
again): what the robot turned meanwhile is lost, the angle goes on from where it was, and the gap is counted. A Wi-Fi that stalls is no gap: the
page keeps its readings (a little over two minutes of them) and sends them later. When the Pi has not answered for two minutes the page stops by itself
and lets the phone sleep (Task 24).

The answer to each post carries what the page shows, large, for somebody across the room (status()).

The clocks. A reading carries the sensor's own time, which on Android is not the page's. Two steps lead to the Pi's monotonic clock:
  page to Pi: each post is a round trip. The Pi's time in the answer lies between the page's times of sending and receiving, so the middle is right to
              half the trip. The shortest trip of the last minute counts, and its half is `good_to_ms`.
  sensor to page: the least time seen between a reading's stamp and its arrival in the page. What the browser itself needs at least to hand a reading
              over cannot be seen from here and is NOT in good_to_ms: a reading may be older than said by that much.

Alone, on any PC, for a chair test:  python -m hovernode_fleet.heading [--log FILE.jsonl] [--plain]      the large number is at /desk"""
from __future__ import annotations

import argparse
import json
import logging
import math
import socket
import ssl
import subprocess
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .sonar import NAMES, SILENT

log = logging.getLogger("hovernode_fleet")

HERE, KEYS, PORT = Path(__file__).resolve().parent, Path.home() / ".hovernode" / "phone_heading", 8443
MOST_BYTES = 1_000_000
UNKNOWN_MS = GAP_MS = 500.0
MATCH_KEEP_MS = 60_000.0                               # two clocks drift apart by a few ms in this time at most
MOST_RATE, MOST_UP = 100.0, 1.1                        # rad/s and a unit vector: more is not a reading
CERT_DAYS = 365
PAGES = {"/": "heading_phone.html", "/desk": "heading_desk.html"}
ONLY_US = "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; form-action 'none'; base-uri 'none'"


def number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) < 1e15       # a NaN is not less than anything


class Least:
    """The entry with the smallest key of the last minute."""

    def __init__(self, keep: float = MATCH_KEEP_MS):
        self.keep, self.q = keep, deque()

    def add(self, now: float, key: float, value: float):
        while self.q and self.q[-1][1] >= key:
            self.q.pop()
        self.q.append((now, key, value))
        while now - self.q[0][0] > self.keep:
            self.q.popleft()

    def best(self) -> tuple | None:
        return self.q[0][1:] if self.q else None


class Heading:
    """What the phone says. All times in here are ms; `clock` is the Pi's monotonic clock in s. Another source of a turn rate would have to offer the
    same at(), SOURCE and CLOCK_NOTE: the recorder and the views know nothing else of it."""

    SOURCE = "phone"
    CLOCK_NOTE = "half the shortest round trip of the last minute; the browser's own delay in handing a reading over is not in it"

    def __init__(self, clock=time.monotonic, log_file: Path | None = None):
        self.clock, self.log_file, self.lock = clock, log_file, threading.Lock()
        self.status = None                             # what the page is to show: a function, or None
        self.run = self.epoch = self.last = self.first = self.to_pi = self.good_to = None
        self.total = self.zero = 0.0                   # degrees since this program began, and what that was at the last Start; never set back
        self.n = self.gaps = 0
        self.gap_s = self.arrived = 0.0
        self.trips, self.leads, self.recent = Least(), Least(), deque()

    # ---------------------------------------------------------------- from the phone
    def take(self, d: dict) -> float:
        """One post. The answer is the Pi's time in ms. ValueError, KeyError or TypeError: not readings, and nothing of it is kept."""
        run, epoch, rows, trip, lead = d["run"], d.get("epoch", 0), d["rows"], d.get("trip"), d.get("lead")
        if not number(run) or not number(epoch) or not isinstance(rows, list) or not all(
                isinstance(r, list) and len(r) == 8 and all(map(number, r[:7])) and max(map(abs, r[1:4])) <= MOST_RATE and max(map(abs, r[4:7])) <= MOST_UP for r in rows):
            raise ValueError("not readings")
        if trip is not None and not (isinstance(trip, list) and len(trip) == 3 and all(map(number, trip)) and trip[1] >= trip[0]) or lead is not None and not number(lead):
            raise ValueError("not times")
        with self.lock:
            now = self.clock() * 1000
            if self.run is not None and run < self.run:
                return now                             # a page left open somewhere, from before the last Start
            if run != self.run:
                self.gaps += self.last is not None
                self.run, self.last, self.first, self.to_pi, self.good_to, self.epoch, self.zero, self.n = run, None, None, None, None, None, self.total, 0
                self.recent.clear()
            if epoch != self.epoch:                    # the page's clock stood still while the phone slept: match it anew. The sensor's did not, so to_pi still holds
                self.epoch, self.trips, self.leads = epoch, Least(), Least()
            if trip is not None and now - MATCH_KEEP_MS < trip[2] <= now:
                self.trips.add(now, (trip[1] - trip[0]) / 2, trip[2] - (trip[0] + trip[1]) / 2)
            if lead is not None:
                self.leads.add(now, lead, lead)
            if self.trips.best() and self.leads.best():
                self.good_to, shift = self.trips.best()
                self.to_pi = shift + self.leads.best()[0]
            for r in rows:
                self._reading(*r[:7])
            if rows:
                self.arrived = now
            self._write({"run": run, "rows": rows, "epoch": epoch, "trip": trip, "lead": lead, "m": now})
            return now

    def _reading(self, t, x, y, z, ux, uy, uz):
        w = math.degrees(x * ux + y * uy + z * uz)
        if self.last is not None:
            step = t - self.last[0]
            if step <= 0:
                return                                 # sent twice: an answer of ours got lost
            if step < GAP_MS:
                self.total += (w + self.last[1]) / 2 * step / 1000
            else:
                self.gaps, self.gap_s = self.gaps + 1, self.gap_s + step / 1000
        self.first = t if self.first is None else self.first
        self.last, self.n = (t, w), self.n + 1
        self.recent.append(t)
        while self.recent[0] <= t - 2000:
            self.recent.popleft()

    def said(self, d: dict):
        text = str(d["say"])[:400]
        with self.lock:
            self._write({"say": text, "run": d.get("run"), "at": d.get("at")})
        log.info("the phone: %s", ascii(text))

    def _write(self, d: dict):
        if self.log_file:
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps({"w": round(time.time(), 3), **d}) + "\n")

    # ---------------------------------------------------------------- to the program
    def at(self, now: float) -> dict:
        """The heading at the Pi's time `now` (s). `total` is the angle at the last reading, `age` ms ago, not at `now`."""
        with self.lock:
            age = None if self.last is None or self.to_pi is None else max(0.0, now * 1000 - self.last[0] - self.to_pi)
            return {"known": age is not None and age <= UNKNOWN_MS, "total": self.total, "since_start": self.total - self.zero, "rate": self.last[1] if self.last else None,
                    "age": age, "gaps": self.gaps, "gap_s": self.gap_s, "good_to_ms": None if self.good_to is None else round(self.good_to, 1)}

    def live(self) -> dict:
        """For the large number at /desk."""
        now = self.clock()
        h = self.at(now)
        with self.lock:
            return {"degrees": round(h["since_start"], 2), "rate": len(self.recent) / 2, "seconds": (self.last[0] - self.first) / 1000 if self.last else 0, "n": self.n,
                    "gaps": h["gaps"], "gap_s": round(h["gap_s"], 2), "age": (now * 1000 - self.arrived) / 1000 if self.last else None, "good_to_ms": h["good_to_ms"]}


def handler(heading: Heading):
    class Face(BaseHTTPRequestHandler):
        protocol_version, timeout = "HTTP/1.1", 60
        wbufsize, disable_nagle_algorithm = -1, True   # an answer is one packet, at once: a shorter round trip, less radio traffic

        def answer(self, code: int, body: bytes = b"", kind: str = "application/json"):
            self.send_response(code)
            for k, v in (("Content-Type", kind), ("Content-Length", str(len(body))), ("Cache-Control", "no-store"), ("Content-Security-Policy", ONLY_US),
                         ("Referrer-Policy", "no-referrer")):
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path in PAGES:
                self.answer(200, (HERE / PAGES[self.path]).read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/live":
                self.answer(200, json.dumps(heading.live()).encode())
            else:
                self.answer(404)

        def do_POST(self):
            size = self.headers.get("Content-Length", "")
            if not (size.isascii() and size.isdigit()) or int(size) > MOST_BYTES or self.path not in ("/r", "/say"):
                self.close_connection = True
                return self.answer(400)
            try:
                d = json.loads(self.rfile.read(int(size)))
                m = heading.take(d) if self.path == "/r" else heading.said(d)
            except (ValueError, KeyError, TypeError, RecursionError):
                return self.answer(400)
            back = {"m": m}
            if heading.status is not None and self.path == "/r":
                try:
                    back["s"] = heading.status()
                except Exception:  # noqa: BLE001  (what is shown must never cost a reading)
                    log.exception("the status for the phone's page failed this once")
            self.answer(200, json.dumps(back, separators=(",", ":")).encode())

        def log_message(self, *a):
            pass
    return Face


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        pass                                           # a phone that goes away, or has not accepted the certificate yet


def own_address() -> str | None:
    """This computer's address in the home network: the one it would go out by. Nothing is sent. None: no network yet."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))
            return s.getsockname()[0]
    except OSError:
        return None


def certificate(folder: Path = KEYS) -> tuple[Path, Path]:
    """This computer's own certificate, made once for its name and its address of that day. The phone asks once for each new one."""
    cert, key = folder / "own.crt", folder / "own.key"
    if not (cert.exists() and key.exists() and time.time() - cert.stat().st_mtime < (CERT_DAYS - 1) * 86400):
        folder.mkdir(parents=True, exist_ok=True)
        names = ["DNS:localhost", "IP:127.0.0.1", f"DNS:{socket.gethostname()}.local"] + ([f"IP:{a}"] if (a := own_address()) else [])
        subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes", "-days", str(CERT_DAYS), "-keyout", str(key),
                        "-out", str(cert), "-subj", "/CN=hovernode phone heading", "-addext", f"subjectAltName={','.join(names)}"], check=True, capture_output=True, timeout=60)
        key.chmod(0o600)
    return cert, key


def serve(address: str, port: int, heading: Heading, keys: tuple[Path, Path] | None) -> Server:
    s = Server((address, port), handler(heading))
    if keys:
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(*keys)
        s.socket = ctx.wrap_socket(s.socket, server_side=True, do_handshake_on_connect=False)      # each connection shakes hands in its own thread
    return s


def load_port(path: str | Path) -> int | None:
    """The port from config/heading.json; None: off, and off too for anything that is not exactly right."""
    try:
        v = json.loads(Path(path).read_text(encoding="utf-8"))["port"]
        good = v is None or isinstance(v, int) and not isinstance(v, bool) and 1024 <= v <= 65535
    except (OSError, ValueError, KeyError, TypeError) as e:
        v, good = e, False
    if not good:
        log.error("NO HEADING FROM THE PHONE: %s must have port, null or 1024 to 65535: %s", path, v)
    return v if good else None


def status(fleet) -> dict:
    """What the page shows, four times a second: `rec` the running recording (seconds, degrees, gaps) or None, `known` whether the heading is known,
    `sensors` what is wrong with the distance sensors, "" for nothing; `drive`, only while a net is allowed to steer: who steers and why the last stretch ended."""
    now, s, wrong = fleet.clock(), fleet.sonar, ""
    if s is None:
        wrong = "not set up"
    elif not s.fresh(now):
        wrong = "no data"
    else:                                              # twice in a row: a single missed answer happens in one line of a thousand
        wrong = ", ".join(NAMES[i] for i in s.fitted if list(s.lately[i][-2:]) == [SILENT, SILENT])
        wrong = wrong and f"{wrong}: no answer"
    return {"rec": fleet.recorder.state() if fleet.recorder is not None else None, "known": fleet.heading.at(now)["known"], "sensors": wrong,
            **({"drive": d} if fleet.pilot is not None and (d := fleet.pilot.status(now)) else {})}


def attach(fleet, path: str | Path, keys: Path = KEYS) -> Server | None:
    """The phone's page beside the fleet program, on a port of its own. Anything wrong with it: no heading, and the program runs as before."""
    port = load_port(path)
    if port is None:
        return None
    try:
        heading = Heading(fleet.clock)
        server = serve("0.0.0.0", port, heading, certificate(keys))
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        log.error("NO HEADING FROM THE PHONE: %s", e)
        return None
    threading.Thread(target=server.serve_forever, name="fleet-heading", daemon=True).start()
    fleet.heading = heading
    heading.status = lambda: status(fleet)
    if fleet.recorder is not None:
        fleet.recorder.heading = heading
    log.warning("HEADING FROM THE PHONE: https://%s:%d in its Chrome. Recorded and shown only, nothing steers by it", own_address() or "<this Pi>", port)
    return server


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", type=Path)
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--plain", action="store_true", help="without TLS, for this computer only")
    a = ap.parse_args()
    s = serve("127.0.0.1" if a.plain else "0.0.0.0", a.port, Heading(log_file=a.log), None if a.plain else certificate())
    print(f"{'http://127.0.0.1' if a.plain else 'https://' + (own_address() or 'localhost')}:{a.port}  the phone's page; /desk: the large number", flush=True)
    s.serve_forever()
