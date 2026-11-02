import Lean.Data.Json
import Std.Sync.Mutex
import Std.Data.HashMap
import Explore.Db
import Explore.Api.Json
import Explore.Oracle.Refs
import Explore.Api.Context
import Explore.Api.SearchMem

/-! # Explore.Api.Release — `/api/row`, `/api/const`, `/api/search` over the explorer index

One `Explore.Db` per release index (`<data>/<id>.sqlite`, opened read-only on first use: `v6b`, `b5`, …).
A row page is assembled from the index's verbatim lines: `rows.jsonl` (the DAG row), `text/rows.jsonl` (the
served text), `text/renders.jsonl` (the statement render with its spans, and the signature), the module's
`text/src/<M>.lean` and its `text/modules/<M>.jsonl` `decl` record (the declaration's span and regions, in
code points), `sufficiency.jsonl` and `exclusions.jsonl`; every constant id is named through `consts`. -/

open Lean Explore.Db

namespace Explore.Api

structure Releases where
  dataDir : System.FilePath
  dbs : Std.Mutex (Std.HashMap String (Except String Db))
  /-- module ↦ (c ↦ decl record), the last few modules read -/
  decls : Std.Mutex (Array (String × Std.HashMap Nat Json))
  /-- the in-memory substring stage of the search, per release (used only with `memSearch`) -/
  mem : SearchMem
  /-- `true`: the substring stage runs in memory (`Explore.Api.SearchMem`); `false` (default): the index's
  own trigram stage (`Explore.Db.searchNames`) -/
  memSearch : Bool := false

def Releases.new (dataDir : System.FilePath) (memSearch : Bool := false) : IO Releases := do
  return { dataDir, dbs := ← Std.Mutex.new {}, decls := ← Std.Mutex.new #[], mem := ← SearchMem.new, memSearch }

/-- Release index ids present in the data directory (`<id>.sqlite`). -/
def Releases.ids (R : Releases) : IO (Array String) := do
  let ents ← try R.dataDir.readDir catch _ => pure #[]
  return (ents.filterMap fun e =>
    if e.fileName.endsWith ".sqlite" then some (e.fileName.dropEnd 7).toString else none).qsort (· < ·)

/-- Accept a few aliases: `v6`, `v6a` ↦ `v6b` (row ordinals and const ids agree); `v5e` ↦ `b5`. -/
def canonical (ds : String) : String :=
  match ds with
  | "v6" | "v6a" => "v6b"
  | "v5e" | "v5" | "s43f" => "b5"
  | d => d

def Releases.get (R : Releases) (ds : String) : IO (Except String Db) := do
  let ds := canonical ds
  R.dbs.atomically do
    match (← MonadState.get).get? ds with
    | some (.ok d) => return .ok d
    | _ =>
      let p := R.dataDir / s!"{ds}.sqlite"
      let r ← try pure (Except.ok (← openDb p)) catch e => pure (.error (toString e))
      if r matches .ok _ then modify (·.insert ds r)
      return r

def parseJ (s : String) : Json := (Json.parse s).toOption.getD .null

def withDb (R : Releases) (ds : String) (k : Db → IO Ans) : IO Ans := do
  match ← R.get ds with
  | .ok d => k d
  | .error e =>
    let prog := R.dataDir / s!"{canonical ds}.sqlite.progress.json"
    let p ← if ← prog.pathExists then pure s!" (index build: {(← IO.FS.readFile prog).trimAscii})" else pure ""
    return .error (503, s!"release index {canonical ds}: {e}{p}")

/-- Names for many ids at once. -/
def namesOf (db : Db) (cs : Array Nat) : IO (Std.HashMap Nat ConstInfo) := do
  let infos ← constInfos db cs
  let mut m : Std.HashMap Nat ConstInfo := {}
  for h : i in [0:cs.size] do
    if let some k := infos[i]! then m := m.insert cs[i] k
  return m

def cJ (m : Std.HashMap Nat ConstInfo) (c : Nat) (extra : List (String × Json) := []) : Json :=
  let k := m.get? c
  Json.mkObj ([("c", jnat c), ("name", optJ (k.map ConstInfo.display)), ("kind", optJ (k.bind (·.kind))),
    ("role", optJ (k.bind (·.role))), ("module", optJ (k.bind (·.module)))] ++ extra)

def idsOf (j : Json) (k : String) : Array Nat := (arrD j k).filterMap (·.getNat?.toOption)

/-- `[[cid, arity], …]` pairs (the release's `equations` field): the constant id and its arity. A bare
scalar element is read as `(cid, 0)` so a flat array degrades rather than vanishing. -/
def pairsOf (j : Json) (k : String) : Array (Nat × Nat) := (arrD j k).filterMap fun e =>
  match e.getArr?.toOption with
  | some a => (a[0]?.bind (·.getNat?.toOption)).map fun c => (c, (a[1]?.bind (·.getNat?.toOption)).getD 0)
  | none => e.getNat?.toOption.map (·, 0)

/-- A render line `{text, spans:[[s,e,kind,cid|null,pos]], locals, status, …}` with names on its spans. -/
def renderJ (db : Db) (line : Option String) : IO Json := do
  let some l := line | return .null
  let j := parseJ l
  let spans := arrD j "spans"
  let ids := spans.filterMap fun s => match s.getArr?.toOption with
    | some a => if a.size > 3 then a[3]!.getNat?.toOption else none
    | none => none
  let m ← namesOf db ids
  let sp := spans.filterMap fun s => do
    let a ← s.getArr?.toOption
    if a.size < 3 then none
    let c := if a.size > 3 then a[3]!.getNat?.toOption else none
    pure <| Json.mkObj [("s", a[0]!), ("e", a[1]!), ("kind", a[2]!), ("c", optJ c),
      ("name", optJ (c.bind fun c => (m.get? c).map ConstInfo.display)), ("pos", if a.size > 4 then a[4]! else .null)]
  return Json.mkObj [("text", (field? j "text").getD .null), ("spans", .arr sp), ("status", (field? j "status").getD .null),
    ("level", (field? j "level").getD .null), ("form", (field? j "form").getD .null), ("locals", (field? j "locals").getD .null),
    ("err", (field? j "err").getD .null), ("tries", (field? j "tries").getD .null)]

/-- The `decl` record of constant `c` in `text/modules/<module>.jsonl` (cached per module). -/
def Releases.declOf (R : Releases) (db : Db) (module : String) (c : Nat) : IO Json := do
  let key := s!"{db.path}|{module}"
  let cached : Array (String × Std.HashMap Nat Json) ← R.decls.atomically MonadState.get
  if let some (_, m) := cached.find? (·.1 == key) then
    return (m.get? c).getD .null
  let some mf ← moduleFiles db module | return .null
  let some p := mf.modulesJsonlPath | return .null
  if !(← System.FilePath.pathExists p) then return .null
  let mut m : Std.HashMap Nat Json := {}
  for l in (← IO.FS.lines p) do
    if (l.splitOn "\"t\":\"decl\"").length < 2 then continue
    let j := parseJ l
    for k in idsOf j "consts" do
      m := m.insert k (Json.mkObj [("s", (field? j "s").getD .null), ("e", (field? j "e").getD .null),
        ("kind", (field? j "kind").getD .null), ("regions", (field? j "regions").getD .null),
        ("after_colon", (field? j "after_colon").getD .null), ("consts", (field? j "consts").getD .null)])
  R.decls.atomically (modify fun xs =>
    let xs := if xs.size ≥ 8 then xs.extract 1 xs.size else xs
    xs.push (key, m))
  return (m.get? c).getD .null

def rowJson (R : Releases) (ds : String) (row : Nat) : IO Ans := withDb R ds fun db => do
  let some l ← rowLine db row | return .error (404, s!"row {row}: no such row in {canonical ds}")
  let j := parseJ l
  let c := (nat? j "const").getD 0
  let t := parseJ ((← textRowLine db row).getD "null")
  let form := strD t "stmt" "stmt"
  let refs := arrD j "references"
  let refIds := refs.filterMap fun r => (r.getArr?.toOption).bind fun a => a[0]?.bind (·.getNat?.toOption)
  let prem := idsOf j "premises"
  let voc := idsOf j "vocabulary"
  let eqs := pairsOf j "equations"    -- [[cid, arity], …], not a flat id array
  let unf := idsOf j "unfolds"
  let amb := idsOf j "ambient"
  let m ← namesOf db (#[c] ++ prem ++ refIds ++ voc ++ eqs.map (·.1) ++ unf ++ amb)
  let k := m.get? c
  let name := strD j "name" ((k.map ConstInfo.display).getD "")
  let module := strD j "module" ((k.bind (·.module)).getD "")
  let stmt ← renderJ db (← render db c form)
  let sig ← if form == "sig" then pure Json.null else renderJ db (← render db c "sig")
  let src ← moduleSrcText db module
  let decl ← R.declOf db module c
  let suff := (← sufficiencyLine db name).map parseJ
  let excl := (← exclusionLine db c).map parseJ
  let view ← viewIndexOfRow db row
  let refsJ := refs.filterMap fun r => do
    let a ← r.getArr?.toOption
    let rc ← a[0]?.bind (·.getNat?.toOption)
    pure <| (cJ m rc [("side", (a[2]?).getD .null), ("const_role", optJ ((m.get? rc).bind (·.role)))]).setObjVal! "role" ((a[1]?).getD .null)
  return .ok <| Json.mkObj [
    ("ds", .str (canonical ds)), ("row", jnat row), ("c", jnat c), ("name", .str name), ("module", .str module),
    ("kind", optJ (k.bind (·.kind))), ("role", optJ (k.bind (·.role))), ("package", optJ (k.bind (·.package))),
    ("status", (field? t "status").getD .null), ("check", (field? t "check").getD .null),
    ("statement", stmt.mergeObj (Json.mkObj [("form", .str form)])), ("sig", sig),
    ("proof", Json.mkObj [("text", (field? t "proof").getD .null), ("dag", (field? j "proof").getD .null),
      ("locals", (field? t "proof_locals").getD .null)]),
    ("text_row", Json.mkObj [("renamed", (field? t "renamed").getD .null), ("stmt_locals", (field? t "stmt_locals").getD .null),
      ("after_colon", (field? t "after_colon").getD .null), ("raw", (field? t "raw").getD .null), ("tags", (field? t "tags").getD .null)]),
    ("source", Json.mkObj [("module", .str module), ("text", optJ src), ("decl", decl)]),
    ("premises", .arr (prem.map (cJ m ·))), ("references", .arr refsJ),
    ("vocabulary", .arr (voc.map (cJ m ·))),
    ("equations", .arr (eqs.map fun (c, ar) => cJ m c [("arity", jnat ar)])), ("unfolds", .arr (unf.map (cJ m ·))),
    ("ambient", .arr (amb.map (cJ m ·))), ("ambient_count", jnat amb.size),
    ("axioms", (field? j "axioms").getD .null), ("sufficiency", optJ suff), ("exclusion", optJ excl),
    ("view", optJ view), ("flags", (field? j "flags").getD .null), ("sizes", (field? j "sizes").getD .null),
    ("statement_dag", (field? j "statement").getD .null)]

def constJson (R : Releases) (ds : String) (c : Nat) : IO Ans := withDb R ds fun db => do
  let some k ← constInfo db c | return .error (404, s!"const {c}: no such constant in {canonical ds}")
  let raw := (← constLine db c).map parseJ
  let stmt ← match ← render db c "sig" with
    | some l => renderJ db (some l)
    | none => renderJ db (← render db c "stmt")
  let row ← rowOfConst db c
  let u ← viewUniverse db c
  let vc ← viewConst db c
  let vis ← viewIndicesOfConst db c
  let split ← viewSplit db c
  let excl := (← exclusionLine db c).map parseJ
  return .ok <| Json.mkObj [
    ("ds", .str (canonical ds)), ("c", jnat c), ("name", .str k.display), ("full_name", .str k.name),
    ("kind", optJ k.kind), ("role", optJ k.role), ("module", optJ k.module), ("package", optJ k.package),
    ("zone", optJ k.zone), ("statement", stmt), ("row", optJ row),
    ("view_universe", optJ (u.map (·.pos))), ("universe", optJ (u.map toJson)),
    ("view_const", optJ (vc.map toJson)), ("view_examples", .arr (vis.map jnat)),
    ("split", optJ (split.map parseJ)), ("exclusion", optJ excl), ("ambient", .bool (← isAmbient db c)),
    ("raw", optJ raw)]

def searchJson (R : Releases) (ds q : String) (limit : Nat) (kind : Option String) (inView : Option Bool) : IO Ans :=
  withDb R ds fun db => do
    if R.memSearch then
      let j ← searchFast R.mem (canonical ds) db q limit kind inView
      if let some e := str? j "error" then return .error (503, e)
      return .ok (j.setObjVal! "ds" (.str (canonical ds)))
    let t0 ← IO.monoMsNow
    let hits ← searchNames db q { limit, kind, inView }
    return .ok <| Json.mkObj [("q", .str q), ("results", .arr (hits.map toJson)), ("n", jnat hits.size),
      ("ms", jnat ((← IO.monoMsNow) - t0)), ("ds", .str (canonical ds))]

/-- Load a release's in-memory name index (for the search's substring stage). -/
def Releases.preloadSearch (R : Releases) (ds : String) : IO Unit := do
  if !R.memSearch then return
  match ← R.get ds with
  | .ok db => let _ ← R.mem.get (canonical ds) db; pure ()
  | .error _ => pure ()

/-- A release constant's name parts, for the citation check (`consts.name` as a dotted name). -/
def nameOfConst (R : Releases) (ds : String) (c : Nat) : IO (Option Explore.Oracle.VName) := do
  match ← R.get ds with
  | .ok db => return (← constInfo db c).map fun k => Explore.Oracle.nameOfString k.display
  | .error _ => return none

/-- Many names at once. -/
def namesOfConsts (R : Releases) (ds : String) (cs : Array Nat) : IO (Array (Option Explore.Oracle.VName)) := do
  match ← R.get ds with
  | .ok db => return (← constInfos db cs).map (·.map fun k => Explore.Oracle.nameOfString k.display)
  | .error _ => return cs.map fun _ => none

def Releases.status (R : Releases) : IO Json := do
  let mut out := #[]
  let mut ready := false
  for id in ← R.ids do
    let prog := R.dataDir / s!"{id}.sqlite.progress.json"
    let pj ← if ← prog.pathExists then pure (parseJ (← IO.FS.readFile prog)) else pure .null
    let r := (bool? pj "ready").getD true
    if r then ready := true
    out := out.push (Json.mkObj [("id", .str id), ("ready", .bool r), ("progress", pj)])
  -- indexes still building (only a progress file)
  let ents ← try R.dataDir.readDir catch _ => pure #[]
  for e in ents do
    if e.fileName.endsWith ".sqlite.progress.json" then
      let id := (e.fileName.dropEnd 21).toString
      if !(out.any fun j => str? j "id" == some id) then
        out := out.push (Json.mkObj [("id", .str id), ("ready", .bool false), ("progress", parseJ (← IO.FS.readFile e.path))])
  return Json.mkObj [("ready", .bool ready), ("progress", .arr out)]

def Releases.datasets (R : Releases) : IO (Array Json) := do
  let mut out := #[]
  for id in ← R.ids do
    match ← R.get id with
    | .ok db =>
      let rel ← meta? db "release_dir"
      let view ← meta? db "view_dir"
      let counts ← Explore.Db.counts db
      out := out.push <| Json.mkObj [("id", .str id), ("label", .str s!"{id}: {rel.getD "?"}"), ("release", optJ rel),
        ("view", optJ view), ("database_id", .str db.releaseId), ("has_view", .bool db.hasView),
        ("counts", Json.mkObj (counts.toList.map fun (k, v) => (k, jnat v))),
        ("helper", .str (if id.startsWith "b5" || id.startsWith "v5" then "v5e" else "v6"))]
    | .error e => out := out.push (Json.mkObj [("id", .str id), ("error", .str e)])
  return out

end Explore.Api
