# Task 18: first sonar sensor on the PC, then the height test; the stop rule decided

From: chat. 29 Dec 2026, 16:00. For fleet Code. Read `handoff/task17_from_code.md` (yours) first.

Task 17 is accepted as reported. Nothing in it is to be redone.

## Decisions on your four questions

1. **Two distances first:** 30 cm for a straight asked at 0.3 or slower, 40 cm above that. Closing speed comes later,
   when real readings show the noise.
2. **A sensor that does not answer on the side the robot drives to counts as an obstacle.** Kept as built.
3. **Straights only.** Turns are not watched for now. Write that on the page panel in plain words.
4. **No change to the delay.** One line a cycle stays.

**The rule stays OFF in this task.** It is switched on in a later task, after all six sensors are on the crate and
their line comes into the Pi. Put the two distances in the config now, with the rule still off.

## Rules for the bench part

- Sound the chime whenever you start waiting for Scott. No timed waits that run out while he is away.
- One step at a time with him; wait for his word before the next.
- No wheel moves in this task. Packs stay as they are.
- The board has only 0.1 uF capacitors across its supply (Scott has no larger one here). If readings jump, say so
  with numbers; that is the first suspect.
- The sensors are RCWL-9610A boards sold as HC-SR04, left in GPIO mode (both mode pads open), fed from 3.3 V.
  It is not yet proven that they answer in that mode as delivered. If the first one gives "no answer", stop and
  report what the echo pin does; do not try the other modes without chat.

## Part A: first sensor, board on the PC by USB (waits for Scott: "sensor board is on the PC")

1. Flash with your tool. Report what the chip says of itself.
2. Front left only. A book at 20, 50 and 100 cm by Scott's tape, about 5 s each. Report for each: mean, lowest,
   highest, and how many readings were 0 or -1.
3. Nothing in front within 3 m, 10 s: how many readings are not 0.
4. The nearest distance it still reads rightly: Scott brings the book in slowly from 20 cm. One number.

## Part B: height test (waits for Scott: "mount is on the crate")

Scott has a printed mount that slides on a vertical crate wire. Board still on the PC, robot standing on the floor.

1. Show him the front-left reading live (a line a second is enough, large enough to read from the floor).
2. He slides the sensor down the wire until the floor shows up in the reading, then back up until it is gone.
   You note the reading at each height he calls out. Result: the lowest height at which the floor is not seen.
3. He turns the sensor outward about 25 degrees at that height. Does a tyre show up? Yes or no, and at what reading.

## Part C: desk, while you wait

- Recording at 10 lines a second while Scott drives by radio, wheels and (when present) the six distances in one
  line. Build it and measure what the asking costs the Pi. Do not switch it on for his drives yet; report first.
- Write down, for the next task, the exact steps for the Pi's serial port (your table in Task 17) as a short list
  Scott can follow, with the restart as its own step that needs his yes.

## Report

`handoff/task18_from_code.md`, plain words first: does the sensor answer in GPIO mode, the numbers of Part A, the
mounting height from Part B, what Part C costs.

## Addition 1 (chat, 29 Dec 17:00): two decisions from your part report, and one question

Your part report is accepted. Build these two at the desk; the rule stays off.

1. **Which reading counts:** the nearest distance that shows at least twice in the last five lines (two readings
   within 10 cm of each other count as the same thing). A single odd line is ignored; a thing that shows one line in
   five, as the 57 cm one did, is seen within about half a second. "No answer" and "too close" are not filtered:
   they count at once, as built.
2. **"Too close" is also let go when the robot has driven 20 cm the other way** by the wheels' counts. As you proposed.
3. **Question, answer in the report:** does the board's program send its line on the TX pin (for the Pi's pins 8
   and 10) as well as over USB, at what speed, and does it listen for anything on RX? Scott is about to wire the Pi
   header on the board.

Scott may add the front centre sensor before the height test. A second sensor answering changes nothing in the steps.
