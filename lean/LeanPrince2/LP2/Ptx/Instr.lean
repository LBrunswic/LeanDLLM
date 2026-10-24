import LeanPTX.Cert.Certified
import LP2.Ptx.Hashes
/-!
# LP2.Ptx.Instr — the instruction set of the PTX actuator: LeanPTX's certificate registry

One instruction per certified stem, taken from `LeanPTX.Cert.registry` (89 entries: the hand-written
kernels, the 25 fused MLP instances, the 3 FlashAttention instances). Each carries its host contract as the Lean
value LeanPTX's theorems take (`Entry.contract`), the names of its certificate theorems, LeanPTX's meaning line,
and the shas of `certified/HASHES`. The family classifies the stem by what it computes; the bit model wires a value
for some families (`LP2.Model.Bit.wired`), the time model a cost for some, and the rest are admitted and timed only.
-/

namespace LP2.Ptx

/-- What a stem computes, by family. -/
inductive Family
  | flash | matmul | matmulNT | scale | rowSoftmax | transpose | zip | map | bias | reluBwd | mapN | adamw
  | reduce | gather | mlp | exp | log | other
  deriving DecidableEq, Repr, Inhabited

def Family.name : Family → String
  | .flash => "flash" | .matmul => "matmul" | .matmulNT => "matmulNT" | .scale => "scale" | .rowSoftmax => "rowSoftmax"
  | .transpose => "transpose" | .zip => "zip" | .map => "map" | .bias => "bias" | .reluBwd => "reluBwd"
  | .mapN => "mapN" | .adamw => "adamw" | .reduce => "reduce" | .gather => "gather" | .mlp => "mlp" | .exp => "exp"
  | .log => "log" | .other => "other"

def familyOf (name : String) : Family :=
  if name.startsWith "flash_" then .flash
  else if name.startsWith "matmulNT" then .matmulNT
  else if name.startsWith "matmul" then .matmul
  else if name == "scale" then .scale
  else if name.startsWith "row_softmax" then .rowSoftmax
  else if name.startsWith "transpose" then .transpose
  else if name.startsWith "zip_" then .zip
  else if name.startsWith "map_" then .map
  else if name.startsWith "bias_" then .bias
  else if name == "relu_bwd" then .reluBwd
  else if name == "mapn_fma" then .mapN
  else if name.startsWith "adamw" then .adamw
  else if name.startsWith "reduce_" then .reduce
  else if name == "gather" then .gather
  else if name.startsWith "mlp" then .mlp
  else if name == "exp32" || name == "exp2s" then .exp
  else if name == "log32" then .log
  else .other

/-- One instruction of the actuator. -/
structure Instr where
  name : String
  family : Family
  /-- The host contract LeanPTX's theorems take (`Entry.contract`): parameters in order, constraints, aliases. -/
  contract : Option LeanPTX.Host.Contract
  /-- The PTX entry (`.entry` name), from the contract. -/
  entry : String
  /-- The certificate theorems (`#certify`d: core axioms only). -/
  theorems : List String
  /-- LeanPTX's meaning line: what the kernel computes, in words with the spec's names. -/
  meaning : String
  /-- The shas of `certified/HASHES`. -/
  kernel : Option Kernel

def Instr.ofEntry (e : LeanPTX.Cert.Entry) : Instr :=
  let c := e.contract
  { name := e.name, family := familyOf e.name, contract := c, entry := (c.map (·.kernel)).getD "",
    theorems := e.theorems.map toString, meaning := e.meaning, kernel := Hashes.kernel? e.name }

/-- The instruction set: the registry, in its order. -/
def instrs : List Instr := LeanPTX.Cert.registry.map Instr.ofEntry

def instr? (name : String) : Option Instr := instrs.find? (·.name == name)

/-- The stems LeanPTX certifies. -/
def certified (name : String) : Bool := (instr? name).isSome

/-- `Dim3` as LeanPTX's. -/
def Dim3.toPtx (d : Dim3) : LeanPTX.Ptx.Sem.Dim3 := ⟨d.x, d.y, d.z⟩

end LP2.Ptx
