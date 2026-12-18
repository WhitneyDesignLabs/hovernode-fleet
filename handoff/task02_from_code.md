# Task 2 report: first contact with S3-02 on the Pi

Written by Code 2026-12-17 17:35 Phoenix. Bench, USB only, battery unplugged throughout (Scott, in words,
"Yes, battery is unplugged.", logged 17:19). Sent to the node: only `id`, `s`, `cfg get cpr`, `cfg get name`, each ending in one LF.
No motion command, no `k`, no empty line, nothing saved. Session log: `logs/2026-12-17_task02.log`. Script:
`tools/task02_port_check.py` (bench script, run on the Pi from `/home/pi`).

## The answer in one line
**On Linux the node-side rule is backwards.** Opening with DTR and RTS set low "before the open" restarted the chip
at every open (12 of 12). The plain open (`serial.Serial(path, 115200)`) left it alone at the open and at the close
(4 of 4).

## Setup
- `python3-serial` 3.5-2 installed (pyserial 3.5). Nothing else.
- What could grab a new serial port: ModemManager not installed; brltty not installed; no serial getty enabled
  or running (`serial-getty@ttyACM0/ttyS0/ttyAMA0` all disabled; only `getty@tty1` runs). The kernel console is
  `console=ttyS0,115200` (the GPIO UART, not a USB port). udev rules naming ttyACM: only the stock `60-serial.rules`
  (makes the by-id links) and `70-uaccess.rules`. No process had a tty open. Confirmed by the node itself: it
  came up at `boot=1` when plugged in and was at 1 until my first open, so nothing opened it before me.
- After the move: `lsusb` `Bus 001 Device 004: ID 303a:1001 Espressif USB JTAG/serial debug unit`; one by-id entry,
  `/dev/serial/by-id/usb-Espressif_USB_JTAG_serial_debug_unit_D4:05:92:40:EF:FC-if00 -> ../../ttyACM0`; udev
  `ID_SERIAL_SHORT=D4:05:92:40:EF:FC`. The by-id path was used throughout.

## Table: A and C
Each "rule" open is exactly the contract's section 8 code (`s.dtr = False; s.rts = False` before `s.open()`). pyserial
reports dtr/rts False after it; the plain open reports both True.

| Try | How opened | `boot=` before | `boot=` seen while open | Reset | When |
|---|---|---|---|---|---|
| A1 | rule, read 6 s, close | 1 (since plug-in) | 2 | yes | at the open: ROM banner 20 ms after it, `ms=` from 0 |
| A2 | rule | 2 | 3 | yes | at the open |
| A3 | rule | 3 | 4 | yes | at the open |
| A4 | rule | 4 | 5 | yes | at the open |
| A5 | rule | 5 | 6 | yes | at the open |
| B | rule (the exchange) | 6 | 7 | yes | at the open |
| C1 | check (rule) | 7 | 8 | yes | at the open |
| C1 | **plain**, read 6 s, close | 8 | 8 | **no** | no `# BOOT` while open; next value 9 comes from the next rule open |
| C1 | check (rule) | 8 | 9 | yes | at the open (banner 1 s after the plain close = at this open) |
| C2 | rule / **plain** / rule | 9 / 10 / 10 | 10 / **10** / 11 | yes / **no** / yes | as C1 |
| C3 | rule / **plain** / rule | 11 / 12 / 12 | 12 / **12** / 13 | yes / **no** / yes | as C1 |
| End | **plain**, `s` and `id` | 13 | 13 (`ms=25944`, still counting) | **no** | |

Part A pass test: `boot=` should stay the same and `ms=` rise with real time. **Fail**: `boot=` 2,3,4,5,6 and `ms=`
back to 2000 at the first `R` line each time. A close never added a restart: each cycle went up by exactly one,
and the restart was always at the open.
Each reset was a clean one: `rst:0x15 (USB_UART_CHIP_RESET),boot:0x2a (SPI_FAST_FLASH_BOOT)`, then the firmware's
boot lines, `reset USB`. Never the bootloader; the USB port never dropped (the by-id link stayed). 12 ROM banners
in the log, 12 restarts (boot 1 to 13).
Part C extra step (`stty -hupcl`): **not done**. The directive asks for it only if the plain open resets, and it
did not.

Why, most likely (from how Linux and pyserial work, not tested here): Linux raises DTR and RTS itself when a tty
opens, so on Linux "set before the open" cannot hold the lines low through the open. pyserial applies DTR first,
then RTS, after the open. Going from (DTR high, RTS high) to (DTR low, RTS high) is the ESP32-S3 USB serial's
chip-reset combination, the same one esptool uses. The plain open keeps both high and changes nothing. On close
the kernel drops both lines in one request (HUPCL), which by these results does not reset the chip. Windows
differs: there the plain close reset the chip (Task 72), so the rule holds on Windows and not on Linux.

## Raw lines (exact, the first v2.8 lines from a real board on Linux)
```
>> id
# id chip=D4:05:92:40:EF:FC fw=v2.8-t82 iface=2 name="node" machine="" position="" side=left fwd_dir=F mode=serial
>> s
# status mode=pwm duty=0.0 tgt=0.0 cap=13.0 max=13.0 pos=0 dir=F out=pwm-ok rst=USB boot=7 | loop=off cpr=328 kp=1.55 ki=23.80 kv=5.45 d0=0.78 kpp=6.00 vmax=0.50 pdz=1 slew=400 ilim=0.00 kb=25.0 kbe=0.030 lgp=3.50 lgd=1500 lgw=60 | set=file v2 (save #6) | brake=off | sg=10.0/0.20/500 | in=serial sim=0 wifi=off | flt=0 stop=0 stops=0
>> cfg get cpr
# cfg cpr=328
>> cfg get name
# cfg name=node
R ms=2000 duty=0.0 tgt=0.0 cap=13.0 pos=0 cps=0 tps=0.00 | A e=0 d=- | B e=0 d=- | out=pwm-ok rst=USB boot=7 dir=F brk=0 in=serial sim=0 flt=0 stop=0 stops=0
R ms=25944 duty=0.0 tgt=0.0 cap=13.0 pos=0 cps=0 tps=0.00 | A e=0 d=- | B e=0 d=- | out=pwm-ok rst=USB boot=13 dir=F brk=0 in=serial sim=0 flt=0 stop=0 stops=0
```
Part B pass: `id` matched the whole section 2 pattern (fixed order, quoted text fields); chip
`D4:05:92:40:EF:FC`, `fw=v2.8-t82`, `iface=2`. The v2 `R` and `s` lines end in `flt= stop= stops=` as section 5
says. The boot lines also match the contract's example with `v2.8-t82` (see the log; `boot 7`, `reset USB`).

`id` round trip, 20 tries 1 s apart: 20 of 20 answered, **median 20.4 ms, worst 20.7 ms**. These numbers sit on the
script's 20 ms read timeout (pyserial `timeout=0.02` and a 4096-byte read), so they are an upper bound; the real
reply time is shorter. A later test that wants the true figure should read with a shorter timeout.

## Torn or unmatched lines
256 lines read in the whole session. Lines that started like a known line (`R`, `# id`, `# status`, `# cfg`,
`# BOOT`) and did not match their full pattern: **0**. Unrecognised: **1**, the first thing read after the final
plain open, the tail of an `R` line that was in flight before the open:
```
=- | out=pwm-ok rst=USB boot=13 dir=F brk=0 in=serial sim=0 flt=0 stop=0 stops=0
```
So a port opened on a running node can begin mid-line. Discard everything up to the first line end after an open.
(The 6 s and 2 s reads had only `R` lines idle at 2 s, so this was a light test of tearing.)

## Power
`vcgencmd get_throttled`: `0x0` at the start (17:16), `0x0` after S3-02 was plugged in (17:23), `0x0` at the end
(17:27). No voltage lines in the kernel log.

## The rule for a fleet program on Linux, as far as this task shows
Open a node's port **plainly**: `serial.Serial(path, 115200, timeout=...)`, with DTR and RTS left as Linux sets
them (both high), and **never write DTR or RTS while it is open**. Close it normally. In 4 plain opens and closes the
chip did not restart; in 12 opens with DTR and RTS lowered it restarted every time, at the open. Find the port by
its by-id path (serial number = chip id). After opening, throw away the partial first line. The node keeps running
while no one has the port open (`ms=` kept counting), but a program that opens it later has missed the boot lines.
Because the Windows rule is the opposite, the transport seam needs one opening rule per operating system. Four
plain opens is a small sample; the fleet program should still watch `boot=` on every `R` line and log any rise.

## Questions on the directive, and things for chat
1. **The contract's section 8 rule is Windows-only.** It says it was found on Windows and to check on a Pi; it is
   now checked, and on Linux it does the harm it was meant to prevent. That is a finding for the node side's
   contract (section 8, "Opening the port", and trap 1). A `requests-to-node/001-...` note may be wanted; I did not
   write one, because the directive did not ask for it and the wording is chat's call.
2. Not tried, worth one short test before the stack is written: whether lowering RTS first, then DTR (the reverse
   order) avoids the reset on Linux; and whether `stty -hupcl` matters to the plain close. Neither is needed if the
   fleet program follows the plain open.
3. The directive's Part B said "with the port open by the same rule"; that open restarted the node once more
   (boot 6 to 7). Harmless with the battery out, and the script waited for the boot lines to end before sending.
   With a battery in and a wheel turning, a restart from an open would stop the wheel; so the rule matters.
4. The final `s` and `id` check used the plain open, to leave the node without one more restart. The directive
   did not specify how to open for that step.
5. S3-02 is left plugged into the Pi, at `boot=13`, serial mode, loop off, duty 0, settings untouched
   (`set=file v2 (save #6)`).
