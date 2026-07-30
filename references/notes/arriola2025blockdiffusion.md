# arriola2025blockdiffusion — Block Diffusion: Interpolating Between Autoregressive and Diffusion Language Models

Marianne Arriola, Aaron Gokaslan, Justin T. Chiu, Zhihan Yang, Zhixuan Qi, Jiaqi Han,
Subham Sekhar Sahoo, Volodymyr Kuleshov · ICLR 2025 (oral) · arXiv:2503.09573 · `pdf/2503.09573.pdf`

Model family: **BD3-LM**.

## Substantiates
- **whitepaper §6 ("Length") and §5.2** — "Block diffusion (blocks of 64, AR across blocks) is the
  scale-up path for long proofs", and §10 R6's mitigation. Uncited.

## Verified facts
- Decomposes a sequence into blocks; discrete diffusion **within** each block, autoregressive
  **across** blocks — exactly the scheme §6 proposes.
- Supports **flexible-length generation** and KV caching, which is why it solves §6's fixed-`Ly`
  limitation.
- Contributes an efficient training algorithm, gradient-variance estimators, and **data-driven noise
  schedules to minimise variance**.
- Sets SOTA among diffusion models on LM benchmarks.

## Caveats
- The paper's central practical finding is that naive block diffusion suffers **high gradient
  variance**, requiring custom noise schedules to train well. Whitepaper §6 treats block diffusion as
  a drop-in scale-up path; it is not free, and this is the same instability family
  `leang2026pythagoras` hit on Lean at long context.
- Block diffusion reintroduces **left-to-right dependence across blocks**, which partially
  surrenders the bidirectional-repair property C3 rests on: an error in block 1 still invalidates the
  AR-conditioned blocks after it. Worth noting against R6.
