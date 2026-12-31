"""Brain drive (Task 9): when the fleet program may send a node a speed, and when it must stop by itself.

Everything here is a rule, with no port and no thread: the list of chips and the limit (config/drive.json), and
`blocked()`, the one place that says why a speed may not be sent right now. NodeLink asks it before Start and again
before every single `v`; the first answer that is not None ends the drive.

It works through the node's radio handover (NODE-INTERFACE.md section 13): the node stays in radio mode, its
`ibus_auto` switch hands the speed to USB `v`, and the radio keeps its enable, its brake and its lost-link stop.
Behind all of this stands the node's own watchdog: no `v` for 1 s and it stops (code 2).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from .protocol import CHIP, RX_BAD, fault_text, rx_text
from .transmitter import RANGE_HI_US, RANGE_LO_US, sw_on_of

SEND_EVERY_S = 0.25      # a `v` this often while driving (the node stops itself after 1 s without one)
SEND_STEP = 0.02         # turns/s: during a move a change of speed this large is sent at once, not at the next `v`
BEAT_MAX_S = 1.0         # the page that started the drive must have been heard from this recently
C_MAX_S = 1.6            # a C line comes every 0.5 s: three missed is a node gone quiet
R_MAX_S = 2.6            # an R line comes at least every 2 s
NEUTRAL = 0.02           # the node takes a command under this share of (top speed x range share) as neutral
START_LIMIT_S = 30.0     # one Start drives this long at most, unless config/drive.json says otherwise (Task 10)
START_LIMIT_MAX_S = 300.0
CHAT = "chat"            # the owner of a move asked for through the MCP face: it has no page to be heard from (moves.py)
NET = "net"              # the owner of a stretch that a net steers (pilot.py): no page either, Scott's hand is on the handover switch
CONFIG_LIMIT_MAX = 3.0   # no config may ask for more: nothing above 3 turns/s has been tuned (contract section 13)


class DriveConfigError(ValueError):
    pass


class DriveRefused(RuntimeError):
    """Start was not taken, with the reason in plain words. Nothing was sent."""


@dataclass(frozen=True)
class DriveConfig:
    chips: frozenset
    limit: float             # turns/s, magnitude
    seconds: float = START_LIMIT_S     # one Start drives this long at most
    pivot: float | None = None         # turns/s in a pivot of a whole machine (Task 15); None: the same as `limit`

    def limit_for(self, chip: str, kind: str = "") -> float | None:
        """The limit for this chip, or None: it may not be driven. kind "pivot": as one wheel of a machine's pivot."""
        return None if chip.upper() not in self.chips else self.pivot if kind == "pivot" and self.pivot else self.limit


def load_config(path: str | Path) -> DriveConfig:
    """Raises DriveConfigError on anything that is not exactly right: a bad file never means a guess."""
    try:
        d = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise DriveConfigError(f"{path}: {e}") from e
    if not isinstance(d, dict):
        raise DriveConfigError(f"{path}: not an object")
    lim, chips = d.get("limit_turns_s"), d.get("chips")
    if isinstance(lim, bool) or not isinstance(lim, (int, float)) or not 0 < lim <= CONFIG_LIMIT_MAX:
        raise DriveConfigError(f"{path}: limit_turns_s must be above 0 and at most {CONFIG_LIMIT_MAX:g}")
    sec = d.get("start_limit_s", START_LIMIT_S)
    if isinstance(sec, bool) or not isinstance(sec, (int, float)) or not 1 <= sec <= START_LIMIT_MAX_S:
        raise DriveConfigError(f"{path}: start_limit_s must be 1 to {START_LIMIT_MAX_S:g} seconds")
    piv = d.get("pivot_limit_turns_s", lim)
    if isinstance(piv, bool) or not isinstance(piv, (int, float)) or not 0 < piv <= CONFIG_LIMIT_MAX:
        raise DriveConfigError(f"{path}: pivot_limit_turns_s must be above 0 and at most {CONFIG_LIMIT_MAX:g}")
    if not isinstance(chips, list) or not all(isinstance(c, str) and re.fullmatch(CHIP, c.upper()) for c in chips):
        raise DriveConfigError(f"{path}: chips must be a list of whole chip ids (AA:BB:CC:DD:EE:FF)")
    return DriveConfig(frozenset(c.upper() for c in chips), float(lim), float(sec), float(piv))


@dataclass
class Drive:
    """One running drive: made by Start, gone at the first reason to stop. Never brought back by itself."""
    target: float            # turns/s, the machine's sign (+ is forward for the machine)
    wire: float              # the same with the sign the node's `v` takes
    owner: str               # the page that started it
    stops: int               # the node's stop count at Start: any change is a stop
    restarts: int
    started: float
    last_sent: float | None = None
    replied: bool = False    # the node's reply to the first `v` has been written as an event
    move: object = None      # the machine move this is one wheel of (moves.py): it sets the target at every pass
    sent_target: float | None = None      # the target of the last `v`


def range_share(st) -> float | None:
    """The speed-range switch's share of top speed as the node applies it; None if a setting is not known yet."""
    ch = st.cfg.get("ibus_range")
    if ch == 0:
        return 1.0
    if not isinstance(ch, int) or not st.ch or not 1 <= ch <= len(st.ch):
        return None
    us = st.ch[ch - 1]
    v = st.cfg.get("range_lo") if us < RANGE_LO_US else st.cfg.get("range_mid") if us <= RANGE_HI_US else 1.0
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def switch_on(st) -> bool | None:
    """The handover switch by the last C line; None if the node has no handover channel or no channel was seen."""
    ch = st.cfg.get("ibus_auto")
    if not isinstance(ch, int) or not 1 <= ch <= 14 or not st.ch:
        return None
    return st.ch[ch - 1] > sw_on_of(st.cfg)


def not_quiet(st, now: float) -> str | None:
    """Why drive mode may not be turned on because of this node, in plain words; None if nothing speaks against it: its wheel is
    seen at rest and its handover switch is seen off. A node outside radio mode has no handover."""
    if not st.connected:
        return None                         # nothing can be sent to it; when it comes back, handover_at_attach watches
    if st.r_at is None or now - st.r_at > R_MAX_S:
        return "the node is quiet: no recent status line"
    if st.iface_ok is not True or st.chip_mismatch:
        return "the node's identity is not confirmed"
    if not st.at_rest(now):
        return "the wheel is not at rest"
    if st.mode != "ibus" or st.cfg.get("ibus_auto") == 0:
        return None
    if st.src == "usb" or switch_on(st) or st.handover_at_attach:
        return "the handover switch is on: switch it off first"
    if st.c_at is None or now - st.c_at > C_MAX_S or switch_on(st) is None or st.rx is None or st.rx in RX_BAD:
        return "the handover switch can not be read: is the transmitter on?"
    return None


def blocked(st, now: float, target: float | None = None) -> str | None:
    """Why this node may not be sent a speed right now, in plain words; None if it may.
    From the node's own lines only. `target`: turns/s, also checked against the node's neutral band."""
    if not st.connected:
        return "the node is not attached"
    if st.r_at is None or now - st.r_at > R_MAX_S:
        return "the node is quiet: no recent status line"
    if st.iface_ok is not True or st.chip_mismatch:
        return "the node's identity is not confirmed"
    if st.setup_mode:
        return "the node is in setup mode"
    if st.mode != "ibus":
        return f"the node is in mode {st.mode}, not radio (ibus)"
    if st.flt:
        return fault_text(st.flt)
    if st.out != "pwm-ok":
        return f"the speed output says {st.out}"
    auto = st.cfg.get("ibus_auto")
    if auto == 0:
        return "the node has no handover channel set (ibus_auto 0)"
    if not isinstance(auto, int):
        return "the node's handover channel is not known yet"
    if st.c_at is None or now - st.c_at > C_MAX_S:
        return "the node is quiet: no recent channel line"
    for rx in (st.rx, st.c_rx):
        if rx is None or rx in RX_BAD:
            return f"radio link: {rx_text(rx, None)}"
    if st.handover_at_attach:
        return "the handover switch was already on when the node attached: switch it off first"
    if not switch_on(st):
        return "the handover switch is off: the radio sticks have the wheel"
    if st.src != "usb":
        return "the node still says the radio sticks have the wheel"
    if not st.en:
        return "the enable switch is off"
    if st.ph == "brake-held":
        return "the brake is held"
    if not st.arm:
        return "the node is not armed yet"
    if st.machine_factor() is None:
        return "the node's forward direction is not known yet"
    if target is not None:
        share, top = range_share(st), st.cfg.get("speed_max")
        if share is None or isinstance(top, bool) or not isinstance(top, (int, float)):
            return "the node's speed range is not known yet"
        band = NEUTRAL * top * share
        if abs(target) <= band * 1.05:
            return (f"with the speed-range switch where it is, the node takes anything under {band:.2f} turns/s "
                    f"as neutral")
    return None
