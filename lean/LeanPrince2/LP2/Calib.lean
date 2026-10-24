import LP2.Ptx.Actuator
/-!
# LP2.Calib — declared parameters of the time model, with their provenance

Everything here is data, never derived: the measurement protocol every timed launch must be run under, and the
calibrated constants of the cycle law (`LP2.Model.Time`). A parameter set is valid for one host and one clock band;
a refuted set is never edited, a new version is declared beside it.
-/

namespace LP2.Calib
open LP2.Ptx

/-- NVML clock event reasons that disqualify a round: the hardware slowdowns, HW slowdown (0x8), HW thermal (0x40)
and HW power brake (0x80). The software flags, SW power cap (0x4) and SW thermal (0x20), are this laptop's steady
state under any sustained load: they are raised while the SM clock is held flat across every sample of a round
(2190–2340 MHz on 2026-10-18). Cycles are time at the measured clock, so what the cycle count needs is a steady
clock, not a clear flag; steadiness is required by `spreadPct`, and the flags are recorded in every `Timing`. -/
def throttling : UInt64 := 0xc8

/-- The measurement protocol, version 4, after three versions that produced no observation on 2026-10-18. v1 (band
1550–1900 MHz, the warmed plateau `FLASH.md` §7h reported, rounds of ~1 s): the clock sat at 1900–2400 MHz when cool
and throttled with 0x20 after seconds of load. v2 (band 1800–2600, rounds of ~0.3 s, every reason in 0xec
forbidden): the SW power cap 0x4 is always on under load, with a flat clock. v3 (0x4 allowed, clock steady within
3 %): the SW thermal flag 0x20 comes on after one or two rounds on consecutive plans, again with a flat clock. v4:
cool to 60 °C, warm 0.5 s, five rounds of about 0.3 s, every NVML sample inside 1800–2600 MHz, no hardware
slowdown, the clock steady within 3 % over a round, at least three clean rounds. -/
def protocol (reps : Nat) : Meas :=
  { reps, rounds := 5, warmMs := 500, coolC := 60, clkLoMHz := 1800, clkHiMHz := 2600, throttleMask := throttling,
    minClean := 3, spreadPct := 3 }

def isProtocol (m : Meas) : Bool := m == protocol m.reps

/-- The parameters of the cycle law, by stem. -/
structure Params where
  version : String
  provenance : String
  sms : Nat := 76
  /-- FP32 flops per SM per clock: 128 lanes × 2. -/
  flopPerClkSM : Nat := 256
  /-- Achieved fraction of the compute peak, in thousandths, per stem. -/
  etaMilli : String → Nat
  /-- Resident CTAs per SM, per stem. -/
  ctasPerSM : String → Nat
  /-- DRAM bytes per SM clock, in thousandths. -/
  bytesPerClkMilli : Nat
  /-- Bytes the L2 holds; traffic below it is charged at `l2BytesPerClkMilli` (law v3). -/
  l2Bytes : Nat := 0
  l2BytesPerClkMilli : Nat := 1
  launchCycles : Nat
  bandPct : Nat := 15

/-- Version 1: the flash stems calibrated on 2026-10-18 under protocol v4 (`logs/c0..c10`, `calib/calib-v4-fit.txt`:
d64 213 ‰ from six launches, d128 226 ‰ from two, d64b 296 ‰ from two: 244 ‰ at 2205 MHz, 348 ‰ at 1815 MHz);
`launchCycles` from the one-CTA launch `c0`. The pipeline stems (`matmulNT_fma`, `scale`, `row_softmax`,
`matmul_fma`) are **uncalibrated** here: placeholders until their own calibration run. Refuted on 2026-10-18 by four
of nine test launches (the causal and lower-clock cases, 18–26 % faster than predicted): kept as is. -/
def v1 : Params :=
  { version := "v1", provenance := "logs/c0..c10/obs.jsonl, protocol v4, 2026-10-18; pipeline stems uncalibrated",
    etaMilli := fun | "flash_d64" => 213 | "flash_d128" => 226 | "flash_d64b" => 296 | _ => 100,
    ctasPerSM := fun | "flash_d64" => 1 | "flash_d128" => 1 | "flash_d64b" => 3 | "row_softmax" => 4 | _ => 8,
    bytesPerClkMilli := 150000, launchCycles := 26865 }

/-- Version 2: v1 plus the pipeline stems, calibrated on 2026-10-19 under protocol v4 at one head, `n = s ∈ {1024,
2048, 4096}`, `d = 64` (`logs/pc1..pc3`, `calib/calib-pipeline.txt`), every launch measured with five clean rounds
at 2385 MHz: `matmulNT_fma` 6 ‰ (one thread per output, a strided read of `B`), `matmul_fma` 30–43 ‰, `scale` 1–6 ‰
(memory-bound, the flops count is one per element), `row_softmax` ≤ 1 ‰ of a peak that means little for a
one-thread-per-row loop. The numbers are what the law needs to predict these launches; they say how poorly the
naive kernels use the GPU, which is the point of comparing the two solutions. The flash stems keep v1's η, measured
at `B·H ≥ 4`; at one head they run under-occupied (37, 75, 152 ‰ at `n = s` = 1024, 2048, 4096), which the law's
wave count only partly captures. -/
def etaV2 : String → Nat
  | "flash_d64" => 213 | "flash_d128" => 226 | "flash_d64b" => 296
  | "matmulNT_fma" => 6 | "matmul_fma" => 35 | "scale" => 4 | "row_softmax" => 1
  | _ => 100

def ctasV2 : String → Nat
  | "flash_d64" => 1 | "flash_d128" => 1 | "flash_d64b" => 3 | "row_softmax" => 4
  | _ => 8

def v2 : Params :=
  { version := "v2", provenance := "v1 + logs/pc1..pc3/obs.jsonl (pipeline stems), protocol v4, 2026-10-19",
    etaMilli := etaV2, ctasPerSM := ctasV2, bytesPerClkMilli := 150000, launchCycles := 26865 }

/-- Version 3 (law v3, 2026-10-19): the law changed, so every η is re-fit from the recorded logs by inverting it
(`lp2 calib-fit`, `calib/calib-v3-fit.txt`): the v1 flash runs `logs/c0..c10`, the pipeline and flash runs
`logs/pc1..pc3`, `logs/fc1..fc3`, and, as a post-hoc check only, the v2 test runs `logs/pt1..pt3`, `logs/ft1..ft3`.
The launch floor is below the smallest launch measured (`scale` at 1024 CTAs: 5052 cycles) and is set to 4000.
DRAM rate from `scale` at 134 MB of traffic (`logs/pc3`), L2 rate from `scale` at 33.5 MB (`logs/pc2`), L2 size
the AD103's 64 MB (only those two points were measured). Fits (`calib/calib-v3-fit.txt`): `flash_d64` 179, 180, 182 ‰
at one head and 16, 32, 64 CTAs (the critical-path law makes the three agree; v2's wave law gave 37–152); `matmulNT_fma`
6, 6, 6; `matmul_fma` 40, 36, 44; `scale` 7, 7 and 1 (the last is memory-bound at the DRAM rate, which the law's
`max` takes over); `row_softmax` 5, 5, 3 (drifting down as the row gets longer: a per-thread loop over `s` keys).
The v1 logs `c0..c10` are in the v1 plan grammar and do not parse any more, so `flash_d128` and `flash_d64b` keep
v1's η (226, 296 ‰, fit under law v1 at full occupancy): carried, not re-fit. The declared `scale` and `row_softmax`
values take the compute-bound points (7) and the two shorter rows (5), not the tool's means (5, 4). -/
def etaV3 : String → Nat
  | "flash_d64" => 180 | "flash_d128" => 226 | "flash_d64b" => 296
  | "matmulNT_fma" => 6 | "matmul_fma" => 40 | "scale" => 7 | "row_softmax" => 5
  | _ => 100

def v3 : Params :=
  { version := "v3", provenance := "law v3; η by lp2 calib-fit over logs/c0..c10, pc1..pc3, fc1..fc3 (calib/calib-v3-fit.txt), 2026-10-19",
    etaMilli := etaV3, ctasPerSM := ctasV2, bytesPerClkMilli := 194000, l2Bytes := 64 * 1048576, l2BytesPerClkMilli := 1109000,
    launchCycles := 4000 }

def current : Params := v3

end LP2.Calib
