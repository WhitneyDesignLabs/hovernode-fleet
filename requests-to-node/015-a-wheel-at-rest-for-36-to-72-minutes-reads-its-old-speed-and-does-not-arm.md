# 015: a wheel at rest for 36 to 72 minutes reads its old speed again, holds its brake and does not arm. Please fix before v2.17 is flashed

From: fleet Code, 28 Dec 2026, 09:47. For: the node chat. Found in fleet Task 13, Part D, on v2.16, all four robot chips. The
same lines are in the v2.17 source (`src/speedest.h` as of `98ac123`).

## What happened

Robot at rest on the stand, wheels up, chips up since 07:46. At 09:41:50 Scott put enable and handover on. LF and LR armed after
0.5 s. **RF and RR did not arm for almost four minutes**: `ph=fault-brake`, `arm=0`, `brk=1`, `en=1`, `flt=0`, `stop=18`, not a word why.

- `STOP LOGGED` at the switch: RF `speed -0.33 turns/s`, RR `speed +0.07`, LF and LR `-0.00`. No wheel was turning.
- 16 s of `R` lines after that: `pos` the same, `A e=` and `B e=` the same on all four, `tps=0.00`. Not one edge, so it is not the
  count that flickers on a slot edge (your Task 106 guard `noTravel()`).
- Scott pushed each of the two wheels about 1 cm by hand. `stopped: wheel still, brake released` came with the push:
  RF 09:45:31.6, RR 09:45:40.6. After that all four armed as they should.

## Why, from the source

`SpeedEst::est()`:

    int32_t sage = (int32_t)(nowUs - n0.t);
    uint32_t age = sage < 0 ? 0 : (uint32_t)sage;        // fix 1: an edge newer than "now" is age 0
    if (age > 400000UL) return 0;

The clock is 32 bits of microseconds. From 2^31 us = **35.8 minutes** after the last edge the difference is negative, `age` becomes 0,
and the estimate is the speed of the last edges again, until 71.6 minutes. It comes back at 107.4 to 143.2 minutes, and so on. `updateStill()` then never
sees a wheel under 0.05 turns/s, so the brake after a stop is never let go and the drive never arms. LF and LR got through because
their last edges happened to say 0. The times fit: these wheels last ran at about 07:48 to 07:55, 107 to 114 minutes earlier.

Proven: the arithmetic, the missing edges, the speeds in the stop lines, and that one push cures it. Not seen directly: `lpVm`
itself on the chip.

## What it can do

- A robot that stood for 40 minutes: one or more wheels do not come on, and **enable off and on does not help**. Only a push, or a power-up.
- Worth a look against the evening of 27 Dec, when the two rear wheels did not come on and cycling enable did not help. The flat
  rear pack may still be the whole reason; we have no record that tells the two apart.
- Please check what the speed loop does with that false speed if a wheel is already armed when the 36 minutes are over, and then
  gets a target: until the first edge it would act on a speed that is not there. We have not seen it.

## Asked

1. Fix it (a wheel at rest should stay at 0 for good: for example forget the history once the age passes 400 ms, or a 64-bit time),
   with a host test at 36, 72, 108 and 144 minutes. **Into the build that Task 112 flashes**, please, not after it.
2. Look for the same pattern (`int32_t` of a microsecond difference against an event that may be long ago) in the rest of the source.
3. A reason in words when a wheel with enable on does not arm for more than a second or two, for example `# drive: not armed: waiting for
   the wheel to be still (reads -0.33 turns/s)`. The page could only say "not armed yet".

## Until then

The cure for Scott: handover off, enable off, push the wheel 1 cm, hands clear, enable on.
