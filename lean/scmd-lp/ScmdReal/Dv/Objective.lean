import ScmdReal.Dv.Arch
import ScmdReal.Objective.Variants

/-!
# Dv.Objective — `DvObjective` over ℝ: R14's coupled draw, the DV classes, `loss_sum` and `denom`

A6's objective (`scmd.model.objective.DvObjective`) is §6's `1/t` masked cross-entropy over the joint DV columns,
with exactly two knobs beyond `p_tac` — `eos_terminator` and `pad_weight` (`run._dv_objective_for` REFUSES every
other knob on a DV tier: `pad_norm ≠ "base"`, `t_weight`, `cart_p`, `p_block`, `ptr_aux_weight`). Per scored row:

* the TARGET is the gold proof in joint columns, with `<eos>` written at the proof's end under `eos_terminator`
  (`with_eos`, `MdlmObjective`'s one definition; `<eos>` is a static column);
* the DRAW is a time `t` and mask bits. R14 (`corrupt_coupled`) draws ONE coin per merged unit — a proof
  declaration and its uses are one unit — so every position is still masked with probability `t` and the `1/t`
  weight is unchanged; the bits are an input here (the objective's `torch.Generator(seed)` stream, the External's
  state), and `coupledMaskBits` (`Objective/Variants.lean`) says how they are made;
* the CLASSES (`dv_position_classes`): tail past the proof, `<eos>` at a tail `<eos>`, POINTER a pointer at a
  DECLARATION (`Layout.isPointer` — never an ALLOCATE, which is content), content otherwise;
* the FOLD: `loss_sum = Σ_masked c · (1/t) · CE`, `c = pad_weight` on the tail and `1` elsewhere;
  `denom = Σ_masked 1/t` (`pad_norm = "base"`'s denominator; at `pad_weight = 1` both are the base weights).

**`dvNum_eq` / `dvDen_eq`**: the fold IS `ScmdReal.Objective`'s `num`/`den` at `dvCfg eos padW` (`base`, `inv_t`, no
block, no auxiliary) over the row read as an `Objective.Example` whose network is A6's (`Dv.objNet`) — the
docstring's "the estimator is `MdlmObjective`'s at its defaults". The classes differ (`classOf`'s pointer is
`≥ V_out`, an ALLOCATE included) and the fold does not care: both weights read only whether a position is TAIL.

**`dvDen_indep`**: the denominator reads the draw alone — never the network, never the target — so the loop's
`empty_step` rule (`Σ denom ≤ 0`) is the same at every θ (`DvDenIndepClaim`).

A micro-batch every example of which the producer refused at load (`DV_EMPTY`) scores nothing: `0` in both sums
(`DvObjective.terms`'s empty `LossTerms`).

Sources (`~/LeanDLLM-lp2`, `47b70ba`): `scmd/model/objective.py:946-1060` (`DV_EMPTY`, `dv_position_classes`,
`DvObjective`), `:208-247, 295-318` (`_terms_from_positions`, the gather, the CE), `scmd/model/noise.py:417-513`
(`coupled_unit_index`, `corrupt_coupled`), `scmd/train/run.py:3294-3315` (`_dv_objective_for`),
`scmd/train/dv.py:160-176` (`couple_of`).
-/

noncomputable section

open Real Scmd.Geometry

namespace ScmdReal.Dv

open ScmdReal

variable {h dk nEnc nDec : ℕ} {s : Shape}

/-! ## One scored row -/

/-- One scored row of a DV micro-batch: the example, the gold proof in joint columns (`<pad>` past its length), its
length (`proof_mask.sum()`), R14's `couple_of` (the declaration's position at each proof use of a PROOF declaration),
and its draw: the time and the mask bits. src: scmd/train/dv.py:150-176, scmd/model/objective.py:1013-1032 -/
structure Row (s : Shape) where
  ex : Example s
  proof : Fin s.Ly → OutId s
  len : ℕ
  couple : Fin s.Ly → Option (Fin s.Ly)
  t : ℝ
  m : Fin s.Ly → Bool

/-- The training target: the gold proof, with `<eos>` at its end under `eos_terminator`.
src: scmd/model/objective.py:1004-1011 (`with_eos`, `objective.py:354-373`) -/
def Row.target (eos : Bool) (r : Row s) : DvCanvas s :=
  if eos then Objective.withEos (eosOut s) r.proof r.len else r.proof

/-- The noisy canvas `y_t`: `<mask>` at every drawn position. src: scmd/model/noise.py:510 -/
def Row.noisy (eos : Bool) (r : Row s) : DvCanvas s := Objective.corrupt (maskOut s) (r.target eos) r.m

/-- `dv_position_classes`. src: scmd/model/objective.py:953-966 -/
def dvClass (y0 : DvCanvas s) (len : ℕ) (i : Fin s.Ly) : Objective.PosClass :=
  if len ≤ i.val then (if y0 i = eosOut s then .eos else .tail)
  else if s.layout.isPointer (y0 i).val then .pointer else .content

/-- The CE at a masked position: A6's joint logits on the noisy canvas, under the training support.
src: scmd/model/objective.py:1036-1043, 308-313 -/
def Row.ce (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (eos : Bool) (r : Row s) (i : Fin s.Ly) : ℝ :=
  crossEntropyOn (supportTrain r.ex (r.noisy eos) i) (jointLogits P α Lstar r.ex (r.noisy eos) i) (r.target eos i)

/-- The class weight of `fold`: `pad_weight` on the tail, `1` elsewhere. src: scmd/model/objective.py:1048-1058 -/
def foldWeight (padW : ℝ) (c : Objective.PosClass) : ℝ := if c = .tail then padW else 1

/-- **`loss_sum`** of one row. src: scmd/model/objective.py:1048-1058, 228 -/
def Row.num (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (eos : Bool) (padW : ℝ) (r : Row s) : ℝ :=
  ∑ i, if r.m i then foldWeight padW (dvClass (r.target eos) r.len i) * Objective.weight r.t * r.ce P α Lstar eos i
    else 0

/-- **`denom`** of one row: the base weights `1/t` of its masked positions. src: scmd/model/objective.py:224, 1057 -/
def Row.den (r : Row s) : ℝ := ∑ i, if r.m i then Objective.weight r.t else 0

/-! ## The row as `ScmdReal.Objective`'s -/

/-- The row as an `Objective.Example` whose network is A6's, its support read on the row's noisy canvas. -/
def Row.objExample (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (eos : Bool) (r : Row s) :
    Objective.Example s.Ly (nOut s) where
  hn := le_trans (by decide) (dvVOut_le_nOut s)
  net := objNet P α Lstar r.ex (r.noisy eos)
  proof := r.proof
  len := r.len

/-- The row's draw: its time and bits, no block (`p_block` is refused on a DV tier). -/
def Row.draw (r : Row s) : Objective.Draw s.Ly := { t := r.t, m := r.m }

/-- The row as a scored row of the generic objective. -/
def Row.scored (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (eos : Bool) (r : Row s) : Objective.Scored :=
  { L := s.Ly, n := nOut s, ex := r.objExample P α Lstar eos, draw := r.draw }

theorem Row.eosTok (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (eos : Bool) (r : Row s) :
    (r.objExample P α Lstar eos).eosTok = eosOut s := rfl

theorem Row.maskTok (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (eos : Bool) (r : Row s) :
    (r.objExample P α Lstar eos).maskTok = maskOut s := rfl

/-- The generic objective's target of the row is the row's. -/
theorem Row.target_eq (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (eos : Bool) (padW : ℝ) (r : Row s) :
    Objective.target (Objective.dvCfg eos padW) (r.objExample P α Lstar eos) = r.target eos := by
  simp only [Objective.target, Objective.dvCfg, Row.target, Row.eosTok]
  rfl

/-- **The two class rules agree on what the fold reads**: a position is TAIL under `dv_position_classes` exactly when
it is TAIL under `position_classes`, so the class weight is the same. -/
theorem foldWeight_eq (padW : ℝ) (y0 : DvCanvas s) (len : ℕ) (i : Fin s.Ly) :
    foldWeight padW (dvClass y0 len i) =
      Objective.classWeight padW (Objective.classOf vOut (eosOut s) len y0 i) := by
  unfold dvClass Objective.classOf foldWeight Objective.classWeight
  split_ifs <;> simp_all

/-- **`DvObjective`'s `loss_sum` is `MdlmObjective`'s at `dvCfg`** over the row read as a generic example. -/
theorem dvNum_eq (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (eos : Bool) (padW : ℝ) (r : Row s) :
    r.num P α Lstar eos padW =
      Objective.num (Objective.dvCfg eos padW) (r.objExample P α Lstar eos) r.draw := by
  unfold Row.num Objective.num
  refine Finset.sum_congr rfl fun i _ => ?_
  have hsc : r.draw.scored i = r.m i := Objective.Draw.scored_none _ rfl i
  rw [hsc]
  split_ifs with hm
  · have hbw : Objective.baseWeight (Objective.dvCfg eos padW) r.draw i = Objective.weight r.t := by
      simp [Objective.baseWeight, Row.draw, Objective.dvCfg]
    have hce : Objective.ce (Objective.dvCfg eos padW) (r.objExample P α Lstar eos) r.draw i =
        r.ce P α Lstar eos i := by
      unfold Objective.ce Row.ce
      rw [Row.target_eq P α Lstar eos padW r, Objective.noisy_none _ _ _ rfl]
      rfl
    rw [hbw, hce]
    congr 2
    rw [foldWeight_eq]
    unfold Objective.cls
    rw [Row.target_eq P α Lstar eos padW r]
    rfl
  · rfl

/-- **`DvObjective`'s `denom` is `MdlmObjective`'s at `dvCfg`** (`pad_norm = "base"`). -/
theorem dvDen_eq (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (eos : Bool) (padW : ℝ) (r : Row s) :
    r.den = Objective.den (Objective.dvCfg eos padW) (r.objExample P α Lstar eos) r.draw := by
  unfold Row.den Objective.den
  refine Finset.sum_congr rfl fun i _ => ?_
  have hsc : r.draw.scored i = r.m i := Objective.Draw.scored_none _ rfl i
  rw [hsc]
  split_ifs
  · simp [Objective.denomWeight, Objective.dvCfg, Objective.baseWeight, Row.draw]
  · rfl

/-- `MdlmObjective`'s `denom` never reads the network: two examples with the same proof and length have the same
denominator under every configuration. -/
theorem den_net_indep {L n : ℕ} (cfg : Objective.ObjConfig) (e e' : Objective.Example L n)
    (hp : e.proof = e'.proof) (hl : e.len = e'.len) (d : Objective.Draw L) :
    Objective.den cfg e d = Objective.den cfg e' d := by
  obtain ⟨hn, net, proof, len⟩ := e
  obtain ⟨hn', net', proof', len'⟩ := e'
  simp only at hp hl
  subst hp hl
  rfl

/-! ## Micro-batches and the step -/

/-- One A6 micro-batch: `DV_EMPTY` (every example refused at load, `n` of them), or the collated rows at their
bucketed shape. src: scmd/train/dv_source.py:317-333, scmd/model/objective.py:946-950 -/
inductive Micro
  | empty (n : ℕ)
  | rows (s : Shape) (rs : List (Row s))

/-- A micro-batch's `loss_sum`: `0` for `DV_EMPTY` (`terms`' empty `LossTerms`). src: scmd/model/objective.py:1053-1060 -/
def Micro.num (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (eos : Bool) (padW : ℝ) : Micro → ℝ
  | .empty _ => 0
  | .rows _ rs => (rs.map (Row.num P α Lstar eos padW)).sum

/-- A micro-batch's `denom`. -/
def Micro.den : Micro → ℝ
  | .empty _ => 0
  | .rows _ rs => (rs.map Row.den).sum

/-- **A step's `Σ loss_sum`** over its micro-batches. src: scmd/train/loop.py:1280-1296 -/
def stepNum (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (eos : Bool) (padW : ℝ) (ms : List Micro) : ℝ :=
  (ms.map (Micro.num P α Lstar eos padW)).sum

/-- **A step's `Σ denom`.** src: scmd/train/loop.py:1299-1313 -/
def stepDen (ms : List Micro) : ℝ := (ms.map Micro.den).sum

/-- The step's rows, every micro-batch's in order, as scored rows of the generic objective. -/
def stepScored (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (eos : Bool) (ms : List Micro) :
    List Objective.Scored :=
  ms.flatMap fun
    | .empty _ => []
    | .rows _ rs => rs.map (Row.scored P α Lstar eos)

theorem sum_fin_list (xs : List Objective.Scored) (f : Objective.Scored → ℝ) :
    (∑ j : Fin xs.length, f xs[j]) = (xs.map f).sum := by
  rw [← List.sum_ofFn]
  congr 1
  exact List.ext_get (by simp) (by simp)

/-- **`DvObjective` over a step is `MdlmObjective`'s `stepNum` at `dvCfg`** over the step's rows. -/
theorem stepNum_eq (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (eos : Bool) (padW : ℝ) (ms : List Micro) :
    stepNum P α Lstar eos padW ms =
      ((stepScored P α Lstar eos ms).map fun x => Objective.num (Objective.dvCfg eos padW) x.ex x.draw).sum := by
  induction ms with
  | nil => rfl
  | cons m ms ih =>
    simp only [stepNum, stepScored, List.map_cons, List.sum_cons, List.flatMap_cons, List.map_append,
      List.sum_append] at ih ⊢
    rw [← ih]
    congr 1
    cases m with
    | empty n => rfl
    | rows s rs =>
      simp only [Micro.num, List.map_map]
      congr 1
      refine List.map_congr_left fun r _ => ?_
      exact dvNum_eq P α Lstar eos padW r

/-- **And its `Σ denom`.** -/
theorem stepDen_eq (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (eos : Bool) (padW : ℝ) (ms : List Micro) :
    stepDen ms =
      ((stepScored P α Lstar eos ms).map fun x => Objective.den (Objective.dvCfg eos padW) x.ex x.draw).sum := by
  induction ms with
  | nil => rfl
  | cons m ms ih =>
    simp only [stepDen, stepScored, List.map_cons, List.sum_cons, List.flatMap_cons, List.map_append,
      List.sum_append] at ih ⊢
    rw [← ih]
    congr 1
    cases m with
    | empty n => rfl
    | rows s rs =>
      simp only [Micro.den, List.map_map]
      congr 1
      refine List.map_congr_left fun r _ => ?_
      exact dvDen_eq P α Lstar eos padW r

/-- The same in `Objective.stepNum`'s indexed form. -/
theorem stepNum_eq_objective (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (eos : Bool) (padW : ℝ)
    (ms : List Micro) :
    stepNum P α Lstar eos padW ms =
      Objective.stepNum (Objective.dvCfg eos padW)
        (fun j : Fin (stepScored P α Lstar eos ms).length => (stepScored P α Lstar eos ms)[j]) := by
  rw [stepNum_eq, Objective.stepNum, sum_fin_list (stepScored P α Lstar eos ms)
    (fun x => Objective.num (Objective.dvCfg eos padW) x.ex x.draw)]

theorem stepDen_eq_objective (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (eos : Bool) (padW : ℝ)
    (ms : List Micro) :
    stepDen ms =
      Objective.stepDen (Objective.dvCfg eos padW)
        (fun j : Fin (stepScored P α Lstar eos ms).length => (stepScored P α Lstar eos ms)[j]) := by
  rw [stepDen_eq P α Lstar eos padW, Objective.stepDen, sum_fin_list (stepScored P α Lstar eos ms)
    (fun x => Objective.den (Objective.dvCfg eos padW) x.ex x.draw)]

/-- A step of `DV_EMPTY` micro-batches only scores nothing: `Σ denom = 0`, so the loop skips it (`empty_step`). -/
theorem stepDen_empty (ns : List ℕ) : stepDen (ns.map Micro.empty) = 0 := by
  induction ns with
  | nil => rfl
  | cons n ns ih => simpa [stepDen, Micro.den] using ih

/-! ## R14: the coupled draw keeps D6 -/

/-- R14's draw (`corrupt_coupled`): each position reads the uniform at its merged unit's representative `rep`; the
representatives merge each proof use with its declaration (`couple_of`). src: scmd/model/noise.py:417-513 -/
def Row.CoupledDraw (r : Row s) (rep : Fin s.Ly → Fin s.Ly) (u : Fin s.Ly → ℝ) : Prop :=
  r.m = Objective.coupledMaskBits r.t rep u ∧ ∀ q p, r.couple q = some p → rep q = rep p

/-- **D6 by construction**: under R14's draw a proof use and its declaration are masked together — no draw leaves a
use visible with its declaration masked (`lc`'s DV5). -/
theorem Row.coupled_D6 (r : Row s) (rep : Fin s.Ly → Fin s.Ly) (u : Fin s.Ly → ℝ) (hr : r.CoupledDraw rep u)
    (q p : Fin s.Ly) (hc : r.couple q = some p) : r.m q = r.m p := by
  rw [hr.1]
  exact Objective.coupledMaskBits_shared r.t rep u q p (hr.2 q p hc)

/-- The objective's weights are those of the generic objective's validity: `dvCfg` with a positive `pad_weight` is
`Valid` (the `ObjectiveError` refusals of `DvObjective.__init__` for `pad_weight ≤ 0`). -/
theorem dvCfg_valid (eos : Bool) (padW : ℝ) (hp : 0 < padW) : (Objective.dvCfg eos padW).Valid := by
  refine ⟨by norm_num [Objective.dvCfg], by norm_num [Objective.dvCfg], hp, fun h => ?_, fun _ => rfl,
    by norm_num [Objective.dvCfg], by norm_num [Objective.dvCfg, Objective.blockLenDefault], fun _ => ⟨rfl, rfl⟩,
    fun h => ?_⟩
  · simp [Objective.dvCfg] at h
  · norm_num [Objective.dvCfg] at h

end ScmdReal.Dv
