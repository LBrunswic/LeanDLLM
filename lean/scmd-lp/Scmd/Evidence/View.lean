import Scmd.Evidence.Exact
import Scmd.View.PostBuild

/-!
# Evidence.View — #6 `Scmd.View.UniverseRuleClaim` and #5 `Scmd.View.SlotLayoutClaim`, from the built shard

Neither claim needs the view REBUILT (the build is ~15.4 h of row work plus 2.8 h of universe work at 25–35 GB,
`manifest.json` `stats.seconds`, `encode_pipeline.sh`'s 40 GB cap — outside this package's limits): the build
STORED what each rule reads.

* **#6 the universe rule** (`build2.py:897-921`): `gold` is every emitted row's write set (`examples/w`), `targets`
  the rows' consts (`examples/const.i64`), and `d1 = self.d1` (cutoff_v1's `d1_ranked`), which the build stored for
  every target (`examples/d1`) and every universe constant (`universe/d1`). Every gold member is in the universe
  (observed: 0 outside), so the rule's three unions are computable from the arrays; the ids the rule admits that
  `universe/ids.i64` lacks are the unencodable ones. Instruments: `tools/evidence/universe_rule.py` (numpy) and
  `Smoke/Evidence.lean`'s own recount from the bytes. **Closed in full** (every row and every constant), with one
  premise named: `encodable c` is read as "`c` is in `universe/ids.i64`", which is the builder's definition
  (`slot(c) is None` ⇒ not written, `build2.py:907-911`) — the 2 admitted-but-absent ids are exactly the manifest's
  `universe_unencodable = 2`.
* **#5 the slot layout** (`build2.py:584-660`): the claim is `stored c = slotStream c (own c) (comps c)`. `own c`
  and `comps c` are read off the build's own segment table (`universe/segs`: `[1, own_end, fam, c]` then
  `[start, end, fam, e]` per companion), so the check is that the stored stream IS the layout of its segments: the
  handle first, the segments tiling the stream with exactly one marker id (`%eqn` 2231 / `%ctor` 2232, the
  manifest's) and one handle hole between consecutive segments, equations before constructors, at most
  `ctors_max = 8` constructors, `ncomp` the companion count — and, where the companion is itself a universe
  constant (1,426 of 119,967), its view in `c`'s slot is its own slot's view. NOT re-derived: that the companion
  LIST is the release's defining equations / constructors (`companionsOf`'s `eqns`/`ctors`), which needs the
  release's relations and the builder's tokenizer (the build itself, see above). Instruments:
  `tools/evidence/slot_layout.py` over EVERY universe row, and `Smoke/Evidence.lean` evaluating `slotStream`
  literally on a strided sample.
-/

namespace Scmd.Evidence.View

open Scmd.View.PostBuild

/-! ## #6 the universe rule -/

inductive Instrument
  | python
  /-- the Lean reader; `stride` samples rows `i ≡ 0 mod stride` (1 = every row) -/
  | lean (stride : Nat)
  deriving Repr, DecidableEq

structure RuleInput where
  instrument : Instrument
  view : String
  deriving Repr, DecidableEq

/-- The rule's counts. -/
structure RuleObs where
  /-- distinct write-set members over the emitted rows -/
  goldPool : Nat
  /-- `|gold ∪ ⋃ d1(targets) ∪ ⋃ d1(gold)|` -/
  nRule : Nat
  /-- `universe/ids.i64` entries -/
  nUniverse : Nat
  /-- ids the rule admits that the universe lacks (the unencodable) -/
  ruleOutsideUniverse : Nat
  /-- universe ids the rule does not admit (must be 0) -/
  universeOutsideRule : Nat
  /-- gold members with no universe entry (0 ⇒ their d1 is stored) -/
  goldOutsideUniverse : Nat
  /-- targets that are universe constants whose two stored d1 lists differ (must be 0: one function) -/
  targetD1Disagree : Nat
  deriving Repr, DecidableEq

abbrev ruleSurface : Core.Surface := { Input := RuleInput, Obs := RuleObs }

def ruleActuator : Core.Actuator ruleSurface where
  id := "scmd-lp tools/evidence/universe_rule.py | Smoke/Evidence.lean universeRule"
  channel := .exec
  admits := fun i => match i.instrument with | .python => true | .lean k => k == 1

/-- The pinned figures: the manifest's `gold_pool`, `n_universe` and `universe_unencodable`. -/
def rulePredict (_ : RuleInput) : RuleObs :=
  { goldPool := Scmd.View.v6aEncodeGoldPool,
    nRule := Scmd.View.v6aEncodeNUniverse + Scmd.View.v6aEncodeUniverseUnencodable,
    nUniverse := Scmd.View.v6aEncodeNUniverse, ruleOutsideUniverse := Scmd.View.v6aEncodeUniverseUnencodable,
    universeOutsideRule := 0, goldOutsideUniverse := 0, targetD1Disagree := 0 }

def ruleDomain : Core.Domain ruleSurface := fun i => ruleActuator.admits i && i.view == pinnedViewDir

def ruleModel : Core.Model ruleSurface := Scmd.Evidence.Exact.model (S := ruleSurface) rulePredict

/-- **The universe-rule law**: a recount of the pinned shard's arrays returns the manifest's figures. A premise. -/
def UniverseRuleLink (E : Core.External ruleSurface) : Prop := Core.Link E ruleModel ruleDomain (fun _ _ => True)

/-- **Transfer**: under the law, for the build's `gold`/`targets`/`d1`/`encodable` whose counts the instrument
reported (its definitional premises `hg`, `hr`, `hu`), the claim holds. -/
theorem universeRule_of_link {E : Core.External ruleSurface} (hL : UniverseRuleLink E) {s s' : E.State}
    {i : RuleInput} {o : RuleObs} (hD : ruleDomain i = true) (hstep : E.step s i o s')
    (gold targets : List Nat) (d1 : Nat → List Nat) (encodable : Nat → Bool)
    (hg : gold.eraseDups.length = o.goldPool) (hr : (Scmd.View.universeIds gold targets d1).length = o.nRule)
    (hu : ((Scmd.View.universeIds gold targets d1).filter encodable).length = o.nUniverse) :
    Scmd.View.UniverseRuleClaim gold targets d1 encodable := by
  have h := Scmd.Evidence.Exact.observed_eq (S := ruleSurface) (p := rulePredict) hL hD hstep
  subst h
  exact ⟨hg, hu, hr⟩

/-- `tools/evidence/universe_rule.py` → `/data/scmd/scratch/v6/lp-evidence/universe_rule.json` (0.96 s), and the
Lean reader's recount of every row and constant (`Smoke/Evidence.lean`). -/
def ruleLog20261024 : List (Core.Observation ruleSurface) :=
  [⟨0, { instrument := .python, view := pinnedViewDir },
    { goldPool := 478286, nRule := 526401, nUniverse := 526399, ruleOutsideUniverse := 2,
      universeOutsideRule := 0, goldOutsideUniverse := 0, targetD1Disagree := 0 }⟩,
   ⟨1, { instrument := .lean 1, view := pinnedViewDir },
    { goldPool := 478286, nRule := 526401, nUniverse := 526399, ruleOutsideUniverse := 2,
      universeOutsideRule := 0, goldOutsideUniverse := 0, targetD1Disagree := 0 }⟩]

theorem ruleLog20261024_status :
    Core.status (Core.replay ruleModel ruleDomain () ruleLog20261024) = .corroborated := by decide +kernel

/-- @mirror the two ids the rule admits and the universe lacks (`universe_rule.json` `rule_outside_universe`). -/
def unencodableIds : List Nat := [1602294, 1602425]

/-! ## #5 the slot layout -/

structure LayoutInput where
  instrument : Instrument
  view : String
  deriving Repr, DecidableEq

structure LayoutObs where
  /-- universe rows checked -/
  nChecked : Nat
  /-- rows whose stored stream is the layout of its segments (all sub-checks) -/
  nOk : Nat
  /-- companions over the checked rows, and those that are themselves universe constants (cross-checked) -/
  nCompanions : Nat
  nCompanionsInUniverse : Nat
  deriving Repr, DecidableEq

abbrev layoutSurface : Core.Surface := { Input := LayoutInput, Obs := LayoutObs }

def layoutActuator : Core.Actuator layoutSurface where
  id := "scmd-lp tools/evidence/slot_layout.py | Smoke/Evidence.lean slotLayout"
  channel := .exec
  admits := fun i => match i.instrument with | .python => true | .lean k => decide (1 ≤ k)

/-- Rows `i < n` with `i % stride = 0`. -/
def strided (n stride : Nat) : Nat := (n + stride - 1) / stride

/-- Rows checked by an instrument (every one, or the strided sample). -/
def checkedRows : Instrument → Nat
  | .python => Scmd.View.v6aEncodeNUniverse
  | .lean k => strided Scmd.View.v6aEncodeNUniverse k

/-- The prediction: every checked row is its layout. The companion counts are reported, not predicted. -/
def layoutNear (i : LayoutInput) (_ o : LayoutObs) : Bool :=
  o.nChecked == checkedRows i.instrument && o.nOk == o.nChecked

def layoutPredict (i : LayoutInput) : LayoutObs :=
  { nChecked := checkedRows i.instrument, nOk := checkedRows i.instrument, nCompanions := 0,
    nCompanionsInUniverse := 0 }

def layoutDomain : Core.Domain layoutSurface := fun i => layoutActuator.admits i && i.view == pinnedViewDir

def layoutModel : Core.Model layoutSurface :=
  { MState := Unit, predict := fun _ i => layoutPredict i, next := fun _ _ => (), near := layoutNear }

/-- **The layout law**: every checked universe row of the pinned shard is the layout of its own segments. -/
def SlotLayoutLink (E : Core.External layoutSurface) : Prop := Core.Link E layoutModel layoutDomain (fun _ _ => True)

/-- The claim on the checked constants. -/
def SlotLayoutOn (stored own : Nat → List Scmd.Assembly.Cell) (comps : Nat → List Scmd.Assembly.Companion)
    (S : List Nat) : Prop :=
  Scmd.View.SlotLayoutClaim S stored own comps

/-- A full count is the claim on the checked constants. -/
theorem slotLayoutOn_of_count (stored own : Nat → List Scmd.Assembly.Cell)
    (comps : Nat → List Scmd.Assembly.Companion) (S : List Nat)
    (h : (S.filter (fun c => decide (stored c = Scmd.View.slotStream c (own c) (comps c)))).length = S.length) :
    SlotLayoutOn stored own comps S := by
  intro c hc
  have := List.length_filter_eq_length_iff.mp h c hc
  simpa using this

/-- `tools/evidence/slot_layout.py` over all 526,399 rows → `/data/scmd/scratch/v6/lp-evidence/slot_layout.json`
(8.4 s), and `Smoke/Evidence.lean`'s literal `slotStream` check on rows `≡ 0 mod 50` (10,528 rows). -/
def layoutLog20261024 : List (Core.Observation layoutSurface) :=
  [⟨0, { instrument := .python, view := pinnedViewDir },
    { nChecked := 526399, nOk := 526399, nCompanions := 119967, nCompanionsInUniverse := 1426 }⟩,
   ⟨1, { instrument := .lean 50, view := pinnedViewDir },
    { nChecked := 10528, nOk := 10528, nCompanions := 2419, nCompanionsInUniverse := 35 }⟩]

theorem layoutLog20261024_status :
    Core.status (Core.replay layoutModel layoutDomain () layoutLog20261024) = .corroborated := by decide +kernel

end Scmd.Evidence.View
