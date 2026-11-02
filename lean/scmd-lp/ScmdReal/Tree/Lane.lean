import ScmdReal.Tree
import ScmdReal.Tree.Launch
import ScmdReal.Gpu
import ScmdReal.Arch.Tiers
import Scmd.Tree.Observable
import ScmdReal.Pipeline.Claims
import Scmd.Tree.Budget
import Scmd.Pressures.Rulings

/-!
# Tree.Lane — the A4 lane as ONE interface record for the integrator

A4 is one of the S50 headline arms (`doc/v6-gates-draft-2026-10-19.toml` `arms = ["a0", "a1", "a4", "a8"]`). This
module gathers what the lane is made of, so that `ScmdReal.Gpu` / `ScmdReal.Pipeline` can wire it without
reaching into the tree files:

* `lane.arms` — the tree run tiers (`Scmd.Tree.Launch.treeRunTiers`);
* `lane.trainAdmits` / `lane.drawAdmits` — the training and draw launches' real guards
  (`ScmdReal.Tree.TreeLaunch.admits`, `ScmdReal.Tree.treeDrawAdmits`; the latter is the registered GPU actuator's
  own `DrawLaunch.admits` on the draw carrying the tree flags, so a `--sampler tree` draw is an instruction of the
  GPU surface and its refusals are predicted there);
* `lane.sidecar`, `lane.gold`, `lane.tt` — the three Externals the lane adds (the sidecar build, R11's tree gold
  control, `tt-score`'s gold row), each as actuator + observable + model + domain;
* `lane.readable` — R11: the tree view is UNREAD on a slice unless its tree gold control accepts `≥ 0.99`;
* `lane.openClaims` / `lane.premises` / `lane.statuses` — every open claim the lane's chain uses (`laneClaims`, each
  carrying its declaration as a `ScmdReal.Pipeline.OpenClaim`, so a rename or deletion breaks the build) and its
  permanent premise (`lanePremises`: `TreeGpuIdeal`, ruling R-LP-2), one `.untested` status each, so a headline
  resting on A4 cannot reach the `evidence` tier (`lane_tier_open`) — permanently, because of the premise.

`LaneLinks` is the conjunction of the three links — a premise, never an axiom. The tree decoder over ℝ is
`ScmdReal.Tree.decodeTree` / `denoiser` / `treeRow` (polymorphic in the widths, so not a field).

The registry facts that pin the lane to the Python: the four tree tiers are exactly the registry's `tree = True`
entries; `pilotLayout`'s widths are `pilot_tree`'s; `expected_params` at the built sidecar's `n_cons = 587`,
`n_slots = 4674` gives 50,321,921 / 47,789,057 / 50,323,505 (CPython, `scmd.model.scmd`, `47b70ba`); and a tree
tier is not a v6 geometry tier, so the GPU actuator's v6 domain cannot hold an A4 launch (`pilotTree_not_v6`).
-/

namespace ScmdReal.Tree

open Scmd.Tree.Launch Scmd.Tree.Sidecar Scmd.Tree.GoldControl ScmdReal.Arch.Tiers

/-! ## 1. Registry pins -/

/-- The four tree tiers are exactly `TIERS`' `tree = True` entries, in registry order. -/
theorem treeTiers_registry : treeTiers = (registry.filter (·.tree)).map (·.name) := by decide

/-- `pilotLayout`'s widths are `pilot_tree`'s (vocab, no core rows, `k_max`, `H`). -/
theorem pilotLayout_is_pilotTree (n : Nat) :
    (Scmd.Tree.pilotLayout n).vocabSize = pilotTree.vocabSize ∧ (Scmd.Tree.pilotLayout n).nCore = pilotTree.nCore ∧
    (Scmd.Tree.pilotLayout n).kMax = pilotTree.kMax ∧ (Scmd.Tree.pilotLayout n).H = pilotTree.indexPool :=
  ⟨rfl, rfl, rfl, rfl⟩

/-- `expected_params` with the built sidecar's vocabulary supplied (D25): the code's own formula, matched against
CPython at `47b70ba`. -/
theorem expectedParams_tree :
    ({ pilotTree with nCons := 587, nSlots := 4674 } : ArchConfig).expectedParams = some 50321921 ∧
    ({ pilotTreePe with nCons := 587, nSlots := 4674 } : ArchConfig).expectedParams = some 47789057 ∧
    ({ pilotTreeAnc with nCons := 587, nSlots := 4674 } : ArchConfig).expectedParams = some 50323505 := by decide

/-- **A tree tier is not a v6 geometry tier**: `V_out = 2560 ≠ 3060`, `index_pool`/`k_max` as v6 but no core rows —
`Launch.tierOk` and `ScmdReal.Gpu.domain` (v6 only) cannot hold an A4 launch. -/
theorem pilotTree_not_v6 : pilotTree.vOut ≠ Scmd.Geometry.vOut ∧ pilotTree.Modelled = false := by decide

/-! ## 2. The interface record -/

/-- One External of the lane: what reaches it, what reads it back, what predicts it, where the model is claimed. -/
structure ExtPiece (S : Core.Surface) where
  actuator : Core.Actuator S
  observable : Core.Observable S
  model : Core.Model S
  domain : Core.Domain S

/-- **The A4 lane.** -/
structure Lane where
  arms : List TreeRunTier
  trainAdmits : TreeLaunch → Bool
  drawAdmits : Gpu.DrawLaunch → TreeDrawArgs → Bool
  sidecar : ExtPiece Scmd.Tree.Sidecar.surface
  gold : ExtPiece Scmd.Tree.GoldControl.surface
  tt : ExtPiece Scmd.Tree.GoldControl.ttSurface
  readable : Option ControlDoc → Bool
  openClaims : List ScmdReal.Pipeline.OpenClaim.{1}
  premises : List ScmdReal.Pipeline.Premise := []

/-- The lane (its open claims, `laneClaims`, and premises, `lanePremises`, are stated below). -/
def laneOf (cs : List ScmdReal.Pipeline.OpenClaim.{1}) (ps : List ScmdReal.Pipeline.Premise := []) : Lane where
  arms := treeRunTiers
  trainAdmits := TreeLaunch.admits
  drawAdmits := treeDrawAdmits
  sidecar := { actuator := Scmd.Tree.Sidecar.actuator, observable := Scmd.Tree.Observable.buildObservable,
               model := Scmd.Tree.Sidecar.model, domain := Scmd.Tree.Sidecar.domain }
  gold := { actuator := Scmd.Tree.GoldControl.actuator, observable := Scmd.Tree.Observable.goldObservable,
            model := Scmd.Tree.GoldControl.model, domain := Scmd.Tree.GoldControl.domain }
  tt := { actuator := ttActuator, observable := Scmd.Tree.Observable.ttObservable, model := ttModel,
          domain := ttActuator.admits }
  readable d := Scmd.Score.fracAtLeast passAt (acceptFracOf d)
  openClaims := cs
  premises := ps

/-- One `.untested` status per open claim and per permanent premise (to be appended to any headline's statuses that
rests on A4; a premise is never replayed, so its computed status `Core.status []` is `untested`). The lane's
EVIDENCED claims add their computed statuses separately (`ScmdReal.Pipeline.Evidence.laneEvidence`, which reads the
logs). -/
def Lane.statuses (l : Lane) : List Core.Status :=
  l.openClaims.map (fun _ => .untested) ++ l.premises.map (fun _ => Core.status [])

/-- R11, for a lane with any claim list: a missing tree control makes the tree view unreadable. -/
theorem laneOf_readable_missing (cs : List ScmdReal.Pipeline.OpenClaim.{1}) : (laneOf cs).readable none = false := rfl

theorem laneOf_readable_iff (cs : List ScmdReal.Pipeline.OpenClaim.{1}) (d : ControlDoc) :
    (laneOf cs).readable (some d) = true ↔ ∃ r, d.acceptFrac = some r ∧ passAt ≤ r := by
  simp only [laneOf, acceptFracOf]
  cases h : d.acceptFrac <;> simp [Scmd.Score.fracAtLeast]

/-- The sample control on disk (`sample50-tt2render`: 50 of 50 accepted) is readable. -/
def sample50 : ControlDoc :=
  { nTargets := 50, accepted := 50, acceptedRate := some 1, pass := true, treePrintFailed := 0,
    treePrintFailedRate := some 0, refuseTreeComparisons := false, noGoldTree := 0, renderError := 0, printed := 50,
    source := "sidecar", populationKey := "test1000" }

example : (laneOf []).readable (some sample50) = true := by decide +kernel

/-! ## 3. The lane's links, as one premise -/

/-- **The A4 lane's links** — the three Externals' links, a premise of any transfer to the real lane. -/
def LaneLinks (Es : Core.External Scmd.Tree.Sidecar.surface) (Eg : Core.External Scmd.Tree.GoldControl.surface)
    (Et : Core.External Scmd.Tree.GoldControl.ttSurface) (Rs : Es.State → BuildState → Prop) (Rg : Eg.State → GoldState → Prop)
    (Rt : Et.State → TtState → Prop) : Prop :=
  SidecarLink Es Rs ∧ GoldLink Eg Rg ∧ TtLink Et Rt

/-- **The tree GPU premise (`TreeGpuIdeal`) — permanent, by rulings R-LP-2 + R-LP-3**: the card at a tree tier computes the tree
decoder's real function (`decodeTree`) exactly; `observed s c` is what the card's forward pass gives on canvas `c`
under run spec `s`. It is the A4 lane's analogue of `ScmdReal.Gpu.GpuLinkIdeal` (ε = 0, perfect arithmetic):
`RULINGS.md` R-LP-2's recorded reading says "The tree decoder's GPU link (`TreeGpuIdeal`) is the same premise", and
the maintainer CONFIRMED that reading (R-LP-3: "Yes, same ruling"), so it is a premise by ruling. It merges the round-2
`TreeGpuLink` and the round-3 `TreeGpuDecodeClaim` (#29 = #40), which were one statement under two names. It is in
`lanePremises`, not among the open claims; never replayed, its status is `untested` by computation.

**Why it is a premise and not a `Core.Link`, precisely (round 3).** A `Core.Link` needs a surface whose inputs an
actuator sends and whose observables an `Observable.read` parses, and a `Core.Model` predicting each observable.
(1) The tree draw's INPUT is on a registered surface: since round 3 a `--sampler tree` job is a
`ScmdReal.Gpu.DrawLaunch` (the tree flags are fields, `DrawLaunch.admits` is its real guards), so the GPU links
(`GpuLinkIdeal`, `GpuLinkDiscrete`, per card) DO cover it — a refused tree draw is in their domain and predicted with
its exit code. (2) An ADMITTED tree draw is outside their domain (`Setup.samplerFollowed` reads `Arm.samplerClass`,
which has no tree arm), because no model PREDICTS its observable: a tree draw's `draws.jsonl` is `TreeSampler`'s loop
(`scmd/model/tree_sample.py`) — the grammar's commit/open bookkeeping (`Scmd.Tree.Sampler.Row.commit`), the
counter-uniform draws (`counterUniform`, exact over ℚ) and `inverseCdf` over the RENDER-SAFE legality mask, applied
to `decodeTree`'s softmax over ℝ — and nothing here composes those into one predicted record. A tree TRAINING launch
is not on the surface at all (`Launch.tierOk` admits v6 tiers only, `pilotTree_not_v6`). (3) The observable this
statement is about — per-position logits on a canvas — is read by NO process: neither `scmd.train.run` nor
`v5e-draw` writes logits, so there is no `read` to make it a Core observation. By R-LP-2 the ε = 0 reading is kept
permanently, so it would refute on its first fp replay anyway. -/
def TreeGpuIdeal {h dk nDec V K nCons nSlots Ly L Lk : ℕ} (P : TreeParams h dk nDec V nCons nSlots Ly)
    (cfg : TreeCfg) (enc : Encoded Lk K (h * dk)) (observed : Scmd.Tree.Launch.TreeRunSpec →
      Canvas L V K nCons nSlots Ly → Fin L → Vec (V + K + nCons)) : Prop :=
  ∀ s c, s.isTree = true → observed s c = decodeTree P cfg enc c

/-- **The open claims the A4 chain rests on**, each carrying its declaration (`ScmdReal.Pipeline.OpenClaim`). The
round-6 list had nine; after the round-8 integration five remain open:
* `TreeArNoPeekClaim` (and its prefix form `TreeArNoPeekPrefixClaim`) and `R11ScorerClaim` are PROVED
  (`ScmdReal.Pipeline.closedClaims`);
* `BudgetSoundClaim` is REFUTED as stated (`Scmd.Tree.Sampler.Proofs.budgetSound_false`), its round-7 correction
  `BudgetSoundInvClaim` is REFUTED too (`budgetSoundInv_false`: `commit`'s `revealed.set` is a no-op on a short array),
  and the corrected `BudgetSoundWfClaim` (adds `Row.Wf`) is PROVED (`budgetSoundWf`);
* `TreeGpuLink` (= `TreeGpuDecodeClaim`) is the permanent premise `TreeGpuIdeal` (`lanePremises`);
* `SidecarLink`, `GoldLink` and `GrammarContractClaim` are the **v6** obligations: what was replayed (#26, #30, #31)
  are their restrictions to the v5e sidecar (`Scmd.Evidence.Tree.GrammarLink`, `SidecarLinkV5e`, `GoldLinkV5e`,
  registered in `ScmdReal.Pipeline.Evidence.laneEvidence`), and no v6 sidecar exists, so for A4 they stay open. -/
def laneClaims : List ScmdReal.Pipeline.OpenClaim.{1} :=
  [ -- the frontier/extension estimator is exact (reduced to two reachable-state invariants:
    -- Scmd.Tree.Proofs.estimator_of_inv)
    .of "Scmd.Tree.EstimatorClaim" Scmd.Tree.EstimatorClaim,
    -- tt-score's gold row
    .of "Scmd.Tree.GoldControl.TtLink" @Scmd.Tree.GoldControl.TtLink,
    -- the v6 sidecar build (#30's v6 obligation; the v5e build is SidecarLinkV5e, evidenced)
    .of "Scmd.Tree.Sidecar.SidecarLink" @Scmd.Tree.Sidecar.SidecarLink,
    -- the v6 tree gold control (#31's v6 obligation; the v5e control is GoldLinkV5e, evidenced)
    .of "Scmd.Tree.GoldControl.GoldLink" @Scmd.Tree.GoldControl.GoldLink,
    -- the grammar contract over the v6 sidecar's rows (#26's v6 obligation; the v5e rows are GrammarLink, evidenced)
    .of "Scmd.Tree.Sampler.GrammarContractClaim" @Scmd.Tree.Sampler.GrammarContractClaim ]

/-- The open claims the A4 chain rests on, by name (the round-2 list, now derived from `laneClaims`). -/
def openClaimNames : List String := ScmdReal.Pipeline.OpenClaim.names laneClaims

/-- The lane carries five open claims (#25, #32, and the v6 obligations of #26, #30, #31). -/
theorem laneClaims_length : laneClaims.length = 5 := rfl

/-- **The A4 lane's permanent premises**: `TreeGpuIdeal` (rulings R-LP-2 + R-LP-3, `Scmd.Pressures.treeGpuIdealBasis`:
the maintainer's "Yes, same ruling" extends R-LP-2 to the tree decoder). -/
def lanePremises : List ScmdReal.Pipeline.Premise :=
  [ { decl := .of "ScmdReal.Tree.TreeGpuIdeal" @TreeGpuIdeal,
      ruling := Scmd.Pressures.treeGpuIdealBasis.text } ]

/-- The lane's premise names. -/
def premiseNames : List String := ScmdReal.Pipeline.Premise.names lanePremises

/-- **The lane.** -/
def lane : Lane := laneOf laneClaims lanePremises

/-- **Any result resting on the lane is at the `open` tier at best** — never `evidence`, never `kernel` —
permanently, because of the premise `TreeGpuIdeal` (R-LP-2), and also while its claims stay open. -/
theorem lane_tier_open (d : Core.Tier) (ss : List Core.Status) :
    Core.effectiveTier d (ss ++ lane.statuses) ≠ .kernel ∧
    (∀ t, Core.effectiveTier t lane.statuses = .open ∨ Core.effectiveTier t lane.statuses = .failed) := by
  constructor
  · intro h
    have := (Core.effectiveTier_kernel_iff d (ss ++ lane.statuses)).mp h
    simp [Lane.statuses, lane, laneOf, laneClaims, lanePremises] at this
  · intro t; cases t <;> decide

/-- R11, through the lane: a missing tree control makes the tree view unreadable, and so does one below the bar. -/
theorem lane_readable_missing : lane.readable none = false := rfl

theorem lane_readable_iff (d : ControlDoc) :
    lane.readable (some d) = true ↔ ∃ r, d.acceptFrac = some r ∧ passAt ≤ r :=
  laneOf_readable_iff laneClaims d

example : lane.readable (some sample50) = true := by decide +kernel

/-- A tree draw is an instruction of the registered GPU actuator, and an admitted one is outside every GPU setup's
domain (no tree arm): the GPU links predict a tree draw's refusals and promise nothing of its records. -/
theorem tree_draw_out_of_gpu_domain {ι : Type} [Fintype ι] [DecidableEq ι] (S : Gpu.Setup ι) (l : Gpu.DrawLaunch)
    (ck : Gpu.Checkpoint ι) (keys : List String) (hs : l.cfg.sampler = .tree) (ha : l.admits = true) :
    Gpu.domain S (.draw l ck keys) = false := by
  have h : S.samplerFollowed l = false := by
    cases harm : S.arm <;> simp [Gpu.Setup.samplerFollowed, hs, harm, Gpu.Arm.samplerClass]
  have hc := Gpu.tree_draw_not_control l hs ha
  simp [Gpu.domain, ha, hc, Gpu.Setup.drawFollowed, h]

end ScmdReal.Tree
