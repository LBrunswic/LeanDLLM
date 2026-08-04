# packing — 57% of the encoder is `<pad>`, and removing it is a measured 1.866×

**Consumer:** `scmd/model/encoder.py`'s `(B·K, Lp)` fold; `[S8b]`'s `Lp` decision; and
[optimizations](optimizations.md), where this is the largest unclaimed item and the only large one
that changes no computed value. Also §5.4's throughput rows, which it would move again.

## The one sentence

**The encoder carries 5,248 memory positions of which ~2,336 hold a real token, and running the
packed-equivalent shape is a measured 1.866× on the whole step** — larger than every optimisation
adopted so far combined, with no numerics change and no quality question.

## 1. The arithmetic that motivates it

`enc_proj` is **60.3%** of forward FLOPs at pilot and **65.9%** at main [d, from
`run.flops_per_example`], and the mean rendered premise is **34.483 tokens [m]** in an 80-token
slot. So roughly **35% of every training FLOP is spent on `<pad>`**. A packed encoder carries
`Lt + K·mean = 128 + 64 × 34.483 ≈ 2,336` positions against 5,248.

## 2. The ceiling, measured rather than extrapolated

`arch_bench --batch batch6_pack`, pilot geometry, micro-32, compile + flex128, node1 idle **[m]**.
`CEIL_pack35` runs `Lp = 35` — `mem_len` 2,368, the packed-equivalent shape — and is a **ceiling**:
it changes what the model computes and is a bound, not a candidate.

| variant | ms/step | vs reference |
|---|---|---|
| **! packed-equivalent shape (`Lp = 35`, mem_len 2,368)** | **123.23** | **1.866×** |
| ! `Lp = 48` rung (mem_len 3,200) | 152.27 | 1.510× |
| reference — `Lp = 80`, compile + flex128 | 229.95 | 1.000× |

The ceiling is **conservative**: 2,368 positions against true packing's ~2,336.

Stacked on the adopted `compile` + `flex128`, that is **2.78× over the shipped path**, or a pilot
pair of **1.72 days** against 4.78.

## 3. The sparsity is only collectable by packing — a smarter mask cannot get it

This is the result that decides the approach, and it is a control rather than a ceiling. Every
figure in this campaign was taken on `synthetic_batch`'s `premise_len ~ U[Lp/2, Lp]` — mean 60, a
**75% slot fill** whose floor sits *above* the corpus's 34.483 mean. Re-drawing lengths from S8b's
committed coverage curve (which *is* the length CDF: the fraction fitting within `Lp` is the fraction
shorter than it) gives a **41% fill**, and changes essentially nothing **[m]**:

| | synthetic U[40,80] | corpus_v2 lengths |
|---|---|---|
| dense mask, compiled | 286.95 | 286.85 |
| flex128, compiled | 229.95 | 228.60 |
| **flex advantage** | **1.252×** | **1.255×** |

**FlexAttention's entire win is kernel quality, not sparsity exploitation.** Each slot is 80
contiguous memory positions, a 128-wide block straddles 1.6 slots, and with ~33 real tokens per slot
almost no block is *entirely* empty — so `BlockMask` can never skip one. Feeding it a corpus two
thirds emptier buys 0.6%.

The dense path is indifferent to the length distribution to **0.03%**, which is the control working.

## 4. What building it costs, and the risk the ceiling does not capture

`cu_seqlens`-style folding of the encoder projections, plus segment-wise pooling for the pointer
head's per-slot vectors, plus a variable-length memory for the cross-attention.

**The unpriced risk is ragged shapes.** `torch.compile` contributes 1.19× on this model precisely
because every shape is static by construction, and packing makes the batch's total length vary
per step. Bucketing the packed total to a multiple of 128 should keep shapes static enough to hold
the compile win — but that is an assumption, and it must be measured *inside* the packing work
rather than discovered after it.

## 5. Related

[attention](attention.md) §1 for why the encoder's own mask is free and the cross-attention's is
not; [headdim](headdim.md) §1 for the other property of the same memory-efficient kernel;
[shapes](shapes.md) for `Lp = 80`'s tile alignment, which — separately — does **not** surface in the
step: normalising each `Lp` rung by its memory positions gives 673k → 772k positions/s monotonically
from `Lp` 48 to 128, with no discontinuity at the tile-aligned values **[m]**.
