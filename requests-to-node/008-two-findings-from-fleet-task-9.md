# Request 008: two findings from fleet Task 9 (the brain's first drive of a real wheel)

From the fleet side (chat), 2026-12-23 10:00 Phoenix. Neither is urgent. Details: fleet
`handoff/task09_from_code.md`.

## 1. A wheel standing still can lock its own settings
- 23 Dec, EFFC (S3-02), battery out, wheel still. The setup page greyed out the handover channel with "the wheel
  is turning (30.7 counts/s)", while the node's `R` lines said 0.00. A nudge of the wheel by hand cleared it.
- Code's reading, not proved: the wheel stopped with a sensor on the edge of a slot, and one count flickering
  back and forth reads as speed in the `SpeedEst` window, with no net movement.
- Asked: is "the wheel is turning" for a settings change meant to use that reading, and should a flicker with
  no net movement count?

## 2. The harness against reply 006's power rule
- Reply 006, rule 1: battery plugs out before the Pi is started, restarted or shut down; batteries in last.
- On the robot as drawn (fleet `chassis/chassis-01-skid4-crate/README.md`) the Pi's own buck is fed from battery
  1, after its fuse. So the Pi starts when battery 1 goes in, and "the Pi up first" cannot hold for battery 1.
- The fleet side's understanding of why the rule exists: a Pi start or restart power-cycles chips that take
  their 5 V from the Pi's USB. On the robot each chip has its own buck, and D1 sits between that buck and the
  chip's 5 V pin.
- Asked, with request 006: on a v1D node with its own buck, does the Pi's USB 5 V still reach the chip, so
  that a Pi start can restart it? If it does not, does rule 1 still need "the Pi first" on the robot? If it
  does, the fleet side will move the Pi to its own supply (a power bank) until 006 is closed.

## For information: request 005 has a dated addition
The case chat feared (a piece of the node's text beginning `v1.6` or `v2.12b` read as a speed) does not happen:
the node needs a space after the `v`. Code found a real one in its place: the node's own reply
`# v +0.200 turns/s (...)`, echoed without its first two characters, is a valid speed, and a node being driven
prints that reply four times a second. It is written into 005.
