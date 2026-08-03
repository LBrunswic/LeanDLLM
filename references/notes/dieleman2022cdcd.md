# dieleman2022cdcd — Continuous diffusion for categorical data

Sander Dieleman, Laurent Sartran, Arman Roshannai, Nikolay Savinov, Yaroslav Ganin,
Pierre H. Richemond, Arnaud Doucet, Robin Strudel, Chris Dyer, Conor Durkan, Curtis Hawthorne,
Rémi Leblond, Will Grathwohl, Jonas Adler
DeepMind · arXiv:2211.15089 · fetched 2026-08-03 · `pdf/2211.15089.pdf`

## Substantiates
- **whitepaper §6 — how `t` is sampled.** CDCD's *time warping* is the fully-learned end of the
  time-sampling spectrum (uniform → low-discrepancy → stratified → importance-sampled → learned CDF)
  and it states the design principle SCMD's step schedule should satisfy.
- **§6 conditioning** — the only direct ablation found on *how to build the conditioning mask during
  training*, and it contradicts the pure-clean-conditioning design.

## Verified quotes
> "the degree to which the model dedicates capacity to different noise levels has a significant impact
> on the perceived quality of the resulting samples. We can control this by appropriately weighting
> the noise levels during training." — §3.3

> "In practice, this is best implemented through importance sampling: rather than explicitly
> multiplying loss contributions from different noise levels with a weighting function λ(t), we will
> instead sample t from a non-uniform distribution, whose density directly corresponds to the desired
> relative weighting. This way, we avoid introducing significant variance in the loss estimates for
> timesteps t for which λ(t) is particularly large." — §3.3

**This is the general statement of why reweighting and time-sampling are the same knob.** SCMD's `1/t`
weight blows up as `t → 0`; the paper's point is that the low-variance way to realise *any* weighting
is to move it into the sampling density for `t` rather than to multiply the loss by a large number.

> "To sample t non-uniformly in practice, we can use inverse transform sampling: we first sample
> uniform samples u ∈ [0, 1] and then warp them using the inverse cumulative distribution function
> (CDF) of the distribution which corresponds to the desired weighting: t = F⁻¹(u). This time warping
> procedure is equivalent to time reweighting in expectation, but more statistically efficient." — §3.3

> "we parameterise F̃(t) as a monotonic piecewise linear function, which is very straightforward to
> normalise and invert" — §3.3

> "Typically, we find that time warping puts most of the weight on intermediate noise levels. At very
> low noise levels, the denoising classification problem becomes trivial ... At very high noise
> levels, the optimal strategy is to predict the marginal [footnote 8 falls here in the PDF's text
> layer] distribution of tokens (given the conditioning), which is also relatively straightforward
> to learn." — §3.3

The fitted target is the model's own cross-entropy as a function of `t` — i.e. **SCMD's `loss_by_t`
detector (R8) is already the exact quantity a time-warping schedule would be fitted to.** The
instrument exists; only the feedback loop is missing.

**Conditioning masks (§4.1) — the ablation SCMD's clean-conditioning choice needs:**

> "we randomly sample mask sequences m during training which correspond to prefix conditioning. Such
> masks consist of a sequence of zeros of a certain length, followed by a sequence of ones, where the
> length of the prefix is sampled uniformly at random." — §4.1, *Prefix masking*

> "Mixed masking While fully random masking yields the most general model, supporting conditioning on
> any arbitrary subset of tokens in a sequence, prefix masking is sufficient to support the most
> common use cases for language models. Somewhat surprisingly, we find that training on an equal
> mixture of prefix masks and fully random masks actually slightly improves prefix completion
> performance" — §4.1

Their shipped model uses that mixture, and the same paragraph gives the CFG training recipe and shows
that low-discrepancy sampling and time warping **compose** rather than compete:

> "We drop out the conditioning by zeroing out the corresponding embeddings for 10% of training
> examples, in order to be able to support sampling with classifier-free guidance (Ho and Salimans,
> 2022). We use low-discrepancy sampling (Kingma et al., 2021) to sample uniform timesteps u before
> applying time warping, to reduce the variance of the loss estimates. We use a mixed masking strategy
> (see §4.1): 50% of the masks sampled during training are prefix masks (with the length of the prefix
> uniformly sampled), and the other 50% are fully random masks (with the number of clean token
> positions again uniformly sampled)." — §6 (experimental setup)

**10% conditioning dropout is the concrete, cheap answer to the CFG prerequisite that
`nie2025smdm` exposes.** For SCMD it would mean: on 10% of training examples, zero (or mask) the
BASE/TARGET encoder memory.

**Sampling-step spacing:**
> "spacing the steps using time warping is close to optimal, because it makes the rate of decrease of
> uncertainty approximately constant during sampling" — §6.4, sampling hyperparameters, paragraph
> *Step spacing*

That is a directly usable criterion for choosing SCMD's 32/64-step grid: pick step times so that
*expected loss decrease per step is constant*, which is the same principle as MD4's cosine grid but
fitted to SCMD's own `loss_by_t` rather than assumed.

## Caveats
- **CDCD is continuous-embedding diffusion with a score-interpolation cross-entropy loss, not
  absorbing-state masked diffusion.** The `t`-warping machinery and the conditioning-mask ablation are
  mechanism-level and transfer; the specific loss curve, `t_min = 1.0`, embedding dimensionality 256
  and initialisation scale `σ = 0.001` do not.
- Scale: 24 blocks, 2048 units, 16 heads, C4, 600,000 steps at **524,288 tokens per batch** — roughly
  1.3B tokens×steps of compute, vastly beyond SCMD. Evaluated by AR-NLL under a separate scoring model
  and unigram entropy, not by task success.
- The mixed-masking result is described as "slightly improves" with no separate table row quoted here;
  treat it as directional evidence that *adding* random conditioning masks does not hurt the
  clean-conditioning use case, not as a measured effect size.
- Ablations were run at one scale, 5 seeds, on a continuous-diffusion model. The nearest
  masked-diffusion evidence on the same question is `fujinuma2026infilling`.
