"""The sensor board on this PC's USB: put its program on, and watch what it reads. Not for the robot's Pi.
    python sensors/sonar6/bench.py flash        compiles sonar6.ino and writes it to the one spare chip that is plugged in
    python sensors/sonar6/bench.py look [seconds]      the six distances, live; at the end how often each sensor answered
    python sensors/sonar6/bench.py measure [seconds]   front left only: mean, middle, lowest, highest, spread, how many were 0 or -1
It refuses a chip that belongs to a wheel (config/drive.json), a chip that talks like a node, and more than one chip at once.
The board must not be on the Pi's 5 V pin while it is on USB.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

import serial
from serial.tools import list_ports

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from hovernode_fleet.sonar import NAMES, mm_words, parse_line  # noqa: E402

CLI = Path(os.environ.get("ARDUINO_CLI", r"C:\Program Files\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe"))
FQBN = "esp32:esp32:esp32s3:USBMode=hwcdc,CDCOnBoot=cdc"
NODE_WORDS = ("R ms=", "C ms=", "# id chip=", "# drive:", "# input mode")


def the_chip(ports=None):
    """The one ESP32-S3 on USB. Raises SystemExit with the reason if it is not surely the sensor board's."""
    found = [p for p in (list_ports.comports() if ports is None else ports) if p.vid == 0x303A]
    if len(found) != 1:
        raise SystemExit(f"{len(found)} ESP32 chips are plugged in: plug in the sensor board and nothing else")
    wheels = {c.upper() for c in json.loads((ROOT / "config" / "drive.json").read_text(encoding="utf-8"))["chips"]}
    if (found[0].serial_number or "").upper() in wheels:
        raise SystemExit(f"{found[0].serial_number} is a WHEEL's chip: not touched")
    return found[0]


def opened(port):
    s = serial.Serial()
    s.port, s.baudrate, s.timeout = port, 115200, 0.2
    s.dtr = s.rts = False                    # as for the nodes: raised lines would restart the chip
    s.open()
    return s


def talks_like_a_node(port, seconds=3.0):
    """Listens only. A blank chip restarts every second or two and drops off USB each time: so the port is opened again, not given up."""
    t_end, text = time.monotonic() + seconds, ""
    while time.monotonic() < t_end:
        try:
            with opened(port) as s:
                while time.monotonic() < t_end:
                    text += s.read(4096).decode("ascii", "replace")
        except (serial.SerialException, OSError):
            time.sleep(0.05)
    if "invalid header: 0xffffffff" in text:
        print("it is blank: no program on it yet")
    return any(w in text for w in NODE_WORDS)


def flash():
    chip = the_chip()
    print(f"chip {chip.serial_number} on {chip.device}")
    if talks_like_a_node(chip.device):
        raise SystemExit("it talks like a wheel's node: not touched")
    build = Path(tempfile.gettempdir()) / "sonar6-build"
    for step in (["compile", "--fqbn", FQBN, "--build-path", str(build), str(HERE)],
                 ["upload", "--fqbn", FQBN, "--input-dir", str(build), "-p", chip.device, str(HERE)]):
        print(step[0], "...", flush=True)
        r = subprocess.run([str(CLI), *step], capture_output=True, text=True, errors="replace")
        if r.returncode:
            raise SystemExit(f"{step[0]} failed:\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}")
    print("written. Now: python sensors/sonar6/bench.py look")


def look(seconds):
    chip = the_chip()
    said, n, bad, lost, was = [Counter() for _ in NAMES], 0, 0, 0, None
    with opened(chip.device) as s:
        t_end, buf, shown = time.monotonic() + seconds, b"", 0.0
        while time.monotonic() < t_end:
            buf += s.read(s.in_waiting or 1)
            *whole, buf = buf.split(b"\n")
            for raw in whole:
                text = raw.decode("ascii", "replace").strip()
                got = parse_line(text)
                if got is None:
                    if text.startswith("#"):
                        print(text)
                    else:
                        bad += 1
                    continue
                n, lost, was = n + 1, lost + (got[0] - was - 1 if was is not None and got[0] > was else 0), got[0]
                for c, v in zip(said, got[1]):
                    c["no answer" if v == -1 else "nothing" if v == 0 else "a distance"] += 1
                if time.monotonic() - shown > 0.5:
                    shown = time.monotonic()
                    print(" | ".join(f"{name} {mm_words(v):>9}" for name, v in zip(NAMES, got[1])), flush=True)
    print(f"{n} lines in {seconds:g} s, {lost} missing, {bad} not readable (the first may be cut)")
    for name, c in zip(NAMES, said):
        print(f"  {name}: " + ", ".join(f"{k} {v}" for k, v in c.most_common()))


def measure(seconds, which=0):
    got, chip = [], the_chip()
    with opened(chip.device) as s:
        s.reset_input_buffer()
        t_end, buf = time.monotonic() + seconds, b""
        while time.monotonic() < t_end:
            buf += s.read(s.in_waiting or 1)
            *whole, buf = buf.split(b"\n")
            got += [r[1][which] for r in (parse_line(w.decode("ascii", "replace").strip()) for w in whole) if r]
    real = sorted(v for v in got if v > 0)
    print(f"{NAMES[which]}, {seconds:g} s: {len(got)} readings, {got.count(0)} times nothing, {got.count(-1)} times no answer")
    if real:
        mean = sum(real) / len(real)
        near = sum(abs(v - real[len(real) // 2]) <= 20 for v in real)
        print(f"  mean {mean:.0f} mm, middle {real[len(real) // 2]}, lowest {real[0]}, highest {real[-1]}; {near} of {len(real)} within 2 cm of the middle")
    print("  " + " ".join(map(str, got)))


if __name__ == "__main__":
    if sys.argv[1:2] == ["flash"]:
        flash()
    elif sys.argv[1:2] == ["look"]:
        look(float(sys.argv[2]) if len(sys.argv) > 2 else 60)
    elif sys.argv[1:2] == ["measure"]:
        measure(float(sys.argv[2]) if len(sys.argv) > 2 else 5)
    else:
        raise SystemExit(__doc__)
