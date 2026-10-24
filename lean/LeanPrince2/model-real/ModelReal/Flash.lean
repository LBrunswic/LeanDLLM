import ModelReal.Pressure
/-!
# ModelReal.Flash — the flash solution meets the accuracy half of the pressure

`flash_rel_le` bounds one flash output by `4·vmax·flashRel32 T Bc tn L E D + atolFlash`. Here that bound is shown
to be at most the pressure's `εacc` for the three certified tile geometries (`Bc ≥ 16`, `tn ≤ 8`, `L ≤ 3`), so a
flash launch resolves the accuracy half for every row and column.
-/

namespace ModelReal.Flash
open LeanPTX LeanPTX.Ptx LeanPTX.Ptx.Examples LeanPTX.Pipe LeanPTX.Flash
open LeanPTXReal LeanPTXReal.FlashE2E LeanPTXReal.FlashAcc ModelReal ModelReal.StdModel

/-- `flashRel32` at a tiling of `s` keys is at most `ρ s`. -/
theorem flashRel32_le_ρ (T Bc tn L s : ℕ) (E D : ℝ) (hTBc : T * Bc ≤ s) (hBc : 16 ≤ Bc) (htn : tn ≤ 8) (hL : L ≤ 3)
    (hs : ((2 * s + 8 : ℕ) : ℝ) * u32 ≤ 1 / 2) (hE : 0 ≤ E) (hD : 0 ≤ D) :
    flashRel32 T Bc tn L E D ≤ ρ s E D := by
  unfold flashRel32 ρ
  have hT : T ≤ s := le_trans (Nat.le_mul_of_pos_right T (by omega)) hTBc
  have h1 : T * (Bc + 1) ≤ 2 * s + 2 := by
    calc T * (Bc + 1) = T * Bc + T := Nat.mul_succ T Bc
      _ ≤ s + s := Nat.add_le_add hTBc hT
      _ ≤ 2 * s + 2 := by omega
  have h2 : L + T * (tn + 1) ≤ 2 * s + 8 := by
    have h9 : T * (tn + 1) ≤ T * 9 := Nat.mul_le_mul_left T (by omega)
    have h16 : T * 16 ≤ s := le_trans (Nat.mul_le_mul_left T hBc) hTBc
    calc L + T * (tn + 1) ≤ 3 + T * 9 := Nat.add_le_add hL h9
      _ ≤ 2 * s + 8 := by omega
  have hs2 : ((2 * s + 2 : ℕ) : ℝ) * u32 ≤ 1 / 2 := by
    refine le_trans ?_ hs
    have : ((2 * s + 2 : ℕ) : ℝ) ≤ (2 * s + 8 : ℕ) := by exact_mod_cast (by omega : 2 * s + 2 ≤ 2 * s + 8)
    have hu : 0 ≤ u32 := by unfold u32; positivity
    nlinarith
  have g1 := gamma_mono h1 hs2
  have g2 := gamma_mono h2 hs
  have hTr : (T : ℝ) ≤ s := by exact_mod_cast hT
  have hu : 0 ≤ u32 := by unfold u32; positivity
  have hex : 0 ≤ expRel32 := by unfold expRel32 u32; positivity
  have hη : 0 ≤ η := by unfold η; positivity
  have : (T : ℝ) * expRel32 ≤ s * expRel32 := by nlinarith
  have : (T : ℝ) * (2 : ℝ) ^ (-150 : ℤ) ≤ s * η := by unfold η; exact mul_le_mul_of_nonneg_right hTr (by positivity)
  nlinarith

end ModelReal.Flash

namespace ModelReal.Flash
open LeanPTX LeanPTX.Ptx LeanPTX.Ptx.Examples LeanPTX.Pipe LeanPTX.Flash
open LeanPTXReal LeanPTXReal.FlashE2E LeanPTXReal.FlashAcc ModelReal ModelReal.StdModel

/-- `φ0^T ≤ 3` for `T ≤ 2^20`: `φ0 = 1 + ε0 + η0 ≤ 1 + 2⁻²²`. -/
theorem φ0_pow_le (T : ℕ) (hT : T ≤ 2 ^ 20) : φ0 ^ T ≤ 3 := by
  have hφ : φ0 ≤ 1 + 2 ^ (-22 : ℤ) := by
    unfold φ0 SMPert.ε0 SMPert.η0
    have : (2 : ℝ) ^ (-149 : ℤ) ≤ 2 ^ (-23 : ℤ) := by
      apply zpow_le_zpow_right₀ (by norm_num) (by norm_num)
    have : (6 / 5 : ℝ) * 2 ^ (-23 : ℤ) + 6 / 5 * 2 ^ (-149 : ℤ) ≤ 2 ^ (-22 : ℤ) := by
      have h : (2 : ℝ) ^ (-22 : ℤ) = 2 * 2 ^ (-23 : ℤ) := by
        rw [show (-22 : ℤ) = -23 + 1 by norm_num, zpow_add₀ (by norm_num : (2 : ℝ) ≠ 0)]; ring
      rw [h]; linarith
    linarith
  have h0 : 0 ≤ φ0 := by unfold φ0 SMPert.ε0 SMPert.η0; positivity
  calc φ0 ^ T ≤ (1 + 2 ^ (-22 : ℤ)) ^ T := pow_le_pow_left₀ h0 hφ T
    _ ≤ Real.exp (T * 2 ^ (-22 : ℤ)) := by
        rw [Real.exp_nat_mul]
        exact pow_le_pow_left₀ (by positivity) (Real.add_one_le_exp _ |>.trans_eq' (by ring)) T
    _ ≤ Real.exp 1 := by
        apply Real.exp_le_exp.2
        have : (T : ℝ) ≤ 2 ^ 20 := by exact_mod_cast hT
        have h : (2 : ℝ) ^ (-22 : ℤ) = 1 / 2 ^ 22 := by rw [zpow_neg, one_div]; norm_num
        rw [h]
        nlinarith
    _ ≤ 3 := by have := Real.exp_one_lt_d9; linarith

/-- `atolFlash` at a tiling of `s` keys is at most `α s vmax`, for `E ≤ 1`, `T ≤ 2^20`, `L ≤ 3`. -/
theorem atolFlash_le_α (T Bc L s : ℕ) (E vmax : ℝ) (hTBc : T * Bc ≤ s) (hBc : 1 ≤ Bc) (hT20 : T ≤ 2 ^ 20) (hL : L ≤ 3)
    (hE0 : 0 ≤ E) (hE1 : E ≤ 1) (hv : 0 ≤ vmax) : atolFlash T Bc L E vmax ≤ α s vmax := by
  unfold atolFlash α
  rw [show νF T = T * SMPert.η0 * φ0 ^ T from rfl, show Cc T = 2 ^ (-126 : ℤ) * φ0 ^ T from rfl]
  have hφ := φ0_pow_le T hT20
  have hφ0 : 0 ≤ φ0 ^ T := by unfold φ0 SMPert.ε0 SMPert.η0; positivity
  have hexpE : Real.exp E ≤ 3 := by
    have := Real.exp_one_lt_d9
    have := Real.exp_le_exp.2 hE1
    linarith
  have hexp0 : 0 < Real.exp E := Real.exp_pos _
  have h2L : (2 : ℝ) ^ L ≤ 8 := by
    calc (2 : ℝ) ^ L ≤ 2 ^ 3 := pow_le_pow_right₀ (by norm_num) hL
      _ = 8 := by norm_num
  have hT : (T : ℝ) ≤ s := by
    have : T ≤ s := le_trans (Nat.le_mul_of_pos_right T hBc) hTBc
    exact_mod_cast this
  have hTBc' : (T : ℝ) * Bc ≤ s := by exact_mod_cast hTBc
  have hη0 : SMPert.η0 ≤ 2 ^ (-148 : ℤ) := by
    unfold SMPert.η0
    have h : (2 : ℝ) ^ (-148 : ℤ) = 2 * 2 ^ (-149 : ℤ) := by
      rw [show (-148 : ℤ) = -149 + 1 by norm_num, zpow_add₀ (by norm_num : (2 : ℝ) ≠ 0)]; ring
    rw [h]
    have : (0 : ℝ) ≤ 2 ^ (-149 : ℤ) := by positivity
    linarith
  have hη0' : 0 ≤ SMPert.η0 := by unfold SMPert.η0; positivity
  have hs0 : (0 : ℝ) ≤ s := by positivity
  -- the two products, bounded crudely
  have hA : (T : ℝ) * SMPert.η0 * φ0 ^ T * (2 * (T * Bc) * vmax) ≤ 2 ^ (-100 : ℤ) * (vmax * (s + 1) ^ 2) / 27 := by
    have h1 : (T : ℝ) * SMPert.η0 * φ0 ^ T ≤ s * 2 ^ (-148 : ℤ) * 3 := by
      have := mul_le_mul hT hη0 hη0' hs0
      nlinarith [this, hφ, hφ0, mul_nonneg hs0 (by positivity : (0:ℝ) ≤ 2 ^ (-148 : ℤ))]
    have h2 : 2 * ((T : ℝ) * Bc) * vmax ≤ 2 * s * vmax := by nlinarith
    have hp : (2 : ℝ) ^ (-148 : ℤ) * 6 * 27 ≤ 2 ^ (-100 : ℤ) := by
      have : (2 : ℝ) ^ (-148 : ℤ) * 2 ^ 48 = 2 ^ (-100 : ℤ) := by
        rw [show (2 : ℝ) ^ 48 = (2 : ℝ) ^ (48 : ℤ) by norm_cast, ← zpow_add₀ (by norm_num : (2 : ℝ) ≠ 0)]; norm_num
      nlinarith [this, (by positivity : (0 : ℝ) ≤ 2 ^ (-148 : ℤ))]
    have hss : (s : ℝ) * s ≤ (s + 1) ^ 2 := by nlinarith
    calc (T : ℝ) * SMPert.η0 * φ0 ^ T * (2 * (T * Bc) * vmax)
        ≤ (s * 2 ^ (-148 : ℤ) * 3) * (2 * s * vmax) := by
          apply mul_le_mul h1 h2 (by positivity) (by positivity)
      _ = 2 ^ (-148 : ℤ) * 6 * (s * s * vmax) := by ring
      _ ≤ 2 ^ (-100 : ℤ) / 27 * ((s + 1) ^ 2 * vmax) := by
          have : (2 : ℝ) ^ (-148 : ℤ) * 6 ≤ 2 ^ (-100 : ℤ) / 27 := by linarith
          have hv2 : (s : ℝ) * s * vmax ≤ (s + 1) ^ 2 * vmax := mul_le_mul_of_nonneg_right hss hv
          calc (2 : ℝ) ^ (-148 : ℤ) * 6 * (s * s * vmax) ≤ 2 ^ (-100 : ℤ) / 27 * (s * s * vmax) :=
                mul_le_mul_of_nonneg_right this (by positivity)
            _ ≤ 2 ^ (-100 : ℤ) / 27 * ((s + 1) ^ 2 * vmax) := mul_le_mul_of_nonneg_left hv2 (by positivity)
      _ = 2 ^ (-100 : ℤ) * (vmax * (s + 1) ^ 2) / 27 := by ring
  have hB : (1 + (2 : ℝ) ^ L * vmax) * (2 ^ (-126 : ℤ) * φ0 ^ T) ≤ 2 ^ (-100 : ℤ) * (1 + vmax * (s + 1) ^ 2) / 27 := by
    have h1 : (1 + (2 : ℝ) ^ L * vmax) ≤ 8 * (1 + vmax * (s + 1) ^ 2) := by
      have : (1 : ℝ) ≤ (s + 1) ^ 2 := by nlinarith
      nlinarith [mul_le_mul_of_nonneg_right h2L hv]
    have h2 : (2 : ℝ) ^ (-126 : ℤ) * φ0 ^ T ≤ 2 ^ (-126 : ℤ) * 3 := mul_le_mul_of_nonneg_left hφ (by positivity)
    have hp : (2 : ℝ) ^ (-126 : ℤ) * 3 * 8 * 27 ≤ 2 ^ (-100 : ℤ) := by
      have : (2 : ℝ) ^ (-126 : ℤ) * 2 ^ 26 = 2 ^ (-100 : ℤ) := by
        rw [show (2 : ℝ) ^ 26 = (2 : ℝ) ^ (26 : ℤ) by norm_cast, ← zpow_add₀ (by norm_num : (2 : ℝ) ≠ 0)]; norm_num
      nlinarith [this, (by positivity : (0 : ℝ) ≤ 2 ^ (-126 : ℤ))]
    calc (1 + (2 : ℝ) ^ L * vmax) * (2 ^ (-126 : ℤ) * φ0 ^ T)
        ≤ (8 * (1 + vmax * (s + 1) ^ 2)) * (2 ^ (-126 : ℤ) * 3) := by
          apply mul_le_mul h1 h2 (by positivity) (by positivity)
      _ ≤ 2 ^ (-100 : ℤ) * (1 + vmax * (s + 1) ^ 2) / 27 := by nlinarith [(by positivity : (0 : ℝ) ≤ 1 + vmax * (s + 1) ^ 2)]
  have hfloor : (2 : ℝ) ^ (-150 : ℤ) ≤ 2 ^ (-100 : ℤ) * (1 + vmax * (s + 1) ^ 2) / 3 := by
    have : (2 : ℝ) ^ (-150 : ℤ) ≤ 2 ^ (-100 : ℤ) := zpow_le_zpow_right₀ (by norm_num) (by norm_num)
    have : (1 : ℝ) ≤ 1 + vmax * (s + 1) ^ 2 := by nlinarith
    nlinarith [(by positivity : (0 : ℝ) ≤ 2 ^ (-100 : ℤ))]
  have h0 : (0 : ℝ) ≤ 2 ^ (-100 : ℤ) := by positivity
  have hle : vmax * (s + 1) ^ 2 ≤ 1 + vmax * (s + 1) ^ 2 := by linarith
  have hmono : (2 : ℝ) ^ (-100 : ℤ) * (vmax * (s + 1) ^ 2) ≤ 2 ^ (-100 : ℤ) * (1 + vmax * (s + 1) ^ 2) :=
    mul_le_mul_of_nonneg_left hle h0
  have hA' : (T : ℝ) * SMPert.η0 * φ0 ^ T * (2 * (T * Bc) * vmax) ≤ 2 ^ (-100 : ℤ) * (1 + vmax * (s + 1) ^ 2) / 27 :=
    hA.trans (div_le_div_of_nonneg_right hmono (by norm_num))
  have hAB := add_le_add hA' hB
  have hTnn : (0 : ℝ) ≤ T := Nat.cast_nonneg T
  have hBcnn : (0 : ℝ) ≤ Bc := Nat.cast_nonneg Bc
  have h2Lnn : (0 : ℝ) ≤ 2 ^ L := pow_nonneg (by norm_num) L
  have h126 : (0 : ℝ) ≤ 2 ^ (-126 : ℤ) := zpow_nonneg (by norm_num) _
  have hAnn : 0 ≤ (T : ℝ) * SMPert.η0 * φ0 ^ T * (2 * (T * Bc) * vmax) :=
    mul_nonneg (mul_nonneg (mul_nonneg hTnn hη0') hφ0)
      (mul_nonneg (mul_nonneg (by norm_num) (mul_nonneg hTnn hBcnn)) hv)
  have hBnn : 0 ≤ (1 + (2 : ℝ) ^ L * vmax) * (2 ^ (-126 : ℤ) * φ0 ^ T) :=
    mul_nonneg (add_nonneg zero_le_one (mul_nonneg h2Lnn hv)) (mul_nonneg h126 hφ0)
  have hSnn := add_nonneg hAnn hBnn
  have h3 : (0 : ℝ) ≤ 3 := by norm_num
  have step1 : 3 * (Real.exp E * ((T : ℝ) * SMPert.η0 * φ0 ^ T * (2 * (T * Bc) * vmax) + (1 + 2 ^ L * vmax) * (2 ^ (-126 : ℤ) * φ0 ^ T))) + 2 ^ (-150 : ℤ)
      ≤ 3 * (3 * ((T : ℝ) * SMPert.η0 * φ0 ^ T * (2 * (T * Bc) * vmax) + (1 + 2 ^ L * vmax) * (2 ^ (-126 : ℤ) * φ0 ^ T))) + 2 ^ (-150 : ℤ) :=
    add_le_add (mul_le_mul_of_nonneg_left (mul_le_mul_of_nonneg_right hexpE hSnn) h3) (le_refl _)
  have step2 : 3 * (3 * ((T : ℝ) * SMPert.η0 * φ0 ^ T * (2 * (T * Bc) * vmax) + (1 + 2 ^ L * vmax) * (2 ^ (-126 : ℤ) * φ0 ^ T))) + 2 ^ (-150 : ℤ)
      ≤ 3 * (3 * (2 ^ (-100 : ℤ) * (1 + vmax * (s + 1) ^ 2) / 27 + 2 ^ (-100 : ℤ) * (1 + vmax * (s + 1) ^ 2) / 27)) +
          2 ^ (-100 : ℤ) * (1 + vmax * (s + 1) ^ 2) / 3 :=
    add_le_add (mul_le_mul_of_nonneg_left (mul_le_mul_of_nonneg_left hAB h3) h3) hfloor
  have step3 : 3 * (3 * ((2 : ℝ) ^ (-100 : ℤ) * (1 + vmax * (s + 1) ^ 2) / 27 + 2 ^ (-100 : ℤ) * (1 + vmax * (s + 1) ^ 2) / 27)) +
          2 ^ (-100 : ℤ) * (1 + vmax * (s + 1) ^ 2) / 3 = 2 ^ (-100 : ℤ) * (1 + vmax * (s + 1) ^ 2) := by ring
  exact (step1.trans step2).trans_eq step3

set_option maxRecDepth 4000 in
/-- **The flash solution meets the accuracy half.** Under LeanPTXReal's data hypotheses and the first-order side
conditions, with the stem's tile geometry (`Bc ≥ 16`, `tn ≤ 8`, `L ≤ 3`, `T ≤ 2^20`), `E ≤ 1`, and the sequence
short enough for the standard model (`(2s + 8) u ≤ 1/2`), every output of `flashAt` is finite and within `εacc` of
textbook attention. -/
theorem meets (g : FGeo) (fd : FDims) (dm : Dims) (sc' : Float32) (cz : BitVec 32) (Q' K' V' : Nat → Float32)
    (hB : g.Bc = g.W * g.tn) (hBr : 0 < g.Br) (hBc : 0 < g.Bc) (hnk : fd.nk % g.Bc = 0)
    (hds : dm.s1.toNat = fd.nk) (hdd : dm.d.toNat = fd.d) (hdv : dm.dv.toNat = fd.dv)
    (hD : Attn.Data dm sc' Q' K' V') (scoreAbs span vmax : ℝ)
    (hE : ∀ i < dm.n.toNat, ∀ k < dm.s1.toNat,
      |fval (F32.ofFloat32 sc')| *
        (((1 + (2 : ℝ) ^ (-24 : ℤ)) ^ dm.d.toNat - 1) * (Attn.scoreAbs dm Q' K' i k + 2 ^ (-126 : ℤ)) +
          2 ^ (-24 : ℤ) * ((1 + (2 : ℝ) ^ (-24 : ℤ)) ^ dm.d.toNat * (Attn.scoreAbs dm Q' K' i k + 1))) +
        2 ^ (-150 : ℤ) ≤ scoreAbs * (gamma32 dm.d.toNat + 2 * u32))
    (hspan : Span dm sc' cz Q' K' span)
    (hv : ∀ cl < dm.dv.toNat, ∀ p < dm.s1.toNat, |fval (F32.ofFloat32 (V' (p * dm.dv.toNat + cl)))| ≤ vmax)
    (hBc16 : 16 ≤ g.Bc) (htn : g.tn ≤ 8) (hL : g.L ≤ 3) (hs20 : fd.nk ≤ 2 ^ 20)
    (hsu : ((2 * dm.s1.toNat + 8 : ℕ) : ℝ) * u32 ≤ 1 / 2) (hdu : (dm.d.toNat : ℝ) * u32 ≤ 1 / 2)
    (hE1 : scoreAbs * (gamma32 dm.d.toNat + 2 * u32) ≤ 1) (hsc0 : 0 ≤ scoreAbs) (hspan0 : 0 ≤ span) (hv0 : 0 ≤ vmax)
    (side : ∀ i < dm.n.toNat, ∀ cl < dm.dv.toNat,
      let T := nT g fd (cz != 0) i
      let E := scoreAbs * (gamma32 dm.d.toNat + 2 * u32)
      (T * (g.Bc + 1) : ℕ) * u32 ≤ 1 / 2 ∧ (g.L + T * (g.tn + 1) : ℕ) * u32 ≤ 1 / 2 ∧
      flashRel32 T g.Bc g.tn g.L E span ≤ 1 / 8 ∧
      Real.exp E * (νF T * (T * g.Bc) + 2 ^ g.L * Cc T) ≤ 1 / 4 ∧
      Real.exp E * (νF T * (T * g.Bc * vmax) + Cc T) ≤ 1 ∧ vmax ≤ 2 ^ 120 ∧
      (1 + uR) ^ (T * (g.Bc + 1)) * (φ0 ^ T * (φ0 * ∑ p ∈ Finset.range (T * g.Bc), |fval (F32.ofFloat32 (V' (p * dm.dv.toNat + cl)))|) +
        2 ^ (-126 : ℤ) * φ0 ^ T) ≤ 2 ^ 127 ∧
      (1 + uR) ^ (g.L + T * (g.tn + 1)) * (φ0 ^ (T + 1) * (T * g.Bc) + 2 ^ g.L * Cc T) ≤ 2 ^ 127) :
    AccuracyGoal dm sc' (cz != 0) Q' K' V' (scoreAbs * (gamma32 dm.d.toNat + 2 * u32)) span vmax
      (fun i cl => flashAt g fd (F32.ofFloat32 sc') (cz != 0) (fun e => F32.ofFloat32 (Q' e))
        (fun e => F32.ofFloat32 (K' e)) (fun e => F32.ofFloat32 (V' e)) i cl) := by
  intro i hi cl hcl
  obtain ⟨hko, hkl, hx, hβ, hα, hvm, hbo, hbl⟩ := side i hi cl hcl
  have h := flash_rel_le g fd dm sc' cz Q' K' V' hB hBr hBc hnk hds hdd hdv hD scoreAbs span vmax hE hspan i cl hi hcl
    (hv cl hcl) hko hkl hx hβ hα hvm hbo hbl
  refine ⟨h.1, le_trans h.2 ?_⟩
  unfold εacc
  have hTBc : nT g fd (cz != 0) i * g.Bc ≤ dm.s1.toNat := by rw [hds]; exact nT_mul_le g fd (cz != 0) i
  have hT20 : nT g fd (cz != 0) i ≤ 2 ^ 20 := by
    have := nT_mul_le g fd (cz != 0) i
    have hBcpos : 1 ≤ g.Bc := hBc
    calc nT g fd (cz != 0) i ≤ nT g fd (cz != 0) i * g.Bc := Nat.le_mul_of_pos_right _ hBc
      _ ≤ fd.nk := this
      _ ≤ 2 ^ 20 := hs20
  have hE0 : 0 ≤ scoreAbs * (gamma32 dm.d.toNat + 2 * u32) := by
    have hg : 0 ≤ gamma32 dm.d.toNat := by
      unfold gamma32
      exact div_nonneg (by unfold u32; positivity) (by linarith)
    have : 0 ≤ u32 := by unfold u32; positivity
    exact mul_nonneg hsc0 (by linarith)
  have h1 := flashRel32_le_ρ (nT g fd (cz != 0) i) g.Bc g.tn g.L dm.s1.toNat _ span hTBc hBc16 htn hL hsu hE0 hspan0
  have h2 := atolFlash_le_α (nT g fd (cz != 0) i) g.Bc g.L dm.s1.toNat _ vmax hTBc hBc hT20 hL hE0 hE1 hv0
  have := mul_le_mul_of_nonneg_left h1 (by positivity : (0 : ℝ) ≤ 4 * vmax)
  linarith

end ModelReal.Flash
