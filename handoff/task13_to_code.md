# Task 13: wheels in step, a route of moves, losing the Pi in mid-move, and the next node interface

Written by chat 2026-12-27 11:50 Phoenix. Read `STATE.md` (to the end), `handoff/task12_from_code.md`, and the
node side's `replies-to-fleet/reply-009-011-2026-12-27.md`. The node side is building firmware v2.16 (node Task
106: echo fix, still-wheel fix, a hold before re-arming after radio lost) and will flash the four robot chips.

Part A is desk work on stand-ins and can start now, alongside the node side's desk work. Part B is the bench,
wheels up, and waits for Scott and for a free bench (one job on the robot at a time; the node side's flash
round also needs it). Wheels on the floor under the Pi's command is still not in this task.

## Rules
- Power order on the robot, agreed by the node side (reply 009-011): IN: transmitter on, enable off, handover
  off; REAR pack, then FRONT pack. OUT: "Shut the Pi down" on the page, FRONT pack, REAR pack. The Pi is now
  fed from the rear pack through its own two-stage supply, so it starts when the rear pack goes in.
- Enable off and hands clear at every battery-in. Wheels up for the first battery-in after new firmware.
- Service restarts and deploys: both packs out, unless a step below says otherwise on purpose.
- Handover OFF at every plug-in, service start and Pi start, until the chips carry v2.16.
- Chime when you wait on Scott. No timed waits. One instruction at a time. Nothing saved on a chip by us.

## Part A: desk work
1. **Wheels in step.** In Task 12 each wheel ran to its own target; RF ran about 8 % slow at 0.2 turns/s. Make
   a move one schedule for the whole machine: every wheel follows the same travel-against-time profile, and
   each wheel's `v` is trimmed by its own position error against that profile. Bound the trim (say what bound
   and why), never let it reverse a wheel, and end the move if a wheel falls further behind than a limit you
   name (that is a stuck or dying wheel, not a slow one). The node side notes that 0.2 turns/s is where the
   wheels wobble most: judge by travel, not by one speed sample. Report, per move: the largest spread between
   wheels during the move, and for a straight the left-minus-right travel at the end.
2. **After a stop that does not latch** (codes 20, 21) the chip arms "at 0": it wants `v 0` and then the speed.
   A move still ends on any stop and does not retry by itself. Make sure the NEXT move starts cleanly from that
   state, and test it on the stand-in.
3. **A route.** One ask that holds up to 10 moves, each within the Task 12 limits, run one after another with
   a short settle between, under one total time limit you name. It ends at the first move that does not end
   "done", and says which. Page: a small route form. MCP face: `move_route(moves)` under the same switch and
   checks as the other move tools; `move_stop` ends the whole route. Events and recordings carry it.
4. **The pending fix** from Task 12 (late single lines) goes on the Pi at the next deploy.
5. **The node's next interface.** When `CNC-fusion-bridge/handoff/task106_from_code.md` exists, read it and
   the new part of `NODE-INTERFACE.md`, and make the program speak that version beside 5 and 7: the new lines,
   the hold before re-arming, anything the handback lists under "what the fleet side must change". If the
   handback is not there when the rest is done, stop before Part B and say so in a short interim report; do
   not guess the interface.
6. Tests for all of it. Full suite on the PC and the Pi.

## Part B: the bench, wheels up
Only when Scott says the bench is free. If the chips have been flashed to v2.16, item A5 must be deployed
first, or the page will show four nodes "not supported".
1. Deploy with both packs out. Power up in the order above. Four live, the right firmware shown.
2. **In step:** straights of 1 m at 0.2 and at 0.5, and pivots of 90 each way: the spread and the
   left-minus-right figures, against the same moves in Task 12.
3. **A route from the page:** +0.5 m, pivot +90, +0.5 m, pivot -90. Then the same route asked by chat, with
   Scott at the handover switch and "chat may ask" on.
4. **Losing the Pi in mid-move, on purpose, each during a 2 m straight at 0.2, each only after Scott's "go":**
   (a) the fleet service stopped; (b) the program killed outright; (c) one chip's USB cable pulled by Scott.
   Expect every driven wheel to stop by its own 1 s rule (say which stop code each chip logged and how long
   after the last `v`), and for (c) the other three to be stopped by the Pi. Nothing may start again by itself
   when the program comes back.
5. Finish: handover off, enable off, Pi shut down from the page, front pack out, rear pack out. Say how the
   service was left (without `--drive`).

## Handback: `handoff/task13_from_code.md`
What was built, tests, the in-step numbers, each lost-Pi result, how things were left, what you would question.
Commit and push.
