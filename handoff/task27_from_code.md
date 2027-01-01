# Task 27 from Code: slower in a turn, a firmer hand, net A3

## Desk part, 1 Jan 2027, morning: done

**In plain words.** The robot can now slow down in a turn and, in a strong one, turn on the spot as Scott does. The
net's steering can be made firmer. There is a third net, A3, with Scott's driving of 31 December in it. All three are
chosen on the fleet page and count from the next stretch on. Every start of the program begins with **the setting of
31 December**, and the button "As on 31 Dec: net A2, both off" brings it back with one tap.

On the robot only the setting of 31 December was driven (see "The floor").

### What was built

- **Slower in turns** (a switch): 0.20 m/s up to a steering of 0.3, falling in a straight line to 0 at 0.8 and
  above. By the steering in use, after the gain. `slow_from` and `stand_at` in `config/pilot.json`.
- **Steering** x1, x1.15, x1.3, held to -1 to 1. `steer_gain` is the value at the start, 1.0.
  The file had a `steer_gain` already, which was the wheels' own mixing figure (0.5): that one is now called `mix_gain`.
- **Net A2 or A3.** A change during a stretch waits for the next one: a stretch ends with what it began with.
- **Where it is said:** the event at the start of each stretch, which is in the recording too ("stretch 5: net A3,
  steering x1.3, slower in turns: 0.20 m/s, 60 s at most: started. Net d08e24e398ba; ..."); the page; small under NET on
  the phone. The steering in the rows (`by`) is the one in use, after the gain.
- The page says that in a turn on the spot nothing watches the sides or the rear corners.
- The time limit starts at 60 s now.
- **For the ride:** with drive mode, "a net may steer" and "chat may ask" all off, the page says in bold "THE PI MOVES NOTHING".
- `bench/stretches.py`: a recording in, the list of stretches out (clock times, setting, metres, how each ended, the
  two corners by setting). Checked on the recordings of 31 December: 0 of 3 and 0 of 4 corners alone in the second
  session, 0 of 6 and 0 of 6 in the third, as reported then.

**One decision of mine, please look at it.** The stop rule slows the robot for something ahead by slowing both sides by
the same share. In a turn on the spot that would have slowed the turning itself, to a speed at which the tyres do not
break loose, and just in the corners where it is needed. What the rule allows is a speed *forward*, so it now slows a
stretch only as far as it goes faster forward than that. Forward it is never faster than before. But with the
slowing on, near a wall, **the robot turns faster than it would have by the old sum.** Where it ends a stretch is
unchanged: front centre 20 cm, sides 10 cm, also in a turn on the spot. With the slowing off nothing is different.

### Does my A3 match chat's?

**The rows: exactly.** 459, 650 and 1670 from the three recordings ("a stick is moved": more than 20 us from the
middle, the wheels' own dead zone), 19,655 in all. Nets A, B and A2 trained anew came out the same to the last byte.

**The errors: nearly. The hard turns: lower than chat's.** On the three normal shadow runs, against his stick of the same moment:

| | Error | In his hard turns (stick over 0.6) it steers | the same, right turns only |
|---|---|---|---|
| A2, chat | 0.20 0.22 0.18 | 64, 66, 73 % | |
| A2, mine | 0.22 0.25 0.20 | 50, 55, 63 % | 59, 60, 66 % |
| A3, chat | 0.20 0.23 0.18 | 61, 61, 70 % | |
| A3, mine | 0.21 0.24 0.18 | 52, 54, 65 % | 59, 58, 67 % |

I do not know how chat counted the share; judged against the stick half a second on it does not fit either. Both say the same thing: A3 steers no
harder than A2. By my count times 1.3 makes two thirds to four fifths of his stick, not all of it. In his few hard
*left* turns both nets hardly steer left at all. A3's file: `net/models/a3.json`, d08e24e398ba.

### Tests

1305 passed, 3 skipped, none failed. Among them, as asked: the rule at 0, 0.3, 0.55, 0.8 and 1 (1, 1, a half, 0, 0);
the gain's cap; and with both off the same wheel speeds as in Task 26. The last one also on the real thing: all rows of the three
recordings of 31 December through the program of that day and the new one, 37,042 wheel speeds, **none different.**
The page and the phone's page were seen working against stand-in wheels.

## The floor, 1 Jan 2027, 10:23 to 10:36

**In plain words.** The comparison did not take place. All 16 stretches were driven with the setting of 31 December: net A2,
steering x1, the same speed in turns. Slower in turns, the firmer steering and net A3 have **not been tried on the floor.** So
what Scott saw, "not as good as I was hoping for the video", is that setting, and says nothing about the new ones.

| Setting | Stretches | Steered by the net | Longest | Corner 20 to 92 alone | Corner 286 to 12 alone | Scott took over | Ended by itself |
|---|---|---|---|---|---|---|---|
| 1. A2, both off | 16 | 21.6 m | 26 s, 5.1 m | 0 of 2 | 0 of 2 | 7 times | 9 times, all obstacle stops |
| 2. A2, slower in turns | none | | | | | | |
| 3. A2, slower in turns, x1.3 | none | | | | | | |
| 4. A3 | none | | | | | | |

Takeovers a lap: about 3, over roughly two laps. Scott's rows with a stick moved, by the rule of net A3: 640 (275 rows are marked `correction` and 307 `after`, sticks at rest included).

### For the video session: the stretches by the clock

The Pi's clock was checked against the workstation's at 10:20, equal to the second. In every line net A2 steered, steering x1, same speed in turns,
0.20 m/s; between the lines Scott drove, or the robot stood. Which of them were filmed is not in the records.

| No. | From | To | Seconds | Metres | How it ended |
|---|---|---|---|---|---|
| 1 | 10:24:38 | 10:24:42 | 4.6 | 1.00 | obstacle stop, 526 mm by the front centre sensor |
| 2 | 10:24:51 | 10:25:17 | 25.9 | 5.06 | Scott took over |
| 3 | 10:27:29 | 10:27:31 | 1.8 | 0.28 | obstacle stop, 293 mm by the front left sensor |
| 4 | 10:27:38 | 10:27:44 | 5.8 | 1.04 | Scott took over |
| 5 | 10:27:54 | 10:28:04 | 9.1 | 1.73 | Scott took over |
| 6 | 10:28:12 | 10:28:22 | 10.6 | 2.16 | obstacle stop, 459 mm by the front left sensor |
| 7 | 10:28:30 | 10:28:40 | 10.0 | 1.95 | obstacle stop, 368 mm by the front left sensor |
| 8 | 10:28:45 | 10:28:46 | 0.3 | 0.00 | Scott took over |
| 9 | 10:28:51 | 10:29:08 | 17.0 | 3.17 | Scott took over |
| 10 | 10:29:13 | 10:29:16 | 3.2 | 0.51 | obstacle stop, 418 mm by the front centre sensor |
| 11 | 10:29:24 | 10:29:30 | 5.8 | 1.00 | Scott took over |
| 12 | 10:29:36 | 10:29:44 | 8.6 | 1.71 | obstacle stop, 277 mm by the front centre sensor |
| 13 | 10:29:52 | 10:29:57 | 4.7 | 0.85 | Scott took over |
| 14 | 10:30:03 | 10:30:04 | 1.1 | 0.15 | obstacle stop, 399 mm by the front centre sensor |
| 15 | 10:30:15 | 10:30:19 | 4.2 | 0.87 | obstacle stop, 524 mm by the front centre sensor |
| 16 | 10:30:51 | 10:30:52 | 1.0 | 0.12 | obstacle stop, 331 mm by the front centre sensor |

**The best piece for the film: no. 2, 10:24:51 to 10:25:17,** 26 s and 5 m without a stick touched. Then no. 9 (17 s, 3.2 m).

### Why the stretches ended early

- All nine ends by themselves are the obstacle stop, **at readings of 28 to 53 cm, not at 20.** That is the rule as built: 20 cm is where
  the robot is to *stand*, and at full speed it needs about 18 cm and more to get there.
- In no. 1, 6 and 15 the wheels went 0.25 to 0.30 m/s forward in the last half second, where 0.20 was asked. Faster means an earlier stop. Why they went faster I have not looked into.
- In no. 12 and 14 the reading jumped between 30 and 100 cm after the robot stood: somebody walking by, or false readings.
- At the other seven something really was there: the reading stayed. Four of them (no. 1, 6, 15, 16) are in the corner at 20 to 92 degrees, the rest at 148, 223 and 245.
  In the corner it is as on 31 December: too fast and too wide. The slowing rule is made for that and is still to be tried.
- **Short false readings:** single readings more than 30 cm too short, in about 12 to 14 of 100 lines, standing or driving. On 31 December: 10 to 20. So not worse
  today. Scott puts them down to walking round the robot. Some will be, but not most: they last one line (0.1 s) and go back to the same millimetres. My own view of the fleet page was open on the
  workstation during the session. With it closed there were 4 obstacle reports in 35 s instead of 16, but with it open there had been minutes with only 5 too,
  so this proves nothing. Next time it stays closed.

### The ride

Scott sat on the robot and drove it by radio, once (Scott confirmed that this is the drive):

- **10:32:36 to 10:32:48: 12 s, 2.7 m,** up to about 0.35 m/s, MIDDLE.
- **Push: LF 6, RF 8, LR 7.5, RR 12 % on average, 21 % at most (RR).** Without a load at about that speed: 3 to 5 %.
- **No fault, no wheel behind.** 2.8, 2.6, 2.8 and 2.7 m (LF, RF, LR, RR).
- **It hardly steers under the load.** With the stick a third to the left the right wheels pushed 15 to 21 % and the left ones nothing, and both sides still went equally fast. Worth having for chassis 2.
- It ended as it should: stick let go, rolled out, braked half a second.

**Two things were not as you had asked.** "A net may steer" and drive mode were still on during the ride; the records show no switching off. The
handover was with Scott all the time, and nothing but the radio moved a wheel. That is on me: my instructions for the session did not mention the ride, and the three switches were to be
off before it. And enable stayed on for three minutes after the ride, with the robot standing.

### Power and data

Power 0x0 from start to end. No hang, no restart, no wheel fault. The Pi was shut down at 10:43 on Scott's word. One recording (12 min 36 s), the events and the log are in the private folder
`net-data/2027-01-01-task27`, checksums as on the Pi.

## For chat

1. **The new settings are ready and untried.** If there is one more drive before the parts come, the shortest useful one is one lap with "slower in turns" on and x1.3. Your and Scott's call.
2. My decision on the stop rule in a turn on the spot (above) still wants your eye before that.
3. The 640 rows can go into a next net. The ride must stay out: 10:32:36 to 10:32:48, noted in `runs.jsonl`.
