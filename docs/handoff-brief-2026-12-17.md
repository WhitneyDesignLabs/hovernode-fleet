# hovernode-fleet: handoff brief for the new session

Written 2026-12-17 16:10 Phoenix by the chat session that runs the node project, for a new chat session that will
run the fleet project with Scott. Read this once, then read `NODE-INTERFACE.md` (version 2). Those two files are
all you need from the node side.

## What this project is
Scott builds "nodes": one salvaged hoverboard hub motor, a RioRand controller, an ESP32-S3 and an optical
encoder. A node holds the speed it is told, brakes, watches for faults, and stops by itself if its commander
goes quiet. A machine is several nodes. The first machine is `skid4`, a four-wheel skid-steer yard robot driven
by a FlySky radio.

**hovernode-fleet is the program upstream of the nodes** (Scott calls it the mother brain): it knows every node
and the machine's layout, shows them on one page, configures them, and later drives them.

## Decisions already made (Scott, 17 Dec). Do not reopen without a reason.
- Its own Git repo, `hovernode-fleet`, and its own chat session. Not created yet: that is your first job.
- First brain: a Raspberry Pi 3B Scott owns. First link: USB serial, one port per node. CAN comes later and
  must carry the same logical messages, so keep the transport behind one seam.
- No cap on node count in the design. Test with four.
- **First goal: watch and configure the nodes while the FlySky still drives them directly.** The brain driving
  wheels happens on the bench only until Scott says otherwise.
- Faces Scott has asked for, in his order of interest: one web page showing all nodes laid out like the machine
  (front at the top) with a simple moving-wheel graphic per node; an MCP server so Claude in chat can read and
  test nodes; autonomy much later. The MCP server is a face of the fleet program, never a door into a node.
- Lab Wi-Fi for nodes (with the node's own access point as fallback) is a wanted node feature that does not
  exist yet. Do not design around it.

## The boundary: one file
`NODE-INTERFACE.md` in the node repo is the contract. It is versioned (version 2 matches firmware v2.8-t82).
- Only the node side changes it, in the same commit as the firmware change.
- **The fleet side never edits node firmware or that file.** When you need something from a node, write it down
  as a numbered request in the fleet repo (`requests-to-node/001-<topic>.md`: what you need, why, what you do
  meanwhile). Scott carries it to the node session.
- Eleven interface ideas are already on file (node repo, `handoff/task81_from_code.md`). Done in v2.8: watchdog
  fed by motion only, `id` command, fault and stop codes in status, harmless settings no longer stop a driving
  wheel. **Held back on purpose until you have real use to argue from:** one set-speed-and-status exchange,
  sequence numbers and checksums, a machine-sign speed command, a ramp on `v`, bus addressing, the CAN frame set.

## What a controller must get right (the short list; the interface file has the detail)
1. **Watchdog.** In serial mode a wheel stops 1 s after the last `k` or motion command. Status polls do not
   keep it alive. Tie your keep-alive to the health of whatever decides the speed, never to a polling thread.
2. **One commander at a time.** A node in radio mode ignores serial motion commands. In serial mode it does not
   read the radio's enable switch: only `x`, `brake on` and the battery plug always stop it.
3. **Signs.** `v` takes the raw wire sign. `fwd_dir` is applied only for the knob, the radio and the node's page.
   Left and right wheels need opposite signs to roll the machine forward; the conversion is yours. The `fwd_dir`
   values on the chips today are a first guess, not yet checked on motors.
4. **Torn lines.** The node drops text mid-line when its USB buffer is full: 15 of 141 `s` lines in Task 83 at
   10 polls a second with the loop running. Parse every line against its full pattern and discard misfits; a
   torn line has already lost a minus sign once. Prefer the periodic `R` lines, which were all whole.
5. **Open the port with DTR and RTS low**, or closing it resets the chip. Proven on Windows only; check it on
   the Pi first thing.
6. **Limits at boot:** duty cap 13 %, closed-loop limit 3 turns/s. Leave them alone.
7. **The setup Wi-Fi password** appears in `cfg export`, `cfg get wifi_pass` and at setup-mode start. It must
   never reach a log, a report, Git or chat.

## What exists today
| Thing | State |
|---|---|
| Firmware | v2.8-t82 on five chips |
| S3-02 (chip id ends EF:FC) | On the breadboard, wired to a real motor. The only node that turns a wheel today |
| S3-01 BD:30 = LF, S3-03 5C:74 = RF, S3-04 96:54 = LR, S3-05 13:CC = RR | Machine `skid4`. Flashed, saved ready for a real wheel, headers soldered, waiting for circuit boards |
| Circuit boards (v1D) | 20 ordered, in transit. Scott's aim is four working nodes the day they land |
| `mock_node.py` | An HTTP-only stand-in for a node's page. No serial side, so no watchdog and no `id` |
| Simulated wheel | Built into the firmware (`sim`, `inject`): a bare chip on USB behaves like a node with a motor. Interface file section 10 |
| Radio | FlySky FS-i6X and FS-iA6B. The receiver cannot signal a dead transmitter; the node stops after 3 s of frozen frames. A better receiver (FS-A8S) is on order |

Because the four chips are going onto boards, you may get fewer bare chips than you would like. Start on a
serial stand-in of your own (write it against the interface file's real examples) and whichever real chip Scott
can spare on USB with the simulated wheel on.

## Where things are (Scott's PC, `C:\Users\homet\Documents`)
- Node workshop repo: `CNC-fusion-bridge`, folder `projects/hoverboard-node/`, branch `node-fw-v2`
  (GitHub: WhitneyDesignLabs/prompt-to-product). Read `STATE.md` there for the node project's current state.
  Read-only for you.
- `projects/hoverboard-node/NODE-INTERFACE.md`: the contract.
- `projects/hoverboard-node/firmware/node-fw-v2/`: source, tools, logs. `node-test/node_log.py` and
  `node_serial` are the node side's own serial tools; look at how they open ports and send `k`.
- Public release repo: `hoverboard-motor-node`. Curated export; nobody edits it directly.
- New: `hovernode-fleet` beside them.

## How Scott works (this matters as much as the code)
- He states the goal; chat writes a **written directive** for local Claude Code; he tells Code "run task N";
  Code writes a handback that chat reads from disk. No loose "tell Code this" lists.
- Hands-on walkthroughs go one step at a time. Questions in plain text, not pop-up choices.
- When Code needs him at hardware it sounds a chime and waits; no timed waits.
- **Before building anything, check whether something that fits already exists.** For a fleet of serial devices
  with a web view there are existing tools worth weighing first (for example a robot middleware, a small
  dashboard framework, an existing MCP serial bridge). Say what you looked at and why you did or did not use it.
- Pictures you make and photos he sends go into the project's media folder as you go, for a later video.
  He sends photos, not video, into chat.
- Safety stance, his words: a yard robot, "nothing that could injure anybody"; real safety, but not a blocker.
  Stop and ask before anything physical or hard to undo.
- Number tasks from 1 in the fleet repo with their own `handoff/` folder. One active task per project.

## A sensible first session
1. Create the repo with a one-page `STATE.md` in the style of the node project's.
2. Read the contract; list what the first goal needs from it and what it cannot yet give.
3. Survey existing software, then choose the stack with Scott.
4. Bring up the Pi 3B and prove the port-opening rule and one `id` exchange with a real chip.
5. First useful thing on screen: four nodes found by `id`, shown by position, with live speed.
