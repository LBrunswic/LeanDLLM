# wang2026diffusionproof — Diffusion-Proof: Recipe for Formal Theorem Proving Beyond Auto-Regressive Generation

Ruida Wang, Rui Pan, Pengcheng Wang, Shizhe Diao, Tong Zhang
arXiv:2606.19315 · fetched 2026-07-29 · `pdf/2606.19315.pdf`

## Substantiates
- **whitepaper §1.1** — prior art; and specifically the claim that it has **no premise conditioning**.
- **§6 / claim C3** — that the equivalent repair capability required a *separate* corrector model.

## Verified quotes
> "Diffusion-Proof contains the training and inference methods of two 7B-parameter models that work
> synergically together, namely dLLM-Prover-7B and dLLM-Corrector-7B."

> "[we] fine-tune Fast-dLLM-V2-7B into dLLM-Prover-7B to enhance its whole-proof writing capability."

> "Diffusion-Proof achieves an absolute improvement of 1.61% on ProofNet-Test and 6.14% on
> [MiniF2F-Test]" — over an AR baseline trained on the same dataset.

> "the whole-proof writing stage, the dLLM-Prover-7B generates proofs based on the NL and Lean4
> [statement]"

**Premise conditioning: `grep -ci premise` over the full PDF returns 0.** The only occurrence of
the word anywhere is inside the bibliography entry for LeanDojo. This confirms the whitepaper's
negative claim in §1.1 ("Diffusion-Proof's input is just the NL+FL statement") — verified, not
assumed.

## Caveats
- Base model is **Fast-dLLM-V2-7B** (`wu2025fastdllmv2`), itself an AR model adapted to block
  diffusion with ~1B tokens of fine-tuning. So "diffusion prover" here means an AR-pretrained
  backbone converted to block diffusion — not diffusion from scratch. This strengthens the
  whitepaper's "neither trains from scratch" claim.
- The C3 argument ("Diffusion-Proof needed a separately fine-tuned corrector") is supported: the
  corrector is a distinct 7B model trained on separate block-filling data. But note the corrector
  is *also* a diffusion model doing masked infilling — so this is evidence about parameter cost,
  not about AR being incapable of repair.
