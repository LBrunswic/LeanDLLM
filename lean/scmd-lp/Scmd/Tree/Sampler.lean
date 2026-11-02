import Scmd.Tree
/-!
# Tree.Sampler — `TreeSampler`'s discrete half: the counter-based uniforms, the inverse-CDF draw, the budget, the
step's choice of holes, one commit, and the construction refusals

`scmd/model/tree_sample.py` grows one proof tree per batch row from a root hole. Everything that is not a
`decode_tree` logit is discrete and is stated here, computably:

* **D19's counter-based RNG** (`mix`, `counterUniform`): splitmix64's finaliser on 64-bit naturals, so a row's
  draw is a pure function of `(seed, draw index, step, node, salt)` and of nothing about its batch. The value is
  given EXACTLY as the rational `(h >>> 11) / 2⁵³` the double holds; the parity examples below were computed by
  the Python at `47b70ba`.
* **The inverse-CDF categorical** (`inverseCdf`) over nonnegative exact weights.
* **The budget** (`room`, `budgetLegal`): a choice of cost `x` at hole `v` is legal iff `LB − hole_min[v] + x ≤ ln`;
  `hole_min`/`cons_min` are the grammar's static fixed point (`MinRound`, `MinSizesFixed`), an input here (the
  numpy iteration that finds it is not re-derived).
* **The step** (`drawAt`, `commitOrder`): which available holes a policy draws at, and which of the draws it
  commits, in rank order.
* **One commit** (`Row.commit`): a constructor opens its `expand` children (autos revealed and opened in turn) and
  moves `LB` by exactly what `_open` returns; a leaf records its model id.
* **The construction refusals** (`SamplerCfg.ok`).

The logits, the temperature and the softmax are over ℝ in `ScmdReal/Tree.lean`. The two bug counters
(`illegal`, `canvas_overflow`) are zero by the budget argument, which is NOT proved here: `BudgetSoundInvClaim`
(`Scmd.Tree.Budget`; the round-6 `BudgetSoundClaim` below omits the LB row invariant and is false as stated).

No Mathlib, no `import Lean`. Sources (LeanDLLM `v6/gen1`, `47b70ba`): `scmd/model/tree_sample.py:120-738`.
-/

namespace Scmd.Tree.Sampler

open Scmd.Tree

/-! ## 1. Constants -/

/-- The sampler's frontier policies, in proposal-sampler-eval §1's order. src: scmd/model/tree_sample.py:122-123 -/
inductive SPolicy
  | frontierRandom | sequential | confidenceTopq | parallel | preorder
  deriving DecidableEq, Repr, Inhabited

/-- @mirror scmd.model.tree_sample.POLICIES. -/
def policies : List String := ["frontier-random", "sequential", "confidence-topq", "parallel", "preorder"]

def SPolicy.name : SPolicy → String
  | .frontierRandom => "frontier-random" | .sequential => "sequential" | .confidenceTopq => "confidence-topq"
  | .parallel => "parallel" | .preorder => "preorder"

def SPolicy.ofName? (s : String) : Option SPolicy :=
  [SPolicy.frontierRandom, .sequential, .confidenceTopq, .parallel, .preorder].find? (·.name == s)

/-- @mirror scmd.model.tree_sample.DEFAULT_POLICY. src: scmd/model/tree_sample.py:124 -/
def defaultPolicy : SPolicy := .frontierRandom

/-- A draw's outcome; `canvasOverflow` and `illegal` are bug states. src: scmd/model/tree_sample.py:125-127 -/
inductive Status
  | ok | stepCap | canvasOverflow | illegal
  deriving DecidableEq, Repr, Inhabited

/-- @mirror scmd.model.tree_sample.STATUSES. -/
def statuses : List String := ["ok", "step_cap", "canvas_overflow", "illegal"]

def Status.name : Status → String
  | .ok => "ok" | .stepCap => "step_cap" | .canvasOverflow => "canvas_overflow" | .illegal => "illegal"

/-- @mirror scmd.model.tree_sample.DEFAULT_TEMPERATURE (0.7, as thousandths). src: scmd/model/tree_sample.py:129 -/
def defaultTemperatureMilli : Nat := 700

/-- @mirror scmd.model.tree_sample.SELF_ID / N_SPECIAL. src: scmd/model/tree_sample.py:133-134 -/
def selfIdDefault : Nat := 8
def nSpecial : Nat := 8

/-- @mirror scmd.model.tree_sample.INF: a completion cost no finite tree reaches. src: scmd/model/tree_sample.py:136 -/
def inf : Nat := 2 ^ 40

theorem selfId_geometry : selfIdDefault = Geometry.selfId ∧ nSpecial = Geometry.nSpecial := ⟨rfl, rfl⟩

/-! ## 2. D19's counter-based uniforms -/

def m64 : Nat := 2 ^ 64

/-- splitmix64's finaliser on a 64-bit natural (Steele, Lea & Flood 2014). src: scmd/model/tree_sample.py:150-155 -/
def mix (x : Nat) : Nat :=
  let x := (x + 0x9E3779B97F4A7C15) % m64
  let x := ((x ^^^ (x >>> 30)) * 0xBF58476D1CE4E5B9) % m64
  let x := ((x ^^^ (x >>> 27)) * 0x94D049BB133111EB) % m64
  x ^^^ (x >>> 31)

/-- A Python int masked to 64 bits (`int(v) & _M64`): a negative node (`-1`) is its two's complement. -/
def mask64 (v : Int) : Nat := (v % (m64 : Int)).toNat

/-- The 53-bit numerator of `counter_uniform(seed, draw, step, node, salt)`. src: scmd/model/tree_sample.py:158-164 -/
def counterBits (seed draw step : Nat) (node : Int) (salt : Nat := 0) : Nat :=
  let h := mix (seed % m64)
  let h := [((draw : Int)), (step : Int), node, (salt : Int)].foldl (fun h v => mix (h ^^^ mask64 v)) h
  h >>> 11

/-- `u ∈ [0, 1)`, exactly the double `(h >> 11) · 2⁻⁵³`. -/
def counterUniform (seed draw step : Nat) (node : Int) (salt : Nat := 0) : Rat :=
  (counterBits seed draw step node salt : Rat) / (2 ^ 53 : Nat)

/-- **Parity with the Python** (`_mix`, `counter_uniform`'s numerator at `47b70ba`, computed by CPython):
`_mix(0)`, `(0,0,0,0)`, the frontier-random hole pick `(7, 3, 2, -1, salt 1)` and `(20261004, 5, 1, 12)`. -/
theorem counter_parity :
    mix 0 = 16294208416658607535 ∧ counterBits 0 0 0 0 = 4246087670787066 ∧
    counterBits 7 3 2 (-1) 1 = 254573764471746 ∧ counterBits 20261004 5 1 12 = 2743985689472079 := by
  decide +kernel

/-! ## 3. The inverse-CDF draw -/

/-- `inverse_cdf(p, u)`: the first `i` with `cdf[i] > u · cdf[-1]`; when `u · total` rounds up to the total, the
last positive entry; `none` over an empty or all-zero distribution (`TreeSampleError`). Weights nonnegative.
src: scmd/model/tree_sample.py:167-179 -/
def inverseCdf (p : List Rat) (u : Rat) : Option Nat :=
  let total := p.foldl (· + ·) 0
  if total ≤ 0 then none else
  let cdf := (p.foldl (fun (acc : List Rat × Rat) x => (acc.1 ++ [acc.2 + x], acc.2 + x)) ([], 0)).1
  match cdf.findIdx? (fun c => decide (u * total < c)) with
  | some i => some i
  | none => (List.range p.length).reverse.find? (fun i => decide (0 < p.getD i 0))

/-- A uniform at the start picks the first positive weight. -/
example : inverseCdf [0, 1, 2] 0 = some 1 := by decide +kernel
example : inverseCdf [1, 1, 2] (1 / 2) = some 2 := by decide +kernel
example : inverseCdf [0, 0] (1 / 2) = none := by decide +kernel

/-! ## 4. The grammar and the budget's static tables -/

/-- `ChildSpec`: one child position a constructor opens (`slot`, an `auto` constructor or `-1`, `chained`).
src: scmd/data/tree/types.py:144-157 -/
structure ChildSpec where
  slot : Nat
  auto : Int := -1
  chained : Bool := false
  deriving DecidableEq, Repr, Inhabited

/-- The grammar the sampler expands with: `allowed_cons`/`allowed_leaf` per slot and `expand(c, slot)` — the
GRAMMAR CONTRACT (`types.TreeVocab.expand`: expanding each gold constructor reproduces its children, asserted on
every row the build writes). `expand` is private to `scmd.data.tree.vocab` in the Python, so it is a parameter.
src: scmd/data/tree/types.py:160-209 -/
structure Grammar where
  nSlots : Nat
  nCons : Nat
  allowedCons : Nat → List Nat
  leafLegal : Nat → Bool
  expand : Nat → Nat → List ChildSpec

/-- Saturating addition at `INF`. -/
def addInf (a b : Nat) : Nat := if inf ≤ a + b then inf else a + b

/-- `cons_min[s, c] = 1 + Σ_{child ∈ expand(c, s)} (cons_min[child.slot, child.auto] if auto else hole_min[child.slot])`
for a legal pair, `INF` otherwise. src: scmd/model/tree_sample.py:279-343 -/
def consCost (G : Grammar) (hole : Nat → Nat) (cmin : Nat → Nat → Nat) (s c : Nat) : Nat :=
  if (G.allowedCons s).contains c then
    (G.expand c s).foldl (fun tot cs => addInf tot (if 0 ≤ cs.auto then cmin cs.slot cs.auto.toNat else hole cs.slot)) 1
  else inf

/-- `hole_min[s] = min(1 if a leaf is legal at s, min_{c ∈ allowed_cons[s]} cons_min[s, c])`. -/
def holeCost (G : Grammar) (cmin : Nat → Nat → Nat) (s : Nat) : Nat :=
  (G.allowedCons s).foldl (fun m c => min m (cmin s c)) (if G.leafLegal s then 1 else inf)

/-- The tables are the grammar's fixed point: one more round moves nothing (the Python's termination test). -/
def MinSizesFixed (G : Grammar) (hole : Nat → Nat) (cmin : Nat → Nat → Nat) : Prop :=
  (∀ s c, cmin s c = consCost G hole cmin s c) ∧ ∀ s, hole s = holeCost G cmin s

/-- The budget's room at a hole of least completion `hm` in a row of lower bound `lb`: `ln − lb + hm`.
src: scmd/model/tree_sample.py:527-531 -/
def room (ln lb hm : Nat) : Int := (ln : Int) - lb + hm

/-- The budget term of `_mask` at one hole: a constructor `c` is legal iff `cons_min[slot, c] ≤ room`; a vocabulary
or pointer id iff `room ≥ 1`. src: scmd/model/tree_sample.py:527-532 -/
def budgetLegal (lay : TreeLayout) (k : Nat) (cmin : Nat → Nat → Nat) (slot : Nat) (r : Int) (o : Nat) : Bool :=
  if lay.vOut + k ≤ o then decide ((cmin slot (o - (lay.vOut + k)) : Int) ≤ r) else decide (1 ≤ r)

/-- The full mask at one hole: D10 (narrowed render-safe) ∧ real pointer slots ∧ budget. The escape grammar's
term (`_escape_ok`, the flat l1 `ViewGrammar` over an escape node's leaves) is a further conjunct at an escape
slot, not modelled here. src: scmd/model/tree_sample.py:522-539 -/
def holeMask (T : LegalTables) (lay : TreeLayout) (k : Nat) (realSlot : Nat → Bool) (cmin : Nat → Nat → Nat)
    (slot : Nat) (r : Int) : List Bool :=
  (legalMask T lay k slot).mapIdx fun o b =>
    b && (decide (o < lay.vOut) || decide (lay.vOut + k ≤ o) || realSlot (o - lay.vOut)) &&
      budgetLegal lay k cmin slot r o

/-- A padded slot's pointer is never drawable. -/
theorem holeMask_padded (T : LegalTables) (lay : TreeLayout) (k : Nat) (realSlot : Nat → Bool)
    (cmin : Nat → Nat → Nat) (slot : Nat) (r : Int) (j : Nat) (hj : j < k) (hr : realSlot j = false) :
    (holeMask T lay k realSlot cmin slot r).getD (lay.vOut + j) false = false := by
  simp only [holeMask, List.getD_eq_getElem?_getD, List.getElem?_mapIdx]
  cases h : (legalMask T lay k slot)[lay.vOut + j]? with
  | none => rfl
  | some b =>
    simp only [Option.map_some, Option.getD_some]
    have h1 : decide (lay.vOut + j < lay.vOut) = false := by simp
    have h2 : decide (lay.vOut + k ≤ lay.vOut + j) = false := by simp; omega
    have h3 : lay.vOut + j - lay.vOut = j := by omega
    simp only [h1, h2, h3, hr, Bool.or_false, Bool.and_false, Bool.false_and]

/-! ## 5. One growing row and one commit -/

/-- One growing tree: its arrays (creation order, `parent < v`), `LB`, and its seed / draw index.
src: scmd/model/tree_sample.py:369-383 -/
structure Row where
  t : PartialTree
  lb : Nat
  seed : Nat
  draw : Nat
  deriving Repr, Inhabited

/-- The root row: one unrevealed node at the root slot; `LB = hole_min[root]`. src: scmd/model/tree_sample.py:372-383 -/
def Row.root (rootSlot : Nat) (holeMin : Nat → Nat) (seed draw : Nat) : Row :=
  { t := { cons := [-1], leafKind := [leafNone], leafVal := [0], parent := [-1], child := [0], slot := [rootSlot],
           after := [-1], auto := [false], revealed := [false], gold := false },
    lb := holeMin rootSlot, seed, draw }

/-- Append one node (`_add`): an auto node is created REVEALED with its constructor set. -/
def addNode (t : PartialTree) (parent child slot : Nat) (after : Int) (auto : Int) : PartialTree :=
  { t with cons := t.cons ++ [if 0 ≤ auto then auto else -1], leafKind := t.leafKind ++ [leafNone],
           leafVal := t.leafVal ++ [0], parent := t.parent ++ [(parent : Int)], child := t.child ++ [child],
           slot := t.slot ++ [slot], after := t.after ++ [after], auto := t.auto ++ [decide (0 ≤ auto)],
           revealed := t.revealed ++ [decide (0 ≤ auto)] }

/-- `_open(v)`: create `v`'s children from `expand(cons[v], slot[v])` — numbered `0, 1, …`, `after` the previous
sibling for a chained child — an auto child opened in turn; returns the tree and the change in `LB` (1 per auto
node, `hole_min` per new hole). Fuel bounds the auto recursion. src: scmd/model/tree_sample.py:405-418 -/
def openNode (G : Grammar) (holeMin : Nat → Nat) : Nat → PartialTree → Nat → PartialTree × Nat
  | 0, t, _ => (t, 0)
  | f + 1, t, v =>
    let specs := G.expand (t.cons.getD v (-1)).toNat (t.slot.getD v 0)
    let step := fun (acc : PartialTree × Nat × Int × Nat) (cs : ChildSpec) =>
      let (t, add, prev, j) := acc
      let w := t.n
      let t := addNode t v j cs.slot (if cs.chained then prev else -1) cs.auto
      if 0 ≤ cs.auto then
        let (t, a) := openNode G holeMin f t w
        (t, add + 1 + a, (w : Int), j + 1)
      else (t, add + holeMin cs.slot, (w : Int), j + 1)
    let (t, add, _, _) := specs.foldl step (t, 0, -1, 0)
    (t, add)

/-- `commit(v, o)`: reveal hole `v` with output index `o`; `LB −= hole_min[slot v] − 1`; a constructor
(`o ≥ V_out + K`) opens its children and adds `_open`'s change; a leaf records `o`, CONST when `o ≥ V` or
`o = ⟨self⟩`, TOKEN otherwise. src: scmd/model/tree_sample.py:420-435 -/
def Row.commit (G : Grammar) (holeMin : Nat → Nat) (lay : TreeLayout) (k : Nat) (selfId : Nat) (r : Row)
    (v o : Nat) (fuel : Nat) : Row :=
  let t := { r.t with revealed := r.t.revealed.set v true }
  let lb := r.lb - (holeMin (t.slot.getD v 0) - 1)
  let base := lay.vOut + k
  if base ≤ o then
    let t := { t with cons := t.cons.set v ((o - base : Nat) : Int) }
    let (t, add) := openNode G holeMin fuel t v
    { r with t, lb := lb + add }
  else
    let kind := if lay.vocabSize ≤ o ∨ o = selfId then leafConst else leafToken
    { r with t := { t with cons := t.cons.set v (-1), leafVal := t.leafVal.set v o, leafKind := t.leafKind.set v kind },
             lb }

/-- A row with no open hole is `ok`. src: scmd/model/tree_sample.py:385-387, 620-626 -/
def Row.openHoles (r : Row) : List Nat := (List.range r.t.n).filter (fun v => !r.t.rev v)

/-! ## 6. One step's choice of holes -/

/-- The holes a policy DRAWS at, from the row's available holes (`avail`, ascending) and their canvas positions:
`frontier-random` one uniform hole (`u = H(seed, draw, step, -1, salt 1)`, index `min(⌊u·|A|⌋, |A|−1)`);
`preorder` the leftmost in canvas (= pre-order) position; every other policy all of them, by position.
src: scmd/model/tree_sample.py:684-692 -/
def drawAt (p : SPolicy) (r : Row) (step : Nat) (avail : List Nat) (pos : Nat → Nat) : List Nat :=
  match p with
  | .frontierRandom =>
    let u := counterUniform r.seed r.draw step (-1) 1
    let i := min (u * avail.length).floor.toNat (avail.length - 1)
    (avail[i]?).toList
  | .preorder => (insSort (fun a b => decide (pos a ≤ pos b)) avail).take 1
  | _ => insSort (fun a b => decide (pos a ≤ pos b)) avail

/-- `ceil(a / b)` on naturals. -/
def ceilDiv (a b : Nat) : Nat := (a + b - 1) / b

/-- The draws a policy COMMITS, as indices into `drawAt`'s list ranked by `(−confidence, position)`: `sequential`
the first, `confidence-topq` the `⌈|A| / max(1, max_steps − step + 1)⌉` first, every other policy all.
src: scmd/model/tree_sample.py:699-704 -/
def commitCount (p : SPolicy) (nAvail nDrawn maxSteps step : Nat) : Nat :=
  match p with
  | .sequential => min 1 nDrawn
  | .confidenceTopq => min (ceilDiv nAvail (max 1 (maxSteps - step + 1))) nDrawn
  | _ => nDrawn

/-- The ranking key's order: higher confidence first, then the earlier canvas position (Python's `sorted` on
`(-conf, pos)`). -/
def rankLe (conf : Nat → Rat) (pos : Nat → Nat) (a b : Nat) : Bool :=
  decide (conf b < conf a) || (decide (conf a = conf b) && decide (pos a ≤ pos b))

def commitOrder (p : SPolicy) (conf : Nat → Rat) (pos : Nat → Nat) (drawn : List Nat) (nAvail maxSteps step : Nat) :
    List Nat :=
  (insSort (rankLe conf pos) drawn).take (commitCount p nAvail drawn.length maxSteps step)

/-- `frontier-random` always draws exactly one hole when one is available. -/
theorem drawAt_frontierRandom_one (r : Row) (step : Nat) (avail : List Nat) (pos : Nat → Nat) (h : avail ≠ []) :
    (drawAt .frontierRandom r step avail pos).length = 1 := by
  simp only [drawAt]
  have hl : 0 < avail.length := List.length_pos_iff.mpr h
  rw [List.getElem?_eq_getElem (by omega)]
  rfl

/-! ## 7. The construction refusals — `TreeSampler.__init__` -/

/-- `TreeSampler`'s constructor arguments that it checks. src: scmd/model/tree_sample.py:461-520 -/
structure SamplerCfg where
  policy : String
  temperatureMilli : Int
  maxSteps : Nat
  ln : Nat
  layoutNCons : Nat
  vocabNCons : Nat
  /-- `vocab.slot_keys` contains `ROOT_SLOT` (when no `root_slot` is passed). -/
  hasRootSlot : Bool
  /-- `hole_min[root]` under the (render-safe) tables. -/
  rootMin : Nat
  /-- `legality` was passed together with `leaf_cats`/`core`. -/
  legalityAndCats : Bool := false
  deriving DecidableEq, Repr

/-- The effective step cap: `max_steps`, `ln` when 0. -/
def SamplerCfg.steps (c : SamplerCfg) : Nat := if c.maxSteps = 0 then c.ln else c.maxSteps

/-- The refusals (`TreeSampleError`): an unknown policy; a negative temperature; the layout's `n_cons` not the
vocabulary's (D25); a step cap below 1; `legality` with `leaf_cats`/`core`; no root slot; no tree of the root slot
within `ln`. src: scmd/model/tree_sample.py:466-512 -/
def SamplerCfg.ok (c : SamplerCfg) : Bool :=
  decide (c.policy ∈ policies) && decide (0 ≤ c.temperatureMilli) && c.layoutNCons == c.vocabNCons &&
  decide (1 ≤ c.steps) && !c.legalityAndCats && c.hasRootSlot && decide (c.rootMin ≤ c.ln)

/-- The draw CLI's sampler: `--tree-policy` (default `frontier-random`), the draw temperature, `--tree-max-steps`
(0 = `ln`), `--tree-ln` (0 = the model's `tree_ln`, 1,024). src: scmd/eval/v5e_cli.py:412-435 -/
def drawSamplerCfg (policy : String) (tMilli : Nat) (maxSteps lnArg modelLn nCons rootMin : Nat) : SamplerCfg :=
  { policy, temperatureMilli := tMilli, maxSteps, ln := if lnArg = 0 then modelLn else lnArg, layoutNCons := nCons,
    vocabNCons := nCons, hasRootSlot := true, rootMin }

/-- **REFUTED as stated** (`Scmd.Tree.Sampler.Proofs.budgetSound_false`, 2026-10-24): it omits the LB row invariant.
Kept so the refutation names its object (`ScmdReal.Pipeline.refutedClaims`); the A4 chain rests on the corrected
`BudgetSoundInvClaim` (`Scmd.Tree.Budget`) instead. The round-6 reading: the budget makes the bug states
unreachable — for a grammar whose tables are its fixed point
(`MinSizesFixed`) and a root of least completion `≤ ln`, every step of every policy leaves some legal choice at
every drawn hole and never grows a row past `ln` nodes, so a draw's `illegal` and `canvas_overflow` counters are 0
(`tree_sample.py:37-48, 105-110`; asserted by `tests/unit/test_tree_sample.py`, not proved here). -/
def BudgetSoundClaim (G : Grammar) (holeMin : Nat → Nat) (cmin : Nat → Nat → Nat) (ln : Nat) : Prop :=
  MinSizesFixed G holeMin cmin →
    ∀ (lay : TreeLayout) (k : Nat) (T : LegalTables) (realSlot : Nat → Bool) (r : Row) (v : Nat),
      r.lb ≤ ln → v ∈ r.t.available →
      (∃ o, (holeMask T lay k realSlot cmin (r.t.slot.getD v 0) (room ln r.lb (holeMin (r.t.slot.getD v 0)))).getD o
          false = true) ∧
      ∀ o, (holeMask T lay k realSlot cmin (r.t.slot.getD v 0) (room ln r.lb (holeMin (r.t.slot.getD v 0)))).getD o
          false = true → ∀ selfId, (r.commit G holeMin lay k selfId v o (r.t.n + ln + 1)).lb ≤ ln

/-! ## 8. The grammar contract -/

/-- A gold node's children as `ChildSpec`s, in `child` order: each child's slot, its constructor when it is auto
(`-1` otherwise), and whether it is chained after its previous sibling. src: scmd/data/tree/build.py:201-217 -/
def childSpecs (e : TreeExample) (v : Nat) : List ChildSpec :=
  let t := fromExample e (List.replicate e.nNodes 0)
  let ks := t.kids v
  ks.mapIdx fun j w =>
    { slot := e.slot.getD w 0, auto := if e.auto.getD w false then e.cons.getD w (-1) else -1,
      chained := decide (0 < j) && e.after.getD w (-1) == ((ks.getD (j - 1) 0 : Nat) : Int) }

/-- THE GRAMMAR CONTRACT on one gold tree: expanding each constructor node reproduces exactly its children (their
slots, auto fills and chaining). The build asserts it on every row it writes. src: scmd/data/tree/types.py:183-196 -/
def grammarOk (G : Grammar) (e : TreeExample) : Bool :=
  (List.range e.nNodes).all fun v =>
    let c := e.cons.getD v (-1)
    c < 0 || G.expand c.toNat (e.slot.getD v 0) == childSpecs e v

/-- Every row of a built sidecar satisfies the grammar contract under its own `vocab.json` (`build.py` asserts it per
row; `tests/unit/test_tree_sidecar_measure.py` over the built sidecar). **Evidenced on the v5e sidecar only** (#26,
`Scmd.Evidence.Tree.GrammarLink`, whose domain is the v5e sidecar's rows): no v6 sidecar exists, so for the v6 A4
arm it is untested. -/
def GrammarContractClaim (G : Grammar) (rows : Nat → TreeExample) (n : Nat) : Prop :=
  ∀ i, i < n → grammarOk G (rows i) = true

/-- The worked tree's grammar: the root kind opens its auto child at slot 1; that kind opens two leaves, the second
chained. -/
def toyGrammar : Grammar :=
  { nSlots := 4, nCons := 6, allowedCons := fun s => if s = 0 then [3] else if s = 1 then [5] else [],
    leafLegal := fun s => decide (2 ≤ s),
    expand := fun c _ => if c = 3 then [{ slot := 1, auto := 5 }] else if c = 5 then
      [{ slot := 2 }, { slot := 3, chained := true }] else [] }

theorem toy_grammarOk : grammarOk toyGrammar toy = true := by decide

end Scmd.Tree.Sampler
