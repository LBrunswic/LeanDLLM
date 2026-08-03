# bondarenko2023quantizable — Quantizable Transformers: Removing Outliers by Helping Attention Heads Do Nothing

Yelysei Bondarenko, Markus Nagel, Tijmen Blankevoort (Qualcomm AI Research)
NeurIPS 2023 · arXiv:2306.12929 (v2) · fetched 2026-08-03 · `pdf/2306.12929.pdf`

## Substantiates
- **whitepaper §5.2 (the attention softmax) and the G.2 second pass's F6 residual 2.** SCMD's
  decoder cross-attends over 5,248 encoder positions, roughly half of them `<pad>`. This is the
  paper that turns `clark2019bertattention`'s "`[SEP]` is a no-op" observation into a **mechanism**
  (the softmax's Σ=1 constraint forces logits to diverge when a head wants to do nothing) and a
  **fix** measured by *pre-training from scratch* at BERT-base scale on a masked objective — SCMD's
  stack type and SCMD's objective family.
- **R8 (training instability) and §8.1 (bf16).** The outliers it removes are the same activation
  outliers `wortsman2023proxies` and `takase2025spike` track as instability precursors, and the
  same ones that make low-precision numerics fragile.

## Verified quotes

> "We show that strong outliers are related to very specific behavior of attention heads that try to
> learn a "no-op" or just a partial update of the residual. To achieve the exact zeros needed in the
> attention matrix for a no-update, the input to the softmax is pushed to be larger and larger during
> training, causing outliers in other parts of the network." — abstract

> "We also notice that the majority of outliers (> 97%) correlate with the position of delimiter
> tokens" — §3

> "A common pattern we found is that the attention head assigns almost all of its probability mass to
> [SEP] tokens, and other less informative tokens like dots/commas, while these tokens also have
> small values in V associated with those tokens. This results in a small magnitude product between
> the two … This effectively corresponds to a (soft) no-update of the hidden representation, where
> only small noise is added after the residual." — §3

> "These patterns in self-attention seem to be a learned "workaround" for the limitations of having
> the softmax and the residual connections in cases where the attention head does not want to update
> the representation of some or all of the tokens." — §3

### The two fixes

> "With this drop-in replacement, we can achieve exact zeros (and ones) with a finite range for the
> softmax input. In addition to that, whenever values are clipped they will not give a gradient,
> preventing the outliers to grow further." — §4.1, on `clipped_softmax(x; ζ, γ) = clip((ζ−γ)·softmax(x)+γ, 0, 1)`

> "An alternative way of architecting the model to have a small attention output without outliers is
> to equip it with an explicit conditional gating mechanism … The idea is that the model can use the
> gating to either keep or nullify the update to the representation of certain tokens and not rely on
> the attention probabilities and values to achieve the same outcome." — §4.2

> "We want our gating module to be as lightweight as possible. To start with, we experiment with …
> parameterized by a single linear layer. This gives us a gating module that is computationally
> inexpensive and has a memory overhead of just" — §4.2

The overhead is `n_heads · (d_head + 1) ≈ d_model` extra parameters per attention layer — the paper's
footnote 6: "in case of BERT-base, this amounts to less than 0.009% of the total model size."

### The measurement (Table 2), BERT pre-trained from scratch

> "We experiment with BERT-base-uncased (109M parameters) pre-training using the masked language
> modeling (MLM) objective. Following [14], we use the concatenation of the training sets of
> BookCorpus [77] and English Wikipedia" — §5

| BERT (MLM ppl ↓) | FP16 ppl | Max ∞-norm | Avg. kurtosis | W8A8 ppl |
|---|---|---|---|---|
| Vanilla | 4.49 ± 0.01 | 735 ± 55 | 3076 ± 262 | 1294 ± 1046 |
| **Clipped softmax** | **4.39 ± 0.00** | **21.5 ± 1.5** | 80 ± 6 | 4.52 ± 0.01 |
| **Gated attention** | **4.45 ± 0.03** | 39.2 ± 26.0 | 201 ± 181 | 4.65 ± 0.04 |

> "in almost all cases, both of our proposed techniques dampen the outliers' magnitude to a great
> extent, reduce the kurtosis, and yield models with significantly higher quantized performance …
> In addition to that, for each model, at least one of our methods also improves the floating-point
> task performance. We hypothesize this is because the network is helped with learning the "no-op"
> updates more easily." — §5.4

> "we are cautious about the improved performance as this is not consistent across all
> hyper-parameters and it is unclear if it generalizes to more architectures and larger models."
> — §5.4

> "The only case where our method failed to perform well was the clipped softmax applied to OPT. At
> the moment, we do not have an explanation of why this is the case and leave it for future work."
> — §5.4

## Caveats
- **The paper's goal is INT8 quantization, not quality.** The FP16 improvement (4.49 → 4.39 MLM ppl,
  −0.10) is a side effect the authors explicitly hedge, and it is not consistent across
  hyper-parameters. SCMD would be adopting it for the *mechanism*, and the honest expectation is
  "free", not "better".
- BERT-base = 109M at `d = 768`, sequence length **128 for the whole run**, BookCorpus + Wikipedia.
  SCMD's pilot is 47M at `d = 512` on 31.6M tokens of Lean. The `γ` stretch parameter is
  **sequence-length dependent** — §B.5 reparameterises it as `γ = −α/T` and studies `T ∈ {128 … }`
  precisely because the naive constant does not transfer across lengths. SCMD has *two* relevant
  lengths (`Lp = 80` within-slot, 5,248 for cross-attention), so a single `γ` is not obviously
  well-defined; **gated attention has no such parameter and is the safer of the two here.**
- Clipped softmax **failed on the causal model (OPT)** with no explanation. That is one of two
  architectures tried, and the failure is unexplained — a real reason to prefer gated attention.
- Self-attention only. The paper never applies either fix to encoder–decoder cross-attention, which
  is SCMD's `<pad>` surface.

## What it settles for SCMD

1. **It is the mechanism behind F6's `<pad>` residual, and it says the padding is doing a job.**
   A head that wants to not update a token must drive some attention logit to +∞ relative to the
   others; the cheapest target is an always-present, information-free position. **SCMD ships ~2,600
   such positions per example by construction.** So the expected outcome is: the pads become the
   no-op sink, the softmax logits stay finite, and nothing is wrong — which is the benign branch of
   `kobayashi2020attention`'s two-number test.
2. **Therefore: do not mask `<pad>` to −∞ in the decoder's cross-attention without providing another
   escape.** This is the actionable inversion of the obvious instinct. If the pads are removed from
   the softmax (which un-padding does *automatically*), the heads lose the sink and must build one
   out of a real premise slot — and in SCMD a premise slot is a *pointer target*. A manufactured sink
   on a premise slot is R9's logit-competition failure and R2's spurious-selection failure at once.
   **If P4 adopts varlen/un-padded encoding for the throughput reasons in F2, it must add a no-op
   escape at the same time** — the two changes are coupled and shipping only the first is the
   dangerous order.
3. **The escape to add is gated attention, at ≈ `d_model` parameters per layer.** `d = 512` → 512
   extra parameters per attention layer, ~0.01% of the model, no length-dependent hyper-parameter,
   the arm that worked on both the masked and the causal model, and measured at −0.04 MLM ppl (i.e.
   slightly better) on a BERT trained from scratch. It is the cheapest structural insurance in this
   pass. **Pre-register it as a P4 arm on the decoder's cross-attention if and only if the pad-mass
   instrument comes back with a large norm-weighted contribution.**
4. **A second reading, for R8.** The paper's causal chain is *softmax no-op → diverging logits →
   activation outliers → fragile numerics*. SCMD trains bf16 with fp32 masters (`micikevicius2018mixed`,
   `zamirai2021bfloat16`) and clips gradients at 1.0. The max ∞-norm of 735 in vanilla BERT-base is a
   concrete magnitude for what "outlier" means at SCMD's scale; **logging the max activation ∞-norm
   per epoch is a second one-line P4 instrument** and is the same detector `wortsman2023proxies`
   asks for on other grounds.
