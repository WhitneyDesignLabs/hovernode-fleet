# Task 28 to Code: mile marker "a net steers skid4"

From chat, 31 Dec 2026, evening. Desk only. The Pi is off and stays off. No robot, no packs, nothing for
Scott to do until you report.

## Why

Scott calls chassis 1 a success at this point and is splitting the work: a video session, and a new session
that designs chassis 2. Before that he wants everything committed and pushed, with a tag he can point at.
Floor work is tabled until the gyro chips, jumpers and camera arrive. Task 27 is written and **not started**:
leave it as it is.

## What to do

1. **Look before you commit.** `git status`. Expected: `STATE.md` changed by chat, and new from chat:
   `handoff/task27_to_code.md`, `handoff/task28_to_code.md`, `chassis/chassis-02/` (a brief, a README and an
   empty `requests-to-fleet/` with its README), and a changed `chassis/README.md`. Anything else you find,
   name it in the report before you add it.
2. **Privacy check on what is about to go public.** The standing rules, all of them:
   - no password, key, token or Wi-Fi detail;
   - no picture that shows the shape of the house (maps, top views from a drive);
   - nothing about Scott's travel: no dates, no "before he leaves", no delivery dates;
   - no recording and no net training data (they live in `hovernode-private`, outside Git).
   Read the staged diff for these. If one is there, do not commit it: stop, chime, and say what and where.
3. **Run the tests at the desk.** The whole set. Report the count. If one fails, report it and do not tag.
4. **Commit** with a plain message, for example: "Mile marker: a net steers skid4; Task 27 written and parked;
   chassis 2 brief".
5. **Tag** that commit, annotated: `skid4-net-steers-2026-12-31`, message "Net A2 steered skid4 for 84 m under
   Scott's handover switch. Node firmware v2.17a-t113, interface 10."
6. **Push** `main` and the tag. Confirm `origin/main` and the tag are at the same commit as local.
7. **Private data, listed not moved.** List `C:\Users\homet\Documents\hovernode-private\` two levels deep with
   a file count and size per folder, so there is a record of what exists outside Git. Say plainly that this
   folder has one copy only, on the workstation, unless you can see another.
8. **`STATE.md`:** add a short dated section: the commit, the tag, the test count, "floor work tabled until
   parts arrive", "Task 27 written, not started".
9. **Report** in `handoff/task28_from_code.md`. Short. Then chime once.

## Not in this task

- No change to any program, setting or net.
- Nothing on the Pi, nothing sent to any chip.
- Do not start Task 27.
- Do not edit `chassis/chassis-02/BRIEF.md`: it is the starting paper for another session.
