import Explore.Tok.Unicode

/-!
# Explore.Tok.Names — Lean names as the decoder writes them

Ports of the name half of the view decoders (`~/LeanDLLM-lp2`, `v6/gen1`):

* `display` / `userParts` — `scmd/data/vendor/scmdb_reader.py:74-104` (`display_parts`, Lean's
  `Name.toString` with «» escaping; `user_parts`, Lean's `privateToUserName?`);
* `tokenBeforeDot` — `scmd/data/view/decode.py:86-122`, the class of the token a trailing `.` follows;
* `renderPointer` — `decode.py:147-152` (a field position writes the last component, anywhere else
  `_root_.` and the full name);
* `writeName` — `scmd/data/view/decode2.py:43-51` (`_name`: after a dot that follows no term, the last
  component as the source wrote it) and `:126-140` (the `bare` resolver strips `_root_.`).

A name arrives as its DISPLAY STRING (the view's `consts.jsonl` `name`, which is
`display_parts(user_parts(parts))`, `source2.Scmdb5Layer.name`); `parse` reads it back into parts:
components split at `.` outside `«…»`, an unescaped all-ASCII-digit component numeric (a string
component that is all digits is always escaped by `display`, since `0` is no identifier start).
-/

namespace Explore.Tok

/-- One name component: a string or a number (`("s", str)` / `("n", int)`). -/
inductive Part where
  | str (s : String)
  | num (n : Nat)
  deriving BEq, Repr, Inhabited

/-- `_idfirst` (`scmdb_reader.py:51-52`) is Lean's `isIdFirst`. -/
@[inline] def idFirst (c : Char) : Bool := Lean.isIdFirst c
/-- `_idrest` (`scmdb_reader.py:55-58`) is Lean's `isIdRest`. -/
@[inline] def idRest (c : Char) : Bool := Lean.isIdRest c

private def allDigits (cs : List Char) : Bool := !cs.isEmpty && cs.all Char.isDigit

/-- A display string back to parts. `«…»` is one component (its brackets dropped), every other
component runs to the next `.`. -/
def parse (s : String) : Array Part := Id.run do
  let cs := s.toList
  let mut out : Array Part := #[]
  let mut cur : Array Char := #[]
  let mut esc := false        -- inside «…»
  let mut wasEsc := false     -- the current component was escaped
  for c in cs do
    if esc then
      if c == '»' then esc := false else cur := cur.push c
    else if c == '«' && cur.isEmpty then
      esc := true; wasEsc := true
    else if c == '.' then
      out := out.push (if !wasEsc && allDigits cur.toList then .num (String.ofList cur.toList).toNat!
        else .str (String.ofList cur.toList))
      cur := #[]; wasEsc := false
    else cur := cur.push c
  out := out.push (if !wasEsc && allDigits cur.toList then .num (String.ofList cur.toList).toNat!
    else .str (String.ofList cur.toList))
  return out

/-- `display_parts` (Lean's `Name.toString`, display only). -/
def display (parts : Array Part) : String := Id.run do
  if parts.isEmpty then return "[anonymous]"
  let lastStr := parts.reverse.findSome? (fun p => match p with | .str s => some s | .num _ => none)
  let raw := (match lastStr with
      | some l => (l.contains '✝') || l == "_inaccessible" || l == "_hyg"
      | none => false) ||
    parts == #[.str "_"] ||
    (match parts[0]? with
      | some (Part.str s) => s.startsWith "#" || s.startsWith "?"
      | _ => false)
  let shown := parts.map fun p => match p with
    | .num n => toString n
    | .str s =>
      let l := s.toList
      if raw || (match l with
          | c :: rest => idFirst c && rest.all idRest
          | [] => false) || s.contains '»' then s
      else "«" ++ s ++ "»"
  return ".".intercalate shown.toList

/-- `user_parts`: a private name `_private.<module>.<n>.<name>` as its author wrote it. -/
def userParts (parts : Array Part) : Array Part :=
  if parts[0]? == some (.str "_private") then
    match parts.findIdx? (fun p => match p with | .num _ => true | _ => false) with
    | some k => parts.extract (k + 1) parts.size
    | none => parts
  else parts

/-- The last component, as `parts[-1:]`. -/
def lastPart (parts : Array Part) : Array Part :=
  if parts.isEmpty then #[] else #[parts[parts.size - 1]!]

/-- The classes `token_before_dot` returns. -/
inductive DotClass where
  | none | space | range | pipeline | identifier | numeral | closer | placeholder | postfix | other
  deriving BEq, Repr, Inhabited

/-- `FIELD_CLASSES` (`decode.py:56-57`). -/
def DotClass.isField : DotClass → Bool
  | .identifier | .numeral | .closer | .postfix | .placeholder | .pipeline => true
  | _ => false

/-- `_POSTFIX_SYMBOLS`. -/
def postfixSymbols : List Char := ['ᗮ', '✶', '†', '∞']

/-- `_is_postfix_glyph` (`decode.py:75-83`). -/
def isPostfixGlyph (c : Char) : Bool :=
  !idRest c && (postfixSymbols.contains c || Unicode.isScriptNamed c)

/-- `token_before_dot(prev)`'s class, over the text written so far (`prev`, as characters). -/
def tokenBeforeDot (prev : Array Char) : DotClass := Id.run do
  let n := prev.size
  if n == 0 || prev[n - 1]! != '.' then return .none
  let e := n - 1
  if e == 0 || Unicode.isSpace prev[e - 1]! then return .space
  let c := prev[e - 1]!
  if c == '.' then return .range
  if e ≥ 2 && prev[e - 2]! == '|' && prev[e - 1]! == '>' then return .pipeline
  if c == '»' then return .identifier
  if idRest c then
    let mut a := e - 1
    while a > 0 && idRest prev[a - 1]! do a := a - 1
    let tok := (prev.extract a e).toList
    return if tok.all (fun d => d.isDigit) then .numeral else .identifier
  if c == '‖' || c == '"' || Unicode.isClosePunct c then return .closer
  if c == '·' then return .placeholder
  if isPostfixGlyph c then return .postfix
  return .other

/-- `render_pointer(parts, prev)`. -/
def renderPointer (parts : Array Part) (prev : Array Char) : String :=
  let p := userParts parts
  if (tokenBeforeDot prev).isField then display (lastPart p) else "_root_." ++ display p

/-- How a name slot names its constant (`decode2.decode_proof`'s `how`). -/
inductive How where
  | pointer | core | self | hole
  deriving BEq, Repr, Inhabited

def How.name : How → String
  | .pointer => "pointer" | .core => "core" | .self => "self" | .hole => "hole"

/-- `_name(parts, prev)` (`decode2.py:43-51`): `render_pointer`, except that after a dot that follows
no term (class `space` or `other`) the name is its last component. -/
def nameAfter (parts : Array Part) (prev : Array Char) : String :=
  match tokenBeforeDot prev with
  | .space | .other => display (lastPart (userParts parts))
  | _ => renderPointer parts prev

/-- **The text written for a name slot** (`decode_proof`'s loop body, `decode2.py:128-136`): `⟨self⟩`
is the target's last component, anything else `nameAfter`; then `bare` (when given) strips a
`_root_.` from a name that resolves to itself in the declaration's scope. -/
def writeName (how : How) (parts : Array Part) (prev : Array Char)
    (bare : Option (String → Bool) := none) : String :=
  let rep := if how == .self then display (lastPart (userParts parts)) else nameAfter parts prev
  match bare with
  | some ok =>
    if rep.startsWith "_root_." then
      let rest := String.ofList (rep.toList.drop 7)
      if ok rest then rest else rep
    else rep
  | none => rep

end Explore.Tok
