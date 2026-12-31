# Task 24, report (31 Dec; Part A done at the desk 10:25, Parts B and C open)

## Plain words first

- **The status screen and the Stop button are built and tried on the PC,** with made-up sensors in a browser. The robot and the Pi were off: the new version is **not yet on the Pi**, and not yet tried on
  Scott's phone.
- **It costs the turn rate nothing that can be measured here:** old and new page send equally often and equally regularly (table below).
- **Yes, last night fits what my page did.** It gave the wake lock back only when somebody closed it or took it out of view. A case flap does neither unless it switches the
  screen off. So the screen stayed lit, the sensors ran at 60 a second, and the page tried a Pi that was off again and again until the morning. That it was so cannot be proved from here:
  there is no record of it on a Pi that was off. I had told Scott he could close the page, not that he must; it should never have hung on that.

## Part A: what the page shows

| | |
|---|---|
| **REC**, white on green / **NOT RECORDING**, grey | from the Pi, four times a second |
| **NO ANSWER FROM THE PI**, grey | after 2 s without an answer. An old REC is never left standing |
| **HEADING LOST**, the whole page red, a beep each second | when the newest reading the Pi has acknowledged is older than half a second: the Pi's own rule |
| **SENSORS: ...** in red | "no data" when the board's line stops for half a second; "front left: no answer" and so on when a fitted sensor misses twice in a row (once happens in about one line of a thousand) |
| Laps | degrees since the recording began over 360, one decimal: **clockwise is minus.** With a gap it says "may be off" |
| Time of the run | from the Pi. After the run both stay, in grey, as "laps of the last run" |

The beep needs the phone's media volume up.

**Letting the phone sleep (Addition 1):**
- One large button: Start, and while it runs **Stop**. Stop ends the sensors, gives the wake lock back and says "Stopped. The phone may sleep."
- Two minutes without an answer from the Pi: the same by itself, "The Pi has not answered for two minutes. Stopped. The phone may sleep."
- **"A stall under two minutes loses nothing" was not true before:** the page kept only about 50 s of readings. Now it keeps a little over two minutes, and sends them afterwards in pieces.

## What it cost

| 24 s each, made-up sensors, page and server on one PC | old page | new page |
|---|---|---|
| Readings a second | 62.5 | 62.5 |
| Step between readings, ms: middle / 99 of 100 / longest | 16.0 / 17.5 / 18.8 | 16.0 / 17.5 / 18.2 |
| Between posts, ms | 252.1 / 262.3 / 262.3 | 252.0 / 260.4 / 260.4 |
| Round trip, ms | 4.9 / 16.7 / 16.7 | 4.2 / 14.7 / 14.7 |

The status rides in the answer the Pi gives anyway: no more packets, some 100 bytes more in each. **On the real phone and the Pi:** to be compared with last night's drive (age of the heading in a row
172 ms in the middle, 300 in 99 of 100) after the first run.

Tried as well: no answer for 100 s, then all readings came and no turn was lost; the alarm and its beep; both ways of stopping.

## Source of the turn rate

The recorder and the views know only "a heading": known or not, angle, rate, age, gaps, and the name of its source, now in each recording's header (`"source": "phone"`). A gyro on the Pi's pins has to offer
the same and nothing else changes. The page's status screen belongs to the phone.

## Part C, prepared

`bench/runs.py` reads one recording and writes its line into `runs.jsonl`: all you asked for, plus lines missing and whether the file is whole. Last night's closed route is the first entry
(`hovernode-private\net-data\2026-12-31\`): clockwise, MIDDLE, 1 row of 1772 without heading, 35.2 % of the sensor lines with a false short reading.
`degrees` is minus for clockwise. `sonar_lines_missing` are lines of the board that are in no row; one or two a run come between two rows and are no loss.

## Open

New version onto the Pi with Scott's yes for the restart, the page on his phone, then Part B.
