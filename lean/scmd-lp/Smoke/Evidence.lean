import Scmd.Evidence.Observable
import Scmd.Tree.Observable
import Scmd.Assembly.Shard
import Std.Data.HashMap
import Std.Data.HashSet
/-!
# Smoke.Evidence — re-derive every replay log of `Scmd/Evidence/` from the world's bytes

Not part of a library. Run from the package root (node1; read-only throughout):

    lake env lean --run Smoke/Evidence.lean            # every harness
    lake env lean --run Smoke/Evidence.lean grammar    # one harness (trainRows stepTokens hashes universeRule
                                                       #   slotLayout sidecar gold grammar)

For each logged observation it fetches the bytes the entry names, parses them through the harness's `read`
(`Scmd.Evidence.Observable`, `Scmd.Tree.Observable`), and prints whether the parsed value EQUALS the logged one.
Where the instrument is Lean itself, it re-derives the value here, from the arrays:

* **#7 trainRows** — `train_rows.json` (Python's recount), then the claim's own left-hand side
  `(consts.filter trainSide).length` over `examples/const.i64` and `splits.json`'s `assignment_by_id`, and
  `decide (TrainRowsStatClaim consts trainSide pinnedSplits)` itself;
* **#11 stepTokens** — every step row of the `micro-v6` journal, each `tokens` as its exact decimal; the stream
  (`n_examples`, `micro_batch`, `accum_steps`) from the journal's `start` event; and each logged input (the step's
  `n_examples` and drained canvases) against `step_canvases.json` (`tools/evidence/step_canvases.py`), sha256 checked;
* **#2/#3 hashes** — the two dump files, the two scripts RE-RUN (stdout), and the recorded ids read from the card's
  and the manifest's own bytes;
* **#6 universeRule** — the rule's unions recounted from `examples/{w,d1}`, `universe/{ids,d1}`;
* **#5 slotLayout** — `slot_layout.json`, then `stored c = slotStream c (own c) (comps c)` evaluated literally (the
  package's `Scmd.View.slotStream`) on universe rows `≡ 0 mod 50`, `own`/`comps` read off `universe/segs`, plus the
  marker, order, `ctors_max`, `ncomp` and companion-view checks;
* **#30 sidecar** — the v5e sidecar's `manifest.json` through `buildObservable` (the exit status from the build's
  `/usr/bin/time` record), and the model state re-read from the v5e view's manifest and the population fixture;
* **#31 gold** — `control.json` through `goldObservable` (exit from `stderr.log`), and the model state re-read
  item by item from `rows.jsonl`, each verdict checked against `verdicts.jsonl`;
* **#26 grammar** — `grammar_table.json` (Python's `grammar_check` over every row), its script RE-RUN, then
  `grammarOk G (rows i)` evaluated here on the sidecar's rows `≡ 0 mod 20`, `G.expand` the tabulated `vocab.expand`.

**The default run re-derives every observation the kernel log counts** (no environment flag): each Python dump is
read AND its script re-run (`checkRerun`; #7, #6, #5, #26, and #2/#3), and every Lean-instrument entry is re-evaluated
from the bytes. `SCMD_EVIDENCE_FULL=1` adds the denser #26 check (`grammarFull20261024`), which is outside the log.

Any mismatch, unreadable file or non-zero exit makes the process exit 1. #11 is now corroborated (the canvas price);
the round-7 dense model it replaced is reported refuted on the same rows, as a check that the finding is kept.
-/

open Lean Scmd.Assembly.Shard

def evidenceDir : String := "/data/scmd/scratch/v6/lp-evidence"
def lp2Root : String := "/home/maxbrain/LeanDLLM-lp2"
def python : String := "/home/maxbrain/miniconda3/envs/scmd/bin/python"

structure Tally where
  ok : Nat := 0
  bad : Nat := 0

def report (t : IO.Ref Tally) (label : String) (good : Bool) (detail : String := "") : IO Unit := do
  IO.println s!"  [{good}] {label}{if good || detail.isEmpty then "" else s!"  -- {detail}"}"
  t.modify fun x => if good then { x with ok := x.ok + 1 } else { x with bad := x.bad + 1 }

def readJson (p : String) : IO Json := do
  match Json.parse (← IO.FS.readFile p) with
  | .ok j => pure j
  | .error e => throw (IO.userError s!"{p}: {e}")

/-- Read `path` through `read` and compare with the recorded observation. -/
def checkFile {α : Type} [DecidableEq α] [Repr α] (t : IO.Ref Tally) (n : Nat) (path : String)
    (read : ByteArray → Option α) (recorded : α) : IO Unit := do
  if !(← System.FilePath.pathExists path) then
    report t s!"#{n} {path}: read equals the recorded observation" false "file absent"
  else
    let bs ← IO.FS.readBinFile path
    match read bs with
    | none => report t s!"#{n} {path}: read equals the recorded observation" false "the observable read nothing"
    | some o =>
      report t s!"#{n} {path} ({bs.size} bytes): read equals the recorded observation" (o = recorded)
        s!"read {(repr o).pretty 100 |>.take 600}"

/-- Run a dump script (stdout only), read its stdout through `read`, compare. -/
def checkRerun {α : Type} [DecidableEq α] [Repr α] (t : IO.Ref Tally) (n : Nat) (script : String)
    (args : List String) (read : ByteArray → Option α) (recorded : α) : IO Unit := do
  let out ← IO.Process.output
    { cmd := python, args := (#[script] ++ args.toArray), cwd := some lp2Root,
      env := #[("PYTHONNOUSERSITE", some "1"), ("PYTHONPATH", some lp2Root)] }
  if out.exitCode != 0 then report t s!"#{n} re-run {script}: exit 0" false s!"exit {out.exitCode}: {(out.stderr.take 300).toString}"
  else match read out.stdout.toUTF8 with
    | none => report t s!"#{n} re-run {script}: stdout reads" false (out.stdout.take 300).toString
    | some o =>
      report t s!"#{n} re-run {script}: its stdout equals the recorded observation" (o = recorded)
        s!"read {(repr o).pretty 100 |>.take 600}"

/-- The `Exit status` and the `Command being timed` tokens of a `/usr/bin/time -v` record. -/
def timeRecord (file : String) : IO (Option Nat × List String) := do
  let ls := (← IO.FS.readFile file).splitOn "\n" |>.map (fun l => l.trimAscii.toString)
  let exit := (ls.find? (·.startsWith "Exit status:")).bind fun l => (l.drop "Exit status:".length).toString.trimAscii.toString.toNat?
  let pre := "Command being timed: \""
  let toks := match ls.find? (·.startsWith pre) with
    | some l =>
      let body := (l.drop pre.length).toString
      let body := if body.endsWith "\"" then (body.dropEnd 1).toString else body
      (body.splitOn " ").filter (!·.isEmpty)
    | none => []
  pure (exit, toks)

/-- `(flag, value)` pairs of an argv (every `--x v`). -/
def flagPairs : List String → List (String × String)
  | f :: v :: r => if f.startsWith "--" && !v.startsWith "--" then (f, v) :: flagPairs r else flagPairs (v :: r)
  | _ => []

def i64s (b : ByteArray) : Array Nat := Id.run do
  let mut a : Array Nat := Array.mkEmpty (b.size / 8)
  for k in [0:b.size / 8] do a := a.push (u64At b (8 * k))
  pure a

def i32s (b : ByteArray) (lo hi : Nat) : Array Int := Id.run do
  let mut a : Array Int := Array.mkEmpty (hi - lo)
  for k in [lo:hi] do a := a.push (i32At b (4 * k))
  pure a

def offs (b : ByteArray) : Array Nat := i64s b

/-- `i < n` with `i % stride = 0`, ascending. -/
def stridedIdx (n stride : Nat) : List Nat := (List.range n).filter (· % (max stride 1) == 0)

/-! ## #7 -/

def trainRows (t : IO.Ref Tally) : IO Unit := do
  IO.println "#7 train rows: Scmd.Evidence.TrainRows.log20261024"
  let log := Scmd.Evidence.TrainRows.log20261024
  let some x0 := log[0]? | report t "log entry 0" false
  checkFile t 0 s!"{evidenceDir}/train_rows.json" Scmd.Evidence.Observable.trainRowsObservable.read x0.obs
  checkRerun t 0 "lean/scmd-lp/tools/evidence/train_rows.py" ["--view", Scmd.View.PostBuild.pinnedViewDir]
    Scmd.Evidence.Observable.trainRowsObservable.read x0.obs
  let some x1 := log[1]? | report t "log entry 1" false
  let v := Scmd.View.PostBuild.pinnedViewDir
  let consts := (i64s (← IO.FS.readBinFile s!"{v}/examples/const.i64")).toList
  let doc ← readJson s!"{v}/splits.json"
  let names := x1.input.split
  let some (.obj side) := (doc.getObjVal? "assignment_by_id").toOption | report t "assignment_by_id" false
  let trainSide : Nat → Bool := fun c =>
    match side.get? (toString c) with
    | some e => names.all fun s => (e.getObjValAs? String s).toOption == some "train"
    | none => false
  let stats := (doc.getObjValAs? Nat "stats" |>.toOption)
  let _ := stats
  let statsTrain := ((doc.getObjVal? "stats").toOption.bind fun s => (s.getObjValAs? Nat "train_rows").toOption).getD 0
  let o : Scmd.Evidence.TrainRows.Obs :=
    { nConst := consts.length, nTrain := (consts.filter trainSide).length, statsTrainRows := statsTrain,
      splitsSha256 := none, constSha256 := none }
  report t s!"#1 Lean recount over {consts.length} rows equals the recorded observation" (o = x1.obs) s!"{repr o}"
  report t "#1 decide (TrainRowsStatClaim consts trainSide pinnedSplits) on the bytes"
    (@decide (Scmd.View.PostBuild.TrainRowsStatClaim consts trainSide Scmd.View.PostBuild.pinnedSplits)
      (inferInstanceAs (Decidable ((consts.filter trainSide).length = Scmd.View.PostBuild.pinnedSplits.trainRows))))
  report t "computed status: corroborated"
    (Core.status (Core.replay Scmd.Evidence.TrainRows.model Scmd.Evidence.TrainRows.domain () log) == .corroborated)

/-! ## #11 -/

/-- One `[ly, [[t, s1, s2, kr], …]]` canvas of `step_canvases.json` (`s2`, `kr` are the FLOP price's, not read). -/
def canvasOf? (j : Json) : Option Scmd.Assembly.External.Canvas := do
  let .arr a := j | none
  let ly ← (a[0]?.bind fun x => (x.getNat?).toOption)
  let .arr ex ← a[1]? | none
  let ex ← ex.toList.mapM fun e => do
    let .arr f := e | none
    pure ((← f[0]?.bind fun x => x.getNat?.toOption), (← f[1]?.bind fun x => x.getNat?.toOption))
  pure ⟨ly, ex⟩

def canvasesOf? (j : Json) : Option (List Scmd.Assembly.External.Canvas) := do
  let .arr a := j | none
  a.toList.mapM canvasOf?

def stepTokens (t : IO.Ref Tally) : IO Unit := do
  IO.println "#11 step tokens: Scmd.Evidence.StepTokens.log20261024 (micro-v6, every step row, priced from its canvases)"
  let lines := (← IO.FS.readFile Scmd.Evidence.StepTokens.microRunJournal).splitOn "\n" |>.filter (!·.isEmpty)
  let js := lines.filterMap fun l => (Json.parse l).toOption
  -- the stream, from the run's own `start` event
  let start := js.find? fun j => (j.getObjValAs? String "event").toOption == some "start"
  let p := start.bind fun j => (j.getObjVal? "payload").toOption
  let spec := p.bind fun j => (j.getObjVal? "spec").toOption
  let dat := p.bind fun j => (j.getObjVal? "data").toOption
  let g (o : Option Json) (k : String) : Option Nat := o.bind fun j => (j.getObjValAs? Nat k).toOption
  report t "start event: data.n_examples = microN, spec.micro_batch × spec.accum_steps = microEb"
    (g dat "n_examples" == some Scmd.Evidence.StepTokens.microN &&
     (do pure ((← g spec "micro_batch") * (← g spec "accum_steps"))) == some Scmd.Evidence.StepTokens.microEb)
  let rows : Std.HashMap Nat ByteArray := lines.foldl (fun m l =>
    match (Json.parse l).toOption.bind Scmd.Evidence.Observable.stepOf? with
    | some s => m.insert s l.toUTF8
    | none => m) {}
  -- the canvases' dump: its sha256, its identity, its rows
  let dump := Scmd.Evidence.StepTokens.canvasDump
  let sha ← IO.Process.output { cmd := "sha256sum", args := #[dump] }
  report t s!"{dump}: sha256 = canvasDumpSha256"
    ((sha.stdout.splitOn " ").head? == some Scmd.Evidence.StepTokens.canvasDumpSha256) sha.stdout
  let doc ← readJson dump
  report t "dump: the run id and config hash are the micro-v6 run's"
    ((doc.getObjValAs? String "run_id").toOption ==
        some "micro-v6-scmd-20261020T225301Z-ec9ba533-8a4e0c37" &&
     (doc.getObjValAs? String "config_hash").toOption ==
        some "8a4e0c374c22e12b936f0b5f67a07f5a8c944273f607aea0c52c98e077faf1f8")
  let some pre := (doc.getObjVal? "pre").toOption.bind canvasesOf? | report t "dump: pre reads" false
  report t s!"dump: pre = preCanvases ({pre.length} batches, {Scmd.Assembly.External.canvasExamples pre} examples)"
    (pre == Scmd.Evidence.StepTokens.preCanvases)
  let some (.arr steps) := (doc.getObjVal? "steps").toOption | report t "dump: steps reads" false
  let dumped : Std.HashMap Nat (Nat × List Scmd.Assembly.External.Canvas) := steps.foldl (fun m r =>
    match (r.getObjValAs? Nat "step").toOption, (r.getObjValAs? Nat "n_examples").toOption,
        (r.getObjVal? "canvases").toOption.bind canvasesOf? with
    | some s, some n, some cs => m.insert s (n, if s == 1 then pre ++ cs else cs)
    | _, _, _ => m) {}
  let mut good := 0
  let mut goodIn := 0
  let mut goodN := 0
  let mut bad : List Nat := []
  let mut badIn : List Nat := []
  for x in Scmd.Evidence.StepTokens.log20261024 do
    match rows.get? x.input.step with
    | some b =>
      if Scmd.Evidence.Observable.stepTokensObservable.read b == some x.obs then good := good + 1
      else bad := x.input.step :: bad
    | none => bad := x.input.step :: bad
    match dumped.get? x.input.step with
    | some (n, cs) =>
      if n == x.input.nExamples && cs == x.input.canvases then goodIn := goodIn + 1
      else badIn := x.input.step :: badIn
    | none => badIn := x.input.step :: badIn
    if x.input.nExamples == Scmd.Assembly.External.stepExamples Scmd.Evidence.StepTokens.microN
        Scmd.Evidence.StepTokens.microEb (x.input.step - 1) then goodN := goodN + 1
  let n := Scmd.Evidence.StepTokens.log20261024.length
  report t s!"{good} of {n} logged step rows read back exactly ({js.length} journal records, {rows.size} step rows)"
    (bad.isEmpty && rows.size == n) s!"mismatched steps {bad.reverse.take 10}"
  report t s!"{goodIn} of {n} logged inputs (n_examples, drained canvases) equal the dump's ({dumped.size} rows)"
    (badIn.isEmpty && dumped.size == n) s!"mismatched steps {badIn.reverse.take 10}"
  report t s!"{goodN} of {n} logged n_examples are the stream's stepExamples microN microEb" (goodN == n)
  let st := Core.status (Core.replay Scmd.Evidence.StepTokens.model Scmd.Evidence.StepTokens.domain ()
    Scmd.Evidence.StepTokens.log20261024)
  IO.println s!"  computed status: {repr st} (the canvas price against the run's real rows)"
  report t "computed status is the log's (corroborated)" (st == .corroborated)
  let sd := Core.status (Core.replay Scmd.Evidence.StepTokens.denseModel Scmd.Evidence.StepTokens.domain ()
    Scmd.Evidence.StepTokens.log20261024)
  IO.println s!"  the round-7 dense model on the same rows: {repr sd}"
  report t "the dense model is refuted on the same rows (round 7's finding, kept)" (sd == .refuted)

/-! ## #2 / #3 -/

def hashes (t : IO.Ref Tally) : IO Unit := do
  IO.println "#2/#3 hash derivations: Scmd.Evidence.Hashes.log20261024"
  let log := Scmd.Evidence.Hashes.log20261024
  let rd := Scmd.Evidence.Observable.hashesObservable.read
  for x in log do
    match x.input with
    | .tokId a =>
      checkFile t x.n s!"{evidenceDir}/tok_id.json" rd x.obs
      checkRerun t x.n "lean/scmd-lp/tools/evidence/tok_id.py" ["--artifact", a] rd x.obs
      let card ← readJson s!"{a}/CARD.json"
      report t s!"#{x.n} {a}/CARD.json records tokenizer_id = Scmd.Tok.cst2kV6Id"
        ((card.getObjValAs? String "tokenizer_id").toOption == some Scmd.Tok.cst2kV6Id)
    | .viewId v =>
      checkFile t x.n s!"{evidenceDir}/view_id.json" rd x.obs
      checkRerun t x.n "lean/scmd-lp/tools/evidence/view_id.py" ["--view", v] rd x.obs
      let man ← readJson s!"{v}/manifest.json"
      let vid := (man.getObjVal? "view").toOption.bind fun j => (j.getObjValAs? String "view_id").toOption
      report t s!"#{x.n} {v}/manifest.json records view.view_id = Scmd.View.v6aEncodeViewId"
        (vid == some Scmd.View.v6aEncodeViewId)
  report t "computed status: corroborated"
    (Core.status (Core.replay Scmd.Evidence.Hashes.model Scmd.Evidence.Hashes.domain () log) == .corroborated)

/-! ## #6 -/

def universeRule (t : IO.Ref Tally) : IO Unit := do
  IO.println "#6 universe rule: Scmd.Evidence.View.ruleLog20261024"
  let log := Scmd.Evidence.View.ruleLog20261024
  let some x0 := log[0]? | report t "log entry 0" false
  checkFile t 0 s!"{evidenceDir}/universe_rule.json" Scmd.Evidence.Observable.ruleObservable.read x0.obs
  checkRerun t 0 "lean/scmd-lp/tools/evidence/universe_rule.py" ["--view", Scmd.View.PostBuild.pinnedViewDir]
    Scmd.Evidence.Observable.ruleObservable.read x0.obs
  let some x1 := log[1]? | report t "log entry 1" false
  let v := Scmd.View.PostBuild.pinnedViewDir
  let rb (f : String) := IO.FS.readBinFile s!"{v}/{f}"
  let const := i64s (← rb "examples/const.i64")
  let w ← rb "examples/w.i32"
  let d1 ← rb "examples/d1.i32"
  let d1o := offs (← rb "examples/d1.off")
  let ids := i64s (← rb "universe/ids.i64")
  let ud1 ← rb "universe/d1.i32"
  let ud1o := offs (← rb "universe/d1.off")
  let pos : Std.HashMap Nat Nat := ids.foldl (init := {}) fun m c => m.insert c m.size
  let mut gold : Std.HashSet Nat := {}
  for k in [0:w.size / 4] do gold := gold.insert (i32At w (4 * k)).toNat
  let mut uni := gold
  for k in [0:d1.size / 4] do uni := uni.insert (i32At d1 (4 * k)).toNat
  let mut goldOut := 0
  for c in gold.toList do
    match pos.get? c with
    | some j => for k in [ud1o[j]!:ud1o[j+1]!] do uni := uni.insert (i32At ud1 (4 * k)).toNat
    | none => goldOut := goldOut + 1
  let idsSet : Std.HashSet Nat := ids.foldl (init := {}) fun s c => s.insert c
  let ruleOut := uni.toList.filter (!idsSet.contains ·)
  let uniOut := ids.toList.filter (!uni.contains ·)
  let mut disagree := 0
  for i in [0:const.size] do
    if let some j := pos.get? const[i]! then
      if i32s d1 d1o[i]! d1o[i+1]! != i32s ud1 ud1o[j]! ud1o[j+1]! then disagree := disagree + 1
  let o : Scmd.Evidence.View.RuleObs :=
    { goldPool := gold.size, nRule := uni.size, nUniverse := ids.size, ruleOutsideUniverse := ruleOut.length,
      universeOutsideRule := uniOut.length, goldOutsideUniverse := goldOut, targetD1Disagree := disagree }
  report t s!"#1 Lean recount ({w.size / 4} W entries, {const.size} targets) equals the recorded observation"
    (o = x1.obs) s!"{repr o}"
  report t s!"#1 the admitted-but-absent ids are Scmd.Evidence.View.unencodableIds"
    ((ruleOut.mergeSort (· ≤ ·)) == Scmd.Evidence.View.unencodableIds) s!"{ruleOut}"
  report t "ids.i64 ascending"
    ((List.range (ids.size - 1)).all fun j => ids[j]! < ids[j+1]!)
  report t "computed status: corroborated"
    (Core.status (Core.replay Scmd.Evidence.View.ruleModel Scmd.Evidence.View.ruleDomain () log) == .corroborated)

/-! ## #5 -/

/-- One universe row's check: `(ok, companions, companions in universe)`. -/
def layoutRow (U : UniverseFiles) (ncomp : ByteArray) (pos : Std.HashMap Nat Nat) (j : Nat) :
    Bool × Nat × Nat := Id.run do
  let c := u64At U.ids (8 * j)
  let some v := ragged U.viewOff U.view j | return (false, 0, 0)
  let some h := ragged U.viewHolesOff U.viewHoles j | return (false, 0, 0)
  let some cs := cells v h | return (false, 0, 0)
  let some sg := ragged U.segsOff U.segs j | return (false, 0, 0)
  let quads := (List.range (sg.length / 4)).map fun k => (sg.drop (4 * k)).take 4
  let some q0 := quads.head? | return (false, 0, 0)
  let ownEnd := (q0.getD 1 0).toNat
  if sg.length % 4 != 0 || q0.getD 0 0 != 1 || q0.getD 3 0 != (c : Int) then return (false, 0, 0)
  let own := (cs.drop 1).take (ownEnd - 1)
  let ownOf (jj : Nat) : Option (List Scmd.Assembly.Cell) := do
    let v ← ragged U.viewOff U.view jj
    let h ← ragged U.viewHolesOff U.viewHoles jj
    let cs ← cells v h
    let sg ← ragged U.segsOff U.segs jj
    pure ((cs.drop 1).take ((sg.getD 1 0).toNat - 1))
  let mut comps : List Scmd.Assembly.Companion := []
  let mut prev := ownEnd
  let mut ok := true
  let mut inU := 0
  for q in quads.drop 1 do
    let s := (q.getD 0 0).toNat
    let e := (q.getD 1 0).toNat
    let ec := (q.getD 3 0).toNat
    if s != prev + 2 || e < s then ok := false; break
    match cs[prev]?, cs[prev + 1]? with
    | some (.tok m), some (.hole hc) =>
      if !(m == Scmd.Assembly.eqnMarker || m == Scmd.Assembly.ctorMarker) || hc != ec then ok := false; break
      let view := (cs.drop s).take (e - s)
      if let some jj := pos.get? ec then
        inU := inU + 1
        if ownOf jj != some view then ok := false
      comps := comps ++ [(m, ec, view)]
    | _, _ => ok := false; break
    prev := e
  if !ok || prev != cs.length then return (false, comps.length, inU)
  let ms := comps.map (·.1)
  let ordered := ms == (ms.filter (· == Scmd.Assembly.eqnMarker)) ++ (ms.filter (· == Scmd.Assembly.ctorMarker))
  let nctor := (ms.filter (· == Scmd.Assembly.ctorMarker)).length
  let nc := (i32At ncomp (4 * j)).toNat
  -- THE CLAIM, literally: the stored stream is the slot layout of its own and its companions
  let layout := cs == Scmd.View.slotStream c own comps
  return (layout && ordered && decide (nctor ≤ 8) && nc == comps.length, comps.length, inU)

def slotLayout (t : IO.Ref Tally) : IO Unit := do
  IO.println "#5 slot layout: Scmd.Evidence.View.layoutLog20261024"
  let log := Scmd.Evidence.View.layoutLog20261024
  let some x0 := log[0]? | report t "log entry 0" false
  checkFile t 0 s!"{evidenceDir}/slot_layout.json" Scmd.Evidence.Observable.layoutObservable.read x0.obs
  checkRerun t 0 "lean/scmd-lp/tools/evidence/slot_layout.py" ["--view", Scmd.View.PostBuild.pinnedViewDir]
    Scmd.Evidence.Observable.layoutObservable.read x0.obs
  let some x1 := log[1]? | report t "log entry 1" false
  let stride := match x1.input.instrument with | .lean k => k | .python => 1
  let v := Scmd.View.PostBuild.pinnedViewDir
  let rb (f : String) := IO.FS.readBinFile s!"{v}/universe/{f}"
  let U : UniverseFiles :=
    { ids := ← rb "ids.i64", role := ← rb "role.u8", view := ← rb "view.i32",
      viewOff := ← rb "view.off", viewHoles := ← rb "view_holes.i32", viewHolesOff := ← rb "view_holes.off",
      d1 := ← rb "d1.i32", d1Off := ← rb "d1.off", segs := ← rb "segs.i32", segsOff := ← rb "segs.off" }
  let ncomp ← rb "ncomp.i32"
  let ids := i64s U.ids
  let pos : Std.HashMap Nat Nat := ids.foldl (init := {}) fun m c => m.insert c m.size
  let mut n := 0
  let mut nok := 0
  let mut ncs := 0
  let mut nin := 0
  let mut firstBad : List Nat := []
  for j in stridedIdx ids.size stride do
    let (ok, k, i) := layoutRow U ncomp pos j
    n := n + 1; ncs := ncs + k; nin := nin + i
    if ok then nok := nok + 1 else if firstBad.length < 10 then firstBad := firstBad ++ [j]
  let o : Scmd.Evidence.View.LayoutObs := { nChecked := n, nOk := nok, nCompanions := ncs, nCompanionsInUniverse := nin }
  report t s!"#1 Lean slotStream check on rows ≡ 0 mod {stride} equals the recorded observation" (o = x1.obs)
    s!"{repr o}; first failing rows {firstBad}"
  report t "computed status: corroborated"
    (Core.status (Core.replay Scmd.Evidence.View.layoutModel Scmd.Evidence.View.layoutDomain () log) == .corroborated)

/-! ## #30 -/

def sidecar (t : IO.Ref Tally) : IO Unit := do
  IO.println "#30 sidecar build (v5e): Scmd.Evidence.Tree.sidecarLog"
  let some x := Scmd.Evidence.Tree.sidecarLog[0]? | report t "log entry 0" false
  let (exit, toks) ← timeRecord "/data/scmd/scratch/tree-train/sidecar.build.log"
  report t "#0 input: the build's time record exited 0" (exit == some 0) s!"{exit}"
  let want := flagPairs x.input.argv
  report t "#0 input: every flag the recorded command passed is the entry's"
    ((flagPairs toks).all (want.contains ·)) s!"recorded {flagPairs toks}"
  let man ← readJson "/data/scmd/scratch/tree-train/sidecar/manifest.json"
  let env := Json.mkObj [("exit", toJson (exit.getD 1)), ("manifest", man)]
  match Scmd.Tree.Observable.buildObservable.read env.compress.toUTF8 with
  | some o =>
    report t "#0 manifest.json (with the recorded exit) through buildObservable equals the logged observation"
      (o = x.obs) s!"{(repr o).pretty 100 |>.take 400}"
  | none => report t "#0 manifest.json reads" false
  -- the model state, re-read from the build's inputs
  let vm ← readJson "/data/scmd/shards/corpus_v5e_ml_view/manifest.json"
  let pops ← readJson s!"{lp2Root}/tests/fixtures/eval_populations_v5e.json"
  let dump ← readJson s!"{evidenceDir}/sidecar_state.json"
  let gs (j : Json) (path : List String) : Option String :=
    (path.dropLast.foldlM (fun (j : Json) k => (j.getObjVal? k).toOption) j).bind fun (j : Json) => (j.getObjValAs? String path.getLast!).toOption
  let gn (j : Json) (path : List String) : Option Nat :=
    (path.dropLast.foldlM (fun (j : Json) k => (j.getObjVal? k).toOption) j).bind fun (j : Json) => (j.getObjValAs? Nat path.getLast!).toOption
  let s := Scmd.Evidence.Tree.sidecarState
  let shown : List (String × Option String × String) :=
    [("view_id", gs vm ["view", "view_id"], s.viewId),
     ("files examples/const.i64", (vm.getObjVal? "files").toOption.bind (fun f => (f.getObjValAs? String "examples/const.i64").toOption), s.viewConstSha),
     ("files examples/proof_holes.i32", (vm.getObjVal? "files").toOption.bind (fun f => (f.getObjValAs? String "examples/proof_holes.i32").toOption), s.viewProofHolesSha),
     ("tokenizer_id", gs vm ["tokenizer", "tokenizer_id"], s.tokenizerId),
     ("test1000 view_id", gs pops ["populations", "test1000", "view_id"], s.popViewId),
     ("test1000 names_sha256", gs pops ["populations", "test1000", "names_sha256"], s.popSha),
     ("sha256 manifest.json (sidecar_state.py)", gs dump ["state", "viewManifestSha"], s.viewManifestSha),
     ("sha256 splits.json (sidecar_state.py)", gs dump ["state", "splitsSha"], s.splitsSha)]
  for (k, a, b) in shown do report t s!"state: {k} re-read equals the logged state" (a == some b) s!"{a}"
  report t "state: n_examples re-read equals the logged state" (gn vm ["n_examples"] == some s.nExamples)
  report t "computed status on the v5e sidecar domain (SidecarLinkV5e): corroborated"
    (Core.status (Core.replay Scmd.Tree.Sidecar.model Scmd.Evidence.Tree.v5eSidecarDomain s Scmd.Evidence.Tree.sidecarLog) == .corroborated)

/-! ## #31 -/

def gold (t : IO.Ref Tally) : IO Unit := do
  IO.println "#31 tree gold control (v5e sidecar): Scmd.Evidence.Tree.goldLog"
  let run := "/data/scmd/scratch/tree-train/lean/gold-control-full"
  let some x := Scmd.Evidence.Tree.goldLog[0]? | report t "log entry 0" false
  let (exit, toks) ← timeRecord s!"{run}/stderr.log"
  report t "#0 input: the control's time record exited 0" (exit == some 0) s!"{exit}"
  let want := flagPairs x.input.argv
  report t "#0 input: every flag the recorded command passed is the entry's"
    ((flagPairs toks).all (want.contains ·)) s!"recorded {flagPairs toks}"
  let ctl ← readJson s!"{run}/control.json"
  let env := Json.mkObj [("exit", toJson (exit.getD 1)), ("control", ctl)]
  match Scmd.Tree.Observable.goldObservable.read env.compress.toUTF8 with
  | some o =>
    report t "#0 control.json (with the recorded exit) through goldObservable equals the logged observation"
      (o = x.obs) s!"{(repr o).pretty 100 |>.take 400}"
  | none => report t "#0 control.json reads" false
  -- the model state, item by item from rows.jsonl, verdicts from verdicts.jsonl
  let rows := (← IO.FS.readFile s!"{run}/rows.jsonl").splitOn "\n" |>.filter (!·.isEmpty) |>.filterMap (Json.parse · |>.toOption)
  let vl := (← IO.FS.readFile s!"{run}/verdicts.jsonl").splitOn "\n" |>.filter (!·.isEmpty) |>.filterMap (Json.parse · |>.toOption)
  let gs (j : Json) (k : String) : String := (j.getObjValAs? String k).toOption.getD ""
  let vmap : Std.HashMap (String × String) String :=
    vl.foldl (fun m j => m.insert (gs j "target", gs j "proof_sha") (gs j "verdict")) {}
  let st := Scmd.Evidence.Tree.goldState
  let mut good := 0
  let mut bad : List Nat := []
  for (r, k) in rows.zip (List.range rows.length) do
    let c := (r.getObjValAs? Nat "c").toOption.getD 0
    let item : Scmd.Tree.GoldControl.Item :=
      { target := { key := gs r "target", constId := c, module := gs r "module" },
        outcome := if gs r "tree_print" == "printed" then .printed (gs r "proof_sha") else .printFailed }
    let verdict := gs r "class"
    let fromV := vmap.get? (gs r "target", gs r "proof_sha")
    let logged := st.items[k]?
    let ok := logged == some item && (st.verdictOf item).map (·.name) == some verdict && fromV == some verdict
    if ok then good := good + 1 else bad := k :: bad
  report t s!"state: {good} of {rows.length} rows.jsonl items equal the logged items, their verdicts the logged table and verdicts.jsonl"
    (bad.isEmpty && rows.length == st.items.length) s!"bad {bad.reverse.take 10}"
  report t "computed status on the v5e sidecar domain (GoldLinkV5e): corroborated"
    (Core.status (Core.replay Scmd.Tree.GoldControl.model Scmd.Evidence.Tree.v5eGoldDomain st Scmd.Evidence.Tree.goldLog) == .corroborated)

/-! ## #26 -/

/-- `grammarOk G (rows i)` on the sidecar's rows `≡ 0 mod stride`, against log entry `x1`. -/
def grammarRows (t : IO.Ref Tally) (x1 : Core.Observation Scmd.Evidence.Tree.gSurface) (tbl : Json)
    (table : List ((Nat × Nat) × List Scmd.Tree.Sampler.ChildSpec)) (stride : Nat) : IO Unit := do
  let ex : Std.HashMap (Nat × Nat) (List Scmd.Tree.Sampler.ChildSpec) := table.foldl (fun m (k, v) => m.insert k v) {}
  let G : Scmd.Tree.Sampler.Grammar :=
    { nSlots := (tbl.getObjValAs? Nat "n_slots").toOption.getD 0, nCons := (tbl.getObjValAs? Nat "n_cons").toOption.getD 0,
      allowedCons := fun _ => [], leafLegal := fun _ => false,  -- `grammarOk` reads `expand` only
      expand := fun c s => ex.getD (c, s) [] }
  let d := s!"{Scmd.Evidence.Tree.pinnedSidecar}/tree"
  let rb (f : String) := IO.FS.readBinFile s!"{d}/{f}"
  let off := offs (← rb "nodes.off")
  let consB ← rb "cons.i32"
  let lkB ← rb "leaf_kind.u8"
  let lvB ← rb "leaf_val.i32"
  let parB ← rb "parent.i32"
  let chB ← rb "child.u16"
  let slB ← rb "slot.u16"
  let afB ← rb "after.i32"
  let auB ← rb "auto.u8"
  let constB ← rb "const.i64"
  let nRows := off.size - 1
  let mut n := 0
  let mut nok := 0
  let mut firstBad : List Nat := []
  for i in stridedIdx nRows stride do
    let a := off[i]!
    let b := off[i+1]!
    let r := List.range' a (b - a)
    let e : Scmd.Tree.TreeExample :=
      { i := i, constId := (u64At constB (8 * i) : Int), cons := r.map (fun k => i32At consB (4 * k)),
        leafKind := r.map (fun k => byteAt lkB k), leafVal := r.map (fun k => i32At lvB (4 * k)),
        parent := r.map (fun k => i32At parB (4 * k)), child := r.map (fun k => uLE chB (2 * k) 2),
        slot := r.map (fun k => uLE slB (2 * k) 2), after := r.map (fun k => i32At afB (4 * k)),
        auto := r.map (fun k => byteAt auB k != 0) }
    n := n + 1
    if Scmd.Tree.Sampler.grammarOk G e then nok := nok + 1
    else if firstBad.length < 10 then firstBad := firstBad ++ [i]
  let o : Scmd.Evidence.Tree.GObs := ⟨n, nok⟩
  report t s!"#{x1.n} grammarOk over sidecar rows ≡ 0 mod {stride} equals the recorded observation" (o = x1.obs)
    s!"{repr o}; first failing rows {firstBad}"

def grammar (t : IO.Ref Tally) : IO Unit := do
  IO.println "#26 grammar contract (v5e sidecar): Scmd.Evidence.Tree.grammarLog20261024"
  let log := Scmd.Evidence.Tree.grammarLog20261024
  let some x0 := log[0]? | report t "log entry 0" false
  let tbl ← readJson s!"{evidenceDir}/grammar_table.json"
  checkFile t 0 s!"{evidenceDir}/grammar_table.json" Scmd.Evidence.Observable.grammarObservable.read x0.obs
  checkRerun t 0 "lean/scmd-lp/tools/evidence/grammar_table.py" ["--sidecar", Scmd.Evidence.Tree.pinnedSidecar]
    Scmd.Evidence.Observable.grammarObservable.read x0.obs
  let some table := Scmd.Evidence.Observable.expandTable? tbl | report t "expand table reads" false
  -- every Lean entry of the kernel log is re-derived by default
  for x1 in log do
    let .lean stride := x1.input.instrument | continue
    grammarRows t x1 tbl table stride
  report t "computed status: corroborated"
    (Core.status (Core.replay Scmd.Evidence.Tree.gModel Scmd.Evidence.Tree.gDomain () log) == .corroborated)
  -- the denser check is NOT in the kernel log; re-derived only on request, and reported apart from it
  if (← IO.getEnv "SCMD_EVIDENCE_FULL") == some "1" then
    let xf := Scmd.Evidence.Tree.grammarFull20261024
    let .lean stride := xf.input.instrument | pure ()
    IO.println s!"  (extra, outside the kernel log: rows ≡ 0 mod {stride})"
    grammarRows t xf tbl table stride

def harnesses : List (String × (IO.Ref Tally → IO Unit)) :=
  [("trainRows", trainRows), ("stepTokens", stepTokens), ("hashes", hashes), ("universeRule", universeRule),
   ("slotLayout", slotLayout), ("sidecar", sidecar), ("gold", gold), ("grammar", grammar)]

def main (args : List String) : IO Unit := do
  let t ← IO.mkRef ({} : Tally)
  for (name, h) in harnesses do
    if args.isEmpty || args.contains name then
      let t0 ← IO.monoMsNow
      h t
      IO.println s!"  ({name}: {(← IO.monoMsNow) - t0} ms)"
  let r ← t.get
  IO.println s!"evidence: {r.ok} true, {r.bad} false"
  if r.bad != 0 then IO.Process.exit 1
