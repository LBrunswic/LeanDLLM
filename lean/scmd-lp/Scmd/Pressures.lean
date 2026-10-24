import Core.Core
import Core.Instances
import Scmd.Store
import Scmd.Score
import Scmd.Verify
import Scmd.View
import Scmd.Corpus
import Scmd.Corpus.Parity
import Scmd.Score.External
import Scmd.Pressures.Rulings
/-!
# Pressures — what the gates ask of the pipeline, as `Core.Pressure`s

A requirement is a goal over a model's predicted trace with a provenance (`Core.Pressure`). This file states the
requirements the gen-1 gates impose on four of the pipeline's externals:

* **the metric store** (`Scmd.Store.model`): the pointer is not blind. GAP-RUNS-016: `s18-main150m` trained 263,800
  steps with `ptr_frac_gold = 0.0` in its store and nobody read it (CLAUDE.md, 2026-08-16; `reports/gaps/S18.json`).
  The pressure asks that every recorded step's `ptr_frac_gold` is present and positive. The code's guard
  (`Runner._ptr_guard`) is weaker: it refuses only when the first 50 logged steps all read zero (`ptrGuardRefuses`).
* **the verifier** (`Scmd.Verify.model W`), with the S50 draft's bounds (`Scmd.Score.s50Draft`): the gold control
  accepts at least 0.99, the corrupt control accepts none, unverified candidates are at most 0.01, and every scored
  target carries at least 33 draws. Each is computed as `v5e_score.py` computes it: an empty control is `none`, and an
  absent or empty control fails.
* **the view builder** (`Scmd.View.model`): the shard–vocabulary contract. Every manifest the builder writes passes
  `check_view_id` and `v5e.contract` for the run's tier (GAP-RUNS-016's guard, `check_shard_vocab_contract`).
* **the corpus** (`Scmd.Corpus.greenPressure`, defined in `Scmd/Corpus.lean`; re-exported here).

What is proved about each pressure, and what is not, is part of the statement:

* the corrupt control, the draw count, the gold control and the unverified bound are all `Tolerant`
  (`corrupt_tolerant`, `draws_tolerant`, `gold_tolerant`, `unverified_tolerant`), so `resolve_sound` transfers each
  through the verifier link (`corrupt_real`, `gold_real`, `unverified_real`). The verifier's tolerance compares credit
  AND `unverified`-ness (round 3): an `unverified` is predicted by the harness model (`Verify.Semantics.harness`) or it
  refutes, so it can no longer turn a predicted acceptance into a failure inside tolerance. Where the harness is
  predicted silent on every request, the model never predicts `unverified` (`semVerdict_ne_unverified`) and resolves
  the unverified bound (`unverified_resolves`); the bound then holds of the real run exactly when the link does;
* the shard–vocabulary contract is tolerant (the builder's model is exact) and is resolved by the pinned build for
  the pilot tier (`shardVocab_pilot_resolves`). Under `BuildLink` it holds of every real build (`shardVocab_pilot_real`);
* the pointer pressure is resolved by any journal whose step records are all non-blind (`ptrNotBlind_resolves`). Its
  tolerance is `ptrNotBlind_TolerantClaim`, CLOSED with no premise (`ptrNotBlind_tolerant_holds`): the store's `near`
  is IEEE `Float` equality, and the one IEEE fact it needs (`FloatIeeePremise`) is a theorem of Lean v4.34.0's
  logical model of `Float` (`floatIeee`).

**Every pressure's source is an observation of the human surface** (principle 5), named by its id in
`Scmd.Pressures.Rulings`: a dated ruling of the maintainer (`human:<n> …`, corroborated, `ruling_sources_corroborated`)
or, where the requirement's only record is the UNSIGNED S50 draft or the package brief, a pending confirmation
(`human:confirm …`, `untested`, `pending_untested`). No source is a document line pretending to be a ruling.

Two pressures were added in round 2: the D-B5 parity (`parity`, `Scmd.Corpus.Parity.parityPressure`, source ruling 5)
and **the headline** (`headlineDecided`, on the scorer External `Scmd.Score.External`: every S50 score exits 0 and
writes its `measurements.json` with each arm's pass@32 complement row and single-run verdict row). The headline
pressure is `Tolerant` (`headlineDecided_tolerant`) and transfers through `ScoreLink`; under the draft stanza no plan
resolved it while A0's run tier was not in the `47b70ba` draft's `arms_by_tier` (`headline_unresolved_under_draft_47b70ba`), and no plan with a
command naming no `--gates` resolves it at `47b70ba` (`headline_unresolved_default_gates`).

**Two renderings are pending, not ruled** (round 2): the shard–vocabulary contract's words are the code's guard, not
ruling 6's (`pShardVocab`), and the headline's rows are this package's reading of ruling 0, which names the metric
and not the rows (`pHeadline`). Both are `Core.Human.Prompt.confirm`s with no answer, so both sources are `untested`.

**One verdict type from the verifier to the score.** `Scmd.Score.Verdict` is `Scmd.Verify.Verdict` (an `abbrev`), and
the counts here are `Scmd.Score.counts` of a verifier trace's observed verdicts (`nAccepted_eq_counts`): what the
verifier External answers is what pass@k counts (`passOfTrace?`), and the scorer's join reads the verifier's spelling
back to the same verdict (`verdictOfName_name`).

Sources: `scmd/train/run.py:268-272, 2310-2359, 2454-2456, 2703-2727` (`47b70ba`), `scmd/train/loop.py:1043-1051`,
`scmd/eval/v5e_score.py:492-552, 646-675`, `doc/v6-gates-draft-2026-10-19.toml:89-100, 137-165`.
No Mathlib, no `import Lean`.
-/

namespace Scmd.Pressures

open Scmd

/-! ## Generic facts about models and near traces -/

/-- A near trace has the same inputs as the predicted one. -/
theorem nearTrace_inputs {S : Core.Surface} {m : Core.Model S} {t t' : Core.Trace S} (h : Core.NearTrace m t t') :
    t.map Prod.fst = t'.map Prod.fst := by
  induction h with
  | nil => rfl
  | cons _ _ ih => simp [ih]

/-- A near trace has the predicted trace's length. -/
theorem nearTrace_length {S : Core.Surface} {m : Core.Model S} {t t' : Core.Trace S} (h : Core.NearTrace m t t') :
    t.length = t'.length := by
  have := congrArg List.length (nearTrace_inputs h)
  simpa using this

/-- Under a model that is exact on every input, a near trace is the predicted trace. -/
theorem nearTrace_eq_of_exact {S : Core.Surface} {m : Core.Model S} (hx : ∀ i, m.exactOn i)
    {t t' : Core.Trace S} (h : Core.NearTrace m t t') : t = t' := by
  induction h with
  | nil => rfl
  | cons hn _ ih => rw [hx _ _ _ hn, ih]

/-- The inputs of a predicted trace are the plan. -/
theorem run_inputs {S : Core.Surface} (m : Core.Model S) (ms : m.MState) (plan : List S.Input) :
    (m.run ms plan).1.map Prod.fst = plan := by
  induction plan generalizing ms with
  | nil => rfl
  | cons i is ih => simp [Core.Model.run, ih]

/-- Every observation of a predicted trace is a prediction, at some model state. -/
theorem mem_run {S : Core.Surface} (m : Core.Model S) (ms : m.MState) (plan : List S.Input) :
    ∀ x ∈ (m.run ms plan).1, ∃ s, x.2 = m.predict s x.1 := by
  induction plan generalizing ms with
  | nil => intro x hx; simp [Core.Model.run] at hx
  | cons i is ih =>
    intro x hx
    simp only [Core.Model.run, List.mem_cons] at hx
    rcases hx with rfl | hx
    · exact ⟨ms, rfl⟩
    · exact ih _ x hx

/-- Under a model whose state never moves, every observation of a predicted trace is the prediction at the
initial state. -/
theorem mem_run_const {S : Core.Surface} (m : Core.Model S) (hn : ∀ ms i, m.next ms i = ms) (ms : m.MState)
    (plan : List S.Input) : ∀ x ∈ (m.run ms plan).1, x.2 = m.predict ms x.1 := by
  induction plan with
  | nil => intro x hx; simp [Core.Model.run] at hx
  | cons i is ih =>
    intro x hx
    simp only [Core.Model.run, List.mem_cons, hn] at hx
    rcases hx with rfl | hx
    · rfl
    · exact ih x hx

/-- The input of an observation of a predicted trace is in the plan. -/
theorem mem_run_input {S : Core.Surface} (m : Core.Model S) (ms : m.MState) (plan : List S.Input)
    {x : S.Input × S.Obs} (hx : x ∈ (m.run ms plan).1) : x.1 ∈ plan := by
  have := List.mem_map_of_mem (f := Prod.fst) hx
  rwa [run_inputs] at this

/-! ## 1. The pointer is not blind — the metric store -/

/-- @mirror scmd.train.run.PTR_GUARD_STEPS — how many logged real-shard steps the in-loop guard reads. -/
def ptrGuardSteps : Nat := 50

/-- A step row whose gold pointer share is recorded and positive. `ptr_frac_gold = ptr_gold_n / n_masked`
(`loop.py:1048-1051`): positive means the step scored at least one gold pointer label. -/
def NotBlind (r : Store.StepRow) : Prop := ∃ g, r.ptrFracGold = some g ∧ 0 < g

/-- The query a pointer pressure reads: step rows. -/
def isStepsQuery : Store.Query → Bool
  | .steps _ => true
  | .evals _ => false

/-- **The pointer is not blind.** Every step row any query of the plan returns records a positive
`ptr_frac_gold`. Source: ruling 6, GAP-RUNS-016's correction (maintainer, 2026-08-16; s18-main150m logged
`ptr_frac_gold = 0.0` for 263,800 steps, `reports/gaps/S18.json`). src: scmd/train/run.py:2310-2329 -/
def ptrNotBlind : Core.Pressure Store.surface Store.model where
  id := "store.ptr_frac_gold_positive"
  source := rGapRuns016.id
  domain := isStepsQuery
  goal := fun t _ => ∀ x ∈ t, ∀ rs, x.2 = .steps rs → ∀ r ∈ rs, NotBlind r

/-- A row the replay returns was in the accumulator or was logged as a step record. -/
theorem mem_replaySteps (js : List Store.Record) (acc : List Store.StepRow) (r : Store.StepRow)
    (h : r ∈ Store.replaySteps js acc) : r ∈ acc ∨ Store.Record.step r ∈ js := by
  induction js generalizing acc with
  | nil => exact .inl h
  | cons x t ih =>
    cases x with
    | step r' =>
      rcases ih _ h with h1 | h1
      · rcases List.mem_append.mp h1 with h2 | h2
        · exact .inl h2
        · simp only [List.mem_singleton] at h2
          subst h2
          exact .inr (List.mem_cons_self ..)
      · exact .inr (List.mem_cons_of_mem _ h1)
    | resume s =>
      rcases ih _ h with h1 | h1
      · exact .inl (List.mem_filter.mp h1).1
      · exact .inr (List.mem_cons_of_mem _ h1)
    | header _ | run _ | eval _ | status _ | other _ =>
      rcases ih _ h with h1 | h1
      · exact .inl h1
      · exact .inr (List.mem_cons_of_mem _ h1)

/-- **A clean journal resolves the pressure.** If every step record of every run's journal is non-blind, any plan
of step queries resolves `ptrNotBlind`: a resume only deletes rows, it never invents one. -/
theorem ptrNotBlind_resolves (j : Store.Journal) (hj : ∀ run r, Store.Record.step r ∈ j run → NotBlind r)
    (plan : List Store.Query) (hp : ∀ q ∈ plan, isStepsQuery q = true) :
    Core.Resolves ptrNotBlind j plan := by
  refine ⟨hp, ?_⟩
  intro x hx rs hrs r hr
  have hs := mem_run_const Store.model (fun _ _ => rfl) j plan x hx
  have hq := hp x.1 (mem_run_input Store.model j plan hx)
  rw [hrs] at hs
  revert hs
  cases hx1 : x.1 with
  | evals q => rw [hx1] at hq; cases hq
  | steps run =>
    intro hs
    simp only [Store.model] at hs
    cases hs
    rcases mem_replaySteps _ [] r hr with h | h
    · cases h
    · exact hj run r h

/-- The pointer pressure survives the store's tolerance (#37). The store's `near` compares rows with the derived
`BEq`, whose `Float` field equality is IEEE `==` (a compiled primitive the kernel cannot reduce), so "equal rows
carry the same sign of `ptr_frac_gold`" needs one IEEE fact, `FloatIeeePremise`. CLOSED (`ptrNotBlind_tolerant_holds`):
the fact is proved of Lean v4.34.0's logical `Float` model (`floatIeee`), so #37 rests on no premise. -/
def ptrNotBlind_TolerantClaim : Prop := ptrNotBlind.Tolerant

/-- **The IEEE 754 comparison fact for `Float` `==` and `<`**: two floats that compare equal under `==` have the same
sign under `<` against `0`. Its source is the IEEE 754-2008 semantics of Lean's `Float`
(`Init/Data/Float/Float.lean` @ v4.34.0: "`Float` corresponds to the IEEE 754 *binary64* format", `Float.beq` "equal
according to IEEE 754", `Float.lt` the strict IEEE order), which Lean v4.34.0 gives a LOGICAL MODEL: `Float` is
`Float.Model` (`Init/Data/Float/Model/Float.lean`), whose `==` and `<` are `UnpackedFloat.compare = some .eq` /
`some .lt` (`Init/Data/Float/Model/Unpacked/Operations/Compare.lean:25-70`). Over that model it is a THEOREM
(`floatIeee`), so it is not a premise. What stays trusted is the toolchain's own: that the compiled `@[extern
"lean_float_beq"]`/`"lean_float_decLt"` C `double` operations agree with the model — a fact about evaluated code
(`Smoke/` readers, `#eval`), which no kernel proof here reads. -/
def FloatIeeePremise : Prop := ∀ a b : Float, (a == b) = true → 0 < a → 0 < b

/-- IEEE equality is a congruence for `compare` on the left: an unpacked float `compare`-equal to another compares to
everything as it does (two zeros of either sign; equal infinities; equal finite sign/mantissa/exponent). Pure case
analysis over `UnpackedFloat`, no canonical-form hypothesis needed. -/
theorem unpacked_compare_eq_congr (a b : Float.Model.UnpackedFloat) (h : a.compare b = some .eq)
    (x : Float.Model.UnpackedFloat) : x.compare a = x.compare b := by
  rcases a with sa | _ | sa | ⟨sa, ma, ea, ha⟩ <;> rcases b with sb | _ | sb | ⟨sb, mb, eb, hb⟩ <;>
    (try cases sa) <;> (try cases sb) <;> simp [Float.Model.UnpackedFloat.compare] at h <;>
    rcases x with sx | _ | sx | ⟨sx, mx, ex, hx⟩ <;> (try cases sx) <;>
    simp_all [Float.Model.UnpackedFloat.compare]

/-- **`FloatIeeePremise` holds of Lean's `Float`** (v4.34.0's logical model; see the definition). -/
theorem floatIeee : FloatIeeePremise := by
  intro a b hab h0
  have hab' : a.toModel.unpack.compare b.toModel.unpack = some .eq := by
    have : (a.toModel.unpack.compare b.toModel.unpack == some Ordering.eq) = true := hab
    simpa using this
  have h1 : ((0 : Float).toModel.unpack.compare a.toModel.unpack == some Ordering.lt) = true := by
    have : Float.lt 0 a = true := h0
    unfold Float.lt at this
    simpa [LT.lt, Float.Model.lt, Float.Model.UnpackedFloat.lt] using this
  have h2 : ((0 : Float).toModel.unpack.compare b.toModel.unpack == some Ordering.lt) = true := by
    rw [← unpacked_compare_eq_congr _ _ hab']; exact h1
  show Float.lt 0 b = true
  unfold Float.lt
  simpa [LT.lt, Float.Model.lt, Float.Model.UnpackedFloat.lt] using h2

/-- The derived `BEq` of a step row compares `ptr_frac_gold`. -/
theorem stepRow_beq_ptr {x y : Store.StepRow} (h : (x == y) = true) :
    (x.ptrFracGold == y.ptrFracGold) = true := by
  cases x; cases y
  simp only [BEq.beq] at h
  unfold Store.instBEqStepRow.beq at h
  simp only [Bool.and_eq_true] at h
  exact h.2.2.2.2.2.2.2.2.2.2.2.2.2.2

/-- Under the IEEE fact (`FloatIeeePremise`, proved: `floatIeee`), a row `BEq`-equal to a non-blind row is non-blind. -/
theorem notBlind_of_beq (hI : FloatIeeePremise) {x y : Store.StepRow} (h : (x == y) = true)
    (hx : NotBlind x) : NotBlind y := by
  obtain ⟨g, hg, hpos⟩ := hx
  have hp := stepRow_beq_ptr h
  rw [hg] at hp
  cases hy : y.ptrFracGold with
  | none => rw [hy] at hp; cases hp
  | some g' =>
    rw [hy] at hp
    exact ⟨g', hy, hI g g' hp hpos⟩

/-- A list `BEq`-equal to another holds, for each of the other's rows, a row `BEq`-equal to it. -/
theorem stepRows_beq_mem {a b : List Store.StepRow} (h : (a == b) = true) :
    ∀ y ∈ b, ∃ x ∈ a, (x == y) = true := by
  induction a generalizing b with
  | nil => cases b with
    | nil => intro y hy; cases hy
    | cons _ _ => cases h
  | cons x xs ih => cases b with
    | nil => cases h
    | cons y ys =>
      simp only [BEq.beq, List.beq, Bool.and_eq_true] at h
      intro z hz
      rcases List.mem_cons.mp hz with rfl | hz
      · exact ⟨x, List.mem_cons_self .., h.1⟩
      · obtain ⟨w, hw, hwz⟩ := ih h.2 z hz
        exact ⟨w, List.mem_cons_of_mem _ hw, hwz⟩

/-- **#37 from the IEEE fact**: the pointer pressure is tolerant, so `resolve_sound` transfers it through the store
link. Stated over the hypothesis for the round-7 register; `ptrNotBlind_tolerant_holds` discharges it. -/
theorem ptrNotBlind_tolerant (hI : FloatIeeePremise) : ptrNotBlind_TolerantClaim := by
  intro t t' ms hN
  induction hN with
  | nil => exact id
  | @cons i p o t t' hnear _ ih =>
    intro hg x hx rs hrs r hr
    rcases List.mem_cons.mp hx with rfl | hx
    · simp only at hrs
      subst hrs
      cases p with
      | evals _ => cases hnear
      | steps a =>
        have hab : (a == rs) = true := hnear
        obtain ⟨w, hw, hwr⟩ := stepRows_beq_mem hab r hr
        exact notBlind_of_beq hI hwr (hg (i, .steps a) (List.mem_cons_self ..) a rfl w hw)
    · exact ih (fun y hy => hg y (List.mem_cons_of_mem _ hy)) x hx rs hrs r hr

/-- **#37 closed, with no premise**: the pointer pressure is tolerant, by the IEEE fact proved of Lean's `Float`. -/
theorem ptrNotBlind_tolerant_holds : ptrNotBlind_TolerantClaim := ptrNotBlind_tolerant floatIeee

/-- The gold pointer shares the guard reads: the steps that logged one, in order (`g is None` is skipped,
run.py:2707-2709). -/
def goldSeen (rows : List Store.StepRow) : List Float := rows.filterMap (·.ptrFracGold)

/-- src: scmd/train/run.py:2703-2727 (`Runner._ptr_guard`) — the code's guard. After `PTR_GUARD_STEPS` logged values
it refuses iff their running `max`, started at `0.0`, is still `0.0`, i.e. iff none of them is `> 0` (Python's
`max(0.0, nan)` keeps `0.0`). It runs once, and only on a `shards`/`tree` source. -/
def ptrGuardRefuses (rows : List Store.StepRow) : Bool :=
  let g := (goldSeen rows).take ptrGuardSteps
  g.length == ptrGuardSteps && g.all (fun x => !(x > 0))

/-- The guard never refuses before 50 values are logged. -/
theorem ptrGuard_short (rows : List Store.StepRow) (h : (goldSeen rows).length < ptrGuardSteps) :
    ptrGuardRefuses rows = false := by
  simp only [ptrGuardRefuses, List.length_take, Bool.and_eq_false_iff]
  left
  simp only [beq_eq_false_iff_ne]
  omega

/-- The guard reads only the first 50 logged values: nothing after them can make it refuse, or stop it refusing.
This is where the code's guard is weaker than `ptrNotBlind`, which reads every step. -/
theorem ptrGuard_prefix (rows more : List Store.StepRow) (h : ptrGuardSteps ≤ (goldSeen rows).length) :
    ptrGuardRefuses (rows ++ more) = ptrGuardRefuses rows := by
  simp only [goldSeen] at h
  simp only [ptrGuardRefuses, goldSeen, List.filterMap_append]
  rw [List.take_append_of_le_length h]

/-! ## 2. The verifier controls and the validity bounds — S50 draft -/

abbrev VTrace := Core.Trace Verify.surface

/-- Accepted verdicts in a trace. -/
def nAccepted (t : VTrace) : Nat := t.countP (fun x => x.2 == .accepted)

/-- Unverified verdicts in a trace. -/
def nUnverified (t : VTrace) : Nat := t.countP (fun x => x.2 == .unverified)

/-- `a / n` as a rational, and `none` over nothing (an empty control is absent, never a pass). -/
def ratio (a n : Nat) : Option Rat := if n = 0 then none else some ((a : Rat) / (n : Rat))

/-- `round(a / n, 6)` as Python computes it: ONE definition, `Scmd.Score.round6` (exact rationals, half to even; the
float64 idealisation is stated there). Kept here as an abbreviation so this file's statements read as before.
src: scmd/eval/v5e_score.py:529 -/
abbrev round6 (a n : Nat) : Rat := Score.round6 a n

/-- `a / n` rounded to 6 decimals, and `none` over nothing: `Scmd.Score.ratio6`. -/
abbrev ratio6 (a n : Nat) : Option Rat := Score.ratio6 a n

/-- src: scmd/eval/v5e_score.py:522-531 — the gold control's acceptance: accepted over gold records, a decode error
or an unverified gold counted a failure, ROUNDED TO 6 DECIMALS before it is compared with `gold_accept_frac_min`
(`v = round(int(r["accepted"]) / n, 6); ok = … v >= gmin`); `None` when `n == 0`. -/
def goldFrac (t : VTrace) : Option Rat := ratio6 (nAccepted t) t.length

/-- The rounding matters at the bar: 9,899,995 accepted of 10,000,000 (0.9899995) rounds to 0.99 and passes in Python,
where the exact ratio is below 0.99. -/
theorem round6_at_bar : round6 9899995 10000000 = 99 / 100 ∧ ((9899995 : Rat) / 10000000) < 99 / 100 := by
  decide +kernel

/-- An exact tie rounds to even: 1/128 = 0.0078125 rounds to 0.007812 (Python: `round(1/128, 6) == 0.007812`). -/
theorem round6_tie_even : round6 1 128 = 7812 / 1000000 := by decide +kernel

/-- src: scmd/eval/v5e_score.py:522-536 — the corrupt control's accepted count; zero scored records is a
validity failure (`none`). -/
def corruptAccepted (t : VTrace) : Option Nat := if t.length = 0 then none else some (nAccepted t)

/-- src: scmd/eval/v5e_score.py:662-675 — unverified headline candidates over all of them; over none it is a
validity failure (`none`). -/
def unverifiedFrac (t : VTrace) : Option Rat := ratio (nUnverified t) t.length

/-- A fraction at most `hi`; an absent one fails. -/
def fracAtMost (hi : Rat) : Option Rat → Bool
  | some x => decide (x ≤ hi)
  | none => false

/-- The requests of a verifier trace. -/
def inputsOf (t : VTrace) : List Verify.Input := t.map Prod.fst

theorem inputsOf_run {T : SCMDB.Constitution.TT} (W : Verify.Semantics T) (ms : (Verify.model W).MState)
    (plan : List Verify.Input) : inputsOf ((Verify.model W).run ms plan).1 = plan :=
  run_inputs (Verify.model W) ms plan

/-- The draws a target carries among some requests. -/
def drawsOf (key : String) (is : List Verify.Input) : Nat := is.countP (fun i => i.target.key == key)

/-- src: scmd/eval/v5e_score.py:646-660 — the fewest draws any scored target carries; `none` (a validity failure)
when no target is scored. -/
def minDraws (targets : List String) (is : List Verify.Input) : Option Nat :=
  match targets.map (drawsOf · is) with
  | [] => none
  | c :: cs => some (cs.foldl min c)

/-- **Gold control** (LC.E.02): the gold proofs of a slice, verified as draws are, accept at least
`gold_accept_frac_min`. src: doc/v6-gates-draft-2026-10-19.toml:96-100,164 -/
def goldControl {T : SCMDB.Constitution.TT} (W : Verify.Semantics T) (θ : Score.S50Thresholds) :
    Core.Pressure Verify.surface (Verify.model W) where
  id := "eval.s50_gold_accept_frac"
  source := pGold.id
  domain := Verify.domain
  goal := fun t _ => Score.fracAtLeast θ.goldAcceptFracMin (goldFrac t) = true

/-- **Corrupt control** (LC.E.02): near misses of each gold (a gold pointer moved to another slot), none accepted
beyond `corrupt_accepted_max`. src: doc/v6-gates-draft-2026-10-19.toml:96-100,165 -/
def corruptControl {T : SCMDB.Constitution.TT} (W : Verify.Semantics T) (θ : Score.S50Thresholds) :
    Core.Pressure Verify.surface (Verify.model W) where
  id := "eval.s50_corrupt_accepted"
  source := pCorrupt.id
  domain := Verify.domain
  goal := fun t _ => Score.countAtMost θ.corruptAcceptedMax (corruptAccepted t) = true

/-- **Unverified bound**: unverified candidates at most `unverified_frac_max`. src: doc/v6-gates-draft-2026-10-19.toml:94,152 -/
def unverifiedBound {T : SCMDB.Constitution.TT} (W : Verify.Semantics T) (θ : Score.S50Thresholds) :
    Core.Pressure Verify.surface (Verify.model W) where
  id := "eval.s50_unverified_frac"
  source := pUnverified.id
  domain := Verify.domain
  goal := fun t _ => fracAtMost θ.unverifiedFracMax (unverifiedFrac t) = true

/-- **Draw count**: every scored target carries at least `draws_min` draws (`pass_at_k` refuses `n ≤ k`).
src: doc/v6-gates-draft-2026-10-19.toml:93,141 -/
def drawsAtLeast {T : SCMDB.Constitution.TT} (W : Verify.Semantics T) (θ : Score.S50Thresholds)
    (targets : List String) : Core.Pressure Verify.surface (Verify.model W) where
  id := "eval.s50_draws_min"
  source := pDrawsMin.id
  domain := Verify.domain
  goal := fun t _ => ∃ n, minDraws targets (inputsOf t) = some n ∧ θ.drawsMin ≤ n

/-- Observed `accepted` under the verifier's tolerance means predicted `accepted`. -/
theorem near_accepted (i : Verify.Input) (p o : Verify.Verdict) (h : Verify.near i p o = true)
    (ho : o = .accepted) : p = .accepted := by
  subst ho
  simp only [Verify.near] at h
  revert h
  cases p <;> decide

/-- Under the verifier's tolerance an observed trace holds exactly the predicted trace's accepted verdicts. -/
theorem nAccepted_near_eq {T : SCMDB.Constitution.TT} {W : Verify.Semantics T} {t t' : VTrace}
    (h : Core.NearTrace (Verify.model W) t t') : nAccepted t' = nAccepted t := by
  induction h with
  | nil => rfl
  | @cons i p o _ _ hn _ ih =>
    simp only [nAccepted, List.countP_cons] at ih ⊢
    rw [ih, Verify.near_accepted_iff (i := i) hn]

/-- …and exactly its `unverified` verdicts. -/
theorem nUnverified_near_eq {T : SCMDB.Constitution.TT} {W : Verify.Semantics T} {t t' : VTrace}
    (h : Core.NearTrace (Verify.model W) t t') : nUnverified t' = nUnverified t := by
  induction h with
  | nil => rfl
  | @cons i p o _ _ hn _ ih =>
    simp only [nUnverified, List.countP_cons] at ih ⊢
    rw [ih, Verify.near_unverified_iff (i := i) hn]

/-- Under the verifier's tolerance an observed trace never holds more accepted verdicts than the predicted one. -/
theorem nAccepted_near {T : SCMDB.Constitution.TT} {W : Verify.Semantics T} {t t' : VTrace}
    (h : Core.NearTrace (Verify.model W) t t') : nAccepted t' ≤ nAccepted t := by
  induction h with
  | nil => exact Nat.le_refl _
  | @cons i p o _ _ hn _ ih =>
    simp only [nAccepted, List.countP_cons] at ih ⊢
    have : (if (o == Verify.Verdict.accepted) = true then 1 else 0) ≤
        (if (p == Verify.Verdict.accepted) = true then 1 else 0) := by
      by_cases ho : o = .accepted
      · have := near_accepted i p o hn ho
        simp [ho, this]
      · simp [ho]
    omega

/-- **The corrupt control is tolerant**: the verifier's tolerance never turns a predicted rejection into an
acceptance. So `resolve_sound` transfers it through `VerifyLink`. -/
theorem corrupt_tolerant {T : SCMDB.Constitution.TT} (W : Verify.Semantics T) (θ : Score.S50Thresholds) :
    (corruptControl W θ).Tolerant := by
  intro t t' _ hn hg
  simp only [corruptControl, corruptAccepted] at hg ⊢
  have hl := nearTrace_length hn
  have ha := nAccepted_near hn
  by_cases h0 : t.length = 0
  · simp [h0, Score.countAtMost] at hg
  · have h0' : t'.length ≠ 0 := by omega
    simp only [h0, h0', ↓reduceIte, Score.countAtMost, decide_eq_true_eq] at hg ⊢
    omega

/-- **The draw-count pressure is tolerant**: it reads only the inputs, which a near trace shares. -/
theorem draws_tolerant {T : SCMDB.Constitution.TT} (W : Verify.Semantics T) (θ : Score.S50Thresholds)
    (targets : List String) : (drawsAtLeast W θ targets).Tolerant := by
  intro t t' _ hn hg
  simp only [drawsAtLeast, inputsOf] at hg ⊢
  rw [← nearTrace_inputs hn]
  exact hg

/-- `foldl min` is at least `n` when every element is. -/
theorem le_foldl_min (n c : Nat) (cs : List Nat) (hc : n ≤ c) (hcs : ∀ x ∈ cs, n ≤ x) : n ≤ cs.foldl min c := by
  induction cs generalizing c with
  | nil => exact hc
  | cons x xs ih =>
    simp only [List.foldl_cons]
    exact ih _ (Nat.le_min.mpr ⟨hc, hcs x (List.mem_cons_self ..)⟩) (fun y hy => hcs y (List.mem_cons_of_mem _ hy))

/-- **A plan with enough draws per target resolves the draw-count pressure** in the model. -/
theorem draws_resolves {T : SCMDB.Constitution.TT} (W : Verify.Semantics T) (θ : Score.S50Thresholds)
    (targets : List String) (plan : List Verify.Input) (hne : targets ≠ [])
    (henough : ∀ k ∈ targets, θ.drawsMin ≤ drawsOf k plan) (hadm : ∀ i ∈ plan, Verify.domain i = true)
    (ms : (Verify.model W).MState) : Core.Resolves (drawsAtLeast W θ targets) ms plan := by
  refine ⟨hadm, ?_⟩
  show ∃ n, minDraws targets (inputsOf ((Verify.model W).run ms plan).1) = some n ∧ θ.drawsMin ≤ n
  rw [inputsOf_run]
  unfold minDraws
  cases targets with
  | nil => exact absurd rfl hne
  | cons k ks =>
    refine ⟨_, rfl, le_foldl_min _ _ _ (henough k (List.mem_cons_self ..)) ?_⟩
    intro x hx
    obtain ⟨k', hk', rfl⟩ := List.mem_map.mp hx
    exact henough k' (List.mem_cons_of_mem _ hk')

/-- No pre-Lean verdict is `unverified`. -/
theorem preLean_ne_unverified (U : Verify.UClass) (i : Verify.Input) : Verify.preLean U i ≠ some .unverified := by
  unfold Verify.preLean
  split
  · simp
  · split
    · simp
    · split <;> simp

/-- Where the harness model says the oracle judges the request (`W.harness i = none`), the model does not predict
`unverified`. -/
theorem semVerdict_ne_unverified {T : SCMDB.Constitution.TT} (W : Verify.Semantics T) (i : Verify.Input)
    (hW : W.harness i = none) : Verify.semVerdict W i ≠ .unverified := by
  unfold Verify.semVerdict
  cases hpre : Verify.preLean W.uclass i with
  | some v =>
    intro h
    simp only at h
    subst h
    exact preLean_ne_unverified W.uclass i hpre
  | none =>
    simp only
    cases i.proof with
    | none => simp
    | some p =>
      by_cases hg : p.guard = true ∧ (Verify.textGuardU W.uclass (p.sent W i.target)).isSome = true
      · simp [hg]
      · simp only [hg, ↓reduceIte, hW]
        cases hs : Verify.SearchRefused W i p
        · simp only [Bool.false_eq_true, ↓reduceIte]
          by_cases h : Verify.Elaborates W i.target p <;> simp [h] <;> split <;> simp
        · simp

/-- Over a predicted trace of requests the harness model says the oracle judges, no verdict is `unverified`. -/
theorem nUnverified_run {T : SCMDB.Constitution.TT} (W : Verify.Semantics T) (plan : List Verify.Input)
    (hW : ∀ i ∈ plan, W.harness i = none) : nUnverified ((Verify.model W).run () plan).1 = 0 := by
  simp only [nUnverified, List.countP_eq_zero, beq_iff_eq]
  intro x hx
  obtain ⟨_, hs⟩ := mem_run (Verify.model W) () plan x hx
  rw [hs]
  exact semVerdict_ne_unverified W x.1 (hW x.1 (mem_run_input (Verify.model W) () plan hx))

/-- **The model resolves the unverified bound for every non-empty admitted plan the harness model says the oracle
judges**, whatever the bound (≥ 0). With `unverified_tolerant` this now transfers (`unverified_real`): the real run
meets the bound exactly when the link holds. -/
theorem unverified_resolves {T : SCMDB.Constitution.TT} (W : Verify.Semantics T) (θ : Score.S50Thresholds)
    (hθ : 0 ≤ θ.unverifiedFracMax) (plan : List Verify.Input) (hne : plan ≠ [])
    (hadm : ∀ i ∈ plan, Verify.domain i = true) (hW : ∀ i ∈ plan, W.harness i = none) :
    Core.Resolves (unverifiedBound W θ) () plan := by
  refine ⟨hadm, ?_⟩
  have hl : ((Verify.model W).run () plan).1.length ≠ 0 := by
    have := congrArg List.length (run_inputs (Verify.model W) () plan)
    simp only [List.length_map] at this
    rw [this]
    exact fun h => hne (List.eq_nil_of_length_eq_zero h)
  simp only [unverifiedBound, unverifiedFrac, ratio, hl, ↓reduceIte, nUnverified_run W plan hW, fracAtMost,
    decide_eq_true_eq, Rat.div_def]
  simpa using hθ

/-- A single admitted-or-not request, for the examples. -/
def someRequest : Verify.Input := default

/-- The verifier's tolerance admits an `unverified` observation of a prediction exactly when the prediction is
`unverified` (round 3; it used to admit one of every prediction). -/
theorem near_unverified {T : SCMDB.Constitution.TT} (W : Verify.Semantics T) (p : Verify.Verdict) :
    (Verify.model W).near someRequest p .unverified = true ↔ p = .unverified := by
  show Verify.near someRequest p .unverified = true ↔ p = .unverified
  cases p <;> decide

/-- **The gold control is tolerant**: the verifier's tolerance preserves the number of acceptances and the length,
so the gold fraction of a real trace within tolerance is the predicted one. -/
theorem gold_tolerant {T : SCMDB.Constitution.TT} (W : Verify.Semantics T) (θ : Score.S50Thresholds) :
    (goldControl W θ).Tolerant := by
  intro t t' _ hn hg
  simp only [goldControl, goldFrac] at hg ⊢
  rw [nAccepted_near_eq hn, ← nearTrace_length hn]
  exact hg

/-- **The unverified bound is tolerant**: the tolerance preserves the number of `unverified` verdicts and the
length. -/
theorem unverified_tolerant {T : SCMDB.Constitution.TT} (W : Verify.Semantics T) (θ : Score.S50Thresholds) :
    (unverifiedBound W θ).Tolerant := by
  intro t t' _ hn hg
  simp only [unverifiedBound, unverifiedFrac] at hg ⊢
  rw [nUnverified_near_eq hn, ← nearTrace_length hn]
  exact hg

/-- Under the round-2 tolerance (`unverified` near every prediction) the gold control was NOT tolerant: a predicted
acceptance observed as `unverified` turned a gold fraction of 1 into 0. Kept as the reason the tolerance changed. -/
theorem gold_not_tolerant_round2 :
    Score.fracAtLeast Score.s50Draft.goldAcceptFracMin (goldFrac [(someRequest, .accepted)]) = true ∧
    Score.fracAtLeast Score.s50Draft.goldAcceptFracMin (goldFrac [(someRequest, .unverified)]) = false := by
  decide +kernel

/-- **Transfer of the gold control**: under `VerifyLink`, a real run of a plan the model says meets the gold bound
meets it. -/
theorem gold_real {T : SCMDB.Constitution.TT} {W : Verify.Semantics T} {E : Core.External Verify.surface}
    {R : E.State → Unit → Prop} (hL : Verify.VerifyLink W E R) (θ : Score.S50Thresholds) {plan : List Verify.Input}
    (hC : Core.Resolves (goldControl W θ) () plan) {s s' : E.State} {t : VTrace}
    (hR : R s ()) (hRuns : Core.Runs E s plan t s') :
    Score.fracAtLeast θ.goldAcceptFracMin (goldFrac t) = true :=
  (Core.resolve_sound (goldControl W θ) (gold_tolerant W θ) hL hC hR hRuns).1

/-- **Transfer of the unverified bound**: under `VerifyLink`, a real run of a plan the harness model says the oracle
judges meets the bound. -/
theorem unverified_real {T : SCMDB.Constitution.TT} {W : Verify.Semantics T} {E : Core.External Verify.surface}
    {R : E.State → Unit → Prop} (hL : Verify.VerifyLink W E R) (θ : Score.S50Thresholds)
    (hθ : 0 ≤ θ.unverifiedFracMax) {plan : List Verify.Input} (hne : plan ≠ [])
    (hadm : ∀ i ∈ plan, Verify.domain i = true) (hW : ∀ i ∈ plan, W.harness i = none) {s s' : E.State} {t : VTrace}
    (hR : R s ()) (hRuns : Core.Runs E s plan t s') :
    fracAtMost θ.unverifiedFracMax (unverifiedFrac t) = true :=
  (Core.resolve_sound (unverifiedBound W θ) (unverified_tolerant W θ) hL
    (unverified_resolves W θ hθ plan hne hadm hW) hR hRuns).1

/-- The S50 draft's control bounds are the brief's: gold ≥ 0.99, corrupt = 0, unverified ≤ 0.01, draws ≥ 33. -/
theorem s50Draft_bounds :
    Score.s50Draft.goldAcceptFracMin = 99 / 100 ∧ Score.s50Draft.corruptAcceptedMax = 0 ∧
    Score.s50Draft.unverifiedFracMax = 1 / 100 ∧ Score.s50Draft.drawsMin = 33 := ⟨rfl, rfl, rfl, rfl⟩

/-- A corrupt control transferred through the verifier link: under `VerifyLink`, any real run of a plan the model
says accepts no near miss accepts none either. -/
theorem corrupt_real {T : SCMDB.Constitution.TT} {W : Verify.Semantics T} {E : Core.External Verify.surface}
    {R : E.State → Unit → Prop} (hL : Verify.VerifyLink W E R) {plan : List Verify.Input}
    (hC : Core.Resolves (corruptControl W Score.s50Draft) () plan) {s s' : E.State} {t : VTrace}
    (hR : R s ()) (hRuns : Core.Runs E s plan t s') :
    Score.countAtMost 0 (corruptAccepted t) = true :=
  (Core.resolve_sound (corruptControl W Score.s50Draft) (corrupt_tolerant W _) hL hC hR hRuns).1

/-! ## 3. The shard–vocabulary contract — the view builder -/

/-- **The shard–vocabulary contract** (GAP-RUNS-016's guard, `check_shard_vocab_contract` on a v6 view): every
manifest the builder writes carries the run's declared view id, and passes `v5e.contract` for the run's tokenizer,
tier and core. src: scmd/train/run.py:2310-2359, scmd/train/v5e.py:155-172, 208-296 -/
def shardVocab (declared repoTokId : String) (tier : Geometry.Tier) (coreShown : Bool) :
    Core.Pressure View.surface View.model where
  id := "run.shard_vocab_contract"
  source := pShardVocab.id
  domain := View.domain
  goal := fun t _ => ∀ x ∈ t, View.checkViewId declared x.2 = [] ∧ View.contract x.2 repoTokId tier coreShown = []

/-- The contract pressure is tolerant: the builder's model is exact. -/
theorem shardVocab_tolerant (declared repoTokId : String) (tier : Geometry.Tier) (coreShown : Bool) :
    (shardVocab declared repoTokId tier coreShown).Tolerant := by
  intro t t' _ hn hg
  rw [← nearTrace_eq_of_exact View.model_exact hn]
  exact hg

/-- The pilot run's contract on the gen-1 view. -/
abbrev pilotContract : Core.Pressure View.surface View.model :=
  shardVocab View.v6aEncodeViewId Tok.cst2kV6Id Geometry.pilotV6 true

/-- **The pinned build resolves the pilot's contract**: building the encode view whole writes a manifest the
pilot tier accepts. -/
theorem shardVocab_pilot_resolves (i : View.BuildInput) (hs : i.spec = View.v6aEncode) (hl : i.limit = none) :
    Core.Resolves pilotContract () [i] := by
  have hD : View.domain i = true := by
    simp only [View.domain, View.actuator, hs, hl, View.v6aEncode_valid, View.pinned, ↓reduceIte,
      Option.isSome_some, Option.isNone_none, Bool.and_self]
  refine ⟨fun j hj => by simp only [List.mem_singleton] at hj; subst hj; exact hD, ?_⟩
  intro x hx
  simp only [Core.Model.run, List.mem_singleton] at hx
  subst hx
  show View.checkViewId _ (View.model.predict () i) = [] ∧ View.contract (View.model.predict () i) _ _ _ = []
  rw [View.predict_v6aEncode i hs]
  exact ⟨View.v6aEncode_contract.2, View.v6aEncode_contract.1⟩

/-- **Transfer**: under the builder's link, the real build of the pinned spec writes a manifest the pilot run
accepts. -/
theorem shardVocab_pilot_real {E : Core.External View.surface} (hL : View.BuildLink E) (i : View.BuildInput)
    (hs : i.spec = View.v6aEncode) (hl : i.limit = none) {s s' : E.State} {t : Core.Trace View.surface}
    (hRuns : Core.Runs E s [i] t s') : pilotContract.goal t () :=
  (Core.resolve_sound pilotContract (shardVocab_tolerant _ _ _ _) hL (shardVocab_pilot_resolves i hs hl)
    trivial hRuns).1

/-! ## 4. The corpus — `Scmd/Corpus.lean`, `Scmd/Corpus/Parity.lean` -/

/-- The corpus pressure, as `Scmd.Corpus` states it: the pinned release certifies green. Its source is a PENDING
confirmation (`pCorpusGreen`): the package brief, with no verbatim maintainer words. -/
abbrev corpusGreen : Core.Pressure Corpus.surface Corpus.model := Corpus.greenPressure

theorem corpusGreen_source : corpusGreen.source = pCorpusGreen.id := rfl

/-- **The D-B5 parity** (`Scmd.Corpus.Parity.parityPressure`): every difference between the v6a release gen-1 reads
and the v6b release scmd-check certifies is one the maintainer accepted. Source: ruling 5. -/
abbrev parity : Core.Pressure Corpus.Parity.surface Corpus.Parity.model := Corpus.Parity.parityPressure

theorem parity_source : parity.source = Corpus.Parity.dB5RulingId := rfl

/-! ## 5. The headline — the scorer External (`Scmd/Score/External.lean`) -/

/-- The single-run verdict row of each arm, under a stage's prefix. -/
def verdictKeys (stage : String) (arms : List String) : List String :=
  arms.map (fun a => Score.External.stageKey stage ("single_verdict." ++ a))

/-- The pass@32 complement row of each arm and seed (`eval.pass32_v5e_complement.<arm>.seed<s>`): the metric ruling 0
makes the standard. src: scmd/eval/v5e_score.py:640-650 (`passRows`, `Score.External.predictScore`) -/
def pass32Keys (arms : List String) (seeds : List Nat) : List String :=
  arms.flatMap (fun a => seeds.map (fun s => "eval.pass32_v5e_complement." ++ a ++ ".seed" ++ toString s))

/-- The gen-1 arms read against a0 (the S50 draft's `arms` less its control). -/
def gen1Arms : List String := ["a1", "a4", "a8"]

/-- What a score must hold: it exits 0, its `measurements.json` is written, and every key is a row of it. -/
def Decided (keys : List String) (o : Score.External.ScoreObs) : Prop :=
  o.exit = 0 ∧ ∃ rows, o.rows = some rows ∧ ∀ k ∈ keys, ∃ r ∈ rows, r.key = k

/-- The keys the headline needs: each arm's pass@32 complement row (per seed) and its single-run verdict row. -/
def headlineKeys (arms : List String) (seeds : List Nat) : List String :=
  pass32Keys arms seeds ++ verdictKeys "S50" arms

/-- **The headline is decided**: every S50 score of the plan exits 0 and writes, for each arm read against a0, its
verified pass@32 complement row for every seed AND its single-run verdict row. Ruling 0 makes verified pass@32+ the
standard; it does not name rows, so the rendering is a PENDING confirmation (`pHeadline`, `untested`), not the
ruling itself. Whether a verdict is `better`, `worse` or `undecided` is the campaign's; that the pass@32 measurement
and the verdict are computed and written is the requirement. src: scmd/eval/v5e_score.py:640-650, 857-908;
doc/v6-gates-draft-2026-10-19.toml:121-124 -/
def headlineDecided (arms : List String) (seeds : List Nat := [1]) :
    Core.Pressure Score.External.surface Score.External.model where
  id := "eval.s50_single_verdict_written"
  source := pHeadline.id
  domain := Score.External.domain
  goal := fun t _ => ∀ x ∈ t, Decided (headlineKeys arms seeds) x.2

/-- A predicted row matched in the observed rows has its key among them. -/
theorem key_of_matchesIn {p : Score.External.Row} {rows : List Score.External.Row}
    (h : p.matchesIn rows = true) : ∃ r ∈ rows, r.key = p.key := by
  unfold Score.External.Row.matchesIn at h
  cases hf : rows.find? (·.key == p.key) with
  | none => rw [hf] at h; cases h
  | some r =>
    refine ⟨r, List.mem_of_find?_eq_some hf, ?_⟩
    have := List.find?_some hf
    simpa using this

/-- `Decided` survives the scorer's tolerance. -/
theorem decided_near {keys : List String} {i : Score.External.ScoreCmd} {p o : Score.External.ScoreObs}
    (hn : Score.External.near i p o = true) (hp : Decided keys p) : Decided keys o := by
  obtain ⟨he, rows, hr, hk⟩ := hp
  simp only [Score.External.near, hr, Bool.and_eq_true, beq_iff_eq] at hn
  obtain ⟨hex, hm⟩ := hn
  cases ho : o.rows with
  | none => rw [ho] at hm; cases hm
  | some rs =>
    rw [ho] at hm
    refine ⟨hex ▸ he, rs, ho, fun k hk' => ?_⟩
    obtain ⟨r, hr', rfl⟩ := hk k hk'
    have := List.all_eq_true.1 hm r hr'
    exact key_of_matchesIn this

/-- **The headline pressure is tolerant**: the scorer's tolerance compares exit codes exactly and finds every
predicted row's key among the observed rows. -/
theorem headlineDecided_tolerant (arms : List String) (seeds : List Nat := [1]) :
    (headlineDecided arms seeds).Tolerant := by
  intro t t' _ hn hg
  induction hn with
  | nil => intro x hx; cases hx
  | @cons i p o tt tt' hpo _ ih =>
    intro x hx
    rcases List.mem_cons.1 hx with h | h
    · subst h
      exact decided_near (i := i) hpo (hg (i, p) (List.mem_cons_self ..))
    · exact ih (fun y hy => hg y (List.mem_cons_of_mem _ hy)) x h

/-- **Transfer**: under the scorer link, a plan the model decides is decided by the real `v5e-score`. -/
theorem headline_real {E : Core.External Score.External.surface} {R : E.State → Score.External.Campaign → Prop}
    (hL : Score.External.ScoreLink E R) (arms : List String) (seeds : List Nat) {c : Score.External.Campaign}
    {plan : List Score.External.ScoreCmd} (hC : Core.Resolves (headlineDecided arms seeds) c plan) {s s' : E.State}
    {t : Core.Trace Score.External.surface} (hR : R s c) (hRuns : Core.Runs E s plan t s') :
    ∀ x ∈ t, Decided (headlineKeys arms seeds) x.2 :=
  (Core.resolve_sound (headlineDecided arms seeds) (headlineDecided_tolerant arms seeds) hL hC hR hRuns).1

/-- **(HISTORICAL) No certificate existed under the `47b70ba` draft stanza, whose A0 tier was a placeholder**: a
campaign scored against `s50DraftStanza47b70ba` holding a job of the pinned A0 launch is predicted exit 1
(`a0_handoff_exit_any_gates_47b70ba`), so no non-empty score plan resolves the headline. The fixed draft names A0's
real tier (`Score.External.a0_handoff_label`), so this obstruction is gone. -/
theorem headline_unresolved_under_draft_47b70ba (arms : List String) (seeds : List Nat) (c : Score.External.Campaign)
    (hst : ∀ st ∈ c.s50Stanzas, st = Score.External.s50DraftStanza47b70ba) {j : Score.External.Job} (hj : j ∈ c.jobs)
    (ht : j.runTier = some Score.External.a0RunTier)
    (hpop : j.populationSha = none ∨ j.populationSha = some c.popSha)
    (plan : List Score.External.ScoreCmd) (hne : plan ≠ []) :
    ¬ Core.Resolves (headlineDecided arms seeds) c plan := by
  intro ⟨hdom, hg⟩
  cases plan with
  | nil => exact hne rfl
  | cons i is =>
    have h := hg (i, Score.External.model.predict c i) (by simp [Core.Model.run])
    have hs : i.stage = "S50" := by
      have := hdom i (List.mem_cons_self ..)
      simp only [headlineDecided, Score.External.domain, Bool.and_eq_true, beq_iff_eq] at this
      exact this.2
    have he : Score.External.model.predict c i = { exit := 1, rows := none } :=
      Score.External.a0_handoff_exit_any_gates_47b70ba c i hst hs hj ht hpop
    rw [he] at h
    exact absurd h.1 (by simp)

/-- **No certificate exists without `--gates` at `47b70ba`**: every S50 score that names no gate file reads
`config/gates.toml`, which holds no S50 stanza, and is refused (`Score.External.default_gates_refused`). -/
theorem headline_unresolved_default_gates (arms : List String) (seeds : List Nat) (c : Score.External.Campaign)
    (hc : Score.External.DefaultGatesAt47b70ba c) (plan : List Score.External.ScoreCmd)
    (hp : ∃ i ∈ plan, i.gates = "") : ¬ Core.Resolves (headlineDecided arms seeds) c plan := by
  intro ⟨hdom, hg⟩
  obtain ⟨i, hi, hgi⟩ := hp
  have hs : i.stage = "S50" := by
    have := hdom i hi
    simp only [headlineDecided, Score.External.domain, Bool.and_eq_true, beq_iff_eq] at this
    exact this.2
  have hin : i ∈ (Score.External.model.run c plan).1.map Prod.fst := by
    have hr := run_inputs Score.External.model c plan
    rw [hr]; exact hi
  obtain ⟨x, hx, hx1⟩ := List.mem_map.1 hin
  have hx2 := mem_run_const Score.External.model (fun _ _ => rfl) c plan x hx
  have he : Score.External.model.predict c i = { exit := 1, rows := none } :=
    Score.External.default_gates_refused c hc i hgi hs
  have h := hg x hx
  rw [hx2, hx1, he] at h
  exact absurd h.1 (by simp)

/-! ## 5b. The run row's tokenizer provenance — the store's run-row surface -/

/-- **The run-row tokenizer hand-off check** (card → run row): the `tokenizer_id` a gen-1 (`cst2k`) launch records
(`Store.tokenizerIdentity`, what the run-provenance link predicts) is the recorded spelling of the fitted card's
`tokenizer_id` (`Tok.Fit.pinnedCard`). -/
def runTokenizerHandoffOk : Bool :=
  Store.tokenizerIdentity "cst2k" == some (Store.recordedTokenizerId "cst2k" Tok.Fit.pinnedCard.tokenizerId)

/-- **The check FAILS at `47b70ba`**: `tokenizer_identity` reads the committed DEFAULT cst2k artifact (the v5e
`e0e67e4c…`), not the view's `cst2k_v6` (`1fe53b24…`), so every gen-1 run row records the wrong tokenizer. Under
`Store.RunProvenanceLink` that row is what the index answers (`Store.run_tokenizer_observed`): the drift is a
fact the model predicts, and a fix in Python that records `cst2k:1fe53b24…` would REFUTE the link until the model
moves with it. src: scmd/train/run.py:2290-2300, scmd/train/v5e.py:180-205 -/
theorem runTokenizerHandoff_fails : runTokenizerHandoffOk = false := by decide +kernel

/-! ## 6. One verdict type, from the verifier to the score -/

/-- The verdicts a verifier trace observed: `Scmd.Score.Verdict`s, the same type. -/
def verdictsOf (t : VTrace) : List Score.Verdict := t.map Prod.snd

/-- **The verifier's acceptances are the score's successes**: `nAccepted` is `Score.counts`' success count of the
observed verdicts. -/
theorem nAccepted_eq_counts (t : VTrace) : nAccepted t = (Score.counts (verdictsOf t)).2 := by
  simp only [nAccepted, Score.counts, verdictsOf, List.countP_map]
  rfl

/-- The trace's length is `Score.counts`' draw count. -/
theorem length_eq_counts (t : VTrace) : t.length = (Score.counts (verdictsOf t)).1 := by
  simp [Score.counts, verdictsOf]

/-- pass@k of one target's verifier trace, computed by `Scmd.Score` on what the verifier External answered. -/
def passOfTrace? (t : VTrace) (k : Nat) : Option Score.Frac := Score.passOfVerdicts? (verdictsOf t) k

/-- The scorer's join reads a verdict the verifier wrote back as itself (`v5e_score.join` on `Verdict.name`). -/
theorem verdictOfName_name (v : Verify.Verdict) : Score.External.verdictOfName v.name = v := by
  simp [Score.External.verdictOfName, Verify.Verdict.ofName_name]

/-! ## 7. Every source is the human log's -/

/-- The sources of the pressures this file states. -/
def sources : List String :=
  [ptrNotBlind.source, pGold.id, pCorrupt.id, pUnverified.id, pDrawsMin.id, pShardVocab.id, corpusGreen.source,
   parity.source, (headlineDecided gen1Arms).source]

/-- **Every source names the human log**: a ruling (corroborated) or a pending confirmation (untested). -/
theorem sources_known : ∀ id ∈ sources, knownSource id = true := by decide

end Scmd.Pressures
