# Tokenizer benchmark — SCMD's tokenizers against standard and prover tokenizers (2026-09-13)

**NOT A GATED MEASUREMENT.** Nothing here is in `config/gates.toml`; every figure is report-only.
Re-derive: `python tools/measure/tokenizer_bench.py train-controls` then
`python tools/measure/tokenizer_bench.py run --out $data_root/tokbench/run-<stamp>` (node1, CPU, ~2 min).
Artifact: `$data_root/tokbench/run-2026-09-13/bench.{json,md}` on node1.

## What was asked, and the one assumption

The maintainer asked for SCMD's custom tokenizers to be benchmarked against "BEPO or any other
standard tokenizer", and against Lean-specific tokenizers other teams propose. **"BEPO" was read as
BPE** — no tokenizer of that name exists in the repo or its reference library; if something else was
meant, this benchmark takes a new `EXTERNAL` entry and nothing else changes.

## The population, and the contamination that favours the other side

The seed-0 **holdout**: 408 mathlib files (4,514,576 characters) and the **10,051** theorem blocks
extracted from them. SCMD's tokenizers never saw it. The external tokenizers were trained on web data
that may include mathlib from GitHub — which would favour *them*. The survey's proxy suggests their
merges were not shaped by it (no standard vocabulary has an entry containing `Finset`, `simp_all`,
`linarith`, `Tendsto` or `nhds`), but that is weak evidence and it is stated, not corrected.

## The control that makes the comparison mean something

`vanilla-bpe:16k` / `:32k` are **textbook byte-level BPE (GPT-2's recipe) trained here on the same
train split at the same vocab sizes and `min_frequency`**. Every difference between `ours:ms16k` and
`vanilla-bpe:16k` is SCMD's Lean-specific design — character alphabet, Metaspace, the layout codec,
delimiter isolation — and nothing else. Without it, comparing against GPT-4's tokenizer mostly
measures a 6x vocabulary difference.

## Results
| tokenizer | family | V | emb params @d=512 | chars/tok | round-trip files | proof tok mean | p99 | >Ly=384 | span-exact | ident clean | tok/ident |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `ours:ms16k` | SCMD (Metaspace BPE + layout codec) | 16,384 | 8.4M | 3.8206 | 408/408 | 31.65 | 378 | 0.009651 | 0.993434 (S5 0.993434) | 0.596373 | 3.274 |
| `ours:ms32k` | SCMD (Metaspace BPE + layout codec) | 32,768 | 16.8M | 4.0888 | 408/408 | 29.21 | 346 | 0.008755 | 0.990345 (S5 0.990345) | 0.559397 | 2.79 |
| `vanilla-bpe:16k` | byte-level BPE, same split + vocab (CONTROL) | 16,384 | 8.4M | 2.9439 | 408/408 | 46.21 | 543 | 0.016516 | 0.968931 | 0.992898 | 5.498 |
| `vanilla-bpe:32k` | byte-level BPE, same split + vocab (CONTROL) | 32,768 | 16.8M | 3.0018 | 408/408 | 45.58 | 543 | 0.01572 | 0.968716 | 0.99284 | 5.378 |
| `bytes` | used by ReProver / Lean Copilot / LeanAgent (ByT5) | 256 | 0.1M | 0.9565 | 408/408 | 135.3 | 1568 | 0.07253 | 1.0 | 1.0 | 18.522 |
| `hf:gpt2` | used by GPT-f, PACT, Thor, Magnushammer (GPT-2/3 BPE) | 50,257 | 25.7M | 2.1963 | 408/408 | 64.28 | 792 | 0.027957 | 0.977599 | 0.993603 | 7.772 |
| `hf:cl100k` | standard (Xenova/gpt-4) | 100,263 | 51.3M | 2.8557 | 408/408 | 45.92 | 532 | 0.015919 | 0.976183 | 0.983097 | 5.13 |
| `hf:o200k` | standard (Xenova/gpt-4o) | 200,000 | 102.4M | 2.741 | 408/408 | 48.5 | 559 | 0.017511 | 0.976183 | 0.984329 | 5.249 |
| `hf:llama3` | standard (NousResearch/Meta-Llama-3-8B) | 128,256 | 65.7M | 2.868 | 408/408 | 45.83 | 532 | 0.01572 | 0.976183 | 0.983097 | 5.128 |
| `hf:qwen2.5` | used by Kimina-Prover, Goedel-Prover-V2, BFS-Prover V1/V2, REAL-Prover, Pythagoras-Prover | 151,665 | 77.7M | 2.8737 | 408/408 | 45.65 | 535 | 0.015919 | 0.976183 | 0.983097 | 5.129 |
| `hf:deepseek-prover-v2` | used by DeepSeek-Prover V1/V1.5/V2-7B, Goedel-Prover V1, Leanabell-Prover | 100,018 | 51.2M | 2.3871 | 408/408 | 57.57 | 682 | 0.02348 | 0.976741 | 0.993074 | 6.957 |
| `hf:starcoder2` | standard (bigcode/starcoder2-7b) | 49,152 | 25.2M | 2.5083 | 408/408 | 53.14 | 610 | 0.020495 | 0.975883 | 0.993016 | 6.97 |
| `hf:llemma` | used by Llemma (= CodeLlama) | 32,016 | 16.4M | 2.3365 | 408/408 | 58.59 | 674 | 0.023281 | 0.976269 | 0.993074 | 7.67 |
| `hf:deepseek-v3` | used by DeepSeek-Prover-V2-671B | 128,815 | 66.0M | 2.6988 | 408/408 | 50.17 | 578 | 0.018705 | 0.976999 | 0.985562 | 6.058 |
| `hf:pythia` | used by llmstep | 50,277 | 25.7M | 2.3797 | 408/408 | 58.39 | 687 | 0.023679 | 0.976612 | 0.993074 | 7.263 |
| `hf:leanstatesearch` | used by LeanStateSearch premise retriever (the one Lean-trained tokenizer released) | 30,521 | 15.6M | 2.9237 | 0/408 | 44.87 | 523 | 0.015421 | 1.0 | 0.998474 | 5.508 |
| `hf:flan-t5` | used by LeanNavigator | 32,100 | 16.4M | 1.9557 | 0/408 | 69.53 | 797 | 0.029947 | 0.997254 | 0.998885 | 9.483 |

span-exact: every row by `raw_boundaries`; SCMD's rows also carry S5's gated `align_spans` figure in brackets, so the two definitions are compared on one tokenizer.
A tokenizer whose round-trip column is below 408/408 is LOSSY: it cannot emit a Lean proof, and its other columns describe a text it cannot reproduce.

Statement budget (`Lt = 128`), same population: SCMD ms16k **2.45%** of statements over budget,
vanilla-bpe:16k 3.98%, Qwen2.5 4.90%, DeepSeek-Prover-V2 6.94%, GPT-2 8.64%, bytes 45.7%.

## What it says

**1 · Against the matched control, SCMD's design is worth 1.30x compression at identical vocabulary.**
3.8206 vs 2.9439 chars/token; a proof costs **0.685x** the tokens (31.65 vs 46.21); the fraction of
proofs over `Ly = 384` falls 1.65% -> 0.97%. And going 16k -> 32k buys vanilla BPE almost nothing
(2.94 -> 3.00) while it buys SCMD 3.82 -> 4.09 — the character alphabet is what lets extra merges land
on Lean's Unicode rather than on byte fragments of it (§4 measured byte-level BPE 1.8 chars/token
worse for exactly that reason: `∀ ∃ ↦ ≤ ∈ 𝕜 ℝ` start as three tokens each).

**2 · No lossless tokenizer any team uses compresses mathlib as well as SCMD's 16k, at 2-12x the
vocabulary.** The best external is Qwen2.5 (Kimina-Prover, Goedel-Prover-V2, BFS-Prover, REAL-Prover,
Pythagoras-Prover) at 2.8737 chars/token with 151,665 entries: a proof costs 45.65 tokens against
SCMD's 31.65 (0.693x), and its embedding table at SCMD's `d_model = 512` would be 77.7M parameters —
**larger than the whole 47M pilot**. DeepSeek-Prover-V2-7B's tokenizer (also DeepSeek-Prover V1/V1.5,
Goedel-Prover V1, Leanabell) is worse than the matched vanilla control at 6x the vocabulary: 2.3871,
57.57 tokens per proof, SCMD at 0.550x of it.

**3 · Tactic-span alignment: SCMD 0.9934, every subword competitor 0.969-0.977.** S5's 3.40% token
budget spent on delimiter isolation is what buys this, and `li2025tokdrift` is the outside evidence
that it matters. The four cl100k-regex tokenizers read an identical 0.976183 because span boundaries
are decided by the shared pre-tokenizer regex, not by the merges. `bytes` is 1.0 by construction.

**4 · Identifier cleanliness is SCMD's clear weakness, and it is real.** Only **59.6%** of dotted
identifiers in proofs start and end on token boundaries under ms16k, against **98-99%** for every
byte-level BPE. The mechanism is S4's own documented example: `simp only [Set.mem_setOf]` tokenises as
`▁[Set.mem` + `_setOf]` — the Metaspace pre-tokenizer does not split punctuation from letters, so
brackets, parentheses and commas merge onto names (`' [Prod'`, `' Function.comp_def]'`, `'_inv,'`).
Pointer LABELS are unaffected (they are built by cutting the codec string at each occurrence, render
exact 1.0), but any use of the tokenizer on names outside that path — a name-level channel, a copy
mechanism, a constrained decoder over identifiers — inherits it. It is the one column where the
matched control beats SCMD, and it is a single pre-tokenizer rule away from being tested.

**5 · The one released tokenizer trained ON Lean cannot emit Lean.** LeanStateSearch's WordPiece
(arXiv 2501.13959, premise retrieval) round-trips **0 of 408** files and 6.4% of fragments, with
34,408 `<unk>` on the holdout — it discards whitespace, which is fine for a retriever and disqualifying
for a generator. flan-t5 (LeanNavigator's generator) round-trips 0/408 with 136,788 `<unk>`: this is
the failure LeanDojo cited for choosing bytes, measured.

**6 · Bytes (ReProver, Lean Copilot, LeanAgent) are lossless and perfectly aligned, and cost 4.27x
SCMD's tokens per proof** — 7.25% of proofs and 45.7% of statements over SCMD's budgets.

## The field, from the survey (`doc/lean-tokenizers-survey-2026-09-13.md`)

**No released prover modifies its tokenizer for Lean.** Every open prover's `tokenizer.json` was
fingerprinted (regular vocabulary + merges) against its base model's and is identical; the only
additions are chat, tool or mask special tokens. The field reduces to six tokenizers plus ByT5 bytes,
and five of them are benchmarked above. **Not measured:** InternLM2 (StepProver, InternLM2-Math-Plus,
Lean-STaR) ships only a SentencePiece `.model` and node1's environment has no `sentencepiece` — adding
it means an environment change this benchmark did not make. Dedicated formal-language tokenizers
without released artifacts (Passport 2204.10370 for Coq identifiers, EvoGPT-f 2402.16878) could not be
measured. Published tokenizer comparisons on Lean are essentially absent; the survey's two figures
(RUC recall@5 23.81 -> 25.81, EvoGPT-f vocab entropies) were read through a summary and must be
re-extracted from the PDFs before being quoted.

## Two corrections made while measuring, both recorded in the tool

* The boundary rule first allowed whitespace glued to a token's start but not its end; every
  cl100k-regex tokenizer then read **0.695232** span-exact, identical to six decimals across four
  vocabularies. The rule is now symmetric; the true figure is 0.976183.
* SCMD's codec-to-raw offset map put the codec's prepended space at raw position -1, which a slice
  reads from the end of the string; identifier cleanliness first read 0.470. Clamped; it is 0.596 on
  the full population (0.689 on the 300-block smoke).

Both are pinned by `tests/unit/test_measure_tokenizer_bench.py`. S5's gated `align_spans` and the raw
rule agree exactly on SCMD's rows (0.993434 both), so the two definitions are compared on one
tokenizer rather than assumed equivalent. (The published S5 figure 0.9967 is over the whole corpus;
this is the holdout only.)

## What this does not claim

Compression is not proving. Nothing here says a model trained on another tokenizer would prove less —
only what each tokenizer costs in sequence length, vocabulary and alignment at SCMD's fixed geometry.
A downstream comparison would be a training run per tokenizer and is not proposed here.
