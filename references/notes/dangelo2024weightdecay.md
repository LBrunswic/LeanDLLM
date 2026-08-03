# dangelo2024weightdecay — Why Do We Need Weight Decay in Modern Deep Learning?

Francesco D'Angelo, Maksym Andriushchenko, Aditya Varre, Nicolas Flammarion
(Theory of Machine Learning Lab, EPFL)
NeurIPS 2024 · arXiv:2310.04415 · fetched 2026-08-03 · `pdf/2310.04415.pdf`

## Substantiates
- **whitepaper §8.1, `wd 0.1`** — the paper that separates weight decay's *three* distinct roles, and
  the only one found that treats the **over-training (multi-epoch) regime and the one-pass LLM
  regime as different problems**. SCMD is the first regime with an LLM-shaped objective.
- **§8.1, `bf16 autocast with fp32 master weights`** — measures weight decay as a **bf16 stability
  mechanism**, which is a role SCMD's spec does not record it as having.

## Verified quotes

> "In this work, we highlight that the role of weight decay in modern deep learning is different from
> its regularization effect studied in classical learning theory. For deep networks on vision tasks
> trained with multipass SGD, we show how weight decay modifies the optimization dynamics enhancing
> the ever-present implicit regularization of SGD via the loss stabilization mechanism. In contrast,
> for large language models trained with nearly one-epoch training, we describe how weight decay
> balances the bias-variance tradeoff in stochastic optimization leading to lower training loss and
> improved training stability." — Abstract

> "weight decay is never useful as an explicit regularizer but instead changes the training dynamics
> in a desirable way." — Abstract

**This is the sentence that decides how SCMD should think about `wd 0.1` under 100 epochs.** SCMD
sits in the *over-training* regime by data repetition but uses an Adam-family optimiser and a
language-model-shaped objective, so neither of the paper's two regimes is exactly SCMD's — and the
paper's own framing says the mechanism differs between them.

> "The training of modern neural networks broadly falls into two regimes: over-training, which
> involves multiple passes through a dataset and necessitates effective regularization strategies to
> avoid overfitting; and under-training, characterized by fewer passes due to large amounts of
> training data and computational constraints (Hoffmann et al., 2022)." — §1

> "In the under-training regime, particularly for LLMs trained with one-pass Adam, we confirm
> experimentally that weight decay does not bring any regularization effect and is simply equivalent
> to a modified ELR." — §1

ELR = effective learning rate. Consistent with `bergsma2025d2z` and `wang2025adamwwd`: in the
one-pass LLM regime, λ is an LR knob in disguise. **What is not established anywhere is which of the
two accounts holds for a masked-diffusion model at 100 epochs**, and that is SCMD's actual question.

> "Instead of the regularization effect, we suggest that the two most crucial effects of WD in the
> under-training" — §3

> "duce this phenomenon at a smaller scale with 124M parameters" — §3

> "in Fig. 6: the final training loss is smaller for λ equal to 0.1 higher starting training loss can
> still be and 0.3 compared to 0." — §3

(the caption of Fig. 6 is interleaved with the body text by `pdftotext`; read straight, the claim is
that at **GPT-2-124M on OpenWebText**, final training loss with λ ∈ {0.1, 0.3} beats λ = 0. The two
mechanisms named are "(1) better optimization of the training loss … (2) prevention of loss
divergences under the bfloat16 weight precision".)

> "Unless mentioned otherwise, we train with AdamW using the default LR 0.0006, a short 400-iteration
> LR warmup, gradient clipping with the ℓ2 -threshold 1.0, and 10× cosine LR decay." — §3

A **400-iteration warmup** at 124M params over 50,000 iterations — 0.8% of the run, and one fifth of
SCMD's absolute 2,000.

> "We emphasize that all these runs use gradient clipping with the" — §3

> "be prevented by reducing the LR, e.g., from 0.001 to 0.0006." — §3

(Fig. 8's caption is interleaved into the paragraph: "*Weight decay prevents divergence for LR 0.001
and enables stable bfloat16 training*", GPT-2-124M on OpenWebText at context length 1024, three
seeds. Gradient clipping at the standard ℓ2 threshold was on in **all** the diverging runs — i.e.
`clip 1.0` did not prevent the divergence that weight decay did.)

> "is to use a higher LR of 0.001 with WD, which enables stable bfloat16 training and yields a better
> final training loss." — §3

**Weight decay buys LR headroom in bf16.** SCMD runs bf16 autocast; if the fp32 master-weight copy
is genuinely fp32 this specific mechanism (bf16 *weight* precision) does not apply, but the
generalisation — that removing λ narrows the stable LR band — does.

> "In this paper, we demonstrate how weight decay, a single hyperparameter, can manifest three
> distinct effects across different training regimes: it offers regularization when combined with
> stochastic noise, improves optimization of the training loss, and guarantees stability in
> low-precision training environments." — §4, Conclusions

> "Techniques such as EMA or fine-tuning work by reducing noise, thereby allowing for the effective
> exploitation of the accumulated hidden regularization." — §4

The one line in this lane that puts **EMA and weight decay on the same axis** — both are noise
reducers. It is an argument that SCMD's `EMA 0.999` and its `wd 0.1` are partially redundant and
should be swept together rather than separately.

## Caveats
- The over-training analysis is **ResNet-18 / ViT with SGD on CIFAR-10 and Tiny-ImageNet**; the
  language-model analysis is **GPT-2-124M with AdamW, one pass, context length reduced to 256 for
  budget**. SCMD is neither: an Adam-family optimiser in a multi-epoch regime with an LM objective.
  The paper's structure implies SCMD's cell of the 2×2 exists and is unmeasured.
- The loss-stabilisation / noise-scale mechanism (`σ_{η,λ}`) is derived for **SGD**, where the noise
  scale is `ηλ`. Adam normalises the update magnitude, which is why the LLM half of the paper uses a
  completely different (bias–variance / ELR) account. Do not carry the SGD mechanism to SCMD.
- The bf16 result concerns **bf16 weights**, not bf16 autocast with fp32 masters. SCMD's spec is the
  safer configuration; this evidence is a reason to keep it, not a reason to expect divergence.
- No masked/diffusion objective, no encoder–decoder, no pointer head, no downstream metric beyond
  loss and test error.
