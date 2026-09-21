# What is declared, and what is computed

**Consumer:** `config/gates.toml` · `reports/SCOREBOARD.md`'s `INCOMPLETE` · anyone reading a stage
as green.

**Probes:** none — this note is a pointer at a discrepancy, not a measurement.
**Reading:** `doc/review-2026-08-08.md`.

## The gap that matters

**`[S17]` declares six `required_measurements` and NONE of them is computed anywhere in the repo** —
`gate.deps_removed_ratio`, `gate.mcnemar_p`, `gate.pass1_gap_pp`, `gate.novel_premises_gap_pp`,
`gate.shuffle_identical_frac`, `gate.opaque_rel_drop`. `mcnemar` occurs once in all of `scmd/`
(`train/cli.py:597`, writing the RULE), there is no `s17-*` make target, and
`MetricStore.decide_comparison` has no CLI caller.

**So both arms landing unblocks nothing on its own.** `plan/TO-PLAN.md` §7 prices it as a day of CPU
work, and it is the critical path.

## Two more that shape how any of this reads

- **There is still no in-loop validation loss.** `eval_metric` has zero rows across all eight runs
  and `Runner.fit` has no eval branch. The held-out curves exist because
  `tools/measure/heldout_loss.py` was run out-of-band AFTER both arms finished — which is exactly why
  `references/STATUS.md` grades them **A** and not **M**.
- **`pass@1` exists on ONE split.** `[S17]` condition 3 reads `novel_premises`, and no
  `novel_premises` pass@1 figure exists for either arm.

