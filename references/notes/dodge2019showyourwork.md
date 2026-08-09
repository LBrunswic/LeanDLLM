# dodge2019showyourwork — Show Your Work: Improved Reporting of Experimental Results

Jesse Dodge and Suchin Gururangan and Dallas Card and Roy Schwartz and Noah A. Smith
EMNLP-IJCNLP 2019 · arXiv:1909.03004 · fetched 2026-08-09 · `pdf/1909.03004.pdf`

## Substantiates
- **DIRECTLY BINDS R4.** SCMD runs ONE seed per arm and reports a single pass@1 per arm. This paper's
  proposal — report expected validation performance as a FUNCTION OF BUDGET — is the honest way to
  present exactly that, and it composes with `[S17.thresholds]`'s own MDE disclosure.
- **`plan/P10-tuning/objective.md` clause 2.** "A delta below the noise floor is not a ranking" is
  this paper's argument applied to a sweep instead of to a leaderboard.

## Verified quotes

> "We present a novel technique for doing so: expected validation performance of the best-found
> model as a function of computation budget (i.e., the number of hyperparameter search trials or
> the overall training time)." — Abstract

> "But, as the field grows, there is an increasing gap between the large computational budgets
> used for some high-profile experiments and the budgets used in most other work (Schwartz et
> al., 2019)." — §1

> "Echoing calls for more rigorous scientific practice in machine learning (Lipton and
> Steinhardt, 2018; Sculley et al., 2018), we draw attention to the weaknesses in current
> reporting practices and propose solutions which would allow for fairer comparisons and
> improved reproducibility." — §1

## Caveats

**It asks for more reporting, not more compute** — which is why it is actionable here. The cost is
a column in an artifact, not a GPU-day.
