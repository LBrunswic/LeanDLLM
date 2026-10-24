/-!
# Explore.Index.Scan — byte-level JSON field extraction for the index builder

The release's JSONL files are 2–6.5 GB each. Parsing every line into a `Lean.Json` tree would cost the
whole tree per line just to read four scalars, so the builder scans the line's UTF-8 bytes instead:
`topFields` walks the TOP-LEVEL object once (strings and nested values are skipped structurally, so a
key name occurring inside a string value or a nested object can never be mistaken for a top-level
key), and records the byte span of each wanted key's value. `natAt`, `intAt`, `strAt` and `rawAt` then
read a span. Everything is total: a malformed line yields `none`, and the caller counts it.
-/

namespace Explore.Scan

@[inline] def at! (b : ByteArray) (i : Nat) : UInt8 := if h : i < b.size then b[i] else 0

/-- `i` advanced past ASCII whitespace. -/
partial def skipWs (b : ByteArray) (i : Nat) : Nat :=
  if i < b.size then
    let c := at! b i
    if c == 32 || c == 9 || c == 10 || c == 13 then skipWs b (i + 1) else i
  else i

/-- `b[i] = '"'`: the index just past the closing quote. -/
partial def skipString (b : ByteArray) (i : Nat) : Nat :=
  let rec go (j : Nat) : Nat :=
    if j < b.size then
      let c := at! b j
      if c == 92 then go (j + 2) else if c == 34 then j + 1 else go (j + 1)
    else b.size
  go (i + 1)

/-- The index just past the JSON value starting at `i` (no leading whitespace). -/
partial def skipValue (b : ByteArray) (i : Nat) : Nat :=
  if i ≥ b.size then b.size else
  let c := at! b i
  if c == 34 then skipString b i
  else if c == 123 || c == 91 then
    let rec go (j d : Nat) : Nat :=
      if j < b.size then
        let c := at! b j
        if c == 34 then go (skipString b j) d
        else if c == 123 || c == 91 then go (j + 1) (d + 1)
        else if c == 125 || c == 93 then (if d == 1 then j + 1 else go (j + 1) (d - 1))
        else go (j + 1) d
      else b.size
    go (i + 1) 1
  else
    let rec scal (j : Nat) : Nat :=
      if j < b.size then
        let c := at! b j
        if c == 44 || c == 125 || c == 93 || c == 32 || c == 9 || c == 10 || c == 13 then j
        else scal (j + 1)
      else b.size
    scal i

/-- Do bytes `b[s, e)` equal `k`? -/
def bytesEq (b : ByteArray) (s e : Nat) (k : ByteArray) : Bool := Id.run do
  if e - s != k.size then return false
  for h : j in [0:k.size] do
    if at! b (s + j) != k[j] then return false
  return true

/-- A value's byte span `[s, e)`. -/
abbrev Span := Nat × Nat

/-- One pass over the top-level object of `b`: for each key of `keys`, the span of its value (the
first occurrence, if a key repeats). `none` iff the line is not an object. -/
partial def topFields (b : ByteArray) (keys : Array ByteArray) : Option (Array (Option Span)) :=
  let i := skipWs b 0
  if at! b i != 123 then none else
  let rec go (j : Nat) (acc : Array (Option Span)) : Option (Array (Option Span)) :=
    let j := skipWs b j
    if j ≥ b.size then none else
    let c := at! b j
    if c == 125 then some acc
    else if c == 44 then go (j + 1) acc
    else if c != 34 then none
    else
      let ke := skipString b j            -- just past the key's closing quote
      let colon := skipWs b ke
      if at! b colon != 58 then none else
      let vs := skipWs b (colon + 1)
      let ve := skipValue b vs
      let acc := Id.run do
        let mut acc := acc
        for h : t in [0:keys.size] do
          if acc[t]!.isNone && bytesEq b (j + 1) (ke - 1) keys[t] then
            acc := acc.set! t (some (vs, ve))
        return acc
      go ve acc
  go (i + 1) (Array.replicate keys.size none)

/-- A non-negative integer literal. -/
def natAt (b : ByteArray) : Span → Option Nat
  | (s, e) => Id.run do
    if e ≤ s then return none
    let mut n := 0
    for j in [s:e] do
      let c := at! b j
      if c < 48 || c > 57 then return none
      n := n * 10 + (c - 48).toNat
    return some n

/-- An integer literal (optional leading `-`). -/
def intAt (b : ByteArray) : Span → Option Int
  | (s, e) =>
    if s < e && at! b s == 45 then (natAt b (s + 1, e)).map (fun n => -(n : Int))
    else (natAt b (s, e)).map (fun n => (n : Int))

/-- The raw bytes of a span as a `String` (the value's JSON text, e.g. a nested object). -/
def rawAt (b : ByteArray) : Span → String
  | (s, e) => String.fromUTF8! (b.extract s e)

private def hexVal (c : UInt8) : Option Nat :=
  if 48 ≤ c && c ≤ 57 then some (c - 48).toNat
  else if 97 ≤ c && c ≤ 102 then some (c - 87).toNat
  else if 65 ≤ c && c ≤ 70 then some (c - 55).toNat
  else none

private def hex4 (b : ByteArray) (i : Nat) : Option Nat := do
  let a ← hexVal (at! b i); let c ← hexVal (at! b (i+1))
  let d ← hexVal (at! b (i+2)); let e ← hexVal (at! b (i+3))
  return ((a * 16 + c) * 16 + d) * 16 + e

/-- A JSON string literal decoded (escapes, `\uXXXX` and surrogate pairs). `none` if the span is not a
string. The common case — no backslash — is one `extract`. -/
def strAt (b : ByteArray) : Span → Option String
  | (s, e) => Id.run do
    if !(e ≥ s + 2 && at! b s == 34 && at! b (e - 1) == 34) then return none
    let mut esc := false
    for j in [s+1:e-1] do
      if at! b j == 92 then
        esc := true
        break
    if !esc then return String.fromUTF8? (b.extract (s + 1) (e - 1))
    -- slow path
    let mut out : String := ""
    let mut j := s + 1
    let mut run := j
    while j < e - 1 do
      let c := at! b j
      if c == 92 then
        if run < j then
          match String.fromUTF8? (b.extract run j) with
          | some t => out := out ++ t
          | none => return none
        let d := at! b (j + 1)
        if d == 117 then
          match hex4 b (j + 2) with
          | none => return none
          | some u =>
            if 0xD800 ≤ u && u < 0xDC00 && at! b (j + 6) == 92 && at! b (j + 7) == 117 then
              match hex4 b (j + 8) with
              | some l =>
                out := out.push (Char.ofNat (0x10000 + (u - 0xD800) * 0x400 + (l - 0xDC00)))
                j := j + 12
              | none => return none
            else
              out := out.push (Char.ofNat u)
              j := j + 6
        else
          let ch : Char :=
            if d == 110 then '\n' else if d == 116 then '\t' else if d == 114 then '\r'
            else if d == 98 then '\x08' else if d == 102 then '\x0c'
            else Char.ofNat d.toNat
          out := out.push ch
          j := j + 2
        run := j
      else
        j := j + 1
    if run < e - 1 then
      match String.fromUTF8? (b.extract run (e - 1)) with
      | some t => out := out ++ t
      | none => return none
    return some out

/-- The elements' spans of a top-level JSON array value at span `(s, e)`. -/
partial def arrayElems (b : ByteArray) : Span → Option (Array Span)
  | (s, e) =>
    if !(at! b s == 91) then none else
    let rec go (j : Nat) (acc : Array Span) : Option (Array Span) :=
      let j := skipWs b j
      if j ≥ e then none else
      let c := at! b j
      if c == 93 then some acc
      else if c == 44 then go (j + 1) acc
      else
        let ve := skipValue b j
        go ve (acc.push (j, ve))
    go (s + 1) #[]

/-- The whole line `b` as one span. -/
def whole (b : ByteArray) : Span := (skipWs b 0, b.size)

/-- Keys as byte strings. -/
def keys (ks : List String) : Array ByteArray := ks.toArray.map String.toUTF8

end Explore.Scan
