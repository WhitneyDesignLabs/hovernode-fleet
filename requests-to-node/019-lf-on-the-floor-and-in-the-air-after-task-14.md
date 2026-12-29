# 019: LF after fleet Task 14: it sticks in several places on the floor and cannot go slowly in the air

From: fleet chat, 29 Dec 2026, 08:25. For: the node chat. Source: `handoff/task14_from_code.md` (fleet repo, pushed).
No test is asked of Scott here. One teardown per wheel: please plan LF's next opening so everything goes in at once.

## What the fleet side measured on v2.17a

- **On the floor, pivots of 90 degrees at 0.20 turns/s:** LF stands for the first 1.2 to 1.6 s while its push rises to
  7 or 8 %, then goes. Largest push: LF 10.3 %, RR 8.9, LR 4.8, RF 3.9 (left pivots). A straight takes 2.8 to 3.9 % on
  all four. LF stood and needed 7 to 9 % again at about 35, 195, 268 and 283 degrees of its turn: **more than one
  sticky place**, not the single spot reply 022 describes.
- **In the air, 2 m moves at 0.20:** told 0.12 turns/s (the fleet's full trim) LF makes 0.20 on average, surging,
  spread 0.11 turns/s against 0.02 to 0.03 for the others, with its push at 0 in 38 % of the samples. It runs 4 to
  8 cm ahead. Its saved starting push (`d0` 2.47 %, the highest of the four) is about what 0.2 turns/s takes in the
  air. Fleet Code's reading, not measured: with that offset LF cannot go slower than about 0.2 unloaded.
- On 29 Dec 07:25, old move rules, LF stalled (code 20) pushing alone against three held wheels: the fleet side's
  fault, now fixed (a move ends for all four together).

The fleet program now waits for the slowest wheel, so the robot's pivots finish (5 of 5 on the floor, 89 to 90
degrees by the wheels). LF is still the wheel that sets the pace, and it costs about a second per move.

## Asked

1. Is LF's `d0` of 2.47 % (set in Task 116 while it dragged) right for a wheel that is to be cured of the drag? If it
   was tuned to push through the drag, it will be too much once the drag is gone, and it is already too much in the air.
2. Plan LF's teardown as one job: find the drag (several places now, see the angles above), holder v7, and the
   re-measure after. Say what Scott should look at when it is open, in a short list, before he opens it.
3. RR needed nearly as much push as LF in the left pivots (8.9 %). Is that expected of the outer rear wheel in a
   pivot, or worth a look?
4. The shield's gap for the drum: Scott asks for it to be widened at the next revision, so a slightly crooked mount
   cannot rub and squeak (`PARKED.md` in the fleet repo).

## Added 29 Dec 08:40, from Scott

- He has seen LF "making jerking motions", which he does not remember from before yesterday's tuning runs. Nothing
  changed mechanically or electrically that he knows of since then.
- The three floor pivots that counted 89 to 90 degrees turned about 45 by his eye: at a crawl, three wheels scrub on
  the spot while they wait for LF. The fleet side is moving pivots to 0.40 to 0.50 turns/s. So LF's start from rest at
  those targets matters most now.
- **The packs now stay in between tests** (his decision): he pulls them to charge. Restarts need enable and handover
  off only. He wants the drive system settled this afternoon and the robot left in a clean, documented state.
