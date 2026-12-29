"""The five short moves of 29 Dec 2026 again, ON THE FLOOR (Task 14, Addition 3): a before-and-after. Runs ON THE PI beside the program.

Only on Scott's word, given for this start: 1 m clear all round, nobody on or near the robot, Scott's hand at the handover switch.
    python3 bench/floor_moves.py --out ~/fleet-data/bench/<name>
It asks through the same door as chat, so every limit and check of the fleet program holds and Scott's switches decide. Unlike
wheels_up_run.py it does not wait for the switches: if a move would not be taken at the start, nothing happens. The first move that
does not end "done", a stop, or a switch turned off ends it all; nothing is asked twice.
"""
import argparse
import importlib.util
import json
import sys
import time
from pathlib import Path

spec = importlib.util.spec_from_file_location("wheels_up_run", Path(__file__).with_name("wheels_up_run.py"))
wur = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wur)

MOVES = (("straight", 0.1, 0.2), ("pivot", 90, 0.2), ("straight", 0.1, 0.2), ("pivot", 90, 0.2), ("pivot", -90, 0.2))
PAUSE_S = 3.0          # between two moves, to look and to stop it


def look(run, seconds):
    """Between two moves: at least `seconds`, and until the next one would be taken. A switch turned off in that time ends it all, also
    if it is on again a moment later: on the floor, off means over."""
    t0 = time.monotonic()
    while True:
        f = run.rig.facts()
        m = f["machines"][wur.M]
        why = m["refusal"] if m["refusal"] else None if m["chat_may"] else 'the switch "chat may ask" is off'
        if any(f["nodes"][p]["handover"] is not True or f["nodes"][p]["enable"] is not True for p in wur.WHEELS):
            raise wur.End("a switch on the transmitter was turned off")
        if bad := run.wrong(f, run.base):
            raise wur.End(bad)
        if why and not why.endswith(wur.ON_ITS_WAY):
            raise wur.End(why)
        if why is None and time.monotonic() - t0 >= seconds:
            return
        if time.monotonic() - t0 > seconds + 12:
            raise wur.End(f"not ready: {why}")
        time.sleep(0.1)


def go(run):
    try:
        run.throttled()
        look(run, 0)
        run.state("RUNNING: floor moves")
        for i, m in enumerate(MOVES):
            if i:
                look(run, PAUSE_S)
            run.one(*m)
        run.end = "finished: all five done"
    except wur.End as e:
        run.end = f"ENDED EARLY: {e}"
    except Exception as e:  # noqa: BLE001
        run.end = f"ENDED EARLY: {type(e).__name__}: {e}"
    finally:
        run.say(f"at the end: {run.rig.stop().get('text')}")
        run.throttled()
        run.save()
        try:
            (run.out / "traces.json").write_text(json.dumps(run.rig.call("GET", "/api/fleet/move/trace")), encoding="utf-8")
        except Exception as e:  # noqa: BLE001
            run.say(f"no traces kept: {e}")
        run.state(f"OVER: {run.end}")
    return 0 if run.end.startswith("finished") else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    return go(wur.Run(wur.Rig(a.host, a.port), a.out, a))


if __name__ == "__main__":
    sys.exit(main())
