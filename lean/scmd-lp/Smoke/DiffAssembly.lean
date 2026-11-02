import Scmd.Evidence.DiffAssembly
/-!
# Smoke.DiffAssembly — replay `tools/evidence/diff_assembly.py`'s dump against `load` / `collate`

    lake env lean --run Smoke/DiffAssembly.lean [DUMP] [SHARD_DIR | -]

1. Parses the dump (`Scmd.Evidence.DiffAssembly.Dump.add`, every line must parse) and instantiates
   `Dump.params`.
2. **Byte cross-check** (skipped with `-`): re-decodes every dumped example (`Scmd.Assembly.Shard.exampleAt`) and
   every dumped universe entry (`entryAt` over `posArray`) from the shard's own bytes and requires them equal.
3. Replays the assembly-level log (`L` records) against `loadModel`, and the batch-level logs (`B` records, kind
   `train` and `draw`) against the package's probe model `Scmd.Assembly.External.model`, printing each computed
   status and the first mismatching fields.

Exit 1 on any unparsed line, any byte disagreement, or any status other than `corroborated`.
-/

open Scmd.Assembly Scmd.Evidence Scmd.Evidence.DiffAssembly

def readF (dir f : String) : IO ByteArray := IO.FS.readBinFile (dir ++ "/" ++ f)

def batchDiff (p o : Batch) : List String :=
  [("lt", p.lt == o.lt), ("ly", p.ly == o.ly), ("lp", p.lp == o.lp), ("K", p.K == o.K), ("target", p.target == o.target),
   ("targetMask", p.targetMask == o.targetMask), ("proof", p.proof == o.proof), ("proofMask", p.proofMask == o.proofMask),
   ("premise", p.premise == o.premise), ("premiseLen", p.premiseLen == o.premiseLen),
   ("premiseMask", p.premiseMask == o.premiseMask), ("premiseRole", p.premiseRole == o.premiseRole),
   ("slotHandle", p.slotHandle == o.slotHandle), ("premiseOwnLen", p.premiseOwnLen == o.premiseOwnLen),
   ("k", p.k == o.k)].filterMap (fun (n, b) => if b then none else some n)

def asmDiff (p o : AsmObs) : List String :=
  [("k", p.k == o.k), ("target", p.target == o.target), ("proof", p.proof == o.proof), ("premises", p.premises == o.premises),
   ("role", p.role == o.role), ("handle", p.handle == o.handle), ("slotConsts", p.slotConsts == o.slotConsts),
   ("tiers", p.tiers == o.tiers)].filterMap (fun (n, b) => if b then none else some n)

def main (args : List String) : IO Unit := do
  let path := args.headD dumpPath
  let shard := (args.drop 1).headD shardDir
  let some ls := logLines (← IO.FS.readBinFile path) | do IO.println "not UTF-8"; IO.Process.exit 1
  let mut d := Dump.empty
  let mut bad := 0
  for l in ls do
    match d.add l with
    | some d' => d := d'
    | none =>
      bad := bad + 1
      if bad ≤ 3 then IO.println s!"  UNPARSED: {String.ofList (l.toList.take 120)}"
  IO.println s!"{path}: {ls.length} records, {bad} unparsed; {d.examples.length} examples, {d.univ.length} universe entries, {d.loads.length} loads, {d.batches.length} batches"
  let mut okAll := bad == 0
  -- 2. the byte cross-check
  if shard != "-" then
    let ex := shard ++ "/examples"
    let F : Scmd.Assembly.Shard.ExampleFiles :=
      { const := ← readF ex "const.i64", target := ← readF ex "target.i32", targetOff := ← readF ex "target.off",
        targetHoles := ← readF ex "target_holes.i32", targetHolesOff := ← readF ex "target_holes.off",
        proof := ← readF ex "proof.i32", proofOff := ← readF ex "proof.off", proofHoles := ← readF ex "proof_holes.i32",
        proofHolesOff := ← readF ex "proof_holes.off", w := ← readF ex "w.i32", wOff := ← readF ex "w.off",
        d1 := ← readF ex "d1.i32", d1Off := ← readF ex "d1.off" }
    let mut exBad := 0
    for (r, x) in d.examples do
      match Scmd.Assembly.Shard.exampleAt F r with
      | some y =>
        if !(y.const == x.const && y.w == x.w && y.d1 == x.d1 && y.target == x.target && y.proof == x.proof) then
          exBad := exBad + 1
          if exBad ≤ 3 then IO.println s!"  BYTES: example row {r} differs from the dump"
      | none =>
        exBad := exBad + 1
        IO.println s!"  BYTES: example row {r} does not decode"
    let un := shard ++ "/universe"
    let G : Scmd.Assembly.Shard.UniverseFiles :=
      { ids := ← readF un "ids.i64", role := ← readF un "role.u8", view := ← readF un "view.i32",
        viewOff := ← readF un "view.off", viewHoles := ← readF un "view_holes.i32",
        viewHolesOff := ← readF un "view_holes.off", d1 := ← readF un "d1.i32", d1Off := ← readF un "d1.off",
        segs := ← readF un "segs.i32", segsOff := ← readF un "segs.off" }
    let pos := posArray G
    let mut uBad := 0
    for (c, e) in d.univ do
      if !e.agrees (entryAt G pos c) then
        uBad := uBad + 1
        if uBad ≤ 3 then IO.println s!"  BYTES: universe entry {c} differs from the dump"
    -- the position table against the package's own `UniverseFiles.pos` (a linear scan) on a few entries
    let probe := (d.univ.take 3).map Prod.fst
    let mut posBad := 0
    for c in probe do
      if G.pos c != pos.getD c none then posBad := posBad + 1
    IO.println s!"  bytes: {d.examples.length - exBad}/{d.examples.length} examples and {d.univ.length - uBad}/{d.univ.length} universe entries re-decode equal; posArray = UniverseFiles.pos on {probe.length - posBad}/{probe.length} probes"
    okAll := okAll && exBad == 0 && uBad == 0 && posBad == 0
  -- 3. the assembly-level log
  let P := d.params
  let llog := d.loadLog
  let lcs := llog.map (Core.classify (loadModel P) loadDomain ())
  let lt := lcs.foldl Tally.add Tally.zero
  IO.println s!"  LoadLink: {lt.corroborating} corroborating, {lt.refuting} refuting; status {repr lt.status}"
  let mut shown := 0
  for x in llog do
    let p := predictLoad P x.input
    if p != x.obs && shown < 5 then
      shown := shown + 1
      match p, x.obs with
      | some a, some b => IO.println s!"    MISMATCH load {repr x.input}: fields {asmDiff a b}"
      | _, _ => IO.println s!"    MISMATCH load {repr x.input}: lean {if p.isSome then "ok" else "refused"}, python {if x.obs.isSome then "ok" else "refused"}"
  okAll := okAll && lt.status == .corroborated
  -- the batch-level logs
  for kind in ["train", "draw"] do
    let blog := d.batchLog kind
    let bcs := blog.map (Core.classify (Scmd.Assembly.External.model P) Scmd.Assembly.External.domain ())
    let bt := bcs.foldl Tally.add Tally.zero
    IO.println s!"  AssemblyLink ({kind}): {blog.length} batches, {bt.corroborating} corroborating, {bt.refuting} refuting, {bt.outOfDomain} out of domain; status {repr bt.status}"
    let mut sh := 0
    for x in blog do
      let p := Scmd.Assembly.External.predict P x.input
      if p != x.obs && sh < 5 then
        sh := sh + 1
        match p, x.obs with
        | .batch a, .batch b => IO.println s!"    MISMATCH {kind} batch #{x.n}: fields {batchDiff a b}"
        | _, _ => IO.println s!"    MISMATCH {kind} batch #{x.n}: lean {repr p |>.pretty 60 |>.take 60}"
    okAll := okAll && bt.status == .corroborated
  if !okAll then IO.Process.exit 1
