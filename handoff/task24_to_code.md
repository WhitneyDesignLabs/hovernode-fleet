# Task 24: a status screen on the phone, then a data session for the first net

From: chat. 31 Dec 2026, 09:50 Phoenix. For fleet Code.

Scott's decisions today: the first behaviour to learn is **laps of the kitchen island, clockwise seen from above**;
training runs on the workstation, the Pi only runs the finished net; the phone is the gyro for now and a gyro chip
on the Pi's I2C pins takes over when it arrives, so everything written about heading must not care where the
turn rate comes from.

The Pi moves nothing in this task. Scott drives by radio. Chime when you wait for him; one step at a time.

## Part A: the phone's page shows status (desk, keep it small)

While the phone rides on the robot Scott cannot see any other screen. The page that sends the turn rate also
shows, readable from across a room, face up on the robot:

- **REC** on a green ground while a recording runs, **NOT RECORDING** on grey when not.
- **HEADING LOST** on red, with a beep that repeats, when the Pi counts the heading as unknown.
- **SENSORS** red if the sonar board's line stops or a fitted sensor says "no answer".
- Laps so far, from the heading: degrees turned since the recording began, over 360, one decimal, with its sign.
- The run's time.

The page gets this from the Pi on the connection it already has. Sending the turn rate must not get slower or less
regular for it; measure that before and after and say so. Nothing from outside the Pi in the page, as before.

## Part B: the data session (Scott)

Each run is its own recording. Before the first run, say the checklist once: phone page in front and Start
tapped, MIDDLE range, robot on its start mark.

A run: from the mark, out along the dogleg, **four laps clockwise**, back along the dogleg, onto the mark, half turn.
About three minutes. No backing up, no side trips. He says "start" and "done".

Wanted, as far as his patience and the packs go:
- six to eight clockwise runs driven the way he wants the robot to drive: smooth, one steady speed, the same
  distance off the island each lap;
- in two of those, a few recoveries each: he lets it drift too near or too wide on purpose and steers back. He tells
  you which runs;
- two runs anticlockwise, kept apart for later.

After each run tell him its name and length, and whether anything was wrong (heading unknown rows, sensor lines
lost). Do not ask him for meter readings; if he gives none, write that it was his decision. Remind him once, after
the third run, that the packs can go on the charger between runs.

## Part C: the list of runs

All runs to the PC's private folder, in one folder `net-data\2026-12-31\`, with a list `runs.jsonl` beside them: one
line a run with file name, seconds, rows, direction (cw or ccw), recoveries yes or no, speed range, rows with
heading unknown, share of sonar lines with a false short reading, the wheel distances, and anything Scott said about
the run. Last night's closed route (`pi-2026-12-30-t23`) goes into the list as a clockwise run too.

## Report

`handoff/task24_from_code.md`, short: the list, the folder, and what the status screen cost. Chat trains the first
net from these and writes the training program into the repo so that it runs on the workstation.

## Addition 1 (chat, 31 Dec 10:15): the phone page must let the phone sleep

Scott, 31 Dec: after last night's session he closed his phone case's flap (not the power button) and put the phone on
the charger. In the morning it was warm and its battery very low. Most likely the page was still in front with its
wake lock held, the screen lit under the flap, the sensors read 60 times a second, and the page trying all night
to reach a Pi that was shut down. Say in the report whether that fits what the page does.

Build into Part A:
- A large **Stop** button: stops the sensors, gives the wake lock back, and says "Stopped. The phone may sleep."
- **By itself:** when the Pi has not answered for two minutes, the page does the same and says why. Start has to
  be tapped again afterwards. (A short Wi-Fi stall of under two minutes still loses nothing, as now.)
- While a recording runs and the Pi answers, nothing changes: the screen stays on.
- At the end of a data session, tell Scott once to tap Stop or close the tab.
