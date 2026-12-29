# Sensor node wiring, chassis 01 (chat). Version 2, 29 Dec 2026. PROPOSED, not yet built or tested.

Six HC-SR04P ultrasonic sensors (3 front, 3 rear) on one spare ESP32-S3 SuperMini on perf board, with two pins kept
for a gyro. The sensor node talks to the Pi over the Pi's serial pins, not USB. Firmware: `sensors/sonar6/` (fleet
Task 17).

**Go by the labels printed on the chip, not by pin position.** If the board in hand has no pin with one of these
labels, stop and tell chat: the table was written without the board in front of it.

## What changed from version 1 (22 Dec), and why

Version 1 gave every sensor its own trigger pin: twelve pins, none left. Version 2 lets each front sensor share its
trigger pin with the rear sensor behind it. They face opposite ways, fire together, and each still has its own echo
pin. That takes nine pins, leaves two for a gyro and one spare, and doubles how often each sensor is read.
To be checked on the bench: that a rear ping does not find its way round the room into a front sensor.

## Pins

| Chip pin | Goes to |
|---|---|
| GPIO1 | Trig of FRONT LEFT and of REAR LEFT (both) |
| GPIO2 | Trig of FRONT CENTRE and of REAR CENTRE (both) |
| GPIO4 | Trig of FRONT RIGHT and of REAR RIGHT (both) |
| GPIO5 | Echo, front left |
| GPIO6 | Echo, front centre |
| GPIO7 | Echo, front right |
| GPIO8 | Echo, rear left |
| GPIO9 | Echo, rear centre |
| GPIO10 | Echo, rear right |
| GPIO11 | Gyro SDA (kept free; a 4-pin header now, the gyro later) |
| GPIO12 | Gyro SCL (the same header) |
| GPIO13 | spare |
| GPIO3 | **leave unconnected** (a boot-option pin) |
| TX | Pi pin 10 (the Pi's receive) |
| RX | Pi pin 8 (the Pi's transmit) |
| 5V | Pi pin 4, only when the board is on the Pi. Never together with a USB cable in the chip. |
| GND | Pi pin 6, and every sensor's GND |
| 3V3 | every sensor's VCC, and the gyro header's VCC |

## On the perf board

- The chip in two rows of female header, not soldered in: it can be flashed off the board and replaced.
- Six 4-pin headers for the sensors, each in the order printed on the sensor (usually VCC, Trig, Echo, GND). Label
  them FL, FC, FR, RL, RC, RR.
- One 4-pin header for the gyro: 3V3, GND, SDA, SCL. One 4-pin header for the Pi: 5V, GND, TX, RX.
- One bus wire for 3V3 and one for GND down the board; every header taps them.
- One capacitor of about 100 uF across 3V3 and GND (watch its polarity).
- Powered from 3.3 V, an Echo line cannot exceed 3.3 V. Do not feed the sensors from 5 V.
- **Cable per sensor (29 Dec, from Scott's photos): one ready-made 4-wire pigtail, uncut**, a 4-pin female housing
  at each end. One end on the sensor's four pins, the other on a 4-pin MALE header on the perf board, straight
  through, so each header's pin order is the sensor's: VCC, Trig, Echo, GND. He has seven: six sensors and one for
  the gyro. The shared trigger is made on the perf board (a link between two headers' Trig pins), never in a cable.
  Version 1's Ethernet cable is not needed at these lengths. Keep sensor cables away from the motor phase wires.
- **A housing can go on backwards, which puts 3.3 V across the sensor the wrong way.** Mark the VCC side of every
  housing and of every header (paint or a marker dot), at both ends. On his pigtails as they come, yellow is on VCC,
  red on Trig, green on Echo, black on GND; he may move red to VCC, the same at both ends.
- **The sensors in hand are the newer multi-mode kind:** printed `HC-SR04`, pins marked `Vcc`, `Trig_RX_SCL_I/O`,
  `Echo_TX_SDA`, `Gnd`. They answer to trigger and echo as delivered; the other modes need a link soldered on the
  back. Chat's reading of the photo, to be proved by the first sensor on the bench.

## On the robot (from Scott and chat, 29 Dec, by voice)

- Three across the front face, three across the rear. The centre one looks straight out; the two outer ones sit near
  the corners, toed out by 20 to 30 degrees, because the wheels stand wider than the crate.
- Height: found by test, not by sum. Hold one sensor against the front of the crate, pointed at open room with
  nothing within 2 m, and slide it down until the floor shows in the reading. Mount a little above that (the robot
  dips when it brakes), and no higher than needed, or it looks over low things.
- Not covered: straight out to the sides. In a pivot a corner can swing into something close alongside.

## Order of work

1. Build the board with all its headers. Plug in ONE sensor.
2. Flash and test from the PC over USB (fleet Code's steps), board not on the Pi.
3. Add the other five. Check for false echoes between front and rear.
4. Only then onto the Pi's pins, with the USB cable out.
