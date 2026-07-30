# nie2025llada — Large Language Diffusion Models (LLaDA)

Shen Nie, Fengqi Zhu, Zebin You, Xiaolu Zhang, Jingyang Ou, Jun Hu, Jun Zhou, Yankai Lin,
Ji-Rong Wen, Chongxuan Li · arXiv:2502.09992 · `pdf/2502.09992.pdf`

## Substantiates
- **whitepaper §6 (Sampling)** — "32–64 denoising steps with confidence-ordered unmasking (top-k
  most-confident positions finalised per step)". Uncited; LLaDA is the standard reference for this
  sampler.

## Verified quotes
> "a low-confidence remasking strategy, where st of predicted tokens with the lowest confidence are
> [remasked]"

Note this is the **complement** of the whitepaper's phrasing: LLaDA re-masks the *least* confident;
the whitepaper finalises the *most* confident. Same operation, stated from opposite ends.

Also relevant: LLaDA 8B is trained **from scratch** under masked diffusion and is competitive with
LLaMA3 8B — the closest large-scale precedent for the whitepaper's from-scratch premise.

## Caveats
- LLaDA reports that low-confidence remasking can cause **early termination** when the model is
  over-confident on `<eos>`/padding. Whitepaper §6 uses a fixed `Ly = 384` with a learned `<eos>` and
  a `<pad>` tail — precisely the configuration where this failure appears. Worth watching: a model
  that confidently fills the tail with `<pad>` early will truncate proofs. Not in §10's risk table.
