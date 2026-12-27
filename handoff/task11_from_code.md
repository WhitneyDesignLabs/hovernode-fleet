# Task 11 from Code: the Pi is on the robot, all four wheels were recorded, and the powered robot rode through every USB test

26 Dec 2026, 15:50 to 17:30, Scott at the bench. **No wheel moved unasked at any point.** The program sent no motion command,
nothing was saved on a chip, the handover switch stayed off, the service ran without `--drive`.

## Part E first: the five conclusions
"Yes" means: wheels on the ground, **robot standing, enable OFF, handover OFF**. Everything below was tested only that way,
wheels up. **With enable ON or while driving the answer to all of them is no:** not tested, and see "Echo".

| Step, batteries in | On a powered robot? | Evidence |
|---|---|---|
| 1a. LF's USB out and in, 3 times | **Yes** | Ran through 3 of 3 (uptime carried on, boot 1), position the same count, no stop, no echo |
| 1b. RR's USB out and in, 3 times | **Yes** | Ran through 3 of 3, position the same count, no stop. **Echo once** |
| 2. Fleet service restarted, once | **Yes** (one try) | All four ran through, positions the same count, no echo; four live again in 5 s |
| 3. "Restart the Pi" on the page, once | **Yes** (one try) | All four ran through, positions the same count; four live 47 s after the press. **Echo on all four** |
| 4. The Pi's power pulled | **No** | No wheel moved, but **the Pi did not go off**: see next section |

`stop=22` and "HANG": none, at any of the 18 port opens today. Whether these yeses relax the power rule is chat's and
Scott's decision. Until then the page and the README still say batteries out first.

RF moved by up to 3 counts (3 degrees) at 16:47:18 and again at 16:50:16, with no push on it, while Scott was handling cables.
I take that as a touch; Scott was asked and did not say otherwise.

### The robot's boards power the Pi backwards through the chips' USB cables
Found by Scott. With the batteries in, they switched the Pi's supply off at its inline switch, then pulled the plug out of the
Pi altogether. The Pi ran on both times (up since 16:54:16 without a break, four nodes live).
- It is not good power: **under-voltage (0x50005) as soon as the Pi had a little work to do**, 17:01:36 to 17:01:43. Back on the
  wall supply it held through a 5 s four-core load.
- So on the powered robot, pulling the Pi's supply does not switch the Pi off, and step 4 as meant (the Pi losing power
  suddenly) cannot happen with the batteries in. It was not forced.
- Whenever both are on, the Pi's supply and the four bucks are tied together through USB. All of Parts C, D and E ran so.
- It goes one way only: with the batteries out, USB power does not reach the receiver (its light stayed off).
- Not known: how much current flows, in which parts, and what they stand. Nothing was measured or felt for heat.

### Echo (request 005) now also happens on a running chip
Until today it was seen after a chip's own power-up. Now: RR once on a replug, and all four when the Pi restarted (LF 1, RF 1,
LR 2, RR 2 lines), with the chips running on their bucks. The pieces were scrambled `C` and `R` lines; the nodes refused them
and nothing happened. While driving it could matter: an empty line is a stop, and handover on would let a piece act.

### Old lines arrive as if new
A chip that runs through an unplug keeps its lines and sends them all when the port opens: LF up to 27.3 s old (114 lines in 3
replugs), RR up to 10.6 s (50 lines, on 2 of 3). The page and the recorder take them as current for a moment. `ms=` tells them
apart. No false mark or event came of it today, with the wheels still.

## Part A: the Pi moved
- Both plugs out confirmed. "Shut the Pi down" on the page worked at its first real use: off the network in about 4 s.
- **The power bank is not good enough** (Anker, 98 %, its USB-A port, two cables tried, no chip attached). Cable 1: under-voltage
  three times while starting and through a 15 s four-core load. Cable 2: worse, under-voltage nearly all the time. The Pi's old
  wall supply: 0x0 for the same start and load. **The Pi has been on the wall supply since 16:10**, a change from the
  directive, agreed by Scott.

## Part B: first attach, batteries out
- Order was LR, LF, RR, RF, because of a cable. All four: v2.14a-t104, interface 7, `skid4`, the right position and port,
  `boot=1 rst=POWERON`, mode ibus, locked, stop 0, limit in force 13 (saved 30), frozen-radio stop off.
- Stop lists read whole, the newest 16 of LR 41, LF 46, RR 55, RF 39. No code 22 in them.
- Echo at the first attach: LF 1, RR 1, RF 1, LR 0. Over-current 0 on every port, power 0x0 for 5 minutes with four chips on.
- **Cables:** orange on LF, rose on LR, pink on RR, Scott's long cable on RF. The black cable carried no data today on two
  ports and two chips, plug either way up. It worked on 21 Dec. It is set aside for a test at the workstation, **not thrown away**.

## Part C: batteries in
Front pack, rear pack, then enable on: nothing moved at any of the three, no chip restarted, power stayed 0x0. Radio frames came
on all four nodes at the front pack. With enable on all four were armed and the limit in force went from 13 to 30.

## Part D: the drive
`skid4_2026-12-26_16-38-47.jsonl` on the Pi, 5:22, 5,019 lines, **0 lost, 0 torn**, 1.1 MB (about 12 MB an hour).

| | LF | RF | LR | RR |
|---|---|---|---|---|
| Top speed, turns/s | +2.02 | -1.97 | +2.02 | +2.01 |
| Most push | 10.7 % | 10.8 % | 12.6 % | 12.1 % |

- Forward, reverse, pivots, all three ranges. Steady speed was within 0.005 to 0.033 turns/s of the target on average.
- No dead-encoder mark, no moment of push without counts, none the wrong way. RR's new drum reads as cleanly as the others.
- **Full stick held 15.5 s ran on** (request 007's case; the frozen-radio stop is off).
- Scott changed the speed range in mid-run three or four times: the wheels followed, no stop.
- The only stop: code 11 (enable off), once per wheel, at the end. Scott reported no difference between page and eyes.

## Part F: Wi-Fi
- Scott typed the password in their own window. I did not see it.
- **At first Wi-Fi alone did not work.** Cause: the Pi does not notice that its Ethernet cable is out. A log during the second
  unplugging shows the network chip saying "no link" and the kernel still "connected"; answers went out through the dead port.
  Cure: the Pi now prefers Wi-Fi (route metric 50) and Ethernet is the second way in. How, why and how to undo:
  `deploy/README.md`. I suspect `dwc_otg.speed=1`; not tested without it.
- **Addresses:** Wi-Fi 192.168.1.15, Ethernet 192.168.1.14, both by DHCP. **`fleet-brain.local` works** with the cable in or out.
  Two lookups within a second: the second fails. The MCP face now asks once more (8 of 8 quick calls answered, the slowest
  5.8 s). Face, registration helper and README now use the name.

One minute each, four idle nodes, batteries out:

| | Ethernet | Wi-Fi | Wi-Fi, transmitter on beside the Pi |
|---|---|---|---|
| Page, middle / worst | 62 / 93 ms | 45 / 104 ms | 45 / 87 ms |
| `/api/fleet/status`, middle / worst | 35 / 45 ms | 34 / 54 ms | 35 / 80 ms |
| Ping, average / worst | not taken | 2 / 9 ms | 4 / 23 ms |
| Failed requests, lost lines | 0, 0 | 0, 0 | 0, 0 |

- `fleet_status` was timed as the route that tool reads, not through the Claude app.
- Signal -57 to -65 dBm where the robot sits; -57 to -60 with the transmitter on. The receiver had no power in that test, and
  it says nothing about range in the yard.

## How it was left
- **Pi:** on the robot, on its wall supply, Wi-Fi and Ethernet both connected. Power flag 0x50000: the under-voltage of 17:01
  above, remembered until the next power cycle; none since.
- **Service:** commit `4945a0c`, without `--drive`. Four nodes live on USB power.
- **Robot:** both battery plugs out, transmitter off, wheels up. All four chips ran on through the plugs coming out.
- **Tests:** PC 506 passed, 2 skipped (Linux only). Changed: the MCP face, its helper, one test, the two READMEs. Nothing that
  runs on the Pi changed, so nothing was deployed.
- **Still to do by Scott:** quit the Claude app fully and run `tools/REGISTER-FLEET-MCP.bat`. Until then `fleet_status` in the
  app uses 192.168.1.14 and needs the Ethernet cable. So does `ssh fleet-brain`, whose address is in the PC's SSH settings.

## What I would question
1. **Back-feed, before the robot drives with the Pi on it.** Is it safe for the boards, and how should the Pi's 5 V be kept apart
   from theirs? One for the node side. Until answered I would not leave the Pi without its own supply while batteries are in.
2. **The Pi's supply on the robot.** The power bank failed with both cables. A short 3 A cable or another of its ports is untried.
3. **Request 005 gains weight:** echo also reaches a chip that is running, so it can come during a drive if a cable bounces.
4. **Old lines should be marked by `ms=`** in the page, the recorder and the dead-encoder rule before a replug during a drive is
   trusted. Fleet side, small.
5. **Automatic brake on/off events fill the event list** (hundreds in 5 minutes) and push useful ones out of the 50 kept.
6. Steps 2 and 3 were tried once each. More tries before the rule is relaxed for wheels on the ground?
