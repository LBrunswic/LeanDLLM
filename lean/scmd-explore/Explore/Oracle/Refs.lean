import Lean.Data.Json
import Scmd.Verify
import Explore.Api.Json

/-! # Explore.Oracle.Refs — reading one oracle answer: references, tactics, errors, goals

An oracle answer (`rowcheck`'s result line) carries the elaborated source `src`, the candidate's proof offset
`proof_off` (UTF-8 bytes of `src`), the reference records (`["R", cmd, s, e, prov, target, binder, head,
stxKind, tactic, macro]` and `["U", cmd, s, e, constant, parentKind]`), the tactic records
(`["T", cmd, s, e, kind]`) and, in syntax mode, `errors` (`{s, line, col, cls, text}`) and `goals`
(`{k, s, e, orig, before, after}`). Everything here is in BYTE offsets of `src`; the API answers in
proof-relative CODE POINTS and lines/columns.

The occurrence classifier is a transcription of `scmd/data/view/source.py:201` (`occurrence_kind`) and the
reading of an answer of `scmd/lean/v5e_verify.py:277` (`proof_citations`), both at `v6/wp-o-s50pkg @
590cf20`: an `R`/`U` record inside `[proof_off, proof_off + |sent|)`, not an `fvar`, whose kind is DENOTING
(`term`, `field_notation`, `leading_dot`, `alias`) is a citation. The result is an `Scmd.Verify.RefAnswer`
whose references carry that kind, so `Scmd.Verify.citesOk` decides the citation check. -/

open Lean Scmd.Verify

namespace Explore.Oracle

abbrev VName := Scmd.Verify.Name

/-- A UClass for `_IDENT` over Unicode: Python's `re.UNICODE` `\w`/`\d` and `str.isdigit` APPROXIMATED by
code-point ranges (letters of Latin-1/Extended, Greek, Coptic, Cyrillic, letterlike symbols, the
mathematical alphanumerics, modifier letters and sub/superscripts). Exact on ASCII (the `ascii` field). The
parity column of `/api/verify` is where a disagreement with Python's own classes would show. -/
def uWord (c : Char) : Bool :=
  let n := c.toNat
  (0xC0 ≤ n && n ≤ 0x24F && n != 0xD7 && n != 0xF7) || (0x250 ≤ n && n ≤ 0x2FF) ||
  (0x370 ≤ n && n ≤ 0x3FF && n != 0x375 && n != 0x37E && n != 0x384 && n != 0x385 && n != 0x387) ||
  (0x400 ≤ n && n ≤ 0x52F) || (0x1D00 ≤ n && n ≤ 0x1DBF) || (0x1E00 ≤ n && n ≤ 0x1FFF) ||
  (0x2070 ≤ n && n ≤ 0x209C && n != 0x207A && n != 0x207B && n != 0x207C && n != 0x207D && n != 0x207E &&
    n != 0x208A && n != 0x208B && n != 0x208C && n != 0x208D && n != 0x208E) ||
  n == 0xB2 || n == 0xB3 || n == 0xB9 || n == 0xAA || n == 0xBA || n == 0xB5 ||
  (0x2100 ≤ n && n ≤ 0x214F && [0x2102, 0x2107, 0x210A, 0x210B, 0x210C, 0x210D, 0x210E, 0x210F, 0x2110,
    0x2111, 0x2112, 0x2113, 0x2115, 0x2119, 0x211A, 0x211B, 0x211C, 0x211D, 0x2124, 0x2126, 0x2128, 0x212A,
    0x212B, 0x212C, 0x212D, 0x212F, 0x2130, 0x2131, 0x2133, 0x2134, 0x2135, 0x2136, 0x2137, 0x2138, 0x2139,
    0x213C, 0x213D, 0x213E, 0x213F, 0x2145, 0x2146, 0x2147, 0x2148, 0x2149, 0x214E].contains n) ||
  (0x2C60 ≤ n && n ≤ 0x2C7F) || (0x1D400 ≤ n && n ≤ 0x1D7FF) || (0x4E00 ≤ n && n ≤ 0x9FFF)

def uDigit (c : Char) : Bool := c.isDigit || (0x1D7CE ≤ c.toNat && c.toNat ≤ 0x1D7FF)

def uIsDigit (c : Char) : Bool :=
  let n := c.toNat
  c.isDigit || n == 0xB2 || n == 0xB3 || n == 0xB9 || n == 0x2070 || (0x2074 ≤ n && n ≤ 0x2079) ||
    (0x2080 ≤ n && n ≤ 0x2089) || (0x1D7CE ≤ n && n ≤ 0x1D7FF)

def explorerClass : UClass where
  word c := if c.toNat < 128 then c.isAlphanum || c == '_' else uWord c || uIsDigit c
  digit c := if c.toNat < 128 then c.isDigit else uDigit c
  isdigit c := if c.toNat < 128 then c.isDigit else uIsDigit c
  ascii := by intro c h; simp [h]

/-! ## Names -/

/-- A database name `[["s","Foo"],["n",3],…]` as `Scmd.Verify.Name`. -/
def nameOfJson? (j : Json) : Option VName := do
  let xs ← j.getArr?.toOption
  xs.toList.mapM fun x => do
    let p ← x.getArr?.toOption
    if p.size < 2 then none
    let k ← p[0]!.getStr?.toOption
    if k == "n" then
      let n ← p[1]!.getNat?.toOption
      pure (NamePart.num n)
    else
      let s ← p[1]!.getStr?.toOption
      pure (NamePart.str s)

def NamePart.toJson : NamePart → Json
  | .str s => .arr #[.str "s", .str s]
  | .num n => .arr #[.str "n", Explore.Api.jnat n]

def nameToJson (n : VName) : Json := .arr (n.map NamePart.toJson).toArray

/-- A name for display: its USER parts joined by `.` (`_display`). -/
def display (n : VName) : String :=
  ".".intercalate ((userParts n).map fun (p : NamePart) => match p with | .str s => s | .num k => toString k)

/-- A dotted string as a name (numeric components read as numbers). -/
def nameOfString (s : String) : VName :=
  (s.splitOn ".").map fun p => match p.toNat? with
    | some k => if p.all Char.isDigit && !p.isEmpty then NamePart.num k else NamePart.str p
    | none => NamePart.str p

/-! ## Offsets -/

/-- The byte offset of every code point boundary of `s` (`n + 1` entries, ascending). -/
def cpBytes (s : String) : Array Nat := Id.run do
  let mut out : Array Nat := Array.mkEmpty (s.length + 1)
  let mut b := 0
  for c in s.toList do
    out := out.push b
    b := b + c.utf8Size
  out.push b

/-- The code point index of a byte offset that is a character boundary (binary search), else `none`. -/
def cpOfByte (tbl : Array Nat) (b : Nat) : Option Nat := Id.run do
  let mut lo := 0
  let mut hi := tbl.size
  while lo < hi do
    let mid := (lo + hi) / 2
    let v := tbl[mid]!
    if v == b then return some mid
    if v < b then lo := mid + 1 else hi := mid
  return none

/-- The code point index of the last boundary at or before byte `b`. -/
def cpFloor (tbl : Array Nat) (b : Nat) : Nat := Id.run do
  let mut lo := 0
  let mut hi := tbl.size
  while lo + 1 < hi do
    let mid := (lo + hi) / 2
    if tbl[mid]! ≤ b then lo := mid else hi := mid
  return lo

/-- Line (1-based) and column (0-based, code points) of code point `i` in `cs`. -/
def lineCol (cs : Array Char) (i : Nat) : Nat × Nat := Id.run do
  let mut line := 1
  let mut col := 0
  for k in [0:min i cs.size] do
    if cs[k]! == '\n' then line := line + 1; col := 0 else col := col + 1
  return (line, col)

/-- `text[a:b]` in code points. -/
def cpSlice (cs : Array Char) (a b : Nat) : String := String.ofList (cs.extract a b).toList

/-! ## `occurrence_kind` (`scmd/data/view/source.py:182-243`) -/

def fieldPiece : String := "Lean.Parser.Term.identProj"
def leadingDot : String := "Lean.Parser.Term.dotIdent"

def isConfigStructure (name : String) : Bool := ((name.splitOn ".").getLast?.getD "").endsWith "Config"

def isConfigOption (text constName before after : String) : Bool :=
  if text.isEmpty || text.contains '.' || !constName.endsWith ("." ++ text) then false
  else if !isConfigStructure (constName.dropEnd (text.length + 1)).toString then false
  else
    let bl := before.toList
    let last := bl.getLast?
    if (last == some '+' || last == some '-') &&
        (bl.length < 2 || " \n([⟨".toList.contains (bl.getD (bl.length - 2) ' ')) then true
    else before.trimAsciiEnd.toString.endsWith "(" && after.trimAsciiStart.toString.startsWith ":="

def occurrenceKind (prov : String) (binder original : Bool) (stxKind : String) (constName : Option String)
    (text before after : String) (caseLabel : Bool) : Option String :=
  if binder then none
  else if prov == "field" then some "label"
  else if prov == "option" then some "option"
  else if prov == "auxlocal" then some "auxlocal"
  else if prov != "term" && prov != "syntax" then none
  else if !original then some "notation"
  else if caseLabel then some "label"
  else if (constName.map fun n => isConfigOption text n before after) == some true then some "option"
  else if stxKind == fieldPiece then some "field_notation"
  else if stxKind == leadingDot then some "leading_dot"
  else if stxKind != "ident" then some "notation"
  else match constName with
    | none => some "term"
    | some n =>
      let t := if text.startsWith "@" then (text.drop 1).toString else text
      let t := ((t.splitOn ".{").headD t)
      if t == n || n.endsWith ("." ++ t) || t.startsWith "_root_." then some "term" else some "alias"

/-! ## Search tactics (`v5e_verify.py:156-171`) -/

def searchTacticKinds : List String :=
  ["Lean.Parser.Tactic.exact?", "Lean.Parser.Tactic.apply?", "Lean.Parser.Tactic.rewrites?",
   "Lean.Parser.Tactic.simpTrace", "Lean.Parser.Tactic.simpAllTrace", "Lean.Parser.Tactic.dsimpTrace",
   "Lean.Parser.Tactic.Conv.simpTrace", "Lean.Parser.Tactic.Conv.dsimpTrace",
   "Lean.Parser.Syntax.exact?", "Mathlib.Tactic.Hint.hintStx", "Mathlib.Tactic.Says.says",
   "Aesop.Frontend.Parser.aesopTactic?"]

def isSearchKind (k : String) : Bool :=
  searchTacticKinds.contains k || ((k.splitOn ".").getLast?.getD "").endsWith "?"

/-! ## One answer, read -/

/-- One reference of the proof, as the API shows it. -/
structure RefRow where
  s : Nat              -- proof-relative code points
  e : Nat
  name : Option VName   -- `none`: a local / fvar
  prov : String
  stxKind : String
  kind : Option String -- `occurrence_kind`
  tactic : String := ""
  text : String
  denoting : Bool
  /-- the bytes of the record, for `Scmd.Verify.OracleRef` -/
  bs : Nat
  be : Nat

structure TacRow where
  s : Nat
  e : Nat
  kind : String
  text : String

/-- What the explorer reads off one oracle answer. -/
structure Reading where
  status : String
  detail : String
  axioms : Option (List String)
  /-- `none`: the answer carries no `src`/`proof_off`/`refs`, or the proof span does not map (the citation
  check cannot be made) -/
  refAnswer : Option RefAnswer
  refs : Array RefRow := #[]
  tactics : Array TacRow := #[]
  search : Option String := none
  proofText : String := ""
  /-- byte offset of the proof in `src`, and the code point table of `src` -/
  proofOff : Nat := 0
  tbl : Array Nat := #[]
  srcChars : Array Char := #[]
  proofCp : Nat := 0

def jsonStrList? (j : Json) : Option (List String) := do
  let xs ← j.getArr?.toOption
  xs.toList.mapM (·.getStr?.toOption)

/-- Read an oracle answer for the SENT proof text `sent` (the text without the audit command). -/
def read (res : Json) (sent : String) : Reading := Id.run do
  let status := Explore.Api.strD res "status" ""
  let detail := Explore.Api.strD res "detail" ""
  let axioms := (Explore.Api.field? res "axioms").bind jsonStrList?
  let base : Reading := { status, detail, axioms, refAnswer := none }
  let some src := Explore.Api.str? res "src" | return base
  if src.isEmpty then return base
  let some pb := Explore.Api.nat? res "proof_off" | return base
  let some refsJ := Explore.Api.arr? res "refs" | return base
  let pe := pb + sent.utf8ByteSize
  let tbl := cpBytes src
  let some po := cpOfByte tbl pb | return base
  let some poe := cpOfByte tbl pe | return base
  let cs := src.toList.toArray
  let text := cs.extract po poe
  let textS := String.ofList text.toList
  -- tactics in the span
  let mut tacs : Array TacRow := #[]
  let mut search : Option String := none
  for t in Explore.Api.arrD res "tactics" do
    let some a := t.getArr?.toOption | continue
    if a.size < 5 then continue
    let some s := a[2]!.getNat?.toOption | continue
    let some e := a[3]!.getNat?.toOption | continue
    let k := (a[4]!.getStr?.toOption).getD ""
    if !(pb ≤ s && e ≤ pe) then continue
    let some cs0 := cpOfByte tbl s | continue
    let some ce0 := cpOfByte tbl e | continue
    tacs := tacs.push { s := cs0 - po, e := ce0 - po, kind := k, text := cpSlice text (cs0 - po) (ce0 - po) }
    if search.isNone && isSearchKind k then search := some k
  let alts : Array (Nat × Nat) := tacs.filterMap fun t =>
    if t.kind != "null" then none
    else
      let x := t.text.trimAscii.toString
      if x.startsWith "|" && x.endsWith "=>" then some (t.s, t.e) else none
  let mut rows : Array RefRow := #[]
  let mut oref : Array OracleRef := #[]
  for r in refsJ do
    let some a := r.getArr?.toOption | continue
    if a.isEmpty then continue
    let tag := (a[0]!.getStr?.toOption).getD ""
    let (ok, s, e, prov, tgt, binder, head, kind, tac) :=
      if tag == "U" && a.size ≥ 5 then
        (true, a[2]!.getNat?.toOption.getD 0, a[3]!.getNat?.toOption.getD 0, "syntax", a[4]!, false, "original", "ident", "")
      else if tag == "R" && a.size ≥ 9 then
        (true, a[2]!.getNat?.toOption.getD 0, a[3]!.getNat?.toOption.getD 0, (a[4]!.getStr?.toOption).getD "",
          a[5]!, (a[6]!.getBool?.toOption).getD false, (a[7]!.getStr?.toOption).getD "", (a[8]!.getStr?.toOption).getD "",
          (if a.size ≥ 10 then (a[9]!.getStr?.toOption).getD "" else ""))
      else (false, 0, 0, "", Json.null, false, "", "", "")
    if !ok then continue
    if !(pb ≤ s && e ≤ pe) then continue
    let some ca := cpOfByte tbl s | continue
    let some cb := cpOfByte tbl e | continue
    let a' := ca - po
    let b' := cb - po
    let occ := cpSlice text a' b'
    let nm := nameOfJson? tgt
    let isLocal := prov == "fvar" || nm.isNone
    let constName := nm.map display
    let k : Option String :=
      if isLocal then none
      else occurrenceKind prov binder (head == "original") kind constName occ
        (cpSlice text (a' - min a' 2) a') (cpSlice text b' (b' + 4))
        (alts.any fun (x, y) => x ≤ a' && b' ≤ y)
    let den := k.any denotingKinds.contains
    rows := rows.push { s := a', e := b', name := nm, prov, stxKind := kind, kind := k, tactic := tac, text := occ,
                        denoting := den, bs := s, be := e }
    if let some n := nm then
      if !isLocal then oref := oref.push { name := n, start := s, stop := e, kind := k }
  let _ := textS
  return { base with
    refAnswer := some { proofOff := pb, proofEnd := pe, refs := oref.toList, searchKind := search },
    refs := rows, tactics := tacs, search, proofText := textS, proofOff := pb, tbl, srcChars := cs, proofCp := po }

/-- An error or goal position (byte offset of `src`) as proof-relative `{line, col, cp, in_proof}`. -/
def Reading.pos (rd : Reading) (b : Nat) : Json :=
  if rd.tbl.isEmpty then Json.mkObj [("line", .null), ("col", .null)]
  else
    let cp := cpFloor rd.tbl b
    if cp < rd.proofCp then
      let (l, c) := lineCol rd.srcChars cp
      Json.mkObj [("line", .null), ("col", .null), ("in_proof", .bool false), ("src_line", Explore.Api.jnat l),
        ("src_col", Explore.Api.jnat c)]
    else
      let rel := cp - rd.proofCp
      let (l, c) := lineCol (rd.proofText.toList.toArray) rel
      Json.mkObj [("line", Explore.Api.jnat l), ("col", Explore.Api.jnat c), ("cp", Explore.Api.jnat rel),
        ("in_proof", .bool true)]

end Explore.Oracle
