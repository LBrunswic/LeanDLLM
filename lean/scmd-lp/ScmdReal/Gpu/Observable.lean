import ScmdReal.Gpu.Discrete

/-!
# Gpu.Observable — the trusted parser between the GPU's bytes and `Gpu.Obs`

The one piece of code between what the torch processes write and a Lean value (`Core.Observable.read`). What comes
back from a launch is a set of FILES the Python already writes — no dumper, no custom envelope:

| member | written by | parsed into |
|---|---|---|
| `exit` | the exec channel (the process's exit status, decimal) | the exit code |
| `metrics.jsonl` | the lines the launch appended to `runs/<id>/metrics.jsonl` (`metrics.py:1133, 1180`) | `StepRow`, `EvalRow`, skipped steps |
| `ckpt/<stem>.meta.json` | `Trainer.save` (`ckpt.py:311-363`) | step, epoch, lr, data position, RNG, `ema_n_updates` |
| `ckpt/<stem>.pt` | `torch.save` of `dict[str, Tensor]` (`ckpt.py:1-60`): a ZIP of a pickle and raw storages | θ, m, v, EMA |
| `draws.jsonl` | `v5e-draw` (`v5e_draw.py:624-650`) | `DrawRecord`, or `ControlRecord` for a text control |
| `manifest.json` | `v5e-draw` (`v5e_cli.py:609-614`; read only for its `gold` key) | a control job iff `gold` is a non-empty string |

The members arrive as one **POSIX ustar archive** (`tar -cf - exit metrics.jsonl ckpt/… draws.jsonl`, a standard
tool): the bytes `read` receives. Layers, each total and each refusing what it does not understand:

1. **IEEE-754 binary decode, exact** (`decodeBits`): the bit pattern's value as a RATIONAL, no rounding; `f32` is
   torch's fp32 (`model/*`, `opt/*`), `f64` the fp64 EMA shadow (`ema.py:83`). Little-endian.
2. **ustar** (`tarMembers`): 512-byte headers, octal sizes, GNU `L` long names.
3. **ZIP, stored** (`zip`): the end-of-central-directory record (ZIP64 when its 32-bit fields are saturated),
   central-directory sizes (torch's local headers carry a data descriptor, sizes 0), compression method 0 only.
4. **pickle, the subset `torch.save` emits for a state dict** (`pick`): protocol-2 opcodes, `GLOBAL`, `BINPERSID`,
   `REDUCE` of `torch._utils._rebuild_tensor_v2` and `collections.OrderedDict` only; anything else refuses. A
   tensor is read from its storage entry `<archive>/data/<key>` at its offset, contiguous only.
5. **JSON** (`jValue`): RFC 8259; numbers as the EXACT rational of their decimal (the double Python wrote is the one
   nearest it: an fp detail the ε = 0 link neglects); `NaN`/`Infinity` refuse.

A checkpoint's tensors are flattened through a `Layout` (the parameters in `named_parameters()` order, each with its
element count and its optimiser index `opt/<i>`), then re-indexed by `enum : ι ≃ Fin N`. `readRaw` is computable
(rationals); `readWith` casts to `ℝ` and is noncomputable, as `Gpu.Obs` is. No Lean-metaprogramming import is used.

Sources: IEEE 754-2019 §3.4; POSIX.1-2017 `pax` (ustar interchange format); PKWARE APPNOTE 6.3.9 §4.3; CPython
`Lib/pickletools.py` (opcode table); RFC 8259; `scmd/train/ckpt.py:139-363`, `scmd/train/metrics.py:1133, 1180-1183`,
`scmd/eval/v5e_draw.py:272-286`. Checked against a real checkpoint's container
(`micro-v5e-emit-eos-…/ckpt/step_00000500.pt`: `archive/data.pkl`, 471 stored entries, ZIP64 EOCD present, local
sizes 0) and against small `torch.save` files and a real `draws.jsonl` (`ScmdReal/Gpu/Smoke.lean`, run by hand).
-/

namespace ScmdReal.Gpu.Observable

open ScmdReal.Gpu (DataPos DrawRecord ControlRecord)

/-! ## 1. IEEE-754 -/

/-- What an IEEE binary pattern denotes. -/
inductive Float754
  | finite (q : ℚ)
  | inf (neg : Bool)
  | nan
  deriving DecidableEq, Repr

/-- `2^k` as a rational for an integer `k`. -/
def pow2 (k : Int) : ℚ :=
  if 0 ≤ k then ((2 ^ k.toNat : Nat) : ℚ) else 1 / ((2 ^ (-k).toNat : Nat) : ℚ)

/-- Decode the low `1 + e + m` bits of `x`: sign bit, `e` exponent bits, `m` fraction bits (IEEE 754 §3.4). -/
def decodeBits (e m x : Nat) : Float754 :=
  let frac := x % 2 ^ m
  let ex := (x / 2 ^ m) % 2 ^ e
  let neg := (x / 2 ^ (m + e)) % 2 = 1
  let bias : Int := 2 ^ (e - 1) - 1
  if ex = 2 ^ e - 1 then (if frac = 0 then .inf neg else .nan)
  else
    let sig : Nat := if ex = 0 then frac else 2 ^ m + frac
    let k : Int := (if ex = 0 then (1 : Int) else (ex : Int)) - bias - (m : Int)
    let mag : ℚ := (sig : ℚ) * pow2 k
    .finite (if neg then -mag else mag)

/-- A finite value, or nothing. -/
def Float754.finite? : Float754 → Option ℚ
  | .finite q => some q
  | _ => none

/-- binary32. -/
def decodeF32 (x : Nat) : Float754 := decodeBits 8 23 x
/-- binary64. -/
def decodeF64 (x : Nat) : Float754 := decodeBits 11 52 x

/-- An fp32 pattern's value; `±inf` and NaN are refused. -/
def decodeF32? (x : Nat) : Option ℚ := (decodeF32 x).finite?
/-- An fp64 pattern's value; `±inf` and NaN are refused. -/
def decodeF64? (x : Nat) : Option ℚ := (decodeF64 x).finite?

theorem f32_one : decodeF32 0x3f800000 = .finite 1 := by decide +kernel
theorem f32_neg_two : decodeF32 0xc0000000 = .finite (-2) := by decide +kernel
theorem f32_half : decodeF32 0x3f000000 = .finite (1 / 2) := by decide +kernel
theorem f32_neg_zero : decodeF32 0x80000000 = .finite 0 := by decide +kernel
theorem f32_min_subnormal : decodeF32 0x00000001 = .finite (1 / 2 ^ 149) := by decide +kernel
theorem f32_max_finite : decodeF32 0x7f7fffff = .finite ((2 ^ 24 - 1) * 2 ^ 104) := by decide +kernel
theorem f32_inf : decodeF32 0x7f800000 = .inf false := by decide +kernel
theorem f32_neg_inf : decodeF32 0xff800000 = .inf true := by decide +kernel
theorem f32_nan : decodeF32 0x7fc00000 = .nan := by decide +kernel
theorem f32_inf_refused : decodeF32? 0x7f800000 = none := by decide +kernel
theorem f64_one : decodeF64 0x3ff0000000000000 = .finite 1 := by decide +kernel
/-- `0.1` as fp64 is exactly `3602879701896397 / 2⁵⁵`. -/
theorem f64_tenth : decodeF64 0x3fb999999999999a = .finite (3602879701896397 / 36028797018963968) := by decide +kernel
theorem f64_min_subnormal : decodeF64 1 = .finite (1 / 2 ^ 1074) := by decide +kernel

/-! ## 2. Bytes -/

/-- `n` bytes from `off`, little-endian. -/
def leNat (b : ByteArray) (off : Nat) : Nat → Option Nat
  | 0 => some 0
  | n + 1 => do
    let lo ← b[off]?
    let hi ← leNat b (off + 1) n
    pure (lo.toNat + 256 * hi)

/-- The bytes `[o, o + n)` as a list (`none` past the end). -/
def bytesAt (b : ByteArray) (o : Nat) : Nat → Option (List UInt8)
  | 0 => some []
  | n + 1 => do
    let x ← b[o]?
    let xs ← bytesAt b (o + 1) n
    pure (x :: xs)

/-- A string's characters as bytes (ASCII names), for comparisons the kernel can evaluate. -/
def ascii (s : String) : List UInt8 := s.toList.map (fun c => c.toNat.toUInt8)

/-- Bytes as a `String`, when they are UTF-8. -/
def utf8 (xs : List UInt8) : Option String := String.fromUTF8? (ByteArray.mk xs.toArray)

/-- A byte slice of the input: `[off, off + len)`. -/
structure Slice where
  off : Nat
  len : Nat
  deriving Repr, DecidableEq

/-! ## 3. ustar -/

/-- The bytes of a NUL-terminated header field `[o, o + n)`. -/
def cstr (b : ByteArray) (o n : Nat) : Option (List UInt8) :=
  (bytesAt b o n).map (fun xs => xs.takeWhile (· ≠ 0))

/-- An octal header field (leading spaces skipped; a space or NUL ends it). -/
def octal (xs : List UInt8) : Option Nat :=
  let ds := (xs.dropWhile (· = 32)).takeWhile (fun c => c ≠ 0 ∧ c ≠ 32)
  ds.foldl (fun acc c => acc.bind fun a => if 48 ≤ c ∧ c ≤ 55 then some (8 * a + (c.toNat - 48)) else none) (some 0)

/-- The regular members of a ustar archive from offset `o`: name (`prefix/name`) and the slice of its data.
Directories and other types are skipped; a GNU `L` header gives the next member's name; an empty name (the zero
end blocks) or the end of the input stops it. `fuel` bounds the headers. -/
def tarMembers (b : ByteArray) : Nat → Nat → Option (List UInt8) → Option (List (List UInt8 × Slice))
  | 0, _, _ => some []
  | fuel + 1, o, long => do
    if b.size < o + 512 then return []
    let name ← cstr b o 100
    if name.isEmpty then return []
    let size ← (cstr b (o + 124) 12).bind octal
    let flag ← b[o + 156]?
    let pre ← cstr b (o + 345) 155
    let full := match long with
      | some n => n
      | none => if pre.isEmpty then name else pre ++ [47] ++ name
    let next := o + 512 + (size + 511) / 512 * 512
    if b.size < o + 512 + size then none
    if flag = 76 then
      let ln ← bytesAt b (o + 512) size
      tarMembers b fuel next (some (ln.takeWhile (· ≠ 0)))
    else if flag = 48 ∨ flag = 0 then
      let rest ← tarMembers b fuel next none
      pure ((full, ⟨o + 512, size⟩) :: rest)
    else tarMembers b fuel next none

/-- A member by name. -/
def member (ms : List (List UInt8 × Slice)) (name : String) : Option Slice :=
  (ms.find? (·.1 == ascii name)).map (·.2)

/-! ## 4. ZIP (stored) -/

/-- The end-of-central-directory record (the last 22 bytes: torch writes no archive comment) and through it — or
through the ZIP64 locator when the 32-bit fields are saturated — the central directory's entry count and offset,
relative to the ZIP's start. -/
def zipDir (b : ByteArray) (z : Slice) : Option (Nat × Nat) := do
  if z.len < 22 then none
  let eo := z.off + z.len - 22
  let sig ← leNat b eo 4
  if sig ≠ 0x06054b50 then none
  let n ← leNat b (eo + 10) 2
  let cdo ← leNat b (eo + 16) 4
  if cdo = 0xffffffff ∨ n = 0xffff then
    let lo := eo - 20
    let lsig ← leNat b lo 4
    if lsig ≠ 0x07064b50 then none
    let z64 ← leNat b (lo + 8) 8
    let zsig ← leNat b (z.off + z64) 4
    if zsig ≠ 0x06064b50 then none
    let n64 ← leNat b (z.off + z64 + 32) 8
    let cd64 ← leNat b (z.off + z64 + 48) 8
    pure (n64, cd64)
  else pure (n, cdo)

/-- The central directory's `n` entries from `p`: each name and its data slice (method 0 only; sizes from the
directory). An entry needing ZIP64's extra field (a size or offset of `0xffffffff`) is refused. -/
def zipEntries (b : ByteArray) (z : Slice) : Nat → Nat → Option (List (List UInt8 × Slice))
  | 0, _ => some []
  | n + 1, p => do
    let sig ← leNat b (z.off + p) 4
    if sig ≠ 0x02014b50 then none
    let meth ← leNat b (z.off + p + 10) 2
    if meth ≠ 0 then none
    let csize ← leNat b (z.off + p + 20) 4
    let nl ← leNat b (z.off + p + 28) 2
    let el ← leNat b (z.off + p + 30) 2
    let cl ← leNat b (z.off + p + 32) 2
    let lho ← leNat b (z.off + p + 42) 4
    if csize = 0xffffffff ∨ lho = 0xffffffff then none
    let name ← bytesAt b (z.off + p + 46) nl
    let lsig ← leNat b (z.off + lho) 4
    if lsig ≠ 0x04034b50 then none
    let lnl ← leNat b (z.off + lho + 26) 2
    let lel ← leNat b (z.off + lho + 28) 2
    let rest ← zipEntries b z n (p + 46 + nl + el + cl)
    pure ((name, ⟨z.off + lho + 30 + lnl + lel, csize⟩) :: rest)

/-- A ZIP's entries. -/
def zip (b : ByteArray) (z : Slice) : Option (List (List UInt8 × Slice)) := do
  let (n, cd) ← zipDir b z
  zipEntries b z n cd

/-! ## 5. pickle: the state-dict subset -/

/-- A tensor as `_rebuild_tensor_v2` names it: its storage key and class, element offset, size and stride. -/
structure TensorRef where
  key : List UInt8
  cls : List UInt8
  offset : Nat
  size : List Nat
  stride : List Nat
  deriving Repr, DecidableEq

/-- The values the subset builds. -/
inductive PV
  | none | bool (b : Bool) | int (i : Int) | str (s : List UInt8) | global (m n : List UInt8)
  | tuple (xs : List PV) | dict (kvs : List (PV × PV)) | pid (x : PV) | tensor (t : TensorRef) | mark

/-- Pop to the topmost mark: the values above it (bottom first) and the stack below it. -/
def popMark : List PV → Option (List PV × List PV)
  | [] => none
  | .mark :: s => some ([], s)
  | v :: s => (popMark s).map fun (xs, s) => (xs ++ [v], s)

def PV.asNat : PV → Option Nat
  | .int i => if 0 ≤ i then some i.toNat else Option.none
  | _ => Option.none

def PV.asNats : PV → Option (List Nat)
  | .tuple xs => xs.mapM PV.asNat
  | _ => Option.none

/-- `REDUCE`: only `_rebuild_tensor_v2(storage, offset, size, stride, …)` and `OrderedDict()`. -/
def reduce (f args : PV) : Option PV :=
  match f, args with
  | .global m n, .tuple (.pid (.tuple [.str tag, .global sm cls, .str key, .str _, .int _]) :: off :: sz :: st :: _) =>
    if m = ascii "torch._utils" ∧ n = ascii "_rebuild_tensor_v2" ∧ tag = ascii "storage" ∧ sm = ascii "torch" then do
      let o ← off.asNat
      let s ← sz.asNats
      let t ← st.asNats
      pure (.tensor ⟨key, cls, o, s, t⟩)
    else none
  | .global m n, .tuple [] => if m = ascii "collections" ∧ n = ascii "OrderedDict" then some (.dict []) else none
  | _, _ => none

/-- A signed little-endian integer of `n` bytes. -/
def leInt (b : ByteArray) (o n : Nat) : Option Int :=
  (leNat b o n).map fun x => if 0 < n ∧ 2 ^ (8 * n - 1) ≤ x then (x : Int) - 2 ^ (8 * n) else x

/-- A `\n`-terminated line from `o` (for `GLOBAL`). -/
def lineAt (b : ByteArray) : Nat → Nat → Option (List UInt8 × Nat)
  | 0, _ => none
  | fuel + 1, o => do
    let c ← b[o]?
    if c = 10 then pure ([], o + 1) else
    let (xs, o') ← lineAt b fuel (o + 1)
    pure (c :: xs, o')

/-- Pair up `SETITEMS`' flat key, value list. -/
def pairs : List PV → Option (List (PV × PV))
  | [] => some []
  | k :: v :: r => (pairs r).map ((k, v) :: ·)
  | [_] => none

/-- A memo lookup. -/
def memoGet (mm : List (Nat × PV)) (k : Nat) : Option PV := (mm.find? (·.1 == k)).map (·.2)

/-- **The pickle machine**, from `o` with stack `st` and memo `mm`, until `STOP` (whose top it returns). Every opcode
consumes at least one byte, so `fuel = size` suffices. src: CPython `Lib/pickletools.py` (protocol ≤ 2, plus
protocol 4's `FRAME`, `MEMOIZE`, `SHORT_BINUNICODE`) -/
def pick (b : ByteArray) : Nat → Nat → List PV → List (Nat × PV) → Option PV
  | 0, _, _, _ => none
  | fuel + 1, o, st, mm => do
    let op ← b[o]?
    let o := o + 1
    match op.toNat with
    | 0x80 => pick b fuel (o + 1) st mm
    | 0x95 => pick b fuel (o + 8) st mm
    | 0x2e => st.head?
    | 0x7d => pick b fuel o (.dict [] :: st) mm
    | 0x29 => pick b fuel o (.tuple [] :: st) mm
    | 0x28 => pick b fuel o (.mark :: st) mm
    | 0x4e => pick b fuel o (.none :: st) mm
    | 0x88 => pick b fuel o (.bool true :: st) mm
    | 0x89 => pick b fuel o (.bool false :: st) mm
    | 0x4b => do let x ← leNat b o 1; pick b fuel (o + 1) (.int x :: st) mm
    | 0x4d => do let x ← leNat b o 2; pick b fuel (o + 2) (.int x :: st) mm
    | 0x4a => do let x ← leInt b o 4; pick b fuel (o + 4) (.int x :: st) mm
    | 0x8a => do
      let n ← leNat b o 1
      let x ← leInt b (o + 1) n
      pick b fuel (o + 1 + n) (.int x :: st) mm
    | 0x58 => do
      let n ← leNat b o 4
      let s ← bytesAt b (o + 4) n
      pick b fuel (o + 4 + n) (.str s :: st) mm
    | 0x8c => do
      let n ← leNat b o 1
      let s ← bytesAt b (o + 1) n
      pick b fuel (o + 1 + n) (.str s :: st) mm
    | 0x63 => do
      let (m, o) ← lineAt b fuel o
      let (n, o) ← lineAt b fuel o
      pick b fuel o (.global m n :: st) mm
    | 0x71 => do let k ← leNat b o 1; let v ← st.head?; pick b fuel (o + 1) st ((k, v) :: mm)
    | 0x72 => do let k ← leNat b o 4; let v ← st.head?; pick b fuel (o + 4) st ((k, v) :: mm)
    | 0x94 => do let v ← st.head?; pick b fuel o st ((mm.length, v) :: mm)
    | 0x68 => do let k ← leNat b o 1; let v ← memoGet mm k; pick b fuel (o + 1) (v :: st) mm
    | 0x6a => do let k ← leNat b o 4; let v ← memoGet mm k; pick b fuel (o + 4) (v :: st) mm
    | 0x74 => do let (xs, s) ← popMark st; pick b fuel o (.tuple xs :: s) mm
    | 0x85 => match st with
      | a :: s => pick b fuel o (.tuple [a] :: s) mm
      | _ => none
    | 0x86 => match st with
      | y :: x :: s => pick b fuel o (.tuple [x, y] :: s) mm
      | _ => none
    | 0x87 => match st with
      | z :: y :: x :: s => pick b fuel o (.tuple [x, y, z] :: s) mm
      | _ => none
    | 0x51 => match st with
      | x :: s => pick b fuel o (.pid x :: s) mm
      | _ => none
    | 0x52 => match st with
      | a :: f :: s => do let v ← reduce f a; pick b fuel o (v :: s) mm
      | _ => none
    | 0x73 => match st with
      | v :: k :: .dict kvs :: s => pick b fuel o (.dict (kvs ++ [(k, v)]) :: s) mm
      | _ => none
    | 0x75 => do
      let (xs, s) ← popMark st
      let ps ← pairs xs
      match s with
      | .dict kvs :: s => pick b fuel o (.dict (kvs ++ ps) :: s) mm
      | _ => none
    | _ => none

/-- `data.pkl` as a state dict: every key a string, every value a tensor. -/
def stateDict (b : ByteArray) (p : Slice) : Option (List (List UInt8 × TensorRef)) := do
  let v ← pick b p.len p.off [] []
  match v with
  | .dict kvs => kvs.mapM fun
      | (.str k, .tensor t) => some (k, t)
      | _ => none
  | _ => none

/-- Row-major strides of a size. -/
def contiguous : List Nat → List Nat
  | [] => []
  | _ :: s => (s.foldl (· * ·) 1) :: contiguous s

/-- A tensor's elements as rationals: `FloatStorage` (fp32) or `DoubleStorage` (fp64), contiguous only. -/
def tensorValues (b : ByteArray) (ents : List (List UInt8 × Slice)) (pre : List UInt8) (t : TensorRef) :
    Option (List ℚ) := do
  if t.stride ≠ contiguous t.size then none
  let numel := t.size.foldl (· * ·) 1
  let s ← (ents.find? (·.1 == pre ++ ascii "data/" ++ t.key)).map (·.2)
  let w ← if t.cls = ascii "FloatStorage" then some 4 else if t.cls = ascii "DoubleStorage" then some 8 else none
  if s.len < (t.offset + numel) * w then none
  (List.range numel).mapM fun i => do
    let x ← leNat b (s.off + (t.offset + i) * w) w
    if w = 4 then decodeF32? x else decodeF64? x

/-- A parameter as a checkpoint names it: its `named_parameters()` name, its element count, its optimiser index
(the position in AdamW's parameter list: the decay group then the no-decay group, `loop.py:362-387`). -/
structure ParamSpec where
  name : String
  numel : Nat
  optIndex : Nat
  deriving Repr, DecidableEq

/-- The parameter layout, in `named_parameters()` order. -/
abbrev Layout := List ParamSpec

/-- The four flat vectors of a `.pt`: `model/<name>`, `opt/<i>/exp_avg`, `opt/<i>/exp_avg_sq`, `ema/<name>`, each
concatenated in layout order. src: scmd/train/ckpt.py:93-105 (`_MODEL`, `_EMA`, `_OPT`) -/
def ptVectors (b : ByteArray) (z : Slice) (layout : Layout) : Option (List ℚ × List ℚ × List ℚ × List ℚ) := do
  let ents ← zip b z
  let suf := (ascii "data.pkl").reverse
  let pkl ← ents.find? (fun e => e.1.reverse.take suf.length == suf)
  let pre := pkl.1.take (pkl.1.length - suf.length)
  let sd ← stateDict b pkl.2
  let get := fun (k : String) (n : Nat) => do
    let t ← (sd.find? (·.1 == ascii k)).map (·.2)
    let xs ← tensorValues b ents pre t
    if xs.length = n then pure xs else none
  let θ ← layout.flatMapM fun p => get ("model/" ++ p.name) p.numel
  let m ← layout.flatMapM fun p => get ("opt/" ++ toString p.optIndex ++ "/exp_avg") p.numel
  let v ← layout.flatMapM fun p => get ("opt/" ++ toString p.optIndex ++ "/exp_avg_sq") p.numel
  let e ← layout.flatMapM fun p => get ("ema/" ++ p.name) p.numel
  pure (θ, m, v, e)

/-! ## 6. JSON -/

/-- A JSON value; strings as their UTF-8 bytes, numbers as exact rationals. -/
inductive J
  | null | bool (b : Bool) | num (q : ℚ) | str (s : List UInt8) | arr (xs : List J) | obj (kvs : List (List UInt8 × J))

/-- Skip whitespace before `e`. -/
def skipWs (b : ByteArray) (e : Nat) : Nat → Nat → Nat
  | 0, o => o
  | fuel + 1, o =>
    if o < e then
      match b[o]? with
      | some c => if c = 32 ∨ c = 9 ∨ c = 10 ∨ c = 13 then skipWs b e fuel (o + 1) else o
      | none => o
    else o

/-- Decimal digits from `o`: their value, their count, and the offset after them. -/
def digits (b : ByteArray) (e : Nat) : Nat → Nat → Nat → Nat → Nat × Nat × Nat
  | 0, o, v, n => (v, n, o)
  | fuel + 1, o, v, n =>
    if o < e then
      match b[o]? with
      | some c => if 48 ≤ c ∧ c ≤ 57 then digits b e fuel (o + 1) (10 * v + (c.toNat - 48)) (n + 1) else (v, n, o)
      | none => (v, n, o)
    else (v, n, o)

/-- A JSON number `-?int(.frac)?([eE][+-]?exp)?` as the rational its decimal denotes. -/
def jNum (b : ByteArray) (e o : Nat) : Option (ℚ × Nat) := do
  let fuel := e - o
  let (neg, o) := if b[o]? = some 45 then (true, o + 1) else (false, o)
  let (iv, ni, o) := digits b e fuel o 0 0
  if ni = 0 then none
  let (fv, nf, o) ← if b[o]? = some 46 then
      (let r := digits b e fuel (o + 1) 0 0; if r.2.1 = 0 then none else some r)
    else some (0, 0, o)
  let (ev, o) ← if b[o]? = some 101 ∨ b[o]? = some 69 then
      (let (en, o) := if b[o + 1]? = some 45 then (true, o + 2) else if b[o + 1]? = some 43 then (false, o + 2)
        else (false, o + 1)
       let r := digits b e fuel o 0 0
       if r.2.1 = 0 then none else some ((if en then -(r.1 : Int) else (r.1 : Int)), r.2.2))
    else some ((0 : Int), o)
  let mant : ℚ := (iv : ℚ) + (fv : ℚ) / ((10 ^ nf : Nat) : ℚ)
  let q := mant * (if 0 ≤ ev then ((10 ^ ev.toNat : Nat) : ℚ) else 1 / ((10 ^ (-ev).toNat : Nat) : ℚ))
  pure (if neg then -q else q, o)

/-- Four hex digits. -/
def hex4 (b : ByteArray) (o : Nat) : Option Nat := do
  let xs ← bytesAt b o 4
  xs.foldlM (fun a c =>
    if 48 ≤ c ∧ c ≤ 57 then some (16 * a + (c.toNat - 48))
    else if 97 ≤ c ∧ c ≤ 102 then some (16 * a + (c.toNat - 87))
    else if 65 ≤ c ∧ c ≤ 70 then some (16 * a + (c.toNat - 55)) else none) 0

/-- A code point as UTF-8 bytes. -/
def utf8Enc (cp : Nat) : List UInt8 :=
  if cp < 0x80 then [cp.toUInt8]
  else if cp < 0x800 then [(0xc0 + cp / 64).toUInt8, (0x80 + cp % 64).toUInt8]
  else if cp < 0x10000 then [(0xe0 + cp / 4096).toUInt8, (0x80 + cp / 64 % 64).toUInt8, (0x80 + cp % 64).toUInt8]
  else [(0xf0 + cp / 262144).toUInt8, (0x80 + cp / 4096 % 64).toUInt8, (0x80 + cp / 64 % 64).toUInt8,
    (0x80 + cp % 64).toUInt8]

/-- A simple escape's byte. -/
def escByte (d : Nat) : Option UInt8 :=
  match d with
  | 34 => some 34 | 92 => some 92 | 47 => some 47 | 98 => some 8 | 102 => some 12
  | 110 => some 10 | 114 => some 13 | 116 => some 9 | _ => none

/-- An escape at `o` (the byte after the backslash): its bytes and the offset after it; `\uD8xx\uDCxx` surrogate
pairs are combined. -/
def jEsc (b : ByteArray) (o : Nat) : Option (List UInt8 × Nat) := do
  let d ← b[o]?
  if d = 117 then
    let u ← hex4 b (o + 1)
    if 0xd800 ≤ u ∧ u < 0xdc00 then
      if b[o + 5]? = some 92 ∧ b[o + 6]? = some 117 then
        let lo ← hex4 b (o + 7)
        if 0xdc00 ≤ lo ∧ lo < 0xe000 then pure (utf8Enc (0x10000 + (u - 0xd800) * 1024 + (lo - 0xdc00)), o + 11)
        else none
      else none
    else pure (utf8Enc u, o + 5)
  else (escByte d.toNat).map fun x => ([x], o + 1)

/-- A JSON string body from `o` (after the opening quote) to its closing quote: its bytes, escapes resolved. -/
def jStr (b : ByteArray) (e : Nat) : Nat → Nat → Option (List UInt8 × Nat)
  | 0, _ => none
  | fuel + 1, o => do
    if e ≤ o then none
    let c ← b[o]?
    if c = 34 then pure ([], o + 1)
    else if c = 92 then
      let (bs, o') ← jEsc b (o + 1)
      let (rest, o'') ← jStr b e fuel o'
      pure (bs ++ rest, o'')
    else
      let (rest, o') ← jStr b e fuel (o + 1)
      pure (c :: rest, o')

mutual
/-- A JSON value from `o` (whitespace skipped) within `[o, e)`. -/
def jValue (b : ByteArray) (e : Nat) : Nat → Nat → Option (J × Nat)
  | 0, _ => none
  | fuel + 1, o =>
    let o := skipWs b e (e - o) o
    match b[o]? with
    | some 123 => jObj b e fuel (skipWs b e (e - o) (o + 1)) []
    | some 91 => jArr b e fuel (skipWs b e (e - o) (o + 1)) []
    | some 34 => (jStr b e (e - o) (o + 1)).map fun (s, o) => (.str s, o)
    | some 116 => if bytesAt b o 4 = some (ascii "true") then some (.bool true, o + 4) else none
    | some 102 => if bytesAt b o 5 = some (ascii "false") then some (.bool false, o + 5) else none
    | some 110 => if bytesAt b o 4 = some (ascii "null") then some (.null, o + 4) else none
    | some _ => (jNum b e o).map fun (q, o) => (.num q, o)
    | none => none

/-- An array's rest from `o` (the first element or `]`). -/
def jArr (b : ByteArray) (e : Nat) : Nat → Nat → List J → Option (J × Nat)
  | 0, _, _ => none
  | fuel + 1, o, acc =>
    if b[o]? = some 93 then some (.arr acc.reverse, o + 1) else do
      let (v, o) ← jValue b e fuel o
      let o := skipWs b e (e - o) o
      match b[o]? with
      | some 44 => jArr b e fuel (skipWs b e (e - o) (o + 1)) (v :: acc)
      | some 93 => some (.arr (v :: acc).reverse, o + 1)
      | _ => none

/-- An object's rest from `o` (the first key or `}`). -/
def jObj (b : ByteArray) (e : Nat) : Nat → Nat → List (List UInt8 × J) → Option (J × Nat)
  | 0, _, _ => none
  | fuel + 1, o, acc =>
    if b[o]? = some 125 then some (.obj acc.reverse, o + 1) else do
      if b[o]? ≠ some 34 then none
      let (k, o) ← jStr b e (e - o) (o + 1)
      let o := skipWs b e (e - o) o
      if b[o]? ≠ some 58 then none
      let (v, o) ← jValue b e fuel (o + 1)
      let o := skipWs b e (e - o) o
      match b[o]? with
      | some 44 => jObj b e fuel (skipWs b e (e - o) (o + 1)) ((k, v) :: acc)
      | some 125 => some (.obj ((k, v) :: acc).reverse, o + 1)
      | _ => none
end

/-- A whole slice as one JSON value (trailing whitespace allowed). -/
def jParse (b : ByteArray) (s : Slice) : Option J := do
  let e := s.off + s.len
  let (v, o) ← jValue b e (s.len + 1) s.off
  if skipWs b e (e - o) o = e then pure v else none

def J.get (j : J) (k : String) : Option J :=
  match j with
  | .obj kvs => (kvs.find? (·.1 == ascii k)).map (·.2)
  | _ => none

def J.nat? : J → Option Nat
  | .num q => if q.den = 1 ∧ 0 ≤ q.num then some q.num.toNat else none
  | _ => none

def J.rat? : J → Option ℚ
  | .num q => some q
  | _ => none

def J.bytes? : J → Option (List UInt8)
  | .str s => some s
  | _ => none

mutual
/-- A canonical rendering (keys in written order, numbers as `num/den`): the form in which `Streams.rng` predicts a
checkpoint's `rng` object. -/
def J.render : J → List UInt8
  | .null => ascii "null"
  | .bool b => ascii (if b then "true" else "false")
  | .num q => ascii (toString q.num ++ "/" ++ toString q.den)
  | .str s => [34] ++ s ++ [34]
  | .arr xs => [91] ++ J.renderArr xs ++ [93]
  | .obj kvs => [123] ++ J.renderObj kvs ++ [125]

def J.renderArr : List J → List UInt8
  | [] => []
  | [x] => J.render x
  | x :: xs => J.render x ++ [44] ++ J.renderArr xs

def J.renderObj : List (List UInt8 × J) → List UInt8
  | [] => []
  | [(k, v)] => [34] ++ k ++ [34, 58] ++ J.render v
  | (k, v) :: kvs => [34] ++ k ++ [34, 58] ++ J.render v ++ [44] ++ J.renderObj kvs
end

/-- The non-empty `\n`-separated lines of `[o, e)`, the current one starting at `start`. -/
def lines (b : ByteArray) (e : Nat) : Nat → Nat → Nat → List Slice
  | 0, _, _ => []
  | fuel + 1, start, o =>
    if e ≤ o then (if start < o then [⟨start, o - start⟩] else [])
    else if b[o]? = some 10 then
      (if start < o then [⟨start, o - start⟩] else []) ++ lines b e fuel (o + 1) (o + 1)
    else lines b e fuel start (o + 1)

def slices (b : ByteArray) (s : Slice) : List Slice := lines b (s.off + s.len) (s.len + 1) s.off s.off

/-! ## 7. The records -/

/-- A step row, rational. src: scmd/train/metrics.py:1133 (`{"kind": "step", …StepRow.as_record()}`) -/
structure RawStep where
  step : Nat
  loss : ℚ
  gradPre : ℚ
  gradPost : ℚ
  lr : ℚ
  deriving DecidableEq, Repr

/-- An eval row, rational. src: scmd/train/metrics.py:1180-1183 -/
structure RawEval where
  step : Nat
  name : String
  value : ℚ
  n : Nat
  deriving DecidableEq, Repr

/-- A checkpoint, rational, its vectors flat in layout order. -/
structure RawCkpt where
  step : Nat
  epoch : Nat
  lr : ℚ
  position : DataPos
  rng : String
  emaNUpdates : Nat
  θ : List ℚ
  m : List ℚ
  v : List ℚ
  ema : List ℚ
  deriving DecidableEq, Repr

/-- An observation as read, before the cast to `ℝ` and the re-indexing. -/
inductive Raw
  | refused (exit : Nat)
  | trained (exit : Nat) (steps : List RawStep) (skipped : List Nat) (evals : List RawEval) (ckpts : List RawCkpt)
  | drawn (exit : Nat) (records : List DrawRecord)
  | controlled (exit : Nat) (records : List ControlRecord)
  deriving DecidableEq, Repr

/-- One `metrics.jsonl` line: a step row, an eval row (`heldout_loss` and `heldout_loss/<split>` only), a
`nonfinite_step` event's step; anything else is ignored. -/
inductive Line
  | step (r : RawStep) | eval (r : RawEval) | skipped (s : Nat) | other

/-- `heldout_loss` or `heldout_loss/<split>`. -/
def isHeldoutLoss (n : List UInt8) : Bool :=
  n == ascii "heldout_loss" || n.take 13 == ascii "heldout_loss/"

def metricLine (j : J) : Option Line := do
  let kind ← (j.get "kind").bind J.bytes?
  if kind = ascii "step" then
    pure (.step { step := ← (j.get "step").bind J.nat?, loss := ← (j.get "loss").bind J.rat?,
                  gradPre := ← (j.get "grad_norm_preclip").bind J.rat?,
                  gradPost := ← (j.get "grad_norm_postclip").bind J.rat?, lr := ← (j.get "lr").bind J.rat? })
  else if kind = ascii "eval" then
    let name ← (j.get "name").bind J.bytes?
    if !isHeldoutLoss name then pure .other
    else pure (.eval { step := ← (j.get "step").bind J.nat?, name := ← utf8 name,
                       value := ← (j.get "value").bind J.rat?, n := ← (j.get "n").bind J.nat? })
  else if kind = ascii "event" ∧ (j.get "event").bind J.bytes? = some (ascii "nonfinite_step") then
    pure (.skipped (← ((j.get "payload").bind (·.get "step")).bind J.nat?))
  else pure .other

/-- A checkpoint's meta and tensors. src: scmd/train/ckpt.py:274-363 -/
def ckptOf (b : ByteArray) (layout : Layout) (mt pt : Slice) : Option RawCkpt := do
  let j ← jParse b mt
  let dp ← j.get "data_position"
  let pos : DataPos :=
    { epoch := ← (dp.get "epoch").bind J.nat?, epochSeed := ← (dp.get "epoch_seed").bind J.nat?,
      cursor := ← (dp.get "cursor").bind J.nat?, examplesSeen := ← (dp.get "examples_seen").bind J.nat? }
  let rng ← utf8 (← j.get "rng").render
  let (θ, m, v, e) ← ptVectors b pt layout
  pure { step := ← (j.get "step").bind J.nat?, epoch := ← (j.get "epoch").bind J.nat?,
         lr := ← (j.get "lr").bind J.rat?, position := pos, rng,
         emaNUpdates := ← (j.get "ema_n_updates").bind J.nat?, θ, m, v, ema := e }

/-- One `draws.jsonl` record. src: scmd/eval/v5e_draw.py:272-286 -/
def drawLine (j : J) : Option DrawRecord := do
  let text ← match j.get "text" with
    | some .null => some none
    | some (.str s) => (utf8 s).map some
    | _ => none
  pure { target := ← utf8 (← (j.get "target").bind J.bytes?), row := ← (j.get "row").bind J.nat?,
         draw := ← (j.get "draw").bind J.nat?, nReal := ← (j.get "n_real").bind J.nat?,
         nPtr := ← (j.get "n_ptr").bind J.nat?, nCore := ← (j.get "n_core").bind J.nat?, text }

/-- One TEXT-CONTROL `draws.jsonl` record (`v5e-draw --gold`/`--gold-corrupt`): `target`, `row`, `draw`, `text`
(`null` or a string) and `excluded` (absent or `null` = not excluded, a string = excluded). src:
scmd/eval/v5e_cli.py:596-608 -/
def controlLine (j : J) : Option ControlRecord := do
  let text ← match j.get "text" with
    | some .null => some none
    | some (.str s) => (utf8 s).map some
    | _ => none
  let excluded ← match j.get "excluded" with
    | none | some .null => some false
    | some (.str _) => some true
    | _ => none
  pure { target := ← utf8 (← (j.get "target").bind J.bytes?), row := ← (j.get "row").bind J.nat?,
         draw := ← (j.get "draw").bind J.nat?, text, excluded }

/-- A job's `manifest.json` names a CONTROL: its `gold` key is a non-empty string (`"gold"`, `"corrupted_gold xK"`,
`v5e_cli.py:609-610`; a model draw's manifest has none, which `load_jobs` relies on, `v5e_cli.py:979`). -/
def isControlManifest (b : ByteArray) (ms : List (List UInt8 × Slice)) : Bool :=
  match (member ms "manifest.json").bind (jParse b) with
  | some j => match (j.get "gold").bind J.bytes? with
    | some g => !g.isEmpty
    | none => false
  | none => false

/-- The exit member: ASCII decimal, an optional newline. -/
def exitOf (b : ByteArray) (s : Slice) : Option Nat := do
  let xs ← bytesAt b s.off s.len
  let ds := xs.takeWhile (· ≠ 10)
  if ds.isEmpty then none
  ds.foldlM (fun a c => if 48 ≤ c ∧ c ≤ 57 then some (10 * a + (c.toNat - 48)) else none) 0

/-- Insert by step. -/
def insertByStep (c : RawCkpt) : List RawCkpt → List RawCkpt
  | [] => [c]
  | d :: ds => if c.step ≤ d.step then c :: d :: ds else d :: insertByStep c ds

/-- The checkpoint stems of the archive: members `ckpt/<stem>.meta.json`. -/
def stems (ms : List (List UInt8 × Slice)) : List (List UInt8) :=
  ms.filterMap fun (n, _) =>
    let pre := ascii "ckpt/"
    let suf := ascii ".meta.json"
    if n.take pre.length = pre ∧ n.reverse.take suf.length = suf.reverse ∧ pre.length + suf.length ≤ n.length then
      some ((n.drop pre.length).take (n.length - pre.length - suf.length))
    else none

/-- The metric lines of the archive. -/
def metricLines (b : ByteArray) (ms : List (List UInt8 × Slice)) : Option (List Line) :=
  match member ms "metrics.jsonl" with
  | some m => (slices b m).mapM fun s => (jParse b s).bind metricLine
  | none => some []

/-- **The computable read**: the ustar archive's members into an observation. A launch whose exit is non-zero and
which wrote no row, skip, eval or checkpoint is a refusal; a `draws.jsonl` member makes it a draw — a CONTROL job when
its `manifest.json` says so (`isControlManifest`), whose lines are control records. -/
def readRaw (layout : Layout) (b : ByteArray) : Option Raw := do
  let ms ← tarMembers b (b.size / 512 + 1) 0 none
  let ex ← (member ms "exit").bind (exitOf b)
  match member ms "draws.jsonl" with
  | some d =>
    if isControlManifest b ms then
      let rs ← (slices b d).mapM fun s => (jParse b s).bind controlLine
      pure (.controlled ex rs)
    else
      let rs ← (slices b d).mapM fun s => (jParse b s).bind drawLine
      pure (.drawn ex rs)
  | none =>
    let ls ← metricLines b ms
    let steps := ls.filterMap fun | .step r => some r | _ => none
    let evals := ls.filterMap fun | .eval r => some r | _ => none
    let skipped := ls.filterMap fun | .skipped s => some s | _ => none
    let cks ← (stems ms).mapM fun st => do
      let mt ← (ms.find? (·.1 == ascii "ckpt/" ++ st ++ ascii ".meta.json")).map (·.2)
      let pt ← (ms.find? (·.1 == ascii "ckpt/" ++ st ++ ascii ".pt")).map (·.2)
      ckptOf b layout mt pt
    let cks := cks.foldr insertByStep []
    if ex ≠ 0 ∧ steps.isEmpty ∧ evals.isEmpty ∧ skipped.isEmpty ∧ cks.isEmpty then pure (.refused ex)
    else pure (.trained ex steps skipped evals cks)

/-! ## 7b. Into the discrete surface — computable, for replay by evaluation

`Raw.toD` keeps an observation's DISCRETE fields (`ScmdReal.Gpu.Discrete.DObs`): exit codes, step numbers, skipped
steps, eval rows' `(step, name, n)`, checkpoints' meta, draw records' keys. It reads no rational, so no fp value can
make a replay against `Discrete.modelDiscrete` refute (the ε = 0 ℝ link would: `Gpu.replay_head_refuted`). -/

/-- A checkpoint's discrete fields, as read. -/
def RawCkpt.toD (c : RawCkpt) : Discrete.DCkpt := ⟨c.step, c.epoch, c.position, c.rng, c.emaNUpdates⟩

/-- An observation's discrete fields, as read. -/
def Raw.toD : Raw → Discrete.DObs
  | .refused e => .refused e
  | .trained e steps sk evals cks =>
    .trained ⟨e, steps.map (·.step), sk, evals.map (fun r => (r.step, r.name, r.n)), cks.map RawCkpt.toD⟩
  | .drawn e rs => .drawn e (rs.map Discrete.recD)
  | .controlled e rs => .controlled e (rs.map Discrete.ctrlD)

/-- **The discrete read** of a run bundle (computable). -/
def readDiscrete (layout : Layout) (b : ByteArray) : Option Discrete.DObs := (readRaw layout b).map Raw.toD

/-- The GPU's discrete observable: the same ustar bundle, read at its discrete fields. -/
def observableDiscrete (layout : Layout) : Core.Observable Discrete.dsurface where
  id := "gpu-run-bundle/ustar (discrete fields)"
  instrument := "scmd.train.run | scmd.eval.cli v5e-draw (their files, as one ustar archive)"
  channel := .exec
  read := readDiscrete layout

/-! ## 8. Into `Gpu.Obs` -/

noncomputable section

/-- A list of `N` rationals as a parameter vector, through the layout's order `enum`. -/
def vecOf {ι : Type} {N : Nat} (enum : ι ≃ Fin N) (xs : List ℚ) : Option (ι → ℝ) :=
  if xs.length = N then some (fun i => ((xs.getD (enum i).val 0 : ℚ) : ℝ)) else none

def RawCkpt.toCkpt {ι : Type} {N : Nat} (enum : ι ≃ Fin N) (c : RawCkpt) : Option (Gpu.Checkpoint ι) := do
  let θ ← vecOf enum c.θ
  let m ← vecOf enum c.m
  let v ← vecOf enum c.v
  let e ← vecOf enum c.ema
  pure { step := c.step, epoch := c.epoch, lr := (c.lr : ℝ), position := c.position, rng := c.rng,
         emaNUpdates := c.emaNUpdates, θ, m, v, ema := e }

/-- A read observation as a `Gpu.Obs`: rationals cast to `ℝ`, checkpoint vectors re-indexed by `enum` (refused when
their length is not `N`). -/
def Raw.toObs {ι : Type} {N : Nat} (enum : ι ≃ Fin N) : Raw → Option (Gpu.Obs ι)
  | .refused e => some (.refused e)
  | .drawn e rs => some (.drawn e rs)
  | .controlled e rs => some (.controlled e rs)
  | .trained e steps sk evals cks => do
    let cs ← cks.mapM (RawCkpt.toCkpt enum)
    let st : List Gpu.StepRow := steps.map fun r =>
      { step := r.step, loss := (r.loss : ℝ), gradPre := (r.gradPre : ℝ), gradPost := (r.gradPost : ℝ),
        lr := (r.lr : ℝ) }
    let ev : List Gpu.EvalRow := evals.map fun r => { step := r.step, name := r.name, value := (r.value : ℝ), n := r.n }
    pure (.trained ⟨e, st, sk, ev, cs⟩)

/-- **The trusted read** at a parameter layout: `ByteArray → Option Obs`. -/
def readWith {ι : Type} {N : Nat} (enum : ι ≃ Fin N) (layout : Layout) (b : ByteArray) : Option (Gpu.Obs ι) :=
  (readRaw layout b).bind (Raw.toObs enum)

/-- The GPU core's observable at a parameter layout. -/
def observableWith {ι : Type} {N : Nat} (enum : ι ≃ Fin N) (layout : Layout) : Core.Observable (Gpu.surface ι) where
  id := "gpu-run-bundle/ustar"
  instrument := "scmd.train.run | scmd.eval.cli v5e-draw (their files, as one ustar archive)"
  channel := .exec
  read := readWith enum layout

theorem toCkpt_D {ι : Type} {N : Nat} (enum : ι ≃ Fin N) (c : RawCkpt) (c' : Gpu.Checkpoint ι)
    (h : c.toCkpt enum = some c') : Discrete.ckptD c' = c.toD := by
  unfold RawCkpt.toCkpt at h
  cases h1 : vecOf enum c.θ <;> cases h2 : vecOf enum c.m <;> cases h3 : vecOf enum c.v <;>
    cases h4 : vecOf enum c.ema <;> simp only [h1, h2, h3, h4, Option.bind_eq_bind, Option.bind_none,
      Option.bind_some, reduceCtorEq, Option.pure_def, Option.some.injEq] at h
  subst h
  rfl

theorem mapM_toCkpt_D {ι : Type} {N : Nat} (enum : ι ≃ Fin N) :
    ∀ (cks : List RawCkpt) (cs : List (Gpu.Checkpoint ι)), cks.mapM (RawCkpt.toCkpt enum) = some cs →
      cs.map Discrete.ckptD = cks.map RawCkpt.toD
  | [], cs, h => by simp at h; subst h; rfl
  | c :: cks, cs, h => by
    simp only [List.mapM_cons, Option.bind_eq_bind, Option.pure_def] at h
    cases hc : c.toCkpt enum with
    | none => simp [hc] at h
    | some c' =>
      cases hr : cks.mapM (RawCkpt.toCkpt enum) with
      | none => simp [hc, hr] at h
      | some cs' =>
        simp only [hc, hr, Option.bind_some, Option.some.injEq] at h
        subst h
        simp [toCkpt_D enum c c' hc, mapM_toCkpt_D enum cks cs' hr]

/-- **The two reads agree**: whenever the ℝ read gives an observation, the discrete read gives its discrete part. A
log is therefore ONE set of bundles, read twice: into `Gpu.Obs` for the ideal link (a premise), into `DObs` for the
discrete link (replayed). -/
theorem readWith_discrete {ι : Type} {N : Nat} (enum : ι ≃ Fin N) (layout : Layout) (b : ByteArray) (o : Gpu.Obs ι)
    (h : readWith enum layout b = some o) : readDiscrete layout b = some (Discrete.obsD o) := by
  unfold readWith at h
  unfold readDiscrete
  cases hr : readRaw layout b with
  | none => rw [hr] at h; cases h
  | some r =>
    rw [hr] at h
    simp only [Option.bind_some] at h
    simp only [Option.map_some, Option.some.injEq]
    cases r with
    | refused e => simp only [Raw.toObs, Option.some.injEq] at h; subst h; rfl
    | drawn e rs => simp only [Raw.toObs, Option.some.injEq] at h; subst h; rfl
    | controlled e rs => simp only [Raw.toObs, Option.some.injEq] at h; subst h; rfl
    | trained e steps sk evals cks =>
      simp only [Raw.toObs, Option.bind_eq_bind, Option.pure_def] at h
      cases hc : cks.mapM (RawCkpt.toCkpt enum) with
      | none => simp [hc] at h
      | some cs =>
        simp only [hc, Option.bind_some, Option.some.injEq] at h
        subst h
        simp only [Raw.toD, Discrete.obsD, Gpu.Trained.toDT, List.map_map, mapM_toCkpt_D enum cks cs hc]
        rfl

/-- The read with the empty layout: an observation carrying a checkpoint reads only when `N = 0`. Kept for
`ScmdReal.Pipeline.gpuExt`'s call `observable enum`; a registry with a parameter layout calls `observableWith`. -/
def read {ι : Type} {N : Nat} (enum : ι ≃ Fin N) (b : ByteArray) : Option (Gpu.Obs ι) := readWith enum [] b

/-- The GPU core's observable with the empty layout (see `read`). -/
def observable {ι : Type} {N : Nat} (enum : ι ≃ Fin N) : Core.Observable (Gpu.surface ι) :=
  observableWith enum []

end

/-! ## 9. Checks, in the kernel

A ustar WRITER for the examples (`tarOf`): a 512-byte header with the name, the octal size, the type `0` and the
`ustar` magic; the data padded to 512; two zero blocks. -/

/-- `n` zero bytes. -/
def zeros (n : Nat) : List UInt8 := List.replicate n 0

/-- An octal field of width `w` (`w - 1` digits and a NUL). -/
def octalField (x w : Nat) : List UInt8 :=
  let ds := (Nat.toDigits 8 x).map (fun c => c.toNat.toUInt8)
  List.replicate (w - 1 - ds.length) 48 ++ ds ++ [0]

/-- One member's header and padded data. -/
def tarEntry (name : String) (data : List UInt8) : List UInt8 :=
  let n := ascii name
  n ++ zeros (100 - n.length) ++ zeros 24 ++ octalField data.length 12 ++ zeros 20 ++ [48] ++ zeros 100 ++
    ascii "ustar" ++ [0] ++ zeros 249 ++ data ++ zeros ((512 - data.length % 512) % 512)

/-- An archive of members. -/
def tarOf (ms : List (String × List UInt8)) : ByteArray :=
  ByteArray.mk ((ms.flatMap fun (n, d) => tarEntry n d) ++ zeros 1024).toArray

/-- A step row's line, as `metrics.py` writes it (fields beyond the five are ignored). -/
def exampleStepLine : List UInt8 :=
  ascii "{\"kind\": \"step\", \"step\": 1, \"loss\": 1.0, \"grad_norm_preclip\": 2.5, \"grad_norm_postclip\": 1.0, \"lr\": 1.5e-06, \"mfu\": 0.01}\n"

/-- A launch that took one step with loss `1.0`. -/
def exampleLoss : ByteArray := tarOf [("exit", ascii "0\n"), ("metrics.jsonl", exampleStepLine)]

theorem readRaw_exampleLoss : readRaw [] exampleLoss =
    some (.trained 0 [{ step := 1, loss := 1, gradPre := 5 / 2, gradPost := 1, lr := 3 / 2000000 }] [] [] []) := by
  decide +kernel

/-- A diverging launch's journal: a skipped step's event and an unrelated event, exit 1. -/
def exampleDraws : ByteArray := tarOf [("exit", ascii "1\n"), ("metrics.jsonl",
  ascii "{\"kind\": \"event\", \"event\": \"nonfinite_step\", \"payload\": {\"step\": 7, \"reason\": \"x\"}}\n{\"kind\": \"event\", \"event\": \"start\", \"payload\": {}}\n")]

/-- It is a training record (one skip, exit 1), not a refusal. -/
theorem readRaw_exampleDraws : readRaw [] exampleDraws = some (.trained 1 [] [7] [] []) := by decide +kernel

/-- A refusal: exit 2, nothing written. -/
def exampleLogits : ByteArray := tarOf [("exit", ascii "2\n")]

theorem readRaw_exampleLogits : readRaw [] exampleLogits = some (.refused 2) := by decide +kernel

/-- An archive with no `exit` member is refused. -/
theorem readRaw_trailing : readRaw [] (tarOf [("metrics.jsonl", exampleStepLine)]) = none := by decide +kernel

/-- A `NaN` loss (Python's `json` writes the bare token) is refused. -/
theorem readRaw_nan : readRaw [] (tarOf [("exit", ascii "0\n"),
    ("metrics.jsonl", ascii "{\"kind\": \"step\", \"step\": 1, \"loss\": NaN, \"grad_norm_preclip\": 1, \"grad_norm_postclip\": 1, \"lr\": 1}\n")]) = none := by
  decide +kernel

/-- The example launch reads as one step of real loss `1`. -/
theorem read_exampleLoss {ι : Type} {N : Nat} (enum : ι ≃ Fin N) :
    read enum exampleLoss = some (.trained ⟨0, [⟨1, ((1 : ℚ) : ℝ), ((5 / 2 : ℚ) : ℝ), ((1 : ℚ) : ℝ),
      ((3 / 2000000 : ℚ) : ℝ)⟩], [], [], []⟩) := by
  simp only [read, readWith, readRaw_exampleLoss, Option.bind_some, Raw.toObs, List.mapM_nil, List.map_cons,
    List.map_nil]
  rfl

/-! ### Replay against the discrete link, by evaluation -/

/-- A discrete setup for the examples: every stand-in trivial (a refused launch consults none of them). -/
def exampleDSetup : Discrete.DSetup :=
  { models := fun _ => false, batchesOk := fun _ => false, stepOk := fun _ _ => false,
    position := fun _ _ _ => ⟨0, 0, 0, 0⟩, rng := fun _ _ => "", evalN := fun _ _ => 0, samplerOk := fun _ => false,
    rowOf := fun _ => none, targetOk := fun _ _ => false }

/-- Replay one bundle against the discrete model at step `s`: the status of the one-observation log. -/
def replayDiscrete (D : Discrete.DSetup) (s : Nat) (i : Discrete.DInput) (b : ByteArray) : Option Core.Status :=
  (readDiscrete [] b).map fun o =>
    Core.status (Core.replay (Discrete.modelDiscrete D) D.domain s [{ n := 0, input := i, obs := o }])

/-- **A6's training launch, replayed by evaluation**: its bundle (exit 2, nothing written) corroborates the
discrete link — the refusal is IN the domain and predicted (`Gpu.dvLaunch_predicted`). -/
theorem replay_discrete_refusal :
    replayDiscrete exampleDSetup 0 (.train (dvLaunch []) none) exampleLogits = some .corroborated := by
  decide +kernel

/-- A launch whose `[eval]` table is invalid (`enabled` with `every_steps = 0`). -/
def badEvalLaunch : Launch := { pilotLaunch [] with eval := { enabled := true, everySteps := 0 } }

/-- **The `[eval]` refusal exits 1** (an uncaught `InLoopEvalError`): its bundle `exit 1` corroborates, the old
blanket `.refused 2` would have refuted. -/
theorem replay_discrete_eval_refusal :
    replayDiscrete exampleDSetup 0 (.train badEvalLaunch none) (tarOf [("exit", ascii "1\n")]) = some .corroborated ∧
      replayDiscrete exampleDSetup 0 (.train badEvalLaunch none) exampleLogits = some .refuted := by
  decide +kernel


/-! ### A text control's bundle -/

/-- A `--gold-corrupt 1` job's bundle as `v5e-draw` writes it (`json.dumps(…, sort_keys=True)`): one target with
nothing to corrupt (an EXCLUDED record) and one near miss, its manifest naming the control. -/
def exampleControl : ByteArray := tarOf [("exit", ascii "0\n"),
  ("manifest.json", ascii "{\"format\": \"scmd-v5e-draws/1\", \"gold\": \"corrupted_gold x1\"}\n"),
  ("draws.jsonl", ascii ("{\"c\": 5, \"decode_error\": null, \"draw\": 0, \"excluded\": \"no_pointer_to_move\", " ++
    "\"proof_sha\": null, \"row\": 3, \"target\": \"Foo.bar\", \"text\": null}\n" ++
    "{\"c\": 7, \"decode_error\": null, \"draw\": 0, \"proof_sha\": \"ab\", \"row\": 4, \"target\": \"Foo.baz\", " ++
    "\"text\": \"by simp\"}\n"))]

/-- It reads as a control job's two records. -/
theorem readRaw_exampleControl : readRaw [] exampleControl =
    some (.controlled 0 [⟨"Foo.bar", 3, 0, none, true⟩, ⟨"Foo.baz", 4, 0, some "by simp", false⟩]) := by
  decide +kernel

/-- Without its manifest the same `draws.jsonl` is read as model draws, and refused: a control line carries no
`n_real`. -/
theorem readRaw_control_needs_manifest :
    readRaw [] (tarOf [("exit", ascii "0\n"), ("draws.jsonl", ascii ("{\"draw\": 0, \"row\": 4, " ++
      "\"target\": \"Foo.baz\", \"text\": \"by simp\"}\n"))]) = none := by
  decide +kernel

/-- The control launch of the example: `--gold-corrupt 1` on A5's config (no run id: a control loads no weights). -/
def exampleControlLaunch : DrawLaunch := { arDraw 700 with goldCorrupt := 1, run := "" }

/-- A discrete setup for the control example: both targets resolve and load, `Foo.bar` (row 3) has nothing to
corrupt, every near miss decodes. -/
def exampleControlDSetup : Discrete.DSetup :=
  { exampleDSetup with
    rowOf := fun k => if k = "Foo.bar" then some 3 else if k = "Foo.baz" then some 4 else none,
    controlOk := fun _ => true, controlLoads := fun _ _ => true, corruptExcluded := fun _ row => row == 3,
    corruptDecodes := fun _ _ => true }

set_option maxHeartbeats 4000000 in
/-- **A control bundle, replayed by evaluation**: it corroborates the discrete link (the control is admitted and in
the domain, and its two records are the predicted keys). -/
theorem replay_discrete_control :
    replayDiscrete exampleControlDSetup 0 (.draw exampleControlLaunch 0 ["Foo.bar", "Foo.baz"]) exampleControl =
      some .corroborated := by
  decide +kernel

set_option maxHeartbeats 4000000 in
/-- The same bundle against the `--gold` job — which predicts one NON-excluded record per target — refutes. -/
theorem replay_discrete_control_gold_refutes :
    replayDiscrete exampleControlDSetup 0 (.draw { exampleControlLaunch with gold := true } 0 ["Foo.bar", "Foo.baz"])
      exampleControl = some .refuted := by
  decide +kernel

end ScmdReal.Gpu.Observable
