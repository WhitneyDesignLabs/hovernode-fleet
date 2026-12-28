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
