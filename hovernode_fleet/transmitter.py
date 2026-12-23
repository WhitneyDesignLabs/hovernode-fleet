"""The transmitter, as the nodes see it: one panel per machine from the nodes' `C` lines (contract section 13).

One receiver feeds every node of a machine, so the nodes should agree. When they do not (one says `lost`, or its
channels differ), the panel says which node: that is the first thing to look at.

Pure functions over the fleet's snapshot dicts, so the page and the tests share them.
"""
from __future__ import annotations

SW_ON_US = 1700          # ibus_sw_on_us default (contract section 4), used until a node has said its own
RANGE_LO_US, RANGE_HI_US = 1250, 1750   # src/ibus.h ibusRangePos: < 1250 low, <= 1750 middle, else high
STICK_TOL_US = 25        # two nodes' C lines are up to 500 ms apart: a moving stick may differ by this much
DISAGREE_HOLD_S = 2.0    # a difference must last this long before the page shows it

ROLES = (("ibus_thr", "throttle"), ("ibus_steer", "steering"), ("ibus_enable", "enable"),
         ("ibus_range", "speed range"), ("ibus_auto", "manual / brain"), ("ibus_brake", "brake"))


def sw_on_of(cfg: dict) -> int:
    """The level above which a node counts a switch as on: its own `ibus_sw_on_us`, else the default."""
    v = cfg.get("ibus_sw_on_us")
    return v if isinstance(v, int) and 1100 <= v <= 1900 else SW_ON_US


def sw_on(n: dict) -> int:
    return sw_on_of(n.get("cfg", {}))


def label(n: dict) -> str:
    return n.get("position") or n.get("name") or n["chip"].replace(":", "")[-4:]


def roles_of(n: dict) -> dict[int, str]:
    """{channel number: role} from one node's channel settings (0 = none)."""
    out = {}
    for key, role in ROLES:
        ch = n.get("cfg", {}).get(key)
        if isinstance(ch, int) and 1 <= ch <= 14:
            out[ch] = role
    return out


def describe(role: str | None, us: int, n: dict) -> str:
    """One channel's value in words, using the node's own settings where it has them."""
    if us == 0:
        return "no frame yet"
    if role in ("throttle", "steering"):
        share = (us - 1500) / 500
        return f"{share:+.2f}"
    if role == "enable":
        return "ON" if us > sw_on(n) else "off"
    if role == "brake":
        return "ON" if us > sw_on(n) else "off"
    if role == "manual / brain":
        return "BRAIN (USB v)" if us > sw_on(n) else "manual (sticks)"
    if role == "speed range":
        cfg = n.get("cfg", {})
        if us < RANGE_LO_US:
            return f"low ({cfg.get('range_lo', '?')} of top speed)"
        if us <= RANGE_HI_US:
            return f"middle ({cfg.get('range_mid', '?')} of top speed)"
        return "high (all of top speed)"
    return ""


def signal_text(us: int) -> str:
    """Channel 14 on the FS-A8S: signal strength, 1000 = none, 2000 = full. For display only."""
    if us == 0:
        return "-"
    return f"{max(0, min(100, (us - 1000) / 10)):.0f} %"


def panel(nodes: list[dict]) -> dict:
    """The transmitter panel from the radio-mode nodes of one machine whose C line is fresh.

    Returns {"sources": [labels], "silent": [labels of radio-mode nodes with no fresh C line], "rx": {label: word},
    "channels": [{"ch", "role", "us", "text"}], "signal": text, "disagree": [(key, text)]}.
    """
    radio = [n for n in nodes if n.get("connected") and n.get("mode") == "ibus"]
    fresh = [n for n in radio if n.get("c_fresh") and n.get("ch")]
    out = {"sources": [label(n) for n in fresh], "silent": [label(n) for n in radio if n not in fresh],
           "rx": {label(n): n.get("c_rx") for n in fresh}, "channels": [], "signal": "-", "disagree": [],
           "sw_on": {label(n): sw_on(n) for n in fresh},
           "sw_on_read": all(isinstance(n.get("cfg", {}).get("ibus_sw_on_us"), int) for n in fresh)}
    if not fresh:
        return out
    ref = fresh[0]
    roles = roles_of(ref)
    for i in range(14):
        ch = i + 1
        us = ref["ch"][i]
        role = roles.get(ch)
        text = describe(role, us, ref) if role else ""
        if ch == 14:
            role, text = "signal", signal_text(us)
            out["signal"] = text
        out["channels"].append({"ch": ch, "role": role, "us": us, "text": text})

    # Where the nodes disagree: the link word, the channel values, or which channel does what.
    words = {label(n): n.get("c_rx") for n in fresh}
    if len(set(words.values())) > 1:
        odd = [k for k, w in words.items() if w in ("lost", "frozen", "none")] or \
              [k for k, w in words.items() if w != words[label(ref)]]
        out["disagree"].append(("rx", "link differs: " + ", ".join(f"{k} says {words[k]}" for k in odd) +
                                f" (others {', '.join(sorted({w for k, w in words.items() if k not in odd}))})"))
    for n in fresh[1:]:
        for i, (a, b) in enumerate(zip(ref["ch"], n["ch"])):
            if abs(a - b) > STICK_TOL_US:
                out["disagree"].append((f"ch{i + 1}:{n['chip']}",
                                        f"{label(n)} reads ch {i + 1} = {b} us, {label(ref)} reads {a} us"))
        if sw_on(n) != sw_on(ref):
            out["disagree"].append((f"swon:{n['chip']}",
                                    f"{label(n)} counts a switch as on above {sw_on(n)} us, "
                                    f"{label(ref)} above {sw_on(ref)} us"))
        if roles_of(n) != roles:
            out["disagree"].append((f"roles:{n['chip']}",
                                    f"{label(n)} has other channel settings than {label(ref)}: "
                                    f"{_roles_text(roles_of(n))} vs {_roles_text(roles)}"))
    return out


def _roles_text(r: dict[int, str]) -> str:
    return ", ".join(f"{role} {ch}" for ch, role in sorted(r.items())) or "none"


class Persist:
    """Shows a disagreement only once it has lasted DISAGREE_HOLD_S (C lines of two nodes are not taken at the
    same moment, so a moving stick can differ for one line)."""

    def __init__(self, hold_s: float = DISAGREE_HOLD_S):
        self.hold_s = hold_s
        self.since: dict[str, float] = {}

    def filter(self, disagree: list[tuple[str, str]], now: float) -> list[str]:
        keys = {k for k, _ in disagree}
        for k in list(self.since):
            if k not in keys:
                del self.since[k]
        out = []
        for k, text in disagree:
            t0 = self.since.setdefault(k, now)
            if now - t0 >= self.hold_s:
                out.append(text)
        return out
