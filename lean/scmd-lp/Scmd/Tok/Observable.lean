import Lean.Data.Json
import Scmd.Tok.Fit
import Scmd.Tok.Codec

/-!
# Tok.Observable — reading the tokenizer stage's files

Two trusted parsers, one per tokenizer External:

* `fitObservable` (`Scmd.Tok.Fit.surface`): an artifact's `CARD.json`, its `tokenizer.json`, or a census's
  `census.json`, told apart by their keys:
  ```
  CARD.json       {"key": "cst2k", "stage", "V", "n_merges", "base": {"n"}, "self_id", "rule": {"word_floor"},
                   "V_from"?, "base_tokenizer_id"?, "fit_text": {"sha256"}?, "database": {"database_id"},
                   "population": {"census": {"argv": [S]}}, "tokenizer_id"}
  tokenizer.json  {"model": {"merges": [...]}, ...}                         (the HF BPE fit)
  census.json     {"argv": [S], "database": S, ...}
  ```
  src: tools/measure/cst2k_release.py:481-533 (`_write_census`), :585-615 (the base card),
  scmd/tok/cst/fit.py:245-271 (the fitted card).
* `measureObservable` (`Scmd.Tok.Codec.surface`): `measurements.json` (`rows[0].by_stream` and the `<unk>`
  row, `tokenizer_id`), or `texts.jsonl` (one record per text, folded the way `MeasureAcc.add` folds them:
  a record with `r` is a refusal, otherwise `rt` and `unk` count).
  src: tools/measure/cst2k_release.py:1084-1094 (`MeasureAcc.add`), :1117-1195 (`summarise_measure`).

A missing or mistyped key reads as `none`. Only `Lean.Data.Json` is imported (LeanPrince2's rule).
-/

namespace Scmd.Tok.Observable
open Lean

private def nat? (j : Json) (k : String) : Option Nat := (j.getObjValAs? Nat k).toOption
private def str? (j : Json) (k : String) : Option String := (j.getObjValAs? String k).toOption
private def bool? (j : Json) (k : String) : Option Bool := (j.getObjValAs? Bool k).toOption
private def obj? (j : Json) (k : String) : Option Json := (j.getObjVal? k).toOption
private def has (j : Json) (k : String) : Bool := (obj? j k).isSome
/-- An optional key: absent is `some none`; present but mistyped is `none`. -/
private def optStr? (j : Json) (k : String) : Option (Option String) :=
  match obj? j k with
  | none => some none
  | some Json.null => some none
  | some v => (v.getStr?.toOption).map some

/-- A parsed `CARD.json`. -/
def card? (j : Json) : Option Fit.Card := do
  let base ← obj? j "base"
  let rule ← obj? j "rule"
  let db ← obj? j "database"
  let cen ← obj? (← obj? j "population") "census"
  let fitSha ← match obj? j "fit_text" with
    | none => some none
    | some f => (str? f "sha256").map some
  pure {
    key := ← str? j "key"
    stage := ← str? j "stage"
    V := ← nat? j "V"
    nMerges := ← nat? j "n_merges"
    baseN := ← nat? base "n"
    selfId := ← nat? j "self_id"
    wordFloor := ← nat? rule "word_floor"
    vFrom := ← optStr? j "V_from"
    baseTokenizerId := ← optStr? j "base_tokenizer_id"
    fitTextSha := fitSha
    databaseId := ← str? db "database_id"
    censusArgv := ← (cen.getObjValAs? (List String) "argv").toOption
    tokenizerId := ← str? j "tokenizer_id" }

/-- A parsed tokenizer-stage file. -/
def fitObs? (j : Json) : Option Fit.Obs :=
  if str? j "key" == some "cst2k" then (card? j).map .card
  else if has j "model" then do
    let m ← obj? j "model"
    let ms ← (obj? m "merges" >>= fun x => x.getArr?.toOption)
    pure (.merges ms.size)
  else if has j "argv" then (do pure (.census { argv := ← (j.getObjValAs? (List String) "argv").toOption }))
  else some .other

/-- **The trusted parser** of the fit surface. -/
def readFit (bs : ByteArray) : Option Fit.Obs := do
  let s ← String.fromUTF8? bs
  let j ← (Json.parse s).toOption
  fitObs? j

def fitObservable : Core.Observable Fit.surface where
  id := "tok.fit"
  instrument := "<artifact>/CARD.json | <artifact>/tokenizer.json | <census>/census.json"
  channel := .exec
  read := readFit

/-! ## The measurement -/

/-- `measurements.json`: the encoded and round-trip counts per stream (`rows[k].by_stream` of the
`v5e.cst2k_round_trip_frac` row), the `<unk>` row's `measured`, and `n_texts`. -/
def measurements? (j : Json) : Option Codec.MeasureObs := do
  let rows ← (obj? j "rows" >>= fun r => r.getArr?.toOption)
  let rt ← rows.toList.find? (fun r => str? r "key" == some "v5e.cst2k_round_trip_frac")
  let un ← rows.toList.find? (fun r => str? r "key" == some "v5e.cst2k_unk")
  let bs ← (obj? rt "by_stream" >>= fun b => b.getObj?.toOption)
  let per ← bs.toList.mapM (fun (_, v) => do pure (← nat? v "n", ← nat? v "round_trip"))
  pure { tokenizerId := str? j "tokenizer_id", nTexts := ← nat? j "n_texts",
         nEncoded := (per.map Prod.fst).sum, nRoundTrip := (per.map Prod.snd).sum, unk := ← nat? un "measured" }

/-- One `texts.jsonl` record folded into the counts, as `MeasureAcc.add` does. -/
def addRecord (acc : Codec.MeasureObs) (r : Json) : Option Codec.MeasureObs :=
  if has r "r" then some { acc with nTexts := acc.nTexts + 1 } else do
    let rt ← bool? r "rt"
    let u ← nat? r "unk"
    pure { acc with nTexts := acc.nTexts + 1, nEncoded := acc.nEncoded + 1,
                    nRoundTrip := acc.nRoundTrip + (if rt then 1 else 0), unk := acc.unk + u }

/-- `texts.jsonl`, line by line. -/
def texts? (s : String) : Option Codec.MeasureObs :=
  (s.splitOn "\n").foldlM (fun acc line =>
      if line.isEmpty then some acc else do addRecord acc (← (Json.parse line).toOption))
    { tokenizerId := none, nTexts := 0, nEncoded := 0, nRoundTrip := 0, unk := 0 }

/-- **The trusted parser** of the measurement surface: `measurements.json` when the bytes are one JSON
object with `rows`, else `texts.jsonl`. -/
def readMeasure (bs : ByteArray) : Option (Option Codec.MeasureObs) := do
  let s ← String.fromUTF8? bs
  match Json.parse s with
  | .ok j => if has j "rows" then (measurements? j).map some else (texts? s).map some
  | .error _ => (texts? s).map some

def measureObservable : Core.Observable Codec.surface where
  id := "tok.measure"
  instrument := "<out>/measurements.json | <out>/texts.jsonl"
  channel := .exec
  read := readMeasure

end Scmd.Tok.Observable
