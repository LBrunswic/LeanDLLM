import Mathlib
import Scmd.Tree

/-!
# #25 — the frontier estimator, reduced to two per-state invariants (progress; the claim stays OPEN)

`Scmd.Tree.EstimatorClaim` is the Rao–Blackwell identity `E_m E_{S_m}[Σ_{v∈A(S)} n·π(v|S)·ℓ_v] / n = Σ_v ℓ_v`. Its
ALGEBRA is proved here, for every policy and every loss, from two invariants of the states the policy can reach
(`EstInv`):

* `probs`: `π(·|S)` is defined, keyed by exactly `A(S)`, and sums to `1` while a decision remains;
* `reveal`: revealing an available hole removes exactly that one decision from the unrevealed ones.

`estimator_of_inv : (∀ reachable S, EstInv p S) → estimator e leafIds p ℓ = some (decisionSum e ℓ)` (for `e` whose
`auto` list has `n_nodes` entries, which `valid` implies: `valid_auto_length`).

What is NOT proved, and is why #25 stays open: that `EstInv` holds on every reachable state of a VALID gold tree.
Its pieces are (i) the auto invariant (an auto node is revealed with its parent, so `A(S)` holds decisions only);
(ii) deadlock-freedom (`A(S) ≠ []` while a decision remains, through the `after` chains and `rem`); (iii) for
`extension`, that `Π unit[a]/rem[parent a]` sums to 1 over `A(S)` (the first-element law of a uniform linear
extension); `frontier` and `preorder` sum to 1 as soon as (ii) holds. A random search (4,300 valid trees of 1–10
nodes, all three policies, `after` and `auto` dense) found NO counterexample to the claim.
-/

namespace Scmd.Tree.Proofs

open Scmd.Tree

/-- The unrevealed decisions of a state. -/
def decs (t : PartialTree) : List Nat := (List.range t.n).filter (fun v => !t.rev v && !t.isAuto v)

/-- The states reachable from `t0` by revealing available holes. -/
inductive Reach (t0 : PartialTree) : PartialTree → Prop
  | base : Reach t0 t0
  | step {t t' : PartialTree} {v : Nat} : Reach t0 t → v ∈ t.available → t.reveal v = some t' → Reach t0 t'

/-- The two per-state invariants the estimator's algebra needs. -/
structure EstInv (p : Policy) (t : PartialTree) : Prop where
  probs : ∃ ps, t.probs p = some ps ∧ ps.map Prod.fst = t.available ∧
    (0 < (decs t).length → (ps.map Prod.snd).sum = 1)
  reveal : ∀ v ∈ t.available, ∀ t', t.reveal v = some t' → (decs t).Perm (v :: decs t')

/-- The policy's probability list (`[]` where refused). -/
def psOf (p : Policy) (t : PartialTree) : List (Nat × Rat) := (t.probs p).getD []

/-- `expectAt`, totalised: refusals read as `[]`/the same state. -/
def E (p : Policy) (f : PartialTree → Rat) : Nat → PartialTree → Rat
  | 0, t => f t
  | m + 1, t => (psOf p t).foldl (fun acc vq =>
      if vq.2 = 0 then acc else acc + vq.2 * E p f m ((t.reveal vq.1).getD t)) 0

theorem foldlM_some {α β : Type} (F : β → α → Option β) (G : β → α → β) :
    ∀ (l : List α) (a : β), (∀ x ∈ l, ∀ acc, F acc x = some (G acc x)) → l.foldlM F a = some (l.foldl G a)
  | [], _, _ => rfl
  | x :: xs, a, h => by
    simp only [List.foldlM_cons, List.foldl_cons, h x (by simp) a, Option.bind_eq_bind, Option.bind_some]
    exact foldlM_some F G xs _ fun y hy acc => h y (by simp [hy]) acc

theorem foldl_add_eq {α : Type} (g : α → Rat) : ∀ (l : List α) (a : Rat),
    l.foldl (fun acc x => acc + g x) a = a + (l.map g).sum
  | [], a => by simp
  | x :: xs, a => by
    simp only [List.foldl_cons, List.map_cons, List.sum_cons, foldl_add_eq g xs]; ring

theorem reach_trans {t0 t : PartialTree} (h : Reach t0 t) {v : Nat} {t' : PartialTree}
    (hv : v ∈ t.available) (ht : t.reveal v = some t') : Reach t0 t' := Reach.step h hv ht

theorem reveal_some {t : PartialTree} {v : Nat} (hv : v ∈ t.available) : ∃ t', t.reveal v = some t' := by
  unfold PartialTree.reveal
  simp only [hv, ite_true]
  exact ⟨_, rfl⟩

/-- On reachable states `expectAt` is defined and is the totalised `E`. -/
theorem expectAt_eq_E (p : Policy) (f : PartialTree → Rat) {t0 : PartialTree}
    (hI : ∀ t, Reach t0 t → EstInv p t) : ∀ m t, Reach t0 t → expectAt p f m t = some (E p f m t)
  | 0, t, _ => rfl
  | m + 1, t, ht => by
    obtain ⟨ps, hps, hkeys, _⟩ := (hI t ht).probs
    have hmem : ∀ vq ∈ ps, vq.1 ∈ t.available := by
      intro vq hvq; rw [← hkeys]; exact List.mem_map_of_mem hvq
    simp only [expectAt, E, psOf, hps, Option.getD_some, Option.bind_eq_bind, Option.bind_some]
    refine foldlM_some _ _ ps 0 fun vq hvq acc => ?_
    by_cases hq : vq.2 = 0
    · simp [hq]
    · obtain ⟨t', ht'⟩ := reveal_some (hmem vq hvq)
      simp only [hq, ite_false, ht', Option.getD_some, Option.bind_some,
        expectAt_eq_E p f hI m t' (Reach.step ht (hmem vq hvq) ht')]
      rfl

/-- One step of `E`, as a sum over the policy's list. -/
theorem E_succ (p : Policy) (f : PartialTree → Rat) (m : Nat) (t : PartialTree) :
    E p f (m + 1) t = ((psOf p t).map (fun vq => vq.2 * E p f m ((t.reveal vq.1).getD t))).sum := by
  simp only [E]
  have : ∀ acc : Rat, ∀ vq : Nat × Rat, (if vq.2 = 0 then acc else acc + vq.2 * E p f m ((t.reveal vq.1).getD t)) =
      acc + vq.2 * E p f m ((t.reveal vq.1).getD t) := by
    intro acc vq; split_ifs with h <;> simp [h]
  simp only [this]
  rw [foldl_add_eq, zero_add]

theorem sum_range_list_swap {α : Type} (l : List α) (r : Nat) (F : Nat → α → Rat) :
    (∑ m ∈ Finset.range r, (l.map (F m)).sum) = (l.map (fun x => ∑ m ∈ Finset.range r, F m x)).sum := by
  induction l with
  | nil => simp
  | cons x xs ih => simp only [List.map_cons, List.sum_cons, Finset.sum_add_distrib, ih]

theorem sum_mul_sub (ℓ : Nat → Rat) (ps : List (Nat × Rat)) (A : Rat) :
    (ps.map (fun vq => vq.2 * (A - ℓ vq.1))).sum = A * (ps.map Prod.snd).sum - (ps.map (fun vq => vq.2 * ℓ vq.1)).sum := by
  induction ps with
  | nil => simp
  | cons x xs ih => simp only [List.map_cons, List.sum_cons, ih]; ring

theorem sum_scaled (ℓ : Nat → Rat) (c : Rat) (ps : List (Nat × Rat)) :
    ((ps.map (fun vq : Nat × Rat => (vq.1, c * vq.2))).map (fun vw : Nat × Rat => vw.2 * ℓ vw.1)).sum =
      c * (ps.map (fun vq => vq.2 * ℓ vq.1)).sum := by
  induction ps with
  | nil => simp
  | cons x xs ih => simp only [List.map_cons, List.sum_cons, ih]; ring

theorem list_sum_range (f : Nat → Rat) : ∀ n, ((List.range n).map f).sum = ∑ i ∈ Finset.range n, f i
  | 0 => by simp
  | n + 1 => by rw [List.range_succ, List.map_append, List.sum_append, list_sum_range f n, Finset.sum_range_succ]; simp

/-- The policy-weighted expected next loss `Σ_{v∈A(S)} π(v|S) ℓ_v`. -/
def g (p : Policy) (ℓ : Nat → Rat) (t : PartialTree) : Rat := ((psOf p t).map (fun vq => vq.2 * ℓ vq.1)).sum

/-- **The Rao–Blackwell identity on `E`.** From a reachable state with `r` remaining decisions, the first `r`
expected next losses sum to the remaining decisions' losses. -/
theorem sum_E_eq (p : Policy) (ℓ : Nat → Rat) {t0 : PartialTree} (hI : ∀ t, Reach t0 t → EstInv p t) :
    ∀ r t, Reach t0 t → (decs t).length = r →
      ∑ m ∈ Finset.range r, E p (g p ℓ) m t = ((decs t).map ℓ).sum
  | 0, t, _, hr => by
    rw [List.length_eq_zero_iff] at hr
    simp [hr]
  | r + 1, t, ht, hr => by
    obtain ⟨ps, hps, hkeys, hsum⟩ := (hI t ht).probs
    have hsum1 := hsum (by omega)
    have hmem : ∀ vq ∈ ps, vq.1 ∈ t.available := by
      intro vq hvq; rw [← hkeys]; exact List.mem_map_of_mem hvq
    have hpsOf : psOf p t = ps := by simp [psOf, hps]
    rw [Finset.sum_range_succ']
    simp only [E_succ]
    rw [sum_range_list_swap]
    have hstep : ∀ vq ∈ psOf p t, (∑ m ∈ Finset.range r, vq.2 * E p (g p ℓ) m ((t.reveal vq.1).getD t)) =
        vq.2 * (((decs t).map ℓ).sum - ℓ vq.1) := by
      intro vq hvq
      rw [hpsOf] at hvq
      obtain ⟨t', ht'⟩ := reveal_some (hmem vq hvq)
      have hperm := (hI t ht).reveal vq.1 (hmem vq hvq) t' ht'
      have hlen : (decs t').length = r := by
        have := hperm.length_eq; simp only [List.length_cons] at this; omega
      rw [ht', Option.getD_some, ← Finset.mul_sum,
        sum_E_eq p ℓ hI r t' (Reach.step ht (hmem vq hvq) ht') hlen]
      have hs := (hperm.map ℓ).sum_eq
      simp only [List.map_cons, List.sum_cons] at hs
      rw [hs]; ring
    rw [List.map_congr_left hstep]
    simp only [E, g, hpsOf]
    rw [sum_mul_sub ℓ ps, hsum1]; ring

/-- The scorer's sum is `n` times `g` (the weights are `n · π`). -/
theorem scoredSum_eq (p : Policy) (n : Nat) (ℓ : Nat → Rat) (t : PartialTree) :
    scoredSum p n ℓ t = (n : Rat) * g p ℓ t := by
  unfold scoredSum g PartialTree.weights psOf
  cases t.probs p with
  | none => simp
  | some ps =>
    simp only [Option.map_some, Option.getD_some]
    rw [foldl_add_eq (fun vw : Nat × Rat => vw.2 * ℓ vw.1), zero_add]
    exact sum_scaled ℓ (n : Rat) ps

theorem E_mul (p : Policy) (c : Rat) (f : PartialTree → Rat) : ∀ m t, E p (fun s => c * f s) m t = c * E p f m t
  | 0, _ => rfl
  | m + 1, t => by
    rw [E_succ, E_succ]
    simp only [E_mul p c f m]
    induction psOf p t with
    | nil => simp
    | cons x xs ih => simp only [List.map_cons, List.sum_cons, ih]; ring

/-- `valid` gives `auto` its `n_nodes` entries. -/
theorem valid_auto_length {e : TreeExample} (h : e.valid = true) : e.auto.length = e.nNodes := by
  unfold TreeExample.valid at h
  simp only [Bool.and_eq_true, List.all_cons, List.all_nil, beq_iff_eq] at h
  exact h.1.1.1.1.1.2.2.2.2.2.2.1

theorem decs_fromExample (e : TreeExample) (leafIds : List Int) :
    decs (fromExample e leafIds) = (List.range e.nNodes).filter (fun v => !e.auto.getD v false) := by
  unfold decs
  have hn : (fromExample e leafIds).n = e.nNodes := rfl
  rw [hn]
  refine List.filter_congr fun v hv => ?_
  have hv' : v < e.nNodes := List.mem_range.1 hv
  simp [PartialTree.rev, PartialTree.isAuto, fromExample, List.getD_eq_getElem?_getD, hv']

theorem length_filter_range_getD (l : List Bool) :
    ((List.range l.length).filter (fun v => !l.getD v false)).length = (l.filter (fun a => !a)).length := by
  have : (List.range l.length).map (fun v => l.getD v false) = l := by
    apply List.ext_getElem (by simp)
    intro i h1 h2
    simp [List.getD_eq_getElem?_getD, List.getElem?_eq_getElem h2]
  conv_rhs => rw [← this]
  rw [List.filter_map, List.length_map]
  rfl

theorem foldl_add_map (ℓ : Nat → Rat) (l : List Nat) : l.foldl (fun a v => a + ℓ v) 0 = (l.map ℓ).sum := by
  rw [foldl_add_eq, zero_add]

/-- **#25, reduced.** Under the per-state invariants, the estimator is exact. -/
theorem estimator_of_inv (e : TreeExample) (leafIds : List Int) (p : Policy) (ℓ : Nat → Rat)
    (hauto : e.auto.length = e.nNodes)
    (hI : ∀ t, Reach (fromExample e leafIds) t → EstInv p t) :
    estimator e leafIds p ℓ = some (decisionSum e ℓ) := by
  set t0 := fromExample e leafIds with ht0
  have hR : (decs t0).length = e.nDecisions := by
    rw [decs_fromExample, ← hauto, length_filter_range_getD]; rfl
  have hD : ((decs t0).map ℓ).sum = decisionSum e ℓ := by
    rw [decs_fromExample, decisionSum, foldl_add_map]
  unfold estimator estimatorMixed
  simp only
  rw [foldlM_some _ (fun acc m => acc + E p (scoredSum p e.nDecisions ℓ) m t0 / e.nDecisions)
    (List.range e.nDecisions) 0 (fun m _ acc => by
      rw [expectAt_eq_E p _ hI m t0 Reach.base]; rfl)]
  congr 1
  rw [foldl_add_eq, zero_add, ← hD, ← sum_E_eq p ℓ hI e.nDecisions t0 Reach.base hR, list_sum_range]
  refine Finset.sum_congr rfl fun m hm => ?_
  have hn : (e.nDecisions : Rat) ≠ 0 := by
    have := Finset.mem_range.1 hm; exact_mod_cast (show e.nDecisions ≠ 0 by omega)
  have hf : scoredSum p e.nDecisions ℓ = fun s => (e.nDecisions : Rat) * g p ℓ s :=
    funext (scoredSum_eq p e.nDecisions ℓ)
  rw [hf, E_mul]
  field_simp

end Scmd.Tree.Proofs
