# Task 4 report: soak on the Pi

## First half: what is running (Code, 2026-12-18 06:20 Phoenix)

**Timing:** the directive was written for last night, but Scott said "run task 4" at 06:12 on the 18th. The
soak therefore started in the morning, at **2026-12-18 06:14:38**, and runs until Scott says "finish task 4".
Battery out, transmitter off, no hands. `get_throttled` 0x0 at the start.

### Added (commit `93d15e1`, 86 tests pass on the PC and on the Pi)
- `--stats-log <file>` on the fleet program (`hovernode_fleet/stats.py`) appends one JSON line a minute:
  - time and Unix time;
  - for the process: RSS (MB), CPU seconds, OS thread count and open file count, all from `/proc` on Linux;
  - per node: chip id, stand-in or not, connected, lines, dropped, other, withheld, `boot`, `ms`, age of the last
    line, restarts, and the restarted mark.

  It holds counters only, never a raw line. Its test checks the fields and that each record is one JSON line.
- `tools/task04_pi_stats.sh <stand-in pid> <file>` appends one JSON line a minute: the stand-in process's RSS
  and CPU seconds; the Pi's available memory, temperature, load averages and `get_throttled`.
- **Stand-in timetable, from config with no new machinery** (`tear_every_s`, `restart_every_s`):
  - LF (`FF:FF:00:00:00:01`) tears one line every 600 s. A timetabled tear cuts the line in half, so it can never
    still match its pattern. **Expected: LF `dropped` = whole minutes run ÷ 10.**
  - RF (`FF:FF:00:00:00:02`) restarts every 3600 s. **Expected: RF `restarts` = whole hours run, and `boot` =
    hours + 1.**
  - LR and RR are plain. **Expected: 0 dropped, 0 restarts.**
  - The stand-in process logs each timetable event with its time, and prints the totals when it stops. A test
    checks the counting (6 tears and 2 restarts in 61 s at 10 s and 25 s periods, every tear dropped).
  - The pty server now counts a partial write as dropped bytes (before, the remainder was lost uncounted).

### Running on the Pi (all started by hand with `setsid nohup`, no service)
| Process | PID | Started as (from `/home/pi/hovernode-fleet`) |
|---|---|---|
| stand-ins | 4286 | `.venv/bin/python -m hovernode_fleet.standin config/standins.json` |
| fleet program | 4288 | `.venv/bin/python -m hovernode_fleet --standins config/standins.json --stats-log /home/pi/fleet-soak/fleet-stats.jsonl` (four stand-ins plus S3-02, page on 8080, no browser open) |
| Pi stats | 4289 | `bash tools/task04_pi_stats.sh 4286 /home/pi/fleet-soak/pi-stats.jsonl` |

Files, all in `/home/pi/fleet-soak/`:
- `fleet-stats.jsonl` and `pi-stats.jsonl`, the two stats files;
- `fleet.log` (attach and detach events, and page tick rates while a browser is open);
- `standins.log` (timetable events);
- `pi-stats.log` (errors only);
- `standins.pid`, `fleet.pid`, `pi-stats.pid` and `started`.

**Proof that it outlives SSH:** the starting SSH session closed. From a new login at 06:16:12, both files had
grown from 1 line to 2, and all three processes had parent PID 1 and sessions of their own. Nothing runs on the
PC, so the PC can be shut down.

First full record (06:15:39):
- fleet program: 70.1 MB RSS, 13 threads, 47 open files, 12.6 CPU s;
- S3-02: `boot=13`, `ms=46140991`, 31 lines, 0 dropped;
- each stand-in: 2,167 lines, 0 dropped;
- Pi: 733 MB available, 40.2 °C, throttled 0x0.

**To stop it by hand:**
```
ssh fleet-brain 'kill $(cat /home/pi/fleet-soak/{pi-stats,fleet,standins}.pid)'
```

## Second half: the results (Code, 2026-12-19 07:00 Phoenix)

Scott, 06:50: "Okay, we've been running the silk test for a very long time. It's ready to stop it and evaluate
results."

I copied both stats files and the logs off the Pi first, then stopped the three processes with SIGTERM at
06:50:16. Each stopped cleanly: the fleet program detached all five nodes, and the stand-ins printed their
totals. Morning log: `logs/2026-12-19_task04.log`. Stats: `logs/2026-12-18_task04_fleet-stats.jsonl` (1,476
records) and `logs/2026-12-18_task04_pi-stats.jsonl` (1,474 records). Both hold counters only. I checked every
key: times, chip ids, counts, `boot`, `ms`, memory, CPU, temperature and load. There are no raw lines.

**It ran 24 h 35 min** (2026-12-18 06:14:38 to 2026-12-19 06:50:16). Every minute has a record; no gap in
either file.

**Not as the directive said:** a browser on this PC (192.168.1.10) was connected to the page from 2026-12-18
07:25 until the stop, as the page-tick lines in `fleet.log` show. It was not mine; my browser pane was closed.
So for 23.4 of the 24.6 hours, the numbers include serving one browser 10 times a second.

### The fleet program
| | Start (06:15) | End (06:49) | Highest | Trend |
|---|---|---|---|---|
| Memory (RSS) | 70.1 MB | 79.8 MB | 79.8 MB | Three steps, then flat: +1.8 MB at 06:59, +3.6 MB at 07:25 (the browser connecting), +3.7 MB at 13:51. **From 14:15 to the end (16.5 h): 79.73 to 79.76 MB, about 0.002 MB/h.** It does not climb |
| OS threads | 13 | 19 | 19 | +6 when the browser connected at 07:25, then constant |
| Open files | 47 | 48 | 49 | 48 after the browser connected; one extra for a minute about 35 times, always back to 48 |
| CPU | | | | 19.8 % of one core on average (with the browser) |

The page held 9.7 to 10.0 ticks/s for the browser, at 2.7 ms per tick.

### Per node (end counts)
| Node | Lines | Dropped | Other | Withheld | Boot | Restarts | Expected |
|---|---|---|---|---|---|---|---|
| LF `FF:FF:00:00:00:01` (tear every 10 min) | 3,195,075 | **147** | 0 | 0 | 1 | 0 | 147 tears (stand-in's own count: 147) ✔ |
| RF `FF:FF:00:00:00:02` (restart every hour) | 3,195,483 | 0 | 360 | 0 | **25** | **24** | 24 restarts, boot 25 ✔; other = 15 lines of each restart's ROM banner and setup lines, × 24 |
| LR `FF:FF:00:00:00:03` | 3,195,075 | 0 | 0 | 0 | 1 | 0 | ✔ |
| RR `FF:FF:00:00:00:04` | 3,195,075 | 0 | 0 | 0 | 1 | 0 | ✔ |
| S3-02 `D4:05:92:40:EF:FC` | 44,252 | **1** | 0 | 0 | 13 | 0 | see below |

Each stand-in's lines arrived at 36 a second for 24.6 h. The pty server dropped 0 bytes. Every timetabled event
was counted exactly once, and nothing else was dropped.

### S3-02 overnight
- **`boot=13` from start to end: no restart.** The morning check used a plain open and sent `id` and `s`:
  `mode=serial`, `loop=off`, `duty=0.0`, `in=serial sim=0`, `flt=0 stop=13 stops=2`, still `boot=13`. Its `ms`
  puts the last restart 37.4 h ago.
- **One torn line, the first seen from the real node: 2026-12-19 03:49:47, an `R` line.** No line was missing.
  Lines plus dropped over 88,445 s came to 44,222, against 44,223 expected at one `R` every 2 s. So characters
  went missing inside the line; the line itself was not lost. One in 44,253 lines.
- **No gap over 5 s.** Every minute brought the expected 30 lines, and the age of the last line never passed
  2.4 s at a sample.
- **Clock: the node's `ms` ran slow against the Pi's clock**, by 4.40 s over 24.6 h. That is a straight line:
  −1.03 s at 6 h, −2.15 s at 12 h, −3.23 s at 18 h, −4.32 s at 24 h, so about 0.18 s/h or −50 ppm. There was no
  step. The Pi's clock is synchronised by NTP (`timedatectl`: synchronized yes). This was measured from each
  sample's `ms` against the Pi's time when that `R` line arrived.

### The Pi
- `get_throttled`: **0x0 at all 1,474 readings**, and at the start and end.
- Temperature: 38.6 to **45.1 °C** (highest 06:43 on the 19th).
- Available memory: 733 MB at the start, **672 MB lowest** (01:57), 675 MB at the end.
- Load average (1 min): 0.77 at most.
- Stand-in process: 13.6 to 13.7 MB, flat; 9.3 % of one core.

### Stopped, crashed or reconnected
Nothing. `fleet.log` holds only: the 5 attaches at 06:14:39; NiceGUI ready; the 147 LF tears and 24 RF
restarts, as timetabled; S3-02's one torn line; the page ticks; and the 5 detaches at the stop. No error or
traceback in any log. The kernel log has no USB events in the whole run.

### A correction to the Task 3 report
The morning `id` reply says `side=left` for S3-02. In Task 3 I wrote that it had no side set. Its steering
(backward on left, forward on right) is simply what a left wheel does. **Candidate 4 in that report was my
misreading. Drop it.**

### What I would question
- **The node clock runs slow by 50 ppm.** That is more than a typical crystal error. It matters only if the
  fleet ever lines up nodes by their `ms`; a common time base would need correcting for it. A question for the
  node side, not a fault.
- **One torn `R` line from a real node in 24.6 h.** The fleet handled it as designed (dropped and counted). It
  is still worth one line to the node session, alongside request 003, because the contract says `R` lines came
  through whole in its bench logs.
- **The three memory steps** came at the browser connecting and at two other times (06:59 and 13:51) with no
  event in the log. They are most likely Python's allocator growing an arena once, since memory was flat for
  16.5 h afterwards. A longer run with no browser would settle it.
- **The stats log is worth keeping as is.** For the page it may want the browser count, which I could only
  infer from the tick lines.
