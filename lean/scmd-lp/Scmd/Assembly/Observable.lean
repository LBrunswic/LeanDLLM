import Lean.Data.Json
import Scmd.Assembly.External
import Scmd.View.Observable

/-!
# Assembly.Observable — reading the assembler probe's batch

The trusted parser of `Scmd.Assembly.External.surface` (the out-of-process probe, `dumpScript`):
the batch it prints — one JSON object of nested integer (and, for the masks, boolean) arrays, the `collate`
dict's keys:
```
{"target": [[N]], "target_mask": [[B]], "proof": [[N]], "proof_mask": [[B]], "premise": [[[N]]],
 "premise_len": [[N]], "premise_mask": [[B]], "premise_role": [[N]], "slot_handle": [[Z]],
 "premise_own_len": [[N]], "k": [N]}
```
The canvas sizes are read off the arrays (`Lt'` the target rows' length, `Ly'` the proof rows', `K` the
premise rows' count, `Lp'` a slot's length); an empty stdout is the script's refusal (it exits non-zero
on `AssemblyError`/`V5eError` before printing). src: scmd/data/view/assemble2.py:607-676 (`collate_v5e`),
scmd/train/v5e.py:469-495, 539-561.

The shard's `manifest.json` header is NOT read here any more: the view builder writes that file, so its
parser is the builder's (`Scmd.View.Observable.manifest?`, `header?`); `header?` below is that one, kept
under this name. The assembler's own observations in a training run (checkpoint `data_position`, step
`tokens`) are read by the GPU card's observable. The arrays themselves (`examples/*.i32`, `*.off`,
`universe/*`) are decoded from bytes by `Scmd.Assembly.Shard`, which needs no JSON. Only `Lean.Data.Json` is
imported (LeanPrince2's rule).
-/

namespace Scmd.Assembly.Observable
open Lean Scmd.Assembly.External

private def obj? (j : Json) (k : String) : Option Json := (j.getObjVal? k).toOption
private def has (j : Json) (k : String) : Bool := (obj? j k).isSome
private def as? (α : Type) [FromJson α] (j : Json) (k : String) : Option α := (j.getObjValAs? α k).toOption

/-- The length of the first row, `0` for none. -/
private def width {α : Type} : List (List α) → Nat
  | r :: _ => r.length
  | [] => 0

/-- A printed batch. -/
def batch? (j : Json) : Option Batch := do
  let target ← as? (List (List Nat)) j "target"
  let proof ← as? (List (List Nat)) j "proof"
  let premise ← as? (List (List (List Nat))) j "premise"
  pure {
    lt := width target
    ly := width proof
    lp := width (premise.headD [])
    K := width premise
    target := target
    targetMask := ← as? (List (List Bool)) j "target_mask"
    proof := proof
    proofMask := ← as? (List (List Bool)) j "proof_mask"
    premise := premise
    premiseLen := ← as? (List (List Nat)) j "premise_len"
    premiseMask := ← as? (List (List Bool)) j "premise_mask"
    premiseRole := ← as? (List (List Nat)) j "premise_role"
    slotHandle := ← as? (List (List Int)) j "slot_handle"
    premiseOwnLen := (as? (List (List Nat)) j "premise_own_len").getD []
    k := ← as? (List Nat) j "k" }

/-- **The trusted parser**: empty stdout is a refusal; a batch object, or something else. -/
def read (bs : ByteArray) : Option Obs := do
  if bs.size = 0 then return .refused
  let s ← String.fromUTF8? bs
  let j ← (Json.parse s).toOption
  if has j "target" && has j "premise" then (batch? j).map .batch
  else some .other

/-- The shard header, read by the VIEW BUILDER's parser (the builder wrote the file). -/
def header? (j : Json) : Option ShardHeader := Scmd.View.Observable.header? j

def observable : Core.Observable surface where
  id := "assembly.batch"
  instrument := "stdout of `python -c dumpScript …`"
  channel := .script
  read := read

end Scmd.Assembly.Observable
