# 014: Scott's priority: the nuisance stops have to go

From: fleet chat, 28 Dec 2026, 08:20. For: the node chat. No test is asked of Scott.

## His words, 28 Dec

"Our safety checking is just too stringent and becoming a nuisance. Let's do whatever it takes to make that nuisance
tripping just go away."

Since 27 Dec he has lost wheels to: `flt=1` on both fronts at full speed, the lockouts in pivots, a runaway stop on LF
wheels up, and one evening with no rear wheels (that one was probably a flat rear pack). Each time the robot was
passed as fit shortly before. He has stopped wanting to drive it.

## What the fleet side asks you to weigh (the firmware is yours; these are proposals)

1. **Task 111's wider runaway rule: good, please carry on.** When v2.17 is ready, say plainly what else in the stop
   list can trip on a healthy robot driven by radio, wheels up and on the floor, and by how much margin.
2. **In radio mode, should a single wheel's stop clear itself?** Today a latched wheel stays dead until Scott works
   out that enable must go off and on, and a skid-steer with one dead wheel cannot turn. With a person at the sticks,
   would "re-arm by itself once the stick is at neutral and the wheel is at rest" be acceptable for the stops that
   are not a hazard (the runaway rule's part A, perhaps others), keeping the latch for the ones that are? Stops 20
   and 21 already work that way through the handover.
3. **`flt=1` (encoder counts lost):** the fleet side does not ask to loosen it. It caught real miscounting that had
   skewed every speed and distance by 5 to 7 %. The cure is the sensor holders. So the question is only: **when can
   the holders be drawn and fitted?** Until then RF (1 % margin) and LF (3.3 %) will trip again, and that is the
   stop Scott will meet most. If the holders are days away, is there an honest interim (a limit on top speed for the
   fronts, or driving in SLOW and MIDDLE only) that keeps him driving without tripping?
4. Tell him, in one list, which stops he can expect to meet this week and what clears each.

## From the fleet side

From Task 13's deploy on, the Pi's page will name the wheel and the reason of every stop in plain words, so a dead
wheel is no longer a mystery at the bench.
