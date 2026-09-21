# malladi2022adamsde — On the SDEs and Scaling Rules for Adaptive Gradient Algorithms

Sadhika Malladi, Kaifeng Lyu, Abhishek Panigrahi, Sanjeev Arora (Princeton University)
NeurIPS 2022 · arXiv:2205.10287 · fetched 2026-09-16 · `pdf/2205.10287.pdf`

*(Added 2026-09-16 with Tier K.)*

## Substantiates
- **P17's κ-batch Phase-2 arm.** The square-root scaling rule for Adam, derived from an SDE
  approximation: when batch size goes `B → κB`, use `η' = η√κ`, `β1' = 1 − κ(1 − β1)`,
  `β2' = 1 − κ(1 − β2)`, `ε' = ε/√κ` (Definition 5.2). The `β` and `ε` adjustments are the part
  usually dropped when only the LR is scaled.
- **Why SGD's rule is linear and Adam's is not** — the noise-covariance argument quoted below.

## Verified quotes

> "A key practical result is the derivation of a square root scaling rule to adjust the optimization
> hyperparameters of RMSprop and Adam when changing batch size, and its empirical validation in deep
> learning settings." — Abstract

> "since scaling batch size by factor κ scales the noise covariance by 1/κ, which can be canceled by
> scaling η by κ as well" — §2.2 (the SGD linear rule)

> "The SDE approximations in Definitions 4.1 and 4.4 motivate scaling rules for how to adjust the
> optimization hyperparameters when changing the batch size." — §5

(Definition 5.2's formulae are split across lines by `pdftotext` — `η′ = η√κ, β1′ = 1 − κ(1 − β1),
β2′ = 1 − κ(1 − β2), ε′ = ε/√κ` — and are restated above rather than quoted.)

## Scale validated at
VGG-16 and ResNet-50 on CIFAR-10, ResNet-50 on ImageNet, RoBERTa-large pretraining on Wiki + Books, and
a 12-layer GPT on WikiText-103; baselines around batch 256 with gaps of at most ~3% across scaled batch sizes in
the vision appendices. The SDE is a small-LR limit and the paper states its validity conditions.

## Relevance to SCMD P17
- D2's admission threshold (`B_simple ≥ 4 × 64`) decides whether there is batch headroom at all; this
  rule decides what to change **with** the batch so the trajectory is comparable. At SCMD's `β2 = 0.95`,
  κ = 4 gives `β2' = 0.80`, a large change that the arm must carry explicitly.
- The rule preserves the SDE, not the final loss; it is a way to change batch without re-tuning, and
  says nothing about whether a larger batch is better under 100× repetition.

Quotes re-derive with: `pdftotext -q references/pdf/2205.10287.pdf - | grep -n '<phrase>'`.
