# kalra2024warmup — Why Warmup the Learning Rate? Underlying Mechanisms and Improvements

Dayal Singh Kalra, Maissam Barkeshli (University of Maryland)
NeurIPS 2024 · arXiv:2406.09405 · fetched 2026-09-16 · `pdf/2406.09405.pdf`

*(Added 2026-09-16 with Tier K.)*

## Substantiates
- **Reading P17's early checkpoints.** Warmup's benefit is that it lets the network tolerate a larger
  target LR by moving it into better-conditioned regions; for Adam the controlling quantity is the
  **preconditioned sharpness**, which typically starts high. A D4 sharpness measured inside or just
  after warmup is therefore measuring warmup, not the run's stable-phase regime.
- **Adam's instabilities are retained in its memory** — an early spike can degrade the run long
  after it passes, which is the risk a larger-LR arm carries.

## Verified quotes

> "benefit of warmup arises from allowing the network to tolerate larger ηtrgt by forcing the network
> to more well-conditioned areas of the loss landscape." — Abstract

> "We then investigate Adam in detail, and show that the underlying mechanisms of warmup are similar
> to the SGD case, but with sharpness replaced by a preconditioned sharpness (the top eigenvalue of
> the pre-conditioned Hessian, defined below)" — §1

> "the pre-conditioned sharpness typically starts off at high values (even in the large batch case),
> causing considerable instabilities at high learning rates. Such instabilities, which may be retained
> in Adam's memory, can result in performance degradation and even training failures." — §1

## Scale validated at
FCNs, ResNets/WRNs and Transformers on CIFAR-10, CIFAR-100, TinyImageNet and WikiText, SGD and Adam,
under standard and µP parameterisations. Small models; the language arm is WikiText-scale.

## Relevance to SCMD P17
- Complements `cohen2022adaptive`, which shows warmup pushing the preconditioned sharpness down on a
  WMT Transformer. Together they say D4 must be read after warmup has ended and in the stable phase.
- The paper's GI-Adam (initialising `v` to avoid warmup) is not a P17 lever and is not adopted.

Quotes re-derive with: `pdftotext -q references/pdf/2406.09405.pdf - | grep -n '<phrase>'`.
