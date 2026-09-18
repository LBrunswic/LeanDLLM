# tissue2024annealing — Scaling Law with Learning Rate Annealing

Howe Tissue, Venus Wang, Lu Wang
arXiv:2408.11029v2 (24 Oct 2024) · fetched 2026-09-18 · `pdf/2408.11029.pdf`

*(Added 2026-09-18, Tier N — P17 round-2, lane 3. The same programme as `luo2025multipower`, reached
independently and with a simpler closed form; kept because the two agree on the decomposition and
disagree on nothing SCMD would act on.)*

## Substantiates

- **It separates the two things a schedule does, in one equation.** `L(s) = L0 + A · S1^(-alpha) -
  C · S2`, where `S1` is the area under the LR curve and `S2` the LR annealing area. That is the same
  split `luo2025multipower` reaches by a different route, and it is the literature's form of the
  distinction Phase 0c measured empirically on SCMD's trajectory: steps at a fixed eta buy a
  power-law amount (and at m=1, after epoch 49, essentially none), while lowering eta buys a separate
  term.
- **It is the cheapest published route to a schedule decision**: fit one or two training curves,
  then predict the loss at any step under any scheduler. For a project whose two earliest LR sweeps
  were retired for a schedule-truncation defect, a method that needs one or two curves and no new
  sweep is the relevant cost point.
- **It is the "per-step, not per-run" reframing.** Chinchilla-style laws use one final loss per run;
  this describes the full curve at each step. That is the same methodological move as P17's own
  instrument lesson — read the series, not the endpoint summary.

## Verified quotes

> "We find that the cross-entropy loss curves of neural language models empirically adhere to a
> scaling law with learning rate (LR) annealing over training steps" — Abstract

> "This formulation takes into account two factors: (1) power-law scaling over data size, and (2) the
> additional loss reduction during LR annealing. Therefore, this formulation can describe the full
> loss curve at each step, rather than the single loss point at the end of training." — Abstract

> "Applying the scaling law with LR annealing and fitting only one or two training curves, we can
> accurately predict the loss at any given step across any learning rate scheduler" — Abstract

## Caveats

- **Preprint (August/October 2024), not a refereed venue as of this note.**
- **Single-pass AR language modelling** at the scales its experiments cover; the "power-law scaling
  over data size" term presumes fresh data, which is the assumption SCMD's ~100 epochs break. The
  library's own repeated-data entries (`muennighoff2023scaling`, `xue2023repeat`,
  `chen2026augmentation`) are what bound that.
- The equation above is transcribed from the abstract rather than block-quoted, because `pdftotext`
  renders the displayed formula with its sub/superscripts flattened; only the surrounding prose is
  checkable, and this note quotes only that prose.
- Overlaps `luo2025multipower` substantially. Both are held because they are independent fits of the
  same decomposition and neither is refereed at the same venue; agreement between them is the
  evidence, not either one alone.

Quotes re-derive with: `pdftotext -q references/pdf/2408.11029.pdf - | grep -n '<phrase>'`.
