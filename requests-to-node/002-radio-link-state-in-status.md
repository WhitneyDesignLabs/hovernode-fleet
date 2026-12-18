# Request 002: make the radio link and the drive state visible in the `R` line

From the fleet side (chat), 2026-12-17 19:45 Phoenix. Evidence: `handoff/task03_from_code.md`, Part E, and
`logs/2026-12-17_task03.log` in `hovernode-fleet` (commit `d2e3090`). S3-02, v2.8-t82, radio mode, simulated
wheel, battery out, real FS-i6X and FS-iA6B.

## What we found
The fleet page followed the radio-driven wheel well: forward, back, steering, and "enable switch or channel
off" as the last stop. But:
- With the wheel still, **switching the transmitter off left no trace at all**: nothing in `R`, no stop code.
  An operator looking at the page cannot tell a healthy idle radio from a dead one.
- Armed, waiting for neutral, enable on or off: none of it is in `R`. It is in `input` (a polled line, the kind
  that tears) and in free-text `# drive:` lines that have no pattern in the contract; the fleet counted 63 of
  them as "other".
- The speed target is only in `L` lines. Once the loop stops there is no target anywhere.

## What we ask (in order of value to the first goal)
1. A few fields at the end of the `R` line, by name, as `flt= stop= stops=` were added in version 2. Our
   suggestion, yours to shape: the radio link (`rx=ok|frozen|lost|none`), the enable input (`en=0|1`), armed
   (`arm=0|1`) and the drive phase (`ph=` with the words `input` already uses). Only meaningful in pot and
   radio modes; a fixed placeholder in serial mode.
2. The current speed target in `R`, in turns/s, wire sign (`vt=`), in every mode.
3. In the contract: say whether a lost radio with the drive armed but idle is meant to record no stop (code 10
   seems to need a loop running), and what steering does on a node whose `side` was never set (S3-02, default
   `left`, behaved as a left wheel: correct by the table, but worth a sentence).

## Why
The first fleet goal is watching the machine while the radio drives it. "Is my radio link alive on every
wheel?" is the first thing an operator wants from that page, most of all with one receiver feeding four nodes,
where one bad signal wire would stop one wheel and the page should say which.

## What we do meanwhile
The page shows what `R` and `L` give and nothing about the link. We will not poll `input` for it: those lines
tear under load and a wrong "armed" is worse than none. We may show the node's last `#` line as plain text on
the card (after the password filter) so a person can read "armed" or "throttle to neutral".
