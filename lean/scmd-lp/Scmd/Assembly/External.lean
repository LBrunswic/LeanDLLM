import Core.Core
import Scmd.Assembly
import Scmd.Assembly.Shard
import Scmd.View

/-!
# Assembly.External — the assembler as a SUB-MODEL of the training run

`Scmd.Assembly.load`/`collate` are a Lean model of a Python computation that runs INSIDE the training and
draw processes (`~/LeanDLLM-v6`, `47b70ba`): `V5eSource.from_host` (`scmd/train/v5e.py:614-687`) opens the
shard (`Shard2(root, verify=True)`: every file against the manifest's sha256), builds the
`V5eAssembler` (`scmd/data/view/assemble2.py:147-255`) with the train universe as the distractor pool,
and each micro-batch is `collate([assemble(i) for i in rows])` (`v5e.py:459-495`) after
`set_epoch(epoch)`. The epoch's row order is `IndexStream` with the forked-pool `EpochBuckets` keys
(`scmd/train/loop.py:599-761`, `scmd/train/buckets.py:77-160`).

**Attribution (principle 2).** The assembler is NOT an External of its own: no process of ours sends it an
instruction and reads its answer back. What we receive from it reaches us through the TRAINING RUN, the GPU
card's External (`ScmdReal.Gpu`), in two places:

* each checkpoint's `<stem>.meta.json` `data_position` — `epoch`, `epoch_seed`, `sampler_index_sha256`,
  `cursor`, `examples_seen` (`scmd/train/ckpt.py:270-310`, written by `IndexStream.position`,
  `loop.py:742-745`);
* each step row's `tokens`, written by `Runner.step_row` (`scmd/train/run.py:2483-2508` @ `47b70ba`) as
  `n_examples × tokens_per` with `tokens_per` from `_per_example_cost` (`run.py:2517-2547`): with a v5e source
  reporting canvases (every gen-1 run), the MEAN over the examples the source served since the last drain of each
  example's REAL length `t + s1 + ly` (target tokens, Σ slot tokens, the batch's bucketed decoder canvas;
  `V5eSource.__call__`, `scmd/train/v5e.py:563-576`; drained by `drain_canvases`, `:583-587`). `Trainer._log`'s dense `Lt + K·Lp + Ly`
  (`loop.py:1449-1462`) is the fallback only when the source reports nothing.

So this file is a sub-model the GPU train model composes: `positionAfter` predicts the first, `priceDec` of the
step's drained canvases (`stepCanvases`) the second, `stepRows`/`stepBatches` the micro-batches a step trains on (`ScmdReal.Gpu.StreamIsAssemblyClaim`,
`DrawIsAssemblyClaim`, and `BatchesFromAssembly` here, are the couplings). `epoch_seed` and
`sampler_index_sha256` are predicted only up to the External's own primitives (`Rng.derive`, `Rng.perm`,
`Hash.sha256`, parameters never reimplemented), so no transcribed checkpoint can corroborate them by
`decide`; the counters (`epoch`, `cursor`, `examples_seen`, the step's example count) are closed-form.

**The shard manifest is the view builder's.** The header the assembler checks (`ShardHeader`, the `files`
table) is written by `ViewBuilder2.finish`, not by `V5eSource`; it is now part of `Scmd.View.Manifest` and its
read-back is in `Scmd.View.buildLog20261024`. The names below (`ShardHeader`, `pinnedHeader`, `decodedFiles`,
`pinnedShardDir`) are aliases of `Scmd.View`'s.

**The out-of-process probe.** `dumpScript` runs the same entry points (`RunSpec.load`, `V5eSource.from_host`,
`set_epoch`, `assemble`, `collate`) in a separate Python process and prints one batch: an instrument on the
CODE the training run executes, kept as `surface`/`actuator`/`model`/`domain` with its law `AssemblyLink`
(`ProbeLink`). `dumpScript` itself has not been run; the link IS replayed, from disk, by
`Smoke/DiffAssembly.lean` over `assembly/dump.tsv` (`tools/evidence/diff_assembly.py`: 46 training and 200 draw
batches, corroborating; `Scmd.Evidence.DiffAssembly`, #12/#17). The kernel cannot read that file, so the Lean-literal
log here is empty and its kernel status is `untested` (`log20261024_status`). The 2026-10-24 manifest read-back that used to sit here as a corroboration is not an
observation of the assembler and was moved to the view builder.

No Mathlib and no `import Lean`.
-/

namespace Scmd.Assembly.External
open Scmd.Geometry

/-! ## 1. The sub-model: what the assembler computes for the training run -/

/-- What the model needs of the External: its random primitives, its two draws, the shard (decoded from its
bytes, `Scmd.Assembly.Shard`) and the arm. -/
structure Params where
  R : Rng
  D : Draws
  U : Universe
  A : Arm
  shard : Nat → Option Example

/-- One micro-batch request. -/
structure LoadInput where
  /-- the run config (`configs/pilot40m-v6.toml` for gen-1) -/
  config : String
  /-- the run's `seed` (top-level key; `V5eSource.seed`, every per-load `derive` reads it) -/
  seed : Nat
  epoch : Nat
  rows : List Nat
  /-- a SAMPLING batch keeps the full `Ly` (`collate(sampling=True)`) -/
  sampling : Bool
  deriving Repr, DecidableEq

/-- **The collated batch for one request**: every row loaded at `(seed, epoch, row)`, then `collate`. A row
the shard does not have refuses the batch. -/
def batchOf (P : Params) (i : LoadInput) : Except AssemblyError Batch :=
  match i.rows.mapM (fun r => match P.shard r with
      | some x => load P.R P.D P.U P.A x i.seed i.epoch r
      | none => .error (.rowOutOfRange r)) with
  | .error e => .error e
  | .ok xs => collate P.U xs i.sampling

/-- `final_k(epoch, row)`: the row's K bucket, the assembly run once more (`v5e.py:463-467`). `none` where
the load refuses (Python raises). -/
def finalK (P : Params) (seed epoch row : Nat) : Option Nat :=
  match P.shard row with
  | none => none
  | some x => match load P.R P.D P.U P.A x seed epoch row with
    | .ok a => some a.k
    | .error _ => none

/-! ### The epoch's order and its digest — `scmd/train/loop.py:663-690, 931-941` -/

/-- The digest primitive: `hashlib.sha256(bytes).hexdigest()`. A parameter, never reimplemented. -/
structure Hash where
  sha256 : ByteArray → String

/-- `array("Q", [x]).tobytes()` on a little-endian host: eight bytes, least significant first. -/
def u64le (x : Nat) : List UInt8 := (List.range 8).map (fun k => UInt8.ofNat (x / 256 ^ k % 256))

/-- @mirror sys.byteorder on every host of the fleet (x86-64). -/
def byteorder : String := "little"

/-- `index_digest(index)`: sha256 over `scmd/index/v1/<byteorder>/<len>/` and the permutation's u64 bytes.
src: scmd/train/loop.py:931-941 -/
def indexDigest (H : Hash) (index : List Nat) : String :=
  H.sha256 (("scmd/index/v1/" ++ byteorder ++ "/" ++ toString index.length ++ "/").toUTF8 ++
    ⟨(index.flatMap u64le).toArray⟩)

/-- The bucketed digest: the bucket rule (`micro_batch`) folded in. src: scmd/train/loop.py:683-688 -/
def bucketedDigest (H : Hash) (mb : Nat) (index : List Nat) : String :=
  H.sha256 ("scmd/index/bucketed/v1/mb" ++ toString mb ++ "/" ++ indexDigest H index).toUTF8

/-- How the training run's stream is configured: the run seed, the universe the stream permutes
(`IndexStream.universe`: the source's train rows, or the population's), K-bucketing (`data.k_bucket`), the
micro-batch and the accumulation. src: scmd/train/run.py:2985-3019 -/
structure StreamCfg where
  runSeed : Nat
  univ : List Nat
  kBucket : Bool
  microBatch : Nat
  accum : Nat
  deriving Repr, DecidableEq

/-- Rows per optimiser step. -/
def StreamCfg.eb (c : StreamCfg) : Nat := c.microBatch * c.accum

/-- The epoch's row order: the universe shuffled on `epoch_seed`, then (K-bucketing on) reordered on the
assembler's own `final_k` keys. src: scmd/train/loop.py:663-682 -/
def order (P : Params) (c : StreamCfg) (epoch : Nat) : List Nat :=
  if c.kBucket then epochStream P.R c.runSeed epoch c.univ (finalK P c.runSeed) c.microBatch
  else P.R.shuffle (epochSeed P.R c.runSeed epoch) c.univ

/-- `sampler_index_sha256` of an epoch. src: scmd/train/loop.py:686-688 -/
def samplerIndexSha (P : Params) (H : Hash) (c : StreamCfg) (epoch : Nat) : String :=
  if c.kBucket then bucketedDigest H c.microBatch (order P c epoch) else indexDigest H (order P c epoch)

/-! ### The counters — `scmd/train/loop.py:723-745, 1256-1290` -/

/-- `ceil(n / eb)`: optimiser steps per epoch. -/
def stepsPerEpoch (n eb : Nat) : Nat := (n + eb - 1) / eb

/-- The epoch the stream is in after `s` steps of a fresh run. The roll is LAZY: `next_epoch` runs at the
start of the step after the one that exhausted the epoch (`loop.py:1262-1265`), so a checkpoint at an epoch's
last step still reads that epoch, cursor `n`. -/
def epochAfter (n eb s : Nat) : Nat := if s = 0 then 0 else (s - 1) / stepsPerEpoch n eb

/-- `cursor` after `s` steps of a fresh run: `take` never crosses the epoch boundary (`loop.py:729-736`). -/
def cursorAfter (n eb s : Nat) : Nat := if s = 0 then 0 else min (((s - 1) % stepsPerEpoch n eb + 1) * eb) n

/-- `examples_seen` after `s` steps of a fresh run. -/
def examplesSeenAfter (n eb s : Nat) : Nat := epochAfter n eb s * n + cursorAfter n eb s

/-- The examples step `t + 1` trains on: `eb`, or the epoch's remainder (a short step). -/
def stepExamples (n eb t : Nat) : Nat := min eb (n - (t % stepsPerEpoch n eb) * eb)

/-- The data position as a checkpoint's meta records it. src: scmd/train/ckpt.py:274-310 (`DataPosition`; the
curriculum `phase` is out of the gen-1 domain and not modelled) -/
structure DataPosition where
  epoch : Nat
  epochSeed : Nat
  samplerIndexSha256 : String
  cursor : Nat
  examplesSeen : Nat
  deriving Repr, DecidableEq

/-- **The position a checkpoint after `s` steps of a fresh run records.** -/
def positionAfter (P : Params) (H : Hash) (c : StreamCfg) (s : Nat) : DataPosition :=
  let n := c.univ.length
  let e := epochAfter n c.eb s
  { epoch := e, epochSeed := (epochSeed P.R c.runSeed e).toNat, samplerIndexSha256 := samplerIndexSha P H c e,
    cursor := cursorAfter n c.eb s, examplesSeen := examplesSeenAfter n c.eb s }

/-- The part of a data position that is closed-form (no hash, no RNG): epoch, cursor, examples seen. -/
def DataPosition.counters (d : DataPosition) : Nat × Nat × Nat := (d.epoch, d.cursor, d.examplesSeen)

/-- The counters of `positionAfter` depend on the universe's size and the step size alone. -/
theorem positionAfter_counters (P : Params) (H : Hash) (c : StreamCfg) (s : Nat) :
    (positionAfter P H c s).counters =
      (epochAfter c.univ.length c.eb s, cursorAfter c.univ.length c.eb s,
        examplesSeenAfter c.univ.length c.eb s) := rfl

private theorem spe_bounds (n eb : Nat) (hn : 0 < n) (heb : 0 < eb) :
    1 ≤ stepsPerEpoch n eb ∧ (stepsPerEpoch n eb - 1) * eb < n ∧ n ≤ stepsPerEpoch n eb * eb := by
  unfold stepsPerEpoch
  have h1 := Nat.div_mul_le_self (n + eb - 1) eb
  have h2 := Nat.lt_div_mul_add (a := n + eb - 1) heb
  have hp : 1 ≤ (n + eb - 1) / eb := (Nat.le_div_iff_mul_le heb).mpr (by omega)
  refine ⟨hp, ?_, by omega⟩
  generalize (n + eb - 1) / eb = p at hp h1 h2 ⊢
  obtain ⟨q, rfl⟩ : ∃ q, p = q + 1 := ⟨p - 1, by omega⟩
  simp only [Nat.add_sub_cancel, Nat.succ_mul] at h1 ⊢
  omega

/-- **The step rows and the checkpoint counters agree**: `examples_seen` grows by exactly the examples each
step trains on — the identity that relates the step rows' `tokens` to the checkpoints' `data_position`. -/
theorem examplesSeen_succ (n eb t : Nat) (hn : 0 < n) (heb : 0 < eb) :
    examplesSeenAfter n eb (t + 1) = examplesSeenAfter n eb t + stepExamples n eb t := by
  obtain ⟨hp, hlt, hge⟩ := spe_bounds n eb hn heb
  unfold examplesSeenAfter epochAfter cursorAfter stepExamples
  generalize stepsPerEpoch n eb = p at hp hlt hge ⊢
  simp only [Nat.add_sub_cancel, Nat.add_one_ne_zero, ↓reduceIte]
  cases t with
  | zero =>
    simp only [Nat.zero_mod, Nat.zero_div, Nat.zero_mul, Nat.zero_add, Nat.one_mul, Nat.sub_zero, ↓reduceIte]
    all_goals omega
  | succ t =>
    simp only [Nat.add_one_ne_zero, ↓reduceIte, Nat.add_sub_cancel]
    have hdm := Nat.div_add_mod t p
    have hr : t % p < p := Nat.mod_lt _ (by omega)
    generalize t / p = q at hdm ⊢
    generalize t % p = r at hdm hr ⊢
    subst hdm
    by_cases hlast : r + 1 = p
    · -- the step that ends an epoch: the next one rolls it
      have e1 : (p * q + r + 1) / p = q + 1 := by
        rw [show p * q + r + 1 = p * (q + 1) by rw [Nat.mul_succ]; omega, Nat.mul_div_cancel_left _ (by omega)]
      have e2 : (p * q + r + 1) % p = 0 := by
        rw [show p * q + r + 1 = p * (q + 1) by rw [Nat.mul_succ]; omega, Nat.mul_mod_right]
      rw [e1, e2, hlast]
      simp only [Nat.zero_add, Nat.zero_mul, Nat.sub_zero, Nat.succ_mul]
      have : min (p * eb) n = n := Nat.min_eq_right hge
      omega
    · have hr1 : r + 1 < p := by omega
      have e1 : (p * q + r + 1) / p = q := by
        rw [Nat.add_assoc, Nat.add_comm, Nat.add_mul_div_left _ _ (by omega), Nat.div_eq_of_lt hr1,
          Nat.zero_add]
      have e2 : (p * q + r + 1) % p = r + 1 := by
        rw [Nat.add_assoc, Nat.add_comm, Nat.add_mul_mod_self_left, Nat.mod_eq_of_lt hr1]
      rw [e1, e2]
      have hA : (r + 1) * eb ≤ (p - 1) * eb := Nat.mul_le_mul_right _ (by omega)
      have hB : (r + 1 + 1) * eb = (r + 1) * eb + eb := Nat.succ_mul _ _
      generalize (r + 1) * eb = A at hA hB ⊢
      rw [hB]
      omega

/-- @mirror scmd.train.loop.TrainConfig.tokens_per_example as `run.py:2981` sets it: `mem_len + dec_len =
Lt + K·Lp + Ly` (`scmd/model/scmd.py:630-632`; the tree arms' `ln` is out of the gen-1 domain). -/
def tokensPerExample : Nat := lt + kMax * lp + ly

theorem tokensPerExample_gen1 : tokensPerExample = 34304 := by decide

/-- The DENSE price `Trainer._log` writes (`loop.py:1452`): the step's examples times `tokens_per_example`. A gen-1
step row is NOT this (`_per_example_cost` prices the drained canvases, `priceDec`; the round-7 replay of this
function against the micro-v6 run refuted it on all 300 rows, `Scmd.Evidence.StepTokens.denseLog_refuted`). It is
`_per_example_cost`'s fallback when the source reports neither canvases nor shapes (`run.py:2541-2542`). -/
def stepTokens (n eb t : Nat) : Nat := stepExamples n eb t * tokensPerExample

/-! ### A step row's `tokens`, as `Runner.step_row` prices it — `scmd/train/run.py:2483-2547` -/

/-- One served batch's canvas as `V5eSource.__call__` records it (`self.canvases.append`, `scmd/train/v5e.py:573-575`
@ `47b70ba`): the decoder canvas `Ly'` (`out["proof"].shape[1]`, the `len_bucket` canvas) and, per example,
`(target tokens, Σ slot tokens)` = `(target_mask[i].sum(), premise_len[i].sum())`. (The Python tuple also carries
`Σ slot²` and the real slot count, which only the FLOP price reads.) -/
structure Canvas where
  ly : Nat
  ex : List (Nat × Nat)
  deriving Repr, DecidableEq

/-- A collated batch's canvas (`collate` buckets the batch, so `b.ly` is the canvas `Ly'`). -/
def Canvas.ofBatch (b : Batch) : Canvas :=
  ⟨b.ly, (b.targetMask.zip b.premiseLen).map fun x => ((x.1.filter id).length, x.2.foldl (· + ·) 0)⟩

/-- `Σ (t + s1 + ly)` over every example of the canvases (`tok`, `run.py:2536-2538`). -/
def canvasTokens (cs : List Canvas) : Nat :=
  (cs.map fun c => (c.ex.map fun e => e.1 + e.2 + c.ly).foldl (· + ·) 0).foldl (· + ·) 0

/-- The number of examples the canvases carry (`n`, `run.py:2539`). -/
def canvasExamples (cs : List Canvas) : Nat := (cs.map (·.ex.length)).foldl (· + ·) 0

/-- **The price, exactly**: `n_examples × tok / n` as a fraction `(num, den)`, `den > 0`; with no canvas drained,
the dense fallback `n_examples × tokens_per_example` (`run.py:2541-2542`; a v5e source always reports canvases with
its shapes, so the K-bucketed shapes branch `:2543-2547` is not reached by a gen-1 run). -/
def priceQ (ne : Nat) (cs : List Canvas) : Nat × Nat :=
  if canvasExamples cs = 0 then (ne * tokensPerExample, 1) else (ne * canvasTokens cs, canvasExamples cs)

/-- The digits a decimal prediction carries. -/
def priceDigits : Nat := 30

/-- **The price as a decimal** `(mantissa, exponent)`, rounded at `priceDigits` places (half up). -/
def priceDec (ne : Nat) (cs : List Canvas) : Int × Nat :=
  let q := priceQ ne cs
  (((q.1 * 10 ^ priceDigits + q.2 / 2) / q.2 : Nat), priceDigits)

/-- **Within the run's floating point**: two decimals `(m, e)` agree to `2⁻⁵⁰` relative to the recorded one. Python
computes `n_examples * (tok / n)` in IEEE binary64 (`tok` an exact integer sum), two correctly rounded operations, and
the journal prints the shortest round-tripping decimal: together under `3 · 2⁻⁵³` relative; the prediction's own
rounding at 30 places is `≤ 10⁻³⁰` absolute. -/
def closeDec (p o : Int × Nat) : Bool :=
  decide ((p.1 * ((10 ^ o.2 : Nat) : Int) - o.1 * ((10 ^ p.2 : Nat) : Int)).natAbs * 2 ^ 50 ≤
    (o.1 * ((10 ^ p.2 : Nat) : Int)).natAbs)


/-- The gen-1 stream: 552,219 trainable rows, 8 × 8 per step, 8,629 steps per epoch (`View.steps_per_epoch`),
and the last step of each epoch trains on 27 rows (`552,219 − 8,628 · 64`). -/
theorem gen1_steps : stepsPerEpoch Scmd.View.nTrainable 64 = 8629 ∧
    stepExamples Scmd.View.nTrainable 64 8628 = 27 ∧ stepExamples Scmd.View.nTrainable 64 0 = 64 := by
  decide

/-! ### The micro-batches a step trains on — `scmd/train/loop.py:1275-1290` -/

/-- `rows` cut into micro-batches of `mb`, the last one short (`take(micro_batch)` until empty). Fuel is the
row count. -/
def microBatches (mb : Nat) (rows : List Nat) : List (List Nat) :=
  go rows.length rows
where
  go : Nat → List Nat → List (List Nat)
    | 0, _ => []
    | _, [] => []
    | f + 1, rs => rs.take mb :: go f (rs.drop mb)

/-- The rows step `t + 1` reads, as its micro-batches: the epoch's order from the step's offset. -/
def stepRows (P : Params) (c : StreamCfg) (t : Nat) : List (List Nat) :=
  let n := c.univ.length
  let p := stepsPerEpoch n c.eb
  microBatches c.microBatch (((order P c (t / p)).drop ((t % p) * c.eb)).take (stepExamples n c.eb t))

/-- The requests the training process makes of its assembler at step `t + 1`. -/
def stepRequests (P : Params) (c : StreamCfg) (config : String) (t : Nat) : List LoadInput :=
  (stepRows P c t).map (fun rows =>
    { config, seed := c.runSeed, epoch := t / stepsPerEpoch c.univ.length c.eb, rows, sampling := false })

/-- **The micro-batches step `t + 1` trains on**, as the sub-model predicts them. -/
def stepBatches (P : Params) (c : StreamCfg) (config : String) (t : Nat) : Except AssemblyError (List Batch) :=
  (stepRequests P c config t).mapM (batchOf P)

/-- **The canvases step `t + 1` drains**, as the sub-model predicts them: the step's own micro-batches; for the FIRST
step of a fresh run also `pre`, what the source served while the runner was built and that the first drain still
holds (the in-loop eval design's chunks, `InLoopEval.build`, `scmd/eval/inloop.py:96-185`: 64 rows in 7 chunks on
the micro-v6 run). -/
def stepCanvases (P : Params) (c : StreamCfg) (config : String) (pre : List Canvas) (t : Nat) :
    Except AssemblyError (List Canvas) :=
  (stepBatches P c config t).map fun mbs => (if t = 0 then pre else []) ++ mbs.map Canvas.ofBatch

/-- The premise a training step's batches rest on: each micro-batch `mbs[j]` is the assembler's batch for
request `reqs[j]`. For the GPU model to take as a hypothesis (its `trainStep` input is a list of batches). -/
def BatchesFromAssembly (P : Params) (reqs : List LoadInput) (mbs : List Batch) : Prop :=
  reqs.length = mbs.length ∧ ∀ j (h₁ : j < reqs.length) (h₂ : j < mbs.length),
    batchOf P reqs[j] = .ok mbs[j]

private theorem mapM_ok {α β ε : Type} (f : α → Except ε β) :
    ∀ (xs : List α) (ys : List β), xs.mapM f = .ok ys →
      xs.length = ys.length ∧ ∀ j (h₁ : j < xs.length) (h₂ : j < ys.length), f xs[j] = .ok ys[j]
  | [], ys, h => by
    simp only [List.mapM_nil, pure, Except.pure, Except.ok.injEq] at h
    subst h
    exact ⟨rfl, fun j h₁ => absurd h₁ (Nat.not_lt_zero _)⟩
  | x :: xs, ys, h => by
    rw [List.mapM_cons] at h
    cases hx : f x with
    | error e => rw [hx] at h; cases h
    | ok y =>
      cases hxs : xs.mapM f with
      | error e => rw [hx, hxs] at h; cases h
      | ok ys' =>
        rw [hx, hxs] at h
        simp only [bind, Except.bind, pure, Except.pure, Except.ok.injEq] at h
        subst h
        obtain ⟨hl, hj⟩ := mapM_ok f xs ys' hxs
        refine ⟨by simp [hl], fun j h₁ h₂ => ?_⟩
        cases j with
        | zero => simpa using hx
        | succ j => simpa using hj j (by simpa using h₁) (by simpa using h₂)

/-- A step the sub-model assembles without refusal gives exactly the premise the GPU model takes. -/
theorem stepBatches_from_assembly {P : Params} {c : StreamCfg} {config : String} {t : Nat} {mbs : List Batch}
    (h : stepBatches P c config t = .ok mbs) : BatchesFromAssembly P (stepRequests P c config t) mbs :=
  mapM_ok (batchOf P) _ _ h

/-! ### The couplings to the training run's observables (evidenced) -/

/-- **Evidenced by `Scmd.Evidence.DiffCheckpoint.CkptLink`** (#10; transfer
`Scmd.Evidence.DiffCheckpoint.claim_of_link`): a fresh gen-1 run's checkpoint after `s` steps records `positionAfter P H c s` in its meta's
`data_position` (`IndexStream.position`). `recorded s` is what the GPU card's checkpoint observation read
(`ScmdReal.Gpu.Checkpoint.position`, extended by `sampler_index_sha256`). The counters are closed-form; the
seed and the digest are the External's primitives (`P.R`, `H`), so this is checkable only by re-deriving them
in Python. src: scmd/train/loop.py:742-745, scmd/train/ckpt.py:274-310 -/
def CheckpointPositionClaim (P : Params) (H : Hash) (c : StreamCfg) (recorded : Nat → DataPosition) : Prop :=
  ∀ s, recorded s = positionAfter P H c s

/-- **Evidenced (#11)**: step `t + 1`'s step row records `tokens` (`recorded t`, the journal's decimal) equal,
within the run's floating point (`closeDec`), to `Runner.step_row`'s price of the step: its `n_examples` (the
stream's `stepExamples`) times the mean real length over the canvases the source drained for it (`drained t`;
`stepCanvases` is the sub-model's prediction of them, through `StreamIsAssemblyClaim`'s coupling of the batches).
No step is skipped (a skipped step logs no step row). src: scmd/train/run.py:2483-2547, scmd/train/v5e.py:563-587 -/
def StepTokensClaim (c : StreamCfg) (drained : Nat → List Canvas) (recorded : Nat → Int × Nat) : Prop :=
  ∀ t, closeDec (priceDec (stepExamples c.univ.length c.eb t) (drained t)) (recorded t) = true

/-- A step whose canvases are its own `eb` full batches of the dense geometry prices densely: the canvas price
and the dense price are one function on padded canvases (`Ly' = Ly`, every example `Lt + K·Lp` real) — which is
why the dense count was right before bucketing and is wrong on a gen-1 run. -/
theorem priceQ_dense (ne : Nat) (cs : List Canvas) (hne : 0 < canvasExamples cs)
    (h : canvasTokens cs = canvasExamples cs * tokensPerExample) :
    priceQ ne cs = (ne * (canvasExamples cs * tokensPerExample), canvasExamples cs) := by
  have : canvasExamples cs ≠ 0 := Nat.pos_iff_ne_zero.mp hne
  simp [priceQ, this, h]

/-- For the DENSE price only (`stepTokens`, `_per_example_cost`'s fallback): the step rows' `tokens` sum to the
checkpoint's `examples_seen × tokens_per_example`. A gen-1 run's rows are priced from canvases (`priceDec`) and do
NOT satisfy this cross-check; it describes a source that reports no canvas. -/
theorem tokens_sum_examplesSeen (c : StreamCfg) (hn : 0 < c.univ.length) (heb : 0 < c.eb) (s : Nat) :
    ((List.range s).map (stepTokens c.univ.length c.eb)).sum =
      examplesSeenAfter c.univ.length c.eb s * tokensPerExample := by
  induction s with
  | zero => simp [examplesSeenAfter, epochAfter, cursorAfter]
  | succ s ih =>
    rw [List.range_succ, List.map_append, List.sum_append, ih, examplesSeen_succ _ _ _ hn heb]
    simp [stepTokens, Nat.add_mul]

/-! ## 2. The probe: the assembler's code, run out of process

`dumpScript` replays the training process's assembly entry points in a separate Python process. It is the only
way to send the assembler an instruction directly, and its stdout is a stimulus received from that code (an
instrument on the CODE, not on the training run). `dumpScript` has not been run; the link is replayed from disk by
`Smoke/DiffAssembly.lean` (#12/#17, corroborated), so the Lean-literal log below is empty. -/

inductive Input
  | load (i : LoadInput)
  deriving Repr, DecidableEq

/-- The actuator's program: build the run's source exactly as `v5e-draw` does (`scmd/eval/v5e_cli.py:87-111`),
set the epoch, assemble and collate the rows, print the batch's arrays as JSON (`BATCH_KEYS`,
`premise_own_len`, `k`). Arguments: config, epoch, comma-separated rows, sampling (`1`/`0`), then `--set`
overrides (`seed=N`). -/
def dumpScript : String :=
  "import json, sys\n" ++
  "from pathlib import Path\n" ++
  "from scmd.common.paths import load_host_config\n" ++
  "from scmd.train.run import RunSpec\n" ++
  "from scmd.train.v5e import V5eSource\n" ++
  "spec = RunSpec.load(Path(sys.argv[1]), sys.argv[5:])\n" ++
  "src = V5eSource.from_host(load_host_config(), spec, device='cpu')\n" ++
  "src.set_epoch(int(sys.argv[2]))\n" ++
  "rows = [int(x) for x in sys.argv[3].split(',') if x]\n" ++
  "out = src.collate([src.assemble(i) for i in rows], sampling=sys.argv[4] == '1')\n" ++
  "keys = ('target', 'target_mask', 'proof', 'proof_mask', 'premise', 'premise_len', 'premise_mask',\n" ++
  "        'premise_role', 'slot_handle', 'premise_own_len', 'k')\n" ++
  "print(json.dumps({k: out[k].tolist() for k in keys if k in out}))\n"

/-- The argv. -/
def Input.argv : Input → List String
  | .load i => ["python", "-c", dumpScript, i.config, toString i.epoch, ",".intercalate (i.rows.map toString),
                if i.sampling then "1" else "0", s!"seed={i.seed}"]

inductive Obs
  | batch (b : Batch)
  /-- the script exited non-zero: an `AssemblyError`, `V5eError` or `BatchContractError` -/
  | refused
  | other
  deriving Repr, DecidableEq

abbrev surface : Core.Surface := { Input := Input, Obs := Obs }

/-- The probe's actuator: `python -c dumpScript …` (channel `script`). It admits a non-empty micro-batch. -/
def actuator : Core.Actuator surface where
  id := "scmd.train.v5e.V5eSource (assemble + collate), out of process"
  channel := .script
  admits := fun
    | .load i => !i.rows.isEmpty

/-- @mirror configs/pilot40m-v6.toml — the gen-1 run config. -/
def gen1Config : String := "configs/pilot40m-v6.toml"

def predict (P : Params) : Input → Obs
  | .load i => match batchOf P i with | .ok b => .batch b | .error _ => .refused

/-- The domain: a non-empty micro-batch of the gen-1 config. -/
def domain : Core.Domain surface := fun
  | .load i => !i.rows.isEmpty && decide (i.config = gen1Config)

def model (P : Params) : Core.Model surface where
  MState := Unit
  predict := fun _ i => predict P i
  next := fun _ _ => ()
  near := fun _ p o => decide (p = o)

theorem model_exact (P : Params) (i : surface.Input) : (model P).exactOn i := fun _ _ h => of_decide_eq_true h

/-- **The probe's law**: for the External's own randomness `P.R`/`P.D` and its shard `P.U`/`P.shard`, the
batch the assembler's code builds for `(seed, epoch, rows)` is `batchOf P` of the request, refusal for
refusal. A PREMISE (`Core.Link`), never an axiom. -/
def AssemblyLink (P : Params) (E : Core.External surface) : Prop :=
  Core.Link E (model P) domain (fun _ _ => True)

/-- The probe's law under its descriptive name. -/
abbrev ProbeLink := AssemblyLink

/-- **Transfer**: under the law, an in-domain request's observation is the model's batch. -/
theorem load_real {P : Params} {E : Core.External surface} (hL : AssemblyLink P E) {s s' : E.State}
    {i : LoadInput} {o : Obs} (hD : domain (.load i) = true) (hstep : E.step s (.load i) o s') :
    o = match batchOf P i with | .ok b => .batch b | .error _ => .refused := by
  have ⟨hn, _⟩ := hL s () _ o s' hD trivial hstep
  exact (model_exact P _ _ _ hn).symm

/-- A collated gen-1 batch fits the model's canvas: every axis is at most the frozen geometry. -/
theorem collate_le_canvas {U : Universe} {xs : List Assembled} {s : Bool} {b : Batch}
    (h : collate U xs s = .ok b) : b.lt ≤ lt ∧ b.ly ≤ ly ∧ b.lp ≤ lp := by
  unfold collate at h
  split at h
  · cases h
  · split at h
    · cases h
    · cases h
      refine ⟨pow2_le_hi _ _ _, ?_, pow2_le_hi _ _ _⟩
      simp only [bucket]
      split
      · exact Nat.le_refl _
      · exact pow2_le_hi _ _ _

/-- Every batch the sub-model predicts fits the canvas. -/
theorem batchOf_fits {P : Params} {i : LoadInput} {b : Batch} (h : batchOf P i = .ok b) :
    b.lt ≤ lt ∧ b.ly ≤ ly ∧ b.lp ≤ lp := by
  unfold batchOf at h
  split at h
  · cases h
  · exact collate_le_canvas h

/-- **Transfer**: under the probe's law, every batch the assembler's code returns for the gen-1 config fits
the model's canvas. -/
theorem batch_real_fits {P : Params} {E : Core.External surface} (hL : AssemblyLink P E) {s s' : E.State}
    {i : LoadInput} {b : Batch} (hD : domain (.load i) = true) (hstep : E.step s (.load i) (.batch b) s') :
    b.lt ≤ lt ∧ b.ly ≤ ly ∧ b.lp ≤ lp := by
  have h := load_real hL hD hstep
  cases hb : batchOf P i with
  | error e => rw [hb] at h; cases h
  | ok b' =>
    rw [hb] at h
    cases h
    exact batchOf_fits hb

/-! ## 3. The shard header — the VIEW BUILDER's, aliased -/

/-- The shard's manifest header (`Scmd.View.ShardHeader`; the view builder writes it). -/
abbrev ShardHeader := Scmd.View.ShardHeader

/-- The pinned shard's manifest header (`Scmd.View.pinnedHeader`, a projection of `v6aEncodeManifest`). -/
abbrev pinnedHeader : ShardHeader := Scmd.View.pinnedHeader

/-- @mirror the pinned shard's directory on node1 (`Scmd.View.pinnedShardDir`). -/
abbrev pinnedShardDir : String := Scmd.View.pinnedShardDir

/-- The header agrees with the view the build wrote (`Scmd.View.v6aEncodeManifest`): it IS a projection of it. -/
theorem pinnedHeader_matches_manifest :
    pinnedHeader.viewId = Scmd.View.v6aEncodeManifest.viewId ∧
    pinnedHeader.tokenizerId = Scmd.View.v6aEncodeManifest.tokenizerId ∧
    pinnedHeader.nExamples = Scmd.View.v6aEncodeManifest.nExamples ∧
    pinnedHeader.nUniverse = Scmd.View.v6aEncodeManifest.nUniverse := ⟨rfl, rfl, rfl, rfl⟩

/-- Every array the decoder reads (`Scmd.View.decodedFiles`). -/
abbrev decodedFiles : List String := Scmd.View.decodedFiles

theorem decodedFiles_pinned : decodedFiles.all (fun f => (pinnedHeader.files.lookup f).isSome) = true :=
  Scmd.View.decodedFiles_pinned

/-! ## 4. The probe's observation log -/

/-- **The probe's Lean-literal log**: empty (the disk replay is `Smoke/DiffAssembly.lean`'s, #12/#17). The 2026-10-24 entry that stood here was a
`cat` of the shard's `manifest.json`, a file the VIEW BUILDER writes (`ViewBuilder2.finish`) and
`V5eSource` only reads; it is now part of the builder's observation (`Scmd.View.buildLog20261024`, re-read
with the header keys on 2026-10-24) and corroborates the builder's link, not this one. -/
def log20261024 : List (Core.Observation surface) := []

/-- The probe's kernel status, computed: `untested` (no Lean-literal log; the disk replay is the reader's). -/
theorem log20261024_status (P : Params) :
    Core.status (Core.replay (model P) domain () log20261024) = .untested := rfl

/-- The training run's observations of the assembler (checkpoint `data_position`, step `tokens`) belong to the
GPU card's log; none is replayed there, so nothing corroborates the sub-model either. The status the
integrator should fold for it, computed from the (empty) list of its classified observations. -/
def subModelStatus : Core.Status := Core.status []

theorem subModelStatus_untested : subModelStatus = .untested := rfl

end Scmd.Assembly.External
