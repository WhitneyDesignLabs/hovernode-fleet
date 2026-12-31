# Task 23, report: the phone's heading into the recording (Part A done 30 Dec, 18:20; Parts B and C open)

## Plain words first

- **Part A is built and tried on the PC, with stand-in wheels and a made-up phone. Nothing of it has run on the Pi or with the real phone yet;** the Pi was off.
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
  again. On the PC with itself: 0.3 ms. Over the real Wi-Fi: not known yet.
- Not in that number, and not to be seen from the Pi: how long the browser itself holds a reading before it hands it over.
- If the phone is not running when the recording begins, the header says null; the last line then has it.

## The view from above

Top right a small arrow: up is the way the robot faced when the recording began, under it the angle with "left" or "right". With gaps it says so in yellow. Unknown: the word
UNKNOWN in red, no arrow. If the program itself falls silent it goes to UNKNOWN too.

## Tests

All tests pass on the PC; 31 of them are for the heading. Also tried: the real page in a browser with made-up sensors, and the whole chain for 100 s
with a pause of 3 s in it: 1 gap of 3.04 s counted.

## Before Part B, on the Pi (Code, with Scott's yes for the restart)

1. New version onto the Pi, restart. The certificate is made there at the first start; whether the Pi has `openssl` could not be looked at with it off.
2. **Scott taps through the certificate warning once more:** it is the Pi's own certificate, a new one for the phone. Good for a year.
3. What it costs the Pi in processor time: to be measured.
4. **To watch:** the false short readings of the distance sensors came with the Pi's Wi-Fi traffic (Task 20). The phone sends ten times a second, so there may be more of them. I will count them
   standing still, with the phone sending and without, before the drive.

## Where things are

`hovernode_fleet/heading.py` and its two pages (moved there from `bench/phone_heading/`, so there is one copy; alone on a PC: `python -m hovernode_fleet.heading`), `config/heading.json`
(the port; null switches it off), `tests/test_task22.py`. If the page cannot start, the fleet program says so in its log and runs as before.
