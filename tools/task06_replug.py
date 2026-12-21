#!/usr/bin/env python3
"""Task 6 Part A: simulated plug-ins on the Pi, to measure the echo on a port's first open. A bench script.

Run as root (sysfs), with the fleet service stopped:
    sudo .venv/bin/python tools/task06_replug.py <method> <rounds> <out.jsonl> <usbdev> [<usbdev> ...]
    usbdev is the USB device name of a chip, e.g. 1-1.2 (Scott's LF port) or 1-1.5 (RR port).

One round, for every chip at once:
  1. Unbind the chip's serial interface from cdc_acm and bind it again (/sys/bus/usb/drivers/cdc_acm). Linux
     removes the serial port and makes a new one, as at a plug-in; the chip keeps running (it is not reset and
     keeps its USB power). udev runs its rules for the new port (we wait for udevadm settle).
  2. Wait 1 s, so the chip has output waiting, as it would have after a plug-in.
  3. Open the port by the method under test, send NOTHING, read for 3 s, close.
  4. Count what shows that the node received input nobody sent: its `# ? <line>` replies (unknown command),
     `# stop` lines, and a rise in `stops=` on its R lines. Read `boot=` from the R lines (a restart would show).

Methods:
  plain   pyserial's open, as the fleet transport does today on Linux (no DTR or RTS writes).
  early   os.open, then the port set raw with echo off at once, before anything is read (the proposed transport).
          Records whether echo was already off when the port was opened (from the udev rule, or kept by Linux).
The udev rule (deploy/60-hovernode-serial.rules) is installed or not by hand between runs; the method name and the
rule's presence are written into every record.
"""
from __future__ import annotations

import json
import os
import select
import subprocess
import sys
import termios
import threading
import time

ACM = "/sys/bus/usb/drivers/cdc_acm"
RULE = "/etc/udev/rules.d/60-hovernode-serial.rules"


def path_of(dev: str) -> str:
    return f"/dev/serial/by-path/platform-3f980000.usb-usb-0:{dev[2:]}:1.0"


def sysfs(what: str, value: str) -> None:
    with open(f"{ACM}/{what}", "w") as f:
        f.write(value)


KIND = os.environ.get("REPLUG", "acm")       # acm: unbind/bind cdc_acm; auth: de-authorize the whole device
WAIT = float(os.environ.get("WAIT_S", "1.0"))  # seconds between the port appearing and the open
SETTLE = os.environ.get("SETTLE", "1") == "1"


def auth(dev: str, v: str) -> None:
    with open(f"/sys/bus/usb/devices/{dev}/authorized", "w") as f:
        f.write(v)


def replug(devs: list[str]) -> None:
    for d in devs:
        if KIND == "auth":
            auth(d, "0")
        else:
            sysfs("unbind", f"{d}:1.0")
    t_end = time.time() + 5
    while any(os.path.exists(path_of(d)) for d in devs) and time.time() < t_end:
        time.sleep(0.05)
    time.sleep(0.2)
    for d in devs:
        if KIND == "auth":
            auth(d, "1")
        else:
            sysfs("bind", f"{d}:1.0")
    t_end = time.time() + 8
    while not all(os.path.exists(path_of(d)) for d in devs) and time.time() < t_end:
        time.sleep(0.05)
    if SETTLE:
        subprocess.run(["udevadm", "settle", "-t", "5"], check=False)


def make_raw(fd: int) -> None:
    a = termios.tcgetattr(fd)
    iflag, oflag, cflag, lflag, ispeed, ospeed, cc = a
    iflag &= ~(termios.IGNBRK | termios.BRKINT | termios.PARMRK | termios.ISTRIP | termios.INLCR | termios.IGNCR
               | termios.ICRNL | termios.IXON | termios.IXOFF)
    oflag &= ~termios.OPOST
    lflag &= ~(termios.ECHO | termios.ECHONL | termios.ICANON | termios.ISIG | termios.IEXTEN | termios.ECHOE
               | termios.ECHOK | termios.ECHOCTL | termios.ECHOKE)
    cflag &= ~(termios.CSIZE | termios.PARENB)
    cflag |= termios.CS8 | termios.CREAD | termios.CLOCAL
    cc[termios.VMIN], cc[termios.VTIME] = 0, 0
    termios.tcsetattr(fd, termios.TCSANOW, [iflag, oflag, cflag, lflag, termios.B115200, termios.B115200, cc])


def listen(dev: str, method: str, out: dict) -> None:
    path = path_of(dev)
    out["tty"] = os.path.realpath(path)
    data = b""
    if method == "plain":
        import serial
        s = serial.Serial(path, 115200, timeout=0.05)
        t_end = time.time() + 3.0
        while time.time() < t_end:
            data += s.read(4096)
        s.close()
    else:
        fd = os.open(path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        try:
            out["echo_at_open"] = bool(termios.tcgetattr(fd)[3] & termios.ECHO)
            make_raw(fd)
            t_end = time.time() + 3.0
            while time.time() < t_end:
                r, _, _ = select.select([fd], [], [], 0.05)
                if r:
                    try:
                        data += os.read(fd, 4096)
                    except BlockingIOError:
                        pass
        finally:
            os.close(fd)
    lines = data.decode("utf-8", "replace").replace("\r", "").split("\n")
    out["unknown"] = [ln[:80] for ln in lines if ln.startswith("# ? ")]
    out["stoplines"] = [ln[:80] for ln in lines if ln.startswith("# stop")]
    boots, stops = [], []
    for ln in lines:
        if ln.startswith("R ms="):
            for w in ln.split():
                if w.startswith("boot="):
                    boots.append(int(w[5:]))
                elif w.startswith("stops="):
                    stops.append(int(w[6:]))
    out["boot"] = boots[-1] if boots else None
    out["stops"] = stops[-1] if stops else None
    out["bytes"] = len(data)


def main() -> None:
    method, rounds, outfile, devs = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4:]
    assert method in ("plain", "early")
    rule = os.path.exists(RULE)
    first = {}
    with open(outfile, "a") as f:
        for n in range(1, rounds + 1):
            replug(devs)
            time.sleep(WAIT)
            res = {d: {} for d in devs}
            th = [threading.Thread(target=listen, args=(d, method, res[d])) for d in devs]
            for t in th:
                t.start()
            for t in th:
                t.join()
            for d in devs:
                r = res[d]
                first.setdefault(d, (r.get("boot"), r.get("stops")))
                rec = {"t": time.strftime("%H:%M:%S"), "method": method, "rule": rule, "kind": KIND, "wait": WAIT, "round": n, "dev": d, **r}
                f.write(json.dumps(rec) + "\n")
                f.flush()
                if r["unknown"] or r["stoplines"] or n == 1 or n % 25 == 0:
                    print(json.dumps(rec), flush=True)
    print("done", method, "rule" if rule else "no rule", rounds, "rounds", flush=True)


if __name__ == "__main__":
    main()
