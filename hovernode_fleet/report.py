"""Short texts for the MCP face, in the page's words, from Fleet.snapshot() dicts. Pure functions, so the tests run
them against the stand-ins. Never a raw node line: the `#` line shown is the one the password filter let through."""
from __future__ import annotations

from .moves import did_words, route_end_words, so_far_words, step_words, wheel_words
from . import transmitter
from .protocol import IFACE_WORDS
from .recorder import hms, size_words
from .words import (FROZEN_MARK, ago, clock, counters, facts, fault_mark, fmt, frozen_stops, hang_mark, label, own_stop_lines, port_text,
                    start_mark, state_word, stop_list_head, stop_list_lines)

EVENTS_MAX = 50          # what the program keeps per node in memory (node.EVENTS_KEPT)


class NotFound(LookupError):
    pass


def resolve(nodes: list[dict], key: str) -> dict:
    """A node by position (LF), name, chip id (D4:05:92:48:BD:30) or the chip id's last four hex digits (BD30)."""
    k = (key or "").strip()
    if not k:
        raise NotFound("name a node: its position (LF), name, chip id, or the last four hex digits of its chip id")
    ku = k.upper().replace(":", "")
    hits = [n for n in nodes if n["chip"].upper().replace(":", "") == ku]
    if not hits:
        hits = [n for n in nodes if (n.get("position") or "").upper() == k.upper()]
    if not hits:
        hits = [n for n in nodes if (n.get("name") or "") == k]
    if not hits and len(ku) == 4:
        hits = [n for n in nodes if n["chip"].upper().replace(":", "").endswith(ku)]
    if not hits:
        known = ", ".join(f"{label(n)} ({n['chip']})" for n in nodes) or "none"
        raise NotFound(f"no node matches {k!r}. Known: {known}")
    if len(hits) > 1:
        live = [n for n in hits if n.get("connected")]
        if len(live) == 1:
            return live[0]
        raise NotFound(f"{k!r} matches more than one node: " + ", ".join(f"{label(n)} {n['chip']}" for n in hits) +
                       ". Use the chip id.")
    return hits[0]


def marks(n: dict) -> list[str]:
    out = []
    if n.get("dead"):
        out.append(n["dead"]["text"])
    if n.get("hang_at"):
        out.append(f"{hang_mark(n)} ({n['hang_text']})")
    if n.get("iface_ok") is False:
        out.append(f"INTERFACE {n.get('iface')} NOT SUPPORTED (this program speaks {IFACE_WORDS})")
    if n.get("restarted_recently"):
        out.append(f"RESTARTED ({n.get('restart_why')})")
    if n.get("standin"):
        out.append("STAND-IN (not a real node)")
    if n.get("sim"):
        out.append("SIMULATED WHEEL")
    if n.get("setup_mode"):
        out.append("SETUP MODE")
    if n.get("chip_mismatch"):
        out.append("CHIP ID MISMATCH")
    if n.get("unsaved"):
        out.append("CHANGED, NOT SAVED")
    if n.get("unlock"):
        out.append("SPEED UNLOCKED")
    if frozen_stops(n):
        out.append(FROZEN_MARK)
    if n.get("echoes"):
        out.append(f"GOT INPUT THIS PROGRAM NEVER SENT ({n['echoes']}; see node_events)")
    if n.get("handover_at_attach"):
        out.append("HANDOVER SWITCH WAS ON WHEN THE NODE ATTACHED: switch it off")
    if (n.get("drive") or {}).get("target") is not None:
        out.append(f"BRAIN DRIVE RUNNING, target {n['drive']['target']:+.2f} turns/s")
    if n.get("port_mismatch"):
        out.append(f"IN THE {n.get('port_name')} PORT")
    return out


def node_block(n: dict, wall: float) -> str:
    f = facts(n, wall)
    sp = n.get("speed") or {}
    src = sp.get("source")
    head = (f"{label(n)}  name {n.get('name') or '-'}  chip {n['chip']}  [{state_word(n)}]  "
            f"port: {port_text(n)}")
    lines = [head,
             f"  fw {n.get('fw') or '-'}, interface {n.get('iface') or '-'} · mode {f['mode'][0]} · "
             f"commanding: {f['commanding'][0]}",
             f"  speed {fmt(sp.get('machine'))} turns/s{' (avg of R)' if src == 'R' else ''}, "
             f"target {fmt(sp.get('target_machine'))} (machine sign: + is forward for the machine) · "
             f"duty {f['duty'][0]} · brake {f['brake'][0]}",
             f"  radio: {f['radio'][0]} · drive: {f['drive'][0]} · the node says of its drive: {f['node says'][0]} · fault: {f['fault'][0]}",
             f"  last stop: {f['last stop'][0]} · boot {f['boot'][0]} · speed limit: {f['speed limit'][0]} · "
             f"frozen-radio stop: {f['frozen stop'][0]}",
             f"  {counters(n)}"]
    m = marks(n)
    if m:
        lines.append("  marks: " + ", ".join(m))
    lp = n.get("last_plain")
    if lp:
        lines.append(f"  last # line: {lp[1]}  ({ago(wall - lp[0])})")
    return "\n".join(lines)


def fleet_status(nodes: list[dict], wall: float, read_only: bool) -> str:
    if not nodes:
        return "No node seen yet. Nothing is attached to the brain's USB (and no stand-in is configured)."
    live = sum(1 for n in nodes if n.get("connected") and not n.get("stale"))
    head = (f"{len(nodes)} node(s), {live} live · this program speaks interface {IFACE_WORDS} · "
            f"{'read-only' if read_only else 'configure on (page only)'} · at {clock(wall)}")
    for n in nodes:
        if n.get("dead"):
            head += f"\n{n.get('machine') or '(no machine)'} WARNING: {n['dead']['text']}"
        if fault_mark(n):
            head += f"\n{n.get('machine') or '(no machine)'} FAULT: {fault_mark(n)}"
        if start_mark(n):
            head += f"\n{n.get('machine') or '(no machine)'}: {start_mark(n)}"
    for m in sorted({n.get("machine") or "" for n in nodes}):
        own = own_stop_lines([n for n in nodes if (n.get("machine") or "") == m])
        head += "".join(f"\n{(m or '(no machine)') + ': ' if i == 0 else '  '}{t}" for i, t in enumerate(own))
    order = {"LF": 0, "RF": 1, "LR": 2, "RR": 3}
    nodes = sorted(nodes, key=lambda n: (n.get("machine") or "", order.get(n.get("position") or "", 9), n["chip"]))
    return head + "\n\n" + "\n\n".join(node_block(n, wall) for n in nodes)


def node_events(nodes: list[dict], key: str, count: int) -> str:
    n = resolve(nodes, key)
    count = max(1, min(int(count), EVENTS_MAX))
    evs = (n.get("events") or [])[-count:]
    kept = f"\n{stop_list_head(n)}\n" + "\n".join(f"  {ln}" for ln in stop_list_lines(n))
    if n.get("brake_events"):
        t, what = n["brake_events"][-1]
        kept = (f"\nautomatic brake: {n['brake_changes']} times on or off since this program started, last {what} at "
                f"{clock(t)} (kept apart from the events)") + kept
    if not evs:
        return f"{label(n)} ({n['chip']}): no events yet." + kept
    return (f"{label(n)} ({n['chip']}): last {len(evs)} event(s), oldest first "
            f"(the program keeps {EVENTS_MAX} per node in memory; all go to the event log file)\n" +
            "\n".join(f"{clock(t)} {text}" for t, text in evs) + kept)


# --------------------------------------------------------------------------------------------- recordings
def recordings_text(items: list[dict]) -> str:
    if not items:
        return "No recordings yet. A recording is started and stopped on the page, per machine."
    lines = [f"{len(items)} recording(s), newest first (length, size):"]
    for d in items:
        t = "length not known" if d.get("seconds") is None else hms(d["seconds"])
        tail = ("  RUNNING NOW" if d["running"] else "" if d["whole"] else "  (no end line: cut off, the lines up to "
                "there are good)" if not d.get("error") else f"  (NOT READABLE: {d['error']})")
        lines.append(f"{d['name']}  {t}  {size_words(d['bytes'])}{tail}")
    return "\n".join(lines)


def recording_text(s: dict) -> str:
    h = s["header"]
    how = (f"ended: {s['why']}" if s["why"] else "running now" if s["running"] else "no end line: cut off (power?)")
    lines = [f"{s['name']}: {h['machine']}, started {h['started']}, {hms(s['seconds'])}, {size_words(s['bytes'])}, {how}",
             f"  recorded by the fleet program at {h['program']}" +
             (f" · {s['lost']} LINES LOST (the card was too slow)" if s.get("lost") else "")]
    info = {}
    for nd in h["nodes"]:
        info[nd["n"]] = f"fw {nd['fw'] or '-'}, interface {nd['iface'] or '-'}, mode {nd['mode'] or '-'}"
    stops = marks = 0
    for n, d in sorted(s["nodes"].items(), key=lambda kv: (WHEEL_ORDER.get(kv[0], 9), kv[0])):
        lines.append(f"{n}: top speed {d['top']:+.2f} turns/s ({'machine sign' if d['sign_known'] else 'wire sign'}, average "
                     f"over an R line) · {len(d['stops'])} stop(s) · {d['R']} R and {d['C']} C lines, longest gap "
                     f"{d['gap_s']:.1f} s · {info.get(n, 'joined while recording')}")
        stops += len(d["stops"])
        marks += len(d["marks"])
        lines += [f"    {t:.1f} s: stop: {text}" for t, text in d["stops"][:12]]
        if len(d["stops"]) > 12:
            lines.append(f"    ... and {len(d['stops']) - 12} more")
        lines += [f"    {t:.1f} s: DEAD-ENCODER MARK: {text}" for t, text in d["marks"][:12]]
        if d.get("old"):
            lines.append(f"    {d['old']} stored line(s) from while its port was closed: in the file as old, not counted here")
        if d["hangs"]:
            lines.append(f"    HANG seen {d['hangs']} time(s): tell the node side")
    if s.get("moves"):
        lines.append("moves:")
        lines += [f"    {t:.1f} s: {text}" for t, text in s["moves"][:40]]
    lines.insert(2, f"  {stops} stop(s), {marks} dead-encoder mark(s) in all")
    return "\n".join(lines)


def moves_text(v: dict) -> str:
    """One machine's moves (Moves.view), for the MCP face."""
    lim, run = v["limits"], v["running"]
    lines = [f"{v['machine']}: bounded moves. Limits: {lim.distance_m:g} m, {lim.angle_deg:g} degrees, "
             f"{lim.speed_turns_s:g} turns/s at the wheel (a pivot {lim.least_speed('pivot'):g} to {lim.pivot_speed_turns_s:g}, best at 0.5), {lim.seconds:g} s for a whole move; more is refused.",
             f"A route: {lim.route_moves:g} moves and {lim.route_seconds:g} s at most, one after another.",
             f"Chat may ask: {'YES' if v['chat_may'] else 'no (Scott turns the switch on, on the page)'}"]
    lines += [f"FAULT: {t}" for t in v["faults"]]
    lines += v["own_stops"]
    lines += [f"IN THE WAY: {t}: no straight move that way" for t in v["obstacles"]]
    lines += [f"CLOSED: {t}." for t in v["closed"]]
    rt = v["route"]
    if rt:
        lines.append(f"ROUTE {rt['number']} RUNNING: {rt['who']} asked {rt['ask']}; move {rt['at']} of {rt['of']}, {rt['done']} done, "
                     f"{rt['ran']:.0f} s so far, ends in {rt['left']:.0f} s at most" + (f"; ending: {rt['why']}" if rt["why"] else ""))
    if run:
        lines.append(f"RUNNING: move {run['number']}, {run['who']} asked {run['ask']}, {run['ran']:.1f} s so far, "
                     f"stops by itself in {run['left']:.0f} s at most" + (f"; ending: {run['why']}" if run["why"] else ""))
        lines.append(f"  so far: {so_far_words(run)}")
    else:
        lines.append("Between two moves of the route." if rt else "Not moving. " + (f"A move would be refused now: {v['refusal']}" if v["refusal"] else
                                       "A move would be taken now, if its size fits and the speed range allows its speed."))
    if v["routes"]:
        lines.append("Last routes, newest first:")
        lines += [f"  {clock(d['wall'])} route {d['number']}: {d['who']} asked {d['ask']}; ended after {d['seconds']:.1f} s: "
                  f"{route_end_words(d)}" for d in v["routes"]]
    lines.append("Last moves, newest first:" if v["history"] else "No move since the program started.")
    for d in v["history"]:
        lines.append(f"  {clock(d['wall'])} {d['title']}: {d['who']} asked {d['ask']}; ended after {d['seconds']:.1f} s: "
                     f"{d['why']}. {did_words(d)}. {step_words(d)}. {wheel_words(d)}")
    return "\n".join(lines)


def transmitter_text(nodes: list[dict]) -> str:
    machines = sorted({n.get("machine") or "" for n in nodes})
    out = []
    for m in machines:
        group = [n for n in nodes if (n.get("machine") or "") == m]
        p = transmitter.panel(group)
        name = m or "(no machine)"
        if not p["sources"]:
            s = f"{name}: no node of this machine is sending channel lines (C lines come in radio mode only)."
            if p["silent"]:
                s += f" In radio mode with no recent C line: {', '.join(p['silent'])}."
            out.append(s)
            continue
        links = ", ".join(f"{k} {w or '-'}" for k, w in p["rx"].items())
        lines = [f"{name}: transmitter as the nodes see it (from {', '.join(p['sources'])}) · link: {links}"]
        for c in p["channels"]:
            if c["role"]:
                lines.append(f"  {c['role']} (ch {c['ch']}): {c['text'] or '-'}  [{c['us']} us]")
        rest = " · ".join(f"{c['ch']}: {c['us']}" for c in p["channels"] if not c["role"])
        lines.append(f"  other channels (us): {rest}")
        lv = " or ".join(str(v) for v in sorted(set(p["sw_on"].values())))
        lines.append(f"  a switch counts as on above {lv} us"
                     f"{'' if p['sw_on_read'] else ' (default; not yet read from every node)'}")
        if p["disagree"]:
            lines.append("  NODES DISAGREE (at this instant; the page shows a difference only once it has lasted "
                         f"{transmitter.DISAGREE_HOLD_S:g} s):")
            lines += [f"    {t}" for _, t in p["disagree"]]
        else:
            lines.append("  the nodes agree")
        lines.append("  'link ok' means frames are changing, not that someone is driving.")
        out.append("\n".join(lines))
    return "\n\n".join(out) if out else "No node seen yet."


# --------------------------------------------------------------------------------------------- the Pi's health
THROTTLE_BITS = ((0, "under-voltage NOW"), (1, "ARM frequency capped now"), (2, "throttled now"),
                 (3, "soft temperature limit now"), (16, "under-voltage has occurred since boot"),
                 (17, "frequency capping has occurred"), (18, "throttling has occurred"),
                 (19, "soft temperature limit has occurred"))


def throttled_words(value: int) -> str:
    words = [w for bit, w in THROTTLE_BITS if value & (1 << bit)]
    return "all clear" if not words else "; ".join(words)


def pi_health_text(h: dict) -> str:
    lines = []
    if h.get("throttled") is None:
        lines.append(f"power (get_throttled): not available ({h.get('throttled_error', 'not a Pi?')})")
    else:
        lines.append(f"power (get_throttled): {h['throttled']:#x} - {throttled_words(h['throttled'])}")
    t = h.get("temp_c")
    lines.append(f"temperature: {t:.1f} C" if t is not None else "temperature: not available")
    mem = h.get("mem_available_mb")
    lines.append(f"memory available: {mem:.0f} MB of {h.get('mem_total_mb', 0):.0f} MB" if mem is not None
                 else "memory: not available")
    up = h.get("system_up_s")
    lines.append(f"system up: {up / 3600:.1f} h" if up is not None else "system up: not available")
    lines.append(f"fleet program up: {h['program_up_s'] / 3600:.2f} h (since {h.get('program_started', '-')})")
    rss = h.get("program_rss_mb")
    lines.append(f"fleet program memory: {rss:.1f} MB" if rss is not None else "fleet program memory: not available")
    load = h.get("load")
    if load:
        lines.append(f"load (1/5/15 min): {load}")
    return "\n".join(lines)


# --------------------------------------------------------------------------------------------- USB, port by port
WHEEL_ORDER = {"LF": 0, "RF": 1, "LR": 2, "RR": 3}
FAILING_WORDS = ("LINUX IS FAILING TO SET UP THE CHIP{s} on {ports} ({n} protocol errors in the last 2 min). The hub "
                 "sees {them}; Linux cannot talk to {them}: a bad connection, or the Pi's USB controller wedged (21 Dec "
                 "12:54: one bouncy replug did this to all four ports, and a Pi restart cleared it). The fleet program "
                 "cannot fix this. Tell Scott before he moves any cable.")
STUCK_WORDS = ("THE HUB AND LINUX DISAGREE: Linux has stopped hearing the hub's changes (as on 21 Dec 11:39, when "
               "only a Pi restart cleared it). The fleet program cannot fix this, and replugging does not help "
               "while it lasts. Tell Scott before he moves any cable.")


def _program_words(n: dict | None) -> str:
    if n is None:
        return "program: never seen this chip"
    who = label(n)
    if n.get("connected"):
        return f"program: attached as {who}, {state_word(n)}"
    if n.get("attach_error"):
        return f"program: {who} {state_word(n)}"
    return f"program: {who} not attached"


def usb_ports_text(view: dict, nodes: list[dict], port_names: dict, wall: float) -> str:
    kernel, hubs, to = view.get("kernel", {}), view.get("hubs", {}), view.get("timeouts", {})
    errs = view.get("enum_errors", {})
    by_chip = {n["chip"].upper(): n for n in nodes}
    lines = ["USB on the Pi, port by port (Scott's layout: config/ports.json)"]
    hub_errors = {h: v["error"] for h, v in hubs.items() if "error" in v}
    for h, e in hub_errors.items():
        lines.append(f"  hub {h}: its own view is not available ({e})")
    disagree, failing = [], []
    for port, name in sorted(port_names.items(), key=lambda kv: (WHEEL_ORDER.get(kv[1], 9), kv[0])):
        hub, _, num = port.rpartition(".")
        k = kernel.get(port)
        if k is None:
            lw = "Linux: nothing"
        elif k.get("vid") == "303a":
            lw = f"Linux: Espressif chip {(k.get('serial') or '?').upper()}" + (f" ({k['tty']})" if k.get("tty") else
                                                                                  " (NO SERIAL PORT MADE)")
        else:
            lw = f"Linux: something else: {k.get('maker') or ''} {k.get('product') or ''} ({k['vid']}:{k['pid']})"
        hs = hubs.get(hub, {}).get("ports", {}).get(int(num)) if num.isdigit() else None
        if hs is None:
            hw = ""
        else:
            hw = "hub: " + ("connected" if hs["connect"] else "nothing connected")
            if hs["connect"] and not hs["enable"]:
                hw += ", not enabled"
            if hs["changed"]:
                hw += ", A CHANGE LINUX HAS NOT TAKEN"
            if errs.get(port):
                failing.append((name, errs[port]))
                hw += f"  <- Linux failing to set it up ({errs[port]} errors in 2 min)"
            elif hs["connect"] != (k is not None) or hs["changed"]:
                disagree.append(name)
                hw += "  <- disagrees with Linux"
        parts = [lw] + ([hw] if hw else [])
        if k is not None and k.get("vid") == "303a":
            parts.append(_program_words(by_chip.get((k.get("serial") or "").upper())))
        lines.append(f"{name} port ({port}): " + " · ".join(parts))
    for port, k in sorted(kernel.items()):
        if k.get("vid") == "303a" and port not in port_names:
            lines.append(f"also: Espressif chip {(k.get('serial') or '?').upper()} in port {port}, not one of "
                         f"the four · " + _program_words(by_chip.get((k.get("serial") or "").upper())))
    seen = {(k.get("serial") or "").upper() for k in kernel.values() if k.get("vid") == "303a"}
    for n in nodes:
        if n["chip"].upper() not in seen and not n.get("standin"):
            lines.append(f"not on USB now: {label(n)} ({n['chip']}), last in "
                         f"{port_text(n)} · {state_word(n)}")
    if "error" in to:
        lines.append(f"USB host controller log: not readable ({to['error']})")
    else:
        last = f", last at {clock(to['last'])}" if to.get("last") else ""
        lines.append(f"USB host controller: {to['count']} transfer timeouts since boot, {to['last_minute']} in the "
                     f"last minute{last}. A burst comes with any unplug; a steady trickle came with the 21 Dec stall.")
    if failing:
        n = sum(c for _, c in failing)
        lines.append(FAILING_WORDS.format(s="S" if len(failing) > 1 else "", ports=", ".join(p for p, _ in failing),
                                          n=n, them="them" if len(failing) > 1 else "it"))
    if disagree:
        lines.append(f"{STUCK_WORDS} Ports: {', '.join(disagree)}.")
    return "\n".join(lines)
