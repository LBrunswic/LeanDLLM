import LeanPTXReal.FlashE2E
import LeanPTXReal.Transfer
import LeanPTXReal.Dot
/-!
# ModelReal.StdModel — binary32 in the Boldo–Melquiond standard model, as LeanPTXReal proves it

Flocq's vocabulary (Boldo & Melquiond, *Computer Arithmetic and Formal Proofs*): a floating-point format is a
precision and a minimal exponent, here `binary32 = FLT(prec 24, emin −149)`; a rounding is a function ℝ → ℝ onto the
format, here round-to-nearest-even, `RN32`; a correctly rounded operation returns the rounding of the exact real
result; the standard model then says `fl(x ∘ y) = (x ∘ y)(1 + δ) + ε` with `|δ| ≤ u`, the unit roundoff
`u = 2⁻²⁴`, and `|ε|` below the subnormal floor; reductions of length `k` carry `γ_k = k u / (1 − k u)`.

LeanPTXReal states exactly this for the scalar operators the certified kernels use. This module names the pieces
the pressure's tolerance is built from, with their theorems; it proves nothing new about floating point. The three
pointers `fma_one_rounding`, `exp_bound`, `dot_bound` are LeanPTXReal's theorems under the names the report uses.
-/

set_option linter.defProp false

namespace ModelReal.StdModel
open LeanPTXReal LeanPTXReal.FlashE2E

/-- The unit roundoff of binary32 under round-to-nearest: `u = 2⁻²⁴`. -/
noncomputable def u : ℝ := 2 ^ (-24 : ℤ)

/-- The absolute floor: half an ulp of the smallest subnormal, `2⁻¹⁵⁰`. -/
noncomputable def η : ℝ := 2 ^ (-150 : ℤ)

theorem u_eq_u32 : u = u32 := rfl
theorem u_eq_uR : u = uR := rfl

/-- **Correct rounding, relative form** (`RN32_rel_normal`): on the normal range the rounding error is at most
`u` relative. `RN32` is round-to-nearest-even onto binary32 (`Round.lean`). -/
theorem round_rel (x : ℝ) (hx : 2 ^ (-126 : ℤ) ≤ |x|) : |RN32 x - x| ≤ u * |x| := RN32_rel_normal x hx

/-- **The fused multiply-add is one correct rounding** (X2, `fma_correct`): for finite operands without overflow,
`fma a b c = RN32 (a·b + c)`. This is why the dot products carry `γ_k` and not `γ_{2k}`. -/
def fma_one_rounding := @LeanPTXReal.fma_correct

/-- **The exponential** (X1, `exp32F_rel`): `|exp32 x − exp x| ≤ 6/5 · (2⁻²³ · exp x + 2⁻¹⁴⁹)`, that is
`expRel32 = 12/5 · u` relative, proved from `exp32`'s definition, not assumed. -/
def exp_bound := @LeanPTXReal.exp32F_rel

/-- **A dot product of length `k` by fma** (`fma_dot_error_gamma`): within `γ_k (Σ|a_p b_p| + 2⁻¹²⁶)` of the
exact sum, finite, under the no-overflow condition. -/
def dot_bound := @LeanPTXReal.fma_dot_error_gamma

/-- `γ_k = k u / (1 − k u)`, the standard model's constant for `k` rounded operations in sequence. -/
theorem gamma_def (k : ℕ) : gamma32 k = k * u32 / (1 - k * u32) := rfl

/-- `γ_k ≤ 2 k u` when `k u ≤ 1/2`. -/
theorem gamma_le (k : ℕ) (hk : (k : ℝ) * u32 ≤ 1 / 2) : gamma32 k ≤ 2 * (k * u32) := by
  unfold gamma32
  have h0 : 0 ≤ (k : ℝ) * u32 := by unfold u32; positivity
  rw [div_le_iff₀ (by linarith)]
  nlinarith

/-- `γ` is monotone in the length while `k u ≤ 1/2`. -/
theorem gamma_mono {k k' : ℕ} (hkk : k ≤ k') (hk' : (k' : ℝ) * u32 ≤ 1 / 2) : gamma32 k ≤ gamma32 k' := by
  unfold gamma32
  have hu : 0 < u32 := by unfold u32; positivity
  have hle : (k : ℝ) * u32 ≤ k' * u32 := by
    have : (k : ℝ) ≤ k' := by exact_mod_cast hkk
    nlinarith
  have h0 : 0 ≤ (k : ℝ) * u32 := by positivity
  have hd : 0 < 1 - (k' : ℝ) * u32 := by linarith
  have hd' : 0 < 1 - (k : ℝ) * u32 := by linarith
  rw [div_le_div_iff₀ hd' hd]
  nlinarith

end ModelReal.StdModel
