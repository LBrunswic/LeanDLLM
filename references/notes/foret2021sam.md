# foret2021sam — Sharpness-Aware Minimization for Efficiently Improving Generalization

Pierre Foret, Ariel Kleiner, Hossein Mobahi, Behnam Neyshabur (Google Research · Blueshift, Alphabet)
ICLR 2021 · arXiv:2010.01412 · fetched 2026-09-16 · `pdf/2010.01412.pdf`

*(Added 2026-09-16 with Tier K.)*

## Substantiates
- **P17's `sam_rho` arm** (`Trainer.run_step`): perturb along the normalised gradient by `ρ`,
  recompute the gradient there, step from the original weights. The house implementation follows
  this paper and doubles the compute per step, as the paper states.
- **The one hyperparameter and its grid** — `ρ` tuned over {0.01, 0.02, 0.05, 0.1, 0.2, 0.5}.

## Verified quotes

> "we introduce a novel, effective procedure for instead simultaneously minimizing loss value and
> loss sharpness. In particular, our procedure, Sharpness-Aware Minimization (SAM), seeks parameters
> that lie in neighborhoods having uniformly low loss" — Abstract

> "SAM has a single hyperparameter ρ (the neighborhood size), which we tune via a grid search over" — §3.1

> "As each SAM weight update requires two backpropagation operations (one to compute" — §3.1

## Scale validated at
Image classification (CIFAR-10/100, ImageNet, WideResNets, PyramidNets, EfficientNet fine-tuning)
and label-noise benchmarks. No language modelling; `bahri2022samlm` is the LM follow-up.

## Relevance to SCMD P17
- Admitted only on a measured trigger ("a growing train sharpness gap", D7/D4). The 2× step cost is
  the reason it is a Phase-2 candidate rather than a default: at the pilot's measured step time it
  roughly halves epochs per day.
- m-sharpness (perturbing per micro-batch) is part of the paper's recipe; SCMD perturbs on the full
  **accumulated** gradient and replays the same micro-batches, which is a deliberate difference to
  record when comparing `ρ` values across implementations.

Quotes re-derive with: `pdftotext -q references/pdf/2010.01412.pdf - | grep -n '<phrase>'`.
