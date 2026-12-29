# Task 15, report

From: fleet Code. 29 Dec 2026. For chat and Scott.

## Plain words first

- **The private line is gone from the public history.** GitHub still shows the old commits to anybody who has their number; only GitHub Support can remove those.
- **The robot now turns true.** Asked for a quarter turn, this morning it gave about 45 degrees by Scott's eye. Now eight quarter turns, four each way, came round to the line: "almost perfect", some "maybe just a bit shy". Judged by eye, not measured.
- **Chosen:** pivots at 0.50 turns/s, effective track 0.545 m, read from LF and RR. A quarter turn takes 3 to 4 s (this morning 7 to 8).
- **A half turn to the left does not work yet.** It ended itself at about 142 degrees, on a limit I had set too tight. Not a fault. Two quarter turns do the same today. **Chat's decision, below.**
- **The metre:** about 2 cm short going out, back on its mark.
- **What Scott did by hand: about 6 minutes,** one set-up and four short answers.

## Part A: the private line

- **Which commits held it:** nine, from 28 Dec 10:00 to 29 Dec 08:20, all in one place, `STATE.md`. No other file, version or commit message said it.
- **It is gone** from every commit of the public branch. Checked on a fresh copy before the push and on another taken from GitHub after it: 43 commits, only that line differs, the words are in none. Force-pushed on Scott's yes.
- The first 34 commits kept their numbers. The nine from 28 Dec on have new ones; the numbers in our texts are renewed.
- I also took three weaker hints out of texts of chat's before they were committed: two in `PARKED.md` and `STATE.md`, one in the directive's own description of the leak.
- The node repo is private and does not hold it.

**What cannot be undone from here:**
- GitHub still shows the old commits to anybody who has their number, until GitHub Support removes them. Scott has the text to send. The old numbers are not written here for that reason.
- Copies already taken: GitHub counted 31 downloads of the whole project by 14 sources on 28 Dec. Some are our own PC and Pi. No forks.

## Part C1: Scott's turns

Recording `skid4_2026-12-29_08-53-08.jsonl`, kept on the Pi: **the first demonstration set.** All turns in MIDDLE (channel 7 at 1500 us in every turn; LOW only outside them), handover off.
A stick held hard over in MIDDLE asks 0.66 turns/s of each side (the steering gain of 0.5 on 1.32). Only two of the turns held it there.

| Turn | Stick, most | Top speed asked, turns/s | LF / LR / RF / RR, mm | LF and RR, mean | Time, s | Note |
|---|---|---|---|---|---|---|
| 1 left 90 | 0.81 | 0.33 | 350 / 622 / 524 / 482 | 416 | 5.9 | topped up twice at the end |
| 2 left 90 | 0.99 | 0.65 | 370 / 638 / 587 / 480 | 425 | 3.0 | LF started late |
| 3 left 90 | 1.00 | 0.66 | 285 / 822 / 775 / 554 | 420 | 6.0 | **corrected** (overshot, came back); LF stood 2 s at up to 19 % push while the others turned |
| 4 left 90 | 0.83 | 0.54 | 415 / 680 / 626 / 477 | 446 | 3.4 | |
| 5 right 90 | 0.83 | 0.54 | 426 / 471 / 424 / 468 | 447 | 2.8 | |
| 6 right 90 | 0.64 | 0.41 | 395 / 439 / 431 / 462 | 429 | 3.1 | |
| 7 right 90 | 0.63 | 0.41 | 412 / 471 / 392 / 437 | 425 | 3.5 | |
| 8 right 90 | 0.66 | 0.43 | 362 / 445 / 371 / 458 | 410 | 3.5 | |
| 9 left 180 | 0.85 | 0.55 | 764 / 1222 / 1146 / 979 | 872 | 7.3 | **corrected**; LF started late |
| 10 right 180 | 0.72 | 0.47 | 795 / 980 / 813 / 931 | 863 | 5.5 | |
| straight, 1 m by tape | | | 1042 / 1025 / 1042 / 1019 | | | mean 1032 |

- **Both half turns were full half turns** by the counts (868 mm against 2 x 428).
- **Distance scale:** 0.508 m a turn reads 1032 mm for Scott's tape metre. Inside Scott's few centimetres, so I left it alone; the floor run below points the same way. Only the way out was recorded.
- **A turn that works:** full speed asked within 0.6 to 1.0 s, held steady, stick let go, standing 0.2 to 0.9 s later. No crawl at the end. No wheel stopped by itself, and no wheel waited for another.
- **Push:** left turns LF 9 to 12 % (19 standing), RR 8 to 12, LR 6 to 8, RF 4 to 6; right turns 6 to 8 for all.
- **Effective track by the mean of all four wheels:** left 0.66 m (scatter 5 %), right 0.55 m (3 %). Usable, but it needs two numbers, and the corrected turns are up to 12 degrees out.
- **By LF and RR alone: one track, 0.545 m, both ways, scatter 3 %; all ten turns within 4 degrees.** Those two carry the load in a left turn and slip least. LR and RF spin up to twice as far for the same turn.
- **How far to trust it:** I picked LF and RR after trying 15 combinations on the same ten turns, so the fit flatters itself. Scott's eye for 90 degrees adds about 5 degrees (6 %). The floor run below is the first test on turns it was not fitted to.
- Read this way, this morning's 08:05 pivots, which counted 89 to 90 degrees, really turned about 61 to 64. Scott's eye said 45. So most of the shortfall was the sum, not the speed.

## Part B: what changed

- **A pivot now goes as Scott's do.** All four wheels are told the same speed at every moment: up in half a second, steady, down to 0.20, then 0. It never crawls. Page default 0.50 turns/s, allowed 0.20 to 0.66 (0.66 is what Scott's stick asks hard over); up to 180 degrees; the range switch still caps it. Straights are as they were (default 0.20).
- **While one wheel stands in a pivot, the other three go on turning the robot at the same speed.** They do not creep and do not stand. That is what breaks LF loose in Scott's turns; creeping or standing would take that help away. The limit on it is time: a wheel that makes no way for 2 s ends the move for all four, as before.
- **Two limits differ in a pivot, on the evidence of the demonstration, not to make a test pass:** the gap between two wheels may reach 0.5 m (Scott's good turns had 0.27 m, one 0.54 m), and a standing wheel may push up to 20 % (LF broke loose at up to 19). Straights keep 0.1 m and 13 %.
- **Effective track:** `pivot_track_m` 0.545 and `pivot_wheels` LF and RR in `machines/skid4.json`. Left out, it is the measured 0.40 m and all four wheels. The old `scrub` factor is gone; this replaces it.
- **End of a move:** within 3 cm by the mean and no way made for half a second is "done", and the page says how much was missing. Not seen on the floor today: no move needed it.
- **The stand-in floor** has LF's gains of 26 Dec, sticks at a crawl, and slows LF in its four sticky places. Asked for a quarter turn at 0.50 it gives, wheel by wheel, the travel of Scott's own turns within about 7 cm.
- **Every drive is recorded by itself,** radio or Pi, from enable on to 3 s after enable off, in a file whose name ends in `_auto`. Same limits as the Record button, which still works beside it.
- **Each chip's 16 kept stops** go into the event record at every attach.
- **"node says"** on each wheel's card: the node's own word on why its wheel is armed or not, at all times.
- **Packs stay in:** `deploy/README.md`, the page's texts; and the foot of the page says how long the Pi has been up on the packs.

- 940 tests passed on the PC and on the Pi. On the Pi since 09:33 (`c347d1d`), restarted with enable and handover off, packs in.

## Part C2: the floor, 29 Dec, 09:34 to 09:38

MIDDLE, pivots at 0.50, straights at 0.30, Scott at the handover switch. No stop by any wheel, no fault, `throttled=0x0` before and after.

| Asked | Ended | By the wheels, degrees | Time, s | LF / LR / RF / RR, mm | Largest gap, mm | LF push, most | Scott's eye |
|---|---|---|---|---|---|---|---|
| left 90 | done | 89.1 | 3.4 | 327 / 601 / 582 / 520 | 275 | 12 % | |
| left 90 | done | 89.6 | 3.8 | 277 / 728 / 655 / 575 | **456** | 13 % | |
| left 90 | done | 88.9 | 3.5 | 367 / 640 / 590 / 479 | 274 | 11 % | |
| left 90 | done | 87.8 | 3.6 | 367 / 657 / 590 / 468 | 289 | 12 % | after all four: on the line |
| right 90 | done | 89.7 | 3.1 | 378 / 424 / 415 / 475 | 102 | 8 % | |
| right 90 | done | 89.2 | 3.3 | 359 / 462 / 469 / 489 | 134 | 10 % | |
| right 90 | done | 89.7 | 3.1 | 417 / 466 / 339 / 437 | 127 | 7 % | |
| right 90 | done | 89.2 | 3.3 | 386 / 482 / 407 / 463 | 97 | 10 % | after all four: on the line |
| left 180 | **ended by the gap limit** | 142 | 4.8 | 544 / 1059 / 1052 / 810 | 500 | 14 % | |
| straight +1 m | done | | 7.5 | -3 / -8 / +15 / -6 off | 24 | 4 % | about 2 cm short |
| straight -1 m | done | | 7.5 | -2 / -9 / +9 / -12 off | 24 | 4 % | back on its mark |

- **Scott's words on the turns:** in each set the first two were "almost perfect", the second two "maybe just a bit shy, but not by much"; "really close to being on the line". That is well inside 10 degrees a quarter turn, and it fits the wheels, which say 355 and 358 degrees for a full circle.
- **So LF and RR with 0.545 m hold on turns they were not fitted to.** One floor, one morning: another floor may need another number.
- **LF still sticks.** It started 0.6 to 1.0 s after the move began and stood again for up to 0.5 s. The others carried the turn, as in Scott's.
- The four-wheel mean would have been wrong here: in the second left turn LR ran 728 mm and LF 277 for the same 90 degrees.
- The second half turn was not started: a route ends at the first move that is not done.

## For chat to decide

1. **The gap limit in a pivot (0.5 m).** It adds up over the whole turn, so a long left turn reaches it with every wheel turning. One good quarter turn came to 0.46 m, so **a left quarter turn can also end early now and then**.
   My proposal: drop the adding-up limit for pivots and keep the rule that already catches a stuck wheel, no way made for 2 s (or 20 % push while standing). A bigger number would only move the edge: twice 0.46 is 0.92. Not changed today: it is a safety limit. Until then ask for a half turn left as two quarters.
2. **The distance scale.** Two readings now agree that the robot goes 2 to 3 % less than the wheels say: 1032 mm counted for Scott's metre, and about 98 cm driven for 1000 mm counted. 0.497 m a turn instead of 0.508 would fit both. The effective track must then go down by the same share, to 0.533, or the turns change. Both readings are by eye against a tape; a 2 m run with a tape would settle it.
3. **Your 0.3 turns/s for straights** is kept by the floor program, not by the page: `config/moves.json` still allows 0.5 and 2 m. Say if the file should be lowered.

## What is left

- The two decisions above, then a half turn each way on the floor.
- The right half turn by the Pi is untried.
- Old commits on GitHub: Scott's message to GitHub Support.
- Automatic recordings are never deleted by the program. The card has 107 GB free, and today's five minutes took 0.85 MB.

Records: on the Pi `~/fleet-data/bench/2026-12-29-task15-left`, `-right`, `-half`, `-metre` (with traces), and `recordings/skid4_2026-12-29_09-34-35_auto.jsonl`, the first recording that started by itself.
