import Scmd.Tree
import Scmd.Tree.Sampler
/-!
# Tree.Launch — the refusals a tree TRAINING launch and a tree DRAW launch meet before the first step

The A4 lane reaches the card through the same two processes as every other arm (`ScmdReal/Gpu/Launch.lean`):
`python -m scmd.train.run --config <tree config>` and `python -m scmd.eval.cli v5e-draw --sampler tree …`. The
tree-specific guards are stated here over small records of exactly the fields they read, so they are pure and
decidable; `ScmdReal/Tree/Launch.lean` maps the GPU actuator's `Launch` / `DrawLaunch` onto them.

* **Training** (`TreeRunSpec`): `RunSpec.check_tree` (a tree tier reads a tree source and only it; the sidecar is
  named; `run.arm = "ar"` ⇔ `tree_policy = "preorder"`; no flat-objective knob, no `p_tac`/`ptr_aux_weight`, no
  `k_choices`), `RunSpec.check_gate` (a gate run may not read `source = "tree"`), `_build_evaluator` (`[eval]`
  is REFUSED on a tree run), the `TreeSource` constructor (policy, the arm/policy pairing, D25's vocabulary, the
  layout's agreement with the view assembly's, `⟨self⟩`).
* **Draw** (`TreeDrawArgs`): `check_sampler_args` — a tree flag without `--sampler tree`, a tree job without
  `--tree-sidecar`, the text controls `--gold`/`--gold-corrupt` on a tree job (its positive control is the tree
  gold control, `Scmd/Tree/GoldControl.lean`), any flat-sampler knob — `--ablation` on a tree job, and
  `check_sampler_arm` (`--sampler tree` on a causal FLAT model; `--sampler ar`/`dv` on a tree model).

No Mathlib, no `import Lean`. Sources (LeanDLLM `v6/gen1`, `47b70ba`): `scmd/train/run.py:1053-1140, 3195-3215`,
`scmd/train/tree.py:100-209`, `scmd/eval/v5e_cli.py:307-470, 515-535`, `scmd/model/scmd.py:552-676`.
-/

namespace Scmd.Tree.Launch

open Scmd.Tree

/-! ## 1. The tree tiers -/

/-- @mirror scmd.model.scmd.TIERS — the four registered tree tiers (`tree = True`). src: scmd/model/scmd.py:1106-1147 -/
def treeTiers : List String := ["micro_tree", "pilot_tree", "pilot_tree_pe", "pilot_tree_anc"]

/-- The tree run tiers in `configs/` at `47b70ba`, their model tier and arm: X-067 the pilot (`frontier`), X-068 the
TreeAr control (`ar`, `preorder`), X-069 the `extension` arm, X-070(a) the pre-order PE, X-070(b) the ancestor
bias. src: configs/pilot40m-tree{,-ar,-ext,-pe,-anc}.toml, configs/micro-tree.toml -/
structure TreeRunTier where
  label : String
  modelTier : String
  arm : String
  policy : Policy
  config : String
  deriving DecidableEq, Repr

def treeRunTiers : List TreeRunTier :=
  [ ⟨"pilot40m-tree", "pilot_tree", "scmd", .frontier, "configs/pilot40m-tree.toml"⟩,
    ⟨"pilot40m-tree-ar", "pilot_tree", "ar", .preorder, "configs/pilot40m-tree-ar.toml"⟩,
    ⟨"pilot40m-tree-ext", "pilot_tree", "scmd", .extension, "configs/pilot40m-tree-ext.toml"⟩,
    ⟨"pilot40m-tree-pe", "pilot_tree_pe", "scmd", .frontier, "configs/pilot40m-tree-pe.toml"⟩,
    ⟨"pilot40m-tree-anc", "pilot_tree_anc", "scmd", .frontier, "configs/pilot40m-tree-anc.toml"⟩ ]

/-- **The S50 draft's `a4` tier has no config.** The fixed draft (WP-O, 2026-10-24, `v6/wp-o-s50pkg @ 590cf20`) keys `a4` by
the explicit placeholder `"PLACEHOLDER:pilot40m-v6-tree"` in `arms_by_tier` ("replace the key with that file's
run.tier when it lands", doc/v6-gates-draft-2026-10-19.toml:198-199 [wp-o]), = `Scmd.Score.External.a4PlaceholderTier`;
the a0/a1/a8 keys are real tiers. Every tree config in `configs/` is a v5e-era tier (`pilot_tree` = `PILOT_V5E` + the
tree decoder, core arm `none`). The `47b70ba` draft's key was `"pilot40m-v6-a4"` (`a4DraftTier47b70ba`). -/
def a4DraftTier : String := "PLACEHOLDER:pilot40m-v6-tree"

/-- The `47b70ba` draft's a4 key (HISTORICAL). -/
def a4DraftTier47b70ba : String := "pilot40m-v6-a4"

theorem a4_has_no_config : treeRunTiers.all (·.label != a4DraftTier) = true := by decide

theorem a4_47b70ba_had_no_config : treeRunTiers.all (·.label != a4DraftTier47b70ba) = true := by decide

/-- The draft's a4 key is marked a placeholder. -/
theorem a4DraftTier_placeholder : "PLACEHOLDER:".isPrefixOf a4DraftTier = true := by decide +kernel

/-- Every tree run tier names a registered tree tier, and the TreeAr control is exactly the `ar` arm. -/
theorem treeRunTiers_wf : treeRunTiers.all (fun r => treeTiers.contains r.modelTier &&
    ((r.arm == "ar") == (r.policy == .preorder))) = true := by decide

/-! ## 2. A training launch on a tree tier -/

/-- The resolved config's fields the tree guards read, and the sidecar's vocabulary. src: scmd/train/run.py:1053-1086 -/
structure TreeRunSpec where
  modelTier : String
  source : String
  treeSidecar : String
  treePolicy : String
  arm : String
  /-- the P17 objective knobs off their default, `tree_policy` excluded (`objective_knobs()`) -/
  flatKnobs : List String := []
  pTacPos : Bool := false
  ptrAuxPos : Bool := false
  kChoices : Bool := false
  /-- `--gate` or `run.gate` -/
  gate : Bool := false
  evalEnabled : Bool := false
  deriving DecidableEq, Repr

def TreeRunSpec.isTree (s : TreeRunSpec) : Bool := treeTiers.contains s.modelTier

/-- `RunSpec.check_tree`. A flat tier refuses `source = "tree"` and any tree knob; a tree tier needs `source =
"tree"`, a sidecar, the TreeAr pairing (`arm = "ar"` ⇔ `preorder`, so K8 means one thing), no flat-objective knob,
no `p_tac`, no `ptr_aux_weight`, no `k_choices`. src: scmd/train/run.py:1053-1086 -/
def TreeRunSpec.checkTree (s : TreeRunSpec) : Bool :=
  decide (s.treePolicy ∈ policies) &&
  if !s.isTree then s.source != "tree" && s.treeSidecar == "" && s.treePolicy == "frontier"
  else
    s.source == "tree" && s.treeSidecar != "" && ((s.arm == "ar") == (s.treePolicy == "preorder")) &&
    s.flatKnobs.isEmpty && !s.pTacPos && !s.ptrAuxPos && !s.kChoices

/-- `RunSpec.check_gate`: a gate run reads `shards` — a code-tree run's sidecar has no pre-registered stanza.
src: scmd/train/run.py:1119-1140 -/
def TreeRunSpec.gateOk (s : TreeRunSpec) : Bool := !s.gate || s.source == "shards"

/-- `_build_evaluator`: `[eval].enabled` on a tree source is REFUSED, never skipped (the in-loop eval scores flat
batches). src: scmd/train/run.py:3195-3209 -/
def TreeRunSpec.evalOk (s : TreeRunSpec) : Bool := !(s.evalEnabled && s.source == "tree")

/-- What `TreeSource.from_host` checks of the sidecar it loads against the model and the view assembly: D25 (the
model's `n_cons`/`n_slots` ARE the vocabulary's, and supplied, `≥ 1`); the view assembly's `(V, V_out,
index_base, overflow_id)` equal the tree layout's; `cons_base` the model's; the view tokenizer's `⟨self⟩` the
assembly's. src: scmd/train/tree.py:100-209, scmd/model/scmd.py:640-676 -/
structure SourceCheck where
  modelNCons : Nat
  modelNSlots : Nat
  vocabNCons : Nat
  vocabNSlots : Nat
  viewLayout : TreeLayout
  treeLayout : TreeLayout
  modelConsBase : Nat
  tokSelfId : Option Nat
  asmSelfId : Nat
  deriving DecidableEq, Repr

def SourceCheck.ok (c : SourceCheck) : Bool :=
  decide (1 ≤ c.modelNCons ∧ 1 ≤ c.modelNSlots) && c.modelNCons == c.vocabNCons && c.modelNSlots == c.vocabNSlots &&
  c.viewLayout.vocabSize == c.treeLayout.vocabSize && c.viewLayout.vOut == c.treeLayout.vOut &&
  c.viewLayout.indexBase == c.treeLayout.indexBase && c.viewLayout.overflowId == c.treeLayout.overflowId &&
  c.treeLayout.consBase == c.modelConsBase && c.tokSelfId == some c.asmSelfId

/-- All of a tree training launch's tree guards. -/
def TreeRunSpec.admits (s : TreeRunSpec) (src : SourceCheck) : Bool :=
  s.checkTree && s.gateOk && s.evalOk && src.ok

/-- **A gate run cannot be a tree run**, whatever else it sets. -/
theorem tree_gate_refused (s : TreeRunSpec) (src : SourceCheck) (hg : s.gate = true) (ht : s.source = "tree") :
    s.admits src = false := by
  simp [TreeRunSpec.admits, TreeRunSpec.gateOk, hg, ht]

/-- **The in-loop held-out eval is refused on a tree run.** -/
theorem tree_eval_refused (s : TreeRunSpec) (src : SourceCheck) (he : s.evalEnabled = true)
    (ht : s.source = "tree") : s.admits src = false := by
  simp [TreeRunSpec.admits, TreeRunSpec.evalOk, he, ht]

/-- **K8 means one thing**: on a tree tier an AR arm under any policy but `preorder`, or a `preorder` diffusion arm,
is refused. -/
theorem tree_ar_pairing (s : TreeRunSpec) (src : SourceCheck) (ht : s.isTree = true)
    (h : (s.arm == "ar") ≠ (s.treePolicy == "preorder")) : s.admits src = false := by
  have : ((s.arm == "ar") == (s.treePolicy == "preorder")) = false := by
    cases ha : (s.arm == "ar") <;> cases hp : (s.treePolicy == "preorder") <;> simp_all
  simp [TreeRunSpec.admits, TreeRunSpec.checkTree, ht, this]

/-- The pilot (X-067) and its TreeAr control (X-068) as resolved: `frontier` / `preorder`, the sidecar relative to
`data_root`, the two flat knobs restored to their defaults (`eos_terminator = false`, `pad_weight = 1.0`), no gate,
no eval. src: configs/pilot40m-tree.toml:31-42, configs/pilot40m-tree-ar.toml:13-19 -/
def x067 : TreeRunSpec :=
  { modelTier := "pilot_tree", source := "tree", treeSidecar := "scratch/tree-train/sidecar", treePolicy := "frontier",
    arm := "scmd" }
def x068 : TreeRunSpec := { x067 with arm := "ar", treePolicy := "preorder" }

theorem x067_x068_checkTree : x067.checkTree = true ∧ x068.checkTree = true ∧
    ({ x067 with treePolicy := "preorder" } : TreeRunSpec).checkTree = false ∧
    ({ x068 with treePolicy := "frontier" } : TreeRunSpec).checkTree = false := by decide

/-! ## 3. A draw launch with `--sampler tree` -/

/-- `v5e-draw`'s arguments the tree guards read. `flatKnobs` are the flat-only knobs set off their defaults
(`_FLAT_KNOBS`: syntax, max_take_per_step, seq_prefix_frac/order, schedule_domain, compact, shared_memory,
early_exit, ptr_first, ptr_temperature, ptr_slots_min). src: scmd/eval/v5e_cli.py:307-322, 1376-1394 -/
structure TreeDrawArgs where
  sampler : String
  treeSidecar : String := ""
  treePolicy : String := Sampler.defaultPolicy.name
  treeMaxSteps : Nat := 0
  treeLn : Nat := 0
  flatKnobs : List String := []
  gold : Bool := false
  goldCorrupt : Nat := 0
  ablation : String := ""
  /-- the checkpoint's arm: causal (`run.arm = "ar"`) and tree (`ScmdConfig.tree`) -/
  causal : Bool := false
  tree : Bool := false
  dv : Bool := false
  deriving DecidableEq, Repr

/-- The tree flags that are set. -/
def TreeDrawArgs.treeFlags (a : TreeDrawArgs) : List String :=
  (if a.treeSidecar != "" then ["--tree-sidecar"] else []) ++
  (if a.treePolicy != Sampler.defaultPolicy.name then ["--tree-policy"] else []) ++
  (if a.treeMaxSteps != 0 then ["--tree-max-steps"] else []) ++ (if a.treeLn != 0 then ["--tree-ln"] else [])

/-- `check_sampler_args`' TREE half: a tree flag without `--sampler tree` is refused; a tree job needs
`--tree-sidecar`, refuses `--gold`/`--gold-corrupt` and every flat knob. (The flat jobs' own clauses — `ar`, `dv`,
`confidence` — are `DrawLaunch.knobsOk`'s, which conjoins this one.) src: scmd/eval/v5e_cli.py:359-409 -/
def TreeDrawArgs.samplerArgsOk (a : TreeDrawArgs) : Bool :=
  if a.sampler != "tree" then a.treeFlags.isEmpty
  else a.treeSidecar != "" && !a.gold && a.goldCorrupt == 0 && a.flatKnobs.isEmpty &&
    decide (a.treePolicy ∈ Sampler.policies)

/-- `--ablation deps_removed` is refused on a tree job. src: scmd/eval/v5e_cli.py:527-532 -/
def TreeDrawArgs.ablationOk (a : TreeDrawArgs) : Bool := a.ablation == "" || a.sampler != "tree"

/-- `check_sampler_arm`, whole: a DV model only under `--sampler dv` and that sampler only on a bidirectional
non-tree DV model; `--sampler ar` only on a causal flat model; any other sampler refused on a causal FLAT model.
On a tree model `--sampler tree` is then `TreeSampler`'s: `require_arm(causal = policy == "preorder")` (the
TreeAr control is the causal `preorder` draw), and a flat model is refused by `decode_tree` / the corpus check
(`check_checkpoint_corpus`). src: scmd/eval/v5e_cli.py:438-470, scmd/model/tree_sample.py:582,
scmd/train/tree.py:386-412 -/
def TreeDrawArgs.armOk (a : TreeDrawArgs) : Bool :=
  if a.sampler == "dv" || a.dv then a.sampler == "dv" && a.dv && !a.causal && !a.tree
  else if a.sampler == "ar" then a.causal && !a.tree
  else !(a.causal && !a.tree) &&
    (a.sampler != "tree" || (a.tree && (a.causal == (a.treePolicy == "preorder"))))

/-- All of a draw's tree guards. -/
def TreeDrawArgs.admits (a : TreeDrawArgs) : Bool := a.samplerArgsOk && a.ablationOk && a.armOk

/-- **The tree job's text controls are refused**: its positive control is the tree gold control (R11). -/
theorem tree_draw_gold_refused (a : TreeDrawArgs) (hs : a.sampler = "tree") (hg : a.gold = true) :
    a.admits = false := by
  simp [TreeDrawArgs.admits, TreeDrawArgs.samplerArgsOk, hs, hg]

/-- A tree job without a sidecar is refused. -/
theorem tree_draw_needs_sidecar (a : TreeDrawArgs) (hs : a.sampler = "tree") (hd : a.treeSidecar = "") :
    a.admits = false := by
  simp [TreeDrawArgs.admits, TreeDrawArgs.samplerArgsOk, hs, hd]

/-- A tree flag on a flat job is refused. -/
theorem flat_draw_tree_flag_refused (a : TreeDrawArgs) (hs : a.sampler ≠ "tree") (hd : a.treeSidecar ≠ "") :
    a.admits = false := by
  have h1 : (a.sampler != "tree") = true := by simp [hs]
  have h2 : a.treeFlags.isEmpty = false := by simp [TreeDrawArgs.treeFlags, hd]
  simp [TreeDrawArgs.admits, TreeDrawArgs.samplerArgsOk, h1, h2]

/-- The A4 draw the S50 draft implies: `--sampler tree` (default `frontier-random`) with the built sidecar, at the
draw temperature 0.7, on a bidirectional tree checkpoint — ADMITTED (and so is the GPU actuator's own
`DrawLaunch.admits` of the draw carrying these flags, `ScmdReal.Tree.a4DrawLaunch_admits`). -/
def a4Draw : TreeDrawArgs :=
  { sampler := "tree", treeSidecar := "/data/scmd/scratch/tree-train/sidecar", tree := true }

theorem a4Draw_admitted : a4Draw.admits = true := by decide

end Scmd.Tree.Launch
