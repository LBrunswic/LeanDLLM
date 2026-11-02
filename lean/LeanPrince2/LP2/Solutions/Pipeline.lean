import LP2.Model.Bit
import LP2.Pressure.Geometry
/-!
# LP2.Solutions.Pipeline — the other solution: matmulNT, scale, row softmax, matmul

Four launches of four certified kernels, with the scores `S`, the scaled scores `S2` and the probabilities `P`
materialised in global memory: `S = Q Kᵀ` (`matmulNT_fma`, the fma dot), `S2 = sc · S` (`scale`), `P = rowsoftmax
S2` (`row_softmax`, masked when causal), `O = P V` (`matmul_fma`). This is LeanPTX's `attention_pipe_fma`
pipeline, whose composed bits are `attnFF` and whose ℝ accuracy is `attention_pipe_fma_accuracy`. One head.
-/

namespace LP2.Solutions.Pipeline
open LP2.Ptx LP2.Pressure

def plan (g : Geometry) (q k v : Array UInt32) (m : Meas) : Option (List Input) := do
  guard (g.BH == 1)
  let kNT ← Hashes.kernel? "matmulNT_fma"
  let kSc ← Hashes.kernel? "scale"
  let kSm ← Hashes.kernel? "row_softmax"
  let kMM ← Hashes.kernel? "matmul_fma"
  let n := g.n; let s := g.s; let d := g.d
  let ceil (a b : Nat) := (a + b - 1) / b
  pure [.alloc 0 (4 * n * d), .alloc 1 (4 * s * d), .alloc 2 (4 * s * d),
    .alloc 3 (4 * n * s), .alloc 4 (4 * n * s), .alloc 5 (4 * n * s), .alloc 6 (4 * n * d),
    .upload 0 q, .upload 1 k, .upload 2 v,
    .launch kNT ⟨ceil s 256, n, 1⟩ ⟨256, 1, 1⟩ 0 [.buf 3, .buf 0, .buf 1, .u32 d.toUInt32, .u32 s.toUInt32] m,
    .launch kSc ⟨ceil (n * s) 256, 1, 1⟩ ⟨256, 1, 1⟩ 0 [.buf 4, .buf 3, .f32 g.sc, .u32 (n * s).toUInt32] m,
    .launch kSm ⟨ceil n 128, 1, 1⟩ ⟨128, 1, 1⟩ 0 [.buf 5, .buf 4, .u32 s.toUInt32, .u32 n.toUInt32, .u32 (if g.causal then 1 else 0)] m,
    .launch kMM ⟨ceil d 256, n, 1⟩ ⟨256, 1, 1⟩ 0 [.buf 6, .buf 5, .buf 2, .u32 s.toUInt32, .u32 d.toUInt32] m,
    .download 6]

end LP2.Solutions.Pipeline
