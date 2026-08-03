# kosson2024warmup — Analyzing & Reducing the Need for Learning Rate Warmup in GPT Training

Atli Kosson, Bettina Messmer, Martin Jaggi (EPFL)
NeurIPS 2024 · arXiv:2410.23922 · fetched 2026-08-03 · `pdf/2410.23922.pdf`

## Substantiates
- **whitepaper §8.1, `warmup 2,000 optimizer steps`** — the only paper found that ablates warmup
  *length* at 124M params with AdamW and reports what determines it.
- **§8.1, effective batch 64 examples** — the third mechanism it identifies ties warmup length to the
  *critical batch size early in training*, which is the smallest it ever is.
- **R8 (length-driven instability)** — the ℓ2 update-norm spike at step 0 is a measurable precursor,
  and SCMD already logs pre-clip grad norm.

## Verified quotes

> "We identify three key issues that necessitate warmup: 1. The way Adam handles momentum can lead
> to artificially large initial updates ∆w. 2. Early updates ∆w are large compared to the initial
> weight magnitude of w for matrices. 3. The gradients of early samples are highly correlated,
> limiting effective mini-batch sizes." — §1

**None of the three is a function of total step count.** SCMD's 2,000 steps was presumably taken from
GPT-2-era recipes where 2,000 was a small fraction of the run; the mechanisms here say the right
length is set by how long it takes the bias-corrected momentum, the weight magnitudes and the
gradient SNR to reach steady state — quantities that do not know how long the run is.

> "This can also be seen as the critical batch size [28] being too low early in training to enable
> the use of the peak learning rate." — §1

> "We observe that even short warmup can significantly improve performance. Not using warmup results
> in faster initial progress for a given learning rate, but eventually falls behind leaving a
> permanent gap. Warmup not only stabilizes higher learning rates, but also prevents a lasting
> degradation of the model that can not be mitigated by simply training for slightly longer." — §3

> "Our main experiments focus on the training of a 124M parameter GPT2 [29] model on the OpenWebText
> corpus [8]. The model has 12 transformer blocks with an embedding dimension of 768. Our base
> training is performed at batch size 480 with a sequence length of 1024. We train for 5000
> iterations which translates into roughly 20 tokens per parameter, as suggested by Chinchila [12]."
> — §3

**The measured setting is 5,000 total iterations, and the swept warmups are reported as *percentages*
of that** — Fig. 1 compares 0% against 5% (= 250 steps) at 124M params and batch 480. SCMD's 2,000
steps is 0.66% of a 301k-step run and **8× the absolute step count** at which this paper already sees
the full warmup benefit at a comparable model size and a 7.5× larger batch.

> "We find that this primarily stems from the β1 bias correction." — §4

The AdamW-specific half of the answer is a **one-line optimiser change**, not a schedule choice.

> "The first is that larger batch sizes are more likely to exceed the critical batch size early in
> training. The second is the size of early angular updates. As shown by Kosson et al. [19], the
> equilibrium weight magnitude depends on the learning rate and weight decay value. Common
> hyperparameter scaling rules for a modified batch size only change the learning rate but not the
> weight decay, which shifts the equilibrium magnitude." — §8

**Warmup length scales with batch size, not with run length.** SCMD's effective batch is *64
examples* — 7.5× smaller than this paper's 480 sequences and, in supervised positions, about two
orders of magnitude smaller than 480×1024 tokens. On this account SCMD needs *less* warmup than a
124M GPT-2, not 8× more.

> "Although we present new methods we consider promising, we still recommend the use of a short
> warmup in practice." — §10

> "Our main experiments focus on a single network which may not be broad enough to generalize to a
> wide range of networks." — §9, Limitations

> "it seems that the learning rate in current optimizers does not really control the "rate of
> learning", making learning rate schedules and the use of warmup highly arbitrary." — §10

## Caveats
- Decoder-only GPT-2 124M on OpenWebText, **single pass, 5,000 steps, batch 480×1024**. SCMD is an
  encoder–decoder masked-diffusion model at 47M/145M with batch 64 examples and ~301k steps. The
  three mechanisms are optimiser/geometry facts and should transfer in kind; the *numbers* (5% of
  5,000 = 250 steps) do not transfer as a step count without an SNR measurement in SCMD's setting.
- Issue 3 — "gradients of early samples are highly correlated" — is measured over **distinct** web
  text. Under SCMD's 100-epoch repetition the gradient correlation structure across a run is
  different in kind (the same examples recur), and nothing here says whether early-training SNR is
  higher or lower for a 192k-example corpus.
- The authors' own limitations section says the warmup-free results "would benefit from broader
  validation". Do not remove SCMD's warmup on the strength of this paper; **shorten and sweep it**.
- The paper uses a trapezoidal (WSD-like) schedule precisely so warmup length can be varied without
  changing the rest of the schedule. Under SCMD's cosine, warmup length and decay shape are coupled,
  so a warmup sweep under cosine is confounded — a reason to adopt trapezoidal for the sweep itself.
