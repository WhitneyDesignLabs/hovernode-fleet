# Task 14, final report

From: fleet Code. 29 Dec 2026. For chat and Scott.

## Plain words first

- **Interface 10 is in and on the Pi**, all four chips on v2.17a.
- **The floor pivots work.** The same five moves as this morning, once, on the floor, with Scott at the handover switch: **5 of 5 done.** This morning none of the three pivots got there.
- **One wheel's stop ends a Pi move for all four: shown on real chips**, on the floor (this morning's move 7, LF's stall) and wheels up (RR's USB cut in mid-move). Nothing drove again by itself.
- **Wheels up: 48 of 48 moves done, but LF ends up to 50 mm too far**, exactly the limit. In the air it cannot go slowly.
- **Two things are not good yet:** a pivot takes 7 to 8 s, of which the last 1.5 s or so is spent nearly standing; and on the floor LF needs two to three times the push of a straight move to get going.
- **What Scott did by hand: about 6 minutes.** Wheels up and the switches about 2, one handover flip, robot to the floor and the switches about 3.
- No limit was widened. Pivots at 0.40 were not tried again on the floor with the new rules.

## The floor, before and after (29 Dec, 08:05, MIDDLE, same requests)

| Move | This morning, old rules | 08:05, new rules | End error LF / LR / RF / RR, mm | Angle by the wheels |
|---|---|---|---|---|
| straight +0.10 at 0.20 | done | done, 1.5 s | +2 / -2 / -6 / -8 | |
| pivot +90 at 0.20 | **ended at 1.6 s** | **done, 8.0 s** | -29 / +29 / +12 / -23 | 89.3 |
| straight +0.10 at 0.20 | done | done, 1.9 s | -2 / 0 / -2 / -5 | |
| pivot +90 at 0.20 | **ended at 2.3 s** | **done, 7.1 s** | -8 / +29 / -2 / -31 | 89.3 |
| pivot -90 at 0.20 | **ended at 1.3 s** | **done, 7.5 s** | -29 / -6 / +20 / +12 | -89.8 |

- Largest gap between wheels 64 mm (limit 100). No stop by any wheel itself. `throttled=0x0`. The true angle on the floor was not measured.
- **The waiting did what it is for:** in both left pivots LF stood for the first 1.2 to 1.6 s while its push rose to 7 or 8 %, and the others crept until it came along.
- **Push needed (largest, %):** left pivots LF 10.3, RR 8.9, LR 4.8, RF 3.9; right pivot LF 9.5, RR 7.1, RF 7.0, LR 6.5; straight 2.8 to 3.9 for all.
- **LF sticks in more than one place.** It stood and needed 7 to 9 % again at about 35, 195, 268 and 283 degrees of its turn. So "one sticky place" is **not** a good explanation of move 6 against move 7.
  What is left: moves this near the edge went either way under the old rule. I can't say more from the records.
- **The end is slow.** In the last 2 cm all wheels are told the crawl, 0.08 turns/s, and stop turning until their push has built up again: LF or LR stood up to 1.7 s. The stall rule ends a
  move at 2 s, so a heavier floor could turn a good move into "made no way" there.
- **Proposal, not done:** if the machine is within about 3 cm by the mean and has made no way for half a second, end the move there and report what is missing. It would save about 1.5 s a pivot and
  take the risk away. Small; needs tests on the stand-in floor, whose end phase is too easy compared with these traces.

## For chat to decide

1. The limits for the Pi's first floor moves. Tried on the floor with the new rules: 0.1 m straight and 90 degrees at 0.20, nothing else.
2. The change to the end of a move above.
3. For the node side: LF's gains in the air (below), and its drag on the floor.
4. `PARKED.md` is not committed: this repository is public, and the file has a personal date in it. Please look at it before it goes in.

## Part C, wheels up (29 Dec, 07:51 to 08:01, MIDDLE)

| | v2.16, 28 Dec, old move rules | v2.17a, 29 Dec, new move rules |
|---|---|---|
| Moves done | 48 of 48 | 48 of 48 |
| Largest gap between wheels (median of the moves) | 19 mm (15) | **79 mm (47)** |
| End error LF | -11 to +3 | **+8 to +50** (mean +27) |
| End error RF / LR / RR | -6 to +2 / -8 to 0 / -9 to 0 | -19 to -6 / -26 to -8 / -17 to -6 |
| Mean of the four wheels, 2 m moves | 1994 to 1996 mm | 1993 to 1999 mm |
| Pivot angle by the wheels, worst | 1.2 degrees | 1.3 degrees |
| Route of five | done, 31 s | done, 22 s |
| RR's USB cut in mid-move: the others stopped after | 0.08 to 0.10 s | 0.05 to 0.06 s |
| the same: RR by itself | 0.93 s, 94 mm | 0.85 s, 88 mm |
| Program killed in mid-move: each wheel by itself | 0.82 to 0.96 s, 93 to 98 mm | 0.80 to 0.96 s, 82 to 108 mm |
| Restarted program, handover on, 30 s | sent nothing | sent nothing |
| Pi power | `throttled=0x0` | `throttled=0x0` |

- **Firmware and move rules both changed between the two runs, so the table cannot say which did how much.** The traces do say what LF does:
- **LF cannot go slowly in the air.** In the middle of the 2 m moves at 0.20 it was told 0.12 turns/s (the full trim) and made 0.20 on average, surging: a spread of 0.11 turns/s around that, against
  0.02 to 0.03 for the others, with its push at 0 in 38 % of the samples. It runs 4 to 8 cm ahead and stays there. It did not grow with the length of the move.
- **On the floor this does not show:** loaded, LF is behind, not ahead.
- LF's saved starting push is 2.47 %, the highest of the four, and in the air about 2.4 % is what 0.2 turns/s takes. That fits; it is my reading, not measured. LF's gains are the node side's.
- **The new end rule shows it at the end:** all stop at the mean, so LF is left ahead and the others 1 to 2 cm short. The old rule let each wheel finish alone, which is what squealed on the floor.
- Nothing was widened. **Two of the 48 moves ended with LF at 50 mm**, where "done" ends; a little more would have ended the run.
- **The bench program's own table says FAIL for the USB cut. That was the bench program:** right after the route it held an old list of the chips' stops and took stops of earlier moves for the answer. The
  figures above are from the chips' own records of that minute. Fixed, with a test.

**A stop of one wheel in mid-move without Scott's hand, wheels up:** RR's USB cut is one (RR stopped by itself, code 2, the others within 0.06 s, nothing drove again). **A wheel's own fault stop could not be had:** in the
air no wheel stalls at any speed that may be asked, and the ways the node side used need changed settings. On the floor move 7 showed exactly that.

## Addition 3: what the wheels did

**No record has them moment by moment.** Record was not on, and it would give two lines a second. What there is: each wheel's distance, and its push and speed in the
chip's own stop record. Schedule and wheels in mm; push in %; speed in turns/s.

| Move | Ended | Schedule then | LF | LR | RF | RR |
|---|---|---|---|---|---|---|
| 2, +90 at 0.20 | 1.6 s | 148 | **40**, 7.2 %, 0.06 | 125, 3.7 %, 0.15 | 116, 3.4 %, 0.25 | 67, 7.8 %, 0.15 |
| 4, +90 at 0.20 | 2.3 s | 219 | **108**, 7.7 %, 0.14 | 201, 3.3 %, 0.23 | 200, 2.4 %, 0.29 | 135, 8.5 %, 0.22 |
| 5, -90 at 0.20 | 1.3 s | 117 | **15**, 7.0 %, 0.08 | 73, 6.6 %, 0.20 | 57, 5.3 %, 0.22 | 67, 6.3 %, 0.26 |
| 6, -90 at 0.40 | 1.2 s | 140 | **37**, 7.4 %, 0.28 | 77, 7.7 %, 0.41 | 82, 5.8 %, 0.34 | 101, 6.8 %, 0.46 |

(The distances include the few mm of stopping.)

- A wheel starts with 2 to 4 % push. A pivot needs 5 to 8 %, LF up to 11 %. The speed loop adds about 4 % a second, so the first one to two seconds go into push, not way.
- Turning left, LF and RR carry nearly all of it. Turning right it is about even. Scott's radio drive on the floor of 27 Dec shows the same, and LF standing still for up to 1.5 s.
- **Move 7, the last 11 s:** RR, LR and RF were told 0 one after another and were still at 4.7, 5.8 and 7.3 s. LF was told 0.08 turns/s until 18.7 s. Its push grew to 17.4 %,
  which is what its loop builds up in 11 s on a wheel that does not turn. Then its node stopped it (code 20).
- **Afterwards nothing drove:** the last speed to any wheel went out 0.11 to 0.21 s before that stop. 13 minutes later all four were armed, handover on, and still.

**Move 6 against move 7.** LF's place in its turn, counted from power-up (its counts add up to today's reading, so no hand turned it between moves):

| Move | 2 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|
| LF from, to (degrees) | 72 to 44 | 116 to 40 | 40 to 50 | 50 to 77 | **77** to 272 |
| | tripped | tripped | tripped | tripped | ran |

Four pivots ended with LF at 40 to 77 degrees, slow. Move 7 started at the edge of that and never went back. It fits the once-a-turn drag of node reply 022. **Not borne out by the floor run at 08:05:**
LF stood just as long in other places. See the top.

## What was changed

| | Before | Now |
|---|---|---|
| The schedule | runs by the clock | waits: full pace while the slowest wheel is up to 3 cm behind it, standing still at 6 cm (`wait_m`) |
| Wheels ahead while it waits | trimmed a little | slow down to the crawl |
| "Too far behind" | 0.1 m behind the clock | 0.1 m behind the wheel furthest on (`apart_m`): same number, not widened |
| A wheel that makes no way | only its node's stop | ends the move after 2 s (`stall_s`), or sooner once its push reaches 13 % (`stall_push_pct`) |
| The end | wheel by wheel | all four at once, at the mean of the wheels |
| "Done" | each wheel within 5 cm | the same, but in a short move within half of its way |
| For the desk | | each wheel's way, speed, target and push ten times a second for the last ten moves: `GET /api/fleet/move/trace` |

As before: any wheel's own stop ends it for all four, 30 s limit, nothing starts again by itself.

**What it costs:** a wheel held fast, or one with a dead encoder, is stopped after 0.6 to 2 s; before it was about 1 s. That is why the push has a limit too: a wheel without counts in the air
would otherwise race.

## Tests

- **A stand-in floor** (`hovernode_fleet/standin/floor.py`): the node's own speed loop with each wheel's saved gains, and a load fitted to these records and the 27 Dec drive. It is a fit, not physics.
- **The old program on it does what the robot did:** both straights done, pivots 2, 4, 5 and 6 tripped on LF at 1.0 to 2.0 s, move 7 ran until LF's code 20.
- **The new program on it:** all seven done, pivots in 3.3 to 4.5 s, end errors up to 9 mm, no wheel left pushing.
- Also done: LF starting anywhere in its turn, any wheel 3 % heavier, a route with pivots. Any wheel held fast ended the move within about 2 s.
- **Pivots of 5 and 10 degrees do not work on this floor:** LF and RR never move. They now say so instead of "done".
- Whole suite passes, on the PC and on the Pi (893). Four older tests described the old rules and were rewritten.

## Addition 2

1. **`faults=`:** a rise ends the move for all four, armed again or not; so does the stop's own line or a rise of `stops=`. The last covers codes 1 and 2, which `faults=` does not count.
4. **BROWNOUT:** about 13 power-ups of the four chips from 27 Dec to now in the Pi's record, **2 with BROWNOUT** (27 Dec 11:53, 28 Dec 16:24), each time all four; this morning POWERON. "About", because the
   Pi's clock is wrong right after a start.
2. **LF's gap is the largest**, as expected, but by running ahead, not by dragging behind. No limit was widened.
3. LF and RF lost no steps that the chips noticed: no stop by any wheel itself in the 48 moves and the route (`faults=` unchanged: LF 1, from the floor; the others 0).
5. The limits for the floor are chat's to set, after the floor moves.

## As it stood on 28 Dec, 11:35 (interim report 2)

- **Interface 10 is in the program and on the Pi since 11:26.** All four chips (v2.16, interface 9) read as supported, no fault, at rest.
- **From the fleet side the flash may go ahead, with v2.17a-t113.** It has the fix for request 015; the plain v2.17 must not go on.
- **Any wheel's stop ends a Pi move for all four, also when that wheel is armed again. Shown in tests only**, with simulated wheels
  that speak v2.17's lines. Not on real chips.
- **A hiccup is now a record:** the page counts every stop a wheel makes by itself and lists the last eight.
- Tests on the PC: 836 passed, 2 skipped (44 new); on the Pi: 838 passed. Looked at in a browser with stand-ins.
- **The evening of 27 Dec: the Pi has no status lines from it.** The fleet program was not running. Request 016 has the little that is left.
- **Scott's hands-on for Part B: none that I know of beyond the switches and the "go".**

## Part B, on the Pi

| Check | Result |
|---|---|
| Before the restart | enable off, handover off, not armed, at rest, no fault on all four; drive mode off; chat's switch off after the start |
| **What that rests on** | **the transmitter was off:** the chips had no radio frame since their power-up, so the switches' real position could not be read. Off is what the chips had in force |
| Program | `f710964` until the shutdown at 10:11, `57e0f2e` from the power-up at 11:15, now `881262c`, service restarted 11:26:31 |
| All four chips back | 2 s; `iface=9`, supported, stop lists read (16 each) |
| Page | loads; "interface versions 5, 7, 9 and 10" |
| Power | `throttled=0x0` before and after |

**v2.17a-t113 against this program** (it was built after Part A): the contract adds no field, only the line `# drive: not armed: <reason>` and longer texts. The 44 tests of
interface 10 pass with its name and texts put in. The reason goes into the event record only while driving is allowed; showing it always is the small later item in `STATE.md`.

## What changed in the node's interface, and what the program does with it

| v2.17 (contract section 17) | Here |
|---|---|
| `iface=10` | taken; 8 and anything else is still refused |
| `R` ends in `last= faults= tries=` | read. A version 10 line without them, or a version 9 line with them, counts as torn |
| `flt=` stays 0 for a stop that clears itself | the stop is taken from `STOP LOGGED`, from `stops=` and from `faults=`: whichever comes first, counted once |
| the wheel arms again by itself, the next `v` would drive it | the move or route is over at the stop: no `v` follows |
| third stop of the same kind in a minute latches | red banner and "no move" as before; the record says LOCKED |
| `last=` stays when the wheel is armed | shown in the wheel's "fault" line: "none (last fault stop: runaway; 2 since boot)" |
| new texts `# STOP speed loop fault: ...`, `# LOCKED: ...` | shown as the wheel's last line; nothing depends on them |

## A wheel's stop during a Pi move

- The page, `move_status` and the event record name the wheel and the reason, for example "RF: fault 1, count lost".
- Tried for each of the four wheels with four kinds of stop (lost counts, runaway, dragged backwards, stalled): every wheel had its stop within 0.3 s,
  all four were armed again some seconds later, and nothing more was sent. A new move was taken only when asked for.
- Also tried with the wheel's own stop message lost, with its status lines missing for a while, and with the stop falling between two moves of a route. That
  last case was a real gap for a stop that only `faults=` tells; closed.
- **One difference from the directive: it sends `x`, not `v 0`.** `x` is what every end of a move has used since Task 12 (measured this morning: three
  wheels stopped within 0.1 s). `v 0` would ramp down and leave the wheel armed for the next `v`.
- **Limit, as before:** when Scott drives by radio, the Pi can only show it. The other three go on until the stick is let go.

## The record of hiccups

Yellow box on the page, and in `fleet_status` and `move_status`: a count per wheel since the program started, then time, wheel, reason, which try of three, and
"ready again" or "LOCKED". It holds lost counts, encoder errors, runaway, dragged backwards, stalled and the stall guard; not what a hand, the
radio or the Pi stopped. On v2.16 it works too. It starts from 0 at every start of the program; the event file keeps everything.

## "Rear pack low or absent": what can be told

**Today, without hardware:**

| Situation | What the Pi can see |
|---|---|
| Robot at rest | **Nothing.** The chips and the wheel sensors run from the Pi's USB. `out=pwm-ok` is the chip's own pin, not the controller |
| Pack dead, wheels up, driven | Both rear wheels are pushed and show no counts. The mark "pushed but no counts" exists since Task 10, per wheel, and comes after about 3 s. **"Both rear wheels at once: check the rear pack" could be added; small** |
| Pack dead, on the floor | Less sure: the front wheels drag the rear ones along, so they do count. Their push would climb while their speed stays short |
| Pack low, wheels up | **Yes, roughly.** Speed for a given push follows the voltage: the node's bench measured 35.9 counts/s per % at 39 V and 49.0 at 53.3 V, the same ratio within 1 %. This morning all four wheels were within about 8 % of their own tuning. A full pack (42 V) against an empty one (about 33 V) is 20 %, so it would show, as "low", not as volts |
| Pack low, on the floor | No: load, slope and turning change the push far more than the pack does |

- That evening the program could not have told: it was not running (request 016), and it did not yet speak v2.16's interface.
- **A maybe, for the node side:** on 6 Dec (node Task 54), with the battery off, the DIR pin's read-back was wrong after a change of direction, because the unpowered
  controller side pulled it down. Seen once, on a bench board. If it holds on the robot, a chip could tell "my controller has no 5 V" at rest.

**With hardware:** a small voltage-sensor board (such as an INA219-type or an ADC with a divider) on the Pi's I2C, one input per pack, gives volts at rest and under
load, for all cases above. Check its voltage limit first: many of these stop at 26 or 36 V and a full pack is 42 V. This is what I would do; the inferences above only
catch it once Scott is already driving.

## Still open from 28 Dec

- Proposal, small, not built: write each chip's 16 kept stops into the Pi's event record whenever a chip attaches, so that a bench run can not push an evening out again. (Also in `PARKED.md`.)
