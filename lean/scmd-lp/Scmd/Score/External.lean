import Core.Core
import Scmd.Score
import Scmd.Verify
import Scmd.Store
/-!
# Score.External — the scorer (`v5e-score`) and the ambient floor (`v5e-floor`) as Core externals

`v5e-score` is Python (`scmd/eval/v5e_cli.py:1120-1199` `cmd_v5e_score`, over `scmd/eval/v5e_score.py`): it reads a
campaign directory (draw jobs, verdict files, the floor, the controls, the bridge reference) and a gate stanza, and
writes `measurements.json`. Here it is an External:

* **Surface.** The input is its argv (`ScoreCmd`: `--campaign`, `--population`, `--population-key`, `--floor`,
  `--r9`, `--gates`, `--stage`, `--bridge-reference…`, `--out`). What comes back is the exit code and the rows of
  `measurements.json` (`ScoreObs`), read by `Scmd.Score.Observable`.
* **Model state** (`Campaign`): what the files hold — every gate file keyed by its path (`gateFiles`: the stanza a
  command reads is a function of its `--gates` and `--stage`, `stanzaAt`; `config/gates.toml` at `47b70ba` has no
  S50 stanza, so `--stage S50` without `--gates` is refused, `default_gates_refused`), the population fixture's
  entry (read only with `--population`; without it the population is the sorted union of the jobs' targets,
  `popOf`), the floor's reachable targets, every draw job's `draws.jsonl` and manifest fields (a code-tree job
  without its printed text layer is refused, `Job.textLayerOk`), the verdict files, the controls' counts, the
  bridge's mean difference — and the bootstrap's index stream (`Boot`): numpy's
  `default_rng(decision_seed).integers(0, n, size=(resamples, n))` is the External's OWN randomness, never an input,
  given here as an explicit stream parameter like `Scmd.Assembly.Rng`.
* **Prediction** (`predict`): `Scmd.Score`'s exact computation — the join (`join`), the headline-job rule, the
  validity rows, pass@32 by `passAtK?` over exact rationals on the floor's complement, the paired gains, the
  bootstrap means from the stream, `pTwoSided`, and the single-run verdict by `holmAdjust` (`holm = true`) or by
  the percentile interval `ciOf` (`holm = false`), as `decide_single` branches. The EXIT CODE is predicted as
  `cmd_v5e_score` computes it: `1` when it refuses before writing (`ScoreError`/`SystemExit`), and otherwise `1`
  exactly when some row it wrote has verdict `fail` — the validity rows, `r9_in_band`, the epoch-16 stop clause, the
  controls', the bridge's — or `per_target.jsonl` meets two jobs writing one column (`v5e_cli.py:1185-1203`).
* **Tolerance** (`near`): a numeric row within `10⁻⁶` (the scorer rounds to 6 decimals, in float64); a verdict row
  exact, except at an exact boundary (`p_holm = alpha`; an interval endpoint `= 0`; `|gain| = min_abs_gain`) where
  float64 and ℚ may disagree and either verdict is accepted. Rows the model does not predict are not compared; the
  exit code always is.
* **Link.** `ScoreLink` is a premise. Its known idealisations: exact ℚ against float64 (a resampled mean that is
  exactly 0 in ℚ may be a float of either sign, which moves the p by `2/resamples`: such a log REFUTES the link
  rather than being tolerated); the bridge's population intersection and the controls' per-record join are not
  re-derived (their results are model state); the two-seed rule (`decide`, `[S43f]`) is out of the domain.

The ambient floor (`v5e-floor`, `v5e_cli.py:889-929`) is an External too (`FloorCmd` → `floor.json`): its model
predicts the reachable set from the verifier's verdict on every (target, battery tactic), each tried alone. Its argv
carries every flag argparse requires (`--release`, `--scmd-bench`, `--spec`, `--out`), and its actuator admits only a
complete one whose pins pass.

**The chain.** The campaign the scorer reads is the draw card's and the verifier's observations: that is
`CampaignIsObservedClaim` (open), and under it every success the scorer counts is an `accepted` the verifier External
answered (`accepted_is_observed`). **The hand-off at `run_tier`**: the S50 draft's `arms_by_tier` keys
`pilot40m-v6-a0`, while the pinned A0 launch records `run_tier = "pilot40m-v6-none"`; `label_jobs` refuses such a
job, so `v5e-score --gates doc/v6-gates-draft-2026-10-19.toml` exits 1 with nothing written (`a0_handoff_refused`),
and so does every S50 command when every S50 stanza the gate files hold is the draft's
(`a0_handoff_exit_any_gates`).

No Mathlib, no `import Lean`.
-/

namespace Scmd.Score.External

open Scmd.Verify (Verdict)

/-! ## The ambient floor — `scmd/eval/v5e_cli.py:863-929` -/

/-- @mirror scmd.eval.v5e_cli.BATTERY — GAP-M7-007's 15 tactics, in order, each tried ALONE (never inside
`first | …`): `rfl` bare, the rest `by <tactic>`. src: scmd/eval/v5e_cli.py:867-873 -/
def battery : List String :=
  ["rfl", "by simp", "by aesop", "by decide", "by omega", "by norm_num", "by ring", "by positivity", "by linarith",
   "by simp_all", "by simpa", "by tauto", "by field_simp", "by trivial", "by assumption"]

theorem battery_length : battery.length = 15 := rfl

/-- The candidate text of one battery tactic. src: scmd/eval/v5e_cli.py:908 (`f":= {t}"`) -/
def floorText (tac : String) : String := ":= " ++ tac

/-- The targets the battery reaches: those some tactic's verdict is `accepted` for. src: scmd/eval/v5e_cli.py:916-918
(`per_tac`, `reach`). The order is the population's; `floor.json` sorts (`sorted(...)`), so it is compared as a
set. -/
def floorReach (verdictOf : String → String → Verdict) (keys : List String) : List String :=
  keys.filter (fun k => battery.any (fun t => verdictOf k t == .accepted))

theorem mem_floorReach {v : String → String → Verdict} {keys : List String} {k : String}
    (h : k ∈ floorReach v keys) : k ∈ keys ∧ ∃ t ∈ battery, v k t = .accepted := by
  simp only [floorReach, List.mem_filter, List.any_eq_true, beq_iff_eq] at h
  exact ⟨h.1, h.2⟩

/-- `floor.json`, the fields the scorer reads and the model predicts. src: scmd/eval/v5e_cli.py:920-925 -/
structure FloorDoc where
  battery : List String
  nTargets : Nat
  populationSha : String
  populationKey : String
  reachable : List String
  nUnverified : Nat
  deriving DecidableEq, Repr, Inhabited

/-- `v5e-floor`'s argv: `_oracle_args`' (`--release`, `--scmd-bench` and `--spec` REQUIRED; `--database-id` and
`--heavy-cap-gb` defaulted) and the floor's own (`--population`, `--population-key`; `--out` REQUIRED). `pins` is
what `_oracle` → `check_pins` reads off `--release`/`--spec` and the workspace before any check (`v5e_cli.py:894`),
carried as in `Scmd.Verify.Input`. src: scmd/eval/v5e_cli.py:1281-1301,1431-1438 -/
structure FloorCmd where
  release : String
  scmdBench : String := ""
  spec : String := ""
  databaseId : String := ""
  heavyCapGB : Nat := 16
  population : String
  populationKey : String := ""
  out : String
  pins : Scmd.Verify.OraclePins := default
  deriving DecidableEq, Repr, Inhabited

def FloorCmd.argv (c : FloorCmd) : List String :=
  ["python", "-m", "scmd.eval.cli", "v5e-floor", "--release", c.release, "--scmd-bench", c.scmdBench,
   "--spec", c.spec] ++ (if c.databaseId.isEmpty then [] else ["--database-id", c.databaseId]) ++
    ["--heavy-cap-gb", toString c.heavyCapGB, "--population", c.population] ++
    (if c.populationKey.isEmpty then [] else ["--population-key", c.populationKey]) ++ ["--out", c.out]

/-- The flags argparse REQUIRES of `v5e-floor` (`required=True`). src: scmd/eval/v5e_cli.py:1282,1284,1285,1436 -/
def floorRequired : List String := ["--release", "--scmd-bench", "--spec", "--out"]

/-- The argv carries every required flag. -/
theorem FloorCmd.argv_required (c : FloorCmd) : ∀ f ∈ floorRequired, f ∈ c.argv := by
  intro f hf
  simp only [floorRequired, List.mem_cons, List.mem_nil_iff, or_false] at hf
  rcases hf with rfl | rfl | rfl | rfl <;> simp [FloorCmd.argv]

/-- A complete command: every required flag has a value, the targets are named (`--population`: without it, or
`--targets-from-draws`, `cmd_v5e_floor` exits), the heavy cap is positive, the pins pass (`check_pins`), and a
`--database-id` given is the release's. Otherwise the run refuses before any `floor.json` is written. -/
def FloorCmd.complete (c : FloorCmd) : Bool :=
  !c.release.isEmpty && !c.scmdBench.isEmpty && !c.spec.isEmpty && !c.out.isEmpty && !c.population.isEmpty &&
    c.heavyCapGB > 0 && c.pins.ok && (c.databaseId.isEmpty || c.databaseId == c.pins.releaseDatabaseId)

abbrev floorSurface : Core.Surface := { Input := FloorCmd, Obs := FloorDoc }

def floorActuator : Core.Actuator floorSurface :=
  { id := "v5e-floor", channel := .exec, admits := FloorCmd.complete }

/-- An argv missing `--scmd-bench` or `--spec` is refused (argparse exits 2 before anything runs). -/
theorem floor_refuses_incomplete {c : FloorCmd} (h : c.scmdBench = "" ∨ c.spec = "") :
    floorActuator.admits c = false := by
  simp only [floorActuator, FloorCmd.complete]
  rcases h with h | h <;> simp [h]

/-- The floor's model state: the population's keys and sha, and the verifier's verdict on each (target, tactic).
The verdicts are the verifier External's (`floorVerdicts` builds them from `Scmd.Verify.semVerdict`). -/
structure FloorState where
  keys : List String
  popSha : String
  verdictOf : String → String → Verdict

/-- The verdicts the verifier's semantics gives the battery: request `(target k, ":= tac")`, guard on, as drawn. -/
noncomputable def floorVerdicts {T : SCMDB.Constitution.TT} (W : Scmd.Verify.Semantics T)
    (target : String → Scmd.Verify.Target) (heavyCapGB : Nat) : String → String → Verdict :=
  fun k t => Scmd.Verify.semVerdict W
    { target := target k, proof := some { text := floorText t }, heavyCapGB, timeoutVerdict := .unverified }

/-- The predicted `floor.json`. `n_unverified` is a harness count, predicted 0 and never compared. -/
def floorPredict (st : FloorState) (c : FloorCmd) : FloorDoc :=
  { battery := battery, nTargets := st.keys.length, populationSha := st.popSha,
    populationKey := if c.populationKey.isEmpty then "test1000" else c.populationKey,
    reachable := floorReach st.verdictOf st.keys, nUnverified := 0 }

/-- Two lists hold the same elements (as sets). -/
def sameSet (a b : List String) : Bool := a.all (b.contains ·) && b.all (a.contains ·)

def floorNear (_ : FloorCmd) (p o : FloorDoc) : Bool :=
  p.battery == o.battery && p.nTargets == o.nTargets && p.populationSha == o.populationSha &&
    p.populationKey == o.populationKey && sameSet p.reachable o.reachable

def floorModel : Core.Model floorSurface :=
  { MState := FloorState, predict := floorPredict, next := fun st _ => st, near := floorNear }

/-- The floor's domain: complete commands (`floor_refuses_incomplete`). -/
def floorDomain : Core.Domain floorSurface := floorActuator.admits

/-- **The floor link** — a premise: `v5e-floor` writes the battery's reach under the verifier's verdicts. -/
def FloorLink (E : Core.External floorSurface) (R : E.State → FloorState → Prop) : Prop :=
  Core.Link E floorModel floorDomain R

/-! ## The scorer's inputs as files — `scmd/eval/v5e_score.py:118-140` (`join`), `v5e_verify.py:725-741` -/

/-- A verdict line's verdict; a name the verifier never writes counts as a failure (`!= ACCEPTED`, never
`UNVERIFIED`), here `rejected`. -/
def verdictOfName (s : String) : Verdict := (Verdict.ofName? s).getD .rejected

/-- `read_verdicts`: `(target, proof_sha) ↦ verdict` over several files, the FIRST answer kept, and the number of
keys two answers disagree on (verdict CONFLICTS). src: scmd/lean/v5e_verify.py:725-741 -/
def readVerdicts (files : List (List Scmd.Store.VerdictRecord)) : List ((String × String) × String) × Nat :=
  let step := fun (acc : List ((String × String) × String) × List (String × String)) (r : Scmd.Store.VerdictRecord) =>
    let k := (r.target, r.proofSha)
    match acc.1.lookup k with
    | none => (acc.1 ++ [(k, r.verdict)], acc.2)
    | some v => if v == r.verdict then acc else (acc.1, if acc.2.contains k then acc.2 else acc.2 ++ [k])
  let (m, conf) := files.flatten.foldl step ([], [])
  (m, conf.length)

/-- A draw's verdict: `decode_error` when the draw carries a decode error or no text; else the verdict of
`(target, proof_sha)`, and `unverified` when no file answers it (never verified is never a pass) or the line carries
no sha (Python looks up `(target, None)`, which no verdict file holds). src: scmd/eval/v5e_score.py:127-131 -/
def drawVerdict (verdicts : List ((String × String) × String)) (d : Scmd.Store.DrawRecord) : Verdict :=
  match d.decodeError, d.text, d.proofSha with
  | none, some _, some sha => match verdicts.lookup (d.target, sha) with
    | some v => verdictOfName v
    | none => .unverified
  | none, some _, none => .unverified
  | _, _, _ => .decodeError

/-- `join`: per target, in draw order, each draw's `drawVerdict`. `none` when a draw index repeats for a target
(`ScoreError`: two jobs were concatenated). src: scmd/eval/v5e_score.py:118-140 -/
def join (draws : List Scmd.Store.DrawRecord) (verdicts : List ((String × String) × String)) :
    Option (List (String × List Verdict)) :=
  let keys := (draws.map (·.target)).eraseDups
  keys.mapM fun k =>
    let xs := (draws.filter (·.target == k)).map (fun d => (d.draw, drawVerdict verdicts d))
    let idx := xs.map Prod.fst
    if idx.eraseDups.length != idx.length then none
    else some (k, (xs.mergeSort (fun a b => decide (a.1 ≤ b.1))).map Prod.snd)

/-- `load_controls`' counts of one control job: draws marked `excluded` are skipped (never scored); each other draw
scores its `drawVerdict` against that control's verdict file; `(n, accepted)`. src: scmd/eval/v5e_cli.py:1083-1110 -/
def controlCounts (draws : List Scmd.Store.DrawRecord) (verdicts : List ((String × String) × String)) : Nat × Nat :=
  let scored := draws.filter (fun d => d.excluded.isNone)
  (scored.length, scored.countP (fun d => drawVerdict verdicts d == .accepted))

/-! ### What the verdict map holds -/

theorem mem_of_lookup {k : String × String} {v : String} :
    ∀ {m : List ((String × String) × String)}, m.lookup k = some v → (k, v) ∈ m
  | [], h => by cases h
  | (k', v') :: m, h => by
    simp only [List.lookup] at h
    by_cases hk : k = k'
    · subst hk
      simp only [beq_self_eq_true] at h
      cases h
      exact List.mem_cons_self ..
    · have : (k == k') = false := by simpa using hk
      simp only [this] at h
      exact List.mem_cons_of_mem _ (mem_of_lookup h)

private theorem readVerdicts_foldl (rs : List Scmd.Store.VerdictRecord) :
    ∀ (acc : List ((String × String) × String) × List (String × String)) (k : String × String) (v : String),
    (k, v) ∈ (rs.foldl (fun (acc : List ((String × String) × String) × List (String × String))
        (r : Scmd.Store.VerdictRecord) =>
      match acc.1.lookup (r.target, r.proofSha) with
      | none => (acc.1 ++ [((r.target, r.proofSha), r.verdict)], acc.2)
      | some v => if v == r.verdict then acc
                  else (acc.1, if acc.2.contains (r.target, r.proofSha) then acc.2
                               else acc.2 ++ [(r.target, r.proofSha)])) acc).1 →
    (k, v) ∈ acc.1 ∨ ∃ r ∈ rs, (r.target, r.proofSha) = k ∧ r.verdict = v := by
  induction rs with
  | nil => intro acc k v h; exact .inl h
  | cons r rs ih =>
    intro acc k v h
    rcases ih _ k v h with h' | ⟨r', hr', h1, h2⟩
    · simp only at h'
      split at h'
      · rcases List.mem_append.1 h' with h'' | h''
        · exact .inl h''
        · simp only [List.mem_singleton, Prod.mk.injEq] at h''
          exact .inr ⟨r, List.mem_cons_self .., h''.1.symm, h''.2.symm⟩
      · split at h'
        · exact .inl h'
        · exact .inl h'
    · exact .inr ⟨r', List.mem_cons_of_mem _ hr', h1, h2⟩

/-- Every entry of the verdict map is some file's line. -/
theorem readVerdicts_mem {files : List (List Scmd.Store.VerdictRecord)} {k : String × String} {v : String}
    (h : (k, v) ∈ (readVerdicts files).1) :
    ∃ f ∈ files, ∃ r ∈ f, (r.target, r.proofSha) = k ∧ r.verdict = v := by
  unfold readVerdicts at h
  simp only at h
  rcases readVerdicts_foldl files.flatten ([], []) k v h with h' | ⟨r, hr, h1, h2⟩
  · cases h'
  · obtain ⟨f, hf, hrf⟩ := List.mem_flatten.1 hr
    exact ⟨f, hf, r, hrf, h1, h2⟩

/-- An `accepted` draw verdict is a verdict line `accepted` for the draw's `(target, proof_sha)`. -/
theorem drawVerdict_accepted {m : List ((String × String) × String)} {d : Scmd.Store.DrawRecord}
    (h : drawVerdict m d = .accepted) :
    ∃ sha v, d.proofSha = some sha ∧ ((d.target, sha), v) ∈ m ∧ verdictOfName v = .accepted := by
  cases he : d.decodeError with
  | some _ => simp [drawVerdict, he] at h
  | none =>
    cases ht : d.text with
    | none => simp [drawVerdict, he, ht] at h
    | some _ =>
      cases hs : d.proofSha with
      | none => simp [drawVerdict, he, ht, hs] at h
      | some sha =>
        simp only [drawVerdict, he, ht, hs] at h
        cases hl : m.lookup (d.target, sha) with
        | none => simp [hl] at h
        | some v => simp only [hl] at h; exact ⟨sha, v, rfl, mem_of_lookup hl, h⟩

/-! ## The model state -/

/-- The bootstrap's index stream: for a seed, a resample count and a size `n`, the `resamples` rows of `n` indices
`numpy.random.default_rng(seed).integers(0, n, size=(resamples, n))` returns. The External's own randomness (PCG64),
a parameter, never re-derived. src: scmd/eval/v5e_score.py:158-167 (`bootstrap_means`) -/
structure Boot where
  idx : Nat → Nat → Nat → List (List Nat)

/-- The contract on the stream: `resamples` rows of `n` indices, each `< n`. -/
def Boot.Lawful (B : Boot) : Prop :=
  ∀ s r n, (B.idx s r n).length = r ∧ ∀ row ∈ B.idx s r n, row.length = n ∧ ∀ j ∈ row, j < n

/-- One draw job: its manifest's fields (`load_job`, scmd/eval/v5e_cli.py:993-1022) and its `draws.jsonl`.
`samplerClass` is the manifest's `sampler.class` and `printedBy` whether it carries `printed_by` (the code-tree
job's rendered text layer, `v5e_score.TEXT_LAYER_KEY`). -/
structure Job where
  arm : String
  runTier : Option String
  seed : Nat
  epochsCompleted : Option Nat
  runEpochs : Option Nat
  identity : String
  populationSha : Option String
  ablation : Option String := none
  draws : List Scmd.Store.DrawRecord
  samplerClass : Option String := none
  printedBy : Bool := false

/-- @mirror scmd.eval.v5e_score.TREE_SAMPLER -/
def treeSampler : String := "TreeSampler"

/-- `require_text_layer` passes: a `TreeSampler` job carries its printed text layer (`printed_by`), and no draw is an
`ok` tree with neither a text nor a `decode_error` (never rendered and printed). Otherwise `load_job` raises
`ScoreError`, re-raised as `SystemExit`: exit 1, nothing written. src: scmd/eval/v5e_score.py:99-116,
scmd/eval/v5e_cli.py:1001-1006 -/
def Job.textLayerOk (j : Job) : Bool :=
  (j.samplerClass != some treeSampler || j.printedBy) &&
    j.draws.all (fun d => !(d.treeStatus == some "ok" && d.text.isNone && d.decodeError.isNone))

/-- A raw (unprinted) A4 tree job is refused. -/
theorem textLayer_refuses_raw_tree (j : Job) (h : j.samplerClass = some treeSampler) (hp : j.printedBy = false) :
    j.textLayerOk = false := by
  simp [Job.textLayerOk, h, hp]

/-- The stanza's fields the scorer reads (`[<stage>.thresholds]`, `--gates`/`--stage`). src:
doc/v6-gates-draft-2026-10-19.toml:121-171 -/
structure Stanza where
  θ : S50Thresholds
  arms : List String
  seeds : List Nat
  armsByTier : List (String × String)
  controlTier : String
  epochs : Nat
  epochsFallback : Option Nat := none
  drawHosts : List String
  populationsSha : List (String × String)
  bridgeSlice : String := "mathlib"
  deriving DecidableEq

/-- One control's counts (`load_controls`, scmd/eval/v5e_cli.py:1083-1110). -/
structure Control where
  n : Nat
  accepted : Nat
  populationSha : Option String

/-- A gate file's parsed contents: for each stage holding a NON-EMPTY `[<stage>.thresholds]`, its stanza
(`thresholds(load_gates(path), stage)`, `scmd/report/queries.py:587-602`). A stage absent here is one `_gate`
refuses. -/
abbrev GateFile := List (String × Stanza)

/-- What the campaign directory, the gate files and the population fixture hold. -/
structure Campaign where
  /-- every gate file a command may name, keyed by the path as given (`--gates`; `""` reads
  `defaultGatesPath`), with its parsed contents. A path not here does not exist: `load_gates` raises. -/
  gateFiles : List (String × GateFile)
  /-- the population fixture's entry at the key (`--population`, `--population-key`): its names, sha, `final`. Read
  only when the command names `--population` (`popOf`). -/
  popNames : List String
  popSha : String
  popFinal : Bool
  popKey : String
  /-- `P.names_sha`: the sha256 of the names joined by `\n` (`v5e_population.py:69-70`), the External's own hash, a
  parameter as `Boot` is. It names the population read without `--population`. -/
  sha256 : String → String := fun _ => ""
  /-- `floor.json`'s `reachable` and its `population_sha`, when a floor exists. -/
  floor : Option (List String × Option String)
  jobs : List Job
  /-- every `verdicts/**/*.jsonl` file, as records -/
  verdictFiles : List (List Scmd.Store.VerdictRecord)
  r9 : List (String × Bool)
  gold : Option Control
  corrupt : Option Control
  /-- `bridge_check`'s mean paired difference, or `none` when it refused (another campaign's product). -/
  bridgeGain : Option Rat
  boot : Boot
  /-- `ptr/*.json` at the epoch-16 checkpoint: `((arm, seed), ratio)`, `none` when the file records no ratio
  (`cmd_v5e_score`, `v5e_cli.py:1144-1148`). Each is a row whose verdict is `fail` below
  `pointer_emission_ratio_epoch16_min` (`v5e_score.py:665-677`). -/
  ptr16 : List ((String × Nat) × Option Rat) := []

/-- `v5e-score`'s argv (empty = the default). src: scmd/eval/v5e_cli.py:1452-1474 (`v5e-score`'s parser) -/
structure ScoreCmd where
  campaign : String := ""
  population : String := ""
  populationKey : String := ""
  floor : String := ""
  r9 : String := ""
  gates : String := ""
  stage : String := "S43f"
  bridgeReference : String := ""
  bridgeReferenceSampler : String := ""
  bridgeReferenceColumn : String := ""
  out : String := ""
  deriving DecidableEq, Repr, Inhabited

/-- A stage alone is the command `v5e-score --stage <stage>` with every other flag at its default (no `--gates`, so
`config/gates.toml`; no `--population`, so the jobs' targets). Kept so a statement written against the round-2
`predictScore c stage` still reads, as that command. -/
instance : Coe String ScoreCmd := ⟨fun s => { stage := s }⟩

def ScoreCmd.argv (c : ScoreCmd) : List String :=
  let opt (flag v : String) : List String := if v.isEmpty then [] else [flag, v]
  ["python", "-m", "scmd.eval.cli", "v5e-score"] ++ opt "--campaign" c.campaign ++ opt "--population" c.population ++
    opt "--population-key" c.populationKey ++ opt "--floor" c.floor ++ opt "--r9" c.r9 ++ opt "--gates" c.gates ++
    ["--stage", c.stage] ++ opt "--bridge-reference" c.bridgeReference ++
    opt "--bridge-reference-sampler" c.bridgeReferenceSampler ++
    opt "--bridge-reference-column" c.bridgeReferenceColumn ++ opt "--out" c.out

/-! ## The gate file a command names — `scmd/eval/v5e_cli.py:57-67` (`_gate`) -/

/-- `load_gates(None)`'s path: `config/gates.toml` (`scmd/report/queries.py:596`). -/
def defaultGatesPath : String := "config/gates.toml"

/-- The only file holding an S50 stanza at `47b70ba`: the UNSIGNED draft. -/
def draftGatesPath : String := "doc/v6-gates-draft-2026-10-19.toml"

/-- The gate file a command reads: `--gates`, or the default when it is empty (`load_gates(path or None)`). -/
def gatePath (gates : String) : String := if gates.isEmpty then defaultGatesPath else gates

/-- The stanza a command reads: `[<stage>.thresholds]` of the file it names. `none` — no such file, or no non-empty
stanza for the stage there — is `_gate`'s `SystemExit` (exit 1, before any campaign file is read). -/
def stanzaAt (c : Campaign) (gates stage : String) : Option Stanza :=
  (c.gateFiles.lookup (gatePath gates)).bind (·.lookup stage)

/-- The S50 stanzas the campaign's gate files hold, one per file holding one. -/
def Campaign.s50Stanzas (c : Campaign) : List Stanza := c.gateFiles.filterMap (fun f => f.2.lookup "S50")

/-- The stages `config/gates.toml` holds a non-empty `[<stage>.thresholds]` for at `47b70ba` (48 of them; executed
2026-10-24: `tomllib.load(open('config/gates.toml','rb'))`, keys whose `thresholds` is non-empty). No `S50`.
src: config/gates.toml @ 47b70ba -/
def defaultGatesStages : List String :=
  ["S0b", "S1", "S10", "S11", "S12", "S13", "S14", "S15", "S16", "S17", "S18", "S19", "S2", "S20", "S21", "S22",
   "S23", "S24", "S25", "S26", "S27", "S28", "S29", "S3", "S30", "S31", "S33", "S34", "S37", "S38", "S4", "S40",
   "S41", "S42", "S43", "S43c", "S43d", "S43e", "S43f", "S43h", "S5", "S6", "S7", "S7b", "S7c", "S8", "S8b", "S9"]

theorem defaultGatesStages_length : defaultGatesStages.length = 48 := rfl

/-- `config/gates.toml` at `47b70ba` has no S50 stanza. -/
theorem s50_not_in_default : "S50" ∉ defaultGatesStages := by decide

/-- The campaign's default gate file is `config/gates.toml` as it stands at `47b70ba`: every stage it holds a
stanza for is one of `defaultGatesStages`. -/
def DefaultGatesAt47b70ba (c : Campaign) : Prop :=
  ∀ st ∈ (c.gateFiles.lookup defaultGatesPath).getD [], st.1 ∈ defaultGatesStages

theorem mem_of_lookup_gen {α β : Type} [BEq α] [LawfulBEq α] {k : α} {v : β} :
    ∀ {m : List (α × β)}, m.lookup k = some v → (k, v) ∈ m
  | [], h => by cases h
  | (k', v') :: m, h => by
    simp only [List.lookup] at h
    by_cases hk : k = k'
    · subst hk
      simp only [beq_self_eq_true] at h
      cases h
      exact List.mem_cons_self ..
    · have : (k == k') = false := by simpa using hk
      simp only [this] at h
      exact List.mem_cons_of_mem _ (mem_of_lookup_gen h)

/-- **Without `--gates`, `--stage S50` reads `config/gates.toml` and finds no stanza.** -/
theorem stanzaAt_default_none (c : Campaign) (hc : DefaultGatesAt47b70ba c) :
    stanzaAt c "" "S50" = none := by
  unfold stanzaAt
  have hp : gatePath "" = defaultGatesPath := rfl
  rw [hp]
  cases hf : c.gateFiles.lookup defaultGatesPath with
  | none => rfl
  | some f =>
    simp only [Option.bind_some]
    cases hs : f.lookup "S50" with
    | none => rfl
    | some st =>
      have hm := mem_of_lookup_gen hs
      have := hc _ (by rw [hf]; exact hm)
      exact absurd this s50_not_in_default

/-- A command's stanza for S50, when it reads one, is one the gate files hold. -/
theorem stanzaAt_mem (c : Campaign) (gates : String) {st : Stanza} (h : stanzaAt c gates "S50" = some st) :
    st ∈ c.s50Stanzas := by
  unfold stanzaAt at h
  cases hf : c.gateFiles.lookup (gatePath gates) with
  | none => rw [hf] at h; cases h
  | some f =>
    rw [hf] at h
    simp only [Option.bind_some] at h
    exact List.mem_filterMap.2 ⟨(gatePath gates, f), mem_of_lookup_gen hf, h⟩

/-- The population a score reads (`cmd_v5e_score`, `v5e_cli.py:1130-1139`). -/
structure Pop where
  names : List String
  sha : String
  final : Bool
  key : String

/-- Sorted, as Python's `sorted` sorts `str` (by code point). -/
def sortStrings (xs : List String) : List String := xs.mergeSort (fun a b => decide (a < b) || a == b)

/-- `cmd_v5e_score`'s population: with `--population`, the fixture's entry (`names`, `names_sha256`, `final`);
without, the SORTED UNION of the jobs' targets, its `names_sha`, `final = False`. The key is the campaign's. -/
def popOf (c : Campaign) (population : String) (jobs : List Job) : Pop :=
  if population.isEmpty then
    let names := sortStrings (jobs.flatMap (fun j => j.draws.map (·.target))).eraseDups
    { names := names, sha := c.sha256 ("\n".intercalate names), final := false, key := c.popKey }
  else { names := c.popNames, sha := c.popSha, final := c.popFinal, key := c.popKey }

/-- `load_jobs`: with `--population`, a job whose manifest recorded ANOTHER (non-empty) population sha is not read;
without it every job is (`v5e_cli.py:968-990`, `:1136-1139`). -/
def jobsRead (c : Campaign) (population : String) : List Job :=
  if population.isEmpty || c.popSha.isEmpty then c.jobs
  else c.jobs.filter (fun j => match j.populationSha with | some s => s.isEmpty || s == c.popSha | none => true)

/-! ## The computation — `scmd/eval/v5e_score.py:551-946` (`s43f_measurements`) on the single-run rule -/

/-- A job's label: the stage's arm for its run tier (`arms_by_tier`), `+<ablation>` for an evaluation control;
`none` when the table cannot name it (`ScoreError`, exit 1). Without a table the view's arm. src:
scmd/eval/v5e_score.py:239-297 (`label_jobs`, `_label_jobs`) -/
def labelOf (st : Stanza) (j : Job) : Option String :=
  let base : Option String :=
    if st.armsByTier.isEmpty then some j.arm
    else j.runTier.bind (fun t => st.armsByTier.lookup t)
  base.map (fun b => match j.ablation with | some a => b ++ "+" ++ a | none => b)

/-- The control arm's name. src: scmd/eval/v5e_score.py:259-297 -/
def controlOf (st : Stanza) : Option String :=
  if st.armsByTier.isEmpty then (if st.controlTier.isEmpty then some "none" else none)
  else if st.controlTier.isEmpty then
    (if (st.armsByTier.map Prod.snd).contains "none" then some "none" else none)
  else st.armsByTier.lookup st.controlTier

/-- A job joined to the verdicts: label, seed and per-target verdicts. -/
structure Joined where
  label : String
  job : Job
  perTarget : List (String × List Verdict)

/-- `(n, c)` of a target in a joined job (`Job.nc`, scmd/eval/v5e_score.py:88-90). -/
def Joined.nc (j : Joined) (k : String) : Nat × Nat := counts ((j.perTarget.lookup k).getD [])

/-- The headline job rule: no ablation, a run epoch count the stanza names, and the LAST epoch drawn
(`epochs_completed == run_epochs`). src: scmd/eval/v5e_score.py:584-590. (A v6 run that ends at a STEP count rather
than an epoch boundary reads `epochs_completed < run_epochs` and has no headline job: `runs_complete` fails.) -/
def isHeadline (st : Stanza) (j : Job) : Bool :=
  j.ablation.isNone && (match j.runEpochs, j.epochsCompleted with
    | some r, some e => (r == st.epochs || st.epochsFallback == some r) && e == r
    | _, _ => false)

/-- Keys of a list, kept in first-seen order. -/
def keysOf {α β : Type} [BEq α] (xs : List (α × β)) : List α := (xs.map Prod.fst).eraseDups

/-- The arithmetic mean of a list of rationals; `0` over none (Python raises; never reached on a non-empty
complement). -/
def meanQ (xs : List Rat) : Rat := if xs.isEmpty then 0 else xs.foldl (· + ·) 0 / (xs.length : Rat)

/-- The bootstrap's resampled means of `g`, read off the stream. src: scmd/eval/v5e_score.py:158-167 -/
def bootMeans (B : Boot) (seed resamples : Nat) (g : List Rat) : List Rat :=
  (B.idx seed resamples g.length).map (fun row => meanQ (row.map (fun j => g.getD j 0)))

/-- A measured value of `measurements.json`, as the observable reads it (`num` exact: a JSON number is a decimal).
`alts` is never read back: a PREDICTED value that admits any of several strings (an exact boundary of the rule). -/
inductive MVal
  | num (q : Rat)
  | str (s : String)
  | bool (b : Bool)
  | null
  | other (json : String)
  | alts (xs : List String)
  deriving DecidableEq, Repr, Inhabited

/-- One row of `measurements.json` (`_row`, scmd/report/s16.py:40-44): key, measured value, verdict. A PREDICTED
row with `verdict = ""` does not predict the verdict, one with `measured = null` does not predict the value. -/
structure Row where
  key : String
  measured : MVal
  verdict : String
  deriving DecidableEq, Repr, Inhabited

/-- What comes back: the exit code and, when `measurements.json` was written, its rows. -/
structure ScoreObs where
  exit : Nat
  rows : Option (List Row)
  deriving DecidableEq, Repr, Inhabited

/-- `eval.<stage>_…`: `stage_keys`'s renaming of `eval.s43f_…`. src: scmd/eval/v5e_cli.py:70-84 -/
def stageKey (stage name : String) : String := "eval." ++ stage.toLower ++ "_" ++ name

/-- A pass/fail validity row: its verdict is predicted, its value is not. -/
def okRow (stage name : String) (ok : Bool) : Row :=
  { key := stageKey stage name, measured := .null, verdict := if ok then "pass" else "fail" }

/-- A numeric row: its value is predicted, its verdict is not. -/
def numRow (key : String) (q : Rat) : Row := { key := key, measured := .num q, verdict := "" }


/-- A job's `per_target.jsonl` column: `<label>.seed<s>.e<epochs_completed>` (`None` when the manifest records no
epoch). src: scmd/eval/v5e_cli.py:1187-1191 -/
def Joined.column (j : Joined) : String :=
  j.label ++ ".seed" ++ toString j.job.seed ++ ".e" ++
    (match j.job.epochsCompleted with | some e => toString e | none => "None")

/-- What the validity pass gives: the map the decision reads (`valid`), the rows the model predicts, and whether
any row `s43f_measurements` emits on the way is a `fail` — the validity rows, `r9_in_band.<arm>` (one per arm the
`--r9` file names), the epoch-16 stop clause, the two controls', the bridge's (`bridge_n` refused, `bridge_pass`).
src: scmd/eval/v5e_score.py:583-774 -/
structure ValidityOut where
  valid : List (String × Bool)
  rows : List Row
  failed : Bool

/-- The validity map and its predicted rows, under the stanza the command read, for its population and the jobs it
read. src: scmd/eval/v5e_score.py:583-774 -/
def validity (c : Campaign) (st : Stanza) (pop : Pop) (jobs : List Job) (stage : String) (headline : List Joined)
    (comp : List String) : ValidityOut :=
  let θ := st.θ
  -- runs complete: over the (arm, seed) pairs the stanza ASKS for, and their run epochs only (v5e_score.py:593-597)
  let want := st.arms.flatMap (fun a => st.seeds.map (fun s => (a, s)))
  let hit (p : String × Nat) : Option Joined := headline.find? (fun j => j.label == p.1 && j.job.seed == p.2)
  let have_ := want.filter (fun p => (hit p).isSome)
  let runEp := (have_.filterMap (fun p => (hit p).bind (·.job.runEpochs))).eraseDups
  let runsOk := have_.length == want.length && runEp.length == 1
  -- draw hosts: with `draw_hosts`, every (epoch, seed) group on one card among them; without, every job on ONE
  -- card (v5e_score.py:599-627)
  let hostOk :=
    if st.drawHosts.isEmpty then (jobs.map (·.identity)).eraseDups.length == 1
    else
      let groupsSplit := jobs.any (fun j => jobs.any (fun j' =>
        j.epochsCompleted == j'.epochsCompleted && j.seed == j'.seed && j.identity != j'.identity))
      let outside := jobs.any (fun j => !st.drawHosts.contains ((j.identity.splitOn "|").headD ""))
      !jobs.isEmpty && !groupsSplit && !outside
  -- population sha (the population's own sha joins the set only when it has one)
  let wantSha := (st.populationsSha.lookup pop.key).getD ""
  let shas := ((jobs.map (fun j => j.populationSha.getD "None")) ++
    (if pop.sha.isEmpty then [] else [pop.sha])).eraseDups
  let shaOk := !wantSha.isEmpty && shas == [wantSha] && pop.final
  -- draws min
  let cnts := headline.flatMap (fun j => comp.map (fun t => (j.nc t).1))
  let drawsOk : Option Bool := match cnts with
    | [] => none
    | x :: xs => some (θ.drawsMin ≤ xs.foldl min x)
  -- unverified
  let vs := headline.flatMap (fun j => pop.names.flatMap (fun t => (j.perTarget.lookup t).getD []))
  let unv := vs.countP (· == .unverified)
  let unvOk : Option Bool :=
    if vs.isEmpty then none else some (decide (((unv : Rat) / (vs.length : Rat)) ≤ θ.unverifiedFracMax))
  -- conflicts
  let conf := (readVerdicts c.verdictFiles).2
  let confOk := decide (conf ≤ θ.verdictConflictsMax)
  -- r9: validity reads every arm; a ROW (failing when false) exists only for an arm the --r9 file names
  let r9 := st.arms.map (fun a => ("r9." ++ a, (c.r9.lookup a).getD false))
  let r9Fail := st.arms.any (fun a => c.r9.lookup a == some false)
  -- the epoch-16 stop clause (a row per ptr file, failing below the bound or without a ratio)
  let ptrFail := c.ptr16.any (fun x => match x.2 with
    | some r => decide (r < θ.pointerEmissionRatioEpoch16Min)
    | none => true)
  -- controls (declared by gold_accept_frac_min): the gold fraction ROUNDED TO 6 DECIMALS before the bound
  -- (`v = round(accepted / n, 6)`, v5e_score.py:529-530; `Scmd.Score.round6`)
  let ctl (k : Control → Bool) : Option Control → Bool
    | some x => x.populationSha == some pop.sha && x.n != 0 && k x
    | none => false
  let goldOk := ctl (fun x => decide (θ.goldAcceptFracMin ≤ round6 x.accepted x.n)) c.gold
  let corruptOk := ctl (fun x => decide (x.accepted ≤ θ.corruptAcceptedMax)) c.corrupt
  -- the bridge (on the bridge slice)
  let onBridge := pop.key == st.bridgeSlice
  let bridgeOk := bridgePasses θ c.bridgeGain
  let valid : List (String × Bool) :=
    [("runs_complete", runsOk), ("draw_host", hostOk), ("population_sha", shaOk),
     ("draws_min", drawsOk.getD false), ("unverified_frac", unvOk.getD false), ("verdict_conflicts", confOk)] ++
    r9 ++ [("controls." ++ pop.key, goldOk && corruptOk)] ++ (if onBridge then [("bridge", bridgeOk)] else [])
  let rows : List Row :=
    [okRow stage "runs_complete" runsOk, okRow stage "draw_host" hostOk, okRow stage "population_sha" shaOk,
     okRow stage "verdict_conflicts" confOk] ++
    (match drawsOk with | some b => [okRow stage "draws_min" b] | none => []) ++
    (match unvOk with | some b => [okRow stage "unverified_frac" b] | none => []) ++
    (if onBridge then [okRow stage "bridge_pass" bridgeOk] else [])
  { valid := valid, rows := rows,
    failed := !runsOk || !hostOk || !shaOk || drawsOk == some false || unvOk == some false || !confOk || r9Fail ||
      ptrFail || !(goldOk && corruptOk) || (onBridge && !bridgeOk) }

/-- The single-run decision rows for the arms with a gain, as `decide_single` branches on `holm`:
* `holm = true` — the raw p Holm-adjusted over the family, `rejects` iff the adjusted p is below alpha, and a
  `single_p_holm` row;
* `holm = false` — `rejects` iff the percentile interval (`ciOf` of the same resampled means) excludes 0, and no
  `single_p_holm` row.
Each `better`/`worse`/`undecided` is exact, with both readings admitted at an exact boundary (adjusted p = alpha;
an interval endpoint = 0; `|gain| = min_abs_gain`). src: scmd/eval/v5e_score.py:308-366, 857-908 -/
def decisionRows (c : Campaign) (st : Stanza) (stage : String) (unread : Bool) (gains : List (String × List Rat)) :
    List Row :=
  let θ := st.θ
  let per := gains.map (fun (a, g) =>
    let stats := bootMeans c.boot θ.decisionSeed θ.decisionResamples g
    let m := meanQ g
    (a, m, pTwoSided stats m, ciOf stats θ.decisionCi))
  let adj := holmAdjust (per.map (fun (a, _, p, _) => (a, p)))
  let readName : Read → String
    | .better => "better" | .worse => "worse" | .undecided => "undecided"
  per.flatMap (fun (a, m, p, ci) =>
    let ph := (adj.lookup a).getD 1
    let rejects : Bool :=
      if θ.holm then holmRejects θ ph else !(decide (ci.1 ≤ 0) && decide (0 ≤ ci.2))
    let edge : Bool :=
      if θ.holm then decide (ph = θ.alpha) else (decide (ci.1 = 0) || decide (ci.2 = 0))
    let alts : List String :=
      if unread then ["undecided"]
      else
        let both := [readName (singleRead θ true m), readName (singleRead θ false m)]
        let flip := if decide (Rat.abs m = θ.minAbsGain) then
            [readName (singleRead { θ with minAbsGain := 0 } rejects m),
             readName (singleRead { θ with minAbsGain := Rat.abs m + 1 } rejects m)]
          else []
        (if edge then both else [readName (singleRead θ rejects m)]) ++ flip
    [numRow (stageKey stage ("single_gain." ++ a)) m, numRow (stageKey stage ("single_p." ++ a)) p] ++
      (if θ.holm then [numRow (stageKey stage ("single_p_holm." ++ a)) ph] else []) ++
      [{ key := stageKey stage ("single_verdict." ++ a), measured := .alts alts.eraseDups, verdict := "" }])

/-- Label and join every job read: `none` when the stage's arm table cannot name one (`label_jobs`, `ScoreError`)
or a draw index repeats (`join`). -/
def labelJoin (st : Stanza) (vmap : List ((String × String) × String)) (jobs : List Job) : Option (List Joined) :=
  jobs.mapM (fun j => do
    let l ← labelOf st j
    let per ← join j.draws vmap
    pure ({ label := l, job := j, perTarget := per } : Joined))

/-- **The scorer's prediction** for a command: the rows the model predicts and whether `cmd_v5e_score` exits 1 having
written them. `none`: it refuses before writing (exit 1) — no stanza for `--stage` in the file `--gates` names
(`_gate`), a code-tree job without its text layer (`require_text_layer`), a job its stage's arm table cannot name, no
control or a control outside `arms`, a floor drawn over another population, two headline jobs for one (arm, seed), a
repeated draw index, or a one-seed stanza with gains and `min_abs_gain ≤ 0`. The population is `popOf`'s: the
fixture's with `--population`, the jobs' targets without. src: scmd/eval/v5e_cli.py:1120-1203,
scmd/eval/v5e_score.py:551-946 -/
def predictScore (c : Campaign) (i : ScoreCmd) : Option (List Row × Bool) := do
  let st ← stanzaAt c i.gates i.stage
  let θ := st.θ
  -- jobs drawn over another population are not read, and only when `--population` is given (`load_jobs`)
  let jobs := jobsRead c i.population
  -- a code-tree job must be read through its printed layer (`load_job` → `require_text_layer`)
  if !jobs.all Job.textLayerOk then none
  let pop := popOf c i.population jobs
  let (vmap, _) := readVerdicts c.verdictFiles
  let joined ← labelJoin st vmap jobs
  -- a floor over another population is refused
  match c.floor with
  | some (_, some s) => if s != pop.sha then none else pure ()
  | _ => pure ()
  let control ← controlOf st
  -- the control arm must be one of the stage's arms (v5e_score.py:574-575)
  if !st.arms.contains control then none
  let headline := joined.filter (fun j => isHeadline st j.job)
  let keys := headline.map (fun j => (j.label, j.job.seed))
  if keys.eraseDups.length != keys.length then none
  let floorHit := (c.floor.map Prod.fst).getD []
  let comp := pop.names.filter (fun t => !floorHit.contains t)
  let v := validity c st pop jobs i.stage headline comp
  let unread := v.valid.any (fun x => !x.2)
  -- pass@32 tables on the complement (every complement target must carry n > 32)
  let table (j : Joined) : Option (List (String × Rat)) :=
    if comp.isEmpty || comp.any (fun t => (j.nc t).1 ≤ kHeadline) then none
    else comp.mapM (fun t => (passAtK? (j.nc t).1 (j.nc t).2 kHeadline).map (fun f => (t, f.toRat)))
  let tables := headline.filterMap (fun j => (table j).map (fun tb => ((j.label, j.job.seed), tb)))
  let passRows := tables.map (fun ((a, s), tb) =>
    numRow ("eval.pass32_v5e_complement." ++ a ++ ".seed" ++ toString s) (meanQ (tb.map Prod.snd)))
  let floorRow : List Row := match c.floor with
    | some (r, _) =>
      if pop.names.isEmpty then []
      else [numRow ("eval.ambient_floor_v5e_" ++ pop.key)
              (((pop.names.filter (fun t => r.contains t)).length : Rat) / (pop.names.length : Rat))]
    | none => []
  -- the paired gains, every (arm, seed) with both tables (v5e_score.py:827-838)
  let pairGain (a : String) (s : Nat) : Option (List Rat) :=
    match tables.lookup (a, s), tables.lookup (control, s) with
    | some ta, some tc => some (comp.map (fun t => (ta.lookup t).getD 0 - (tc.lookup t).getD 0))
    | _, _ => none
  let gainRows := st.arms.flatMap (fun a =>
    if a == control then []
    else st.seeds.filterMap (fun s => (pairGain a s).map (fun g =>
      numRow (stageKey i.stage ("paired_gain." ++ a ++ ".seed" ++ toString s)) (meanQ g))))
  -- the single-run rule (one seed); the two-seed rule's rows are not predicted
  let single := st.seeds.length == 1
  let s0 := st.seeds.headD 0
  let gains : List (String × List Rat) := st.arms.filterMap (fun a =>
    if a == control then none else (pairGain a s0).map (fun g => (a, g)))
  if single && !gains.isEmpty && decide (θ.minAbsGain ≤ 0) then none
  let decRows := if single then decisionRows c st i.stage unread gains else []
  -- per_target.jsonl: two jobs writing one column exit 1 AFTER measurements.json (v5e_cli.py:1187-1191)
  let cols := joined.map Joined.column
  let clash := cols.eraseDups.length != cols.length
  pure (v.rows ++ passRows ++ floorRow ++ gainRows ++ decRows, v.failed || clash)

/-- The rows the model predicts, when `measurements.json` is written. -/
def predictRows (c : Campaign) (i : ScoreCmd) : Option (List Row) := (predictScore c i).map Prod.fst

/-! ## The External -/

abbrev surface : Core.Surface := { Input := ScoreCmd, Obs := ScoreObs }

def actuator : Core.Actuator surface :=
  { id := "v5e-score", channel := .exec, admits := fun c => !c.stage.isEmpty }

/-- A number within `10⁻⁶` of the exact value. -/
def closeQ (a b : Rat) : Bool := decide (Rat.abs (a - b) ≤ 1 / 1000000)

/-- A predicted row against the observed rows: the observed row of its key carries a value within tolerance (a
number within `10⁻⁶`, a string among the admitted ones) and, where predicted, the verdict. -/
def Row.matchesIn (p : Row) (rows : List Row) : Bool :=
  match rows.find? (·.key == p.key) with
  | none => false
  | some r =>
    (match p.measured with
     | .num q => (match r.measured with | .num x => closeQ q x | _ => false)
     | .alts xs => (match r.measured with | .str s => xs.contains s | _ => false)
     | _ => true) &&
    (p.verdict.isEmpty || p.verdict == r.verdict)

/-- The prediction: the exit code `cmd_v5e_score` returns and the predicted rows — `1` with the rows when some row it
writes is a `fail` (or `per_target.jsonl` meets a column twice), `0` with the rows otherwise, `1` and nothing on a
refusal. src: scmd/eval/v5e_cli.py:1202 (`return 1 if any(m["verdict"] == "fail" for m in rows) else 0`) -/
def predict (c : Campaign) (i : ScoreCmd) : ScoreObs :=
  match predictScore c i with
  | some (rs, failed) => { exit := if failed then 1 else 0, rows := some rs }
  | none => { exit := 1, rows := none }

/-- The tolerance: the same exit code, and every predicted row matched. Rows the model does not predict (the
report-only rows, the controls' and the bridge's detail, the epoch-16 stop clause) are not compared — but their
verdicts are in the predicted exit code. -/
def near (_ : ScoreCmd) (p o : ScoreObs) : Bool :=
  p.exit == o.exit && match p.rows, o.rows with
    | some ps, some rs => ps.all (·.matchesIn rs)
    | some _, none => false
    | none, _ => true

/-- The domain: the single-run rule's stage (S50); the two-seed rule (`[S43f]`, `decide`) is not modelled. The
stanza is the one the command's `--gates` file holds (`stanzaAt`; none at the default path at `47b70ba`, which is
predicted refused, `default_gates_refused`); `holm` is the stanza's, and both of `decide_single`'s branches are. -/
def domain : Core.Domain surface := fun i => actuator.admits i && i.stage == "S50"

/-- The scorer's model: the campaign does not change under a score. -/
def model : Core.Model surface :=
  { MState := Campaign, predict := predict, next := fun c _ => c, near := near }

/-- **The scorer link** — a premise: inside the domain, `v5e-score` exits as the model says, and every row the model
predicts is in `measurements.json` within tolerance. -/
def ScoreLink (E : Core.External surface) (R : E.State → Campaign → Prop) : Prop :=
  Core.Link E model domain R

/-- A written score exits 1 exactly when the model finds a failing row: never 0 over a `fail`. -/
theorem predict_exit {c : Campaign} {i : ScoreCmd} {rs : List Row} {b : Bool}
    (h : predictScore c i = some (rs, b)) : predict c i = { exit := if b then 1 else 0, rows := some rs } := by
  simp [predict, h]

/-- Under the link, every row the exact computation predicts is in the observed `measurements.json`. -/
theorem rows_observed {E : Core.External surface} {R : E.State → Campaign → Prop} (hL : ScoreLink E R)
    {s s' : E.State} {c : Campaign} (hR : R s c) {i : ScoreCmd} (hD : domain i = true) {o : ScoreObs}
    (hstep : E.step s i o s') {ps : List Row} (hp : predictRows c i = some ps) :
    ∃ rows, o.rows = some rows ∧ ∀ p ∈ ps, p.matchesIn rows = true := by
  obtain ⟨⟨ps', b⟩, hps, hpe⟩ := Option.map_eq_some_iff.1 hp
  cases hpe
  have ⟨hn, _⟩ := hL s c i o s' hD hR hstep
  have hn' : near i (predict c i) o = true := hn
  rw [predict_exit hps] at hn'
  simp only [near, Bool.and_eq_true] at hn'
  cases ho : o.rows with
  | none => rw [ho] at hn'; cases hn'.2
  | some rows =>
    rw [ho] at hn'
    exact ⟨rows, rfl, fun p hp' => List.all_eq_true.1 hn'.2 p hp'⟩

/-- Under the link, a written score with a failing row exits 1 (as `cmd_v5e_score` does), not 0. -/
theorem exit_observed {E : Core.External surface} {R : E.State → Campaign → Prop} (hL : ScoreLink E R)
    {s s' : E.State} {c : Campaign} (hR : R s c) {i : ScoreCmd} (hD : domain i = true) {o : ScoreObs}
    (hstep : E.step s i o s') {rs : List Row} {b : Bool} (hp : predictScore c i = some (rs, b)) :
    o.exit = if b then 1 else 0 := by
  have ⟨hn, _⟩ := hL s c i o s' hD hR hstep
  have hn' : near i (predict c i) o = true := hn
  rw [predict_exit hp] at hn'
  simp only [near, Bool.and_eq_true, beq_iff_eq] at hn'
  exact hn'.1.symm

/-- An arm's single-run gain row is the exact mean of its paired gains. -/
theorem gain_row_exact (c : Campaign) (st : Stanza) (stage : String) (gains : List (String × List Rat)) (a : String)
    (g : List Rat) (hg : (a, g) ∈ gains) :
    numRow (stageKey stage ("single_gain." ++ a)) (meanQ g) ∈ decisionRows c st stage false gains := by
  simp only [decisionRows, List.mem_flatMap]
  exact ⟨_, List.mem_map.2 ⟨(a, g), hg, rfl⟩, by simp⟩

/-- An UNREAD campaign (some validity row fails) admits only `undecided` for every arm: the verdict rows of
`decisionRows … true` admit nothing else, under either branch of `holm`. -/
theorem unread_undecided (c : Campaign) (st : Stanza) (stage : String) (gains : List (String × List Rat)) (r : Row)
    (hr : r ∈ decisionRows c st stage true gains) (xs : List String) (hx : r.measured = .alts xs) :
    xs = ["undecided"] := by
  simp only [decisionRows, ↓reduceIte, List.mem_flatMap, List.mem_map] at hr
  obtain ⟨_, ⟨_, _, rfl⟩, hr⟩ := hr
  rcases List.mem_append.1 hr with hr | hr
  · rcases List.mem_append.1 hr with hr | hr
    · simp only [List.mem_cons, List.mem_nil_iff, or_false] at hr
      rcases hr with rfl | rfl <;> cases hx
    · split at hr
      · simp only [List.mem_cons, List.mem_nil_iff, or_false] at hr
        subst hr; cases hx
      · cases hr
  · simp only [List.mem_cons, List.mem_nil_iff, or_false] at hr
    subst hr
    cases hx
    rfl

/-! ## The S50 draft stanza and the A0 hand-off at `run_tier` -/

/-- The S50 draft's stanza (UNSIGNED; its arm/tier names are PLACEHOLDERS, the file says so).
src: doc/v6-gates-draft-2026-10-19.toml:121-171 (`arms` :123, `seeds` :124, `arms_by_tier` :125, `control_tier`
:126, `epochs` :127, `populations_sha` :134, `draw_hosts` :150, `bridge_slice` :168) -/
def s50DraftStanza : Stanza where
  θ := s50Draft
  arms := ["a0", "a1", "a4", "a8"]
  seeds := [1]
  armsByTier := [("pilot40m-v6-a0", "a0"), ("pilot40m-v6-a1", "a1"), ("pilot40m-v6-a4", "a4"),
    ("pilot40m-v6-a8", "a8")]
  controlTier := "pilot40m-v6-a0"
  epochs := 24
  drawHosts := ["node1"]
  populationsSha :=
    [("mathlib", "135bf23ead101e5cce80bbfc1d19f53944a23d6e793ca20b9a58c29d1d5e8516"),
     ("p2m", "6d3f7cac366b64252d846a84f5e78ef8234eda33d4d000d9060ccd0a247aa37c"),
     ("ns_euler", "7ef7aa08c90107115a346caa8a3596b4bf56f9e289c746d7c96a9468d5196810"),
     ("init", "e5b10f8a935304bc088ccf9ad0895d465b848657ab59b635d28182cb497f2513"),
     ("std", "ffc398cce496caa35a25a35bdb6e9ee4497cafef082053c50fa4faf5266e8f31")]
  bridgeSlice := "mathlib"

/-- **The S50 stanza the gate files hold**: the draft's (`s50DraftStanza`, below) unless some file holds another, then
the first other. So `c.stanza = s50DraftStanza` says every S50 stanza any gate file holds is the draft's
(`stanza_eq_draft`), which is what "scored under the draft" means once the stanza is read from the file a command
names. -/
def Campaign.stanza (c : Campaign) : Stanza := (c.s50Stanzas.find? (· != s50DraftStanza)).getD s50DraftStanza

/-- `c.stanza = s50DraftStanza` exactly when every S50 stanza the files hold is the draft's. -/
theorem stanza_eq_draft {c : Campaign} (h : c.stanza = s50DraftStanza) :
    ∀ st ∈ c.s50Stanzas, st = s50DraftStanza := by
  intro st hst
  unfold Campaign.stanza at h
  cases hf : c.s50Stanzas.find? (· != s50DraftStanza) with
  | none =>
    have := List.find?_eq_none.1 hf st hst
    simpa using this
  | some x =>
    rw [hf] at h
    have hx := List.find?_some hf
    simp only [Option.getD_some] at h
    subst h
    simp at hx

/-- The run tier a draw job of the pinned A0 launch records: `configs/pilot40m-v6-none.toml`'s `run.tier`, written
into the job's manifest as `run_tier` by `v5e-draw` (`spec.tier`). The same label is the GPU launch's
(`ScmdReal.Gpu.pilotLaunch`'s `tierLabel`). src: configs/pilot40m-v6-none.toml:8-9; scmd/eval/v5e_cli.py:560 -/
def a0RunTier : String := "pilot40m-v6-none"

/-- The draft's control resolves: `control_tier` is in `arms_by_tier`, its arm `a0` is one of `arms`. -/
theorem s50Draft_control : controlOf s50DraftStanza = some "a0" ∧ s50DraftStanza.arms.contains "a0" = true := by
  decide

/-- The A0 launch's tier is NOT a key of the draft's `arms_by_tier` (whose a0 key is the placeholder
`pilot40m-v6-a0`). -/
theorem a0RunTier_not_in_draft : s50DraftStanza.armsByTier.lookup a0RunTier = none := by decide

/-- A1's real tier is a key (the draft's comment: "a1's is configs/pilot40m-v6-a1.toml's real run.tier"). -/
theorem a1RunTier_in_draft : s50DraftStanza.armsByTier.lookup "pilot40m-v6-a1" = some "a1" := by decide

/-- `label_jobs` cannot name an A0 job under the draft table. -/
theorem labelOf_a0 (j : Job) (h : j.runTier = some a0RunTier) : labelOf s50DraftStanza j = none := by
  have hne : s50DraftStanza.armsByTier.isEmpty = false := by decide
  simp only [labelOf, hne, Bool.false_eq_true, ↓reduceIte, h, Option.bind_some, a0RunTier_not_in_draft,
    Option.map_none]

theorem mapM_none {α β : Type} {f : α → Option β} :
    ∀ {xs : List α} {x : α}, x ∈ xs → f x = none → xs.mapM f = none
  | [], _, hx, _ => absurd hx List.not_mem_nil
  | y :: ys, x, hx, h => by
    rcases List.mem_cons.1 hx with rfl | hx'
    · simp [List.mapM_cons, h]
    · cases hf : f y with
      | none => simp [List.mapM_cons, hf]
      | some b => simp [List.mapM_cons, hf, mapM_none hx' h]

/-- **The hand-off currently fails at `run_tier`.** A command reading the draft stanza (`--gates
doc/v6-gates-draft-2026-10-19.toml`) over a campaign that holds any job of the pinned A0 launch (read: drawn over the
scored population, or `--population` not given) is refused: `label_jobs` raises `ScoreError` ("run_tier
'pilot40m-v6-none' is not in arms_by_tier"), `cmd_v5e_score` exits 1, and nothing is written. Nothing in the draft
fixes it until its `arms_by_tier` names the launch's tier. -/
theorem a0_handoff_refused (c : Campaign) (i : ScoreCmd) (hst : stanzaAt c i.gates i.stage = some s50DraftStanza)
    {j : Job} (hj : j ∈ c.jobs) (ht : j.runTier = some a0RunTier)
    (hpop : j.populationSha = none ∨ j.populationSha = some c.popSha) :
    predictScore c i = none := by
  have hmem : j ∈ jobsRead c i.population := by
    unfold jobsRead
    split
    · exact hj
    · refine List.mem_filter.2 ⟨hj, ?_⟩
      rcases hpop with h | h <;> simp [h]
  have hl : ∀ vm, labelJoin s50DraftStanza vm (jobsRead c i.population) = none := by
    intro vm
    exact mapM_none hmem (by simp [labelOf_a0 j ht])
  unfold predictScore
  simp only [hst, Option.bind_eq_bind, Option.bind_some]
  by_cases htl : (jobsRead c i.population).all Job.textLayerOk = true
  · simp only [htl, Bool.not_true, Bool.false_eq_true, ↓reduceIte, hl]
    rfl
  · simp only [htl, Bool.not_false, ↓reduceIte]
    rfl

/-- …and the scorer's prediction is exit 1 with no `measurements.json`. -/
theorem a0_handoff_exit (c : Campaign) (i : ScoreCmd) (hst : stanzaAt c i.gates i.stage = some s50DraftStanza)
    {j : Job} (hj : j ∈ c.jobs) (ht : j.runTier = some a0RunTier)
    (hpop : j.populationSha = none ∨ j.populationSha = some c.popSha) :
    predict c i = { exit := 1, rows := none } := by
  simp [predict, a0_handoff_refused c i hst hj ht hpop]

/-- A command with no stanza for its stage is refused before anything else (`_gate`). -/
theorem no_stanza_refused (c : Campaign) (i : ScoreCmd) (h : stanzaAt c i.gates i.stage = none) :
    predict c i = { exit := 1, rows := none } := by
  simp [predict, predictScore, h]

/-- **`v5e-score --stage S50` without `--gates` is refused at `47b70ba`**: it reads `config/gates.toml`, which holds
no `[S50.thresholds]`, so `_gate` exits 1 before any campaign file is read. The command is IN the domain
(`default_s50_in_domain`), so every observation of it that wrote rows, or exited 0, refutes `ScoreLink`. -/
theorem default_gates_refused (c : Campaign) (hc : DefaultGatesAt47b70ba c) (i : ScoreCmd) (hg : i.gates = "")
    (hs : i.stage = "S50") : predict c i = { exit := 1, rows := none } := by
  apply no_stanza_refused
  rw [hg, hs]
  exact stanzaAt_default_none c hc

theorem default_s50_in_domain (i : ScoreCmd) (hs : i.stage = "S50") : domain i = true := by
  simp [domain, actuator, hs]

/-- The prediction depends on `--gates`: on a campaign whose default file is `47b70ba`'s and whose draft file holds
the draft stanza, the default command reads no stanza and the draft's reads the draft. -/
theorem stanza_depends_on_gates (c : Campaign) (hc : DefaultGatesAt47b70ba c)
    (hd : c.gateFiles.lookup draftGatesPath = some [("S50", s50DraftStanza)]) :
    stanzaAt c "" "S50" = none ∧ stanzaAt c draftGatesPath "S50" = some s50DraftStanza := by
  refine ⟨stanzaAt_default_none c hc, ?_⟩
  have hp : gatePath draftGatesPath = draftGatesPath := rfl
  simp [stanzaAt, hp, hd]

/-- Under "every S50 stanza the gate files hold is the draft's" (`c.stanza = s50DraftStanza`), an S50 command over a
campaign holding a job of the A0 launch is refused whatever `--gates` it names: no stanza, or the draft's. -/
theorem a0_handoff_exit_any_gates (c : Campaign) (i : ScoreCmd) (hst : c.stanza = s50DraftStanza)
    (hs : i.stage = "S50") {j : Job} (hj : j ∈ c.jobs) (ht : j.runTier = some a0RunTier)
    (hpop : j.populationSha = none ∨ j.populationSha = some c.popSha) :
    predict c i = { exit := 1, rows := none } := by
  cases h : stanzaAt c i.gates i.stage with
  | none => exact no_stanza_refused c i h
  | some st =>
    have hm : st ∈ c.s50Stanzas := stanzaAt_mem c i.gates (by rw [← hs]; exact h)
    have heq := stanza_eq_draft hst st hm
    subst heq
    exact a0_handoff_exit c i h hj ht hpop

/-! ## The chain: draw → verify → score -/

/-- A verdict line is a verifier observation: the request named its target (key, constant, module), its text hashes
to the line's `proof_sha` (`sha`, the sha256 of the text AS DRAWN, `v5e_verify.proof_sha`: the External's function),
and the verdict read back is the line's. -/
def LineObserved (sha : String → String) (x : Core.Observation Scmd.Verify.surface)
    (r : Scmd.Store.VerdictRecord) : Prop :=
  x.input.target.key = r.target ∧ x.input.target.constId = r.const ∧ x.input.target.module = r.module ∧
    x.input.proof.map (fun p => sha p.text) = some r.proofSha ∧ x.obs.name = r.verdict

/-- Which TEXT CONTROL a draw-card observation is: `v5e-draw --gold` (the positive control, `controls/<slice>/gold`)
or `v5e-draw --gold-corrupt K` (the negative one, `controls/<slice>/corrupt`); a model draw is neither. In
`ScmdReal` it is read off the observation's instruction (`ScmdReal.Pipeline.obsControlKind`). src:
scmd/eval/v5e_cli.py:567-614, 1075-1110 -/
inductive ControlKind
  | gold | corrupt
  deriving DecidableEq, Repr

/-- open: the campaign the scorer reads IS what the draw card and the verifier External answered.
(1) every draw job's `draws.jsonl` is a MODEL-DRAW observation's records (`kindOf o = none`; `drawsOf` reads the
card's observable — in `ScmdReal`, `Gpu.Observable`'s `drawn _ records` — into the store's record type);
(2) every line of every verdict file under `verdicts/` is a verifier observation (`LineObserved`);
(3) the gold control's `(n, accepted)` is `controlCounts` of a `--gold` observation's records (`kindOf o = some
.gold`; in `ScmdReal`, `Gpu.Obs.controlled`, predicted by `Gpu.Setup.controlRecords`) against the verifier's verdicts
on them, and (4) the corrupt control's of a `--gold-corrupt` observation's (`some .corrupt`) — so the
`controls.<slice>` validity row (`gold_accept_frac_min`, `corrupt_accepted_max`) reads the controls the plan ran,
not any draw. The manifest fields (arm, run tier, seed, epochs, identity, population sha), the floor, the r9 and ptr
files and the bridge reference are NOT covered: they stay model state. Nothing checks this coupling — `v5e-score`
reads files, not the processes that wrote them — so it is a claim, the premise of `accepted_is_observed` and
`controls_observed`. -/
def CampaignIsObservedClaim {O : Type} (drawsOf : O → Option (List Scmd.Store.DrawRecord))
    (kindOf : O → Option ControlKind) (drawObs : List O)
    (verifyLog : List (Core.Observation Scmd.Verify.surface)) (sha : String → String) (c : Campaign) : Prop :=
  (∀ j ∈ c.jobs, ∃ o ∈ drawObs, kindOf o = none ∧ drawsOf o = some j.draws) ∧
  (∀ f ∈ c.verdictFiles, ∀ r ∈ f, ∃ x ∈ verifyLog, LineObserved sha x r) ∧
  (∀ g, c.gold = some g → ∃ o ∈ drawObs, kindOf o = some .gold ∧ ∃ ds vf, drawsOf o = some ds ∧
    (∀ r ∈ vf, ∃ x ∈ verifyLog, LineObserved sha x r) ∧ (g.n, g.accepted) = controlCounts ds (readVerdicts [vf]).1) ∧
  (∀ g, c.corrupt = some g → ∃ o ∈ drawObs, kindOf o = some .corrupt ∧ ∃ ds vf, drawsOf o = some ds ∧
    (∀ r ∈ vf, ∃ x ∈ verifyLog, LineObserved sha x r) ∧ (g.n, g.accepted) = controlCounts ds (readVerdicts [vf]).1)

/-- **Every success the scorer counts is an `accepted` the verifier External answered** for that target, under the
coupling claim. With `Scmd.Verify.accepted_sound` (under `VerifyLink`) that observation's candidate proves its
target: draw → verify → score composes. -/
theorem accepted_is_observed {O : Type} {drawsOf : O → Option (List Scmd.Store.DrawRecord)}
    {kindOf : O → Option ControlKind} {drawObs : List O}
    {verifyLog : List (Core.Observation Scmd.Verify.surface)} {sha : String → String} {c : Campaign}
    (hC : CampaignIsObservedClaim drawsOf kindOf drawObs verifyLog sha c) {d : Scmd.Store.DrawRecord}
    (h : drawVerdict (readVerdicts c.verdictFiles).1 d = .accepted) :
    ∃ x ∈ verifyLog, x.input.target.key = d.target ∧ x.obs = .accepted := by
  obtain ⟨s, v, _, hm, hv⟩ := drawVerdict_accepted h
  obtain ⟨f, hf, r, hr, hk, hrv⟩ := readVerdicts_mem hm
  obtain ⟨x, hx, ht, _, _, _, hname⟩ := hC.2.1 f hf r hr
  refine ⟨x, hx, ?_, ?_⟩
  · rw [ht]; exact (Prod.mk.inj hk).1
  · have h1 : verdictOfName x.obs.name = x.obs := by
      simp [verdictOfName, Scmd.Verify.Verdict.ofName_name]
    rw [hname, hrv, hv] at h1
    exact h1.symm

/-- **The validity row's controls are the controls the plan ran**: under the coupling claim, the gold control the
scorer reads comes from a `--gold` observation and the corrupt control from a `--gold-corrupt` one, each with its
verdicts observed, whatever else the campaign holds. -/
theorem controls_observed {O : Type} {drawsOf : O → Option (List Scmd.Store.DrawRecord)}
    {kindOf : O → Option ControlKind} {drawObs : List O}
    {verifyLog : List (Core.Observation Scmd.Verify.surface)} {sha : String → String} {c : Campaign}
    (hC : CampaignIsObservedClaim drawsOf kindOf drawObs verifyLog sha c) :
    (∀ g, c.gold = some g → ∃ o ∈ drawObs, kindOf o = some .gold) ∧
      (∀ g, c.corrupt = some g → ∃ o ∈ drawObs, kindOf o = some .corrupt) := by
  refine ⟨fun g hg => ?_, fun g hg => ?_⟩
  · obtain ⟨o, ho, hk, _⟩ := hC.2.2.1 g hg
    exact ⟨o, ho, hk⟩
  · obtain ⟨o, ho, hk, _⟩ := hC.2.2.2 g hg
    exact ⟨o, ho, hk⟩

/-- No headline job is read off a control: every job's draws are a model-draw observation's. -/
theorem jobs_not_controls {O : Type} {drawsOf : O → Option (List Scmd.Store.DrawRecord)}
    {kindOf : O → Option ControlKind} {drawObs : List O}
    {verifyLog : List (Core.Observation Scmd.Verify.surface)} {sha : String → String} {c : Campaign}
    (hC : CampaignIsObservedClaim drawsOf kindOf drawObs verifyLog sha c) :
    ∀ j ∈ c.jobs, ∃ o ∈ drawObs, kindOf o = none ∧ drawsOf o = some j.draws := hC.1

end Scmd.Score.External
