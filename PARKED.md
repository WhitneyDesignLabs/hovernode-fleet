# Parked: things to do later, for the whole robot

Kept by the fleet chat. One list for both projects, so a note made at the bench is not lost. Nothing here is a task
yet. An item leaves this list when it goes into a directive (fleet side) or a numbered request to the node chat.
Newest notes carry their date. The short version is on Scott's Robot session board.

## Printed parts and encoders (owner: node chat)

- **LF does not break loose in about one left turn in seven** (29 Dec): written up as `requests-to-node/020`, to hand to the node chat when Scott next has that side open.

- **Fit holder v7 to LF and RF, and find LF's once-a-turn drag, in one teardown each** (28 Dec). v6 put the fronts just over the 45 % spacing line; v7 (`ender2pro-hb-sensor-holder-v7-x1-brim-petg-black.gcode`) centres them. LF's drag dates from 27 Dec, when the three drum screws that also hold the motor case were backed off.

- **Light shield: widen the gap the drum's skirt turns through** (Scott, 28 Dec 15:26). It need not be as tight as
  it is. More room means less chance of a squeak when a mount is slightly out of square. Cost: some angle of
  sunlight might get in; accepted. For the next shield revision.
- Sensor holder that locates off the axle, not off the welded mount: the mounts are not square, a holder sat tilted
  and rubbed its drum (28 Dec; Scott eased RF's and LR's straight with a heat gun). For the next chassis.
- A holder where one sensor slides and is set once against a live spacing reading (node Code's idea, 28 Dec). Only if
  printed spacing proves too fussy again.
- Coarser drum, 41 slots instead of 82: twice the tolerance on sensor spacing, grainier speed at a crawl. Fallback only.
- v6 holders and v2 shields for the two rear wheels: not needed now; they count correctly on v4.
- Cut-cable test (request 009): needs a USB-C cable with its 5 V wire cut.
- Still open on the node side: the `rst BROWNOUT` of 27 Dec (not seen since), LR parked on a slot edge (desk test only),
  a per-wheel encoder health figure in the firmware.

## The Pi and the fleet program (owner: fleet chat, for the next fleet directive)

- Done in Task 15 (29 Dec): every drive recorded by itself, the chips' stop lists saved at every attach, the node's own word on its wheel shown on the page.
- Automatic recordings are never deleted by the program (107 GB free; five minutes is under 1 MB). Decide a keeping rule one day.


- A voltage sensor for each pack on the Pi, so "rear pack low" shows before a drive (fleet Code's proposal, 28 Dec).
- A line-by-line view of a recording for chat (tabled 27 Dec).
- Page login: open decision. The page is on the home network only; it cannot move the robot without both switches.

## Wiring and hardware on this robot (owner: fleet chat, Scott's hands)

- **A push button on the robot that shuts the Pi down cleanly** (Scott, 29 Dec), so he need not open the page. Raspberry Pi OS has this built in: `dtoverlay=gpio-shutdown` in `config.txt` and a button from a GPIO pin to ground. On GPIO3 (pin 5) the same button also starts a halted Pi again, but GPIO3 is an I2C pin: if a sensor ever goes on the Pi's I2C, give the button another pin. To check before wiring: nothing else uses the pin, and the fleet service stops the wheels on the way down as it does for the page's button.

- A separate fused tap for the Pi's supply at the front pack; three wires share the LF controller's power screw.
- Sonar sensor board: the six HC-SR04P are on hand (seen 28 Dec). Pin plan in
  `chassis/chassis-01-skid4-crate/sensor-node-wiring.md`. Then the Pi's "stop all four when something is close".
- A cheap gyro for measuring single turns (29 Dec): a GY-521 MPU6050 board is good enough for a 3 s pivot (its drift matters only for holding a heading over minutes; chat's advice of 27 Dec to skip it was too narrow). Scott's hoverboard leftovers may hold the same chip on their foot-pad boards. It would go on the sonar board's chip on two spare pins.
- Heading sensor: BNO085 or BNO086 breakout, gyro heading without the compass. Could not arrive in time in
  December. Buy later.
- A proper 36/48 V to 5 V 3 A converter rated 60 V or more, as the Pi's long-term supply.
- Whether the printed Pi case fits: never reported. It covers the camera connector.

## Ideas held, not planned

- **From the voice talk of 29 Dec (Scott driving, chat by voice):**
  - A rough map from the sonar: each ping is a fuzzy arc; with the wheels' travel the Pi can paint a coarse grid of
    walls and open floor, good to perhaps 2 m, smearing in turns. Live on the page first; a kept floor plan needs a
    gyro, landmarks (tape lines, tags) and stitching on the workstation.
  - **A tiny neural net on the Pi 3B, trained from his own driving:** six sonar readings and the wheels in, his stick
    out. An hour of varied driving recorded, trained on the workstation in minutes, run on the Pi, with the sonar
    stop rule underneath as the safety net. He calls it a life mile marker: his net, his data, his chassis, on board.
    Needs first: the sonar board, and recordings at 10 to 20 lines a second, not 2.
  - A hybrid: when the on-board net does not know what to do, it asks a larger model over the network for one
    decision (go on, stop, flag). No phone app needed. Held until the net exists.
  - Chassis 2 computers he has: a Jetson Orin Nano Super for the neural net, and a Radxa board with an RP2040 and a
    40-pin header for the wiring side. What carries over from this robot is the pipeline (recording format, tools,
    training steps), not the driving data: other weight, other scrub.

- The Pi was slowed once by heat (63 C, four test lanes at once, 29 Dec). A heatsink on the Pi, if it ever shows in normal use.
- This floor slopes: the robot slides 6 to 7 cm downhill in a half turn, unseen by the wheels. Position will drift from move to move until something measures it.

- Radio optional: a physical stop button, then perhaps an Xbox gamepad over Bluetooth to the Pi.
- A Pi camera on the ribbon connector for snapshots on request.
- A first route: a square, with tags on the walls.
- Moving inference onto the robot, step by step.

## The next chassis (Prescott)

- Six-wheel drive, emergency stop buttons, relays or SSRs, DIN rail, one 48 V bank with 5 V buses.
- Mounts square enough for printed parts, or parts that do not rely on them (see the holder note above).

## Leaving the robot (owner: fleet chat)

- **A printed sheet to leave in the robot** (Scott, 29 Dec): how to power it up and down, what each switch does, where the page is, what state it was left in, what was parked, so that anyone can pick it up again later. Chat writes it when the drive system is settled, from `STATE.md` and this list.

## How Scott and the sessions work

- Trial after the robot drives: Claude Code's Projects (threads, some on his PC), agent view, cross-session
  messaging, so a finished task can start the next and he is not the carrier. He is willing to use preview features.

- (29 Dec) Pi case: the memory card sticks out of the end with nothing guarding it, and a zip tie may have pushed it out on 29 Dec. A guard over the card end, tie grooves kept away from it, and a second card, written and tested, kept with the robot.

- (30 Dec) Sonar noise: front centre gave up to 20 % too-short readings (36 cm up to the true echo) on one spot and almost none with the robot turned round. Cause not known; first suspect is the board's small 0.1 uF capacitors (fit 100 uF or so across the 3.3 V bus when one is on hand), then how the leads lie.
- (30 Dec) Recordings copied from the Pi to the PC after every session (12 were lost with the cracked card on 29 Dec).

- (30 Dec) Sonar coverage: outer front sensors want to sit in front of the tyres (corner straps or a bar), pointing straight; turned-out sensors lose flat things square ahead. Rear: the leads do not reach the rear face; extend one lead (splice, or 30 cm jumpers) before a rear guard is possible; side-mounted sensors angled back are for the map and the net, not a guard.
- (30 Dec) Scott: nothing about sensor positions hard-coded at the top layer; geometry lives in config, the learned layer deals with the imperfections.

- (30 Dec) The front pack ran empty (32 V) and took the Pi down without a shutdown: nothing on the robot measures the packs, and the Pi draws on the front pack whenever it is plugged in. Until a pack voltage sensor exists: meter before and during floor sessions (start at 38 V or more, stop under 36 V). The pack voltage sensor and a switch in the Pi's supply move up the list.
- (30 Dec) Sonar board: rear-left wire dead, left so; rear centre place empty, its wire carries the rear-left sensor. No gyro header wired. A small temperature-controlled iron with plated fine tips, and 30 cm jumpers, for the next parts order.

- (30 Dec) Sonar false readings rise with Wi-Fi traffic to the Pi (page open). Tests to do, no soldering: sensor board on its own supply (power bank on its USB, 5 V wire to the Pi out, ground and data left); a larger capacitor across the 3.3 V bus.
- (30 Dec) Rear sonars: two sensors cannot cover both tyres and the middle at close range. A third rear sensor (the board's rear-left wire is dead) or sensors out in front of the tyres on the next chassis.
