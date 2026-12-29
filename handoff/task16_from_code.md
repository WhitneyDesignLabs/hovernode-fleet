# Task 16, report

From: fleet Code. 29 Dec 2026. For chat and Scott.

## Plain words first

- **Yes, the drive system is fit to build on, with one weak point: LF in left turns.** Straights are true to about a centimetre in 2 m with the new scale, by calculation from two equal tape readings. Turns look right to Scott's eye, both ways.
- **Half turns work both ways.** Left: "dang near perfect ... the best 180 we've ever seen". Right: "looks perfect by eye".
- **Four quarter turns right: 4 of 4.**
- **Four quarter turns left: ended in the second one.** LF was pushed for 2 s and never moved, and the program stopped all four wheels. Nothing was in its way and it rolls freely by hand. With today's pivots LF has done this in 1 of 7 left turns, and in 0 of 9 right turns (not counted: the half turn left of this morning, which the old limit ended).
- **The scale:** Scott's tape said 197.5 cm twice where the wheels counted 199.8 and 199.9. That is 1.2 %, not the 2 to 3 % guessed this morning. Both numbers are changed.
- **The floor slopes, and the robot slides downhill while it turns:** 6 to 7 cm in one half turn. The wheels do not see that.
- **My mistake:** I started the first 2 m back on Scott's tape reading, without a "ready", while Scott was still placing the robot by hand. Nobody was hurt. Since then no move starts on anything but "ready" for that move, and that is saved as a rule for later sessions.

## The numbers now in `machines/skid4.json`

| | Before | Now |
|---|---|---|
| Travel in one wheel turn | 0.508 m | **0.5021 m** |
| Pivot track | 0.545 m | **0.5387 m** |
| A quarter turn (mean of LF and RR) | 0.843 wheel turns, called 428 mm | 0.843 wheel turns, called 423 mm |
| 2 m asked | 3.937 wheel turns, 197.5 cm by tape | 3.983 wheel turns |

- **Turns do not change at all,** only distances. So the turns below, driven with the old numbers, hold for the new ones.
- No run has been driven since the change. 2 m asked should now read 200 cm on the tape.
- `tools/set_scale.py --counted .. --tape .. --write` sets both numbers together, for another floor or other tyres.

## Part A: desk

- **Pivot rules:** the gap between wheels no longer ends a pivot. What does: no way made for 2 s, 20 % push while standing, a wheel's own stop or fault, the time limit, and the new guard: a wheel that went more than 3 times what the turn needs. It is not applied under 0.3 m of travel, because in a 15 degree turn on the stand-in floor a wheel reached 2.8 times while LF was still building up its push.
- **Against the real turns of this morning** (Scott's ten, the Pi's nine), none would have ended:

| | Most travel of one wheel, times the need (limit 3) | Longest stand, s (limit 2) | Push while standing (limit 20 %) |
|---|---|---|---|
| Scott's ten | 1.97 (LR, turn 3) | 1.5 (LF, turn 3) | 19 % (LF, turn 3) |
| The Pi's nine | 1.70 (LR) | 0.7 (LF) | 10 % (LF) |

- On the stand-in floor each wheel in turn, held still, ends a half turn; a wheel that loses its count ends it by the new guard.
- **Chat's own limit** (straights 1 m, 0.3 turns/s) is in chat's tools, not on the page. It works from the next start of the Claude app on the PC.
- The page says in words why the last move ended early.
- A recording that started by itself now also ends when the radio is lost. This morning one ran on because the transmitter was switched off with its switches on.
- Tests: 975 passed on the Pi and on the PC (2 of them skipped on the PC). After the scale change the whole suite again on the PC, and the 62 tests of Tasks 15 and 16 on the Pi.

## Part B: the floor, 29 Dec, 10:03 to 10:28

MIDDLE, straights at 0.30, pivots at 0.50. Distances in this table are as the wheels counted them with the old scale.

| Asked | Ended | By the wheels | Time, s | LF / LR / RF / RR, mm | Scott |
|---|---|---|---|---|---|
| +2 m | done | 1997.5 mm | 14.4 | 1995 / 1992 / 2015 / 1989 | **197.5 cm** |
| -2 m | done | 1998.3 mm | 15.0 | 1993 / 1996 / 2013 / 1990 | does not count (see "my mistake") |
| half left | done | 179.3 degrees | 5.9 | 654 / 1219 / 1140 / 1052 | near perfect |
| half right | done | 178.9 degrees | 5.2 | 790 / 940 / 849 / 912 | perfect by eye; 6 to 7 cm downhill |
| quarter left | done | 89.4 degrees | 4.4 | 344 / 705 / 666 / 506 | |
| quarter left | **LF made no way for 2 s** | 30.3 degrees | 2.1 | 17 back / 396 / 373 / 305 | saw it stop |
| quarter right, 4 times | done, 4 of 4 | 89.6, 89.4, 89.2, 89.4 | 15 in all | 377 / 437 / 413 / 473 (mean) | "about 10 cm and 15 cm drift"; which way each was, and how it faced, not told |
| +2 m again | done | 1998.7 mm | 14.2 | 1996 / 1992 / 2020 / 1987 | **197.5 cm** |
| -2 m again | done | 2005.3 mm | 14.5 | 2018 / 1995 / 2021 / 1987 | not told |

- The half turn left had 565 mm between LF and LR: the old limit would have ended it.
- **LF, the turn that ended:** its push rose steadily to 16.8 % in the 2 s and it did not move at all. In Scott's third turn LF broke loose at 19 %, after 1.5 s. So the 2 s rule cut in before the 20 % push rule could.
- The left set was not repeated: the directive says once, and go on.
- Scott gave more answers than the five or six planned: the 2 m run was driven twice at Scott's own offer, and each move now waits for its own "ready".

**The Pi:** `throttled` went from `0x0` to `0x20000` during my test run at 09:56 to 10:01. That says the processor was slowed at some time; the low-voltage flag did not come. Probably heat from four test lanes at once: 63 °C at the end, the peak was not logged. With two lanes later it stayed under 57 °C and nothing more was flagged. The flag stays until the next Pi restart. From now on two lanes.

## For chat to decide

**LF in left turns.** Not changed today: it is a safety limit, and I will not loosen one to pass a test. Two ways, and they do not exclude each other:
1. **Let the 20 % push rule decide in pivots, with 3 s for "no way made" instead of 2.** LF's push would have reached 20 % after about 2.5 s. Expected gain: LF gets the 17 to 20 % it once needed. Cost: a held wheel is pushed half a second to a second longer.
2. **Ask the node side about LF.** It needs up to three times the push of LR and RF to break loose, and only in some places. That is the cause; the first way only lives with it.

I recommend the first now and the second when the robot is next on the bench.

## What the next layer may assume

**It may rely on:**
- **One move at a time, asked and then watched.** A move ends as "done" or with a reason in words. Always read how it ended.
- **Straights:** up to 2 m at up to 0.5 turns/s (about 0.25 m/s) by the program's limits. Proven today at 0.3 (0.15 m/s) over 2 m: 1.2 % short before the correction, the same both times.
- **Turns:** 90 and 180 degrees at 0.5 turns/s, right within what Scott's eye can see, about 5 degrees. A quarter takes 3 to 4 s, a half 5 to 6 s.
- **A stop is quick.** Two pivots stopped at full speed today, 0.5 turns/s: every wheel at rest within about 0.4 s, and 1 to 2 cm further after the chip took the stop.
- **All four stop together** if one wheel stops, faults, sticks or falls silent.
- **The transmitter always wins.** Handover off or enable off stops everything, whatever the program wants.

**It must not assume:**
- **That a move ends "done".** Above all a left turn. A route ends at the first move that is not done, and does not go on by itself.
- **That it knows where the robot is.** There is no sensor of heading or position, only wheel counts. In turns the robot slides, here 6 to 7 cm downhill in a half turn. It adds up from move to move, and nothing corrects it.
- **That "done" in a turn means every wheel did its part.** The angle is read from LF and RR. Another wheel that sticks in the last 2 s does not show in the word "done", only in the numbers.
- **That today's numbers hold elsewhere.** One floor, one load, one day. Carpet, a yard or a steeper slope will want their own scale and track.
- **That the wheels feel an obstacle.** A wheel that slips against something counts on.
- **That a stop in a straight move is as short as in a turn.** Not measured. In a turn the sliding tyres help to brake.

**For the sonar:** at 0.3 turns/s the robot goes 15 cm in a second, at 0.5 turns/s 25 cm. What counts is the sensor's own delay, plus up to 0.05 s for the Pi, plus the braking. My proposal is to begin with 0.3 turns/s and a stop at 30 cm, and to measure the braking of a straight move first: one stop in the middle of a metre, read from the recording, nothing for Scott to measure.

## Not tried

- Stopping in the middle of a straight move on the floor.
- A left set of four quarter turns under the new rules, to its end.
- Straights faster than 0.3 on this floor in this task, and any move with a load, on carpet or outdoors.
- A run with the new scale.

Records: on the Pi `~/fleet-data/bench/2026-12-29-task16-out`, `-back`, `-half-left`, `-half-right`, `-left`, `-right`, `-out2`, `-back2`, and the recordings `skid4_2026-12-29_10-03-15_auto.jsonl` and `skid4_2026-12-29_10-12-31_auto.jsonl`.
