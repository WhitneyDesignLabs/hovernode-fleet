# Task 20, report: the desk parts (the floor parts are still open)

## Plain words first

- **A way that an obstacle stop closed now stays closed** until the robot has gone 20 cm the other way, or Scott presses "Open the way forwards" on the page. That nothing is seen any more, standing, or a turn does not open it. A lower setting does not either.
- **"How close" is Scott's to set,** with a slider on the page or with a dial on the transmitter. Whichever was moved last counts, and the page says who set it. Every start of the program begins at 30 cm. Chat can read it, not set it.
- **A straight move slows down for what is ahead** and creeps the last stretch at 0.2, instead of running at full speed until it is stopped.
- **5 cm is honestly within reach at 0.2,** by the figures. Before the slider goes that low, one tape reading is missing: how far tyres or crate stand out in front of the sensors.
- Only tested against stand-ins and this morning's recorded readings. Not on the Pi, no wheel has moved.

## For chat to know or decide

1. **The dials are not within the first eight channels, but on 9 and 10.** In all recordings these are the only two that stand at odd values, still to 1 us within a drive (1308 to 1337 and 1133 to 1200 on different days). **Proposed and set: channel 9; 10 stays free.** Which of the two knobs that is shows when Scott turns one.
2. **The lower end of the slider.** The distance counts from the sensors, as the tape has so far. What stands out beyond them comes nearer than that. So the lower end is 5 cm plus what stands out (`overhang_cm`); **while that is not measured it is 20 cm,** the nearest the robot has stood to a box so far.
3. **The setting is where the robot stands at the latest, not where it usually stands.** With the usual delay it stops about 5 cm earlier: set to 5, some 10 cm on the stand-ins. If Scott wants to be nearer than that, the delay has to come down (Task 17, a line after each firing), not the setting.
4. **At 30 cm it now stops a little earlier than this morning:** the stop is asked at 36.6 cm instead of 30, because the worst case is counted in.

## The figures

What the robot still goes at worst, after something comes to this distance:

| Speed | Must be seen | Delay at worst | Runs on (most seen) | Together |
|---|---|---|---|---|
| 0.2 (11 cm/s) | 2 of 5 | 0.47 s | 1.4 cm | **6.6 cm** |
| 0.3 (15 cm/s) | 2 of 5 | 0.47 s | 2.8 cm | **9.9 cm** |
| 0.5 (really 0.45, 22 cm/s) | 4 of 6 | 0.68 s | 5.2 cm | **21 cm** |

- 0.47 s was the figure for two lines. Four of six takes two lines more: 0.68 s.
- The count goes by the speed of now: a move asked at 0.5 that has slowed to 0.3 or less counts as a slow one.
- It starts to slow down 0.9 s earlier than it must, because readings and wheels lag. With less the stand-ins still ended from full speed.
- When the way is free again it speeds up as gently as at a start.
- Something that is suddenly there nearer than the last column cannot be stopped for in time at that speed. That was so before too.

**This morning's eleven recorded drives through the new rule, as if each had gone forward at 0.5:** at 30 cm it stops the box drives at 35 to 38 cm on the sensor; in the half metres with the way free it neither stops nor slows. The quiet 6 minutes from the height test: no stop, no slowing.

## What was built

- `config/sonar.json`: for each sensor sideways, angle and height (null: not measured), what stands out, the dial's channel. The code assumes no layout. The numbers are on the page and in the first line of each recording. The old two distances are gone.
- Recording: in the finer rows the value in force, who set it, the speed a move is held to, and ten channels instead of eight, so that both dials are in. The finer rows are still off; without them the channel lines hold the dials, and each change and each start of a straight is written with the value.
- `bench/floor_moves.py --set close` for Part C step 5. It refuses unless the setting is at its lowest, says how fast each 10 cm of the last half metre was, and sends STOP itself 2 cm before the set distance if the rule fails.
- All tests pass on the PC, 32 of them new.

## The note about the turned-out sensor

**It fits partly.** The box's right edge was 6 to 7 cm left of the sensor, so no part of its flat front ever stood square in front of it: what came back can only have been an echo from the edge. Such an echo is weak, and it was gone from one reading to the next, both times at 30 cm. Not explained by this: why just at 30 cm, and why the box was 4 to 8 cm nearer than the sensor said. An edge 6 to 7 cm to the side makes only about 1 cm of that.

## Part A2, the wiring check (30 Dec): five of six pass, rear left's wire is dead

- Pi: 0x0, 33 to 39 °C. The board's line in a quiet minute: 571 lines, 0 garbled, 0 missed.
- **Rear left: no answer, in every line.** The other five answer. Stopped there, as asked.

| Place | No answer | Nothing | Under 40 cm | Middle (least to most), cm |
|---|---|---|---|---|
| front left | 0 | 0 | 0 | 48 (47 to 49) |
| front centre | 0 | 0 | 1 | 48 (36 to 50) |
| front right | 0 | 118 | 6 | 121 (18 to 126) |
| rear left | 571 | - | - | - |
| rear centre (hung loose) | 0 | 1 | 60 | 60 (16 to 202) |
| rear right (hung loose, something 10 cm in front) | 0 | 0 | 571 | 10 (6 to 10) |

This first minute is not step 5: things stood near.

- **The sensor is good, the wire is not.** Scott swapped plugs with the power on: the sensor from rear left answers on the rear centre wire, a
  working one on the rear left wire stays silent. A first swap had caught rear right instead of rear left; the recording showed it. The board
  never restarted and lost no line meanwhile.
- **Scott's decision: no more work on that board.** The sensor on the rear centre wire goes to the left rear corner; the rear centre place stays empty.
- Built for it, in `config/sonar.json` for each place: `guards` (false: shown and recorded, holds no move back) and `wire` (hangs on another place's
  wire). The page says both. All tests pass on the PC, five new ones.
- `bench/wiring_check.py`: steps 2 and 5.

**Step 2, each place by itself (book or hand held by Scott, 57 lines each):**

| Held in front of | It read, cm | The others |
|---|---|---|
| rear left (rear centre wire) | 17 | none |
| front left | 20 | none |
| front centre, book | 20 | front left 21 and front right 22 saw the same book |
| front right, book | 18 | front centre 22 saw the same book |
| front centre, flat hand close to it | 4 | none: so the three front wires are neither swapped nor bridged |
| rear right | 18 | none |

So at about 20 cm one book in the middle is seen by all three front sensors.

**Step 4, shared triggers: no false echo.** With something under 25 cm at one, its partner at the other end showed under 43 cm: front centre 0 of 83
lines, rear left 0 of 178, rear right 0 of 119, front right 1 of 61 (a single 42 cm). Front left has no partner now.

**Step 5, a quiet minute in a small room (nearest things 80 to 155 cm away):** 571 lines, 0 garbled, 0 missed, 0 "no answer" from the five. Under 40 cm:
front left 0, front centre 1, front right 2, rear left 0, rear right 2, always one line alone. By the rule (2 of 5, or 4 of 6) nothing under 79 cm
ever counted.

**New to know:** seven lines of the 571 hold wrong, too short distances, each time at both sensors of a trigger pair. In six of the seven both
show the same one to within 2 mm (169 and 169, 259 and 259, 490 and 492, 425 and 425 ...); in the seventh 254 and 740. Two real echoes would not agree like that: something ends both echo pulses at
the same moment. Front left, whose partner's wire is dead, had none. The cause is not found; the rule takes no notice of single lines.

**In the settings now:** front left, front centre and front right guard. Rear left (on the rear centre wire) and rear right are shown and recorded, and do
not guard: rear left is only zip-tied. The rear is to have its two corners, turned out by 20 to 25 degrees (Scott).

## Open: the floor

Waiting for Scott: "front left is moved", with these by tape:
1. sideways from the robot's centre line to each sensor, and the angle if one is not straight;
2. from front left to the outer face of the left tyre;
3. how far the foremost part of the robot (tyre or crate) stands out in front of the sensors;
4. front right, if it is on: the same.

Then: settings, the Pi restarted with this version on Scott's yes, one look at which knob is channel 9, Part B, Part C step 5.
