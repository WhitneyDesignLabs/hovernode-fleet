# Task 24, report (31 Dec 2026)

## Plain words first

- **The data is there: nine runs today, plus last night's,** all whole and compared with the Pi's originals. Seven clockwise (two of them with recoveries on purpose), two counter-clockwise.
- **Before you train, three things** (details in Part B): Scott walked right behind the robot, so the **rear sensors** probably saw their legs; the heading is empty for **11.5 s in run 5**; and the phone
  **slipped a few degrees** by the end of the first counter-clockwise run.
- **The status screen works on Scott's phone.** They saw REC, laps and the red HEADING LOST with its beep while driving. Apart from the Wi-Fi stalls, the heading is as fresh in the rows as last night.
- **The battery drain most likely was my page.** It gave the wake lock back only when somebody closed it or took it out of view. A case flap does neither unless it switches the screen off. So the screen
  stayed lit, the sensors ran at 60 a second, and the page tried a Pi that was off until the morning. It cannot be proved from here. Stop, and stopping by itself, are built for it.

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

The status rides in the answer the Pi gives anyway: no more packets, some 100 bytes more in each.

**On the real phone and the Pi:** age of the heading in a row, last night (old page) 172 ms in the middle, 300 in 99 of 100. Today (new page) 144 to 178 in the middle, and 285 to 309 in 99 of 100 in the six
runs without a longer Wi-Fi stall. Runs 1, 5 and 6 had stalls. Whether the new page has any part in those is not shown: last night's one drive had none, and six of today's nine had none either.

Tried as well: no answer for 100 s, then all readings came and no turn was lost; the alarm and its beep; both ways of stopping.

## Source of the turn rate

The recorder and the views know only "a heading": known or not, angle, rate, age, gaps, and the name of its source, now in each recording's header (`"source": "phone"`). A gyro on the Pi's pins has to offer
the same and nothing else changes. The page's status screen belongs to the phone.

## Part B: the runs

| Run | File starts at | Way | Length | Usual speed, m/s | Heading at the end (due) | Rows without heading | Lines with a false short reading | |
|---|---|---|---|---|---|---|---|---|
| - | 18:28 | cw | 2:57 | 0.30 | -1082.0 (-1080) | 1 of 1772 | 35% | last night |
| 1 | 10:46 | cw | 3:39 | 0.23 | -1080.6 (-1080) | 54 of 2193 | 38% | smooth |
| 2 | 10:54 | cw | 2:55 | 0.28 | -1080.1 (-1080) | 4 of 1749 | 36% | smooth |
| 3 | 10:58 | cw | 2:46 | 0.30 | -1082.3 (-1080) | 3 of 1658 | 37% | smooth |
| 4 | 11:02 | cw | 2:34 | 0.33 | -1080.8 (-1080) | 0 of 1546 | 38% | smooth |
| 5 | 11:05 | cw | 3:46 | 0.22 | -1079.8 (-1080) | 117 of 2263 | 37% | recoveries; heading empty for 11.5 s |
| 6 | 11:11 | cw | 2:18 | 0.38 | -1081.4 (-1080) | 44 of 1378 | 37% | faster, for fun; the stalls came after parking |
| 7 | 11:15 | ccw | 2:24 | 0.31 | 1436.4 (1440) | 0 of 1443 | 37% | the phone had slipped |
| 8 | 11:20 | ccw | 2:25 | 0.33 | 1441.2 (1440) | 0 of 1452 | 40% | smooth |
| 9 | 11:25 | cw | 3:53 | 0.22 | -1081.6 (-1080) | 3 of 2332 | 36% | recoveries, "Mr. Toad's Wild Ride" |

All in the MIDDLE range, on the closed route: dogleg, four laps, dogleg, half turn onto the mark. Power of the Pi 0x0 all session.

**Packs:** Scott metered the **front pack at about 40.3 V** after the session, out of the robot (10 cells, 42 V is full): the baseline after some 420 m in nine runs and three short drives. It feeds the front
wheels and the Pi. Its voltage before the session is not known. The rear pack was not metered before it went on the charger; Scott thinks it is the weaker one, and the
last pair of readings fits that: front 40.5 V, rear 38.5 V, after 52 minutes on (Task 20). Next long session they want to meter the rear as well. Both packs before **and** after would show what a session takes out of each.

- **Rear sensors: I would leave them out of the first net.** Scott said it themself: they walk right behind the robot. While driving forward, the rear right one had something within 1 m in 70 to 83 % of
  the rows, clockwise **and** counter-clockwise, while the front ones change sides with the direction. That fits a person behind, but legs and furniture cannot be told apart in the data. The net would
  learn a companion who is not there when it drives by itself. The same holds for last night's run.
- **Heading missing in the rows:** the Wi-Fi stalled, the phone sent its readings afterwards, so every total is right, but rows already written stay empty. Run 5 has 11.5 s from 137.9 s on, while the robot
  drove 2.9 m and turned 56 degrees. Run 1 has several up to 1.7 s, between 41 and 52 s, on the same stretch of the route. Fill them from the wheels between the two known ends, or cut them out.
- **The phone slipped on the robot** before the end of run 7: skewed clockwise, by Scott's eye, squared up before run 8. Straightening it read 4.7 degrees, and run 7 ended 3.6 short: that fits. When it
  slipped is not known. Run 8 ended 1.2 from true. Yaw of the phone does not matter, only slipping during a run.
- **Speed is not one steady speed:** 0.22 to 0.38 m/s from run to run. The recovery runs are the slowest.
- The parking at the end of runs 3 and 9 was more abrupt than Scott meant. The route is tight: smooth runs are close to the limits anyway, Scott says.

## Part C: the list

`hovernode-private\net-data\2026-12-31\`: the ten recordings and `runs.jsonl`, one line a run, with what Scott said. `not-runs\` holds the drives onto the mark and into the parking place, which are not in the
list. `bench/runs.py` wrote the lines and can write more.

- `degrees` is minus for clockwise. Clockwise runs end at -1080 and not -1440 because the half turn and the dogleg give one turn back; counter-clockwise they cancel.
- `speed_range` counts from the first movement: Scott's transmitter has to be switched on in LOW, and they drive in MIDDLE.
- `sonar_lines_missing` are lines of the board that are in no row; one or two a run come between two rows and are no loss.

## Known limit of the stopping by itself

It works while the page is in front. With the screen switched off by the power button the browser takes the wake lock back and the page is out of view, so the phone can sleep, but the page is only paused: when
the phone is opened on it again it goes on, and stops after two minutes without the Pi. Scott ended today's session with the power button.

## Proposals, not built

1. Readings that come late after a stall go into the recording as lines of their own, so that no run has a hole in its heading. Small, and it ends with the gyro on the Pi's pins anyway.
2. In the next session Scott walks further back or to the side, as far as they can still see the robot and reach the switch.
