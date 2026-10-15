# How corpus_v5b uses its vocabulary, and what a smaller one would cost

**2026-09-24, node1. NOT A GATED MEASUREMENT.** No `gates.toml` key reads anything here and no `[m]`
figure in `whitepaper.md` moves. No artifact was added under `scmd/tok/artifacts/` — `VOCAB_SIZES`
would refuse every size below 16,384 — and no shard was rebuilt. No GPU-hour was spent: everything
is CPU work on node1, memory-capped beside a running GPU job. The evidence is
`tests/fixtures/vocab_study_v5b.json`, and `tests/unit/test_vocab_study_fixture.py` reads both it and
this file; where the two disagree, the fixture wins and this is the bug. Tool: `tools/measure/vocab_study.py`
(`2200efe`, `ecf3131`, `c42e36c`). Run directory: `$data_root/tokbench/vocab-study-2026-09-24/`.

**Re-derive** (node1, CPU, ~45 min; `T=tools/measure/vocab_study.py`, `OUT=$data_root/tokbench/<stamp>`):

```
python $T extract  --out $OUT                  # decode corpus_v5b back to codec text, identity-checked (100 s)
python $T alphabet --out $OUT                  # per-library characters of records.jsonl (4 min)
python $T usage    --out $OUT                  # Part 1 (1-6 min, disk-bound)
python $T fit --out $OUT --pop mix  --parity 0 --check-trunc
python $T fit --out $OUT --pop mix  --parity 1   # the twin: noise floor
python $T fit --out $OUT --pop math --parity all
python $T fit --out $OUT --pop slot --parity 0
python $T fit --out $OUT --pop bal  --parity all
python $T repair   --out $OUT                  # what each fit's alphabet is missing
python $T sweep    --out $OUT                  # Part 2 (11 min)
python $T finalists --out $OUT                 # span alignment, the name pool, full-corpus yields
python $T report   --out $OUT --fixture tests/fixtures/vocab_study_v5b.json
python $T plot     --out $OUT --figdir doc/vocab-size-study-2026-09-24   # any env with matplotlib
```

## 1 · The question, and the answer

> *"It was brought up to me that our tokenizer has likely a vocabulary that is too large. 16k or 32k is
> already generalist llm level. Analyse the token statistics in v5b: are all tokens equally used, is
> there a very long tail? Study the opportunity to improve the tradeoff between reducing the tokenizer
> vocabulary size and reducing the characters/token ratio."* — maintainer, 2026-09-24

1. **Not evenly, and the tail is long — but most of it is not Lean's.** Over corpus_v5b's 276,470,779
   stored text tokens, ms16k leaves **1,685** of its 16,376 non-special entries unused and uses
   **4,401** fewer than 100 times; **1,718** entries carry 90% of the tokens and **6,396** carry 99%.
   On ms16k's *own* training files the same vocabulary uses **16,256** entries and needs 5,719 for 90%.
   The tail is the distance between what ms16k was fit to — 7,761 whole mathlib files: licence
   headers, docstrings, attributes, **1,459 single characters** — and what the model reads.
2. **The free cut is ~10%.** Pruning ms16k to what v5b's training rows emit, plus the merge
   intermediates that build it, leaves **14,811** entries (+14 characters that occur only outside
   those rows, to stay lossless on all of v5b) and moves no held-out figure at three decimals.
3. **The real lever is the text the tokenizer is fit to, and then V.** On v5b's own streams ms16k
   compresses at **3.250** raw characters per text token on mathlib holdout rows, **2.942** on FLT test
   rows and **2.985** on a uniform sample of the corpus — not the 3.82 it reads on whole files. The same
   S4 recipe fit to v5b's own text moves the whole frontier: a fit to **mathlib and FLT at equal mass**
   beats ms16k@16,384 on every held-out set at **12,288** entries (+0.7% on mathlib, +18.9% on FLT rows
   with no training twin, +15.9% on the training mix) and by +3.0% / +22.1% / +18.9% at 16,384.
4. **Which population the tokenizer serves is the decision, not a detail.** A fit to v5b *as trained*
   (91% of its tokens are FLT) matches ms16k on the training mix at **~3.7k** entries but stays
   below it on mathlib until **~21k**; a fit to v5b's mathlib rows is the mirror image (mathlib parity at
   **~9.4k**, FLT only at ~11.5k). The balanced fit is the arm that gains on every set at once.
5. **What a smaller V buys is parameters and a thinner tail; what compression buys is compute.** The
   tied table is 17.7% of `pilot_g2`'s 47.41M parameters at 16k, 13.9% at 12k, 9.7% at 8k; the output
   head is 7.5% of the forward FLOPs at 16k. At equal row yield the larger saving is shorter sequences:
   **15.4%** fewer FLOPs per example for the balanced fit at 12k against ms16k's own best geometry.

**Recommendation, by the rules pre-stated in the plan (§4):** if a smaller vocabulary is wanted, the
balanced fit at **12,288 + 117 = 12,405 entries** is the smallest candidate that passes: −24% entries,
no compression lost on any held-out set, tactic-span alignment kept (0.9937 against ms16k's 0.9934) and
the slot-name budget kept (3.44 tokens per name against 8). The mathlib fit also passes, at 12,468, but
barely on FLT; the balanced fit takes FLT's gain as well — +15.9% on the training mix against +0.9%,
and 10,395 more rows inside the G2 geometry against 908 fewer. Nothing here says a model trained on
it proves more: that needs a matched training arm, which `VOCAB_SIZES` currently forbids (§6).

## 2 · Part 1 — is the vocabulary used evenly?

### 2.1 The long tail

Unigram usage of ms16k over everything corpus_v5b stores ([m] node1, `usage.json`). Specials excluded;
pointer labels (4,902,057) are not vocabulary and are counted apart; `<unk>` (13,312) likewise.

| stream | text tokens | ids used | never used | used < 100× | used < 1,000× | ids for 50% | 90% | 99% | entropy (bits) | 2^H |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **all three streams** | 276,470,779 | 14,691 | 1,685 | 4,401 | 9,457 | 102 | 1,718 | 6,396 | 9.54 | 746 |
| targets | 89,289,390 | 13,941 | 2,435 | 6,604 | 12,117 | 139 | 1,679 | 6,169 | 9.72 | 843 |
| premise RESTs, as cited | 101,464,376 | 13,489 | 2,887 | 7,583 | 12,380 | 53 | 1,190 | 5,293 | 8.73 | 426 |
| premise RESTs, each once | 21,961,171 | 13,489 | 2,887 | 10,056 | 14,340 | 108 | 1,596 | 6,386 | 9.38 | 667 |
| proofs (text only) | 85,717,013 | 14,225 | 2,151 | 8,316 | 12,553 | 72 | 1,280 | 5,172 | 9.16 | 571 |
| mathlib rows | 23,739,516 | 14,436 | 1,940 | 6,111 | 14,295 | 73 | 2,887 | 9,505 | 9.51 | 731 |
| FLT rows | 252,731,263 | 12,453 | 3,923 | 6,765 | 10,180 | 102 | 1,581 | 5,393 | 9.49 | 718 |
| *ms16k's own 7,761 training files* | 22,356,796 | 16,256 | 120 | 2,163 | 13,811 | 171 | 5,719 | 13,058 | 10.53 | 1,483 |

Read across: a 16,376-entry vocabulary whose tokens carry **9.54 bits** of unigram entropy — the
information content of a uniform vocabulary of **746** entries. The rank-frequency curve is steeper
than natural language's (Zipf slope −1.33 over ranks 10–5,000, −1.80 over 100–10,000) and falls off a
cliff past rank ~10,000: 1,685 entries never occur.

![rank-frequency](vocab-size-study-2026-09-24/rank-frequency.png)

### 2.2 It is not Lean's tail: ms16k against its own training distribution

Re-encoding ms16k's 7,761 training files (22,356,796 tokens) with ms16k: **16,256** entries used, **120**
never, 5,719 needed for 90% of the tokens, 10.53 bits (2^H ≈ 1,483). On its own distribution the
vocabulary is used almost fully and far more evenly — the figure's top curve. v5b drops off earlier on
its mathlib rows and earlier still on its FLT rows. **The tail is a fit mismatch, not a property of Lean.**

### 2.3 What the rare entries are

Every entry used fewer than 100 times in v5b, classified mechanically (`usage`, in this order):

| class | rule | entries | of which never used | examples (by use in ms16k's own training files) |
|---|---|---:|---:|---|
| alphabet | a single character no merge produces | 1,059 | 914 | `"` `\` `é` `←` `ö` `»` `–` `λ` |
| merge intermediate | never emitted, but part of something v5b emits | 229 | 229 | `▁meta` `▁elab` `actic` `https://` `▁Kudryasho` |
| distribution mismatch | ≥ 20 uses in ms16k's files and ≥ 10× rarer in v5b than that predicts | 2,903 | 478 | `▁@[simp]` `▁import` `▁namespace` `▁/-!` `▁set_option` `▁Copyright` `▁Apache` `▁Authors:` `▁@[to_additive]` |
| genuine tail | rare in both | 210 | 64 | `▁not_false_eq` `MeasAdditive` `richotomy` `.algebraMap_injective` `oxeter` |

Of 4,401 rare entries, **95% are structural**: characters v5b never contains, scaffolding, and the
vocabulary of file headers, attributes, commands and prose — none of which a statement, a premise
signature or a proof body contains. Lean's own rare identifiers are **210**.

The merge-rank profile says the same thing from the other side: the never-used fraction is 4–7% in
every band of 1,500 merges — early merges die as often as late ones — while the "used < 1,000×"
fraction climbs from 23% in the first band to 77% in the last.

### 2.4 The free cut

Keep the entries the fit-eligible rows emit, plus every merge intermediate they need, and nothing
else: **14,811** entries (560 of them characters), from 16,384. Removing a merge that is never applied
cannot change an encoding — BPE applies the lowest-rank available merge, and a merge never chosen never
was that minimum — and the held-out sets confirm it: E_math 3.250, E_flt 2.942, Y 2.985, identical to
ms16k at three decimals. Over *all* of v5b's rows the closure is 14,957; 14 characters occur only
outside the fit rows and are the pruned tokenizer's repair (§3.1).

### 2.5 Where mathlib and FLT differ

- **FLT is 91% of the tokens** (252.7M of 276.5M) and uses fewer entries (12,453) more steeply: 1,581
  entries carry 90% of FLT's tokens against 2,887 for mathlib's. 2,238 entries occur only in mathlib
  rows, 255 only in FLT rows.
- **FLT falls back to single characters**: 18.8% of FLT's tokens are one alphabet character, against
  12.2% of mathlib's (21.8% of FLT targets). That is the signature of text the vocabulary was not fit to.
- **Every `<unk>` is FLT's.** records.jsonl's 68,440 modules hold 1,476 distinct characters; 19 are
  missing from ms16k's alphabet, all in FLT sources (flt_p2m 19, flt_theorems 6, flt_definitions 5),
  10,711 occurrences — U+0304 COMBINING MACRON 8,287, `ĵ` 589, `ĉ` 565, `Ẑ` 204, `Ŝ` 203, … They are
  v5b's 13,312 stored `<unk>` over 1,907 rows (premises repeat). v5b's decoded examples use only
  **574** distinct characters; ms16k carries 1,459, and 884 of them never appear.
- **Declaration names are 21.6% of target tokens** (16.5% mathlib, 22.0% FLT, whose names embed the
  solution stem: `P2MW.S_HopfAlgebra_…`). Part of any compression gain on targets is a gain on names,
  so §3 reports target compression with the name removed as well.
- **Slot names** (the 65,536-name pool, never stored in the shard) cost 3.08 tokens each under ms16k
  and use only 1,165 entries.

## 3 · Part 2 — vocabulary size against characters per token

### 3.1 How it was measured

- **The text.** corpus_v5b's own stored ids, decoded back to codec text with ms16k — targets with the
  codec's LEAD space, premise RESTs as continuations, proofs cut into pieces at pointer labels exactly
  as the builder cut them. Re-encoding with ms16k reproduces **every** stored id: 0 mismatches over
  698,736 targets, 3,407,283 premise slots and 698,736 proofs (365 of the 33,821 slots the build cut at
  248 tokens differ at the cut, as a truncated tail must).
- **Three held-out sets no tokenizer saw.** *E_math*: the 9,861 v5b mathlib rows whose module is one of
  S4's 408 holdout files (391 of them exist in v5b) — ms16k never trained on them, and v5b's own `file`
  split is a different draw over a different mathlib, mostly text ms16k *was* fit to. *E_flt*: the
  26,599 FLT rows on the test side of corpus_v5b_fam's family split, and *E_flt_uniq*, the 13,162 of
  them whose statement does not occur verbatim on the train side — **half** of FLT's family-test rows
  do, well above the 28% near-duplicate rate quoted for the whole test side. *Y*: a seeded 1/8 of all
  rows (87,826), a uniform sample of what training reads.
- **Five fits, one recipe.** Each is BPE at 32,768 with S4's configuration (pre-tokenizer, specials,
  `min_frequency = 2`, characters seen ≥ 20 times) on the three-way train side minus every evaluation
  row, and minus every gold premise whose text is an evaluation row's statement (454,684 of v5b's
  3,441,104 slots, 174,356 of them in the mix fit's rows — a test target cited by a train row would
  otherwise reach the fit as a premise):
  - **mix** — v5b as trained (half the rows, by a seeded parity; 302M characters); **mix twin** — the
    other half, a noise floor;
  - **math** — v5b's mathlib rows (47M characters);
  - **slot** — mix plus what else the encoder reads: each distinct gold REST ~43 times and each pool
    name ~128 times, the expected distractor and name draws at 31.1 slots per row (1.61G characters);
  - **bal** — every mathlib row plus FLT rows at equal character mass, exact-duplicate FLT statements
    removed first (94M characters).
- **Truncation is exact.** HF's trainer is deterministic and greedy, so a fit's first *M* merges are the
  fit at base+*M*: checked at production scale (a direct 8,192 fit equals the truncated 32,768 fit,
  vocabulary and merges) and in the unit tests. The reference curve is ms16k ⊂ ms32k — ms16k's 16,384
  entries are ms32k's first 16,384 — so it continues to 32k; it cannot go below 1,467 (its alphabet).
- **Characters are raw Lean characters**, S4's definition. Pointer labels carry none and do not depend
  on V, so they are kept out of characters-per-token and counted only in sequence lengths.
- **The alphabet repair.** S4's ≥ 20 rule leaves each fit short of the 574 characters v5b contains
  (bal 117, math 180, mix 92, slot 64). A character no merge was learned over costs one token as
  `<unk>` and one token in the alphabet, so adding it back changes no token count; it is charged as
  vocabulary entries wherever a size is compared (§4).
- **Twin noise.** mix and its twin agree within **0.003** characters per token at every V on every set.

### 3.2 The frontier

Raw characters per text token (higher is better) on the three held-out sets. ms16k at 16,384 is the
line to beat: 3.250 / 2.950 / 2.985.

![frontier](vocab-size-study-2026-09-24/frontier.png)

Bold: at or above ms16k@16,384 (italic) on that set.

**E_math — mathlib, S4-holdout rows (9,861)**

| V | ms16k/ms32k | bal | math | mix | mix twin | slot |
|---:|---:|---:|---:|---:|---:|---:|
| 1,024 | — | 2.064 | 2.157 | 1.947 | 1.943 | 1.901 |
| 1,536 | 1.322 | 2.350 | 2.431 | 2.223 | 2.225 | 2.196 |
| 2,048 | 2.025 | 2.530 | 2.603 | 2.406 | 2.404 | 2.379 |
| 3,072 | 2.443 | 2.742 | 2.818 | 2.607 | 2.605 | 2.571 |
| 4,096 | 2.655 | 2.874 | 2.948 | 2.726 | 2.725 | 2.704 |
| 6,144 | 2.879 | 3.042 | 3.108 | 2.882 | 2.883 | 2.884 |
| 8,192 | 3.016 | 3.140 | 3.211 | 2.981 | 2.980 | 2.997 |
| 12,288 | 3.162 | **3.273** | **3.327** | 3.105 | 3.102 | 3.123 |
| 16,384 | *3.250* | **3.347** | **3.404** | 3.180 | 3.179 | 3.214 |
| 24,576 | 3.354 | **3.442** | **3.488** | **3.293** | **3.288** | **3.310** |
| 32,768 | 3.425 | **3.503** | **3.539** | **3.355** | **3.354** | **3.370** |

**E_flt_uniq — FLT family-test rows with no verbatim train twin (13,162)**

| V | ms16k/ms32k | bal | math | mix | mix twin | slot |
|---:|---:|---:|---:|---:|---:|---:|
| 1,024 | — | 2.064 | 1.955 | 2.087 | 2.085 | 2.024 |
| 1,536 | 1.298 | 2.399 | 2.178 | 2.437 | 2.435 | 2.364 |
| 2,048 | 1.873 | 2.595 | 2.326 | 2.656 | 2.655 | 2.568 |
| 3,072 | 2.211 | 2.854 | 2.507 | 2.928 | 2.927 | 2.826 |
| 4,096 | 2.404 | **3.027** | 2.624 | **3.103** | **3.102** | **3.004** |
| 6,144 | 2.597 | **3.231** | 2.766 | **3.316** | **3.312** | **3.236** |
| 8,192 | 2.729 | **3.354** | 2.858 | **3.439** | **3.439** | **3.369** |
| 12,288 | 2.874 | **3.508** | **2.968** | **3.589** | **3.587** | **3.532** |
| 16,384 | *2.950* | **3.603** | **3.044** | **3.679** | **3.680** | **3.622** |
| 24,576 | 3.055 | **3.717** | **3.121** | **3.786** | **3.785** | **3.730** |
| 32,768 | 3.130 | **3.785** | **3.172** | **3.850** | **3.850** | **3.795** |

**Y — a uniform 1/8 of all rows, the training mix (87,826)**

| V | ms16k/ms32k | bal | math | mix | mix twin | slot |
|---:|---:|---:|---:|---:|---:|---:|
| 1,024 | — | 2.072 | 1.985 | 2.075 | 2.074 | 2.009 |
| 1,536 | 1.304 | 2.398 | 2.216 | 2.414 | 2.413 | 2.344 |
| 2,048 | 1.900 | 2.593 | 2.367 | 2.625 | 2.624 | 2.544 |
| 3,072 | 2.245 | 2.843 | 2.549 | 2.884 | 2.882 | 2.791 |
| 4,096 | 2.438 | **3.006** | 2.667 | **3.047** | **3.046** | 2.958 |
| 6,144 | 2.634 | **3.199** | 2.810 | **3.246** | **3.245** | **3.177** |
| 8,192 | 2.766 | **3.316** | 2.902 | **3.367** | **3.366** | **3.304** |
| 12,288 | 2.909 | **3.460** | **3.011** | **3.511** | **3.510** | **3.460** |
| 16,384 | *2.985* | **3.550** | **3.087** | **3.600** | **3.600** | **3.550** |
| 24,576 | 3.088 | **3.660** | **3.163** | **3.708** | **3.708** | **3.658** |
| 32,768 | 3.163 | **3.727** | **3.213** | **3.775** | **3.775** | **3.725** |

Three readings:

- **Truncating ms16k is the worst way to get a small vocabulary.** At 4,096 it still spends 1,467
  entries on its alphabet and specials, and loses 18% everywhere. Every fit beats it at every V on
  the text it was fit to.
- **Fitting to v5b's text is worth more than doubling V.** The balanced fit at 8,192 (3.140 / 3.354 /
  3.316) is above ms16k at 16,384 on FLT and the training mix, and 3.4% below on mathlib.
- **The FLT gain is not memorised duplicates.** On E_flt_uniq — FLT test rows with no verbatim twin in
  training — the fits' figures are within 1% of E_flt's (mix at 4k: 3.103 against 3.081).

### 3.3 Where each fit reaches ms16k@16,384

Interpolated (log V) between ladder points:

| fit | E_math | E_flt_uniq | Y (training mix) |
|---|---:|---:|---:|
| bal | 11.5k | 3.6k | 3.9k |
| math | 9.4k | 11.5k | 11.2k |
| mix | 21.1k | 3.2k | 3.7k |
| slot | 19.1k | 3.8k | 4.3k |

The "4× smaller at equal compression" reading holds for FLT and for the training mix, and for no fit
on mathlib.

### 3.4 What V costs and buys downstream

`pilot_g2` (the S44 headline tier, `PILOT` at 256 × 640, rebuilt here: 47,412,225 parameters at ms16k,
asserted) at the S44 G2 geometry, with the K mix over G2's kept rows (8: 0.217, 16: 0.266, 32: 0.265,
64: 0.252). Yields and lengths are on Y; "iso cost" is forward+backward FLOPs per example at the
cheapest `(lt, ly, lp)` that keeps at least ms16k's G2 rows and truncates no larger a share of gold
slots, relative to ms16k's own cheapest such geometry.

| tokenizer | V | Y chars/token | `pilot_g2` params | d·V share | head share of fwd FLOPs | G2 rows kept (Y) | cheapest iso-yield `lt × ly × lp` | FLOPs/example vs ms16k | entries used < 100× on Y |
|---|---:|---:|---:|---:|---:|---:|---|---:|---:|
| ms16k (truncated) | 8,192 | 2.766 | 43,217,921 | 9.7% | 4.1% | 79,332 | 480 × 448 × 84 | 1.042 | 2,832 |
| ms16k | 16,384 | 2.985 | 47,412,225 | 17.7% | 7.5% | 80,057 | 448 × 416 × 80 | 1.000 | 8,219 |
| ms16k pruned | 14,811 | 2.985 | 46,606,849 | 16.3% | 6.8% | 80,057 | 448 × 416 × 80 | 0.995 | 6,645 |
| bal | 8,192 | 3.316 | 43,217,921 | 9.7% | 4.1% | 81,009 | 352 × 416 × 72 | 0.877 | 737 |
| bal | 12,288 | 3.460 | 45,315,073 | 13.9% | 5.8% | 81,337 | 368 × 384 × 69 | 0.846 | 1,870 |
| bal | 16,384 | 3.550 | 47,412,225 | 17.7% | 7.5% | 81,545 | 336 × 384 × 69 | 0.848 | 3,569 |
| math | 12,288 | 3.011 | 45,315,073 | 13.9% | 5.8% | 79,933 | 464 × 416 × 75 | 0.950 | 4,103 |
| mix | 8,192 | 3.367 | 43,217,921 | 9.7% | 4.1% | 81,195 | 320 × 416 × 72 | 0.867 | 591 |
| mix | 16,384 | 3.600 | 47,412,225 | 17.7% | 7.5% | 81,742 | 320 × 384 × 68 | 0.835 | 1,621 |
| slot | 16,384 | 3.550 | 47,412,225 | 17.7% | 7.5% | 81,657 | 336 × 384 × 68 | 0.840 | 2,805 |

- **Parameters:** each 4,096 entries is 2.10M parameters at `d = 512`. 16k → 12k frees 2.10M (4.4% of
  the tier), half a decoder layer's worth; 16k → 8k frees 4.19M, one decoder layer's worth (4.20M).
- **The head is a small share of compute** (7.5% of the forward pass at 16k, K-bucketed), so a smaller V
  does not make a step much cheaper by itself: ms16k *truncated* to 8k is **4.2% more expensive** at
  equal yield, because its sequences are longer.
- **Compression is where compute comes from.** The v5b-fitted tokenizers shorten every stream (Y, p50 /
  p90 / p99 target tokens 70 / 189 / 1,310 under ms16k against 54 / 151 / 1,007 for bal at 12k; the
  share of gold slots over the 72-token REST budget falls from 6.3% to 4.6%), which lets the same rows
  fit a cheaper geometry: 0.846 of ms16k's FLOPs per example for bal at 12k, 0.835 for mix at 16k.
- **The tail thins.** Entries used fewer than 100 times on Y: 8,219 for ms16k, 1,870 for bal at 12k.
- **R9's exchangeable pointer mass `K/(V+K)`** rises from 0.0039 at 16k to 0.0052 at 12k and 0.0078 at
  8k — the pointer head competes with fewer vocabulary logits. The `[S9]` calibration bands are stated
  relative to it, so they move with V; nothing here measures R9 itself.
- **Logits memory** (micro-batch 16 × 640 × (V + 64), bf16, never chunked): 337 MB at 16k, 253 MB at
  12k, 169 MB at 8k.

Aside, because it anchors the relative costs: ms16k's own cheapest geometry for G2's rows is
**448 × 416 × 80**, 10.5% cheaper than G2's 256 × 640 at the same yield — decoder length costs more than
statement length. That is a geometry observation, not a tokenizer one, and nothing here tests it.

### 3.5 The finalists: alignment, names, full-corpus yields

On `tokenizer_bench`'s 10,051 S4-holdout theorem blocks (span alignment, identifier cleanliness) and
with `NamePool.build` at the shipped `NAME_LP = 8`; full-corpus G2 rows by `geometry_selection`'s rule
over every re-encoded row. The rule, fixed before any candidate was measured: span-exact no lower than
ms16k's on the same blocks minus 0.002 (S5's 0.995 is a corpus-wide figure; ms16k reads 0.993434 on
this population).

| tokenizer | V | span-exact | identifiers clean | 65,536 names ≤ 8 tokens (mean) | names > 8 uncapped | G2 rows, all 698,736 | rows truncating a slot at lp 80 |
|---|---:|---:|---:|---|---:|---:|---:|
| ms16k | 16,384 | 0.9934 | 0.596 | yes (3.08) | 0.01% | 636,202 | 104,218 |
| bal | 4,096 | 0.9969 | 0.744 | **no** | 10.74% | — | — |
| bal | 8,192 | 0.9952 | 0.684 | yes (3.93) | 2.49% | — | — |
| bal | 12,288 | 0.9937 | 0.648 | yes (3.44) | 0.25% | 646,597 | 82,808 |
| bal | 16,384 | 0.9921 | 0.635 | yes (3.26) | 0.05% | 648,252 | 79,902 |
| math | 4,096 | 0.9968 | 0.752 | **no** | 11.09% | — | — |
| math | 8,192 | 0.9939 | 0.688 | yes (3.89) | 3.07% | — | — |
| math | 12,288 | 0.9916 | 0.654 | yes (3.50) | 0.94% | 635,294 | 89,630 |
| math | 16,384 | 0.9912 ✗ | 0.632 | yes (3.35) | 0.43% | 637,326 | 87,363 |
| mix | 4,096 | 0.9968 | 0.754 | **no** | 16.46% | — | — |
| mix | 8,192 | 0.9956 | 0.677 | yes (4.50) | 8.30% | — | — |
| mix | 16,384 | 0.9944 | 0.638 | yes (3.79) | 2.00% | 649,705 | 80,370 |
| mix | 24,576 | 0.9920 | 0.620 | yes (3.51) | 0.55% | 651,565 | 77,319 |
| slot | 4,096 | 0.9973 | 0.777 | yes (3.21) | 0.27% | — | — |
| slot | 8,192 | 0.9965 | 0.710 | yes (3.09) | 0.02% | — | — |
| slot | 16,384 | 0.9955 | 0.655 | yes (3.04) | 0.00% | 649,138 | 78,892 |

- **Span alignment improves as V falls** — fewer merges straddle a tactic boundary — and holds for
  every candidate except math at 16k, which misses by 0.0002. Identifier cleanliness, ms16k's weak
  column (0.596), improves with every fit.
- **"Names > 8 uncapped"** is the share of the name generator's natural draws that would cost more
  than 8 tokens. The pool is built by rejecting those, so where it is large (mix at 8k: 8.30%) the
  names the model sees are a filtered, shorter-shaped subset of what S8b designed; where it is near
  zero (slot, which saw the names) the budget does not bind at all.
- **Small V meets the slot-name budget.** Names are drawn from English-like fragments; a tokenizer
  that never saw them splits them finely, and at 4k the mix, math and bal fits cannot build the
  65,536-name pool within 8 tokens; at 8k all four can. The slot fit, which saw the names, builds it
  at 3.21 tokens even at 4k. Somewhere between 4k and 8k a vocabulary needs the names in its fit text
  or a larger `NAME_LP`.
- **Whole-file figures favour ms16k by construction.** The bench's whole-file compression and
  round-trip read mathlib's docstrings, headers and inline premise names — the text ms16k was fit to
  and the model never sees — so the fits score lower there (e.g. 3.18 against 3.82 chars/token,
  278/408 files round-tripped for slot at 16k, whose alphabet lacks docstring characters). SCMD's own
  streams are §3.2.

## 4 · The pre-stated selection, applied

Fixed in the approved plan before the sweep ran:

- **A — shrink V at no compression cost.** The smallest V whose chars/token on E_math ∪ E_flt is no
  worse than ms16k@16,384's, whose E_math is at least 0.98 of ms16k's, that is lossless, keeps span
  alignment and fits the name budget.
- **B — keep 16,384 and take the compression.**
- **C — the knee:** the first V where doubling buys < 3% on Y.

Disclosed deviations, both decided before the numbers they affect: "lossless" was read, before the
sweep, as "`<unk>` no higher than ms16k's on the same text" (ms16k itself is not lossless on v5b), and
span alignment is compared with ms16k on the same blocks (above). **One deviation was decided after
the sweep:** no fit met the `<unk>` condition as stated, because S4's alphabet threshold leaves every
fit short of v5b's characters; the condition is met by the repair of §3.1, which changes no token
count and is charged in V.

| fit | A: smallest V passing | + repair entries | V paid | E_math ∪ E_flt | E_math | span-exact | names ≤ 8 | G2 rows, all | B (16,384): Y chars/token |
|---|---:|---:|---:|---:|---:|---:|---|---:|---:|
| *ms16k (reference)* | *16,384* | — | *16,384* | *2.968* | *3.250* | *0.9934* | *yes* | *636,202* | *2.985* |
| **bal** | 12,288 | 117 | **12,405** | 3.453 | 3.273 | 0.9937 | yes | 646,597 | 3.550 |
| **math** | 12,288 | 180 | **12,468** | 2.993 | 3.327 | 0.9916 | yes | 635,294 | 3.087 |
| **slot** | 16,384 | 64 | **16,448** | 3.543 | 3.214 | 0.9955 | yes | 649,138 | 3.550 |
| **mix** | 24,576 | 92 | **24,668** | 3.700 | 3.293 | 0.9920 | yes | 651,565 | 3.600 |

**C does not fire on any curve**: doubling from 16k to 32k still buys 4.1–6.0% on Y, so the ladder has
no knee by the 3% criterion — the returns diminish (a doubling bought 13–28% from 2k to 4k) but not
below it.

## 5 · What this does not claim

- **Compression is not proving.** Nothing here says a model trained on a smaller or refitted
  vocabulary proves more, or as much. The literature this project holds says the data-constrained
  optimum is smaller than the compute-optimal one (`tao2024scalingvocab`, 16K → 10K at 302M
  non-vocabulary parameters) and warns that rare tokens under-fit at larger V; it was fitted on
  autoregressive English, single pass, and on loss. corpus_v5b is ~276M tokens a pass, and
  `plan/P16-corpus-v5/objective.md` says this phase ends the data-constrained regime, so that
  argument is weaker here than it was at corpus_v2's 21M.
- **The balanced population is one choice among many.** Equal character mass is a round number, not
  an optimum; a different mix trades mathlib against FLT along the same frontier.
- **The slot fit approximates the distractor draw** as uniform over distinct gold RESTs; the real draw
  is tiered (random / sibling / BM25) over a ~503k-premise universe.
- **No gate reads any of this**, and `[S4]`/`[S5]`'s pinned figures (3.8206, 408/408, 0.9967) are
  untouched — they describe ms16k on whole files, which remains true.

## 6 · If a smaller vocabulary is taken — the path, not taken here

1. A new artifact key (e.g. `ms12kv5`), trained by the S4 recipe on the chosen population with the
   repaired alphabet, committed under `scmd/tok/artifacts/` with a CARD.
2. `VOCAB_SIZES` (`scmd/common/schemas.py:137`) extended, which `check_vocab_layout` and the shard
   `Manifest` both read.
3. `scmd/tok/pure.py` parity for the new artifact (no byte fallback is needed: the repaired alphabet
   covers v5b).
4. S4/S5-style gates for it: round-trip, `<unk>`, span alignment, the `Ly` tail.
5. corpus_v5b re-encoded (new `tokenizer_id`, new `corpus_id`), the S44 selections re-derived, and a
   tier carrying the new `vocab_size` (`tier_key` includes it, so it cannot collide with `pilot_g2`).
6. A matched training pair against ms16k — the only test of whether any of this helps a proof.

## 7 · Leads not pursued

- **A leading-bracket split** in the pre-tokenizer would stop `▁(f` / `▁[Set.mem`-style composites and
  raise identifier cleanliness (0.596 for ms16k); it changes the pre-tokenizer, which confounds the
  vocabulary axis, so it is a separate study.
- **Byte fallback** is unnecessary for v5b (the repair covers it) and costs 256 entries.
- **Decoupled input and output vocabularies**: SCMD ties one table to three jobs, and
  `chung2021rethinking` finds input and output embeddings reward capacity differently; outside this
  library, "over-tokenized" transformers report input-vocabulary scaling helping where output scaling
  hurts. Not measured; a design question for the maintainer.
- **Under-trained tokens, Rényi efficiency, BPE-knockout / Picky BPE** — named in the literature, not
  in `references/`, and not needed for any figure here.

