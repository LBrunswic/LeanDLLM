# jamieson2016successivehalving — Non-stochastic Best Arm Identification and Hyperparameter Optimization

Kevin Jamieson and Ameet Talwalkar
AISTATS 2016 · arXiv:1502.07943 · fetched 2026-08-09 · `pdf/1502.07943.pdf`

## Substantiates
- **The primitive under `li2018hyperband`.** Successive halving needs `n` and the budget `B`, and
  the `n`-vs-`B/n` trade is the thing Hyperband hedges over. A sweep that fixes both by hand — which
  is what `--steps` plus a hard-coded arm list does — has taken that trade implicitly.

## Verified quotes

> "In fact, the algorithm we propose to use in this paper is exactly the Successive Halving
> algorithm of Karnin et al." — §1

> "Despite these challenges, in Section 3 we identify an effective algorithm under natural
> measures of performance, using ideas inspired by the fixed budget setting of the stochastic
> best arm problem (Karnin et al., 2013; Audibert & Bubeck, 2010; Gabillon et al., 2012)." — §1

## Caveats

**Non-stochastic is the right framing for SCMD and it is worth saying why.** The loss curve of a
training run is not i.i.d. noise around a mean; it is a converging sequence. This paper's setting is
exactly that, which makes it the correct primitive rather than the stochastic-bandit one.
