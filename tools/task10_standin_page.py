"""Task 10: the real page against four stand-ins of interface 7, on this PC only (127.0.0.1). NO REAL NODE.
    python tools/task10_standin_page.py [port] [data folder]
http://127.0.0.1:<port>/       skid4; stand-in RF can lose its encoder, LF can hang, all four hand over to the brain
http://127.0.0.1:<port>/act?auto=1&dead=RF&stuck=RF&heal=RF&hang=LF   (any of them; answers the state)"""
import logging
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from nicegui import app, ui  # noqa: E402

from hovernode_fleet import api, layout, page  # noqa: E402
from hovernode_fleet.drive import DriveConfig  # noqa: E402
from hovernode_fleet.fleet import Fleet, Found  # noqa: E402
from hovernode_fleet.recorder import Recorder, program_commit  # noqa: E402
from hovernode_fleet.standin import InProcessTransport, StandIn  # noqa: E402

WHEELS = [("LF", "left", "F"), ("RF", "right", "R"), ("LR", "left", "F"), ("RR", "right", "R")]


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8098
    data = Path(sys.argv[2] if len(sys.argv) > 2 else tempfile.mkdtemp(prefix="fleet-task10-"))
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", stream=sys.stdout)
    sds = {p: StandIn(f"FF:FF:00:00:00:0{i}", name=f"standin-{p}", machine="skid4", position=p, side=s, fwd_dir=f,
                      script="straight", iface=7, settings={"ibus_auto": "6", "speed_max": "1", "ibus_range": "0"})
           for i, (p, s, f) in enumerate(WHEELS, 1)}
    found = [Found(s.chip, (lambda s=s: InProcessTransport(s)), standin=True) for s in sds.values()]
    fleet = Fleet([lambda: found], drive=DriveConfig(frozenset(s.chip for s in sds.values()), 0.5),
                  event_log=data / "events.jsonl", recorder=Recorder(data / "recordings", program_commit()))
    fleet.start()
    page.build(fleet, layout.load_all(ROOT / "machines"))
    api.register(app, fleet)

    @app.get("/act")
    def act(auto: int | None = None, dead: str = "", stuck: str = "", heal: str = "", hang: str = ""):
        if auto is not None:
            for s in sds.values():
                s.tx_auto = bool(auto)
        if dead in sds:
            sds[dead].encoder_dead = True
        if stuck in sds:
            sds[stuck].stuck = True
        if heal in sds:
            sds[heal].encoder_dead = sds[heal].stuck = False
        if hang in sds:
            sds[hang].hang()
        return {p: {"v": round(s.v, 2), "push": round(s.push, 1), "stop": s.stop_code, "stops": s.stops, "src": s.src}
                for p, s in sds.items()}

    app.on_shutdown(fleet.stop)
    ui.run(host="127.0.0.1", port=port, title="stand-in", reload=False, show=False)


if __name__ in ("__main__", "__mp_main__"):
    main()
