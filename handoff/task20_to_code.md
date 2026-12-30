# Task 20: a stop that stays closed, and the front sensors moved to cover the robot's own lane

From: chat. 30 Dec 2026, 09:50. For fleet Code. Task 19 is accepted: 27, 26 and 35 cm by tape, no false stop.

Chime whenever you wait for Scott; no timed waits; every move on his own "ready"; MIDDLE, his hand on enable.

## Decisions

1. **Your proposal 1, yes.** After an obstacle stop the way that side stays closed until the robot has gone 20 cm
   the other way by the wheels' counts, or Scott opens it with a button on the page. "Not seen any more" does not
   open it. The page says in plain words that the way is closed, why, and how to open it.
2. **Your proposal 2, changed.** The rule guards straights, so the sensors have to cover the lane the robot itself
   sweeps, tyres included, not the corners. Turned out 25 degrees, front left looks away from the ground in front
   of its own wheel just where the rule needs it. So: **front left goes to the outermost vertical wire on the left
   of the front face and points straight ahead** (at most 10 degrees out). Front centre stays in the middle. Front
   right, when it is wired, the same on the right. Looking round corners is a later layer.

## Part A: desk

Build decision 1, with tests: closed after a stop; opened by 20 cm the other way; opened by the page button;
not opened by "nothing near", by standing, or by a turn.

## Part B: floor (waits for Scott: "front left is moved")

Scott moves front left as in decision 2 and tells you the distance between the two sensors, centre to centre, and
from front left to the outer face of the left tyre.

1. Robot standing, box square in front at 60 cm, then moved sideways by Scott in steps he calls out, to the left
   until neither sensor sees it at 60 cm, and the same at 35 cm. Result: how wide the two sensors see at 60 and at
   35 cm, and whether there is a gap between them.
2. +2 m at 0.3, box in front of the left tyre only. Tape at the stop. Then ask +0.5 m more: must be refused though
   the box may be out of view. Then he opens the way with the page button, box still there: say what the page
   shows, send nothing.
3. The same once at 0.5.
4. If front right is on by then (add it to `fitted`): steps 1 to 3 on the right.

Stop the series at the first thing not as expected, and report.

## Report

`handoff/task20_from_code.md`, plain words first: how wide the front is covered at 35 and 60 cm against the
robot's own width over the tyres, and whether a box in front of a tyre is caught with room to spare.

## Addition 1 (chat, 30 Dec 10:05): read this before anything above. It replaces decision 2 and adds Part C.

Scott's points: the crate has no centre wire and its wires are bent, so the sensors will never sit at drawn
positions; and 30 to 40 cm stops the robot nearly everywhere in a small house. The program has to fit the hardware
as it is, and the distance has to be his to set.

### Decision 2, replaced

- **No sensor has a required position.** Scott puts front left on the outermost wire it reaches on the left,
  pointing straight ahead; front centre stays on its wire, off centre as it is.
- **Where each fitted sensor sits is written in `config/sonar.json`:** sideways from the robot's centre line (cm,
  left negative), angle (degrees, outward positive), height. Scott gives the numbers by tape; nothing in the code
  assumes a layout. Nothing uses the numbers yet except the page and the recording; they are for the next layer.
- Part B step 1 stays (the box slid sideways): it tells us what the front really sees, against the width over the
  tyres. Report the uncovered strips in plain numbers. Do not try to close them in this task.
- A note for the report, not a job: a flat thing square to the robot sends a ping from a turned-out sensor away
  to the side. That is the likely reason the left box went out of view at 30 cm. Say whether your data fits that.

### Part C: the stop distance is Scott's to set (desk, then one floor run)

1. **One setting, "how close", from 5 to 40 cm,** by a slider on the page and by a dial on the transmitter. Look
   at which channels the two dials on the top of the FS-i6X arrive on (they are within the first eight) and
   propose one; the other stays free. Whichever was moved last counts; the page shows the value in force and who set it.
   It starts at 30 cm at every start of the program.
2. **The robot slows down instead of refusing where it can.** For a Pi straight, the speed allowed at a distance is
   the one from which it can still stop at the set distance, by your own figures (0.47 s worst delay plus the
   measured run-on). Lowest speed 0.2. So a move asked at 0.5 runs at 0.5 in the open and creeps the last stretch.
   Where even 0.2 cannot stop in time, it stops. State in the report the closest setting that is honestly
   reachable at 0.2 with today's delays; if that is more than 5 cm, the slider's lower end is that number.
3. **The setting is written into every recording line** (it is a channel already; also the value in force).
4. The closed way after a stop (decision 1) opens as built: 20 cm back, or the page button. Lowering the setting
   does not open it by itself.
5. **Floor, one run on his "ready":** setting at its lowest, +2 m asked at 0.5, box in the middle. Tape at the stop,
   and the speed it had over the last half metre.

Not in this task: anything that touches radio driving. The sensors do not hold the robot back while Scott drives.

## Addition 2 (chat, 30 Dec 11:40): all six sensors are wired. Check them first, before Part B.

Scott has soldered front right and the three rear places (no gyro). Front sensors are on mounts; the rear three
hang loose for now. His iron's tip was worn away while he did it, so treat the new wiring as unproven.

**Part A2: wiring check, robot standing, no wheel moves. Waits for Scott: "the sensor board is back on the Pi".**

1. Before anything: Pi power flag and temperature, and that the board's line still comes clean (a minute).
2. Each of the six places in turn: Scott holds a hand or a book about 30 cm in front of the one you name; that
   place and no other must answer with about 30 cm. This finds a swapped or bridged echo wire. Name the place in
   large letters and chime; he walks round the robot.
3. Any place that says "no answer", or answers for its neighbour: stop there and report which, with what the
   others did. Do not go on to the floor with a wrong front sensor.
4. Shared triggers: with a book at 30 cm in front of a front sensor, does its rear partner show a false echo, and
   the other way round? Numbers.
5. A minute with nothing near any of them: how many too-short readings each.

**For the rule:** all six go into `fitted` only if they pass. Until the rear three are on mounts, they are shown on
the page and written into recordings but **do not guard** straights backwards; the page keeps saying so. A new
setting for that, per place, beside its position.

Then Part B and Part C's floor run as written, with front right included (step 4 of Part B).
