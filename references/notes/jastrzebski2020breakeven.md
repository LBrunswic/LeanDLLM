# jastrzebski2020breakeven — The Break-Even Point on Optimization Trajectories of Deep Neural Networks

Stanisław Jastrzębski, Maciej Szymczak, Stanislav Fort, Devansh Arpit, Jacek Tabor, Kyunghyun Cho,
Krzysztof Geras (NYU · Jagiellonian · Stanford · Salesforce · FAIR)
ICLR 2020 · arXiv:2002.09572 · fetched 2026-09-18 · `pdf/2002.09572.pdf`

*(Added 2026-09-18, Tier N — P17 round-2 literature review, lane 1: catapults and instability from a
MID-TRAINING checkpoint. Every Tier M threshold is stated at initialisation; SCMD's branches start
from epoch-10 and epoch-49 AdamW checkpoints, and this is the paper that says what that changes.)*

## Substantiates

- **The clearest statement in the library that WHEN in training a learning rate acts is itself a
  variable.** Phase 0e's run D re-runs the same multiplier ladder at `@26380` (epoch 10) against
  `@131900` (epoch 49), and its pre-registered prediction 5 is that the onset multiplier differs
  between the two. This paper is the mechanism that makes that prediction non-trivial rather than a
  guess: SGD's early hyperparameters set the curvature and gradient-covariance conditioning that the
  whole remaining trajectory inherits, so two checkpoints of one run are not two draws of the same
  experiment.
- **It names the same instability quantity Phase 0b/0c measure, with the same threshold shape.** Its
  break-even point is where optimisation stops being stable along the top Hessian eigendirection,
  reached at `λ1H = 2/η` in the full-batch limit — `cohen2021eos`'s constant, arrived at
  independently and two years earlier, and the quantity `cohen2022adaptive` generalises to Adam's
  `38/η` that Phase 0b's SLQ threshold reads against.
- **Its two conjectures are directional predictions about our own grid.** Conjecture 1 says the
  maximum attained `λ1H` and `λ1K` are *smaller* for a larger learning rate. Phase 0c measured m=30's
  replica spread BELOW the continuous prediction (`S/m` 3899.7649 at t=9000 against a 2950–3230
  plateau) rather than above — the sign this conjecture predicts, arrived at through a completely
  different statistic.

## Verified quotes

> "We argue for the existence of the “break-even" point on this trajectory, beyond which the
> curvature of the loss surface and noise in the gradient are implicitly regularized by SGD." —
> Abstract

> "In particular, we demonstrate on multiple classification tasks that using a large learning rate in
> the initial phase of training reduces the variance of the gradient, and improves the conditioning
> of the covariance of gradients." — Abstract

> "In short, our work shows that key properties of the loss surface are strongly influenced by SGD in
> the early phase of training." — Abstract

> "Conjecture 1 (Variance reduction effect of SGD). Along the SGD trajectory, the maximum attained
> values of" — §3

## Caveats

- **Multiple classification tasks, not language modelling**: ResNets and VGG-style networks on
  CIFAR-10/100 and a small LSTM; plain SGD and SGD with momentum, not Adam. The result is about the
  *early phase* of a from-scratch run, which is not the regime SCMD's branches live in — it is cited
  for the principle that the trajectory carries its early hyperparameters forward, not for a number.
- The paper's own framing is about generalisation ("studying the impact of the identified effects on
  generalization is a promising future direction"); SCMD makes no generalisation claim from it, and
  lane 2 of this round records why a flatness→generalisation step should not be taken.
- The break-even argument runs through Assumptions 1–4 on the co-linearity and growth of the top
  eigenvectors of `H` and `K`. Phase 0's own curvature diagnostics found the naive power-iteration
  estimate of `λ_max` unreliable (S jumping 16.7 → 2.2 → 8.9 across adjacent checkpoints), so SCMD
  cannot currently test those assumptions on its own surface.

Quotes re-derive with: `pdftotext -q references/pdf/2002.09572.pdf - | grep -n '<phrase>'`.
