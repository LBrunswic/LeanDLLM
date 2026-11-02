import ScmdReal.Gpu.Launch
import Scmd.Tree.Launch
import Scmd.Score
import Scmd.Score.External
/-!
# Tree.Launch — the A4 lane's training and draw launches over the GPU actuator's `Launch` / `DrawLaunch`

`ScmdReal.Gpu.Launch` models every v6 launch; its `Launch.tierOk` admits the v6 geometry tiers only. Since round 3
its `DrawLaunch` carries the tree flags and `DrawLaunch.admits` IS the tree draw's real guards (`knobsOk`'s `.tree`
branch is `check_sampler_args`' tree half, `armOk` is `check_sampler_arm` whole), so a `--sampler tree` job is an
instruction of the registered GPU actuator; an ADMITTED one is outside the GPU model's domain (no tree arm in
`ScmdReal.Gpu.Setup`, `Setup.samplerFollowed`), a REFUSED one inside it, predicted with its exit code. The A4
lane's launches are those same processes with a TREE tier and source:

* `TreeLaunch` = a `Launch` + `Scmd.Tree.Launch.TreeRunSpec` + `SourceCheck`. `TreeLaunch.admits` keeps every base
  guard that does not read the model tier's geometry, drops the four that do (`tierOk`, `shardOk`, `armOk`,
  `splitOk`/`identityOk` — they are the v6 view's contract; a tree tier is `PILOT_V5E` + the tree decoder and its
  inner `V5eSource` contract is not re-modelled), requires the record and the tree spec to agree on the fields they
  share, and adds the tree guards (`TreeRunSpec.admits`).
* `treeDrawAdmits l t` is `DrawLaunch.admits` of the draw `l` with `t`'s tree flags and checkpoint tree bit
  (`withTree`), at `--sampler tree` — Python's REAL refusals (`check_sampler_args`' tree half, `check_sampler_arm`,
  `_device`'s draw hosts). A tree job does not build a `SamplerConfig`, so `--steps ≥ 1` and the early-exit rule
  do not apply to it (`v5e_cli.py:522-526`), and `--n 0` is not refused (the loop writes nothing, exit 0).

No Mathlib, no `import Lean`. Sources: `scmd/train/run.py:779-1140, 3195-3215`, `scmd/eval/v5e_cli.py:307-535`.
-/

namespace ScmdReal.Tree

open ScmdReal.Gpu Scmd.Tree.Launch

/-! ## 1. The training launch -/

/-- A training launch on a tree tier: the resolved `Launch`, the tree fields, the sidecar/model/view checks.
`base.modelTier` is not read (a tree tier is not a `Scmd.Geometry.Tier`; `spec.modelTier` names it). -/
structure TreeLaunch where
  base : Launch
  spec : TreeRunSpec
  src : SourceCheck

/-- The record and the tree spec agree on what both carry. -/
def TreeLaunch.consistent (t : TreeLaunch) : Bool :=
  t.base.source == t.spec.source && t.base.arm == t.spec.arm && t.base.effGate == t.spec.gate &&
  t.base.eval.enabled == t.spec.evalEnabled && t.base.pTac.pos == t.spec.pTacPos &&
  t.base.ptrAuxWeight.pos == t.spec.ptrAuxPos

/-- The base guards that do not read the model tier's geometry or the v6 view contract. -/
def TreeLaunch.baseOk (l : Launch) : Bool :=
  l.unknownSetKeys.isEmpty && l.argvOk && l.basicOk && l.objectiveOk && l.optimKnobsOk && l.perfOk &&
  l.populationOk && l.keepEpochsOk && l.ckpt.keepAllOk && l.scheduleOk && l.gateOk && l.treeOk && l.deviceOk &&
  l.hostAllows && l.cardOk && l.evalOk && l.branchOk

/-- **A tree training launch's guards.** -/
def TreeLaunch.admits (t : TreeLaunch) : Bool := TreeLaunch.baseOk t.base && t.consistent && t.spec.admits t.src

/-- On CUDA a tree launch runs only where the host file names its `run.tier` (`check_host_allows`). -/
theorem TreeLaunch.refused_off_host (t : TreeLaunch) (hd : t.base.device = .cuda)
    (hh : t.base.hostTiersAllowed.contains t.base.tierLabel = false) : t.admits = false := by
  have h : t.base.hostAllows = false := by
    unfold Launch.hostAllows; rw [hd, hh]; rfl
  simp only [TreeLaunch.admits, TreeLaunch.baseOk, h, Bool.and_false, Bool.false_and]

/-- X-067 and X-068 are placed on node1; the three later tree arms on no host (each config's "Not placed on any
host … that is the orchestrator's"). src: config/hosts/node1.toml:68-80, configs/pilot40m-tree-{ext,pe,anc}.toml -/
theorem tree_tiers_placement :
    node1Tiers.contains "pilot40m-tree" = true ∧ node1Tiers.contains "pilot40m-tree-ar" = true ∧
    (∀ h ∈ hostTiers, ∀ t ∈ ["pilot40m-tree-ext", "pilot40m-tree-pe", "pilot40m-tree-anc", a4DraftTier],
      h.2.contains t = false) := by decide

/-- The tree tier the lane names is the draft stanza's a4 key — the explicit placeholder (no v6 tree config). -/
theorem a4DraftTier_is_stanza_key : a4DraftTier = Scmd.Score.External.a4PlaceholderTier ∧
    Scmd.Score.External.s50DraftStanza.armsByTier.lookup a4DraftTier = some "a4" := by decide +kernel

/-! ## 2. The draw launch -/

/-- The flat-only knobs a `DrawCfg` sets off their defaults (`_FLAT_KNOBS` restricted to what `DrawCfg` carries);
`ScmdReal.Gpu.DrawCfg.flatKnobs`. src: scmd/eval/v5e_cli.py:315-318 -/
def flatKnobsOf (c : DrawCfg) : List String := c.flatKnobs

/-- The tree guards' view of a draw: the sampler, the flat knobs, `--gold`, `--gold-corrupt`, `--ablation` and the
config's arm come from the `DrawLaunch`; the tree flags and the checkpoint's tree bit from `t`. -/
def treeArgsOf (l : DrawLaunch) (t : TreeDrawArgs) : TreeDrawArgs :=
  { t with sampler := l.cfg.sampler.name, flatKnobs := flatKnobsOf l.cfg, gold := l.gold,
           goldCorrupt := l.goldCorrupt, ablation := l.ablation, causal := l.configArm == "ar", dv := l.configDv }

/-- The draw `l` carrying `t`'s tree flags and its checkpoint's tree bit. -/
def withTree (l : DrawLaunch) (t : TreeDrawArgs) : DrawLaunch :=
  { l with treeSidecar := t.treeSidecar, treePolicy := t.treePolicy, treeMaxSteps := t.treeMaxSteps,
           treeLn := t.treeLn, configTree := t.tree }

/-- The tree guards read through the GPU surface are `treeArgsOf`'s. -/
theorem withTree_treeArgs (l : DrawLaunch) (t : TreeDrawArgs) : (withTree l t).treeArgs = treeArgsOf l t := rfl

/-- **A tree draw's guards**: `DrawLaunch.admits` of `withTree l t` at `--sampler tree` (`--gold-corrupt` is the
launch's, `DrawLaunch.goldCorrupt`; `t.goldCorrupt` is not read). That is `check_sampler_args` and `check_sampler_arm` (the tree refusals), `_device`'s draw
hosts, a population and a run. `--n 0` is admitted: Python does not refuse it (`v5e_draw.py:257`, `while j < n`
writes nothing and the job exits 0). src: scmd/eval/v5e_cli.py:146-202, 359-470, 511-535 -/
def treeDrawAdmits (l : DrawLaunch) (t : TreeDrawArgs) : Bool :=
  l.cfg.sampler == .tree && (withTree l t).admits

/-- The tree job's argv: `v5e-draw`'s, with the tree flags it set. src: scmd/eval/v5e_cli.py:1376-1394 -/
def treeDrawArgv (l : DrawLaunch) (t : TreeDrawArgs) : List String := (withTree l t).argv

/-- **An A4 draw on the S50 population, at the S50 draft's draw budget**: `draws_per_target = 160` in batches of
`draw_batch = 32` (`doc/v6-gates-draft-2026-10-19.toml:138, 149`; `draws_min = 33 ≤ 160`, and pass@32 needs
`n > 32`), `--sampler tree` at `T = 0.7` with the built sidecar on a tree config, every flat knob at its default. -/
def a4DrawLaunch : DrawLaunch :=
  { config := "configs/pilot40m-tree.toml", run := "<a4 run id>", step := 0, release := "<release>",
    out := "<campaign>/draws/a4", n := 160, batch := 32, drawSeed := 1, loadSeed := 20261004, loadEpoch := 0,
    cfg := { steps := drawStepsDefault, temperatureMilli := 700, syntaxL1 := false, maxTake := 0, earlyExit := false,
             eligibleDomain := false, sampler := .tree }, gold := false,
    treeSidecar := a4Draw.treeSidecar, treePolicy := a4Draw.treePolicy, configTree := a4Draw.tree }

/-- The A4 draw's budget is the S50 stanza's: `n = draws_per_target`, `batch = draw_batch`, `draws_min ≤ n`, and
`n > 32` (pass@32's table needs it, `Scmd.Score.External.predictScore`). -/
theorem a4DrawLaunch_budget :
    a4DrawLaunch.n = Scmd.Score.s50Draft.drawsPerTarget ∧ a4DrawLaunch.batch = 32 ∧
      Scmd.Score.s50Draft.drawsMin ≤ a4DrawLaunch.n ∧ 32 < a4DrawLaunch.n := by decide

/-- **The A4 draw is admitted by Python's real guards** — through the registered GPU actuator's own
`DrawLaunch.admits`, and through `treeDrawAdmits`. -/
theorem a4DrawLaunch_admits : a4DrawLaunch.admits = true := by decide

theorem a4DrawLaunch_admitted : treeDrawAdmits a4DrawLaunch a4Draw = true := by decide

/-- `--n 0` on a tree job is admitted (Python writes nothing and exits 0). -/
theorem tree_n_zero_admitted : treeDrawAdmits { a4DrawLaunch with n := 0 } a4Draw = true := by decide

/-- The A4 draw is refused off the stage's `draw_hosts` (`_device`), e.g. on the third box (`socket.gethostname()` =
`ladmin-System-Product-Name`, `config/fleet.toml:242-248`) under `S43f`. -/
theorem a4_draw_refused_on_third :
    ({ a4DrawLaunch with host := "ladmin-System-Product-Name" } : DrawLaunch).admits = false := by decide

/-- A tree flag on a flat job is refused by the GPU actuator's own guards. -/
theorem flat_draw_tree_flag_refused_gpu :
    ({ a4DrawLaunch with cfg := { a4DrawLaunch.cfg with sampler := .confidence }, configTree := false } :
      DrawLaunch).admits = false := by decide

/-- The S50 headline sampler (`l1seq`: `--syntax l1 --max-take-per-step 1 --early-exit`) on a tree job is REFUSED:
its knobs are `ConfidenceSampler`'s and `TreeSampler` has none of them. -/
theorem l1seq_tree_refused :
    treeDrawAdmits { a4DrawLaunch with cfg := { DrawCfg.s50 with sampler := .tree } } a4Draw = false := by decide

/-- `--gold` on a tree job is refused: the tree's positive control is the tree gold control (R11). -/
theorem tree_gold_job_refused : treeDrawAdmits { a4DrawLaunch with gold := true } a4Draw = false := by decide

/-- …and so is `--gold-corrupt K` (`check_sampler_args`, `v5e_cli.py:402-404`), now a field of the launch. -/
theorem tree_gold_corrupt_job_refused : treeDrawAdmits { a4DrawLaunch with goldCorrupt := 2 } a4Draw = false := by
  decide

/-- A tree job with zero `--steps` is admitted: no `SamplerConfig` is built for it. -/
theorem tree_steps_zero_admitted :
    treeDrawAdmits { a4DrawLaunch with cfg := { a4DrawLaunch.cfg with steps := 0 } } a4Draw = true := by decide

/-- The TreeAr control (X-068) is the causal `preorder` draw; the same checkpoint under `frontier-random` is refused. -/
theorem treeAr_draw :
    treeDrawAdmits { a4DrawLaunch with configArm := "ar" } { a4Draw with treePolicy := "preorder", causal := true }
      = true ∧
    treeDrawAdmits { a4DrawLaunch with configArm := "ar" } { a4Draw with causal := true } = false := by decide

end ScmdReal.Tree
