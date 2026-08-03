# kim2025tokenordering — Train for the Worst, Plan for the Best: Understanding Token Ordering in Masked Diffusions

Jaeyeon Kim, Kulin Shah, Vasilis Kontonis, Sham Kakade, Sitan Chen
ICML 2025 · arXiv:2502.06768 · fetched 2026-08-03 · `pdf/2502.06768.pdf`

## Substantiates
- **whitepaper §8.1 sampling — "confidence-ordered unmasking".** SCMD's chosen oracle is *top
  probability*. This paper measures top-probability against a one-line alternative and finds a 4.8×
  gap in the direction SCMD is not taking.
- **R4 / R5** — the closest published analogue of SCMD's kill gate: a **6M-parameter** MDM against a
  **42M** AR baseline explicitly trained with the correct generation order, on a constraint-satisfaction
  task. The MDM wins, but only under the right unmasking oracle.

## Verified quotes
> "adaptive inference can boost solving accuracy in pretrained MDMs from < 7% to ≈ 90%, even
> outperforming ARMs with 7× as many parameters and that were explicitly trained via teacher forcing
> to learn the right order of decoding" — abstract

> "Top probability strategy is a good proxy for many tasks and works well in practice ... However,
> this approach can often provide misleading estimates of uncertainty. Consider when an MDM is
> confused between two token values, thus assigning them almost equal but high probabilities. In this
> case, unmasking according to top probability may still choose to unmask this position, despite its
> uncertainty." — §4.1

> "Top probability margin. In this strategy, the uncertainty of a position is instead estimated using
> the absolute difference between the two most probable values" — §4.1

i.e. select `TopK_i |p_θ(x^i = j₁|x_t) − p_θ(x^i = j₂|x_t)|` where `j₁, j₂` are the two most probable
values at position `i` — a **two-line change** to SCMD's sampler, no retraining, no extra forward pass.

> "the oracles we describe are for selecting the position of the next token to decode, rather than the
> value, and thus are only meaningful in the context of MDMs" — §4.1

**Table 2 — Sudoku:**

| Method | # Param | Accuracy |
|---|---|---|
| ARM (w/o ordering) | 42M | 9.73% |
| ARM (with ordering) | 42M | **87.18%** |
| MDM (vanilla / random order) | 6M | 6.88% |
| MDM (Top probability) — *SCMD's current choice* | 6M | 18.51% |
| MDM (Top prob. margin) | 6M | **89.49%** |

**Table 3 — Zebra (Einstein) puzzle:** ARM 42M with ordering 91.17%; MDM 19M vanilla 76.9%, top
probability 98.5%, top prob. margin 98.3%.

Two things worth separating. On Sudoku the margin oracle is **4.8× top-probability** (89.49 vs
18.51); on Zebra the two are equivalent (98.5 vs 98.3). The paper's own explanation is the mechanism:
the margin only differs from top-probability when the model is split between two candidate values,
which is *exactly* the premise-selection failure mode SCMD's pointer head will exhibit when two BASE
slots are plausible.

> "Top probability margin demonstrates a clear advantage over top probability in challenging tasks
> like HumanEval-Multiline (infill), HumanEval-Split Line (infill), and Math." — §4.2

> "Top probability margin-based adaptive MDM inference strategy (49.88%) again significantly
> outperforms ARMs trained with order information (32.57%)" — §4.5, hard-Sudoku held-out set

The easy→hard generalisation result matters for SCMD because R4 is scored on held-out theorems whose
proof strategies were not in training.

## Caveats
- **Sudoku/Zebra/L&O-NAE-SAT are synthetic, fixed-length, and fully constrained.** Lean proof
  assembly is a constraint-satisfaction problem in the same loose sense, and SCMD's C1 makes that
  analogy explicit, but it is an analogy — nothing here is measured on code or proofs at 6M scale.
- The text-domain evidence (Fig. 3, generative perplexity) and the HumanEval/Math results use
  **LLaDA-8B**, i.e. the margin oracle is only shown to help at 8B on real language, not at 6M.
- The oracle is applied to a **single vocabulary softmax**. SCMD decodes over a joint
  `[vocab ; pointer]` space with two differently-scaled logit sources (R9); "the two most probable
  values" is ill-posed if the margin straddles the vocab/pointer boundary. Either define the margin
  within-head, or fix R9's calibration first — this note is a reason R9 blocks R5.
- Both oracles unmask `K` positions per step by *rank*; SCMD's parallelism metrics (AFP/τ, `zhong2026parallelism`)
  are computed from the realised order, so changing the oracle changes those numbers and any AFP
  baseline measured under top-probability is not comparable.
