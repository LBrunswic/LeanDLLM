# Brief M5 — `[curriculum]`, `--branch-from`, `pad_norm = "content"`, five-slice in-loop eval

*Read-only survey of `orch/tt-2026-10-16` (752154e), 2026-10-19, for the sessions implementing the
training-loop features of the v6 generation. Line numbers are HEAD of orch/tt; v6/gen1 (665ebd7) carries
the same files plus the s43h merge.*

## Three things to settle first

**Split names are whitelisted in four places.** A `splits.json` with new names, or a new eval-slice name,
fails at: (1) `scmd/train/run.py:703` (`RunSpec.check` refuses `data.split` not in `schemas.SPLITS`);
(2) `scmd/data/splits.py:1186` (`split_indices` refuses a name not in `SPLIT_NAMES`; `heldout_design` calls
it at `scmd/eval/heldout.py:281-282`); (3) `scmd/train/metrics.py:654-658` (`EvalKey.__post_init__`);
(4) `scmd/common/schemas.py:228 SPLITS = ("file","temporal","novel_premises")`, pinned by
`tests/unit/test_common_schemas.py:238` and the schemas golden — do not edit `SPLITS`; add a separate
`V6_SLICES = ("mathlib","p2m","ns_euler","init","std")` and admit `SPLITS + V6_SLICES` at (1)–(3).

**Per-row family is available, but not from the field called "family".** `Shard2.family`
(`scmd/data/view/shard2.py:197`, `family.u8`) is the rendering family (0 print, 1 term). The data family
comes from the module: `shard.modules[shard.module[i]]` (`shard2.py:196,206`; `splits2.split_rows`,
`scmd/data/view/splits2.py:156`), or `consts[c]["module"]`. `scmd/data/view/splits.py family_of(module)`
folds `P2M.Sol.S_`/`Theorems.Thm_` → `flt:`; a curriculum needs a module-root → family map that refuses
unmapped roots (v6a roots: Mathlib, P2M, Definitions, Theorems, NavierStokes, Euler, Init, Std).

**No v6 view exists yet** (`/data/scmd/shards` holds only `corpus_v5e_ml_view`, `_deep`). Build against
the `build_view` fixture in `tests/unit/test_train_v5e.py:66-111` (module = i % 3 over M0/M1/M2 → a
three-family toy curriculum) and the real v5e view for smokes.

## 1. `[curriculum]` config table

### How an epoch's rows are built and digest-checked today
- `IndexStream` (`scmd/train/loop.py:479-625`): `set_epoch` (:541-561) `seed = _epoch_seed(run_seed, epoch)`
  = `derive("epoch", seed, epoch)` (`scmd/common/rng.py:67-73`); index = `list(universe)` shuffled by
  `python_random(seed)`, optionally `bucketed_order` (:628-652) when `bucket_of` is set; `_sha =
  index_digest(index)` (:655-665) or the bucketed variant with micro-batch folded in (:556-558). The digest
  fingerprints WHICH rows (universe shuffled, :497-516); `len(universe) == n_examples` (:512). `take` never
  crosses an epoch (:593-601); `exhausted` :589-591; `position()` (:607-610) → `ckpt.DataPosition`
  (`scmd/train/ckpt.py:268-292`: epoch, epoch_seed, sampler_index_sha256, cursor, examples_seen);
  `load_position` (:612-625) re-derives and raises `DataPositionDrift`.
- `Trainer.run_step` rolls the epoch at :973-977 (`if stream.exhausted: stream.next_epoch()`); `save`
  (:1176-1187) writes `data_position` and `rng`; `resume` (:1193-1209) `require_same_config` → `restore`
  → `restore_objective` → `stream.load_position` → `step = meta.step`.
- `build_runner` (`scmd/train/run.py:2518-2523`): `IndexStream(source.n_examples, run_seed=spec.seed,
  epoch=0, universe=source.universe, bucket_of=source.final_k, micro_batch)`;
  `stream.on_epoch_start.append(source.set_epoch)`.
- `V5eSource` (`scmd/train/v5e.py:303-579`) does not order rows; holds `universe` (`train_universe`
  :591-609), `splits_doc`, `split_names`, `shard`; `set_epoch(e)` sets `Load(seed, e)` (:370-371); assembly
  is a pure function of (seed, epoch, row) (:383-385); `final_k` re-assembles (:387-391); distractor pool
  = `V5eAssembler(pool_rows=universe)` (:566-571; frequency table of `w` over pool rows,
  `assemble2.py:186-191`). DECISION: keep the full train universe as the pool so assembly does not depend
  on the phase (recommended).

### Step counts
`RunSpec.steps_per_epoch/total_steps/schedule_steps/ckpt_interval` (`run.py:906-938`);
`TrainConfig.*` (`loop.py:423-435`), `resolved()["derived"]` (:459-463); all `ceil(n_examples/eff_batch)
* epochs`; `n_examples` checked against the view's trainable count (`v5e.identity`, `v5e.py:650-673`);
`ckpt.keep_epochs` → `e * steps_per_epoch` (`run.py:735-751`).

### Design
- Phases keyed by optimizer step. Phase p's rows = `universe ∩ {rows whose family ∈ cumulative
  families(p)}`. One epoch counter `g` that only increases across phases, feeding the assembly load and the
  permutation seed `epoch_seed(seed, g)`. Digest = `index_digest(shuffle(phase_rows, epoch_seed(seed, g)))`
  (differs by phase since universe ids are hashed in). At boundary step b the stream switches at the start
  of step b+1: universe = new phase rows, `g += 1`, cursor 0; the rest of the old phase-epoch is dropped.
  Table absent ⇒ exactly today's stream.
- Total steps: explicit `[curriculum].total_steps` (or reuse `optim.schedule_total_steps`);
  `RunSpec.total_steps`/`TrainConfig.total_steps` return it when on; `n_examples` stays the full train
  universe (identity unchanged); refuse `ckpt.every_steps = 0` and `ckpt.keep_epochs` when on ("epoch" no
  longer means a pass over a fixed population; `ckpt_interval` :931-938, `check_keep_epochs` :735-745).
- New `scmd/train/curriculum.py`: `CurriculumSpec.from_mapping` modelled on `evalspec.py` with keys
  `enabled, family_rule ("module_root_v1"), families (root→family), total_steps, phases = [{name, add,
  start_frac}], advance = "schedule"|"heldout", metric ("heldout_content_loss"), min_delta, patience,
  floor_frac/cap_frac per phase`; `phase_of(step, boundaries)`, `phase_rows(shard, universe)`, `Trigger`
  (state best/stall/boundaries; `observe(step, scored) -> boundary|None`; `as_dict`/`from_dict`).
- `run.py:221 _OPTIONAL_TABLES = {"eval": EVAL_KEYS, "curriculum": CURRICULUM_KEYS}` (validation :617-619);
  `run.py:601` field `curriculum_spec` parsed next to `eval_spec` (:647); `MATCHED_FIELDS` (:249-273) add
  `curriculum_spec` (it changes the data); `check()` (:690-733) refusals; `total_steps` (:911-929);
  `TrainConfig` (`run.py:954-974`, `loop.py:338-464`) add `curriculum: tuple = ()` and
  `total_steps_override: int = 0`, dropped from `resolved()` at defaults (the `schedule_total_steps` rule,
  `loop.py:376-387, 447-458`) so old checkpoints resume; per-phase row counts and a phase-rows sha in
  `derived`.
- `loop.py`: `class PhasedIndexStream(IndexStream)` with `phases`, `boundaries` (pure in schedule mode,
  the trigger's in heldout mode), `phase`; `at_step(step)`: `p = phase_of(step+1)`; on change swap
  universe/n_examples and `set_epoch(self._epoch + 1)`; `position()` adds `phase`; `load_position` selects
  the phase universe before `set_epoch`. `Trainer.run_step` (:973): call `stream.at_step(self.step)` before
  the `exhausted` check.
- `ckpt.py:268-292 DataPosition`: `phase: int | None = None` (dropped from `as_dict` when None; `from_dict`
  `.get("phase")`). `ckpt.py:296-334 CheckpointMeta`: `curriculum: dict | None = None` = {phase,
  boundaries, trigger state}; `from_dict` ignores unknown keys (:330-331) so `CKPT_SCHEMA` stays 1;
  `ckpt.save` (:425-469) and `Trainer.save` (`loop.py:1176`) pass it through; `Trainer.resume`
  (:1193-1209) restores trigger + boundaries from `meta.curriculum` before `load_position`; in schedule
  mode re-derive boundaries from config and refuse if the meta disagrees. `RngSnapshot` needs nothing.
- `build_runner` (`run.py:2518`): construct `PhasedIndexStream` when enabled, phase rows from
  `source.shard.module`/`modules` ∩ `source.universe`; per-phase counts in the `start` event (:2535-2546).
- Held-out trigger: hook `Runner._maybe_eval` (`run.py:2280-2309`) after `scored`: `b =
  self.curriculum.observe(step, scored)`; on fire set `stream.boundaries`, write a `curriculum_advance`
  event, save state in the next checkpoint. `Runner.fit` order (:2233-2238) is log_step → ptr_guard →
  eval → checkpoint, so a decision at a checkpoint step is recorded in that checkpoint; decisions after
  the last checkpoint are replayed on resume (the store rollback `metrics.py:1262-1292` deletes those eval
  rows). HAZARD: a failing eval drops the evaluator (`self.evaluator = None`, :2306-2309) → the trigger can
  never fire again; `cap_frac` (pure function of step) is the fallback — document it. Reset best/stall at
  each phase start; ignore reads before `floor_frac * T`.

### Tests to extend
`tests/unit/test_train_loop.py`: `test_epoch_37_built_alone_equals_epoch_37_built_after_the_others`
(:259), `test_a_resume_whose_epoch_composition_moved_is_refused` (:281),
`test_resume_is_bitwise_across_a_new_process` (:796, `_LOOP_SCRIPT` subprocess). Add: a phased stream
resumed across a boundary is bitwise; `load_position` with the wrong phase raises. `test_train_v5e.py`:
`build_view` fixture (:66-111), `runbox` (:508-519), the `test_build_runner_trains_the_tiny_v5e_tier…`
pattern (:545). `test_train_optional_schema.py`, `test_train_inloop_eval.py:65`
(`test_no_committed_config_declares_eval_so_no_config_hash_moves` → a `[curriculum]` analog),
`test_an_unknown_table_is_still_refused` (:86). `test_train_ckpt.py`: round-trips with/without the new fields.

## 2. `--branch-from <checkpoint>`

### What exists
- LR is a pure function of the step: `LrSchedule.lr/_base_lr/decay_start` (`loop.py:234-275`; rule 4
  of the module docstring :39-41; test `test_train_loop.py:187`). WSD holds `peak` until `decay_start =
  max(warmup, round(T*(1-decay_frac)))` (:270-275); `cooldown_beta2` switches beta2 at `step >=
  decay_start` (:1079-1085). The step counter comes from `meta.step` (:1207).
- `Trainer.resume` (:1193-1209) → `ckpt.require_same_config(loaded.meta.config_resolved,
  self.cfg.resolved())` (`ckpt.py:636-649`; `config_diff` :624-633 unions keys, absent = `<absent>`).
- `TrainConfig.resolved()` (`loop.py:444-464`): n_examples, micro_batch, accum_steps, epochs, seed,
  peak/floor_lr, warmup, clip, wd, betas, eps, ema_decay, tokens_per_example, corpus_id, arm, tier,
  max_nonfinite_streak; `schedule_total_steps` only when ≠ 0; `objective` only when non-empty; P17 keys
  (`_P17_TRAIN_DEFAULTS` :339-343) only when off-default; `derived` = {effective_batch, steps_per_epoch,
  total_steps, [schedule_steps]}. NOT in it: `len_bucket`, `view_id`, `split`, `init_seed_from_run`, `p_tac`.
- `Runner.resume_latest` (`run.py:2357-2399`): `latest_valid` → `trainer.resume` → `handle.resume(step)`
  (deletes index rows above step, sets `_last_step`, `metrics.py:1262-1292`) → `checkpoint_loaded` event.
- CLI (`run.py:2724-2840`): `_run_id_for` (`--run-id` wins; with `--resume` read from `--run-id-file`);
  `cmd_run` (:2747-2819): `--resume` → `resume_latest()`, else `refuse_stale_index()` (:2241-2278); `want =
  args.steps or spec.total_steps - step`.
- Run ids: `build_provenance` (:2054-2079) mints `<tier>-<arm>-<stamp>-<git8>-<cfg8>`; `open_run`
  (`metrics.py:1014-1050`) refuses reopening an id whose `IMMUTABLE_PROVENANCE` (`metrics.py:168-170`)
  changed → a branch needs a NEW run id. `RunProvenance` (`metrics.py:423`) has `notes`, no parent field.
- Overrides: `config.apply_overrides` is strict (`scmd/common/config.py:96-133`); `--set
  optim.schedule_shape=wsd` is refused unless declared in the resolved TOML → branches need a committed
  config `configs/<trunk>-cd<D>.toml` with `include = "<trunk>.toml"` + `[optim]` override.
- `--steps` is relative to the resumed step; under `tools/run_until.py` restart-with-same-argv a relative
  cap overshoots (GAP-RUNS-022, `tools/sweep.py:521-527`) → a branch needs an absolute stop.

### Minimal design
- `ckpt.require_branchable(old, new, *, allowed)` beside `require_same_config`. Allowed:
  `schedule_total_steps`, `derived.schedule_steps`, `schedule_shape`, `decay_frac`, `decay_shape`,
  `cooldown_beta2`; optional: `floor_lr`, `epochs` + `derived.total_steps`, `lr_spread*`. Everything else
  equal.
- LR prefix continuity: refuse unless `branch_sched.lr(k) == trunk_sched.lr(k)` for all k ≤ s (O(s),
  ~0.3M evaluations) and `branch_sched.decay_start >= s` (`== s` for a cooldown). Recipe: `T' = s + D`,
  `decay_frac = D / T'`, `schedule_shape = "wsd"`; assert `round(T'(1−f')) == s`. A cosine trunk fails the
  prefix check (by design).
- `Trainer.branch(stem, allowed)` beside `resume`: `load` → `require_branchable` + prefix → `restore`
  (model, optimizer, EMA, rng) → `restore_objective` → `stream.load_position` → `step = meta.step` →
  `self.lineage = {parent_run_id, parent_step, parent_stem, parent_pt_sha256, parent_config_hash, diff}`
  (+ the parent's lineage for chains). `ckpt.restore` refuses an EMA-decay mismatch (`ckpt.py:587-589`).
- `CheckpointMeta.lineage: dict | None = None` through `ckpt.save` (:425-469) and `Trainer.save`
  (`loop.py:1181-1187`). Optional: store `run_config_resolved` in new checkpoints.
- `Runner.branch_from(stem)` near `run.py:2357`: if the branch's own `ckpt/` has a valid stem →
  `resume_latest()` (idempotent argv under `run_until`/queue); else `trainer.branch(stem)`;
  `handle.resume(s)`; write a `branched_from` event; `branch` in the `start` event. The trunk stem must
  survive pruning (`keep_epochs` pin or `retain = 0`).
- `cmd_run` (:2801-2807): `if args.branch_from: runner.branch_from(Path(args.branch_from))`; `want =
  (args.stop_at_step or spec.total_steps) - step`. `build_parser` (:2822-2840): `--branch-from STEM`,
  `--stop-at-step N` (absolute; 0 = total_steps); refuse `--branch-from` without `--run-id` or with the
  parent's id.
- Queue argv: `[…, -m, scmd.train.run, --config, configs/<trunk>-cd<D>.toml, --run-id, <trunk>-cd<s>,
  --branch-from, <data_root>/runs/<trunk>/ckpt/step_000SSSSS, --stop-at-step, <s+D>, --resume]`.

### Tests
`test_train_ckpt.py:242-257` (drift tests): `require_branchable` allows the six keys and refuses
`peak_lr`/`seed`/`micro_batch`. `test_train_optim_arms.py:42` (`test_wsd_holds_peak_then_decays…`): prefix
continuity and `decay_start == s`. `test_train_loop.py:686` and :796: a branch at s equals a straight run
of the branch config to s+D when decay starts at s. `test_train_run.py:877, :958, :1666/:1705`: a branch
with a new id logs from s+1; same argv re-run resumes the branch.

## 3. `pad_norm = "content"`

### Current code
- `objective.py:99-104`: `PAD_NORMS = ("base", "weighted")`; comment: base keeps `denom = Σ base_w`
  (direction not scale; pre-clip norm unchanged); weighted divides by the reweighted sum (at pad_weight
  0.1 shrinks the denominator ~5× and re-enables clipping — "a silent learning-rate change").
- Classes (:115-119): CONTENT 0, POINTER 1, EOS 2, TAIL 3; `position_classes` (:355-371).
- `score_positions` (:555-591): `t_pos` (:570); `weights = schedule.weight(t_pos)` = 1/t under LINEAR
  (`noise.py:163-170`) for `inv_t` (:580-581), 1 for `flat`, `cart_weights` for `cart`, × `row_scale`
  under `p_block` (:571-579) → `ScoredPositions.base_weights`. `class_weights` (:593-598): `pad_weight` on
  TAIL, 1 elsewhere.
- `fold` (:600-609): `if not reweighted: _terms_from_positions(losses, base_weights, …)`; else `cw =
  class_weights; loss_w = base_w*cw; denom_w = base_w if pad_norm=="base" else loss_w`.
- `_terms_from_positions` (:187-222): `terms = losses*weights`, `loss_sum = terms.sum()`, `denom =
  float(dw.double().sum())`; per-bucket `denoms` use `dw` (:203-217). `reweighted` (:541-545) iff
  `t_weight != inv_t` or `pad_weight != 1` or `pad_norm != base`.
- Clipping on the step gradient after `grad *= 1/Σdenom` (`loop.py:1024-1078`, `clip_grads_` :867-891).
- Validation: `objective.py:453-454`, `run.py:764-765`; AR refusal `run.py:805-810`. Other copies of the
  rule: `scmd/eval/graddiag.py:97,120,132`, `tools/p17_rules.py:116-122`, `tools/sweep.py:445`.

### Proposal (variant A, exact and additive)
```python
PAD_NORMS = ("base", "weighted", "content")
cw = self.class_weights(s.classes, s.losses.dtype); loss_w = s.base_weights * cw
if self.pad_norm == "content":
    keep = (s.classes == CLASS_CONTENT) | (s.classes == CLASS_POINTER)   # EOS: decide, document
    denom_w = torch.where(keep, s.base_weights, torch.zeros_like(s.base_weights))
elif self.pad_norm == "base": denom_w = s.base_weights
else: denom_w = loss_w
```
Loss = Σ_all cw·(1/t)·CE / Σ_{content+pointer}(1/t); gradient on content positions no longer depends on
padding; passes the split-batch identity (`test_model_objective.py:163`). Variant B (tail normalised by
its own Σ) is not exact under accumulation (one denominator per step, `loop.py:1022-1028`) — if wanted,
pre-draw corruptions or fold per micro-batch like `ptr_aux` (:617-623) and DISCLOSE the approximation.

Hazards: a micro-batch with masked tail but no masked content → `denom = 0` with `n_masked > 0`;
`MicroLoss.check` raises (`loop.py:715-719`), `_empty_micro` (:780-784) exempts only `n_masked == 0` →
accept `denom == 0` with finite `loss_sum` (still backward, still add); step-level `acc.denom <= 0` guard
at :1012 covers all-empty. CLIPPING: content is 11–12% of the base denominator → loss and pre-clip gradient
grow ~7×; at `clip_norm = 1.0` clipping fires on most steps → pre-register either a `clip_norm` scaled by
the measured median `D_base/D_content` or a `graddiag` measurement first (add a `content` `Scheme`,
`graddiag.py:82-133`). The logged `loss`/`loss_by_t` change meaning; R8 thresholds on `grad_norm_preclip`
shift. In-loop eval is unaffected (default `MdlmObjective`, `inloop.py:115-119`).

Tests: `tests/unit/test_objective_pad_eos.py` (add `test_content_norm_divides_by_content_and_pointer_weight_only`
modelled on :161/:175; keep :82/:94 green; extend :195); `test_model_objective.py:163` under `content`,
:212 for the tail-only case (fixture `FixedLogits` :70); `test_train_objective_knobs.py:79-89`;
`test_train_ar_v5e.py:106`; `test_measure_grad_diagnostics.py:83`; golden `tests/fixtures/flat_inert_golden.json`
(`test_flat_inert.py`) must not move.

## 4. In-loop eval with five named slices

### Today
- `InLoopEval.build` (`scmd/eval/inloop.py:87-153`): `heldout_design(decls, assignment, arm, m=draws,
  epoch=0, run_seed=seed, limit, limit_seed, micro_batch, shard, corpus_id, splits=splits)` (:99-111);
  objective `MdlmObjective(p_tac, seed=run seed, eos_terminator)` default weights (:115-119); batches on
  the CPU at the design epoch via `set_heldout_epoch` (:126-149); corruptions per chunk: one draw per
  t-grid midpoint + one t=1 draw for pointer metrics (:137-144).
- The v5e path is `run.py:2615-2630`: `doc = source.splits_doc`; refuses unless `set(spec.split_names)
  == set(doc["splits"])`; `decls = [str(c) for c in shard.const]`, `assignment = doc["assignment_by_id"]`.
- `heldout_design` (`heldout.py:249-316`): train = `split_indices(side="train", splits=SPLITS)`; per split
  = test-side rows; population = union of test sides; leak check; `limit` (:290-291) is a uniform sample of
  the UNION (no per-split quota); chunks grouped by membership class and cut at `micro_batch` (:295-302);
  t-grid `t_midpoints(m_eff, LINEAR.t_min, t_max)` (:234-246, :305-314); AR forces m=1.
- `EvalDesign` (:116-231): generic over split names; `design_sha` hashes rows, chunks, t_grid, epoch,
  run_seed, arm, shard, corpus_id, v=1 (not split names). `Scored` (:319-356); `aggregate` (:368-394)
  ratio of sums over `chunks_in(pop)`, raises on an empty population (:371-372).
- `score` (:156-229): EMA weights, eval mode, no_grad, bf16 on CUDA; per (chunk, draw) `score_positions`
  → `fold` → `sc.add` + `_add_classes` (union-level); `populations` = aggregate over UNION + each split
  (:215-216); `classes` = `_class_rows` (:326-337). `rows()` (:249-265): `heldout_loss` (union) and
  `heldout_loss/<split>` with n = n_rows; class metrics (`CLASS_METRICS` :58-59) and t=1 pointer metrics
  (:63-64) UNION ONLY.
- Logging (`Runner._maybe_eval`, `run.py:2280-2309`): `handle.log_eval(name, value, step, n, estimator,
  extra={design_sha, in_loop})`; `heldout_eval` event; any exception → `eval_failed` and the evaluator is
  dropped for the rest of the run.

### What blocks five slices
(a) `split_indices` refuses unknown names (`splits.py:1186-1188`) → `known=` parameter or compute sides
from `assignment_by_id` in `heldout_design`; (b) `EvalKey` refuses `heldout_loss/<new>` (`metrics.py:654-658`)
→ becomes `eval_failed` silently → admit `V6_SLICES`; (c) `RunSpec.check` (`run.py:703`); (d) `run.py:2622`
requires train split set == eval split set; (e) `limit` is union-level → add `limit_per_split` (stratified)
or the trigger slice may be empty; (f) five overlapping splits → up to 31 membership classes (fine); (g) the
per-slice content loss does not exist → accumulate `_add_classes` per chunk, aggregate per population via
`design.chunks_in(p)`, emit `heldout_content_loss/<pop>` (and `heldout_contentonly_loss`, class 0 only, for
parity with the training review). Bump `design_sha` to v=2 to include slice names.

### What `heldout_content_loss` is
Over the union, all chunks and the m t-grid draws (t=1 excluded), masked positions of class ∈ {CONTENT,
POINTER}: `Σ (1/t_j)·CE / Σ (1/t_j)` in float64 — a ratio of sums, weights always `inv_t`. The
2026-10-18 review's `content_loss_per_content_weight` is CLASS_CONTENT only, random t per example (seed
20261004), the fixture population, micro 16, no autocast — same form, different statistic (expect the
in-loop number ≈ +0.1 nats above the review's at the same checkpoint).

### Checkpoint policy facts
`keep_epochs`: `tuple[int,...]` of 1-based epochs (`run.py:553`, parse :668-669; `"all"` NOT possible —
`int('a')` raises bare ValueError); each must be in `[1, epochs]` and a checkpoint step (:735-745) →
`keep_steps` (:747-751). `pin_first` (:494) exempts the earliest N on disk (`ckpt.prune`, :666-687).
**`retain = 0` keeps everything** (`doomed = [...] if keep_last else []`, `ckpt.py:683`), nothing validates
it. `run.init_seed_from_run` (`run.py:174,194,517,675-676`; `build_model(..., init_seed=spec.seed)`
:2447-2451); in `config_hash` but NOT in `MATCHED_FIELDS`/`TrainConfig.resolved()`.

### Tests
`tests/unit/test_eval_heldout.py` (:85, :177, :146 + five-slice and stratified-limit cases);
`tests/unit/test_train_v5e.py:636-681` (extend the `build_view` fixture's `splits.json` :106-110 to five
splits); `tests/unit/test_train_inloop_eval.py:135` (measure tier; asserts `names[:4]` order and the
class-metric set); `tests/unit/test_train_metrics.py` (`EvalKey` slice grammar).

## Test entry points, runtime, CPU smoke
`SCMD_TIERS` default `unit,cpu`; budgets unit 90 s, cpu 300 s, gpu 480 s (`conftest.py:76-83`); `make
test-fast` (unit), `make test` (unit,cpu). Narrow: `SCMD_TIERS=unit,cpu python -m pytest -q -p
no:cacheprovider tests/unit/test_train_loop.py …`. `pytest_sessionfinish` writes `reports/_raw/<stamp>-
<host>.json` (gitignored). Counts: test_train_loop 45 (2 cpu_int, 3 gpu), test_train_ckpt 22, test_train_run
74 (12 cpu_int, 3 gpu), test_train_inloop_eval 12 (1 measure), test_train_v5e 49, test_train_optional_schema
17, test_train_objective_knobs 8, test_model_objective 29 (5 cpu_int, 2 gpu), test_objective_pad_eos 15,
test_eval_heldout 11, test_flat_inert 3 (golden). CPU smoke on a real view: `tools/smoke/tree_micro.py
--path flat` (`configs/micro-v5e-blockar.toml`; throwaway `smokebox` host symlinking the real view,
`--subset 256`, A/B SIGKILL + bitwise resume, draws; add `--no-lean`); launch `systemd-run --user --scope
--slice=treetrain.slice -- env … CUDA_VISIBLE_DEVICES= ~/miniconda3/envs/scmd/bin/python
tools/smoke/tree_micro.py --path flat`. Manual: `python -m scmd.train.run --config configs/micro-v5e.toml
--set run.device=cpu --set perf.compile_model=false --set perf.flex_cross_attention=false --set
optim.warmup_steps=10 --steps N` (flex refused on CPU, `run.py:2460-2475`). `[eval]` is refused on the
synthetic source (`run.py:2603-2607`).
