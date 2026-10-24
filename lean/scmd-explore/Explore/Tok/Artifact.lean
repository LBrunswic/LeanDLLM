import Lean.Data.Json

/-!
# Explore.Tok.Artifact — a cst2k tokenizer artifact directory, loaded for decoding

A standalone port of the parts of `scmd.tok.cst.tokenizer.Cst2k` (`~/LeanDLLM-lp2`,
`scmd/tok/cst/tokenizer.py:76-170`) and `scmd.tok.cst.encode.Alphabet` (`encode.py:57-90`) that
DECODING needs. Generic over the directory: `cst2k_v6` (the v6 view,
`~/LeanDLLM-lp2/scmd/tok/artifacts/cst2k_v6`) and the v5e `cst2k`
(`~/LeanDLLM-v6/scmd/tok/artifacts/cst2k`) load the same way.

* `symbols.json` — `{"n_special", "keys", "classes"}`: base symbol `i` has key `keys[i]` (its first
  character is its class: `P` hole, `x` local, `s` syntax, `n` numeral char, `l<n>` layout, `_` space,
  `g` glue, `t` term-family keyword) and display class `classes[i]`. Ids `0 … n_special-1` are the
  specials (`<pad> <mask> <target> <base> <premise> <proof> <eos> <unk>`), `⟨self⟩` is the key
  `"⟨self⟩"` (id 8 in both artifacts).
* the MERGE VIEW: base symbol `i ≥ n_special` is the character `chr(0xF0000 + i)`, except a local,
  which is `P` (a name); a special is `""`. `tokenizer.json`'s `model.merges` (pairs `[a, b]` or
  `"a b"`) append token `V_base + k` with view `a ++ b` (`Cst2k.__post_init__`, `:86-96`).
* `CARD.json` — `tokenizer_id`, `V`, `stage`, `self_id` (recorded, compared, never recomputed: the
  sha256 re-derivation is Python's `tokenizer_id_of`).

Only `Lean.Data.Json` is imported.
-/

namespace Explore.Tok
open Lean

/-- The merge view's name character (`encode.NAME_CHAR`). -/
def nameChar : Char := 'P'
/-- The base of the merge view's private-use characters (`encode.PUA_BASE`). -/
def puaBase : Nat := 0xF0000

/-- Fixed special ids (`SPECIAL_TOKENS`' order, checked at load). -/
def padId : Nat := 0
def maskId : Nat := 1
def eosId : Nat := 6
/-- The specials in id order, as both artifacts store them. -/
def specialKeys : Array String :=
  #["<pad>", "<mask>", "<target>", "<base>", "<premise>", "<proof>", "<eos>", "<unk>"]
/-- `SELF_KEY`. -/
def selfKey : String := "⟨self⟩"

/-- A loaded cst2k artifact. -/
structure Artifact where
  dir : String
  tokenizerId : String
  stage : String
  /-- base symbol keys, in id order -/
  keys : Array String
  /-- each base symbol's display class (`symbols.json` `classes`) -/
  classes : Array String
  nSpecial : Nat
  /-- id ↦ merge-view string, for every id in `[0, V)` -/
  tokenView : Array String
  selfId : Nat
  /-- the card's `V` when it records one -/
  cardV : Option Nat
  deriving Inhabited

namespace Artifact

/-- `V`: the number of ids (`len(token_view)`). -/
def V (A : Artifact) : Nat := A.tokenView.size

/-- Whether base id `x` is a local (`keys[x][0] == "x"`). -/
def isLocal (A : Artifact) (x : Nat) : Bool :=
  match A.keys[x]? with
  | some k => k.front == 'x'
  | none => false

/-- `alphabet.key_of_char[c]`: the base key a merge-view character spells (`none` for `P`, a special's
empty view, or a character outside the alphabet). -/
def keyOfChar (A : Artifact) (c : Char) : Option String :=
  if c == nameChar || c.toNat < puaBase then none
  else
    let i := c.toNat - puaBase
    if i < A.nSpecial then none
    else match A.keys[i]? with
      | some k => if k.front == 'x' then none else some k
      | none => none

private def str? (j : Json) (k : String) : Option String := (j.getObjValAs? String k).toOption
private def nat? (j : Json) (k : String) : Option Nat := (j.getObjValAs? Nat k).toOption

/-- The merge pairs of an HF `tokenizer.json` (`merges_of`: both serialisations). -/
def mergesOf (j : Json) : Except String (Array (String × String)) := do
  let m ← j.getObjVal? "model"
  let ms ← (← m.getObjVal? "merges").getArr?
  ms.mapM fun x => match x with
    | Json.str s =>
      match s.splitOn " " with
      | [a, b] => pure (a, b)
      | _ => throw s!"merge {s.quote} is not two pieces"
    | Json.arr #[Json.str a, Json.str b] => pure (a, b)
    | _ => throw "a merge is neither \"a b\" nor [a, b]"

/-- Read a JSON file. -/
def readJson (p : System.FilePath) : IO Json := do
  let s ← IO.FS.readFile p
  match Json.parse s with
  | .ok j => pure j
  | .error e => throw <| IO.userError s!"{p}: {e}"

/-- **Load an artifact directory** (`Cst2k.load`, fitted: `tokenizer.json` present; `Cst2k.base` when
it is absent or `base := true`). Refuses specials not at ids 0-7, a missing `⟨self⟩`, and a fitted `V`
that disagrees with the card. -/
def load (dir : System.FilePath) (base : Bool := false) : IO Artifact := do
  let sy ← readJson (dir / "symbols.json")
  let card ← (do readJson (dir / "CARD.json")) <|> pure (Json.mkObj [])
  let ex {α} (r : Except String α) : IO α := match r with
    | .ok a => pure a
    | .error e => throw <| IO.userError s!"{dir}: {e}"
  let keys ← ex ((sy.getObjValAs? (Array String) "keys"))
  let classes := (sy.getObjValAs? (Array String) "classes").toOption.getD #[]
  let nSpecial ← ex (sy.getObjValAs? Nat "n_special")
  if keys.extract 0 specialKeys.size != specialKeys then
    throw <| IO.userError s!"{dir}: the specials are not at ids 0-7"
  let some selfId := keys.findIdx? (· == selfKey) | throw <| IO.userError s!"{dir}: no {selfKey}"
  let mut view : Array String := #[]
  for i in [0:keys.size] do
    let k := keys[i]!
    view := view.push (if i < nSpecial then "" else if k.front == 'x' then "P"
      else String.singleton (Char.ofNat (puaBase + i)))
  let tokPath := dir / "tokenizer.json"
  let fitted := !base && (← tokPath.pathExists)
  if fitted then
    let tj ← readJson tokPath
    for (a, b) in (← ex (mergesOf tj)) do
      view := view.push (a ++ b)
  let cardV := nat? card "V"
  if fitted then
    if let some v := cardV then
      if v != view.size then throw <| IO.userError s!"{dir}: {view.size} ids, the card says V = {v}"
  let stage := if fitted then (str? card "stage").getD "fitted" else "base"
  let tid := if fitted || str? card "stage" == some "base" then (str? card "tokenizer_id").getD ""
    else (str? card "base_tokenizer_id").getD ""
  pure { dir := dir.toString, tokenizerId := tid, stage, keys, classes, nSpecial, tokenView := view,
         selfId, cardV }

/-- The known artifact directories, tried in order when a view's manifest names a path that is gone
(`v5e_draw.view_tokenizer`'s fallback: accepted only when the card's `tokenizer_id` matches). -/
def knownDirs : List System.FilePath :=
  ["/home/maxbrain/LeanDLLM-lp2/scmd/tok/artifacts/cst2k_v6",
   "/home/maxbrain/LeanDLLM-v6/scmd/tok/artifacts/cst2k",
   "/home/maxbrain/LeanDLLM-v6/scmd/tok/artifacts/cst2k_v6",
   "/home/maxbrain/LeanDLLM-s50pkg/scmd/tok/artifacts/cst2k"]

/-- The tokenizer a view was encoded with: its manifest's `tokenizer.artifact` when that directory
exists, else the first of `knownDirs` whose card carries the manifest's `tokenizer_id`. Refuses a
mismatching `tokenizer_id` either way. -/
def forView (viewDir : System.FilePath) : IO Artifact := do
  let m ← readJson (viewDir / "manifest.json")
  let t := (m.getObjVal? "tokenizer").toOption.getD (Json.mkObj [])
  let want := (str? t "tokenizer_id").getD ""
  let base := str? t "stage" == some "base"
  let mut cands : List System.FilePath := knownDirs
  if let some a := str? t "artifact" then cands := (a : System.FilePath) :: cands
  for d in cands do
    if ← (d / "symbols.json").pathExists then
      let A ← load d base
      if A.tokenizerId == want then return A
  throw <| IO.userError s!"{viewDir}: no artifact with tokenizer_id {want.take 16} (tried {cands})"

end Artifact
end Explore.Tok
