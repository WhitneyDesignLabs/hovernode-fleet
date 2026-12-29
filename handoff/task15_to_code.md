# Task 15: pivots that really turn, a private line out of the public history, and the Pi keeps its own records

From chat, 29 Dec 2026, 08:40. Scott says "run task 15". He wants the drive system settled this afternoon, so keep
it tight: Part A first and alone, then B at the desk, then one floor session (C).

## Rules (changed today, by Scott)

- **The packs now stay in between tests.** Scott's decision, 29 Dec: pulling them means shutting the Pi down every
  time and losing its records; the robot has never run away; he pulls them to charge. So: a restart of the service or
  the Pi needs **enable off and handover off**, nothing more. Put this in `deploy/README.md`, the page's texts and
  the bench programs wherever "packs out" still stands. With the packs in, the Pi draws on the front pack all the
  time: say on the page how long the Pi has been up on the packs.
- His hands-on stays short: set up once, start, walk away. One floor session in this task. Chime when waiting, no
  timed waits. No ground move without him at the handover switch.
- Limits for the Pi's floor moves, set by chat today: one move at a time (a route only where Part C says so),
  straights up to 1 m at up to 0.3 turns/s, pivots up to 90 degrees at up to 0.5 turns/s, 1 m clear all round.

## Part A: take one private line out of the public history (do this first)

Chat wrote a private line into `STATE.md` on 28 Dec, and it was pushed. (Reworded by Code: what it said is not
repeated here.) Chat has already reworded the
line in the working copy of `STATE.md` and in `PARKED.md` (uncommitted). **Scott has said yes to rewriting history.**

1. Find every commit in which `STATE.md` (or any other file) holds that sentence or any other statement of when Scott
   travels or is away: search the whole history, not only the tip (`git log -S`, `git grep` over `git rev-list --all`).
   Look for dates near "leaves", "back to", "trip", "flight", "away", "Prescott" and "Arkansas". Where he lives and
   works is public and stays; **when he travels does not.**
2. Rewrite the history so those words are gone from every commit (`git filter-repo --replace-text` if it is installed,
   check first; else the plainest way that works). Keep everything else byte for byte where you can.
3. Verify on a fresh clone of the rewritten repository that the words are in no commit. Then force-push `main`.
   Ask Scott once, with the exact command, before the force-push. Tell him afterwards what GitHub may still hold
   (cached views of old commits by their hash, forks) and what, if anything, he can do about it there.
4. Update the Pi's clone to the new history (it only ever pulls).
5. Read `PARKED.md` for anything else personal, then commit it.
Report in plain words: which commits held it, that it is gone, and what cannot be undone from here.

## Part B: desk

1. **The end of a move** (your proposal in Task 14's report, approved): within about 3 cm by the mean and no way made
   for half a second ends the move as done, with what is missing reported. Make the stand-in floor's end phase as hard
   as the 29 Dec traces first.
2. **Pivots faster.** On 29 Dec 08:05 the three pivots at 0.20 ended at 89 to 90 degrees by the wheels; **Scott saw
   about 45.** At 07:25 (old rules) a pivot at 0.40 counted 87 and looked like nearly a quarter turn. On 27 Dec two
   pivots at 0.40 counted 352 for about 270 real, with the front encoders then under-counting. His reading: a pivot
   needs to be driven harder; crawling, the tyres scrub and the wheels turn without turning the machine, most of all
   while three wheels creep and wait for LF. A pivot turns on the spot, so a faster one is not a hazard in the way a
   fast straight is.
   - Page default for a pivot: 0.40 turns/s; allowed up to 0.50. Straights keep their default.
   - Check the waiting rule at these speeds: waiting for a stuck wheel must not mean three wheels grinding on the
     spot. Say what the other three are told while one stands, and whether they should stand too until it moves.
   - **An effective track width for pivots:** `machines/skid4.json` has the measured 0.40 m. A skid-steer turns less
     than its wheels say by a factor that depends on floor and speed; the usual cure is a calibrated "effective track".
     Add it as its own number (default = the measured track, so nothing changes until it is set), used only to turn an
     asked angle into wheel travel. Part C measures it.
3. **Record every drive by itself:** a recording starts when enable goes on and ends when it goes off (radio or Pi
   moves alike), same size limits, named so it is plain it was automatic. The Record button stays.
4. **Save each chip's 16 kept stops into the event record at every attach** (agreed with the node side, reply 020).
5. **The node's `# drive:` reason** (why an enabled wheel is not armed) shown on the page at all times.
6. Tests; commit; push; deploy to the Pi (enable and handover off; packs may be in).

## Part C: one floor session (Scott: robot on the floor, range MIDDLE, 1.5 m clear all round)

Before he starts: he puts one strip of tape on the floor and lines the crate's front edge up with it. That is the
only measuring tool.

1. From the page, by a small program he starts once (`bench/floor_moves.py` grown, or beside it): **four pivots of
   +90 in a row, as one route**, at 0.30, then again at 0.40, then at 0.50; then the same three with -90. After each
   set of four the robot should be back on the tape. Chime, and ask him one thing per set: "how far off the tape,
   roughly, and which way?" (a quarter turn short, a hand's width, spot on). Six answers in all. Between sets he
   squares it to the tape again.
2. From his six answers and the wheel counts, work out the effective track at each speed, say which speed turns most
   truly and most alike in both directions, set that speed as the pivot default and that track in the machine file.
3. One more set of four at the chosen speed with the new track, as the proof. One answer.
4. Two straights of 1 m at 0.3, out and back, for the end rule: one answer, "back where it started?".
If a wheel stops by itself in any of it, that ends the set; report it and go on with the next set.

## Report: `handoff/task15_from_code.md`, plain words first

Is the private line gone from the public history. How truly the robot now turns, in degrees per quarter turn asked,
before and after. The pivot speed and effective track chosen. What Scott did by hand, in minutes. What is left.

---

## Addition 1, 29 Dec 09:00 (chat): Scott shows the robot how he turns it. Part C changes.

Read node replies 023 and 024 first (`CNC-fusion-bridge/projects/hoverboard-node/replies-to-fleet/`) and
`projects/hoverboard-node/DRIVE-STATE.md`. LF's old gains are back (kp 1.14, ki 17.5, kv 3.99, d0 1.59): **put them
into `standin/floor.py`**, which still has the Task 116 values. LF is not being opened: the system has to live with a
wheel that sticks. The node side is parked.

**Scott's point (29 Dec):** by radio he turns this robot well, to within about 5 degrees on the lines of his floor, and
he does it with the stick hard over, never creeping. 0.2 against 0.4 turns/s may both be far below what he does: full
stick in LOW is 0.66 turns/s, in MIDDLE 1.32. So before anything is tuned, he demonstrates, and the Pi's pivots are
built from what worked.

### C0: the demonstration (Scott, about five minutes, radio only, handover OFF)

He presses Record on the page (or it records by itself if Part B3 is already on the Pi), then drives, with the robot
squared to a floor line at the start:

1. four quarter turns to the left, each ending on a line, **standing still for about two seconds after each**;
2. four quarter turns to the right, the same;
3. the same eight again in another speed range, if he normally uses more than one;
4. two half turns each way;
5. about a metre forward to a line and back.
He stops the recording and tells chat which sets he did, in which range, and any turn he was unhappy with.

### C1: what you take from the recording (desk)

Cut it into turns at the rests. For each turn, from the `C` and `R` lines: range and stick, each wheel's target and
speed over time (how fast it ramps, the top speed, how it ends), the push, the duration, and the travel of each side.
Then, taking each good quarter turn as 90 degrees (he puts it within about 5):

- **the effective track** at his speeds, left and right turns apart, with its scatter from turn to turn. If the
  scatter is a few per cent, wheel counts are a usable measure of a pivot at that speed; if it is tens of per cent,
  say so plainly: then only a heading sensor will do, and no calibration should pretend otherwise;
- **the shape of a turn that works:** top wheel speed, time to reach it, how he stops;
- whether a wheel stopped by itself or waited at the start in any of them, LF above all.
A table, one line per turn, in the report. Keep the recording; name it as the first demonstration set.

### C2: the Pi does the same (floor, Scott at the handover switch, tape or his floor lines)

- Chat raises the limit **for pivots only** to what the demonstration shows he uses, and at most 1.4 turns/s (MIDDLE's
  full stick); the range switch still clamps it. Straights stay at 0.3. Pivot angle up to 180 degrees.
- Make the Pi's pivot follow the demonstrated shape (speed, ramp, end) with the effective track from C1.
- Then the test of Part C as written, but at that one speed: four quarter turns each way as a route, one answer per
  set from Scott, then two half turns, then the metre out and back. Three or four answers in all.
- If the Pi's turns land within about 10 degrees per quarter turn, that is the result. If they do not while his do,
  say what differs between his turns and the Pi's in the traces.

Parts C1 to C4 of the first version (sets at 0.30, 0.40, 0.50) are replaced by this. Parts A and B stand.

### Addition 2, 29 Dec 09:05 (chat): the demonstration is recorded. Scott's own notes on it.

Recording on the Pi: **`skid4_2026-12-29_08-53-08.jsonl`**, 2:54, ended by Stop on the page, made by the program at
`816641b` (before any Task 15 change). No wheel stopped during the drive (the only stops are enable off at 169 s).
Top wheel speeds 0.59 to 0.66 turns/s: he drove in LOW with the stick hard over. One speed range only.

What he says of his own driving, for cutting it into turns:

- A couple of times he **overshot a turn and backed up** to the line. Such a turn has a reversal in it: take the net
  travel of each side for the angle, and mark the turn as corrected; use only the uncorrected ones for "the shape of
  a turn that works".
- A couple of quarter turns he left a little short, "maybe 88 or 87" degrees by eye, and did not correct.
- The two half turns: he believes both were full half turns, but says he may have turned only a quarter in one. Let
  the counts say which; do not assume.
- The pauses between turns should be long enough to cut on.
- The metre out and back is to tape on the floor at exactly 1 m, and he thinks he was within a few centimetres.
  **That is the best-measured thing in the recording:** use it for the wheels' distance scale (0.508 m a turn) before
  anything is said about angles.

So take every quarter turn as 90 degrees with about 5 degrees of doubt, and give the effective track with that doubt
carried through, not as a bare number.

**Correction to Addition 2, 09:10:** chat wrote "he drove in LOW" from the top wheel speed alone. That was a guess and
it looks wrong. Scott believes the switch was at MIDDLE, and the chips' last frame before the transmitter went off
shows range MIDDLE (channel 7 at 1500 us). Read the range and the stick from the `C` lines of the recording, turn by
turn, and say what a hard-over steering stick in MIDDLE asks of each side: the wheels topped out near 0.6 turns/s, about
half of MIDDLE's 1.32, so either the mixing halves a pure turn or he did not hold the stick fully over.
