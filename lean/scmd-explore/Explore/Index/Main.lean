import Explore.Index.Build
import Explore.Index.Query

/-!
# `scmd-explore-index <release-dir> <out.sqlite> [--view <view-dir>] [--batch N] [--no-decls]`

(and `scmd-explore-index query <index.sqlite> <op> …`, `Explore.Index.Query`, for probing an index)

Builds the explorer's SQLite index of one release (and optionally one view built on it) by streaming
every file once. Writes `<out>.tmp`, then `VACUUM INTO <out>` (contiguous tables) only when every phase
finished, and keeps
`<out>.progress.json` current (`ready: true` at the end) so the server can report `index.progress`.
Exit status 0 iff the build completed; the `check.*` counts in `meta` say whether the data agreed with
itself.
-/

open Explore.Index

def usage : String := "\n".intercalate [
  "usage: scmd-explore-index <release-dir> <out.sqlite> [--view <view-dir>] [--batch N] [--no-decls]",
  "       scmd-explore-index decls <index.sqlite>",
  "       scmd-explore-index query <index.sqlite> <op> [args…]"]

structure Args where
  release : System.FilePath
  out : System.FilePath
  view : Option System.FilePath := none
  batch : Nat := 50000
  decls : Bool := true

def parseArgs : List String → Option Args
  | r :: o :: rest =>
    let rec go : List String → Args → Option Args
      | [], a => some a
      | "--view" :: v :: t, a => go t { a with view := some v }
      | "--batch" :: n :: t, a => n.toNat?.bind fun k => go t { a with batch := k }
      | "--no-decls" :: t, a => go t { a with decls := false }
      | _, _ => none
    go rest { release := r, out := o }
  | _ => none

def wallClock : IO String := do
  try
    let o ← IO.Process.output { cmd := "date", args := #["-u", "+%Y-%m-%dT%H:%M:%SZ"] }
    return o.stdout.trimAscii.copy
  catch _ => return ""

def tableCount (db : SQLite) (t : String) : IO Int := queryInt db s!"SELECT count(*) FROM {t}"

/-- `scmd-explore-index decls <index.sqlite>`: (re)build the `decls` table of an EXISTING index, from
the module record files its `modules` table names. Works on a copy (`<index>.new`) renamed over the
original at the end, so a server reading the index is never blocked by the writer's locks and never
sees a half-filled table. -/
def declsMain (path : System.FilePath) : IO UInt32 := do
  let t0 ← IO.monoMsNow
  let fresh : System.FilePath := path.toString ++ ".new"
  let cp ← IO.Process.output { cmd := "cp", args := #["--", path.toString, fresh.toString] }
  if cp.exitCode != 0 then
    IO.eprintln s!"cp failed: {cp.stderr}"; return 1
  let db ← SQLite.openWith fresh { mode := .readWrite }
  for p in ["PRAGMA journal_mode = OFF", "PRAGMA synchronous = OFF", "PRAGMA cache_size = -1000000"] do
    db.exec p
  let c : Ctx := { db, out := path, t0, checks := ← IO.mkRef #[], phases := ← IO.mkRef #[] }
  loadDecls c
  putMeta db "count.decls" (toString (← tableCount db "decls"))
  for (k, n) in ← c.checks.get do putMeta db s!"check.{k}" (toString n)
  for (k, n) in ← c.phases.get do putMeta db s!"phase_ms.{k}" (toString n)
  IO.FS.rename fresh path
  let j := Lean.Json.mkObj [("phase", .str "done"), ("elapsed_ms", .num ((← c.elapsed) : Int)),
    ("ready", .bool true), ("out", .str path.toString)]
  IO.FS.writeFile (path.toString ++ ".progress.json") j.compress
  IO.println s!"decls done in {← c.elapsed} ms"
  return 0

def main (argv : List String) : IO UInt32 := do
  if argv.head? == some "query" then return ← Explore.Query.run argv.tail
  if let ["decls", p] := argv then return ← declsMain p
  let some a := parseArgs argv | IO.eprintln usage; return 2
  unless ← (a.release / "rows.jsonl").pathExists do
    IO.eprintln s!"not a release directory (no rows.jsonl): {a.release}"; return 2
  if let some v := a.view then
    unless ← (v / "examples" / "const.i64").pathExists do
      IO.eprintln s!"not a view directory (no examples/const.i64): {v}"; return 2
  let tmp : System.FilePath := a.out.toString ++ ".tmp"
  if ← tmp.pathExists then IO.FS.removeFile tmp
  let t0 ← IO.monoMsNow
  let db ← SQLite.openWith tmp { mode := .readWriteCreate }
  for p in ["PRAGMA page_size = 16384", "PRAGMA journal_mode = OFF", "PRAGMA synchronous = OFF",
            "PRAGMA cache_size = -1000000", "PRAGMA temp_store = MEMORY"] do
    db.exec p
  for s in Explore.Schema.tables ++ Explore.Schema.indexes do db.exec s
  let c : Ctx := { db, out := a.out, t0, batch := a.batch,
                   checks := ← IO.mkRef #[], phases := ← IO.mkRef #[] }
  let started ← wallClock
  putMeta db "schema" Explore.Schema.version
  putMeta db "release_dir" a.release.toString
  putMeta db "view_dir" ((a.view.map (·.toString)).getD "")
  putMeta db "built_started_at" started
  loadManifest c a.release
  let ns ← loadNames c a.release
  loadConsts c a.release ns
  loadRows c a.release
  loadTextRows c a.release
  loadRenders c a.release
  loadSufficiency c a.release
  loadExclusions c a.release
  loadAmbient c a.release
  loadModules c a.release
  if a.decls then loadDecls c
  if let some v := a.view then loadView c v
  crossCheck c a.view.isSome
  buildTrigrams c
  -- source file sizes, for staleness checks
  for f in ["rows.jsonl", "constants.jsonl", "names.jsonl", "text/rows.jsonl", "text/renders.jsonl",
            "sufficiency.jsonl", "exclusions.jsonl", "ambient.jsonl"] do
    putMeta db s!"release.size.{f}" (toString (← fileSize (a.release / f)))
  for t in ["consts", "const_lines", "search", "rows", "row_lines", "tri", "tri_count", "text_rows",
            "renders", "sufficiency", "exclusions", "ambient", "modules", "decls", "manifest_files", "view_rows", "view_universe", "view_consts", "view_splits"] do
    putMeta db s!"count.{t}" (toString (← tableCount db t))
  for (k, n) in ← c.checks.get do putMeta db s!"check.{k}" (toString n)
  for (k, n) in ← c.phases.get do putMeta db s!"phase_ms.{k}" (toString n)
  let ms ← c.elapsed
  putMeta db "build_ms" (toString ms)
  db.exec "PRAGMA optimize"
  -- rewrite contiguously: the load interleaves tables' and indexes' pages, which on spinning disk turns
  -- every scan into random reads
  c.progress "vacuum" 0 0 0
  let vstart ← IO.monoMsNow
  let fresh : System.FilePath := a.out.toString ++ ".new"
  if ← fresh.pathExists then IO.FS.removeFile fresh
  let quoted := fresh.toString.replace "'" "''"
  db.exec s!"VACUUM INTO '{quoted}'"
  IO.FS.removeFile tmp
  let fin ← SQLite.openWith fresh { mode := .readWrite }
  putMeta fin "vacuum_ms" (toString ((← IO.monoMsNow) - vstart))
  let ms ← c.elapsed
  putMeta fin "total_ms" (toString ms)
  putMeta fin "built_at" (← wallClock)
  -- atomic: a server opening `<out>` sees the old index or the new one, never a partial file
  IO.FS.rename fresh a.out
  let j := Lean.Json.mkObj [("phase", .str "done"), ("elapsed_ms", .num (ms : Int)), ("ready", .bool true),
    ("out", .str a.out.toString)]
  IO.FS.writeFile (a.out.toString ++ ".progress.json") j.compress
  IO.println s!"done in {ms} ms -> {a.out}"
  return 0
