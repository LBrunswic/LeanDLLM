/-!
# Explore.View.Bytes — little-endian integers and ragged arrays over whole-file `ByteArray`s

The view's arrays (`scmd-view/2`, `~/LeanDLLM-lp2/scmd/data/view/shard2.py:1-50`) are raw
little-endian files with no header: `*.i32` int32, `*.i64` / `*.off` int64, `*.u8` bytes, `*.b16`
16-byte records. A ragged array is `<name>.i32` (flat) plus `<name>.off` (`n + 1` int64 offsets, the
first 0): entry `k` is `flat[off[k] : off[k+1]]`. Lean core has no seek/mmap, so each file is read whole
once (`IO.FS.readBinFile`) and kept; these accessors are the `Scmd.Assembly.Shard` readers
(`scmd-lp/Scmd/Assembly/Shard.lean:31-62`) over `UInt*` arithmetic instead of `Nat` folds, plus the
binary searches that replace its linear `UniverseFiles.pos`.
-/

namespace Explore.View

/-- The unsigned little-endian int64 at byte offset `i` (callers check `i + 8 ≤ b.size`). -/
@[inline] def u64At (b : ByteArray) (i : Nat) : UInt64 :=
  (b[i]!.toUInt64) ||| (b[i+1]!.toUInt64 <<< 8) ||| (b[i+2]!.toUInt64 <<< 16) |||
  (b[i+3]!.toUInt64 <<< 24) ||| (b[i+4]!.toUInt64 <<< 32) ||| (b[i+5]!.toUInt64 <<< 40) |||
  (b[i+6]!.toUInt64 <<< 48) ||| (b[i+7]!.toUInt64 <<< 56)

/-- The unsigned little-endian int32 at byte offset `i`. -/
@[inline] def u32At (b : ByteArray) (i : Nat) : UInt32 :=
  (b[i]!.toUInt32) ||| (b[i+1]!.toUInt32 <<< 8) ||| (b[i+2]!.toUInt32 <<< 16) ||| (b[i+3]!.toUInt32 <<< 24)

/-- A two's-complement int32 at byte offset `i`. -/
@[inline] def i32At (b : ByteArray) (i : Nat) : Int :=
  let u := (u32At b i).toNat
  if u < 2 ^ 31 then (u : Int) else (u : Int) - 2 ^ 32

/-- A two's-complement int64 at byte offset `i`. -/
@[inline] def i64At (b : ByteArray) (i : Nat) : Int :=
  let u := (u64At b i).toNat
  if u < 2 ^ 63 then (u : Int) else (u : Int) - 2 ^ 64

/-- Entry `k` of a flat int64 array, as a natural (offsets and const ids are non-negative). -/
@[inline] def nat64 (b : ByteArray) (k : Nat) : Nat := (u64At b (8 * k)).toNat

/-- The number of entries of a flat int64 / int32 array. -/
def count64 (b : ByteArray) : Nat := b.size / 8
def count32 (b : ByteArray) : Nat := b.size / 4

/-- Entry `k` of a flat int32 array. -/
@[inline] def int32 (b : ByteArray) (k : Nat) : Int := i32At b (4 * k)

/-- Entry `k` of a byte array (`*.u8`), `0` past the end. -/
@[inline] def byte (b : ByteArray) (k : Nat) : Nat := (b.get! k).toNat

/-- **Binary search** over an ASCENDING flat int64 array: the index of `x`, or `none`. -/
def search64 (b : ByteArray) (x : Nat) : Option Nat := Id.run do
  let mut lo := 0
  let mut hi := count64 b
  let xv := x.toUInt64
  while lo < hi do
    let mid := (lo + hi) / 2
    let v := u64At b (8 * mid)
    if v < xv then lo := mid + 1
    else if xv < v then hi := mid
    else return some mid
  return none

/-- Whether a flat int64 array is strictly ascending (checked once at load). -/
def ascending64 (b : ByteArray) : Bool := Id.run do
  let n := count64 b
  for k in [1:n] do
    if u64At b (8 * k) ≤ u64At b (8 * (k - 1)) then return false
  return true

/-- A ragged int32 array: the flat ids and the `n + 1` offsets. -/
structure Ragged where
  flat : ByteArray
  off : ByteArray
  deriving Inhabited

namespace Ragged

/-- The number of entries. -/
def n (r : Ragged) : Nat := count64 r.off - 1

/-- `[off[k], off[k+1])`, when in range. -/
def bounds (r : Ragged) (k : Nat) : Option (Nat × Nat) :=
  if 8 * (k + 2) ≤ r.off.size then
    let a := nat64 r.off k
    let e := nat64 r.off (k + 1)
    if a ≤ e ∧ 4 * e ≤ r.flat.size then some (a, e) else none
  else none

/-- Entry `k`: `flat[off[k] : off[k+1]]` (`none` past the end or on a malformed offset). -/
def get? (r : Ragged) (k : Nat) : Option (Array Int) := do
  let (a, e) ← r.bounds k
  let mut out : Array Int := Array.mkEmpty (e - a)
  for j in [a:e] do out := out.push (int32 r.flat j)
  return out

/-- Entry `k`'s length. -/
def len? (r : Ragged) (k : Nat) : Option Nat := (fun (a, e) => e - a) <$> r.bounds k

/-- Read `<dir>/<name>.i32` and `<dir>/<name>.off`. -/
def read (dir : System.FilePath) (name : String) : IO Ragged := do
  pure { flat := ← IO.FS.readBinFile (dir / s!"{name}.i32"), off := ← IO.FS.readBinFile (dir / s!"{name}.off") }

end Ragged

/-- Chunk a flat list into `w`-tuples (`segs`, `*_links` quadruples, `spans` pairs). -/
def chunks (xs : Array Int) (w : Nat) : Array (Array Int) := Id.run do
  let mut out : Array (Array Int) := #[]
  let mut k := 0
  while k + w ≤ xs.size do
    out := out.push (xs.extract k (k + w))
    k := k + w
  return out

end Explore.View
