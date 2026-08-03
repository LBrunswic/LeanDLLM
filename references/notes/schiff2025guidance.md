# schiff2025guidance — Simple Guidance Mechanisms for Discrete Diffusion Models

Yair Schiff, Subham Sekhar Sahoo, Hao Phung, Guanghan Wang, Alexander Rush, Volodymyr Kuleshov,
Hugo Dalla-Torre, Sam Boshar, Bernardo P. de Almeida, Thomas Pierrot
Cornell University / InstaDeep · ICLR 2025 · arXiv:2412.10193 · fetched 2026-08-03 ·
`pdf/2412.10193.pdf`

## Substantiates
- **whitepaper §6 conditioning / §8.1 sampling** — the only guidance paper found that sweeps the
  guidance scale **with error bars over five seeds** and compares diffusion against a matched AR arm
  at the same scale. Answers "is guidance worth it, and is it worth *more* for diffusion than for AR?"
- **R4** — supplies a mechanism by which an MDM could beat a matched AR baseline that is not about
  the objective: it is more controllable at the same conditioning strength.

## Verified quotes
> "We find that discrete diffusion models are more controllable than AR when paired with classifier-free
> guidance." — §1

> "Our guidance results indicate that (1) classifier-free guidance is more useful when paired with
> diffusion models compared to AR (Table 4) and that (2) our proposed D-CBG is the best
> classifier-based method for discrete guidance" — §5

> "Relative to autoregressive models, which make local predictions one token at a time, discrete
> diffusion models denoise the entire sequence at every iteration, allowing for more guidable outputs." — Figure 1 caption

> "popular discrete extensions of diffusion (Sahoo et al., 2024a; Shi et al., 2024) cannot perform
> multiple editing passes on generated tokens, hence are not ideal for controllable generation" — §1

> "For both D-CFG and D-CBG, we vary the strength of the γ parameter." — §5, *Hyperparameters*

**Table 4 (species-conditional genome generation, 5 seeds; Disc. AUROC ↓ = quality, oracle F1 ↑ =
controllability):**

| Model | γ | Disc. AUROC (↓) | F1 (↑) |
|---|---|---|---|
| AR | 1 | 0.53 ± 0.075 | 0.87 ± 0.011 |
| AR | 2 | 0.90 ± 0.051 | 0.81 ± 0.009 |
| AR | 3 | 0.97 ± 0.018 | 0.74 ± 0.022 |
| MDLM | 1 | 0.51 ± 0.059 | 0.88 ± 0.011 |
| MDLM | 2 | 0.74 ± 0.037 | **0.91 ± 0.009** |
| MDLM | 3 | 0.93 ± 0.031 | 0.78 ± 0.007 |

**Read the AR rows first: raising `γ` from 1 to 2 makes AR samples *less* controllable (0.87 → 0.81)
while destroying their realism (0.53 → 0.90).** MDLM at the same `γ = 2` gains controllability
(0.88 → 0.91) at a smaller realism cost (0.51 → 0.74). Guidance is a lever that works for diffusion
and backfires for AR — which is a *different* argument for C1 than the one whitepaper §2.3 makes.

Note also that both model families **degrade past `γ = 2`**: there is an interior optimum, so `γ` must
be tuned and cannot be set to "as strong as possible".

## Caveats
- **Domains are genomic sequences, SMILES molecule strings and discretized images — small vocabularies
  and no natural language.** SCMD's vocabulary is 16,384/32,768 and its conditioning is a structured
  premise set, neither of which is represented here.
- D-CFG here is the *supervised* form: it needs a conditional and an unconditional model, i.e.
  condition dropout at training time. `nie2025smdm`'s unsupervised variant avoids the second
  model but needs the model to have seen masked conditioning — **both routes require SCMD to stop
  keeping TARGET/BASE unconditionally clean.**
- The paper's headline model (UDLM) is **uniform-noise**, not masked, and it recommends uniform noise
  precisely because masked diffusion "cannot perform multiple editing passes". SCMD's C3 repair loop
  and `wang2025remdm`/`peng2025pathplanning`-style remasking are the masked-diffusion answers to that
  objection; adopting UDLM would be a formulation change, not a hyperparameter, and is out of scope.
- Guidance costs a second forward pass per denoise step. At 32–64 steps over a 5,248-position memory
  that is a real fraction of SCMD's eval budget; `nie2025smdm` argues it still wins at matched
  compute, but that is measured at 1.1B on text.
- No pass@k anywhere; controllability is measured by an oracle classifier.
