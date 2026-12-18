# Task 4: overnight soak on the Pi. Two short visits: start it tonight, read it in the morning

Written by chat 2026-12-17 19:45 Phoenix. Read `STATE.md` and `handoff/task03_from_code.md` first.

Scott is going to bed and will shut the PC down. The Pi stays on. The aim is to learn what the fleet program
does over many hours with nobody watching: does its memory creep, does it lose lines, does S3-02 ever restart,
does the Pi's power hold. **No hands, no motion, battery out, transmitter off.** The fleet program's closed list
is unchanged: it still cannot send a motion command or `k`.

## Tonight (keep it short; Scott is waiting to shut down)
1. Add one small thing to the fleet program: a `--stats-log <file>` option that appends one line a minute, as
   JSON: time; per node the chip id, lines, dropped, other, withheld, `boot`, `ms`, age of the last line, and
   the restarted mark; and for the process its memory (RSS), CPU seconds, thread count and open file count.
   A test for it. This is worth keeping after tonight.
2. Beside it, a bench script on the Pi (`tools/`) that appends once a minute to a second file: the stand-in
   process's memory and CPU, the Pi's available memory, temperature, load average and
   `vcgencmd get_throttled`.
3. If the stand-ins' misbehaviours can be put on a timetable from their config without new machinery, give one
   stand-in a torn line every 10 minutes and another a restart every hour, so the counters have a known answer
   in the morning. If that needs real work, leave the stand-ins plain and say so.
4. Start the stand-ins, the fleet program (four stand-ins and S3-02, page on 8080, no browser open) and the
   bench script so that they **outlive the SSH session and the PC**. Prove it: log out, log in again, and see
   the stats file still growing. Read `get_throttled`.
5. Commit and push what you added. Write the first half of `handoff/task04_from_code.md`: what is running, how
   it was started, the start time, the file paths on the Pi, and how to stop it by hand
   (process ids or one command). Tell Scott it is safe to shut the PC down. Leave `STATE.md` at "Task 4
   running".
If anything does not start cleanly within about 15 minutes, stop everything, say so, and leave it for the
morning. An overnight run is a nice-to-have, not worth keeping Scott up.

## In the morning (Scott says "finish task 4")
1. Read both files before stopping anything. Then stop the three processes cleanly and confirm S3-02 with a
   plain open: `id` and `s` (serial mode, loop off, duty 0, sim 0), and its `boot=`.
2. Report, in the second half of `handoff/task04_from_code.md`:
   - How long it ran. Fleet program memory at the start, the end and the highest, and whether it climbs
     (MB per hour). The same for threads and open files.
   - Per node: lines, dropped, other. For the timetabled stand-ins, counted against expected.
   - S3-02: `boot=` at start and end; did `ms=` keep step with the Pi's clock over the night (drift in seconds);
     any gap in its lines longer than 5 s, with times.
   - The Pi: any `get_throttled` reading other than 0x0, with times; highest temperature; lowest available
     memory.
   - Anything that stopped, crashed or reconnected, with the log lines.
3. Copy the two stats files into `logs/` in the repo (they hold no secrets; check). Update `STATE.md` (next
   task 5). Commit and push.

## Not in this task
No change to what the page shows. No service or autostart (tonight's start is by hand, on purpose). Nothing
sent to S3-02 beyond the closed list.
