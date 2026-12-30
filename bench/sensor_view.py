"""A calm view of the distance sensors, for setting one up by hand: python bench/sensor_view.py, then http://<pi>:8082

It only reads the running fleet program's own numbers (/api/fleet/sonar) and changes nothing. Big: the middle value of the last two
seconds. Under it: how many of those readings saw something, and how far they are spread. It ends by itself after two hours."""
from __future__ import annotations

import json
import statistics
import threading
import time
import urllib.request
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SOURCE, PORT, KEEP_S, END_S = "http://127.0.0.1:8080/api/fleet/sonar", 8082, 2.0, 7200
NAMES = ("front left", "front centre", "front right", "rear left", "rear centre", "rear right")
rows: deque = deque(maxlen=200)          # (time, mm of the six, fitted)

PAGE = """<!doctype html><meta name=viewport content="width=device-width"><title>Sensors, calm</title>
<style>body{font:18px system-ui;margin:14px;background:#111;color:#eee}.t{border:1px solid #555;border-radius:10px;padding:12px;margin:10px 0}
.b{font-size:64px;font-weight:700}.s{color:#bbb}.steady .b{color:#7fe08a}.jumpy .b{color:#ffc857}.none .b{color:#8ab4ff}</style><div id=o>...</div><script>
async function f(){try{const d=await(await fetch('/d')).json();document.getElementById('o').innerHTML=d.map(x=>`<div class="t ${x.kind}">${x.name}
<div class=b>${x.big}</div><div class=s>${x.small}</div></div>`).join('')}catch(e){document.getElementById('o').textContent='no data: '+e}setTimeout(f,400)}f()</script>"""


def summary(values: list[int]) -> dict:
    """What the last two seconds of one sensor say. `none` is most readings seeing nothing; `steady` is the middle 80 % within 5 cm."""
    seen = sorted(v for v in values if v > 0)
    if not values:
        return {"kind": "jumpy", "big": "no readings", "small": ""}
    if len(seen) * 2 < len(values):
        return {"kind": "none", "big": "nothing", "small": f"{len(seen)} of {len(values)} readings saw something"}
    low, high = seen[int(len(seen) * 0.1)], seen[int(len(seen) * 0.9)]
    kind = "steady" if high - low <= 50 and len(seen) * 10 >= len(values) * 9 else "jumpy"
    return {"kind": kind, "big": f"{statistics.median(seen) / 10:.0f} cm",
            "small": f"{kind}: {len(seen)} of {len(values)} readings saw something, most between {low / 10:.0f} and {high / 10:.0f} cm"}


def collect():
    last = None
    while True:
        try:
            d = json.load(urllib.request.urlopen(SOURCE, timeout=2))
            if d.get("mm") and d["lines"] != last:
                last = d["lines"]
                rows.append((time.monotonic(), d["mm"], d["fitted"]))
        except (OSError, ValueError):
            time.sleep(1)
        time.sleep(0.05)


class Face(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/d":
            now = time.monotonic()
            new = [r for r in list(rows) if now - r[0] <= KEEP_S]
            fitted = new[-1][2] if new else []
            body, kind = json.dumps([{"name": NAMES[i], **summary([r[1][i] for r in new])} for i in fitted]).encode(), "application/json"
        else:
            body, kind = PAGE.encode(), "text/html; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    threading.Thread(target=collect, daemon=True).start()
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Face)
    threading.Timer(END_S, server.shutdown).start()
    server.serve_forever()
