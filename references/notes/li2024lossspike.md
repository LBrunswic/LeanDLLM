# li2024lossspike — Loss Spike in Training Neural Networks

Xiaolong Li, Zhi-Qin John Xu, Zhongwang Zhang (Shanghai Jiao Tong University)
arXiv:2305.12133v2 (5 Oct 2024) · fetched 2026-09-18 · `pdf/2305.12133.pdf`

*(Added 2026-09-18, Tier N — P17 round-2, lanes 1 and 2. The one source found that gives a
mechanism for the SHAPE of a loss spike — up fast, down fast, settle — and independently reaches
lane 2's conclusion about λmax from the spike side.)*

## Substantiates

- **A mechanism for the m=30 trace's exact shape.** The first `--trace` smoke run rose 127× over six
  steps (0.199 → 25.302, pre-clip gradient norm 0.37 → 216.11) and fell straight back to 0.562 by
  step 7. This paper's account — training enters a lower-loss-as-sharper region, the loss rises
  exponentially while the landscape is too sharp, and stabilises on finding a flat region — is the
  same clause structure as `lewkowycz2020catapult`'s catapult sentence, reached from the spike side
  rather than the large-LR side, and it additionally explains the *descent* as low-frequency-driven.
- **It reaches lane 2's conclusion independently**, which is what makes lane 2 a convergence rather
  than one dissenting paper: "λmax is a good measure of sharpness but not a good measure for
  generalization". That is `kaur2023maxhessian`'s result arrived at from loss-spike dynamics.
- **It is a caution against reading a spike as damage.** Phase 0c recorded m=30 completing with zero
  non-finite steps and held-out loss falling after the jump (0.565220 → 0.545565 → 0.532755); this
  paper's spikes are likewise transients a run survives, and it reports them facilitating
  condensation rather than destroying the run.

## Verified quotes

> "When the training enters a region with a lower-loss-as-sharper (LLAS) structure, the training
> becomes unstable, and the loss exponentially increases once the loss landscape is too sharp,
> resulting in the rapid ascent of the loss spike. The training stabilizes when it finds a flat
> region." — Abstract

> "From a frequency perspective, we explain the rapid descent in loss as being primarily influenced
> by low-frequency components." — Abstract

> "We suggest that" — Abstract

> "is a good measure of sharpness but not a good measure for generalization." — Abstract

> "we experimentally observe that loss spikes can facilitate condensation, causing input weights to
> evolve towards the same direction." — Abstract

## Caveats

- **Preprint, not a refereed venue as of this note** (v2, October 2024). Held for the mechanism.
- Experiments are small: synthetic regression targets, small fully-connected networks and small
  transformers, chosen so the frequency decomposition and the condensation measurement are
  tractable. Nothing at SCMD's scale, nothing under data repetition, and nothing with AdamW's
  preconditioner in the stability argument.
- The λmax quote is split across two fragments above because `pdftotext` renders the symbol
  `λmax` between them; the surrounding prose is what is checked.
- The condensation↔λmax link the paper reports is explicitly a correlation ("a correlation (similar
  trend)"), and the paper says so; nothing here is used to license a causal reading.

Quotes re-derive with: `pdftotext -q references/pdf/2305.12133.pdf - | grep -n '<phrase>'`.
