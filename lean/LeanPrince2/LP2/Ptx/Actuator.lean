import LP2.Ptx.Instr
/-!
# LP2.Ptx.Actuator — what the harness admits

A launch is admitted when its stem is certified and its shas are the certified ones. Its host contract (sizes,
alignment, disjointness, index limits: LeanPTX's assumptions A5 and A6) needs the buffers' addresses and extents,
which the model holds in its memory table and the harness in the driver: both check the same contract,
`LeanPTX.Host.Contract.check`, the model with its own addresses (`LP2.Model.Memory`), the harness with the real
ones. So the contract is the model's `launchOk`, not the domain's `admits`.
-/

namespace LP2.Ptx

def Meas.sane (m : Meas) : Bool :=
  m.reps ≥ 1 && m.rounds ≥ 1 && m.minClean ≤ m.rounds && m.clkLoMHz ≤ m.clkHiMHz

def Input.admits : Input → Bool
  | .launch k _ _ _ _ m => (match instr? k.stem with | some i => i.kernel == some k | none => false) && m.sane
  | _ => true

/-- The actuator: a certified kernel launch through the driver API, by `lp2-run`. -/
def actuator : Core.Actuator S :=
  { id := "lp2-run", channel := .kernelLaunch, admits := Input.admits }

def observableId : String := "lp2-jsonl"

end LP2.Ptx
