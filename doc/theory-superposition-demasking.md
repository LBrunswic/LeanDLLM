# Multi-step demasking under mode superposition — the theory

**2026-08-22 · theory and analysis, not evidence.** Nothing here satisfies a
`required_measurement`, moves a threshold, or edits an `[m]` figure. Every external claim carries
a bib key with a verbatim quote in `references/notes/`; every repo constant carries its artifact
path. The predictions register (§6) is written and committed **before** the family-E verdicts
exist — the project's pre-registration discipline, applied to theory. The maintainer's statement
of the mechanism is `doc/ceiling-review-2026-08.md` §1.6; this document is its formal treatment.
Companion instrument: `tools/measure/entropy_probe.py` (§7).

Notation: backtick ASCII math throughout, per house style. `μ` is a probability distribution,
`H(·)` Shannon entropy in nats, `1(·)` the indicator, `E[·]` expectation.

---

## 1 · Setup, and the superposition lemma

Fix a conditioning context `cond = (TARGET, BASE)` and let `μ = μ(· | cond)` be the clean data
distribution over proof canvases `y ∈ V^L` (`L = Ly = 384`, `<pad>`-tailed — every position,
tail included, is data; `scmd/model/noise.py`: "THE WHOLE Ly BLOCK IS CORRUPTED"). Write its
support as modes `{y^1, …, y^m}` with weights `w_1, …, w_m` — for SCMD the modes are the
acceptable proofs the training distribution puts mass on, and they are **verifier-equivalent**:
any single mode decodes to a passing proof, so multi-modality can hurt only through *decoding*,
never through the correctness of a mode (`zhou2020understanding`'s note makes the same point for
NMT references).

The forward process masks each position independently (absorbing state); the reverse model reads a
partially unmasked canvas `s` with observed set `S ⊆ [L]` and emits, per masked position `p`, a
distribution over tokens.

**Lemma 1 (the Bayes-optimal denoiser is the conditional marginal).** The MDLM objective is
cross-entropy at masked positions (`scmd/model/objective.py`: the loss is a gather over masked
positions; the `1/t` weight and the masking rate cancel exactly — the docstring's identity
`E_t E_q [(1/t)·Σ_{i masked} c_i] = Σ_i c_i`, which is `sahoo2024mdlm`'s reduction). For any
context `s`, `E[−log q(y_p)]` over `y ~ μ(· | y_S = s_S)` is minimized uniquely by
`q(x) = μ(y_p = x | y_S = s_S)`. Hence a perfectly trained denoiser outputs the **conditional
marginal of the clean data**:

    p*(x at p | s) = μ(y_p = x | y_S = s_S) = Σ_j w_j|s · 1(y^j_p = x)

where `w_j|s ∝ w_j · 1(y^j_S = s_S)` is the mode posterior. The maintainer's
`P(t_p = x | cond) = E_{y~μ} 1(x = y_p)` is the `S = ∅` case. *Proof:* Gibbs' inequality,
per position. ∎ (This one-line lemma is stated nowhere in the reference library — `sahoo2024mdlm`
gives the NELBO and the MLM-mixture form only — so it is proved here rather than cited.)

**Corollary (superposition form).** The model's confidence at `p` is the posterior mass of the
modes agreeing at `p`: `conf_p = max_x Σ_j w_j|s · 1(y^j_p = x)`. Call `p` an **agreement
position** (given `s`) if all surviving modes share `y^j_p` (then `conf_p = 1` under perfect
training), and a **discriminating position** if they do not (then `conf_p ≤ 1 − min_j w_j|s`,
and with `m` surviving equiprobable modes pairwise distinct at `p`, `conf_p = 1/m`). Flat
marginals are not model failure; **they are the mode structure showing through** — the single
premise everything below elaborates.

---

## 2 · One step: when is a parallel commit safe?

At one reverse step the sampler commits a set `T` of positions simultaneously, each token drawn
(or argmaxed) **independently** from its own marginal — the product-of-marginals law
`q(x_T | s) = Π_{p∈T} p*(x_p | s)` (`benhamu2025ebsampler` §3.2 names this Top-k sampling;
`dang2026automatadiffusion` calls it the "fully-factorized mean-field distribution").

**Definition.** A commit `x_T` is **coherent** if `μ(y_T = x_T | s) > 0` — some mode contains it.
An incoherent commit is a *frankenproof*: locally plausible tokens from incompatible modes
(the "multi-modality problem", Gu et al. 2018; measured for CMLMs by
`ghazvininejad2019maskpredict`).

**Theorem 2.1 (union bound — the safe regime).** If the committed token at each `p ∈ T` carries
marginal mass `≥ 1 − ε_p`, then

    μ(y_T = x_T | s) ≥ 1 − Σ_{p∈T} ε_p .

In particular the commit is coherent whenever `Σ ε_p < 1`. *Proof:* Bonferroni. ∎
The worked example is the maintainer's: two positions at 90%/90% give joint error `≤ 0.2` —
committing both in one step is safe. `wu2025fastdllm`'s Theorem 1 is this bound sharpened to an
argmax-equivalence with a tight constant: under uniform `ε_p < ε`, greedy parallel equals greedy
sequential **if** `(n+1)ε ≤ 1` — and the constant is tight: for `ε > 1/(n+1)` counterexamples
exist, though a given instance (e.g. a literal product distribution) may still decode identically
— with `D_TV < ((3n−1)/2)ε` (verbatim statement and Bonferroni proof
now quoted in `references/notes/wu2025fastdllm.md`). Their operational rule — sort confidences,
commit the largest `n` with `(n+1)(1 − c_(n)) < f` — is the practical form of this theorem.

**Proposition 2.2 (the mixture lower bound — the unsafe regime).** Let `T` contain `k_d`
positions at which the `m` surviving modes are pairwise distinct ("fully discriminating"), the
rest agreement positions. Sampling all of `T` independently at temperature 1 is coherent with
probability

    P(coherent) = Σ_j (w_j|s)^{k_d}    ; equiprobable modes:  m^(1 − k_d) .

*Proof:* coherence requires every discriminating draw to land in the same mode; draws are
independent with per-position mode-hit probability `w_j`. Agreement positions never disagree. ∎
The maintainer's arithmetic: `m = 2, k_d = 6` gives `2^-5 = 1/32` per draw; `m = 4` gives
`4^-5 ≈ 10^-3` per glob, and globs compound multiplicatively across steps — pass@128 does not
reach it. **No reference states this bound** — `wu2025fastdllm`'s theorem is its dual (a
sufficient condition on marginal confidence), `feng2025theoreticalmdm`'s Theorem 4.4 its
asymptotic worst case (SER stays `> 1/2` unless steps grow with `L`; the mechanism, per its own
note, is "two positions whose joint distribution is not the product of their marginals, decoded
in the same parallel step" — and the bound survives remasking).

**The bridge (why Theorem 2.1 and Proposition 2.2 do not contradict).** Theorem 2.1's `ε` is a
*marginal* confidence. Under superposition the marginals are **correct** and flat at
discriminating positions: `m = 2` equiprobable modes give `ε ≈ 0.5` there, so `(n+1)ε ≤ 1` admits
only `n = 1` — the theorem is vacuous exactly where the mode is decided. High confidence
certifies safe parallelism; the superposition regime is defined by its absence. The two results
partition the canvas: **agreement positions may be globbed nearly for free; discriminating
positions must be spent one at a time.**

**Proposition 2.3 (greedy is worse than sampling in the mixture regime).** Greedy parallel commit
(temperature 0) selects the per-position plurality token, and the plurality tuple can carry zero
mass. Example, two positions, three modes: `(a,b1)` w=0.26, `(a,b2)` w=0.26, `(c,b3)` w=0.48.
Marginals: at `p`, `a` has 0.52 (argmax); at `q`, `b3` has 0.48 (argmax); the greedy commit
`(a,b3)` has `μ = 0` — and being deterministic, it fails at **every** draw: pass@k `= 0` for all
`k`. Sampling the same glob at T=1 is coherent with probability
`0.52·0.26 + 0.52·0.26 + 0.48² ≈ 0.50` — the product-of-marginals mass of the three coherent
pairs. (Note `Σ w_j² ≈ 0.37` is only Proposition 2.2's LOWER bound here, because its
pairwise-distinctness hypothesis fails — modes 1 and 2 agree at `p`; in general
`P(coherent) ≥ Σ_g W_g^{k_d}` over classes of modes with identical `T`-restriction, with equality
under pairwise distinctness. The greedy-vs-sampled contrast, 0 vs ≈ 0.50, is thereby stronger.)
(With two positions at least three modes are needed for this; the two-mode case with `w_1 ≠ 1/2`
always leaves the plurality pair coherent — at an exact tie, inconsistent per-position
tie-breaking can splice.) This is why the screen's `B_anchor_topk1` is an anchor and not a
candidate, and one reason pass@k needs temperature at all.

**Theorem 2.4 (separating model error from mode ambiguity).** Let the trained logits be
`ℓ̂ = ℓ* + η` with `‖η‖∞ ≤ δ/2` (additive logit error; equivalently multiplicative/log-additive
on probabilities: `p̂(x)/p*(x) ∈ [e^-δ, e^δ]`). Then (a) greedy per-position argmax is preserved
wherever the clean logit gap exceeds `δ`; (b) effective confidences degrade by at most
`ε̂_p ≤ 1 − e^-δ·(1 − ε_p) ≈ ε_p + δ(1 − ε_p)`, so Theorem 2.1's condition becomes
`Σ (ε_p + δ) < 1` — one factor of `e^-δ` suffices even when the perturbed argmax flips, since the
committed and clean-argmax tokens share the clean normalizer:
`p*(x̂) = p*(x*)·e^{−(ℓ*_{x*}−ℓ*_{x̂})} ≥ e^-δ (1 − ε_p)` (a bound the adversarial review pass
first attacked with a `2δ` claim and whose skeptic then refuted the attack). The two failure
sources therefore **separate**: `δ` is a property of training
and precision; `ε*` is a property of `μ`. Which dominates is measurable — and measured: [m]
`ceiling_v1/invariance-s29.json` (2026-08-22) puts the numerical component of `δ` near zero
(fp32 argmax agreement 1.0 over 200 slot permutations; bf16 0.99848, flips confined to
near-tied logits — which are, by the Corollary, the discriminating positions), while the
per-target pass@k profile is bimodal 0–1 (`doc/pass1-successes.md` Stage B: solved targets solve
on 14–16 of 16 draws, unsolved on 0 of 16) — the signature of `ε*` dominating, since a
`δ`-driven error model predicts smooth per-target rates, not a step function.

---

## 3 · Multiple steps: schedules, collapse, and information order

**Proposition 3.1 (sequential exactness).** Commit one position per step, sampled at temperature
1 from the exact conditionals, the next position chosen by ANY rule that depends only on the
revealed state (fixed left-to-right, confidence order, entropy order, randomized — all allowed).
The decoded law is exactly `μ(· | cond)`. *Proof:* induction on the mask count; at each step the
chain rule composes `μ(y_p | s) · μ(rest | s ∪ {y_p})`. ∎
Consequences: (i) at quota 1 and T=1, **order is irrelevant to correctness** — order matters only
through robustness to model error, through temperature, and through what it does to the
*intermediate* states; (ii) every decoding error of the shipped sampler is attributable to
(a) within-step factorization (§2), (b) temperature/truncation tilts, (c) `δ`. At `T ≠ 1` order
DOES change the law (early commits are tempered first — `olausson2026twotemperatures`'s
`T_token`/`T_pos` separation is this observation made operational).

**Theorem 3.2 (the schedule's error is a sum of total correlations).** Let a schedule commit
globs `T_1, T_2, …` (possibly adaptively chosen from the state), each glob sampled from the
product of marginals at temperature 1 under a perfect model. Let `q` be the decoded law. Then

    KL(μ ‖ q) = Σ_t E_{s_t ~ μ} [ TC(y_{T_t} | s_t) ] ,
    TC(y_T | s)  =  Σ_{p∈T} H(y_p | s)  −  H(y_T | s)   ≥ 0 ,

the conditional total correlation (multi-information) of the glob. *Proof:* by the chain rule
over globs, `log μ(y) − log q(y) = Σ_t [log μ(y_{T_t}|s_t) − Σ_{p∈T_t} log μ(y_p|s_t)]`; take
`E_μ` and recognize each term. ∎
A schedule is exactly correct iff every glob it ever commits is **conditionally independent given
its context**. This single object unifies the mitigation family: `C1_quota_over_eligible` and the
E arms shrink globs (reducing each `TC` term), `wu2025fastdllm`'s confidence rule and
`benhamu2025ebsampler`'s entropy budget (`γ`-bounded summed entropy of the committed set — their
§4: MDM predictions confident about several tokens at once "are predicted to have low dependence
in the data distribution") upper-bound each term via `TC(y_T|s) ≤ Σ_{p∈T} H(y_p|s) −
max_p H(y_p|s) ≤ (|T|−1)·max H`; and the maintainer's sequential prefix drives the early terms —
where the mode posterior is widest and `TC` is largest — to zero.

**Mode-posterior dynamics (collapse and propagation).** Committing `x` at `p` updates
`w_j|s → w_j|s · 1(y^j_p = x) / Z` — a Bayesian filter over modes; the posterior `(w_j|s_t)_j`
is a martingale and collapses toward a vertex as discriminating positions are revealed.
Committing an **agreement** token changes nothing (`Z = 1`); committing a **discriminating**
token prunes modes and sharpens every downstream marginal at once — "high confidence propagates
one step to the next" is this filter. The propagation is sign-agnostic: an *incoherent* commit
also conditions the model, on a context off `supp(μ)` — `kim2025rainbowpadding`'s backward
`<eos>` cascade is a measured instance of a wrong commitment propagating (their §4: once a tail
position is sampled `<eos>`, "earlier positions are also biased toward the same outcome"), and
SCMD's own pad-leak absorption (GAP-M3-005; `scmd/model/sample.py`'s 31× length figure) is the
same mechanism in this codebase.

**Theorem 3.3 (entropy IS mode information — the ordering rule).** For a mixture of
deterministic modes, `y = y^M` with `M ~ (w_j|s)`:

    I(M ; y_p | s) = H(y_p | s) − H(y_p | M, s) = H(y_p | s) ,

since `y_p` is a function of `M`. A position's marginal **entropy equals its information about
the mode**. Committing single positions in **max-entropy-first** order therefore maximizes the
expected one-step collapse of `H(M | s)` (greedy information gain — the standard heuristic, not
provably globally optimal, stated as such); **confidence order is approximately the minimizer**
(argmax-confidence tracks argmin-entropy up to multi-way ties). This is the formal content of the
ceiling review's corollary: a confidence-ordered prefix (E1/E2) spends its serial budget on
agreement tokens, which carry zero mode information; a positional prefix (E3/E4) spends it at the
proof's head, where Lean proofs diverge (`simp` vs `rw` vs `exact`) — a cheap proxy for
max-entropy-first. The clean-room strategy this theorem licenses — serialize the high-entropy
positions, glob the low-entropy ones under an entropy budget — is exactly
`benhamu2025ebsampler`'s rule plus an ordering, and it **also** answers the diversity concern:
`olausson2026twotemperatures` reports (second-hand, flagged unverified in its note) that
deferring high-entropy branch positions until context has hardened "collaps[es] the entropy that
would otherwise enable qualitatively diverse samples" — branching EARLY, by sampling at a
high-entropy position while the mode posterior is still wide, is what preserves pass@k diversity.
The two literatures' entropy prescriptions have opposite signs only because they answer different
questions: *glob* the low-entropy set (safety), *serialize and sample* the high-entropy set early
(mode selection and diversity).

**Temperature, in this algebra.** `T < 1` tilts every marginal toward its plurality: per-glob
incoherence risk falls (each `ε_p` shrinks), but minority modes are suppressed — at `T → 0` the
decoder is deterministic and Proposition 2.3's failure mode becomes permanent. Under superposition
the right temperature is a *mode-selection* temperature at discriminating positions and could be
near-zero at agreement positions; a single global `T` trades the two off, which is why the
temperature arms (`ceiling_v1/temp09`, `temp11`) are predicted to move pass@1 and pass@32 in
opposite directions only if glob incoherence is not already binding (§6, P-6).

---

## 4 · Estimators, intervals, and tests

The statistical vocabulary of this repo is McNemar + binomial + power (`card2020power`), Wilson
intervals, and a documented distrust of Chao1 (`doc/pass256-audit.md` §0.2: "Read the growth
curve, not one Chao1"). χ²-family tests have **no house precedent**, so their null models are
spelled out here; and `card2020power`'s warning binds everywhere below — targets cluster by
mathlib file, so nothing is i.i.d. across targets and per-target blocking (or a block bootstrap)
replaces raw degrees-of-freedom counting.

**4.1 Sampler self-consistency χ² (machinery test, not a model test).** Within one step the
sampler draws positions independently *by construction* — but only the FIRST glob shares a
context across draws (trajectories diverge after the first commit at T > 0, and a mixture of
products over different contexts is not a product; the review's catch). So the test is scoped to
the first glob: across per-draw-seeded repeats, its empirical joint must match the product of
empirical marginals up to multinomial noise. Null: independence with per-cell probabilities =
product of empirical marginals; statistic: G-test over the observed support of first-glob token
pairs, per target, combined across targets by permutation. Data source:
`ceiling_v1/entropy-*.jsonl` (the probe persists `ids` + `resolved_at`, so the first glob's
members and tokens are recoverable). A rejection indicts the harness (seeding, caching), not the
model — the gold-control's analogue for the sampler.

**4.2 The two-arm mode test (the real TC estimator).** The true joint at a glob is not
observable from parallel draws (they are product-distributed by construction); it IS approached
by the sequential arms. So the estimator of `TC` at the proof head is a **two-sample comparison
between arms at matched targets and seeds**: the empirical distribution over decoded heads (first
`j` content tokens) under a sequential-prefix arm (E) versus under the parallel baseline/C1.
Null: identical head distributions (TC ≈ 0; globbing was safe). The head is defined over the
RENDERED-TEXT prefix (screen JSONLs persist `source`, not `ids` — and a pointer-emitted premise
name renders identically to a text-spelled one, a known coarsening this test inherits and
states). Statistic: G-test on the two-way table {arm × head-pattern} per target, combined by a
per-target permutation test (not raw Holm-over-G — targets cluster by file); effect size = the
plug-in Jensen-Shannon divergence between arms' head distributions. Data:
`ceiling_v1/{e1,e2,e3,e4}-{main,pilot}` candidate JSONLs (64 per-draw-seeded draws each) against
the first 64 draws of the C1 campaigns.
The *integrated* form of the same test is the verified pass@k delta itself — Theorem 3.2 prices
exactly what the arms change.

**4.3 Calibration of committed confidence — NAMED, NOT YET FED BY ANY QUEUED ARTIFACT.**
`Sampled.confidence_at` exists only under `trace=True`; no persisting driver passes it
(`screen_one` samples untraced), and the entropy probe records eligible-set entropies, not
per-commit confidences. The estimator therefore waits on a small extension (persist
`confidence_at` in the probe's rows — one field, same inertness argument) and is specified here
so that extension has a target. Under Lemma 1 plus perfect sampling, the committed-token
confidence is the probability the token belongs to the realized mode. Direct calibration against
`μ` is unobservable, so two proxies, each with its bias stated: (a) **self-consistency**: across per-draw-seeded repeats,
the empirical frequency of the modal token at (target, position, step-context) versus the model's
stated marginal — binned reliability + G-test; biased toward agreement (same model both sides),
so it detects only sampling-path defects and temperature accounting; (b) **gold-anchored**, on
single-mode targets only (operationally: targets whose 64 draws are near-unanimous — the bimodal
profile makes these identifiable): committed confidence vs match-to-gold frequency, binned χ²
with block bootstrap over targets. Deviation here estimates training error `δ` at the token
level, complementing the [m] invariance bound.

**4.4 Mode-count estimators `m̂`.** Three routes, none authoritative alone: (a) the coherence
fit — regress log-coherence on gold-length-quintile `k̂_d` under `m^(1−k_d)`, with coherence
proxied by *splice-free and render-clean* on the Lean-free screen rows
(`render_error == "" ∧ ¬live_after_first_pad`; the screen carries no parse signal — its `errors`
are `[]` by design) and by *non-parse-failing `status`* on campaign verdict rows. Identification
caveat: the slope estimates `log m` only under single-glob decoding, equiprobable modes and fully
discriminating positions — outside that it bounds `|log m|` from below and is read as a trend,
not a constant; (b)
saturation curves (ever-solved vs k) — the house-distrusted Chao1 corridor; (c) the direct
corpus measurement named by `zhou2020understanding`'s note: conditional entropy of the proof
given (TARGET, BASE) over corpus_v2 under an external aligner — "computable … with no Lean
toolchain", unbuilt, and the highest-leverage missing measurement for this whole theory, since
every quantitative prediction is conditional on `m`.

**4.5 Intervals.** Wilson for per-stratum pass@k (house standard); paired per-target bootstrap
for arm deltas; `jia2025stablemdm`'s three-way variance decomposition (masking pattern / rate /
data) is the variance calculus for any NELBO-side estimator.

---

## 5 · Entropy across the trajectory: the error marker

Define, along a trajectory: `H̄_t = mean_{p masked at t} H(p*(· | s_t))` (masked-marginal mean
entropy; the eligible-set restriction is the measurable variant) and the latent
`H(M | s_t)` (mode-posterior entropy). By Theorem 3.3 the per-position entropies are exactly the
mode information still unresolved, so `H̄` is the observable shadow of `H(M | ·)`.

**Proposition 5.1.** Under **sequential (quota-1) decoding at temperature 1** — or glob commits
sampled from the true conditional JOINT — `H(M | s_t)` is a supermartingale:
`E[H(M | s_{t+1}) | s_t] ≤ H(M | s_t)` (conditioning reduces entropy), with equality iff the
committed positions are pure agreement; and the observable masked-entropy **sum**
`S_t = Σ_{p masked} H(y_p | s_t)` is non-increasing in expectation. ∎
**The restriction is load-bearing** (found by this document's adversarial review, with a verified
counterexample): under PRODUCT-of-marginals globs, even conditioned on coherence, the glob law is
tilted away from `μ(y_T | s)` and the inequality can reverse — three mode groups with weights
(0.45, 0.1-over-64-modes, 0.45) give prior `H(M) = 1.365` and coherence-conditioned posterior
mean `1.578`. For the shipped multi-token sampler the supermartingale property is therefore an
EMPIRICAL prediction (fed to the marker below), a theorem only for the sequential prefix.

**The marker (empirical prediction, not a theorem) — stated on the SUM, not the mean.** The
adversarial review caught the selection effect that makes the MEAN the wrong observable: a
confidence-ordered coherent decode removes the lowest-entropy masked positions first, so the mean
of the remainder rises mechanically on perfectly healthy draws (masked entropies `{0, 0.69}`:
commit the 0 and the mean jumps 0.345 → 0.69). The sum `S_t = Σ_{p masked} H(y_p | s_t)` has no
such artifact — removing a position can only remove its own non-negative term, so under coherent
decoding `S_t` decreases both by removal and by mode collapse, while an incoherent commit
conditions the model on a context outside `supp(μ)`, where Lemma 1 constrains nothing and the
prediction — from the mechanism, from `ghazvininejad2019maskpredict`'s repetition pathology and
`kim2025rainbowpadding`'s cascade — is that surviving positions' marginals *flatten or lurch*:
**a positive increment in `S_t`, or a rise in the surviving positions' summed entropy beyond the
committed term's removal, marks a decoding error at or just before that step.** Failed draws'
spike index should correlate with the structural failure position (`live_after_first_pad`, splice
location). `S_t` is derivable from the probe's stored fields
(`mean_ent_masked · n_masked(t)`, with `n_masked(t)` reconstructed from `resolved_at`). This is
falsifiable per draw and is the entropy probe's primary join (§7). If it survives, it licenses
the next sampler generation — entropy-aware deferral (refuse commits that would raise the
surviving sum), an E-family member deliberately NOT built until the marker is measured.

---

## 6 · Predictions register — dated 2026-08-22, before the family-E verdicts exist

Each row names the artifact that will decide it; none of those artifacts exists at this
document's commit time (the E arms are queued behind the held-out ladder; phase-1b behind
phase 1). Effects are read on the complement-147 stratum (`doc/ceiling-review-2026-08.md` §0; note
`doc/gold-control-ceiling.md`'s strictly informative core is the 130 rows after also removing the
17 unwinnable — the 147 contains them, and they depress every arm equally), per-target-paired
where possible.

| id | prediction (if the superposition mechanism binds) | deciding artifact |
|---|---|---|
| P-1 | Dose-response: complement pass@32 orders C1 < E1 ≤ E2 (more serialization → more coherent modes) | `ceiling_v1/{e1,e2}-{main,pilot}/verdicts.jsonl` vs first-64-draw C1 subsets |
| P-2 | Order matters as Theorem 3.3 says: E3 ≥ E1 and E4 ≥ E2 on complement pass@32; strict if head positions are discriminating | `ceiling_v1/{e3,e4}-*/verdicts.jsonl` |
| P-3 | The E gain concentrates in gold-length quintiles 3–5 (larger `k_d`), near-zero in quintile 1 | strata + anatomy join over the same verdicts |
| P-4 | Structural health improves monotonically with prefix frac: splice_frac and dead_frac fall E2 < E1 < C1 at matched T | `ceiling_v1/*/screen-scmd-*.jsonl` summaries |
| P-5 | The entropy marker, on the masked-entropy SUM `S_t` (§5): verified ⇒ `S_t` non-increasing beyond noise; failed parse/splice draws show a positive surviving-sum increment within 2 steps of the failure position. Join validity is a precondition, not an assumption: a probe row joins a verdict only where `sha256(probe ids) = screen ids_sha` (trajectory identity requires matching chunk geometry — the probe jobs pin the campaign's chunk), the match rate is reported, and unmatched rows score nothing | `ceiling_v1/entropy-{s29,s17}.jsonl` joined to campaign verdicts via `ids_sha` |
| P-6 | Temperature: T = 0.9/1.1 lowers pass@1 on both strata; complement pass@32 *rises* only if P-1 shows serialization gains (i.e. glob incoherence binds); otherwise flat-to-down | `ceiling_v1/temp{09,11}/verdicts.jsonl` |
| P-7 | Glob accounting: baseline max_glob ≈ live length (one-glob decoding); the E arms carried by the probe (E2, E4) show first-glob = 1 for ≥ prefix-frac of content — glob claims read from `entropy-*.jsonl` (the probe persists `resolved_at`; `glob_sizes` is the new diagnostics function), which the AFP summaries cannot express; AFP_live rising with frac reads from `afp-s29-*.json` | `ceiling_v1/entropy-*.jsonl` (globs) · `ceiling_v1/afp-s29-*.json` (AFP_live only) |
| P-8 | Failure of the mechanism looks like: all E arms ≈ C1 within noise on P-1/P-2 AND no P-5 signature — then the ceiling reverts to data/objective (`doc/ceiling-review-2026-08.md` §1.3) and the schedule family is closed | the same artifacts, read against their own controls |

Power honesty: at 64 draws × 147 targets, single-arm pass@32 deltas below ~3–4 pp are inside
noise; the register is therefore scored on the *joint* pattern (dose-response monotonicity across
four arms + P-4's per-draw structural counts + P-5's per-draw marker), not on any single
pairwise comparison.

---

## 7 · Instruments: what exists, what this adds, what is out of scope

**Exists.** `resolved_at` on every draw (the trajectory is reconstructible from `y` +
`resolved_at` alone — `scmd/model/sample.py`'s absorbing-process identity); `confidence_at` and
`StepRecord` under `trace=True` (per-step taken/eligible/quota/mean_conf, non-perturbing by
construction); AFP/τ (`scmd/eval/diagnostics.py` — with the reading rule that τ-a near 0 cannot
distinguish shuffled order from no order); the per-draw-seeded campaign format (exact matched
subsets across arms).

**Added with this document.** `glob_sizes`/`max_glob` in `scmd/eval/diagnostics.py` — `k` in
`m^(1−k_d)` is the glob size, and neither AFP (divides by distinct steps) nor τ can express it;
`tools/measure/entropy_probe.py` — an **inert** `DenoisePolicy` (returns `obs.rank` unchanged,
which the policy seam's contract defines as the shipped sampler) that records per-step eligible-
set entropies, the committed-budget entropy sum (`benhamu2025ebsampler`'s quantity), and glob
sizes, with a same-seed policy-free control asserting bitwise-identical `y`/`resolved_at` before
any figure is read. Queued as phase-1c (`plan/queue/2026-08-22-node1-ceiling-phase1c.toml`)
behind phase-1b.

**Named, not built.** The `m̂` corpus instrument (§4.4c); the entropy-aware deferral sampler
(§5); a calibration row for the pointer/vocab shared softmax (the negative
`references/notes/huang2026uncode.md` records from its own search — nobody measures calibration
across two heads sharing one normaliser).

**Out of scope.** Remasking/repair trajectories: Eq. (6)/(7) and `finalization_steps_from_schedule`
have no definition for a position finalized twice, and this document inherits that boundary —
the C3 repair loop needs its own accounting before this theory extends to it.

---

## Re-derive

```bash
# the worked arithmetic of §2 (Prop 2.2, Prop 2.3, Thm 2.1)
python3 - <<'EOF'
m, k = 2, 6;  print("m=2,k=6 :", m**(1-k), "≈ 1/32")
m = 4;        print("m=4,k=6 :", m**(1-k))
print("90/90 union bound:", 1 - 0.1 - 0.1)
# Prop 2.3 counterexample: modes (a,b1) .26, (a,b2) .26, (c,b3) .48
pa, pc = 0.52, 0.48                       # marginals at p
qb1, qb2, qb3 = 0.26, 0.26, 0.48          # marginals at q
print("greedy pair (a,b3) mass 0; sampled coherence:",
      pa*qb1 + pa*qb2 + pc*qb3)           # product mass of the coherent pairs = 0.5008
print("Prop 2.2 lower bound (hypothesis violated here):", sum(x*x 
      for x in (0.26, 0.26, 0.48)))
EOF

# Theorem 1's quote reproduces from the archived PDF
pdftotext -q references/pdf/2505.22618.pdf - | grep -c "Parallel Decoding under High Confidence"

# the [m] constants cited in §2.4
python3 -c "import json; d=json.load(open('/data/scmd/data/ceiling_v1/invariance-s29.json')); \
print({k: (v['rel_err'], v['argmax_agree']) for k, v in d['dtypes'].items()})"
```
