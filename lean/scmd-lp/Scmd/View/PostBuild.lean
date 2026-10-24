import Core.Core
import Scmd.View

/-!
# View.PostBuild — the view's post-build step as an External

After `cli2 build` writes the shard, four more `cli2` subcommands write what the run side reads beside it
(`~/LeanDLLM-v6`, `47b70ba`, `scmd/data/view/cli2.py:252-391, 463-505`):

* `splits` → `<view>/splits.json` (`splits2.assign_slices` / `restrict`), and with `--population-fixture`
  the per-slice evaluation populations (`tests/fixtures/eval_populations_v6.json`);
* `cores` → `config/views/cores/<arm>.json` (`--recipe ambient500`: the release's 500 ambient constants);
* `audit` → `<view>/audit.json`;
* `probes` → `<view>/probes.json`.

Those files are what the run's guards check: `data.split` names against `splits.json`, `data.n_examples`
against the trainable count `identity` computes from it, `resolve_arm`'s core list against `n_core`. Here
they are OBSERVATIONS, read back by `Scmd.View.PostBuild.Observable`, and the counts `Scmd.View`
transcribed (`v6aEncodeNExamples`, `v6aEncodeHeldOut`, `nTrainable`) are the MODEL's prediction of them
(`pinnedSplits_*`): an edited `splits.json` refutes the link instead of passing silently.

* `Core.Surface`: Input — each subcommand's argv values (and the spec the `--spec` file holds), plus a
  plain read-back of a file a subcommand wrote (`cat`, for the population fixture, the second file
  `splits` writes); Obs — the parsed file.
* `Core.Actuator`: `python -m scmd.data.view.cli2 …` over `exec`.
* `Core.Model`: stateless; it predicts the pinned files for the pinned inputs, equality as tolerance.
* `PostBuildLink`: a `Core.Link`, a premise and never an axiom.

What the model does not reimplement (named, not hidden): the slice draw (`random.Random(20261019)` over
the release's candidates), the twin rule (an alpha twin of a held-out row is held out), `restrict` with
`--admit-missing-as-train`, `build_ambient_list`'s name/`decl_uid` resolution, and the audit and probe
figures. It predicts only what the pinned run wrote. No Mathlib and no `import Lean`.
-/

namespace Scmd.View.PostBuild
open Scmd.Geometry

/-! ## What is sent -/

/-- `cores --recipe`. src: scmd/data/view/cli2.py:485-487 -/
inductive Recipe
  | arms | init1164 | ambient500
  deriving Repr, DecidableEq

def Recipe.name : Recipe → String
  | .arms => "arms" | .init1164 => "init1164" | .ambient500 => "ambient500"

/-- The post-build inputs: each subcommand's argv values, and a read-back.
src: scmd/data/view/cli2.py:463-505 -/
inductive Input
  /-- `splits --spec --view [--reuse] [--admit-missing-as-train] [--database] [--carry-view]
  [--population-fixture]`; `spec` is what the `--spec` file holds. -/
  | splits (specPath : String) (spec : Spec) (view : String) (reuse : Option String) (admitMissing : Bool)
      (database carryView populationFixture : Option String)
  /-- `cores --view [--split a,b] --out --recipe [--database]`. -/
  | cores (view : String) (split : List String) (out : String) (recipe : Recipe) (database : Option String)
  /-- `audit --spec --view --database --rows --cores [--opaque]`. -/
  | audit (specPath : String) (spec : Spec) (view database : String) (rows : Nat) (cores opaqueFile : String)
  /-- `probes --spec --view --rows --h-rows [--draws] [--out-name] --cores`. -/
  | probes (specPath : String) (spec : Spec) (view : String) (rows hRows : Nat) (draws : List String)
      (outName cores : String)
  /-- `cat <path>`: a file a subcommand wrote, read back (the population fixture). -/
  | readBack (path : String)

private def opt (flag : String) : Option String → List String
  | some v => [flag, v]
  | none => []

/-- The argv the actuator runs. src: scmd/data/view/cli2.py:463-505 -/
def Input.argv : Input → List String
  | .splits sp _ v r am db cv pf =>
    ["python", "-m", "scmd.data.view.cli2", "splits", "--spec", sp, "--view", v] ++ opt "--reuse" r ++
      (if am then ["--admit-missing-as-train"] else []) ++ opt "--database" db ++ opt "--carry-view" cv ++
      opt "--population-fixture" pf
  | .cores v sl o rc db =>
    ["python", "-m", "scmd.data.view.cli2", "cores", "--view", v] ++
      (if sl.isEmpty then [] else ["--split", ",".intercalate sl]) ++
      ["--out", o, "--recipe", rc.name] ++ opt "--database" db
  | .audit sp _ v db n c op =>
    ["python", "-m", "scmd.data.view.cli2", "audit", "--spec", sp, "--view", v, "--database", db,
     "--rows", toString n, "--cores", c] ++ (if op.isEmpty then [] else ["--opaque", op])
  | .probes sp _ v n h ds on c =>
    ["python", "-m", "scmd.data.view.cli2", "probes", "--spec", sp, "--view", v, "--rows", toString n,
     "--h-rows", toString h] ++ (if ds.isEmpty then [] else ["--draws", ",".intercalate ds]) ++
      (if on.isEmpty then [] else ["--out-name", on]) ++ ["--cores", c]
  | .readBack p => ["cat", p]

/-! ## What comes back -/

/-- `splits.json` at the keys the run side reads. Object keys come back sorted (Lean's `Json` objects are
ordered maps), so `sizes` and `testRows` are sorted by slice name. src: scmd/data/view/splits2.py:174-350
(`assign_slices`), :438-511 (`restrict`), scmd/train/v5e.py:697-717 (`train_universe`) -/
structure SplitsObs where
  format : String
  scheme : String
  seed : Nat
  /-- `splits`: the split names, in the file's order. -/
  splits : List String
  sizes : List (String × Nat)
  /-- `stats.n_rows`: the view's rows the assignment covers. -/
  nRows : Nat
  /-- `stats.train_rows`: rows train-side in every split. -/
  trainRows : Nat
  /-- `stats.test_rows`, per slice. -/
  testRows : List (String × Nat)
  /-- `stats.cross_split_alpha_twins`: the twin rule's residue (must be 0). -/
  crossSplitAlphaTwins : Nat
  deriving Repr, DecidableEq

/-- `config/views/cores/<arm>.json`. src: scmd/data/view/core.py:148-182 (`build_ambient_list`), cli2.py:333-344 -/
structure CoreObs where
  format : String
  arm : String
  viewId : String
  databaseId : String
  split : String
  nTrainRows : Nat
  nUnresolved : Nat
  nInViewConsts : Nat
  nConstants : Nat
  deriving Repr, DecidableEq

/-- One population of the fixture: its slice, size, and the view and `splits.json` it was drawn on. -/
structure Population where
  slice : String
  n : Nat
  viewId : String
  splitsSha256 : String
  deriving Repr, DecidableEq

/-- `tests/fixtures/eval_populations_v6.json`. src: scmd/data/view/splits2.py:512-541 (`population_fixture`) -/
structure PopulationObs where
  format : String
  seed : Nat
  populations : List Population
  final : Bool
  deriving Repr, DecidableEq

/-- What one post-build input gives back. -/
inductive Obs
  | splits (o : SplitsObs)
  | core (o : CoreObs)
  | population (o : PopulationObs)
  /-- `audit.json`, at its `database_id`. -/
  | audit (databaseId : String)
  /-- `probes.json`, at its `view_id` and row count. -/
  | probes (viewId : String) (nRows : Nat)
  /-- A file that parsed as none of the above, or a subcommand that wrote nothing. -/
  | other
  deriving Repr, DecidableEq

abbrev surface : Core.Surface := { Input := Input, Obs := Obs }

/-- The actuator: `python -m scmd.data.view.cli2 <subcommand>`, and `cat` for a read-back, over `exec`. It
admits a subcommand whose `--spec` holds a spec `from_dict` accepts. src: scmd/data/view/cli2.py:440-547 -/
def actuator : Core.Actuator surface where
  id := "scmd.data.view.cli2 splits|cores|audit|probes"
  channel := .exec
  admits := fun
    | .splits _ s _ _ _ _ _ _ => s.valid
    | .audit _ s _ _ _ _ _ => s.valid
    | .probes _ s _ _ _ _ _ _ => s.valid
    | .cores .. => true
    | .readBack _ => true

/-! ## The model's prediction: the pinned files -/

/-- @mirror configs/pilot40m-v6.toml `data.split` — the five database-level slices
(`scmd.common.schemas.V6_SLICES`), in the order `splits.json` lists them. -/
def gen1SplitNames : List String := ["mathlib", "p2m", "ns_euler", "init", "std"]

/-- @mirror scmd.data.view.splits2.FORMAT_SLICES -/
def splitsFormat : String := "scmd-view-splits/3"

/-- The pinned `splits.json` of the encode view, `[m]` node1 (`/data/scmd/shards/corpus_v6_ml_view/splits.json`,
sha256 `593fb232…`, 2026-10-20; assigned on `v6a-ml-standin` and restricted with
`--admit-missing-as-train`, `stats.admitted_missing` 31). -/
def pinnedSplits : SplitsObs where
  format := splitsFormat
  scheme := "slices"
  seed := 20261019
  splits := gen1SplitNames
  sizes := [("init", 1000), ("ns_euler", 250), ("p2m", 500), ("std", 1000)]
  nRows := 556042
  trainRows := 552219
  testRows := [("init", 1001), ("mathlib", 964), ("ns_euler", 226), ("p2m", 636), ("std", 996)]
  crossSplitAlphaTwins := 0

/-- @mirror the pinned `splits.json`'s sha256, as the population fixture records it (`splits_sha256`). -/
def pinnedSplitsSha : String := "593fb232cc7ca9fd4079d7339d39ce97be46ee1d1c80f0ee16125a5085d97c6c"

/-- The pinned `ambient500.json`, `[m]` (`config/views/cores/ambient500.json`, sha256 `d7fae144…`). -/
def pinnedAmbient500 : CoreObs where
  format := "scmd-view-core/1"
  arm := "ambient500"
  viewId := v6aEncodeViewId
  databaseId := v6aEncode.databaseId
  split := ",".intercalate gen1SplitNames
  nTrainRows := 552219
  nUnresolved := 87
  nInViewConsts := 413
  nConstants := 500

/-- The pinned population fixture, `[m]` (`tests/fixtures/eval_populations_v6.json`): one population per
slice, each drawn on the encode view and its pinned `splits.json`. Its `n` per slice is `splits.json`'s
`test_rows`. -/
def pinnedPopulation : PopulationObs where
  format := "scmd-v6-population/1"
  seed := 20261019
  populations := pinnedSplits.testRows.map (fun p =>
    { slice := p.1, n := p.2, viewId := v6aEncodeViewId, splitsSha256 := pinnedSplitsSha })
  final := false

/-- @mirror the population fixture's repo path. -/
def populationFixturePath : String := "tests/fixtures/eval_populations_v6.json"

/-- The pinned view directory on node1 (`/data/scmd/shards/corpus_v6_ml_view`, the encode view). -/
def pinnedViewDir : String := "/data/scmd/shards/corpus_v6_ml_view"

/-- The files the post-build step left, each at its path, as the model predicts their contents. A
read-back (`cat`) of one of these paths is predicted to return exactly this. Paths are repo-relative or
absolute as the run side reads them. -/
def pinnedFiles : List (String × Obs) :=
  [(pinnedViewDir ++ "/splits.json", .splits pinnedSplits),
   ("config/views/cores/ambient500.json", .core pinnedAmbient500),
   (populationFixturePath, .population pinnedPopulation),
   (pinnedViewDir ++ "/audit.json", .audit v6aEncode.databaseId),
   (pinnedViewDir ++ "/probes.json", .probes v6aEncodeViewId 20000)]

/-- The rows train-side in every split: rows less every slice's held-out rows (the slices are disjoint,
`stats.test_outside_own_slice = 0`). -/
def SplitsObs.identityTrain (o : SplitsObs) : Nat := o.nRows - (o.testRows.map Prod.snd).sum

/-- **The trainable count is the prediction, and it is consistent**: the pinned file's rows, its held-out
rows and its train rows are the three constants `Scmd.View` carries, and they satisfy the identity. -/
theorem pinnedSplits_counts :
    pinnedSplits.nRows = v6aEncodeNExamples ∧
    (pinnedSplits.testRows.map Prod.snd).sum = v6aEncodeHeldOut ∧
    pinnedSplits.trainRows = nTrainable ∧
    pinnedSplits.identityTrain = pinnedSplits.trainRows := by decide

/-- The split names the run declares (`data.split`) are the file's. -/
theorem pinnedSplits_names : pinnedSplits.splits = gen1SplitNames := rfl

/-- The core list has the tier's `n_core` constants, built on the encode view's train side. -/
theorem pinnedAmbient500_counts :
    pinnedAmbient500.nConstants = nCore ∧ pinnedAmbient500.nTrainRows = nTrainable := by decide

/-! ## Guards the run side can take from the observations -/

/-- `data.split` names a split the file has, every one (`train_universe` raises on an unknown name).
src: scmd/train/v5e.py:697-717 -/
def splitNamesOk (declared : List String) (o : SplitsObs) : Bool :=
  !declared.isEmpty && declared.all (fun n => o.splits.contains n)

/-- `identity`: the run's `data.n_examples` is the file's train count. Python recounts it as
`len(train_universe(...))` over the shard's `const` array through `assignment_by_id`; this guard reads the
count the file records (`stats.train_rows`), and `TrainRowsStatClaim` says the two agree.
src: scmd/train/v5e.py:738-786 (`identity`) -/
def identityOk (declared : Nat) (o : SplitsObs) : Bool := declared == o.trainRows

/-- **Evidenced** (#7, `Scmd.Evidence.TrainRows.TrainRowsLink`; on the evidence register): `splits.json`'s
`stats.train_rows` is the number of the view's rows (`examples/const.i64`)
whose `assignment_by_id` entry is `train` in every named split — the count `identity` recomputes.
`trainSide c` is that entry's verdict for const `c`. -/
def TrainRowsStatClaim (consts : List Nat) (trainSide : Nat → Bool) (o : SplitsObs) : Prop :=
  (consts.filter trainSide).length = o.trainRows

/-- `resolve_arm`'s refusals at the file: the list names its arm, has the tier's `n_core` constants, and
was built from the view's database. src: scmd/train/v5e.py:317-364 -/
def resolveArmOk (arm : String) (nCoreTier : Nat) (viewDatabaseId : String) (o : CoreObs) : Bool :=
  o.arm == arm && o.nConstants == nCoreTier && (o.nConstants == 0 || o.databaseId == viewDatabaseId)

theorem pinned_guards :
    splitNamesOk gen1SplitNames pinnedSplits = true ∧ identityOk nTrainable pinnedSplits = true ∧
    resolveArmOk "ambient500" nCore v6aEncode.databaseId pinnedAmbient500 = true := by decide +kernel

/-! ## The model -/

/-- The pinned inputs: the encode view's split (restricted from the stand-in, missing rows admitted), its
`ambient500` core (from the release), and the fixture read back. -/
def predict : Input → Obs
  | .splits _ s _ (some _) true _ _ _ => if s = v6aEncode then .splits pinnedSplits else .other
  | .cores _ sl _ .ambient500 (some _) =>
    if sl.isEmpty ∨ sl = gen1SplitNames then .core pinnedAmbient500 else .other
  | .readBack p => (pinnedFiles.lookup p).getD .other
  | .audit _ s _ _ _ _ _ => if s = v6aEncode then .audit v6aEncode.databaseId else .other
  | _ => .other

/-- The inputs the model predicts in full. -/
def domain : Core.Domain surface := fun i =>
  actuator.admits i && match i with
    | .splits _ s _ (some _) true _ _ _ => decide (s = v6aEncode)
    | .cores _ sl _ .ambient500 (some _) => decide (sl.isEmpty ∨ sl = gen1SplitNames)
    | .readBack p => (pinnedFiles.lookup p).isSome
    | .audit _ s _ _ _ _ _ => decide (s = v6aEncode)
    | _ => false

/-- The COMMAND domain: the subcommands the model predicts (no read-back). The domain of `PostBuildLink`, the law
the transfer theorems (`splits_real`, `ambient500_real`) use. -/
def commandDomain : Core.Domain surface := fun i =>
  match i with
  | .readBack _ => false
  | _ => domain i

/-- The READ-BACK domain: `cat` of a pinned file. It corroborates `ReadBackLink`, never the command law. -/
def readBackDomain : Core.Domain surface := fun i =>
  match i with
  | .readBack _ => domain i
  | _ => false

theorem domain_split (i : Input) : domain i = (commandDomain i || readBackDomain i) := by
  cases i <;> simp [commandDomain, readBackDomain]

def model : Core.Model surface where
  MState := Unit
  predict := fun _ i => predict i
  next := fun _ _ => ()
  near := fun _ p o => decide (p = o)

theorem model_exact (i : surface.Input) : model.exactOn i := fun _ _ h => of_decide_eq_true h

/-- **The post-build step's law**: every in-domain SUBCOMMAND writes exactly the file the model predicts.
A PREMISE (`Core.Link`), never an axiom; its status is computed from the log over `commandDomain`
(`commandLog_status`), so only an observed subcommand corroborates it. -/
def PostBuildLink (E : Core.External surface) : Prop :=
  Core.Link E model commandDomain (fun _ _ => True)

/-- **The read-back law**: `cat` of a pinned file returns what the model predicts. -/
def ReadBackLink (E : Core.External surface) : Prop :=
  Core.Link E model readBackDomain (fun _ _ => True)

/-- Under the law, an in-domain step's observation is the prediction. -/
theorem observed_eq_predicted {E : Core.External surface} (hL : PostBuildLink E) {s s' : E.State}
    {i : Input} {o : Obs} (hD : commandDomain i = true) (hstep : E.step s i o s') : o = predict i := by
  have ⟨hn, _⟩ := hL s () i o s' hD trivial hstep
  exact (model_exact i _ _ hn).symm

/-- **Transfer**: under the law, the `splits.json` a pinned split run writes carries the run's trainable
count and split names — `nTrainable` and `gen1SplitNames` are read off the observation, not trusted. -/
theorem splits_real {E : Core.External surface} (hL : PostBuildLink E) {s s' : E.State}
    (sp v ref : String) (db cv pf : Option String) {o : Obs}
    (hstep : E.step s (.splits sp v6aEncode v (some ref) true db cv pf) o s') :
    ∃ x, o = .splits x ∧ x.trainRows = nTrainable ∧ x.splits = gen1SplitNames ∧
      x.identityTrain = x.trainRows := by
  have hD : commandDomain (.splits sp v6aEncode v (some ref) true db cv pf) = true := by
    simp only [commandDomain, domain, actuator, v6aEncode_valid, decide_true, Bool.and_self]
  have h := observed_eq_predicted hL hD hstep
  simp only [predict, ↓reduceIte] at h
  exact ⟨pinnedSplits, h, pinnedSplits_counts.2.2.1, rfl, pinnedSplits_counts.2.2.2⟩

/-- **Transfer**: under the law, the pinned `ambient500` recipe writes a core list of `n_core` constants. -/
theorem ambient500_real {E : Core.External surface} (hL : PostBuildLink E) {s s' : E.State}
    (v out db : String) {o : Obs} (hstep : E.step s (.cores v [] out .ambient500 (some db)) o s') :
    ∃ x, o = .core x ∧ x.nConstants = nCore ∧ resolveArmOk "ambient500" nCore v6aEncode.databaseId x = true := by
  have hD : commandDomain (.cores v [] out .ambient500 (some db)) = true := by
    simp only [commandDomain, domain, actuator, List.isEmpty_nil, true_or, decide_true, Bool.and_self]
  have h := observed_eq_predicted hL hD hstep
  simp only [predict, List.isEmpty_nil, true_or, ↓reduceIte] at h
  exact ⟨pinnedAmbient500, h, pinnedAmbient500_counts.1, pinned_guards.2.2⟩

/-! ## The observation log -/

/-- The view directory the post-build commands were run on (`--view`): the build's `--out`, which
`pinnedViewDir` symlinks to. -/
def gen1ViewOut : String := "/data/scmd/scratch/v6/view/v6a-ml-cst2k-encode"

/-- The three gen-1 post-build COMMANDS as they ran, argv as `/usr/bin/time` recorded it on node1
(`/data/scmd/scratch/v6/view/logs/{splits,cores,audit}-encode.time`, each exit status 0). -/
def gen1Splits : Input :=
  .splits "config/views/v6a-ml-cst2k-encode.toml" v6aEncode gen1ViewOut
    (some "/data/scmd/scratch/v6/view/v6a-ml-standin/splits.json") true none none
    (some "/data/scmd/scratch/v6/view/eval_populations_v6.json")

def gen1Cores : Input :=
  .cores gen1ViewOut [] "/data/scmd/scratch/v6/view/cores" .ambient500
    (some "/data/scmd-bench/releases/v6a-59a84fd0825ec6e1")

def gen1Audit : Input :=
  .audit "config/views/v6a-ml-cst2k-encode.toml" v6aEncode gen1ViewOut "/data/scmd-bench/releases/v6a-59a84fd0825ec6e1"
    20000 "/data/scmd/scratch/v6/view/cores" ""

/-- **The 2026-10-24 log**, node1. Three COMMAND observations — what each subcommand wrote at its output path:
`splits` → `<view>/splits.json` (sha256 `593fb232…`, `pinnedSplitsSha`), `cores --recipe ambient500` →
`/data/scmd/scratch/v6/view/cores/ambient500.json` (byte-identical to the committed
`config/views/cores/ambient500.json`, sha256 `d7fae144…`), `audit` → `<view>/audit.json`. Then the five READ-BACKS
of `pinnedFiles` (`cat`, parsed by `Scmd.View.PostBuild.Observable.read`; the population fixture read back is the
COMMITTED one, re-derived on this view after the pipeline, so it is a read-back and not the `splits` run's output).
Every parsed value equals the model's prediction, so the recorded values are written by reference to the prediction
they equalled; a later read that differs must be recorded literally, and it then refutes. The bytes are not
committed; `Smoke/Readbacks.lean` (`lake env lean --run Smoke/Readbacks.lean`) re-derives every entry: it reads each command's output file (at its `--view`/`--out`) and each
read-back's path (repo-relative under `ScmdReal.Pipeline.repoRoot`) through `Scmd.View.PostBuild.Observable.read`,
checks equality with the entry, checks each command's `/usr/bin/time` record (exit 0, the entry's argv), and exits 1
on any mismatch. -/
def log20261024 : List (Core.Observation surface) :=
  [⟨0, gen1Splits, .splits pinnedSplits⟩, ⟨1, gen1Cores, .core pinnedAmbient500⟩,
   ⟨2, gen1Audit, .audit v6aEncode.databaseId⟩] ++
  (pinnedFiles.zip (List.range pinnedFiles.length)).map (fun ((p, o), n) =>
    { n := n + 3, input := .readBack p, obs := o })

/-- The registered link's status (subcommands and read-backs), computed from the log: corroborated. -/
theorem log20261024_status : Core.status (Core.replay model domain () log20261024) = .corroborated := by
  decide +kernel

/-- **The command law is corroborated by commands**: replayed over `commandDomain` (the read-backs drop out), the
`splits` and `cores` runs the transfer theorems go through, and the audit, corroborate. -/
theorem commandLog_status : Core.status (Core.replay model commandDomain () log20261024) = .corroborated := by
  decide +kernel

/-- Each command observation is in `PostBuildLink`'s domain and corroborates. -/
theorem commands_corroborate :
    (Core.replay model commandDomain () log20261024).take 3 = [.corroborating, .corroborating, .corroborating] := by
  decide +kernel

/-- The read-back law is corroborated by the read-backs. -/
theorem readBack_status : Core.status (Core.replay model readBackDomain () log20261024) = .corroborated := by
  decide +kernel

end Scmd.View.PostBuild
