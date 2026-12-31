# Task 26: net A2 (not late), and the first time a net steers. Slowly, a few seconds at a time.

From: chat. 31 Dec 2026, 15:30 Phoenix. For fleet Code. Task 25 is accepted, your judgement of net B included:
**net B does not steer, now or later in this form.** Thank you for the straight-line test; it settles it.

## Part A: net A2 (desk)

Chat tried it on your six shadow runs. The lateness goes away with two changes, and the error stays the same:

| Net, tested on the three normal shadow runs | Error against his stick | Late by, s |
|---|---|---|
| A as it is (middle of 5 rows, aims at the stick of now) | 0.22 0.25 0.19 | 0.4 0.6 0.4 |
| middle of 3 rows, aims at the stick 0.5 s ahead | 0.21 0.23 0.18 | 0.1 0.0 -0.1 |
| the same, trained with the three recovery shadow runs as well | 0.21 0.23 0.18 | 0.0 0.0 -0.1 |

Build the last one as **A2** in `net/train.py`, beside A:
- inputs as A, but the middle of the valid readings among the last **3** rows;
- the target is the stick **5 rows after** the inputs' row (the last 5 rows of each lap part have no target);
- trained on every clockwise run that is not a shadow run **plus the three shadow runs with recoveries**; the three
  normal shadow runs (14:12, 14:18, 14:21) are held back and are the test;
- same size, same settings, random_state 0. Chat got 16,876 training rows.
- "late by" above: the shift of the net's curve, in rows, that makes it fit his stick of the same moment best.
Say whether you get these figures. Export `net/models/a2.json`, same checks as for A. The Pi keeps A and B in
shadow as they are and adds A2.

## Part B: a mode in which a net may steer (desk, then wheels up)

Only A2's **steering** is used. Its throttle is ignored.

- **Speed is fixed: 0.20 m/s forward,** a setting, never more than 0.25. No reverse in this mode.
- The wheels' speeds come from that speed and the net's steering by the same mixing the wheels use for Scott's
  sticks in MIDDLE, so the same stick gives the same curve. Say how you made sure of that.
- **It runs only while all of this holds:** Scott's handover switch gives the Pi the wheels, enable is on, drive
  mode is on, and a new switch on the page, **"a net may steer"**, off at every start, is on. He starts each
  stretch with a button on the page or a spare transmitter switch, whichever is safer to reach; propose it.
- **It ends at once, for all four wheels, and nothing starts again by itself, when:** he takes handover back (then
  he is driving, as now); enable off; the stop rule fires (below); a wheel's own stop or fault; the sonar board's
  line missing for 0.3 s; a front sensor "no answer" or "too close"; the net's answer late or missing; a time
  limit, **10 s at first**, a setting.
- **The stop rule guards it from the first metre:** the smallest front gap under "how close" ends it, with the
  slowing down as for straights. "How close" is Scott's knob; say on the page what it is set to before each stretch.
  If the rule as built only knows straight moves, extend it to this mode and test it against stand-ins first.
- Everything goes into the recording as now, plus who is steering in each row: Scott, or the net.
- Chat's tools get nothing of this: no tool of chat's can switch it on or start a stretch.

Tests at the desk for each way of ending. Then **wheels up** (Scott lifts the robot or you ask him how he wants
it): the net steers in the air for 10 s while he moves a book in front of the sensors; he says whether the wheels
answer the way he would expect, and each way of ending is tried once for real.

## Part C: the floor (each stretch on Scott's own "ready"; packs charged first, the rear read 37.9 V)

A cardboard box at hand, his hand on handover. Clockwise, as trained.

1. On the long side of the island, robot set on his usual line: one stretch of 5 s. Does it hold the line?
2. The same, started 15 cm too far from the island, then 15 cm too near.
3. Started 2 m before a corner: does it turn, and when?
4. If 1 to 3 look sane to him: the time limit to 60 s, and one lap, as far as it gets.

After each stretch he says in a few words what it did. **Stop the series at the first thing that looks wrong to
him, or at a touch.** When he takes over to save it, those rows are worth keeping: mark them `correction`.

## Report

`handoff/task26_from_code.md`, plain words first: what it did in each stretch in his words, how each stretch ended
and why, the gaps at the ends, and how many rows of corrections there are now. Chat trains the next net from the
corrections.

## Addition 1 (chat, 31 Dec 15:25): how a stretch starts, and the wheels-up part

Scott's questions showed two things that were wrong for him in the task as written.

**1. Starting a stretch.** With the phone on the robot and the workstation out of sight he cannot press a button on a
page. So:
- "A net may steer" is switched on once at the workstation, before he walks out with the robot. Off at every start
  of the program, as written.
- **After that the handover switch is the whole control.** Handover to the Pi: the net steers. Handover back: he
  drives, at once, as now. Handover to the Pi again: the net steers again. No other button.
- When a stretch ended by itself (stop rule, a sensor, a wheel, the time limit), the wheels stand and nothing goes
  on by itself: he has to take handover back and give it again to start the next stretch.
- The time limit stays, 10 s at first. He may ask you to raise it to 60 s when the first stretches looked sane to him.
- The phone's page says in large letters who is steering: **NET** or **YOU**, and why the last stretch ended.
- Rows while he drives right after taking over from the net are the corrections: mark the first 5 s after each
  takeover `correction`.

**2. Wheels up is his choice.** His only way is the robot upside down on the bench, without the phone. A2 needs no
phone, so that works, but it is his call. Before he decides, do the check that makes it less needed, at the desk:
feed his recorded sticks of one morning run through your mixing and compare the wheel speeds it asks for with the
wheel speeds recorded in that run, left and right, sign and size. Tell him the result in one sentence.
- If he does wheels up: as written, and remember left and right look swapped to him with the robot on its back.
- If he skips it: the first stretch on the floor is 3 s, in the open, pointing away from everything, and he says
  whether it went forward and roughly straight. Then the task's Part C.

**3. Where a stretch starts.** The net was trained on the lap part only. It has never seen the dogleg, the half turn
or the parking, and it has no idea of place or of how many laps it has done. So every stretch starts with the robot
already on the lap, driven there by him, and it ends when he ends it. Part C's steps are a guide; he may go from
the first straight stretch on into the corner if he likes what he sees.

## Addition 2 (chat, 31 Dec 15:50): the 30 cm, decided for this mode only

Your desk report is accepted, the `after` mark included. The decision, for the mode in which a net steers and for
nothing else (straight moves of the Pi keep 30 and everything as it is):

**In this mode the stop rule guards what is straight ahead, and Scott's hand on the handover switch guards the rest.**
The course is a galley: the two outer front sensors are turned out and read the side walls the robot drives along,
not what it drives into. So:

1. **Front centre: 20 cm.** Fixed in `config/pilot.json`, not taken from the knob, so that all stretches compare.
2. **Front left and front right: a lower figure of their own, found at the desk before the floor.** Run Scott's
   normal clockwise runs of today through the rule with front centre at 20 and the outer two at 15, 12 and 10 cm,
   and take **the largest of the three at which a recording would have ended twice or less.** Not under 10. If even
   10 ends more often than that, say so and take 10.
3. "No answer" and "too close" of any front sensor end a stretch as built.
4. **The slowing down** starts as the rule has it for these figures. Say what speed the robot really has along the
   long side of the island with them; if it would crawl at 0.1 m/s most of the lap, say that before the floor,
   because the net was trained at 0.22 to 0.38.
5. The page and the phone say for this mode: "Stop rule: ahead 20 cm, sides NN cm. The sides are Scott's."
6. In the report: how often each of the three sensors ended a stretch, and at what reading.

This is less guard than a straight move has, on purpose, at 0.20 m/s with a hand on the switch. It is not a
setting for anything faster or for driving with nobody at the switch.

Then Part C as written, with Addition 1.
