import Lean.Data.Json
import Scmd.Score.External
/-!
# Score.Observable — reading what `v5e-score` and `v5e-floor` wrote

The trusted parsers of the scorer's and the floor's surfaces:

* `measurements.json` (`cmd_v5e_score`, `scmd/eval/v5e_cli.py:1176-1181`): a JSON array of rows
  `{"key", "measured", "target", "tol", "source", "verdict"}` (`_row`, `scmd/report/s16.py:40-44`). A `measured`
  number is read EXACTLY as the decimal it is printed as (`JsonNumber`'s mantissa and exponent to a `Rat`), so the
  comparison with the model's exact rationals (`Scmd.Score.External.closeQ`) involves no float of ours.
* The observable's own envelope, one per run, written by whoever ran it: `{"exit": N, "measurements": [...] | null}`
  (the exit code is the process's; `measurements.json` is written before `SUMMARY.json` and `per_target.jsonl`,
  so a run can exit 1 having written it).
* `floor.json` (`cmd_v5e_floor`, `v5e_cli.py:920-927`).

The only scorer module that imports `Lean`, by LeanPrince2's rule.
-/

open Lean Scmd.Score.External

namespace Scmd.Score.Observable

/-- A JSON number, exactly. -/
def ratOfNumber (n : JsonNumber) : Rat := (n.mantissa : Rat) / ((10 ^ n.exponent : Nat) : Rat)

/-- A `measured` value. -/
def mval (j : Json) : MVal :=
  match j with
  | .num n => .num (ratOfNumber n)
  | .str s => .str s
  | .bool b => .bool b
  | .null => .null
  | other => .other other.compress

/-- One row of `measurements.json`. -/
def row? (j : Json) : Option Row := do
  let key ← (j.getObjValAs? String "key").toOption
  let verdict ← (j.getObjValAs? String "verdict").toOption
  let measured := match j.getObjVal? "measured" with
    | .ok v => mval v
    | .error _ => .null
  pure { key, measured, verdict }

/-- The rows of `measurements.json`. -/
def rows? (j : Json) : Option (List Row) :=
  match j with
  | .arr xs => xs.toList.mapM row?
  | _ => none

/-- The envelope `{"exit", "measurements"}`. -/
def envelope? (j : Json) : Option ScoreObs := do
  let exit ← (j.getObjValAs? Nat "exit").toOption
  let rows ← match j.getObjVal? "measurements" with
    | .ok .null | .error _ => some none
    | .ok m => (rows? m).map some
  pure { exit, rows }

def json? (b : ByteArray) : Option Json := (String.fromUTF8? b).bind (fun s => (Json.parse s).toOption)

/-- **The scorer observable.** `read` is the trusted parser: the envelope's bytes to a `ScoreObs`. -/
def observable : Core.Observable Scmd.Score.External.surface :=
  { id := "v5e-score-measurements", instrument := "v5e-score (measurements.json)", channel := .exec,
    read := fun b => (json? b).bind envelope? }

/-- `floor.json`. -/
def floorDoc? (j : Json) : Option FloorDoc := do
  let strs (k : String) : Option (List String) := match j.getObjVal? k with
    | .ok (.arr xs) => xs.toList.mapM (·.getStr?.toOption)
    | _ => none
  pure { battery := ← strs "battery", nTargets := ← (j.getObjValAs? Nat "n_targets").toOption,
         populationSha := ← (j.getObjValAs? String "population_sha").toOption,
         populationKey := ((j.getObjValAs? String "population_key").toOption).getD "test1000",
         reachable := ← strs "reachable", nUnverified := ((j.getObjValAs? Nat "n_unverified").toOption).getD 0 }

/-- **The floor observable.** -/
def floorObservable : Core.Observable floorSurface :=
  { id := "v5e-floor-json", instrument := "v5e-floor (floor.json)", channel := .exec,
    read := fun b => (json? b).bind floorDoc? }

/-- `0.123457` reads as exactly `123457 / 10⁶`. -/
example : ratOfNumber ⟨123457, 6⟩ = 123457 / 1000000 := by decide +kernel

/-! ## IO -/

/-- A `measurements.json` written by a run that exited `exit`. -/
def readMeasurements (p : System.FilePath) (exit : Nat := 0) : IO ScoreObs := do
  match Json.parse (← IO.FS.readFile p) with
  | .ok j =>
    match rows? j with
    | some rs => pure { exit, rows := some rs }
    | none => throw (IO.userError s!"{p}: not a measurements array")
  | .error e => throw (IO.userError s!"{p}: {e}")

/-- A `floor.json`. -/
def readFloor (p : System.FilePath) : IO FloorDoc := do
  match (Json.parse (← IO.FS.readFile p)).toOption.bind floorDoc? with
  | some d => pure d
  | none => throw (IO.userError s!"{p}: not a floor.json")

end Scmd.Score.Observable
