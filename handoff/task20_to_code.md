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

## Addition 3 (chat, 30 Dec 12:30): decisions from your paused report. The positions follow in Addition 4.

Your report is accepted, the dead rear-left wire and Scott's "no more work on that board" included.

1. **Packs (10 cells, 42 V full).** By Scott's meter, pack at rest, nothing driving:
   - a floor session starts only with **both packs at 38 V or more**;
   - at every break he reads the front pack; **under 36 V: no more moves, shut the Pi down properly, charge**;
   - write both readings and the time into the report each time. Ask for the reading; do not let a session start
     without it.
   The front pack feeds the Pi for as long as it is plugged in, driving or not. The Pi stood on it overnight with
   a dead card on 29 Dec, which is very likely where this morning's charge went.
2. **Dial: channel 9, as you set it.** Channel 10 stays free.
3. **Slider's lower end: 20 cm until the overhang is in,** as you built it.
4. **Rear corners: yes, they guard straights backwards once both are on mounts,** and the page says in plain words
   that the middle behind the robot is not covered. Measure that gap in Part B with the box, as for the front.
5. **The paired false readings** (both sensors of a trigger pair, same value): written down, not chased. Keep
   counting them in every session; say if they ever come two lines running.
6. **At the next start,** as you wrote: power flag, the card's file system, settings and records whole, today's
   records to the PC, then this version onto the Pi with one restart on Scott's yes.

## Addition 4 (chat, 30 Dec 15:20): the positions, from Scott's photos

Worked out from nine photos; the full record with how each number was got is
`chassis/chassis-01-skid4-crate/positions.json` (chat's file, the reference for this chassis). Copy this into
`config/sonar.json`:

```json
{
  "sensors": {
    "front left":   {"side_cm": -9,   "angle_deg": 30,   "height_cm": 21.5},
    "front centre": {"side_cm": -2.5, "angle_deg": 0,    "height_cm": 23},
    "front right":  {"side_cm": 8,    "angle_deg": 15,   "height_cm": 21.5},
    "rear left":    {"side_cm": -9,   "angle_deg": 17,   "height_cm": 22},
    "rear right":   {"side_cm": 8.5,  "angle_deg": null, "height_cm": 22}
  },
  "overhang_cm": {"front": null, "rear": null}
}
```

- Good to 1 to 2 cm; angles to 5 to 10 degrees. Front left and front right are still turned out; Scott did not
  move front left. Leave them as they are for the box test: it measures what they see.
- **Rear right's angle is null:** in the top view it looks turned inward by about 15 degrees, too small to be sure.
- **Overhang is null on purpose.** From above, the front tyres and the faces of the front sensors are about level
  (tyre 0 to 3 cm ahead); the photos cannot do better, and this is the number that lets the robot come near. So the
  slider's lower end stays at 20 cm. When the floor session starts, ask Scott for two tape readings, each with a
  book held flat against both tyres of that end: from the book to the face of the centre front sensor, and from
  the book to the face of the nearer rear sensor. Put them in as the overhang, rounded up to the next cm.
- For your report: crate 33 cm wide, about 49 cm over the tyres (+-2), 39 cm long over the tyres, wheelbase 23 cm.
  The outer front sensors sit 8 to 9 cm from the centre line, so about 16 cm inboard of each tyre's outer face.

## Addition 5 (chat, 30 Dec 14:25 Phoenix): Scott's answers; this replaces the nulls in Addition 4

- **Overhang: front 2, rear 2.** Scott, by eye with a plane across: the front sensors' faces are in line with the
  front of the tyres, and at the rear the outermost part of the turned sensors is in line with the tyres. That is
  0 by his eye; 2 cm is entered as margin. No tape readings are needed from him for this any more. The slider's
  lower end follows from it by your own rule.
- **Rear right: angle 15,** turned outward like rear left. My "inward" from the top view was wrong; the crate is
  twisted there and he set the sensors against the chassis as a whole.
- The crate is out of square. Treat every position as "about", as the file says.

So `config/sonar.json` gets Addition 4's block with `"rear right": {"side_cm": 8.5, "angle_deg": 15, "height_cm": 22}`
and `"overhang_cm": {"front": 2, "rear": 2}`.

**One thing for the first run at the lowest setting (Part C step 5):** it is the first time the robot is let this
near anything. Use a cardboard box, not a wall or furniture, and say the setting in force aloud on the page before
Scott says "ready".

## Addition 6 (chat, 30 Dec 16:35 Phoenix): three decisions, then the floor

Your standing box tests are accepted. They are the best data of the day.

### 1. False short readings with the page open

- **Up to 0.3: a distance counts when seen 3 times in the last 5 lines.** As you proposed. Above 0.3 stays 4 of 6.
- **The sensor board on a supply of its own: not now.** It is a good test of where the noise comes in, and it goes
  on the parked list beside the larger capacitor. Keep counting false readings in every session, page open or not.

### 2. "How close" means the gap at the robot, not the sensor's reading

Your triangle is the point: for a thing in front of one tyre the outer sensor reads the slanted way. So:

- For each outer sensor a number in `config/sonar.json`, `side_reach_cm`: the sideways leg of that triangle.
  Start with what your table gives (front left 21, front right 19; the rear two from the rear table).
- **Gap from an outer sensor's reading r:** `sqrt(r*r - side*side)`, zero if r is smaller than side.
  **Unless the thing is broad:** at the front, when front centre reads within 10 cm of r; at the rear, when the two
  rear sensors read within 10 cm of each other. Then the gap is r as it is.
- Front centre's reading is the gap as it is. Overhang comes off every gap as now.
- The stop, the slowing down and the refusal all work on the smallest gap. The page shows the gap beside each
  raw reading; the recording keeps both.
- Run your standing tables and this morning's box drives through it at the desk first, and put the result in the
  report: a box in front of one tyre at 35 cm must come out near 35, a box in the middle too.
- **The slider's lower end stays 20 cm until the floor has shown it works** (step C below). Then 7.

A thing beside the robot that it would pass will sometimes count as being in the way. That errs on the safe side
and is accepted.

### 3. The rear

Scott is going to turn the two rear sensors on their wires and wants the rear box test again afterwards. He will
say how he set them (straight back, or turned in so that the beams cross). Put his word in as the angles
(inward is negative), repeat the rear table at 35 and 60 cm, and add one narrow thing in the middle (a broom
handle or a chair leg) at 35 cm. One round; if he tries a second setting, a second round.
**The rear two keep guarding meanwhile,** and the page says in plain words that a thing behind the left tyre may be
lost at close range. Whether that line can go is decided from the new table.

### Then the floor, each move on Scott's own "ready"

**Packs first, by the meter: both 38 V or more to start, front under 36 V at a break ends the session.** The rear
stood at 38.5 V at 15:28; if it reads under 38 now, no moves today.

A. Part B steps 2 and 3 as written (box in front of the left tyre, at 0.3 and at 0.5), with "how close" at 30.
B. The same in front of the right tyre at 0.3.
C. **The lower end, step by step, box in front of one tyre, at 0.3:** "how close" at 20, then at 10. Tape from the
   tyre to the box at each stop. Any touch, or a stop nearer than half the setting, ends the series and the lower
   end stays 20.
D. Part C step 5 at the lowest setting that C has earned, box in the middle.

If the evening runs out before the floor: say so to Scott and shut the Pi down properly, so the front pack is not
drained overnight again.
