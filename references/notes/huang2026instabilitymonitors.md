# huang2026instabilitymonitors — Mechanism-Driven Monitors for Preemptive Detection of LLM Training Instability

Ruixuan Huang, Hantao Huang, Yifan Huang, Ansheng You (HKUST · independent)
arXiv:2606.28116v2 (27 Jul 2026) · fetched 2026-09-18 · `pdf/2606.28116.pdf`

*(Added 2026-09-18, Tier N — P17 round-2, lane 1. Added for the INSTRUMENT half of the catapult
finding: `doc/p17-catapult.md` §2's lesson that "a mean is the wrong summary for a transient" has a
literature, and this is it.)*

## Substantiates

- **The repo's own instrument finding, stated as a general result.** Phase 0b and 0c could not have
  detected a catapult if every branch had one: `lr_branches.py` computed the per-step loss and stored
  only `train_loss_mean_since_last`, a mean over 100–1000 steps, discarding the `loss`,
  `grad_norm_preclip` and `clipped` that `StepOutcome` already carried on every step. This paper says
  the same thing about the same three quantities — loss, gradient norms and weight norms are the
  *most delayed* indicators — and it says it about frontier-scale runs where the cost of the delay is
  thousands of steps of wasted accelerator time.
- **It is the precedent for a monitor derived from a MECHANISM rather than from a curve.** P17's own
  instrument programme (`grad_diagnostics.py`'s D1–D7, the SLQ pass, the branch-replica spread
  statistic) is the same move: measure the channel a lever can act through, instead of watching the
  loss and inferring. This is the closest published statement of that methodology found in the
  round-2 search.
- **It bounds what a divergence guard can promise.** Phase 0c's m=30 branch ran to completion with
  zero non-finite steps, so `TrainingDiverged` had nothing to catch — a run can be in an abnormal
  dynamical state while every global statistic looks ordinary, which is exactly this paper's premise.

## Verified quotes

> "After a numerical or a hyperparameter fault has already destabilized the training dynamics, it may
> continue for thousands of steps while loss and gradient norms still appear normal." — Abstract

> "We study mechanism-driven detection of training instability by deriving internal monitors from the
> functional role of each critical module and from the earliest computational sites where failures
> are expected to produce measurable signatures." — Abstract

> "Current training stability monitoring mainly relies on global training curves and symptom-level
> indicators. Loss, gradient norms, and weight norms are the most delayed indicators." — §1

## Caveats

- **Recent preprint (June/July 2026), not at a refereed venue as of this note.** Held for the
  methodological point and for the "delayed indicators" statement, not for its specific monitors.
- **Its monitors are for modules SCMD does not have**: low-precision flash attention's QK bilinear
  spectral entropy, and MoE router indicators. SCMD runs bf16 with a FlexAttention cross-attention
  mask and no MoE, so none of the instruments transfers as written.
- **Its failures are injected faults at frontier scale** — thousands of accelerators, 100B+
  parameters, trillions of tokens. A catapult at m=30 on a 47M model is not a fault; it is a response
  to a deliberately raised step size. The transferable claim is about what a mean-over-steps can and
  cannot see, not about what causes instability.

Quotes re-derive with: `pdftotext -q references/pdf/2606.28116.pdf - | grep -n '<phrase>'`.
