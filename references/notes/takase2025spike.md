# takase2025spike — Spike No More: Stabilizing the Pre-training of Large Language Models

Sho Takase, Shun Kiyono (SB Intuitions), Sosuke Kobayashi, Jun Suzuki (Tohoku University)
COLM 2025 · arXiv:2312.16903 · fetched 2026-08-03 · `pdf/2312.16903.pdf`

## Substantiates
- **whitepaper §8.1, `grad clip 1.0` and the pre-clip grad-norm diagnostic** — gives a *mechanism*
  for the loss spike (sublayer Jacobian spectral norms), and two concrete interventions, one of which
  SCMD's spec does not have.
- **R8 (length-driven diffusion instability)** — the paper's stated detector is the same one SCMD
  already logs, and it says what to change when the detector fires.
- **§5, learned absolute positional embeddings + tied vocab head** — the "large shortcut" condition
  is a statement about **embedding scale**, and SCMD's spec does not record an embedding scaling
  factor.

## Verified quotes

> "Loss spikes often occur during pre-training of large language models. The spikes degrade the
> performance of large language models and sometimes ruin the pre-training. Since the pre-training
> needs a vast computational budget, we should avoid such spikes. Based on the assumption that the
> loss spike is caused by the sudden growth of the gradient norm, we explore factors to keep the
> gradient norm small through an analysis of the spectral norms of the Jacobian matrices for the
> sub-layers. Our findings suggest that stabilizing the pre-training process requires two conditions:
> small sublayers and large shortcut." — Abstract

> "to make the upper bound sufficiently small, we introduce two conditions: (1) initializing the
> parameters of sub-layers with a small value and (2) making the standard deviation of each embedding
> close to 1. The former condition can be satisfied by the widely used initialization method for LLMs
> (Shoeybi et al., 2020; Le Scao et al., 2022; Biderman et al., 2023). On the other hand, the latter
> condition was satisfied in the original Transformer by scaling embeddings (Vaswani et al., 2017),
> but such scaling is missing from recent implementations." — §1

**"Such scaling is missing from recent implementations" is a description of SCMD's spec.** Whitepaper
§5 lists learned absolute positional embeddings and a tied vocab head with no embedding scale
recorded. Condition (2) says the embedding std should be ≈ 1.

> "scales embeddings with an appropriate value. For example, we multiply embeddings by d, which was
> used in the original Transformer q paper (Vaswani et al., 2017)8 , and then the standard deviations
> of embeddings become" — §4

(the sentence opens "The Scaled Embed √" — `pdftotext` orphans the radical onto the previous line,
so the fragment above starts after it. The factor is **`√d`** and the resulting embedding std is
`√(2/5)` in their construction.)

> "The Embed LN applies the LN to embeddings. In fact, Le Scao et al. (2022) reported that the Embed
> LN strategy prevents loss spikes empirically. These two methods are presented as verification
> examples rather than proposed methods, and alternative approaches could be employed if the
> conditions are met." — §4

Two implementations, both one line: multiply the embedding output by `√d_model`, or put a LayerNorm
after the embedding lookup. For SCMD's pilot `√512 = 22.6`; main `√768 = 27.7`.

> "the loss value of Vanilla rose from approximately 10000 steps in lr = 3.0 × 10−4 . Then, the
> gradient of this model became too large to continue its pre-training. In contrast, the loss value
> of Scaled Embed consistently decreased." — §6

> "Table 2 shows the perplexities of each configuration in evaluation data. This table indicates that
> we can achieve better performance when we use a larger learning rate. In addition, the perplexities
> of Scaled Embed were comparable to ones of Vanilla when we used the small learning rate: lr = 1.0 ×
> 10−4 ." — §6

**Table 2, 13B params, WikiText perplexity:** Vanilla at `lr = 3e-4` is **N/A** (diverged); Scaled
Embed **14.47**; both about 15.1–15.3 at `lr = 1e-4`. So the intervention costs nothing at low LR
and *buys the higher LR*, which is the same currency `li2025steplaw` says SCMD is short of.

> "Zeng et al. (2023) indicated that this method empirically prevents the loss spike. However, this
> method does not satisfy the condition on large shortcut, and thus, we show that this method does
> not completely solve the loss spike." — §5

The negative result: **shrinking embedding gradients (`Embed ← γ·Embed + (1−γ)·Detach(Embed)`,
γ = 0.1) does not fix it.** Worth recording so it is not tried.

> "We then theoretically identified two conditions for avoiding loss spikes: small sub-layers and
> large shortcut. To meet these conditions, we show that using the widely adopted initialization
> method for LLMs can make the sub-layer parameters small, and that embedding scaling or
> incorporating layer normalization into the embedding layer can make the standard deviation of each
> embedding close to 1, resulting in large shortcut. Experimental results indicated that methods
> satisfying these conditions avoid loss spikes. Furthermore, these methods allow for training with a
> relatively larger learning rate, leading to improved performance." — §7, Conclusion

> "This paper mainly focuses on the neural architecture used in the GPT series (Radford et al., 2018;
> 2019; Brown et al., 2020). They use the Pre-LN Transformer (Xiong et al., 2020)" — §2.1

**Pre-LN is SCMD's architecture**, so the Jacobian analysis applies structurally. The two shortcut
terms `x` and `x'` in Eqs. (1)–(2) exist unchanged in an encoder–decoder pre-norm block.

## Caveats
- **Decoder-only Pre-LN GPT-style models at 1.3B–13B**, single pass on web text. Every experiment
  that shows a divergence is at ≥1.7B; SCMD is 47M/145M and a spike is correspondingly less likely.
  The *conditions* are architectural and scale-free; the *observed spikes* are not.
- The theory assumes zero-mean normally distributed activations and weights and a single attention
  head (Assumption 1), and is an *upper bound* argument, so it identifies sufficient conditions for
  small gradients rather than necessary ones.
- SCMD's decoder cross-attends to a 5,248-position memory built by a **separate encoder stack**; the
  Jacobian chain through cross-attention is not analysed here and is where an encoder–decoder's extra
  gradient path lives.
- `√d` embedding scaling interacts with a **tied** output head (SCMD ties the vocab head to the token
  embedding), because the same matrix then serves a scaled input and an unscaled logit computation.
  Nothing here covers tying, and the interaction is exactly the kind of thing R9's logit-competition
  risk is about. Check the logit scale before and after.
- No masked-diffusion objective; no repeated data.
