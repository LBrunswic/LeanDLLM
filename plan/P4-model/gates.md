# P4 — gate details

> **`config/gates.toml` `[S9]`, `[S10]` are authoritative.** Values below are snapshots, and several
> of them are **known to be stale by construction** — see the re-pin note.

---

## `[S9]` — architecture

| | |
|---|---|
| required tiers | `unit`, `cpu`, `gpu`, `gpu24` |
| required measurements | `model.perm_rel_err_fp64`, `model.perm_rel_err_fp32`, `model.bf16_argmax_agree`, `model.pilot_params_m`, `model.main_params_m`, `model.pilot_step_ms`, `model.main_step_ms`, `model.pilot_peak_vram_gb`, `model.main_peak_vram_gb`, `model.r9_init_ptr_mass` |

| key | role |
|---|---|
| `perm_rel_err_fp64_max` | 1e-12 — the real §5.1 claim |
| `perm_rel_err_fp32_max` | 1e-5 — what training sees |
| `bf16_argmax_agree_min` | 1.0 — what sampling sees; bf16 cannot meet an fp32 bound, so the property is restated rather than dropped |
| `pilot_params_m`, `main_params_m`, `params_tol_m` | 47.0 / 144.8 ± 1.5. **Fix 4 adds `+d²`** — re-measure and re-report rather than assuming the skeleton's counts. |
| `step_ms_tol_frac` | +25% |
| `pilot_peak_vram_gb_max`, `main_peak_vram_gb_max` | 12.9 / 15.2 |
| `r9_init_ptr_mass_lo/hi` | [0.5, 2.0] × K/(V+K) |
| `r9_init_ptr_argmax_lo/hi` | [2e-4, 0.30] |

**`do_not_proceed_if`** — permutation invariance fails (a failure means the implementation is not
what the paper describes); or GAP-M3-001 is unresolved, since `K ~ U{8,16,32,64}` is unsound without
a cross-attention key-padding mask.

### ⚠ The four throughput/VRAM keys are stale by construction

`pilot_step_ms`, `main_step_ms`, `pilot_peak_vram_gb_max`, `main_peak_vram_gb_max` were all measured
at **`Lp = 32`**. `Lp` is 64 as committed at S6, and the S7b hypothesis gate clears first at 128.

**They must be re-pinned at the frozen `Lp` in the same commit that takes the fork.** This is a
disclosed, pre-registered supersession — not a threshold being moved to fit a result — and it should
land as a `DEVIATION` block that `SCOREBOARD.md` counts, with the old and new values both visible.

`gpu24` is **node1-only**: the tier refuses an attestation from a card under 23 GB.

---

## `[S10]` — objectives, noise, sampler, repair

| | |
|---|---|
| required tiers | `unit`, `cpu`, `gpu`, `lean` |
| required measurements | `obj.nelbo_rel_err`, `noise.tactic_atomic_frac`, `sample.overfit_loss`, `repair.locality_exact` |

| key | role |
|---|---|
| `overfit_loss_max` | 0.05. If one batch does not overfit, the loss is not wired up and **every later number is noise**. |
| `tactic_atomic_frac` | 1.0. §6 quotes `leang2026pythagoras`: *"a whole tactic is therefore either masked in full or kept intact."* |
| `nelbo_rel_err_max` | 2% against the closed form over 1e5 samples |
| `repair_locality_exact` | 1.0 — exactly the enclosing span, all else bitwise unchanged |
| `repair_rounds_max` | 4 |

**`do_not_proceed_if`** — the overfit-one-batch test does not converge; or tactic-granular masking is
not all-or-nothing per span.

**Why `lean` is a required tier here.** `repair.py` takes an injected `verify_fn`, so the module
itself needs no Lean — but the repair *locality* test is only meaningful against real error
positions, and S2's fixtures carry the REPL's actual ones.

---

## Measurements that are not gated but must be reported

**Preservation bias** (`yu2026revise`). Hand the model back its own incorrect output; report the
fraction of incorrect tokens it reproduces. Report it against **both** readings of C3 separately —
"no second *model*" survives, "no second *training stage*" may not. A single number that does not
say which claim it bears on is not usable at S15.
