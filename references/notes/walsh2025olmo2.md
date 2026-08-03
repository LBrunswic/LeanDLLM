# walsh2025olmo2 — 2 OLMo 2 Furious

Pete Walsh, Luca Soldaini, Dirk Groeneveld, Kyle Lo, Shane Arora, Akshita Bhagia, Yuling Gu,
Shengyi Huang, Matt Jordan, Nathan Lambert, Dustin Schwenk, Oyvind Tafjord et al. (OLMo Team)
arXiv:2501.00656 · fetched 2026-08-03 · `pdf/2501.00656.pdf`

## Substantiates
- **whitepaper §5.2 — initialisation, and normalisation placement, as a *stability* decision with a
  measured detector.** §3 is a "deep dive on pretraining stability" that ablates initialisation,
  normalisation placement and QK-norm against a **gradient spike score**, not against downstream
  accuracy — the only source in Tier G.1 that reports the interaction between norm placement and
  QK-norm rather than one of them alone.
- **§5.2 normalisation choice** — a third independent null on the LayerNorm-family question.
- **R8** — its spike score is a cheap, implementable instability detector for the pilot run.

## Verified quotes

> "Initialization: We switch from scaled initialization (Zhang et al., 2019) to initializing all
> parameters with a mean of 0 and a standard deviation of 0.02" — §3, summary

> "In OLMo 2, we initialize every parameter from a normal distribution with a mean of 0 and a
> standard deviation of 0.02. In contrast, OLMo-0424's initialization, first suggested in Zhang et
> al. (2019) and implemented by Gururangan et al. (2023), scaled input projections by" — §3.2
> (the formulae follow)

> "In other words, later layers were initialized to smaller values." — §3.2

> "Our empirical analysis suggests it better preserves the scale of activations and gradients across
> layers, allowing deep models to be trained more stably, and it exhibits properties associated with
> hyperparameter transfer across models of different widths." — §3.2

> "OLMo 2 uses RMSNorm, which is standard in most transformer implementations. OLMo-0424 used a
> nonparametric layer norm for performance and to work around bugs in the libraries we were using,
> but by the time we developed OLMo 2, the bugs were no longer an issue, the hardware was faster,
> and we wanted to settle on a safe approach. Our ablations show no difference between the two, so
> we switch back to RMSNorm." — §3.3.1

> "Figure 7 shows the effect of applying the layer normalization to the outputs of the MLP and
> attention blocks instead of the inputs. We further apply another normalization, also RMSNorm, to
> the queries and keys in the attention block. In isolation, neither of these changes yield good
> results, but together they improve both the growth and the spikiness of the L2 norm of the
> gradient." — §3.3.2

> "Applying layer norm after the attention and feedforward layers along with a QK-norm improves
> stability compared to a more standard pre-attention layer norm. These changes reduce the spike
> score of the gradients from 0.108 to 0.069 when applied together." — Figure 7 caption

## The two findings that change how SCMD should read the rest of Tier G.1

1. **QK-norm and normalisation placement are CONFOUNDED, and the confound is load-bearing.**
   *"In isolation, neither of these changes yield good results, but together they improve both the
   growth and the spikiness"*. `references/DISCREPANCIES.md` G-2 already records that
   `henry2020qknorm`'s headline is the joint effect of QK-Norm **and** a ScaleNorm→LayerNorm swap,
   with no arm varying one alone. **OLMo 2 independently reproduces the same entanglement and says
   it is real rather than sloppy** — the two changes only work together. Any future "add QK-norm"
   proposal for SCMD must therefore come with its normalisation placement attached, and the
   standing finding that *nothing in the library isolates QK-Norm* is now explained rather than
   merely observed.

2. **Depth-scaled initialisation was tried at scale and ABANDONED.** OLMo-0424 used the
   `1/√(2 · d_model · layer_idx)` output-projection rule — the same family as `wang2022deepnet`'s
   and `wang2022magneto`'s depth-dependent constants — and OLMo 2 replaced it with a flat
   `N(0, 0.02)` for *every* parameter, reporting better activation/gradient scale preservation and
   better width-wise hyperparameter transfer. **Question (c) has no settled answer:** DeepNet and
   Magneto derive depth-dependent constants (and disagree with each other on the direction, see
   `wang2022magneto`), OLMo 2 measured a depth-dependent rule and dropped it, and
   `narang2021modifications` found Fixup — the third member of that family — to be the worst row in
   its sweep. **The defensible P4 position is plain `N(0, 0.02)` (or Xavier) with no depth term**,
   because it is the only one of the four that anybody reports having *chosen after measuring*.

## Caveats
- **Dense autoregressive decoder-only models at 7B, 13B and 32B, single-pass on trillions of
  tokens.** This is the furthest source in this note-set from SCMD's regime, and the stability
  phenomena it fixes (gradient-norm growth over 100k+ steps, spikes from repeated n-grams) may
  simply not occur at 47M over ~300k steps.
- **The stability metrics are gradient-norm statistics, not loss or downstream accuracy.** The
  spike-score improvement 0.108 → 0.069 is not a quality claim and the paper does not present it as
  one.
- **The "reordered norm" is not post-LN.** OLMo 2 computes `h := x + RMSNorm(Attention(x))` — the
  normaliser sits on the sublayer *output*, inside the residual — which is a third placement,
  distinct from both SCMD's pre-norm and the classic post-norm of `xiong2020onlayernorm`. Adopting
  it is a larger change than it looks.
- **The `N(0, 0.02)` choice is defended by analysis figures, not by a matched downstream A/B**, and
  0.02 is the GPT-2 constant, not a fitted value.
