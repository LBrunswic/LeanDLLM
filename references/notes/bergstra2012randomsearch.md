# bergstra2012randomsearch — Random Search for Hyper-Parameter Optimization

James Bergstra and Yoshua Bengio
JMLR 13 (2012) 281--305 · JMLR — **NO_PDF** · quotes read from the public JMLR copy on 2026-08-09

## Substantiates
- **`tools/sweep.py`'s `BATCHES` shape.** Every batch this project has defined is a *coordinate*
  sweep: one axis varied, the rest held at their shipped values. This paper is the reason that is the
  wrong default. Random search wins precisely when few of the axes matter and you do not know which —
  a grid spends its budget resolving axes that turn out to be flat, while random search gets a fresh
  value on *every* axis in every trial.
- **`plan/P14-tuning/objective.md`'s axis grouping.** The paper's mechanism, low effective
  dimensionality, is why grouping axes by *where their effect lives* is not merely a scheduling
  convenience: the flat axes are budget the search never gets back.

## Verified quotes

> "This paper shows empirically and theoretically that randomly chosen trials are more efficient
> for hyper-parameter optimization than trials on a grid." — Abstract

> "In this work we show that random search is more efficient than grid search in high-
> dimensional spaces because functions Ψ of interest have a low effective dimensionality;
> essentially, Ψ of interest are more sensitive to changes in some dimensions than others
> (Caflisch et al., 1997)." — §1

> "Compared with neural networks configured by a pure grid search, we find that random search
> over the same domain is able to find models that are as good or better within a small fraction
> of the computation time." — Abstract

## Caveats

**`NO_PDF`, and the standing cost is real.** JMLR-only; no arXiv version exists (searched
2026-08-09, 0 hits on the exact title). The quotes above were taken from the public JMLR PDF at
`https://jmlr.org/papers/volume13/bergstra12a/bergstra12a.pdf` on 2026-08-09 with `pdftotext` — read
from the paper, not from memory — but they sit outside `test_refs_quotes.py` and will never be
re-checked. `references/OPEN.md` **R-6** is that cost; this row is the seventh to pay it, and the
tier preamble says why.

**Directly contested by `turner2021bbo`**, whose title is the rebuttal. Read them together: this
paper's claim is about *grid vs random*, and the 2020 challenge's is about *random vs model-based*.
They do not actually disagree about grids.
