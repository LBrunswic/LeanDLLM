# feng2025theoreticalmdm — Theoretical Benefit and Limitation of Diffusion Language Model

Guhao Feng, Yihan Geng, Jian Guan, Wei Wu, Liwei Wang, Di He
arXiv:2502.09622 · fetched 2026-08-03 · `pdf/2502.09622.pdf`

## Substantiates
- **R4 (the kill gate) and whitepaper §6 sampling** — this is the paper that separates the metric
  SCMD's gate uses (whole-proof correctness) from the metric the MDM literature optimises
  (perplexity), and it does so as a theorem, not an observation. A verified Lean proof is a
  **sequence**-level success: one wrong token and `verify` returns false. That is exactly this
  paper's SER.
- **R5 / §6 denoise-step budget** — SCMD plans 32 (eval) / 64 (final) steps at `Ly = 384`.

## Verified quotes

> "Surprisingly, our analysis reveals that the conclusion is highly sensitive to the choice of
> evaluation metric." — Abstract

> "when targeting low sequence error rate–which is important for assessing the "correctness" of a
> generated sequence, such as a reasoning chain–we show that in the worst case, the required
> sampling steps must scale linearly with sequence length, thereby eliminating the efficiency
> advantage." — Abstract

The two metrics are defined in §3.3: TER is "quantifies token-level accuracy", operationalised as
perplexity; SER "evaluates the correctness of an entire sequence rather than individual" tokens.

> "The second metric, sequence error rate (SER), evaluates the correctness of an entire sequence,
> which is crucial for reasoning tasks requiring logically correct sequences." — §1

**Theorem 4.2 (positive, TER).** Near-optimal perplexity is reachable in a number of steps
*independent of* `L`:

> "The above results suggest that to achieve near-optimal TER, MDMs require only a number of
> sampling steps that is independent of the sequence length" — §4.2

**Theorem 4.4 (negative, SER).** There is an HMM over a 16-token vocabulary for which, at
`N = C·L` steps, `SER(p) > 1/2`:

> "Theorem 4.4 shows that to generate sequences with low SER, the number of sampling steps in MDMs
> must scale at least linearly with the sequence length" — §4.3

> "Since the high SER partly arises from irreducible errors introduced by parallel sampling, it is
> natural to ask whether this issue can be mitigated by allowing tokens to be remasked." — §4.3,
> *Extended analysis*

Appendix E.3 shows the bound survives remasking (`wang2025remdm`'s strategy specifically), and
Appendix B.3 shows it survives the `ddpm_cache` sampler. **SCMD's four REPL-guided repair rounds are
a remasking strategy** — they are outside the theorem's model only because the repair signal is a
verifier, not the model's own confidence.

Empirically (§5.2, Table 1), on synthetic n-gram / HMM languages with an AR baseline of *identical
architecture and size*:

> "for 2-gram models generating sequences of length 2048, even 2048 sampling steps yield only 73.1%
> accuracy, whereas AR models achieve near 100%." — §5.2

> "with 4-gram language of length 512, MDMs with 2048 steps achieve 74.3% accuracy, while the AR
> baseline reaches 99.5%." — §5.2

**Arithmetic against SCMD's spec.** SCMD is `Ly = 384` at 32–64 denoise steps, i.e. `N ≈ L/12` to
`L/6`. In Table 1's own units that is *below* the 128-step column at `L = 512`, the regime where the
paper measures the largest SER gap. The paper's guideline is stated flatly:

> "MDMs are better suited for fluent generation tasks, while ARs remain the preferred choice for
> tasks that require precise, step-by-step reasoning." — §4.3, *Practical guideline*

## Caveats
- **The negative result is worst-case over HMMs, not a claim about Lean.** Theorem 4.4 exhibits *an*
  HMM; it does not show mathlib proofs are that HMM. SCMD's regime is much more favourable in one
  specific way the theorem cannot see: **`BASE` is given and sufficient** (C1), so the conditional
  entropy of the proof given the conditioning is far lower than an unconditional HMM's. The
  mechanism the theorem exploits — two positions whose *joint* distribution is not the product of
  their marginals, decoded in the same parallel step — is nevertheless exactly what a Lean proof
  has (a tactic's argument is not independent of the tactic).
- Synthetic languages, ≤ 2048 length, models trained 20 epochs on 990k samples. No conditioning
  encoder, no pointer head, no verifier-guided repair.
- The efficiency half of the paper (MDM steps cost more than AR steps because there is no KV cache)
  **does not transfer to SCMD's cost model**: SCMD's decoder is 384 queries over a *fixed*
  cross-attention memory, so its per-step cost is not the quadratic-in-`L` full-sequence forward the
  paper assumes. The *statistical* half — SER needs many steps — is the part that transfers.
- The paper does not consider a *conditional* MDM where the answer is heavily constrained. If C1 is
  true, SCMD sits in the best case of a theorem stated for the worst case; the note is that SCMD has
  never measured which.
