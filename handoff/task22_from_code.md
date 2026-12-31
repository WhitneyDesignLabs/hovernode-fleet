# Task 22, report: the phone's browser as a heading sensor, chair test (30 Dec, 18:05)

## Plain words first

- **It works, and well.** A page of our own in Chrome on Scott's phone gives the turn rate about 60 times a second, and a full turn of the chair
  comes out within 1 degree.
- **Chrome asked him nothing** except the certificate warning, once. No app, nothing installed.
- **It stops when the screen goes off or Chrome is not in front,** and goes on by itself when Chrome is back. What the robot turned meanwhile is
  lost: the page has to stay in front with the screen on. While the page was open the phone kept its screen on by itself.
- Robot and Pi were off throughout.

## The numbers

| | |
|---|---|
| Readings a second | about 60 (one each 16.5 ms); in ten minutes with the page in front none lost, longest step 83 ms |
| Drift, phone lying still | 0.01 degrees in 45 s; after two minutes 0.2, moved in small jolts, not a creep |
| Slow turn left, back on a pointer | 359.8 to 360.0 |
| Slow turn right, back on the pointer | 360.6 to 360.7 |
| Five quick turns left, up to 118 degrees a second | 1800.9 to 1801.2 instead of 1800: **1 degree, 0.06 %** |
| Screen off, 22 s | no readings; back by itself |
| Chrome in the background, 20 s | no readings; back by itself |

- "From to": the angle over the ten seconds he held the chair on the pointer. How exactly the chair stood on it was not measured; at the edge of a seat
  4 mm are about a degree. The five turns share that error, so they say most about the phone.
- Two turns before that, with a rough mark, are not counted above: 360.6 or 362.4 to the left (the chair settled back 2 degrees by itself, then Scott put it on the mark) and
  358.0 to the right.
- One try each, one phone, ten minutes, flat on a seat. **Not tested:** vibration on the robot, a slanted mount, an hour's run, heat, the phone's battery, the
  Wi-Fi away from the desk.

## What chat should know for the next step

- **Chrome rounds the turn rate to 0.1 degrees a second.** A drift or a turn slower than about 0.05 a second can vanish in that: up to 3 degrees a minute could go
  unseen in theory. Nothing of the kind showed here.
- The page also sends Chrome's own finished angle (`RelativeOrientationSensor`). It agreed with ours to about 0.5 degrees over all turns, but
  **after the screen was off it began again at its starting value**. Ours keeps its value and counts the gap.
- The sensor's time stamps are the phone's own clock since it was switched on, not the page's and not the time of day. To lay the heading beside the wheels' counts the Pi
  has to match the clocks. From the reading to its line on the PC: mostly 35 ms more than the quickest one, 78 at most in 99 of 100, 278 the longest.
- A secure page is needed, so the Pi would need its own certificate, and Scott one more tap through the warning.
- The program that takes the readings must treat "nothing for half a second" as heading unknown.

## What was built

`bench/phone_heading/`: `server.py` (Python alone; makes its certificate with openssl, key kept outside the repo), `phone.html`, `desk.html` (the large number,
on this PC only). The page may talk only to the server it came from; the browser is told to refuse anything else, and that was tried. The angle is added up on the PC from
the phone's readings, about whichever way is up, so the phone need not lie quite flat. `tests/test_task22.py`, 5 tests.
A quick search found no small ready example to adapt; written new.

Two mistakes of mine on the pages, put right after the test and tried with made-up readings, not on the phone again: the phone's "readings a second" was wrong (the PC's was right, and all
numbers here come from the recording), and an angle under 1 degree was shown without its sign.

**A setting on the PC:** Windows had the home network as "Public" and blocked the phone. Scott set it to "Private" for the test; he can set it back.

Recording, private: `hovernode-private\t22-phone\chair.jsonl` (3 MB). `rows`: time in ms, turn rate about x, y, z in rad/s, the direction that is up (x, y, z), Chrome's own angle.
