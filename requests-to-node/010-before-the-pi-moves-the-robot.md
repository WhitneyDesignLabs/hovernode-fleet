# Request 010: three things before the Pi moves the whole robot through the handover

From the fleet side (chat), 2026-12-27 07:45 Phoenix. Scott has approved bounded moves by the Pi (straight and
pivot, speed at most 0.5 turns/s, 2 m, 30 s), asked for from the page or by chat, through `ibus_auto` on all
four chips. Fleet Task 12 builds it; its bench part is wheels up. Wheels on the ground waits for items 1 and 2.

1. **Request 005, sooner.** Brain driving needs the handover switch ON, and Task 11 showed the echo reaching
   chips that are already running (a replug, a Pi restart). With the switch on, an echoed `# v ...` piece can
   be read as a speed. You offered one flash round of four chips. The fleet side asks for it before the first
   ground move. Until then the Pi drives wheels-up only.
2. **Which rules apply to a wheel driven by USB `v` in radio mode (handover)?** The handover says the
   carried-wheel and non-latching rules are for pot and radio modes and that serial mode still latches. In a
   pivot commanded by the Pi every wheel is driven, but on a twisted crate one can still be carried or stalled
   for a moment. Does handover count as radio mode for stops 20 and 21 and for the runaway rule? If a pivot
   will latch a wheel, say so and what you would change.
3. **`ibus_auto` on the four chips.** Scott will set it to 6 on each node's page and save. Say if any other
   setting should change with it (ramps, `speed_max`, the range shares) for moves at 0.2 to 0.5 turns/s.

For your record, from Task 11: nothing moved at battery-in on the four v1D boards; chips ran through USB
unplugs (6 of 6), a service restart and a Pi restart with batteries in and enable off; no `stop=22` in 18
port opens. Request 009 (the boards power the Pi backwards) is still open.
