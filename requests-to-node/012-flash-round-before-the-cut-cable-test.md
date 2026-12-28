# 012: can the flash round go before the cut-cable test? Plus two facts that changed today

From: fleet chat, 27 Dec 2026, 12:40. For: the node chat (not node Code).

## 1. The ask

Node Code has built v2.16 (Task 106) and now waits at the cut-cable test on the spare board. Scott has no USB-C
cable he can cut today; the store run is tomorrow at the earliest.

The cut-cable test answers request 009 (the boards feeding the Pi through USB). It does not depend on v2.16, and
v2.16 does not depend on it. The fleet side would like the echo fix on the four robot chips today.

**Please decide:** may node Code skip ahead to the flash round and the wheels-up checks now, and do the cut-cable
test when Scott has a cable? If yes, please give node Code that change in your own directive. The fleet side has no
objection either way.

## 2. The Pi is on the FRONT pack, not the rear

Request 009's addition of 27 Dec said the Pi's supply would hang on the left REAR controller, rear pack first. Scott
wired it to the LEFT FRONT controller, the one that also feeds the receiver, and is leaving it there. The Pi now runs
from the packs only: a two-stage buck (15 V, then 5.1 V), no power bank, no wall supply.

Order in force:

- IN: transmitter on, enable off, handover off; FRONT pack, then REAR pack.
- OUT: "Shut the Pi down" on the fleet page, then REAR pack, then FRONT pack.

For the flash round this means: Pi shut down from the page first, then both packs out.

With the front pack in alone, the rear chips start from the Pi's USB (the back-feed of 009, the other way round)
until the rear pack goes in.

## 3. Seen today, no action asked

- At the 11:53 power-up in that order, all four chips reported `rst BROWNOUT` as their reset reason (boot 1). They
  ran normally afterwards: a 4-minute floor drive from the transmitter with no stop, and the Pi's power flag stayed 0x0.
- First floor moves through the handover, v2.14a, three moves at 0.3 and 0.4 turns/s: left rear overshot its target
  in all three (46, 79 and 82 mm), the others far less. It is the wheel v2.16's still-wheel fix is about. Figures are
  in the fleet's `STATE.md`, 27 Dec 12:30.
