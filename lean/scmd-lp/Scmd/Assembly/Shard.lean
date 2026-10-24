import Scmd.Assembly

/-!
# Assembly.Shard — the shard's arrays as bytes, decoded into `Example` and `Universe`

`Scmd.Assembly` takes the shard as values (`Example`, `Universe`). The assembler reads them from the
view's arrays (`~/LeanDLLM-v6`, `47b70ba`, `scmd/data/view/shard2.py:1-50` for the layout, `:266-400` for
`Shard2`): every ragged array is `<name>.i32` (int32, little-endian, no header) plus `<name>.off` (int64
offsets, `n + 1` of them, the first 0); `const.i64`, `universe/ids.i64` are int64; `role.u8` one byte per
entry. A hole is `HOLE_ID = -1` in a stream, its constant the next entry of the matching `*_holes` array.

This file decodes those bytes, so `Example` and `Universe` are FILLED from the shard rather than taken as
free parameters: `exampleAt F i` and `universeOf G` are what the assembler's model is instantiated at
(`Scmd.Assembly.External`). The decoders are total: a short file, an offset past its array, a hole count
that does not match, or a negative id other than `-1` reads as `none` (Python raises `AssemblyError` or an
`IndexError` there). Byte order: little-endian, which is what `array('i')`/`numpy.int32` write on x86-64
(node1); a big-endian host is out of scope. No Mathlib and no `import Lean`.

Checked 2026-10-24 on node1: `exampleAt` over the pinned shard's bytes (`lean --run`) gives, at rows 0, 1
and 556,041, the const id, `W`, the D1 length, both stream lengths, their hole counts and their leading
cells exactly as `numpy.fromfile` reads them.
-/

namespace Scmd.Assembly.Shard

/-! ## Little-endian integers -/

/-- The byte at `i`, `0` past the end (callers check bounds first). -/
def byteAt (b : ByteArray) (i : Nat) : Nat := (b.get! i).toNat

/-- An unsigned little-endian integer of `w` bytes at offset `i`. -/
def uLE (b : ByteArray) (i : Nat) : Nat → Nat
  | 0 => 0
  | w + 1 => byteAt b i + 256 * uLE b (i + 1) w

/-- A two's-complement int32 at byte offset `i`. -/
def i32At (b : ByteArray) (i : Nat) : Int :=
  let u := uLE b i 4
  if u < 2 ^ 31 then (u : Int) else (u : Int) - 2 ^ 32

/-- An int64 offset or id at byte offset `i`, read as unsigned (offsets and const ids are non-negative). -/
def u64At (b : ByteArray) (i : Nat) : Nat := uLE b i 8

theorem uLE_example : uLE (ByteArray.mk #[0x01, 0x02, 0x00, 0x00]) 0 4 = 513 := by decide
theorem i32At_hole : i32At (ByteArray.mk #[0xFF, 0xFF, 0xFF, 0xFF]) 0 = -1 := by decide

/-! ## Arrays -/

/-- The `n` entries of a flat int64 array. -/
def i64Count (b : ByteArray) : Nat := b.size / 8

/-- Entry `k` of a ragged int32 array (`flat`, `off`): `flat[off[k] : off[k+1]]`. -/
def ragged (off flat : ByteArray) (k : Nat) : Option (List Int) :=
  if 8 * (k + 2) ≤ off.size then
    let a := u64At off (8 * k)
    let e := u64At off (8 * (k + 1))
    if a ≤ e ∧ 4 * e ≤ flat.size then some ((List.range (e - a)).map (fun j => i32At flat (4 * (a + j))))
    else none
  else none

/-- A stored stream and its hole constants zipped into cells: each `-1` takes the next hole, in order; a
non-negative id is a token. Anything else — a negative id other than `-1`, a negative hole constant, more
or fewer holes than `-1`s — is `none` (`_fill_reads`' `"hole positions for … holes"`).
src: scmd/data/view/assemble2.py:404-418 -/
def cells : List Int → List Int → Option (List Cell)
  | [], [] => some []
  | [], _ :: _ => none
  | x :: xs, hs =>
    if x = -1 then
      match hs with
      | h :: hs' => if 0 ≤ h then (cells xs hs').map (.hole h.toNat :: ·) else none
      | [] => none
    else if 0 ≤ x then (cells xs hs).map (.tok x.toNat :: ·) else none

theorem cells_example : cells [5, -1, 7] [42] = some [.tok 5, .hole 42, .tok 7] := by decide

/-- Non-negative ints as naturals, or `none`. -/
def nats (xs : List Int) : Option (List Nat) := xs.mapM (fun x => if 0 ≤ x then some x.toNat else none)

/-! ## The example arrays — `examples/` -/

/-- The bytes of the example arrays the assembler reads (`shard2.EX_RAGGED` less `spans`/`trefs`, and
`const.i64`). -/
structure ExampleFiles where
  const : ByteArray
  target : ByteArray
  targetOff : ByteArray
  targetHoles : ByteArray
  targetHolesOff : ByteArray
  proof : ByteArray
  proofOff : ByteArray
  proofHoles : ByteArray
  proofHolesOff : ByteArray
  w : ByteArray
  wOff : ByteArray
  d1 : ByteArray
  d1Off : ByteArray

/-- The number of examples (`len(shard)`, `const.i64`'s length). -/
def ExampleFiles.n (F : ExampleFiles) : Nat := i64Count F.const

/-- **Example `i` from the shard's bytes**: its const id, `W`, D1 list and the two streams with their holes.
src: scmd/data/view/shard2.py:322-324 (`ex`), :280 (`const`) -/
def exampleAt (F : ExampleFiles) (i : Nat) : Option Example := do
  if F.n ≤ i then none
  let c := u64At F.const (8 * i)
  let w ← ragged F.wOff F.w i >>= nats
  let d1 ← ragged F.d1Off F.d1 i >>= nats
  let t ← ragged F.targetOff F.target i
  let th ← ragged F.targetHolesOff F.targetHoles i
  let p ← ragged F.proofOff F.proof i
  let ph ← ragged F.proofHolesOff F.proofHoles i
  pure { const := c, w := w, d1 := d1, target := ← cells t th, proof := ← cells p ph }

/-! ## The universe arrays — `universe/` -/

/-- The bytes of the universe arrays the assembler reads. -/
structure UniverseFiles where
  ids : ByteArray
  role : ByteArray
  view : ByteArray
  viewOff : ByteArray
  viewHoles : ByteArray
  viewHolesOff : ByteArray
  d1 : ByteArray
  d1Off : ByteArray
  segs : ByteArray
  segsOff : ByteArray

/-- `u_pos[c]`: constant `c`'s position in the ascending `ids.i64`. -/
def UniverseFiles.pos (G : UniverseFiles) (c : Nat) : Option Nat :=
  (List.range (i64Count G.ids)).find? (fun j => u64At G.ids (8 * j) == c)

/-- **The universe from the shard's bytes**: each showable constant's slot stream (`view`/`view_holes`), its
D1 list, its role, and its own-statement length (`segs`' first segment's end, or the whole slot when the
segment table is empty — `own_len`). A constant not in `ids.i64` has no view. A malformed entry reads as
no view (its row would raise in Python).
src: scmd/data/view/shard2.py:350-353 (`u`), :380-381 (`role_of`), :383-395 (`segments`),
scmd/train/v5e.py:506-520 (`own_len`) -/
def universeOf (G : UniverseFiles) : Universe where
  view := fun c => do
    let j ← G.pos c
    cells (← ragged G.viewOff G.view j) (← ragged G.viewHolesOff G.viewHoles j)
  d1 := fun c => ((G.pos c >>= ragged G.d1Off G.d1 >>= nats).getD [])
  role := fun c => match G.pos c with | some j => byteAt G.role j | none => 0
  ownLen := fun c =>
    match G.pos c >>= ragged G.segsOff G.segs with
    | some (_ :: e :: _) => e.toNat
    | _ => match G.pos c >>= ragged G.viewOff G.view with | some v => v.length | none => 0

end Scmd.Assembly.Shard
