import Lean.Data.Json

/-!
# Explore.View.Consts — a view's `consts.jsonl`, held as a compact sorted table

`consts.jsonl` (`scmd-view/2`): one line per constant any hole or slot names,
`{"c", "kind", "module", "name", "package", "role", "uid"}`, ascending in `c` (1,029,308 lines,
288 MB for the v6 view). `name` is the constant's display name (`Scmdb5Layer.name`: a private
constant by its user name). Held as parallel arrays sorted by `c` with `module`/`package`/`kind`
interned, looked up by binary search; a file that is not ascending is sorted at load.

The explorer index (`Explore.Db`) may hold the same table in SQLite; this one is the view's own and
needs nothing built first.
-/

namespace Explore.View
open Lean

/-- One constant's record. -/
structure ConstInfo where
  c : Nat
  name : String
  kind : String
  module : String
  package : String
  role : Nat
  uid : String
  deriving Inhabited, Repr

/-- The table. -/
structure Consts where
  cs : Array Nat := #[]
  names : Array String := #[]
  kind : Array UInt16 := #[]
  module : Array UInt32 := #[]
  package : Array UInt16 := #[]
  role : ByteArray := .empty
  uid : Array String := #[]
  /-- interned strings: kinds, modules, packages -/
  kinds : Array String := #[]
  modules : Array String := #[]
  packages : Array String := #[]
  deriving Inhabited

namespace Consts

def size (T : Consts) : Nat := T.cs.size

/-- The index of constant `c`. -/
def find? (T : Consts) (c : Nat) : Option Nat := Id.run do
  let mut lo := 0
  let mut hi := T.cs.size
  while lo < hi do
    let mid := (lo + hi) / 2
    let v := T.cs[mid]!
    if v < c then lo := mid + 1
    else if c < v then hi := mid
    else return some mid
  return none

/-- Constant `c`'s display name. -/
def name? (T : Consts) (c : Nat) : Option String := (T.find? c).map (T.names[·]!)

/-- Constant `c`'s record. -/
def get? (T : Consts) (c : Nat) : Option ConstInfo := do
  let k ← T.find? c
  pure { c, name := T.names[k]!, kind := T.kinds[T.kind[k]!.toNat]!,
         module := T.modules[T.module[k]!.toNat]!, package := T.packages[T.package[k]!.toNat]!,
         role := (T.role.get! k).toNat, uid := T.uid[k]! }

def ConstInfo.toJson (r : ConstInfo) : Json :=
  Json.mkObj [("c", r.c), ("name", r.name), ("kind", r.kind), ("module", r.module),
              ("package", r.package), ("role", r.role), ("uid", r.uid)]

private def intern (tab : Array String) (m : Std.HashMap String Nat) (s : String) :
    Array String × Std.HashMap String Nat × Nat :=
  match m[s]? with
  | some k => (tab, m, k)
  | none => (tab.push s, m.insert s tab.size, tab.size)

/-- **Load `consts.jsonl`.** Lines that do not parse, or lack `c`/`name`, are counted and skipped. -/
def load (path : System.FilePath) : IO (Consts × Nat) := do
  let s ← IO.FS.readFile path
  let mut T : Consts := {}
  let mut km : Std.HashMap String Nat := {}
  let mut mm : Std.HashMap String Nat := {}
  let mut pm : Std.HashMap String Nat := {}
  let mut role : Array UInt8 := #[]
  let mut bad := 0
  for line in s.splitOn "\n" do
    if line.isEmpty then continue
    match Json.parse line with
    | .error _ => bad := bad + 1
    | .ok j =>
      match (j.getObjValAs? Nat "c").toOption, (j.getObjValAs? String "name").toOption with
      | some c, some nm =>
        let str (k : String) := ((j.getObjValAs? String k).toOption).getD ""
        let (ks, km', ki) := intern T.kinds km (str "kind")
        let (ms, mm', mi) := intern T.modules mm (str "module")
        let (ps, pm', pi) := intern T.packages pm (str "package")
        km := km'; mm := mm'; pm := pm'
        T := { T with cs := T.cs.push c, names := T.names.push nm, kinds := ks, modules := ms,
                      packages := ps, kind := T.kind.push ki.toUInt16, module := T.module.push mi.toUInt32,
                      package := T.package.push pi.toUInt16, uid := T.uid.push (str "uid") }
        role := role.push (((j.getObjValAs? Nat "role").toOption.getD 0).toUInt8)
      | _, _ => bad := bad + 1
  T := { T with role := ⟨role⟩ }
  -- ascending in `c` (the builder writes it so); sort a permutation otherwise
  let mut sorted := true
  for k in [1:T.cs.size] do
    if T.cs[k]! ≤ T.cs[k-1]! then sorted := false; break
  if !sorted then
    let perm := ((List.range T.cs.size).toArray).qsort (fun a b => T.cs[a]! < T.cs[b]!)
    T := { T with cs := perm.map (T.cs[·]!), names := perm.map (T.names[·]!), kind := perm.map (T.kind[·]!),
                  module := perm.map (T.module[·]!), package := perm.map (T.package[·]!),
                  role := ⟨perm.map (T.role.get! ·)⟩, uid := perm.map (T.uid[·]!) }
  return (T, bad)

end Consts
end Explore.View
