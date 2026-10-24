import ModelReal.StdModel
/-!
# ModelReal.Pressure — the attention objective over ℝ, with its tolerance in the standard model

Attention is the formula `O = softmax(sc · Q Kᵀ, masked) · V`. The pressure asks of an output `o : (i, cl) ↦ F32`
that every element be finite and within `εacc` of the formula over ℝ. The tolerance is a function of the sequence
length `s` and of three bounds on the data: `E`, the standard-model budget of one scaled score (what `γ_d` and two
roundings allow on `sc · Σ_e q_ie k_pe`); `D`, the span of the unmasked scores of a row; `vmax`, a bound on the
values. It is written with the standard model's constants only: `γ` for the reductions, `expRel32 = 12/5 u` for
the exponentials, `u` for the roundings, `η` for the floor. No kernel is named: a solution meets the pressure when
its own proven bound is at most `εacc`.
-/

namespace ModelReal
open LeanPTX LeanPTX.Ptx LeanPTX.Ptx.Examples LeanPTX.Pipe LeanPTX.Flash
open LeanPTXReal LeanPTXReal.FlashE2E ModelReal.StdModel

/-- **Textbook attention over ℝ**, row `i`, output column `cl`: `Σ_p softmax(z_i)_p · v_{p,cl}` with the masked
softmax and the exact scaled scores `z_ip = sc · Σ_e q_ie k_pe` (`SMPert.pi`, `Attn.z`). -/
noncomputable def attnReal (dm : Dims) (sc' : Float32) (causal : Bool) (Q' K' V' : Nat → Float32) (i cl : ℕ) : ℝ :=
  ∑ p : Fin dm.s1.toNat,
    SMPert.pi (SM.maskF causal i) (Attn.z dm sc' Q' K' i) dm.s1.toNat p.val *
      fval (F32.ofFloat32 (V' (p.val * dm.dv.toNat + cl)))

theorem attnReal_unfold (dm : Dims) (sc' : Float32) (causal : Bool) (Q' K' V' : Nat → Float32) (i cl : ℕ) :
    attnReal dm sc' causal Q' K' V' i cl =
      ∑ p : Fin dm.s1.toNat,
        ((if SM.maskF causal i p.val then Real.exp (Attn.z dm sc' Q' K' i p.val) else 0) /
          ∑ k ∈ Finset.range dm.s1.toNat, (if SM.maskF causal i k then Real.exp (Attn.z dm sc' Q' K' i k) else 0)) *
        fval (F32.ofFloat32 (V' (p.val * dm.dv.toNat + cl))) := rfl

theorem z_unfold (dm : Dims) (sc' : Float32) (Q' K' : Nat → Float32) (i p : ℕ) :
    Attn.z dm sc' Q' K' i p =
      fval (F32.ofFloat32 sc') *
        ∑ e : Fin dm.d.toNat,
          fval (F32.ofFloat32 (Q' (i * dm.d.toNat + e.val))) * fval (F32.ofFloat32 (K' (p * dm.d.toNat + e.val))) := rfl

/-- The relative part of the tolerance: two reductions of length at most `2s + 8` (the sums and the lane trees of
any tiling of `s` keys), at most `s` exponentials, the score budget, the span under rounding, `s` floors. -/
noncomputable def ρ (s : ℕ) (E D : ℝ) : ℝ :=
  gamma32 (2 * s + 2) + gamma32 (2 * s + 8) + 4 * (s * expRel32 + E + (D + 2 * E) * u32 + s * η)

/-- The absolute part: what the subnormal floors of `s²` products and sums can add. -/
noncomputable def α (s : ℕ) (vmax : ℝ) : ℝ := 2 ^ (-100 : ℤ) * (1 + vmax * (s + 1) ^ 2)

/-- **The tolerance of the pressure**: `4 · vmax · ρ + α`. -/
noncomputable def εacc (s : ℕ) (E D vmax : ℝ) : ℝ := 4 * vmax * ρ s E D + α s vmax

/-- **The accuracy half of the pressure** on an output function: every element finite and within `εacc` of
textbook attention. -/
def AccuracyGoal (dm : Dims) (sc' : Float32) (causal : Bool) (Q' K' V' : Nat → Float32) (E D vmax : ℝ)
    (o : ℕ → ℕ → F32) : Prop :=
  ∀ i < dm.n.toNat, ∀ cl < dm.dv.toNat,
    ffin (o i cl) ∧ |fval (o i cl) - attnReal dm sc' causal Q' K' V' i cl| ≤ εacc dm.s1.toNat E D vmax

end ModelReal
