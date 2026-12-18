"""Serve stand-ins as pseudo-terminals (Linux): python -m hovernode_fleet.standin config/standins.json

Each stand-in gets a pty; a link named after its chip id (e.g. /tmp/hovernode-standins/FF-FF-00-00-00-01) points
at it. The fleet program opens that link like a node's port. NOT THE FIRMWARE: see standin/node.py.
Output that nobody reads is dropped when the pty's buffer is full, as a node drops output rather than wait.
"""
from __future__ import annotations

import argparse
import errno
import json
import os
import signal
import sys
import time
import tty
from pathlib import Path

from . import from_config


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("config")
    a = ap.parse_args()
    cfg = json.loads(Path(a.config).read_text(encoding="utf-8"))
    pty_dir = Path(cfg.get("pty_dir", "/tmp/hovernode-standins"))
    pty_dir.mkdir(parents=True, exist_ok=True)

    standins = from_config(a.config)
    ends = []
    for sd in standins:
        master, slave = os.openpty()
        tty.setraw(slave)
        os.set_blocking(master, False)
        link = pty_dir / sd.chip.replace(":", "-")
        if link.is_symlink() or link.exists():
            link.unlink()
        link.symlink_to(os.ttyname(slave))
        ends.append((sd, master, slave, link))
        print(f"stand-in {sd.chip} ({sd.cfg['machine']} {sd.cfg['position']}) at {link} -> {os.ttyname(slave)}",
              flush=True)

    running = True

    def stop(*_):
        nonlocal running
        running = False

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    dropped = {sd.chip: 0 for sd in standins}
    try:
        while running:
            now = time.monotonic()
            for sd, master, _slave, _link in ends:
                try:
                    data = os.read(master, 1024)
                    if data:
                        sd.input(data)
                except BlockingIOError:
                    pass
                except OSError as e:
                    if e.errno != errno.EIO:
                        raise
                done = (sd.tears_done, sd.restarts_done)
                out = sd.poll(now)
                if (sd.tears_done, sd.restarts_done) != done:
                    print(f"{time.strftime('%F %T')} {sd.chip} timetable: tears {sd.tears_done}, "
                          f"restarts {sd.restarts_done}", flush=True)
                if out:
                    try:
                        n = os.write(master, out)
                        dropped[sd.chip] += len(out) - n      # a partial write loses the rest
                    except BlockingIOError:
                        dropped[sd.chip] += len(out)
            time.sleep(0.005)
    finally:
        for _sd, master, slave, link in ends:
            for fd in (master, slave):
                try:
                    os.close(fd)
                except OSError:
                    pass
            try:
                link.unlink()
            except OSError:
                pass
        print(f"{time.strftime('%F %T')} stand-ins stopped; bytes dropped while nobody read: {dropped}; "
              f"timetable done: " + ", ".join(f"{sd.chip} tears {sd.tears_done} restarts {sd.restarts_done}"
                                             for sd in standins), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
