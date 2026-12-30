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

## The sensors' other modes (29 Dec, from the back of the board): not used

The back reads `RCWL-9610A design`, with two pads, M1 (R7) and M2 (R8): both open is GPIO (trigger and echo), M2 is
I2C, M1 is UART, both is one-wire. Chat's reasons for staying with GPIO as delivered:
- I2C: as far as chat knows every board answers at the same fixed address, so six cannot share one bus without a
  multiplexer board.
- UART: two pins a sensor, no saving.
- One-wire: one pin a sensor (six in all), but a tiny resistor soldered onto each of twelve pads.
Version 2's shared triggers already leave two pins for a gyro and one spare, with nothing soldered on a sensor.

Reach: the pigtails only just reach from the middle of the crate. Decide where each sensor sits (the height test
first) before deciding whether any lead needs extending; never leave one stretched tight, or a housing walks off
its pins.

## Board layout 1 (29 Dec). PROPOSED, not built.

Picture: `sonar-board-layout-1-parts-side.png` (parts side, looking down; made by `make_sonar_board_picture.py`).
The same stock 3 x 7 cm perfboard as the node project's first board: 10 x 24 holes, 2.54 mm, a pad per hole.
Holes are named (column, row): column 1 = left edge, row 1 = the USB end, seen from the parts side.
**The underside is the mirror image: column 1 is on the right when the board is turned over.**

Chip pin order as confirmed on board S3-01 (node project, 4 Dec), chip side up, USB-C at row 1: left row (column 2)
TX, RX, 1, 2, 3, 4, 5, 6, 7; right row (column 8) 5V, GND, 3V3, 13, 12, 11, 10, 9, 8. Read the printing on the chip
in hand all the same.

| Part | Where |
|---|---|
| Chip, in two 1 x 9 socket strips | columns 2 and 8, rows 1 to 9 |
| Sensor headers, 1 x 4 male, pins VCC, Trig, Echo, GND at columns 1, 2, 3, 4 | FL row 12, RL row 13; FC row 16, RC row 17; FR row 20, RR row 21 |
| Gyro header, 1 x 4 male: 3V3, GND, SCL, SDA at columns 7, 8, 9, 10 | row 12 (the GY-521's own first four pins) |
| Pi header, 1 x 4 male: 5V, GND, to Pi pin 8, to Pi pin 10 at columns 7, 8, 9, 10 | row 16. A 4-pin housing fits straight onto the Pi's pins 4, 6, 8, 10, which sit in a row. |
| C1, about 100 uF | + at (1,23), - at (4,23) |

**Solder bridges, no wire:** in each pair of sensor headers, column 1 to column 1 (VCC), column 2 to column 2 (Trig),
column 4 to column 4 (GND): rows 12-13, 16-17, 20-21. **Never column 3: the Echo pins stay apart.**

**Two bare bus wires:** down column 1 from row 12 to row 23 (VCC, 3.3 V) and down column 4 from row 12 to row 23
(GND), soldered at every header pin they pass and at C1.

**Insulated wires, underside, 19 in all:**

| Net | From | To |
|---|---|---|
| 3.3 V | chip 3V3 (8,3) | VCC bus (1,12); and gyro header (7,12) |
| GND | chip GND (8,2) | GND bus (4,12); gyro header (8,12); Pi header (8,16) |
| 5 V | chip 5V (8,1) | Pi header (7,16) |
| Trig, left pair | GPIO1 (2,3) | (2,12) |
| Trig, centre pair | GPIO2 (2,4) | (2,16) |
| Trig, right pair | GPIO4 (2,6) | (2,20) |
| Echo FL | GPIO5 (2,7) | (3,12) |
| Echo FC | GPIO6 (2,8) | (3,16) |
| Echo FR | GPIO7 (2,9) | (3,20) |
| Echo RL | GPIO8 (8,9) | (3,13) |
| Echo RC | GPIO9 (8,8) | (3,17) |
| Echo RR | GPIO10 (8,7) | (3,21) |
| Gyro SCL | GPIO12 (8,5) | (9,12) |
| Gyro SDA | GPIO11 (8,6) | (10,12) |
| Serial, chip RX | RX (2,2) | Pi header (9,16), which goes to Pi pin 8 (the Pi's transmit) |
| Serial, chip TX | TX (2,1) | Pi header (10,16), which goes to Pi pin 10 (the Pi's receive) |

**Stage 1, enough for the first sensor and the height test (four wires):** the socket strips, the FL header at row
12, the two bus wires, C1, and 3.3 V to (1,12), GND to (4,12), GPIO1 to (2,12), GPIO5 to (3,12). Powered and flashed
from the PC over USB.

**Power on the robot:** from the Pi's 5 V pin through the Pi header: one pigtail carries power, ground and both
serial lines, and the grounds are common by that wire. Then no USB cable in the chip. A power bank on the chip's
USB works too if the Pi header's 5 V wire is left out; ground and the two serial wires still go to the Pi.

**The Pi header carries 5 V. A sensor lead plugged onto it by mistake gets 5 V on its VCC and on the chip's echo
pin.** Paint that header a different colour and keep it on the other side of the board from the sensor headers, as drawn.

**Underside pictures (29 Dec):** `sonar-board-layout-1-underside-stage-1.png` (first sensor: four wires and the two
bus wires) and `sonar-board-layout-1-underside-full.png` (all 19), mirrored as the board is seen turned over; made by
`make_sonar_board_underside.py`. Scott's wire: red for 3.3 V and 5 V, black for ground, white for signals.
C1: he has only the 0.1 uF ("104") parts here; fit one or two across the buses; a larger one only if readings jitter.
The sensor leads stay as they come: yellow VCC, red Trig, green Echo, black GND.

## As built (Code, 30 Dec 2026)

**The REAR LEFT wire (header RL, trigger GPIO1, echo GPIO8) is dead; out of use, not to be repaired (Scott).** A sensor that works elsewhere does
not answer there. Front left, on the same trigger, works. The rear has two sensors, at its corners: the left one hangs on the REAR CENTRE header
(trigger GPIO2, echo GPIO9), the right one on its own. The rear centre place stays empty. `config/sonar.json` says so (`wire`).
