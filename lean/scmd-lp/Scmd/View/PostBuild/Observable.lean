import Lean.Data.Json
import Scmd.View.PostBuild

/-!
# View.PostBuild.Observable — reading the post-build step's files

The trusted parser of `Scmd.View.PostBuild.surface`: a file one of `cli2 splits|cores|audit|probes` wrote,
as bytes, to a `PostBuild.Obs`. Which file it is is read off the file itself:

```
splits.json                   {"format": "scmd-view-splits/3", "scheme", "seed", "splits": [S], "sizes": {S: N},
                               "stats": {"n_rows", "train_rows", "test_rows": {S: N}, "cross_split_alpha_twins"}}
cores/<arm>.json              {"format": "scmd-view-core/1", "arm", "source": {"view_id", "database_id", "split"},
                               "n_train_rows", "n_unresolved", "n_in_view_consts", "constants": [...]}
eval_populations_v6.json      {"format": "scmd-v6-population/1", "seed", "final",
                               "populations": {S: {"n", "view_id", "splits_sha256"}}}
audit.json                    {"accounting": ..., "database_id": HEX64, ...}
probes.json                   {"draws": ..., "view_id": HEX64, "n_rows": N, ...}
```
src: scmd/data/view/cli2.py:252-391 (the writers), splits2.py:174-541, core.py:148-182, audit2.py, probes2.py.
A file that parses as JSON but matches none of these reads as `other`; bytes that are not UTF-8 JSON,
or a recognised file with a missing or mistyped key, are not observed (`none`). Only `Lean.Data.Json` is
imported (LeanPrince2's rule).
-/

namespace Scmd.View.PostBuild.Observable
open Lean

private def nat? (j : Json) (k : String) : Option Nat := (j.getObjValAs? Nat k).toOption
private def str? (j : Json) (k : String) : Option String := (j.getObjValAs? String k).toOption
private def bool? (j : Json) (k : String) : Option Bool := (j.getObjValAs? Bool k).toOption
private def obj? (j : Json) (k : String) : Option Json := (j.getObjVal? k).toOption
private def has (j : Json) (k : String) : Bool := (obj? j k).isSome

/-- A JSON object of naturals, as a key-sorted list. -/
private def natMap? (j : Json) : Option (List (String × Nat)) := do
  let kvs ← j.getObj?.toOption
  kvs.toList.mapM (fun (k, v) => (v.getNat?.toOption).map (k, ·))

def splits? (j : Json) : Option SplitsObs := do
  let st ← obj? j "stats"
  pure {
    format := ← str? j "format"
    scheme := ← str? j "scheme"
    seed := ← nat? j "seed"
    splits := ← (j.getObjValAs? (List String) "splits").toOption
    sizes := ← natMap? (← obj? j "sizes")
    nRows := ← nat? st "n_rows"
    trainRows := ← nat? st "train_rows"
    testRows := ← natMap? (← obj? st "test_rows")
    crossSplitAlphaTwins := ← nat? st "cross_split_alpha_twins" }

def core? (j : Json) : Option CoreObs := do
  let src ← obj? j "source"
  let cs ← (obj? j "constants" >>= fun c => c.getArr?.toOption)
  pure {
    format := ← str? j "format"
    arm := ← str? j "arm"
    viewId := ← str? src "view_id"
    databaseId := ← str? src "database_id"
    split := ← str? src "split"
    nTrainRows := ← nat? j "n_train_rows"
    nUnresolved := ← nat? j "n_unresolved"
    nInViewConsts := ← nat? j "n_in_view_consts"
    nConstants := cs.size }

def population? (j : Json) : Option PopulationObs := do
  let ps ← (obj? j "populations" >>= fun p => p.getObj?.toOption)
  let pops ← ps.toList.mapM (fun (k, v) => do
    pure { slice := k, n := ← nat? v "n", viewId := ← str? v "view_id",
           splitsSha256 := ← str? v "splits_sha256" : Population })
  pure { format := ← str? j "format", seed := ← nat? j "seed", populations := pops,
         final := ← bool? j "final" }

/-- A parsed post-build file. -/
def obs? (j : Json) : Option Obs :=
  match str? j "format" with
  | some "scmd-view-splits/3" => (splits? j).map .splits
  | some "scmd-view-core/1" => (core? j).map .core
  | some "scmd-v6-population/1" => (population? j).map .population
  | _ =>
    if has j "draws" then (do pure (.probes (← str? j "view_id") (← nat? j "n_rows")))
    else if has j "accounting" then (str? j "database_id").map .audit
    else some .other

/-- **The trusted parser**: a post-build file's bytes to an observation, or nothing. -/
def read (bs : ByteArray) : Option Obs := do
  let s ← String.fromUTF8? bs
  let j ← (Json.parse s).toOption
  obs? j

/-- The observable: the file the subcommand wrote, read back over `exec` (`cat`). -/
def observable : Core.Observable Scmd.View.PostBuild.surface where
  id := "view.postbuild"
  instrument := "<view>/splits.json | config/views/cores/<arm>.json | tests/fixtures/eval_populations_v6.json | <view>/{audit,probes}.json"
  channel := .exec
  read := read

end Scmd.View.PostBuild.Observable
