# sahoo2026scalingbeyond — Scaling Beyond Masked Diffusion Language Models

Subham Sekhar Sahoo, Jean-Marie Lemercier, Zhihan Yang, Justin Deschenaux, Jingyu Liu,
John Thickstun, Ante Jukić
arXiv:2602.15014 · fetched 2026-08-03 · `pdf/2602.15014.pdf`

## Substantiates
- **The loss→downstream dissociation, measured on a reasoning task.** This is the cleanest published
  demonstration that a diffusion family with *worse* validation perplexity wins on **GSM8K**. It is
  the concrete counter-example to reading `prabhudesai2025diffusion`'s loss crossover as a proxy for
  R4's pass@1.
- **§6 / §8.1** — it also gives a 12%-compute-efficiency change to the MDLM loss that SCMD could
  take, and it independently reproduces `ni2025smdm`'s 16×.
- Same first author as `sahoo2024mdlm`, whose parameterisation SCMD implements.

## Verified quotes

> "We find that perplexity is informative within a diffusion family but can be misleading across
> families, where models with worse likelihood scaling may be preferable due to faster and more
> practical sampling, as reflected by the speed[-]quality Pareto frontier." — Abstract

> "Scaling all methods to 1.7B parameters, we show that uniform-state diffusion remains competitive
> on likelihood-based benchmarks and outperforms autoregressive and Masked diffusion models on
> GSM8K, despite worse validation perplexity." — Abstract

> "Although Uniform-state diffusion (Duo) exhibits worse likelihood scaling than Autoregressive and
> Masked diffusion, it surpasses them on math and reasoning after SFT." — §4, *Key Takeaway*

> "Crucially, perplexity alone is insufficient for comparing diffusion methods across families. While
> it is meaningful within a family, where NELBO bounds are shared, it can be misleading across
> families with fundamentally different diffusion processes." — §4

> "This motivates evaluation standards that jointly consider likelihood, sampling efficiency, and
> downstream performance." — §4

**Independent reproduction of the 16×:**

> "When trained with the true ELBO (7), we reproduce the findings of Nie et al. (2025a): MDLM
> requires ≈ 16× more compute to match AR validation loss (Fig. 6a) and the best MDM checkpoints
> typically require ≈ 2× fewer parameters than the AR counterparts (Fig. 6b)." — §3.1

Two independent groups now measure both the 16× and the ½-size result, which raises the confidence
of `nie2025smdm`'s numbers considerably — and with them the observation that a **parameter-matched**
AR/diffusion pair is not a compute-optimal pair for either arm.

**The one actionable training change:**

> "We find that training MDMs with the low-variance loss (8) (while evaluating with the correct
> likelihood (7)) improves scaling: MDLM then requires ≈ 14× (instead of ≈ 16×) more compute than AR
> to match validation loss, an approximately 12% improvement in compute efficiency. A further benefit
> is that the compute-optimal model size decreases relative to MDLM trained with the true NELBO."
> — §3.1

> "Masked diffusion models can be made approximately 12% more FLOPs-efficient when trained with a
> simple cross-entropy objective." — Abstract

**SCMD's §6 loss is the true continuous-time NELBO with `1/t` weighting** — i.e. the high-variance
one. Training on the low-variance cross-entropy form while *evaluating* the NELBO is a change of a
few lines that buys ~12% compute and a smaller compute-optimal model, and it is orthogonal to
everything else in the spec. `ni2025quokka` §5.3 partly disagrees ("MaskGIT loss converges faster
initially, but the principled diffusion ELBO attains better final performance"), so this is a
measurable choice, not a settled one.

> "Scaling laws based on likelihood do not capture practical advantages at sampling time." — §3.3

## Caveats
- 1.7B final models; IsoFLOP sweep at `6e18`–`1e20` FLOPs. SCMD is `~9e17` and 47M — below the sweep.
- Single-epoch web text (OpenWebText/SlimPajama class). No data-repetition axis at all, so nothing
  here speaks to SCMD's 100 epochs.
- The GSM8K result is **after supervised fine-tuning**, and the winning method is *uniform-state*
  (Duo), not the masked diffusion SCMD implements. The transferable claim is the *dissociation*
  (worse perplexity, better reasoning), not "use Duo".
- The 12% is measured for a decoder-only MDLM on plain text. SCMD's loss lives on a joint
  `[vocab ; pointer]` space, so the variance argument would have to be rechecked there — that is
  precisely the derivation whitepaper §6 asserts rather than proves.
- Throughput comparisons are in a memory-bound single-GPU regime; the paper says so
  ("In this memory-bound setting, it is expected that AR models achieve comparable latency to
  diffusion models despite using KV caching").
