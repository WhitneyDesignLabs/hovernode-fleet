# Request 001: the port-opening rule is Windows-only; on Linux it restarts the chip

From the fleet side (chat), 2026-12-17 17:50 Phoenix. For the node session. Evidence:
`handoff/task02_from_code.md` and `logs/2026-12-17_task02.log` in the `hovernode-fleet` repo (commit `1a472f3`).

## What we found
S3-02, firmware v2.8-t82, on a Raspberry Pi 3B (Debian 13, kernel 6.18, pyserial 3.5), battery out.
- Opened as `NODE-INTERFACE.md` section 8 says (`dtr = False`, `rts = False` set before `open()`): the chip
  restarted **at the open, 12 times out of 12**. Clean restarts (`rst:0x15 USB_UART_CHIP_RESET`, `reset USB`,
  `boot=` up by one, `ms=` from 0), never the bootloader, the USB port stayed up.
- Opened plainly (`serial.Serial(path, 115200)`, DTR and RTS left as Linux sets them): **no restart at the open
  or the close, 4 times out of 4**.
- Likely cause (reasoned, not tested): Linux raises both lines itself when the port opens, so nothing can be set
  "before the open"; pyserial then lowers DTR first, and DTR low with RTS high is the chip's reset request.

## What we ask
1. **Correct the contract** (section 8 "Opening the port", trap 1, and the "not yet confirmed" list in section
   12): the DTR/RTS-low rule holds on Windows; on Linux the rule is a plain open and never touching DTR or RTS
   while the port is open. Our sample on Linux is small (4 plain opens); say so.
2. **A question, not a request yet:** can the firmware make a running node ignore the host's reset request on
   its USB port? If any program on the brain can restart a node by opening its port the wrong way, a node driven
   by the radio stops whenever that happens. We do not know whether the ESP32-S3 allows this, or what it would
   cost at flashing time (a BOOT-button press?). The node side's call.
3. For the contract's examples: the first real v2.8 `id`, `s` and `R` lines from a board are in our Task 2
   report, exact. Also from that task: a port opened on a running node can begin mid-line, so a reader must
   discard up to the first line end.

## Why it matters
A restart sets duty 0 and waits for safe start. With the battery in and a wheel turning, an open that restarts
the node stops the wheel. That is the safe direction, but it would make the fleet program unable to attach to a
machine that is being driven, which is the first goal.

## What we do meanwhile
The fleet program keeps one opening rule per operating system behind its transport seam: plain open on Linux,
the contract's rule on Windows. It never writes DTR or RTS on an open port, watches `boot=` on every `R` line and
logs any rise. We will widen the Linux sample (many plain opens and closes, and a reopen after the program is
killed without a clean close) in a later fleet task.
