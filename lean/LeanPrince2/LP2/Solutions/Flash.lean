import LP2.Model.Bit
import LP2.Pressure.Geometry
/-!
# LP2.Solutions.Flash — one solution: a single FlashAttention launch

The plan: allocate `O Q K V`, upload `Q K V`, launch the flash stem of the head width, download `O`. One launch,
no intermediate buffers; the online softmax keeps `S` and `P` in registers and shared memory.
-/

namespace LP2.Solutions.Flash
open LP2.Ptx LP2.Pressure

/-- The stem, block and dynamic shared memory for a head width. -/
def stemFor (d : Nat) (variant : String := "") : Option (String × Nat × Nat) :=
  if d == 64 && variant == "b" then some ("flash_d64b", 64, 32000)
  else if d == 64 then some ("flash_d64", 128, 69632)
  else if d == 128 then some ("flash_d128", 128, 78336)
  else none

def plan (g : Geometry) (q k v : Array UInt32) (m : Meas) (variant : String := "") : Option (List Input) := do
  let (stem, block, dyn) ← stemFor g.d variant
  let kern ← Hashes.kernel? stem
  let qb := 4 * g.BH * g.n * g.d
  let kb := 4 * g.BH * g.s * g.d
  pure [.alloc 0 qb, .alloc 1 qb, .alloc 2 kb, .alloc 3 kb,
    .upload 1 q, .upload 2 k, .upload 3 v,
    .launch kern ⟨g.BH, g.n / 64, 1⟩ ⟨block, 1, 1⟩ dyn
      [.buf 0, .buf 1, .buf 2, .buf 3, .f32 g.sc, .u32 (if g.causal then 1 else 0), .u32 g.n.toUInt32, .u32 g.s.toUInt32] m,
    .download 0]

end LP2.Solutions.Flash
