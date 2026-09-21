# smith2017lrrange — Cyclical Learning Rates for Training Neural Networks

Leslie N. Smith
WACV 2017 · arXiv:1506.01186 · fetched 2026-08-09 · `pdf/1506.01186.pdf`

## Substantiates
- **THE ONE SEARCH SCMD COULD RUN TONIGHT.** The LR range test is minutes and one arm: increase the
  LR linearly across a few epochs and read where the loss stops improving. It bears directly on the
  discrepancy the coverage matrix already records — `li2025steplaw` puts SCMD's pilot optimum at
  1.4e-3--5.8e-3 against a shipped 3e-4, i.e. 2--10x low — and it is the cheapest instrument in the
  library for testing it.

## Verified quotes

> "It is a “LR range test”; run your model for several epochs while letting the learning rate
> increase linearly between low and high LR values." — §3

> "Instead of monotonically decreasing the learning rate, this method lets the learning rate
> cyclically vary between reasonable boundary values." — Abstract

## Caveats

**The cyclical schedule itself is NOT proposed for SCMD** — `bergsma2025d2z` ranks the schedule
family and CLR is not in it. The tier holds this paper for the RANGE TEST, which is a measurement,
not for the schedule, which would be a decision.
