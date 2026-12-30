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
    box-0.2, box-0.3, box-0.5        (Task 19 Part C) a box stands 1.5 m from the front sensors: two metres forward are asked, and the stop
                  rule must end it. If the wheels say 1.35 m, this script sends STOP itself: the rule has failed
    close         (Task 20 Part C) the box at 1.5 m and "how close" at its lowest, set by Scott: two metres forward at 0.5. The stop rule
                  must end it; this script sends STOP itself 2 cm before the set distance. It then says how fast each stretch was
    refused       half a metre forward is asked with the box in the way: it must not be taken. If it is, STOP at once
    half, half-back           half a metre forward; half a metre back
    home          straight back to where the straight moves since the program's start, or since the last turn, began
It asks through the same door as chat, so every limit and check of the fleet program holds and Scott's switches decide. Unlike
wheels_up_run.py it does not wait for the switches: if a move would not be taken at the start, nothing happens. The first move that
does not end "done", a stop, or a switch turned off ends it all; nothing is asked twice.
"""
import argparse
import importlib.util
import json
import sys
import threading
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
           "half": ((("straight", 0.5, 0.2),), 0.0), "half-back": ((("straight", -0.5, 0.2),), 0.0),
           "half-left": ((("pivot", 180, TURN),), 0.0), "half-right": ((("pivot", -180, TURN),), 0.0)}      # the moves, and the rest between two
STOPS = {f"stop-{v}": v for v in (0.2, 0.3, 0.5)}
BOXES = {f"box-{v}": v for v in (0.2, 0.3, 0.5)}
STOP_AT_M, HOME_MOST_M = 0.5, 2.0
BOX_ASK_M, BOX_MOST_M = 2.0, 1.35          # the box is at 1.5 m
BOX_AT_M, SPARE_M = 1.5, 0.02
SETS = (*ROUTES, *SINGLES, *STOPS, *BOXES, "close", "refused", "home")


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


def until(run, amount, speed, stop_at):
    """One straight move; our own STOP goes out if the wheels say `stop_at` metres. Returns how it ended and whether we stopped it."""
    f = run.wait_ready(15)
    base, m = f["nodes"], f["machines"][wur.M]
    before, size = m["history"][-1]["number"] if m["history"] else None, m["circumference_m"]
    run.ask("straight", amount, speed)
    t_end, asked = time.monotonic() + 20, False
    while True:
        f = run.rig.facts()
        m, ns = f["machines"][wur.M], f["nodes"]
        if m["running"] is None and m["history"] and m["history"][-1]["number"] != before:
            break
        gone = [(ns[p]["pos"] - base[p]["pos"]) * ns[p]["factor"] / ns[p]["cpr"] * size for p in wur.WHEELS if ns[p]["pos"] is not None]
        if not asked and gone and sum(gone) / len(gone) >= stop_at:
            run.say(run.rig.stop().get("text"))
            asked = True
        if time.monotonic() > t_end:
            raise wur.End("the move did not end in 20 s")
        time.sleep(0.02)
    d = m["history"][-1]
    run.moves.append(d)
    run.say(turned(d) + "; after the stop " + " ".join(f"{p} {w['after_m'] * 1000:+.0f}" for p, w in d["wheels"].items()) + " mm")
    if bad := run.wrong(f, base):
        raise wur.End(bad)
    return d, asked


def stopped(run, speed):
    """One straight metre, ended by our own STOP in its middle."""
    d, _ = until(run, 1.0, speed, STOP_AT_M)
    if not d["why"].startswith("STOP from"):
        raise wur.End(f"it was not our stop that ended it: {d['why']}")


def box(run, speed):
    """Towards the box: only the stop rule may end it."""
    d, ours = until(run, BOX_ASK_M, speed, BOX_MOST_M)
    if ours or not d["why"].startswith("OBSTACLE STOP"):
        raise wur.End(f"THE STOP RULE DID NOT END IT: {d['why']}")
    run.say(f"  gone when it stood: {d['mean_m'] * 1000:.0f} mm by the wheels")


def pace(traces, size) -> list:
    """How fast the machine went in each 10 cm of the last half metre: [(cm before the end, turns/s)], from the trace of the newest move."""
    ws = list(traces["moves"][wur.M][-1]["wheels"].values())
    rows = [(sum(r[1] for r in at) / len(at), sum(r[2] for r in at) / len(at)) for at in zip(*ws)]
    end, out = rows[-1][0], []
    for far in (500, 400, 300, 200, 100):
        here = [v for mm, v in rows if far - 100 <= end - mm < far]
        if here:
            out.append((far // 10, sum(here) / len(here)))
    return out


def close(run):
    """Fast towards the box with "how close" at its lowest: it must slow down and be ended by the rule."""
    d = run.rig.call("GET", "/api/fleet/sonar")
    if d["near_mm"] != d["least_mm"]:
        raise wur.End(f"how close is {d['near_mm'] / 10:.0f} cm, and its lowest is {d['least_mm'] / 10:.0f}: Scott sets it")
    m, ours = until(run, BOX_ASK_M, 0.5, BOX_AT_M - d["near_mm"] / 1000 + SPARE_M)
    size = run.rig.facts()["machines"][wur.M]["circumference_m"]
    run.say("  the last half metre: " + ", ".join(f"{a} to {a - 10} cm before the end {v:.2f} turns/s ({v * size * 100:.0f} cm/s)" for a, v in
                                                 pace(run.rig.call("GET", "/api/fleet/move/trace"), size)))
    if ours or not m["why"].startswith("OBSTACLE STOP"):
        raise wur.End(f"THE STOP RULE DID NOT END IT: {m['why']}")
    run.say(f"  how close was set to {d['near_mm'] / 10:.0f} cm; gone when it stood: {m['mean_m'] * 1000:.0f} mm by the wheels")


def refused(run):
    """The box is in the way: the ask must not be taken."""
    run.wait_ready(15)
    r = run.rig.call("POST", "/api/fleet/move/straight?distance_m=0.5&speed=0.2")
    if r["ok"]:
        raise wur.End(f"IT WAS TAKEN, and stopped by this script: {run.rig.stop().get('text')}")
    run.say(f"not taken, as it should be: {r['text']}")


def way_home(history) -> float:
    """How far forward the last straight moves have brought it, since the last move that was not a straight one."""
    m = 0.0
    for d in reversed(history):
        if d["kind"] != "straight":
            break
        m += d["mean_m"]
    return round(m, 3)


def home(run):
    m = way_home(run.rig.facts()["machines"][wur.M]["history"])
    if not 0.03 <= m <= HOME_MOST_M:
        raise wur.End(f"the straight moves so far come to {m:+.2f} m forward: no way home of at most {HOME_MOST_M} m to work out")
    run.one("straight", -m, 0.3)
    run.say(turned(run.moves[-1]))


def listen(rig, path, over):
    """Every line of the distance sensors while this runs, with its time: what they said before a stop is then on record."""
    last = None
    with open(path, "w", encoding="utf-8") as f:
        while not over.wait(0.04):
            try:
                d = rig.call("GET", "/api/fleet/sonar")
            except Exception:  # noqa: BLE001
                continue
            if d.get("lines") != last:
                last = d.get("lines")
                f.write(json.dumps({"t": round(time.time(), 3), "line": last, "mm": d.get("mm"), "close": d.get("close")}) + "\n")


def go(run, name="five"):
    over, ears = threading.Event(), None
    if isinstance(run.rig, wur.Rig):
        ears = threading.Thread(target=listen, args=(wur.Rig(run.rig.host, run.rig.port), run.out / "sonar.jsonl", over), daemon=True)
        ears.start()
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
        elif name in BOXES:
            box(run, BOXES[name])
        elif name == "close":
            close(run)
        elif name == "refused":
            refused(run)
        elif name == "home":
            home(run)
        else:
            moves, rest = SINGLES[name]
            for i, m in enumerate(moves):
                if i:
                    look(run, rest)
                run.one(*m)
                run.say(turned(run.moves[-1]) + (f", mean {run.moves[-1]['mean_m'] * 1000:+.1f} mm" if m[0] == "straight" else ""))
        run.end = f"finished: {name}, " + ("stopped as asked" if name in STOPS else "stopped by the rule" if name in BOXES or name == "close" else "refused, as it should be" if name == "refused" else "all done")
    except wur.End as e:
        run.end = f"ENDED EARLY: {e}"
    except Exception as e:  # noqa: BLE001
        run.end = f"ENDED EARLY: {type(e).__name__}: {e}"
    finally:
        run.say(f"at the end: {run.rig.stop().get('text')}")
        over.set()
        if ears is not None:
            ears.join(timeout=2)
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
