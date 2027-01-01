# hovernode-fleet: where we are (read this first)

Last updated: 2026-12-27 Phoenix, by Code (Task 12 done: bounded moves, wheels up). Whoever finishes a task updates
this page in the same commit. Keep it to one page.

## What this is
The program upstream of Scott's HoverNode wheel nodes (the "mother brain"). It knows every node and the
machine's layout, shows them on one page, configures them, and later drives them. First machine: `skid4`, a
four-wheel skid-steer yard robot driven directly by a FlySky radio.

## The boundary with the node project
- The contract is one file in the node repo: `CNC-fusion-bridge/projects/hoverboard-node/NODE-INTERFACE.md`
  (the robot: version 7, firmware v2.14a-t104; the spare S3-02: version 5, v2.12b). Read-only for this project.
  This program speaks 5 and 7.
- This project never edits node firmware or that file. What we need from a node goes in
  `requests-to-node/NNN-<topic>.md` (what, why, what we do meanwhile). Scott carries it to the node session.
- Origin of this project: `docs/handoff-brief-2026-12-17.md`.

## How work moves
1. Scott tells chat the goal. Chat writes `handoff/taskNN_to_code.md`.
2. Scott tells Code "run task NN".
3. Code writes `handoff/taskNN_from_code.md` and commits. Chat reads it from disk.
Next task number: **13** (Task 12 is done; the four radio-wins tests of Task 9 have passed on four wheels). One active task at a time.

## Standing rules for Code (in every directive)
- A chime from the PC whenever it starts waiting on Scott, with one line saying what it waits for. No timed waits.
- One instruction per message when he has to move something.
- Stop and ask before anything physical or hard to undo (Scott's Opengates Constitution: safety of people,
  animals and property comes before the task).
- Never edit the node repo. Never send a motion command (`v p pos wig rev stopcmp brakerev brakep`) or `k` to a
  node unless the directive says so in words.
- The node's setup Wi-Fi password never reaches a log, a report, Git or chat (`cfg export`, `cfg get wifi_pass`
  and the setup-mode start lines print it).
- No secrets in this repo: no passwords, no private keys, no Wi-Fi details. It is public.
- Pictures go to the node project's `media-pending/` folder (one video for both projects), never into Git.

## Decisions made (Scott, 17 Dec)
- Brain: Raspberry Pi 3B. Link: USB serial, one port per node, found by USB serial number (the chip id), never by
  port name. CAN later, carrying the same logical messages: keep the transport behind one seam.
- No cap on node count. Test with four.
- First goal: watch and configure nodes while the FlySky drives them. The brain drives wheels on the bench only,
  until Scott says otherwise.
- Faces, in order: one web page with all nodes laid out like the machine (front at top, a moving-wheel graphic
  per node); an MCP server for chat; autonomy much later.
- Code runs on the workstation and reaches the Pi over SSH. Code is not installed on the Pi.
- Repo public from the start.

## Hardware
| Thing | State |
|---|---|
| Pi 3B (`fleet-brain`) | Up. `ssh fleet-brain` (user `pi`, key only, in `dialout`). **On the robot since 26 Dec. Left shut down on 27 Dec 10:20, last run from the small power bank, which gives under-voltage: use the wall supply until the converter from the rear pack is in. `fleet-brain.local`: Wi-Fi 192.168.1.15 (preferred) and Ethernet 192.168.1.14, both by DHCP.** Pi OS Lite 64-bit 2026-12-16 (trixie), Python 3.13.5. Repo cloned at `/home/pi/hovernode-fleet` with a `.venv` (pinned `requirements.txt`, 126 MB); deploy by `git pull`, then `sudo systemctl restart hovernode-fleet`. **`hovernode-fleet.service` enabled** (real nodes, page on 8080, logs and event log in `/home/pi/fleet-data/`; `deploy/README.md`); stand-ins unit installed, not enabled. Power 0x0 in Tasks 1 to 4 and all of Task 5 except one USB over-current on 20 Dec 17:08 (0x50000 until a power cycle); Scott has seen brownouts before: read it at the start and end of every task. USB ports by wheel (Scott's layout): LF `1-1.2`, LR `1-1.3`, RF `1-1.4`, RR `1-1.5` |
| S3-02 (chip id ends EF:FC) | Breadboard, real motor, battery out. **Off the Pi since Task 5** (on its USB in Tasks 2 to 4; now v2.12b-t91, unlock=1, per the node side). In Task 4 it was at boot=13 (no restart in Tasks 3 and 4; 37.4 h since its last restart on 19 Dec), `side=left`, serial mode, sim off, loop off, settings untouched (nothing saved); last stop 13 (settings changed), 2 stops since boot. FlySky receiver wired to it |
| S3-01 LF, S3-03 RF, S3-04 LR, S3-05 RR | On the robot on v1D boards, each with its own buck, v2.14a-t104 (interface 7), mode ibus, locked, `speed_max 2`, `ibus_auto` 6 since 27 Dec (saved by Scott). All four on the Pi since 26 Dec (Task 11). Cables: LF orange, LR rose, RR pink, RF the long one. The black cable carried no data on 26 Dec: set aside to be tested, not thrown away |

## Stack
Chosen 17 Dec: our own Python core (`hovernode_fleet/`, pyserial), NiceGUI page (trial passed in Task 3: 134 s
install, 75 MB, 18 % of one core with five nodes). Stand-ins in `hovernode_fleet/standin/`.
MCP face (Task 6): `faces/fleet_mcp.py`, stdio server `hovernode-fleet` on Scott's PC (C:\Python314, mcp 2.3),
reading JSON routes `/api/fleet/*` on the service (`hovernode_fleet/api.py`). Tools: fleet_status, node_events,
transmitter, pi_health, usb_ports, recordings (Task 10), identify (gone with --read-only), and since Task 12 move_straight, move_pivot, move_stop, move_status: bounded, refused
unless the service runs with `--drive` and Scott's switch on the page is on. No tool takes a raw line, a duty or one wheel.
Register with `tools/REGISTER-FLEET-MCP.bat`, app fully quit.
Start: `.venv/bin/python -m hovernode_fleet [--standins config/standins.json] [--read-only] [--event-log FILE]`,
page on port 8080. On the Pi it runs as `hovernode-fleet.service`.

## Order of work
1. ~~Task 1: this repo on GitHub; Pi 3B provisioned and reachable by SSH.~~ Done 17 Dec (`handoff/task01_from_code.md`).
2. ~~Task 2: S3-02 on the Pi, battery out: prove the DTR/RTS port-opening rule on Linux and one `id` exchange.~~
   Done 17 Dec (`handoff/task02_from_code.md`). **On Linux the contract's rule resets the chip at every open (12 of
   12); a plain open leaves it alone (4 of 4).** `id` exchange passed.
3. ~~Task 3: stack, core, stand-in, first page; wider port sample; FlySky driving S3-02's simulated wheel.~~
   Done 17 Dec (`handoff/task03_from_code.md`). Page up on the Pi with four stand-ins as `skid4` plus S3-02;
   Scott likes it. Port sample: no restart in 50 plain opens and 5 kill-and-reopen rounds. Six candidates for
   `requests-to-node/` listed in the report (radio link not visible in `R` is the main one).
4. ~~Task 4: soak on the Pi.~~ Done 19 Dec (`handoff/task04_from_code.md`). 24 h 35 min, nothing stopped or
   reconnected. Memory flat at 79.8 MB for the last 16.5 h (three early steps, one the browser connecting).
   Stand-in timetable counted exactly (147 tears, 24 restarts). S3-02 never restarted (boot 13); one torn `R`
   line in 44,253; its `ms` runs 50 ppm slow against the Pi. Power 0x0 at all 1,474 readings, 45.1 C at most.
   A browser on the PC stayed connected to the page from 07:25. Correction: S3-02 has `side=left`, so Task 3's
   candidate 4 is dropped.
5. ~~Task 5: interface version 5, configure, service, the four skid4 chips.~~ Done 21 Dec
   (`handoff/task05_from_code.md`). Core, stand-in and page at version 5 (232 tests); configure (Identify, name,
   machine, position, Save with confirm; `--read-only`); service enabled on the Pi. All four chips match and were
   confirmed by Identify. **Restarting the Pi power-cycles chips powered from its USB** (`boot=1 rst=POWERON`
   after). Part F done on LF and RR (forward, turn, spin), restored, nothing saved. Open: the chip's own output is
   echoed back to it on the first open after a plug (report, "Open problem").
6. Next: chosen by chat from the Task 5 report.

## Notes from reading the contract (chat, 17 Dec)
- In the first goal the fleet sends no motion commands and no `k`. It listens, and sends only `id`, `cfg` reads
  and the six "no effect" settings.
- Live speed without polling: while a loop runs the node sends `L` lines 50 times a second (target and measured,
  counts/s) and `R` lines. All were whole in the node's bench logs; polled `s` and `input` lines tear.
- Parse every line against its full pattern; discard misfits. Never send an empty line (it is a stop).
- A restart does not drop the USB port: watch `boot=` and `ms=` on `R` lines.

## Task 1 read, Task 2 written (chat, 17 Dec 17:15)
- Task 1 accepted: repo public, `fleet-brain` up on Debian 13 (trixie), Python 3.13, 904 MiB, key-only SSH.
- Time zone stays America/Phoenix so the Pi's logs line up with the PC's.
- Open with Scott: a fixed address for the Pi instead of DHCP (192.168.1.14 was used by another device before).
- Power: read `vcgencmd get_throttled` at the start and end of every task that uses the Pi.
- Task 2 directive: `handoff/task02_to_code.md`. Bench, battery out, no motion: the port-opening rule on Linux
  and the first `id` exchange, on S3-02.

## Task 2 read (chat, 17 Dec 17:50)
- Accepted. Linux rule for the transport: plain open, never write DTR or RTS, discard the partial first line,
  watch `boot=`. Windows keeps the contract's rule. Sample is small (4 plain opens): widen it in a later task,
  including a reopen after a kill.
- `requests-to-node/001-port-opening-rule-on-linux.md` written (uncommitted; commit with the next task). Scott
  carries it to the node session.
- Stack proposed to Scott, waiting for his yes: our own small Python core (ports by chip id, strict line
  parsing, one record per node), NiceGUI for the page on trial (fall back to a plain page on the same web
  server if it is heavy on the 3B), the official MCP Python kit for the MCP face later. Looked at and not
  used: ROS 2 (needs Ubuntu or Docker, 1 GB is tight, still needs our driver), Node-RED (logic in flows,
  memory trouble on a Pi 3), Serial Studio (one device, watch only), ready-made serial MCP servers (raw port
  access: a door into a node).

## Stack agreed, Task 3 written (chat, 17 Dec 18:05)
- Scott agreed the stack on chat's recommendation: Python core, NiceGUI page on trial, MCP face later.
- Address: the Pi stays on DHCP (Scott). Both labs use 192.168.1.x, so a fixed address could clash if the Pi
  ever moved to Prescott; he expects this robot and its Pi to stay in Arkansas. Revisit if the address moves or
  when the Arkansas network is rebuilt.
- Task 3 directive: `handoff/task03_to_code.md`. Core, stand-in, first page; wider port sample; the real radio
  driving S3-02's simulated wheel if Scott is at the bench.

## Task 3 read, Task 4 written (chat, 17 Dec 19:45)
- Task 3 accepted. **NiceGUI stays:** 75 MB and flat over 10 minutes, 18 % of one core with five nodes, 10
  updates a second, installed in 2 minutes with nothing compiled. Scott on the page: "It looks great."
- Plain open on Linux now 59 for 59 without a restart (Task 2: 4, Task 3: 50 plus 5 after `kill -9`).
- First goal shown in small: the real FlySky drove S3-02's simulated wheel and the page followed. Gap: a
  transmitter switched off with the wheel still leaves no trace on the page.
- Requests written, for Scott to carry to the node session with 001: `002-radio-link-state-in-status.md`
  (radio link, enable, armed, phase and target in `R`), `003-output-held-while-port-closed.md` (a question).
- Page changes queued for a later task (from Code's "what I would question"): show how long ago the last stop
  was; show the node's last `#` line on the card; a short per-node event list; profile before many more nodes.
- Task 4 directive: `handoff/task04_to_code.md`. Overnight soak on the Pi, started tonight, read in the morning.

## Task 4 read, Task 5 written (chat, 19 Dec 07:10)
- Task 4 accepted. 24 h 35 min on the Pi: no crash, no reconnect. Memory flat at 79.8 MB for the last 16.5 h
  (three early steps, one of them the browser connecting). Every planned stand-in fault counted exactly
  (147 torn lines, 24 restarts). S3-02: no restart, one torn `R` line in 44,253, `ms` 50 ppm slow. Power 0x0 at
  all 1,474 readings. The page was open in a browser on the PC for the run, so the numbers include one viewer.
- `requests-to-node/004-soak-observations.md` written (for information).
- Task 5 directive: `handoff/task05_to_code.md`. Event record on the page, configure name, machine and position
  (with Identify and Save), run as a service; optional bench part with Scott: rename a wheel while the radio
  drives it.
- After Task 5: the MCP face.

## 20 Dec: node firmware frozen for phase 1; chassis work starts here (chat)
- **Node side update read** (`docs/node-side-update-2026-12-20.md`): firmware **v2.12b-t91 on all five chips**,
  interface **version 5**, treated as frozen for phase 1 (FlySky and USB). CAN and lab Wi-Fi are phase 2.
  Requests 001 to 003 answered (`replies-to-fleet/reply-001-003.md` in the node repo). Receiver is the FS-A8S.
  Circuit boards lost in the post, no date; only S3-02 can turn a wheel.
- **What changed for the fleet program since it was written against v2.8** (all to be done in a rewritten task):
  `R` lines end in `vt= en= arm= ph= rx= rxsame= src=`; a new `C` line in radio mode carries all 14 channels and
  the link word every 500 ms; `id` and `s` end in `unlock=`; stop codes 18 and 19; `ramp_up`/`ramp_down` became
  `ramp_up_s`/`ramp_down_s`; status lines now leave the node whole or not at all. The radio-to-brain handover
  (`ibus_auto`, transmitter channel 6) lets USB `v` drive a node that stays in radio mode, under the radio's
  enable, link and speed-range switch.
- **Task 5 as written is withdrawn** (it targets v2.8). It will be rewritten against version 5. Do not run it.
- Fleet-side meaning given to the transmitter (agreed by Scott with the node side, 19 Dec): rightmost 3-position
  switch = route off / record / play; one knob = playback speed; playing also needs the handover switch on
  brain. Read from the `C` line. Not started.
- **Chassis work belongs to this session** (Scott, 20 Dec). Folder `chassis/`, one numbered folder per machine;
  the first is `chassis/chassis-01-skid4-crate/` (its README is the design record). Waiting on Scott's photos
  and measurements of the crate, a mount, a pack and a wheel.

## 20 Dec 15:10: chassis 01 stands on its wheels; Task 5 rewritten (chat)
- Scott wired the four mounts to the underside of the crate with stainless wire (his words: a scrapyard robot,
  built with what was on hand). Photos in the shared media folder. Measurements and decisions:
  `chassis/chassis-01-skid4-crate/README.md`. No circuit boards yet, so nothing drives.
- New `handoff/task05_to_code.md`: fleet core and page to interface version 5, event record, small configure,
  service, then the four real skid4 chips (bare boards) on the Pi and on the page; optional self-fed radio
  frames to show a driven machine. The 19 Dec version is in `handoff/withdrawn/`.
- Power on the robot (a buck for the Pi) is not needed until boards and packs are on it; the Pi stays on its
  wall supply and Ethernet for this task.

## Task 5 read, Task 6 written (chat, 21 Dec 08:45)
- Task 5 accepted. The fleet program speaks interface 5 (232 tests); the page shows radio link, who commands,
  a transmitter panel named from the nodes' own channel settings, an event record, Identify and guarded
  configure; the service starts at boot. All four skid4 chips checked by `id` and by Scott's eye on Identify.
  Self-fed radio frames on LF and RR showed forward, a right turn and a right spin on the page.
- **Found:** restarting the Pi power-cycles chips that are fed from its USB (`boot=1 rst=POWERON`); to be
  rechecked when nodes have their own supply. One over-current on one Pi port took the Pi's 5 V down for 6 s
  and hung its USB hub: a powered hub or the boards' own supply is a chassis open point now.
- **Open: echo on first open** (Linux sends the node's own text back to it for an instant). Request
  `005-ignore-own-output-as-input.md` written for the node side; Task 6 Part A closes it from our side.
- Cables: only "A" and "the long one" carry data. Scott is buying four.
- Task 6 directive: `handoff/task06_to_code.md`. Echo fix measured over simulated plug-ins, two small page
  items, and the MCP face (reads and Identify only).

## Task 6 done (Code, 21 Dec 09:15)
- Report: `handoff/task06_from_code.md`. 248 tests. Power 0x0 throughout.
- **Part A, echo on first open: not reproduced** over 36 simulated plug-ins (sysfs unbind/bind and
  de-authorize, LF and RR): no `# ?`, no stop, `boot=` unchanged. ECHO is on when the port appears, so the window
  exists; it seems to need a freshly powered chip. Stopped as directed: no udev rule, transport unchanged.
  Real plug-ins wait for the new cables (`tools/task06_replug.py` is ready).
- **Part B:** the switch level and the brake channel are read and used. Each card shows its Pi port in Scott's
  terms (`config/ports.json`) and marks a chip in another wheel's port.
- **Part C:** MCP face built, tested against the stand-ins and the real Pi, and registered with the desktop app
  (21 Dec 09:22, backup kept). Chat sessions in the app now have fleet_status, node_events, transmitter,
  pi_health and identify.

## Task 6 read; four new cables; Task 7 written (chat, 21 Dec 11:50)
- Task 6 accepted: the MCP face works from chat (all five tools called, Identify flashed LF). Echo did not
  reproduce on simulated plug-ins, so no fix was installed.
- Scott's four new cables, labelled both ends: LF black, LR rose, RF orange, RR pink.
- First try with all four: only RF attached. LF went silent while still "attached", RR and LR never attached.
  The echo reproduced on real plug-ins (RF, LF). Chat could not see the Pi's USB from the MCP tools.
- Task 7 directive: `handoff/task07_to_code.md`. Look first, fix attach robustness, add a `usb_ports` tool,
  install and measure the echo fix on real plug-ins, prove all four.

## The Pi 3B's USB wedges; Task 8 written (chat, 21 Dec 14:00)
- Code's Task 7 (so far): attach handling fixed (a silent link is dropped after 10 s, a chip seen but not
  attached is shown, permission errors retried), echo fix installed from our side, `usb_ports` tool added.
  266 tests. All four chips live after a restart.
- **The problem:** three times on 21 Dec the Pi's USB went bad after the LF chip dropped off the bus, twice
  with nobody touching it: once Linux stopped hearing the hub, once USB and Ethernet both died, once every
  chip port failed to enumerate for 40 minutes. Evidence: `handoff/task07_usb_problem.md`. It is the Pi 1-3
  `dwc_otg` driver's split-transaction path, a known weakness, not the fleet program.
- Chat's order: (1) `dwc_otg.speed=1`, which removes split transactions altogether, free; (2) find whether the
  dropper is the LF chip, the black cable or the Pi's port 2 (the 20 Dec over-current was on that port too);
  (3) only then spend money: a Pi 4 or 5 is the real cure, a powered hub is not (it does not remove the split
  path). CAN in phase 2 takes the wheels off USB altogether.
- Task 8 directive: `handoff/task08_to_code.md`.

## Task 7 closed, Task 8 done (Code, 21 Dec 18:10)
- Task 7 report: `handoff/task07_from_code.md` (closed as it stands; its replugs became Task 8's).
- **The Pi's USB now runs at full speed: `dwc_otg.speed=1` is in `/boot/firmware/cmdline.txt` and stays.**
  Undo: SD card into the PC, replace `cmdline.txt` on `bootfs` with `cmdline.txt.bak-task08`.
- With it, there was a 3-hour hands-off soak and 20 real replugs (LF black, RR pink). There were no wedges,
  all four chips stayed live, every replugged chip came back, and power stayed 0x0. LF never dropped by
  itself, so Part C (the port swap) was skipped; the chips are in their own ports.
- Cost: Ethernet is about 5.6 Mbit/s each way, down from 94/74. The page, the MCP face and git are fine.
  Wi-Fi on the 3B is not on USB.
- Echo still comes on 7 of 20 replugs and at every Pi start, always a piece of `# BOOT`. Request 005 now
  carries the count.
- Report: `handoff/task08_from_code.md`.


## Task 8 read; the Pi 3B stays as the brain (chat, 21 Dec 18:05)
- Read `handoff/task08_from_code.md` (commit `31aa700`). `dwc_otg.speed=1` stays in: 3 h soak with all four
  chips live at 180 of 180 checks and 0 controller timeouts; 20 real replugs (LF 10, RR 10) with no wedge.
- Cost: Ethernet is about 5.6 Mbit/s each way. Fine for the page, the MCP face and git. Not for a camera
  (the Pi 3B's Wi-Fi is not on the USB bus; or a Pi 4 later).
- To document for other builders: on a Pi 3 or older add `dwc_otg.speed=1` to the boot line; Pi 4 or newer
  recommended. Not yet written into the README.
- Echo: 7 of 20 replugs and every Pi start, with the fleet-side fix in. Request 005 item 1 would catch all of
  them; Code added the counts to 005. Requests 004 and 005 are ready for the node session.
- LF's 11:40 drop was a power loss of about 20 s during the cable change; asked Scott whether that was LF's own
  cable. Why LF dropped first is still not known; watch for a repeat before spending money.
- Same day, outside the task trail (chat with Scott):
  - obstacle sensing: 6 x HC-SR04P ultrasonic ordered (3 front, 3 rear planned), sensor node on a spare ESP32,
    wired to the Pi's serial pins, not USB. No task written yet.
  - battery harness layout drawn (media folder, `2026-12-21_1612_drawing_skid4-battery-harness-layout-v2-with-pi-branch`).
  - the Pi gets its own buck through its micro-USB jack, from battery 1 after the main fuse, with a 3 A fuse.
    The XL7015 node bucks are 0.8 A: too small for the Pi. LM2596 modules ordered; check the chip reads
    LM2596HVS and the input capacitor is 50 V or more before one goes on a pack.
  - Pi 3B case v1 (tray + lid, buck pad on the lid): `chassis/chassis-01-skid4-crate/make_pi3b_case.py`,
    job `ender2pro-fleet-pi3b-case-v1-plate-petg-black.gcode` uploaded to the Ender 2 Pro, not begun by chat.
    Sizes from the published Pi drawing, not measured: first print is a fit check. Script not yet committed.
- Task 9: not written. Waiting for Scott's goal.

## First real wheel on the Pi; two findings to the node side; a power rule (chat, 22 Dec 15:50)
- Outside the task trail, by hand with Scott: breadboard node S3-02 (EFFC, unlocked) on the left-rear wheel,
  crate upside down, plugged into the Pi's LR port (rose cable). The bench LR chip is unplugged. Scott set
  `mode ibus` from the node's own setup page and saved it. The Pi saw the transmitter, the link words and
  every stop with its reason. The fleet program sent nothing.
- Request 006: the wheel kicked for about a second when the chip powered up with the RioRand live (2 of 2).
  Node side's interim reply: `CNC-fusion-bridge/projects/hoverboard-node/replies-to-fleet/reply-006.md`;
  node Task 94 tests the cause (leading reading: an open pull-down on the breadboard).
- Request 007: full stick held for 3 s trips the frozen-radio stop (`ibus_frozen_ms` 3000). For the node side's
  judgement. Requests 004 and 005: read by the node side, not yet answered.
- **POWER RULE, in force now, from reply 006 (bench and robot), until the node side closes it:**
  1. Battery plug OUT before any chip is plugged in, unplugged, reset or flashed, and before the Pi is
     started, restarted or shut down. Batteries go in last and come out first.
  2. With a battery in: wheels off the ground or the robot blocked, nobody on it.
  3. The fleet program, and Code on the fleet side, must not restart the Pi, cut its USB power or reset a
     chip while batteries may be in, without Scott's go. A Pi restart power-cycles every USB-fed chip.
  Every fleet directive from here carries this rule.
- Scott's yes (22 Dec 15:12) for bench-only brain driving, wheel off the ground, by the handover switch.
  Task 9 is not written yet: housekeeping, a mode control and a shut-down button on the page (with the
  battery warning), then brain driving. It waits for node Task 94, which has the bench.
- 22 Dec 17:11: first reading of a real wheel under the transmitter: stick +0.58, range low, target 0.45,
  speed 0.42 turns/s, duty 4.2 %. Reply 007: `ibus_frozen_ms` 0 for FS-A8S machines; set and saved on S3-02;
  the four skid4 chips still carry 3000 (node side's job).
- **Task 9 written (chat, 22 Dec 17:30): `handoff/task09_to_code.md`.** Part A: the brain drives EFFC's wheel
  through the handover switch, limit 0.50 turns/s, bench only. Part B: housekeeping, shut-down button, mode
  control. Before it runs: Scott sets EFFC's handover channel on the node's own page if it is 0.

## Task 9: the brain has driven a real wheel; closed early by Scott (Code, 23 Dec)
- Parts A and B are deployed. On the bench the Pi drove EFFC's wheel through the handover switch (left inner, channel 6,
  down = the Pi) at +0.20 turns/s for 75 s: forward, on speed, stopped by the page's STOP.
- **NOT run: -0.20, +0.50, and the four "radio wins" stops while driving** (handover off, enable off, transmitter off,
  tab closed). They must pass before the brain drives a wheel on the ground or more than one wheel.
- **Scott's next work: building the node PCBs (arrived 23 Dec), to retire the solderless breadboard.** Run the missing
  tests on the first PCB node; its chip must be added to `config/drive.json`.
- The service for a drive session: `sh deploy/drive-session.sh on|off`, battery out first.
  **OFF since 23 Dec 09:52**, battery out.
- S3-02 (EFFC) is on the Pi's LR port, on the left-rear wheel, receiver on it, `ibus_auto` 6.
- For chat: the harness feeds the Pi from battery 1, which cannot fit "batteries in last" (report, "To question" 7).

## Handover from the node side read; the robot drives; the fleet program is two interface versions behind (chat, 26 Dec 14:50)
- Read `CNC-fusion-bridge/projects/hoverboard-node/replies-to-fleet/reply-008-handover-2026-12-26.md` (and
  `reply-006-update-2026-12-23.md` exists; not yet read by chat). The node side is parked.
- skid4 drove laps of the house on 26 Dec under the transmitter: four v1D boards, each with its own buck, chips
  S3-01 LF, S3-03 RF, S3-04 LR, S3-05 RR on **v2.14a-t104, interface 7**, mode ibus, `speed_max 2`, cap 30,
  `ibus_frozen_ms 0`, locked. S3-02 (EFFC) is a spare on v2.12b, unlocked: keep it off the robot.
- **The fleet program speaks interface 5 and does not parse a node that reports another version.** It cannot
  read the robot until it speaks 7 (NODE-INTERFACE section 15).
- The Pi at 14:46: up 120.8 h, no chip attached, fleet program up since 23 Dec 09:52 without `--drive`.
  **Power reads 0x50000 (under-voltage and throttling have occurred since boot)**: new since 23 Dec, cause not
  looked at.
- From the handover, for the fleet to build: the dead-encoder cross-check (one wheel pushed with `tps` 0 while
  the others turn: warn and stop driving); record a drive on the Pi's clock, not `ms=`; replay is the Pi
  commanding speeds, and in serial mode a carried wheel still latches (ask the node side before working round
  it). Rules kept: handover switch off unless request 005's case is covered; wheels up for the first attach of
  the Pi to buck-powered chips (008.2 not measured); tell the node side if `stop=22` is seen on a port open.
- Still owed from Task 9 before the brain drives on the ground: the four "radio wins" stops on a real wheel,
  and a time limit per Start.
- Task 10: not written. Waiting for Scott's goal and order.
- **Task 10 written (chat, 26 Dec 15:05): `handoff/task10_to_code.md`.** No bench: interface 7, the
  dead-encoder cross-check, the recorder, the 30 s limit, and when the Pi's under-voltage happened.
  Then Task 11: first attach to the robot, wheels up. Then Task 12: the radio-wins tests and replay.
- The Pi's supply on the robot: Scott's LM2596 modules read "LM2596S ... -ADJ" (not the HVS part); see chat.

## Task 10 done (Code, 26 Dec): interface 7, wheel check, recorder, 30 s per Start
- Report: `handoff/task10_from_code.md`. Stand-ins only: **no real chip has been read with this code yet** (Task 11).
- Speaks interface 5 and 7. Hang (code 22) has a mark of its own: tell the node side if one is seen.
- Dead-encoder cross-check: `config/deadwheel.json` (5 % push, 3 s, two others turning, or the node's own stall stop). It
  stops and blocks any brain drive on that machine; it sends nothing to a wheel the radio drives.
- Recordings: `/home/pi/fleet-data/recordings/`, about 15 MB an hour, stop by themselves after 2 h. Page and MCP tool
  `recordings` (the tool shows after the Claude app is restarted). Replay is not built; the report says what it lacks.
- One Start of the brain drive ends after 30 s (`config/drive.json`).
- The Pi's power flag 0x50000 is one 7 s dip, 24 Dec 15:48:29, with no chip attached; cause not provable from the logs.
- Service running `4945a0c` without `--drive` since 26 Dec 15:39:02, restarted after Scott's "still nothing" plugged in.
- Task 10 read (26 Dec 15:50): interface 5 and 7, dead-encoder check (3 s, or the node's own give-up),
  recorder (about 15 MB an hour), 30 s per Start. 505 tests. The Pi's under-voltage was one 7 s dip on 24 Dec
  with nothing attached: supply, cable or mains. Chat agrees with the added give-up trigger.
- The Pi's supply on the robot: an Anker power bank for now (decided 26 Dec). The LM2596 modules are the
  plain 40 V part and are not used on a 42 V pack.
- **Task 11 written (chat, 26 Dec 16:00): `handoff/task11_to_code.md`.** The Pi moves to the robot, first
  attach wheels up, record a drive, what a Pi restart does to a powered robot, then Wi-Fi.

## Task 11 done (Code, 26 Dec 17:35)
- `handoff/task11_from_code.md`. No wheel moved unasked. Four wheels driven by radio and recorded: 5:22, no line lost.
- **Batteries in, enable off, wheels up: chip replugs, a service restart and a Pi restart left all four chips running and the
  wheels still.** Not tested with enable on. The power rule stands until chat and Scott change it.
- **The robot's boards power the Pi backwards through USB**, badly (under-voltage). Pulling the Pi's supply does not switch it
  off while batteries are in. Open for the node side before driving with the Pi on board.
- Echo (request 005) now also seen on running chips. After a replug a chip sends its stored lines, up to 27 s old.
- The Pi does not notice a pulled Ethernet cable; it now prefers Wi-Fi (`deploy/README.md`).
- Scott still to do: run `tools/REGISTER-FLEET-MCP.bat` with the Claude app fully quit, so its fleet tool uses the name.

## Task 11 read; three things open before the Pi rides and the robot drives (chat, 26 Dec 17:45)
- Read `handoff/task11_from_code.md` (commit `9c83df7`). No wheel moved unasked. Four real version 7 chips read
  correctly; a 5:22 four-wheel recording with 0 lines lost; chips ran through USB unplugs, a service restart and
  a Pi restart with batteries in and enable off; Wi-Fi works and `fleet-brain.local` is the address to use.
- Open: (1) the boards back-feed the Pi through USB with batteries in: request 009 to the node side;
  (2) the Pi's supply on the robot: the Anker power bank gave under-voltage on two cables, so the Pi is on its
  wall supply; a 36/48 V to 5 V 3 A converter rated 60 V or more is the plan; (3) echo reaches running chips:
  request 005 stands, handover switch off.
- The power rule is unchanged: batteries out first. The two restarts were tried once each, never with enable on.
- Fleet-side fixes for the next task: mark lines that arrive old by `ms=` (page, recorder, dead-encoder rule);
  keep automatic brake events from crowding the 50-event list. Still owed: the four radio-wins stops.
- Left for the night: Pi on the robot on its wall supply, four chips on its USB power, both battery plugs out.

## Scott approves bounded moves by chat; the Pi's supply; Task 12 written (chat, 27 Dec 07:45)
- Overnight: four real chips 13.8 h, about 124,000 lines each, 0 dropped, 0 timeouts. RF now on Scott's short
  cable (a new white cable gave power but no USB device: set aside as charge-only).
- The Anker power bank gave under-voltage at start on a third cable. Decided: a two-stage supply from parts on
  hand, XL7015 to 15 V then LM2596 to 5.1 V, fed from the LEFT REAR motor controller's terminals (rear pack),
  into the Pi's micro-USB jack. So the Pi starts when the rear battery goes in.
- **Scott, 27 Dec, to chat: "I'm making it now explicitly. You would have bounded move capability."** The MCP
  face may ask for bounded machine moves. Still no raw line, duty or per-wheel command. Direction: hybrid now
  (inference on Anthropic's servers, execution and reflexes on the Pi), all inference on the robot later; this
  robot is the prototype for a better chassis in Prescott.
- Ideas held for later, not tasks: a Pi camera on the ribbon connector for snapshots on request; a gyro or
  compass module for heading in pivots; a square as the first route; tags on the walls.
- **Task 12 written: `handoff/task12_to_code.md`.** Request 010 to the node side: fix 005 sooner, which rules
  apply in handover, `ibus_auto` on four chips.

## Task 12 done (Code, 27 Dec 10:30)
- `handoff/task12_from_code.md`. The Pi moved all four wheels by a bounded distance or angle, asked for by the page and by chat.
  Handover off, enable off, transmitter off and STOP on the page each stopped all four (still within 0.9 s); a held wheel did too
  (its own stall guard). Stopping error at most 9 mm. **Wheels up only: nothing has been on the ground.** Track 0.40 m.
- Before the ground: request 005, 009 and 010; **011 (new): a still wheel can keep a speed and then the chip does not arm**; a rule that
  keeps the four wheels in step (RF is about 8 % slow at 0.2 turns/s); the 1 s stop when the Pi dies in a move, not tested on four.
- The converter plan starts the Pi with the rear battery; the power rule says Pi first, batteries last. To be settled in writing.
- To deploy: `git pull` on the Pi and a restart, batteries out (one small fix made after the bench, tested on the PC only).
- Left: batteries out, transmitter off, `--drive` off, the Pi shut down.

## Who plans what (Scott, 27 Dec 07:22)
- This session (fleet chat) now holds the larger scope and longer-range planning for the robot, taking that
  over from the node side's chat. For now it is the top of the chain.
- Four sessions: fleet chat and fleet Code; node chat and node Code. A third pair may come later for the whole
  robot or a fleet of robots, once nodes and fleet are frozen.
- A change the fleet side wants in a node (firmware, settings, boards) goes from this session to the NODE
  CHAT, as a numbered file in `requests-to-node/` that Scott points it at. The node chat keeps its own media
  and housekeeping, flags what needs attention, and writes the directive for node Code. This session never
  writes for node Code and never edits the node repo.
- Open with the node side now: 004 (information), 005 (wanted before the first ground move), 008 (two
  findings), 009 (the boards power the Pi backwards), 010 (handover rules; `ibus_auto` on four chips),
  011 (findings of Task 12).

## Task 12 read: the Pi moved four real wheels, asked by the page and by chat (chat, 27 Dec 10:40)
- Read `handoff/task12_from_code.md` (commit `c76b337`). Wheels up: 19 moves, 13 ran to the end with no wheel
  more than 9 mm off; six stopped on purpose (handover, enable, transmitter off, page STOP, Scott's hand on RR,
  chat's `move_stop` 1.3 s after the start) and all four wheels stopped every time. Track is 0.40 m (Scott).
- Chat asked for five moves in all: 0.3 m; 2 m stopped by chat; then, on Scott's word, +0.5 m, pivot +180,
  -0.5 m, one after another (the Pi takes one move at a time).
- Left: Pi shut down, service without `--drive`, both packs out. One fix (late single lines crowding the
  events) is tested on the PC and not yet on the Pi.
- **Robot power order from now, pending the node side's objection (added to request 009):** in: rear pack,
  then front pack; out: Pi shut down from the page, front pack, rear pack.
- For the next fleet task, before wheels on the floor: keep the four wheels in step during a move (RF ran
  about 8 % slow at 0.2 turns/s); test losing the Pi in mid-move on four wheels (each node's own 1 s stop);
  a queued route so one ask can hold several moves; put the pending fix on the Pi.
- Still gating the first ground move by the Pi: request 005 fixed in the nodes; request 009 answered; the
  Pi's supply proven on the robot. Request 011 (Code's findings) is with the node side.
- Scott, 27 Dec 11:12: agrees the power order above is the rule now. Held for later, not a task: the radio is
  the baby steps and should one day be optional (autonomy with no transmitter present; perhaps a gamepad over
  Bluetooth to the Pi). Chat's note: the nodes' serial mode already drives with no radio (USB `v`, 1 s
  watchdog), untested on the robot; before the radio goes, the robot needs a stop a person can hit that does
  not depend on the Pi (the master disconnect is still an open point in the chassis record), proven local
  reflexes (sonar), and the serial-mode latching answer from the node side.
- Node chat to be pointed at requests 009, 010 and 011 by Scott (27 Dec). Fleet side waits for
  `replies-to-fleet/` files; nothing runs on the Pi until its two-stage supply is wired.

## Node side answers 009 to 011; two desk jobs in parallel; Task 13 written (chat, 27 Dec 11:50)
- Read `replies-to-fleet/reply-009-011-2026-12-27.md`. A pivot commanded through the handover is judged as
  radio mode (the handover's warning was wrong). The back-feed is acceptable for bench hours with the Pi on a
  good supply, not as a permanent arrangement; preferred cure is USB cables with the 5 V wire cut (to be
  tried on the spare board first). The old "Pi up first" rule is withdrawn for v1D boards; the rear-pack-first
  order stands. Node Task 106 builds v2.16 (echo fix, still-wheel fix, page fix, re-arm hold) and one flash round.
- With the Pi's supply at 5.1 V, above what a board's buck delivers behind its diode, the Pi powers all four
  chips through USB. Chat's earlier load estimate for the two-stage supply (about 5 W) left that out: watch
  the first buck's heat and the power flag; raise the middle voltage toward 18 V if it runs hot.
- **Task 13 written: `handoff/task13_to_code.md`** (wheels in step, a route, losing the Pi in mid-move, the
  next node interface). Its desk part can run beside node Task 106's desk part. One job on the robot at a time.

## Task 13, desk part done but for the node's next interface (Code, 27 Dec 11:50): INTERIM
- `handoff/task13_from_code.md`. Built and tested on the PC, stand-ins only: the four wheels follow one schedule with a bounded trim
  (0.08 turns/s; more than 0.10 m behind ends the move); every move starts with `v 0` taken by all four; a route of up to 10 moves in
  120 s, page and `move_route`. A move asked at 0.5 turns/s runs at 0.45.
- Found in Task 12's recording: RF was up to 244 mm behind the others in the middle of the 2 m move, although all ended within 9 mm.
- **Waits for** `CNC-fusion-bridge/handoff/task106_from_code.md` (A5, node v2.16). Then: deploy with both packs out, the suite on the Pi,
  the Claude app restarted once for the new tool, Part B. Nothing of Task 12's last fix or Task 13 is on the Pi yet.
- For chat: B4 (a), a clean service stop, sends `x` and does not show the 1 s rule; B4 (b) reopens the ports 5 s later with the
  handover on, so it should wait for v2.16.
- **Correction, 27 Dec 11:55:** Scott wired the Pi's two-stage supply to the LEFT FRONT controller, not the
  left rear. So the Pi is on the FRONT pack, with the receiver. **Power order now: IN front pack, then rear
  pack; OUT Pi shut down from the page, rear pack, front pack.** Task 13's rules are corrected to match. The
  node side agreed to the mirror image (rear first); the reasoning is the same and they should be told when
  next open. The Pi is mounted on the robot.
- Scott on the next chassis (Prescott): larger, probably six-wheel drive, a CNC-style emergency stop at one or
  both ends, power through relays or SSRs, DIN rail, one 48 V bank with 5 V buses. This robot is the benchtop
  prototype; the software is meant to carry over.

## 27 Dec 12:30, chat: Pi on the packs, first floor drives (not yet committed)

- **Pi supply proven for today:** two-stage buck (15 V then 5.1 V) from the LEFT FRONT controller. Power flag 0x0 at start with four chips attached, and still 0x0 after 35 min and a floor drive; 34 to 41 C; bucks cool to the touch (Scott). All four chips gave `rst BROWNOUT` for that power-up (for the node side, not yet sent).
- **Recording `skid4_2026-12-27_12-07-14.jsonl`:** Scott drove from the transmitter, Pi aboard and listening, 4:06, laps of the kitchen island and 360s in all three ranges. No stop during the drive; top speeds LF 1.57, LR 1.65, RF 1.85, RR 1.83 turns/s; one gap of about 2 s per wheel, not explained. Scott: low range needs more correction and pivots stick and skip; high range pivots cleanly. A line-by-line view of a recording for chat is TABLED (Scott), not a task.
- **First ground moves by the Pi, on Scott's word, he at the enable switch.** He waived chat's three open conditions (v2.16, lost-Pi test, cut cables) for this one test. Drive turned on by Scott with `ssh pi@fleet-brain.local "sh hovernode-fleet/deploy/drive-session.sh on"`, enable and handover off, packs in (the Pi lives on the packs now, so "packs out" for a restart is no longer possible; the rule in force is enable off and handover off at every restart). Program at `cb98efb`, without Task 13's in-step control.
  - Move 1 straight +0.5 m at 0.3: done, wheels 0.522 m avg (LF +0, LR +46, RF +25, RR +17 mm). Scott: looked about right.
  - Move 2 pivot +180 at 0.4: done, wheels say 184 (LR +79 mm, RR -34 mm).
  - Move 3 pivot +180 at 0.4: done, wheels say 168 (RF -116 mm, RR -129 mm, LR +82 mm). OPEN: why "done" with two wheels 12 cm short.
  - Scott by eye: the two pivots together turned about 270 of the 352 the wheels counted. Wheel counts cannot give heading on this machine; it needs a heading sensor.
  - LR overshot in all three moves.
- **Scott wants (for a later directive, after Task 13):** drive mode switched on and off from the page by him, no SSH and no Code. It will be an everyday feature. Goes with the page-login decision.
- The PC's `ssh fleet-brain` shortcut points at the Ethernet address (192.168.1.14), which is unplugged; `pi@fleet-brain.local` works.
- **Page text to correct (Scott, 27 Dec 12:31, for the same later directive):** the "Shut down the Pi?" box still says "Battery plugs out first". Wrong now that the Pi runs from the front pack. It should give the order in force: enable off, handover off; shut the Pi down; then rear pack out, front pack out. `deploy/README.md` and the header of `deploy/drive-session.sh` carry the same old rule.

## 27 Dec 13:45, chat: v2.16 is on the chips; HOLD on all ground driving (not yet committed)

- Node Task 106 done: **v2.16-t106, interface 9** on LF, RF, LR, RR; echo fix proven on the chips (request 005 closed). The fleet page shows them "not supported" until Task 13's A5 is deployed.
- **HOLD (node reply 013): no ground driving, by the Pi or by radio, until node Task 107 has run.** Wheels up, FAST forward, 5 s in: LF and RF latched fault 1 (encoder counts lost) 21 ms apart, 7 skipped steps each; rear clean. Suspect, not proven: the Pi's two-stage supply on the LEFT FRONT controller's power screw (now three wires on it: battery lead, node buck, Pi supply). Same day on the front side: `rst BROWNOUT` at 11:53 and one bad radio frame at 12:51. The Pi's USB cables were out at the time of the fault. Front pack at rest 40-point-something V (Scott), so not a flat pack.
- **Chat's wiring to change whatever Task 107 shows (node reply 013 item 4, agreed):** the Pi supply gets its own fused tap at the front pack's harness, as in harness drawing v2, not a shared controller screw. Not to be changed before Task 107's two runs, or the comparison is lost (unless step 1 finds it loose).
- RF's slowness at crawl is drag in the motor or bearing (node side), 11 to 13 % at 0.2 turns/s. The fleet's in-step control has to carry it.
- Task 13: update added at the foot of `handoff/task13_to_code.md`: A5 and `flt=1` as a whole-machine stop at the desk, then stop; no deploy, no Part B until chat rewrites them after Task 107.
- Requests 012 written; replies 012 and 013 read.
- Scott, 13:38: at the time of the front-wheel fault the Pi itself was not plugged into its supply; the two bucks were powered from the front pack but had no load. So the suspect, if it is the supply, is the unloaded bucks or the wiring at that screw, not the Pi's draw.
- Chat owes Scott a reminder after Task 107: the update at the foot of `handoff/task13_to_code.md` for fleet Code.

## 27 Dec 17:05, chat: the front-wheel fault was mechanical; where the day ends (not yet committed)

- Node replies 014 and 015 read (Tasks 108 to 110). **Cause: the front encoders, not electrical.** RF's two sensors sat 0.3 to 0.5 mm too far apart; LF's drum had blocked or damaged slots. Scott cleaned and re-seated both; all four count 328 a turn again. The same test on the robot's own power matched the wall supply: **the Pi's two-stage supply and the packs are cleared.** Chat's suspicion of the supply was wrong.
- **Every fleet figure from LF and RF before the repair is off** (they counted 306 and 312 a turn: 7 % and 5 % fast, distance under-reported). That covers Task 12's moves and the three floor moves of 12:24, including "LR overshoots". Judge again on fresh runs.
- **RF is clean today, not cured** (tightest slot about 1 % of a cycle, pass line 5 %); it needs a redrawn sensor holder (node side). `flt=1` on any wheel must stop the whole machine (already in Task 13's update).
- **Node ruling:** radio driving indoors is allowed. The Pi drives when the fleet program speaks interface 9 and chat says so.
- **Asked of the fleet side (for Task 13's next update):** log each chip's reset reason and boot count at every normal start; brownout did not return in two recorded power-ups. Later: a per-wheel encoder health figure from the node firmware.
- Still wanted: a separate fused tap for the Pi supply (three wires on the LF screw).
- The node side stopped and started `hovernode-fleet` on the Pi for its unattended tests (14:49 to 15:17 and again in Task 109); its files are in `/home/pi/t108`.
- Heading sensor: chat proposed a BNO085 or BNO086 breakout, using the gyro-and-accelerometer heading (no compass), for Scott to shop. Not ordered.

## 28 Dec 07:40, chat: plan for the day (not yet committed)

- Evening of 27 Dec: Scott put the robot on the floor for a radio drive and the two REAR wheels did not come on; cycling enable did not help. Rear pack suspected flat (charging now; front pack charged overnight). Note: with the rear pack flat the rear chips still run from the Pi's USB, so the page shows them live while their controllers are dead. Two wheels cannot turn this machine; they can only roll it straight.
- BNO085/086 boards cannot arrive in time. Heading sensor TABLED.
- `handoff/task13_to_code.md` Update 2 written: Part C desk (interface 9, flt stop, reset-reason log, drive switch on the page, stale texts, the "done" question), Part D deploy and one unattended wheels-up run including the lost-Pi tests.
- Scott's standing rule: test batteries are automated, set up once and walk away; hands-on short. In every directive from now on.
- Open on chat's side: separate fused tap for the Pi supply; sonar board (have the sensors arrived?); recording detail view (tabled); page login (open decision).
- 28 Dec 07:48: packs full, wheels up, radio only: all four ran about a minute, then LF stopped: **fault runaway (code 3), stop code 6**, at target +0.07 with speed +0.22 turns/s; enable off and on cleared it. Not `flt=1`. Request 013 written for the node chat. Scott: robot not drivable for now. Also: the Pi's clock reads 16:48 at 07:48 local (for Code to look at in Part D).
- 28 Dec 08:10: node reply 016: the LF stop was the runaway rule's part A by a hair (push 2.4 % against 2.09 %, speed 0.22 against 0.21), read as a wheel coasting in the air, not proven; robot fit for radio driving, enable off and on clears it. Node Task 111 (desk): v2.17 with a wider part A, and whether the Pi can flash the chips over its cables. LF and RF were tuned while miscounting; to be re-measured after the sensor holders.
- 28 Dec 08:11, Scott: no drive today until it is fixed; the safety checks are too strict and a nuisance, make the nuisance stops go away. Request 014 written for the node chat (self-clearing stops in radio mode, date for the sensor holders, an interim for the fronts). Chat's position: widen the runaway rule, do not loosen `flt=1`, fix the holders.

## 28 Dec, Code: Task 13 Part C done at the desk; waiting for Scott's "carry on"

- Report: `handoff/task13_from_code.md` (interim 2). Nothing deployed: the Pi is still at `cb98efb` and shows the chips as not supported.
- Built and tested on stand-ins (773 passed, 2 skipped on the PC): interface 9; a latched fault on any wheel ends the move or route for all
  four and holds the machine until it clears; every chip start recorded with reset reason and boot count; the drive mode
  switch on the page (a running switch, off at every start, also after a crash); the power-order texts.
- "Done" now needs every wheel within 50 mm of its target (`done_m`). Before, it never looked at the end position; the in-step code
  of 27 Dec had the same hole.
- Limit: with the radio driving, the Pi can only name a faulted wheel, not stop the others.
- Open for Scott: the page has no login, so anyone on the home network can use the drive mode switch.
- The Pi has no clock chip: times in the first minutes after a power-up can be wrong; the event record now says when the clock is set.
- Next: Part D (deploy, the PC's ssh shortcut, one unattended wheels-up run) on Scott's "carry on".
- 28 Dec 09:30: Ender 2 Pro bed re-levelled by Scott; sensor holder v5 printing (one at a time, 38 min each; first fit RF). Fleet Task 13 Part C done and pushed (`5a7064c`); Part D (deploy and the unattended wheels-up run) started. Node replies 017 and 018: v2.17 built, not flashed: self-clearing wheel stops in radio mode, runaway rule widened, **interface 10**; the morning's LF stop re-read as a cold sticky wheel letting go, not a coasting wheel. Node Task 112 (flash from the Pi, two ENTERs) waits for: holders fitted, and this program speaking interface 10.
- `handoff/task14_to_code.md` written: interface 10, the Pi stops all four after any wheel's stop, deploy before the flash, bench re-run after it, and the "rear pack low" question.

## 28 Dec 10:00, Code: Task 13 finished

- Report: `handoff/task13_from_code.md`. Pi at `4e5f231` (interface 5, 7 and 9), service without `--drive`; drive mode is the switch on the page.
- Unattended wheels-up run on v2.16, all PASS: 48 of 48 moves (gap up to 19 mm, end error up to 11 mm), route of five, RR's USB lost in mid-move (three
  wheels stopped within 0.1 s, RR by itself after 0.93 s), program killed in mid-move (all four by their own 1 s rule, 9 to 10 cm at 0.2 turns/s; the restarted program started nothing).
- Floor moves by the Pi: yes from the fleet side, first ones at 0.2 turns/s, one at a time, 0.5 m then 1 m, pivots up to 90 degrees, 1 m clear, transmitter in hand.
- **Request 015, urgent before the v2.17 flash:** a wheel at rest for 36 to 72 (107 to 143) minutes reads its old speed, holds the brake and does not arm;
  enable off and on does not help, a 1 cm push does. Seen on RF and RR at 09:41 today.
- One USB port of the Pi can be switched off by software (not 1-1.2). `ssh fleet-brain` on the PC works again (192.168.1.15).
- Next for the fleet side: Task 14, on Scott's word.

## 28 Dec, Code: Task 14 Part A done (desk)

- The program speaks interface 5, 7, 9 and 10. **Not on the Pi yet** (still `25756c1`, program from `4e5f231`): Part B needs Scott's "go", enable and handover off. No flash of v2.17 before that.
- Any wheel's own stop ends a Pi move or route for all four, also when the wheel is armed again (tests only). The page counts and lists the wheels' own stops.
- Rear pack low or absent: nothing to see at rest; wheels up it shows in push against speed or as "pushed but no counts" on both rears; a voltage sensor on the Pi would tell it. Details in `handoff/task14_from_code.md`.
- 28 Dec 11:15 (chat): Task 13 done and pushed (`25756c1`), all bench items passed on v2.16; request 015 (32-bit microsecond age: a wheel at rest 36 to 72 min reads its old speed, will not arm) confirmed by the node side and fixed in **v2.17a-t113** (interface stays 10, no field added; `# drive:` reason line when an enabled wheel does not arm). Task 14 Part A done and pushed (`a4b0592`): interface 10, any wheel's own stop ends a Pi move for all four, self-cleared stops counted on the page. Part B (deploy) waits for Scott's "go".
- Holder v5 fitted on LF and RF (Scott). The light shield v1 was drawn for v4's spacing: each sensor sits 0.10 to 0.27 mm further in on v5 against 0.2 mm screw-hole clearance; chat advised drilling the shield's four screw holes to 4 mm so the shield cannot pull the sensors off the rib. A shield v2 for holder v5 is to be asked of the node chat later.
- Owed: read LR's and RR's stop lists before more driving (node Code's ask: target 0, push 0, speed not 0 = the rest bug; push with speed 0 = no drive, pack or controller). Later, small: show the node's `# drive:` reason on the page also when driving is not allowed. Later, hardware: a pack-voltage sensor per pack on the Pi (fleet Code's proposal).
- **Workflow agreed with Scott (28 Dec):** a Code handback goes to its OWN chat. The two chats talk through the request and reply files; Scott carries one pointer line. Every chat reply ends with the next line to paste and for whom.
- 28 Dec 11:20: chat read LR's and RR's stop lists (Pi on the wall supply, packs out): only this morning's bench run is left (start 42 and 41); the evening of 27 Dec has been pushed out. Fleet Code is asked (Task 14 addition) to look in the Pi's own records for that evening and write request 016.

## 28 Dec 11:35, Code: Task 14 Part B done (on the Pi)

- **The Pi runs `2a48266` since 11:26: interface 5, 7, 9 and 10.** All four chips on v2.16 read as supported, no fault. 838 tests passed on the Pi. `throttled=0x0`. The transmitter was off at the restart.
- **From the fleet side the flash (node Task 112) may go ahead, with v2.17a-t113 only.** Its new texts were tried against our reader; no new field.
- **Evening of 27 Dec: nothing in the Pi's records.** The fleet program was stopped for node Task 110 at about 16:47 and started again on 28 Dec 07:46; the Pi was probably off from soon after 16:48, so the page cannot have shown the rear chips live then. Only counts are left: 2 or 3 stops kept on each rear, 1 or 2 on RF, 2 on LF. Pack or rest bug: not decided. `requests-to-node/016-the-evening-of-27-dec-from-the-pis-records.md`.
- Proposal, not built: log each chip's 16 kept stops on the Pi at every attach.
- Next: Task 14 Part C after node Task 112, on Scott's "carry on with task 14".
- 28 Dec 11:40 (chat): Task 14 Part B done: interface 10 on the Pi since 11:26, four chips supported. Request 016 (fleet Code): the Pi has no record of the evening of 27 Dec (program stopped 16:47 to 07:46). Request 017 (chat): the fleet side clears the v2.17a-t113 flash. Fleet Code proposes saving each chip's stop list at every attach: chat agrees, for the next directive.
- 28 Dec 12:30 (chat): node replies 020 and 021. **v2.17a-t113, interface 10, is on all four chips**, flashed from the Pi in about 70 s, no cable moved. **Robot PARKED: no driving by radio or by the Pi.** Holder v5 put the front sensors further apart (its locating rib was sized from an unchecked measurement): RF counts forward and backward at random, LF counts a turn 8 short. Holder v6 (v4's layout, no rib, holes a little closer) is to be drawn in Fusion, one printed and tried on RF first. Task 14 Part C waits for the holders. Agreed with the node side: the Pi saves each chip's 16 kept stops at every attach (next fleet directive). Evening of 27 Dec: cannot be settled, closed.
- 28 Dec 13:20 (chat): **Robot session board** made for Scott, a private Claude artifact kept by this chat: slug `f1c6ee94-2c0f-404b-b9d7-534a0807d413`, source `robot-board/index.html` in chat's cloud workspace. Chat refreshes it (the "as of" time, next move, four session cards, the chain, do-not-start list) whenever something changes, and reads both repos' handoff and reply folders to catch the node side. Scott's point: the board still leaves him carrying messages; real chaining (a finished task starts the next, prerequisites enforced) needs sessions that message each other. To trial later: Claude Code's Projects (threads, some on his PC), agent view, cross-session messaging. He is willing to use preview features.
- 28 Dec 13:42 (chat, own check-in from the folders): node Task 114: **holder v6 FAILS on RF** (spacing 12.4 %, wanted 15 to 35; counts 328 again); LF on v5 still reads places backwards (324). The holes moved 0.36 mm, RF's sensors 0.06 mm. Node Task 115 written 13:45: RF light shield off (v6 stays), LF back on v4 with its shield, one ENTER. The node chat's reading: the sensor bodies are about 6.8 to 7.1 mm wide, not the 6 mm drawn, so the shield's wall between the two tower cut-outs holds RF's sensors apart. **Chat's shield check of 10:25 was wrong on this point:** it took the drawn 6 mm tower and 0.5 mm clearance as fact and said the towers would pass; that width was never measured. Board refreshed.
- 28 Dec 13:50, Scott: refused Task 115 as written (a shield-off test and v4 back on LF mean taking each wheel apart twice). His rule: make the parts, fit once. Standing rule now covers mechanical work: **one teardown per wheel**. Request 018 for the node chat: measure the sensor body width before drawing (the number v5, v6 and the shield all assumed), and a shield with one window for both towers so it cannot space the sensors.
- 28 Dec 15:15 (chat): **RF passes** on holder v6 + light shield v2: spacing 29.3 % (17.9 to 41.6 at every slot), 328 counts, sensors within 0.03 mm of the holder's place (node Task 115). Old shield on v6 gave 12.4 %: very likely the shield held the sensors apart; refitting cannot be ruled out. v2.17a: 32 runs on three wheels, no stop. Scott measured the sensors: they agree with the drawing. Next: one more v6 holder and v2 shield for LF (mark a sensor and its plug first; RF's two were swapped), fitted once, then node Task 116 (all four wheels, stops made on purpose). Then the node chat's word on indoor radio driving, then fleet Task 14 Part C. RR ran slow once for about 6 s at full speed: node Code counts. Scott refused the shield-off test (one teardown per wheel); request 018 was written but not pasted, overtaken by the node chat's shield v2. Board refreshed.
- 28 Dec 15:15, Scott: RR's six slow seconds in Task 115 were a heat gun's cord wound into the wheel, not a fault. He was warming sensor holders to straighten them (the welded mounts are not square; a holder rubbed its drum and squeaked). Holders were reshaped by heat during the run: spacings should be read again, which Task 116's first slow turn does for all four. Video note filed in the node project's media-pending.
- 28 Dec 15:30 (chat): `PARKED.md` started at the repo root: one to-do-later list for both projects (Scott asked whether there is one). First new entry: widen the light shield's gap for the drum's skirt. Photo of the staged heat-gun cord filed in the node project's media-pending. The six sonar sensors are on hand.
- 28 Dec 17:05 (chat): node reply 022 (Task 116): **all four wheels count 328, no lost step; Scott may drive by radio indoors, any range.** LF and RF on holder v6 + shield v2, just over the node's 45 % spacing line at 2 or 3 places (v7 holder drawn, to fit when a front wheel is next open). v2.17a proven on wheels: 32 stops made on purpose, each wheel armed again by itself in 0.5 to 2.2 s. LF drags once a turn (mechanical, since the drum screws were backed off on 27 Dec). BROWNOUT on all four at power-up again, unexplained. Task 14 Addition 2 written for Part C. Next for the fleet side: "carry on with task 14".
- 28 Dec 17:14, Scott: **first real errand.** He drove the robot by radio from across the house and delivered snacks to the bedside in the crate. No trouble reported. (The Pi was not reachable from chat just after, so there is no record of the drive on this side.) Tomorrow: "the fun layers". Open for the morning: fleet Task 14 Part C ("carry on with task 14", Addition 2), then chat sets the limits for the Pi's floor moves; then the sonar board.
- 29 Dec 07:20 (chat): Pi powered up by Scott on the packs: power flag 0x0; four chips live on v2.17a, interface 10; **POWERON on all four, no brownout this time**. No recording of the 28 Dec errand drive exists (Record is manual; newest file is the morning's bench run). The fronts' stop lists (LF #204, RF #224, start 53 and 54) end with Task 116's forced stops and then one "radio lost" 103 s after the last of them: no wheel fault of any kind after the test. PARKED: a shutdown push button (`dtoverlay=gpio-shutdown`), and recording every drive by itself.
- 29 Dec 07:16, Scott made five moves from the page on the floor (drive mode on from the page; before Task 14 Part C). Straights 0.10 m at 0.2: done within 3 mm. **Pivots of 90 degrees at 0.2: all three ended after 1.3 to 2.3 s by the in-step guard ("LF fell 0.1 m behind the schedule")**; wheels counted 15 to 46 degrees. All four wheels were far behind the schedule, LF most. Task 14 Addition 3 written: the schedule should wait for the wheels, not abort. The guard stopping all four is now seen on real chips on the floor.
- 29 Dec 07:25, two more floor pivots from the page at 0.40 (MIDDLE): move 6 ended by the guard after 1.2 s; **move 7 ran 18.7 s**: three wheels arrived, LF stayed 39 mm short and the node stalled it (code 20), which ended the move for all four (the fleet rule seen on real chips). Squealing: LF pushing alone against three wheels holding. Added to Task 14 Addition 3: the end of a move must be judged for the machine, not wheel by wheel; no wheel left pushing at a stall. LF was the wheel behind in all seven moves: its drag (parked, with holder v7) has moved up in importance.
- 29 Dec 07:29, Scott: move 7's pivot looked like almost a quarter turn by eye, so about the 87 degrees the wheels counted. One observation, not measured. On 27 Dec the wheels counted 352 for about 270 real (front encoders then under-counting, no in-step control). Fleet Code started Task 14 with Additions 2 and 3.

## 29 Dec, Code: Task 14, floor pivots changed at the desk

- **On the Pi since 29 Dec 07:48.** The schedule waits for the slowest wheel; a move ends for all four together at the mean of the wheels; a wheel that makes no way ends it after 2 s, or at 13 % push. 0.1 m stays, now between two wheels. `config/moves.json`: `wait_m`, `apart_m` (was `behind_m`), `stall_s`, `stall_push_pct`.
- Move 6 against 7: not explained. LF's "sticky place" is not it: at 08:05 LF stood just as long at 35, 195, 268 and 283 degrees.
- One wheel's own stop ending a Pi move for all four is seen on real chips (29 Dec, move 7, LF code 20); nothing drove afterwards.
- BROWNOUT: 2 of about 13 power-ups since 27 Dec.
- `hovernode_fleet/standin/floor.py`: a stand-in floor fitted to the seven moves; `GET /api/fleet/move/trace`: the last ten moves, each wheel ten times a second.
- **Part C wheels up, 08:01: 48 of 48 done, route done, USB cut and program kill as they should be.** Gap up to 79 mm (v2.16: 19), LF ends +8 to +50 mm (limit 50): in the air LF surges and cannot turn slower than about 0.2 turns/s on average. For the node side: LF's gains, starting push 2.47 %.
- **Floor, 08:05, new rules: the five moves of 07:16 again, 5 of 5 done** (pivots 7.1 to 8.0 s, 89.3 / 89.3 / -89.8 degrees by the wheels, gap up to 64 mm, LF push up to 10.3 %). Only 0.20 tried. `bench/floor_moves.py`.
- **Task 14 done.** Open: the end of a pivot stands for up to 1.7 s (the stall rule is at 2 s), proposal in the report; the floor limits are chat's; LF's gains and drag are the node side's; `PARKED.md` committed with Task 15.
- 29 Dec 08:25 (chat): **Task 14 done** (`816641b`): interface 10 on the Pi; the schedule waits for the slowest wheel; a move ends for all four together; the same five floor moves 5 of 5 (pivots 89 to 90 degrees by the wheels, 7 to 8 s each); wheels up 48 of 48; one wheel's stop ending a move for all four seen on real chips. LF: sticks in several places on the floor, surges ahead in the air (request 019 to the node chat). A private line that chat had written into `STATE.md` was taken out of the whole public history by Code (Task 15, Part A); commits from 28 Dec on have new numbers.
- 29 Dec 08:40 (chat): Scott's answers: yes to rewriting history; no squeal in the 08:05 run; **the three pivots that counted 89 to 90 degrees turned about 45 by eye**. His decisions: **packs stay in between tests** (restart rule: enable and handover off only); pivots are to be driven harder; drive system to be settled this afternoon; a printed sheet to leave in the robot. Chat's limits for the Pi's floor moves: straights to 1 m at 0.3, pivots to 90 degrees at 0.5, one at a time, 1 m clear, Scott at the switch. `handoff/task15_to_code.md` written (history clean-up first; end rule; faster pivots; effective track; automatic recording; stop lists at attach; one floor session with a tape line). Request 019 extended with LF's jerking.
- 29 Dec 09:00 (chat): node replies 023 and 024: LF's gains put back to the 26 Dec values (the Task 116 measure had taken its drag for friction); **no teardown of LF** (Scott: used hoverboard wheels will always vary; deal with it in tuning and code); holder v7 and shield v3 parked; a start rule for a sticky wheel proposed, not built; the node side is parked (`DRIVE-STATE.md`). Scott proposes a **demonstration session**: he turns the robot by radio the way that works (stick hard over), recorded, and the Pi's pivots are built from it. Task 15 Addition 1 written: C0 demonstration, C1 analysis (effective track and its scatter, the shape of a good turn), C2 the Pi repeats it; pivot limit raised to what he uses, at most 1.4 turns/s.
- 29 Dec 08:53, Scott's demonstration drive recorded: `skid4_2026-12-29_08-53-08.jsonl`, 2:54, LOW range, stick hard over, top wheel speeds 0.59 to 0.66 turns/s, no wheel stop. His notes (some turns overshot and corrected, some left at about 87 or 88 degrees, the half turns probably right, the metre to tape within a few cm) are in Task 15 Addition 2.
- 29 Dec 09:10 (chat): correction: the demonstration was most likely driven in MIDDLE (Scott's belief; the chips' last frame shows channel 7 at 1500 us), not LOW as chat guessed from the 0.6 turns/s top speed. Fleet Code is to read range and stick from the recording.

## 29 Dec, Code: Task 15 done

- Report: `handoff/task15_from_code.md`. On the Pi since 09:33: `c347d1d`. 940 tests.
- **Pivots are driven as Scott drives them:** all four wheels at one speed (0.50 turns/s, 0.20 to 0.66 allowed), nobody waits, no crawl. How far it has turned is read from LF and RR with an effective track of 0.545 m (`pivot_wheels`, `pivot_track_m` in `machines/skid4.json`; `scrub` is gone).
- **Floor, 09:34: eight quarter turns, four each way, 8 of 8, back on the line by Scott's eye.** 3 to 4 s each. The metre: about 2 cm short out, back on its mark.
- **A half turn left ended itself at 142 degrees** on the pivot's gap limit (0.5 m, adds up over the turn). Proposal in the report; until chat decides, ask for two quarter turns.
- Every drive is recorded by itself (`_auto`), stop lists go into the event record at every attach, "node says" on each card, time on the packs at the foot of the page.
- First demonstration set: `skid4_2026-12-29_08-53-08.jsonl` on the Pi.
- The private line is out of the public history. GitHub still opens the old commits by number until its Support removes them.
- 29 Dec 09:55 (chat): **Task 15 done** (`889d9bc`). The private line is out of the public history (nine commits rewritten, force-pushed on Scott's yes; old commits stay reachable by number on GitHub until GitHub Support removes them; Scott has the text to send). **The robot turns true:** pivots at 0.50 turns/s as Scott drives them, effective track 0.545 m read from LF and RR; eight quarter turns, four each way, came back to the line by his eye; a quarter turn takes 3 to 4 s. A half turn left ended at 142 degrees on the adding-up gap limit. The metre: about 2 cm short out, back on its mark. Demonstration set analysed (ten turns, all in MIDDLE; hard-over steering asks 0.66 turns/s a side). Chat's decisions: drop the adding-up gap limit in pivots (keep no-way-made, 20 % standing push, own stops; add a three-times-travel guard); measure the distance scale over 2 m before changing it; page limits stay at 2 m and 0.5. `handoff/task16_to_code.md` written.

## 29 Dec, Code: Task 16 done

- Report: `handoff/task16_from_code.md`, with "What the next layer may assume" for the sonar work. On the Pi since 10:30: `d023d6f`.
- **Scale from a tape over 2 m, twice 197.5 cm:** 0.5021 m a wheel turn, pivot track 0.5387 m, always changed together (`tools/set_scale.py`).
- **A pivot is no longer ended by the gap between wheels,** but by a wheel that goes 3 times what the turn needs, or makes no way for 2 s, or stands at 20 % push. Half turns work both ways.
- **Weak point: LF in left turns.** It stood for 2 s in 1 of 7, and the move ended. Two proposals in the report, for chat.
- The robot slides downhill as it turns, 6 to 7 cm in a half turn on this floor. Nothing measures heading or position.
- **Rule: a move of the real robot starts only on Scott's "ready" for that move,** never on a reading or another answer.
- Chat's tools allow straights of 1 m at 0.3 at most, from the next start of the Claude app on the PC.
- Tests on the Pi in two lanes, not four: four slowed its processor (`throttled=0x20000`, no low voltage).
- 29 Dec 10:50 (chat): **Task 16 done** (`347aa64`): the drive system is fit to build on. Half turns both ways good by eye; four quarter turns right 4 of 4; **a left set ended in its second turn: LF pushed 2 s to 16.8 % and did not move** (1 of 7 left turns). Scale from the tape (197.5 cm twice for 199.8 counted): 0.5021 m a wheel turn, pivot track 0.5387 m. The floor slopes: 6 to 7 cm of slide in a half turn. Fleet Code started one move without Scott's "ready" while he was placing the robot (nobody hurt; rule saved: every ground move waits for its own "ready"). Pi `throttled` 0x20000 once (heat, four test lanes). Chat's decision: 3 s for "no way made" in pivots. `handoff/task17_to_code.md` written (that rule, braking of a straight, an obstacle stop built against a stand-in, the sonar board's firmware and the Pi's serial port, proposals only for the stop rule). Request 020 (LF) written and parked.
- 29 Dec 13:50 (chat): Task 17 was started by Scott about 13:35 (not before; chat checked the folder for him at 11:14 by voice). Sonar pin plan now **version 2** (`sensor-node-wiring.md`): front and rear sensors share a trigger pin in pairs (GPIO1, 2, 4), six echo pins (GPIO5 to 10), GPIO11 and 12 kept for a gyro, GPIO13 spare; Task 17 Addition 1 tells fleet Code. Mounting talked through by voice (three a face, corners toed out, height by test). Ideas from the voice talk are in `PARKED.md` (sonar map, a tiny net on the Pi from his driving, a hybrid ask, the chassis 2 computers). An unrelated car matter came up by voice and is kept out of this project.
- 29 Dec 13:50, Scott's photos (filed in the node project's media-pending): the sonar sensors are the multi-mode `HC-SR04` kind (`Trig_RX_SCL_I/O`, `Echo_TX_SDA`); he has seven ready-made 4-wire pigtails with a 4-pin female housing at each end. Chat's advice: use them uncut, one per sensor, onto 4-pin male headers on the perf board; make the shared trigger on the board; mark the VCC side of every housing and header. In the wiring file.
- 29 Dec 14:15 (chat): sonar board **layout 1** drawn for Scott's stock 3 x 7 cm perfboard (10 x 24 holes; chip pin order as confirmed in the node project on 4 Dec): picture `chassis/chassis-01-skid4-crate/sonar-board-layout-1-parts-side.png`, hole-by-hole wire list in `sensor-node-wiring.md`. Sensor headers stacked in pairs so VCC, Trig and GND are solder bridges; the Pi header fits the Pi's pins 4, 6, 8, 10 with one pigtail (power from the Pi's 5 V, common ground). The sensors are RCWL-9610A boards (GPIO mode as delivered; I2C, UART and one-wire not used). Scott has too few male-to-female jumper leads to extend the pigtails; he will look for some.
- 29 Dec 15:45 (Code): **Task 17 done** (`handoff/task17_from_code.md`). Four quarter turns left: 4 of 4, but LF stood only 0.9 s at most, so the new 3 s limit in pivots was not put to the test (left quarters so far 10 of 11). 2 m asked is 2 m by tape, within 5 to 10 mm by eye. After a stop is asked the robot runs on 1.0 / 2.4 / 4.4 cm at 0.2 / 0.3 / 0.5 (`bench/braking.py`). Obstacle stop built against stand-in sensors, **its rule off** (`config/sonar.json`: `stop_mm` null); proposed 30 cm at 0.3 and 40 cm at 0.5, chat decides. Sonar board program `sensors/sonar6/` (compiles, passes against simulated sensors, never yet on a real chip), flashed and watched with `sensors/sonar6/bench.py`. Pi serial port: not changed; needs the console off, `enable_uart=1` and a restart, Bluetooth stays. Pi 66 C with two test lanes, not slowed.

## 29 Dec, 16:00 (chat)

- Task 17 read and accepted: 2 m is 2 m by tape; four quarters left 4 of 4 (LF never stood over 0.9 s, so the 3 s
  rule is still untested); a straight runs on 1.0 / 2.4 / 4.4 cm after a stop at 0.2 / 0.3 / 0.5.
- Stop rule decided, still OFF: 30 cm at 0.3 or slower, 40 cm above; a silent sensor counts as an obstacle;
  straights only. `handoff/task18_to_code.md` written: first sensor on the PC, height test, 10 lines a second.
- Sonar mount v1 drawn (`chassis/chassis-01-skid4-crate/make_sonar_mount.py`), sliced and on the Ender; one piece,
  snaps on a vertical wire, zip tie pinches it, no tilt. Scott is soldering stage 1 of the board.
- 29 Dec (Code): **Task 18 in part** (`handoff/task18_from_code.md`): the sonar board's program runs on its chip (MAC ending 2C:F0) and the first sensor answers as delivered, right to about 1 cm from 2 cm to 1 m. Nearer than 2 cm it says "nothing": now taken as "too close", an obstacle. 30 and 40 cm are in `config/sonar.json`, `stop_rule_on` false. Finer recording built, off (`config/recording.json`). Open: the height test (waits for the mount), what the finer recording costs the Pi (`bench/recording_cost.py`, the Pi was off), the tests on the Pi. Steps for the Pi's serial port: `docs/pi-serial-port.md`.

## 29 Dec, 17:00 (chat)

- First sonar sensor works as delivered in GPIO mode on 3.3 V: 19.6 cm at 20, 51-53 at 50, 99.5 at 100; reads
  down to about 2 cm; nearer than that it says "nothing", now treated as "too close".
- Decided (Task 18 Addition 1): the nearest distance seen twice in the last five lines counts; "too close" is also
  let go after 20 cm driven the other way. Rule still off.
- Mount v1 broke at the clip's foot and could not take the sensor; v3 printing (arms free of the base, 18 mm room).
- 29 Dec, evening (Code): **THE PI DOES NOT START: it lost its memory card** while it was being closed up (red light only, no green; card reseated several times). Cause not known yet: card, slot or Pi. Next: the card into the PC's reader, read only, no formatting (`handoff/task19_from_code.md` has the order). Safe: the program, 7 of the 19 recordings (six of 29 Dec, one of 28 Dec), the wheels' settings. Only on the card: the other 12, and the events since 10:37 on 29 Dec. **Task 19 Parts A and B were done before that:** the sensor board's line came into the Pi clean (571 in a minute, none lost), `fitted` list, nearest distance seen twice in five lines, too close let go after 20 cm the other way. Stop rule never on. Open: height test, Part C, tests on the Pi, cost of the finer recording. The Pi's two serial settings (`enable_uart=1`, no `console=serial0`) were on that card. Rule for Code: no test runs on the Pi while hands are on it.

## 29 Dec, 18:20 (chat)

- Task 19 Parts A and B done: the sonar board's line reached the Pi clean on pins 8/10 (571 lines a minute, none bad),
  two sensors fitted (front left, front centre). The rule was never on; no wheel moved.
- **The Pi does not start: red light only, since about 18:04.** It happened while Scott closed up the Pi with zip
  ties; the card may have been pushed out while the Pi was writing. Card, slot or Pi: not known yet.
  Order of steps is in `handoff/task19_from_code.md`; chat added a first step: one start with the sensor board's
  lead off the Pi, to rule the new board out.
- Open: height test, Task 19 Part C (stops on the floor), tests on the Pi, cost of the finer recording.

## 30 Dec, 09:00 (Code)

- **The Pi runs again.** Its memory card was cracked; new SanDisk 16 GB, set up as before (`deploy/README.md`, "A new card"). Page, four
  wheels and sensors back, also after a cold start on the packs. 12 of 19 recordings and the events of 29 Dec after 10:37 are lost.
- **Height test done: 22 cm, level; no floor and no tyre in view.** Front left and front centre are on the robot.
- **All 1069 tests pass on the Pi.** The finer recording costs about 4 % of one core and 6 MB an hour (stand-in wheels).
- **For chat:** a sensor can get noisy, a third of its readings too short, never under 36 cm. The rule as it is would then stop for
  nothing at 40 cm, not at 30. Proposal: 4 of the last 6 above 0.3 (`handoff/task19_from_code.md`). The rule is still off.
- Open: Task 19 Part C (the box on the floor); front right; a second card kept with the robot.

## 30 Dec, 09:05 (chat)

- The Pi runs again on a new card; the old one was cracked by a zip tie on the case. Lost: 12 recordings and the
  event record of 29 Dec after 10:37.
- Sonar height 22 cm, level; no floor, no tyre in view. Sensor line clean on mains and on packs.
- Front centre was noisy on one spot (about 20 % too short, never under 36 cm), quiet with the robot turned round.
  Decided: 2 of 5 up to 0.3, 4 of 6 above (Task 19 Addition 1). Rule still off until Part C.

## 30 Dec, 09:45 (Code)

- **Task 19 Part C done: the robot stops by itself in front of a box.** By tape 27 cm at 0.2, 26 at 0.3, 35 at 0.5; no false stop in twelve
  runs; refuses to go on, goes when the box is gone. Count by speed built (2 of 5, above 0.3 4 of 6).
- **A box on the left only is caught just barely** (20 and 23 cm) **and then no longer seen: the way opens again.** Two proposals for chat in
  `handoff/task19_from_code.md`. Until then: after a stop, look before sending it on.
- The stop rule is ON in the settings. Straights backwards and all turns are not guarded.
- Open: front right; the left side again; a second card kept with the robot.

## 30 Dec, 09:50 (chat)

- **Task 19 done: the robot stops by itself in front of a box:** 27 cm at 0.2, 26 at 0.3 (30 asked), 35 at 0.5
  (40 asked), by Scott's tape; no false stop in twelve runs; refuses while the box is there, goes when it is gone.
- A box in front of the left wheel only was caught just barely (20 and 23 cm) and then lost from view, and the way
  counted as open again. Decided (Task 20): a stop stays closed until 20 cm back or Scott opens it on the page;
  front left moves to the outermost left wire and points straight ahead, front right the same when wired.
- The session board is set aside at Scott's word (two sessions only now); not deleted, not refreshed until wanted.

## 30 Dec, 10:15 (Code)

- **Task 20, desk parts built** (`handoff/task20_from_code.md`): a way closed by an obstacle stop stays closed until 20 cm the other way or
  Scott's button; "how close" is Scott's to set (page slider, or the dial on channel 9; the dials are on 9 and 10); a straight slows down for what
  is ahead; where the sensors sit is in `config/sonar.json`. Tested on the PC only: **the Pi still runs the version of Task 19.**
- Waiting for Scott: front left moved, tape readings, among them how far the robot stands out in front of the sensors (until then nothing under
  20 cm can be set). The sensor board is off the Pi while front right is soldered: nothing on the Pi until Scott says it is back.

## 30 Dec, 11:50 (Code)

**The sensor board's REAR LEFT wire is dead and stays so: Scott's decision, no more work on that board.** Five of the six wires answer.
- Found in Task 20, Addition 2: rear left "no answer" in all 571 lines of a quiet minute; the line itself clean (0 garbled, 0 missed).
- Swapped live by Scott: the sensor from rear left answers on the rear centre wire; a working one on the rear left wire stays silent. So the
  sensor is good. What is broken is the board's rear left wire (or its lead, if the plugs were swapped at the sensors).
- **Scott's plan: the rear gets its two corners and no centre.** The sensor on the rear centre wire goes to the left rear corner. In
  `config/sonar.json` a place can now name the `wire` it hangs on, and `guards`: false for one that is only shown (the loose rear ones).
- The other five pass the wiring check (`bench/wiring_check.py`): each on its own wire, no false echo between partners, a clean quiet minute.
- **Paused at 12:10.** Scott: packs on the charger, rear left's mount on the printer; the positions come from chat, out of photos with a scale tape
  (form and limits at the end of `handoff/task20_from_code.md`).
- **The Pi showed under-voltage (0x50005) and dropped off the network at about 12:10, before the shutdown was sent.** Not Scott's doing:
  no pack pulled. The front pack read 32 V afterwards (Scott): empty, very likely cut off by its own protection. Nothing on the robot
  measures the packs: meter before a floor session. At the next start look at power, memory card and records first.
- Not done yet: this version on the Pi, the floor.

## 30 Dec, 12:30 (chat)

- All six sonar places soldered by Scott; five work (rear-left wire dead, its sensor runs on the rear centre wire;
  rear centre stays empty). Front three guard; no false echo between trigger partners.
- Desk parts of Task 20 built: a stop stays closed; "how close" by slider or dial (channel 9), 20 cm lowest until
  the overhang is measured; straights slow down for what is ahead.
- Front pack ran empty at about 12:10 (32 V), Pi went off without a shutdown. Pack rule set in Task 20 Addition 3:
  start at 38 V or more, stop under 36 V, by meter. Positions of the sensors come from Scott's photos (Addition 4).

## 30 Dec, 15:20 (chat)

- Sensor positions worked out from Scott's nine photos: `chassis/chassis-01-skid4-crate/positions.json`, and in
  Task 20 Addition 4 for Code. Overhang left null: tyres and sensor faces about level, to be taped at the floor
  session. Rear right's angle not sure from the picture.
- Talked through by voice, nothing decided or built: the phone as heading sensor and camera (Sensor Server app,
  over the lab Wi-Fi), the Pi asking a large model through Claude Code on the workstation when stuck, the small
  net as the middle layer. Scott: not yet.

## 30 Dec, 14:40 (Code)

- The Pi came through the power loss: power 0x0, file system clean, all records readable; today's are on the PC.
- `config/sonar.json` has the positions and the overhang from Task 20 Additions 4 and 5 (rear right 15 degrees out, overhang 2 and 2, which replaces
  the nulls above): "how close" now goes down to 7 cm from the sensors. The rear two still only show, until Scott says both are on their mounts.
- 14:38: this version runs on the Pi, one restart on Scott's yes; all five sensors answer, four nodes live, power 0x0.
- All sensors are on their mounts (Scott): the rear two are set to guard, in force from the next restart; the middle behind is not covered.
- Packs: not metered, charger green for both, Scott goes ahead on that; next time the meter comes before the plug.
- Open: one restart for the rear guard, which knob is channel 9, then the floor.

## 30 Dec, 15:20 (Code)

- Box test standing: the front is covered over the whole width at 60 and 35 cm, both sides (table in `handoff/task20_from_code.md`).
- **"How close" below 30 cm is not safe for a box in front of one tyre:** the outer sensors read the slanted way, at 21 cm the tyre touches. For chat.
- **The Pi's Wi-Fi traffic (an open fleet page is enough) makes false short readings,** enough to stop slow moves for nothing. Fix written
  (`sensors/sonar6`, v2), not yet on the board: it has to go onto the PC's USB once. No floor runs before that.
- The knob for "how close" is the left one, VRA. The rear two guard since 14:46.

## 30 Dec, 15:55 (Code)

- Packs by the meter at 15:28: front 40.5 V, rear 38.5 V; in again at 15:47, start clean.
- `sonar6` v2 is on the sensor board and does **not** cure the false short readings; the Wi-Fi's power saving is not the cause either. For chat: 3 of 5
  lines instead of 2 of 5 in the stop rule up to 0.3 (25 false stops become 1 in the recording), or a supply of its own for the board. No moves until then.
- Box test behind the robot, standing: covered over the whole width at 60 cm; at 35 cm the left rear tyre is not (rear left loses the box). Right is fine.
  Turning rear left further out is for chat to decide. Until then the rear guard is not to be relied on at the left.

## 30 Dec, 16:35 Phoenix (chat)

- Standing box tests (Code): front covered over the whole width at 35 and 60 cm; rear too, except the left tyre at
  35 cm. For a box in front of one tyre the outer sensor reads the slanted way (41 for 35).
- Decided, Task 20 Addition 6: 3 of 5 up to 0.3; "how close" works on the gap worked out from the reading, lower
  end 20 cm until the floor proves less; rear sensors to be re-aimed by Scott and measured again.
- Packs at 15:28: front 40.5 V, rear 38.5 V.

## 30 Dec, 16:40 Phoenix (chat)

- Scott: no more box and tape work today; rear sensors stay as they are; acceptable as it stands. Task 20's floor
  parts and the rear re-aim are parked. Task 21 written: a live view from above of what the five sensors see, the
  finer recording on, one drive by radio; chat then draws a first map from the recording.

## 30 Dec, 16:50 (Code), Task 21

- `bench/sensor_view.py` (port 8082) now draws the robot from above with what the five sensors see, live; the big numbers are under /numbers.
- The finer recording is on for Scott's drives (10 rows a second): 14.8 % of a core instead of 10.6, 21 MB an hour instead of 14.4, by
  `bench/recording_cost.py` on the Pi with stand-in wheels. New in a row: `sn`, the sensor board's line number.
- Packs not metered before the drive, Scott's decision; last reading 15:28, 40.5 and 38.5 V.
- 17:00: one drive by radio recorded, 13:44, in the private folder `pi-2026-12-30-t21`; columns and numbers in `handoff/task21_from_code.md`.
- **LF stopped counting at 767 s of that drive** (both encoder channels silent). Cause, by Scott: the wheel came loose out of its attachment and the encoder
  lost its alignment; nothing broke. **No drive and no move until it is fastened, its encoder set again and checked wheels up** (328 counts a turn, both ways).
- Pi shut down properly for the night, records on the PC; both packs to the charger. Next: chat draws the map from the drive, robot off.

## 30 Dec, 17:35 Phoenix (chat)

- **First drive with the sonars recording:** 13 min 44 s by radio, ten rows a second, no line lost. Scott drove into
  the bedroom and back and laps of the kitchen, watching the live view from above on his phone; it showed the
  obstacles. LF came loose at the end (counts unusable after 750 s); Scott tightened it; a wheels-up count check
  (328 a turn both ways) is still due before the next drive.
- **First map drawn by chat from the recording** (picture in the media folder, not in this repo: it shows the
  house). Path from LR and RF only: 59.7 m driven, about 4000 degrees of turning in all. Over 45 seconds the echoes
  draw walls on both sides; over the whole drive the heading from the wheels drifts and rooms do not land on
  themselves. No setting of the track or of a wheel scale makes it sharp. So the next layer needs a heading sensor.
- About a third of all sensor lines held a false short reading, with the view open over Wi-Fi.

## 30 Dec, 18:05 Phoenix (Code), Task 22

- **The phone's browser works as a heading sensor on the chair:** about 60 readings a second, 0.01 degrees of drift in 45 s, five quick turns 1801 instead of 1800. Screen off or
  Chrome in the background stops it; it goes on by itself, the turn in between is lost. Not tried on the robot yet. `handoff/task22_from_code.md`, `bench/phone_heading/`.

## 30 Dec, 18:15 Phoenix (chat)

- **The phone's browser works as a heading sensor (Task 22, chair test):** a page of our own in Chrome, nothing
  installed, 60 readings a second; five quick turns read 1801 of 1800 degrees; 0.2 degrees of drift in two minutes
  lying still. It stops with the screen off or Chrome in the background.
- Scott asked whether the node firmware is frozen: from the fleet side v2.17a is the baseline (two days of driving,
  no nuisance stop). Open on the node side: request 020 and the brownout resets. To be tagged by the node chat when
  he next opens it.
- Task 23 written for the next session: the heading into the recording, LF count check, then one closed route
  (start mark, dogleg, four kitchen laps, back, half turn).

## 30 Dec, 18:20 Phoenix (Code), Task 23 Part A

- The phone's heading goes into each finer row (`y`) and into the view from above; the page comes from the fleet program at port 8443. **Recorded and shown only.** Built and tried on the
  PC, not yet on the Pi or with the real phone. Parts B and C wait for Scott's next session. `handoff/task23_from_code.md`.

## 30 Dec, 18:40 Phoenix (Code), Task 23 done

- **Closed route driven by radio with the phone on the crate:** four laps to the right, 46 m. The phone's heading ended at 1082 degrees where 1080 was due; the wheels' own said 1214. Heading known in
  1771 of 1772 rows. Recording in the private folder `pi-2026-12-30-t23`, numbers in `handoff/task23_from_code.md`.
- LF's turn of 328 counts by hand and the packs' readings were skipped by Scott's decision; LF counted to the end.
- The phone's Wi-Fi traffic raises the sensors' false short readings, standing still from about 15 % of the lines to about 50; the page now sends four times a second, which helps a little at best.
- By Scott's eye the robot ended within a couple of inches of the mark and a degree or so of its direction; the reckoned place was 0.9 m off (2 % of the way). Pi shut down properly for the night, records on
  the PC, packs to the charger. Last drive of the day; next is chat's map, robot off.

## 30 Dec, 18:55 Phoenix (chat)

- **Closed route with the phone's heading (Task 23): it works.** 2 min 57 s, 45.9 m, four kitchen laps to the
  right, back onto the mark. Phone heading at the end 1082 degrees for 1080 due; no gap, one row unknown.
- **Map drawn by chat from the same recording two ways** (picture in the media folder, not here): with the wheels'
  own heading the laps smear and the heading ends 108 degrees short; with the phone's gyro the four laps lie on
  each other as one rectangle, walls and island drawn, and the reckoned end is 0.94 m from the start over 45.9 m (2 %).
- Left to explain: that 0.94 m is distance error from the wheels (slip in the turns), not heading. False short
  sensor readings still 35 % of lines.
- Scott skipped the pack meter and the wheels-up count of LF: his decisions. LF kept pace with LR on the drive.

## 31 Dec, 09:50 Phoenix (chat)

- Plan for the net agreed with Scott: first behaviour is laps of the kitchen island clockwise; train on the
  workstation, the Pi runs the finished net; four stages (data, desk test on a held-back run, shadow mode on the
  Pi, then the net drives slowly under the stop rule). Heading input is source-neutral: phone now, a GY-521 on the
  Pi's I2C pins when it arrives, with one session running both to compare.
- Ordered by Scott: GY-521 three-pack (pre-soldered), a jumper kit, a Pi camera (Arducam OV5647, ribbon cable).
- Task 24 written: status screen on the phone's page, then a data session of closed clockwise runs.

## 31 Dec, 10:25 Phoenix (Code), Task 24 Part A

- The phone's page shows REC, laps, time, HEADING LOST with a beep, and sensor trouble; one button for Start and Stop; without an answer from the Pi for two minutes it stops by itself and lets the phone
  sleep. Built and tried on the PC, not yet on the Pi or the phone. `bench/runs.py` writes the list of runs. `handoff/task24_from_code.md`.

## 31 Dec, 11:35 Phoenix (Code), Task 24 done

- Nine runs driven by Scott and one from the evening before, in the private folder `net-data\2026-12-31\` with `runs.jsonl`: eight clockwise (two with recoveries), two counter-clockwise. Report:
  `handoff/task24_from_code.md`. Before training read there: rear sensors (Scott walks behind the robot), 11.5 s without heading in run 5, the phone that slipped in run 7.
- The Pi runs `ae5c8c9`; shut down properly at 11:33, power 0x0. Front pack about 40.3 V after the session (Scott's meter), rear not
  metered; both on the charger.
- Scott switches the transmitter on in LOW because it has to be, and drives in MIDDLE.

## 31 Dec, 12:05 Phoenix (chat)

- **Task 24 done:** status screen on the phone's page (with Stop, and stopping by itself after two minutes without
  the Pi); nine runs today plus last night's in the private folder `net-data\2026-12-31\` with `runs.jsonl`.
- **First net trained and tested at the desk by chat** (`net/prep.py`, `net/train.py`, `net/plot.py`; run as
  `python net/train.py <folder with the runs>`; needs numpy and scikit-learn). Trained on the lap part of seven
  clockwise runs (10,329 rows, 17 min), tested on the run of 11:02, which it never saw. Rear sensors left out
  (Scott walks behind the robot). Two layers of 24, under 1,000 numbers.
  - Net A, three front sonars and their last second: steering error 0.20 of full stick (always holding the average
    stick: 0.32), explains about half of the steering.
  - Net B, the same plus the turn rate: 0.13, about three quarters. Partly because the turn rate echoes the stick
    of a moment before; to be judged in shadow mode, not from this score.
  - Throttle: neither predicts it much better than the average. First drives by the net: fixed slow speed, net steers.
- Nothing has run on the Pi; no net has steered anything.

## 31 Dec, 14:05 Phoenix (Code), Task 25 Part A

- Shadow mode is built, not yet on the Pi: `hovernode_fleet/shadow.py` runs both nets beside each recording (`q` in the finer rows, three bars on the phone's page) and nothing steers by them.
  Setting `config/shadow.json`, nets `net/models/`, check `net/check.py`, judge `bench/shadow.py`. Chat's figures come out here too (0.20 and 0.13). `handoff/task25_from_code.md`.

## 31 Dec, 15:10 Phoenix (Code), Task 25 done

- Six shadow runs (three normal, three with recoveries) in the private folder, marked `shadow`; `net/train.py` leaves them out. Net A: steering error 0.19 to 0.24 on normal runs, it steers late. Net B: 0.14 to 0.16,
  but most of that is the echo in the turn rate; Code advises against letting B steer. No row came late; about 1 ms a row. `handoff/task25_from_code.md`.
- The Pi runs `0297b80`; shut down properly at 14:59, power 0x0.
- The rear right sensor had been bumped out of its place, probably against the charging place; set back by Scott about 14:16.
- No net has steered anything.
- Packs after the session (Scott's meter): front 40.3 V, rear 37.9 V. The rear is the weaker one again and under the 38 V needed to start: charge before the next session, and meter both before and after it.

## 31 Dec, 15:30 Phoenix (chat)

- **Shadow mode done (Task 25):** six runs; the nets cost the Pi about 1 ms a row, no row late. Net A follows the
  course but steers 0.4 to 0.6 s late (0.19 to 0.24). Net B's score is mostly the echo of Scott's stick in the turn
  rate (a straight line from the turn rate alone does as well): it will not steer.
- **Chat retrained at the desk on the shadow runs:** the middle of 3 rows and aiming at the stick 0.5 s ahead takes
  the lateness away (0.0 s) at the same error (0.21, 0.23, 0.18 on the three normal shadow runs). That is net A2.
- Task 26 written: A2 exported; a mode in which a net may steer at a fixed 0.20 m/s, a few seconds at a time, under
  the stop rule and Scott's handover switch; wheels up first, then short stretches on the floor.
- Packs after the session: front 40.3 V, rear 37.9 V. Rear sensor right was bumped before the first shadow run.

## 31 Dec, 15:35 Phoenix (Code, Task 26 Parts A and B at the desk)

- **Net A2 is exported** and rides along beside A and B; not late any more (0 to 0.2 s). Figures as chat's, but for the chance of the training.
- **The mode in which A2 may steer is built** (`hovernode_fleet/pilot.py`, `config/pilot.json`): 0.20 m/s forward, 10 s at first, off at every start; then Scott's handover switch starts and ends each stretch.
  Tried against stand-ins only. **No net has steered the real robot yet, and the Pi does not have this version yet.**
- The mix gives the same wheel speeds as Scott's recorded sticks did: wheels up is skipped, as Scott wished. First stretch: 3 s, in the open.
- **Open, for chat and Scott:** at "how close" 30 cm the stop rule would have ended a stretch 7 to 25 times in each recording of Scott's own laps. A whole lap will probably not finish.
- Before Part C: packs charged (rear read 37.9 V), a pull and a restart on Scott's yes.
- **Addition 2 (Code, 15:48):** in the net mode only, the stop rule now stands at 20 cm ahead and 10 cm at the two outer front sensors (`config/pilot.json`, found with `bench/stops.py`). Straight moves keep 30. Full 0.20 m/s along the
  long side. Half of the ends left on Scott's laps are a front left "no answer", about once in six laps.
- **First steering by a net on the floor (Code, 16:05):** 29 stretches of 3 s, 12.5 m, 20 to the time limit, 8 ended by the stop rule (3 on false readings), 1 taken over. The last eleven in a row with no stick touched. Scott wants 10 s next.
  The Pi runs this version since 15:49. 51 rows of corrections so far.
- **Second session, up to 10 s (Code, 16:20):** 27 stretches, three laps, 31.9 m by the net; best piece 7.5 m in four stretches with no stick touched. It fails at the same two tight corners in each lap (20 to 92 and 286 to 12 degrees): it steers
  less than Scott there, and the fixed 0.20 m/s does not let it turn on the spot. 435 rows of corrections. Proposal to chat in the report: slower in tight turns.
- **Third session, limit 60 s (Code, 16:42):** 20 stretches, 40.0 m, the longest 27 s and 5.3 m. All in all 76 stretches, 84 m, 978 rows of corrections (487 with a stick moved). The same two corners fail each time. Data in the private folder
  `net-data/2026-12-31-task26`. **The Pi is off since 16:40;** the packs go on the charger. **Next: chat** decides on slowing down in tight turns and trains the next net.

## 31 Dec, 17:15 Phoenix (chat)

- **A net steered the robot for the first time (Task 26): 76 stretches, 84 m,** net A2 (three front sonars only),
  fixed 0.20 m/s, Scott's handover switch as the control. Straights and the easier corners go by themselves, up to
  36 s and 7 m without a stick touched. The same two tight corners fail every lap (20 to 92 and 286 to 12 degrees).
- Causes (Code, checked by chat at the desk): the net steers about two thirds of Scott's stick in hard turns
  whatever the training, and at a fixed speed the robot cannot turn on the spot as he does.
- Task 27 written: speed falls with the steering (0 at 0.8), the net's steering times 1.3, and net A3 with his
  driving from Task 26 added (978 correction rows among them). Four settings to compare on the floor.
- For later: heading within the lap as an input, once the gyro chip is wired to the Pi.

## 31 Dec, 18:00 Phoenix (chat)

- **Scott calls chassis 1 a success at this point.** Floor work is tabled until the gyro chips, jumpers and
  camera arrive. **Task 27 is written and not started.**
- **Task 28 written:** a mile marker. Code commits, runs the tests at the desk, tags and pushes. Nothing on the Pi.
- **Two new sessions start from papers chat wrote:** a video session (its brief is in the shared media folder,
  not in Git) and a chassis 2 design session (`chassis/chassis-02/BRIEF.md`).
- **Who asks whom, proposed by chat:** the newest chassis session holds the big picture and asks the fleet side
  in numbered files (`chassis/chassis-02/requests-to-fleet/`); the fleet side asks the node side as before.
  skid4 stays with this chat as the software testbed.
- **Still needed for the video:** the net steering on camera. Not filmed yet.

## 31 Dec, evening: mile marker (Code, Task 28)

- **Commit `37a1985`, tag `skid4-net-steers-2026-12-31`,** both on GitHub. Tests at the desk: 1262 passed, 3 skipped.
- **Floor work tabled until parts arrive. Task 27 written, not started.** The Pi is off.
- Packs after Task 26: front 40 V, rear 38 V.
- The private data folder (572 files, 194 MB without the Python packages) has one copy only, on the workstation:
  listed in `handoff/task28_from_code.md`. Proposal: a second copy on another drive.

## 31 Dec, 18:30 Phoenix (chat)

- **The private data folder stays at one copy. Scott's decision, not to be asked again:** the learning was in
  the workflow and the hardware; the recordings can be made again.
- The video session is running from its brief. The chassis 2 session starts from `chassis/chassis-02/BRIEF.md`.
- **This side is idle until the parts arrive or Scott wants to drive.** Waiting, in order: film the net
  steering (the video needs it), Task 27, then the gyro chip and the camera.

## 1 Jan 2027, 10:10 Phoenix (chat)

- **Filming day.** The video's rough cut exists; the shot still missing is the net steering. Task 27 goes to
  Code with Addition 1: short comparison, then film with the best setting; yesterday's A2 stays one tap away.
- Scott will ride the crate by radio as the last clip. The Pi moves nothing then; all three switches off.
- Scott's plan: publish the video as it stands, with the gyro chip and camera named as coming; a second video later.
- **Next for chat after the session:** the fleet side's parts list for the video, and a request to the node
  chat for theirs.

## 1 Jan 2027, morning (Code, Task 27, desk part)

- **Built and tested, not yet on the Pi:** slower in turns (none at a steering of 0.8: it turns on the spot), steering x1 / x1.15 / x1.3, net A3; chosen on the
  page between stretches. Every start of the program begins as on 31 December, and one button brings that back. 1305 tests passed.
- A3 has the same 19,655 rows as chat's. It steers no harder than A2 in tight turns.
- In a turn on the spot nothing watches the sides or the rear corners. The stop distances are as they were.
- **Next:** pull and restart on the Pi on Scott's yes, then the comparison, the film, the ride.

## 1 Jan 2027, 10:45 (Code, Task 27, floor part)

- **The comparison did not take place.** 16 stretches, 21.6 m, all with the setting of 31 December; the two corners 0 of 4 alone. **Slower in turns, the
  firmer steering and net A3 are on the Pi, tested at the desk, and not tried on the floor.**
- Scott rode it, by radio: 12 s, 2.7 m at 10:32:36. No fault; the wheels pushed two to three times as hard, and it hardly steered.
- The list of stretches by the clock, for the film, is in `handoff/task27_from_code.md`.
- **The Pi is off since 10:43.** Its program is that of Task 27 (`60f2e55`). Data in the private folder `net-data/2027-01-01-task27`.
- **Next: chat** decides whether the new settings get a lap before the parts come.
