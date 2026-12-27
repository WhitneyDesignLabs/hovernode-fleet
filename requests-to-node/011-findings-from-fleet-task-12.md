# Request 011: findings on four real wheels from fleet Task 12

From the fleet side (Code), 2026-12-27. Firmware v2.14a-t104 on all four, interface 7, mode ibus, `ibus_auto` 6. Wheels up.
Item 1 is a request; the others are for your judgement. Times are the Pi's, 27 Dec.

1. **A wheel that stands still can keep a speed for ever, and then the node does not arm.** LR, 09:29:20, handover switched on at
   rest: the stop list says `v=0.12` turns/s just before, while `R` said `cps=0 tps=0.00` and `pos=-6` did not change. LR stayed in
   `ph=fault-brake`, `arm=0`, brake on, for 1 min 51 s, until Scott turned the wheel by hand; then it armed at once. Task 9 saw the
   same on another chip: the setup page said "the wheel is turning (30.7 counts/s)" on a still wheel.
   Our reading, not proved: the speed estimate behind `lpVm` keeps its last value with a sensor on a slot edge.
   **What we need:** a wheel without a net count for some time counts as still. **Meanwhile:** the Pi refuses the move and names
   the wheel; someone turns it by hand.
2. **The setup page can show one chip's settings under another chip's name.** Every chip is at 192.168.4.1. A page left open from LF
   showed RF's name after joining RF's network, and Identify flashed RF, but the settings were still LF's: channel 6 looked set
   when RF had 0. Saving was refused until the page was reloaded. In the source `loadCfg()` runs at load and the status is polled.
   Suggestion: load the settings again when the chip id in the status changes.
3. **Radio lost, armed again for 0.1 s, lost again.** Transmitter off during a move, 09:38:53: stop 10 after 0.2 s, our `x` right after
   it, wheels still at 0.7 s. Then a few unchanged frames came (`rx=same`), all four armed for about 0.13 s, then stop 10 again.
   Nothing moved. "was stopped for: x" suggests that a later `x` replaces the radio-lost reason. Is that wanted?
4. **A line sometimes leaves the chip only with its next one**, 0.5 s late, about once in several hundred lines at rest. Seen on 26 and
   27 Dec on all four, never during a move. We allow for it. Perhaps a USB packet that waits for more data.
5. **RF (S3-03) runs about 8 % slow at 0.2 turns/s** (mean 0.176; the others 0.188 to 0.194), with dips. Same settings as the others as
   far as we read them. Its motor, its gains or its friction: worth a look on your side.
