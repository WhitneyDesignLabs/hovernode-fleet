"""Task 5 Part F: the page showing a driven machine with no radio harness. A bench script, not fleet code.

The contract (section 10) lets a chip feed itself radio frames: `sim on`, `cfg set mode ibus`, `inject ibus good`, and
`inject ch <n> <us>` for each channel. Nothing is saved; `restore` puts every chip back to serial mode, sim off.
These are not motion commands (no v, p, pos, wig, rev, stopcmp, brakerev, brakep, k), and nothing is wired to the
skid4 chips: with `sim on` the real speed output is held at 0.

  setup     (service stopped) each chip: id (must be iface 5, machine skid4, serial mode), sim on, cfg set mode
            ibus, every channel at neutral with enable off, signal full, inject ibus good. Prints every reply.
  feed      (service running) keeps one unused channel (10) changing every 0.4 s on every chip, so the frozen-radio
            rule stays quiet, and applies the pose written in POSE_FILE when it changes. The port is opened a second
            time, write-only, with no termios or DTR/RTS change, beside the service's own open; nothing is read here.
  restore   (service stopped) each chip: inject off, cfg set mode serial, sim off, then s and id to confirm serial
            mode, loop off, duty 0, sim 0. Prints every reply.

Poses (sticks and switches, us): off (enable off, sticks neutral), arm (enable on, neutral), forward, turn, spin.
Channels as the skid4 chips have them (defaults): steering 1, throttle 2, enable 5. Channel 14 = 2000 (full signal).
"""
from __future__ import annotations

import glob
import os
import re
import sys
import time

POSE_FILE = "/tmp/task05_pose"
# The four skid4 chips (ids from the node repo's 2026-12-20_t91_chip_S3-0*.txt). S3-02 is never touched here.
CHIPS = {"D4:05:92:48:BD:30": "S3-01 LF", "D4:05:92:4B:5C:74": "S3-03 RF", "D4:05:92:41:96:54": "S3-04 LR",
         "D4:05:92:40:13:CC": "S3-05 RR"}
POSES = {                  # (steering ch1, throttle ch2, enable ch5)
    "off": (1500, 1500, 1000),
    "arm": (1500, 1500, 2000),
    "forward": (1500, 1750, 2000),
    "turn": (1650, 1700, 2000),     # forward, turning right: left side faster
    "spin": (1800, 1500, 2000),     # spin right on the spot: left forward, right back
}
NEUTRAL = {n: 1500 for n in range(1, 15)}
NEUTRAL.update({3: 1000, 5: 1000, 6: 1000, 14: 2000})   # ch3 low, enable off, handover off, signal full
SECRET = re.compile(r"password|wifi_pass|psk|WPA", re.I)


def ports() -> dict[str, str]:
    """by-id path per chip id, for every Espressif USB serial on this machine."""
    out = {}
    for p in sorted(glob.glob("/dev/serial/by-id/usb-Espressif_USB_JTAG_serial_debug_unit_*-if00")):
        chip = p.split("unit_")[1].rsplit("-if00", 1)[0]
        out[chip] = p
    return out


def show(line: str) -> str:
    return "(withheld: may carry the setup password)" if SECRET.search(line) else line


def converse(path: str, lines: list[str], settle=0.4) -> list[str]:
    """Plain open (the Linux rule: never write DTR or RTS), send each line, collect replies, close."""
    import serial
    s = serial.Serial(path, 115200, timeout=0.05)
    try:
        buf = b""
        t_end = time.time() + 0.5
        while time.time() < t_end:            # throw away everything up to the first line end, and old lines
            buf += s.read(4096)
        got = []
        for ln in lines:
            s.write((ln + "\n").encode())
            got.append(f">> {ln}")
            t_end = time.time() + settle
            buf = b""
            while time.time() < t_end:
                buf += s.read(4096)
            for raw in buf.decode("utf-8", "replace").splitlines():
                raw = raw.rstrip("\r")
                if raw.startswith("#"):
                    got.append("   " + show(raw))
        return got
    finally:
        s.close()


def setup():
    found = ports()
    for chip, path in found.items():
        label = CHIPS.get(chip)
        print(f"== {chip} {label or '(not a skid4 chip: skipped)'}")
        if not label:
            continue
        idl = [x for x in converse(path, ["id"]) if x.strip().startswith("# id")]
        print("  ", idl[0] if idl else "no id reply")
        if not idl or "iface=5" not in idl[0] or 'machine="skid4"' not in idl[0] or "mode=serial" not in idl[0]:
            print("   STOP: not iface 5, skid4, serial mode as expected: nothing sent")
            continue
        for x in converse(path, [f"cfg get {k}" for k in ("ibus_thr", "ibus_steer", "ibus_enable", "ibus_range",
                                                            "ibus_auto", "ibus_brake", "ibus_frozen_ms")], settle=0.2):
            print("  ", x)
        cmds = ["sim on", "cfg set mode ibus"] + [f"inject ch {n} {us}" for n, us in sorted(NEUTRAL.items())] + \
               ["inject ibus good"]
        for x in converse(path, cmds, settle=0.15):
            print("  ", x)


def restore():
    for chip, path in ports().items():
        label = CHIPS.get(chip)
        print(f"== {chip} {label or '(not a skid4 chip: skipped)'}")
        if not label:
            continue
        for x in converse(path, ["inject off", "cfg set mode serial", "sim off", "s", "id"], settle=0.4):
            print("  ", x)


def feed():
    fds = {}
    for chip, path in ports().items():
        if chip in CHIPS:
            # Write-only, no controlling tty, no termios change: the service keeps its own open and reads everything.
            fds[chip] = os.open(path, os.O_WRONLY | os.O_NOCTTY | os.O_NONBLOCK)
    print(f"feeding {len(fds)} chips: " + ", ".join(CHIPS[c] for c in fds), flush=True)
    pose, flip = None, 0
    try:
        while True:
            try:
                want = open(POSE_FILE).read().strip()
            except OSError:
                want = "off"
            lines = []
            if want in POSES and want != pose:
                st, th, en = POSES[want]
                lines += [f"inject ch 1 {st}", f"inject ch 2 {th}", f"inject ch 5 {en}"]
                print(time.strftime("%H:%M:%S"), "pose", want, (st, th, en), flush=True)
                pose = want
            flip ^= 1
            lines.append(f"inject ch 10 {1500 + 10 * flip}")
            for chip, fd in fds.items():
                for ln in lines:
                    os.write(fd, (ln + "\n").encode())
            time.sleep(0.4)
    except KeyboardInterrupt:
        pass
    finally:
        for fd in fds.values():
            os.close(fd)


if __name__ == "__main__":
    {"setup": setup, "restore": restore, "feed": feed}[sys.argv[1]]()
