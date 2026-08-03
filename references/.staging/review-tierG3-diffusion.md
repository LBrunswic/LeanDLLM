# Tier G.3 review — diffusion-LM hyperparameters (2026-08-03)

**43 notes reviewed · 442 quote fragments checked · 0 unreproducible · 13 contradictions found
(8 real, 5 apparent) · 0 notes edited.**

Verification ran twice: a standalone mirror of `test_refs_quotes.py`'s normaliser over all 43 keys
(driven by an explicit key→eprint map, because the 13 pass-3 keys were not yet in `scmd.bib` when
this review started), then the real test once the parent's bib merge landed —
`python -m pytest tests/unit/test_refs_quotes.py -q` → **243 passed**, which now covers every key in
this lane. All 43 archived PDF title pages were checked against their bib titles: **43/43 match**.

**Nothing in the lane's notes needed correcting.** The one defect this review found is in
`whitepaper.md` §6 and it is a misattribution to a source *outside* this lane — see
[§6 finding W-1](#w-1--6s-p_tac-citation-is-contradicted-by-the-paper-it-cites), which is the most
consequential item in this document.

---

## 1. Verification

### 1.1 Quote reproduction

| check | result |
|---|---|
| Standalone normaliser mirror, 43 keys (30 merged + 13 pass-3) | **442 fragments, 0 failing** |
| `tests/unit/test_refs_quotes.py` before bib merge | 191 passed (30 lane keys covered) |
| `tests/unit/test_refs_quotes.py` after bib merge | **243 passed** (all 43 lane keys covered) |
| PDF title page ↔ bib title | **43/43 match** |

Per-note fragment counts, all reproducing: `austin2021d3pm` 13 · `benhamu2025ebsampler` 14 ·
`cardei2026selfcond` 7 · `catruna2026induction` 18 · `chao2025mdmprime` 6 · `chen2023analogbits` 15 ·
`clark2020electra` 11 · `dieleman2022cdcd` 15 · `frkovic2026remasking` 12 ·
`fujinuma2026infilling` 10 · `ghazvininejad2019maskpredict` 10 · `gong2023diffuseq` 11 ·
`he2023diffusionbert` 8 · `huang2022datransformer` 5 · `huang2026uncode` 9 · `jia2025stablemdm` 11 ·
`joshi2020spanbert` 7 · `kim2025rainbowpadding` 20 · `kim2025tokenordering` 9 ·
`kim2026confidenceshortcut` 11 · `kingma2021vdm` 10 · `levine2021pmimasking` 10 · `lewis2020bart` 10 ·
`li2026granularity` 10 · `liu2025ddpd` 10 · `lou2024sedd` 12 · `nichol2021improvedddpm` 11 ·
`nie2026illada` 10 · `ou2024radd` 7 · `peng2025pathplanning` 11 · `piskorz2026masks` 13 ·
`schiff2025guidance` 5 · `sedykh2026stepsched` 8 · `shi2024md4` 15 · `shi2025reweighted` 7 ·
`singh2023codefusion` 3 · `tay2023ul2` 11 · `wang2026blockwise` 10 · `yao2026prediff` 8 ·
`ye2024dinoiser` 8 · `zheng2024rdm` 18 · `zheng2024timeagnostic` 8 · `zhou2020understanding` 5.

**Unreproducible fragments: none.** There is no `key · fragment · what the PDF says` list to report.

### 1.2 The second pass's admitted near-miss

`li2026granularity` §3 is **fixed on disk** (`references/notes/li2026granularity.md:30`):

> "Building on this diffusion setup, this paper focuses on the conditional masked case, where a
> visible context is kept fixed and only the **target** answer is denoised."

`pdftotext -q references/pdf/2606.21802.pdf - | grep -n "only the"` → line 278: "fixed and only the
target answer is denoised." Confirmed.

### 1.3 Post-cutoff IDs and the one provenance exception

Per CLAUDE.md's citation-hygiene rule, the post-cutoff 2026 arXiv IDs in this lane
(`2604.03677`, `2511.18159`, `2604.02340`, `2604.24832`, `2605.29123`, `2606.21802`, `2604.26985`,
`2606.12232`, `2606.25331`, `2607.25157`, `2511.21338`, `2607.15893`, `2508.13021`) were **not
re-litigated**. Each PDF's title page was checked against its bib title and all match.

`singh2023codefusion` is the one entry whose bytes did not come from arXiv (arXiv version withdrawn;
archived PDF is the ACL Anthology version of record). The note carries a boxed provenance warning,
the bib entry carries a `note` field, and its 3 fragments reproduce against the archived ACL PDF.
**Recommendation: keep it.** Its finding — 1.8 behind AR at top-1, 4.5 ahead at top-5, on code, at
75M — is the only code-domain measurement of R4's metric hazard in the library, and the withdrawal
concerns a parameter-count conjecture in a baseline table that this repo does not cite.

---

## 2. The lane consolidated, by decision axis

### 2.1 Forward process and noise schedule — *settled, and the schedule barely matters*

**Absorbing-state is the right family and the choice was decided, not defaulted.**
`lou2024sedd` App. D: "uniform does not produce the same linear tradeoff curve as absorbing (most
likely due to a bottleneck in generation quality)". `austin2021d3pm` §3.2 is the origin, and it
supplies the one principled defence of SCMD's linear schedule: `β_t = (T−t+1)⁻¹` — i.e.
`α_t = 1 − t` — is the schedule that linearly interpolates mutual information with the clean data to
zero. That makes linear a *derived* default, not an inherited one, and §6 does not say so.

**But the schedule is provably almost irrelevant.** `shi2024md4` §3.3 transports `kingma2021vdm`'s
invariance theorem to discrete data: "the only effect α_t has on the loss is through the values of
the SNR at the endpoints. Still, because we draw uniform samples of t to estimate the integral, the
choice of masking schedule affects the variance." Two consequences that bind:

1. **SCMD's `(0.001, 0.999)` clipping is the one part of the schedule the ELBO does depend on** —
   it *is* the endpoint choice. Everything else about `α_t` is free.
2. **The schedule survives only as a variance and sampling-grid question**, and there MD4 measures a
   large effect: ImageNet-64 FID **70 → 17 at T = 256** from switching the *sampling grid* to cosine
   while keeping linear training, `t(i) = cos(π/2·(1−i/T))`. That is a retraining-free eval change.

**How much does the grid matter for SCMD specifically? Less than for MD4, and it is computable.**
MD4's mechanism is unmasking conflicts, which scale with positions committed per step: MD4 commits
~48/step (12,288 tokens / 256 steps), SCMD commits 6 (64 steps) or 12 (32 steps). Direction transfers,
magnitude does not.

**A third, unresolved voice on where to put the steps.** `sedykh2026stepsched` measures step
importance directly and finds it **unimodal, peaking in the middle** of the trajectory: "Replacing
steps in the middle of the trajectory (2nd/3rd quarters) yields the worst perplexity, while the
sandwich schedule performs best." MD4's cosine grid moves steps *early*. These are **not the same
recommendation** — see contradiction C-7.

**The reconciling criterion exists and is cheap.** `dieleman2022cdcd` §6.4: "spacing the steps using
time warping is close to optimal, because it makes the rate of decrease of uncertainty approximately
constant during sampling." Fit the grid to SCMD's own `loss_by_t` rather than assuming either shape.
SCMD already logs `loss_by_t` for R8.

### 2.2 How `t` is sampled — *the single most under-specified line in §8.1*

The lane spans the whole ladder and **nothing supports i.i.d. uniform as a choice**:

| rung | source | mechanism | measured |
|---|---|---|---|
| i.i.d. uniform | *SCMD's current spec* | — | nothing supports it |
| low-discrepancy | `kingma2021vdm` App. I.1 | `t_i = mod(u₀ + i/k, 1)` — one line, unbiased, zero compute | CIFAR-10: same VLB (2.66), **0.53 vs 31.6 Var(BPD)**, ~60× |
| stratified | `jia2025stablemdm` §3.2.3 | `k = ⌈√n⌉ = 8` strata for SCMD's batch 64 | GSM8K 50.6–53.7% → 58.6–62.0% (with P-POTS) |
| importance-sampled | `nichol2021improvedddpm` §3.3 | `p_t ∝ √E[L_t²]`, 10-value history per bin | best log-likelihoods |
| learned CDF | `dieleman2022cdcd` §3.3 | monotone piecewise-linear `F̃(t)`, inverse-transform | shipped |
| learned clipping | `arriola2025blockdiffusion` §5.2 *(held, cross-lane)* | learn `β, ω` in `1−α_t ∼ U[β,ω]` by minimising NELBO variance | variance correlates with test PPL |

**The floor is a variance control and §8.1 reads as though it were a division guard.** The arithmetic
is SCMD's own, from `ye2024dinoiser`'s note: at `Ly = 384`, `t = 0.001`, per-token Bernoulli masking,
`P(0 masked) = 0.999³⁸⁴ = 0.681`, `P(1) = 0.262`, `P(≥2) = 0.057`. **Two-thirds of draws at the floor
supervise nothing**, and the modal supervised draw is a *single* token carrying weight 1000.

**Four independent mechanisms now say the low-`t` band is where SCMD loses, and they were derived
from four different directions:**

1. `jia2025stablemdm` — gradient variance, decomposed into masking-pattern (A), masking-rate (B) and
   data (C) noise; **the matched AR arm pays only C**, so R4's comparison is not variance-matched.
2. `ye2024dinoiser` O2/O4/C1 — at small noise "it is quite trivial to recover the corrupted
   embeddings", the target reconstructs itself, and the model **stops consulting the source**:
   "We should not train on too small noise scales."
3. `clark2020electra` Table 5 — **supervised-position count is the dominant sample-efficiency lever**
   (+2.1–2.6 GLUE for all-positions vs the masked subset). A diffusion NELBO structurally cannot have
   it, and the deficit is largest exactly where the mask rate is lowest.
4. `piskorz2026masks` §4.2 — the `1/t` factor "places greater weight on cases where only few tokens
   are masked—scenarios where nearby context is usually sufficient for prediction", which they
   measure as locality bias in an 8B from-scratch MDM.

**The counterweight is real and is stated fairly.** `nie2026illada` trains an 8B MDM from scratch on
12T tokens with `t ∼ U[0,1]` — **no floor at all** — the `1/t` weight unchanged, and reports no
instability. The reconciliation candidate is batch size: at 8B the degenerate draws average out
within a step; SCMD's effective batch is 64 examples, and `jia2025stablemdm`'s own result is that the
stratification benefit is largest at small batch. **That reconciliation is a hypothesis and the
review labels it as one.**

### 2.3 Loss weighting — *`1/t` is correct, defensible, shipped at scale, and possibly wrong*

The derivation in §6 is **arithmetically right**: `shi2024md4` Table 4 gives the CE weight
`α′_t/(1−α_t)` per schedule and confirms linear → `1/t`.

Four sources, four verdicts, and they are separable by *what is being measured*:

| source | verdict on `1/t` | metric | scale |
|---|---|---|---|
| `zheng2024rdm` §4.2 | **licensed** — the ELBO is a reweighted CE, invariant to the sampler's routing distribution up to reweighting | BLEU | transformer-base |
| `ou2024radd` §4.3 | **neutral** — four provably equivalent weightings give similar PPL; what differs is gradient-estimator variance | zero-shot PPL | GPT-2 small |
| `nie2026illada` Eq. 1 | **shipped unchanged** | benchmarks | 8B / 12T |
| `shi2025reweighted` Table 2 | **dominated** — ELBO 6.84 FID against Simple 2.96 (2.31×), and it loses to *five* alternatives | FID / IS | 204M images |
| `piskorz2026masks` §4.2 | **implicated as harmful** — named as the source of MDLM locality bias | ICL comprehension | 8B |

**The split is likelihood-vs-generation, and it is the third instance of that dissociation in this
lane** (with `cardei2026selfcond`'s 45% generative-PPL gain worth 0.63 test PPL, and
`tay2022scale`/`lourie2025unreliable` held elsewhere). **Standing rule this lane earns: every §9
ablation must be read on a generation metric, and R4's choice of verified pass@1 is vindicated a
third time.**

**Two things `1/t` provably is *not*.** `zheng2024rdm`'s reweighting is a **scalar per position**, so
it multiplies the vocab logits' and the K pointer logits' gradients **identically**. Whatever R9's
pointer/vocab logit competition turns out to be, **`1/t` is not its cause and changing `1/t` is not
its cure.** That removes a plausible hypothesis from R9's space at zero experimental cost. And
`kim2026confidenceshortcut` establishes that the one reweighting measured as catastrophic is by
*confidence*, not by time — PAPL takes hard-tail exact-match **0.992 → 0.026** — while `1/t` weights
by masking rate, which is independent of the model's own predictions.

**How settled is `1/t`? Not at all, and a best paper says so.** `lou2024sedd` §5.1: "we did not
systemically explore noise schedules or alternative loss weightings". `1/t` is what the
continuous-time NELBO hands you. `ghazvininejad2019maskpredict` is the **null hypothesis nobody has
run**: a CMLM applies no time weighting whatsoever, every masking rate contributes with weight 1.

### 2.4 Does the model need a timestep input? — *yes, and this reverses the library's prior reading*

This is the axis where the lane most clearly overturns what CLAUDE.md previously implied.

**The "time-agnostic" results describe *converged* and/or *pretrained* models.**
`zheng2024timeagnostic` Prop. 3.2 (the optimal denoiser reads `t` off the mask count) and
`ou2024radd` §4.3 (the time-free RADD-DSE *outperforms* time-conditioned SEDD-Scale) are both true.

**But `he2023diffusionbert` Table 2 runs the ablation on two models and gets opposite signs:**

| model | time step | PPL |
|---|---|---|
| D3PM, **from scratch** | LTE | 82.34 |
| D3PM, **from scratch** | **TAD** (none) | **125.15** — 52% worse |
| DiffusionBERT, **pretrained** | LTE | 92.53 |
| DiffusionBERT, **pretrained** | **TAD** (none) | **78.76** — *better* |

> "a Transformer encoder trained from scratch needs a specific time-aware module to model the
> reverse process." — §4.3

**`catruna2026induction` adds the mechanism, causally.** A linear probe recovers the global mask
fraction from the residual stream at **R² 0.82–0.91 after layer 0** in models given no timestep
embedding, and patching that direction shifts prediction entropy (13–88% of the low-to-high gap
recovered) while a random-direction patch does not. **The model spends its first attention layer
computing something it could have been handed.**

**Resolution: SCMD trains from scratch at 47M. Keep the timestep embedding. Any future "the time
input is provably redundant, drop it" simplification is pre-registered as prohibited for the
pretraining run.** `sedykh2026stepsched`'s per-`t` model scheduling is not in tension with this —
see contradiction C-1.

### 2.5 Masking granularity — *the unit is supported, the constant is not, and the direction is contested*

**For the tactic as the unit — the strongest number in the lane.** `levine2021pmimasking` Table 1 is
the only source that varies **tokens per semantic unit** as an independent variable:

| masking | 1.08 tok/unit | 1.22 | 2.06 |
|---|---|---|---|
| Random-Token | 79.3 | 77.8 | 72.8 |
| Whole-Word | 79.7 | 79.5 | 77.6 |
| **gap** | +0.4 | +1.7 | **+4.8** |

SCMD's ms16k runs at **3.82 chars/token on Lean**, so a tactic is emphatically multi-token — the
regime where token masking degrades. Corroborated at the encoder (`joshi2020spanbert` Table 6:
geometric spans win 6 of 7, +1.6 SQuAD 2.0 F1) and at an encoder-decoder that has to *generate*
(`lewis2020bart` Table 1: text infilling beats token masking on **every** generation column — CNN/DM
5.83 vs 6.10, XSum 6.61 vs 7.08, ConvAI2 11.05 vs 11.73).

**Five things restrain that, and together they are heavier than the support:**

1. **BART's mechanism is unavailable to SCMD.** Infilling wins *because* a span collapses to **one**
   `[MASK]` — "Text infilling teaches the model to predict how many tokens are missing". SCMD emits
   **one MASK per position**, so masking a 7-token tactic announces its exact length before a
   character is predicted; `rfl` and `linarith [sq_nonneg (a - b)]` are separable by mask count alone.
   Token *deletion* also beats masking (5.87 CNN/DM), same direction: both winning schemes withhold
   length information. **SCMD's span masking is SpanBERT-shaped, not BART-shaped, and the difference
   is the whole mechanism BART's gain is attributed to.** Only `kim2025flexmdm` (held) escapes it, and
   it changes the forward process.
2. **The span advantage may be transient in SCMD's data regime.** `levine2021pmimasking` §5.1: in the
   *data-limited* arm the better scheme "reached a plateau, and Random-Span Masking caught up after
   enough training steps"; the advantage becomes permanent only after a 3.5× corpus enlargement.
   **SCMD is 31.6M tokens × 100 epochs** — far deeper into scarcity. Honest prediction: `p_tac`'s
   span half buys **convergence speed, possibly no final quality**. Worth having on a 21.5-hour
   pilot; §6 should not claim quality.
3. **The token half is load-bearing.** `joshi2020spanbert` Table 6: token masking **wins coreference,
   77.7 vs 76.4** — the one task requiring binding a mention to a distant antecedent. A Lean proof is
   dense with that (`h₁` from an early `intro`, consumed by a late `exact`). If the effect is
   task-shaped, 50/50 is closer to right than either extreme.
4. **The mixture weight is a tunable with a non-monotone, task-dependent sign.** `tay2023ul2` §4.5:
   mixtures beat every component alone, all-long-span (Var-H) "performs poorly", and a component that
   helps at ~20% **hurts at 50%**. `p_tac = 0.5` is unswept with no pre-registered rule for moving it.
5. **Semantic spans are not automatically better than random ones.** `joshi2020spanbert` §6.1: named
   entities and noun phrases do not beat random spans. Lean tactics are exact syntactic constituents
   rather than noisy NLP guesses, so the analogy is imperfect — but §6 should not assert "semantic
   units are the right unit" as though the literature supported it.

**Three sources say the granularity should not be constant, and none supports a constant:**

- **as a function of `t`** — `li2026granularity`: spans at high noise, tokens at low, preserving the
  marginal mask rate. Its ablation is the reassuring part: **structured exposure + token commitment
  is SCMD's exact combination**, reaching 82.7% final topic coverage against NDGC's 84.2% and 46.7%
  vs 50.4% exact skeleton. The large remaining gap is in *early* recovery (57.5% → 79.1%). SCMD is on
  the good side of the big effect. But a constant 50/50 spends half its **low**-`t` draws masking
  whole tactics (the polishing regime) and half its **high**-`t` draws masking isolated tokens
  ("scattered word crumbs") — the one spec line this literature directly contradicts.
- **as a function of the token** — `he2023diffusionbert`'s spindle schedule gives each token its own
  `α_t` from its unigram entropy, masking informative tokens first so the reverse process is
  easy-first; perplexity improved 18% (D3PM) / 19% (DiffusionBERT). In Lean, tactic keywords are the
  low-entropy class and premise names the high-entropy one, so **spindle is the training-side
  counterpart of the sampling-side trivial-token bias `huang2026uncode` patches.** Computable over
  `corpus_v2` with a unigram count.
- **finer than a token** — `chao2025mdmprime`: sub-token partial masking takes OpenWebText PPL
  **21.52 → 15.36 (28.6%)**, beating a matched AR model at 17.54. See contradiction C-4.

**And the honest negative: no source, at any scale, ablates span-vs-token corruption under a
diffusion objective.** Searched three times across two passes with the queries recorded in the pass-3
staging file. Every span/token result above is single-mask-rate MLM or encoder-decoder denoising.

**The one cheap intervention nobody has priced.** `tay2023ul2` feeds a mode token telling the model
which denoiser produced the corruption, and "using the right or wrong prompt can lead to a **48% gap
in performance** (on XSum, Rouge-1)". Under `p_tac = 0.5` SCMD's decoder solves two different inverse
problems — "complete this partial tactic" and "produce a whole tactic from nothing" — with no way to
tell which. One extra input bit alongside the timestep embedding. (Caveat: UL2's 48% is downstream
prompting at 20B where the mode token also selects fine-tuning behaviour — an upper bound.)

**The corruption *type* question is closed cheaply.** `clark2020electra` Table 5 isolates it at
BERT-Base from scratch with identical data and compute: replacing `[MASK]` with a **plausible
generator sample** and predicting the original is **82.4 vs BERT's 82.2 — +0.2 GLUE, inside the
noise.** `liu2025ddpd` adds that under a diffusion objective it also imports a second learning
problem (detection) that needs a planner to solve. **Do not spend a pilot arm on a
uniform/plausible forward process.**

### 2.6 Conditioning — *architecturally justified twice, and the training practice is contested*

**SCMD's encoder–decoder split earns a second, independent justification the whitepaper does not
make.** `gong2023diffuseq` puts source and target in one shared stack and noises only the target
half — and then has to bolt on an **anchoring function at every one of 2,000 sampling steps** that
overwrites the recovered source with the original, because the network keeps altering it. **SCMD's
split makes that anchoring structural and free.** §5.1 currently justifies the encoder on
permutation-invariance grounds only.

**`lou2024sedd` reframes what the encoder buys, and the reframing is worth adopting.** For a
ratio-parameterised model conditioning is free at inference by Bayes' rule from an *unconditionally*
trained score, with no conditional training at all. So SCMD's 5,248 encoder positions do not buy
conditioning *capability* — they buy the ability to present `BASE` as a **permutation-invariant set
of K slots** rather than a serialised prefix. That is C1, and it is not expressible as a prompt.
**The encoder is a §5.1 invariance decision, not a §6 conditioning decision.**

**But "never corrupt the conditioning" is contested by three sources and defended by none that
measured the alternative's cost.** `fujinuma2026infilling`: "response-only masking during SFT
prevents prompt infilling regardless of architecture" — no training signal, no capability;
`dieleman2022cdcd` §4.1 finds an equal mixture of prefix and fully-random masks "actually slightly
improves prefix completion performance" and ships 10% conditioning dropout for CFG;
`nie2026illada` §2.2 masks the SFT prompt too. Against them: `li2026granularity`'s entire setting is
SCMD's (visible context, only the target denoised), and it works.

Three consequences for SCMD, in increasing cost: unsupervised CFG is unavailable (`nie2025smdm`
eq. 7 needs a distribution the model never saw); the model cannot complete a partially-specified
`BASE`; and a `paraphrase`/finetuning corpus that varies a premise's surface form relies on an
encoder that has seen perturbed conditioning, while SCMD's sees exactly one surface per slot.
**Nobody measures whether 10% conditioning dropout *costs* anything on the primary objective.**

**And question (d) is now partly answered from the other side of the cross-attention boundary.**
`piskorz2026masks` appends mask tokens to a prompt: **LLaDA-8B (from scratch) loses 23 (base) and 27
(instruct) points**; the control — the same number of an ordinary repeated token — costs 3 and 10.
Dream-7B (AR-initialised) loses only 6–8, attributed to mask tokens being "less integral" to weights
learned without them. Gradient attribution (Table 1) shows mask tokens dominate the prediction's
gradient over both local and global context in every model. `catruna2026induction` reproduces the
same intervention at attention-only toy scale: local context fixed, distant masks added, prediction
entropy rises **0.29–0.45 nats**. **Two papers ~three orders of magnitude apart, same sign, and
SCMD's decoder carries up to 384 mask positions from random initialisation.**

The measured range stops at ~50 masks; SCMD's canvas is 384, so the magnitude does not transfer and
the direction does. The proposed mechanism is distribution shift — "during training, random noising
rarely produces long unmasked prefixes followed by large contiguous mask spans". **SCMD's
confidence-ordered sampler produces exactly those states by construction, and i.i.d. Bernoulli
masking never trains for them. `p_tac`'s span half partially closes that gap — a new argument for
tactic-granular masking the whitepaper does not make.**

### 2.7 Self-conditioning — *absent from the spec, and the largest effect-per-line in the lane*

`cardei2026selfcond` is the first ablation of self-conditioning inside an absorbing-mask MDM.
Generative perplexity on OWT: **87.64 → 44.59 at 128 steps (49.1%)**, 42.89 → 23.72 at 1000 (44.7%).
Token entropy and both autoregressiveness statistics unchanged, so the cheap explanations are ruled
out.

Three readings that bound it hard:

- **At 1 step it buys nothing** (4169 → 4060, inside the param-matched control at 4085). The effect
  is purely cross-step, and its *relative* size is largest at the smallest multi-step budget measured
  (128). **SCMD samples at 32/64 — 2–4× below anything measured.**
- **The headline regime is post-training adaptation of a converged 262B-token backbone.** For
  from-scratch training the paper's own reasoning keeps Analog Bits' **λ = 0.5** dropout. The
  P4-relevant claim is "measure it", not "always-on".
- **The gain is invisible to likelihood** (≤23.73 → ≤23.10 test PPL). A P4 self-conditioning ablation
  evaluated on validation NELBO will conclude the change does nothing.

`chen2023analogbits` supplies the from-scratch recipe and its cost ceiling — concatenate the previous
`x̃₀`, zero it 50% of the time, **do not backpropagate through it**, "less than 25%" extra training
time, negligible sampling cost — and the warning: 400 sampling steps gave "drastically worse sample
quality" than 100 because of how self-conditioning interacts with the schedule. **If adopted, the
32-vs-64-step ablation must be re-run, not carried over.**

**The SCMD-shaped mechanism, worth stating in §6.** In a masked diffusion the model already sees its
own *committed* predictions — an unmasked position is a decided token. What self-conditioning would
restore is the previous step's **soft** estimate at positions that are *still masked*. Corollary: a
pointer decision at a still-masked slot currently restarts from `MASK` at every one of 32–64 steps.

### 2.8 Decoding and the step budget — *the sampler is exonerated; 32 steps is not*

**Confidence ordering is defended at SCMD's scale, and the headline reading of the best source is the
wrong one.** `kim2026confidenceshortcut`'s abstract sounds like an indictment; Table 1 is not. With
**plain uniform-random-mask training — SCMD's scheme — confidence decoding scores 0.992 on the
hardest carry-chain stratum**, within 0.008 of the dependency-respecting oracle order, at 0.4M–21M
parameters. The collapse (0.992 → 0.026) belongs entirely to confidence-*aligned training*. **This is
a positive result §8.1 can cite and currently does not.**

Corroborated at 7B: `peng2025pathplanning` Table 6 — greedy/confidence ancestral **0.161** vs vanilla
ancestral 0.121 on HumanEval pass@1 (+33% relative), i.e. what SCMD already specifies.

**Four things bound it:**

1. **Task shape.** `huang2026uncode` Fig. 2(b), same weights, three samplers: GSM8K (sequential
   reasoning) uniform 48.8 / **confidence 59.1** / semi-AR **77.9**; 4×4 Sudoku (global planning)
   uniform 2.2 / **confidence 23.8** / semi-AR 0.0. **Confidence loses 18.8 points on reasoning and
   wins 21.6 on planning.** A Lean proof is both — selection over a presented set (planning) written
   as a dependency-ordered tactic chain (reasoning). **§9's decoding-order ablation has no
   semi-autoregressive arm and should.**
2. **Trivial-token bias.** `huang2026uncode`: greedy lowest-uncertainty decoding commits semantically
   trivial high-frequency tokens at **~40% of commitments against an AR baseline's ~20%**, and
   suppressing them improves accuracy **monotonically**. Same shape as the vocab/pointer split — Lean
   delimiters and keywords are near-deterministic given a partial proof, premise pointers are the
   actual proof-search decision. **This upgrades "R9 blocks R5" from a structural worry to a
   predicted, instrumentable behaviour.**
3. **A strictly better criterion exists and is ill-posed for SCMD.** `kim2025tokenordering` Table 2
   on Sudoku: MDM 6M top-probability 18.51% vs **top-probability-margin 89.49%** — a **4.8× gap**,
   beating a 42M AR model trained with the correct order (87.18%). The margin differs from
   top-probability exactly when the model is split between two candidates, which *is* SCMD's premise-
   selection failure mode. But the margin is ill-posed across a joint `[vocab ; pointer]` softmax.
4. **The structural fix.** `liu2025ddpd` factors the sampler into a **planner** — one scalar logit
   per position, trained from the ELBO on a well-posed binary target — and a denoiser. **A scalar per
   position is comparable across positions however heterogeneous the value distributions are**, which
   sidesteps comparing a probability normalised over ~16k vocabulary entries with one normalised over
   64 slots. Cost: one extra output channel; 2 NFE per step if the full DDPD sampler is used. And its
   *undertrained* arm describes SCMD: at 20k iterations separate planner+denoiser matched a
   denoiser-only model at 750k. **If a planner head is ever tried, the pilot is where it is
   affordable.**

**The step budget is priced, and 32 steps is on the wrong side of the measured knee.**
`benhamu2025ebsampler` names the error a fixed-`k` parallel sampler incurs — **joint dependence
error**, growing in `k` because the `k` commitments are drawn from factorised conditionals. On
89-token Sudoku with a **6M** model, near-full accuracy survives at 10–15 NFE — **6–9 positions
committed per step** — with an *adaptive* rule; fixed top-`k` degrades earlier; and "**all strategies
work best in the single token unmasking regime**".

| SCMD setting | positions/step | vs measured knee |
|---|---|---|
| final sample, 64 steps | 384/64 = **6** | inside the good range |
| eval, 32 steps | 384/32 = **12** | **past it** |

**Consequence: a §9 ablation comparing 32-step and 64-step pass@1 is partly measuring sampler error
rather than the model**, and EB-Sampler's entropy bound is a drop-in fix at no extra per-step cost.

**Corroboration that steps are the wrong place to spend.** `zheng2024rdm` Table 1: reparameterised
absorbing diffusion is saturated by ~16 iterations at MT length, and the gain from the better routing
rule (5.6 BLEU) is an order of magnitude larger than the gain from more steps beyond 10 (0.6 BLEU).
`ou2024radd`'s `E-NFEs(n) = n(1−(1−1/n)^l)` at `l = 384` gives **32.0 of 32** and **63.85 of 64** —
essentially no idle steps, so RADD's and Prime's caching optimisations buy SCMD nothing.

**Free throughput, interacting with R10.** `benhamu2025ebsampler` §6.1: on MBPP with
`max_gen_len = 512` and ~50-token answers, a stopping rule *alone* cuts NFE from **512 to 101.71 at
identical pass@1 (58.8%)** — 5×, purely from not denoising padding. SCMD's `Ly = 384` against a proof
distribution whose p99 is 336 and whose excluded tail is 0.69% is the same arithmetic. §5.4's PENDING
figures should be taken with and without an equivalent rule.

**A numerical audit that is cheap and necessary.** `zheng2024timeagnostic` Table 2: float32 Gumbel
sampling truncates at `1 − 2⁻²⁴`, lowering the effective temperature — generative PPL 31.24 (float32)
vs **126.11 (float64)**, with re-introduced truncation reproducing the float32 result as a control.
Under confidence-ordered *greedy* unmasking with argmax there is no categorical draw and the defect
does not arise; it bites as soon as temperature/top-p sampling generates the `k` samples pass@k needs.
**Any pass@k for k > 1 drawn with float32 Gumbel is measured at an unintended lower temperature.**

### 2.9 Repair (C3) — *the detection half is solved and the proposal half is not*

`liu2025ddpd` Remark 3.2 is the formal limit, and it should be quoted in §6 verbatim: masked
diffusion is "a denoiser-only modeling paradigm with a fixed planner … optimal under the assumption
of a perfect denoiser, which rarely holds in practice. When the denoiser makes errors, this approach
does not provide a mechanism for correcting those mistakes." **C3 is therefore a claim about the
sampler SCMD chooses to add, not about the objective it trains — and the objective as specified
provides no gradient for repair behaviour.**

`frkovic2026remasking` measures the consequence. A **flip-flop** is a position remasked and later
re-predicted to the *same* token; along the entire Pareto frontier flip-flops run **~75–90% for
LLaDA and ~85–95% for Dream**. The detector is not the problem — WINO's confidence approximation
agrees with the exact leave-one-out oracle at ~100%. **The proposal is stale.**

**SCMD is better off in one respect and no better in the other.** Its repair is driven by a *Lean
verifier*, so detection is solved externally and exactly. The proposal half is untouched.
**§6's repair loop needs a pre-registered instrument — the fraction of verifier-flagged positions
whose re-decoded token *differs* — and if that fraction is small, C3 is not demonstrated no matter
what pass@1 does.** The field's answer is 5–25%. Cost note for §5.4: a repair round that changes
nothing still costs a full forward pass.

The positive counterweight is `peng2025pathplanning`: P2-Self over confidence-greedy is +12%
relative (0.161 → 0.180 HumanEval pass@1) at 7B. `frkovic2026remasking` is the reason to distrust
that class of number — WINO's published evaluation omitted the comparison against strong
confidence-based unmasking alone, and adding it removed most of the effect.

### 2.10 The matched comparison (R4) — *the effect SCMD is hunting is small*

Not this lane's primary axis (Tier G.5 owns the methodology) but four datapoints landed here and they
change what R4 must budget:

- **The raw-target penalty is a tax on committing without revision, not on parallel decoding.**
  `zhou2020understanding` Fig. 4, seven decoders, real-target column: Vanilla NAT (1 pass) **−8.88
  BLEU**, FlowSeq (1) −3.45, iNAT/InsT (≈log₂n) −4.82/−4.76, MaskT (10) −2.90, LevT (≈3) −2.25,
  LevT-big −1.35. InsT/MaskT/LevT are all 66M, so the axis is **passes, not parameters**. **SCMD runs
  32–64.** First quantitative reason to expect SCMD's no-distillation stance to cost *less* than
  `ghazvininejad2019maskpredict`'s 2.4 BLEU — **but it is an extrapolation off the end of the range,
  and the penalty is never zero.**
- **Parity without KD replicates, and is bought with search.** `huang2022datransformer`: 0.32 average
  BLEU gap against a *retrained, stronger* AR baseline on raw data — but strip the beam search and
  the same model's raw gap is **1.58** (greedy) or 1.22 (lookahead), a 4–5× widening from the
  decoding rule alone. **SCMD's sampler is search-free.** §9 must not read "NAT matches AR without
  KD" headlines as applying to confidence-ordered parallel unmasking.
- **The seed floor is measured.** DA-Transformer reports σ ≈ 0.05–0.25 BLEU over three seeds against
  arm-to-arm differences of 0.32–1.58. Signal-to-seed-noise in R4's closest published analogue is
  **2–6×, not 50×.** With `wang2026blockwise` (4M–134M from scratch, 8 seeds, "some succeed while
  others stagnate") this is concrete: **a one-seed-per-arm R4 is not a decisive experiment.**
- **The metric hazard has a code number.** `singh2023codefusion`: at 75M on Python, diffusion is
  **1.8 behind** the best AR system at top-1 and **4.5 ahead** at top-5 — a **6.3-point swing from
  `k` alone**, holding on all three languages. `gong2023diffuseq` §4.2 is the same shape in prose
  ("significantly outperforms 4 AR baselines in terms of sentence-level diversity" while conceding
  "room for improvement … in diffusion models' token-level choice"). `yao2026prediff` adds that the
  likelihood gap **narrows with scale** — 14.1 points at Small to 2.0 at Large — so **SCMD's 47M
  pilot is the worst size at which to grade the arms on anything likelihood-shaped.**
- **The nearest published analogue of R4's shape, and it is a dead heat.** `zheng2024rdm` Table 1:
  reparameterised **absorbing-state** diffusion, conditional encoder-decoder at transformer-base,
  **no KD**, 25 iterations — 34.49 / 33.99 / 27.59 on IWSLT14 DE-EN / WMT16 EN-RO / WMT14 EN-DE
  against a matched AR transformer-base's 34.51 / 34.16 / 27.53. **Margin ≤ 0.1 BLEU.**

---

## 3. Contradictions

Thirteen found. **Eight are real disagreements; five are apparent and dissolve on inspection.** None
is a transcription error — every quoted figure on both sides of every pair reproduces from its PDF.

### Real

**C-1. The timestep input is unnecessary (`ou2024radd`, `zheng2024timeagnostic`) vs a from-scratch
model needs it (`he2023diffusionbert`, `catruna2026induction`) vs per-`t` model scheduling
(`sedykh2026stepsched`).** *Real, and it resolves cleanly on initialisation and convergence.*
The time-agnostic results are about the **optimal/converged** model (Prop. 3.2 is a statement about
the optimum; RADD's ablation is GPT-2-small on OpenWebText at convergence). `he2023diffusionbert`
measures the **training** consequence at BERT-base geometry and gets 82.34 → 125.15 PPL from scratch
and 79.95 → 78.76 pretrained — *opposite signs from the same ablation*. `catruna2026induction`
supplies the causal mechanism (R² 0.82–0.91 at layer 0). **`sedykh2026stepsched` is not on this axis
at all**: it schedules *model capacity* across the trajectory (swap in a smaller model at
early/late steps), which presupposes that different `t` need different compute — orthogonal to
whether the network is *told* `t`. **Verdict: keep the timestep embedding.** Scale/regime resolves
it; no measurement is wrong.

**C-2. `1/t` is the worst of six weightings (`shi2025reweighted`) vs `1/t` is shipped unchanged at
8B/12T (`nie2026illada`) vs four equivalent weightings give similar PPL (`ou2024radd`).**
*Real, and split by metric.* `shi2025reweighted` measures **FID on ImageNet-64 at 204M** — a
generation metric; its Simple weighting reduces the CE weight to exactly 1, i.e. SCMD's loss with
`1/t` deleted, for 6.84 → 2.96 FID. `ou2024radd` measures **zero-shot perplexity** and finds the
weighting nearly irrelevant. `nie2026illada` is a **practice** datapoint on benchmarks that reward
likelihood-like behaviour, and it ablates nothing. All three can be true simultaneously:
**the weighting is neutral for likelihood and material for generation.** SCMD is graded on verified
pass@1, a generation metric — which points at Simple — but the evidence is images. **Verdict:
`1/t` stays as the default; any change belongs in a pre-registered arm, never as a free win.**

**C-3. Raise the `t` floor (`ye2024dinoiser`, `jia2025stablemdm`, `clark2020electra`, and
`arriola2025blockdiffusion` §5.2 held) vs no floor at all at 8B (`nie2026illada`).**
*Real, and the reconciliation is a hypothesis, not a measurement.* The proposed reconciler is
**batch size**: at 8B with millions of tokens per step the degenerate low-`t` draws average out
within a step; SCMD's effective batch is 64 examples. `jia2025stablemdm`'s own result predicts this —
"Stratified sampling … is particularly beneficial when the batch size is small. As the batch size
grows, its advantage over simple independent sampling diminishes." **Verdict: the reconciliation is
plausible and unproven; state the floor as a small-batch variance control, and note that
`arriola2025blockdiffusion` §5.2 already contains the principled remedy (learn `β, ω` by minimising
NELBO variance) that nobody in the library had noticed.**

**C-4. Coarser than a token wins (`levine2021pmimasking`, `joshi2020spanbert`, `lewis2020bart`,
`tay2023ul2`) vs finer than a token wins (`chao2025mdmprime`).** *Real in direction, and the axes are
formally orthogonal.* Prime changes the **state space** — each token becomes `ℓ` sub-tokens masked
independently, adding intermediate partially-revealed states — while `p_tac` changes the **unit of
correlation** in the masking pattern. One could mask whole tactics *and* sub-tokenise. But the
direction genuinely opposes `p_tac`'s motivation, and Prime's number is the larger and the only one
measured under a diffusion objective (21.52 → 15.36 PPL, beating a matched AR at 17.54). **Two
caveats hollow out its transfer:** its stated motivation is *sampler utilisation* ("37% of the 1,024
steps produce no update"), and by `ou2024radd`'s `E-NFEs` SCMD has ~0 idle steps at 32/64 — so the
efficiency half is void for SCMD and the paper does not separate the two contributions; and `ℓ = 2`
doubles the decoder to 768 queries. **Verdict: `p_tac`'s direction is unsupported by the only
diffusion-objective granularity measurement that exists. Nothing resolves this — the ablation has
never been run.**

**C-5. High corruption rates degrade quality (`tay2023ul2` X-denoiser, `raffel2020t5` Table 6: 50%
costs 2.0 GLUE) vs higher mask rates are better (`wettig2023masking`, Tier G.4).** *Real, unresolved,
and UL2 flags it itself* — "slightly conflicts with the finding of (Wettig et al., 2022)". Three
sources, three regimes (encoder-decoder denoising at fixed rate; decoder-only; encoder-only MLM), no
consensus. **This does not directly bind SCMD** — a diffusion objective must train across all rates
by construction — but it is the evidence base for whether the high-`t` end is worth its share of the
budget, and it is contradictory. **Verdict: §8.1 should carry both, and neither licenses moving
SCMD's endpoints.**

**C-6. Never corrupt the conditioning (SCMD's spec, `li2026granularity`, `gong2023diffuseq`) vs
corrupt some of it (`fujinuma2026infilling`, `dieleman2022cdcd`, `nie2026illada`).** *Real, and one
side has measured only the benefit while the other has measured only the cost.*
`fujinuma2026infilling` measures what clean conditioning *forecloses* (prompt infilling, and by
extension unsupervised CFG) but explicitly does not measure whether full-sequence masking costs
anything on the response-only task. `dieleman2022cdcd` is the only source that touches that, finds
mixing "slightly improves" prefix completion, and is continuous-embedding diffusion at 1.3B-token
scale. `nie2026illada` masks the prompt but ablates nothing. **Verdict: a live disagreement, and the
missing measurement (does 10% conditioning dropout cost SCMD anything?) is cheap and unbudgeted.**

**C-7. Put more sampling steps early (`shi2024md4`'s cosine grid) vs the middle of the trajectory
matters most (`sedykh2026stepsched`).** *Real, and different quantities are being optimised.* MD4's
cosine grid slows unmasking *at the start* to reduce simultaneous-commitment conflicts — a
**joint-dependence** argument, the same one `benhamu2025ebsampler` formalises. `sedykh2026stepsched`
measures where a small model disagrees most with a large one and finds the **middle** — a
**capacity-allocation** argument. Both are measured by generative perplexity at GPT-2 scale. They
prescribe opposite grids. **`dieleman2022cdcd`'s criterion reconciles them in principle** ("makes the
rate of decrease of uncertainty approximately constant during sampling") and requires SCMD's own
`loss_by_t`, which already exists for R8. **Verdict: measure before choosing; do not adopt either
grid on authority.**

**C-8. Remasking repair helps (`peng2025pathplanning`: +12% relative pass@1) vs remasking repair is
mostly a no-op (`frkovic2026remasking`: 75–95% flip-flops, +2.6% at pass@1 shrinking to +0.7% at
pass@64) vs remasking has preservation bias (`yu2026revise`, held).** *Real, and it is a
baseline-strength disagreement.* `frkovic2026remasking`'s entire contribution is that WINO's
published evaluation omitted the comparison against strong confidence-based unmasking alone; adding
it removed most of the effect. `peng2025pathplanning`'s P2-Self is measured against greedy ancestral
at 7B on HumanEval and sweeps `η` per task reporting the best — a tuned-on-test protocol.
**Verdict: `frkovic2026remasking` is the better-controlled measurement and it is the one to believe.
Neither is SCMD's C3 (verifier-driven, exact detection), but the proposal-staleness half applies in
full to both.**

### Apparent — dissolve on inspection

**C-9. Confidence-aligned *training* is catastrophic (`kim2026confidenceshortcut`: 0.992 → 0.026) vs
confidence-ordered *sampling* is recommended (`kim2025tokenordering`, `nie2025llada`,
`peng2025pathplanning`).** *Not a contradiction — different objects, and Table 1 of the "against"
paper is the strongest support for the "for" position.* With plain uniform-random-mask training —
SCMD's scheme — confidence decoding scores **0.992** on the hardest stratum, within 0.008 of the
oracle order. The collapse belongs entirely to PAPL's confidence-weighted *loss* and (mildly) PUMA's
confidence-shaped *masking*.

**The asymmetry is the thing to record, and §8.1 should state it rather than rediscover it.**
`zheng2024rdm` §4.2/§4.3 licenses the **sampler** drifting from the training distribution — the
objective is invariant to the routing distribution up to reweighting, so "its explicit probability
distribution is possibly different from the one used in training" is fine.
`kim2026confidenceshortcut` forbids dragging **training** toward the sampler. Both are true and they
are not symmetric.

**C-10. Confidence decoding wins (`kim2025tokenordering`: Sudoku 6M MDM 89.49% beating a 42M ordered
AR) vs confidence decoding loses (`huang2026uncode`: −18.8 to semi-AR on GSM8K).** *Not a
contradiction — task-shaped, and the same paper measures both signs.* `huang2026uncode` Fig. 2(b)
shows confidence **winning by 21.6** on Sudoku and **losing by 18.8** on GSM8K with identical
weights. `kim2025tokenordering`'s tasks are Sudoku/Zebra/SAT — all in the planning column.
**`kim2025tokenordering`'s endorsement is bounded by task type, not contradicted.**

**C-11. Span masking wins (`lewis2020bart`) vs SCMD's span masking cannot get the win.** *Not a
contradiction between sources — a mechanism mismatch that voids the transfer.* BART credits the gain
to hiding the span's length (one `[MASK]` per span); SCMD emits one `MASK` per position. Token
deletion also beats masking, same direction. **The finding is sound; its applicability to SCMD is
not, and §6 should say so.**

**C-12. Self-conditioning: `λ = 0.5` dropout (`chen2023analogbits`) vs full always-on beats it by
>2× (`cardei2026selfcond`).** *Not a contradiction — the later paper explicitly scopes its own
finding.* "the paper shows that partial self-conditioning, including the commonly used 50% dropout
strategy for training self-conditioned models from scratch, is suboptimal **in the post-training
regime**", and its §6 reasoning keeps `λ = 0.5` for from-scratch training. **SCMD is from-scratch:
`λ = 0.5` is the recommended setting from both papers.**

**C-13. Step counts: 32 is the default (`yao2026prediff`) vs saturated by 16 (`zheng2024rdm`) vs
"all strategies work best in the single token unmasking regime" (`benhamu2025ebsampler`).**
*Not a contradiction — the invariant is positions committed per step, not step count.* RDM's MT
targets are ~30 tokens over 16 iterations (~2/step); EB-Sampler's Sudoku is 89 tokens at 10–15 NFE
(6–9/step); SCMD is 384 over 32 or 64 (12 or 6/step). Normalised, all three agree: **fewer positions
per step is better, and the knee sits near 6–9.**

### Cross-lane, and the most consequential item in this review

**W-1 — see §4.1.** `whitepaper.md` §6's attribution of `p_tac`'s stability benefit to
`leang2026pythagoras` is **contradicted by that paper's own appendix**. This is a prose defect, not a
note defect, and it is outside this lane's edit permission.

---

## 4. Prose audit

### 4.1 W-1 — §6's `p_tac` citation is contradicted by the paper it cites

`whitepaper.md:769–773` states:

> **Tactic-granular masking.** With probability `p_tac = 0.5`, mask whole Lean tactics as units rather
> than random tokens — Pythagoras-Prover (`leang2026pythagoras`) reports this is what keeps training
> stable on long Lean proofs …

**Three separate problems, all verified against `references/pdf/2606.12594.pdf`:**

1. **The phrase is borrowed from the paper but its subject is a different mechanism.** The source
   sentence (PDF text line 648–649) reads: "has been reported to destabilise as the target length
   grows [Kim et al., 2025b]; we find that **the dynamic proof-reasoning filtering scheme of §2.2**
   carries over to this regime and **keeps training stable on long Lean proofs**." The stability is
   attributed to Pythagoras's **data-filtering scheme**, not to tactic-granular masking.

2. **Pythagoras's own analysis says tactic masking makes stability *worse*.** Appendix C.3, *Extension
   to tactic-based masking* (PDF text lines ~2536–2549), derives
   `Var[L̂_tac | t, x₀] ≈ ((1−t)/t) Σ_k ℓ²_{τ_k} ≈ ℓ̄² s̄ · L(1−t)/t` and concludes verbatim:

   > "Tactic-based masking therefore inherits the same L- and t-dependence and amplifies it by roughly
   > s̄, so the instability is, if anything, more pronounced for Pythagoras-Prover-Diffusion than for
   > a token-level masked-diffusion model at the same context length."

   where `s̄` is the **mean tactic length**. **§6 cites the paper for the opposite of what it
   concludes.**

3. **There is no `0.5` and no mixture in Pythagoras at all.** The paper masks tactic spans
   *exclusively* — "independently across tactics. A whole tactic is therefore either masked in full
   or kept intact" (PDF line 686) — i.e. `p_tac = 1.0` in SCMD's parameterisation. `gates.toml`'s
   `[S10]` already knows this (`tactic_atomic_frac = 1.0  # at p_tac = 1.0`). **`p_tac = 0.5` is
   SCMD's own invention with no external source, and §6 presents it as adopted.**

**Why this matters beyond bookkeeping.** Pythagoras Eq. (5) is an **independent, Lean-specific
derivation of exactly the low-`t` variance problem** that `jia2025stablemdm`, `ye2024dinoiser`,
`clark2020electra` and `piskorz2026masks` converge on from four other directions — and it says
`p_tac`'s span half **amplifies it by `s̄`**. That makes the pass-2 recommendation to *histogram Lean
tactic token length over `corpus_v2` in ms16k* doubly load-bearing: `s̄` is simultaneously the
`raffel2020t5` span-length check (is the median ≥10 tokens, where T5 measured span corruption turning
negative?) **and** the gradient-variance amplification factor in Pythagoras Eq. (5). **One pass over
`corpus_v2`, no Lean toolchain, and it prices both.**

*I did not edit `whitepaper.md`, `references/notes/leang2026pythagoras.md` (not in this lane, and its
existing quotes are accurate — it simply does not carry Appendix C.3), `CLAUDE.md`, `INDEX.md`,
`scmd.bib` or anything under `tests/`.*

**Handoff:** `references/notes/leang2026pythagoras.md` should gain an Appendix C.3 section, and
§6's sentence needs rewriting. Neither is mine to do.

### 4.2 CLAUDE.md's Tier G narrative

The Tier G preamble's four "things the second pass settled" contains **nothing from G.3** — all four
are G.1/G.2 items (depth, the encoder mask, LayerNorm/RMSNorm, warmup/β₂). That is accurate as far
as it goes; the pass-3 staging file proposes two G.3 headline candidates and both are supportable:

- **(a) the `1/t` weight is implicated in MDLM locality bias and SCMD's premise encoder is the thing
  that loses** — supported by `piskorz2026masks` §4.2, but it is a *hypothesis in the source* ("We
  hypothesise"), not an ablation. If it goes in the preamble it must be worded as a mechanism
  proposal that three other sources agree with, not as a measurement.
- **(b) keep the timestep embedding** — supported by a two-model ablation with opposite signs
  (`he2023diffusionbert` Table 2) plus causal probe evidence (`catruna2026induction`). This one is a
  measurement and is the stronger candidate.

**A third candidate the staging file does not name, and it is arguably the most actionable:**
**32 eval steps commits 12 positions per step, past the measured knee at 6–9** — so §9's
32-vs-64-step ablation partly measures sampler error rather than the model.

### 4.3 `substantiates` columns — one row is wrong, three are overstated

Checked all 43 rows in `INDEX.md` §"Tier G.3" and the corresponding CLAUDE.md rows against the notes.

| row | issue |
|---|---|
| **`chao2025mdmprime`** — INDEX line 277, "whitepaper §6 — masking granularity (`p_tac = 0.5`)" | **Wrong as stated.** The row reads as though the entry *substantiates* `p_tac = 0.5`. The note's own first caveat is "**Directly contradicts the direction of SCMD's `p_tac = 0.5`** … nothing in the literature found here supports masking *coarser* than a token in a diffusion LM. `p_tac = 0.5` remains unablated and now also unsupported." CLAUDE.md's row is the same. **Should read "bounds/contradicts", not bare "masking granularity".** |
| `li2026granularity` — "conditional masked diffusion with an uncorrupted context" | Accurate, but the row omits the note's *reassuring* half — SCMD's structured-exposure + token-commitment combination reaches 82.7% vs NDGC's 84.2%. As written the row reads as pure indictment. |
| `kim2026confidenceshortcut` — "§6 — confidence-aligned training is catastrophic, plain random masking is not" | Accurate and well-phrased. The **positive** finding (0.992 with SCMD's own training scheme) is the one §8.1 should cite and no row says so explicitly. |
| `piskorz2026masks` — "locality bias traced to the `1/t` weight" | Overstated by one word. The note's caveat: "The `1/p` attribution in §4.2 is stated as a **hypothesis** and is not ablated". "traced to" should be "attributed to". |
| `nie2026illada` — "the recipe of record … SCMD's `1/t` NELBO weight unchanged" | Accurate, and the note correctly flags that "Citing this for the `1/t` weight is citing a *practice*, not evidence." The INDEX row does not carry that qualifier. |

Every other row's `substantiates` text is consistent with its note.

### 4.4 §6 / §8.1 hyperparameter audit

**supports** = at least one lane source measures in this direction · **silent** = nothing in the
library bears on it · **contradicts** = at least one lane source measures against it.

| # | §6/§8.1 assertion | verdict | evidence |
|---|---|---|---|
| 1 | Absorbing-state (masked) diffusion, MDLM parameterisation | **supports** | `austin2021d3pm` (origin); `lou2024sedd` App. D — uniform lacks absorbing's linear compute/quality trade; `ou2024radd` (absorbing's conditionals are time-independent) |
| 2 | Linear schedule `α_t = 1 − t` | **supports** | `austin2021d3pm` §3.2 — it is the *mutual-information-linear* schedule, not an arbitrary one; `shi2024md4` Table 4 confirms linear → CE weight `1/t` |
| 3 | The schedule choice matters | **contradicts** (mildly, and usefully) | `shi2024md4` §3.3 / `kingma2021vdm` §5.1 — the continuous-time ELBO is invariant to the schedule **except at the endpoints**. Only the clipping is load-bearing |
| 4 | `t ~ U(0.001, 0.999)` — **the 0.001 floor** | **contradicts** | 4 sources say raise it (`ye2024dinoiser` C1, `jia2025stablemdm`, `clark2020electra`, `piskorz2026masks`); 1 says no floor at all at 8B (`nie2026illada`). **Nothing supports 0.001.** `arriola2025blockdiffusion` §5.2 (held) has the principled remedy |
| 5 | `t` sampled **i.i.d. uniform** per example | **contradicts** | `kingma2021vdm` App. I.1 (60× variance reduction, one line, unbiased); `jia2025stablemdm` StraTS (`k = ⌈√64⌉ = 8`, "particularly beneficial when the batch size is small"); `nichol2021improvedddpm`; `dieleman2022cdcd`. **Four rungs above SCMD's, none adopted** |
| 6 | `1/t` loss weight — the derivation | **supports** | `shi2024md4` Table 4; the §6 arithmetic is correct |
| 7 | `1/t` loss weight — as the best objective | **contradicts** for generation, **supports** as practice | `shi2025reweighted` Table 2 (6.84 → 2.96 FID for Simple, i.e. weight 1); `piskorz2026masks` §4.2 (locality bias); vs `nie2026illada` (shipped at 8B/12T), `ou2024radd` (neutral for PPL) |
| 8 | Loss over the joint `[vocab ; pointer]` space; pointer as gold label | **silent** | **Nothing in the library measures a copy/pointer head under any diffusion loss weighting.** Four searches across three passes. `zheng2024rdm` is the closest formal statement and it is a *negative* (the reweighting is a scalar, so it cannot be R9's cause). `clark2020electra` §3.2's sigmoid copy gate in a bidirectional MLM is the only adjacent instance |
| 9 | `TARGET`/`BASE` never corrupted — as architecture | **supports** | `gong2023diffuseq` (the encoder split makes anchoring free); `li2026granularity` (its exact setting); `lou2024sedd` (reframes it as a §5.1 invariance decision) |
| 10 | `TARGET`/`BASE` never corrupted — as training practice | **contradicts** | `fujinuma2026infilling` ("prevents prompt infilling regardless of architecture"); `dieleman2022cdcd` §4.1 (mixed masking "slightly improves"; 10% dropout shipped); `nie2026illada` §2.2 (masks the prompt) |
| 11 | Tactic as the masking **unit** | **supports** | `levine2021pmimasking` Table 1 (+4.8 F1 at 2.06 tok/unit; SCMD is at 3.82 chars/token); `joshi2020spanbert` (6/7 columns); `lewis2020bart` (every generation column) |
| 12 | `p_tac` = **0.5**, constant | **contradicts / unsupported** | No source states 0.5. `tay2023ul2` §4.5 (a component helping at 20% hurts at 50%); `li2026granularity` (should be a function of `t`); `he2023diffusionbert` (should be a function of the token); `chao2025mdmprime` (the direction is wrong). **No source ablates span-vs-token under a diffusion objective at all** |
| 13 | `p_tac`'s attribution to `leang2026pythagoras` for **stability** | **contradicts — by the cited paper itself** | **W-1.** Appendix C.3: tactic masking amplifies gradient variance by `s̄`, "the instability is, if anything, more pronounced". The "keeps training stable" phrase belongs to that paper's §2.2 data-filtering scheme |
| 14 | Span masking gains transfer from BART | **contradicts** | `lewis2020bart` §2.2 — the gain is credited to hiding span length; SCMD emits one MASK per position. Token deletion (also length/position-hiding) beats masking too |
| 15 | `p_tac` preserves the marginal mask rate | **silent in §6** (should be asserted) | `li2026granularity` §4.1 makes marginal preservation the design constraint that keeps the `1/t` bookkeeping intact. §6 never states it; `gates.toml` `[S10]` checks atomicity, not the marginal |
| 16 | Fixed `Ly = 384`, learned `<eos>` + `<pad>` tail | **contradicts** | `kim2025rainbowpadding` Table 1: **0.9% vs 34.3% MATH** at `#blocks = 1` — **SCMD's regime**, mean response length 1.4 tokens; `huang2026uncode` (boundary-first commitment makes the tail decided *first*); `nie2026illada` (variable-length generation is the deployed answer). Only `gong2023diffuseq` supports it, and its sampler never *commits* |
| 17 | R10's mitigation: exclude `<pad>` from confidence ranking | **contradicts** | `kim2025rainbowpadding` §4 measures the closest published version and reports it "often causes the model to overshoot the true response length, leading to failed termination and repetitive outputs". **In Lean that is `no goals to prove` — a verification failure, not a cosmetic one.** The paper's remedy (7 cyclic pad symbols; random padding explicitly fails) changes the tokenizer's special-token set and therefore `corpus_id` |
| 18 | Block diffusion as the scale-up path | **supports**, with §6's stated caveat | `arriola2025blockdiffusion`; `wang2026blockwise` adds that blockwise locality *fixes* MDM trainability at 4M–134M |
| 19 | 32 (eval) / 64 (final) denoising steps | **contradicts at 32, supports at 64** | `benhamu2025ebsampler` §6.2: the knee is 6–9 positions/step. 64 steps → 6 ✓; 32 steps → **12 ✗**. `zheng2024rdm` (saturated by 16 at MT length); `yao2026prediff` (32 is the field default); `ou2024radd` (no idle steps at either) |
| 20 | Confidence-ordered unmasking | **supports** at SCMD's scale, **bounded** by task | `kim2026confidenceshortcut` Table 1 (0.992 with SCMD's training scheme — a positive result §8.1 does not cite); `peng2025pathplanning` (0.121 → 0.161); bounded by `huang2026uncode` (−18.8 on sequential reasoning, +21.6 on planning) and `kim2025tokenordering` (margin 18.51 → 89.49, ill-posed across a joint softmax) |
| 21 | Confidence ordering is unbiased over position and token class | **contradicts** | `huang2026uncode`: **rigid boundary bias** (U-shaped commitment order) and **trivial token bias** (40% vs an AR baseline's 20%), with suppression improving accuracy monotonically |
| 22 | The sampler may drift from the training distribution | **supports**, and §8.1 does not state the licence | `zheng2024rdm` §4.2 — the objective is invariant to the routing distribution up to reweighting. **The converse is prohibited** (`kim2026confidenceshortcut`). §8.1 should record the asymmetry |
| 23 | Verifier-guided local repair, `r = 4`, "absence of a second model" | **contradicts / bounded** | `liu2025ddpd` Remark 3.2 (masked diffusion is denoiser-only with a fixed planner; "does not provide a mechanism for correcting those mistakes" — so the *objective* provides no gradient for repair); `frkovic2026remasking` (**75–95% flip-flops**; the binding constraint is proposal, not detection). `peng2025pathplanning` is the positive at 7B |
| 24 | Timestep input exists (implied by §5/§8.1, never argued) | **supports** | `he2023diffusionbert` (from-scratch D3PM 82.34 → 125.15 without it); `catruna2026induction` (computed at layer 0 anyway, R² 0.82–0.91). **§6 never states this as a decision and the library previously implied the opposite** |
| 25 | Self-conditioning — **absent from §5/§6/§8.1 entirely** | **silent (an omission, not an error)** | `cardei2026selfcond`: 44.7–49.1% generative PPL in an MDM, invisible to likelihood (0.63 test PPL); `chen2023analogbits`: <25% training cost from scratch, λ = 0.5. **Nothing measured below 128 sampling steps** |
| 26 | R5's action "raise `p_tac`" (§10) | **unsupported, and probably backwards** | No source relates `p_tac` to decoding order or AFP. Pythagoras Eq. (5) says raising it raises gradient variance by `s̄` |
| 27 | float32 categorical sampling for pass@k | **contradicts** | `zheng2024timeagnostic` Table 2: 31.24 vs **126.11** generative PPL from a float32 Gumbel truncation, with the truncation-reintroduced control confirming the mechanism. Harmless under greedy argmax; bites for `k > 1` |
| 28 | Repair rounds cost only what they achieve (§5.4 accounting) | **contradicts** | `frkovic2026remasking`: a no-op repair round still costs a full forward pass, and WINO reaches its best score at *lower* throughput than the baseline once overhead is counted |

**Summary: 9 supports · 3 silent · 14 contradicts/unsupported · 2 mixed.**

**The four §6/§8.1 assertions with no backing anywhere in the library:**
`p_tac = 0.5` as a constant (#12); the `0.001` floor specifically (#4); the joint `[vocab ; pointer]`
loss under any diffusion weighting (#8); and R5's "raise `p_tac`" action (#26).

---

## 5. Pricing the transfer

SCMD is a ~47M/145M **encoder-decoder masked-diffusion prover** over Lean proof source, `Ly = 384`
decoder positions, ~100 epochs on a **repeated** 31.6M-token corpus, with a **pointer head** over
K = 64 premise slots, graded on **verified pass@1**. Most of this lane is unconditional text
generation at larger scale on single-pass data.

| recommendation | validated at | objective / metric | transfers? |
|---|---|---|---|
| Keep the timestep embedding | BERT-base (~110M) D3PM from scratch, LM1B; attention-only 1–3 layers, `d=512` | LM1B PPL; induction score | **Yes.** From-scratch is the load-bearing condition and SCMD is from-scratch. Both sources agree from independent directions |
| Low-discrepancy / stratified `t` | CIFAR-10 Gaussian diffusion (`kingma2021vdm`); SFT of 8B MDMs (`jia2025stablemdm`) | VLB variance; GSM8K/HiTab | **Yes, mechanism only.** Unbiased by construction, batch-size-dependent benefit, and SCMD's batch of 64 is the favourable end. The *magnitudes* (60×) are image-diffusion and do not transfer |
| Raise the `t` floor | continuous-embedding MT (`ye2024dinoiser`); 8B SFT (`jia2025stablemdm`); BERT-base MLM (`clark2020electra`) | BLEU; accuracy; GLUE | **Direction only, and it is contested at 8B.** DINOISER's stated mechanism (embedding-space discreteness) has **no masked analogue**; only its statistical claim transposes. Label as a hypothesis |
| Simple (constant) CE weighting instead of `1/t` | 204M/324M pixel diffusion, ImageNet-64 | **FID / IS** | **Direction plausible, magnitude unknown.** The 2.31× is images. And it makes SCMD's reported NELBO *worse* while (predicted) making samples better — any NELBO gate becomes non-comparable across weightings |
| Tactic-granular masking (the unit) | BERT-base MLM at 15% fixed rate; BERT-large; 6+6 encoder-decoder AR | SQuAD F1; generation PPL | **Partially.** The tokens-per-unit mechanism transfers (SCMD is at 3.82 chars/token). BART's length-hiding mechanism **does not** (one MASK per position). The data-scarcity plateau bites hard: SCMD is far deeper into scarcity than PMI-Masking's limited arm |
| `p_tac` as a function of `t` | BD3LM/MDLM/SEDD, **parameter count not printed**, synthetic topic-skeleton task, 2 seeds | topic coverage / skeleton exactness | **Weakly.** The scale-of-validation convention cannot be satisfied — the paper prints no model size. Its groups are arbitrary contiguous blocks, SCMD's are semantic, and `joshi2020spanbert` §6.1 warns that linguistic spans do not automatically beat random ones |
| Spindle schedule (per-token entropy) | BERT-base D3PM, LM1B unconditional | PPL / BLEU | **Mechanism only.** Discrete-time D3PM with fixed `T`, unconditional. The unigram-entropy input is computable over `corpus_v2`; the schedule is orthogonal to `p_tac` (rate-by-token vs contiguous spans) |
| Self-conditioning | 92.4M–170M MDLM, OWT, **262B pretraining tokens, post-training adaptation**; images (`chen2023analogbits`) | generative PPL; FID | **Regime-mismatched at the headline.** SCMD is from-scratch on 31.6M×100 — the paper's *other* regime, where it keeps λ = 0.5. And **nothing is measured below 128 steps**; SCMD samples at 32/64 |
| EB-Sampler / entropy-bounded unmasking | 6M discrete DiT from scratch on 48k puzzles (the relevant arm); 7–8B (headline) | solved/not-solved; pass@1 | **Yes — the best-matched sampler evidence in the lane.** §6.2's arm is small, from-scratch and correctness-gated. Adds one hyperparameter `γ` |
| A `generate_until` stopping rule | Dream-7B on MBPP | pass@1 / NFE | **Yes, arithmetically.** 512 → 101.71 NFE at identical pass@1. SCMD's `Ly = 384` vs a p99 of 336 is a milder but same-signed ratio |
| Rainbow padding (7 cyclic pad symbols) | LoRA instruction-tuning of 7–8B | MATH/GSM8K accuracy | **Mechanism yes, magnitude no.** SCMD is in the `#blocks = 1` regime where the collapse is total. **Changes `scmd/tok`'s special-token set ⇒ changes `corpus_id` ⇒ P4-or-never** |
| Scalar planner head (DDPD) | 86–90M unconditional text8/OWT; ImageNet tokens | generative PPL | **Structurally yes, empirically untested.** Derived for *uniform* diffusion; the restricted "scalar planner over masked positions only" variant SCMD would want is **not measured by the paper**. Its undertrained arm (20k vs 750k iterations) is the one describing SCMD |
| Top-probability-margin ordering | 6M MDM on Sudoku; LLaDA-8B on text | accuracy; pass@1 | **Blocked by R9.** "The two most probable values" is ill-posed if the margin straddles the vocab/pointer boundary. Either define it within-head or fix R9's calibration first |
| Cosine sampling grid | ImageNet-64 (FID 70 → 17 at T=256), text transfer asserted from one appendix figure | FID | **Direction only, and weakly.** MD4 commits ~48 positions/step; SCMD commits 6–12, so the conflict mechanism is far weaker. Free to test (eval-sampler-only change) |
| ≥3 seeds per R4 arm | 4M–134M MDMs from scratch, 8 seeds (`wang2026blockwise`); transformer-base MT, 3 seeds (`huang2022datransformer`) | task accuracy; BLEU | **Yes, and this is the best-matched methodological evidence in the lane.** `wang2026blockwise` spans SCMD's exact parameter range with from-scratch training |
| Plausible-token corruption (uniform forward process) | BERT-Base from scratch, identical data/compute | GLUE | **Yes, and the answer is "don't".** +0.2 GLUE, inside noise. Do not spend a pilot arm |

**The systematic biases to hold in view.** (i) Almost every generation-quality number here is FID,
generative perplexity or BLEU — **partial-credit metrics**; verified pass@1 is pass/fail, and
`feng2025theoreticalmdm` (held) is the reason to expect sequence-level metrics to be harsher.
(ii) Every ≥7B result is an *instruction-tuned, block-decoded* checkpoint; SCMD has no instruction
tuning and **no block structure**, which is the bad end of the `kim2025rainbowpadding` and
`frkovic2026remasking` axes. (iii) Only five entries measure anything at ≤150M **from scratch**:
`wang2026blockwise`, `kim2026confidenceshortcut`, `benhamu2025ebsampler` §6.2, `he2023diffusionbert`
(D3PM arm) and `catruna2026induction`. (iv) Only `li2026granularity`, `gong2023diffuseq`,
`zheng2024rdm`, `ghazvininejad2019maskpredict` and `ye2024dinoiser` are **conditional** at all.
(v) **Nothing in the lane is trained on repeated data**, so C2's regime is unrepresented here
entirely — `levine2021pmimasking`'s data-scarcity plateau is the single closest thing and it is a
16GB corpus, not a 31.6M-token one seen 100 times.

---

## 6. Redundant vs load-bearing

**Load-bearing — removing any of these loses a finding nothing else carries (14):**

`shi2024md4` (schedule invariance + the cosine grid) · `jia2025stablemdm` (the variance
decomposition; the only source saying the matched AR arm pays one of three noise terms) ·
`shi2025reweighted` (the only interrogation of `1/t`) · `he2023diffusionbert` (the two-model timestep
ablation — the *only* opposite-signs result) · `clark2020electra` (the isolated corruption-type
answer, +0.2 GLUE, and the all-positions decomposition) · `levine2021pmimasking` (tokens-per-unit as
an independent variable; the data-scarcity plateau) · `lewis2020bart` (span-vs-token on an
encoder-decoder that generates, *and* the mechanism SCMD cannot use) · `tay2023ul2` (the only
mixture-composition sweep; the mode token) · `benhamu2025ebsampler` (joint dependence error; the 6–9
positions/step knee; the stopping rule) · `kim2025rainbowpadding` (R10 measured; SCMD's own
mitigation refuted) · `liu2025ddpd` (the scalar planner; Remark 3.2 as C3's formal limit) ·
`frkovic2026remasking` (flip-flops — C3's real constraint) · `cardei2026selfcond` (the only
masked-diffusion self-conditioning ablation) · `zheng2024rdm` (the reweighting-invariance licence
*and* the nearest published R4 analogue).

**Strongly supporting — carries a distinct mechanism or the best control (12):**
`austin2021d3pm` · `kingma2021vdm` · `nichol2021improvedddpm` · `dieleman2022cdcd` ·
`ye2024dinoiser` · `li2026granularity` · `joshi2020spanbert` · `kim2026confidenceshortcut` ·
`huang2026uncode` · `piskorz2026masks` · `catruna2026induction` · `wang2026blockwise`.

**Partly redundant, and each has one thing that is not (11):**

| key | overlaps | keep for |
|---|---|---|
| `ou2024radd` | `zheng2024timeagnostic` on time-agnosticism | Theorem 2 (absorbing ≡ any-order AR — the sharpest narrow challenge to C1) and the `E-NFEs` formula that voids two efficiency arguments for SCMD |
| `zheng2024timeagnostic` | `ou2024radd` | The **float32 Gumbel** defect — nothing else in the library carries it, and it is a live pass@k audit item |
| `lou2024sedd` | superseded on parameterisation by `sahoo2024mdlm`/`ou2024radd` (both held) | §4.2's Bayes-rule conditioning, which reframes the encoder as a §5.1 decision; and the "we did not systematically explore loss weightings" admission |
| `gong2023diffuseq` | `li2026granularity` on partial noising | The **anchoring hack** — the concrete cost of not having SCMD's encoder split |
| `ghazvininejad2019maskpredict` | `zheng2024rdm` on conditional parallel decoding | The **null hypothesis for `1/t`** (no time weighting at all) and the T=1→5 repetition curve |
| `chen2023analogbits` | `cardei2026selfcond` | The **from-scratch** recipe and the <25% cost ceiling (Cardei's is 2× forward passes, post-training only), plus the 400-vs-100-step warning |
| `sedykh2026stepsched` | `shi2024md4` on step placement | The *opposite* prescription (C-7) and the KL-between-checkpoints detector for R8 |
| `chao2025mdmprime` | — | The only diffusion-objective granularity measurement, and it opposes `p_tac`. **Its INDEX row currently misstates this** |
| `schiff2025guidance` | `nie2025smdm` (held) on CFG | The AR-vs-MDLM controllability *reversal* with 5-seed error bars, and the interior optimum in `γ` |
| `peng2025pathplanning` | `wang2025remdm`, `yu2026revise` (both held) | pass@1 as the reported metric, and the unified Table 1 that locates SCMD's sampler as a special case |
| `nie2026illada` | — | The counterweight on the `t` floor and the `1/t` weight; the only at-scale from-scratch recipe. Cite as **practice**, never evidence |

**Weakest entries (3), all defensible but worth knowing why they are in:**
`yao2026prediff` (every arm is AR-initialised, so its headline is not about SCMD; kept for the
14.1 → 2.0 scale trend and the R11 number) · `singh2023codefusion` (continuous embedding diffusion,
weak controls, the one provenance exception; kept because it is the only code-domain measurement of
the pass@k hazard) · `huang2022datransformer` (not a diffusion model at all; kept purely for the
3-seed σ and the beam-search caveat).

**Genuinely redundant: none.** Every entry carries at least one thing no other does.

---

## 7. The P4/P5 decision surface

Ordered by cost of getting it wrong. Each row states what P4 must decide, what the evidence says, and
what is genuinely undetermined.

### 7.1 Decide before the pilot runs, because they change `corpus_id`

**D-1. The `<pad>` tail.** Three sources converge that the fixed `Ly = 384` canvas with a passive
`<pad>` tail is §6's weakest line: `kim2025rainbowpadding` (0.9% vs 34.3% at `#blocks = 1`, SCMD's
regime), `huang2026uncode` (boundary-first commitment decides the tail *first*), `nie2026illada`
(variable-length generation is the deployed answer), plus `kim2025flexmdm` (held) as the from-scratch
alternative. **And SCMD's stated mitigation is refuted** — suppressing pad confidence "often causes
the model to overshoot the true response length, leading to failed termination and repetitive
outputs", which in Lean is `no goals to prove`, a verification failure. The cheapest remedy is 7
cyclic distinct pad symbols (random padding explicitly fails), costing 7 vocabulary entries and no
architecture change — **but it changes `scmd/tok`'s special-token set and therefore `corpus_id`.
P4-or-never.** *Undetermined: whether SCMD's schema already distinguishes an end-of-proof marker from
filler — a `scmd/tok` question the notes cannot answer from outside the repo, and the answer decides
how much of `kim2025rainbowpadding` applies.*

**D-2. One corpus measurement that prices three decisions at once, and it is unbudgeted.**
**Histogram Lean tactic token length over `corpus_v2` in ms16k.** One pass, no Lean toolchain. It
yields: (i) `raffel2020t5` Table 7's span-length check — span length 10 is **worse** than i.i.d.
token corruption on GLUE (82.85 vs 83.28) and SuperGLUE (70.44 vs 71.36) while 2–3 beat it, so if the
median tactic is ≥10 tokens, `p_tac`'s span half runs at the length T5 measured turning negative;
(ii) `s̄`, the **gradient-variance amplification factor** in Pythagoras Eq. (5); (iii) the
tokens-per-unit position on `levine2021pmimasking`'s Table 1 curve. **This is the single highest-value
pre-pilot measurement in the lane and it has been recommended twice without being scheduled.**

### 7.2 Decide at P4, in the commit that re-pins `[S9]`/`[S10].thresholds`

**D-3. `t` sampling — the cheapest win in the lane and the only one that is unambiguous.**
Nothing supports i.i.d. uniform. **Recommendation: adopt stratified `t` with `k = ⌈√n⌉ = 8`**
(`jia2025stablemdm` StraTS) or low-discrepancy `t_i = mod(u₀ + i/k, 1)` (`kingma2021vdm`); both are
unbiased, free, and one line. Two implementation notes the notes make explicit: the faithful `k` is
the **accumulation-wide** batch (64), not the micro-batch, so a single `u₀` must be threaded through
the accumulation loop; and `jia2025stablemdm` App. A.6.1 says **"We do not recommend combining EMA
with stratified sampling"** — which collides directly with §8.1's EMA 0.999. *That collision is
unresolved and is the one thing to check before adopting StraTS.*

**D-4. The `t` floor.** Currently 0.001, supported by nothing, opposed by four mechanisms and
defended by one 8B practice datapoint. **Recommendation: do not move it blind.** The pre-registered
instrument that decides it is **cross-attention mass into the encoder memory as a function of `t`**,
logged during the pilot — two independent papers (`ye2024dinoiser` O4, `piskorz2026masks` §4.2)
predict it is near-zero at low `t`. If it is, the floor should move and the fix is a reweighted
surrogate, which `zheng2024rdm` legitimises. *Genuinely undetermined: the value. `arriola2025block
diffusion` §5.2's learned clipping is the only principled procedure and it is untested at 47M.*

**D-5. Loss weighting.** `1/t` stays. **Do not treat "drop the `1/t`" as a free win** — the evidence
against it is FID on images and the evidence for it is practice at 8B. If it moves, it moves in a
pre-registered arm with `shi2025reweighted`'s monotonicity condition checked (a non-monotone
reweighting is **worse** than the ELBO: IDDPM 11.14 vs 6.84). **Pre-register one prohibition now, at
zero cost:** any reweighting toward positions the model already predicts confidently is
`kim2026confidenceshortcut`'s PAPL, measured at **0.026 on the hard tail**.

**D-6. `p_tac`.** The unit is supported; the constant is not; the direction is contested. **Nothing
in the library licenses `0.5`, and the citation §6 offers for it is contradicted by its own source
(W-1).** Three orderable options, cheapest first: (i) keep 0.5 and **state honestly in §6 that it is
unswept and that the span half buys convergence speed, not measured quality**; (ii) add UL2's
**granularity flag** — one input bit alongside the timestep telling the decoder which corruption
process produced the mask pattern, which is the cheapest actionable change in the whole lane;
(iii) make `p_tac` a function of `t` (`li2026granularity`) or of the token (`he2023diffusionbert`
spindle). *Genuinely undetermined and the field's outright gap: **span-vs-token corruption under a
diffusion objective has never been ablated, at any scale**, searched three times across two passes.*

**D-7. Self-conditioning.** Absent from the spec, worth 44.7–49.1% generative PPL in the only MDM
measurement, invisible to likelihood, <25% training cost from scratch. **Recommendation: measure it
in the pilot at `λ = 0.5`** (both papers agree that is the from-scratch setting), and budget for the
32-vs-64-step ablation to be **re-run rather than carried over** if it is adopted
(`chen2023analogbits`: 400 steps worse than 100). *Undetermined: nothing is measured below 128 steps
and SCMD samples at 32/64 — a 2–4× extrapolation, favourable in direction (the gain grows as steps
fall from 1000 to 128) and unverified.*

**D-8. Keep the timestep embedding.** Settled by this lane. **Pre-register the prohibition:** any
future "the time input is provably redundant, drop it" simplification is prohibited for the
pretraining run, because both time-agnostic results describe converged and/or pretrained models and
SCMD is neither.

### 7.3 Decide at P5 / sampler-side (retraining-free, so they can wait)

**D-9. The step budget and the ranking rule.** 64 steps = 6 positions/step is inside
`benhamu2025ebsampler`'s good range; **32 steps = 12 is past it**, so §9's 32-vs-64 ablation partly
measures joint dependence error rather than the model. Options: adopt EB-Sampler's entropy bound
(adaptive `k`, no extra per-step cost, one new hyperparameter `γ`); or accept the confound and say so.
`zheng2024rdm`'s ladder is the corroboration — the routing rule was worth 5.6 BLEU where extra steps
beyond 10 were worth 0.6. **If compute is tight, spend it on the ranking rule, not on more steps.**

**D-10. Add a semi-autoregressive arm to §9's decoding-order ablation.** `huang2026uncode`: −18.8
points on sequential reasoning, +21.6 on planning, same weights. **A Lean proof is both.** SCMD's
spec has no semi-AR arm and the pilot is where it is affordable.

**D-11. The scalar planner head (`liu2025ddpd`).** The structural answer to "R9 blocks R5": one extra
output channel whose target is a well-posed binary question, comparable across positions however
heterogeneous the label space. Its undertrained arm (20k iterations matching a denoiser-only model at
750k) is the one describing SCMD's pilot. *Undetermined: the restricted variant SCMD would want —
a planner over masked positions only, no change to the forward process — is **not** what the paper
measures.*

**D-12. Two pilot instruments, both one line, both pre-registerable now.** (i) Cross-attention mass
into the encoder memory as a function of `t` (decides D-4). (ii) The vocab-vs-pointer split of
committed canvas positions as a function of step index — `huang2026uncode` predicts every delimiter
commits before any pointer, which is R9-blocks-R5 made measurable.

**D-13. A C3 instrument that does not exist.** The fraction of verifier-flagged positions whose
re-decoded token **differs** from the original. The field's answer is 5–25%
(`frkovic2026remasking`). **If that fraction is small, C3 is not demonstrated no matter what pass@1
does**, and the fixes are training-time (`wang2025remdm`, `yu2026revise`, `zhang2026reflective`, all
held) rather than sampler-side.

**D-14. A float32 Gumbel audit before any pass@k for k > 1.** One-line fix
(`torch.rand(..., dtype=torch.float64)`), free at SCMD's logit size, and without it every `k > 1`
number is measured at an unintended lower temperature — the wrong direction for pass@k.

### 7.4 R4's experimental design, from this lane

**D-15. Budget ≥3 seeds per arm.** `huang2022datransformer`: σ ≈ 0.05–0.25 BLEU against arm-to-arm
differences of 0.32–1.58 — signal-to-seed-noise of **2–6×**, not 50×. `wang2026blockwise`: at 4M–134M
from scratch, "some succeed while others stagnate" on identical data and hyperparameters.
`jia2025stablemdm`: the MDM arm pays three variance terms and the AR arm pays one. **A
one-seed-per-arm R4 is not a decisive experiment.**

**D-16. Pre-register pass@{1,3,5} on both arms.** `singh2023codefusion`: a 6.3-point swing from `k`
alone on code at 75M. **This is not an argument for moving the gate** — pass@1 is the deployment
metric and moving a threshold after seeing the data is what WR-20 refuses — but the shape should be
measured rather than inferred.

**D-17. Never gate R4 on validation NELBO.** Three independent instances in this lane of a
generation gain invisible to likelihood (`cardei2026selfcond` 45% vs 0.63 PPL; `shi2025reweighted`;
`yao2026prediff`'s 14.1 → 2.0 scale trend making 47M the worst size for a likelihood comparison).

**D-18. State which side of the distillation line R4 is on.** `zhou2020understanding` Fig. 4: the
raw-target penalty falls **8.88 → 1.35 BLEU** with refinement passes and SCMD runs 32–64, so SCMD is
at the good end — **but the penalty is never zero and 32–64 is off the end of the measured range.**
`huang2022datransformer` adds that no-KD parity is bought with a **sequential beam search** SCMD does
not have (0.32 → 1.58 greedy). **§9 should say explicitly that the diffusion arm trains on raw
targets by choice**, or a reader who knows this literature reads R4's arm as handicapped rather than
as deliberately deployment-faithful. *One cheap pre-pilot measurement settles whether any of this
matters:* `zhou2020understanding`'s `C(d)` corpus-complexity metric is computable over `corpus_v2`
with an aligner and no Lean toolchain. If SCMD's `(TARGET, BASE) → proof` distribution has low
complexity — plausible, since `BASE` is sufficient by construction and slot names are randomised —
the mechanism KD exists to fix is already weak for SCMD, **and that is an argument for C1 measurable
before the pilot runs.**

---

## 8. Standing negatives — record, do not re-search

Four questions were searched directly across three passes and answered "nobody has measured this".
The pass-3 staging file recommends recording the fourth in `INDEX.md`'s matrix as a standing
negative; **this review endorses that for all four.**

1. **Confidence calibration across a mixed/partitioned softmax, or decoding order with a
   copy/pointer mechanism.** Four failed searches across three passes. `liu2025ddpd` and
   `huang2026uncode` are the flanks; `zheng2024rdm` proves only that the time weighting cannot be the
   cause.
2. **Span-vs-token corruption under a diffusion objective.** Three failed searches across two passes.
3. **Sequence-level KD's effect on code or formal-language targets for a non-autoregressive or
   diffusion model.** Every KD-for-NAT measurement is machine translation.
4. **A large, never-corrupted, permutation-invariant cross-attention conditioning memory read by a
   decoder whose canvas is mostly `MASK`.** Narrowed by `piskorz2026masks` and
   `catruna2026induction` (both measure masks-as-distractors *within* one sequence, not across a
   cross-attention boundary), not closed.

**And a fifth this review adds:** nothing in the lane trains on **repeated data**. C2's regime —
31.6M tokens seen 100 times — is unrepresented, and `levine2021pmimasking`'s data-scarcity plateau is
the closest analogue at a 16GB corpus.

---

## 9. What this review did and did not touch

- **Edited: nothing.** No note required a correction; all 442 fragments reproduce.
- **Did not edit** (per the brief, parent merging concurrently): `references/scmd.bib`,
  `references/INDEX.md`, `CLAUDE.md`, `whitepaper.md`, anything under `tests/`.
- **Did not edit** `references/notes/leang2026pythagoras.md` — outside this lane, and its existing
  quotes are accurate; it simply does not carry Appendix C.3.
- **Scratch:** `$CLAUDE_JOB_DIR/tmp/g3review/` (`check.py`, `keys.map`).

**Three handoffs out of this review:**

1. **W-1 → whoever owns §6.** The `p_tac` stability attribution is contradicted by its own source;
   `p_tac = 0.5` has no external provenance; and Pythagoras Appendix C.3 (`Var ∝ ℓ̄² s̄ L(1−t)/t`)
   belongs in `references/notes/leang2026pythagoras.md` and in R8.
2. **INDEX/CLAUDE.md row correction → the merging parent.** `chao2025mdmprime`'s `substantiates`
   column states the opposite of its note (§4.3). `piskorz2026masks`' "traced to" should be
   "attributed to" — the source says "We hypothesise".
3. **The `raffel2020t5` §3.3.3/§3.3.4 addendum is still unpasted**, carried by both the second- and
   third-pass staging files. Its Table 7 span-length sweep is the evidential half of D-2 and this
   review's fourth mention of it.
