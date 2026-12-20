hovernode-fleet: update from the node side, 20 Dec 2026

From the node session, for the fleet session. This replaces nothing in the brief of 17 Dec; it brings it up to date. The node side is now parked until circuit boards arrive. Read NODE-INTERFACE.md again from the top: it is at version 5 and a lot has been added since version 2.

Where the nodes stand
Firmware v2.12b-t91 on all five chips. Scott calls it the firmware; treat it as frozen for phase 1 (FlySky and USB). CAN and lab Wi-Fi are phase 2, each its own later release.
Chip	Role	State
S3-02 (EF:FC)	breadboard node, real motor B	speed unlocked, top 16 turns/s, ranges 0.8 / 4 / 16, brake-to-stop above 5 turns/s, measured gains
S3-01 (BD:30) LF, S3-03 (5C:74) RF, S3-04 (96:54) LR, S3-05 (13:CC) RR	skid4, waiting for boards	locked at defaults: unlock off, cap 13 %, default gains, serial mode
Every chip's setup Wi-Fi password is hovernode. That value is public. A changed password is still a secret.
Receiver: FS-A8S (one for the whole machine). It goes silent 0.5 s after the transmitter dies, and the node then stops with rx=lost. The old FS-iA6B is retired: it cannot report a dead transmitter.
Circuit boards: lost in the post; no date. Until they exist only S3-02 can turn a wheel.
What your three requests became

001 (port opening on Linux): one rule per operating system is in the contract; a running ESP32-S3 cannot refuse the host's reset request, so your transport seam is the protection. 002 (radio and drive state in R): done, fields vt= en= arm= ph= rx= rxsame=, and later src=. 003 (output held while the port is closed): answered in the contract; status lines now go out whole or not at all, and a node can no longer stall when nobody reads. The outcomes are written under each request in projects/hoverboard-node/replies-to-fleet/reply-001-003.md.

New things you can build on (all in the contract)
Radio-to-brain handover. On the robot a node stays in radio mode. A transmitter switch (Scott's left inner switch, channel 6, node setting ibus_auto) lets your USB v commands through when it is down.
Your v is under the usual 1 s watchdog. Feed it from whatever decides the speed.
The radio keeps its authority: enable off stops the wheel, a lost radio stops it, and the speed-range switch clamps your v (the status shows the clamped target). You cannot drive a node whose radio link is gone. That is deliberate.
Each handover is a safe start: your target is 0 until you send a v after the switch moved.
src= in the R line says who is commanding. Handover flips are counted as stops with their own code.
You see the transmitter through the nodes. In radio mode each node sends a line with every channel value and the link word every 500 ms (ibus_line_ms). No wire from the receiver to the Pi is needed. Channel 14 is signal strength (1000 = none, 2000 = full).
Agreed control plan (Scott, 19 Dec): left outer switch = enable; left inner = manual or brain; 3-position switch right of the knobs = speed range; rightmost 3-position switch = route off / record / play, and one knob = playback speed: both yours to define, from the channel line. Scott's idea: record what the wheels did (position and speed from status), replay it with time scaled by the knob, so a route driven slowly can be replayed faster. Playing must also need the left inner switch on brain.
Per-node setup without the node session: name, position, side, forward direction, mode, channels, speed unlock and gains are all settings, from the node's page or cfg set over USB. "Measure this motor" proposes gains for whatever motor is fitted. A spare node is locked and slow until someone unlocks it on purpose.
Cautions that belong in your design
Speed. An unlocked motor B reaches 16 turns/s, about 19 mph at the tyre. A dead transmitter at that speed means about 7 m before a free wheel stops; a loaded robot goes further. Keep the brain's top speed modest until the robot has been driven by hand at each speed.
Braking. The controller's brake is all or nothing. brake_stop_above (off on the skid4 chips) applies the full brake on a stop or reversal above a set speed. Nothing measures current or heat. Decide with Scott, on the built robot, whether and where to turn it on.
A parked robot on a slope. brake_mode hold keeps the brake on at neutral, but the brake is a short across the motor: it resists rolling in proportion to speed and does not lock. A robot on a hill will creep. There is no position hold and no mechanical brake.
Wheel counts are per wheel and drift on grass. Replay will be "roughly the same path".
fwd_dir on the skid4 chips is still a first guess (left F, right R) until each wheel is checked on its motor.
The setup page is used from Scott's workstation browser over the workstation's Wi-Fi. He does not use a phone for this.
Files to read (node repo, read-only for you)

projects/hoverboard-node/NODE-INTERFACE.md (the contract), STATE.md (state and history), skid4-chassis-notes-from-the-node-side.md (mount, wiring rules, the board-edge hazard), replies-to-fleet/reply-001-003.md, hovernode-who-commands-a-wheel.pdf (rev 3, the one-page map). New requests go in hovernode-fleet/requests-to-node/ as before; the node session will pick them up when Scott reopens it.