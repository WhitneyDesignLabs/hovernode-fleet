#!/usr/bin/env python3
"""Task 3 Part E bench script (not fleet code): put S3-02 on its simulated wheel in radio mode, and back.

Run on the Pi with the fleet program stopped, battery out. Nothing is saved on the node (no `cfg save`).
These are not motion commands: `sim on` swaps the motor for a model (the real speed output stays at 0), and
`cfg set mode ibus` hands the wheel to the radio.

    python3 task03_radio_bench.py setup     # sim on, cfg set mode ibus
    python3 task03_radio_bench.py restore   # cfg set mode serial, sim off, s
"""
import re
import sys
import time

import serial

PORT = "/dev/serial/by-id/usb-Espressif_USB_JTAG_serial_debug_unit_D4:05:92:40:EF:FC-if00"
STEPS = {
    "setup": ["sim on", "cfg set mode ibus"],
    "restore": ["cfg set mode serial", "sim off", "s"],
}
ALLOWED = {"sim on", "sim off", "cfg set mode ibus", "cfg set mode serial", "s"}


def safe(line):
    return "[line withheld: may hold the setup password]" if re.search(r"pass|psk|WPA2", line, re.I) else line


def main():
    steps = STEPS[sys.argv[1]]
    s = serial.Serial(PORT, 115200, timeout=0.05)   # Linux: plain open; DTR and RTS never written
    buf, synced, t_end = b"", False, time.monotonic() + 0.5
    while time.monotonic() < t_end:                  # let the first partial line pass
        buf += s.read(s.in_waiting or 1)
    if b"\n" in buf:
        buf = buf.split(b"\n", 1)[1]
    for cmd in steps:
        assert cmd in ALLOWED and cmd.strip() == cmd and cmd
        s.write((cmd + "\n").encode())
        print(f">> {cmd}", flush=True)
        t_end = time.monotonic() + 1.0
        while time.monotonic() < t_end:
            buf += s.read(s.in_waiting or 1)
            while b"\n" in buf:
                raw, buf = buf.split(b"\n", 1)
                line = raw.decode("utf-8", "replace").rstrip("\r")
                if line and not line.startswith(("R ", "L ")):
                    print("<  " + safe(line), flush=True)
    s.close()


if __name__ == "__main__":
    main()
