# Task 23, report: the phone's heading in the recording, and the closed route (30 Dec, 18:40)

## The closed route, plain words first

- **Driven and recorded: four laps to the right, 46 m in 157 s, one file, the heading known in 1771 of 1772 rows, no gap.**
- **The phone's heading ended 2 degrees from what the route asks for:** 1082.0 to the right instead of 1080. In the 2 degrees is also how exactly Scott lined the robot up.
- **The wheels alone cannot do this.** Reckoned as for our moves they say 1214, 134 too many; with the measured track of 40 cm 1311.
- **The distance sensors' false short readings grew with the phone's Wi-Fi traffic.** Standing still, a line with at least one: 12 to 17 % without the phone, 49 to 53 % with it.
- **By Scott's eye the robot stood within a couple of inches of the mark, left or right he does not remember, and within a degree or so of its first direction.** So the
  heading is as good as can be judged by eye, and **the place reckoned from it, 0.9 m off, is wrong by about 0.9 m in 46 m (2 %)**: most likely the wheels' slipping in turns, not the phone.
- At the end he shifted the robot to and fro a few times to get it onto the mark; that is in the recording.

| | |
|---|---|
| File, private | `hovernode-private\pi-2026-12-30-t23\skid4_2026-12-30_18-28-32_auto.jsonl`, 1.1 MB, 177 s, the last 20 standing |
| Finer rows | 1772, longest step 0.12 s, recorder lost 0 |
| Rows with heading unknown | **1**; gaps 0 |
| Heading at the end, phone | **-1082.0** (+ is left) |
| Should be | **-1080**: four laps to the right are -1440, and the two half turns, one on the way and one on the mark, both came out to the left: +360 |
| Wheels' own heading, as for our moves (LF and RR, track 0.5387) | -1214 |
| Wheels' own, all four, track 0.5387 / 0.40 | -974 / -1311 |
| Track with which all four wheels would give -1080 on this drive | 0.486; it fits this drive only |
| Place at the end, reckoned from the phone's heading and all four wheels | 0.9 m to the right and 0.2 m ahead of the start; with the wheels' own heading 2.0 m off (0.40) |
| Clock match | 9.3 ms in the header, 9.6 at the end |
| Age of the heading in a row | 172 ms in the middle, 300 at most in 99 of 100 |
| Sensor lines | 1685 of 1686; with a false short reading 591 of 1681, 35 % (FL 193, FC 182, FR 203, RL 89, RR 83) |
| Wheels, forward in m | LF 51.7, RF 42.7, LR 50.1, RR 40.7 |
| Power | 0x0, 47.8 degrees at the end |

- Lap count from the path itself: it passes both long sides of the loop four times.
- **Left front wheel:** it counted to the end, 3 % more than LR; RF is 5 % more than RR, so nothing points at LF.
- **Part B as it was done:** the turn of 328 counts by hand was **not** made: Scott had bolted the wheel down and decided to go. Before that LF had kept pace with LR driving onto the mark (339 to 330
  counts forward, 189 to 185 back). **The packs were not metered**, his decision too. The phone: strapped on, its clock good to 7 ms, 0.02 degrees of drift in 56 s.
- Drawing it: date the heading by its age, and the counts by theirs (`a`). At up to 63 degrees a second, 172 ms are 11 degrees.

**The false readings and the phone.** It first sent ten times a second. I set it to four before the drive: standing still 43 % before and 31 % after it, but over 20 and 15 s only, so little is
proved. The heading loses nothing by that, only each row's angle is older. What would help more is the sensor board's own supply (parked), or taking the middle of several lines when drawing.

---

# Part A, as built

- Tried on the PC first, with stand-in wheels and a made-up phone; on the Pi since 18:21.
- The phone's page is now served by the fleet program itself, at `https://<pi>:8443`. The fleet page is as it was.
- Every finer row says how far the robot has turned since the recording began, or that it is unknown.
- **Nothing that moves the robot knows of the heading.** A test holds that: the parts for moves, stop rule and driving do not mention it.

## In each finer row: `y`

`"y": [degrees, degrees a second, age in ms, gaps]`

| | |
|---|---|
| degrees | turned since the recording began, **+ is left** seen from above. It goes on past 360: four laps to the left are about 1440 |
| degrees a second | the last reading |
| age | how long before the row that last reading was taken |
| gaps | how often half a second or more passed with no reading at all |

- **The angle belongs to the moment `m` minus the age, not to `m`.** Mind this when drawing: at a made-up steady turn of 20 degrees a second the angles fitted to 0.014 degrees
  dated so, and to 0.8 taken at `m`.
- **Unknown** (nothing for half a second): the first two are null.
- **A gap** loses what was turned in it. The angle goes on from where it was, so after a gap it may be off by any amount. Start tapped again counts as a gap too.
- **A Wi-Fi that stalls loses nothing:** the page keeps about 50 s of readings and sends them later. The rows of the stall stay unknown, the angle after it is right.
- If the phone starts after the recording, zero is the first row with a heading; `from_s` in the last line of the file says when that was.
- The last line also has `rows`, `unknown_rows`, `gaps`, `gap_s` and the last angle: the numbers Part C asks for.

## The clocks

- Every post of the phone is a round trip; the shortest of the last minute counts, and the match is good to half of it. The header holds it as `clock_good_to_ms`, the last line
  again. On the PC with itself: 0.3 ms. With the real phone over the Wi-Fi: 7 to 10 ms.
- Not in that number, and not to be seen from the Pi: how long the browser itself holds a reading before it hands it over.
- If the phone is not running when the recording begins, the header says null; the last line then has it.

## The view from above

Top right a small arrow: up is the way the robot faced when the recording began, under it the angle with "left" or "right". With gaps it says so in yellow. Unknown: the word
UNKNOWN in red, no arrow. If the program itself falls silent it goes to UNKNOWN too.

## Tests

All tests pass on the PC; 31 of them are for the heading. Also tried: the real page in a browser with made-up sensors, and the whole chain for 100 s
with a pause of 3 s in it: 1 gap of 3.04 s counted.

## Where things are

`hovernode_fleet/heading.py` and its two pages (moved there from `bench/phone_heading/`, so there is one copy; alone on a PC: `python -m hovernode_fleet.heading`), `config/heading.json`
(the port; null switches it off), `tests/test_task22.py`. If the page cannot start, the fleet program says so in its log and runs as before.

After the route Scott drove to the charging place (`skid4_2026-12-30_18-34-36_auto.jsonl`, same folder). Pi shut down properly at about 18:37, all records of the evening on the PC and compared; packs to the charger.
