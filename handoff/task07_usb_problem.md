# The Pi 3B's USB with four ESP32-S3 chips: what happened on 21 Dec, and options

Code, 2026-12-21 13:45 Phoenix. For chat and the co-work session. Task 7 is paused here (Part D stopped after
one replug); the full report follows in `task07_from_code.md`.

## The setup
- **Pi:** a Raspberry Pi 3B (`fleet-brain`), Pi OS trixie, kernel 6.18 (`rpt-rpi-v8`), the `dwc_otg` USB driver
  with its defaults: FIQ on, `fiq_fsm_mask=15`. Power has read `get_throttled` 0x0 every time.
- **Hub:** the Pi 3B's only USB path is one onboard hub (LAN9514, 0424:9514) with a single transaction
  translator. The Ethernet hangs off it too (1-1.1).
- **Chips:** four ESP32-S3 boards on their built-in USB serial (303a:1001, full speed 12 Mb/s). Each is powered
  only by its own USB cable from the Pi: four new USB-C cables (LF black, LR rose, RF orange, RR pink), each in its
  own Pi port.
- **Traffic:** each chip sends a few short text lines per second. The program reads all four.

## What happened (kernel and program logs on the Pi in `/home/pi/fleet-data/task07/`)
1. **11:39:48**, with four chips plugged in within about two minutes:
   - The kernel logged a burst of 474 `dwc_otg_hcd_urb_dequeue: Timed out waiting for FSM NP transfer to
     complete`, then a steady trickle of about 12 a minute.
   - From then on the hub reported its port changes (`lsusb -v` port status: LR and RR connected with C_CONNECT
     pending; LF gone with C_CONNECT pending), but **Linux never processed any of them**. LR and RR were never
     enumerated, and Scott's replug of RR at 11:43 went unseen.
   - LF stayed "attached" in Linux; usbmon showed its bulk IN endpoint returning STALL (-32), and the clear-halt
     on endpoint 0 stalling too.
   - A Pi restart cleared it: all four enumerated, attached and were live.
2. **12:01:50, nobody touching anything:**
   - LF disconnected and reconnected, and within 2 s all four chips stopped delivering data.
   - The Ethernet died at the same moment. The Pi had a link light but answered no ARP.
   - A power cycle was needed.
3. **12:45, with `dwc_otg.fiq_fsm_mask=0xe` added to cmdline.txt** (no FIQ acceleration for non-periodic splits):
   - 12:49:17: LF disconnected by itself again. Scott's replug was at about 12:54.
   - 12:54:31 to 12:54:37: LF bounced (3 connects in 6 s).
   - From 12:54:42: `ERROR::handle_hc_chhltd_intr_dma ... ChHltd set, but reason undefined` on several channels,
     then **every chip port failed enumeration** with `device descriptor read/64, error -71` and `device not
     accepting address, error -71` in a loop for 40 minutes. The hub reported all four "connected, not enabled".
     Ethernet stayed up.
   - The setting was undone; a restart cleared it.

**LF dropped first all three times.** Twice it dropped with nobody touching it (11:40, 12:01), and once more at
12:49 on its own.

## What is not the cause
- **Power:** 0x0 throughout, no over-current counts on any hub port.
- **The fleet program:** it holds the ports and reads. With the old code it had no error to see; it now treats
  10 s of silence as a dead link and shows a chip that is seen but not attached.
- **The echo fix:** the udev rule runs `stty raw -echo` once per new port. It did not cause these failures:
  the 11:39 and 12:01 stalls came before it was installed.

## Options, as I see them
1. **A powered USB 2.0 hub with one transaction translator per port (MTT)** between the Pi and the four chips.
   - Each full-speed chip then gets its own TT, instead of four sharing the onboard hub's one.
   - Power for the chips no longer comes through the Pi.
   - Cheap and quick, and already a chassis open point from 20 Dec.
   - It does not change `dwc_otg` itself.
2. **The upstream `dwc2` driver** (`dtoverlay=dwc2,dr_mode=host` in config.txt).
   - A different host driver for the same controller.
   - Less tested on a Pi 3B carrying the Ethernet; reversible by the same file.
3. **A Pi 4 or 5 as the brain.**
   - Their USB is an xHCI controller, which handles full-speed devices without the split-transaction path that
     failed here.
   - The most likely to be a real cure, and the most cost.
4. **Find out whether LF's drops follow the chip or the black cable:** swap the black cable with another wheel's.
   A connection that drops on its own may be what sets off the controller, but it cannot be the whole story: a
   dropping device should not take the whole controller down.
5. **Longer term:** CAN (phase 2) takes the wheels off USB altogether.

My order: 4 first (free, one swap), then 1. I would keep 2 for if 1 does not settle it, and 3 for if neither does.
Replugging cables while the Pi runs is the trigger, so Part D (twenty replugs) should wait until one of these is in.
