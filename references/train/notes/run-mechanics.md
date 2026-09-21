# Run mechanics — what a multi-day run costs when something goes wrong

**Consumer:** R4's calendar · the supervisor and the checkpoint cadence · `ckpt.retain`/`pin_first`
on the run configs · `plan/TO-PLAN.md` §5 and §6.

**Probe:** `TR-retain-destroyed-a-curve`.

## Checkpoint retention destroyed a curve, measurably

`ckpt.retain = 16` with `pin_first = 16` keeps two windows and unlinks everything between. Measured
from the surviving checkpoints: **epochs 17–84 are gone on BOTH arms — 68 of 100, 32 present.**
Permanent; only a 33.7-hour retrain would restore them, and the hole sits exactly where "when did the
generalisation gap open" would be answered. GAP-RUNS-012.

The rescue that did happen should not have been load-bearing: a read-only `rsync` mirror somebody
started by hand holds **72** AR checkpoints against node1's 32, so ~40 epochs of one arm exist only on
the laptop.

## The hardware fault, and why it is linked rather than restated

`references/gpu/notes/sustained.md` §5 (finding 24) and `references/gpu/OPEN.md` **G-11** own that
record: `Xid 79` at 32.58 h with **no precursor in any throughput series**, then a reboot that failed
at Q-Code 52. This note does not repeat it — the card is the GPU KB's subject. What belongs here is
the consequence for a RUN: the checkpoint cadence bounded the lost work to 11.4 minutes, and nothing
bounded the 3 h 48 m of dead wall time.

