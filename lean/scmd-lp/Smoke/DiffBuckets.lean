import Scmd.Evidence.DiffBuckets
/-!
# Smoke.DiffBuckets — replay `tools/evidence/diff_buckets.py`'s pooled calls against the serial keys (#9)

    lake env lean --run Smoke/DiffBuckets.lean [DIR]

Reads `DIR/serial.tsv` into `Table`, `DIR/pooled.tsv` into observations, replays them against
`Scmd.Evidence.DiffBuckets.model table.key` and prints the computed status, how many keys were compared, the first
mismatching rows, and (reported beside the link) whether the pooled and serial streams' `sampler_index_sha256`
agree (`digests.tsv`). Exit 1 unless the status is `corroborated`, every line parsed and the digests agree.
-/

open Scmd.Evidence Scmd.Evidence.DiffBuckets

def readLines (p : String) : IO (List String) := do
  let some ls := logLines (← IO.FS.readBinFile p) | throw (IO.userError s!"{p}: not UTF-8")
  pure ls

def main (args : List String) : IO Unit := do
  let dir := args.headD logDir
  let serial ← readLines (dir ++ "/serial.tsv")
  let pooled ← readLines (dir ++ "/pooled.tsv")
  let sp := serial.map parseLine
  let pp := pooled.map parseLine
  let bad := (sp.filter Option.isNone).length + (pp.filter Option.isNone).length
  let T := Table.ofLines (sp.filterMap id)
  let obs : List (Core.Observation surface) :=
    ((pp.filterMap id).zip (List.range pp.length)).map (fun ((e, rows, ks), n) => { n, input := (e, rows), obs := ks })
  let cs := obs.map (Core.classify (model T.key) domain ())
  let st := (cs.foldl Tally.add Tally.zero)
  let nKeys := (obs.map (fun o => o.obs.length)).sum
  IO.println s!"{dir}: {serial.length} serial epochs, {pooled.length} pooled calls, {nKeys} keys, {bad} unparsed lines"
  IO.println s!"  replay: {st.corroborating} corroborating, {st.refuting} refuting; status {repr st.status}"
  for o in obs do
    let diffs := ((o.input.2.zip o.obs).filter (fun (r, k) => T.key o.input.1 r != k)).take 5
    for (r, k) in diffs do
      IO.println s!"  MISMATCH epoch {o.input.1} row {r}: pooled {k}, serial {T.key o.input.1 r}"
  let dig ← readLines (dir ++ "/digests.tsv")
  let mut digOk := !dig.isEmpty
  for l in dig do
    match fields l with
    | [e, a, b] =>
      IO.println s!"  epoch {e}: pooled-stream digest {a} {if a == b then "=" else "≠"} serial-stream digest {b}"
      if a != b then digOk := false
    | _ => digOk := false
  if bad != 0 || st.status != .corroborated || !digOk then IO.Process.exit 1
