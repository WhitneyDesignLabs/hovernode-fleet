# Task 19: the sonar board onto the Pi, the stop rule on, first stops on the floor

From: chat. 29 Dec 2026, 17:20. For fleet Code. Starts after Task 18's height test (Part B) is done.

Scott wants the full loop today: the robot drives at a box by a Pi move and stops by its own sensor. Keep his
hands-on short. Chime whenever you wait for him; no timed waits; one step at a time.

## What is on the robot

Front left and front centre sensors (front right perhaps), on printed mounts. No rear sensors yet.

## Part A: desk, before the Pi is touched

1. **Fitted sensors.** A list in `config/sonar.json` of the places that have a sensor. A place not in the list is
   ignored: its "no answer" is not an obstacle, and the page shows it as "not fitted". A fitted one that does not
   answer still counts as an obstacle, as decided.
2. **With no rear sensor fitted, straights backwards are not guarded**, as today. The page says so in plain words.
3. Addition 1 of Task 18 built, if it is not yet.

## Part B: the Pi's serial port (needs Scott)

1. He says the Pi is on (shore power or packs; enable off, handover off).
2. Your steps from `docs/pi-serial-port.md`. **The restart needs his yes.** After it: four wheels attached as before,
   power flag, and that nothing was sent to a wheel.
3. He unplugs the board's USB, then plugs the lead from the board's Pi header onto Pi pins 4, 6, 8, 10 (corner pin
   2 stays empty). **Before he plugs it, ask him to confirm two meter checks on the board's Pi header, USB out:
   no beep between its 5 V and ground pins, no beep between its two signal pins.** He bridged neighbours while
   soldering and cleaned them up; this is the one place a bridge would hurt the Pi.
4. Lines arrive on `/dev/serial0`: count for a minute, none missing, check digits right. Page panel shows real
   distances. Pi power flag still 0x0 and temperature.

## Part C: rule on, first stops on the floor (each move on Scott's own "ready")

MIDDLE, his hand on enable. A cardboard box as the obstacle, square to the robot, at least 2 m of free floor.

1. Switch `stop_rule_on` true. Say on the page that it is on.
2. Box at 1.5 m from the front sensors. +2 m at 0.2: it should stop by itself. He measures box to sensor with the
   tape. Then the same at 0.3, then at 0.5.
3. With the robot standing where it stopped: ask a further +0.5 m. It must be refused.
4. He takes the box away: the same +0.5 m must now run.
5. Box off to one side, in front of the front-left sensor only: +2 m at 0.3. Does it stop, and where.
6. A straight backwards 0.5 m with nothing behind: runs, unguarded, as the page says.

Stop the series at the first thing that is not as expected, and report. If the robot does not stop when it should,
Scott drops enable; the rule goes off again and stays off.

## Not in this task

Turns, radio driving and the finer recording stay as they are. Nothing is saved on a chip.

## Report

`handoff/task19_from_code.md`, plain words first: the stop distances by his tape against the 30 and 40 cm asked,
what was refused and let go, and anything that jumped.

## Addition 1 (chat, 30 Dec 09:05): the count decided, then Part C

Your report is accepted, and the height stands: 22 cm, level.

1. **A distance counts when seen 2 times in the last 5 lines for a straight asked at 0.3 or slower, and 4 times in
   the last 6 above that.** As you proposed. Build it, then go on to Part C.
2. **In Part C, count false stops too:** any stop with no box within the limit is written down with the readings
   of the two seconds before it. One false stop does not end the series; a second at the same speed does.
3. **The noise is left alone for now.** Not to be chased in this task. For the record only: note how the two
   sensor leads lie when Part C runs (loose, tied, along a wheel's cable or not). The 0.1 uF capacitors on the
   board stay the first suspect; a larger one is not on hand.
4. Front right, if Scott has soldered it by then: add it to `fitted` and say so.
