# GPU knowledge base — what node1's card does, pinned to the card we run

Every throughput number in this project is a property of **one** die under **one** driver. The Lean
KB's failure mode is staleness — a probe goes red when Lean changes. This one's failure mode is
**transfer**: a figure taken on `hyperlolipop`'s RTX 4090 *Laptop* (AD103, 16 GB, ~150 W) is a
different part, and it is wrong here in a way that reads as right. `gpu24` already refuses a card
under 23 GB for exactly this reason; this KB is the same rule applied to the *facts* rather than to
the gates.

**This is the place to look before rediscovering.** It is not a CUDA tutorial: a note is written only
when something in this repo needs it, and every note names that consumer on a `**Consumer:**` line.

## How a claim is pinned

| kind of claim | evidence |
|---|---|
| structural (*"the L2 is 72 MiB"*) | `torch.cuda.get_device_properties` / `nvidia-smi`, recorded verbatim in the fixture |
| behavioural (*"TF32 is half of BF16"*) | a **probe** in `tools/measure/gpu_probes.py`, reply recorded in `tests/fixtures/gpu_probes/replies.json` |
| about SCMD's own step | `tools/measure/arch_bench.py` — the loop tool, cited with its row |
| external (*"dimensions divisible by 64"*) | a quoted source in [sources.md](sources.md), marked `[local]` (re-derivable from `pdf/`) or `[fetched]` (transcribed from a live page) |

**External claims are in [sources.md](sources.md), deliberately not in `scmd.bib`.** That library is
a bibliography of papers kept in four-way sync and requiring an archived PDF per entry; most of what
grounds this KB is vendor documentation with no eprint. Filing it there would mean seven `NO_PDF`
rows. One entry — arXiv:2401.14489 — is a real paper and could earn a `scmd.bib` row if a stage ever
acts on it.

Pinned at **node1 · RTX 4090 (AD102, cc 8.9) · driver 610.43.02 · VBIOS 95.02.18.80.95 ·
torch 2.10.0+cu128 · CUDA 12.8 · python 3.13.14**.

```bash
python -m tools.measure.gpu_probes --list            # what is pinned
python -m tools.measure.gpu_probes --only A,B,C,D    # ~10 s, node1 only
python -m tools.measure.gpu_probes --only E --sustain-seconds 420   # the thermal curve, as taken
```

**Neither tool is a gate.** `scmd/model/cli.py throughput` remains the only pass that can satisfy a
`required_measurement`, exactly as `arch_bench.py` cannot. A figure produced while characterising a
card must never land in a report by accident.

**The GPU must be idle, and `gpu_probes.py` now refuses when it is not.** Both tools measure a card
they assume they own. The sweep running when this KB was first attempted (`arch_bench --batch
batch1`, 39% util, 14.5 GB) contaminated the thermal probe and would have contaminated every other
row. The guard is `foreign_compute_apps()`; `--allow-shared` overrides it deliberately. This is not
a formality — see finding 2.

**Probe suite last taken: 2026-08-03 on node1**, GPU verified idle. A–D at 16:44–16:46Z (1 MiB, no
compute apps); `E-thermal-sustain` re-taken clean at 16:56–17:03Z for 420 s after the first attempt
was contaminated — `foreign_compute_apps` empty at start and end, `contention_suspected` false.

## Notes

| note | grounds | probes |
|---|---|---|
| [card](notes/card.md) | the `gpu24` tier's 23 GB floor; every `peak_vram_gb` row; §2.3's "VRAM — not binding" | `A-device-properties`, `A-occupancy-ceiling` |
| [arithmetic](notes/arithmetic.md) | MFU's denominator; the bf16 choice in §8.1; `[S9]`'s throughput rows | `B-gemm-peaks`, `B-gemm-size-curve`, `B-alignment` |
| [memory](notes/memory.md) | micro-batch selection; main-150M's forced 8×8; the `Lp` geometry | `C-hbm-bandwidth`, `C-l2-cliff` |
| [attention](notes/attention.md) | `scmd/model/encoder.py`'s `(B·K, Lp)` reshape; the FlexAttention decision | `D-sdpa-backends`, `D-mask-cost` |
| [sustained](notes/sustained.md) | **R4's 6.19-day calendar**; `[S16]`/`[S18]`'s `epochs_per_day`; **§5: what a multi-day run actually fails on** | `E-thermal-sustain` |
| [precision](notes/precision.md) | §8.1's bf16 + fp32 masters; MFU's denominator; **the largest unclaimed speedup** | `F-fp16-accumulate`, `F-fp8-scaled-mm` |
| [shapes](notes/shapes.md) | §5.2's `d`/`h`/depth; `[S8b]`'s `Lp` ladder — width & depth as a *tiling* question | `B-alignment` + `sources.md` S-4/S-6 |
| [kernels](notes/kernels.md) | anything below `torch.nn`: Triton, CUTLASS, `sdpa_kernel`, compile flags | `F-l2-persistence`, `A-occupancy-ceiling` |
| **[optimizations](notes/optimizations.md)** | **the register** — every proposed change crossed against numerics, determinism, R4 arm symmetry and **R8**; read this before spending a day on any row | all of the above + `[S16]` |
| **[headdim](notes/headdim.md)** | `[S9]`'s "head dimension 64", upgraded from convention to **requirement**; which of `d` and `h` is free to move | `arch_bench --sdpa-sweep`, batches 8–9 |
| **[packing](notes/packing.md)** | the encoder's 57% `<pad>` — **the largest unclaimed win**, and the only large one that changes no computed value | `arch_bench --batch batch6_pack` |
| [fp8](notes/fp8.md) | O-4 in depth — formats, the scaling ladder, the 14-bit accumulator, and why the failure mode is late | `F-fp8-scaled-mm` + `sources.md` S-11…S-16 |

## The twenty-five findings these passes produced

Facts nothing in the repo recorded before, each with its probe. **1–9 are the measured pass;
10–12 the literature pass; 13 the stability cross-reference; 14–15 the 61-row `arch_bench` sweep of
2026-08-03, which answered two open questions and refuted one of this KB's own claims; 16–17 the FP8
deep pass; **18–22 the 2026-08-04 campaign, which answered five open questions and corrected three
of the findings below (1, 3, 10); 23 is G-6's owed second draw, which corrected two more (6, 8);
24 was produced by an incident rather than by a pass, and **25 closes that incident**.**

25. **The 12VHPWR connector was the cause, the card was repaired, and the return state measures
    clean — but a repaired power path does not retire a memory question.** Finding 24 ranked PSU and
    CPU/IMC above the card; physical inspection on 2026-08-24 found **four burnt male pins with
    melted plastic on both halves of the 12VHPWR joint**, which explains every GPU episode in that
    finding's table (a browning-out card emits truncated TLPs and stops returning credits — the
    `MalfTLP`+`RxOF` pair the logs storm with) and explains the escalation arithmetically (four
    compromised pins put ~18 A through two rated ~9.2 A; contact resistance rises, which raises
    heat, which raises resistance). The card returned from repair with a higher-quality connector,
    and on 2026-09-06 it reads **160.7 TFLOPS** warm on a 48.6 s bf16 8192³ GEMM against node1's
    pinned **161**, 449.27 W of 450, SM 2,490 MHz, 73 °C, with **zero AER errors and zero `Xid`**
    since the 2026-09-05 boot. **Two things must not be read into that.** (a) The **Q-Code 52 POST
    memory-init failures and the AC-cut requirement are NOT explained by the connector**; the
    CPU/IMC hypothesis survives for those alone and the Memtest86+ / DRAM-notch discriminators are
    still owed — but they were never GPU hypotheses, so they are not a reason to withhold GPU work.
    (b) **A degrading resistive joint fails on current slew, not on mean watts** — finding 24's
    first draft read episode 5 arriving at an idle→load transition as *exculpatory* for the power
    path, and it was the signature. `dI/dt` is maximal exactly at clock ramp. Read a connector
    fault by the transition, never by the power column. Separately and benignly: the link
    negotiates **Gen4 x8** of a max x16 because the Raptor Lake PEG is bifurcated x8/x8 by a
    Crucial T710 NVMe on `00:01.1` — checked rather than assumed, because x8 after a reinstall is
    the classic partial-seat symptom, and it is not that (`sustained` finding 25).

24. **A card that is nominal on every column this KB measures can be 20 ms from falling off the
    bus.** S17's pilot arm ran 32.58 h of continuous training — `step_ms` mean 458.68 with no trend,
    `vram_peak_gb` flat at 10.843, 77 °C, MFU 0.569 — and then took `Xid 79, GPU has fallen off the
    bus`, followed by `Xid 154 … recovery action changed to 0x2 (OS Reboot)`. **No throughput series
    is a health signal**: §1's decay-then-flat curve is the whole of what one can say, and it says
    nothing about whether a multi-day run completes. The card *measures* undamaged (159.5 TFLOPS on a
    63 s bf16 GEMM afterwards; the run resumed at MFU 0.5697 against a pre-fault 0.5694) and consumer
    parts report `ECC: N/A`, so there is no correctable-error counter to consult as a precursor
    either. **The fault is probably not the GPU**: the reboot then failed at Q-Code 52 (memory init)
    and cleared only on an AC cut, which is the second memory-detection failure in five days, on a
    box that is entirely at stock — so PSU and i9-14900K Vmin-shift outrank the card, and the CPU
    hosts the PEG root port the 4090 hangs off. What bounded the damage was the **checkpoint
    cadence** — 11.4 minutes of work lost out of 32.58 h — and what did not was any software layer,
    because `Xid 154` means the driver itself declares in-process recovery impossible. **R4's
    matched-AR arm needs 75.6 h from a machine that failed at 33 and cannot detect a memory error;
    diagnose before committing it** (`sustained` §5, [OPEN](OPEN.md) G-11).

23. **The 2026-08-03 A–D draw was contended, and this KB's own fixture proves it.** G-6's owed
    second draw disagrees systematically: every SDPA timing in the committed fixture is **~2.2×
    slow** (0.44–0.47× across eight independent rows) and two `math` rows read `null`. Two clean
    draws sixteen minutes apart agree with each other to **0.3%**. The mechanism is not inferred —
    the fixture's `_hosts["A-D"]` entry carries **no `foreign_compute_apps` key at all**, where
    `E`'s does and reads `[]`, and it is stamped **79 seconds before** the
    `E-thermal-sustain-CONTAMINATED` attempt that finding 2 already attributes to a co-resident
    `arch_bench` sweep. **This is finding 2 a second time, on a different probe group** — and the
    reason the superseded rows are kept as `*-CONTAMINATED` rather than deleted.
    **Every ratio survived**: `D-mask-cost.speedup` 23.577 → 23.700, the backend ranking, the tie at
    the slot shape. Only absolutes moved, and the one row that fails to replicate even between the
    two clean draws is `fp32_tflops` (50.02 / 53.45 / 56.42) — a non-tensor-core path, which drags
    `bf16_over_fp32` and `tf32_over_fp32` with it while the tensor-core rates repeat to **0.55%**
    (bf16 164.73 / 163.83 / 164.23). **A KB whose claims are ratios was protected by that choice**
    (`attention`).

18. **head_dim is the hardware constraint; `d` is not — and finding 11 understates it.** A head dim
    that is **not a multiple of 8** costs **6.4–10.4×** in the attention kernel (`F.sdpa` alone,
    `d = 576` held fixed, so total attention work is constant) and **17–31%** in the whole step. 64
    is additionally a *tuned* optimum worth a further 17–42% over 48/72/96, **with no gradient** —
    72 is worse than both its neighbours. Meanwhile `d` off the 64-grid costs only **2–3%**. The
    effect lives at the **encoder** shape, which carries a key-padding mask and is therefore pinned
    to the memory-efficient backend; the decoder's longer unmasked shape spreads only 1.81×. So it
    is a property of that kernel at short sequence lengths — the same kernel finding 14 shows the
    encoder is better off staying on. **The confound worth not repeating:** at `h = 8`,
    `d = 8 × head_dim`, so *"`d` on the 64-grid"* and *"head_dim a multiple of 8"* are the **same
    statement**; only varying `h` separates them, and before that this read as a width result
    (`headdim`).

19. **A training step does NOT decay, and finding 1's 4.9% haircut does not apply to it.** 30 minutes
    of the adopted stack in 50-step windows, card idle throughout: **drift 0.9948**, sustained/burst
    **1.0052**, best 229.362 / worst 233.029 ms (1.6% spread), flat at 78 °C **[m]**. The last window
    is 0.5% *faster* than the first. It draws **more** power than the decaying GEMM (416 W against
    398 W) and still holds its clock — **watts and throughput are only coupled when the work is
    uniform**, which is finding 2 from the other side. G-1's own reasoning predicted the direction.
    **R4's calendar needs no sustained haircut** (`sustained`).

20. **FP8 is a 1.72× REGRESSION end-to-end, and finding 10's 2.013× does not transfer.** Pilot,
    micro-8, e4m3 on all three GEMMs: adopted stack 61.95 ms, FP8 + compile **106.65**. Three
    independent causes, none removed by a better recipe: Amdahl caps it at ~1.4× (`nn.Linear` is
    ~60% of forward FLOPs); conversion traffic is O(activations) per layer per step and is **not**
    the weights (hoisting those moved it **1%**); and a custom `autograd.Function` **forfeits nearly
    all of `torch.compile`'s 1.19×**, so FP8 must beat that just to break even. Independent of
    findings 16–17's stability argument, and it arrives first (`fp8`).

21. **The L2 cliff does not surface in a training step, and main-150M is not forced to micro-8.**
    Sweeping micro-batch across the 72 MiB boundary (~21 → 172 MB working set), examples/s and MFU
    rise **monotonically** — 118.4/129.3/136.9/140.0 and 0.467/0.520/0.537/0.562 **[m]**. Occupancy
    dominates L2 residency at every point, so **micro-batch is purely a VRAM knob** and GAP-M5-006
    may keep choosing it on that axis; finding 3's 4.09× is real for a copy kernel and does not
    transfer. Separately, main-150M at **micro-16** with the adopted stack runs 311.4 ms at 23.10 GB
    / MFU 0.634 — **+6.1%** over micro-8 and §8.1's accumulation halves to 4× — the micro-8 finding
    was measured on the *uncompiled* path. Caveat: 23.10 of 25.281 GB is **91.4%**, so the +10% pin
    rule would exceed the card (`memory`).

22. **The largest unclaimed win is packing, at a measured 1.866×, and it changes no computed value.**
    `enc_proj` is 60.3% of forward FLOPs and the mean rendered premise is 34.483 tokens in an
    80-token slot, so **~35% of every training FLOP is spent on `<pad>`**. Running the
    packed-equivalent shape (`mem_len` 2,368 against 5,248) gives **123.23 ms against 229.95** —
    **2.78× over the shipped path** when stacked on the adopted one. **And the sparsity is only
    collectable by packing:** re-drawing premise lengths from S8b's committed coverage curve (41%
    slot fill, against `synthetic_batch`'s 75%) changes FlexAttention's advantage by 0.3% and the
    dense path by 0.03% — flex's win is kernel quality, not sparsity, because with ~33 real tokens
    per 80-position slot almost no 128-wide block is *entirely* empty. Its one risk is G-9
    (`packing`).

16. **FP8's stabilisation recipe is Hopper-only, and its failure mode cannot be smoke-tested.**
    Three independent blockers on this card: sm89 supports **tensorwise scaling only** (torchao's
    rowwise kernel is CUTLASS and *"not currently supported on any GPU besides H100"*), so the
    fine-grained tile/block scaling behind DeepSeek-V3's *"below 0.25%"* loss error is unavailable;
    the tensor core accumulates FP8 at **~14 bits** (*"only maintains their highest 13 fraction
    bits"*, up to **2% relative error at K=4096**) and the published fix promotes to FP32 via
    **`wgmma`**, which Ada lacks; and single-GPU training can only use **GEMM-level** FP8, the level
    FP8-LM calls *"very limited"* end-to-end. **Above all: FP8 divergence appears after ~200B
    tokens**, so `[S16]`'s 20-epoch smoke run returns a null result by construction — SCMD's own run
    is **108.6 B** tokens, **0.54×** the observed onset. This also corrects `precision`: fp32
    *compute type* is not a fp32 *accumulator* (`fp8`).

17. **SCMD's plain-GELU FFN is an asset it did not know it had — and bf16 is not a safe baseline.**
    The best-documented late-emerging FP8 instability is *"outlier amplification by the SwiGLU
    activation function … linked to a SwiGLU weight alignment process"*, and
    `scmd/model/layers.py:190` is `f2(F.gelu(f1(x)))` — **ungated, so the mechanism has nothing to
    align.** Tier G (`shazeer2020glu`, `warner2024modernbert`) pushes toward GeGLU; adopting it
    would import the FP8 risk, and the two decisions belong in one commit. Separately and more
    urgently: **18 of 188 BF16 nanoGPT runs diverged** on seed alone (0 of 70 in TF32), which is a
    live risk to **R4's one-run-per-arm design** and is not a GPU question (`fp8` §6–7).

14. **The expensive mask is the CROSS-attention one, and FlexAttention takes 89% of it — this KB
    said the opposite and was wrong.** Removing the encoder self-attention mask is worth **nothing**
    (0.964×, i.e. slightly slower); removing the *cross-attention* mask is worth **1.294×**. A
    FlexAttention `BlockMask` recovers **1.252×** of that ceiling, and **`BLOCK_SIZE` 128 and 64 are
    indistinguishable** (0.41% apart). The block-alignment arithmetic this note previously carried —
    "`Lp = 80` does not divide 128, so a `BlockMask` recovers 16.01× of 64.65×" — was about the
    *encoder block-diagonal* mask, which the `(B·K, Lp)` reshape had already deleted. The reshape and
    FlexAttention are not competitors; they address different masks and the model wants both
    (`attention`).

15. **The adopted stack is 1.49× pilot / 1.36× main, measured at both tiers, and every throughput
    pin is now stale.** `compile` survives at main-150M's micro-8 at **1.151×** (G-4 answered), and
    with flex the main tier reaches **164.34 ms · MFU 0.602** from 222.70 · 0.444 — **6.19 → 4.59
    days**. `compile` also returns **1.66 GB** of peak VRAM. Separately, across 24 rows at four
    widths, **MFU rises monotonically with `d` — 0.492 / 0.558 / 0.592 / 0.632 at 384/512/640/768 —
    while the spread across `Lp` 48→128 narrows to 0.010**, so `Lp` costs tokens and not efficiency,
    and the throughput case for reopening `[S8b]` has collapsed (`shapes`, `optimizations`).

13. **`[S16].epochs_per_day = 42.0` may be pinned against a configuration the run does not have.**
    It is marked `[d] from S9's 341.593 ms [m]`, and that step time was taken with
    `synthetic_batch` — `torch.randint` built directly on device (`scmd/model/cli.py:107`) — while
    `run.py` assembles batches **synchronously** at a measured **487.3 ex/s** single-process
    (GAP-M5-011, stated outright in `daemon.py:648`). At 2.05 ms/example against 10.68 ms/example of
    compute, assembly is **16.1% of the real pilot step**: **35.2 epochs/day against the band's
    floor of 35.7** (42.0 ± 15%). Main-150M is safe at 6.9% (27.73 ms/example), inside `[S18]`'s
    ±10%. **The fix is also the speedup** — the 6-worker path already measures 1230.1 ex/s and its
    seam (`loader_worker_init`) is already written and documented as having no consumer
    (`optimizations`).

10. **The 164.7 TFLOPS ceiling is a market segmentation, and FP8 is a measured 2.01× past it.**
    GeForce runs FP32-accumulate tensor ops at half rate, so bf16's 164.73 is exactly half the
    card's 330.3 dense rate — and it is **99.7% of vendor spec**, so nothing is being lost to
    software. Measured on node1: FP8 e4m3 via `torch._scaled_mm` **329.09 TFLOPS** = **2.013×** bf16,
    *while keeping fp32 accumulate* (NVIDIA mandates `CUBLAS_COMPUTE_32F` for FP8, so it is already
    paying the same halving). `use_fast_accum=True` is **10% slower**, against its name. The
    published Ada FP8 claims disagree with each other — "1.45× vs FP16" versus "comparable to BF16"
    — and the card settles it at 2.01×. **Not for the R4 pair** — a matched comparison must not carry
    an unmeasured numerics change on one arm — but it is the largest lever on the board
    (`precision`).

11. **Every SCMD dimension satisfies the published hardware-shape rules except `Lp = 80`.** `d`
    (512/768), FFN (2,048/3,072), both vocabularies, `Ly` 384, `Lt` 128, `K·Lp` 5,120 — all
    divisible by 64 *and* 128 — and head dim is **exactly 64** on both tiers, the value the
    co-design literature says there is "no further benefit to going beyond". `Lp = 80` is 1.25 × 64
    and is the lone violation, which is also the dimension the measurements flag. **And the cost is
    narrower than first written**: `Lp` is a *sequence* length, not a GEMM reduction dim — the
    projections tile to exact 128-SM waves — so the 1.69× is an upper bound, and the real cost is
    the slot-attention kernel tiling 80 into 64-wide tiles at 62.5% useful (`shapes`).

12. **Ada has `cp.async` and `mma`; it has neither TMA nor `wgmma`** — so FlashAttention-3 does not
    run on this card, FA2 is the ceiling, and every `sm_90` CUTLASS/Triton recipe is off-target
    rather than merely unoptimised. Two Ada specifics worth taking: NVIDIA says to **compile
    explicitly for `sm_89`** (2× FP32 ops/cycle/SM over 8.0, lost through `sm_80` PTX JIT), and
    **49.5 MiB of the 72 MiB L2 (68.75%) can be reserved** for persisting accesses — measured — which
    given the 4.09× L2 cliff is the one API that could move a bandwidth-bound kernel a lot, though
    nothing in SCMD's shipped step is small enough to use it (`kernels`).

---

1. **The card sustains 95.1% of its burst rate, and R4's calendar survives.** Over 420 s on an idle
   card, bf16 GEMM throughput settles from a burst median of **160.68 TFLOPS** to a sustained
   **152.74** — `sustained/burst = 0.9506` — monotonically, complete by ~120 s, then flat at 80 °C
   and 398 W against a 450 W board limit it never reaches. The 4.9% haircut is **inside**
   `[S18].epochs_per_day`'s ±10% band, so nothing needs re-pinning; the pessimistic calendar is
   pilot 2.38 → 2.50 days and main 6.19 → 6.51. **The SM clock stays pinned at 2,520 MHz through
   the whole decline**, so a clock reading is not a proxy for a throughput reading (`sustained`).

2. **A benchmark sharing the card reads exactly like a thermal curve, and the power column is the
   tell.** The *first* attempt at finding 1 showed throughput **doubling** at t ≈ 60 s — 76.65 →
   152.21 TFLOPS — because a concurrent `arch_bench` sweep finished. In the slow window the card
   drew **427 W for 76 TFLOPS**; in the fast window **398 W for 152**; and in the clean run power
   and throughput fall *together* (419.7 → 398.5 W as 160.3 → 152.7). **Genuine throttling lowers
   both; more watts for less of your work means the watts are someone else's.** The
   `clocks_throttle_reasons` bitmask does *not* disambiguate it — `0x20` was set in 908 of 1,598
   samples across both windows. `gpu_probes.py` now refuses to start when another process holds the
   GPU (`sustained`).

3. **The L2 is 72 MiB, and it is this card's defining feature.** Achieved copy bandwidth is
   **3,758 GB/s** at a 64 MiB working set and **919 GB/s** at 128 MiB — a **4.09× cliff located
   exactly at the L2 size**, with the knee already visible at 72 (2,588 GB/s). Ada put **12×**
   consumer-Ampere's L2 on the die (GA102 shipped 6 MiB); a working set that fits is on a different
   machine from one that does not (`memory`).

4. **TF32 is exactly half of BF16, and FP16 buys nothing.** Measured at 8192²: bf16 **164.73**,
   fp16 **161.81** (0.982×), tf32 **86.25** (0.523×), fp32 **50.02**. So `allow_tf32` is not a lever
   for a model already in bf16, and fp16's narrower exponent range buys no speed to pay for its
   risk — the `tf32_high` variant's 345.88 → 343.95 ms in `arch_bench` batch1 is that 0.5% (`arithmetic`).

5. **`Lp = 80` sits off the tensor-core K-tile and costs 1.69×.** 80 is a multiple of 8, so it is
   "aligned" by the usual rule — but not of 128. A bf16 `(8192×K)@(K×8192)` GEMM runs at **71.17
   TFLOPS at K=80** against **120.21 at K=128**; the 127 → 128 step (83.30 → 120.21) shows the
   quantisation with nothing else changing. `[S8b]` chose `Lp = 80` by a pre-registered coverage
   rule and the rule was right; this is the bill, and it was never priced (`arithmetic`).

6. **The `(B·K, Lp)` reshape is worth 23.6× against a materialised mask** — **0.2003 ms** against
   **4.7575 ms** (re-taken 2026-08-04; the 2026-08-03 draw read 0.4347 / 10.2494 and was contended,
   finding 23), with the boolean mask alone costing **200 MiB** at batch 8. The ideal is 64×
   (one dense 5120² against 64 blocks of 80²), so the reshape realises 37% of it; the shortfall is
   finding 5 again, not the mask. This confirms `encoder.py`'s shipped shape and closes the Tier G
   note's "check this before model size" (`attention`).

7. **Ada consumer holds 1,536 threads per SM, not 2,048.** Every occupancy heuristic written against
   A100/H100 is **0.75×** wrong here, and full occupancy leaves only **42 registers per thread**
   against Ampere's 32 — the register file did not shrink with the thread count, so this card
   *prefers* fewer, fatter threads (`card`).

8. **Flash is the right SDPA backend at both decoder shapes, and it ties at the encoder's.**
   Re-taken 2026-08-04; finding 23 supersedes the 2026-08-03 draw. Decoder self-attention at
   `(32, 8, 384, 384, 64)`: flash **0.0666 ms**, mem-efficient **0.0811**, math **1.8547** — flash
   is **27.8×** math and **1.22×** mem-efficient. At the encoder's reshaped slot shape the two tie
   (0.7381 vs 0.7248 ms, mem-efficient a hair ahead), because `Lp = 80` is too small for the flash
   kernel's tiling to pay. **The claim that `math` cannot run two of the three shapes is REFUTED**
   — it runs all three; the two `null`s were memory pressure (`attention`).

9. **`torch.compile` is worth 1.22× on the pilot step and `max-autotune` adds 2% over `default`.**
   `arch_bench` batch1 on this card, same hour: baseline **345.88 ms** (MFU 0.371), compile
   **288.42** (0.445), `max-autotune` **282.85** (0.454), `cudagraphs` **287.75** (0.446). Against
   the 100-epoch pilot that is 2.38 days → **1.95 days**. The two `CEIL_nomask` rows in that sweep
   returned 0.00 ms and did not run (`sustained`).

Open questions are in [OPEN.md](OPEN.md).
