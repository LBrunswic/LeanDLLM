# P7 — caveats · do / don't

Not yet run. Inherited constraints and named traps.

---

### 1. If the gold-proof oracle is not 1.000, you are measuring the harness

This is the load-bearing sentence of the whole evaluation stack. `scmd.eval.cli oracle` is the last
link in the end-to-end chain that runs **before any GPU time is spent**.

v1.2 inserts two links before it can even be attempted: the corpus rebuild (substrate + randomised
names + 3-tier mixture, schema major bump) and the gold-proof rewrite to slot names. **GAP-M2-008
and label-validity are what decide whether it can reach 1.000 at all** — and as of 2026-08-02 the
hypothesis-style answer is 0.0721. The substrate fork is upstream of this stage in the strongest
sense: it determines whether this stage is possible.

---

### 2. `n = k` is not an estimator

`pass_at_k` **raises** when `n ≤ k`. A naive value may only be emitted through the separately-named
`pass_at_k_naive` and is labelled in the store; P6 renders it with a warning badge and suppresses
the word "unbiased".

Three enforcement points for one rule, deliberately — because this is the number that gets quoted
out of context.

---

### 3. Do not reimplement AFP or Kendall's τ from the name

§9 explicitly warns against it. Transcribe from `references/pdf/2601.15593.pdf` **§5.1** (NOT §3 —
that is Preliminaries and defines neither; corrected 2026-08-02), **with the quote
in the docstring**, and test against hand-computed orders.

---

### 4. Verification throughput was estimated before the substrate existed

The 1–5 s/check figure predates the K-binder (or minted-prelude) substrate, which adds K slot
elaborations to every check. `verify_per_s_min = 8.0` at 16 workers is a **re-measurement**, not a
carry-forward.

And the pool caps at **8 sessions on RAM**, not at 24 on cores. Size it from `Pss`, per
`../P1-lean/caveats.md` §2.

---

### 5. A model can score on verified pass@1 without selecting anything

This is the reason every `BASE` slot must carry a **true** statement. Under a hypothesis-style
substrate a false premise lets a model derive `False` and close any goal — scoring on verified
pass@1 without doing premise selection, which **corrupts R4 itself**.

`verify()`'s admissibility stage is the check that the references came from `B ∪ A`. §9 says
"verified pass@k" but only §3 says where the references must come from; **without stage 2 the metric
measures a different task**, and a model citing the target itself would score.

---

### 6. Admissibility is not structural under the hypothesis substrate

GAP-M2-009. A hypothesis-style proof can ignore every slot and cite the global constant, and Lean's
only complaint is an unused-variable warning. `verify.py`'s admissibility stage **stays**, and the
rejection rate it produces is reported beside pass@k.

---

### 7. The ablations must not be model-aware, and one of them inverts

`DepsRemoved` / `BaseShuffled` / `OpaqueNames` / `GoldOnly` are M2 wrappers precisely so no model
code is ablation-aware.

**`OpaqueNames` inverts under v1.2.** Randomised names are the *default*, so the informative arm is
**real names** — and it is expected to show ≈ no change. A large move in either direction is
name-surface sensitivity, and the arm doubles as the train/deploy shift measurement. The `[S17]`
gate key `opaque_rel_drop_max` is renamed in the same commit that lands the inversion.

**`DepsRemoved` defaults off** and requires `acknowledged=True`.

---

### 8. `repair.py` takes an injected `verify_fn` — keep the injection

M3 must not import M1. This module is where the two meet, and it is the only place they should.

---

### 9. Preservation bias will show up here as a flat repair curve

By then it is a diagnosis four rounds deep into a full run. **Measure it at S10 with one forward
pass** (`yu2026revise`) so that a flat curve here is a confirmation rather than a discovery.

---

## Do / don't, condensed

| do | don't |
|---|---|
| Run the gold oracle before any checkpoint is scored | Treat a low pass@1 as a model result before the oracle is 1.000 |
| Enforce `n > k` at call time, on a **variance** argument | Emit a naive value into a `pass@k` row, or cite Codex for the `n > k` rule — it says `n ≥ k` |
| Transcribe AFP/τ with the quote in the docstring | Reimplement from the name |
| Re-measure `verify_per_s` against the real substrate | Carry the 1–5 s/check estimate forward |
| Report the admissibility-rejection rate beside pass@k | Assume the substrate made stage 2 unnecessary |
| Keep ablations in M2 wrappers | Add an `if ablation:` branch to model code |
| Run the probe protocol during training and the full campaign in the GPU gap | Budget §9's estimate as written — it is optimistic by 2–10× |
