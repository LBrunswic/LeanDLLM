import ScmdReal.Tensor
import Scmd.Geometry

/-!
# Objective — the masked-diffusion forward process and the step loss, over a generic denoiser

What the GPU actuator minimises in gen-1, stated over ℝ and over a **generic** denoiser: a network is only
`logits : canvas → Fin L → Vec n` plus a per-position support (the ids whose logit is finite — the joint
`V_out + K` space minus absent slots and `<mask>`, `heads.py:131-257`). Nothing here depends on the architecture,
so `ScmdReal/Arch.lean` instantiates it rather than the other way round.

Every random draw is an **input**: the diffusion time `t` (one per example), the per-position uniforms `u` whose
comparison with `t` gives the mask bits, and (X-071) the row's block cut. The forward process is then a function,
and the loss a number. These are not inputs of the GPU *surface*: they are the objective's own `torch.Generator(seed)`
stream (`objective.py:523`), i.e. the External's state, which the GPU model takes as explicit seed-derived
parameters.

The config-reachable variants are all modelled by equation: `t_weight ∈ {inv_t, flat, cart}` (`baseWeight`),
`pad_norm ∈ {base, weighted, content}` (`denomWeight`), `p_block > 0` (`Draw.blk`, `Draw.scored`, `noisy`),
`p_tac > 0` (its mask bits, `Variants.tacticMaskBits`) and `ptr_aux_weight > 0` (`microNum`). The in-loop held-out
estimator's configuration is `heldoutCfg`.

Sources (LeanDLLM `v6/gen1`, `47b70ba`):
* `scmd/model/noise.py:86-198, 341-413` — `T_MIN`/`T_MAX`, the linear `Schedule`, `sample_t`, `corrupt`
  (gen-1: `p_tac = 0`, `p_block = 0`, so `masked = token_u < p` over the whole bucketed canvas, `<pad>` tail
  included).
* `scmd/model/objective.py:86-141, 208-247, 295-313, 354-423, 446-686` — `T_WEIGHTS`, `PAD_NORMS`, position
  classes, `with_eos`, `cart_weights`, the per-position CE, `MdlmObjective.draw`/`score_positions`/`fold`/`terms`
  (the `ptr_aux_weight` fold, `objective.py:640-686`).
* `scmd/model/noise.py:516-624` — X-071's block-AR corruption (`block_bounds`, `block_ar`): the row's block cut is
  an input here (`Draw.blk`), its computation is `ScmdReal/Objective/Variants.lean`.
* `scmd/model/objective.py:688-805` — `ArObjective` (A5, `ar_scoring = "natural"`).
* `scmd/train/loop.py:1069-1130, 1280-1326` — the `Accumulator` and the step's `1 / Σ denom` rule.
* `configs/pilot40m-v6.toml` `[objective]` — `eos_terminator = true`, `pad_weight = 0.1`; `pad_norm` unset, so
  `"base"` (`scmd/train/run.py:226`).

Idealisations (stated, not hidden): exact ℝ (no bf16 autocast, no fp32 CE cast); `t ∈ [t_min, t_max]` closed
(the code draws `[t_min, t_max)`); the proof mask is a prefix of length `len` (what `collate` ships, and what
`with_eos` assumes when it writes at `proof_mask.sum()`); a step whose `Σ denom = 0` is *skipped* by the loop
(`loop.py:1301`) — here its loss reads `0` (Lean's `x / 0 = 0`), and `StepAdmitted` names the guard.
-/

noncomputable section

open Real Finset

namespace ScmdReal.Objective

open ScmdReal

/-! ## 1. Softmax and cross-entropy facts -/

/-- A softmax weight over a support never exceeds one. -/
theorem softmaxOn_le_one {n : ℕ} (S : Fin n → Bool) (x : Vec n) (i : Fin n) : softmaxOn S x i ≤ 1 := by
  unfold softmaxOn
  split_ifs with h
  · have hle : exp (x i) ≤ ∑ j, (if S j then exp (x j) else 0) := by
      have := Finset.single_le_sum (f := fun j => if S j then exp (x j) else 0)
        (fun j _ => by split_ifs <;> simp [(exp_pos _).le]) (Finset.mem_univ i)
      simpa [h] using this
    exact (div_le_one (lt_of_lt_of_le (exp_pos _) hle)).2 hle
  · exact zero_le_one

/-- On a nonempty support the softmax weights sum to one. -/
theorem softmaxOn_sum_eq_one {n : ℕ} (S : Fin n → Bool) (x : Vec n) (hS : ∃ i, S i = true) :
    ∑ i, softmaxOn S x i = 1 := by
  obtain ⟨i0, hi0⟩ := hS
  have hZ : 0 < ∑ j, (if S j then exp (x j) else 0) := by
    have := Finset.single_le_sum (f := fun j => if S j then exp (x j) else 0)
      (fun j _ => by split_ifs <;> simp [(exp_pos _).le]) (Finset.mem_univ i0)
    simp only [hi0, ↓reduceIte] at this
    exact lt_of_lt_of_le (exp_pos _) this
  have hrw : ∀ i, softmaxOn S x i = (if S i then exp (x i) else 0) / ∑ j, (if S j then exp (x j) else 0) := by
    intro i; unfold softmaxOn; split_ifs <;> simp
  simp_rw [hrw, ← Finset.sum_div]
  exact div_self hZ.ne'

/-- Cross-entropy is nonnegative — always (an id off the support has weight `0`, and Lean's `log 0 = 0`; in torch
it would be `+∞`, which the shard contract excludes: a gold id is never `<mask>` and never an absent slot). -/
theorem crossEntropyOn_nonneg {n : ℕ} (S : Fin n → Bool) (x : Vec n) (y : Fin n) : 0 ≤ crossEntropyOn S x y := by
  unfold crossEntropyOn
  have := Real.log_nonpos (softmaxOn_nonneg S x y) (softmaxOn_le_one S x y)
  linarith

/-! ## 2. The linear absorbing schedule -/

/-- @mirror scmd.model.noise.T_MIN (`scmd/model/noise.py:86`). -/
def tMin : ℝ := 1 / 1000
/-- @mirror scmd.model.noise.T_MAX (`scmd/model/noise.py:87`). -/
def tMax : ℝ := 999 / 1000

/-- Survival probability `α_t = 1 − t`. src: scmd/model/noise.py:143-146 -/
def alpha (t : ℝ) : ℝ := 1 - t
/-- `α′_t = −1`. src: scmd/model/noise.py:148-151 -/
def alphaPrime (_t : ℝ) : ℝ := -1
/-- Masking probability `1 − α_t`. src: scmd/model/noise.py:153-161 -/
def maskProb (t : ℝ) : ℝ := 1 - alpha t
/-- The NELBO weight `−α′_t / (1 − α_t)`. src: scmd/model/noise.py:163-171 -/
def weight (t : ℝ) : ℝ := -alphaPrime t / maskProb t

theorem maskProb_eq (t : ℝ) : maskProb t = t := by simp [maskProb, alpha]

/-- Under the linear schedule the weight is `1/t`. -/
theorem weight_eq (t : ℝ) : weight t = 1 / t := by simp [weight, alphaPrime, maskProb_eq]

/-- `t` from one uniform `u ∈ [0, 1)`: `t_min + (t_max − t_min)·u`. src: scmd/model/noise.py:183-198 -/
def sampleT (u : ℝ) : ℝ := tMin + (tMax - tMin) * u

/-- A diffusion time the training distribution can produce (closed at `t_max`, an over-approximation). -/
def TimeOk (t : ℝ) : Prop := tMin ≤ t ∧ t ≤ tMax

theorem sampleT_ok (u : ℝ) (h0 : 0 ≤ u) (h1 : u < 1) : TimeOk (sampleT u) := by
  unfold TimeOk sampleT tMin tMax
  constructor <;> nlinarith

theorem weight_pos {t : ℝ} (h : TimeOk t) : 0 < weight t := by
  rw [weight_eq]; unfold TimeOk tMin at h; exact div_pos one_pos (by linarith [h.1])

/-- `weight_max = 1000` (`noise.py:173-181`): one position at `t_min` weighs a thousand at `t = 1`. -/
theorem weight_le {t : ℝ} (h : TimeOk t) : weight t ≤ 1000 := by
  rw [weight_eq]; unfold TimeOk tMin at h
  rw [div_le_iff₀ (by linarith [h.1])]; linarith [h.1]

/-! ## 3. The forward process `q(y_t | y_0)` with explicit randomness -/

/-- A block-AR row's cut (X-071): the scored block `[lo, hi)` and the row's block count `nBlocks` (its weight
factor, `row_scale`). src: scmd/model/noise.py:542-624 (`block_ar`) -/
structure BlockCut where
  lo : ℕ
  hi : ℕ
  nBlocks : ℕ
  deriving Repr, DecidableEq

/-- One example's draw: its time `t`, its mask bits and, on a block-AR row (X-071, `p_block > 0`), its block cut.
The bits are an input; `maskBits` says how gen-1 makes them from uniforms (`Variants.tacticMaskBits` under
`p_tac > 0`). `blk = none` is every row of a `p_block = 0` objective and every token row of a `p_block > 0` one
(their `row_scale` is 1, `noise.py:603-604`). src: scmd/model/noise.py:300-338 (`Corruption`) -/
structure Draw (L : ℕ) where
  t : ℝ
  m : Fin L → Bool
  blk : Option BlockCut := none

/-- The scored positions: masked, and, on a block row, inside the scored block (`scored = c.masked & ~before &
~after`). src: scmd/model/noise.py:614-617 -/
def Draw.scored {L : ℕ} (d : Draw L) (i : Fin L) : Bool :=
  d.m i && (match d.blk with
    | none => true
    | some b => decide (b.lo ≤ i.val ∧ i.val < b.hi))

theorem Draw.scored_none {L : ℕ} (d : Draw L) (h : d.blk = none) (i : Fin L) : d.scored i = d.m i := by
  simp [Draw.scored, h]

/-- Gen-1's mask bits: position `i` is masked iff its uniform is below `1 − α_t` (`p_tac = 0`, no spans, so the
tactic branch is never taken). src: scmd/model/noise.py:378-391 -/
def maskBits {L : ℕ} (t : ℝ) (u : Fin L → ℝ) : Fin L → Bool := fun i => decide (u i < maskProb t)

/-- `ỹ_i = <mask>` where `m_i`, else `y⁰_i`. src: scmd/model/noise.py:411 -/
def corrupt {L n : ℕ} (μ : Fin n) (y0 : Fin L → Fin n) (m : Fin L → Bool) : Fin L → Fin n :=
  fun i => if m i then μ else y0 i

/-- `<eos>` at the first tail position `len` when `len < L`; a full canvas is unchanged (`i.val = len` is then
unsatisfiable). src: scmd/model/objective.py:354-373 -/
def withEos {L n : ℕ} (eos : Fin n) (proof : Fin L → Fin n) (len : ℕ) : Fin L → Fin n :=
  fun i => if i.val = len then eos else proof i

/-- The canvas the denoiser reads: `corrupt` on a token row; on a block row the prefix before the block is CLEAN and
everything after it is `<mask>`. src: scmd/model/noise.py:411, 612-618 -/
def noisy {L n : ℕ} (μ : Fin n) (y0 : Fin L → Fin n) (d : Draw L) : Fin L → Fin n :=
  match d.blk with
  | none => corrupt μ y0 d.m
  | some b => fun i => if i.val < b.lo then y0 i else if b.hi ≤ i.val then μ else corrupt μ y0 d.m i

theorem noisy_none {L n : ℕ} (μ : Fin n) (y0 : Fin L → Fin n) (d : Draw L) (h : d.blk = none) :
    noisy μ y0 d = corrupt μ y0 d.m := by
  simp [noisy, h]

theorem withEos_full {L n : ℕ} (eos : Fin n) (proof : Fin L → Fin n) (len : ℕ) (h : L ≤ len) :
    withEos eos proof len = proof := by
  funext i
  have hi : i.val ≠ len := by omega
  simp [withEos, hi]

theorem withEos_prefix {L n : ℕ} (eos : Fin n) (proof : Fin L → Fin n) (len : ℕ) (i : Fin L) (h : i.val < len) :
    withEos eos proof len i = proof i := by
  have hi : i.val ≠ len := by omega
  simp [withEos, hi]

/-! ## 4. Position classes and the class weight -/

/-- @mirror scmd.model.objective.CLASS_CONTENT/POINTER/EOS/TAIL (`objective.py:131-134`). -/
inductive PosClass
  | content | pointer | eos | tail
  deriving Repr, DecidableEq

/-- Tail = past the proof (`~proof_mask`); `<eos>` = a tail position holding `<eos>`; pointer = a non-tail gold id
`≥ V_out`; content otherwise. src: scmd/model/objective.py:376-394 -/
def classOf {L n : ℕ} (vOut : ℕ) (eos : Fin n) (len : ℕ) (y0 : Fin L → Fin n) (i : Fin L) : PosClass :=
  if len ≤ i.val then (if y0 i = eos then .eos else .tail)
  else if vOut ≤ (y0 i).val then .pointer else .content

/-- `pad_weight` on the tail, `1` elsewhere (`<eos>` included). src: scmd/model/objective.py:614-619 -/
def classWeight (padW : ℝ) : PosClass → ℝ
  | .tail => padW
  | _ => 1

/-- @mirror scmd.model.objective.PAD_NORMS (`objective.py:120`). `base` is gen-1; `content` is the A2 arm. -/
inductive PadNorm
  | base | weighted | content
  deriving Repr, DecidableEq

/-- The denominator's weight of one masked position with base weight `w`. src: scmd/model/objective.py:621-638 -/
def denomWeight (pn : PadNorm) (padW : ℝ) (c : PosClass) (w : ℝ) : ℝ :=
  match pn with
  | .base => w
  | .weighted => classWeight padW c * w
  | .content => if c = .content ∨ c = .pointer then w else 0

/-! ## 5. The generic denoiser and one example -/

/-- A denoiser conditioned on one example's TARGET and BASE: logits at every canvas position as a function of the
(noisy) canvas, and the support whose logits are finite. Gen-1's support is `[0, V_out + K)` minus `<mask>` and the
absent slots (`heads.py:131-257`); here it is anything. -/
structure Denoiser (L n : ℕ) where
  logits : (Fin L → Fin n) → Fin L → Vec n
  support : Fin L → Fin n → Bool

/-- One training row on a canvas of `L` positions (the length bucket) over `n = V_out + K` output ids (the K
bucket). `hn` places the specials inside the output space, so `<mask>`, `<eos>` and `<proof>` are ids of it. -/
structure Example (L n : ℕ) where
  hn : Scmd.Geometry.nSpecial ≤ n
  net : Denoiser L n
  proof : Fin L → Fin n
  len : ℕ

/-- `<mask>` (id 1) as an output id. -/
def Example.maskTok {L n : ℕ} (e : Example L n) : Fin n :=
  ⟨Scmd.Geometry.maskId, by have := e.hn; unfold Scmd.Geometry.maskId Scmd.Geometry.nSpecial at *; omega⟩
/-- `<eos>` (id 6) as an output id. -/
def Example.eosTok {L n : ℕ} (e : Example L n) : Fin n :=
  ⟨Scmd.Geometry.eosId, by have := e.hn; unfold Scmd.Geometry.eosId Scmd.Geometry.nSpecial at *; omega⟩
/-- `<proof>` (id 5), the AR arm's start symbol. -/
def Example.proofTok {L n : ℕ} (e : Example L n) : Fin n :=
  ⟨Scmd.Geometry.proofId, by have := e.hn; unfold Scmd.Geometry.proofId Scmd.Geometry.nSpecial at *; omega⟩

/-- @mirror scmd.model.objective.T_WEIGHTS (`objective.py:86-98`): `inv_t` (§6's `1/t`, gen-1), `flat` (weight 1),
`cart` (`ye2025dream` Eq. 5, context-adaptive, `cart_weights`). -/
inductive TWeight
  | invT | flat | cart
  deriving Repr, DecidableEq

/-- @mirror scmd.model.noise.BLOCK_UNITS (`noise.py:95-97`): how a block row is cut. -/
inductive BlockUnit
  | fixed | tactic
  deriving Repr, DecidableEq

/-- @mirror scmd.model.noise.BLOCK_LEN (`noise.py:94`). -/
def blockLenDefault : ℕ := 32

/-- The objective's knobs, every one `MdlmObjective` takes (the schedule is fixed: `LINEAR`, `noise.py:198`).
Fields past `eosTerminator` default to the shipped objective, bit for bit.
src: scmd/model/objective.py:458-523; scmd/train/run.py:3286-3291 (`_objective_for`) -/
structure ObjConfig where
  padW : ℝ
  padNorm : PadNorm
  eosTerminator : Bool
  tWeight : TWeight := .invT
  cartP : ℝ := 0
  cartPrefix : Bool := true
  pTac : ℝ := 0
  pBlock : ℝ := 0
  blockLen : ℕ := blockLenDefault
  blockUnit : BlockUnit := .fixed
  ptrAuxWeight : ℝ := 0

/-- `MdlmObjective.__init__`'s refusals, as a predicate: a configuration outside it raises `ObjectiveError` before
any step. src: scmd/model/objective.py:464-497 -/
def ObjConfig.Valid (c : ObjConfig) : Prop :=
  (0 ≤ c.pTac ∧ c.pTac ≤ 1) ∧ 0 ≤ c.ptrAuxWeight ∧ 0 < c.padW ∧
  (c.tWeight = .cart → 0 < c.cartP ∧ c.cartP < 1) ∧ (c.tWeight ≠ .cart → c.cartP = 0) ∧
  (0 ≤ c.pBlock ∧ c.pBlock ≤ 1) ∧ 1 ≤ c.blockLen ∧
  (c.pBlock = 0 → c.blockLen = blockLenDefault ∧ c.blockUnit = .fixed) ∧
  (0 < c.pBlock → c.tWeight ≠ .cart)

/-- What the position weights need to be nonnegative: CART's `p` in `[0, 1]` (implied by `Valid`). -/
def ObjConfig.WeightOk (c : ObjConfig) : Prop := c.tWeight = .cart → 0 ≤ c.cartP ∧ c.cartP ≤ 1

theorem ObjConfig.Valid.weightOk {c : ObjConfig} (h : c.Valid) : c.WeightOk := fun hc =>
  ⟨(h.2.2.2.1 hc).1.le, (h.2.2.2.1 hc).2.le⟩

/-- `MdlmObjective.reweighted`: any P17 weighting knob off its default. When false, `fold` is the shipped fold
(`objective.py:621-624`) — which the general `num`/`den` equal at `padW = 1`, `base` (`classWeight` is 1, the
denominator weight is the base weight). src: scmd/model/objective.py:562-566 -/
def ObjConfig.reweighted (c : ObjConfig) : Prop := c.tWeight ≠ .invT ∨ c.padW ≠ 1 ∨ c.padNorm ≠ .base

/-- Gen-1: `pad_weight = 0.1`, `pad_norm = "base"`, `eos_terminator = true` (`configs/pilot40m-v6.toml`). -/
def gen1 : ObjConfig := { padW := 1 / 10, padNorm := .base, eosTerminator := true }

/-- A2: the denominator counts content and pointer positions only (`objective.py:110-118`). -/
def a2 : ObjConfig := { gen1 with padNorm := .content }

/-- The held-out estimator's objective (in-loop and offline eval): DEFAULT weights (`pad_weight = 1`, `base`,
`inv_t`, no block-AR, no auxiliary) but the arm's TARGET (`eos_terminator`) and its `p_tac`.
src: scmd/eval/inloop.py:127-132 -/
def heldoutCfg (c : ObjConfig) : ObjConfig :=
  { padW := 1, padNorm := .base, eosTerminator := c.eosTerminator, pTac := c.pTac }

/-- Gen-1's held-out estimator: unit weights, base norm, the `<eos>` target. -/
theorem heldoutCfg_gen1 : heldoutCfg gen1 = { padW := 1, padNorm := .base, eosTerminator := true } := rfl

/-- The held-out estimator is never reweighted. -/
theorem heldoutCfg_not_reweighted (c : ObjConfig) : ¬ (heldoutCfg c).reweighted := by
  simp [ObjConfig.reweighted, heldoutCfg]

/-- A1-style `flat` arm and the CART arm, as configurations (P17, `configs/` sets them by `--set`). -/
def flatOf (c : ObjConfig) : ObjConfig := { c with tWeight := .flat }
def cartOf (c : ObjConfig) (p : ℝ) (pre : Bool := true) : ObjConfig :=
  { c with tWeight := .cart, cartP := p, cartPrefix := pre }

theorem gen1_valid : gen1.Valid := by
  refine ⟨by norm_num [gen1], by norm_num [gen1], by norm_num [gen1], fun h => ?_, fun _ => rfl, by norm_num [gen1],
    by decide, fun _ => ⟨rfl, rfl⟩, fun h => ?_⟩
  · simp [gen1] at h
  · simp [gen1] at h

theorem gen1_weightOk : gen1.WeightOk := gen1_valid.weightOk

/-! ## 5b. Per-position weights: `inv_t`, `flat`, `cart`, and the block row's factor -/

/-- @mirror scmd.model.objective._CART_TAIL_EPS (`objective.py:139-141`). -/
def cartTailEps : ℝ := 1 / 1000000

/-- CART's kernel reach `⌈log(ε/p) / log(1−p)⌉ + 1`. src: scmd/model/objective.py:411 -/
def cartReach (p : ℝ) : ℤ := ⌈Real.log (cartTailEps / p) / Real.log (1 - p)⌉ + 1

/-- The truncation `d_max = max(1, min(Ly − 1, reach))` (a negative reach truncates to 1, as in Python).
src: scmd/model/objective.py:412 -/
def cartDMax (L : ℕ) (p : ℝ) : ℕ := max 1 (min (L - 1) (cartReach p).toNat)

/-- `cart_weights` at position `n`: `½ Σ_{1 ≤ |n−i| ≤ d_max} 1[i unmasked] · p(1−p)^{|n−i|−1}` (the zero-padded
1-D convolution) plus, under `prefix`, the virtual clean token at `−1`'s `½ p (1−p)^n`.
src: scmd/model/objective.py:395-422 -/
def cartWeight {L : ℕ} (p : ℝ) (pre : Bool) (m : Fin L → Bool) (n : Fin L) : ℝ :=
  (1 / 2) * (∑ i : Fin L,
      if m i = false ∧ 1 ≤ Int.natAbs ((i.val : ℤ) - n.val) ∧ Int.natAbs ((i.val : ℤ) - n.val) ≤ cartDMax L p then
        p * (1 - p) ^ (Int.natAbs ((i.val : ℤ) - n.val) - 1)
      else 0) +
  (if pre then (1 / 2) * p * (1 - p) ^ n.val else 0)

theorem cartWeight_nonneg {L : ℕ} {p : ℝ} (h0 : 0 ≤ p) (h1 : p ≤ 1) (pre : Bool) (m : Fin L → Bool) (n : Fin L) :
    0 ≤ cartWeight p pre m n := by
  unfold cartWeight
  have hq : 0 ≤ 1 - p := by linarith
  refine add_nonneg (mul_nonneg (by norm_num) (Finset.sum_nonneg fun i _ => ?_)) ?_
  · split_ifs
    · exact mul_nonneg h0 (pow_nonneg hq _)
    · exact le_refl 0
  · split_ifs
    · exact mul_nonneg (mul_nonneg (by norm_num) h0) (pow_nonneg hq _)
    · exact le_refl 0

/-- The base weight of a scored position (`ScoredPositions.base_weights`): on a block row `n · w(t)` (`w = 1/t`
under `inv_t`, `1` under `flat`; `cart` is refused with blocks); on a token row `1/t`, `1` or CART's.
src: scmd/model/objective.py:589-607 -/
def baseWeight (cfg : ObjConfig) {L : ℕ} (d : Draw L) (i : Fin L) : ℝ :=
  match d.blk with
  | some b => (if cfg.tWeight = .invT then weight d.t else 1) * (b.nBlocks : ℝ)
  | none =>
    match cfg.tWeight with
    | .invT => weight d.t
    | .flat => 1
    | .cart => cartWeight cfg.cartP cfg.cartPrefix d.m i

theorem baseWeight_nonneg (cfg : ObjConfig) (hw : cfg.WeightOk) {L : ℕ} (d : Draw L) (ht : TimeOk d.t)
    (i : Fin L) : 0 ≤ baseWeight cfg d i := by
  unfold baseWeight
  rcases d.blk with _ | b
  · rcases htw : cfg.tWeight with _ | _ | _
    · exact (weight_pos ht).le
    · exact zero_le_one
    · exact cartWeight_nonneg (hw htw).1 (hw htw).2 _ _ _
  · refine mul_nonneg ?_ (Nat.cast_nonneg _)
    split_ifs
    · exact (weight_pos ht).le
    · exact zero_le_one

/-- Under `inv_t` on a token row the base weight is `1/t` — gen-1's. -/
theorem baseWeight_invT (cfg : ObjConfig) (h : cfg.tWeight = .invT) {L : ℕ} (d : Draw L) (hb : d.blk = none)
    (i : Fin L) : baseWeight cfg d i = 1 / d.t := by
  simp [baseWeight, hb, h, weight_eq]

/-- Under `flat` on a token row every scored position weighs 1. -/
theorem baseWeight_flat (cfg : ObjConfig) (h : cfg.tWeight = .flat) {L : ℕ} (d : Draw L) (hb : d.blk = none)
    (i : Fin L) : baseWeight cfg d i = 1 := by
  simp [baseWeight, hb, h]

theorem baseWeight_pos_invT (cfg : ObjConfig) (h : cfg.tWeight = .invT) {L : ℕ} (d : Draw L) (hb : d.blk = none)
    (ht : TimeOk d.t) (i : Fin L) : 0 < baseWeight cfg d i := by
  simp only [baseWeight, hb, h]; exact weight_pos ht

/-! ## 6. Per-example terms -/

section Terms

variable (cfg : ObjConfig) {L n : ℕ} (e : Example L n) (d : Draw L)

/-- The training target `y⁰`. src: scmd/model/objective.py:568-574 -/
def target : Fin L → Fin n := if cfg.eosTerminator then withEos e.eosTok e.proof e.len else e.proof

/-- Position class of `y⁰`. -/
def cls (i : Fin L) : PosClass := classOf Scmd.Geometry.vOut e.eosTok e.len (target cfg e) i

/-- The denoiser's CE at position `i` on the noisy canvas. src: scmd/model/objective.py:576-585, 308-313 -/
def ce (i : Fin L) : ℝ :=
  crossEntropyOn (e.net.support i) (e.net.logits (noisy e.maskTok (target cfg e) d) i) (target cfg e i)

/-- `loss_sum`: `Σ_{scored} c·w·CE` (`w` the base weight). src: scmd/model/objective.py:621-638, 208-247 -/
def num : ℝ := ∑ i, if d.scored i then classWeight cfg.padW (cls cfg e i) * baseWeight cfg d i * ce cfg e d i else 0

/-- `denom`: `Σ_{scored}` of the pad-norm's weight. src: scmd/model/objective.py:621-638 -/
def den : ℝ := ∑ i, if d.scored i then denomWeight cfg.padNorm cfg.padW (cls cfg e i) (baseWeight cfg d i) else 0

end Terms

/-! ## 7. The step loss -/

/-- One scored row of a step: its own canvas length and K bucket, its example and its draw. -/
structure Scored where
  L : ℕ
  n : ℕ
  ex : Example L n
  draw : Draw L

/-- `Σ loss_sum` over the step's rows (8 micro-batches × 8 in gen-1). An empty micro-batch adds `0` to both sums,
so dropping it is exact (`loop.py:1280-1296`). -/
def stepNum (cfg : ObjConfig) {B : ℕ} (xs : Fin B → Scored) : ℝ := ∑ b, num cfg (xs b).ex (xs b).draw
/-- `Σ denom`. -/
def stepDen (cfg : ObjConfig) {B : ℕ} (xs : Fin B → Scored) : ℝ := ∑ b, den cfg (xs b).ex (xs b).draw

/-- `L = Σ c·(1/t)·CE / Σ denom` — the step's logged loss and the function whose gradient is taken
(`loop.py:1313`: the gradient is scaled by `1/Σ denom` once). src: scmd/train/loop.py:1069-1130, 1301-1326 -/
def stepLoss (cfg : ObjConfig) {B : ℕ} (xs : Fin B → Scored) : ℝ := stepNum cfg xs / stepDen cfg xs

/-- The loop's guard: a step with `Σ denom ≤ 0` is skipped, not taken. src: scmd/train/loop.py:1301-1305 -/
def StepAdmitted (cfg : ObjConfig) {B : ℕ} (xs : Fin B → Scored) : Prop := 0 < stepDen cfg xs

/-- Every row's time is one the schedule produces. -/
def TimesOk {B : ℕ} (xs : Fin B → Scored) : Prop := ∀ b, TimeOk (xs b).draw.t

theorem classWeight_nonneg {padW : ℝ} (h : 0 ≤ padW) (c : PosClass) : 0 ≤ classWeight padW c := by
  cases c <;> simp [classWeight, h]

theorem denomWeight_nonneg (pn : PadNorm) {padW w : ℝ} (hp : 0 ≤ padW) (hw : 0 ≤ w) (c : PosClass) :
    0 ≤ denomWeight pn padW c w := by
  cases pn <;> simp only [denomWeight]
  · exact hw
  · exact mul_nonneg (classWeight_nonneg hp c) hw
  · split_ifs <;> simp [hw]

theorem num_nonneg (cfg : ObjConfig) (hp : 0 ≤ cfg.padW) (hw : cfg.WeightOk) {L n : ℕ} (e : Example L n)
    (d : Draw L) (ht : TimeOk d.t) : 0 ≤ num cfg e d := by
  unfold num
  refine Finset.sum_nonneg fun i _ => ?_
  split_ifs
  · exact mul_nonneg (mul_nonneg (classWeight_nonneg hp _) (baseWeight_nonneg cfg hw d ht i))
      (crossEntropyOn_nonneg _ _ _)
  · exact le_refl 0

theorem den_nonneg (cfg : ObjConfig) (hp : 0 ≤ cfg.padW) (hw : cfg.WeightOk) {L n : ℕ} (e : Example L n)
    (d : Draw L) (ht : TimeOk d.t) : 0 ≤ den cfg e d := by
  unfold den
  refine Finset.sum_nonneg fun i _ => ?_
  split_ifs
  · exact denomWeight_nonneg _ hp (baseWeight_nonneg cfg hw d ht i) _
  · exact le_refl 0

/-- **The step loss is nonnegative**, under every pad-norm (gen-1, A2, `weighted`) and every `t_weight`. -/
theorem stepLoss_nonneg (cfg : ObjConfig) (hp : 0 ≤ cfg.padW) (hw : cfg.WeightOk) {B : ℕ} (xs : Fin B → Scored)
    (ht : TimesOk xs) : 0 ≤ stepLoss cfg xs :=
  div_nonneg (Finset.sum_nonneg fun b _ => num_nonneg cfg hp hw _ _ (ht b))
    (Finset.sum_nonneg fun b _ => den_nonneg cfg hp hw _ _ (ht b))

theorem gen1_padW_nonneg : 0 ≤ gen1.padW := by norm_num [gen1]

/-- Gen-1's step loss is nonnegative. -/
theorem gen1_stepLoss_nonneg {B : ℕ} (xs : Fin B → Scored) (ht : TimesOk xs) : 0 ≤ stepLoss gen1 xs :=
  stepLoss_nonneg gen1 gen1_padW_nonneg gen1_weightOk xs ht

/-- A2's step loss is nonnegative. -/
theorem a2_stepLoss_nonneg {B : ℕ} (xs : Fin B → Scored) (ht : TimesOk xs) : 0 ≤ stepLoss a2 xs :=
  stepLoss_nonneg a2 gen1_padW_nonneg (fun h => by simp [a2, gen1] at h) xs ht

/-- Under `base`, a step with a scored position of positive weight is admitted: the loop never skips it. Under
`inv_t` on a token row the weight is positive (`baseWeight_pos_invT`). -/
theorem stepAdmitted_of_masked (cfg : ObjConfig) (hb : cfg.padNorm = .base) (hp : 0 ≤ cfg.padW)
    (hw : cfg.WeightOk) {B : ℕ} (xs : Fin B → Scored) (ht : TimesOk xs) (b : Fin B) (i : Fin (xs b).L)
    (hm : (xs b).draw.scored i = true) (hpos : 0 < baseWeight cfg (xs b).draw i) :
    StepAdmitted cfg xs := by
  unfold StepAdmitted stepDen
  have hrow : 0 < den cfg (xs b).ex (xs b).draw := by
    unfold den
    have hle := Finset.single_le_sum
      (f := fun j => if (xs b).draw.scored j then
        denomWeight cfg.padNorm cfg.padW (cls cfg (xs b).ex j) (baseWeight cfg (xs b).draw j) else 0)
      (fun j _ => by
        split_ifs
        · exact denomWeight_nonneg _ hp (baseWeight_nonneg cfg hw _ (ht b) j) _
        · exact le_refl 0) (Finset.mem_univ i)
    simp only [hm, ↓reduceIte, hb, denomWeight] at hle ⊢
    exact lt_of_lt_of_le hpos hle
  have hle := Finset.single_le_sum (f := fun b => den cfg (xs b).ex (xs b).draw)
    (fun b' _ => den_nonneg cfg hp hw _ _ (ht b')) (Finset.mem_univ b)
  exact lt_of_lt_of_le hrow hle

/-- The mixing weight of position `i` of row `b` when `c ≡ 1`: its base weight over the step's `Σ` of them. -/
def meanWeight (cfg : ObjConfig) {B : ℕ} (xs : Fin B → Scored) (b : Fin B) (i : Fin (xs b).L) : ℝ :=
  (if (xs b).draw.scored i then baseWeight cfg (xs b).draw i else 0) / stepDen cfg xs

/-- **With `c ≡ 1` and `pad_norm = base`, the step loss is a weighted mean of the scored CEs**: weights
`w_{b,i} / Σ w` (`1/t_b` under gen-1's `inv_t`), nonnegative, summing to one. -/
theorem stepLoss_weightedMean (cfg : ObjConfig) (hc : cfg.padW = 1) (hb : cfg.padNorm = .base)
    (hw : cfg.WeightOk) {B : ℕ} (xs : Fin B → Scored) (ht : TimesOk xs) (hadm : StepAdmitted cfg xs) :
    stepLoss cfg xs = ∑ b, ∑ i, meanWeight cfg xs b i * ce cfg (xs b).ex (xs b).draw i ∧
    (∀ b i, 0 ≤ meanWeight cfg xs b i) ∧ ∑ b, ∑ i, meanWeight cfg xs b i = 1 := by
  unfold StepAdmitted at hadm
  have hcw : ∀ c, classWeight cfg.padW c = 1 := fun c => by cases c <;> simp [classWeight, hc]
  refine ⟨?_, ?_, ?_⟩
  · unfold stepLoss stepNum meanWeight
    rw [Finset.sum_div]
    refine Finset.sum_congr rfl fun b _ => ?_
    unfold num
    rw [Finset.sum_div]
    refine Finset.sum_congr rfl fun i _ => ?_
    split_ifs
    · rw [hcw]; ring
    · simp
  · intro b i
    unfold meanWeight
    refine div_nonneg ?_ hadm.le
    split_ifs
    · exact baseWeight_nonneg cfg hw _ (ht b) i
    · exact le_refl 0
  · unfold meanWeight
    simp_rw [← Finset.sum_div]
    refine (div_eq_one_iff_eq hadm.ne').2 ?_
    unfold stepDen den
    refine Finset.sum_congr rfl fun b _ => Finset.sum_congr rfl fun i _ => ?_
    simp [hb, denomWeight]

/-! ## 7b. The pointer auxiliary (`ptr_aux_weight > 0`) — folded per MICRO-BATCH -/

/-- One micro-batch of a step: its rows and `aux`, the micro-batch's mean pointer BCE over its real slots
(`MdlmObjective._ptr_aux`; `ScmdReal/Arch.lean`'s `ptrAuxMean` computes it from the network).
src: scmd/model/objective.py:640-686 -/
structure MicroScored where
  B : ℕ
  rows : Fin B → Scored
  aux : ℝ := 0

/-- A micro-batch's `loss_sum` with the auxiliary folded in: `num + w · aux · denom`, so its ratio reads
`main_mean + w · aux_mean` (approximate across micro-batches, as the code says). src: scmd/model/objective.py:640-653 -/
def microNum (cfg : ObjConfig) (mb : MicroScored) : ℝ :=
  stepNum cfg mb.rows + cfg.ptrAuxWeight * mb.aux * stepDen cfg mb.rows

/-- A step's `Σ loss_sum` over its micro-batches. src: scmd/train/loop.py:1280-1296 -/
def stepNumMicro (cfg : ObjConfig) {M : ℕ} (mbs : Fin M → MicroScored) : ℝ := ∑ m, microNum cfg (mbs m)

/-- A step's `Σ denom` over its micro-batches (the auxiliary moves no denominator). -/
def stepDenMicro (cfg : ObjConfig) {M : ℕ} (mbs : Fin M → MicroScored) : ℝ := ∑ m, stepDen cfg (mbs m).rows

/-- At `ptr_aux_weight = 0` (gen-1) the auxiliary is inert: the micro-batch fold is the plain one. -/
theorem stepNumMicro_noAux (cfg : ObjConfig) (h : cfg.ptrAuxWeight = 0) {M : ℕ} (mbs : Fin M → MicroScored) :
    stepNumMicro cfg mbs = ∑ m, stepNum cfg (mbs m).rows := by
  simp [stepNumMicro, microNum, h]

/-! ## 7b'. A2's denominator coupling (R8) -/

/-- The numerator never reads the pad-norm: A2 and gen-1 share `Σ loss_sum`. -/
theorem stepNum_a2 {B : ℕ} (xs : Fin B → Scored) : stepNum a2 xs = stepNum gen1 xs := rfl

/-- **A2's loss is gen-1's rescaled by the denominator ratio** `D_base / D_content`, and so is its gradient
(`Optim.stepGrad` divides by the denominator once): the coupling that makes `clip_norm = 1` fire on most A2 steps
(`objective.py:110-118`). A2's pre-registered `clip_norm` rescale is the median of this ratio measured on a checkpoint
(`tools/measure/pad_norm_content.py`); it is not measured yet, so no A2 `clip_norm` is pinned here. -/
theorem stepLoss_a2 {B : ℕ} (xs : Fin B → Scored) (h : stepDen a2 xs ≠ 0) (h1 : stepDen gen1 xs ≠ 0) :
    stepLoss a2 xs = stepLoss gen1 xs * (stepDen gen1 xs / stepDen a2 xs) := by
  unfold stepLoss
  rw [stepNum_a2]
  field_simp

/-! ## 7b''. The shard contract and the logged diagnostics -/

/-- The shard contract: every gold id is inside the denoiser's support (never `<mask>`, never an absent slot). Off
it Lean's CE reads `0` where torch reads `+∞`. -/
def GoldSupported (cfg : ObjConfig) {L n : ℕ} (e : Example L n) : Prop :=
  ∀ i, e.net.support i (target cfg e i) = true

/-- Under the contract the CE is `−log p` of a strictly positive probability (no junk value). -/
theorem ce_of_goldSupported (cfg : ObjConfig) {L n : ℕ} (e : Example L n) (d : Draw L) (h : GoldSupported cfg e)
    (i : Fin L) : 0 < softmaxOn (e.net.support i) (e.net.logits (noisy e.maskTok (target cfg e) d) i) (target cfg e i) ∧
    ce cfg e d i = -Real.log (softmaxOn (e.net.support i) (e.net.logits (noisy e.maskTok (target cfg e) d) i)
      (target cfg e i)) := by
  refine ⟨?_, rfl⟩
  unfold softmaxOn
  simp only [h i, ↓reduceIte]
  refine div_pos (exp_pos _) ?_
  have := Finset.single_le_sum (f := fun j => if e.net.support i j then exp (e.net.logits (noisy e.maskTok (target cfg e) d) i j) else 0)
    (fun j _ => by split_ifs <;> simp [(exp_pos _).le]) (Finset.mem_univ (target cfg e i))
  simp only [h i, ↓reduceIte] at this
  exact lt_of_lt_of_le (exp_pos _) this

/-- @mirror scmd.model.objective.N_T_BUCKETS (`objective.py:84`). -/
def nTBuckets : ℕ := 10

/-- `t_bucket`: `⌊10 t⌋` clamped to `[0, 9]`. src: scmd/model/objective.py:203-205 -/
def tBucket (t : ℝ) : ℕ := min (nTBuckets - 1) ⌊t * nTBuckets⌋₊

/-- The per-bucket numerator of a row (`bucket_sums`): its `loss_sum` if its `t` falls in bucket `k`. The logged
`loss_t{k}` is `Σ bucketNum / Σ bucketDen` over the step. src: scmd/model/objective.py:229-238 -/
def bucketNum (cfg : ObjConfig) {L n : ℕ} (e : Example L n) (d : Draw L) (k : ℕ) : ℝ :=
  if tBucket d.t = k then num cfg e d else 0
def bucketDen (cfg : ObjConfig) {L n : ℕ} (e : Example L n) (d : Draw L) (k : ℕ) : ℝ :=
  if tBucket d.t = k then den cfg e d else 0

/-- The buckets partition the row: the ten bucket numerators sum to the row's numerator. -/
theorem sum_bucketNum (cfg : ObjConfig) {L n : ℕ} (e : Example L n) (d : Draw L) :
    ∑ k ∈ Finset.range nTBuckets, bucketNum cfg e d k = num cfg e d := by
  unfold bucketNum
  rw [Finset.sum_ite_eq]
  have : tBucket d.t < nTBuckets := by unfold tBucket nTBuckets; omega
  simp [Finset.mem_range.mpr this]

open scoped Classical in
/-- R9's two counts over a row's scored positions (`_pointer_counts`): positions whose joint argmax (first
maximiser over the support) is a pointer `≥ V_out`, and positions whose gold is. src: scmd/model/objective.py:321-343 -/
def ptrPredCount (cfg : ObjConfig) {L n : ℕ} (e : Example L n) (d : Draw L) : ℕ :=
  (Finset.univ.filter (fun i => d.scored i = true ∧
    ∃ j : Fin n, Scmd.Geometry.vOut ≤ j.val ∧ e.net.support i j = true ∧
      (∀ k, e.net.support i k = true → e.net.logits (noisy e.maskTok (target cfg e) d) i k ≤
        e.net.logits (noisy e.maskTok (target cfg e) d) i j) ∧
      (∀ k, k < j → e.net.support i k = true → e.net.logits (noisy e.maskTok (target cfg e) d) i k <
        e.net.logits (noisy e.maskTok (target cfg e) d) i j))).card

open scoped Classical in
def ptrGoldCount (cfg : ObjConfig) {L n : ℕ} (e : Example L n) (d : Draw L) : ℕ :=
  (Finset.univ.filter (fun i => d.scored i = true ∧ Scmd.Geometry.vOut ≤ (target cfg e i).val)).card

/-! ## 7c. Distributional claims (stated here; proved in `ScmdReal/Proofs/Objective.lean`) -/

/-- The product-Bernoulli law of the mask bits: the weight `Π_i (mask_prob t if m_i else 1 − mask_prob t)`. -/
def maskLaw {L : ℕ} (t : ℝ) (m : Fin L → Bool) : ℝ := ∏ i, if m i then maskProb t else 1 - maskProb t

/-- **Closed** (#35, `ScmdReal.Objective.Proofs.maskBitsBernoulli_holds`, `Measure.pi`): with `u_i` i.i.d. uniform on
`[0, 1)`, `maskBits t u` has law `maskLaw t` — i.e. the mask bits are
i.i.d. Bernoulli(`t`) (`noise.py:378-391`; the uniforms' i.i.d.-ness is torch's generator, outside this repo). -/
def MaskBitsBernoulliClaim : Prop :=
  ∀ (L : ℕ) (t : ℝ), TimeOk t → ∀ m : Fin L → Bool,
    MeasureTheory.volume {u : Fin L → ℝ | (∀ i, u i ∈ Set.Ico (0 : ℝ) 1) ∧ maskBits t u = m} =
      ENNReal.ofReal (maskLaw t m)

/-- **Closed** (#36, `ScmdReal.Objective.Proofs.nelboUnbiased_holds`): the NELBO estimator is unbiased under a
context-independent stub — for costs `c_i`,
`Σ_m maskLaw t m · Σ_{i : m_i} (1/t) c_i = Σ_i c_i` at every `t ∈ (0, 1]` (the `[S10]` closed form,
`tests/unit/test_model_nelbo.py`; for block rows, `noise.py:551-565`'s `n · w(t)` identity). -/
def NelboUnbiasedClaim : Prop :=
  ∀ (L : ℕ) (t : ℝ), 0 < t → t ≤ 1 → ∀ c : Fin L → ℝ,
    ∑ m : Fin L → Bool, maskLaw t m * ∑ i, (if m i then weight t * c i else 0) = ∑ i, c i

/-! ## 8. The A5 arm — autoregressive next-token CE on the natural positions -/

/-- @mirror scmd.model.objective.AR_SCORINGS (`objective.py:127`). A5 (`configs/ar40m-v6.toml`) is `natural`. -/
inductive ArScoring
  | all | natural
  deriving Repr, DecidableEq

/-- A causal network: the logits at `i` read only the input's prefix `[0, i]`. A property of the A5 decoder
(`causal = True`), named here so the objective can be stated generically. -/
def Causal {L n : ℕ} (net : Denoiser L n) : Prop :=
  ∀ x x' : Fin L → Fin n, ∀ i : Fin L, (∀ j : Fin L, j.val ≤ i.val → x j = x' j) → net.logits x i = net.logits x' i

section Ar

variable (sc : ArScoring) {L n : ℕ} (e : Example L n)

/-- The AR target: the proof under `all`, the proof with its `<eos>` under `natural`. src:
scmd/model/objective.py:733-743 -/
def arTarget : Fin L → Fin n := match sc with
  | .all => e.proof
  | .natural => withEos e.eosTok e.proof e.len

/-- Teacher forcing: position `i` reads `[<proof>, y⁰_0, …, y⁰_{i−1}]`. src: scmd/model/objective.py:789-791 -/
def arInput : Fin L → Fin n := fun i =>
  if h : i.val = 0 then e.proofTok else arTarget sc e ⟨i.val - 1, by omega⟩

/-- Scored positions: all under `all`; `i < min(len + 1, L)` under `natural`. src: scmd/model/objective.py:745-759 -/
def arScored (i : Fin L) : Bool := match sc with
  | .all => true
  | .natural => decide (i.val < e.len + 1)

/-- AR CE at position `i`. -/
def arCe (i : Fin L) : ℝ := crossEntropyOn (e.net.support i) (e.net.logits (arInput sc e) i) (arTarget sc e i)

/-- `loss_sum` of one AR row: unit weights. src: scmd/model/objective.py:783-805 -/
def arNum : ℝ := ∑ i, if arScored sc e i then arCe sc e i else 0
/-- `denom` of one AR row: the scored count. -/
def arDen : ℝ := ∑ i, if arScored sc e i then (1 : ℝ) else 0

end Ar

/-- One AR row of a step (no draw: the arm has no `t`). -/
structure ArScoredRow where
  L : ℕ
  n : ℕ
  ex : Example L n

/-- The A5 step loss: a per-scored-token mean over the step. -/
def arStepLoss (sc : ArScoring) {B : ℕ} (xs : Fin B → ArScoredRow) : ℝ :=
  (∑ b, arNum sc (xs b).ex) / (∑ b, arDen sc (xs b).ex)

theorem arStepLoss_nonneg (sc : ArScoring) {B : ℕ} (xs : Fin B → ArScoredRow) : 0 ≤ arStepLoss sc xs := by
  unfold arStepLoss
  refine div_nonneg (Finset.sum_nonneg fun b _ => Finset.sum_nonneg fun i _ => ?_)
    (Finset.sum_nonneg fun b _ => Finset.sum_nonneg fun i _ => ?_)
  · split_ifs
    · exact crossEntropyOn_nonneg _ _ _
    · exact le_refl 0
  · split_ifs <;> norm_num

/-- Causality makes the AR CE at `i` a function of the target's strict prefix `y⁰_{<i}` only: two rows agreeing
there (and sharing the network) score the same at `i`. -/
theorem arCe_prefix (sc : ArScoring) {L n : ℕ} (e e' : Example L n) (hnet : e.net = e'.net) (hc : Causal e.net)
    (i : Fin L) (hpre : ∀ j : Fin L, j.val < i.val → arTarget sc e j = arTarget sc e' j)
    (hgold : arTarget sc e i = arTarget sc e' i) : arCe sc e i = arCe sc e' i := by
  unfold arCe
  have hin : e.net.logits (arInput sc e) i = e.net.logits (arInput sc e') i := by
    refine hc _ _ i fun j hj => ?_
    unfold arInput
    by_cases h0 : j.val = 0
    · simp [h0, Example.proofTok]
    · simp only [h0, ↓reduceDIte]
      exact hpre _ (by simp; omega)
  rw [hin, hgold, hnet]

end ScmdReal.Objective
