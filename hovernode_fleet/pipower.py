"""Shut down or restart the Pi, from the page only (Task 9 B2): never on the MCP face, never by the program itself.

The Pi of skid4 runs from the front pack (since 27 Dec 2026), so "battery plugs out first" can not be the rule any more. The rule in
force: enable off and handover off, and the packs may be in. The page says so and asks first; what the program can see (a wheel
turning, a brain drive running) refuses it here."""
from __future__ import annotations

import logging
import subprocess
from pathlib import Path

log = logging.getLogger("hovernode_fleet")

WARNING = "On the transmitter first: enable OFF and handover OFF. The packs stay in: between tests, over a restart, and until the Pi is down."
STEPS = {"shut down": ("Shut the Pi down here and wait until its green light has stopped blinking.", "Then the REAR pack out.",
                       "Then the FRONT pack out: the Pi and the receiver run from it."),
         "restart": ("The packs stay in. The page comes back by itself in a minute or two, with drive mode off.",)}
AGAIN = "Power in again: front pack first (the Pi starts with it), then the rear pack."
COMMANDS = {"shut down": ("sudo", "-n", "systemctl", "poweroff"), "restart": ("sudo", "-n", "systemctl", "reboot")}
STILL_TPS = 0.02
MODEL = Path("/proc/device-tree/model")


class PowerRefused(RuntimeError):
    pass


def uptime_s(path: Path = Path("/proc/uptime")) -> float | None:
    """How long the Pi has been up; None where that is not known."""
    try:
        return float(path.read_text(encoding="ascii").split()[0])
    except (OSError, ValueError, IndexError):
        return None


def uptime_words(seconds: float) -> str:
    """The packs stay in between tests (Scott, 29 Dec 2026), and the Pi draws on the front one all that time, driving or not."""
    m = int(seconds // 60)
    long = f"{m // 1440} d {m % 1440 // 60} h" if m >= 1440 else f"{m // 60} h {m % 60:02d} min" if m >= 60 else f"{m} min"
    return f"The Pi has been up on the packs for {long}, and draws on the front pack all the time, driving or not"


def on_a_pi(model: Path = MODEL) -> bool:
    try:
        return model.read_bytes().startswith(b"Raspberry Pi")
    except OSError:
        return False


def why_not(nodes: list[dict]) -> str | None:
    """What the program can see that speaks against it, from Fleet.snapshot(); None if nothing does."""
    for n in nodes:
        who = n.get("position") or n.get("name") or n["chip"]
        if (n.get("drive") or {}).get("target") is not None:
            return f"the brain is driving {who}: stop it first"
        sp = (n.get("speed") or {}).get("machine")
        if n.get("connected") and not n.get("stale") and sp is not None and abs(sp) >= STILL_TPS:
            return f"the wheel of {who} is turning: let it stop, then enable off and handover off"
    return None


def request(fleet, action: str, run=subprocess.run) -> None:
    """Shut down or restart the Pi cleanly (systemd stops this program first). Raises PowerRefused."""
    cmd = COMMANDS[action]
    if fleet.read_only:
        raise PowerRefused("the program was started with --read-only")
    why = why_not(fleet.snapshot())
    if why:
        raise PowerRefused(why)
    fleet.event("the Pi", f"{action} asked for on the page")
    try:
        r = run(cmd, capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired) as e:
        fleet.event("the Pi", f"{action} did not start: {type(e).__name__}")
        raise PowerRefused(f"the command did not run: {type(e).__name__}") from e
    if r.returncode:
        said = (r.stderr or "").strip()[:120]
        fleet.event("the Pi", f"{action} did not start: {said or 'exit ' + str(r.returncode)}")
        raise PowerRefused(f"Linux refused: {said or 'exit ' + str(r.returncode)}")
