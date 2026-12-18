"""Start the fleet program: python -m hovernode_fleet [options]

Finds nodes on USB by chip id (and stand-ins, if a config is given), and serves the page. Watches only.
"""
from __future__ import annotations

import argparse
import logging
import sys

from . import layout
from .fleet import Fleet, Found, load_standins, scan_standins_pty, scan_usb


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m hovernode_fleet", description=__doc__.splitlines()[0])
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--machines", default="machines", help="folder of machine layouts (*.json)")
    ap.add_argument("--standins", help="stand-in config (e.g. config/standins.json)")
    ap.add_argument("--standin-mode", choices=["pty", "inprocess"], default="pty",
                    help="pty: open the pseudo-terminals served by `python -m hovernode_fleet.standin` (Linux); "
                         "inprocess: run the stand-ins inside this program (any system, for development)")
    ap.add_argument("--no-usb", action="store_true", help="do not look for real nodes on USB")
    ap.add_argument("--stats-log", metavar="FILE",
                    help="append one JSON line a minute: per node counters, boot, ms, age; this process's memory, "
                         "CPU, threads and open files")
    ap.add_argument("--stats-every", type=float, default=60.0, help=argparse.SUPPRESS)
    a = ap.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", stream=sys.stdout)
    scanners = []
    if not a.no_usb:
        scanners.append(scan_usb)
    if a.standins:
        cfg = load_standins(a.standins)
        if a.standin_mode == "pty":
            scanners.append(lambda: scan_standins_pty(cfg))
        else:
            from .standin import InProcessTransport, from_config
            sds = from_config(a.standins)
            found = [Found(sd.chip, (lambda sd=sd: InProcessTransport(sd)), standin=True) for sd in sds]
            scanners.append(lambda: found)

    fleet = Fleet(scanners)
    fleet.start()
    if a.stats_log:
        from .stats import StatsLogger
        stats = StatsLogger(fleet, a.stats_log, a.stats_every)
        stats.start()

    from nicegui import app, ui
    from .page import build
    build(fleet, layout.load_all(a.machines))
    app.on_shutdown(fleet.stop)
    ui.run(host=a.host, port=a.port, title="hovernode-fleet", reload=False, show=False,
           show_welcome_message=True)


if __name__ in ("__main__", "__mp_main__"):
    main()
