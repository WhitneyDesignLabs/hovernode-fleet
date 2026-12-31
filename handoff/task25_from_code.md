# Task 25, report (31 Dec 2026)

## Plain words first

- **Six shadow runs, two more than asked:** three normal, three with recoveries, all clockwise and in MIDDLE. Nothing steered by the nets.
- **The Pi hardly feels them:** about 1 ms a row for both, 1.4 at most, of the 100 ms between two rows. **No row came late:** none of 12,284 steps was over 110 ms.
- **Net A, 0.20 at the desk: 0.19 to 0.24 on normal runs,** 0.22 to 0.39 with recoveries. It follows the course, but steers late.
- **Net B, 0.13 at the desk: 0.14 to 0.16 on normal runs,** 0.16 to 0.21 with recoveries. **I would not let it steer.** Most of its score is the turn rate, and that is the echo of Scott's own stick you warned of. With
  the rate held still it is hardly better than always steering the average. And when the phone's Wi-Fi stalled, it was worse than that.
- Training here and with you: no difference in any figure.

## Part A

1. **Training:** `net/train.py` run as it stood, with numpy 2.6.0, scikit-learn 1.10.0 and scipy 1.18.1 under Python 3.14, in an environment of its own in the private folder. The fleet program's own environment
   and the Pi get none of these. Then the export went in and it gave the same figures again. The program now also trains only when run (it trained when imported), and **leaves out runs marked `shadow`** in
   the list: else the shadow runs of Part B, in the same folder, would slip into the next training and into your figures.
2. **Export:** `net/models/a.json`, `b.json`: layers, activation, inputs in words and numbers, which runs trained it. Worked out in plain Python (`hovernode_fleet/shadow.py`), no numpy on the Pi. Against
   scikit-learn on 1000 rows of made-up inputs: held to 1e-6 by a test; on the recorded runs they are 1e-15 apart.
3. **Inputs:** `net/check.py` compares with `inputs()` in `net/train.py` over whole recordings; the tests hold the same on a made-up one (76 kB, no data of the house).
   **One difference, as you wrote it:** where the heading is unknown, the training draws a straight line across from the last to the next known rate, which the Pi cannot, so it holds the last one. In the ten runs
   that is 226 rows of 17,786, up to 26 degrees/s apart in single rows.
4. **The column** `"q": [A steering, A throttle, B steering, B throttle, ms]`, null for the first ten rows. B's two are null as long as no turn rate has been known at all. The header names each net by its
   file's sha256. If a net fails, the row is written all the same.
5. **Bars on the phone's page,** under the time, while a recording runs: you, net A, net B; right is right. Cost, measured as in Task 24 (24 s each, made-up sensors, one PC):

| | page without bars | with bars |
|---|---|---|
| Readings a second | 62.5 | 62.5 |
| Step between readings, ms: middle / 99 of 100 / longest | 16.0 / 17.5 / 23.7 | 16.0 / 17.5 / 18.0 |
| Between posts, ms: middle / longest | 252.2 / 265.4 | 254.1 / 261.7 |
| Round trip, ms: middle / longest | 5.8 / 14.6 | 4.4 / 15.0 |

`bench/shadow.py` judges a shadow run: error over the lap part, the three worst places in the lap and which way, how regular the rows were, and it works the nets out again here to compare with what the Pi
wrote. On the run of 11:02 it gives 0.200 and 0.131 as well. Rows without nets this morning: 100.0 ms apart in the middle, 101.3 in 99 of 100, 103.5 at most.

To train anew: `net/train.py`, then `net/check.py` in the same folder, then the tests.

## Part B: the runs

Steering error over the lap part, 1 is the full stick. "Average" is always holding the training runs' average stick (0.239).

| Run | File starts at | | Length | Usual speed, m/s | Average | Net A | Net B |
|---|---|---|---|---|---|---|---|
| desk | 11:02 | normal | 2:34 | 0.33 | 0.32 | 0.20 | 0.13 |
| 1 | 14:12 | normal | 3:15 | 0.24 | 0.31 | 0.21 | 0.16 |
| 2 | 14:18 | normal | 2:38 | 0.31 | 0.36 | 0.24 | 0.16 |
| 3 | 14:21 | normal | 3:13 | 0.25 | 0.29 | 0.19 | 0.14 |
| 4 | 14:26 | recoveries | 3:32 | 0.24 | 0.40 | 0.31 | 0.20 |
| 5 | 14:32 | recoveries | 3:55 | 0.22 | 0.49 | 0.39 | 0.21 |
| 6 | 14:38 | recoveries, fewer and longer drifts | 3:55 | 0.23 | 0.33 | 0.22 | 0.16 |

Throttle: 0.10 to 0.15 for both nets, in each run.

**A recovery run scores a net worse than it is.** Where Scott drifts off on purpose, no net can know it. The figure does not tell that part from a net that fails to steer back.

### How much of net B is the turn rate

| Run | Net B | A straight line from the turn rate alone, no sonar | Net B with the rate held at its average |
|---|---|---|---|
| desk 11:02 | 0.13 | 0.19 | 0.27 |
| 1 | 0.16 | 0.21 | 0.29 |
| 2 | 0.16 | 0.22 | 0.32 |
| 3 | 0.14 | 0.19 | 0.29 |
| 4 | 0.19 | 0.24 | 0.41 |
| 5 | 0.21 | 0.29 | 0.47 |
| 6 | 0.16 | 0.20 | 0.34 |

(Rows with a heading only; so run 4 is 0.19 here.) The line is steering = 0.241 - 0.0207 x (rate + 9.4), fitted to the seven training runs. It does as well as net A or better without seeing the island at all: so it
measures the echo, not the steering. If net B steers, the rate comes from its own stick: it would tend to go on turning because it is turning. And in run 4 the heading was unknown for 107 rows of the laps, up to
7.4 s at a time: there net B, on the held rate, was 0.42 off.

### Where they disagree most

By the heading within the lap: degrees turned to the right since the start. Pooled over the runs, in steps of 15 degrees, places at least 40 degrees apart. + is to the right.

| | Place | Error | Net | Scott | Which way |
|---|---|---|---|---|---|
| **A, normal runs** | 278 | 0.31 | +0.12 | +0.02 | 0.4 to 0.8 s too late |
| | 22 | 0.27 | +0.30 | +0.47 | 0.5 to 0.8 s too late, and too little |
| | 202 | 0.25 | +0.14 | +0.29 | 0.6 to 1.4 s too late, and too little |
| **A, recoveries** | 262 | 0.38 | +0.12 | +0.04 | no one shift in time; too much to the right |
| | 202 | 0.35 | +0.13 | +0.17 | 0.6 to 1.0 s too late |
| | 22 | 0.35 | +0.27 | +0.14 | about in time, too much |
| **B, normal runs** | 278 | 0.20 | +0.11 | +0.02 | 0.1 to 0.3 s too late, too much |
| | 112 | 0.19 | +0.58 | +0.64 | in time, a little too little |
| | 172 | 0.17 | +0.36 | +0.38 | in time |
| **B, recoveries** | 262 | 0.22 | +0.10 | +0.04 | up to 0.2 s too late, too much |
| | 82 | 0.22 | +0.10 | +0.08 | in time |
| | 22 | 0.21 | +0.23 | +0.14 | in time, too much |

None turned the other way at one of these places. The time comes from moving the net's curve up to 1.5 s to and fro until it fits the stick best; where that gains little the table says "in time". Longer than about
1 s it is a weak figure.

### What came with the runs

- What the Pi wrote and what this PC works out from the same rows: the same to the last digit, in all six runs.
- **The heading** ended 0.5, 2.1, 1.3, 0.9, 1.7 and 4.5 degrees from true. Before run 6 Scott looked at the phone: it is taped to a cardboard box that sits square to the chassis, nothing had slipped. For the 4.5 of
  run 6, where they parked a few inches to the right, it is the parking or the phone, and that cannot be told apart.
- **The rear right sensor was bumped** before run 1, turned further to the right, probably against the charging place; Scott set it back before run 2. Since when is not known, so this morning's runs may have it too. The nets
  do not use it, but the stop rule for moves backwards does.
- The bars cost the phone's heading nothing that shows: see the ages below.
- **The packs:** after the session, by Scott's meter: **front 40.3 V, rear 37.9 V.** Not metered before it; between this morning and this session they were on the charger for some two hours. The rear is
  2.4 V behind the front (2.0 V in Task 20) and just under the 38 V a session may start with, so it must be charged before the next one. A reading of both before a session is still missing.

| Run | 1 | 2 | 3 | 4 | 5 | 6 | this morning, without bars, runs without a longer stall |
|---|---|---|---|---|---|---|---|
| Age of the heading in a row, ms: middle | 173 | 176 | 179 | 183 | 151 | 156 | 144 to 178 |
| 99 of 100 | 287 | 288 | 293 | 2846 (two Wi-Fi stalls) | 303 | 307 | 285 to 309 |

## For the next step

1. Net A is the honest one: it steers from what it sees. Its lateness is the thing to mend, and it is worse at higher speed (0.24 at 0.31 m/s, 0.19 and 0.21 at 0.25 and 0.24); three runs are few to say so.
2. There are now five clockwise recovery runs, three of them shadow runs. `net/train.py` leaves the shadow runs out: take out `if not r.get('shadow')` if you want them in the training, and keep one of them aside.
3. In a recovery run the net also learns the drifting off. Run 6 was driven so that the two can be told apart: a slow drift, then one clear correction.
4. If a turn rate is to be used while a net steers, it should not come over the phone's Wi-Fi.

The recordings and `runs.jsonl` (marked `shadow`) are in the private folder as before; `not-runs\` has the drives to the mark and into the charging place. The logs of the afternoon are in `logs-afternoon\`.
