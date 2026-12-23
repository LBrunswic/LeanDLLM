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

## Added 2026-12-23 (tokens-per-parameter pass)

> "For various model sizes, we show the projections from Approach 1 of how many FLOPs and training
> tokens would be needed to train compute-optimal models." — Table 3 caption

Table 3 rows, transcribed: 400M → 8.0B tokens (20.0/param [d]); 1B → 20.2B (20.2); 10B → 205.1B
(20.5); 67B → 1.5T (22.4); 175B → 3.7T (21.1); 280B → 5.9T (21.1); 1T → 21.2T (21.2). Table 2
exponents `a` (`N_opt ∝ C^a`): Approach 1 **0.50**, Approach 2 **0.49**, Approach 3 **0.46**, against
Kaplan's 0.73 [transcribed]. Approach 3's published constants `E = 1.69, A = 406.4, B = 410.7`,
`α = 0.34, β = 0.28` are the ones `besiroglu2024chinchilla` shows to be inconsistent with
Approaches 1–2.

> "We verify this by training a more compute-optimal 70B model, called Chinchilla, on 1.4 trillion
> tokens." — §1

That is 20 tokens/param [d]. The fits are on MassiveText, single epoch (see Caveats above).
