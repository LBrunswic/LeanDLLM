# kunin2023limitingdynamics — The Limiting Dynamics of SGD: Modified Loss, Phase Space Oscillations, and Anomalous Diffusion

Daniel Kunin, Javier Sagastuy-Brena, Lauren Gillespie, Eshed Margalit, Hidenori Tanaka,
Surya Ganguli, Daniel L. K. Yamins (Stanford · NTT Research · FAIR)
arXiv:2107.09133v4 (28 Dec 2023) · fetched 2026-09-18 · `pdf/2107.09133.pdf`

*(Added 2026-09-18, Tier N — P17 round-2, lane 5. **The closest match in the library to what Phase
0b/0c actually measured**: the same statistic, the same estimator, from the same kind of
checkpoint, with overlapping numbers.)*

## Substantiates

- **It measures SCMD's `gammaD`, under another name, on converged checkpoints.** Its anomalous
  diffusion exponent is `c` in `||Delta_k||^2 ~ k^c`, read as the slope of a least-squares line on a
  log-log plot of global displacement against step count. `lr_branches_read.py`'s `gammaD` is the
  log-log slope of `D` (squared distance from the branch point) against `n`. Same quantity, same
  fitting method, same convention that standard Brownian diffusion is the value 1.
- **Its measured values bracket ours.** This paper reports c = 1.075, 1.370, 1.401 and 1.616 for
  standard pre-trained ImageNet CNNs whose training is RESUMED for ten further epochs. SCMD's
  `gammaD` at the shipped peak LR on `s37-v2-control@131900` is 1.0914680708612572 (100→300),
  1.1917328703017072 (300→1000) and 1.3676354956732784 (1000→3000). The overlap is direct, and the
  setups match in the way that matters: both resume from a converged checkpoint rather than starting
  from initialisation.
- **It says the persistence is expected, which is what turns Phase 0c's null into a positive
  result.** Phase 0c found no classical/saturated regime anywhere in reach — `beta_S` 0.85–1.04 with
  no trend in `t` out to 10^4, `g(t) ~ t^0.9` over three decades — and recorded that
  `rule_spread`'s `classical_beta = 0.30` was built to detect something that does not exist here.
  This paper's headline is that long after performance has converged the network keeps moving by
  anomalous diffusion with a nontrivial exponent. The absence of saturation is the phenomenon, not a
  measurement failure.
- **It supplies the mechanism Tier L's `zhang2019nqm` does not**: not the original training loss but
  a modified loss plus probability currents, derived from an underdamped Langevin equation with
  finite learning rate and batch size — i.e. the finite-eta correction `li2021sdevalidity` (Tier L)
  says the plain SDE picture lacks.

## Verified quotes

> "As observed previously, long after performance has converged, networks continue to move through
> parameter space by a process of anomalous diffusion in which distance travelled grows as a power
> law in the number of gradient updates with a nontrivial exponent." — Abstract

> "we first derive a continuous-time model for SGD with finite learning rates and batch sizes as an
> underdamped Langevin equation." — Abstract

> "we show that the key ingredient driving these dynamics is not the original training loss, but
> rather the combination of a modified loss, which implicitly regularizes the velocity, and
> probability currents, which cause oscillations in phase space." — Abstract

> "The term anomalous diffusion is used to distinguish it from standard Brownian motion, where the
> relationship between distance travelled and number of updates is linear. Standard Brownian motion
> diffusion corresponds to" — §2

## Caveats

- **Plain SGD with momentum, not AdamW.** The underdamped Langevin derivation uses SGD's update
  rule; Adam's per-coordinate preconditioner is not in it, and `zhang2019nqm`'s own finding is that
  preconditioning moves the relevant crossover well out. The exponent agreement above is therefore a
  numerical coincidence of the right kind — same statistic, same regime — and not a transfer of
  theory.
- **Exact analysis is for linear regression**; the ResNet-18/ImageNet arm is where its predictions
  are checked qualitatively and quantitatively, not derived.
- **Vision, single-pass.** SCMD's ~100 epochs over one corpus are outside everything measured here.
- Its `c` and SCMD's `gammaD` are computed on different objects — global displacement from a fixed
  reference in one case, distance from the branch point in the other — and SCMD additionally has the
  replica statistic `S` that this paper has no analogue of. The comparison is of exponents, not of
  experiments.

Quotes re-derive with: `pdftotext -q references/pdf/2107.09133.pdf - | grep -n '<phrase>'`.
