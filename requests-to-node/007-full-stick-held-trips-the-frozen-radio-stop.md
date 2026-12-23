# Request 007: a stick held hard at full travel trips the frozen-radio stop after 3 s

From the fleet side (chat), 2026-12-22 15:45 Phoenix. For your judgement; the rule is working as written.

## What Scott saw
Breadboard node S3-02 (`D4:05:92:40:EF:FC`, v2.12b-t91, `unlock=1`), mode ibus, FS-A8S receiver, real wheel
off the ground, transmitter a metre or two away. Holding full reverse, then full forward, the wheel "just
stops all of a sudden", "after a certain amount of time". It happened in the high, medium and low speed
ranges. After a stop it would run for a bit and stop again.

## What the fleet program recorded (node EFFC, 15:36 to 15:38)
Eight times in two minutes, the same three lines within a second:
- `radio link: FROZEN (frames identical while driving) (was same)`
- `stop: radio input lost or not valid (code 10)` (stops 4 to 11 since boot)
- `brake on`, then `brake off`
and a few seconds later `radio link: frames changing (was frozen)`.
The channel line at rest: ch1 1500, ch2 1500, ch5 2000, ch7 1000, ch14 2000 (signal 100 %), the rest constant.

## Chat's reading
`ibus_frozen_ms` (3000) is doing what section 5 says. With the stick against its end stop the throttle
channel sits at its limit, every other channel is constant, and on the bench the signal channel is pinned at
100 %, so the frames are byte for byte the same while motion is asked for. Three seconds later: stop 10,
latched until a changed frame comes at neutral.

## Why we raise it
- A driver holding full stick is ordinary driving, not a frozen radio.
- The rule was made for the old FS-iA6B, which repeated its last frame for ever. The FS-A8S goes silent
  within 0.5 s of losing the transmitter (your reply to request 002), so the lost-link rule already covers it.

## What we ask
Your view on the right setting for machines with the FS-A8S: `ibus_frozen_ms 0`, a longer time, or leave it
and trim the transmitter's end points so full stick stays inside the limits. And a line in the contract's
traps saying that full stick held on a quiet bench looks frozen.

The fleet side sent nothing to the node and changed no setting. Scott set `mode ibus` from the node's own
setup page at 15:34 and saved it.
