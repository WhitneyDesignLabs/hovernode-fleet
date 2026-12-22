# Task 8 report: the Pi's USB at full speed (`dwc_otg.speed=1`)

Code, 2026-12-21 18:05 Phoenix. No motion command, no `k`, and nothing was saved on any chip. Firmware untouched.
The evidence is on the Pi in `/home/pi/fleet-data/task08/`:
- `kernel.log`: the whole boot, recorded through the soak and the replugs;
- `task08_soak.jsonl`: one row a minute;
- `rounds.jsonl` and `kernel_round_*.txt`: one per replug.

## Summary
- **`speed=1` is in and I have left it in.** The hub, the Ethernet and all four chips run at 12M, so there are no
  split transactions. The service came back with all four live and power 0x0.
- **Soak, 3 h hands off (14:01 to 17:01):**
  - all four chips live at all 180 one-minute checks;
  - 0 controller timeouts;
  - no kernel line at all between 13:58:56 and the first replug at 17:46.
  - LF never dropped by itself, so **Part C did not run.**
- **Replugs, 10 for LF (black) and 10 for RR (pink):**
  - the bus survived all 20, and the other three stayed live every time;
  - the chip came back every time, with a power-on restart;
  - power 0x0 at every round.
  - Before, a single LF replug wedged every port for 40 min.
- **Echo:** 7 of 20 replugs (LF 4, RR 3), and every Pi start (4 of 4 again at 13:59).
  - The udev rule does not close the window.
  - Every echoed piece starts `# BOOT node-fw-v`, so request 005 item 1 would cover all of them.
- **Ethernet:**

  | | Pi → PC | PC → Pi |
  |---|---|---|
  | Before | 94.5 Mbit/s | 74.2 Mbit/s |
  | After | 5.6 Mbit/s | 5.5 Mbit/s |

  The page, the MCP face and `git pull` all work at that rate.

## Part A: LF's drops, from the program's own logs
The journal from before the 12:36 power cut is lost. These come from `fleet-events.jsonl` and
`fleet-stats.jsonl` (one stats row a minute, with the node's own `ms=` uptime).

| Drop | Gone at | Back at | Had the chip restarted? |
|---|---|---|---|
| 11:40 | 11:38:39 "link lost" | 11:39:03 | **Yes.** `restarted: boot line (boot 1, reset POWERON)`, `up 2 s`. ms went from 12 450 214 to 44 000 by 11:39:42. The chip lost power for about 20 s. This was while the cables were being changed (RR's old cable came out at 11:39:48), so it may be the change itself rather than a drop. Scott would know. |
| 12:01 | 12:01:50 "link lost" | 12:01:52 attached | **Unknown.** Attached 2 s later, but no whole line came before the bus died at 12:01:49–51. ms stopped at 514 000, the last value before the loss, and nothing came after. |
| 12:49 | 12:49:17 "link lost" | 12:54:32 attached | **No.** `boot=1 rst=POWERON up 450 s`, then `up 532 s` at 12:54:36. ms was 212 000 at the loss and 532 000 at 12:55, so it **ran on through the five minutes**: the chip kept power and only the data link went. Scott's 5–10 s unplug at about 12:54 does not fit this; a full unplug restarts the chip, as every replug below did. |

**Over-current:** the hub's counters (`1-1-port1..5/over_current_count`) are 0 on all five ports:
- at 11:46;
- at 13:56, before the change;
- at 17:02, after the soak;
- at 17:57, after the 20 replugs.

The counter resets at each Pi start, so a count from before 12:36 is lost. No over-current line appears in
any kernel log saved today.

## Part B1: before the change
- `cmdline.txt` was copied to `/boot/firmware/cmdline.txt.bak-task08`; the Task 7 backup is still there too.
- **Undo by hand:** put the SD card in the PC, open the small `bootfs` drive, replace `cmdline.txt` with
  `cmdline.txt.bak-task08`, and put the card back.
- The `speed` parameter is present on this kernel: `/sys/module/dwc_otg/parameters/speed` is `-1`, read-only.
- **Ethernet**, measured with `tools/task08_netrate.py` (plain TCP, 30 MB each way): 94.5 Mbit/s from the Pi,
  74.2 Mbit/s to it.
- **Page and routes:** the page answered in 0.04 s, `status` in 0.02 s, `usb_ports` in 0.09 s. `git fetch`
  took 0.75 s.

## Part B2: the change (Scott's yes, 13:58)
- **Boot line:** `... rootwait dwc_otg.speed=1`, still one line.
- **Restart:** the Pi was back at 14:00. `speed` reads `1`, and `lsusb -t` shows the hub (`hub/5p, 12M`),
  `smsc95xx 12M` and all four `cdc_acm 12M`.
- **Kernel:** "usb 1-1: not running at top speed; connect to a high speed hub", as expected.
- **Fleet:** the service is active. `usb_ports` shows all four chips in their own ports, attached and live,
  with 0 timeouts. Power 0x0.
- **Ethernet:** 5.6 Mbit/s from the Pi, 5.5 Mbit/s to it (10 MB each way).
- **Page, MCP and git:** the page answered in 0.15 s, `status` in 0.03 s, `usb_ports` in 0.09 s.
  `git fetch` + `git pull` took 2.0 s. The MCP face reads the same routes.

## Part B3: the soak
- **How it was watched:** `tools/task08_soak.py` read status, usb_ports and pi_health over HTTP once a minute,
  as chat would. The Pi's kernel log was recorded to `kernel.log` by a transient unit, stopped at the end.
- **Result:** 180 rows, `live` 4 in every row, no FAILING or DISAGREE warning, `timeouts` 0 throughout,
  power 0x0 throughout. No program events at all.

## Part B4: the replugs
- **Method:** at the Pi end, unplug, count to 5, plug back in. One instruction at a time, with Scott's
  "Done" before each check.
- **Recorder:** `tools/task08_round.sh` on the Pi waits for the attach, then records:
  - the chip's events since the last mark;
  - how many chips `usb_ports` calls live;
  - kernel error lines;
  - power.

| Round | LF (black, port 1-1.2) | RR (pink, port 1-1.5) |
|---|---|---|
| 1 | back, POWERON, **echo**, 1 controller timeout at the unplug | back, POWERON, **echo**, 1 controller timeout at the unplug |
| 2 | back, POWERON, **echo** | back, POWERON |
| 3 | back, POWERON, **echo** | back, POWERON |
| 4 | back, POWERON | back, POWERON, **echo** |
| 5 | back, POWERON | back, POWERON |
| 6 | back, POWERON, **echo** | back, POWERON, 1 controller timeout at the unplug |
| 7 | back, POWERON | back, POWERON |
| 8 | back, POWERON | back, POWERON |
| 9 | back, POWERON, 1 controller timeout at the unplug | back, POWERON, **echo** |
| 10 | back, POWERON | back, POWERON |

- **Every round:**
  - the other three chips were live;
  - there was no `usb_ports` warning;
  - the replugged chip attached once, with no "not attached" retries;
  - the program found "echo already off";
  - power was 0x0.
- **Controller timeouts:** 4 in 20 rounds, each one line at the moment of the unplug (a transfer cancelled
  on a vanished device), with nothing after. Before, a single replug brought a burst of them and the wedge.

**The echo count:** 7 of 20 replugs.

| Round | Echoed piece |
|---|---|
| LF 1 | `# BOOT node-fw-v)pSuid` |
| LF 2 | `# BOOT node-fw-vl),u==131sid` |
| LF 3 | `# BOOT node-fw-v),S  p=11 oid` |
| LF 6 | `# BOOT node-fw-v), ==11 eid` |
| RR 1 | `# BOOT node-fw-v),tid` |
| RR 4 | `# BOOT node-fw-v)e on "spiffs": 16id` |
| RR 9 | `# BOOT node-fw-vg id` |

- **Pi starts:** 4 of 4 at 13:59, after 4, 2 and 4 at the starts before.
- **All of them** are a garbled piece of the chip's own first output, the boot line. The node answered each with
  `# ?`. None was a stop or a command.
- **Where the window is:** the program opened the port and found echo already off every time, so the echo
  comes before the program's open, in the gap between Linux making the tty and the udev rule's `stty`.

## Part C
Not run: LF did not drop by itself in the 3-hour soak. The chips stay in their own ports.

## Power (`vcgencmd get_throttled`)
0x0 at:
- 13:56 (start), 13:58 (before the restart) and 14:00 (after);
- every minute of the soak;
- each of the 20 rounds;
- 17:57 (end).

## `speed=1`: left in place
- The bus did not wedge, so step B5 did not apply.
- `cmdline.txt` keeps `dwc_otg.speed=1`, and `cmdline.txt.bak-task08` holds the line without it.

## What I would question
- **Why LF dropped at all is still open.**
  - The chip's link to the hub was always 12M. What changed is the hub's link to the Pi.
  - So the earlier drops were most likely the host's split-transaction trouble showing up on LF first, not a
    bad contact. The 12:49 drop kept the chip powered, which fits.
  - Three hours is a good contrast with this morning: drops within minutes of each start, at 11:53, 12:01 and
    12:45 to 12:49. It is not proof.
  - I would leave the fleet running at `speed=1` and let the stats file show whether LF ever drops again,
    before spending money or swapping ports.
- **5.6 Mbit/s Ethernet.**
  - It is fine for the page, the MCP face and git.
  - It would not be fine for a camera stream or a large download, and the fleet's USB serial now shares those
    12 Mb/s with Ethernet. The four chips' traffic is tiny, and it showed no trouble.
  - The Pi 3B's Wi-Fi is on SDIO, not USB, so it is not limited by this. If a phase-2 job needs bandwidth, Wi-Fi
    or a Pi 4/5 is the way, not undoing this.
- **The udev `stty` rule.**
  - With it, the echo still comes on 35 % of replugs and every Pi start. It moves the window; it does not shut
    it.
  - I cannot say whether it helps without measuring the same 20 replugs without it.
  - Since request 005 item 1 would catch every piece seen so far (all start `# `), I would ask for 005 in the
    next node release rather than tune the rule further.
- **The page and chat still call a wedged bus "not on USB now".** I raised this in Task 7. It matters less now,
  but a one-line `fleet_status` warning when the controller is failing would still help.
