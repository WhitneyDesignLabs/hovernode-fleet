"""Short moves ON THE FLOOR, one set for one start (Tasks 15 to 17; the five moves of 29 Dec 2026, Task 14). Runs ON THE PI beside the program.

Only on Scott's word, given for this start: 1 m clear all round, nobody on or near the robot, Scott's hand at the handover switch.
    python3 bench/floor_moves.py --set left --out ~/fleet-data/bench/<name>
    left, right   four quarter turns that way as one route: the robot should face where it faced at the start
    half-left, half-right     one half turn that way: it should face the other way along the line
    out, back     two metres forward; two metres back
    metre         a metre forward, a rest to look at the tape, and a metre back
    five          the five moves of 29 Dec
    stop-0.2, stop-0.3, stop-0.5     a metre forward at that speed, and STOP asked when the wheels say half a metre (bench/braking.py
                  measures it from the recording)
    home          straight back as far as the last move went forward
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

TURN = 0.5             # turns/s: the middle of what Scott's own turns use
MOVES = (("straight", 0.1, 0.2), ("pivot", 90, TURN), ("straight", 0.1, 0.2), ("pivot", 90, TURN), ("pivot", -90, TURN))
ROUTES = {"left": [{"angle_deg": 90, "speed": TURN}] * 4, "right": [{"angle_deg": -90, "speed": TURN}] * 4}
SINGLES = {"five": (MOVES, 3.0), "metre": ((("straight", 1.0, 0.3), ("straight", -1.0, 0.3)), 8.0),
           "out": ((("straight", 2.0, 0.3),), 0.0), "back": ((("straight", -2.0, 0.3),), 0.0),
           "half-left": ((("pivot", 180, TURN),), 0.0), "half-right": ((("pivot", -180, TURN),), 0.0)}      # the moves, and the rest between two
STOPS = {f"stop-{v}": v for v in (0.2, 0.3, 0.5)}
STOP_AT_M, HOME_MOST_M = 0.5, 1.1
SETS = (*ROUTES, *SINGLES, *STOPS, "home")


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


def turned(d):
    return f"  {d['ask']}: {d['why']}, wheels say {d['angle_deg']:+.1f} degrees, {d['seconds']:.1f} s, " + \
           " ".join(f"{p} {w['did_m'] * 1000:+.0f}" for p, w in d["wheels"].items()) + " mm"


def stopped(run, speed):
    """One straight metre, ended by our own STOP in its middle."""
    f = run.wait_ready(15)
    base, m = f["nodes"], f["machines"][wur.M]
    before, size = m["history"][-1]["number"] if m["history"] else None, m["circumference_m"]
    run.ask("straight", 1.0, speed)
    t_end, asked = time.monotonic() + 20, False
    while True:
        f = run.rig.facts()
        m, ns = f["machines"][wur.M], f["nodes"]
        if m["running"] is None and m["history"] and m["history"][-1]["number"] != before:
            break
        gone = [(ns[p]["pos"] - base[p]["pos"]) * ns[p]["factor"] / ns[p]["cpr"] * size for p in wur.WHEELS if ns[p]["pos"] is not None]
        if not asked and gone and sum(gone) / len(gone) >= STOP_AT_M:
            run.say(run.rig.stop().get("text"))
            asked = True
        if time.monotonic() > t_end:
            raise wur.End("the move did not end in 20 s")
        time.sleep(0.02)
    d = m["history"][-1]
    run.moves.append(d)
    run.say(turned(d) + "; after the stop " + " ".join(f"{p} {w['after_m'] * 1000:+.0f}" for p, w in d["wheels"].items()) + " mm")
    if not d["why"].startswith("STOP from"):
        raise wur.End(f"it was not our stop that ended it: {d['why']}")
    if bad := run.wrong(f, base):
        raise wur.End(bad)


def home(run):
    h = run.rig.facts()["machines"][wur.M]["history"]
    if not h or h[-1]["kind"] != "straight" or not 0.03 <= h[-1]["mean_m"] <= HOME_MOST_M:
        raise wur.End(f"the last move was not a straight one forward of at most {HOME_MOST_M} m: there is no way home to work out")
    run.one("straight", -round(h[-1]["mean_m"], 3), 0.3)
    run.say(turned(run.moves[-1]))


def go(run, name="five"):
    try:
        run.throttled()
        look(run, 0)
        run.state(f"RUNNING: floor moves, {name}")
        if name in ROUTES:
            try:
                run.a_route(ROUTES[name])
            finally:
                for d in (run.route or {}).get("moves", []):
                    run.say(turned(d))
        elif name in STOPS:
            stopped(run, STOPS[name])
        elif name == "home":
            home(run)
        else:
            moves, rest = SINGLES[name]
            for i, m in enumerate(moves):
                if i:
                    look(run, rest)
                run.one(*m)
                run.say(turned(run.moves[-1]) + (f", mean {run.moves[-1]['mean_m'] * 1000:+.1f} mm" if m[0] == "straight" else ""))
        run.end = f"finished: {name}, " + ("stopped as asked" if name in STOPS else "all done")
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
    ap.add_argument("--set", required=True, choices=SETS)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    return go(wur.Run(wur.Rig(a.host, a.port), a.out, a), a.set)


if __name__ == "__main__":
    sys.exit(main())
