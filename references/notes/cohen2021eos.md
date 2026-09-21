# cohen2021eos — Gradient Descent on Neural Networks Typically Occurs at the Edge of Stability

Jeremy M. Cohen, Simran Kaur, Yuanzhi Li, J. Zico Kolter, Ameet Talwalkar (Carnegie Mellon University)
ICLR 2021 · arXiv:2103.00065 · fetched 2026-09-16 · `pdf/2103.00065.pdf`

*(Added 2026-09-16 with Tier K, the P17 pad-overweight / measured-LR / optimiser surface — see
`doc/p16-literature.md` §3. It is the non-adaptive half of the edge-of-stability pair; the Adam
half, which is the one SCMD's AdamW actually runs under, is `cohen2022adaptive`.)*

## Substantiates
- **P17 Phase 0 D4 — "is the step pinned at stability?"** The origin of the claim that full-batch
  gradient descent drives the top Hessian eigenvalue (the *sharpness*) up until it reaches `2/η` and
  then hovers there. If a trained run sits at its stability threshold, raising the LR buys nothing
  and a decay is the lever; if it sits well below, the LR has headroom. That is the decision rule
  P17's D4 reads, stated for GD.
- **Progressive sharpening** — the sharpness rises on its own while below the threshold, so a
  sharpness measured early in training is not the sharpness the run will settle at.

## Verified quotes

> "In this regime, the maximum eigenvalue of the training loss Hessian hovers just above the value
> 2/(step size), and the training loss behaves non-monotonically over short timescales, yet
> consistently decreases over long timescales." — Abstract

> "so long as the sharpness is less than the value 2/η, it tends to continually rise (§3.1). We call
> this phenomenon progressive sharpening." — §1

> "For each step size η, observe that the sharpness rises to 2/η (marked by the horizontal dashed
> line of the appropriate color) and then hovers right at, or just above, this value." — Fig. 1
> caption

> "while the sharpness does not flatline at any value during SGD (as it does during gradient
> descent), the trajectory of the sharpness is heavily influenced by the step size and batch size" — §2

## Scale validated at
Fully-connected nets, VGG and ResNet on CIFAR-10 (often a 5k subset), plus small Transformers; all
**full-batch gradient descent**. No minibatch EoS claim — the paper states the opposite for SGD.

## Relevance to SCMD P17
- SCMD trains with **minibatch AdamW at batch 64**, so neither the full-batch condition nor the
  non-adaptive threshold holds. Cite this entry for the phenomenon and the vocabulary (sharpness,
  progressive sharpening, `2/η`), and `cohen2022adaptive` for the threshold D4 actually compares to.
- The SGD sentence above is the caveat that binds: at small batch the sharpness does *not* flatline,
  it tracks step size and batch size, so D4's "pinned at stability" test has to allow for sitting
  below the threshold for noise reasons rather than for LR-headroom reasons.

Quotes re-derive with: `pdftotext -q references/pdf/2103.00065.pdf - | grep -n '<phrase>'`.
