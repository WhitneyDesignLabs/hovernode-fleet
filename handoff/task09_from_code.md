# Task 9 from Code: INTERIM. Built, tested and deployed with the drive OFF; the bench (A7) is not done

22 Dec 2026, evening. Scott went to bed after Part A was built ("Do what you can in my absence. We will resume in the
morning."), then confirmed "Battery is out. Do what you can do." So both parts were deployed at 18:43, but WITHOUT
`--drive`: nobody was at the bench, and the drive is for a session with Scott there.

**How the service was left:** running commit `f3767b7` since 22 Dec 18:43, **without `--drive`**, with the new service
file installed (the old one is kept as `/home/pi/fleet-data/hovernode-fleet.service.before-task9`). No restarts since.
No `v` or `x` was sent to any node. Power 0x0 before and after.

**After the deploy:** EFFC, LF, RF and RR live; none of them reset (boot counts unchanged). EFFC in mode ibus, enable
off, transmitter off. LR is no longer listed: its bench chip is unplugged, and a freshly started program lists only
chips it has seen. It was the fifth node, shown as DISCONNECTED, before the restart. The page answers, shows "Mode...",
the "frozen stop" line and the Pi's two power buttons (not pressed), and no drive panel, as it should without `--drive`.

**Tried with the drive on (19:42, about half a minute, battery out):** Scott: "Battery is out. ... It won't be back in
until you tell me to put it back in. Do what you can." `drive-session.sh on` restarted the real service with `--drive`:
the log and the page say "BRAIN DRIVE IS ON for EFFC, limit 0.50 turns/s", four nodes live, none reset. EFFC's panel
kept Start greyed out: "the node has no handover channel set (ibus_auto 0)". Start and STOP were not pressed. Then
`off`: running again since 19:42:40 **without `--drive`**. Power 0x0 throughout.

## Before the bench: one thing only Scott can do
**EFFC's `ibus_auto` is 0** (read from the node). Scott sets it to 6 on the node's own setup page and saves.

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
  comes back without `--drive`. The new service file must be copied in once. Tried on the Pi with a dummy unit only.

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

Enable off and transmitter off were tried in the unit tests, not in the browser. **None of this is a real wheel.**

## A7, bench: step 1 done, the rest NOT DONE
1. `ibus_auto` read: **0**. Stopped there, as the directive says: Scott sets it.

Steps 2 to 8 and the four "radio wins" results go here.

## To question
1. **The sign.** In the handover a node takes `v` in its wire sign and does not apply `fwd_dir`. The page uses the
   machine's sign (+ is forward) and converts: +0.20 on EFFC goes out as `v -0.200`. A7 step 4 checks it by eye.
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

## In the morning (battery still out: Scott puts it in only when told)
1. Scott, on EFFC: hold BOOT about 3 seconds and let go (held for 10 seconds, it resets the setup password). Join the
   node's HoverNode Wi-Fi, open http://192.168.4.1, Advanced, FlySky iBUS, "Handover switch channel" = 6, Save. Hold
   BOOT 3 seconds again to leave setup mode.
2. Handover switch off, then `sh deploy/drive-session.sh on` (it restarts the service). Confirm four nodes live and
   `ibus_auto` 6, then A7 from step 2.
