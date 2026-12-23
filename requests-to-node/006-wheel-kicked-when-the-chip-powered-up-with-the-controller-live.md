# Request 006: a wheel spun briefly when its chip powered up with the motor controller already live

From the fleet side (chat), 2026-12-22 15:20 Phoenix. Seen twice in two tries (see the repeat below).

## What happened
- Chassis 01 upside down on its crate, wheels off the ground. The breadboard node (S3-02, `D4:05:92:40:EF:FC`,
  v2.12b-t91, `unlock=1`, mode serial) on the left-rear wheel. Its RioRand had battery power. The chip had no
  USB cable in it, so the chip was off. Transmitter off. Wheel still.
- 15:14:25: Scott plugged a USB cable from the Pi into the chip. **The wheel spun up at once for a brief
  period, then stopped by itself.**

## The repeat
- About 15:20: Scott unplugged the chip's USB cable and plugged the chip into a different Pi port with a
  different cable (rose, LR port). **Same result: the wheel spun up for a brief second, then stopped.**
  So it is 2 of 2, and not one cable or one Pi port.
- Scott's note: on the robot the chip's 5 V comes from its own board's buck, fed from the same battery as
  the RioRand, so the two come up together and this exact order (controller live, chip off, chip then
  powered) should not arise. He is still uneasy about it. Chat agrees it needs your answer: coming up
  together does not by itself show that the speed input is held at zero while the chip boots.

## What the fleet program saw (its event log, node EFFC)
- `attached ... echo already off`
- `status: boot=1 rst=POWERON up 0 s, mode serial, sim=0, stop=0 stops=0, flt=0, out=pwm-ok`
- `identity: ... side=left fwd_dir=F mode=serial unlock=1`
- No input the program did not send (the echo of request 005 did not happen on this attach). The fleet
  program cannot send a motion command and sent none. A minute later: duty 0.0 %, cap 100, no fault,
  "no stop since boot".

## Chat's reading (not proven)
The firmware did not drive the wheel: it records no loop, no stop and `out=pwm-ok`. The chip was powering up
(`POWERON`, `up 0 s`) while the RioRand was already live, so for the time between 5 V arriving and the firmware
taking its pins, the RioRand's speed input was not held at zero. NODE-INTERFACE section 1 says "It never moves
at power-up"; in this power order it did.

## Why it matters to the fleet
- A Pi restart power-cycles every chip that takes its 5 V from the Pi's USB (fleet Task 5). With the RioRands
  live, that could kick every wheel at once.
- On the robot each chip's buck is fed from its RioRand's terminals, so both come up together. We do not know
  whether the same window opens then.

## What we ask
1. Is this known on the breadboard unit, and does it apply to the v1D node board (the buffer's enable line,
   LK1, the planned pull-up on OE1)?
2. What holds the RioRand's speed input at zero while the chip is off, in reset, or in its boot loader? If
   nothing does, what is the fix (a pull-down, the buffer's enable, brake held on until the firmware is up)?
3. Until then, the power order to follow on the bench and on the robot.

We have not touched the node's firmware or settings. Nothing was saved on the chip.
