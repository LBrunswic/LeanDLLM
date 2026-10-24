import LP2.Model.Time
import LP2.Pressure.Geometry
/-!
# LP2.Pressure.Attention — the attention objective as a pressure: the formula, within a tolerance, within a budget

Attention is the mathematical formula `O = softmax(sc · Q Kᵀ, masked) · V`. The pressure asks, for inputs of a
geometry, for a buffer that holds `O` within a tolerance of the formula over ℝ (the Boldo–Melquiond standard model
of binary32: each operation correctly rounded, `(1 + δ)` with `|δ| ≤ u = 2⁻²⁴` and an absolute floor; the
tolerance is stated in `model-real/ModelReal/Pressure.lean`, where ℝ lives), and for the launches that produced it
to take at most `budget` SM clocks in total. Neither half names a kernel: a flash launch and the four-kernel
pipeline are two plans, and each resolves the pressure or does not.

This module holds the half the core can state without Mathlib: the latency goal on a trace, and the resolution of
that half for the time model. The accuracy half and the conjunction are in `model-real`.
-/

namespace LP2.Pressure
open LP2.Ptx LP2.Model

/-- The SM clocks of every measured launch of a trace, summed; `none` if a launch ran without a measurement. -/
def traceCycles : Core.Trace S → Option Nat
  | [] => some 0
  | (.launch .., .launched .ok (some tm)) :: t => (traceCycles t).map (· + tm.cycles)
  | (.launch .., .launched .ok none) :: _ => none
  | (.launch .., _) :: t => traceCycles t
  | _ :: t => traceCycles t

/-- The latency half: every launch measured, and their cycles within the budget of the geometry. -/
def goalLatency (b : Budget) (g : Geometry) : Core.Trace S → Mem → Prop := fun t _ =>
  ∃ c, traceCycles t = some c ∧ c ≤ budget b g

/-- The latency half with room for the time model's band, the form a model can be asked to resolve. -/
def goalLatencyRoom (bandPct : Nat) (b : Budget) (g : Geometry) : Core.Trace S → Mem → Prop := fun t _ =>
  ∃ c, traceCycles t = some c ∧ c * (100 + bandPct) ≤ budget b g * 100

/-- The latency pressure on the time model (values not computed: timing plans). -/
def latency (p : Calib.Params) (b : Budget) (g : Geometry) : Core.Pressure S (Time.modelTimeOnly p) :=
  { id := "P-attention-latency", source := "L-2026-10-19: Leo, low-latency attention as a function of the geometry",
    domain := Time.domain, goal := goalLatencyRoom p.bandPct b g }

/-- The cycles the time model predicts for a plan: `traceCycles` of its predicted trace, computed. -/
def predictedCycles (p : Calib.Params) (plan : List Input) : Option Nat :=
  traceCycles ((Time.modelTimeOnly p).run Mem.init plan).1

end LP2.Pressure
