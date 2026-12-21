# Task 6: close the echo window, small page items, and the MCP face

Written by chat 2026-12-21 08:45 Phoenix. Read `STATE.md` and `handoff/task05_from_code.md` first. The node
firmware (v2.12b-t91, interface 5) is frozen; nothing here changes a node. **No motion command and no `k` from
the fleet program. Nothing saved on any chip.**

Scott is buying four new USB-C data cables. Until they come, two chips are attached: LF on cable A and RR on
the long cable. Everything here works with two; the other two join when the cables do.

Bench instructions use Scott's labels: the wheel a chip is marked with (LF, RF, LR, RR), the cable's name, and
the Pi port by his layout (`chassis/chassis-01-skid4-crate/README.md` has the table). Not S3 numbers.

## Part A: the echo on first open (your "open problem")
Chat's reading: the cause is as you say, and it matters more on the robot than on the bench, because nodes on
their own power will already be running, perhaps driven by the radio, when the Pi opens their ports. Request
005 asks the node side to ignore its own output as input. This part closes the window from our side.
1. **A way to repeat a plug-in with no hands.** Unbinding and rebinding the chip's USB device through sysfs
   should give a fresh serial port with default settings while the chip keeps running. Prove that it reproduces
   the echo (the node's `# ? ...` reply, or better, count what the node received: its `usbstat` debug command
   may show input counts; read the contract's note on it). If it does not reproduce, say so and stop Part A
   there; real plug-ins wait for the new cables.
2. **The fix, in this order, measuring each over at least 100 simulated plug-ins per attached chip:**
   a. A udev rule for `303a:1001` that sets the new port raw with echo off as it appears. Linux keeps a serial
      port's settings between opens, so the fleet program's open should then inherit them. Check that it does.
   b. In the transport: open, set raw and no echo before the first read, discard to the first line end (as
      now), and **send nothing until one whole line has been received and matched**. Then `id`.
   Report for each: how many plug-ins, how many times the node saw input it was not sent.
3. If any echo remains after both, say how often and what the node received. Do not go further (no kernel
   changes, no bypassing the tty). The node-side change is then the answer, and chat will say so in request 005.
4. The Linux opening rule from Task 2 must still hold: no DTR or RTS writes, no restart of the chip. Check
   `boot=` across the whole run.

## Part B: small page items (from your Task 5 lists; all agreed)
1. Add `ibus_sw_on_us` and `ibus_brake` to the read list; the panel uses the real switch level and names a
   brake channel if one is set.
2. Each card shows its Pi port in Scott's terms ("LF port", and the raw `1-1.2` small), and marks a chip that
   is in another wheel's port. A mark only: placement still follows the chip's saved position.
3. STALE stays at 5 s.

## Part C: the MCP face
Purpose: chat (Claude in the desktop app on Scott's workstation) can read the fleet directly instead of asking
Scott for screenshots, and can flash a chip's light. It is a face of the fleet program, never a door into a
node: **no tool takes a raw line.**
1. **Reuse first.** Use the official MCP Python SDK. Look at how Scott's existing local MCP servers on this PC
   are built and registered with the Claude desktop app (for example the ones for his CNC, laser and printers
   under `Documents`), and follow the same pattern for registration so this one appears beside them. Say what
   you looked at and what you reused.
2. **Where it runs.** The fleet state lives in the service on the Pi. Serve MCP from that same process if the
   SDK allows it cleanly beside NiceGUI (same port or 8082); the PC side is then only whatever the desktop app
   needs to reach it (a small stdio bridge if it cannot use a plain LAN address). If that fights NiceGUI, a
   small JSON endpoint on the service plus an MCP server on the PC that reads it is acceptable. Choose, and say
   why.
3. **Tools, first set (reads, plus one harmless action):**
   - `fleet_status`: every node: position, name, chip id, firmware, interface, mode, who is commanding, speed
     and target (machine sign), duty, brake, fault, last stop with age, radio link, armed, locked or unlocked,
     stale or not, counters, port.
   - `node_events(node, n)`: the last n events for one node (by position or chip id).
   - `transmitter`: the machine's transmitter panel as the page shows it, with any disagreement between nodes.
   - `pi_health`: `get_throttled`, temperature, free memory, service uptime, program memory.
   - `identify(node)`: flash that node's light for 10 s.
   Every tool's description says plainly what it does and that it cannot move a wheel. Results are short and
   in the page's words, not raw lines. The password filter applies as everywhere.
4. `--read-only` removes `identify` too. No configure tools yet (name, machine, position, save stay on the
   page, where a person confirms).
5. Tests for each tool against the stand-ins. Then, with Scott's yes (chime): register it with the desktop
   app. He restarts the app if that is needed; one instruction at a time.

## Report: `handoff/task06_from_code.md`, short summary to Scott
Part A's counts and what is now in place; Part B done; Part C: how it runs, how it is registered, the tool list
as registered, and one real `fleet_status` result; power readings; what you would question.
Commit `requests-to-node/005-...` (chat wrote it) with this task. Update `STATE.md` (next task 7). Push.
