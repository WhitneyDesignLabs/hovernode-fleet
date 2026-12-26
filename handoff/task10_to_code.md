# Task 10: speak interface 7, watch for a dead encoder, record a drive. No bench

Written by chat 2026-12-26 15:05 Phoenix. Read first: `STATE.md` (last section), and in the node repo
`projects/hoverboard-node/replies-to-fleet/reply-008-handover-2026-12-26.md` (the handover: the robot drives)
and `NODE-INTERFACE.md` section 15 "Versions 6 and 7". Also `reply-006-update-2026-12-23.md`, which chat has
not read: say in your report if anything in it changes a fleet rule.

**This task has no bench and no real node.** The four robot chips are on the robot, not on the Pi. Nothing is
sent to a real chip. Everything is built and tested against stand-ins. Task 11 is the first attach to the
robot, wheels up, and is not part of this.

## Rules
- The power rule of Task 9 stands. Before you restart the fleet service on the Pi, ask Scott "is anything
  with a battery plugged into the Pi?" and wait for his answer. Chime when you wait. No timed waits.
- Do not restart or shut down the Pi itself in this task.
- The service stays WITHOUT `--drive`. The MCP face stays read-only plus Identify.
- Firmware and the node repo are not ours to change.

## Part A: interface 7
The program speaks 5 and does not parse a node on another version, so today it cannot read the robot.
1. Speak 5 and 7 both (the spare, S3-02, stays on v2.12b). Version 6 only if section 15 shows a v6 chip could
   exist in Scott's hands; say which you chose and why.
2. From section 15 and the handover, at least:
   - `cap=` is the limit in force and changes when a radio or pot drive arms (13, then the saved cap). The
     page shows it without calling the change an event worth a mark.
   - Stop codes 20, 21, 22, 23 in words. 20 and 21 do not latch in pot and radio modes and leave `flt=` 0.
     **22 (hang) gets a mark of its own and is never folded into another message**: the node side has asked
     to be told if one is seen when a port is opened.
   - `# STOP LOGGED n=... code=...` as an event.
   - The stop list (`stops`): add it to the closed READ list if it is a plain read with no side effect (check
     the source, not only the contract), and show the last 16 on the node's card and in `node_events` or a new
     read-only MCP tool. If it is not a plain read, do not add it and say why.
   - Anything else section 15 changes in a line the program already parses. Parse against the full pattern,
     as before; a line that does not match is counted, not guessed.
3. Do not plan on version 8, code 24 or `flt=7`: on hold, on no chip.
4. The stand-in learns version 7 well enough to test all of the above.

## Part B: the dead-encoder cross-check
One node cannot tell "no encoder" from "stuck". The fleet can.
1. Rule: a wheel that is pushed (`duty` well above its idle value) and reads `tps` 0, for longer than a set
   time, while at least two other wheels of the same machine are turning. Skid steer makes single odd
   readings normal in a turn (handover, section 3), so the rule needs a duration. Propose the numbers from the
   handover's figures and the code's own data, and put them in a config file with the reasons beside them.
2. What it does: a red mark on that wheel's card and on the machine ("LF: pushed but no counts for 3 s:
   encoder or stuck wheel. Enable OFF before lifting the robot or reaching near that wheel."), an event, and
   the same words in `fleet_status`. If the brain is driving that machine, the sender stops and does not
   restart. It does not send anything to a wheel the radio is driving: a warning is all the fleet can do there.
3. It clears only when the operator clears it, or when that wheel has shown counts again.
4. Tests from recorded-style data: a straight run with one dead wheel (must fire); a pivot from standstill
   with one wheel stalled for under the time (must not fire); the robot lifted with one drum missing (must
   fire). Stand-ins can play these.

## Part C: record a drive
The Pi only listens here. No new permission is needed.
1. Start and stop from the page, per machine. One file per recording under `/home/pi/fleet-data/recordings/`,
   named with the machine and the start time.
2. What is kept: every whole `R` line and `C` line of every node of that machine, each with the Pi's own
   clock time of arrival (monotonic and wall), plus events (stops, marks, attach, detach). Line the four up on
   the Pi's clock, never on `ms=` (request 004: the chips' clocks differ by about 50 ppm).
3. Plain text a person can read and a program can parse (JSON lines is fine). A header with the machine, the
   nodes, their firmware and settings read at the start, and the fleet program's commit.
4. The page lists recordings with length and size, and lets Scott download one. A read-only MCP tool lists
   them and gives a summary of one (duration, per-wheel top speed, stops, any dead-encoder mark), so chat can
   look without the file.
5. Size: say how big an hour is, and stop a recording by itself at a limit you choose and name.
6. This is the input for replay later. Do not build replay. Do write down, in the report, what a replay would
   need from the recording that is not there.

## Part D: carried over from Task 9
1. A time limit per Start in the brain-drive panel: 30 s by default, a visible countdown, in
   `config/drive.json`. At the limit the sender stops as it does for STOP.
2. Commit `requests-to-node/008-...md` and chat's `STATE.md` sections.

## Part E: the Pi's power flag (read only)
`pi_health` showed 0x0 on 23 Dec and **0x50000 on 26 Dec 14:46** (under-voltage and throttling have occurred
since boot; system up 120.8 h). Find when, from the journal and `fleet-data`, and what was happening then
(chips being unplugged, something drawing from a port). Do not clear it by restarting the Pi. Report only.

## Handback: `handoff/task10_from_code.md`
What was built, the test counts on the PC and the Pi, the numbers chosen for Part B with their reasons, an
hour's recording size, what Part E found, how the service was left, and what you would question. Commit and
push.
