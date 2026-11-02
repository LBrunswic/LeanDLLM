import ScmdReal.Gpu.Observable

/-!
# Gpu.Smoke — run the GPU observable's computable read on a real bundle

`lake env lean --run ScmdReal/Gpu/Smoke.lean <bundle.tar> [name:numel:optIndex …]` prints `readRaw layout` of the
archive (a ustar of `exit`, `metrics.jsonl`, `ckpt/<stem>.{meta.json,pt}`, `draws.jsonl`, as
`ScmdReal.Gpu.Observable` describes). Not imported by the library: a manual check of the trusted parser against
files the Python wrote (e.g. `torch.save` of a small state dict).
-/

open ScmdReal.Gpu.Observable

def parseSpec (s : String) : Option ParamSpec :=
  match s.splitOn ":" with
  | [n, k, o] => do pure { name := n, numel := ← k.toNat?, optIndex := ← o.toNat? }
  | _ => none

def main (args : List String) : IO Unit := do
  match args with
  | path :: specs =>
    let b ← IO.FS.readBinFile path
    let layout := specs.filterMap parseSpec
    IO.println s!"bytes {b.size}, layout {layout.length} tensors"
    match readRaw layout b with
    | some r => IO.println (repr r)
    | none => IO.println "REFUSED (none)"
  | [] => IO.println "usage: Smoke.lean <bundle.tar> [name:numel:optIndex …]"
