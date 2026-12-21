# Task 5 report: interface version 5, configure, service, the four skid4 chips

Code, 2026-12-21 08:25 Phoenix. Bench part with Scott on 20 Dec 16:40 to 17:25 and 21 Dec 08:05 to 08:20.

## Summary
- The core, the stand-in and the page now speak interface version 5. 232 tests pass on the PC and on the Pi.
- Configure from the page: Identify, name, machine and position (checked first), and Save behind a separate
  confirm. `--read-only` removes all of it. On the real chips only Identify was used, and nothing was saved.
- `hovernode-fleet.service` is enabled on the Pi. It came back by itself after a power cycle and after a reboot.
- **All four skid4 chips match what was expected.** Each one flashed white when its own card was pressed, and
  Scott confirmed each against his marks.
- **E4:** restarting the Pi restarts the chips. They are powered from the Pi's USB, and both came back with
  `boot=1 rst=POWERON`.
- **Part F done** on LF and RR: forward, a right turn and a right spin, all on the page and restored afterwards.
- Cables cost most of the bench time. Of five cables, two carry data: "A" and "the long one". One USB
  over-current at 17:08 on 20 Dec caused the only under-voltage of the task (power 0x50000 until a power cycle).
- One open problem, not fixed: on the first open after a chip is plugged in, Linux echoes the chip's own output
  back to it as a command. Details and options are below.

## Part A: the core speaks version 5 (commit `27a7ee3`, tests first)
- **`id`.** `id` gives `iface=`. Version 5 is supported. A node reporting another version shows "interface N,
  not supported" on its card. Its `R`, `L`, `C` and status lines are then counted, not parsed.
- **`R` tail.** The tail `vt= en= arm= ph= rx= rxsame= src=` is part of the `R` pattern, with `-` where a mode
  has no such fact. A line that does not match its whole pattern is dropped and counted, and the node's event
  list says so.
- **`C`, status and stop codes.**
  - `C` lines: exactly 14 channels and the link word.
  - `id` and `s` end in `unlock=`.
  - Stop codes 18 ("radio handover switch changed") and 19 ("motor measure stopped itself on a finding") are
    added. An unknown code shows as "(not in contract v5)".
- **Speed target.** It comes from `L` lines while a loop runs, otherwise from `R`'s `vt=`.
- **Reads.** The closed list grows by reads only:
  - `id`;
  - `cfg get` of `side fwd_dir mode speed_max unlock ibus_thr ibus_steer ibus_enable ibus_range ibus_auto
    range_lo range_mid`, plus `name machine position cap`.
  - Never `wifi_pass`.
- **Test lines are real** v2.12b/t91 lines from the node repo's logs, each naming its log and line. Examples:
  `2026-12-20_t91_chip_S3-01.txt`, `t91b_S3-02_hands.log` lines 2940, 5433, 5595, `t91_S3-02_hands.log` line
  24453.
- **Stale.** A node now counts as stale after 5 s with no line (it was 3 s). The contract says an idle `R` line
  can be one 2 s period late.
- **The stand-in speaks version 5.** It sends `C` lines every 500 ms in radio mode, the version 5 `R` tail in
  both modes, `identify`, and `cfg set` with the node's text rules and refusal texts. `cfg save` is refused
  while the wheel is driven. A restart puts back the saved settings.

## Part B: the page
- **Per node:**
  - mode;
  - who is commanding (the radio sticks, or USB through the handover);
  - the radio link in the contract's words: "frames changing", "unchanged for N s" (never "link OK"), and
    LOST, FROZEN and "no frame" as faults;
  - drive (enable, armed, phase);
  - duty, brake and fault;
  - the last stop with its age;
  - boot;
  - the speed limit (locked or unlocked).
- **Badges:** INTERFACE N NOT SUPPORTED, CHANGED NOT SAVED, SPEED UNLOCKED, SIMULATED WHEEL.
- **Below the facts:**
  - the node's last `#` line, after the password filter;
  - the last reply;
  - the last four events, with all of the last 50 one click away.
- **The event log.**
  - Every event is also appended to `/home/pi/fleet-data/fleet-events.jsonl`.
  - The events are: attached, detached, restarted, identity, first status, stop, fault, mode, brake, who is
    commanding, sim, radio link, dropped line, and everything sent and replied.
- **One transmitter panel per machine,** from the `C` lines:
  - throttle, steering, enable, speed range and manual/brain are named from each node's own channel settings;
  - the other channels are shown by number, and ch14 as signal strength;
  - if the nodes disagree for 2 s, the panel names the node.
- **Footer:** browser count, node count, interface version, and whether configure is on.

## Part C: configure
- The page can send `identify`, `cfg set name|machine|position <text>` (checked first by the contract's text
  rules and the node's length limits) and `cfg save`.
  - Save is behind its own "Yes, save to flash" dialog.
  - After a set, the value is read back. The card shows CHANGED, NOT SAVED until a save, or until a restart
    puts the saved values back.
  - The node's own refusals are shown as its reply.
- `--read-only` removes all of it, and the link refuses those lines too. There are tests for both.
- Checked in the browser against the stand-ins:
  - an invalid name is refused before sending;
  - a valid change is read back;
  - Save shows its confirm, and saving while the wheel was driven was refused by the stand-in with the node's text.
- **On the real chips only Identify was sent** (one press each).

## Part D: the service
- **`deploy/hovernode-fleet.service`:**
  - real nodes only, page on port 8080;
  - stats, events and stdout in `/home/pi/fleet-data/`;
  - `Restart=on-failure`;
  - enabled at boot.
- **`deploy/hovernode-fleet-standins.service`:** port 8081. It was tried for 20 s, then stopped. It is not
  enabled.
- **The install note** is `deploy/README.md`.
- **First start failed.** systemd opens an `append:` log file before `ExecStartPre` can create its folder. The
  unit now runs `mkdir -p` and the program from one `sh -c`.
- **It came back by itself twice:** after Scott's power cycle (20 Dec 17:16) and after the reboot in E4.
  `NRestarts=0` both times.

## Part E: the four chips
### The chips (each read when it first attached; power 0x0 after each)
| Chip | by-id | `id` reply (after `# id `) |
|---|---|---|
| S3-01 | `usb-Espressif_USB_JTAG_serial_debug_unit_D4:05:92:48:BD:30-if00` | `chip=D4:05:92:48:BD:30 fw=v2.12b-t91 iface=5 name="LF" machine="skid4" position="LF" side=left fwd_dir=F mode=serial unlock=0` |
| S3-03 | `..._D4:05:92:4B:5C:74-if00` | `chip=D4:05:92:4B:5C:74 fw=v2.12b-t91 iface=5 name="RF" machine="skid4" position="RF" side=right fwd_dir=R mode=serial unlock=0` |
| S3-04 | `..._D4:05:92:41:96:54-if00` | `chip=D4:05:92:41:96:54 fw=v2.12b-t91 iface=5 name="LR" machine="skid4" position="LR" side=left fwd_dir=F mode=serial unlock=0` |
| S3-05 | `..._D4:05:92:40:13:CC-if00` | `chip=D4:05:92:40:13:CC fw=v2.12b-t91 iface=5 name="RR" machine="skid4" position="RR" side=right fwd_dir=R mode=serial unlock=0` |

- Every chip's first status was `boot=1 rst=POWERON`, with no stop, no fault, `out=pwm-ok`, duty 0 and cap 13.
- The page placed each chip by its saved position.
- S3-02 was already off the Pi when the task started, so it was not seen in this task.

### Identify
| Position | Sent | Reply | Scott |
|---|---|---|---|
| LR | 20 Dec 16:58:49 | `# identify: LED flashes white for 10 s` | "Yes, LR flashed" |
| LF | 16:59:12 | same | "Yes, LF flashed" |
| RF | 17:00:14 | same | "Yes, RF flashed" |
| RR | 17:01:14 | same | "Yes, RR flashed" |

### Ports and cables
- **Scott's port layout** (Pi on end, network socket on his left, ports laid out like the wheels):

  | Wheel | Pi port |
  |---|---|
  | LF | `1-1.2` |
  | LR | `1-1.3` |
  | RF | `1-1.4` |
  | RR | `1-1.5` |

  All four were proven on 20 Dec, with one chip and the long cable in each in turn, after the Pi was power-cycled.
- **The program finds chips by chip id,** so a chip in the wrong port still lands in its place on the page.
  The card does not show the port yet (see "What I would question").
- **Cables:**

  | Cable | Result |
  |---|---|
  | "The long one" | Good in all four ports. |
  | "A" | Good. |
  | "B" | Bad: no USB event at all, either way up and after reseating. It worked earlier in the day, so it may have failed in the over-current below. |
  | "C" | Bad: "device not accepting address, error -32" every time, both times it was tried. |
  | Charge-only | Set aside by Scott, not retested. |

  Scott is buying four new cables.
- **The over-current, 20 Dec 17:08:40:**

  ```
  usb 1-1-port2: over-current change #1
  usb 1-1.5: USB disconnect                      (the long cable being moved)
  hwmon hwmon1: Undervoltage detected!
  hwmon hwmon1: Voltage normalised               (17:08:46)
  ```

  - Port 2 is the LF port.
  - All chips went dark, and the USB hub then hung: it still listed LF after it was unplugged.
  - Power read `0x50000` (under-voltage and throttling had occurred) until Scott's power cycle at 17:16, and
    `0x0` from then on.
  - The cause is not known. It could have been a cable or a bare header pin touching something while things were
    moved on the bench.
  - The chips now sit in sleds with their pins covered.

### E4: does restarting the brain restart the nodes?
**Yes, as wired today.** Reboot at 21 Dec 08:10:53, with LF (cable A, port 1-1.2) and RR (long cable, port 1-1.5)
attached.

| | Before | After |
|---|---|---|
| Pi | up since 20 Dec 17:18, power 0x0 | booted 08:11:03, power 0x0 |
| Service | active | active at 08:11:24 by itself, `NRestarts=0`, page 200 |
| LF | `boot=1 rst=POWERON` (powered 08:05:51) | `boot=1 rst=POWERON`, up 2 s at 08:11:25 |
| RR | `boot=1 rst=POWERON` (powered 08:06:50) | `boot=1 rst=POWERON`, up 34 s at 08:11:27 |

- `boot=1 rst=POWERON` means a power loss, not a software restart. The Pi cuts its USB power while it
  restarts. RR lost power as the Pi went down; LF lost power as it came up.
- Both reattached within 2 s of the service starting.
- This holds while the chips are powered from the Pi's USB. Once they run from their own boards it may not.
  This needs checking when the boards arrive.

### Picture
`media-pending/2026-12-21_0813_fleet-real-chips-LF-RR-after-pi-restart.png`: LF and RR in place after the Pi
restart, serial, locked, no faults. Only two chips at a time, because only two cables work.

## Part F: self-fed radio frames (done, LF and RR)
- **Script:** `tools/task05_selffeed.py`.
- **`setup`,** with the service stopped. Each chip:
  - `id` is checked: version 5, skid4, serial mode;
  - its channel settings are read: thr 2, steer 1, enable 5, range 0, auto 0, brake 0, frozen 3000 ms;
  - then `sim on`, `cfg set mode ibus`, all 14 channels with enable off and signal full, and `inject ibus good`.
- **`feed`,** with the service running:
  - it opens each port a second time, write-only, and never touches termios or DTR/RTS;
  - it changes ch10 every 0.4 s and sets the pose from a file.
  - Uptimes carried on through every open (up 250 s, then 264 s at the service's attach), so nothing was
    restarted.
- **The poses**, with the transmitter panel and cards as shown:

  | Pose | Panel | LF | RR | Picture |
  |---|---|---|---|---|
  | arm | enable ON, link "RR ok, LF ok" | armed · idle | armed · idle | (not saved) |
  | forward | throttle +0.50 | FWD +0.48 | FWD +0.48 | `2026-12-21_0817_fleet-selffed-forward-LF-RR.png` |
  | turn right | steering +0.30, throttle +0.40 | FWD +0.51 | FWD +0.24 | `..._fleet-selffed-turn-right-LF-RR.png` |
  | spin right | steering +0.60 | FWD +0.29 | BACK −0.29 | `..._fleet-selffed-spin-right-LF-RR.png` |
  | off (enable off) | | stop code 11 event | stop code 11 event | |

- **Restore:** `inject off`, `cfg set mode serial`, `sim off`, then `s` and `id`.
  - Both replied `in=serial sim=0`, `loop=off duty=0.0`, `flt=0`.
  - Both show `set=file`, so nothing was saved; the save counts are unchanged at #27 (LF) and #3 (RR).
  - The only change is `stop=11 stops=1` from the enable-off stop.
  - Only LF and RR were used: the cables allowed two chips.

## Power readings (`vcgencmd get_throttled`)
| When | Reading |
|---|---|
| Start, 20 Dec 16:08 | 0x0 |
| After each chip and each cable test, 16:44 to 17:05 | 0x0 |
| After the over-current, 17:10 and 17:16 | **0x50000** (under-voltage and throttling occurred at 17:08:40) |
| After the power cycle, 17:16 to 17:30 | 0x0 |
| 21 Dec 08:05 to 08:19 (reboot, Part F, end) | 0x0. End: 44.0 °C, 578 MB free, fleet program 74 MB |

## Open problem: the chip's output echoed back on first open
- **What happens.** At every attach after a plug-in or a Pi boot, the node answered our first `id` with a line
  like `# ? # BOOT node-fw-vid` or `# ? # BOOT node-fw-v ), pid`. That is its own boot text, echoed back as
  input, with our `id` stuck on the end.
- **The likely cause.** A freshly created tty has echo on. The chip sends its buffered output the moment the
  port opens, before pyserial has switched the port to raw. Echo seems to be needed only on the first open
  after a plug: the program re-read `id` 3 s later and every chip answered normally.
- **Why it matters.**
  - The contract says an empty line stops the wheel, and any unknown line stops a running serial loop.
  - An echoed fragment can be either.
  - Today it errs toward stopping, and only on attach, but it is input the program did not choose to send.
- **Why I did not fix it.** Every fix I can see from this side either has the same race (setting termios from
  a udev rule) or needs replug experiments to prove, and Scott had had enough of plugging for one day.
- **Options:**
  1. **Node side:** ignore input lines that start with `#`, `R `, `L ` or `C ` (the node's own output). This is
     a candidate request.
  2. **Fleet side:** a udev rule that sets `raw -echo` at plug time. This would need measuring over many plugs.
  3. **Fleet side:** after attach, send nothing until a quiet spell, then one `id`. This only moves the problem.

## What version 5 lacks for the page (candidates for `requests-to-node/`)
1. **`ibus_sw_on_us` is not on the read list.** The page assumes 1700 µs for "switch on". Reading it is a
   `cfg get` and needs only a yes from chat to add it to the closed list; it needs nothing from the node.
2. **The brake channel (`ibus_brake`)** is likewise not on the read list. The panel cannot name a brake channel
   if one is set.
3. **No line says when the drive armed.** `ph=` changes from `idle` and `arm=` flips, but a short `#` line on
   arm and disarm would make the event list read better. This is a small request.
4. **The echo above:** node-side tolerance of its own output lines as input (option 1).

## What I would question
- **The port is not shown on the card.** Scott's one-port-per-wheel layout would be easy to check if each card
  showed its port (`1-1.2`) and marked a chip in another wheel's port. This is a small page change for a later
  task.
- **The disagreement tolerance** (25 µs on sticks, held 2 s) is a guess. It needs two real chips on one real
  receiver to set, and that waits on the radio harness.
- **STALE 5 s** comes from reading the contract (idle `R` every 2 s, up to one period late), not from
  measurement.
- **Part F's second open** is a bench trick, not fleet code. It worked here, but it is two writers on one port.
- **USB power for nodes on the Pi.** One fault on one port took the whole USB hub and the Pi's 5 V down for 6 s,
  and the hub stayed hung. When the chips go on the robot, think about a powered hub or the node boards' own
  supply.
- **Bench instructions should use Scott's labels.** His chips are labelled by wheel (left front and so on), not by
  S3 number. Instructions should name the wheel label, the cable and the port name. I switched to that mid-task;
  directives could say so.

## Files
- **Core:**
  - `hovernode_fleet/protocol.py`, `node.py`, `fleet.py`, `stats.py`, `page.py`, `__main__.py`;
  - new: `transmitter.py`;
  - `standin/node.py`, `standin/__init__.py`.
- **Tests:** `tests/test_protocol.py` (rewritten on real lines), `tests/test_core_standin.py`, new
  `tests/test_v5.py`.
- **Deploy:** `deploy/hovernode-fleet.service`, `deploy/hovernode-fleet-standins.service`, `deploy/README.md`.
- **Tools:** `tools/task05_selffeed.py`.
- **On the Pi,** in `/home/pi/fleet-data/`: `fleet.log`, `fleet-stats.jsonl`, `fleet-events.jsonl`,
  `task05_feed.log`, and the stand-ins' files from the 20 s trial.
- **Pictures in `media-pending/`:**
  - `2026-12-21_0813_fleet-real-chips-LF-RR-after-pi-restart.png`;
  - `2026-12-21_0817_fleet-selffed-forward-LF-RR.png`;
  - `2026-12-21_0817_fleet-selffed-turn-right-LF-RR.png`;
  - `2026-12-21_0817_fleet-selffed-spin-right-LF-RR.png`.
