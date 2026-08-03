# chao2025mdmprime — Beyond Masked and Unmasked: Discrete Diffusion Models via Partial Masking

Chen-Hao Chao, Wei-Fang Sun, Hanwen Liang, Chun-Yi Lee, Rahul G. Krishnan
University of Toronto / Vector Institute / NVIDIA / National Taiwan University · NeurIPS 2025 ·
arXiv:2505.18495 · fetched 2026-08-03 · `pdf/2505.18495.pdf`

## Substantiates
- **whitepaper §6 — masking granularity.** SCMD masks at *tactic* granularity half the time
  (`p_tac = 0.5`), i.e. **coarser** than a token. This paper is the strongest available result on
  granularity, and it goes the other way: **finer** than a token wins, by a large margin.
- **§8.1 sampling step count** — quantifies how many denoise steps do nothing.

## Verified quotes
> "We observe that token sequences often remain unchanged between consecutive sampling steps;
> consequently, the model repeatedly processes identical inputs, leading to redundant computation." — abstract

> "The figure shows that 37% of the 1,024 steps produce no update to the sequence during the reverse
> diffusion process." — §1

> "we propose the Partial masking scheme (Prime), which augments MDM by allowing tokens to take
> intermediate states interpolated between the masked and unmasked states." — abstract

> "Prime represents each token as a sequence of sub-tokens using a base-b encoding, with masking
> performed at the sub-token level. Since sub-tokens can be masked independently during the forward
> diffusion process, this method introduces intermediate states that partially reveal token
> information." — §1

> "On text data, it achieves a perplexity of 15.36 on OpenWebText, outperforming previous MDM (21.52),
> autoregressive models (17.54), and their hybrid variants (17.58), without relying on an
> autoregressive formulation." — abstract

**21.52 → 15.36 is a 28.6% perplexity reduction from a change to masking granularity alone**, and it is
the first MDM number quoted here that beats a matched AR model (17.54) on OpenWebText — which is the
shape of SCMD's R4 claim. The implementation is described as minor:

> "Our design requires only minor modifications to the input embedding layer of the standard MDM." — §1

For a `C = 50,257` GPT-2 vocabulary they use `ℓ = 4` sub-tokens (§3.2). SCMD's vocabulary is
16,384/32,768; `ℓ = 2` at `b = 128`/`b = 182` or `ℓ = 3` at `b = 26`/`b = 32` are the natural analogues.

## Caveats
- **Directly contradicts the direction of SCMD's `p_tac = 0.5`.** SCMD's tactic-granular masking is
  motivated by *semantics* (a tactic is the unit a proof is edited in, per `leang2026pythagoras`), and
  Prime's sub-token masking is motivated by *sampler utilisation*. They are not mutually exclusive —
  one could mask whole tactics and still sub-tokenise — but nothing measures the combination, and
  nothing in the literature found here supports masking *coarser* than a token in a diffusion LM.
  **`p_tac = 0.5` remains unablated and now also unsupported.**
- **The 37% idle-step figure is at 1,024 steps and does not apply to SCMD.** By `ou2024radd`'s
  `E-NFEs(n) = n(1 − (1−1/n)^l)` with `l = 384`: at `n = 64` steps, expected idle steps ≈ 0.15 of 64.
  So the *efficiency* half of Prime's motivation is void for SCMD; only the *quality* half (finer
  denoising decisions) would transfer, and the paper does not separate the two contributions.
- OpenWebText at GPT-2 scale with an MDLM-derived architecture; images at CIFAR-10/ImageNet-32. No
  result at 47M, none on code or proofs, none on pass@k.
- Prime enlarges the effective sequence the model must attend over by a factor `ℓ` unless the
  sub-tokens are packed into one position. At SCMD's `Ly = 384` and a 5,248-position cross-attention
  memory, an `ℓ = 2` expansion of the decoder to 768 queries is affordable; `ℓ = 4` is not obviously so.
  The paper's cost accounting is not reproduced here.
