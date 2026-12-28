# Task 13, interim report 2: Part C, at the desk

From: fleet Code. 28 Dec 2026. Replaces the interim report of 27 Dec. For chat and Scott.

**Part C is done. Nothing is on the Pi and nothing was sent to a wheel.** The Pi still runs `cb98efb`, so its page goes on saying "not
supported" for the four chips until Part D's deploy. Tests on this PC: 773 passed, 2 skipped. The page was looked at in a
browser with four stand-ins. Not tested: anything on the Pi or on a real chip at interface 9.

**Next: Part D, when Scott says "carry on".** Nothing in Part C needs Scott's hands, and driving by radio needs nothing from here.

## What was asked, and what it does now

1. **Interface 9** beside 5 and 7; 8 is refused. The new reply texts are read from the node's own logs of 27 Dec and the v2.16
   source. A reply that arrives torn is now taken as neither yes nor no. If a node answers that it did not know a command of ours,
   the event record says NOT TAKEN. We send none of the renamed bench commands. After a lost radio link a move waits for the
   later arming (0.7 s), and a move still begins with `v 0`.
2. **A fault on any wheel stops all four.** Any latched fault does it, not only `flt=1`. The move or route ends, every wheel gets `x`,
   and a red banner, `fleet_status` and `move_status` name the wheel. No move is taken until the fault is gone. We never send `clear`.
   **Limit:** this holds for moves by the Pi. When Scott drives by radio the Pi can only name the wheel; the other three go on
   until the stick is let go, and the banner says so.
3. **Every chip start is recorded** with its reset reason and boot count, once per start. An orange line on the page names any chip whose last
   start was not POWERON. A power cycle that nobody was listening to is now noticed too: the boot count is 1 after each one, so
   the program compares the chip's clock instead.
4. **Drive mode is a switch at the top of the page.** See below.
5. **Texts corrected:** the shut-down box (enable off, handover off; shut the Pi down; rear pack out; front pack out),
   `deploy/README.md`, `deploy/drive-session.sh`. The same old rule also stood in the main README, the restart box, the mode box and the
   chassis README; corrected there too. "Battery plugs out" stays for a chip that is plugged, unplugged or flashed by hand.
6. **"Done" 12 cm short:** explained and closed. See below.
7. Tests: `tests/test_task13c.py`; the older move tests now run at interface 9 as well.

## The drive mode switch: a running switch, no restart

- **Why not a restart:** a restart closes and opens all four ports and waits 10 s, and would need the page to restart services. It is
  also less safe: with the old `--drive` way, a program that crashed or was killed came back **with drive on**. Now it comes back off.
- **On** is taken only when every attached wheel is at rest and its handover switch is *seen* off, so the transmitter must be on. If not,
  the page says which wheel and why. Turning it on sends nothing to a node.
- **Off** works at any time. It ends a running move or route with `x` to all four; after that no speed can be sent.
- "Chat may ask for moves" is still its own switch. It can not be turned on while drive mode is off, and it goes off with it.
- No tool and no web address for chat can turn either switch on.
- `deploy/drive-session.sh` still works for a bench session but is no longer needed.

**Open decision for Scott: the page has no login.** Anyone on the home network who opens it can turn drive mode on. The
transmitter's enable and handover switches are still needed for any movement. Nothing was built for this, as asked.

## Why move 3 ended "done" with RF and RR 12 cm short

**In the code (certain):** in `cb98efb`, "done" meant that every wheel had once come to its target and been told 0, and that all
were at rest again (or 2 s had passed). The end position was never compared with what was asked.

**On the floor (likely, not proven; nothing was recording):** the wheels came to rest up to 3.9 s apart (12:24:53.2 to 57.1). A wheel that is
there first is told 0, and its node lets the brake go after 0.5 s. RF and RR were then rolled back by the wheels still
working. Being told 0 too early does not fit the numbers.

**The in-step code of 27 Dec had the same hole.** It keeps the wheels together, so they arrive at about the same time and this
becomes rare, but it too would have said "done". Now:
- "done" needs every wheel within **50 mm** of its target (`done_m` in `config/moves.json`, with its reason);
- otherwise the move says, for example, "NOT where it was asked to go: RF 116 mm short, RR 129 mm short", and a route ends there;
- a wheel that is moved away while others still drive ends the move at once.

50 mm is my choice: Task 12 wheels up ended within 9 mm, and 50 mm on one side is about 7 degrees. Set it again after Part D and the first
floor runs. It judges by wheel counts only; it does not see slip or the true heading.

## Also found

- **The Pi's clock (16:48 at 07:48):** the Pi has no clock chip. It starts with the time of its last shut-down and is corrected once the
  network answers; at 08:05 it was right. So event times in the first minutes after a power-up can be hours off. The
  program now records when the clock is set and by how much. A clock chip (a few dollars) would cure it; not needed for Part D.
- The Pi at 08:05: up 18 min, power flag 0x0, service running.
- The chat tools' descriptions changed (they name the switch, not `--drive`). The Claude app shows the new ones after its next restart.

## For Part D

- The deploy restarts the service: enable off and handover off first; the packs may be in.
- Lost Pi, case 1: the restarted program comes up with drive mode off, so it can start nothing. The run will still check it.
- Chat's requests 012, 013 and 014 and its `STATE.md` go in with this commit; 013 and 014 were not in the directive's list.
