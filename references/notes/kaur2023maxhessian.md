# kaur2023maxhessian — On the Maximum Hessian Eigenvalue and Generalization

Simran Kaur, Jeremy Cohen, Zachary C. Lipton (Princeton · CMU)
arXiv:2206.10654v3 (23 May 2023) · fetched 2026-09-18 · `pdf/2206.10654.pdf`

*(Added 2026-09-18, Tier N — P17 round-2, lane 2. The load-bearing citation for the question
`doc/p17-catapult.md` §4 raised and could not answer: the catapult's advertised payoff is a flatter
endpoint, and this paper is the strongest evidence that flatter does not mean better. Second author
is `cohen2021eos`/`cohen2022adaptive`'s author, i.e. this is the edge-of-stability line's own
qualification of its flatness reading.)*

## Substantiates

- **It settles whether Phase 0f would answer the question it is being built for.** The defining
  catapult claims are that curvature drops and the endpoint is flatter
  (`lewkowycz2020catapult`, `phunyaphibarn2024largecatapults`). Even if a Phase 0f sharpness pass
  measured a curvature drop at every post-catapult endpoint, this paper says that finding would not
  license a generalisation conclusion — so Phase 0f is worth building as evidence about the
  *mechanism* (is this a catapult?) and not as evidence about the *payoff* (should we train there?).
- **It matches SCMD's own measurement rather than contradicting it.** Phase 0c measured held-out
  loss rising monotonically with the multiplier — 0.238742 at m=0.3 through 0.252168 at m=1 and
  0.371751 at m=10 to 0.532755 at m=30 — i.e. a larger learning rate producing (per the catapult
  literature) a flatter endpoint and a *worse* held-out loss. That is this paper's dissociation,
  observed on SCMD's surface without anyone setting out to test it.
- **Its second finding is the exact confound for a branch grid**: scaling batch size and learning
  rate together changes λmax without changing generalisation. Every P17 branch holds batch fixed at
  64 and sweeps only the multiplier, so `jastrzebski2018three`'s η/B is being swept — which is the
  axis this paper says moves λmax and generalisation independently.

## Verified quotes

> "Prior works have speculated that “flatter" solutions generalize better than “sharper" solutions to
> unseen data, motivating several metrics for measuring flatness" — Abstract

> "In this paper, we present findings that call" — Abstract

> "while larger learning rates reduce" — Abstract

> "for all batch sizes, generalization benefits sometimes vanish at larger batch sizes; (2) by
> scaling batch size and learning rate simultaneously, we can change" — Abstract

> "without affecting generalization" — Abstract

> "the GD-SGD discrepancy demonstrates limits to" — Abstract

> "ability to explain generalization in neural networks." — Abstract

## Caveats

- **Image classification only** — CIFAR-10 and related vision benchmarks with ResNet/VGG-family
  architectures under SGD. No language modelling, no encoder-decoder, no masked-diffusion objective,
  and nothing under data repetition.
- **The paper is not a claim that flatness is irrelevant.** Its own summary affirms the
  generalisation benefits of large learning rates and SAM for minibatch SGD; what it denies is that
  λmax *explains* them. SCMD should read it as "λmax is the wrong intermediate variable", not as
  "large learning rates do not help".
- Several quoted fragments above are split where `pdftotext` renders `λmax` inline; the checked text
  is the prose on either side.

Quotes re-derive with: `pdftotext -q references/pdf/2206.10654.pdf - | grep -n '<phrase>'`.
