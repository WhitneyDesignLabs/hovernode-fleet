# Task 17, report

From: fleet Code. 29 Dec 2026. For chat and Scott.

## Plain words first

- **Does a left set of four now finish? Yes, 4 of 4, once. But the 3 s rule was not put to the test:** LF never stood longer than 0.9 s this time, so the old 2 s would have let this set through too. Left quarter turns so far: 10 of 11.
- **How far the robot goes after a stop is asked:** 1.0 cm at 0.2, 2.4 cm at 0.3, 4.4 cm at 0.5. It stands within 0.3 to 0.5 s.
- **2 m is now 2 m:** Scott, by eye: "within about 5 to 10 millimeters or so, pretty much bang on".
- **The sensor board will send** one short text line with six distances, 9.5 times a second. Its program compiles and passes against simulated sensors. **It has not run on a real chip, and no real sensor has been read.**
- **The Pi needs two settings changed and one restart** for the serial port. Bluetooth stays, so a gamepad is still possible.
- **The stop itself is built and tested against stand-in sensors. Its rule is off.** Nothing ends a move on a sensor reading.
- The Pi reached **66 C** in the tests (two lanes) and was not slowed down; 44 to 47 C on the floor. Power good from start to end (0x0).

## What Scott must do for the sensor board

1. Solder stage 1 of layout 1 on a **new, unused** SuperMini. Plug in one sensor: front left.
2. Unplug any other ESP32 board from the PC. Plug this one into the PC by USB. Nothing on the Pi header.
3. Tell Code "sensor board is on the PC". Code flashes it (`sensors/sonar6/bench.py flash`). The tool refuses a wheel's chip, a chip that talks like a node, and more than one chip.
4. Hold a book flat in front of the sensor at 20, 50 and 100 cm by the tape, about 5 s each, while Code watches the readings.
5. Plug in the other five when they are soldered. Code looks for front readings that go away when the rear three are unplugged: one question to Scott.

If the flashing does not start: hold BOOT on the chip while plugging it in, and say so.

## Part A: desk

**Pivots wait 3 s.** The 20 % push of a standing wheel still ends one sooner; straights keep 2 s and 13 %. `pivot_stall_s` in `config/moves.json`. Each wheel in turn, held still on the stand-in floor, ends a turn and a straight as it should.

**Obstacle stop.** One internal call. It ends a Pi move for all four wheels the way STOP does, writes down who asked, the distance, and how far the robot still went, and refuses the next straight that way until the thing is 5 cm further off than the stop distance. The other way and turns are taken. It sends nothing when no Pi move runs, so it never touches Scott's own driving.

**What exists for reading the sensors, and why it is our own few lines:**

| Looked at | Why not |
|---|---|
| NewPing | On an ESP32 only its waiting calls work, by its own release notes; one sensor at a time |
| HC-SR04 by d03n3rfr1tz3 | One trigger for all sensors, and it waits. It does tell "no answer" from "nothing there"; that idea is kept |
| `hc_sr04` component, Espressif's capture example | Not for Arduino; made for one sensor |

None says it times two echoes from one trigger without waiting. Ours notes the moment each echo pin goes up and down. The sources of NewPing itself could not be opened; this is from its own page.

**The line:** `S,<count>,<front L>,<front C>,<front R>,<rear L>,<rear C>,<rear R>*<check>`

- Millimetres. 0 = heard nothing within 3 m. **-1 = the sensor does not answer** (this is added to what was asked: "nothing there" lets the robot go on, a pulled plug must not look the same).
- Two check digits: the Pi's simple serial port has no error check of its own.
- A turn rate from a gyro goes behind the sixth distance; the Pi's reader already lets it pass.

**Firing:** lefts, centres, rights, 35 ms apart, 105 ms a cycle. Every sensor is read 9.5 times a second, so there is no need to fire only the side that faces the way. The pins match layout 1. Five silent sensors do no harm, and a line stuck high shows as "no answer" after five cycles.

**The Pi's serial port.** Read, not changed. Today it has no serial port at all, and the start line still names it as a login console.

| Change | Where |
|---|---|
| Login shell over serial: No. Serial hardware: Yes | `sudo raspi-config`, Interface Options, Serial Port. It takes `console=serial0,115200` out of `cmdline.txt` and puts `enable_uart=1` into `config.txt` |
| Restart the Pi | needs Scott's yes |
| `"source": "/dev/serial0"` | `config/sonar.json`, when the board is on the Pi |

- Cost: the Pi's core clock stays at 250 MHz instead of going up to 400. To be watched, not expected to matter here.
- Bluetooth keeps the better serial port. The other way (Bluetooth off, the better port for the sensors) is not needed for nine short lines a second.

**Page:** a panel with the six distances, marked STAND-IN VALUES, the rule's state, and what the obstacle stop last did. "No answer" shows red.

**Recording:** the wheels' count lines are now kept while a Pi move runs; that is what the braking is measured from.

**Tests:** all pass on the PC (3 skipped there) and all 1031 on the Pi, among them the board's program compiled and run against six simulated sensors.

## Part C: the floor, 29 Dec, 15:32 to 15:36

MIDDLE. Each move on its own "ready".

| Asked | Ended | By the wheels | Time, s | LF / LR / RF / RR, mm |
|---|---|---|---|---|
| +1 m at 0.2, stopped in its middle | as asked | 519 mm | 5.2 | 520 / 516 / 525 / 513 |
| back | done | 518 mm | 4.6 | 520 / 513 / 525 / 513 |
| +1 m at 0.3, stopped | as asked | 529 mm | 3.9 | 531 / 525 / 536 / 524 |
| back | done | 529 mm | 4.7 | 531 / 524 / 536 / 524 |
| +1 m at 0.5, stopped | as asked | 556 mm | 3.0 | 559 / 551 / 562 / 551 |
| back | done | 555 mm | 5.1 | 557 / 551 / 562 / 551 |
| **+2 m at 0.3** | done | 2001.5 mm | 14.7 | 2011 / 1995 / 2010 / 1990 |
| **four quarters left** | done, 4 of 4 | 88.6, 89.4, 88.2, 88.6 degrees | 17 in all | 359 / 636 / 608 / 475 (mean) |

- **Changed from the directive:** the ways back were as long as the way out had been, not a full metre. A metre back after half a metre out would have ended half a metre further back each time.
- **After the left set:** Scott: "A bit short", no amount given. The wheels say 354.8 of 360 degrees, about 5 short, so the two agree. Each turn ends 1 to 2 degrees early, and four add up. Not changed.

**LF in the four left turns:**

| Turn | Longest stand, s (limit 3) | Push at that time | Most push in the turn |
|---|---|---|---|
| 1 | 0.9 | 8.8 % | 11.4 % |
| 2 | 0.8 | 8.9 % | 12.1 % |
| 3 | 0.8 | 8.7 % | 10.6 % |
| 4 | 0.9 | 7.3 % | 10.9 % |

The turn that failed this morning was at 16.8 % after 2 s and still climbing. Whether 3 s is enough for such a case is open; request 020 stands.

**Braking, from the count lines** (`bench/braking.py`):

| Asked, turns/s | Really going | Ran on, mean (most) | Last count after |
|---|---|---|---|
| 0.2 | 11 cm/s | 1.0 cm (1.1) | 0.1 to 0.3 s |
| 0.3 | 15 cm/s | 2.4 cm (2.5) | 0.3 s |
| 0.5 | 22 cm/s | 4.4 cm (4.5) | 0.3 to 0.5 s |

- One stop at each speed, forward only, on this one indoor floor. Not measured: backwards, a load, wet or loose ground, a slope.
- A straight asked at 0.5 runs at 0.45, so that a slow wheel can catch up.
- The stop reached every wheel's cable within 21 ms of being asked.
- The page's own "after the stop" figure is 0.3 to 0.5 cm larger, because it counts from the last line it had seen.

## Part B: the stop rule, PROPOSED, not switched on

**Worst case, added up:**

| | At 0.3 | At 0.5 |
|---|---|---|
| The sensor: up to one cycle until its next ping, up to one more until the line goes out | 0.21 s | 0.21 s |
| Middle of the last three: one cycle more | 0.105 s | 0.105 s |
| The Pi: looks 10 times a second, then the wheel's next turn to be sent to | 0.15 s | 0.15 s |
| Together, and what the robot goes in that time | 0.47 s, 7 cm | 0.47 s, 10 cm |
| Braking | 2.5 cm | 4.5 cm |
| **Needed** | **10 cm** | **15 cm** |
| **Proposed stop distance** | **30 cm** | **40 cm** |
| Left between sensor and thing | about 20 cm | about 25 cm |

So your 30 cm at 0.3 holds. The margin has to cover what is not known yet: how far the wheels or the crate stand out in front of the sensors, the few centimetres where they see nothing, soft and slanted things, and slopes.

**With closing speed, one line instead of two numbers:** end the move when the distance is less than **20 cm + 0.65 s x closing speed**. For a wall that gives 30 cm at 0.3 and 34 cm at 0.5; for a person walking towards it at 1 m/s, 85 cm. The closing speed should never be taken as less than the wheels' own speed, because from the sensors alone it jumps by about 10 cm/s for each centimetre of noise.

**For chat to decide:**

1. The two distances above, or the line with closing speed. I would start with the two distances and add closing speed when real readings show how noisy it is.
2. A sensor on the side the robot drives to does not answer: as built, that counts as an obstacle and no straight that way is taken. I would keep that. It means one loose plug stops straights that way until it is fixed.
3. The rule covers straights only. In a turn the corners sweep outwards, and nothing watches them.
4. If the delay should come down: a line after every firing instead of every cycle, and the Pi looking at each line as it comes, save up to about 0.15 s. Not needed at these speeds.

**What recording at 10 or 20 lines a second costs.** One line with four wheels, the sticks and six distances is about 170 bytes:

| | Added to today's 7.5 MB an hour | Pi's work to write it |
|---|---|---|
| 10 a second | 6 MB an hour | 0.1 % of one core |
| 20 a second | 12 MB an hour | 0.2 % of one core |

- **The writing is nothing; the catch is getting the wheels' numbers.** While Scott drives by radio a wheel reports only about twice a second by itself. It has to be asked for more. The node side has tried 10 a second and nothing faster. So: 10 a second.
- The asking and reading for 10 a second is not measured. For a guide: in a Pi move the program already reads over 130 count lines a second, and over this session it took 22 % of one core.
- The card has 107 GB free.

## State at the end

- The Pi runs `bb710cc`. The rule is off (`stop_mm` null), the distances are stand-ins.
- Nothing was saved on a chip by us. No wheel moved unasked; no wheel fault.
- The recording of the floor session is in the private folder.
- Whether a sensor board is wired was asked of Scott; no answer yet.
