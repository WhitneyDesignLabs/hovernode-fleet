"""Shut down or restart the Pi, from the page only (Task 9 B2): never on the MCP face, never by the program itself.

Shutting the Pi down or restarting it cuts the power of every chip on its USB, and a wheel whose battery is in can kick
(requests-to-node/006). The program cannot know whether a battery is in, so the page asks with WARNING first; what the
program can see (a wheel turning, a brain drive running) refuses it here."""
from __future__ import annotations

import logging
import subprocess
from pathlib import Path

log = logging.getLogger("hovernode_fleet")

WARNING = ("Battery plugs out first. A Pi shut-down or restart cuts power to every chip on its USB, and a wheel can "
           "kick.")
COMMANDS = {"shut down": ("sudo", "-n", "systemctl", "poweroff"), "restart": ("sudo", "-n", "systemctl", "reboot")}
STILL_TPS = 0.02
MODEL = Path("/proc/device-tree/model")


class PowerRefused(RuntimeError):
    pass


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
            return f"the wheel of {who} is turning, so its battery is in: battery plug out first"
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
