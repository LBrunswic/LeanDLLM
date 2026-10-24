import LP2
/-!
# lp2 — plans, predictions and replays

```
lp2 plan-gen <dir> solution=flash|flashb|pipeline [bh=N] [n=N] [s=N] [d=N] [causal=0|1] [seed=N] [meas=…] [download=0]
lp2 roundtrip <dir>
lp2 predict <dir>                    the bit model's download (slow: the exact specs)
lp2 cycles <dir>                     the time model's predicted cycles per launch and the budget of the geometry
lp2 replay <dir> <log> [--model time]
lp2 calib <log>…  |  lp2 calib-fit <log>…
```
-/
open LP2 LP2.Ptx LP2.Pressure

def argOf (args : List String) (key : String) : Option String :=
  args.findSome? fun a => if a.startsWith (key ++ "=") then some (a.drop (key.length + 1)).toString else none

/-- The permissive measurement condition: a few timed rounds, any clock, nothing disqualifies. -/
def looseMeas : Meas :=
  { reps := 20, rounds := 3, warmMs := 300, coolC := 0, clkLoMHz := 0, clkHiMHz := 10000, throttleMask := 0, minClean := 1, spreadPct := 100 }

def scaleBits (d : Nat) : UInt32 := ((1.0 / Float.sqrt (Float.ofNat d)).toFloat32).toBits

/-- Deterministic inputs in `[-2, 2)`: LeanPTX's own generator (`Flash.Check.rnd`). -/
def gen (seed n : Nat) : Array UInt32 :=
  Array.ofFn (n := n) fun i => UInt32.ofBitVec (LeanPTX.Flash.Check.rnd seed i.val)

def readSidecars (dir : System.FilePath) : IO (Buf → Option (Array UInt32)) := do
  let inDir := dir / "in"
  let mut table : List (Buf × Array UInt32) := []
  if ← inDir.pathExists then
    for e in ← inDir.readDir do
      let name := e.fileName
      if name.endsWith ".hex" then
        match (name.dropEnd 4).toString.toNat? with
        | some b =>
          match parseWords? (← IO.FS.readFile e.path) with
          | some ws => table := (b, ws) :: table
          | none => throw (IO.userError s!"{e.path}: not a word file")
        | none => pure ()
  return fun b => (table.find? (·.1 == b)).map (·.2)

def geometryOf (args : List String) : Geometry :=
  let d := (argOf args "d").bind String.toNat? |>.getD 64
  { BH := (argOf args "bh").bind String.toNat? |>.getD 1, n := (argOf args "n").bind String.toNat? |>.getD 64,
    s := (argOf args "s").bind String.toNat? |>.getD 64, d, causal := (argOf args "causal") == some "1", sc := scaleBits d }

def planGen (dir : System.FilePath) (args : List String) : IO UInt32 := do
  let g := geometryOf args
  let seed := (argOf args "seed").bind String.toNat? |>.getD 1
  let meas := (argOf args "meas").bind Meas.parse? |>.getD looseMeas
  let q := gen seed (g.BH * g.n * g.d)
  let k := gen (seed + 1) (g.BH * g.s * g.d)
  let v := gen (seed + 2) (g.BH * g.s * g.d)
  let sol := (argOf args "solution").getD "flash"
  let plan? := match sol with
    | "flash" => Solutions.Flash.plan g q k v meas
    | "flashb" => Solutions.Flash.plan g q k v meas "b"
    | "pipeline" => Solutions.Pipeline.plan g q k v meas
    | _ => none
  let some plan0 := plan? | do IO.eprintln s!"no plan for solution={sol} at this geometry"; return 1
  let plan := if (argOf args "download") == some "0" then plan0.filter (fun | .download _ => false | _ => true) else plan0
  IO.FS.createDirAll (dir / "in")
  for (b, ws) in sidecars plan do
    IO.FS.writeFile (dir / uploadFile b) (renderWords ws)
  IO.FS.writeFile (dir / "plan.txt") (renderPlan plan)
  IO.FS.writeFile (dir / "geometry.txt") s!"bh={g.BH} n={g.n} s={g.s} d={g.d} causal={g.causal} solution={sol}\n"
  IO.println s!"wrote {dir / "plan.txt"}: {plan.length} instructions, {sol}, bh={g.BH} n={g.n} s={g.s} d={g.d} causal={g.causal}"
  return 0

def loadPlan (dir : System.FilePath) : IO (List Input) := do
  let text ← IO.FS.readFile (dir / "plan.txt")
  let sidecar ← readSidecars dir
  match parsePlan? sidecar text with
  | some is => pure is
  | none => throw (IO.userError s!"{dir / "plan.txt"}: does not parse")

def loadGeometry (dir : System.FilePath) : IO Geometry := do
  let text ← IO.FS.readFile (dir / "geometry.txt")
  let toks := (text.splitOn " ").map fun t => t.trimAscii.toString
  let d := (argOf toks "d").bind String.toNat? |>.getD 64
  pure { BH := (argOf toks "bh").bind String.toNat? |>.getD 1, n := (argOf toks "n").bind String.toNat? |>.getD 64,
         s := (argOf toks "s").bind String.toNat? |>.getD 64, d, causal := (argOf toks "causal") == some "true", sc := scaleBits d }

def roundtrip (dir : System.FilePath) : IO Unit := do
  let text ← IO.FS.readFile (dir / "plan.txt")
  let is ← loadPlan dir
  if renderPlan is == text then IO.println s!"roundtrip ok: {is.length} instructions"
  else throw (IO.userError "roundtrip: rendering differs from the file")

def predict (dir : System.FilePath) : IO Unit := do
  let is ← loadPlan dir
  let t0 ← IO.monoMsNow
  let (trace, _) := Model.Bit.model.run Model.Mem.init is
  let mut last : Option (Array UInt32) := none
  for (i, o) in trace do
    match i, o with
    | .download _, .data ws => last := some ws
    | .launch k .., .launched st _ => IO.println s!"  launch {k.stem}: {repr st}"
    | _, _ => pure ()
  let t1 ← IO.monoMsNow
  match last with
  | some ws =>
    IO.FS.writeFile (dir / "predicted.hex") (renderWords ws)
    IO.println s!"predicted {ws.size} words in {t1 - t0} ms → {dir / "predicted.hex"}"
  | none => IO.println "the plan downloads nothing"

def className : Core.Class → String
  | .corroborating => "corroborating" | .refuting => "refuting" | .outOfDomain => "outOfDomain"

def statusName : Core.Status → String
  | .corroborated => "corroborated" | .untested => "untested" | .refuted => "refuted"

def summary : Input → String
  | .alloc b n => s!"alloc {b} {n}"
  | .upload b ws => s!"upload {b} ({ws.size} words)"
  | .launch k grid _ _ _ _ => s!"launch {k.stem} grid {grid.render}"
  | .download b => s!"download {b}"
  | .free b => s!"free {b}"
  | .sync => "sync"

def replay (dir : System.FilePath) (log : System.FilePath) (time : Bool) : IO UInt32 := do
  let sidecar ← readSidecars dir
  let text ← IO.FS.readFile log
  let loaded ← match Log.load Log.hyperlolipop sidecar text with
    | .ok l => pure l
    | .error e => throw (IO.userError e)
  IO.println s!"session {loaded.session.hostname} {loaded.session.gpu} driver {loaded.session.driver} started {loaded.session.started}"
  let p := Calib.current
  let classes := if time then Core.replay (Model.Time.modelTimeOnly p) Model.Time.domain Model.Mem.init loaded.obs
    else Core.replay Model.Bit.model Model.Bit.domain Model.Mem.init loaded.obs
  for (o, c) in loaded.obs.zip classes do
    IO.println s!"  {o.n}\t{className c}\t{summary o.input}"
  if time then
    let (ptrace, _) := (Model.Time.modelTimeOnly p).run Model.Mem.init (loaded.obs.map (·.input))
    for ((i, po), o) in ptrace.zip loaded.obs do
      match i, po, o.obs with
      | .launch k .., .launched _ (some tp), .launched _ (some tm) =>
        IO.println s!"  launch {k.stem}: predicted {tp.cycles} cycles, observed {tm.cycles} (ns_med {tm.nsMed} at {tm.smClkKHzMean / 1000} MHz, throttle 0x{hex16 tm.throttle}, clean {tm.roundsClean})"
      | _, _, _ => pure ()
    match traceCycles (Log.trace loaded.obs) with
    | some c =>
      if ← (dir / "geometry.txt").pathExists then
        let g ← loadGeometry dir
        IO.println s!"  trace: {c} cycles observed; budget {budget leo g} (tiles {tiles g}); latency goal {if c ≤ budget leo g then "met" else "NOT met"}; proposed critical-path budget {budgetCP leo g} (longest row {longestRow g} tiles): {if c ≤ budgetCP leo g then "met" else "NOT met"}"
      else IO.println s!"  trace: {c} cycles observed"
    | none => IO.println "  trace: a launch was not measured"
  match loaded.stoppedAt with
  | some (n, i, why) => IO.println s!"  {n}\tunmeasured\t{i.take 60}: {why}"
  | none => pure ()
  if loaded.unmeasured > 0 then IO.println s!"  {loaded.unmeasured} later lines not classified"
  let st := Core.status classes
  IO.println s!"status: {statusName st} ({classes.length} observations); harness end: {loaded.ended}"
  return if st == .corroborated && loaded.stoppedAt.isNone then 0 else 1

/-- The measured launches of logs: stem, flops, cycles, clock, η. -/
def calibLines (logs : List String) : IO (List (String × Nat × Nat × Nat)) := do
  let p := Calib.current
  let mut rows := []
  for log in logs do
    let text ← IO.FS.readFile log
    for l in (text.splitOn "\n").filter (· ≠ "") do
      match Ptx.Observable.line? l with
      | some ln =>
        match Input.parse? (fun _ => some #[]) ln.input, ln.obs with
        | some (.launch k grid _ _ args _), some (.launched .ok (some tm)) =>
          let fl := (Model.Time.flops k.stem grid args).getD 0
          let eta := (Model.Time.etaFit p k.stem grid args tm.cycles).getD 0
          IO.println s!"{log}\t{k.stem}\tgrid {grid.render}\tflops={fl}\tctas={Model.Time.ctas grid}\tconc={Model.Time.conc p k.stem grid}\twaves={Model.Time.waves p k.stem grid}\tcycles={tm.cycles}\tns_med={tm.nsMed}\tclk_mhz={tm.smClkKHzMean / 1000}\tthrottle=0x{hex16 tm.throttle}\tclean={tm.roundsClean}\teta_milli={eta} (law v3, floor {p.launchCycles})"
          rows := (k.stem, fl, tm.cycles, eta) :: rows
        | some (.launch ..), _ => IO.println s!"{log}\tunmeasured: {ln.why}"
        | _, _ => pure ()
      | none => pure ()
  return rows

def main (args : List String) : IO UInt32 := do
  match args with
  | "plan-gen" :: dir :: rest => planGen dir rest
  | ["roundtrip", dir] => roundtrip dir; return 0
  | ["predict", dir] => predict dir; return 0
  | ["replay", dir, log] => replay dir log false
  | ["replay", dir, log, "--model", "time"] => replay dir log true
  | "calib" :: logs => let _ ← calibLines logs; return 0
  | "calib-fit" :: logs =>
    let rows ← calibLines logs
    let stems := (rows.map (·.1)).eraseDups
    for st in stems do
      let es := rows.filter (fun r => r.1 == st && r.2.2.2 > 0) |>.map (·.2.2.2)
      if !es.isEmpty then IO.println s!"{st}: etaMilli {es.foldl (· + ·) 0 / es.length} (mean of {es.length}: {es})"
    let floor := rows.filter (fun r => r.2.1 < 10000000) |>.map (·.2.2.1)
    IO.println s!"launchCycles: {floor.min?}"
    return 0
  | ["cycles", dir] =>
    let dir : System.FilePath := dir
    let is ← loadPlan dir
    let p := Calib.current
    let (ptrace, _) := (Model.Time.modelTimeOnly p).run Model.Mem.init is
    for (i, po) in ptrace do
      match i, po with
      | .launch k grid _ _ args _, .launched st tm =>
        IO.println s!"{k.stem} grid {grid.render}: {repr st}, {(tm.map (·.cycles)).getD 0} cycles ({p.version}; flops {(Model.Time.flops k.stem grid args).getD 0})"
      | _, _ => pure ()
    match predictedCycles p is with
    | some c =>
      if ← (dir / "geometry.txt").pathExists then
        let g ← loadGeometry dir
        IO.println s!"total {c} predicted cycles; budget {budget leo g} at tiles {tiles g}: {if c * (100 + p.bandPct) ≤ budget leo g * 100 then "resolves with room" else if c ≤ budget leo g then "within budget, no room for the band" else "exceeds the budget"}; proposed critical-path budget {budgetCP leo g}: {if c * (100 + p.bandPct) ≤ budgetCP leo g * 100 then "resolves with room" else if c ≤ budgetCP leo g then "within, no room" else "exceeds"}"
      else IO.println s!"total {c} predicted cycles"
    | none => IO.println "a launch is not costed"
    return 0
  | _ =>
    IO.eprintln "usage: lp2 plan-gen <dir> solution=… [k=v…] | roundtrip <dir> | predict <dir> | cycles <dir> | replay <dir> <log> [--model time] | calib <log>… | calib-fit <log>…"
    return 64
