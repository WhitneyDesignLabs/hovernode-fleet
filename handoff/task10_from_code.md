# Task 10 from Code: the fleet speaks interface 7, warns of a dead encoder, records a drive, and ends a Start after 30 s

26 Dec 2026. All four parts are built and tested **against stand-ins and recorded lines only. No real chip has been read
with this code**: that is Task 11.

**How the service was left:** restarted 26 Dec 15:30:36 after Scott's "No, nothing" to "is anything with a battery plugged
into the Pi?", commit `4e6d5c5`, **WITHOUT `--drive`**, nothing on the Pi's USB. The Pi itself was not restarted. One small
page change came after that restart (recordings are listed even when no node is attached); see "Left open".

**Tests:** PC 505 passed, 2 skipped (Linux-only). Pi 507 passed, 0 skipped (in parts; 22 of them not again after the last test-only edit), from a copy in a test folder, service
untouched, folder removed (the first run there failed 7 recorder tests: `/tmp` on the Pi has under 1 GB, and the recorder
rightly refused; the tests now bring their own free space). The page was looked at in a browser with four stand-ins.

## Part A: interface 7
- **Speaks 5 and 7.** 5 because S3-02 (the spare) is on v2.12b. **Not 6:** it was on the four chips only for the morning
  of 26 Dec, and no chip in Scott's hands has it now. A node with 6 or 8 is shown as "not supported", as before.
- **`cap=`** is shown as "limit in force 13, saved 30". A change of it is no event and no mark.
- **Codes 20 to 23** in words. 20 and 21 are told as stops that do not latch, with no fault.
- **Code 22, a hang, has a mark of its own**, red, on the card and in `fleet_status`, saying how long after we opened the
  port it came, and "tell the node side". It stays until the operator clears it. It is found four ways: `stop=22`, the
  `# HANG` line, `# STOP LOGGED`, and the stop list after a restart. Old code 22 entries (Task 103's bench tests are in the
  chips) are shown in the list but raise no mark.
- **`stops` is a plain read** (checked in the source: it is answered before anything that can refuse, stop or change the
  drive, does not feed the watchdog, and only prints). It is on the closed read list. We ask only a version 7 node, only
  with the wheel at rest and no brain drive, at attach and after each stop. The last 16 are on the card and in
  `node_events`. A list that comes incomplete is thrown away and asked for again, three times at most.
- Every new line is matched against its full pattern; a misfit is counted, not guessed. Lines of version 6 without `part=`
  count as misfits.
- Eight more plain settings reads for version 7 (`cap kp ki kv d0 sgp sgv sgd`), for the recording's header.

## Part B: the dead-encoder cross-check
Numbers in `config/deadwheel.json`, each with its reason beside it. A bad file does not switch the warning off: the
program says so in its log and uses the same numbers built in.

| Number | Value | Why |
|---|---|---|
| Push that counts as "pushed" | 5 % | About three times `d0` (1.3 to 1.6 %). Healthy wheels not yet started stood at up to 2.0 % |
| Time | 3.0 s | Longest real hold of a healthy wheel that was then freed: 2.05 s (LF by hand, 26 Dec). It adds up over short pushes and starts again when the wheel shows counts |
| "No counts" | under 4 counts of travel (4 degrees) | Not `tps` = 0 as the directive says: a sensor on a slot edge flickers by a count or two, and `tps` then reads 0.01 on a dead wheel |
| Others turning | 2 wheels at 0.05 turns/s | the directive; the node's own stall-guard speed |
| Clears by itself | after 33 counts (a tenth of a turn) | a knock must not clear it. A chip restart does not clear it |

**Added: it also fires when the wheel's own node gives up** (stop code 5 or 20) after at least 0.5 s of push without
counts. Needed: a dead wheel's push winds up to the stall guard and is then 0. The real LF at 0.57 turns/s gave up after
2.95 s, so at that speed and faster **3 s alone would never fire**. The text then says "until its own node gave up (stop
code 5)" in place of "for 3 s"; the rest is the directive's wording.

At a mark: red banner on the machine, red card, an event, the same words in `fleet_status`. Every brain drive on that
machine stops (`x`, as for STOP) and Start is refused until the mark is gone; clearing starts nothing. A wheel the radio
drives is sent nothing. The mark lives in the program: restarting the service loses it.

Tests: straight run with a dead wheel, fast and slow (fires); pivot with a wheel stalled 0.5, 1.0, 1.8 and 2.5 s (silent);
lifted with a drum missing (fires); the real LF lines of 26 Dec, held by hand (silent).

## Part C: recording a drive
- Record / Stop on the page per machine. Files in `/home/pi/fleet-data/recordings/`, `skid4_<date>_<time>.jsonl`.
- One JSON object per line: the header (machine, commit, nodes, firmware, settings), every whole `R` and `C` line as it
  came, events, and an end line with a summary. `m` is the Pi's monotonic clock, `w` its wall clock, at arrival.
- The page lists them with length and size and has a download link. The MCP tool **`recordings`** lists them or sums one up
  (duration, top speed per wheel, stops, dead-encoder marks). It appears after the Claude app is restarted.
- **An hour is about 15 MB** (measured on the Pi: four stand-ins, 40 s, no line lost, no measurable extra load; the real
  robot's lines of 26 Dec work out at 12 to 18 MB, about 6 MB standing still).
- **A recording stops by itself after 2 hours, or at 100 MB**, and is not started with under 1 GB free (108 GB free now).
- The links only queue a line; a separate thread writes. Lines that do not fit are counted and shown. The file goes to the
  card every 5 s, so pulled power costs about that much; a cut-off file is still listed and read.

**What a replay would need that is not in it** (replay not built):
1. The target at a fine enough rate. `R` gives `vt=` twice a second; the `L` lines (50 a second) are not recorded, as the
   directive asked for `R` and `C`. The sticks (`C`) are also twice a second.
2. How the target changed between samples: the node's ramp settings (speed-up and slow-down) are not read, so they are not in
   the header.
3. What the ground did: load, slope, slip, start position and heading. Replayed speeds are not a replayed path.
4. A decision on carried wheels, which still latch in serial mode (the node side asks to be asked first).

## Part D
- **30 s per Start**, in `config/drive.json` (`start_limit_s`, 1 to 300; left out means 30, never "no limit"). The panel
  counts down. At the limit the program stops as for STOP: seen on the page with a stand-in.
- Request 008 and chat's STATE sections are committed.

## Part E: the Pi's power flag
**One dip, 24 Dec 15:48:29 to 15:48:36, seven seconds.** It is the only one since the Pi started on 21 Dec 13:58.
- No chip was attached: the last two came off at 11:56 that day. No USB event, no log-in, no change in processor load.
- So it was not the chips being unplugged and not the Pi's own work. That leaves the supply, its cable, the mains, or
  something drawing power from a port without showing up on USB. **The logs cannot say which.**
- The flag read 0x50000 at the start and the end: it stays until a power cycle. Not under-voltage now. Not cleared.

## `reply-006-update-2026-12-23.md`
**Changes no fleet rule.** It says a v1D board that passed its own power-up check may be powered in any order, but the robot
keeps the old rule until all four are checked, and reply 008 says boards 2 to 4 never had the formal checks.

## To question
1. **3 s alone misses the fast case** (Part B). I added the node's own stop as a second trigger. Chat should confirm it.
2. **The warning can come after the robot has stopped.** An idle node sends `R` every 2 s, so its give-up can be heard late.
3. **A wheel that is really stuck gets the same mark** as one without an encoder. Meant so: neither is safe to reach near.
4. **With two dead or stuck wheels**, the other two still turn, so both are marked. With three, nothing fires.
5. **Record `L` lines too?** It would serve replay and cost several times the size.
6. **A recording holds only nodes that have told us their machine.** One attached in the middle joins at its `id`.
7. **Anyone on the home network** can start a recording, clear a mark or download a file: there is no log-in on the page.
8. **Request 005 still stands** (a node's own echoed reply can be read as a speed). Handover switch off, as the rules say.

## Left open
- The page change made after the restart needs one more service restart. Without it, recordings are listed on the page only
  after a node of that machine has been seen; the MCP tool lists them always.
- Still owed before the brain drives on the ground: the four "radio wins" stops on a real wheel.
- Task 11 should look at: the first real `id` with version 7, the stop lists read whole, no `stop=22` at the port open.
