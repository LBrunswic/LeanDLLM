import ScmdReal.Tree
import ScmdReal.Tree.Launch
import ScmdReal.Gpu
import ScmdReal.Arch.Tiers
import Scmd.Tree.Observable
import ScmdReal.Pipeline.Claims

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
* `lane.openClaims` / `lane.statuses` — every open claim the lane's chain uses (`laneClaims`, each carrying its
  declaration as a `ScmdReal.Pipeline.OpenClaim`, so a rename or deletion breaks the build), one `.untested` status
  each, so a headline resting on A4 cannot reach the `evidence` tier while they stay open (`lane_tier_open`).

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

/-- The lane (its open claims, `laneClaims`, follow `TreeGpuLink` below). -/
def laneOf (cs : List ScmdReal.Pipeline.OpenClaim.{1}) : Lane where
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

/-- One `.untested` status per open claim (to be appended to any headline's statuses that rests on A4). -/
def Lane.statuses (l : Lane) : List Core.Status := l.openClaims.map (fun _ => .untested)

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

/-- **open — the card at a tree tier computes the tree decoder's real function** (`decodeTree`): `observed s c` is
what the card's forward pass gives on canvas `c` under run spec `s`.

**Why this is a `…Claim` and not a `Core.Link`, precisely (round 3).** A `Core.Link` needs a surface whose inputs an
actuator sends and whose observables an `Observable.read` parses, and a `Core.Model` predicting each observable.
(1) The tree draw's INPUT is on a registered surface: since round 3 a `--sampler tree` job is a
`ScmdReal.Gpu.DrawLaunch` (the tree flags are fields, `DrawLaunch.admits` is its real guards), so the GPU links
(`GpuLinkIdeal`, `GpuLinkDiscrete`, per card) DO cover it — a refused tree draw is in their domain and predicted with
its exit code. (2) An ADMITTED tree draw is outside their domain (`Setup.samplerFollowed` reads `Arm.samplerClass`,
which has no tree arm), because no model PREDICTS its observable: a tree draw's `draws.jsonl` is `TreeSampler`'s loop
(`scmd/model/tree_sample.py`) — the grammar's commit/open bookkeeping (`Scmd.Tree.Sampler.Row.commit`), the
counter-uniform draws (`counterUniform`, exact over ℚ) and `inverseCdf` over the RENDER-SAFE legality mask, applied
to `decodeTree`'s softmax over ℝ — and nothing here composes those into one predicted record (an `inverseCdf` of
a real distribution at a rational uniform, the step cap, and the printed text layer are each missing). A tree
TRAINING launch is not on the surface at all (`Launch.tierOk` admits v6 tiers only, `pilotTree_not_v6`). (3) The
observable this statement is about — per-position logits on a canvas — is read by NO process: neither
`scmd.train.run` nor `v5e-draw` writes logits, so there is no `read` to make it a Core observation.
So it stays an open premise naming the obligation, kept under its round-2 name (`TreeGpuLink`), counted as
`.untested` in `lane.statuses`. -/
def TreeGpuDecodeClaim {h dk nDec V K nCons nSlots Ly L Lk : ℕ} (P : TreeParams h dk nDec V nCons nSlots Ly)
    (cfg : TreeCfg) (enc : Encoded Lk K (h * dk)) (observed : Scmd.Tree.Launch.TreeRunSpec →
      Canvas L V K nCons nSlots Ly → Fin L → Vec (V + K + nCons)) : Prop :=
  ∀ s c, s.isTree = true → observed s c = decodeTree P cfg enc c

/-- The round-2 name of `TreeGpuDecodeClaim` (open; NOT a `Core.Link` — see `TreeGpuDecodeClaim`). -/
def TreeGpuLink {h dk nDec V K nCons nSlots Ly L Lk : ℕ} (P : TreeParams h dk nDec V nCons nSlots Ly)
    (cfg : TreeCfg) (enc : Encoded Lk K (h * dk)) (observed : Scmd.Tree.Launch.TreeRunSpec →
      Canvas L V K nCons nSlots Ly → Fin L → Vec (V + K + nCons)) : Prop :=
  TreeGpuDecodeClaim P cfg enc observed

/-- **The open claims the A4 chain rests on**, each carrying its declaration (`ScmdReal.Pipeline.OpenClaim`). -/
def laneClaims : List ScmdReal.Pipeline.OpenClaim.{1} :=
  [ -- the frontier/extension estimator is exact (checked on two trees)
    .of "Scmd.Tree.EstimatorClaim" Scmd.Tree.EstimatorClaim,
    -- every sidecar row satisfies vocab.expand
    .of "Scmd.Tree.Sampler.GrammarContractClaim" @Scmd.Tree.Sampler.GrammarContractClaim,
    -- illegal = canvas_overflow = 0
    .of "Scmd.Tree.Sampler.BudgetSoundClaim" @Scmd.Tree.Sampler.BudgetSoundClaim,
    -- the TreeAr control reads no gold at or after its position
    .of "ScmdReal.Tree.TreeArNoPeekClaim" @ScmdReal.Tree.TreeArNoPeekClaim,
    -- = TreeGpuDecodeClaim: the card computes decodeTree (not a Core.Link, see there)
    .of "ScmdReal.Tree.TreeGpuLink" @TreeGpuLink,
    .of "Scmd.Tree.Sidecar.SidecarLink" @Scmd.Tree.Sidecar.SidecarLink,
    .of "Scmd.Tree.GoldControl.GoldLink" @Scmd.Tree.GoldControl.GoldLink,
    .of "Scmd.Tree.GoldControl.TtLink" @Scmd.Tree.GoldControl.TtLink,
    -- R11 at the S50 scorer: v5e-score reads no tree control at 47b70ba
    .of "Scmd.Tree.GoldControl.R11ScorerClaim" @Scmd.Tree.GoldControl.R11ScorerClaim ]

/-- The open claims the A4 chain rests on, by name (the round-2 list, now derived from `laneClaims`). -/
def openClaimNames : List String := ScmdReal.Pipeline.OpenClaim.names laneClaims

/-- The lane carries nine open claims. -/
theorem laneClaims_length : laneClaims.length = 9 := rfl

/-- **The lane.** -/
def lane : Lane := laneOf laneClaims

/-- **While its claims stay open, any result resting on the lane is at the `open` tier at best** — never `evidence`,
never `kernel`. -/
theorem lane_tier_open (d : Core.Tier) (ss : List Core.Status) :
    Core.effectiveTier d (ss ++ lane.statuses) ≠ .kernel ∧
    (∀ t, Core.effectiveTier t lane.statuses = .open ∨ Core.effectiveTier t lane.statuses = .failed) := by
  constructor
  · intro h
    have := (Core.effectiveTier_kernel_iff d (ss ++ lane.statuses)).mp h
    simp [Lane.statuses, lane, laneOf, laneClaims] at this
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
