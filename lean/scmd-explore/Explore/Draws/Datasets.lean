import Lean.Data.Json
import Std.Sync.Mutex
import Std.Data.HashMap
import Scmd.Score
import Explore.Api.Json

/-! # Explore.Draws.Datasets — recorded draws and their verdicts, indexed per target

A dataset is one `draws.jsonl` (one line per draw, `{target, row, c, draw, text, proof_sha, decode_error, …}`,
read by `Scmd.Store.DrawRecord`'s fields) joined with one `verdicts.jsonl` (one line per distinct
`(target, proof_sha[, base])`, `Scmd.Store.VerdictRecord`'s fields). Discovered by scanning:

* S43f (`<root>/draws/<arm>/seed<s>/epoch<e>/draws.jsonl` ↔ `<root>/verdicts/<arm>/seed<s>/epoch<e>.jsonl`),
* controls (`…/<kind>/draws.jsonl` ↔ `…/<kind>.verdicts.jsonl`),
* v6 runs (`…/<run>/draws.jsonl` ↔ every `…/<run>/<sub>/verdicts.jsonl`, one dataset each), and any other
  `draws.jsonl` under the configured roots (sibling `verdicts.jsonl` if present).

Per dataset, an index is built lazily (or by the background indexer): one pass over the file's bytes
records each target's contiguous line block(s) `(offset, length)`, its draw count and its accepted count
(the verdict join: `(target, proof_sha, base)` when the draw carries a base, else `(target, proof_sha)`).
pass@k per target is `Scmd.Score.passAtK?` — Codex's estimator as an exact fraction, refused when `n ≤ k`.
Lean core has no `seek`, so a dataset's bytes are held in a small LRU (3 files) while it is browsed. -/

open Lean

namespace Explore.Draws

structure Dataset where
  id : String
  label : String
  kind : String
  arm : Option String := none
  seed : Option Nat := none
  epoch : Option Nat := none
  path : System.FilePath
  verdicts : Option System.FilePath := none
  manifest : Json := .null
  /-- what `row` in a draw line indexes: `release` (a release row) or `v5e_view` (an S43f view index) -/
  rowKind : String := "release"
  /-- `score/per_target.jsonl` key, e.g. `none.seed1.e100` -/
  scoreKey : Option String := none
  scoreFile : Option System.FilePath := none

structure VerdictInfo where
  verdict : String
  reason : String
  status : Option String
  base : Option String
  citesOutside : Option Json
  deriving Inhabited

structure TargetEntry where
  target : String
  row : Option Nat
  c : Option Nat
  ranges : Array (Nat × Nat)
  n : Nat
  accepted : Nat
  decodeErrors : Nat
  unjoined : Nat
  deriving Inhabited

structure Index where
  targets : Array TargetEntry
  byName : Std.HashMap String Nat
  nLines : Nat
  verdicts : Std.HashMap String VerdictInfo
  nVerdicts : Nat
  builtMs : Nat
  fileSize : Nat

def vkey (target sha : String) (base : Option String) : String :=
  match base with
  | some b => target ++ "\x00" ++ sha ++ "\x00" ++ b
  | none => target ++ "\x00" ++ sha

/-! ## Discovery -/

partial def findFiles (dir : System.FilePath) (name : String) (depth : Nat) : IO (Array System.FilePath) := do
  if depth == 0 then return #[]
  let mut out := #[]
  let ents ← try dir.readDir catch _ => pure #[]
  -- a directory of thousands of entries is an artifact store (a view's arrays, a release's modules), not runs
  if ents.size > 2000 then return (ents.filter (·.fileName == name)).map (·.path)
  for e in ents.qsort (fun a b => a.fileName < b.fileName) do
    let p := e.path
    if e.fileName == name then out := out.push p
    else if (← p.isDir) && !e.fileName.startsWith "." then
      out := out ++ (← findFiles p name (depth - 1))
  return out

def readJsonFile? (p : System.FilePath) : IO Json := do
  try
    match Json.parse (← IO.FS.readFile p) with
    | .ok j => return j
    | .error _ => return .null
  catch _ => return .null

def stripPrefix (s pre : String) : Option String := if s.startsWith pre then some (s.drop pre.length).toString else none

/-- Every dataset under `roots`. -/
def discover (roots : Array System.FilePath) : IO (Array Dataset) := do
  let mut out : Array Dataset := #[]
  let mut seen : Std.HashSet String := {}
  for root in roots do
    if !(← root.pathExists) then continue
    let files ← findFiles root "draws.jsonl" 6
    for f in files do
      let dir := f.parent.getD root
      let rel := ((dir.toString.drop (root.toString.length)).dropWhile (· == '/')).toString
      let parts := rel.splitOn "/"
      let manifest ← readJsonFile? (dir / "manifest.json")
      let rootName := root.fileName.getD root.toString
      -- S43f: draws/<arm>/seed<s>/epoch<e>
      match parts with
      | ["draws", arm, sd, ep] =>
        let seed := (stripPrefix sd "seed").bind (·.toNat?)
        let epoch := (stripPrefix ep "epoch").bind (·.toNat?)
        let v := root / "verdicts" / arm / sd / s!"{ep}.jsonl"
        let id := s!"{rootName}:{arm}/{sd}/{ep}"
        if seen.contains id then continue
        seen := seen.insert id
        out := out.push {
          id, label := s!"{rootName} {arm} seed {seed.getD 0} epoch {epoch.getD 0}", kind := "s43f",
          arm := some arm, seed, epoch, path := f, verdicts := if ← v.pathExists then some v else none, manifest,
          rowKind := if rootName.startsWith "s43f" then "v5e_view" else "release",
          scoreKey := some s!"{arm}.{sd}.e{epoch.getD 0}",
          scoreFile := if ← (root / "score" / "per_target.jsonl").pathExists then some (root / "score" / "per_target.jsonl") else none }
      | _ =>
        let sib := (dir.parent.getD dir) / s!"{dir.fileName.getD ""}.verdicts.jsonl"
        let own := dir / "verdicts.jsonl"
        let subs ← (do
          let ents ← try dir.readDir catch _ => pure #[]
          let mut acc := #[]
          for e in ents.qsort (fun a b => a.fileName < b.fileName) do
            if (← e.path.isDir) && (← (e.path / "verdicts.jsonl").pathExists) then acc := acc.push (e.fileName, e.path / "verdicts.jsonl")
          pure acc)
        let isCtl := parts.head? == some "controls"
        let arm := if isCtl then parts[1]? else (Explore.Api.str? manifest "arm")
        let base : Dataset := {
          id := s!"{rootName}:{rel}", label := s!"{rootName} {rel}", kind := if isCtl then "control" else "run",
          arm, path := f, manifest, rowKind := if rootName.startsWith "s43f" then "v5e_view" else "release" }
        if ← sib.pathExists then
          if !seen.contains base.id then
            seen := seen.insert base.id
            out := out.push { base with verdicts := some sib }
        else if ← own.pathExists then
          if !seen.contains base.id then
            seen := seen.insert base.id
            out := out.push { base with verdicts := some own }
        else if subs.isEmpty then
          if !seen.contains base.id then
            seen := seen.insert base.id
            out := out.push base
        for (sub, v) in subs do
          let id := s!"{base.id}/{sub}"
          if seen.contains id then continue
          seen := seen.insert id
          out := out.push { base with id, label := s!"{base.label} [{sub}]", verdicts := some v }
  return out

/-! ## Indexing -/

def lineStarts (b : ByteArray) : Array Nat := Id.run do
  let mut out := #[0]
  for i in [0:b.size] do
    if b.get! i == 10 then out := out.push (i + 1)
  return out

def sliceStr (b : ByteArray) (s e : Nat) : String :=
  (String.fromUTF8? (b.extract s e)).getD ""

def loadVerdicts (p : System.FilePath) : IO (Std.HashMap String VerdictInfo × Nat) := do
  let b ← IO.FS.readBinFile p
  let ls := lineStarts b
  let mut m : Std.HashMap String VerdictInfo := {}
  let mut n := 0
  for k in [0:ls.size] do
    let s := ls[k]!
    let e := if k + 1 < ls.size then ls[k+1]! else b.size
    if e ≤ s + 1 then continue
    match Json.parse (sliceStr b s e) with
    | .ok j =>
      let some t := Explore.Api.str? j "target" | continue
      let some sha := Explore.Api.str? j "proof_sha" | continue
      let base := Explore.Api.str? j "base"
      let vi : VerdictInfo := {
        verdict := Explore.Api.strD j "verdict" "", reason := Explore.Api.strD j "reason" "",
        status := Explore.Api.str? j "status", base, citesOutside := Explore.Api.field? j "cites_outside" }
      n := n + 1
      m := m.insert (vkey t sha base) vi
      if base.isSome && !(m.contains (vkey t sha none)) then m := m.insert (vkey t sha none) vi
    | .error _ => pure ()
  return (m, n)

def Index.verdictOf (ix : Index) (target : String) (sha : Option String) (base : Option String) : Option VerdictInfo := do
  let sha ← sha
  (ix.verdicts.get? (vkey target sha base)).orElse fun _ => ix.verdicts.get? (vkey target sha none)

def buildIndex (d : Dataset) (b : ByteArray) : IO Index := do
  let t0 ← IO.monoMsNow
  let (vm, nv) ← match d.verdicts with
    | some v => loadVerdicts v
    | none => pure ({}, 0)
  let ls := lineStarts b
  let mut entries : Array TargetEntry := #[]
  let mut byName : Std.HashMap String Nat := {}
  let mut nLines := 0
  let mut cur : Option Nat := none
  for k in [0:ls.size] do
    let s := ls[k]!
    let e := if k + 1 < ls.size then ls[k+1]! else b.size
    if e ≤ s + 1 then continue
    let some j := (Json.parse (sliceStr b s e)).toOption | continue
    let some t := Explore.Api.str? j "target" | continue
    nLines := nLines + 1
    let excluded := (Explore.Api.str? j "excluded").isSome
    let de := (Explore.Api.str? j "decode_error").isSome
    let sha := Explore.Api.str? j "proof_sha"
    let base := Explore.Api.str? j "base"
    let v := if de then none else
      match vm.get? (vkey t (sha.getD "") base) with
      | some x => some x
      | none => vm.get? (vkey t (sha.getD "") none)
    let acc := if v.any (·.verdict == "accepted") then 1 else 0
    let unj := if !de && v.isNone then 1 else 0
    let idx ← match byName.get? t with
      | some i => pure i
      | none =>
        let i := entries.size
        entries := entries.push {
          target := t, row := Explore.Api.nat? j "row", c := Explore.Api.nat? j "c", ranges := #[],
          n := 0, accepted := 0, decodeErrors := 0, unjoined := 0 }
        byName := byName.insert t i
        pure i
    let en := entries[idx]!
    let ranges := if cur == some idx then
        match en.ranges.back? with
        | some (o, l) => en.ranges.pop.push (o, l + (e - s))
        | none => #[(s, e - s)]
      else en.ranges.push (s, e - s)
    cur := some idx
    entries := entries.set! idx { en with
      ranges,
      n := en.n + (if excluded then 0 else 1), accepted := en.accepted + (if excluded then 0 else acc),
      decodeErrors := en.decodeErrors + (if de then 1 else 0), unjoined := en.unjoined + unj }
  return { targets := entries, byName, nLines, verdicts := vm, nVerdicts := nv, builtMs := (← IO.monoMsNow) - t0,
           fileSize := b.size }

/-! ## pass@k -/

def fracFloat (f : Scmd.Score.Frac) : Float := f.num.toFloat / f.den.toFloat

def passJ (n c k : Nat) : Json :=
  match Scmd.Score.passAtK? n c k with
  | some f => Explore.Api.jfloat (fracFloat f)
  | none => .null

def passAtJ (n c : Nat) : Json :=
  Json.mkObj ((Scmd.Score.reportKs.map fun k => (toString k, passJ n c k)) ++
    [("rule", .str "Scmd.Score.passAtK? (exact; null when n ≤ k)")])

/-! ## The store -/

structure Store where
  roots : Array System.FilePath
  datasets : Std.Mutex (Array Dataset)
  indexes : Std.Mutex (Std.HashMap String Index)
  bytes : Std.Mutex (Array (String × ByteArray))
  scores : Std.Mutex (Std.HashMap String (Std.HashMap String Json))
  indexing : IO.Ref String
  maxBytes : Nat := 3

def Store.new (roots : Array System.FilePath) : IO Store := do
  let ds ← discover roots
  return { roots, datasets := ← Std.Mutex.new ds, indexes := ← Std.Mutex.new {}, bytes := ← Std.Mutex.new #[],
           scores := ← Std.Mutex.new {}, indexing := ← IO.mkRef "" }

def Store.find? (s : Store) (id : String) : IO (Option Dataset) := do
  return (← s.datasets.atomically get).find? (·.id == id)

def Store.bytesOf (s : Store) (d : Dataset) : IO ByteArray := do
  if let some b := (← s.bytes.atomically (return ((← get).find? (·.1 == d.id)).map (·.2))) then return b
  let b ← IO.FS.readBinFile d.path
  s.bytes.atomically (modify fun xs =>
    let xs := xs.filter (·.1 != d.id)
    let xs := if xs.size ≥ s.maxBytes then xs.extract 1 xs.size else xs
    xs.push (d.id, b))
  return b

def Store.indexOf (s : Store) (d : Dataset) : IO Index := do
  if let some ix := (← s.indexes.atomically (return (← get).get? d.id)) then return ix
  let b ← s.bytesOf d
  let ix ← buildIndex d b
  s.indexes.atomically (modify (·.insert d.id ix))
  return ix

/-- Index every dataset, one after the other (the background indexer). -/
def Store.indexAll (s : Store) : IO Unit := do
  for d in ← s.datasets.atomically get do
    s.indexing.set d.id
    try
      let b ← IO.FS.readBinFile d.path
      if (← s.indexes.atomically (return (← get).contains d.id)) then continue
      let ix ← buildIndex d b
      s.indexes.atomically (modify (·.insert d.id ix))
    catch _ => pure ()
  s.indexing.set ""

def Store.scoreRow (s : Store) (d : Dataset) (target : String) : IO Json := do
  let some f := d.scoreFile | return .null
  let some key := d.scoreKey | return .null
  let m ← match (← s.scores.atomically (return (← get).get? f.toString)) with
    | some m => pure m
    | none =>
      let mut m : Std.HashMap String Json := {}
      try
        for l in (← IO.FS.lines f) do
          if let .ok j := Json.parse l then
            if let some t := Explore.Api.str? j "target" then m := m.insert t j
      catch _ => pure ()
      s.scores.atomically (modify (·.insert f.toString m))
      pure m
  match m.get? target with
  | some j => return Json.mkObj [("key", .str key), ("n_c", (Explore.Api.field? j key).getD .null), ("floor", (Explore.Api.field? j "floor").getD .null)]
  | none => return .null

/-! ## Answers -/

def Dataset.json (d : Dataset) (ix : Option Index) : Json :=
  Json.mkObj [("id", .str d.id), ("label", .str d.label), ("kind", .str d.kind), ("arm", Explore.Api.optJ d.arm),
    ("seed", Explore.Api.optJ d.seed), ("epoch", Explore.Api.optJ d.epoch), ("path", .str d.path.toString),
    ("verdicts", Explore.Api.optJ (d.verdicts.map (·.toString))), ("row_kind", .str d.rowKind),
    ("n_lines", Explore.Api.optJ (ix.map (·.nLines))), ("n_targets", Explore.Api.optJ (ix.map (·.targets.size))),
    ("n_verdicts", Explore.Api.optJ (ix.map (·.nVerdicts))), ("indexed", .bool ix.isSome),
    ("database_id", (Explore.Api.field? d.manifest "database_id").getD .null),
    ("release", (Explore.Api.field? d.manifest "release").getD .null),
    ("format", (Explore.Api.field? d.manifest "format").getD .null),
    ("draw", (Explore.Api.field? d.manifest "draw").getD .null)]

def Store.datasetsJson (s : Store) : IO Json := do
  let ds ← s.datasets.atomically get
  let ixs ← s.indexes.atomically get
  return Json.mkObj [("datasets", .arr (ds.map fun d => d.json (ixs.get? d.id))),
    ("indexing", .str (← s.indexing.get)), ("roots", .arr (s.roots.map (.str ·.toString)))]

def TargetEntry.json (t : TargetEntry) : Json :=
  Json.mkObj [("target", .str t.target), ("row", Explore.Api.optJ t.row), ("c", Explore.Api.optJ t.c),
    ("n", Explore.Api.jnat t.n), ("accepted", Explore.Api.jnat t.accepted),
    ("decode_errors", Explore.Api.jnat t.decodeErrors), ("unjoined", Explore.Api.jnat t.unjoined),
    ("pass_at", passAtJ t.n t.accepted)]

def Store.targets (s : Store) (id : String) (q : String) (offset limit : Nat) (sort : String) : IO Json := do
  let some d ← s.find? id | return Explore.Api.errJ s!"no dataset {id}"
  let ix ← s.indexOf d
  let ql := q.toLower
  let sel := if q.isEmpty then ix.targets else ix.targets.filter (fun t => (t.target.toLower.splitOn ql).length > 1)
  let sel := match sort with
    | "accepted" => sel.qsort (fun a b => a.accepted > b.accepted || (a.accepted == b.accepted && a.target < b.target))
    | "name" => sel.qsort (fun a b => a.target < b.target)
    | _ => sel
  let page := sel.extract offset (offset + limit)
  let tot := ix.targets.foldl (fun acc t => acc + t.accepted) 0
  return Json.mkObj [("dataset", .str id), ("total", Explore.Api.jnat sel.size), ("offset", Explore.Api.jnat offset),
    ("targets", .arr (page.map TargetEntry.json)), ("n_targets", Explore.Api.jnat ix.targets.size),
    ("n_lines", Explore.Api.jnat ix.nLines), ("accepted_total", Explore.Api.jnat tot),
    ("index_ms", Explore.Api.jnat ix.builtMs)]

/-- `GET /api/draws?dataset=&target=&limit=`. -/
def Store.draws (s : Store) (id target : String) (limit : Nat) : IO Json := do
  let some d ← s.find? id | return Explore.Api.errJ s!"no dataset {id}"
  let ix ← s.indexOf d
  let some i := ix.byName.get? target | return Explore.Api.errJ s!"no target {target} in {id}"
  let t := ix.targets[i]!
  let b ← s.bytesOf d
  let mut draws := #[]
  for (o, l) in t.ranges do
    let chunk := b.extract o (o + l)
    for line in (sliceStr chunk 0 chunk.size).splitOn "\n" do
      if draws.size ≥ limit then break
      if line.trimAscii.isEmpty then continue
      let some j := (Json.parse line).toOption | continue
      let sha := Explore.Api.str? j "proof_sha"
      let base := Explore.Api.str? j "base"
      let de := Explore.Api.str? j "decode_error"
      let v := if de.isSome then none else ix.verdictOf target sha base
      let verdict := match de, v with
        | some _, _ => Json.str "decode_error"
        | none, some v => .str v.verdict
        | none, none => .null
      draws := draws.push <| Json.mkObj [("draw", (Explore.Api.field? j "draw").getD .null),
        ("text", (Explore.Api.field? j "text").getD .null), ("proof_sha", Explore.Api.optJ sha),
        ("decode_error", Explore.Api.optJ de), ("excluded", (Explore.Api.field? j "excluded").getD .null),
        ("verdict", verdict), ("reason", Explore.Api.optJ (v.map (·.reason))), ("status", Explore.Api.optJ (v.bind (·.status))),
        ("cites_outside", (v.bind (·.citesOutside)).getD .null), ("base", Explore.Api.optJ base),
        ("slot_consts", (Explore.Api.field? j "slot_consts").getD .null),
        ("n_real", (Explore.Api.field? j "n_real").getD .null), ("n_ptr", (Explore.Api.field? j "n_ptr").getD .null),
        ("n_core", (Explore.Api.field? j "n_core").getD .null)]
  let score ← s.scoreRow d target
  return Json.mkObj [("dataset", .str id), ("target", .str target), ("row", Explore.Api.optJ t.row),
    ("row_kind", .str d.rowKind), ("c", Explore.Api.optJ t.c), ("draws", .arr draws), ("n", Explore.Api.jnat t.n),
    ("accepted", Explore.Api.jnat t.accepted), ("decode_errors", Explore.Api.jnat t.decodeErrors),
    ("pass_at", passAtJ t.n t.accepted), ("score", score),
    ("score_agrees", match score with
      | .null => .null
      | sc => match Explore.Api.field? sc "n_c" with
        | some (.arr #[n, c]) => .bool (n == Explore.Api.jnat t.n && c == Explore.Api.jnat t.accepted)
        | _ => .null)]

end Explore.Draws
