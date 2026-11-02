import Lean.Data.Json
import Std.Sync.Mutex
import Std.Data.HashMap
import Explore.Api.Json
import Explore.Helper.Client
import Explore.Oracle.Pool
import Explore.Oracle.Refs
import Explore.Draws.Datasets

/-! # Explore.Api.Context — what every route reads: the backends, the helpers, the pool, the draw store

`Backends` is the read API over the release index and the view (row, constant, search, view example), as
functions, so the routes do not depend on how the index is stored; `Explore.Main` fills it from the index
owner's `Explore.Db` and the view owner's `Explore.View`. A missing backend answers 503 with a reason. -/

open Lean

namespace Explore.Api

/-- An answer or an HTTP error `(status, message)`. -/
abbrev Ans := Except (Nat × String) Json

structure Backends where
  /-- `GET /api/row/<row>?ds=` -/
  row : String → Nat → IO Ans := fun _ _ => pure (.error (503, "the release index is not loaded"))
  /-- `GET /api/const/<c>?ds=` -/
  const : String → Nat → IO Ans := fun _ _ => pure (.error (503, "the release index is not loaded"))
  /-- `GET /api/search?q=&limit=&kind=&in_view=&ds=` -/
  search : String → String → Nat → Option String → Option Bool → IO Ans :=
    fun _ _ _ _ _ => pure (.error (503, "the release index is not loaded"))
  /-- `GET /api/view/<i>?ds=` -/
  view : String → Nat → IO Ans := fun _ _ => pure (.error (503, "the view is not loaded"))
  /-- a release row's view example, if the view serves it -/
  viewOfRow : String → Nat → IO (Option Nat) := fun _ _ => pure none
  /-- `/api/status`'s `index` -/
  indexStatus : IO Json := pure (Json.mkObj [("ready", .bool false), ("progress", .null)])
  /-- `/api/status`'s `datasets` -/
  datasets : IO (Array Json) := pure #[]
  /-- a release constant's name (`[[kind, part], …]` as `Scmd.Verify.Name`) -/
  nameOf : String → Nat → IO (Option Explore.Oracle.VName) := fun _ _ => pure none
  /-- many names at once (one prepared statement) -/
  namesOf : String → Array Nat → IO (Array (Option Explore.Oracle.VName)) := fun _ cs => pure (cs.map fun _ => none)

structure Ctx where
  backends : Backends
  /-- one Python helper per helper dataset (`v6`, `v5e`), spawned on first use -/
  helpers : Std.Mutex (Std.HashMap String Explore.Helper.Client)
  helperCfg : String → Explore.Helper.Config
  pool : Explore.Oracle.Pool
  draws : Explore.Draws.Store
  dataDir : System.FilePath
  webDir : System.FilePath
  surfaceFile : System.FilePath
  startedMs : Nat
  /-- assemble answers kept for verification (`(ds, arm, row)` ↦ answer), small LRU -/
  asmCache : Std.Mutex (Array (String × Json))
  defaultDs : String := "v6"

def Ctx.helper (c : Ctx) (ds : String) : IO Explore.Helper.Client := do
  c.helpers.atomically do
    match (← get).get? ds with
    | some h => return h
    | none =>
      let h ← Explore.Helper.Client.new (c.helperCfg ds)
      modify (·.insert ds h)
      return h

/-- The helper dataset of an explorer dataset id / arm (`v6b`, `v6a`, `v6` ↦ `v6`; `v5e`, `b5` and the v5e
arms ↦ `v5e`). -/
def helperDs (ds : String) (arm : Option String) : String :=
  let d := ds.toLower
  if d.startsWith "v5" || d == "b5" || d.startsWith "s43" then "v5e"
  else match arm with
    | some a => if a == "none" || a == "lean_core" || a == "top100" || (a.splitOn "v5e").length > 1 then "v5e" else "v6"
    | none => "v6"

/-- Call a helper op, mapping a helper `{"error"}` to a 502. -/
def Ctx.callHelper (c : Ctx) (ds op : String) (params : Json) (timeoutMs? : Option Nat := none) : IO Ans := do
  let h ← c.helper ds
  let j ← h.call op params timeoutMs?
  match str? j "error" with
  | some e => return .error (if (e.splitOn "OpError").length > 1 || (e.splitOn "not served").length > 1 then 400 else 502, e)
  | none => return .ok j

def Ctx.asmCached (c : Ctx) (key : String) : IO (Option Json) :=
  c.asmCache.atomically (return ((← get).find? (·.1 == key)).map (·.2))

def Ctx.asmPut (c : Ctx) (key : String) (j : Json) : IO Unit :=
  c.asmCache.atomically (modify fun xs =>
    let xs := xs.filter (·.1 != key)
    let xs := if xs.size ≥ 256 then xs.extract 1 xs.size else xs
    xs.push (key, j))

end Explore.Api
