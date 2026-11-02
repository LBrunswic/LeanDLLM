import Mathlib
import Scmd.Tree.Budget

/-!
# #27′ — the corrected budget claim: FALSE without well-formedness, PROVED with it

**1. `BudgetSoundInvClaim` (the round-7 restatement, `Scmd/Tree/Budget.lean`) is still false as stated**
(`budgetSoundInv_false`). It adds the LB invariant and `TablesReachMin`, but quantifies over rows whose per-node
arrays need not have one entry per node. `Row.commit` reveals `v` with `revealed.set v true`, which does NOTHING when
`revealed` is shorter than `cons` (`List.set` past the end); `v` then stays an open hole after its commit, the
invariant's sum keeps its `hole_min`, while `LB` drops by `hole_min − 1`. Witness: a grammar whose root slot needs
`hole_min = 2` (one constructor with one leaf child), consistent tables that reach it, the root row with
`revealed = []` and `lb = ln = 2`; a legal token leaf at the root commits to `lb = 1` with the root still open
(sum 2). Every other hypothesis holds (`wx_fixed`, `wx_reach`, `wx_inv`, `wx_available`, `wx_legal`).

**2. With the row well-formed (`Row.Wf`: `revealed` and `slot` have one entry per node) it is a theorem**
(`budgetSoundWf`): every available hole has a legal choice, and every legal choice — at ANY fuel — commits to a row
with `LB ≤ ln`, the LB invariant, and `Wf` again. `Row.root` is well-formed (`Row.root_wf`) and satisfies the
invariant (`Row.root_lbInv`), so inductively a draw's `illegal` and `canvas_overflow` counters are 0
(`tree_sample.py:37-48, 105-110`). The argument (`tree_sample.py:279-343, 405-435, 522-539`):

* `LB ≥ Σ_{open} hole_min ≥ hole_min[slot v]` and `LB ≤ ln < INF`, so `room = ln − LB + hole_min[slot v]` is finite
  and at least `hole_min[slot v]`: `TablesReachMin` and the budget mask's monotonicity in the room give a legal
  choice;
* a legal constructor `c` has `cons_min[s, c] ≤ room < INF`, hence (the fixed point) `c` is allowed and its
  `cons_min` is the UNSATURATED `1 + Σ` over `expand(c, s)`; `_open` adds `Σ (1 + _open) over auto children +
  Σ hole_min over new holes`, bounded by that sum at any fuel (`openNode_bound`), so `LB′ ≤ LB − hole_min + cons_min
  ≤ ln`; the new holes are exactly what `_open` adds `hole_min` for, so the invariant's sum grows by at most `add`
  (`openNode_sum`);
* a leaf needs `room ≥ 1`, i.e. `LB − (hole_min − 1) ≤ ln`.

`BudgetSoundWfClaim` is the corrected statement; it should replace `BudgetSoundInvClaim` on the A4 lane (`ScmdReal.Tree.laneClaims`),
closed by `budgetSoundWf`, with `BudgetSoundInvClaim` moved to the refuted register (refuted by `budgetSoundInv_false`).
-/

namespace Scmd.Tree.Sampler

open Scmd.Tree

/-- **The rows the sampler grows are well-formed**: `revealed` and `slot` carry one entry per node (`cons`). Every
row `Row.root` starts and `Row.commit` reaches is (`Row.root_wf`, `budgetSoundWf`); the budget claim needs it. -/
def Row.Wf (r : Row) : Prop := r.t.revealed.length = r.t.n ∧ r.t.slot.length = r.t.n

theorem Row.root_wf (rootSlot : Nat) (holeMin : Nat → Nat) (seed draw : Nat) :
    (Row.root rootSlot holeMin seed draw).Wf := by
  simp [Row.Wf, Row.root, PartialTree.n]

/-- **#27′ corrected — the budget claim over well-formed rows.** As `BudgetSoundInvClaim`, plus `r.Wf` as a
hypothesis and as a conclusion (so the induction from `Row.root` goes through), and at every fuel. -/
def BudgetSoundWfClaim (G : Grammar) (holeMin : Nat → Nat) (cmin : Nat → Nat → Nat) (ln : Nat) : Prop :=
  MinSizesFixed G holeMin cmin → ln < inf →
    ∀ (lay : TreeLayout) (k : Nat) (T : LegalTables) (realSlot : Nat → Bool) (r : Row) (v : Nat),
      TablesReachMin T lay k realSlot cmin holeMin → r.Wf → r.LbInv holeMin → r.lb ≤ ln → v ∈ r.t.available →
      (∃ o, (holeMask T lay k realSlot cmin (r.t.slot.getD v 0) (room ln r.lb (holeMin (r.t.slot.getD v 0)))).getD o
          false = true) ∧
      ∀ o, (holeMask T lay k realSlot cmin (r.t.slot.getD v 0) (room ln r.lb (holeMin (r.t.slot.getD v 0)))).getD o
          false = true → ∀ selfId fuel,
        (r.commit G holeMin lay k selfId v o fuel).lb ≤ ln ∧
        (r.commit G holeMin lay k selfId v o fuel).LbInv holeMin ∧
        (r.commit G holeMin lay k selfId v o fuel).Wf

end Scmd.Tree.Sampler

namespace Scmd.Tree.Sampler.Proofs

open Scmd.Tree Scmd.Tree.Sampler

/-! ## 1. The counterexample to `BudgetSoundInvClaim` -/

/-- Slot 0 allows constructor 0, which opens one leaf hole at slot 1; slot 1 allows a leaf. -/
def wxG : Grammar :=
  { nSlots := 2, nCons := 1,
    allowedCons := fun s => if s = 0 then [0] else [],
    leafLegal := fun s => s == 1,
    expand := fun c s => if c = 0 ∧ s = 0 then [{ slot := 1 }] else [] }

def wxHoleMin (s : Nat) : Nat := if s = 0 then 2 else if s = 1 then 1 else inf

def wxCmin (s c : Nat) : Nat := if s = 0 ∧ c = 0 then 2 else inf

theorem wx_fixed : MinSizesFixed wxG wxHoleMin wxCmin := by
  refine ⟨fun s c => ?_, fun s => ?_⟩
  · unfold consCost wxG wxCmin
    by_cases hs : s = 0
    · subst hs
      by_cases hc : c = 0
      · subst hc; decide
      · simp [hc]
    · simp [hs]
  · unfold holeCost wxG wxHoleMin wxCmin
    by_cases hs : s = 0
    · subst hs; decide
    · by_cases h1 : s = 1
      · subst h1; decide
      · simp [hs, h1]

/-- One vocabulary id (token-class), one constructor. -/
def wxLay : TreeLayout := { vocabSize := 1, nCore := 0, kMax := 0, H := 0, nCons := 1 }

/-- Tables: slot 0 allows constructor 0, a token leaf at both slots, the one vocabulary id token-class. -/
def wxT : LegalTables :=
  { allowedCons := [[0], []], allowedLeaf := [[leafToken], [leafToken]], tokenClass := [true],
    constClass := [false] }

/-- The tables reach the least completion at every finite slot. -/
theorem wx_reach : TablesReachMin wxT wxLay 0 (fun _ => false) wxCmin wxHoleMin := by
  intro s hs
  by_cases h0 : s = 0
  · subst h0; exact ⟨0, by decide⟩
  · by_cases h1 : s = 1
    · subst h1; exact ⟨0, by decide⟩
    · simp [wxHoleMin, h0, h1] at hs

/-- The root row with an EMPTY `revealed` array (not well-formed): `lb = hole_min[0] = 2`. -/
def wxRow : Row := { (Row.root 0 wxHoleMin 0 0) with t := { (Row.root 0 wxHoleMin 0 0).t with revealed := [] } }

theorem wx_inv : wxRow.LbInv wxHoleMin := by unfold Row.LbInv; decide

theorem wx_available : 0 ∈ wxRow.t.available := by decide

theorem wx_not_wf : ¬ wxRow.Wf := by unfold Row.Wf; decide

/-- The token leaf (output 0) is legal at the root (room `2 − 2 + 2 = 2 ≥ 1`). -/
theorem wx_legal :
    (holeMask wxT wxLay 0 (fun _ => false) wxCmin (wxRow.t.slot.getD 0 0)
      (room 2 wxRow.lb (wxHoleMin (wxRow.t.slot.getD 0 0)))).getD 0 false = true := by decide

/-- … and its commit breaks the invariant: `lb = 1`, the root still open (`set` past the end of `revealed`). -/
theorem wx_breaks : ¬ (wxRow.commit wxG wxHoleMin wxLay 0 0 0 0 (wxRow.t.n + 2 + 1)).LbInv wxHoleMin := by
  unfold Row.LbInv; decide

/-- **`BudgetSoundInvClaim` is false as stated** (without well-formedness). -/
theorem budgetSoundInv_false : ¬ BudgetSoundInvClaim wxG wxHoleMin wxCmin 2 := by
  intro h
  have h2 := (h wx_fixed (by decide) wxLay 0 wxT (fun _ => false) wxRow 0 wx_reach wx_inv (by decide)
    wx_available).2 0 wx_legal 0
  exact wx_breaks h2.2


/-! ## 2. Over well-formed rows: the proof -/

/-- The per-tree well-formedness the proof carries through `addNode`/`openNode`. -/
def TWf (t : PartialTree) : Prop := t.revealed.length = t.n ∧ t.slot.length = t.n

/-- The LB invariant's sum, over node indices. -/
def openSum (hm : Nat → Nat) (t : PartialTree) : Nat :=
  ((List.range t.n).map fun x => if t.rev x then 0 else hm (t.slot.getD x 0)).sum

theorem foldl_add_eq (l : List Nat) (a : Nat) : l.foldl (· + ·) a = a + l.sum := by
  induction l generalizing a with
  | nil => simp
  | cons x xs ih => simp [List.foldl, ih, Nat.add_assoc]

theorem sum_map_filter (l : List Nat) (p : Nat → Bool) (f : Nat → Nat) :
    ((l.filter p).map f).sum = (l.map fun x => if p x then f x else 0).sum := by
  induction l with
  | nil => rfl
  | cons x xs ih => by_cases h : p x <;> simp [h, ih]

theorem lbInv_iff (hm : Nat → Nat) (r : Row) : r.LbInv hm ↔ openSum hm r.t ≤ r.lb := by
  unfold Row.LbInv Row.openHoles openSum
  rw [foldl_add_eq, Nat.zero_add, sum_map_filter]
  have : ((List.range r.t.n).map fun x => if (!r.t.rev x) = true then hm (r.t.slot.getD x 0) else 0) =
      (List.range r.t.n).map fun x => if r.t.rev x = true then 0 else hm (r.t.slot.getD x 0) := by
    apply List.map_congr_left; intro x _; cases r.t.rev x <;> rfl
  rw [this]

theorem sum_range_congr {n : Nat} {f g : Nat → Nat} (h : ∀ x < n, f x = g x) :
    ((List.range n).map f).sum = ((List.range n).map g).sum := by
  congr 1; apply List.map_congr_left; intro x hx; exact h x (List.mem_range.mp hx)

theorem sum_range_succ' (n : Nat) (f : Nat → Nat) :
    ((List.range (n + 1)).map f).sum = ((List.range n).map f).sum + f n := by
  simp [List.range_succ]

theorem sum_range_update {n v d : Nat} {f g : Nat → Nat} (hv : v < n) (h : ∀ x < n, x ≠ v → f x = g x)
    (hvd : f v = g v + d) : ((List.range n).map f).sum = ((List.range n).map g).sum + d := by
  induction n with
  | zero => omega
  | succ n ih =>
    rw [sum_range_succ', sum_range_succ']
    by_cases hn : v = n
    · subst hn
      rw [sum_range_congr (fun x hx => h x (by omega) (by omega))]
      omega
    · rw [ih (by omega) (fun x hx hne => h x (by omega) hne), h n (by omega) (Ne.symm hn)]
      omega

theorem le_sum_range {n v : Nat} (f : Nat → Nat) (hv : v < n) : f v ≤ ((List.range n).map f).sum :=
  List.le_sum_of_mem (List.mem_map_of_mem (List.mem_range.mpr hv))

/-! ### The tree operations -/

theorem getD_append_lt {α : Type} (l m : List α) (d : α) {x : Nat} (h : x < l.length) :
    (l ++ m).getD x d = l.getD x d := by
  simp [List.getD_eq_getElem?_getD, List.getElem?_append_left h]

theorem getD_append_len {α : Type} (l : List α) (a d : α) : (l ++ [a]).getD l.length d = a := by
  simp [List.getD_eq_getElem?_getD]

theorem addNode_n (t : PartialTree) (p j sl : Nat) (af au : Int) : (addNode t p j sl af au).n = t.n + 1 := by
  simp [addNode, PartialTree.n]

theorem addNode_wf {t : PartialTree} (h : TWf t) (p j sl : Nat) (af au : Int) : TWf (addNode t p j sl af au) := by
  obtain ⟨h1, h2⟩ := h
  refine ⟨?_, ?_⟩ <;> simp [addNode, PartialTree.n] at h1 h2 ⊢ <;> omega

theorem addNode_rev_lt {t : PartialTree} (h : TWf t) (p j sl : Nat) (af au : Int) {x : Nat} (hx : x < t.n) :
    (addNode t p j sl af au).rev x = t.rev x := by
  simp only [PartialTree.rev, addNode]
  exact getD_append_lt _ _ _ (by rw [h.1]; exact hx)

theorem addNode_slot_lt {t : PartialTree} (h : TWf t) (p j sl : Nat) (af au : Int) {x : Nat} (hx : x < t.n) :
    (addNode t p j sl af au).slot.getD x 0 = t.slot.getD x 0 := by
  simp only [addNode]
  exact getD_append_lt _ _ _ (by rw [h.2]; exact hx)

theorem addNode_rev_new {t : PartialTree} (h : TWf t) (p j sl : Nat) (af au : Int) :
    (addNode t p j sl af au).rev t.n = decide (0 ≤ au) := by
  simp only [PartialTree.rev, addNode]
  rw [← h.1]; exact getD_append_len _ _ _

theorem addNode_slot_new {t : PartialTree} (h : TWf t) (p j sl : Nat) (af au : Int) :
    (addNode t p j sl af au).slot.getD t.n 0 = sl := by
  simp only [addNode]
  rw [← h.2]; exact getD_append_len _ _ _

theorem addNode_cons_new (t : PartialTree) (p j sl : Nat) (af au : Int) (ha : 0 ≤ au) :
    (addNode t p j sl af au).cons.getD t.n (-1) = au := by
  simp only [addNode, PartialTree.n, ha, decide_true, ite_true]
  exact getD_append_len _ _ _

theorem addNode_openSum (hm : Nat → Nat) {t : PartialTree} (h : TWf t) (p j sl : Nat) (af au : Int) :
    openSum hm (addNode t p j sl af au) = openSum hm t + (if 0 ≤ au then 0 else hm sl) := by
  unfold openSum
  rw [addNode_n, sum_range_succ', addNode_rev_new h, addNode_slot_new h]
  congr 1
  · exact sum_range_congr fun x hx => by rw [addNode_rev_lt h _ _ _ _ _ hx, addNode_slot_lt h _ _ _ _ _ hx]
  · by_cases ha : 0 ≤ au <;> simp [ha]


/-! ### `_open`, unfolded -/

/-- `_open`'s per-child step, named. -/
def stepF (G : Grammar) (hm : Nat → Nat) (f v : Nat) (acc : PartialTree × Nat × Int × Nat) (cs : ChildSpec) :
    PartialTree × Nat × Int × Nat :=
  if 0 ≤ cs.auto then
    ((openNode G hm f (addNode acc.1 v acc.2.2.2 cs.slot (if cs.chained then acc.2.2.1 else -1) cs.auto) acc.1.n).1,
     acc.2.1 + 1 + (openNode G hm f
        (addNode acc.1 v acc.2.2.2 cs.slot (if cs.chained then acc.2.2.1 else -1) cs.auto) acc.1.n).2,
     (acc.1.n : Int), acc.2.2.2 + 1)
  else (addNode acc.1 v acc.2.2.2 cs.slot (if cs.chained then acc.2.2.1 else -1) cs.auto, acc.2.1 + hm cs.slot,
    (acc.1.n : Int), acc.2.2.2 + 1)

theorem openNode_succ (G : Grammar) (hm : Nat → Nat) (f : Nat) (t : PartialTree) (v : Nat) :
    openNode G hm (f + 1) t v =
      (((G.expand (t.cons.getD v (-1)).toNat (t.slot.getD v 0)).foldl (stepF G hm f v) (t, 0, -1, 0)).1,
       ((G.expand (t.cons.getD v (-1)).toNat (t.slot.getD v 0)).foldl (stepF G hm f v) (t, 0, -1, 0)).2.1) := by
  rfl


/-! ### `cons_min`'s saturating sum -/

theorem addInf_of_ge {a b : Nat} (h : inf ≤ a) : addInf a b = inf := by
  unfold addInf; split <;> omega

theorem foldl_addInf_ge (g : ChildSpec → Nat) : ∀ (l : List ChildSpec) (a : Nat), inf ≤ a →
    inf ≤ l.foldl (fun tot cs => addInf tot (g cs)) a
  | [], _, h => h
  | x :: xs, a, h => by
    simp only [List.foldl_cons]
    exact foldl_addInf_ge g xs _ (by rw [addInf_of_ge h])

/-- **An unsaturated `cons_min` is the plain sum**, and every term of it is finite. -/
theorem foldl_addInf_lt (g : ChildSpec → Nat) : ∀ (l : List ChildSpec) (a : Nat),
    l.foldl (fun tot cs => addInf tot (g cs)) a < inf →
      a + (l.map g).sum = l.foldl (fun tot cs => addInf tot (g cs)) a ∧ ∀ cs ∈ l, g cs < inf
  | [], a, _ => by simp
  | x :: xs, a, h => by
    simp only [List.foldl_cons] at h ⊢
    by_cases hx : inf ≤ a + g x
    · have e : addInf a (g x) = inf := by unfold addInf; simp [hx]
      rw [e] at h
      exact absurd (foldl_addInf_ge g xs inf le_rfl) (by omega)
    · have e : addInf a (g x) = a + g x := by unfold addInf; simp [hx]
      rw [e] at h ⊢
      obtain ⟨h1, h2⟩ := foldl_addInf_lt g xs _ h
      refine ⟨by simp only [List.map_cons, List.sum_cons]; omega, ?_⟩
      intro cs hcs
      rcases List.mem_cons.mp hcs with rfl | hm
      · omega
      · exact h2 cs hm

/-- A child's term in `cons_min`: an auto child's `cons_min`, a hole's `hole_min`. -/
def term (hm : Nat → Nat) (cmin : Nat → Nat → Nat) (cs : ChildSpec) : Nat :=
  if 0 ≤ cs.auto then cmin cs.slot cs.auto.toNat else hm cs.slot

/-- A finite `cons_min` is an allowed constructor's `1 + Σ term`, every term finite. -/
theorem consCost_lt (G : Grammar) (hm : Nat → Nat) (cmin : Nat → Nat → Nat) (s c : Nat)
    (h : consCost G hm cmin s c < inf) :
    1 + ((G.expand c s).map (term hm cmin)).sum = consCost G hm cmin s c ∧
      ∀ cs ∈ G.expand c s, term hm cmin cs < inf := by
  unfold consCost at h ⊢
  split at h
  · rename_i hc
    simp only [hc, ↓reduceIte]
    exact foldl_addInf_lt (term hm cmin) _ 1 h
  · omega

/-! ### `_open`'s two facts, at any fuel -/

/-- What `_open` guarantees from a well-formed tree: a well-formed tree, no node lost, the invariant's sum grown by at
most what it adds to `LB`, and — at a node whose `cons_min` is finite — an addition of at most `cons_min − 1`. -/
def OpenSpec (G : Grammar) (hm : Nat → Nat) (cmin : Nat → Nat → Nat) (t : PartialTree) (v : Nat)
    (r : PartialTree × Nat) : Prop :=
  TWf r.1 ∧ t.n ≤ r.1.n ∧ openSum hm r.1 ≤ openSum hm t + r.2 ∧
    (consCost G hm cmin (t.slot.getD v 0) (t.cons.getD v (-1)).toNat < inf →
      r.2 + 1 ≤ consCost G hm cmin (t.slot.getD v 0) (t.cons.getD v (-1)).toNat)

theorem fold_spec (G : Grammar) (hm : Nat → Nat) (cmin : Nat → Nat → Nat) (hfix : MinSizesFixed G hm cmin)
    (f v : Nat) (IH : ∀ t w, TWf t → OpenSpec G hm cmin t w (openNode G hm f t w)) :
    ∀ (l : List ChildSpec) (acc : PartialTree × Nat × Int × Nat), TWf acc.1 →
      TWf (l.foldl (stepF G hm f v) acc).1 ∧ acc.1.n ≤ (l.foldl (stepF G hm f v) acc).1.n ∧
      openSum hm (l.foldl (stepF G hm f v) acc).1 + acc.2.1 ≤
        openSum hm acc.1 + (l.foldl (stepF G hm f v) acc).2.1 ∧
      ((∀ cs ∈ l, term hm cmin cs < inf) →
        (l.foldl (stepF G hm f v) acc).2.1 ≤ acc.2.1 + (l.map (term hm cmin)).sum)
  | [], acc, h => by simp [h]
  | cs :: rest, acc, h => by
    -- the step's own facts
    have hstep : TWf (stepF G hm f v acc cs).1 ∧ acc.1.n ≤ (stepF G hm f v acc cs).1.n ∧
        openSum hm (stepF G hm f v acc cs).1 + acc.2.1 ≤ openSum hm acc.1 + (stepF G hm f v acc cs).2.1 ∧
        (term hm cmin cs < inf → (stepF G hm f v acc cs).2.1 ≤ acc.2.1 + term hm cmin cs) := by
      have h1 := addNode_wf h v acc.2.2.2 cs.slot (if cs.chained then acc.2.2.1 else -1) cs.auto
      have hn := addNode_n acc.1 v acc.2.2.2 cs.slot (if cs.chained then acc.2.2.1 else -1) cs.auto
      have hs := addNode_openSum hm h v acc.2.2.2 cs.slot (if cs.chained then acc.2.2.1 else -1) cs.auto
      by_cases ha : 0 ≤ cs.auto
      · obtain ⟨o1, o2, o3, o4⟩ := IH _ acc.1.n h1
        rw [addNode_slot_new h, addNode_cons_new _ _ _ _ _ _ ha] at o4
        simp only [stepF, ha, ↓reduceIte]
        simp only [ha, ↓reduceIte, Nat.add_zero] at hs
        refine ⟨o1, by omega, by omega, fun ht => ?_⟩
        have hc : term hm cmin cs = consCost G hm cmin cs.slot cs.auto.toNat := by
          simp only [term, ha, ↓reduceIte]; exact hfix.1 _ _
        have := o4 (by omega)
        omega
      · simp only [stepF, ha, ↓reduceIte]
        simp only [ha, ↓reduceIte] at hs
        refine ⟨h1, by omega, by omega, fun _ => ?_⟩
        simp [term, ha]
    obtain ⟨s1, s2, s3, s4⟩ := hstep
    obtain ⟨r1, r2, r3, r4⟩ := fold_spec G hm cmin hfix f v IH rest (stepF G hm f v acc cs) s1
    simp only [List.foldl_cons, List.map_cons, List.sum_cons]
    refine ⟨r1, by omega, by omega, fun hall => ?_⟩
    have := s4 (hall cs (List.mem_cons_self ..))
    have := r4 (fun c hc => hall c (List.mem_cons_of_mem _ hc))
    omega

theorem openNode_spec (G : Grammar) (hm : Nat → Nat) (cmin : Nat → Nat → Nat) (hfix : MinSizesFixed G hm cmin) :
    ∀ (f : Nat) (t : PartialTree) (v : Nat), TWf t → OpenSpec G hm cmin t v (openNode G hm f t v)
  | 0, t, v, h => by
    refine ⟨h, le_rfl, by simp [openNode], fun hc => ?_⟩
    have := (consCost_lt G hm cmin _ _ hc).1
    simp only [openNode]
    omega
  | f + 1, t, v, h => by
    rw [openNode_succ]
    obtain ⟨r1, r2, r3, r4⟩ := fold_spec G hm cmin hfix f v (openNode_spec G hm cmin hfix f)
      (G.expand (t.cons.getD v (-1)).toNat (t.slot.getD v 0)) (t, 0, -1, 0) h
    refine ⟨r1, r2, by simpa using r3, fun hc => ?_⟩
    obtain ⟨c1, c2⟩ := consCost_lt G hm cmin _ _ hc
    have := r4 c2
    simp only at this ⊢
    omega


/-! ### The mask -/

theorem holeMask_budget {T : LegalTables} {lay : TreeLayout} {k : Nat} {realSlot : Nat → Bool}
    {cmin : Nat → Nat → Nat} {slot : Nat} {r : Int} {o : Nat}
    (h : (holeMask T lay k realSlot cmin slot r).getD o false = true) : budgetLegal lay k cmin slot r o = true := by
  simp only [holeMask, List.getD_eq_getElem?_getD, List.getElem?_mapIdx] at h
  cases hx : (legalMask T lay k slot)[o]? with
  | none => simp [hx] at h
  | some b =>
    simp only [hx, Option.map_some, Option.getD_some, Bool.and_eq_true] at h
    exact h.2

/-- **The budget mask is monotone in the room.** -/
theorem holeMask_mono {T : LegalTables} {lay : TreeLayout} {k : Nat} {realSlot : Nat → Bool}
    {cmin : Nat → Nat → Nat} {slot : Nat} {r1 r2 : Int} (hr : r1 ≤ r2) {o : Nat}
    (h : (holeMask T lay k realSlot cmin slot r1).getD o false = true) :
    (holeMask T lay k realSlot cmin slot r2).getD o false = true := by
  simp only [holeMask, List.getD_eq_getElem?_getD, List.getElem?_mapIdx] at h ⊢
  cases hx : (legalMask T lay k slot)[o]? with
  | none => simp [hx] at h
  | some b =>
    simp only [hx, Option.map_some, Option.getD_some, Bool.and_eq_true] at h ⊢
    obtain ⟨h1, h2⟩ := h
    refine ⟨h1, ?_⟩
    unfold budgetLegal at h2 ⊢
    by_cases hb : lay.vOut + k ≤ o
    · simp only [hb, ↓reduceIte, decide_eq_true_eq] at h2 ⊢; omega
    · simp only [hb, ↓reduceIte, decide_eq_true_eq] at h2 ⊢; omega

/-! ### The commit -/

/-- `revealed.set v true` at an open in-range `v`: the sum loses exactly `hole_min[slot v]`. -/
theorem reveal_openSum (hm : Nat → Nat) {t : PartialTree} (h : TWf t) {v : Nat} (hv : v < t.n)
    (hr : t.rev v = false) :
    openSum hm { t with revealed := t.revealed.set v true } + hm (t.slot.getD v 0) = openSum hm t := by
  unfold openSum
  have hn : ({ t with revealed := t.revealed.set v true } : PartialTree).n = t.n := rfl
  rw [hn]
  symm
  apply sum_range_update hv
  · intro x _ hx
    simp only [PartialTree.rev, List.getD_eq_getElem?_getD, List.getElem?_set_ne (Ne.symm hx)]
  · have hv' : v < t.revealed.length := by rw [h.1]; exact hv
    have hr' : t.revealed[v]?.getD false = false := by
      simpa [PartialTree.rev, List.getD_eq_getElem?_getD] using hr
    simp [PartialTree.rev, List.getD_eq_getElem?_getD, List.getElem?_set_self hv', hr']

theorem reveal_wf {t : PartialTree} (h : TWf t) (v : Nat) : TWf { t with revealed := t.revealed.set v true } := by
  obtain ⟨h1, h2⟩ := h
  exact ⟨by simpa [PartialTree.n] using h1, by simpa [PartialTree.n] using h2⟩

/-- The invariant's sum reads only `n`, `revealed` and `slot`. -/
theorem openSum_congr (hm : Nat → Nat) {t t' : PartialTree} (hn : t.n = t'.n) (hr : t.revealed = t'.revealed)
    (hs : t.slot = t'.slot) : openSum hm t = openSum hm t' := by
  unfold openSum PartialTree.rev
  rw [hn, hr, hs]

/-- Rewriting the per-node values of `cons`, `leafVal`, `leafKind` touches neither `revealed`, `slot` nor `n`. -/
theorem setCons_n (t : PartialTree) (v : Nat) (c : Int) : ({ t with cons := t.cons.set v c } : PartialTree).n = t.n := by
  simp [PartialTree.n]

theorem commit_cons (G : Grammar) (hm : Nat → Nat) (lay : TreeLayout) (k selfId : Nat) (r : Row) (v o fuel : Nat)
    (hb : lay.vOut + k ≤ o) :
    r.commit G hm lay k selfId v o fuel =
      { r with
        t := (openNode G hm fuel { r.t with revealed := r.t.revealed.set v true,
                                            cons := r.t.cons.set v ((o - (lay.vOut + k) : Nat) : Int) } v).1,
        lb := r.lb - (hm (r.t.slot.getD v 0) - 1) +
          (openNode G hm fuel { r.t with revealed := r.t.revealed.set v true,
                                         cons := r.t.cons.set v ((o - (lay.vOut + k) : Nat) : Int) } v).2 } := by
  simp only [Row.commit, hb, ↓reduceIte]

theorem commit_leaf (G : Grammar) (hm : Nat → Nat) (lay : TreeLayout) (k selfId : Nat) (r : Row) (v o fuel : Nat)
    (hb : ¬ lay.vOut + k ≤ o) :
    (r.commit G hm lay k selfId v o fuel).lb = r.lb - (hm (r.t.slot.getD v 0) - 1) ∧
      (r.commit G hm lay k selfId v o fuel).t.revealed = r.t.revealed.set v true ∧
      (r.commit G hm lay k selfId v o fuel).t.slot = r.t.slot ∧
      (r.commit G hm lay k selfId v o fuel).t.n = r.t.n := by
  simp [Row.commit, hb, PartialTree.n]

/-! ### The theorem -/

/-- **#27′ closed over well-formed rows.** -/
theorem budgetSoundWf (G : Grammar) (hm : Nat → Nat) (cmin : Nat → Nat → Nat) (ln : Nat) :
    BudgetSoundWfClaim G hm cmin ln := by
  intro hfix hln lay k T realSlot r v hreach hwf hinv hlb hv
  have hav := hv
  simp only [PartialTree.available, List.mem_filter, List.mem_range, Bool.and_eq_true, Bool.not_eq_true'] at hav
  have hvn : v < r.t.n := hav.1
  have hvrev : r.t.rev v = false := hav.2.1.1
  have hinv' := (lbInv_iff hm r).mp hinv
  have hvle : hm (r.t.slot.getD v 0) ≤ openSum hm r.t := by
    have := le_sum_range (fun x => if r.t.rev x then 0 else hm (r.t.slot.getD x 0)) hvn
    simpa [openSum, hvrev] using this
  have hmfin : hm (r.t.slot.getD v 0) < inf := by omega
  have h0 := reveal_openSum hm hwf hvn hvrev
  refine ⟨?_, ?_⟩
  · obtain ⟨o, ho⟩ := hreach _ hmfin
    exact ⟨o, holeMask_mono (by simp only [room]; omega) ho⟩
  · intro o ho selfId fuel
    have hbud := holeMask_budget ho
    unfold budgetLegal at hbud
    by_cases hb : lay.vOut + k ≤ o
    · -- a constructor `c`: `cons_min[s, c] ≤ room < INF`
      simp only [hb, ↓reduceIte, room] at hbud
      have hbud' := of_decide_eq_true hbud
      rw [commit_cons G hm lay k selfId r v o fuel hb]
      set t1 : PartialTree :=
        { r.t with revealed := r.t.revealed.set v true, cons := r.t.cons.set v ((o - (lay.vOut + k) : Nat) : Int) }
        with ht1
      have hw1 : TWf t1 := by
        obtain ⟨a1, a2⟩ := hwf
        exact ⟨by simpa [ht1, PartialTree.n] using a1, by simpa [ht1, PartialTree.n] using a2⟩
      have hsum1 : openSum hm t1 + hm (r.t.slot.getD v 0) = openSum hm r.t := by
        calc openSum hm t1 + hm (r.t.slot.getD v 0)
            = openSum hm { r.t with revealed := r.t.revealed.set v true } + hm (r.t.slot.getD v 0) := by
              congr 1
              exact openSum_congr hm (by simp [ht1, PartialTree.n]) rfl rfl
          _ = openSum hm r.t := h0
      have hslot1 : t1.slot.getD v 0 = r.t.slot.getD v 0 := rfl
      have hcons1 : (t1.cons.getD v (-1)).toNat = o - (lay.vOut + k) := by
        have hv' : v < r.t.cons.length := hvn
        simp [ht1, List.getD_eq_getElem?_getD, List.getElem?_set_self hv']
      obtain ⟨o1, o2, o3, o4⟩ := openNode_spec G hm cmin hfix fuel t1 v hw1
      have hc : cmin (r.t.slot.getD v 0) (o - (lay.vOut + k)) < inf := by omega
      have e : consCost G hm cmin (t1.slot.getD v 0) (t1.cons.getD v (-1)).toNat =
          cmin (r.t.slot.getD v 0) (o - (lay.vOut + k)) := by
        rw [hslot1, hcons1, ← hfix.1]
      have key : (openNode G hm fuel t1 v).2 + 1 ≤ cmin (r.t.slot.getD v 0) (o - (lay.vOut + k)) := by
        have := o4 (by rw [e]; exact hc)
        rwa [e] at this
      refine ⟨?_, ?_, ?_⟩
      · show r.lb - (hm (r.t.slot.getD v 0) - 1) + (openNode G hm fuel t1 v).2 ≤ ln
        omega
      · rw [lbInv_iff]
        show openSum hm (openNode G hm fuel t1 v).1 ≤ r.lb - (hm (r.t.slot.getD v 0) - 1) + (openNode G hm fuel t1 v).2
        omega
      · exact o1
    · -- a leaf: `room ≥ 1`
      simp only [hb, ↓reduceIte, room] at hbud
      have hbud' := of_decide_eq_true hbud
      obtain ⟨l1, l2, l3, l4⟩ := commit_leaf G hm lay k selfId r v o fuel hb
      have hs : openSum hm (r.commit G hm lay k selfId v o fuel).t + hm (r.t.slot.getD v 0) = openSum hm r.t := by
        rw [← h0]
        congr 1
        unfold openSum
        rw [l4]
        simp only [PartialTree.rev, l2, l3]
        rfl
      refine ⟨by rw [l1]; omega, ?_, ?_⟩
      · rw [lbInv_iff, l1]; omega
      · obtain ⟨a1, a2⟩ := hwf
        refine ⟨?_, ?_⟩
        · rw [l2, l4, List.length_set]; exact a1
        · rw [l3, l4]; exact a2

end Scmd.Tree.Sampler.Proofs
