# phunyaphibarn2024largecatapults — Gradient Descent with Polyak's Momentum Finds Flatter Minima via Large Catapults

Prin Phunyaphibarn, Junghyun Lee, Bohan Wang, Huishuai Zhang, Chulhee Yun
(KAIST · USTC · Microsoft Research Asia)
arXiv:2311.15051v3 (29 May 2024) · fetched 2026-09-18 · `pdf/2311.15051.pdf`

*(Added 2026-09-18, Tier N — P17 round-2, lanes 1 and 2. The one Tier-M-adjacent source that
measures catapults under MOMENTUM, which every SCMD optimiser has and no paper in Tier M does.)*

## Substantiates

- **Closes a gap Tier M leaves open by construction.** `lewkowycz2020catapult`,
  `zhu2023quadraticcatapult` and `zhu2024catapultssgd` all study GD or plain SGD. SCMD trains with
  AdamW at `beta1 = 0.9`, i.e. with momentum, and `cohen2022adaptive`'s `38/η` threshold is stated
  *for* `beta1 = 0.9` precisely because momentum changes the stability constant. This paper is the
  empirical bridge for the momentum half: it reports that momentum makes catapults LARGER, not
  smaller, which is the direction that makes SCMD's 127× m=30 transient less surprising than it
  looks against the full-batch literature's excursions.
- **It supplies the mechanism Phase 0e cannot measure, named**: momentum "prolonging" the
  self-stabilization effect. Phase 0f (endpoint sharpness) is the pass that could test this on SCMD's
  surface; `lr_branches.py` saves no endpoint weights, so today it is a hypothesis with a citation
  and not a measurement.
- **It states the flatness payoff as the paper's own headline**, which is what makes it a
  falsifiable claim for lane 2 rather than a decoration: catapults drive iterates "towards much
  flatter minima". SCMD's own held-out loss rises monotonically with the multiplier (0.238742 at
  m=0.3 to 0.532755 at m=30), so if this paper's flatness claim holds on our surface it is a claim
  about curvature that does NOT cash out as held-out loss here.

## Verified quotes

> "In this work, we empirically show that for linear diagonal networks and nonlinear neural networks,
> momentum gradient descent with a large learning rate displays large catapults, driving the iterates
> towards much flatter minima than those found by gradient descent." — Abstract

> "We hypothesize that the large catapult is caused by momentum “prolonging" the self-stabilization
> effect" — Abstract

> "We provide theoretical and empirical support for our hypothesis in a simple toy example and
> empirical evidence supporting our hypothesis for linear diagonal networks." — Abstract

## Caveats

- **Polyak momentum on GD, not Adam.** Adam's momentum sits inside a per-coordinate preconditioner;
  nothing here measures that combination, and the paper's thresholds are full-batch.
- **The theory is for linear diagonal networks and a toy example**; the nonlinear evidence is
  empirical and vision-scale. Scale validated at: linear diagonal networks, a two-layer network, and
  small vision architectures. Nothing at 47M encoder-decoder, nothing masked-diffusion, nothing under
  data repetition.
- The paper's own hedging is explicit — "We hypothesize", "empirical evidence supporting our
  hypothesis" — and this note carries it forward rather than reporting the mechanism as settled.

Quotes re-derive with: `pdftotext -q references/pdf/2311.15051.pdf - | grep -n '<phrase>'`.
