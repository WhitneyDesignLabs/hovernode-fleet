"""Short texts for the MCP face, in the page's words, from Fleet.snapshot() dicts. Pure functions, so the tests run
them against the stand-ins. Never a raw node line: the `#` line shown is the one the password filter let through."""
from __future__ import annotations

from . import transmitter
from .protocol import SUPPORTED_IFACE
from .words import ago, clock, counters, facts, fmt, label, port_text, state_word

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
    if n.get("iface_ok") is False:
        out.append(f"INTERFACE {n.get('iface')} NOT SUPPORTED (this program speaks {SUPPORTED_IFACE})")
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
             f"  radio: {f['radio'][0]} · drive: {f['drive'][0]} · fault: {f['fault'][0]}",
             f"  last stop: {f['last stop'][0]} · boot {f['boot'][0]} · speed limit: {f['speed limit'][0]}",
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
    head = (f"{len(nodes)} node(s), {live} live · this program speaks interface {SUPPORTED_IFACE} · "
            f"{'read-only' if read_only else 'configure on (page only)'} · at {clock(wall)}")
    order = {"LF": 0, "RF": 1, "LR": 2, "RR": 3}
    nodes = sorted(nodes, key=lambda n: (n.get("machine") or "", order.get(n.get("position") or "", 9), n["chip"]))
    return head + "\n\n" + "\n\n".join(node_block(n, wall) for n in nodes)


def node_events(nodes: list[dict], key: str, count: int) -> str:
    n = resolve(nodes, key)
    count = max(1, min(int(count), EVENTS_MAX))
    evs = (n.get("events") or [])[-count:]
    if not evs:
        return f"{label(n)} ({n['chip']}): no events yet."
    return (f"{label(n)} ({n['chip']}): last {len(evs)} event(s), oldest first "
            f"(the program keeps {EVENTS_MAX} per node in memory; all go to the event log file)\n" +
            "\n".join(f"{clock(t)} {text}" for t, text in evs))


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
