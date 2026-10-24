import Scmd.View
import Scmd.Tree.Launch

/-!
# Gpu.Launch — what the GPU actuator sends, and the guards that refuse it before the first allocation

Two processes reach the card (`ScmdReal/Gpu.lean`'s surface):

* **a training launch**, `python -m scmd.train.run --config C [--set k=v]… [--steps N | --stop-at-step N]
  [--resume] [--run-id R] [--run-id-file F] [--branch-from STEM] [--gate]` (`scmd/train/run.py:3503-3528`);
* **a draw launch**, `python -m scmd.eval.cli v5e-draw --config C --population P --population-key K --run R
  --step s --release … --n … --batch … --steps … --temperature … --draw-seed … --load-seed … --load-epoch …
  --syntax … --max-take-per-step … --schedule-domain … [--early-exit] --sampler …` (`scmd/eval/v5e_cli.py:1320-1394`,
  registered by `scmd/eval/cli.py:1710`; `scmd.eval.v5e_cli` itself has no `__main__`).

`Launch` is everything `scmd.train.run` has resolved before its first allocation, in two parts, both of which the
actuator SENDS in the sense of principle 2 (argv and files):

1. **the argv and the resolved config** — the `--config` file with its `include` chain and `--set` overrides,
   as `RunSpec.from_resolved` reads it (`run.py:481-770`);
2. **the files the process reads at the host it is sent to**: `config/hosts/<host>.toml`'s `tiers_allowed`, the
   card torch reports, the view's `manifest.json` and `splits.json`, `config/views/cores/<arm>.json`, the repo's
   cst2k artifact (`repoTokId`), the git tree's state, and — under `--branch-from` — the trunk checkpoint's meta.
   These are not chosen by the sender; they are carried in the input so that each card's domain
   (`ScmdReal.Pipeline.cardDomain`) can pin them to that card's actual files, and the link is claimed only there.

The run's internal randomness (data order, masks, init, the draw generator) is NOT here: it is the External's own
state, modelled in `ScmdReal.Gpu.Streams` as seed-derived streams.

`Launch.admits` is the conjunction of the refusals the Python makes before (or while) building the runner — each
clause names its `src`. Clauses not modelled are listed on `Launch.admits`. `DrawLaunch.admits` is the draw CLI's.

No Mathlib, no `import Lean`: every guard is a `Bool` evaluated by `decide`.
-/

namespace ScmdReal.Gpu

open Scmd.Geometry

/-! ## 1. Names the guards read -/

/-- @mirror scmd.common.schemas.SPLIT_NAMES_ALL = SPLITS + V6_SLICES. src: scmd/common/schemas.py:228-237 -/
def splitNamesAll : List String := ["file", "temporal", "novel_premises", "mathlib", "p2m", "ns_euler", "init", "std"]

/-- @mirror scmd.common.schemas.V6_SLICES. src: scmd/common/schemas.py:235 -/
def v6Slices : List String := ["mathlib", "p2m", "ns_euler", "init", "std"]

/-- @mirror scmd.train.curriculum.FAMILIES (`module_root_v1`). src: scmd/train/curriculum.py:77 -/
def families : List String := ["init", "std", "mathlib", "flt", "ns_euler"]

/-- @mirror scmd.train.run.ARMS. src: scmd/train/run.py:131 -/
def armNames : List String := ["scmd", "ar"]

/-- @mirror scmd.train.run.SOURCES. src: scmd/train/run.py:266 -/
def sources : List String := ["synthetic", "shards", "tree"]

/-- @mirror scmd.model.objective.PAD_NORMS. src: scmd/model/objective.py:120 -/
def padNorms : List String := ["base", "weighted", "content"]

/-- @mirror scmd.model.objective.T_WEIGHTS. src: scmd/model/objective.py:98 -/
def tWeights : List String := ["inv_t", "flat", "cart"]

/-- @mirror scmd.model.objective.AR_SCORINGS. src: scmd/model/objective.py:127 -/
def arScorings : List String := ["all", "natural"]

/-- @mirror scmd.train.ckpt.BRANCH_ALLOWED — the flattened keys a `--branch-from` config may change.
src: scmd/train/ckpt.py:705-708 -/
def branchAllowed : List String :=
  ["schedule_total_steps", "derived.schedule_steps", "schedule_shape", "decay_frac", "decay_shape", "cooldown_beta2",
   "floor_lr", "epochs", "derived.total_steps"]

/-- @mirror scmd.train.loop.TrainConfig.max_nonfinite_streak: the sixth consecutive skipped step raises
`TrainingDiverged`. src: scmd/train/loop.py:448, 1432-1435 -/
def maxNonfiniteStreak : Nat := 5

/-- @mirror scmd.train.v5e.ARM_OF_TIER at the v6 tiers (the D7 arm a model tier names), and V6_ARM.
src: scmd/train/v5e.py:66-98 -/
def armOfTier (t : Tier) : Option String := if t ∈ tiers then some "ambient500" else none

/-- @mirror scmd.train.v5e.V6_ARM. src: scmd/train/v5e.py:97 -/
def v6Arm : String := "ambient500"

/-! ## 2. Fractions — config floats as the decimals the TOML writes

A config float is carried as the exact fraction of its decimal literal (`0.0666667 = 666667/10⁷`), so a guard is a
`Nat` comparison `decide` can evaluate; the model casts it to `ℝ`. The double Python parses is the nearest one to it
(an fp detail the ε = 0 link neglects). -/

/-- A nonnegative decimal as `num / den`. -/
structure Frac where
  num : Nat
  den : Nat := 1
  deriving Repr, DecidableEq

def Frac.zero : Frac := ⟨0, 1⟩
def Frac.one : Frac := ⟨1, 1⟩
/-- `0 < x`. -/
def Frac.pos (x : Frac) : Bool := decide (0 < x.num ∧ 0 < x.den)
/-- `x ≤ 1`. -/
def Frac.leOne (x : Frac) : Bool := decide (x.num ≤ x.den)
/-- `x < 1`. -/
def Frac.ltOne (x : Frac) : Bool := decide (x.num < x.den)
/-- Equal as numbers (cross-multiplied). -/
def Frac.same (x y : Frac) : Bool := decide (x.num * y.den = y.num * x.den)
/-- Zero as a number. -/
def Frac.isZero (x : Frac) : Bool := x.num == 0

/-- Round half to even of `a / b` (Python's `round` on the exact quotient). -/
def roundHalfEvenNat (a b : Nat) : Nat :=
  let q := a / b
  let r := a % b
  if 2 * r < b then q else if b < 2 * r then q + 1 else if q % 2 = 0 then q else q + 1

/-! ## 3. The parts of a resolved config the guards read -/

/-- The `[eval]` table. Defaults are `EvalSpec`'s (absent `[eval]` = disabled). src: scmd/train/evalspec.py:30-127 -/
structure EvalSpec where
  enabled : Bool := false
  everySteps : Nat := 0
  limit : Nat := 2048
  limitSeed : Nat := 0
  draws : Nat := 2
  microBatch : Nat := 32
  atStepZero : Bool := true
  stratified : Bool := false
  splits : List String := []
  deriving Repr, DecidableEq

/-- `EvalSpec.due`: at step 0 when `at_step_zero`, else on the cadence. src: scmd/train/evalspec.py:129-134 -/
def EvalSpec.due (e : EvalSpec) (step : Nat) : Bool :=
  e.enabled && (if step = 0 then e.atStepZero else step % e.everySteps == 0)

/-- `EvalSpec.from_mapping`'s refusals. src: scmd/train/evalspec.py:72-127 -/
def EvalSpec.valid (e : EvalSpec) : Bool :=
  e.splits.all (· ∈ splitNamesAll) && e.splits.Nodup &&
  (!e.enabled || (decide (0 < e.everySteps) && decide (0 < e.draws) && decide (0 < e.microBatch) &&
    (!e.stratified || decide (0 < e.limit))))

/-- The `[ckpt]` table. Defaults are `base.toml`'s (`every_steps 0` = once per epoch, `retain 16`).
src: configs/base.toml `[ckpt]`, scmd/train/run.py:529-539, 950-990 -/
structure CkptSpec where
  everySteps : Nat := 0
  retain : Nat := 16
  pinFirst : Nat := 0
  keepAll : Bool := false
  keepEpochs : List Nat := []
  deriving Repr, DecidableEq

/-- `check_keep_all`: `keep_all` needs `retain = 0`, `pin_first = 0` and no `keep_epochs`; `retain = 0` without
`keep_all` is refused. src: scmd/train/run.py:954-974 -/
def CkptSpec.keepAllOk (c : CkptSpec) : Bool :=
  if c.keepAll then c.retain == 0 && c.pinFirst == 0 && c.keepEpochs.isEmpty else decide (0 < c.retain)

/-- One `[[curriculum.phases]]` entry. src: configs/pilot40m-v6-curriculum.toml, scmd/train/curriculum.py -/
structure CurriculumPhase where
  name : String
  add : List String
  floorStep : Nat := 0
  capStep : Nat := 0
  deriving Repr, DecidableEq

/-- The `[curriculum]` table (A8). src: scmd/train/curriculum.py (`CurriculumSpec`), configs/pilot40m-v6-curriculum.toml -/
structure CurriculumSpec where
  enabled : Bool := false
  /-- `"heldout"` (the trigger reads the in-loop eval) or `"schedule"`. -/
  advance : String := "heldout"
  totalSteps : Nat := 0
  phases : List CurriculumPhase := []
  deriving Repr, DecidableEq

/-- The families phase `k` trains on: the cumulative `add` sets. src: scmd/train/curriculum.py:431-459 -/
def CurriculumSpec.familiesOf (c : CurriculumSpec) (k : Nat) : List String :=
  ((c.phases.take (k + 1)).map (·.add)).flatten

/-- The last boundary a cooldown branch may not anneal before: the last cap (heldout mode) or the last phase start
(schedule mode, the floor steps here). src: scmd/train/run.py:858-873 -/
def CurriculumSpec.lastBoundary (c : CurriculumSpec) : Nat :=
  ((c.phases.drop 1).map (fun p => if c.advance == "heldout" then p.capStep else p.floorStep)).foldl max 0

/-- The training population: which view rows the index stream iterates.
src: scmd/train/run.py:497-505 (`split`), 605-650 (`train_families`, `train_subsample`), 673-676 (`curriculum`) -/
structure Population where
  /-- `data.split`: a row trains when it is TRAIN-side in every named split (`v5e.train_universe`). -/
  split : List String := []
  /-- `data.train_families` (A1): the families, by `module_root_v1`, whose rows the stream iterates. -/
  trainFamilies : List String := []
  /-- `data.train_subsample = {n, seed}` (A1b): a seeded uniform subsample of the train universe. -/
  trainSubsample : Option (Nat × Nat) := none
  /-- `[curriculum]` (A8). -/
  curriculum : CurriculumSpec := {}
  deriving Repr, DecidableEq

/-- An `[optim]` learning-rate schedule. src: scmd/train/loop.py:190-276 (`LrSchedule`) -/
structure Schedule where
  shape : String := "cosine"
  peak : Frac := ⟨3, 10000⟩
  floor : Frac := ⟨3, 100000⟩
  warmup : Nat := 2000
  /-- What the decay anneals over: `schedule_total_steps`, or the run's `total_steps` when that is 0. -/
  total : Nat := 0
  decayFrac : Frac := Frac.zero
  decayShape : String := "linear"
  deriving Repr, DecidableEq

/-- `LrSchedule.decay_start`: `max(warmup, round(total · (1 − decay_frac)))` under WSD, `warmup` otherwise.
src: scmd/train/loop.py:271-276 -/
def Schedule.start (s : Schedule) : Nat :=
  if s.shape == "wsd" then max s.warmup (roundHalfEvenNat (s.total * (s.decayFrac.den - s.decayFrac.num)) s.decayFrac.den)
  else s.warmup

/-- **The branch's LR-continuity rule, decidably** (`require_lr_prefix`: `branch.lr(k) = trunk.lr(k)` for every
`k ≤ s`, and `branch.decay_start ≥ s`). This is a SUFFICIENT condition (two WSD schedules with the same peak and
warmup whose decays both start at or after `s` agree on `[0, s]` — `ScmdReal.Gpu.lrPrefix_sound`), so the model
refuses a superset of what Python refuses (e.g. a branch past a trunk's decay start reproducing that decay).
src: scmd/train/loop.py:310-339 -/
def lrPrefixOk (trunk branch : Schedule) (s : Nat) : Bool :=
  trunk.shape == "wsd" && branch.shape == "wsd" && trunk.peak.same branch.peak && trunk.warmup == branch.warmup &&
  decide (s ≤ trunk.start) && decide (s ≤ branch.start)

/-- An arm's committed core list, at the fields `resolve_arm` reads: `arm`, the number of constants, and
`source.database_id`. src: scmd/train/v5e.py:317-366, config/views/cores/<arm>.json -/
structure CoreList where
  arm : String
  nConstants : Nat
  sourceDatabaseId : String
  deriving Repr, DecidableEq

/-- `config/views/cores/ambient500.json` (`format scmd-view-core/1`): arm `ambient500`, 500 constants, built from
the v6.beta database `59a84fd0…` (the encode view's). src: config/views/cores/ambient500.json -/
def ambient500 : CoreList :=
  { arm := "ambient500", nConstants := 500,
    sourceDatabaseId := "59a84fd0825ec6e1d9f0a3e07caedc052e0d3363a8b30fbaa789af5ab13d0272" }

/-- A data position as a checkpoint's meta records it. src: scmd/train/ckpt.py:274-299 (`DataPosition`) -/
structure DataPos where
  epoch : Nat
  epochSeed : Nat
  cursor : Nat
  examplesSeen : Nat
  deriving Repr, DecidableEq

/-! ## 4. A6 (DV): its tiers, its view and `dv_contract` -/

/-- @mirror scmd.model.scmd.PILOT_V6_DV = `_dv_tier(PILOT_V6)`: the pilot's widths with `n_core = 0`, no index pool,
no roles, `dv = True`, `dynamic_size = 2048`. src: scmd/model/scmd.py:1077-1088 -/
def pilotV6Dv : Tier := { name := "pilot_v6_dv", d := 512, h := 8, nEnc := 2, nDec := 9 }
/-- @mirror scmd.model.scmd.MICRO_V6_DV. src: scmd/model/scmd.py:1087 -/
def microV6Dv : Tier := { name := "micro_v6_dv", d := 256, h := 8, nEnc := 1, nDec := 5 }
/-- @mirror scmd.model.scmd.SMALL_V6_DV. src: scmd/model/scmd.py:1088 -/
def smallV6Dv : Tier := { name := "small_v6_dv", d := 48, h := 4, nEnc := 2, nDec := 2 }

def dvTiers : List Tier := [pilotV6Dv, microV6Dv, smallV6Dv]

/-- @mirror scmd.model.scmd.V6_DV_DYNAMIC_SIZE — `|D|`, ruling R7. src: scmd/model/scmd.py:1077 -/
def dvDynamicSize : Nat := 2048

/-- An A6 view's manifest at the fields `dv_contract` reads (`[dv]`, the tokenizer, the geometry).
src: scmd/train/dv_source.py:87-181 -/
structure DvView where
  viewId : String
  hasDvTable : Bool
  capacity : Nat
  stubs : Bool
  coupleDeclUses : Bool
  tokenizerName : String
  tokenizerId : String
  vocabSize : Nat
  selfId : Option Nat
  stage : String
  lt : Nat
  ly : Nat
  lp : Nat
  deriving Repr, DecidableEq

/-- What `dv_contract` reads besides the manifest: `config/views/dv_capacity.json`'s `dynamic_size`, this repo's
re-derived id of the view's cst2k artifact (`none` when it cannot be derived), and whether that artifact is the
dynamic-locals tokenizer (`rule.dynamic_locals`, R15). src: scmd/train/dv_source.py:118-160 -/
structure DvEnv where
  capacityRecord : Option Nat := some dvDynamicSize
  repoTokId : Option String := none
  artifactDynamic : Bool := false
  deriving Repr, DecidableEq

inductive DvProblem
  | notDvTier | noDvTable | capacity | capacityRecord | stubs | coupleDeclUses | indexPoolOrCore | tokenizer
  | tokenizerUnderivable | tokenizerId | notDynamic | vocabOutside | encodeVocab | selfId | geometry (key : String)
  | roles
  deriving Repr, DecidableEq

/-- **`dv_contract`** for a DV tier (every DV tier shares the v6 geometry and `|D|`, has no index pool, no core rows
and no roles). Empty means the contract holds. src: scmd/train/dv_source.py:87-181 -/
def dvContract (v : DvView) (e : DvEnv) (t : Tier) (tokenizerKey : String) : List DvProblem :=
  if t ∉ dvTiers then [.notDvTier] else
  if !v.hasDvTable then [.noDvTable] else
  (if v.capacity ≠ dvDynamicSize then [DvProblem.capacity] else []) ++
  (match e.capacityRecord with | some c => if c ≠ v.capacity then [.capacityRecord] else [] | none => []) ++
  (if !v.stubs then [.stubs] else []) ++
  (if !v.coupleDeclUses then [.coupleDeclUses] else []) ++
  (if tokenizerKey ≠ "cst2k" ∨ v.tokenizerName ≠ "cst2k" then [.tokenizer] else
    match e.repoTokId with
    | none => [.tokenizerUnderivable]
    | some id => (if id ≠ v.tokenizerId then [.tokenizerId] else []) ++ (if !e.artifactDynamic then [.notDynamic] else [])) ++
  (if ¬ (0 < v.vocabSize ∧ v.vocabSize ≤ vTok) then [.vocabOutside]
   else if v.stage = "encode" ∧ v.vocabSize ≠ vTok then [.encodeVocab] else []) ++
  (match v.selfId with | some s => if s < max v.vocabSize 1 then [] else [.selfId] | none => [.selfId]) ++
  (if Scmd.Geometry.lt ≠ v.lt then [.geometry "lt"] else []) ++
  (if Scmd.Geometry.ly ≠ v.ly then [.geometry "ly"] else []) ++
  (if Scmd.Geometry.lp ≠ v.lp then [.geometry "lp"] else [])

/-- A6's configs pin a placeholder: `data.view_id = "placeholder:the-a6-dv-view-is-not-built-yet"`.
src: configs/pilot40m-v6-dv.toml `[data]`, configs/micro-v6-dv.toml -/
def dvPlaceholderViewId : String := "placeholder:the-a6-dv-view-is-not-built-yet"

/-! ## 5. The launch record -/

/-- The device `resolve_device` returns. -/
inductive Device
  | cuda | cpu
  deriving Repr, DecidableEq

/-- **One `scmd.train.run` invocation**, resolved: its argv, the resolved config's fields the guards and the model
read, and the host files it reads (see the module docstring). Fields with a default carry `RunSpec`'s default for
an absent key (`run.py:543-676`). src: scmd/train/run.py:481-770, 3399-3528 -/
structure Launch where
  -- ── the argv ──────────────────────────────────────────────────────────────────────────────
  config : String
  sets : List String
  stopAtStep : Nat
  resume : Bool
  runId : String
  branchFrom : String
  gate : Bool
  /-- `--steps N`: relative to the resumed step (`0` = the config's end). src: scmd/train/run.py:3509 -/
  steps : Nat := 0
  runIdFile : String := ""
  /-- What `RunSpec`'s strict `--set` resolution found absent (refused, `ConfigError`, exit 2). -/
  unknownSetKeys : List String
  -- ── the resolved config ───────────────────────────────────────────────────────────────────
  /-- `run.tier`: the label `tiers_allowed` is checked against. -/
  tierLabel : String
  modelTier : Tier
  coreShown : Bool
  requireCuda : Bool
  source : String
  gpuName : String
  tokenizerKey : String
  viewId : String
  nExamples : Nat
  microBatch : Nat
  accumSteps : Nat
  epochs : Nat
  warmupSteps : Nat
  scheduleTotalSteps : Nat
  /-- top-level `seed` (`--set seed=N`). -/
  seed : Nat := 0
  /-- `run.arm`: `"scmd"` or `"ar"`. -/
  arm : String := "scmd"
  /-- `run.gate` in the FILE (`check_declared_card` reads this one, not `--gate`). -/
  specGate : Bool := false
  initSeedFromRun : Bool := false
  population : Population := {}
  kBucket : Bool := false
  lenBucket : Bool := false
  eval : EvalSpec := {}
  ckpt : CkptSpec := {}
  schedule : Schedule := {}
  clipNorm : Frac := Frac.one
  weightDecay : Frac := ⟨1, 10⟩
  emaDecay : Frac := ⟨999, 1000⟩
  beta1 : Frac := ⟨9, 10⟩
  beta2 : Frac := ⟨95, 100⟩
  eps : Frac := ⟨1, 100000000⟩
  optimizer : String := "adamw"
  cooldownBeta2 : Frac := Frac.zero
  samRho : Frac := Frac.zero
  samAdaptive : Bool := false
  lrSpread : String := "none"
  lrSpreadRatio : Frac := Frac.one
  lrSpreadBlock : Nat := 0
  padWeight : Frac := Frac.one
  padNorm : String := "base"
  eosTerminator : Bool := false
  tWeight : String := "inv_t"
  cartP : Frac := Frac.zero
  pTac : Frac := Frac.zero
  pBlock : Frac := Frac.zero
  ptrAuxWeight : Frac := Frac.zero
  arScoring : String := "all"
  compileModel : Bool := false
  flexCross : Bool := false
  peakTflopsPos : Bool := true
  autocast : String := "bf16"
  -- ── the files the process reads at its host ───────────────────────────────────────────────
  device : Device
  foundGpu : String
  hostTiersAllowed : List String
  manifest : Scmd.View.Manifest
  repoTokId : String
  /-- The view's trainable count as `v5e.identity` re-derives it from `manifest.json` and `splits.json`. -/
  viewTrainable : Nat
  /-- `splits.json`'s `splits`. -/
  viewSplits : List String := []
  /-- `config/views/cores/<list>.json`, when it exists. -/
  coreList : Option CoreList := none
  /-- This checkout's view-code sha (`scmd.data.view.spec.code_sha`). -/
  repoViewCodeSha : String := ""
  /-- `git status --porcelain` non-empty (`metrics.open_run(gate=True)` refuses). -/
  gitDirty : Bool := false
  /-- An A6 run's view and its environment (`none` on every non-DV run). -/
  dvView : Option DvView := none
  dvEnv : DvEnv := {}
  /-- Under `--branch-from`: the trunk meta's `run_id`, its `step`, the flattened keys whose resolved values differ
  between its `config_resolved` and this config, and its schedule. -/
  branchParentRunId : String := ""
  branchStep : Nat := 0
  branchDiff : List String := []
  parentSchedule : Schedule := {}

/-! ### Derived counts -/

/-- `steps_per_epoch = ceil(n / (micro × accum))`. src: scmd/train/loop.py:141-153 -/
def Launch.stepsPerEpoch (l : Launch) : Nat :=
  let b := l.microBatch * l.accumSteps
  (l.nExamples + b - 1) / b

/-- `total_steps = steps_per_epoch × epochs`, or `[curriculum].total_steps` under a curriculum.
src: scmd/train/run.py:1152-1158 -/
def Launch.totalSteps (l : Launch) : Nat :=
  if l.population.curriculum.enabled then l.population.curriculum.totalSteps else l.stepsPerEpoch * l.epochs

/-- `schedule_steps`: `schedule_total_steps` when set, else `total_steps`. src: scmd/train/run.py:1160-1175 -/
def Launch.scheduleSteps (l : Launch) : Nat := if l.scheduleTotalSteps = 0 then l.totalSteps else l.scheduleTotalSteps

/-- The run's LR schedule, with its anneal length resolved. -/
def Launch.lrSchedule (l : Launch) : Schedule := { l.schedule with warmup := l.warmupSteps, total := l.scheduleSteps }

/-- `ckpt_interval`: `ckpt.every_steps`, or once per epoch when 0. src: scmd/train/run.py:1177-1184 -/
def Launch.ckptInterval (l : Launch) : Nat := if l.ckpt.everySteps = 0 then l.stepsPerEpoch else l.ckpt.everySteps

/-- The splits the in-loop eval holds out: `[eval].splits`, default every split the run trains on.
src: scmd/train/run.py:3225 -/
def Launch.evalSplits (l : Launch) : List String := if l.eval.splits.isEmpty then l.population.split else l.eval.splits

/-- The effective gate flag: `--gate` or `run.gate`. src: scmd/train/run.py:2859 -/
def Launch.effGate (l : Launch) : Bool := l.gate || l.specGate

/-- The init seed: `seed` under `run.init_seed_from_run`, else 0. src: scmd/train/run.py:2884-2889 -/
def Launch.initSeed (l : Launch) : Nat := if l.initSeedFromRun then l.seed else 0

/-- Is this a DV (A6) tier? -/
def Launch.isDv (l : Launch) : Bool := decide (l.modelTier ∈ dvTiers)

/-! ### The argv -/

/-- The argv the actuator runs. src: scmd/train/run.py:3503-3528 -/
def Launch.argv (l : Launch) : List String :=
  ["python", "-m", "scmd.train.run", "--config", l.config] ++ l.sets.flatMap (fun s => ["--set", s]) ++
  (if l.steps = 0 then [] else ["--steps", toString l.steps]) ++
  (if l.stopAtStep = 0 then [] else ["--stop-at-step", toString l.stopAtStep]) ++
  (if l.resume then ["--resume"] else []) ++
  (if l.runId = "" then [] else ["--run-id", l.runId]) ++
  (if l.runIdFile = "" then [] else ["--run-id-file", l.runIdFile]) ++
  (if l.branchFrom = "" then [] else ["--branch-from", l.branchFrom]) ++
  (if l.gate then ["--gate"] else [])

/-! ### The guards, one per refusal -/

/-- `cmd_run`'s argv refusals: `--stop-at-step` and `--steps` together; `--branch-from` without an explicit
`--run-id`, or under the trunk's own id. src: scmd/train/run.py:3444-3461, 2808-2816 -/
def Launch.argvOk (l : Launch) : Bool :=
  (l.stopAtStep == 0 || l.steps == 0) &&
  (l.branchFrom == "" || (l.runId != "" && l.branchParentRunId != l.runId))

/-- `RunSpec.check`'s first clauses: the arm, the source, the autocast, positive batch and count, `peak_tflops`, the
split names. src: scmd/train/run.py:779-797 -/
def Launch.basicOk (l : Launch) : Bool :=
  decide (l.arm ∈ armNames) && decide (l.source ∈ sources) && decide (l.autocast ∈ ["bf16", "fp32"]) &&
  decide (0 < l.microBatch) && decide (0 < l.accumSteps) && decide (0 < l.nExamples) && l.peakTflopsPos &&
  l.population.split.all (· ∈ splitNamesAll)

/-- `check_objective_knobs`. src: scmd/train/run.py:999-1051 -/
def Launch.objectiveOk (l : Launch) : Bool :=
  l.padWeight.pos && decide (l.padNorm ∈ padNorms) && decide (l.tWeight ∈ tWeights) &&
  ((l.tWeight == "cart") == (l.cartP.pos && l.cartP.ltOne)) && l.pBlock.leOne && l.pTac.leOne &&
  decide (l.arScoring ∈ arScorings) && (l.arm == "ar" || l.arScoring == "all") &&
  (l.arm != "ar" || (l.padWeight.same Frac.one && l.padNorm == "base" && !l.eosTerminator && l.tWeight == "inv_t" &&
    l.cartP.isZero && l.pBlock.isZero))

/-- `check_optim_arm_knobs`. src: scmd/train/run.py:1094-1117 -/
def Launch.optimKnobsOk (l : Launch) : Bool :=
  decide (l.schedule.shape ∈ ["cosine", "wsd"]) && decide (l.schedule.decayShape ∈ ["linear", "sqrt", "cosine"]) &&
  ((l.schedule.shape == "wsd") == (l.schedule.decayFrac.pos && l.schedule.decayFrac.leOne)) &&
  (l.cooldownBeta2.isZero || (l.schedule.shape == "wsd" && l.cooldownBeta2.ltOne)) &&
  decide (l.optimizer ∈ ["adamw", "muon_hybrid"]) && l.samRho.ltOne && (!l.samAdaptive || l.samRho.pos) &&
  decide (l.lrSpread ∈ ["none", "loguniform", "cycle"]) &&
  (l.lrSpread == "none" || (l.lrSpreadRatio.pos && l.lrSpreadRatio.ltOne)) &&
  ((l.lrSpread == "cycle") == decide (0 < l.lrSpreadBlock))

/-- `flex_cross_attention` needs `compile_model` (spec) and a CUDA device (`build_runner`).
src: scmd/train/run.py:802-812, 2897-2912 -/
def Launch.perfOk (l : Launch) : Bool := !l.flexCross || (l.compileModel && l.device == .cuda)

/-- `check_curriculum`, `check_train_families`, `check_train_subsample`: at most one row filter; each needs a
`shards` source, an explicit `ckpt.every_steps`, no `keep_epochs`; the two filters need a declared
`schedule_total_steps`; a heldout-advance curriculum needs `[eval]`; a curriculum's schedule is its own or a
cooldown branch's after its last boundary. src: scmd/train/run.py:838-952 -/
def Launch.populationOk (l : Launch) : Bool :=
  let p := l.population
  let cs := p.curriculum
  let fams := !p.trainFamilies.isEmpty
  let sub := p.trainSubsample.isSome
  (!fams || (p.trainFamilies.all (· ∈ families) && p.trainFamilies.Nodup && l.source == "shards" && !cs.enabled &&
      l.ckpt.keepEpochs.isEmpty && decide (0 < l.ckpt.everySteps) && decide (0 < l.scheduleTotalSteps))) &&
  (!sub || (l.source == "shards" && !fams && !cs.enabled && l.ckpt.keepEpochs.isEmpty &&
      decide (0 < l.ckpt.everySteps) && decide (0 < l.scheduleTotalSteps) &&
      (match p.trainSubsample with | some (n, _) => decide (1 ≤ n ∧ n ≤ l.viewTrainable) | none => true))) &&
  (!cs.enabled || (l.source == "shards" && decide (0 < l.ckpt.everySteps) && l.ckpt.keepEpochs.isEmpty &&
      (l.scheduleTotalSteps == 0 || l.scheduleTotalSteps == cs.totalSteps ||
        decide (cs.lastBoundary ≤ l.scheduleTotalSteps ∧ l.scheduleTotalSteps < cs.totalSteps)) &&
      (cs.advance != "heldout" || l.eval.enabled) && !cs.phases.isEmpty &&
      cs.phases.all (fun ph => ph.add.all (· ∈ families))))

/-- `check_keep_epochs`: each named epoch in `[1, epochs]` and its end a checkpoint step. src: scmd/train/run.py:976-987 -/
def Launch.keepEpochsOk (l : Launch) : Bool :=
  l.ckpt.keepEpochs.all (fun e => decide (1 ≤ e ∧ e ≤ l.epochs) &&
    (l.ckpt.everySteps == 0 || (e * l.stepsPerEpoch) % l.ckpt.everySteps == 0))

/-- `RunSpec.check`'s schedule clauses: warmup shorter than the run; the pinned LR horizon inside it.
src: scmd/train/run.py:820-835 -/
def Launch.scheduleOk (l : Launch) : Bool :=
  decide (0 < l.microBatch * l.accumSteps) && decide (l.warmupSteps < l.totalSteps) &&
  decide (l.scheduleTotalSteps ≤ l.totalSteps)

/-- `RunSpec.check_gate` at the EFFECTIVE flag: a gate run reads shards and names its card.
src: scmd/train/run.py:1119-1140, 2859 -/
def Launch.gateOk (l : Launch) : Bool := !l.effGate || (l.source == "shards" && l.gpuName != "")

/-- `metrics.open_run(gate=True)`: a gate run refuses a dirty tree. src: scmd/train/run.py:1131-1133 (docstring),
scmd/train/metrics.py (`open_run`) -/
def Launch.treeOk (l : Launch) : Bool := !(l.effGate && l.gitDirty)

/-- `resolve_device`'s refusal: `require_cuda` and not CUDA. src: scmd/train/run.py:1322-1347 -/
def Launch.deviceOk (l : Launch) : Bool := !l.requireCuda || l.device == .cuda

/-- `check_host_allows`: on CUDA, `run.tier` is in the host's `tiers_allowed` (a CPU run is exempt).
src: scmd/train/run.py:1350-1365 -/
def Launch.hostAllows (l : Launch) : Bool := l.device != .cuda || l.hostTiersAllowed.contains l.tierLabel

/-- `check_declared_card`: on the CPU a run whose FILE says `gate` is refused; on CUDA a file-gate run must be on the
declared card; a mismatch otherwise is a recorded warning. src: scmd/train/run.py:1368-1400 -/
def Launch.cardOk (l : Launch) : Bool :=
  match l.device with
  | .cpu => !l.specGate
  | .cuda => !l.specGate || l.gpuName == "" || l.foundGpu == l.gpuName

/-- `run.model_tier in TIERS`, restricted to the v6 and v6-DV tiers this model names. src: scmd/train/run.py:2864-2866 -/
def Launch.tierOk (l : Launch) : Bool := decide (l.modelTier ∈ tiers) || l.isDv

/-- `check_shard_vocab_contract`: the declared view id is the shard's (`check_view_id`), then `dv_contract` for a
DV tier or `v5e.contract` (with the run's tokenizer key) otherwise. Synthetic sources are skipped.
src: scmd/train/run.py:2310-2349, scmd/train/v5e.py:155-172, 208-296, scmd/train/dv_source.py:87-181 -/
def Launch.shardOk (l : Launch) : Bool :=
  l.source == "synthetic" ||
  (if l.isDv then
    match l.dvView with
    | none => false
    | some v => Scmd.View.isHex64 l.viewId && l.viewId == v.viewId && (dvContract v l.dvEnv l.modelTier l.tokenizerKey).isEmpty
  else
    (Scmd.View.checkViewId l.viewId l.manifest).isEmpty && l.tokenizerKey == "cst2k" &&
    (Scmd.View.contract l.manifest l.repoTokId l.modelTier l.coreShown).isEmpty)

/-- `resolve_arm`: the v6 tier's arm is `ambient500` and needs `core_shown`; its core list exists, names its arm,
has `n_core` constants, and (non-empty) was built from the view's database. A DV tier reads no core list.
src: scmd/train/v5e.py:317-366 -/
def Launch.armOk (l : Launch) : Bool :=
  l.source == "synthetic" || l.isDv ||
  (match armOfTier l.modelTier with
   | none => false
   | some a =>
     (a != v6Arm || l.coreShown) &&
     match l.coreList with
     | none => false
     | some c => c.arm == a && c.nConstants == nCore && (c.nConstants == 0 || c.sourceDatabaseId == l.manifest.databaseId))

/-- `v5e.train_universe`: every `data.split` name is one `splits.json` has (and selects a row: `viewTrainable > 0`).
src: scmd/train/v5e.py:698-716 -/
def Launch.splitOk (l : Launch) : Bool :=
  l.source == "synthetic" || l.population.split.isEmpty ||
  (l.population.split.all (· ∈ l.viewSplits) && decide (0 < l.viewTrainable))

/-- The `n_examples` identity, and a gate run's two view refusals (an encode-stage view, the view code unmoved).
src: scmd/train/v5e.py:738-780 -/
def Launch.identityOk (l : Launch) : Bool :=
  l.source == "synthetic" ||
  (l.viewTrainable == l.nExamples &&
   (!l.effGate || (l.manifest.stage == "encode" && l.manifest.codeSha == l.repoViewCodeSha)))

/-- `_build_evaluator`'s refusals on a v5e/v6 view: `[eval]` needs a shards source and a split to hold out, every
held-out split one the run trains on and one `splits.json` has. src: scmd/train/run.py:3186-3250 -/
def Launch.evalOk (l : Launch) : Bool :=
  l.eval.valid &&
  (!l.eval.enabled ||
    (l.source == "shards" && !l.evalSplits.isEmpty && l.evalSplits.all (· ∈ l.population.split) &&
     l.evalSplits.all (· ∈ l.viewSplits)))

/-- `--branch-from`: the config differs from the trunk's only in `BRANCH_ALLOWED`, and the LR prefix rule holds at
the trunk checkpoint's step (`lrPrefixOk`, sufficient). src: scmd/train/ckpt.py:705-740, scmd/train/loop.py:310-339 -/
def Launch.branchOk (l : Launch) : Bool :=
  l.branchFrom == "" || (l.branchDiff.all (· ∈ branchAllowed) && lrPrefixOk l.parentSchedule l.lrSchedule l.branchStep)

/-- **The pre-launch guards.** Every clause is a refusal in the Python before the first optimiser step. Its exit code is
`Launch.refusalExit`, NOT always 2: `main` (`run.py:3531-3555`) catches `RunError`, `ConfigError`, `SchemaMismatch`,
`DaemonError` and `MetricError` and exits 2, but the `[eval]` table's refusals (`EvalSpec.valid`, inside `evalOk`) are
`InLoopEvalError(RuntimeError)` (`evalspec.py:20`), raised while `RunSpec.from_resolved` builds its arguments
(`run.py:734`); nothing catches it, so the process dies with a traceback and exit 1. Not modelled: the tree tiers and their source (`check_tree`), the GPU lease
(`GpuBusy`), `check_v5e_batch`'s value rules (stated as the model's domain instead, `batchOk`), the corpus input
checks of pre-v5e shards, `ProvenanceDrift` on a reused run id, `ConfigDrift`/`DataPositionDrift` on resume,
`refuse_stale_index`. Unenforced couplings the Python does not check are named in `ScmdReal.Gpu`
(`ProofEosCoupled`, `proofEos_not_enforced`). src: scmd/train/run.py:779-1140, 2846-3080, 3399-3460 -/
def Launch.admits (l : Launch) : Bool :=
  l.unknownSetKeys.isEmpty && l.argvOk && l.basicOk && l.objectiveOk && l.optimKnobsOk && l.perfOk &&
  l.populationOk && l.keepEpochsOk && l.ckpt.keepAllOk && l.scheduleOk && l.gateOk && l.treeOk && l.deviceOk &&
  l.hostAllows && l.cardOk && l.tierOk && l.shardOk && l.armOk && l.splitOk && l.identityOk && l.evalOk &&
  l.branchOk

/-- A refusal raised while the config is PARSED, before `EvalSpec.from_mapping` runs (the arguments of `RunSpec(…)`
are evaluated in order): an unknown `--set` key (`config_mod.resolve`, `ConfigError`), or `data.train_subsample.n < 1`
(`_train_subsample`, `RunError`, `run.py:1258-1276`, evaluated before `eval_spec=` at `run.py:731-734`). Both exit 2.
-/
def Launch.parseRefused (l : Launch) : Bool :=
  !l.unknownSetKeys.isEmpty || (match l.population.trainSubsample with | some (n, _) => n == 0 | none => false)

/-- **The exit code of a refused launch.** `1` when the first refusal raised is the `[eval]` table's
`InLoopEvalError` (no parse refusal precedes it and `EvalSpec.valid` fails): an uncaught `RuntimeError`, Python's
exit 1. `2` otherwise: every other modelled refusal — the parse refusals, `RunSpec.check`'s clauses (called after
the constructor, `run.py:767`), `cmd_run`'s argv refusals and `build_runner`'s (`_build_evaluator`'s `[eval]`
refusals included, which are `RunError`s, `run.py:3186-3250`) — is one `main` catches.
src: scmd/train/run.py:690-767, 3399-3461, 3531-3555; scmd/train/evalspec.py:20, 72-127 -/
def Launch.refusalExit (l : Launch) : Nat := if !l.parseRefused && !l.eval.valid then 1 else 2

/-- An invalid `[eval]` table on an otherwise parsable config exits 1, not 2. -/
theorem refusalExit_eval (l : Launch) (hp : l.parseRefused = false) (he : l.eval.valid = false) :
    l.refusalExit = 1 := by
  simp [Launch.refusalExit, hp, he]

/-- Any other refusal exits 2. -/
theorem refusalExit_two (l : Launch) (h : l.parseRefused = true ∨ l.eval.valid = true) : l.refusalExit = 2 := by
  rcases h with h | h <;> simp [Launch.refusalExit, h]

/-- A refusal exit is 1 or 2. -/
theorem refusalExit_cases (l : Launch) : l.refusalExit = 1 ∨ l.refusalExit = 2 := by
  unfold Launch.refusalExit; split <;> simp

/-- A launch on CUDA is refused on a host whose `tiers_allowed` lacks its label. -/
theorem refused_on_host_without_tier (l : Launch) (hd : l.device = .cuda)
    (ht : l.hostTiersAllowed.contains l.tierLabel = false) : l.admits = false := by
  have h : l.hostAllows = false := by simp only [Launch.hostAllows, hd, ht]; decide
  simp only [Launch.admits, h, Bool.and_false, Bool.false_and]

/-- A run whose FILE declares `run.gate` is refused on the CPU (`check_declared_card`). A `--gate` launch alone on
the CPU is refused only through `require_cuda` (`refused_requireCuda_on_cpu`). -/
theorem refused_gate_on_cpu (l : Launch) (hd : l.device = .cpu) (hg : l.specGate = true) : l.admits = false := by
  have h : l.cardOk = false := by simp [Launch.cardOk, hd, hg]
  simp only [Launch.admits, h, Bool.and_false, Bool.false_and]

/-- `require_cuda` on the CPU is refused (`resolve_device`). -/
theorem refused_requireCuda_on_cpu (l : Launch) (hd : l.device = .cpu) (hr : l.requireCuda = true) :
    l.admits = false := by
  have h : l.deviceOk = false := by simp [Launch.deviceOk, hd, hr]
  simp only [Launch.admits, h, Bool.and_false, Bool.false_and]

/-! ## 6. The host files and the gen-1 launches -/

/-- Every host file's `[gpu].tiers_allowed` at `47b70ba` (`[]` where it has none).
src: config/hosts/*.toml (`[gpu].tiers_allowed`) -/
def hostTiers : List (String × List String) :=
  [("gcp-cpu", []), ("gcp-l4", ["tiny", "pilot40m", "ar40m"]), ("gcp-lean", []),
   ("hyperlolipop", ["tiny", "micro"]),
   ("jiaming-US-Desktop-Infinite-RS", ["pilot40m-sig-d8", "pilot40m-sig-d8-dual", "pilot40m-sig-cdepth",
     "pilot40m-sig-cdepth-dual", "micro", "pilot40m", "pilot40m-v3", "pilot40m-screen", "micro-v5e",
     "micro-v5e-emit-base", "micro-v5e-emit-eos", "micro-v5e-emit-gate", "micro-v5e-emit-eosgate",
     "pilot40m-v5e-leancore", "pilot40m-v5e-ctl"]),
   ("node1-v5", []),
   ("node1", ["tiny", "pilot40m", "pilot40m-v3", "ar40m", "main150m", "stretch372m", "pilot40m-gnn",
     "pilot40m-sigbag", "pilot40m-combo", "pilot40m-sig-tele", "pilot40m-sig-d8", "micro-node1", "pilot40m-screen",
     "micro-v5e", "micro-v5e-emit-base", "micro-v5e-emit-eos", "micro-v5e-emit-gate", "micro-v5e-emit-eosgate",
     "pilot40m-v5e-top100", "pilot40m-tree", "pilot40m-v5e-e4d7", "pilot40m-v5e-e3d4", "pilot40m-v5e-e6d5",
     "ar40m-v5e", "pilot40m-tree-ar"]),
   ("ws-rtx5080-third-gpu1", ["micro", "pilot40m", "pilot40m-v3", "pilot40m-screen", "micro-v5e",
     "micro-v5e-emit-base", "micro-v5e-emit-eos", "micro-v5e-emit-gate", "micro-v5e-emit-eosgate",
     "pilot40m-v5e-none", "pilot40m-v5e-e4d7", "pilot40m-v5e-foundation"]),
   ("ws-rtx5080-third", ["micro", "pilot40m", "pilot40m-v3", "pilot40m-screen", "micro-v5e", "micro-v5e-emit-base",
     "micro-v5e-emit-eos", "micro-v5e-emit-gate", "micro-v5e-emit-eosgate", "pilot40m-v5e-top100",
     "pilot40m-v5e-e4d7", "pilot40m-v5e-e3d4", "pilot40m-v5e-foundation"]),
   ("ws-rtx5080-top-gpu1", ["micro", "pilot40m", "pilot40m-v3", "pilot40m-screen", "micro-v5e",
     "micro-v5e-emit-base", "micro-v5e-emit-eos", "micro-v5e-emit-gate", "micro-v5e-emit-eosgate",
     "pilot40m-v5e-leancore", "pilot40m-v5e-e6d5"]),
   ("ws-rtx5080-top", ["micro", "pilot40m", "pilot40m-v3", "pilot40m-screen", "micro-v5e", "micro-v5e-emit-base",
     "micro-v5e-emit-eos", "micro-v5e-emit-gate", "micro-v5e-emit-eosgate", "pilot40m-v5e-none",
     "pilot40m-v5e-e3d4"])]

/-- node1's `tiers_allowed`. src: config/hosts/node1.toml:68-80 -/
def node1Tiers : List String := ((hostTiers.find? (·.1 == "node1")).map (·.2)).getD []

/-- Every v6 `run.tier` label in `configs/` at `47b70ba`. src: configs/{pilot40m-v6,pilot40m-v6-none,
pilot40m-v6-a1,pilot40m-v6-a1b,pilot40m-v6-curriculum,pilot40m-v6-dv,ar40m-v6,micro-v6,micro-v6-dv}.toml `[run].tier`,
tests/unit/test_train_v6_configs.py:15-18 -/
def v6TierLabels : List String :=
  ["pilot40m-v6", "pilot40m-v6-none", "pilot40m-v6-a1", "pilot40m-v6-a1b", "pilot40m-v6-curriculum", "pilot40m-v6-dv",
   "ar40m-v6", "micro-v6", "micro-v6-dv"]

/-- **No host file admits a v6 tier today**: on CUDA every v6 launch is refused by `check_host_allows` on every
host (`tests/unit/test_train_v6_configs.py`: "NO host admits a v6 pilot tier yet"; placement is the orchestrator's). -/
theorem no_host_admits_v6 : ∀ h ∈ hostTiers, ∀ t ∈ v6TierLabels, h.2.contains t = false := by decide

/-- **This checkout's view-code sha** at `47b70ba`: `scmd.data.view.spec.code_sha()` run read-only in `~/LeanDLLM-lp2`
prints `73da3966…` (the value `ScmdReal.Pipeline.Config`'s repository External logs, `Config.lean:362, 411`). It is
NOT the encode view's built sha (`Scmd.View.v6aEncodeCodeSha = 4220735…`): the view was built by earlier view code,
so `v5e.view_code_check` reads `view_code_same = False` and a GATE run on it is refused (`v5e.py:764-766`).
src: scmd/data/view/spec.py (`code_sha`), scmd/train/v5e.py:727-766 -/
def repoViewCodeSha47b70ba : String := "73da3966a53405b49c45f984e94cf5ecc29d736ced34622bb4309e0bade7c30c"

/-- The gen-1 A0 pilot (`configs/pilot40m-v6-none.toml` over `pilot40m-v6.toml` over `base.toml`, resolved), against
the pinned encode view, launched fresh with no `--set` (the resolved `seed` is `base.toml`'s 0; a campaign sets
`--set seed=1`). `run.tier = "pilot40m-v6-none"` is the arm file's own label, which is what `check_host_allows`
reads. src: configs/pilot40m-v6.toml, configs/pilot40m-v6-none.toml:8-10, configs/base.toml -/
def pilotLaunch (hostTiers : List String) : Launch where
  config := "configs/pilot40m-v6-none.toml"
  sets := []
  stopAtStep := 756900
  resume := false
  runId := ""
  branchFrom := ""
  gate := false
  unknownSetKeys := []
  tierLabel := "pilot40m-v6-none"
  modelTier := pilotV6
  coreShown := true
  device := .cuda
  requireCuda := true
  source := "shards"
  gpuName := ""
  foundGpu := "NVIDIA GeForce RTX 4090"
  hostTiersAllowed := hostTiers
  tokenizerKey := "cst2k"
  viewId := Scmd.View.v6aEncodeViewId
  manifest := Scmd.View.v6aEncodeManifest
  repoTokId := Scmd.Tok.cst2kV6Id
  nExamples := Scmd.View.nTrainable
  viewTrainable := Scmd.View.nTrainable
  viewSplits := v6Slices
  coreList := some ambient500
  repoViewCodeSha := repoViewCodeSha47b70ba
  microBatch := 8
  accumSteps := 8
  epochs := 88
  warmupSteps := 2000
  scheduleTotalSteps := 756900
  initSeedFromRun := true
  population := { split := v6Slices }
  kBucket := true
  lenBucket := true
  eval := { enabled := true, everySteps := 5000, limit := 1000, draws := 4, microBatch := 32, atStepZero := true,
            stratified := true }
  ckpt := { everySteps := 8410, retain := 0, pinFirst := 0, keepAll := true }
  schedule := { shape := "wsd", decayFrac := ⟨666667, 10000000⟩ }
  padWeight := ⟨1, 10⟩
  eosTerminator := true
  compileModel := true
  flexCross := true

/-- The gen-1 schedule clauses hold: 8,629 steps/epoch × 88 epochs covers the 756,900-step horizon, and the WSD decay
starts at 706,440. -/
theorem pilotLaunch_schedule :
    (pilotLaunch []).stepsPerEpoch = 8629 ∧ (pilotLaunch []).scheduleOk = true ∧
    (pilotLaunch []).lrSchedule.start = 706440 := by decide

/-- The checkpoint cadence: every 8,410 steps; 756,900 = 90 × 8,410 and the 1× branch point 235,480 = 28 × 8,410 are
both checkpoint steps. src: configs/pilot40m-v6.toml `[ckpt]` -/
theorem pilotLaunch_ckpt :
    (pilotLaunch []).ckptInterval = 8410 ∧ 756900 % 8410 = 0 ∧ 235480 = 28 * 8410 ∧ 252300 = 30 * 8410 := by decide

/-- On a host that lists `pilot40m-v6-none` (hypothetical: none does), every guard admits the pinned launch. -/
theorem pilotLaunch_admitted : (pilotLaunch ["pilot40m-v6-none"]).admits = true := by decide

/-- **The checkout's view code is not the view's**: the pinned launch reads two different shas. -/
theorem pilotLaunch_view_code_moved (hs : List String) :
    (pilotLaunch hs).manifest.codeSha ≠ (pilotLaunch hs).repoViewCodeSha := by
  show Scmd.View.v6aEncodeManifest.codeSha ≠ repoViewCodeSha47b70ba
  decide

/-- **A GATE variant of the pinned A0 launch is refused, on every host and whatever card it names**: `identityOk`
refuses a gate run whose view code moved since the build (`v5e.identity`, `view_code_same = False`). The
non-gate launch (`gate := false`, `run.gate = false` in the file) is unaffected (`pilotLaunch_admitted`). -/
theorem pilotLaunch_gate_refused (hs : List String) (g : String) (spec : Bool) :
    ({ pilotLaunch hs with gate := true, gpuName := g, specGate := spec } : Launch).admits = false := by
  have h : ({ pilotLaunch hs with gate := true, gpuName := g, specGate := spec } : Launch).identityOk = false := by
    simp only [Launch.identityOk, Launch.effGate, pilotLaunch, Bool.true_or, Bool.not_true, Bool.false_or]
    decide
  simp only [Launch.admits, h, Bool.and_false, Bool.false_and]

/-- On a host that does not list it, it is refused. -/
theorem pilotLaunch_refused_without_label (hs : List String) (h : hs.contains "pilot40m-v6-none" = false) :
    (pilotLaunch hs).admits = false :=
  refused_on_host_without_tier _ rfl h

/-- **node1's host file refuses the pinned A0 launch** (and so does every other host file, `no_host_admits_v6`). -/
theorem pilotLaunch_refused_on_node1 : (pilotLaunch node1Tiers).admits = false :=
  pilotLaunch_refused_without_label _ (by decide)

/-- A1 (`configs/pilot40m-v6-a1.toml`): A0 with `data.train_families = ["mathlib", "init", "std"]`.
src: configs/pilot40m-v6-a1.toml -/
def a1Launch (hostTiers : List String) : Launch :=
  { pilotLaunch hostTiers with
    config := "configs/pilot40m-v6-a1.toml"
    tierLabel := "pilot40m-v6-a1"
    population := { split := v6Slices, trainFamilies := ["mathlib", "init", "std"] } }

/-- A1b (`configs/pilot40m-v6-a1b.toml`): `data.train_subsample = {n = 217878, seed = 20261020}`.
src: configs/pilot40m-v6-a1b.toml -/
def a1bLaunch (hostTiers : List String) : Launch :=
  { pilotLaunch hostTiers with
    config := "configs/pilot40m-v6-a1b.toml"
    tierLabel := "pilot40m-v6-a1b"
    population := { split := v6Slices, trainSubsample := some (217878, 20261020) } }

/-- A8's `[curriculum]`: three cumulative phases advanced by the held-out trigger. src: configs/pilot40m-v6-curriculum.toml -/
def a8Curriculum : CurriculumSpec where
  enabled := true
  advance := "heldout"
  totalSteps := 756900
  phases := [{ name := "init_std", add := ["init", "std"] },
             { name := "mathlib", add := ["mathlib"], floorStep := 5046, capStep := 25230 },
             { name := "flt_ns", add := ["flt", "ns_euler"], floorStep := 50460, capStep := 126150 }]

/-- A8 (`configs/pilot40m-v6-curriculum.toml`): three cumulative phases advanced by the held-out trigger, eval every
1,000 steps. src: configs/pilot40m-v6-curriculum.toml -/
def a8Launch (hostTiers : List String) : Launch :=
  { pilotLaunch hostTiers with
    config := "configs/pilot40m-v6-curriculum.toml"
    tierLabel := "pilot40m-v6-curriculum"
    eval := { (pilotLaunch hostTiers).eval with everySteps := 1000 }
    population := { split := v6Slices, curriculum := a8Curriculum } }

/-- The three arm launches pass every guard on a host listing their labels. -/
theorem armLaunches_admitted :
    (a1Launch ["pilot40m-v6-a1"]).admits = true ∧ (a1bLaunch ["pilot40m-v6-a1b"]).admits = true ∧
    (a8Launch ["pilot40m-v6-curriculum"]).admits = true := by decide

/-- A6 (`configs/pilot40m-v6-dv.toml`): A0 with the DV tier and A6's view, whose id is a PLACEHOLDER — no A6 view
is built. src: configs/pilot40m-v6-dv.toml -/
def dvLaunch (hostTiers : List String) : Launch :=
  { pilotLaunch hostTiers with
    config := "configs/pilot40m-v6-dv.toml"
    tierLabel := "pilot40m-v6-dv"
    modelTier := pilotV6Dv
    coreShown := false
    viewId := dvPlaceholderViewId
    coreList := none
    dvView := none }

/-- **Every A6 launch is refused at `check_view_id`**: its declared view id is not 64 hex — the placeholder working
as its comment says, on any host, whatever the view on disk. -/
theorem dvLaunch_refused (hs : List String) (v : Option DvView) (l : Launch) (hl : l = { dvLaunch hs with dvView := v }) :
    l.admits = false := by
  have hx : Scmd.View.isHex64 dvPlaceholderViewId = false := by decide
  have hdv : l.isDv = true := by subst hl; rfl
  have hid : l.viewId = dvPlaceholderViewId := by subst hl; rfl
  have hsrc : (l.source == "synthetic") = false := by subst hl; rfl
  have h : l.shardOk = false := by
    unfold Launch.shardOk
    rw [hsrc, hdv, hid]
    cases l.dvView with
    | none => rfl
    | some w => simp [hx]
  simp only [Launch.admits, h, Bool.and_false, Bool.false_and]

/-- The cooldown branch at 1× (`--branch-from <trunk step_000235480> --stop-at-step 252300` with
`--set optim.schedule_total_steps=252300` and its `decay_frac`): its schedule is WSD with the decay starting at the
branch step. src: configs/pilot40m-v6.toml:12-20, scmd/train/loop.py:342-360 (`cooldown_recipe`) -/
def branchSchedule : Schedule :=
  { shape := "wsd", total := 252300, decayFrac := ⟨16820, 252300⟩ }

theorem branchSchedule_start : branchSchedule.start = 235480 ∧
    lrPrefixOk (pilotLaunch []).lrSchedule branchSchedule 235480 = true := by decide

/-! ## 7. The draw's launch -/

/-- `--sampler`. src: scmd/eval/v5e_cli.py:310 (`SAMPLERS`) -/
inductive SamplerClass
  | confidence | tree | ar | dv
  deriving Repr, DecidableEq

def SamplerClass.name : SamplerClass → String
  | .confidence => "confidence" | .tree => "tree" | .ar => "ar" | .dv => "dv"

/-- @mirror scmd.eval.v5e_cli.DRAW_STEPS_DEFAULT. src: scmd/eval/v5e_cli.py:322 -/
def drawStepsDefault : Nat := 32

/-- The sampler knobs `v5e-draw` exposes and this model covers. The temperature is in thousandths (`700` = 0.7).
src: scmd/eval/v5e_cli.py:1328-1356, 1377-1383 -/
structure DrawCfg where
  steps : Nat
  temperatureMilli : Nat
  syntaxL1 : Bool
  maxTake : Nat
  earlyExit : Bool
  eligibleDomain : Bool
  sampler : SamplerClass := .confidence
  deriving Repr, DecidableEq

/-- `l1seq`: the S50 draft's primary sampler — `ConfidenceSampler`, `--syntax l1`, `--max-take-per-step 1`,
`--early-exit`, `T = 0.7` — at `steps` steps. The draft pins no steps; a genuinely SEQUENTIAL draw needs
`steps ≥ Ly = 512` (`v5e_cli.py:1338-1341`: "the last step takes everything left"). src:
doc/v6-gates-draft-2026-10-19.toml:144-148 -/
def DrawCfg.l1seq (steps : Nat) : DrawCfg :=
  { steps, temperatureMilli := 700, syntaxL1 := true, maxTake := 1, earlyExit := true, eligibleDomain := false }

/-- **`DrawCfg.s50`: `l1seq` at 512 steps** — the bridge reference's sampler (`l1seq/steps=512/T=0.7`,
`doc/v6-gen1-implementation-2026-10-19.md:292-311`; `v5e_score.bridge_check` refuses a sampler signature that
differs, `scmd/eval/v5e_score.py:381, 455-459`). -/
def DrawCfg.s50 : DrawCfg := DrawCfg.l1seq 512

/-- `l1seq` at fewer than `Ly` steps is not sequential (its last step takes several positions at once). -/
def DrawCfg.sequential (c : DrawCfg) : Bool := c.maxTake == 1 && decide (ly ≤ c.steps)

theorem s50_sequential : DrawCfg.s50.sequential = true := by decide

/-- `--ablation`: the §9 evaluation control a draw may be built under. `v5e-draw`'s argparse has
`choices = ("", "deps_removed")` (`v5e_cli.py:1368`): any other string is refused by argparse, exit 2.
`deps_removed` (X-087 (i), R1's control): every gold slot of the target's BASE is replaced by a distractor matched to
its stratum, drawn on its own stream `v5e/deps_removed`, and the batch carries no proof (`collate_v5e`,
`proof_withheld_by_ablation`). src: scmd/data/view/assemble2.py:54-66, 337-391, 640-650; scmd/eval/v5e_cli.py:96-110 -/
inductive Ablation
  | none | depsRemoved
  deriving Repr, DecidableEq

/-- The CLI string of an ablation; `none` = refused by argparse. -/
def Ablation.ofString : String → Option Ablation
  | "" => some .none
  | "deps_removed" => some .depsRemoved
  | _ => Option.none

/-- `v5e-draw`'s launch. Fields with a default carry the CLI's default, except `population`/`populationKey`, which
default to the S50 draft's pinned fixture and primary slice (the CLI itself refuses an empty `--population`).
The `config*`/`dv*` fields are what the draw reads from its `--config` and, for an A6 config, A6's view
(`DvSource.from_host`'s inputs); they are read only on an A6 (`configDv`) config. A flat config's source checks
(`V5eSource.from_host`) are not modelled: the draw DOMAIN presumes them (`ScmdReal.Gpu.domain`).
`stage` is `--stage` and `host` the host the process runs on (`socket.gethostname()`, the MACHINE's hostname — not the
host id `SCMD_HOST` selects, which differs on a second-GPU card): `_device` reads the stage's `draw_hosts`
(`stageDrawHosts`). `gold`/`goldCorrupt` are the two TEXT CONTROLS (`--gold`, `--gold-corrupt K`): each target's gold
proof, or `K` near misses of it, decoded as a draw is and written without a checkpoint load or a model forward
(`DrawLaunch.control`, `Setup.controlRecords`). The `tree*` fields are the four tree flags (`--tree-sidecar`, `--tree-policy`,
`--tree-max-steps`, `--tree-ln`) and `configTree` whether the `--config`'s model tier is a tree tier
(`TIERS[…].tree`), so a `--sampler tree` job is on this surface and `admits` is its real guards (round 3).
src: scmd/eval/v5e_cli.py:193-202, 1263-1394, doc/v6-gates-draft-2026-10-19.toml:128-136 -/
structure DrawLaunch where
  config : String
  run : String
  step : Nat
  release : String
  out : String
  n : Nat
  batch : Nat
  drawSeed : Nat
  loadSeed : Nat
  loadEpoch : Nat
  cfg : DrawCfg
  gold : Bool
  /-- `--gold-corrupt K` (`v5e_cli.py:1374-1375`, default 0): the negative control, `K` near misses per target. -/
  goldCorrupt : Nat := 0
  sets : List String := []
  population : String := "tests/fixtures/eval_populations_v6.json"
  populationKey : String := "mathlib"
  device : String := "cuda"
  ablation : String := ""
  /-- The `--config`'s `run.arm` (`"scmd"`/`"ar"`) and whether its model tier is DV: `check_sampler_arm`. -/
  configArm : String := "scmd"
  configDv : Bool := false
  /-- The `--config`'s `data.view_id`, `run.model_tier` and `data.tokenizer` (read on an A6 config). -/
  configViewId : String := ""
  configModelTier : Tier := pilotV6Dv
  configTokenizerKey : String := "cst2k"
  /-- On an A6 config: A6's view on disk and its environment (`dv_contract`'s inputs); `none` = no view. -/
  dvView : Option DvView := none
  dvEnv : DvEnv := {}
  /-- `--stage` (default `S43f`, `v5e_cli.py:54, 1277-1278`): the `gates.toml` stanza whose `draw_hosts` apply. -/
  stage : String := "S43f"
  /-- The host the draw runs on (`socket.gethostname()`); a card's domain pins it to the card's MACHINE hostname
  (`ScmdReal.Pipeline.Card.hostname`, not its host id). -/
  host : String := "node1"
  /-- `--tree-sidecar`, `--tree-policy` (argparse `choices = POLICIES`), `--tree-max-steps`, `--tree-ln`. -/
  treeSidecar : String := ""
  treePolicy : String := Scmd.Tree.Sampler.defaultPolicy.name
  treeMaxSteps : Nat := 0
  treeLn : Nat := 0
  /-- The `--config`'s model tier is a tree tier (`TIERS[spec.model_tier].tree`): `check_sampler_arm`'s `tree`. -/
  configTree : Bool := false

/-- **A control job** (`args.gold or args.gold_corrupt`, `v5e_cli.py:522, 528, 544, 567`): `--gold` or a non-zero
`--gold-corrupt`. `--gold` wins when both are given (`texts = [gold] if args.gold else corrupted_gold(…)`). -/
def DrawLaunch.control (l : DrawLaunch) : Bool := l.gold || l.goldCorrupt != 0

/-- Three decimals of a thousandths count (`700` ↦ `"0.700"`). -/
def milliStr (m : Nat) : String :=
  let f := toString (m % 1000)
  s!"{m / 1000}." ++ String.ofList (List.replicate (3 - f.length) '0') ++ f

/-- The argv. src: scmd/eval/v5e_cli.py:1263-1394, scmd/eval/cli.py:1710 -/
def DrawLaunch.argv (l : DrawLaunch) : List String :=
  ["python", "-m", "scmd.eval.cli", "v5e-draw", "--config", l.config] ++ l.sets.flatMap (fun s => ["--set", s]) ++
  (if l.population = "" then [] else ["--population", l.population]) ++
  (if l.populationKey = "" then [] else ["--population-key", l.populationKey]) ++
  (if l.gold then ["--gold"] else []) ++
  (if l.goldCorrupt = 0 then [] else ["--gold-corrupt", toString l.goldCorrupt]) ++
  (if l.control && l.run == "" then [] else ["--run", l.run]) ++
  (if l.step = 0 then [] else ["--step", toString l.step]) ++
  ["--release", l.release, "--out", l.out, "--n", toString l.n, "--batch", toString l.batch,
   "--steps", toString l.cfg.steps, "--temperature", milliStr l.cfg.temperatureMilli,
   "--draw-seed", toString l.drawSeed, "--load-seed", toString l.loadSeed, "--load-epoch", toString l.loadEpoch,
   "--syntax", if l.cfg.syntaxL1 then "l1" else "off", "--max-take-per-step", toString l.cfg.maxTake,
   "--schedule-domain", if l.cfg.eligibleDomain then "eligible" else "block", "--sampler", l.cfg.sampler.name,
   "--device", l.device, "--stage", l.stage] ++
  (if l.cfg.earlyExit then ["--early-exit"] else []) ++
  (if l.ablation = "" then [] else ["--ablation", l.ablation]) ++
  (if l.treeSidecar = "" then [] else ["--tree-sidecar", l.treeSidecar]) ++
  (if l.treePolicy = Scmd.Tree.Sampler.defaultPolicy.name then [] else ["--tree-policy", l.treePolicy]) ++
  (if l.treeMaxSteps = 0 then [] else ["--tree-max-steps", toString l.treeMaxSteps]) ++
  (if l.treeLn = 0 then [] else ["--tree-ln", toString l.treeLn])

/-! ### `config/gates.toml` at `47b70ba`, as `_device` reads it -/

/-- @mirror config/gates.toml @ 47b70ba: every stanza with a NON-EMPTY `[<stage>.thresholds]` (48; `S50` is not one
of them — it lives only in `doc/v6-gates-draft-2026-10-19.toml`). Checked: `tomllib` over the file at `47b70ba`. -/
def gatesThresholdStages : List String :=
  ["S0b", "S1", "S2", "S3", "S4", "S5", "S6", "S7", "S7b", "S7c", "S8b", "S8", "S9", "S10", "S11", "S12", "S13",
   "S14", "S15", "S16", "S17", "S18", "S19", "S20", "S21", "S22", "S23", "S24", "S25", "S26", "S27", "S28", "S29",
   "S30", "S31", "S33", "S34", "S40", "S41", "S42", "S43", "S43c", "S38", "S37", "S43d", "S43e", "S43f", "S43h"]

/-- @mirror config/gates.toml @ 47b70ba: the stanzas whose thresholds set `draw_hosts`.
src: config/gates.toml:5608, 5731 -/
def gatesDrawHosts : List (String × List String) :=
  [("S43f", ["node1", "jiaming-US-Desktop-Infinite-RS", "ws-rtx5080-top"]),
   ("S43h", ["node1", "jiaming-US-Desktop-Infinite-RS"])]

/-- @mirror scmd.eval.v5e_cli.DRAW_HOST. src: scmd/eval/v5e_cli.py:33 -/
def drawHostDefault : String := "node1"

/-- **What `_device` reads**: `_gate(stage=stage).get("draw_hosts") or (DRAW_HOST,)`. `none` when `_gate` itself
refuses — the stanza is absent or empty (`SystemExit`, exit 1: "a v5e pass reads its stage's signed stanza and will
not run without one"); otherwise the stanza's `draw_hosts`, or `[node1]` when it sets none (or an empty list).
`_gate` reads the default `config/gates.toml` (`v5e-draw` has no `--gates`).
src: scmd/eval/v5e_cli.py:57-67, 193-202; scmd/report/queries.py:587-602 -/
def stageDrawHosts (stage : String) : Option (List String) :=
  if stage ∈ gatesThresholdStages then
    some (match gatesDrawHosts.find? (·.1 == stage) with
      | some (_, hs) => if hs.isEmpty then [drawHostDefault] else hs
      | none => [drawHostDefault])
  else none

theorem stageDrawHosts_S43f :
    stageDrawHosts "S43f" = some ["node1", "jiaming-US-Desktop-Infinite-RS", "ws-rtx5080-top"] := by decide

/-- `--stage S50` refuses every draw at `47b70ba`, on any device: `config/gates.toml` has no `[S50.thresholds]`. -/
theorem stageDrawHosts_S50 : stageDrawHosts "S50" = none := by decide

/-- `--device` names a CUDA device (`dev.startswith("cuda")`), compared on UTF-8 bytes (an ASCII prefix, so the
same test on code points) so that `decide` evaluates it. -/
def isCudaDevice (d : String) : Bool := d.toByteArray.data.toList.take 4 == "cuda".toByteArray.data.toList

example : isCudaDevice "cuda" = true ∧ isCudaDevice "cuda:1" = true ∧ isCudaDevice "cpu" = false := by decide

/-! ### The draw CLI's refusals, in the order `cmd_v5e_draw` raises them -/

/-- The flat-only knobs a `DrawCfg` sets off their defaults (`_FLAT_KNOBS` restricted to what `DrawCfg` carries).
src: scmd/eval/v5e_cli.py:315-318 -/
def DrawCfg.flatKnobs (c : DrawCfg) : List String :=
  (if c.syntaxL1 then ["syntax"] else []) ++ (if c.maxTake ≠ 0 then ["max_take_per_step"] else []) ++
  (if c.eligibleDomain then ["schedule_domain"] else []) ++ (if c.earlyExit then ["early_exit"] else [])

/-- The tree guards' view of a draw (`Scmd.Tree.Launch.TreeDrawArgs`): the sampler, the tree flags, the flat knobs,
`--gold`, `--gold-corrupt`, `--ablation`, and the `--config`'s arm (causal = `run.arm = "ar"`, tree, DV). -/
def DrawLaunch.treeArgs (l : DrawLaunch) : Scmd.Tree.Launch.TreeDrawArgs :=
  { sampler := l.cfg.sampler.name, treeSidecar := l.treeSidecar, treePolicy := l.treePolicy,
    treeMaxSteps := l.treeMaxSteps, treeLn := l.treeLn, flatKnobs := l.cfg.flatKnobs, gold := l.gold,
    goldCorrupt := l.goldCorrupt, ablation := l.ablation, causal := l.configArm == "ar", tree := l.configTree, dv := l.configDv }

/-- `check_sampler_args` (`v5e_cli.py:359-397`), on EVERY job, controls included: under `--sampler ar` every
`ConfidenceSampler` knob off (`--syntax`, `--max-take-per-step`, `--schedule-domain`, `--early-exit`; the others are
not fields here and so are off) and `--steps` at its default 32; under `--sampler dv` the same knobs off except
`--syntax`; a tree flag on any of those flat jobs refused; a `--sampler tree` job without `--tree-sidecar`, with
`--gold`/`--gold-corrupt`, or with any flat knob refused (`Scmd.Tree.Launch.TreeDrawArgs.samplerArgsOk`). -/
def DrawLaunch.knobsOk (l : DrawLaunch) : Bool :=
  match l.cfg.sampler with
  | .ar => l.treeArgs.treeFlags.isEmpty && !l.cfg.syntaxL1 && l.cfg.maxTake == 0 && !l.cfg.earlyExit &&
      !l.cfg.eligibleDomain && l.cfg.steps == drawStepsDefault
  | .dv => l.treeArgs.treeFlags.isEmpty && l.cfg.maxTake == 0 && !l.cfg.earlyExit && !l.cfg.eligibleDomain
  | .confidence => l.treeArgs.treeFlags.isEmpty
  | .tree => l.treeArgs.samplerArgsOk

/-- `SamplerConfig.__post_init__`, constructed up front ONLY for a confidence job that is not a control
(`v5e_cli.py:522-526`: `if not (is_tree or is_ar or is_dv or args.gold or args.gold_corrupt)`): `steps ≥ 1`, and an
early exit at `T > 0` needs `max_take_per_step == 1` (`pad_draw_policy` is the default `commit`).
src: scmd/model/sample.py:376-413 -/
def DrawLaunch.samplerCfgOk (l : DrawLaunch) : Bool :=
  l.cfg.sampler != .confidence || l.control ||
  (decide (0 < l.cfg.steps) && (!l.cfg.earlyExit || l.cfg.temperatureMilli == 0 || l.cfg.maxTake == 1))

/-- `--ablation`: refused with `--gold`/`--gold-corrupt` or on a tree job (`v5e_cli.py:527-532`) and on an A6 config (`_source`,
`v5e_cli.py:96-99`). (An unknown string never reaches here: argparse, `DrawLaunch.refusalExit`.) -/
def DrawLaunch.ablationOk (l : DrawLaunch) : Bool :=
  l.ablation == "" || (!l.control && !l.configDv && l.cfg.sampler != .tree)

/-- **`_device`** (`v5e_cli.py:193-202`, called at `:533`, after the ablation check and before `_source`): the
`--stage` stanza is read (`_gate` refuses an absent one: `stageDrawHosts = none`), and a `--device cuda*` draw on a
host outside its `draw_hosts` is refused (`SystemExit`, exit 1). A CPU draw runs on any host. -/
def DrawLaunch.hostOk (l : DrawLaunch) : Bool :=
  match stageDrawHosts l.stage with
  | none => false
  | some hs => !isCudaDevice l.device || hs.contains l.host

/-- `DvSource.from_host`'s refusals on an A6 config (`dv_source.py:351-389`): the declared view id is the view's
(`check_view_id`: 64 hex, equal), and `dv_contract` holds. A flat config's source is not modelled. -/
def DrawLaunch.dvSourceOk (l : DrawLaunch) : Bool :=
  match l.dvView with
  | none => false
  | some v => Scmd.View.isHex64 l.configViewId && l.configViewId == v.viewId &&
      (dvContract v l.dvEnv l.configModelTier l.configTokenizerKey).isEmpty

/-- The source: `DvSource.from_host` on an A6 config. -/
def DrawLaunch.sourceOk (l : DrawLaunch) : Bool := !l.configDv || l.dvSourceOk

/-- `src_dv != is_dv and not (src_dv and control)` is refused (`v5e_cli.py:543-546`): an A6 config is drawn with
`--sampler dv` (or is a control), and `--sampler dv` needs an A6 config. -/
def DrawLaunch.dvMatchOk (l : DrawLaunch) : Bool :=
  (l.configDv == (l.cfg.sampler == .dv)) || (l.configDv && l.control)

/-- `check_sampler_arm` against the `--config` (`v5e_cli.py:401-438`), for a non-control job only (the controls
return before it, `v5e_cli.py:566-610`), whole (`Scmd.Tree.Launch.TreeDrawArgs.armOk`): `ar` needs a causal flat
config, `confidence` and `dv` a bidirectional one (`dv` also non-tree), and `tree` a tree config whose arm is its
policy's (`TreeSampler.require_arm`: causal iff `preorder`). -/
def DrawLaunch.armOk (l : DrawLaunch) : Bool := l.control || l.treeArgs.armOk

/-- `DvSamplerConfig.__post_init__` (`dv_sample.py:63-67`), built for a non-control A6 job: `steps ≥ 1`. -/
def DrawLaunch.dvStepsOk (l : DrawLaunch) : Bool := l.control || l.cfg.sampler != .dv || decide (0 < l.cfg.steps)

/-- The `choices` argparse checks before `cmd_v5e_draw` runs: `--ablation ∈ ("", "deps_removed")`
(`v5e_cli.py:1368`) and `--tree-policy ∈ POLICIES` (`v5e_cli.py:1386`). A violation exits 2. -/
def DrawLaunch.argparseOk (l : DrawLaunch) : Bool :=
  (Ablation.ofString l.ablation).isSome && decide (l.treePolicy ∈ Scmd.Tree.Sampler.policies)

/-- **The draw CLI's refusals before a draw is written**: `check_sampler_args`; `SamplerConfig` for a confidence
non-control job; the ablation; the A6 source; the targets (`--population`, `_keys`); the A6 config/sampler match; the
config's arm and the run id (`--run`, `load_eval_model`) for a non-control job; `DvSamplerConfig`. A control job (`control`) returns before the
checkpoint load, `check_sampler_arm` and `DvSamplerConfig` (`v5e_cli.py:567-610`), so neither the arm, the run id nor
the DV steps rule binds it; `_device`, the population and `check_sampler_args` still do. Every one is a
`SystemExit(msg)` or an uncaught exception: exit 1 (`DrawLaunch.refusalExit`). `--n 0` is NOT refused (the loop
writes nothing and exits 0), on a tree job as on a flat one. The draw-host refusal (`hostOk`, `_device`) is in. Not
modelled (the domain presumes them, or a tree draw is outside it): the tree job's `TreeShard` load guard,
`check_checkpoint_view`, and `check_sampler_arm`'s second call on the LOADED model.
src: scmd/eval/v5e_cli.py:96-110, 146-170, 193-202, 351-470, 511-710; scmd/model/sample.py:376-413;
scmd/model/dv_sample.py:63-67 -/
def DrawLaunch.admits (l : DrawLaunch) : Bool :=
  l.argparseOk && l.knobsOk && l.samplerCfgOk && l.ablationOk && l.hostOk && l.sourceOk &&
  l.population != "" && l.dvMatchOk && l.armOk && (l.control || l.run != "") && l.dvStepsOk

/-- **A refused draw's exit code**: 2 when argparse refuses (`--ablation` or `--tree-policy` outside its `choices`),
1 otherwise — `scmd.eval.cli.main` catches nothing (`cli.py:1724-1726`), so a `SystemExit(msg)` exits 1 and an
uncaught `SampleError`/`DrawError`/`DvSourceError`/`ValueError` exits 1. -/
def DrawLaunch.refusalExit (l : DrawLaunch) : Nat := if l.argparseOk then 1 else 2

/-- The ablation the launch draws under (`.none` when argparse would refuse it; such a launch is not admitted). -/
def DrawLaunch.ablationOf (l : DrawLaunch) : Ablation := (Ablation.ofString l.ablation).getD .none

/-- Early exit at `T > 0` with more than one take per step is refused (`SampleError`) — on a confidence job that is
not a control. -/
theorem draw_refused_earlyExit (l : DrawLaunch) (hs : l.cfg.sampler = .confidence) (hg : l.control = false)
    (he : l.cfg.earlyExit = true) (ht : l.cfg.temperatureMilli ≠ 0) (hm : l.cfg.maxTake ≠ 1) : l.admits = false := by
  have h : l.samplerCfgOk = false := by simp [DrawLaunch.samplerCfgOk, hs, hg, he, ht, hm]
  simp only [DrawLaunch.admits, h, Bool.and_false, Bool.false_and]

/-- **The gold control is not bound by `SamplerConfig`'s rules** (round-2 scope fix): `--gold --steps 0` and
`--gold --early-exit --temperature 0.7` (any take cap) pass `samplerCfgOk`, as Python constructs no
`SamplerConfig` for a control. -/
theorem gold_skips_samplerCfg (l : DrawLaunch) (hg : l.gold = true) : l.samplerCfgOk = true := by
  simp [DrawLaunch.samplerCfgOk, DrawLaunch.control, hg]

/-- …and so is the negative control (`--gold-corrupt K`, `K > 0`). -/
theorem corrupt_skips_samplerCfg (l : DrawLaunch) (hk : l.goldCorrupt ≠ 0) : l.samplerCfgOk = true := by
  simp [DrawLaunch.samplerCfgOk, DrawLaunch.control, hk]

/-- `--ablation` is refused on a control job (`v5e_cli.py:528-532`: its gold would cite deleted slots). -/
theorem control_ablation_refused (l : DrawLaunch) (hc : l.control = true) (ha : l.ablation ≠ "") :
    l.admits = false := by
  have h : l.ablationOk = false := by simp [DrawLaunch.ablationOk, hc, ha]
  simp only [DrawLaunch.admits, h, Bool.and_false, Bool.false_and]

/-- **A tree job is never a control**: an admitted `--sampler tree` draw has `--gold` off and `--gold-corrupt 0`
(`check_sampler_args`, `v5e_cli.py:402-404`: a tree job's positive control is the tree gold control). -/
theorem tree_draw_not_control (l : DrawLaunch) (hs : l.cfg.sampler = .tree) (ha : l.admits = true) :
    l.control = false := by
  have hk : l.knobsOk = true := by
    simp only [DrawLaunch.admits, Bool.and_eq_true] at ha
    exact ha.1.1.1.1.1.1.1.1.1.2
  simp only [DrawLaunch.knobsOk, hs, Scmd.Tree.Launch.TreeDrawArgs.samplerArgsOk, DrawLaunch.treeArgs,
    SamplerClass.name, bne_self_eq_false, Bool.false_eq_true, ↓reduceIte, Bool.and_eq_true, Bool.not_eq_true',
    beq_iff_eq] at hk
  simp [DrawLaunch.control, hk.1.1.1.2, hk.1.1.2]

/-- An ablation argparse does not know exits 2. -/
theorem draw_refused_unknown_ablation (l : DrawLaunch) (h : Ablation.ofString l.ablation = Option.none) :
    l.admits = false ∧ l.refusalExit = 2 := by
  constructor
  · simp [DrawLaunch.admits, DrawLaunch.argparseOk, h]
  · simp [DrawLaunch.refusalExit, DrawLaunch.argparseOk, h]

/-- A `--tree-policy` argparse does not know exits 2, on any job (argparse checks it whatever the sampler). -/
theorem draw_refused_unknown_policy (l : DrawLaunch) (h : l.treePolicy ∉ Scmd.Tree.Sampler.policies) :
    l.admits = false ∧ l.refusalExit = 2 := by
  constructor
  · simp [DrawLaunch.admits, DrawLaunch.argparseOk, h]
  · simp [DrawLaunch.refusalExit, DrawLaunch.argparseOk, h]

/-- **The draw-host refusal** (`_device`, round 3): a `--device cuda*` draw on a host outside the `--stage` stanza's
`draw_hosts` is refused, exit 1 — e.g. any CUDA draw on the third box (hostname `ladmin-System-Product-Name`) under the
default stage `S43f`. -/
theorem draw_refused_off_draw_hosts (l : DrawLaunch) (hs : List String) (hh : stageDrawHosts l.stage = some hs)
    (hc : isCudaDevice l.device = true) (hn : hs.contains l.host = false) : l.admits = false := by
  have h : l.hostOk = false := by simp only [DrawLaunch.hostOk, hh, hc, hn, Bool.not_true, Bool.false_or]
  simp only [DrawLaunch.admits, h, Bool.and_false, Bool.false_and]

/-- On the third box (`socket.gethostname()` = `ladmin-System-Product-Name`, `config/fleet.toml:242-248`; both its
cards) a CUDA draw under `S43f` is refused. -/
theorem draw_refused_on_third (l : DrawLaunch) (hst : l.stage = "S43f") (hd : l.device = "cuda")
    (hh : l.host = "ladmin-System-Product-Name") : l.admits = false ∧ l.refusalExit ≠ 0 := by
  refine ⟨draw_refused_off_draw_hosts l _ (by rw [hst]; exact stageDrawHosts_S43f) (by rw [hd]; decide)
    (by rw [hh]; decide), ?_⟩
  unfold DrawLaunch.refusalExit; split <;> simp

/-- **`--stage S50` is refused at `47b70ba`** — `_gate` finds no `[S50.thresholds]` in `config/gates.toml` — on any
device and host. -/
theorem draw_refused_stage_S50 (l : DrawLaunch) (hst : l.stage = "S50") : l.admits = false := by
  have h : l.hostOk = false := by simp [DrawLaunch.hostOk, hst, stageDrawHosts_S50]
  simp only [DrawLaunch.admits, h, Bool.and_false, Bool.false_and]

/-- A CPU draw is not bound by `draw_hosts` (only the stanza's presence). -/
theorem draw_hostOk_cpu (l : DrawLaunch) (hd : isCudaDevice l.device = false) (hs : (stageDrawHosts l.stage).isSome) :
    l.hostOk = true := by
  unfold DrawLaunch.hostOk
  cases h : stageDrawHosts l.stage with
  | none => rw [h] at hs; cases hs
  | some _ => simp [hd]

/-- A draw refusal exits 1 or 2. -/
theorem draw_refusalExit_cases (l : DrawLaunch) : l.refusalExit = 1 ∨ l.refusalExit = 2 := by
  unfold DrawLaunch.refusalExit; split <;> simp

/-! ### The pinned A5 and A6 draws -/

/-- `--sampler ar` at the CLI's defaults but the temperature: no `ConfidenceSampler` knob, `--steps 32` (the draw
records `steps = 0`; `ArSampler` takes one decoder pass per position). src: scmd/eval/v5e_cli.py:310-321, 384-393 -/
def DrawCfg.ar (temperatureMilli : Nat) : DrawCfg :=
  { steps := drawStepsDefault, temperatureMilli, syntaxL1 := false, maxTake := 0, earlyExit := false,
    eligibleDomain := false, sampler := .ar }

/-- A5's draw (`configs/ar40m-v6.toml`, `run.arm = "ar"`) at the S50 draft's draw budget, at temperature `T/1000`. -/
def arDraw (temperatureMilli : Nat) : DrawLaunch where
  config := "configs/ar40m-v6.toml"
  run := "<run_id>"
  step := 0
  release := "<release>"
  out := "<out>"
  n := 160
  batch := 32
  drawSeed := 1
  loadSeed := 20261004
  loadEpoch := 0
  cfg := DrawCfg.ar temperatureMilli
  gold := false
  configArm := "ar"

/-- **A5's draw passes every draw guard** at any temperature. -/
theorem arDraw_admitted (t : Nat) : (arDraw t).admits = true := by
  have e : (arDraw t).admits = (arDraw 0).admits := rfl
  rw [e]; decide

/-- A6's draw (`configs/pilot40m-v6-dv.toml`, `--sampler dv` at the CLI's 32 steps and `T = 0.7`), whose config
pins the placeholder view id. -/
def dvDraw : DrawLaunch where
  config := "configs/pilot40m-v6-dv.toml"
  run := "<run_id>"
  step := 0
  release := "<release>"
  out := "<out>"
  n := 160
  batch := 32
  drawSeed := 1
  loadSeed := 20261004
  loadEpoch := 0
  cfg := { steps := drawStepsDefault, temperatureMilli := 700, syntaxL1 := false, maxTake := 0, earlyExit := false,
           eligibleDomain := false, sampler := .dv }
  gold := false
  configDv := true
  configViewId := dvPlaceholderViewId

/-- **Every A6 draw is refused today, with exit 1**: `DvSource.from_host`'s `check_view_id` refuses the placeholder
whatever view is on disk (an uncaught `DvSourceError`). -/
theorem dvDraw_refused (v : Option DvView) :
    ({ dvDraw with dvView := v } : DrawLaunch).admits = false ∧ ({ dvDraw with dvView := v } : DrawLaunch).refusalExit = 1 := by
  have hx : Scmd.View.isHex64 dvPlaceholderViewId = false := by decide
  constructor
  · have h : ({ dvDraw with dvView := v } : DrawLaunch).sourceOk = false := by
      cases v with
      | none => rfl
      | some w => simp [DrawLaunch.sourceOk, DrawLaunch.dvSourceOk, dvDraw, hx]
    simp only [DrawLaunch.admits, h, Bool.and_false, Bool.false_and]
  · have h : ({ dvDraw with dvView := v } : DrawLaunch).argparseOk = dvDraw.argparseOk := rfl
    have h2 : dvDraw.argparseOk = true := by decide
    simp only [DrawLaunch.refusalExit, h, h2, ↓reduceIte]

end ScmdReal.Gpu
