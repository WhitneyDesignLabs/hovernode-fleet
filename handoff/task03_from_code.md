# Task 3 report: fleet core, stand-in, first page

Written by Code 2026-12-17 19:35 Phoenix. Battery out throughout (Scott, in words, 18:22: "Yes, the battery is
still unplugged. Proceed to test as needed."). Session log: `logs/2026-12-17_task03.log`. Power on the Pi:
`get_throttled` 0x0 at the start, at every reading in between (66 samples in the 10-minute window, and at each
Part E step with the receiver on the Pi's USB 5 V), and at the end. 41 to 42 °C.

## What was built and how to start it
- `hovernode_fleet/`: the core, about 1,100 lines of our own Python on pyserial.
  - `transport.py` is the one seam. On Linux it opens plainly and never writes DTR or RTS; on Windows it uses the
    contract's rule. It discards everything up to the first line end, and also waits for 0.3 s of quiet before
    the first `id`.
  - `fleet.py` finds nodes by 303A:1001 and the chip id. Ports that come and go are attached and dropped.
  - `protocol.py` parses every line against its full pattern. It holds the only place that builds outgoing lines:
    a closed list of five (`id`, `cfg get cpr|name|machine|position`). Anything else raises, an empty line above
    all. Password lines (`# wifi on ...`, `# cfg wifi_pass=`, the whole `cfg export` block, and any line hinting
    at one) are counted as "withheld" and never stored, logged or shown.
  - `node.py` holds one record per node: identity, cpr, mode, R and L fields, speed in wire and machine sign,
    age, a restarted mark, and fault and stop codes in words.
  - `layout.py` and `machines/skid4.json` place nodes. Nothing anywhere fixes the node count.
- `hovernode_fleet/standin/` is the stand-in. Its top says it is **not the firmware**. It runs in-process or as
  Linux ptys. The `skid4` script cycles stop, forward, stop, reverse, stop, spin. It can tear a line, restart,
  go silent or start mid-line. `config/standins.json` lists four stand-ins with `FF:FF:...` chip ids.
- `hovernode_fleet/page.py` is the NiceGUI page: read-only, ticking 10 times a second. Each card has a tread
  graphic moving at the measured speed, name, position, last four of the chip id, direction, speed and target
  (machine sign), mode, duty, brake, fault and last stop in words, and boot. Its badges are STALE (3 s),
  RESTARTED, STAND-IN, SIMULATED WHEEL, SETUP MODE, CHIP ID MISMATCH and DISCONNECTED. Unplaced nodes have a
  row of their own.
- Bench scripts (not fleet code): `tools/task03_port_sample.py` (Part D, reads only) and
  `tools/task03_radio_bench.py` (Part E).

Start on the Pi, by hand (no service):
```
ssh fleet-brain
cd ~/hovernode-fleet && git pull
.venv/bin/python -m hovernode_fleet.standin config/standins.json &     # stand-ins, only if wanted
.venv/bin/python -m hovernode_fleet --standins config/standins.json   # page on http://<pi>:8080
```
Leave out `--standins` for real nodes only. Add `--no-usb` for stand-ins only. Ctrl-C stops it.
Both are stopped now. S3-02 is on USB, not opened.

## Tests
84 pass on the PC (Python 3.14) and on the Pi (3.13.5, 3 s). They cover everything in A3 to A5:
- the closed list and each refusal (empty, blank, motion, `k`, `cfg export`, `cfg get wifi_pass`, `wifi on`,
  a trailing newline, not a string);
- real Task 2 lines parsed;
- torn lines counted and dropped, other kinds counted by kind, and code words;
- password lines and the export block withheld, including torn password lines;
- the first partial line discarded;
- identity and cpr asked at attach and again after a restart;
- the L to R speed fallback after 1 s, and machine sign on left and right;
- restart marked on a `boot=` rise, on `ms` going back, and on a boot line;
- stale at 3 s;
- `x` giving stop 1 in words;
- chip mismatch;
- every stand-in misbehaviour, with only allowed lines sent throughout;
- fleet attach, unplug and reattach;
- the serial open per OS (a fake Serial records that Linux never touches DTR or RTS).

Found and fixed while running on the Pi: the stand-in could take up to 2 s to send an `R` line after its wheel
started, so the page showed duty 0.0 % on a turning wheel. A test now covers it.

## C4 numbers (Pi 3B)
| What | Result |
|---|---|
| Install | `pip install nicegui pyserial pytest` in a venv: **134 s**, all wheels, nothing compiled. 54 packages (pinned in `requirements.txt`). Venv 126 MB; disk +162 MB |
| Memory after 10 min, one browser open | fleet program **75 MB** RSS, flat from 74.8 to 75.0 MB over the 10 minutes; stand-in process 14 MB. Pi: 224 MB used, 680 MB available of 904 |
| CPU, four stand-ins moving and S3-02 attached, 589 s window | fleet program **18 % of one core** (106 s of CPU); stand-in process 7.5 %; whole Pi 6.7 % of its four cores. Load average 0.3 to 0.5 |
| Page keeping up | Yes. Server side: **10.0 ticks/s**, 0.4 ms mean per tick on the PC and 2.7 ms mean (4.1 ms worst) on the Pi with five nodes. The browser received 10 updates a second. In the built-in browser each moving tread restyled 5 to 7 times a second; Scott, on his own screen: "The wheels are clearly showing a representative speed." |
| Power | 0x0 at start and end, and at all 66 samples in between |

## Part D, in one line
**Passed: no restart.** 50 plain opens 1 s apart and 5 rounds of open, `kill -9`, plain reopen, all with `boot=13`,
no boot banner, and `ms` never going backwards.

Two notes. My first run had a 3 s read window, too short for the 2 s idle `R` rate plus the discarded first line,
so 3 readings came back empty; I fixed the script and ran it all again. In the rerun, one reading (open 2) had an
`ms` 20 s ahead of the clock compared with open 1. The likely cause is that the first `R` after a long close came
out of a buffer: `boot` was the same, there was no banner, and the following readings ran with the clock. A 30 s
close did not repeat it (that first `R` arrived at once on open, but it was current).

## What Scott saw
"I see 4 wheel nodes at the top and a 5th one down below that is unknown or something like that. Unplaced, I think
is what it says. It looks great. The wheels are clearly showing a representative speed. Layout is nice. I like it
a lot. I don't have any negative feedback, at least at this time. I have not given it the full-on scrut, but it
looks pretty good to me."

Picture: `media-pending/2026-12-17_1856_fleet-standins.png` (the stand-ins mid-spin, S3-02 unplaced).
**No picture from Part E: I did not take one while it ran.** The page values are in the log.

## Part E: done
The bench script sent `sim on` and `cfg set mode ibus` with the fleet program stopped. Nothing was saved. The
node answered: SIMULATED WHEEL, real speed output held at 0; `cfg mode=ibus (in use; cfg save to keep)`; and
"safe start ... throttle to neutral to arm". The page then showed S3-02 as mode `ibus` with the SIMULATED WHEEL
badge.

| Step (Scott) | Page, S3-02 card |
|---|---|
| Transmitter on, enable off | still, duty 0.0 %, fault none, no stop. Nothing on the page shows the radio link |
| Enable on, stick neutral | unchanged; one more `#` line counted (likely arming; its words are not shown) |
| Forward, about half | ▲ FWD +0.22 to +0.23 turns/s, target +0.22, duty 3.0 %; then still |
| Back, about half | ▼ BACK −0.17 to −0.18, target matching, duty 2.5 %; at neutral target −0.00 and duty 0.0 % while the wheel coasted −0.09, −0.05; still about 3 s later |
| Steer left, half | ▼ BACK −0.08, duty 1.7 % (S3-02 has no side set) |
| Steer right, half | ▲ FWD +0.08 to +0.10, duty 1.8 % |
| **Enable off** (sticks centred) | still, 0.0 %; **last stop "enable switch or channel off (1 stops)"** |
| Enable on again, then **transmitter off** (Scott left it off well over 10 s) | **no change at all**: still, fault none, last stop still the enable one. With nothing turning the node recorded no stop, and nothing on the page shows the radio is gone |

The page was recorded by a script in the browser 5 times a second, keeping only changes. I missed recording the
first forward try, and Scott repeated it.

Restore, with the fleet program stopped: `cfg set mode serial`, then `sim off`, then `s`. The status line read
`in=serial sim=0`, `loop=off`, `duty=0.0`, `boot=13` (no restart in Part E) and `stop=13 stops=2` (settings
changed). Nothing saved.

## Candidates for `requests-to-node/` (chat writes them)
1. **The radio link is not visible.** `R` has `in=ibus` but nothing about the receiver: no frames fresh or lost,
   no enable state, nothing on armed. With the wheel still, a transmitter turned off left no trace in `R` or in
   the stop code. Wanted: an `R` field (for example `rx=ok|frozen|lost en=0|1 arm=0|1`).
2. **Arming and safe-start lines have no pattern in the contract.** Examples are `# drive: safe start: settings
   changed; throttle to neutral to arm | t=... ms` and `# input mode ibus: ...`. The fleet can only count them as
   "other": 63 by the end of Part E. A fixed form would let the page say "waiting for neutral", "armed" and so on.
3. **Radio lost while armed but idle gives no stop record.** Confirm that is intended (stop 10 only while a loop
   runs?) and say so in the contract.
4. **A node with no `side` set in `ibus` mode:** what does steering do? S3-02 turned backward on left steer and
   forward on right steer, as a left wheel would. The contract should say.
5. **Output held while no host reads:** once, the first `R` after reopening was about 20 s old. Ask whether the
   node buffers output while the port is closed, and how much. The fleet copes either way, because it judges by
   `ms` and `boot`.
6. **The target exists only in `L`.** When the loop stops, the page has measured speed from `R` `tps=` but no
   target, so it shows "target -". A target field in `R`, in turns/s, would close that gap.

## What I would question
- **The R-average fallback** makes a small jump when `L` lines stop. It went from +0.05 to +0.07 (avg) for one
  reading before reaching still, because `tps` is an average over the last `R` interval. It is harmless, but the
  1 s switch rule may want a look once real wheels run.
- **"Last stop" is sticky.** It shows the most recent stop since boot. After enable was turned back on, the card
  still said "enable switch or channel off", which reads like a current state. Perhaps show how long ago it
  happened.
- **The `#` lines are only counted.** Showing the last safe `#` line on the card would have told Scott "armed"
  during Part E. The password filter runs first, so this could be done safely, but it is a choice for chat.
- **The page keeps no history.** I had to record Part E with a script in the browser. A short per-node event list
  (restarts, stops, mode changes) on the page or in the log would make bench sessions reviewable.
- **One reading thread per node.** At 18 % of one core for five nodes, the 3B has room, but I did not profile
  where the time goes (threads, the parser or NiceGUI). Worth a look before many more nodes.
- **NiceGUI on trial: I would keep it.** The install took 2 minutes with nothing compiled. It uses 75 MB and
  updates at 10 per second easily. The one surprise was `ui.html` needing `set_content`.
- **The stand-ins' `in=ibus` is cosmetic.** They have no radio state to show, which mirrors gap 1.
