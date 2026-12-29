"""A node's facts in the page's words, from one snapshot dict (Fleet.snapshot). Shared by the page and the MCP face,
so both say the same thing. No UI here, and never a raw node line (the `#` line shown is the filtered one)."""
from __future__ import annotations

import time

from .protocol import PH_TEXT, RUNAWAY_PART, RX_BAD, STOP_LIST_IFACES, fault_text, fault_words, own_stop_words, rx_text, stop_words


def fmt(v, nd=2, sign=True):
    if v is None:
        return "-"
    if abs(v) < 0.5 * 10 ** -nd:
        v = 0.0                    # never "-0.00"
    return f"{v:+.{nd}f}" if sign else f"{v:.{nd}f}"


def ago(seconds: float | None) -> str:
    if seconds is None:
        return "-"
    s = max(0, int(seconds))
    if s < 90:
        return f"{s} s ago"
    if s < 90 * 60:
        return f"{s // 60} min ago"
    return f"{s / 3600:.1f} h ago"


def clock(t: float) -> str:
    return time.strftime("%H:%M:%S", time.localtime(t))


def label(n: dict) -> str:
    return n.get("position") or n.get("name") or n["chip"].replace(":", "")[-4:]


def port_text(n: dict) -> str:
    port = n.get("port")
    if not port:
        return "-"
    name = n.get("port_name")
    out = f"{name} port ({port})" if name else f"port {port}"
    if n.get("port_mismatch"):
        out += f" - IN THE {name} PORT, not its own"
    return out


def drive_reason(n: dict) -> tuple[str, bool]:
    """The node's own word on why its wheel is armed or not (its newest `# drive:` line), shown at all times; the flag: it wants a look."""
    says = n.get("drive_says")
    if n.get("mode") == "serial":
        return "-", False
    if says is None:
        return ("nothing yet since its port was opened" if n.get("arm") or not n.get("en") else
                "not armed, and it has not said why yet"), bool(n.get("en") and not n.get("arm"))
    before = "armed now; before that: " if n.get("arm") and not says[1].startswith("armed") else ""
    return f"{before}{says[1]} ({clock(says[0])})", bool(n.get("en") and not n.get("arm"))


def facts(n: dict, wall: float) -> dict[str, tuple[str, bool]]:
    """{fact: (text, bad)} in the card's order. `bad` marks what the page shows in red."""
    out: dict[str, tuple[str, bool]] = {}
    mode = n.get("mode")
    out["mode"] = ({"ibus": "radio (ibus)", None: "-"}.get(mode, mode), False)
    out["commanding"] = (n.get("commander") or "-", False)
    if mode == "ibus":
        out["radio"] = (rx_text(n.get("rx"), n.get("rxsame")), n.get("rx") in RX_BAD)
    else:
        out["radio"] = ("not in radio mode", False)
    if mode in ("ibus", "pot"):
        drive = (f"enable {'ON' if n.get('en') else 'off'} · {'armed' if n.get('arm') else 'not armed'} · "
                 f"{PH_TEXT.get(n.get('ph'), n.get('ph') or '-')}")
    else:
        drive = "serial: no enable, no arming"
    out["drive"] = (drive, False)
    out["node says"] = drive_reason(n)
    # cap= is the limit in force: on version 7 it is 13 until a radio or pot drive arms, then the saved one. Shown only:
    # a change of it is no event.
    saved = (n.get("cfg") or {}).get("cap")
    out["duty"] = (f"{fmt(n.get('duty'), 1, False)} %  (limit in force {fmt(n.get('cap'), 0, False)}" +
                   (f", saved {saved:g})" if isinstance(saved, (int, float)) else ")"), False)
    brake = n.get("brake")
    changes = n.get("brake_changes")
    out["brake"] = (("-" if brake is None else ("ON" if brake else "off")) +
                    (f"  ({changes} times on or off since this program started)" if changes else ""), False)
    # version 10: an armed wheel still says what it last stopped for
    past = f"  (last fault stop: {fault_words(n['last_fault'])}; {n['faults']} since boot)" if n.get("last_fault") else ""
    out["fault"] = (fault_words(n.get("flt")) + past, bool(n.get("flt")))
    stops = n.get("stops")
    if stops is None:
        ls = "-"
    elif stops == 0:
        ls = "no stop since boot"
    else:
        when = ago(wall - n["stop_at"]) if n.get("stop_at") else "before this program attached"
        ls = f"{stop_words(n.get('stop'))}, {when}  ({stops} since boot)"
    out["last stop"] = (ls, False)
    boot = n.get("boot")
    out["boot"] = (f"{boot if boot is not None else '-'}  rst {n.get('rst') or '-'}  "
                   f"up {fmt((n.get('ms') or 0) / 1000, 0, False)} s", False)
    unl = n.get("unlock")
    sm = (n.get("cfg") or {}).get("speed_max")
    out["speed limit"] = (("-" if unl is None else ("UNLOCKED" if unl else "locked")) +
                          (f", top speed {sm:g} turns/s" if isinstance(sm, (int, float)) else ""), False)
    fz = (n.get("cfg") or {}).get("ibus_frozen_ms")
    out["frozen stop"] = ("not read yet" if not isinstance(fz, (int, float)) else
                          "off (0)" if fz == 0 else f"after {fz:g} ms of identical frames", frozen_stops(n))
    return out


FROZEN_MARK = "FULL STICK HELD WILL STOP THIS WHEEL (REPLY 007)"


def frozen_stops(n: dict) -> bool:
    """Mode ibus with the frozen-radio rule on: a stick held on its end stop trips it (node reply 007)."""
    fz = (n.get("cfg") or {}).get("ibus_frozen_ms")
    return n.get("mode") == "ibus" and isinstance(fz, (int, float)) and fz > 0


def hang_mark(n: dict) -> str | None:
    return f"HANG SEEN (stop code 22) at {clock(n['hang_at'])}: TELL THE NODE SIDE" if n.get("hang_at") else None


def fault_mark(n: dict) -> str | None:
    """A latched fault, for the machine's red banner: one such wheel holds the whole machine."""
    if not n.get("flt"):
        return None
    cure = ("only a restart of its chip clears it" if n["flt"] == 6 else
            "enable off and on again clears it, whoever is at the switch: note first which wheel it was")
    return (f"{label(n)}: {fault_text(n['flt'])}. The Pi moves no wheel of this robot while it shows. If the radio is driving, let go "
            f"of the stick: the other wheels do not stop by themselves. {cure[0].upper()}{cure[1:]}.")


OWN_SHOWN = 8


def own_stop_lines(nodes: list[dict]) -> list[str]:
    """The wheels' own stops since this program started, for one machine: the count per wheel, then the newest ones. Empty: none."""
    if not any(n.get("own_count") for n in nodes):
        return []
    order = {"LF": 0, "RF": 1, "LR": 2, "RR": 3}
    nodes = sorted(nodes, key=lambda n: (order.get(n.get("position") or "", 9), n["chip"]))
    head = "Wheels that stopped by themselves since this program started: " + ", ".join(
        f"{label(n)} {n.get('own_count', 0)}" + (f" ({n['own_locked']} locked)" if n.get("own_locked") else "") for n in nodes)
    all_ = sorted(((e["at"], label(n), e) for n in nodes for e in list(n.get("own_stops") or [])), key=lambda x: x[0], reverse=True)
    return [head] + [f"{clock(at)} {who}: {own_stop_words(e['code'], e['flt'])}"
                     + (f", {e['tries']} of 3 in a minute" if e["tries"] else "")
                     + (". LOCKED: enable off and on" if e["locked"] else ". Not locked: ready again at neutral and at rest")
                     for at, who, e in all_[:OWN_SHOWN]]


def start_mark(n: dict) -> str | None:
    """This start of the chip was not a plain power-on (node reply 015, item 5)."""
    if n.get("rst") in (None, "POWERON"):
        return None
    return f"{label(n)} last started with {n['rst']} (boot count {n.get('boot')}), not with a plain power-on"


def stop_list_lines(n: dict) -> list[str]:
    """The stop list kept in the chip, newest first, one short line each; speeds and push in the machine's sign."""
    if n.get("iface") not in STOP_LIST_IFACES:
        return ["this firmware keeps no stop list"]
    items = n.get("stop_list")
    if items is None:
        return ["not read yet (it is asked for when the wheel is at rest)"]
    if not items:
        return ["empty: no stop since the list began"]
    f = {"F": -1, "R": 1}.get(n.get("fwd_dir"))
    out = []
    for e in items:
        part = RUNAWAY_PART.get(e["part"])
        # code 20 and 21 keep flt= at 0 on the R line; the list carries the rule's number, which their words say already
        flt = f", {fault_words(e['flt'])}" if e["flt"] and e["code"] not in (20, 21) else ""
        when = "this start" if e["boot"] == n.get("stop_start") else f"start {e['boot']}"
        out.append(f"#{e['n']} {when}, {e['ms'] / 1000:.0f} s up: {e['why'].upper() if e['code'] == 22 else e['why']} "
                   f"(code {e['code']}{flt}{', ' + part if part else ''}) · push {fmt(e['duty'] * (f or 1), 1)} %, target "
                   f"{fmt(e['vt'] * (f or 1))}, speed {fmt(e['v'] * (f or 1))}{'' if f else ' (wire sign)'} · {e['mode']}"
                   f"{' · simulated' if e['sim'] else ''}")
    return out


def stop_list_head(n: dict) -> str:
    if n.get("stop_list") is None:
        return "stops kept in the chip"
    return (f"stops kept in the chip: last {len(n['stop_list'])} of {n.get('stop_total')}, newest first "
            f"(read {clock(n['stop_list_at'])})")


def counters(n: dict) -> str:
    age = n.get("age")
    if age is None:
        return "no line yet"
    return (f"last line {age:.1f} s ago · lines {n.get('lines', 0)} · dropped {n.get('dropped', 0)} · "
            f"other {n.get('unknown', 0)}"
            + (f" · stored, not used {n['old_lines']}" if n.get("old_lines") else "")
            + (f" · withheld {n['secret']}" if n.get("secret") else "")
            + (f" · unsupported {n['unsupported']}" if n.get("unsupported") else "")
            + (f" · got input not sent {n['echoes']}" if n.get("echoes") else "")
            + f" · fw {n.get('fw') or '-'} iface {n.get('iface') or '-'}")


def state_word(n: dict) -> str:
    """attached and fresh, stale, not attached (seen on USB, with the reason), or disconnected."""
    if not n.get("connected"):
        if n.get("attach_error"):
            return f"NOT ATTACHED: {n['attach_error']} (try {n.get('attach_tries', 0)})"
        return "DISCONNECTED"
    if n.get("stale"):
        return f"STALE (last line {n['age']:.0f} s ago)" if n.get("age") is not None else "STALE (no line yet)"
    return "live"
