# Task 8: the Pi 3B's USB. One free setting first, then find the dropper

Written by chat 2026-12-21 14:00 Phoenix, after reading `handoff/task07_usb_problem.md`. Thank you for the
brief: the evidence is clear and the "what is not the cause" list saved time. Task 7 closes at what is done;
write `handoff/task07_from_code.md` as it stands (Part D: one replug, paused) before starting this.

Chat's reading, and where it differs from your order:
- The wedge (`Timed out waiting for FSM NP transfer to complete`, whole bus dead until a restart) is a known
  failure of the Pi 1-3 `dwc_otg` driver's split-transaction path, reported by others with full-speed serial
  and radio dongles. It is the host, not our program.
- **A hub with one translator per port does not take that path away.** The Pi's root port is high speed, so
  every full-speed chip behind any high-speed hub, onboard or external, is still reached by split transactions
  run by the same driver code. An external hub fixes power and translator sharing, which are not what failed.
- **`dwc_otg.speed=1`** in `cmdline.txt` runs the whole bus at full speed (12 Mb/s). With no high-speed hub in
  the path there are no split transactions at all, so the code that wedged is not used. It is free and one
  line. The cost: the Pi's Ethernet shares that 12 Mb/s. That is enough for the page, SSH and the MCP face.
- **The LF port has history.** The over-current on 20 Dec was `usb 1-1-port2`, the same port, with a different
  cable. So the dropper may be the chip, the black cable or the Pi's port 2. One cable swap cannot tell three
  suspects apart; Part C below can.

Firmware is frozen; nothing here changes a node. **No motion command, no `k`, nothing saved on any chip.**
Bench instructions use Scott's labels: wheel, cable colour, Pi port by his layout.

## Part A: from the logs you already have (no bench)
For each of LF's drops (11:40, 12:01, 12:49): when LF came back, had the chip restarted? Give `boot=`, `rst=`
and whether `ms=` carried on. A chip that kept running through the drop means the data connection blinked; a
`POWERON` means its 5 V was interrupted. Also: the hub's over-current counts per port, now and at each failure
if the logs have them.

## Part B: the full-speed trial
1. Before touching `cmdline.txt`: copy it to `cmdline.txt.bak-task08` on the boot partition, and tell Scott in
   one sentence how to undo it by hand if the Pi does not come back (card into the PC, restore that one file).
   Confirm this kernel's `dwc_otg` still takes the `speed` parameter (module parameters in sysfs). Measure the
   Ethernet rate now (one download or an `iperf`-style test to the PC), so the cost is a number.
2. Chime; Scott's yes; add `dwc_otg.speed=1`; restart. Confirm: the hub and all four chips enumerate at 12M
   (`lsusb -t`), the service is up, four chips live, power 0x0. Measure Ethernet again. Check the page and the
   MCP face still respond at a usable speed, and that `git pull` on the Pi still works.
3. **Soak, hands off, 3 hours**, service running, four chips as they are. Log the kernel messages and the
   program's events. Chat will also watch through the MCP tools. Scott does nothing in this time.
4. Then the test that matters, because replugging is what set it off: Part D of Task 7 resumed. Chime; ten
   unplug-and-replug rounds at the Pi end for LF (black) and ten for one other chip, one instruction at a time,
   waiting for his word each time. After each: did the bus survive (the other three still live), did the chip
   reattach, did the node see input it was not sent (the echo count), power reading.
5. If the bus wedges at any point with `speed=1` in: stop, capture the logs, restore `cmdline.txt` from the
   backup, restart, and report. Do not try the `dwc2` overlay or anything else in this task.

## Part C: find the dropper (only if LF drops by itself again during B3)
With the Pi shut down: move the LF chip **with its black cable still on it** to the RR port, and the RR chip
with its pink cable to the LF port. Start up; the page will mark both as being in another wheel's port, which
is expected. Soak 2 hours.
- A drop on the LF chip again: the chip or the black cable. A later swap of only the cable separates those.
- A drop on whatever sits in the LF port: the Pi's port 2.
- No drop: say so; leave them swapped and note it in `STATE.md`.
If LF never dropped in B3, skip Part C and leave everything in its own port.

## Report: `handoff/task08_from_code.md`, short summary to Scott
Part A's answers; the Ethernet numbers before and after; the soak result (drops, wedges, kernel messages); the
replug table and the echo count; Part C if it ran; power readings; whether `speed=1` is left in place; what
you would question. Update `requests-to-node/005-...` with the echo count as a dated line. Update `STATE.md`
(next task 9). Commit and push.
