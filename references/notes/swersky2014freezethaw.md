# swersky2014freezethaw — Freeze-Thaw Bayesian Optimization

Kevin Swersky and Jasper Snoek and Ryan Prescott Adams
arXiv preprint · arXiv:1406.3896 · fetched 2026-08-09 · `pdf/1406.3896.pdf`

## Substantiates
- **What to do with 32 checkpoints already on disk.** `tests/fixtures/heldout_curves.json` holds a
  scored curve per arm; freeze-thaw is the method that treats a partially-observed learning curve as
  something to *extrapolate* rather than to threshold. That is the difference between stopping an arm
  and predicting where it would have landed.

## Verified quotes

> "Each row represents a learning curve that is drawn from an independent GP prior, conditioned
> on its mean." — §1

## Caveats

**Weakest transfer in this tier and it is flagged rather than hidden.** Its GP prior over
exponentially-decaying curves is fitted to convex-ish training curves; SCMD's held-out curve is
non-monotone (both arms turn and rise), which is outside the prior's shape. Held as the named method
for curve extrapolation, not as a recipe.
