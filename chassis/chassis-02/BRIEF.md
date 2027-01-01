# Chassis 2: starting brief for a new session

Written by the fleet chat on 31 Dec 2026 from Scott's spoken notes that evening. This is a hand-over, not a
design. Nothing here is decided unless it sits under "Decided by Scott".

## 1. What this session is for

Scott wants to brainstorm and then design the second machine built on his HoverNode wheel nodes. It is
larger and heavier than chassis 1, goes outdoors, and carries a robot arm. First output he has in mind: a
rough design in CAD and a **3D-printed scale model**, before any steel is cut.

He is in brainstorm mode. Talk first. Do not open with a plan, a task list or a calculation.

## 2. Where this session sits (proposed by the fleet chat, for Scott to confirm)

Three kinds of thing, kept apart:

| Layer | What it is | Who owns it |
|---|---|---|
| Node | One wheel: motor, controller, chip, encoder, firmware | node chat and node Code (`CNC-fusion-bridge/projects/hoverboard-node/`) |
| Fleet | The brain's software: talks to nodes, moves the machine, sensors, recordings, nets | fleet chat and fleet Code (this repo) |
| Chassis N | One machine: frame, wheels, power, sensors, payload, and what it is for | one session per chassis |

- **The newest chassis session holds the big picture.** From now that is chassis 2.
- **Requests flow downward as numbered files, never as loose words:** chassis 2 asks the fleet side in
  `requests-to-fleet/`; the fleet side asks the node side in `requests-to-node/`.
- **Chassis 2 does not edit fleet programs or node firmware.** It asks.
- **Chassis 1 (`skid4`) stays with the fleet chat** as the software testbed. What is built there (map,
  location, routes, nets) is meant to carry over.

## 3. What Scott said he wants

His words, lightly ordered.

- **Named places.** "If I say go to the fridge, it could go to the fridge." The same for the charging dock,
  a room, the driveway.
- **Security duty at the Prescott property.** "A patrol every 2 hours with a camera system on it, and
  returning to a docking station would be a nice proof of concept." Down the driveway to the mailbox, along
  the fence line, to the address monument. Maybe check what is in the mailbox.
- **It carries his robot arm**, for manipulation.
- **Bigger everything:** payload, battery bank, onboard inference, several cameras, lidar.
- **Two layers of autonomy on board**, and a frontier model asked over the API case by case, "keeping token
  and expense in mind".
- **Suspension** is a topic he wants to raise himself.
- **Six wheels** was his earlier thought for this machine; he has since said "4 or 6 or 8".

## 4. Decided by Scott

- **The encoder stays.** The optical drum encoder of the node is not redesigned for outdoors. "I don't want
  to go reinventing the wheel." The answer for dirt is **larger wheels** (the pneumatic or off-road
  hoverboard wheels) and **a skid plate round the encoder**.
- **The same motor controllers** (RioRand ZS-X11H) and the same node design.
- **Power at the 51.2 V pack level**, a much larger bank than chassis 1, with voltage and current sensing on
  board.
- **PCBs, not perf board.** Plug-in modules on leads, or a small PCB. No hand-wired protoboard.
- **Chassis 2 is built at Prescott.**

## 5. Facts in hand

### The arm (Scott's estimates, from memory; he will check)

| | |
|---|---|
| Weight | about 50 to 60 lb (23 to 27 kg) |
| Reach | about 3 ft (0.9 m); sweeps a circle 5 to 6 ft across |
| Drive | stepper motors with stepper drivers |
| Supply | he ran it at 36 V; the drivers' top voltage is **not known yet** |

- **It has been driven before.** A few years ago this arm rode on two hoverboard motors with these same
  controllers, at 36 V, with two front casters, on gravel. The motors coped. The casters were the problem:
  too much weight on them, and it stuck until they swung round.

### Voltage

- Scott: the controllers are rated to 60 V. On the bench one ran from a fully charged 51.2 V pack (about
  56 V) at high speed for 5 to 10 minutes, with a piece of wood dragged hard on the tyre as a load. He
  believes this is written up on the node side and that there may be a clip.
- **Not yet proven:** the same under heavy driving on a machine. His plan is a temperature sensor on the
  controller when that is tried.

### What chassis 1 is (for scale)

- Four nodes on a steel-wire milk crate, two 36 V hoverboard packs, a Raspberry Pi 3B, five sonars.
- One wheel turn is 0.5021 m. The encoder gives 328 counts per turn.
- About 39 cm long and 49 cm wide over the tyres. See `../chassis-01-skid4-crate/`.
- Node firmware v2.17a-t113, interface 10, treated by the fleet side as the frozen baseline.

### What chassis 1 taught (carry these in)

- **Skid-steer scrubs.** Heading from wheel counts alone drifts badly; a gyro fixed it. Pivots on grippy
  floor stall a wheel now and then (one wheel fails to break loose in about 1 turn in 11).
- **Power:** the Pi died when a pack ran empty, with no warning. Chassis 2 needs pack sensing, a clean
  shutdown, and a switch for the brain's supply.
- **The Pi's memory card was cracked by a zip tie.** Guard the card; keep a spare.
- **Sonars:** good from 2 cm to 1 m, blind spots at the corners and straight behind, false short readings
  when there is Wi-Fi traffic. Plan coverage all round from the start.
- **Wires:** hand-soldered perf board cost a day and one dead channel.
- **USB:** four wheels used all four USB ports of the Pi. More wheels need a hub or the planned CAN link.
- **People:** no riders until frame and brakes are proven for a person. Every move made by the brain waits
  for Scott's "ready". He keeps a stop in his hand.
- **A dock** was wanted from the first week: the robot should be able to charge without being carried.

### Things Scott owns that may go on it

- A drone flight controller that runs ArduPilot, with GPS. He may move it to the robot.
- Possibly a Jetson Orin Nano Super for onboard inference: ask him whether he has one to spare.
- On order for chassis 1: GY-521 gyro chips and a Pi camera.
- An Ender 2 Pro printer at the Arkansas lab (small bed: check its size before scaling the model), and
  larger tools at Prescott.

## 6. Open questions, roughly in the order they bite

1. **The arm's real numbers.** Weight, reach, where its weight sits when stretched out, what it lifts, its
   base bolt pattern, its drivers' top voltage. These set wheelbase, track and where the battery goes so
   the machine cannot tip. Ask for photos with scale tape and a few tape measurements; that is how Scott
   likes to give geometry.
2. **Voltage margin.** A pack called 51.2 V is usually sixteen lithium iron phosphate cells and charges to
   about 58 V: check the pack's label. That is close under a 60 V rating, and braking can push the supply
   above pack voltage. Find what the node side has measured before trusting it; ask the fleet side, who ask
   the node side.
3. **Terrain.** Driveway surface, slopes, kerbs, how far the patrol is, weather. These choose wheel size,
   ground clearance and whether suspension is needed.
4. **How many wheels, and how it steers.** Skid-steer with 6 or 8 wheels scrubs harder than with 4. Look at
   what others do (rocker, centre wheels set lower, and so on) before drawing.
5. **Who drives outdoors.** ArduPilot has a ground-vehicle version that already does skid-steer waypoint
   routes and return-to-home. The fleet program also moves the machine. Decide early which one is in
   charge of the wheels, and what the other one does. Do not build what already exists.
6. **Knowing where it is.** Indoors: map plus sonars or lidar, wall tags for named places. Outdoors: GPS
   with wheels and gyro, a tag or marker on the dock for the last metre.
7. **The brain.** What runs on the Jetson, what stays on a Pi, what is asked of a frontier model and how
   the cost is capped.
8. **The dock.** How it charges a 51.2 V bank without a person.
9. **Order of proofs.** The fleet chat's suggestion: patrol and return to dock first, the arm and the
   mailbox second.

## 7. Ways of working Scott has set

- One thing at a time. Each reply ends with his next line and which window it goes in.
- Research what exists and what is best practice first. Ask about assumptions before running numbers.
- Weights in pounds first, kilograms alongside.
- Check every measurement he gives against photos and the other numbers; say when something does not add up.
- Keep a media log for the video as the work goes (renders, photos), in the project's media folder, not in
  Git.
- This repo is public: no passwords, keys or Wi-Fi details, no pictures that show the shape of a house,
  nothing about his travel.
- Physical safety comes before the task: people, animals, property, then the job. Stop and ask before
  anything physical or anything that cannot be undone.

## 8. A way to start

1. Ask Scott to describe the machine as he sees it, and let him talk.
2. Get the arm's numbers and a few photos.
3. Sketch two or three layouts as simple solids (4, 6 and 8 wheels, arm position, battery position), and
   show them side by side.
4. Print the one he likes at small scale.
5. Only then write requests to the fleet side.
