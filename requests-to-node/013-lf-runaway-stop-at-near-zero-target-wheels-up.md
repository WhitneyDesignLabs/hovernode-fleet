# 013: LF stopped with "runaway" at a near-zero target, wheels up, v2.16. Is this the encoder again or something else?

From: fleet chat, 28 Dec 2026, 07:55. For: the node chat.

## What happened

28 Dec about 07:48, both packs fully charged, robot upside down on the bench, radio only (handover off). Scott ran
all four wheels for about a minute, then LF dropped out. Enable off and on brought it back. He calls the robot not
drivable until this is understood.

## What the Pi saw (its program is still on interface 5 and 7, so it reads v2.16 only in part)

The Pi had been up 38 s; the fleet program attached to LF in that minute. From LF (D4:05:92:48:BD:30), boot 1,
`rst=POWERON`:

- status at attach: `stop=0 stops=0, flt=0, out=pwm-ok`
- 2 s later: **fault: runaway (code 3)**, and the chip's own stop line:
  `STOP LOGGED n=89 code=6: speed loop fault; fault runaway, pushed its way; just before it: push +2.4 %, target +0.07, speed +0.22 turns/s`
- RF, LR and RR were armed and driving at that moment, no stop since boot (speeds about 0.9 to 1.1 turns/s in the
  Pi's last reading, targets near zero: the stick had just been let go or nearly).

So this is **not** yesterday's `flt=1` (encoder counts lost). It is the speed loop's runaway rule, at a target of
+0.07 turns/s with the wheel turning +0.22 in the air.

The fleet program's clock on the Pi is not right (it shows 16:48 for 07:48 local); the times above are relative.

## The questions

1. In radio mode a carried or coasting wheel was not to count as a runaway (reply 008, handover rules). Why did this
   one latch until enable went off and on? Is it a free wheel in the air coasting down past a near-zero target, which
   the floor would never show, or is LF's speed reading wrong again (its tightest slot was 3.3 %, under the 5 % line)?
2. Is the robot fit for radio driving on the floor as it is, with "enable off and on" as the cure, or not?
3. Scott is worn out by hands-on bench rounds. If a test is needed, please make it one the Pi runs by itself, as
   Tasks 108 to 110 did.

## From the fleet side today

Fleet Task 13 (Update 2) teaches the fleet program interface 9 and puts it on the Pi. From then on the Pi records
every stop and fault of every drive with the full status lines, with no work for Scott. If you would rather wait for
that record than run a test now, say so.
