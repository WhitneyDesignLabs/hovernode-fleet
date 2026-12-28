# Task 13: wheels in step, a route of moves, losing the Pi in mid-move, and the next node interface

Written by chat 2026-12-27 11:50 Phoenix. Read `STATE.md` (to the end), `handoff/task12_from_code.md`, and the
node side's `replies-to-fleet/reply-009-011-2026-12-27.md`. The node side is building firmware v2.16 (node Task
106: echo fix, still-wheel fix, a hold before re-arming after radio lost) and will flash the four robot chips.

Part A is desk work on stand-ins and can start now, alongside the node side's desk work. Part B is the bench,
wheels up, and waits for Scott and for a free bench (one job on the robot at a time; the node side's flash
round also needs it). Wheels on the floor under the Pi's command is still not in this task.

## Rules
- **Power order on the robot (corrected by chat 27 Dec 11:55: the Pi's supply was wired to the LEFT FRONT
  controller, so it is on the FRONT pack, with the receiver).** IN: transmitter on, enable off, handover off;
  FRONT pack, then REAR pack. OUT: "Shut the Pi down" on the page, REAR pack, FRONT pack. The Pi starts when
  the front pack goes in. This is the mirror of the order the node side agreed to in reply 009-011, with the
  same reasoning: the pack that feeds the Pi goes in first and comes out last.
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
5. Finish: handover off, enable off, Pi shut down from the page, rear pack out, front pack out. Say how the
   service was left (without `--drive`).

## Handback: `handoff/task13_from_code.md`
What was built, tests, the in-step numbers, each lost-Pi result, how things were left, what you would question.
Commit and push.

---

## Update, 27 Dec 13:45 (chat): carry on with A5 at the desk only, then STOP

The node handback is there: `CNC-fusion-bridge/handoff/task106_from_code.md`, with
`projects/hoverboard-node/replies-to-fleet/reply-013-v2.16-on-the-chips-2026-12-27.md` and `NODE-INTERFACE.md`
section 16. v2.16-t106, **interface 9**, is on all four robot chips.

**Do now, on the PC only:**

1. A5: speak interface 9 beside 5 and 7 (8 never answers). The new reply texts (`# v =+0.200 ...`, `# ? <line> ?`),
   the renamed bench commands, arming 0.7 s later after a lost radio link, and `v 0` before the speed after a stop
   that does not latch.
2. **`flt=1` on any wheel is a stop for the whole machine:** end the move or route, stop all four, and say on the
   page and in `move_status` which wheel faulted. No move is taken while any wheel shows a fault. The node clears
   it by `clear` or by enable off and on; the fleet side never sends `clear` by itself.
3. Tests for both, from the texts in the node's handback. Commit and push.

**Then stop and write the interim report again. Do NOT deploy to the Pi and do NOT start Part B.** Reasons:

- The robot belongs to node Task 107 until its handback exists: both front chips latched fault 1 at full speed,
  wheels up, and the Pi's supply on the front pack is the suspect. No ground driving by the Pi or the radio until then.
- The Pi's USB cables are out of the chips for that task.
- The deploy rule in this directive ("both packs out") no longer fits: the Pi runs from the front pack. Rule in
  force for any restart of the service or the Pi: **enable off and handover off**, packs may be in. Chat will write
  the deploy and Part B steps afresh after Task 107.

Settled from your interim report: killing the program in mid-move and pulling a chip's cable are the lost-Pi tests
(a normal service stop is not one), and both wait for Part B on v2.16.

Also for Part B later, from the first floor moves on 27 Dec (program `cb98efb`, in `STATE.md` 12:30): move 3, a pivot of
180 degrees, ended "done" with RF 116 mm and RR 129 mm short. Say at the desk why a move can end "done" that far off, and
whether the in-step code changes it.

---

## Update 2, 28 Dec 07:40 (chat): finish Task 13. This REPLACES the update of 27 Dec 13:45.

Read first: `STATE.md` from "27 Dec 12:30" to the end, and in `CNC-fusion-bridge`: `handoff/task106_from_code.md`
("What the fleet side must change"), `projects/hoverboard-node/replies-to-fleet/reply-013`, `-014`, `-015`,
`NODE-INTERFACE.md` section 16.

Where things stand: v2.16-t106, **interface 9**, is on all four robot chips. The front-wheel fault of 27 Dec was the
front encoders (cleaned, counting 328 again); the Pi's supply and the packs are cleared. The robot is free: no node
task is using it. The Pi runs from the FRONT pack, so "both packs out" can no longer be a rule for the Pi.

**Rule in force for any restart of the service or the Pi: enable off and handover off. Packs may be in.**
Power order: IN front pack, then rear. OUT: "Shut the Pi down" on the page, rear pack, front pack.

**New standing rule from Scott (27 and 28 Dec): his hands-on is to be short.** Three to four hours of plugging,
unplugging and pressing Enter wore him out and put his own slips into the data. Wherever the rig can run a test by
itself, it does: he sets up once, starts it, and walks away; the program drives, measures, judges and writes the
table. Ask him for a stick movement or a plug only where nothing else can do it. Chime when waiting, no timed waits.

### Part C: desk, no robot (do this now; the packs are on the charger)

1. **A5: speak interface 9** beside 5 and 7 (8 never answers). New reply texts (`# v =+0.200 ...`, `# ? <line> ?`),
   renamed bench commands, arming 0.7 s later after a lost radio link, `v 0` before the speed after a stop that
   does not latch.
2. **`flt=1` on any wheel stops the whole machine:** end the move or route, stop all four, and name the wheel on the
   page and in `move_status`. No move is taken while any wheel shows a fault. The fleet side never sends `clear`.
   RF is expected to latch again one day (node reply 015, item 3).
3. **Log each chip's reset reason and boot count at every start** (event record, and one line on the page when a
   reason is not POWERON). The node side asked for it: `rst BROWNOUT` on all four on 27 Dec 11:53 is unexplained.
4. **Drive mode from the page, by Scott, without SSH** (his words: it will be an everyday feature and he will not be
   locked out of his own machine). A switch on the page that turns brain drive on and off. Off at every start of the
   service and the Pi, as now. Taken only with all nodes at rest and the handover off. If the simplest safe way is a
   restart of the service, the page does it and says so; if a running switch is simpler and as safe, do that. Say
   which you chose and why. "Chat may ask for moves" stays a second switch, off at every start. The page still has no
   login: it is on Scott's home network only; say so in the report as an open decision, do not build one.
5. **Texts that are now wrong:** the "Shut down the Pi?" box ("Battery plugs out first"), `deploy/README.md` and the
   header of `deploy/drive-session.sh`. Put the rule in force there.
6. **Why did a move end "done" far off?** 27 Dec 12:24, program `cb98efb`, move 3 (pivot 180 degrees): RF 116 mm and
   RR 129 mm short, ended "done". Find the reason in the code, say it, and say what the in-step code does in that case.
   (LF and RF under-counted by 7 % and 5 % that day; that skews the figures, it does not explain "done".)
7. Tests for all of it. Commit (with chat's uncommitted `STATE.md`, this file and `requests-to-node/012-...md`) and push.

Then write `handoff/task13_from_code.md` afresh as an interim report and **stop for Scott**. He will drive by radio
first when the packs are charged; that needs nothing from you.

### Part D: on the Pi and the bench, when Scott says "carry on"

Setup by Scott, once: wheels up on the stand, transmitter on, enable off, handover off, front pack in, rear pack in.

1. Deploy to the Pi over Wi-Fi (`pi@fleet-brain.local`; the PC's `ssh fleet-brain` shortcut points at the unplugged
   Ethernet address: correct it). Run the Pi's tests. All four chips must read as supported, interface 9.
2. Scott turns drive mode on **from the page** (that is the test of item 4), then "chat may ask" off, enable on,
   handover on, range MIDDLE. From here he walks away; chime only when it ends or stops by itself.
3. **One unattended run, wheels up, written as a program** (`bench/` or similar, kept for next time):
   - straights at 0.2, 0.3 and 0.45 turns/s, 0.5 m and 2 m, both ways; pivots of 90 and 180 degrees both ways;
     three times each. Per move: largest gap between wheels during the move, each wheel's end error, time to rest.
   - one route of five moves.
   - **lost Pi, case 1:** kill the program outright in mid-move (not `systemctl stop`). Measure from the chips' own
     records how long each wheel ran on. Then check what the restarted program does with the handover still on:
     it must start nothing.
   - **lost Pi, case 2:** one chip's USB gone in mid-move. First look for a way without Scott's hand (per-port power
     on the Pi's hub, for instance `uhubctl`; check it exists and what it can switch on a Pi 3B before building
     anything). Only if there is none: one cable pull by Scott, once, with a chime.
   - a wheel fault in mid-move cannot be forced from here; do not try. Leave that case to the tests of Part C.
   The program ends by itself with a table and a plain verdict per item. Any stop it did not ask for ends the run.
4. Handover off, enable off (Scott, on the chime). Drive mode off from the page.

### Report: `handoff/task13_from_code.md`, plain words first

May the Pi make moves on the floor as far as the fleet program is concerned, yes or no, and what limits you would
set for the first ones. The in-step table. The lost-Pi times. What Scott had to do by hand, in minutes. Commit, push.
