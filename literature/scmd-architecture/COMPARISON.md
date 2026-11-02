# Comparison — SCMD's objective and corpus v5b against the literature

**Status: NOT A GATED MEASUREMENT.** Nothing here is an `[m]` figure for a report, and no gate,
config or plan document moves. Every number is reproducible from `measure/` (node1, 2026-09-27):

```bash
PY=(env PYTHONNOUSERSITE=1 ~/miniconda3/envs/scmd/bin/python)
"${PY[@]}" measure/units.py          # ~90 s at 12 workers: lexes and scores every declaration
"${PY[@]}" measure/measure.py --freq # ~60 s: tables, cost model, token frequencies
```

Outputs: `measure/out/measure.json`, `measure/out/extra.json`, `measure/out/units.npz`.

## Reading notes

- **Corpus.** `corpus_v5b`, 698,736 rows, `corpus_id 51d33d31fb7f2b5e`. 22.5% of its rows cite a
  premise outside BASE (the defect that put `corpus_v5c` on hold). Lengths are barely affected by
  that defect; premise counts are lower bounds.
- **Two unit systems.**
  - *ms16k*: the tokens the shard ships, vocabulary 16,384, names spelled as subwords.
  - *Target units*: the 2,025-row vocabulary measured on branch `tok/v5c-small-vocab`
    (`doc/type-tok-2026-09-25.md`, arm `both-T2L-900`). Every constant is one pointer token, every
    local one index token, and a template token costs 1 plus one token per name it contains.
- **How the target units were obtained.** `units.py` lexes every declaration with that study's own
  lexer, read from its branch at run time, and joins to v5b rows by name. It reproduces the study:
  849,937 declarations, length ratios 0.703 (statements) and 0.735 (proofs). All 698,736 rows
  joined.
- **Slots.** 17% of gold premises are environment-generated names with no source statement. They
  are charged the mean slot length.

## 1. What an example looks like

### Lengths

| quantity | unit | p50 | p90 | p99 | mean |
|---|---|---:|---:|---:|---:|
| target statement | ms16k | 70 | 190 | 1,311 | 128 |
| target statement | target units | 28 | 106 | 799 | 67 |
| proof | ms16k | 31 | 269 | 1,751 | 130 |
| proof | target units | 18 | 181 | 1,130 | 85 |
| one gold premise | ms16k | 20 | 56 | 243 | 29 |
| one gold premise | target units | 15 | 40 | 162 | 25 |
| gold premises per row | — | 2 | 12 | 41 | 4.9 |
| tactics per row | — | 2 | 18 | 91 | 7.8 |

Totals: 59.1M proof tokens and 46.6M target tokens in target units, against 90.6M and 89.3M in
ms16k. The target units are 0.65× (proofs) and 0.52× (statements) of ms16k.

### By library (target units)

| library | rows | share of proof tokens | proof p50 / p90 / p99 | target p50 / p90 / p99 |
|---|---:|---:|---|---|
| P2M | 65.9% | 91.6% | 31 / 262 / 1,451 | 32 / 114 / 745 |
| mathlib | 27.6% | 7.0% | 8 / 50 / 219 | 20 / 43 / 96 |
| FLT theorems | 4.2% | 0.15% | 3 / 3 / 3 | 148 / 758 / 3,051 |
| FLT definitions | 2.3% | 1.2% | 15 / 102 / 463 | 24 / 56 / 145 |

Every FLT-theorems row is a one-reference proof (`exact <premise>`) under a long statement. These
rows hold 20.9% of all target tokens and teach one pointer each.

### The tail (target units)

| proof length | rows | share of proof tokens | mean gold premises | mean tactics |
|---|---:|---:|---:|---:|
| ≤ 4 | 18.3% | 0.5% | 0.6 | 0.4 |
| 5–8 | 14.5% | 1.1% | 1.3 | 0.9 |
| 9–16 | 15.0% | 2.1% | 2.0 | 1.6 |
| 17–32 | 14.9% | 4.1% | 3.0 | 3.2 |
| 33–64 | 13.3% | 7.2% | 4.6 | 5.6 |
| 65–128 | 10.3% | 11.1% | 7.3 | 9.8 |
| 129–256 | 6.8% | 14.5% | 11.2 | 17.5 |
| 257–512 | 3.9% | 16.6% | 17.7 | 31.9 |
| 513–1,024 | 1.9% | 15.7% | 27.3 | 58.3 |
| > 1,024 | 1.2% | 27.0% | 46.9 | 137.4 |

The longest 1% of rows hold 24.9% of proof tokens, the longest 2% hold 35.3%, and the longest 10%
hold 67.0%.

### What the output is made of (target units)

- **50.3% of proof tokens are references** (slot pointers or local indices). The share is between
  48% and 51% in every length bucket. In ms16k the pointer share is 5.4%.
- 59.0% of target-statement tokens are references.
- 9.5% of proof tokens are layout markers (line break plus indent).
- 4.1% of proofs contain no reference. 9.7% are a single reference.
- A tactic is 10.6 tokens on average. 39.9% of rows have at most one tactic, and 23.6% are
  term-mode proofs with none.
- The lexer cannot tell a constant from a local variable, so the split of that 50% between slot
  pointers and local indices is **not measured**.

### Vocabulary use (2,025 rows, 76.9M training tokens)

| | rows | occurring < 100 times |
|---|---:|---:|
| base alphabet (fixed by the constitution) | 1,126 | 534 |
| learned template merges | 899 | 32 |

- 988 rows cover 99% of tokens and 1,213 cover 99.9%.
- The rows occurring fewer than 100 times carry 0.016% of all tokens.
- Token entropy is 6.46 bits, about 88 equally likely tokens.

## 2. What the shipped geometry costs on this corpus

**Cost model.** Forward plus backward FLOPs per example, counted from layer shapes. It reproduces
the two measured step times:

| tier | model | measured | ratio |
|---|---:|---:|---:|
| pilot (512 wide, 4+6 layers) | 636 GFLOPs | 646 GFLOPs | 0.985 |
| main (768 wide, 6+8 layers) | 1,970 GFLOPs | 1,996 GFLOPs | 0.987 |

"Measured" is step time × MFU × the card's 161.4 TFLOPS peak ÷ micro-batch, from the figures in
`scmd/model/scmd.py`'s docstring.

**Where the pilot's compute goes** (shipped geometry: target 128, proof 384, 64 slots × 80):

| component | share |
|---|---:|
| encoder, over 5,248 memory positions | 63.9% |
| decoder: re-projecting the memory in each of 6 layers | 15.6% |
| decoder: cross-attention scores | 11.7% |
| decoder: self-attention and feed-forward on the proof | 8.8% |
| output head at vocabulary 16,384 | 3.0% of forward |

**What those positions hold**, over the 72.1% of v5b rows that fit the shipped geometry:

| | share of positions |
|---|---:|
| decoder canvas that is padding | 88.2% |
| encoder memory that is padding | 67.3% |
| encoder memory that is distractor premises | 30.3% |
| encoder memory that is the target and gold premises | 2.4% |

So 64% of the compute goes to a memory of which 2.4% is the target and its gold premises.

**The ideal from computing only real tokens** is 172 GFLOPs per example, 0.27× the shipped cost.
That is an upper bound on what packing or bucketing can recover. It ignores kernel overhead and
the static-shape benefit `torch.compile` currently gets. The GPU knowledge base's own estimate for
premise packing alone is 1.866×.

## 3. Coverage of candidate geometries (target units)

A row fits when its target, proof and premise count fit. Premises longer than the slot are
truncated, as the shipped builder does.

| geometry (target / proof / slots / slot length) | memory keys | rows kept | proof tokens kept | slots truncated |
|---|---:|---:|---:|---:|
| 96 / 96 / 16 / 64 | 1,120 | 76.2% | 19.8% | 3.8% |
| 128 / 128 / 32 / 64 | 2,176 | 81.5% | 25.2% | 3.8% |
| 128 / 256 / 32 / 64 | 2,176 | 87.6% | 37.9% | 3.8% |
| 256 / 256 / 32 / 96 | 3,328 | 90.5% | 39.7% | 2.1% |
| 192 / 384 / 32 / 96 | 3,264 | 91.8% | 47.5% | 2.1% |
| 256 / 512 / 48 / 128 | 6,400 | 94.1% | 54.8% | 1.3% |
| 512 / 1,024 / 64 / 256 | 16,896 | 97.4% | 70.6% | 0.6% |

Each limit alone: target ≤ 256 keeps 96.1% of rows, proof ≤ 256 keeps 93.0%, and gold premises
≤ 32 keeps 98.3% (≤ 16 keeps 93.8%, ≤ 8 keeps 84.1%).

**No single canvas is good.** A canvas that keeps 90% of rows keeps 40% of the proof tokens. One
that keeps 70% of the tokens is 17k memory keys, and the median row would fill under 1% of it.

**Bucketing.** If each row is padded only to the next power of two, padding falls to 32% of proof
positions and 30% of target positions. On one fixed 1,024 canvas it is 94%.

## 4. Claim by claim

Each row is one finding from the literature, what it assumed, what v5b measures, and whether it
transfers. Keys without a prefix are in this KB. `tokenizer:` keys are in
`literature/tokenizer-geometry/`, and `references:` keys are in the curated library.

ARCHITECTURE-ROWS-PENDING
