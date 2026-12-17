# hovernode-fleet

The program upstream of the HoverNode wheel nodes (the "mother brain"): it knows every node and the machine's
layout, shows them on one page, configures them, and later drives them. First machine: `skid4`, a four-wheel
skid-steer yard robot driven by a FlySky radio. The brain is a Raspberry Pi 3B, one USB serial port per node.

Status: the very start. No fleet code yet; the software stack is still being chosen. See `STATE.md`.

The nodes themselves: https://github.com/WhitneyDesignLabs/hoverboard-motor-node
