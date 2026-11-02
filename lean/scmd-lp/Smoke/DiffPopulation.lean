import ScmdReal.Evidence.DiffPopulation
/-!
# Smoke.DiffPopulation — every epoch of the stream iterates exactly its population's universe (#13)

    lake env lean --run Smoke/DiffPopulation.lean [DUMP]

Reads `tools/evidence/diff_checkpoint.py`'s dump (`R` and `O` lines), instantiates the view's rows, replays each
observed epoch against `ScmdReal.Evidence.DiffPopulation.model` (A0 and A1 at phase 0) and prints the computed
status. Exit 1 unless `corroborated` with every line parsed.
-/

open Scmd.Evidence ScmdReal.Evidence.DiffPopulation

def main (args : List String) : IO Unit := do
  let path := args.headD Scmd.Evidence.DiffCheckpoint.dumpPath
  let some ls := logLines (← IO.FS.readBinFile path) | do IO.println "not UTF-8"; IO.Process.exit 1
  let mut d : Scmd.Evidence.DiffCheckpoint.Dump := {}
  let mut bad := 0
  for l in ls do
    match d.add l with
    | some d' => d := d'
    | none => bad := bad + 1
  let V := viewRows d
  let mut t := Tally.zero
  for (pop, e, rows) in d.epochs.reverse do
    let p := popOf pop
    let pred := p.universe V noSub 0
    let c := Core.classify (model V noSub) domain () { n := 0, input := (p, 0), obs := rows }
    t := t.add c
    IO.println s!"  {pop} epoch {e}: {rows.length} rows iterated, universe {pred.length}: {repr c}"
  IO.println s!"{path}: {bad} unparsed; view rows {V.n}; PopulationLink: {t.corroborating} corroborating, {t.refuting} refuting; status {repr t.status}"
  if bad != 0 || t.status != .corroborated then IO.Process.exit 1
