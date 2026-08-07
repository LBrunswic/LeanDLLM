# GPU knowledge base — open questions

What this pass could not settle. Listed so the gap is visible rather than implied, in the order a
stage is likely to hit it.

## G-1. Does a *training step* decay like a GEMM does? — **ANSWERED 2026-08-04: no, drift 0.9948**

> **ANSWERED — a training step does NOT decay — 2026-08-03/04, node1, `arch_bench`.**
> 30 minutes of the adopted stack in 50-step windows, card idle throughout: **drift 0.9948,
> sustained/burst 1.0052**, best 229.362 / worst 233.029 ms (1.6% spread), flat at 78 °C and
> ~416 W **[m]**. The last window is 0.5% *faster* than the first. This question's own reasoning was
> right — the GEMM is the harder duty cycle — and 4.9% is not merely an upper bound, it is never
> approached. **R4's calendar needs no sustained haircut.** The remaining caveat is unchanged:
> nothing past 30 minutes is measured.

**The microbenchmark half is settled**: 420 s on an idle card gives `sustained/burst = 0.9506`
([sustained](notes/sustained.md) §1), inside `[S18]`'s ±10%, so **R4's calendar does not need
re-pinning**.

**The half that remains** is that a back-to-back 8192² GEMM is a *harder* duty cycle than a training
step — optimiser work, data loading and launch gaps all lower the average power draw. 4.9% is
therefore an **upper bound** on what a real run loses, not an estimate of it.

**How to settle it:** run the pilot config for 30 minutes on an idle card, logging ms/step, and
compare the first 50 steps to the last 50. Cheap, and it measures the thing R4 actually depends on.

**Also unmeasured: anything past 7 minutes.** The curve is flat from 120 s to 420 s at 80 °C, which
is good evidence it has reached equilibrium — but a 6.19-day run also exercises case temperature,
VRM heat-soak and driver-level clock policy that seven minutes cannot reach.

## G-2. Is `Lp = 96` worth two points of premise coverage? — **PRICED 2026-08-03: 0.364 days/pp**

> **ANSWERED — and it is 0.364 days per coverage point — 2026-08-03/04, node1, `arch_bench`.**
> Measured on the real step, `d=512`, compile + flex128 **[m]**: `Lp = 96` runs 120.4 examples/s
> against `Lp = 80`'s 139.6, i.e. **+0.51 days on the pilot pair for +1.4 pp** citation-weighted
> coverage. The full ladder's marginal cost is steeply superlinear — 0.074 / 0.217 / 0.364 / 1.003
> days-per-pp across 48→64→80→96→128 — and the shipped 80 sits just past the knee. **This does not
> re-open `[S8b]`**; the rule was pre-registered and applied, and the note above is right that
> changing `Lp` after seeing a throughput number is WR-20's move. It is now priced, not re-decided.

[arithmetic](notes/arithmetic.md) §3 measures `Lp = 80` as a **1.69×** GEMM penalty against 128 and 1.17×
against 96, on a skinny-K microbenchmark that bounds the effect rather than pricing the model.
`[S8b]`'s coverage ladder gives 0.944 at 80, 0.964 at 96, 0.983 at 128.

**Not actionable as measured.** The microbenchmark is not a layer, and the encoder's slot attention
is small-shape-bound rather than K-bound ([attention](notes/attention.md) §1). Settling it needs an
`arch_bench` variant at `lp=96` against the shipped `lp=80` — a one-line addition to `BATCHES` —
which prices it on the real step instead of on a GEMM.

**And it is a `[S8b]` re-opening, not a free choice.** `Lp = 80` was taken by a pre-registered rule.
Changing it after seeing a throughput number is the move WR-20 refuses unless the rule is re-opened
explicitly and in a commit that says so.

## G-3. Where does the pilot's step go? — **largely answered 2026-08-03**

> **ANSWERED in part — MFU is 0.559/0.597, not 0.371 — 2026-08-03/04, node1, `arch_bench`.**
> The premise has moved: with `compile` + a FlexAttention cross-attention the pilot runs **MFU
> 0.559** and main **0.597** against the ~0.72 practical ceiling this question cites, so the
> "unaccounted third" is closer to a seventh **[m]**. A per-module profile was taken (advisory, off
> node1) and attributed 26.2% of the step to the memory-efficient attention against a ~13% FLOP
> share — the finding that led to [attention](notes/attention.md) §1. **A node1 profile of the
> ADOPTED stack is still owed**, and the bar "no decision about model shape until it is" is weaker
> than when written.

The mask ablation localised it: **the cross-attention mask was the missing third.** Removing the
encoder self-attention mask is worth **nothing** (0.964×); removing the cross-attention mask is
worth **1.294×** ([attention](notes/attention.md) §1). FlexAttention then recovers 88.9% of that
without changing what the model computes, taking main-tier MFU **0.444 → 0.602**.

**What remains open is the rest.** 0.602 against a ~0.72 practical ceiling still leaves ~16%
unaccounted, and no per-module profile exists — nothing separates decoder self-attention from the
FFNs from the optimiser. `torch.profiler` with `record_shapes=True` for ten steps is still the whole
job, and it is now a smaller prize than it was.

**Caveat on the ceiling rows.** Six of the sweep's 61 rows returned 0.00 ms and did not run, one
draw of the three mask variants came back mutually inconsistent (509.89 / 453.41 / 473.40, all
slower than baseline) and was re-run, and "both masks removed" is *non-additive* — 1.236× against a
1.294× single change. Ceiling rows bound a prize; they do not decompose a step.

## G-4. Does `torch.compile` survive at the main tier? — **ANSWERED 2026-08-03: yes, 1.151×**

> **ANSWERED — it does NOT survive at micro-8; the stack more than covers it — 2026-08-03/04, node1, `arch_bench`.**
> main-150M, micro-8 **[m]**: base 223.15 ms, `compile` 194.20 (**1.149×**, not the hoped 1.20×),
> compile + flex128 **165.17 (1.351×)**. So compile alone gives 6.23 → 5.42 days rather than this
> question's 5.06 — the launch-overhead amortisation works *against* it at the smaller batch — but
> the full stack reaches **4.61 days**, and micro-16 (see [memory](notes/memory.md)) reaches 4.34.

Measured at main-150M / micro-8 **[m]**: baseline **222.70 ms** (MFU 0.444) → `compile` **193.52 ms**
(0.511) = **1.151×**, against 1.20× at the pilot. Slightly less, as suspected, and it survives.

With FlexAttention the full adopted stack reaches **164.34 ms · MFU 0.602 = 1.355×**, and the
calendar goes **6.19 → 4.59 days**, epochs/day **16.2 → 21.9**.

**The follow-on is not a measurement but a commit:** `[S18].epochs_per_day = 16.2 ± 10%` and
`[S16] = 42.0 ± 15%` were both pinned against the unoptimised step and are now stale in the same
direction. See [optimizations](notes/optimizations.md) §6 — re-pin once, after the assembly decision
lands too.

## G-5. Is `expandable_segments` needed for a 6-day run? — **MEASURED 2026-08-03: free, benefit unmeasurable**

> **ANSWERED — free, and its benefit is not measurable at this timescale — 2026-08-03/04, node1, `arch_bench`.**
> `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`, pilot micro-32 **[m]**: 228.78 → 228.80 ms and
> peak 20.29 → 20.28 GB. **No cost and no measurable peak benefit.** Its actual value is
> fragmentation resistance over days, which a 20-step benchmark cannot see — so enable it because it
> is free, not because this measured a win. The case is stronger than when written: main at micro-16
> sits at **91.4%** of the card.

The pilot peaks at **21.946 GB of 25.281** — 87%. Long runs fragment. Nothing here measures whether
`PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` changes the peak or the failure probability, and
an OOM at hour 100 of 149 costs the run. Cheap to enable, untested here, and P5's bitwise-resume
guarantee is what makes the downside survivable rather than fatal.

## G-6. Do the A–D figures reproduce on a second draw? — **ANSWERED 2026-08-04: NO, and the first draw was the bad one**

> **ANSWERED — and the question earned its place. 2026-08-04, node1, two clean draws.**
> **The A–D fixture did not reproduce.** Every `D-sdpa-backends` and `D-mask-cost` timing came back
> **~2.2× faster** (0.44–0.47× across eight rows) and the two `math` entries that read `null` ran
> fine. Two draws sixteen minutes apart agree with **each other** to 0.3%, so the outlier is the
> committed one. Mechanism, from the fixture's own metadata rather than by inference:
> `_hosts["A-D"]` carries **no `foreign_compute_apps` key**, where `E`'s does and reads `[]`, and it
> is stamped **79 s before** the `E-thermal-sustain-CONTAMINATED` attempt that G-1/finding 2 already
> attribute to a co-resident `arch_bench` sweep. The `_note`'s "verified-idle card" was not
> supported by the record beside it.
>
> **No downstream claim moves**, because every claim these probes support is a ratio and every ratio
> held (`D-mask-cost.speedup` 23.577 → 23.700). Two note-level claims were corrected: the reshape's
> absolutes, and *"`math` cannot run two of the three shapes"*, which is **refuted**. The superseded
> rows are kept as `D-sdpa-backends-CONTAMINATED` / `D-mask-cost-CONTAMINATED`, the same treatment
> `E-thermal-sustain-CONTAMINATED` already had. See [attention](notes/attention.md) §6, finding 23.
>
> **What is still owed:** `A`, `B`, `C` were re-drawn in the same passes and replicate within 2%
> except `B-gemm-peaks.fp32_tflops` (50.02 / 53.45 / 56.42), which is a non-tensor-core path and
> drags `bf16_over_fp32` and `tf32_over_fp32` with it. `E-thermal-sustain` has **not** been
> re-drawn — it costs 420 s and is the one group whose result (finding 19) was independently
> confirmed by a 30-minute `arch_bench` run, so it is the least urgent.

**The lesson generalises past this KB.** A fixture recorded before its own idle guard existed cannot
be distinguished from a contaminated one *by its contents* — only by the attestation next to it. The
guard now writes `foreign_compute_apps` into `_host` on every draw; an entry lacking that key is
un-attested by construction, and that is now a readable property rather than a thing to remember.

<details><summary>The question as originally written</summary>

> **Partially, and the `arch_bench` side is now well replicated** (2026-08-03/04): 105 good rows
> over 75 distinct variants, with `d=512/hd=64` measured in four separate batches at 116.750 /
> 116.967 / 118.096 / 117.446 ms (**1.2%** spread), and the whole `batch5` remainder re-run
> end-to-end agreeing within **0.3%** on every row. The A–D probe draw itself is still owed.

Every number in [card](notes/card.md), [arithmetic](notes/arithmetic.md), [memory](notes/memory.md)
and [attention](notes/attention.md) is **one draw**, taken 2026-08-03T16:44–16:46Z on a verified-idle
card.

**The bf16 peak is the exception and is now well replicated**: the 61-row sweep carries **9 distinct
startup draws** spanning **163.43–164.99 TFLOPS**, a **0.96%** spread, with this KB's independent
`B-gemm-peaks` measurement of **164.73** sitting inside it. Step-time rows repeat to ~1% (baseline
345.88/342.27; `compile` 288.42/287.95/286.98/286.95/286.78; `main_base` 223.15/222.25).
Everything else in A–D is unreplicated.

The cheap fix is to run `--only A,B,C,D` twice and diff — it costs ~10 s. **It was attempted and
refused**: the second draw hit the new idle guard, which found a 21 GB `arch_bench` sweep on the
card and exited 3 rather than recording contaminated rows. That is the guard working as designed
(its first real firing), and the draw is simply owed.

</details>

## G-7. Which throttle bit means what, on this driver?

[sustained](notes/sustained.md) §3 reports the raw `clocks_throttle_reasons.active` bitmask because
the named per-reason fields were queried only on an **idle** card, where all of them read
`Not Active`. The mapping from bit to name is therefore *not* pinned here, and the note deliberately
draws no conclusion from `0x20` beyond "a clock cap was recorded".

Note the driver has renamed the CSV headers `clocks_throttle_reasons.*` → `clocks_event_reasons.*`
while still accepting the old query names — a parser keying on the header string will break.

## G-8. Why is head_dim 72 worse than 48, 64 and 96?

[headdim](notes/headdim.md) §6. It reproduces in pure SDPA with no model present, so it is the
kernel — but the ranking within the multiples of 8 (64 < 48 < 96 < 32 < 72 < 24 < 192 < 144 < 16)
fits no rule, and the 16-byte-load story that cleanly separates the *non*-multiples explains nothing
inside them. Until it is understood, treat any non-64 head dim as needing its own measurement rather
than an interpolation.

## G-9. Does packing survive `torch.compile`?

[packing](notes/packing.md) §4. The 1.866× ceiling is measured at a *static* shape. Real
`cu_seqlens` packing makes the batch's total length vary per step, and `torch.compile` is
contributing **1.19×** on this model precisely because every shape is static by construction.
Bucketing the packed total to a multiple of 128 should hold it — but that is an assumption, and it
has to be measured inside the packing work rather than discovered after it. **This is the one risk
that could turn the largest remaining win into a much smaller one.**

## G-10. Is a node1 profile of the ADOPTED stack different in kind?

The only per-module profile taken was on the laptop's AD103, against the *unoptimised* path, and it
pointed at the memory-efficient attention — which has since been half-addressed by FlexAttention on
the cross-attention side and deliberately left alone on the encoder side. What the remaining 0.44 of
MFU is made of, on node1, on the stack that will actually run, is unmeasured. G-3's instrument
(`torch.profiler`, `record_shapes=True`, ten steps) is unchanged; only its target has moved.

## G-11. What restarts a multi-day run after an Xid that mandates a reboot?

**Opened 2026-08-07 by an event, not by a question** — [sustained](notes/sustained.md) §5. S17's
pilot arm died at 32.58 h on `Xid 79, GPU has fallen off the bus`, and the driver's own follow-up
(`Xid 154 … recovery action changed to 0x2 (OS Reboot)`) says no in-process recovery exists. Node1
then idled with a dead GPU for **3 h 48 m**, and idled again after the reboot until a human looked.
The checkpoint cadence capped the *work* lost at 11.4 minutes; what it cannot cap is the *wall time*
lost, which was 20× larger.

**This is not a Python-shaped hole.** `scmd/train/daemon.py` handles a card that is *shared*
(`GpuBusy`, `on_intruder`); this is a card that is *gone*, and the process that would do the
restarting is the one that died. Anything that covers it has to be started by something that
survives a reboot.

**THE PREREQUISITE QUESTION IS NOT THIS ONE.** The same day's diagnosis (§5) found the reboot itself
failed at Q-Code 52 — memory initialization — clearing only on an AC cut, making it the **second
memory-detection failure in five days** on a box that is entirely at stock with **non-ECC** memory.
So the ranked causes are PSU and i9-14900K Vmin-shift degradation ahead of the card, and R4's pair
needs **75.6 h** from a machine that failed at 33. **An automatic restart makes that worse, not
better**: it would relaunch into a marginal box whose characteristic corruption is silent. Diagnose
first (Memtest86+ overnight; DRAM down a notch to 5200/4800; then 12VHPWR/PSU cabling, then the PSU).
This question is what to build *after* that answers.

**What would have to be decided, and none of it is obvious:**

- **Is an unattended restart even wanted?** A fault that recurs would have a supervisor loop
  relaunching a 1.57-day arm into a sick machine, and the metrics stream demonstrably shows no
  precursor (§5) — so "healthy enough to restart" cannot be read off the run's own rows. A GEMM
  smoke test before relaunch is cheap (63 s, 159.5 TFLOPS is the reference figure) but it exercises
  the GPU, which is the component least implicated; a memory-touching check would be the honest one.
- **How many times?** An unbounded retry turns one hardware fault into a silent loop; a bounded one
  needs somewhere to record that it fired, and `status` is computed rather than authored, so the
  retry count is not a report row — it is run metadata.
- **Does a restart cross a pre-registration line?** It must not. A resume from a checkpoint is
  bitwise-continuous by `[S9.thresholds].impl_must_pass_s11_resume`; an automatic *relaunch* that
  silently changed `--steps`, the config, or the run id would unmatch R4's pair. Whatever is built
  should refuse anything but `--run-id <same> --resume`.
- **Does it need to hold the card exclusively?** Yes, and that interacts with the benchmarking suite
  `plan/TO-PLAN.md` §4 wants running in node1's idle time: a supervisor that relaunches training
  must be able to evict a benchmark, which is `daemon.py`'s intruder machinery pointed the other way.

**What is already known and should not be re-derived:** the fault signature is in `journalctl -b -1`
(`grep -iE "xid|NVRM"`), the last valid checkpoint is `ckpt/step_*.done`-gated so a torn write is
already excluded, and `require_same_config` compares `config_hash` — a checkout that moved by
commits touching only tests and docs resumes cleanly (verified 2026-08-07 with
`git diff <old>..HEAD -- configs/ scmd/ config/gates.toml` empty).
