# tao2024scalingvocab — Scaling Laws with Vocabulary: Larger Models Deserve Larger Vocabularies

Chaofan Tao, Qian Liu, Longxu Dou, Niklas Muennighoff, Zhongwei Wan, Ping Luo, Min Lin, Ngai Wong
NeurIPS 2024 · arXiv:2407.13623 · fetched 2026-08-03 · `pdf/2407.13623.pdf`

## Substantiates
- **whitepaper §5.3/§5.4 — the embedding-vs-body parameter split.** SCMD's `ms16k` tokenizer puts
  a 16,384-row tied embedding into a 47.0M-parameter pilot — **8.4M, 18% of the model** [d]. This is
  the only source that fits an explicit law for how vocabulary parameters should scale against
  non-vocabulary parameters, over models from 33M to 3B.
- **§2.3 / C2 — the data-constrained correction.** Its Figure 7 measures how the optimal vocabulary
  moves when data rather than compute is the binding constraint, which is SCMD's regime exactly.

## Verified quotes

> "We investigate how vocabulary size impacts LLM scaling laws by training models ranging from 33M
> to 3B parameters on up to 500B characters with various vocabulary configurations." — Abstract

> "the optimal vocabulary size depends on the compute budget, with larger models requiring larger
> vocabularies. Most LLMs, however, use insufficient vocabulary sizes." — Abstract

> "A larger vocabulary size improves tokenization fertility" — §1

> "However, the risk of under-fitting for rare tokens increases with larger vocabulary sizes,
> especially in the data-constrained regime" — §1

> "Thus, the optimal vocabulary size needs to be determined by taking the training data and the
> non-vocabulary parameters into account." — §1

> "Our prediction also suggests that vocabulary parameters should be scaled slower than
> non-vocabulary parameters" — §1

> "when available data is the bottleneck, the optimal vocabulary size decreases empirically, i.e.
> 16K" — §4.3

> "This is a mechanism to prevent over-fitting." — §4.3

> "Conversely, when training on excessive amounts of data, e.g., Llama3-8B uses much more training
> tokens than what would be compute-optimal for its budget, the optimal vocabulary size increases"
> — §4.3

> "It is also important to note that expanding the vocabulary size also increases the computational
> demands during inference." — §4.3

### The fitted law and the smallest point on the grid

The relation between non-vocabulary parameters `N_nv` and optimal vocabulary parameters `N_v^opt` is
a power law with exponent **γ ≈ 0.83 < 1**, fitted over `N_nv` from 33M to 1.13B. The published
prediction table starts at `N_nv = 3B → V^opt ≈ 37–43K`; SCMD's tiers are two to three orders of
magnitude below its smallest tabulated row, and *below* the smallest model in the fit.

The data-constrained arm is the directly applicable one: holding `N_nv = 302M` fixed and shrinking
the data, the empirically best vocabulary among `{8K, 10K, 16K, 24K, 32K, 48K}` moves **16K → 10K**.

## Caveats
- **Decoder-only autoregressive LMs on English web text (SlimPajama), single pass**, evaluated on
  BPB-normalised loss and zero-shot benchmarks. Not masked diffusion, not code, not Lean, and not
  a tied *joint* `[vocab ; pointer]` head — SCMD's output softmax has 64 extra columns whose logits
  come from encoder states rather than from the embedding table.
- **Extrapolating a 33M–3B power law down to 47M is inside the fit's range but at its very edge**,
  and the paper's own contribution is that people *under*-size vocabularies at the large end. The
  small end is where its data is thinnest.
- **"Optimal" here is compute-optimal loss, not verified pass@1.** The whole `lourie2025unreliable`
  / `tay2022scale` caution about loss-selected choices applies: a vocabulary chosen to minimise BPB
  is not necessarily the one that maximises the rate at which a Lean proof round-trips.
- **Lean is not English.** `ms16k` was selected at S4 on measured chars/token (3.8206), holdout
  recovery (408/408), `<unk>` count (0) and the `Ly = 384` overflow rate (0.69%) — all of them
  measured on mathlib, all `[m]`. Those are stronger evidence for SCMD's specific corpus than any
  scaling law fitted on web text.

## What it settles for SCMD
**`ms16k` is defensible and is more likely to be *large* than small for `pilot-40M` — which is
useful, because the tie makes the embedding expensive.**

Two consequences worth writing down:
1. **The 18% embedding share at `pilot-40M` is a real cost and the literature does not say to pay
   more.** The law scales vocabulary parameters *slower* than body parameters (γ ≈ 0.83), and SCMD
   is 60× below the smallest tabulated prediction. Nothing here argues for a larger vocabulary; the
   data-constrained arm argues for a smaller one.
2. **SCMD's regime pushes the optimum down twice over.** Data-constrained (`16K → 10K` at 302M) and
   small-model — both directions the same way. If P4 ever wants embedding parameters back, shrinking
   the vocabulary is the move this paper supports, and S4's `[S4.thresholds]` frontier already has
   the machinery to re-measure chars/token and `Ly` overflow at a smaller vocabulary. **It is not a
   change to make blind**: `ms32k` vs `ms16k` was already measured at S4 and the alignment and
   round-trip properties are what the tokenizer is gated on, not compression.
