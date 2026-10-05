# Synthesis — encoder vs decoder depth allocation, by task (2026-10-05)

**KB contents.** 20 works read across two rounds (T2 ×11, T3 ×8, T4 ×1), with every quote verified.
The synthesis also draws on eight notes in the project's other libraries, cited by prefix:
- `lib:`, in `~/LeanDLLM/references/notes/`: `kasai2021deepshallow`, `xu2021tradinglayers`,
  `dejong2023fido`, `tay2022scale`, `zhang2025redllm`;
- `arch:`, in the untracked architecture KB: `arriola2025encoder` (E2D2), `deschenaux2025partition`
  (PGM), `jong2023pre` (LUMEN).

Each statement carries a claim grade and a confidence. Confidence is **high** when several T1/T2
sources agree, **medium** for one T2 or several T3, and **low** for T3/T4 only or contested.

## The answer in one line

**The task decides the split.** Where the output is mostly *read off* an input the model must
understand (translation, extractive QA, speech recognition, summarisation, knowledge lookup), an
autoregressive decoder can be shallow and capacity belongs in the encoder. Where the output must be
*composed* (multi-step reasoning, fusing many retrieved passages, iterative non-autoregressive
decoding), the decoder bounds quality. No published controlled ablation sits at SCMD's point:
- an iterative masked-diffusion decoder;
- a composed, structured output with pointers;
- a many-slot input;
- 40–100M parameters.

## Task type → which split wins

| task type | what wins | evidence | strength |
|---|---|---|---|
| Machine translation, autoregressive decoding | encoder-heavy; decoder can drop to 1 layer | `lib:kasai2021deepshallow` (12-1 ≈ 6-6, 2.5× faster); `lib:xu2021tradinglayers` (8-4 best at constant depth, +0.65 BLEU over 6-6) | **high** (two T2, controlled) |
| Machine translation, **iterative non-autoregressive** decoding | the decoder needs its layers; deep-encoder/shallow-decoder **fails** | `lib:kasai2021deepshallow`: "an NAR decoder requires more layers to learn target word ordering". DisCo (`kasai2020non`) is not independent. | **medium** (one T2) |
| Summarisation | decoder can be cut 12→3 with small loss; collapses at 1 on XSum | `shleifer2020pre` (T3); `elfeki2025return` XSum flat (T4) | medium |
| Speech recognition | encoder "paramount"; decoder 32→2 for +2.1 WER | `gandhi2023distil` (T3); Whisfusion's diffusion decoder is large but not ablated (`kwon2025whisfusion`) | medium |
| Knowledge / comprehension (MMLU, TriviaQA, BoolQ, SQuAD) | more encoder helps a lot | `zhang2025encoder`: 9B-2B vs 2B-2B, MMLU 46.8→60.3, TriviaQA 51.2→66.2 (T3); `elfeki2025return` SQuAD (T4) | medium |
| **Multi-step reasoning** (BBH, MATH) | a bigger encoder buys **nothing**; the decoder bounds it | `zhang2025encoder`: BBH 51.9→51.6, MATH-500 24.2→23.6 with the encoder grown 2B→9B (T3) | medium-low (one unbalanced pair, not iso-param) |
| **Retrieval QA over many passages** (FiD) | **decoder-heavy**: a Base→XL decoder over a Base encoder; shrinking it back costs −3.4 EM on average | `lib:dejong2023fido` (T2); LUMEN: passages need question-conditioned layers, and more of them in small models (`arch:jong2023pre`, T2) | **medium-high** |
| Code generation | shallow-encoder/deep-decoder **by convention** (AlphaCode 4/24…8/56; CodeT5+) | `li2022competition`, `wang2023codet5`: never ablated against a balanced split | low (no ablation) |
| From-scratch generation pretraining | deep decoder wins autoregressive continuation only, **not span infilling** | `li2023openba`: 6/18 vs 12/12 vs 18/6, curves only (T3) | low |
| Byte-level input | heavy encoder (36/12 > 24/24, 12/36) on all three tasks, generation included | `xue2021byt5` (T2). Its stated mechanism, vocabulary rank below width, is **scoped out** at V > d by `wies2021which` (T2) | high, but **does not transfer** to V = 2,560 > d = 512 |
| Diffusion, encoder re-encodes decoded blocks | encoder-heavy (20/8, 28/4, 10/2) | `arch:arriola2025encoder` (E2D2, T2). Its encoder does part of the generating and it samples about one token per step | medium, **different regime** |
| Diffusion, masked/partition, perplexity | balanced best (6/6 32.69; 4/8 32.84; 8/4 32.83; 10/2 33.55 worst) | `arch:deschenaux2025partition` (PGM, T2), LM1B | medium |

## Per research question

**Q1. Which split wins, by task.**
- It depends on how much of the output is composed rather than read off the input [P, medium].
- Encoder-heavy wins for input-determined outputs under autoregressive decoding [V, high].
- Decoder capacity bounds multi-step reasoning [V, medium-low] and multi-passage fusion [V,
  medium-high].
- Pretraining loss does not separate the splits: `elfeki2025return` reports identical pretraining
  perplexity (2.81 ± 0.02) across 12/32, 22/22 and 32/12, with differences only after fine-tuning
  [V, T4]. That agrees with `lib:tay2022scale`'s upstream/downstream dissociation [V, T2].

**Q2. Many slots, short output.**
- The decoder is where the work is (`lib:dejong2023fido`) [V, medium-high].
- An encoder that reads each item without the query loses quality. Smaller models need more
  query-conditioned layers (`arch:jong2023pre`) [V, T2].
- The decoder's cost is reading the memory. Layer-sparse cross-attention (one cross-attention layer
  in six) costs about 0.2 EM (`lib:dejong2023fido`) [V].

**Q3. Depth for reasoning (single-stack evidence).**
- Depth beats width for multi-step dependency resolution and saturates. `tian2024physics`: 4→8
  layers is worth about 20 points and 8→20 about 3.5 [V, T3].
- At 41M and d = 512 the perplexity optimum is 4–5 layers (`petty2023impact`) [V, T2].
- Depth does not buy out-of-distribution or structural composition (`petty2023impact`,
  `kohli2026loop`) [V].
- Theory: one layer per composition level; iterations or chain-of-thought substitute for depth
  (`yehudai2025compositional`) [V, T2].
- **Mechanism:** the depth-hungry step is planning over the input, i.e. which facts are needed
  (`tian2024physics`) [P].
- Nothing separates generating-stack depth from input-stack depth [gap].

**Q4. Encoder-decoder diffusion.**
- Two tested families, in opposite directions and in different regimes:
  - E2D2 is encoder-heavy, but its encoder re-reads generated blocks;
  - PGM is balanced-best on perplexity.
- In unconditional masked diffusion, full depth matters mid-trajectory (t ≈ 0.4–0.6), and the
  extreme steps tolerate 4 blocks (`sedykh2026not`) [V, T3].
- That rule, measured at 1,000 steps, conflicts with a few-step conditional decoder whose first,
  fully masked step dominates quality (`kwon2025whisfusion`) [C].

## What transfers to SCMD's task

SCMD reads a target and about 50 (up to 128) independently encoded premise slots, about 3,600 real
tokens. The encoder never sees the target while encoding a slot. It writes a short proof (mean 35.5
fitted tokens) by **iterative masked denoising**, citing slots by **pointer**, and the result is
**verified**. Against the table:

1. **Iterative non-autoregressive decoding** argues against a shallow decoder
   (`lib:kasai2021deepshallow`) [medium].
2. **A composed, verified output** (proof steps; reasoning-like) argues that the decoder bounds
   quality (`zhang2025encoder`) [medium-low].
3. **Many slots read independently, with selection among them**, is FiD's regime: decoder-heavy wins
   there (`lib:dejong2023fido`). But slots that never see the target need query-conditioned layers
   somewhere (`arch:jong2023pre`). In SCMD the only place the target meets a premise is the decoder's
   cross-attention, which is another reason to deepen the decoder rather than the encoder [P, my
   inference].
4. **Vocabulary.** V = 2,560 > d = 512, so the byte-level "encoder stands in for the embedding" case
   (`xue2021byt5`) does not apply (`wies2021which`) [P].
5. **Infilling, not continuation.** The one from-scratch split ablation finds the deep decoder's edge
   only on continuation (`li2023openba`) [low]. This is the main caution: masked denoising is closer
   to infilling.
6. **Balanced is a credible default for masked-diffusion perplexity** (PGM, 6/6 best; 4/8 within
   0.15 PPL of it). This is perplexity, not task success [medium].
7. **Saturation.** Single-stack depth gains saturate (Tian 8→20: about +3.5). A 12-layer decoder at
   d = 512 is likely past the steepest part [low].

**Net reading.** Every task property of SCMD that the literature has measured (iterative decoding,
composed and verified output, multi-slot fusion, a vocabulary above width) points away from an
encoder-heavy split and towards decoder capacity. **Confidence: medium.** Each point rests on one or
two sources, none at SCMD's scale or in its exact regime, and OpenBA's infilling result and PGM's
balanced optimum argue for not going to an extreme.

## Implications for the 4+6 / 2+9 / 3+10 / 2+12 ladder

1. **Keep the ladder, and drop 2+12.**
   - **4+6** (control) and **2+9** (iso-parameter, 47.0M) test the direction at equal parameters.
   - **3+10** (54.4M, 0.49× the shipped cost) tests the decoder-capacity reading with a less starved
     encoder.
   - **2+12** pairs the most extreme encoder cut with the deepest decoder. That is the region where
     OpenBA's infilling caveat and PGM's 10/2-worst result predict a loss, and where single-stack
     depth gains are likely saturated. It is the arm least likely to win and the costliest to sample
     (draw cost scales with decoder depth).
2. **Read the ladder by verified pass@k on a fixed slice, never by NELBO.** Pretraining loss is flat
   across splits and does not rank them (`elfeki2025return`, `lib:tay2022scale`). The pre-registered
   rule already uses pass@k with a gold-slot-rank guard for the encoder; keep both.
3. **Add a cheap fourth arm if the decoder arms win: 3+10 with layer-sparse cross-attention**
   (cross-attention every 2nd or 3rd decoder layer, `lib:dejong2023fido`). §6 of the review found the
   decoder's cost is reading the memory (dec-read 0.36 of compute at 3+10). LSA attacks exactly that
   at a measured quality cost of about 0.2 EM in FiD.
4. **The target-blind slot encoder is a separate lever from depth** (`arch:jong2023pre`). If the
   gold-slot-rank guard fires on the shallow-encoder arms, the remedy indicated is one
   target-conditioned ("live") encoder layer, not more encoder depth.

## What the literature does not settle

- Any encoder/decoder split ablation with an iterative or masked-diffusion decoder on a downstream
  task.
- Any split ablation on code synthesis, math or theorem proving at matched parameters or compute.
- Anything at 40–100M except single-stack depth (Petty).
- Pointer/selection outputs.
- How denoising steps trade against decoder depth (`yehudai2025compositional` suggests iterations
  can substitute for depth; untested in diffusion LMs).

## Recommended reading order

1. `lib:kasai2021deepshallow`: autoregressive vs iterative, the closest regime.
2. `lib:dejong2023fido`: many passages, decoder-heavy, layer-sparse cross-attention.
3. `zhang2025encoder`: the per-task table (comprehension vs reasoning).
4. `xue2021byt5` with `wies2021which`: a controlled ablation and why it does not transfer.
5. `li2023openba`: the infilling caveat.
6. `arch:deschenaux2025partition`: masked diffusion, balanced best.
7. `tian2024physics`: the depth mechanism (planning over the input).
8. `arch:jong2023pre`: target-conditioned slot layers.
