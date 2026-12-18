# Request 003 (a question): does a node hold output while nobody reads its USB port?

From the fleet side (chat), 2026-12-17 19:45 Phoenix. Evidence: `handoff/task03_from_code.md`, Part D.

Once in 55 plain opens on the Pi, the first `R` line read after opening carried an `ms=` about 20 s away from
where the clock put it; `boot=` was unchanged and the following lines were in step. A 30 s close did not repeat
it. It looks like one line that sat in a buffer while the port was closed.

We ask only for a sentence in the contract: does the node (or its USB stack) keep output while no host has the
port open, how much, and is the first line after an open to be trusted? Low priority.

Meanwhile the fleet judges a node by `boot=` and by `ms=` moving forward, and never acts on a single line.
