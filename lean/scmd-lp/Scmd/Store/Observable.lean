import Lean.Data.Json
import SQLite
import Scmd.Store
/-!
# Store.Observable — reading what a run wrote

The trusted parsers of the store surface: a run's `metrics.jsonl` lines (`header`, `run`, `step`, `eval`, `resume`,
`status`, …) into `Scmd.Store.Record`, a checkpoint's `<stem>.meta.json` into `CheckpointMeta`, a `draws.jsonl` line
into `DrawRecord`, a `verdicts.jsonl` line into `VerdictRecord`. One `FromJson` instance per record. The only store
module that imports `Lean` (for `Lean.Data.Json`).

**What `observable` reads is the SQLite index's answer**, the bytes the actuator's query (`Scmd.Store.Query.argv`: the
`sqlite3` CLI, `-readonly`, `file:<db>?immutable=1`) prints: one JSON envelope `{"query", "run_id", "rows"}` that
SQLite builds, so the reading is indexed by the query it answers (steps or evals), the
empty answer included. The JSONL journal is the MODEL's state (`Scmd.Store.model` replays it); `journalAnswer`
reads a journal into the answer the model predicts, for the smoke's side-by-side.

A second SQLite reader goes through `leanprover/leansqlite` (as `ScmdDb.Reader` does), also `immutable=1`. It
typechecks and links into a compiled executable; the interpreter (`lean --run`) cannot call its FFI
(`SQLite.FFI.openV2` has no native implementation there), so `Smoke/Corpus.lean` runs the `sqlite3` CLI instead.

Sources: `scmd/train/metrics.py:1048-1290,1365-1410` (the record dicts), `scmd/train/ckpt.py:272-345,396-428`,
`scmd/eval/v5e_draw.py:272-286`, `scmd/lean/v5e_verify.py:434-458`.
-/

open Lean Scmd.Store

namespace Scmd.Store.Observable

private def opt? (j : Json) (k : String) : Option Json :=
  match j.getObjVal? k with
  | .ok .null => none
  | .ok v => some v
  | .error _ => none

/-- A JSON number (or the strings Python's `json` writes for non-finite floats) as a `Float`. -/
def floatOf? : Json → Option Float
  | .num n => some n.toFloat
  | .str "NaN" => some (0.0 / 0.0)
  | .str "Infinity" => some (1.0 / 0.0)
  | .str "-Infinity" => some (-(1.0 / 0.0))
  | _ => none

private def float? (j : Json) (k : String) : Except String Float :=
  match (opt? j k).bind floatOf? with
  | some x => .ok x
  | none => .error s!"{k}: not a number"
private def optFloat (j : Json) (k : String) : Option Float := (opt? j k).bind floatOf?
private def nat? (j : Json) (k : String) : Except String Nat := j.getObjValAs? Nat k
private def optNat (j : Json) (k : String) : Option Nat := (opt? j k).bind (·.getNat?.toOption)
private def str? (j : Json) (k : String) : Except String String := j.getObjValAs? String k
private def optStr (j : Json) (k : String) : Option String := (opt? j k).bind (·.getStr?.toOption)
private def strD (j : Json) (k : String) (d : String) : String := (optStr j k).getD d
private def bool? (j : Json) (k : String) : Except String Bool := j.getObjValAs? Bool k
private def jsonText (j : Json) (k : String) (d : String) : String := ((opt? j k).map (·.compress)).getD d
private def optStrs (j : Json) (k : String) : Option (List String) :=
  (opt? j k).bind (fun v => (fromJson? (α := Array String) v).toOption.map Array.toList)
private def optNats (j : Json) (k : String) : Option (List Nat) :=
  (opt? j k).bind (fun v => (fromJson? (α := Array Nat) v).toOption.map Array.toList)

/-- src: `scmd/train/metrics.py:1133` (`{"kind": "step", "run_id", **StepRow.as_record()}`). -/
instance : FromJson StepRow where
  fromJson? j := do
    let lbt ← match j.getObjVal? "loss_by_t" with
      | .ok (.arr xs) => pure (xs.toList.map floatOf?)
      | _ => throw "loss_by_t: not an array"
    pure { step := ← nat? j "step", epoch := ← nat? j "epoch", wallS := ← float? j "wall_s",
           loss := ← float? j "loss", lossByT := lbt, gradNormPreclip := ← float? j "grad_norm_preclip",
           lr := ← float? j "lr", mfu := ← float? j "mfu", tokens := ← float? j "tokens",
           stepMs := ← float? j "step_ms", gradNormPostclip := optFloat j "grad_norm_postclip",
           tokPerS := optFloat j "tok_per_s", vramPeakGb := optFloat j "vram_peak_gb",
           ptrFracPred := optFloat j "ptr_frac_pred", ptrFracGold := optFloat j "ptr_frac_gold" }

/-- src: `scmd/train/metrics.py:1180-1183` (the `eval` record). -/
instance : FromJson EvalRow where
  fromJson? j := do
    pure { step := ← nat? j "step", name := ← str? j "name", metric := ← str? j "metric",
           split := strD j "split" "", ablation := strD j "ablation" "", value := ← float? j "value",
           n := optNat j "n", estimator := strD j "estimator" "", «at» := ← str? j "at",
           extraJson := jsonText j "extra" "{}" }

/-- src: `scmd/train/metrics.py:1066-1067` (the `run` record: `prov.as_dict()`, `at`, `is_gate`). A first run record
is inserted `running` (`_apply_run`); a later one reopens it, and `status` records move it (`replayRun`). -/
instance : FromJson RunRow where
  fromJson? j := do
    pure { runId := ← str? j "run_id", arm := ← str? j "arm", tier := ← str? j "tier", status := .running,
           isGate := ← bool? j "is_gate", corpusId := ← str? j "corpus_id", configHash := ← str? j "config_hash",
           tokenizerId := ← str? j "tokenizer_id", shardManifestSha := ← str? j "shard_manifest_sha",
           gitSha := ← str? j "git_sha", gitDirty := ← bool? j "git_dirty", host := ← str? j "host",
           pid := (optNat j "pid").getD 0, gpuName := strD j "gpu_name" "", clipNorm := ← float? j "clip_norm",
           nParams := (optNat j "n_params").getD 0, createdAt := ← str? j "at", notes := strD j "notes" "" }

/-- src: `scmd/train/metrics.py:1365-1367` (the journal's `comparison` record). -/
instance : FromJson Comparison where
  fromJson? j := do
    pure { name := ← str? j "name", armA := ← str? j "arm_a", armB := ← str? j "arm_b", metric := ← str? j "metric",
           ruleJson := ← str? j "rule_json", ruleSha := ← str? j "rule_sha", declaredAt := ← str? j "declared_at",
           declaredGitSha := ← str? j "declared_git_sha" }

/-- src: `scmd/train/metrics.py:1407-1408` (the journal's `decision` record) applied to its comparison. -/
def applyDecision (c : Comparison) (j : Json) : Except String Comparison := do
  let some v := ComparisonVerdict.ofName? (← str? j "verdict") | throw "verdict: not a comparison verdict"
  pure { c with verdict := v, decidedAt := optStr j "decided_at", evidenceJson := jsonText j "evidence" "{}" }

/-- One line of a run's `metrics.jsonl`, dispatched on `kind` as `_replay_run` does (an unknown kind is refused).
src: `scmd/train/metrics.py:1730-1758`; `status` at `1249-1250`, `heartbeat` at `1230`. -/
def record? (j : Json) : Except String Record := do
  match ← str? j "kind" with
  | "header" => pure (.header ((optNat j "metric_schema").getD 0))
  | "run" => pure (.run (← fromJson? j))
  | "step" => pure (.step (← fromJson? j))
  | "eval" => pure (.eval (← fromJson? j))
  | "resume" => pure (.resume (← nat? j "at_step"))
  | "status" =>
    match RunStatus.ofName? (← str? j "status") with
    | some s => pure (.status (.status s (← str? j "at")))
    | none => throw "status: not a run status"
  | "heartbeat" => pure (.status (.heartbeat (← str? j "at")))
  | k => if recordKinds.contains k then pure (.other k) else throw s!"record kind {k} is not one of {recordKinds}"

/-- src: `scmd/train/ckpt.py:272-304` (`DataPosition.as_dict`). -/
instance : FromJson DataPosition where
  fromJson? j := do
    pure { epoch := ← nat? j "epoch", epochSeed := ← nat? j "epoch_seed",
           samplerIndexSha256 := ← str? j "sampler_index_sha256", cursor := (optNat j "cursor").getD 0,
           examplesSeen := (optNat j "examples_seen").getD 0, phase := optNat j "phase" }

/-- src: `scmd/train/ckpt.py:310-345` (`CheckpointMeta.as_dict`). An absent `schema` reads `0` (Python's
`meta.get("schema", -1)`, accepted by `validate` exactly as 0 is). -/
instance : FromJson CheckpointMeta where
  fromJson? j := do
    pure { schema := (optNat j "schema").getD 0, step := ← nat? j "step", epoch := ← nat? j "epoch", lr := ← float? j "lr",
           ptSha256 := ← str? j "pt_sha256", dataPosition := ← j.getObjValAs? DataPosition "data_position",
           configHash := ← str? j "config_hash", emaDecay := optFloat j "ema_decay",
           emaNUpdates := optNat j "ema_n_updates", runId := strD j "run_id" "", gitSha := strD j "git_sha" "",
           gitDirty := (bool? j "git_dirty").toOption.getD false, host := strD j "host" "",
           torchVersion := strD j "torch_version" "", nParams := (optNat j "n_params").getD 0,
           createdAt := strD j "created_at" "", rng := jsonText j "rng" "{}",
           configResolved := jsonText j "config_resolved" "{}" }

/-- src: `scmd/eval/v5e_draw.py:272-286` (one `draws.jsonl` line). A TEXT-CONTROL line (`v5e-draw --gold` /
`--gold-corrupt`, `scmd/eval/v5e_cli.py:596-608`) carries no `n_real`/`n_ptr`/`n_core`: they read `0`, as the
scorer never reads them (no `n_real`/`n_ptr`/`n_core` key occurs in `scmd/eval/v5e_cli.py` or `v5e_score.py`; the
control loader reads `excluded`, `decode_error`, `text`, `target`, `proof_sha`, `v5e_cli.py:1092-1107`). -/
instance : FromJson DrawRecord where
  fromJson? j := do
    pure { target := ← str? j "target", row := ← nat? j "row", c := ← nat? j "c", draw := ← nat? j "draw",
           nReal := (optNat j "n_real").getD 0, nPtr := (optNat j "n_ptr").getD 0, nCore := (optNat j "n_core").getD 0,
           text := optStr j "text", proofSha := optStr j "proof_sha", decodeError := optStr j "decode_error",
           excluded := optStr j "excluded", treeStatus := optStr j "tree_status",
           slotConsts := optNats j "slot_consts", base := optStr j "base" }

/-- src: `scmd/lean/v5e_verify.py:447-458` (`Checked.as_dict`). -/
instance : FromJson VerdictRecord where
  fromJson? j := do
    pure { target := ← str? j "target", const := ← nat? j "const", module := ← str? j "module",
           proofSha := ← str? j "proof_sha", verdict := ← str? j "verdict", reason := strD j "reason" "",
           status := optStr j "status",
           rewriteKind := (opt? j "rewrite").bind (fun r => (r.getObjValAs? String "kind").toOption),
           base := optStr j "base", cites := optStrs j "cites", citesOutside := optStrs j "cites_outside" }

/-- Parse one JSONL line. -/
def parseLine {α : Type} [FromJson α] (line : String) : Except String α := do
  fromJson? (← Json.parse line)

/-- A file of JSON lines into records (blank lines skipped; the first bad line is an error naming it). -/
def parseJsonl {α : Type} (decode : Json → Except String α) (text : String) : Except String (List α) :=
  (text.splitOn "\n").filter (fun l => !l.trimAscii.isEmpty) |>.zipIdx |>.mapM fun (l, i) =>
    match Json.parse l >>= decode with
    | .ok x => .ok x
    | .error e => .error s!"line {i + 1}: {e}"

/-- The SQLite answer envelope `{"query": "steps"|"evals", "run_id", "rows"}` (`Scmd.Store.Query.sql`) as an
`Answer`, with the run it names. -/
def answer? (j : Json) : Except String (String × Answer) := do
  let q ← str? j "query"
  let r ← str? j "run_id"
  let rows ← match j.getObjVal? "rows" with
    | .ok (.arr xs) => pure xs.toList
    | _ => throw "rows: not an array"
  match q with
  | "steps" => pure (r, .steps (← rows.mapM fromJson?))
  | "evals" => pure (r, .evals (← rows.mapM fromJson?))
  | k => throw s!"query {k}: not steps or evals"

/-- **The store observable.** `read` is the trusted parser of the INDEX's answer: the bytes `sqlite3` prints for
`Query.argv` (one JSON envelope), into the steps or the evals it names. -/
def observable : Core.Observable Scmd.Store.surface :=
  { id := "metric-store-sqlite-answer", instrument := "sqlite3 (metrics.sqlite3, immutable=1)", channel := .exec,
    read := fun b => do
      let s ← String.fromUTF8? b
      let j ← (Json.parse s.trimAscii.toString).toOption
      let (_, a) ← (answer? j).toOption
      pure a }

/-- The run-row envelope `{"query": "run", "run_id", "rows": [tokenizer_id…]}` (`Scmd.Store.RunQuery.sql`): the run
it names and the `tokenizer_id`s. -/
def runAnswer? (j : Json) : Except String (String × List String) := do
  let q ← str? j "query"
  if q != "run" then throw s!"query {q}: not run"
  let r ← str? j "run_id"
  let rows ← match j.getObjVal? "rows" with
    | .ok (.arr xs) => pure xs.toList
    | _ => throw "rows: not an array"
  pure (r, ← rows.mapM (·.getStr?))

/-- **The run-provenance observable**: the bytes `sqlite3` prints for `RunQuery.argv`, read into the run row's
`tokenizer_id`s. -/
def runObservable : Core.Observable Scmd.Store.runSurface :=
  { id := "metric-store-sqlite-run-answer", instrument := "sqlite3 (metrics.sqlite3, immutable=1)", channel := .exec,
    read := fun b => do
      let s ← String.fromUTF8? b
      let j ← (Json.parse s.trimAscii.toString).toOption
      let (_, ids) ← (runAnswer? j).toOption
      pure ids }

/-- An observation of the store from one query and the bytes it printed: refused (`none`) when the envelope answers
another query (its kind or its run id differ from what was sent). -/
def observation (n : Nat) (q : Query) (b : ByteArray) : Option (Core.Observation Scmd.Store.surface) := do
  let s ← String.fromUTF8? b
  let j ← (Json.parse s.trimAscii.toString).toOption
  let (r, a) ← (answer? j).toOption
  let kindOk := match q, a with
    | .steps _, .steps _ => true
    | .evals _, .evals _ => true
    | _, _ => false
  if kindOk && r == q.runId then some ⟨n, q, a⟩ else none

/-- The answer the MODEL predicts, from a run's journal bytes (`metrics.jsonl`): the replay. Not an observable of
the store's surface: the journal is the model's state. -/
def journalAnswer (q : Query) (journal : ByteArray) : Option Answer := do
  let s ← String.fromUTF8? journal
  let rs ← (parseJsonl record? s).toOption
  pure (match q with
    | .steps _ => .steps (replaySteps rs [])
    | .evals _ => .evals (replayEvals rs []))

/-- The journal read the old way, kept for callers of the round-1 surface: replayed step rows of a `metrics.jsonl`.
-/
def journalObservable : Core.Observable Scmd.Store.surface :=
  { id := "metrics-jsonl-replay", instrument := "scmd.train.metrics", channel := .exec,
    read := fun b => journalAnswer (.steps "") b }

/-! ## IO -/

/-- A run's journal. -/
def readJournal (p : System.FilePath) : IO (List Record) := do
  IO.ofExcept ((parseJsonl record? (← IO.FS.readFile p)).mapError IO.userError)

/-- `verdicts.jsonl`: one `VerdictRecord` per distinct (target, text). -/
def readVerdicts (p : System.FilePath) : IO (List VerdictRecord) := do
  IO.ofExcept ((parseJsonl (fromJson? (α := VerdictRecord)) (← IO.FS.readFile p)).mapError IO.userError)

/-- A checkpoint's meta and its `.done` marker's verdict. -/
def readCheckpoint (stem : String) : IO (CheckpointMeta × Bool) := do
  let m ← IO.ofExcept ((parseLine (α := CheckpointMeta) (← IO.FS.readFile (stem ++ metaSuffix))).mapError
    IO.userError)
  let done ← IO.FS.readFile (stem ++ doneSuffix)
  pure (m, m.validWith done)

/-- Run the actuator: `sqlite3` on the index with the query's SQL; the bytes it prints. Read-only, immutable. -/
def runQuery (db : System.FilePath) (q : Query) : IO ByteArray := do
  match q.argv db.toString with
  | cmd :: args =>
    let out ← IO.Process.output { cmd := cmd, args := args.toArray }
    if out.exitCode != 0 then throw (IO.userError s!"sqlite3 exited {out.exitCode}: {out.stderr}")
    pure out.stdout.toUTF8
  | [] => throw (IO.userError "empty argv")

/-- `draws.jsonl`. -/
def readDraws (p : System.FilePath) : IO (List DrawRecord) := do
  IO.ofExcept ((parseJsonl (fromJson? (α := DrawRecord)) (← IO.FS.readFile p)).mapError IO.userError)

/-- The first `n` step rows of a run, from the SQLite index, opened read-only and `immutable=1`
(`file:<path>?immutable=1`, so nothing is written beside the store). Compiled executables only: the interpreter has
no native implementation of the FFI. Columns as `_STEP_COLUMNS` (`scmd/train/metrics.py:176-193`). -/
def sqliteSteps (db : System.FilePath) (runId : String) (n : Nat) : IO (List StepRow) := do
  let conn ← SQLite.openWith s!"file:{db}?immutable=1" { mode := .readonly, uri := true }
  let st ← conn.prepare
    ("SELECT " ++ ", ".intercalate stepColumns.tail ++ " FROM step_metric WHERE run_id = ? ORDER BY step LIMIT ?")
  st.bindText 1 runId
  st.bindInt64 2 n.toInt64
  let optD (i : Int32) : IO (Option Float) := do
    if ← st.columnNull i then pure none else some <$> st.columnDouble i
  let mut out : Array StepRow := #[]
  while ← st.step do
    let lbt ← (List.range nTBuckets).mapM fun k => optD (4 + k).toInt32
    out := out.push {
      step := (← st.columnInt64 0).toInt.toNat, epoch := (← st.columnInt64 1).toInt.toNat,
      wallS := ← st.columnDouble 2, loss := ← st.columnDouble 3, lossByT := lbt,
      gradNormPreclip := ← st.columnDouble 14, gradNormPostclip := ← optD 15, lr := ← st.columnDouble 16,
      mfu := ← st.columnDouble 17, tokens := ← st.columnDouble 18, tokPerS := ← optD 19,
      stepMs := ← st.columnDouble 20, vramPeakGb := ← optD 21, ptrFracPred := ← optD 22,
      ptrFracGold := ← optD 23 }
  pure out.toList

end Scmd.Store.Observable
