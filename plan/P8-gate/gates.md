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
| `epochs_per_day` ± `epochs_per_day_tol_frac` | **42.0 ± 15%** — re-pinned against P4 (2026-08-03, node1); **was 111.8 at `Lp = 32`**, which the ⚠ on this line predicted would be stale and which failed by 2.7× |
| `peak_vram_gb_max` | **24.141** — re-pinned; was 12.9. The pin is the micro-**32** measurement (21.946 + 10%) while `configs/pilot40m.toml` runs micro-**16**, so it is loose for this run *deliberately*: the micro-16 projection is 12.595, **below** the old 12.9, so carrying 12.9 would have passed by coincidence. `pilot_micro16_peak_vram_gb_projected` carries the projection report-only until GAP-M5-006 measures it |
| `grad_norm_settled_by_step` | 5,000 |
| `r8_sustained_ratio_max` | 5.0 × the post-warm-up baseline |
| `pass1_min` | 1e-7 — **any** non-zero value proves the pipeline end to end |

**`do_not_proceed_if`** — loss not decreasing by epoch 5; or **R8 fires** (sustained grad norm > 5×
the post-warm-up baseline) — fix it before spending **2.38 days** (the "21.5 h" this clause was
written against was `Lp = 32`); or **R9 fires** (pointer emission collapsed to ~0 or ~100%).

**The re-pin makes this stage worth more, not less.** What S16 protects went from 21.5 h to 2.38
days per arm, and §9's two arms no longer co-reside on one card (`[S9]` consequence 3), so the
exposure is ~4.8 days. The smoke itself went from 4.3 h to **11.4 h**, which is the cost side of the
same change and is still 10% of what it guards.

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
