import ModelReal.Pressure
/-!
# ModelReal.Attention — the ℝ meaning of the bit model's launch value

The bit model (`LP2.Model.Bit`) says a launch writes `flashAtB`, LeanPTX's bit-level FlashAttention. This package
says what those bits mean over the reals: each output is within a stated bound of textbook masked-softmax
attention, under LeanPTXReal's data hypotheses. Nothing here is proved anew about floating point: the bound is
`LeanPTXReal.FlashE2E.flash_rel_le`, restated in the vocabulary of the model. Mathlib enters only here.

The inputs are taken as `Nat → Float32` (the values uploaded, head by head), as LeanPTXReal states them; the bit
model reads the same words as `F32` bits, and `F32.ofFloat32` is `toBits` then `toBitVec`, definitionally.
-/

namespace ModelReal
open LeanPTX LeanPTX.Ptx LeanPTX.Ptx.Sem LeanPTX.Ptx.Examples LeanPTX.Pipe LeanPTX.Flash
open LeanPTXReal LeanPTXReal.FlashE2E LeanPTXReal.FlashAcc ModelReal.StdModel

/-- The bound of one output: the first-order relative term times `4·vmax`, plus the absolute floor. `T` is the number
of key tiles row `i` folds (the causal skip included). -/
noncomputable def bound (g : FGeo) (fd : FDims) (causal : Bool) (i : ℕ) (E span vmax : ℝ) : ℝ :=
  4 * vmax * flashRel32 (nT g fd causal i) g.Bc g.tn g.L E span + atolFlash (nT g fd causal i) g.Bc g.L E vmax

/-- **The ℝ meaning of a launch, one head.** Under LeanPTXReal's data hypotheses (finite inputs, no overflow, a
score-error budget `E`, a score span, a value bound `vmax`) and its side conditions, the bits the kernel computes at
`(i, cl)` are finite and within `bound` of textbook attention. This is `flash_rel_le` with the model's names. -/
theorem flashAt_real (g : FGeo) (fd : FDims) (dm : Dims) (sc' : Float32) (cz : BitVec 32) (Q' K' V' : Nat → Float32)
    (hB : g.Bc = g.W * g.tn) (hBr : 0 < g.Br) (hBc : 0 < g.Bc) (hnk : fd.nk % g.Bc = 0)
    (hds : dm.s1.toNat = fd.nk) (hdd : dm.d.toNat = fd.d) (hdv : dm.dv.toNat = fd.dv)
    (hD : Attn.Data dm sc' Q' K' V') (scoreAbs span vmax : ℝ)
    (hE : ∀ i < dm.n.toNat, ∀ k < dm.s1.toNat,
      |fval (F32.ofFloat32 sc')| *
        (((1 + (2 : ℝ) ^ (-24 : ℤ)) ^ dm.d.toNat - 1) * (Attn.scoreAbs dm Q' K' i k + 2 ^ (-126 : ℤ)) +
          2 ^ (-24 : ℤ) * ((1 + (2 : ℝ) ^ (-24 : ℤ)) ^ dm.d.toNat * (Attn.scoreAbs dm Q' K' i k + 1))) +
        2 ^ (-150 : ℤ) ≤ scoreAbs * (gamma32 dm.d.toNat + 2 * u32))
    (hspan : Span dm sc' cz Q' K' span) (i cl : ℕ) (hi : i < dm.n.toNat) (hcl : cl < dm.dv.toNat)
    (hv : ∀ p < dm.s1.toNat, |fval (F32.ofFloat32 (V' (p * dm.dv.toNat + cl)))| ≤ vmax)
    (hko : (nT g fd (cz != 0) i * (g.Bc + 1) : ℕ) * u32 ≤ 1 / 2)
    (hkl : (g.L + nT g fd (cz != 0) i * (g.tn + 1) : ℕ) * u32 ≤ 1 / 2)
    (hx : flashRel32 (nT g fd (cz != 0) i) g.Bc g.tn g.L (scoreAbs * (gamma32 dm.d.toNat + 2 * u32)) span ≤ 1 / 8)
    (hβ : Real.exp (scoreAbs * (gamma32 dm.d.toNat + 2 * u32)) *
      (νF (nT g fd (cz != 0) i) * (nT g fd (cz != 0) i * g.Bc) + 2 ^ g.L * Cc (nT g fd (cz != 0) i)) ≤ 1 / 4)
    (hα : Real.exp (scoreAbs * (gamma32 dm.d.toNat + 2 * u32)) *
      (νF (nT g fd (cz != 0) i) * (nT g fd (cz != 0) i * g.Bc * vmax) + Cc (nT g fd (cz != 0) i)) ≤ 1)
    (hvm : vmax ≤ 2 ^ 120)
    (hbo : (1 + uR) ^ (nT g fd (cz != 0) i * (g.Bc + 1)) *
      (φ0 ^ nT g fd (cz != 0) i *
        (φ0 * ∑ p ∈ Finset.range (nT g fd (cz != 0) i * g.Bc), |fval (F32.ofFloat32 (V' (p * dm.dv.toNat + cl)))|) +
        2 ^ (-126 : ℤ) * φ0 ^ nT g fd (cz != 0) i) ≤ 2 ^ 127)
    (hbl : (1 + uR) ^ (g.L + nT g fd (cz != 0) i * (g.tn + 1)) *
      (φ0 ^ (nT g fd (cz != 0) i + 1) * (nT g fd (cz != 0) i * g.Bc) + 2 ^ g.L * Cc (nT g fd (cz != 0) i)) ≤ 2 ^ 127) :
    let o := flashAt g fd (F32.ofFloat32 sc') (cz != 0) (fun e => F32.ofFloat32 (Q' e)) (fun e => F32.ofFloat32 (K' e))
      (fun e => F32.ofFloat32 (V' e)) i cl
    ffin o ∧ |fval o - attnReal dm sc' (cz != 0) Q' K' V' i cl| ≤
      bound g fd (cz != 0) i (scoreAbs * (gamma32 dm.d.toNat + 2 * u32)) span vmax := by
  intro o
  have h := flash_rel_le g fd dm sc' cz Q' K' V' hB hBr hBc hnk hds hdd hdv hD scoreAbs span vmax hE hspan i cl hi hcl hv
  exact h hko hkl hx hβ hα hvm hbo hbl

/-- The batched form reads head `bh`'s slabs: `flashAtB` is `flashAt` on the shifted inputs, by definition. -/
theorem flashAtB_slab (g : FGeo) (fd : FDims) (sc : F32) (causal : Bool) (Q K V : Nat → F32) (bh i cl : ℕ) :
    flashAtB g fd sc causal Q K V bh i cl =
      flashAt g fd sc causal (fun e => Q (bh * fd.nq * fd.d + e)) (fun e => K (bh * fd.nk * fd.d + e))
        (fun e => V (bh * fd.nk * fd.dv + e)) i cl := rfl

/-- The bits the model reads are the real-valued view of the uploaded `Float32`, definitionally:
`F32.ofFloat32 x = x.toBits.toBitVec`. -/
theorem ofFloat32_toBits (x : Float32) : F32.ofFloat32 x = x.toBits.toBitVec := rfl

end ModelReal
