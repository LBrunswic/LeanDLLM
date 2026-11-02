import Scmd.Evidence.DiffDepsRemoved
/-!
# Smoke.DiffDepsRemoved — every `--ablation deps_removed` draw batch withholds the proof (#34)

    lake env lean --run Smoke/DiffDepsRemoved.lean [DUMP]

Parses a `diff_assembly.py --ablation deps_removed` dump, replays its draw batches' `proof_mask` against
`Scmd.Evidence.DiffDepsRemoved.model`, prints the computed status. Exit 1 unless `corroborated` with every line
parsed.
-/

open Scmd.Evidence Scmd.Evidence.DiffDepsRemoved

def main (args : List String) : IO Unit := do
  let path := args.headD dumpPath
  let some ls := logLines (← IO.FS.readBinFile path) | do IO.println "not UTF-8"; IO.Process.exit 1
  let mut d := Scmd.Evidence.DiffAssembly.Dump.empty
  let mut bad := 0
  for l in ls do
    match d.add l with
    | some d' => d := d'
    | none => bad := bad + 1
  let obs := observations d
  let t := (obs.map (Core.classify model domain ())).foldl Tally.add Tally.zero
  let refused := (d.batches.filter (·.batch.isNone)).length
  IO.println s!"{path}: {ls.length} records, {bad} unparsed; {obs.length} deps_removed draw batches ({refused} loads refused)"
  IO.println s!"  DepsRemovedLink: {t.corroborating} corroborating, {t.refuting} refuting; status {repr t.status}"
  if bad != 0 || t.status != .corroborated then IO.Process.exit 1
