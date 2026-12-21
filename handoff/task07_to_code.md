# Task 7: three of four chips do not attach after real plug-ins. Find out why, fix it, close the echo

Written by chat 2026-12-21 11:50 Phoenix. Read `STATE.md` and `handoff/task06_from_code.md` first. Firmware is
frozen (v2.12b-t91, interface 5); nothing here changes a node. **No motion command, no `k`, nothing saved.**

## What happened (chat watched it through the MCP tools)
Scott has four new USB-C cables, labelled at both ends: LF black, LR rose, RF orange, RR pink, each in its own
Pi port by his layout. He swapped the two old cables out and plugged all four chips in within about two
minutes, around 11:38 to 11:40. All four chips have power (blue lights). What the fleet program shows:

| Wheel | What chat saw |
|---|---|
| RF | 11:39:45 `could not open: [Errno 13] Permission denied: '/dev/ttyACM2'`; attached at 11:39:46; live since. First reply was `# ? # BOOT node-fw-vid` (the echo, on a real plug-in). `other 4` |
| LF | link lost and detached 11:38:39 (old cable out); attached 11:39:03, `boot=1 rst=POWERON up 2 s`; last line about 11:40:01 at `up 62 s`; **then silent, no "link lost", still shown as attached, STALE for minutes.** `other 4` |
| RR | link lost and detached 11:39:48; **never attached again**, including after Scott unplugged and replugged the pink cable at the Pi end at about 11:43 |
| LR | **never appeared at all** |

`pi_health` throughout: power 0x0, load low, service up since 09:08:46 (not restarted).

**Do not unplug, replug or restart anything before you have looked.** The state as it stands is the evidence.

## Part A: look first
On the Pi, as it is: `lsusb -t`, the by-id links, `dmesg` since 11:35, which ttyACM belongs to which chip, the
service's log from 11:35, the program's threads and open files (which ttys it holds), and whether a plain read
of LF's port from outside the program would show lines (do not open a port the program holds; check with what
the kernel and the program already tell you). Answer plainly:
1. Does the Pi see all four chips on USB? If not, which, and what does the kernel say?
2. For each chip the Pi sees but the program does not serve: why? Suspects from here: the attach loop blocked
   or dead after an error; the permission race (a new tty opened before udev set its group); a port number
   reused by another chip between scan and open; a dead handle to a port that was replugged under it; the
   USB hub hung as on 20 Dec.
3. Why did LF go silent without a "link lost"?

## Part B: fix what Part A finds
Whatever the cause, the program must end up with these properties, each with a test:
- A new chip is attached within a few seconds of the Pi seeing it, however many arrive close together.
- "Permission denied" on a new port is retried, not fatal, and is visible as an event.
- An error on one chip's port never stops the scan for the others.
- A node that is "attached" but has sent nothing for 10 s is treated as a dead link: closed, an event
  written, and picked up again if its port is still there.
- A chip the Pi sees but the program has not attached is **shown**: on the page and in the MCP face, with the
  reason (open failed, no reply to `id`, and so on). Today such a chip is invisible.

## Part C: one more MCP tool
`usb_ports`: read-only. For each of Scott's four Pi ports (LF, LR, RF, RR by `config/ports.json`): what the
Pi's USB sees there (nothing, an Espressif chip with its id, something else), whether the program has it
attached, and the last attach error if any; plus any Espressif chip in a port outside the four. Same rules as
the others: the page's words, cannot move a wheel. It is the tool chat needed today.

## Part D: the echo, now that real plug-ins reproduce it
RF and LF both showed it today. Install the two fixes you prepared in Task 6 (the udev rule, and the transport
opening raw before the first read and sending nothing until one whole line has matched), then measure on real
plug-ins: chime, and ask Scott to unplug and replug **one named cable at the Pi end**, by wheel and colour,
ten times for at least two different chips, one instruction at a time, waiting for his word each time. Count
how often the node saw input it was not sent. If Scott has had enough before ten, stop and report the count.

## Part E: prove the four
With the fixes in: all four chips attached, each in its own port, `get_throttled` 0x0. Then a Pi restart with
all four attached (chime, his yes first): do all four come back by themselves? Screenshot of the page with
all four real chips in place, to `media-pending/` as `<date>_<time>_fleet-<what>.png`.

Bench instructions use Scott's labels: wheel, cable colour, Pi port by his layout.

## Report: `handoff/task07_from_code.md`, short summary to Scott
The answers to A1 to A3 with the evidence; what was changed; the echo count; the four-chip proof and the
restart result; power readings; what you would question. Update `requests-to-node/005-...` with the echo
count (a dated line at the end; chat wrote the file). Update `STATE.md` (next task 8). Commit and push.
