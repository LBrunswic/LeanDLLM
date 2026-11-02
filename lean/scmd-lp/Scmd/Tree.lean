import Core.Core
import Scmd.Geometry
/-!
# Tree — A4's code-tree contract: one gold proof as a tree, the order its nodes may be revealed in, the canvas
the tree decoder reads, the frontier policies and their weights, and D10's legality mask

A4 (the code-tree arm, `doc/v6-gates-draft-2026-10-19.toml` `arms = ["a0", "a1", "a4", "a8"]`) trains and draws
over a NODE CANVAS instead of a flat token canvas. This module is the Python contract every tree component is
written against (`scmd/data/tree/types.py`, the INTERFACE module) and the pure part of the canvas
(`scmd/data/tree/canvas.py`): what the sidecar stores, which nodes are available, how a state is revealed, the
three training policies `π(v | S)` and their weights `n · π(v | S)`, the per-position features, the gold output
index, and the legality mask. Everything is computable and stated over `Nat`/`Int`/core `Rat`, so the model's
predictions on a concrete tree are evaluated by `decide`.

The real-valued half (the tree decoder over ℝ, the objective's weighted cross-entropy, the frontier-weight
identity over ℝ) is `ScmdReal/Tree.lean`. The sidecar build's External is `Scmd/Tree/Sidecar.lean`, the sampler's
discrete half `Scmd/Tree/Sampler.lean`, the launch guards `Scmd/Tree/Launch.lean`, the R11 gold control
`Scmd/Tree/GoldControl.lean`, and the trusted JSON parsers `Scmd/Tree/Observable.lean`.

THE ORDER (`types.py:28-35`, `canvas.py:18-48`): `parent[v] ≺ v`; `after[v] = u ≥ 0` means the WHOLE subtree of
`u` precedes `v`; an `auto` node is revealed with its parent and is never a decision. **Auto wins** over `after`
(`canvas.py:21-29`): `effAfter`.

Arrays are lists indexed by pre-order node number, exactly as `TreeExample` stores them; a missing entry reads as
the Python's sentinel (`-1` for `parent`/`after`, `false`, `0`) through `getD`. Functions that walk the tree take
an explicit fuel of `n + 1` (a walk in a well-formed tree is at most `n` long), so every function is total.

No Mathlib and no `import Lean`. Sources (LeanDLLM `v6/gen1`, `47b70ba`): `scmd/data/tree/types.py`,
`scmd/data/tree/canvas.py`, `scmd/model/scmd.py:183-210, 1095-1115`.
-/

namespace Scmd.Tree

/-! ## 1. Constants -/

/-- @mirror scmd.data.tree.types.FORMAT. src: scmd/data/tree/types.py:71 -/
def format : String := "scmd-tree/1"

/-- @mirror scmd.data.tree.types.LEAF_NONE / LEAF_TOKEN / LEAF_CONST. src: scmd/data/tree/types.py:74-76 -/
def leafNone : Nat := 0
def leafToken : Nat := 1
def leafConst : Nat := 2

/-- @mirror scmd.data.tree.types.MAX_DEPTH / MAX_CHILD / PATH_LEN (also scmd.model.scmd.TREE_MAX_DEPTH …, pinned
equal by `tests/unit/test_model_tree.py`). src: scmd/data/tree/types.py:79-81, scmd/model/scmd.py:187-189 -/
def maxDepth : Nat := 64
def maxChild : Nat := 80
def pathLen : Nat := 16

/-- @mirror scmd.model.scmd.TREE_PATH_CODES: child index 0…6 each its own code, 7+ one overflow code; a path
entry 0 is "no ancestor at this level". src: scmd/model/scmd.py:190-197 -/
def pathCodes : Nat := 8

/-- @mirror scmd.model.scmd.TREE_N_REL: `anc_bias`'s relation buckets. src: scmd/model/scmd.py:200-205 -/
def nRel : Nat := 22

/-- @mirror scmd.model.scmd.TREE_LN (D8: 0 rows over, p99 387); also `scmd.data.tree.build.LN_CAP`.
src: scmd/model/scmd.py:1104, scmd/data/tree/build.py:44 -/
def treeLn : Nat := 1024

/-- @mirror scmd.data.tree.canvas.IGNORE_ID: `F.cross_entropy`'s `ignore_index`. src: scmd/data/tree/canvas.py:78 -/
def ignoreId : Int := -100

/-- The training policies (`types.POLICIES`, `frontier` the default). src: scmd/data/tree/types.py:84 -/
inductive Policy
  | frontier | extension | preorder
  deriving DecidableEq, Repr, Inhabited

/-- @mirror scmd.data.tree.types.POLICIES. -/
def policies : List String := ["frontier", "extension", "preorder"]

def Policy.name : Policy → String
  | .frontier => "frontier" | .extension => "extension" | .preorder => "preorder"

/-- `POLICIES.index(policy)` — what `draw_arrays` ships as `tree_policy`. src: scmd/data/tree/canvas.py:565 -/
def Policy.index : Policy → Nat
  | .frontier => 0 | .extension => 1 | .preorder => 2

def Policy.ofName? (s : String) : Option Policy :=
  if s = "frontier" then some .frontier else if s = "extension" then some .extension
  else if s = "preorder" then some .preorder else none

theorem Policy.name_index (p : Policy) : policies[p.index]? = some p.name := by cases p <;> rfl

/-- @mirror scmd.data.tree.types.TREE_BATCH_KEYS. src: scmd/data/tree/types.py:254-255 -/
def treeBatchKeys : List String :=
  ["canvas", "canvas_mask", "depth", "child", "parent_cons", "slot", "path", "parent_pos", "target_id", "weight"]

/-- @mirror scmd.model.scmd.TREE_INPUT_KEYS: what `decode_tree` reads (`TREE_BATCH_KEYS` minus the objective's
`target_id`/`weight`). src: scmd/model/scmd.py:207-209 -/
def treeInputKeys : List String :=
  ["canvas", "canvas_mask", "depth", "child", "parent_cons", "slot", "path", "parent_pos"]

theorem treeInputKeys_sub : treeInputKeys = treeBatchKeys.filter (fun k => k != "target_id" && k != "weight") := by
  decide

/-! ## 2. One gold proof tree — `TreeExample` -/

/-- One gold proof tree in pre-order (`types.TreeExample`). All lists have length `n_nodes`.
`cons[v] ≥ 0` is a constructor id, `-1` a leaf; `leafVal` a cst2k id (TOKEN) or a HOLE ORDINAL into the view
example's `proof_holes` (CONST); `parent`/`after` `-1` for none. src: scmd/data/tree/types.py:91-104 -/
structure TreeExample where
  i : Nat
  constId : Int
  cons : List Int
  leafKind : List Nat
  leafVal : List Int
  parent : List Int
  child : List Nat
  slot : List Nat
  after : List Int
  auto : List Bool
  deriving DecidableEq, Repr, Inhabited

def TreeExample.nNodes (e : TreeExample) : Nat := e.cons.length

/-- The decisions: every node that is not `auto`. src: scmd/data/tree/types.py:110-112 -/
def TreeExample.nDecisions (e : TreeExample) : Nat := (e.auto.filter (fun a => !a)).length

/-- `TreeExample.validate`, as a `Bool`: every list has `n` entries, `n > 0`, node 0 is the root and not auto;
every other node's parent is an earlier CONSTRUCTOR node and its `after` (when set) an earlier sibling; `cons < 0`
exactly at the leaves; no leaf is auto. src: scmd/data/tree/types.py:114-141 -/
def TreeExample.valid (e : TreeExample) : Bool :=
  let n := e.nNodes
  [e.leafKind.length, e.leafVal.length, e.parent.length, e.child.length, e.slot.length, e.after.length,
    e.auto.length].all (· == n) &&
  decide (0 < n) && e.parent.getD 0 0 == -1 && !e.auto.getD 0 false &&
  (List.range n).all (fun v => v == 0 ||
    (let p := e.parent.getD v (-1)
     let u := e.after.getD v (-1)
     decide (0 ≤ p ∧ p < v) && decide (0 ≤ e.cons.getD p.toNat (-1)) &&
     (u == -1 || (decide (0 ≤ u ∧ u < v) && e.parent.getD u.toNat (-1) == p)))) &&
  (List.range n).all (fun v =>
    (decide (e.cons.getD v (-1) < 0) == (e.leafKind.getD v 0 != leafNone)) &&
    !(e.auto.getD v false && decide (e.cons.getD v (-1) < 0)))

/-! ## 3. The id layout — `TreeLayout` -/

/-- The v5e `IdLayout` plus the constructor block. INPUT ids: constructors at `[consBase, consBase + nCons)`, after
`⟨c⟩`; OUTPUT indices `[V_out + K, V_out + K + nCons)`, `K` the batch's pointer width.
src: scmd/data/tree/types.py:212-251 -/
structure TreeLayout where
  vocabSize : Nat
  nCore : Nat
  kMax : Nat
  H : Nat
  nCons : Nat
  deriving DecidableEq, Repr, Inhabited

def TreeLayout.vOut (l : TreeLayout) : Nat := l.vocabSize + l.nCore
def TreeLayout.indexBase (l : TreeLayout) : Nat := l.vOut + l.kMax
def TreeLayout.overflowId (l : TreeLayout) : Nat := l.indexBase + l.H
def TreeLayout.consBase (l : TreeLayout) : Nat := l.overflowId + 1
def TreeLayout.nInputIds (l : TreeLayout) : Nat := l.consBase + l.nCons
/-- `cons_output(c, k) = V_out + k + c`. src: scmd/data/tree/types.py:250-251 -/
def TreeLayout.consOutput (l : TreeLayout) (c k : Nat) : Nat := l.vOut + k + c
/-- The output width at a tree position, `V_out + K + n_cons` (`heads.tree_output`). -/
def TreeLayout.outWidth (l : TreeLayout) (k : Nat) : Nat := l.vOut + k + l.nCons

/-- A constructor's input id is above every pointer, index and overflow id (the canvas is read by range). -/
theorem TreeLayout.consBase_gt (l : TreeLayout) : l.vOut + l.kMax < l.consBase := by
  unfold TreeLayout.consBase TreeLayout.overflowId TreeLayout.indexBase; omega

/-- A constructor's output index is past the vocabulary and the `K` pointers: the three blocks are disjoint. -/
theorem TreeLayout.consOutput_ge (l : TreeLayout) (c k : Nat) : l.vOut + k ≤ l.consOutput c k := by
  unfold TreeLayout.consOutput; omega

theorem TreeLayout.consOutput_lt (l : TreeLayout) (c k : Nat) (h : c < l.nCons) :
    l.consOutput c k < l.outWidth k := by
  unfold TreeLayout.consOutput TreeLayout.outWidth; omega

/-- The pilot tree tier's layout at the built sidecar (`PILOT_TREE` = `PILOT_V5E` + tree: vocab 2,560, no core
rows — the `none` arm — `k_max` 128, `H` 1,024; `n_cons` 587 the built sidecar's, D25: SUPPLIED, never a constant
of the tier). src: scmd/model/scmd.py:1095-1108, scmd/train/v5e.py:84-87 -/
def pilotLayout (nCons : Nat) : TreeLayout := { vocabSize := 2560, nCore := 0, kMax := 128, H := 1024, nCons }

theorem pilotLayout_ids : (pilotLayout 587).vOut = 2560 ∧ (pilotLayout 587).consBase = 3713 ∧
    (pilotLayout 587).nInputIds = 4300 := by decide

/-! ## 4. A state being revealed — `PartialTree` -/

/-- A tree being revealed: `TreeExample`'s arrays plus a reveal flag; `gold` is `meta["gold"]` (a tree built by
`from_example`, whose every node exists). A leaf's `leafVal` is its MODEL id (token, core, `⟨self⟩`, pointer
`V_out + j`), never a hole ordinal. src: scmd/data/tree/canvas.py:81-112 -/
structure PartialTree where
  cons : List Int
  leafKind : List Nat
  leafVal : List Int
  parent : List Int
  child : List Nat
  slot : List Nat
  after : List Int
  auto : List Bool
  revealed : List Bool
  gold : Bool
  deriving DecidableEq, Repr, Inhabited

/-- Insert `x` (which came EARLIER than every element of the sorted list) before the first element it is not
strictly above — so equal keys keep their input order. -/
def insStable {α : Type} (le : α → α → Bool) (x : α) : List α → List α
  | [] => [x]
  | y :: ys => if !le x y then y :: insStable le x ys else x :: y :: ys

/-- A stable insertion sort (structural, so the kernel evaluates it; `List.mergeSort` is well-founded). -/
def insSort {α : Type} (le : α → α → Bool) : List α → List α
  | [] => []
  | x :: xs => insStable le x (insSort le xs)

namespace PartialTree

variable (t : PartialTree)

def n : Nat := t.cons.length
def rev (v : Nat) : Bool := t.revealed.getD v false
def isAuto (v : Nat) : Bool := t.auto.getD v false

/-- The parent, or `none` at the root. -/
def parentOf (v : Nat) : Option Nat :=
  let p := t.parent.getD v (-1)
  if p < 0 then none else some p.toNat

/-- `after[v]`, or `none` for an auto node (AUTO WINS). src: scmd/data/tree/canvas.py:121-123 -/
def effAfter (v : Nat) : Option Nat :=
  if t.isAuto v then none else
    let u := t.after.getD v (-1)
    if u < 0 then none else some u.toNat

/-- The children of `p` in `child` order (a stable sort of the creation order, Python's `list.sort`).
src: scmd/data/tree/canvas.py:126-142 -/
def kids (p : Nat) : List Nat :=
  insSort (fun a b => decide (t.child.getD a 0 ≤ t.child.getD b 0))
    ((List.range t.n).filter (fun v => decide (0 < v) && t.parentOf v == some p))

/-- The parent is revealed, or `v` is the root. src: scmd/data/tree/canvas.py:145-147 -/
def parentOpen (v : Nat) : Bool :=
  match t.parentOf v with
  | none => true
  | some p => t.rev p

/-- `(rem, unit)` in one reverse pass: `rem[x]` the unrevealed decisions in `subtree(x)`, `unit[x]` that plus the
units chained after `x`. src: scmd/data/tree/canvas.py:150-166 -/
def sizes : Array Nat × Array Nat :=
  (List.range t.n).reverse.foldl (fun (acc : Array Nat × Array Nat) v =>
    let rem := if !t.rev v && !t.isAuto v then acc.1.modify v (· + 1) else acc.1
    let unit := acc.2.modify v (· + rem.getD v 0)
    let rem := match t.parentOf v with
      | some p => rem.modify p (· + rem.getD v 0)
      | none => rem
    let unit := match t.effAfter v with
      | some u => unit.modify u (· + unit.getD v 0)
      | none => unit
    (rem, unit)) (Array.replicate t.n 0, Array.replicate t.n 0)

def rem (x : Nat) : Nat := t.sizes.1.getD x 0
def unitSize (x : Nat) : Nat := t.sizes.2.getD x 0

/-- `u` is `x` or an ancestor of `x` (a walk up `parent`, fuel bounded). -/
def ancOrSelf : Nat → Nat → Nat → Bool
  | 0, _, _ => false
  | f + 1, u, x => x == u || match t.parentOf x with
    | some p => ancOrSelf f u p
    | none => false

/-- Every node of `subtree(u)` is revealed. src: scmd/data/tree/canvas.py:202-209 -/
def subtreeDone (u : Nat) : Bool :=
  (List.range t.n).all (fun x => !t.ancOrSelf (t.n + 1) u x || t.rev x)

/-- **A(S)**: unrevealed nodes whose parent is revealed and whose `after` predecessor's whole subtree is revealed
(on a gold tree `rem[u] = 0` is that; a grown tree walks it). Sorted ascending. src: scmd/data/tree/canvas.py:212-230 -/
def available : List Nat :=
  (List.range t.n).filter fun v =>
    !t.rev v && t.parentOpen v &&
    match t.effAfter v with
    | none => true
    | some u => !(decide (0 < t.rem u) || (!t.gold && !t.subtreeDone u))

/-- The canvas holes: unrevealed nodes whose parent is revealed (a superset of `available`).
src: scmd/data/tree/canvas.py:233-235 -/
def openHoles : List Nat := (List.range t.n).filter fun v => !t.rev v && t.parentOpen v

theorem available_sub_openHoles {v : Nat} (h : v ∈ t.available) : v ∈ t.openHoles := by
  simp only [available, openHoles, List.mem_filter, Bool.and_eq_true] at h ⊢
  exact ⟨h.1, h.2.1⟩

/-- `x` is reached from `v` through auto nodes only (`x` auto, its parent `v` or itself reached). -/
def autoChain : Nat → Nat → Nat → Bool
  | 0, _, _ => false
  | f + 1, v, x => x == v || (t.isAuto x && match t.parentOf x with
    | some p => autoChain f v p
    | none => false)

/-- The auto closure of `v`: every determined constructor revealed with it. src: scmd/data/tree/canvas.py:238-245 -/
def autoClosure (v : Nat) : List Nat := (List.range t.n).filter fun x => x != v && t.autoChain (t.n + 1) v x

/-- Reveal `v` and its auto closure; `none` (the Python's `TreeContractError`) when `v` is not available — a state
that is not an order ideal would make every weight on it meaningless. src: scmd/data/tree/canvas.py:248-257 -/
def reveal (v : Nat) : Option PartialTree :=
  if v ∈ t.available then
    let S := v :: t.autoClosure v
    some { t with revealed := t.revealed.mapIdx (fun i b => b || S.contains i) }
  else none

/-- Every existing node in pre-order (children by `child`). src: scmd/data/tree/canvas.py:169-179 -/
def preorderAux : Nat → Nat → List Nat
  | 0, _ => []
  | f + 1, v => v :: (t.kids v).flatMap (preorderAux f)

def preorder : List Nat := t.preorderAux (t.n + 1) 0

/-- The canvas: revealed nodes and open holes, in pre-order; a node whose parent is unrevealed is NOT on it (its
existence would leak the answer). src: scmd/data/tree/canvas.py:441-452 -/
def canvasAux : Nat → Nat → List Nat
  | 0, _ => []
  | f + 1, v => v :: (if t.rev v then (t.kids v).flatMap (canvasAux f) else [])

def canvasNodes : List Nat := t.canvasAux (t.n + 1) 0

end PartialTree

/-- The gold tree with every node unrevealed; `leafIds v` is node `v`'s model id, read at leaves only.
src: scmd/data/tree/canvas.py:182-199 -/
def fromExample (e : TreeExample) (leafIds : List Int) : PartialTree :=
  { cons := e.cons, leafKind := e.leafKind,
    leafVal := (List.range e.nNodes).map (fun v => if e.cons.getD v (-1) < 0 then leafIds.getD v 0 else 0),
    parent := e.parent, child := e.child, slot := e.slot, after := e.after, auto := e.auto,
    revealed := List.replicate e.nNodes false, gold := true }

/-- The fully revealed gold tree — TreeAr's canvas. src: scmd/data/tree/canvas.py:433-438 -/
def revealAll (e : TreeExample) (leafIds : List Int) : PartialTree :=
  { fromExample e leafIds with revealed := List.replicate e.nNodes true }

/-- Reveal a sequence of picks in order, each required available (`sample_state`'s loop with the picks given:
which node is picked is the policy's draw from `state_rng(seed, epoch, i)`, the External's own randomness).
src: scmd/data/tree/canvas.py:413-430 -/
def revealSeq : PartialTree → List Nat → Option PartialTree
  | t, [] => some t
  | t, v :: vs => (t.reveal v).bind (revealSeq · vs)

/-! ## 5. The three policies and their weights — `π(v | S)` over exact `Rat` -/

namespace PartialTree

variable (t : PartialTree)

/-- `extension`'s first-element law: `π(v | S) = Π_{a ∈ v and its ancestors, a ≠ root} unit[a] / rem[parent a]`.
src: scmd/data/tree/canvas.py:260-275 -/
def extProbAux : Nat → Nat → Rat
  | 0, _ => 1
  | f + 1, a => match t.parentOf a with
    | none => 1
    | some p => ((t.unitSize a : Rat) / (t.rem p : Rat)) * extProbAux f p

/-- `π(· | S)` over `A(S)`: `frontier` `1/|A|`; `preorder` mass 1 on the leftmost available node in pre-order;
`extension` the product above. `none` is the Python's refusal: `extension` on a grown (non-gold) tree, whose
remaining sizes do not exist. src: scmd/data/tree/canvas.py:278-291 -/
def probs (p : Policy) : Option (List (Nat × Rat)) :=
  let avail := t.available
  match p with
  | .frontier => some (avail.map (fun v => (v, (1 : Rat) / (avail.length : Rat))))
  | .preorder =>
    let first := (t.preorder.filter (avail.contains ·)).head?
    some (avail.map (fun v => (v, if some v = first then 1 else 0)))
  | .extension => if t.gold then some (avail.map (fun v => (v, t.extProbAux (t.n + 1) v))) else none

/-- `weights(t, n, policy) = {v: n · π(v | S)}`. src: scmd/data/tree/canvas.py:303-306 -/
def weights (nDec : Nat) (p : Policy) : Option (List (Nat × Rat)) :=
  (t.probs p).map (·.map (fun (v, q) => (v, (nDec : Rat) * q)))

end PartialTree

/-! ## 6. Per-position features — `features`, `gold_output`, `score` -/

/-- The depth of `v` (root 0), by walking up with fuel. -/
def PartialTree.depthAux (t : PartialTree) : Nat → Nat → Nat
  | 0, _ => 0
  | f + 1, v => match t.parentOf v with
    | none => 0
    | some p => t.depthAux f p + 1

def PartialTree.depth (t : PartialTree) (v : Nat) : Nat := t.depthAux (t.n + 1) v

/-- The path code: `path[j]` is the branch taken at the `(j+1)`-th ancestor going up — `min(child, 79) + 1` —
nearest first, `PATH_LEN` entries, `0` beyond the root (`shiv2019treepe`). src: scmd/data/tree/canvas.py:507-511 -/
def PartialTree.pathAux (t : PartialTree) : Nat → Nat → List Nat
  | 0, _ => []
  | j + 1, a => match t.parentOf a with
    | none => List.replicate (j + 1) 0
    | some p => (min (t.child.getD a 0) (maxChild - 1) + 1) :: t.pathAux j p

def PartialTree.path (t : PartialTree) (v : Nat) : List Nat := t.pathAux pathLen v

theorem PartialTree.pathAux_length (t : PartialTree) : ∀ j a, (t.pathAux j a).length = j := by
  intro j
  induction j with
  | zero => intro a; rfl
  | succ j ih =>
    intro a
    unfold pathAux
    cases t.parentOf a <;> simp [ih]

theorem PartialTree.path_length (t : PartialTree) (v : Nat) : (t.path v).length = pathLen := t.pathAux_length _ _

/-- One canvas position's features (`features`, one entry of each `TREE_BATCH_KEYS` array). -/
structure Feat where
  canvas : Int
  depth : Nat
  child : Nat
  parentCons : Int
  slot : Nat
  path : List Nat
  parentPos : Int
  node : Nat
  deriving DecidableEq, Repr, Inhabited

/-- The input id at node `v`: `mask_id` at a hole, `cons_base + c` at a revealed constructor, the leaf's model id
otherwise. src: scmd/data/tree/canvas.py:494-499 -/
def canvasId (t : PartialTree) (lay : TreeLayout) (maskId : Nat) (v : Nat) : Int :=
  if !t.rev v then maskId
  else if 0 ≤ t.cons.getD v (-1) then (lay.consBase : Int) + t.cons.getD v (-1)
  else t.leafVal.getD v 0

/-- `features`: the `TREE_BATCH_KEYS` arrays of ONE example at its real positions (the pad tail is `pad_id`,
mask false, zeros, `parent_pos = -1`). `none` when the canvas is longer than `ln` — a cut tree is a different
tree (D8). A hole carries `mask_id` and its STRUCTURE only. src: scmd/data/tree/canvas.py:455-515 -/
def features (t : PartialTree) (lay : TreeLayout) (ln maskId : Nat) : Option (List Feat) :=
  let nodes := t.canvasNodes
  if ln < nodes.length then none else
  some (nodes.map fun v =>
    let par := t.parentOf v
    { canvas := canvasId t lay maskId v,
      depth := min (t.depth v) (maxDepth - 1),
      child := match par with | some _ => min (t.child.getD v 0) (maxChild - 1) | none => 0,
      parentCons := match par with | some p => t.cons.getD p (-1) + 1 | none => 0,
      slot := t.slot.getD v 0,
      path := t.path v,
      parentPos := match par with
        | some p => match nodes.idxOf? p with | some q => q | none => -1
        | none => -1,
      node := v })

/-- **No gold reaches a hole**: every unrevealed position of the canvas carries `mask_id`, whatever the node's
gold content. -/
theorem features_hole_mask {t : PartialTree} {lay : TreeLayout} {ln maskId : Nat} {fs : List Feat}
    (h : features t lay ln maskId = some fs) (f : Feat) (hf : f ∈ fs) (hv : t.rev f.node = false) :
    f.canvas = maskId := by
  unfold features at h
  simp only at h
  by_cases hl : ln < t.canvasNodes.length
  · simp [hl] at h
  · simp only [hl, ite_false, Option.some.injEq] at h
    subst h
    simp only [List.mem_map] at hf
    obtain ⟨v, _, rfl⟩ := hf
    simp [canvasId, hv]

/-- Node `v`'s gold OUTPUT index: a leaf's model id, a constructor's `V_out + K + c`; `none` (the Python's
`TreeContractError`) for a leaf id outside `[0, V_out + K)`. src: scmd/data/tree/canvas.py:518-527 -/
def goldOutput (t : PartialTree) (lay : TreeLayout) (k v : Nat) : Option Nat :=
  let c := t.cons.getD v (-1)
  if 0 ≤ c then some (lay.consOutput c.toNat k)
  else
    let g := t.leafVal.getD v 0
    if 0 ≤ g ∧ g < (lay.vOut + k : Nat) then some g.toNat else none

/-- `score`: `(target_id, weight)` per canvas position for an MDLM state — every AVAILABLE hole with `π > 0` gets
its gold and `n · π`; every other position `IGNORE_ID` and `0`. src: scmd/data/tree/canvas.py:530-544 -/
def score (t : PartialTree) (lay : TreeLayout) (k nDec : Nat) (p : Policy) (fs : List Feat) :
    Option (List (Int × Rat)) := do
  let ws ← t.weights nDec p
  fs.mapM fun f =>
    match ws.lookup f.node with
    | some w => if 0 < w then (goldOutput t lay k f.node).map (fun g => ((g : Int), w)) else some (ignoreId, 0)
    | none => some (ignoreId, 0)

/-- `draw_arrays`: the state reached by revealing `picks` (the policy's draw, `m` of them), its features and its
score, with `tree_t = (n − m)/n`. src: scmd/data/tree/canvas.py:547-566 -/
structure Arrays where
  feats : List Feat
  target : List (Int × Rat)
  treeN : Nat
  treeM : Nat
  treeT : Rat
  policy : Nat
  deriving DecidableEq, Repr

def drawArrays (e : TreeExample) (leafIds : List Int) (lay : TreeLayout) (p : Policy) (picks : List Nat)
    (k ln maskId : Nat) : Option Arrays := do
  let t ← revealSeq (fromExample e leafIds) picks
  let fs ← features t lay ln maskId
  let tg ← score t lay k e.nDecisions p fs
  let n := e.nDecisions
  pure { feats := fs, target := tg, treeN := n, treeM := picks.length,
         treeT := ((n : Rat) - picks.length) / n, policy := p.index }

/-- `ar_arrays`: the FULLY revealed canvas in pre-order, every decision scored once at weight 1 (auto nodes on the
canvas, unscored), `tree_t = 1`, policy `preorder`. src: scmd/data/tree/canvas.py:568-586 -/
def arArrays (e : TreeExample) (leafIds : List Int) (lay : TreeLayout) (k ln maskId : Nat) : Option Arrays := do
  let t := revealAll e leafIds
  let fs ← features t lay ln maskId
  let tg ← fs.mapM fun f =>
    if t.isAuto f.node then some (ignoreId, (0 : Rat)) else (goldOutput t lay k f.node).map (fun g => ((g : Int), 1))
  pure { feats := fs, target := tg, treeN := e.nDecisions, treeM := 0, treeT := 1, policy := Policy.preorder.index }

/-! ## 7. D10 legality — `legal_tables` and `legal_mask` -/

/-- The device tables `legal_mask` reads: per slot the allowed constructor ids and leaf kinds, and which of
`[0, V_out)` are TOKEN-class and CONST-class; with `leaf_cats` (D27, render-safe) the per-slot category, the ids
each category's TOKEN leaf may take, and whether it writes a constant. src: scmd/data/tree/canvas.py:589-625 -/
structure LegalTables where
  allowedCons : List (List Nat)
  allowedLeaf : List (List Nat)
  tokenClass : List Bool
  constClass : List Bool
  /-- `(leaf_cat per slot, cat_token per category, cat_const per category)`; `none` = D10's wide tables -/
  leafCats : Option (List Nat × List (List Bool) × List Bool) := none
  deriving DecidableEq, Repr, Inhabited

/-- `legal_mask` at one slot: `(V_out + K + n_cons)` booleans, `[vocab | pointers | constructors]`. A vocab row is
legal for a TOKEN leaf where it is TOKEN-class (and in the category's token set, render-safe), for a CONST leaf
where it is CONST-class; every pointer is CONST-class; a constructor is `allowed_cons[slot]`.
src: scmd/data/tree/canvas.py:628-655 -/
def legalMask (T : LegalTables) (lay : TreeLayout) (k slot : Nat) : List Bool :=
  let al := T.allowedLeaf.getD slot []
  let leafTok := al.contains leafToken
  let leafCon0 := al.contains leafConst
  let (leafCon, catTok) : Bool × (Nat → Bool) := match T.leafCats with
    | none => (leafCon0, fun _ => true)
    | some (cat, ct, cc) =>
      let c := cat.getD slot 0
      (leafCon0 && cc.getD c false, fun x => (ct.getD c []).getD x false)
  let vocab := (List.range lay.vOut).map fun x =>
    (leafTok && T.tokenClass.getD x false && catTok x) || (leafCon && T.constClass.getD x false)
  let ptr := List.replicate k leafCon
  let cons := (List.range lay.nCons).map fun c => (T.allowedCons.getD slot []).contains c
  vocab ++ ptr ++ cons

theorem legalMask_length (T : LegalTables) (lay : TreeLayout) (k slot : Nat) :
    (legalMask T lay k slot).length = lay.outWidth k := by
  simp [legalMask, TreeLayout.outWidth, Nat.add_assoc]

/-- The legality of output index `o` at a slot. -/
def legalAt (T : LegalTables) (lay : TreeLayout) (k slot o : Nat) : Bool := (legalMask T lay k slot).getD o false

/-- `id_classes` (the stage-2 ruling, `tree_sample.id_classes`): `[n_special, V)` minus `⟨self⟩` TOKEN-class;
`⟨self⟩` and the core rows CONST-class (with `core`, only the rows that name a constant); the specials neither.
src: scmd/model/tree_sample.py:182-202 -/
def idClasses (lay : TreeLayout) (selfId nSpecial : Nat) (core : Option (List Bool)) : List Bool × List Bool :=
  let V := lay.vocabSize
  let tok := (List.range lay.vOut).map fun x => decide (nSpecial ≤ x ∧ x < V) && x != selfId
  let con := (List.range lay.vOut).map fun x =>
    x == selfId || (decide (V ≤ x) && match core with
      | none => true
      | some named => named.getD (x - V) false)
  (tok, con)

/-- `id_classes`' refusal: `⟨self⟩` must be a cst2k row in `[n_special, V)`. -/
def idClassesOk (lay : TreeLayout) (selfId nSpecial : Nat) : Bool := decide (nSpecial ≤ selfId ∧ selfId < lay.vocabSize)

/-- No special id is ever a legal TOKEN leaf (`<pad>`, `<mask>`, the section markers, `<eos>`, `<unk>`). -/
theorem idClasses_specials_not_token (lay : TreeLayout) (selfId nSpecial : Nat) (core : Option (List Bool))
    (x : Nat) (hx : x < nSpecial) : ((idClasses lay selfId nSpecial core).1).getD x false = false := by
  simp only [idClasses]
  rw [List.getD_eq_getElem?_getD]
  by_cases h : x < lay.vOut
  · simp [h]; omega
  · simp [h]

/-! ## 8. A worked tree, evaluated

`by aesop` as `byTactic ⟨tacticSeq [aesop]⟩`-shaped: a root constructor (node 0), an auto constructor under it
(node 1, revealed with the root), and two decision leaves under node 1, the second chained after the first
(`after = 2`). Three decisions. -/

def toy : TreeExample :=
  { i := 0, constId := 7, cons := [3, 5, -1, -1], leafKind := [0, 0, 1, 1], leafVal := [0, 0, 42, 43],
    parent := [-1, 0, 1, 1], child := [0, 0, 0, 1], slot := [0, 1, 2, 3], after := [-1, -1, -1, 2],
    auto := [false, true, false, false] }

theorem toy_valid : toy.valid = true ∧ toy.nDecisions = 3 := by decide

/-- In the empty state only the root is available; revealing it reveals its auto child too; then only node 2 (its
chained sibling waits for it). -/
theorem toy_order :
    (fromExample toy [0, 0, 42, 43]).available = [0] ∧
    ((fromExample toy [0, 0, 42, 43]).reveal 0).map (·.revealed) = some [true, true, false, false] ∧
    ((fromExample toy [0, 0, 42, 43]).reveal 0).map (·.available) = some [2] ∧
    ((fromExample toy [0, 0, 42, 43]).reveal 2) = none := by decide

/-- After the root: one available hole, weight `n · 1 = 3` under every policy; the canvas holds the root, its auto
child and both leaf holes, the holes as `<mask>`. -/
theorem toy_weights :
    (revealSeq (fromExample toy [0, 0, 42, 43]) [0]).bind (·.weights 3 .frontier) = some [(2, 3)] ∧
    (revealSeq (fromExample toy [0, 0, 42, 43]) [0]).bind (·.weights 3 .extension) = some [(2, 3)] ∧
    ((revealSeq (fromExample toy [0, 0, 42, 43]) [0]).bind
      (fun t => features t (pilotLayout 587) 1024 Geometry.maskId)).map (·.map (·.canvas)) =
      some [3716, 3718, 1, 1] := by decide +kernel

/-- **Parity with `canvas.features`** at the same state (CPython, `47b70ba`): `parent_pos = [-1, 0, 1, 1]`, the first
two path levels `[[0,0],[1,0],[1,1],[2,1]]`. -/
theorem toy_features_parity :
    ((revealSeq (fromExample toy [0, 0, 42, 43]) [0]).bind
      (fun t => features t (pilotLayout 587) 1024 Geometry.maskId)).map
      (·.map (fun f => (f.parentPos, f.path.take 2))) =
      some [(-1, [0, 0]), (0, [1, 0]), (1, [1, 1]), (1, [2, 1])] := by decide +kernel

/-! ## 9. The estimator, exactly: `E_S[Σ_{v∈A(S)} n·π(v|S)·ℓ_v] = Σ_v ℓ_v`

The collate draws `m ~ U{0, …, n−1}` and runs `π` for `m` steps; the objective scores every available hole with
weight `n · π(v | S)`. For ANY Markov `π` and a context-independent loss the expectation is the sum of the losses
over the decisions (`canvas.py:42-48`, the Rao–Blackwellisation of "score the one node π picks next"). Here the
expectation is computed EXACTLY by enumerating the policy's run, so it is checked by `decide` on concrete trees;
the general statement is `EstimatorClaim` (open). -/

/-- `E[f(S_m)]` over the state reached by running `π` for `m` steps from `t`; `none` where a step is refused. -/
def expectAt (p : Policy) (f : PartialTree → Rat) : Nat → PartialTree → Option Rat
  | 0, t => some (f t)
  | m + 1, t => do
    let ps ← t.probs p
    ps.foldlM (fun acc (vq : Nat × Rat) =>
      if vq.2 = 0 then some acc else do
        let t' ← t.reveal vq.1
        let e ← expectAt p f m t'
        pure (acc + vq.2 * e)) 0

/-- The objective's sum at one state: `Σ_{v∈A(S)} w_v · ℓ_v`, the weights under policy `pw`. -/
def scoredSum (pw : Policy) (nDec : Nat) (ℓ : Nat → Rat) (t : PartialTree) : Rat :=
  ((t.weights nDec pw).getD []).foldl (fun acc (vw : Nat × Rat) => acc + vw.2 * ℓ vw.1) 0

/-- The estimator's expectation with states DRAWN under `pd` and WEIGHTED under `pw` (equal on the shipped path;
the objective refuses a batch whose `tree_policy` is not its own, `tree_objective.py:181-189`). -/
def estimatorMixed (e : TreeExample) (leafIds : List Int) (pd pw : Policy) (ℓ : Nat → Rat) : Option Rat :=
  let n := e.nDecisions
  (List.range n).foldlM (fun acc m => do
    let x ← expectAt pd (scoredSum pw n ℓ) m (fromExample e leafIds)
    pure (acc + x / n)) 0

def estimator (e : TreeExample) (leafIds : List Int) (p : Policy) (ℓ : Nat → Rat) : Option Rat :=
  estimatorMixed e leafIds p p ℓ

/-- `Σ_v ℓ_v` over the decisions (the non-auto nodes). -/
def decisionSum (e : TreeExample) (ℓ : Nat → Rat) : Rat :=
  ((List.range e.nNodes).filter (fun v => !e.auto.getD v false)).foldl (fun a v => a + ℓ v) 0

/-- **open**: the estimator is exact — for every valid gold tree, every policy and every context-independent loss,
the expected weighted sum is the sum of the losses over the decisions (`canvas.py:42-48`; checked exactly by
enumeration and by Monte Carlo in `tests/unit/test_tree_canvas.py`, and here by `decide` on `toy`/`fork`). -/
def EstimatorClaim : Prop :=
  ∀ (e : TreeExample) (leafIds : List Int) (p : Policy) (ℓ : Nat → Rat), e.valid = true →
    leafIds.length = e.nNodes → estimator e leafIds p ℓ = some (decisionSum e ℓ)

/-- A root constructor with two parallel leaf decisions (no chain): `A(S)` has two holes after the root. -/
def fork : TreeExample :=
  { i := 1, constId := 9, cons := [4, -1, -1], leafKind := [0, 1, 1], leafVal := [0, 50, 51],
    parent := [-1, 0, 0], child := [0, 0, 1], slot := [0, 2, 2], after := [-1, -1, -1], auto := [false, false, false] }

/-- **The identity, on both trees, under all three policies**, with `ℓ_v = v + 1`. -/
theorem estimator_exact_toy_fork :
    (Policy.frontier :: [.extension, .preorder]).all (fun p =>
      estimator toy [0, 0, 42, 43] p (fun v => (v : Rat) + 1) == some (decisionSum toy (fun v => (v : Rat) + 1)) &&
      estimator fork [0, 50, 51] p (fun v => (v : Rat) + 1) == some (decisionSum fork (fun v => (v : Rat) + 1)))
      = true := by
  decide +kernel

/-- **The first negative control** (`test_tree_canvas.py`): states drawn under `frontier` and weighted under
`preorder` are BIASED — `11/2 ≠ 6` on `fork` — which is why the objective refuses a batch drawn under another
policy than the one it weights by. -/
theorem estimator_mixed_biased :
    estimatorMixed fork [0, 50, 51] .frontier .preorder (fun v => (v : Rat) + 1) = some (11 / 2) ∧
    decisionSum fork (fun v => (v : Rat) + 1) = 6 := by
  decide +kernel

end Scmd.Tree
