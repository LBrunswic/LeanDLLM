# P4 — model · M3 `scmd.model`

> **Objective.** The architecture **is what the paper describes**, demonstrated rather than asserted:
> permutation invariance measured to fp64 tolerance, pad slots structurally inert, the `1/t` objective
> checked against a closed form, and repair that re-masks *exactly* one span and nothing else.
>
> **Stages:** S9, S10 · **Depends on:** P0, P2, **S8b** (Track A cut of P3 — the 2026-08-02
> reorganisation; see `../plan.md`) · **State:** Track A — next after S8b

---

## Module contract — M3 `scmd.model`

**Owns** every `nn.Module`, the objectives, the samplers, and the repair loop's tensor surgery.

**Must not import M1.** `repair.py` takes an **injected `verify_fn` callback**. The model never
learns that Lean exists.

**`ScmdConfig.causal` is the only structural difference** between the diffusion model and the
matched AR arm — which turns §9's "same premise encoder, same parameter count" from a claim into
`assert scmd.n_params() == ar.n_params()`.

---

## Entry criterion — re-pin §5.4 at the `Lp` S8b resolved

**Restated by the 2026-08-02 reorganisation.** The original entry criterion made this stage decide
the `Lp` fork against the hypothesis-substrate numbers (mean 77.878 tokens/premise, gate first
cleared at `Lp = 128`, encoder 8,320 tokens/example) and forbade freezing `Lp` before the substrate
fork. That contingency is now **Track B's**: those numbers describe the *verifier-facing* premise
surface, and the corpus this phase trains on is `corpus_v2` — SOURCE-rendered slots (plus the bank
join's pp_type minority if S8b's `under_lp` gate admitted it), with `Lp` already resolved by that
gate at S8b (64, or 80 if the mixed population failed 64).

**What S9 does first instead:**

- **Re-pin `[S9.thresholds]`'s ms/step and VRAM at S8b's frozen `Lp`, on node1, in the same
  commit** — they were measured at `Lp = 32` and are superseded, not silently left standing. The
  2.39-day / 21.5-hour headlines re-derive here; "the run takes days" becomes a measured statement
  before the days are spent.
- ~~**Re-measure tokenizer fertility and `<unk>` over the real `corpus_v2` premise surface.**~~
  **DISCHARGED 2026-08-04 without a measurement pass — WR-55.** The reasoning was right: S4's
  guarantees were measured on mathlib *source* text, and **randomised names** (now in the
  pretraining corpus, per S8b) plus joined pp_type renderings are a different distribution. But
  P4 ran and this criterion never did — no `fertility` symbol exists anywhere in `scmd/`, `tests/`,
  `tools/`, `config/`, `reports/`, `CLAUDE.md` or `whitepaper.md` — so recording that it was
  discharged is the honest close, not claiming it was met.

  **The `<unk>` half is answered by the shipped corpus, exactly and on the real surface.** Counted
  over `corpus_v2`'s own arrays **[m]**: `premise.u16` **0 `<unk>` in 10,046,071 tokens**,
  `proof.u16` **0 in 4,934,147**, `target.u16` **0 in 6,260,607** — 21,240,825 tokens, zero. And it
  is structural rather than lucky: `NamePool.build` rejects any candidate name exceeding
  `max_name_tokens`, so a randomised name that did not tokenise cleanly could never have entered the
  pool in the first place.

  **The fertility half is subsumed by a gate that already fired.** What fertility on this surface
  would have been *for* is sizing `Lp`, and `[S8b]` measured that directly on the mixed population
  the corpus ships — `premise_under_lp_frac` 0.8994 at 64, 0.9439 at 80 — against a rule
  pre-registered before the numbers existed. A chars/token figure is a proxy for the quantity that
  ladder measured outright, so re-measuring the proxy would inform nothing the arbiter did not
  already decide.

  What is genuinely **not** measured, and is recorded rather than implied: no chars/token figure
  exists for the rendered-premise distribution, so S4's **3.8206** (ms16k, 408-file source holdout)
  is the only fertility number in the repo and must not be quoted as if it described corpus_v2.

**If Track B's substrate decision later lands on a surface needing `Lp = 128`**, that is a
*finetuning-corpus* question — a schema bump and a §5.2 discussion at that boundary, priced in
`../plan.md`'s reorganisation section as the slot-surface shift risk. It does not reach back into
this phase.

### Also at this entry: S8b's two RED rows, which are one decision

S8b landed RED on `assemble.k_freq_maxdev` (GAP-M2-011) and `assemble.tier_mix_maxdev`
(GAP-M2-012), and both were deferred **here** rather than repaired there, because both are
consequences of the arity distribution this phase is pinning anyway. Neither may be settled by
moving its bar or by swapping the gated row for the passing row beside it — S7's committed-RED row
is the precedent, and after a firing that choice is WR-20's move. Decide both **in advance of the
re-measure**, in the commit that re-pins `[S9.thresholds]`:

- **GAP-M2-011 — what `k_freq_maxdev` should read. DECIDED 2026-08-03, and the second branch below
  was under-determined.** §3's sufficiency guarantee raises `K` for the 3,006 examples whose gold
  set does not fit the draw, so the REALISED distribution cannot be uniform; `choose_k` alone is
  0.000545 against the realised 0.012705. The two branches were: gate the drawn distribution and
  report the realised one (**taken at S8b** — `k_drawn_maxdev`, passing), or *"derive its bound from
  the measured raise rate"*. **The raise rate is the wrong functional.** It is `(b+2c+3d)/4` and the
  deviation needs `(b+c+d)/4`; on corpus_v2 that is 0.015588 against a true `P(>8)` of 0.050452, so
  a bound built on the raise count would be **23.6% too loose**. What the row needs is the whole
  gold-size tail, and with it the deviation is a **closed form** — `[S8b]` §1b.1 writes it out and
  `k_freq_vs_predicted_maxdev` gates against it at the unchanged 0.0041. Two checks that make it a
  measurement rather than an argument: it predicts corpus_v2's 0.012705 to 0.000092, and
  corpus_v1's committed 0.003869 to **4e-6**, so S8's green was the pre-join tail rather than the
  gate working. Note also that the max deviation is **not always the `K = 8` rung** — it moves to
  `K = 32` whenever `2P(>16) > P(>8) + 3P(>32)` — so the row takes a max over all four expressions.
- **GAP-M2-012 — the `sibling` tier's supply. The first option below has LANDED; the framing was
  wrong.** It cannot be filled at 0.25: the measured ceiling is 0.203288 as shipped, 0.222107 with
  the target's real module, 0.233219 with file and namespace unioned
  (`tools/measure/sibling_supply.py`, `[m]` node1) — no rule clears 0.0041, the widest leaving a
  floor of 0.016977. **Repairing the module lookup is done** (`PremisePools.build`'s `drawable`):
  zero-eligible examples 16,784 → 2,885, in-draw ceiling → **0.211033**, realised miss
  **0.0562 → 0.0390**. It is still non-monotone (50,046 examples lose pool, 40,507 gain), which is
  why it was taken as a decision with the measurement in hand. The live options are now: accept and
  keep RED; reorder the draw so `sibling` precedes `retrieval_hard` (worth **0.011074**, 28.3% of
  the remaining miss — worth taking if a widening lands anyway, not worth taking alone); widen the
  tier's **definition**; or re-weight the endpoint.
  **The root cause is a §7.1 specification defect and it is now written down**: the mixture is a
  *fraction of K* while `sibling`'s pool is one file, and §7.1 defines the tier twice — as that
  locality predicate and as DPR's unbounded gold-of-other-queries.
  `[S8b].sibling_scope_ladder` pre-registers the rungs and the arbiter, `lp_ladder`-style, so the
  rung is taken by rule. **Re-weighting the endpoint is legitimate only if pre-registered here**,
  never in response to the firing — and note the `import_nbhd_d1` rung does **not** "scale with K"
  (mean out-degree 3.04, so ~4 modules and still O(1)); it buys a constant factor of ~4, which is
  enough at `K = 64` and is a different claim. Its cost is that gold deps are in the import closure
  by construction, so the tier moves into `qu2021rocketqa`'s false-negative zone — §9's premise
  precision, never sufficiency. Both effects are measured before a rung is taken, and the
  measurement needs a fourth rule in `sibling_supply.py` plus the module graph as a committed **M1**
  artifact (it currently lives only in `tools/measure/slot_closure.py`, recomputed from the mathlib
  tree, and M2 may not read that tree). Full treatment:
  `references/lean/notes/library-structure.md`.

Both bind what the model trains on, and neither needs a corpus rebuild: the distractor draw runs
per epoch at assembly, so `corpus_v2`'s bytes and `corpus_id` are untouched by either choice. What
a change does invalidate is `batch_golden.npz` and the assemble pass's measurements, which
regenerate in the same commit.

---

## S9 — architecture

**Builds.** `layers.py`, `encoder.py`, `scmd.py`, `heads.py`.

### The six fixes to the `model.py` skeleton

| # | fix | why |
|---|---|---|
| 1 | key-padding masks on encoder self-attention **and** cross-attention | GAP-M3-001: without them `K ~ U{8,16,32,64}` is unsound |
| 2 | **masked-mean** pooling; empty slots pooled to zero **and** `-inf` in pointer logits | the skeleton pooled with `xp.mean(1)` over all 32 slots including `<pad>` and passed `kpm=None` at every call site. At K=8, 87% of pointer slots were pad noise competing for probability mass. |
| 3 | `logits[..., MASK_ID] = -inf` unconditionally, plus carry-over unmasking | the SUBS re-verification §6 explicitly demands over the augmented output space |
| 4 | **pin what §5.3 never states**: the decoder input at a resolved pointer position is `emb(PREMISE_ID) + ptr_in(pooled[k])` | identity-preserving and permutation-safe; costs `+d²` params, so **re-measure and re-report** 47.0 / 144.8 |
| 5 | keep `pos_enc` shared across TARGET and premises; assert reflectively that **no parameter has a K-sized axis** | a K-indexed parameter silently breaks padding invariance and is invisible in a forward pass |
| 6 | R9 init scaling | pointer mass must start in a sane band or the head never competes |

### Exit criteria

- **Permutation invariance**: CPU fp64 < 1e-12, GPU fp32 < 1e-5 over 200 seeded permutations
  (measured 4.4e-7 / 5.0e-7 in the skeleton), bf16 **joint-argmax agreement == 1.0000**.
- **Pad-slot invariance** at `K_eff=8` vs `K=8` (GAP-M3-001), and within-premise pad invariance.
- No K-indexed parameter.
- Causal-correct AR / bidirectional diffusion **by gradient**, not just by behaviour.
- `logits[MASK_ID] == -inf`; `logits[V+k] == -inf` for `k ≥ K`.
- **R9 init pointer mass ∈ [0.5, 2.0] × K/(V+K)**, argmax pointer rate ∈ [2e-4, 0.30].
- Params **47.0 ± 1.0 / 144.8 ± 1.5 M** with a per-submodule breakdown.
- ms/step within +25% of the re-pinned value and VRAM under the re-pinned cap — **node1 only**.

---

## S10 — objectives, noise, sampler, repair

**Builds.** `objective.py`, `noise.py`, `sample.py`, `repair.py`.

`MdlmObjective` — `1/t` masked CE over `[vocab; pointer]`, tactic-granular masking at `p_tac`.
`ArObjective` is the matched arm. `ConfidenceSampler` — top-k confident per step, **`<pad>` excluded
from ranking per R10**. `ArSampler`. `RepairLoop(rounds=4)`.

### Exit criteria

- `1/t` weight vs a **hand-written** value to 1e-6, and vs the closed-form NELBO within 2% over 1e5
  samples.
- Loss only on masked positions — unmasked logit gradients exactly 0.
- `p_tac = 1.0` ⇒ **every span all-or-nothing**; `p_tac = 0` ⇒ masked fraction ≈ t within 3σ.
- Carry-over never revises.
- **R10 with an over-confident-on-`<pad>` stub** must not finalise the tail.
- Repair re-masks **exactly** the enclosing span, all else bitwise unchanged, never spills, degrades
  documented-ly on a bogus error position, terminates ≤ 4 rounds.
- **Overfit 8 examples to loss < 0.05 in < 400 CPU steps with exact reconstruction.**
- Every named parameter has a non-zero gradient.
- **Preservation bias measured directly** — see below.

### Preservation bias, measured here rather than inferred at S15

Hand the model back its own **incorrect** output and report the fraction of incorrect tokens it
reproduces. `yu2026revise` shows an MDM does exactly that unless post-trained to revise.

The consequence for **C3** is precise and worth stating in the report: *"no second **model**"*
survives; *"no second **training stage**"* does not.

At S15 this shows only as a flat repair curve across four rounds — a diagnosis available after a
full run. Here it is **one forward pass**.
