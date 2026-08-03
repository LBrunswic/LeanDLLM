# P7 — eval · M7 `scmd.eval`

> **Objective.** pass@k **measures the model, not the harness**. The estimator is checked against
> brute-force enumeration, `n > k` is enforced at call time, and the gold-proof oracle scores
> **1.000** before any checkpoint is evaluated.
>
> **Stages:** S14, S15 · **Depends on:** P1, P2, P4, P5 — **S14 needs only P0** ·
> **State:** Track B — built **while the pretraining runs occupy the GPU** (CPU/REPL work; S12's
> core split reserves cores 16–31 for the REPL pool on node1). The probe-eval protocol joins the
> pilot run when this phase lands; missed early probes are a priced, accepted cost.

`scmd/eval/` is **first-class**, not a utility directory: R4 decides the project, and this is the
module that computes it.

---

## Module contract — M7 `scmd.eval`

**Owns** `pass_at_k`, the eval harness, the five §9 ablations, the diagnostics, and the R4 gate
machinery.

**`pass_at_k(n, c, k)` with `n > k` enforced at call time — SCMD's rule, not Codex's.** Codex
requires `n ≥ k` and says unbiasedness holds "with any number of samples n"; the `n = k` case is
their Eq. (1) degenerating to the Kulal et al. empirical estimate, which the same appendix calls
unbiased. This project refuses it on a **variance** argument instead: at `n = k` the estimate is 0 or
1 per problem and says nothing about the sampling distribution, and a pass@32 quoted from it would
read as a measurement. `[S14].n_gt_k_enforced` is pre-registered and stands; what was corrected
(2026-08-02) is the justification, which cited Codex for a constraint Codex does not state. A naive
`n = k` value may **only** be
emitted through the separately-named `pass_at_k_naive`, and is **labelled in the store** so nothing
downstream can quote it as unbiased.

**§9's open `n` is pinned here:** `n = 64`, `k ∈ {1, 8, 32}`.

**Pipeline:** assemble → sample n → `render_proof` → `verify` (M1's two-stage gate, per-file header
env) → optional `RepairLoop` × 4 → record.

---

## S14 — the estimator and the diagnostics · **GREEN 2026-08-02** (`1942c8a`)

**Builds.** `passk.py`, `diagnostics.py`, `cli.py`, `tests/fixtures/decode_orders.json`.

**Delivered.** `passk.bruteforce_agree` **1.0 over all 638 `(n, c, k)` with n ≤ 12**, zero
disagreeing — the enumeration shares no algebra with either implementation (no binomial
coefficient, no product, correctness decided by looking at the samples), which is what makes 1.0
evidence rather than one expression compared to a rearrangement of itself. `afp.fixture_exact` and
`tau.fixture_exact` exact on six **hand-derived** orders whose pair counts are stated beside their
metrics. `tau.tie_deflation` report-only at −0.1746 / −0.0477. Report:
[`reports/S14-M7-eval.md`](../../reports/S14-M7-eval.md), evidence `e150563f23149c17`.

**Two corrections landed with it, and both were repo errors rather than implementation ones** —
see the `chen2021codex` and `zhong2026parallelism` rows in `grounding.md`. The plan documents
themselves were among the things that had to change, which is the case the authority table exists
for: a phase document is a claim, and it lost to the archived PDF.

**One defect the anti-vacuity test found, worth not re-making.** `check_orders` folded the
undefined-τ-b case into its tolerance comparison, and `abs(nan - 0.0) > TOL` is **False** — so a
nan where the fixture expected a number passed silently, in precisely the case the fixture exists
to pin. Every comparison against a float that can be nan needs the nan case taken first.

**Exit criteria.** `pass_at_k` against brute-force enumeration for all `n ≤ 12`; `n ≤ k` **raises**;
edge cases exact; AFP and Kendall's τ against hand-computed orders; premise precision/recall on
fixtures.

**AFP and Kendall's τ are transcribed from `references/pdf/2601.15593.pdf` §5.1, Eq. (6) and (7),
with the quote in the docstring.** §9 warns against reimplementing them from the name, and the
warning was better founded than its own wording: **AFP is Average Finalization *Parallelism***, and
`grep -ic 'forward progress'` over the PDF returns **0** — earlier editions of this document called
it "average forward progress", a name the paper never uses, and pointed at **§3**, which is the
paper's Preliminaries and defines neither metric. Both corrected 2026-08-02.

`AFP = n / T_eff` where `T_eff` counts the **distinct** steps that finalize at least one token.
`τ = (C − D) / (n(n−1)/2)`, comparing token index `i` against finalization step `c_i` — surface
position against when that position was unmasked, not two trajectories. **The paper states no tie
handling**, and Eq. (7) is τ-a: parallel finalization guarantees ties, so `C + D < n(n−1)/2` and τ-a
deflates below 1 whenever AFP > 1. S14 implements Eq. (7) as written and reports a tie-corrected
variant beside it; the choice is recorded rather than defaulted, because the source does not make
it.

---

## S15 — the harness, the ablations, the gate machinery

**Builds.** `harness.py`, `ablations.py`, `gate.py`.

### The single most valuable integration test in the project

**Gold-proof oracle = pass@1 1.000 on 200 fixtures.** It proves that render → verify is not silently
rejecting valid proofs. Corrupted gold must score **0.0**.

> If gold proofs do not verify at 1.000, every pass@k number afterwards measures the harness rather
> than the model. This is why it is `do_not_proceed_if` and not a threshold with a tolerance.

### The two layers of `verify()` — restated by the 2026-08-02 reorganisation

**The R4 layer, which blocks P8 and needs no fork.** The comparison the kill gate runs is on the
**pretraining substrate**: the model conditions on `corpus_v2` slots (randomised names), emits
pointer-and-vocab tokens, and the harness **decodes pointers to the real constant names**
(`render_proof(ids, base_names, …)` with the real-name list — the machinery S5 measured) before
verifying in the target's **true prefix environment** through M1's two-stage gate. That is the
scope where S3's gold oracle already scores 1.000, and admissibility (`cites ⊆ BASE ∪ ambient`) is
stage 1's existing job. **The 200-fixture oracle for this layer runs on gold proofs as extracted**
— no substrate assembly.

> **Corrected 2026-08-03: "no rewriting" was wrong, and it is the sentence S15's RED is measured
> against.** The R4 layer decodes pointers to real names, so the oracle must exercise the label
> pipeline — and building a label requires `canonical_text`, which rewrites each written premise
> occurrence to its resolved full name (69.1% of proofs are touched). An oracle that skipped the
> rewrite would score 1.000 trivially by re-measuring S3 and would test nothing R4 depends on.
> S15's implementation is right and this sentence was not. What "as extracted" correctly excludes is
> the *substrate* half — binder telescopes, minted preludes, randomised names surviving into the
> verified text — which stays deferred behind Track B.
>
> The rewrite is exactly where the 0.985 comes from: see `gates.md` for the three mechanisms and
> `references/lean/notes/syntax-and-parsing.md` for the derivation. Two of the three are M1's, so
> **this phase cannot close its own stop clause alone** — which is the practical reason the
> correction matters more than the wording does.

**The substrate-appropriate layer, deferred behind Track B.** `verify()` constructing rewritten
targets — binder lists or minted preludes with randomised names surviving *into the verified
text*, the rewritten-gold oracle with GAP-M4-001's position-aware substitution — waits on the
scope + substrate decisions and is **not** an R4 precondition. It becomes the finetuning-era
verifier, and `slot_closure_per_example_usable_frac_min = 0.99` is its entry bar.

- **The admissibility-rejection rate is reported beside pass@k** (§9) in both layers. GAP-M2-009
  withdrew the claim that any substrate makes admissibility structural, so `verify.py`'s stage 2
  is still doing work and the amount of work it does is a number worth publishing.

### Exit criteria

- Gold-proof oracle pass@1 **1.000** on 200 fixtures; corrupted gold **0.0**.
- Deps-removed on gold ⇒ `admissible = False` on **every** candidate.
- The five §9 ablations run end to end on `ckpt_tiny`.
- **≥ 8 verifications/s at 16 workers** — re-measured, because the 1–5 s/check estimate predates the
  K-binder substrate.
- **No naive value ever written to a `pass@k` row.**

### The eval budget is optimistic by 2–10×, and the protocol splits accordingly

§9's estimate does not account for: `n > k` doubling it, repair rounds multiplying again, the pool
capping at 8 (RAM, not cores), and E-cores running ~25% slower than the 1–5 s figure.

| protocol | when | shape |
|---|---|---|
| **probe** | during training | 200 fixed theorems, `n=4`, no repair, EMA, every 10 epochs, pool=4 — a few percent duty cycle |
| **full** | in the gap, GPU idle | `n=64`, pool=16, 2.2–18 h — inside P3's "1 day eval" in §11 |
