import Lean.Data.Json
import Scmd.Evidence.DiffCheckpoint
/-!
# Smoke.DiffCheckpoint — replay the smoke runs' checkpoint `data_position`s against `positionAfter` (#10)

    lake env lean --run Smoke/DiffCheckpoint.lean [DUMP]

1. Parses `tools/evidence/diff_checkpoint.py`'s dump.
2. Re-reads every checkpoint's `<stem>.meta.json` with Lean's JSON parser and requires its `data_position` equal
   the dump's transcription (the observable is the file).
3. For each stream configuration, builds the epoch order (`orderWith`, at Python's keys and the recorded
   primitives), the exact bytes `indexDigest`/`bucketedDigest` hash (`indexBytes`, `bucketedBytes`), hashes them
   with coreutils' `sha256sum`, and instantiates `Hash` with that table (`hashOf`).
4. Replays every checkpoint against `Scmd.Evidence.DiffCheckpoint.model` and prints the computed status.

Exit 1 on any unparsed line, any meta disagreement, or a status other than `corroborated`.
-/

open Lean Scmd.Assembly Scmd.Assembly.External Scmd.Evidence Scmd.Evidence.DiffCheckpoint

def sha256sum (b : ByteArray) : IO String := do
  let child ← IO.Process.spawn { cmd := "sha256sum", stdin := .piped, stdout := .piped, stderr := .null }
  let (stdin, child) ← child.takeStdin
  stdin.write b
  stdin.flush
  let _ := stdin
  let out ← child.stdout.readToEnd
  let _ ← child.wait
  pure (String.ofList (out.toList.take 64))

def metaPosition (path : String) : IO (Option DataPosition) := do
  let s ← IO.FS.readFile path
  match Json.parse s with
  | .error _ => pure none
  | .ok j =>
    let dp := (j.getObjVal? "data_position").toOption
    pure do
      let dp ← dp
      let n := fun (k : String) => (dp.getObjValAs? Nat k).toOption
      pure { epoch := ← n "epoch", epochSeed := ← n "epoch_seed", cursor := ← n "cursor",
             examplesSeen := ← n "examples_seen",
             samplerIndexSha256 := ← (dp.getObjValAs? String "sampler_index_sha256").toOption }

def main (args : List String) : IO Unit := do
  let path := args.headD dumpPath
  let some ls := logLines (← IO.FS.readBinFile path) | do IO.println "not UTF-8"; IO.Process.exit 1
  let mut d : Dump := {}
  let mut bad := 0
  for l in ls do
    match d.add l with
    | some d' => d := d'
    | none => bad := bad + 1
  let ck := d.ckpts.reverse
  IO.println s!"{path}: {ls.length} records, {bad} unparsed; {ck.length} checkpoints, universes {d.univs.map (fun (n, u) => (n, u.length))}"
  -- 2. the meta files
  let mut metaBad := 0
  for x in ck do
    match ← metaPosition x.metaPath with
    | some p => if p != x.pos then metaBad := metaBad + 1; IO.println s!"  META differs: {x.metaPath}"
    | none => metaBad := metaBad + 1; IO.println s!"  META unreadable: {x.metaPath}"
  IO.println s!"  meta.json re-read: {ck.length - metaBad}/{ck.length} equal the transcription"
  -- 3. the digest table
  let R := d.rng
  let tabs := d.keyTabs
  let keyOf := keyOfTabs tabs
  let mut tab : List (ByteArray × String) := []
  let mut done : List (String × Nat × Nat × Nat) := []
  for x in ck do
    let c := x.cfg d
    let e := epochAfter c.univ.length c.eb x.step
    let key := (x.univ, e, x.seed, x.mb)
    if !done.contains key then
      done := key :: done
      let b1 := indexBytes (orderWith R c keyOf e)
      let h1 ← sha256sum b1
      let b2 := bucketedBytes c.microBatch h1
      let h2 ← sha256sum b2
      tab := (b1, h1) :: (b2, h2) :: tab
      IO.println s!"  order {x.univ} epoch {e} mb {x.mb}: {b1.size} index bytes, bucketed digest {h2}"
  let H := hashOf tab
  -- 4. the replay
  let mut t := Tally.zero
  for x in ck do
    let p := positionWith R H (x.cfg d) keyOf x.step
    let cl := Core.classify (model R H (x.cfg d) keyOf) domain () { n := 0, input := x.step, obs := x.pos }
    t := t.add cl
    if cl != .corroborating then
      IO.println s!"  MISMATCH {x.run} step {x.step}: lean {repr p} recorded {repr x.pos}"
  IO.println s!"  CkptLink: {t.corroborating} corroborating, {t.refuting} refuting; status {repr t.status}"
  if bad != 0 || metaBad != 0 || t.status != .corroborated then IO.Process.exit 1
