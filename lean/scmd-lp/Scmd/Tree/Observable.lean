import Lean.Data.Json
import Scmd.Tree
import Scmd.Tree.Sampler
import Scmd.Tree.Launch
import Scmd.Tree.Sidecar
import Scmd.Tree.GoldControl
import Scmd.Score.Observable
/-!
# Tree.Observable — reading what the A4 lane's Externals wrote

The trusted parsers of the tree lane, the only tree module that imports `Lean` (LeanPrince2's rule; it also
imports the other `Scmd/Tree/*` modules so one import builds the lane):

* the sidecar build's `manifest.json` (`scmd/data/tree/build.py:936-958`, `json.dumps(…, sort_keys=True)`), and
  the observable's envelope `{"exit": N, "manifest": {…} | null}`;
* the tree gold control's `control.json` (`tools/measure/tree_gold_control.py:509-517`), and its envelope
  `{"exit": N, "control": {…} | null}`. A rate is read EXACTLY as the decimal it is printed as;
* `tt-score`'s `measurements.json` is `v5e-score`'s row shape (`_row`), read by `Scmd.Score.Observable`'s parser.

A missing or mistyped key reads as `none`: an unreadable document is not observed, never defaulted.
-/

open Lean

namespace Scmd.Tree.Observable

open Scmd.Tree.Sidecar Scmd.Tree.GoldControl

private def nat? (j : Json) (k : String) : Option Nat := (j.getObjValAs? Nat k).toOption
private def str? (j : Json) (k : String) : Option String := (j.getObjValAs? String k).toOption
private def bool? (j : Json) (k : String) : Option Bool := (j.getObjValAs? Bool k).toOption

def json? (b : ByteArray) : Option Json := (String.fromUTF8? b).bind (fun s => (Json.parse s).toOption)

/-- A string-valued object as its `(key, value)` pairs, in key order (the writer sorts keys). -/
def strPairs? (j : Json) : Option (List (String × String)) :=
  match j with
  | .obj kvs => kvs.foldl (fun acc k v => acc.bind fun xs => (v.getStr?.toOption).map fun s => xs ++ [(k, s)])
      (some [])
  | _ => none

/-- A sidecar `manifest.json` object. -/
def manifest? (j : Json) : Option SidecarManifest := do
  pure { format := ← str? j "format", viewId := ← str? j "view_id",
         viewManifestSha256 := ← str? j "view_manifest_sha256", viewConstSha256 := ← str? j "view_const_sha256",
         viewProofHolesSha256 := ← str? j "view_proof_holes_sha256", splitsSha256 := ← str? j "splits_sha256",
         populationSha := ← str? j "population_sha", tokenizerId := ← str? j "tokenizer_id",
         vocabSha := ← str? j "vocab_sha", vocabDocSha := ← str? j "vocab_doc_sha", k := ← nat? j "K",
         nCons := ← nat? j "n_cons", nSlots := ← nat? j "n_slots", lnCap := ← nat? j "Ln_cap",
         nExamples := ← nat? j "n_examples", nNodes := ← nat? j "n_nodes", limitFiles := ← nat? j "limit_files",
         printerCommit := ← str? j "printer_commit", fields := ← (j.getObjVal? "fields").toOption.bind strPairs? }

/-- The build envelope. -/
def buildEnvelope? (j : Json) : Option BuildObs := do
  let exit ← nat? j "exit"
  let manifest ← match j.getObjVal? "manifest" with
    | .ok .null | .error _ => some none
    | .ok m => (manifest? m).map some
  pure { exit, manifest }

/-- **The sidecar build observable.** -/
def buildObservable : Core.Observable Sidecar.surface :=
  { id := "tree-sidecar-manifest", instrument := "scmd.data.tree.build (<out>/manifest.json)", channel := .exec,
    read := fun b => (json? b).bind buildEnvelope? }

/-- A JSON number, exactly. -/
def ratOfNumber (n : JsonNumber) : Rat := (n.mantissa : Rat) / ((10 ^ n.exponent : Nat) : Rat)

/-- An optional rate: a number, or `null`. -/
def rate? (j : Json) (k : String) : Option (Option Rat) :=
  match j.getObjVal? k with
  | .ok (.num n) => some (some (ratOfNumber n))
  | .ok .null => some none
  | _ => none

/-- A `control.json` object. -/
def controlDoc? (j : Json) : Option ControlDoc := do
  pure { nTargets := ← nat? j "n_targets", accepted := ← nat? j "accepted", acceptedRate := ← rate? j "accepted_rate",
         pass := ← bool? j "pass", treePrintFailed := ← nat? j "tree_print_failed",
         treePrintFailedRate := ← rate? j "tree_print_failed_rate",
         refuseTreeComparisons := ← bool? j "refuse_tree_comparisons", noGoldTree := ← nat? j "no_gold_tree",
         renderError := ← nat? j "render_error", printed := ← nat? j "printed", source := ← str? j "source",
         populationKey := ← str? j "population_key", viewId := str? j "view_id" }

/-- The gold-control envelope. -/
def goldEnvelope? (j : Json) : Option GoldObs := do
  let exit ← nat? j "exit"
  let doc ← match j.getObjVal? "control" with
    | .ok .null | .error _ => some none
    | .ok m => (controlDoc? m).map some
  pure { exit, doc }

/-- **The tree gold-control observable** (R11). -/
def goldObservable : Core.Observable GoldControl.surface :=
  { id := "tree-gold-control-json", instrument := "tools/measure/tree_gold_control.py (control.json)",
    channel := .exec, read := fun b => (json? b).bind goldEnvelope? }

/-- **The `tt-score` observable**: `v5e-score`'s row shape, the same parser. -/
def ttObservable : Core.Observable GoldControl.ttSurface :=
  { id := "tt-score-measurements", instrument := "tt-score (measurements.json)", channel := .exec,
    read := fun b => (json? b).bind Scmd.Score.Observable.envelope? }

/-- `0.985` reads as exactly `985 / 1000`. -/
example : ratOfNumber ⟨985, 3⟩ = 985 / 1000 := by decide +kernel

/-! ## IO -/

/-- A sidecar's `manifest.json`. -/
def readManifest (p : System.FilePath) : IO SidecarManifest := do
  match (Json.parse (← IO.FS.readFile p)).toOption.bind manifest? with
  | some m => pure m
  | none => throw (IO.userError s!"{p}: not a scmd-tree/1 manifest")

/-- A tree gold control's `control.json`. -/
def readControl (p : System.FilePath) : IO ControlDoc := do
  match (Json.parse (← IO.FS.readFile p)).toOption.bind controlDoc? with
  | some d => pure d
  | none => throw (IO.userError s!"{p}: not a tree gold control.json")

end Scmd.Tree.Observable
