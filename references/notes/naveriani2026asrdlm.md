# naveriani2026asrdlm — Diffusion Language Models for Speech Recognition

Davyd Naveriani, Albert Zeyer, Ralf Schlüter, Hermann Ney
(Machine Learning and Human Language Technology Group, RWTH Aachen University · AppTek)
arXiv:2604.14001 · fetched 2026-08-03 · `pdf/2604.14001.pdf`

## Substantiates
- **The G.4 second pass's Finding 8 — how a masked-diffusion objective's loss is normalised when the
  masked-token count varies per example.** This is the **only archived source that measures the three
  candidate normalisers head to head for an MDLM**: normalise by sequence length, normalise each
  sample by its own mask count, or pool and divide by the total mask count. It ranks them, on a real
  end-metric, over a `K`-sample Monte Carlo estimate whose per-sample mask counts differ — structurally
  the same aggregation SCMD performs across a `micro-batch 32 × accum 2` step.
- **The load-bearing caveat is in the position of the estimator, not its algebra**: RWTH's three
  normalisers sit at *scoring* time (an ASR rescoring score), SCMD's sits at *gradient* time. See
  Caveats — this source narrows Finding 8 rather than closing it.

## Verified quotes

The naive baseline, i.e. the estimator that divides by the full canvas length:

> "A naive sequence-length normalization estimate averages over the full sequence length" — §3

The two alternatives, stated as equations (5) and (6):

> "Sample-level mask normalization. We normalize each sample by its own mask count before averaging
> over K" — §3

> "Global mask normalization. We pool all masked predictions across all K samples and divide by the
> total mask count" — §3

And the statement of what each one weights equally — the exact axis on which SCMD's choice turns:

> "Sample-level normalization weights each Monte Carlo sample equally, whereas global normalization
> weights each predicted token equally. As shown in Figure 3, they significantly improve WER over
> sequence-length normalization." — §3

Measured, on `dev-other`:

> "While standard sequence-length normalization achieves a WER of 4.73% … our proposed sample-level
> mask normalization yields a further reduction to 4.59%" — §5

> "By utilizing the mask length for normalization, these methods significantly improved performance in
> comparison to standard sequence-level normalization." — §6

Training setup, for the caveats below:

> "Models were trained for 5, 10 and 25 epochs using AdamW (0.1 weight decay) […] a piecewise linear
> LR scheduler, and a 20,000 token batch size." — §4.1

> "Our primary "medium" architecture for both models is a 24-layer Diffusion Transformer (DiT) […]
> with 16 attention heads, 0.1 dropout" — §4.1

## Caveats
- **The normaliser measured is a SCORE, not a gradient.** The three estimators aggregate `K` Monte
  Carlo samples of an MDLM sequence log-likelihood used to rescore ASR hypotheses. SCMD's Finding 8
  is about aggregating microbatches into one gradient. The *structure* is identical — unequal mask
  counts, three ways to weight them — and the paper's own framing ("weights each Monte Carlo sample
  equally" vs "weights each predicted token equally") is exactly SCMD's fork. But **a measured WER
  improvement in a scoring estimator is not evidence about gradient scale**, and nothing here says the
  ranking survives the move. Treat it as the closest available prior, not as the answer.
- **Domain is ASR over LibriSpeech LM text**, 10,240 SentencePiece subwords, no premise conditioning,
  no pointer head, and a noise level *fixed* at `t = 0.5` for all rescoring experiments — so it never
  exercises the low-`t` end where SCMD's `1/t` weight is unbounded and where the mask count is small
  enough for the normaliser choice to matter most.
- **24-layer DiT at `d = 1024`**, a decoder-only-shaped diffusion transformer, 5–25 epochs. SCMD is
  encoder–decoder at 47M/145M and 100 epochs.
- The WER deltas are small in absolute terms (4.73 → 4.59, and 4.60 at `K = 64` with coupled scoring)
  and are reported without a stated confidence interval or seed spread for the normaliser comparison
  itself, although Table 2 does report standard deviations over 5 seeds for a *different* sweep.
- Its `α'_t / (1−α_t)` weight is MDLM's, i.e. the same family as SCMD's `1/t`; but the paper does not
  ablate the weight and the normaliser jointly, so the two are confounded in the reported numbers.

## What it settles for SCMD
**It moves Finding 8 from "the literature is silent" to "the literature has measured the estimator,
just not at gradient time", and it moves the null hypothesis.** The second pass concluded from
`sahoo2024mdlm` eq. (10) that the objective is **per-example** — sum over masked positions, divide by
the number of examples — and that dividing by realised mask count would be a `t`-dependent
reweighting to be *chosen and recorded*. This source says that in the one place the three have been
compared, **both mask-count normalisers beat the length normaliser**, and it names the difference
between them precisely (sample equally vs token equally). So the P5 pre-registration should not read
"per-example, because that is the ELBO" and stop; it should read **"per-example, and here is the
measured alternative we are declining, and why"**.

The experiment P5 should run to pin it, since nothing measures the gradient-time version: **hold
everything fixed and train three short pilot runs that differ only in the batch-loss reduction** —
(a) `Σ_i Σ_{j∈M_i} ℓ_ij / B` (per-example, the ELBO), (b) `Σ_i (Σ_{j∈M_i} ℓ_ij) / |M_i| / B`
(sample-level mask), (c) `Σ_i Σ_{j∈M_i} ℓ_ij / Σ_i |M_i|` (global mask) — each with the *same* seed,
the same `t` draws, and gradient-accumulation exactness already asserted by P5's 1e-5 test, and read
off (i) validation NELBO, (ii) the realised gradient-norm distribution stratified by `t`, and
(iii) verified pass@1 on the pilot eval set. The instrument that makes it cheap is that (a), (b) and
(c) differ by a *scalar per example*, so all three can be computed from one forward pass and logged
together from step 0 — only the backward differs. One pilot-length run per arm answers it, and the
`1/t` weight means the arms diverge most at small `t`, which is where a stratified gradient-norm plot
will show it before the loss does.

**Handoff:** the `α'_t / (1−α_t)` weighting and the `t = 0.5` fixed-noise choice are agent C's
surface (§6 loss weighting, `shi2025reweighted`, `jia2025stablemdm`); this entry lives in G.4 because
the measured object is a batch-aggregation rule.
