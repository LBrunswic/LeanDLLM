# sustained — the card holds 95%, and the contention artifact that looks exactly like throttling

**Consumer:** **R4's calendar** — pilot 2.38 days, main 6.19 days; `[S16].epochs_per_day = 42.0 ± 15%`
and `[S18] = 16.2 ± 10%`, both re-pinned at P4 against a *burst* measurement; and every future
`arch_bench` row, because the trap in §3 invalidates a benchmark silently.

## The one sentence

**A 4090 under continuous bf16 GEMM load settles at 95.1% of its burst rate within two minutes and
then holds flat** — so the burst-measured calendar is optimistic by **4.9%**, comfortably inside
`[S18]`'s ±10% band, and R4's 6.19 days does **not** need re-pinning for thermals.

> **A TRAINING STEP DOES NOT DECAY. Measured 2026-08-04, and it changes this note's headline.**
> `arch_bench --sustain-min 30`, the adopted stack (compile + flex128), pilot micro-32, node1
> verified idle on every one of ~155 windows of 50 steps (`contended: False` throughout) **[m]**:
>
> ```
> first 231.785 ms   last 230.579 ms   drift 0.9948   sustained/burst 1.0052
> best  229.362      worst 233.029     (1.6% total spread over 30 minutes)
> steady state: 77-80 C, SM 2595-2670 MHz, 407-425 W against a 450 W limit
> ```
>
> **The last window is 0.5% FASTER than the first.** So the 4.9% below is a bound on a *GEMM*, and
> R4's calendar needs **no** sustained haircut: pilot 1.60 days and main 4.61 (4.34 at micro-16)
> stand as measured. [OPEN](../OPEN.md) G-1 predicted this direction — a back-to-back 8192² GEMM is a
> harder duty cycle than a training step — and the measurement says the bound is not merely loose,
> it is never approached.
>
> **The mechanism is not power.** The training step draws MORE power than the decaying GEMM did
> (416 W here against 398 W there) and still holds its clock. Watts and throughput are only coupled
> when the work is uniform; a training step interleaves memory-bound phases a dense GEMM does not.
> This is §3's lesson from the other side.
>
> What remains unmeasured is anything past 30 minutes — a 4.6-day run also exercises case
> temperature, VRM heat-soak and driver clock policy that half an hour cannot reach. **§5 is the
> first observation from that regime and it is not a throughput fact: at 32.58 h the card fell off
> the bus.**

## 1. The measurement

`E-thermal-sustain`, 420 s, 2,575 samples, node1, GPU verified idle at start **and** end
(`foreign_compute_apps` empty both times, `contention_suspected` false) **[m]**:

| window | TFLOPS | SM clock | temp | power |
|---|---|---|---|---|
| 0–10 s | **160.3** | 2,535 MHz | 78 °C | **419.7 W** |
| 10–30 s | 157.0 | 2,520 MHz | 80 °C | 414.1 W |
| 30–60 s | 154.9 | 2,520 MHz | 80 °C | 407.2 W |
| 60–120 s | 153.6 | 2,520 MHz | 80 °C | 403.7 W |
| 120–240 s | 152.7 | 2,520 MHz | 80 °C | 399.9 W |
| 240–360 s | 152.8 | 2,520 MHz | 80 °C | 398.7 W |
| 360–420 s | **152.7** | 2,490 MHz | 80 °C | **398.5 W** |

| | |
|---|---|
| burst (median, first 10 s) | **160.68 TFLOPS** |
| sustained (median, last 60 s) | **152.74 TFLOPS** |
| **sustained / burst** | **0.9506** |
| power, burst → sustained | 419.88 → **398.51 W** |
| median over the whole run | 153.3 · p05 **148.1** |

**The decay is small, monotone, and complete by ~120 s.** After that the card is flat for the
remaining five minutes — 152.7 / 152.8 / 152.7 — at 80 °C against a 450 W board limit it never
reaches. This is a mild, well-behaved power-limited equilibrium, not a thermal cliff.

Note what does **not** move: the SM clock is essentially pinned at **2,520 MHz** throughout. The
throughput decline is not visible in `clocks.sm` at this resolution, so **a clock reading is not a
proxy for a throughput reading** — measure the work, not the frequency.

## 2. What this means for R4

- **The 4.9% haircut is inside the pre-registered band.** `[S18].epochs_per_day = 16.2 ± 10%`
  tolerates it; `[S16] = 42.0 ± 15%` tolerates it twice over. **Nothing needs re-pinning.**
- **If you want the pessimistic calendar anyway**: pilot 2.38 → 2.50 days, main 6.19 → 6.51 days.
- **This bounds rather than measures the training case.** A back-to-back 8192² GEMM is a *harder*
  duty cycle than a training step, which has optimiser work, data loading and kernel launch gaps.
  4.9% is therefore an upper bound on the decay a real run sees. The direct measurement — 30 minutes
  of the pilot config, first 50 steps against the last 50 — is still worth taking and is
  [OPEN.md](../OPEN.md) G-1.
- **The three "peak" figures are all burst figures.** §2.1's pinned **161.4**, this KB's
  **164.73** and `arch_bench`'s **164.07** are draws from the first seconds of load, spread 2%. An
  MFU quoted against any of them is ~5% flattered relative to a sustained denominator. Say which
  denominator a given MFU used.

## 3. The trap: contention reads exactly like throttling

**The first attempt at this measurement was contaminated**, and it is recorded here because the
artifact is more transferable than the number. Taken 16:46–16:51Z while a concurrent
`arch_bench --batch batch1` sweep was writing rows (last write 16:47:53Z), it produced:

| window | TFLOPS | power |
|---|---|---|
| 0–10 s | **76.65** | 404.7 W |
| 30–60 s | 75.83 | **427.3 W** |
| 60–120 s | **147.90** | 397.6 W |
| 240–300 s | 152.21 | 398.4 W |

Throughput **doubles** at t ≈ 60 s, when the other sweep's variant finished and gave the card back.
Read as a thermal curve it is nonsense; read carelessly it is "the GPU needs a minute to warm up",
which is a plausible-sounding fiction that would have gone into this note.

**The signature is the power column.** Contaminated: **427 W for 76 TFLOPS**. Clean: **398 W for
152 TFLOPS**. Compare with §1, where power and throughput fall *together* (419.7 W → 398.5 W as
160.3 → 152.7). So:

> **Genuine throttling lowers power and throughput together. More watts for less of your work means
> the watts are going to someone else's work.**

The `clocks_throttle_reasons` bitmask does **not** disambiguate it — `0x20` was set in 908 of 1,598
samples across *both* windows of the contaminated run. A throttle bit says a clock was capped; it
never says whose kernels ran.

`gpu_probes.py` now refuses to start when another process holds the GPU (`foreign_compute_apps()`,
override with `--allow-shared`), records that list on every reply, and flags `contention_suspected`
when throughput rises while power does not fall.

## 4. `torch.compile` is the largest uncontested win on the board

Same card, same hour, pilot tier, micro-batch 32, two independent `batch1` runs **[m]**:

| variant | run 1 | run 2 | MFU (run 1) |
|---|---|---|---|
| baseline | 345.88 | 342.27 | 0.371 |
| `tf32_high` | 343.95 | 342.85 | 0.373 |
| `compile` | 288.42 | 287.95 | 0.445 |
| **`compile_maxauto`** | **282.85** | **283.26** | **0.454** |
| `compile_graphs` | 287.75 | 288.12 | 0.446 |

Reproducible to **~1%** across runs. `compile` alone is **1.20×**; `max-autotune` adds another 2% for
a much longer warmup **and a bitwise-resume hazard** ([optimizations](optimizations.md) §4);
`cudagraphs` adds nothing over `compile` at this step size.

**G-4 is now answered and the number held.** At main-150M / micro-8: baseline **222.70 ms** →
`compile` **193.52** = **1.151×**, and with FlexAttention **164.34 ms · MFU 0.602 = 1.355×**
([attention](attention.md) §4). Calendar: **main 6.19 → 4.59 days**, pilot 2.38 → 1.59 days at the
full stack. `compile` also returns **1.66 GB** of peak VRAM at the pilot tier (21.95 → 20.29).

## 5. Past 30 minutes the failure mode is not throughput — and it may not even be the GPU

**Measured 2026-08-07, n = 1, and the whole point of the row is that the throughput series could not
see it coming.** S17's pilot arm had been training continuously for **32.58 h** (`wall_s`
117,295.93 at step 254,745 of 263,800, epoch 96 of 100) when the card stopped answering the driver
**[m]** node1, `journalctl -b -1`:

```
Aug 07 06:58:30 node1 kernel: NVRM: Xid (PCI:0000:01:00): 79, GPU has fallen off the bus.
Aug 07 06:58:30 node1 kernel: NVRM: Xid (PCI:0000:01:00): 154, GPU recovery action
                              changed from 0x0 (None) to 0x2 (OS Reboot)
```

`scmd.train.loop` recorded its own death correctly — `AcceleratorError: CUDA error: unspecified
launch failure`, then `status: "failed"` — which is the right behaviour and also the *only* thing
the software layer can do. Xid 154 says `OS Reboot`: the driver itself declares that no in-process
recovery exists.

**Nothing in the metrics stream is a precursor.** Over the last 3,967 step rows before the fault:

| | |
|---|---|
| `step_ms` | mean **458.68**, max **491.32** (no trend) |
| `vram_peak_gb` | **10.843**, flat to three decimals |
| `loss` / `grad_norm_preclip` | 0.110–0.125 / 0.49–0.63, both in band |
| `mfu` | 0.559–0.569 |
| temperature at last reading | **77 °C** against a throttle near 83–88 |

So **§1's monotone-decay-then-flat picture is still the whole of what a throughput series can tell
you, and it is not a health signal.** A card that is 100% nominal on every column this KB measures
can be 20 ms from falling off the bus. Do not read a flat `arch_bench` sustain curve as evidence
that a multi-day run will complete.

**The card measures undamaged.** After the reboot, 63 s of back-to-back 8192² bf16 GEMM returned
**159.5 TFLOPS** against §1's 160.3 burst / 152.7 sustained, at 396 W · 2,685 MHz · 63 °C; no
remapped-row failure, no retired pages (consumer part — ECC is `N/A`, so there is no correctable-error
counter to consult, which is itself worth knowing before proposing ECC as a diagnostic here). The run
resumed from step 253,248 at **MFU 0.5697**, indistinguishable from the pre-fault 0.5694.

**THE FAULT IS PROBABLY NOT THE GPU, AND THIS IS THE PART THAT MATTERS FOR PLANNING.** Diagnosed in a
parallel session on the same day; recorded here because a reader who stops at the Xid will draw the
wrong boundary around the problem:

- **The reboot then FAILED.** The board (ROG MAXIMUS Z790 DARK HERO) posted Q-Code **52** — AMI Aptio
  5.x *"Memory initialization error. Invalid memory size or memory modules do not match."* It cleared
  only after cutting the PSU switch. A warm reboot never drops the rails, so needing an **AC cut**
  points at the power path or at DRAM/IMC training state. This KB's own journal corroborates the
  timing without needing the Q-Code: boot −1 ends **10:46:16** and boot 0 begins **10:49:00**, a
  **2 m 44 s** gap where a clean warm reboot is 30–60 s.
- **It is the second memory-detection failure in five days** (2026-08-03 was a DIMM going missing,
  "fixed" by a reseat). Two of those plus a GPU leaving the bus is a *system* story, not three
  coincidences — and it is what retires "the 08-03 death was tinkering" as a general account.
- **Everything is at stock, which is the worrying part rather than a reassurance.** BIOS 2107,
  microcode **0x133**, RAPL 253/253/380 W (Intel defaults, not ASUS-unlimited), 2× 48 GB Micron
  dual-rank at **5600 MT/s @ 1.1 V — its JEDEC rating, not an XMP overclock**. There is no
  misconfiguration to blame.
- **Ranked causes.** (1) **PSU** — one story covers the GPU dropping off the bus under load, the
  memory-init failure and the AC-cut requirement. (2) **i9-14900K Vmin-shift degradation** — the
  exact affected part; POST memory-training failure is a documented late symptom, and the CPU hosts
  the PEG root port (`0000:00:01.0`) the 4090 hangs off, so it explains the Xid too. Microcode 0x133
  prevents further degradation but **does not reverse** damage already done. (3) DIMM/slot contact —
  fits 08-03, does not explain the Xid alone.
- **The memory is non-ECC** (`EDAC ie31200: No ECC support`), so a marginal period corrupts
  **silently**. That is why "the card benchmarks fine" is not sufficient evidence to commit a
  multi-day arm: the failure this box has shown twice is in the part that has no error counter.

State on the current boot, checked independently: both DIMMs present (93 GB, 5600 MT/s, dual-rank,
correct A2/B2 slots), **0** machine-check events, no EDAC lines.

**One state difference across the reboot, and it is NOT the cause.** The board power limit was
**600 W** before the fault and is **450 W** (the default) after; it had been raised by hand and no
unit or script restores it. The card was drawing **402 W** — *below even the 450 W default* — so the
raised cap was never exercised and cannot be the proximate mechanism. Recorded because a later
reading of "the card ran at a 600 W limit" would otherwise look like an explanation.

**What follows for R4, and what does not.**

- **Does not follow: a failure rate.** One fault in one 4.3-day uptime is n = 1. This row is an
  existence proof that the multi-day regime has a failure mode, not an MTBF.
- **Does not follow: a calendar haircut.** G-1 stands — the step does not decay, and 32.58 h of it
  at flat `step_ms` is now the longest evidence for that, not against it.
- **Does follow: the checkpoint cadence is the only thing that bounded the loss.** Checkpoints every
  2,638 steps (~20 min) meant the fault cost **1,497 steps = 11.4 minutes**, out of 32.58 h. That
  ratio is the design working, and it is the argument for keeping the cadence when a later change
  proposes widening it to save disk.
- **Does follow: an in-process supervisor cannot cover this.** `scmd/train/daemon.py`'s intruder
  handling is about *sharing* the card; Xid 154 is about *losing* it, and the recovery has to survive
  a reboot. On the day this was measured node1 sat idle with a dead GPU for **3 h 48 m**, then idle
  again after the reboot until a human looked. Against a 1.57-day arm that is the exposure, and it is
  a systemd-unit-shaped hole rather than a Python-shaped one — [OPEN](../OPEN.md) G-11.
- **Does follow: the matched-AR arm should not be committed until the box is diagnosed.** R4's pair
  needs **75.6 h** from a machine that failed at 33, on non-ECC memory that has now failed detection
  twice. An automatic restart makes this *worse* rather than better until the cause is known — it
  would relaunch into a marginal box and the corruption would be silent. Cheapest discriminators, in
  order: overnight **Memtest86+**; drop DRAM a notch to **5200/4800** (2× dual-rank 48 GB is the
  demanding end for an RPL IMC, which is where a degraded one fails first); reseat or replace the
  **12VHPWR and PSU cabling**, then the PSU itself. **Resuming the 1.4 h that remains of the SCMD arm
  is a different risk from committing 1.5 days to the AR arm, and only the second one needs the
  diagnosis first.**
