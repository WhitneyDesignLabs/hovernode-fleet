// The sketch itself, run on a computer against six simulated sensors for ten seconds and a bit (tests/test_task17.py reads what it prints).
#include "../sonar6.ino"
#include <functional>
#include <map>
#include <tuple>

static uint64_t now_us = 0;
static std::multimap<uint64_t, std::function<void()>> todo;
static bool disturbed = false;       // run with any argument: echo lines disturbed as by the Pi's Wi-Fi
static int level[64];
static struct { void (*f)(void *); void *arg; } on[64];
Port Serial{true}, Serial0{false};

static void setPin(int pin, int v) {
  if (level[pin] == v) return;
  level[pin] = v;
  if (on[pin].f) on[pin].f(on[pin].arg);
}
static void pass(uint64_t us) {
  const uint64_t end = now_us + us;
  while (!todo.empty() && todo.begin()->first <= end) {
    now_us = todo.begin()->first;
    auto f = todo.begin()->second;
    todo.erase(todo.begin());
    f();
  }
  now_us = end;
}
uint32_t micros() { return (uint32_t)now_us; }
uint32_t millis() { return (uint32_t)(now_us / 1000); }
void delayMicroseconds(uint32_t us) { pass(us); }
void pinMode(uint8_t, int) {}
int digitalRead(uint8_t pin) { return level[pin]; }
void attachInterruptArg(uint8_t pin, void (*f)(void *), void *arg, int) { on[pin] = {f, arg}; }

// echo pin, and how long its pulse is, us; -1: no sensor there
static const struct { int trig, echo; long us; } SENSORS[] = {
    {1, 5, 250 * 2000 / 343}, {2, 6, 38000}, {4, 7, -1}, {1, 8, 40 * 2000 / 343}, {2, 9, 200000}};

void digitalWrite(uint8_t pin, int v) {
  const bool fell = level[pin] && !v;
  level[pin] = v;
  if (!fell) return;
  for (auto &s : SENSORS)
    if (s.trig == pin && s.us >= 0 && !level[s.echo]) {      // one that still waits for its last echo does not hear the trigger
      const int e = s.echo;
      todo.emplace(now_us + 450, [e] { setPin(e, 1); });
      todo.emplace(now_us + 450 + s.us, [e] { setPin(e, 0); });
      if (disturbed && s.us > 1000)                          // dips of 5 and 60 us within the echo, and a blip before and after it
        for (auto [at, us, v] : {std::tuple{450L + 300, 5L, 0}, {450L + 700, 60L, 0}, {450L - 200, 8L, 1}, {450L + s.us + 400, 8L, 1}}) {
          todo.emplace(now_us + at, [e, v = v] { setPin(e, v); });
          todo.emplace(now_us + at + us, [e, v = v] { setPin(e, !v); });
        }
    }
}

int main(int n, char **) {
  disturbed = n > 1;
  now_us = 1000;
  level[10] = 1;                     // rear right: a broken wire that stays high
  setup();
  while (now_us < 10200000) {
    loop();
    pass(7);
  }
}
