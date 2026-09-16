# balles2018dissecting — Dissecting Adam: The Sign, Magnitude and Variance of Stochastic Gradients

Lukas Balles, Philipp Hennig (Max Planck Institute for Intelligent Systems, Tübingen)
ICML 2018 · arXiv:1705.07774 (v4) · fetched 2026-09-16 · `pdf/1705.07774.pdf`

*(Added 2026-09-16 with Tier K. Keyed to the ICML year, as the P17 design cites it.)*

## Substantiates
- **P17 D3's bridge from GSNR to Adam.** Adam's update decomposes into a *sign* (direction per
  coordinate) and a *variance adaptation factor* `γ = sqrt(1 / (1 + η̂²))`, where `η̂²` is the
  relative variance `σ²/∇L²`. Since the relative variance is `1/GSNR`, this is
  `γ = sqrt(GSNR / (1 + GSNR))` **[d]** — so a parameter group with low GSNR (`liu2020gsnr`) is one
  whose Adam steps are shortened, which is how D3 reads "which groups Adam shrinks".
- **The AdamW channel analysis in `doc/p16-literature.md` §0** — that a loss weight can act only
  through direction, noise, or `eps` — is this decomposition applied to a class weight.

## Verified quotes

> "We interpret ADAM as a combination of two aspects: for each weight, the update direction is
> determined by the sign of stochastic gradients, whereas the update magnitude is determined by an
> estimate of their relative variance." — Abstract

> "We will refer to the second aspect as variance adaptation. The variance adaptation factors shorten
> the update in directions of high relative variance, adapting for varying reliability of the
> stochastic gradient in different coordinates." — §1.1

> "This analysis also extends recent results on adverse effects of ADAM on generalization, isolating
> the sign aspect as the problematic one." — Abstract

(The factor itself, Eq. (8)–(9), is flattened by `pdftotext` into `γt,i := 1 / (1 + η̂²t,i)` under a
square root and `η̂² := (v − m²)/m²`; it is quoted by the defining sentence above rather than by glyphs.)

## Scale validated at
Four problems: vanilla CNNs on Fashion-MNIST (P1) and CIFAR-10 (P2), WRN-40-4 on CIFAR-100 (P3), and a
two-layer character-level LSTM on *War and Peace* (P4). 2017-era; no transformer, no decoupled weight decay.

## Relevance to SCMD P17
- The decomposition is exact algebra on Adam's moment estimates; the interpretation of `v − m²` as a
  variance assumes the EMA windows see a roughly stationary gradient distribution, which holds
  poorly during warmup and through a WSD cooldown where `β2` is switched (`dremov2025cooldown`).
- `eps` is outside the decomposition: where `sqrt(v)` is comparable to `eps` (a class whose gradient
  is tiny, like the converged `<pad>` tail) the factor is not what Adam applies.

Quotes re-derive with: `pdftotext -q references/pdf/1705.07774.pdf - | grep -n '<phrase>'`.
