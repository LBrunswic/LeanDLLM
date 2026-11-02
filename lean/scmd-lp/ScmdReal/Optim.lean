import Mathlib.Analysis.Calculus.FDeriv.Mul
import Mathlib.Analysis.SpecialFunctions.Sqrt
import Mathlib.Analysis.SpecialFunctions.Pow.Real
import Mathlib.Analysis.SpecialFunctions.Trigonometric.Basic
import Mathlib.Data.Matrix.Mul

/-!
# Optim — the gen-1 optimiser step over ℝ: gradient, clipping, AdamW, the WSD schedule, EMA

The parameters are flattened to `θ : ι → ℝ` over a `Fintype ι` (one coordinate per scalar of every tensor), and
one optimiser step of gen-1 is, in order (`scmd/train/loop.py:1280-1383`):

1. `g = (1/Σ denom) · ∇ Σ loss_sum` — the exact gradient of the step loss (`ScmdReal/Objective.lean`'s
   `stepLoss`), the denominator being constant in `θ` (it reads only `t` and the mask bits);
2. `g ← clip(g)`: `g · (c/‖g‖₂)` when `‖g‖₂ > c`, untouched otherwise, no ε (`loop.py:1149-1180`), `c = 1`;
3. AdamW at `lr = η_s` with bias-corrected moments and decoupled weight decay on the decay mask
   (`loop.py:362-387, 389-411`; `torch.optim.AdamW`'s update, torch 2.10, not in this repo);
4. EMA: `s ← d·s + (1−d)·θ'` on the *new* parameters, `d = 0.999`, no bias correction (`scmd/train/ema.py:123-142`).

`grad` is Mathlib's Fréchet derivative applied to the basis vectors, so the model is exact differentiation, not
autograd's. A step with `Σ denom ≤ 0` changes nothing (`loop.py:1301-1305`): `trainStepOrSkip`.

The variants that exist in code and are **off** in gen-1 are modelled by equation too: the schedule's `cosine` shape
and the WSD `decay_shape ∈ {linear, sqrt, cosine}` and the LR `spread` (`LrSchedule`, `loop.py:176-286`);
`cooldown_beta2` (`beta2At`, `loop.py:1368-1374`); SAM / ASAM (`samPerturb`, `trainStepSam`, `loop.py:1323-1363`,
`optim.py:129-151`); and Muon's matrix update (`muonUpdate`, torch 2.10's `torch/optim/_muon.py:24-84, 300-320`,
outside this repo) for the hybrid optimiser (`optim.py:40-127`).

Idealisations: exact ℝ; torch's non-finite aborts (`loop.py:1290, 1317`) cannot fire over ℝ and are not modelled;
the ℓ₂ norm is written out (`l2`), because Mathlib's norm on `ι → ℝ` is the sup norm.
-/

noncomputable section

open Real Finset

namespace ScmdReal.Optim

variable {ι : Type*} [Fintype ι]

/-! ## 1. The gradient -/

/-- Partial derivatives of `f` at `θ`: the Fréchet derivative on each basis vector. -/
def grad [DecidableEq ι] (f : (ι → ℝ) → ℝ) (θ : ι → ℝ) : ι → ℝ := fun i => fderiv ℝ f θ (Pi.single i 1)

/-- The accumulated step gradient: `Σ` of the micro-batches' `∇ loss_sum`, scaled once by `1/Σ denom`.
src: scmd/train/loop.py:1311-1317 -/
def stepGrad [DecidableEq ι] (num : (ι → ℝ) → ℝ) (den : ℝ) (θ : ι → ℝ) : ι → ℝ := fun i => den⁻¹ * grad num θ i

/-- The accumulation rule is exact: the step gradient *is* the gradient of `num/den` (the denominator being
constant in `θ`), whatever the micro-batch split. -/
theorem stepGrad_eq_grad [DecidableEq ι] (num : (ι → ℝ) → ℝ) (den : ℝ) (θ : ι → ℝ)
    (h : DifferentiableAt ℝ num θ) : stepGrad num den θ = grad (fun θ' => num θ' / den) θ := by
  funext i
  simp only [stepGrad, grad, div_eq_inv_mul]
  rw [fderiv_const_mul h]
  simp

/-! ## 2. Clipping -/

/-- The global ℓ₂ norm over every gradient coordinate. src: scmd/train/loop.py:1136-1146 -/
def l2 (g : ι → ℝ) : ℝ := Real.sqrt (∑ i, g i ^ 2)

theorem l2_nonneg (g : ι → ℝ) : 0 ≤ l2 g := Real.sqrt_nonneg _

theorem l2_smul (k : ℝ) (g : ι → ℝ) : l2 (k • g) = |k| * l2 g := by
  unfold l2
  have : ∑ i, (k • g) i ^ 2 = k ^ 2 * ∑ i, g i ^ 2 := by
    rw [Finset.mul_sum]; refine Finset.sum_congr rfl fun i _ => ?_; simp [mul_pow]
  rw [this, Real.sqrt_mul (sq_nonneg k), Real.sqrt_sq_eq_abs]

theorem eq_zero_of_l2_eq_zero (g : ι → ℝ) (h : l2 g = 0) : g = 0 := by
  unfold l2 at h
  have hs : ∑ i, g i ^ 2 = 0 := by
    have := (Real.sqrt_eq_zero (Finset.sum_nonneg fun i _ => sq_nonneg (g i))).1 h
    exact this
  funext i
  have := (Finset.sum_eq_zero_iff_of_nonneg (fun j _ => sq_nonneg (g j))).1 hs i (Finset.mem_univ i)
  simpa using this

/-- Clip to norm `c`: scale by `c/‖g‖` when `‖g‖ > c`, otherwise **skip** the multiplication. No ε, so the
clipped norm is `c` exactly. src: scmd/train/loop.py:1149-1180 -/
def clip (c : ℝ) (g : ι → ℝ) : ι → ℝ := if l2 g ≤ c then g else (c / l2 g) • g

/-- `postclip = min(preclip, clip_norm)` — the identity `metrics.StepRow` checks. -/
theorem l2_clip (c : ℝ) (hc : 0 ≤ c) (g : ι → ℝ) : l2 (clip c g) = min (l2 g) c := by
  unfold clip
  split_ifs with h
  · exact (min_eq_left h).symm
  · replace h := not_le.1 h
    have hpos : 0 < l2 g := lt_of_le_of_lt hc h
    rw [l2_smul, abs_of_nonneg (div_nonneg hc hpos.le), div_mul_cancel₀ c hpos.ne', min_eq_right h.le]

/-- **Clipping bounds the norm**: `‖clip c g‖₂ ≤ c`. -/
theorem l2_clip_le (c : ℝ) (hc : 0 ≤ c) (g : ι → ℝ) : l2 (clip c g) ≤ c := by
  rw [l2_clip c hc]; exact min_le_right _ _

/-- The brief's form `g · min(1, c/‖g‖)` is the same function for `c > 0`. -/
theorem clip_eq_min_smul (c : ℝ) (hc : 0 < c) (g : ι → ℝ) : clip c g = min 1 (c / l2 g) • g := by
  unfold clip
  split_ifs with h
  · rcases (l2_nonneg g).lt_or_eq with hpos | hz
    · rw [min_eq_left ((one_le_div hpos).2 h), one_smul]
    · have := eq_zero_of_l2_eq_zero g hz.symm
      subst this; simp
  · replace h := not_le.1 h
    have hpos : 0 < l2 g := lt_trans hc h
    rw [min_eq_right ((div_le_one hpos).2 h.le)]

/-- @mirror scmd.train.loop.TrainConfig.clip_norm (`loop.py:437`). -/
def clipNormGen1 : ℝ := 1

/-- Gen-1's clipped gradient has `‖g‖₂ ≤ 1`. -/
theorem gen1_clip_le (g : ι → ℝ) : l2 (clip clipNormGen1 g) ≤ 1 := l2_clip_le 1 zero_le_one g

/-! ## 3. The decay mask — by module type and rank, never by name -/

/-- The module a parameter tensor belongs to (only the kinds the mask reads). -/
inductive ModuleKind
  | embedding | layerNorm | groupNorm | other
  deriving Repr, DecidableEq

/-- What the mask reads of one tensor. -/
structure TensorInfo where
  rank : ℕ
  module : ModuleKind
  deriving Repr, DecidableEq

/-- Decayed iff rank ≥ 2 and not a parameter of an Embedding/LayerNorm/GroupNorm. src: scmd/train/loop.py:362-387 -/
def decays (t : TensorInfo) : Bool :=
  decide (2 ≤ t.rank) && (match t.module with | .other => true | _ => false)

/-- The tied embedding `E` (an `nn.Embedding`, rank 2) is not decayed; a Linear weight is; R9's scalar `β` is not. -/
example : decays ⟨2, .embedding⟩ = false ∧ decays ⟨2, .other⟩ = true ∧ decays ⟨0, .other⟩ = false := by decide

/-! ## 4. AdamW -/

/-- AdamW's hyperparameters. -/
structure AdamWHyper where
  β1 : ℝ
  β2 : ℝ
  eps : ℝ
  wd : ℝ

/-- @mirror scmd.train.loop.TrainConfig.betas/eps/weight_decay (`loop.py:438-440`): `(0.9, 0.95)`, `1e-8`, `0.1`. -/
def adamWGen1 : AdamWHyper := { β1 := 9 / 10, β2 := 95 / 100, eps := 1 / 10 ^ 8, wd := 1 / 10 }

/-- The optimiser kinds the code builds. Gen-1 is `adamW`. `muonHybrid` — Muon on the 2-D layer-stack matrices,
AdamW elsewhere (`scmd/train/optim.py:40-127`) — is **unpinned**: named, never given equations here. -/
inductive OptimizerKind
  | adamW | muonHybrid
  deriving Repr, DecidableEq

/-- @mirror scmd.train.loop.TrainConfig.optimizer (`loop.py:413`, default `"adamw"`). -/
def optimizerGen1 : OptimizerKind := .adamW

/-- One AdamW update at learning rate `lr`, step count `k` (torch's `state["step"]` after its increment):
`m' = β₁m + (1−β₁)g`, `v' = β₂v + (1−β₂)g²`, `θ' = θ(1 − lr·λᵢ) − (lr/(1−β₁ᵏ))·m' / (√v'/√(1−β₂ᵏ) + ε)`,
with `λᵢ = wd` on the decay mask and `0` off it. Returns `(θ', m', v')`. src: scmd/train/loop.py:389-411, 1374-1379 -/
def adamW (h : AdamWHyper) (decay : ι → Bool) (lr : ℝ) (k : ℕ) (g θ m v : ι → ℝ) :
    (ι → ℝ) × (ι → ℝ) × (ι → ℝ) :=
  let m' : ι → ℝ := fun i => h.β1 * m i + (1 - h.β1) * g i
  let v' : ι → ℝ := fun i => h.β2 * v i + (1 - h.β2) * g i ^ 2
  let bc1 := 1 - h.β1 ^ k
  let bc2 := 1 - h.β2 ^ k
  let θ' : ι → ℝ := fun i =>
    θ i * (1 - lr * (if decay i then h.wd else 0)) - (lr / bc1) * m' i / (Real.sqrt (v' i) / Real.sqrt bc2 + h.eps)
  (θ', m', v')

omit [Fintype ι] in
/-- The textbook form: `θ' = θ − lr·(m̂/(√v̂ + ε) + λθ)` with `m̂ = m'/(1−β₁ᵏ)`, `v̂ = v'/(1−β₂ᵏ)`. -/
theorem adamW_textbook (h : AdamWHyper) (decay : ι → Bool) (lr : ℝ) (k : ℕ) (g θ m v : ι → ℝ)
    (hbc2 : 0 ≤ 1 - h.β2 ^ k) (i : ι) :
    let r := adamW h decay lr k g θ m v
    r.1 i = θ i - lr * ((r.2.1 i / (1 - h.β1 ^ k)) / (Real.sqrt (r.2.2 i / (1 - h.β2 ^ k)) + h.eps)
      + (if decay i then h.wd else 0) * θ i) := by
  simp only [adamW]
  rw [Real.sqrt_div' _ hbc2]
  ring

/-! ## 4b. `cooldown_beta2` -/

/-- The AdamW `β₂` in force at step `s`: `cooldown_beta2` from the decay start on, under a WSD schedule, when set
(`> 0`); the configured `β₂` otherwise. torch's bias correction then reads the NEW `β₂` (`1 − β₂ᵏ` with the group's
current value). src: scmd/train/loop.py:1368-1374 -/
def beta2At (h : AdamWHyper) (cooldownBeta2 : ℝ) (isWsd : Bool) (decayStart s : ℕ) : ℝ :=
  if 0 < cooldownBeta2 ∧ decayStart ≤ s ∧ isWsd = true then cooldownBeta2 else h.β2

/-- At `cooldown_beta2 = 0` (gen-1) the `β₂` never moves. -/
theorem beta2At_off (h : AdamWHyper) (isWsd : Bool) (d s : ℕ) : beta2At h 0 isWsd d s = h.β2 := by
  simp [beta2At]

/-! ## 4c. SAM / ASAM -/

/-- `sam_perturbation`: `ε̂ = ρ g/‖g‖`, or ASAM's `ε̂ᵢ = ρ θᵢ² gᵢ / ‖|θ| ⊙ g‖`, the norm floored at `1e-12`.
src: scmd/train/optim.py:129-151 -/
def samPerturb (ρ : ℝ) (adaptive : Bool) (θ g : ι → ℝ) : ι → ℝ :=
  let sc : ι → ℝ := if adaptive then fun i => |θ i| * g i else g
  let k := ρ / max (l2 sc) (1 / 10 ^ 12)
  if adaptive then fun i => |θ i| * sc i * k else fun i => sc i * k

/-- The plain SAM perturbation has norm `ρ` exactly when `‖g‖ ≥ 1e-12`. -/
theorem l2_samPerturb (ρ : ℝ) (hρ : 0 ≤ ρ) (θ g : ι → ℝ) (hg : 1 / 10 ^ 12 ≤ l2 g) :
    l2 (samPerturb ρ false θ g) = ρ := by
  have hpos : 0 < l2 g := lt_of_lt_of_le (by positivity) hg
  have : samPerturb ρ false θ g = (ρ / l2 g) • g := by
    funext i
    simp only [samPerturb, Bool.false_eq_true, ↓reduceIte, max_eq_left hg, Pi.smul_apply, smul_eq_mul]
    ring
  rw [this, l2_smul, abs_of_nonneg (div_nonneg hρ hpos.le), div_mul_cancel₀ ρ hpos.ne']

/-! ## 4d. Muon (the `muon_hybrid` optimiser's matrix half) -/

/-- @mirror torch.optim._muon.DEFAULT_A/B/C, DEFAULT_NS_STEPS, EPS (torch 2.10 `_muon.py:24-28`). -/
def nsA : ℝ := 34445 / 10000
def nsB : ℝ := -(47750 / 10000)
def nsC : ℝ := 20315 / 10000
def nsSteps : ℕ := 5
def muonEps : ℝ := 1 / 10 ^ 7

/-- The Frobenius norm (`Tensor.norm()`). -/
def frob {p q : ℕ} (X : Matrix (Fin p) (Fin q) ℝ) : ℝ := Real.sqrt (∑ i, ∑ j, X i j ^ 2)

/-- One quintic Newton–Schulz step `X ← aX + (bG + cG²)X`, `G = XXᵀ` (`addmm`). src: torch 2.10 `_muon.py:61-66` -/
def nsStep {p q : ℕ} (X : Matrix (Fin p) (Fin q) ℝ) : Matrix (Fin p) (Fin q) ℝ :=
  let G := X * X.transpose
  nsA • X + (nsB • G + nsC • (G * G)) * X

/-- `_zeropower_via_newtonschulz` on a wide-or-square matrix: normalise by `max(‖X‖_F, ε)`, five steps. -/
def zeropowerWide {p q : ℕ} (X : Matrix (Fin p) (Fin q) ℝ) : Matrix (Fin p) (Fin q) ℝ :=
  nsStep^[nsSteps] ((max (frob X) muonEps)⁻¹ • X)

/-- `_zeropower_via_newtonschulz`: a tall matrix is transposed first and back after (bf16 neglected, ε = 0).
src: torch 2.10 `_muon.py:31-70` -/
def zeropower {p q : ℕ} (X : Matrix (Fin p) (Fin q) ℝ) : Matrix (Fin p) (Fin q) ℝ :=
  if q < p then (zeropowerWide X.transpose).transpose else zeropowerWide X

/-- `match_rms_adamw`'s rate `0.2 · √max(A, B) · lr`. src: torch 2.10 `_muon.py:73-84` -/
def muonLr (p q : ℕ) (lr : ℝ) : ℝ := lr * (2 / 10 * Real.sqrt (max p q : ℕ))

/-- One Muon update of an `A × B` weight (Nesterov, decoupled decay): `B' = μB + (1−μ)g`, `U = (1−μ)g + μB'`,
`θ' = θ(1 − lr·λ) − muonLr · NS(U)`. Returns `(θ', B')`. src: torch 2.10 `_muon.py:300-320`; scmd/train/optim.py:83-97
(`nesterov=True`, `adjust_lr_fn="match_rms_adamw"`, `momentum = muon_momentum = 0.95`). -/
def muonUpdate {p q : ℕ} (μ lr wd : ℝ) (θ buf g : Matrix (Fin p) (Fin q) ℝ) :
    Matrix (Fin p) (Fin q) ℝ × Matrix (Fin p) (Fin q) ℝ :=
  let buf' := μ • buf + (1 - μ) • g
  let U := (1 - μ) • g + μ • buf'
  ((1 - lr * wd) • θ - muonLr p q lr • zeropower U, buf')

/-- @mirror scmd.train.loop.TrainConfig.muon_momentum (`loop.py:479`). -/
def muonMomentumDefault : ℝ := 95 / 100

/-! ## 5. The learning-rate schedule (WSD) -/

/-- A warmup–stable–decay schedule with linear decay. -/
structure WSD where
  peak : ℝ
  floor : ℝ
  warmup : ℕ
  start : ℕ
  total : ℕ

/-- `peak·(s+1)/warmup` during warmup; `peak` until `start`; then linear to `floor` at `total`, held after.
src: scmd/train/loop.py:249-269 -/
def WSD.lr (S : WSD) (s : ℕ) : ℝ :=
  if s < S.warmup then S.peak * ((s : ℝ) + 1) / S.warmup
  else if s < S.start then S.peak
  else
    let p : ℝ := min 1 (((s - S.start : ℕ) : ℝ) / ((max 1 (S.total - S.start) : ℕ) : ℝ))
    S.floor + (S.peak - S.floor) * (1 - p)

/-- Gen-1: peak `3e-4`, floor `3e-5`, warmup 2000, decay from 706440 to 756900. @mirror
scmd.train.loop.TrainConfig.peak_lr/floor_lr/warmup_steps (`loop.py:434-436`) and `configs/pilot40m-v6.toml`
`[optim]` (`schedule_total_steps = 756900`, `decay_frac = 0.0666667`). -/
def lrGen1 : WSD := { peak := 3 / 10000, floor := 3 / 100000, warmup := 2000, start := 706440, total := 756900 }

/-- `start = round(756900 · (1 − 0.0666667))` (`loop.py:271-276`; the `max(warmup, ·)` is inactive). -/
theorem lrGen1_start_round :
    |(756900 : ℝ) * (1 - 666667 / 10000000) - 706440| < 1 / 2 ∧ lrGen1.warmup ≤ lrGen1.start := by
  refine ⟨?_, by decide⟩
  rw [abs_lt]; constructor <;> norm_num

/-- 88 epochs of `ceil(552219 / 64) = 8629` steps cover the horizon (`loop.py:141-157`; `run.py`'s schedule check). -/
theorem gen1_epochs_cover : (552219 + 63) / 64 = 8629 ∧ 756900 ≤ 88 * 8629 := by decide

section Bounds

variable (S : WSD)

theorem WSD.decay_frac_mem (s : ℕ) :
    0 ≤ min 1 (((s - S.start : ℕ) : ℝ) / ((max 1 (S.total - S.start) : ℕ) : ℝ)) ∧
    min 1 (((s - S.start : ℕ) : ℝ) / ((max 1 (S.total - S.start) : ℕ) : ℝ)) ≤ 1 :=
  ⟨le_min zero_le_one (div_nonneg (Nat.cast_nonneg _) (Nat.cast_nonneg _)), min_le_left _ _⟩

/-- `0 ≤ lr s ≤ peak` for every step. -/
theorem WSD.lr_mem (h0 : 0 ≤ S.floor) (h1 : S.floor ≤ S.peak) (s : ℕ) : 0 ≤ S.lr s ∧ S.lr s ≤ S.peak := by
  unfold WSD.lr
  split_ifs with hw hs
  · have hwpos : (0 : ℝ) < S.warmup := by exact_mod_cast (show 0 < S.warmup by omega)
    have hle : (s : ℝ) + 1 ≤ S.warmup := by exact_mod_cast (show s + 1 ≤ S.warmup by omega)
    constructor
    · exact div_nonneg (mul_nonneg (h0.trans h1) (by positivity)) hwpos.le
    · rw [div_le_iff₀ hwpos]; exact mul_le_mul_of_nonneg_left hle (h0.trans h1)
  · exact ⟨h0.trans h1, le_refl _⟩
  · obtain ⟨hp0, hp1⟩ := S.decay_frac_mem s
    constructor <;> nlinarith

/-- After warmup the rate never falls below the floor. -/
theorem WSD.floor_le_lr (h1 : S.floor ≤ S.peak) (s : ℕ) (hs : S.warmup ≤ s) : S.floor ≤ S.lr s := by
  unfold WSD.lr
  have hw : ¬ s < S.warmup := by omega
  simp only [hw, ↓reduceIte]
  split_ifs
  · exact h1
  · obtain ⟨hp0, hp1⟩ := S.decay_frac_mem s
    nlinarith

/-- From `total` on (given `warmup ≤ start < total`) the rate is the floor exactly. -/
theorem WSD.lr_eq_floor (hws : S.warmup ≤ S.start) (hst : S.start < S.total) (s : ℕ) (hs : S.total ≤ s) :
    S.lr s = S.floor := by
  unfold WSD.lr
  have hw : ¬ s < S.warmup := by omega
  have hs' : ¬ s < S.start := by omega
  simp only [hw, hs', ↓reduceIte]
  have hmax : max 1 (S.total - S.start) = S.total - S.start := max_eq_right (by omega)
  have hpos : (0 : ℝ) < ((S.total - S.start : ℕ) : ℝ) := by exact_mod_cast (show 0 < S.total - S.start by omega)
  have hge : ((S.total - S.start : ℕ) : ℝ) ≤ ((s - S.start : ℕ) : ℝ) := by exact_mod_cast (by omega)
  simp only [hmax]
  rw [min_eq_left ((one_le_div hpos).2 hge)]
  ring

end Bounds

/-- **Gen-1's rate lies in `[0, 3e-4]`**. -/
theorem lrGen1_mem (s : ℕ) : 0 ≤ lrGen1.lr s ∧ lrGen1.lr s ≤ 3 / 10000 :=
  lrGen1.lr_mem (by norm_num [lrGen1]) (by norm_num [lrGen1]) s

/-- Gen-1's rate is strictly positive at every step (warmup starts at `peak/2000 = 1.5e-7`). -/
theorem lrGen1_pos (s : ℕ) : 0 < lrGen1.lr s := by
  by_cases hw : s < 2000
  · simp only [WSD.lr, lrGen1, hw, ↓reduceIte]; positivity
  · exact lt_of_lt_of_le (by norm_num [lrGen1]) (lrGen1.floor_le_lr (by norm_num [lrGen1]) s (by simp [lrGen1]; omega))

/-- **After warmup gen-1's rate is at least `3e-5`**. -/
theorem lrGen1_ge_floor (s : ℕ) (hs : 2000 ≤ s) : 3 / 100000 ≤ lrGen1.lr s :=
  lrGen1.floor_le_lr (by norm_num [lrGen1]) s hs

/-- From step 756900 on gen-1 holds the floor `3e-5`. -/
theorem lrGen1_tail (s : ℕ) (hs : 756900 ≤ s) : lrGen1.lr s = 3 / 100000 :=
  lrGen1.lr_eq_floor (by decide) (by decide) s hs

/-- The last warmup step reaches the peak. -/
theorem lrGen1_warmup_end : lrGen1.lr 1999 = 3 / 10000 := by norm_num [WSD.lr, lrGen1]

/-! ## 5b. The full schedule: `cosine` | `wsd` × `decay_shape`, and the LR spread -/

/-- @mirror LrSchedule.shape (`loop.py:198`). -/
inductive ScheduleShape
  | cosine | wsd
  deriving Repr, DecidableEq

/-- @mirror LrSchedule.decay_shape (`loop.py:200-201`). -/
inductive DecayShape
  | linear | sqrt | cosine
  deriving Repr, DecidableEq

/-- @mirror LrSchedule.spread (`loop.py:202-209`). -/
inductive Spread
  | none | loguniform | cycle
  deriving Repr, DecidableEq

/-- `LrSchedule` with every field. src: scmd/train/loop.py:176-213 -/
structure LrSchedule where
  peak : ℝ
  floor : ℝ
  warmup : ℕ
  total : ℕ
  shape : ScheduleShape := .cosine
  decayFrac : ℝ := 0
  decayShape : DecayShape := .linear
  spread : Spread := .none
  spreadRatio : ℝ := 1
  spreadBlock : ℕ := 0

/-- Python's `round` on a float: half to even. -/
def roundHalfEvenR (x : ℝ) : ℤ :=
  let f := ⌊x⌋
  if x - f < 1 / 2 then f else if 1 / 2 < x - f then f + 1 else if f % 2 = 0 then f else f + 1

/-- The first decay step: `max(warmup, round(total · (1 − decay_frac)))` under WSD, `warmup` under cosine.
src: scmd/train/loop.py:271-276 -/
def LrSchedule.decayStart (S : LrSchedule) : ℕ :=
  match S.shape with
  | .wsd => max S.warmup (roundHalfEvenR ((S.total : ℝ) * (1 - S.decayFrac))).toNat
  | .cosine => S.warmup

/-- The decay factor `f(p)` of a WSD decay at progress `p`. src: scmd/train/loop.py:258-265 -/
def DecayShape.f : DecayShape → ℝ → ℝ
  | .linear, p => 1 - p
  | .sqrt, p => 1 - Real.sqrt p
  | .cosine, p => (1 + Real.cos (Real.pi * p)) / 2

/-- `_base_lr`. src: scmd/train/loop.py:249-269 -/
def LrSchedule.baseLr (S : LrSchedule) (s : ℕ) : ℝ :=
  if s < S.warmup then S.peak * ((s : ℝ) + 1) / S.warmup
  else
    match S.shape with
    | .wsd =>
      if s < S.decayStart then S.peak
      else
        let p : ℝ := min 1 (((s - S.decayStart : ℕ) : ℝ) / ((max 1 (S.total - S.decayStart) : ℕ) : ℝ))
        S.floor + (S.peak - S.floor) * S.decayShape.f p
    | .cosine =>
      let p : ℝ := min 1 (((s - S.warmup : ℕ) : ℝ) / ((max 1 (S.total - S.warmup) : ℕ) : ℝ))
      S.floor + (1 / 2) * (S.peak - S.floor) * (1 + Real.cos (Real.pi * p))

/-- splitmix64 (`_unit_hash`'s mixer), on `Nat` mod `2^64`. src: scmd/train/loop.py:167-173 -/
def splitmix64 (s : ℕ) : ℕ :=
  let z := (s + 0x9E3779B97F4A7C15) % 2 ^ 64
  let z := ((z ^^^ (z >>> 30)) * 0xBF58476D1CE4E5B9) % 2 ^ 64
  let z := ((z ^^^ (z >>> 27)) * 0x94D049BB133111EB) % 2 ^ 64
  z ^^^ (z >>> 31)

/-- Python's `splitmix64(0)` and `splitmix64(2000)` (computed with `loop.py:167-173`'s own code). -/
example : splitmix64 0 = 16294208416658607535 ∧ splitmix64 2000 = 13609660699017974483 := by decide

/-- `_unit_hash`: the step's hash in `[0, 1)`. src: scmd/train/loop.py:167-173 -/
def unitHash (s : ℕ) : ℝ := ((splitmix64 s >>> 11 : ℕ) : ℝ) / 2 ^ 53

/-- `spread_multiplier`. src: scmd/train/loop.py:241-247 -/
def LrSchedule.spreadMult (S : LrSchedule) (s : ℕ) : ℝ :=
  match S.spread with
  | .loguniform => S.spreadRatio ^ unitHash s
  | .cycle => if ((s - S.warmup) / S.spreadBlock) % 2 = 0 then S.spreadRatio else 1
  | .none => 1

/-- `LrSchedule.lr`: the base schedule, times the spread multiplier after warmup. src: scmd/train/loop.py:235-239 -/
def LrSchedule.lr (S : LrSchedule) (s : ℕ) : ℝ :=
  if S.spread = .none ∨ s < S.warmup then S.baseLr s else S.baseLr s * S.spreadMult s

/-- `LrSchedule.__post_init__`'s refusals. src: scmd/train/loop.py:211-233 -/
def LrSchedule.Valid (S : LrSchedule) : Prop :=
  (S.spread ≠ .none → 0 < S.spreadRatio ∧ S.spreadRatio < 1) ∧ (S.spread = .cycle → 0 < S.spreadBlock) ∧
  0 < S.total ∧ S.warmup < S.total ∧ 0 < S.floor ∧ S.floor ≤ S.peak

/-- A `WSD` record as a full schedule: linear decay, spread off, the decay start given by `decay_frac`. -/
def WSD.toSchedule (S : WSD) (decayFrac : ℝ) : LrSchedule :=
  { peak := S.peak, floor := S.floor, warmup := S.warmup, total := S.total, shape := .wsd, decayFrac := decayFrac }

/-- Gen-1's schedule as `configs/pilot40m-v6.toml` states it: WSD, `decay_frac = 0.0666667`, linear decay. -/
def schedGen1 : LrSchedule := lrGen1.toSchedule (666667 / 10000000)

/-- `round(756900 · (1 − 0.0666667)) = 706440` under half-to-even. -/
theorem schedGen1_decayStart : schedGen1.decayStart = 706440 := by
  have hfl : ⌊(756900 : ℝ) * (1 - 666667 / 10000000)⌋ = 706439 := by
    rw [Int.floor_eq_iff]; constructor <;> norm_num
  simp only [LrSchedule.decayStart, schedGen1, WSD.toSchedule, lrGen1, roundHalfEvenR]
  push_cast
  simp only [hfl]
  norm_num

/-- **The full schedule at gen-1's configuration is the `WSD` record's `lr`**, at every step. -/
theorem schedGen1_lr (s : ℕ) : schedGen1.lr s = lrGen1.lr s := by
  have hds := schedGen1_decayStart
  have e : schedGen1.lr s = schedGen1.baseLr s := by
    unfold LrSchedule.lr; exact ite_eq_left_iff.mpr (fun h => absurd (Or.inl rfl) h)
  rw [e]
  unfold LrSchedule.baseLr
  simp only [hds]
  rfl

/-! ## 6. EMA -/

/-- One EMA update on the new parameters: `s ← d·s + (1−d)·θ`. src: scmd/train/ema.py:123-142 -/
def emaUpdate (d : ℝ) (s θ : ι → ℝ) : ι → ℝ := fun i => d * s i + (1 - d) * θ i

/-- @mirror scmd.train.loop.TrainConfig.ema_decay (`loop.py:441`). -/
def emaDecayGen1 : ℝ := 999 / 1000

omit [Fintype ι] in
/-- **The EMA is a convex combination**: each coordinate lies between the old shadow and the new parameter. -/
theorem emaUpdate_between (d : ℝ) (hd0 : 0 ≤ d) (hd1 : d ≤ 1) (s θ : ι → ℝ) (i : ι) :
    min (s i) (θ i) ≤ emaUpdate d s θ i ∧ emaUpdate d s θ i ≤ max (s i) (θ i) := by
  unfold emaUpdate
  have a1 := mul_nonneg hd0 (sub_nonneg.2 (min_le_left (s i) (θ i)))
  have a2 := mul_nonneg (sub_nonneg.2 hd1) (sub_nonneg.2 (min_le_right (s i) (θ i)))
  have b1 := mul_nonneg hd0 (sub_nonneg.2 (le_max_left (s i) (θ i)))
  have b2 := mul_nonneg (sub_nonneg.2 hd1) (sub_nonneg.2 (le_max_right (s i) (θ i)))
  constructor <;> nlinarith

omit [Fintype ι] in
/-- `n` updates towards a fixed `θ`: `dⁿ·s₀ + (1−dⁿ)·θ` — the closed form `[S11].ema_rel_err_max` is stated against. -/
theorem emaUpdate_iterate (d : ℝ) (s θ : ι → ℝ) (n : ℕ) (i : ι) :
    ((emaUpdate d · θ)^[n] s) i = d ^ n * s i + (1 - d ^ n) * θ i := by
  induction n generalizing s with
  | zero => simp
  | succ n ih =>
    rw [Function.iterate_succ_apply, ih]
    simp only [emaUpdate]
    ring

/-! ## 7. The optimiser state and one step -/

/-- What a step reads and writes. `step` counts optimiser steps taken (= torch's AdamW `state["step"]` = the EMA's
`n_updates`, `loop.py:1383-1389`); `ema` is the fp64 shadow, here ℝ. -/
structure OptState (ι : Type*) where
  step : ℕ
  θ : ι → ℝ
  m : ι → ℝ
  v : ι → ℝ
  ema : ι → ℝ

/-- At initialisation the moments are zero and the shadow is a copy of `θ₀`. src: scmd/train/ema.py:98-118 -/
def OptState.init (θ0 : ι → ℝ) : OptState ι := { step := 0, θ := θ0, m := 0, v := 0, ema := θ0 }

/-- The step's hyperparameters. `cooldownBeta2 = 0` and `samRho = 0` are off (gen-1). `optimizer = .muonHybrid` is
not wired into `trainStep` (its matrix half is `muonUpdate`; the tensor split is `optim.muon_params`). -/
structure TrainHyper where
  adam : AdamWHyper
  clipNorm : ℝ
  emaDecay : ℝ
  sched : LrSchedule
  cooldownBeta2 : ℝ := 0
  samRho : ℝ := 0
  samAdaptive : Bool := false
  optimizer : OptimizerKind := .adamW

/-- Gen-1's. -/
def trainHyperGen1 : TrainHyper :=
  { adam := adamWGen1, clipNorm := clipNormGen1, emaDecay := emaDecayGen1, sched := schedGen1 }

/-- Gen-1's learning rate is the `WSD` record's. -/
theorem trainHyperGen1_lr (s : ℕ) : trainHyperGen1.sched.lr s = lrGen1.lr s := schedGen1_lr s

/-- The AdamW hyperparameters in force at step `s` (`cooldown_beta2`). -/
def TrainHyper.adamAt (hp : TrainHyper) (s : ℕ) : AdamWHyper :=
  { hp.adam with β2 := beta2At hp.adam hp.cooldownBeta2 (decide (hp.sched.shape = .wsd)) hp.sched.decayStart s }

/-- One optimiser step from a (pre-clip) step gradient `g`: clip, AdamW at `lr(step)` (with `β₂` at the step), EMA on
the new `θ`. src: scmd/train/loop.py:1267, 1319-1389 -/
def trainStep (hp : TrainHyper) (decay : ι → Bool) (g : ι → ℝ) (s : OptState ι) : OptState ι :=
  let r := adamW (hp.adamAt s.step) decay (hp.sched.lr s.step) (s.step + 1) (clip hp.clipNorm g) s.θ s.m s.v
  { step := s.step + 1, θ := r.1, m := r.2.1, v := r.2.2, ema := emaUpdate hp.emaDecay s.ema r.1 }

/-- At `cooldown_beta2 = 0` the AdamW hyperparameters never move. -/
theorem TrainHyper.adamAt_off (hp : TrainHyper) (h : hp.cooldownBeta2 = 0) (s : ℕ) : hp.adamAt s = hp.adam := by
  simp [TrainHyper.adamAt, h, beta2At_off]

/-- The SAM step: perturb to `θ + ε̂` along the full step gradient, take the gradient there on the SAME
micro-batches and corruptions, and step from `θ` with it (`gradAt` is the step gradient as a function of `θ`; its
denominator does not read `θ`, so both passes divide by the same `Σ denom`). src: scmd/train/loop.py:1323-1363 -/
def trainStepSam (hp : TrainHyper) (decay : ι → Bool) (gradAt : (ι → ℝ) → (ι → ℝ)) (s : OptState ι) :
    OptState ι :=
  let g := gradAt s.θ
  let e := samPerturb hp.samRho hp.samAdaptive s.θ g
  trainStep hp decay (gradAt (s.θ + e)) s

/-- The loop's step on a loss `num/den`: skipped (state unchanged) when `den ≤ 0`. src: scmd/train/loop.py:1301-1389 -/
def trainStepOrSkip [DecidableEq ι] (hp : TrainHyper) (decay : ι → Bool) (num : (ι → ℝ) → ℝ) (den : ℝ)
    (s : OptState ι) : OptState ι :=
  if 0 < den then
    (if 0 < hp.samRho then trainStepSam hp decay (stepGrad num den) s else trainStep hp decay (stepGrad num den s.θ) s)
  else s

/-- At `sam_rho = 0` (gen-1) the step is the plain one. -/
theorem trainStepOrSkip_noSam [DecidableEq ι] (hp : TrainHyper) (h : hp.samRho = 0) (decay : ι → Bool)
    (num : (ι → ℝ) → ℝ) (den : ℝ) (s : OptState ι) :
    trainStepOrSkip hp decay num den s = if 0 < den then trainStep hp decay (stepGrad num den s.θ) s else s := by
  simp [trainStepOrSkip, h]

/-- Every gen-1 step moves the shadow to a convex combination of the old shadow and the new parameters. -/
theorem trainStep_ema_between (decay : ι → Bool) (g : ι → ℝ) (s : OptState ι) (i : ι) :
    let s' := trainStep trainHyperGen1 decay g s
    min (s.ema i) (s'.θ i) ≤ s'.ema i ∧ s'.ema i ≤ max (s.ema i) (s'.θ i) :=
  emaUpdate_between _ (by norm_num [trainHyperGen1, emaDecayGen1]) (by norm_num [trainHyperGen1, emaDecayGen1]) _ _ i

end ScmdReal.Optim
