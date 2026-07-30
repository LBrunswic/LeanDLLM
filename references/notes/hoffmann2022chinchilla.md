# hoffmann2022chinchilla — Training Compute-Optimal Large Language Models

Jordan Hoffmann, Sebastian Borgeaud, Arthur Mensch, et al. (DeepMind)
NeurIPS 2022 · arXiv:2203.15556 · `pdf/2203.15556.pdf`

## Substantiates
- **whitepaper §2.3** — every "Chinchilla-optimal N" and "Chinchilla-matched" figure (N ≈ 1.4B for a
  month; N ≈ 158M from 3.16B token-presentations; N ≈ 24M for AR; 372M needing ~7.4B).

## Verified quotes
> "the number of training tokens should be scaled equally: for every doubling of model size the
> number of training tokens should also be doubled" — abstract

> "parameter count and number of training tokens should be increased equally with more compute" — §1

This is the ~20 tokens/parameter rule the whitepaper's arithmetic uses (e.g. 3.16e9 / 20 ≈ 158M ✔).

## Caveats
- **Chinchilla was fitted on unique, single-epoch data.** The whitepaper applies it to *repeated*
  token-presentations (100 epochs × 31.6M). Chinchilla's own regime does not license that, which is
  precisely why `muennighoff2023scaling` and `prabhudesai2025diffusion` are needed — the whitepaper
  is right to chain them, but the chain (Chinchilla ratio + diffusion repetition tolerance) is an
  assumption, not a result from either paper.
- Chinchilla is an **AR decoder** scaling law. Applying the same tokens-per-parameter ratio to a
  masked-diffusion encoder-decoder is a further extrapolation; the whitepaper's separate "3× masked
  diffusion overhead" adjustment acknowledges this but does not source it.
