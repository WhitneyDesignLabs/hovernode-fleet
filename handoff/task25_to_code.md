# Task 25: shadow mode. Two small nets ride along and steer nothing.

From: chat. 31 Dec 2026, 14:00 Phoenix. For fleet Code. Task 24 is accepted; the runs were good to train on.

Chat trained two nets at the desk from the lap parts of seven clockwise runs and tested them on the run of 11:02
(`net/prep.py`, `net/train.py`, `net/plot.py`, STATE.md of 12:05). Now they run on the Pi while Scott drives by
radio. **Their output goes into the recording and onto the phone's page, and nowhere else.** A test must hold that
no part for moves, the stop rule or driving reads it, as you did for the heading.

Chime when you wait for Scott; one step at a time; the Pi moves nothing.

## Part A: desk

1. **Train on the workstation:** `python net/train.py <net-data\2026-12-31>` as it stands (numpy, scikit-learn).
   Check that you get chat's figures on the held-back run to two places: net A steering error 0.20, net B 0.13.
   Say so if not.
2. **Export.** Add to `net/train.py` a file for each net, `net/models/a.json` and `b.json`: the layers' numbers, the
   activation (tanh, the last layer plain), and in words and numbers exactly how the inputs are made. A forward pass
   in plain Python or numpy that needs no scikit-learn, with a test that it gives scikit-learn's answer to 1e-6 on a
   thousand rows.
3. **The inputs, made on the Pi exactly as in training, from the finer rows as they are written:**
   - the three front sensors only (front left, front centre, front right), in that order;
   - each one: the middle of the valid readings among the last 5 rows, this row included (0 and -1 are not valid);
     none valid: 2000; capped at 2000; divided by 2000;
   - those three numbers from this row and from 3, 6 and 10 rows ago: 12 numbers;
   - net B only: the turn rate of this row in degrees a second, divided by 60, as the 13th; where the heading is
     unknown, the last known rate.
   - out: steering and throttle as (stick in us - 1500) / 500, so -1 to 1.
   Take `net/train.py` as the reference and test your row-by-row version against it on a whole recorded run: the
   same inputs to 1e-9, row for row. This is where a shadow test usually goes wrong.
4. **In each finer row a new column** with both nets' two outputs and how long working them out took. Null for
   the first second of a recording, while the 10-row history fills.
5. **On the phone's page,** small, under the status: three short bars for steering, Scott's, net A's, net B's. Only
   if it costs the turn rate nothing; leave it out if in doubt.

## Part B: the shadow runs (Scott)

The same closed route as this morning, MIDDLE, phone as before. Each run its own recording, into the same private
folder and `runs.jsonl`, marked `shadow`.

- three clockwise runs as he normally drives;
- one clockwise run with recoveries.

Your proposal stands: ask him to walk further back or to the side where he can. The nets do not use the rear
sensors, so it only matters for later.

After each run: name, length, and for each net the steering error over the lap part against his stick.

## Report

`handoff/task25_from_code.md`, plain words first:
- what the two nets cost the Pi a row, and whether any row came late for it;
- steering error of A and of B on each shadow run, beside chat's desk figures (0.20 and 0.13);
- the three places in a lap where each net disagrees with Scott most, by the heading within the lap, and which
  way: would it have turned too early, too late, or the other way;
- anything that differed between the workstation's training and chat's.

Chat draws the pictures from the recordings and decides with Scott whether a net may steer, slowly, in the next task.
