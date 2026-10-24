import Core.Core

/-!
# Evidence.DiffCommon — the byte-level helpers the differential replay logs are read with

The differential harnesses (`tools/evidence/diff_*.py`) write their replay logs as plain text lines under
`$data_root/scratch/lp2-evidence/<harness>/`, with every free-form string HEX-ENCODED (its UTF-8 bytes, two
lowercase hex digits each), so a line is always printable ASCII and a tab or a newline inside a proof text cannot
break the format. Integers are decimal; a list of integers is comma-separated (empty for `[]`); a list of lists is
`;`-separated lists. Nothing here parses JSON: the readers are Init-only, so a file under `Scmd/` that is not an
`Observable.lean` can state an `Observable.read` (no `import Lean`, no Mathlib).

These helpers are the trusted half of every `read` below: a mistake here is a mis-read, which shows up as a
refutation (a corroboration needs the parsed value to EQUAL the prediction), never as a silent pass.
-/

namespace Scmd.Evidence

/-- One hex digit's value. -/
def hexVal (c : Char) : Option Nat :=
  if '0' ≤ c ∧ c ≤ '9' then some (c.toNat - '0'.toNat)
  else if 'a' ≤ c ∧ c ≤ 'f' then some (c.toNat - 'a'.toNat + 10)
  else if 'A' ≤ c ∧ c ≤ 'F' then some (c.toNat - 'A'.toNat + 10)
  else none

/-- Hex pairs to bytes. -/
def hexBytes : List Char → Option (List UInt8)
  | [] => some []
  | a :: b :: t => do
    let x ← hexVal a
    let y ← hexVal b
    let r ← hexBytes t
    pure (UInt8.ofNat (16 * x + y) :: r)
  | [_] => none

/-- A hex-encoded UTF-8 string (`-` stands for `none`). -/
def unhex (s : String) : Option String := do
  let bs ← hexBytes s.toList
  String.fromUTF8? ⟨bs.toArray⟩

/-- A decimal natural. -/
def natOf (s : String) : Option Nat := s.toNat?

/-- A decimal integer, `-` allowed. -/
def intOf (s : String) : Option Int := s.toInt?

/-- A comma-separated list of naturals (`""` is `[]`). -/
def natsOf (s : String) : Option (List Nat) :=
  if s.isEmpty then some [] else (s.splitOn ",").mapM natOf

/-- A comma-separated list of integers. -/
def intsOf (s : String) : Option (List Int) :=
  if s.isEmpty then some [] else (s.splitOn ",").mapM intOf

/-- A `;`-separated list of comma-separated lists (`"_"` is `[]`, so that `[[]]` is `""`). -/
def natss (s : String) : Option (List (List Nat)) :=
  if s == "_" then some [] else (s.splitOn ";").mapM natsOf

/-- A `0`/`1` list (`""` is `[]`). -/
def boolsOf (s : String) : Option (List Bool) :=
  if s.isEmpty then some [] else (s.splitOn ",").mapM (fun t =>
    if t == "1" then some true else if t == "0" then some false else none)

/-- A `;`-separated list of `0`/`1` lists. -/
def boolss (s : String) : Option (List (List Bool)) :=
  if s == "_" then some [] else (s.splitOn ";").mapM boolsOf

/-- `;`-separated lists of `|`-separated lists of comma-separated naturals (a batch's `premise`). -/
def natsss (s : String) : Option (List (List (List Nat))) :=
  if s == "_" then some [] else (s.splitOn ";").mapM (fun r =>
    if r == "_" then some [] else (r.splitOn "|").mapM natsOf)

/-- `;`-separated lists of comma-separated integers. -/
def intss (s : String) : Option (List (List Int)) :=
  if s == "_" then some [] else (s.splitOn ";").mapM intsOf

/-- The lines of a log file's bytes, `#` comments and blank lines dropped. -/
def logLines (bs : ByteArray) : Option (List String) := do
  let s ← String.fromUTF8? bs
  pure ((s.splitOn "\n").filter (fun l => !l.isEmpty && !l.startsWith "#"))

/-- A tab-separated line's fields. -/
def fields (l : String) : List String := l.splitOn "\t"

/-- A replay's tally: how many observations corroborated, refuted, fell outside the domain. -/
structure Tally where
  corroborating : Nat
  refuting : Nat
  outOfDomain : Nat
  deriving Repr, DecidableEq

def tallyOf (cs : List Core.Class) : Tally :=
  { corroborating := cs.count .corroborating, refuting := cs.count .refuting,
    outOfDomain := cs.count .outOfDomain }

/-- One more class in the tally. -/
def Tally.add (t : Tally) : Core.Class → Tally
  | .corroborating => { t with corroborating := t.corroborating + 1 }
  | .refuting => { t with refuting := t.refuting + 1 }
  | .outOfDomain => { t with outOfDomain := t.outOfDomain + 1 }

def Tally.zero : Tally := ⟨0, 0, 0⟩

/-- The status a tally determines: `Core.status` reads membership only. -/
def Tally.status (t : Tally) : Core.Status :=
  if 0 < t.refuting then .refuted else if 0 < t.corroborating then .corroborated else .untested

/-- The tally of a class list, accumulated left to right (what a streaming reader computes). -/
theorem tallyOf_foldl (cs : List Core.Class) (t : Tally) :
    cs.foldl Tally.add t = { corroborating := t.corroborating + (tallyOf cs).corroborating,
                             refuting := t.refuting + (tallyOf cs).refuting,
                             outOfDomain := t.outOfDomain + (tallyOf cs).outOfDomain } := by
  induction cs generalizing t with
  | nil => simp [tallyOf]
  | cons c cs ih =>
    rw [List.foldl_cons, ih]
    cases c <;> simp [Tally.add, tallyOf] <;> omega

/-- **`Core.status` is the tally's status**: a reader that only counts computes the link's status. -/
theorem status_tally (cs : List Core.Class) : Core.status cs = (tallyOf cs).status := by
  unfold Core.status Tally.status tallyOf
  simp only [List.count_pos_iff]

/-- A streaming reader's status equals `Core.status` of the classes it folded. -/
theorem status_foldl (cs : List Core.Class) : (cs.foldl Tally.add Tally.zero).status = Core.status cs := by
  rw [status_tally, tallyOf_foldl]
  simp [Tally.zero]

/-- The indices of the refuting observations (the first few are what a reader prints). -/
def refutingAt (cs : List Core.Class) : List Nat :=
  ((cs.zip (List.range cs.length)).filter (fun p => p.1 == .refuting)).map Prod.snd

end Scmd.Evidence
