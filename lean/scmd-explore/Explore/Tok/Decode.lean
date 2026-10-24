import Explore.Tok.Artifact
import Explore.Tok.Names

/-!
# Explore.Tok.Decode — cst2k ids back to text, standalone

A port of the decoder (`~/LeanDLLM-lp2`, `v6/gen1` @ `15d48f4`):

* `idsToSymbols` — `scmd/tok/cst/decode.py:25-104` (`ids_to_symbols`): each id's merge-view string names
  its base symbols, each `P` in it takes the NEXT id as its filler (a local's row, or a NAME SLOT: an id
  outside `V`, the unassembled hole `-1`, or `⟨self⟩`); a name slot outside any template is a name of
  its own. Specials: `stop` ends the text, `skip` is skipped, any other raises.
* `render` — `scmd/tok/cst/symbols.py:841-893` (`symbol_text`, `render_spans`): `_` a space, `g` glue,
  `l<n>` a newline and `n` spaces, `P` the next fill, any other key its text after the class
  character; the one space `implied_space` (`:238-272`) implies between an identifier-ending and an
  identifier-starting symbol is written without a symbol (`isIdFirst`/`isIdRest`/`isLetterLike` are
  Lean core's own, which `scmd/tok/cst/lex.py:53-107` transcribes).
* `decodeTermKeys` — `scmd/tok/cst/term.py:292-314` (`keys_to_term`) and `tokenizer.py:199-215`
  (`term_text`): a term-family stream's symbols joined by single spaces.
* `decodeProof` — `scmd/data/view/decode2.py:85-149` (`decode_proof`): a drawn proof's `<eos>` cut,
  `<pad>`/`<mask>` dropped, each name slot resolved to `⟨self⟩`, a core token or a pointer, written by
  `writeName` with the text before it.
* `decodeStream` — a STORED view stream (`examples/target`, `proof`, a universe segment): each `-1`
  takes the next `*_holes` constant, written by the same rule (`Mode.lean`) or as its plain display
  name (`Mode.display`).

Fills are computed LEFT TO RIGHT from the text already written, which is what `decode_proof`'s
sentinel pass computes (a sentinel is one character, the text around it is the same, and each
replacement reads only the text before it). `sentinelText` gives the sentinel text itself.
-/

namespace Explore.Tok
open Lean

/-- A decode refusal (`DecodeError`, `PointerError`, a key the alphabet does not hold). -/
abbrev DecodeM := Except String

/-- What one decode read: the symbol keys, each key's owning id position (`owners`), the template that
owns a filler's name (`groups`, as `decode_spans`), and the id position of every name slot. -/
structure Symbols where
  keys : Array String := #[]
  owners : Array Nat := #[]
  groups : Array Nat := #[]
  slots : Array Nat := #[]
  /-- the position after the last id read (`< ids.size` when `stop` cut the text) -/
  consumed : Nat := 0
  deriving Inhabited, Repr

namespace Artifact

/-- **`ids_to_symbols`**. `stop`: the special id that ends the text; `skip`: specials skipped. -/
def idsToSymbols (A : Artifact) (ids : Array Int) (stop : Option Nat := none)
    (skip : List Nat := []) : DecodeM Symbols := do
  let V := A.V
  let n := ids.size
  let isOut (x : Int) : Bool := x < 0 || x ≥ (V : Int) || x == (A.selfId : Int)
  let mut S : Symbols := {}
  let mut i := 0
  -- every id is read exactly once, so `n + 1` rounds bound the loop
  for _ in [0:n + 1] do
    if i ≥ n then break
    let x := ids[i]!
    if 0 ≤ x && x < (A.nSpecial : Int) then
      if stop == some x.toNat then break
      if skip.contains x.toNat then i := i + 1; continue
      throw s!"special id {x} at {i} inside a text"
    if isOut x then
      S := { S with keys := S.keys.push "P", slots := S.slots.push i, owners := S.owners.push i,
                    groups := S.groups.push i }
      i := i + 1; continue
    let xn := x.toNat
    if xn < A.keys.size && A.isLocal xn then
      S := { S with keys := S.keys.push A.keys[xn]!, owners := S.owners.push i, groups := S.groups.push i }
      i := i + 1; continue
    let tAt := i
    i := i + 1
    for c in A.tokenView[xn]!.toList do
      if c == nameChar then
        if i ≥ n then throw s!"template {xn} is short of a filler at the end"
        let y := ids[i]!
        if isOut y then
          S := { S with keys := S.keys.push "P", slots := S.slots.push i }
        else
          let k := if y.toNat < A.keys.size then A.keys[y.toNat]? else none
          match k with
          | some k => if k.front == 'x' then S := { S with keys := S.keys.push k }
                      else throw s!"id {y} at {i} fills a hole but is not a name"
          | none => throw s!"id {y} at {i} fills a hole but is not a name"
        S := { S with owners := S.owners.push i, groups := S.groups.push tAt }
        i := i + 1
      else
        match A.keyOfChar c with
        | some k => S := { S with keys := S.keys.push k, owners := S.owners.push tAt, groups := S.groups.push tAt }
        | none => throw s!"token {xn}'s view holds {repr c}, no base symbol"
  return { S with consumed := i }

/-- `name_slots(ids)`: every name slot's position, no special allowed. -/
def nameSlots (A : Artifact) (ids : Array Int) : DecodeM (Array Nat) :=
  (·.slots) <$> A.idsToSymbols ids

end Artifact

/-! ## Symbols to text -/

/-- `ends_like_identifier`'s syntax half (`_syntax_left`). -/
def syntaxLeft (t : List Char) : Bool :=
  match t with
  | [] => false
  | c :: rest =>
    (idFirst c && rest.all idRest) ||
    (idFirst c && t.contains '.' && t.all (fun d => idRest d || d == '.') && t.getLast? != some '.')

/-- `ends_like_identifier(key)`. -/
def endsLikeIdent (key : String) : Bool :=
  match key.toList with
  | 'P' :: _ => true
  | 'x' :: _ => true
  | 's' :: t => syntaxLeft t
  | _ => false

/-- `starts_like_identifier(key, prev)`. -/
def startsLikeIdent (key : String) (prev : String) : Bool :=
  match key.toList with
  | 'P' :: _ => true
  | 'x' :: _ => true
  | 's' :: c :: _ => idFirst c || c == '«'
  | 'n' :: t => !t.isEmpty && t.all Char.isDigit && prev.front != 'n'
  | _ => false

/-- **`implied_space(left, right)`**. -/
def impliedSpace (left right : String) : Bool := endsLikeIdent left && startsLikeIdent right left

/-- A rendered text: its characters and each key's `[start, end)` (code points). -/
structure Rendered where
  chars : Array Char
  spans : Array (Nat × Nat)
  /-- each fill's `[start, end)` -/
  fillSpans : Array (Nat × Nat)
  deriving Inhabited

def Rendered.text (r : Rendered) : String := String.ofList r.chars.toList

/-- **`render_spans(keys, fills)`**, with the `k`-th fill computed from `k` and the text written before it.
Fails when the number of `P` keys is not the number of fills `nFills` (when given). -/
def renderWith (keys : Array String) (fill : Nat → Array Char → DecodeM String)
    (nFills : Option Nat := none) : DecodeM Rendered := do
  let mut out : Array Char := #[]
  let mut spans : Array (Nat × Nat) := #[]
  let mut fspans : Array (Nat × Nat) := #[]
  let mut fi := 0
  let mut last : Option String := none
  let mut glued := false
  let mut broke := false
  for k in keys do
    let c := k.front
    let start := out.size
    if c == '_' then
      out := out.push ' '
    else if c == 'l' then
      out := out.push '\n'
      let w := (String.ofList (k.toList.drop 1)).toNat!
      for _ in [0:w] do out := out.push ' '
      broke := true
    else if c == 'g' then
      glued := true
    else
      let mut s0 := start
      if let some l := last then
        if !broke && !glued && impliedSpace l k then
          out := out.push ' '
          s0 := s0 + 1
      if c == 'P' then
        if let some m := nFills then
          if fi ≥ m then throw s!"{m} fills for more holes"
        let t ← fill fi out
        out := out ++ t.toList.toArray
        fspans := fspans.push (s0, out.size)
        fi := fi + 1
      else
        out := out ++ (k.toList.drop 1).toArray
      last := some k
      glued := false
      broke := false
      spans := spans.push (s0, out.size)
      continue
    spans := spans.push (start, out.size)
  if let some m := nFills then
    if fi != m then throw s!"{m} fills for {fi} holes"
  return { chars := out, spans, fillSpans := fspans }

/-- `render(keys, fills)` with a fixed fill list. -/
def render (keys : Array String) (fills : Array String) : DecodeM String :=
  (·.text) <$> renderWith keys (fun k _ => pure fills[k]!) (some fills.size)

/-- `decode_proof`'s k-th sentinel character. -/
def sentinel (k : Nat) : Char := Char.ofNat (puaBase + k)

namespace Artifact

/-- `tok.decode(ids, filled)` with `strip_specials` (`<eos>` stops, `<pad>` is skipped), `filled` in
order. -/
def decode (A : Artifact) (ids : Array Int) (fills : Array String) : DecodeM String := do
  let S ← A.idsToSymbols ids (some eosId) [padId]
  if fills.size != S.slots.size then throw s!"{fills.size} fills for {S.slots.size} name slots"
  render S.keys fills

/-- The sentinel text `decode_proof` decodes first: the `k`-th slot written as `chr(0xF0000 + k)`. -/
def sentinelText (A : Artifact) (ids : Array Int) (nFills : Nat) : DecodeM String :=
  A.decode ids ((List.range nFills).toArray.map (fun k => String.singleton (sentinel k)))

end Artifact

/-! ## Term-family streams -/

/-- `keys_to_term`: each hole `P`, a run of numeral characters one numeral, a term/syntax/local key its
text; anything else is no term-family symbol. -/
def keysToTerm (keys : Array String) : DecodeM (Array String) := do
  let mut out : Array String := #[]
  let mut prevNum := false
  for k in keys do
    let c := k.front
    let body := String.ofList (k.toList.drop 1)
    if k == "P" then
      out := out.push "P"; prevNum := false; continue
    if c == 'n' then
      if prevNum then out := out.set! (out.size - 1) (out[out.size - 1]! ++ body)
      else out := out.push body
      prevNum := true; continue
    prevNum := false
    if c == 't' || c == 's' || c == 'x' then out := out.push body
    else throw s!"{k.quote} is not a term-family symbol"
  return out

/-! ## The display token list -/

/-- One id of a decoded stream, for coloured display. -/
structure TokenInfo where
  /-- position in the stream -/
  pos : Nat
  id : Int
  /-- the text this id's own symbols spell, in order (a template's fillers are tokens of their own) -/
  str : String
  /-- `special` `self` `hole` `pointer` `core` `slot` (an id ≥ V), a base symbol's class, `merge`
  (a fitted token), or `template` (a fitted token holding names) -/
  kind : String
  /-- the hull `[s, e)` of this id's text in the decoded text; `none` when it wrote nothing -/
  span : Option (Nat × Nat)
  /-- for a name slot: the constant and the name written -/
  hole : Option (Nat × String) := none
  /-- for a name slot: how it was resolved -/
  how : Option How := none
  deriving Inhabited

namespace Artifact

/-- A token id's display kind. -/
def kindOf (A : Artifact) (x : Int) : String :=
  if x < 0 then "hole"
  else
    let n := x.toNat
    if n < A.nSpecial then "special"
    else if n == A.selfId then "self"
    else if n ≥ A.V then "slot"
    else if n < A.keys.size then (A.classes[n]?).getD "base"
    else if A.tokenView[n]!.contains nameChar then "template" else "merge"

/-- The per-id token list of a decode: `S` the symbols read, `R` their rendering. Positions past
`S.consumed` (after a stopping `<eos>`) and skipped ids write nothing. -/
def tokens (A : Artifact) (ids : Array Int) (S : Symbols) (R : Rendered)
    (slotInfo : Nat → Option (Nat × String × How) := fun _ => none) : Array TokenInfo := Id.run do
  let mut strs : Array (Array Char) := Array.replicate ids.size #[]
  let mut hull : Array (Option (Nat × Nat)) := Array.replicate ids.size none
  for q in [0:S.keys.size] do
    let j := S.owners[q]!
    let (a, b) := R.spans[q]!
    strs := strs.modify j (· ++ (R.chars.extract a b))
    hull := hull.modify j fun h => match h with
      | none => some (a, b)
      | some (x, y) => some (min x a, max y b)
  let slotIdx : Std.HashMap Nat Nat := S.slots.foldl (init := {}) fun m j => m.insert j m.size
  let mut out : Array TokenInfo := #[]
  for j in [0:ids.size] do
    let x := ids[j]!
    let (hole, how, kind) := match slotIdx[j]? with
      | some k => match slotInfo k with
        | some (c, nm, h) => (some (c, nm), some h, if x < 0 then "hole" else h.name)
        | none => (none, none, A.kindOf x)
      | none => (none, none, A.kindOf x)
    out := out.push { pos := j, id := x, str := String.ofList strs[j]!.toList, kind,
                      span := hull[j]!, hole, how }
  return out

end Artifact

/-! ## Stored view streams -/

/-- How a stored stream's holes are written. -/
inductive Mode where
  /-- the verifier's rule (`writeName`, no `bare`): Lean text that resolves from anywhere -/
  | lean
  /-- each hole its constant's plain display name (`display(user_parts(parts))`) -/
  | display
  deriving BEq, Repr, Inhabited

/-- A decoded stream. -/
structure Decoded where
  text : String
  tokens : Array TokenInfo
  /-- each written name: `(start, end, const, how)` -/
  names : Array (Nat × Nat × Nat × How)
  deriving Inhabited

namespace Artifact

/-- **A stored view stream to text**: `ids` with `-1` at each hole, `holes` their constants in order,
`nameOf c` a constant's display name, `target` the stream's own constant (for a `⟨self⟩`). A print
stream (`family = 0`) renders (`decode` with `strip_specials`); a term stream (`family = 1`) is
`term_text` (its symbols joined by spaces). A hole without a constant, a constant without a name, an
id ≥ V in a stored stream, or a decode refusal is an error. -/
def decodeStream (A : Artifact) (ids : Array Int) (holes : Array Int) (nameOf : Nat → Option String)
    (family : Nat := 0) (mode : Mode := .lean) (target : Option Nat := none) : DecodeM Decoded := do
  let S0 ← A.idsToSymbols ids
  -- each name slot's constant: a `-1` takes the next hole, `⟨self⟩` is the target
  let mut consts : Array (Nat × How) := #[]
  let mut h := 0
  for j in S0.slots do
    let x := ids[j]!
    if x == -1 then
      let some c := holes[h]? | throw s!"hole {h} at {j}: the stream has {holes.size} hole constants"
      if c < 0 then throw s!"hole constant {c} at {j}"
      consts := consts.push (c.toNat, .hole); h := h + 1
    else if x == (A.selfId : Int) then
      let some t := target | throw s!"⟨self⟩ at {j} and no target"
      consts := consts.push (t, .self)
    else throw s!"id {x} at {j} in a stored stream: not a token, a hole or ⟨self⟩"
  if h != holes.size then throw s!"{holes.size} hole constants for {h} holes"
  let partsOf (c : Nat) : DecodeM (Array Part) := match nameOf c with
    | some s => pure (parse s)
    | none => throw s!"constant {c} has no name"
  let mut nameAt : Array String := #[]
  if family == 1 then
    for (c, _) in consts do nameAt := nameAt.push (display (userParts (← partsOf c)))
    let terms ← keysToTerm S0.keys
    let mut k := 0
    let mut pieces : Array String := #[]
    for t in terms do
      if t == "P" then pieces := pieces.push nameAt[k]!; k := k + 1
      else pieces := pieces.push t
    -- a term stream's per-id text: each id's own symbols (no layout), spans over the joined text
    let text := " ".intercalate pieces.toList
    let toks := (List.range ids.size).toArray.map fun j =>
      let x := ids[j]!
      let own := (List.range S0.keys.size).filter (fun q => S0.owners[q]! == j)
      let s := " ".intercalate (own.map fun q =>
        let key := S0.keys[q]!
        if key == "P" then
          match S0.slots.findIdx? (· == j) with
          | some k => nameAt[k]!
          | none => "P"
        else String.ofList (key.toList.drop 1))
      let si := S0.slots.findIdx? (· == j)
      { pos := j, id := x, str := s, kind := if si.isSome then (if x < 0 then "hole" else "self") else A.kindOf x,
        span := none, hole := si.map (fun k => (consts[k]!.1, nameAt[k]!)),
        how := si.map (fun k => consts[k]!.2) : TokenInfo }
    return { text, tokens := toks, names := #[] }
  -- a print stream: `decode` (`<eos>` stops, `<pad>` skipped), fills from the text before each slot
  let S ← A.idsToSymbols ids (some eosId) [padId]
  if S.slots.size != consts.size then throw s!"{consts.size} fills for {S.slots.size} name slots"
  let mut parts : Array (Array Part) := #[]
  for (c, _) in consts do parts := parts.push (← partsOf c)
  let R ← renderWith S.keys (fun k prev =>
      let (_, how) := consts[k]!
      pure <| match mode with
        | .display => if how == .self then display (lastPart (userParts parts[k]!))
                      else display (userParts parts[k]!)
        | .lean => writeName (if how == .self then .self else .pointer) parts[k]! prev)
    (some consts.size)
  let names := (List.range consts.size).toArray.map fun k =>
    let (a, b) := R.fillSpans[k]!
    (a, b, consts[k]!.1, consts[k]!.2)
  let toks := A.tokens ids S R fun k =>
    let (a, b) := R.fillSpans[k]!
    some (consts[k]!.1, String.ofList (R.chars.extract a b).toList, consts[k]!.2)
  return { text := R.text, tokens := toks, names }

/-! ## Drawn proofs -/

/-- `decode_proof`'s context: `slots[j]` is pointer `vOut + j`'s constant, `core[j]` core token
`V + j`'s (or none), `target` the row's constant. -/
structure ProofEnv where
  vOut : Nat
  slots : Array Nat
  core : Array (Option Nat)
  target : Nat
  deriving Inhabited

/-- `named(x)`: a name slot's constant and how. -/
def named (A : Artifact) (E : ProofEnv) (x : Int) : DecodeM (Nat × How) := do
  if x == (A.selfId : Int) then return (E.target, .self)
  if x ≥ (A.V : Int) && x < (E.vOut : Int) then
    match E.core[x.toNat - A.V]? with
    | some (some c) => return (c, .core)
    | _ => throw s!"core token {x} names a constant this view does not have"
  if x ≥ (E.vOut : Int) && x < ((E.vOut + E.slots.size : Nat) : Int) then
    return (E.slots[x.toNat - E.vOut]!, .pointer)
  throw s!"id {x} in a proof: not a token, core token or pointer to one of {E.slots.size} slots"

/-- **`decode_proof(ids)`**: a drawn proof to text. `nameOf` gives a constant's display name; `bare`
the declaration-scope resolver (omitted: every non-field name keeps its `_root_.`). Returns the decode
of the cut sequence; its token positions index the cut-and-dropped sequence (`seq`). -/
def decodeProof (A : Artifact) (E : ProofEnv) (ids : Array Int) (nameOf : Nat → Option String)
    (bare : Option (Nat → How → Array Char → String → Bool) := none) : DecodeM (Array Int × Decoded) := do
  let cut := match ids.findIdx? (· == (eosId : Int)) with
    | some k => ids.extract 0 k
    | none => ids
  let seq := cut.filter (fun x => x != (padId : Int) && x != (maskId : Int))
  let S0 ← A.idsToSymbols seq
  let mut consts : Array (Nat × How) := #[]
  for j in S0.slots do consts := consts.push (← A.named E seq[j]!)
  let mut parts : Array (Array Part) := #[]
  for (c, _) in consts do
    match nameOf c with
    | some s => parts := parts.push (parse s)
    | none => throw s!"constant {c} has no name"
  let S ← A.idsToSymbols seq (some eosId) [padId]
  if S.slots.size != consts.size then throw s!"{consts.size} fills for {S.slots.size} name slots"
  let R ← renderWith S.keys (fun k prev =>
      let (c, how) := consts[k]!
      pure <| writeName how parts[k]! prev (bare.map fun f => f c how prev))
    (some consts.size)
  let names := (List.range consts.size).toArray.map fun k =>
    let (a, b) := R.fillSpans[k]!
    (a, b, consts[k]!.1, consts[k]!.2)
  let toks := A.tokens seq S R fun k =>
    let (a, b) := R.fillSpans[k]!
    some (consts[k]!.1, String.ofList (R.chars.extract a b).toList, consts[k]!.2)
  return (seq, { text := R.text, tokens := toks, names })

end Artifact

/-! ## JSON -/

def TokenInfo.toJson (t : TokenInfo) : Json :=
  let base : List (String × Json) := [("pos", t.pos), ("id", t.id), ("str", t.str), ("kind", t.kind)]
  let sp : List (String × Json) := match t.span with
    | some (a, b) => [("s", a), ("e", b)]
    | none => []
  let h : List (String × Json) := match t.hole with
    | some (c, nm) => [("hole", Json.mkObj [("c", c), ("name", nm),
        ("how", (t.how.map How.name).getD "hole")])]
    | none => []
  Json.mkObj (base ++ sp ++ h)

/-- `{text, tokens, names}`. -/
def Decoded.toJson (d : Decoded) : Json :=
  Json.mkObj [("text", d.text), ("tokens", Json.arr (d.tokens.map TokenInfo.toJson)),
    ("names", Json.arr (d.names.map fun (a, b, c, h) =>
      Json.mkObj [("s", a), ("e", b), ("c", c), ("how", h.name)]))]

end Explore.Tok
