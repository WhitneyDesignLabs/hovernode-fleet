# Task 21, report: the live view, the finer recording, one drive by radio (30 Dec, 17:00)

## Plain words first

- **The drive is recorded in one file: 13 min 44 s,** ten rows a second, all four wheels, the sticks and the five sensors in every row, no gap.
  Power stayed 0x0 throughout.
- **The left front wheel stopped counting at 12:47 (767 s) and did not come back,** though it was being pushed. Both of its encoder channels went
  silent; the other three wheels counted on. **For the map: do not use LF's count after 750 s.** It also stood for 8 s from 752 s.
  **Cause, by Scott: the wheel had come loose out of its attachment, so its encoder lost its alignment.** He saw it while driving and stopped at once;
  nothing broke. How long it was already loose before 750 s is not known, so its counts shortly before are to be taken with care too.
- **False short readings were frequent,** with the view open over Wi-Fi: a map has to throw out single short lines.
- Packs not metered before the drive: Scott's decision. Last reading 15:28, front 40.5 V, rear 38.5 V.
- Whether the view from above matched the room: Scott has not said yet.

## The three numbers

| | |
|---|---|
| Rows written | 8243 in 824.3 s, largest gap between two rows 0.11 s |
| Sensor lines missing | **0** lost or garbled at the Pi; of the 7843 board lines in that time 8 are in no row, because two came between rows |
| False short readings | **3435, in 2663 of 7835 lines** (front left 628, centre 922, right 1021; rear left 393, right 471) |

Counted as false: one line at least 15 cm nearer than both the line before and the one after. The robot was moving, so some of these are real narrow
things passed quickly. In about half of all rows no wheel moved.

## The file

`C:\Users\homet\Documents\hovernode-private\pi-2026-12-30-t21\skid4_2026-12-30_16-44-09_auto.jsonl` (4.6 MB, private, not in Git). One JSON object a line. The first line is the
header; it holds each wheel's settings and where each sensor sits. The finer rows are those with `"k": "row"`:

| Column | What it holds |
|---|---|
| `m` | time in s, the Pi's steady clock; the drive's start is `mono` in the header. Use this one |
| `w` | the same moment as clock time, s since 1970 |
| `p` | counts of the four wheels, **in the order LF, RF, LR, RR**, as the wheel says them. **Forward for the robot is minus for LF and LR, plus for RF and RR** |
| `a` | how old each of these counts is, ms, same order. 24 in the middle, 172 at most in 99 of 100 |
| `u` | push of each wheel, % |
| `c` | the transmitter's channels 1 to 10, us: 1 steering, 2 throttle, 5 enable, 6 handover, 7 speed range, 9 the "how close" knob |
| `s` | the six distances, mm, **in the order front left, front centre, front right, rear left, rear centre, rear right.** 0: nothing seen; -1: no answer. Rear centre has no sensor: always -1. Raw, with all false readings |
| `sn` | the sensor board's own number of that line. The same number twice: no new line since, the same readings again |
| `h` | "how close" in mm, who set it, and the speed limit a move is held to (null: the Pi moved nothing) |

- About 328 counts are one wheel turn (from the wheels' own speed lines), and one turn is 0.5021 m on the floor.
- The six distances are fired in pairs, 35 ms apart, one round in 105 ms: within a row they are up to about 0.1 s apart.
- By the counts, forward and back: LR 38,480 and 3,912 (about 59 and 6 m), RF 38,271 and 4,093, RR 36,150 and 4,451, LF 34,105 and 2,418 (it stopped counting).
- The other lines in the file are the wheels' own lines, as before (`n` the wheel, `l` its line).

## What was built

- **`bench/sensor_view.py`, `http://<pi>:8082`:** the robot from above, drawn from `positions.json`, front up, a wedge of 20 degrees to each side for each
  sensor, as long as the middle of its last two seconds, to scale out to 2 m. Nothing seen: open to the edge. No answer or too close: red. No data
  for a second and a half: it says NO DATA. The crate's length is not in `positions.json`; it is drawn square. The big numbers are under `/numbers`.
- **The finer recording is on** (`config/recording.json`, 10). Cost on the Pi with stand-in wheels, 40 s: 14.8 % of a core instead of 10.6, 21.0 MB an
  hour instead of 14.4. On the drive the sensor board's line stayed whole.
- New in a row: `sn`.
- Task 20's Addition 6: its desk parts were not built, as you said.

## Open

- **The left front wheel, before any further drive or move:** fasten it, set its encoder again, then a wheels-up check that it counts 328 a turn both
  ways, as after every work on an encoder. The other three attachments deserve a look at the same time.
- Pi shut down properly at 17:08, all records of the day on the PC and compared. Both packs go on the charger for the night.
