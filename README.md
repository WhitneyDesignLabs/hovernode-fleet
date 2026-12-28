# hovernode-fleet

The program upstream of the HoverNode wheel nodes (the "mother brain"): it knows every node and the machine's
layout, shows them on one page and configures them. Driving a wheel from it is bench work so far: off by default,
a low limit, all wheels together, and only through the radio's handover switch. First machine: `skid4`, a four-wheel
skid-steer yard robot driven by a FlySky radio. The brain is a Raspberry Pi 3B, one USB serial port per node.

Where the work stands: `STATE.md`. The machine: `chassis/chassis-01-skid4-crate/`. Running it as a service on the Pi:
`deploy/README.md`. The nodes themselves: https://github.com/WhitneyDesignLabs/hoverboard-motor-node

The page: `http://fleet-brain.local:8080` from a computer on the same network, whether the Pi is on Wi-Fi or on a cable.

**Battery plugs out before a node's chip is plugged in, unplugged, reset or flashed. Enable off and handover off before the
Pi or this program is started, restarted or shut down** (skid4's Pi runs from the front pack, so its packs are in then). A wheel can kick when its chip powers up with the motor controller already live
(`requests-to-node/006-*.md`).

## Which Raspberry Pi
**A Pi 4 or newer is recommended.** On a Pi 3 or older, add `dwc_otg.speed=1` to the end of the one line in
`/boot/firmware/cmdline.txt` (keep it one line), then restart the Pi.

- Why: those boards run all their USB ports, and the Ethernet jack, through one old controller that can stall when
  slower (full-speed) devices such as the nodes sit behind the high-speed hub. On our Pi 3B one bouncy replug took
  all four ports down until a restart. With the option the whole bus runs at full speed: 3 hours with four nodes and
  20 replugs, no stall (`handoff/task08_from_code.md`).
- What it costs: Ethernet drops to about 5.6 Mbit/s each way. Plenty for the page; not for a camera.
