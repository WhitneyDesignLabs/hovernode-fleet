# Task 7 report: why chips did not attach, the fixes, usb_ports, and the echo (closed as it stands)

Code, 2026-12-21 14:15 Phoenix. Closed by chat's Task 8 at what is done: Part D stopped after one replug, Part E
not run. The evidence and options are in `handoff/task07_usb_problem.md`; this report does not repeat them all.
No motion command, no `k`, and nothing was saved on any chip.

## Summary
- **A1 to A3: the Pi's USB host, not the chips or the program.**
  - At 11:39:48 the Pi's `dwc_otg` controller started timing out ("FSM NP transfer"), and from then on Linux
    did not hear the hub's port changes.
  - The hub had LR and RR connected and LF gone. Linux still had LF "attached" with its endpoint stalling, so
    the program saw silence, not an error.
  - It happened twice more: 12:01:50 (all four chips and the Ethernet, nobody touching) and 12:54 (every port
    failing with -71, with `fiq_fsm_mask=0xe` in). A Pi restart cleared it each time.
- **Part B done, all with tests:**
  - every open runs in its own thread, and each chip's handling is fenced;
  - failed attaches retry with backoff, one event per reason;
  - "Permission denied" on a new port is retried and shown;
  - 10 s with nothing from an attached chip is a dead link;
  - a chip seen but not attached stays on the page and in the MCP face with the reason.
- **Part C done:** `usb_ports` shows, per wheel port, Linux's view, the hub's own port status and the
  controller's timeouts. It tells "Linux stopped hearing the hub" from "Linux hears it but cannot set the chip up".
- **Part D:** both fixes are installed and measured where possible:
  - Real plug-in: LF bounced 3 times at 12:54 and had 0 echoes in 3 attaches.
  - At Pi start, with the udev rule: 4 of 4 chips at 12:46, 2 of 4 at 13:36. Each was one garbled piece of
    the chip's own boot text, at most one 64-byte USB packet, and came during the udev rule's own `stty`
    open.
  - Stopped after round 1 because the replug wedged the bus.
- **Part E:** not run. All four chips do come back by themselves after a Pi restart: 11:53, 12:37, 12:45 and
  13:36, each time in its own port.
- 266 tests on the PC and the Pi. Power 0x0 at every reading.

## Part A: the answers, with the evidence (saved in `/home/pi/fleet-data/task07/`)
**1. Did the Pi see all four?** No. At 11:46 Linux had LF (1-1.2) and RF (1-1.4) only. The hub's own port status
(`lsusb -v`, saved as `hub_status.txt`) said:

| Hub port | Status | Change flag |
|---|---|---|
| 3 (LR) | connected | C_CONNECT pending |
| 5 (RR) | connected | C_CONNECT pending |
| 2 (LF) | nothing connected | C_CONNECT pending |

The kernel had logged nothing for ports 3 and 5 since RR's old cable came out at 11:39:48. Scott's replug of
pink at 11:43 changed the hub's state and still produced no kernel line.

**2. Why weren't they served?**
- The kernel never processed the hub's status changes after the burst of 474 "Timed out waiting for FSM NP
  transfer to complete" at 11:38 to 11:39 (`dmesg.txt`). The trickle of about 12 a minute continued.
- The program's scan thread was alive and its two reader threads were in `poll`. It held exactly LF's and RF's
  ttys.
- None of the program-side suspects caused it:
  - no port number was reused;
  - the permission race was real but harmless: RF's open was refused at 11:39:45.705 and succeeded 1 s later.

**3. Why did LF go silent without "link lost"?**
- Linux kept LF's device although the hub said it was gone. usbmon over 10 s (`usbmon_10s.txt`) showed
  device 6 (LF):
  - bulk IN stalled (-32) 23 times;
  - clear-halt on endpoint 0 stalled (18 of 19);
  - reads were otherwise killed and resubmitted about 30 times a second.
- No error ever reached the tty. The program got silence, which it now treats as a dead link after 10 s.

## Part B: what changed (commit `4d21feb`)
- **`fleet.py`:**
  - `scan_once` fences each chip, and starts each link with `open_first`, so the open runs in the link's
    thread and a slow or stuck port never holds up the scan.
  - `_ended` sorts a finished link into: open failed, no whole line, or worked and was lost (retried at once).
  - `_failed` keeps `attach_error` and `attach_tries` on the node, retries at 1, 2, 4 … 30 s, and writes one
    event per new reason (plus try 10 and every 50th).
- **`node.py`:**
  - `DEAD_S = 10`: nothing for 10 s raises "dead link …", which closes the link, writes an event, and the scan
    picks the chip up again.
  - Nothing is sent until one whole known line has arrived.
  - A `# ? <line>` for a line this program never sent becomes an event, and the node's `echoes` count rises.
    The text goes through the password filter.
- **Page and MCP:** "NOT ATTACHED: <reason> (try n)" in place of DISCONNECTED when a chip is seen but not
  attached. A count "got input not sent".
- **Tests:** `tests/test_task07.py`, one or more per property:
  - six chips at once attach in under 3 s;
  - Permission denied twice, then attached, with the event;
  - a transport that cannot be made, and an open that always fails, never stop the good chip;
  - the same error 20 times gives 2 events;
  - a silent node is closed and picked up again;
  - 10 s is the default.

## Part C: `usb_ports` (route `/api/fleet/usb_ports`, MCP tool `usb_ports`)
- **One line per wheel port**, in Scott's order:
  - what Linux sees (nothing, an Espressif chip with its id and tty, or something else);
  - what the hub reports (connected, enabled, a change Linux has not taken);
  - the program's state for that chip.
- **Also listed:** Espressif chips outside the four ports, known chips not on USB now, and the controller's
  timeouts since boot.
- **Two warnings:**
  - LINUX IS FAILING TO SET UP THE CHIP(S), from the kernel's -71 / "not accepting address" lines in the last
    2 min;
  - THE HUB AND LINUX DISAGREE, when the hub reports something Linux has not taken and Linux is not even
    trying.
- **The hub's view needs `deploy/60-hovernode-hub.rules`** (group dialout may read the onboard hub's port
  status, the request `lsusb -v` makes), installed on the Pi. Without it the tool says so and still answers.
- **Tested** against the 11:46 state and the 12:54 state.

## Part D: the echo
- **Installed:**
  - `deploy/60-hovernode-serial.rules` runs `stty raw -echo` when Linux makes a chip's port;
  - the Linux transport opens the port directly, sets it raw with echo off before the first read, never writes
    DTR or RTS, and notes whether echo was already off;
  - nothing is sent until a whole known line has come.
- **What was measured:**

| When | Opens | Echo was already off at the program's open | Node got input it was not sent |
|---|---|---|---|
| Pi start 12:46 (rule in) | 4 | 4 | **4** (one garbled piece of boot text each) |
| Pi start 13:36 (rule in) | 4 | 4 | **2** |
| Real replug of LF, 12:54 (three bounces) | 3 | 3 | **0** |

- **What I read from it:**
  - The chip's USB serial holds its last unread packet (at most 64 bytes) until someone opens the port. The
    first opener after the port appears gets that packet echoed if echo is still on when it arrives.
  - With the rule, the first opener is `stty` itself, and at a Pi start the chips have been running for
    seconds, so a packet is waiting.
  - At a replug the chip starts with the cable, and the rule seems to get there before the chip prints.
  - From Linux's side the window cannot be closed fully. Request 005 (the node ignoring its own output as input)
    remains the real fix.
- Stopped after one round, as above. The other 19 rounds are Task 8 Part B4.

## Power (`vcgencmd get_throttled`)
0x0 at 11:45, 11:48, before each restart (11:52, 12:45, 13:35) and after each (11:54, 12:40, 12:46, 13:37),
and at 13:44.

## What I would question
- **Leaving the udev rule in.** It moved the Pi-start echo into `stty` rather than removing it. It may help on
  replugs (0 of 3), but that is too few to say. Task 8's replugs will count it; if they show no difference, I
  would take the rule out and keep the program's own raw open.
- **The page and chat still show a wedged bus as "not on USB now".** Only `usb_ports` explains why. Part of
  `fleet_status` could carry a one-line warning when the controller is failing.
- **The MCP face's hub view gives group dialout write access to the hub's device node.** That could reset the
  hub, Ethernet included. The program only issues GET_STATUS.
