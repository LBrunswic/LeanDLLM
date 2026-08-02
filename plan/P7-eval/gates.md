# P7 — gate details

> **`config/gates.toml` `[S14]`, `[S15]` are authoritative.** Values below are snapshots.

---

## `[S14]` — pass@k estimator and diagnostics

| | |
|---|---|
| required tiers | `unit`, `cpu` |
| required measurements | `passk.bruteforce_agree`, `afp.fixture_exact`, `tau.fixture_exact` |

| key | role |
|---|---|
| `bruteforce_agree` | 1.0 — the estimator against exhaustive enumeration for all `n ≤ 12` |
| `n_gt_k_enforced` | true — `pass_at_k` **raises** when `n ≤ k` |

**`do_not_proceed_if`** — `pass_at_k` does not raise when `n ≤ k`.

The shortest `do_not_proceed_if` in the file, and it guards the most-quoted number in the project.

---

## `[S15]` — eval harness, five ablations, gate machinery

| | |
|---|---|
| required tiers | `unit`, `cpu`, `lean`, `gpu` |
| required measurements | `eval.gold_oracle_pass1`, `eval.verify_per_s` |

| key | role |
|---|---|
| `gold_oracle_pass1` | **1.0, no tolerance.** If gold proofs do not verify, every pass@k number afterwards measures the harness rather than the model. |
| `corrupted_gold_pass1` | 0.0 — the oracle must also be able to say no |
| `verify_per_s_min` | 8.0 at 16 workers, **re-measured**: the 1–5 s/check estimate predates the K-slot substrate |
| `naive_estimator_in_passk_rows` | 0 — enforced in the store, not only at the call site |

**`do_not_proceed_if`** — the gold-proof oracle is below 1.000.

---

## The oracle is upstream of everything, including its own stage

`scmd.eval.cli oracle --n 200` is the last link in the end-to-end chain that runs **before any GPU
time is spent**:

```bash
python -m scmd.lean.cli selfcheck --with-lean
python -m scmd.tok.cli verify --holdout
python -m scmd.data.cli stats --shards $SCMD_DATA/shards/<corpus_id>
python -m scmd.model.cli invariance --tier pilot --dtype fp64,fp32,bf16
python -m scmd.eval.cli oracle --n 200          # ← must be 1.000
python -m scmd.train.run --config configs/smoke.toml --steps 200
python -m scmd.report.cli freeze --run <run_id> && python -m scmd.report.cli verify …
```

**Two v1.2 links must land before the oracle can even be attempted:** the corpus rebuild (substrate
+ randomised names + 3-tier mixture, schema major bump) and the gold-proof rewrite to slot names.
Whether it *can* reach 1.000 is decided by P3's substrate fork and by label validity — not by
anything in this phase.

---

## Two things this phase must report that are not gated

**The admissibility-rejection rate**, beside pass@k. GAP-M2-009 withdrew the claim that the
substrate makes admissibility structural, so stage 2 of `verify()` is still rejecting candidates and
the rate is a fact about the task, not a diagnostic.

**Which protocol produced each number.** The probe protocol (200 theorems, `n=4`, no repair, every
10 epochs) and the full campaign (`n=64`, pool=16) are not comparable, and a row that does not say
which it came from will eventually be compared to one from the other.
