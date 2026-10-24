import Scmd.Evidence.Exact
import Scmd.View.PostBuild

/-!
# Evidence.TrainRows — #7 `Scmd.View.PostBuild.TrainRowsStatClaim`, closed by evidence

The claim: `splits.json`'s `stats.train_rows` is the number of the view's rows (`examples/const.i64`) whose
`assignment_by_id` entry is `train` in every named split — the count `identity` recomputes
(`scmd/train/v5e.py:697-717, 738-786`; `scmd/data/view/splits2.py:542-544`, `train_rows`).

Two instruments recount it, and both are observations of one surface:

* **`python`** — `tools/evidence/train_rows.py`: the run side's own `train_universe(root, Shard2(root), split)`,
  i.e. `train_rows(doc, shard, split)`, with `stats.train_rows`, the row count and the two input files' sha256;
* **`lean`** — `Smoke/Evidence.lean`'s re-derivation: it reads `examples/const.i64` and `splits.json` from the
  bytes and evaluates the claim's OWN left-hand side, `(consts.filter trainSide).length`, with `trainSide c` the
  conjunction over the split names of `assignment_by_id[str c][s] = "train"` (the sha256 fields are not
  recomputed by Lean: that instrument reports `none` for them).

The model predicts the pinned figures (`Scmd.View.PostBuild.pinnedSplits`, `Scmd.View.nTrainable`); the link
`TrainRowsLink` is a premise; the transfer `trainRowsStat_of_link` gives the claim of any `consts`/`trainSide`
whose filter count the instrument reported.
-/

namespace Scmd.Evidence.TrainRows

open Scmd.View.PostBuild

/-- Which instrument recounted. -/
inductive Instrument
  | python | lean
  deriving Repr, DecidableEq

/-- Recount the trainable rows of `view` under the split names `split`. -/
structure Input where
  instrument : Instrument
  view : String
  split : List String
  deriving Repr, DecidableEq

/-- What a recount reports. -/
structure Obs where
  /-- rows of `examples/const.i64` -/
  nConst : Nat
  /-- rows train-side in every named split (`len(train_universe(...))`; Lean: the filter count) -/
  nTrain : Nat
  /-- `splits.json` `stats.train_rows` -/
  statsTrainRows : Nat
  /-- sha256 of the two input files (`none`: the instrument does not hash) -/
  splitsSha256 : Option String
  constSha256 : Option String
  deriving Repr, DecidableEq

abbrev surface : Core.Surface := { Input := Input, Obs := Obs }

/-- `python lean/scmd-lp/tools/evidence/train_rows.py --view V --split a,b,…` (or the Lean reader). -/
def actuator : Core.Actuator surface where
  id := "scmd-lp tools/evidence/train_rows.py | Smoke/Evidence.lean trainRows"
  channel := .exec
  admits := fun i => !i.split.isEmpty

/-- The pinned sha256 of `examples/const.i64` (the manifest's `files`). -/
def pinnedConstSha : String := (Scmd.View.v6aEncodeFiles.lookup "examples/const.i64").getD ""

/-- The prediction at the pinned view: 556,042 rows, 552,219 train-side in all five slices, which `stats.train_rows`
records; the Python instrument also reports the two files' pinned sha256. -/
def pinnedObs (ins : Instrument) : Obs :=
  let sh (x : String) : Option String := match ins with | .python => some x | .lean => none
  { nConst := Scmd.View.v6aEncodeNExamples, nTrain := Scmd.View.nTrainable, statsTrainRows := pinnedSplits.trainRows,
    splitsSha256 := sh pinnedSplitsSha, constSha256 := sh pinnedConstSha }

def domain : Core.Domain surface := fun i =>
  actuator.admits i && i.view == pinnedViewDir && i.split == gen1SplitNames

def predict (i : Input) : Obs := pinnedObs i.instrument

def model : Core.Model surface := Scmd.Evidence.Exact.model (S := surface) predict

/-- **The recount law**: either instrument, at the pinned view and split, reports the pinned figures. A premise. -/
def TrainRowsLink (E : Core.External surface) : Prop := Core.Link E model domain (fun _ _ => True)

/-- The prediction satisfies the identity the claim states: the filter count is `stats.train_rows`. -/
theorem pinnedObs_consistent (ins : Instrument) :
    (pinnedObs ins).nTrain = (pinnedObs ins).statsTrainRows ∧ (pinnedObs ins).statsTrainRows = 552219 ∧
    (pinnedObs .python).constSha256 = some "ca5bcfe241eb894752810ff96eee66a2d7807e3ec0b9f581f1eea41d698bec29" := by
  cases ins <;> decide

/-- **Transfer**: under the law, if a recount at the pinned view reported the filter count of `consts` under
`trainSide` (the instrument's definition, which the Lean instrument evaluates literally), the claim holds of
them and of the pinned `splits.json`. -/
theorem trainRowsStat_of_link {E : Core.External surface} (hL : TrainRowsLink E) {s s' : E.State} {i : Input}
    {o : Obs} (hD : domain i = true) (hstep : E.step s i o s') (consts : List Nat) (trainSide : Nat → Bool)
    (hcount : (consts.filter trainSide).length = o.nTrain) : TrainRowsStatClaim consts trainSide pinnedSplits := by
  have h := Scmd.Evidence.Exact.observed_eq (S := surface) (p := predict) hL hD hstep
  subst h
  have ht : pinnedSplits.trainRows = Scmd.View.nTrainable := pinnedSplits_counts.2.2.1
  unfold TrainRowsStatClaim
  rw [ht, hcount]
  cases i.instrument <;> rfl

/-! ## The 2026-10-24 log (node1), recorded literally -/

def pythonRecount : Input := { instrument := .python, view := pinnedViewDir, split := gen1SplitNames }
def leanRecount : Input := { instrument := .lean, view := pinnedViewDir, split := gen1SplitNames }

/-- `tools/evidence/train_rows.py` → `/data/scmd/scratch/v6/lp-evidence/train_rows.json` (1.1 s, 0.57 GB), and the
Lean reader's own filter count over the same bytes. `Smoke/Evidence.lean` re-derives both entries. -/
def log20261024 : List (Core.Observation surface) :=
  [⟨0, pythonRecount,
    { nConst := 556042, nTrain := 552219, statsTrainRows := 552219,
      splitsSha256 := some "593fb232cc7ca9fd4079d7339d39ce97be46ee1d1c80f0ee16125a5085d97c6c",
      constSha256 := some "ca5bcfe241eb894752810ff96eee66a2d7807e3ec0b9f581f1eea41d698bec29" }⟩,
   ⟨1, leanRecount,
    { nConst := 556042, nTrain := 552219, statsTrainRows := 552219, splitsSha256 := none,
      constSha256 := none }⟩]

/-- **Computed**: both recounts corroborate. -/
theorem log20261024_status : Core.status (Core.replay model domain () log20261024) = .corroborated := by
  decide +kernel

theorem log20261024_all_corroborating :
    Core.replay model domain () log20261024 = [.corroborating, .corroborating] := by decide +kernel

end Scmd.Evidence.TrainRows
