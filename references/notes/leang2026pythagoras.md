# leang2026pythagoras — Pythagoras-Prover: Advancing Efficient Formal Proving via Augmented Lean Formalisation

Joshua Ong Jun Leang, Zheng Zhao, Mihaela Cătălina Stoian, Qiyuan Xu, Haonan Li, Wenda Li,
Shay B. Cohen, Eleonora Giunchiglia
arXiv:2606.12594 · fetched 2026-07-29 · `pdf/2606.12594.pdf`

## Substantiates
- **whitepaper §6** — tactic-granular masking (`p_tac`), which SCMD adopts from here.
- **§2.2** — the 8192→4096 context discussion.
- **§1.1** — prior art positioning.

## Verified quotes
Tactic-granular masking:
> "the natural unit of reasoning is a complete tactic, and we want the denoiser to recover whole
> tactics rather than [tokens]" … "A whole tactic is therefore either masked in full or kept
> intact; partial masking inside a tactic does not occur."

> "objective of Sahoo et al. [2024], so tactic-level masking is a strict generalisation of
> token-level masking."

(Confirms the MDLM lineage — see `sahoo2024mdlm`.)

The context wall, in full:
> "the autoregressive objective, Pythagoras-Prover-4B converges stably at the 8,192-token context
> used throughout this work, whereas the same setting destabilises diffusion training, producing
> sustained high gradient norms well past warm-up (Figure 10); reducing the context budget to
> 4,096 tokens recovers stable convergence. To isolate this effect, we re-train the autoregressive
> Pythagoras-Prover-4B at the matched 4,096-token context and observe a large performance drop,
> indicating that a clear bottleneck is the context length forced by the diffusion regime."

> "A residual gap in favour of the autoregressive variant remains, which we attribute to the
> relative maturity of autoregressive foundation models: the Qwen backbone has been pretrained and
> post-trained far more extensively under the AR objective than under any diffusion objective, so
> the AR initialisation we fine-tune from is itself a stronger prior for Lean than its diffusion
> [counterpart]"

## Caveats
- **The paper's title is not "Pythagoras-Prover-Diffusion".** It is an AR-first family:
  Pythagoras-Prover-4B and -32B are autoregressive; the diffusion variant is a **prototype**
  included for a controlled comparison across decoding paradigms. Describing it as a
  diffusion-on-Lean paper overstates its commitment to diffusion.
- **The 8192→4096 reduction is attributed to the diffusion objective, not to model size.** The
  cause given is gradient instability that grows with *target length*. The whitepaper §2.2 inferred
  the wall "belonged to a 4B model"; the source does not support that, and in fact reports the 4B
  **AR** model also drops hard when constrained to 4096.
- **Useful for SCMD in the opposite direction:** the paper's own explanation for the residual AR
  advantage is *backbone maturity* — an AR-pretrained Qwen initialisation. A from-scratch design
  like SCMD has no such asymmetry to overcome, which is an argument in the whitepaper's favour that
  it currently does not make.
