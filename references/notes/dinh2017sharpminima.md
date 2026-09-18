# dinh2017sharpminima — Sharp Minima Can Generalize For Deep Nets

Laurent Dinh, Razvan Pascanu, Samy Bengio, Yoshua Bengio (MILA · DeepMind · Google Brain · CIFAR)
ICML 2017 · arXiv:1703.04933v2 (15 May 2017) · fetched 2026-09-18 · `pdf/1703.04933.pdf`

*(Added 2026-09-18, Tier N — P17 round-2, lane 2. The foundational objection: Euclidean flatness is
not a property of the FUNCTION, so a curvature measurement is only as meaningful as the
parameterisation it was taken in.)*

## Substantiates

- **It is the reason a Phase 0f sharpness number would need a stated parameterisation.** SCMD is
  pre-norm with tied embeddings and a pointer head; a rectifier-style scale symmetry
  (`x -> αx`, `y -> y/α` across a linear/norm pair) reparameterises the same function into an
  arbitrarily sharper or flatter minimum. Any `λmax` or SLQ spectrum SCMD reports is a number about
  its coordinates as much as about its loss surface — which is a caveat to write down BEFORE Phase 0f
  runs, not after it produces a figure someone wants to compare across architectures.
- **It bounds what Tier M's flatness claim can mean.** `lewkowycz2020catapult`'s "the minima that SGD
  finds in the catapult phase are flatter" and `phunyaphibarn2024largecatapults`' "much flatter
  minima" are both Euclidean-curvature statements, so both inherit this objection, and neither paper
  addresses it.
- **Together with `kaur2023maxhessian` and `andriushchenko2023modernsharpness` it makes lane 2 a
  convergence rather than a dissent**: three independent lines — reparametrisation geometry, a
  controlled λmax-vs-generalisation dissociation, and a large-scale correlation study including
  transformers — reach the same place.

## Verified quotes

> "One standing hypothesis that is gaining popularity, e.g. Hochreiter & Schmidhuber (1997); Keskar
> et al. (2017), is that the flatness of minima of the loss function found by stochastic gradient
> based methods results in good generalization. This paper argues that most notions of flatness are
> problematic for deep models and can not be directly applied to explain generalization." — Abstract

> "when focusing on deep networks with rectifier units, we can exploit the particular geometry of
> parameter space induced by the inherent symmetries that these architectures exhibit to build
> equivalent models corresponding to arbitrarily sharper minima." — Abstract

> "Furthermore, if we allow to reparametrize a function, the geometry of its parameters can change
> drastically without affecting its generalization properties." — Abstract

## Caveats

- **The construction is exhibited for rectifier (ReLU-family) networks.** SCMD's activation and norm
  placement need checking before claiming the exact symmetry applies; the general point — Euclidean
  curvature is not reparametrisation-invariant — is architecture-independent, the specific
  construction is not.
- **It is an existence argument, not a measurement.** It shows flatness *can* be decoupled from
  generalisation; it does not measure how often that happens in practice. `kaur2023maxhessian` and
  `andriushchenko2023modernsharpness` are the empirical half.
- 2017, pre-transformer. Nothing about language modelling, Adam, or repeated data.

Quotes re-derive with: `pdftotext -q references/pdf/1703.04933.pdf - | grep -n '<phrase>'`.
