import ScmdReal.Arch
import ScmdReal.Objective
import ScmdReal.Optim
import ScmdReal.Sampler
import ScmdReal.Gpu.Launch
import ScmdReal.Dv
import Scmd.Assembly
import Scmd.View
import Core.Core

/-!
# Gpu — the PyTorch core as a `Core.External`, its model in exact real arithmetic

The GPU actuator of the gen-1 pipeline, in LeanPrince2's shape (`lean/LeanPrince2/doc/doc.md`):

* **Surface** (`surface ι`). The INPUT is what the actuator sends (principle 2): a training launch
  (`Input.train`: `python -m scmd.train.run …` as a resolved `Launch`, plus — under `--branch-from` — the trunk
  checkpoint FILE it names) or a draw launch (`Input.draw`: `python -m scmd.eval.cli v5e-draw …` as a
  `DrawLaunch`, plus the checkpoint file it loads and the population fixture's target names). The OBS is what
  comes back (`Obs`): a refusal's exit code; or, for a training launch, its exit code, the store rows it appended
  (`StepRow`, `EvalRow`, the skipped steps), and every checkpoint it wrote (`Checkpoint`: the meta's step,
  epoch, LR, data position, RNG snapshot and `ema_n_updates`, and the `.pt` tensors decoded to ℝ); for a draw,
  its `draws.jsonl` records. `Gpu/Observable.lean` is the parser from those bytes.
* **External**: torch's state is ABSTRACT — the parameter `E` of every theorem.
* **Actuator** (`actuator`): channel `exec`; `admits` is `Launch.admits` / `DrawLaunch.admits`
  (`Gpu/Launch.lean`), the refusals the Python makes before its first optimiser step or draw.
* **Model** (`model S ε`). `MState` is `ScmdReal.Optim.OptState ι`: the optimiser state of the run the card is
  training, i.e. the content of its newest checkpoint (θ, AdamW's `m v`, the step, the EMA shadow). A launch is
  composed from the step-level ℝ semantics: `Setup.stepRow`/`Setup.stepState`/`Setup.tryStep` (one optimiser
  step over a seed-derived attempt, `ScmdReal.Objective` + `ScmdReal.Optim`), `Setup.evalRows` (the in-loop held-out
  estimator under EMA, at DEFAULT weights), checkpoint cadence, and `Setup.drawRecords` (on the checkpoint's EMA
  weights: the `ConfidenceSampler` for the diffusion arms and A5's `ArSampler` left to right, `ScmdReal.Sampler`; under
  `--ablation deps_removed` on the ablated batch and its decoder). A6 (DV) is modelled over ℝ like the flat arms
  (`ScmdReal.Dv`: `DvModule`'s forward with the bind layer, `DvObjective`, `DvSampler`, `decode_proof_dv`'s column
  reading), through `DvInterface`, whose fields are only what the flat arms also take as parameters (the producer's
  seed-derived micro-batches, the held-out design, the eval load, the decoder's numbering and names), composed by
  the same loop.
  A REFUSED launch is predicted too: its exit code (`Launch.refusalExit`, `DrawLaunch.refusalExit`).
* **The External's own randomness is not an input.** The data order and assembly, the masks and times, the frozen
  held-out design, the draw generator's uniforms and tie orders, and the RNG snapshots a checkpoint records are
  seed-derived streams: explicit model parameters (`Streams`, a field of `Setup`), like `Scmd.Assembly.Rng`.
* **Link** (`GpuLink`): `Core.Link`, a `def … : Prop`, never an axiom. `gpu_link_sound` is `Core.link_sound`
  instantiated; `gpu_link_sound_exact` is its ε = 0 corollary (real trace = model trace).

**The maintainer's simplification (ruling R-LP-1, `RULINGS.md`), and the two links.** Floating-point error is
neglected: `model0 = model S 0`, KEPT. At ε = 0 the link claims fp32/bf16 torch computes the real function exactly,
which it does not: it is an IDEALISATION. Its consequence for replay is stated, not hidden: at ε = 0 `near` is
equality on every field (`near0_iff`), so ANY in-domain observation whose real-valued fields differ from the ℝ
prediction — a replayed fp32 step loss, gradient norm or checkpoint coordinate — is classified `refuting`
(`classify_refuting_of_ne`, `refuting_of_step_loss_ne`), and the refutation is sticky (`replay_head_refuted`,
`Core.status_refuted_sticky`). Hence the TWO-LINK DESIGN:
* `GpuLinkIdeal S E R = GpuLink S 0 E R` — the ℝ model at ε = 0, a **permanent premise by ruling R-LP-2**
  (`RULINGS.md`: "Keep gpu approximation as perfect arithmetic from now"; precision control is LeanPTX/LeanML's
  objective, not this package's) of the transfer theorems (`gpu_link_sound_exact`, `observed_eq_predict`,
  `trainStep_loss_exact`). It is never replayed against fp logs, so its computed status is `untested`
  (`gpuLink_untested`) and a result resting on it is tier `open` (`gpuLink_tier_open`) — NOT because "the status
  stays open" against hardware (it would not survive one replay). It is in the premises register
  (`ScmdReal.Pipeline.premises`), not among the open claims.
* `ScmdReal.Gpu.Discrete.GpuLinkDiscrete` — the same launches' DISCRETE fields (exit codes, step counts, skipped
  steps, eval row names and counts, checkpoint steps/epochs/data positions/RNG, draw record keys, refusals), a
  computable model (`modelDiscrete`, `near` = decidable equality) whose link a real log IS replayed against by
  evaluation (`Gpu.Observable.readDiscrete`), and which the ideal link implies under a stated agreement
  (`discrete_of_ideal`).
`GpuLink.mono` makes a link at a small ε usable at any larger one; by R-LP-2 no ε > 0 is pursued here (fp bounds
are LeanPTX/LeanML's work).

**Idealisations of the model, stated.** (i) `OptState` carries no data position, so a launch's first attempt is
aligned with its step (`Setup.runLaunch`): exact for a run that never skipped a step before its newest checkpoint;
within a launch skips are followed exactly. (ii) `--resume` continues the model state, which is the run's newest
checkpoint only because a launch's final checkpoint is unconditional (`run.py:3489-3491`); a run killed between
checkpoints resumes from an older one, which the relation `R` must account for. (iii) A curriculum whose phases
advance on the held-out trigger reads eval values back into the data plan, which the stream parameter does not
carry: outside the domain. (iv) A held-out population with `Σ denom ≤ 0` makes Python drop the evaluator
(`eval_failed`); the model would emit the row: not followed. (v) **No step is skipped for a non-finite value.**
Python skips an attempt (`nonfinite_step`, the streak advancing toward `TrainingDiverged`) on a non-finite
micro-batch loss, pre-clip norm, SAM loss or SAM norm (`scmd/train/loop.py:1294, 1320, 1342-1352, 1360`), as well
as on `Σ denom ≤ 0` (`empty_step`); over ℝ only the latter can occur, so `Setup.tryStep` skips on it alone. The
discrete model (`Gpu.Discrete.DSetup.tryStep`) carries the full rule, the non-finite events as the card's own
stand-in `DSetup.finite`, and `Gpu.Discrete.Agrees` fixes that stand-in to "never" — the ideal link implies only
a discrete model that predicts no non-finite skip, and a real NaN step refutes exactly that.

**Tree draws** (`--sampler tree`) are instructions of this surface (`DrawLaunch` carries the tree flags, and
`DrawLaunch.admits` is their real guards); a refused one is in the domain, predicted with its exit code, and an
admitted one is outside it — `Arm.samplerClass` has no tree arm, so `Setup.samplerFollowed` fails
(`ScmdReal.Tree.tree_draw_out_of_gpu_domain`; `ScmdReal.Tree.TreeGpuIdeal`, the lane's permanent premise, says why no
model predicts it).

**The text controls** (`v5e-draw --gold`, `v5e-draw --gold-corrupt K`, `DrawLaunch.control`) are instructions of this
surface too: the same process, `_device` and `check_sampler_args` included, but no checkpoint load and no forward —
each target's gold proof (or `K` near misses of it, every gold pointer moved to another slot) is read off the eval
assembly (`Streams.controlLoad`, `ControlIsAssemblyClaim`) and decoded as a draw is (`Setup.decode`). Their
observation is `Obs.controlled` (`ControlRecord`: no counts, an `excluded` flag), predicted by
`Setup.controlRecords`, in the domain on a flat setup (`Setup.controlFollowed`). They are what `v5e-score`'s
`controls.<slice>` validity row reads (`Scmd.Score.External.CampaignIsObservedClaim`'s control limbs).

Sources (`~/LeanDLLM-lp2`, `47b70ba`): `scmd/train/run.py:2550-2600` (`Runner.fit`), `:2729-2836` (checkpoint,
resume, branch), `:3399-3500` (`cmd_run`), `:3531-3555` (`main`: a caught refusal exits 2, an uncaught `InLoopEvalError` 1), `scmd/train/loop.py:1255-1418` (one step), `scmd/train/ckpt.py:139-345`,
`scmd/eval/inloop.py:96-320`, `scmd/eval/heldout.py:259-271, 395-418, 470-495`, `scmd/eval/v5e_draw.py:228-286,
364-419`, `scmd/eval/v5e_cli.py:96-110, 351-710`, `scmd/model/sample.py:1120-1310`, `scmd/train/dv_source.py`.
-/

noncomputable section

open Real Scmd.Geometry

namespace ScmdReal.Gpu

open Scmd.Assembly (Batch)

/-! ## 1. Batches, read as the architecture's examples -/

/-- The shape of a collated batch, when its canvases fit the frozen geometry; the empty shape otherwise (outside
the domain: `Batch.shapeOk`). src: scmd/data/view/assemble2.py:603-672, scmd/train/v5e.py:469-566 -/
def shapeOf (b : Batch) : Arch.Shape :=
  if h : b.lt ≤ lt ∧ b.ly ≤ ly ∧ b.K ≤ kMax ∧ b.lp ≤ lp then
    { Lt := b.lt, Ly := b.ly, K := b.K, Lp := b.lp, hLt := h.1, hLy := h.2.1, hK := h.2.2.1, hLp := h.2.2.2 }
  else
    { Lt := 0, Ly := 0, K := 0, Lp := 0, hLt := Nat.zero_le _, hLy := Nat.zero_le _, hK := Nat.zero_le _,
      hLp := Nat.zero_le _ }

/-- A role id as a row of the role table (`0` past the table, outside the domain). -/
def roleOf (x : Nat) : Fin nRoles := if h : x < nRoles then ⟨x, h⟩ else ⟨0, by decide⟩

/-- A slot handle: the collate's `-1` is `none`. src: scmd/data/view/assemble2.py:658 (`slot_handle`) -/
def handleOfInt (x : Int) : Option (Fin indexPool) :=
  if h : 0 ≤ x ∧ x.toNat < indexPool then some ⟨x.toNat, h.2⟩ else none

/-- Row `r` of a batch as `Scmd.encode`'s input. src: scmd/model/encoder.py:409-418 -/
def rowExample (b : Batch) (s : Arch.Shape) (r : Nat) : Arch.Example s where
  target i := (b.target.getD r []).getD i.val padId
  targetMask i := (b.targetMask.getD r []).getD i.val false
  prem j p := ((b.premise.getD r []).getD j.val []).getD p.val padId
  len j := (b.premiseLen.getD r []).getD j.val 0
  ownLen j := (b.premiseOwnLen.getD r []).getD j.val 0
  real j := (b.premiseMask.getD r []).getD j.val false
  role j := roleOf ((b.premiseRole.getD r []).getD j.val 0)
  handle j := handleOfInt ((b.slotHandle.getD r []).getD j.val (-1))

/-- A low id stays inside every joint output space. -/
theorem lt_vOut_add (K x : Nat) (h : x < vOut) : x < vOut + K := Nat.lt_of_lt_of_le h (Nat.le_add_right _ _)

/-- A proof-canvas id as a joint output id (`<pad>` past `V_out + K`, outside the domain). -/
def toOut (K x : Nat) : Fin (vOut + K) :=
  if h : x < vOut + K then ⟨x, h⟩ else ⟨padId, lt_vOut_add K padId (by decide)⟩

/-- The real proof length of row `r` (`proof_mask.sum()`). src: scmd/model/objective.py:354-373 -/
def proofLen (b : Batch) (r : Nat) : Nat := (b.proofMask.getD r []).count true

/-- The specials sit inside every joint output space. -/
theorem specials_le (K : Nat) : nSpecial ≤ vOut + K := le_trans (by decide) (Nat.le_add_right _ _)

/-- The batch's canvases fit the geometry. -/
def shapeOk (b : Batch) : Bool := decide (b.lt ≤ lt ∧ b.ly ≤ ly ∧ b.K ≤ kMax ∧ b.lp ≤ lp)

/-- Every value the collate wrote is one the model can read (`check_v5e_batch`'s value rules, as the domain): roles
inside the table, handles in `[-1, H)`, proof ids inside `[0, V_out + K)`, target and slot ids inside the input
space. src: scmd/data/view/assemble2.py:555-600 (`check_v5e_batch`) -/
def valuesOk (b : Batch) : Bool :=
  b.premiseRole.all (·.all (· < nRoles)) &&
  b.slotHandle.all (·.all (fun x => decide (-1 ≤ x ∧ x < (indexPool : Int)))) &&
  b.proof.all (·.all (· < vOut + b.K)) &&
  b.target.all (·.all (· < inDim)) &&
  b.premise.all (·.all (·.all (· < inDim)))

/-- In the domain: shape and values. -/
def batchOk (b : Batch) : Bool := shapeOk b && valuesOk b

/-! ## 2. The network as the objective's and the sampler's denoiser -/

variable {ι : Type} [Fintype ι] [DecidableEq ι]

/-- `Scmd.forward` at R9 scale `α = 1` (a trained or initialised `ptr_q` already carries it) as the objective's
generic denoiser. src: scmd/model/scmd.py:1909-1920 -/
def denoiser {t : Tier} (P : Arch.TierParams t) (causal : Bool) {s : Arch.Shape} (e : Arch.Example s) :
    Objective.Denoiser s.Ly (vOut + s.K) where
  logits y i := (Arch.forward P 1 causal e y).logits i
  support _ := Arch.support e

/-- The objective's example for row `r`. -/
def objExample {t : Tier} (P : Arch.TierParams t) (causal : Bool) (b : Batch) (r : Nat) :
    Objective.Example (shapeOf b).Ly (vOut + (shapeOf b).K) where
  hn := specials_le _
  net := denoiser P causal (rowExample b (shapeOf b) r)
  proof i := toOut (shapeOf b).K ((b.proof.getD r []).getD i.val padId)
  len := proofLen b r

/-- One micro-batch's noise: a time per row and the mask bits per row and position. Drawn by the objective's private
`torch.Generator(seed)` (`objective.py:452-560`), whose state advances step by step: a SEED-DERIVED stream
(`Streams.noise`), not an input. -/
structure MicroNoise where
  t : List ℝ
  mask : List (List Bool)

/-- A micro-batch and its noise. -/
abbrev Micro := Batch × MicroNoise

/-- Every row of a step, in micro-batch order: `(batch, noise, row)`. -/
def rowsOf (mbs : List Micro) : List (Batch × MicroNoise × Nat) :=
  mbs.flatMap (fun m => (List.range m.1.target.length).map (fun r => (m.1, m.2, r)))

/-- Row `r` scored by the masked-diffusion objective. src: scmd/model/objective.py:576-638 -/
def mdlmRow {t : Tier} (P : Arch.TierParams t) (b : Batch) (nz : MicroNoise) (r : Nat) : Objective.Scored :=
  { L := (shapeOf b).Ly, n := vOut + (shapeOf b).K, ex := objExample P false b r,
    draw := { t := nz.t.getD r 0, m := fun i => (nz.mask.getD r []).getD i.val false } }

/-- The step's diffusion rows. -/
def mdlmScored {t : Tier} (P : Arch.TierParams t) (mbs : List Micro) : Fin (rowsOf mbs).length → Objective.Scored :=
  fun j => let x := (rowsOf mbs)[j]; mdlmRow P x.1 x.2.1 x.2.2

/-- The step's A5 rows (causal decoder, no noise). src: scmd/model/objective.py:688-805 -/
def arScored {t : Tier} (P : Arch.TierParams t) (mbs : List Micro) :
    Fin (rowsOf mbs).length → Objective.ArScoredRow :=
  fun j => let x := (rowsOf mbs)[j]; ⟨_, _, objExample P true x.1 x.2.2⟩

/-- The arm's objective: the diffusion arms (A0/A1/A1b/A2/A8, an `ObjConfig`), A5's autoregressive scoring, or A6's
DV objective (`DvObjective`: `p_tac`, `eos_terminator`, `pad_weight` over A6's joint columns,
`run.py:3294-3312`), computed by `ScmdReal.Dv.stepNum`/`stepDen` (`DvInterface.num`/`den`). -/
inductive Arm
  | mdlm (cfg : Objective.ObjConfig)
  | ar (sc : Objective.ArScoring)
  | dv (cfg : Objective.ObjConfig)

/-- Whether the decoder is causal: A5 only. src: scmd/model/layers.py:437-494 -/
def Arm.causal : Arm → Bool
  | .mdlm _ => false
  | .ar _ => true
  | .dv _ => false

/-- Is this A6's arm? -/
def Arm.isDv : Arm → Bool
  | .dv _ => true
  | _ => false

/-- The arm's objective knobs (`gen1`'s for A5, which reads none of them). A6 reads `eos_terminator` and
`pad_weight` of them (`run._dv_objective_for`). -/
def Arm.objCfg : Arm → Objective.ObjConfig
  | .mdlm cfg => cfg
  | .ar _ => Objective.gen1
  | .dv cfg => cfg

/-- **The held-out estimator's arm**: DEFAULT weights (`pad_weight 1`, `base`, `inv_t`, no block cut, no auxiliary)
with the arm's TARGET — never the arm's training weights. The AR arm keeps its scoring.
src: scmd/eval/inloop.py:127-145 (`InLoopEval.build`) -/
def Arm.heldout : Arm → Arm
  | .mdlm cfg => .mdlm (Objective.heldoutCfg cfg)
  | .ar sc => .ar sc
  | .dv cfg => .dv (Objective.heldoutCfg cfg)

/-- Gen-1's held-out arm reads unit weights and the `<eos>` target, not `pad_weight 0.1`. -/
theorem heldout_gen1 : (Arm.mdlm Objective.gen1).heldout =
    .mdlm { padW := 1, padNorm := .base, eosTerminator := true } := by
  simp only [Arm.heldout, Objective.heldoutCfg_gen1]

/-- `Σ loss_sum` of a flat step. A DV step is not computed here: its objective is `DvInterface.num`
(`ScmdReal.Dv.stepNum`) over A6's own micro-batches, which the model reads through `Setup.numAt`/`Setup.denAt` (the
`.dv` case below is never reached by a prediction). src: scmd/train/loop.py:1280-1296 -/
def lossNum {t : Tier} (a : Arm) (P : Arch.TierParams t) (mbs : List Micro) : ℝ :=
  match a with
  | .mdlm cfg => Objective.stepNum cfg (mdlmScored P mbs)
  | .ar sc => ∑ j, Objective.arNum sc (arScored P mbs j).ex
  | .dv _ => 0

/-- `Σ denom` of a step. src: scmd/train/loop.py:1299-1313 -/
def lossDen {t : Tier} (a : Arm) (P : Arch.TierParams t) (mbs : List Micro) : ℝ :=
  match a with
  | .mdlm cfg => Objective.stepDen cfg (mdlmScored P mbs)
  | .ar sc => ∑ j, Objective.arDen sc (arScored P mbs j).ex
  | .dv _ => 0

/-! ## 3. The External's own randomness: seed-derived streams -/

/-- The frozen held-out design an in-loop eval is built once from (`heldout_design` at epoch 0 and the run seed;
`InLoopEval.build` assembles the chunks and draws every corruption ONCE). `chunks` are the membership-uniform
micro-batches with their test-side splits; `masks c j` the mask bits of chunk `c` at t-draw `j`; `nRows p` the
population's row count (`""` = the union). src: scmd/eval/inloop.py:96-185, scmd/eval/heldout.py:395-418 -/
structure EvalDesign where
  chunks : List (Batch × List String)
  masks : Nat → Nat → List (List Bool)
  nRows : String → Nat

/-- One draw's randomness: per draw index `j` (the row within its target), step and position, the multinomial's
uniform and the place of the position in the unstable argsort's tie order. The target's generator
`blake2b(draw_seed ‖ key)` is shared across its batches (`v5e_draw.py:130-132, 253-264`), hence the index by the
batch size. -/
structure DrawNoise where
  u : Nat → Nat → Nat → ℝ
  tie : Nat → Nat → Nat → Nat

/-- **The External's internal randomness as explicit model parameters.** Each is a function of seeds and of the
position in the run, not of how the run was launched (bitwise resume, `[S11]`, `ckpt.py:1-40`).

* `rows pop seed a`: the view rows of attempt `a`'s micro-batches (`IndexStream`/`PhasedIndexStream` over the
  population's universe, `loop.py`); `batches pop seed a` their collated assemblies (`V5eSource`, `Assembly.load`).
* `noise seed a j`: micro-batch `j` of attempt `a`'s times and mask bits.
* `position pop seed a`, `rng seed a`: the data position and the RNG snapshot (canonical JSON) a checkpoint taken
  after `a` attempts records.
* `evalDesign seed spec splits`: the frozen held-out design.
* `drawExample ls le row`: the one-row batch `v5e-draw` assembles a target at `(load_seed, load_epoch)`;
  `drawExampleDepsRemoved ls le row`: the same target's one-row batch under `--ablation deps_removed` (every gold
  slot replaced by a matched distractor, the proof withheld: `DrawDepsRemovedClaim`);
  `drawNoise ds key batch`; `rowOf key`: the view row of a population name, `none` exactly when `rows_for` refuses
  it (not a row of the view, or train-side in every split: a refusal the draw DOMAIN excludes).
* `controlLoad ls le row`: what the text controls read of the target's eval assembly at `(load_seed, load_epoch)` —
  its gold proof ids (`a.proof`, uncut) and its slot count (`len(a.slot_consts)`); `none` when the load raises
  (`ControlIsAssemblyClaim`). `corruptPick ds row v i`: the choice `--gold-corrupt`'s variant `v` makes at the gold
  pointer at position `i` — an index into the OTHER slots, read modulo their number (`random.Random(target_seed(ds,
  f"corrupt:{row}:{v}")).choice`, `v5e_draw.py:586-592`). -/
structure Streams where
  rows : Population → Nat → Nat → List (List Nat)
  batches : Population → Nat → Nat → List Batch
  noise : Nat → Nat → Nat → MicroNoise
  position : Population → Nat → Nat → DataPos
  rng : Nat → Nat → String
  evalDesign : Nat → EvalSpec → List String → EvalDesign
  drawExample : Nat → Nat → Nat → Batch
  drawNoise : Nat → String → Nat → DrawNoise
  rowOf : String → Option Nat
  drawExampleDepsRemoved : Nat → Nat → Nat → Batch
  controlLoad : Nat → Nat → Nat → Option (List Nat × Nat)
  corruptPick : Nat → Nat → Nat → Nat → Nat

/-- The one-row draw batch under an ablation. src: scmd/eval/v5e_draw.py:228-230 (`src.asm.assemble` of a source
built with `ablation=`, `v5e_cli.py:102-109`) -/
def Streams.drawExampleOf (St : Streams) : Ablation → Nat → Nat → Nat → Batch
  | .none => St.drawExample
  | .depsRemoved => St.drawExampleDepsRemoved

/-- The view's rows as the population reads them: the row count, each row's side in each split (`splits.json`'s
`assignment_by_id` through the row's const id) and its family (`module_root_v1` of its module).
src: scmd/train/v5e.py:698-724, scmd/train/curriculum.py:431-531 -/
structure ViewRows where
  n : Nat
  trainSide : Nat → String → Bool
  family : Nat → Option String

/-- `train_universe`: the rows TRAIN-side in every named split. src: scmd/train/v5e.py:698-716 -/
def ViewRows.trainUniverse (V : ViewRows) (split : List String) : List Nat :=
  (List.range V.n).filter (fun r => split.all (V.trainSide r))

/-- The rows of the universe whose family is in `fams` (`family_rows`, `phase_rows`). -/
def ViewRows.ofFamilies (V : ViewRows) (split fams : List String) : List Nat :=
  (V.trainUniverse split).filter (fun r => match V.family r with | some f => fams.contains f | none => false)

/-- **The training population's universe**: the train universe, restricted by `train_families` (A1), by the seeded
subsample `sub n seed` (A1b: the `n` smallest `sha256(tag ‖ seed/const)`, a parameter), or — phase `k` of a
curriculum (A8) — by the cumulative family set. src: scmd/train/run.py:2943-2986, 3115-3172 -/
def Population.universe (V : ViewRows) (sub : Nat → Nat → List Nat → List Nat) (p : Population) (phase : Nat) :
    List Nat :=
  if p.curriculum.enabled then V.ofFamilies p.split (p.curriculum.familiesOf phase)
  else if !p.trainFamilies.isEmpty then V.ofFamilies p.split p.trainFamilies
  else match p.trainSubsample with
    | some (n, seed) => sub n seed (V.trainUniverse p.split)
    | none => V.trainUniverse p.split

/-- The identity `v5e.identity` checks, as a relation between a launch and the view's rows: the declared
trainable count is the train universe's size. src: scmd/train/v5e.py:738-780 -/
def ViewRows.Identity (V : ViewRows) (l : Launch) : Prop := l.viewTrainable = (V.trainUniverse l.population.split).length

/-- **Evidenced by `ScmdReal.Evidence.DiffPopulation.PopulationLink`** (#13; transfer `members_of_link`; observed on
A0 and A1, epochs 0–1 only — see `ScmdReal.Pipeline.Evidence`): the stream draws from the population: every row of every attempt is in the launch population's
universe at its phase (`IndexStream.universe`), and every batch is the assembly of those rows
(`Scmd.Assembly.load` at the run seed and the attempt's epoch). Not a theorem: the index stream and the assembler
are parameters here. -/
def StreamDrawsPopulationClaim (St : Streams) (V : ViewRows) (sub : Nat → Nat → List Nat → List Nat)
    (phaseAt : Population → Nat → Nat → Nat) : Prop :=
  ∀ p seed a, ∀ mb ∈ St.rows p seed a, ∀ r ∈ mb, r ∈ p.universe V sub (phaseAt p seed a)

/-- **Evidenced by `Scmd.Assembly.External.AssemblyLink`** (#12; transfer
`ScmdReal.Evidence.DiffAssembly.stream_of_link`): the stream's batches are the assembler's: attempt `a`'s micro-batch `j` is `Assembly.collate` of
`Assembly.load` of its rows (`Streams.rows`) at the run seed and the attempt's epoch (`V5eSource.__call__`,
`scmd/train/v5e.py:469-566`; `IndexStream` sets the epoch, ordering rule 1). Not a theorem: the Python assembler
is the External's, and `Scmd.Assembly` its pure-Lean reading. -/
def StreamIsAssemblyClaim (St : Streams) (R : Scmd.Assembly.Rng) (D : Scmd.Assembly.Draws)
    (U : Scmd.Assembly.Universe) (A : Scmd.Assembly.Arm) (ex : Nat → Scmd.Assembly.Example)
    (epochAt : Population → Nat → Nat → Nat) : Prop :=
  ∀ p seed a,
    (St.rows p seed a).mapM (fun rows => do
        let xs ← rows.mapM (fun r => Scmd.Assembly.load R D U A (ex r) seed (epochAt p seed a) r)
        Scmd.Assembly.collate U xs) = .ok (St.batches p seed a)

/-- **Evidenced by `Scmd.Assembly.External.AssemblyLink`** (#17; transfer
`ScmdReal.Evidence.DiffAssembly.draw_of_link`): a draw's one-row batch is the assembler's load of the target's row at `(load_seed, load_epoch)`,
collated for sampling (`v5e_draw.py:230`, `_batch_on`). -/
def DrawIsAssemblyClaim (St : Streams) (R : Scmd.Assembly.Rng) (D : Scmd.Assembly.Draws)
    (U : Scmd.Assembly.Universe) (A : Scmd.Assembly.Arm) (ex : Nat → Scmd.Assembly.Example) : Prop :=
  ∀ ls le row, (do
      let x ← Scmd.Assembly.load R D U A (ex row) ls le row
      Scmd.Assembly.collate U [x] true) = .ok (St.drawExample ls le row)

/-- **Evidenced by `Scmd.Evidence.DiffDepsRemoved.DepsRemovedLink`** (#34; transfer
`ScmdReal.Evidence.DiffAssembly.depsRemoved_of_link`): `--ablation deps_removed`'s one-row batch is `assemble2`'s deps_removed load of the target's row at
`(load_seed, load_epoch)` — the gold slots replaced, one each, by a distractor of the same stratum drawn on the stream
`v5e/deps_removed`, the context cleared of the deleted gold, the slots permuted on `v5e/perm` — collated for sampling
with `allow_ablation = "deps_removed"`, which WITHHOLDS the proof (all `<pad>`, mask off). Only the last property is
stated as a formula below; `Scmd.Assembly` does not model the ablation (its `plan` is the strict training path), so
the rest is this docstring's. src: scmd/data/view/assemble2.py:337-391, 609-650 -/
def DrawDepsRemovedClaim (St : Streams) : Prop :=
  ∀ ls le row, (St.drawExampleDepsRemoved ls le row).proofMask.all (·.all (· == false))

/-- **Evidenced by `Scmd.Evidence.DiffAssembly.LoadLink`** (#19; transfer
`ScmdReal.Evidence.DiffAssembly.control_of_link`): the text controls read the target's eval ASSEMBLY (`src.asm.assemble(row, seed=load_seed,
epoch=load_epoch)`, `v5e_cli.py:579-580`, `v5e_draw.gold_text`/`corrupted_gold`, `v5e_draw.py:555-594`): its proof
ids before any collate cut and its slot count — `Scmd.Assembly.load` at the eval load, `none` exactly when the load
refuses. Not a theorem: the Python assembler is the External's. src: scmd/eval/v5e_draw.py:555-594 -/
def ControlIsAssemblyClaim (St : Streams) (R : Scmd.Assembly.Rng) (D : Scmd.Assembly.Draws)
    (U : Scmd.Assembly.Universe) (A : Scmd.Assembly.Arm) (ex : Nat → Scmd.Assembly.Example) : Prop :=
  ∀ ls le row, St.controlLoad ls le row =
    (match Scmd.Assembly.load R D U A (ex row) ls le row with
     | .ok x => some (x.proof, x.slotConsts.length)
     | .error _ => none)

/-! ### A6 (DV): the interface — its parameters, and the ℝ definitions it is read through

A6's network, objective, held-out estimator, sampler and decoder are DEFINITIONS (`ScmdReal.Dv`): `DvModule`'s
forward with the bind layer (`Dv.Arch`), `DvObjective` (`Dv.Objective`), `DvSampler` (`Dv.Sampler`) and
`decode_proof_dv`'s column reading (`Dv.Decode`). What `DvInterface` still takes as a parameter is what the flat arms
take too: the parameter layout (`unflat`, as `Setup.unflat`), the producer's seed-derived micro-batches (`batches`,
as `Streams.batches`; `DvSource` and its `scmd-dv-example/1` serialiser are the External's data path), the frozen
held-out design (`evalDesign`, as `Streams.evalDesign`), the eval load (`evalLoad`, as `Streams.drawExample`) and the
decoder's numbering and names (`render`, as `Setup.decode`). The loop composing them is the flat arms'
(`Setup.tryStep`, `Setup.runSteps`, checkpoints, records). That these parameters are the Python's is the open
E-class `DvStreamIsSourceClaim` (with `DvSourceReading`, the Python's functions). -/

/-- **A6's parameters**, the External's side only.

* `tier`, `unflat θ`: the DV tier and the flat parameter vector read as its `Dv.Params` (`named_parameters()` order).
* `batches pop seed a`: attempt `a`'s micro-batches (`DvSource` over the population's universe, each row with R14's
  coupled draw from the objective's generator; `DV_EMPTY` for a micro-batch every example of which was refused).
* `evalDesign seed spec splits`: the frozen held-out design on the DV source (`InLoopEval.build`, `is_dv`).
* `evalLoad ls le row`: the target's served example at the eval load (`DvSource.example(row, seed = load_seed,
  epoch = load_epoch)`), `none` when the producer REFUSES it (each of its `n` records is then a `dv_refused` failure).
* `render ls le row`: `decode_proof_dv`'s stages 2–3 on that example (`allocate`'s numbering, the names, the
  tokenizer's name slots), `none` = a decode error.

src: scmd/train/dv_source.py:213-411, scmd/eval/inloop.py:96-190, scmd/eval/v5e_draw.py:349-417,
scmd/data/view/decode2.py:231-357 -/
structure DvInterface (ι : Type) where
  tier : Tier
  unflat : (ι → ℝ) → Dv.TierParams tier
  batches : Population → Nat → Nat → List Dv.Micro
  evalDesign : Nat → EvalSpec → List String → Dv.EvalDesign
  evalLoad : Nat → Nat → Nat → Option Dv.Served
  render : Nat → Nat → Nat → List Dv.Occ → Option String

/-- What a draw reads of a target: its served example (the earlier abstract `DvBatch`). -/
abbrev DvInterface.DvBatch {ι : Type} (_ : DvInterface ι) : Type := Dv.Served

/-- The tier's bind layer, `n_dec // 2`. -/
def DvInterface.bindLayer {ι : Type} (I : DvInterface ι) : Nat := Dv.bindLayerOf I.tier

/-- **A6's step `Σ loss_sum`** at θ: `DvObjective` with the arm's `eos_terminator` and `pad_weight`, on a checkpoint's
parameters (`α = 1`: `ptr_q` carries R9's scale). src: scmd/model/objective.py:969-1060, scmd/train/loop.py:1280-1296 -/
def DvInterface.num {ι : Type} (I : DvInterface ι) (cfg : Objective.ObjConfig) (bs : List Dv.Micro)
    (θ : ι → ℝ) : ℝ :=
  Dv.stepNum (I.unflat θ) 1 I.bindLayer cfg.eosTerminator cfg.padW bs

/-- **A6's step `Σ denom`** (θ is not read: `Dv.stepDen` is a function of the draws). -/
def DvInterface.den {ι : Type} (_ : DvInterface ι) (_ : Objective.ObjConfig) (bs : List Dv.Micro)
    (_ : ι → ℝ) : ℝ :=
  Dv.stepDen bs

/-- The in-loop held-out value under θ (`cfg` the held-out arm's: `pad_weight 1`, the arm's `<eos>`). -/
def DvInterface.heldout {ι : Type} (I : DvInterface ι) (cfg : Objective.ObjConfig) (seed : Nat) (spec : EvalSpec)
    (splits : List String) (θ : ι → ℝ) (p : String) : ℝ :=
  Dv.evalValue (I.unflat θ) 1 I.bindLayer cfg.eosTerminator (I.evalDesign seed spec splits) p

/-- Population `p`'s row count in the design. -/
def DvInterface.heldoutN {ι : Type} (I : DvInterface ι) (seed : Nat) (spec : EvalSpec) (splits : List String)
    (p : String) : Nat :=
  (I.evalDesign seed spec splits).nRows p

/-- The served example's `DvLayout` bounds: a pointer is `entry_base ≤ x < alloc_base`. -/
def DvInterface.entryBase {ι : Type} (_ : DvInterface ι) (b : Dv.Served) : Nat := b.s.layout.entryBase
def DvInterface.allocBase {ι : Type} (_ : DvInterface ι) (b : Dv.Served) : Nat := b.s.layout.allocBase

/-- `dv_text`: the target's served example at the eval load, its canvas read by `decode_proof_dv` (stage 1 in Lean,
`render` the rest); `none` = a decode error, or a refused load. src: scmd/eval/v5e_draw.py:349-357, 404-417 -/
def DvInterface.decode {ι : Type} (I : DvInterface ι) (ls le row : Nat) (ids : List Nat) : Option String :=
  match I.evalLoad ls le row with
  | some b => Dv.decodeProof b.s.layout b.env (I.render ls le row) ids
  | none => none

/-- **What the Python DV data path computes**, as the External's own functions (the producer is NOT reimplemented in
Lean, as `V5eSource` is not for the flat arms — but its collate rule and its draw are, `DvStreamIsSourceClaim.couple`
/ `.draw`):

* `rows pop seed a`: the rows of attempt `a`'s micro-batches (the trainer's `IndexStream` over the population's
  universe, the flat arms' stream, `Streams.rows`), and `epochAt pop seed a` the epoch it reads;
* `serve seed epoch rows`: `DvSource.__call__(rows)` after `set_epoch(epoch)` — `serve` (each row's
  `scmd-dv-example/1` example, `DV_EMPTY` when every one is refused), `collate_dv` at the bucketed `DvLayout`
  shape (the proof columns, `proof_mask`, `couple_of`), and the row's draw from `DvObjective`'s generator (R14's
  `corrupt_coupled`, the time `U(t_min, t_max)`) (`scmd/train/dv_source.py:259-333`, `scmd/train/dv.py:150-176`,
  `scmd/model/objective.py:1013-1032`, `scmd/model/noise.py:417-513`);
* `heldout seed spec splits`: `InLoopEval.build` on the DV source (`scmd/eval/inloop.py:96-190`, `is_dv`);
* `served ls le row`: `DvSource.example(row, seed = ls, epoch = le)` collated with `sampling = True`; `none` when
  the producer raises `DvSourceError` (`scmd/eval/v5e_draw.py:375-399`);
* `decodeDv ls le row cols`: `decode_proof_dv(cols, example = …)`'s text at that load; `none` = a `DvDecodeError`
  or a refused load (`scmd/data/view/decode2.py:231-357`, `scmd/eval/v5e_draw.py:404-417`).

src (`~/LeanDLLM-lp2`, `47b70ba`): as listed. -/
structure DvSourceReading where
  rows : Population → Nat → Nat → List (List Nat)
  epochAt : Population → Nat → Nat → Nat
  serve : Nat → Nat → List Nat → Dv.Micro
  heldout : Nat → EvalSpec → List String → Dv.EvalDesign
  served : Nat → Nat → Nat → Option Dv.Served
  decodeDv : Nat → Nat → Nat → List Nat → Option String

/-- **open (E-class): A6's interface streams ARE the Python DV data path** — the A6 analogue of
`StreamIsAssemblyClaim` (the batches), `DrawIsAssemblyClaim` (the eval load) and `DecodeIsTokClaim` (the decoder):

* `batches`: attempt `a`'s micro-batches are `DvSource.__call__` of the stream's rows at the run seed and the
  attempt's epoch (`DvInterface.batches` is what `DvObjective` and the step read: #38, #39 are statements about
  THESE rows);
* `heldout`, `served`, `decode`: the frozen held-out design, the eval load and `decode_proof_dv` are the Python's
  (`DvInterface.decode` = `Dv.decodeProof` stage 1 in Lean with `render` the stages 2–3 — so this conjunct also
  constrains `render`);
* `couple` — `collate_dv`'s `couple_of` rule, stated as Lean: every served row's `couple` is
  `Dv.coupleOfFromProof` of its own gold proof columns (`scmd/train/dv.py:160-176`, `scmd/model/dv.py:502-507`);
* `draw` — R14: every served row's time is in `[t_min, t_max]` and its mask bits are a coupled draw
  (`Dv.Row.CoupledDraw`: one coin per merged unit, a use merged with its declaration), so D6 holds by
  construction (`Dv.Row.coupled_D6`).

Not proved: the producer is the External's data path. Checkable by dumping `DvSource`'s collated batches (and
`decode_proof_dv`'s outputs) from the Python, as `assembly/dump.tsv` does for `V5eSource` (#12/#17/#18); no such dump
exists, and A6's launch is refused today (`dvLaunch_refused`), so nothing has been observed. -/
structure DvStreamIsSourceClaim (I : DvInterface ι) (Src : DvSourceReading) : Prop where
  batches : ∀ p seed a, I.batches p seed a = (Src.rows p seed a).map (Src.serve seed (Src.epochAt p seed a))
  heldout : ∀ seed spec splits, I.evalDesign seed spec splits = Src.heldout seed spec splits
  served : ∀ ls le row, I.evalLoad ls le row = Src.served ls le row
  decode : ∀ ls le row ids, I.decode ls le row ids = Src.decodeDv ls le row ids
  couple : ∀ p seed a, ∀ m ∈ I.batches p seed a, ∀ (s : Dv.Shape) (rs : List (Dv.Row s)), m = .rows s rs →
    ∀ r ∈ rs, (List.ofFn fun q => (r.couple q).map (·.val)) =
      Dv.coupleOfFromProof s.layout (List.ofFn fun i => (r.proof i).val)
  draw : ∀ p seed a, ∀ m ∈ I.batches p seed a, ∀ (s : Dv.Shape) (rs : List (Dv.Row s)), m = .rows s rs →
    ∀ r ∈ rs, Objective.TimeOk r.t ∧ ∃ rep u, r.CoupledDraw rep u

/-- **#38 — over the STREAM's rows, `DvObjective` is the masked-diffusion objective of `ScmdReal.Objective`.**
For every attempt `a` of every population and seed, and every θ: A6's step `Σ loss_sum` and `Σ denom`
(`DvInterface.num`/`den`, i.e. `Dv.stepNum`/`Dv.stepDen`) over the attempt's micro-batches `I.batches p seed a` are
`MdlmObjective`'s `stepNum`/`stepDen` at A6's knobs (`dvCfg eos_terminator pad_weight`: `base`, `inv_t`, no block,
no auxiliary — every other knob is refused on a DV tier, `run._dv_objective_for`) over EXACTLY the stream's rows:
the scored rows are `Dv.stepScored`, i.e. each `Dv.Row` of each non-empty micro-batch of `I.batches p seed a`, in
order, read by `Dv.Row.scored` (its gold columns, `<eos>` written at the proof's end under `eos_terminator`, as the
target; its `(t, m)` as the draw; A6's forward at θ as the network) — the third conjunct pins them, so the rows are
not a free witness.

What this does and does not say. `Dv.stepNum`/`stepDen` are a TRANSCRIPTION of `DvObjective.terms`/`fold`
(`scmd/model/objective.py:1062-1079` @ `47b70ba`: the tail at `pad_weight` in the numerator, the `1/t` base
weights in the denominator, `DV_EMPTY` an empty `LossTerms`), checked by review; that `I.batches` is the Python
producer's stream is the open `DvStreamIsSourceClaim`; that the card computes this transcription is the permanent
ideal premise (`GpuLinkIdeal`, R-LP-2). Proved: `dvObjective`. -/
def DvObjectiveClaim (I : DvInterface ι) (cfg : Objective.ObjConfig) : Prop :=
  ∀ (p : Population) (seed a : Nat) (θ : ι → ℝ),
    I.num cfg (I.batches p seed a) θ = Objective.stepNum (Objective.dvCfg cfg.eosTerminator cfg.padW)
        (fun j : Fin (Dv.stepScored (I.unflat θ) 1 I.bindLayer cfg.eosTerminator (I.batches p seed a)).length =>
          (Dv.stepScored (I.unflat θ) 1 I.bindLayer cfg.eosTerminator (I.batches p seed a))[j]) ∧
      I.den cfg (I.batches p seed a) θ = Objective.stepDen (Objective.dvCfg cfg.eosTerminator cfg.padW)
        (fun j : Fin (Dv.stepScored (I.unflat θ) 1 I.bindLayer cfg.eosTerminator (I.batches p seed a)).length =>
          (Dv.stepScored (I.unflat θ) 1 I.bindLayer cfg.eosTerminator (I.batches p seed a))[j]) ∧
      Dv.stepScored (I.unflat θ) 1 I.bindLayer cfg.eosTerminator (I.batches p seed a) =
        (I.batches p seed a).flatMap (fun
          | .empty _ => []
          | .rows _ rs => rs.map (Dv.Row.scored (I.unflat θ) 1 I.bindLayer cfg.eosTerminator))

omit [Fintype ι] [DecidableEq ι] in
/-- **#38 proved** (`Dv.stepNum_eq_objective` / `Dv.stepDen_eq_objective`, which go through `dv_position_classes`
agreeing with `position_classes` on the tail, `Dv.foldWeight_eq`); the rows are the stream's by `Dv.stepScored`'s
definition. -/
theorem dvObjective (I : DvInterface ι) (cfg : Objective.ObjConfig) : DvObjectiveClaim I cfg :=
  fun _ _ _ θ => ⟨Dv.stepNum_eq_objective _ _ _ _ _ _,
    Dv.stepDen_eq_objective (I.unflat θ) 1 I.bindLayer _ cfg.padW _, rfl⟩

/-- At a configuration whose other knobs are A6's (`pad_norm = "base"`, `t_weight = "inv_t"`), the objective is the
launch's own `cfg`: `MdlmObjective`'s `num`/`den` read nothing else on a block-free row. -/
theorem num_dvCfg_of {L n : Nat} (cfg : Objective.ObjConfig) (hb : cfg.padNorm = .base) (ht : cfg.tWeight = .invT)
    (e : Objective.Example L n) (d : Objective.Draw L) (hd : d.blk = none) :
    Objective.num cfg e d = Objective.num (Objective.dvCfg cfg.eosTerminator cfg.padW) e d ∧
      Objective.den cfg e d = Objective.den (Objective.dvCfg cfg.eosTerminator cfg.padW) e d := by
  have hbw : ∀ i, Objective.baseWeight cfg d i = Objective.baseWeight (Objective.dvCfg cfg.eosTerminator cfg.padW) d i := by
    intro i; simp [Objective.baseWeight, hd, ht, Objective.dvCfg]
  have htg : Objective.target cfg e = Objective.target (Objective.dvCfg cfg.eosTerminator cfg.padW) e := rfl
  refine ⟨?_, ?_⟩
  · unfold Objective.num Objective.cls Objective.ce
    simp only [hbw, htg]
    rfl
  · unfold Objective.den Objective.cls
    simp only [hbw, htg, hb]
    rfl

/-- **`Σ denom` of a DV step reads the batches' corruption, never the network** (#39): the skip rule is
θ-independent. Proved: `dvDenIndep`. -/
def DvDenIndepClaim (I : DvInterface ι) : Prop := ∀ cfg bs θ θ', I.den cfg bs θ = I.den cfg bs θ'

omit [Fintype ι] [DecidableEq ι] in
/-- **#39 proved — and why a definitional proof is honest here.** `DvInterface.den` is `Dv.stepDen`, which is a
FAITHFUL MIRROR of `DvObjective`'s denominator at `47b70ba`: `fold` passes `denom_weights = s.base_weights`
(`scmd/model/objective.py:1062-1072`; at `pad_weight = 1` the weights themselves, `:1065-1067`) and
`_terms_from_positions` returns `denom = float(dw.sum())` (`:224, 238`), where the base weights are
`schedule.weight(t_pos)` over the MASKED positions only (`score_positions`, `:1051-1053`; `weight = −α′/(1−α)`,
`scmd/model/noise.py:163-170`, = `Objective.weight`) — i.e. `Dv.Row.den = Σ_i [m i] · weight t`; a `DV_EMPTY`
micro-batch is an empty `LossTerms` with `denom` 0 (`objective.py:1074-1077`, `Dv.Micro.den (.empty _) = 0`); the
step sums the micro-batches' `denom` (`Accumulator.add`, `scmd/train/loop.py:1291, 1297`) and skips at
`Σ ≤ 0` (`:1301-1305`). None of those terms reads the network, so neither does the mirror, and the claim holds by `rfl`. The
transcription's fidelity is the citation above, checked by review; that the card computes it is `GpuLinkIdeal`. The
same through the generic objective (no definitional shortcut): `dvDenIndep_objective`. -/
theorem dvDenIndep (I : DvInterface ι) : DvDenIndepClaim I := fun _ _ _ _ => rfl

omit [Fintype ι] [DecidableEq ι] in
/-- The same through the generic objective: the denominator of A6's rows at θ is the one at θ'. -/
theorem dvDenIndep_objective (I : DvInterface ι) (cfg : Objective.ObjConfig) (bs : List Dv.Micro)
    (θ θ' : ι → ℝ) :
    Objective.stepDen (Objective.dvCfg cfg.eosTerminator cfg.padW)
        (fun j : Fin (Dv.stepScored (I.unflat θ) 1 I.bindLayer cfg.eosTerminator bs).length =>
          (Dv.stepScored (I.unflat θ) 1 I.bindLayer cfg.eosTerminator bs)[j]) =
      Objective.stepDen (Objective.dvCfg cfg.eosTerminator cfg.padW)
        (fun j : Fin (Dv.stepScored (I.unflat θ') 1 I.bindLayer cfg.eosTerminator bs).length =>
          (Dv.stepScored (I.unflat θ') 1 I.bindLayer cfg.eosTerminator bs)[j]) := by
  rw [← Dv.stepDen_eq_objective (I.unflat θ) 1 I.bindLayer cfg.eosTerminator cfg.padW,
    ← Dv.stepDen_eq_objective (I.unflat θ') 1 I.bindLayer cfg.eosTerminator cfg.padW]

/-! ## 4. The setup -/

/-- Everything the model is parametrised by and does not compute. `unflat` reads a flat parameter vector as the
tier's parameters (`named_parameters()` order); `info` each coordinate's tensor rank and module (the AdamW decay
mask, `Optim.decays`); `initOf seed` the seeded `N(0, 0.02²)` init with R9's calibration (`scmd.py:1287-1306`,
`heads.py:405-486`), NOT modelled; `l1` the `--syntax l1` grammar's legality (`sample.py:808-811`), NOT modelled;
`streams` the seed-derived randomness; `decode ls le row ids` the view's decoder of a drawn id list to Lean text
(`src.decode`, `decode2.py`; `none` = a decode error), and `decodeDepsRemoved` the same decoder against the
`deps_removed` load (`src.decode(ids, a)` reads the ASSEMBLED example `a`, whose slots the ablation changed); `dv`
A6's interface (`DvInterface`; for a DV setup, `initOf` includes `_dv_calibrate_on_source`'s R9 solve on real rows,
`run.py:2941-2951`, specified by `Dv.R9DvMassSpec`). `arm` is the arm the setup
models (a launch whose resolved objective is another is outside the domain); `hyper` the AdamW, clip and EMA
constants (its `sched` is the trunk's: a launch steps with its OWN `[optim]` schedule, `Launch.schedR`). -/
structure Setup (ι : Type) where
  tier : Tier
  unflat : (ι → ℝ) → Arch.TierParams tier
  info : ι → Optim.TensorInfo
  arm : Arm
  hyper : Optim.TrainHyper
  initOf : Nat → (ι → ℝ)
  l1 : (s : Arch.Shape) → Arch.Example s → Sampler.Canvas s.Ly (vOut + s.K) → Fin s.Ly → Fin (vOut + s.K) → Bool
  streams : Streams
  decode : Nat → Nat → Nat → List Nat → Option String
  dv : Option (DvInterface ι) := none
  decodeDepsRemoved : Nat → Nat → Nat → List Nat → Option String

/-- The decoder of a draw under an ablation. -/
def Setup.decodeOf {ι : Type} (S : Setup ι) : Ablation → Nat → Nat → Nat → List Nat → Option String
  | .none => S.decode
  | .depsRemoved => S.decodeDepsRemoved

/-- A6's interface, when the setup's arm is A6's. -/
def Setup.dvOf {ι : Type} (S : Setup ι) : Option (DvInterface ι) := if S.arm.isDv then S.dv else none

theorem Setup.dvOf_none {ι : Type} (S : Setup ι) (h : S.arm.isDv = false) : S.dvOf = none := by
  simp [Setup.dvOf, h]

/-- The decay mask. src: scmd/train/loop.py:362-387 -/
def Setup.decay (S : Setup ι) : ι → Bool := fun i => Optim.decays (S.info i)

/-- The step's `Σ loss_sum` as a function of θ: the function whose gradient the loop takes. -/
def Setup.num (S : Setup ι) (mbs : List Micro) : (ι → ℝ) → ℝ := fun θ => lossNum S.arm (S.unflat θ) mbs

/-- The step's `Σ denom` at θ (it reads only `t`, the mask bits and the classes, never the network). -/
def Setup.den (S : Setup ι) (mbs : List Micro) (θ : ι → ℝ) : ℝ := lossDen S.arm (S.unflat θ) mbs

/-- The gen-1 pilot's setup: `pilot_v6`, the diffusion objective with `pad_weight 0.1`, `pad_norm base`,
`eos_terminator`, AdamW (0.9, 0.95, 1e-8, 0.1), clip 1, EMA 0.999 (the trunk's WSD 3e-4 → 3e-5 over 756,900 steps).
src: configs/pilot40m-v6.toml, scmd/train/loop.py:249-276, 362-440 -/
def gen1Setup (unflat : (ι → ℝ) → Arch.TierParams pilotV6) (info : ι → Optim.TensorInfo)
    (initOf : Nat → (ι → ℝ))
    (l1 : (s : Arch.Shape) → Arch.Example s → Sampler.Canvas s.Ly (vOut + s.K) → Fin s.Ly → Fin (vOut + s.K) → Bool)
    (streams : Streams) (decode : Nat → Nat → Nat → List Nat → Option String)
    (decodeDepsRemoved : Nat → Nat → Nat → List Nat → Option String) : Setup ι :=
  { tier := pilotV6, unflat, info, arm := .mdlm Objective.gen1, hyper := Optim.trainHyperGen1, initOf, l1, streams,
    decode, decodeDepsRemoved }

/-! ### A launch's resolved config, read over ℝ -/

/-- A config decimal as a real. -/
def Frac.toReal (x : Frac) : ℝ := (x.num : ℝ) / (x.den : ℝ)

/-- The launch's LR schedule, every field of `LrSchedule`. src: scmd/train/loop.py:176-286, scmd/train/run.py:653-668 -/
def Launch.schedR (l : Launch) : Optim.LrSchedule :=
  { peak := l.lrSchedule.peak.toReal, floor := l.lrSchedule.floor.toReal, warmup := l.lrSchedule.warmup,
    total := l.lrSchedule.total, shape := if l.schedule.shape = "wsd" then .wsd else .cosine,
    decayFrac := l.schedule.decayFrac.toReal,
    decayShape := match l.schedule.decayShape with | "sqrt" => .sqrt | "cosine" => .cosine | _ => .linear,
    spread := match l.lrSpread with | "loguniform" => .loguniform | "cycle" => .cycle | _ => .none,
    spreadRatio := l.lrSpreadRatio.toReal, spreadBlock := l.lrSpreadBlock }

/-- The launch's AdamW constants. src: scmd/train/run.py:543-548, scmd/train/loop.py:389-411 -/
def Launch.adamR (l : Launch) : Optim.AdamWHyper :=
  { β1 := l.beta1.toReal, β2 := l.beta2.toReal, eps := l.eps.toReal, wd := l.weightDecay.toReal }

/-- `objective.pad_norm` as the objective's. -/
def padNormOf : String → Objective.PadNorm
  | "weighted" => .weighted
  | "content" => .content
  | _ => .base

/-- `objective.t_weight` as the objective's. -/
def tWeightOf : String → Objective.TWeight
  | "flat" => .flat
  | "cart" => .cart
  | _ => .invT

/-- The launch's objective knobs. src: scmd/train/run.py:3268-3292 (`_objective_for`) -/
def Launch.objCfg (l : Launch) : Objective.ObjConfig :=
  { padW := l.padWeight.toReal, padNorm := padNormOf l.padNorm, eosTerminator := l.eosTerminator,
    tWeight := tWeightOf l.tWeight, cartP := l.cartP.toReal, pTac := l.pTac.toReal, pBlock := l.pBlock.toReal,
    ptrAuxWeight := l.ptrAuxWeight.toReal }

/-- The launch's arm. src: scmd/train/run.py:3268-3312 -/
def Launch.armR (l : Launch) : Arm :=
  if l.isDv then .dv l.objCfg
  else if l.arm = "ar" then .ar (if l.arScoring = "natural" then .natural else .all)
  else .mdlm l.objCfg

/-- The setup models this launch: its arm, its AdamW constants, its clip and its EMA decay. -/
def Setup.Matches (S : Setup ι) (l : Launch) : Prop :=
  S.arm = l.armR ∧ S.hyper.adam = l.adamR ∧ S.hyper.clipNorm = l.clipNorm.toReal ∧ S.hyper.emaDecay = l.emaDecay.toReal

/-- The step hyperparameters a launch steps with: the setup's AdamW/clip/EMA, the launch's own schedule, cooldown
β₂ and SAM. -/
def Setup.hyperFor (S : Setup ι) (l : Launch) : Optim.TrainHyper :=
  { S.hyper with sched := l.schedR, cooldownBeta2 := l.cooldownBeta2.toReal, samRho := l.samRho.toReal,
                 samAdaptive := l.samAdaptive }

/-- The pinned A0 launch steps with gen-1's schedule (`Optim.schedGen1`: WSD, `decay_frac 0.0666667`, linear decay,
3e-4 → 3e-5 over 756,900 steps). -/
theorem pilotLaunch_schedR (hs : List String) : (pilotLaunch hs).schedR = Optim.schedGen1 := by
  simp only [Launch.schedR, Launch.lrSchedule, Launch.scheduleSteps, pilotLaunch, Frac.toReal, Frac.one,
    Optim.schedGen1, Optim.WSD.toSchedule, Optim.lrGen1]
  norm_num

omit [Fintype ι] [DecidableEq ι] in
/-- **The gen-1 setup models the pinned A0 launch**: its arm (`pad_weight 0.1`, `base`, `<eos>`), AdamW, clip and EMA. -/
theorem gen1Setup_matches (unflat : (ι → ℝ) → Arch.TierParams pilotV6) (info : ι → Optim.TensorInfo)
    (initOf : Nat → (ι → ℝ))
    (l1 : (s : Arch.Shape) → Arch.Example s → Sampler.Canvas s.Ly (vOut + s.K) → Fin s.Ly → Fin (vOut + s.K) → Bool)
    (streams : Streams) (decode : Nat → Nat → Nat → List Nat → Option String)
    (decodeDepsRemoved : Nat → Nat → Nat → List Nat → Option String) (hs : List String) :
    (gen1Setup unflat info initOf l1 streams decode decodeDepsRemoved).Matches (pilotLaunch hs) := by
  have hdv : (pilotLaunch hs).isDv = false := rfl
  refine ⟨?_, ?_, ?_, ?_⟩
  · simp only [Launch.armR, hdv, Bool.false_eq_true, ↓reduceIte]
    simp only [gen1Setup, Launch.objCfg, pilotLaunch, Frac.toReal, Frac.zero, Objective.gen1, padNormOf, tWeightOf]
    norm_num
  · simp only [gen1Setup, Optim.trainHyperGen1, Optim.adamWGen1, Launch.adamR, Frac.toReal, pilotLaunch]
    norm_num
  · simp only [gen1Setup, Optim.trainHyperGen1, Optim.clipNormGen1, Frac.toReal, pilotLaunch, Frac.one]
    norm_num
  · simp only [gen1Setup, Optim.trainHyperGen1, Optim.emaDecayGen1, Frac.toReal, pilotLaunch]
    norm_num

/-! ## 5. Surface -/

/-- A store step row, at the fields the model predicts (`step`, `loss`, `grad_norm_preclip`, `grad_norm_postclip`,
`lr`). src: scmd/train/run.py:2483-2507, scmd/train/metrics.py:1133 -/
structure StepRow where
  step : Nat
  loss : ℝ
  gradPre : ℝ
  gradPost : ℝ
  lr : ℝ

/-- A store eval row (`kind = "eval"`) at the fields the model predicts. src: scmd/train/metrics.py:1180-1183,
scmd/eval/inloop.py:290-320 -/
structure EvalRow where
  step : Nat
  name : String
  value : ℝ
  n : Nat

/-- A checkpoint as it comes back: `<stem>.meta.json`'s `step`, `epoch`, `lr`, `data_position`, `rng` (canonical
JSON) and `ema_n_updates`, and `<stem>.pt`'s `model/*` (θ), `opt/<i>/exp_avg` (m), `opt/<i>/exp_avg_sq` (v) and
`ema/*` tensors, re-indexed by the parameter layout. src: scmd/train/ckpt.py:139-345, scmd/train/loop.py:1465-1480 -/
structure Checkpoint (ι : Type) where
  step : Nat
  epoch : Nat
  lr : ℝ
  position : DataPos
  rng : String
  emaNUpdates : Nat
  θ : ι → ℝ
  m : ι → ℝ
  v : ι → ℝ
  ema : ι → ℝ

/-- The optimiser state a checkpoint restores. src: scmd/train/loop.py:1486-1510 (`Trainer.resume`) -/
def Checkpoint.state (c : Checkpoint ι) : Optim.OptState ι := { step := c.step, θ := c.θ, m := c.m, v := c.v, ema := c.ema }

/-- One `draws.jsonl` record, at the fields the model predicts: the target name, its view row, the draw index, the
counts over the ids before the first `<eos>` without `<pad>` (real, pointer `≥ V_out`, core `[V_tok, V_out)`), and
the decoded text (`none` = `decode_error`). src: scmd/eval/v5e_draw.py:272-286 -/
structure DrawRecord where
  target : String
  row : Nat
  draw : Nat
  nReal : Nat
  nPtr : Nat
  nCore : Nat
  text : Option String
  deriving Repr, DecidableEq

/-- **One TEXT-CONTROL record** of `draws.jsonl` (`v5e-draw --gold` / `--gold-corrupt K`): the target, its view row,
the variant (`draw`: 0 for `--gold`, `0 … K−1` for the near misses), the decoded text (`none` = a `decode_error`),
and `excluded` (`"excluded": "no_pointer_to_move"`: a gold with no pointer to move, or fewer than two slots). A
control record carries no `n_real`/`n_ptr`/`n_core`: nothing was sampled. src: scmd/eval/v5e_cli.py:567-608 -/
structure ControlRecord where
  target : String
  row : Nat
  draw : Nat
  text : Option String
  excluded : Bool
  deriving Repr, DecidableEq

/-- What one training launch gives back: its exit code (0, or 1 on `TrainingDiverged`), the step rows, the steps at
which an attempt was skipped (`nonfinite_step` events), the eval rows, and every checkpoint it wrote. -/
structure Trained (ι : Type) where
  exit : Nat
  steps : List StepRow
  skipped : List Nat
  evals : List EvalRow
  ckpts : List (Checkpoint ι)

/-- **What the actuator sends.** `train l trunk`: one `scmd.train.run` launch; `trunk` is the content of the
`--branch-from` checkpoint file (`none` otherwise). `draw l ck targets`: one `v5e-draw` launch; `ck` the checkpoint
file it loads (`--run`/`--step`), `targets` the population fixture's names (`--population`/`--population-key`). -/
inductive Input (ι : Type)
  | train (l : Launch) (trunk : Option (Checkpoint ι))
  | draw (l : DrawLaunch) (ck : Checkpoint ι) (targets : List String)

/-- The earlier name of the training launch, kept as a pattern. -/
@[match_pattern] abbrev Input.init {ι : Type} (l : Launch) (trunk : Option (Checkpoint ι)) : Input ι :=
  Input.train l trunk

/-- **What comes back.** A refusal's exit code (training: 2 for a caught `RunError`/`ConfigError`/…, 1 for an
uncaught `InLoopEvalError`; draw: 1 for a `SystemExit`/uncaught error, 2 for argparse); a training launch's record; a
draw launch's exit code and records; a control job's exit code and control records. -/
inductive Obs (ι : Type)
  | refused (exit : Nat)
  | trained (r : Trained ι)
  | drawn (exit : Nat) (records : List DrawRecord)
  | controlled (exit : Nat) (records : List ControlRecord)

/-- The GPU core's surface. -/
abbrev surface (ι : Type) : Core.Surface := { Input := Input ι, Obs := Obs ι }

/-- The actuator's admission: the pre-launch guards. -/
def Input.admits : Input ι → Bool
  | .train l _ => l.admits
  | .draw l _ _ => l.admits

/-- The argv a launch runs. -/
def Input.argv : Input ι → List String
  | .train l _ => l.argv
  | .draw l _ _ => l.argv

/-- The GPU actuator: `exec` of `python -m scmd.train.run` / `python -m scmd.eval.cli v5e-draw`. -/
def actuator : Core.Actuator (surface ι) where
  id := "scmd.train.run | scmd.eval.cli v5e-draw"
  channel := .exec
  admits := Input.admits

/-! ## 6. The model: one attempt, one launch -/

variable (S : Setup ι)

/-- Attempt `a`'s micro-batches and their noise. -/
def Setup.micros (l : Launch) (a : Nat) : List Micro :=
  (S.streams.batches l.population l.seed a).mapIdx (fun j b => (b, S.streams.noise l.seed a j))

/-- Attempt `a`'s `Σ loss_sum` as a function of θ: A6's `DvObjective` on a DV setup, the flat objective otherwise. -/
def Setup.numAt (l : Launch) (a : Nat) : (ι → ℝ) → ℝ :=
  match S.dvOf with
  | some I => I.num S.arm.objCfg (I.batches l.population l.seed a)
  | none => S.num (S.micros l a)

/-- Attempt `a`'s `Σ denom` at θ. -/
def Setup.denAt (l : Launch) (a : Nat) (θ : ι → ℝ) : ℝ :=
  match S.dvOf with
  | some I => I.den S.arm.objCfg (I.batches l.population l.seed a) θ
  | none => S.den (S.micros l a) θ

omit [Fintype ι] [DecidableEq ι] in
theorem Setup.numAt_flat (h : S.arm.isDv = false) (l : Launch) (a : Nat) : S.numAt l a = S.num (S.micros l a) := by
  simp [Setup.numAt, S.dvOf_none h]

omit [Fintype ι] [DecidableEq ι] in
theorem Setup.denAt_flat (h : S.arm.isDv = false) (l : Launch) (a : Nat) (θ : ι → ℝ) :
    S.denAt l a θ = S.den (S.micros l a) θ := by
  simp [Setup.denAt, S.dvOf_none h]

/-- The step row attempt `a` logs from state `st` when it steps: the loss at θ before the update, the pre- and
post-clip ℓ₂ norms of `g = (1/Σdenom)∇Σloss_sum`, `lr(step)`, and the step counter after the update.
src: scmd/train/loop.py:1280-1400, scmd/train/run.py:2483-2507 -/
def Setup.stepRow (l : Launch) (a : Nat) (st : Optim.OptState ι) : StepRow :=
  let den := S.denAt l a st.θ
  let g := Optim.stepGrad (S.numAt l a) den st.θ
  { step := st.step + 1, loss := S.numAt l a st.θ / den, gradPre := Optim.l2 g,
    gradPost := Optim.l2 (Optim.clip (S.hyperFor l).clipNorm g), lr := (S.hyperFor l).sched.lr st.step }

/-- The state after attempt `a` (unchanged when it is skipped). src: scmd/train/loop.py:1301-1389 -/
def Setup.stepState (l : Launch) (a : Nat) (st : Optim.OptState ι) : Optim.OptState ι :=
  Optim.trainStepOrSkip (S.hyperFor l) S.decay (S.numAt l a) (S.denAt l a st.θ) st

/-- The outcome of trying for one step: it stepped (after the listed skips), or the streak diverged. -/
inductive Tried (ι : Type)
  | stepped (skips : List Nat) (row : StepRow) (st : Optim.OptState ι) (next : Nat)
  | diverged (skips : List Nat)

def Tried.skip {ι : Type} (s : Nat) : Tried ι → Tried ι
  | .stepped sk r st a => .stepped (s :: sk) r st a
  | .diverged sk => .diverged (s :: sk)

/-- **One step, retried over skips.** An attempt whose `Σ denom ≤ 0` is the loop's `empty_step` abort: nothing is
updated, the data advances, and the runner writes a `nonfinite_step` event at the current step; the
`maxNonfiniteStreak + 1`-th consecutive skip raises `TrainingDiverged` instead (no event). `k` is the skips left.
src: scmd/train/loop.py:1301-1305, 1420-1447; scmd/train/run.py:2576-2585 -/
def Setup.tryStep (l : Launch) : Nat → Nat → Optim.OptState ι → Tried ι
  | k, a, st =>
    if 0 < S.denAt l a st.θ then .stepped [] (S.stepRow l a st) (S.stepState l a st) (a + 1)
    else match k with
      | 0 => .diverged []
      | k + 1 => (Setup.tryStep l k (a + 1) st).skip st.step

/-- The midpoints of `m` strata of `[t_min, t_max]`: the held-out grid. src: scmd/eval/heldout.py:259-271 -/
def tGrid (m j : Nat) : ℝ := Objective.tMin + (Objective.tMax - Objective.tMin) / m * ((j : ℝ) + 1 / 2)

/-- Population `p`'s micro-batches: every chunk it contains (all for the union `""`) at each of the `m` t-draws. -/
def EvalDesign.micros (D : EvalDesign) (m : Nat) (p : String) : List Micro :=
  (D.chunks.mapIdx fun c ch =>
    if p = "" ∨ p ∈ ch.2 then
      (List.range m).map (fun j => (ch.1, ({ t := List.replicate ch.1.target.length (tGrid m j), mask := D.masks c j } :
        MicroNoise)))
    else []).flatten

/-- The design's t-draws: `[eval].draws`, forced to 1 for the AR arm. src: scmd/eval/heldout.py:410 -/
def Setup.evalDraws (l : Launch) : Nat := if S.arm.causal then 1 else l.eval.draws

/-- The held-out estimator `Σ loss_sum / Σ denom` at the DEFAULT weights (`Arm.heldout`). -/
def Setup.evalLoss (θ : ι → ℝ) (mbs : List Micro) : ℝ :=
  lossNum S.arm.heldout (S.unflat θ) mbs / lossDen S.arm.heldout (S.unflat θ) mbs

/-- Population `p`'s held-out value under the weights θ: A6's estimator (`DvObjective` at the held-out arm's
weights) on a DV setup, the flat estimator otherwise. -/
def Setup.evalValue (l : Launch) (θ : ι → ℝ) (p : String) : ℝ :=
  match S.dvOf with
  | some I => I.heldout S.arm.heldout.objCfg l.seed l.eval l.evalSplits θ p
  | none => S.evalLoss θ ((S.streams.evalDesign l.seed l.eval l.evalSplits).micros (S.evalDraws l) p)

/-- Population `p`'s row count. -/
def Setup.evalN (l : Launch) (p : String) : Nat :=
  match S.dvOf with
  | some I => I.heldoutN l.seed l.eval l.evalSplits p
  | none => (S.streams.evalDesign l.seed l.eval l.evalSplits).nRows p

/-- **The in-loop eval's rows at a state**: under the EMA shadow (`ema.average_parameters`), `heldout_loss` over the
union then `heldout_loss/<split>` per held-out split, each with its population's row count. The class and t = 1
pointer rows the Python writes beside them are not predicted (the observable keeps only `heldout_loss*`).
src: scmd/eval/inloop.py:186-320, scmd/eval/heldout.py:470-495, scmd/train/run.py:2639-2678 -/
def Setup.evalRows (l : Launch) (st : Optim.OptState ι) : List EvalRow :=
  ("" :: l.evalSplits).map fun p =>
    { step := st.step, name := if p = "" then "heldout_loss" else "heldout_loss/" ++ p,
      value := S.evalValue l st.ema p, n := S.evalN l p }

/-- The checkpoint a launch writes at state `st` after `a` attempts. src: scmd/train/loop.py:1465-1480,
scmd/train/run.py:2729-2748 -/
def Setup.ckptOf (l : Launch) (st : Optim.OptState ι) (a : Nat) : Checkpoint ι :=
  let pos := S.streams.position l.population l.seed a
  { step := st.step, epoch := pos.epoch, lr := (S.hyperFor l).sched.lr st.step, position := pos,
    rng := S.streams.rng l.seed a, emaNUpdates := st.step, θ := st.θ, m := st.m, v := st.v, ema := st.ema }

/-- **`Runner.fit(n)`**: `n` optimiser steps from attempt `a`; after each logged step its eval rows when due and its
checkpoint on the cadence (`step % ckpt_interval = 0`). Returns the record, the final state and the next attempt.
src: scmd/train/run.py:2550-2598 -/
def Setup.runSteps (l : Launch) : Nat → Nat → Optim.OptState ι → Trained ι × Optim.OptState ι × Nat
  | 0, a, st => (⟨0, [], [], [], []⟩, st, a)
  | n + 1, a, st =>
    match S.tryStep l maxNonfiniteStreak a st with
    | .diverged sk => (⟨1, [], sk, [], []⟩, st, a)
    | .stepped sk r st' a' =>
      let ev := if l.eval.due st'.step then S.evalRows l st' else []
      let ck := if st'.step % l.ckptInterval = 0 then [S.ckptOf l st' a'] else []
      let rest := Setup.runSteps l n a' st'
      (⟨rest.1.exit, r :: rest.1.steps, sk ++ rest.1.skipped, ev ++ rest.1.evals, ck ++ rest.1.ckpts⟩, rest.2)

/-- The state a launch starts from: the trunk checkpoint under `--branch-from`, the run's newest checkpoint (the
model state) under `--resume`, else the seeded init. src: scmd/train/run.py:3476-3485, 2750-2835, 2884-2889 -/
def Setup.startOf (l : Launch) (trunk : Option (Checkpoint ι)) (st : Optim.OptState ι) : Optim.OptState ι :=
  if l.branchFrom ≠ "" then (trunk.map Checkpoint.state).getD st
  else if l.resume then st else Optim.OptState.init (S.initOf l.initSeed)

/-- How many steps a launch asks for: `--steps`, else up to `--stop-at-step` or the config's end.
src: scmd/train/run.py:3486-3488 -/
def Launch.want (l : Launch) (start : Nat) : Nat :=
  if l.steps ≠ 0 then l.steps else (if l.stopAtStep ≠ 0 then l.stopAtStep else l.totalSteps) - start

/-- **One training launch**: the step-zero eval of a run at step 0 (`at_step_zero`), `fit(want)`, then the
unconditional final checkpoint (which rewrites the cadence checkpoint of the same step, one file). A
`TrainingDiverged` exit (1) skips the final checkpoint. src: scmd/train/run.py:2550-2562, 3486-3491, 3531-3555 -/
def Setup.runLaunch (l : Launch) (trunk : Option (Checkpoint ι)) (st : Optim.OptState ι) :
    Trained ι × Optim.OptState ι :=
  let st0 := S.startOf l trunk st
  let ev0 := if st0.step = 0 ∧ l.eval.due 0 = true then S.evalRows l st0 else []
  let r := S.runSteps l (l.want st0.step) st0.step st0
  let tr := r.1
  let final := if tr.exit = 0 ∧ (tr.ckpts.getLast?.map (·.step)) ≠ some r.2.1.step then [S.ckptOf l r.2.1 r.2.2] else []
  (⟨tr.exit, tr.steps, tr.skipped, ev0 ++ tr.evals, tr.ckpts ++ final⟩, r.2.1)

/-! ### The draw -/

/-- `<mask>` in the joint space. -/
def maskOut (K : Nat) : Fin (vOut + K) := ⟨maskId, lt_vOut_add K maskId (by decide)⟩

/-- The sampler's denoiser: the forward on the canvas with masks as `<mask>`; the support is the head's, cut by the
grammar under `--syntax l1`. src: scmd/model/sample.py:742-811 -/
def drawDenoiser (P : Arch.TierParams S.tier) (syntaxL1 : Bool) {s : Arch.Shape} (e : Arch.Example s) :
    Sampler.Denoiser s.Ly (vOut + s.K) where
  logits c i := (Arch.forward P 1 false e (fun j => (c j).getD (maskOut s.K))).logits i
  support c i k := Arch.support e k && (!syntaxL1 || S.l1 s e c i k)

/-- A tie order as a permutation, when `f` is one of `[0, L)`; the identity otherwise. -/
def tiePerm (L : Nat) (f : Nat → Nat) : Equiv.Perm (Fin L) :=
  let g : Fin L → Fin L := fun p => if h : f p.val < L then ⟨f p.val, h⟩ else p
  if hg : Function.Bijective g then Equiv.ofBijective g hg else Equiv.refl _

/-- The sampler's configuration at `K` slots; R10 (`exclude_pad_from_ranking`) is on in every v5e draw.
src: scmd/eval/v5e_draw.py:46-61 -/
def DrawCfg.toSampler (c : DrawCfg) (K : Nat) : Sampler.Config (Sampler.OutDim K) :=
  { steps := c.steps, temperature := (c.temperatureMilli : ℝ) / 1000, padId := Sampler.padOut K,
    eosId := Sampler.eosOut K, excludePad := true, maxTake := c.maxTake, earlyExit := c.earlyExit,
    eligibleDomain := c.eligibleDomain }

/-- `DrawCfg.s50` is the Sampler file's `s50Draw` at 512 steps. -/
theorem s50_toSampler (K : Nat) : DrawCfg.s50.toSampler K = Sampler.s50Draw K 512 := by
  simp only [DrawCfg.toSampler, DrawCfg.s50, DrawCfg.l1seq, Sampler.s50Draw, Sampler.campaignDraw]
  norm_num

/-- A5's causal network as the AR sampler's denoiser: the forward on the decoder input, `causal = true`.
src: scmd/model/sample.py:1229-1255 (`model.decode(enc, y_in)[:, i, :]`) -/
def arDrawDenoiser {t : Tier} (P : Arch.TierParams t) {s : Arch.Shape} (e : Arch.Example s) :
    Sampler.ArDenoiser s.Ly (vOut + s.K) where
  logits x i := (Arch.forward P 1 true e x).logits i
  support _ := Arch.support e

/-- Draw `j` of a target's one-row batch, as ids: the `ConfidenceSampler` from the all-mask canvas, or — under
`--sampler ar` — the `ArSampler` left to right (position `i`'s uniform is the draw noise at step `i`, position `i`:
one `multinomial` per position). src: scmd/model/sample.py:653-1118, 1120-1310 -/
def drawRow (P : Arch.TierParams S.tier) (cfg : DrawCfg) (b : Batch) (nz : DrawNoise) (j : Nat) : List Nat :=
  let s := shapeOf b
  let e := rowExample b s 0
  match cfg.sampler with
  | .ar =>
    let out := Sampler.arSample (arDrawDenoiser P e) (Sampler.arDraw s.K ((cfg.temperatureMilli : ℝ) / 1000))
      (fun i => nz.u j i.val i.val)
    (List.finRange s.Ly).map (fun i => (out i).val)
  | _ =>
    let noise : ℕ → Sampler.Noise s.Ly := fun k => { u := fun i => nz.u j k i.val, tie := tiePerm s.Ly (nz.tie j k) }
    let out := Sampler.sample (drawDenoiser S P cfg.syntaxL1 e) (cfg.toSampler s.K) noise (Sampler.allMask _ _)
    (List.finRange s.Ly).map (fun i => (out i).val)

/-- Everything before the first `<eos>`. src: scmd/tok/render.py:72-77 -/
def splitAtEos (ids : List Nat) : List Nat := ids.takeWhile (· ≠ eosId)

/-- One flat record from a drawn id list, decoded by `dec`. src: scmd/eval/v5e_draw.py:272-286 -/
def recordWith (dec : List Nat → Option String) (key : String) (row j : Nat) (ids : List Nat) : DrawRecord :=
  let real := (splitAtEos ids).filter (· ≠ padId)
  { target := key, row, draw := j, nReal := real.length, nPtr := (real.filter (vOut ≤ ·)).length,
    nCore := (real.filter (fun x => decide (vTok ≤ x ∧ x < vOut))).length, text := dec ids }

/-- One record from a drawn id list, decoded against the launch's load (and its ablation's assembly).
src: scmd/eval/v5e_draw.py:272-286 -/
def Setup.record (l : DrawLaunch) (key : String) (row j : Nat) (ids : List Nat) : DrawRecord :=
  recordWith (S.decodeOf l.ablationOf l.loadSeed l.loadEpoch row) key row j ids

/-- **One A6 draw** of a target's served example on the EMA weights θ: `DvSampler` (`Dv.dvSample`) at the launch's
`--steps` and temperature, round `k`'s noise the draw noise of draw `j` at step `k` (`nz.u j k`, its tie order
`nz.tie j k`). src: scmd/eval/v5e_draw.py:388-399, scmd/model/dv_sample.py:92-131 -/
def DvInterface.sample {ι : Type} (I : DvInterface ι) (cfg : DrawCfg) (θ : ι → ℝ) (b : Dv.Served) (nz : DrawNoise)
    (j : Nat) : List Nat :=
  Dv.dvSampleIds (I.unflat θ) 1 I.bindLayer b.ex cfg.steps ((cfg.temperatureMilli : ℝ) / 1000)
    (fun k => { u := fun i => nz.u j k i.val, tie := tiePerm b.s.Ly (nz.tie j k) })

/-- One A6 record: the counts by the batch's `DvLayout` (`n_ptr` = `entry_base ≤ x < alloc_base`, `n_core = 0`;
`n_alloc` is not a `DrawRecord` field) and `dv_text`'s decode. src: scmd/eval/v5e_draw.py:404-417 -/
def dvRecord (I : DvInterface ι) (l : DrawLaunch) (b : I.DvBatch) (key : String) (row j : Nat) (ids : List Nat) :
    DrawRecord :=
  let real := (splitAtEos ids).filter (· ≠ padId)
  { target := key, row, draw := j, nReal := real.length,
    nPtr := (real.filter (fun x => decide (I.entryBase b ≤ x ∧ x < I.allocBase b))).length, nCore := 0,
    text := I.decode l.loadSeed l.loadEpoch row ids }

/-- A6's `n` records of one target: `n` refused-at-load failures (all counts 0, no text) when the eval load refuses
the target, else `DvSampler`'s draws on the EMA weights θ. src: scmd/eval/v5e_draw.py:364-419 -/
def dvTargetRecords (I : DvInterface ι) (l : DrawLaunch) (θ : ι → ℝ) (nz : DrawNoise) (key : String) (row : Nat) :
    List DrawRecord :=
  match I.evalLoad l.loadSeed l.loadEpoch row with
  | none => (List.range l.n).map fun j =>
      { target := key, row, draw := j, nReal := 0, nPtr := 0, nCore := 0, text := none }
  | some b => (List.range l.n).map fun j => dvRecord I l b key row j (I.sample l.cfg θ b nz j)

/-- One target's records: A6's on a DV setup; else `n` flat draws (confidence or AR) of the target's one-row batch
under the launch's ablation. -/
def Setup.targetRecords (l : DrawLaunch) (ck : Checkpoint ι) (key : String) (row : Nat) : List DrawRecord :=
  let nz := S.streams.drawNoise l.drawSeed key l.batch
  match S.dvOf with
  | some I => dvTargetRecords I l ck.ema nz key row
  | none =>
    let b := S.streams.drawExampleOf l.ablationOf l.loadSeed l.loadEpoch row
    (List.range l.n).map fun j => S.record l key row j (drawRow S (S.unflat ck.ema) l.cfg b nz j)

/-- **A draw launch's records**: per target in population order, `n` draws on the checkpoint's EMA weights.
src: scmd/eval/v5e_draw.py:228-286, 364-419, 624-671 -/
def Setup.drawRecords (l : DrawLaunch) (ck : Checkpoint ι) (keys : List String) : List DrawRecord :=
  keys.flatMap fun key =>
    match S.streams.rowOf key with
    | none => []
    | some row => S.targetRecords l ck key row

/-! ### The text controls: no checkpoint, no forward -/

/-- A pointer `x` (`v ≤ x < v + k`) of a `k`-slot example, at a pointer base `v`. -/
def isPtrAt (v k x : Nat) : Bool := decide (v ≤ x ∧ x < v + k)

/-- A gold pointer `x` (`V_out ≤ x < V_out + k`) of a `k`-slot example. -/
def isPtr (k x : Nat) : Bool := isPtrAt vOut k x

/-- `corruptIds` at a pointer base `v`. -/
def corruptIdsAt (v : Nat) (pick : Nat → Nat) (k : Nat) (ids : List Nat) : List Nat :=
  ids.mapIdx fun i x =>
    if isPtrAt v k x then v + (((List.range k).filter (· ≠ x - v)).getD (pick i % (k - 1)) 0) else x

/-- **`corrupted_gold`'s near miss**: every gold pointer `V_out + j` moved to another slot, the `pick i`-th (mod
`k − 1`) of `[s for s in range(k) if s != j]`; every other id kept. src: scmd/eval/v5e_draw.py:586-593 -/
def corruptIds (pick : Nat → Nat) (k : Nat) (ids : List Nat) : List Nat := corruptIdsAt vOut pick k ids

/-- `--gold-corrupt`'s variant `v` of a target, decoded. -/
def Setup.corruptText (l : DrawLaunch) (row : Nat) (ids : List Nat) (k v : Nat) : Option String :=
  S.decode l.loadSeed l.loadEpoch row (corruptIds (S.streams.corruptPick l.drawSeed row v) k ids)

/-- The target has nothing to corrupt (`corrupted_gold` returns `[]`): fewer than two slots, or no gold pointer. -/
def Setup.corruptExcluded (l : DrawLaunch) (row : Nat) : Bool :=
  match S.streams.controlLoad l.loadSeed l.loadEpoch row with
  | some (ids, k) => decide (k < 2) || !ids.any (isPtr k)
  | none => false

/-- Every near miss of the target decodes (else `corrupted_gold` raises, caught: one decode-error record). -/
def Setup.corruptDecodes (l : DrawLaunch) (row : Nat) : Bool :=
  match S.streams.controlLoad l.loadSeed l.loadEpoch row with
  | some (ids, k) => (List.range l.goldCorrupt).all fun v => (S.corruptText l row ids k v).isSome
  | none => false

/-- **One target's control records** (`cmd_v5e_draw`'s control branch, `v5e_cli.py:567-608`): under `--gold` its gold
proof decoded (one record, draw 0; `none` = the decode raised, caught as `decode_error`); under `--gold-corrupt K` one
EXCLUDED record when there is nothing to corrupt, else the `K` near misses (draw `v` = variant `v`), or — when any
variant's decode raises (`corrupted_gold` raises as a whole) — one decode-error record. A target whose eval load
raises is outside the domain (the load at `:579-580` is outside the `try`: the job dies). -/
def Setup.controlTarget (l : DrawLaunch) (key : String) (row : Nat) : List ControlRecord :=
  match S.streams.controlLoad l.loadSeed l.loadEpoch row with
  | none => []
  | some (ids, k) =>
    if l.gold then [⟨key, row, 0, S.decode l.loadSeed l.loadEpoch row ids, false⟩]
    else if decide (k < 2) || !ids.any (isPtr k) then [⟨key, row, 0, none, true⟩]
    else if (List.range l.goldCorrupt).all (fun v => (S.corruptText l row ids k v).isSome) then
      (List.range l.goldCorrupt).map fun v => ⟨key, row, v, S.corruptText l row ids k v, false⟩
    else [⟨key, row, 0, none, false⟩]

/-- **A control job's records**: per target in population order. src: scmd/eval/v5e_cli.py:567-608 -/
def Setup.controlRecords (l : DrawLaunch) (keys : List String) : List ControlRecord :=
  keys.flatMap fun key =>
    match S.streams.rowOf key with
    | none => []
    | some row => S.controlTarget l key row

/-! ### Kept from the step-level surface: the forward pass on a canvas -/

/-- Which weights a pass reads: the live θ or the EMA shadow (`ema.py:123-140`). -/
inductive Weights
  | live | ema
  deriving Repr, DecidableEq

/-- The weights a pass reads. -/
def weightsOf (st : Optim.OptState ι) : Weights → (ι → ℝ)
  | .live => st.θ
  | .ema => st.ema

/-- Logits of row `r` on a canvas: `[position][id]`, `none` outside the support (`−∞`).
src: scmd/model/scmd.py:1909-1920, scmd/model/heads.py:244-257 -/
def forwardRow {t : Tier} (P : Arch.TierParams t) (causal : Bool) (b : Batch) (canvas : List (List Nat)) (r : Nat) :
    List (List (Option ℝ)) :=
  let s := shapeOf b
  let e := rowExample b s r
  let y : Fin s.Ly → Arch.OutId s := fun i => toOut s.K ((canvas.getD r []).getD i.val padId)
  let o := Arch.forward P 1 causal e y
  (List.finRange s.Ly).map fun i =>
    (List.finRange (vOut + s.K)).map fun k => if o.support i k then some (o.logits i k) else none

/-! ### Prediction and transition -/

/-- **The model's prediction**: a refused launch's exit code (`Launch.refusalExit`: 2, or 1 for an `[eval]`
`InLoopEvalError`; `DrawLaunch.refusalExit`: 1, or 2 for argparse); a training launch's record; a draw launch's
records; a control job's control records (no checkpoint read). -/
def predict (st : Optim.OptState ι) : Input ι → Obs ι
  | .train l trunk => if l.admits then .trained (S.runLaunch l trunk st).1 else .refused l.refusalExit
  | .draw l ck keys =>
    if l.admits then (if l.control then .controlled 0 (S.controlRecords l keys) else .drawn 0 (S.drawRecords l ck keys))
    else .refused l.refusalExit

/-- The model's transition: a training launch leaves the run at its final state; a draw reads only.
src: scmd/train/ema.py:98-118, scmd/train/loop.py:1301-1389 -/
def next (st : Optim.OptState ι) : Input ι → Optim.OptState ι
  | .train l trunk => if l.admits then (S.runLaunch l trunk st).2 else st
  | .draw _ _ _ => st

/-! ### The tolerance -/

/-- Two reals within `ε`. -/
def closeR (ε a b : ℝ) : Prop := |a - b| ≤ ε

/-- Two optional reals within `ε` (`none` = `−∞` must match `none`). -/
def closeO (ε : ℝ) : Option ℝ → Option ℝ → Prop
  | none, o => o = none
  | some a, o => ∃ b, o = some b ∧ closeR ε a b

/-- Two step rows: the step equal, the reals within `ε`. -/
def StepRow.Close (ε : ℝ) (a b : StepRow) : Prop :=
  a.step = b.step ∧ closeR ε a.loss b.loss ∧ closeR ε a.gradPre b.gradPre ∧ closeR ε a.gradPost b.gradPost ∧
    closeR ε a.lr b.lr

/-- Two eval rows: step, name and count equal, the value within `ε`. -/
def EvalRow.Close (ε : ℝ) (a b : EvalRow) : Prop := a.step = b.step ∧ a.name = b.name ∧ a.n = b.n ∧ closeR ε a.value b.value

/-- Two checkpoints: every discrete field equal, the LR and every tensor coordinate within `ε`. -/
def Checkpoint.Close (ε : ℝ) (a b : Checkpoint ι) : Prop :=
  a.step = b.step ∧ a.epoch = b.epoch ∧ a.position = b.position ∧ a.rng = b.rng ∧ a.emaNUpdates = b.emaNUpdates ∧
    closeR ε a.lr b.lr ∧ (∀ i, closeR ε (a.θ i) (b.θ i)) ∧ (∀ i, closeR ε (a.m i) (b.m i)) ∧
    (∀ i, closeR ε (a.v i) (b.v i)) ∧ (∀ i, closeR ε (a.ema i) (b.ema i))

/-- Two training records: exit and skipped steps equal, rows and checkpoints pairwise close. -/
def Trained.Close (ε : ℝ) (a b : Trained ι) : Prop :=
  a.exit = b.exit ∧ a.skipped = b.skipped ∧ List.Forall₂ (StepRow.Close ε) a.steps b.steps ∧
    List.Forall₂ (EvalRow.Close ε) a.evals b.evals ∧ List.Forall₂ (Checkpoint.Close ε) a.ckpts b.ckpts

/-- Observations within `ε`: real fields within `ε`, everything discrete equal. -/
def Obs.Close (ε : ℝ) : Obs ι → Obs ι → Prop
  | .refused e, o => o = .refused e
  | .trained a, o => ∃ b, o = .trained b ∧ Trained.Close ε a b
  | .drawn e rs, o => o = .drawn e rs
  | .controlled e rs, o => o = .controlled e rs

/-- The GPU model at tolerance `ε`; `near` is decided classically. -/
def model (ε : ℝ) : Core.Model (surface ι) where
  MState := Optim.OptState ι
  predict := predict S
  next := next S
  near := fun _ p o => @decide (Obs.Close ε p o) (Classical.propDecidable _)

/-- **The maintainer's model**: exact real arithmetic, floating-point error neglected (ε = 0). -/
abbrev model0 : Core.Model (surface ι) := model S 0

/-- A classical `Bool` of a proposition. -/
def cdecide (p : Prop) : Bool := @decide p (Classical.propDecidable _)

omit [Fintype ι] [DecidableEq ι] in
theorem cdecide_eq_true (p : Prop) : cdecide p = true ↔ p := @decide_eq_true_iff p (Classical.propDecidable _)

/-- The sampler class that draws the setup's arm: `confidence` for the diffusion arms, `ar` for A5, `dv` for A6. -/
def Arm.samplerClass : Arm → SamplerClass
  | .mdlm _ => .confidence
  | .ar _ => .ar
  | .dv _ => .dv

/-- The setup's arm is modelled: a DV arm needs its interface, at the setup's tier. -/
def Setup.armModelled : Bool := !S.arm.isDv || S.dv.any (fun I => decide (I.tier = S.tier))

/-- An admitted training launch the model follows: of the setup's tier and arm (`Setup.Matches`); on a shards
source; AdamW (Muon is not wired into `Optim.trainStep`) without SAM (whose logged norms are the second pass's); no
block-AR cut and no pointer auxiliary (the micro-batch noise carries neither); `keep_all` (the observed checkpoints
are the written ones); not a heldout-advance curriculum (idealisation iii); the trunk file present exactly under
`--branch-from` and at the branch step; and — for a flat arm — every stream batch and every held-out chunk in the
geometry with readable values, every time in `[t_min, t_max]` (a DV arm's batches are its interface's). -/
def Setup.trainFollowed (l : Launch) (trunk : Option (Checkpoint ι)) : Bool :=
  decide (l.modelTier = S.tier) && cdecide (S.Matches l) && S.armModelled && l.source == "shards" &&
  l.optimizer == "adamw" && l.samRho.isZero && l.pBlock.isZero && l.ptrAuxWeight.isZero && l.ckpt.keepAll &&
  !(l.population.curriculum.enabled && l.population.curriculum.advance == "heldout") &&
  ((l.branchFrom == "") == trunk.isNone) && trunk.all (·.step == l.branchStep) &&
  (S.arm.isDv ||
    (cdecide (∀ a, ∀ m ∈ S.micros l a, batchOk m.1 = true ∧ ∀ t ∈ m.2.t, Objective.TimeOk t) &&
     cdecide (∀ ch ∈ (S.streams.evalDesign l.seed l.eval l.evalSplits).chunks, batchOk ch.1 = true)))

/-- The draw's sampler is the one that draws the setup's arm, on a modelled arm; under `--syntax l1` a confidence
draw is SEQUENTIAL (`DrawCfg.sequential`: one take per step and `steps ≥ Ly`), where the grammar's `settle` is the
identity: every step takes exactly one position (the quota is ≥ 1 while a mask remains, and the canvas has at most
`Ly ≤ steps` positions), so the `quota = remaining` override at the last step takes at most one and the post-loop
fill reaches only positions after an early exit's first `<eos>`, which no record reads (`splitAtEos`). A DV draw
under `--syntax l1` (`dv_grammar`: the view grammar mapped onto the joint columns, with its `settle`) is not
modelled: `DvSampler`'s quota is never one per step.
src: scmd/model/sample.py:889-892, 956, 1067; scmd/model/syntax.py:229-252; scmd/model/dv_sample.py:39-55 -/
def Setup.samplerFollowed (l : DrawLaunch) : Bool :=
  l.cfg.sampler == S.arm.samplerClass && S.armModelled &&
  (l.cfg.sampler != .confidence || !l.cfg.syntaxL1 || l.cfg.sequential) &&
  (l.cfg.sampler != .dv || !l.cfg.syntaxL1)

/-- Every target resolves to a view row (`rows_for` accepts it) whose one-row batch, under the launch's ablation,
is in the geometry (a DV target's load is its interface's, refusals included). -/
def Setup.targetsFollowed (l : DrawLaunch) (keys : List String) : Bool :=
  cdecide (∀ k ∈ keys, ∃ row, S.streams.rowOf k = some row ∧
    (S.arm.isDv || batchOk (S.streams.drawExampleOf l.ablationOf l.loadSeed l.loadEpoch row)) = true)

/-- An admitted draw launch the model follows: not a control (`--gold`, `--gold-corrupt`); the sampler of the setup's arm
(`samplerFollowed`); the checkpoint at the asked step; a positive `--batch` when anything is drawn (`--batch 0` with
`--n > 0` never terminates: `draw_target`'s `while j < n` advances by `min(batch, n − j) = 0`); every target
resolving (`targetsFollowed`). An ablated draw (`--ablation deps_removed`) IS followed: its batch is
`Streams.drawExampleOf .depsRemoved` and its decoder `Setup.decodeOf .depsRemoved` (`DrawDepsRemovedClaim`, evidenced: #34). -/
def Setup.drawFollowed (l : DrawLaunch) (ck : Checkpoint ι) (keys : List String) : Bool :=
  !l.control && S.samplerFollowed l && (l.step == 0 || ck.step == l.step) && (decide (0 < l.batch) || l.n == 0) &&
  S.targetsFollowed l keys

/-- An admitted CONTROL job the model follows: a flat setup and a flat (non-A6) config (an A6 control is
`gold_text_dv`/`corrupted_gold_dv`, through A6's view: not modelled), and every target resolving to a row whose eval
load succeeds. No sampler, checkpoint or batch condition: a control loads no weights and runs no forward. -/
def Setup.controlFollowed (l : DrawLaunch) (keys : List String) : Bool :=
  !S.arm.isDv && !l.configDv && keys.all fun k => match S.streams.rowOf k with
    | some row => (S.streams.controlLoad l.loadSeed l.loadEpoch row).isSome
    | none => false

/-- **The model's domain.** Every REFUSED launch (`admits = false`) is in it: its prediction is the refusal, with the
exit code the Python's exception path gives it (`Launch.refusalExit`, `DrawLaunch.refusalExit`) — so the A6 launches,
refused today at the placeholder view id, are predicted (`dvLaunch_predicted`, `dvDraw_predicted`). An ADMITTED
launch is in it when the model follows it: `Setup.trainFollowed`, `Setup.drawFollowed`. Every arm is inside:
the diffusion arms, A5 (its objective, `ArSampler`'s draw), A6 (`ScmdReal.Dv`, through `DvInterface`). -/
def domain : Core.Domain (surface ι) := fun i =>
  match i with
  | .train l trunk => !l.admits || S.trainFollowed l trunk
  | .draw l ck keys => !l.admits || (if l.control then S.controlFollowed l keys else S.drawFollowed l ck keys)

/-! ## 7. Facts about the tolerance -/

omit [Fintype ι] [DecidableEq ι] in
theorem closeR_zero {a b : ℝ} (h : closeR 0 a b) : a = b := by
  unfold closeR at h
  have := abs_nonpos_iff.mp h
  linarith [sub_eq_zero.mp this]

omit [Fintype ι] [DecidableEq ι] in
theorem closeR_mono {ε ε' a b : ℝ} (hε : ε ≤ ε') (h : closeR ε a b) : closeR ε' a b := le_trans h hε

omit [Fintype ι] [DecidableEq ι] in
theorem closeO_zero {a b : Option ℝ} (h : closeO 0 a b) : a = b := by
  cases a with
  | none => exact h.symm
  | some x => obtain ⟨y, rfl, hy⟩ := h; rw [closeR_zero hy]

omit [Fintype ι] [DecidableEq ι] in
theorem closeO_mono {ε ε' : ℝ} (hε : ε ≤ ε') {a b : Option ℝ} (h : closeO ε a b) : closeO ε' a b := by
  cases a with
  | none => exact h
  | some x => obtain ⟨y, rfl, hy⟩ := h; exact ⟨y, rfl, closeR_mono hε hy⟩

omit [Fintype ι] [DecidableEq ι] in
theorem forall₂_eq {α : Type} {R : α → α → Prop} (hR : ∀ x y, R x y → x = y) :
    ∀ {a b : List α}, List.Forall₂ R a b → a = b
  | _, _, .nil => rfl
  | _, _, .cons h t => by rw [hR _ _ h, forall₂_eq hR t]

omit [Fintype ι] [DecidableEq ι] in
theorem StepRow.close_zero {a b : StepRow} (h : StepRow.Close 0 a b) : a = b := by
  obtain ⟨h0, h1, h2, h3, h4⟩ := h
  cases a; cases b
  simp only at h0 h1 h2 h3 h4
  rw [h0, closeR_zero h1, closeR_zero h2, closeR_zero h3, closeR_zero h4]

omit [Fintype ι] [DecidableEq ι] in
theorem EvalRow.close_zero {a b : EvalRow} (h : EvalRow.Close 0 a b) : a = b := by
  obtain ⟨h0, h1, h2, h3⟩ := h
  cases a; cases b
  simp only at h0 h1 h2 h3
  rw [h0, h1, h2, closeR_zero h3]

omit [Fintype ι] [DecidableEq ι] in
theorem Checkpoint.close_zero {a b : Checkpoint ι} (h : Checkpoint.Close 0 a b) : a = b := by
  obtain ⟨h0, h1, h2, h3, h4, h5, h6, h7, h8, h9⟩ := h
  cases a; cases b
  simp only at h0 h1 h2 h3 h4 h5 h6 h7 h8 h9
  have e6 := funext fun i => closeR_zero (h6 i)
  have e7 := funext fun i => closeR_zero (h7 i)
  have e8 := funext fun i => closeR_zero (h8 i)
  have e9 := funext fun i => closeR_zero (h9 i)
  rw [h0, h1, h2, h3, h4, closeR_zero h5, e6, e7, e8, e9]

omit [Fintype ι] [DecidableEq ι] in
/-- At ε = 0 two observations are close only when equal. -/
theorem Obs.close_zero {p o : Obs ι} (h : Obs.Close 0 p o) : p = o := by
  cases p with
  | refused e => exact h.symm
  | drawn e rs => exact h.symm
  | controlled e rs => exact h.symm
  | trained a =>
    obtain ⟨b, rfl, h0, h1, h2, h3, h4⟩ := h
    have e2 := forall₂_eq (fun _ _ => StepRow.close_zero) h2
    have e3 := forall₂_eq (fun _ _ => EvalRow.close_zero) h3
    have e4 := forall₂_eq (fun _ _ => Checkpoint.close_zero) h4
    cases a; cases b
    simp only at h0 h1 e2 e3 e4
    rw [h0, h1, e2, e3, e4]

omit [Fintype ι] [DecidableEq ι] in
/-- Closeness is monotone in ε. -/
theorem Obs.close_mono {ε ε' : ℝ} (hε : ε ≤ ε') {p o : Obs ι} (h : Obs.Close ε p o) : Obs.Close ε' p o := by
  cases p with
  | refused e => exact h
  | drawn e rs => exact h
  | controlled e rs => exact h
  | trained a =>
    obtain ⟨b, rfl, h0, h1, h2, h3, h4⟩ := h
    refine ⟨b, rfl, h0, h1, ?_, ?_, ?_⟩
    · exact List.Forall₂.imp (fun _ _ ⟨q0, q1, q2, q3, q4⟩ =>
        ⟨q0, closeR_mono hε q1, closeR_mono hε q2, closeR_mono hε q3, closeR_mono hε q4⟩) h2
    · exact List.Forall₂.imp (fun _ _ ⟨q0, q1, q2, q3⟩ => ⟨q0, q1, q2, closeR_mono hε q3⟩) h3
    · exact List.Forall₂.imp (fun _ _ ⟨q0, q1, q2, q3, q4, q5, q6, q7, q8, q9⟩ =>
        ⟨q0, q1, q2, q3, q4, closeR_mono hε q5, fun i => closeR_mono hε (q6 i), fun i => closeR_mono hε (q7 i),
          fun i => closeR_mono hε (q8 i), fun i => closeR_mono hε (q9 i)⟩) h4

omit [Fintype ι] [DecidableEq ι] in
/-- Closeness is reflexive at every `ε ≥ 0`. -/
theorem Obs.close_refl {ε : ℝ} (hε : 0 ≤ ε) (p : Obs ι) : Obs.Close ε p p := by
  have hr : ∀ a : ℝ, closeR ε a a := fun a => by simp [closeR, hε]
  cases p with
  | refused e => rfl
  | drawn e rs => rfl
  | controlled e rs => rfl
  | trained a =>
    refine ⟨a, rfl, rfl, rfl, ?_, ?_, ?_⟩
    · exact List.forall₂_same.mpr fun x _ => ⟨rfl, hr _, hr _, hr _, hr _⟩
    · exact List.forall₂_same.mpr fun x _ => ⟨rfl, rfl, rfl, hr _⟩
    · exact List.forall₂_same.mpr fun x _ =>
        ⟨rfl, rfl, rfl, rfl, rfl, hr _, fun _ => hr _, fun _ => hr _, fun _ => hr _, fun _ => hr _⟩

theorem near_iff (ε : ℝ) (i : Input ι) (p o : Obs ι) :
    (model S ε).near i p o = true ↔ Obs.Close ε p o := by
  simp only [model, decide_eq_true_iff]

/-- `model0` is `exact` on every instruction (`Core.Model.exactOn`). -/
theorem model0_exact (i : Input ι) : (model0 S).exactOn i := fun _ _ h =>
  Obs.close_zero ((near_iff S 0 i _ _).mp h)

/-- **At ε = 0, `near` is equality** — on every field, the real-valued ones included. -/
theorem near0_iff (i : Input ι) (p o : Obs ι) : (model0 S).near i p o = true ↔ p = o :=
  ⟨fun h => model0_exact S i _ _ h, fun h => (near_iff S 0 i p o).mpr (h ▸ Obs.close_refl le_rfl p)⟩

/-- At ε = 0 a near trace is the predicted trace. -/
theorem nearTrace_zero {t t' : Core.Trace (surface ι)} (h : Core.NearTrace (model0 S) t t') : t = t' := by
  induction h with
  | nil => rfl
  | cons hn _ ih => rw [model0_exact S _ _ _ hn, ih]

/-! ## 8. The link -/

variable {S}

/-- **The GPU link**: from torch states related to the model's by `R`, every in-domain launch comes back within ε of
the model's prediction and leaves the states related. A PREMISE (`Core.Link`), never an axiom. `R` is free because
the torch state is abstract (e.g. "the run directory's newest checkpoint is the model's state"). -/
def GpuLink (S : Setup ι) (ε : ℝ) (E : Core.External (surface ι)) (R : E.State → Optim.OptState ι → Prop) : Prop :=
  Core.Link E (model S ε) (domain S) R

/-- **The GPU's `link_sound`**: under the link, any in-domain plan's real trace is ε-near the ℝ model's, and the
final states stay related. A direct application of `Core.link_sound`. -/
theorem gpu_link_sound {ε : ℝ} {E : Core.External (surface ι)}
    {R : E.State → Optim.OptState ι → Prop} (hL : GpuLink S ε E R) {plan : List (Input ι)} {s s' : E.State}
    {t : Core.Trace (surface ι)} (ms : Optim.OptState ι) (hD : ∀ i ∈ plan, domain S i = true) (hR : R s ms)
    (hRuns : Core.Runs E s plan t s') :
    Core.NearTrace (model S ε) ((model S ε).run ms plan).1 t ∧ R s' ((model S ε).run ms plan).2 :=
  Core.link_sound hL ms hD hR hRuns

/-- At ε = 0 the real trace IS the model's trace. -/
theorem gpu_link_sound_exact {E : Core.External (surface ι)}
    {R : E.State → Optim.OptState ι → Prop} (hL : GpuLink S 0 E R) {plan : List (Input ι)} {s s' : E.State}
    {t : Core.Trace (surface ι)} (ms : Optim.OptState ι) (hD : ∀ i ∈ plan, domain S i = true) (hR : R s ms)
    (hRuns : Core.Runs E s plan t s') :
    t = ((model0 S).run ms plan).1 ∧ R s' ((model0 S).run ms plan).2 := by
  have ⟨hn, hR'⟩ := gpu_link_sound hL ms hD hR hRuns
  exact ⟨(nearTrace_zero S hn).symm, hR'⟩

/-- One launch at ε = 0: the observation is the prediction. -/
theorem observed_eq_predict {E : Core.External (surface ι)} {R : E.State → Optim.OptState ι → Prop}
    (hL : GpuLink S 0 E R) {s s' : E.State} {ms : Optim.OptState ι} {i : Input ι} {o : Obs ι}
    (hD : domain S i = true) (hR : R s ms) (hstep : E.step s i o s') :
    o = predict S ms i ∧ R s' (next S ms i) := by
  have ⟨hn, hR'⟩ := hL s ms i o s' hD hR hstep
  exact ⟨(model0_exact S i _ _ hn).symm, hR'⟩

/-- A link at ε holds at every larger ε': a measured error bound loosens it, never breaks it. -/
theorem GpuLink.mono {ε ε' : ℝ} (hε : ε ≤ ε') {E : Core.External (surface ι)}
    {R : E.State → Optim.OptState ι → Prop} (hL : GpuLink S ε E R) : GpuLink S ε' E R := by
  intro s ms i o s' hD hR hstep
  have ⟨hn, hR'⟩ := hL s ms i o s' hD hR hstep
  exact ⟨(near_iff S ε' i _ _).mpr (Obs.close_mono hε ((near_iff S ε i _ _).mp hn)), hR'⟩

/-! ## 9. What a training launch's rows are -/

/-- A row logged by an attempt is the step loss of that attempt's micro-batches at the parameters before the update. -/
theorem stepRow_loss (cfg : Objective.ObjConfig) (ha : S.arm = .mdlm cfg) (l : Launch) (a : Nat)
    (st : Optim.OptState ι) :
    (S.stepRow l a st).loss = Objective.stepLoss cfg (mdlmScored (S.unflat st.θ) (S.micros l a)) := by
  have hd : S.arm.isDv = false := by rw [ha]; rfl
  simp only [Setup.stepRow, S.numAt_flat hd, S.denAt_flat hd, Setup.num, Setup.den, lossNum, lossDen, ha,
    Objective.stepLoss]

/-- Every row a `tryStep` logs is the step row of some attempt whose `Σ denom > 0` (`Setup.denAt`: the flat
objective's, or A6's interface's). -/
theorem tryStep_row (l : Launch) : ∀ (k a : Nat) (st : Optim.OptState ι) (sk : List Nat) (r : StepRow)
    (st' : Optim.OptState ι) (a' : Nat), S.tryStep l k a st = .stepped sk r st' a' →
    ∃ b, 0 < S.denAt l b st.θ ∧ r = S.stepRow l b st
  | k, a, st, sk, r, st', a', h => by
    unfold Setup.tryStep at h
    split at h
    · rename_i hpos
      simp only [Tried.stepped.injEq] at h
      exact ⟨a, hpos, h.2.1.symm⟩
    · cases k with
      | zero => cases h
      | succ k =>
        simp only at h
        cases hk : S.tryStep l k (a + 1) st with
        | diverged sk' => rw [hk] at h; cases h
        | stepped sk' r' st'' a'' =>
          rw [hk] at h
          simp only [Tried.skip, Tried.stepped.injEq] at h
          obtain ⟨b, hb, hr⟩ := tryStep_row l k (a + 1) st sk' r' st'' a'' hk
          exact ⟨b, hb, h.2.1 ▸ hr⟩

/-- **Every step row of a training launch is the step loss of one attempt** (in the order they were logged):
`Σ loss_sum / Σ denom` of `Objective.stepLoss` over that attempt's micro-batches, evaluated at the parameters
before its update. -/
theorem runSteps_rows (cfg : Objective.ObjConfig) (ha : S.arm = .mdlm cfg) (l : Launch) :
    ∀ (n a : Nat) (st : Optim.OptState ι), ∀ r ∈ (S.runSteps l n a st).1.steps,
      ∃ b, ∃ st₀ : Optim.OptState ι, 0 < S.den (S.micros l b) st₀.θ ∧
        r.loss = Objective.stepLoss cfg (mdlmScored (S.unflat st₀.θ) (S.micros l b))
  | 0, a, st, r, hr => by simp [Setup.runSteps] at hr
  | n + 1, a, st, r, hr => by
    unfold Setup.runSteps at hr
    cases ht : S.tryStep l maxNonfiniteStreak a st with
    | diverged sk => rw [ht] at hr; simp at hr
    | stepped sk r₀ st' a' =>
      rw [ht] at hr
      simp only [List.mem_cons] at hr
      rcases hr with rfl | hr
      · obtain ⟨b, hb, hrow⟩ := tryStep_row l _ a st sk _ st' a' ht
        have hd : S.arm.isDv = false := by rw [ha]; rfl
        exact ⟨b, st, by rw [← S.denAt_flat hd]; exact hb, by rw [hrow]; exact stepRow_loss cfg ha l b st⟩
      · exact runSteps_rows cfg ha l n a' st' r hr

/-- **Under the ε = 0 link, an in-domain, admitted training launch's observed step rows are the model's, each the
step loss of one attempt of the seed-derived stream.** (Restates the old one-step `trainStep_loss_exact` at the
launch surface.) -/
theorem trainStep_loss_exact (cfg : Objective.ObjConfig) (ha : S.arm = .mdlm cfg)
    {E : Core.External (surface ι)} {R : E.State → Optim.OptState ι → Prop} (hL : GpuLink S 0 E R)
    {s s' : E.State} {ms : Optim.OptState ι} {l : Launch} {trunk : Option (Checkpoint ι)} {o : Obs ι}
    (hD : domain S (.train l trunk) = true) (hR : R s ms) (hstep : E.step s (.train l trunk) o s')
    (hadm : l.admits = true) :
    ∃ tr : Trained ι, o = .trained tr ∧ ∀ r ∈ tr.steps, ∃ b, ∃ st₀ : Optim.OptState ι,
      0 < S.den (S.micros l b) st₀.θ ∧ r.loss = Objective.stepLoss cfg (mdlmScored (S.unflat st₀.θ) (S.micros l b)) := by
  rw [(observed_eq_predict hL hD hR hstep).1]
  simp only [predict, hadm, ↓reduceIte]
  refine ⟨_, rfl, ?_⟩
  intro r hr
  simp only [Setup.runLaunch] at hr
  exact runSteps_rows cfg ha l _ _ _ r hr

/-! ### A6's step rows -/

omit [Fintype ι] [DecidableEq ι] in
/-- On a DV setup the interface the model reads is the setup's. -/
theorem Setup.dvOf_dv (S : Setup ι) (cfg : Objective.ObjConfig) (ha : S.arm = .dv cfg) : S.dvOf = S.dv := by
  simp [Setup.dvOf, ha, Arm.isDv]

omit [Fintype ι] [DecidableEq ι] in
/-- **On a DV setup an attempt's `Σ denom` does not depend on θ** (#39 at the setup): through the interface it is
`Dv.stepDen` of the draws; without one the `.dv` arm's flat denominator is `0` at every θ. So the loop's skip rule —
and `Gpu.Discrete.Agrees.stepOk` — is θ-free on an A6 setup. -/
theorem Setup.denAt_dv_indep (S : Setup ι) (h : S.arm.isDv = true) (l : Launch) (a : Nat) (θ θ' : ι → ℝ) :
    S.denAt l a θ = S.denAt l a θ' := by
  unfold Setup.denAt
  cases hd : S.dvOf with
  | some I => rfl
  | none =>
    simp only [Setup.den]
    cases ha : S.arm with
    | dv c => simp [lossDen]
    | mdlm c => rw [ha] at h; cases h
    | ar sc => rw [ha] at h; cases h

/-- **Every step row of an A6 launch is `MdlmObjective`'s step loss at `dvCfg`** over the attempt's DV rows read as
generic scored rows (A6's forward at the parameters before the update): the DV analogue of `stepRow_loss`. -/
theorem stepRow_loss_dv (cfg : Objective.ObjConfig) (I : DvInterface ι) (ha : S.arm = .dv cfg) (hI : S.dv = some I)
    (l : Launch) (a : Nat) (st : Optim.OptState ι) :
    (S.stepRow l a st).loss =
      Objective.stepLoss (Objective.dvCfg cfg.eosTerminator cfg.padW)
        (fun j : Fin (Dv.stepScored (I.unflat st.θ) 1 I.bindLayer cfg.eosTerminator
            (I.batches l.population l.seed a)).length =>
          (Dv.stepScored (I.unflat st.θ) 1 I.bindLayer cfg.eosTerminator (I.batches l.population l.seed a))[j]) := by
  have hdv : S.dvOf = some I := by rw [S.dvOf_dv cfg ha, hI]
  simp only [Setup.stepRow, Setup.numAt, Setup.denAt, hdv, DvInterface.num, DvInterface.den, ha, Arm.objCfg,
    Objective.stepLoss]
  rw [Dv.stepNum_eq_objective, Dv.stepDen_eq_objective (I.unflat st.θ) 1 I.bindLayer cfg.eosTerminator cfg.padW]

omit [Fintype ι] [DecidableEq ι] in
/-- An A6 target the producer REFUSES at the eval load gives `n` failure records (no text, every count `0`), never a
dropped draw. src: scmd/eval/v5e_draw.py:381-387 -/
theorem dvTargetRecords_refused (I : DvInterface ι) (l : DrawLaunch) (θ : ι → ℝ) (nz : DrawNoise) (key : String)
    (row : Nat) (h : I.evalLoad l.loadSeed l.loadEpoch row = none) :
    dvTargetRecords I l θ nz key row = (List.range l.n).map fun j =>
      { target := key, row, draw := j, nReal := 0, nPtr := 0, nCore := 0, text := none } := by
  simp [dvTargetRecords, h]

omit [Fintype ι] [DecidableEq ι] in
/-- An A6 record's `n_ptr` counts POINTERS AT DECLARATIONS (`Layout.isPointer`), never an ALLOCATE, and `n_core` is
`0` (A6 has no core rows). -/
theorem dvRecord_counts (I : DvInterface ι) (l : DrawLaunch) (b : Dv.Served) (key : String) (row j : Nat)
    (ids : List Nat) :
    (dvRecord I l b key row j ids).nPtr =
        (((splitAtEos ids).filter (· ≠ padId)).filter (fun x => b.s.layout.isPointer x)).length ∧
      (dvRecord I l b key row j ids).nCore = 0 := by
  refine ⟨?_, rfl⟩
  simp only [dvRecord, DvInterface.entryBase, DvInterface.allocBase, Dv.Layout.isPointer]
  congr

/-! ## 10. The branch rule and the unenforced couplings -/

theorem decayShape_f_zero (d : Optim.DecayShape) : d.f 0 = 1 := by
  cases d <;> simp [Optim.DecayShape.f]

/-- On a WSD schedule, from the end of warmup up to the first decay step the rate is the peak. -/
theorem baseLr_eq_peak (W : Optim.LrSchedule) (hsh : W.shape = .wsd) {k : Nat} (hkw : ¬ k < W.warmup)
    (hks : k ≤ W.decayStart) : W.baseLr k = W.peak := by
  unfold Optim.LrSchedule.baseLr
  simp only [hkw, ↓reduceIte, hsh]
  by_cases hlt : k < W.decayStart
  · simp only [hlt, ↓reduceIte]
  · simp only [hlt, ↓reduceIte]
    have h0 : k - W.decayStart = 0 := by omega
    simp [h0, decayShape_f_zero]

/-- **The branch rule as a theorem on `LrSchedule.lr`**: two WSD schedules without LR spread, with the same peak
and warmup, whose decays both start at or after `s`, give the same rate at every step `k ≤ s` — whatever their
floors, totals and decay shapes. This is what `lrPrefixOk` checks (with `Schedule.start` for `decayStart`), and why
`require_lr_prefix`'s O(s) loop agrees with it. src: scmd/train/loop.py:310-339 -/
theorem lrPrefix_sound (A B : Optim.LrSchedule) (hshA : A.shape = .wsd) (hshB : B.shape = .wsd)
    (hsA : A.spread = .none) (hsB : B.spread = .none) (hp : A.peak = B.peak) (hw : A.warmup = B.warmup) (s : Nat)
    (hA : s ≤ A.decayStart) (hB : s ≤ B.decayStart) : ∀ k ≤ s, A.lr k = B.lr k := by
  intro k hk
  have eA : A.lr k = A.baseLr k := by unfold Optim.LrSchedule.lr; simp [hsA]
  have eB : B.lr k = B.baseLr k := by unfold Optim.LrSchedule.lr; simp [hsB]
  rw [eA, eB]
  by_cases hkw : k < A.warmup
  · have hkw' : k < B.warmup := hw ▸ hkw
    unfold Optim.LrSchedule.baseLr
    simp only [hkw', ↓reduceIte, hp, hw]
  · have hkw' : ¬ k < B.warmup := hw ▸ hkw
    rw [baseLr_eq_peak A hshA hkw (by omega), baseLr_eq_peak B hshB hkw' (by omega), hp]

/-- The view's `proof_eos` and the objective's `eos_terminator` agree: an `<eos>` arm is trained on a view whose
proofs carry room for `<eos>`. NOT ENFORCED by the Python: no guard compares them. -/
def ProofEosCoupled (l : Launch) : Prop := l.manifest.proofEos = l.eosTerminator

instance (l : Launch) : Decidable (ProofEosCoupled l) := inferInstanceAs (Decidable (_ = _))

/-- The pinned A0 launch honours the coupling. -/
theorem pilotLaunch_proofEos (hs : List String) : ProofEosCoupled (pilotLaunch hs) := by
  unfold ProofEosCoupled; rfl

/-- **The coupling is not a consequence of the guards**: an admitted launch may break it (A0 with
`eos_terminator = false` on the eos view is admitted). -/
theorem proofEos_not_enforced :
    ∃ l : Launch, l.admits = true ∧ ¬ ProofEosCoupled l :=
  ⟨{ pilotLaunch ["pilot40m-v6-none"] with eosTerminator := false }, by decide, by decide⟩

/-- **Evidenced by `Scmd.Evidence.DiffDecode.DecodeLink`** (#18; transfer
`ScmdReal.Evidence.DiffAssembly.decodeIsTok_of_link`): the Python decoder of a drawn id list (`src.decode`, `decode2.decode_proof` with the release's names)
is `Scmd.Tok.decodeProof` at the assembled example's proof environment; a decode error is `none`. -/
def DecodeIsTokClaim (S : Setup ι) (T : Scmd.Tok.Tokenizer) (envOf : Nat → Nat → Nat → Scmd.Tok.ProofEnv) : Prop :=
  ∀ ls le row ids, S.decode ls le row ids =
    (match Scmd.Tok.decodeProof T (envOf ls le row) ids with
     | .ok d => some d.text
     | .error _ => none)

/-! ## 11. Status, and what replaying a real log does at ε = 0 -/

/-- **How an in-domain observation is classified at ε = 0**: it corroborates exactly when it EQUALS the ℝ
prediction, field for field. -/
theorem classify_corroborating_iff (S : Setup ι) (ms : Optim.OptState ι) (x : Core.Observation (surface ι)) :
    Core.classify (model0 S) (domain S) ms x = .corroborating ↔
      domain S x.input = true ∧ predict S ms x.input = x.obs := by
  unfold Core.classify
  by_cases hD : domain S x.input = true
  · simp only [hD, ↓reduceIte, true_and]
    constructor
    · intro h
      cases hn : (model0 S).near x.input ((model0 S).predict ms x.input) x.obs
      · rw [hn] at h; cases h
      · exact (near0_iff S _ _ _).mp hn
    · intro he
      have : (model0 S).near x.input ((model0 S).predict ms x.input) x.obs = true := (near0_iff S _ _ _).mpr he
      simp only [this, ↓reduceIte]
  · simp only [hD, Bool.false_eq_true, ↓reduceIte, false_and, iff_false]
    exact fun h => by cases h

/-- **Any in-domain observation that differs from the ℝ prediction — in ANY field, real-valued ones included — is
refuting at ε = 0.** A replayed fp32/bf16 log (a step row's loss, a gradient norm, a checkpoint tensor coordinate
decoded exactly to a rational by `Gpu.Observable`) differs from the exact-real prediction in general, so replaying
it against `model0` refutes the link. -/
theorem classify_refuting_of_ne (S : Setup ι) {ms : Optim.OptState ι} {x : Core.Observation (surface ι)}
    (hD : domain S x.input = true) (hne : predict S ms x.input ≠ x.obs) :
    Core.classify (model0 S) (domain S) ms x = .refuting := by
  have hn : (model0 S).near x.input ((model0 S).predict ms x.input) x.obs = false := by
    cases h : (model0 S).near x.input ((model0 S).predict ms x.input) x.obs
    · rfl
    · exact absurd ((near0_iff S _ _ _).mp h) hne
  unfold Core.classify
  simp only [hD, hn, ↓reduceIte, Bool.false_eq_true]

/-- **And the refutation is sticky**: a log whose first observation differs from the prediction is `refuted`, and
stays `refuted` whatever is appended (`Core.status_refuted_sticky`). So, under ruling R-LP-1's ε = 0 (`model0` is
KEPT, permanently by R-LP-2), the GPU's ℝ link (`GpuLinkIdeal`) is a permanent PREMISE and never replayed against fp logs; logs are replayed
against the discrete link (`ScmdReal.Gpu.Discrete.GpuLinkDiscrete`), whose `near` compares the discrete fields only
and is computable. -/
theorem replay_refuted_of_ne (S : Setup ι) {ms : Optim.OptState ι} {x : Core.Observation (surface ι)}
    (xs more : List Core.Class) (hD : domain S x.input = true) (hne : predict S ms x.input ≠ x.obs) :
    Core.status ((Core.classify (model0 S) (domain S) ms x :: xs) ++ more) = .refuted := by
  apply Core.status_refuted_sticky
  rw [classify_refuting_of_ne S hD hne]
  simp [Core.status]

/-- The replay itself: a log headed by such an observation has status `refuted`. -/
theorem replay_head_refuted (S : Setup ι) {ms : Optim.OptState ι} {x : Core.Observation (surface ι)}
    (xs : List (Core.Observation (surface ι))) (hD : domain S x.input = true) (hne : predict S ms x.input ≠ x.obs) :
    Core.status (Core.replay (model0 S) (domain S) ms (x :: xs)) = .refuted := by
  have h := replay_refuted_of_ne S (Core.replay (model0 S) (domain S) ((model0 S).next ms x.input) xs) [] hD hne
  simpa [Core.replay] using h

/-- Example: a step row whose observed loss is not the exact real loss — a float — refutes. -/
theorem refuting_of_step_loss_ne (S : Setup ι) {ms : Optim.OptState ι} {x : Core.Observation (surface ι)}
    (hD : domain S x.input = true) {a b : Trained ι} (hp : predict S ms x.input = .trained a)
    (ho : x.obs = .trained b) {r r' : StepRow} {rs rs' : List StepRow} (ha : a.steps = r :: rs)
    (hb : b.steps = r' :: rs') (hl : r.loss ≠ r'.loss) :
    Core.classify (model0 S) (domain S) ms x = .refuting := by
  apply classify_refuting_of_ne S hD
  rw [hp, ho]
  intro h
  injection h with h
  have := congrArg Trained.steps h
  rw [ha, hb] at this
  injection this with h1
  exact hl (h1 ▸ rfl)

/-- **The two links.** `GpuLinkIdeal`: the ℝ model at ε = 0 (rulings R-LP-1, R-LP-2), a permanent PREMISE of the
transfer theorems
(`gpu_link_sound_exact`, `observed_eq_predict`, `trainStep_loss_exact`), never replayed against fp logs
(`replay_head_refuted`). `ScmdReal.Gpu.Discrete.GpuLinkDiscrete`: the same launches' DISCRETE fields (exit codes,
step counts, skipped steps, eval row names and counts, checkpoint steps/epochs/positions/RNG, draw record keys,
refusals), a computable model whose link a log is replayed against by evaluation; the ideal link implies it
(`ScmdReal.Gpu.Discrete.discrete_of_ideal`). -/
abbrev GpuLinkIdeal (S : Setup ι) (E : Core.External (surface ι)) (R : E.State → Optim.OptState ι → Prop) : Prop :=
  GpuLink S 0 E R

/-- **A6's training launch is in the domain and predicted refused, exit 2** — on any setup, host and view. -/
theorem dvLaunch_predicted (S : Setup ι) (hs : List String) (v : Option DvView) (trunk : Option (Checkpoint ι))
    (st : Optim.OptState ι) :
    domain S (.train { dvLaunch hs with dvView := v } trunk) = true ∧
      predict S st (.train { dvLaunch hs with dvView := v } trunk) = .refused 2 := by
  have h := dvLaunch_refused hs v _ rfl
  refine ⟨by simp [domain, h], ?_⟩
  simp only [predict, h, Bool.false_eq_true, ↓reduceIte]
  rfl

/-- **A6's draw is in the domain and predicted refused, exit 1.** -/
theorem dvDraw_predicted (S : Setup ι) (v : Option DvView) (ck : Checkpoint ι) (keys : List String)
    (st : Optim.OptState ι) :
    domain S (.draw { dvDraw with dvView := v } ck keys) = true ∧
      predict S st (.draw { dvDraw with dvView := v } ck keys) = .refused 1 := by
  have h := dvDraw_refused v
  refine ⟨by simp [domain, h.1], ?_⟩
  simp only [predict, h.1, Bool.false_eq_true, ↓reduceIte, h.2]

omit [Fintype ι] [DecidableEq ι] in
/-- **A5's draw is in the domain** on an AR setup whose targets resolve into the geometry, at the newest checkpoint,
at any temperature. -/
theorem arDraw_in_domain (S : Setup ι) (sc : Objective.ArScoring) (ha : S.arm = .ar sc) (t : Nat) (ck : Checkpoint ι)
    (keys : List String) (hk : S.targetsFollowed (arDraw t) keys = true) :
    domain S (.draw (arDraw t) ck keys) = true := by
  have hadm := arDraw_admitted t
  have hc : (arDraw t).control = false := rfl
  simp only [domain, hadm, hc, Bool.false_eq_true, ↓reduceIte, Bool.not_true, Bool.false_or, Setup.drawFollowed, hk,
    Bool.and_true]
  simp [Setup.samplerFollowed, Setup.armModelled, ha, Arm.samplerClass, Arm.isDv, arDraw, DrawCfg.ar]

/-- The prediction of an admitted A5 draw: per target, `n` `ArSampler` draws of its one-row batch. -/
theorem arDraw_predict (S : Setup ι) (t : Nat) (ck : Checkpoint ι)
    (keys : List String) (st : Optim.OptState ι) :
    predict S st (.draw (arDraw t) ck keys) = .drawn 0 (S.drawRecords (arDraw t) ck keys) := by
  have hc : (arDraw t).control = false := rfl
  simp [predict, arDraw_admitted, hc]

omit [Fintype ι] [DecidableEq ι] in
/-- An ablated draw's records are drawn from the ablated batch (and decoded against it): the deps_removed batch,
never the unablated one, whatever the sampler. -/
theorem targetRecords_depsRemoved (S : Setup ι) (hd : S.arm.isDv = false) (l : DrawLaunch)
    (hl : l.ablation = "deps_removed") (ck : Checkpoint ι) (key : String) (row : Nat) :
    S.targetRecords l ck key row =
      (List.range l.n).map fun j => recordWith (S.decodeDepsRemoved l.loadSeed l.loadEpoch row) key row j
        (drawRow S (S.unflat ck.ema) l.cfg (S.streams.drawExampleDepsRemoved l.loadSeed l.loadEpoch row)
          (S.streams.drawNoise l.drawSeed key l.batch) j) := by
  have hab : l.ablationOf = .depsRemoved := by simp [DrawLaunch.ablationOf, hl, Ablation.ofString]
  simp [Setup.targetRecords, S.dvOf_none hd, hab, Streams.drawExampleOf, Setup.record, Setup.decodeOf]


/-! ### The text controls' theorems -/

/-- **An admitted control job is predicted as its control records**, whatever the checkpoint and the model state: a
control loads no weights (`v5e_cli.py:567-608` returns before `_checkpoint`). -/
theorem control_predict (S : Setup ι) (l : DrawLaunch) (ha : l.admits = true) (hc : l.control = true)
    (ck : Checkpoint ι) (keys : List String) (st : Optim.OptState ι) :
    predict S st (.draw l ck keys) = .controlled 0 (S.controlRecords l keys) := by
  simp [predict, ha, hc]

/-- A control's prediction does not read the checkpoint or the optimiser state. -/
theorem control_reads_no_checkpoint (S : Setup ι) (l : DrawLaunch) (hc : l.control = true)
    (ck ck' : Checkpoint ι) (keys : List String) (st st' : Optim.OptState ι) :
    predict S st (.draw l ck keys) = predict S st' (.draw l ck' keys) := by
  simp [predict, hc]

omit [Fintype ι] [DecidableEq ι] in
/-- An admitted control job is in the domain exactly when the model follows it. -/
theorem control_domain_iff (S : Setup ι) (l : DrawLaunch) (ha : l.admits = true) (hc : l.control = true)
    (ck : Checkpoint ι) (keys : List String) : domain S (.draw l ck keys) = S.controlFollowed l keys := by
  simp [domain, ha, hc]

omit [Fintype ι] [DecidableEq ι] in
/-- **The positive control's record is the gold proof, decoded**: one record per target, draw 0, never excluded. -/
theorem gold_controlTarget (S : Setup ι) (l : DrawLaunch) (hg : l.gold = true) (key : String) (row : Nat)
    (ids : List Nat) (k : Nat) (hl : S.streams.controlLoad l.loadSeed l.loadEpoch row = some (ids, k)) :
    S.controlTarget l key row = [⟨key, row, 0, S.decode l.loadSeed l.loadEpoch row ids, false⟩] := by
  simp [Setup.controlTarget, hl, hg]

omit [Fintype ι] [DecidableEq ι] in
/-- **The negative control's records are near misses**: with something to corrupt and every variant decoding, `K`
records, variant `v`'s text the decode of the gold with every pointer moved (`corruptIds`), none excluded. -/
theorem corrupt_controlTarget (S : Setup ι) (l : DrawLaunch) (hg : l.gold = false) (key : String) (row : Nat)
    (ids : List Nat) (k : Nat) (hl : S.streams.controlLoad l.loadSeed l.loadEpoch row = some (ids, k))
    (hx : S.corruptExcluded l row = false) (hd : S.corruptDecodes l row = true) :
    S.controlTarget l key row =
      (List.range l.goldCorrupt).map fun v => ⟨key, row, v, S.corruptText l row ids k v, false⟩ := by
  simp only [Setup.corruptExcluded, Setup.corruptDecodes, hl] at hx hd
  simp only [Setup.controlTarget, hl, hg, Bool.false_eq_true, ↓reduceIte, hx, hd]

omit [Fintype ι] [DecidableEq ι] in
/-- The other slots of slot `j < k` number `k − 1`. -/
theorem corrupt_others_length (k j : Nat) (hj : j < k) :
    ((List.range k).filter (fun x => decide (x ≠ j))).length = k - 1 := by
  have h1 : (List.range k).erase j = (List.range k).filter (fun x => x != j) :=
    List.Nodup.erase_eq_filter List.nodup_range j
  have h2 : (List.range k).filter (fun x => decide (x ≠ j)) = (List.range k).filter (fun x => x != j) :=
    List.filter_congr (fun x _ => by by_cases h : x = j <;> simp [h])
  rw [h2, ← h1, List.length_erase_of_mem (List.mem_range.2 hj), List.length_range]

omit [Fintype ι] [DecidableEq ι] in
/-- Whatever the generator's choice `p`, the slot picked for a pointer at slot `j` is another slot of the example. -/
theorem corrupt_pick_mem (k j p : Nat) (hj : j < k) (hk : 2 ≤ k) :
    ((List.range k).filter (fun x => decide (x ≠ j))).getD (p % (k - 1)) 0 < k ∧
      ((List.range k).filter (fun x => decide (x ≠ j))).getD (p % (k - 1)) 0 ≠ j := by
  have hlen := corrupt_others_length k j hj
  have hmod : p % (k - 1) < ((List.range k).filter (fun x => decide (x ≠ j))).length :=
    hlen ▸ Nat.mod_lt _ (by omega)
  have hmem : ((List.range k).filter (fun x => decide (x ≠ j))).getD (p % (k - 1)) 0 ∈
      (List.range k).filter (fun x => decide (x ≠ j)) := by
    rw [List.getD_eq_getElem?_getD, List.getElem?_eq_getElem hmod]; exact List.getElem_mem hmod
  have := List.mem_filter.1 hmem
  exact ⟨List.mem_range.1 this.1, by simpa using this.2⟩

omit [Fintype ι] [DecidableEq ι] in
/-- `corruptIds_moves` at any pointer base. -/
theorem corruptIdsAt_moves (v : Nat) (pick : Nat → Nat) (k : Nat) (hk : 2 ≤ k) (ids : List Nat) (i : Nat)
    (hi : i < ids.length) (hp : isPtrAt v k ids[i] = true) :
    isPtrAt v k ((corruptIdsAt v pick k ids)[i]'(by simp [corruptIdsAt, hi])) = true ∧
      (corruptIdsAt v pick k ids)[i]'(by simp [corruptIdsAt, hi]) ≠ ids[i] := by
  have hp' := hp
  simp only [isPtrAt, decide_eq_true_eq] at hp'
  have hjk : ids[i] - v < k := by omega
  obtain ⟨hlt, hne⟩ := corrupt_pick_mem k (ids[i] - v) (pick i) hjk hk
  have hval : (corruptIdsAt v pick k ids)[i]'(by simp [corruptIdsAt, hi]) =
      v + ((List.range k).filter (fun x => decide (x ≠ ids[i] - v))).getD (pick i % (k - 1)) 0 := by
    simp only [corruptIdsAt, List.getElem_mapIdx, hp, ↓reduceIte]
  rw [hval]
  refine ⟨by simp only [isPtrAt, decide_eq_true_eq]; omega, ?_⟩
  omega

omit [Fintype ι] [DecidableEq ι] in
/-- **A near miss moves every gold pointer to ANOTHER slot of the example** (`k ≥ 2`): the image of a pointer is a
pointer other than itself, whatever the generator's choice. -/
theorem corruptIds_moves (pick : Nat → Nat) (k : Nat) (hk : 2 ≤ k) (ids : List Nat) (i : Nat) (hi : i < ids.length)
    (hp : isPtr k ids[i] = true) :
    isPtr k ((corruptIds pick k ids)[i]'(by simpa [corruptIds, corruptIdsAt] using hi)) = true ∧
      (corruptIds pick k ids)[i]'(by simpa [corruptIds, corruptIdsAt] using hi) ≠ ids[i] :=
  corruptIdsAt_moves vOut pick k hk ids i hi hp

/-- **Under the ε = 0 link an in-domain admitted control job returns exactly its predicted control records.** -/
theorem control_observed {E : Core.External (surface ι)} {R : E.State → Optim.OptState ι → Prop}
    (hL : GpuLink S 0 E R) {s s' : E.State} {ms : Optim.OptState ι} {l : DrawLaunch} {ck : Checkpoint ι}
    {keys : List String} {o : Obs ι} (ha : l.admits = true) (hc : l.control = true)
    (hf : S.controlFollowed l keys = true) (hR : R s ms) (hstep : E.step s (.draw l ck keys) o s') :
    o = .controlled 0 (S.controlRecords l keys) := by
  have hD : domain S (.draw l ck keys) = true := by rw [control_domain_iff S l ha hc]; exact hf
  rw [(observed_eq_predict hL hD hR hstep).1, control_predict S l ha hc]

/-- The link's status is computed from its observation log; none is ever replayed (a permanent premise, R-LP-2), so
it is `untested`. -/
theorem gpuLink_untested (S : Setup ι) (ms : Optim.OptState ι) :
    Core.status (Core.replay (model0 S) (domain S) ms []) = .untested := rfl

/-- Any result resting on the ε = 0 GPU link, with no observation replayed, has tier `open`. -/
theorem gpuLink_tier_open (S : Setup ι) (ms : Optim.OptState ι) :
    Core.effectiveTier .kernel [Core.status (Core.replay (model0 S) (domain S) ms [])] = .open := rfl

end ScmdReal.Gpu
