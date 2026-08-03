# Tier G.2 — context length: consolidation review (2026-08-03)

**47 notes reviewed · 318 verbatim block quotes · 422 checked fragments · 0 unreproducible ·
25 load-bearing numbers spot-checked by hand · 9 contradictions found (7 real, 0 transcription
errors, 2 internal to this repo) · 0 notes edited.**

Scope: the 34 keys merged before this review plus the 13 pass-3 keys, which merged into
`scmd.bib`/`INDEX.md`/`CLAUDE.md` while it was being written. This is a review, not an acquisition
pass; no paper was fetched and no note was rewritten.

---

## 1. Verification

### 1.1 Every quote reproduces

`tests/unit/test_refs_quotes.py` now covers 46 of the lane's 47 keys natively (the parent's merge
landed mid-review) and passes: **243 passed in 48.9 s** over the whole 248-key library, zero
failures. Before the merge landed I ran a standalone replica
(`$CLAUDE_JOB_DIR/tmp/g2review/verify.py`) that *imports the real test module's helpers* rather than
reimplementing them, driven by a key→eprint map read from the pass-3 staging bib block. Result over
all 47:

| lane slice | notes | fragments | unreproducible |
|---|---|---|---|
| pass 1 (G.2 original) | 17 | 91 | 0 |
| pass 2 | 17 | 144 | 0 |
| pass 3 | 13 | 187 | 0 |
| **total** | **47** | **422** | **0** |

Both staging documents' self-reported fragment counts (**144** and **187**) reproduce **exactly**.

`wang2021posbert` has no arXiv version and is `NO_PDF`, so it will never be covered by the real
test. Its **13 fragments** were checked against the Wayback copy the note names
(`/home/maxbrain/.claude/jobs/2b76a831/tmp/g2p3/wang2021posbert.pdf`, 21 pp., pdfTeX-1.40.20,
CreationDate 2021-03-02, ICLR 2021 header) and all 13 reproduce. Its numeric claims were also
checked individually: `82.2`, `76.6`, `80.5`, `80.6`, `81.7`, `81.8`, `82.5`, `80.8`, `36.47`,
`89.44`, `90.50`, `90.72`, `0.5030`, `0.0143`, `"5-20 offsets"`, `"maximum distance of 50"` — every
one present.

### 1.2 The three claimed pass-3 fixes

The pass-3 handoff claims its own checker caught three transcription errors before shipping: one
`×`→`x`, one footnote-split sentence, one paraphrased abstract. **All three are fixed on disk**, and
two are visible as annotations the note author left behind rather than smoothed over:

- `wang2021posbert.md:134` — `> "…violating symmetry (and direction-balance) is slightly beneficial." — §6.1 (a footnote marker and a page break fall inside the sentence)`. That is the footnote-split case, documented in the note.
- `ivanov2021datamovement.md:43–44` — the only `×` inside a pass-3 quote block, and it is `1.30×`/`1.08×`, matching the PDF's own `×`. The `×`→`x` class is the one the normaliser *does* catch (a `×` in the PDF is stripped by `_norm`; an `x` in the note is kept, so the fragment misses), which is why it was caught twice in pass 2 and once here.
- The paraphrased abstract left no visible trace; its absence is confirmed only by the fragment check passing.

### 1.3 What the automated check does *not* cover, and what I did instead

`MIN_FRAGMENT = 24` normalised characters and `NON_PROSE` splitting mean **a bare number inside a
quote is never checked** — `"5.49x-8.00x"` normalises to 8 characters and is skipped, and every
table in every note is outside the test entirely. So I spot-checked 25 of the lane's load-bearing
figures directly with `pdftotext … | grep -F`. All present in the archived PDF:

`krell2022packing` 4.287 / 4.477 · `zhao2024seqcomposition` 4.0% · `zhai2023bytetransformer` 24.7%
· `ivanov2021datamovement` 99.80 / 25.5 / 13.5 · `haviv2022nopos` 22.04 / 19.94 / 21.49 ·
`shaw2018relative` 12.5 · `ruoss2023randomized` 33.9 / 21.0 / 15.7 · `ke2021tupe` 82.96 / 84.47 /
85.04 / 83.68 · `su2024roformer` 86.4 / 71.2 / 64.13 / 66.07 · `bondarenko2023quantizable` 4.49 /
4.45 / 735 / 39.2 / 21.5 · `darcet2024registers` 2.37% · `kobayashi2020attention` 0.69 / 0.34 /
0.25 / 0.06 / 0.22 · `mutisya2026attentionsinks` 36.7 / 70.7 · `jin2025longcontextrag` 0.90 / 0.73 ·
`hsieh2024foundinmiddle` 0.76 / 0.3638 / 0.2052 / 0.7427 / 0.6832 · `levy2024sametask` 0.92 / 0.68 ·
`ding2024truncations` 58.3 · `he2021deberta` 71.7 / 70.3 · `izacard2021fid` 147 / 425 / 46.0 ·
`zeng2022boosting` 23.2% / 20%-52% · `dong2024flexattention` 5.49x-8.00x / "25% decrease" / "block
size (=128 by default)" · `dao2024flashattention2` 1.7-1.8× / 72% MFU.

**One numeric imprecision found, and it is in the repo's condensation, not in a note.**
`ivanov2021datamovement`'s own prose says *"Over a third (**37%**) of the runtime in a BERT training
iteration is spent in memory-bound operators"*; Table 1's statistical-normalization + element-wise
rows sum to **39.0%** (25.5 + 13.5). The note quotes the 37% sentence *and* reproduces the table, so
the note is correct. `CLAUDE.md`'s G.2 row and staging F13 both state **39%** without saying it is
the table sum. Not a misquote — a figure the paper supports two ways with two different values, and
whichever is used should name its source.

### 1.4 Derived arithmetic re-derived independently

Every `[d]` figure this lane rests on was recomputed from scratch. All exact:

| claim | source | re-derived |
|---|---|---|
| live score density `(128² + 64·80²)/5248²` | CLAUDE.md "1.547%" | 425,984 / 27,541,504 = **1.54670%** ✓ |
| ideal recoverable factor | F1 "~65×", F11 "64.65×" | **64.6538×** ✓ |
| bool mask bytes/example | CLAUDE.md "27.5 MB" | 5248² × 1 B = **27,541,504 B = 27.54 MB** (26.27 MiB) ✓ |
| at micro-batch 32 | F1 "0.88 GB" | **0.881 GB** ✓ |
| F11's `BlockMask` table (BS 128/64/32/16) | pass-3 F11 | tiles 1681/6724/26896/107584, live 105/212/560/1664, factor **16.0/31.7/48.0/64.7×**, useful work **24.8/49.1/74.3/100.0%** — **exact match, every cell** ✓ |
| decoder cross-attn scores materialised | `dao2022flashattention` note | 384×5248×8 heads×32 batch×2 B = **1.032 GB per decoder layer**, 6.19 GB over 6 ✓ |
| encoder attn matrix if concatenated | same note | 5248²×2 B = 55.1 MB/head/layer; ×8×4 = **1.76 GB for one example** ✓ |
| FiDO FLOP re-derivation at pilot shape | `dejong2023fido` note | 66.0 / 7.2 / 16.5 / 1.2 / 12.4 = **103.4 GFLOP**; encoder **63.8%**; cross-attention **29.1%**; 32-step sampling 1,260 GFLOP, **95% decoder** ✓ |
| Perceiver bottleneck saving | `jaegle2022perceiverio` note | 10.4 + 15.7 − 2.8 = **23.3 GFLOP of 103.4 (22.5%)** ✓ |

**Conclusion: the lane's quotes and its arithmetic both hold. Nothing was edited.**

---

## 2. What the lane collectively says, by decision axis

### 2.1 Positional scheme for a bidirectional encoder — **decided, and the evidence converges**

Twelve entries bear on it. They separate cleanly into three questions the prose currently runs
together.

**(a) Can SCMD go position-free? No — four independent confirmations, three of them non-causal.**

| source | setting | no-position cost |
|---|---|---|
| `haviv2022nopos` §1 | bidirectional MLM | *"bidirectional models fail to converge when position information is absent"* (stated, not tabulated) |
| `shaw2018relative` Table 2 | encoder-decoder MT, 65M | `k = 0` → **12.5 BLEU** against 25.8 |
| `wang2021posbert` Table 3 | bidirectional MLM, 110M | GLUE **76.6 vs 82.2**; SQuAD F1 **36.47 vs 89.44** |
| `sinha2021maskedorder` §4.1 | RoBERTa-base MLM from scratch | no position table is *"much worse"* than a model pre-trained on **fully shuffled** word order |

`kazemnejad2023nope`'s NoPE result is decoder-only and `haviv2022nopos` identifies the causal mask
as the reason it works. **NoPE is closed for SCMD and should never be reopened at P4.**

**(b) Which scheme? The learned absolute table, and the reason is a mechanism SCMD has in a
stronger form than the paper that measured it.**

`wang2021posbert` is the only 13-way comparison run inside one bidirectional MLM pre-training setup
at 110M on 11 tasks. GLUE mean: learned APE **82.2**, best of thirteen **82.5**, worst *real* scheme
**80.5** — a 2.0-point spread across twelve schemes against a 5.6-point gap to no-PE. Its Table 2
isolates *why*: the learned table's translation-invariance indicator is **0.5030 with `[CLS]`/`[SEP]`
counted and 0.0143 without** — a 35× gap, worst of all APEs on the first and best on the second. Its
one measured advantage is handling an **unshiftable fixed-role position**.

SCMD's slot has that structure and more of it: the randomised premise name sits at a fixed offset at
the head of all 64 slots in all 192,836 examples. Two other entries reach the same conclusion by
different routes — `he2021deberta` keeps absolute positions precisely because relative ones cannot
separate two identically-contextualised words, and `sinha2021maskedorder` finds the table survives
total destruction of the order it nominally encodes, so what it buys is *binding*, not syntax.
**Three sources converge. Pin the learned table in `[S9.thresholds]`; spend no pilot arm on it.**

**(c) Where does position enter? This is where the measured headroom actually is, and no repo
document says so.**

The scheme question is worth ≤2.0 GLUE points across twelve options. The *placement* question is
worth more and is on a different axis:

| change | measured | source |
|---|---|---|
| separate projection matrices for the positional term (BERT-A → BERT-Ad) | **+0.68** GLUE | `ke2021tupe` Table 1 |
| full untying from the token embedding (BERT-A → TUPE-A) | **+1.51** GLUE, of which ≈+0.85 transfers to a model with no `[CLS]` | `ke2021tupe` §4 + `TUPE-Atie-cls` |
| the same at 300k steps vs BERT-R's 1M | **83.68 vs 83.66 — a 3.3× step saving** | `ke2021tupe` Table 1 |
| absolute positions moved to the decoding head (EMD) | +0.1 to **+1.4**, entangled with a relative attention scheme | `he2021deberta` Table 4 |

`wang2021posbert` is silent on this axis — all thirteen of its schemes add position at the input. So
the two papers do not conflict; they measure orthogonal things. **The lane's joint recommendation
is: keep the learned absolute table, and consider untying it from the token embedding.** A 3.3×
pre-training-step saving on a 21.5-hour pilot is not a rounding error, and `ke2021tupe`'s positional
bias is computed once and shared across layers, so at SCMD's `L ∈ {80, 128, 384}` the added cost is
one small `L×L` matrix.

**Bounds the same literature puts on `Lp = 80`.** Three independent measurements say the usable
positional signal in a from-scratch transformer spans single digits to low tens of tokens:
`shaw2018relative` `k = 2` is already the plateau (`k = 256` is not better); `wang2021posbert`
*"Monotonicity holds locally in a small neighboring window (usually in 5-20 offsets)"* and fixed
sinusoidal PEs *"can only strictly perceive a maximum distance of 50"*; `haviv2022nopos` measures
relative-vs-absolute gaps shrinking with length. **Positions 50…79 of every slot carry distance
information the architecture cannot use.** That is not an argument to cut `Lp` — the budget is a
coverage gate — but it says the quality cost of cutting it is smaller than a token count implies.

**The cheap arms, priced and declined.** `wang2021posbert` Table 1: learnable sinusoidal APE costs
`D/2 = 256` parameters against the learned table's `Lp × d = 40,960`, satisfies the paper's three
properties better, and loses **1.6 GLUE points**; its wins are all span prediction, whose defining
feature SCMD lacks. `press2022alibi`: ALiBi is free (0 params, ≤1% training time) but its bias is
*direction-dependent* and no one has trained the symmetric variant a bidirectional stack would need.
`kazemnejad2023nope` ranks **T5's bucketed relative bias** first among explicit schemes and it is the
only natively-bidirectional member of the family; `press2022alibi` measures it as the *most*
expensive and reports OOM at 32 GB — but that is a property of long single sequences, and at SCMD's
`64 × 80² + 128² ≈ 426k` bias entries it is trivial. **T5 relative bias is affordable in SCMD
specifically because of the block-diagonal geometry**, which is a non-obvious consequence of the
independent-encoding design.

### 2.2 Do slots need position at all? — **no across slots, yes within them, and both halves are now measured**

`ruoss2023randomized` Table 4, `CYCLE NAVIGATION` (a task its own caption marks
permutation-invariant), encoder-only bidirectional, 249k params, 10 seeds × 3 LRs, random = 20%:

| None | ALiBi | sin/cos | RoPE | Relative | **Learned** |
|---|---|---|---|---|---|
| **33.9 ± 10.5** | 31.1 ± 3.8 | 23.8 ± 1.4 | 22.3 ± 0.9 | 21.7 ± 0.8 | **21.0 ± 1.2** |

**12.9 points between no encoding and a learned absolute table, in the direction SCMD's design
predicts** — and the same paper supplies the negative control §7.1 never had: *"sorting the positions
is crucial, as it increases the test accuracy by **15.7%** on average"*. SCMD's per-example `BASE`
shuffle has no order to preserve, i.e. it *is* the ablated configuration, so the whitepaper's claim
that the pointer head cannot learn a slot-position prior is measured rather than asserted.

`sinha2021maskedorder` is the same experiment on the *within-sequence* axis and points the other way
(the table is critical even when word order is destroyed). **These are not in tension: SCMD is
invariant across slots and ordered within them, and the lane now has a measurement for each half.**
That is the cleanest thing in this lane and §5.1 should carry both.

**The construction is also now *built and trained* by someone else.** `schlatt2025setencoder` (ECIR
2025): *"Each input sequence's positional encodings start from zero, so no information about the
passage order is encoded"* — SCMD's per-slot table verbatim — at `k = 100` items of ≤256 tokens on a
single A100, permutation-invariant by construction, at *"only minimal overhead"* over a pointwise
cross-encoder. That is the direct answer to `ratner2023pcw`'s uncomfortable `B = 5–7`.

### 2.3 Lost-in-the-middle — **architecturally absent, two-source, and there is exactly one residual**

Three layers of evidence, now complete:

1. **Magnitude** (`liu2024lostinmiddle`, `cuconasu2024powerofnoise`, `wang2025pine`,
   `lu2022fantastically`): a middle-placed gold document scores *below* the closed-book baseline;
   near/far/mid = 0.37/0.23/0.17 at 18 distractors; up to 48% position bias on RewardBench; the
   order of four i.i.d. demonstrations swings SST-2 from >85% to ~50% against <1% seed variance.
2. **Decomposition** (`hsieh2024foundinmiddle`): attention = `rel(x_doc) + bias(k) + ε`, validated at
   0.76 Spearman and 83%/72% condition validity. **SCMD has no `k` for `bias` to be a function of, so
   the term is not averaged away — it is not instantiated.**
3. **Mechanism** (`wu2025positionbias`, `chowdhury2026middleatbirth`): causal masking and relative
   PEs produce it; the U-shape is derivable in closed form from **causal masking + residual
   connections at random initialization**, and is *identical* with and without RoPE (ρ = 0.99).
   SCMD has the residuals and not the causal mask. `chowdhury2026middleatbirth` also closes the open
   problem `wu2025positionbias`'s authors flagged (their attention-only model predicts pure primacy,
   not a U).

**The residual, and it is one line of instrumentation.** The recency anchor comes from residuals
alone, and SCMD's decoder has those over an ordered `Ly = 384` canvas with no causal mask to supply a
primacy tail. Diagnostic: **per-canvas-position unmasking rate and loss**, to check the tail of `Ly`
is not systematically finalised first. S14's AFP/τ machinery (`zhong2026parallelism`) already
produces the ordering data, so this is free.

A second residual the lane cannot close: **within-slot head/tail bias**. Each slot carries its own
learned `0..79` table; `wu2025positionbias` covers causal masks and relative PEs, not bidirectional
absolute tables. No theory covers this case.

### 2.4 The many-short-sequences regime and the encoder-memory cost of 5,248 positions

**The single most important framing correction in this lane: SCMD's encoder is not a 5,248-token
sequence and never has to be.** Whitepaper §5.1 already specifies 65 *independent* sequences (one
`Lt = 128` target, 64 slots of `Lp = 80`). The 5,248 figure is a **memory length for
cross-attention**, and the decoder's cross-attention is dense — it needs no mask at all. So:

- **The encoder needs no attention mask.** Two batched calls of shape `(B, 128)` and `(B·64, 80)`, or
  one FlashAttention-2 `varlen` call with `cu_seqlens`. `zeng2022boosting` §IV.A.1 is that layout
  written down: *"we merge the batch size and max seq len dimensions and only store the valid tokens
  … a prefix sum array, i.e., batch offset"*.
- **The 27.5 MB mask is the cost of a mistake nobody has to make** — writing §5.1's diagram as one
  encoder pass over the concatenated memory with a `(B, 5248, 5248)` boolean mask. It is a live risk
  because that is the obvious naive implementation, not because the design calls for it.
- **The only mask SCMD could want is a `(B, 1, 1, 5248)` key-padding mask on cross-attention** —
  5.2 kB/example, trivially cheap — and §2.6 below argues against adding even that.

`dao2024flashattention2` §3.3 is why the slot axis belongs in the batch dimension: the kernel
schedules over `batch × heads × row-blocks` and *"this scheduling is efficient when this number is
large (say ≥ 80)"*. At `(B·64, 80)` with micro-batch 32 and 8 heads that is **16,384 thread blocks** —
saturating trivially. SCMD is in the *easy* end of this kernel's scheduling problem.

**Peak VRAM is not decided by 5,248** (`dao2022flashattention` §4.3: memory *"grows linearly with
sequence length"*, *"up to 20× more memory efficient"*). Where FlashAttention actually pays for SCMD
is the decoder's cross-attention: 384 × 5,248 scores per head per layer = **1.03 GB in bf16 per
decoder layer at micro-batch 32**, ~6.2 GB over six layers, if the matrix is ever materialised. **A
large re-measured peak-VRAM number at P4 indicates a materialised mask or a dense SDPA fallback, not
a fundamental cost.**

### 2.5 Padding and packing — **~20–25% recoverable, and the mechanism says a FLOP estimate understates it**

Four entries, and they genuinely partition the problem rather than repeating it:

| entry | what it supplies | number |
|---|---|---|
| `krell2022packing` | the padding-fraction framing, and the block-diagonal mask's price | up to 50% padding at BERT-512; OH **4.287%** stable across depths 2–8 |
| `zhai2023bytetransformer` | the only per-*module* decomposition, in a bidirectional encoder at lengths **64–384** | at 60% mean occupancy, un-padding the non-attention stack alone is **24.7%**; full decomposition 7.1 + 24 + 20 = 60% |
| `zeng2022boosting` | the training-side un-padded layout and length grouping | 23.2% of Wikipedia samples reach the padded length; attention module 20–52% (against Apex FMHA) |
| `ivanov2021datamovement` | *why* | tensor contractions **99.80% of flop / 61.0% of runtime**; stat-norm **0.17 / 25.5**; element-wise **0.03 / 13.5** |

**The synthesis: a `<pad>` position costs its share of *runtime*, not of FLOPs, and the difference is
the whole budget.** 39% of runtime sits in operators holding 0.2% of the flop, and those operators
scale strictly linearly in positions processed with no `O(L²)` term. `krell2022packing`'s 2× is
dominated by 512² attention, which SCMD does not have (`Lp = 80` attention is a rounding error
against the per-position FFN, per `dao2022flashattention` §2.1's taxonomy). So the honest number is
**~20–25% of encoder step time, recoverable by varlen / un-padding rather than by bin-packing**, and
`krell2022packing`'s standard objection to un-padding — load imbalance across devices — is a
*cluster* objection that both it and `zeng2022boosting` confirm requires more than one device. node1
has one 4090.

**The occupancy estimate is derived, not measured, and that should stop.** SCMD's SOURCE mean is
34.483 tokens [m] against `Lp = 80` with `NAME_LP = 8`; ~45–55% occupancy is arithmetic on a mean,
and a coverage gate on the tail guarantees the mean sits far below the budget. `zeng2022boosting`'s
length-grouping trick is available to SCMD *offline* — the shard already records every slot's token
count, so the histogram exists at build time. **§5.4's re-measurement must report mean and p90 slot
occupancy and the histogram.**

**Order the work correctly.** `ivanov2021datamovement`'s 39% is what `torch.compile` plus a fused
norm attacks, and that is a few lines; re-deciding `Lp` is a corpus rebuild. **Re-pin ms/step with a
fused stack before treating the geometry as the problem.**

### 2.6 Attention sinks, registers, and the `<pad>` tail — **the obvious fix has the wrong sign**

Five entries, and they form one coherent picture that inverts the naive instinct.

- **Bidirectional self-attention parks mass on content-free positions**: `clark2019bertattention`
  §3.2 — *"over half of BERT's attention in layers 6-10 focuses on [SEP]"*, against a uniform
  expectation of ~1/64. That is **1.6% of positions taking >50% of the mass**, a ~32×
  over-allocation, reproduced across casings.
- **Encoder–decoder cross-attention does it too**: `mutisya2026attentionsinks` — non-content source
  tokens take **83–91%** of cross-attention mass in NLLB-200, mechanism *"structural ubiquity"*.
- **Why**: `bondarenko2023quantizable` — *"To achieve the exact zeros needed in the attention matrix
  for a no-update, the input to the softmax is pushed to be larger and larger during training"*.
- **But the mass is inert**: `clark2019bertattention` finds near-zero gradient from layer 5 on, and
  `kobayashi2020attention` makes it quantitative — attention weight and the norm-weighted
  contribution `‖α·f(x)‖` are **negatively correlated on exactly the content-free tokens**: Spearman
  **−0.69** `[SEP]`, **−0.34** `[CLS]`, **−0.25** punctuation, **−0.06** everything else.

**SCMD ships ~2,600 always-present, information-free positions per example and cross-attends over all
of them at every canvas position and every denoising step. By every criterion in this literature they
are the ideal sink, and that is the model working.**

**The actionable inversion: masking `<pad>` to −∞, or removing it (which is what un-padding does),
deletes the escape valve.** The heads still need a no-op and must manufacture one out of a real
premise slot — which in SCMD is a *pointer target*. That is **R9** (logit competition) and **R2**
(spurious selection) at once. **If P4 adopts un-padding for §2.5's throughput reasons it must ship a
no-op escape in the same change.** Two options, both measured:

| option | cost at `d = 512` | evidence |
|---|---|---|
| **`N` register slots** in the encoder memory | 4 of 5,248 positions (0.08%), `4 × d` = **2,048 params** | `darcet2024registers` §3.2: one register removes the artifact, four used, *"does not degrade performance"* |
| **gated attention** on decoder cross-attention | ≈`d_model` = **512 params/layer**, <0.01% of the model | `bondarenko2023quantizable` Table 2: BERT-base MLM **4.49 → 4.45** ppl, max ∞-norm **735 → 39** |

Registers are cheaper and live where the pads were; gated attention is more general, has no
length-dependent hyper-parameter (clipped softmax's `γ` does, and SCMD has two relevant lengths), and
worked on both the masked and causal arms.

**Both scale caveats are real and pull the same way**: `darcet2024registers`' artifacts appear only
*"after a sufficiently long training of a sufficiently big transformer"* (ViT-L and above) and
`gu2025attentionsink` (G.1) puts SCMD's 31.6M unique tokens below the bottom of its sweep. But
`bondarenko2023quantizable` observes the no-op in **BERT-base pre-trained from scratch on a masked
objective**, which is SCMD's stack type and objective family. **These are two different failure modes
— where the softmax mass goes, and whether the logits diverge — and SCMD can have the first without
the second.** So this is *not a design change*; it is two cheap instruments plus one pre-registered
contingency.

**A reporting rule that costs nothing and should be adopted now.** `mutisya2026attentionsinks`
measures that failing to filter non-content tokens **halves** the effect being reported (36.7% raw
against 70.7% filtered). **Any SCMD statistic computed over cross-attention — §9's ablations, any
premise-selection evidence — must renormalise over content positions first, and the report must say
it did.**

### 2.7 Quality versus item count `K` — **the literature splits on one axis, and SCMD is on the good side of it**

Eight entries. Sorting them by whether the model was *trained* for the item count resolves what
otherwise looks like a flat contradiction:

| | prompted / untrained at K | trained for K |
|---|---|---|
| shape | saturate or decline | keeps improving |
| `liu2024lostinmiddle` | saturates ~20; 20→50 buys ~1–1.5% | |
| `hsia2025ragged` | improve-then-plateau at k≈10 (FLAN, enc-dec) **or** peak-then-decline at k<5 (Llama, Claude) | |
| `ratner2023pcw` | *"diminishing returns around B in the range of 5 to 7"* — and the paper says the model *"was not trained to have two tokens in the same position attend to each other"* | |
| `jin2025longcontextrag` | inverted U with e5 (Recall@40 **0.90**); *"continuous increase or a slight decrease"* with BM25 (**0.73**) | RAG-FT flattens the curve |
| `cuconasu2024powerofnoise` | one high-scoring non-answer costs up to **0.24** absolute; the full set up to 0.38 (−67%) | |
| `izacard2021fid` | | 10→100 passages buys **+3.5 to +6 EM**, still rising at 100 |
| `schlatt2025setencoder` | | `k = 100` items, positions reset per item, SOTA-equivalent, *"minimal overhead"* |
| `zhang2024raft` | | training with distractors beats training with none; trained models degrade more slowly as test-time count grows |

**SCMD trains at `K = 64` with ~61 distractors from step 1 and evaluates at `K = 64` — the matched
condition, which is the best cell in this grid.** `jin2025longcontextrag` also puts SCMD in the
benign arm on the retriever axis: `retrieval_hard` is BM25, the arm with no inverted U.

**Two things this does *not* settle, and P4 should not pretend otherwise.**

1. **Nobody has measured quality-vs-K for a multi-item encoder trained from scratch.** Every "trained"
   entry above fine-tunes a pretrained checkpoint (T5-base/large for FiD, ELECTRA for Set-Encoder,
   LLaMA2-7B for RAFT). The pass-3 staging document says this explicitly in its own
   "Queries run that produced nothing new" section. §9's `K` ablation is the project's own answer.
2. **`schlatt2025setencoder`'s own headline is that listwise interaction buys nothing on plain
   relevance ranking** — a pointwise model matches it — and only pays under a **novelty** objective.
   So `k = 100` proves the *construction* is trainable and efficient at 100 items; it does not prove
   quality scales to 100. **`CLAUDE.md`'s row saying "`K = 64` is no longer unsupported" over-claims
   relative to the staging document's own qualification** (F15: *"weakens F7 substantially but does
   not close it"*).

But the *novelty* caveat cuts in SCMD's favour on a different question: **SCMD is in exactly the
regime where inter-item information is measured to matter** — `BASE` is sufficient as a *set*, gold
premises are jointly rather than individually correct, and `paraphrase` deliberately makes two slots
interchangeable-looking. That is a positive argument for the cross-attending decoder over any
per-slot-scored alternative.

**`levy2024sametask` bounds what invariance cannot buy.** With position neutralised (the answer is
everywhere) *and* distraction neutralised (the padding is duplicated relevant text), accuracy still
falls **0.92 → 0.68** between 250 and 3,000 tokens. `K` is not free even in the ideal case. The
transfer is weak (≥7B prompted causal models; the paper does not resolve whether "length" means
positions attended over or items to integrate, and the two differ by 64× for SCMD) and the note says
so.

### 2.8 Block-diagonal / document masking — **~4%, measured twice, and it is a quality *gain***

- `krell2022packing` Table 1: overhead **4.287%** (IPU, BERT, hand-written masking + loss unpacking),
  stable at 4.28–4.48% across packing depths 2–8.
- `zhao2024seqcomposition` §3.1: *"Compared to causal masking, we observe a **4.0%** efficiency
  degradation on intra-document causal masking"* (A100, FlashAttention-2, LLaMA 1.3B, 150B tokens).

Two accelerators, two frameworks, two scales, agreeing to 0.3 points. **And the quality side is
positive and grows with context**: `zhao2024seqcomposition` Table 2 in-context learning — `IntraDoc`
11.60 vs `MixChunk` 10.33 at 2K (+1.27), and **10.99 vs 7.99 at 8K (+3.00, +37.5% relative)**; +12.3%
EM on knowledge memorisation at 8K; best or tied-best on all three axes.

`wang2025blockattention` is the finetuning counterpart with the confound made explicit: **−16.2
points when the mask is imposed on a full-attention model, −1.3 once trained for it**, recovered in
500–1,000 steps. **SCMD trains with independent slot encoding from step 1 and therefore never
occupies the condition every "parallel encoding hurts" result is measured in.**

SCMD pays neither 4% nor 4.287% if it takes the reshape, since there is then no mask.

### 2.9 Truncation, compression and the `Lp` corner

**`ding2024truncations`**: truncation in training data accounts for **up to 58.3% of closed-domain
hallucination**, and *"Data grouping strategies that preserve the entirety of individual samples have
been widely adopted for encoder-only and encoder-decoder models"* — the class SCMD is in.

**`chen2024densex`** points the other way at first reading: at a fixed token budget, finer and denser
units beat coarser ones by **+1.6 to +4.1 EM**, which argues for keeping `Lp` low and accepting the
tail loss. **The two are only compatible under one condition, and SCMD violates it** — densex's
"finer granularity" is *re-segmentation at unit boundaries*, never mid-unit, and its own note says
so: *"SCMD truncates a Lean type mid-expression at `Lp`, which does not produce a shorter valid
premise — it produces an unparseable one."* See §5.4 for what the builder actually does.

**Compression: the lane's answer is don't.** `hofstatter2023fidlight`'s per-item first-`k`-vectors
compression survives only at large model size (T5-Base 4×, Large 8×, XL 32× — SCMD at 47M is *below*
T5-Base), and `dejong2023fido`'s independent re-measurement against a matched-speedup baseline puts
it at **−10.2 EM on NQ** where layer-sparse cross-attention buys the same 3.5× for −0.7.
`jaegle2022perceiverio`'s latent bottleneck, re-derived at SCMD's shape, saves **23.3 of 103.4
GFLOP (22.5%)** — the same order as layer sparsity, which costs no representational capacity — and
risks the pointer head, since a latent array deliberately does not preserve which input element each
latent came from. `wagstaff2019limitations` bounds every bottleneck option at **`L ≥ K = 64`**
latents for a universal-representation guarantee, i.e. the bound scales with `K`, not `Lp` — so the
cheap direction to compress is `Lp` and the expensive one is `K`, which is the opposite of where the
tokens went. `ainslie2023colt5`'s conditional computation is the one idea aimed at SCMD's actual data
property (61 of 64 slots are distractors), but a slot-level router **does the task C1 says the
decoder is supposed to do, with a much weaker model**.

**`dejong2023fido` is where the real cut is**, and it is a G.2 entry doing G.1's job: layer-sparse
cross-attention costs **≈0.2 EM** and removes **24% of forward FLOPs and 64% of sampling FLOPs** at
SCMD's shape, because SCMD's decoder runs 32–64 times over a memory encoded once. FiDO's
bandwidth diagnosis does *not* transfer (SCMD's parallel denoising gives ~385× higher operational
intensity, so it is compute-bound, not bandwidth-bound) — **adopt LSA, skip MQA, and cache the
memory's cross-attention K/V projections across denoise steps.**

---

## 3. Contradictions

**Nine found. Seven are real disagreements resolved by a named axis; none is a transcription error;
two are internal to this repo and both should be fixed.**

### C1 (real, axis = stack type × metric) — is the learned absolute table the losing choice?

| | `haviv2022nopos` Table 2 | `wang2021posbert` Table 3 | `su2024roformer` §4.2–4.3 |
|---|---|---|---|
| stack | causal decoder-only | **bidirectional MLM** | **bidirectional MLM** |
| scale | 125M | 110M | 110M |
| metric | Pile val perplexity @1024 | GLUE / SQuAD (finetuned) | MLM loss **and** GLUE |
| verdict on learned absolute | **worst converging option** (22.04 vs ALiBi 19.94, −9.5%) | **joint best** (82.2 vs best 82.5, worst real 80.5) | **loses the loss curve, wins downstream** |

**Real, and it resolves.** `su2024roformer` runs *both* metrics in one bidirectional run and finds
the inversion directly: RoPE converges faster on MLM loss, then loses SST-2 (−2.8), QNLI (−2.5) and
MNLI (−4.4/−3.6), winning only MRPC (+0.6), STS-B (+1.2) and a QQP row whose BERT baseline of 71.2
against a published ~88 says the run was broken. **The coherent reading across all three: relative
and rotary schemes win the upstream loss; the learned absolute table holds or wins the downstream
metric, in bidirectional stacks at ~110M.** That is the same loss↔downstream dissociation
`tay2022scale`, `zhao2026stilltransfer` and `sahoo2026scalingbeyond` document elsewhere, and **R4
gates on a downstream metric.**

Three further discounts on the `haviv2022nopos` side: ALiBi (its winner) is not among
`wang2021posbert`'s thirteen; ALiBi's linear bias is *direction-dependent* and the symmetric
bidirectional variant was never trained anywhere in this lane; and the paper's own footnote puts
5-seed spread at up to **0.9 ppl**, against a NoPos–Learned gap of 0.11 (inside noise) and an
ALiBi–Learned gap of 2.10 (not).

**What remains genuinely undetermined:** nobody has run learned-absolute vs T5 bucketed relative bias
in a bidirectional stack at ~110M on a *generation* metric.

### C2 (not a contradiction — different axes) — are positions a liability?

`ruoss2023randomized` says the learned table is the *worst* option (21.0 vs None 33.9) on a
permutation-invariant task; `sinha2021maskedorder`, `haviv2022nopos` and `shaw2018relative` say
removing positions is catastrophic. **Different axes**: ruoss's dimension is invariant on both the
input and the output side, which is SCMD's *slot index* and is not SCMD's *within-slot token index*.
The lane already states this correctly and it is its cleanest result. `ruoss2023randomized`'s own
`BUCKET SORT` row points the other way (Relative 83.4 vs None 23.7) precisely because bucket sort's
*output* is ordered — which is the control that makes the narrow claim defensible.

### C3 (real, axis = trained vs imposed) — does blocking inter-item attention cost 16.9 points or 1.3?

`wang2025pine` Table 2: PCW (= SCMD's construction) 56.5 vs PINE 73.4 on RewardBench reasoning at 8B
→ **−16.9**. `wang2025blockattention`: **−16.2 imposed on a full-attention model, −1.3 after 500–1,000
adaptation steps**. `ratner2023pcw` itself says the model *"was not trained to have two tokens in the
same position attend to each other"*. **Resolved: PINE's margin is mostly train/test mismatch.**

**But a real residual survives, and no paper closes it**: nobody trains block-diagonal vs full
inter-item attention *from scratch at matched compute*. `schlatt2025setencoder` narrows it usefully —
one `[INT]` interaction token per item, all at the same positional encoding, is invariance-preserving,
was trained at `k = 100`, and costs *"minimal overhead"*. **That is the cheapest invariance-preserving
middle option in the lane and no repo document names it.** The three priced options are:

| option | cost | invariance |
|---|---|---|
| `[INT]` token per slot (`schlatt2025setencoder`) | "minimal overhead" at k=100, 110M/330M | preserved by construction |
| prepend TARGET to each slot (`izacard2021fid`) | **2.6×** encoder FLOPs if target copies are dropped from the memory | preserved (same prefix in every slot) |
| attention-ranked positions (`wang2025pine`) | `O(nk log k)` — **64×** at k=64 | preserved |

### C4 (real, axis = trained-for-K vs prompted-at-K) — does quality saturate in `K`?

See §2.7's table. Every "saturates/declines" result is prompted; every "keeps improving" result is
trained. **`zhang2024raft` closes the loop with the only *train-time* distractor-count ablation, and
it is directionally favourable to SCMD.** `ratner2023pcw`'s `B = 5–7` is superseded as evidence by
`schlatt2025setencoder`'s trained `k = 100`; it retains value only as the sole system that reuses
identical positions *and* reports a `B` sweep. Undetermined: from-scratch quality-vs-`K`.

### C5 (real, axis = corpus vs mid-unit) — does `chen2024densex` license a lower `Lp`?

`chen2024densex`: at fixed budget, more-and-shorter beats fewer-and-longer by +1.6 to +4.1 EM.
`ding2024truncations`: truncation is a hallucination source worth up to 58.3%. **Resolution: densex
re-segments at unit boundaries and never truncates mid-unit; SCMD truncates mid-type.** So
`chen2024densex` does **not** license a lower `Lp` under SCMD's builder. The two become compatible
only if over-`Lp` premises are *excluded* rather than truncated. See §5.4.

### C6 (real, axis = matched baseline) — is per-item output compression viable?

`hofstatter2023fidlight`'s own Pareto claim vs `dejong2023fido` Table 4's independent re-measurement
at matched speedup on T5-Base: **FiD 46.5 NQ @101.8 ms; FiD-Light 36.3 @28.3 ms; FiD-LSA 45.8
@29.5 ms.** Token-sparse compression costs −10.2 EM where layer sparsity costs −0.7 for the same
3.5×. FiDO attributes the gap to FiD-Light's large-scale multi-task finetuning, **which SCMD also
does not have**. The matched-baseline version wins; the lane's "do not compress" conclusion follows.

### C7 (real, but a precision issue not an error) — what exactly does `dong2024flexattention` measure?

The paper's **5.49x–8.00x** is *"For the variants lacking native support"* — Table 1 shows those are
**alibi bias, sliding window and prefix LM**, where SDPA falls back to itemized masks. The **document
mask** row ("various lengths") lists SDPA as supported via *jagged tensors*, not an itemized mask. The
paper's direct document-mask measurement is the other one: a precomputed `B × N × N` boolean mask
*"leading to a 25% decrease in the training throughput when the sequence length increases from 2k to
8k"*.

The note quotes both correctly, with the paper's own "variants lacking native support" wording
intact. **`CLAUDE.md`'s condensation — "`dong2024flexattention` measures 5.49–8.00× for a `BlockMask`
over itemized-mask SDPA" — is literally true but transfers a number from a different variant class
than SCMD's.** The mechanism (materialising and loading an itemized mask) is the same; the measured
variants are not. And notably, the paper's own answer *for SCMD's variant class* is the jagged-tensor
/ varlen path, i.e. the reshape — which agrees with F11.

### C8 (INTERNAL, real, and load-bearing) — `CLAUDE.md` says "reshape **or** `flex_attention`"; pass 3 says they are not equivalent

`CLAUDE.md:785–786` still reads: *"Use a `(B·K, Lp)` reshape or `flex_attention`"*. Pass 3's F11
corrects this and **I have re-derived its entire table exactly** (§1.4). At FlexAttention's stated
default block size (*"BS is the block size (=128 by default)"*, §4 Overhead Analysis) and
`Lp = 80 < 128`:

| `BlockMask` BS | tiles | live tiles | live % | recoverable factor | useful work inside computed tiles |
|---|---|---|---|---|---|
| **128 (default)** | 1,681 | **105** | 6.25% | **16.0×** | **24.8%** |
| 64 | 6,724 | 212 | 3.15% | 31.7× | 49.1% |
| 32 | 26,896 | 560 | 2.08% | 48.0× | 74.3% |
| **16** | 107,584 | 1,664 | 1.55% | **64.7×** | **100.0%** |

Ideal is 64.65×. **At the default block size a `BlockMask` throws away three quarters of the work it
schedules**, because no 128-wide tile fits inside an 80-token slot and a 128-wide tile spans 2–3
slots. `BS = 16` is exact (80 and 128 are both multiples of 16) but sits below the tensor-core tile
size and grows the metadata 64×. **The reshape is not an alternative; it is the only option that gets
the sparsity.** `CLAUDE.md`'s sentence should say so — the parent's merge landed the pass-3 rows but
not this correction to the "Four things the second pass settled" block.

### C9 (INTERNAL, minor) — 37% or 39%?

See §1.3. `ivanov2021datamovement` supports both; the repo's rows quote 39% (the Table 1 sum) without
saying which. One clause fixes it.

---

## 4. Redundant versus load-bearing

47 entries is the largest lane in Tier G. The honest partition:

**Load-bearing — remove any of these and a P4 decision loses its evidence (16):**

`wang2021posbert` (the only 13-way bidirectional-MLM comparison) · `ke2021tupe` (the placement axis,
+1.51 GLUE / 3.3× steps) · `sinha2021maskedorder` (the within-sequence negative control at
pre-training scale) · `ruoss2023randomized` (the across-slot negative control, and the shuffle's own
sanity check) · `haviv2022nopos` (closes NoPE; supplies the counter-case for C1) ·
`shaw2018relative` (the `k`-sweep that sizes the positional table) · `schlatt2025setencoder` (the
construction, trained, at k=100) · `izacard2021fid` (the architecture's origin, the K-scaling curve,
and the 2.89× train-small/finetune-large recipe) · `zhang2024raft` (the only train-time distractor
ablation) · `dejong2023fido` (the FLOP model, and the largest available cut) ·
`dong2024flexattention` (the implementation trap, and the block-size number F11 rests on) ·
`dao2024flashattention2` (the kernel, the occupancy argument, the 72% ceiling) ·
`ivanov2021datamovement` (why padding costs runtime not FLOPs) · `zhai2023bytetransformer` (the only
per-module decomposition, at SCMD's per-slot lengths) · `zhao2024seqcomposition` (block-diagonal
masking in from-scratch pre-training, with the quality sign) · `kobayashi2020attention` (the
instrument correction — without it F6's instrument reads backwards).

**Second rank — each closes exactly one option or supplies one mechanism (14):**

`chowdhury2026middleatbirth` · `wu2025positionbias` · `hsieh2024foundinmiddle` ·
`bondarenko2023quantizable` · `darcet2024registers` · `clark2019bertattention` ·
`wang2025blockattention` · `krell2022packing` · `zeng2022boosting` · `dao2022flashattention` ·
`ding2024truncations` · `hofstatter2023fidlight` · `wagstaff2019limitations` · `jin2025longcontextrag`.

**Redundant as *evidence*, retained as motivation or provenance (17):**

The lane's biggest cluster is **seven entries all measuring position bias in prompted causal
decoder-only models** — `liu2024lostinmiddle`, `cuconasu2024powerofnoise`, `wang2025pine`,
`lu2022fantastically`, `levy2024sametask`, plus the two mechanism papers already counted above. Once
`wu2025positionbias` + `chowdhury2026middleatbirth` establish that the generating mechanism is
architecturally absent from SCMD, the four magnitude papers are motivation for a decision already
made. They are worth keeping — `liu2024lostinmiddle` is why §9's shuffled ablation exists, and
`lu2022fantastically`'s <1%-seed-variance reference is what makes an order-induced swing legible —
but no P4 decision turns on them.

The rest: `press2022alibi` (superseded on scheme choice; retained for the T5-bias cost argument),
`kazemnejad2023nope` (decoder-only; its in-distribution null is the useful half),
`sinha2022curiousape` (SCMD is structurally exempt), `lasri2022wordorder` (direction only, no
extractable magnitude, artificial CFG), `ratner2023pcw` (superseded by `schlatt2025setencoder`),
`hsia2025ragged` (prompted, k ≤ 50), `chen2024densex` (its recommendation does not survive C5),
`ainslie2023colt5` (its mechanism conflicts with C1), `jaegle2022perceiverio` (the option it opens is
closed by `dejong2023fido`), `mutisya2026attentionsinks` (weakest provenance in Tier G — arXiv v1,
two authors, no venue, one model; retained *only* because it is the sole cross-attention datapoint,
and its own sink is `</s>` rather than `<pad>`), `su2024roformer` (the RoPE primary source; its
bidirectional arm is the load-bearing part), `he2021deberta` (0.1–1.4 points, entangled).

---

## 5. Prose audit

### 5.1 `CLAUDE.md`'s load-bearing G.2 claim — **every number holds; the conclusion is stale**

> *"the encoder must not be built as a 5,248-token sequence with a boolean mask — live score density
> is 1.547%, the mask is 27.5 MB/example re-read every layer, and `dong2024flexattention` measures
> 5.49–8.00× for a `BlockMask` over itemized-mask SDPA. Use a `(B·K, Lp)` reshape or
> `flex_attention`; check this before model size."*

| element | status |
|---|---|
| **1.547%** | **this repo's own arithmetic [d]** — re-derived as 1.54670% from `(128² + 64·80²)/5248²`. Correct. |
| **27.5 MB/example** | **this repo's own arithmetic [d]** — 5248² bytes = 27,541,504 = 27.54 MB. Correct. (26.27 MiB if binary units are meant; decimal is the right reading beside a "GB" figure.) |
| **re-read every layer** | correct — 4 encoder layers at pilot, 6 at main; 0.88 GB of mask traffic per attention call at micro-batch 32. |
| **5.49–8.00×** | **quoted, verified in the PDF** — but measured on alibi / sliding-window / prefix-LM, not on a document mask. See C7. |
| **"the encoder must not be built as a 5,248-token sequence"** | correct, and stronger than stated: whitepaper §5.1 never specified one. The 5,248 is a *cross-attention memory length*, and cross-attention is dense. |
| **"Use a `(B·K, Lp)` reshape or `flex_attention`"** | **STALE — the two are not equivalent.** See C8: at the default `BLOCK_SIZE = 128` a `BlockMask` recovers 16.0× of 64.65× and wastes 75.2% of scheduled work, because `Lp = 80 < 128`. |
| **"check this before model size"** | correct, and `ivanov2021datamovement` adds a cheaper first step: re-pin ms/step with a fused stack (`torch.compile`, fused norm) — that attacks the 39% of runtime holding 0.2% of the flop, and it is not a corpus rebuild. |

**Recommended replacement for the last two sentences**: *"Implement encoder self-attention as a
batched reshape — `(B, 128)` for the target plus `(B·64, 80)` for the slots, or one FA-2 `varlen`
call — with no mask at all. `flex_attention` is a fallback, not an equal: at its default
`BLOCK_SIZE = 128` a `BlockMask` over `Lp = 80` slots recovers only 16.0× of the 64.65× ideal and
computes 75% dead scores; pass `BLOCK_SIZE = 16` if it is used anyway. Never dense SDPA with a
materialised boolean mask."*

### 5.2 The `substantiates` columns

Accurate against the notes, with four exceptions worth a clause each:

1. **`schlatt2025setencoder`** — *"`K = 64` is no longer unsupported"* over-claims. The paper's own
   headline is that listwise interaction is *unnecessary* on plain relevance ranking; what it
   supports is the *construction* at k=100, not quality-scaling to 64. The staging document's own
   F15 says "weakens F7 substantially but does not close it". Suggest: *"the construction — k=100
   items with per-item positions reset to zero — is trained, invariant and cheap; quality-vs-K from
   scratch is still §9's own answer."*
2. **`haviv2022nopos`** — whitepaper Appendix B marks it **"contradicts §"** on the strength of a
   causal decoder-only perplexity result. Three bidirectional sources now point the other way on the
   downstream metric (C1). The marker should survive but carry the qualification, or a future reader
   will read a settled contradiction where the lane has a metric split.
3. **`liu2024lostinmiddle`** — Appendix B's *"contradicts §: Prompted readers saturate around K=20"*
   is materially weakened by `izacard2021fid`, `schlatt2025setencoder` and `zhang2024raft`; the
   entry itself already says the saturation is a property of a prompted single causal pass.
4. **`wang2025pine`** — Appendix B's *"contradicts §: … PCW as 16.9 points"* is largely dissolved by
   `wang2025blockattention` (C3) and now by `schlatt2025setencoder`. What survives is not "block
   masking costs 16.9" but "no one has run block-vs-full inter-item attention from scratch at matched
   compute", plus the `[INT]`-token option nobody has named.

`ke2021tupe`'s and `izacard2021fid`'s "contradicts §" markers are correct as written and are the two
that carry the most unspent value in the lane.

### 5.3 `whitepaper.md` §5.1 / §5.2 / §5.4

Nothing this lane's evidence *falsifies*. Five items it now contradicts, corrects or dates:

1. **§5.1's efficiency arithmetic is stated at two geometries and neither is the one being built.**
   The v1.1 text uses `Lp = 32` (2048² vs 64×32², "64× cheaper") and the v1.2 note uses the
   *hypothesis* geometry `Lp = 128` (8,320 positions, "~66×"). `corpus_v2` ships **`Lp = 80`,
   5,248 positions, and the exact ratio is 64.65×** — with the target block included, the live
   fraction is `425,984 / 27,541,504 = 1.547%`. One line.
2. **§5.1's Deep Sets citation should say which theorem it is using.** `wagstaff2019limitations`
   corrects `zaheer2017deepsets`' *sufficiency* theorem; §5.1 cites Deep Sets for *symmetry*, which
   the correction does not touch. Worth one clause precisely because the theorem being cited is the
   one corrected — and because the correction *does* bind every latent-bottleneck option §5.2 holds
   open, at `L ≥ K = 64`.
3. **§5.1 asserts what `ruoss2023randomized` and `hsieh2024foundinmiddle` now let it claim in a
   stronger form.** "The pointer head cannot learn a slot-position prior" is now measured from the
   negative-control side (−15.7% when randomised positions are unsorted), and "lost-in-the-middle is
   removed" can be stated as *not instantiated* (`bias(k)` has no `k`) rather than *averaged out*.
4. **§5.4's *"Peak VRAM never exceeds 15.5 GB, leaving headroom for larger K"*** was measured at
   `Lp = 32` / 2,176 encoder positions. The cross-attention memory term scales with `n_s`: at 5,248
   it is 1.03 GB per decoder layer in bf16 at micro-batch 32 *if materialised*, ~6.2 GB over six. The
   §5.4 supersession banner covers the ms/step figures but this sentence makes a forward-looking
   claim about `K` that is not re-established.
5. **§8.1's `positional | learned, separate enc/dec tables` row is now positively supported, not
   merely unchallenged** — `wang2021posbert` + `he2021deberta` + `sinha2021maskedorder`. The row
   should say so, because the current library also contains `haviv2022nopos`, which reads as a
   challenge to it if the metric axis is not named.

---

## 6. Transfer pricing

SCMD: **47M / 145M encoder-decoder**, masked-diffusion NELBO with `t ~ U(0.001, 0.999)`, 65
independent encoder sequences (`Lt = 128` + 64 × `Lp = 80`), `Ly = 384` bidirectional canvas,
structural permutation invariance across slots, 31.6M tokens repeated ~100×, one RTX 4090.

| recommendation | validated at | transfer |
|---|---|---|
| **Keep the learned absolute within-slot table** | 110M bidirectional MLM, 16 GB English, GLUE/SQuAD finetuned (`wang2021posbert`); RoBERTa-base MLM (`sinha2021maskedorder`); base-scale from-scratch MLM (`he2021deberta`) | **Strong.** Stack type, objective family and parameter scale all match. Weakness: every metric is finetuned classification, not generation; `wang2021posbert`'s arms all start from a `bert-base-uncased` checkpoint (not from scratch), which plausibly favours the learned-table arm. |
| **Never go position-free** | bidirectional MLM (`haviv2022nopos`), encoder-decoder MT at 65M (`shaw2018relative`), 110M MLM (`wang2021posbert`) | **Strong**, three independent non-causal confirmations. |
| **Consider untying position from the token embedding** | BERT-base 110M, 16 GB, fixed 15% MLM (`ke2021tupe`) | **Medium.** Right stack, right scale, wrong data regime (one pass over a large corpus vs 100 epochs over 31.6M tokens) and wrong mask schedule (fixed 15% vs `t ~ U(0,1)`). An inductive-bias gain that mostly buys *sample efficiency* may behave differently when samples are seen 100×. `lasri2022wordorder` says the positional choice should matter *more* at high mask rates, which cuts the other way. **This is the one arm with real headroom and real uncertainty.** |
| **`Lp` positions 50–79 carry unusable distance information** | 65M MT (`shaw2018relative`), 110M MLM (`wang2021posbert`) | **Medium-strong.** Both are at SCMD's sequence order (tens of tokens) and one is the right stack. |
| **Reshape, never a materialised mask** | A100/H100/A6000, LLaMA-3 8B causal, kv 256 MiB, head dim 64, lengths 2k–8k (`dong2024flexattention`); A100, 1.3–2.7B causal (`dao2024flashattention2`) | **Strong for the *ratio*, none for absolute TFLOPs/s.** These are kernel papers: they change no output. The block-size arithmetic (C8) is exact and hardware-independent; the 5.49–8.00× is variant-transferred (C7). **F11's table is arithmetic, not a citation — P4 must confirm it empirically.** |
| **~20–25% of encoder step time is `<pad>`** | IPU BERT-512 (`krell2022packing`); A100 BERT **inference** at lengths 64–384 (`zhai2023bytetransformer`); multi-GPU MLPerf PaddlePaddle (`zeng2022boosting`); V100 BERT-large unfused PyTorch (`ivanov2021datamovement`) | **Medium.** `zhai2023bytetransformer` is the closest (bidirectional encoder at SCMD's per-slot lengths) but is **inference only** — SCMD pays forward+backward. `ivanov2021datamovement`'s 61/25.5/13.5 split is on *unfused* PyTorch and is an upper bound on what a `torch.compile` stack leaves. SCMD's own occupancy is **derived from a mean, not measured** — this is the weakest number in the lane and §5.4 must measure it. |
| **Block-diagonal masking costs ~4% and gains quality** | IPU BERT-base (`krell2022packing`); A100 LLaMA **1.3B causal**, 150B tokens (`zhao2024seqcomposition`); 8B causal finetuning (`wang2025blockattention`) | **Throughput: strong** (two accelerators agree to 0.3 pts). **Quality: medium** — `zhao2024seqcomposition`'s mechanism is *distraction* between unrelated documents, and its own `BM25Chunk` arm (related neighbours, closest to SCMD's slot population) recovers most of the gain at 2K. And SCMD pays neither number if it takes the reshape. |
| **`K = 64` is trainable and evaluable** | ELECTRA 110M/330M finetuned, k=100 (`schlatt2025setencoder`); T5 220M/770M finetuned, K=100 (`izacard2021fid`); LLaMA2-7B SFT, k=5 (`zhang2024raft`) | **Medium.** Every source fine-tunes a pretrained checkpoint. **No from-scratch multi-item encoder exists in the literature at any `K`.** The pass-3 search says so explicitly. |
| **Pads are a healthy no-op; do not mask them without a replacement** | released BERT-base checkpoint (`clark2019bertattention`, `kobayashi2020attention`); BERT-base MLM **from scratch** (`bondarenko2023quantizable`); ViT-L/g self-supervised vision (`darcet2024registers`); NLLB-200 600M NMT inference, arXiv v1 (`mutisya2026attentionsinks`) | **Mechanism: medium-strong** — `bondarenko2023quantizable` is the right stack, right objective, from scratch. **Magnitudes: weak** — the only cross-attention number comes from the lane's weakest source, and its sink is `</s>`, not `<pad>`. `darcet2024registers`' artifacts need "a sufficiently big transformer" (ViT-L+); SCMD's pilot is 47M. **Treat as two instruments and one pre-registered contingency, not a design change.** |
| **Layer-sparse cross-attention (LSA)** | T5.1.1 250M–11B on TPUv4, **autoregressive greedy 32-token decoding** (`dejong2023fido`) | **FLOP arithmetic: strong** (re-derived at SCMD's shape and it holds). **The quality cost: weak** — LSA-6 was tuned with 24-layer decoders; on SCMD's 6–8-layer decoder LSA-6 means *one* cross-attention layer. **LSA-2 or LSA-3 is the honest transfer** (~19% of forward, ~43% of sampling on an 8-layer decoder). |
| **Do not compress per-slot memory** | T5-Base/Large/XL on KILT multi-task (`hofstatter2023fidlight`), re-measured on T5-Base (`dejong2023fido`); 223M Perceiver on Wikipedia+C4 (`jaegle2022perceiverio`) | **Strong for SCMD specifically**: the compression ratio that survives *grows with model size*, and SCMD at 47M is below T5-Base — the worst end. And Perceiver buys its compression back with **depth** (26–40 latent layers), a trade SCMD cannot make. |

**Rests only on out-of-regime evidence, flagged:** every lost-in-the-middle *magnitude* (7B–175B
prompted causal); `levy2024sametask`'s 0.92 → 0.68 (≥7B prompted, and the paper does not distinguish
"positions attended over" from "items to integrate", which differ by 64× for SCMD);
`cuconasu2024powerofnoise`'s 0.24-per-distractor (≤20 documents, prompted, one gold);
`lu2022fantastically`'s 35-point order swing (GPT-2/3 in-context, four demonstrations);
`ratner2023pcw`'s `B = 5–7` (training-free, shrinking windows); `darcet2024registers` (vision, ViT-L+).

---

## 7. The P4 decision surface

### 7.1 Decide, and the evidence is sufficient

**D1. Positional scheme — pin the learned absolute within-slot table.** Three convergent sources
(§2.1b). Cost: 40,960 params at `d = 512`, 61,440 at 768. **Spend no pilot arm.** NoPE is closed
(four sources). RoPE is declined (`su2024roformer`: wins the loss, loses 5 of 6 GLUE, in SCMD's stack
type at SCMD's scale; its one clean win is a *length* win SCMD has declared a non-goal). Learnable
sinusoidal APE is declined (−1.6 GLUE for 256 params; its wins are span prediction).
Record the decision in `[S9.thresholds]` with `wang2021posbert` as the citation.

**D2. No cross-slot positional information.** Structurally, as specified. Now supported from four
directions: the negative control (`ruoss2023randomized`, −15.7% and the 12.9-point invariant-task
gap), the trained construction (`schlatt2025setencoder`, k=100), the mechanism absence
(`chowdhury2026middleatbirth` + `wu2025positionbias`), and the decomposition
(`hsieh2024foundinmiddle`, `bias(k)` has no `k`). `wang2025blockattention`'s ~2-point position
re-encoding result does not apply — it prices a *meaningful* order, and SCMD's slot index encodes
only the shuffle.

**D3. Attention implementation — the batched reshape, not a mask.** `(B, 128)` for the target plus
`(B·64, 80)` for the slots, or one FA-2 `varlen` call with `cu_seqlens`. **Not `flex_attention` at
default block size** (C8: 16.0× of 64.65×, 75% dead work). **Never dense SDPA with a materialised
boolean mask** (27.5 MB/example, 0.88 GB at micro-batch 32, re-read every layer). Cross-attention
stays dense and unmasked. **This is the first thing to check if the re-pinned ms/step is large — but
`torch.compile` + a fused norm is cheaper still and attacks a different 39%.**

**D4. Reporting rule — renormalise every cross-attention statistic over content positions before
reporting it** (`mutisya2026attentionsinks`: failing to do so halves the measured effect). Costs
nothing; adopt now, before §9's ablations are written.

### 7.2 Measure at P4 — five instruments, all one-liners

| instrument | reads | source |
|---|---|---|
| `pad_weight_frac` **and** `pad_contrib_frac` per decoder layer — `Σα` over pads / `Σ‖α·V‖` over pads, each normalised by the content sums | large-first-small-second = healthy no-op, **leave the pads in**; large-both = padding enters the decoder state, un-padding becomes a *quality* fix | `kobayashi2020attention` (−0.69 vs −0.06), `clark2019bertattention`, `bondarenko2023quantizable` |
| mean and **p90 slot occupancy**, plus the histogram | converts §2.5's derived ~50% into a measurement; the histogram is what a length-grouping policy is built from | `zeng2022boosting` §IV.A, `krell2022packing` |
| max activation ∞-norm per epoch | R8 detector; 735 ± 55 in vanilla BERT-base from scratch, 21–39 with a no-op escape | `bondarenko2023quantizable`, `wortsman2023proxies` |
| output-norm histogram over encoder positions, bucketed by `is_pad` and within-slot index | ~10× median norm on a small fraction = the recycling regime; absence = below the scale where it happens | `darcet2024registers` (2.37% of tokens) |
| per-canvas-position unmasking rate and loss over `Ly` | the residual-only recency anchor; free from S14's AFP/τ data | `chowdhury2026middleatbirth` |

### 7.3 Genuinely undetermined — and what to do about each

**U1. Is `K = 64` the right budget?** No from-scratch multi-item-encoder measurement exists at any
`K`. The trained/prompted split (§2.7) puts SCMD on the good side, and `zhang2024raft` says training
with distractors beats training without — but SCMD's own justification for 64 is **sufficiency**
(S3's 0.99985 coverage, mean `|deps|` 2.5955), which is a different argument from quality-scaling and
the project should stop conflating them. **The cheap experiment, and it is the same one three notes
independently propose: pilot at `K ∈ {16, 32, 64}` with coverage held constant on the `K = 16`
subset, and read verified pass@1, not loss.** The encoder is 63.8% of forward FLOPs, so `K = 16` is
worth ~48% of the forward pass. `izacard2021fid` Table 2 supplies the fallback if 64 wins: **train at
small `K`, finetune at full `K` for 1,000 steps — 98.9% of full quality for 34.6% of the GPU hours,
a 2.89× saving** (but the untuned `K=5 → 100` gap is 8.7 EM, so the finetune is not optional).

**U2. Padding: leave it or delete it?** The throughput case says delete (~20–25%). The sink literature
says the pads are probably doing a job, and deleting them without a replacement puts a manufactured
no-op on a *pointer target* — R9 and R2 at once. **These are coupled and the order matters: if P4
un-pads, it must ship a no-op escape in the same change.** Registers (4 positions, 2,048 params) are
cheaper and more SCMD-shaped; gated attention (512 params/layer) is more general and has no
length-dependent hyper-parameter. **Pre-register one, conditional on D-list instrument 1.**

**U3. Untie the position table from the token embedding?** `ke2021tupe`'s +1.51 GLUE / 3.3× step
saving is the largest unspent number in this lane and the transfer is medium (§6). It is a two-line
change for the +0.68 half (separate projection matrices) and a real change for the rest. **This is
the one positional arm worth a pilot run** — unlike D1, which the evidence settles.

**U4. `Lp` truncation policy.** See §5.4 below; this is the one item where the code and the documents
disagree about what is being built.

**U5. Should slots see anything beyond themselves?** SCMD's slots see neither the target nor each
other. Three invariance-preserving options are now priced (C3), from "minimal overhead"
(`schlatt2025setencoder`'s one `[INT]` token per slot) to 2.6× encoder FLOPs (`izacard2021fid`'s
target-conditioning) to 64× (`wang2025pine`). `schlatt2025setencoder`'s own finding — inter-item
attention pays *only* under a novelty objective, where the right answer for one item depends on the
others — describes SCMD's task exactly. **Not a P4 change, but it should be recorded in §5.1 as a
priced option rather than an unconsidered one.**

### 7.4 A finding for P4 that is not in either staging document

**`scmd/data/build.py:272–278` truncates an over-`Lp` premise into its slot. It does not drop the
block, and there is no flag.**

```python
if len(toks) > geom.lp - geom.name_lp:
    # TRUNCATED, not dropped: §5.2's Lp is a budget and 7.2% of premises exceed it even
    # at 64 (§5.2's table).
    toks = toks[:geom.lp - geom.name_lp]
    stats.n_premise_truncated += 1
```

- Measured: `shard.premise_truncated` = **13,481 slot writes over 474,740 dep-set memberships =
  2.84%** at `Lp = 80` (`reports/S8b-M2-dataset.md:86`, report-only, `pass`). Distinct-premise and
  citation-weighted versions are `premise.under_lp_frac` and `premise.under_lp_weighted_ms16k`.
- **`ShardGeometry` carries no `is_truncated` field** (`scmd/data/shard.py:50–63`). A truncated slot
  is byte-indistinguishable from a complete one at training time, and it remains a **valid pointer
  target**.

Staging F9 recorded this as "the repo does not state, in one findable place, whether an over-`Lp`
premise is truncated or excluded". **The documentation half is closed — the code states it and a
gate counts it. The design half is live, and this lane sharpens it twice:**

1. `ding2024truncations` measures **up to 58.3% of closed-domain hallucination** as truncation-caused,
   and notes that encoder-decoder pipelines historically avoided the problem by construction. A
   truncated `∀ {α : Type*} [Monoid α] {a b : α}, a * b = b *` is not a weaker statement — it is not
   a statement.
2. `chen2024densex`'s "shorter and denser wins at fixed budget" — the one argument in the lane for
   *keeping `Lp` low* — **does not apply**, because its finer granularity is re-segmentation at unit
   boundaries and never mid-unit (C5).

**Action, P4, one line either way: either exclude over-`Lp` premises with their citing block (the
policy already applied to the 65 unrenderable ones and to GAP-M2-001's residual), or add an
`is_truncated` flag and exclude those slots from the pointer-label universe.** This is the same
species as GAP-M2-012 — a builder behaviour the documents do not state — and at 2.84% of citations it
is small enough to fix cheaply and large enough to matter.

---

## Appendix — what was and was not checked

**Checked:** 318 verbatim block quotes / 422 fragments against archived PDFs (46 keys via the real
test, `wang2021posbert` via the Wayback copy); 25 load-bearing numbers by hand `grep`; 8 derived
`[d]` quantities re-derived from scratch including F11's full 4×5 table; `build.py`'s truncation
policy and `shard.py`'s schema against the S8b report; `CLAUDE.md`'s G.2 claim clause by clause;
whitepaper §5.1/§5.2/§5.4/§8.1 and Appendix B's G.2 block.

**Not checked:** whether each PDF is the paper it claims to be (title pages were verified by the
acquiring passes, not re-verified here); anything in G.1/G.3/G.4/G.5 except where a G.2 note
cross-references it; `DISCREPANCIES.md`'s third-pass section, which had not been written at the time
of review.

**Not edited:** no note, no index, no test, no whitepaper. **Zero transcription errors were found, so
zero notes required an edit.**

**One observation outside this lane's scope:** `DISCREPANCIES.md` records `test_refs_quotes.py` at
**190 s** against the `unit` tier's 90 s budget. It ran in **48.9 s** here, over a library that has
since grown to 248 keys. Whoever raises the budget or adds the on-disk `pdftotext` cache should
re-derive that figure first.

**Scratch:** `$CLAUDE_JOB_DIR/tmp/g2review/verify.py` — the standalone replica, which imports the
real test module's helpers rather than reimplementing them. Not committed and no longer needed now
that the bib merge has landed.
