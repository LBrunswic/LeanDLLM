import Core.Core
/-!
# Store — the metric store, checkpoints and draws, as plain records

What a gen-1 run leaves on disk, as Lean data: the metric store's rows (`step_metric`, `eval_metric`, `run`,
`comparison`), a checkpoint's `<stem>.meta.json`, a draw's `draws.jsonl` line and a verdict's `verdicts.jsonl`
line. Each structure mirrors one Python record field for field; `Store/Observable.lean` parses them from bytes.

The store itself is an external too. Its truth is the per-run JSONL journal (append-only); the SQLite file is an
index rebuilt from it (`scmd/train/metrics.py` `reindex`, `_replay_run`). The model here is that replay: a query's
answer is a function of the journal (`replaySteps`), and the link says the SQLite index answers what the replay does.
A second surface of the same index reads a run row's `tokenizer_id` (`RunQuery`, `RunProvenanceLink`), predicted from
the LAUNCH's `data.tokenizer` key by `tokenizer_identity` rather than from the journal, so provenance drift refutes.

Floating-point fields are Lean `Float`, the IEEE binary64 the Python writes. No Mathlib, no `import Lean`.

Sources: `scmd/train/metrics.py` (`47b70ba`), `scmd/train/ckpt.py`, `scmd/eval/v5e_draw.py`,
`scmd/lean/v5e_verify.py`; lines cited per declaration.
-/

namespace Scmd.Store

/-! ## The metric store's rows — `scmd/train/metrics.py:140,176-193,790-875` -/

/-- @mirror scmd.train.metrics.N_T_BUCKETS — the `loss_t0..9` columns. -/
def nTBuckets : Nat := 10

/-- src: `scmd/train/metrics.py:176-193` (`_STEP_COLUMNS`) — the wide table's columns, in order. -/
def stepColumns : List String :=
  ["run_id", "step", "epoch", "wall_s", "loss"] ++ (List.range nTBuckets).map (s!"loss_t{·}") ++
    ["grad_norm_preclip", "grad_norm_postclip", "lr", "mfu", "tokens", "tok_per_s", "step_ms",
     "vram_peak_gb", "ptr_frac_pred", "ptr_frac_gold"]

theorem stepColumns_length : stepColumns.length = 25 := by decide

/-- src: `scmd/train/metrics.py:198-200` (`RECORD_KINDS`) — the kinds of a run's JSONL. -/
def recordKinds : List String := ["header", "run", "step", "eval", "event", "resume", "status", "heartbeat"]
/-- src: `scmd/train/metrics.py:202` (`JOURNAL_KINDS`) — the kinds of the global journal. -/
def journalKinds : List String := ["header", "comparison", "decision", "lease"]

/-- One optimiser step. src: `scmd/train/metrics.py:507-529` (`StepRow`) and `176-193` (its columns). `tokens` is a
`Float`: the Python types it `int` and the column `INTEGER NOT NULL`, but a gen-1 micro-v6 run writes
`44374.888…` (a mean over accumulation micro-batches) to its JSONL. -/
structure StepRow where
  step : Nat
  epoch : Nat
  wallS : Float
  loss : Float
  lossByT : List (Option Float)
  gradNormPreclip : Float
  lr : Float
  mfu : Float
  tokens : Float
  stepMs : Float
  gradNormPostclip : Option Float := none
  tokPerS : Option Float := none
  vramPeakGb : Option Float := none
  ptrFracPred : Option Float := none
  ptrFracGold : Option Float := none
  deriving Repr, BEq, Inhabited

/-- src: `scmd/train/metrics.py:531-568` (`StepRow.check`) — the row is written only if: ten loss buckets, every
present float finite, a non-negative pre-clip norm, `0 ≤ mfu ≤ 1`, and a post-clip norm equal to
`min(preclip, clip)` within `1e-6 · max(1, |want|)`. (Step, epoch and tokens are counts: `Nat` here, and the
`Float` `tokens` must be non-negative.) -/
def StepRow.valid (r : StepRow) (clip : Option Float) : Bool :=
  let fin (x : Float) := x.isFinite
  r.lossByT.length == nTBuckets &&
    r.lossByT.all (fun o => o.all fin) &&
    [r.wallS, r.loss, r.gradNormPreclip, r.lr, r.mfu, r.stepMs].all fin &&
    [r.gradNormPostclip, r.tokPerS, r.vramPeakGb, r.ptrFracPred, r.ptrFracGold].all (·.all fin) &&
    r.tokens ≥ 0 && r.gradNormPreclip ≥ 0 && r.mfu ≤ 1 && r.mfu ≥ 0 &&
    (match r.gradNormPostclip, clip with
     | some post, some c =>
       let want := min r.gradNormPreclip c
       (post - want).abs ≤ 1e-6 * max 1 want.abs
     | _, _ => true)

/-- One eval value at the step of the checkpoint it scored. src: `scmd/train/metrics.py:822-835` (`eval_metric`)
and `1146-1185` (`log_eval`'s record: `extra` is a JSON object, stored as `extra_json`). -/
structure EvalRow where
  step : Nat
  name : String
  metric : String
  split : String := ""
  ablation : String := ""
  value : Float
  n : Option Nat := none
  estimator : String := ""
  «at» : String
  extraJson : String := "{}"
  deriving Repr, BEq, Inhabited

/-- src: `scmd/train/metrics.py:795` — `run.status`'s CHECK constraint. -/
inductive RunStatus | running | finished | failed | killed
  deriving DecidableEq, Repr, Inhabited

def RunStatus.ofName? : String → Option RunStatus
  | "running" => some .running | "finished" => some .finished | "failed" => some .failed
  | "killed" => some .killed | _ => none

/-- A run's identity and provenance. src: `scmd/train/metrics.py:792-813` (`run`). -/
structure RunRow where
  runId : String
  arm : String
  tier : String
  status : RunStatus
  isGate : Bool
  corpusId : String
  configHash : String
  tokenizerId : String
  shardManifestSha : String
  gitSha : String
  gitDirty : Bool
  host : String
  pid : Nat := 0
  gpuName : String := ""
  clipNorm : Float
  nParams : Nat := 0
  createdAt : String
  heartbeatAt : Option String := none
  finishedAt : Option String := none
  notes : String := ""
  deriving Repr, BEq, Inhabited

/-- src: `scmd/train/metrics.py:160-163` (`REQUIRED_PROVENANCE`). -/
def requiredProvenance : List String :=
  ["run_id", "arm", "tier", "corpus_id", "config_hash", "tokenizer_id", "shard_manifest_sha", "git_sha", "host"]

/-- src: `scmd/train/metrics.py:169-171` (`IMMUTABLE_PROVENANCE`): reopening a run whose identity moved is refused. -/
def immutableProvenance : List String :=
  ["arm", "tier", "corpus_id", "config_hash", "tokenizer_id", "shard_manifest_sha", "clip_norm"]

/-- The provenance the store refuses to see move, as a tuple. -/
def RunRow.identity (r : RunRow) : String × String × String × String × String × String × Float :=
  (r.arm, r.tier, r.corpusId, r.configHash, r.tokenizerId, r.shardManifestSha, r.clipNorm)

/-- src: `scmd/train/metrics.py:861-862` — `comparison.verdict`'s CHECK constraint. -/
inductive ComparisonVerdict | undecided | aWins | bWins | inconclusive
  deriving DecidableEq, Repr, Inhabited

def ComparisonVerdict.ofName? : String → Option ComparisonVerdict
  | "undecided" => some .undecided | "a_wins" => some .aWins | "b_wins" => some .bWins
  | "inconclusive" => some .inconclusive | _ => none

/-- A pre-registered comparison. src: `scmd/train/metrics.py:852-865` (`comparison`). -/
structure Comparison where
  name : String
  armA : String
  armB : String
  metric : String
  ruleJson : String
  ruleSha : String
  declaredAt : String
  declaredGitSha : String
  verdict : ComparisonVerdict := .undecided
  decidedAt : Option String := none
  evidenceJson : String := "{}"
  deriving Repr, BEq, Inhabited

/-! ## Checkpoints — `scmd/train/ckpt.py:93-105,272-345` -/

/-- @mirror scmd.train.ckpt.CKPT_SCHEMA -/
def ckptSchema : Nat := 1
/-- @mirror scmd.train.ckpt.PT_SUFFIX -/
def ptSuffix : String := ".pt"
/-- @mirror scmd.train.ckpt.META_SUFFIX -/
def metaSuffix : String := ".meta.json"
/-- @mirror scmd.train.ckpt.DONE_SUFFIX -/
def doneSuffix : String := ".done"

/-- Where the run was in the stream. src: `scmd/train/ckpt.py:272-304` (`DataPosition`). -/
structure DataPosition where
  epoch : Nat
  epochSeed : Nat
  samplerIndexSha256 : String
  cursor : Nat := 0
  examplesSeen : Nat := 0
  phase : Option Nat := none
  deriving DecidableEq, Repr, Inhabited

/-- The fields of `<stem>.meta.json` the surface reads. src: `scmd/train/ckpt.py:310-345` (`CheckpointMeta`). The
RNG snapshot, the resolved config and the optimiser's groups are kept as their JSON text (`rng`, `configResolved`):
the surface compares them, it does not interpret them. -/
structure CheckpointMeta where
  schema : Nat
  step : Nat
  epoch : Nat
  lr : Float
  ptSha256 : String
  dataPosition : DataPosition
  configHash : String
  emaDecay : Option Float := none
  emaNUpdates : Option Nat := none
  runId : String := ""
  gitSha : String := ""
  gitDirty : Bool := false
  host : String := ""
  torchVersion : String := ""
  nParams : Nat := 0
  createdAt : String := ""
  rng : String := "{}"
  configResolved : String := "{}"
  deriving Repr, BEq, Inhabited

/-- src: `scmd/train/ckpt.py:396-428` (`validate`) — the meta's half of a checkpoint's validity: the `.done` marker
carries the sha256 the meta records for the `.pt`, and the meta's schema is not NEWER than this reader's
(`int(meta.get("schema", -1)) > CKPT_SCHEMA` raises, so every schema `≤ 1` is accepted, 0 included; an absent
schema is Python's `-1`, which the parser reads as `0`, accepted alike). (`validate` also hashes the `.pt` itself;
`validWithPt` takes that hash.) -/
def CheckpointMeta.validWith (m : CheckpointMeta) (doneText : String) : Bool :=
  decide (m.schema ≤ ckptSchema) && doneText.trimAscii.toString == m.ptSha256

/-- All of `validate`: the `.pt` hashes to `ptSha`, the `.done` marker says so (`want != got` raises), the meta
describes that `.pt` (`meta.pt_sha256 != got` raises), and the schema is not newer. src: `scmd/train/ckpt.py:414-428`. -/
def CheckpointMeta.validWithPt (m : CheckpointMeta) (doneText ptSha : String) : Bool :=
  doneText.trimAscii.toString == ptSha && m.ptSha256 == ptSha && decide (m.schema ≤ ckptSchema)

/-- The full check implies the meta's half. -/
theorem CheckpointMeta.validWithPt_validWith (m : CheckpointMeta) (d p : String)
    (h : m.validWithPt d p = true) : m.validWith d = true := by
  simp only [CheckpointMeta.validWithPt, CheckpointMeta.validWith, Bool.and_eq_true, beq_iff_eq,
    decide_eq_true_eq] at h ⊢
  exact ⟨h.2, h.1.1.trans h.1.2.symm⟩

/-- Schema 0 is accepted: the reader refuses only a NEWER schema. -/
theorem CheckpointMeta.schema_zero_ok (m : CheckpointMeta) (h : m.schema = 0) (d : String)
    (hd : d.trimAscii.toString = m.ptSha256) : m.validWith d = true := by
  simp only [CheckpointMeta.validWith, h, ckptSchema, Nat.zero_le, decide_true, Bool.true_and, beq_iff_eq]
  exact hd

/-! ## Draws and verdicts — `scmd/eval/v5e_draw.py:50,272-286`, `scmd/lean/v5e_verify.py:434-458` -/

/-- @mirror scmd.eval.v5e_draw.FORMAT -/
def drawsFormat : String := "scmd-v5e-draws/1"

/-- One drawn candidate. src: `scmd/eval/v5e_draw.py:272-286` — `n_real` counts non-pad ids before `<eos>`,
`n_ptr` those `≥ V_out`, `n_core` those in `[V_tok, V_out)`; `text`/`proof_sha` are null exactly when
`decode_error` is set. -/
structure DrawRecord where
  target : String
  row : Nat
  c : Nat
  draw : Nat
  nReal : Nat
  nPtr : Nat
  nCore : Nat
  text : Option String
  proofSha : Option String
  decodeError : Option String
  /-- a control draw with nothing to corrupt (`"excluded": "no_pointer_to_move"`, `v5e_cli.py:37,599-603`): skipped by
  `load_controls` (`v5e_cli.py:1095-1097`), never scored. `none` on every headline draw. -/
  excluded : Option String := none
  /-- a code-tree draw's `tree_status` (`v5e_draw.tree_record`; `"ok"` for a tree the sampler completed), `none` on a
  text draw. `require_text_layer` refuses an `ok` tree record with neither a text nor a `decode_error`
  (`scmd/eval/v5e_score.py:112-115`). -/
  treeStatus : Option String := none
  /-- ruling #20 (`scmd/eval/v5e_draw.py:483` [wp-o] `base_fields` on a flat record, `:508` `tree_record` on a
  code-tree record — both at `v6/wp-o-s50pkg @ 590cf20`): the BASE the draw was made under — `slot_consts` (pointer
  `V_out + j`'s constant) and `base` (`base_digest(c, slots, the arm's whole core)`, `v5e_verify.py:215`, the verdict
  key's third part, which the scorer looks the draw up by, `verdict_of`, `v5e_score.py:138`); `none` on a record
  written before the ruling, and on a tree record without slots. -/
  slotConsts : Option (List Nat) := none
  base : Option String := none
  deriving DecidableEq, Repr, Inhabited

/-- A draw is well formed: decoded (text and sha, no error) or not (error, no text, no sha), and its counts
nested. -/
def DrawRecord.wellFormed (d : DrawRecord) : Bool :=
  (match d.text, d.proofSha, d.decodeError with
   | some _, some _, none => true
   | none, none, some _ => true
   | _, _, _ => false) && d.nPtr + d.nCore ≤ d.nReal

/-- One distinct (target, text) verdict line of `verdicts.jsonl`. src: `scmd/lean/v5e_verify.py:434-458`
(`Checked.as_dict`). `verdict` is a `Scmd.Verify.Verdict` name; kept as text so this file imports no verifier. -/
structure VerdictRecord where
  target : String
  const : Nat
  module : String
  proofSha : String
  verdict : String
  reason : String
  status : Option String
  /-- `rewrite.kind` when a dense-name inversion ran on the text (`--dense-names derive`), else `none`
  (`v5e_verify.py:452-453`). -/
  rewriteKind : Option String := none
  /-- ruling #20 (`scmd/lean/v5e_verify.py:697` [wp-o] `Checked.as_dict`, `v6/wp-o-s50pkg @ 590cf20`): the BASE digest the verdict is of (`none`: no citation check, the old
  shape), the constants the proof text denotes (`none`: Lean was not reached, or the oracle refused it), and the
  first `CITES_OUTSIDE_MAX = 8` of them outside BASE. -/
  base : Option String := none
  cites : Option (List String) := none
  citesOutside : Option (List String) := none
  deriving DecidableEq, Repr, Inhabited

/-! ## The store as an external: the journal and its index -/

/-- The two records that update the run row in place. src: `scmd/train/metrics.py:1239-1259` (`finish_run`,
`_apply_status`: `UPDATE run SET status=?, finished_at=?`) and `1224-1237` (`heartbeat`, `_apply_heartbeat`:
`UPDATE run SET heartbeat_at=?`). -/
inductive RunUpdate
  | status (s : RunStatus) («at» : String)
  | heartbeat («at» : String)
  deriving Repr, Inhabited

/-- One record of a run's JSONL, as `_replay_run` dispatches it (`scmd/train/metrics.py:1730-1758`). -/
inductive Record
  | header (schema : Nat)
  | run (r : RunRow)
  | step (r : StepRow)
  | eval (r : EvalRow)
  | resume (atStep : Nat)
  /-- `status` and `heartbeat`: the run row's in-place updates. -/
  | status (u : RunUpdate)
  /-- `event`: kept by kind, not interpreted here. -/
  | other (kind : String)
  deriving Repr, Inhabited

/-- src: `scmd/train/metrics.py:1137-1144` (`_apply_step`) and `1278-1283` (`_apply_resume`) — the step rows the
index holds after replaying a run's records: a step appends, a resume at `s` deletes every step `> s`. This is the
replay of a WELL-FORMED journal: a duplicate step is not refused here (`replayStepsChecked` refuses it). -/
def replaySteps : List Record → List StepRow → List StepRow
  | [], acc => acc
  | .step r :: t, acc => replaySteps t (acc ++ [r])
  | .resume s :: t, acc => replaySteps t (acc.filter (·.step ≤ s))
  | _ :: t, acc => replaySteps t acc

/-- The eval rows after replay: an eval appends, a resume at `s` deletes every eval `> s` (`_apply_resume`). -/
def replayEvals : List Record → List EvalRow → List EvalRow
  | [], acc => acc
  | .eval r :: t, acc => replayEvals t (acc ++ [r])
  | .resume s :: t, acc => replayEvals t (acc.filter (·.step ≤ s))
  | _ :: t, acc => replayEvals t acc

/-- The replay as the index runs it: a step whose number is already in the index is REFUSED (`_apply_step` raises
`AppendOnly` on the primary key `(run_id, step)`, `scmd/train/metrics.py:1137-1144`), and the rebuild fails:
`none`. -/
def replayStepsChecked : List Record → List StepRow → Option (List StepRow)
  | [], acc => some acc
  | .step r :: t, acc => if acc.any (·.step == r.step) then none else replayStepsChecked t (acc ++ [r])
  | .resume s :: t, acc => replayStepsChecked t (acc.filter (·.step ≤ s))
  | _ :: t, acc => replayStepsChecked t acc

/-- The eval replay with `eval_metric`'s primary key `(run_id, step, name)` enforced (`_apply_eval`'s `INSERT`
raises on a duplicate, `scmd/train/metrics.py:1186-1199`). -/
def replayEvalsChecked : List Record → List EvalRow → Option (List EvalRow)
  | [], acc => some acc
  | .eval r :: t, acc =>
    if acc.any (fun e => e.step == r.step && e.name == r.name) then none else replayEvalsChecked t (acc ++ [r])
  | .resume s :: t, acc => replayEvalsChecked t (acc.filter (·.step ≤ s))
  | _ :: t, acc => replayEvalsChecked t acc

/-- Where the checked replay succeeds it is the replay. -/
theorem replayStepsChecked_eq (j : List Record) (acc rs : List StepRow) (h : replayStepsChecked j acc = some rs) :
    rs = replaySteps j acc := by
  induction j generalizing acc with
  | nil => simp only [replayStepsChecked, Option.some.injEq] at h; exact h.symm
  | cons x t ih =>
    cases x with
    | step r =>
      simp only [replayStepsChecked] at h
      split at h
      · cases h
      · exact ih _ h
    | resume s => exact ih _ h
    | header _ | run _ | eval _ | status _ | other _ => exact ih _ h

theorem replayEvalsChecked_eq (j : List Record) (acc rs : List EvalRow) (h : replayEvalsChecked j acc = some rs) :
    rs = replayEvals j acc := by
  induction j generalizing acc with
  | nil => simp only [replayEvalsChecked, Option.some.injEq] at h; exact h.symm
  | cons x t ih =>
    cases x with
    | eval r =>
      simp only [replayEvalsChecked] at h
      split at h
      · cases h
      · exact ih _ h
    | resume s => exact ih _ h
    | header _ | run _ | step _ | status _ | other _ => exact ih _ h

/-- src: `scmd/train/metrics.py:1055-1074` (`_apply_run`), `1253-1259` (`_apply_status`), `1233-1237`
(`_apply_heartbeat`) — the run row after replay.
* The first `run` record INSERTs the row `running`, `heartbeat_at` and `finished_at` NULL.
* A later `run` record is a REOPEN: `UPDATE run SET status='running', finished_at=NULL, pid=?, host=?,
  gpu_name=?` — the identity fields (`git_sha`, `git_dirty`, `is_gate`, `created_at`, `n_params`, `notes`, …)
  stay the FIRST record's (`open_run` already refused a drift in the immutable ones).
* A `status` record sets `status` and `finished_at := at`; a `heartbeat` sets `heartbeat_at := at`. -/
def replayRun : List Record → Option RunRow → Option RunRow
  | [], acc => acc
  | .run r :: t, none => replayRun t (some { r with status := .running, heartbeatAt := none, finishedAt := none })
  | .run r :: t, some old =>
    replayRun t (some { old with status := .running, finishedAt := none, pid := r.pid, host := r.host,
                                 gpuName := r.gpuName })
  | .status (.status st a) :: t, acc => replayRun t (acc.map ({ · with status := st, finishedAt := some a }))
  | .status (.heartbeat a) :: t, acc => replayRun t (acc.map ({ · with heartbeatAt := some a }))
  | _ :: t, acc => replayRun t acc

/-- A reopen never moves the identity: after any records, the row's `git_sha`, `created_at`, `n_params` and
`notes` are the first `run` record's. -/
theorem replayRun_identity (j : List Record) (r0 : RunRow) :
    ∃ r, replayRun j (some r0) = some r ∧ r.gitSha = r0.gitSha ∧ r.createdAt = r0.createdAt ∧
      r.nParams = r0.nParams ∧ r.notes = r0.notes ∧ r.isGate = r0.isGate ∧ r.gitDirty = r0.gitDirty := by
  induction j generalizing r0 with
  | nil => exact ⟨r0, rfl, rfl, rfl, rfl, rfl, rfl, rfl⟩
  | cons x t ih =>
    cases x with
    | run r =>
      let r1 : RunRow := { r0 with status := .running, finishedAt := none, pid := r.pid, host := r.host, gpuName := r.gpuName }
      obtain ⟨r', h, h1, h2, h3, h4, h5, h6⟩ := ih r1
      exact ⟨r', h, h1, h2, h3, h4, h5, h6⟩
    | status u =>
      cases u with
      | status st a =>
        obtain ⟨r', h, h1, h2, h3, h4, h5, h6⟩ := ih { r0 with status := st, finishedAt := some a }
        exact ⟨r', h, h1, h2, h3, h4, h5, h6⟩
      | heartbeat a =>
        obtain ⟨r', h, h1, h2, h3, h4, h5, h6⟩ := ih { r0 with heartbeatAt := some a }
        exact ⟨r', h, h1, h2, h3, h4, h5, h6⟩
    | header _ | step _ | eval _ | resume _ | other _ => exact ih r0

theorem replaySteps_append (a b : List Record) (acc : List StepRow) :
    replaySteps (a ++ b) acc = replaySteps b (replaySteps a acc) := by
  induction a generalizing acc with
  | nil => rfl
  | cons x t ih => cases x <;> simp [replaySteps, ih]

/-- **A resume bounds the curve.** After a resume at `s`, no step row of the index lies past `s`. -/
theorem replaySteps_resume (j : List Record) (acc : List StepRow) (s : Nat) :
    ∀ r ∈ replaySteps (j ++ [.resume s]) acc, r.step ≤ s := by
  intro r hr
  rw [replaySteps_append] at hr
  simp only [replaySteps, List.mem_filter, decide_eq_true_eq] at hr
  exact hr.2

/-! ### The run row's `tokenizer_id` — `scmd/train/run.py:2290-2307` (`tokenizer_identity`) -/

/-- @mirror the committed DEFAULT cst2k artifact's `tokenizer_id` (`scmd/tok/artifacts/cst2k/CARD.json`, the v5e
cst2k; `repo_cst2k_id()` re-derives it from the files, `e0e67e4c…`, executed at `47b70ba` on 2026-10-24). -/
def cst2kDefaultArtifactId : String := "e0e67e4c7047112ce8df5a546e83afadb7b5ab041bd1a90e9cd1e30f52315b5d"

/-- The recorded spelling `<key>:<sha16>`: the key and the first 16 hex digits of the id. -/
def recordedTokenizerId (key id : String) : String := key ++ ":" ++ String.ofList (id.toList.take 16)

/-- `tokenizer_identity(spec)`: what `run_provenance` writes as the run row's `tokenizer_id`, from the launch's
`data.tokenizer` KEY alone. For `cst2k` it is `repo_cst2k_id()` called with NO artifact, i.e. the committed DEFAULT
artifact's id — whatever `[tokenizer] artifact` the launch's view names (`scmd/train/v5e.py:180-205`,
`cst2k_artifact_dir(None) = DEFAULT_DIR`). An HF key's identity is the sha256 of its artifact file, not computed
here: `none`. src: scmd/train/run.py:2290-2307, :2412 -/
def tokenizerIdentity (key : String) : Option String :=
  if key == "cst2k" then some (recordedTokenizerId "cst2k" cst2kDefaultArtifactId) else none

theorem tokenizerIdentity_cst2k :
    tokenizerIdentity "cst2k" = some "cst2k:e0e67e4c7047112c" := by decide

/-- A query of the store. -/
inductive Query
  | steps (runId : String)
  | evals (runId : String)
  deriving DecidableEq, Repr, Inhabited

/-- An answer: the rows, in the index's order. -/
inductive Answer
  | steps (rs : List StepRow)
  | evals (rs : List EvalRow)
  deriving Repr, Inhabited

/-- The store surface: a query in, rows out. -/
abbrev surface : Core.Surface := { Input := Query, Obs := Answer }

/-! ### What the actuator sends: one `sqlite3` invocation per query

The query is sent to the SQLite INDEX (`metrics.sqlite3`), opened read-only and `immutable=1` so nothing is written
beside the store, and the answer is one JSON envelope `{"query": "steps"|"evals", "run_id": …, "rows": [...]}` that
SQLite itself builds (`json_object`/`json_group_array`), so the bytes that come back name the query they answer, an
empty answer included. Reals are printed `%!.17g` (SQLite's own JSON rendering keeps 15 digits and its plain
`%.17g` 16, neither of which round-trips a binary64; the `!` flag computes all 17). The observable (`Scmd.Store.Observable.observable`) reads exactly these bytes. -/

/-- A SQL string literal (`'` doubled). -/
def sqlQuote (s : String) : String := "'" ++ s.replace "'" "''" ++ "'"

/-- A REAL column as a JSON number that round-trips (`NULL` stays `null`). -/
def sqlReal (col : String) : String :=
  s!"CASE WHEN {col} IS NULL THEN NULL ELSE json(printf('%!.17g', {col})) END"

/-- The step row object, keyed as the JSONL `step` record is (`StepRow.as_record`, `metrics.py:1133`). Columns as
`_STEP_COLUMNS` (`scmd/train/metrics.py:176-193`). -/
def stepRowSql : String :=
  "json_object('step',step,'epoch',epoch,'wall_s'," ++ sqlReal "wall_s" ++ ",'loss'," ++ sqlReal "loss" ++
  ",'loss_by_t',json_array(" ++ ",".intercalate ((List.range nTBuckets).map (fun k => sqlReal s!"loss_t{k}")) ++
  "),'grad_norm_preclip'," ++ sqlReal "grad_norm_preclip" ++ ",'grad_norm_postclip'," ++
  sqlReal "grad_norm_postclip" ++ ",'lr'," ++ sqlReal "lr" ++ ",'mfu'," ++ sqlReal "mfu" ++ ",'tokens'," ++
  sqlReal "tokens" ++ ",'tok_per_s'," ++ sqlReal "tok_per_s" ++ ",'step_ms'," ++ sqlReal "step_ms" ++
  ",'vram_peak_gb'," ++ sqlReal "vram_peak_gb" ++ ",'ptr_frac_pred'," ++ sqlReal "ptr_frac_pred" ++
  ",'ptr_frac_gold'," ++ sqlReal "ptr_frac_gold" ++ ")"

/-- The eval row object, keyed as the JSONL `eval` record is (`metrics.py:1180-1183`; `extra_json` is parsed back
into `extra`). Columns as `eval_metric` (`metrics.py:822-835`). -/
def evalRowSql : String :=
  "json_object('step',step,'name',name,'metric',metric,'split',split,'ablation',ablation,'value'," ++
  sqlReal "value" ++ ",'n',n,'estimator',estimator,'at',at,'extra',json(extra_json))"

/-- The SQL a query is sent as. Steps in step order (the journal's, since a well-formed journal's steps increase);
evals in primary-key order `(step, name)`. -/
def Query.sql : Query → String
  | .steps r =>
    "SELECT json_object('query','steps','run_id'," ++ sqlQuote r ++ ",'rows',(SELECT json_group_array(json(x)) FROM " ++
    "(SELECT " ++ stepRowSql ++ " AS x FROM step_metric WHERE run_id=" ++ sqlQuote r ++ " ORDER BY step)))"
  | .evals r =>
    "SELECT json_object('query','evals','run_id'," ++ sqlQuote r ++ ",'rows',(SELECT json_group_array(json(x)) FROM " ++
    "(SELECT " ++ evalRowSql ++ " AS x FROM eval_metric WHERE run_id=" ++ sqlQuote r ++ " ORDER BY step, name)))"

/-- The run a query names. -/
def Query.runId : Query → String
  | .steps r => r
  | .evals r => r

/-- The argv: the `sqlite3` CLI on the index, read-only and immutable, one raw value printed. -/
def Query.argv (db : String) (q : Query) : List String :=
  ["sqlite3", "-readonly", "-noheader", "-list", s!"file:{db}?immutable=1", q.sql]

/-- The model's state: each run's journal, by run id. -/
abbrev Journal := String → List Record

/-- Two lists hold the same elements with the same multiplicities (`BEq`-decided). -/
def sameRows {α : Type} [BEq α] (a b : List α) : Bool :=
  a.length == b.length && a.all (fun x => a.count x == b.count x) && b.all (fun x => a.count x == b.count x)

/-- The model: a query is answered by replaying the run's journal. Steps are compared in order; evals as a multiset,
since the index returns them in primary-key order and the journal holds them in write order. -/
def model : Core.Model surface :=
  { MState := Journal
    predict := fun j q => match q with
      | .steps r => .steps (replaySteps (j r) [])
      | .evals r => .evals (replayEvals (j r) [])
    next := fun j _ => j
    near := fun _ p o => match p, o with
      | .steps a, .steps b => a == b
      | .evals a, .evals b => sameRows a b
      | _, _ => false }

/-- The store's actuator: a read-only SQL query against the index (`Query.argv`). -/
def actuator : Core.Actuator surface := { id := "metric-store-sqlite", channel := .exec, admits := fun _ => true }

/-- A journal whose every run replays without a primary-key refusal: the index `reindex` rebuilds from it exists. -/
def Journal.WellFormed (j : Journal) : Prop :=
  ∀ r, (replayStepsChecked (j r) []).isSome = true ∧ (replayEvalsChecked (j r) []).isSome = true

/-- **The store link** — a premise: the SQLite index answers what the replay of the JSONL journal does
(`reindex` rebuilds the same index from the same records). -/
def StoreLink (E : Core.External surface) (R : E.State → Journal → Prop) : Prop :=
  Core.Link E model (fun _ => true) R

/-- The store link stated only over well-formed journals (the only ones `reindex` can rebuild). -/
def StoreLinkWF (E : Core.External surface) (R : E.State → Journal → Prop) : Prop :=
  StoreLink E (fun s j => R s j ∧ j.WellFormed)

/-- A link over all journals gives the well-formed one. -/
theorem storeLink_wf {E : Core.External surface} {R : E.State → Journal → Prop} (h : StoreLink E R) :
    StoreLinkWF E R := by
  intro s ms i o s' hD hR hs
  have ⟨hn, hR'⟩ := h s ms i o s' hD hR.1 hs
  exact ⟨hn, hR', hR.2⟩

/-! ### The run row's provenance: `tokenizer_id` predicted from the launch

A second, separate surface of the same index (so the step/eval surface, its observable and its callers are
unchanged): a run's `run` row, queried for its `tokenizer_id`. The model predicts it from the LAUNCH's
`data.tokenizer` key by `tokenizer_identity` — not from the journal's own `run` record — so a row whose recorded
tokenizer drifted from what the launch computes refutes `RunProvenanceLink`. -/

/-- A run-row query: the run id (sent, in the SQL) and the launch's `data.tokenizer` key the row is predicted from
(the model's context, not sent). -/
structure RunQuery where
  runId : String
  tokenizerKey : String
  deriving DecidableEq, Repr, Inhabited

/-- The SQL: the `tokenizer_id` of the run rows with that id (zero or one: `run_id` is the primary key), in one
JSON envelope. src: scmd/train/metrics.py:792-813 (the `run` table) -/
def RunQuery.sql (q : RunQuery) : String :=
  "SELECT json_object('query','run','run_id'," ++ sqlQuote q.runId ++
    ",'rows',(SELECT json_group_array(tokenizer_id) FROM run WHERE run_id=" ++ sqlQuote q.runId ++ "))"

def RunQuery.argv (db : String) (q : RunQuery) : List String :=
  ["sqlite3", "-readonly", "-noheader", "-list", s!"file:{db}?immutable=1", q.sql]

/-- The run-row surface: a run query in, the `tokenizer_id`s of the matching rows out. -/
abbrev runSurface : Core.Surface := { Input := RunQuery, Obs := List String }

def runActuator : Core.Actuator runSurface :=
  { id := "metric-store-sqlite-run", channel := .exec, admits := fun q => !q.runId.isEmpty }

/-- The predicted `tokenizer_id` list: empty when the journal holds no `run` record for the run; else the identity
`tokenizer_identity` computes from the launch's key. -/
def predictRun (j : Journal) (q : RunQuery) : List String :=
  match replayRun (j q.runId) none with
  | none => []
  | some _ => (tokenizerIdentity q.tokenizerKey).toList

/-- The model: exact on the list. -/
def runModel : Core.Model runSurface :=
  { MState := Journal, predict := predictRun, next := fun j _ => j, near := fun _ p o => p == o }

/-- The domain: an admitted query for a launch whose key's identity is computed here (`cst2k`; an HF key's is the
sha256 of its artifact file, out of the domain). -/
def runDomain : Core.Domain runSurface := fun q => runActuator.admits q && (tokenizerIdentity q.tokenizerKey).isSome

/-- **The run-provenance link** — a premise: the index's `run` row records the `tokenizer_id` the launch's key
computes. -/
def RunProvenanceLink (E : Core.External runSurface) (R : E.State → Journal → Prop) : Prop :=
  Core.Link E runModel runDomain R

/-- **Provenance drift is a refutation.** Under the link, a `cst2k` run whose journal holds its `run` record has the
row `tokenizer_identity` spells, `cst2k:e0e67e4c7047112c` (the committed default artifact's), and nothing else. -/
theorem run_tokenizer_observed {E : Core.External runSurface} {R : E.State → Journal → Prop}
    (hL : RunProvenanceLink E R) {s s' : E.State} {j : Journal} (hR : R s j) {r : String} (hr : r ≠ "")
    (hj : (replayRun (j r) none).isSome = true) {o : List String}
    (hstep : E.step s { runId := r, tokenizerKey := "cst2k" } o s') : o = ["cst2k:e0e67e4c7047112c"] := by
  have hD : runDomain { runId := r, tokenizerKey := "cst2k" } = true := by
    simp [runDomain, runActuator, hr, tokenizerIdentity_cst2k]
  have ⟨hn, _⟩ := hL s j _ o s' hD hR hstep
  obtain ⟨row, hrow⟩ := Option.isSome_iff_exists.1 hj
  simp only [runModel, predictRun, hrow, tokenizerIdentity_cst2k, Option.toList_some, beq_iff_eq] at hn
  exact hn.symm

/-- open: the GPU External's logged step observations and the store's step rows are the same steps. A run's loop
computes a step on the card and `log_step`s its row; nothing relates the card's observable to the row the store
returns. Stated generically (`rowOf` reads a step row off a card observation; the card's surface lives in
`ScmdReal.Gpu`, which this pure file cannot import): every logged step row of the run's journal is the row of
some card observation, in order. -/
def StepCouplingClaim {O : Type} (rowOf : O → Option StepRow) (cardObs : List O) (j : Journal) (runId : String) :
    Prop :=
  cardObs.filterMap rowOf = replaySteps (j runId) []

end Scmd.Store
