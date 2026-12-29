"""One unattended run, WHEELS UP (Task 13, Part D): moves, a route, one chip's USB lost in mid-move, the program killed in mid-move.

Runs ON THE PI beside the fleet program, plain Python, and asks for moves through the same door as chat: every limit and check of
the fleet program holds, and Scott's switches decide (drive mode and "chat may ask" on the page; enable and handover on the
transmitter). It turns no switch, opens no port and sends no line itself.
    nohup python3 bench/wheels_up_run.py --out ~/fleet-data/bench/<name> &
The run ends by itself. Any stop it did not ask for ends it. What it waits for is in <out>/state; the table is <out>/table.md.

The lost USB: Linux switches the hub port off (sysfs `disable`), as if the cable were out for the Pi and for the chip's data lines.
Never with port 1-1.2: on a Pi 3B that one can take the 5 V of all four with it. A chip keeps its own 5 V from the hoverboard board
with the packs in. The kill: SIGKILL to the fleet program; systemd starts it again after 5 s.
"""
import argparse
import http.client
import json
import os
import signal
import statistics
import subprocess
import sys
import time
from pathlib import Path

M = "skid4"
WHEELS = ("LF", "RF", "LR", "RR")
SPEEDS, LENGTHS, ANGLES, TIMES, PIVOT_SPEED = (0.2, 0.3, 0.45), (0.5, 2.0), (90, 180), 3, 0.3
ROUTE = [{"distance_m": 0.5, "speed": 0.3}, {"angle_deg": 90, "speed": 0.3}, {"distance_m": 0.5, "speed": 0.3},
         {"angle_deg": -90, "speed": 0.3}, {"distance_m": -0.5, "speed": 0.3}]
LOST = ("straight", 2.0, 0.2)          # the move in which the Pi is lost, INTO_S after the schedule began
INTO_S = 5.0
ON_ITS_WAY = ("the node is not armed yet", "waiting for the node's next status line after the stop", "the wheel is not at rest",
              "it is being driven or stopped")      # after every move: not worth a line
WATCH_S = 30.0                         # how long the restarted program is watched, once all four wheels are back


class End(Exception):
    """The run is over early, with the reason."""


class Rig:
    """The fleet program as this run sees it."""

    def __init__(self, host, port):
        self.host, self.port, self.c = host, port, None

    def call(self, method, path, body=None, timeout=3.0):
        for again in (True, False):
            try:
                if self.c is None:
                    self.c = http.client.HTTPConnection(self.host, self.port, timeout=timeout)
                self.c.request(method, path, body and json.dumps(body), {"X-Fleet-Face": "bench", "Content-Type": "application/json"})
                return json.loads(self.c.getresponse().read())
            except (OSError, http.client.HTTPException, ValueError):
                if self.c is not None:
                    self.c.close()
                self.c = None
                if not again or method == "POST":         # an ask is never made twice
                    raise

    def facts(self):
        return self.call("GET", "/api/fleet/facts")

    def stop(self):
        try:
            return self.call("POST", "/api/fleet/move/stop")
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "text": f"STOP NOT SENT: {e}"}


class Run:
    def __init__(self, rig, out: Path, a):
        self.rig, self.out, self.a = rig, out, a
        self.moves, self.route, self.lost, self.killed, self.end = [], None, None, None, "not finished"
        self.t0 = time.time()
        self.power, self.base = [], None                    # base: the wheels as the last good move left them
        out.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------ small things
    def say(self, text):
        print(time.strftime("%H:%M:%S"), text, flush=True)

    def state(self, text):
        (self.out / "state").write_text(text + "\n", encoding="utf-8")
        self.say(f"== {text}")

    def throttled(self):
        try:
            v = subprocess.run(["vcgencmd", "get_throttled"], capture_output=True, text=True, timeout=3).stdout.strip()
        except OSError:
            v = "not a Pi"
        if not self.power or self.power[-1] != v:
            self.power.append(v)

    def wrong(self, f, base=None):
        """A stop, a fault or a restart nobody asked for; None if all is well."""
        for p in WHEELS:
            n = f["nodes"].get(p)
            if n is None or not n["connected"]:
                return f"{p}: not attached"
            if n["flt"]:
                return f"{p}: fault {n['flt']}"
            if base and (n["restarts"], n["boot"]) != (base[p]["restarts"], base[p]["boot"]):
                return f"{p}: the chip restarted (reset {n['rst']}, boot {n['boot']})"
            if base and n["stops"] != base[p]["stops"] and n["stop"] != 1:
                return f"{p}: stopped by itself, code {n['stop']}"
        return None

    def wait_ready(self, within, watch=True):
        """Until a move would be taken. Returns the facts then."""
        t_end, told = time.monotonic() + within, None
        while time.monotonic() < t_end:
            f = self.rig.facts()
            m = f["machines"][M]
            if watch and (bad := self.wrong(f, self.base)):
                raise End(bad)
            why = m["refusal"] if m["refusal"] else None if m["chat_may"] else 'the switch "chat may ask" is off'
            if why is None:
                return f
            if why != told and not why.endswith(ON_ITS_WAY):
                self.say(f"waiting: {why}")
            told = why
            time.sleep(0.2)
        raise End(f"not ready within {within:.0f} s: {told}")

    def ask(self, kind, amount, speed):
        path = f"/api/fleet/move/{kind}?{'distance_m' if kind == 'straight' else 'angle_deg'}={amount}&speed={speed}"
        r = self.rig.call("POST", path)
        if not r["ok"]:
            raise End(f"{kind} {amount:+g} at {speed:g} was not taken: {r['text']}")

    # ------------------------------------------------------------------ the parts
    def one(self, kind, amount, speed):
        f = self.wait_ready(15)
        base, before = f["nodes"], len(f["machines"][M]["history"]) and f["machines"][M]["history"][-1]["number"]
        self.ask(kind, amount, speed)
        t_end = time.monotonic() + 40
        while True:
            time.sleep(0.1)
            f = self.rig.facts()
            h = f["machines"][M]["history"]
            if f["machines"][M]["running"] is None and h and h[-1]["number"] != before:
                break
            if time.monotonic() > t_end:
                raise End("a move did not end in 40 s")
        d = h[-1]
        self.moves.append(d)
        self.say(f"{d['ask']}: {d['why']}, {d['seconds']:.1f} s, gap {d['spread_m'] * 1000:.0f} mm, rest {d['rest_s'] or 0:.2f} s, errors "
                 + " ".join(f"{p} {w['error_m'] * 1000:+.0f}" for p, w in d["wheels"].items()))
        self.save()
        if d["why"] != "done" or not d["still"]:
            raise End(f"{d['ask']} did not end done: {d['why']}")
        if bad := self.wrong(f, base):
            raise End(bad)
        self.base = f["nodes"]

    def a_route(self, moves=None):
        base = self.wait_ready(15)["nodes"]
        r = self.rig.call("POST", "/api/fleet/move/route", {"moves": moves or ROUTE})
        if not r["ok"]:
            raise End(f"the route was not taken: {r['text']}")
        t_end = time.monotonic() + 130
        while time.monotonic() < t_end:
            time.sleep(0.2)
            f = self.rig.facts()
            m = f["machines"][M]
            if m["route"] is None and m["routes"]:
                self.route = {**m["routes"][-1], "moves": [d for d in m["history"] if d["route"] and d["route"][0] == m["routes"][-1]["number"]]}
                self.say(f"route: {self.route['why']}, {self.route['done']} of {self.route['of']} moves, {self.route['seconds']:.0f} s")
                self.save()
                if self.route["why"] != "done":
                    raise End(f"the route ended: {self.route['why']}")
                if bad := self.wrong(f, base):
                    raise End(bad)
                self.base = f["nodes"]
                return
        raise End("the route did not end in 130 s")

    def rolling(self):
        """Start the move in which something is lost, and come back INTO_S after it began, with the chips' clocks."""
        self.wait_ready(20)
        self.ask(*LOST)
        t_end, begun, clocks = time.monotonic() + 15, None, {p: [] for p in WHEELS}
        while time.monotonic() < t_end:
            f = self.rig.facts()
            m = f["machines"][M]
            if m["running"] is None:
                raise End(f"the move ended before anything was taken away: {m['history'] and m['history'][-1]['why']}")
            for p in WHEELS:
                clocks[p].append(f["nodes"][p]["start_at"])
            if begun is None and m["begun"]:
                begun = time.monotonic()
            if begun is not None and time.monotonic() - begun >= INTO_S:
                f = self.rig.facts()                      # as fresh as can be
                if min(abs(f["nodes"][p]["speed"] or 0) for p in WHEELS) < 0.1:
                    raise End("not all four wheels were turning when something was to be taken away")
                return f, {p: statistics.median(c) for p, c in clocks.items()}
            time.sleep(0.05)
        raise End("the move did not begin")

    def stops_after(self, f0, clocks, t_cut, f1):
        """Per wheel, by the chip's own stop list: the first stop after `t_cut`, when, and how far it ran on."""
        out = {}
        for p in WHEELS:
            a, b = f0["nodes"][p], f1["nodes"][p]
            # after the cut by the chip's clock too: right after a route the list in f0 may be some moves old (seen 29 Dec)
            new = [e for e in b["stop_list"] or [] if e["n"] > (a["stop_total"] or 0) and clocks[p] + e["ms"] / 1000 > t_cut - 0.05]
            row = {"rst": b["rst"], "same_start": a["boot"] == b["boot"], "stops_new": len(new), "codes": [e["code"] for e in new][::-1]}
            if new:
                e = new[-1]                                # newest first: the last one is the first stop
                at = clocks[p] + e["ms"] / 1000
                row |= {"code": e["code"], "after_cut_s": at - t_cut, "after_v_s": at - a["last_v_at"] if a["last_v_at"] else None}
            turned = (b["pos"] - a["pos"]) * a["factor"] / a["cpr"]
            row["ran_on_m"] = turned * f0["machines"][M]["circumference_m"]
            out[p] = row
        return out

    def settled(self, f0, within, need=WHEELS):
        """Until all wheels are back, at rest, and their stop lists show a stop that was not there before."""
        t_end, f = time.monotonic() + within, None
        while time.monotonic() < t_end:
            try:
                f = self.rig.facts()
            except Exception:  # noqa: BLE001  (the program is not back yet)
                f = None
            if f and all((n := f["nodes"].get(p)) and n["connected"] and n["rest"] and n["stop_list"] is not None and
                         (n["stop_total"] or 0) > (f0["nodes"][p]["stop_total"] or 0) for p in need):
                return f
            time.sleep(0.2)
        raise End("the wheels were not all back, at rest and with their stop on record in time" if f else "the fleet program did not come back")

    def port_off(self, f, off: bool):
        if self.a.ctl:                                      # rehearsal: the stand-in rig does it
            with open(self.a.ctl, "a", encoding="ascii") as c:
                c.write(f"{'unplug' if off else 'plug'}={self.a.victim}\n")
            return
        port = f["nodes"][self.a.victim]["port"]             # e.g. 1-1.5
        hub, n = port.rsplit(".", 1)
        if n == "2":
            raise End("port 1-1.2 is never switched off")
        subprocess.run(["sudo", "-n", "tee", f"/sys/bus/usb/devices/{hub}:1.0/{hub}-port{n}/disable"], input="1" if off else "0",
                       text=True, stdout=subprocess.DEVNULL, check=True, timeout=5)

    def lose_usb(self):
        self.state(f"RUNNING: the USB of {self.a.victim} goes in mid-move")
        f0, clocks = self.rolling()
        t_cut = time.monotonic()
        try:
            self.port_off(f0, True)
            took = time.monotonic() - t_cut
            time.sleep(6.0)
            f = self.rig.facts()
            d = f["machines"][M]["history"][-1]
        finally:
            self.port_off(f0, False)
        f1 = self.settled(f0, 40)
        self.base = None                                    # one wheel stopped by itself, as it was meant to
        self.lost = {"why": d["why"], "seen_gone": not f["nodes"][self.a.victim]["connected"], "switch_s": took,
                     "wheels": self.stops_after(f0, clocks, t_cut, f1)}
        self.say(f"lost USB: {json.dumps(self.lost)}")
        self.save()
        time.sleep(8)
        f2 = self.rig.facts()
        if f2["machines"][M]["running"] or any(f2["nodes"][p]["pos"] != f1["nodes"][p]["pos"] or f2["nodes"][p]["driven"] for p in WHEELS):
            raise End("a wheel moved again after the USB came back")

    def flip(self):
        """The victim attached with the handover on: the fleet program wants to see it off once. Only a thumb can do that."""
        self.state("WAITING FOR SCOTT: handover off, then on again; then hands clear")
        t_end, off = time.monotonic() + 3600, False
        while time.monotonic() < t_end:
            f = self.rig.facts()
            hs = [f["nodes"][p]["handover"] for p in WHEELS]
            off = off or all(h is False for h in hs)
            if off and all(hs):
                self.say("seen: off and on again")
                time.sleep(10)
                self.wait_ready(20, watch=False)
                return
            time.sleep(0.2)
        raise End("the handover was not switched off and on")

    def kill(self):
        self.state("RUNNING: the fleet program is killed in mid-move")
        f0, clocks = self.rolling()
        pid = f0["pid"]
        cmd = Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ").decode()
        if "hovernode_fleet" not in cmd:
            self.rig.stop()
            raise End(f"process {pid} is not the fleet program: not killed")
        t_cut = time.monotonic()
        os.kill(pid, signal.SIGKILL)
        f1 = self.settled(f0, 60)
        back = time.monotonic() - t_cut
        self.killed = {"new_program": f1["pid"] != pid, "back_s": back, "wheels": self.stops_after(f0, clocks, t_cut, f1)}
        # the handover is still on: whatever the new program does now, it does by itself
        t_end, odd = time.monotonic() + WATCH_S, []
        while time.monotonic() < t_end:
            f = self.rig.facts()
            if f["drive_on"] or f["machines"][M]["chat_may"] or f["machines"][M]["running"]:
                odd.append("drive mode, \"chat may ask\" or a move is on")
            for p in WHEELS:
                n, a = f["nodes"][p], f1["nodes"][p]
                if n["driven"] or n["last_v_at"] is not None:
                    odd.append(f"{p} was sent a speed")
                if n["pos"] is not None and a["pos"] is not None and abs(n["pos"] - a["pos"]) > 2:
                    odd.append(f"{p} turned")
            time.sleep(0.5)
        self.killed |= {"handover_on": all(f["nodes"][p]["handover"] for p in WHEELS), "watched_s": WATCH_S,
                        "odd": sorted(set(odd)), "refusal": f["machines"][M]["refusal"]}
        self.say(f"killed: {json.dumps(self.killed)}")
        self.save()

    # ------------------------------------------------------------------ all of it
    def plan(self):
        for _ in range(1 if self.a.quick else TIMES):
            for v in SPEEDS:
                for m in LENGTHS[:1] if self.a.quick else LENGTHS:
                    yield "straight", m, v
                    yield "straight", -m, v
            for deg in ANGLES:
                yield "pivot", deg, PIVOT_SPEED
                yield "pivot", -deg, PIVOT_SPEED

    def go(self):
        try:
            self.throttled()
            self.state("WAITING FOR SCOTT: the switches")
            self.wait_ready(3600, watch=False)
            self.state("RUNNING: starts in 15 s, hands clear")
            time.sleep(15)
            if not self.a.only_lost:
                self.state("RUNNING: moves")
                for i, m in enumerate(self.plan()):
                    self.one(*m)
                    self.throttled()
                self.state("RUNNING: route")
                self.a_route()
            self.lose_usb()
            self.throttled()
            self.flip()
            self.kill()
            self.end = "finished: everything it was to do was done"
        except End as e:
            self.end = f"ENDED EARLY: {e}"
        except Exception as e:  # noqa: BLE001
            self.end = f"ENDED EARLY: {type(e).__name__}: {e}"
        finally:
            self.say(f"at the end: {self.rig.stop().get('text')}")
            self.throttled()
            self.save()
            self.state(f"OVER: {self.end}")
        return 0 if self.end.startswith("finished") else 1

    def save(self):
        d = {k: getattr(self, k) for k in ("t0", "end", "power", "moves", "route", "lost", "killed")}
        (self.out / "run.json").write_text(json.dumps(d, indent=1), encoding="utf-8")
        (self.out / "table.md").write_text(table(d), encoding="utf-8")


# ------------------------------------------------------------------------------------------------ the table and the verdicts
def verdicts(d) -> list:
    """(what, PASS | FAIL | NOT RUN, words)"""
    out, done = [], [m for m in d["moves"] if m["why"] == "done" and m["still"]]
    if d["moves"]:
        worst = max(abs(w["error_m"]) for m in d["moves"] for w in m["wheels"].values())
        gap = max(m["spread_m"] for m in d["moves"])
        out.append(("moves in step", "PASS" if len(done) == len(d["moves"]) else "FAIL",
                    f"{len(done)} of {len(d['moves'])} ended done; largest gap between wheels {gap * 1000:.0f} mm, largest end error "
                    f"{worst * 1000:.0f} mm"))
    else:
        out.append(("moves in step", "NOT RUN", ""))
    r = d["route"]
    out.append(("route of five", "NOT RUN", "") if not r else
               ("route of five", "PASS" if r["why"] == "done" else "FAIL", f"{r['done']} of {r['of']} done in {r['seconds']:.0f} s: {r['why']}"))
    c = d["lost"]
    if c:
        ws = c["wheels"]
        victim = [p for p, w in ws.items() if w.get("code") == 2]
        ok = (c["seen_gone"] and len(victim) == 1 and all(w.get("code") == 1 for p, w in ws.items() if p not in victim) and
              all(w["stops_new"] == 1 and w["same_start"] for w in ws.values()) and max(w["after_cut_s"] for w in ws.values()) < 1.5)
        out.append(("one chip's USB lost", "PASS" if ok else "FAIL", f"the move ended: {c['why']}"))
    else:
        out.append(("one chip's USB lost", "NOT RUN", ""))
    k = d["killed"]
    if k:
        ws = k["wheels"]
        ok = k["new_program"] and all(w.get("code") == 2 and w["stops_new"] == 1 and w["same_start"] and w["after_cut_s"] < 1.5 for w in ws.values())
        out.append(("program killed", "PASS" if ok else "FAIL", f"back with all four wheels after {k['back_s']:.0f} s"))
        if "odd" in k:
            out.append(("the restarted program starts nothing", "PASS" if not k["odd"] and k["handover_on"] else "FAIL",
                        "; ".join(k["odd"]) or f"watched {k['watched_s']:.0f} s with the handover {'on' if k['handover_on'] else 'NOT ON'}"))
    else:
        out.append(("program killed", "NOT RUN", ""))
    return out


def table(d) -> str:
    t = [f"# Wheels-up run, {time.strftime('%d %b %Y %H:%M', time.localtime(d['t0']))}", "", d["end"], "",
         "| Item | Verdict | |", "|---|---|---|"] + [f"| {a} | **{b}** | {c} |" for a, b, c in verdicts(d)]
    t += ["", f"Pi power flags seen, in order: {', '.join(d['power'])}", ""]
    if d["moves"]:
        t += ["Lengths in mm. Gap: the largest during the move. End errors: smallest and largest over the repeats, + is too far. Rest: from the "
              "last wheel told 0 to its last count.", "", "| Move | Times | Gap, largest | " + " | ".join(WHEELS) + " | Rest, longest |",
              "|---|---|---|" + "---|" * len(WHEELS) + "---|"]
        groups = {}
        for m in d["moves"]:
            groups.setdefault(m["ask"], []).append(m)
        for ask, ms in sorted(groups.items(), key=lambda kv: (kv[1][0]["kind"] != "straight", kv[1][0]["speed"], abs(kv[1][0]["amount"]), kv[1][0]["amount"] < 0)):
            errs = []
            for p in WHEELS:
                e = [m["wheels"][p]["error_m"] * 1000 for m in ms]
                errs.append(f"{min(e):+.0f} to {max(e):+.0f}")
            worst = max(ms, key=lambda m: m["spread_m"])
            t.append(f"| {ask} | {len(ms)} | {worst['spread_m'] * 1000:.0f} ({worst['last_wheel']} behind) | " + " | ".join(errs) +
                     f" | {max(m['rest_s'] or 0 for m in ms):.2f} s |")
        t.append("")
    for name, c in (("One chip's USB lost in mid-move", d["lost"]), ("The program killed in mid-move", d["killed"])):
        if c:
            t += [f"**{name}** ({LOST[1]:g} m at {LOST[2]:g} turns/s, {INTO_S:g} s into it). Times by the chips' own stop records.", "",
                  "| Wheel | Stop code | After the loss | After its last `v` | Ran on |", "|---|---|---|---|---|"]
            for p, w in c["wheels"].items():
                v = w.get("after_v_s")
                t.append(f"| {p} | {w.get('code', 'none')} | {w['after_cut_s']:.2f} s | {'-' if v is None else f'{v:.2f} s'} | {w['ran_on_m'] * 1000:.0f} mm |"
                         if "code" in w else f"| {p} | none | - | - | {w['ran_on_m'] * 1000:.0f} mm |")
            t.append("")
    return "\n".join(t) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--victim", default="RR", choices=[w for w in WHEELS if w != "LF"], help="whose USB is lost (never LF: port 1-1.2)")
    ap.add_argument("--quick", action="store_true", help="each short move once")
    ap.add_argument("--only-lost", action="store_true", help="the two lost cases only")
    ap.add_argument("--ctl", help="rehearsal: the control file of bench/standin_rig.py, which then unplugs instead of Linux")
    a = ap.parse_args()
    run = Run(Rig(a.host, a.port), a.out, a)
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(End("it was told to end")))
    return run.go()


if __name__ == "__main__":
    sys.exit(main())
