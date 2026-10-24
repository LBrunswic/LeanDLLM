import Core.Core
import Scmd.Verify
import Scmd.Score
import Scmd.Score.External
/-!
# Tree.GoldControl — R11's tree gold positive control, and `tt-score`'s `tt.gold_control` row, as Core Externals

The maintainer's ruling R11 (2026-10-20, `doc/v6-gates-draft-2026-10-19.toml:24-31, 96-100, 172-173`): controls
are per (VIEW, slice), and **A4 — the tree view — is UNREAD on a slice unless that slice's TREE gold control
also accepts at least `gold_accept_frac_min`** (`0.99`), never the text view's. The control is
`tools/measure/tree_gold_control.py --source sidecar` (its `control.json`), read by `tt-score` as
`tt.gold_control`.

What the control asks (`tree_gold_control.py:1-16`): if the gold proof of a target, AS A TREE, does not come back
through the path every model tree takes — the renderer, Lean's `tree_print`, then the UNCHANGED kernel-mode verifier
— no model tree's failure can be read as the model's.

* **Surface** (`surface`): input the argv (`GoldCmd`); observable the exit code and the parsed `control.json`
  (`GoldObs`, read by `Scmd.Tree.Observable`).
* **Model state** (`GoldState`): per target, what the path made of its gold tree (`Outcome`: no tree, a render
  error, a print failure, or the printed text), and the verifier's semantics (`Scmd.Verify.Semantics`), so an
  accepted print is exactly a kernel-accepted request (`Scmd.Verify.semVerdict`), as the floor's battery is.
* **Prediction** (`predict`): the counts, the six-decimal rates, `pass = accepted_rate ≥ 0.99` and
  `refuse_tree_comparisons = tree_print_failed_rate > 0.01` (`control`, `tree_gold_control.py:263-346`).
* **Tolerance**: counts and booleans exact; a rate within `10⁻⁶`.
* **Actuator/domain**: the refusals before any Lean worker starts, `check_pins` on both checkouts included
  (`GoldCmd.admits`).
* **Link** (`GoldLink`): a premise.

**The accept rule (S50 #20, `v6/wp-o-s50pkg @ 590cf20`: `tools/measure/tree_gold_control.py:23,486` [wp-o]
`--citations`, default `auto` = on with `--source sidecar`).** Each gold print is now verified as a model's tree is: under the gold row's
BASE at the eval load, through the citation check, and `control.json` records which rule ran (`citations`) and the
population's `names_sha256`. The reduction here reads the verdicts as observed (`GoldState.verdictOf`), so it is
unchanged; what reads the rule is the S50 scorer (`Scmd.Score.External.treeControlOk_needs_rule`). The one control
logged (`Scmd.Evidence.Tree.goldLog`, 2026-10-13) PREDATES the check and is refused by the S50 scorer
(`Scmd.Evidence.Tree.goldTreeDoc_refused_s50`).

**Where R11 is enforced (WP-O, 2026-10-24).** Four things carry R11, the S50 headline scorer among them:
* the control itself (`control.json`'s `pass`, `reduce_pass`);
* `tt-score`'s gold row (`ttGoldRow`, `scmd/eval/tt_score.py:466-477`), a FAILING row when the control is absent or
  below the bar — `tt-score` is a separate run whose rows the headline's score plan does not consult;
* `Scmd.Score.Validity.ok`'s tree conjunct (`validity_tree_needs_control`, `validity_tree_below_bar`) — a Lean
  predicate stating what R11 asks;
* the scorer that writes `eval.s50_single_verdict.a4` — `v5e-score`'s `s43f_measurements` at `v6/wp-o-s50pkg @ 590cf20`
  (`scmd/eval/v5e_score.py:817` [wp-o]; `tree_arm_labels` :595, `tree_control_rows` :610, `arm_unread` :1022), modelled by `Scmd.Score.External.predictScore`'s
  `validity` (`treeControlOk`, `armUnread`), including the two refusals the Python round of 2026-10-24 added: a control
  of another population (`names_sha256`, `treeControlOk_needs_population`) and one produced under another accept rule
  than the stanza's `verify_citations` (`treeControlOk_needs_rule`). At `47b70ba` it had NO tree conjunct and could
  decide A4 with no tree control at all; with WP-O it cannot (`r11Scorer`,
  `Scmd.Score.External.observed_tree_arm_needs_control`).

No Mathlib, no `import Lean`.
-/

namespace Scmd.Tree.GoldControl

open Scmd.Verify (Verdict)

/-- @mirror tools.measure.tree_gold_control.PASS_AT / REFUSE_PRINT_FAILED_ABOVE / MAX_JOBS.
src: tools/measure/tree_gold_control.py:70-72 -/
def passAt : Rat := 99 / 100
def refusePrintFailedAbove : Rat := 1 / 100
def maxJobs : Nat := 4

/-- R11's bar is the S50 draft's `gold_accept_frac_min`, the same number as the control's own `PASS_AT`. -/
theorem passAt_is_s50 : passAt = Scmd.Score.s50Draft.goldAcceptFracMin := by decide +kernel

/-! ## 1. The input -/

/-- The control's argv (the fields its guards and its model read). src: tools/measure/tree_gold_control.py:349-456 -/
structure GoldCmd where
  source : String := "sidecar"
  raw : String := ""
  sidecar : String := "/data/scmd/scratch/tree-train/sidecar"
  config : String := "configs/pilot40m-v5e-none.toml"
  population : String := "tests/fixtures/eval_populations_v5e.json"
  populationKey : String := "test1000"
  limit : Nat := 0
  seed : Nat := 20261012
  loadSeed : Nat := 20261004
  loadEpoch : Nat := 0
  release : String := "/data/scmd/scratch/v5e/ml/release-b5"
  scmdBench : String
  spec : String
  jobs : Nat := 2
  out : String := ""
  /-- `--database-id` (`''` accepts any). -/
  databaseId : String := ""
  /-- What `check_pins(--scmd-bench, --spec, --release, expect_database_id = --database-id)` reads (the tree-print
  checkout's pins). -/
  pins : Scmd.Verify.OraclePins := default
  /-- `--verify-scmd-bench` (`''`: the kernel verdicts come from `--scmd-bench`) and what `check_pins` reads of it
  (with `--verify-spec`, or `--spec`, against the same release and the tree-print checkout's `database_id`). -/
  verifyScmdBench : String := ""
  verifyPins : Scmd.Verify.OraclePins := default
  /-- `--expect-verify-commit` (`''` accepts any) and the verifier checkout's commit (`v_pins.scmd_bench_commit`:
  `--verify-scmd-bench`'s, or `--scmd-bench`'s when none is named). -/
  expectVerifyCommit : String := ""
  verifyCommit : String := ""
  deriving DecidableEq, Repr, Inhabited

def GoldCmd.argv (c : GoldCmd) : List String :=
  ["python", "tools/measure/tree_gold_control.py", "--source", c.source] ++
  (if c.raw = "" then [] else ["--raw", c.raw]) ++
  ["--sidecar", c.sidecar, "--config", c.config, "--population", c.population, "--population-key", c.populationKey,
   "--load-seed", toString c.loadSeed, "--load-epoch", toString c.loadEpoch, "--release", c.release,
   "--scmd-bench", c.scmdBench, "--spec", c.spec, "--jobs", toString c.jobs] ++
  (if c.limit = 0 then [] else ["--limit", toString c.limit, "--seed", toString c.seed]) ++
  (if c.out = "" then [] else ["--out", c.out])

/-- `bind_oracles`' pin checks, run FIRST in `main` (`b = bind_oracles(a)`, before any population is read or any
worker started): `check_pins` on the tree-print checkout (its `database_id` the expected one when `--database-id`
is given), `check_pins` on the verifier checkout when `--verify-scmd-bench` names one (against the same
`database_id`), and the verifier's commit when `--expect-verify-commit` is given. A `check_pins` refusal is an
uncaught `VerifyError`, the commit refusal a `SystemExit`: exit 1, no `control.json`.
src: tools/measure/tree_gold_control.py:376-395, 462; scmd/lean/v5e_verify.py:596-649 -/
def GoldCmd.pinsOk (c : GoldCmd) : Bool :=
  c.pins.ok && (c.databaseId.isEmpty || c.databaseId == c.pins.releaseDatabaseId) &&
  (c.verifyScmdBench.isEmpty || (c.verifyPins.ok && c.verifyPins.releaseDatabaseId == c.pins.releaseDatabaseId)) &&
  (c.expectVerifyCommit.isEmpty || c.verifyCommit == c.expectVerifyCommit)

/-- The refusals before any Lean worker starts: `--source` one of the two; `--population all` only with `--source
raw`; `--jobs` in `1..4` (the stage-2 grant); `--scmd-bench` and `--spec` required; the pins (`pinsOk`).
src: tools/measure/tree_gold_control.py:353-356, 376-395, 439, 462-465 -/
def GoldCmd.admits (c : GoldCmd) : Bool :=
  decide (c.source ∈ ["raw", "sidecar"]) && !(c.population == "all" && c.source != "raw") &&
  decide (1 ≤ c.jobs ∧ c.jobs ≤ maxJobs) && c.scmdBench != "" && c.spec != "" && c.pinsOk

/-- **A pin mismatch refuses the control before any work** (round 3): it is outside the actuator's admits, hence
outside the model's domain (where the model would predict exit 0 and a `control.json`). -/
theorem gold_refused_bad_pins (c : GoldCmd) (h : c.pins.ok = false) : c.admits = false := by
  simp [GoldCmd.admits, GoldCmd.pinsOk, h]

/-! ## 2. The observable: `control.json` -/

/-- The fields of `control.json` a consumer reads. src: tools/measure/tree_gold_control.py:327-346, 509-517 -/
structure ControlDoc where
  nTargets : Nat
  accepted : Nat
  acceptedRate : Option Rat
  pass : Bool
  treePrintFailed : Nat
  treePrintFailedRate : Option Rat
  refuseTreeComparisons : Bool
  noGoldTree : Nat
  renderError : Nat
  printed : Nat
  source : String
  populationKey : String
  viewId : Option String := none
  deriving DecidableEq, Repr, Inhabited

structure GoldObs where
  exit : Nat
  doc : Option ControlDoc
  deriving DecidableEq, Repr, Inhabited

abbrev surface : Core.Surface := { Input := GoldCmd, Obs := GoldObs }

def actuator : Core.Actuator surface := { id := "tree-gold-control", channel := .exec, admits := GoldCmd.admits }

/-! ## 3. The model -/

/-- What the path made of one target's gold tree. src: tools/measure/tree_gold_control.py:282-322 -/
inductive Outcome
  /-- the source has no tree (`no_gold_tree`), or the renderer refused it (`render_error…`) -/
  | noTree (renderError : Bool)
  /-- `tree_print` could not print it (`tree_print_failed…`) -/
  | printFailed
  /-- printed: the text the kernel-mode verifier is sent -/
  | printed (text : String)
  deriving DecidableEq, Repr, Inhabited

/-- One target of the population, with its verifier target and its outcome. -/
structure Item where
  target : Scmd.Verify.Target
  outcome : Outcome
  deriving DecidableEq, Repr, Inhabited

/-- The model state: the items, the verdict the verifier gives each printed one (built from the verifier's
semantics by `goldVerdicts`, as `Scmd.Score.External.floorVerdicts` builds the floor's), the run's view. -/
structure GoldState where
  items : List Item
  verdictOf : Item → Option Verdict
  viewId : Option String := none

/-- The verdict a printed gold tree gets under the verifier's semantics: the verifier's, on `(target, printed)`,
guard on, a timeout `unverified`; `none` for a target that was never printed. -/
noncomputable def goldVerdicts {T : SCMDB.Constitution.TT} (W : Scmd.Verify.Semantics T) (heavyCapGB : Nat) :
    Item → Option Verdict := fun it =>
  match it.outcome with
  | .printed text => some (Scmd.Verify.semVerdict W
      { target := it.target, proof := some { text }, heavyCapGB, timeoutVerdict := .unverified })
  | _ => none

/-- `round(x, 6)` on an exact rational: half-to-even of `x · 10⁶`. -/
def round6 (x : Rat) : Rat :=
  let s := x * 1000000
  let f := s.floor
  let r := s - f
  let q : Int := if r < 1 / 2 then f else if 1 / 2 < r then f + 1 else if f % 2 = 0 then f else f + 1
  (q : Rat) / 1000000

/-- `rate(key) = round(c / n, 6)`, `None` at `n = 0`. -/
def rate (c n : Nat) : Option Rat := if n = 0 then none else some (round6 ((c : Rat) / n))

/-- The control's reduction from the per-target verdicts. src: tools/measure/tree_gold_control.py:263-346 -/
def reduce (items : List Item) (verdict : Item → Option Verdict) (source key : String) (viewId : Option String) :
    ControlDoc :=
  let n := items.length
  let acc := (items.filter (fun it => verdict it == some .accepted)).length
  let failed := (items.filter (fun it => it.outcome == .printFailed)).length
  let accR := rate acc n
  let failR := rate failed n
  { nTargets := n, accepted := acc, acceptedRate := accR,
    pass := match accR with | some a => decide (passAt ≤ a) | none => false,
    treePrintFailed := failed, treePrintFailedRate := failR,
    refuseTreeComparisons := match failR with | some f => decide (refusePrintFailedAbove < f) | none => true,
    noGoldTree := (items.filter (fun it => it.outcome == .noTree false)).length,
    renderError := (items.filter (fun it => it.outcome == .noTree true)).length,
    printed := (items.filter (fun it => match it.outcome with | .printed _ => true | _ => false)).length,
    source, populationKey := key, viewId }

def predict (st : GoldState) (c : GoldCmd) : GoldObs :=
  { exit := 0, doc := some (reduce st.items st.verdictOf c.source c.populationKey
      (if c.source = "sidecar" then st.viewId else none)) }

/-- Two optional rates within `10⁻⁶`. -/
def closeOpt : Option Rat → Option Rat → Bool
  | some a, some b => Scmd.Score.External.closeQ a b
  | none, none => true
  | _, _ => false

def near (_ : GoldCmd) (p o : GoldObs) : Bool :=
  p.exit == o.exit &&
  match p.doc, o.doc with
  | some a, some b =>
    a.nTargets == b.nTargets && a.accepted == b.accepted && a.pass == b.pass &&
    a.treePrintFailed == b.treePrintFailed && a.refuseTreeComparisons == b.refuseTreeComparisons &&
    a.noGoldTree == b.noGoldTree && a.renderError == b.renderError && a.printed == b.printed &&
    a.populationKey == b.populationKey && a.viewId == b.viewId &&
    closeOpt a.acceptedRate b.acceptedRate && closeOpt a.treePrintFailedRate b.treePrintFailedRate
  | none, none => true
  | _, _ => false

def model : Core.Model surface :=
  { MState := GoldState, predict := predict, next := fun st _ => st, near := near }

def domain : Core.Domain surface := actuator.admits

/-- **The gold-control link** — a premise: the script's `control.json` is the reduction of the verifier's verdicts
on the printed gold trees. -/
def GoldLink (E : Core.External surface) (R : E.State → GoldState → Prop) : Prop := Core.Link E model domain R

/-- `pass` is exactly "the six-decimal accepted rate reaches 0.99". -/
theorem reduce_pass (items : List Item) (v : Item → Option Verdict) (s k : String) (vid : Option String) :
    (reduce items v s k vid).pass = true ↔
      ∃ a, rate ((items.filter (fun it => v it == some .accepted)).length) items.length = some a ∧ passAt ≤ a := by
  simp only [reduce]
  cases h : rate ((items.filter (fun it => v it == some .accepted)).length) items.length <;> simp

/-- An empty population never passes and always refuses the tree comparisons. -/
theorem reduce_empty (v : Item → Option Verdict) (s k : String) (vid : Option String) :
    (reduce [] v s k vid).pass = false ∧ (reduce [] v s k vid).refuseTreeComparisons = true := by
  simp [reduce, rate]

/-! ## 4. `tt-score`'s `tt.gold_control` row and R11 -/

/-- The exact accepted fraction `tt-score` compares (`accepted / n`, unrounded), `none` when the control is absent
or empty. src: scmd/eval/tt_score.py:466-468 -/
def ControlDoc.acceptFrac (d : ControlDoc) : Option Rat :=
  if d.nTargets = 0 then none else some ((d.accepted : Rat) / d.nTargets)

def acceptFracOf : Option ControlDoc → Option Rat
  | some d => d.acceptFrac
  | none => none

/-- `tt.gold_control`: measured `round(rate, 6)` and PASS iff `rate ≥ gold_min`; an absent control is a FAILING row
that says MISSING, never no row. src: scmd/eval/tt_score.py:466-477 -/
def ttGoldRow (gold : Option ControlDoc) (goldMin : Rat) : Scmd.Score.External.Row :=
  match acceptFracOf gold with
  | some r => { key := "tt.gold_control", measured := .num (round6 r), verdict := if goldMin ≤ r then "pass" else "fail" }
  | none => { key := "tt.gold_control", measured := .null, verdict := "fail" }

theorem ttGoldRow_missing (goldMin : Rat) : (ttGoldRow none goldMin).verdict = "fail" := rfl

/-- `tt-score`'s argv. src: scmd/eval/v5e_cli.py:1205-1260, 1440-1460 -/
structure TtScoreCmd where
  campaign : String
  prereg : String := ""
  goldControl : String := ""
  out : String := ""
  deriving DecidableEq, Repr, Inhabited

abbrev ttSurface : Core.Surface := { Input := TtScoreCmd, Obs := Scmd.Score.External.ScoreObs }

def ttActuator : Core.Actuator ttSurface :=
  { id := "tt-score", channel := .exec, admits := fun c => c.campaign != "" }

/-- `tt-score`'s model, at the one row R11 reads: the campaign's `controls/tree_gold/control.json` (or
`--gold-control`) and the pre-registration's gold bar. Every other row of `tt-score` (K7/K8, the validity
refusals) is not predicted and not compared.

`refuses` is whether the campaign meets one of `tt-score`'s refusals BEFORE `measurements.json` is written (round 3):
a `ScoreError` in `parse_prereg`/`assign`/`tt_measurements` (re-raised as `SystemExit`, `v5e_cli.py:1240-1243`;
~20 sites in `scmd/eval/tt_score.py:82-293`), a `load_job` `SystemExit` (an unprinted tree job —
`require_text_layer` — or a repeated draw index, `v5e_cli.py:1001-1006`), or a missing prereg / fixture / gold file
that is read (an uncaught `FileNotFoundError`). Each exits 1 and writes nothing. The flag is a state parameter, as
the GPU setup's `DSetup` stand-ins are: the reductions themselves are not re-modelled here. -/
structure TtState where
  gold : Option ControlDoc
  goldMin : Rat
  refuses : Bool := false

/-- `tt-score`'s prediction: a refusal's exit 1 and no rows, or the gold row (the exit is not predicted there:
`1` when any row fails, which reads rows this model does not predict). -/
def ttPredict (st : TtState) (_ : TtScoreCmd) : Scmd.Score.External.ScoreObs :=
  if st.refuses then { exit := 1, rows := none } else { exit := 0, rows := some [ttGoldRow st.gold st.goldMin] }

/-- The tolerance: a predicted refusal is exactly "exit 1, no `measurements.json`"; a predicted gold row matches a
row of the written file. -/
def ttNear (_ : TtScoreCmd) (p o : Scmd.Score.External.ScoreObs) : Bool :=
  match p.rows, o.rows with
  | some ps, some os => ps.all (·.matchesIn os)
  | none, none => p.exit == o.exit
  | _, _ => false

def ttModel : Core.Model ttSurface :=
  { MState := TtState, predict := ttPredict, next := fun st _ => st, near := ttNear }

/-- A refusing campaign is predicted as `tt-score` exits it: 1, nothing written — and that observation corroborates. -/
theorem tt_refusal_predicted (st : TtState) (c : TtScoreCmd) (h : st.refuses = true) :
    ttModel.predict st c = { exit := 1, rows := none } ∧
      ttModel.near c (ttModel.predict st c) { exit := 1, rows := none } = true := by
  simp [ttModel, ttPredict, ttNear, h]

/-- **The `tt-score` link at the gold row** — a premise. -/
def TtLink (E : Core.External ttSurface) (R : E.State → TtState → Prop) : Prop :=
  Core.Link E ttModel ttActuator.admits R

/-- **R11**: an A4 validity record whose tree gold control is absent fails, whatever the text controls say. -/
theorem validity_tree_needs_control (θ : Scmd.Score.S50Thresholds) (v : Scmd.Score.Validity) (ht : v.isTree = true)
    (hg : v.treeGoldAcceptFrac = none) : v.ok θ = false := by
  simp [Scmd.Score.Validity.ok, ht, hg, Scmd.Score.fracAtLeast]

/-- **R11**, the bar: an A4 record whose tree control accepts below `gold_accept_frac_min` fails. -/
theorem validity_tree_below_bar (θ : Scmd.Score.S50Thresholds) (v : Scmd.Score.Validity) (ht : v.isTree = true)
    (d : ControlDoc) (hg : v.treeGoldAcceptFrac = d.acceptFrac) (r : Rat) (hr : d.acceptFrac = some r)
    (hlow : r < θ.goldAcceptFracMin) : v.ok θ = false := by
  have : Scmd.Score.fracAtLeast θ.goldAcceptFracMin v.treeGoldAcceptFrac = false := by
    rw [hg, hr]; simp [Scmd.Score.fracAtLeast]; exact Rat.not_le.mpr hlow
  simp [Scmd.Score.Validity.ok, ht, this]

/-- An S50 score's A4 verdict row is DECIDED: the predicted `eval.s50_single_verdict.a4` row (an `.alts` reading,
the only shape a predicted verdict row has) admits a reading other than `undecided`. -/
def a4Decided (rows : List Scmd.Score.External.Row) : Prop :=
  ∃ r ∈ rows, r.key = Scmd.Score.External.stageKey "S50" "single_verdict.a4" ∧
    ∃ xs, r.measured = .alts xs ∧ xs ≠ ["undecided"]

/-- **R11 at the S50 headline scorer** (#33, closed by WP-O, 2026-10-24). R11 says A4 is unread on a slice unless that
slice's tree gold control accepts at least `gold_accept_frac_min`. `v5e-score` now reads the slice's tree control
(`controls/<slice>/tree_gold/control.json` or `--tree-gold-control`) whenever the stage has a tree arm
(`tree_arms`, or a `TreeSampler` job), and an arm whose control is absent, foreign, sampled, refused or below the bar
is `undecided` (`arm_unread`) while the other arms stay read (`Scmd.Score.External.validity`'s tree conjunct). Stated
over every `v5e-score` command at `--stage S50` reading a stanza that declares `a4` a tree arm (the WP-O draft:
`tree_arms = ["a4"]`): whenever the score decides A4, the tree control passes (`treeControlOk`). The round-6
statement quantified over an arbitrary `goldOf` and was not provable of any model; this one reads the campaign's
own tree control. Proved: `r11Scorer`. -/
def R11ScorerClaim : Prop :=
  ∀ (c : Scmd.Score.External.Campaign) (i : Scmd.Score.External.ScoreCmd) rows b (st : Scmd.Score.External.Stanza),
    i.stage = "S50" → Scmd.Score.External.stanzaAt c i.gates i.stage = some st → "a4" ∈ st.treeArms →
    Scmd.Score.External.predictScore c i = some (rows, b) → a4Decided rows →
    Scmd.Score.External.treeControlOk st.θ c.treeControl (Scmd.Score.External.popI c i) = true

/-- **R11 holds of the scorer's model.** -/
theorem r11Scorer : R11ScorerClaim := by
  intro c i rows b st hs hst hdecl h ⟨r, hr, hk, xs, hx, hd⟩
  refine Scmd.Score.External.declared_tree_arm_decided_needs_control h hst hdecl hr ?_ hx hd
  rw [hk, hs]
  rfl

/-- What R11's pass gives, at the bar: a present, sidecar-path, unsampled, unrefused, non-empty control of the
slice whose six-decimal accepted fraction is at least the stanza's `gold_accept_frac_min` (`passAt` on the
draft). -/
theorem r11Scorer_control {c : Scmd.Score.External.Campaign} {i : Scmd.Score.External.ScoreCmd} {rows b}
    {st : Scmd.Score.External.Stanza} (hs : i.stage = "S50")
    (hst : Scmd.Score.External.stanzaAt c i.gates i.stage = some st) (hdecl : "a4" ∈ st.treeArms)
    (h : Scmd.Score.External.predictScore c i = some (rows, b)) (hd : a4Decided rows) :
    ∃ d, c.treeControl = some d ∧ d.source = "sidecar" ∧ d.limit = 0 ∧ d.nTargets ≠ 0 ∧
      d.refuseTreeComparisons = false ∧ st.θ.goldAcceptFracMin ≤ Scmd.Score.round6 d.accepted d.nTargets := by
  obtain ⟨d, h1, _, h3, h4, h5, h6, h7⟩ :=
    Scmd.Score.External.treeControlOk_some (r11Scorer c i rows b st hs hst hdecl h hd)
  exact ⟨d, h1, h3, h4, h5, h6, h7⟩

/-- **On the draft stanza** (the fixed WP-O draft, `s50DraftStanza`; `s50DraftStanzaWpO` is its round-7 name): `a4`
is declared a tree arm, so every S50 score reading it decides A4 only over a passing tree control at
`passAt = 0.99` — present, of the slice, the sidecar path, unsampled, of the population (`names_sha256`), and, as
the draft pre-registers `verify_citations = "on"`, produced under the citation check (`treeControlOk_needs_rule`). -/
theorem r11Scorer_wpO {c : Scmd.Score.External.Campaign} {i : Scmd.Score.External.ScoreCmd} {rows b}
    (hs : i.stage = "S50")
    (hst : Scmd.Score.External.stanzaAt c i.gates i.stage = some Scmd.Score.External.s50DraftStanzaWpO)
    (h : Scmd.Score.External.predictScore c i = some (rows, b)) (hd : a4Decided rows) :
    ∃ d, c.treeControl = some d ∧ d.source = "sidecar" ∧ passAt ≤ Scmd.Score.round6 d.accepted d.nTargets := by
  obtain ⟨d, h1, h2, _, _, _, h6⟩ := r11Scorer_control hs hst (by decide) h hd
  exact ⟨d, h1, h2, by rw [passAt_is_s50]; exact h6⟩

/-- The tt-score row and R11's conjunct agree: the row passes iff the fraction the validity record carries meets
the bar. -/
theorem ttGoldRow_pass_iff (d : Option ControlDoc) (goldMin : Rat) :
    (ttGoldRow d goldMin).verdict = "pass" ↔ Scmd.Score.fracAtLeast goldMin (acceptFracOf d) = true := by
  unfold ttGoldRow
  cases acceptFracOf d with
  | none => simp [Scmd.Score.fracAtLeast]
  | some r => by_cases h : goldMin ≤ r <;> simp [h, Scmd.Score.fracAtLeast]

end Scmd.Tree.GoldControl
