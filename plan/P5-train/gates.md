# P5 — gate details

> **`config/gates.toml` `[S11]`, `[S12]` are authoritative.** Values below are snapshots.

---

## `[S11]` — train loop, EMA, checkpoints

| | |
|---|---|
| required tiers | `unit`, `cpu`, `gpu`, `gpu24` |
| required measurements | `train.resume_bitwise`, `train.accum_rel_l2`, `train.ema_rel_err` |

| key | role |
|---|---|
| `resume_bitwise` | true. **Not `allclose`** — every parameter, every optimizer tensor, `step`, EMA shadow, RNG states, dataloader cursor, LR. |
| `accum_rel_l2_max_fp32` | 1e-5 with **unequal** masked-token counts (10 vs 90) against one batch of 64 |
| `accum_rel_l2_max_bf16` | 0.02 — the same test at the dtype training actually uses |
| `ema_rel_err_max` | 1e-6 against the closed form |
| `lr_at_warmup_end`, `lr_floor` | 3e-4 / 3e-5 from a step-indexed closed form |
| `steps_per_epoch`, `total_steps` | 2848 = `ceil(182250/64)`; 284800 = 2848 × 100 |

⚠ `steps_per_epoch` is derived from **182,250**. The delivered corpus is **160,654** (GAP-M2-001
drops), and the 3-tier rebuild will move it again. **Re-derive both keys against the shipped
`corpus_id` in the commit that runs this stage**, as a disclosed supersession — not silently.

**`do_not_proceed_if`** — resume is not bitwise (or a GPU degradation is not recorded as a named gap
with the offending kernel identified); or the unequal-count grad-accumulation test fails, since a
`loss / accum_steps` implementation **passes the equal-count version** and silently reweights the
corpus under `1/t`.

---

## `[S12]` — metric store, run entrypoint, supervision

| | |
|---|---|
| required tiers | `unit`, `cpu`, `gpu24` |
| required measurements | `metrics.write_overhead_frac`, `metrics.query_ms`, `train.mfu_reported` |

| key | role |
|---|---|
| `write_overhead_frac_max` | 0.005 — the store must not cost the run |
| `query_ms_max` | 50 ms for latest-per-metric on 3M rows |
| `mfu_le_one` | true, **at every step**. An MFU above 1.0 means the FLOP count is wrong. |
| `grad_norm_is_preclip` | true. **This is a kill-criterion enabler, not a logging preference** — a post-clip norm is capped at 1.0 by construction and makes R8 undetectable. |

**`do_not_proceed_if`** — the store is not crash-safe under `SIGKILL`; or the logged grad norm is
post-clip.

**MFU is checked against a hand-written FLOP count**, not against a library's estimate. §2.2 takes
its definition from `chowdhery2022palm`; the reference line on the dashboard is §5.4's measured
value.

---

## What this phase pre-registers for someone else

**The `comparison` table.** S12 builds it; S16 fills it. Three `comparison` rows carrying the R4
decision rule are committed with `declared_at` set **before the runs finish**, and **`inconclusive`
is a first-class verdict** rather than a failure to decide.

This is the same device as `gates.toml` and for the same reason. The difference is that the R4 rule
is the one decision the whole project turns on, so it gets its own table with its own timestamp
rather than living in a config comment.
