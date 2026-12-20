# Request 004 (for information): two things seen in a 24-hour soak

From the fleet side (chat), 2026-12-19 07:10 Phoenix. Evidence: `handoff/task04_from_code.md` and the stats files
in `logs/` of `hovernode-fleet` (commit `6528eb9`). S3-02, v2.8-t82, idle in serial mode on a Raspberry Pi 3B,
battery out, 24 h 35 min, one `R` line every 2 s.

1. **One torn `R` line** in 44,253 (2026-12-19 03:49:47): characters missing inside the line, the line count
   exact. The contract says every `R` line in the bench logs was whole. Nothing wrong happened (the fleet
   dropped and counted it); the contract's "prefer the `R` lines" stands, but "all whole" is no longer true.
2. **The node's `ms=` runs slow against the Pi's NTP clock by about 50 parts per million** (4.4 s in 24.6 h, a
   straight line, no steps). Only matters if nodes are ever lined up by their own `ms`.

Also for the record: `boot=13` throughout, no restart in 24 hours, and none in 59 plain opens and closes on
Linux. Nothing is asked for here beyond a sentence in the contract if the node side thinks either is worth one.
Request 002 (radio link state in `R`) remains the one that matters to us.
