# Task 1: create the hovernode-fleet repo and provision the Raspberry Pi 3B

Written by chat 2026-12-17 16:40 Phoenix. Read `STATE.md` in this folder first. It holds the standing rules.

This is the first task of a new project. The folder `C:\Users\homet\Documents\hovernode-fleet` exists and holds
`STATE.md`, `handoff/` (this file) and an empty `requests-to-node/`. It is not a Git repo yet. Scott is at the
desk in Arkansas with a Raspberry Pi 3B (no card in it), a new 128 GB SD card in the workstation's reader, and
an Ethernet cable to the house router.

**No node is touched in this task.** No chip is plugged into the Pi. No fleet code is written.

## Part A: the repo
1. `git init` here, default branch `main`.
2. Add:
   - `README.md`: ten lines at most. What it is (take it from `STATE.md`), that it is at the very start, and a
     link to the public node repo `hoverboard-motor-node`.
   - `LICENSE`: the same licence as the public `hoverboard-motor-node` repo (`..\hoverboard-motor-node`). If that
     repo has none, add none and say so in the report.
   - `.gitignore` for Python, editor files and anything named `*secret*`, `*.key`, `.env`.
   - `requests-to-node/README.md`: three lines on the numbered-request rule (it is in `STATE.md`).
   - `docs/handoff-brief-2026-12-17.md`: a copy of
     `..\CNC-fusion-bridge\projects\hoverboard-node\hovernode-fleet-handoff-brief.md`, unchanged. Read it; it is
     the background for everything here. Do not change anything in the node repo.
3. Create the GitHub repo `WhitneyDesignLabs/hovernode-fleet`, **public**, and push `main`. Before the push,
   check that nothing in the commit is a secret.

## Part B: the SD card
Writing an image erases a drive. This is the one step in this task that cannot be undone.
1. List the removable drives with size and label. Chime, show Scott the one you mean to write (letter, size,
   label, whether it holds any files) and wait for his yes in words. If more than one removable drive is
   present, or the card is not about 128 GB, or it holds files, say so and wait.
2. Image: the current **Raspberry Pi OS Lite, 64-bit**, for a Pi 3B. Use Raspberry Pi Imager if it is installed
   (its command line if that is enough), or install it. Check today's documentation for how the current
   release takes first-boot settings (it has changed between releases); do not assume the old method.
3. First-boot settings:
   - Hostname `fleet-brain`.
   - One user. Use the user name Scott's other Pis use if you can see it on this PC (SSH config, earlier
     projects under `Documents\RaspberryPi` or `CNC-fusion-bridge\projects`); otherwise chime and ask him.
   - SSH on, **public key only**, password login off. Use the workstation's existing SSH key if there is one
     that his other Pis already trust; otherwise make a new key for this Pi. The private key stays on the PC
     and out of this repo.
   - Wired network, address from the router (DHCP). No Wi-Fi settings on the card.
   - Time zone and locale to match his other Pis, or America/Chicago and en_US if unknown.
4. Verify the write, eject the card safely, then chime: ask Scott to put the card in the Pi, plug in Ethernet,
   then power. One instruction per message. Wait for his "done" each time.

## Part C: first login
1. Find the Pi on the network (`fleet-brain.local`, or the router's view, or a scan of the house subnet). A
   first boot can take several minutes on a 3B; keep trying without asking Scott to do anything, and chime only
   if you need him (for example to read the router's client list).
2. Log in by key. Add a `fleet-brain` entry to the workstation's SSH config so later tasks use the name.
3. `apt update` and `apt full-upgrade`, then one restart, and log in again.
4. Report only, change nothing else: OS release and kernel, `python3 --version`, memory and free card space,
   the Pi's IP and MAC address, whether the user is in the `dialout` group, and `lsusb` (nothing of ours is
   plugged in; this is the baseline for Task 2).

Do not install Python packages, a web server, ROS or anything else. The stack is not chosen yet.

## If something goes wrong
- The Pi does not appear after 15 minutes: chime and ask Scott what the Pi's lights are doing (red steady,
  green flickering or not), before re-imaging anything.
- Anything that would need a second card write: chime and ask first.

## Report: `handoff/task01_from_code.md`, and a short summary to Scott
- The repo URL and the first commit.
- How the card was written (tool, image name and date, how first-boot settings were given).
- The Pi: user name, how to reach it (`ssh fleet-brain`), address, the Part C facts.
- Which SSH key is used and where it lives (path only).
- Anything odd, and anything you would question in this directive.
Update `STATE.md` (hardware table, next task number 2), commit and push.
