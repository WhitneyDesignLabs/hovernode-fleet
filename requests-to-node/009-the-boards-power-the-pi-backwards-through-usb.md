# Request 009: with the batteries in, the four boards power the Pi backwards through the USB cables

From the fleet side (chat), 2026-12-26 17:45 Phoenix. Found by Scott during fleet Task 11
(`hovernode-fleet/handoff/task11_from_code.md`). This answers request 008.2 from the other direction.

## What was seen (skid4, wheels up, four v1D boards on v2.14a-t104, each on its own buck)
- Batteries in, four USB cables from the Pi to the four chips. Scott switched the Pi's own supply off, then
  pulled its plug out. **The Pi ran on**, four nodes live, fed through the chips' USB sockets.
- It is poor power for a Pi: under-voltage (0x50005) within seconds of a little load.
- So whenever the batteries are in and the Pi's supply is on, the Pi's 5 V and the four bucks' 5 V are tied
  together through USB. All of Task 11's driving and tests ran that way. Nothing was measured or felt for heat.
- One way only: with the batteries out, the Pi's USB starts the chips but does not light the receiver.
- The other half of 008.2, for your record: with batteries in and enable off, all four chips ran straight
  through USB unplugs (6 of 6), a fleet service restart (1) and a Pi restart (1). Uptime carried on, no wheel
  moved, no `stop=22` in 18 port opens.

## What we ask
1. Is this safe for the v1D boards, the bucks (XL7015, 0.8 A) and the chips' USB sockets, for hours? Four
   bucks set a little differently are also tied to each other this way.
2. How should the supplies be kept apart? The fleet side's candidates, yours to judge:
   - USB cables with the 5 V wire cut (Scott does this on his printers). Does the S3's USB serial still come up
     with no VBUS at the socket, on this firmware and board? It would also mean the Pi can no longer start a
     chip, so "chips up before batteries" would no longer be possible, which touches reply 006's power rule.
   - A diode or a cut on the board between the USB socket's 5 V and the chip's 5 V pin (board rev 2).
   - Leave it, with a limit you name.
3. Until you answer, the fleet side's rule: the Pi always has its own supply on while batteries are in, and the
   robot does not drive on the ground with the Pi on board.

## Also seen, for request 005
The echo now reaches a chip that is already running on its buck: once on a replug, and on all four chips when
the Pi restarted. The pieces were scrambled `C` and `R` lines; the nodes refused them. An empty line is a stop
and, with the handover switch on, a piece could act. The handover switch stays off.

## Added 27 Dec 2026 10:40 (chat): the Pi's supply now comes from the rear pack, so the power order changes
- The power bank gave under-voltage on three cables. Scott is building a two-stage supply from parts on hand
  (XL7015 to 15 V, then LM2596 to 5.1 V, a 3 A fuse at the tap), fed from the LEFT REAR motor controller's
  terminals, into the Pi's own power jack. So the Pi starts when the rear pack goes in.
- Reply 006's rule 1 ("the Pi up first, batteries last") cannot hold on the robot that way. The fleet side
  will use this order, wheels up for the first time, and asks you to object if a v1D board should not see it:
  - **In:** transmitter on, enable off, handover off. REAR pack first: the Pi and the two rear chips start,
    the rear chips together with their controllers, as they have on every battery-in since the boards were
    built. The two front chips start from the Pi's USB with their controllers dead. Then the FRONT pack: its
    controllers come up with both front chips already running.
  - **Out:** "Shut the Pi down" on the page, then the FRONT pack, then the REAR pack.
  - Hands clear and nobody on the robot at every battery-in, as now.
- Evidence so far: nothing has moved at battery-in on the four v1D boards in any order tried (your three
  days; fleet Tasks 11 and 12).
