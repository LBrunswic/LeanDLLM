# Round 1: summary (2026-10-05)

**Scope.** 25 records screened, 15 read. Tiers: T2 ×8, T3 ×6, T4 ×1. Every quote verified
(`verify-quotes`: all notes ok). The project library's notes are read alongside and cited by key with
the prefix `lib:`. They carry their own verified quotes in `~/LeanDLLM/references/notes/` and in the
architecture KB (`arch:`):
- `lib:kasai2021deepshallow`, `lib:xu2021tradinglayers`, `lib:dejong2023fido`, `lib:tay2022scale`,
  `lib:zhang2025redllm`;
- `arch:arriola2025encoder` (E2D2), `arch:deschenaux2025partition` (PGM), `arch:jong2023pre`
  (LUMEN).

## Findings per question

### Q1. Which split wins depends on how much of the output is *composed* rather than *read off* the input

**Encoder-heavy wins where the output is mostly determined by understanding the input:**
- **Translation:** `lib:xu2021tradinglayers`, 8-4 best at constant depth (T2); `lib:kasai2021deepshallow`,
  12-1 ≈ 6-6 for autoregressive decoding (T2).
- **Summarisation:** `shleifer2020pre` (T3). Decoder layers can be cut 12→3 with small ROUGE loss.
- **Speech recognition:** `gandhi2023distil` (T3). The decoder can go 32→2 for +2.1 WER; halving the
  encoder costs a further +3.1.
- **Extractive QA (SQuAD):** `elfeki2025return` (T4, small differences).
- **Knowledge and comprehension:** `zhang2025encoder` (T3). A 9B encoder over a 2B decoder moves MMLU
  46.8→60.3 and TriviaQA 51.2→66.2 against 2B-2B.

**Decoder capacity matters where the output must be composed:**
- **Multi-step reasoning:** `zhang2025encoder`. The same 9B encoder buys nothing on BBH (51.9→51.6) or
  MATH-500 (24.2→23.6). Reasoning is bounded by the 2B decoder. [V]
- **Iterative / non-autoregressive decoding:** `lib:kasai2021deepshallow`. The same deep-encoder /
  shallow-decoder trade **fails**: "an NAR decoder requires more layers to learn target word ordering".
  [V, T2]
- **Retrieval-augmented QA with many passages:** `lib:dejong2023fido`. Shrinking the decoder from XL
  back to Base costs −3.4 EM on average (NQ 48.2→46.3, TQA 67.3→64.9, WebQ 46.8→41.0). [V, T2]
- **Code generation:** `li2022competition` (T2) and `wang2023codet5` (T2) ship shallow-encoder /
  deep-decoder splits (AlphaCode 4/24 … 8/56) **without ablating them against a balanced split**. That
  makes it a design convention, not evidence.
- **Essay writing:** `elfeki2025return` (T4). Weak and reversed under distillation.

**The one controlled ablation** (`xue2021byt5`, T2) favours the heavy encoder (36/12 > 24/24 and
12/36) on XNLI, TyDiQA *and* XSum. The authors tie it to **byte-level input**: "the encoder stack must
stand in for the missing high-capacity token embedding matrix". The same switch on subword mT5 buys a
third as much. [V]

### Q2. Many independently encoded passages, short output

- **FiDO** (`lib:dejong2023fido`): the decoder is where the work is; layer-sparse cross-attention
  costs about 0.2 EM.
- **LUMEN** (`arch:jong2023pre`): passages must be conditioned on the question in some live layers,
  and smaller models need a larger live fraction.
- **Where the compute goes:** the encoder takes 86% of FLOPs; the decoder's cost is reading the
  memory.

### Q3. Depth for reasoning

Single-stack evidence (`petty2023impact` T2, `tian2024physics` T3, `kohli2026loop` T2,
`yehudai2025compositional` T2):
- Depth beats width for multi-step dependency resolution up to a saturation point. Tian: 4→8 layers is
  worth about 20 points and 8→20 about 3.5.
- At 41M the perplexity optimum is 4–5 layers at d 512 (Petty).
- Depth alone does not buy out-of-distribution or structural composition (Petty, Kohli).
- Theory: one layer per composition level, with chain-of-thought or iterations substituting for depth
  (Yehudai).
- **Mechanism** (Tian): the depth-hungry step is *planning over the input*, i.e. deciding which facts
  are needed. None of these papers separates generating-stack depth from input-stack depth.

### Q4. Encoder-decoder diffusion

- **E2D2** (`arch:arriola2025encoder`): encoder-heavy, but it re-encodes decoded blocks, so its
  encoder does part of the generating.
- **PGM** (`arch:deschenaux2025partition`): balanced 6/6 is best on LM1B, 10/2 worst.
- **Whisfusion** (`kwon2025whisfusion`, T3): a 24-layer masked-diffusion decoder over a frozen speech
  encoder, with no split ablation.
- **Sedykh** (`sedykh2026not`, T3): in unconditional MDLM, full depth matters in the middle of the
  trajectory (t ≈ 0.4–0.6); the ends tolerate 4 blocks.

## Consensus (at least two T1/T2 sources)

- When the output is a near-deterministic function of an input the model must understand
  (translation), an autoregressive decoder can be shallow:
  `lib:kasai2021deepshallow`, `lib:xu2021tradinglayers`.
- When decoding is non-autoregressive or iterative, the decoder needs more layers:
  `lib:kasai2021deepshallow`, with PGM's 10/2 being worst.
- Depth helps multi-step composition more than width, up to a saturation point:
  `petty2023impact`, `kohli2026loop`, `yehudai2025compositional`.

## Contradictions

- **ByT5 (heavy encoder wins on generation too) vs FiDO and T5Gemma (decoder bounds the hard
  part).** Likely reasons:
  - ByT5's input is bytes and its tasks are not multi-step, so the encoder builds a lexicon;
  - FiDO's decoder must fuse many passages;
  - T5Gemma's reasoning tasks are compositional.
  This is a task difference, not a conflict.
- **E2D2 (encoder-heavy diffusion) vs Kasai (iterative decoders need depth).** E2D2's encoder
  re-encodes decoded blocks and its sampling is one token per step, so its decoder is closer to
  autoregressive.
- **Petty (shallower than typical suffices) vs Tian and Kohli (depth keeps mattering).** Bounded
  nesting vs multi-hop dependency.

## Gaps

- No controlled encoder/decoder split ablation at 40–100M with a non-autoregressive decoder.
- None on code synthesis or theorem proving.
- None with a pointer/selection output.
- Effect of vocabulary size on the optimal split: Wies 2021 cited, not read.
- Matched-FLOP encoder-decoder vs decoder-only: Wang 2022 ICML not read.
- Decoder-depth ablations in non-autoregressive / mask-predict machine translation: not read.

## Vocabulary learned

"vocabulary bottleneck" (Wies), "soft lexicon", "unbalanced encoder-decoder", "cross-attention
warmup", "layer-sparse cross-attention (LSA)", "live encoder", "shrink and fine-tune", "planning
over the input", "recurrent depth", "structural vs lexical generalization", "asymmetric seq2seq".
