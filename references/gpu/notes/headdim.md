# headdim — 64 is not a convention, it is a cliff edge, and the neighbourhood is 6–10× deep

**Consumer:** §5.2's `h` and `[S9]`'s "head dimension 64", which this note upgrades from an inherited
convention to a hardware constraint; and any future width change, because it decides which of `d`
and `h` is free to move. Supersedes [shapes](shapes.md) §1's reading that a head dim of exactly 64
is simply well-formed.

## The one sentence

**A head dim that is not a multiple of 8 costs 6.4–10.4× in the attention kernel and 17–31% in the
whole step; 64 is additionally a tuned optimum worth a further 17–42% in the kernel over 48/72/96,
with no gradient — 72 is worse than both its neighbours — while `d` itself is nearly free, costing
2–3% off the 64-grid.**

## 1. The measurement, with the model taken away

`arch_bench --sdpa-sweep`: `F.scaled_dot_product_attention` alone, fwd+bwd, bf16, `d = 576` held
fixed so `h = d/head_dim` and the total attention work is constant. `enc` is the shipped encoder
shape after the `(B·K, Lp)` reshape — `(1024, h, 80, hd)` **with a key-padding mask**; `dec_self` is
`(16, h, 384, hd)` without one. node1, verified idle **[m]**:

| head_dim | 16 | **18** | 24 | 32 | **36** | 48 | **64** | 72 | 96 | 144 | 192 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| multiple of 8 | y | **n** | y | y | **n** | y | y | y | y | y | y |
| enc, vs 64 | 2.26 | **10.37** | 1.68 | 1.39 | **6.38** | 1.17 | **1.00** | 1.42 | 1.23 | 2.10 | 1.87 |
| dec_self, vs 64 | 1.75 | 2.03 | 1.28 | 0.99 | 1.81 | 1.21 | 1.00 | 1.17 | 1.06 | 1.15 | 1.28 |

**Two classes with no overlap.** Every non-multiple of 8 is ≥ 6.38× at the encoder shape; every
multiple of 8 is ≤ 2.26×. The boundary is exactly a 16-byte vectorised load — 8 elements in bf16 —
along the head axis.

**It is the ENCODER shape that carries it.** Same head dims at the decoder's longer, unmasked shape
spread only 1.81× worst-case, and head_dim 32 is a hair *faster* than 64 there. The encoder is the
site with a key-padding mask, which disqualifies flash and pins it to the memory-efficient backend.
So this is a property of **the memory-efficient kernel at short sequence lengths** — the same kernel
[attention](attention.md) §1 finds the encoder is better off staying on (removing its mask is a
0.964× regression). One kernel, two findings.

## 2. The same effect in the whole step, diluted

`arch_bench`, `n_enc=4 n_dec=6`, compile + flex128, micro-16, node1 **[m]**. Within each block the
parameter count is IDENTICAL — attention is `4d²` whatever `h` is — so these are pure kernel effects:

| d = 512 (47.22 M) | hd 64 | hd 32 | hd 128 | hd 16 |
|---|---|---|---|---|
| ms/step | **118.1** | 121.3 | 125.9 | 132.5 |
| penalty | — | +2.7% | +6.6% | +12.2% |

| d = 576 (58.54 M) | hd 64 | hd 48 | hd 24 | hd 96 | hd 72 | **hd 36** |
|---|---|---|---|---|---|---|
| ms/step | **140.7** | 148.3 | 153.6 | 153.8 | 164.4 | **181.0** |
| penalty | — | +5.4% | +9.2% | +8.8% | +16.3% | **+28.7%** |

`hd 36` also uses **15% more VRAM** (13.53 vs 11.73 GB), which reads as a fallback path rather than a
slower tuned one. The step numbers understate the kernel numbers by roughly an order of magnitude,
because attention is a minority of the step.

## 3. Width is free; only the head dim is not

With head_dim pinned at **32** and `d` crossing the 64-grid (`h` = 14…18), off-grid widths cost
**2.1%** (d=480) and **2.7%** (d=544) against their neighbours' midpoint **[m]**. With head_dim
pinned at 64 and `d` stepping by 64 from 384 to 768, MFU rises smoothly **0.468 → 0.632** and the odd
multiples of 64 sit ~1% off the interpolated line. **So `d` is a quality decision and `h` is a
hardware one.**

## 4. The confound that made this look like a width result, and nearly shipped as one

The first sweep held `h = 8` and moved `d`. At `h = 8`, `d = 8 × head_dim` — so *"`d` is on the
64-grid"* and *"head_dim is a multiple of 8"* are not correlated variables, they are **the same
statement**. That sweep was structurally incapable of separating them, and it was first read as a
head_dim result costing 3–34%. Only varying `h` breaks the identity, and it splits the effect into
~2.5% of width and 17–31% of head dim.

**The general lesson for this KB:** on a transformer, `d`, `h` and head_dim are related by an
identity, so a sweep that moves one of the three is always moving two. State which two.

## 5. What this changes

- `[S9]`'s "head dimension 64" is a **requirement**, not a convention inherited from the co-design
  literature. Write it as one.
- The usable rule is two-tier: **multiple of 8 is mandatory** (6–10× in the kernel), **64 is optimal**
  (a further 17–42% over other multiples of 8, unpredictably — 56 is cheap, 72 is not).
- Any iso-parameter re-matching must come from the FFN multiplier or depth. It **cannot** come from
  trading `h` at fixed `d`, which was an option before this was measured.

## 6. What is not settled

Why 72 is worse than 48, 64 and 96 despite being a multiple of 8. It reproduces in pure SDPA, so it
is the kernel and not the model — but nothing here explains the mechanism, and the ranking within
the multiples of 8 (64 < 48 < 96 < 32 < 72 < 24 < 192 < 144 < 16) fits no rule this note can state.
Treat any non-64 head dim as needing its own measurement.
