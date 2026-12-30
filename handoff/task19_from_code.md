# Task 19, report

From: fleet Code. 29 and 30 Dec 2026. For chat and Scott.

## Plain words first

- **The robot stops by itself in front of a box, at all three speeds.** By Scott's tape 27 cm at 0.2 and 26 cm at 0.3 (30 asked), 35 cm at 0.5 (40 asked). No false stop in twelve runs.
- **It refuses to go on while the box is there, and goes when it is gone.**
- **A box on the left only: it stops, but only just, and then it no longer sees it.** 20 and 23 cm by tape instead of 26 to 27, and the way counts as open again with the box in front of the left wheel. **For chat, see Part C.**
- The rule is on in the settings and on the robot. Drive mode is off.

- **The Pi runs again. Its memory card was cracked, nothing else was broken.** New card (SanDisk 16 GB), everything set up as before.
- **The sensor board works on the Pi:** 9.5 lines a second, none missing, none unreadable, on mains and on the packs.
- **Height: 22 cm, level. No floor, no tyre in view** (details in `handoff/task18_from_code.md`).
- **A sensor can get noisy: up to a third of its readings too short.** At 40 cm the rule as it is would then stop the robot for nothing about five times a minute; at 30 cm never. With the robot turned round it was gone. Decided by chat in Addition 1 and built.
- **All 1069 tests pass on the Pi.**
- **Lost with the card:** 12 of the 19 recordings, and the event record of 29 Dec after 10:37.

## Part C: the box on the floor (30 Dec, 09:13 to 09:32)

Two sensors, front left (turned outward about 25 degrees) and front centre, 3 to 4 cm apart, at 22 cm. Front right is not on. MIDDLE, Scott's hand on enable, each move on Scott's "ready". How the sensor leads lay: Scott was asked and has not said yet.

| Asked | Ended by | Sensor at the stop | Ran on after it | Scott's tape | Sensor, standing |
|---|---|---|---|---|---|
| +2 m at 0.2, box in the middle | the rule | 29.2 cm | 1.2 to 1.4 cm | **27 cm** | 27 cm |
| +2 m at 0.3, box in the middle | the rule | 29.2 | 2.1 to 2.4 | **26** | 25 |
| +2 m at 0.5, box in the middle | the rule | 39.9 | 4.6 to 5.2 | **35** | 35 |
| +0.5 m more, box there | **refused**, nothing sent | | | | |
| -0.5 m at 0.2, nothing behind | done, 49.8 cm by the wheels | | | | |
| +0.5 m at 0.2, box gone | done, 49.9 cm | | | | |
| +2 m at 0.3, box on the left | the rule | 29.6 | 1.8 to 2.3 | **20** | **not seen** |
| the same again | the rule | 29.8 | 2.1 to 2.8 | **23** | **not seen** |

The four ways back to the start (1.15 to 1.32 m at 0.3) all ended done, unguarded.

- **False stops: none.** Front centre gave 3 to 10 single short readings in each drive; the count ignored them all.
- **The two half metres were swapped:** with the box gone something else stood 83 cm ahead, and the half metre forward would rightly have ended early.
- **The refusal named 30 cm while the box was at 35:** the last distance under 30 it had seen, most likely Scott's hand with the tape. The refusal was right (after a stop the way opens at 5 cm more than the stop distance), the number was old.
- **While the first box on the left was driven at, the cat walked through the lane.** So it was done again without it, with the same result.

**The box on the left** (its right edge 6 to 7 cm left of front left, by Scott):
- Front left followed it evenly from about 80 cm down to 29.6 cm. The very next reading was 85 cm, on both runs. Standing, 2 of 114 readings were under 40 cm, front centre had none.
- So the box leaves front left's view at about 30 cm, just where the rule needs it. The rule caught it with the last readings there were. A little further left, or at 0.5, where it needs four, it may miss it. That was not tried.
- By tape the box was 4 to 8 cm nearer than the sensor said.
- "Nothing near" then opens the way again: the next move forward would have been taken, into the box.

**Two proposals, nothing built:**
1. After an obstacle stop the way that side stays closed until the robot has gone 20 cm the other way, or Scott opens it on the page. "Not seen any more" is then not enough.
2. Front left less turned out, or straight ahead, and the same test again; and once with the box further left. Front right will need the same.

Until then: after a stop, look before sending it on.

## The noise

| 30 Dec | Readings | Too short (under 80 cm) | Nearest |
|---|---|---|---|
| Front centre on its spot, 08:29 to 08:31 | 942 | 0 | 88 cm |
| the same, 08:33 to 08:36, after front left was put in place beside it | 1104 | about 19 % | 36 cm |
| the same, front left taped shut | 1059 | about 20 % | 36 cm |
| Robot turned round, nobody in the room, 8.6 min | 3597 | 6 | 71 cm |
| Front left in those 8.6 min | 3597 | 0 | 135 cm |

- **Not front left's ping:** with tape over front left it stayed the same. My first guess was wrong.
- **Not only the hand:** nobody was near.
- **The strays lie evenly between 36 cm and the true echo, never under 36.** Front left did the same while it was loose. That fits noise in the sensor's receiver, which listens harder the longer it waits. Where the noise comes from is not known: it may depend on what the sensor looks at, or on how its cable lay. Turning the robot changed both.
- **What it does to the rule,** replayed on those two noisy stretches (4.9 minutes together; a stop is counted each time a distance under the limit begins to count):

| A distance counts when seen | False stops at 30 cm | False stops at 40 cm | Notices a real thing after |
|---|---|---|---|
| 2 of 5 (as now) | 0 | 24 | 2 lines |
| 3 of 5 | 0 | 9 | 3 lines |
| 4 of 6 | 0 | 2 | 4 lines |

- **Decided (Addition 1) and built: 4 of 6 for straights above 0.3, 2 of 5 up to 0.3.** Two lines more are 0.2 s, 4 to 5 cm at 0.5. The finished code on the same two stretches: no false stop at 30 cm, 2 at 40 cm.
- `bench/sensor_view.py` on the Pi shows a calm number per sensor (`http://<pi>:8082`), the middle of the last two seconds. The page itself shows the raw newest reading, which Scott could not read while aiming a sensor.

## The memory card

- **29 Dec, by 18:04:** "Input/output error" on every program on the card, "Internal Server Error" on the page, no login; after a power cut red light only. **30 Dec:** Scott found the card physically cracked, and the adapter got warm with it. A zip tie on the case had pressed on it.
- **My part in it:** my tests were using the card while Scott was closing up the Pi. No test runs on the Pi while hands are on it.
- **The new card:** written by Scott with Imager; settings, program and service by Code, in about 40 minutes with everything. The steps are in `deploy/README.md`, "A new card". Checked after a cold start on the packs: page, four wheels, sensors, power 0x0.
- **Proposed:** a second card, written and tested, kept with the robot; and recordings copied to the PC after every session.

## Part A: desk

- **Fitted sensors:** `fitted` in `config/sonar.json`, now front left and front centre. A place not in the list is ignored and shown as "not fitted". One in the list that does not answer still counts as an obstacle. **When front right goes on, it has to be added to the list, or it is ignored.**
- **Backwards:** with no rear sensor the page says "No sensor at the rear: straight moves backwards are NOT guarded."
- **Which reading counts (Task 18, Addition 1):** the nearest distance that shows twice in the last five lines, two readings within 10 cm being the same thing. "No answer" and "too close" count at once.
- **Too close is let go** after 20 cm the other way by the wheels' counts, whoever drives. Standing still or turning does not let it go.
- **The question in Addition 1:** yes, the board sends the same line on its TX pin as over USB, at 115200 baud. It listens for nothing on RX.

## Part B: the serial port

- **The board was on the Pi's pins before the two meter checks.** So I looked for a bridge from the Pi's side before the port was turned on, only listening: in 4 s pin 10 (the board's signal) changed 7158 times and pin 8 beside it not once. So the two signal pins are not bridged. That 5 V and ground are not follows from the Pi and the board running from that supply with a clean power flag. The meter checks themselves were not done.
- **Changed on the Pi, two things:** `console=serial0,115200` taken out of `cmdline.txt`, `enable_uart=1` added to `config.txt`. The old files are in `~/settings-before-task19/` on the Pi. Bluetooth is still on.
- **On the new card** both settings were made before its first start.
- **Restarted once,** on Scott's yes. Page and four wheels were back after about 24 s. After it the program only asked the wheels for their identity and settings, as at every start.
- **One minute of lines:** 571, none missing, none with wrong check digits, no restart of the board. The sensors were not aimed at anything measured; the readings moved between 3 cm and nothing while they lay on or hung from the robot.
- The Pi's core clock still reads 400 MHz, not the 250 I had expected from the documentation. The line is clean all the same.

## Tests

All pass on the PC (3 skipped there, as before). On the Pi, 30 Dec: 1069 passed, none skipped or failed, in two lanes; 69 C at most, power 0x0 throughout. After Addition 1 all pass on the PC, 17 more of them new; that version was not tested on the Pi, only driven.

- One older test started the whole program with the real settings, and on the Pi that opened the sensors' port beside the running program: 205 lines missed and 11 garbled between 08:51 and 08:52. Corrected. During Part C no line was missed.
- **One test fails now and then** (`test_ten_rows_a_second_while_the_sticks_drive`, Task 18, stand-ins): now and then a stand-in wheel counts an input that was not sent to it. Not found why in many repeats; it passes when run again. It is about the finer recording, which is off, not about the stop rule. To be found before that recording is turned on.
- The box moves are sets of `bench/floor_moves.py`. Each writes down every line of the sensors, and stops the robot itself at 1.35 m if the rule fails. It never had to.
- Recordings, sensor lines and events are copied to the PC (private folder).
