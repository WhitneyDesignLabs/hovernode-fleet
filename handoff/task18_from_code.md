# Task 18, report

From: fleet Code. 29 Dec 2026, completed 30 Dec. For chat and Scott.

## Plain words first

- **Yes, the sensor answers in GPIO mode as delivered,** on 3.3 V, at the first try.
- **It is good:** 19.6 cm at 20, about 51 to 53 cm at 50, 99.5 cm at 100, by Scott's tape.
- **It reads rightly down to about 2 cm. Nearer than that it says "nothing there", the same as an open room.** That was a hole in the obstacle stop as I had built it: a thing touching the sensor would have counted as gone. Closed now: near and then "nothing" counts as "too close", an obstacle.
- **The mounting height (Part B): 22 cm, level. A tyre is not in view at about 25 degrees outward.**
- **Part C:** the finer recording is built and off. It costs the Pi about 4 % of one core and 6 MB an hour more. The serial port steps are in `docs/pi-serial-port.md`.
- No wheel moved in this task.

## Part A: the first sensor

**The chip:** ESP32-S3, MAC ending 2C:F0, not in the node project's register, blank when it came (it restarted by its watchdog about every two seconds, "invalid header: 0xffffffff"; no sign of a supply fault). The sonar program went on at the first try. 9.5 lines a second, none missing. The five empty places say "no answer".

| Test | Readings | Mean | Middle | Lowest | Highest | 0 | -1 |
|---|---|---|---|---|---|---|---|
| Book at 20 cm, 5 s | 47 | 196 mm | 196 | 193 | 206 | 0 | 0 |
| Book at 50 cm, 5 s | 47 | 369 | 510 | **51** | 548 | 0 | 0 |
| the same again, 20 s | 190 | 538 | 527 | 506 | 581 | 0 | 0 |
| Book at 100 cm, 20 s | 190 | 908 | 995 | 566 | 1000 | 0 | 0 |
| Open room, 15 s | 142 | | | 2016 | 2709 | **130** | 0 |

- **At 50 cm, first run:** 15 of 47 readings said 5 to 9 cm, in clusters. In the 20 s right after, nothing changed by us, there were none in 190, and none in the open room. A hand, the tape or a lead near the sensor would fit. Scott was asked and has not said. If it comes back with nothing near, the 0.1 uF capacitors are the first suspect.
- **At 100 cm:** 151 readings within 1 cm of 99.5; the other 39 all said 57 cm. So something else seems to stand at 57 cm, to the side. The same 57 shows in the second run at 50 cm. What it is was not looked up.
- **Open room:** about 3 m free by Scott's guess. 12 of 142 readings were not 0, all between 2.0 and 2.7 m; none short.
- **Book moved in slowly:** falls evenly from 206 mm to about 20 mm. Then, held at the sensor, 0 with some stray 48 and 61 mm and eight wild ones (501 to 1627 mm).

**What this means for the rule:** where two things stand in view the reading jumps between them from one line to the next. The nearer one is the one that counts, and the middle of the last three can hide it when it shows in only one line of five. **My proposal: the nearest of the last three instead of the middle, unless it is a single odd one.** Decided by chat in Addition 1 (seen twice in five lines) and built in Task 19.

## Decisions put in place

- `config/sonar.json`: 30 cm up to 0.3, 40 cm above, with a switch of its own, `stop_rule_on`, which is **false**.
- The panel says that turns will not be watched, and shows "too close" in red.
- **Too close** begins when two readings one after another were under 15 cm and then comes "nothing". It ends when three readings one after another are further off and agree within 10 cm.
- **One thing for chat:** in an open yard, with nothing in reach, no such three readings come after the thing is gone, and that side stays closed. My proposal: also let it go when the robot has driven 20 cm the other way. Decided in Addition 1 and built in Task 19.

## Part B: the height (30 Dec)

- **Front centre at 22 cm, level, snapped on, hands off:** 948 readings in two minutes, none nearer than 88 cm. Then 8.6 minutes with the robot turned round and the room empty: none nearer than 71 cm. So the floor does not come near the 30 and 40 cm of the rule.
- **The lowest height without the floor was not found.** Scott held the sensor by hand at several heights; low down and straight ahead they saw no floor, tilted down they did. The heights were not written down. The crate's wires decide the spot, so 22 cm it is.
- **Front left beside the wheel, about 25 degrees outward by eye:** the tyre does not show. 509 readings between 120 and 121 cm, none nearer.

## Part C: the finer recording

- Off (`config/recording.json`, `rows_a_second` null). With 10, one line every 0.1 s holds the four wheels' counts with their age, their pushes, the first eight channels of the transmitter, and the six distances.
- To get the counts, the Pi asks each wheel for its status (`s`) ten times a second, **only while a recording runs and the Pi is not driving**. That question changes nothing on a node and does not feed its watchdog. The node side has tried this rate, not more, so more is refused.
- `s` is a new line this program can send. It is kept out of the list of allowed reads: only the recording can build it. A node that does not know it, or does not answer for a second, is left alone for 5 s.
- Stand-in distances are never written as data.
- **What it costs** (`bench/recording_cost.py`, on the Pi, stand-in wheels, 40 s, both side by side; not on the real wheels):

| Rows a second | Processor, of one core | Lines read a second | File |
|---|---|---|---|
| off | 9.6 % | 155 | 14.7 MB an hour |
| 10 | 13.4 % | 196 | 20.6 MB an hour |

  A count in a row is 6 ms old in the middle, at most 96 ms in 99 of 100.

## Tests

All pass on the PC (3 skipped there), among them 19 new ones. On the Pi: see Task 19.
