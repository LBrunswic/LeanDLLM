# memory — the 72 MiB L2 is the whole story, and it has a cliff you can stand on

**Consumer:** micro-batch selection (`configs/pilot40m.toml` at 32, `configs/main150m.toml` forced to
**8** because 16 OOMs); §5.4's `peak_vram_gb` rows; and any judgement about whether a shape change is
"free" — on this card that depends almost entirely on which side of 72 MiB it lands.

## The one sentence

**Ada put 72 MiB of L2 on this die, and it behaves like a second, 4× faster memory system** — a
working set that fits reads at 3,758 GB/s and one that does not reads at 919, with the knee exactly
at the cache size. Every other memory fact about this card is downstream of that one.

> **TWO CORRECTIONS FROM THE STEP ITSELF, 2026-08-03/04. Both narrow this note's headline.**
>
> **(a) The L2 cliff does not surface in SCMD's training step.** Sweeping micro-batch across the
> 72 MiB boundary — the encoder activation is 5.37 MB/example, so micro 4→32 spans ~21→172 MB —
> both metrics rise **monotonically** with batch size **[m]**:
>
> | micro | 4 | 8 | 16 | 32 |
> |---|---|---|---|---|
> | working set | ~21 MB | ~43 MB | ~86 MB | ~172 MB |
> | examples/s | 118.4 | 129.3 | 136.9 | **140.0** |
> | MFU | 0.467 | 0.520 | 0.537 | **0.562** |
>
> There is no knee at 72 MiB and no advantage to staying under it. **Occupancy dominates L2
> residency at every point measured**, so micro-batch is purely a VRAM knob and GAP-M5-006 may keep
> choosing it on that axis. The 4.09× cliff below is real for a copy kernel and does not transfer.
>
> **(b) `configs/main150m.toml` is NOT forced to 8 — that was measured on the uncompiled path.**
> main-150M at micro-16 with compile + flex128 runs in **311.4 ms at 23.10 GB, MFU 0.634** **[m]**,
> against micro-8's 165.2 ms / 12.62 GB / 0.597 — i.e. **+6.1% examples/s** and §8.1's effective
> batch of 64 needs **4× accumulation instead of 8×**. Caveat that must travel with it: 23.10 of
> 25.281 GB is **91.4%**, so the standing +10% pin rule would give 25.41 GB and *exceed the card* —
> micro-16 at main cannot be pinned by the usual rule, and a multi-day run there is exposed to the
> fragmentation [OPEN](../OPEN.md) G-5 raises.

## 1. HBM bandwidth is 91% of theoretical, which is as good as it gets

`C-hbm-bandwidth` — device-to-device copy, 1 GiB working set (far past L2) **[m]**:

| | |
|---|---|
| achieved | **919.0 GB/s** |
| theoretical (10,501 MHz × 2 × 384 bit) | 1,008.1 GB/s |
| efficiency | **0.9116** |

91% on a pure streaming copy is the practical ceiling; nothing you write will beat it. **Use 919, not
1,008, as the denominator** for any bandwidth-bound estimate.

## 2. The L2 cliff, measured

`C-l2-cliff` — same copy, working set swept across the 72 MiB cache **[m]**:

| total working set (MiB) | 8 | 16 | 32 | 48 | 64 | **72** | 96 | 128 | 256 | 1024 |
|---|---|---|---|---|---|---|---|---|---|---|
| GB/s | 2,303 | 2,982 | 3,455 | 3,661 | **3,758** | 2,588 | **926** | 879 | 921 | 919 |

Read it as three regimes:

- **≤ 64 MiB — resident.** Up to **3,758 GB/s**, which is **4.09×** the HBM figure. The curve is
  still climbing at 64 because small sets do not have enough parallelism to saturate, not because
  they miss.
- **72 MiB — the knee.** 2,588 GB/s. The set nominally *equals* the cache, and real caches are not
  fully associative, so a fraction is already spilling.
- **≥ 96 MiB — evicted.** 879–926 GB/s, i.e. HBM. **The fall from 64 to 96 MiB is 4.06× for a 1.5×
  change in size.**

## 3. What this means for SCMD, stated carefully

The temptation is to conclude "keep activations under 72 MiB". That is **not** a conclusion this
measurement supports, and the reason is worth writing down:

- The probe is a **streaming copy** with no reuse. A training step is not that. L2 helps a GEMM
  through *reuse* of tiles, which cuBLAS already schedules for, and the benefit is neither 4× nor
  zero.
- SCMD's per-step activation footprint is **far** past 72 MiB — the pilot peaks at **21.946 GB** at
  micro-batch 32. Nothing about the shipped geometry is L2-resident and nothing will make it so.

What the cliff **does** justify:

1. **Small tensors are cheaper than their size suggests**, so a fused kernel that keeps a working set
   under ~64 MiB between stages plausibly pays more here than on a 40 MiB-L2 A100 or a 6 MiB-L2
   GA102. This is a *candidate* explanation for `torch.compile` being worth **1.22×** on the pilot
   step ([arithmetic](arithmetic.md) §4) rather than the few percent that is folklore — it is not
   established, and nothing here attributes the win to L2 residency by measurement.
2. **A benchmark whose working set fits is not measuring memory at all.** Any micro-benchmark on this
   card must state its working set, or its bandwidth number is unfalsifiable.
3. **Micro-batch changes cross the cliff invisibly.** Going 8 → 16 → 32 doubles activation sizes; the
   step where a hot intermediate stops fitting is a throughput discontinuity with no error message.

## 4. The VRAM budget, and why main-150M runs at micro-batch 8

25.281 GB decimal / 23.545 GiB, less the CUDA context and allocator fragmentation. Measured at P4 on
`corpus_v2` at `Lp = 80` **[m]**:

| tier | micro-batch | ms/step | peak VRAM |
|---|---|---|---|
| pilot-40M | 32 | 341.593 | **21.946 GB** |
| main-150M | **8** | 221.848 | 13.512 GB |

main-150M **OOMs at micro-batch 16**, which is why `configs/main150m.toml` must move to 8 × 8. The
encoder went 2,176 → 4,224 → **5,248** tokens/example across the `Lp` corrections, and §2.3's
*"VRAM — not binding"* was written at `Lp = 32`. **At this geometry it is binding**, and the two R4
arms cannot co-reside on one card.

**21.946 of 25.281 GB is 87%.** That is not much headroom for a 6.19-day run — a fragmentation-driven
OOM at hour 100 costs the run, and `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` is the cheap
insurance that was not measured here.
