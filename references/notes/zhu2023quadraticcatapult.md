# zhu2023quadraticcatapult — Quadratic models for understanding catapult dynamics of neural networks

Libin Zhu, Chaoyue Liu, Adityanarayanan Radhakrishnan, Mikhail Belkin
arXiv:2205.11787 · fetched 2026-09-18 · `pdf/2205.11787.pdf`

*(Added 2026-09-18 with Phase 0e. Held for one thing the other two do not give cleanly: the phase
boundaries as NAMED thresholds, which is what turns "is this a catapult" into a measurable
prediction about where it starts.)*

## Substantiates

- **The three-phase structure with explicit thresholds** — monotone convergence below `ηcrit`,
  catapult between `ηcrit` and `ηmax`, divergence above `ηmax`. That is the shape Phase 0e's ladder
  is built to traverse, and the reason the design brackets from *both* sides (m=6 upward for onset,
  m=360 downward for divergence) rather than only hunting the onset.
- **A linear model has no catapult phase at all; a quadratic one does.** The catapult is therefore a
  genuinely non-linear effect, not an artifact of the step size in a locally-linear picture — which
  matters for SCMD because the SDE/collapse description that held to m=10 *is* a locally-linear
  picture, and its breakdown at m=30 is exactly where a non-linear effect should appear.

## Verified quotes

> "there exists a critical learning rate, ηcrit , such that the loss converges monotonically if and
> only if the learning rate is smaller than ηcrit"

> "quadratic models Eq. (3)) can additionally observe a catapult phase when ηcrit < η < ηmax ."

> "We then empirically show that the behaviour of neural quadratic models parallels that of neural
> networks in generalization, especially in the catapult phase regime."

## Caveats

- `ηcrit ≈ 2/‖∇f(w0;x)‖²` is derived for a quadratic/wide-network model under squared loss and
  plain GD. **SCMD's optimiser is AdamW**, whose relevant bound is `cohen2022adaptive`'s
  preconditioned `38/η`, so the *numeric* threshold does not transfer — only the ordered structure
  does. Phase 0e measures where SCMD's own thresholds sit rather than importing these.
- Both thresholds are stated at initialisation; SCMD branches from checkpoints at epoch 10 and 49,
  where curvature differs. That difference is the point of Phase 0e's run D, which repeats the
  ladder at the earlier checkpoint to see whether the onset moves.

Quotes re-derive with: `pdftotext -q references/pdf/2205.11787.pdf - | tr '\n' ' ' | grep -o '<phrase>'`.
