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

**WP-O (2026-10-24, `v6/wp-o-s50pkg @ 590cf20`).** Lines marked [wp-o] are file:line AT commit `590cf20` of branch
`v6/wp-o-s50pkg` in `~/LeanDLLM-s50pkg` (`Scmd.Verify.wpoCommit`; `tools/check-pins.sh` checks the commit and the
named functions' lines); unmarked lines are `47b70ba`. Four changes,
modelled here (the fourth: **the accept rule** — `verify_citations = "on"` makes every verdict file read, and the tree
gold control, carry the citation check's rule, `acceptRuleOk`, `validity_accept_rule`, `treeControlOk_needs_rule`):
* **R11 at the scorer (#33).** A stanza's `tree_arms` (and any arm drawn by a `TreeSampler`) are read through the
  TREE view: the slice's tree gold control (`TreeDoc`) is a validity row `tree_gold_accept_frac.<slice>`, and when it
  fails the tree arms — only they — are `undecided` (`ValidityOut.armUnread`, `unreadOf`). Proved:
  `tree_arm_decided_needs_control`, `declared_tree_arm_decided_needs_control`, and for what the scorer actually writes
  under `ScoreLink`, `observed_tree_arm_needs_control`; `Scmd.Tree.GoldControl.r11Scorer` closes `R11ScorerClaim`.
* **The verdict key carries the BASE digest (#20), and the lookup is BASE-AWARE (round 8).** `readVerdicts3` keys
  `(target, proof_sha, base)`; every draw record — flat (`base_fields`, `v5e_draw.py:483`) and code-tree
  (`tree_record`, `:508`) — carries its `base`, and `drawVerdict` reads `lookup3` of the record's own `base`
  (`verdict_of`, `v5e_score.py:138`; `VerdictMap.lookup`, `v5e_verify.py:1137`), so one text verified under two BASEs
  is answered per BASE (`twoBase_lookup`). Only a record WITHOUT a `base` falls back to the two-part key, refused
  where two BASEs disagree (`lookupRefused`, `drawRefused`; `VerifyError` → exit 1).
* **The bridge's accept rule is report-only and NOT modelled.** `eval.s50_bridge_reference_rule`
  (`v5e_score.py:1082`, emitted as `eval.s43f_bridge_reference_rule` and renamed under the draft) carries
  `{arm, reference, mixed}` from `load_bridge_reference`'s `reference_rule` (`v5e_cli.py:1209`; `BRIDGE_RULE_PRE_S50`
  :1206 when the reference's meta records none). It is in no `required_measurements`, the model predicts no row for
  it, so it is never compared; the bridge reference stays model state (`bridgeGain`). A bridge that mixes accept
  rules is therefore disclosed by the Python and invisible here — recorded, not closed.
* **Provenance (#23).** Every input is hashed (`InputFile`, the `input_sha256` row: a sidecar mismatch leaves every
  arm unread) and a verdict file whose sidecar disagrees is refused. `CampaignIsObservedClaim` then splits into
  computed hash checks, ONE premise — sha256 collision resistance, the standard cryptographic assumption
  (`Sha256CollisionResistant`) — and two narrower open claims (`campaignIsObserved_of_parts`, `campaignIsObserved_of_cr`).

**The chain.** The campaign the scorer reads is the draw card's and the verifier's observations: that is
`CampaignIsObservedClaim` (open; its parts are below), and under it every success the scorer counts is an `accepted`
the verifier External answered (`accepted_is_observed`). **The hand-off at `run_tier`**: the FIXED S50 draft (WP-O) keys `arms_by_tier` by the
configs' real run tiers, so a job of the pinned A0 launch (`run_tier = "pilot40m-v6-none"`) is labelled `a0` and is
the control (`a0_handoff_label`, `a0_handoff_control`). The `47b70ba` draft keyed it by the placeholder
`pilot40m-v6-a0`, so `label_jobs` refused it and the command exited 1 with nothing written — kept as history
(`s50DraftStanza47b70ba`, `a0_handoff_refused_47b70ba`, `a0_handoff_exit_any_gates_47b70ba`).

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

/-- A verdict line's key (`verdict_key`, `scmd/lean/v5e_verify.py:1154` [wp-o]): `((target, proof_sha), base digest)` — `none` for a line without a
citation check. -/
abbrev VKey := (String × String) × Option String

def VerdictRecord.vkey (r : Scmd.Store.VerdictRecord) : VKey := ((r.target, r.proofSha), r.base)

/-- `read_verdicts` (WP-O): `(target, proof_sha, base) ↦ verdict` over several files, the FIRST answer kept, and the
number of keys two answers disagree on (verdict CONFLICTS: verification must be a function of (target, text,
BASE); two BASEs answering one text differently is not a conflict). src: scmd/lean/v5e_verify.py:1159 [wp-o]
(`read_verdicts`; `VerdictMap` :1089, `_put` :1105) -/
def readVerdicts3 (files : List (List Scmd.Store.VerdictRecord)) : List (VKey × String) × Nat :=
  let step := fun (acc : List (VKey × String) × List VKey) (r : Scmd.Store.VerdictRecord) =>
    let k := VerdictRecord.vkey r
    match acc.1.lookup k with
    | none => (acc.1 ++ [(k, r.verdict)], acc.2)
    | some v => if v == r.verdict then acc else (acc.1, if acc.2.contains k then acc.2 else acc.2 ++ [k])
  let (m, conf) := files.flatten.foldl step ([], [])
  (m, conf.length)

/-- The TWO-part map every pre-S50 lookup reads (`VerdictMap`'s `(target, proof_sha)` key): each three-part entry
projected; a two-part lookup takes the first, which is THE answer when every BASE agrees (`ambiguous` false). -/
def readVerdicts (files : List (List Scmd.Store.VerdictRecord)) : List ((String × String) × String) × Nat :=
  let (m, n) := readVerdicts3 files
  (m.map (fun (k, v) => (k.1, v)), n)

/-- A two-part key two BASEs answered differently: `VerdictMap` REFUSES its lookup (`VerifyError`, exit 1). -/
def ambiguous (m : List (VKey × String)) (k : String × String) : Bool :=
  ((m.filter (fun e => e.1.1 == k)).map (·.2)).eraseDups.length > 1

/-- `VerdictMap.lookup(target, proof_sha, base)` — the scorer's BASE-AWARE lookup (S50 #20, round 8).
src: scmd/lean/v5e_verify.py:1137 [wp-o] (`VerdictMap.lookup`), scmd/eval/v5e_score.py:138 [wp-o] (`verdict_of`).
* `base = some b` (a record carrying its BASE — a flat record's `base_fields`, a code-tree record's `tree_record`,
  `v5e_draw.py:483,508`): the line under `b`; a line written WITHOUT a citation check (`base` none) answers only when
  NO based line exists for the `(target, proof_sha)` (an old campaign). A based line under ANOTHER digest never
  answers.
* `base = none` (a record drawn before S50): the base-less line if there is one, else the two-part key — the first
  based answer, which is THE answer when every BASE agrees; where two BASEs disagree Python RAISES, and the scorer's
  refusal (`prep`, `lookupRefused`) fires before this value is ever read. -/
def lookup3 (m : List (VKey × String)) (t sha : String) : Option String → Option String
  | some b => match m.lookup ((t, sha), some b) with
    | some v => some v
    | none => if m.any (fun e => e.1.1 == (t, sha) && e.1.2.isSome) then none else m.lookup ((t, sha), none)
  | none => match m.lookup ((t, sha), none) with
    | some v => some v
    | none => ((m.find? (fun e => e.1.1 == (t, sha))).map (·.2))

/-- The lookup `VerdictMap` REFUSES (`VerifyError`, exit 1; `cmd_v5e_score` turns it into `SystemExit`): a record
WITHOUT a BASE, no base-less line for its `(target, proof_sha)`, and two BASEs that answered it differently. A record
carrying its BASE is never refused — one text verified under two BASEs (an `a0+deps_removed` job beside its `a0`
headline) is answered per BASE. src: scmd/lean/v5e_verify.py:1113,1137 [wp-o] (`_resolve`, `lookup`) -/
def lookupRefused (m : List (VKey × String)) (t sha : String) : Option String → Bool
  | some _ => false
  | none => (m.lookup ((t, sha), none)).isNone && ambiguous m (t, sha)

/-- A draw's verdict: `decode_error` when the draw carries a decode error or no text; else `lookup3` of
`(target, proof_sha, base)`, and `unverified` when no line answers it (never verified is never a pass) or the line
carries no sha (Python looks up `(target, None)`, which no verdict file holds). src: scmd/eval/v5e_score.py:152-175
[wp-o] (`join`, through `verdict_of` :138) -/
def drawVerdict (verdicts : List (VKey × String)) (d : Scmd.Store.DrawRecord) : Verdict :=
  match d.decodeError, d.text, d.proofSha with
  | none, some _, some sha => match lookup3 verdicts d.target sha d.base with
    | some v => verdictOfName v
    | none => .unverified
  | none, some _, none => .unverified
  | _, _, _ => .decodeError

/-- A draw the scorer's lookup refuses (`lookupRefused` of its key): only a decoded draw is looked up. -/
def drawRefused (verdicts : List (VKey × String)) (d : Scmd.Store.DrawRecord) : Bool :=
  match d.decodeError, d.text, d.proofSha with
  | none, some _, some sha => lookupRefused verdicts d.target sha d.base
  | _, _, _ => false

/-- `join`: per target, in draw order, each draw's `drawVerdict`. `none` when a draw index repeats for a target
(`ScoreError`: two jobs were concatenated). src: scmd/eval/v5e_score.py:118-140; `:152` [wp-o] -/
def join (draws : List Scmd.Store.DrawRecord) (verdicts : List (VKey × String)) :
    Option (List (String × List Verdict)) :=
  let keys := (draws.map (·.target)).eraseDups
  keys.mapM fun k =>
    let xs := (draws.filter (·.target == k)).map (fun d => (d.draw, drawVerdict verdicts d))
    let idx := xs.map Prod.fst
    if idx.eraseDups.length != idx.length then none
    else some (k, (xs.mergeSort (fun a b => decide (a.1 ≤ b.1))).map Prod.snd)

/-- `load_controls`' counts of one control job: draws marked `excluded` are skipped (never scored); each other draw
scores its `drawVerdict` (base-aware, `verdict_of`) against that control's verdict file; `(n, accepted)`.
src: scmd/eval/v5e_cli.py:1083-1110, and at `v6/wp-o-s50pkg @ 590cf20` `load_controls` :1263 (`verdict_of` :1289) [wp-o] -/
def controlCounts (draws : List Scmd.Store.DrawRecord) (verdicts : List (VKey × String)) : Nat × Nat :=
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
    ∀ (acc : List (VKey × String) × List VKey) (k : VKey) (v : String),
    (k, v) ∈ (rs.foldl (fun (acc : List (VKey × String) × List VKey) (r : Scmd.Store.VerdictRecord) =>
      match acc.1.lookup (VerdictRecord.vkey r) with
      | none => (acc.1 ++ [(VerdictRecord.vkey r, r.verdict)], acc.2)
      | some v => if v == r.verdict then acc
                  else (acc.1, if acc.2.contains (VerdictRecord.vkey r) then acc.2
                               else acc.2 ++ [VerdictRecord.vkey r])) acc).1 →
    (k, v) ∈ acc.1 ∨ ∃ r ∈ rs, VerdictRecord.vkey r = k ∧ r.verdict = v := by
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

/-- Every entry of the three-part map is some file's line. -/
theorem readVerdicts3_mem {files : List (List Scmd.Store.VerdictRecord)} {k : VKey} {v : String}
    (h : (k, v) ∈ (readVerdicts3 files).1) :
    ∃ f ∈ files, ∃ r ∈ f, VerdictRecord.vkey r = k ∧ r.verdict = v := by
  unfold readVerdicts3 at h
  simp only at h
  rcases readVerdicts_foldl files.flatten ([], []) k v h with h' | ⟨r, hr, h1, h2⟩
  · cases h'
  · obtain ⟨f, hf, hrf⟩ := List.mem_flatten.1 hr
    exact ⟨f, hf, r, hrf, h1, h2⟩

/-- Every entry of the verdict map is some file's line. -/
theorem readVerdicts_mem {files : List (List Scmd.Store.VerdictRecord)} {k : String × String} {v : String}
    (h : (k, v) ∈ (readVerdicts files).1) :
    ∃ f ∈ files, ∃ r ∈ f, (r.target, r.proofSha) = k ∧ r.verdict = v := by
  unfold readVerdicts at h
  simp only at h
  obtain ⟨⟨k3, v3⟩, hm, he⟩ := List.mem_map.1 h
  simp only [Prod.mk.injEq] at he
  obtain ⟨f, hf, r, hr, h1, h2⟩ := readVerdicts3_mem hm
  refine ⟨f, hf, r, hr, ?_, by rw [h2, he.2]⟩
  rw [← he.1, ← h1]
  rfl

/-- A `lookup` hit is an entry of the map (three-part keys). -/
theorem mem_of_lookupV {k : VKey} {v : String} :
    ∀ {m : List (VKey × String)}, m.lookup k = some v → (k, v) ∈ m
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
      exact List.mem_cons_of_mem _ (mem_of_lookupV h)

/-- `lookup3` answers with some entry of the map for the key's `(target, proof_sha)`. -/
theorem lookup3_mem {m : List (VKey × String)} {t sha : String} {b : Option String} {v : String}
    (h : lookup3 m t sha b = some v) : ∃ b', (((t, sha), b'), v) ∈ m := by
  have hl : ∀ {k : VKey} {w : String}, m.lookup k = some w → (k, w) ∈ m := fun hk => mem_of_lookupV hk
  cases b with
  | some b =>
    unfold lookup3 at h
    simp only at h
    cases h1 : m.lookup ((t, sha), some b) with
    | some w => rw [h1] at h; cases h; exact ⟨_, hl h1⟩
    | none =>
      rw [h1] at h
      simp only at h
      by_cases h2 : m.any (fun e => e.1.1 == (t, sha) && e.1.2.isSome) = true
      · rw [if_pos h2] at h; cases h
      · rw [if_neg h2] at h; exact ⟨_, hl h⟩
  | none =>
    unfold lookup3 at h
    simp only at h
    cases h1 : m.lookup ((t, sha), none) with
    | some w => rw [h1] at h; cases h; exact ⟨_, hl h1⟩
    | none =>
      rw [h1] at h
      simp only at h
      cases hf : m.find? (fun e => e.1.1 == (t, sha)) with
      | none => rw [hf] at h; cases h
      | some e =>
        rw [hf] at h
        simp only [Option.map_some, Option.some.injEq] at h
        have he := List.mem_of_find?_eq_some hf
        have hk : e.1.1 = (t, sha) := by simpa using List.find?_some hf
        refine ⟨e.1.2, ?_⟩
        rw [← h, ← hk]
        exact he

/-- An `accepted` draw verdict is a verdict line `accepted` for the draw's `(target, proof_sha)`, under some BASE. -/
theorem drawVerdict_accepted {m : List (VKey × String)} {d : Scmd.Store.DrawRecord}
    (h : drawVerdict m d = .accepted) :
    ∃ sha b v, d.proofSha = some sha ∧ (((d.target, sha), b), v) ∈ m ∧ verdictOfName v = .accepted := by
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
        cases hl : lookup3 m d.target sha d.base with
        | none => simp [hl] at h
        | some v =>
          simp only [hl] at h
          obtain ⟨b, hb⟩ := lookup3_mem hl
          exact ⟨sha, b, v, rfl, hb, h⟩

/-- **A draw carrying its BASE reads its own BASE's line** (`verdict_of`, round 8): with a line under `b`, that line
answers, whatever another BASE answered for the same text — the `a0` / `a0+deps_removed` case. -/
theorem lookup3_own_base {m : List (VKey × String)} {t sha b v : String}
    (h : m.lookup ((t, sha), some b) = some v) : lookup3 m t sha (some b) = some v := by
  simp [lookup3, h]

/-- **A based line under another digest never answers a based draw.** -/
theorem lookup3_other_base_none {m : List (VKey × String)} {t sha b : String}
    (hown : m.lookup ((t, sha), some b) = none) (hbased : m.any (fun e => e.1.1 == (t, sha) && e.1.2.isSome) = true) :
    lookup3 m t sha (some b) = none := by
  simp [lookup3, hown, hbased]

/-- **A based draw is never refused** by the lookup. -/
theorem lookupRefused_based (m : List (VKey × String)) (t sha b : String) : lookupRefused m t sha (some b) = false :=
  rfl

/-- One text verified under two BASEs (the draft campaign's `a0` / `a0+deps_removed` pair, round 8's
`test_s50_looks_each_draw_up_under_its_own_base`): accepted under one, `refused_citation` under the other. -/
def twoBaseMap : List (VKey × String) :=
  [((("T", "s"), some "b0"), "accepted"), ((("T", "s"), some "b1"), "refused_citation")]

/-- **Each draw is answered under its own BASE; a base-less draw is refused; a third BASE is unverified** —
`VerdictMap.lookup`'s three cases, computed. -/
theorem twoBase_lookup :
    lookup3 twoBaseMap "T" "s" (some "b0") = some "accepted" ∧
      lookup3 twoBaseMap "T" "s" (some "b1") = some "refused_citation" ∧
      lookupRefused twoBaseMap "T" "s" none = true ∧ lookup3 twoBaseMap "T" "s" (some "b2") = none := by decide

/-! ## The model state -/

/-- The bootstrap's index stream: for a seed, a resample count and a size `n`, the `resamples` rows of `n` indices
`numpy.random.default_rng(seed).integers(0, n, size=(resamples, n))` returns. The External's own randomness (PCG64),
a parameter, never re-derived. src: scmd/eval/v5e_score.py:158-167 (`bootstrap_means`) -/
structure Boot where
  idx : Nat → Nat → Nat → List (List Nat)

/-- The contract on the stream: `resamples` rows of `n` indices, each `< n`. -/
def Boot.Lawful (B : Boot) : Prop :=
  ∀ s r n, (B.idx s r n).length = r ∧ ∀ row ∈ B.idx s r n, row.length = n ∧ ∀ j ∈ row, j < n

/-- The fields of the slice's TREE gold control (`tools/measure/tree_gold_control.py`'s `control.json`) the scorer
reads (`load_tree_control`, `tree_control_rows`): `limit` is `0` when the run was not a `--limit` sample.
src: scmd/eval/v5e_score.py:797, :610 [wp-o] (`load_tree_control`, `tree_control_rows`) -/
structure TreeDoc where
  nTargets : Nat
  accepted : Nat
  source : String
  populationKey : String
  limit : Nat := 0
  refuseTreeComparisons : Bool
  viewId : Option String := none
  /-- the population's `names_sha256` the control recorded (`none`: written before `tree_gold_control.py` recorded
  it — then not compared, and the row says so) -/
  namesSha256 : Option String := none
  /-- the accept rule the control's verdicts were produced under (`citations`; `none` on a control written before
  S50 #20) -/
  citations : Option String := none
  deriving DecidableEq, Repr, Inhabited

/-- The accept rule one verdict file the scorer read was written under (`v5e_cli.verdict_rule`): its meta's
`citations` (`none` when the meta is absent or predates the field) and how many of its lines carry no BASE digest.
src: scmd/eval/v5e_cli.py:1308 [wp-o] (`verdict_rule`) -/
structure VerdictRule where
  citations : Option String
  unbased : Nat := 0
  deriving DecidableEq, Repr, Inhabited

/-- @mirror scmd.eval.v5e_score.CITATIONS_ON (`v5e_score.py:709` [wp-o]) -/
def citationsOn : String := "on"

/-- `accept_rule_row`'s verdict (S50 #20): under `verify_citations = "on"`, every verdict file read — the headline's,
the ablated jobs' and the slice's control verdicts — records `citations = "on"` and carries no line without a BASE,
and at least one was read; any other pre-registered rule is unknown to the scorer and fails.
src: scmd/eval/v5e_score.py:712 [wp-o] (`accept_rule_row`) -/
def acceptRuleOk (want : String) (rs : List VerdictRule) : Bool :=
  want == citationsOn && !rs.isEmpty && rs.all (fun r => r.citations == some citationsOn && r.unbased == 0)

/-- A verdict file of the old rule (no `citations`, or `off`) fails the accept-rule row. -/
theorem acceptRule_old_fails (rs : List VerdictRule) (r : VerdictRule) (hr : r ∈ rs)
    (h : r.citations ≠ some citationsOn) : acceptRuleOk citationsOn rs = false := by
  unfold acceptRuleOk
  cases hb : rs.all (fun r => r.citations == some citationsOn && r.unbased == 0) with
  | false => simp
  | true =>
    have := List.all_eq_true.1 hb r hr
    simp only [Bool.and_eq_true, beq_iff_eq] at this
    exact absurd this.1 h

/-- A verdict line without a BASE fails it too. -/
theorem acceptRule_unbased_fails (rs : List VerdictRule) (r : VerdictRule) (hr : r ∈ rs) (h : r.unbased ≠ 0) :
    acceptRuleOk citationsOn rs = false := by
  unfold acceptRuleOk
  cases hb : rs.all (fun r => r.citations == some citationsOn && r.unbased == 0) with
  | false => simp
  | true =>
    have := List.all_eq_true.1 hb r hr
    simp only [Bool.and_eq_true, beq_iff_eq] at this
    exact absurd this.2 h

/-- What a write-time sidecar says of an input file (`provenance_of`). -/
inductive SidecarStatus
  | verified | absent | mismatch | malformed
  deriving DecidableEq, Repr, Inhabited

/-- One input file the scorer read (#23, `provenance_of`): its path, the sha256 of its bytes as the scorer reads them
(the External's own hash, as `Campaign.sha256` is), and its `<file>.sha256` sidecar's digest — `none` when there is
no sidecar, the first whitespace-separated token lowercased (or a JSON object's `sha256`) otherwise.
src: scmd/common/sidecar.py:72 [wp-o] (`read_sha256_sidecar`; `parse_sha256_sidecar` :55), scmd/eval/v5e_score.py:755
[wp-o] (`provenance_of`) -/
structure InputFile where
  path : String
  sha256 : String
  recorded : Option String
  deriving DecidableEq, Repr, Inhabited

/-- A well-formed digest: 64 lowercase hex characters. -/
def hex64 (d : String) : Bool :=
  d.length == 64 && d.all (fun ch => ch.isDigit || (decide ('a' ≤ ch) && decide (ch ≤ 'f')))

/-- `provenance_of`'s status of one file: no sidecar `absent`; a malformed one `malformed`; equal `verified`;
else `mismatch` (the file changed after its writer hashed it). -/
def InputFile.status (f : InputFile) : SidecarStatus :=
  match f.recorded with
  | none => .absent
  | some r => if !hex64 r then .malformed else if r == f.sha256 then .verified else .mismatch

/-- `provenance_row`'s verdict: no sidecar disagrees with its file and none is malformed. An ABSENT sidecar is
recorded, not failed (sidecars postdate most files). -/
def provenanceOk (fs : List InputFile) : Bool :=
  fs.all (fun f => f.status != .mismatch && f.status != .malformed)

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
  /-- #23: the job's `draws.jsonl` as the scorer read and hashed it (`provenance_of`), with its write-time sidecar;
  `none` for a synthetic job. -/
  drawsFile : Option InputFile := none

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
  /-- `tree_arms` (WP-O, ruling #33/R11): the arms read through the TREE view. `[]` on every stanza before the WP-O
  draft. src: doc/v6-gates-draft-2026-10-19.toml (`tree_arms = ["a4"]`, WP-O 2026-10-24) -/
  treeArms : List String := []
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
  /-- R11 (#33): the slice's tree gold control (`controls/<slice>/tree_gold/control.json` or `--tree-gold-control`),
  `none` when absent. Read only when the stage has a tree arm. -/
  treeControl : Option TreeDoc := none
  /-- the population fixture entry's `view_id` (read only with `--population`). -/
  popViewId : Option String := none
  /-- #23: every input file the scorer read and hashed (`provenance_of`): the draws and manifests of every job, the
  verdict files, the controls, the floor, the tree control and the bridge reference, each with its sidecar. -/
  inputs : List InputFile := []
  /-- #23: the verdict files (`verdicts/**/*.jsonl`, in `verdictFiles`' order) as `read_verdicts` read and hashed
  them; a file whose sidecar disagrees with its bytes is REFUSED there (`check_sha256_sidecar`, `VerifyError`). -/
  verdictInputs : List InputFile := []
  /-- S50 #20: the accept rule of every verdict file read (`detail["accept_rule"]`: the `verdicts/**` files and the
  slice's control verdict files that exist), read iff the stanza sets `verify_citations`. -/
  verdictRules : List VerdictRule := []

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
  /-- the fixture entry's `view_id` (`--population` only). -/
  viewId : Option String := none

/-- Sorted, as Python's `sorted` sorts `str` (by code point). -/
def sortStrings (xs : List String) : List String := xs.mergeSort (fun a b => decide (a < b) || a == b)

/-- `cmd_v5e_score`'s population: with `--population`, the fixture's entry (`names`, `names_sha256`, `final`);
without, the SORTED UNION of the jobs' targets, its `names_sha`, `final = False`. The key is the campaign's. -/
def popOf (c : Campaign) (population : String) (jobs : List Job) : Pop :=
  if population.isEmpty then
    let names := sortStrings (jobs.flatMap (fun j => j.draws.map (·.target))).eraseDups
    { names := names, sha := c.sha256 ("\n".intercalate names), final := false, key := c.popKey }
  else { names := c.popNames, sha := c.popSha, final := c.popFinal, key := c.popKey, viewId := c.popViewId }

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
  /-- the predicted pass/fail rows, as (key, pass) -/
  specs : List (String × Bool)
  failed : Bool
  /-- R11 (#33): the arms unread on their OWN validity (the tree arms, when the slice's tree control fails); a
  failure in `valid` leaves every arm unread. -/
  armUnread : List String := []

/-- The predicted pass/fail rows: each an `okRow` (value not predicted, verdict predicted). -/
def ValidityOut.rows (v : ValidityOut) : List Row :=
  v.specs.map (fun (k, ok) => { key := k, measured := .null, verdict := if ok then "pass" else "fail" })

/-- A validity row predicts no value. -/
theorem ValidityOut.rows_null (v : ValidityOut) {r : Row} (h : r ∈ v.rows) : r.measured = .null := by
  obtain ⟨⟨k, ok⟩, _, rfl⟩ := List.mem_map.1 h
  rfl

/-- @mirror scmd.eval.v5e_score.TREE_CONTROL_SOURCE (`v5e_score.py:592` [wp-o]) — the only source that is the control. -/
def treeControlSource : String := "sidecar"

/-- R11's tree arms (`tree_arm_labels`): the stage's arms it DECLARES in `tree_arms`, and every arm one of whose jobs
(headline or ablated) was drawn by a `TreeSampler` — so a tree arm cannot escape its control by not being
declared. (Python sorts them; only membership is read.) src: scmd/eval/v5e_score.py:595 [wp-o] (`tree_arm_labels`) -/
def treeArmLabels (st : Stanza) (joined : List Joined) : List String :=
  let seen := (joined.filter (fun j => j.job.samplerClass == some treeSampler)).map
    (fun j => (j.label.splitOn "+").headD "")
  st.arms.filter (fun a => st.treeArms.contains a || seen.contains a)

/-- `tree_control_rows`' verdict (R11): the slice's tree gold control is present, of THIS slice, the sidecar path,
not a `--limit` sample, non-empty and the slice's size, its print-failure refusal not fired, of the population's
view (when both record one), and its six-decimal accepted fraction at least `gold_accept_frac_min`.
src: scmd/eval/v5e_score.py:610 [wp-o] (`tree_control_rows`: `names_sha256` and `citations` refusals included) -/
def treeControlOk (θ : S50Thresholds) (tc : Option TreeDoc) (pop : Pop) : Bool :=
  match tc with
  | none => false
  | some d =>
    d.populationKey == pop.key && d.source == treeControlSource && d.limit == 0 && d.nTargets != 0 &&
      (pop.names.isEmpty || d.nTargets == pop.names.length) && !d.refuseTreeComparisons &&
      (match pop.viewId, d.viewId with
       | some pv, some cv => pv.isEmpty || cv.isEmpty || pv == cv
       | _, _ => true) &&
      -- the population's identity: compared where both sides record it (`names_sha256`)
      (match d.namesSha256 with
       | some cs => pop.sha.isEmpty || cs.isEmpty || pop.sha == cs
       | none => true) &&
      -- S50 #20: under a stanza that pre-registers `verify_citations`, the control ran under the same rule
      (match θ.verifyCitations with
       | some w => d.citations == some w
       | none => true) &&
      decide (θ.goldAcceptFracMin ≤ round6 d.accepted d.nTargets)

/-- An absent tree control never passes. -/
theorem treeControlOk_none (θ : S50Thresholds) (pop : Pop) : treeControlOk θ none pop = false := rfl

/-- A passing tree control is present, the sidecar path's, unsampled, non-empty, unrefused, and at the bar. -/
theorem treeControlOk_some {θ : S50Thresholds} {tc : Option TreeDoc} {pop : Pop} (h : treeControlOk θ tc pop = true) :
    ∃ d, tc = some d ∧ d.populationKey = pop.key ∧ d.source = treeControlSource ∧ d.limit = 0 ∧ d.nTargets ≠ 0 ∧
      d.refuseTreeComparisons = false ∧ θ.goldAcceptFracMin ≤ round6 d.accepted d.nTargets := by
  cases tc with
  | none => cases h
  | some d =>
    simp only [treeControlOk, Bool.and_eq_true, beq_iff_eq, bne_iff_ne, ne_eq, Bool.not_eq_true',
      decide_eq_true_eq] at h
    exact ⟨d, rfl, h.1.1.1.1.1.1.1.1.1, h.1.1.1.1.1.1.1.1.2, h.1.1.1.1.1.1.1.2, h.1.1.1.1.1.1.2, h.1.1.1.1.2, h.2⟩

/-- **A tree control produced under the old accept rule never passes** under a stanza that pre-registers the citation
check (the draft's `verify_citations = "on"`): its `citations` must be the stanza's. -/
theorem treeControlOk_needs_rule {θ : S50Thresholds} {d : TreeDoc} {pop : Pop} {w : String}
    (hw : θ.verifyCitations = some w) (hc : d.citations ≠ some w) : treeControlOk θ (some d) pop = false := by
  have : (d.citations == some w) = false := by simp [hc]
  simp [treeControlOk, hw, this]

/-- A tree control of another population (by `names_sha256`, both recorded) never passes. -/
theorem treeControlOk_needs_population {θ : S50Thresholds} {d : TreeDoc} {pop : Pop} {cs : String}
    (hd : d.namesSha256 = some cs) (hp : pop.sha ≠ "") (hc : cs ≠ "") (hne : pop.sha ≠ cs) :
    treeControlOk θ (some d) pop = false := by
  have h1 : pop.sha.isEmpty = false := by simpa [String.isEmpty_iff] using hp
  have h2 : cs.isEmpty = false := by simpa [String.isEmpty_iff] using hc
  have h3 : (pop.sha == cs) = false := by simp [hne]
  simp [treeControlOk, hd, h1, h2, h3]

/-- The validity map and its predicted rows, under the stanza the command read, for its population and the jobs it
read. src: scmd/eval/v5e_score.py:583-774 -/
def validity (c : Campaign) (st : Stanza) (pop : Pop) (jobs : List Job) (stage : String) (headline : List Joined)
    (comp : List String) (tArms : List String := []) (control : String := "") : ValidityOut :=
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
  -- #23: the inputs' sha256 against their write-time sidecars (a mismatch or a malformed sidecar: every arm unread)
  let provOk := provenanceOk c.inputs
  -- R11 (#33): the tree view's own gold control, read iff the stage has a tree arm; failing, the tree arms are
  -- unread (and every arm, when the CONTROL arm is a tree arm)
  let hasTree := !tArms.isEmpty
  let tok := treeControlOk θ c.treeControl pop
  -- S50 #20: the accept rule every verdict file read was written under (a row iff the stanza sets the rule)
  let ruleOk : Option Bool := θ.verifyCitations.map (fun w => acceptRuleOk w c.verdictRules)
  let valid : List (String × Bool) :=
    [("runs_complete", runsOk), ("draw_host", hostOk), ("population_sha", shaOk),
     ("draws_min", drawsOk.getD false), ("unverified_frac", unvOk.getD false), ("verdict_conflicts", confOk),
     ("input_sha256", provOk)] ++
    (match ruleOk with | some b => [("accept_rule", b)] | none => []) ++
    r9 ++ [("controls." ++ pop.key, goldOk && corruptOk)] ++
    (if hasTree && !tok && tArms.contains control then [("tree_control." ++ pop.key, false)] else []) ++
    (if onBridge then [("bridge", bridgeOk)] else [])
  let k := stageKey stage
  let specs : List (String × Bool) :=
    [(k "runs_complete", runsOk), (k "draw_host", hostOk), (k "population_sha", shaOk),
     (k "verdict_conflicts", confOk), (k "input_sha256", provOk)] ++
    (match ruleOk with | some b => [(k "accept_rule", b)] | none => []) ++
    (match drawsOk with | some b => [(k "draws_min", b)] | none => []) ++
    (match unvOk with | some b => [(k "unverified_frac", b)] | none => []) ++
    (if hasTree then [(k ("tree_gold_accept_frac." ++ pop.key), tok)] else []) ++
    (if onBridge then [(k "bridge_pass", bridgeOk)] else [])
  { valid := valid, specs := specs,
    failed := !runsOk || !hostOk || !shaOk || drawsOk == some false || unvOk == some false || !confOk || r9Fail ||
      ptrFail || !(goldOk && corruptOk) || (onBridge && !bridgeOk) || !provOk || (hasTree && !tok) ||
      ruleOk == some false,
    armUnread := if hasTree && !tok then tArms else [] }

/-- The single-run decision rows for the arms with a gain, as `decide_single` branches on `holm`:
* `holm = true` — the raw p Holm-adjusted over the family, `rejects` iff the adjusted p is below alpha, and a
  `single_p_holm` row;
* `holm = false` — `rejects` iff the percentile interval (`ciOf` of the same resampled means) excludes 0, and no
  `single_p_holm` row.
Each `better`/`worse`/`undecided` is exact, with both readings admitted at an exact boundary (adjusted p = alpha;
an interval endpoint = 0; `|gain| = min_abs_gain`). src: scmd/eval/v5e_score.py:308-366, 857-908 -/
def decisionRows (c : Campaign) (st : Stanza) (stage : String) (unread : String → Bool)
    (gains : List (String × List Rat)) : List Row :=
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
      if unread a then ["undecided"]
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
def labelJoin (st : Stanza) (vmap : List (VKey × String)) (jobs : List Job) : Option (List Joined) :=
  jobs.mapM (fun j => do
    let l ← labelOf st j
    let per ← join j.draws vmap
    pure ({ label := l, job := j, perTarget := per } : Joined))

/-- What the scorer's refusals leave standing (`prep`): every job read, joined to the verdicts and labelled, and
the control arm. -/
structure Prep where
  joined : List Joined
  control : String

/-- The jobs a command reads and the population it scores. -/
def jobsOf (c : Campaign) (i : ScoreCmd) : List Job := jobsRead c i.population
def popI (c : Campaign) (i : ScoreCmd) : Pop := popOf c i.population (jobsOf c i)

/-- The refusals before any row is computed, in `cmd_v5e_score`'s order: a code-tree job without its text layer
(`require_text_layer`), a job the stage's arm table cannot name or a repeated draw index (`label_jobs`, `join`), a
declared tree arm outside `arms` (`tree_arm_labels`), a floor over another population, no control or a control
outside `arms`, two headline jobs for one (arm, seed). -/
def prep (c : Campaign) (i : ScoreCmd) (st : Stanza) : Option Prep := do
  -- jobs drawn over another population are not read, and only when `--population` is given (`load_jobs`)
  let jobs := jobsOf c i
  -- a code-tree job must be read through its printed layer (`load_job` → `require_text_layer`)
  if !jobs.all Job.textLayerOk then none
  let pop := popI c i
  let vmap := (readVerdicts3 c.verdictFiles).1
  let joined ← labelJoin st vmap jobs
  -- #23: `read_verdicts` refuses a verdict file its write-time sidecar disagrees with
  if !c.verdictInputs.all (fun f => f.recorded.all (· == f.sha256)) then none
  -- ruling #20 (round 8, `verdict_of`): a draw WITHOUT a BASE whose (target, proof_sha) two BASEs answered
  -- differently, with no base-less line, is refused (`VerdictMap.lookup` raises `VerifyError`); a draw carrying its
  -- BASE reads its own line and is never refused
  if jobs.any (fun j => j.draws.any (drawRefused vmap)) then none
  -- R11 (#33): a declared tree arm that is not one of the stage's arms is a stanza error (`tree_arm_labels`)
  if !st.treeArms.all st.arms.contains then none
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
  pure { joined := joined, control := control }

/-- The headline jobs (`isHeadline`). -/
def headlineOf (st : Stanza) (p : Prep) : List Joined := p.joined.filter (fun j => isHeadline st j.job)

/-- The floor's complement of the population: the targets pass@32 is read on. -/
def compOf (c : Campaign) (i : ScoreCmd) : List String :=
  let floorHit := (c.floor.map Prod.fst).getD []
  (popI c i).names.filter (fun t => !floorHit.contains t)

/-- The validity pass of a command (with the stage's tree arms and the control). -/
def validityOf (c : Campaign) (i : ScoreCmd) (st : Stanza) (p : Prep) : ValidityOut :=
  validity c st (popI c i) (jobsOf c i) i.stage (headlineOf st p) (compOf c i) (treeArmLabels st p.joined) p.control

/-- An arm is unread: some stanza-wide validity row fails, or its OWN (a tree arm's tree control, R11). -/
def unreadOf (c : Campaign) (i : ScoreCmd) (st : Stanza) (p : Prep) (a : String) : Bool :=
  (validityOf c i st p).valid.any (fun x => !x.2) || (validityOf c i st p).armUnread.contains a

/-- pass@32 tables on the complement (every complement target must carry n > 32). -/
def tableOf (comp : List String) (j : Joined) : Option (List (String × Rat)) :=
  if comp.isEmpty || comp.any (fun t => (j.nc t).1 ≤ kHeadline) then none
  else comp.mapM (fun t => (passAtK? (j.nc t).1 (j.nc t).2 kHeadline).map (fun f => (t, f.toRat)))

def tablesOf (c : Campaign) (i : ScoreCmd) (st : Stanza) (p : Prep) : List ((String × Nat) × List (String × Rat)) :=
  (headlineOf st p).filterMap (fun j => (tableOf (compOf c i) j).map (fun tb => ((j.label, j.job.seed), tb)))

def passRowsOf (c : Campaign) (i : ScoreCmd) (st : Stanza) (p : Prep) : List Row :=
  (tablesOf c i st p).map (fun ((a, s), tb) =>
    numRow ("eval.pass32_v5e_complement." ++ a ++ ".seed" ++ toString s) (meanQ (tb.map Prod.snd)))

def floorRowOf (c : Campaign) (i : ScoreCmd) : List Row :=
  let pop := popI c i
  match c.floor with
  | some (r, _) =>
    if pop.names.isEmpty then []
    else [numRow ("eval.ambient_floor_v5e_" ++ pop.key)
            (((pop.names.filter (fun t => r.contains t)).length : Rat) / (pop.names.length : Rat))]
  | none => []

/-- The paired gains, every (arm, seed) with both tables (v5e_score.py:827-838). -/
def pairGainOf (c : Campaign) (i : ScoreCmd) (st : Stanza) (p : Prep) (a : String) (s : Nat) : Option (List Rat) :=
  match (tablesOf c i st p).lookup (a, s), (tablesOf c i st p).lookup (p.control, s) with
  | some ta, some tc => some ((compOf c i).map (fun t => (ta.lookup t).getD 0 - (tc.lookup t).getD 0))
  | _, _ => none

def gainRowsOf (c : Campaign) (i : ScoreCmd) (st : Stanza) (p : Prep) : List Row :=
  st.arms.flatMap (fun a =>
    if a == p.control then []
    else st.seeds.filterMap (fun s => (pairGainOf c i st p a s).map (fun g =>
      numRow (stageKey i.stage ("paired_gain." ++ a ++ ".seed" ++ toString s)) (meanQ g))))

/-- The single-run rule's gains (one seed); the two-seed rule's rows are not predicted. -/
def gainsOf (c : Campaign) (i : ScoreCmd) (st : Stanza) (p : Prep) : List (String × List Rat) :=
  st.arms.filterMap (fun a =>
    if a == p.control then none else (pairGainOf c i st p a (st.seeds.headD 0)).map (fun g => (a, g)))

def decRowsOf (c : Campaign) (i : ScoreCmd) (st : Stanza) (p : Prep) : List Row :=
  if st.seeds.length == 1 then decisionRows c st i.stage (unreadOf c i st p) (gainsOf c i st p) else []

/-- Every row the command writes that the model predicts. -/
def rowsOf (c : Campaign) (i : ScoreCmd) (st : Stanza) (p : Prep) : List Row :=
  (validityOf c i st p).rows ++ passRowsOf c i st p ++ floorRowOf c i ++ gainRowsOf c i st p ++ decRowsOf c i st p

/-- The rows and the exit flag from what `prep` left: refused (`none`) for a one-seed stanza with gains and
`min_abs_gain ≤ 0`; `per_target.jsonl` meeting two jobs writing one column exits 1 AFTER `measurements.json`
(v5e_cli.py:1187-1191). -/
def finish (c : Campaign) (i : ScoreCmd) (st : Stanza) (p : Prep) : Option (List Row × Bool) :=
  if st.seeds.length == 1 && !(gainsOf c i st p).isEmpty && decide (st.θ.minAbsGain ≤ 0) then none
  else
    let cols := p.joined.map Joined.column
    some (rowsOf c i st p, (validityOf c i st p).failed || cols.eraseDups.length != cols.length)

/-- **The scorer's prediction** for a command: the rows the model predicts and whether `cmd_v5e_score` exits 1 having
written them. `none`: it refuses before writing (exit 1) — no stanza for `--stage` in the file `--gates` names
(`_gate`), or one of `prep`'s or `finish`'s refusals. The population is `popOf`'s: the fixture's with
`--population`, the jobs' targets without. src: scmd/eval/v5e_cli.py:1120-1203, scmd/eval/v5e_score.py:551-946 -/
def predictScore (c : Campaign) (i : ScoreCmd) : Option (List Row × Bool) := do
  let st ← stanzaAt c i.gates i.stage
  let p ← prep c i st
  finish c i st p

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
    numRow (stageKey stage ("single_gain." ++ a)) (meanQ g) ∈ decisionRows c st stage (fun _ => false) gains := by
  simp only [decisionRows, List.mem_flatMap]
  exact ⟨_, List.mem_map.2 ⟨(a, g), hg, rfl⟩, by simp⟩

/-- **Every verdict row of `decisionRows` is one arm's, and an UNREAD arm admits only `undecided`**: an `.alts` row is
`single_verdict.<a>` for an arm `a` with a gain, and when `a` is unread (`unread a`) it admits nothing but
`undecided`, under either branch of `holm`. -/
theorem decisionRows_alts (c : Campaign) (st : Stanza) (stage : String) (u : String → Bool)
    (gains : List (String × List Rat)) (r : Row) (hr : r ∈ decisionRows c st stage u gains) (xs : List String)
    (hx : r.measured = .alts xs) :
    ∃ a g, (a, g) ∈ gains ∧ r.key = stageKey stage ("single_verdict." ++ a) ∧ (u a = true → xs = ["undecided"]) := by
  simp only [decisionRows, List.mem_flatMap, List.mem_map] at hr
  obtain ⟨_, ⟨⟨a, g⟩, hag, rfl⟩, hr⟩ := hr
  rcases List.mem_append.1 hr with hr | hr
  · rcases List.mem_append.1 hr with hr | hr
    · simp only [List.mem_cons, List.mem_nil_iff, or_false] at hr
      rcases hr with rfl | rfl <;> cases hx
    · split at hr
      · simp only [List.mem_cons, List.mem_nil_iff, or_false] at hr
        subst hr; cases hx
      · cases hr
  · simp only [List.mem_cons, List.mem_nil_iff, or_false] at hr
    refine ⟨a, g, hag, by rw [hr], fun hu => ?_⟩
    rw [hr] at hx
    simp only [hu, ↓reduceIte, MVal.alts.injEq] at hx
    rw [← hx]
    rfl

/-- An UNREAD campaign (some validity row fails) admits only `undecided` for every arm: the verdict rows of
`decisionRows … (fun _ => true)` admit nothing else, under either branch of `holm`. -/
theorem unread_undecided (c : Campaign) (st : Stanza) (stage : String) (gains : List (String × List Rat)) (r : Row)
    (hr : r ∈ decisionRows c st stage (fun _ => true) gains) (xs : List String) (hx : r.measured = .alts xs) :
    xs = ["undecided"] := by
  obtain ⟨_, _, _, _, h⟩ := decisionRows_alts c st stage _ gains r hr xs hx
  exact h rfl

/-! ## R11 at the scorer (#33): a tree arm is never decided without its passing tree gold control -/

/-- The predicted rows' keys: `stageKey` is injective in the name. -/
theorem stageKey_inj {s a b : String} (h : stageKey s a = stageKey s b) : a = b := by
  unfold stageKey at h
  exact (String.append_right_inj _).1 h

theorem verdictKey_inj {s a b : String}
    (h : stageKey s ("single_verdict." ++ a) = stageKey s ("single_verdict." ++ b)) : a = b :=
  (String.append_right_inj _).1 (stageKey_inj h)

/-- The validity record's per-arm reading, definitionally. -/
theorem validity_armUnread (c : Campaign) (st : Stanza) (pop : Pop) (jobs : List Job) (stage : String)
    (headline : List Joined) (comp tArms : List String) (control : String) :
    (validity c st pop jobs stage headline comp tArms control).armUnread =
      if !tArms.isEmpty && !treeControlOk st.θ c.treeControl pop then tArms else [] := rfl

/-- **S50 #20 at the scorer: verdicts of the old accept rule leave every arm unread.** Under a stanza that
pre-registers `verify_citations = w`, a campaign holding any verdict file the citation check did not produce
(`acceptRuleOk w` fails: a meta without `citations = "on"`, or a line with no BASE) has the stanza-wide validity row
`accept_rule` failing — every arm `undecided`, the score failed (exit 1). -/
theorem validity_accept_rule (c : Campaign) (st : Stanza) (pop : Pop) (jobs : List Job) (stage : String)
    (headline : List Joined) (comp tArms : List String) (control : String) {w : String}
    (hw : st.θ.verifyCitations = some w) (hr : acceptRuleOk w c.verdictRules = false) :
    ("accept_rule", false) ∈ (validity c st pop jobs stage headline comp tArms control).valid ∧
      (validity c st pop jobs stage headline comp tArms control).failed = true := by
  simp [validity, hw, hr]

/-- **A declared tree arm is unread when the slice's tree control fails** (R11, `arm_unread`). -/
theorem unreadOf_tree (c : Campaign) (i : ScoreCmd) (st : Stanza) (p : Prep) {a : String}
    (ht : a ∈ treeArmLabels st p.joined) (hf : treeControlOk st.θ c.treeControl (popI c i) = false) :
    unreadOf c i st p a = true := by
  have hne : (treeArmLabels st p.joined).isEmpty = false := by
    cases h : treeArmLabels st p.joined with
    | nil => rw [h] at ht; cases ht
    | cons _ _ => rfl
  have hu : (validityOf c i st p).armUnread = treeArmLabels st p.joined := by
    simp only [validityOf, validity_armUnread, hne, hf, Bool.not_false, Bool.not_true, Bool.true_and, ↓reduceIte]
  simp only [unreadOf, hu, List.contains_iff_mem.2 ht, Bool.or_true]

/-- A declared tree arm that is one of the stage's arms is a tree arm. -/
theorem mem_treeArmLabels_declared {st : Stanza} {joined : List Joined} {a : String} (hd : a ∈ st.treeArms)
    (ha : a ∈ st.arms) : a ∈ treeArmLabels st joined := by
  unfold treeArmLabels
  exact List.mem_filter.2 ⟨ha, by simp [hd]⟩

/-- An arm with a gain is one of the stage's arms. -/
theorem gainsOf_arm {c : Campaign} {i : ScoreCmd} {st : Stanza} {p : Prep} {a : String} {g : List Rat}
    (h : (a, g) ∈ gainsOf c i st p) : a ∈ st.arms := by
  unfold gainsOf at h
  obtain ⟨a', ha', hx⟩ := List.mem_filterMap.1 h
  split at hx
  · cases hx
  · obtain ⟨g', _, he⟩ := Option.map_eq_some_iff.1 hx
    cases he
    exact ha'

/-- Every predicted row that is not a decision row predicts a number or nothing, never an `.alts` reading. -/
theorem passRowsOf_num {c : Campaign} {i : ScoreCmd} {st : Stanza} {p : Prep} {r : Row} {xs : List String}
    (h : r ∈ passRowsOf c i st p) : r.measured ≠ .alts xs := by
  unfold passRowsOf at h
  obtain ⟨_, _, rfl⟩ := List.mem_map.1 h
  intro h'; cases h'

theorem floorRowOf_num {c : Campaign} {i : ScoreCmd} {r : Row} {xs : List String} (h : r ∈ floorRowOf c i) :
    r.measured ≠ .alts xs := by
  unfold floorRowOf at h
  simp only at h
  split at h
  · split at h
    · cases h
    · simp only [List.mem_cons, List.mem_nil_iff, or_false] at h
      subst h; intro h'; cases h'
  · cases h

theorem gainRowsOf_num {c : Campaign} {i : ScoreCmd} {st : Stanza} {p : Prep} {r : Row} {xs : List String}
    (h : r ∈ gainRowsOf c i st p) : r.measured ≠ .alts xs := by
  unfold gainRowsOf at h
  obtain ⟨a, _, h⟩ := List.mem_flatMap.1 h
  split at h
  · cases h
  · obtain ⟨s, _, hx⟩ := List.mem_filterMap.1 h
    obtain ⟨g, _, he⟩ := Option.map_eq_some_iff.1 hx
    subst he; intro h'; cases h'

/-- **Every `.alts` row the scorer is predicted to write is an arm's single-run verdict**, for an arm with a gain,
and admits only `undecided` when that arm is unread. -/
theorem rowsOf_alts (c : Campaign) (i : ScoreCmd) (st : Stanza) (p : Prep) {r : Row} (hr : r ∈ rowsOf c i st p)
    {xs : List String} (hx : r.measured = .alts xs) :
    ∃ a g, (a, g) ∈ gainsOf c i st p ∧ r.key = stageKey i.stage ("single_verdict." ++ a) ∧
      (unreadOf c i st p a = true → xs = ["undecided"]) := by
  unfold rowsOf at hr
  rcases List.mem_append.1 hr with hr | hr
  · rcases List.mem_append.1 hr with hr | hr
    · rcases List.mem_append.1 hr with hr | hr
      · rcases List.mem_append.1 hr with hr | hr
        · rw [ValidityOut.rows_null _ hr] at hx; cases hx
        · exact absurd hx (passRowsOf_num hr)
      · exact absurd hx (floorRowOf_num hr)
    · exact absurd hx (gainRowsOf_num hr)
  · unfold decRowsOf at hr
    split at hr
    · exact decisionRows_alts c st i.stage _ _ r hr xs hx
    · cases hr

/-- A written score is `finish`'s rows for the stanza read and what `prep` left. -/
theorem predictScore_some {c : Campaign} {i : ScoreCmd} {rows : List Row} {b : Bool}
    (h : predictScore c i = some (rows, b)) :
    ∃ st p, stanzaAt c i.gates i.stage = some st ∧ prep c i st = some p ∧ rows = rowsOf c i st p := by
  unfold predictScore at h
  simp only [Option.bind_eq_bind, Option.bind_eq_some_iff] at h
  obtain ⟨st, hst, p, hp, hf⟩ := h
  refine ⟨st, p, hst, hp, ?_⟩
  unfold finish at hf
  split at hf
  · cases hf
  · simp only [Option.some.injEq, Prod.mk.injEq] at hf
    exact hf.1.symm

/-- **R11, enforced by the scorer** (#33). A score whose verdict row for a TREE arm `a` (`tree_arm_labels`: declared
in `tree_arms`, or drawn by a `TreeSampler`) admits a reading other than `undecided` was computed over a slice whose
tree gold control passes `tree_control_rows` — present, this slice's, the sidecar path, unsampled, unrefused, at
`gold_accept_frac_min`. -/
theorem tree_arm_decided_needs_control {c : Campaign} {i : ScoreCmd} {rows : List Row} {b : Bool}
    (h : predictScore c i = some (rows, b)) {st : Stanza} {p : Prep} (hst : stanzaAt c i.gates i.stage = some st)
    (hp : prep c i st = some p) {a : String} (ht : a ∈ treeArmLabels st p.joined) {r : Row} (hr : r ∈ rows)
    (hk : r.key = stageKey i.stage ("single_verdict." ++ a)) {xs : List String} (hx : r.measured = .alts xs)
    (hd : xs ≠ ["undecided"]) : treeControlOk st.θ c.treeControl (popI c i) = true := by
  obtain ⟨st', p', hst', hp', rfl⟩ := predictScore_some h
  rw [hst] at hst'; cases hst'
  rw [hp] at hp'; cases hp'
  obtain ⟨a', g, _, hk', hu⟩ := rowsOf_alts c i st p hr hx
  rw [hk] at hk'
  have := verdictKey_inj hk'
  subst this
  cases htc : treeControlOk st.θ c.treeControl (popI c i) with
  | true => rfl
  | false => exact absurd (hu (unreadOf_tree c i st p ht htc)) hd

/-- **R11 for a DECLARED tree arm** (the WP-O draft's `tree_arms = ["a4"]`): no `prep` hypothesis needed. -/
theorem declared_tree_arm_decided_needs_control {c : Campaign} {i : ScoreCmd} {rows : List Row} {b : Bool}
    (h : predictScore c i = some (rows, b)) {st : Stanza} (hst : stanzaAt c i.gates i.stage = some st) {a : String}
    (hdecl : a ∈ st.treeArms) {r : Row} (hr : r ∈ rows) (hk : r.key = stageKey i.stage ("single_verdict." ++ a))
    {xs : List String} (hx : r.measured = .alts xs) (hd : xs ≠ ["undecided"]) :
    treeControlOk st.θ c.treeControl (popI c i) = true := by
  obtain ⟨st', p, hst', hp, hrows⟩ := predictScore_some h
  rw [hst] at hst'; cases hst'
  have hr' : r ∈ rowsOf c i st p := hrows ▸ hr
  obtain ⟨a', g, hg, hk', _⟩ := rowsOf_alts c i st p hr' hx
  rw [hk] at hk'
  have := verdictKey_inj hk'
  subst this
  exact tree_arm_decided_needs_control h hst hp (mem_treeArmLabels_declared hdecl (gainsOf_arm hg)) hr hk hx hd

/-- **…and under the scorer link, for what `v5e-score` actually writes**: when the score is written (the model
predicts rows `rs`) and predicts a verdict row for a declared tree arm `a` (the arm has a gain), an observed
`measurements.json` whose `single_verdict.<a>` row reads anything but `undecided` comes from a campaign whose tree
gold control passes. -/
theorem observed_tree_arm_needs_control {E : Core.External surface} {R : E.State → Campaign → Prop}
    (hL : ScoreLink E R) {s s' : E.State} {c : Campaign} (hR : R s c) {i : ScoreCmd} (hD : domain i = true)
    {o : ScoreObs} (hstep : E.step s i o s') {rs : List Row} {b : Bool} (hps : predictScore c i = some (rs, b))
    {st : Stanza} (hst : stanzaAt c i.gates i.stage = some st) {a : String} (hdecl : a ∈ st.treeArms)
    {pr : Row} (hpr : pr ∈ rs) (hpk : pr.key = stageKey i.stage ("single_verdict." ++ a)) {xs : List String}
    (hpx : pr.measured = .alts xs)
    {rows : List Row} (ho : o.rows = some rows) {or_ : Row} (hor : rows.find? (·.key == pr.key) = some or_)
    {v : String} (hv : or_.measured = .str v) (hund : v ≠ "undecided") :
    treeControlOk st.θ c.treeControl (popI c i) = true := by
  have hp : predictRows c i = some rs := by simp [predictRows, hps]
  obtain ⟨rows', ho', hall⟩ := rows_observed hL hR hD hstep hp
  rw [ho] at ho'; cases ho'
  have hm := hall pr hpr
  simp only [Row.matchesIn, hor, hpx, hv, Bool.and_eq_true] at hm
  have hvx : xs.contains v = true := hm.1
  by_cases hxs : xs = ["undecided"]
  · subst hxs
    simp only [List.contains_cons, List.contains_nil, Bool.or_false, beq_iff_eq] at hvx
    exact absurd hvx hund
  · exact declared_tree_arm_decided_needs_control hps hst hdecl hpr hpk hpx hxs

/-! ## The S50 draft stanza and the A0 hand-off at `run_tier`

Two versions of the UNSIGNED draft `doc/v6-gates-draft-2026-10-19.toml` matter. The FIXED draft (`s50DraftStanza`,
WP-O, 2026-10-24, `v6/wp-o-s50pkg @ 590cf20`) keys `arms_by_tier` by the configs' real `run.tier`s — a0
`pilot40m-v6-none`, a1 `pilot40m-v6-a1`, a8 `pilot40m-v6-curriculum`, a4 an explicit `PLACEHOLDER:` key — names
A0's tier as `control_tier`, and declares `tree_arms = ["a4"]`; under it the A0 hand-off HOLDS (`a0_handoff_label`,
`a0_handoff_control`). The `47b70ba` draft (`s50DraftStanza47b70ba`) keyed every arm by a placeholder tier, so a job of
the pinned A0 launch was refused at `label_jobs` (`a0_handoff_refused_47b70ba`): kept as history, because the
round-6 hand-off finding was a fact about that file. -/

/-- The fields both drafts share (the deck's thresholds, the seeds, the epochs, the hosts, the population digests,
the bridge slice). src: doc/v6-gates-draft-2026-10-19.toml @ 47b70ba:121-171, and at `v6/wp-o-s50pkg @ 590cf20` [wp-o] (sha256
`Scmd.Verify.wpoDraftSha256` = `ddf6c8b1…0d6d`) `[S50.thresholds]` :191 — `arms` :193, `seeds` :194, `epochs` :202,
`populations_sha` :209, `draw_hosts` :225, `bridge_slice` :247 -/
def s50DraftBase : Stanza where
  θ := s50Draft
  arms := ["a0", "a1", "a4", "a8"]
  seeds := [1]
  armsByTier := []
  controlTier := ""
  epochs := 24
  drawHosts := ["node1"]
  populationsSha :=
    [("mathlib", "135bf23ead101e5cce80bbfc1d19f53944a23d6e793ca20b9a58c29d1d5e8516"),
     ("p2m", "6d3f7cac366b64252d846a84f5e78ef8234eda33d4d000d9060ccd0a247aa37c"),
     ("ns_euler", "7ef7aa08c90107115a346caa8a3596b4bf56f9e289c746d7c96a9468d5196810"),
     ("init", "e5b10f8a935304bc088ccf9ad0895d465b848657ab59b635d28182cb497f2513"),
     ("std", "ffc398cce496caa35a25a35bdb6e9ee4497cafef082053c50fa4faf5266e8f31")]
  bridgeSlice := "mathlib"

/-- **The S50 draft stanza** (UNSIGNED), as the file holds it after WP-O (2026-10-24, `v6/wp-o-s50pkg @ 590cf20`): `arms_by_tier` keyed by the configs' real run tiers (a0 `pilot40m-v6-none`, a1 `pilot40m-v6-a1`,
a8 `pilot40m-v6-curriculum`; a4's key the explicit `PLACEHOLDER:pilot40m-v6-tree` until
`configs/pilot40m-v6-tree.toml` exists), `control_tier = "pilot40m-v6-none"` (A0's), `tree_arms = ["a4"]` (R11);
its `verify_citations = "on"` is `θ.verifyCitations` (`Scmd.Score.s50Draft`).
src: doc/v6-gates-draft-2026-10-19.toml [wp-o] `arms_by_tier` :199, `control_tier` :200, `tree_arms` :201,
`verify_citations` :244 -/
def s50DraftStanza : Stanza :=
  { s50DraftBase with
    armsByTier := [("pilot40m-v6-none", "a0"), ("pilot40m-v6-a1", "a1"), ("pilot40m-v6-curriculum", "a8"),
      ("PLACEHOLDER:pilot40m-v6-tree", "a4")]
    controlTier := "pilot40m-v6-none"
    treeArms := ["a4"] }

/-- The round-7 name of the fixed draft (kept so its statements still read). -/
abbrev s50DraftStanzaWpO : Stanza := s50DraftStanza

/-- **The S50 draft stanza as it stood at `47b70ba`** (UNSIGNED; every tier key a placeholder, no `tree_arms`) —
HISTORICAL. src: doc/v6-gates-draft-2026-10-19.toml @ 47b70ba:121-171 (`arms_by_tier` :125, `control_tier` :126) -/
def s50DraftStanza47b70ba : Stanza :=
  { s50DraftBase with
    armsByTier := [("pilot40m-v6-a0", "a0"), ("pilot40m-v6-a1", "a1"), ("pilot40m-v6-a4", "a4"),
      ("pilot40m-v6-a8", "a8")]
    controlTier := "pilot40m-v6-a0" }

/-- The fixed draft's a4 tier key: the explicit placeholder (no v6 tree config exists). -/
def a4PlaceholderTier : String := "PLACEHOLDER:pilot40m-v6-tree"

theorem s50Draft_a4_placeholder : s50DraftStanza.armsByTier.lookup a4PlaceholderTier = some "a4" ∧
    "PLACEHOLDER:".isPrefixOf a4PlaceholderTier = true := by decide +kernel

/-- Under the fixed draft the control resolves to `a0`, an arm. -/
theorem s50Draft_control : controlOf s50DraftStanza = some "a0" ∧ s50DraftStanza.arms.contains "a0" = true := by
  decide

theorem s50DraftWpO_control : controlOf s50DraftStanzaWpO = some "a0" ∧ s50DraftStanzaWpO.arms.contains "a0" = true :=
  s50Draft_control

/-- Every declared tree arm of the fixed draft is one of its arms (no `tree_arm_labels` refusal). -/
theorem s50Draft_treeArms : s50DraftStanza.treeArms.all s50DraftStanza.arms.contains = true := by decide

theorem s50DraftWpO_treeArms : s50DraftStanzaWpO.treeArms.all s50DraftStanzaWpO.arms.contains = true :=
  s50Draft_treeArms

/-- **The S50 stanza the gate files hold**: the draft's (`s50DraftStanza`) unless some file holds another, then the
first other. So `c.stanza = s50DraftStanza` says every S50 stanza any gate file holds is the draft's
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

/-- The A0 launch's tier IS a key of the fixed draft's `arms_by_tier`, naming `a0`; it is the `control_tier`. -/
theorem a0RunTier_in_draft : s50DraftStanza.armsByTier.lookup a0RunTier = some "a0" ∧
    s50DraftStanza.controlTier = a0RunTier := by decide

/-- A1's and A8's real tiers are keys. -/
theorem a1RunTier_in_draft : s50DraftStanza.armsByTier.lookup "pilot40m-v6-a1" = some "a1" := by decide
theorem a8RunTier_in_draft : s50DraftStanza.armsByTier.lookup "pilot40m-v6-curriculum" = some "a8" := by decide

/-- **The A0 hand-off HOLDS under the fixed draft**: `label_jobs` names a headline job of the pinned A0 launch `a0`
(and an ablated one `a0+<ablation>`), so the `run_tier` refusal does not fire on it. -/
theorem a0_handoff_label (j : Job) (h : j.runTier = some a0RunTier) :
    labelOf s50DraftStanza j = some (match j.ablation with | some a => "a0" ++ "+" ++ a | none => "a0") := by
  have hne : s50DraftStanza.armsByTier.isEmpty = false := by decide
  simp only [labelOf, hne, Bool.false_eq_true, ↓reduceIte, h, Option.bind_some, a0RunTier_in_draft.1,
    Option.map_some]

theorem labelOf_a0 (j : Job) (h : j.runTier = some a0RunTier) (ha : j.ablation = none) :
    labelOf s50DraftStanza j = some "a0" := by
  rw [a0_handoff_label j h, ha]

theorem labelOf_a0_wpO (j : Job) (h : j.runTier = some "pilot40m-v6-none") (ha : j.ablation = none) :
    labelOf s50DraftStanzaWpO j = some "a0" := labelOf_a0 j h ha

/-- **…and the control is A0's**: the fixed draft's control arm is the arm the A0 launch's jobs are labelled with. -/
theorem a0_handoff_control (j : Job) (h : j.runTier = some a0RunTier) (ha : j.ablation = none) :
    labelOf s50DraftStanza j = controlOf s50DraftStanza := by
  rw [labelOf_a0 j h ha, s50Draft_control.1]

/-- Under the fixed draft, a job is refused at `label_jobs` exactly when its `run_tier` is none of the four keys. -/
theorem labelOf_draft_none_iff (j : Job) :
    labelOf s50DraftStanza j = none ↔ ∀ t, j.runTier = some t → s50DraftStanza.armsByTier.lookup t = none := by
  have hne : s50DraftStanza.armsByTier.isEmpty = false := by decide
  cases hr : j.runTier with
  | none => simp [labelOf, hne, hr]
  | some t =>
    simp only [labelOf, hne, Bool.false_eq_true, ↓reduceIte, hr, Option.bind_some, Option.map_eq_none_iff,
      Option.some.injEq, forall_eq']

/-! ### History: the `47b70ba` draft refused the A0 hand-off -/

/-- The `47b70ba` draft's control resolved (to `a0`, via the placeholder tier). -/
theorem s50Draft47b70ba_control :
    controlOf s50DraftStanza47b70ba = some "a0" ∧ s50DraftStanza47b70ba.arms.contains "a0" = true := by decide

/-- At `47b70ba` the A0 launch's tier was NOT a key of the draft's `arms_by_tier` (whose a0 key was the placeholder
`pilot40m-v6-a0`). -/
theorem a0RunTier_not_in_draft_47b70ba : s50DraftStanza47b70ba.armsByTier.lookup a0RunTier = none := by decide

/-- `label_jobs` could not name an A0 job under the `47b70ba` table. -/
theorem labelOf_a0_47b70ba (j : Job) (h : j.runTier = some a0RunTier) : labelOf s50DraftStanza47b70ba j = none := by
  have hne : s50DraftStanza47b70ba.armsByTier.isEmpty = false := by decide
  simp only [labelOf, hne, Bool.false_eq_true, ↓reduceIte, h, Option.bind_some, a0RunTier_not_in_draft_47b70ba,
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

/-- **A stanza that cannot label a job read is refused** (`label_jobs` raises `ScoreError`, exit 1, nothing written):
the general form of the `47b70ba` hand-off failure. -/
theorem unlabelled_job_refused (c : Campaign) (i : ScoreCmd) {st : Stanza} (hst : stanzaAt c i.gates i.stage = some st)
    {j : Job} (hj : j ∈ c.jobs) (hl : labelOf st j = none)
    (hpop : j.populationSha = none ∨ j.populationSha = some c.popSha) :
    predictScore c i = none := by
  have hmem : j ∈ jobsRead c i.population := by
    unfold jobsRead
    split
    · exact hj
    · refine List.mem_filter.2 ⟨hj, ?_⟩
      rcases hpop with h | h <;> simp [h]
  have hl' : ∀ vm, labelJoin st vm (jobsRead c i.population) = none := by
    intro vm
    exact mapM_none hmem (by simp [hl])
  have hp : prep c i st = none := by
    unfold prep
    by_cases htl : (jobsOf c i).all Job.textLayerOk = true
    · simp only [jobsOf] at htl ⊢
      simp only [htl, Bool.not_true, Bool.false_eq_true, ↓reduceIte, hl']
      rfl
    · simp only [htl, Bool.not_false, ↓reduceIte]
      rfl
  unfold predictScore
  simp only [hst, hp, Option.bind_eq_bind, Option.bind_some, Option.bind_none]

/-- **The hand-off failed at `run_tier` under the `47b70ba` draft** (HISTORICAL). A command reading that stanza over a
campaign holding any job of the pinned A0 launch was refused: `label_jobs` raised `ScoreError` ("run_tier
'pilot40m-v6-none' is not in arms_by_tier"), `cmd_v5e_score` exited 1, nothing written. -/
theorem a0_handoff_refused_47b70ba (c : Campaign) (i : ScoreCmd)
    (hst : stanzaAt c i.gates i.stage = some s50DraftStanza47b70ba)
    {j : Job} (hj : j ∈ c.jobs) (ht : j.runTier = some a0RunTier)
    (hpop : j.populationSha = none ∨ j.populationSha = some c.popSha) :
    predictScore c i = none :=
  unlabelled_job_refused c i hst hj (labelOf_a0_47b70ba j ht) hpop

/-- …and the scorer's prediction was exit 1 with no `measurements.json`. -/
theorem a0_handoff_exit_47b70ba (c : Campaign) (i : ScoreCmd)
    (hst : stanzaAt c i.gates i.stage = some s50DraftStanza47b70ba)
    {j : Job} (hj : j ∈ c.jobs) (ht : j.runTier = some a0RunTier)
    (hpop : j.populationSha = none ∨ j.populationSha = some c.popSha) :
    predict c i = { exit := 1, rows := none } := by
  simp [predict, a0_handoff_refused_47b70ba c i hst hj ht hpop]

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

/-- (HISTORICAL) When every S50 stanza the gate files held was the `47b70ba` draft's, an S50 command over a campaign
holding a job of the A0 launch was refused whatever `--gates` it named: no stanza, or that draft's. -/
theorem a0_handoff_exit_any_gates_47b70ba (c : Campaign) (i : ScoreCmd)
    (hst : ∀ st ∈ c.s50Stanzas, st = s50DraftStanza47b70ba)
    (hs : i.stage = "S50") {j : Job} (hj : j ∈ c.jobs) (ht : j.runTier = some a0RunTier)
    (hpop : j.populationSha = none ∨ j.populationSha = some c.popSha) :
    predict c i = { exit := 1, rows := none } := by
  cases h : stanzaAt c i.gates i.stage with
  | none => exact no_stanza_refused c i h
  | some st =>
    have hm : st ∈ c.s50Stanzas := stanzaAt_mem c i.gates (by rw [← hs]; exact h)
    have heq := hst st hm
    subst heq
    exact a0_handoff_exit_47b70ba c i h hj ht hpop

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
    (∀ r ∈ vf, ∃ x ∈ verifyLog, LineObserved sha x r) ∧ (g.n, g.accepted) = controlCounts ds (readVerdicts3 [vf]).1) ∧
  (∀ g, c.corrupt = some g → ∃ o ∈ drawObs, kindOf o = some .corrupt ∧ ∃ ds vf, drawsOf o = some ds ∧
    (∀ r ∈ vf, ∃ x ∈ verifyLog, LineObserved sha x r) ∧ (g.n, g.accepted) = controlCounts ds (readVerdicts3 [vf]).1)

/-- **Every success the scorer counts is an `accepted` the verifier External answered** for that target, under the
coupling claim. With `Scmd.Verify.accepted_sound` (under `VerifyLink`) that observation's candidate proves its
target: draw → verify → score composes. -/
theorem accepted_is_observed {O : Type} {drawsOf : O → Option (List Scmd.Store.DrawRecord)}
    {kindOf : O → Option ControlKind} {drawObs : List O}
    {verifyLog : List (Core.Observation Scmd.Verify.surface)} {sha : String → String} {c : Campaign}
    (hC : CampaignIsObservedClaim drawsOf kindOf drawObs verifyLog sha c) {d : Scmd.Store.DrawRecord}
    (h : drawVerdict (readVerdicts3 c.verdictFiles).1 d = .accepted) :
    ∃ x ∈ verifyLog, x.input.target.key = d.target ∧ x.obs = .accepted := by
  obtain ⟨s, b, v, _, hm, hv⟩ := drawVerdict_accepted h
  obtain ⟨f, hf, r, hr, hk, hrv⟩ := readVerdicts3_mem hm
  obtain ⟨x, hx, ht, _, _, _, hname⟩ := hC.2.1 f hf r hr
  refine ⟨x, hx, ?_, ?_⟩
  · have hk' : ((r.target, r.proofSha), r.base) = ((d.target, s), b) := hk
    rw [ht]; exact (Prod.mk.inj (Prod.mk.inj hk').1).1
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

/-! ## Provenance by hash (#23): the scorer's reads tied to the draw and verify observations

WP-O makes every writer hash what it writes (`write_sha256_sidecar`: `<file>.sha256`, written by the file's WRITER
right after it closes it — `v5e-draw`'s `draws.jsonl` and `manifest.json`, whose manifest also records
`draws_sha256`; `v5e-verify`'s `verdicts.jsonl`, whose meta records `verdicts_sha256` and the `draws_sha256` of
every draws file it verified), and the scorer hash what it reads (`provenance_of`, the `input_sha256` row;
`read_verdicts` refuses a verdict file whose sidecar disagrees). That splits `CampaignIsObservedClaim` into:
* a COMPUTED check — every file the scorer read is sidecar-verified and its digest is one an observation recorded
  at write time (`JobsHashCoupled`, `VerdictFilesHashCoupled`: decidable over the logs, so a replay can carry them);
* ONE permanent premise, **the standard cryptographic assumption — sha256 collision resistance**
  (`Sha256CollisionResistant`, FIPS 180-4; not a ruling), never replayed. The two digest-faithfulness statements
  (`DrawDigestFaithful`, `VerdictDigestFaithful`: equal sha256 means equal records) are DERIVED from it
  (`drawDigestFaithful_of_cr`, `verdictDigestFaithful_of_cr`) together with two facts about the readers, stated
  separately so neither hides inside the premise: both sides parse the bytes with one parser, and the digest an
  observation carries is the sha256 OF THE BYTES IT PARSED (`DrawsReadByHash`, `VerdictsReadByHash`). Where the
  digest used is a WRITER's record (the manifest's `draws_sha256`, the meta's `verdicts_sha256`) rather than the
  reader's own hash, "the writer hashed the bytes the reader parsed" is that second fact, a check a reader makes
  (recompute and compare), not part of collision resistance;
* what hashing cannot give: that each line a verify job wrote IS the verifier's answer to the request it names
  (`VerifyWriteObservedClaim`, open — a property of `write_verdicts`, narrower than limb 2), and the two control
  limbs (`ControlsObservedClaim`, open: the controls' `(n, accepted)` are read off files this model does not hash).
`campaignIsObserved_of_parts` composes them; `campaignIsObserved_of_cr` does so from the one premise. -/

/-- **Jobs coupled by hash** (decidable): every draw job the scorer read carries its `draws.jsonl` record, its
write-time sidecar VERIFIED, and its digest is the one some MODEL-DRAW observation recorded at write time
(`digestOf`: the manifest's `draws_sha256`). -/
def JobsHashCoupled {O : Type} (kindOf : O → Option ControlKind) (digestOf : O → Option String) (drawObs : List O)
    (c : Campaign) : Bool :=
  c.jobs.all (fun j => match j.drawsFile with
    | some f => f.status == .verified && drawObs.any (fun o => kindOf o == none && digestOf o == some f.sha256)
    | none => false)

/-- **Digest faithfulness (draws)**: an observation and a job whose draws file has the digest it carries hold the same
records. NOT a premise: derived from sha256 collision resistance and the readers' facts (`drawDigestFaithful_of_cr`). -/
def DrawDigestFaithful {O : Type} (drawsOf : O → Option (List Scmd.Store.DrawRecord))
    (digestOf : O → Option String) (c : Campaign) : Prop :=
  ∀ o, ∀ j ∈ c.jobs, ∀ f, j.drawsFile = some f → digestOf o = some f.sha256 → drawsOf o = some j.draws

/-- **Limb 1 of `CampaignIsObservedClaim`, from hashes**: under digest faithfulness, a campaign whose jobs are coupled by
hash has every job's draws a model-draw observation's records. -/
theorem jobs_observed_of_hashes {O : Type} {drawsOf : O → Option (List Scmd.Store.DrawRecord)}
    {kindOf : O → Option ControlKind} {digestOf : O → Option String} {drawObs : List O} {c : Campaign}
    (hF : DrawDigestFaithful drawsOf digestOf c) (hH : JobsHashCoupled kindOf digestOf drawObs c = true) :
    ∀ j ∈ c.jobs, ∃ o ∈ drawObs, kindOf o = none ∧ drawsOf o = some j.draws := by
  intro j hj
  have h := List.all_eq_true.1 hH j hj
  cases hf : j.drawsFile with
  | none => rw [hf] at h; cases h
  | some f =>
    rw [hf] at h
    simp only [Bool.and_eq_true, List.any_eq_true, beq_iff_eq] at h
    obtain ⟨_, o, ho, hk, hd⟩ := h
    exact ⟨o, ho, hk, hF o j hj f hf hd⟩

/-- **Verdict files coupled by hash** (decidable): the scorer read one hash record per verdict file, each sidecar
VERIFIED, and each digest is one some verify job recorded at write time (`vdigestOf`: its meta's
`verdicts_sha256`). -/
def VerdictFilesHashCoupled {V : Type} (vdigestOf : V → Option String) (verifyJobs : List V) (c : Campaign) : Bool :=
  c.verdictInputs.length == c.verdictFiles.length &&
    c.verdictInputs.all (fun f => f.status == .verified && verifyJobs.any (fun v => vdigestOf v == some f.sha256))

/-- **Digest faithfulness (verdicts)**: a verify job and a verdict file with the digest it carries hold the same lines.
NOT a premise: derived from sha256 collision resistance and the readers' facts (`verdictDigestFaithful_of_cr`). -/
def VerdictDigestFaithful {V : Type} (linesOf : V → List Scmd.Store.VerdictRecord) (vdigestOf : V → Option String)
    (c : Campaign) : Prop :=
  ∀ v, ∀ k (h : k < c.verdictFiles.length) (hk : k < c.verdictInputs.length),
    vdigestOf v = some (c.verdictInputs.get ⟨k, hk⟩).sha256 → linesOf v = c.verdictFiles.get ⟨k, h⟩

/-- open: every line a verify job WROTE is the verifier External's answer to the request it names (`LineObserved`):
`write_verdicts` writes, per checked request, its target, `proof_sha(text)` of the text AS DRAWN and the verdict it
computed. A property of the writer (`scmd/lean/v5e_verify.py` `verify`, `Checked.as_dict`), which hashing cannot
give; narrower than `CampaignIsObservedClaim`'s limb 2, which it implies with the hash check. -/
def VerifyWriteObservedClaim {V : Type} (linesOf : V → List Scmd.Store.VerdictRecord)
    (verifyJobs : List V) (verifyLog : List (Core.Observation Scmd.Verify.surface)) (sha : String → String) : Prop :=
  ∀ v ∈ verifyJobs, ∀ r ∈ linesOf v, ∃ x ∈ verifyLog, LineObserved sha x r

/-- **Limb 2 of `CampaignIsObservedClaim`, from hashes and the writer claim.** -/
theorem verdicts_observed_of_hashes {V : Type} {linesOf : V → List Scmd.Store.VerdictRecord}
    {vdigestOf : V → Option String} {verifyJobs : List V}
    {verifyLog : List (Core.Observation Scmd.Verify.surface)} {sha : String → String} {c : Campaign}
    (hF : VerdictDigestFaithful linesOf vdigestOf c) (hH : VerdictFilesHashCoupled vdigestOf verifyJobs c = true)
    (hW : VerifyWriteObservedClaim linesOf verifyJobs verifyLog sha) :
    ∀ f ∈ c.verdictFiles, ∀ r ∈ f, ∃ x ∈ verifyLog, LineObserved sha x r := by
  intro f hf r hr
  simp only [VerdictFilesHashCoupled, Bool.and_eq_true, beq_iff_eq] at hH
  obtain ⟨hlen, hall⟩ := hH
  obtain ⟨⟨k, hk⟩, hkf⟩ := List.get_of_mem hf
  have hk' : k < c.verdictInputs.length := hlen ▸ hk
  have h := List.all_eq_true.1 hall (c.verdictInputs.get ⟨k, hk'⟩) (List.get_mem _ _)
  simp only [Bool.and_eq_true, List.any_eq_true, beq_iff_eq] at h
  obtain ⟨_, v, hv, hd⟩ := h
  have hl : linesOf v = f := by rw [hF v k hk hk' hd, hkf]
  exact hW v hv r (hl ▸ hr)

/-- open: the two control limbs of `CampaignIsObservedClaim` (the gold and corrupt controls' `(n, accepted)` are
`controlCounts` of a `--gold` / `--gold-corrupt` observation's records against observed verdicts). The scorer hashes
the controls' files into `input_sha256`, but this model keeps the controls' counts as state and does not tie them to
their files' records; closing it is the same two-step (a hash check over `controls/<slice>/{gold,corrupt}` plus the
digest faithfulness, from collision resistance) once `Control` carries its files. -/
def ControlsObservedClaim {O : Type} (drawsOf : O → Option (List Scmd.Store.DrawRecord))
    (kindOf : O → Option ControlKind) (drawObs : List O)
    (verifyLog : List (Core.Observation Scmd.Verify.surface)) (sha : String → String) (c : Campaign) : Prop :=
  (∀ g, c.gold = some g → ∃ o ∈ drawObs, kindOf o = some .gold ∧ ∃ ds vf, drawsOf o = some ds ∧
    (∀ r ∈ vf, ∃ x ∈ verifyLog, LineObserved sha x r) ∧ (g.n, g.accepted) = controlCounts ds (readVerdicts3 [vf]).1) ∧
  (∀ g, c.corrupt = some g → ∃ o ∈ drawObs, kindOf o = some .corrupt ∧ ∃ ds vf, drawsOf o = some ds ∧
    (∀ r ∈ vf, ∃ x ∈ verifyLog, LineObserved sha x r) ∧ (g.n, g.accepted) = controlCounts ds (readVerdicts3 [vf]).1)

/-- **`CampaignIsObservedClaim` from its parts**: the two hash checks, the two digest-faithfulness facts, the writer claim
and the controls' claim. What remains open of #23 is exactly `VerifyWriteObservedClaim` and
`ControlsObservedClaim`; the rest is a computed check or a permanent premise. -/
theorem campaignIsObserved_of_parts {O V : Type} {drawsOf : O → Option (List Scmd.Store.DrawRecord)}
    {kindOf : O → Option ControlKind} {digestOf : O → Option String} {drawObs : List O}
    {linesOf : V → List Scmd.Store.VerdictRecord} {vdigestOf : V → Option String} {verifyJobs : List V}
    {verifyLog : List (Core.Observation Scmd.Verify.surface)} {sha : String → String} {c : Campaign}
    (hJ : JobsHashCoupled kindOf digestOf drawObs c = true) (hJF : DrawDigestFaithful drawsOf digestOf c)
    (hV : VerdictFilesHashCoupled vdigestOf verifyJobs c = true) (hVF : VerdictDigestFaithful linesOf vdigestOf c)
    (hW : VerifyWriteObservedClaim linesOf verifyJobs verifyLog sha)
    (hC : ControlsObservedClaim drawsOf kindOf drawObs verifyLog sha c) :
    CampaignIsObservedClaim drawsOf kindOf drawObs verifyLog sha c :=
  ⟨jobs_observed_of_hashes hJF hJ, verdicts_observed_of_hashes hVF hV hW, hC.1, hC.2⟩

/-! ### The one premise: sha256 collision resistance -/

/-- **The standard cryptographic assumption: sha256 collision resistance** (FIPS 180-4), in the form a proof uses it:
no two distinct byte strings among those `met` share a digest. Not a maintainer ruling and not a claim: the
assumption every content-addressed check makes; never replayed (no log could corroborate it). On the premises
register (`ScmdReal.Pipeline.premises`, basis `Scmd.Pressures.sha256Basis`). `sha` is the External's hash
(`hashlib.sha256(bytes).hexdigest()`), a parameter as `Scmd.Assembly.External.Hash` is. -/
def Sha256CollisionResistant {B : Type} (sha : B → String) (met : B → Prop) : Prop :=
  ∀ a b, met a → met b → sha a = sha b → a = b

/-- **The draw readers' facts** (no cryptography in them): every model-draw observation's records are `parse` of the
bytes it read, and its digest is the sha256 OF THOSE BYTES (`digestOf o = some d` only for `d = sha b`); every job the
scorer read has `j.draws = parse b` of the bytes whose sha256 is its `draws.jsonl` digest (`InputFile.sha256`, the
scorer's own hash of what it read). One parser on both sides (`Scmd.Store.Observable`'s draws reader). -/
def DrawsReadByHash {O B : Type} (sha : B → String) (parse : B → Option (List Scmd.Store.DrawRecord))
    (bytesOf : O → Option B) (drawsOf : O → Option (List Scmd.Store.DrawRecord)) (digestOf : O → Option String)
    (jobBytes : Job → Option B) (c : Campaign) : Prop :=
  (∀ o d, digestOf o = some d → ∃ b, bytesOf o = some b ∧ sha b = d ∧ drawsOf o = parse b) ∧
  (∀ j ∈ c.jobs, ∀ f, j.drawsFile = some f → ∃ b, jobBytes j = some b ∧ sha b = f.sha256 ∧ parse b = some j.draws)

/-- The byte strings the draw side met: an observation's, or a read job's. -/
def drawBytesMet {O B : Type} (bytesOf : O → Option B) (jobBytes : Job → Option B) (c : Campaign) (b : B) : Prop :=
  (∃ o, bytesOf o = some b) ∨ ∃ j ∈ c.jobs, jobBytes j = some b

/-- **`DrawDigestFaithful` from collision resistance** and the readers' facts. -/
theorem drawDigestFaithful_of_cr {O B : Type} {sha : B → String} {parse : B → Option (List Scmd.Store.DrawRecord)}
    {bytesOf : O → Option B} {drawsOf : O → Option (List Scmd.Store.DrawRecord)} {digestOf : O → Option String}
    {jobBytes : Job → Option B} {c : Campaign}
    (hCR : Sha256CollisionResistant sha (drawBytesMet bytesOf jobBytes c))
    (hR : DrawsReadByHash sha parse bytesOf drawsOf digestOf jobBytes c) :
    DrawDigestFaithful drawsOf digestOf c := by
  intro o j hj f hf hd
  obtain ⟨bo, hbo, hso, hpo⟩ := hR.1 o _ hd
  obtain ⟨bj, hbj, hsj, hpj⟩ := hR.2 j hj f hf
  have : bo = bj := hCR bo bj (.inl ⟨o, hbo⟩) (.inr ⟨j, hj, hbj⟩) (by rw [hso, hsj])
  rw [hpo, this, hpj]

/-- **The verdict readers' facts**: every verify job's lines are `parse` of the bytes it wrote/read, its digest the
sha256 of those bytes; the scorer's `k`-th verdict file is `parse` of the bytes whose sha256 is its `k`-th input
digest. -/
def VerdictsReadByHash {V B : Type} (sha : B → String) (parse : B → List Scmd.Store.VerdictRecord)
    (vbytesOf : V → Option B) (linesOf : V → List Scmd.Store.VerdictRecord) (vdigestOf : V → Option String)
    (fileBytes : Nat → Option B) (c : Campaign) : Prop :=
  (∀ v d, vdigestOf v = some d → ∃ b, vbytesOf v = some b ∧ sha b = d ∧ linesOf v = parse b) ∧
  (∀ k (h : k < c.verdictFiles.length) (hk : k < c.verdictInputs.length), ∃ b, fileBytes k = some b ∧
    sha b = (c.verdictInputs.get ⟨k, hk⟩).sha256 ∧ parse b = c.verdictFiles.get ⟨k, h⟩)

/-- The byte strings the verdict side met. -/
def verdictBytesMet {V B : Type} (vbytesOf : V → Option B) (fileBytes : Nat → Option B) (b : B) : Prop :=
  (∃ v, vbytesOf v = some b) ∨ ∃ k, fileBytes k = some b

/-- **`VerdictDigestFaithful` from collision resistance** and the readers' facts. -/
theorem verdictDigestFaithful_of_cr {V B : Type} {sha : B → String} {parse : B → List Scmd.Store.VerdictRecord}
    {vbytesOf : V → Option B} {linesOf : V → List Scmd.Store.VerdictRecord} {vdigestOf : V → Option String}
    {fileBytes : Nat → Option B} {c : Campaign}
    (hCR : Sha256CollisionResistant sha (verdictBytesMet vbytesOf fileBytes))
    (hR : VerdictsReadByHash sha parse vbytesOf linesOf vdigestOf fileBytes c) :
    VerdictDigestFaithful linesOf vdigestOf c := by
  intro v k h hk hd
  obtain ⟨bv, hbv, hsv, hpv⟩ := hR.1 v _ hd
  obtain ⟨bf, hbf, hsf, hpf⟩ := hR.2 k h hk
  have : bv = bf := hCR bv bf (.inl ⟨v, hbv⟩) (.inr ⟨k, hbf⟩) (by rw [hsv, hsf])
  rw [hpv, this, hpf]

/-- **`CampaignIsObservedClaim` from the one premise**: the two hash checks, sha256 collision resistance on the bytes
met (draw side and verdict side), the readers' facts, the writer claim and the controls' claim. -/
theorem campaignIsObserved_of_cr {O V B : Type} {sha : B → String}
    {dparse : B → Option (List Scmd.Store.DrawRecord)} {vparse : B → List Scmd.Store.VerdictRecord}
    {bytesOf : O → Option B} {jobBytes : Job → Option B} {vbytesOf : V → Option B} {fileBytes : Nat → Option B}
    {drawsOf : O → Option (List Scmd.Store.DrawRecord)}
    {kindOf : O → Option ControlKind} {digestOf : O → Option String} {drawObs : List O}
    {linesOf : V → List Scmd.Store.VerdictRecord} {vdigestOf : V → Option String} {verifyJobs : List V}
    {verifyLog : List (Core.Observation Scmd.Verify.surface)} {vsha : String → String} {c : Campaign}
    (hCRd : Sha256CollisionResistant sha (drawBytesMet bytesOf jobBytes c))
    (hCRv : Sha256CollisionResistant sha (verdictBytesMet vbytesOf fileBytes))
    (hRd : DrawsReadByHash sha dparse bytesOf drawsOf digestOf jobBytes c)
    (hRv : VerdictsReadByHash sha vparse vbytesOf linesOf vdigestOf fileBytes c)
    (hJ : JobsHashCoupled kindOf digestOf drawObs c = true)
    (hV : VerdictFilesHashCoupled vdigestOf verifyJobs c = true)
    (hW : VerifyWriteObservedClaim linesOf verifyJobs verifyLog vsha)
    (hC : ControlsObservedClaim drawsOf kindOf drawObs verifyLog vsha c) :
    CampaignIsObservedClaim drawsOf kindOf drawObs verifyLog vsha c :=
  campaignIsObserved_of_parts hJ (drawDigestFaithful_of_cr hCRd hRd) hV (verdictDigestFaithful_of_cr hCRv hRv) hW hC

/-- Collision resistance on a set gives it on any subset (the premise is stated once, over every byte string met). -/
theorem Sha256CollisionResistant.mono {B : Type} {sha : B → String} {P Q : B → Prop}
    (h : Sha256CollisionResistant sha P) (hQ : ∀ b, Q b → P b) : Sha256CollisionResistant sha Q :=
  fun a b ha hb => h a b (hQ a ha) (hQ b hb)

/-- A file whose sidecar disagrees with it is never coupled: the hash check reads only VERIFIED files. -/
theorem jobsHashCoupled_needs_verified {O : Type} {kindOf : O → Option ControlKind} {digestOf : O → Option String}
    {drawObs : List O} {c : Campaign} (h : JobsHashCoupled kindOf digestOf drawObs c = true) :
    ∀ j ∈ c.jobs, ∃ f, j.drawsFile = some f ∧ f.status = .verified := by
  intro j hj
  have h' := List.all_eq_true.1 h j hj
  cases hf : j.drawsFile with
  | none => rw [hf] at h'; cases h'
  | some f =>
    rw [hf] at h'
    simp only [Bool.and_eq_true, beq_iff_eq] at h'
    exact ⟨f, rfl, h'.1⟩

/-- **The provenance row is the scorer's**: a written score whose inputs include a file whose sidecar disagrees has
every arm unread — its `input_sha256` row fails and the exit is 1. -/
theorem provenance_mismatch_fails (fs : List InputFile) (f : InputFile) (hf : f ∈ fs) (hm : f.status = .mismatch) :
    provenanceOk fs = false := by
  cases h : provenanceOk fs with
  | false => rfl
  | true =>
    have := List.all_eq_true.1 h f hf
    simp [hm] at this

end Scmd.Score.External
