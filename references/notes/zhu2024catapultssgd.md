# zhu2024catapultssgd — Catapults in SGD: spikes in the training loss and their impact on generalization through feature learning

Libin Zhu, Chaoyue Liu, Adityanarayanan Radhakrishnan, Mikhail Belkin
ICML 2024 · arXiv:2306.04815 · fetched 2026-09-18 · `pdf/2306.04815.pdf`

*(Added 2026-09-18 with Phase 0e. `lewkowycz2020catapult` establishes the catapult for full-batch
GD; this is the paper that says the loss SPIKES routinely seen in mini-batch SGD are the same
object — which is the step SCMD needs, because every P17 branch is mini-batch.)*

## Substantiates

- **The bridge from full-batch theory to what SCMD actually runs.** Phase 0e's branches are
  mini-batch AdamW, not full-batch GD. This paper's central empirical claim is that SGD's training
  loss spikes *are* catapults, so a spike in a P17 trace is evidence of the same phenomenon rather
  than a loose analogy.
- **Catapults live in a low-dimensional top-eigenvector subspace**, which is why a spectral measure
  can miss them: Phase 0b's SLQ found negligible spectral *mass* above the Adam cutoff while a few
  isolated eigenvalues sat far above it. A phenomenon confined to a handful of top directions is
  exactly what a mass-weighted statistic averages away — the same shape of error as the loss mean
  that hid the transient.
- **Smaller batches produce MORE catapults.** SCMD trains at batch 64, small by the standards of
  every paper in this tier, so the phenomenon should be *more* available here, not less.

## Verified quotes

> "In this paper, we first present an explanation regarding the common occurrence of spikes in the
> training loss when neural networks are trained with stochastic gradient descent (SGD)."

> "evidence that the spikes in the training loss of SGD are “catapults”, an optimization phenomenon
> originally observed in GD with large learning rates"

## Caveats

- Its generalization claim runs through **AGOP alignment and feature learning**, measured on vision
  and tabular tasks. SCMD makes no AGOP measurement and Phase 0e claims nothing about
  generalization — only about whether the transient exists and where its threshold sits.
- "Catapults improve generalization" is emphatically **not** licence to train SCMD in the catapult
  phase. Phase 0c measured held-out loss rising monotonically with the multiplier (0.239 at m=0.3,
  0.533 at m=30); nothing here contradicts that, and the two claims live at different horizons.

Quotes re-derive with: `pdftotext -q references/pdf/2306.04815.pdf - | tr '\n' ' ' | grep -o '<phrase>'`.
