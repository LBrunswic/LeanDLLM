# The corpus, as the model sees it

**Consumer:** `Ly`/`Lp` budgets · the held-out complement `tools/sweep.py` ranks on · R6 · the
1.866× packing win in `references/gpu/notes/optimizations.md`.

**Probes:** none yet — `corpus_shape.json` and `holdout_contamination.json` are committed and
recomputed by tests, and adding `TC-*` observers over them is the obvious next increment.
**Reading:** `doc/lean-dataset-review.md`.

## What binds

- **192,836 examples** at `Lp = 80`, `corpus_id 9831f3a0501bc66a`; **168,807 trainable** after the
  three-way split intersection — 12.46% held out, not the ~5% one split suggests.
- **31.50% of rows carry ZERO gold slots** (GAP-RUNS-006), so C1's regime does not apply to a third
  of the corpus by construction. That is the same fact `pass1.md` meets from the other end.
- **56.9% of every encoder position is `<pad>`** — mean premise 34.483 tokens in an 80-token slot —
  and `enc_proj` is 71.3% of forward FLOPs and linear in memory length.
- The held-out complement is **24,029 rows**, measured **0.37% contaminated**.

