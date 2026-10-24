import Lean.Data.Json
import Explore.View.Bytes
import Explore.View.Consts
import Explore.View.Splits

/-!
# Explore.View.Reader — a `scmd-view/2` directory, loaded once

Layout (`~/LeanDLLM-lp2/scmd/data/view/shard2.py:1-50`, reader `Shard2` `:266-400`):

    examples/  target, target_holes, proof, proof_holes, w, spans, d1, trefs     ragged int32
               proof_links, stmt_links      ragged, OPTIONAL (v6 `binder_links`): [first, last, binder_idx, is_binder]
               const.i64 row.i64 (ascending) module.i32 (into modules.txt) family.u8 (0 print, 1 term) alpha.b16
    universe/  ids.i64 (ascending), view, view_holes, d1, trefs, segs (start, end, family, const)  ragged
               role.u8 (0 pad … 10 other), family.u8, ncomp.i32, comp.u8 (bit 0 equations, bit 1 ctors)
    consts.jsonl  splits.json  modules.txt  manifest.json

Every array is read whole once (`IO.FS.readBinFile`) and kept as bytes: the v6 view's are ~1.5 GB.
`exampleAt` slices example `i`; `indexOfRow` maps a RELEASE row to its example by binary search over
`row.i64`; `universeOf c` finds constant `c`'s slot by binary search over `ids.i64` (Python's `u_pos`
dict). `consts.jsonl` and `splits.json` are loaded on demand (`View.consts`, `View.splits`), so a
caller that only decodes streams pays for neither.
-/

namespace Explore.View
open Lean

/-- Universe roles (`role.u8`, `scmd/data/view/roles.py`). -/
def roleNames : Array String :=
  #["pad", "target", "theorem", "definition", "inductive", "class", "ctor", "proj", "instance", "axiom", "other"]

def roleName (r : Nat) : String := (roleNames[r]?).getD s!"role{r}"

/-- One example, every field. -/
structure Example where
  i : Nat
  c : Nat
  row : Nat
  module : Nat
  moduleName : String
  family : Nat
  alpha : ByteArray
  target : Array Int
  targetHoles : Array Int
  proof : Array Int
  proofHoles : Array Int
  w : Array Int
  spans : Array Int
  d1 : Array Int
  trefs : Array Int
  stmtLinks : Array Int
  proofLinks : Array Int
  deriving Inhabited

/-- One universe entry (a constant a slot may show). -/
structure UEntry where
  pos : Nat
  c : Nat
  role : Nat
  family : Nat
  ncomp : Int
  comp : Nat
  view : Array Int
  viewHoles : Array Int
  d1 : Array Int
  trefs : Array Int
  /-- `(start, end, hole_start, family, const)` per segment (`Shard2.segments`) -/
  segs : Array (Nat × Nat × Nat × Nat × Nat)
  deriving Inhabited

structure View where
  dir : System.FilePath
  manifest : Json
  n : Nat
  const : ByteArray
  row : ByteArray
  module : ByteArray
  family : ByteArray
  alpha : ByteArray
  ex : Std.HashMap String Ragged
  modules : Array String
  uIds : ByteArray
  uRole : ByteArray
  uFamily : ByteArray
  uNcomp : ByteArray
  uComp : ByteArray
  u : Std.HashMap String Ragged
  /-- `consts.jsonl`, loaded on first use -/
  constsRef : IO.Ref (Option Consts)
  splitsRef : IO.Ref (Option Splits)

/-- `shard2.EX_RAGGED` plus the optional `LINKS`. -/
def exRagged : List String := ["target", "target_holes", "proof", "proof_holes", "w", "spans", "d1", "trefs"]
def exLinks : List String := ["proof_links", "stmt_links"]
def uRagged : List String := ["view", "view_holes", "d1", "trefs", "segs"]

namespace View

/-- **Load a view directory.** Checks the format, every ragged array's length against `const.i64`
/ `ids.i64`, and that `row.i64` and `ids.i64` ascend (the binary searches rely on it). -/
def load (dir : System.FilePath) : IO View := do
  let m ← (do
    match Json.parse (← IO.FS.readFile (dir / "manifest.json")) with
    | .ok j => pure j
    | .error e => throw <| IO.userError s!"{dir}/manifest.json: {e}")
  if (m.getObjValAs? String "format").toOption != some "scmd-view/2" then
    throw <| IO.userError s!"{dir}: format is not scmd-view/2"
  let de := dir / "examples"
  let du := dir / "universe"
  let rd (p : System.FilePath) := IO.FS.readBinFile p
  let const ← rd (de / "const.i64")
  let n := count64 const
  let mut ex : Std.HashMap String Ragged := {}
  for k in exRagged do ex := ex.insert k (← Ragged.read de k)
  for k in exLinks do
    if ← (de / s!"{k}.off").pathExists then ex := ex.insert k (← Ragged.read de k)
  for (k, r) in ex.toList do
    if r.n != n then throw <| IO.userError s!"{dir}: examples/{k} has {r.n} entries, const.i64 {n}"
  let row ← rd (de / "row.i64")
  if count64 row != n || !ascending64 row then
    throw <| IO.userError s!"{dir}: row.i64 is not {n} ascending rows"
  let uIds ← rd (du / "ids.i64")
  if !ascending64 uIds then throw <| IO.userError s!"{dir}: universe/ids.i64 does not ascend"
  let mut u : Std.HashMap String Ragged := {}
  for k in uRagged do u := u.insert k (← Ragged.read du k)
  for (k, r) in u.toList do
    if r.n != count64 uIds then throw <| IO.userError s!"{dir}: universe/{k} has {r.n} entries"
  let modules := ((← IO.FS.readFile (dir / "modules.txt")).splitOn "\n").toArray
  let modules := if modules.back? == some "" then modules.pop else modules
  pure { dir, manifest := m, n, const, row, module := ← rd (de / "module.i32"),
         family := ← rd (de / "family.u8"), alpha := ← rd (de / "alpha.b16"), ex, modules,
         uIds, uRole := ← rd (du / "role.u8"), uFamily := ← rd (du / "family.u8"),
         uNcomp := ← rd (du / "ncomp.i32"), uComp := ← rd (du / "comp.u8"), u,
         constsRef := ← IO.mkRef none, splitsRef := ← IO.mkRef none }

/-- The number of universe entries. -/
def nUniverse (V : View) : Nat := count64 V.uIds

/-- Whether the view carries the v6 binder links. -/
def hasLinks (V : View) : Bool := V.ex.contains "proof_links"

private def exField (V : View) (k : String) (i : Nat) : Array Int :=
  match V.ex[k]? with
  | some r => (r.get? i).getD #[]
  | none => #[]

/-- **Example `i`**, every field (`Shard2.ex`, `.const`, `.row`, `.module`, `.family`, `.alpha`,
`.ex_links`). -/
def exampleAt (V : View) (i : Nat) : Option Example :=
  if V.n ≤ i then none else
  let mi := (int32 V.module i).toNat
  some { i, c := nat64 V.const i, row := nat64 V.row i, module := mi,
         moduleName := (V.modules[mi]?).getD "", family := byte V.family i,
         alpha := V.alpha.extract (16 * i) (16 * i + 16),
         target := V.exField "target" i, targetHoles := V.exField "target_holes" i,
         proof := V.exField "proof" i, proofHoles := V.exField "proof_holes" i,
         w := V.exField "w" i, spans := V.exField "spans" i, d1 := V.exField "d1" i,
         trefs := V.exField "trefs" i, stmtLinks := V.exField "stmt_links" i,
         proofLinks := V.exField "proof_links" i }

/-- The example of release row `row`: binary search over the ascending `row.i64`. -/
def indexOfRow (V : View) (row : Nat) : Option Nat := search64 V.row row

/-- Constant `c`'s universe position: binary search over the ascending `ids.i64`. -/
def universePos (V : View) (c : Nat) : Option Nat := search64 V.uIds c

/-- Constant `c`'s universe entry, segments decoded (`Shard2.u`, `.segments`, `.role_of`). -/
def universeOf (V : View) (c : Nat) : Option UEntry := do
  let j ← V.universePos c
  let get (k : String) : Array Int := match V.u[k]? with
    | some r => (r.get? j).getD #[]
    | none => #[]
  let view := get "view"
  -- holes before each position, so a segment knows its first hole
  let mut before : Array Nat := Array.mkEmpty (view.size + 1)
  let mut h := 0
  for x in view do
    before := before.push h
    if x == -1 then h := h + 1
  before := before.push h
  let segs := (chunks (get "segs") 4).map fun q =>
    let s := q[0]!.toNat
    (s, q[1]!.toNat, (before[s]?).getD h, q[2]!.toNat, q[3]!.toNat)
  pure { pos := j, c, role := byte V.uRole j, family := byte V.uFamily j,
         ncomp := int32 V.uNcomp j, comp := byte V.uComp j, view, viewHoles := get "view_holes",
         d1 := get "d1", trefs := get "trefs", segs }

/-- `consts.jsonl`, loaded once. -/
def consts (V : View) : IO Consts := do
  if let some T := ← V.constsRef.get then return T
  let (T, _) ← Consts.load (V.dir / "consts.jsonl")
  V.constsRef.set (some T)
  return T

/-- `splits.json`, loaded once. -/
def splits (V : View) : IO Splits := do
  if let some S := ← V.splitsRef.get then return S
  let S ← Splits.load (V.dir / "splits.json")
  V.splitsRef.set (some S)
  return S

end View

/-- The 16-byte statement digest as hex. -/
def hex (b : ByteArray) : String :=
  let d := "0123456789abcdef".toList.toArray
  String.ofList (b.toList.foldr (fun x acc => d[(x.toNat / 16)]! :: d[(x.toNat % 16)]! :: acc) [])

end Explore.View
