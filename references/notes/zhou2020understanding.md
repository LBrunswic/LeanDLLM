# zhou2020understanding — Understanding Knowledge Distillation in Non-autoregressive Machine Translation

Chunting Zhou, Jiatao Gu, Graham Neubig
CMU / Facebook AI Research · ICLR 2020 · arXiv:1911.02727 · fetched 2026-08-03 · `pdf/1911.02727.pdf`

## Substantiates
- **R4 — the distillation line, quantified.** The second Tier G.3 pass established that every
  parallel-decoding result beating an AR baseline either uses sequence-level knowledge distillation
  (KD) or says it does not, and priced the raw-target penalty from one table
  (`ghazvininejad2019maskpredict`: 2.4 BLEU at T = 10). **This paper measures the same penalty across
  seven parallel decoders at once**, and the number it produces is not a constant — it is a function
  of how many refinement passes the decoder makes. SCMD trains on raw human-written mathlib proofs
  and decodes in 32–64 passes.
- **whitepaper §6 / §7.2** — why a corpus of *human* proofs is harder for a parallel decoder than a
  corpus of machine-normalised ones, and what "target complexity" means operationally.

## Verified quotes
> "knowledge distillation can reduce the complexity of data sets and help NAT to model the
> variations in the output data" — Abstract

> "a strong correlation is observed between the capacity of an NAT model and the complexity of the
> distilled data that provides the best translation quality" — Abstract

> "weaker NAT students prefer distilled data with smaller complexity" — §4.4

**Figure 4 — WMT14 En-De test BLEU, seven parallel decoders × five training targets.** Columns are
the AT teacher whose decodes replaced the targets; `real` is the untouched human corpus. All models
are trained for the same number of steps and tested with greedy decoding, no reranking. The last
column is the one SCMD is in.

| model (decoding passes) | tiny | small | base | big | **real** | raw-target penalty |
|---|---|---|---|---|---|---|
| Vanilla NAT (1) | 19.30 | 20.28 | 19.50 | 17.99 | **11.40** | **−8.88** |
| FlowSeq (1) | 19.90 | 22.00 | 21.65 | 21.43 | **18.55** | **−3.45** |
| iNAT (≈log₂n) | 22.69 | 23.72 | 24.13 | 23.74 | **19.31** | **−4.82** |
| InsT (≈log₂n) | 23.49 | 24.93 | 25.69 | 24.90 | **20.93** | **−4.76** |
| MaskT / CMLM (10) | 23.77 | 25.17 | 26.20 | 26.42 | **23.52** | **−2.90** |
| LevT (≈3) | 24.01 | 25.91 | 26.94 | 27.43 | **25.18** | **−2.25** |
| LevT-big (≈3) | 24.11 | 26.28 | 27.24 | 27.82 | **26.47** | **−1.35** |

The penalty is taken against each row's best distilled column. It falls **8.88 → 1.35** as the
decoder gains the ability to revise its own output, and the two single-pass models are the two
worst. Table 2's parameter counts are flat across InsT/MaskT/LevT (66M each), so the axis that
moves the penalty is **iterative refinement**, not capacity in parameters.

**Table 3 — how the teacher decodes matters as much as whether it teaches.** Same base Transformer
teacher, same vanilla NAT student; `C(d)` is the paper's corpus-complexity metric (conditional
entropy of word translation under an external aligner), `F(d)` its faithfulness metric:

| teacher decoding | C(d) | F(d) | student BLEU |
|---|---|---|---|
| sampling | 3.623 | 3.354 | 6.6 |
| sampling (top-10) | 2.411 | 2.932 | 14.6 |
| greedy | 1.960 | 2.959 | 18.9 |
| beam search | 1.902 | 2.948 | **19.5** |

> "because beam search approximately selects the most probable translation, it effectively reduces
> diversity in the output translations compared to sampling or the true distribution" — §4.3

And the cost, stated by the authors as a two-sided trade rather than a win:

> "This has potential benefits in that these simpler reordering patterns may be easier to learn for
> NAT models, but also disadvantages in that it may prevent NAT models from learning complex
> reordering patterns." — §4.2

## Caveats
- **Machine translation, BLEU, 2019 architectures, ~65M parameters.** Nothing here is measured on
  code, on a formal language, or against a correctness oracle. BLEU is a soft-match metric; verified
  pass@1 is a hard one, and the mapping between a 2.9-BLEU deficit and a pass@1 deficit is unknown.
- **The mechanism it identifies is multi-modality of the target given the source** — many acceptable
  translations of one sentence. A Lean proof of a fixed `TARGET` from a fixed `BASE` is also
  multi-modal (mathlib style admits many proofs), but the modes are *verifier-equivalent*, which MT's
  are not. Whether SCMD's target distribution is more or less complex than WMT's is measurable
  (the paper's `C(d)` needs only an aligner) and **has not been measured**.
- The "capacity" axis in the paper's central correlation is deliberately loose: it is *test BLEU on
  real data*, a proxy that mixes parameters, passes and inductive bias. The clean reading of Fig. 4
  is the one taken above — passes, not parameters — and the paper does not separate them either.
- Every number is single-run; no seed variance is reported. `picard2021seed` and `card2020power`
  (both held) apply.

## What it settles for SCMD
1. **The raw-target penalty is not a fixed tax on parallel decoding; it is a tax on *committing
   without revision*.** Fig. 4's last column falls monotonically with refinement passes. SCMD runs
   **32–64** denoising steps — an order of magnitude more than MaskT's 10 and LevT's 3, the two rows
   with the smallest penalty. This is the first quantitative reason in the library to expect SCMD's
   no-distillation stance to cost *less* than `ghazvininejad2019maskpredict`'s 2.4 BLEU rather than
   more, and it should be recorded beside R4 rather than left as a hope.
2. **But the penalty is never zero in this table**, and the extrapolation to 32–64 steps is off the
   end of the measured range. R4's expected effect size should be set assuming a real, non-zero
   raw-target handicap on the diffusion arm — one the AR arm does not pay, because an AR model has no
   multi-modality problem to begin with.
3. **A cheap pre-registered instrument exists and is not in the plan.** `C(d)` is computable over
   `corpus_v2` with an alignment tool and no Lean toolchain. If SCMD's `(TARGET, BASE) → proof`
   distribution has low complexity — plausible, since `BASE` is sufficient by construction and slot
   names are randomised — then the mechanism KD exists to fix is *already* weak for SCMD, and that is
   an argument for C1 that is measurable before the pilot runs rather than after.
4. **A distillation arm is available and would be honest to name.** SCMD could distil its own AR
   baseline's decodes into a second diffusion corpus. Table 3 says beam-search decodes are the right
   ones. The project has not considered this, and §9 should say explicitly that the diffusion arm
   trains on raw targets *by choice* — otherwise a reader who knows this literature reads R4's arm as
   handicapped rather than as deliberately deployment-faithful.
