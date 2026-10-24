import Lean.Data.Json
import Scmd.Verify
import Scmd.Store.Observable
/-!
# Verify.Observable — reading a verdict back from `verdicts.jsonl`

The trusted parser of the verifier surface. What comes back from `v5e-verify` is a `verdicts.jsonl` file, one line
per distinct (target, text) (`Checked.as_dict`, `scmd/lean/v5e_verify.py:447-458`, written by `write_verdicts`,
`705-722`). One line is one observation: its bytes are parsed by the store's `VerdictRecord` reader
(`Scmd.Store.Observable`, the one JSON reader of that record), and its `verdict` field is read back with
`Scmd.Verify.Verdict.ofName?`, the spelling the scorer also uses (`Scmd.Score.Verdict` is the same type).

`observation` builds a `Core.Observation` from a request and one line, and REFUSES a line that answers another
target (its `target`, `const` or `module` differ from the request's). A line carries the sha256 of the text AS
DRAWN (`proof_sha`), which this file does not recompute (no sha256 here); matching a line to its request by text is
the caller's (`Scmd.Score`'s join keys on `(target, proof_sha)`).

The only verifier module that imports `Lean`, by LeanPrince2's rule.
-/

open Lean Scmd.Store

namespace Scmd.Verify.Observable

/-- A record's verdict, read with the verifier's spelling. -/
def verdictOf (r : VerdictRecord) : Option Verdict := Verdict.ofName? r.verdict

/-- One `verdicts.jsonl` line (bytes) as a record. -/
def record? (b : ByteArray) : Option VerdictRecord := do
  let s ← String.fromUTF8? b
  (Scmd.Store.Observable.parseLine (α := VerdictRecord) s.trimAscii.toString).toOption

/-- **The verifier observable.** `read` is the trusted parser: one `verdicts.jsonl` line to its verdict. -/
def observable : Core.Observable Scmd.Verify.surface :=
  { id := "verdicts-jsonl-line", instrument := "v5e-verify (scmd/lean/v5e_verify.py write_verdicts)",
    channel := .exec, read := fun b => (record? b).bind verdictOf }

/-- The line answers the request: the same target key, constant and module, and (ruling #20) the same BASE digest —
a line keyed by another BASE, or by none, answers another request. -/
def answers (i : Input) (r : VerdictRecord) : Bool :=
  r.target == i.target.key && r.const == i.target.constId && r.module == i.target.module &&
    r.base == i.base.map (·.digest)

/-- An observation from a request and one line; `none` when the line does not parse, names an unknown verdict, or
answers another target. -/
def observation (n : Nat) (i : Input) (b : ByteArray) : Option (Core.Observation Scmd.Verify.surface) := do
  let r ← record? b
  let v ← verdictOf r
  if answers i r then some ⟨n, i, v⟩ else none

/-- A line whose verdict is the record's: `read` and `verdictOf` agree. -/
theorem read_eq (b : ByteArray) : observable.read b = (record? b).bind verdictOf := rfl

/-- Every verdict the verifier writes reads back as itself. -/
theorem verdictOf_name (r : VerdictRecord) (v : Verdict) (h : r.verdict = v.name) : verdictOf r = some v := by
  simp [verdictOf, h, Verdict.ofName_name]

/-! ## IO -/

/-- `verdicts.jsonl`, each line paired with its verdict (an unknown verdict name is an error naming the line). -/
def readVerdicts (p : System.FilePath) : IO (List (VerdictRecord × Verdict)) := do
  let rs ← Scmd.Store.Observable.readVerdicts p
  rs.zipIdx.mapM fun (r, k) =>
    match verdictOf r with
    | some v => pure (r, v)
    | none => throw (IO.userError s!"{p}: line {k + 1}: verdict {r.verdict} is not one of the eight")

end Scmd.Verify.Observable
