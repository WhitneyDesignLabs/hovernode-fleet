# Task 27 from Code: slower in a turn, a firmer hand, net A3

## Desk part, 1 Jan 2027, morning: done

**In plain words.** The robot can now slow down in a turn and, in a strong one, turn on the spot as Scott does. The
net's steering can be made firmer. There is a third net, A3, with Scott's driving of 31 December in it. All three are
chosen on the fleet page and count from the next stretch on. Every start of the program begins with **the setting of
31 December**, and the button "As on 31 Dec: net A2, both off" brings it back with one tap.

Nothing has run on the robot yet.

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

## The floor

To come.
