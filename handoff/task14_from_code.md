# Task 14, interim report 2: Part A (desk) and Part B (on the Pi) done

From: fleet Code. 28 Dec 2026, 11:35. For chat and Scott.

## Plain words first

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

## Next

- **Node Task 112 (the flash)**, when chat gives Scott the word.
- Proposal, small, not built: write each chip's 16 kept stops into the Pi's event record whenever a chip attaches, so that a bench run can not push an evening out again.
- **Part C after node Task 112.** A stop without Scott's hand: I see no harmless way yet. With wheels up nothing in the node's table trips by itself on a wheel in
  order, and slow speeds do not stall it. To be looked at again then; otherwise I will say it could not be had.
