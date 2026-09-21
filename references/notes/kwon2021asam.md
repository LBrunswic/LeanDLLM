# kwon2021asam — ASAM: Adaptive Sharpness-Aware Minimization for Scale-Invariant Learning of Deep Neural Networks

Jungmin Kwon, Jeongseop Kim, Hyunseo Park, In Kwon Choi (Samsung Research)
ICML 2021 · arXiv:2102.11600 · fetched 2026-09-16 · `pdf/2102.11600.pdf`

*(Added 2026-09-16 with Tier K.)*

## Substantiates
- **P17's `sam_adaptive` switch.** SAM's sharpness is measured in a fixed-radius ball, so it changes
  under parameter re-scalings that leave the loss unchanged; ASAM scales the ball by the parameter
  magnitudes. Relevant because SCMD's pre-norm transformer has exactly such re-scaling symmetries
  (a linear layer followed by a normalisation).

## Verified quotes

> "sharpness defined in a rigid region with a fixed radius, has a drawback in sensitivity to
> parameter re-scaling which leaves the loss unaffected, leading to weakening of the connection
> between sharpness and generalization gap." — Abstract

> "In this paper, we introduce the concept of adaptive sharpness which is scale-invariant and propose
> the corresponding generalization bound." — Abstract

## Scale validated at
CIFAR-10/100 (ResNet, WRN, PyramidNet), ImageNet ResNet-50, and a Transformer on IWSLT'14 De→En
machine translation — the one sequence-to-sequence arm.

## Relevance to SCMD P17
- ASAM's `ρ` is on a different scale from SAM's (0.5 on CIFAR-10 and 1.0 on CIFAR-100, against SAM's 0.05), so a SAM `ρ`
  cannot be reused when `sam_adaptive` is flipped; the P17 arm must carry its own grid.
- The IWSLT Transformer is the closest setting here to SCMD's encoder-decoder, at a far smaller data
  repetition count.

Quotes re-derive with: `pdftotext -q references/pdf/2102.11600.pdf - | grep -n '<phrase>'`.
