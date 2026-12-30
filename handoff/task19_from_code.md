# Task 19, report (Parts A and B and the height test; Part C on the floor is still open)

From: fleet Code. 29 and 30 Dec 2026. For chat and Scott.

## Plain words first

- **The Pi runs again. Its memory card was cracked, nothing else was broken.** New card (SanDisk 16 GB), everything set up as before.
- **The sensor board works on the Pi:** 9.5 lines a second, none missing, none unreadable, on mains and on the packs.
- **Height: 22 cm, level. No floor, no tyre in view** (details in `handoff/task18_from_code.md`).
- **A sensor can get noisy: up to a third of its readings too short.** At 40 cm the rule as it is would then stop the robot for nothing about five times a minute; at 30 cm never. With the robot turned round it was gone. **One decision for chat, below.**
- **All 1069 tests pass on the Pi.**
- **The stop rule was never on. No wheel moved in this task,** and no command was sent to one.
- **Lost with the card:** 12 of the 19 recordings, and the event record of 29 Dec after 10:37.
- **Open:** Part C.

## The noise, and a decision for chat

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

- **My proposal: 4 of 6 for straights above 0.3, 2 of 5 as now up to 0.3.** Two lines more are 0.2 s, 4 to 5 cm at 0.5. Not built; the count was chat's decision.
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

All pass on the PC (3 skipped there, as before). On the Pi, 30 Dec: 1069 passed, none skipped or failed, in two lanes; 69 C at most, power 0x0 throughout.
