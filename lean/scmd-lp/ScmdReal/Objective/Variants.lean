import ScmdReal.Objective

/-!
# Objective variants — how the config-reachable draws are MADE, and the A4/A6 objectives

`ScmdReal/Objective.lean` scores a draw (`Draw`: `t`, mask bits, optional block cut) under any `ObjConfig`. This
file says how the code makes the parts of a draw that are not plain uniforms-below-`t`:

* `p_tac > 0` — tactic-unit masking: the REPL spans merged into atomic units (`atomicUnits`, `unitIndex`), one coin
  per row, one uniform per unit (`tacticMaskBits`); `p_tac = 0` is `maskBits` (`tacticMaskBits_off`);
* `p_block > 0` — X-071's block-AR cut (`blockBounds`, `blockPick`, `blockCutOf`);
* A6's R14 coupling (`coupledMaskBits`): one uniform per merged unit, so a use and its declaration share a coin.

The uniforms themselves are the objective's `torch.Generator(seed)` stream (`objective.py:523`; draws in a fixed
order: coin `(B,)`, token uniforms `(B, Ly)`, unit uniforms `(B, max(U, 1))`, then — under `p_block > 0` — a row
coin and a block pick `(B,)` each, `noise.py:378-391, 594-599`). That stream is the GPU External's own state: the
model takes it as explicit, seed-derived parameters, never as a surface input.

It also names the two objectives that are not `MdlmObjective`/`ArObjective` — A4's tree objective
(`TreeMdlmObjective`, given by its equations over a generic node-canvas denoiser) and A6's `DvObjective`
(`MdlmObjective`'s fold over the DV columns, `dvCfg`) — and `ObjectiveKind`, the registry `run._objective_for`
dispatches over.

Sources (LeanDLLM `v6/gen1`, `47b70ba`): `scmd/model/noise.py:226-313, 341-413, 417-513, 516-624`,
`scmd/model/objective.py:969-1000`, `scmd/model/tree_objective.py:100-222`, `scmd/train/run.py:3262-3291`.
-/

noncomputable section

open Real Finset

namespace ScmdReal.Objective

/-! ## 1. Tactic spans and atomic units — computable -/

/-- A half-open token range `[start, stop)` of the proof block, with its nesting depth.
src: scmd/model/noise.py:226-255 (`Span`) -/
structure Span where
  start : ℕ
  stop : ℕ
  depth : ℕ := 0
  deriving Repr, DecidableEq

/-- Two spans share a token (adjacency is not overlap). src: scmd/model/noise.py:251-255 -/
def Span.overlaps (a b : Span) : Bool := decide (a.start < b.stop) && decide (b.start < a.stop)

/-- The sort key `(start, end)` as a `≤` (Python's `sorted` is stable, and so is `List.insertionSort`). -/
def Span.le (a b : Span) : Bool := decide (a.start < b.start) || (decide (a.start = b.start) && decide (a.stop ≤ b.stop))

/-- One merge step: extend the last unit when `s` overlaps it, else append `s`. -/
def mergeStep (us : List Span) (s : Span) : List Span :=
  match us.getLast? with
  | some prev =>
    if prev.overlaps s then
      us.dropLast ++ [{ start := prev.start, stop := max prev.stop s.stop, depth := min prev.depth s.depth }]
    else us ++ [s]
  | none => [s]

/-- Merge token-overlapping spans into disjoint atomic units; returns `(units, n_merged)`.
src: scmd/model/noise.py:258-280 (`atomic_units`) -/
def atomicUnits (spans : List Span) : List Span × ℕ :=
  let ordered := spans.insertionSort (fun a b => Span.le a b = true)
  let units := ordered.foldl mergeStep []
  (units, ordered.length - units.length)

/-- The unit covering position `p` of an `ly`-block, if any (the last writer wins, as `idx[a:b] = i` in order).
src: scmd/model/noise.py:283-297 (`unit_index`) -/
def unitIndex (units : List Span) (ly p : ℕ) : Option ℕ :=
  ((List.range units.length).reverse).find? fun i =>
    let u := units.getD i { start := 0, stop := 0 }
    decide (u.start < ly) && decide (u.start ≤ p) && decide (p < min u.stop ly)

example : (atomicUnits [⟨0, 3, 0⟩, ⟨2, 5, 1⟩, ⟨5, 7, 0⟩]).1 = [⟨0, 5, 0⟩, ⟨5, 7, 0⟩] := by decide
example : (atomicUnits [⟨0, 3, 0⟩, ⟨2, 5, 1⟩, ⟨5, 7, 0⟩]).2 = 1 := by decide
example : unitIndex [⟨0, 5, 0⟩, ⟨5, 7, 0⟩] 512 6 = some 1 := by decide

/-! ## 2. `p_tac`: tactic-granular mask bits -/

/-- One row's mask bits under `corrupt`: on a TACTIC row (`coin < p_tac`) a position inside a unit takes its unit's
uniform, every other position its own; on a token row every position its own.
src: scmd/model/noise.py:377-409 -/
def tacticMaskBits {L : ℕ} (t pTac coin : ℝ) (units : List Span) (tokenU : Fin L → ℝ) (unitU : ℕ → ℝ) :
    Fin L → Bool := fun i =>
  if coin < pTac then
    match unitIndex units L i.val with
    | some k => decide (unitU k < maskProb t)
    | none => decide (tokenU i < maskProb t)
  else decide (tokenU i < maskProb t)

/-- At `p_tac = 0` (gen-1) — or on any token row — the bits are `maskBits` of the token uniforms. -/
theorem tacticMaskBits_off {L : ℕ} (t pTac coin : ℝ) (h : pTac ≤ coin) (units : List Span) (tokenU : Fin L → ℝ)
    (unitU : ℕ → ℝ) : tacticMaskBits t pTac coin units tokenU unitU = maskBits t tokenU := by
  funext i
  simp [tacticMaskBits, maskBits, not_lt.mpr h]

/-- **Atomicity**: on a tactic row two positions of one unit are masked together. -/
theorem tacticMaskBits_atomic {L : ℕ} (t pTac coin : ℝ) (h : coin < pTac) (units : List Span)
    (tokenU : Fin L → ℝ) (unitU : ℕ → ℝ) (i j : Fin L) (k : ℕ) (hi : unitIndex units L i.val = some k)
    (hj : unitIndex units L j.val = some k) :
    tacticMaskBits t pTac coin units tokenU unitU i = tacticMaskBits t pTac coin units tokenU unitU j := by
  simp [tacticMaskBits, h, hi, hj]

/-! ## 3. `p_block`: the block-AR cut — computable bounds, real pick -/

/-- The fixed cut `[0, b, 2b, …] ++ [e]` (`range(0, e, block_len)`). -/
def fixedBounds (e bl : ℕ) : List ℕ := (List.range ((e + bl - 1) / bl)).map (· * bl) ++ [e]

/-- One row's block boundaries and whether a `tactic` cut fell back to `fixed`. `E = min(ly, length + 1)`.
src: scmd/model/noise.py:516-539 (`block_bounds`) -/
def blockBounds (length ly bl : ℕ) (units : Option (List Span)) : List ℕ × Bool :=
  let e := min ly (length + 1)
  match units with
  | some us =>
    let starts := ((us.map (·.start)).filter (fun s => decide (0 < s ∧ s < e))).dedup.insertionSort (· ≤ ·)
    if starts ≠ [] ∨ us.any (fun u => u.start == 0) then ([0] ++ starts ++ [e], false) else (fixedBounds e bl, true)
  | none => (fixedBounds e bl, false)

example : (blockBounds 70 512 32 none).1 = [0, 32, 64, 71] := by decide
example : (blockBounds 600 512 32 none).1.length = 17 := by decide

/-- The scored block from the pick uniform: `k = min(⌊pick · n⌋, n − 1)`, `[bounds[k], bounds[k+1])`, `n` blocks.
src: scmd/model/noise.py:605-610 -/
def blockPick (bounds : List ℕ) (pick : ℝ) : BlockCut :=
  let n := bounds.length - 1
  let k := min ⌊pick * n⌋₊ (n - 1)
  { lo := bounds.getD k 0, hi := bounds.getD (k + 1) 0, nBlocks := n }

/-- A row's cut: a block row iff its coin is below `p_block`. src: scmd/model/noise.py:594-610 -/
def blockCutOf (cfg : ObjConfig) (length ly : ℕ) (units : Option (List Span)) (coin pick : ℝ) : Option BlockCut :=
  if coin < cfg.pBlock then some (blockPick (blockBounds length ly cfg.blockLen units).1 pick) else none

/-- At `p_block = 0` (gen-1) no row is a block row (`coin ≥ 0`). -/
theorem blockCutOf_off (cfg : ObjConfig) (h : cfg.pBlock = 0) (length ly : ℕ) (units : Option (List Span))
    (coin pick : ℝ) (hc : 0 ≤ coin) : blockCutOf cfg length ly units coin pick = none := by
  simp [blockCutOf, h, not_lt.mpr hc]

/-! ## 4. A6 (R14): coupled mask bits -/

/-- A6's bits: each position reads the uniform at its merged unit's representative (`coupled_unit_index`, a
union–find over spans and `couple_of`; here the representative map is an input).
src: scmd/model/noise.py:417-513 (`corrupt_coupled`) -/
def coupledMaskBits {L : ℕ} (t : ℝ) (rep : Fin L → Fin L) (u : Fin L → ℝ) : Fin L → Bool :=
  fun i => decide (u (rep i) < maskProb t)

/-- **D6 by construction**: a use and its declaration (same representative) are masked together. -/
theorem coupledMaskBits_shared {L : ℕ} (t : ℝ) (rep : Fin L → Fin L) (u : Fin L → ℝ) (i j : Fin L)
    (h : rep i = rep j) : coupledMaskBits t rep u i = coupledMaskBits t rep u j := by
  simp [coupledMaskBits, h]

/-- A6's objective: `MdlmObjective`'s fold at `base`, `inv_t`, no block, no auxiliary, with A0's two knobs. The
network is A6's decoder over `[V_out | K | Lt | Ly | 4]` (`scmd.model.dv`), which `ScmdReal/Arch.lean` does NOT
model: a `Denoiser` over that column space is a parameter. src: scmd/model/objective.py:969-1000 -/
def dvCfg (eosTerminator : Bool) (padW : ℝ) : ObjConfig :=
  { padW := padW, padNorm := .base, eosTerminator := eosTerminator }

/-- A0's knobs on A6 (`configs/pilot40m-v6-dv.toml` inherits `eos_terminator = true`, `pad_weight = 0.1`). -/
theorem dvCfg_gen1 : dvCfg true (1 / 10) = gen1 := rfl

/-! ## 5. A4: the tree objective (`TreeMdlmObjective`) -/

/-- One tree row: a denoiser over the node canvas (`decode_tree`; its `support` is the D10 legality mask at each
slot), the canvas, the gold (`target_id`, `none` for `−1`) and the collate's per-position weight (the frontier
policy's, D14). The weights and the canvas state are the collate's draw (`canvas.state_rng(seed, epoch, i)`),
inputs here. src: scmd/model/tree_objective.py:116-168, 192-222 -/
structure TreeRow (L n : ℕ) where
  net : Denoiser L n
  canvas : Fin L → Fin n
  gold : Fin L → Option (Fin n)
  w : Fin L → ℝ

/-- The row's contract (`_scored`'s refusals): scored ⇔ a gold and a positive weight; a scored position is a hole;
the gold is legal (`illegal_gold = "raise"`, training). src: scmd/model/tree_objective.py:129-157, 197-205 -/
def TreeRow.Lawful {L n : ℕ} (mask : Fin n) (r : TreeRow L n) : Prop :=
  ∀ i, (0 < r.w i ↔ r.gold i ≠ none) ∧ (0 < r.w i → r.canvas i = mask) ∧
    ∀ g, r.gold i = some g → r.net.support i g = true

/-- `loss_sum = Σ_{w > 0} w · CE`. src: scmd/model/tree_objective.py:139-158, 220-222 -/
def treeNum {L n : ℕ} (r : TreeRow L n) (dflt : Fin n) : ℝ :=
  ∑ i, if 0 < r.w i then r.w i * crossEntropyOn (r.net.support i) (r.net.logits r.canvas i) ((r.gold i).getD dflt)
    else 0

/-- `denom = Σ_{w > 0} w`. -/
def treeDen {L n : ℕ} (r : TreeRow L n) : ℝ := ∑ i, if 0 < r.w i then r.w i else 0

theorem treeNum_nonneg {L n : ℕ} (r : TreeRow L n) (dflt : Fin n) : 0 ≤ treeNum r dflt := by
  unfold treeNum
  refine Finset.sum_nonneg fun i _ => ?_
  split_ifs with h
  · exact mul_nonneg h.le (crossEntropyOn_nonneg _ _ _)
  · exact le_refl 0

theorem treeDen_nonneg {L n : ℕ} (r : TreeRow L n) : 0 ≤ treeDen r := by
  unfold treeDen
  exact Finset.sum_nonneg fun i _ => by split_ifs with h <;> [exact h.le; exact le_refl 0]

/-! ## 6. The objective registry -/

/-- Every objective `run._objective_for` can build: `MdlmObjective` (A0/A1/A2/… at an `ObjConfig`), `ArObjective`
(A5), A4's `TreeMdlmObjective`/`TreeArObjective` (built by the tree source, `scmd.train.tree`) and A6's
`DvObjective`. src: scmd/train/run.py:3262-3291, 3294-3315 -/
inductive ObjectiveKind
  | mdlm (cfg : ObjConfig)
  | ar (sc : ArScoring)
  | treeMdlm
  | treeAr
  | dv (eosTerminator : Bool) (padW : ℝ)

/-- The gen-1 pilot's objective. -/
def ObjectiveKind.gen1 : ObjectiveKind := .mdlm Objective.gen1

end ScmdReal.Objective
