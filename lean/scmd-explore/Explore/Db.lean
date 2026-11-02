import SQLite
import Lean.Data.Json
import Explore.Index.Schema

/-!
# Explore.Db — the read API over an explorer index

The server's only door into a release's big files. `openDb` opens an index built by
`scmd-explore-index` READ-ONLY (serialized threading: one connection may be shared by the server's
tasks; every call prepares its own statement, so no statement is ever shared between tasks) and
refuses a schema-version mismatch.

Lookups are by integer primary key (`rows.row`, `consts.c`, `renders.k = 2 c + [form = sig]`,
`view_rows.i`) or by a secondary index (`rows.c`, `view_rows.row`, `search.lname`/`llast`), so each is
one B-tree descent. `searchNames` runs, in order and de-duplicated: exact match, prefix of the full
lower-cased name, prefix of the last name component, then substring — driven by the query's RAREST
byte trigram's posting list (`tri`, counts in `tri_count`) and verified with `instr`, so it never scans
all 2.2 M names; a trigram no name contains answers "no substring hit" from one lookup. Queries shorter
than three bytes fall back to a limited scan.

`/data` is spinning disk: an uncached random page costs ~10–20 ms. `warm` reads the compact tables and
indexes sequentially once (the server can run it in a background task at startup) so the lookups that
fan out — a row's hundreds of reference names, search hits — are served from the page cache.

Every result that can be absent is an `Option`; nothing here throws for a missing key.
-/

namespace Explore.Db

/-- A bound parameter. -/
inductive P
  | null
  | int (i : Int)
  | text (s : String)
  deriving Inhabited

structure Db where
  conn : SQLite
  path : System.FilePath
  /-- `meta.release.database_id` (the release's database id), `""` if absent. -/
  releaseId : String
  hasView : Bool

def bindAll (st : SQLite.Stmt) (ps : Array P) : IO Unit := do
  for h : i in [0:ps.size] do
    let k := (i + 1).toInt32
    match ps[i] with
    | .null => st.bindNull k
    | .int x => st.bindInt64 k (Int64.ofInt x)
    | .text s => st.bindText k s

/-- Column `i` as text, `none` if NULL. -/
def colText? (st : SQLite.Stmt) (i : Int32) : IO (Option String) := do
  if ← st.columnNull i then return none else return some (← st.columnText i)

/-- Column `i` as a natural, `none` if NULL or negative. -/
def colNat? (st : SQLite.Stmt) (i : Int32) : IO (Option Nat) := do
  if ← st.columnNull i then return none
  let v := (← st.columnInt64 i).toInt
  return if v < 0 then none else some v.toNat

def colInt (st : SQLite.Stmt) (i : Int32) : IO Int := return (← st.columnInt64 i).toInt

/-- Every result row of `sql` mapped through `f`. -/
def queryAll {α : Type} (db : Db) (sql : String) (ps : Array P) (f : SQLite.Stmt → IO α) :
    IO (Array α) := do
  let st ← db.conn.prepare sql
  bindAll st ps
  let mut out := #[]
  while ← st.step do
    out := out.push (← f st)
  return out

/-- The first result row of `sql` mapped through `f`. -/
def queryOne {α : Type} (db : Db) (sql : String) (ps : Array P) (f : SQLite.Stmt → IO α) :
    IO (Option α) := do
  let st ← db.conn.prepare sql
  bindAll st ps
  if ← st.step then return some (← f st) else return none

def queryText? (db : Db) (sql : String) (ps : Array P) : IO (Option String) := do
  return (← queryOne db sql ps (colText? · 0)).join

def queryNat? (db : Db) (sql : String) (ps : Array P) : IO (Option Nat) := do
  return (← queryOne db sql ps (colNat? · 0)).join

/-! ## Opening, meta -/

def meta? (db : Db) (key : String) : IO (Option String) :=
  queryText? db "SELECT value FROM meta WHERE key = ?" #[.text key]

def metaAll (db : Db) : IO (Array (String × String)) :=
  queryAll db "SELECT key, value FROM meta ORDER BY key" #[] fun st => do
    return (← st.columnText 0, ← st.columnText 1)

/-- Open an index read-only. Throws if the file is missing or its schema is not
`Explore.Schema.version`. -/
def openDb (path : System.FilePath) (cacheMiB : Nat := 256) : IO Db := do
  unless ← path.pathExists do throw (IO.userError s!"explorer index not found: {path}")
  let conn ← SQLite.openWith path { mode := .readonly, threading := some .fullmutex }
  conn.exec s!"PRAGMA cache_size = -{cacheMiB * 1024}"
  conn.exec "PRAGMA query_only = ON"
  let db0 : Db := { conn, path, releaseId := "", hasView := false }
  let schema ← meta? db0 "schema"
  unless schema == some Explore.Schema.version do
    throw (IO.userError s!"{path}: schema {schema} ≠ {Explore.Schema.version}")
  let rid := (← meta? db0 "release.database_id").getD ""
  let nv := (← queryNat? db0 "SELECT count(*) FROM (SELECT 1 FROM view_rows LIMIT 1)" #[]).getD 0
  return { db0 with releaseId := rid, hasView := nv > 0 }

/-! ## Release rows -/

/-- `rows.jsonl` line `row`, verbatim. -/
def rowLine (db : Db) (row : Nat) : IO (Option String) :=
  queryText? db "SELECT line FROM row_lines WHERE row = ?" #[.int row]

structure RowInfo where
  row : Nat
  c : Nat
  name : String
  module : String
  deriving Lean.ToJson, Inhabited, Repr

def rowInfo (db : Db) (row : Nat) : IO (Option RowInfo) :=
  queryOne db "SELECT row, c, name, module FROM rows WHERE row = ?" #[.int row] fun st => do
    return { row := (← colInt st 0).toNat, c := (← colInt st 1).toNat,
             name := ← st.columnText 2, module := ← st.columnText 3 }

/-- `text/rows.jsonl` line `row`, verbatim. -/
def textRowLine (db : Db) (row : Nat) : IO (Option String) :=
  queryText? db "SELECT line FROM text_rows WHERE row = ?" #[.int row]

/-- The release row of constant `c` (the first, if several). -/
def rowOfConst (db : Db) (c : Nat) : IO (Option Nat) :=
  queryNat? db "SELECT row FROM rows WHERE c = ? ORDER BY row LIMIT 1" #[.int c]

/-- The release rows whose (full) name is `name` — names are not unique, so this is an array. -/
def rowsOfName (db : Db) (name : String) : IO (Array Nat) :=
  queryAll db "SELECT row FROM rows WHERE name = ? ORDER BY row" #[.text name] fun st => do
    return (← colInt st 0).toNat

/-- Rows of a module, in row order (paged). -/
def rowsOfModule (db : Db) (module : String) (offset : Nat := 0) (limit : Nat := 200) :
    IO (Array RowInfo) :=
  queryAll db "SELECT row, c, name, module FROM rows WHERE module = ? ORDER BY row LIMIT ? OFFSET ?"
      #[.text module, .int limit, .int offset] fun st => do
    return { row := (← colInt st 0).toNat, c := (← colInt st 1).toNat,
             name := ← st.columnText 2, module := ← st.columnText 3 }

/-! ## Renders -/

/-- `renders.k` (see `Explore.Index.renderKey`). -/
def renderKey (c : Nat) (form : String) : Option Nat :=
  if form == "stmt" then some (2 * c) else if form == "sig" then some (2 * c + 1) else none

/-- `text/renders.jsonl`'s line for `(c, form)`, verbatim (`form ∈ {stmt, sig}`). -/
def render (db : Db) (c : Nat) (form : String) : IO (Option String) :=
  match renderKey c form with
  | some k => queryText? db "SELECT line FROM renders WHERE k = ?" #[.int k]
  | none => return none

/-- All renders of `c`, as `(form, line)`. -/
def renders (db : Db) (c : Nat) : IO (Array (String × String)) :=
  queryAll db "SELECT form, line FROM renders WHERE k BETWEEN ? AND ? ORDER BY k"
      #[.int (2 * c), .int (2 * c + 1)] fun st => do
    return (← st.columnText 0, ← st.columnText 1)

/-! ## Constants -/

structure ConstInfo where
  c : Nat
  /-- The full name (as `rows.jsonl` and the view carry it; `_private.…` for private constants). -/
  name : String
  /-- The user-facing name, only when it differs from `name`. -/
  userName : Option String := none
  kind : Option String := none
  module : Option String := none
  package : Option String := none
  role : Option String := none
  zone : Option String := none
  deriving Lean.ToJson, Inhabited, Repr

/-- The name to show: `userName` if present, else `name`. -/
def ConstInfo.display (k : ConstInfo) : String := k.userName.getD k.name

private def constCols : String := "c, name, user_name, kind, module, package, role, zone"

private def readConst (st : SQLite.Stmt) : IO ConstInfo := do
  return { c := (← colInt st 0).toNat, name := ← st.columnText 1, userName := ← colText? st 2,
           kind := ← colText? st 3, module := ← colText? st 4, package := ← colText? st 5,
           role := ← colText? st 6, zone := ← colText? st 7 }

def constInfo (db : Db) (c : Nat) : IO (Option ConstInfo) :=
  queryOne db s!"SELECT {constCols} FROM consts WHERE c = ?" #[.int c] readConst

/-- Batch lookup (one prepared statement reused): `result[i]` is `constInfo cs[i]`. For a row's
premises/references (hundreds of ids) this is one prepare instead of hundreds. -/
def constInfos (db : Db) (cs : Array Nat) : IO (Array (Option ConstInfo)) := do
  let st ← db.conn.prepare s!"SELECT {constCols} FROM consts WHERE c = ?"
  let mut out := Array.mkEmpty cs.size
  for c in cs do
    st.bindInt64 1 (Int64.ofNat c)
    let r ← if ← st.step then some <$> readConst st else pure none
    st.reset
    out := out.push r
  return out

/-- Batch name lookup: `result[i]` is the display name of `cs[i]`, `none` if unknown. -/
def constNames (db : Db) (cs : Array Nat) : IO (Array (Option String)) := do
  return (← constInfos db cs).map (·.map ConstInfo.display)

/-- `constants.jsonl` line `c`, verbatim. -/
def constLine (db : Db) (c : Nat) : IO (Option String) :=
  queryText? db "SELECT line FROM const_lines WHERE c = ?" #[.int c]

/-- Constants whose full name is exactly `name`. -/
def constsOfName (db : Db) (name : String) : IO (Array Nat) :=
  queryAll db "SELECT c FROM consts WHERE name = ? ORDER BY c" #[.text name] fun st => do
    return (← colInt st 0).toNat

/-! ## Search -/

structure SearchOpts where
  limit : Nat := 50
  /-- `consts.kind` (`thm`, `def`, `induct`, `ctor`, `inst`?, …) — exact. -/
  kind : Option String := none
  /-- Only constants with a release row (`true`) / without (`false`). -/
  hasRow : Option Bool := none
  /-- Only view EXAMPLES (`true`) / non-examples (`false`). -/
  inView : Option Bool := none
  /-- Only view-universe members (`true`) / non-members (`false`). -/
  inUniverse : Option Bool := none
  /-- Skip the substring stage (prefix stages only). -/
  prefixOnly : Bool := false

structure SearchHit where
  c : Nat
  name : String
  module : Option String
  kind : Option String
  role : Option String
  row : Option Nat
  view : Option Nat
  /-- Which stage matched: `exact`, `prefix`, `last`, `substring`. -/
  stage : String
  deriving Lean.ToJson, Inhabited, Repr

private def flagClause (o : SearchOpts) : String × Array P := Id.run do
  let mut sql := ""
  let mut ps : Array P := #[]
  let addFlag (b : Option Bool) (bit : Nat) (sql : String) : String :=
    match b with
    | some true => sql ++ s!" AND (flags & {bit}) != 0"
    | some false => sql ++ s!" AND (flags & {bit}) = 0"
    | none => sql
  sql := addFlag o.hasRow Explore.Schema.flagRow sql
  sql := addFlag o.inView Explore.Schema.flagViewExample sql
  sql := addFlag o.inUniverse Explore.Schema.flagViewUniverse sql
  if let some k := o.kind then
    sql := sql ++ " AND kind = ?"
    ps := ps.push (.text k)
  return (sql, ps)

/-- The largest code point: `q ++ maxChar` bounds every string with prefix `q` from above under
SQLite's BINARY (byte-wise UTF-8) collation. -/
def maxChar : String := String.singleton (Char.ofNat 0x10FFFF)

/-- Lower-case exactly as the index did (`String.toLower`). -/
def normalize (q : String) : String := q.trimAscii.copy.toLower

/-- The distinct byte trigrams of `s` (`t = b0·2¹⁶ + b1·2⁸ + b2`, as `Explore.Index.loadConsts` stores). -/
def trigrams (s : String) : Array Nat := Id.run do
  let b := s.toUTF8
  let mut out : Array Nat := #[]
  if b.size < 3 then return out
  for j in [0:b.size - 2] do
    let t := b[j]!.toNat * 65536 + b[j + 1]!.toNat * 256 + b[j + 2]!.toNat
    if !out.contains t then out := out.push t
  return out

/-- The substring stage's SQL and leading parameters (the caller appends the filter parameters and the
limit): the rarest trigram's posting list joined to `search` and verified by `instr`. `none` when some
trigram of `ql` occurs in no name (so no name contains `ql`). -/
def substringPlan (db : Db) (ql : String) (fsql : String) : IO (Option (String × Array P)) := do
  let ts := trigrams ql
  if ts.isEmpty then
    return some (s!"SELECT c FROM search WHERE instr(lname, ?) > 0{fsql} LIMIT ?", #[.text ql])
  let st ← db.conn.prepare "SELECT n FROM tri_count WHERE t = ?"
  let mut best : Option (Nat × Nat) := none
  for t in ts do
    st.bindInt64 1 (Int64.ofNat t)
    let n ← if ← st.step then pure (← colNat? st 0).get! else pure 0
    st.reset
    if n == 0 then return none
    if best.all (fun (_, m) => n < m) then best := some (t, n)
  let (t, _) := best.get!
  return some (s!"SELECT s.c FROM tri JOIN search s ON s.c = tri.c \
    WHERE tri.t = ? AND instr(s.lname, ?) > 0{fsql} ORDER BY tri.c LIMIT ?", #[.int t, .text ql])

/-- Constant-name search: exact, prefix (full name), prefix (last component), substring — in that
order, de-duplicated, at most `o.limit` hits. Names are matched lower-cased on the user-facing name. -/
def searchNames (db : Db) (q : String) (o : SearchOpts := {}) : IO (Array SearchHit) := do
  let ql := normalize q
  if ql.isEmpty || o.limit == 0 then return #[]
  let (fsql, fps) := flagClause o
  let mut seen : Std.HashSet Nat := {}
  let mut hits : Array (Nat × String) := #[]
  let stages : List (String × String × Array P) := [
    ("exact", s!"SELECT c FROM search WHERE lname = ?{fsql} LIMIT ?", #[.text ql]),
    ("prefix", s!"SELECT c FROM search WHERE lname >= ? AND lname < ?{fsql} ORDER BY lname LIMIT ?",
      #[.text ql, .text (ql ++ maxChar)]),
    ("last", s!"SELECT c FROM search WHERE llast >= ? AND llast < ?{fsql} ORDER BY llast LIMIT ?",
      #[.text ql, .text (ql ++ maxChar)])]
  let sub ← if o.prefixOnly then pure none else substringPlan db ql fsql
  let stages := stages ++ (match sub with | some (sql, ps) => [("substring", sql, ps)] | none => [])
  for (stage, sql, ps) in stages do
    if hits.size ≥ o.limit then break
    -- ask for `limit` more than we have so de-duplication cannot starve a stage
    let want := o.limit + hits.size
    let cs ← queryAll db sql (ps ++ fps ++ #[.int want]) fun st => return (← colInt st 0).toNat
    for c in cs do
      if hits.size ≥ o.limit then break
      if !seen.contains c then
        seen := seen.insert c
        hits := hits.push (c, stage)
  let infos ← constInfos db (hits.map (·.1))
  let stRow ← db.conn.prepare "SELECT row FROM rows WHERE c = ? ORDER BY row LIMIT 1"
  let stView ← db.conn.prepare "SELECT i FROM view_rows WHERE c = ? ORDER BY i LIMIT 1"
  let mut out := #[]
  for h : j in [0:hits.size] do
    let (c, stage) := hits[j]
    let info := infos[j]!.getD { c, name := "" }
    stRow.bindInt64 1 (Int64.ofNat c)
    let row ← if ← stRow.step then colNat? stRow 0 else pure none
    stRow.reset
    stView.bindInt64 1 (Int64.ofNat c)
    let view ← if ← stView.step then colNat? stView 0 else pure none
    stView.reset
    out := out.push { c, name := info.display, module := info.module, kind := info.kind,
                      role := info.role, row, view, stage }
  return out

/-! ## Sufficiency, exclusions, ambient, modules -/

/-- `sufficiency.jsonl`'s line for a target (by full name), verbatim. -/
def sufficiencyLine (db : Db) (target : String) : IO (Option String) :=
  queryText? db "SELECT line FROM sufficiency WHERE target = ?" #[.text target]

/-- `exclusions.jsonl`'s line for constant `c`, verbatim (`none`: not excluded). -/
def exclusionLine (db : Db) (c : Nat) : IO (Option String) :=
  queryText? db "SELECT line FROM exclusions WHERE c = ?" #[.int c]

def isAmbient (db : Db) (c : Nat) : IO Bool := do
  return (← queryNat? db "SELECT 1 FROM ambient WHERE c = ?" #[.int c]).isSome

def ambientIds (db : Db) : IO (Array Nat) :=
  queryAll db "SELECT c FROM ambient ORDER BY c" #[] fun st => return (← colInt st 0).toNat

structure ModuleFiles where
  name : String
  srcPath : Option String
  modulesJsonlPath : Option String
  deriving Lean.ToJson, Inhabited, Repr

def moduleFiles (db : Db) (module : String) : IO (Option ModuleFiles) :=
  queryOne db "SELECT name, src_path, modules_jsonl_path FROM modules WHERE name = ?" #[.text module]
    fun st => return { name := ← st.columnText 0, srcPath := ← colText? st 1,
                       modulesJsonlPath := ← colText? st 2 }

/-- `text/src/<module>.lean`'s path (`moduleSrc` in the explorer's contract). -/
def moduleSrc (db : Db) (module : String) : IO (Option System.FilePath) := do
  return (← moduleFiles db module).bind (·.srcPath) |>.map System.FilePath.mk

/-- `text/src/<module>.lean`'s contents. -/
def moduleSrcText (db : Db) (module : String) : IO (Option String) := do
  match ← moduleSrc db module with
  | some p => if ← p.pathExists then return some (← IO.FS.readFile p) else return none
  | none => return none

/-- One `t = decl` record of `text/modules/<module>.jsonl`: `s`, `e` and `line`'s `regions`
(`declId`, `declSig`, `docComment`, `value`) are CODE-POINT offsets into `text/src/<module>.lean`. -/
structure DeclRec where
  c : Nat
  module : String
  s : Option Nat
  e : Option Nat
  kind : Option String
  /-- The record, verbatim (JSON). -/
  line : String
  deriving Lean.ToJson, Inhabited, Repr

/-- The declaration records defining constant `c` (empty if none, or if the index has no `decls`). -/
def declsOfConst (db : Db) (c : Nat) : IO (Array DeclRec) := do
  try
    queryAll db "SELECT c, module, s, e, kind, line FROM decls WHERE c = ? ORDER BY s" #[.int c] fun st => do
      return { c := (← colInt st 0).toNat, module := ← st.columnText 1, s := ← colNat? st 2,
               e := ← colNat? st 3, kind := ← colText? st 4, line := ← st.columnText 5 }
  catch _ => return #[]

/-! ## View -/

structure ViewRow where
  i : Nat
  row : Nat
  c : Nat
  /-- `0` print, `1` term. -/
  family : Nat
  module : Option String
  deriving Lean.ToJson, Inhabited, Repr

private def readViewRow (st : SQLite.Stmt) : IO ViewRow := do
  return { i := (← colInt st 0).toNat, row := (← colInt st 1).toNat, c := (← colInt st 2).toNat,
           family := (← colInt st 3).toNat, module := ← colText? st 4 }

def viewRow (db : Db) (i : Nat) : IO (Option ViewRow) :=
  queryOne db "SELECT i, row, c, family, module FROM view_rows WHERE i = ?" #[.int i] readViewRow

/-- The view example built from release row `row` (rows are strictly ascending in the view, so at most
one). -/
def viewIndexOfRow (db : Db) (row : Nat) : IO (Option Nat) :=
  queryNat? db "SELECT i FROM view_rows WHERE row = ? LIMIT 1" #[.int row]

/-- The view examples of constant `c`. -/
def viewIndicesOfConst (db : Db) (c : Nat) : IO (Array Nat) :=
  queryAll db "SELECT i FROM view_rows WHERE c = ? ORDER BY i" #[.int c] fun st =>
    return (← colInt st 0).toNat

def viewCount (db : Db) : IO Nat := do
  return (← queryNat? db "SELECT count(*) FROM view_rows" #[]).getD 0

structure UniverseEntry where
  pos : Nat
  c : Nat
  /-- `universe/role.u8`: 0 pad, 1 target, 2 theorem, 3 definition, 4 inductive, 5 class, 6 ctor,
  7 proj, 8 instance, 9 axiom, 10 other. -/
  role : Nat
  family : Nat
  ncomp : Option Nat
  deriving Lean.ToJson, Inhabited, Repr

/-- Constant `c`'s position in the view universe (`universe/ids.i64` is ascending). -/
def viewUniverse (db : Db) (c : Nat) : IO (Option UniverseEntry) :=
  queryOne db "SELECT pos, c, role, family, ncomp FROM view_universe WHERE c = ? LIMIT 1" #[.int c]
    fun st => return { pos := (← colInt st 0).toNat, c := (← colInt st 1).toNat,
                       role := (← colInt st 2).toNat, family := (← colInt st 3).toNat,
                       ncomp := ← colNat? st 4 }

def viewUniversePos (db : Db) (c : Nat) : IO (Option Nat) := do
  return (← viewUniverse db c).map (·.pos)

structure ViewConst where
  c : Nat
  name : Option String
  kind : Option String
  module : Option String
  package : Option String
  role : Option Nat
  uid : Option String
  deriving Lean.ToJson, Inhabited, Repr

/-- The view's `consts.jsonl` entry for `c` (the name a view hole is filled with). -/
def viewConst (db : Db) (c : Nat) : IO (Option ViewConst) :=
  queryOne db "SELECT c, name, kind, module, package, role, uid FROM view_consts WHERE c = ?" #[.int c]
    fun st => return { c := (← colInt st 0).toNat, name := ← colText? st 1, kind := ← colText? st 2,
                       module := ← colText? st 3, package := ← colText? st 4, role := ← colNat? st 5,
                       uid := ← colText? st 6 }

/-- Batch hole-name lookup over the view's `consts.jsonl` (falls back to the release name). -/
def viewConstNames (db : Db) (cs : Array Nat) : IO (Array (Option String)) := do
  let st ← db.conn.prepare
    "SELECT coalesce(v.name, coalesce(k.user_name, k.name)) FROM (SELECT ? AS c) q \
       LEFT JOIN view_consts v ON v.c = q.c LEFT JOIN consts k ON k.c = q.c"
  let mut out := Array.mkEmpty cs.size
  for c in cs do
    st.bindInt64 1 (Int64.ofNat c)
    let r ← if ← st.step then colText? st 0 else pure none
    st.reset
    out := out.push r
  return out

/-- `splits.json`'s `assignment_by_id[c]` (a JSON object `{slice: split}`), compressed. -/
def viewSplit (db : Db) (c : Nat) : IO (Option String) :=
  queryText? db "SELECT assignment FROM view_splits WHERE c = ?" #[.int c]

/-! ## Warming -/

/-- Read the compact tables and the indexes searches and fan-out lookups use, sequentially, so the OS
page cache holds them (~1 GB for v6b). Returns the wall time in ms. Safe to run concurrently with
queries (read-only). -/
def warm (db : Db) : IO Nat := do
  let t0 ← IO.monoMsNow
  for sql in [
      "SELECT count(*), sum(length(name)), sum(length(module)) FROM consts",
      "SELECT count(*), sum(length(lname)), sum(flags) FROM search",
      "SELECT count(*) FROM search INDEXED BY search_lname WHERE lname >= ''",
      "SELECT count(*) FROM search INDEXED BY search_llast WHERE llast >= ''",
      "SELECT count(*), sum(c), sum(length(name)) FROM rows",
      "SELECT count(*) FROM rows INDEXED BY rows_c WHERE c >= 0",
      "SELECT count(*) FROM rows INDEXED BY rows_name WHERE name >= ''",
      "SELECT count(*), sum(n) FROM tri_count",
      "SELECT count(*), sum(row), sum(length(module)) FROM view_rows",
      "SELECT count(*) FROM view_rows INDEXED BY view_rows_row WHERE row >= 0",
      "SELECT count(*) FROM view_rows INDEXED BY view_rows_c WHERE c >= 0",
      "SELECT count(*), sum(c) FROM view_universe",
      "SELECT count(*), sum(length(name)) FROM view_consts",
      "SELECT count(*), sum(length(assignment)) FROM view_splits",
      "SELECT count(*), sum(length(name)) FROM ambient",
      "SELECT count(*) FROM modules"] do
    discard (queryOne db sql #[] (fun _ => pure ()))
  return (← IO.monoMsNow) - t0

/-! ## Status -/

/-- Table sizes, from `meta.count.*` (recorded at build; no scan). -/
def counts (db : Db) : IO (Array (String × Nat)) :=
  queryAll db "SELECT substr(key, 7), value FROM meta WHERE key LIKE 'count.%' ORDER BY key" #[]
    fun st => return (← st.columnText 0, ((← st.columnText 1).toNat?).getD 0)

/-- `meta.check.*`: nonzero entries are disagreements the build counted. -/
def checks (db : Db) : IO (Array (String × Int)) :=
  queryAll db "SELECT substr(key, 7), value FROM meta WHERE key LIKE 'check.%' ORDER BY key" #[]
    fun st => return (← st.columnText 0, ((← st.columnText 1).toInt?).getD 0)

end Explore.Db
