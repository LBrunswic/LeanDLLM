import Mathlib
import Scmd.Assembly

/-!
# #8 — `bucketedOrder` is a permutation of the epoch's index (`BucketedOrderPermClaim`)

The proof follows the definition: the rows are grouped by key over the DISTINCT keys (which partition the rows);
each group is cut into full chunks and a remainder, which together are the group again (`chunksOf_flatten`); the
full chunks are shuffled by a lawful `perm`, which permutes them (`shuffle_perm`). Neither `0 < mb` nor any property
of the keys beyond `index.length = keys.length` is used beyond what `Lawful` gives.
-/

namespace Scmd.Assembly.Proofs

open Scmd.Assembly
open scoped List

theorem filterMap_getElem?_range {α : Type} : ∀ xs : List α,
    (List.range xs.length).filterMap (fun j => xs[j]?) = xs
  | [] => rfl
  | x :: xs => by
    rw [List.length_cons, List.range_succ_eq_map, List.filterMap_cons, List.filterMap_map]
    simp only [List.getElem?_cons_zero]
    congr 1
    have : ((fun j => (x :: xs)[j]?) ∘ Nat.succ) = fun j => xs[j]? := by
      funext j; simp
    rw [this, filterMap_getElem?_range xs]

/-- A lawful shuffle permutes its list. -/
theorem shuffle_perm {α : Type} (R : Rng) (hR : R.Lawful) (s : UInt64) (xs : List α) :
    (R.shuffle s xs).Perm xs := by
  unfold Rng.shuffle
  have := (hR s xs.length).filterMap (fun j => xs[j]?)
  rwa [filterMap_getElem?_range] at this

theorem flatten_chunks (mb : Nat) (rows : List Nat) : ∀ n : Nat,
    ((List.range n).map (fun c => (rows.drop (c * mb)).take mb)).flatten = rows.take (n * mb)
  | 0 => by simp
  | n + 1 => by
    rw [List.range_succ, List.map_append, List.flatten_append, flatten_chunks mb rows n]
    simp only [List.map_cons, List.map_nil, List.flatten_cons, List.flatten_nil, List.append_nil]
    rw [Nat.succ_mul, List.take_add]

/-- A group's full chunks and remainder are the group again. -/
theorem chunksOf_flatten (mb : Nat) (rows : List Nat) :
    (chunksOf mb rows).1.flatten ++ (chunksOf mb rows).2 = rows := by
  unfold chunksOf
  simp only
  rw [flatten_chunks, List.take_append_drop]

theorem nodup_eraseDups : (l : List Nat) → l.eraseDups.Nodup
  | [] => by simp
  | a :: as => by
    rw [List.eraseDups_cons]
    refine List.nodup_cons.2 ⟨?_, nodup_eraseDups _⟩
    intro h
    rw [List.mem_eraseDups, List.mem_filter] at h
    simp at h
  termination_by l => l.length
  decreasing_by
    simp only [List.length_cons]
    have := List.length_filter_le (fun b => !b == a) as
    omega

/-- Grouping by a duplicate-free key list covering every key is a permutation. -/
theorem group_perm : ∀ (ks : List Nat), ks.Nodup → ∀ (pairs : List (Nat × Nat)), (∀ p ∈ pairs, p.2 ∈ ks) →
    (ks.flatMap (fun k => (pairs.filter (fun p => p.2 == k)).map Prod.fst)).Perm (pairs.map Prod.fst)
  | [], _, pairs, h => by
    cases pairs with
    | nil => simp
    | cons p ps => exact absurd (h p (by simp)) (by simp)
  | k :: ks, hnd, pairs, h => by
    rw [List.flatMap_cons]
    have hk : k ∉ ks := (List.nodup_cons.1 hnd).1
    set rest := pairs.filter (fun p => !(p.2 == k)) with hrest
    have hcongr : ks.flatMap (fun k' => (pairs.filter (fun p => p.2 == k')).map Prod.fst) =
        ks.flatMap (fun k' => (rest.filter (fun p => p.2 == k')).map Prod.fst) := by
      refine List.flatMap_congr fun k' hk' => ?_
      have hne : k' ≠ k := fun e => hk (e ▸ hk')
      rw [hrest, List.filter_filter]
      congr 2
      funext p
      by_cases hp : p.2 = k'
      · simp [hp, hne]
      · simp [hp]
    rw [hcongr]
    have hih := group_perm ks (List.nodup_cons.1 hnd).2 rest (by
      intro p hp
      rw [hrest, List.mem_filter] at hp
      have h1 := h p hp.1
      rcases List.mem_cons.1 h1 with e | e
      · simp [e] at hp
      · exact e)
    refine (List.Perm.append (List.Perm.refl _) hih).trans ?_
    rw [← List.map_append]
    exact (List.filter_append_perm _ pairs).map Prod.fst

theorem flatMap_split_perm (parts : List (List (List Nat) × List Nat)) :
    ((parts.flatMap Prod.fst).flatten ++ parts.flatMap Prod.snd).Perm
      (parts.flatMap (fun p => p.1.flatten ++ p.2)) := by
  induction parts with
  | nil => simp
  | cons p ps ih =>
    simp only [List.flatMap_cons, List.flatten_append]
    calc (p.1.flatten ++ (ps.flatMap Prod.fst).flatten) ++ (p.2 ++ ps.flatMap Prod.snd)
        = p.1.flatten ++ ((ps.flatMap Prod.fst).flatten ++ (p.2 ++ ps.flatMap Prod.snd)) := by
          rw [List.append_assoc]
      _ ~ p.1.flatten ++ (p.2 ++ ((ps.flatMap Prod.fst).flatten ++ ps.flatMap Prod.snd)) := by
          refine List.Perm.append (List.Perm.refl _) ?_
          rw [← List.append_assoc, ← List.append_assoc]
          exact List.Perm.append List.perm_append_comm (List.Perm.refl _)
      _ ~ (p.1.flatten ++ p.2) ++ ps.flatMap (fun p => p.1.flatten ++ p.2) := by
          rw [← List.append_assoc]
          exact List.Perm.append (List.Perm.refl _) ih

/-- **#8 closed.** -/
theorem bucketedOrderPerm_holds : BucketedOrderPermClaim := by
  intro R hR index keys mb s _ hlen
  unfold bucketedOrder
  simp only
  set pairs := index.zip keys with hpairs
  set ks := keys.eraseDups.mergeSort (fun a b => decide (a ≤ b)) with hks
  set parts := ks.map (fun k => chunksOf mb ((pairs.filter (fun p => p.2 == k)).map Prod.fst))
  have h1 : (R.shuffle (R.derive domKBucketOrder [s.toNat]) (parts.flatMap Prod.fst)).flatten.Perm
      (parts.flatMap Prod.fst).flatten := (shuffle_perm R hR _ _).flatten
  refine (List.Perm.append h1 (List.Perm.refl _)).trans ?_
  refine (flatMap_split_perm parts).trans ?_
  have h2 : parts.flatMap (fun p => p.1.flatten ++ p.2) =
      ks.flatMap (fun k => (pairs.filter (fun p => p.2 == k)).map Prod.fst) := by
    simp only [parts, List.flatMap_map, chunksOf_flatten]
  rw [h2]
  have hnd : ks.Nodup := (List.mergeSort_perm _ _).nodup_iff.2 (nodup_eraseDups keys)
  have hmem : ∀ p ∈ pairs, p.2 ∈ ks := by
    intro p hp
    rw [hks, (List.mergeSort_perm _ _).mem_iff, List.mem_eraseDups]
    exact List.of_mem_zip hp |>.2
  have := group_perm ks hnd pairs hmem
  rwa [hpairs, List.map_fst_zip (by omega)] at this

end Scmd.Assembly.Proofs
