# Task 3: the fleet core, a serial stand-in, and the first page

Written by chat 2026-12-17 18:05 Phoenix. Read `STATE.md` first, then `handoff/task02_from_code.md`, then the
contract (`..\CNC-fusion-bridge\projects\hoverboard-node\NODE-INTERFACE.md`), all of it this time. The contract
and the node repo are read-only, with one exception named under "Pictures".

Stack (Scott agreed, 17 Dec): our own small Python core; NiceGUI for the page, **on trial**; the MCP face later,
not in this task. Scott's rule is to reuse what exists: use pyserial, NiceGUI and pytest as they are, and write
only what nothing else provides, which is the part that speaks the node's protocol.

The aim: **nodes found by chip id, shown by position like the machine, with live speed.** Four stand-in nodes
moving on the page, plus the real S3-02 beside them. This is the first goal only: the fleet program watches.
**The fleet program contains no code that can send a motion command or `k`.**

## Part A: the core (develop and test on the PC)
Package `hovernode_fleet/`, Python 3.13 on the Pi; keep it working on the PC's Python too. pytest for tests.
1. **Transport seam.** One small interface: open, close, lines in, lines out. First implementation: USB serial
   with the opening rule per operating system (Linux: plain open, never write DTR or RTS; Windows: the
   contract's rule). Nothing above the seam may know it is serial; CAN comes later through the same seam.
2. **Finding nodes.** By USB VID:PID `303A:1001` and the port's serial number (the chip id), never by port name.
   Ports that come and go while the program runs are picked up and dropped. A node is keyed by chip id.
3. **Reading.** Discard everything up to the first line end after an open. Parse each line against its full
   pattern: `R`, `L`, `# id`, `# cfg <key>=<value>`, and the boot line. A line that starts like a known line and
   does not match is counted and dropped, never half-used. Lines of other kinds are counted by kind, not
   parsed. Keep per-node counters: lines, dropped, unknown.
4. **Writing: a closed list.** The only lines the core can send in this task: `id`, `cfg get cpr`,
   `cfg get name`, `cfg get machine`, `cfg get position`. One place builds outgoing lines, ends each with one
   LF, and refuses anything not on the list, an empty line above all. Test that refusal.
5. **Node state**, one record per node: identity from `id` (asked at attach and again whenever `boot=` rises);
   `cpr`; mode; from `R`: duty, cap, pos, brake, `flt`, `stop`, `stops`, `rst`, `boot`, `ms`, sim; from `L`:
   target and measured speed, converted to turns/s with `cpr`, in the wire sign and in the machine's sign
   (`fwd_dir`, contract section 3). With no `L` line for 1 s, speed comes from `R` `tps=`. Also: time since the
   last line, and a "restarted" mark when `boot=` rises or `ms=` goes backwards.
   The fault and stop codes shown as the contract's words (tables in section 5).
6. **Secrets.** The node prints its setup password when setup mode starts. Read the firmware source (read-only)
   for the exact form of those lines, and make sure no raw line that carries it is logged, stored or shown.
   The core never sends `cfg export`, `cfg get wifi_pass` or `wifi on` (the closed list already ensures it).
7. **Machine layout.** A node says where it is with its `machine` and `position` settings. A small layout file
   per machine (`machines/skid4.*`) maps position names to a place on the page: LF and RF at the top, LR and RR
   below. Nodes with no machine, or a position the layout does not know, go in an "unplaced" row. No node
   count is built in anywhere.

## Part B: the stand-in
`hovernode_fleet/standin/`: a fake node for development. It is not the firmware and must say so at its top.
- Speaks the lines the core uses, with texts copied from the contract's real examples and Task 2's raw lines:
  boot lines, `R` lines at the contract's rates, `L` lines 50 a second while its wheel turns, `id`, `cfg get`
  for the keys above, `# ? ...` for anything else. An empty line or `x` stops it, as on a node.
- Its wheel moves by itself, from a small script per stand-in (as if a radio drove it, `in=ibus`): forward,
  stop, reverse, a spin on the spot across the four. That gives the page motion without the fleet sending any.
- Options to misbehave: tear a line mid-way, restart (`boot=` up, `ms=` from 0), go silent, start mid-line.
- Two ways to attach: in-process, for tests on any system; and as a pseudo-terminal on Linux, so the real
  program opens it like a port. Stand-ins are listed in a config file with made-up chip ids that cannot be
  mistaken for real ones.
- Tests: the core against stand-ins for every item in A3 to A5, including each misbehaviour.

## Part C: the page (on the Pi)
1. Deploy by `git pull` on the Pi from GitHub into `/home/pi/hovernode-fleet`. A virtual environment there;
   `pip install nicegui`; pin what gets installed in `requirements.txt`. If any package wants to compile from
   source for more than ten minutes on the Pi, stop and report instead.
2. One page, read-only, served on port 8080 on the house network. Started by hand in this task (no service
   yet). Nodes laid out by Part A7, front at the top. Per node: a simple wheel graphic that turns at the
   measured speed and shows which way the machine would move; name, position, last four of the chip id; mode;
   speed and target in turns/s (machine sign); duty; brake; fault and last stop in words; and a clear mark when
   the node is stale (no line for 3 s), restarted, or simulated (`sim=1` or a stand-in). The page updates about
   ten times a second.
   Not eye candy: Scott wants it for learning and diagnosis while he drives. Plain, readable from across a
   bench, usable on a phone.
3. Run it with four stand-ins as `skid4` and the real S3-02 (it has no machine set, so it sits in "unplaced",
   idle). Chime and ask Scott to confirm in words that the battery is still unplugged before the program first
   opens S3-02's port.
4. **Measure, because NiceGUI is on trial on a 1 GB Pi 3B:** install time and size; the program's memory after
   10 minutes with one browser open; CPU use with four stand-ins moving; whether the page keeps up (visible
   lag, missed updates); `vcgencmd get_throttled` at start and end. Give the numbers; chat decides.
5. Chime when the page is up and give Scott the address to open. Wait for his word on what he sees.

## Part D: the wider port sample (S3-02, battery out)
With the fleet program stopped: 50 plain opens and closes, 1 s apart, then 5 times open, kill the process
without a close (`kill -9`), reopen plainly. `boot=` and `ms=` before and after each. Pass = no restart.

## Part E: the real radio on a simulated wheel (only if Scott is at the bench and says yes)
This is the first goal in small: the page watching a node that the FlySky drives. Battery out; the simulated
wheel keeps the real speed output at 0 in any case.
1. With the fleet program stopped, a bench script (`tools/`, not part of the package) sends S3-02: `sim on`,
   then `cfg set mode ibus`. Nothing is saved. These are not motion commands. Start the fleet program.
2. Chime. Ask Scott, one step at a time: transmitter on; enable switch on (switch 1, left outer, DOWN is on);
   stick at neutral, then forward, back, and steer. The page should follow. The receiver is powered from the
   breadboard's USB 5 V, which now comes from the Pi: read `get_throttled` again here.
3. Note what the page shows when he switches enable off, and when he switches the transmitter off (the node
   stops after 3 s of frozen frames; `stop=` should say why).
4. Afterwards, fleet program stopped: `cfg set mode serial`, `sim off`, then `s` to confirm serial mode, loop
   off, duty 0, sim 0. Nothing saved.
If Scott is not there or says no, skip E and say so.

## Pictures
Take a screenshot of the page with the stand-ins moving, and one from Part E if it ran. Save them in the node
project's shared media folder, `..\CNC-fusion-bridge\projects\hoverboard-node\media-pending\`, named
`<date>_<time>_fleet-<what>.png`. Adding files there is the one thing this project may do in the node repo's
folder; it is outside Git. Nothing else there is touched.

## Not in this task
No configuring of nodes from the page. No MCP. No service or autostart. No fixed address for the Pi (Scott:
stay on DHCP for now). No motion from the fleet side.

## Report: `handoff/task03_from_code.md`, short summary to Scott
- What was built, in a few lines, and how to start it.
- Test results. The Part C4 numbers. The Part D table in one line if all passed.
- What Scott said he saw. Part E: done or skipped, and what the page showed at enable off and transmitter off.
- Anything in the contract that the core needed and could not get, as candidates for `requests-to-node/`
  (list them; chat writes the requests).
- What you would question here.
Commit `requests-to-node/001-port-opening-rule-on-linux.md` (chat wrote it) with this task. Update `STATE.md`
(next task 4). Commit and push.
