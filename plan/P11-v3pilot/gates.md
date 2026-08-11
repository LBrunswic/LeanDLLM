# P11 — gates (digest)

**`config/gates.toml` is authoritative; this is a digest.** `[S22]` + `[S22.thresholds]`.

| | |
|---|---|
| module | `runs` |
| required tiers | `all` |
| required measurements | `run.epochs_per_day`, `run.peak_vram_gb`, `eval.pass1_file`, `eval.pass32_file` |

**The headline is `eval.pass32_file`** — verified pass@32 on the pinned `file`-split targets,
per the 2026-08-09 ranking-key decision. It has no producer when the block was written (the
row-15 pattern); building the gated emitter is part of the stage, and
`test_a_declared_measurement_that_was_never_taken_blocks_green` holds S22 INCOMPLETE until every
row exists.

**`do_not_proceed_if`, in evaluation order:**

1. **corpus_v3 not frozen** — `ambient_version_required` (= 2) has no matching frozen shard.
   The S21e freeze commit is also where the run-shape thresholds land (deliberately absent until
   then; `[S21]`'s closing block owns the reasoning).
2. **loss not decreasing by `n_epochs_check` = 5** — `[S16]`'s clause shape: fix it before
   spending the multi-day run.
3. **training corpus is v2** — a run whose `corpus_id` is `9831f3a0501bc66a` here would silently
   duplicate the S17 arm instead of measuring the corpus.

**What a firing means.** 1 is a sequencing error (P10 unfinished) — stop and finish S21d/S21e.
2 is `[S16]`'s routing — diagnose before spending. 3 is a wiring error — nothing about the model,
everything about which shard the config points at.

**Not pinned here, deliberately:** the run-shape rows (owed by the freeze commit, with the
derivation shown) and any pass@32 success bar — the first v3 number is a measurement, not a
target, and a target row would invite choosing the corpus to fit the number (`[S8b]`'s refusal).
