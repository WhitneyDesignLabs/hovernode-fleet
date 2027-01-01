# Task 28 from Code: mile marker "a net steers skid4"

31 Dec 2026, evening. Desk only; the Pi stayed off and nothing was sent to a chip.

**Done.** Commit `37a1985`, tag `skid4-net-steers-2026-12-31` (annotated, with your message), both on GitHub.
Right after the push, `origin/main`, the tag and the local `main` were all at `37a1985`. This report and the
`STATE.md` section came after it, so `main` is now one commit past the tag.

## What was in the commit

- As you expected: `STATE.md`, `chassis/README.md`, `chassis/chassis-02/` (brief, README, the README in
  `requests-to-fleet/`), `handoff/task27_to_code.md`, `handoff/task28_to_code.md`.
- **One more, mine:** `handoff/task26_from_code.md`, one line: Scott's pack readings after the session, front 40 V
  and rear 38 V (before it 40.73 and 38.0).
- Nothing else was lying about: no stash, no other branch.

## Checks

- **Privacy:** the new files read in full and the staged diff scanned. No password, key or Wi-Fi detail; no
  picture (no binary file at all); nothing about travel; no recording and no training data.
- **Tests:** the whole set, **1262 passed, 3 skipped, none failed.**

## What exists only outside Git

`C:\Users\homet\Documents\hovernode-private\`: 8683 files, 456 MB. Of that, `net-venv` (8111 files, 262 MB) is
only installed Python packages and can be made again; **the rest is 572 files, 194 MB.** MB are rounded.

| Folder | Files | MB | Second level (files) |
|---|---|---|---|
| `2026-12-28_task13_partD` | 5 | 2.9 | `run` 3 |
| `demonstrations` | 1 | 0.6 | |
| `net-data` | 38 | 48.3 | `2026-12-31` 27 (22.0 MB), `2026-12-31-task26` 11 (26.2 MB) |
| `net-venv` | 8111 | 262.3 | `Include` 0, `Lib` 8094, `Scripts` 15 |
| `net-work` | 6 | 0.2 | |
| `pi-2026-12-29` | 68 | 10.6 | `bench` 62, `recordings` 5 |
| `pi-2026-12-29-t17` | 33 | 2.0 | 8 run folders `t17-...`, 4 each |
| `pi-2026-12-30-height` | 3 | 0.4 | |
| `pi-2026-12-30-t19` | 67 | 5.1 | `recordings` 6, 12 run folders `t19-...`, 5 each |
| `pi-2026-12-30-t20` | 78 | 8.1 | `bench` 61, `cover` 1, `recordings` 10 |
| `pi-2026-12-30-t21` | 11 | 11.5 | `bench` 1, `recordings` 5 |
| `pi-2026-12-30-t23` | 14 | 4.4 | `bench` 2, `recordings` 4 |
| `symbols` | 4 | 14.7 | |
| `t103` to `t108` | 41, 24, 8, 26, 5, 9 | 3.7, 0.7, 1.0, 3.0, 2.5, 20.7 | |
| `t109` | 16 | 15.6 | `1614` 8, `fetch` 8 |
| `t110` | 12 | 7.3 | `1636` 12 |
| `t111_flash` | 14 | 0.1 | `1228_1134` 14 |
| `t111_req013` | 3 | 0.2 | |
| `t112` | 80 | 27.0 | `1228_1142`, `_1330`, `_1439`, `_1446`, `_1624`, 16 each |
| `t117` | 4 | 0.0 | |
| `t22-phone` | 1 | 3.0 | |
| (loose) | 1 | 0.0 | `pi_host.txt` |

**This folder has one copy only, on the workstation.** I found no second one: it is not a Git repository, and
the only backup folder I saw on the PC's other drives is from June 2026, older than all of this. The Pi's card
should still hold its own copy of the newest recordings, but that is not checked (the Pi is off), and it is not a backup:
the card before it broke. Proposal: Scott copies the folder, without `net-venv`, to another drive or a stick.

## Not touched

No program, setting or net changed. Task 27 not started. `chassis/chassis-02/BRIEF.md` committed as chat wrote it.
