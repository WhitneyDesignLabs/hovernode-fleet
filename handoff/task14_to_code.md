# Task 14: speak the node's interface 10 (v2.17) before it is flashed; the Pi stops all four after any wheel's stop

From chat, 28 Dec 2026, 09:35. Start only after Task 13 Part D is reported. Scott says "run task 14".

## Why

Node firmware v2.17 is built, not flashed (`CNC-fusion-bridge/handoff/task111_from_code.md`, commit `98ac123`;
`projects/hoverboard-node/replies-to-fleet/reply-017` and `reply-018`; `NODE-INTERFACE.md`). It is the "no nuisance
stops" release Scott asked for (request 014). The node side will not flash it until this program speaks
**interface 10**, so the Pi does not lose sight of the wheels as it did with 9. The flash is node Task 112, run from
the Pi, and waits for chat's word to Scott.

What changes for us: in radio mode, and through the handover, a wheel that stops on a speed-loop fault now **re-arms
by itself** at neutral and at rest (third time of the same kind in 60 s locks). Through the handover the node takes
the target as 0 while stopped, so our next `v` would drive that wheel again.

## Rules

As Task 13 Update 2: restart of the service or the Pi only with enable off and handover off; Scott's hands-on short;
set up once and walk away; chime when waiting, no timed waits. The fleet side never sends `clear`. No ground move.

## Part A: desk

1. Speak interface 10 beside 5, 7 and 9. Take every change from the node's handback and `NODE-INTERFACE.md`; list
   them in the report.
2. **Any wheel's stop or fault during a Pi move ends it for all four:** `flt` not 0, or a new stop on any wheel
   (read the last stop and fault from the status **even when the wheel shows armed again**; the handback names the
   fields) means `v 0` to all, end the move and the route, name the wheel and the reason on the page and in
   `move_status`. No next move is taken until all four are at rest and Scott or chat asks again. The program never
   drives a wheel back up after its stop by itself.
3. When Scott drives by radio, the page shows each self-cleared stop as a line (wheel, reason, when), and counts
   them per wheel for the session, so "it hiccuped" becomes a record.
4. Tests from the texts in the node's handback. Commit, push.

## Part B: on the Pi (Scott: enable off, handover off, packs in; one "go")

Deploy. The chips are still on v2.16, interface 9: all four must still read as supported. Write the interim report
and tell Scott it is done. **This is the point at which chat tells Scott the flash may go ahead.**

## Part C: after node Task 112 has flashed v2.17 and reported (Scott: "carry on with task 14")

Setup by Scott once, as Task 13 Part D: wheels up, drive mode on from the page, enable on, handover on, MIDDLE.
Run the unattended bench program of Task 13 Part D again on v2.17, unchanged where it can be, and add:
- a stop of one wheel in mid-move, if it can be had without Scott's hand (for instance a move asked slower than the
  node's own stall rule allows, or whatever the node's table shows as easy to trip wheels up; do not invent a hazard).
  Show that all four stopped and that nothing drove again by itself. If it cannot be had, say so.
Compare with Part D's table on v2.16.

## A question to answer at the desk, no building

The node cannot measure its pack. On 27 Dec Scott lost an evening to a flat rear pack while the page showed the rear
chips live (they run from the Pi's USB). Is there anything already in the status lines or on the Pi from which
"rear pack low or absent" could be told (for instance `out=`, duty against speed, the controller not answering)?
Say what could be shown today and what would need hardware.

## Report: `handoff/task14_from_code.md`, plain words first

Is interface 10 in and on the Pi. Does a wheel's stop end a Pi move for all four, shown on real chips or only in
tests. The comparison table. What Scott did by hand, in minutes.

---

## Addition, 28 Dec 11:25 (chat): one look in the Pi's records during Part B

Node Code asked for the stop lists of LR and RR, to tell what happened on the evening of 27 Dec (both rear wheels did
not come on; enable off and on did not help). Chat read them at 11:20: **too late.** Both lists hold only start 42
(LR) and start 41 (RR), stops #129 to #144 and #142 to #157, all from this morning's bench run. The evening is gone
from the chips.

The Pi may still have it. While you are on the Pi for Part B, read only: search `/home/pi/fleet-data/` (event log,
fleet log, any recording) for the evening of 27 Dec, roughly 17:00 to 21:00 Phoenix time (mind the Pi's wrong clock
that day), for LR and RR: every `STOP LOGGED` line, every `R` or status line around Scott's enable switching, and
whether the two rear chips reported push with speed 0 (no drive: pack or controller) or target 0, push 0 and a speed
that is not 0 (the rest bug of request 015). The program on the Pi then did not speak interface 9, so it may have kept
the lines without reading them.

Write what you find, or that nothing is there, as `requests-to-node/016-the-evening-of-27-dec-from-the-pis-records.md`
for the node chat, with the lines quoted. Ten minutes at most; if it is not there, say so and move on.

---

## Addition 2, 28 Dec 17:05 (chat): before Part C, read node reply 022

`CNC-fusion-bridge/projects/hoverboard-node/replies-to-fleet/reply-022-task116-result-2026-12-28.md` and
`handoff/task116_from_code.md`. v2.17a-t113 is on all four chips and proven on turning wheels; all four count 328 a
turn; Scott may drive by radio. For Part C:

1. **`faults=`:** the node side says to watch this counter and stop all four when it goes up; it does not count stop
   codes 1 and 2. Check that the rule you built in Part A catches a rise in `faults=` on a wheel that is already armed
   again (the wheel re-arms in 0.5 to 2.2 s). If it rests on something else, say what, and whether `faults=` adds
   anything. Fix at the desk first if it does not hold.
2. **LF drags once a turn** (mechanical; about 20 % speed swing at 0.33 turns/s) and LF's and RF's gains were changed
   and saved. Expect LF's gap in the in-step table to be the largest. Report it; do not widen any limit to make it pass.
3. **LF and RF sit just over the node's spacing limit** at 2 or 3 of 164 places. If one loses steps during your run
   it will stop and re-arm: that is the case Part C wanted to see (one wheel's stop ends the move for all four,
   nothing drives again by itself). If it happens, it is a result, not a failed run.
4. **`rst=BROWNOUT` on all four at power-up again** (two of the last power-ups with the Pi's cables in). Your
   reset-reason log should show it; put the count of power-ups with and without it in the report.
5. The limits for the Pi's first floor moves are chat's to set after your report. The node side leaves them to us.

---

## Addition 3, 29 Dec 07:30 (chat): floor pivots at 0.2 turns/s end early. Look at it at the desk before Part C.

Scott made five moves from the page on the floor at 07:16 (v2.17a, program with interface 10, robot's own power):

- Straights +0.10 m at 0.20: both done, every wheel within 3 mm.
- **Pivots of 90 degrees at 0.20: all three ended after 1.3 to 2.3 s with "LF fell 0.1 m behind the machine's schedule:
  too slow to keep in step".** Wheels say +25, +46 and -15 degrees. In each, ALL four wheels were far behind the
  schedule (errors -113 to -299 mm), LF the furthest (spread 56 to 91 mm). Full lines are in `move_status` and the
  event record.

So on the floor the schedule runs away from the wheels in a pivot: four tyres scrubbing sideways need more push than
the wheels build in the first second or two at this speed, and LF also drags once a turn (node reply 022). The guard
did its job (all four stopped), but a pivot that can never finish is not useful. On 27 Dec, before the in-step code,
chat's pivots of 180 degrees at 0.40 on the same floor ran to the end.

**At the desk, from those five records:**

1. Say what the wheels did in the first two seconds: push, speed and position against the schedule, per wheel.
2. Propose the change, and say why: for instance the schedule waits for the slowest wheel (it advances only as far
   as the machine has really come, within a bound) instead of running on at the asked speed; and the "too far
   behind" stop then judges the spread between wheels, and time without progress, not distance behind a clock.
   Keep: one wheel's own stop ends the move for all four; a wheel that does not move at all ends it within a second
   or two; the 30 s limit.
3. Do not widen 0.1 m just to make these pass. Tests with a simulated floor load that reproduces these records first.

Then Part C as written, and add to it: after the wheels-up run, if Scott is there and willing, the same five moves
on the floor, once (his hand at the handover switch, 1 m clear all round), for a before-and-after.

### Addition 3, continued, 29 Dec 07:30: two more floor pivots, at 0.40 turns/s (range MIDDLE)

- **Move 6**, pivot -90 at 0.40: ended after 1.2 s by the same guard (LF 0.1 m behind the schedule); wheels say -21.
- **Move 7**, pivot -90 at 0.40, five seconds later: **ran 18.7 s**. LR, RF and RR reached their targets (+2, -3,
  0 mm). LF stayed 39 mm short, and at the end the node stopped it: "stalled at the driving limit" (code 20). The
  program then ended the move for all four, as built: the first time one wheel's own stop ending a Pi move is seen
  on real chips. Wheels say -87 degrees. Scott heard squealing while it tried.

**4. The end of a move is wrong for this machine, as well as its start.** In move 7 three wheels had arrived and
held their places while LF alone tried to make up 39 mm against them and its own drag: one wheel cannot turn a
skid-steer that the other three are holding. For about 15 s it pushed against a stop. Say what the wheels were told in
those seconds, and propose an end that fits a machine whose wheels are tied together through the floor: for instance
the move is over when the machine has made its distance or angle (by the wheels together) and no wheel is still
moving, with a short settling time, and a wheel left a few centimetres short is reported, not driven on alone.
A wheel must not be left pushing at a stall for seconds: bound it in time.

5. Why did move 6 trip the guard in 1.2 s and move 7, the same request five seconds later, not at all? Find it in
the records.

LF is the wheel behind in every one of the seven moves. Its once-a-turn drag is mechanical and parked for its next
teardown (holder v7 with it). The fixes here must not depend on that being done.
