// sonar6: six HC-SR04P distance sensors on an ESP32-S3 SuperMini, one text line a cycle (fleet Task 17).
//
//   S,<count>,<front left>,<front centre>,<front right>,<rear left>,<rear centre>,<rear right>*<check>
//
// Distances in mm. 0: the sensor answered and heard nothing (nothing within MAX_MM, or an echo thrown away).
// -1: the sensor does not answer: not plugged in, a wire off, or no power. count goes up by 1 a line and starts again at 0
// with the chip. check: two hex digits, all characters before the * XORed together. Later values (a gyro) go before the *.
// Lines that start with # are words for people. The same text goes out on USB and on the TX pin, 115200 baud.
//
// Pins: chassis/chassis-01-skid4-crate/sensor-node-wiring.md, version 2. One trigger pin fires a front sensor and the rear
// one behind it; each has its own echo pin. GPIO11 and 12 are kept for a gyro, GPIO13 is spare, GPIO3 stays free.
#include <Arduino.h>

const char NAME[] = "sonar6 v2";
const uint8_t TRIG[3] = {1, 2, 4};                       // left, centre, right
const uint8_t ECHO_PIN[6] = {5, 6, 7, 8, 9, 10};         // front left, centre, right; rear left, centre, right
const uint32_t SLOT_US = 35000;      // from one firing to the next: an echo from 6 m is back by then, and the room is quiet
const uint32_t MAX_MM = 3000;        // further than this is "nothing"
const uint32_t GLITCH_US = 100;      // an echo line that changes back this soon was only disturbed (1.7 cm; a real echo is longer)
const uint8_t STUCK_TURNS = 5;       // an echo line high for this many turns is a broken wire, not a long wait

struct Echo {
  volatile uint32_t up, down;        // us
  volatile bool rose, fell;
  bool busy;                         // its line was still high when it was to be fired
  uint8_t stuck;
};
Echo echo[6];
int mm[6];
volatile uint32_t glitches = 0;      // disturbances of the echo lines that were put right
uint32_t count = 0, firedAt = 0, saidAt = 0;
int slot = -1;                       // which trigger was fired last; -1: none yet

// The echo's end is the last fall, not the first: a dip in the middle of an echo would make a
// false short distance (30 Dec 2026; it is not what the Pi's Wi-Fi does to them, see README). A rise soon after the fall takes the fall back; a fall soon after the rise takes the rise back.
void IRAM_ATTR onEcho(void *arg) {
  const uint32_t t = micros();
  const int i = (int)(intptr_t)arg;
  Echo &e = echo[i];
  if (digitalRead(ECHO_PIN[i])) {
    if (!e.rose) { e.up = t; e.rose = true; }
    else if (e.fell && t - e.down < GLITCH_US) { e.fell = false; glitches = glitches + 1; }
  } else if (e.rose && !e.fell) {
    if (t - e.up < GLITCH_US) { e.rose = false; glitches = glitches + 1; }
    else { e.down = t; e.fell = true; }
  }
}

void fire(int s) {
  for (int i = s; i < 6; i += 3) {
    echo[i].busy = digitalRead(ECHO_PIN[i]);
    echo[i].rose = false;
    echo[i].fell = false;
  }
  digitalWrite(TRIG[s], HIGH);
  delayMicroseconds(12);
  digitalWrite(TRIG[s], LOW);
}

int result(Echo &e) {
  if (e.busy) {                      // still waiting for its last echo: nothing was near. For ever: a fault
    if (e.stuck < STUCK_TURNS) e.stuck++;
    return e.stuck < STUCK_TURNS ? 0 : -1;
  }
  e.stuck = 0;
  if (!e.rose) return -1;
  if (!e.fell) return 0;
  const uint32_t d = (e.down - e.up) * 343 / 2000;       // there and back at 343 m/s (20 C; 1.7 % less at 10 C)
  return d > MAX_MM ? 0 : d < 1 ? 1 : (int)d;
}

void say(const char *text) {
  Serial.println(text);
  Serial0.println(text);
}

void sendLine() {
  char s[96];
  int n = snprintf(s, sizeof s, "S,%lu,%d,%d,%d,%d,%d,%d", (unsigned long)count++, mm[0], mm[1], mm[2], mm[3], mm[4], mm[5]);
  uint8_t x = 0;
  for (int i = 0; i < n; i++) x ^= s[i];
  snprintf(s + n, sizeof s - n, "*%02X", x);
  say(s);
}

void setup() {
  Serial.begin(115200);              // USB
  Serial.setTxTimeoutMs(0);          // nobody listening on USB must not hold the loop up
  Serial0.begin(115200);             // the pins TX and RX, to the Pi
  for (int s = 0; s < 3; s++) {
    pinMode(TRIG[s], OUTPUT);
    digitalWrite(TRIG[s], LOW);
  }
  for (int i = 0; i < 6; i++) {
    pinMode(ECHO_PIN[i], INPUT_PULLDOWN);                // a sensor that is not there reads low, and never answers
    attachInterruptArg(ECHO_PIN[i], onEcho, (void *)(intptr_t)i, CHANGE);
  }
  firedAt = micros();
}

void loop() {
  if (millis() - saidAt >= 10000 || !saidAt) {
    saidAt = millis() | 1;
    char s[64];
    snprintf(s, sizeof s, "# %s, up %lu s, glitches %lu", NAME, (unsigned long)(millis() / 1000), (unsigned long)glitches);
    say(s);
  }
  if (micros() - firedAt < SLOT_US) return;
  if (slot >= 0)
    for (int i = slot; i < 6; i += 3) mm[i] = result(echo[i]);
  if (slot == 2) sendLine();
  slot = (slot + 1) % 3;
  firedAt = micros();
  fire(slot);
}
