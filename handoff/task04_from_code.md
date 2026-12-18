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

## Second half: the results
(Written on "finish task 4".)
