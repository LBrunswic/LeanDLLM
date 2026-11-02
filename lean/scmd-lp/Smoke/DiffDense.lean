import Scmd.Evidence.DiffDense
/-!
# Smoke.DiffDense — the guard before and after the dense inversion (#21)

    lake env lean --run Smoke/DiffDense.lean [LOG]

Replays `tools/evidence/diff_dense.py`'s inversion log against `Scmd.Evidence.DiffDense.model` (Lean's
`textGuard` on drawn and sent), prints the computed status, how many candidates the inversion actually rewrote,
whether every pair differs only inside canonical locals, and whether Python's guard agrees with itself across the
inversion too. Exit 1 unless `corroborated`, every line parsed, and no pair differs outside a local.
-/

open Scmd.Evidence Scmd.Evidence.DiffDense

def main (args : List String) : IO Unit := do
  let path := args.headD logPath
  let some ls := logLines (← IO.FS.readBinFile path) | do IO.println "not UTF-8"; IO.Process.exit 1
  let parsed := ls.map parseLine
  let xs := parsed.filterMap id
  let bad := parsed.length - xs.length
  let t := (xs.map classOf).foldl Tally.add Tally.zero
  let rewritten := (xs.filter (fun x => x.drawn != x.sent)).length
  let notLocal := (xs.filter (fun x => !x.onlyLocals)).length
  let pyFlip := (xs.filter (fun x => (x.pyDrawn == "-") != (x.pySent == "-"))).length
  let refusedBoth := (xs.filter (fun x => (Scmd.Verify.textGuard x.drawn).isSome && (Scmd.Verify.textGuard x.sent).isSome)).length
  let kinds := (xs.map (·.kind)).eraseDups.map (fun k => (k, (xs.filter (·.kind == k)).length))
  IO.println s!"{path}: {xs.length} candidates, {bad} unparsed; {rewritten} rewritten by the inversion; kinds {kinds}"
  IO.println s!"  DenseLink: {t.corroborating} corroborating, {t.refuting} refuting; status {repr t.status}"
  IO.println s!"  Lean guard refuses both drawn and sent: {refusedBoth}; pairs differing outside a canonical local: {notLocal}; Python guard flips: {pyFlip}"
  for x in (xs.filter (fun x => classOf x == .refuting)).take 5 do
    IO.println s!"  REFUTING: drawn {repr (String.ofList (x.drawn.toList.take 120))} sent {repr (String.ofList (x.sent.toList.take 120))}"
  if bad != 0 || notLocal != 0 || t.status != .corroborated then IO.Process.exit 1
