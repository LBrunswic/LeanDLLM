import ScmdReal.Gpu.Discrete

/-!
# #16 — the discrete setup's agreement with the ℝ setup

Two discrete setups are read off an ℝ setup `S`:

* **`Gpu.Discrete.dsetupComputable S X`** (`ScmdReal/Gpu/Discrete.lean` §6) — COMPUTABLE: eleven fields evaluated off
  `S`, three from computable deciders `X : Deciders S` with their specifications. **This is the registry's**: the
  discrete link exists to be replayed by evaluation. `agreesComputable S X : Agrees S (dsetupComputable S X)` is
  proved for EVERY setup and every deciders `X` (the weight-independence of `Σ denom`'s sign, `denSignIndep_all`,
  discharges the one hypothesis `agreesComputable_of` takes). What a registry instance owes is `X` itself: sound
  tests of `Setup.Matches` and the batch conditions (a conservative one only shrinks the discrete domain), and an
  exact test of `0 < Σ denom` at θ = 0.
* **`dsetupOf S`** (here) — the classical reference: each condition read by `cdecide`, so NONCOMPUTABLE, and no
  replay can be evaluated against it. `agrees_all` proves its agreement; it is kept as the reference the computable
  one is compared with (`agrees_of_eq`), never as the registry's setup.

`finite` is the default `fun _ _ => true` in both (idealisation (v): over ℝ nothing is non-finite).
-/

noncomputable section

namespace ScmdReal.Gpu.Discrete.Proofs

open ScmdReal.Gpu ScmdReal.Gpu.Discrete

variable {ι : Type}

/-- The discrete setup of an ℝ setup. -/
def dsetupOf (S : Setup ι) : DSetup where
  models l := decide (l.modelTier = S.tier) && cdecide (S.Matches l) && S.armModelled
  batchesOk l :=
    S.arm.isDv ||
      (cdecide (∀ a, ∀ m ∈ S.micros l a, batchOk m.1 = true ∧ ∀ t ∈ m.2.t, Objective.TimeOk t) &&
       cdecide (∀ ch ∈ (S.streams.evalDesign l.seed l.eval l.evalSplits).chunks, batchOk ch.1 = true))
  stepOk l a := cdecide (0 < S.denAt l a (fun _ => 0))
  position := S.streams.position
  rng := S.streams.rng
  evalN := S.evalN
  samplerOk := S.samplerFollowed
  rowOf := S.streams.rowOf
  targetOk l row := S.arm.isDv || batchOk (S.streams.drawExampleOf l.ablationOf l.loadSeed l.loadEpoch row)
  controlOk l := !S.arm.isDv && !l.configDv
  controlLoads l row := (S.streams.controlLoad l.loadSeed l.loadEpoch row).isSome
  corruptExcluded := S.corruptExcluded
  corruptDecodes := S.corruptDecodes

/-- The hypothesis `Agrees.stepOk` needs: an attempt's `Σ denom > 0` does not depend on the weights. -/
def DenSignIndep (S : Setup ι) : Prop := ∀ l a (θ θ' : ι → ℝ), 0 < S.denAt l a θ ↔ 0 < S.denAt l a θ'

/-- **#16 — `dsetup` from `setup`.** Under weight-independence of the step's `Σ denom` sign, the discrete setup read
off `S` agrees with it. -/
theorem agreesOf (S : Setup ι) (hden : DenSignIndep S) : Agrees S (dsetupOf S) where
  models _ h := h
  batches _ h := h
  stepOk l a θ := by
    show 0 < S.denAt l a θ ↔ cdecide (0 < S.denAt l a (fun _ => 0)) = true
    unfold cdecide
    rw [@decide_eq_true_iff _ (Classical.propDecidable _)]
    exact hden l a θ _
  finite _ _ := rfl
  position := rfl
  rng := rfl
  evalN _ _ := rfl
  sampler _ h := h
  rowOf := rfl
  target _ _ h := h
  controlOk _ h := h
  controlLoads _ _ := rfl
  corruptExcluded _ _ := rfl
  corruptDecodes _ _ := rfl

/-- Agreement only reads the fields, so it transports to any setup with the same fields (e.g. a computable one). -/
theorem agrees_of_eq {S : Setup ι} {D D' : DSetup} (h : Agrees S D) (e : D = D') : Agrees S D' := e ▸ h

/-- The ideal link implies the discrete link of the setup's OWN discrete part. -/
theorem discrete_of_ideal_dsetupOf [Fintype ι] [DecidableEq ι] (S : Setup ι) (hden : DenSignIndep S) {E : Core.External (surface ι)}
    {R : E.State → Optim.OptState ι → Prop} (hL : GpuLinkIdeal S E R) :
    GpuLinkDiscrete (dsetupOf S) (discreteExt E) (fun s k => ∃ ms, R s ms ∧ ms.step = k) :=
  discrete_of_ideal (agreesOf S hden) hL

/-- The objective's `den` reads the example's target (its proof, length and `<eos>`) and the draw, never the
network. -/
theorem den_congr (cfg : Objective.ObjConfig) {L n : ℕ} (e e' : Objective.Example L n) (d : Objective.Draw L)
    (hp : e.proof = e'.proof) (hl : e.len = e'.len) : Objective.den cfg e d = Objective.den cfg e' d := by
  simp only [Objective.den, Objective.cls, Objective.target, Objective.Example.eosTok, hp, hl]

/-- The AR `denom` reads only the example's length. -/
theorem arDen_congr (sc : Objective.ArScoring) {L n : ℕ} (e e' : Objective.Example L n) (hl : e.len = e'.len) :
    Objective.arDen sc e = Objective.arDen sc e' := by
  unfold Objective.arDen Objective.arScored
  rw [hl]

/-- A flat arm's `Σ denom` reads no weights. -/
theorem lossDen_indep {t : Scmd.Geometry.Tier} (a : Arm) (P P' : Arch.TierParams t) (mbs : List Micro) :
    lossDen a P mbs = lossDen a P' mbs := by
  cases a with
  | mdlm cfg =>
    simp only [lossDen, Objective.stepDen]
    refine Finset.sum_congr rfl fun j _ => ?_
    simp only [mdlmScored, mdlmRow]
    exact den_congr cfg _ _ _ rfl rfl
  | ar sc =>
    simp only [lossDen]
    refine Finset.sum_congr rfl fun j _ => ?_
    simp only [arScored]
    exact arDen_congr sc _ _ rfl
  | dv cfg => rfl

/-- **So `hden` holds on every flat arm** (A0/A1/A1b/A2/A5/A8): `agreesOf` needs no hypothesis there. -/
theorem denSignIndep_flat [Fintype ι] [DecidableEq ι] (S : Setup ι) (h : S.arm.isDv = false) : DenSignIndep S := by
  intro l a θ θ'
  rw [Setup.denAt_flat S h, Setup.denAt_flat S h]
  unfold Setup.den
  rw [lossDen_indep S.arm (S.unflat θ) (S.unflat θ') (S.micros l a)]

/-- **#16 on a flat arm, unconditionally.** -/
theorem agreesOf_flat [Fintype ι] [DecidableEq ι] (S : Setup ι) (h : S.arm.isDv = false) :
    Agrees S (dsetupOf S) :=
  agreesOf S (denSignIndep_flat S h)

/-- **`hden` holds on every setup**: on a flat arm by `denSignIndep_flat`, on a DV (A6) arm because the step's
`Σ denom` does not read the weights at all (`ScmdReal.Gpu.Setup.denAt_dv_indep`, #39 at the setup). -/
theorem denSignIndep_all [Fintype ι] [DecidableEq ι] (S : Setup ι) : DenSignIndep S := by
  cases h : S.arm.isDv with
  | false => exact denSignIndep_flat S h
  | true =>
    intro l a θ θ'
    rw [Setup.denAt_dv_indep S h l a θ θ']

/-- The classical reference agrees with every ℝ setup (noncomputable: NOT the registry's discrete setup; see
`agreesComputable`). -/
theorem agrees_all [Fintype ι] [DecidableEq ι] (S : Setup ι) : Agrees S (dsetupOf S) :=
  agreesOf S (denSignIndep_all S)

/-- **#16 closed, for the COMPUTABLE setup**: every ℝ setup agrees with `dsetupComputable S X` for any deciders
`X : Deciders S` — the registry's discrete setup (`ScmdReal.Pipeline.Params.dsetup` should be
`Gpu.Discrete.dsetupComputable P.setup P.deciders`), so the discrete card link follows from the ideal one
(`ScmdReal.Pipeline.dcardLink_of_ideal`) and a real bundle is replayed against it by evaluation. -/
theorem agreesComputable [Fintype ι] [DecidableEq ι] (S : Setup ι) (X : Deciders S) :
    Agrees S (dsetupComputable S X) :=
  agreesComputable_of S X fun l a θ => denSignIndep_all S l a θ _

/-- The ideal link implies the discrete link of the registry's computable setup. -/
theorem discrete_of_ideal_computable [Fintype ι] [DecidableEq ι] (S : Setup ι) (X : Deciders S)
    {E : Core.External (surface ι)} {R : E.State → Optim.OptState ι → Prop} (hL : GpuLinkIdeal S E R) :
    GpuLinkDiscrete (dsetupComputable S X) (discreteExt E) (fun s k => ∃ ms, R s ms ∧ ms.step = k) :=
  discrete_of_ideal (agreesComputable S X) hL

end ScmdReal.Gpu.Discrete.Proofs
