# Task 6 report: echo on first open, two page items, the MCP face

Code, 2026-12-21 09:15 Phoenix. No bench moves by Scott in this task. LF (cable A, LF port 1-1.2) and RR (long
cable, RR port 1-1.5) attached throughout. No motion command, no `k` and no Save were sent, and nothing was saved
on any chip. The only things sent to the chips were the program's own `id`, `s` and `cfg get` reads.

## Summary
- **Part A: did not reproduce.** 36 simulated plug-ins (18 rounds × 2 chips, four ways of re-plugging) caused
  no echo reaction on either chip: 0 `# ?` replies, 0 `# stop` lines, `boot=` stayed 1 and `stops=` stayed 1.
  As the directive says, Part A stops there. No udev rule was installed and the transport was not changed.
  Real plug-ins wait for the new cables.
- **Part B done:**
  - The switch level and the brake channel are read and used.
  - Each card shows its Pi port in Scott's terms, and marks a chip that is in another wheel's port.
  - Checked on the real page: "LF port 1-1.2", "RR port 1-1.5", no mark.
- **Part C done and registered.** The MCP server `hovernode-fleet` runs on this PC and reads a small JSON face
  on the Pi's fleet service. It has five tools, and none can move a wheel. All five tools were called over the
  real MCP protocol against the stand-ins, and the four reads against the real Pi. With Scott's yes it is
  registered with the desktop app, and the app's own session called `fleet_status` and `pi_health` on the real
  Pi at 09:22.
- 248 tests pass on the PC and on the Pi (237 + 11 for the MCP face).
- Power 0x0 at every reading.

## Part A: the echo on first open
**The method** (`tools/task06_replug.py`, run on the Pi as root with the service stopped). A no-hands plug-in
made from sysfs, then an open of the new tty. Each round reads for 3 s and sends nothing. Echo is detected by
the node's own reactions, because `usbstat` counts output only:
- a `# ? <line>` reply means Linux sent the node's own text back to it as a command;
- a `# stop` line, a rise in `stops=`, or a change in `boot=` (which would mean a restart).

Results are in `/home/pi/fleet-data/task06/proof.jsonl` (not in Git).

| Re-plug | Open | Wait after the port appears | Opens | Echo reactions |
|---|---|---|---|---|
| unbind/bind `cdc_acm` | as the fleet transport does today (pyserial) | 1 s, after `udevadm settle` | 10 | 0 |
| unbind/bind `cdc_acm` | early: `os.open`, then raw at once | 1 s | 6 | 0 |
| unbind/bind `cdc_acm` | pyserial | none (immediate, no settle) | 10 | 0 |
| de-authorize the whole USB device | pyserial | 1 s | 10 | 0 |

Across all 36 opens: `boot=1` and `stops=1` throughout. Between 215 and 4712 bytes waited in the tty at
each open (up to 4.7 KB when opened at once), and none of it came back to the chip.

**One fact measured:** in all 6 early opens the port came up with ECHO on (`echo_at_open` true from `tcgetattr`).
So Linux does not keep the raw settings across a re-plug. The echo window exists, but these chips did not
react through it.

**Why I think it did not reproduce:**
- In Task 5, every case was a chip that had just powered on (`rst=POWERON`, up about 2 s), with its boot
  banner and first lines waiting in the tty.
- A sysfs re-plug re-enumerates the USB device but does not power-cycle the chip. The chip is mid-run and
  sends only its periodic lines, so nothing echoed looked like a command it would act on.
- A real plug-in powers the chip. Only a real plug-in, which needs the new cables, can prove or disprove a fix.

**Fixes a and b: not installed.** Both are ready to measure on the first real plug-ins:
- a: a udev rule for 303a:1001 setting raw and echo off;
- b: open raw before the first read, and send nothing until one whole line has been matched.

No DTR or RTS writes were made. The kernel and the tty were not touched beyond the re-plugs themselves.

## Part B: page items (commit `c78628b`)
- **Read list:** `ibus_sw_on_us` and `ibus_brake` were added.
- **Transmitter panel:**
  - Uses each node's own switch level (default 1700 µs until read) for enable, manual/brain and brake.
  - Says where the level came from.
  - If two nodes count a switch as on at different levels, it lists that as a disagreement.
  - Names the brake channel when a node has one.
- **Port on each card:**
  - Shown as "LF port" with the raw `1-1.2` small. Port names live in `config/ports.json` (upper row is front,
    the Ethernet side is left, as in the chassis README).
  - A chip in another wheel's port gets the badge "IN THE RR PORT". It is a mark only; placement still follows
    the chip's saved position.
  - The port comes from pyserial's USB location.
- STALE stays at 5 s.
- The card's words now live in one module, `hovernode_fleet/words.py`, so the page and the MCP face say the
  same thing.

## Part C: the MCP face
**Where it runs: a JSON face on the Pi's service, plus a stdio MCP server on this PC.** Why:
- It is exactly the pattern of Scott's x1 server: an MCP server on the PC that talks HTTP to a Pi
  (Moonraker). The desktop app starts local stdio commands, and every server Scott has is one.
- The MCP SDK and its dependencies stay out of the Pi's pinned venv. The service gains nothing but five small
  FastAPI routes on the NiceGUI app it already serves.
- `--read-only` holds on both sides. The service does not create the identify route at all, and the PC
  server does not register `identify` when it is started with `--read-only` or the service says it is
  read-only.

**What was looked at and reused:**
- `CNC-fusion-bridge/projects/3d-printers/x1_mcp.py`:
  - one file and the official SDK (`mcp` 2.3.0 in `C:\Python314`, `from mcp.server.mcpserver import MCPServer`);
  - `@server.tool()` over a `@logged` wrapper that logs every call and result to a file and turns exceptions
    into text;
  - nothing on stdout, and `server.run("stdio")`.
- `CNC-fusion-bridge/handoff/register_x1_mcp.py` and `REGISTER-X1-MCP.bat`, copied as
  `tools/register_fleet_mcp.py` and `tools/REGISTER-FLEET-MCP.bat`:
  - the same search for the live config (`%LOCALAPPDATA%\Claude-Data\claude_*`, the one with the most
    servers);
  - a dependency check, a timestamped backup, adding one entry, writing through a temp file, checking the JSON
    parses, and keeping every other server;
  - run only with the app fully quit.
  - One change: it prints server names only, never their settings, because another server's entry may hold a
    token.

**Files:**
- `faces/fleet_mcp.py`: the MCP server. Logs go to `faces/logs/fleet_mcp.log`, which Git ignores.
- `hovernode_fleet/api.py`: the routes under `/api/fleet/` (`info`, `status`, `events`, `transmitter`,
  `pi_health`, and POST `identify` unless read-only).
- `hovernode_fleet/report.py`: the texts. Pure functions, tested.
- `tools/task06_mcp_check.py`: a real MCP client over stdio that lists the tools and calls them.

**Rules kept:**
- No tool takes a raw line, a speed, a mode or a setting.
- The only argument any tool takes is a node (position, name, chip id or its last four hex digits) and a count.
- `identify` is the only action. It sends the node `identify` (LED white for 10 s) through the same
  `Fleet.identify` the page's button uses.
- No configure tools.
- Results are in the page's words. The `#` line shown is the one the password filter let through, and a test
  feeds a node its setup-mode line and `cfg wifi_pass=` and checks the password reaches no tool.

**The tools as the MCP server lists them** (from `tools/task06_mcp_check.py`):
- `fleet_status()`: Read-only. Every node the fleet program knows:
  - position, name, chip id, firmware and interface;
  - mode, who is commanding, speed and target (machine sign), duty, brake, fault, last stop with its age;
  - radio link, drive (enable, armed, phase), speed limit (locked or unlocked);
  - live/stale/disconnected, line counters, and the Pi USB port it is in.

  In the page's words. Cannot move a wheel or change anything.
- `node_events(node, n)`: Read-only. The last n events (1..50) of one node, oldest first. Cannot move a wheel
  or change anything.
- `transmitter()`: Read-only. The radio as the nodes see it, the link word per node, and any disagreement.
  Cannot move a wheel or change anything.
- `pi_health()`: Read-only. `get_throttled` in words, temperature, free memory, uptime, and the fleet program's
  uptime and memory. Cannot move a wheel or change anything.
- `identify(node)`: Flash one node's LED white for 10 s. Nothing else: it cannot move a wheel, change a setting
  or save anything. Refused when the fleet program runs with `--read-only`.

**Tests** (`tests/test_mcp_face.py`, 11 tests). Each tool runs against the stand-ins through the same handlers
the routes call:
- names, order and the page's words; no raw `R` or `C` line in a result;
- events found by position, chip id, last four digits and lower case; a bad name is refused and lists the known
  nodes;
- the transmitter panel, including a disagreement;
- `get_throttled` decoded, and what is said off a Pi;
- `identify` flashes RR and only RR, and reports the node's own reply; everything sent was `id`, `identify` or a
  `cfg get` read;
- `--read-only` refuses `identify` and leaves every LED alone;
- every description says it cannot move a wheel, and no tool takes any argument but a node and a count;
- the password never reaches a tool;
- an unreachable service is said plainly.

On top of the tests, all five tools were called over real MCP stdio against the stand-ins, `identify` included
(RR replied `# identify: LED flashes white for 10 s`).

**One real `fleet_status`** (real Pi, 09:09, through MCP stdio):
```
2 node(s), 2 live · this program speaks interface 5 · configure on (page only) · at 09:09:05

LF  name LF  chip D4:05:92:48:BD:30  [live]  port: LF port (1-1.2)
  fw v2.12b-t91, interface 5 · mode serial · commanding: USB (serial mode)
  speed +0.00 turns/s (avg of R), target +0.00 (machine sign: + is forward for the machine) · duty 0.0 %  (cap 13) · brake off
  radio: not in radio mode · drive: serial: no enable, no arming · fault: none
  last stop: enable switch or channel off, before this program attached  (1 since boot) · boot 1  rst POWERON  up 3478 s · speed limit: locked, top speed 1 turns/s
  last line 0.7 s ago · lines 30 · dropped 0 · other 0 · fw v2.12b-t91 iface 5

RR  name RR  chip D4:05:92:40:13:CC  [live]  port: RR port (1-1.5)
  fw v2.12b-t91, interface 5 · mode serial · commanding: USB (serial mode)
  speed +0.00 turns/s (avg of R), target +0.00 (machine sign: + is forward for the machine) · duty 0.0 %  (cap 13) · brake off
  radio: not in radio mode · drive: serial: no enable, no arming · fault: none
  last stop: enable switch or channel off, before this program attached  (1 since boot) · boot 1  rst POWERON  up 3478 s · speed limit: locked, top speed 1 turns/s
  last line 0.6 s ago · lines 31 · dropped 0 · other 0 · fw v2.12b-t91 iface 5
```
`pi_health` at the same moment: power 0x0 all clear, 44.0 °C, 702 MB of 905 MB available, fleet program
73.0 MB. `identify` was not used on the real chips in this task.

**Registration: done, 21 Dec 09:22, with Scott's yes.** Scott quit the app, ran `tools\REGISTER-FLEET-MCP.bat`
and reopened it.
- The live config (`%LOCALAPPDATA%\Claude-Data\claude_<id>\claude_desktop_config.json`) now lists:
  home-assistant, freecad, fusion, d1, mh871, x1, cnc3018 and hovernode-fleet.
- Backup: `claude_desktop_config.json.bak-20261221-092226`.
- The app started the server (`faces/logs/fleet_mcp.log`: SERVER START, identify on). This session then called
  `fleet_status` and `pi_health` through the app at 09:22:58: the same two live nodes in their own ports, and
  power 0x0.
- The batch file's own log was not found in `tools/`. The config, the backup and the app's calls show the
  result.
- The tools the app lists are the five above, with the same descriptions.

The entry it adds is:
```
"hovernode-fleet": {"command": "C:\\Python314\\python.exe",
                    "args": ["...\\hovernode-fleet\\faces\\fleet_mcp.py", "--url", "http://192.168.1.14:8080"]}
```
The script was tested on a made-up config: it adds the entry once, a second run changes nothing, and the other
server and preferences are kept. With `--which` it finds the live config with seven servers.

## Power (`vcgencmd get_throttled`)
| When | Reading |
|---|---|
| 08:51, start | 0x0 |
| After the Part A runs | 0x0 |
| 09:08, before the deploy restart | 0x0 |
| 09:09, through `pi_health` | 0x0 |
| 09:22, through the app's `pi_health` | 0x0 |
| 09:23, end | 0x0 |

## What I would question
- **Part A is still open.** The re-plug proved that the echo window exists (ECHO is on when the port appears)
  but not that it bites without a power-on. Fix a, the udev rule, is cheap, kernel-free and only closes that
  window. I would install it and measure on the first real plug-ins with the new cables, rather than wait for a
  failure to justify it.
- **The MCP face is plain HTTP on the LAN with no password.** So is the page, which can do more (configure and
  Save). It is fine on the home LAN. It needs a decision before lab Wi-Fi (phase 2).
- **The Pi's address is fixed at 192.168.1.14 in the registration.** The Pi gets it from DHCP. A DHCP
  reservation on the router would stop a silent "cannot reach the fleet program" one day.
- **`node_events` reaches only the last 50 events per node in memory.** Older ones are in
  `fleet-events.jsonl` on the Pi. A tool that reads that file was not asked for, and I did not add one.
- **Restarting the service clears what a card knows of a stop's age:** "before this program attached". The node
  keeps the code; the program keeps the time only while it runs. Nothing to fix, but it reads oddly after
  every deploy.
