# Task 9: the brain drives one real wheel, through the radio's handover switch (bench only)

Written by chat 2026-12-22 17:30 Phoenix. Read `STATE.md` (the last two sections) and, in the node repo,
`NODE-INTERFACE.md` section 13 "Radio-to-USB handover (`ibus_auto`)" with the note under version 4, and
`replies-to-fleet/reply-006.md` and `reply-007.md`.

Scott's yes for this, 22 Dec: bench only, wheel off the ground, the radio keeping the final say. This is the
first time the fleet program sends a speed. **Part A is tonight and is kept small on purpose. Part B needs no
bench and can follow tonight or tomorrow.** Firmware is frozen; nothing here changes a node or saves on a chip.

## The power rule (from reply 006; in force for every step)
1. Battery plug OUT before any chip is plugged in, unplugged, reset or flashed, and before the Pi or the fleet
   service is started, restarted or shut down. Batteries go in last and come out first.
2. With a battery in: wheels off the ground, nobody on the machine, nothing in the wheels.
3. You do not restart the Pi, cut its USB power, restart the service or reset a chip while a battery may be
   in. Ask Scott "is the battery out?" and wait for his yes first. Chime whenever you start waiting on him.
   No timed waits. One instruction at a time.

## The bench as it stands
Chassis 01 upside down on its crate. The breadboard node (chip `D4:05:92:40:EF:FC`, "EFFC", v2.12b-t91,
`unlock=1`, `speed_max` 16, mode ibus saved, `ibus_frozen_ms` 0 saved) drives the left-rear wheel and is in
the Pi's LR port on the rose cable. The bench LR chip is unplugged; LF, RF and RR bench chips (no motors) are
in their ports. FS-A8S receiver on EFFC. At 17:11 Scott drove the wheel from the transmitter and the page
showed 0.42 turns/s against a target of 0.45.

## Part A: brain drive, the smallest safe version

### A1. What may be sent
Extend the closed list in `protocol.py`, behind a new switch that is off by default (`--drive`, and off in
`--read-only`):
- `v <number>`: turns per second, three decimals, magnitude at most the program's own limit (below).
- `x`: stop. Always allowed when drive is on.
Nothing else is added. No `k` (a repeated `v` feeds the node's 1 s watchdog), no duty, no position, no `cfg`.
The MCP face gets **no** drive tool and no route that can send `v`: it stays read-only plus Identify.

### A2. Which chips, and how fast
`config/drive.json`: a list of chip ids that may be driven, and a limit in turns/s. Tonight: `EFFC` only,
limit **0.50**. A chip not on the list cannot be sent `v` by any path, and a test proves it. The four skid4
chips are not on the list.

### A3. When the program sends, and when it stops by itself
One sender per node, in the fleet core, not in the page:
- It sends only while ALL of these are true, read from the node's own lines: live (not stale), mode ibus,
  `src=usb` or the handover channel reading on, enable on, no fault, `out=pwm-ok`.
- While driving it sends `v <target>` every 250 ms.
- It stops sending and sends one `x` when: the operator stops; the page that started it disconnects or its
  browser tab closes (a dead-man: no page, no drive); the node goes stale; any stop is reported; `src` goes
  back to `radio`; a fault appears. After any of these it does not start again by itself.
- It never sends `v` to a node whose handover switch is off. The node would refuse it; we do not rely on that.
- Every start, stop and reason is an event in the node's event record, with the target.

### A4. The page
On a node's card, only when drive is on and the chip is on the list: a "Brain drive" panel.
- Says in plain words who has the wheel now: "the radio sticks" or "the Pi (handover switch on)".
- A target box or slider, minus the limit to plus the limit, starting at 0. A Start button that is greyed out
  until the handover switch is on and the node is enabled. A large Stop button. The speed the node reports
  and the target it reports (`vt=`), so a hold by the speed-range switch is visible.
- A fixed line: "The transmitter always wins: enable switch off, or the handover switch off, stops the Pi."

### A5. One hazard to close before the bench
At first open Linux can echo a chip's own text back to it (request 005). A piece of the node's own line
beginning `v1.6 serial commands` or `v2.12b-t91` would be read as a speed command. Today that is refused, but
with the handover switch ON it could be accepted. So:
- The page shows a red warning on any node that attaches with its handover channel reading on.
- Bench rule, in your instructions to Scott: handover switch OFF before any plug-in or restart.
- Add this case to `requests-to-node/005-...md` under a dated heading (do not rewrite what is there).

### A6. Tests, then the stand-in, before any real wheel
Unit tests for the closed list, the chip list, the limit, every stop condition and the dead-man. Then a
stand-in that behaves as section 13 says (refuses `v` with the switch off, holds `v` to the range share,
stops with code 2 when `v` stops coming, code 18 on a switch change). Run the page against it. Full suite
green on the PC and on the Pi.

### A7. The bench, with Scott (chime at each wait)
Before deploying: "Is the battery out?" Wait for yes. Deploy, restart the service with `--drive` for this
session, confirm five nodes as before and EFFC live in mode ibus.
1. Read EFFC's `ibus_auto` (it is in `CFG_READ_KEYS`). **If it is 0, stop and tell Scott:** he sets the
   handover channel on the node's own setup page (chat expects channel 6; chat's transmitter tool lists
   channel 6 among "other channels", so it is probably not set). You do not set it.
2. Transmitter on, sticks neutral, enable off, speed range low, handover off. Then Scott puts the battery in.
3. Enable on. Scott flips the handover switch on. Expect the node's `# handover: speed from USB v ...` line,
   a code 18 only if it was armed or turning, and the page saying the Pi has the wheel. Wheel still.
4. Target +0.20, Start. Record the node's reply to the first `v`, the reported target and speed over 10 s,
   and Scott's word on which way the wheel turned (this chip has no machine or position: `side=left
   fwd_dir=F`; say what plus means on this wheel).
5. Stop button. Then again at -0.20. Then +0.50.
6. **The radio wins, each proved once while the Pi is driving at +0.20:** (a) handover switch off: the wheel
   stops, code 18, the sender stops and does not restart; (b) enable switch off; (c) transmitter switched
   off: the FS-A8S goes silent and the node stops within about a second; (d) close the browser tab: the
   sender sends `x` and stops.
7. **The governor:** speed range low with target +0.50 is inside the low range's 0.80; note that. Do not
   raise the limit tonight.
8. Finish: handover off, enable off, battery OUT, then restart the service WITHOUT `--drive`. Say plainly in
   the report which way the service was left.

If anything moves that was not asked for, or a stop does not stop: battery out, stop the task, write down
what the event record shows, and hand back.

## Part B: no bench needed (after Part A, tonight or tomorrow)
1. **Housekeeping.** Commit chat's `STATE.md` sections, `chassis/chassis-01-skid4-crate/make_pi3b_case.py`
   and `sensor-node-wiring.md`, and requests 006 and 007. In the README: on a Pi 3 or older add
   `dwc_otg.speed=1` to the boot line (why, and the Ethernet cost); Pi 4 or newer recommended. Bring
   `chassis/chassis-01-skid4-crate/README.md` up to date from `STATE.md`: the harness layout (drawing in the
   media folder), the Pi's own buck and fuse, the case, the power rule.
2. **"Shut the Pi down" on the page.** A button with a confirm step that says: "Battery plugs out first. A Pi
   shut-down or restart cuts power to every chip on its USB, and a wheel can kick." Then a clean shut-down.
   The same for "Restart the Pi". Not on the MCP face.
3. **Show `mode`, and let the page change it** between serial and ibus for a stopped node, with the same
   confirm and the node's own reply shown. `cfg set mode` only; not saved unless Scott uses Save.
4. **Show `ibus_frozen_ms` per node** and mark any node in mode ibus whose value is above 0 ("full stick held
   will stop this wheel: reply 007"). Read only.
Tests for each. Deploying Part B restarts the service: the battery question first.

## Handback: `handoff/task09_from_code.md`
What was built, the test counts, each bench step with what the node said and what Scott saw, the four
"radio wins" results, how the service was left, and anything you would question. Commit and push.
