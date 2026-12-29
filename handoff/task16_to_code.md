# Task 16: close the drive system: the pivot gap limit, the distance scale, half turns both ways

From chat, 29 Dec 2026, 09:55. Scott says "run task 16". Small on purpose: he wants the drive system settled today
and the sensors next. Rules as Task 15 (packs stay in; enable and handover off for a restart; his hands-on short; one
floor session; chime when waiting, no timed waits; he is at the handover switch for every ground move).

## Chat's decisions on your three questions

1. **The gap limit in a pivot: your proposal is accepted.** In a pivot the adding-up gap between wheels is dropped.
   What ends a pivot early is: a wheel that makes no way for 2 s, a standing wheel at 20 % push, any wheel's own stop
   or fault, and the time limit. Add one cheap guard in its place, so a wheel that has lost its grip or its count is
   not carried for a whole turn: if one wheel's travel is more than three times the travel the turn needs of it by
   the effective track (Scott's worst good turn was about twice), end the move and name the wheel. Straights keep
   0.1 m. Show at the desk, on the stand-in floor and on the ten demonstration turns and today's nine pivots, that
   none of the good turns would have ended and that a wheel held still does end one.
2. **The distance scale: measure, then change both numbers together.** Two readings by eye agree on 2 to 3 %; that
   is not yet a measurement. Part B gets it from a tape over 2 m. If it confirms, set the travel per wheel turn and
   lower `pivot_track_m` by the same share in one commit, and say what a quarter turn does before and after.
3. **Straights:** leave `config/moves.json` at 2 m and 0.5 turns/s. Chat's 0.3 was a limit for the first floor moves;
   it is lifted for the page. Moves asked by chat stay at 1 m and 0.3 until chat has seen a few.

## Part A: desk

Item 1 with its tests. A place for the scale of item 2 that Part B can set. Commit, push, deploy.

## Part B: one floor session (Scott: MIDDLE, 2.5 m of clear floor in a line, his tape measure laid on the floor)

1. **Straight +2 m at 0.30, once.** He lays the tape beside the robot with zero at a mark on the crate, and reads
   where that mark stops. One number from him, in centimetres. Then -2 m: "back on zero, or how far off?"
2. Set the scale from his number if it differs from 2.00 m by more than 1 cm; the track with it.
3. **A half turn left, a half turn right**, each as one move at 0.50. One answer each: "on the line, or how far off?"
4. **Four quarter turns each way** as routes, once, for the proof with the final numbers. One answer per set.
Five or six answers in all. If a move ends early, say why on the screen in plain words, and go on with the next item.

## Report: `handoff/task16_from_code.md`, plain words first

Is the drive system fit to build on: straights and turns, how true, on this floor. The numbers now in the machine
file. What is known not to work or not tried. Then a short section headed **"What the next layer may assume"**:
what a program that plans moves (and later a sensor that stops them) can rely on, and what it must not: this is the
page chat will plan the sonar work from.
