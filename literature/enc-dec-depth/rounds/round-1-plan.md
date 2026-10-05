# Round 1 — query plan (2026-10-05)

## Already known: read first, not re-read

**In `~/LeanDLLM/references/notes/`:**
- `kasai2021deepshallow`. Machine translation. Deep-encoder/shallow-decoder works for **autoregressive**
  decoding and **fails for iterative non-autoregressive** decoding: "an NAR decoder requires more
  layers".
- `xu2021tradinglayers`. Machine translation. Trading decoder layers for encoder layers at constant
  depth helps BLEU, peaking at 8-4.
- `dejong2023fido`. Fusion-in-decoder QA. The encoder takes 86% of FLOPs and the decoder 87% of
  inference time.
- `tay2022scale`. T5 shape sweeps, judged on downstream tasks.
- `zhang2025redllm`. Encoder-decoder against decoder-only at 150M–8B.

**In the untracked architecture KB:**
- `arriola2025encoder` (E2D2). Encoder-heavy splits on summarisation, translation and GSM8K. A
  decoder-depth sweep appears as a plot only.
- `deschenaux2025partition` (PGM). LM1B perplexity. 6/6 is best and 10/2 is worst.
- `jong2023pre` (LUMEN). In retrieval QA, the live fraction of layers that must see the question
  grows as the model shrinks.

## Gaps this round targets

| # | query (source) | targets |
|---|---|---|
| 1 | AlphaCode "shallow encoder" "deep decoder" asymmetric (web + openalex) | code generation's split, Q1/Q3 |
| 2 | "asymmetric encoder-decoder" layers code generation / program synthesis | Q1/Q3 |
| 3 | transformer depth compositional generalization / multi-step reasoning, controlled depth (arxiv) | Q3 |
| 4 | "depth" "width" reasoning small language models math (arxiv) | Q3 at small scale |
| 5 | number of decoder layers fusion-in-decoder / FiD-Light / decoder cross-attention layers | Q2 |
| 6 | non-autoregressive / mask-predict decoder layers ablation | Q1/Q4, extends Kasai |
| 7 | encoder-decoder diffusion language model decoder depth (arxiv, `--since 2024`) | Q4 |
| 8 | neural theorem proving encoder-decoder premise retrieval generation architecture | Q3 |
| 9 | "encoder depth" "decoder depth" summarization / speech recognition (shallow decoder) | Q1 |
| 10 | **adversarial:** "deep decoder" does not help, or encoder depth matters more for generation | against the decoder-heavy reading |
| 11 | survey: encoder-decoder vs decoder-only architecture comparison for reasoning tasks | Q1/Q3 context |
| 12 | depth-bounded computation: transformers' depth and the serial steps they can compose (theory) | Q3 mechanism |

Run sequentially. OpenAlex and arXiv for each row; `WebSearch` for rows 1, 3, 7 and 10.
