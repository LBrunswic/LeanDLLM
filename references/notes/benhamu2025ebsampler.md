# benhamu2025ebsampler — Accelerated Sampling from Masked Diffusion Models via Entropy Bounded Unmasking

Heli Ben-Hamu, Itai Gat, Daniel Severo, Niklas Nolte, Brian Karrer (FAIR at Meta)
NeurIPS 2025 · arXiv:2505.24857 · fetched 2026-08-03 · `pdf/2505.24857.pdf`

## Substantiates
- **whitepaper §8.1 — the 32/64-step budget, priced.** SCMD commits `Ly = 384` positions in 32 (eval)
  or 64 (final) steps, i.e. **12 or 6 positions per network evaluation**, by top-confidence order.
  This paper names the error that fixed-`k` parallel commitment incurs (**joint dependence error**),
  bounds it, and measures where it bites — including on 6M-parameter models solving structured logic
  puzzles, which is the nearest available analogue to a proof.
- **§8.1 — the three ranking criteria compared head to head.** SCMD's spec says "confidence-ordered";
  confidence, negative entropy and top-2 margin are all in use in the literature and this is the
  paper that runs all three.
- **§5.4 throughput / R10** — a `generate_until` stopping rule for MDMs, which is the compute half of
  the `<pad>` problem.

**Why it is the right source for SCMD's regime.** §6.2's models are **6M-parameter discrete DiTs
trained from scratch on 48k instances** of maze navigation and Sudoku, with an exact solved/not-solved
oracle. That is a data-constrained, small-model, correctness-gated setting; SCMD's is the same shape
with Lean substituted.

## Verified quotes

> "Common multi-token unmasking procedures unmask a fixed number of tokens, k, at each step by
> sampling independently from the predicted factorized conditionals. We refer to these approaches as
> Top-k sampling" — §3.2

> "The parameter k tunes an efficiency-accuracy tradeoff. The larger k is, the larger the joint
> dependence error will be, as it wrongly assumes independence of a fixed number of tokens at every
> step. Figure 3 empirically shows the degradation in performance in Top-k sampling for k" — §3.2

> "with various error proxies." — §3.2

**This is the mechanism §8.1 does not name.** SCMD's sampler is a Top-k sampler with `k ≈ Ly/steps`.
Each step's `k` commitments are drawn from the *factorised* conditionals, so the sampler asserts that
the `k` chosen positions are mutually independent given the current context — an assertion that is
false whenever two masked positions are correlated, which for Lean means whenever two tactic tokens
belong to the same tactic or to the same hypothesis chain. **It is the continuous-step version of
`ghazvininejad2019maskpredict`'s multi-modality problem**, and it is the reason step count and quality
are coupled at all.

> "MDM predictions are often highly confident about multiple masked tokens simultaneously. These
> tokens are predicted to have low dependence in the data distribution" — §4

> "EB-Sampler therefore defines a threshold" — §4

> "and decides to unmask the largest subset" — §4

> "of sorted masked tokens such that" — §4

**EB-Sampler's fix is to make `k` adaptive by bounding the summed entropy of the committed set**,
which is a drop-in replacement for a fixed `k` and costs nothing extra per step. For SCMD it is
strictly better-shaped than a fixed 32-step schedule: a proof whose next tokens are forced (a closing
`⟩`, the second half of a tokenised lemma name) commits many at once, a proof at a genuine branch
point commits one.

> "EB-Sampler accelerates sampling from current state of the art MDMs by roughly 2-3x on standard
> coding and math reasoning benchmarks without loss in performance." — Abstract

> "EB-Sampler consistently improves upon accuracy-NFE Pareto frontier across all datasets and error
> proxies, gaining speed-ups of 2-4x compared to Top-1 sampler at the same accuracy." — §6.1

### §6.2 — the small-model logic-puzzle arm, which is the SCMD-relevant one

> "A 6 million parameter discrete DiT model, using code adapted from (Lou et al., 2023), is trained to
> optimize the masked diffusion objective, without explicit time dependence" — §6.2.1

> "All metrics perform extremely similarly, thus partially obscured in the plot. All strategies work
> best in the single token unmasking regime. EB-Sampler preserves most of the accuracy before
> experiencing a sharp drop-off at less than 5 NFEs. In contrast, the Top-k baselines exhibit a
> steeper decline in performance, already at around 10 NFEs." — §6.2.1

> "Each puzzle is serialized into a sequence of 89 tokens corresponding to the cell values and
> end-of-line tokens, with zeros indicating blank cells." — §6.2.2

> "EB-Sampler retains most of its performance for a longer time than the Top-k samplers, and then
> drops off sharply. Notably, almost full performance is retained even when averaging around 10-15
> NFEs." — §6.2.2

**Two numbers SCMD should carry.** On 89-token Sudoku, near-full accuracy survives at 10–15 NFE —
**6 to 9 positions committed per step** — with the *adaptive* sampler, while fixed-`k` Top-k degrades
earlier. SCMD's final-sample setting (384 positions / 64 steps = **6 per step**) sits at the good end
of that range; **its eval setting (384 / 32 = 12 per step) sits past it.** The two settings are
therefore not "the same sampler, cheaper" — 32 steps is on the far side of the measured knee for a
fixed-`k` rule, and any §9 ablation that compares 32-step and 64-step pass@1 is partly measuring
joint dependence error rather than the model. **"All strategies work best in the single token
unmasking regime" is the null result to keep in view**: on both puzzles, one-token-per-step is
optimal and everything else is a speed concession.

> "Current generation practices for MDMs fix an apriori amount of tokens to be generated, i.e.,
> max_gen_len, and generate until all tokens are unmasked. This is rather wasteful as typically
> producing a response to a given prompt will require less tokens than the full length" — §6.1

**On MBPP with Dream 7B and a mean answer length of ~50 tokens against `max_gen_len = 512`, adding a
stopping rule alone cuts NFE from 512 to 101.71 at identical pass@1 (58.8%)** — a 5× saving purely
from not denoising padding. SCMD's `Ly = 384` against a proof-length distribution with `p90` far
below it is the same arithmetic; §5.4's throughput figures (currently PENDING at P4) should be taken
with and without an equivalent rule, because the difference is larger than most architectural choices.

## Caveats
- **The headline benchmarks are LLaDA-8B and Dream-7B**, two orders of magnitude above SCMD. Only
  §6.2's 6M-parameter arm is at SCMD's scale, and it reports accuracy-vs-NFE curves rather than
  tables — the numbers above are the paper's own prose descriptions of those figures, not values read
  off a plot.
- **EB-Sampler never revisits an unmasked token** ("we do not consider revisiting unmasked tokens
  here"), so it is orthogonal to, not a substitute for, SCMD's four verifier-guided repair rounds and
  to `wang2025remdm` (held).
- The entropy bound is a bound on an *approximation* of joint dependence error, with `γ` a free
  tolerance; `γ = 0` recovers one-token-per-step and `γ = ∞` recovers full parallel commitment.
  Choosing `γ` is a new hyper-parameter, not a free lunch.
- Maze and Sudoku are permutation-structured constraint problems with a unique solution. A Lean proof
  has many; how the joint-dependence argument behaves when the target distribution is genuinely
  multi-modal is not measured here (it is `ghazvininejad2019maskpredict` §5.1's territory).
