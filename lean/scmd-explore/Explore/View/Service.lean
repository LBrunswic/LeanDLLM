import Lean.Data.Json
import Explore.View.Reader
import Explore.Tok.Decode

/-!
# Explore.View.Service — a loaded view, its tokenizer and name table, answering the view endpoints

What the HTTP layer calls for `GET /api/view/<i>`, `GET /api/view?row=<row>` and the view half of
`GET /api/const/<c>`:

* `ViewService.open dir` loads the arrays (`View.load`), the tokenizer the manifest names
  (`Artifact.forView`, `tokenizer_id` checked), `consts.jsonl` and `splits.json`;
* `exampleJson i` — `{i, row, c, name, family, module, alpha, split, target, proof, w, d1, trefs,
  spans, stmt_links, proof_links}`; `target`/`proof` are `{ids, holes, text, display_text, tokens,
  names}` (`text` the verifier's spelling, `display_text` plain names, `tokens` one entry per id
  `{pos, id, str, kind, s?, e?, hole?: {c, name, how}}`); a stream that does not decode carries
  `error` instead of texts;
* `universeJson c` — `{pos, c, name, role, role_name, family, ncomp, comp: {equations, ctors},
  length, d1, trefs, segs: [{s, e, hole_start, family, c, name, text, tokens}]}`.

Every figure is the bytes'; nothing is cached beyond the loaded files.
-/

namespace Explore.View
open Lean Explore.Tok

structure ViewService where
  /-- the dataset id the explorer uses (`v6`, `v5e`) -/
  id : String
  V : View
  A : Artifact
  T : Consts
  S : Splits

namespace ViewService

/-- Load a view directory with its tokenizer, names and splits. -/
def «open» (id : String) (dir : System.FilePath) : IO ViewService := do
  let V ← View.load dir
  let A ← Artifact.forView dir
  let T ← V.consts
  let S ← V.splits
  pure { id, V, A, T, S }

private def arrJ (xs : Array Int) : Json := Json.arr (xs.map toJson)

/-- `[{c, name}]` for a list of constants. -/
def named (svc : ViewService) (cs : Array Int) : Json :=
  Json.arr <| cs.map fun (c : Int) =>
    Json.mkObj [("c", toJson c), ("name", match svc.T.name? c.toNat with | some n => Json.str n | none => Json.null)]

/-- One stream as JSON: ids, holes, both texts and the token list; a refusal as `error`. -/
def streamJson (svc : ViewService) (ids holes : Array Int) (family : Nat) (target : Nat) : Json :=
  let base : List (String × Json) := [("ids", arrJ ids), ("holes", arrJ holes), ("family", family)]
  match svc.A.decodeStream ids holes svc.T.name? family .lean (some target),
        svc.A.decodeStream ids holes svc.T.name? family .display (some target) with
  | .ok d, .ok dd =>
    Json.mkObj (base ++ [("text", Json.str d.text), ("display_text", Json.str dd.text),
      ("tokens", Json.arr (d.tokens.map TokenInfo.toJson)),
      ("names", Json.arr (d.names.map fun (a, b, c, h) => Json.mkObj [("s", a), ("e", b), ("c", c), ("how", h.name)]))])
  | .error e, _ | _, .error e => Json.mkObj (base ++ [("error", Json.str e)])

/-- **`GET /api/view/<i>`**. -/
def exampleJson (svc : ViewService) (i : Nat) : Except String Json := do
  let some e := svc.V.exampleAt i | throw s!"no example {i} (the view has {svc.V.n})"
  let links (xs : Array Int) := Json.arr ((chunks xs 4).map arrJ)
  pure <| Json.mkObj [
    ("dataset", svc.id), ("i", e.i), ("row", e.row), ("c", e.c),
    ("name", match svc.T.name? e.c with | some n => Json.str n | none => Json.null),
    ("family", e.family), ("family_name", if e.family == 1 then "term" else "print"),
    ("module", e.moduleName), ("alpha", hex e.alpha),
    ("split", (svc.S.get? e.c).getD Json.null),
    ("target", svc.streamJson e.target e.targetHoles e.family e.c),
    ("proof", svc.streamJson e.proof e.proofHoles 0 e.c),
    ("w", svc.named e.w), ("d1", svc.named e.d1), ("trefs", svc.named e.trefs),
    ("spans", Json.arr ((chunks e.spans 2).map arrJ)),
    ("stmt_links", links e.stmtLinks), ("proof_links", links e.proofLinks),
    ("universe_pos", match svc.V.universePos e.c with | some p => toJson p | none => Json.null)]

/-- **`GET /api/view?row=<row>`**: the example of a release row. -/
def rowJson (svc : ViewService) (row : Nat) : Except String Json := do
  let some i := svc.V.indexOfRow row | throw s!"release row {row} has no example in this view"
  svc.exampleJson i

/-- The view index of a release row, if any (for `/api/row`'s `view` field). -/
def indexOfRow (svc : ViewService) (row : Nat) : Option Nat := svc.V.indexOfRow row

/-- **The universe half of `GET /api/const/<c>`** (`none` when `c` has no slot). -/
def universeJson (svc : ViewService) (c : Nat) : Option Json := do
  let u ← svc.V.universeOf c
  let segs := u.segs.map fun (s, e, h, f, k) =>
    let seg := u.view.extract s e
    let nh := (seg.filter (· == -1)).size
    let base : List (String × Json) := [("s", s), ("e", e), ("hole_start", h), ("family", f), ("c", k),
      ("name", match svc.T.name? k with | some n => Json.str n | none => Json.null)]
    match svc.A.decodeStream seg (u.viewHoles.extract h (h + nh)) svc.T.name? f .lean (some k) with
    | .ok d => Json.mkObj (base ++ [("text", Json.str d.text), ("tokens", Json.arr (d.tokens.map TokenInfo.toJson))])
    | .error err => Json.mkObj (base ++ [("error", Json.str err)])
  pure <| Json.mkObj [
    ("pos", u.pos), ("c", c), ("name", match svc.T.name? c with | some n => Json.str n | none => Json.null),
    ("role", u.role), ("role_name", roleName u.role), ("family", u.family), ("ncomp", u.ncomp),
    ("comp", Json.mkObj [("equations", u.comp % 2 == 1), ("ctors", (u.comp / 2) % 2 == 1)]),
    ("length", u.view.size), ("d1", svc.named u.d1), ("trefs", svc.named u.trefs),
    ("segs", Json.arr segs)]

/-- The constant record from `consts.jsonl`. -/
def constJson (svc : ViewService) (c : Nat) : Option Json := (svc.T.get? c).map Consts.ConstInfo.toJson

end ViewService
end Explore.View
