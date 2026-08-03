# shi2025reweighted — Demystifying Diffusion Objectives: Reweighted Losses are Better Variational Bounds

Jiaxin Shi, Michalis K. Titsias
Google DeepMind · arXiv:2511.19664 · fetched 2026-08-03 · `pdf/2511.19664.pdf`

## Substantiates
- **whitepaper §6 / §8.1 — the `1/t` loss weight.** This is the paper that says the continuous-time
  NELBO weighting SCMD inherited from `sahoo2024mdlm` is the *likelihood* objective and **not** the
  best *generation* objective, and it measures the gap for masked diffusion specifically.
- **R4** — SCMD is graded on verified pass@1, a generation metric, not on perplexity.

## Verified quotes
> "modern experimental practices in continuous Gaussian diffusion have converged to optimizing not
> the ELBO itself but a reweighted version of the ELBO. The reason for this switch is noticeably
> higher perceptual quality" — §1

> "Unlike continuous diffusion models, a dedicated weighting scheme has not previously been developed
> for this model class, although empirically people have explored other loss weightings in the
> context of masked image models" — §5.1 (masked diffusion)

The paper then derives one. Its "simple weighting" is `w̃(t) = −(1−α_t)/α′_t` (Table 1, last row).
Since the MD4/MDLM NELBO carries a cross-entropy weight of `−α′_t/(1−α_t)` (= `1/t` under
`α_t = 1−t`), multiplying by `w̃(t)` gives a **cross-entropy weight of exactly 1**. In other words
*the recommended objective is plain unweighted CE over masked positions* — SCMD's loss with the
`1/t` factor deleted.

> "the literature on masked image models ... popularized a similar weighted denoising losses where a
> heuristic weighting scheme is used, i.e., denoising losses on mask inputs are summed over
> minibatches, divided by the total number of masks in the minibatch" — §5.1

That is the implementation: sum CE over masked positions in the batch, divide by the batch's total
mask count. It is one line, and it *is* the simple weighting in expectation.

> "for large enough minibatch, these previous approaches behave as our weighted ELBO objective with a
> constant CE weight" — §5.1

**Table 2 (class-conditional ImageNet 64×64, 256 sampling steps, 204M params), FID ↓ / IS ↑:**

| weighting | FID | IS |
|---|---|---|
| MD4 (ELBO) — *SCMD's current objective* | 6.84 | 30.3 |
| IDDPM (non-monotonic) | 11.14 | 22.9 |
| EDM (nearly-monotonic) | 4.42 | 37.3 |
| Sigmoid (k = 0) | 3.91 | 40.1 |
| FM | 3.43 | 43.3 |
| **Simple** | **2.96** | **46.7** |

**A 2.31× FID improvement over the ELBO from changing only the loss weight**, at fixed architecture,
data and step count. Scaling the same model to 324M with the simple weighting reaches FID 1.92.

> "the standard ELBO on the data log-likelihood is not the best objective to train the model up to a
> given denoising time, but instead there is a better time-dependent ELBO having smaller
> Kullback-Leibler divergence" — §6

> "w̃(t) must be monotonic increasing with respect to t in order for the weights to be positive" — §4

The monotonicity condition is the guard: a reweighting that is not monotonic in `t` (IDDPM's) is
**worse than the ELBO** (11.14 vs 6.84), so this is not "any reweighting helps".

## Caveats
- **Everything measured here is pixel-space image generation (ImageNet 64×64, FID/IS), not text and
  not pass@1.** The theory is modality-agnostic; the 2.31× is not. Treat the direction as
  well-supported and the magnitude as unknown for Lean proofs.
- 204M/324M params, TPU-scale training following MD4's setup — 1.4–2.2× SCMD's main tier and far more
  compute. No result at 47M.
- The monotonicity analysis is stated against the **cosine** masking schedule
  (`α_t = 1 − cos(π/2 (1−t))`). SCMD uses linear `α_t = 1−t`; the simple weighting is still
  `−(1−α_t)/α′_t = t`, which is monotonic under linear α, so the condition holds — but the paper does
  not evaluate the linear schedule.
- The paper never separates "better FID" from "better likelihood": switching to simple weighting
  should be expected to make SCMD's reported NELBO/perplexity **worse** while making samples better.
  If SCMD gates anything on validation NELBO, that gate becomes non-comparable across weightings.
- No evidence about interaction with a *pointer* head or a joint `[vocab ; pointer]` softmax.
