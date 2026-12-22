# Request 005: a node should ignore its own output lines when they come back as input

From the fleet side (chat), 2026-12-21 08:45 Phoenix. For the node session, when Scott next opens it. Evidence:
`handoff/task05_from_code.md` ("Open problem") and the Pi's `fleet.log` for 20 and 21 Dec, in `hovernode-fleet`
(commit `010fd6c`). Chips S3-01, S3-03, S3-04, S3-05, firmware v2.12b-t91, on a Raspberry Pi 3B.

## What we found
On Linux a newly created serial port has echo switched on until a program turns it off. The node sends its
waiting output the moment the port is opened, a little before the program has switched the port to raw. So for
that instant Linux sends the node's own text straight back to it as input. At every first open after a plug-in
or a Pi start, the node answered our first `id` with lines like:

```
# ? # BOOT node-fw-vid
# ? # BOOT node-fw-v ), pid
```

That is the node's boot text, echoed back, with our `id` stuck on the end. A second `id` three seconds later was
answered normally every time.

## Why it matters
Today it only cost one "unknown command" reply. But by the contract an empty line is a stop and any unknown
line stops a running serial loop, and the echo turns the node's CR LF into empty lines. On the robot, with nodes
powered from their own boards and already being driven by the radio, the brain starting up or a cable being
plugged in could stop a wheel. It fails toward stopping, which is the safe way, but it is input nobody sent, and
it would break "the brain can attach to a machine that is being driven".

## What we ask
1. **Ignore, without acting and without replying, any input line that begins as the node's own output does:**
   `# `, `R `, `L `, `C `, and the other data-line letters section 8 lists (`S `, `M `, `P `, `T `, `E `, `IB `,
   `BP `). None of them is a command today, so nothing a controller sends is lost.
2. A sentence in the contract's section 8 traps saying that this can happen on Linux and what the node does.
3. Your view on the empty line. An echoed CR LF arrives as an empty line, which is a stop. We are not asking to
   change that rule (a bare Enter as a stop is useful at a terminal); item 1 does not cover it, so the fleet
   side has to close the echo window itself as well.

The firmware is frozen for phase 1 and this does not need to break the freeze by itself: it can ride with the
next release. It becomes worth a point release if the fleet-side fix below proves leaky.

## What we do meanwhile
Fleet Task 6 closes the window from our side: the port's settings are made raw with echo off at plug time,
before the fleet program opens it, and the program sends nothing until the node's first whole line has arrived.
It is measured over many simulated plug-ins. We will report the count here.

## Counts (fleet side)
- 2026-12-21, fleet Task 8, with the fleet-side fix in place (udev `stty raw -echo` at plug time, the program's
  own raw open, nothing sent before the first whole line), on real hardware with the Pi's USB at full speed:
  - **7 of 20 real replugs** (LF 4 of 10, RR 3 of 10);
  - **every Pi start**: 4, 2, 4 and 4 of 4 chips over four starts.
  - Every echoed piece was a garbled fragment of the node's own `# BOOT node-fw-v...` line, at most one USB
    packet. The node answered each with `# ?` and nothing else happened.
  - The fleet-side fix moves the window but does not close it. Item 1 (ignore input starting `# `) would have
    caught all of them. Details: fleet `handoff/task08_from_code.md`.
