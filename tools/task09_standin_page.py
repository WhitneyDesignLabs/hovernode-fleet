"""Task 9 A6: the real page against a stand-in with a handover switch, on this PC only (127.0.0.1). NO REAL NODE.
    python tools/task09_standin_page.py [port]
The page is at http://127.0.0.1:<port>/ ; the stand-in's transmitter is moved with
    http://127.0.0.1:<port>/tx?auto=1&enable=1&on=1&range=1000&restart=1 (any of them; answers the present state)"""
import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from nicegui import app, ui  # noqa: E402

from hovernode_fleet import api, layout, page, pipower  # noqa: E402
from hovernode_fleet.drive import DriveConfig  # noqa: E402
from hovernode_fleet.fleet import Fleet, Found  # noqa: E402
from hovernode_fleet.standin import InProcessTransport, StandIn  # noqa: E402

BENCH = {"ibus_auto": "6", "ibus_range": "7", "speed_max": "16", "unlock": "true", "range_lo": "0.05", "range_mid": "0.5"}


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8099
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", stream=sys.stdout)
    sd = StandIn("FF:FF:00:00:00:09", name="standin-EFFC", script="idle", settings=BENCH)
    other = StandIn("FF:FF:00:00:00:01", name="standin-LF", machine="skid4", position="LF", mode="serial")
    found = [Found(s.chip, (lambda s=s: InProcessTransport(s)), standin=True) for s in (sd, other)]
    fleet = Fleet([lambda: found], drive=DriveConfig(frozenset({sd.chip}), 0.5))
    fleet.start()
    def pretend(action):                  # Part B: the same checks, and no real command
        done = type("Done", (), {"returncode": 0, "stderr": ""})
        pipower.request(fleet, action, run=lambda cmd, **kw: (logging.info("PRETEND, not run: %s", " ".join(cmd)), done)[1])

    page.build(fleet, layout.load_all(ROOT / "machines"), power=pretend)
    api.register(app, fleet)

    @app.get("/tx")
    def tx(auto: int | None = None, enable: int | None = None, on: int | None = None, range: int | None = None,
           restart: int | None = None):
        for name, v in (("tx_auto", auto), ("tx_enable", enable), ("tx_on", on)):
            if v is not None:
                setattr(sd, name, bool(v))
        if restart:                       # as a chip that lost its power: the warning if auto is on (A5)
            sd.restart("POWERON")
        if range is not None:
            sd.tx_range_us = range
        return {"auto": sd.tx_auto, "enable": sd.tx_enable, "on": sd.tx_on, "range": sd.tx_range_us, "src": sd.src,
                "armed": sd.armed(), "vt_wire": round(sd.vt, 3), "v_wire": round(sd.v, 3), "stop": sd.stop_code,
                "stops": sd.stops}

    app.on_shutdown(fleet.stop)
    ui.run(host="127.0.0.1", port=port, title="stand-in", reload=False, show=False)


if __name__ in ("__main__", "__mp_main__"):
    main()
