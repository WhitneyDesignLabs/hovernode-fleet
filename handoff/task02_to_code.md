# Task 2: first contact. S3-02 on the Pi: the port-opening rule on Linux and one `id` exchange

Written by chat 2026-12-17 17:15 Phoenix. Read `STATE.md` first (standing rules), then sections 2, 5 and 8 of
`..\CNC-fusion-bridge\projects\hoverboard-node\NODE-INTERFACE.md`. Look at how the node side opens ports in
`..\CNC-fusion-bridge\projects\hoverboard-node\firmware\node-fw-v2\tools\node_serial.py`. Read only; change
nothing in that repo.

Bench task, USB only. **The battery is unplugged from the breadboard node from start to finish. No motion
command and no `k` is sent in this task.** The only lines this task may send to the node are `id`, `s`,
`cfg get cpr` and `cfg get name`. Every line ends in a single LF. Never send an empty line: it is a stop
command, and a habit worth having from the first script.

What we want to learn: does a Raspberry Pi reset the chip when it opens or closes the port, and does the
node-side rule (DTR and RTS low, set before the open) prevent it on Linux as it does on Windows? The contract
lists this as not confirmed.

## Setup
1. On the Pi: `vcgencmd get_throttled` (write it down), then `sudo apt install -y python3-serial`. That one
   package only. No pip, no virtual environment, nothing else.
2. Check what on the Pi might open a new serial port by itself: ModemManager, brltty, a serial getty. Report
   what is installed and running. Change nothing without asking.
3. Chime. Ask Scott to confirm **in words** that the battery is unplugged from the breadboard node. Wait.
4. Chime. Ask him to move S3-02's USB cable from the PC to a USB port on the Pi. Wait for "done".
5. On the Pi: `lsusb` must show `303a:1001`; `/dev/serial/by-id/` must show one entry whose serial number is
   `D4:05:92:40:EF:FC`. Use that by-id path from here on, never `ttyACM0`. If the serial number is any other,
   stop and say so. Read `vcgencmd get_throttled` again.

## Part A: listen only, the node-side rule (DTR and RTS low before the open)
Write `tools/task02_port_check.py` in this repo (a bench script, not fleet code), copy it to the Pi and run it
there. Repeat five times: open as in section 8 of the contract, read for 6 s, close, wait 2 s.
- From the `R` lines record `boot=` and `ms=` each time. Pass = `boot=` the same in all five and `ms=` rising
  by the real elapsed time (no restart from 0). Also note if any boot line (`# BOOT ...`) appears.
- Count the lines read and the ones that do not match their full pattern.

## Part B: one exchange
With the port open by the same rule: send `id`. Parse the reply against the whole pattern of section 2 (fixed
field order, quoted text fields). Pass = chip `D4:05:92:40:EF:FC`, `fw=v2.8-t82`, `iface=2`. Then `s`,
`cfg get cpr`, `cfg get name`. Show the raw lines in the report. These are the first v2.8 `id`, `s` and `R`
lines from a real board on Linux; the node side will want them, so keep them exact.
Measure the time from sending `id` to the full reply line, over 20 tries, 1 s apart: median and worst.

## Part C: the control. What Linux does without the rule
Only after A and B. Open the port the plain way (`serial.Serial(path, 115200)`, nothing set beforehand), read
6 s, close. Then open by the rule again and read `boot=`. Do it three times.
- Did `boot=` change? At the open or at the close (a `# BOOT` line seen while open means at the open)?
- If the node goes silent afterwards (it may have landed in its bootloader), do not try to fix it by toggling
  lines: chime and ask Scott to unplug and replug its USB cable at the Pi, then confirm with `id`.
If the plain open does reset the chip, also try once whether `stty -F <path> -hupcl` beforehand changes that,
and report. Do not go further than that; this is a finding for chat, not something to solve here.

## Leave it as you found it
Nothing saved on the node (no `cfg set`, no `cfg save`, no `sim`). At the end confirm with `s` that it is in
serial mode, loop off, duty 0, and with `id` that it answers. Leave S3-02 plugged into the Pi. Last
`vcgencmd get_throttled`.

## Report: `handoff/task02_from_code.md`, short summary to Scott
- A table for A and C: try, how opened, `boot=` before and after, reset yes/no, when.
- The raw `id`, `s` and two `R` lines. The `id` round-trip times.
- Torn or unmatched lines: how many of how many, with one example if any.
- What on the Pi could grab a serial port, and the three `get_throttled` readings.
- One paragraph: the rule a fleet program on Linux must follow to open and close a node's port safely, as far
  as this task shows.
- Anything you would question here.
Keep the session log in `logs/2026-12-17_task02.log`. Update `STATE.md` (S3-02 is on the Pi; next task 3).
Commit and push.
