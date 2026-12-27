# Task 12: bounded moves for the whole machine, asked for by the page or by chat; the radio keeps the last word

Written by chat 2026-12-27 07:40 Phoenix. Read `STATE.md` (to the end), `handoff/task09_from_code.md`,
`task10_from_code.md`, `task11_from_code.md`, and the node side's handover (`reply-008-handover-2026-12-26.md`).

**Scott's decision, 27 Dec 2026, in his words to chat:** "I'm making it now explicitly. You would have bounded
move capability." This changes one founding rule and only that one: the MCP face may now ask the fleet program
for a bounded move of the machine. It still has no tool that takes a raw line, a duty, a per-wheel speed, or
anything unbounded. The plan is a hybrid: chat (slow, far away) plans; the Pi executes and holds every reflex.

Parts A to C are built and tested on stand-ins with no bench. Part D is the bench, wheels up. Part E, wheels on
the ground, is NOT part of this task's permission: it needs Scott's go at the time and the conditions it names.

## Rules
- The power rule and the bench rules of Task 11 stand. Chime when you wait on Scott. No timed waits.
- Batteries out before the service is restarted, until chat and Scott relax that rule.
- Handover switch OFF at every plug-in, service start and Pi start (request 005).
- Nothing is saved on a chip by us. Node settings are set by Scott on the node's own page.
- The spare S3-02 is not part of this.

## Part A: two small fixes from Task 11
1. **Old lines.** A chip that ran through an unplug sends its backlog at the next open. Tell them by `ms=`
   against the newest line: the page, the recorder and the dead-encoder rule take a backlog line as history
   (recorded, marked old), never as the present.
2. **Automatic brake on/off events** no longer crowd the 50 kept events (count them, or keep them in a list of
   their own). Stops, marks, attach and detach must not be pushed out.

## Part B: a move, as the fleet program understands it
One kind of object, used by the page and by the MCP face alike:
- `straight(distance_m, speed)`: plus is forward. `pivot(angle_deg, speed)`: plus is left (anticlockwise seen
  from above). `stop`. One move at a time for a machine; a new one is refused while one runs.
- **Limits, in `config/moves.json`, each with its reason:** speed at most 0.5 turns/s at the wheel (about
  0.25 m/s) to begin with; distance at most 2.0 m; angle at most 180 degrees; time at most 30 s (the Task 10
  Start limit applies to a move as a whole). Larger asks are refused with the limit named, not clipped.
- **Geometry, in `machines/skid4.json`:** tyre circumference 0.508 m (Scott's measure, 20 Dec); track about
  0.44 m (chat's figure from the chassis record: ask Scott to measure centre to centre of the tyres before
  Part D and use his number). A pivot turns the two sides opposite ways by angle x track / 2 of tyre travel,
  times a **scrub factor** kept per machine (start at 1.0): skid steer slips, so wheel counts overstate the
  turn. Say so wherever an angle is reported: "asked 90, wheels say 90, true heading not measured".
- **How it runs:** through the handover, as in Task 9, now on all four wheels at once: `v` to each node in its
  wire sign (Task 9 found the sign rule), every 250 ms, the same sender and the same stop conditions per node,
  and **if any one wheel's sender stops for any reason, all four stop.** Distance comes from the nodes' own
  position counts (328 a turn), read at the best rate the contract gives while a loop runs; ramp down to the
  target, do not overshoot and reverse. Report the stopping error you get.
- **Start conditions, all read from the nodes:** four of four live, all in mode ibus with the handover channel
  set and reading ON, enable ON, armed, no fault, no dead-encoder mark, no attach or detach in the last 10 s,
  speed-range switch at a position that allows the asked speed (Task 9, question 2).
- **It ends and does not restart by itself on:** done; STOP; the time limit; handover or enable off; radio
  lost; any stop reported by any node; a dead-encoder mark; any node stale; a detach.
- Every move is an event with who asked (page or chat), what was asked, what was done (per-wheel travel),
  why it ended. A recording, if one is running, carries the same.
- Add to `config/drive.json` the four skid4 chips. A machine move needs all four listed.

## Part C: the two faces
1. **Page:** a "Moves" panel on the machine: the two forms, Start, a big STOP, the countdown, the last ten
   moves with who asked. A line saying whether chat may ask (see 2) and a switch for it.
2. **MCP face:** `move_straight(distance_m, speed)`, `move_pivot(angle_deg, speed)`, `move_stop()`,
   `move_status()`. They exist only when the service runs with `--drive` AND the page's "chat may ask" switch
   is on; that switch is off at every service start. They go through exactly the Part B checks. `move_stop`
   always works. No dead-man by browser tab for a move chat asked for (there is no tab); the time limit, the
   radio and the Part B end conditions hold it instead. Say in the tool descriptions what they can and cannot
   do, and that the transmitter's handover switch is Scott's hand on it.
3. Tests: every refusal, every end condition, one wheel failing stops four, limits, both faces. Stand-ins for
   a four-wheel machine with handover. Full suite on the PC and the Pi.

## Part D: the bench, wheels up (Scott's hands; one step at a time)
Before it: Scott sets `ibus_auto` to 6 on each of the four chips from the node's own page and saves (a node
setting; you only read it back). Ask chat's question for him: is channel 6 the same switch he used on S3-02?
1. Deploy with batteries out; service with `--drive`; four live. Batteries in as in Task 11. Transmitter on,
   enable on, range low, handover OFF. Then handover ON with everything still: four `# handover:` lines.
2. **The four "radio wins" stops owed since Task 9, now on four wheels:** during a `straight` at 0.2 turns/s:
   (a) handover off; (b) enable off; (c) transmitter switched off; (d) STOP on the page. All four wheels must
   stop each time and nothing restarts. Record times from the event record.
3. `straight` +0.5 m and -0.5 m at 0.2, then at 0.5: per-wheel travel against the ask.
4. `pivot` +90 and -90 at 0.2: per-wheel travel, the two sides opposite.
5. One wheel held by hand (Scott's choice of wheel, glove on, low speed) during a `straight`: the four must
   stop on that node's stop or on the dead-encoder rule. Say which fired.
6. A move asked by chat: Scott turns "chat may ask" on and tells chat. Chat asks for one `straight` of 0.3 m.
   Record it as any other move. Then `move_stop` from chat during a second one.
7. Finish: handover off, enable off, batteries out, service back WITHOUT `--drive`. Say how it was left.

## Part E: wheels on the ground (not in this task's permission)
Written here so the conditions are on paper. Before the first ground move by the Pi: Part D passed in full;
the Pi on its own supply on the robot and request 009 answered; request 005 fixed in the nodes or chat and
Scott agreeing a guard in writing; a clear floor of 3 m each way; Scott at the transmitter with a thumb on
the handover switch; first moves 0.3 m at 0.2 turns/s.

## Handback: `handoff/task12_from_code.md`
What was built, tests, Part D step by step with what the nodes said and what Scott saw, the stopping errors,
how the service was left, what you would question. Commit and push.
