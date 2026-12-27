# Task 13 from Code, INTERIM: the desk part is done except the node's next interface; the bench has not begun

27 Dec 2026, 11:50. Stand-ins only: no real chip, no battery, no Pi (it is shut down). **A1 to A4 are built and tested on the PC.
A5 waits:** `CNC-fusion-bridge/handoff/task106_from_code.md` does not exist yet, so I stopped here as the directive says and guessed
nothing about v2.16. Part B has not begun.

## Read this first
1. **In Task 12 the wheels were much further apart on the way than the end showed.** All four ended within 9 mm, but in the 2 m move
   at 0.2 turns/s RF was **244 mm** behind RR at 19 s (worked out now from that bench's recording; table below). On the floor that is a turn.
2. **B4 (a) will not show the 1 s rule.** A clean `systemctl stop` lets the program send its last lines: every wheel gets our `x`
   (stop code 1), as it did before this task. Only (b), killed outright, and (c), the cable, show code 2.
3. **B4 needs v2.16 on the chips first.** After (b) systemd starts the program again 5 s later, still with `--drive`, and it opens four
   ports with the batteries in and the handover switch on. That is the echo case of request 005, and against the rule "handover OFF at
   every service start". With v2.16 the rule falls away; before that I would not do (b).

## What was built
**A1, wheels in step** (`hovernode_fleet/moves.py`, numbers and their reasons in `config/moves.json`)
- One schedule for the machine: how far every wheel should be at each moment. Up from the crawl (0.08) at 0.25 turns/s per s, on, and
  down the same way. Each wheel's `v` is the schedule's speed plus a trim for its own distance behind or ahead: 0.03 turns/s per cm.
- **Trim bound: 0.08 turns/s (4 cm/s).** RF ran up to 0.06 short for 2 s at a time, so less would not hold it; more only pushes harder on
  a stuck wheel. No wheel is told less than the crawl, so never 0 or backwards on the way, and none more than 0.5.
- **A move asked at 0.5 turns/s now runs at 0.45**, because a wheel at the limit could not be sped up. The event says so.
- **Limit: 0.10 m behind the schedule ends the move for all four.** The slowest wheel of Task 12 got there only without a trim (0.09 m
  after 4 s). A held wheel gets there in about 1.2 s at 0.2 turns/s; on the bench the node's own stall guard took about 3 s.
- That comes before the "pushed but no counts" check has seen enough (3 s), so a wheel that fell behind and showed no counts gets that
  mark from here. As in Task 12, no move is taken until Scott clears it or the wheel counts again.
- Reported for every move: the largest spread between wheels and which wheel was behind; for a straight, left minus right at the end.

**A2, a clean start.** Every move begins with `v 0` to all four, and the schedule starts only when all four chips have taken it (1.5 s at
most, else the move ends). So no wheel starts before the others. Tested after codes 20 and 21: the move ends, nothing is tried again, the
next one starts cleanly. One difference from the node side's reply: in the source (`dcd2ff3`) the chip arms by itself at 0 after such
a stop and drops any `v` until then; it does not need the `v 0`. The start works either way.

**A3, a route.** Up to 10 moves, **120 s in all**, every move checked before the first starts. Page: a form under the Moves panel. Chat:
`move_route(moves)`, same switch and checks. It ends at the first move that is not "done" and says which; `move_stop`, STOP, handover
off and enable off end all of it, also between two moves. A switch flicked off and on again between two moves ends it too.
- Between two moves it rests **1 to 3 s**, not less: our `x` disarms the chips for 0.5 s, and a chip at rest reports only every 2 s.

**Also:** when the program is stopped it now sends `x` to all four at once; before, one link after the other.
**A4:** the late-line fix and all of this go on the Pi at the next deploy.

## Tests
PC: **715 passed, 2 skipped** (95 new). **Pi: not run, it is off;** the suite runs there at the next deploy, both packs out.
Page and route tried in a browser on four stand-ins. The stand-in now also counts our `x` at rest as a stop and disarms for 0.5 s, as
all four chips did in Task 12 (52 of 52).

| 2 m at 0.2 turns/s, stand-in, RF 0.02 turns/s short | spread |
|---|---|
| no trim | 179 mm, then ended for being behind |
| trim | 8 mm |
| trim, with rough random dips on RF and LF | 27 mm |

The stand-in is a toy: the real figure is for B2.

## Task 12's figures, for B2 to compare with (from its recording, `R` lines, so to about 1 cm)
| Move | Largest spread | Left minus right at the end |
|---|---|---|
| +2.0 m at 0.2 | 244 mm | +2 mm |
| +1.0 m at 0.2 | 93 mm | -4 mm |
| +0.5 / -0.5 m at 0.2 | 48 / 79 mm | +4 / 0 mm |
| +0.5 / -0.5 m at 0.5 | 34 / 49 mm | -2 / -2 mm |
| pivot +90, +90, -90 at 0.2 | 16, 69, 31 mm | |
| pivot +180 at 0.2 | 64 mm | |

RF was the one behind in every one of them. There was no 1 m at 0.5 in Task 12.

## Before Part B
1. The node side's handback, then A5 here, then deploy with both packs out.
2. **The Claude app must be restarted once** to see `move_route`: it reads the tool list only at its start.
3. Chat to say whether B4 (a) should stay as it is (it tests our `x`) and that (b) waits for v2.16.

## What I would question
1. **In step by travel is not straight on the floor.** Wheels can turn alike and still slip. No heading is measured, and in a route the
   errors of the pivots add up. The first floor route should be two moves, not four.
2. **0.10 m may be too tight on grass,** where all four can fall behind together. Better the bench number first, then change it.
3. The schedule does not wait for a slow wheel: past the trim's 0.08 turns/s the move ends. I chose that over slowing all four, because
   a wheel that far short is a fault.
4. Anyone on the home network can start a route from the page now, not only one move, while the switches allow it.
5. **Our own `x` fills the chips' stop lists.** Every finished move adds one "x on USB" to each chip's list of 16 (63 such entries in Task
   12). A route of ten pushes out most of the real stops. The Pi's event file keeps them all. Leaving out the `x` after a move that
   ended done would cure it, since the wheel is at rest on `v 0` by then; I did not change that without a word from chat.
