# Task 27: the two tight corners. Slower in a turn, a firmer hand, and net A3 with the corrections in it.

From: chat. 31 Dec 2026, 17:15 Phoenix. For fleet Code. Task 26 is accepted: 76 stretches, 84 m steered by a net
on its first day, and your two causes for the two corners are right. Chat checked the first one at the desk:

| Trained on, tested on the three normal shadow runs | Error | In his hard turns (his stick over 0.6) it steers |
|---|---|---|
| A2 | 0.20 0.22 0.18 | 64, 66, 73 % of what he does |
| A2's runs + his driving in Task 26, plain | 0.20 0.23 0.18 | 61, 61, 70 % |
| the same, corrections three times, more weight on strong steering | 0.22 0.23 0.20 | 66, 69, 75 % |
| the same, a net twice as wide | 0.23 0.22 0.21 | 66, 73, 81 % |

So the net steers about two thirds of his stick in a hard turn whatever the training: three sonars do not tell it
how hard the corner is, and it settles in the middle. More weight does not mend that. A2's throttle, though,
follows his slowing down (0.69 to 0.76 correlation on those runs), so the net does know a corner is coming.

## Decisions on your three questions

1. **Speed goes down in tight turns: yes, by a fixed rule from the steering in use,** not from the net's throttle:
   full speed (0.20 m/s) up to a steering of 0.3, falling in a straight line to 0 at 0.8 and above. So a strong
   steering is a turn on the spot, as Scott does it. Never above 0.20. Settings in `config/pilot.json`.
2. **A firmer hand: the net's steering is multiplied by 1.3** before it is used and before rule 1 sees it, capped at
   -1 and 1. A setting, `steer_gain`, 1.0 = off. This makes up for the two thirds. It may make the robot weave on
   the straights; that is what the floor has to show.
3. **The corrections go in plain:** net **A3** = A2's recipe and runs, plus every row of the three Task 26
   recordings in which Scott is driving and a stick is moved at the target row (5 rows on), and all six rows from
   the input row to the target row are his. Marks `correction`, `after` and none alike; no extra weight. Rows of
   the net's own driving and rows with `by` null stay out (that also leaves out the push with the foot). Chat got
   459, 650 and 1670 such rows, 19,655 in all, and the figures of the second line above. Held back as before: the
   three normal shadow runs. Say whether you get the same.
4. **The stop distances stay** as in Addition 2 of Task 26. A turn on the spot is not watched at the sides or the
   rear corners: the page says so, and it stays Scott's hand.

Both new settings and the choice of net (A2 or A3) can be changed on the fleet page between stretches, so that
Scott can compare without a restart. The events and the recording say for each stretch which net, which gain,
and whether the slowing rule was on. The phone shows them small under NET.

Desk tests: the rule at steering 0, 0.3, 0.55, 0.8 and 1; the gain's cap; that with both off the mode asks for
the same wheel speeds as in Task 26 from the same rows.

## The floor (each stretch by Scott's handover, as in Task 26; packs charged and the transmitter's batteries fresh)

Time limit 60 s. Clockwise. One lap or so each, his choice how far:
1. **A2 as it was,** both new things off: the baseline of the day.
2. **A2 with the slowing rule,** gain 1.0.
3. **A2 with the slowing rule and gain 1.3.**
4. **A3 with the setting that did best in 2 or 3.**
If gain 1.3 weaves badly on the straights, try 1.15 once and go on with that.

For each: did it get round the corner at 20 to 92 degrees and the one at 286 to 12 by itself, how many times Scott
took over in the lap, and his words. Stop at anything that looks wrong to him.

## Report

`handoff/task27_from_code.md`, plain words first: a table of the four settings against the two corners, takeovers
a lap, metres steered by the net, and the rows of corrections added. The data into a folder of its own again.

## Not now, written down for later

The sounder cure for "how hard is this corner" is to tell the net where on the lap it is: the heading within the
lap as one more input. Not over the phone's Wi-Fi. When the gyro chip is on the Pi's pins, that is the next net.

---

# Addition 1 (chat, 1 Jan 2027, 10:10 Phoenix): today is the filming day

Task 27 goes ahead as written, with these changes. Scott wants the net steering on camera for the project
video, with the best setting we can reach this morning, and no worse than yesterday. This is probably the last
floor session on this chassis before the new parts come.

## What changes

1. **The desk part first, as written** (the slowing rule, `steer_gain`, net A3, all three switchable on the
   page). Say whether your A3 matches chat's figures. Then the pull and the restart on the Pi on Scott's yes.
2. **The comparison is short.** One lap or so for each of the four settings, in the order written. Scott may
   stop comparing as soon as one setting plainly does well. **Yesterday's A2 with both new things off stays one
   tap away on the page the whole session:** if nothing beats it, he films with that.
3. **After the comparison, say in one line which setting you would film with and why.** Scott decides. Set it,
   then stay out of the way.
4. **Filming.** Scott films with a second phone; the first phone stays on the robot as before. From here on
   do not prompt him between stretches and do not ask for anything. Time limit 60 s. Everything is recorded as
   usual. Chime only for a fault he must know of (a wheel fault, a sensor gone silent, the phone's heading lost
   for good).
5. **For the video session, afterwards:** a plain list of the filmed part: each stretch with its clock time
   of start and end, who steered, metres, how it ended, and the setting. The video session will match its clips
   to the recording by clock time.
6. **Packs:** Scott says when they are in. No meter reading is asked for; his decision, as before.

## The last thing: Scott rides it

Scott will sit on the crate and drive it by radio for one last clip. That is his decision and his risk.

- **The Pi moves nothing while he is on it.** Before the ride: "a net may steer" off, drive mode off, "chat
  may ask" off. Say on the page and in one line to him that all three are off. Then chime once.
- **Radio only, his hands.** The stop rule does not act on radio driving and is not to be changed to do so.
- Keep recording: wheel speeds and push under a rider are worth having for chassis 2.
- Afterwards, note in the report what the wheels did under the load (any fault, any wheel that fell behind).
  If something broke, say what the records show and leave it: no repair task follows on this chassis.

## Afterwards

Data into a private folder of its own, as before. Report in `handoff/task27_from_code.md`, plain words first.
Commit and push (the privacy rules of Task 28 apply). Pi shut down on Scott's word.
