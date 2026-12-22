# hovernode-fleet: where we are (read this first)

Last updated: 2026-12-21 18:10 Phoenix, by Code (end of Task 8). Whoever finishes a task updates
this page in the same commit. Keep it to one page.

## What this is
The program upstream of Scott's HoverNode wheel nodes (the "mother brain"). It knows every node and the
machine's layout, shows them on one page, configures them, and later drives them. First machine: `skid4`, a
four-wheel skid-steer yard robot driven directly by a FlySky radio.

## The boundary with the node project
- The contract is one file in the node repo: `CNC-fusion-bridge/projects/hoverboard-node/NODE-INTERFACE.md`
  (version 5, firmware v2.12b-t91, frozen for phase 1). Read-only for this project.
- This project never edits node firmware or that file. What we need from a node goes in
  `requests-to-node/NNN-<topic>.md` (what, why, what we do meanwhile). Scott carries it to the node session.
- Origin of this project: `docs/handoff-brief-2026-12-17.md`.

## How work moves
1. Scott tells chat the goal. Chat writes `handoff/taskNN_to_code.md`.
2. Scott tells Code "run task NN".
3. Code writes `handoff/taskNN_from_code.md` and commits. Chat reads it from disk.
Next task number: **9**. One active task at a time.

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
| Pi 3B (`fleet-brain`) | Up. `ssh fleet-brain` (user `pi`, key only, in `dialout`), 192.168.1.14 by DHCP, Pi OS Lite 64-bit 2026-12-16 (trixie), Python 3.13.5. Repo cloned at `/home/pi/hovernode-fleet` with a `.venv` (pinned `requirements.txt`, 126 MB); deploy by `git pull`, then `sudo systemctl restart hovernode-fleet`. **`hovernode-fleet.service` enabled** (real nodes, page on 8080, logs and event log in `/home/pi/fleet-data/`; `deploy/README.md`); stand-ins unit installed, not enabled. Power 0x0 in Tasks 1 to 4 and all of Task 5 except one USB over-current on 20 Dec 17:08 (0x50000 until a power cycle); Scott has seen brownouts before: read it at the start and end of every task. USB ports by wheel (Scott's layout): LF `1-1.2`, LR `1-1.3`, RF `1-1.4`, RR `1-1.5` |
| S3-02 (chip id ends EF:FC) | Breadboard, real motor, battery out. **Off the Pi since Task 5** (on its USB in Tasks 2 to 4; now v2.12b-t91, unlock=1, per the node side). In Task 4 it was at boot=13 (no restart in Tasks 3 and 4; 37.4 h since its last restart on 19 Dec), `side=left`, serial mode, sim off, loop off, settings untouched (nothing saved); last stop 13 (settings changed), 2 stops since boot. FlySky receiver wired to it |
| S3-01 LF, S3-03 RF, S3-04 LR, S3-05 RR | Bare boards in sleds, v2.12b-t91, machine `skid4`, serial, locked, names and positions saved by the node side; each confirmed by Identify (Task 5). Waiting for circuit boards. LF (cable A) and RR (long cable) on the Pi at the end of Task 5; only two of Scott's cables carry data, four new ones coming |

## Stack
Chosen 17 Dec: our own Python core (`hovernode_fleet/`, pyserial), NiceGUI page (trial passed in Task 3: 134 s
install, 75 MB, 18 % of one core with five nodes). Stand-ins in `hovernode_fleet/standin/`.
MCP face (Task 6): `faces/fleet_mcp.py`, stdio server `hovernode-fleet` on Scott's PC (C:\Python314, mcp 2.3),
reading JSON routes `/api/fleet/*` on the service (`hovernode_fleet/api.py`). Tools: fleet_status, node_events,
transmitter, pi_health, identify (gone with --read-only). No tool can move a wheel or takes a raw line.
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

