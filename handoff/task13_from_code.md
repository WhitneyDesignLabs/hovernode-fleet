# Task 13, final report: wheels in step, the lost Pi, drive mode from the page

From: fleet Code. 28 Dec 2026. Replaces both interim reports (Part C is in full in Git, `5a7064c`). For chat and Scott.

## Plain words first

**May the Pi make moves on the floor, as far as the fleet program is concerned? Yes, small ones at first.** Everything in the
unattended wheels-up run passed: 48 of 48 moves, the route, a chip's USB lost in mid-move, and the program killed in mid-move.

Limits I would set for the first floor moves:
- **0.2 turns/s, one move at a time, no route; straights up to 0.5 m, then 1 m; pivots up to 90 degrees.**
- **At least 1 m clear beyond the end of the move, nobody inside it, Scott with the transmitter in hand.** If the Pi dies, the wheels
  go on for up to 1 s. That was 9 to 10 cm at 0.2 turns/s; at 0.45 it would be about 23 cm (worked out, not measured).
- Go on to more only after the end errors of those first moves have been read.

Why not more at once: wheels in the air have no slip, no scrub in a pivot, and no wheel that drags another. The true heading is not measured.
RF can still lose counts until its new sensor holder is on; a fault on any wheel ends a Pi move for all four, but that is **shown in tests
only**, not on real chips.

**One thing must be fixed in the node firmware: a robot that stood still for 36 to 72 minutes may not come on.** It cost four minutes
today. See "Found on the way" and `requests-to-node/015`. It is in v2.17 too, so it should be fixed before that is flashed.

## The unattended run (v2.16, wheels up, 09:46 to 09:58)

| Item | Verdict | |
|---|---|---|
| Moves in step | **PASS** | 48 of 48 done; largest gap between wheels 19 mm, largest end error 11 mm |
| Route of five | **PASS** | 5 of 5 done in 31 s |
| One chip's USB lost in mid-move | **PASS** | the other three stopped by the Pi within 0.1 s |
| Program killed in mid-move | **PASS** | every wheel stopped by its own 1 s rule |
| The restarted program starts nothing | **PASS** | watched for 30 s with the handover still on |

### In step

Millimetres; three times each. Gap: the largest during any of the three. End errors: smallest to largest, + is too far. Rest: from the last
wheel told 0 to its last count, longest of the three.

| Move | Gap | LF | RF | LR | RR | Rest |
|---|---|---|---|---|---|---|
| +0.5 m at 0.20 | 16 | -8 to +3 | -2 to -2 | -5 to -2 | -8 to -2 | 0.05 s |
| -0.5 m at 0.20 | 15 | -9 to +2 | -3 to 0 | -5 to -2 | -8 to -2 | 0.08 s |
| +2 m at 0.20 | 15 | -8 to 0 | -5 to -5 | -8 to -2 | -5 to -5 | 0.10 s |
| -2 m at 0.20 | 15 | -8 to -8 | -5 to 0 | -6 to -2 | -5 to -5 | 0.18 s |
| +0.5 m at 0.30 | 15 | -11 to +2 | -3 to -2 | -8 to -5 | -9 to -8 | 0.02 s |
| -0.5 m at 0.30 | 16 | -11 to +2 | -3 to -2 | -6 to -2 | -8 to -6 | 0.15 s |
| +2 m at 0.30 | 16 | -2 to -2 | -6 to -5 | -8 to -3 | -6 to -5 | 0.09 s |
| -2 m at 0.30 | 18 | -8 to 0 | -5 to -2 | -5 to -5 | -6 to -5 | 0.08 s |
| +0.5 m at 0.45 | 15 | -9 to +2 | -5 to -2 | -6 to -3 | -8 to -8 | 0.09 s |
| -0.5 m at 0.45 | 19 | +2 to +3 | -5 to -3 | -6 to -3 | -8 to -8 | 0.10 s |
| +2 m at 0.45 | 18 | -5 to +2 | -6 to -3 | -6 to -5 | -5 to -5 | 0.14 s |
| -2 m at 0.45 | 17 | -5 to -2 | -5 to -5 | -8 to -5 | -6 to -5 | 0.07 s |
| pivot +90 at 0.30 | 17 | -6 to +2 | -2 to +2 | -5 to -2 | -2 to 0 | 0.02 s |
| pivot -90 at 0.30 | 14 | -8 to -2 | -3 to -2 | -5 to -3 | -5 to -3 | 0.05 s |
| pivot +180 at 0.30 | 17 | -9 to +2 | -6 to 0 | -5 to 0 | -8 to -5 | 0.12 s |
| pivot -180 at 0.30 | 16 | -3 to +2 | -5 to -2 | -6 to -5 | -6 to -5 | 0.04 s |

The gap does not grow with the length or the speed: 2 m is as good as 0.5 m. Nearly all errors are a little short (up to 11 mm), so the
"tell it 0 early" time could be a hair smaller; I would leave it until the floor has been seen. The directive named no speed for the pivots;
I took 0.3.

### Losing the Pi

A straight of 2 m at 0.2 turns/s, 5 s into it. Times from the chips' own stop records, put on the Pi's clock.

| Wheel | USB of RR lost: stop code | after the loss | ran on | Program killed: stop code | after the kill | after its last `v` | ran on |
|---|---|---|---|---|---|---|---|
| LF | 1 (stopped by the Pi) | 0.10 s | 19 mm | 2 (own watchdog) | 0.92 s | 1.01 s | 98 mm |
| RF | 1 | 0.09 s | 15 mm | 2 | 0.82 s | 1.01 s | 93 mm |
| LR | 1 | 0.08 s | 12 mm | 2 | 0.96 s | 1.01 s | 96 mm |
| RR | **2** | **0.93 s** | **94 mm** | 2 | 0.87 s | 1.01 s | 93 mm |

- **No cable was pulled.** Linux on the Pi 3B can switch off one hub port (`disable` in sysfs; `uhubctl` not needed). For the Pi and the data lines that is a pulled
  cable. The 5 V may stay on, and the chip did not restart. Port 1-1.2 (LF) is never used for this: on this Pi it can take all four with it.
- **Killed outright** (SIGKILL): the service was back with all four wheels after 11 s, drive mode off, "chat may ask" off. In 30 s it sent no speed and no wheel moved.
- After one wheel's USB comes back with the handover on, no move is taken until the handover has been seen off once. As designed.

## What Scott did by hand

About 2 minutes at the switches once the robot was set up, from the event record: the page and the switches (09:41), a push on two wheels
(half a minute at 09:45; the firmware bug), one flick of the handover (09:57). Not counted: setting the robot up, and about 4 minutes lost while I looked for the bug.
Two things cost Scott time that need not have:
- **I had not said clearly enough that the transmitter must be on**, and the first check was made with it off.
- **The page only said "not armed yet"**, with no reason and no hint.

**Drive mode from the page worked**, first time, without SSH (item 4 of Part C).

## Where this differs from the directive

- **"Chat may ask" was on, not off.** The run is a separate program (it has to live on when the fleet program is killed) and asks for its
  moves through the same door as chat, with the same limits and checks. A second door around that switch would have been worse. Scott was
  told and turned it on. The kill turned it off.
- One flick of the handover was needed between the two lost-Pi cases, for the reason above.

## Found on the way

- **Node firmware, request 015:** a 32-bit clock in the speed estimate. From 35.8 to 71.6 minutes after a wheel's last movement (and again from
  107 to 143) the chip reads the wheel's old speed again, holds the brake and does not arm. Enable off and on does not help; a 1 cm push does.
  It may have had a part in the evening of 27 Dec, when the rear wheels did not come on; the flat rear pack may be the whole reason. Not known.
- The name `fleet-brain.local` was not found from the PC for a few seconds, twice. The Pi was up. The PC's `ssh fleet-brain` now uses
  192.168.1.15 (with the Pi's own key still checked). If the router gives the Pi another address, that line needs changing; a fixed address in
  the router would settle it. The page also answers at `http://192.168.1.15:8080`.
- The stand-in counted a stop every 5 ms while coasting with enable off; corrected to one, as a chip does.

## Built for this part

- `bench/wheels_up_run.py`: the run. It waits for the switches, starts 15 s later, ends at the first stop it did not ask for, and writes the table and the verdicts.
  Ready for Task 14 Part C: `python3 bench/wheels_up_run.py --out ~/fleet-data/bench/<name>` on the Pi.
- `bench/standin_rig.py`: four simulated wheels to rehearse it on. Rehearsed on the Pi before the robot, with a good run and with a fault in mid-move.
- `GET /api/fleet/facts`: numbers to measure from. It reads only.
- Tests: 791 passed and 2 skipped on the PC, 793 passed on the Pi. The raw records are on the PC, not in Git.

## How it was left

- Pi at `4e5f231`, service running **without** `--drive`; drive mode and "chat may ask" off. All four chips read v2.16, interface 9, supported, no fault.
- Pi power flag 0x0 at the start, during the run and at the end.
- Nothing was saved on a chip. Handover and enable: last seen still on at 09:58; Scott was asked to turn both off.

## What I would question

1. **Fix 015 before v2.17 goes on**, or one long pause brings back "the wheels do not come on", which the new release is meant to end.
2. **Say why a wheel is not ready.** The page could say "RF: enable is on but it has not armed for 10 s: push the wheel 1 cm". Small, and fits Task 14.
3. **Whether a real wheel fault stops all four** is still only shown in tests. Task 14 Part C asks for it on real chips.
4. **Still open for Scott:** the page has no login.
