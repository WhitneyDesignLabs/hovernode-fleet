"""Task 8 B3: watch the fleet for a hands-off soak, over the fleet program's own HTTP routes (as chat does).
    python tools/task08_soak.py <minutes> <out.jsonl> [url]
Every 60 s: how many chips are live, what usb_ports says (failing / disagree / controller timeouts), the Pi's power
word. Stops early, exit code 3, if the bus looks wedged for 3 checks running (not all four live and usb_ports
warning, or the Pi unreachable). Exit 0 at the end of the time."""
import json
import re
import sys
import time
import urllib.request

minutes, out = int(sys.argv[1]), sys.argv[2]
url = (sys.argv[3] if len(sys.argv) > 3 else "http://192.168.1.14:8080").rstrip("/")


def get(path):
    try:
        with urllib.request.urlopen(url + path, timeout=15) as r:
            return json.loads(r.read().decode("utf-8")).get("text", "")
    except Exception as e:  # noqa: BLE001
        return f"UNREACHABLE {type(e).__name__}"


bad_run = 0
t_end = time.time() + minutes * 60
while time.time() < t_end:
    status, usb, health = get("/api/fleet/status"), get("/api/fleet/usb_ports"), get("/api/fleet/pi_health")
    live = len(re.findall(r"\[live\]", status))
    m = re.search(r"(\d+) transfer timeouts since boot, (\d+) in the last minute", usb)
    rec = {"t": time.strftime("%H:%M:%S"), "live": live,
           "failing": "FAILING TO SET UP" in usb, "disagree": "DISAGREE" in usb,
           "timeouts": int(m.group(1)) if m else None, "timeouts_min": int(m.group(2)) if m else None,
           "power": (re.search(r"get_throttled\): (\S+)", health) or [None, None])[1],
           "unreachable": status.startswith("UNREACHABLE")}
    with open(out, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")
    bad = rec["unreachable"] or (live < 4 and (rec["failing"] or rec["disagree"]))
    bad_run = bad_run + 1 if bad else 0
    if bad_run >= 3:
        print("WEDGED?", json.dumps(rec))
        sys.exit(3)
    time.sleep(60)
print("soak over", json.dumps(rec))
