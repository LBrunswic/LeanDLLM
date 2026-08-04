# optimizations — the register: what is measured, what is owed, and what each one costs in stability

**Consumer:** anything proposing to make the run faster before R4. Every row here has to answer four
questions before it is worth a day of anyone's time, and *"how much faster"* is only the first.

## The one sentence

**Three of the four axes that matter are not speed** — whether a change alters the computed values,
whether it breaks P5's bitwise resume, and whether it can be applied to only one arm of R4 — and the
two largest speedups on the board sit at opposite ends of that: `torch.compile` is nearly free on all
three, FP8 is expensive on all three.

## 1. The four axes

| axis | the question | who already checks it |
|---|---|---|
| **N — numerics** | does it change the values the model computes? | `[S16]`'s `do_not_proceed_if`: loss decreasing by epoch 5 |
| **D — determinism** | does it break bitwise resume, or the epoch's data composition? | S11's resume test; `assemble.epoch37_pure`; `assemble.batch_golden_sha` |
| **A — arm symmetry** | can it be applied to the SCMD arm but not the matched AR arm? | R4 / `[S17]`; `xue2025anyorder`'s confound warning |
| **S — stability** | can it diverge over 100 epochs of repeated data? | `[S16]`: **R8 fires at sustained grad norm > 5× post-warm-up baseline** (`r8_sustained_ratio_max = 5.0`, `grad_norm_settled_by_step = 5000`) |

**The vehicle already exists and nothing needs inventing.** `[S16]` is a **20-epoch pilot smoke run,
SCMD and AR**, carrying an R8 detector, an R9 detector, `epochs_per_day` and `peak_vram_gb`. At
42 epochs/day that is **~11 hours**. Any change that touches N or S should be settled there — not by
a bespoke check, and not by going straight to the 100-epoch pilot.

**With exactly one exception, and it is O-4.** A short run is a valid test only when the failure it
looks for is *early*. FP8's characteristic divergence appears after ~200B tokens
([fp8](fp8.md) §5), so a green `[S16]` says nothing about it. **Check that a change's failure mode
is reachable inside the test before trusting the test.**

**And the baseline is not risk-free either.** `lee2024fp8` measured **18 of 188 BF16 nanoGPT runs
diverging** — ~10%, seed-dependent, against **0 of 70** in TF32. Two consequences, both about R4
rather than about any row below: a single divergence makes an arm's result meaningless, and **R4
plans one run per arm**. `picard2021seed`, `sellam2022multiberts` and `agarwal2021precipice` are
already in the library for exactly this. `[S16]`'s R8 detector is the right instrument; the open
question is how many seeds the kill gate needs, and it is **not a GPU question**.

## 2. The register

Gain figures are **[m]** where stated; `—` means not measured here.

| id | change | status | gain | N | D | A | S | settled by |
|---|---|---|---|---|---|---|---|---|
| **O-1** | `torch.compile` (default mode) | **measured both tiers** | **1.20×** pilot · **1.15×** main | ~ | ~ | ✓ | ~ | `[S16]` + re-run S11 resume |
| **O-14** | **FlexAttention `BlockMask` on cross-attn** | **measured both tiers** | **1.25×** pilot · stack **1.36×** main | ~ | ~ | ✓ | ~ | `[S16]` — adopt with O-1, not separately |
| **O-2** | async batch assembly (6-worker `DataLoader`) | **measured, unclaimed** | **1.19×** pilot | ✗ | **⚠** | ✓ | ✗ | `epoch37_pure`, `batch_golden_sha`, S11 |
| **O-3** | GPU-resident corpus (~94 MiB) | proposed | ≈ O-2 | ✗ | **⚠** | ✓ | ✗ | same as O-2 + re-derive `assemble.*` |
| **O-4** | **FP8 e4m3** (`torch._scaled_mm`) | measured on a GEMM | **2.01×** | **⚠⚠** | ⚠ | **⚠⚠** | **⚠⚠** | **the full 100-epoch run — `[S16]` cannot clear it** (§3) |
| **O-5** | fp16 accumulate | measured | 1.67× | **⚠⚠** | ✗ | ⚠ | **⚠⚠** | **refused, not scheduled** |
| **O-6** | `expandable_segments:True` | untested | — | ✗ | ✗ | ✓ | ✗ (*reduces* risk) | `[S16]`'s `peak_vram_gb` |
| **O-7** | `nvidia-smi -pm 1`, CPU governor | untested | <1% | ✗ | ✗ | ✓ | ✗ | nothing needed |
| **O-8** | checkpoints → NVMe instead of HDD RAID0 | untested | stall only | ✗ | ✗ | ✓ | ✗ (*reduces* risk) | wall-clock of one ckpt |
| **O-9** | thermal (`-gtt`, airflow) | measured bound | ≤ 4.9% | ✗ | ✗ | ✓ | ✗ | `E-thermal-sustain` |
| **O-10** | `max-autotune` over `compile` | measured | 1.02× | ~ | **⚠** | ✓ | ✗ | see §4 — **not recommended** |
| **O-11** | `cudagraphs`, TF32 | measured | 1.00×, 1.006× | ~ | ~ | ✓ | ✗ | nothing — no gain to claim |
| **O-12** | restore PCIe x16 | **rejected** | 0 | ✗ | ✗ | ✓ | ✗ | — data path uses 0.03% of x8 |
| **O-13** | `Lp` 80 → 128 | **gate-locked** | see §5 | ✗ | ✗ | **⚠⚠** | ✗ | `[S8b]` re-opening, not a tuning knob |

Legend — ✗ no exposure · ~ minor/​bounded · ⚠ needs a check · ⚠⚠ needs a decision.

## 3. FP8 — the row the caution was about, and it is worse on this card than on Hopper

The silicon is fine: **329.09 TFLOPS measured, 2.013× bf16, keeping fp32 accumulate**
([precision](precision.md) §2). Everything difficult about FP8 is above the silicon.

**What FP8 training requires** (NVIDIA Transformer Engine documentation, `sources.md` S-10):

- **Per-tensor scaling with an amax history.** Delayed scaling computes the scale from the *previous*
  iteration's statistics. The window is `amax_history_len`, default **1024**, and NVIDIA's own advice
  is to raise it to **2048–4096** if loss spikes during long-horizon training. **SCMD is
  long-horizon by construction** — 100 epochs of a repeated corpus is exactly the regime C2 rests on.
- **A cold-start hazard.** *"Outlier gradients in early steps can overflow the FP8 range, causing
  NaN loss before the amax history stabilizes."* Mitigation is to warm up in BF16 for ~100 steps or
  use current scaling. This lands directly on `grad_norm_settled_by_step = 5000`.
- **A format split.** E4M3 (4 exponent, 3 mantissa) for weights and activations; E5M2 for gradients,
  which need range over precision.
- **Divergence shows up early** — check the first 200 steps.

**And the Ada-specific problem is the framework, not the hardware.** Transformer Engine targets
Hopper and Blackwell. One source claims Ada *"lacks the dedicated FP8 Tensor Cores"* — **that is
false and this repo has the counter-measurement**: 329.09 TFLOPS is 2× bf16 and is not reachable
without FP8 tensor cores, and NVIDIA's own Ada Tuning Guide says the fourth-generation cores feature
*"the Hopper FP8 Transformer Engine"*. What is plausibly true in the same source is the operational
half — that `te.Linear` on Ada may **silently fall back to BF16** rather than error. Unverified here,
and it is the exact failure shape that wastes a week: no error, no speedup, and a numerics change
you then have to rule out.

So on this card FP8 means hand-rolling the scaling or relying on a path with thin Ada coverage —
**engineering risk on top of numerical risk**.

**Verdict: not before R4, and not in the R4 pair.** The kill gate compares two arms on verified
pass@1; putting an unmeasured numerics change on one arm is `xue2025anyorder`'s confound by
construction, and putting it on both means two novel training recipes instead of one. 6.19 days is
affordable. Revisit after R4, where 2× is worth a week.

**The deep pass ([fp8](fp8.md), 2026-08-03) hardened that verdict and added the reason it cannot be
smoke-tested.** Four things, each independently sufficient:

1. **Only GEMM-level FP8 is available to a single-GPU run** — the level FP8-LM's own authors call
   *"very limited"* end-to-end. Gradient/comm FP8 buys nothing without collectives; optimizer-state
   FP8 buys VRAM that is not scarce.
2. **sm89 supports tensorwise scaling only.** torchao's rowwise/axiswise kernel is CUTLASS and
   *"not currently supported on any GPU besides H100"*. The fine-grained tile/block scaling that
   carries DeepSeek-V3's *"below 0.25%"* loss error is **structurally unavailable here**.
3. **The tensor core accumulates FP8 at ~14 bits**, not FP32 — and the published fix promotes to
   FP32 via **`wgmma`**, which Ada does not have ([kernels](kernels.md) §2).
4. **The failure mode is late.** FP8 divergence was observed *after 200B tokens*. **`[S16]`'s
   20-epoch smoke run therefore cannot clear FP8** — a pass there is a null result, not evidence.
   SCMD's own run is **108.6 B tokens** on the total-token basis, **0.54×** the observed onset.

**Row O-4's `S` rating is confirmed ⚠⚠ and its "settled by" column should read *"the full 100-epoch
run — there is no cheaper test"*.** That is a different statement from every other row in this
register, all of which `[S16]` can settle in one smoke run.

## 4. `max-autotune` is a determinism hazard and buys 2%

O-10 is the row most likely to be taken by reflex, and it is the one with a hidden cost.
`max-autotune` selects kernels **by benchmarking them at compile time**. Benchmark-selected kernels
depend on machine timing — so a cold Inductor cache after a restart can select *differently*, which
is a bitwise-resume hazard against a guarantee P5 already committed to and S11/S12 already
demonstrated (bitwise resume across a process, MFU 0.366032 from a real step).

**Take `compile` default (1.20×) and leave `max-autotune` (1.02× on top) alone** until someone has
shown resume is bitwise under it. That is not a large sacrifice: 2%.

`cudagraphs` adds nothing over `compile` at this step size, and TF32 adds 0.6% to a model that is
already bf16. Neither is worth a row in a plan.

## 4b. The adopted stack, measured at both tiers (2026-08-03)

O-1 and O-14 compose and were measured together on the shipped geometries **[m]**:

| | pilot (micro-32) | main-150M (micro-8) |
|---|---|---|
| baseline | 342.27 ms · MFU 0.374 | 222.70 ms · MFU 0.444 |
| `+ compile` | 287.95 · 0.445 | 193.52 · 0.511 |
| `+ compile + flex` | **229.09 · 0.559** | **164.34 · 0.602** |
| total | **1.494×** | **1.355×** |

**`torch.compile` also saves 1.66 GB of peak VRAM** at the pilot tier (21.95 → 20.29 GB) — which
matters against `peak_vram_gb_max = 24.141` and the 87%-full 6-day run.

**Adopt the two together, not separately.** FlexAttention is reached through Inductor; the flex rows
are all compiled, and there is no measurement of flex without compile. Treating them as one change
also means one `[S16]` validation instead of two.

Their N/D/S exposure is the same as O-1's alone: fusion changes reduction order, so neither is
bitwise-equal to eager, and both need S11's resume test re-run. Neither changes the data, the
sampling, or the optimiser.

## 5. `Lp` is not a tuning knob and the throughput case for moving it has collapsed

`[S8b]` chose `Lp = 80` by a **pre-registered rule** — the smallest `lp_ladder` rung clearing
`premise_under_lp_frac_min = 0.90`, which 64 missed at 0.8994. Moving it now changes `corpus_id`,
invalidates every committed measurement taken against `9831f3a0501bc66a`, and — if changed between
arms — destroys R4's comparability outright. That is the **⚠⚠** in column A.

**And the evidence that motivated it has collapsed.** The GEMM probe's 1.69× is a *skinny-K
reduction* bound, and `Lp` in SCMD is a **sequence** length ([shapes](shapes.md) §3). Across
**24 rows** spanning `lp48`–`lp128` at four widths, MFU is flat within each width, and the spread
*narrows* as the model widens **[m]**:

| `d` | MFU across `Lp` 48 → 128 | spread |
|---|---|---|
| 384 | 0.472 … 0.511 | 0.039 |
| 512 | 0.546 … 0.566 | 0.020 |
| 640 | 0.587 … 0.598 | **0.010** |
| 768 | 0.628 … 0.638 | **0.010** |

**Whatever `Lp` costs, it is not MFU** — and at the widths anyone would actually ship it is worth one
point. `Lp` buys premise coverage and costs *tokens*, i.e. wall-clock proportional to sequence
length; it does not cost efficiency. Treat it as a data decision, which is what `[S8b]` already
made it.

## 6. What is owed, in the order it should be paid

1. ~~**O-1 + O-14 together**~~ — **PAID 2026-08-04. Both are in `scmd/model/` and both are ON in
   `configs/{pilot40m,main150m}.toml`**, which `ar40m.toml` inherits, and both are in
   `MATCHED_FIELDS`. Default `compile` mode, not `max-autotune` (§4) — and `COMPILE_MODES` excludes
   it in code, so 2% cannot be bought by a typo.

   **The port was re-measured rather than assumed, and that mattered.** §4b's figures came from
   `arch_bench.py` MONKEYPATCHING `MultiHeadAttention.forward`; the shipped code builds its
   `BlockMask` inside `encode()`'s compiled graph instead of outside it, which is a different graph.
   Timed through `scmd.model.cli throughput` — the pass `[S9]` actually pins from — at each tier's
   own micro-batch **[m]**:

   | | pilot (micro-32) | main-150M (micro-8) |
   |---|---|---|
   | committed pin | 341.906 ms · 21.946 GB | 221.956 ms · 13.512 GB |
   | **adopted, as shipped** | **225.533 ms · 20.289 GB** | **161.995 ms · 12.609 GB** |
   | speedup | **1.516×** | **1.370×** |

   It slightly BEAT the monkeypatch (225.5 against 229.1; 162.0 against 164.3), and peak VRAM came
   back on both tiers. **R4's pilot pair 4.77 → 3.15 days; main-150M 6.19 → 4.52.**

   Two things the landing taught, both recorded in `[S9.thresholds]`:
   - **It landed INERT first, and that is what made its own number readable.** With both flags off
     the same pass returned `pilot_step_ms` **341.906** against a pin of 341.916 — three parts in a
     hundred thousand — proving the port changed nothing before any flag turned it on. A single
     commit doing both would have had nothing to compare against.
   - **`throughput()` could not see the switch, and then saw the wrong batch.** It takes a MODEL and
     never read `[perf]`, so `make s9-measure` timed the unoptimised path whatever any config said —
     a speedup the measurement pass cannot express can never be pinned. And once `compile` returned
     1.66 GB, its free ladder reached micro-16 at the main tier, where the config ships 8 and `[S18]`
     derives from 8. Both are now explicit (`--compile-model`, `--flex-cross-attention`,
     `--batches`, and a per-tier default).
2. **O-2 or O-3, and the reason is a gate, not a speedup.** `[S16].epochs_per_day = 42.0` is marked
   `[d] from S9's 341.593 ms [m]`, and that step time was taken with `synthetic_batch`
   (`torch.randint` on device) while `run.py` assembles **synchronously** at 487.3 ex/s
   (GAP-M5-011, stated in `daemon.py:648`). **The pin measures a configuration the run does not
   have** — and adopting O-1+O-14 makes the discrepancy *worse*, not better: the faster compute gets,
   the larger a fixed 2.05 ms/example of synchronous assembly looms. At the adopted pilot step
   (229.09 ms / 32 = 7.16 ms/example) assembly would be **22.3%** of the step rather than 16.1%.
3. **O-6, O-7, O-8** — free, no numerics, and O-6/O-8 *reduce* the 6-day failure surface.
4. **O-9** if thermals are still interesting after that. They are worth ≤4.9%.
5. **O-4 after R4.** Not before, not in the pair.

**Nothing in 1–4 changes what the model computes except O-1/O-14, and they are checkable in one
`[S16]` smoke run.**

~~**Every throughput pin in `gates.toml` is now stale in the same direction.**~~ **RE-PINNED
2026-08-04**, in the same commit that flipped the defaults, as the rule required. `[S9]`'s four
throughput/VRAM rows moved to the adopted stack, and `[S16]`/`[S18]`'s `epochs_per_day` were
**re-derived arithmetically, never re-measured** — they are `[d]` from ms/step, and re-measuring a
derived quantity is how the two drift apart:

| | was | now | band it would have violated |
|---|---|---|---|
| `[S16].epochs_per_day` | 42.0 | **63.57** | [35.7, 48.3] — +51.4% |
| `[S18].epochs_per_day` | 16.2 | **22.13** | [14.6, 17.8] — +36.6%, at the tighter ±10% |

**Left alone, both would have gone RED because the model got faster** — which is the concrete reason
`impl_default_off_until_measured` makes the flip and the re-derivation one commit. `schemas.MEASURED`
now carries a third set of the same four quantities (`*_adopted` beside `*_p4` beside the `Lp = 32`
originals) and **edits none of them**; the `dev` column on `SCOREBOARD.md` went 4 → 7 accordingly,
which is the disclosure mechanism working rather than a number to chase.

It did NOT wait for the assembly decision, and the note above was wrong to couple them. O-2 changes
what a *run* costs per example, not what a *step* costs, so it moves `run.epochs_per_day` at `[S16]`
and not `model.*_step_ms` at `[S9]`. Coupling them would have held a measured 1.5× hostage to an
unbuilt loader. **O-2 is now the top of this list.**
