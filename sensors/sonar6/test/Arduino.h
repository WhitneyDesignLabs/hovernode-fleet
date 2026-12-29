// A stand-in for the Arduino core, for test/run.cpp only: time, pins and the two serial ports, all simulated.
#pragma once
#include <cstdint>
#include <cstdio>
#include <string>
#define IRAM_ATTR
enum { LOW = 0, HIGH = 1, OUTPUT, INPUT_PULLDOWN, CHANGE };
uint32_t micros();
uint32_t millis();
void delayMicroseconds(uint32_t us);
void pinMode(uint8_t pin, int mode);
int digitalRead(uint8_t pin);
void digitalWrite(uint8_t pin, int level);
void attachInterruptArg(uint8_t pin, void (*f)(void *), void *arg, int mode);
struct Port {
  bool shown;
  void begin(long) {}
  void setTxTimeoutMs(int) {}
  void println(const char *s) { if (shown) puts(s); }
};
extern Port Serial, Serial0;
