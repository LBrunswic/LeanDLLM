import ScmdReal.Gpu

/-!
# Gpu.Discrete — the GPU's DISCRETE fields as a computable model, and the replayable link

Ruling R-LP-1 (`RULINGS.md`) keeps the ℝ model at ε = 0 (`ScmdReal.Gpu.model0`). At ε = 0 `near` is equality on every
field (`ScmdReal.Gpu.near0_iff`), so replaying a real fp32 log against it refutes, stickily
(`ScmdReal.Gpu.replay_head_refuted`). This file is the second half of the TWO-LINK DESIGN:

* **`GpuLinkIdeal S E R`** (`ScmdReal.Gpu`): the ℝ link at ε = 0, a PREMISE of every transfer theorem, never replayed.
* **`GpuLinkDiscrete D E' R'`** (here): a link about the DISCRETE fields only — a refusal's exit code; a training
  launch's exit code, the steps of its step rows, its skipped steps, its eval rows' `(step, name, n)`, and its
  checkpoints' `(step, epoch, data position, RNG, ema_n_updates)`; a draw's exit code and its records'
  `(target, row, draw)`; a text control's exit code and its records' `(target, row, draw, excluded)`. Its model `modelDiscrete D` is COMPUTABLE (`near` is decidable equality on `DObs`), so a log is
  replayed against it by evaluation: `Gpu.Observable.readDiscrete` reads the same ustar bundle into a `DObs`, and
  `Core.replay`/`Core.status` evaluate (`ScmdReal.Gpu.Observable.replay_discrete_refusal`, by `decide`).

The discrete model is parametrised by `DSetup`: the seed-derived DISCRETE facts of the run (which attempts step, the
data positions and RNG snapshots, the held-out row counts, the view rows) and computable stand-ins for the ℝ domain's
undecidable conditions. `Agrees S D` states that they are the ℝ setup's; under it the ideal link IMPLIES the discrete
one (`discrete_of_ideal`), because the discrete prediction is the projection of the ℝ one (`predict_obsD`). The
converse is false (the discrete link says nothing about values), which is the point: it is the part of the ε = 0
idealisation a fp32 card can actually corroborate.

Sources: as `ScmdReal.Gpu` (`scmd/train/run.py:2550-2600, 3486-3491`, `scmd/train/loop.py:1301-1447`,
`scmd/eval/v5e_draw.py:228-419`).
-/

namespace ScmdReal.Gpu.Discrete

open ScmdReal.Gpu

/-! ## 1. The discrete surface -/

/-- A checkpoint's discrete fields: its meta's `step`, `epoch`, `data_position`, `rng` and `ema_n_updates`. -/
structure DCkpt where
  step : Nat
  epoch : Nat
  position : DataPos
  rng : String
  emaNUpdates : Nat
  deriving DecidableEq, Repr

/-- A training launch's discrete record. -/
structure DTrained where
  exit : Nat
  steps : List Nat
  skipped : List Nat
  evals : List (Nat × String × Nat)
  ckpts : List DCkpt
  deriving DecidableEq, Repr

/-- What comes back, at the discrete fields only. -/
inductive DObs
  | refused (exit : Nat)
  | trained (r : DTrained)
  | drawn (exit : Nat) (records : List (String × Nat × Nat))
  | controlled (exit : Nat) (records : List (String × Nat × Nat × Bool))
  deriving DecidableEq, Repr

/-- What is sent, at what the discrete model reads: the launch itself, and the STEP of the checkpoint file it names
(`--branch-from`'s trunk, the `--run`/`--step` checkpoint). -/
inductive DInput
  | train (l : Launch) (trunkStep : Option Nat)
  | draw (l : DrawLaunch) (ckStep : Nat) (targets : List String)

/-- The discrete surface. -/
abbrev dsurface : Core.Surface := { Input := DInput, Obs := DObs }

/-! ## 2. Projections from the ℝ surface -/

variable {ι : Type}

/-- A checkpoint's discrete fields. -/
def ckptD (c : Checkpoint ι) : DCkpt := ⟨c.step, c.epoch, c.position, c.rng, c.emaNUpdates⟩

/-- An eval row's discrete fields. -/
def evD (r : EvalRow) : Nat × String × Nat := (r.step, r.name, r.n)

/-- A draw record's key. -/
def recD (r : DrawRecord) : String × Nat × Nat := (r.target, r.row, r.draw)

/-- A control record's key and its `excluded` flag. -/
def ctrlD (r : ControlRecord) : String × Nat × Nat × Bool := (r.target, r.row, r.draw, r.excluded)

/-- A training record's discrete fields. -/
def _root_.ScmdReal.Gpu.Trained.toDT (t : Trained ι) : DTrained :=
  ⟨t.exit, t.steps.map (·.step), t.skipped, t.evals.map evD, t.ckpts.map ckptD⟩

/-- An observation's discrete fields. -/
def obsD : Obs ι → DObs
  | .refused e => .refused e
  | .trained t => .trained t.toDT
  | .drawn e rs => .drawn e (rs.map recD)
  | .controlled e rs => .controlled e (rs.map ctrlD)

/-- An input's discrete part. -/
def inputD : Input ι → DInput
  | .train l trunk => .train l (trunk.map (·.step))
  | .draw l ck ts => .draw l ck.step ts

/-! ## 3. The discrete setup and model -/

/-- The run's discrete, seed-derived facts and computable stand-ins for the ℝ domain's conditions:
* `models l`: the setup models launch `l` (its tier, arm, AdamW/clip/EMA: `Setup.Matches`, `Setup.armModelled`);
* `batchesOk l`: every stream batch and held-out chunk of `l` is in the geometry (or the arm is A6's);
* `stepOk l a`: attempt `a` of `l` has a scored position (`Σ denom > 0`; else it is skipped, `empty_step`);
* `finite l a`: on the card, attempt `a`'s losses and gradient norms are finite — the loss of every non-empty
  micro-batch, the pre-clip norm, and under SAM the second pass's loss, `Σ denom` and norm (else it is skipped,
  `nonfinite_step`); an fp fact of the card, never of ℝ (default: always);
* `position pop seed a`, `rng seed a`: a checkpoint's data position and RNG snapshot after `a` attempts;
* `evalN l p`: population `p`'s held-out row count;
* `samplerOk l`: the draw's sampler is the one of the setup's arm (`Setup.samplerFollowed`);
* `rowOf k`: the view row of a population name (`rows_for`); `targetOk l row`: its one-row batch is in the geometry;
* for the text controls: `controlOk l`: the setup and the `--config` are flat (`Setup.controlFollowed`'s first two
  conjuncts); `controlLoads l row`: the target's eval load succeeds; `corruptExcluded l row`: it has nothing to corrupt;
  `corruptDecodes l row`: every near miss decodes. -/
structure DSetup where
  models : Launch → Bool
  batchesOk : Launch → Bool
  stepOk : Launch → Nat → Bool
  finite : Launch → Nat → Bool := fun _ _ => true
  position : Population → Nat → Nat → DataPos
  rng : Nat → Nat → String
  evalN : Launch → String → Nat
  samplerOk : DrawLaunch → Bool
  rowOf : String → Option Nat
  targetOk : DrawLaunch → Nat → Bool
  controlOk : DrawLaunch → Bool := fun _ => false
  controlLoads : DrawLaunch → Nat → Bool := fun _ _ => false
  corruptExcluded : DrawLaunch → Nat → Bool := fun _ _ => false
  corruptDecodes : DrawLaunch → Nat → Bool := fun _ _ => true

/-- The outcome of trying for one step, discretely. -/
inductive DTried
  | stepped (skips : List Nat) (next : Nat)
  | diverged (skips : List Nat)
  deriving DecidableEq, Repr

def DTried.skip (s : Nat) : DTried → DTried
  | .stepped sk a => .stepped (s :: sk) a
  | .diverged sk => .diverged (s :: sk)

namespace DSetup

variable (D : DSetup)

/-- **Python's skip/abort rule** (`Trainer.run_step` → `_abort`, `scmd/train/loop.py:1278-1361, 1405-1430`):
an attempt STEPS iff it has a scored position and every value the step reads is finite. It is skipped (no
parameter, moment, EMA or step-counter update; the cursor not rewound; `n_skipped` and the streak advance) on
* `empty_step` — every micro-batch empty, `Σ denom ≤ 0` (`:1300-1304`): `stepOk = false`;
* `nonfinite_step` — a non-finite micro-batch loss (`:1294-1295`), a non-finite pre-clip norm (`:1320-1322`), a
  non-finite SAM loss or SAM `Σ denom ≤ 0` (`:1342-1352`), or a non-finite SAM norm (`:1360-1362`): `finite = false`;
and the run ABORTS (`TrainingDiverged`, exit 1) when the streak of consecutive skips exceeds
`max_nonfinite_streak` (`maxNonfiniteStreak`, `:1414-1418`), whichever event made each skip.
`DSetup.tryStep` is that rule; the ℝ `Setup.tryStep` has only the first clause (over ℝ nothing is non-finite,
idealisation (v) of `ScmdReal.Gpu`). -/
def stepsAt (l : Launch) (a : Nat) : Bool := D.stepOk l a && D.finite l a

/-- `Setup.tryStep`, discretely: `k` skips left, attempt `a`, step `s`. -/
def tryStep (l : Launch) : Nat → Nat → Nat → DTried
  | k, a, s =>
    if D.stepsAt l a then .stepped [] (a + 1)
    else match k with
      | 0 => .diverged []
      | k + 1 => (tryStep l k (a + 1) s).skip s

/-- A non-finite attempt is SKIPPED, not stepped, with streak budget left (`nonfinite_step`). -/
theorem tryStep_nonfinite (l : Launch) (k a s : Nat) (h : D.finite l a = false) :
    D.tryStep l (k + 1) a s = (D.tryStep l k (a + 1) s).skip s := by
  have : D.stepsAt l a = false := by simp [stepsAt, h]
  rw [tryStep]; simp [this]

/-- With no streak budget left a non-finite attempt ABORTS the run (`TrainingDiverged`). -/
theorem tryStep_nonfinite_diverges (l : Launch) (a s : Nat) (h : D.finite l a = false) :
    D.tryStep l 0 a s = .diverged [] := by
  have : D.stepsAt l a = false := by simp [stepsAt, h]
  rw [tryStep]; simp [this]

/-- `Setup.evalRows`, discretely. -/
def evalRows (l : Launch) (s : Nat) : List (Nat × String × Nat) :=
  ("" :: l.evalSplits).map fun p => (s, if p = "" then "heldout_loss" else "heldout_loss/" ++ p, D.evalN l p)

/-- `Setup.ckptOf`, discretely. -/
def ckptOf (l : Launch) (s a : Nat) : DCkpt :=
  let pos := D.position l.population l.seed a
  ⟨s, pos.epoch, pos, D.rng l.seed a, s⟩

/-- `Setup.runSteps`, discretely: the record, the step reached, the next attempt. -/
def runSteps (l : Launch) : Nat → Nat → Nat → DTrained × Nat × Nat
  | 0, a, s => (⟨0, [], [], [], []⟩, s, a)
  | n + 1, a, s =>
    match D.tryStep l maxNonfiniteStreak a s with
    | .diverged sk => (⟨1, [], sk, [], []⟩, s, a)
    | .stepped sk a' =>
      let ev := if l.eval.due (s + 1) then D.evalRows l (s + 1) else []
      let ck := if (s + 1) % l.ckptInterval = 0 then [D.ckptOf l (s + 1) a'] else []
      let rest := runSteps l n a' (s + 1)
      (⟨rest.1.exit, (s + 1) :: rest.1.steps, sk ++ rest.1.skipped, ev ++ rest.1.evals, ck ++ rest.1.ckpts⟩, rest.2)

/-- `Setup.startOf`'s step. -/
def startStep (l : Launch) (trunk : Option Nat) (s : Nat) : Nat :=
  if l.branchFrom ≠ "" then trunk.getD s else if l.resume then s else 0

/-- `Setup.runLaunch`, discretely. -/
def runLaunch (l : Launch) (trunk : Option Nat) (s : Nat) : DTrained × Nat :=
  let s0 := startStep l trunk s
  let ev0 := if s0 = 0 ∧ l.eval.due 0 = true then D.evalRows l s0 else []
  let r := D.runSteps l (l.want s0) s0 s0
  let tr := r.1
  let final := if tr.exit = 0 ∧ (tr.ckpts.getLast?.map (·.step)) ≠ some r.2.1 then [D.ckptOf l r.2.1 r.2.2] else []
  (⟨tr.exit, tr.steps, tr.skipped, ev0 ++ tr.evals, tr.ckpts ++ final⟩, r.2.1)

/-- A draw's record keys: per resolving target, `n` draws. -/
def drawKeys (l : DrawLaunch) (keys : List String) : List (String × Nat × Nat) :=
  keys.flatMap fun k => match D.rowOf k with
    | none => []
    | some row => (List.range l.n).map fun j => (k, row, j)

/-- A control job's record keys (`Setup.controlTarget`, discretely): per resolving target whose load succeeds, one
gold record, or one excluded record, or the `K` near misses, or one decode-error record. -/
def controlKeys (l : DrawLaunch) (keys : List String) : List (String × Nat × Nat × Bool) :=
  keys.flatMap fun k => match D.rowOf k with
    | none => []
    | some row =>
      if !D.controlLoads l row then []
      else if l.gold then [(k, row, 0, false)]
      else if D.corruptExcluded l row then [(k, row, 0, true)]
      else if D.corruptDecodes l row then (List.range l.goldCorrupt).map fun j => (k, row, j, false)
      else [(k, row, 0, false)]

/-- **The discrete prediction.** -/
def predict (s : Nat) : DInput → DObs
  | .train l trunk => if l.admits then .trained (D.runLaunch l trunk s).1 else .refused l.refusalExit
  | .draw l _ keys =>
    if l.admits then (if l.control then .controlled 0 (D.controlKeys l keys) else .drawn 0 (D.drawKeys l keys))
    else .refused l.refusalExit

/-- The discrete transition: the step the run reaches. -/
def next (s : Nat) : DInput → Nat
  | .train l trunk => if l.admits then (D.runLaunch l trunk s).2 else s
  | .draw _ _ _ => s

/-- **The discrete domain**, computable: `Gpu.domain`'s clauses with the undecidable ones replaced by `DSetup`'s
stand-ins. -/
def domain : Core.Domain dsurface := fun i =>
  match i with
  | .train l trunk =>
    !l.admits ||
    (D.models l && l.source == "shards" && l.optimizer == "adamw" && l.samRho.isZero && l.pBlock.isZero &&
      l.ptrAuxWeight.isZero && l.ckpt.keepAll &&
      !(l.population.curriculum.enabled && l.population.curriculum.advance == "heldout") &&
      ((l.branchFrom == "") == trunk.isNone) && trunk.all (· == l.branchStep) && D.batchesOk l)
  | .draw l ck keys =>
    !l.admits ||
    (if l.control then
      D.controlOk l && keys.all (fun k => match D.rowOf k with | some row => D.controlLoads l row | none => false)
    else
    (!l.control && D.samplerOk l && (l.step == 0 || ck == l.step) && (decide (0 < l.batch) || l.n == 0) &&
      keys.all (fun k => match D.rowOf k with | some row => D.targetOk l row | none => false)))

end DSetup

/-- **The discrete model**: computable, `near` = decidable equality of the discrete fields. -/
def modelDiscrete (D : DSetup) : Core.Model dsurface where
  MState := Nat
  predict := D.predict
  next := D.next
  near := fun _ p o => decide (p = o)

/-- The discrete model is `exact` (`Core.Model.exactOn`) on every instruction. -/
theorem modelDiscrete_exact (D : DSetup) (i : DInput) : (modelDiscrete D).exactOn i :=
  fun _ _ h => of_decide_eq_true h

/-! ## 4. The discrete External and the link -/

/-- The GPU External seen at its discrete fields: a step happens when some full instruction with that discrete part
gives back some full observation with that discrete part. -/
def discreteExt (E : Core.External (surface ι)) : Core.External dsurface where
  State := E.State
  step s di o s' := ∃ i ob, inputD i = di ∧ obsD ob = o ∧ E.step s i ob s'

/-- **The discrete GPU link** — replayable by evaluation. -/
def GpuLinkDiscrete (D : DSetup) (E' : Core.External dsurface) (R' : E'.State → Nat → Prop) : Prop :=
  Core.Link E' (modelDiscrete D) D.domain R'

/-! ## 5. Agreement, and the transfer from the ideal link -/

variable [Fintype ι] [DecidableEq ι]

/-- **The discrete setup is the ℝ setup's discrete part.** `stepOk` agreeing at EVERY θ is the statement that a
step's `empty_step` rule reads no weights (proved of every arm: `Proofs.denSignIndep_all` — the flat objectives'
`Σ denom`, and A6's by `ScmdReal.Gpu.dvDenIndep`).
`finite` is the ℝ model's idealisation (v): over ℝ no loss or norm is non-finite, so the ℝ setup agrees only with a
discrete setup that predicts NO `nonfinite_step` skip. A discrete setup that records a card's non-finite attempts
(`finite l a = false`) is a stand-alone discrete model, replayable by itself, which the ideal link does not imply. -/
structure Agrees (S : Setup ι) (D : DSetup) : Prop where
  models : ∀ l, D.models l = true →
    (decide (l.modelTier = S.tier) && cdecide (S.Matches l) && S.armModelled) = true
  batches : ∀ l, D.batchesOk l = true →
    (S.arm.isDv ||
      (cdecide (∀ a, ∀ m ∈ S.micros l a, batchOk m.1 = true ∧ ∀ t ∈ m.2.t, Objective.TimeOk t) &&
       cdecide (∀ ch ∈ (S.streams.evalDesign l.seed l.eval l.evalSplits).chunks, batchOk ch.1 = true))) = true
  stepOk : ∀ l a θ, (0 < S.denAt l a θ) ↔ D.stepOk l a = true
  finite : ∀ l a, D.finite l a = true
  position : S.streams.position = D.position
  rng : S.streams.rng = D.rng
  evalN : ∀ l p, S.evalN l p = D.evalN l p
  sampler : ∀ l, D.samplerOk l = true → S.samplerFollowed l = true
  rowOf : S.streams.rowOf = D.rowOf
  target : ∀ l row, D.targetOk l row = true →
    (S.arm.isDv || batchOk (S.streams.drawExampleOf l.ablationOf l.loadSeed l.loadEpoch row)) = true
  controlOk : ∀ l, D.controlOk l = true → (!S.arm.isDv && !l.configDv) = true
  controlLoads : ∀ l row, D.controlLoads l row = (S.streams.controlLoad l.loadSeed l.loadEpoch row).isSome
  corruptExcluded : ∀ l row, D.corruptExcluded l row = S.corruptExcluded l row
  corruptDecodes : ∀ l row, D.corruptDecodes l row = S.corruptDecodes l row

variable {S : Setup ι} {D : DSetup}

/-- A taken step increments the step counter. -/
theorem trainStepOrSkip_step (hp : Optim.TrainHyper) (decay : ι → Bool) (num : (ι → ℝ) → ℝ) {den : ℝ}
    (h : 0 < den) (s : Optim.OptState ι) : (Optim.trainStepOrSkip hp decay num den s).step = s.step + 1 := by
  unfold Optim.trainStepOrSkip
  simp only [h, ↓reduceIte]
  split <;> simp [Optim.trainStepSam, Optim.trainStep]

/-- `Tried`'s discrete part. -/
def triedD : Tried ι → DTried
  | .stepped sk _ _ a => .stepped sk a
  | .diverged sk => .diverged sk

omit [Fintype ι] [DecidableEq ι] in
theorem triedD_skip (s : Nat) (t : Tried ι) : triedD (t.skip s) = (triedD t).skip s := by
  cases t <;> rfl

theorem tryStep_D (hA : Agrees S D) (l : Launch) :
    ∀ k a (st : Optim.OptState ι), triedD (S.tryStep l k a st) = D.tryStep l k a st.step := by
  intro k
  induction k with
  | zero =>
    intro a st
    unfold Setup.tryStep DSetup.tryStep
    by_cases h : 0 < S.denAt l a st.θ
    · simp [h, DSetup.stepsAt, (hA.stepOk l a st.θ).mp h, hA.finite l a, triedD]
    · have h' : D.stepsAt l a = false := by
        cases hs : D.stepOk l a
        · simp [DSetup.stepsAt, hs]
        · exact absurd ((hA.stepOk l a st.θ).mpr hs) h
      simp [h, h', triedD]
  | succ k ih =>
    intro a st
    unfold Setup.tryStep DSetup.tryStep
    by_cases h : 0 < S.denAt l a st.θ
    · simp [h, DSetup.stepsAt, (hA.stepOk l a st.θ).mp h, hA.finite l a, triedD]
    · have h' : D.stepsAt l a = false := by
        cases hs : D.stepOk l a
        · simp [DSetup.stepsAt, hs]
        · exact absurd ((hA.stepOk l a st.θ).mpr hs) h
      simp only [h, h', ↓reduceIte, Bool.false_eq_true, triedD_skip, ih]

/-- A stepped attempt's row and state are at the next step. -/
theorem tryStep_stepped (l : Launch) : ∀ (k a : Nat) (st : Optim.OptState ι) (sk : List Nat) (r : StepRow)
    (st' : Optim.OptState ι) (a' : Nat), S.tryStep l k a st = .stepped sk r st' a' →
    r.step = st.step + 1 ∧ st'.step = st.step + 1
  | k, a, st, sk, r, st', a', h => by
    unfold Setup.tryStep at h
    split at h
    · rename_i hpos
      simp only [Tried.stepped.injEq] at h
      obtain ⟨-, hr, hs, -⟩ := h
      subst hr hs
      exact ⟨rfl, trainStepOrSkip_step _ _ _ hpos st⟩
    · cases k with
      | zero => cases h
      | succ k =>
        simp only at h
        cases hk : S.tryStep l k (a + 1) st with
        | diverged sk' => rw [hk] at h; cases h
        | stepped sk' r' st'' a'' =>
          rw [hk] at h
          simp only [Tried.skip, Tried.stepped.injEq] at h
          obtain ⟨-, hr, hs, -⟩ := h
          subst hr hs
          exact tryStep_stepped l k (a + 1) st sk' r' st'' a'' hk

omit [Fintype ι] [DecidableEq ι] in
theorem evalRows_D (hA : Agrees S D) (l : Launch) (st : Optim.OptState ι) :
    (S.evalRows l st).map evD = D.evalRows l st.step := by
  simp [Setup.evalRows, DSetup.evalRows, evD, hA.evalN]

omit [Fintype ι] [DecidableEq ι] in
theorem ckptOf_D (hA : Agrees S D) (l : Launch) (st : Optim.OptState ι) (a : Nat) :
    ckptD (S.ckptOf l st a) = D.ckptOf l st.step a := by
  simp [Setup.ckptOf, DSetup.ckptOf, ckptD, hA.position, hA.rng]

/-- **`runSteps` projects**: the record's discrete part, the step reached and the next attempt. -/
theorem runSteps_D (hA : Agrees S D) (l : Launch) : ∀ (n a : Nat) (st : Optim.OptState ι),
    (S.runSteps l n a st).1.toDT = (D.runSteps l n a st.step).1 ∧
      (S.runSteps l n a st).2.1.step = (D.runSteps l n a st.step).2.1 ∧
      (S.runSteps l n a st).2.2 = (D.runSteps l n a st.step).2.2
  | 0, a, st => by simp [Setup.runSteps, DSetup.runSteps, Trained.toDT]
  | n + 1, a, st => by
    have hT := tryStep_D hA l maxNonfiniteStreak a st
    unfold Setup.runSteps DSetup.runSteps
    cases ht : S.tryStep l maxNonfiniteStreak a st with
    | diverged sk =>
      rw [ht] at hT
      simp only [triedD] at hT
      rw [← hT]
      simp [Trained.toDT]
    | stepped sk r st' a' =>
      rw [ht] at hT
      simp only [triedD] at hT
      rw [← hT]
      obtain ⟨hr, hs⟩ := tryStep_stepped l maxNonfiniteStreak a st sk r st' a' ht
      obtain ⟨ih1, ih2, ih3⟩ := runSteps_D hA l n a' st'
      rw [hs] at ih1 ih2 ih3
      refine ⟨?_, ih2, ih3⟩
      simp only [Trained.toDT, List.map_cons, List.map_append] at ih1 ⊢
      rw [← ih1]
      simp only [hr, hs, DTrained.mk.injEq, true_and]
      constructor
      · split <;> simp [evalRows_D hA, hs]
      · split <;> simp [ckptOf_D hA, hs]

omit [Fintype ι] [DecidableEq ι] in
theorem startOf_step (l : Launch) (trunk : Option (Checkpoint ι)) (st : Optim.OptState ι) :
    (S.startOf l trunk st).step = DSetup.startStep l (trunk.map (·.step)) st.step := by
  unfold Setup.startOf DSetup.startStep
  by_cases hb : l.branchFrom = ""
  · simp only [hb, ne_eq, not_true_eq_false, ↓reduceIte]
    split <;> rfl
  · simp only [hb, ne_eq, not_false_eq_true, ↓reduceIte]
    cases trunk <;> rfl

/-- **`runLaunch` projects.** -/
theorem runLaunch_D (hA : Agrees S D) (l : Launch) (trunk : Option (Checkpoint ι)) (st : Optim.OptState ι) :
    (S.runLaunch l trunk st).1.toDT = (D.runLaunch l (trunk.map (·.step)) st.step).1 ∧
      (S.runLaunch l trunk st).2.step = (D.runLaunch l (trunk.map (·.step)) st.step).2 := by
  have h0 := startOf_step (S := S) l trunk st
  obtain ⟨r1, r2, r3⟩ := runSteps_D hA l (l.want (S.startOf l trunk st).step) (S.startOf l trunk st).step
    (S.startOf l trunk st)
  unfold Setup.runLaunch DSetup.runLaunch
  rw [h0] at r1 r2 r3
  simp only [h0]
  refine ⟨?_, r2⟩
  simp only [Trained.toDT, List.map_append] at r1 ⊢
  rw [← r1]
  simp only [DTrained.mk.injEq, true_and]
  have hlast : ((S.runSteps l (l.want (DSetup.startStep l (trunk.map (·.step)) st.step))
      (DSetup.startStep l (trunk.map (·.step)) st.step) (S.startOf l trunk st)).1.ckpts.map ckptD).getLast?.map
        (·.step) =
      (S.runSteps l (l.want (DSetup.startStep l (trunk.map (·.step)) st.step))
        (DSetup.startStep l (trunk.map (·.step)) st.step) (S.startOf l trunk st)).1.ckpts.getLast?.map (·.step) := by
    rw [List.getLast?_map, Option.map_map]; rfl
  refine ⟨?_, ?_⟩
  · split <;> simp_all [evalRows_D hA]
  · rw [hlast, ← r2, ← r3]
    split <;> simp_all [ckptOf_D hA]

omit [Fintype ι] [DecidableEq ι] in
theorem drawRecords_D (hA : Agrees S D) (l : DrawLaunch) (ck : Checkpoint ι) (keys : List String) :
    (S.drawRecords l ck keys).map recD = D.drawKeys l keys := by
  unfold Setup.drawRecords DSetup.drawKeys
  rw [List.map_flatMap, ← hA.rowOf]
  congr 1
  funext k
  cases S.streams.rowOf k with
  | none => rfl
  | some row =>
    simp only
    unfold Setup.targetRecords
    split
    · rename_i I _
      unfold dvTargetRecords
      split <;> simp [recD, dvRecord]
    · simp [recD, Setup.record, recordWith]

omit [Fintype ι] [DecidableEq ι] in
theorem controlRecords_D (hA : Agrees S D) (l : DrawLaunch) (keys : List String) :
    (S.controlRecords l keys).map ctrlD = D.controlKeys l keys := by
  unfold Setup.controlRecords DSetup.controlKeys
  rw [List.map_flatMap, ← hA.rowOf]
  congr 1
  funext k
  cases S.streams.rowOf k with
  | none => rfl
  | some row =>
    simp only
    rw [hA.controlLoads, hA.corruptExcluded, hA.corruptDecodes]
    unfold Setup.controlTarget Setup.corruptExcluded Setup.corruptDecodes
    cases hl : S.streams.controlLoad l.loadSeed l.loadEpoch row with
    | none => rfl
    | some p =>
      obtain ⟨ids, kk⟩ := p
      simp only [Option.isSome_some, Bool.not_true, Bool.false_eq_true, ↓reduceIte]
      by_cases hg : l.gold = true
      · simp [hg, ctrlD]
      · simp only [hg, Bool.false_eq_true, ↓reduceIte]
        by_cases hx : (decide (kk < 2) || !ids.any (isPtr kk)) = true
        · rw [ite_eq_left_of_eq_true _ _ (eq_true hx), ite_eq_left_of_eq_true _ _ (eq_true hx)]; rfl
        · rw [ite_eq_right_of_eq_false _ _ (eq_false hx), ite_eq_right_of_eq_false _ _ (eq_false hx)]
          by_cases hd : ((List.range l.goldCorrupt).all fun v => (S.corruptText l row ids kk v).isSome) = true
          · rw [ite_eq_left_of_eq_true _ _ (eq_true hd), ite_eq_left_of_eq_true _ _ (eq_true hd)]; simp [ctrlD]
          · rw [ite_eq_right_of_eq_false _ _ (eq_false hd), ite_eq_right_of_eq_false _ _ (eq_false hd)]; rfl

/-- **The discrete prediction is the projection of the ℝ one.** -/
theorem predict_obsD (hA : Agrees S D) (ms : Optim.OptState ι) (i : Input ι) :
    obsD (Gpu.predict S ms i) = D.predict ms.step (inputD i) := by
  cases i with
  | train l trunk =>
    unfold Gpu.predict DSetup.predict inputD
    by_cases h : l.admits = true
    · simp only [h, ↓reduceIte, obsD, (runLaunch_D hA l trunk ms).1]
    · simp only [Bool.not_eq_true] at h
      simp only [h, Bool.false_eq_true, ↓reduceIte, obsD]
  | draw l ck keys =>
    unfold Gpu.predict DSetup.predict inputD
    by_cases h : l.admits = true
    · by_cases hc : l.control = true
      · simp only [h, hc, ↓reduceIte, obsD, controlRecords_D hA]
      · simp only [Bool.not_eq_true] at hc
        simp only [h, hc, Bool.false_eq_true, ↓reduceIte, obsD, drawRecords_D hA]
    · simp only [Bool.not_eq_true] at h
      simp only [h, Bool.false_eq_true, ↓reduceIte, obsD]

theorem next_step (hA : Agrees S D) (ms : Optim.OptState ι) (i : Input ι) :
    (Gpu.next S ms i).step = D.next ms.step (inputD i) := by
  cases i with
  | train l trunk =>
    unfold Gpu.next DSetup.next inputD
    by_cases h : l.admits = true
    · simp only [h, ↓reduceIte, (runLaunch_D hA l trunk ms).2]
    · simp only [Bool.not_eq_true] at h
      simp only [h, Bool.false_eq_true, ↓reduceIte]
  | draw l ck keys => rfl

omit [Fintype ι] [DecidableEq ι] in
/-- **The discrete domain is inside the ℝ one** (under the agreement). -/
theorem domain_le (hA : Agrees S D) (i : Input ι) (h : D.domain (inputD i) = true) : Gpu.domain S i = true := by
  cases i with
  | train l trunk =>
    simp only [DSetup.domain, inputD, Bool.or_eq_true, Bool.not_eq_true'] at h
    simp only [Gpu.domain, Bool.or_eq_true, Bool.not_eq_true']
    rcases h with h | h
    · exact Or.inl h
    · right
      simp only [Bool.and_eq_true] at h
      obtain ⟨⟨⟨⟨⟨⟨⟨⟨⟨⟨hm, hsrc⟩, hopt⟩, hsam⟩, hpb⟩, hpa⟩, hka⟩, hcur⟩, hbr⟩, htr⟩, hbat⟩ := h
      have hm' := hA.models l hm
      have hb' := hA.batches l hbat
      simp only [Bool.and_eq_true] at hm'
      obtain ⟨⟨htier, hmat⟩, harm⟩ := hm'
      simp only [Setup.trainFollowed, Bool.and_eq_true]
      refine ⟨⟨⟨⟨⟨⟨⟨⟨⟨⟨⟨⟨htier, hmat⟩, harm⟩, hsrc⟩, hopt⟩, hsam⟩, hpb⟩, hpa⟩, hka⟩, hcur⟩, ?_⟩, ?_⟩, hb'⟩
      · rw [Option.isNone_map] at hbr; exact hbr
      · cases trunk with
        | none => rfl
        | some c => simpa using htr
  | draw l ck keys =>
    simp only [DSetup.domain, inputD, Bool.or_eq_true, Bool.not_eq_true'] at h
    simp only [Gpu.domain, Bool.or_eq_true, Bool.not_eq_true']
    rcases h with h | h
    · exact Or.inl h
    · right
      by_cases hc : l.control = true
      · simp only [hc, ↓reduceIte, Bool.and_eq_true] at h ⊢
        obtain ⟨ho, hk⟩ := h
        have ho' := hA.controlOk l ho
        simp only [Bool.and_eq_true] at ho'
        simp only [Setup.controlFollowed, Bool.and_eq_true]
        refine ⟨ho', ?_⟩
        rw [List.all_eq_true] at hk ⊢
        intro k hkm
        have := hk k hkm
        rw [← hA.rowOf] at this
        cases hr : S.streams.rowOf k with
        | none => rw [hr] at this; cases this
        | some row => rw [hr] at this; simpa [hA.controlLoads] using this
      simp only [Bool.not_eq_true] at hc
      simp only [hc, Bool.false_eq_true, ↓reduceIte, Bool.and_eq_true] at h ⊢
      obtain ⟨⟨⟨⟨hg, hs⟩, hstep⟩, hb⟩, hk⟩ := h
      simp only [Setup.drawFollowed, Bool.and_eq_true]
      refine ⟨⟨⟨⟨by simp [hc], hA.sampler l hs⟩, hstep⟩, hb⟩, ?_⟩
      unfold Setup.targetsFollowed
      refine (cdecide_eq_true _).mpr ?_
      intro k hkm
      have := List.all_eq_true.mp hk k hkm
      rw [← hA.rowOf] at this
      cases hr : S.streams.rowOf k with
      | none => rw [hr] at this; cases this
      | some row =>
        rw [hr] at this
        exact ⟨row, rfl, hA.target l row this⟩

/-- **The ideal link implies the discrete one.** From the ℝ link at ε = 0 (`GpuLinkIdeal`, the premise) and the
agreement, the GPU seen at its discrete fields satisfies the discrete link, with the relation "some related ℝ state
is at this step". The discrete link is what a real log is REPLAYED against. -/
theorem discrete_of_ideal (hA : Agrees S D) {E : Core.External (surface ι)} {R : E.State → Optim.OptState ι → Prop}
    (hL : GpuLinkIdeal S E R) :
    GpuLinkDiscrete D (discreteExt E) (fun s k => ∃ ms, R s ms ∧ ms.step = k) := by
  intro s k di o s' hD hR hstep
  obtain ⟨ms, hRs, rfl⟩ := hR
  obtain ⟨i, ob, rfl, rfl, hst⟩ := hstep
  have hDi := domain_le hA i hD
  obtain ⟨heq, hR'⟩ := observed_eq_predict hL hDi hRs hst
  refine ⟨?_, ⟨Gpu.next S ms i, hR', next_step hA ms i⟩⟩
  show decide (D.predict ms.step (inputD i) = obsD ob) = true
  rw [heq, predict_obsD hA]
  simp

/-! ## 6. A COMPUTABLE discrete setup read off an ℝ setup (#16)

The discrete link exists to be REPLAYED BY EVALUATION, so the registry's discrete setup must be computable. Eleven of
`DSetup`'s fourteen fields are read off the ℝ setup `S` by evaluation (its seed-derived streams, its row counts, its
sampler and control conditions — all Boolean/ℕ computations over `S`'s data). Three are conditions over ℝ that no
evaluation decides: `S.Matches l` (equalities of reals: the arm's `ObjConfig`, AdamW, clip, EMA), the flat arm's
batch conditions (`Objective.TimeOk t`, inequalities of reals), and `0 < S.denAt l a θ`. For those the setup is
given **computable deciders with their specifications** (`Deciders S`):

* `matchOk`/`batches` need only be SOUND (`true` ⇒ the condition): a conservative decider (e.g. constantly `false`)
  only shrinks the discrete domain, which then promises less, never something false (`domain_le`);
* `stepOk` must be EXACT at one weight vector (`θ = 0`): the skip rule is predicted from it, and a wrong answer
  predicts a step the run skips. One point suffices because the sign of `Σ denom` does not depend on the weights
  (`Proofs.denSignIndep_all`, the hypothesis `agreesComputable_of` takes).

`dsetupComputable S X` is then a `DSetup` built by evaluation from `S` and `X` (nothing in this file is
`noncomputable`), and `Agrees S (dsetupComputable S X)` is a theorem under the deciders' specifications
(`agreesComputable_of`; `hden` discharged for every setup in `ScmdReal.Gpu.Discrete.Proofs.agreesComputable`). The
classical `Proofs.dsetupOf` is the noncomputable reference and must not be the registry's setup. -/

/-- **Computable deciders for the three ℝ conditions**, each with its specification. -/
structure Deciders (S : Setup ι) where
  /-- a SOUND test of `Setup.Matches` (the launch's arm, AdamW, clip and EMA are the setup's) -/
  matchOk : Launch → Bool
  matchOk_sound : ∀ l, matchOk l = true → S.Matches l
  /-- a SOUND test of the flat arm's batch conditions (every stream batch and held-out chunk in the geometry,
  every time in `[t_min, t_max]`) -/
  batches : Launch → Bool
  batches_sound : ∀ l, batches l = true →
    (∀ a, ∀ m ∈ S.micros l a, batchOk m.1 = true ∧ ∀ t ∈ m.2.t, Objective.TimeOk t) ∧
    (∀ ch ∈ (S.streams.evalDesign l.seed l.eval l.evalSplits).chunks, batchOk ch.1 = true)
  /-- an EXACT test of `0 < Σ denom` of attempt `a` (at the zero weights) -/
  stepOk : Launch → Nat → Bool
  stepOk_spec : ∀ l a, 0 < S.denAt l a (fun _ => 0) ↔ stepOk l a = true

/-- **The registry's discrete setup**: computable, read off `S` and its deciders. -/
def dsetupComputable (S : Setup ι) (X : Deciders S) : DSetup where
  models l := decide (l.modelTier = S.tier) && X.matchOk l && S.armModelled
  batchesOk l := S.arm.isDv || X.batches l
  stepOk := X.stepOk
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

omit [Fintype ι] [DecidableEq ι] in
/-- **#16 for the computable setup**, under the deciders' specifications and the weight-independence of the sign of
`Σ denom` (`hden`; proved for every setup: `Proofs.denSignIndep_all`). -/
theorem agreesComputable_of (S : Setup ι) (X : Deciders S)
    (hden : ∀ l a (θ : ι → ℝ), 0 < S.denAt l a θ ↔ 0 < S.denAt l a (fun _ => 0)) :
    Agrees S (dsetupComputable S X) where
  models l h := by
    simp only [dsetupComputable, Bool.and_eq_true] at h ⊢
    exact ⟨⟨h.1.1, (cdecide_eq_true _).mpr (X.matchOk_sound l h.1.2)⟩, h.2⟩
  batches l h := by
    simp only [dsetupComputable, Bool.or_eq_true] at h ⊢
    rcases h with h | h
    · exact Or.inl h
    · right
      obtain ⟨h1, h2⟩ := X.batches_sound l h
      simp only [Bool.and_eq_true]
      exact ⟨(cdecide_eq_true _).mpr h1, (cdecide_eq_true _).mpr h2⟩
  stepOk l a θ := (hden l a θ).trans (X.stepOk_spec l a)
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

end ScmdReal.Gpu.Discrete
