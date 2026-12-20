# Task 5: bring the fleet program up to interface version 5, and put the four real skid4 chips on the page

Written by chat 2026-12-20 15:10 Phoenix. It replaces the Task 5 of 19 Dec, which was written for firmware v2.8
and never run (kept in `handoff/withdrawn/`). Read `STATE.md`, then `docs/node-side-update-2026-12-20.md`, then
the contract from the top: `..\CNC-fusion-bridge\projects\hoverboard-node\NODE-INTERFACE.md`, **version 5,
firmware v2.12b-t91**, and `replies-to-fleet\reply-001-003.md` beside it. Read-only, as always.

Where things stand: the node firmware is frozen for phase 1. All five chips run v2.12b. The fleet program was
written against v2.8 and matches `R` lines against their full pattern, so today it would drop every `R` line a
node sends. The chassis exists (a milk crate on four wheels) but there are no circuit boards, so the four skid4
chips are bare boards with header pins. Scott wants them on the Pi and on the page.

**No motion command and no `k` is sent by the fleet program in this task. Nothing is saved on any chip.**

## Part A: the core speaks version 5 (PC, tests first)
1. `id` gives `iface=`. The core supports 5. A node reporting another version is shown with a clear
   "interface N, not supported" mark and is not parsed further.
2. `R`: the tail after `stops=` is `vt= en= arm= ph= rx= rxsame= src=`, with `-` where a mode has no such fact.
   Still one full pattern per line; a line that does not match is dropped and counted. Take real v2.12b lines
   for the tests from the node repo's logs (read-only), and say which log each came from.
3. The new `C` line in radio mode (14 channels and the link word). `id` and `s` end in `unlock=`. Stop codes
   18 and 19. The fault and stop words refreshed from the contract's tables.
4. Speed target now comes from `R` `vt=` when there are no `L` lines.
5. The closed list of lines the core may send grows by reads only, for what the page needs to label the
   transmitter: `cfg get` of `side`, `fwd_dir`, `mode`, `speed_max`, `unlock`, `ibus_thr`, `ibus_steer`,
   `ibus_enable`, `ibus_range`, `ibus_auto`, `range_lo`, `range_mid`. Still never `wifi_pass`.
6. The stand-in speaks version 5 the same way, so the tests and demos stay honest.

## Part B: what the page shows now
1. Per node: radio link in the contract's sense. `rx=ok` "frames changing", `rx=same` "unchanged for N s"
   (never "link OK": section 5 says why), `rx=lost`, `frozen`, `none` shown as faults. Enable, armed, phase.
   **Who is commanding: `src=radio` or `src=usb`**, shown plainly. Locked or unlocked.
2. One transmitter panel for the machine, from the `C` lines: throttle, steering, enable, speed range and the
   manual/brain switch by name (using each node's channel settings), the other channels by number, and
   channel 14 as signal strength. **If the nodes disagree** (one says `lost`, or its channels differ), say
   which node. That is the first thing to look at when one receiver feeds four nodes.
3. From the withdrawn task, still wanted: last stop with its age; the node's last `#` line as plain text after
   the password filter; a per-node event list (attached, detached, restarted, stop, fault, mode, brake, who is
   commanding, dropped line), last 50 in memory and all appended to a log on the Pi; browser count.

## Part C: configure, small
Closed list also gets `identify`, `cfg set name|machine|position <text>` (text checked first by the contract's
rules) and `cfg save` behind a separate confirm. A `--read-only` start option removes all of it. Stand-in and
tests to match. **On the real chips in this task use only `identify`.** Their names and positions are already
set and saved by the node side; do not change or save anything on them.

## Part D: a service
`hovernode-fleet.service` on the Pi: starts at boot, real nodes only, port 8080, logs under
`/home/pi/fleet-data/`, restarts on failure. Unit file in the repo with a short install note. A second unit for
the stand-ins, not enabled.

## Part E: the four real chips (bench, with Scott)
The chips are bare boards with soldered header pins. **They must sit on wood, cardboard or plastic, never in or
on the steel crate, and not touching each other.** Say so before he plugs anything in.
1. Chime. Ask Scott how many USB-C **data** cables he has. The Pi has four USB ports and S3-02 is in one. Ask
   him to unplug S3-02 from the Pi (where it goes next is his choice) and plug in as many skid4 chips as he has
   cables for, one at a time, waiting for your word between each.
2. After each: its by-id entry, `id` reply, firmware and interface, `get_throttled`. Expected chips:
   S3-01 `...BD:30` LF, S3-03 `...5C:74` RF, S3-04 `...96:54` LR, S3-05 `...13:CC` RR, machine `skid4`, serial
   mode, locked. If a chip reports anything else, stop and say so.
3. The page should place each one by its own saved position. For each chip press Identify and chime: Scott
   confirms the chip whose light flashes white is the one he marked with that position.
4. Restart the Pi once (chime, his yes first) with the chips attached. Does the service come back by itself?
   What did the chips do: `boot=` and `rst=` before and after. That tells us whether restarting the brain
   restarts the nodes.
5. Screenshot of the page with the real chips in place.

## Part F (optional, same sitting): the page showing a driven machine, with no radio harness
The contract's section 10 lets a chip feed itself radio frames. With the service stopped, a bench script
(`tools/`, not fleet code) sends each attached chip: `sim on`, `cfg set mode ibus`, `inject ibus good`, and
`inject ch` values for enable on and a throttle and steering, keeping one unused channel changing so the
frozen-radio rule stays quiet. Service started: the page should show skid4 driving, the left pair and right
pair differing as the steering asks. Try forward, a turn, a spin on the spot; screenshot each. Then restore:
`inject off`, `cfg set mode serial`, `sim off`, and `s` on each to confirm serial mode, loop off, duty 0,
sim 0. Nothing saved. These are not motion commands, and nothing is wired to these chips.

## Pictures
Screenshots to `..\CNC-fusion-bridge\projects\hoverboard-node\media-pending\` as
`<date>_<time>_fleet-<what>.png`.

## Not in this task
No `v` from the fleet program. No radio harness (the node side has not given the resistor value). No MCP.

## Report: `handoff/task05_from_code.md`, short summary to Scott
What changed in the core; tests; which chips were attached and what `id` said; the Identify check; the answer to
E4; Part F done or skipped; power readings; anything in version 5 the page wanted and could not get (as
candidates for `requests-to-node/`); what you would question.
Commit with this task what chat has written since Task 4: `chassis/`, `docs/node-side-update-2026-12-20.md`,
`requests-to-node/004-...`, `handoff/withdrawn/`, and `STATE.md`. Update `STATE.md` (next task 6). Push.
