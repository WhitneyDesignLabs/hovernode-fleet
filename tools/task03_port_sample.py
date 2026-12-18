#!/usr/bin/env python3
"""Task 3 Part D bench script (not fleet code): the wider sample of the Linux opening rule, on S3-02.

Reads only; sends nothing at all. Run on the Pi with the fleet program stopped, battery out.

    python3 task03_port_sample.py opens [--n 50]   # plain open, read until an R line, close, wait 1 s
    python3 task03_port_sample.py kills [--n 5]    # a child opens plainly and is killed (kill -9); then reopen

Pass = no restart: boot= the same throughout and ms= rising with real time.
"""
import argparse
import json
import os
import re
import signal
import subprocess
import sys
import time

import serial

PORT = "/dev/serial/by-id/usb-Espressif_USB_JTAG_serial_debug_unit_D4:05:92:40:EF:FC-if00"
R = re.compile(r"^R ms=(?P<ms>\d+) .* rst=(?P<rst>[A-Z0-9_]+) boot=(?P<boot>\d+) dir=[FR] brk=[01] in=\w+ sim=[01] "
               r"flt=\d+ stop=\d+ stops=\d+$")


def open_plain():
    return serial.Serial(PORT, 115200, timeout=0.05)   # Linux: a plain open; DTR and RTS never written


def read_r(s, secs=5.0):   # idle R every 2 s, and the first line after an open is discarded
    """First whole R line after the open (the partial first line is discarded). Returns (boot, ms, wall, banner)."""
    buf, synced, banner, end = b"", False, False, time.monotonic() + secs
    while time.monotonic() < end:
        buf += s.read(s.in_waiting or 1)
        while b"\n" in buf:
            raw, buf = buf.split(b"\n", 1)
            if not synced:
                synced = True
                continue
            line = raw.decode("utf-8", "replace").rstrip("\r")
            if line.startswith(("ESP-ROM", "# BOOT")):
                banner = True
            m = R.match(line)
            if m:
                return int(m["boot"]), int(m["ms"]), time.time(), banner
    return None, None, time.time(), banner


def check(prev, cur):
    """Restart between two readings? Returns (restart, ms_drift)."""
    if prev[0] is None or cur[0] is None:
        return None, None
    if cur[0] != prev[0]:
        return True, None
    drift = (cur[1] - prev[1]) - (cur[2] - prev[2]) * 1000.0
    return cur[1] < prev[1] or abs(drift) > 2500, round(drift)


def cmd_opens(n):
    rows, prev, prev_good = [], None, None
    for i in range(1, n + 1):
        s = open_plain()
        cur = read_r(s)
        s.close()
        restart, drift = check(prev, cur) if prev else (False, 0)
        if cur[0] is not None:
            prev_good = cur
        rows.append({"i": i, "boot": cur[0], "ms": cur[1], "banner": cur[3], "restart": restart, "drift_ms": drift})
        print(f"open {i:2d}: boot={cur[0]} ms={cur[1]} banner={cur[3]} restart={restart} drift={drift}", flush=True)
        prev = prev_good if prev_good else prev
        time.sleep(1.0)
    print("SUMMARY " + json.dumps({"opens": n, "boots": sorted({r['boot'] for r in rows if r['boot'] is not None}),
                                   "restarts": sum(1 for r in rows if r["restart"]),
                                   "banners": sum(1 for r in rows if r["banner"]),
                                   "missing": sum(1 for r in rows if r["boot"] is None),
                                   "max_abs_drift_ms": max(abs(r["drift_ms"] or 0) for r in rows)}), flush=True)


def cmd_hold():
    s = open_plain()
    print("OPEN", flush=True)
    while True:
        s.read(256)


def cmd_kills(n):
    rows = []
    s = open_plain()
    prev = read_r(s)
    s.close()
    print(f"before: boot={prev[0]} ms={prev[1]}", flush=True)
    for i in range(1, n + 1):
        time.sleep(1.0)
        child = subprocess.Popen([sys.executable, os.path.abspath(__file__), "hold"], stdout=subprocess.PIPE, text=True)
        assert child.stdout.readline().strip() == "OPEN"
        time.sleep(2.0)
        os.kill(child.pid, signal.SIGKILL)               # no close: the kernel closes the port when the process dies
        child.wait()
        time.sleep(1.0)
        s = open_plain()
        cur = read_r(s)
        s.close()
        restart, drift = check(prev, cur)
        rows.append({"i": i, "boot": cur[0], "ms": cur[1], "banner": cur[3], "restart": restart, "drift_ms": drift})
        print(f"kill {i}: child {child.pid} killed (-9), exit {child.returncode}; reopened: boot={cur[0]} "
              f"ms={cur[1]} banner={cur[3]} restart={restart} drift={drift}", flush=True)
        if cur[0] is not None:
            prev = cur
    print("SUMMARY " + json.dumps({"kills": n, "boots": sorted({r['boot'] for r in rows if r['boot'] is not None}),
                                   "restarts": sum(1 for r in rows if r["restart"]),
                                   "banners": sum(1 for r in rows if r["banner"]),
                                   "missing": sum(1 for r in rows if r["boot"] is None)}), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("part", choices=["opens", "kills", "hold"])
    ap.add_argument("--n", type=int)
    a = ap.parse_args()
    if a.part == "opens":
        cmd_opens(a.n or 50)
    elif a.part == "kills":
        cmd_kills(a.n or 5)
    else:
        cmd_hold()


if __name__ == "__main__":
    main()
