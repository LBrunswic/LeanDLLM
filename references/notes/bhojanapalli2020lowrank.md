# bhojanapalli2020lowrank — Low-Rank Bottleneck in Multi-head Attention Models

Srinadh Bhojanapalli, Chulhee Yun, Ankit Singh Rawat, Sashank J. Reddi, Sanjiv Kumar
ICML 2020 · arXiv:2002.07028 · fetched 2026-08-03 · `pdf/2002.07028.pdf`

## Substantiates
- **whitepaper §5.2 — `head_dim` and head count at a small `d_model`.** SCMD's spec sets
  `d_model = 512` with 8 heads, i.e. `head_dim = 64`, by the `d/h` convention. This is the paper
  that says the convention is a bottleneck and that head size should be chosen against the
  **sequence length**, not against `d_model`.
- **§5.3 — why a narrow model can still be capable.** Its practical claim is that decoupling head
  size from `d_model` lets a *smaller* embedding match a larger one, which is directly the trade
  `pilot-40M` faces with an 8.4M tied embedding inside 47.0M parameters.

## Verified quotes

> "our analysis highlights that the scaling between the number of heads and the size of each head in
> the current architecture gives rise to a low-rank bottleneck in attention heads" — Abstract

> "As a solution we propose to set the head size of an attention unit to input sequence length"
> — Abstract

> "We prove that reducing the head size to a value below the input sequence length harms the
> representation power of each head" — §1

> "This is because a smaller head size introduces a rank constraint on the projection matrices in
> each" — §1

> "This fixed head size is also independent of both the number of heads and the embedding size of
> the model. This allows us to train models with a relatively smaller embedding size (hence fewer
> parameters) without affecting the head size." — §1

> "We show that with the fixed head size Transformers trained with an embedding size of 512 can
> match the performance of the BERT" — §1

> "This result shows that the projection dimension dq = dk = d needs to be larger than the sequence
> length n for the attention unit to be able to represent any desired context P." — §2.2, after
> Theorem 1

> "this is consistent with the empirical observation in Table 1 that increasing h beyond 8 results
> in performance degradation in BERT" — §2.3

> "Since the sequence length is fixed from the data/task at hand, the only way to increase the
> number of heads without introducing the low-rank bottleneck is by increasing the embedding size
> d. This is a fundamental limitation of the currently dominant head size heuristic" — §2.3

> "The downside is, unlike the standard MultiHead, the number of parameters per layer increases with
> the number of heads." — §3

## Caveats
- **Theorem 1 is about representing an *arbitrary* target attention distribution for a single
  example**, not about what a trained model needs. Real models train fine with `head_dim = 64` at
  sequence length 512 or 2,048; the theorem bounds the worst case, and the paper says so
  ("Even though this result describes a single example sequence case").
- **The experiments are BERT-family bidirectional encoders on LM1B / MNLI / SQuAD**, at
  `n = 128` for most of BERT's pretraining and `d` from 256 to 1,024, single pass. No
  encoder-decoder, no diffusion, no cross-attention arm at all — and cross-attention is where
  SCMD's sequence-length asymmetry is extreme (`384` queries against `5,248` keys).
- **The fix costs parameters.** `FixedMultiHead` makes per-layer parameters grow with `h`, so the
  "smaller embedding, same quality" claim is a *net* accounting over the whole model, not a free
  change. At SCMD's scale the embedding is 8.4M of 47.0M [d] and the attention blocks are ~1.05M
  per layer at `d = 512` [d], so the arithmetic has to be redone rather than assumed.
- **`tay2022scale` (held) measured the opposite conclusion empirically** in a T5 encoder-decoder:
  "*Overall, it does seem like `d_kv` and `NH` does not influence the Pareto frontier as much as
  other knobs*". That is a downstream-quality Pareto statement over 100+ checkpoints; this is a
  representational-capacity theorem plus a perplexity curve. They are not formally in conflict, and
  a P4 proposal to change head geometry has to say which one it is relying on.

## What it settles for SCMD
**It converts "8 heads of 64" from an unexamined default into a knob with a stated failure mode, and
it names the axis SCMD's geometry stresses most.** Under the paper's criterion, `head_dim` should be
compared to *sequence length*: SCMD's decoder canvas is `Ly = 384` and its premise slots are
`Lp = 80`. A `head_dim = 64` head is below both, and far below the 384 the decoder self-attention
sees.

Three readings, in decreasing confidence:
1. **The premise encoder is fine.** Each slot is `Lp = 80` positions under a block-diagonal mask, so
   the effective `n` per encoder attention unit is 80 — within a factor of 1.25 of `head_dim = 64`.
   The bottleneck argument barely bites where SCMD spends most of its encoder FLOPs.
2. **The decoder is where it bites**, at `n = 384` against `head_dim = 64` — a 6× shortfall, larger
   than BERT-base's (128 against 64). If SCMD ever sees the decoder failing to hold a global
   constraint over the canvas, this is a mechanism to check before adding layers.
3. **Head count above 8 at `d = 512` is the one thing to avoid.** The paper's own reading of BERT's
   numbers — degradation past `h = 8` at `d = 1024`, `n = 128` — is a warning against "more heads
   at fixed `d`", which is the cheapest-looking way to change attention geometry and the one this
   theorem says is actively harmful.
