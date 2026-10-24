import Scmd.Corpus.Observable
import Scmd.Store.Observable
import Scmd.Verify.Observable
import Scmd.Score.Observable
/-!
# Smoke.Corpus — read the releases, a certificate, one gen-1 run, a verdict file and a score through the observables

Not part of a library. Run from the package root:

    lake env lean --run Smoke/Corpus.lean                         # the smoke
    lake env lean --run Smoke/Corpus.lean parity-manifest A B     # the parity comparison's actuator (JSON on stdout)
    lake env lean --run Smoke/Corpus.lean parity-sufficiency A B

1. `inspect` of both releases (the v6b one `scmd-check` certifies, the v6a one gen-1 reads): `RELEASE.json` +
   `MANIFEST.json` through `Scmd.Corpus.Observable`, compared with `Scmd.Corpus.pinnedRelease` / `betaRelease`.
2. The v6b certificate (`Scmd.Corpus.v6bCertPath`) through `readCertificate`, compared with the observation
   `Scmd.Corpus.v6bCertObservation` records.
3. The parity comparison of the two `MANIFEST.json` (`diffManifests`) against D-B5's accepted file exceptions.
4. One gen-1 run (`micro-v6`, node1's v6 smoke box): the SQLite index's answer to a steps and an evals query (the
   store's observable, through the `sqlite3` CLI, read-only, `immutable=1`) against the replay of its journal (the
   model), the run row, and a checkpoint's `.meta.json` with its `.done` check.
5. A `verdicts.jsonl` line through `Scmd.Verify.Observable`, and an `[S43f]` `measurements.json` and `floor.json`
   through `Scmd.Score.Observable`.
Read-only throughout.
-/

open Lean Scmd.Corpus Scmd.Store

def certEvidence : System.FilePath :=
  ".lake/packages/scmd-check/lean/scmd-check/evidence/cert-70e038.json"
def storeDb : System.FilePath := "/data/scmd/scratch/v6/wp-l-smoke/run1/box/metrics.sqlite3"
def runId : String := "micro-v6-scmd-20261020T225301Z-ec9ba533-8a4e0c37"
def runDir : System.FilePath := "/data/scmd/scratch/v6/wp-l-smoke/run1/box/runs" / runId
def verdictsFile : System.FilePath := "/data/scmd/data/s43f_v1/verdicts/none/seed2/epoch16.jsonl"
def measurementsFile : System.FilePath := "/data/scmd/data/s43f_v1/score/measurements.json"
def floorFile : System.FilePath := "/data/scmd/data/s43f_v1/floor/floor.json"

def showF (x : Float) : String := toString x
def showOF : Option Float → String
  | some x => showF x
  | none => "null"

def printDiff (es : List Scmd.Corpus.Parity.DiffEntry) : IO Unit :=
  IO.println (Json.arr (es.map Scmd.Corpus.Observable.diffEntryToJson).toArray).compress

/-- Record a failed comparison: the smoke's exit code is evidence only if a `false` makes it non-zero. -/
def chk (fails : IO.Ref (List String)) (label : String) (b : Bool) : IO Unit :=
  unless b do fails.modify (label :: ·)

def smoke (fails : IO.Ref (List String)) : IO Unit := do
  -- 1. both releases
  for (dir, want, name) in [(pinnedPath, pinnedRelease, "v6b"), (betaPath, betaRelease, "v6a")] do
    let (r, m, o) ← Scmd.Corpus.Observable.inspect dir
    let some ro := o.release | throw (IO.userError "inspect returned no release")
    IO.println s!"release {name}  {dir}"
    IO.println s!"  database_id  {ro.databaseId}  format {ro.format}"
    IO.println s!"  counts       rows {ro.counts.rows}  unjudged {ro.counts.unjudged}  constants {ro.counts.constants}  modules {ro.counts.modules}"
    IO.println s!"  manifest     constitutional {m.constitutional}  target_theorems {m.targetTheorems}  features {m.features}  release.json files {r.files.length}"
    IO.println s!"  matches Scmd.Corpus.{name} record: {ro == want}"
    chk fails s!"release {name} record" (ro == want)
    let env := Json.mkObj [("exit", (0 : Nat)), ("release", Scmd.Corpus.Observable.releaseToJson ro),
      ("certificate", Json.null)]
    let back := Scmd.Corpus.Observable.observable.read env.compress.toUTF8
    IO.println s!"  envelope round-trip: {back == some o}"
    chk fails s!"release {name} round-trip" (back == some o)
  -- 2. the v6b certificate
  let c ← Scmd.Corpus.Observable.readCertificate v6bCertPath
  IO.println s!"certificate  {v6bCertPath}: format {c.format} green {c.green} database_id {c.databaseId}"
  for (k, v) in c.articles do
    IO.println s!"  {k}: {repr v}"
  let cc := v6bCert
  let certOk := c.databaseId == cc.databaseId && c.pinned == cc.pinned && c.green == cc.green && c.articles == cc.articles
  IO.println s!"  matches Scmd.Corpus.v6bCert (id, pin, status, articles): {certOk}"
  chk fails "v6b certificate" certOk
  let c0 ← Scmd.Corpus.Observable.readCertificate certEvidence
  IO.println s!"certificate  {certEvidence} (package evidence): green {c0.green} database_id {c0.databaseId}"
  -- 3. the parity comparison, manifests
  let t0 ← IO.monoMsNow
  let d ← Scmd.Corpus.Observable.diffManifests betaPath pinnedPath
  let t1 ← IO.monoMsNow
  IO.println s!"parity manifest diff: {d.length} entries in {t1 - t0} ms; equals D-B5's accepted file exceptions: {Scmd.Corpus.Parity.sameEntries d Scmd.Corpus.Parity.acceptedFileDiff}"
  chk fails "parity manifest diff" (Scmd.Corpus.Parity.sameEntries d Scmd.Corpus.Parity.acceptedFileDiff)
  let bytes := (Json.arr (d.map Scmd.Corpus.Observable.diffEntryToJson).toArray).compress.toUTF8
  IO.println s!"  read back through the comparison's observable: {Scmd.Corpus.Observable.diffObservable.read bytes == some d}"
  chk fails "parity diff read-back" (Scmd.Corpus.Observable.diffObservable.read bytes == some d)
  let ds ← Scmd.Corpus.Observable.diffLines betaPath pinnedPath "sufficiency.jsonl"
  IO.println s!"parity sufficiency diff: {ds.length} lines; equals D-B5's accepted budget labels: {Scmd.Corpus.Parity.sameEntries ds Scmd.Corpus.Parity.acceptedSufficiencyDiff}"
  chk fails "parity sufficiency diff" (Scmd.Corpus.Parity.sameEntries ds Scmd.Corpus.Parity.acceptedSufficiencyDiff)
  -- 4. a gen-1 run: the index's answer against the journal's replay
  let journal ← IO.FS.readBinFile (runDir / "metrics.jsonl")
  for q in [Query.steps runId, Query.evals runId] do
    let bytes ← Scmd.Store.Observable.runQuery storeDb q
    match Scmd.Store.Observable.observation 0 q bytes, Scmd.Store.Observable.journalAnswer q journal with
    | some obs, some pred =>
      let n := match obs.obs with | .steps rs => rs.length | .evals rs => rs.length
      IO.println s!"store {repr q}: index answered {n} rows; the journal's replay is near it: {Scmd.Store.model.near q pred obs.obs}"
      chk fails s!"store {repr q} near" (Scmd.Store.model.near q pred obs.obs)
    | none, _ => IO.println s!"store {repr q}: the index's bytes did not read as this query's answer"; chk fails s!"store {repr q} read" false
    | _, none => IO.println s!"store {repr q}: the journal did not parse"; chk fails s!"store {repr q} journal" false
  let rs ← Scmd.Store.Observable.readJournal (runDir / "metrics.jsonl")
  let steps := replaySteps rs []
  IO.println s!"run journal  {rs.length} records, {steps.length} step rows; checked replay ok: {(replayStepsChecked rs []).isSome}"
  chk fails "journal checked replay" (replayStepsChecked rs []).isSome
  match replayRun rs none with
  | some run =>
    IO.println s!"run          {run.runId} arm {run.arm} tier {run.tier} status {repr run.status} finished_at {run.finishedAt} heartbeat_at {run.heartbeatAt} n_params {run.nParams}"
    IO.println s!"             corpus_id {run.corpusId} tokenizer {run.tokenizerId} git {run.gitSha} dirty {run.gitDirty}"
    match steps.head? with
    | some s =>
      IO.println s!"step_metric  step {s.step} epoch {s.epoch} loss {showF s.loss} lr {showF s.lr} tokens {showF s.tokens} ptr_frac_gold {showOF s.ptrFracGold} valid {s.valid (some run.clipNorm)}"
    | none => IO.println "step_metric  (none)"
  | none => IO.println "run          (no run record)"; chk fails "run record" false
  let (cm, ok) ← Scmd.Store.Observable.readCheckpoint (runDir / "ckpt" / "step_00000100").toString
  IO.println s!"checkpoint   step {cm.step} epoch {cm.epoch} schema {cm.schema} cursor {cm.dataPosition.cursor} epoch_seed {cm.dataPosition.epochSeed} done-marker ok {ok}"
  chk fails "checkpoint done-marker" ok
  -- 5. a verdict file, a score, a floor
  let vs ← Scmd.Verify.Observable.readVerdicts verdictsFile
  IO.println s!"verdicts     {verdictsFile}: {vs.length} lines"
  match vs.head? with
  | some (r, v) =>
    let line := (Json.mkObj [("target", r.target), ("const", r.const), ("module", r.module),
      ("proof_sha", r.proofSha), ("verdict", r.verdict), ("reason", r.reason)]).compress
    IO.println s!"             first: {r.target} {repr v}; observable reads the line back as {repr (Scmd.Verify.Observable.observable.read line.toUTF8)}"
  | none => pure ()
  let ms ← Scmd.Score.Observable.readMeasurements measurementsFile
  IO.println s!"measurements {measurementsFile}: {(ms.rows.getD []).length} rows"
  for r in (ms.rows.getD []).take 3 do
    IO.println s!"             {r.key}: {repr r.measured} {r.verdict}"
  let fl ← Scmd.Score.Observable.readFloor floorFile
  IO.println s!"floor        {floorFile}: battery {fl.battery.length} (equals Scmd.Score.External.battery: {fl.battery == Scmd.Score.External.battery}), {fl.reachable.length} of {fl.nTargets} reachable"
  chk fails "floor battery" (fl.battery == Scmd.Score.External.battery)

def main (args : List String) : IO Unit := do
  match args with
  | ["parity-manifest", a, b] => printDiff (← Scmd.Corpus.Observable.diffManifests a b)
  | ["parity-sufficiency", a, b] => printDiff (← Scmd.Corpus.Observable.diffLines a b "sufficiency.jsonl")
  | _ =>
    let fails ← IO.mkRef ([] : List String)
    smoke fails
    let fs ← fails.get
    if fs.isEmpty then IO.println "smoke: every comparison true"
    else
      IO.eprintln s!"smoke: {fs.length} comparison(s) false: {fs.reverse}"
      IO.Process.exit 1
