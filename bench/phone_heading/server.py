"""Can the phone's browser be the robot's heading sensor? A chair test (Task 22). On the workstation:
    python bench/phone_heading/server.py [--log FILE.jsonl]      then https://<this PC>:8443 in the phone's Chrome, http://127.0.0.1:8444/desk here

One page of our own over HTTPS (a browser gives its motion sensors only to a secure page), with a certificate made here by openssl and kept outside
the repo. The phone posts its turn rate, with its own time stamps; the angle is added up here from those. Nothing but Python itself is used, and
neither page loads anything from, or sends anything to, any other address (the headers forbid it to the browser as well). --plain: without TLS,
for this PC only (tests)."""
from __future__ import annotations

import argparse
import json
import math
import socket
import ssl
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE, KEYS, PORT = Path(__file__).resolve().parent, Path.home() / ".hovernode" / "phone_heading", 8443
MOST_BYTES, GAP_MS = 1_000_000, 500                    # a longer time than this without a reading is a gap: what turned in it is not known
PAGES = {"/": "phone.html", "/desk": "desk.html"}
ONLY_US = "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; form-action 'none'; base-uri 'none'"


class Turn:
    """One run from one tap on Start: the angle about the upright axis, + to the left (seen from above), by the phone's own time stamps."""

    def __init__(self, run: int):
        self.run, self.degrees, self.n, self.first, self.last, self.gaps, self.gap_s, self.at = run, 0.0, 0, None, None, 0, 0.0, 0.0
        self.recent: list = []

    def add(self, rows: list, now: float):
        for t, x, y, z, ux, uy, uz, *_ in rows:
            w = x * ux + y * uy + z * uz
            if self.last is not None:
                step = t - self.last[0]
                if step <= 0:
                    continue                           # sent twice: an answer of ours got lost
                if step < GAP_MS:
                    self.degrees += math.degrees((w + self.last[1]) / 2 * step / 1000)
                else:
                    self.gaps, self.gap_s = self.gaps + 1, self.gap_s + step / 1000
            self.first, self.last, self.n, self.at = t if self.first is None else self.first, (t, w), self.n + 1, now
            self.recent = [r for r in self.recent if r > t - 2000] + [t]

    def live(self, now: float) -> dict:
        return {"degrees": round(self.degrees, 2), "rate": len(self.recent) / 2, "seconds": (self.last[0] - self.first) / 1000 if self.n else 0,
                "n": self.n, "gaps": self.gaps, "gap_s": round(self.gap_s, 2), "age": now - self.at if self.n else None}


class Book:
    def __init__(self, log: Path | None = None):
        self.turn, self.lock, self.log = None, threading.Lock(), log

    def write(self, d: dict):
        if self.log:
            with open(self.log, "a", encoding="utf-8") as f:
                f.write(json.dumps({"w": round(time.time(), 3), **d}) + "\n")

    def rows(self, d: dict):
        """Raises ValueError, KeyError or TypeError on anything that is not a list of whole readings."""
        run, rows = int(d["run"]), d["rows"]
        if not all(isinstance(r, list) and len(r) == 8 and all(isinstance(v, (int, float)) and math.isfinite(v) for v in r[:7]) for r in rows):
            raise ValueError("not readings")
        with self.lock:
            if self.turn is None or run > self.turn.run:
                self.turn = Turn(run)
            if run == self.turn.run:
                self.turn.add(rows, time.monotonic())
                self.write({"run": run, "rows": rows})

    def said(self, d: dict):
        text = str(d["say"])[:400]
        with self.lock:
            self.write({"say": text, "run": d.get("run"), "at": d.get("at")})
        print(time.strftime("%H:%M:%S"), "phone:", text, flush=True)

    def live(self) -> dict:
        with self.lock:
            return self.turn.live(time.monotonic()) if self.turn else {"age": None}


def handler(book: Book):
    class Face(BaseHTTPRequestHandler):
        protocol_version, timeout = "HTTP/1.1", 60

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
                self.answer(200, json.dumps(book.live()).encode())
            else:
                self.answer(404)

        def do_POST(self):
            size = self.headers.get("Content-Length", "")
            if not size.isdigit() or int(size) > MOST_BYTES or self.path not in ("/r", "/say"):
                self.close_connection = True
                return self.answer(400)
            try:
                (book.rows if self.path == "/r" else book.said)(json.loads(self.rfile.read(int(size))))
            except (ValueError, KeyError, TypeError):
                return self.answer(400)
            self.answer(200, b"{}")

        def log_message(self, *a):
            pass
    return Face


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        pass                                           # a phone that goes away, or has not accepted the certificate yet


def own_address() -> str:
    """This PC's address in the home network: the one it would go out by. Nothing is sent."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(("192.0.2.1", 9))
        return s.getsockname()[0]


def certificate(address: str, folder: Path = KEYS) -> tuple[Path, Path]:
    """A certificate for this address, good for 30 days, made once. The key stays on this PC, outside the repo."""
    cert, key = folder / f"{address}.crt", folder / f"{address}.key"
    if not (cert.exists() and key.exists() and time.time() - cert.stat().st_mtime < 29 * 86400):
        folder.mkdir(parents=True, exist_ok=True)
        subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes", "-days", "30", "-keyout", str(key), "-out", str(cert),
                        "-subj", "/CN=hovernode phone heading", "-addext", f"subjectAltName=IP:{address}"], check=True, capture_output=True)
    return cert, key


def serve(address: str, port: int, book: Book, keys: tuple[Path, Path] | None) -> Server:
    s = Server((address, port), handler(book))
    if keys:
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(*keys)
        s.socket = ctx.wrap_socket(s.socket, server_side=True, do_handshake_on_connect=False)      # each connection shakes hands in its own thread
    return s


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", type=Path)
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--plain", action="store_true")
    a = ap.parse_args()
    at = "127.0.0.1" if a.plain else own_address()
    book = Book(a.log)
    server = serve(at, a.port, book, None if a.plain else certificate(at))
    threading.Thread(target=serve("127.0.0.1", a.port + 1, book, None).serve_forever, daemon=True).start()       # the live number, on this PC only
    print(f"{'http' if a.plain else 'https'}://{at}:{a.port}  phone\nhttp://127.0.0.1:{a.port + 1}/desk  live number on this PC", flush=True)
    server.serve_forever()
