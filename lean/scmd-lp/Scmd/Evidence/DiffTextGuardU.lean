import Core.Core
import Scmd.Verify
import Scmd.Evidence.DiffCommon
import Scmd.Evidence.DiffTextGuard

/-!
# Evidence.DiffTextGuardU — the text guard the verifier MODEL reads, `textGuardU U`, replayed two-sided (#22)

`Scmd.Evidence.DiffTextGuard` replays the ASCII instance (`textGuard = textGuardU asciiClass`) one-sided: it is
evidence that the ASCII guard refuses at least what Python refuses (`textGuardRefinesClaim`), and nothing about the
instance the verifier model reads, `Scmd.Verify.textGuardU W.uclass`. This file is that instance's link.

**The class instance.** `UClass` is a parameter constrained only on ASCII. Python's own classes are a TABLE here
(`Table`): the inclusive code-point ranges over U+0080..U+10FFFF on which `re.fullmatch(r"\w", ch)`,
`re.fullmatch(r"\d", ch)` and `ch.isdigit()` hold, dumped by `tools/evidence/uclass_table.py` from the interpreter
that ran `diff_textguard.py` (node1's `~/miniconda3/envs/scmd`, CPython 3.13.14, Unicode 15.1.0; `tablePath`). On
ASCII the instance is the ASCII classes BY CONSTRUCTION (`Table.uclass`), which is what `UClass.ascii` asks; the
script asserts Python agrees there. The table is the External's data, not a transcription of the Unicode database.

**The External** is the same as #22's: Python's `scmd.lean.v5e_verify.text_guard` (identical at `47b70ba`:239 and
`v6/wp-o-s50pkg @ 590cf20`:483), one text in, the first forbidden token or `None` out, reached by
`tools/evidence/diff_textguard.py`; the log is the same 2,694,712-text `textguard/obs.tsv`.

**The model** is `textGuardU T.uclass`, and the tolerance is TWO-SIDED and exact: the predicted answer must EQUAL the
observed one (the token, or `none`). So the link says Python's guard IS `textGuardU` at Python's classes, on every
text (`guard_of_link`) — the converse of the ASCII link's one-sided refinement, and the instance the verifier model
uses (`Scmd.Verify.Semantics.uclass`).

**The link** (`GuardLinkU T`) is a premise; its status is computed by `Smoke/DiffTextGuardU.lean` from the log and
the table. What it does not cover: `searchTacticU` (the search scan, ruling #20) is not replayed by any log, and the
table is pinned to one interpreter's Unicode version — a verifier run under another Python reads other classes.

No Mathlib, no `import Lean`.
-/

namespace Scmd.Evidence.DiffTextGuardU
open Scmd.Verify

/-- Inclusive code-point ranges, sorted and disjoint (as the dumper writes them). -/
abbrev Ranges := Array (Nat × Nat)

/-- Binary search for `n` among the ranges `[lo, hi)` of the array; fuel bounds the depth. -/
def memAux (rs : Ranges) (n : Nat) : Nat → Nat → Nat → Bool
  | 0, _, _ => false
  | fuel + 1, lo, hi =>
    if lo < hi then
      let mid := (lo + hi) / 2
      match rs[mid]? with
      | none => false
      | some (a, b) => if n < a then memAux rs n fuel lo mid else if b < n then memAux rs n fuel (mid + 1) hi else true
    else false

/-- `n` lies in one of the ranges (64 levels: any array of fewer than 2⁶⁴ ranges). -/
def mem (rs : Ranges) (n : Nat) : Bool := memAux rs n 64 0 rs.size

/-- Python's three classes off ASCII. -/
structure Table where
  word : Ranges
  digit : Ranges
  isdigit : Ranges
  deriving Repr, Inhabited

/-- **The class instance of a table**: ASCII is fixed to `UClass.ascii`'s classes, every other character reads the
table. -/
def Table.uclass (T : Table) : UClass where
  word c := if c.toNat < 128 then c.isAlphanum || c == '_' else mem T.word c.toNat
  digit c := if c.toNat < 128 then c.isDigit else mem T.digit c.toNat
  isdigit c := if c.toNat < 128 then c.isDigit else mem T.isdigit c.toNat
  ascii := by intro c h; simp [h]

/-- Parse a hexadecimal numeral. -/
def hexNat (s : String) : Option Nat :=
  if s.isEmpty then none else
    s.toList.foldlM (fun acc c => (Scmd.Evidence.hexVal c).map (fun v => 16 * acc + v)) 0

/-- One table line: `w|d|i <lo hex> <hi hex>`; comments (`#`) and blank lines carry nothing. -/
def parseRange (l : String) : Option (Option (Char × Nat × Nat)) :=
  if l.isEmpty || l.startsWith "#" then some none else
    match l.splitOn " " with
    | [k, a, b] => do
      let lo ← hexNat a
      let hi ← hexNat b
      match k with
      | "w" => pure (some ('w', lo, hi))
      | "d" => pure (some ('d', lo, hi))
      | "i" => pure (some ('i', lo, hi))
      | _ => none
    | _ => none

/-- The table file's text: `none` on any malformed line, or a range out of order (`lo > hi`, or not after the previous
range of its class). -/
def parseTable (text : String) : Option Table := do
  let ls := text.splitOn "\n"
  let mut T : Table := ⟨#[], #[], #[]⟩
  for l in ls do
    match ← parseRange l with
    | none => pure ()
    | some (k, lo, hi) =>
      if hi < lo then none
      let rs := if k == 'w' then T.word else if k == 'd' then T.digit else T.isdigit
      if let some (_, h) := rs.back? then if lo ≤ h then none
      let rs := rs.push (lo, hi)
      T := if k == 'w' then { T with word := rs } else if k == 'd' then { T with digit := rs } else { T with isdigit := rs }
  pure T

/-- The model: `textGuardU` at the table's classes, two-sided and exact. -/
def model (T : Table) : Core.Model DiffTextGuard.surface :=
  { MState := Unit, predict := fun _ s => textGuardU T.uclass s, next := fun _ _ => (),
    near := fun _ p o => p == o }

/-- **The link**: Python's guard answers exactly `textGuardU` at Python's classes. A premise. -/
def GuardLinkU (T : Table) (E : Core.External DiffTextGuard.surface) : Prop :=
  Core.Link E (model T) DiffTextGuard.domain (fun _ _ => True)

/-- What the link says of the External's function. Not a `…Claim` on a register: no arm's chain folds it (the chain's
#22 is the ASCII refinement, `textGuardRefinesClaim`); it is reported beside #22 (`DiffRegistry.supplementary`). -/
def GuardIsU (T : Table) (pythonGuard : String → Option String) : Prop :=
  ∀ s, pythonGuard s = textGuardU T.uclass s

/-- **The claim from the link**: Python's guard IS the model's guard at Python's classes, on every text. -/
theorem guard_of_link {T : Table} {E : Core.External DiffTextGuard.surface} (hL : GuardLinkU T E)
    (pythonGuard : String → Option String) (hE : ∀ s, ∃ st st', E.step st s (pythonGuard s) st') :
    GuardIsU T pythonGuard := by
  intro s
  obtain ⟨st, st', hst⟩ := hE s
  have ⟨hn, _⟩ := hL st () s (pythonGuard s) st' rfl trivial hst
  simp only [model, beq_iff_eq] at hn
  exact hn.symm

/-- …which, with the ASCII link's refinement, is the whole guard on an ASCII text: there both instances agree
(`textGuardU_ascii`). -/
theorem guard_ascii_of_claim {T : Table} {pythonGuard : String → Option String} (h : GuardIsU T pythonGuard)
    {s : String} (hs : asciiText s = true) : pythonGuard s = textGuard s := by
  rw [h s, textGuardU_ascii _ hs]

/-- One parsed line's class (what the streaming reader folds; the model is stateless, so its replay is a map —
`DiffTextGuard.replay_map`'s argument, verbatim). -/
def classOf (T : Table) (x : String × Option String) : Core.Class :=
  Core.classify (model T) DiffTextGuard.domain () { n := 0, input := x.1, obs := x.2 }

/-- The status a log computes. -/
def statusOf (T : Table) (xs : List (String × Option String)) : Core.Status :=
  Core.status (Core.replay (model T) DiffTextGuard.domain () (DiffTextGuard.observations xs))

theorem replay_map (T : Table) (ms : Unit) (xs : List (Core.Observation DiffTextGuard.surface)) :
    Core.replay (model T) DiffTextGuard.domain ms xs = xs.map (Core.classify (model T) DiffTextGuard.domain ()) := by
  induction xs generalizing ms with
  | nil => rfl
  | cons x xs ih => exact congrArg (List.cons _) (ih _)

/-- @mirror the dumper's output path on node1 (`$data_root/scratch/lp2-evidence`). -/
def tablePath : String := "/data/scmd/scratch/lp2-evidence/textguard/uclass.tsv"

/-- A transcribed sanity table: Greek and the mathematical alphanumerics are word characters, `٣` (U+0663) is a
digit. Enough for the sanity log below. -/
def sanityTable : Table :=
  ⟨#[(0x370, 0x3FF), (0x1D400, 0x1D7FF)], #[(0x660, 0x669)], #[(0x660, 0x669)]⟩

/-- Python's answers on five texts (run 2026-10-24, the same as `DiffTextGuard.sanity`): under Python's classes
`αsorry` is ONE token, so there is no refusal — which the ASCII guard gets wrong and this one gets right. -/
def sanity : List (String × Option String) :=
  [("by sorry", some "sorry"), ("by simp [Nat.add_comm]", none), ("exact «sorry»", some "sorry"),
   ("by decide +native", some "native"), ("αsorry", none)]

theorem sanity_status : statusOf sanityTable sanity = .corroborated := by decide

/-- The ASCII model refuses `αsorry`; Python's classes do not. -/
theorem alpha_sorry : textGuard "αsorry" = some "sorry" ∧ textGuardU sanityTable.uclass "αsorry" = none := by decide

end Scmd.Evidence.DiffTextGuardU
