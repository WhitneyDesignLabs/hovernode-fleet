# Task 26, report, Parts A and B at the desk (31 Dec 2026)

The desk part came first. **Net A2 has steered the real robot since 31 Dec 15:56:** see "Part C" at the end.

## Plain words first

- **Net A2 is there and is not late:** your figures, but for the chance in the training. Table below.
- **The steering mix is clean:** put through the new code, Scott's recorded sticks ask for the same wheel speeds the wheels were told in that run, left and right, sign and size. So by Scott's own
  words **wheels up is skipped**, and the first stretch on the floor is 3 s, in the open.
- **The mode is built and every way of ending is tried, against stand-ins only.** Each stops all four wheels, and nothing starts again before handover back and on.
- **For you and Scott to decide: at "how close" 30 the stop rule will probably not let it finish a lap.** On Scott's own laps it would have stopped the robot 7 to 25 times in each recording. See "The 30 cm".

## Part A: net A2

`net/train.py` has A2 beside A: 16,876 rows, as with you. Same way of measuring for both of us, error / late by s:

| | 14:12 | 14:18 | 14:21 |
|---|---|---|---|
| A2, you | 0.21 / 0.0 | 0.23 / 0.0 | 0.18 / -0.1 |
| A2, here (the one exported) | 0.21 / 0.1 | 0.25 / 0.2 | 0.20 / 0.1 |
| A2, here, random_state 0 to 5 | 0.205 to 0.215 | 0.226 to 0.247 | 0.180 to 0.197 |
| Net A, here | 0.21 / 0.4 | 0.24 / 0.6 | 0.19 / 0.3 |

**Not the same to the last figure.** With other seeds I land on both sides of yours, 0 to 0.2 s late, so it is the chance of the training, not the data. Your middle row (without the recovery runs) comes out exactly the
same here: 0.212 / 0.231 / 0.184. I kept random_state 0, as you wrote. **These three runs are not in the training; the three recovery runs are.**

- **Where A2 is worst:** about 278 degrees into the lap it steers +0.10 to +0.20 where Scott steers -0.02. Worth watching on the floor.
- **Checks as for A:** plain Python against scikit-learn on all 16 runs: inputs the same, answers at most 1.2e-15 apart. `a.json` and `b.json` did not change.
- **Riding along:** the column `q` is now `[A s, A t, B s, B t, ms, A2 s, A2 t]`, the first five as before. The phone shows a fourth bar.

## Part B: the mode

**Where:** `hovernode_fleet/pilot.py`, `config/pilot.json`. It has its own copy of A2 and does not read the nets that ride along. A file of net B, or of net A, is refused. A2's throttle is thrown away.

### The mix

It is the sum in the nodes' own firmware (`ibus.h`), read there and written again here: dead band 20 us, left = throttle + 0.5 x steering, right = throttle - 0.5 x steering, times 1.32 turns/s, the top in MIDDLE.
`bench/mix.py` puts the recorded sticks of a run through it and compares with the recording. Turns/s:

| Run | Asked for by the mix against told by the node, middle of the difference | Same direction | Left, mean: told / did | Right, mean: told / did |
|---|---|---|---|---|
| 11:02, clockwise | 0.016 to 0.036 by wheel | 95 to 97.5 % | 0.69 / 0.67 | 0.47 / 0.54 |
| 10:54, clockwise | 0.010 to 0.048 | 96 to 98 % | 0.59 / 0.58 | 0.41 / 0.48 |
| 11:15, counterclockwise | 0.032 to 0.066 | 90 to 99.5 % | | |

With the sticks held steady the difference is 0.000 in the middle; the rest is sticks on the move between two rows. In a curve the inner wheels did a little more than told: the tyres scrub, and just as much under Scott's stick.

**Two things to know:**
- **A sharp curve is faster at the wheel than chat's moves.** At 0.20 m/s and full steering the outer wheels are told 1.06 turns/s and the inner ones 0.26 **backwards**, exactly as with Scott's stick. The robot as a whole
  never goes backwards. The other limits (0.5, and 0.66 in a pivot) stay as they are; this mode has its own: no wheel above 1.2.
- **The gain and the dead band are the factory's figures.** The fleet does not read these two from the nodes. The recorded drives agree with them. Changed on a node's page, they must be changed in `config/pilot.json` too.

### Starting

"A net may steer" is on the fleet page only, off at every start, and it goes off with drive mode. Then Scott's handover switch is all. For a start the program must have seen the handover **off, then on** at all four wheels:
turning the switch on with the handover already on starts nothing. It also wants enable on, MIDDLE, the stop rule on, all three front sensors answering and nothing in the way. If something is missing it says what (it gives the wheels up to 4 s
to come to rest first), and waits for back and on again. The net needs about 1 s of rows, which run while enable is on.

### Ending, each tried at the desk

| What | All four told to stop after, at most |
|---|---|
| Handover back; enable off; range switch off MIDDLE (the first two also tried at one wheel alone) | 0.7 s in the program. **Handover back and enable off act at the wheels themselves at once, as ever, without the Pi** |
| The page's switch, drive mode off, STOP on the page, STOP by chat | 0.4 s |
| Stop rule: under "how close" / a front sensor without an answer / too close | 0.6 s |
| Sensor board silent; the net's answer late | 0.45 s, of which 0.3 is the time you set |
| The net fails, or answers nonsense | 0.4 s |
| A wheel's own stop, fault, mark or restart; its link gone | 1.0 s |
| A link that sticks; a node that falls silent; a wheel that is pushed and stands | 0.95 / 2.8 / 3.6 s, the times all moves have |
| The time limit | when it is up |

The figures are the limits the tests hold, with stand-ins, not measured on the robot. After each of them the test waits 6 s with the handover still on: nothing moves. Taking the handover back and giving it again starts the next one.

**After handover back the sticks must be in the middle once before they drive.** That is the firmware, as after every move of the Pi, not new.

### The stop rule

As built it knew only straight moves; now it knows this mode as a straight forwards, with the same slowing down. Both sides slow by the same share, so the curve stays. Against a wall in front of each of the three sensors the
stand-in robot stood between 300 and 375 mm. The sides are not watched, and the inner rear corner in a curve neither. Handing over with something still in the way: refused, "Drive it clear first".

### The 30 cm (decided since: see "Addition 2" below)

At 0.20 m/s it slows from about 57 cm on and ends at about 37 cm. **On Scott's own laps the front sensors were often nearer than that.** Times a stretch would have ended, in each recording:

| "How close" | 30 cm | 25 cm | 20 cm |
|---|---|---|---|
| Ends in one recording | 7 to 25 | 3 to 18 | 0 to 14 |

At 30 that is 8 to 16 % of all rows, mostly the front left sensor. This is worked out from Scott's driving; the net may keep another distance. "Nothing below 30 is to be run" stands, and I changed nothing. For the first short stretches
it does no harm. For the whole lap, a decision of yours and Scott's is needed.

### What is kept, and shown

- **Each row has `"by": [who, steering in use, mark]`:** who is `scott`, `net`, `pi` (another move) or null. The mark is `correction` in the first 5 s after Scott took over from the net.
- **One addition of mine:** if the stretch had ended by itself and Scott then drives on, those 5 s are marked `after`, not `correction`: Scott did not take over because of what the net did. Use them or not.
- The events say for each stretch: net, speed, time limit, "how close", why it ended, and the three front gaps then and when standing.
- **Phone's page:** NET, YOU, or STOPPED in large letters, under it the time left, why the last stretch ended, and "how close". Seen working with stand-in wheels, in a browser at a phone's size, not on the phone.
- **Fleet page:** the switch, the time limit (3, 5, 10 or 60 s, only as Scott chooses) and the same words.
- **Chat's tools have none of it;** a test holds that. They keep STOP, which ends a stretch too.

Tests: 1258 passed, 3 skipped here on Windows.

**Rows of corrections so far: 0.**

## Addition 2: the net mode's own stop distances (desk, 31 Dec)

**Ahead 20 cm, sides 10 cm.** In `config/pilot.json`, for this mode only; the page's "how close" and the dial have no say in it, and a straight move of the Pi keeps 30 and everything as it was (a test holds both).

`bench/stops.py` puts the sensors' lines of a recorded drive through the real rule, with a stretch at 0.20 m/s that runs all the time over the lap part. Scott's eight clockwise runs of today without recoveries, each of about
three laps, front centre at 20 cm. How often a stretch would have ended:

| Sides | 10:46 | 10:54 | 10:58 | 11:02 | 11:11 | 14:12 | 14:18 | 14:21 | By front left / centre / right |
|---|---|---|---|---|---|---|---|---|---|
| 15 cm | 2 | **3** | 1 | 1 | 1 | 1 | **3** | 1 | 11 / 2 / 0 |
| 12 cm | 2 | **3** | 1 | 1 | 0 | 1 | 2 | 1 | 9 / 2 / 0 |
| **10 cm** | 2 | 2 | 1 | 1 | 0 | 1 | 1 | 0 | 6 / 2 / 0 |

- **How I read your rule:** every recording twice or less. Only 10 cm does that. If you meant the usual recording, 15 would do too (1 in the middle). It is one number.
- **The eight ends at 10 cm, by reading:** front left "no answer" four times (at 2, 101, 208 and 67 degrees of the lap), front left 80 mm (172 degrees) and 275 mm (333 degrees), front centre 234 mm (141) and 365 mm (116).
- **Half of them are "no answer", and no distance helps there:** one line without an answer ends a stretch, as built. That is once in about six laps.
- **An end at 275 or 365 mm is right:** the thing was suddenly there, in a corner, and from full speed the robot needs 18 cm to stand.
- Started at ten different moments, the counts stay the same, but for one end on 14:12 that falls right at the start.

**The speed with these figures.** The slowing down starts under about 47 cm ahead and 37 cm at the sides.

- **Along the long side of the island: 0.20 m/s, full speed all the way** (3.2 m at a stretch, in the table by place).
- Over the whole lap 0.19 on the mean, 90 % and more of the way at full speed, 1 to 2 % at the crawl of 0.10. Slowest at 130 to 180 degrees (0.15 to 0.16), at 260 (0.16) and at 330 (0.16).
- So it does not crawl. It does go a little below the 0.22 to 0.38 the net was trained at, everywhere.

This is Scott's line, driven faster than the net will. The net's own line decides on the floor.

**On the pages:** "Stop rule: ahead 20 cm, sides 10 cm. The sides are Scott's." An end now names the sensor and the reading, so the floor's ends can be counted by sensor.

Against stand-ins a wall ahead leaves the robot 20 to 28 cm away, one at an outer sensor 10 to 18 cm. Tests: 1262 passed, 3 skipped.

Packs before the floor (Scott's meter): front 40.73 V, still charging then; rear 38.0 V with the charger's light green, only 0.1 V more than before charging.

## Before Part C

1. Both packs metered: done, see above. The rear is just at the 38 V.
2. The new version on the Pi: done, 31 Dec 15:49, on Scott's yes, transmitter off. Four wheels live, no fault, Pi's power 0x0, the net's file the same as here.
3. Scott turns on drive mode and "a net may steer" at the workstation, time limit 3 s, range MIDDLE.
4. First stretch: 3 s, in the open, pointing away from everything. Did it go forward, and roughly straight? Off the lap the net sees what it was not trained on, so a curve there says little; the direction and the speed say much.
5. Then Part C, each stretch on Scott's own "ready".

## Part C, first session: 29 stretches of 3 s (31 Dec, 15:56 to 16:02)

**Scott:** "It did very well, as far as I could tell, in 3-second spurts. Like it almost might have made it around. ... There was a few corrections, but many times it actually was making corners in the right places, which is quite a good
first test." Scott gave the handover each time; the transmitter's batteries then ran low.

**In the data:**
- **12.5 m steered by the net** in 76 s, 761 rows. 0.19 m/s in the usual moment, once it is going.
- **The last eleven stretches ran one after another with no stick touched:** 5.6 m, and 172 degrees of the lap turned, corners included.
- **The first corner went wrong on the first pass and right on the second.** First pass (stretch 6): it turned in early and too far, 46 degrees in 3 s, and stood with **the front right sensor 9 cm from something**. It needed Scott's help
  until stretch 10. Second pass, one lap later (stretches 27 to 29): the same turn, 71 degrees, alone.

**How the 29 ended:**

| Why | Stretches |
|---|---|
| The 3 s were up | 20 |
| Stop rule, something really there | 5: no. 6 right 9 cm; 7 centre 36 cm; 8 centre 32 cm; 16 centre 49 cm, stood at 37; 18 left 24 cm, stood at 20 |
| Stop rule, a false reading | 3: no. 9 left 134 mm (really 32 cm); 10 left "no answer" (really 73 cm); 17 centre 160 mm (really 37 cm) |
| Scott took over | 1: no. 13 |

By sensor: front left 3, front centre 4, front right 1. A false stop about every 25 s of the net's driving. Four more times a stretch did not start because of a short reading or something there: front left each time.

**Where Scott drove between stretches:** after no. 8 (34 degrees right), after 10 (1.5 m, 98 degrees right), after 13 (0.4 m, 21 degrees left), after 18 (53 degrees right).

**For the training:**
- **`correction`: 51 rows, from one takeover.** 41 of them with a stick moved.
- **Careful with `after`: 902 rows, but only 122 with a stick moved.** The rest is Scott flipping the handover with the sticks at rest. Trained on as they are, they teach standing still or no steering.
- 297 rows of Scott driving without a mark, more than 5 s after a stretch, or before the first one.

**Three things seen:**
- After stretch 6 the robot turned 36 degrees to the left with no stick moved and no push on a wheel, with the handover at the Pi and enable on. **Scott:** it had cut the corner too sharply, and Scott pushed it with a foot to get it off the refrigerator, without thinking. So it probably touched there, or nearly. **Leave this out of any training:**
  the turn from -58 to -22 degrees, 4 to 5 s after the end of stretch 6. Its rows are marked neither `scott` nor `correction` (`by` is null), so a training that takes only Scott's rows leaves them out by itself. The recording stays as it is.
- When the inner wheels are told nearly nothing they roll free, and the robot was up to 0.25 m/s for a moment, 0.33 in single rows, in stretch 16. The stop rule uses the real speed, so it ended at 49 cm.
- In four of the 29 the net's steering jumped by 0.3 or more from one row to the next, with short false readings in the same moment.

Packs: not metered in this break yet. Pi's power 0x0.

## Part C, second session: 27 stretches of up to 10 s (31 Dec, 16:10 to 16:17)

**Scott:** "Much better. It made some of the corners on its own. It made the straighter stretches, for the most part, pretty well. It struggles with the hard corners where I'm really pivoting almost in place to make the tight turns."

- **Three laps, 31.9 m steered by the net** in 170 s, at 0.19 to 0.20 m/s. Both sessions: 56 stretches, 44 m.
- **The best piece:** stretches 35 to 38, four in a row, from 92 to 303 degrees of the lap, 7.5 m, no stick touched between them. The corner at 180 to 257 degrees in it went by itself.
- **Ends:** the 10 s were up 10; Scott took over 8; stop rule for something really there 6 (front centre five times at 29 to 50 cm, front left once at 23 cm); false readings 3 (no. 30 front right 361 mm, really about 1 m; no. 39 and 40 front left
  "no answer"). About one false stop a minute.
- **Rows marked `correction`: 384 here, 435 in all,** from nine takeovers; about 230 of them with a stick moved. The warning about `after` holds: 537 rows here, 125 with a stick moved.

### Where it fails: the same two corners in every lap

| Degrees of the lap | What happened | Scott's help |
|---|---|---|
| **20 to 92** | Turns too little, comes to stand with something 25 to 36 cm ahead (stop rule) | all three laps: 72, 68 and 68 degrees, turned nearly on the spot |
| **286 to 12** | Runs wide, Scott takes over | all three laps: 60, 86 and 82 degrees (the last includes driving home) |
| 212 to 265 | Fine on two laps | once, 41 degrees |

**Two causes, as I read them:**
1. **The net steers less than Scott there.** On the eight normal laps' recordings, at 15 to 60 degrees: Scott 0.41 to 0.58, A2 0.29 to 0.41. At 210 to 240 degrees: Scott 0.57, A2 0.30 to 0.39. At 285 to 315 degrees they agree (0.59 to 0.69 against 0.52 to 0.66).
2. **The mode cannot turn as tightly as Scott.** Scott lets the throttle go down in these corners (0.25 to 0.39, against 0.5 to 0.6 on the straights) and rescued the robot today with throttle 0 and steering 0.6 to 0.7: a turn on the spot. The mode always goes
   on at a throttle of 0.30. With the same steering that makes a wider curve, and once something stands ahead it cannot turn away from it at all.

**So more training alone will probably not mend it. A proposal, for chat to decide; nothing of it is built:** let the speed go down in tight turns, from 0.20 on the straight to nearly 0 at a strong steering, either by a fixed rule from the steering or from
the net's own throttle, never above 0.20. A turn on the spot is not watched by the stop rule at the sides and the rear corners. And in the training, more weight on the corners.

Packs: not metered between the sessions; Scott would have to shut the robot down for it. Pi's power 0x0.

## Part C, third session: 20 stretches with the limit at 60 s (31 Dec, 16:26 to 16:39)

**Scott:** "Quite a few good laps." Now the packs go on the charger, and the data to you.

- **40.0 m steered by the net** in 210 s. **All three sessions: 76 stretches, 84 m.**
- **No stretch reached the 60 s.** The longest: no. 70 and 76, 27 s and 5.2 and 5.3 m each, 128 and 124 degrees turned; no. 61 and 62 one after the other with no stick touched, 36 s, 7.0 m, 199 degrees.
- **Ends:** Scott took over 11; stop rule 8; front left "no answer" 1 (no. 61, really about 80 cm).
- **The eight of the stop rule:** six at something the robot then stood in front of (front centre at 32 to 53 cm, standing at 27 to 50); two at an outer sensor that something passed for half a second (no. 65 front left 335 mm, no. 73 front right 359 mm),
  with half a metre or more clear right after.
- **`correction`: 543 rows, 260 with a stick moved. In all 978, of which 487 with a stick moved,** from 20 takeovers.
- **More of Scott's own driving in this file:** Scott drove laps by hand between no. 70 and 71 and between 72 and 73, with rests. Those rows are `scott` without a mark: 4117, of which 1245 with a stick moved.

### The corners, again the same

The heading's zero is 90 degrees off here: take 90 from the degrees of this recording to compare with the table above. In that table's degrees:

| Corner | This session |
|---|---|
| **20 to 92** | Four times reached, four times Scott had to turn it round (63, 74, 91 and 44 degrees) |
| **286 to 12** | Three times reached, three times Scott took over (76, 75 degrees; the third in a lap driven by hand) |
| 212 to 265 | Alone twice (no. 62 and 72); not three times (after no. 66, 70 and 76) |

It is steady, then: straights and the easier corners go, these two do not. Both causes and the proposal in the second session's part stand.

### For chat

- **The data:** `hovernode-private\net-data\2026-12-31-task26\`: three recordings, `runs.jsonl` with what to leave out, the logs. In a folder of its own, so that no training takes them unasked. Checksums the same as on the Pi.
- **To decide:** (1) the speed going down in tight turns; (2) how the corrections go into the training of the next net: the rows with a stick at rest should not; (3) whether the next net keeps being tested at 20 and 10 cm.
- **Not done, of Part C as written:** the starts 15 cm too far from the island and 15 cm too near. Scott's stretches went on into the corners, as Addition 1 allows.

**The Pi was shut down at 16:40** (power 0x0 to the end). Packs after the session, metered by Scott with the Pi off and told to Code at 17:48: front 40 V, rear 38 V (before it: 40.73 and 38.0).
