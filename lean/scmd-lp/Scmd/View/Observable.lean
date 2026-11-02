import Lean.Data.Json
import Scmd.View
-- the other trusted parsers of the view/tokenizer stages, imported here so that `Scmd` (whose root
-- imports this file) builds them; each is its own module and imports only `Lean.Data.Json`. The assembly
-- probe's parser (`Scmd.Assembly.Observable`) imports THIS one (the shard header is the builder's), so it is
-- built from `Scmd`'s root directly.
import Scmd.View.PostBuild.Observable
import Scmd.Tok.Observable

/-!
# View.Observable — reading a built view's `manifest.json`

The view builder (`python -m scmd.data.view.cli2 build`, `scmd/data/view/build2.py`) writes
`<out>/manifest.json`. This module turns its bytes into a `Scmd.View.Manifest`: the surface's
`Observable.read`, the trusted parser. It imports `Lean` only for `Lean.Data.Json` (LeanPrince2's rule),
and it also imports the other stages' parsers (post-build, tokenizer) so that `Scmd` builds them.

The keys read (src: scmd/train/v5e.py:161,217-296, which reads the same keys on the run side):
```
{"format": "scmd-view/2", "stage": "encode", "n_examples": N, "n_universe": N,
 "view": {"name": S, "view_id": HEX64, "database_id": HEX64, "code_sha": HEX64,
          "spec": {"geometry": {"lt": N, "ly": N, "lp": N, "k_max": N, "k_buckets": [N],
                                "index_pool": N, "refuse": B, "proof_eos": B}}},
 "tokenizer": {"name": "cst2k", "tokenizer_id": HEX64, "vocab_size": N, "self_id": N},
 "hole_id": Z, "files": {PATH: HEX64, …}, "companions": {"marker_ids": {MARKER: [N], …}},
 "stats": {"n_rows": N, "refusals": {KEY: N, …}}}
```
The last four are written by the same build (`ViewBuilder2.finish`, scmd/data/view/build2.py:930-1002) and read
by the assembler before it assembles (`Shard2(verify=True)`, scmd/data/view/shard2.py:266-277): the shard
header (`Scmd.View.ShardHeader`, `Manifest.header`) is this observable's, not the assembler's.
A missing or mistyped key reads as `none`: an unreadable manifest is not observed, never defaulted. An object's
keys come back in key order (Lean's `Json` object is an ordered map; Python writes `files` and
`stats.refusals` sorted).
-/

namespace Scmd.View.Observable
open Lean

private def nat? (j : Json) (k : String) : Option Nat := (j.getObjValAs? Nat k).toOption
private def str? (j : Json) (k : String) : Option String := (j.getObjValAs? String k).toOption
private def bool? (j : Json) (k : String) : Option Bool := (j.getObjValAs? Bool k).toOption
private def obj? (j : Json) (k : String) : Option Json := (j.getObjVal? k).toOption

private def int? (j : Json) (k : String) : Option Int := (j.getObjValAs? Int k).toOption

/-- An object's entries, in key order, each read by `f`. -/
private def entries? {α : Type} (j : Json) (f : Json → Option α) : Option (List (String × α)) := do
  let o ← j.getObj?.toOption
  o.toList.mapM (fun (k, v) => (f v).map (k, ·))

/-- A parsed manifest object. -/
def manifest? (j : Json) : Option Manifest := do
  let view ← obj? j "view"
  let tok ← obj? j "tokenizer"
  let g ← obj? (← obj? view "spec") "geometry"
  let kBuckets ← (g.getObjValAs? (List Nat) "k_buckets").toOption
  let files ← entries? (← obj? j "files") (fun v => v.getStr?.toOption)
  let markerIds ← entries? (← obj? (← obj? j "companions") "marker_ids")
    (fun v => (fromJson? v : Except String (List Nat)).toOption)
  let stats ← obj? j "stats"
  let refusals ← entries? (← obj? stats "refusals") (fun v => (fromJson? v : Except String Nat).toOption)
  pure {
    holeId := ← int? j "hole_id"
    files := files
    markerIds := markerIds
    nRows := ← nat? stats "n_rows"
    refusals := refusals
    format := ← str? j "format"
    stage := ← str? j "stage"
    name := ← str? view "name"
    viewId := ← str? view "view_id"
    databaseId := ← str? view "database_id"
    codeSha := ← str? view "code_sha"
    tokenizerName := ← str? tok "name"
    tokenizerId := ← str? tok "tokenizer_id"
    vocabSize := ← nat? tok "vocab_size"
    selfId := ← nat? tok "self_id"
    nExamples := ← nat? j "n_examples"
    nUniverse := ← nat? j "n_universe"
    lt := ← nat? g "lt"
    ly := ← nat? g "ly"
    lp := ← nat? g "lp"
    kMax := ← nat? g "k_max"
    kBuckets := kBuckets
    indexPool := ← nat? g "index_pool"
    refuse := ← bool? g "refuse"
    proofEos := ← bool? g "proof_eos" }

/-- **The trusted parser**: `manifest.json`'s bytes to a manifest, or nothing. -/
def read (bs : ByteArray) : Option Manifest := do
  let s ← String.fromUTF8? bs
  let j ← (Json.parse s).toOption
  manifest? j

/-- The shard header a manifest's bytes carry (the assembler's pre-assembly check reads exactly these keys). -/
def header? (j : Json) : Option ShardHeader := (manifest? j).map Manifest.header

/-- The observable: the manifest file the build wrote, read back over `exec` (`cat`). -/
def observable : Core.Observable Scmd.View.surface where
  id := "view.manifest"
  instrument := "<out>/manifest.json"
  channel := .exec
  read := read

end Scmd.View.Observable
