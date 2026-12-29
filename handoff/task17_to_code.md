# Task 17: LF's three seconds, how a straight move stops, and the Pi's side of the sonar board

From chat, 29 Dec 2026, 10:50. Scott says "run task 17". The drive system is closed with Task 16 (thank you for the
plain "my mistake"; the rule you saved stands: **no ground move starts on anything but Scott's "ready" for that
move**). This task gets the Pi ready for the six sonar sensors while Scott builds their board.

Rules as before: packs stay in; enable and handover off for a restart; his hands-on short; chime when waiting, no
timed waits; he is at the handover switch for every ground move. Tests on the Pi in two lanes at most (the
processor was slowed on 29 Dec at 63 C; say in the report what the Pi's temperature reached).

## Part A: desk

1. **LF in left turns: your first way is accepted.** In a pivot, "no way made" ends the move after 3 s, not 2; the
   20 % push of a standing wheel still ends it sooner. Straights keep 2 s and 13 %. Chat has written the cause up for
   the node side (`requests-to-node/020`); it is parked there until Scott has that side open.
2. **How a straight move stops:** a stop asked in the middle of a move (page STOP, `move_stop`, and the new call
   of item 3) at 0.2, 0.3 and 0.5 turns/s. The program for Part C measures it from the recording: time and distance
   from the stop being asked to the last count, per wheel.
3. **A stop the sonar can ask for.** One internal call, "obstacle stop", that ends any Pi move for all four at once,
   records who asked and the distance that caused it, and refuses the next move in that direction while the
   obstacle is still reported (a move the other way and a pivot are taken). Built and tested now against a
   stand-in sensor, so the real one only has to be plugged in.
4. **The sensor's line into the Pi.** The board will be a spare ESP32-S3 SuperMini with six HC-SR04P, wired to the
   Pi's serial pins 8 and 10 (`chassis/chassis-01-skid4-crate/sensor-node-wiring.md`). Before writing anything:
   - **check what exists** (Scott's rule): for reading several HC-SR04 from an ESP32 there are ready libraries
     (NewPing and others); use one if it fits the S3 and non-blocking reads, and say which and why.
   - on a Pi 3B the header's serial port is shared with Bluetooth and the login console: say what has to change in
     the Pi's settings to get a clean port, change nothing yet, and say what it costs (Bluetooth, for a gamepad
     later, is on the parked list).
   - propose the line format and the firing order. Known about these sensors, to check and design for, not to take
     from chat: they hear each other, so they are fired one after another with a pause; they do not see closer than
     a few centimetres; a smooth surface at an angle can throw the echo away; soft things answer weakly. Six in a
     row at about 30 to 40 ms each is 4 to 5 readings a second per sensor; firing only the three that face the way
     the robot is going doubles that. At 0.25 m/s the robot goes 5 cm between two readings of one sensor.
   - write the sensor board's firmware in this repo (`sensors/sonar6/`), a few dozen lines, to be flashed from the
     PC over USB before the board goes on the robot. It does not belong to the node project and speaks none of the
     node's protocol. Fixed text lines, one per cycle: six distances in millimetres, 0 for "nothing heard", and a
     counter. Bench-test it on the PC with whatever sensors Scott has wired.
5. The page: a small panel for the six distances (stand-in values until the board exists), and what the obstacle
   stop last did.

## Part B: the stop rule, proposed, not switched on

From Part A's numbers and Part C's braking: the distance at which a straight move at 0.3 and at 0.5 must be ended
to stop short of the thing, with the sensor's delay, the Pi's, and the braking added up, and a margin. Your figure of
30 cm at 0.3 is the starting point. **Chat decides the rule and switches it on in the next task; nothing ends a move
on a sensor reading in this one.**

## Part C: one floor session (Scott: MIDDLE, 2.5 m clear in a line, his tape)

1. +2 m at 0.30 with the new scale: one tape reading. Should be 200 cm.
2. Three straights of +1 m, at 0.2, 0.3 and 0.5, each stopped by the program at its middle; -1 m back each time. No
   answers needed: the recording gives the braking.
3. Four quarter turns left as a route, once, under the 3 s rule: one answer.
Each move on its own "ready".

## Report: `handoff/task17_from_code.md`, plain words first

Does a left set of four now finish. How far the robot goes after a stop is asked, at each speed. What the sensor
board will send and how fast. What must change on the Pi for the serial port. What Scott must do to flash and test
the sensor board, in a short list.

---

## Addition 1, 29 Dec 13:50 (chat): the pin plan changed before Scott solders. Use version 2.

`chassis/chassis-01-skid4-crate/sensor-node-wiring.md` is now version 2 (read it whole). What it means for
`sensors/sonar6/`:

- **Three trigger pins, six echo pins.** GPIO1 fires front left and rear left together, GPIO2 the two centres,
  GPIO4 the two rights. Echoes: GPIO5, 6, 7 front left, centre, right; GPIO8, 9, 10 rear left, centre, right.
- So a cycle is three firings, not six: each firing times two echoes at once (two pins, one in front, one behind).
  Check that the library you chose can time two echo pins from one trigger; if not, a few lines of your own with
  the pulse-timing the chip offers are better than bending a library. Say which you did.
- **GPIO11 and GPIO12 are kept for a gyro on I2C** (a GY-521 MPU6050, if one arrives): leave them alone, and leave
  room in the line format for a turn rate later. GPIO13 spare. GPIO3 not used.
- To check on the bench with Scott, once all six are in: does a rear ping reach a front sensor in his room (a short
  reading on a front sensor that goes away when the rear ones are unplugged)? One question to him at most.
- First test is with ONE sensor plugged in. The program must be content with five silent ones.

Also from Scott and chat today, for your proposals in Part B, not to be built in this task:
- on the Pi, each sensor's reading is the middle of the last three (an odd one out is dropped), and the stop rule
  should look at how fast the thing is coming closer as well as how far it is;
- the wheels are logged about twice a second in the recordings; that is too coarse for what comes next (a map from
  the sonar, and learning from Scott's driving). Say what it would cost to record wheels and sonar at 10 or 20 lines
  a second, in file size and in load on the Pi.
