import Lean.Data.Json
import Scmd.Evidence.TrainRows
import Scmd.Evidence.StepTokens
import Scmd.Evidence.Hashes
import Scmd.Evidence.View
import Scmd.Evidence.Tree

/-!
# Evidence.Observable — the trusted parsers of the replay harnesses' dumps

The only `Scmd/Evidence/` module that imports `Lean` (LeanPrince2's rule). Each `read` parses the bytes an
instrument wrote — a `tools/evidence/*.py` JSON document (`json.dumps(…, sort_keys=True)`), or one line of a run
journal — into the harness's observation type. A missing or mistyped key reads as `none`: an unreadable document is
not observed, never defaulted. The re-derivations that read the shard's binary arrays live in
`Smoke/Evidence.lean`.
-/

open Lean

namespace Scmd.Evidence.Observable

private def nat? (j : Json) (k : String) : Option Nat := (j.getObjValAs? Nat k).toOption
private def str? (j : Json) (k : String) : Option String := (j.getObjValAs? String k).toOption

def json? (b : ByteArray) : Option Json := (String.fromUTF8? b).bind (fun s => (Json.parse s).toOption)

/-- A string-valued object as its `(key, value)` pairs, in key order. -/
def strPairs? (j : Json) : Option (List (String × String)) :=
  match j with
  | .obj kvs => kvs.foldl (fun acc k v => acc.bind fun xs => (v.getStr?.toOption).map fun s => xs ++ [(k, s)])
      (some [])
  | _ => none

/-- The length of an array-valued key. -/
private def len? (j : Json) (k : String) : Option Nat :=
  match j.getObjVal? k with
  | .ok (.arr a) => some a.size
  | _ => none

/-! ## #7 — `train_rows.json` -/

def trainRows? (j : Json) : Option TrainRows.Obs := do
  pure { nConst := ← nat? j "n_const", nTrain := ← nat? j "n_train_universe",
         statsTrainRows := ← nat? j "stats_train_rows", splitsSha256 := some (← str? j "splits_sha256"),
         constSha256 := some (← str? j "const_sha256") }

def trainRowsObservable : Core.Observable TrainRows.surface :=
  { id := "lp-evidence train_rows.json", instrument := "tools/evidence/train_rows.py", channel := .exec,
    read := fun b => (json? b).bind trainRows? }

/-! ## #11 — one step row of a run journal -/

/-- A step row's `tokens`, as the exact decimal the journal prints (`JsonNumber`'s mantissa and exponent);
`some none` for a line that is not a step row. -/
def stepTokens? (j : Json) : Option StepTokens.Obs :=
  match j.getObjValAs? String "kind" with
  | .ok "step" =>
    match j.getObjVal? "tokens" with
    | .ok (.num n) => some (some ⟨n.mantissa, n.exponent⟩)
    | _ => none
  | .ok _ => some none
  | .error _ => none

/-- The step a journal line records (`none` for a non-step line). -/
def stepOf? (j : Json) : Option Nat :=
  match j.getObjValAs? String "kind" with
  | .ok "step" => nat? j "step"
  | _ => none

def stepTokensObservable : Core.Observable StepTokens.surface :=
  { id := "run journal step row", instrument := "metrics.jsonl (one line)", channel := .other "file",
    read := fun b => (json? b).bind stepTokens? }

/-! ## #2/#3 — `tok_id.json`, `view_id.json` -/

def tokId? (j : Json) : Option Hashes.TokIdObs := do
  pure { recorded := ← str? j "recorded", derived := ← str? j "derived", canonSha256 := ← str? j "canon_sha256",
         files := ← (j.getObjVal? "files").toOption.bind strPairs? }

def viewId? (j : Json) : Option Hashes.ViewIdObs := do
  pure { viewFormat := ← str? j "view_format", databaseId := ← str? j "database_id",
         tokenizerId := ← str? j "tokenizer_id", codeSha := ← str? j "code_sha",
         specCanonSha256 := ← str? j "spec_canon_sha256", recorded := ← str? j "recorded",
         derived := ← str? j "derived" }

/-- Either report, by its `format`. -/
def hashes? (j : Json) : Option Hashes.Obs :=
  match str? j "format" with
  | some "scmd-lp-evidence/tok-id/1" => (tokId? j).map .tokId
  | some "scmd-lp-evidence/view-id/1" => (viewId? j).map .viewId
  | _ => none

def hashesObservable : Core.Observable Hashes.surface :=
  { id := "lp-evidence {tok_id,view_id}.json", instrument := "tools/evidence/{tok_id,view_id}.py", channel := .exec,
    read := fun b => (json? b).bind hashes? }

/-! ## #6/#5 — `universe_rule.json`, `slot_layout.json` -/

def rule? (j : Json) : Option View.RuleObs := do
  pure { goldPool := ← nat? j "gold_pool", nRule := ← nat? j "n_rule", nUniverse := ← nat? j "n_universe",
         ruleOutsideUniverse := ← len? j "rule_outside_universe",
         universeOutsideRule := ← nat? j "universe_outside_rule",
         goldOutsideUniverse := ← nat? j "gold_outside_universe", targetD1Disagree := ← nat? j "target_d1_disagree" }

def ruleObservable : Core.Observable View.ruleSurface :=
  { id := "lp-evidence universe_rule.json", instrument := "tools/evidence/universe_rule.py", channel := .exec,
    read := fun b => (json? b).bind rule? }

def layout? (j : Json) : Option View.LayoutObs := do
  pure { nChecked := ← nat? j "n_universe", nOk := ← nat? j "n_layout_ok", nCompanions := ← nat? j "n_companions",
         nCompanionsInUniverse := ← nat? j "n_companions_in_universe" }

def layoutObservable : Core.Observable View.layoutSurface :=
  { id := "lp-evidence slot_layout.json", instrument := "tools/evidence/slot_layout.py", channel := .exec,
    read := fun b => (json? b).bind layout? }

/-! ## #26 — `grammar_table.json` -/

/-- The Python instrument's count: rows, and rows `grammar_check` passed. -/
def grammar? (j : Json) : Option Tree.GObs := do
  let n ← nat? j "n_rows"
  let bad ← nat? j "python_grammar_check_failures"
  pure ⟨n, n - bad⟩

/-- The tabulated `vocab.expand`: `(c, s) ↦ [ChildSpec]`. -/
def expandTable? (j : Json) : Option (List ((Nat × Nat) × List Scmd.Tree.Sampler.ChildSpec)) := do
  let .ok (.arr rows) := j.getObjVal? "expand" | none
  rows.toList.mapM fun r => do
    let .arr xs := r | none
    let #[c, s, .arr kids] := xs | none
    let c ← c.getNat?.toOption
    let s ← s.getNat?.toOption
    let ks ← kids.toList.mapM fun k => do
      let .arr t := k | none
      let #[sl, au, ch] := t | none
      pure { slot := ← sl.getNat?.toOption, auto := ← au.getInt?.toOption, chained := ← ch.getBool?.toOption }
    pure ((c, s), ks)

def grammarObservable : Core.Observable Tree.gSurface :=
  { id := "lp-evidence grammar_table.json", instrument := "tools/evidence/grammar_table.py", channel := .exec,
    read := fun b => (json? b).bind grammar? }

end Scmd.Evidence.Observable
