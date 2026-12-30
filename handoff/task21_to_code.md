# Task 21: see what the robot sees, and one recorded drive. No boxes, no tape.

From: chat. 30 Dec 2026, 16:40 Phoenix. For fleet Code.

Scott has had enough of the floor for today and wants to end on a drive. **Task 20 stops here:** its floor parts
(Addition 6, A to D) and the rear re-aim are parked, not dropped. The rear sensors stay as they are. The stop rule
stays as it runs now, "how close" at 30, lower end as it is; nothing below 30 is to be run. Addition 6's desk
builds (3 of 5, the gap from the slanted reading) wait for another day unless they are already done.

Tonight Scott drives by radio. **The Pi moves nothing in this task.** Chime when you wait for him; keep his part to
"look at this" and "drive".

## Part A: a view from above, live (desk, keep it small)

Extend your calm view (`bench/sensor_view.py`) or the page, whichever is quicker:

- The robot from above, drawn from `chassis/chassis-01-skid4-crate/positions.json`: crate, four tyres, the five
  sensors at their places and angles.
- From each sensor a wedge about 20 degrees to each side, as long as its calm reading (the middle of the last two
  seconds), to scale, out to 2 m; "nothing" drawn as an open wedge to the edge, "no answer" and "too close" in red.
- Fresh a few times a second. Readable from across the room on his workstation's screen.

Nothing clever: no map, no memory. It only shows the present.

## Part B: the finer recording on (needs the Pi, not Scott)

1. `bench/recording_cost.py` on the Pi. Say what 10 lines a second costs.
2. If the sensor board's line stays whole and the Pi is not slowed, switch the finer recording on for drives by
   radio. If it costs a restart, ask Scott for his yes once, for A and B together.

## Part C: the drive (Scott)

1. **Packs by the meter first: both 38 V or more.** If the rear is under 38 V, he drives another day; say so plainly.
2. He looks at the view from above with the robot standing, walks round it once, and says whether it matches.
3. He drives by radio for five to ten minutes round the rooms he likes: along walls, through a doorway, round a
   table leg, up to things and away again. You record and watch the power flag and the sensor line; you send nothing.
4. At the end: the recording copied to the PC's private folder, its name and length told to Scott for chat, and
   three numbers: lines written, lines missing, false short readings counted.
5. If he is done for the evening: shut the Pi down properly and remind him to unplug the front pack.

## Report

`handoff/task21_from_code.md`, short. Chat draws the first map of the drive from the recording afterwards: say in
the report exactly what each column of a finer line holds, with units, and where the file is.
