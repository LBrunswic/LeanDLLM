# lewkowycz2020catapult — The large learning rate phase of deep learning: the catapult mechanism

Aitor Lewkowycz, Yasaman Bahri, Ethan Dyer, Jascha Sohl-Dickstein, Guy Gur-Ari (Google)
arXiv:2003.02218 · fetched 2026-09-18 · `pdf/2003.02218.pdf`

*(Added 2026-09-18 with Phase 0e. Phase 0c found the SDE collapse breaking between m=10 and m=30
with zero non-finite steps and a loss that jumps then falls — and this paper describes exactly that
as a named phase, so the question became whether SCMD had found something new or re-found this.)*

## Substantiates

- **The hypothesis Phase 0e tests, in the paper's own words.** Its three-phase picture — lazy,
  catapult, divergent — predicts precisely what Phase 0c saw at m=30 and precisely what it did NOT
  see: the loss grows *and then converges*, rather than loss and parameters diverging together.
  SCMD's m=30 branch ran to completion with zero non-finite steps, loss 0.565 → 0.546 → 0.533.
- **Why the replicas diffuse LESS than the continuous description predicts at m=30.** If curvature
  drops and the trajectory settles in a flatter region, `S/m` should fall below the plateau — which
  is the direction of the measured 1800 against 2950–3230, and is not what "more noise at higher
  LR" would give.
- **The phase structure is a prediction about ORDER, which is what makes Phase 0e falsifiable**:
  lazy below a threshold, catapult above it, divergent above a second. A breakdown with no loss
  rise, or a rise that never recovers, refutes the catapult reading rather than confirming it.

## Verified quotes

> "In the catapult phase, the loss initially grows, while the weight norm and curvature decrease.
> Once the curvature is low enough, optimization converges. In the divergent phase, both the loss
> and parameter magnitudes diverge."

> "In the catapult phase, the kernel at the end of training is smaller by an order n0 amount
> compared with its value at initialization. The kernel provides a local measure of the loss
> curvature. Therefore, the minima that SGD finds in the catapult phase are flatter than those it
> finds in the lazy phase."

> "The networks exhibit sharply distinct behaviors at small and large learning rates. The two
> regimes are separated by a phase transition." — Abstract

## Caveats

- **The solvable model is a wide network under GD with squared loss**, and the empirical arms are
  vision-scale. SCMD is a 47M encoder-decoder under a masked-diffusion objective with AdamW. The
  transfer is a hypothesis Phase 0e tests, not an inherited result.
- **Curvature is the mechanism and Phase 0e does not measure it.** The loss and gradient-norm
  traces are the catapult's *signature*; the defining claims (curvature drops, endpoint flatter)
  need the Hessian at the branch endpoint, which `lr_branches.py` does not save. No sharpness claim
  is made from Phase 0e.
- Its thresholds are stated for GD (`2/η`-style bounds). For an adaptive optimiser the analogue is
  `cohen2022adaptive`'s preconditioned sharpness at `38/η`, which is what SCMD's SLQ pass already
  reads against — see that note for the bridge.

Quotes re-derive with: `pdftotext -q references/pdf/2003.02218.pdf - | tr '\n' ' ' | grep -o '<phrase>'`.
