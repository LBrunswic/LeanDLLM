# first2023baldur — Baldur: Whole-Proof Generation and Repair with Large Language Models

Emily First, Markus N. Rabe, Talia Ringer, Yuriy Brun · ESEC/FSE 2023 · arXiv:2303.04910
`pdf/2303.04910.pdf`

## Substantiates
- **whitepaper §6 (verifier-guided local repair) and claim C3** — the precedent for using the
  prover's error output to drive a repair pass. Uncited in the whitepaper.

## Verified facts
- Generates **whole proofs at once** rather than tactic-by-tactic, then repairs them.
- "combines a proof generation model with a fine-tuned repair model to repair generated proofs,
  further increasing proving power."
- Evaluated on **6,336 Isabelle/HOL theorems**. Improves on Thor by **+8.7%** of theorems; Baldur +
  Thor together prove **65.7%** fully automatically.
- The repair model is conditioned on the **error message** from the proof assistant.

## Caveats
- **This is the strongest existing counterexample to the strong form of C3.** Baldur repairs proofs
  with an *autoregressive* model conditioned on the error message, in 2023. So "an AR decoder cannot
  repair a token without regenerating everything after it" is true mechanically but does not mean AR
  cannot repair — it regenerates the proof, and that works well enough to gain 8.7%.
  C3's defensible form is the *efficiency/locality* claim (re-denoise exactly the failing span, no
  separate model, no full regeneration), not "only masked diffusion can do repair". Whitepaper §1 C3
  as written ("the only architecture that can do *localised* proof repair") overstates unless
  "localised" is doing heavy lifting.
- Baldur, like Diffusion-Proof, needs a **separately fine-tuned repair model** — which is the
  parameter-cost argument the whitepaper makes, and this reference supports it.
