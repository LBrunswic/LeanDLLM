import Core.Core
import Scmd.Tok
import Scmd.Assembly
import Scmd.Evidence.DiffCommon

/-!
# Evidence.DiffDecode — the draw's proof decoder against `Scmd.Tok.decodeProof` (#18)

**The External.** The decoder `v5e-draw` turns a drawn id list into Lean text with: `V5eSource.decode` →
`scmd.data.view.decode2.decode_proof` (`~/LeanDLLM-lp2`, `v6/gen1` @ `47b70ba`, `decode2.py:85-149`), with the view's
tokenizer (`view_tokenizer(src.shard)`, cst2k_v6), the release's name table (`Scmdb5Layer.parts`) and the
declaration-scope `bare` resolver, at the target's eval assembly (`(20261004, 0)`). `tools/evidence/diff_decode.py`
runs it on gold proofs, gold with `<eos>`/junk and `<pad>`/`<mask>`, and seeded mutations (moved pointers, pointers
past the slots, index ids, `⟨c⟩`, core tokens, `⟨self⟩`, truncations), recording the text or the refusal (`O`).

**The model.** `decodeProof T E ids`'s text (`none` on a `DecodeError`), with `T.nameSlots`, `T.decodeFilled` and
`E.write` instantiated from the harness's recordings of the External's OWN tokenizer calls and written names
(`N`, `F`, `W`), `E.slots`/`E.target` from the assembled load (`C`), `E.core` the arm's (`A`). A table miss answers
a POISON value (a text carrying `⟪miss⟫`), never a refusal, so a Lean call Python never made can only produce a
text Python did not, never coincide with a Python refusal.

**The link** (`DecodeLink`); `ScmdReal.Evidence.DiffAssembly.decodeIsTok_of_link` gives `DecodeIsTokClaim` for the
draw setup whose `decode` is the External's function. Status: `Smoke/DiffDecode.lean`.

No Mathlib, no `import Lean`.
-/

namespace Scmd.Evidence.DiffDecode
open Scmd.Evidence Scmd.Tok

def howName : How → String
  | .pointer => "pointer" | .core => "core" | .self => "self"

/-- The poison a table miss answers. -/
def miss : String := "⟪miss⟫"

structure Dump where
  core : List (Option Nat) := []
  /-- row ↦ (target, slot constants) -/
  ctx : List (Nat × (Nat × List Nat)) := []
  slots : List (List Nat × List Nat) := []
  dec : List ((List Nat × Nat) × Option String) := []
  writes : List ((Nat × String × String) × String) := []
  obs : List ((Nat × Nat × Nat × List Nat) × Option String) := []

def Dump.add (d : Dump) (l : String) : Option Dump :=
  match fields l with
  | ["A", core] => do
    let cs ← intsOf core
    pure { d with core := cs.map (fun x => if x < 0 then none else some x.toNat) }
  | ["C", r, t, sc] => do pure { d with ctx := (← natOf r, (← natOf t, ← natsOf sc)) :: d.ctx }
  | ["N", seq, sl] => do pure { d with slots := (← natsOf seq, ← natsOf sl) :: d.slots }
  | ["F", seq, n, s] => do
    let v ← if s == "-" then some none else (unhex s).map some
    pure { d with dec := ((← natsOf seq, ← natOf n), v) :: d.dec }
  | ["W", c, how, prev, rep] => do
    pure { d with writes := ((← natOf c, how, ← unhex prev), ← unhex rep) :: d.writes }
  | ["O", ls, le, r, ids, t] => do
    let v ← if t == "-" then some none else (unhex t).map some
    pure { d with obs := ((← natOf ls, ← natOf le, ← natOf r, ← natsOf ids), v) :: d.obs }
  | _ => none

/-- The fills `decode_proof` passes: the sentinels `0 … n-1`. -/
def sentinels (n : Nat) : List String := (List.range n).map (fun k => String.singleton (sentinel k))

/-- The tokenizer the dump instantiates: cst2k_v6's id, `V`, `⟨self⟩`; `nameSlots`/`decodeFilled` tabled. -/
def Dump.tok (d : Dump) : Tokenizer where
  id := cst2kV6Id
  vocab := Scmd.Geometry.vTok
  selfId := Scmd.Geometry.selfId
  encode := fun _ => none
  decode := fun _ => ""
  nameSlots := fun seq => (d.slots.lookup seq).getD []
  decodeFilled := fun seq fills =>
    if fills = sentinels fills.length then
      match d.dec.lookup (seq, fills.length) with
      | some v => v
      | none => some (String.join fills ++ miss)
    else some miss

/-- The proof environment of a row's eval assembly. -/
def Dump.env (d : Dump) (row : Nat) : ProofEnv :=
  let (t, sc) := (d.ctx.lookup row).getD (0, [])
  { slots := sc, core := d.core, target := t,
    write := fun c how prev => (d.writes.lookup (c, howName how, prev)).getD miss }

abbrev surface : Core.Surface := { Input := Nat × Nat × Nat × List Nat, Obs := Option String }

def actuator : Core.Actuator surface :=
  { id := "scmd.data.view.decode2.decode_proof via V5eSource.decode, tools/evidence/diff_decode.py",
    channel := .script, admits := fun _ => true }

def predictWith (T : Tokenizer) (envOf : Nat → Nat → Nat → ProofEnv) (i : Nat × Nat × Nat × List Nat) :
    Option String :=
  match decodeProof T (envOf i.1 i.2.1 i.2.2.1) i.2.2.2 with
  | .ok x => some x.text
  | .error _ => none

def model (T : Tokenizer) (envOf : Nat → Nat → Nat → ProofEnv) : Core.Model surface :=
  { MState := Unit, predict := fun _ i => predictWith T envOf i, next := fun _ _ => (),
    near := fun _ p o => decide (p = o) }

def domain : Core.Domain surface := fun _ => true

/-- **The decoder link**: the draw's decoder answers `decodeProof T (envOf ls le row) ids`'s text. -/
def DecodeLink (T : Tokenizer) (envOf : Nat → Nat → Nat → ProofEnv) (E : Core.External surface) : Prop :=
  Core.Link E (model T envOf) domain (fun _ _ => True)

theorem decode_real {T : Tokenizer} {envOf : Nat → Nat → Nat → ProofEnv} {E : Core.External surface}
    (hL : DecodeLink T envOf E) {s s' : E.State} {i : Nat × Nat × Nat × List Nat} {o : Option String}
    (hstep : E.step s i o s') : o = predictWith T envOf i := by
  have ⟨hn, _⟩ := hL s () i o s' rfl trivial hstep
  exact (of_decide_eq_true hn).symm

def Dump.log (d : Dump) : List (Core.Observation surface) :=
  (d.obs.reverse.zip (List.range d.obs.length)).map (fun ((i, o), n) => { n, input := i, obs := o })

/-- @mirror the harness's output on node1. -/
def dumpPath : String := "/data/scmd/scratch/lp2-evidence/decode/dump.tsv"

end Scmd.Evidence.DiffDecode
