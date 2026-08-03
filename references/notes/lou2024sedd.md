# lou2024sedd — Discrete Diffusion Modeling by Estimating the Ratios of the Data Distribution

Aaron Lou, Chenlin Meng, Stefano Ermon
ICML 2024 (Best Paper) · arXiv:2310.16834 · fetched 2026-08-03 · `pdf/2310.16834.pdf`

## Substantiates
- **whitepaper §6 — the *other* parameterisation, and the reason SCMD's is defensible.** SCMD trains
  a mean-parameterised absorbing-state denoiser with a `1/t` NELBO weight (`sahoo2024mdlm`). SEDD is
  the alternative family: learn the **ratios** `p(y)/p(x)` under a *score entropy* loss. It is the
  paradigm MDLM was written against, so "why not SEDD" is a question §6 should be able to answer, and
  the answer is in the two papers read together, not in either alone.
- **§8.1 step count** — the compute/quality trade curve is SEDD's headline, quantified as a factor.
- **§6 conditioning** — SEDD gets prompting and infilling from an **unconditionally** trained score
  by Bayes' rule, with no conditional training at all. That is the strongest available statement of
  what SCMD *buys* by training conditionally: not capability, but sample efficiency.

## Verified quotes

> "In this work, we bridge this gap by proposing score entropy, a novel loss that naturally extends
> score matching to discrete spaces, integrates seamlessly to build discrete diffusion models, and
> significantly boosts performance." — Abstract

> "For comparable model sizes, SEDD beats existing language diffusion paradigms (reducing perplexity
> by 25-75%) and is competitive with autoregressive models, in particular outperforming GPT-2." — Abstract

> "can trade compute and quality (similar quality with 32× fewer network evaluations)" — Abstract

> "Our SEDD Absorb beats GPT-2 on a majority of the zero-shot tasks across both sizes. To the best of
> our knowledge, this is the first time where a non-autoregressive language model has matched a
> modern, reasonably sized, and well-known autoregressive model for perplexities." — §5.2.2

**Scale: GPT-2 small and medium on OpenWebText**, matched to prior work's architecture
hyperparameters:

> "We also matched architecture hyperparameters with prior work (including number of layers, hidden
> dimension, attention heads, etc...), although our models have slightly more parameters" — §5.1

`main-150M` sits between SEDD-S and SEDD-M, so for once the parameter count is not the caveat — the
*data* is (OpenWebText single-pass vs. 31.6M Lean tokens ×100).

> "This is due to the fact that we are modeling a function of the probability, allowing us to include
> conditional information through Bayes' rule." — §4.2

> "Since the unconditional and conditional scores coincide, we can use our" — §4.2

**This is the sharpest available framing of question (d).** For a ratio-parameterised model,
conditioning is *free at inference* and requires no conditional training: fix `x_Ω = y`, and the
conditional score equals the unconditional one restricted to the unfilled indices. SCMD instead
spends **5,248 encoder positions and a whole cross-attention pathway** on making the condition
architectural. What that buys is not expressive power — SEDD shows a plain LM can be prompted into
the same job — but the ability to present `BASE` as a **permutation-invariant set of K slots** rather
than a serialised prefix, which is C1's whole claim and is not expressible as a prompt. **The
encoder is a §5.1 invariance decision, not a §6 conditioning decision**, and this paper is the reason
to state it that way.

> "We tested a geometric noise schedule (that interpolates between 10−5 and 20), as well as a
> log-linear noise schedule" — §5.1

> "Outside of this, we did not systemically explore noise schedules or alternative loss weightings,
> although these could likely improve generation quality." — §5.1

**A best-paper-award discrete diffusion model shipped without exploring its loss weighting**, and
says so. This is the honest baseline against which SCMD's `1/t` should be read: not a tuned choice,
but the one the continuous-time NELBO hands you. `shi2025reweighted` (held) is the paper that
finally interrogates it.

## Caveats
- **Superseded in part by `sahoo2024mdlm` and `ou2024radd`, both held.** MDLM reports that a
  simple mean-parameterised masked model matches or beats SEDD-absorb with a much simpler objective;
  RADD shows the absorbing-state model's conditionals are time-independent. SCMD is on the MDLM side
  of that split, and this note exists to record that the split was *decided*, not defaulted.
- **Absorbing beats uniform, and the sampling curves differ in kind.** SCMD's absorbing choice is the
  one with the well-behaved compute/quality trade:

  > "uniform does not produce the same linear tradeoff curve as absorbing (most likely due to a
  > bottleneck in generation quality)" — App. D

- Metrics are perplexity and *generative* perplexity scored by GPT-2 large, a proxy the paper itself
  distrusts — neither is pass@1:

  > "This is a simple and common metric (Han et al., 2022; Dieleman et al., 2022) but can easily be
  > "hacked" by simple distribution annealing methods." — §5.3.1
- Unconditional text; the infilling evaluation is MAUVE on WebText prompts, not a task with a
  correctness oracle.
