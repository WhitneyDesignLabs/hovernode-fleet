# Task 20, report: desk parts, wiring check and the standing box tests (30 Dec, 16:10; no move yet)

## Plain words first

- **30 Dec, 16:10: the box tests are done, standing, front and rear; no move yet, chat has three things to decide.** The front is covered over the whole
  width at 60 and 35 cm. The rear is too, except the left tyre at 35 cm. (1) The Pi's Wi-Fi makes false short readings: stop rule 3 of 5, or a supply
  of its own for the sensor board. (2) "How close" below 30 cm is not safe for a box in front of one tyre. (3) Rear left: turn it out or not.
- **Five of the six sensors work and are on the right wires. The board's rear left wire is dead and stays so (Scott).** The rear gets its two corners and
  no centre: Part A2 below.
- **Scott's decision, 30 Dec: he does not run round with the tape. Chat works the positions out from his photos** with a scale tape in them, and gives Code
  the numbers. What is needed and in what form: "For chat: the numbers from the photos", at the end.
- All sensors are on their mounts, and this version runs on the Pi. The Pi has not moved the robot in this task; Scott drove it by radio to turn it.

- **A way that an obstacle stop closed now stays closed** until the robot has gone 20 cm the other way, or Scott presses "Open the way forwards" on the page. That nothing is seen any more, standing, or a turn does not open it. A lower setting does not either.
- **"How close" is Scott's to set,** with a slider on the page or with a dial on the transmitter. Whichever was moved last counts, and the page says who set it. Every start of the program begins at 30 cm. Chat can read it, not set it.
- **A straight move slows down for what is ahead** and creeps the last stretch at 0.2, instead of running at full speed until it is stopped.
- **5 cm is honestly within reach at 0.2,** by the figures. Before the slider goes that low, one tape reading is missing: how far tyres or crate stand out in front of the sensors.
- Only tested against stand-ins and this morning's recorded readings. Not on the Pi, no wheel has moved.

## For chat to know or decide

1. **The dials are not within the first eight channels, but on 9 and 10.** In all recordings these are the only two that stand at odd values, still to 1 us within a drive (1308 to 1337 and 1133 to 1200 on different days). **Proposed and set: channel 9; 10 stays free.** Which of the two knobs that is shows when Scott turns one.
2. **The lower end of the slider.** The distance counts from the sensors, as the tape has so far. What stands out beyond them comes nearer than that. So the lower end is 5 cm plus what stands out (`overhang_cm`); **while that is not measured it is 20 cm,** the nearest the robot has stood to a box so far.
3. **The setting is where the robot stands at the latest, not where it usually stands.** With the usual delay it stops about 5 cm earlier: set to 5, some 10 cm on the stand-ins. If Scott wants to be nearer than that, the delay has to come down (Task 17, a line after each firing), not the setting.
4. **At 30 cm it now stops a little earlier than this morning:** the stop is asked at 36.6 cm instead of 30, because the worst case is counted in.

## The figures

What the robot still goes at worst, after something comes to this distance:

| Speed | Must be seen | Delay at worst | Runs on (most seen) | Together |
|---|---|---|---|---|
| 0.2 (11 cm/s) | 2 of 5 | 0.47 s | 1.4 cm | **6.6 cm** |
| 0.3 (15 cm/s) | 2 of 5 | 0.47 s | 2.8 cm | **9.9 cm** |
| 0.5 (really 0.45, 22 cm/s) | 4 of 6 | 0.68 s | 5.2 cm | **21 cm** |

- 0.47 s was the figure for two lines. Four of six takes two lines more: 0.68 s.
- The count goes by the speed of now: a move asked at 0.5 that has slowed to 0.3 or less counts as a slow one.
- It starts to slow down 0.9 s earlier than it must, because readings and wheels lag. With less the stand-ins still ended from full speed.
- When the way is free again it speeds up as gently as at a start.
- Something that is suddenly there nearer than the last column cannot be stopped for in time at that speed. That was so before too.

**This morning's eleven recorded drives through the new rule, as if each had gone forward at 0.5:** at 30 cm it stops the box drives at 35 to 38 cm on the sensor; in the half metres with the way free it neither stops nor slows. The quiet 6 minutes from the height test: no stop, no slowing.

## What was built

- `config/sonar.json`: for each sensor sideways, angle and height (null: not measured), what stands out, the dial's channel. The code assumes no layout. The numbers are on the page and in the first line of each recording. The old two distances are gone.
- Recording: in the finer rows the value in force, who set it, the speed a move is held to, and ten channels instead of eight, so that both dials are in. The finer rows are still off; without them the channel lines hold the dials, and each change and each start of a straight is written with the value.
- `bench/floor_moves.py --set close` for Part C step 5. It refuses unless the setting is at its lowest, says how fast each 10 cm of the last half metre was, and sends STOP itself 2 cm before the set distance if the rule fails.
- All tests pass on the PC, 32 of them new.

## The note about the turned-out sensor

**It fits partly.** The box's right edge was 6 to 7 cm left of the sensor, so no part of its flat front ever stood square in front of it: what came back can only have been an echo from the edge. Such an echo is weak, and it was gone from one reading to the next, both times at 30 cm. Not explained by this: why just at 30 cm, and why the box was 4 to 8 cm nearer than the sensor said. An edge 6 to 7 cm to the side makes only about 1 cm of that.

## Part A2, the wiring check (30 Dec): five of six pass, rear left's wire is dead

- Pi: 0x0, 33 to 39 °C. The board's line in a quiet minute: 571 lines, 0 garbled, 0 missed.
- **Rear left: no answer, in every line.** The other five answer. Stopped there, as asked.

| Place | No answer | Nothing | Under 40 cm | Middle (least to most), cm |
|---|---|---|---|---|
| front left | 0 | 0 | 0 | 48 (47 to 49) |
| front centre | 0 | 0 | 1 | 48 (36 to 50) |
| front right | 0 | 118 | 6 | 121 (18 to 126) |
| rear left | 571 | - | - | - |
| rear centre (hung loose) | 0 | 1 | 60 | 60 (16 to 202) |
| rear right (hung loose, something 10 cm in front) | 0 | 0 | 571 | 10 (6 to 10) |

This first minute is not step 5: things stood near.

- **The sensor is good, the wire is not.** Scott swapped plugs with the power on: the sensor from rear left answers on the rear centre wire, a
  working one on the rear left wire stays silent. A first swap had caught rear right instead of rear left; the recording showed it. The board
  never restarted and lost no line meanwhile.
- **Scott's decision: no more work on that board.** The sensor on the rear centre wire goes to the left rear corner; the rear centre place stays empty.
- Built for it, in `config/sonar.json` for each place: `guards` (false: shown and recorded, holds no move back) and `wire` (hangs on another place's
  wire). The page says both. All tests pass on the PC, five new ones.
- `bench/wiring_check.py`: steps 2 and 5.

**Step 2, each place by itself (book or hand held by Scott, 57 lines each):**

| Held in front of | It read, cm | The others |
|---|---|---|
| rear left (rear centre wire) | 17 | none |
| front left | 20 | none |
| front centre, book | 20 | front left 21 and front right 22 saw the same book |
| front right, book | 18 | front centre 22 saw the same book |
| front centre, flat hand close to it | 4 | none: so the three front wires are neither swapped nor bridged |
| rear right | 18 | none |

So at about 20 cm one book in the middle is seen by all three front sensors.

**Step 4, shared triggers: no false echo.** With something under 25 cm at one, its partner at the other end showed under 43 cm: front centre 0 of 83
lines, rear left 0 of 178, rear right 0 of 119, front right 1 of 61 (a single 42 cm). Front left has no partner now.

**Step 5, a quiet minute in a small room (nearest things 80 to 155 cm away):** 571 lines, 0 garbled, 0 missed, 0 "no answer" from the five. Under 40 cm:
front left 0, front centre 1, front right 2, rear left 0, rear right 2, always one line alone. By the rule (2 of 5, or 4 of 6) nothing under 79 cm
ever counted.

**New to know:** seven lines of the 571 hold wrong, too short distances, each time at both sensors of a trigger pair. In six of the seven both
show the same one to within 2 mm (169 and 169, 259 and 259, 490 and 492, 425 and 425 ...); in the seventh 254 and 740. Two real echoes would not agree like that: something ends both echo pulses at
the same moment. Front left, whose partner's wire is dead, had none. The cause is not found; the rule takes no notice of single lines.

**In the settings now:** front left, front centre and front right guard. Rear left (on the rear centre wire) and rear right are shown and recorded, and do
not guard: rear left is only zip-tied. The rear is to have its two corners, turned out by 20 to 25 degrees (Scott).

## For chat: the numbers from the photos

Scott sends chat pictures of all five sensors with a scale tape in them, once rear left is on its mount. Please put the numbers in the next addition to
the task, in this form. Code copies them into `config/sonar.json`, which takes nothing else:

```json
{
  "sensors": {
    "front left":   {"side_cm": null, "angle_deg": null, "height_cm": null},
    "front centre": {"side_cm": null, "angle_deg": null, "height_cm": null},
    "front right":  {"side_cm": null, "angle_deg": null, "height_cm": null},
    "rear left":    {"side_cm": null, "angle_deg": null, "height_cm": null},
    "rear right":   {"side_cm": null, "angle_deg": null, "height_cm": null}
  },
  "overhang_cm": {"front": null, "rear": null}
}
```

- Left and right are the robot's own, looking forwards.
- `side_cm`: from the robot's centre line to the middle of the sensor. **Left negative**, right positive. -60 to 60.
- `angle_deg`: 0 is straight out; **turned outward is positive**, on both sides. -90 to 90.
- `height_cm`: middle of the sensor above the floor. By tape on 30 Dec: 22 for front left and front centre, before the mounts.
- `overhang_cm`: how far the foremost part of the robot, tyre or crate, stands out beyond the face of the front sensors, straight ahead; where they are
  not level, beyond the one that sits furthest **back**. The same at the rear. 0 if nothing does. 0 to 30.
- null where a picture does not show it: better than a guess.
- For the report, not for the settings: the robot's full width over the tyres, and from each front sensor to the outer face of the tyre on its side.

**How exact.** Sideways, angle and height are only shown and recorded; nothing is worked out from them yet, so 1 or 2 cm and 5 degrees are good enough.
**`overhang_cm` is the one that counts:** it sets how near the slider lets the robot come. If it is too small, a tyre can touch before the robot stops. Please
round it up, say how sure it is, and I would have Scott check that one distance with the tape. While it is null nothing under 20 cm can be set.

**For the pictures:** the tape in the same plane as what is measured, the camera square to it and well back. From above for sideways, angle and overhang;
from the front or side for height.

**For chat to decide:** may the two rear corners guard straights backwards once rear left is on its mount? They are set to "only shown" now. A box in the
middle behind the robot may stand in a gap between them: how wide that gap is has not been measured. I propose yes, and to measure the gap in Part B.

## Before anything else: the Pi's power

At about 12:10 the Pi said **0x50005: under-voltage now, and held back because of it.** Until then it had been 0x0 at every look since 11:38 (the last one
after the quiet minute). Seconds later it was gone from the network, while its data was being copied and **before the shutdown was sent**. So it probably
went off without shutting down. **Scott pulled no pack and pressed nothing.**
- It fits the front pack's supply going away: the Pi runs from the front pack, and without it the wheels' boards feed it backwards through USB, badly, with
  this same flag (seen on 26 Dec). 
- **Scott's meter: the front pack read 32 V before the charger. So it was empty, and very likely its own protection switched it off.** The Pi's supply is no
  longer the suspect; a power flag of 0x0 through the first hour after charging would confirm it.
- By the records it was on for about 1 h 50 min today: 08:19 to about 09:35 with short drives, and about 11:38 to 12:10 standing. What it had given
  before that, since its last charge, is not in the records.
- **Nothing warned of it:** no part of the robot measures the packs, and the flag came only seconds before the end. Proposal for chat, without
  soldering: packs charged before each floor session, front pack by the meter at the start and in every break, stop at a voltage chat sets.
At the next start, first: the power flag, the memory card's file system, and whether the settings and records are whole; then today's records to the PC.

## The next start (30 Dec, 14:34)

- **Power 0x0** right after the start, 36.5 °C. The hour that has to confirm it has only begun.
- **Memory card: no harm found.** The file system is marked clean, no card or file system error in the start log. The program's checkout is unchanged.
- **Records whole:** all 30,416 entries of settings and records can be read, none broken off. Today's are on the PC, private.
- After a power loss the Pi's clock starts where it stopped (12:05) until it has the time from the network; the program noted the jump (+8894 s) itself.
- **Packs (Addition 3): not metered this time.** The charger showed green for both, so they are full; Scott had plugged them in before measuring and does
  not want to take everything down for it. So chat's 38 V is met by the charger's word, not by a reading: Scott's decision, 30 Dec. Next time the meter
  comes before the plug. The Pi has been running on the front pack since about 14:33.

**The settings, from Additions 4 and 5:** the five positions as in `positions.json` (a test compares the two files), overhang 2 cm front and rear.
So **the lower end of "how close" is now 7 cm from the sensors**, that is 5 cm from the tyres, instead of 20; every start still begins at 30.
**All sensors are on their mounts (Scott, 30 Dec), so the rear two are set to guard.** In force from the next restart. The page then says "The middle
behind the robot is NOT covered: no sensor looks straight there."
Tested on the PC with the whole suite; one Task 18 test failed under the full load, the known unsteady one, and passed three times out of three alone.

## Part B step 1, the box in front, robot standing (30 Dec, 14:50 to 15:18)

**The front is covered over the robot's whole width, at 60 and at 35 cm. A box that a tyre would only just touch is seen on both sides, all the time.**
Box 18 inches (46 cm) wide, square to the robot; the robot is about 49 cm over the tyres. Distances by Scott's tape, straight ahead of the tyres.

| Box | Overlap with the tyre | Front left | Front centre | Front right |
|---|---|---|---|---|
| middle, 60 cm | both | 57 cm | 57 | 57 |
| 12 in left, 60 cm | left | 59 | 59 | 65 |
| 16 in left, 60 cm | left | 61 | 62 | not seen |
| 18 in left, 60 cm | left, outer 1.5 cm | **64, always** | 67, not always | (the table leg, 70) |
| 18 in left, 35 cm | left, outer 1.5 cm | **41, always** | not seen | not seen |
| 18 in right, 35 cm | right, outer 1.5 cm | not seen | not seen | **40, always** |
| 18 in right, 60 cm | right, outer 1.5 cm | not seen | 70 | **63, always** |

How far beyond the tyres they see was not measured: the room ended at 18 inches.

**1. The reading is the slanted way, not the gap.** 41 for 35 and 64 for 60 fit a triangle with 21 cm sideways (the right: 40 for 35 fits 19). With a box
in front of one tyre only, a reading of 30 is then a gap of about 21 cm, 25 is 14, and **at 21 the tyre touches the box.** It fits this morning's
stops at 20 and 23 cm with the setting at 30. **So the new lower end, 7 cm, is not safe for a box in front of one tyre, and neither is 20.** The overhang
is right; what is missing is the way sideways. Proposal: lower end 30 cm until chat decides; or a lower end per sensor, worked out from its place.
Until then nothing is run below 30, Part C step 5 included.

**2. The Pi's Wi-Fi makes false short readings.** With the fleet page open in a browser: somewhere in every third to seventh line, often with the
same value at both sensors of a trigger pair, and **two lines running does happen.** Replayed through the stop rule for up to 0.3 (2 of 5 lines), about
every 7 seconds something false counted as nearer than 40 cm. With no page open: almost none (this morning's quiet minute, 14:36, 14:43).
- Not the transmitter: switched off, it went on.
- Extra Wi-Fi traffic to the Pi, twice: 0.74 to 0.80 false readings a line instead of 0.13 to 0.23. The processor alone at full load: 0.17 to 0.21.
- This morning's drives had them too, page open, two sensors; none happened to add up to a stop.
- First idea: the echo line dips for an instant, and the board's program took the first fall for the end of the echo.

**That idea was wrong, or not the whole of it.** `sonar6 v2` takes a fall back when the line rises again within 0.1 ms. It is on the board since 15:31, all five
sensors answer, and it changes nothing: 0.66 to 0.81 false readings a line under traffic, as before. It does no harm and stays. So the sensors
themselves seem to end their echo early, probably because their supply (the Pi's 5 V, through the board's 3.3 V) is disturbed. Not proven.
The Wi-Fi's power saving is not it either: off 0.74 and 0.84, on 0.82 under traffic. It is on again, as before.

**For chat to decide, one or both, neither needs soldering:**
- **The stop rule up to 0.3: 3 of 5 lines instead of 2 of 5.** Replayed over 263 s of this afternoon with the page open, nothing nearer than 57 cm:
  2 of 5 stopped for nothing 25 times, 3 of 5 once, 4 of 6 (the rule above 0.3) never. Cost: one line more, 0.1 s, 1.2 cm at 0.2 and 1.7 cm at 0.3.
  Code proposes this one. Nothing is changed yet: it is a safety limit.
- **The sensor board on a supply of its own:** a power bank on its USB, the 5 V wire to the Pi taken out, ground and the two data wires left. The wiring
  note allows it. It would also show whether the supply is the way in.
- Driving with no fleet page open helps, but the page is where Scott opens the way and sees the setting.

**3. The knob for "how close" is the left one, VRA** (channel 9): one end 7 cm, fully clockwise 40.

## The same behind the robot (30 Dec, 15:57 to 16:08)

**At 60 cm the rear is covered over the whole width. At 35 cm the left rear tyre is not: rear left no longer sees a box in front of it.**

| Box, moved from centred | Overlap with the tyre | Rear left | Rear right |
|---|---|---|---|
| centred, 60 cm | both | 56 cm (the box leaned) | 56 |
| centred, 35 cm | both | **36, always** | **36, always** |
| 12 in left, 35 cm | left, all of it | **38, always** | not seen |
| 14 in left, 35 cm | left, all of it | **only now and then** | not seen |
| 18 in left, 35 cm | left, outer 1.5 cm | **not seen** | not seen |
| 18 in left, 60 cm | left, outer 1.5 cm | **64, nearly always** | not seen |
| 18 in right, 60 cm | right, outer 1.5 cm | not seen | **60, always** |
| 18 in right, 35 cm | right, outer 1.5 cm | not seen | **41, always** |

- **Uncovered at 35 cm on the left: from 8 to 13 cm beside the centre line outwards, so the whole left tyre** (at about 15 to 24 cm). A box there is seen at
  60 cm and lost on the way: the robot would slow down for it and then go on. **The rear guard is not to be relied on there.** The program is not
  changed; the page does not say this yet.
- Right does not have it, so rear left is probably turned out less than rear right. Turning it out as far as front left (30 degrees) is the likely
  cure; not done, since this task only measures.
- In the middle a box 46 cm wide leaves no gap. For narrow things (a leg, a pole) the middle was not measured, and no sensor looks straight there.
- Centred, 36 read for 35: the rear sensors are level with the tyres, as Scott saw.
- The page was closed during this. Decisions wanted from chat: turn rear left out or not, and whether the rear guards until then.

## Open: the floor

**Packs by the meter in the break, about 15:28, after 52 minutes on: front 40.5 V, rear 38.5 V.** Not charged, in again at 15:47; the start was clean (power 0x0).

**No move before chat has decided on the false readings and on the lower end of "how close".** Then the rest.

**14:38: this version runs on the Pi** (`2afb5db`, one restart on Scott's yes, enable and handover off). Power 0x0 before and after, all four nodes live,
no garbled or missed line from the sensor board, all five sensors answer at their places. The page shows "how close" 30 cm, lowest 7.

Forty seconds standing: rear left steady at 98 cm but with no echo in about one look of five; the others always saw something. Not a fault by itself: nothing
seen counts as free, and at 17 cm it answered well this morning. The box behind the robot will show whether it matters.

The rear two guard since 14:46 (second restart, on Scott's yes).

Still to do on the floor: Part B steps 2 to 4 and Part C step 5. Each move on Scott's own "ready".
