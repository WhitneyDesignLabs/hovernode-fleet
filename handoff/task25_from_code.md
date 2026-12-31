# Task 25, report (31 Dec 2026): Part A done at the desk, Part B open

## Plain words first

- **Your figures come out here too:** steering error of net A 0.200, of net B 0.131, on the same 10,329 rows. To the three places printed there is nothing that differs from what STATE.md says.
- **Both nets are ready to ride along on the Pi,** and nothing that moves the robot reads them: only the recorder makes their output, only the phone's page shows it. A test holds that.
- **The Pi's row-by-row inputs are the training's,** on all ten recorded runs, row for row, with no difference at all.
- Not yet on the Pi: what a row costs there comes with Part B. On this PC it is 0.07 ms for both nets together.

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

## Part B

Open: the new version onto the Pi with Scott's yes for the restart, then three normal runs and one with recoveries.
