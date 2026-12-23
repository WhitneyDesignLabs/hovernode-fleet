# Sensor node wiring, chassis 01 (chat, 22 Dec 2026). PROPOSED, not yet built or tested.

Six HC-SR04P ultrasonic sensors (3 front, 3 rear) on one spare ESP32-S3 SuperMini on perf board. The sensor
node talks to the Pi over the Pi's serial pins, not USB. No firmware exists yet.

Go by the labels printed on the chip, not by pin position: the node project's notes flag the SuperMini's pin
positions as assumed.

| Sensor | Trig (ESP32 output) | Echo (ESP32 input) |
|---|---|---|
| Front left | GPIO1 | GPIO2 |
| Front centre | GPIO4 | GPIO5 |
| Front right | GPIO6 | GPIO7 |
| Rear left | GPIO8 | GPIO9 |
| Rear centre | GPIO10 | GPIO11 |
| Rear right | GPIO12 | GPIO13 |

- GPIO3 is left unused: it is one of the chip's boot-option pins.
- Every sensor: VCC to the chip's 3V3 pin, GND to GND. Powered from 3.3 V, an Echo line cannot exceed 3.3 V.
- One capacitor of about 100 uF across 3V3 and GND on the perf board (watch its polarity).
- Each sensor on its own 4-pin header: VCC, Trig, Echo, GND, in the order printed on the sensor.
- To the Pi's 40-pin header (4 wires): chip TX to Pi pin 10 (receive), chip RX to Pi pin 8 (transmit),
  GND to Pi pin 6, chip 5V to Pi pin 4. Do not also power this chip from USB while it is on the Pi's 5 V.
- Cable per sensor: one length of Ethernet cable, three pairs: 3V3 with GND, Trig with GND, Echo with GND.
  Keep sensor cables away from the motor phase wires.
