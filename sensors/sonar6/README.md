# sonar6: the program of the distance sensor board

Six HC-SR04P on an ESP32-S3 SuperMini, wired by `chassis/chassis-01-skid4-crate/sensor-node-wiring.md`, version 2. The board
reads them by itself and sends one text line a cycle. It takes no commands. It is no wheel node and speaks none of the nodes'
protocol.

**State, 29 Dec 2026: on its chip (MAC ending 2C:F0) and reading its first sensor, front left.** The RCWL-9610A board answers in trigger and
echo mode as delivered, from 3.3 V: right to about 1 cm from 2 cm to 1 m (`handoff/task18_from_code.md`). Its line reaches
the Pi over the TX pin, 9.5 a second, none lost in a minute (`handoff/task19_from_code.md`). Six at once since 30 Dec: five answer, the board's
rear left wire is dead and stays out of use, so its value is always -1 (`handoff/task20_from_code.md`).

**Version 2 is on the chip since 30 Dec 2026.** It was made against false short readings that come with the Pi's Wi-Fi traffic and **does not cure them**
(`handoff/task20_from_code.md`): the echoes themselves seem to end early. It takes a fall back when the line rises again within 0.1 ms; its `#` line counts how often.

**Nearer than about 2 cm it says "nothing", the same as an open room.** The Pi's side takes that as "too close" (`hovernode_fleet/sonar.py`).

## The line

    S,<count>,<front left>,<front centre>,<front right>,<rear left>,<rear centre>,<rear right>*<check>
    S,412,1840,0,1630,941,-1,1181*4E          (the check digits here are only an example)

- Millimetres. **0**: the sensor answered and heard nothing within 3 m. **-1**: the sensor does not answer (not plugged in, wire
  off, no power). The two must not look alike: "nothing there" lets the robot go on, "no answer" must not.
- `count` goes up by one with each line: a gap is a lost line, a restart from 0 is a restarted board.
- `check`: all characters before the `*` XORed, two hex digits. No single wrong character gets through.
- Later values, such as a turn rate from a gyro, go behind the sixth distance; the Pi's reader already lets them pass.
- Lines that start with `#` are for people. 115200 baud, the same text on USB and on the TX pin.

## Firing

Left pair, centre pair, right pair, 35 ms apart: 105 ms a cycle, **9.5 readings a second of every sensor**. An echo from 6 m is
back before the next pair fires. The sensor's data sheet asks for 60 ms between two readings of one sensor; here it is 105.

## Why no library

- NewPing: on an ESP32 only its waiting calls work, not the timed ones (its own release notes), one sensor at a time.
- HC-SR04 by d03n3rfr1tz3: tells "no answer" from "nothing there", but one trigger for all sensors, and it waits.
- Espressif's own capture example and the `hc_sr04` component are not for Arduino, and are made for one sensor.
- What is needed is one interrupt that notes when an echo pin goes up and down. That is what the program has, 120 lines in all.

## On the bench

The board on the PC's USB, **not** on the Pi's pins. From the repo's folder:

    .venv\Scripts\python sensors\sonar6\bench.py flash
    .venv\Scripts\python sensors\sonar6\bench.py look
    .venv\Scripts\python sensors\sonar6\bench.py measure 20

`flash` refuses a wheel's chip, a chip that talks like a node, and more than one chip.
