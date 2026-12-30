"""Tasks 12 and 13: the real page with bounded moves and routes against four stand-ins, on this PC only (127.0.0.1). NO REAL NODE.
    python tools/task13_standin_page.py [port] [data folder]
http://127.0.0.1:<port>/       skid4 with a Moves panel; the limits and the geometry are the repo's own files
http://127.0.0.1:<port>/act?auto=1&enable=1&on=1&stuck=RF&heal=RF&hang=LF&slow=RF&fault=RF&brownout=LR   (any of them; answers the state)
http://127.0.0.1:<port>/act?front=250&rear=-1     what the stand-in distance sensors see in the middle, mm (0 nothing, -1 no answer). Start with
                               a third argument "rule" to have the obstacle stop on: here, and only here, the wheels are stand-ins too
Drive mode is off at the start, as on the Pi: the switch on the page turns it on."""
import logging
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from nicegui import app, ui  # noqa: E402

from hovernode_fleet import api, layout, page, sonar  # noqa: E402
from hovernode_fleet.drive import DriveConfig  # noqa: E402
from hovernode_fleet.fleet import Fleet, Found  # noqa: E402
from hovernode_fleet.moves import load_geometry, load_limits  # noqa: E402
from hovernode_fleet.recorder import Recorder, program_commit  # noqa: E402
from hovernode_fleet.standin import InProcessTransport, StandIn  # noqa: E402

WHEELS = [("LF", "left", "F"), ("RF", "right", "R"), ("LR", "left", "F"), ("RR", "right", "R")]


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8098
    data = Path(sys.argv[2] if len(sys.argv) > 2 else tempfile.mkdtemp(prefix="fleet-task13-"))
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", stream=sys.stdout)
    sds = {p: StandIn(f"FF:FF:00:00:00:0{i}", name=f"standin-{p}", machine="skid4", position=p, side=s, fwd_dir=f,
                      script="idle", iface=10, settings={"ibus_auto": "6", "speed_max": "2", "ibus_range": "7"})
           for i, (p, s, f) in enumerate(WHEELS, 1)}
    found = [Found(s.chip, (lambda s=s: InProcessTransport(s)), standin=True) for s in sds.values()]
    fleet = Fleet([lambda: found], drive=DriveConfig(frozenset(s.chip for s in sds.values()), 0.5, pivot=0.66),
                  event_log=data / "events.jsonl", recorder=Recorder(data / "recordings", program_commit()),
                  move_limits=load_limits(ROOT / "config" / "moves.json"),
                  geometries={"skid4": load_geometry(ROOT / "machines" / "skid4.json")}, drive_on=False)
    fleet.sonar = sonar.Sonar(standin=True)
    fleet.guard = sonar.Guard(fleet.sonar, fleet.all_moves, "skid4", "rule" in sys.argv, sonar.load_config(ROOT / "config" / "sonar.json").places, (3, 3), 9)
    reader = sonar.Reader(fleet.sonar, sonar.STANDIN)
    reader.start()
    fleet.start()
    page.build(fleet, layout.load_all(ROOT / "machines"))
    api.register(app, fleet)

    @app.get("/act")
    def act(auto: int | None = None, enable: int | None = None, on: int | None = None, stuck: str = "", heal: str = "",
            hang: str = "", slow: str = "", fault: str = "", brownout: str = "", front: int | None = None, rear: int | None = None, dial: int | None = None):
        for s in sds.values():
            for name, v in (("tx_auto", auto), ("tx_enable", enable), ("tx_on", on)):
                if v is not None:
                    setattr(s, name, bool(v))
        if dial is not None:
            for s in sds.values():
                s.tx_dials = (dial, 1133)
        for i, v in ((1, front), (4, rear)):
            if v is not None:
                reader.board.mm[i] = v
        if stuck in sds:
            sds[stuck].stuck = True
        if heal in sds:
            sds[heal].stuck = False
        if slow in sds:
            sds[slow].slow = 0.02            # turns/s short, as RF in Task 12
        if fault in sds:
            sds[fault].fault(1)
        if brownout in sds:
            sds[brownout].restart("BROWNOUT")
        if hang in sds:
            sds[hang].hang()
        return {p: {"v": round(s.v, 2), "push": round(s.push, 1), "stop": s.stop_code, "stops": s.stops, "src": s.src, "flt": s.flt}
                for p, s in sds.items()}

    app.on_shutdown(fleet.stop)
    ui.run(host="127.0.0.1", port=port, title="stand-in", reload=False, show=False)


if __name__ in ("__main__", "__mp_main__"):
    main()
