# vicentino2026controlled — Autoregressive vs. Masked Diffusion Language Models: A Controlled Comparison

Caio Vicentino (Independent Researcher) · arXiv:2603.22075 · fetched 2026-08-03 ·
`pdf/2603.22075.pdf`

**Source quality warning — read before using.** Single-author, no institution, arXiv v1, no peer
review, one seed, one dataset, no confidence intervals. It is carried here for exactly one reason:
**it is the only published head-to-head AR-vs-MDLM comparison at SCMD's scale** (123–163M
parameters, 50M tokens, one GPU), and it makes a parameter-matching observation SCMD's spec has to
answer. Treat every number as a single observation, not an estimate.

## Substantiates
- **R4 — "matched" cannot mean both same-architecture and same-parameter-count**, because the
  diffusion arm needs a timestep-conditioning module the AR arm has no counterpart for.
- **§5.4 budgeting** — the AR baseline's wall-clock cost per step.

## Verified quotes

> "Both models are trained on identical data (50M tokens from TinyStories), identical compute budget
> (20,000 steps, batch size 32, sequence length 512), and identical hardware (NVIDIA H100 80GB),
> isolating the generation paradigm as the sole variable." — Abstract

**The parameter-matching problem, stated numerically:**

> "The MDLM model has 31.6% more parameters than the AR model (162.7M vs. 123.6M). This difference is
> not an oversight but reflects inherent architectural requirements" — §3.2

> "Timestep conditioning: The MDLM requires a timestep embedding module (sinusoidal embedding
> followed by projection layers) to condition on the noise level, adding parameters with no AR
> counterpart." — §3.2

**SCMD's whitepaper says the matched baseline is "same premise encoder, same parameter count,
differing in one flag".** Those are three constraints and, per this paper, at most two of them can
hold: if the layer geometry is identical the diffusion arm is *larger*; if the parameter counts are
equal the diffusion arm has *fewer transformer parameters*. SCMD must state which, and 31.6% is the
scale of the discrepancy in a decoder-only model (SCMD's would differ, since its timestep module
conditions a smaller decoder).

**Throughput, measured:**

> "both paradigms achieve comparable training throughput (∼50K tokens/second), with MDLM requiring
> only 4.7% more wall-clock time, countering the perception that diffusion training is substantially
> more expensive." — Abstract

Table 2: AR 107.9 min / 50,620 tok/s; MDLM 113.0 min / 48,343 tok/s. **Note this is throughput per
*step*, not compute-to-loss** — it is not in tension with `nie2025smdm`'s 16×, which is about how
many steps are needed. Both are true and they answer different questions; SCMD's §5.4 budget needs
the first, R4's fairness needs the second.

**Convergence asymmetry — the finding most relevant to a 100-epoch plan:**

> "AR converges faster and begins overfitting by step 14,000, while MDLM converges more slowly and is
> still improving at step 20,000, suggesting different compute-optimal training regimes." — Abstract

> "AR converges fast, overfits early. Validation loss reaches its minimum of 1.589 at step 14,000,
> then rises to 1.622 by step 20,000—a clear sign of overfitting on 50M tokens at this model size."
> — §4.2

> "MDLM converges slowly, keeps improving. Validation loss decreases monotonically throughout
> training, reaching 3.412 at step 20,000 with no sign of plateauing." — §4.2

> "AR models at this scale need early stopping or regularization after ∼14K steps on 50M tokens,
> while MDLM models can productively train for" longer — §4.2

**This is the third independent statement that a matched AR arm must be regularised or
early-stopped separately** (with `kim2026infinitecompute` and `gao2025whatmakes`). Running both arms
for the same 100 epochs would train the AR arm ~40% past its own optimum.

**And the honest caveat the paper puts in its own abstract:**

> "We note that validation losses across paradigms are not directly comparable, as they measure
> different objectives (next-token prediction vs. masked token prediction)." — Abstract

> "Each column measures a different objective; read vertically for convergence trends, not
> horizontally." — Table 3 caption

## Caveats
- **Everything above.** Single author, single seed, no error bars, no downstream metric at all — the
  quality comparison is diversity statistics (Distinct-n, Self-BLEU, unique openings) on TinyStories,
  which is not a capability measure and certainly not functional correctness.
- TinyStories is a synthetic children's-story corpus: low entropy, tiny vocabulary, no long-range
  structure. Lean proofs are the opposite on all three.
- Decoder-only, no encoder, no cross-attention, no pointer head, no conditioning.
- 20,000 steps is ~13 epochs over 50M tokens at batch 32 × 512 — nowhere near SCMD's 100 epochs, and
  the paper's "still improving at 20,000" therefore says nothing about where the MDLM curve turns.
- The 4.7% wall-clock parity is on an H100 at sequence length 512 with the diffusion arm forwarding
  the full sequence once per step. SCMD's decoder cross-attends a 5,248-position memory; the number
  does not transfer, only the observation that per-step cost is comparable.
