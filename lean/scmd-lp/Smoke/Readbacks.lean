import Scmd.Tok.Observable
import Scmd.View.Observable
import ScmdReal.Pipeline.Observable
/-!
# Smoke.Readbacks — re-derive every transcribed 2026-10-24 log from the world

Not part of a library. Run from the package root:

    lake env lean --run Smoke/Readbacks.lean

The logs `Scmd.Tok.Fit.log20261024`, `Scmd.View.buildLog20261024`, `Scmd.View.PostBuild.log20261024` and
`ScmdReal.Pipeline.{Hosts,Gate,Repo}.log20261024` record their observations as Lean values (most by reference to
the prediction they equalled), so their `corroborated` statuses are kernel facts about TRANSCRIPTIONS. LeanPrince2's
principle 2 says the observable is the stimulus actually received: bytes, until the trusted `read` parses them. This
reader closes that gap for every entry it can: for each logged observation it fetches the bytes the entry's input
names from the world —

* a COMMAND entry (`census`, `fit`, `build`, `splits`, `cores`, `audit`): the file the command wrote at its own
  output path (`--out`/`--view`), which is still on disk; and, for the input side, the `/usr/bin/time` record of the
  run (`/data/scmd/scratch/v6/view/logs/<cmd>.time`): its `Exit status` must be 0 and its `Command being timed`
  must carry the entry's argv (the interpreter path normalised to `python`; compared as a token multiset, since
  `cores` was run with its flags in another order than `Input.argv` spells them; the `fit` ran as
  `python -m scmd.tok.cst.fit`, the spelling `Input.argv` gives under `--merges`, less the flag);
* a READ-BACK entry (`cat <path>`): the file, a repo-relative path resolved against the run tree
  `ScmdReal.Pipeline.repoRoot` (`~/LeanDLLM-v6`, where the run side reads it);
* a host-file or gate read: the absolute file (the gate observable reads the thirteen `[S50.thresholds]` keys the
  scorer's model predicts, `Gate.project`, so the logged entry is exactly what `read` returns);
* a repository command: its stdout, from running the entry's own argv (`IO.Process.output`), exit code 0 required;

— runs the Observable's own `read` on them, and prints, per observation, whether the parsed value EQUALS the one the
log records. Any mismatch, unreadable file or non-zero exit makes the process exit 1. Read-only throughout.
-/

open ScmdReal.Pipeline

/-- A repo-relative path is the run tree's. -/
def resolve (p : String) : String :=
  if p.startsWith "/" then p else repoRoot ++ "/" ++ p

def timeDir : String := "/data/scmd/scratch/v6/view/logs"

def sortStrs (xs : List String) : List String := xs.mergeSort (fun a b => decide (a ≤ b))

/-- Strip leading and trailing whitespace. -/
def trimWs (s : String) : String :=
  String.ofList ((s.toList.dropWhile Char.isWhitespace).reverse.dropWhile Char.isWhitespace).reverse

/-- The argv a `/usr/bin/time` record carries, interpreter normalised to `python`, and whether it exited 0. -/
def timeRecord (file : String) : IO (Option (List String × Bool)) := do
  let s ← IO.FS.readFile file
  let ls := s.splitOn "\n" |>.map trimWs
  let exit0 := ls.contains "Exit status: 0"
  let pre := "Command being timed: \""
  match ls.find? (·.startsWith pre) with
  | none => pure none
  | some l =>
    let body := String.ofList (l.toList.drop pre.length)
    let body := if body.endsWith "\"" then String.ofList body.toList.dropLast else body
    let toks := (body.splitOn " ").filter (!·.isEmpty)
    let toks := match toks with
      | t :: r => (if t.endsWith "/python" || t == "python" then "python" else t) :: r
      | [] => []
    pure (some (toks, exit0))

structure Tally where
  ok : Nat := 0
  bad : Nat := 0

def report (t : IO.Ref Tally) (label : String) (good : Bool) (detail : String := "") : IO Unit := do
  IO.println s!"  [{good}] {label}{if good || detail.isEmpty then "" else s!"  -- {detail}"}"
  t.modify fun x => if good then { x with ok := x.ok + 1 } else { x with bad := x.bad + 1 }

/-- The input side of a command entry: its `/usr/bin/time` record exited 0 and ran `argv`. -/
def checkTime (t : IO.Ref Tally) (n : Nat) (file : String) (argv : List String) : IO Unit := do
  match ← timeRecord (timeDir ++ "/" ++ file) with
  | none => report t s!"#{n} input: {file} has a command line" false "no `Command being timed` line"
  | some (toks, exit0) =>
    report t s!"#{n} input: {file} exit status 0" exit0
    report t s!"#{n} input: {file} ran the entry's argv" (sortStrs toks == sortStrs argv)
      s!"recorded {toks}, entry {argv}"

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
        s!"read {(repr o).pretty 100 |>.take 400}"

/-! ## The tokenizer fit (`Scmd.Tok.Fit.log20261024`) -/

def fitPath : Scmd.Tok.Fit.Input → String
  | .census a => a.out ++ "/census.json"
  | .base a => a.out ++ "/CARD.json"
  | .fit a => a.out ++ "/CARD.json"
  | .readBack p => resolve p

/-- The `/usr/bin/time` record of a command entry, and the argv it must carry. -/
def fitTime : Scmd.Tok.Fit.Input → Option (String × List String)
  | .census a => some ("census.time", "python" :: a.argv)
  | .fit a =>
    some ("fit.time", ["python", "-m", "scmd.tok.cst.fit", "--fit-text", a.fitText, "--base", a.base, "--out", a.out] ++
      (match a.merges with | some m => ["--merges", toString m] | none => []))
  | .base _ => none
  | .readBack _ => none

def fit (t : IO.Ref Tally) : IO Unit := do
  IO.println "tokenizer fit: Scmd.Tok.Fit.log20261024 through Scmd.Tok.Observable.fitObservable.read"
  for x in Scmd.Tok.Fit.log20261024 do
    if let some (f, argv) := fitTime x.input then checkTime t x.n f argv
    checkFile t x.n (fitPath x.input) Scmd.Tok.Observable.fitObservable.read x.obs

/-! ## The view build (`Scmd.View.buildLog20261024`) -/

def view (t : IO.Ref Tally) : IO Unit := do
  IO.println "view build: Scmd.View.buildLog20261024 through Scmd.View.Observable.observable.read"
  for x in Scmd.View.buildLog20261024 do
    checkTime t x.n "build-encode.time" x.input.argv
    checkFile t x.n (x.input.out ++ "/manifest.json") Scmd.View.Observable.observable.read x.obs

/-! ## The post-build step (`Scmd.View.PostBuild.log20261024`) -/

open Scmd.View.PostBuild in
def postPath : Input → String
  | .splits _ _ v .. => v ++ "/splits.json"
  | .cores _ _ out rc _ => out ++ "/" ++ rc.name ++ ".json"
  | .audit _ _ v .. => v ++ "/audit.json"
  | .probes _ _ v _ _ _ on _ => v ++ "/" ++ (if on.isEmpty then "probes.json" else on)
  | .readBack p => resolve p

open Scmd.View.PostBuild in
def postTime : Input → Option String
  | .splits .. => some "splits-encode.time"
  | .cores .. => some "cores-encode.time"
  | .audit .. => some "audit-encode.time"
  | .probes .. => some "probes-encode.time"
  | .readBack _ => none

def postBuild (t : IO.Ref Tally) : IO Unit := do
  IO.println "view post-build: Scmd.View.PostBuild.log20261024 through Scmd.View.PostBuild.Observable.observable.read"
  for x in Scmd.View.PostBuild.log20261024 do
    if let some f := postTime x.input then checkTime t x.n f x.input.argv
    checkFile t x.n (postPath x.input) Scmd.View.PostBuild.Observable.observable.read x.obs

/-! ## The configuration channels (`ScmdReal.Pipeline.{Hosts,Gate,Repo}.log20261024`) -/

def hosts (t : IO.Ref Tally) : IO Unit := do
  IO.println "host files: Hosts.log20261024 through Observable.hostObservable.read"
  for x in Hosts.log20261024 do
    match x.input with
    | .read p => checkFile t x.n p Observable.hostObservable.read x.obs

def gate (t : IO.Ref Tally) : IO Unit := do
  IO.println "gate stanza: Gate.log20261024 through Observable.gateObservable.read"
  for x in Gate.log20261024 do
    match x.input with
    | .read p => checkFile t x.n p Observable.gateObservable.read x.obs

def repo (t : IO.Ref Tally) : IO Unit := do
  IO.println "repository: Repo.log20261024 through Observable.repoObservable.read (each entry's argv, run)"
  for x in Repo.log20261024 do
    let argv := x.input.argv
    match argv with
    | cmd :: args =>
      let out ← IO.Process.output { cmd := cmd, args := args.toArray }
      if out.exitCode != 0 then
        report t s!"#{x.n} {argv}: exit 0" false s!"exit {out.exitCode}: {out.stderr.take 200}"
      else
        match Observable.repoObservable.read out.stdout.toUTF8 with
        | none => report t s!"#{x.n} {argv}: read equals the recorded observation" false "unreadable stdout"
        | some o => report t s!"#{x.n} {argv}: read equals the recorded observation" (o = x.obs) s!"read {o}"
    | [] => report t s!"#{x.n}: empty argv" false

def main : IO Unit := do
  let t ← IO.mkRef ({} : Tally)
  fit t; view t; postBuild t; hosts t; gate t; repo t
  let r ← t.get
  IO.println s!"readbacks: {r.ok} true, {r.bad} false"
  if r.bad != 0 then IO.Process.exit 1
