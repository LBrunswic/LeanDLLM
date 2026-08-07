# P8 — gate details

> **`config/gates.toml` `[S16]`, `[S17]` are authoritative.** Values below are snapshots.
> `[S17]` **is** the R4 gate. Read the block itself before running anything in this phase.

---

## `[S16]` — 20-epoch pilot smoke, SCMD and AR

| | |
|---|---|
| required tiers | `all` |
| required measurements | `run.epochs_per_day`, `run.peak_vram_gb`, `run.grad_norm_settled`, `run.ptr_frac_pred`, `run.pass1_nonzero` |

| key | role |
|---|---|
| `epochs_per_day` ± `epochs_per_day_tol_frac` | **72.62 ± 15%** — re-pinned three times: 111.8 at `Lp = 32` (stale by 2.7×, as the ⚠ on this line predicted), 42.0 at P4's `Lp = 80`, **63.57** on 2026-08-04 with the adopted stack, then **72.62** on 2026-08-05 when GAP-RUNS-004's three-way hold-out made an epoch 168,807 rows rather than 192,836. The fourth move is the only one with no speed in it — the model did not get faster, the epoch got smaller — and it was taken **while the row still passed** (72.62 sat inside the old band by 0.67%), which is the strongest available answer to "would the re-pin have happened if the row had passed?". `[d]` from S9's 225.533 ms at micro-**32**; the shipped micro-16 split measured 61.90 on the full shard (70.71 re-derived), inside the band, disclosed rather than re-pinned |
| `peak_vram_gb_max` | **11.533** — micro-**16** measured 10.485 + 10%, i.e. the split `configs/pilot40m.toml` actually launches. Was 24.141, then 22.318 (both micro-32), then tightened 2026-08-04. **This is a discharge, not a post-hoc move**: the block ordered it in writing — *"the commit that runs them is the commit that tightens this row"* — before the number existed, and GAP-M5-006's two `gpu24` tests then ran and passed in the session that emitted S9. The projection this replaces was 12.595 and was **1.20× high**. WORK_REVIEW WR-66 |
| `grad_norm_settled_by_step` | 5,000 |
| `r8_sustained_ratio_max` | 5.0 × the post-warm-up baseline |
| `pass1_min` | 1e-7 — **any** non-zero value proves the pipeline end to end |

**`do_not_proceed_if`** — loss not decreasing by epoch 5; or **R8 fires** (sustained grad norm > 5×
the post-warm-up baseline) — fix it before spending **1.40 days** (this figure has moved three
times: the "21.5 h" the clause was written against was `Lp = 32`, 2.38 days was the unoptimised
`Lp = 80` figure, 1.57 days was the adopted stack at `epochs_per_day = 63.57`, and 1.40 days is
GAP-RUNS-004's 168,807-row hold-out — **and it is now a measurement, not a derivation**: the SCMD
arm completed 100 epochs on 2026-08-07 at **33.67 h = 1.403 days** [m] node1, against 1.377 days
predicted); or **R9 fires** (pointer emission collapsed to ~0 or ~100%).

**The re-pins make this stage worth more than when it was written, and the second one gave some back.**
What S16 protects went 21.5 h → 2.38 days → 1.57 days → **1.403 days [m]** per arm, and §9's two arms
still do not co-reside on one card (`[S9]` consequence 3), so the exposure is **2.81 days** rather
than the ~4.8 this line carried before 2026-08-04. The last step is the only one that is not
arithmetic: the arm ran. The smoke itself went 4.3 h → 11.4 h → **7.6 h**, which is the
cost side of the same changes and is still ~10% of what it guards.

**What S16 pre-registers:** three `comparison` rows carrying the R4 decision rule, with `declared_at`
set **before the runs finish**. `inconclusive` is a first-class verdict.

---

## `[S17]` — the R4 kill gate

| | |
|---|---|
| required tiers | `all` |
| required measurements | `gate.deps_removed_ratio`, `gate.mcnemar_p`, `gate.pass1_gap_pp`, `gate.novel_premises_gap_pp`, `gate.shuffle_identical_frac`, `gate.opaque_rel_drop` |

### The four conditions

| # | keys | threshold |
|---|---|---|
| **1 · R1, evaluated FIRST** | `deps_removed_ratio_max`, `deps_removed_abs_pp_max` | ≤ 0.20× **and** ≤ 5.0 pp |
| **2 · the comparison** | `mcnemar_p_max`, `pass1_gap_pp_min` | p < 0.01 **and** gap ≥ 2.0 pp, paired on the same theorems |
| **3 · generalisation** | `novel_premises_gap_pp_min` | ≥ 0.0 — not worse on `novel_premises` |
| **4 · invariance, both arms** | `shuffle_identical_frac_min` | ≥ 0.995 |

Plus `opaque_rel_drop_max` (0.25) — **rename this key when the arm inverts**, in the same commit —
`n_theorems_min` (1,000), `n_samples` (64), `denoise_steps` (32), `repair_rounds_headline` (0).

### What the clause says a firing MEANS

**Condition 1 fails → STOP and fix the splits.** R1's action is *"stop; fix splits; re-run"*. The
main run would produce numbers that mean nothing.

**Conditions 2 or 3 fail → C1/C2 are false at this scale, and R4's action is "kill before the main
run."**

**And the clause carries its own caveat, which the report must repeat:** a PASS here is a pass
against the **WEAKER of the two available tests** — §9's baseline is fixed-order AR, and `du2026a3`
argues an any-order arm would make the gate genuinely decisive. *"The report must say so rather than
let a green badge overstate it."*

That sentence is in `gates.toml` because a gate that can only say pass/fail cannot express "passed,
against a test we know is weak". It is the model for how a caveat rides with a threshold instead of
being lost beside it.

### `repair_rounds_headline = 0`

The headline number is **without repair**. Repair is C3's claim, measured separately; folding it into
the gate figure would make R4 a test of two things at once.

---

## Why the order of evaluation is itself a gate property

Conditions 2–4 are only *meaningful* if condition 1 holds. Encoding them as an unordered conjunction
would let a run that fails R1 report "3 of 4 conditions met" — which is not a partial result, it is a
category error.

`test_the_r4_gate_encodes_all_four_conditions` pins the set; the ordering is what `[S18]`'s
`do_not_proceed_if` then depends on.
