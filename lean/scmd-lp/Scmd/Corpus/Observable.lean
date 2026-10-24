import Lean.Data.Json
import Std.Data.HashMap
import Scmd.Corpus
import Scmd.Corpus.Parity
import ScmdCheck.Load.Release
/-!
# Corpus.Observable — reading what the v6b toolchain wrote

The trusted parsers of the corpus surface: the bytes of a release's `RELEASE.json` and `MANIFEST.json`, and of a
certificate `scmd-check certify` writes, into `Scmd.Corpus.Obs`. This is the only corpus module that imports
`Lean` (for `Lean.Data.Json`), by LeanPrince2's rule.

The observable's own byte format is one JSON envelope per command, written by whoever ran it:
```
{"exit": N, "release": RELEASE | null, "certificate": <cert.json, verbatim> | null}
RELEASE = {"database_id": "<hex>", "format": "scmdb/5",
           "counts": {"rows": N, "unjudged": N, "constants": N, "modules": N}}
```
`inspect` builds that envelope from the two release files directly (`inspect`, below), so no shell sits between
the release's bytes and the Lean value.

Two IO helpers reach `ScmdCheck.Load.load` (the loader of the assumption `Release.loaderFaithful`) and run the proved
checkers in process (`certifyInProcess`). They read every file of a release; never point them at a production
release in a test: the pinned one is ~109 GB apparent on disk (`du -sh --apparent-size`: `dag/` 55 GB, `text/`
48 GB, `rows.jsonl` 2.9 GB), its `constants.jsonl` alone 2,631,503,913 bytes, and `scmd-check certify` itself
took 11 min 43 s and 18.3 GB resident on it (2026-10-23).

The parity comparison's actuator and observable are here too (`diffManifests`, `diffLines`, `diffObservable`):
`Scmd/Corpus/Parity.lean` states the comparison External; these read both releases read-only and return the
differing entries.

Sources: `ScmdCheck/Cert.lean:291-369` (the certificate's JSON), `ScmdCheck/Load/Release.lean:601-741` (`load`),
`ScmdBuild/Cli.lean:55-61`, the pinned release's `RELEASE.json`/`MANIFEST.json`.
-/

open Lean SCMDB.Constitution

namespace Scmd.Corpus.Observable

private def nat? (j : Json) (k : String) : Option Nat := (j.getObjValAs? Nat k).toOption
private def str? (j : Json) (k : String) : Option String := (j.getObjValAs? String k).toOption
private def obj? (j : Json) (k : String) : Option Json := (j.getObjVal? k).toOption
private def path? (j : Json) : List String → Option Json
  | [] => some j
  | k :: ks => (obj? j k).bind (path? · ks)

/-- What `RELEASE.json` records: the identity, and the roundtrip gate's unjudged count.
src: `/data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da/RELEASE.json` (keys `database_id`, `files`,
`roundtrip_gate.n_sufficiency_unjudged`). -/
structure ReleaseFile where
  databaseId : String
  unjudged : Nat
  files : List (String × String)
  deriving Repr

def releaseFile? (j : Json) : Option ReleaseFile := do
  let databaseId ← str? j "database_id"
  let unjudged ← (path? j ["roundtrip_gate", "n_sufficiency_unjudged"]).bind (·.getNat?.toOption)
  let files := match obj? j "files" with
    | some (.obj kvs) => kvs.foldl (fun acc k v => acc ++ [(k, (v.getStr?.toOption).getD "")]) []
    | _ => []
  pure { databaseId, unjudged, files }

/-- What `MANIFEST.json` records that the corpus observable reports. src: the pinned release's `MANIFEST.json`
(keys `database_id`, `format`, `constitutional`, `features`, `counts.examples.n_rows`,
`counts.examples.n_target_theorems`, `counts.merge.n_constants`, `counts.merge.n_modules`). -/
structure ManifestFile where
  databaseId : String
  format : String
  constitutional : Option Bool
  features : List String
  rows : Nat
  targetTheorems : Option Nat
  constants : Nat
  modules : Nat
  deriving Repr

def manifestFile? (j : Json) : Option ManifestFile := do
  let databaseId ← str? j "database_id"
  let format ← str? j "format"
  let rows ← (path? j ["counts", "examples", "n_rows"]).bind (·.getNat?.toOption)
  let constants ← (path? j ["counts", "merge", "n_constants"]).bind (·.getNat?.toOption)
  let modules ← (path? j ["counts", "merge", "n_modules"]).bind (·.getNat?.toOption)
  let targetTheorems := (path? j ["counts", "examples", "n_target_theorems"]).bind (·.getNat?.toOption)
  let constitutional := (obj? j "constitutional").bind (·.getBool?.toOption)
  let features := match obj? j "features" with
    | some (.arr xs) => xs.toList.filterMap (·.getStr?.toOption)
    | _ => []
  pure { databaseId, format, constitutional, features, rows, targetTheorems, constants, modules }

/-- The release observation from its two files. The two must record the same `database_id`: a disagreement is no
observation at all, never one of the two. -/
def releaseObs? (r : ReleaseFile) (m : ManifestFile) : Option ReleaseObs :=
  if r.databaseId == m.databaseId then
    some { databaseId := m.databaseId, format := m.format,
           counts := { rows := m.rows, unjudged := r.unjudged, constants := m.constants, modules := m.modules } }
  else none

/-- `RELEASE` in the envelope. -/
def releaseEnvelope? (j : Json) : Option ReleaseObs := do
  let databaseId ← str? j "database_id"
  let format ← str? j "format"
  let c ← obj? j "counts"
  pure { databaseId, format,
         counts := { rows := ← nat? c "rows", unjudged := ← nat? c "unjudged",
                     constants := ← nat? c "constants", modules := ← nat? c "modules" } }

def releaseToJson (r : ReleaseObs) : Json :=
  Json.mkObj [("database_id", r.databaseId), ("format", r.format),
    ("counts", Json.mkObj [("rows", r.counts.rows), ("unjudged", r.counts.unjudged),
      ("constants", r.counts.constants), ("modules", r.counts.modules)])]

/-- src: `ScmdCheck/Cert.lean:93-94` (`verdictName`), read back. -/
def verdict? : String → Option Verdict
  | "pass" => some .pass
  | "fail" => some .fail
  | "missing" => some .missing
  | _ => none

/-- A certificate `scmd-check certify` wrote (`format: scmd-corpus-rule-certificate/1`): its identity, pin, status
and each article's verdict. src: `ScmdCheck/Cert.lean:330-369` (`subject`, `status`, `articles`). -/
def cert? (j : Json) : Option CertObs := do
  let format ← str? j "format"
  let subject ← obj? j "subject"
  let databaseId := str? subject "database_id"
  let pinned := str? subject "pinned"
  let green ← match str? j "status" with
    | some "green" => some true
    | some "red" => some false
    | _ => none
  let arts ← match obj? j "articles" with
    | some (.arr xs) => xs.toList.mapM fun a => do
        let k ← str? a "article"
        let v ← (str? a "verdict").bind verdict?
        pure (k, v)
    | _ => none
  pure { format, databaseId, pinned, green, articles := arts }

/-- The envelope. -/
def envelope? (j : Json) : Option Obs := do
  let exit ← nat? j "exit"
  let release ← match obj? j "release" with
    | none | some .null => some none
    | some r => (releaseEnvelope? r).map some
  let cert ← match obj? j "certificate" with
    | none | some .null => some none
    | some c => (cert? c).map some
  pure { exit, release, cert }

/-- Bytes to JSON (UTF-8, then `Json.parse`). -/
def json? (b : ByteArray) : Option Json :=
  (String.fromUTF8? b).bind (fun s => (Json.parse s).toOption)

/-- **The corpus observable.** `read` is the trusted parser: bytes of an envelope to an `Obs`. -/
def observable : Core.Observable Scmd.Corpus.surface :=
  { id := "corpus-envelope", instrument := "scmd-bench-v6b", channel := .exec,
    read := fun b => (json? b).bind envelope? }

/-! ## IO -/

/-- Read and parse a JSON file. -/
def readJson (p : System.FilePath) : IO Json := do
  match Json.parse (← IO.FS.readFile p) with
  | .ok j => pure j
  | .error e => throw (IO.userError s!"{p}: {e}")

/-- `inspect <dir>`: the release's identity and counts, from its own two files. -/
def inspect (dir : System.FilePath) : IO (ReleaseFile × ManifestFile × Obs) := do
  let some r := releaseFile? (← readJson (dir / "RELEASE.json"))
    | throw (IO.userError s!"{dir}/RELEASE.json: not a release record")
  let some m := manifestFile? (← readJson (dir / "MANIFEST.json"))
    | throw (IO.userError s!"{dir}/MANIFEST.json: not a manifest")
  let some ro := releaseObs? r m
    | throw (IO.userError s!"{dir}: RELEASE.json and MANIFEST.json record different database_id")
  pure (r, m, { exit := 0, release := some ro, cert := none })

/-- A certificate file `scmd-check certify --out` wrote. -/
def readCertificate (p : System.FilePath) : IO CertObs := do
  let some c := cert? (← readJson p) | throw (IO.userError s!"{p}: not a corpus rule certificate")
  pure c

/-- The release as the checkers read it: `ScmdCheck.Load.load`, the loader `Release.loaderFaithful` names. Reads and
hashes every file; for small releases only. -/
def loadFlat (dir : System.FilePath) : IO (ScmdCheck.Flat × ScmdCheck.Load.Seen) := ScmdCheck.Load.load dir

/-- The proved checkers, in process, on a loaded release: the certificate the model predicts
(`Scmd.Corpus.predictCert`), with the loaded `Flat` as model state. -/
def certifyInProcess (dir : System.FilePath) (pinHex : Option String) : IO CertObs := do
  let (f, _) ← loadFlat dir
  pure (Scmd.Corpus.predictCert { flat := f, release := default } pinHex)

/-! ## The parity comparison (`Scmd.Corpus.Parity`) -/

open Scmd.Corpus.Parity in
/-- A diff entry as JSON: `{"key", "left", "right"}` (`null` for an absent side). -/
def diffEntryToJson (e : DiffEntry) : Json :=
  Json.mkObj [("key", e.key), ("left", match e.left with | some x => Json.str x | none => Json.null),
    ("right", match e.right with | some x => Json.str x | none => Json.null)]

open Scmd.Corpus.Parity in
def diffEntry? (j : Json) : Option DiffEntry := do
  let key ← str? j "key"
  let side (k : String) : Option (Option String) := match obj? j k with
    | none | some .null => some none
    | some (.str x) => some (some x)
    | some _ => none
  pure { key, left := ← side "left", right := ← side "right" }

open Scmd.Corpus.Parity in
/-- **The comparison's observable.** `read` is the trusted parser: a JSON array of diff entries, the bytes the
comparison prints (`Smoke/Corpus.lean parity-manifest|parity-sufficiency`). -/
def diffObservable : Core.Observable Scmd.Corpus.Parity.surface :=
  { id := "release-diff-json", instrument := "scmd-lp release-diff", channel := .script,
    read := fun b => do
      match ← json? b with
      | .arr xs => xs.toList.mapM diffEntry?
      | _ => none }

/-- A `MANIFEST.json`'s `files` table, as a hash map. -/
def manifestFiles (dir : System.FilePath) : IO (Std.HashMap String String) := do
  let j ← readJson (dir / "MANIFEST.json")
  match j.getObjVal? "files" with
  | .ok (.obj kvs) =>
    pure (kvs.foldl (fun m k v => m.insert k ((v.getStr?.toOption).getD "")) {})
  | _ => throw (IO.userError s!"{dir}/MANIFEST.json: no files object")

open Scmd.Corpus.Parity in
/-- **The comparison actuator, manifests**: every path whose sha256 differs between `a/MANIFEST.json` and
`b/MANIFEST.json` (`files`), sorted by path. Read-only. -/
def diffManifests (a b : System.FilePath) : IO (List DiffEntry) := do
  let fa ← manifestFiles a
  let fb ← manifestFiles b
  let mut out : Array DiffEntry := #[]
  for (k, v) in fa.toList do
    if fb.get? k != some v then out := out.push { key := k, left := some v, right := fb.get? k }
  for (k, v) in fb.toList do
    if !fa.contains k then out := out.push { key := k, left := none, right := some v }
  pure (out.qsort (fun x y => x.key < y.key)).toList

open Scmd.Corpus.Parity in
/-- **The comparison actuator, lines**: every 1-based line number at which `a/<file>` and `b/<file>` differ (a line
present on one side only included). Streams both files, at most `fuel` lines; read-only. -/
def diffLinesLoop (ha hb : IO.FS.Handle) : Nat → Nat → Array DiffEntry → IO (Array DiffEntry)
  | 0, _, acc => pure acc
  | fuel + 1, n, acc => do
    let la ← ha.getLine
    let lb ← hb.getLine
    if la.isEmpty && lb.isEmpty then return acc
    let strip (s : String) : Option String :=
      if s.isEmpty then none else some ((s.dropEndWhile (· == '\n')).toString)
    let (x, y) := (strip la, strip lb)
    diffLinesLoop ha hb fuel (n + 1) (if x != y then acc.push { key := toString n, left := x, right := y } else acc)

open Scmd.Corpus.Parity in
/-- `diffLinesLoop` over two files, with a fuel of 10⁹ lines (a release's largest line file holds ~1.3 × 10⁶). -/
def diffLines (a b : System.FilePath) (file : String) : IO (List DiffEntry) := do
  let ha ← IO.FS.Handle.mk (a / file) .read
  let hb ← IO.FS.Handle.mk (b / file) .read
  pure (← diffLinesLoop ha hb 1000000000 1 #[]).toList

end Scmd.Corpus.Observable
