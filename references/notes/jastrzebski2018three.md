# jastrzebski2018three — Three Factors Influencing Minima in SGD

Stanisław Jastrzębski, Zachary Kenton, Devansh Arpit, Nicolas Ballas, Asja Fischer, Yoshua Bengio,
Amos Storkey
arXiv:1711.04623v3 [cs.LG] · fetched 2026-09-17 · `pdf/1711.04623.pdf`

*(Added 2026-09-17, P17 Phase 0/0b/0c follow-up literature review — stochastic-to-classical
transition as LR decreases.)*

## Substantiates

- **η/B as the single "temperature" governing the regime, which is exactly what Phase 0b/0c's
  multiplier m rescales.** The SDE-approximation noise term scales with η/B (batch B held fixed
  across every P17 branch), so sweeping m at fixed B is precisely sweeping this ratio — the paper's
  own experimental lever. Their finding that a *smaller* ratio (lower η, held B fixed — our m<1
  arms) drives the dynamics toward narrower minima and a less noise-dominated regime is the same
  direction as the measured drift²/D signal fraction rising from ~0.5 at m=1 to ~0.7 at m=0.1.
- **"Learning rate schedules can be replaced with batch size schedules"** — an explicit statement
  that η and B enter the dynamics only through their ratio in this regime, which is the
  justification for reading Phase 0c's `spread`/`cycle` arms (which vary η at fixed schedule
  length) as equivalent in kind to a batch-size intervention, not a distinct axis.

## Verified quotes

> "We theoretically argue that three factors - learning rate, batch size and gradient covariance -
> influence the minima found by SGD. In particular we find that the ratio of learning rate to
> batch size is a key determinant of SGD dynamics and of the width of the final minima, and that
> higher values of the ratio lead to wider minima and often better generalization." — Abstract

> "learning rate schedules can be replaced with batch size schedules and ... the ratio of learning
> rate to batch size is an important factor influencing the memorization process." — Abstract

## Caveats

- "Wider minima" / "better generalization" is a claim this project does not test or need — Phase
  0c reads `gammaD`/signal-fraction, not minimum width or downstream generalization. Cited only
  for the mechanism (η/B as the regime-setting ratio), not the generalization conclusion.
- Pre-Adam-era analysis (plain SGD/SGD+momentum); SCMD trains with AdamW, where the effective
  per-coordinate step size is itself state-dependent (`malladi2022adamsde`'s κ-scaling is the
  Adam-specific correction to this same ratio argument).

Quotes re-derive with: `pdftotext -q references/pdf/1711.04623.pdf - | grep -n '<phrase>'`.
