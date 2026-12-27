# Task 11: the Pi goes on the robot. First attach, wheels up; watch and record a drive; what a Pi restart does

Written by chat 2026-12-26 16:00 Phoenix. Read `STATE.md`, `handoff/task10_from_code.md` and the node side's
`replies-to-fleet/reply-008-handover-2026-12-26.md` first. This is the first time this code reads a real
version 7 chip, and the first time the Pi sits on the robot.

**The fleet program sends no motion command in this task. The service stays WITHOUT `--drive`. The handover
switch on the transmitter stays OFF throughout (request 005). Nothing is saved on any chip. Firmware and
node settings are not ours to change.**

## The bench
skid4, upside down, all four wheels off the ground, and it stays that way for the whole task. Four v1D
nodes, each with its own buck fed from its motor controller's terminals. Two battery packs (front pair, rear
pair). One FS-A8S receiver, powered from the LEFT FRONT board only. Chips: LF S3-01 (BD:30), RF S3-03 (5C:74),
LR S3-04 (96:54), RR S3-05 (13:CC), v2.14a-t104, interface 7, mode ibus, locked, `speed_max 2`.
Pi ports and cables (Scott's labels): LF black, LR rose, RF orange, RR pink; ports as in
`chassis/chassis-01-skid4-crate/README.md`. The Pi runs from an Anker power bank (USB-A to micro-USB) and
keeps its Ethernet cable. The spare chip S3-02 stays off the robot and off the Pi.

## Rules for the bench
- Chime every time you start waiting on Scott. No timed waits. One instruction at a time, in his labels.
- Nobody on the robot, nothing in the wheels, hands clear before any step that plugs, unplugs or powers.
- If a wheel moves that was not asked to: both battery plugs out, stop the task, record what the event
  record shows, hand back.
- If `stop=22` (a hang) is seen at any port open: record the node, the time after the open and the lines
  around it. The node side has asked to be told.
- The Wi-Fi password and any changed setup password never reach a log, a report, Git or chat.

## Part A: move the Pi (both battery plugs OUT)
1. Ask Scott: "Are both battery plugs out of the robot?" Wait for yes.
2. **First real use of the page's "Shut the Pi down".** Scott presses it and confirms. You watch: the service
   stops cleanly, the Pi halts. Tell him when the green light has stopped and the power can come off. If the
   button does not do it, shut the Pi down yourself over SSH and report what failed.
3. Scott moves the Pi to the robot: Ethernet in, no chip cables yet, then the power bank. Confirm: back on
   the network at the same address or say the new one; service up; power flag 0x0 (the old 0x50000 was held
   since 24 Dec and a power cycle clears it); `dwc_otg.speed=1` still in force.

## Part B: first attach, chips on the Pi's power (both battery plugs still OUT)
The USB cable carries 5 V, so a chip with no battery will start from the Pi. That is the order the power rule
asks for: every chip up first, batteries last.
1. One chip at a time, LF first, then RF, LR, RR. After each plug-in record: the `id` line (expect v2.14a-t104,
   interface 7, machine skid4, the right position), `boot=` and `rst=`, the stop list read whole (how many
   entries, any old code 22 shown without a mark), any `stop=22`, any echo ("input not sent"), the port it
   landed in against Scott's layout, the hub's over-current counts and the Pi's power flag.
2. With all four in: four live in the right places on the page, the transmitter panel, the frozen-stop line
   (expect off, 0), "limit in force 13, saved 30". Screenshot the page into the media folder.
3. Ask Scott and record: is the receiver's light on with the batteries out? (It takes its 5 V from the LF
   board; we do not know whether USB power alone reaches it.)
4. Power bank check: the power flag after five minutes with four chips on it.

## Part C: batteries in, with every chip already up
1. Transmitter on, sticks neutral, enable OFF, speed range low, handover OFF. Confirm the page sees it (or
   say that it cannot yet, if the receiver has no power).
2. Scott plugs in the front battery, then the rear. After each: did any wheel move (his word); did any chip
   restart (`boot=`, `rst=`, uptime carried on); the power flag.
3. Enable on at neutral. Expect armed, "limit in force" changing to 30, no stop.

## Part D: watch and record a drive, wheels up
1. Start a recording. Scott drives from the transmitter: forward, reverse, a pivot each way, in each of the
   three ranges, about three minutes in all, then a held full stick for 15 s (the frozen rule is off on these
   chips; it must keep running). Stop the recording.
2. Report: lines lost or misfit per node, torn lines, the `recordings` summary (duration, top speed per
   wheel, stops), the file's size, and whether any dead-encoder mark was raised (none is expected; RR has a
   new drum; say what its counts looked like).
3. Anything the page showed that Scott's eyes disagreed with.

## Part E: what unplugging, a service restart and a Pi restart do to a powered robot
This is the question in request 008.2 and the reason for the power rule's "no Pi restart with a battery in".
It is tested here on purpose, wheels up, enable OFF, handover OFF, hands clear, and **each step only after
Scott's "go"**.
1. **Unplug and replug one chip's USB (LF, then RR), three times each, batteries in.** Did the chip restart
   (uptime carried on means it ran through on its buck)? Did the wheel move? Echo? `stop=22`?
2. **Restart the fleet service once.** Same questions for all four.
3. **"Restart the Pi" from the page, once** (its first real use). Same questions for all four, and how long
   until four are live again.
4. **Pull the power bank's cable from the Pi and put it back, once.** Same questions.
5. One line of conclusion for each: may it be done on a powered robot with wheels on the ground, yes or no,
   and on what evidence. If any wheel moved in any of these, the answer for that step is no, and say so first
   in the report.
6. Finish: enable off, transmitter left on until both battery plugs are out, then transmitter off.

## Part F: Wi-Fi (after the bench; batteries OUT)
The robot cannot drag a network cable. The Pi 3B's own Wi-Fi is not on its USB bus, so `speed=1` does not
slow it.
1. **Scott types the Wi-Fi password himself, in his own terminal window, not in yours**: tell him, one step
   at a time, how to open a window on the workstation, connect to the Pi and run the network tool
   (`sudo nmtui`, or what this OS release provides; check first). You do not see the password and do not ask
   for it.
2. Keep Ethernet working as well. Report the Wi-Fi address. Scott keeps DHCP: do not set a fixed address.
   Find a name that follows the Pi instead (`fleet-brain.local` from the workstation, if it resolves), and
   if it does, point the MCP face's registration and the README at the name. If it does not, say so and give
   the address; chat and Scott decide.
3. With the Ethernet cable pulled: the page, `fleet_status` and a 60 s recording of four idle nodes
   (batteries out, chips on the Pi's power). Report the page's response time and any lost lines, against the
   same on Ethernet.
4. Signal strength where the robot sits now. The transmitter is also 2.4 GHz: with it switched on beside
   the Pi, any change in lost lines or response time.

## Handback: `handoff/task11_from_code.md`
Each part with what the nodes said and what Scott saw; the five conclusions of Part E first; how the Pi and
the service were left (power source, network, drive off); what you would question. Commit and push.
