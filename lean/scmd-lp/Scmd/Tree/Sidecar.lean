import Core.Core
import Scmd.Tree
/-!
# Tree.Sidecar — the `scmd-tree/1` sidecar build as a Core External, and the load guard every consumer meets

`python -m scmd.data.tree.build --view V --trees T --out O …` (`scmd/data/tree/build.py:755-958`) builds the A4
tree view beside a scmd-view/2 shard: one gold proof tree per view example, in pre-order, plus the constructor
alphabet and the per-slot legality table (`vocab.json`) and a `manifest.json` pinning everything it was built on.
Here it is an External in LeanPrince2's shape:

* **Surface.** Input: the argv (`BuildCmd`). Observable: the exit code and the parsed `manifest.json`
  (`BuildObs`), read by `Scmd.Tree.Observable`.
* **Model state** (`BuildState`): what the build READS — the view's pins (`view_id`, the sha256 of its
  `manifest.json`, of `examples/const.i64` and `examples/proof_holes.i32`, the tokenizer id, the example count),
  the sha256 of its `splits.json`, the population fixture's `test1000` entry (its `view_id` and `names_sha256`), the
  tree dump's file count.
* **Prediction**: refusal (exit 1, `SystemExit`) when the population was drawn on another view
  (`build.py:784-785`); otherwise exit 0 and a manifest whose PIN fields are the inputs' — `format`, `view_id`,
  the three view shas, `splits_sha256`, `population_sha`, `tokenizer_id`, `K`, `Ln_cap`, `n_examples`,
  `limit_files`, `printer_commit`, the per-node dtypes (`build.py:936-951`).
* **Tolerance**: exact on every predicted field; the FITTED fields (the vocabulary's shas, `n_cons`, `n_slots`,
  `n_nodes`, the report) are the build's own product and are not compared. They are consumed, through D25, as the
  sidecar's — never as constants (`pilotLayout`'s `n_cons` is a parameter for that reason).
* **Link** (`SidecarLink`): a premise, never an axiom.

The load guard (`TreeShard.__init__` + `check_view`, `scmd/data/tree/shard.py:44-95`) is what a training run, a
draw and the gold control all go through: `loadProblems` lists every mismatch, and the empty list is the guard
passing. A run's `corpus_id` folds the view with the sidecar manifest's sha (`treeCorpusId`), so a flat
checkpoint drawn as a tree, or a tree checkpoint drawn against a rebuilt sidecar, is refused (`checkpointOk`).

No Mathlib, no `import Lean`.
-/

namespace Scmd.Tree.Sidecar

/-- @mirror scmd.data.tree.vocab.K_DEFAULT: the constructor kinds kept (D1). src: scmd/data/tree/vocab.py:67 -/
def kDefault : Nat := 500

/-- @mirror scmd.data.tree.shard.PER_NODE (also `build.DTYPES`): each per-node array's dtype, written
`tree/<field>.<dtype>`. src: scmd/data/tree/shard.py:25-26, scmd/data/tree/build.py:47-48 -/
def perNode : List (String × String) :=
  [("after", "i32"), ("auto", "u8"), ("child", "u16"), ("cons", "i32"), ("leaf_kind", "u8"), ("leaf_val", "i32"),
   ("parent", "i32"), ("rule", "u8"), ("slot", "u16")]

/-! ## 1. The input: the build's argv -/

/-- `scmd.data.tree.build`'s argv, defaults the CLI's. src: scmd/data/tree/build.py:755-771 -/
structure BuildCmd where
  view : String
  trees : String
  out : String
  k : Nat := kDefault
  lnCap : Nat := treeLn
  jobs : Nat := 4
  populations : String := "tests/fixtures/eval_populations_v5e.json"
  limitFiles : Nat := 0
  printerCommit : String := "7121862"
  tokenizer : String := ""
  denseMaps : String := ""
  deriving DecidableEq, Repr, Inhabited

def BuildCmd.argv (c : BuildCmd) : List String :=
  ["python", "-m", "scmd.data.tree.build", "--view", c.view, "--trees", c.trees, "--out", c.out,
   "--k", toString c.k, "--ln-cap", toString c.lnCap, "--jobs", toString c.jobs, "--populations", c.populations,
   "--limit-files", toString c.limitFiles, "--printer-commit", c.printerCommit] ++
  (if c.tokenizer = "" then [] else ["--tokenizer", c.tokenizer]) ++
  (if c.denseMaps = "" then [] else ["--dense-maps", c.denseMaps])

/-! ## 2. The observable: `manifest.json` -/

/-- The fields of a sidecar `manifest.json` that any consumer reads. src: scmd/data/tree/build.py:936-951 -/
structure SidecarManifest where
  format : String
  viewId : String
  viewManifestSha256 : String
  viewConstSha256 : String
  viewProofHolesSha256 : String
  splitsSha256 : String
  populationSha : String
  tokenizerId : String
  vocabSha : String
  vocabDocSha : String
  k : Nat
  nCons : Nat
  nSlots : Nat
  lnCap : Nat
  nExamples : Nat
  nNodes : Nat
  limitFiles : Nat
  printerCommit : String
  fields : List (String × String)
  deriving DecidableEq, Repr, Inhabited

/-- What comes back from one build: the exit code and, when written, the manifest. -/
structure BuildObs where
  exit : Nat
  manifest : Option SidecarManifest
  deriving DecidableEq, Repr, Inhabited

abbrev surface : Core.Surface := { Input := BuildCmd, Obs := BuildObs }

/-- The actuator: `exec`; `admits` the argparse requirements (`--view`, `--trees`, `--out` required) and a pool
that can run (`Pool(jobs)` with `jobs ≥ 1`), a positive `Ln` cap and `K`. src: scmd/data/tree/build.py:755-771 -/
def actuator : Core.Actuator surface :=
  { id := "scmd.data.tree.build", channel := .exec,
    admits := fun c => c.view != "" && c.trees != "" && c.out != "" && decide (1 ≤ c.jobs) &&
      decide (1 ≤ c.lnCap) && decide (1 ≤ c.k) }

/-! ## 3. The model -/

/-- What the build reads. src: scmd/data/tree/build.py:772-790, 935-951 -/
structure BuildState where
  viewId : String
  viewManifestSha : String
  viewConstSha : String
  viewProofHolesSha : String
  tokenizerId : String
  nExamples : Nat
  splitsSha : String
  /-- the population fixture's `test1000`: `view_id`, `names_sha256` -/
  popViewId : String
  popSha : String
  deriving DecidableEq, Repr, Inhabited

/-- The predicted manifest's PIN fields (the fitted ones are carried as `""`/`0` and not compared). -/
def pinned (st : BuildState) (c : BuildCmd) : SidecarManifest :=
  { format := Scmd.Tree.format, viewId := st.viewId, viewManifestSha256 := st.viewManifestSha,
    viewConstSha256 := st.viewConstSha, viewProofHolesSha256 := st.viewProofHolesSha, splitsSha256 := st.splitsSha,
    populationSha := st.popSha, tokenizerId := st.tokenizerId, vocabSha := "", vocabDocSha := "", k := c.k,
    nCons := 0, nSlots := 0, lnCap := c.lnCap, nExamples := st.nExamples, nNodes := 0, limitFiles := c.limitFiles,
    printerCommit := c.printerCommit, fields := perNode }

def predict (st : BuildState) (c : BuildCmd) : BuildObs :=
  if st.popViewId != st.viewId then { exit := 1, manifest := none }
  else { exit := 0, manifest := some (pinned st c) }

/-- The pin fields agree. -/
def pinsAgree (p o : SidecarManifest) : Bool :=
  p.format == o.format && p.viewId == o.viewId && p.viewManifestSha256 == o.viewManifestSha256 &&
  p.viewConstSha256 == o.viewConstSha256 && p.viewProofHolesSha256 == o.viewProofHolesSha256 &&
  p.splitsSha256 == o.splitsSha256 && p.populationSha == o.populationSha && p.tokenizerId == o.tokenizerId &&
  p.k == o.k && p.lnCap == o.lnCap && p.nExamples == o.nExamples && p.limitFiles == o.limitFiles &&
  p.printerCommit == o.printerCommit && p.fields == o.fields

def near (_ : BuildCmd) (p o : BuildObs) : Bool :=
  p.exit == o.exit &&
  match p.manifest, o.manifest with
  | some a, some b => pinsAgree a b
  | none, _ => true
  | some _, none => false

def model : Core.Model surface := { MState := BuildState, predict := predict, next := fun st _ => st, near := near }

/-- The domain: every admitted build. -/
def domain : Core.Domain surface := actuator.admits

/-- **The sidecar link** — a premise: the build writes the manifest the model predicts, pin for pin. -/
def SidecarLink (E : Core.External surface) (R : E.State → BuildState → Prop) : Prop := Core.Link E model domain R

/-- A build whose population was drawn on another view is refused before anything is written. -/
theorem refused_on_foreign_population (st : BuildState) (c : BuildCmd) (h : st.popViewId ≠ st.viewId) :
    (model.predict st c).manifest = none := by
  have : (st.popViewId != st.viewId) = true := by simp [h]
  simp [model, predict, this]

/-! ## 4. The load guard — `TreeShard` -/

/-- The view a sidecar is loaded against: its pins as the CONSUMER re-derives them (`check_view`). -/
structure ViewPins where
  viewId : String
  manifestSha : String
  constSha : String
  proofHolesSha : String
  tokenizerId : String
  splitsSha : String
  /-- the view's `const.i64` equals the sidecar's copy element for element -/
  constEqual : Bool
  deriving DecidableEq, Repr, Inhabited

/-- What the reader re-derives of the sidecar itself: `vocab.json`'s sha and grammar sha, every file's sha against
the manifest (`verify=True`), the offsets covering the node arrays. -/
structure Rederived where
  vocabSha : String
  vocabDocSha : String
  filesOk : Bool
  offsetsOk : Bool
  deriving DecidableEq, Repr, Inhabited

/-- Why a load is refused. src: scmd/data/tree/shard.py:44-95 -/
inductive LoadProblem
  | format | files | vocabSha | vocabDoc | offsets | population | view (key : String) | constIds
  deriving DecidableEq, Repr

/-- `TreeShard(path, view=…, population_sha=…, verify=…)`: every mismatch, in the reader's order. The empty list is
the guard passing. src: scmd/data/tree/shard.py:44-95 -/
def loadProblems (m : SidecarManifest) (r : Rederived) (verify : Bool) (popSha : Option String)
    (view : Option ViewPins) : List LoadProblem :=
  (if m.format != Scmd.Tree.format then [.format] else []) ++
  (if verify && !r.filesOk then [.files] else []) ++
  (if r.vocabSha != m.vocabSha then [.vocabSha] else []) ++
  (if r.vocabDocSha != m.vocabDocSha then [.vocabDoc] else []) ++
  (if !r.offsetsOk then [.offsets] else []) ++
  (match popSha with | some s => if s != m.populationSha then [.population] else [] | none => []) ++
  (match view with
   | none => []
   | some v =>
     ([("view_id", m.viewId, v.viewId), ("view manifest.json", m.viewManifestSha256, v.manifestSha),
       ("examples/const.i64", m.viewConstSha256, v.constSha),
       ("examples/proof_holes.i32", m.viewProofHolesSha256, v.proofHolesSha),
       ("tokenizer_id", m.tokenizerId, v.tokenizerId), ("splits.json", m.splitsSha256, v.splitsSha)].filterMap
        (fun (k, a, b) => if a != b then some (LoadProblem.view k) else none)) ++
     (if v.constEqual then [] else [.constIds]))

/-- A sidecar loaded against the very view it pinned, with its own population, passes the view clauses. -/
theorem loadProblems_own_view (m : SidecarManifest) (r : Rederived) (v : ViewPins)
    (hv : v = { viewId := m.viewId, manifestSha := m.viewManifestSha256, constSha := m.viewConstSha256,
                proofHolesSha := m.viewProofHolesSha256, tokenizerId := m.tokenizerId, splitsSha := m.splitsSha256,
                constEqual := true })
    (hf : m.format = Scmd.Tree.format) (hr : r = ⟨m.vocabSha, m.vocabDocSha, true, true⟩) :
    loadProblems m r true (some m.populationSha) (some v) = [] := by
  subst hv hr; simp [loadProblems, hf]

/-! ## 5. The run's corpus id and the checkpoint check -/

/-- `tree_corpus_id(view_id, sidecar) = sha256_obj({view_id, tree_sidecar_manifest_sha256})`; the hash is the
External's (`sha256` of canonical JSON), a parameter. src: scmd/train/tree.py:368-383 -/
def treeCorpusId (H : String → String → String) (viewId sidecarManifestSha : String) : String :=
  H viewId sidecarManifestSha

/-- `check_checkpoint_corpus`: an unrecorded `corpus_id` passes; a flat draw wants the `view_id`; a tree draw wants
`tree_corpus_id(view_id, its sidecar)`. src: scmd/train/tree.py:386-412 -/
def checkpointOk (H : String → String → String) (corpusId : Option String) (viewId : String)
    (sidecarSha : Option String) : Bool :=
  match corpusId with
  | none => true
  | some c => c == match sidecarSha with
    | some s => treeCorpusId H viewId s
    | none => viewId

/-- **A flat checkpoint drawn as a tree is refused** — provided the corpus-id hash never returns its own `view_id`
argument (no fixed point; sha256 has none we know of, an assumption on the External's hash, stated). -/
theorem flat_checkpoint_refused_as_tree (H : String → String → String) (viewId s : String)
    (hH : H viewId s ≠ viewId) : checkpointOk H (some viewId) viewId (some s) = false := by
  simp [checkpointOk, treeCorpusId, Ne.symm hH]

/-- A tree checkpoint drawn against a rebuilt sidecar is refused — provided the hash separates the two manifests. -/
theorem rebuilt_sidecar_refused (H : String → String → String) (viewId s s' : String)
    (hH : H viewId s ≠ H viewId s') : checkpointOk H (some (treeCorpusId H viewId s)) viewId (some s') = false := by
  simp [checkpointOk, treeCorpusId, hH]

end Scmd.Tree.Sidecar
