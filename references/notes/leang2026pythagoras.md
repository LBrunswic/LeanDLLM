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

**The numbers those two quotes explain — added 2026-08-01, and this note went four days without
them.** This is a matched AR-vs-diffusion comparison in Lean, and it is the closest published
evidence bearing on **R4**:

> "At pass@32 on MiniF2F-Test, Pythagoras-Prover-Diffusion-4B
> attains 63.25% with a block size of 32, demonstrating that diffusion-style iterative refinement is a
> viable decoding strategy for Lean proof generation; it trails the autoregressive
> Pythagoras-Prover-4B (86.1%) by roughly 23
> points." — §2.4

**Do not stop at that sentence.** Figure 5 carries *three* bars — `Pythagoras-Prover`,
`Pythagoras-Prover*`, `Pythagoras-Prover* (diffusion)` — at **86.1%**, **74.6%** and **63.2%**, and
the caption defines the star:

> "∗ denotes the setting where training tokens are restricted to 4096 and evaluation is
> performed solely at 8192 tokens."

The prose compares diffusion to the *unrestricted* arm; the paper's own context-matched control is
the middle bar. `74.6 − 63.2 = 11.4` points. ✔ Both figures are the paper's, and only the second is
a matched comparison. `74.6%` occurs exactly once in the PDF, in that figure.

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
- **Quote the 23-point gap and you overstate the case; quote the 11.4-point gap and you have the
  paper's own control.** The decomposition matters because **neither of its two causes transfers to
  SCMD**: the binding constraint is an 8,192-token context that destabilises diffusion training, and
  SCMD's decoder is `Ly = 384` with `BASE` presented rather than recalled; the residual is an
  AR-pretrained backbone, and SCMD is from scratch. That is not a reason to dismiss the result — it
  is the closest thing to a published R4 answer that exists — but it is the reason it does not
  settle R4. Recorded as `DISCREPANCIES.md` item 10, to be applied to §9 at S16/S17.
- **The diffusion arm is block diffusion, not single-block masked diffusion.** It builds on
  `arriola2025blockdiffusion` with a block size of 32, so it inherits BD3-LM's cross-block
  left-to-right dependence — the property §6 says "partially surrenders the bidirectional-repair
  property C3 rests on". SCMD's formulation is not this one, which is a third difference between the
  two settings and cuts in SCMD's favour on C3 specifically.
