# attention — the expensive mask is the CROSS-attention one, and FlexAttention takes 89% of it

**Consumer:** `scmd/model/encoder.py`'s `(B·K, Lp)` reshape; the FlexAttention decision; §5.2's
encoder geometry; and `[S16]`/`[S18]`'s throughput pins, which the adopted stack moves.

> **This note was substantially wrong before 2026-08-03 and is rewritten.** It argued that the
> encoder reshape was the whole win and that a `BlockMask` "was not the answer". The mask ablation
> and the flex sweep say otherwise: the encoder mask costs **nothing**, the cross-attention mask
> costs **1.294×**, and FlexAttention captures **88.9%** of that. The old §3's block-alignment
> arithmetic was about a mask that is not the expensive one. What survives unchanged is §2.

## The one sentence

**Removing the encoder self-attention mask buys nothing (0.964×) and removing the cross-attention
mask buys 1.294×** — so the cost is decoder-queries-against-5,120-encoder-keys, not the slot
block-diagonal — **and a FlexAttention `BlockMask` recovers 1.252× of that 1.292× ceiling, with
`BLOCK_SIZE` 128 and 64 indistinguishable.**

## 1. The mask ablation — which mask actually costs

`arch_bench`, pilot geometry, micro-32, compiled, node1 **[m]**. Ceiling variants change what the
model computes and are bounds, not candidates:

| variant | ms/step | vs reference |
|---|---|---|
| reference — dense boolean mask, `compile` | 286.95 | 1.000 |
| **encoder self-attention mask removed** | 297.74 | **0.964×** — *no gain* |
| **cross-attention mask removed** | **221.75** | **1.294×** |
| both removed | 232.14 | 1.236× |

**The encoder mask is free and the cross-attention mask is the whole prize.** That is the opposite
of where this note, and the Tier G warning it was written against, were looking.

The mechanism is shape. After the `(B·K, Lp)` reshape the encoder's self-attention is 2,048
independent 80×80 problems with **no mask left to apply** — the slot boundary became a batch
boundary, which is exactly §2's point. Cross-attention is `Ly = 384` queries against
`K · Lp = 5,120` keys per example, and *that* score matrix carries a per-key padding mask which the
reshape does not touch and cannot.

Two of the "both removed" rows are non-additive (1.236× against a 1.294× single change) and an
earlier draw of the same three variants returned 509.89 / 453.41 / 473.40 — slower than baseline
and mutually inconsistent. Those were re-run; **6 of the 61 rows in the sweep returned 0.00 ms and
did not execute at all.** Read the ceiling rows as a bound with noise, not as a measurement.

## 2. The `(B·K, Lp)` reshape — unchanged, and still right

`D-mask-cost`, batch 8, `K = 64`, `Lp = 80` **[m]**, re-taken 2026-08-04 on an attested-idle card
(the 2026-08-03 draw is superseded — see §6):

| | 2026-08-04 (two draws) | 2026-08-03 (contended) |
|---|---|---|
| `(B·K, Lp)` reshape, flash | **0.2003 / 0.2002 ms** | 0.4347 |
| flat `(B, 5120)` + boolean block-diagonal mask, mem-efficient | **4.7575 / 4.7458 ms** | 10.2494 |
| **speedup** | **23.748× / 23.700×** | 23.577× |
| the mask tensor alone | **200.0 MiB** at batch 8 | 200.0 MiB |

**The ratio is what this section claims and the ratio did not move** — 23.577 → 23.700 across a
2.2× change in both absolutes. That is the strongest available evidence that the reshape's win is a
property of the shape rather than of the draw.

This stands. It is why §1's encoder row shows no gain: there is no encoder mask left to remove,
because the reshape already deleted it. **The reshape is not in competition with FlexAttention —
they address different masks**, and the shipped model wants both.

## 3. FlexAttention on the cross-attention mask — 1.252×, and block size does not matter

`arch_bench`, pilot, micro-32, compiled **[m]**:

| variant | ms/step | vs dense mask |
|---|---|---|
| dense boolean mask (reference) | 286.78 | 1.000 |
| **`BlockMask`, `BLOCK_SIZE = 128`** | **229.09** | **1.252×** |
| `BlockMask`, `BLOCK_SIZE = 64` | 230.03 | 1.247× |
| no-mask ceiling (`CEIL_nomask_dec_c`) | 221.90 | 1.292× |

**FlexAttention captures 88.9% of the available prize**, and `BLOCK_SIZE` 128 vs 64 differ by
**0.41%** — inside run-to-run noise.

**The prediction this note previously carried is refuted.** It argued that `Lp = 80` does not divide
`BLOCK_SIZE = 128`, so no block aligns to a slot, so a `BlockMask` would compute 105 of 1,681 blocks
and recover "16.01× of the 64.65× ideal" — and that dropping to `BLOCK_SIZE = 32` would recover
48.03×. That arithmetic was about the **encoder block-diagonal** mask. Applied to the mask that
actually costs — a *cross-attention padding* mask, whose structure is contiguous valid-prefix runs
per slot, not a block diagonal — it does not predict anything, and the measured block-size
insensitivity shows why: the sparsity being skipped is not slot-aligned in the first place.

`dong2024flexattention`'s headline **5.49–8.00×** remains the wrong number for this geometry — the
realised figure is **1.252× on the step** — but the direction was right and this note had it
backwards.

## 4. The full adopted stack, and what it does to the calendar

`compile` + flex, measured at **both** tiers **[m]**:

| | pilot (micro-32) | main-150M (micro-8) |
|---|---|---|
| baseline | 342.27 ms · MFU 0.374 | 222.70 ms · MFU 0.444 |
| `+ compile` | 287.95 · 0.445 | 193.52 · 0.511 |
| `+ compile + flex` | 229.09 · 0.559 | **164.34 · 0.602** |
| **total** | **1.494×** | **1.355×** |

**MFU 0.602 at the main tier**, against a flash-attention practical ceiling near 0.72. The "roughly a
third of the machine unaccounted for" that `OPEN.md` G-3 recorded was, in large part, the
cross-attention mask.

Calendar, if the pins are re-taken: main **6.19 → 4.59 days**, epochs/day **16.2 → 21.9**.

## 5. Backend selection is still worth checking

`D-sdpa-backends` **[m]**, re-taken 2026-08-04 on an attested-idle card:

| shape | flash | mem-efficient | math |
|---|---|---|---|
| encoder slot, reshaped `(2048, 8, 80, 80, 64)` | 0.7381 | **0.7248** | 9.4452 |
| decoder self `(32, 8, 384, 384, 64)` | **0.0666** | 0.0811 | 1.8547 |
| cross `(32, 8, 384, 5120, 64)` | **0.8200** | 1.0056 | 23.2292 |

**Two claims this section previously made are withdrawn.** *"`math` cannot run two of the three
shapes"* is **refuted** — it runs all three, and the two `null`s in the 2026-08-03 draw were memory
pressure from a co-resident process, not a capability of the backend. And the absolute
milliseconds were ~2.2× high for the same reason (§6).

What survives, and is now measured twice: **flash wins the two decoder shapes** (1.22× and 1.23×
over mem-efficient, against the superseded draw's 1.66× and 1.24×), and **at the encoder's
reshaped slot shape the two tie**, with mem-efficient a hair ahead — 0.7248 against 0.7381, where
the old draw had 1.6033 against 1.6050. `Lp = 80` is too small for the flash kernel's tiling to
pay, exactly as before.

A silent fall-back to `math` is not slow, it is broken — 28× here. Verify with
`torch.nn.attention.sdpa_kernel` rather than assuming, and note that FlexAttention replaces this
choice entirely for the cross-attention path.

## 6. The 2026-08-03 A–D draw was contended, and the fixture's own metadata says so

G-6 asked for a second draw of A–D. It was taken 2026-08-04 and **the two draws disagree
systematically**: every SDPA timing in the 2026-08-03 fixture is ~2.2× slow (0.44–0.47× across
eight independent rows) and two `math` rows read `null`. Two clean draws 16 minutes apart agree
with each other to **0.3%** on every one of those rows.

The mechanism is in the fixture's own `_hosts` block rather than inferred: the `A-D` entry carries
**no `foreign_compute_apps` key at all**, where `E`'s does and reads `[]` — so A–D was recorded
before the idle guard existed and was never attested idle. It is stamped `16:45:00Z`, **79 seconds
before** the `E-thermal-sustain-CONTAMINATED` attempt at `16:46:19Z` that
[sustained](sustained.md) §3 already identifies as sharing the card with an `arch_bench` sweep.
The `_note`'s claim that A–D was taken "on a verified-idle card" was not supported by the record
beside it.

**This is finding 2 arriving a second time, on a different probe group** — and it is why the
superseded rows are kept in the fixture as `D-sdpa-backends-CONTAMINATED` and
`D-mask-cost-CONTAMINATED` rather than deleted.

**Nothing downstream changes.** Every claim these two probes support is a *ratio* — the reshape's
23.6×, the backend ranking, the tie at the slot shape — and every ratio survived. The one row that
does not replicate even between the two clean draws is `fp32_tflops` (50.02 / 53.45 / 56.42), which
is a non-tensor-core path and moves the derived `bf16_over_fp32` and `tf32_over_fp32` with it; the
tensor-core rates themselves repeat to 0.55% (bf16 164.73 / 163.83 / 164.23).
