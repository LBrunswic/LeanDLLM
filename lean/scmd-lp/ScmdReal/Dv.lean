import ScmdReal.Dv.Layout
import ScmdReal.Dv.Arch
import ScmdReal.Dv.Objective
import ScmdReal.Dv.Sampler
import ScmdReal.Dv.Decode
import ScmdReal.Dv.Equivariance
import ScmdReal.Arch.Tiers
import ScmdReal.Gpu.Launch

/-!
# Dv — A6, the dynamic vocabulary, over ℝ like the flat arms

The A6 arm (`configs/pilot40m-v6-dv.toml`: model tier `pilot_v6_dv`, `DvSource`, `DvObjective`, `DvSampler`,
`decode_proof_dv`) formalised the way `ScmdReal.Arch`/`Objective`/`Sampler` formalise the flat arms (maintainer
ruling 2026-10-24: "formalise A6 over ℝ like the flat arms"):

| module | what | Python |
|---|---|---|
| `Dv.Layout` | the joint columns `[V_out \| K \| Lt \| Ly \| 4]`, computable | `scmd/model/dv.py:83-151` |
| `Dv.Arch` | `DvModule`, `dv_encode`, the bind layer, the heads, both supports | `scmd/model/dv.py:174-499` |
| `Dv.Equivariance` | `[S9]` on entries with their anchors: permuting the entries permutes the entry block only | `scmd/model/dv.py:47-50` |
| `Dv.Objective` | R14's draw, `dv_position_classes`, `DvObjective`'s `loss_sum`/`denom` | `scmd/model/objective.py:946-1060` |
| `Dv.Sampler` | `DvSampler` as the confidence loop at its configuration (its quota, and its loop completing, proved); R9 over declarations | `scmd/model/dv_sample.py`, `dv.py:510-646` |
| `Dv.Decode` | `decode_proof_dv`'s column reading (stage 1), the numbering a parameter | `scmd/data/view/decode2.py:231-357` |
| this file | the in-loop held-out estimator on a DV source, a served draw example, the tiers | `scmd/eval/inloop.py:96-190`, `scmd/model/scmd.py:682-738, 1080-1088` |

What stays a parameter, and why it is the same class as the flat arms' parameters: the PRODUCER (`DvSource` /
`scmd.data.view.dv_example`, `scmd-dv-example/1`: the serialiser, its numbering, its refusals and `collate_dv`) is
the External's data path, as `V5eSource` is for the flat arms (`ScmdReal.Gpu.Streams`, `StreamIsAssemblyClaim`): its
micro-batches arrive as typed `Dv.Micro`s on a seed-derived stream; and stage 2–3 of the decoder (`allocate`, the
names, the tokenizer) is the decoder parameter, as `Setup.decode` is (`DecodeIsTokClaim`). The coupling of those
parameters to the Python (`DvSource`, `collate_dv`, `InLoopEval.build`, `decode_proof_dv`) is ONE named open claim,
`ScmdReal.Gpu.DvStreamIsSourceClaim` — the A6 analogue of `StreamIsAssemblyClaim`/`DrawIsAssemblyClaim`/
`DecodeIsTokClaim` — which also states, as Lean, what the collate and the draw must satisfy (`couple` =
`Dv.coupleOfFromProof` of the gold columns; R14's coupled draw at a time in `[t_min, t_max]`).

A6's LAUNCH stays refused: its configs pin a placeholder view id, so `Launch.admits` refuses every A6 training launch
and draw before any of this runs (`ScmdReal.Gpu.dvLaunch_refused`, `dvDraw_refused`), and the GPU model predicts that
refusal (`ScmdReal.Gpu.dvLaunch_predicted`, `dvDraw_predicted`). What this file adds is the prediction of an ADMITTED
A6 launch — the day the view exists.

Sources (`~/LeanDLLM-lp2`, `47b70ba`): as listed, and `scmd/train/dv_source.py:87-411`, `scmd/train/run.py:2930-2960,
3210-3315`, `scmd/eval/v5e_draw.py:349-417`.
-/

noncomputable section

open Real Scmd.Geometry

namespace ScmdReal.Dv

open ScmdReal

/-! ## The tiers -/

/-- The DV model tiers' bind layer is `n_dec // 2` (`_dv_tier`), and `ArchConfig`'s record says so. -/
theorem bindLayer_tiers :
    Arch.Tiers.pilotV6Dv.dvBindLayer = bindLayerOf ScmdReal.Gpu.pilotV6Dv ∧
    Arch.Tiers.microV6Dv.dvBindLayer = bindLayerOf ScmdReal.Gpu.microV6Dv ∧
    Arch.Tiers.smallV6Dv.dvBindLayer = bindLayerOf ScmdReal.Gpu.smallV6Dv := by decide

/-- The DV tiers' `V_out = vocab_size + n_core` is `dvVOut`. -/
theorem vOut_tiers :
    Arch.Tiers.pilotV6Dv.vocabSize + Arch.Tiers.pilotV6Dv.nCore = dvVOut ∧
    Arch.Tiers.microV6Dv.vocabSize + Arch.Tiers.microV6Dv.nCore = dvVOut ∧
    Arch.Tiers.smallV6Dv.vocabSize + Arch.Tiers.smallV6Dv.nCore = dvVOut := by decide

/-- The DV tiers' widths are the launch registry's (`ScmdReal.Gpu.pilotV6Dv` …). -/
theorem widths_tiers :
    (Arch.Tiers.pilotV6Dv.d, Arch.Tiers.pilotV6Dv.h, Arch.Tiers.pilotV6Dv.nEnc, Arch.Tiers.pilotV6Dv.nDec) =
      (ScmdReal.Gpu.pilotV6Dv.d, ScmdReal.Gpu.pilotV6Dv.h, ScmdReal.Gpu.pilotV6Dv.nEnc, ScmdReal.Gpu.pilotV6Dv.nDec) ∧
    (Arch.Tiers.microV6Dv.d, Arch.Tiers.microV6Dv.h, Arch.Tiers.microV6Dv.nEnc, Arch.Tiers.microV6Dv.nDec) =
      (ScmdReal.Gpu.microV6Dv.d, ScmdReal.Gpu.microV6Dv.h, ScmdReal.Gpu.microV6Dv.nEnc, ScmdReal.Gpu.microV6Dv.nDec) ∧
    (Arch.Tiers.smallV6Dv.d, Arch.Tiers.smallV6Dv.h, Arch.Tiers.smallV6Dv.nEnc, Arch.Tiers.smallV6Dv.nDec) =
      (ScmdReal.Gpu.smallV6Dv.d, ScmdReal.Gpu.smallV6Dv.h, ScmdReal.Gpu.smallV6Dv.nEnc, ScmdReal.Gpu.smallV6Dv.nDec) := by
  decide

/-- `ScmdConfig.expected_params` on a DV tier (the code's own formula, `dv` branch included): the shared terms at
`n_core = 0`, no index pool, no anchor, two segment rows, plus `DvModule.expected_params(d, bind)`.
src: scmd/model/scmd.py:682-738, scmd/model/dv.py:211-213 -/
def expectedParams (c : Arch.Tiers.ArchConfig) : Nat :=
  let d := c.d
  let dd := d * d
  let emb := d * (c.vocabSize + c.nCore + max c.lt c.lp + c.ly + (if c.nRoles = 0 then 2 else c.nRoles))
  let enc := c.nEnc * (4 * d + 12 * dd)
  let dec := c.nDec * (6 * d + 16 * dd)
  let norms := 2 * d + 2 * d
  let dvm := nKinds * d + 2 * d + (d * nKinds + nKinds) + dd + (if 0 < c.dvBindLayer then dd else 0)
  emb + enc + dec + norms + dd + 2 * dd + 1 + dvm

/-- The scalars `Dv.Params h dk nEnc nDec` holds, field by field. -/
def numScalars (h dk nEnc nDec : Nat) : Nat :=
  let d := h * dk
  dvVOut * d + lt * d + ly * d + 2 * d +
  nEnc * (2 * d + 4 * (d * d) + 2 * d + 2 * (ffMult * d * d)) + 2 * d +
  nDec * (2 * d + 4 * (d * d) + 2 * d + 4 * (d * d) + 2 * d + 2 * (ffMult * d * d)) + 2 * d +
  3 * (d * d) + 1 +
  nKinds * d + d + d + nKinds * d + nKinds + d * d + d * d

/-- **`Dv.Params` is exactly the model the code counts** at every DV tier. -/
theorem numScalars_eq :
    numScalars 8 64 2 9 = expectedParams Arch.Tiers.pilotV6Dv ∧
    numScalars 8 32 1 5 = expectedParams Arch.Tiers.microV6Dv ∧
    numScalars 4 12 2 2 = expectedParams Arch.Tiers.smallV6Dv := by decide

/-- @mirror scmd.model.scmd.PILOT_V6_DV/MICRO_V6_DV/SMALL_V6_DV.expected_params() = 47,488,005 / 7,418,373 /
338,885 (evaluated at `47b70ba`, node1, 2026-10-24). -/
theorem expectedParams_dv : expectedParams Arch.Tiers.pilotV6Dv = 47488005 ∧
    expectedParams Arch.Tiers.microV6Dv = 7418373 ∧ expectedParams Arch.Tiers.smallV6Dv = 338885 := by decide

/-! ## What a draw reads -/

/-- A target's served example at the eval load, as `v5e-draw` hands it to `DvSampler` (`DvSource.example` collated
with `sampling = True`: the model's full `Ly` canvas) together with what `decode_proof_dv` reads of it.
src: scmd/eval/v5e_draw.py:375-399, scmd/train/dv_source.py:259-296 -/
structure Served where
  s : Shape
  ex : Example s
  env : DecodeEnv

/-! ## The in-loop held-out estimator on a DV source -/

/-- The frozen held-out design on a DV source (`InLoopEval.build`, `is_dv`): per chunk its `m` corruptions (one
micro-batch per t-grid draw, every row at that `t`; a `DV_EMPTY` chunk scores nothing), the chunk's test-side splits,
and each population's row count. src: scmd/eval/inloop.py:96-190 -/
structure EvalDesign where
  chunks : List (List Micro × List String)
  nRows : String → Nat

/-- Population `p`'s micro-batches (`""` = the union). -/
def EvalDesign.micros (D : EvalDesign) (p : String) : List Micro :=
  (D.chunks.map fun ch => if p = "" ∨ p ∈ ch.2 then ch.1 else []).flatten

/-- **The DV held-out value**: `DvObjective` at DEFAULT weights (`pad_weight = 1`) with the arm's `<eos>` target,
`Σ loss_sum / Σ denom` over the population's micro-batches. src: scmd/eval/inloop.py:135-145, 250-320 -/
def evalValue {h dk nEnc nDec : ℕ} (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (eos : Bool) (D : EvalDesign)
    (p : String) : ℝ :=
  stepNum P α Lstar eos 1 (D.micros p) / stepDen (D.micros p)

/-- The held-out estimator is the generic objective's at `heldoutCfg (dvCfg eos padW)` (= `dvCfg eos 1`). -/
theorem evalValue_eq {h dk nEnc nDec : ℕ} (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (eos : Bool) (padW : ℝ)
    (D : EvalDesign) (p : String) :
    evalValue P α Lstar eos D p =
      Objective.stepLoss (Objective.heldoutCfg (Objective.dvCfg eos padW))
        (fun j : Fin (stepScored P α Lstar eos (D.micros p)).length => (stepScored P α Lstar eos (D.micros p))[j]) := by
  have hc : Objective.heldoutCfg (Objective.dvCfg eos padW) = Objective.dvCfg eos 1 := rfl
  rw [hc, Objective.stepLoss, ← stepNum_eq_objective, ← stepDen_eq_objective P α Lstar eos 1]
  rfl

end ScmdReal.Dv
