# Task 5: the second half of the first goal. Configure from the page, a record of events, run as a service

Written by chat 2026-12-19 07:10 Phoenix. Read `STATE.md` and `handoff/task04_from_code.md` first.

The first goal is "watch and configure the nodes while the FlySky drives them". Watching works. This task adds
the configuring, makes the page keep a record of what happened, and makes the program start by itself.
Parts A to C are desk work and need Scott only for one yes. Part D needs him at the bench and is optional: he
has other work today, so finish A to C, chime, and do D only if he says he has time. **Battery out throughout.
The fleet program still cannot send a motion command or `k`.**

## Part A: the page keeps a record
1. **Last stop with its age:** "enable switch or channel off, 12 min ago", so an old event cannot read like a
   current state.
2. **The node's last `#` line**, as plain text on the card, after the password filter. Lines the core already
   parses (`# id`, `# cfg ...`) are not shown there.
3. **An event list per node**, newest first, the last 50 kept in memory and every one appended to a log file on
   the Pi: attached, detached, restarted (with `rst=`), stop (code in words), fault raised or cleared, mode
   changed, brake on or off, a dropped line, sim on or off, and every line the fleet sent with the node's
   reply. Times from the Pi's clock.
4. The number of browsers connected, on the page footer and in the stats log.

## Part B: configure
The closed list grows by exactly these, and nothing else:
`identify`; `cfg set name <text>`; `cfg set machine <text>`; `cfg set position <text>`; `cfg save`.
- Check the text before sending, by the contract's rules: name 1 to 24 characters, machine and position 0 to
  16, printable ASCII, no quote or backslash; an empty text is sent as `""`. A text that fails is refused on
  the page and never sent.
- On each card: an Identify button (the node's LED flashes white for 10 s), and an edit for name, machine and
  position. After a set, read the value back with `cfg get` and show what the node now holds; show a refusal
  in the node's own words.
- **Save is a separate button with a confirm step**, because it writes the node's flash. The page says plainly
  when a node has changes that are in use but not saved. The node refuses a save while its wheel is driven;
  show that refusal.
- A node whose machine and position change moves to its new place on the page without a restart of the
  program.
- A start option `--read-only` turns all of Part B off (buttons hidden, list back to the five reads).
- The stand-in learns the same commands, with the contract's reply texts, including the refusals.
- Tests for every new line, every refusal, and that nothing else can be sent.
On S3-02 in this part: use Identify, and set its name to `bench-test` and back to `node`. **Do not send
`cfg save` to S3-02**: it is the node session's chip and its saved file stays at save #6. Exercise save on the
stand-ins only.

## Part C: a service
1. A systemd unit on the Pi, `hovernode-fleet.service`: starts at boot, real nodes only, page on 8080, the
   stats log and the event log under `/home/pi/fleet-data/`, restarts if it fails. The unit file lives in the
   repo with a two-line install note. The stand-ins get a second unit that is **not** enabled, for demos.
2. Chime and ask Scott for a yes before the one restart of the Pi this needs. Before it, note S3-02's `boot=`
   and `ms=`. After it: does the page come back by itself; and what happened to S3-02? If the Pi's USB power
   dropped during the restart the node will show `rst=POWERON boot=1`; if not, `boot=13` and `ms=` running on.
   Either answer is worth knowing: it tells us whether restarting the brain restarts the nodes.
3. `vcgencmd get_throttled` before and after.

## Part D (optional, with Scott): rename a wheel while the radio drives it
The contract says that since v2.8 setting the name, machine or position leaves a radio-driven wheel running,
and marks it "not yet tried on a board". This tries it, and gets the picture missed in Task 3.
1. Service stopped; the Task 3 bench script sends S3-02 `sim on` and `cfg set mode ibus`. Service started.
2. Chime; one step at a time: transmitter on; enable on (switch 1, left outer, DOWN); stick at neutral, then
   held forward at about half.
3. While he holds it: from the page set S3-02's position to `BENCH`, then its name to `bench-test`. Does the
   simulated wheel keep turning, with no stop recorded (`stops=` unchanged)? Take a screenshot with the wheel
   turning, and one of the event list afterwards.
4. Stick to neutral; enable off; transmitter off. Note what the event list shows for each.
5. Service stopped; name back to `node`, position back to empty, `cfg set mode serial`, `sim off`; `s` and `id`
   to confirm it is as it was, nothing saved. Service started again.
Screenshots go to `..\CNC-fusion-bridge\projects\hoverboard-node\media-pending\` as
`<date>_<time>_fleet-<what>.png`, as before.

## Not in this task
No MCP yet (next). No settings beyond name, machine and position. No motion.

## Report: `handoff/task05_from_code.md`, short summary to Scott
What was built; tests; the answer to C2; Part D done or skipped, and if done whether the wheel kept turning;
the exact node replies to `identify`, `cfg set` and the read-back (first real ones on v2.8); anything you would
question. Commit `requests-to-node/004-...` (chat wrote it) with this task. Update `STATE.md` (next task 6).
Commit and push.
