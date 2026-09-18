# chen2021anomalousdiffusion — Anomalous diffusion dynamics of learning in deep neural networks

Guozhang Chen, Cheng Kevin Qu, Pulin Gong (School of Physics, University of Sydney)
Neural Networks (2022) · arXiv:2009.10588v2 (25 Jul 2021) · fetched 2026-09-18 ·
`pdf/2009.10588.pdf`

*(Added 2026-09-18, Tier N — P17 round-2, lane 5. The companion to `kunin2023limitingdynamics`:
same phenomenon, measured as a time-averaged MSD with an explicit exponent that MOVES through
training, and with an explicit claim about learning-rate dependence that Phase 0c can be read
against.)*

## Substantiates

- **It reports the exponent's trajectory, which is the thing Phase 0c could not find.** Its account
  is superdiffusion early, attenuating gradually, becoming subdiffusion at long times as a solution
  is approached. SCMD measured `beta_S` at 0.85–1.04 with NO trend in SDE-time out to `t = 10^4`, and
  `gammaD` rising only mildly within a branch (1.0915 → 1.1917 → 1.3676 at m=1). Read against this
  paper, SCMD's branches sit in the crossover band rather than at either end — neither the early
  superdiffusive phase nor the late subdiffusive one — which is a sharper statement of "no classical
  regime in reach" than the null alone.
- **Its insensitivity claim is the literature's version of SCMD's collapse.** This paper reports the
  dynamics happening ubiquitously across network types and being insensitive to batch size and
  learning rate. Phase 0c measured `S = m * g(t)`: once time is measured in SDE-time `t = m*n`, the
  spread statistic is one curve across multipliers spanning 100x. A learning-rate-insensitive
  diffusion law is what both statements describe.
- **It names the landscape mechanism** — interactions between SGD and fractal-like regions of the
  loss landscape, with intermittent big jumps — which is a candidate account of the m=30 breakdown
  that is NOT the catapult account, and therefore a competing hypothesis Phase 0e's traces can
  distinguish: a big jump with no systematic rise-and-recover is this paper's mechanism, a rise that
  recovers is `lewkowycz2020catapult`'s.

## Verified quotes

> "We find that the SGD exhibits rich, complex dynamics when navigating through the loss landscape;
> initially, the SGD exhibits anomalous superdiffusion, which attenuates gradually and changes to
> subdiffusion at long times when approaching a solution." — Abstract

> "Such learning dynamics happen ubiquitously in different DNNs types such as ResNet and VGG-like
> networks and are insensitive to batch size and learning rate." — Abstract

> "The anomalous superdiffusion process during the initial learning phase indicates that the motion
> of SGD along the loss landscape possesses intermittent, big jumps; this non-equilibrium property
> enables the SGD to escape from sharp local minima." — Abstract

> "we find that such superdiffusive learning dynamics are due to the interactions of the SGD and the
> fractal-like regions of the loss landscape." — Abstract

## Caveats

- **Vision only** (ResNet and VGG-like networks on image classification), plain SGD, single-pass.
- **The statistic is a TIME-AVERAGED MSD over lag times within a window**, not SCMD's
  distance-from-branch-point: the paper says explicitly that the no-averaged version was too noisy to
  characterise the process. SCMD's `D` is the no-averaged quantity, and its usable signal comes from
  replica averaging instead — a different route to the same smoothing, and a reason the exponents are
  comparable in kind but not identical in definition.
- **"Insensitive to learning rate" is a claim about the exponent, not about where the trajectory
  ends.** SCMD measured held-out loss varying strongly with the multiplier (0.238742 at m=0.3 to
  0.532755 at m=30) while the spread statistic collapsed — the two are not in tension, and this note
  records the distinction rather than letting the insensitivity claim read as "the multiplier does
  not matter".

Quotes re-derive with: `pdftotext -q references/pdf/2009.10588.pdf - | grep -n '<phrase>'`.
