import ScmdReal.Dv.Arch

/-!
# Dv.Sampler — `DvSampler` over ℝ, and R9 restated over the declaration count

**The sampler** (`scmd.model.dv_sample.DvSampler`). From the all-`<mask>` canvas, `steps` rounds; each round decodes
the canvas, applies D6 (`dv_sampling_mask`), draws a column at every masked position (the argmax at `T = 0`, a
tempered categorical draw at `T > 0`), ranks the masked positions by the UNTEMPERED probability of their draw, and
commits the top `⌈remaining / steps_left⌉`; it stops early once nothing is masked. No `<pad>` exclusion, no early
exit, no `max_take` clamp. That is the `ConfidenceSampler`'s loop as `ScmdReal.Sampler` already formalises it, at
the configuration `samplerCfg`: R10 off, the ELIGIBLE quota (`schedule_domain = "eligible"`, whose eligible set is
the masked set when R10 is off: `elig_iff`), no clamp, no early exit — `quota_eq` proves the quota is
`dv_sample.quota_for`'s `⌈remaining / (steps − k + 1)⌉` at every step `k`, so `dvSample` is `Sampler.sample` of A6's
denoiser (`Dv.sampNet`, the D6 support) on the all-mask canvas.

**R9 over the declaration count** (`dv_r9_calibrate`): at `t = 1` (the all-mask canvas) the pointer block a position
can use under D6 is the example's entries and statement binders (`supportSample_allMask_proof`), `D` of them, and
the solve scales `ptr_q` and sets `balance` so that the mean pointer-block mass is `r9_target_ratio · D/(V_out + D +
4)` (mean over the calibration examples). `R9DvMassSpec` states that on given parameters; the bisection is not
modelled (as `Arch.R9MassSpec`).

Sources (`~/LeanDLLM-lp2`, `47b70ba`): `scmd/model/dv_sample.py:58-138`, `scmd/model/dv.py:493-499, 510-646`,
`scmd/model/sample.py:618-650, 1661-1667`.
-/

noncomputable section

open Real Scmd.Geometry

namespace ScmdReal.Dv

open ScmdReal

variable {h dk nEnc nDec : ℕ} {s : Shape}

/-! ## `DvSampler` -/

/-- `DvSamplerConfig(steps, temperature)` as the confidence loop's configuration: R10 off, the eligible quota, no
clamp, no early exit (`<pad>`/`<eos>` are named only because the loop's type carries them; neither is read with R10
and the early exit off). src: scmd/model/dv_sample.py:58-67, 92-131 -/
def samplerCfg (s : Shape) (steps : ℕ) (T : ℝ) : Sampler.Config (nOut s) :=
  { steps, temperature := T, padId := padOut s, eosId := eosOut s, excludePad := false, maxTake := 0,
    earlyExit := false, eligibleDomain := true }

/-- `dv_sample.quota_for`: `⌈remaining / max(steps_left, 1)⌉`. src: scmd/model/dv_sample.py:134-136 -/
def quotaFor (remaining stepsLeft : ℕ) : ℕ := (remaining + max stepsLeft 1 - 1) / max stepsLeft 1

/-- **The quota is `DvSampler`'s**: at round `k` (the loop's `s = k − 1`, so `steps_left = steps − k + 1`) the
eligible quota at `eligible = remaining` is `⌈remaining / steps_left⌉`, the last round included (where it is
`remaining`). src: scmd/model/dv_sample.py:122 -/
theorem quota_eq (s : Shape) (steps : ℕ) (T : ℝ) (n0 k rem : ℕ) (hk : k ≤ steps) (hr : 0 < rem) :
    Sampler.quota (samplerCfg s steps T) n0 k rem rem = quotaFor rem (steps - k + 1) := by
  unfold Sampler.quota Sampler.quotaElig quotaFor samplerCfg
  simp only [↓reduceIte, hr]
  by_cases hks : k = steps
  · subst hks
    simp only [↓reduceIte]
    have : max (k - k + 1) 1 = 1 := by omega
    rw [this]
    simp
  · simp only [hks, ↓reduceIte]
    have hl : max (steps - k + 1) 1 = steps - k + 1 := by omega
    rw [hl]
    have : 1 ≤ (rem + (steps - k + 1) - 1) / (steps - k + 1) := by
      rw [Nat.le_div_iff_mul_le (by omega)]
      omega
    omega

/-- With R10 off every masked position is eligible: the take domain is the masked set. -/
theorem elig_iff (s : Shape) (steps : ℕ) (T : ℝ) (D : Sampler.Denoiser s.Ly (nOut s))
    (c : Sampler.Canvas s.Ly (nOut s)) (i : Fin s.Ly) :
    Sampler.elig D (samplerCfg s steps T) c i ↔ c i = none := by
  unfold Sampler.elig Sampler.rankable Sampler.cand samplerCfg
  simp only [Bool.false_eq_true, false_and, not_false_eq_true, and_true]
  split_ifs <;> rfl

/-- So the eligible count is the masked count. -/
theorem nElig_eq (s : Shape) (steps : ℕ) (T : ℝ) (D : Sampler.Denoiser s.Ly (nOut s))
    (c : Sampler.Canvas s.Ly (nOut s)) :
    Sampler.nElig D (samplerCfg s steps T) c = Sampler.remaining c := by
  unfold Sampler.nElig Sampler.remaining
  congr 1
  ext i
  simp only [Finset.mem_filter, Finset.mem_univ, true_and]
  exact elig_iff s steps T D c i

open scoped Classical in
/-- **The last round takes every masked position**: its quota is `remaining` (`⌈remaining / 1⌉`), and no masked
position is outranked by `remaining` others (it does not outrank itself). -/
theorem stepCanvas_last_complete (s : Shape) (steps : ℕ) (T : ℝ) (D : Sampler.Denoiser s.Ly (nOut s))
    (ν : Sampler.Noise s.Ly) (n0 : ℕ) (c : Sampler.Canvas s.Ly (nOut s)) (i : Fin s.Ly) :
    Sampler.stepCanvas D (samplerCfg s steps T) ν n0 steps c i ≠ none := by
  unfold Sampler.stepCanvas
  by_cases hm : c i = none
  · have ht : Sampler.take D (samplerCfg s steps T) ν n0 steps c i := by
      refine ⟨(elig_iff s steps T D c i).mpr hm, ?_⟩
      rw [nElig_eq]
      have hq : Sampler.quota (samplerCfg s steps T) n0 steps (Sampler.remaining c) (Sampler.remaining c) =
          Sampler.remaining c := Sampler.quota_last (samplerCfg s steps T) n0 _ _
      rw [hq]
      unfold Sampler.remaining
      apply Finset.card_lt_card
      rw [Finset.ssubset_iff_of_subset]
      · refine ⟨i, by simp [hm], fun hi => ?_⟩
        rcases (Finset.mem_filter.mp hi).2.2 with hb | ⟨_, hb⟩
        · exact lt_irrefl _ hb
        · exact lt_irrefl _ hb
      · intro j hj
        simp only [Finset.mem_filter, Finset.mem_univ, true_and] at hj ⊢
        exact (elig_iff s steps T D c j).mp hj.1
    rw [ite_eq_left ht]
    simp
  · rw [ite_eq_right (fun ht => hm (Sampler.take_masked ht))]
    exact hm

/-- **`DvSampler`'s loop completes**: with at least one round, every position is committed by the loop itself — the
post-loop argmax fill of `Sampler.sample` is never reached, so `dvSample` is `DvSampler.sample`'s `y` exactly. -/
theorem go_complete (s : Shape) (steps : ℕ) (T : ℝ) (D : Sampler.Denoiser s.Ly (nOut s))
    (noise : ℕ → Sampler.Noise s.Ly) (n0 : ℕ) :
    ∀ (fuel k : ℕ) (c : Sampler.Canvas s.Ly (nOut s)), k + fuel = steps + 1 → 0 < fuel →
      ∀ i, Sampler.go D (samplerCfg s steps T) noise n0 fuel k c i ≠ none := by
  intro fuel
  induction fuel with
  | zero => intro k c _ h; omega
  | succ fuel ih =>
    intro k c hk _ i
    simp only [Sampler.go]
    split
    · rename_i hall; exact hall i
    · split
      · rename_i hx; simp [samplerCfg] at hx
      · rcases Nat.eq_zero_or_pos fuel with h0 | hpos
        · subst h0
          have hks : k = steps := by omega
          subst hks
          simpa [Sampler.go] using stepCanvas_last_complete s k T D (noise k) n0 c i
        · exact ih (k + 1) _ (by omega) hpos i

/-- **One A6 draw**: `DvSampler.sample` from the all-`<mask>` canvas, under per-round noise (`u`: the categorical
draw's uniform per position; `tie`: the order the unstable `argsort` gives equal confidences).
src: scmd/model/dv_sample.py:92-131 -/
def dvSample (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (e : Example s) (steps : ℕ) (T : ℝ)
    (noise : ℕ → Sampler.Noise s.Ly) : DvCanvas s :=
  Sampler.sample (sampNet P α Lstar e) (samplerCfg s steps T) noise (Sampler.allMask _ _)

/-- So every column of an A6 draw with `steps ≥ 1` is the one the loop committed. -/
theorem dvSample_committed (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (e : Example s) (steps : ℕ) (T : ℝ)
    (noise : ℕ → Sampler.Noise s.Ly) (hs : 0 < steps) (i : Fin s.Ly) :
    Sampler.go (sampNet P α Lstar e) (samplerCfg s steps T) noise (Sampler.remaining (Sampler.allMask s.Ly (nOut s)))
        steps 1 (Sampler.allMask _ _) i = some (dvSample P α Lstar e steps T noise i) := by
  have hc := go_complete s steps T (sampNet P α Lstar e) noise (Sampler.remaining (Sampler.allMask s.Ly (nOut s)))
    steps 1 (Sampler.allMask _ _) (by omega) hs i
  unfold dvSample Sampler.sample Sampler.fillArgmax
  simp only [samplerCfg] at hc ⊢
  cases hg : Sampler.go (sampNet P α Lstar e) _ noise _ steps 1 (Sampler.allMask s.Ly (nOut s)) i with
  | none => exact absurd hg hc
  | some a => rfl

/-- A draw as the record reads it: the column ids, in canvas order. -/
def dvSampleIds (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (e : Example s) (steps : ℕ) (T : ℝ)
    (noise : ℕ → Sampler.Noise s.Ly) : List ℕ :=
  (List.finRange s.Ly).map fun i => (dvSample P α Lstar e steps T noise i).val

/-- Every id a draw writes is a column of the joint space. -/
theorem dvSampleIds_lt (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (e : Example s) (steps : ℕ) (T : ℝ)
    (noise : ℕ → Sampler.Noise s.Ly) : ∀ x ∈ dvSampleIds P α Lstar e steps T noise, x < s.layout.nOut := by
  intro x hx
  simp only [dvSampleIds, List.mem_map, List.mem_finRange, true_and] at hx
  obtain ⟨i, rfl⟩ := hx
  rw [← nOut_eq_layout]
  exact (dvSample P α Lstar e steps T noise i).isLt

/-! ## R9 restated over the declaration count -/

/-- `dv_exchangeable_mass`: `D / (V_out + D + 4)`, the pointer block's share if all `V_out + D + 4` logits were
interchangeable. src: scmd/model/dv.py:511-518 -/
def exchangeableMass (vO D : ℕ) : ℝ := (D : ℝ) / (vO + D + nKinds)

/-- The declarations a position can point at under D6 at `t = 1`: the real entries and the statement binders.
src: scmd/model/dv.py:614 -/
def nDecl (e : Example s) : ℕ :=
  (Finset.univ.filter (fun j => e.real j = true)).card + (Finset.univ.filter (fun p => targetBinder e p = true)).card

/-- The all-`<mask>` canvas. -/
def maskCanvas (s : Shape) : DvCanvas s := fun _ => maskOut s

/-- The pointer block (entries and target binders) at a position, under the SAMPLING support at the all-mask
canvas. src: scmd/model/dv.py:633-636 -/
def isPtrBlock {s : Shape} (c : OutId s) : Bool :=
  match colOf c with
  | .entry _ | .target _ => true
  | _ => false

def pointerMass (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (e : Example s) (t : Fin s.Ly) : ℝ :=
  ∑ c, if isPtrBlock c then
    softmaxOn (supportSample e (maskCanvas s) t) (jointLogits P α Lstar e (maskCanvas s) t) c else 0

/-- **R9's mass specification over the declaration count** on given parameters: over the calibration examples
that HAVE a declaration, the mean pointer-block mass at the all-mask canvas is `ratio` times the mean exchangeable
share. A property the DV `initOf` is to satisfy (`dv_r9_calibrate` reaches it by bisection, not modelled).
src: scmd/model/dv.py:576-646 -/
def R9DvMassSpec (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (cal : List ((s : Shape) × Example s))
    (ratio : ℝ) : Prop :=
  let kept := cal.filter (fun r => 0 < nDecl r.2)
  ((kept.map fun r => ∑ t, pointerMass P α Lstar r.2 t).sum) / ((kept.map fun r => (r.1.Ly : ℝ)).sum) =
    ratio * ((kept.map fun r => exchangeableMass dvVOut (nDecl r.2)).sum / kept.length)

/-- Any pointer column: an entry, a target position or a proof position (`Layout.isPointer`). -/
def isPointerCol {s : Shape} (c : OutId s) : Bool :=
  match colOf c with
  | .entry _ | .target _ | .proof _ => true
  | _ => false

/-- **At `t = 1` the pointer block under D6 is exactly the entries and the statement binders**: every proof column is
outside the sampling support, so the mass the solve reads on `[entries | target]` is the whole pointer mass. -/
theorem pointerMass_eq_all (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (e : Example s) (t : Fin s.Ly) :
    pointerMass P α Lstar e t =
      ∑ c, if isPointerCol c then
        softmaxOn (supportSample e (maskCanvas s) t) (jointLogits P α Lstar e (maskCanvas s) t) c else 0 := by
  unfold pointerMass
  refine Finset.sum_congr rfl fun c _ => ?_
  have hz := supportSample_allMask_proof e t c
  cases hc : colOf c with
  | proof q =>
    simp only [isPtrBlock, isPointerCol, hc, Bool.false_eq_true, ↓reduceIte]
    exact (Arch.softmaxOn_out _ _ _ (hz q hc)).symm
  | _ => simp [isPtrBlock, isPointerCol, hc]

end ScmdReal.Dv
