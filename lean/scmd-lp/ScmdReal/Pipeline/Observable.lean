import ScmdReal.Pipeline.Config
/-!
# Pipeline.Observable — the trusted parsers of the configuration channels

`read : ByteArray → Option Obs` for the three Externals of `ScmdReal.Pipeline.Config`:

* `hostObservable`: a host file's bytes, parsed by `parseToml` (below) and read as `scmd.common.paths` reads it
  (`Hosts.HostDoc.ofToml`);
* `gateObservable`: a gates file's bytes, parsed by `parseToml` and read at `[S50.thresholds]`'s thirteen
  predicted keys (`Gate.project`);
* `repoObservable`: a command's stdout, as lines (right-trimmed, empty lines dropped).

`parseToml` is a reader of the TOML subset the repository's config files use: `[table]` and `[[array]]` headers;
`key = value` with bare or quoted keys (a dotted key is kept as one string); basic, literal and multi-line basic
strings (escapes `\" \\ \n \t \r`; others kept verbatim); integers and decimals with `_` separators and an optional
exponent, read EXACTLY as rationals (so `0.99` is `99/100`, not a float); `true`/`false`; arrays of scalars and inline
tables of scalars, spanning lines, with comments and a trailing comma. Anything else in value position (a date,
`inf`, a nested array) is kept raw (`Scalar.other`), never refused, so a file with one still reads. It is total: a
fuel argument bounds every loop by the input's length, so there is no `partial`.

No `import Lean`: the parser is plain Lean over `List Char`. `smoke` (IO) reads the live files and commands and
prints, for each, the parsed value against the model's prediction: run it with

    printf 'import ScmdReal.Pipeline.Observable\n#eval ScmdReal.Pipeline.Observable.smoke\n' > /tmp/cfg.lean
    lake env lean /tmp/cfg.lean
-/

namespace ScmdReal.Pipeline.Observable

open ScmdReal.Pipeline

/-! ## Characters -/

def isWs (c : Char) : Bool := c == ' ' || c == '\t'
def isBareKey (c : Char) : Bool := c.isAlphanum || c == '_' || c == '-'

/-- Skip spaces and tabs. -/
def skipWs : List Char → List Char
  | c :: cs => if isWs c then skipWs cs else c :: cs
  | [] => []

/-- Skip to the end of the line (a comment), keeping the newline. -/
def skipLine : List Char → List Char
  | '\n' :: cs => '\n' :: cs
  | _ :: cs => skipLine cs
  | [] => []

/-- Skip whitespace, newlines and comments (fuel-bounded). -/
def skipAllF : Nat → List Char → List Char
  | 0, cs => cs
  | n + 1, c :: cs =>
    if isWs c || c == '\n' || c == '\r' then skipAllF n cs
    else if c == '#' then skipAllF n (skipLine cs)
    else c :: cs
  | _ + 1, [] => []

/-- Skip whitespace, newlines and comments: every step consumes a character, so the length bounds it. -/
def skipAll (cs : List Char) : List Char := skipAllF (cs.length + 1) cs

/-! ## Scalars -/

/-- A basic string's body up to the closing `"`, with the common escapes. -/
def basicStr : List Char → List Char → Option (String × List Char)
  | acc, '"' :: cs => some (String.ofList acc.reverse, cs)
  | acc, '\\' :: e :: cs =>
    let c := match e with | 'n' => '\n' | 't' => '\t' | 'r' => '\r' | '"' => '"' | '\\' => '\\' | x => x
    basicStr (c :: acc) cs
  | _, '\n' :: _ => none
  | acc, c :: cs => basicStr (c :: acc) cs
  | _, [] => none

/-- A literal string's body up to the closing `'`. -/
def literalStr : List Char → List Char → Option (String × List Char)
  | acc, '\'' :: cs => some (String.ofList acc.reverse, cs)
  | _, '\n' :: _ => none
  | acc, c :: cs => literalStr (c :: acc) cs
  | _, [] => none

/-- A multi-line basic string's body up to the closing `"""` (a newline right after the opening is dropped). -/
def multiStr : List Char → List Char → Option (String × List Char)
  | acc, '"' :: '"' :: '"' :: cs => some (String.ofList acc.reverse, cs)
  | acc, '\\' :: e :: cs =>
    let c := match e with | 'n' => '\n' | 't' => '\t' | 'r' => '\r' | '"' => '"' | '\\' => '\\' | x => x
    multiStr (c :: acc) cs
  | acc, c :: cs => multiStr (c :: acc) cs
  | _, [] => none

/-- Digits (and `_` separators) as a natural number and their count. -/
def digits : List Char → Nat → Nat → Nat × Nat × List Char
  | c :: cs, n, k =>
    if c.isDigit then digits cs (10 * n + (c.toNat - '0'.toNat)) (k + 1)
    else if c == '_' then digits cs n k
    else (n, k, c :: cs)
  | [], n, k => (n, k, [])

/-- A number, exactly: `[+-]? int (. frac)? ([eE] [+-]? exp)?`. `none` when no digit is read. -/
def number (cs : List Char) : Option (Rat × List Char) :=
  let (neg, cs) := match cs with
    | '-' :: r => (true, r)
    | '+' :: r => (false, r)
    | r => (false, r)
  let (i, ki, cs) := digits cs 0 0
  if ki = 0 then none else
  let (f, kf, cs) := match cs with
    | '.' :: r => digits r 0 0
    | r => (0, 0, r)
  let (e, eneg, cs) : Nat × Bool × List Char := match cs with
    | 'e' :: '-' :: r | 'E' :: '-' :: r => let (e, _, r) := digits r 0 0; (e, true, r)
    | 'e' :: '+' :: r | 'E' :: '+' :: r => let (e, _, r) := digits r 0 0; (e, false, r)
    | 'e' :: r | 'E' :: r => let (e, _, r) := digits r 0 0; (e, false, r)
    | r => (0, false, r)
  let m : Rat := (i : Rat) + (f : Rat) / ((10 ^ kf : Nat) : Rat)
  let m := if eneg then m / ((10 ^ e : Nat) : Rat) else m * ((10 ^ e : Nat) : Rat)
  some (if neg then -m else m, cs)

/-- Raw text up to a delimiter (`,`, `]`, `}`, a newline or a comment), right-trimmed. -/
def rawUntil : List Char → List Char → String × List Char
  | acc, c :: cs =>
    if c == ',' || c == ']' || c == '}' || c == '\n' || c == '#' then
      (String.ofList (acc.dropWhile isWs).reverse, c :: cs)
    else rawUntil (c :: acc) cs
  | acc, [] => (String.ofList (acc.dropWhile isWs).reverse, [])

/-- A scalar value. -/
def scalar (cs : List Char) : Option (Scalar × List Char) :=
  match cs with
  | '"' :: '"' :: '"' :: r =>
    let r := match r with | '\n' :: r' => r' | r' => r'
    (multiStr [] r).map (fun (s, r) => (.str s, r))
  | '"' :: r => (basicStr [] r).map (fun (s, r) => (.str s, r))
  | '\'' :: r => (literalStr [] r).map (fun (s, r) => (.str s, r))
  | 't' :: 'r' :: 'u' :: 'e' :: r => some (.bool true, r)
  | 'f' :: 'a' :: 'l' :: 's' :: 'e' :: r => some (.bool false, r)
  | _ =>
    match number cs with
    | some (q, r) =>
      -- a number followed by more value text (a date `2026-10-24`, a time) is not a number
      match skipWs r with
      | [] => some (.num q, r)
      | c :: _ => if c == ',' || c == ']' || c == '}' || c == '\n' || c == '#' || c == '\r' then some (.num q, r)
                  else let (s, r) := rawUntil [] cs; some (.other s, r)
    | none => let (s, r) := rawUntil [] cs; some (.other s, r)

/-! ## Keys -/

/-- A key: bare characters or a quoted string; dotted parts are joined with `.` into one key. -/
def keyPart (cs : List Char) : Option (String × List Char) :=
  match cs with
  | '"' :: r => basicStr [] r
  | '\'' :: r => literalStr [] r
  | _ =>
    let k := cs.takeWhile isBareKey
    if k.isEmpty then none else some (String.ofList k, cs.drop k.length)

def key : Nat → List Char → Option (String × List Char)
  | 0, _ => none
  | n + 1, cs => do
    let (k, r) ← keyPart (skipWs cs)
    match skipWs r with
    | '.' :: r' => let (k', r'') ← key n r'; pure (k ++ "." ++ k', r'')
    | r' => pure (k, r')

/-! ## Arrays and inline tables of scalars -/

/-- A nested `[ … ]` or `{ … }` inside an array, skipped and kept raw. -/
def skipNested : Nat → Nat → List Char → List Char → String × List Char
  | 0, _, acc, cs => (String.ofList acc.reverse, cs)
  | _, _, acc, [] => (String.ofList acc.reverse, [])
  | n + 1, depth, acc, c :: cs =>
    if c == '[' || c == '{' then skipNested n (depth + 1) (c :: acc) cs
    else if c == ']' || c == '}' then
      if depth ≤ 1 then (String.ofList (c :: acc).reverse, cs) else skipNested n (depth - 1) (c :: acc) cs
    else skipNested n depth (c :: acc) cs

def arrayItems : Nat → List Scalar → List Char → Option (List Scalar × List Char)
  | 0, _, _ => none
  | n + 1, acc, cs =>
    match skipAll cs with
    | ']' :: r => some (acc.reverse, r)
    | ',' :: r => arrayItems n acc r
    | '[' :: r | '{' :: r =>
      let opening := (skipAll cs).headD '['
      let (s, r') := skipNested (cs.length + 1) 1 [opening] r
      arrayItems n (.other s :: acc) r'
    | r => do
      let (v, r') ← scalar r
      arrayItems n (v :: acc) r'

def inlineItems : Nat → List (String × Scalar) → List Char → Option (List (String × Scalar) × List Char)
  | 0, _, _ => none
  | n + 1, acc, cs =>
    match skipAll cs with
    | '}' :: r => some (acc.reverse, r)
    | ',' :: r => inlineItems n acc r
    | r => do
      let (k, r1) ← key r.length r
      match skipWs r1 with
      | '=' :: r2 =>
        let (v, r3) ← scalar (skipWs r2)
        inlineItems n ((k, v) :: acc) r3
      | _ => none

/-- A value. -/
def value (cs : List Char) : Option (TVal × List Char) :=
  match cs with
  | '[' :: r => (arrayItems (cs.length + 1) [] r).map (fun (xs, r) => (.arr xs, r))
  | '{' :: r => (inlineItems (cs.length + 1) [] r).map (fun (kvs, r) => (.tbl kvs, r))
  | _ => (scalar cs).map (fun (v, r) => (.scalar v, r))

/-! ## The document -/

/-- A table header's name, up to `]` (or `]]`). -/
def header (cs : List Char) (double : Bool) : Option (String × List Char) := do
  let (k, r) ← key cs.length cs
  match skipWs r, double with
  | ']' :: ']' :: r', true => pure (k, r')
  | ']' :: r', false => pure (k, r')
  | _, _ => none

/-- After a value, only whitespace and a comment may remain on the line. -/
def endOfLine (cs : List Char) : Option (List Char) :=
  match skipWs cs with
  | [] => some []
  | '\n' :: r => some r
  | '\r' :: '\n' :: r => some r
  | '#' :: r => some (skipLine r)
  | _ => none

/-- The document loop. `acc` is reversed, its head the current table (with its pairs reversed). -/
def doc : Nat → TomlDoc → List Char → Option TomlDoc
  | 0, _, _ => none
  | n + 1, acc, cs =>
    match skipAll cs with
    | [] => some ((acc.map (fun (t, kvs) => (t, kvs.reverse))).reverse)
    | '[' :: '[' :: r => do
      let (t, r') ← header r true
      doc n ((t, []) :: acc) r'
    | '[' :: r => do
      let (t, r') ← header r false
      doc n ((t, []) :: acc) r'
    | r => do
      let (k, r1) ← key r.length r
      match skipWs r1 with
      | '=' :: r2 =>
        let (v, r3) ← value (skipWs r2)
        let r4 ← endOfLine r3
        let acc' := match acc with
          | (t, kvs) :: rest => (t, (k, v) :: kvs) :: rest
          | [] => [("", [(k, v)])]
        doc n acc' r4
      | _ => none

/-- **The TOML-subset reader.** `none` when the bytes are not UTF-8 or a line is not `key = value` / a header. -/
def parseToml (b : ByteArray) : Option TomlDoc := do
  let s ← String.fromUTF8? b
  let cs := s.toList
  doc (cs.length + 1) [("", [])] cs

/-- stdout as lines: right-trimmed, empty lines dropped. -/
def lines (b : ByteArray) : Option (List String) := do
  let s ← String.fromUTF8? b
  pure ((s.splitOn "\n").map (fun l => String.ofList (l.toList.reverse.dropWhile Char.isWhitespace).reverse)
    |>.filter (!·.isEmpty))

/-! ## The three observables -/

/-- **The host files' observable**: a host file's bytes, as `scmd.common.paths` reads its fields. -/
def hostObservable : Core.Observable Hosts.surface where
  id := "config-hosts-toml"
  instrument := "cat config/hosts/<host>.toml"
  channel := .exec
  read := fun b => (parseToml b).map Hosts.HostDoc.ofToml

/-- **The gate stanza's observable**: a gates file's bytes, parsed whole (a file that does not parse is not
observed), then read at the thirteen `[S50.thresholds]` keys the scorer's model uses (`Gate.project`). -/
def gateObservable : Core.Observable Gate.surface where
  id := "gates-toml"
  instrument := "cat <gates>.toml, [S50.thresholds] at Gate.keys"
  channel := .exec
  read := fun b => (parseToml b).map Gate.project

/-- **The repository's observable**: a command's stdout, as lines. -/
def repoObservable : Core.Observable Repo.surface where
  id := "git-stdout-lines"
  instrument := "git rev-parse HEAD | git status --porcelain | python -c code_sha"
  channel := .exec
  read := lines

/-! ## Checks, in the kernel -/

theorem parse_example :
    parseToml "[gpu]\nname = \"X\" # c\nvram_gb = 23.0\ntiers_allowed = [\"a\",\n  # c\n  \"b\", ]\n".toUTF8 =
      some [("", []), ("gpu", [("name", .str "X"), ("vram_gb", .num 23), ("tiers_allowed", .arr [.str "a", .str "b"])])] := by
  decide +kernel

theorem parse_inline :
    parseToml "[S50.thresholds]\nm = { \"a-b\" = \"c\", d = 0.99 }\nx = 1e-2\nholm = true\n".toUTF8 =
      some [("", []), ("S50.thresholds", [("m", .tbl [("a-b", .str "c"), ("d", .num (99 / 100))]),
        ("x", .num (1 / 100)), ("holm", .bool true)])] := by
  decide +kernel

/-! ## IO: the live reads -/

/-- Run a command and return its stdout's bytes. -/
def run (argv : List String) : IO ByteArray := do
  match argv with
  | cmd :: args =>
    let out ← IO.Process.output { cmd := cmd, args := args.toArray }
    pure out.stdout.toUTF8
  | [] => pure ByteArray.empty

/-- **The smoke**: every registered host file, the gate draft and the repository's three commands, read through the
observables and compared with the models' predictions. -/
def smoke : IO Unit := do
  for (p, want) in Hosts.files do
    let b ← IO.FS.readBinFile p
    match hostObservable.read b with
    | some o => IO.println s!"host {p}: {if o = want then "MATCHES" else s!"DIFFERS: read {repr o}"}"
    | none => IO.println s!"host {p}: UNREADABLE"
  let b ← IO.FS.readBinFile Gate.draftPath
  match gateObservable.read b with
  | some o =>
    let ok := Gate.near (Gate.predict (.read Gate.draftPath)) o
    IO.println s!"gate {Gate.draftPath} [{Gate.table}]: {if ok then "MATCHES" else "DIFFERS"}"
    for (k, v) in Gate.kvsOf Scmd.Score.s50Draft do
      IO.println s!"  {k}: read {repr (o.get Gate.table k)} predicted {repr v}"
  | none => IO.println s!"gate {Gate.draftPath}: UNREADABLE"
  for i in [Repo.Input.revParse repoRoot, .status repoRoot, .codeSha repoRoot] do
    let b ← run i.argv
    match repoObservable.read b with
    | some o =>
      let want := Repo.predict Repo.pinned i
      IO.println s!"repo {i.argv}: {if o = want then "MATCHES" else s!"DIFFERS: read {o}"}"
    | none => IO.println s!"repo {i.argv}: UNREADABLE"

end ScmdReal.Pipeline.Observable
