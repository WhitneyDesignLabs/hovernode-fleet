# Chassis 01: skid4 on a milk crate

Started 2026-12-20 by chat (fleet session) with Scott. The design record for the first machine. Kept current as
decisions are made; measurements are marked with who took them and when.

## POWER RULE (22 Dec; changed 27 Dec, when the Pi went onto the front pack)
1. Battery plug OUT before any chip is plugged in, unplugged, reset or flashed by hand. Before the Pi (or the fleet program on
   it) is started, restarted or shut down: enable OFF and handover OFF on the transmitter; the packs may be in. Power in:
   front pack, then rear pack. Power out: "Shut the Pi down" on the page, then the rear pack, then the front pack.
2. With a battery in: wheels off the ground or the robot blocked, nobody on it, nothing in the wheels.
3. A Pi restart cuts the power of every chip fed from its USB. A wheel kicked, 2 of 2, when its chip powered up with
   the motor controller already live (`requests-to-node/006-*.md`; the cause is not proven).

## What it is
A four-wheel skid-steer yard robot. A steel-wire milk crate is the body; four HoverNode wheel nodes bolt under
it; two hoverboard packs, a Raspberry Pi 3B (the brain) and one FS-A8S receiver ride in or on it. Driven by a
FlySky FS-i6X, with the brain watching, and later driving when the transmitter's handover switch allows.

## Fixed inputs from the node side
Source: `CNC-fusion-bridge/projects/hoverboard-node/skid4-chassis-notes-from-the-node-side.md` (20 Dec) and
`fusion_mount_v2p1.py`. Not ours to change.

**The mount (welded steel v2.1, the same part on all four wheels, not mirrored):**
- Sits above the axle. Its top plate is the mounting face; the chassis bolts down onto it.
- Mounting face about 23 mm above the axle centre (underside of the plate at 20 mm, plate 3.26 mm).
- Lowest steel of the mount 20 mm below the axle centre.
- Top plate: from 12 to 70 mm inboard of the wheel's inner (cover) face, so 58 mm along the axle.
- Four M6 slots, 6.6 mm wide. Along the axle, bolt centres can sit from 17 to 29 mm and from 45 to 63 mm
  inboard of the wheel's inner face (pairs 16 to 46 mm apart).
- **To check on a real part:** the notes say slots 80 mm apart across a 100 mm plate; the v2.1 script says 84 mm
  apart (rows at -44 and +40 mm from the axle line) on a 104 mm plate (-54 to +50). Scott to measure one welded
  mount. Note the plate is not centred on the axle either way.
- Two M8 clamp screws enter from the side (the -54 mm side); a wrench must reach them.
- Axle tip about 57 mm inboard of the wheel's inner face; hall and phase leads leave there.

**Keep clear:** the gap between the wheel and the mount's inner ear (encoder drum on the wheel, two optical
sensors and a printed light shield on the mount). No wire, bracket or crate wire in it; avoid direct sun into it.

**Wheels:** about 6.5 in (165 mm) across, so the mounting face is about 106 mm and the mount's lowest steel about
63 mm above the ground. To be checked against the real tyres.

**Electronics per wheel:** one RioRand ZS-X11H, one node board stacked on it, one small buck converter. Not
weatherproof. Sensor leads 15 to 20 cm; RioRand harness about 10 cm; USB socket and BOOT button reachable.
Board v1D has a 5 V track 0.16 mm from its top edge: no bare board edge near the crate's wire. Where the stack
sits is a node-level decision: we propose a place and leave it adjustable; the node session draws the bracket
once a board exists. No boards yet (lost in the post).

**Power:** two hoverboard packs, one for the front pair and one for the rear pair, each through its XT60 and a
short Y to two RioRands, leads 6 to 18 in. The two packs' negatives bonded with battery-gauge wire; positives
separate. One inline fuse per pack before it leaves the yard. Each buck fed from its RioRand's power terminals.

**Radio:** one FS-A8S. Signal to all four nodes; 5 V from one node only, never the four joined. The 1:4 harness
waits for the node session's resistor value. Antenna at least 1 cm from metal, up and outside the basket.

**Brain:** Raspberry Pi 3B, four USB cables, one per node, on its own buck (see "Power harness").

## Cautions that shape the design (node-side update, 20 Dec)
- An unlocked motor reaches 16 turns/s, about 19 mph at the tyre. The four skid4 chips are locked at defaults.
- The RioRand's brake is all or nothing and is a short across the motor: it does not hold a parked robot on a
  slope. There is no mechanical brake.
- Nothing measures current or heat.

## Measurements wanted from Scott
1. Crate: outside length, width, height; wire diameter; bottom grid spacing both ways; any rim, feet or doubled
   wires. Photos of the underside and one corner.
2. One welded mount: slot centre to slot centre across, plate width and length.
3. One hoverboard pack: length, width, thickness, lead exit, weight.
4. One wheel: tyre diameter and width, overall width from the tyre's outer face to the axle tip.

## Open points
- How the mounts fasten to wire: clamp plates over the wires, a sub-frame under the crate, or welding.
- Track and wheelbase (Scott's first thought: about square, 1.5 to 2 ft a side).
- Where the packs ride, and how they are held and removed for charging.
- Where the Pi (in its case), the receiver and its antenna go; cable runs clear of the wheels.
- Protection from rain, grass and dust for electronics that are not weatherproof.
- A master disconnect a person can reach.
- USB between the Pi and the nodes (from fleet Task 5, 21 Dec): one over-current on one Pi port dipped the
  Pi's 5 V for 6 s and hung all four ports until a power cycle; and a Pi restart power-cycles any chip fed
  from its USB. On the robot the nodes should take their 5 V from their own boards, and a powered hub is worth
  weighing. Recheck both when boards exist. (Update, Task 8, 21 Dec: with `dwc_otg.speed=1` on the Pi's boot line,
  20 replugs and a 3 h run gave no hang. The power-cycling of USB-fed chips is unchanged.)

## Measured (Scott, 20 Dec, tape and calipers; the crate is bent, so all nominal)
- Crate: about 330 x 330 mm, 280 mm high. A steel-wire dairy crate with sheet-metal corner posts.
- Wire: structural wires about 7 mm; basket wires about 4 mm; one heavy ring about 9.5 mm round the bottom,
  set in a little from the outside edge. Seen in the photos, not measured: the floor is flat bars one way with
  two rods crossing under them; the heavy ring and the two rods are the lowest steel.
- One hoverboard pack: about 90 x 126 x 48 mm at its widest, ears included.
- Photos: shared media folder, `2026-12-20_13xx_photo_skid4-*.jpg` (8 files).

## Worked out from those (chat, 20 Dec)
- With both mounts of a side inside the crate's 330 mm, the longest wheelbase is about 226 mm (330 less one
  104 mm plate). Track, tyre centre to tyre centre, comes to roughly 440 to 450 mm. So the machine is about
  twice as wide as it is long between axles, and 165 mm tyres leave about 60 mm between front and rear.
- That short a wheelbase turns very easily but pitches easily: a hard stop wants to tip it forward. Heavy
  things go on the floor, not up the sides.
- Wooden runners under the crate, one per side, would let the wheelbase be longer than the crate.

## Fastening options weighed (chat, 20 Dec)
1. **Zip ties, mount plate straight onto the wire** (Scott's lean for a first try). Fast, nothing cut. The
   plate sits on round wire, so it can rock and creep; plasma-cut slot edges can saw a tie. Ties through the
   6.6 mm slots must be the 4.8 mm kind. For a slow first roll with the chips locked, acceptable.
2. **A board inside on the floor, M6 bolts up through the mount's slots between the wires into it.** The wires
   are clamped between plate and board. Nothing cut; the board is also a floor for packs, Pi and electronics,
   and keeps board edges off the wire.
3. **Two wooden runners under the crate, fore and aft**, mounts screwed up into them, runners tied or bolted to
   the crate. Flat seating for the plates, wheelbase free to be longer than the crate, independent of the
   crate's bent shape.

## Measured, second round (Scott, 20 Dec 13:30)
- **Welded mount, M6 slots across:** outside to outside 90.3 mm, inside to inside 77.1 mm. Centre to centre is
  the mean, **83.7 mm, so 84 mm as the v2.1 script says** (not the 80 in the node-side notes). Slot width from
  the same two readings: 6.6 mm, also as drawn. His direct reading was "about 85, could be 84".
- **Wheel:** tyre about 160 mm across; whole wheel about 59 mm wide, not counting the encoder drum.
- With a 160 mm tyre the mounting face is about 103 mm above the ground and the mount's lowest steel about 60 mm.
- **Tyre circumference: about 508 mm** (Scott, 13:39, replacing an earlier slip of "55 mm"). 508 / pi = 162 mm,
  which agrees with the 160 mm across. Working figure: **0.51 m of travel per wheel turn**, unloaded and on this
  one wheel; check under load by rolling one turn on the floor before it is used for route replay.
  At that figure 1 turn/s is about 1.1 mph and 16 turns/s about 18 mph.
- Floor bar width and gap: tabled until needed.

## Decisions
- **20 Dec (Scott): this chassis is temporary.** A quick proof of concept to drive the day the circuit boards
  arrive; a custom welded chassis will likely replace it, taking these dimensions as its starting point.
- **20 Dec 13:39 (Scott): the mounts are wired to the underside of the crate with stainless steel wire**,
  skipping zip ties (first lean, 13:30) because wire is not sawn by the slot edges. He prefers it to wood:
  simpler, and it leaves the gaps between bars free for passing wires. Chat's notes: wire is a conductor, so
  keep cut ends away from boards and terminals; seat each plate on two lines of steel so it cannot rock.
- **20 Dec (Scott): no accurate CAD model needed.** Fusion is available if a working drawing helps.
- **20 Dec 16:43 (Scott): which Pi USB port takes which node's cable.** Looking at the Pi from its port side,
  Ethernet jack on the left, board at the bottom:

  | | Stack next to the Ethernet jack | Stack farthest from the Ethernet jack |
  |---|---|---|
  | Upper port (away from the board) | LF | RF |
  | Lower port (against the board) | LR | RR |

  So left nodes are on the Ethernet side, right nodes on the far side; front is the upper row, rear the lower.
  This is for his cable order only. The fleet program finds each node by its chip id and places it by the
  position saved on the chip, so a cable in the wrong port changes nothing on the page.
  Photo: shared media folder, `2026-12-20_1641_photo_fleet-pi-usb-ports-convention.jpg`.
- **21 Dec: the Pi 3B stays as the brain**, with `dwc_otg.speed=1` on its boot line (top-level `README.md`).
- **21 Dec: the Pi gets its own buck**, not a power bank and not a node's buck (see "Power harness").
- **Idea, not decided (Scott): a false bottom** above the electronics so the crate can still carry cargo.

## Power harness (drawn 21 Dec, not built)
Drawing: shared media folder, `2026-12-21_1612_drawing_skid4-battery-harness-layout-v2-with-pi-branch.svg` (and `.png`).
- Battery 1 feeds the front pair, battery 2 the rear pair. Each goes through its XT60, then one main fuse in the
  positive, then to a tee on an uncut wire that runs from the left controller to the right one. Negatives run the same
  way without a fuse.
- The two packs' negatives are bonded; their positives never meet.
- Each node's buck joins at its own controller's power terminals.
- **The Pi's branch** leaves battery 1's positive after the main fuse: 3 A fuse, XT60, the Pi's own buck set to 5.1 V,
  then the Pi's micro-USB jack.
- The Pi's buck is an LM2596 module (ordered). The XL7015 node bucks give 0.8 A: too small for a Pi. Before one goes on
  a pack: its chip reads LM2596**HVS** and its input capacitor is rated 50 V or more. Set 5.1 V before the Pi is on it.
- With this harness battery 1 (front) also feeds the Pi, so it goes in first and comes out last (the power rule above).

## The Pi's case (21 Dec, version 1, a fit check)
`make_pi3b_case.py` writes a tray and a lid for black PETG, no screws: held shut by two zip ties that can take in a
crate wire, open at the USB and Ethernet end, a slot over the 40-pin header, and a pad on the lid for the Pi's buck.
Sizes are from the published Pi drawing, not measured on Scott's board. The job was sent to the Ender 2 Pro on 21 Dec;
whether it has been printed is not recorded here.

## Obstacle sensors (planned)
Six HC-SR04P, three front and three rear, on a spare ESP32-S3 wired to the Pi's serial pins: `sensor-node-wiring.md`.
Proposed, not built; no firmware.
