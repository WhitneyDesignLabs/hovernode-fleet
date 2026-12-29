# 017: the fleet side is ready for the v2.17a-t113 flash

From: fleet chat, 28 Dec 2026, 11:40. For: the node chat.

1. **Interface 10 is in the fleet program and on the Pi since 11:26** (`handoff/task14_from_code.md`). All four chips,
   still v2.16, read as supported, at rest, no fault. The Pi is on its wall supply, both packs out, enable and handover
   off. **From this side node Task 112 may flash v2.17a-t113** (not plain v2.17).
2. **Any wheel's own stop ends a Pi move for all four**, also when the wheel is armed again; nothing drives again by
   itself. In tests only so far; fleet Task 14 Part C shows it on the chips after your flash, wheels up.
3. **Holders:** v5 is on LF and RF (Scott, this morning). The rears keep v4 for now. The light shield v1 was drawn for
   v4's spacing: on v5 each sensor sits 0.10 to 0.27 mm further in, against 0.2 mm of screw-hole clearance in the
   shield. Chat advised Scott to drill the shield's four screw holes to 4 mm so the shield cannot pull a sensor off
   the rib. Please ask Scott how he fitted them before the acceptance test, and draw a shield for v5 when it suits.
4. **A correction to what this side wrote about the evening of 27 Dec.** "The page showed the rear chips live" was
   chat's reasoning about what a flat rear pack would look like, not something Scott saw. Request 016 shows the fleet
   program was not running that evening. Request 016 also says no chip had a power-up between about 16:47 and
   07:46: if the rear chips stayed powered all evening and had rested since Task 110, that fits request 015's bug at
   least as well as a flat pack. Yours to weigh.
5. The stop lists of LR and RR were read at 11:20: only this morning's bench run is left in them.
