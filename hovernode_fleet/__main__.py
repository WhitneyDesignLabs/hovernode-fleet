"""Start the fleet program: python -m hovernode_fleet [options]

Finds nodes on USB by chip id (and stand-ins, if a config is given), and serves the page. Sends no motion command until
drive mode is turned on with the switch on the page (the chips and the limit in config/drive.json, through the radio's
handover switch); it is off at every start. Unless --read-only, the page can Identify a node, set its name, machine, position and mode, and save (after a
confirm), and on a Pi shut it down or restart it (after a confirm).
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from . import heading, layout, pilot, shadow, sonar
from .deadwheel import Rule, RuleError, load_rule
from .drive import DriveConfigError, load_config
from .fleet import Fleet, Found, load_standins, scan_standins_pty, scan_usb
from .moves import MoveConfigError, load_geometry, load_limits
from .recorder import Recorder, load_rows, program_commit


def attach_sonar(fleet: Fleet, path: str, real_wheels: bool) -> "sonar.Reader | None":
    """The distance sensors of config/sonar.json, for the one machine that has moves. Anything wrong in the file: no sensors."""
    try:
        cfg = sonar.load_config(path)
    except sonar.SonarConfigError as e:
        logging.error("NO DISTANCE SENSORS: %s", e)
        return None
    machines = list(fleet.all_moves.geometries) if fleet.all_moves is not None else []
    if cfg.source is None or len(machines) != 1:
        return None
    rule = cfg.on
    if rule and cfg.source == sonar.STANDIN and real_wheels:
        logging.error("THE STOP RULE STAYS OFF: the distances are stand-in values, and these wheels are real")
        rule = False
    fleet.sonar = sonar.Sonar(standin=cfg.source == sonar.STANDIN, fitted=cfg.fitted, guards=cfg.guards, wires=cfg.wires)
    fleet.guard = sonar.Guard(fleet.sonar, fleet.all_moves, machines[0], rule, cfg.places, cfg.overhang, cfg.dial)
    if fleet.recorder is not None:
        fleet.recorder.sensors = {sonar.NAMES[i]: p for i, p in cfg.places}
    logging.warning("DISTANCE SENSORS from %s. %s", cfg.source, sonar.rule_words(fleet.guard))
    reader = sonar.Reader(fleet.sonar, cfg.source)
    reader.start()
    return reader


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
    ap.add_argument("--event-log", metavar="FILE",
                    help="append every event (attached, restarted, stop, fault, mode, brake, commander, dropped line, "
                         "configure commands and replies) as one JSON line")
    ap.add_argument("--ports", metavar="FILE", default="config/ports.json",
                    help="which USB port is for which wheel (Scott's layout); shown on the cards, used for nothing else")
    ap.add_argument("--read-only", action="store_true",
                    help="send only the reads: no Identify, no cfg set, no cfg save (the buttons are not shown)")
    ap.add_argument("--drive", action="store_true",
                    help="start with drive mode on, without the page's switch: bench only (a restart after a crash then "
                         "comes back with it on). Ignored with --read-only")
    ap.add_argument("--drive-config", metavar="FILE", default="config/drive.json")
    ap.add_argument("--moves-config", metavar="FILE", default="config/moves.json",
                    help="limits of the bounded moves of a whole machine")
    ap.add_argument("--sonar-config", metavar="FILE", default="config/sonar.json",
                    help="where the distance sensors' lines come from, where they sit, and the stop rule")
    ap.add_argument("--heading-config", metavar="FILE",
                    help="the port of the phone's page, the heading sensor (default: config/heading.json; with --no-usb none)")
    ap.add_argument("--pilot-config", metavar="FILE",
                    help="the mode in which net A2 may steer, off until Scott turns it on, on the page (default: config/pilot.json; with --no-usb none)")
    ap.add_argument("--shadow-config", metavar="FILE",
                    help="the nets that ride along in a recording and steer nothing (default: config/shadow.json; with --no-usb none)")
    ap.add_argument("--recording-config", metavar="FILE", default="config/recording.json",
                    help="how fine a drive is recorded")
    ap.add_argument("--dead-wheel-config", metavar="FILE", default="config/deadwheel.json",
                    help="the numbers of the dead-encoder cross-check")
    ap.add_argument("--recordings", metavar="DIR",
                    help="where recordings of a drive go (default: a folder `recordings` beside --event-log; with "
                         "neither, recording is not offered)")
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

    port_names = {}
    if a.ports and Path(a.ports).exists():
        with open(a.ports, encoding="utf-8") as f:
            port_names = json.load(f).get("ports", {})
    drive, drive_error = None, ""
    if a.read_only:
        drive_error = "the program was started with --read-only"
        if a.drive:
            logging.warning("--drive is ignored: --read-only is on")
    else:
        try:
            drive = load_config(a.drive_config)
            logging.warning("DRIVE MODE IS %s. It is for %s, limit %.2f turns/s, %g s for one Start", "ON (--drive)" if a.drive else
                            "off", ", ".join(sorted(drive.chips)), drive.limit, drive.seconds)
        except DriveConfigError as e:       # the page still runs; nothing can be driven
            drive_error = str(e)
            logging.error("DRIVE MODE CAN NOT BE TURNED ON: %s", e)
    move_limits, geometries = None, {}
    if drive is not None:
        try:
            move_limits = load_limits(a.moves_config)
            geometries = {g.machine: g for p in sorted(Path(a.machines).glob("*.json")) if (g := load_geometry(p))}
            logging.warning("BOUNDED MOVES for %s: %g m, %g degrees, %g turns/s, %g s at most; \"chat may ask\" is off",
                            ", ".join(geometries) or "no machine", move_limits.distance_m, move_limits.angle_deg,
                            move_limits.speed_turns_s, move_limits.seconds)
        except (MoveConfigError, KeyError) as e:       # never a guess: then a machine cannot be moved at all
            move_limits, geometries = None, {}
            logging.error("NO BOUNDED MOVES: %s", e)
            drive, drive_error = None, str(e)
            logging.error("DRIVE MODE CAN NOT BE TURNED ON: without them the wheels of a machine could be driven one by one")
    try:
        rule = load_rule(a.dead_wheel_config)
    except RuleError as e:                  # a bad file never switches the warning off
        rule = Rule()
        logging.error("WHEEL CHECK RUNS ON ITS BUILT-IN NUMBERS: %s", e)
    folder = a.recordings or (Path(a.event_log).parent / "recordings" if a.event_log else None)
    recorder = Recorder(folder, program_commit()) if folder else None
    fleet = Fleet(scanners, read_only=a.read_only, event_log=a.event_log, port_names=port_names, drive=drive, rule=rule,
                  recorder=recorder, move_limits=move_limits, geometries=geometries, drive_on=a.drive, drive_error=drive_error)
    fleet.rows_hz = load_rows(a.recording_config)
    reader = attach_sonar(fleet, a.sonar_config, real_wheels=not a.no_usb)
    where = a.heading_config if a.heading_config is not None else None if a.no_usb else "config/heading.json"
    phone = heading.attach(fleet, where) if where is not None else None
    where = a.shadow_config if a.shadow_config is not None else None if a.no_usb else "config/shadow.json"
    if recorder is not None and where and fleet.rows_hz == 10:       # the nets look back by rows, ten a second
        recorder.nets = shadow.load(where)
    where = a.pilot_config if a.pilot_config is not None else None if a.no_usb else "config/pilot.json"
    if where:
        pilot.attach(fleet, where)
    fleet.start()
    if a.stats_log:
        from .stats import StatsLogger
        stats = StatsLogger(fleet, a.stats_log, a.stats_every)
        stats.start()

    from nicegui import app, ui
    from .page import build
    from .pipower import on_a_pi, request
    # the Pi's power buttons: only on a Pi with its real nodes, so a demo or a PC never shows them
    power = (lambda action: request(fleet, action)) if on_a_pi() and not a.no_usb else None
    build(fleet, layout.load_all(a.machines), power=power)
    from .api import register
    register(app, fleet)            # JSON for the MCP face (faces/fleet_mcp.py): reads, Identify, bounded moves
    app.on_shutdown(fleet.stop)
    if reader is not None:
        app.on_shutdown(reader.stop)
    if phone is not None:
        app.on_shutdown(phone.shutdown)
    ui.run(host=a.host, port=a.port, title="hovernode-fleet", reload=False, show=False,
           show_welcome_message=True)


if __name__ in ("__main__", "__mp_main__"):
    main()
