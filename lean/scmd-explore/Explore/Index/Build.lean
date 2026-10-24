import SQLite
import Lean.Data.Json
import Std.Data.HashMap
import Explore.Index.Scan
import Explore.Index.Schema

/-!
# Explore.Index.Build — streaming loaders, one per release / view file

Every JSONL file is read line by line (`IO.FS.Handle.getLine`), never whole. The raw line is stored
verbatim; the few scalars each table filters on are read off the line's bytes by `Explore.Scan`. Loads
run inside transactions committed every `batch` lines, with `journal_mode = OFF` and
`synchronous = OFF` (the file is built under a `.tmp` name and renamed only when complete, so a crash
leaves no half-index under the final name). Progress goes to stdout and to `<out>.progress.json`.

Ordinals are CHECKED, not assumed: `rows.jsonl` line `i` must carry `"row": i`, `constants.jsonl` line
`i` must carry `"id": i`, and so on; every disagreement and every unparseable line is counted into
`meta` (`check.*`) rather than silently skipped.
-/

namespace Explore.Index

open Explore.Scan

/-! ## SQLite helpers -/

inductive V
  | null
  | int (i : Int)
  | text (s : String)
  deriving Inhabited

def bindV (st : SQLite.Stmt) (i : Int32) : V → IO Unit
  | .null => st.bindNull i
  | .int x => st.bindInt64 i (Int64.ofInt x)
  | .text s => st.bindText i s

/-- Bind `vs` (1-based), step once, reset. -/
def run (st : SQLite.Stmt) (vs : Array V) : IO Unit := do
  for h : i in [0:vs.size] do
    bindV st (i + 1).toInt32 vs[i]
  try
    let _ ← st.step
  finally
    st.reset

def optText : Option String → V
  | some s => .text s
  | none => .null

def optInt : Option Nat → V
  | some n => .int n
  | none => .null

def queryInt (db : SQLite) (sql : String) : IO Int := do
  let st ← db.prepare sql
  if ← st.step then return (← st.columnInt64 0).toInt else return 0

/-! ## Build context: progress and checks -/

structure Ctx where
  db : SQLite
  out : System.FilePath
  t0 : Nat
  batch : Nat := 50000
  checks : IO.Ref (Array (String × Int))
  phases : IO.Ref (Array (String × Nat))

def Ctx.elapsed (c : Ctx) : IO Nat := return (← IO.monoMsNow) - c.t0

def Ctx.progress (c : Ctx) (phase : String) (doneBytes totalBytes lines : Nat) : IO Unit := do
  let ms ← c.elapsed
  let ph := (← c.phases.get).toList.map (fun (p, t) => (p, Lean.Json.num (t : Int)))
  let j := Lean.Json.mkObj [
    ("phase", .str phase), ("done_bytes", .num (doneBytes : Int)), ("total_bytes", .num (totalBytes : Int)),
    ("lines", .num (lines : Int)), ("elapsed_ms", .num (ms : Int)),
    ("phases_done_ms", Lean.Json.mkObj ph), ("ready", .bool false)]
  IO.FS.writeFile (c.out.toString ++ ".progress.json") j.compress
  IO.println s!"[{ms / 1000}s] {phase}: {lines} lines, {doneBytes / 1000000}/{totalBytes / 1000000} MB"
  (← IO.getStdout).flush

def Ctx.check (c : Ctx) (key : String) (n : Int) : IO Unit := do
  c.checks.modify (·.push (key, n))
  if n != 0 then IO.println s!"  check {key} = {n}"

def Ctx.phaseDone (c : Ctx) (phase : String) (startMs : Nat) : IO Unit := do
  let t := (← IO.monoMsNow) - startMs
  c.phases.modify (·.push (phase, t))
  IO.println s!"  phase {phase} done in {t} ms"
  (← IO.getStdout).flush

def fileSize (p : System.FilePath) : IO Nat := do
  try return (← p.metadata).byteSize.toNat catch _ => return 0

/-- Stream the lines of `path` (newline stripped) through `f i line bytes`, committing every
`c.batch` lines. Returns the line count. -/
def forLines (c : Ctx) (phase : String) (path : System.FilePath)
    (f : Nat → String → ByteArray → IO Unit) : IO Nat := do
  let total ← fileSize path
  let h ← IO.FS.Handle.mk path .read
  let start ← IO.monoMsNow
  let mut i := 0
  let mut bytes := 0
  c.db.exec "BEGIN"
  repeat
    let l ← h.getLine
    if l.isEmpty then break
    let raw := l.toUTF8
    bytes := bytes + raw.size
    let l := if l.endsWith "\n" then (l.dropEnd 1).copy else l
    let b := if raw.size > 0 && raw[raw.size - 1]! == 10 then raw.extract 0 (raw.size - 1) else raw
    f i l b
    i := i + 1
    if i % c.batch == 0 then
      c.db.exec "COMMIT"
      c.db.exec "BEGIN"
      if i % (c.batch * 4) == 0 then c.progress phase bytes total i
  c.db.exec "COMMIT"
  c.progress phase bytes total i
  c.phaseDone phase start
  return i

/-! ## names.jsonl → full names -/

/-- `names.jsonl` in memory: line `k` is name id `k + 1`, `[parent, "s"|"n", part]`; id 0 is the
anonymous root. -/
structure Names where
  parent : Array Nat
  part : Array String

/-- The dotted name of id `k` (components joined by `.`, numeric components in decimal — the same
rendering the release's `rows.jsonl` and the view's `consts.jsonl` carry; checked by `check.*`). -/
def Names.render (ns : Names) (k : Nat) : String := Id.run do
  let mut parts : Array String := #[]
  let mut k := k
  let mut fuel := 4096
  while k != 0 && fuel != 0 do
    parts := parts.push (ns.part[k - 1]!)
    k := ns.parent[k - 1]!
    fuel := fuel - 1
  return ".".intercalate parts.reverse.toList

def Names.last (ns : Names) (k : Nat) : String := if k == 0 then "" else ns.part[k - 1]!

def loadNames (c : Ctx) (release : System.FilePath) : IO Names := do
  let path := release / "names.jsonl"
  let total ← fileSize path
  let h ← IO.FS.Handle.mk path .read
  let start ← IO.monoMsNow
  let mut parent : Array Nat := Array.mkEmpty 16400000
  let mut part : Array String := Array.mkEmpty 16400000
  let mut bad : Int := 0
  let mut bytes := 0
  repeat
    let l ← h.getLine
    if l.isEmpty then break
    let b := l.toUTF8
    bytes := bytes + b.size
    match arrayElems b (whole b) with
    | some es =>
      if es.size == 3 then
        let p := (natAt b es[0]!).getD 0
        let kind := (strAt b es[1]!).getD ""
        let s := if kind == "s" then (strAt b es[2]!).getD "" else rawAt b es[2]!
        if kind != "s" && kind != "n" then bad := bad + 1
        parent := parent.push p
        part := part.push s
      else
        bad := bad + 1; parent := parent.push 0; part := part.push ""
    | none => bad := bad + 1; parent := parent.push 0; part := part.push ""
    if parent.size % 2000000 == 0 then c.progress "names" bytes total parent.size
  c.progress "names" bytes total parent.size
  c.check "names.unparsed" bad
  c.phaseDone "names" start
  return { parent, part }

/-! ## Release tables -/

def kConsts := keys ["id", "kind", "module", "name", "package", "role", "user_name", "zone"]

/-- Pairs `(t, c)` buffered for `tri_raw`, flushed `triChunk` at a time through one multi-row INSERT. -/
def triChunk : Nat := 250

def flushTri (db : SQLite) (big : SQLite.Stmt) (ts cs : Array Nat) : IO Unit := do
  if ts.size == triChunk then
    for j in [0:triChunk] do
      big.bindInt64 (2 * j + 1).toInt32 (Int64.ofNat ts[j]!)
      big.bindInt64 (2 * j + 2).toInt32 (Int64.ofNat cs[j]!)
    try let _ ← big.step finally big.reset
  else
    let one ← db.prepare "INSERT INTO tri_raw (t, c) VALUES (?, ?)"
    for j in [0:ts.size] do run one #[.int ts[j]!, .int cs[j]!]

def loadConsts (c : Ctx) (release : System.FilePath) (ns : Names) : IO Unit := do
  let ins ← c.db.prepare "INSERT INTO consts (c, name, user_name, kind, module, package, role, zone) \
    VALUES (?,?,?,?,?,?,?,?)"
  let insL ← c.db.prepare "INSERT INTO const_lines (c, line) VALUES (?,?)"
  let sea ← c.db.prepare "INSERT INTO search (c, lname, llast, kind, flags) VALUES (?,?,?,?,0)"
  let big ← c.db.prepare ("INSERT INTO tri_raw (t, c) VALUES " ++
    ", ".intercalate (List.replicate triChunk "(?, ?)"))
  let bad ← IO.mkRef (0 : Int)
  let ordinal ← IO.mkRef (0 : Int)
  let tbuf ← IO.mkRef (#[] : Array Nat)
  let cbuf ← IO.mkRef (#[] : Array Nat)
  let _ ← forLines c "consts" (release / "constants.jsonl") fun i l b => do
    match topFields b kConsts with
    | some fs =>
      let cid := (fs[0]!.bind (natAt b)).getD i
      if cid != i then ordinal.modify (· + 1)
      let nameId := fs[3]!.bind (natAt b)
      let userId := fs[6]!.bind (natAt b)
      let name := match nameId with | some k => ns.render k | none => ""
      let user := match userId with
        | some k => if some k == nameId then none else some (ns.render k)
        | none => none
      let shown := user.getD name
      let lastId := (userId <|> nameId).getD 0
      let kind := fs[1]!.bind (strAt b)
      run ins #[.int cid, .text name, optText user, optText kind,
        optText (fs[2]!.bind (strAt b)), optText (fs[4]!.bind (strAt b)),
        optText (fs[5]!.bind (strAt b)), optText (fs[7]!.bind (strAt b))]
      run insL #[.int cid, .text l]
      let lname := shown.toLower
      run sea #[.int cid, .text lname, .text (ns.last lastId).toLower, optText kind]
      let lb := lname.toUTF8
      if lb.size ≥ 3 then
        for j in [0:lb.size - 2] do
          let t := (at! lb j).toNat * 65536 + (at! lb (j + 1)).toNat * 256 + (at! lb (j + 2)).toNat
          tbuf.modify (·.push t)
          cbuf.modify (·.push cid)
          if (← tbuf.get).size == triChunk then
            flushTri c.db big (← tbuf.get) (← cbuf.get)
            tbuf.set #[]; cbuf.set #[]
    | none => bad.modify (· + 1)
  c.db.exec "BEGIN"
  flushTri c.db big (← tbuf.get) (← cbuf.get)
  c.db.exec "COMMIT"
  c.check "consts.unparsed" (← bad.get)
  c.check "consts.id_ne_line" (← ordinal.get)

/-- `tri` = the distinct `(t, c)` of `tri_raw`, sorted by SQLite's sorter (no Lean-side sort of ~80 M
pairs), then `tri_count`; `tri_raw` is emptied. -/
def buildTrigrams (c : Ctx) : IO Unit := do
  let start ← IO.monoMsNow
  -- the sort spills to temp FILES ($SQLITE_TMPDIR) past cache_size, rather than holding ~80 M pairs in
  -- RAM (temp_store = MEMORY measured +2.8 GB RSS for b5's 26 M)
  c.db.exec "PRAGMA temp_store = FILE"
  c.db.exec "BEGIN"
  c.db.exec "INSERT INTO tri (t, c) SELECT DISTINCT t, c FROM tri_raw ORDER BY t, c"
  c.db.exec "DELETE FROM tri_raw"
  c.db.exec "INSERT INTO tri_count (t, n) SELECT t, count(*) FROM tri GROUP BY t"
  c.db.exec "COMMIT"
  c.check "tri.pairs" (← queryInt c.db "SELECT count(*) FROM tri")
  c.check "tri.distinct" (← queryInt c.db "SELECT count(*) FROM tri_count")
  c.phaseDone "trigrams" start

def kRows := keys ["row", "const", "name", "module"]

def loadRows (c : Ctx) (release : System.FilePath) : IO Unit := do
  let ins ← c.db.prepare "INSERT INTO rows (row, c, name, module) VALUES (?,?,?,?)"
  let insL ← c.db.prepare "INSERT INTO row_lines (row, line) VALUES (?,?)"
  let bad ← IO.mkRef (0 : Int)
  let ordinal ← IO.mkRef (0 : Int)
  let _ ← forLines c "rows" (release / "rows.jsonl") fun i l b => do
    match topFields b kRows with
    | some fs =>
      let row := (fs[0]!.bind (natAt b)).getD i
      if row != i then ordinal.modify (· + 1)
      match fs[1]!.bind (natAt b) with
      | some cid =>
        run ins #[.int row, .int cid, .text ((fs[2]!.bind (strAt b)).getD ""),
          .text ((fs[3]!.bind (strAt b)).getD "")]
        run insL #[.int row, .text l]
      | none => bad.modify (· + 1)
    | none => bad.modify (· + 1)
  c.check "rows.unparsed" (← bad.get)
  c.check "rows.row_ne_line" (← ordinal.get)

def kTextRows := keys ["row", "c", "status", "check"]

def loadTextRows (c : Ctx) (release : System.FilePath) : IO Unit := do
  let ins ← c.db.prepare "INSERT INTO text_rows (row, c, status, chk, line) VALUES (?,?,?,?,?)"
  let bad ← IO.mkRef (0 : Int)
  let ordinal ← IO.mkRef (0 : Int)
  let _ ← forLines c "text_rows" (release / "text" / "rows.jsonl") fun i l b => do
    match topFields b kTextRows with
    | some fs =>
      let row := (fs[0]!.bind (natAt b)).getD i
      if row != i then ordinal.modify (· + 1)
      run ins #[.int row, optInt (fs[1]!.bind (natAt b)), optText (fs[2]!.bind (strAt b)),
        optText (fs[3]!.bind (strAt b)), .text l]
    | none => bad.modify (· + 1)
  c.check "text_rows.unparsed" (← bad.get)
  c.check "text_rows.row_ne_line" (← ordinal.get)

def kRenders := keys ["c", "form", "status"]

/-- `renders.k = 2 c + [form = sig]`: the two forms the release carries (`stmt`, `sig`) make the key an
integer primary key, so a lookup is one B-tree descent and no secondary index is needed. -/
def renderKey (cid : Nat) (form : String) : Option Nat :=
  if form == "stmt" then some (2 * cid) else if form == "sig" then some (2 * cid + 1) else none

def loadRenders (c : Ctx) (release : System.FilePath) : IO Unit := do
  let ins ← c.db.prepare "INSERT INTO renders (k, c, form, status, line) VALUES (?,?,?,?,?)"
  let bad ← IO.mkRef (0 : Int)
  let unknown ← IO.mkRef (0 : Int)
  let dup ← IO.mkRef (0 : Int)
  let _ ← forLines c "renders" (release / "text" / "renders.jsonl") fun _ l b => do
    match topFields b kRenders with
    | some fs =>
      match fs[0]!.bind (natAt b), fs[1]!.bind (strAt b) with
      | some cid, some form =>
        match renderKey cid form with
        | some k =>
          try
            run ins #[.int k, .int cid, .text form, optText (fs[2]!.bind (strAt b)), .text l]
          catch _ => dup.modify (· + 1)
        | none => unknown.modify (· + 1)
      | _, _ => bad.modify (· + 1)
    | none => bad.modify (· + 1)
  c.check "renders.unparsed" (← bad.get)
  c.check "renders.unknown_form" (← unknown.get)
  c.check "renders.duplicate_key" (← dup.get)

def loadSufficiency (c : Ctx) (release : System.FilePath) : IO Unit := do
  let ins ← c.db.prepare "INSERT OR IGNORE INTO sufficiency (target, ok, line) VALUES (?,?,?)"
  let bad ← IO.mkRef (0 : Int)
  let dup ← IO.mkRef (0 : Int)
  let ks := keys ["target", "ok"]
  let _ ← forLines c "sufficiency" (release / "sufficiency.jsonl") fun _ l b => do
    match topFields b ks with
    | some fs =>
      match fs[0]!.bind (strAt b) with
      | some t =>
        let ok : V := match fs[1]! with
          | some sp => if rawAt b sp == "true" then .int 1 else .int 0
          | none => .null
        run ins #[.text t, ok, .text l]
        if (← c.db.changes) == 0 then dup.modify (· + 1)
      | none => bad.modify (· + 1)
    | none => bad.modify (· + 1)
  c.check "sufficiency.unparsed" (← bad.get)
  c.check "sufficiency.duplicate_target" (← dup.get)

def loadExclusions (c : Ctx) (release : System.FilePath) : IO Unit := do
  let ins ← c.db.prepare "INSERT OR IGNORE INTO exclusions (c, reason, line) VALUES (?,?,?)"
  let bad ← IO.mkRef (0 : Int)
  let ks := keys ["const", "reason"]
  let _ ← forLines c "exclusions" (release / "exclusions.jsonl") fun _ l b => do
    match topFields b ks with
    | some fs =>
      match fs[0]!.bind (natAt b) with
      | some cid => run ins #[.int cid, optText (fs[1]!.bind (strAt b)), .text l]
      | none => bad.modify (· + 1)
    | none => bad.modify (· + 1)
  c.check "exclusions.unparsed" (← bad.get)

def loadAmbient (c : Ctx) (release : System.FilePath) : IO Unit := do
  let ins ← c.db.prepare "INSERT OR IGNORE INTO ambient (c, name, kind, module, package) VALUES (?,?,?,?,?)"
  let bad ← IO.mkRef (0 : Int)
  let ks := keys ["id", "name", "kind", "module", "package"]
  let _ ← forLines c "ambient" (release / "ambient.jsonl") fun _ _ b => do
    match topFields b ks with
    | some fs =>
      match fs[0]!.bind (natAt b) with
      | some cid =>
        run ins #[.int cid, optText (fs[1]!.bind (strAt b)), optText (fs[2]!.bind (strAt b)),
          optText (fs[3]!.bind (strAt b)), optText (fs[4]!.bind (strAt b))]
      | none => bad.modify (· + 1)
    | none => bad.modify (· + 1)
  c.check "ambient.unparsed" (← bad.get)

/-- `text/src/<M>.lean` and `text/modules/<M>.jsonl`, by module name. -/
def loadModules (c : Ctx) (release : System.FilePath) : IO Unit := do
  let start ← IO.monoMsNow
  let mut m : Std.HashMap String (Option String × Option String) := {}
  let srcDir := release / "text" / "src"
  let modDir := release / "text" / "modules"
  if ← srcDir.isDir then
    for e in ← srcDir.readDir do
      if e.fileName.endsWith ".lean" then
        let name := (e.fileName.dropEnd 5).copy
        let (_, j) := m.getD name (none, none)
        m := m.insert name (some e.path.toString, j)
  if ← modDir.isDir then
    for e in ← modDir.readDir do
      if e.fileName.endsWith ".jsonl" then
        let name := (e.fileName.dropEnd 6).copy
        let (s, _) := m.getD name (none, none)
        m := m.insert name (s, some e.path.toString)
  let ins ← c.db.prepare "INSERT INTO modules (name, src_path, modules_jsonl_path) VALUES (?,?,?)"
  c.db.exec "BEGIN"
  for (name, s, j) in m.toList do
    run ins #[.text name, optText s, optText j]
  c.db.exec "COMMIT"
  c.check "modules.count" m.size
  c.phaseDone "modules" start

/-! ## Declarations — `text/modules/<M>.jsonl`'s `decl` records -/

/-- `b` ends with `"t":"decl"}` — the records' keys are sorted and `t` is a `decl` record's last key, so
this filters ~39 GB of module records without walking them. -/
def isDeclRecord (b : ByteArray) : Bool :=
  let suf := "\"t\":\"decl\"}".toUTF8
  b.size ≥ suf.size && bytesEq b (b.size - suf.size) b.size suf

def kDecl := keys ["consts", "s", "e", "kind"]

/-- Fill `decls` from every module's records (table created if absent, emptied first). Streams each
file; commits every 500 modules. -/
def loadDecls (c : Ctx) : IO Unit := do
  let start ← IO.monoMsNow
  c.db.exec Schema.declsTable
  c.db.exec Schema.declsIndex
  c.db.exec "DELETE FROM decls"
  let st ← c.db.prepare "SELECT name, modules_jsonl_path FROM modules \
    WHERE modules_jsonl_path IS NOT NULL ORDER BY name"
  let mut mods : Array (String × String) := #[]
  while ← st.step do mods := mods.push (← st.columnText 0, ← st.columnText 1)
  let mut total := 0
  for (_, p) in mods do total := total + (← fileSize p)
  let ins ← c.db.prepare "INSERT INTO decls (c, module, s, e, kind, line) VALUES (?,?,?,?,?,?)"
  let mut bytes := 0
  let mut n := 0
  let mut bad : Int := 0
  let mut k := 0
  c.db.exec "BEGIN"
  for (m, p) in mods do
    let h ← IO.FS.Handle.mk p .read
    repeat
      let l ← h.getLine
      if l.isEmpty then break
      let raw := l.toUTF8
      bytes := bytes + raw.size
      let b := if raw.size > 0 && raw[raw.size - 1]! == 10 then raw.extract 0 (raw.size - 1) else raw
      if isDeclRecord b then
        match topFields b kDecl with
        | some fs =>
          let line := if l.endsWith "\n" then (l.dropEnd 1).copy else l
          match fs[0]!.bind (arrayElems b) with
          | some es =>
            for sp in es do
              match natAt b sp with
              | some cid =>
                run ins #[.int cid, .text m, optInt (fs[1]!.bind (natAt b)), optInt (fs[2]!.bind (natAt b)),
                  optText (fs[3]!.bind (strAt b)), .text line]
                n := n + 1
              | none => bad := bad + 1
          | none => bad := bad + 1
        | none => bad := bad + 1
    k := k + 1
    if k % 500 == 0 then
      c.db.exec "COMMIT"; c.db.exec "BEGIN"
      c.progress "decls" bytes total n
  c.db.exec "COMMIT"
  c.progress "decls" bytes total n
  c.check "decls.rows" n
  c.check "decls.unparsed" bad
  c.phaseDone "decls" start

/-! ## Manifest and meta -/

def putMeta (db : SQLite) (k v : String) : IO Unit := do
  let st ← db.prepare "INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)"
  run st #[.text k, .text v]

def readJson (p : System.FilePath) : IO (Option Lean.Json) := do
  if !(← p.pathExists) then return none
  match Lean.Json.parse (← IO.FS.readFile p) with
  | .ok j => return some j
  | .error _ => return none

def loadManifest (c : Ctx) (release : System.FilePath) : IO Unit := do
  let start ← IO.monoMsNow
  match ← readJson (release / "MANIFEST.json") with
  | none => c.check "manifest.missing" 1
  | some j =>
    for k in ["database_id", "format", "corpus", "premise_rule"] do
      match j.getObjVal? k with
      | .ok (.str s) => putMeta c.db s!"release.{k}" s
      | .ok v => putMeta c.db s!"release.{k}" v.compress
      | .error _ => pure ()
    for k in ["counts", "source", "features", "ambient", "spec", "text"] do
      match j.getObjVal? k with
      | .ok v => putMeta c.db s!"release.manifest.{k}" v.compress
      | .error _ => pure ()
    match j.getObjVal? "files" >>= Lean.Json.getObj? with
    | .ok files =>
      let ins ← c.db.prepare "INSERT OR REPLACE INTO manifest_files (path, sha256) VALUES (?, ?)"
      c.db.exec "BEGIN"
      let mut n : Int := 0
      for (p, v) in files.toList do
        match v with
        | .str s => run ins #[.text p, .text s]; n := n + 1
        | _ => pure ()
      c.db.exec "COMMIT"
      c.check "manifest.files" n
    | .error _ => c.check "manifest.files_missing" 1
  for f in ["RELEASE.json", "AMBIENT.json", "ELAB.json", "RENDER.json", "ROUNDTRIP.json", "SOURCES.json",
            "VALIDATE.json"] do
    let p := release / f
    if ← p.pathExists then putMeta c.db s!"release.file.{f}" (← IO.FS.readFile p)
  c.phaseDone "manifest" start

/-! ## View tables -/

def u64 (b : ByteArray) (k : Nat) : Nat := Id.run do
  let mut n := 0
  for j in [0:8] do
    n := n + (at! b (8 * k + j)).toNat * 256 ^ j
  return n

def i32 (b : ByteArray) (k : Nat) : Int :=
  let u := (at! b (4*k)).toNat + 256 * ((at! b (4*k+1)).toNat + 256 * ((at! b (4*k+2)).toNat
    + 256 * (at! b (4*k+3)).toNat))
  if u < 2 ^ 31 then u else (u : Int) - 2 ^ 32

def loadView (c : Ctx) (view : System.FilePath) : IO Unit := do
  let start ← IO.monoMsNow
  let ex := view / "examples"
  let cs ← IO.FS.readBinFile (ex / "const.i64")
  let rs ← IO.FS.readBinFile (ex / "row.i64")
  let fam ← IO.FS.readBinFile (ex / "family.u8")
  let mods ← IO.FS.readBinFile (ex / "module.i32")
  let names ← IO.FS.lines (view / "modules.txt")
  let n := cs.size / 8
  if rs.size / 8 != n || fam.size != n || mods.size / 4 != n then c.check "view.examples_size_mismatch" 1
  let ins ← c.db.prepare "INSERT INTO view_rows (i, row, c, family, module) VALUES (?,?,?,?,?)"
  c.db.exec "BEGIN"
  let mut nonAsc : Int := 0
  let mut prev : Int := -1
  for i in [0:n] do
    let row := u64 rs i
    if (row : Int) ≤ prev then nonAsc := nonAsc + 1
    prev := row
    let mi := i32 mods i
    let mname : V := if 0 ≤ mi && mi.toNat < names.size then .text names[mi.toNat]! else .null
    run ins #[.int i, .int row, .int (u64 cs i), .int (at! fam i).toNat, mname]
  c.db.exec "COMMIT"
  c.check "view.examples" n
  c.check "view.row_not_strictly_ascending" nonAsc
  -- universe
  let un := view / "universe"
  let ids ← IO.FS.readBinFile (un / "ids.i64")
  let role ← IO.FS.readBinFile (un / "role.u8")
  let ufam ← IO.FS.readBinFile (un / "family.u8")
  let ncomp ← IO.FS.readBinFile (un / "ncomp.i32")
  let m := ids.size / 8
  let insU ← c.db.prepare "INSERT INTO view_universe (pos, c, role, family, ncomp) VALUES (?,?,?,?,?)"
  c.db.exec "BEGIN"
  for p in [0:m] do
    run insU #[.int p, .int (u64 ids p), .int (at! role p).toNat, .int (at! ufam p).toNat,
      if ncomp.size ≥ 4 * (p + 1) then .int (i32 ncomp p) else .null]
  c.db.exec "COMMIT"
  c.check "view.universe" m
  c.phaseDone "view_arrays" start
  -- consts.jsonl
  let insC ← c.db.prepare "INSERT OR IGNORE INTO view_consts (c, name, kind, module, package, role, uid) \
    VALUES (?,?,?,?,?,?,?)"
  let bad ← IO.mkRef (0 : Int)
  let ks := keys ["c", "name", "kind", "module", "package", "role", "uid"]
  let _ ← forLines c "view_consts" (view / "consts.jsonl") fun _ _ b => do
    match topFields b ks with
    | some fs =>
      match fs[0]!.bind (natAt b) with
      | some cid =>
        run insC #[.int cid, optText (fs[1]!.bind (strAt b)), optText (fs[2]!.bind (strAt b)),
          optText (fs[3]!.bind (strAt b)), optText (fs[4]!.bind (strAt b)),
          optInt (fs[5]!.bind (natAt b)), optText (fs[6]!.bind (strAt b))]
      | none => bad.modify (· + 1)
    | none => bad.modify (· + 1)
  c.check "view_consts.unparsed" (← bad.get)
  -- splits.json
  let start ← IO.monoMsNow
  match ← readJson (view / "splits.json") with
  | some j =>
    match j.getObjVal? "assignment_by_id" >>= Lean.Json.getObj? with
    | .ok a =>
      let insS ← c.db.prepare "INSERT OR IGNORE INTO view_splits (c, assignment) VALUES (?, ?)"
      c.db.exec "BEGIN"
      let mut n : Int := 0
      let mut badKey : Int := 0
      for (k, v) in a.toList do
        match k.toNat? with
        | some cid => run insS #[.int cid, .text v.compress]; n := n + 1
        | none => badKey := badKey + 1
      c.db.exec "COMMIT"
      c.check "view_splits.count" n
      c.check "view_splits.bad_key" badKey
    | .error _ => c.check "view_splits.no_assignment" 1
    for k in ["format", "scheme", "seed", "assigned_on", "sizes", "splits", "audit"] do
      match j.getObjVal? k with
      | .ok v => putMeta c.db s!"view.splits.{k}" v.compress
      | .error _ => pure ()
  | none => c.check "view_splits.missing" 1
  c.phaseDone "view_splits" start
  match ← readJson (view / "manifest.json") with
  | some j =>
    putMeta c.db "view.manifest" j.compress
    for k in ["format", "n_examples", "n_universe", "stage", "tokenizer", "hole_id", "features"] do
      match j.getObjVal? k with
      | .ok (.str s) => putMeta c.db s!"view.{k}" s
      | .ok v => putMeta c.db s!"view.{k}" v.compress
      | .error _ => pure ()
  | none => c.check "view.manifest_missing" 1

/-! ## Cross-checks and flags -/

def crossCheck (c : Ctx) (hasView : Bool) : IO Unit := do
  let start ← IO.monoMsNow
  -- the row's own name against the name reconstructed from names.jsonl (user name where it differs)
  c.check "rows.name_ne_const_name" (← queryInt c.db
    "SELECT count(*) FROM rows r JOIN consts k ON k.c = r.c WHERE r.name != coalesce(k.user_name, k.name) \
       AND r.name != k.name")
  c.check "rows.const_missing" (← queryInt c.db
    "SELECT count(*) FROM rows r LEFT JOIN consts k ON k.c = r.c WHERE k.c IS NULL")
  c.check "text_rows.c_ne_rows_c" (← queryInt c.db
    "SELECT count(*) FROM text_rows t JOIN rows r ON r.row = t.row WHERE t.c != r.c")
  c.db.exec s!"UPDATE search SET flags = flags | {Schema.flagRow} WHERE c IN (SELECT c FROM rows)"
  if hasView then
    c.check "view.name_ne_const_name" (← queryInt c.db
      "SELECT count(*) FROM view_consts v JOIN consts k ON k.c = v.c \
         WHERE v.name != k.name AND v.name != coalesce(k.user_name, k.name)")
    c.check "view.row_c_ne_release" (← queryInt c.db
      "SELECT count(*) FROM view_rows v JOIN rows r ON r.row = v.row WHERE v.c != r.c")
    c.check "view.row_missing_in_release" (← queryInt c.db
      "SELECT count(*) FROM view_rows v LEFT JOIN rows r ON r.row = v.row WHERE r.row IS NULL")
    c.db.exec s!"UPDATE search SET flags = flags | {Schema.flagViewExample} \
      WHERE c IN (SELECT c FROM view_rows)"
    c.db.exec s!"UPDATE search SET flags = flags | {Schema.flagViewUniverse} \
      WHERE c IN (SELECT c FROM view_universe)"
  c.phaseDone "crosscheck" start

end Explore.Index
