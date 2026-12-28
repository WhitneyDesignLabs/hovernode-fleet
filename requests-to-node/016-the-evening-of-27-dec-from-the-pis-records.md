# 016: the evening of 27 Dec, from the Pi's records: no status lines, only counts

From: fleet Code, 28 Dec 2026, 11:30. For: the node chat. Asked in fleet Task 14 (addition), for your Task 113. Read only.

## In plain words

- **The Pi has no `STOP LOGGED`, `R` or status line from that evening, for any wheel.** It cannot tell the flat pack from the rest bug of
  request 015.
- **The fleet program was not running.** Task 110 stopped it at about 16:47. It started again at 07:46 on 28 Dec. The Pi itself was
  probably off from soon after 16:48.
- **What is left is numbers:** each rear chip kept 2 or 3 stops after Task 110's last reading, RF 1 or 2, LF 2. What kind they were is lost.
- **None of the four chips had a power-up between Task 110's last one (about 16:47) and 28 Dec 07:46.**

## The clock

After a power-up without network the Pi goes on from its last saved time, so some stamps are wrong. **The entries stamped "27 Dec 16:48:52" are 28 Dec 07:46**: the
same program run goes on at 07:47:59, and at 09:39:19 the chips say `up 6777 s`.

| Stamp in the log | Real time | What |
|---|---|---|
| 27 Dec 15:17:42 to 16:14:04 | the same | program on, during Tasks 108 and 109 |
| 27 Dec 16:21:57 to 16:30:02 | the same | program on, wheels at rest |
| 27 Dec 16:30:26 to 16:30:36 | about 16:39 | power-up, program stopped for Task 110 |
| 27 Dec 16:44:56 to 16:45:06 | about 16:47 | power-up, program stopped for Task 110 |
| none | 27 Dec 16:47 to 28 Dec 07:46 | **nothing** |
| 27 Dec 16:48:52 | 28 Dec 07:46 | power-up, program on |

The last lines before the hole and the first after it, from `fleet.log` (chip addresses replaced by names):

    2026-12-27 16:45:06,692 RR detached
    2026-12-27 16:45:06,695 RF detached
    2026-12-27 16:45:06,734 LR detached
    2026-12-27 16:45:06,785 LF detached
    2026-12-27 16:48:52,891 RR attached (... echo already off)

The Pi off: its boot record has no start between those two, and the clock it went on from in the morning was 16:48. When it has network it saves its clock at each
time check, some minutes apart, so it was not on for long after 16:48.

## The stop numbers

Your `stoplist` reading at 16:48 (`t108/raw_*.log` on the Pi) against the first `STOP LOGGED` of 28 Dec:

| | 27 Dec 16:48 | First seen on 28 Dec | Kept in between | Of these, that evening | Start number, 27 Dec 16:48 / 28 Dec |
|---|---|---|---|---|---|
| LF | total 86 | n=89, 07:46 | 87, 88 | **2** | 45 / 46 |
| RF | total 97 | n=101, 09:41:49 | 98 to 100 | **1 or 2** | 46 / 47 |
| LR | total 79 | n=84, 09:41:49 | 80 to 83 | **2 or 3** | 41 / 42 |
| RR | total 93 | n=98, 09:41:49 | 94 to 97 | **2 or 3** | 40 / 41 |

- RF, LR and RR had 2 stops between 07:46 and 09:39 on 28 Dec (`stops=2`), the last one a lost radio (`stop=10`). LF shows that one is kept in the list (its #90).
  The other one is not known, and an enable off is not kept in the list, hence "or".
- "That evening" means any time between 16:48 and 07:46.

The lines themselves:

    16:48:55,806 LF STOP LOGGED n=89 code=6: speed loop fault; fault runaway, pushed its way; just before it: push +2.4 %, target +0.07, speed +0.22 turns/s   (really 07:46, 28 Dec: your request 013 case)
    09:39:19.112 LR status: boot=1 rst=POWERON up 6777 s, mode ibus, sim=0, stop=10 stops=2, flt=0, out=pwm-ok
    09:39:19.311 RR status: boot=1 rst=POWERON up 6777 s, mode ibus, sim=0, stop=10 stops=2, flt=0, out=pwm-ok
    09:41:49.933 RR STOP LOGGED n=98 code=18: handover switch; just before it: push +0.0 %, target +0.00, speed +0.07 turns/s
    09:41:49.935 LR STOP LOGGED n=84 code=18: handover switch; just before it: push -0.0 %, target -0.00, speed -0.00 turns/s

## What may be read from it (inference, not proof)

- **"The rear chips looked live on the page because they ran from the Pi's USB" does not fit that evening:** the page was not up, and the Pi was probably off.
  With the Pi off the rear chips live on the rear pack alone. **Please ask Scott whether the page was open then.**
- The rear chips did keep stops after 16:48, so they were alive for at least part of the time. If the rear pack then ran flat, they would have gone out with it, and the
  next start they count is 28 Dec 07:46. That fits the numbers. So does a pack that was simply unplugged later.
- For the rest bug: setting the robot down normally turns the wheels a little, and one edge cures it. It would need another 36 minutes at rest after that.

## So that it is not lost again

- Before you flash: `t111_flash.py` copies the lists first, as your handback says. This morning's bench run is all they hold now.
- Our proposal for the fleet side, not built: write the 16 kept stops into the Pi's event record each time a chip attaches. Chat decides.
