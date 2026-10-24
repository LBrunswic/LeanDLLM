import Scmd.Evidence.DiffDecode
/-!
# Smoke.DiffDecode — replay `tools/evidence/diff_decode.py`'s dump against `Scmd.Tok.decodeProof` (#18)

    lake env lean --run Smoke/DiffDecode.lean [DUMP]

Parses the dump, instantiates the tokenizer and the proof environments from it, replays every decoded id list
against `Scmd.Evidence.DiffDecode.model` and prints the computed status and the first mismatches. Exit 1 unless
`corroborated` with every line parsed.
-/

open Scmd.Evidence Scmd.Evidence.DiffDecode

def main (args : List String) : IO Unit := do
  let path := args.headD dumpPath
  let some ls := logLines (← IO.FS.readBinFile path) | do IO.println "not UTF-8"; IO.Process.exit 1
  let mut d : Dump := {}
  let mut bad := 0
  for l in ls do
    match d.add l with
    | some d' => d := d'
    | none => bad := bad + 1
  let T := d.tok
  let envOf := fun (_ _ row : Nat) => d.env row
  let log := d.log
  let t := (log.map (Core.classify (model T envOf) domain ())).foldl Tally.add Tally.zero
  let nText := (log.filter (·.obs.isSome)).length
  IO.println s!"{path}: {ls.length} records, {bad} unparsed; {log.length} decodes ({nText} texts, {log.length - nText} refusals), {d.ctx.length} rows"
  IO.println s!"  DecodeLink: {t.corroborating} corroborating, {t.refuting} refuting; status {repr t.status}"
  let mut shown := 0
  for x in log do
    let p := predictWith T envOf x.input
    if p != x.obs && shown < 5 then
      shown := shown + 1
      IO.println s!"  MISMATCH row {x.input.2.2.1}: lean {repr (p.map (fun s => String.ofList (s.toList.take 100)))} python {repr (x.obs.map (fun s => String.ofList (s.toList.take 100)))}"
  if bad != 0 || t.status != .corroborated then IO.Process.exit 1
