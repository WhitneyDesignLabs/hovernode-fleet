# Task 12 from Code: the Pi moves all four wheels by a bounded distance or angle, asked for by the page or by chat, and the radio stopped it every time

27 Dec 2026, bench 08:40 to 10:20, Scott at the bench, robot upside down, wheels up. **Parts A to D are done and Part D passed.**
Nothing touched the ground (Part E was not permitted and not tried). No wheel moved unasked. No restart, no hang (stop 22),
no dropped line on any chip. We saved nothing on a chip; Scott set `ibus_auto` 6 on the four, on their own pages.

## Read this first
1. **The Pi was on the small power bank for the whole bench, with the batteries in.** Scott said so at the end. The directive's
   sources (Task 11, request 009) had ruled that bank out. I had asked for "the wall supply" as one of three things in one
   question, and took "all set" for all three. The Pi logged two short under-voltage dips, at about 08:59 and 09:01, before the
   batteries went in, and none in the bench. Next time that is a question of its own.
2. **A chip can believe that a still wheel is turning, and then it will not arm** (LR, below). The Pi refuses the move, which is
   safe, but it will stop a route. Request 011.
3. **RF is slower than the others at crawl speed** and all four run on their own: nothing in a move keeps them in step.

## What was built (Parts A to C, commits `25676e5`, `cb98efb` and the one with this report)
- **Old lines** (`hovernode_fleet/lineage.py`): a line much later than its own `ms=` says is history: recorded and marked old, never
  the present. Seen working on the real chips at the 09:22 start.
- **Brake events** are counted in a list of their own.
- **Moves** (`moves.py`, `config/moves.json`, geometry in `machines/skid4.json`): straight and pivot, 2 m, 180 degrees, 0.5 turns/s,
  30 s; more is refused, not clipped. Each wheel slows to its own target and never reverses. One wheel stopping for any reason
  stops four. Track **0.40 m, Scott's measure** (it was about 0.44).
- **Page:** the Moves panel. **MCP face:** `move_straight`, `move_pivot`, `move_stop`, `move_status`.
- **Differs from the directive:** chat's move tools are always listed, not only while the switch is on, because the Claude app reads
  the tool list once, at its start. Without `--drive` or with the switch off the Pi refuses and sends nothing. The app had to be
  restarted once to see the four new tools.
- **Fixed after the bench, not yet on the Pi:** my old-line limit was 0.5 s, and a chip now and then keeps one line back until its
  next one goes out, 0.5 s later. That made 68 harmless events in an hour, none during a move, and crowded the 50 kept events, the
  very thing Part A was to prevent. The limit is 0.8 s now and a single late line is counted, not told.

**Tests:** PC 620 passed, 2 skipped, with that fix. Pi: 619 passed on the code of `25676e5`; the later changes (track, that fix, three
test cases) have not been run there.

## Part D, step by step
**Before it.** Channel 6 set and read back on all four; sides and directions unchanged. RF needed two tries: its settings page still
showed LF's values (request 011). Chat's question (is channel 6 the switch used on S3-02?) was asked but not answered in words.
What the record shows: the switch Scott calls handover is the one all four chips read on channel 6.

**1. Attach and handover.** Batteries in one at a time, nothing moved. Handover on at rest: four `# handover:` lines within 6 ms.
LR did not arm; a nudge by hand cleared it. The nudge was to be made with enable and handover off, but the chips saw both still on.

**2. The four stops owed since Task 9**, each during a straight at 0.2 turns/s. All four wheels stopped, nothing restarted.

| | How the chips saw it | Wheels still after |
|---|---|---|
| a. Handover off | stop 18 on all four | 0.68 to 0.90 s |
| b. Enable off | stop 11 on all four | 0.69 to 0.86 s |
| c. Transmitter off | stop 10, after 0.20 s without a frame | 0.67 to 0.70 s more |
| d. STOP on the page | our `x`, stop 1 | 0.69 to 0.86 s |

After (c) a few old frames came about 0.5 s later: the chips armed for about 0.1 s and stopped again for radio lost. No wheel moved,
since the Pi had ended the move and does not start one by itself.

**3. Straights.** 13 moves were left to end by themselves (0.3 to 2 m and the pivots, 0.2 and 0.5 turns/s). **Stopping error: at most
9 mm on any wheel, nearly always short** (LF 9, LR 6, RF 6, RR 8 at worst). The 0.5 m moves at 0.5 turns/s: 5 mm at worst.

**4. Pivots** +90 (twice) and -90: sides opposite, wheels say 89, 89 and 90 degrees. True heading not measured.

**5. Held wheel: RR, by Scott's gloved hand.** **The node's own stall guard fired (stop 5)**, about 3 s after the wheel stood still, push
at its 30 % limit. The other three were told to stop about 0.02 s later, with 0.2 m to go. Then the wheel mark came up and refused
further moves until Scott cleared it. This run was at 0.5 turns/s, not 0.2 as asked: the page keeps the last speed typed. Scott
calls it their own slip and wants no change.

**6. Chat.** First chat found "chat may ask" off and did not ask (the program has no record of the switch going on before 10:06:24).
Then: 0.3 m, done, 3 to 9 mm short. A 2 m move stopped by chat's `move_stop` 1.3 s after it started, 0.10 to 0.14 m travelled, wheels
still 0.8 s later. Afterwards Scott let chat do three more: +0.5 m, a 180 degree pivot, -0.5 m: all done, 9 mm at worst.
**Direction by eye** (10:14, 1 m from the page): all four wheel tops to the robot's rear, which is forward. Scott: yes.

**7. How it was left.** Handover off, enable off, both battery plugs out, transmitter off. Service restarted without `--drive`: four live, a
move answered with 404. "Chat may ask" was still on; that restart ended it. Then the Pi was shut down on Scott's word, 10:20.
Power reading 0x50000 at start and end: under-voltage since boot, not at the time of reading.
Recording: `skid4_2026-12-27_09-28-51.jsonl` on the Pi, 50 minutes, 5.7 MB.

## The speeds
Middle part of the moves asked at 0.2 turns/s, from the `R` lines:

| | LF | LR | RF | RR |
|---|---|---|---|---|
| mean, turns/s | 0.194 | 0.192 | **0.176** | 0.188 |

RF dips and recovers (0.06 and 0.13 seen at the moment of a stop). Over 2 m it finished about 2 s after the others. On the floor the two
wheels of a side are tied together by the ground, but if the right side as a whole stays slower the robot curves to the right.

## What I would question
1. **Moves need a rule for keeping the wheels in step before the floor**, for example slowing the three to the one that is behind.
   Distance is right at the end, but the path on the way is not controlled.
2. **The supply plan and the power rule disagree.** The planned converter hangs on the rear pack, so the Pi starts when the rear battery
   goes in. The rule says Pi and service up first, batteries last. One of them has to change, in writing.
3. **The Pi dying during a move was not tested.** Each chip should stop its wheel 1 s after the last `v`. With the batteries in the Pi may
   not die but run on badly from the chips' USB. I would test the 1 s stop on four wheels (service killed during a move, wheels up).
4. **Chat's stop is slow:** 1.3 s here, with the call already planned. It is not a safety stop; the handover switch is.
5. **Anyone on the home network can open the page** and start a move while the switches allow it.
6. A queued route (chat's idea) should come after 1, and after request 011 item 1.
7. Not measured: heading, scrub, and anything with weight on the wheels.
