# Task 19, report (Parts A and B; Part C and the height test are still open)

From: fleet Code. 29 Dec 2026. For chat and Scott.

## Plain words first

- **The sensor board worked on the Pi:** 571 lines in one minute, 9.5 a second, none missing, none unreadable. The page showed real distances for front left and front centre, and "not fitted" for the other four places.
- **Then the Pi lost its memory card, and it does not start any more.** Red light on, green light never. It got there while the Pi was being closed up; Scott thinks a zip tie may have pushed the card out. Reseated several times, no change. **What exactly is broken is not known yet:** the card, its slot, or the Pi.
- **Safe:** the program (this repo), six recordings of today's drives, the last one from 15:36, and one of 28 Dec (private folder on the PC), the wheels' settings (on the wheels' own chips), the sensor board's program.
- **Only on the card, so perhaps lost:** the other 12 of the 19 recordings the page listed, and the event record since 10:37 today.
- **The stop rule was never on. No wheel moved in this task,** and no command was sent to one.
- **Not done:** the height test, Part C, the tests on the Pi, and the measurement of what the finer recording costs.

## The Pi, and what to do next

| When, 29 Dec | What was seen |
|---|---|
| 17:55 | Restarted for the serial port: page, four wheels and sensors back, power 0x0 |
| about 17:57 | One clean minute of sensor lines; the card still read and written |
| by 18:04 | "Input/output error" on every program on the card, "Internal Server Error" on the page, no login. The fleet program ran on from memory: wheels idle, sensor lines still arriving |
| after that | Power cut and card reseated by Scott, several times: red light only, not on the network |

- A Pi 3B with no card in it at all looks just the same: red only. So the lights say "no card can be read", not "the Pi is dead".
- The power cut could not be avoided: with no card the normal shutdown cannot run.
- **My part in it:** my test run was reading and writing the card in the background while Scott was closing up the Pi. If the card came loose at that moment, that made damage to its contents more likely. From now on: no test runs on the Pi while hands are on it.

**In this order, each step only if the one before did not settle it:**

1. The card into the PC's reader (SD adapter). Say **no** to any offer to format or repair. Code reads it only.
2. **The PC reads it:** Code checks the start partition. The recordings and events that were not copied yet are on the other partition, which Windows does not show; they are fetched before anything is written to the card.
3. **The PC does not see it:** the card is dead. A new one, 16 GB or more.
4. A good, freshly written card in the Pi. Green flickers: the Pi is fine. Still red only: the slot, or the Pi.
5. On a new card: the system, Scott's Wi-Fi details typed by Scott, the login key, the program from GitHub and its service (`deploy/README.md`), and the two serial settings below.

**Proposed for afterwards:** the card slot kept clear of zip ties and the case, and a second card, written and tested, kept with the robot.

## Part A: desk

- **Fitted sensors:** `fitted` in `config/sonar.json`, now front left and front centre. A place not in the list is ignored and shown as "not fitted". One in the list that does not answer still counts as an obstacle. **When front right goes on, it has to be added to the list, or it is ignored.**
- **Backwards:** with no rear sensor the page says "No sensor at the rear: straight moves backwards are NOT guarded."
- **Which reading counts (Task 18, Addition 1):** the nearest distance that shows twice in the last five lines, two readings within 10 cm being the same thing. "No answer" and "too close" count at once.
- **Too close is let go** after 20 cm the other way by the wheels' counts, whoever drives. Standing still or turning does not let it go.
- **The question in Addition 1:** yes, the board sends the same line on its TX pin as over USB, at 115200 baud. It listens for nothing on RX.

## Part B: the serial port

- **The board was on the Pi's pins before the two meter checks.** So I looked for a bridge from the Pi's side before the port was turned on, only listening: in 4 s pin 10 (the board's signal) changed 7158 times and pin 8 beside it not once. So the two signal pins are not bridged. That 5 V and ground are not follows from the Pi and the board running from that supply with a clean power flag. The meter checks themselves were not done.
- **Changed on the Pi, two things:** `console=serial0,115200` taken out of `cmdline.txt`, `enable_uart=1` added to `config.txt`. The old files are in `~/settings-before-task19/` on the Pi. Bluetooth is still on.
- **These settings were on the card** and have to be made again on a new one.
- **Restarted once,** on Scott's yes. Page and four wheels were back after about 24 s. After it the program only asked the wheels for their identity and settings, as at every start.
- **One minute of lines:** 571, none missing, none with wrong check digits, no restart of the board. The sensors were not aimed at anything measured; the readings moved between 3 cm and nothing while they lay on or hung from the robot.
- The Pi's core clock still reads 400 MHz, not the 250 I had expected from the documentation. The line is clean all the same.

## Tests

All pass on the PC (3 skipped there, as before), 17 of them new. **On the Pi the new code ran, but its tests did not:** that run was lost with the card.
