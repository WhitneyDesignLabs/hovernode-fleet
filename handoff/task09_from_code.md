# Task 9 from Code: the brain has driven a real wheel. Closed early by Scott; four "radio wins" tests not run

23 Dec 2026. **Proved on the bench:** the Pi drove EFFC's wheel through the radio's handover switch at +0.20 turns/s for
75 s, in the right direction and on speed, and the page's STOP stopped it. **Not done:** -0.20, +0.50, and the four
"radio wins" stops while driving. Scott closed the bench part there: the node PCBs have arrived, and their time goes to
building those and retiring the solderless breadboard ("things seem to be basically functional, I'm good with that").

**So before the brain drives a wheel on the ground, or more than one wheel, the four "radio wins" tests must be run**
(A7 step 6), best on the first PCB node. They passed in the unit tests, and two of them in the browser against the
stand-in, but no real wheel has been stopped by the radio while the brain drove it.

**How the service was left:** running commit `f3767b7` (the current code; later commits are reports only) **WITHOUT
`--drive`** since 23 Dec 09:52:20, restarted after Scott's "battery is out". Four nodes live, none reset, power 0x0.

## How it was deployed
22 Dec 18:43, with Scott's "battery is out", both parts, drive off. Four nodes live, none reset (LR's bench chip is
unplugged, so a freshly started program does not list it). The old service file is kept as
`/home/pi/fleet-data/hovernode-fleet.service.before-task9`. `drive-session.sh on` was tried at 19:42 and put back: Start
stayed off, "the node has no handover channel set (ibus_auto 0)". On 23 Dec 09:29 it was switched on for the bench.
Power 0x0 at every reading.

## Part A: built (commit `0c2e65b`)
- **A1, the closed list.** `--drive` adds `v <three decimals>` within the limit, and `x`. Without it, or with
  `--read-only`, neither line can be built. The MCP face has no drive tool and no drive route (tested).
- **A2, `config/drive.json`.** EFFC only, 0.50 turns/s. A chip not listed is refused by every path (tested). A file with
  anything wrong in it leaves drive off and says why in the log.
- **A3, one sender per node**, in that node's own thread: `v` every 250 ms, one `x` at the end, never starts again by
  itself. Every start, stop, reason and target is an event. On a listed chip the node's own `# drive:`, `# handover:`
  and watchdog lines are events too: our `x` can follow the node's stop so closely that `stop=` only shows code 1.
- **A4, the panel**, as asked. **A5:** the red mark on the page and in `fleet_status`, no Start until the switch has
  been seen off, and a dated section in request 005.
- **Dead-man:** the browser says "still here" five times a second while its tab is visible. One second of silence stops
  the drive, whether the tab was closed or hidden, or the PC slept or lost its network. **So keep the page in front.**
- **The switch for a bench session:** `deploy/drive-session.sh on|off|show`. It lives in `/run`, so a Pi restart always
  comes back without `--drive`. The new service file must be copied in once. Tried on the real service, see above.

## Part B: built (commit `581ee35`)
1. Housekeeping: chat's files committed; README rewritten (it still said "no fleet code yet") with the Pi 3 boot
   option and its cost; the chassis record has the power rule, the harness, the Pi's buck and fuse, and the case.
2. "Shut the Pi down" and "Restart the Pi", with the directive's warning. Refused while a wheel is seen turning or the
   brain is driving. Shown only on a Pi with real nodes. **The real command has never been run**: tests and the trial
   page replace it.
3. "Mode…" on each card: serial or ibus, stopped nodes only, the node's reply shown, not saved.
4. "frozen stop" on each card, and a mark on a node in mode ibus with `ibus_frozen_ms` above 0. Read only.

## Tests
| | PC | Pi (separate copy, `/tmp/t9`) |
|---|---|---|
| Whole suite | 428 passed, 2 skipped (Linux only) | 430 passed |
| Before this task | 264 passed, 2 skipped | |

The page was also used in a real browser against a stand-in with a handover switch (`tools/task09_standin_page.py`):

| Tried | Result on the stand-in |
|---|---|
| Start +0.20, then STOP | `v -0.200` on the wire, reported +0.20; stopped, `x` sent |
| Start -0.20, handover switch off | stopped; did not start again when the switch went back on |
| Start +0.50, tab closed | stopped, `x` sent |
| Stand-in restarted with the switch on | red mark, Start greyed out |
| Mode ibus to serial | reply shown, "CHANGED, NOT SAVED" |
| Shut down, Restart | the warning shown; the (replaced) command logged once |

Enable off and transmitter off were tried in the unit tests, not in the browser. **None of this table is a real wheel.**

## A7, bench, 23 Dec
| Step | What the node said | What Scott saw |
|---|---|---|
| 1. `ibus_auto` | 0. Scott set it to 6 on the setup page (see "The locked setting" below); then the panel named channel 6 "manual / brain" | |
| Dry run, battery out: handover on, off | `# handover: speed from USB v; the sticks are ignored for speed (ch6 = 2000 us): target 0 until a v arrives`, then `speed from the radio again (ch6 = 1500 us)`. No code 18: not armed | |
| 2. Transmitter set, battery in | speed 0.00, no reset | wheel still |
| 3. Enable on, then handover on | armed at neutral; then the `# handover:` line, `STOP (handover to USB)`, code 18, armed again; page: "the Pi (handover switch on)" | wheel still both times |
| 4. +0.20, Start (09:42:05) | sent `v -0.200`; reply `# v -0.200 turns/s (radio handover: USB drives)` | **plus is forward**: the top of the wheel (chassis upside down) went to the rear, "driving forward as if it was on the robot" |
| 5. STOP (09:43:20) | `x` sent, `STOP (x)`, code 1, "wheel still" 0.66 s later | stopped |
| -0.20, +0.50 | NOT RUN | |
| 6. Radio wins (a) to (d) | NOT RUN while driving. At standstill, handover off gave code 18 and enable off gave code 11; transmitter off was reported as link LOST | |
| 7. Governor | +0.50 at range low was to be inside the 0.80 of that range; NOT RUN | |

**Speed at +0.20** (status read twice a second, `/home/pi/fleet-data/task09/run1.txt`, 146 readings): mean 0.17 over the
first 10 s including the start, 0.19 after that; 135 of 146 readings within 0.15 to 0.23; dips to 0.07. Duty 2.0 to 3.3 %.

**The run was meant to be 10 s and lasted 75 s.** Scott first reported it stopped, without having pressed STOP; the event
record showed it still driving, and Code pressed STOP from a second browser page. Nothing failed. It does show that the
page has no time limit: with the tab open and in front, a drive goes on until someone stops it.

**The locked setting.** With the battery out the setup page greyed out the handover channel: "the wheel is turning (30.7
counts/s)", while the node's `R` lines said 0.00. A nudge of the wheel by hand cleared it. Reading: the wheel had stopped
with a sensor on the edge of a slot, and one count flickering back and forth reads as speed (the `SpeedEst` window), with
no net movement. Not proved further. For the node side: it can block a settings change on a wheel that is standing still.

## To question
1. **The sign.** In the handover a node takes `v` in its wire sign and does not apply `fwd_dir`. The page uses the
   machine's sign (+ is forward) and converts: +0.20 on EFFC goes out as `v -0.200`. Checked by eye in A7 step 4: right.
2. **The speed-range switch must be at low.** A node treats a `v` under 2 % of (top speed x range share) as neutral. On
   EFFC that is 0.016 turns/s at low but 0.32 at high, so +0.20 would do nothing at high, and would start to turn the
   wheel if the switch went to low during the drive. Start refuses a target inside that band.
3. **Stricter than the directive:** Start also needs `src=usb` and the channel both, the drive armed, the brake not held,
   a good radio link, and not setup mode.
4. **A target is taken at Start.** To change it: STOP, set, Start.
5. **After the handover goes off, our `x` also disarms the radio drive** until the sticks have been at neutral.
6. **Anyone on the home network who opens the page** can press Start while `--drive` is on, and the Pi's power buttons
   at any time. There is no log-in. Fine for the bench; worth a decision before the robot leaves it.
7. **The harness against the power rule.** As drawn, battery 1 feeds the Pi, so on the robot "the Pi up first, batteries
   last" cannot hold for battery 1. For the node side, with request 006.
8. **Request 005 is narrower than the directive feared, and also wider.** Read from the source: `v1.6 serial...` and
   `v2.12b...` are not taken as speeds (there must be a space after the `v`). But the node's own reply
   `# v +0.200 turns/s (...)`, echoed without its first two characters, is a valid speed, and driving makes the node
   print it four times a second.
9. B3's "same confirm": I used "Battery plug out first." plus what the change means, since the Pi shut-down sentence
   does not fit a mode change.
10. **Should a drive have a time limit?** For the bench a limit of, say, 30 s per Start would have ended the 75 s run.
11. **Was channel 6 saved to flash on EFFC?** The node uses it, but it has not restarted since, so this is not shown.

## Next, with the PCBs
- `config/drive.json` allows one chip, EFFC. A PCB node with another chip needs its own line there before the brain can
  drive it, and mode ibus, `ibus_auto` 6 and the receiver on that node.
- First bench job on the first PCB node: A7 steps 4 to 7 as written, the four "radio wins" above all.
