import LP2.Model.Bit
import LP2.Calib
/-!
# LP2.Model.Time — the second model of the 4090: the same values, plus the time of a launch in SM clocks

The state and the values are the bit model's. What this model adds is a prediction of how many SM clock cycles a
launch takes, from its stem, grid and arguments and the declared parameters (`LP2.Calib`), and a tolerance: the
observed cycles (`Timing.cycles`, the median time at the mean SM clock) must lie within `bandPct` of the prediction.
Under the protocol the SM clock is steady within a round, which is why cycles rather than nanoseconds are compared.

The cycle law is empirical: compute cycles from the work on the busiest SM (law v3: the CTAs resident per SM are
capped by what the grid can fill, and a single long CTA, the last row tile under a causal mask, is a critical path)
and an achieved fraction of the FP32 peak; memory cycles from the compulsory traffic at the L2 or the DRAM rate; a
fixed launch floor; the maximum of the two. It can be corroborated or refuted, never
proved; its tier is `evidence` at best. It is `costed` for the stems with a work count below; the time model's
domain excludes the others.
-/

namespace LP2.Model.Time
open LP2.Ptx LP2.Calib LeanPTX.Flash

/-- The work of a launch in flops, from its stem, grid and arguments: `4·d` per folded (query, key) pair for the
flash stems (the causal skip counted by the spec's `nT`), `2·M·K·N` for a matmul, one multiply per element for
`scale`, `8` operations per element for a row softmax (max, subtract, exp, sum, divide, with `exp32` counted as
four). `none` when the stem is not costed. -/
def flops (stem : String) (grid : Dim3) (args : List Arg) : Option Nat :=
  match Bit.flashGeo stem, args with
  | some (geo, d), [_, _, _, _, _, .u32 cz, .u32 nq, .u32 nk] =>
    let fd : FDims := { nq := nq.toNat, nk := nk.toNat, d, dv := d }
    let folded := (List.range nq.toNat).foldl (fun acc row => acc + nT geo fd (cz != 0) row * geo.Bc) 0
    some (4 * d * grid.x * folded)
  | none, _ =>
    match stem, args with
    | "matmulNT_fma", [_, _, _, .u32 k, .u32 n] | "matmul_fma", [_, _, _, .u32 k, .u32 n] => some (2 * grid.y * k.toNat * n.toNat)
    | "scale", [_, _, _, .u32 n] => some n.toNat
    | "row_softmax", [_, _, .u32 n, .u32 m, _] => some (8 * m.toNat * n.toNat)
    | _, _ => none
  | some _, _ => none

/-- Compulsory bytes: every buffer argument read or written once, by the sizes the stem's contract implies; here
approximated as four bytes per element of every buffer the launch names (the harness knows no more). -/
def bytes (m : Mem) (args : List Arg) : Nat :=
  args.foldl (fun acc a => match a with
    | .buf b => acc + ((m.lookup b).map (·.bytes)).getD 0
    | _ => acc) 0

def costed (stem : String) : Bool := Bit.wired stem && stem != "matmulNT_db" && stem != "matmul_db" && stem != "matmul_db_v4"

def ctas (grid : Dim3) : Nat := grid.x * grid.y * grid.z

/-- The largest work of one CTA: for the flash stems the longest row tile (under a causal mask the last one, which
folds every key tile; the critical path when the CTAs are fewer than the SMs), for the others the mean. -/
def flopsMaxCta (stem : String) (grid : Dim3) (args : List Arg) : Option Nat :=
  match Bit.flashGeo stem, args with
  | some (geo, d), [_, _, _, _, _, .u32 cz, .u32 nq, .u32 nk] =>
    let fd : FDims := { nq := nq.toNat, nk := nk.toNat, d, dv := d }
    let longest := (List.range nq.toNat).foldl (fun acc row => max acc (nT geo fd (cz != 0) row * geo.Bc)) 0
    some (4 * d * geo.Br * longest)
  | _, _ => (flops stem grid args).map fun fl => let c := ctas grid; if c == 0 then 0 else fl / c

/-- CTAs resident per SM: the stem's limit, or fewer when the grid cannot fill the SMs (law v3). -/
def conc (p : Params) (stem : String) (grid : Dim3) : Nat :=
  max 1 (min (p.ctasPerSM stem) ((ctas grid + p.sms - 1) / p.sms))

def waves (p : Params) (stem : String) (grid : Dim3) : Nat :=
  let slots := p.sms * conc p stem grid
  (ctas grid + slots - 1) / slots

/-- The work on the busiest SM, in flops: the waves of mean CTA work, or the longest single CTA when that is
more (the critical path), times the CTAs sharing the SM. -/
def smWork (p : Params) (stem : String) (grid : Dim3) (fl flMax : Nat) : Nat :=
  let c := ctas grid
  if c == 0 then 0 else max (waves p stem grid * (fl / c)) flMax * conc p stem grid

/-- Each resident CTA gets `1/conc` of its SM's throughput `flopPerClkSM · η`. -/
def computeCycles (p : Params) (stem : String) (grid : Dim3) (fl flMax : Nat) : Nat :=
  smWork p stem grid fl flMax * 1000 / (p.flopPerClkSM * p.etaMilli stem)

/-- Memory cycles: the traffic at the L2 rate when it fits the L2, else at the DRAM rate. -/
def memCycles (p : Params) (by_ : Nat) : Nat :=
  if by_ ≤ p.l2Bytes then by_ * 1000 / p.l2BytesPerClkMilli else by_ * 1000 / p.bytesPerClkMilli

/-- The predicted SM clocks of a launch; `none` when not costed. -/
def cycles (p : Params) (m : Mem) (stem : String) (grid : Dim3) (args : List Arg) : Option Nat :=
  match flops stem grid args, flopsMaxCta stem grid args with
  | some fl, some flMax => some (p.launchCycles + max (computeCycles p stem grid fl flMax) (memCycles p (bytes m args)))
  | _, _ => none

/-- The law inverted: the η (‰) that would predict `obs` cycles exactly for this launch, from the same work
count; `none` when the launch is not costed or `obs` is within the launch floor. -/
def etaFit (p : Params) (stem : String) (grid : Dim3) (args : List Arg) (obs : Nat) : Option Nat :=
  match flops stem grid args, flopsMaxCta stem grid args with
  | some fl, some flMax =>
    if obs ≤ p.launchCycles then none
    else some (smWork p stem grid fl flMax * 1000 / (p.flopPerClkSM * (obs - p.launchCycles)))
  | _, _ => none

def predictedTiming (c : Nat) : Timing :=
  { nsMed := c, nsMin := c, roundsClean := 0, smClkKHzMean := 1000000, smClkKHzMin := 1000000, smClkKHzMax := 1000000,
    memClkKHzMean := 0, throttle := 0, tempStartC := 0, tempMaxC := 0, samples := 0 }

theorem predictedTiming_cycles (c : Nat) : (predictedTiming c).cycles = c := by
  simp [predictedTiming, Timing.cycles]

def within (bandPct c o : Nat) : Bool :=
  o * 100 ≤ c * (100 + bandPct) && c * (100 - bandPct) ≤ o * 100

def predict (p : Params) (m : Mem) : Input → Obs
  | i@(.launch k grid _ _ args _) =>
    match Bit.predict m i, cycles p m k.stem grid args with
    | .launched .ok _, some c => .launched .ok (some (predictedTiming c))
    | o, _ => o
  | i => Bit.predict m i

def nearLaunch (band : Nat) : LaunchStatus → Option Timing → LaunchStatus → Option Timing → Bool
  | .ok, some tp, .ok, some to => within band tp.cycles to.cycles
  | .ok, _, _, _ => false
  | _, _, .ok, _ => false
  | s, _, s', _ => s == s'

/-- `blind`: the time-only model claims nothing about values, so a download's data is near any data. -/
def near (p : Params) (blind : Bool) : Input → Obs → Obs → Bool
  | .launch .., .launched s tp, .launched s' to => nearLaunch p.bandPct s tp s' to
  | .download _, .data a, .data b => blind || a == b
  | i, a, b => Bit.near i a b

def modelWith (p : Params) (nx : Mem → Input → Mem) (blind : Bool) : Core.Model S :=
  { MState := Mem, predict := predict p, next := nx, near := near p blind }

def model (p : Params) : Core.Model S := modelWith p Bit.next false

/-- A launch without computing its value: for timing plans. The memory keeps the allocation's poison. -/
def nextTimeOnly (m : Mem) : Input → Mem
  | i@(.launch k grid block dyn args _) =>
    if Bit.launchOk m k grid block dyn args then m else Bit.next m i
  | i => Bit.next m i

def modelTimeOnly (p : Params) : Core.Model S := modelWith p nextTimeOnly true

/-- The time model's domain: admitted, costed, under the protocol. -/
def domain : Core.Domain S
  | i@(.launch k _ _ _ _ m) => i.admits && costed k.stem && isProtocol m
  | i => i.admits

end LP2.Model.Time
