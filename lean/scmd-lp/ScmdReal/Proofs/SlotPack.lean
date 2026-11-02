import ScmdReal.Arch

/-!
# #14 — `slot_pack` is the padded slot pass at every real token (`SlotPackClaim`)

The padded pass runs the encoder over `Lp` positions with the key mask `slotKeep`, which admits exactly the prefix
`[0, slotLen)`; the packed pass runs it over that prefix alone with no mask. Restricting an `L`-key masked attention
to its admitted prefix (`attn_restrict`) commutes with every layer (`layer_restrict`), hence with the stack
(`iterLayers_restrict`) and the final LayerNorm, which are pointwise.
-/

noncomputable section

open Real Finset

namespace ScmdReal.Arch.Proofs

open ScmdReal ScmdReal.Arch

section restrict

variable {L n : ℕ} (hn : n ≤ L) (keep : Fin L → Bool) (hk : ∀ q, keep q = true ↔ q.val < n)
include hk

/-- A masked sum over `Fin L` is the sum over the admitted prefix. -/
theorem sum_restrict (f : Fin L → ℝ) :
    (∑ q, if keep q then f q else 0) = ∑ p : Fin n, f (Fin.castLE hn p) := by
  rw [← Finset.sum_filter]
  have hset : Finset.univ.filter (fun q => keep q = true) = Finset.univ.map (Fin.castLEEmb hn) := by
    ext q
    simp only [Finset.mem_filter, Finset.mem_univ, true_and, Finset.mem_map, Fin.castLEEmb_apply, hk]
    constructor
    · intro h; exact ⟨⟨q.val, h⟩, rfl⟩
    · rintro ⟨p, rfl⟩; exact p.isLt
  rw [hset, Finset.sum_map]
  rfl

/-- The masked softmax-weighted sum over `Fin L` is the unmasked one over the prefix. -/
theorem smax_restrict (s : Vec L) (v : Fin L → ℝ) :
    (∑ q, softmaxOn keep s q * v q) =
      ∑ p : Fin n, softmaxOn (fun _ => true) (fun p => s (Fin.castLE hn p)) p * v (Fin.castLE hn p) := by
  have hZ : (∑ q, if keep q then exp (s q) else 0) = ∑ p : Fin n, exp (s (Fin.castLE hn p)) :=
    sum_restrict hn keep hk (fun q => exp (s q))
  have hL : (∑ q, softmaxOn keep s q * v q) =
      ∑ q, if keep q then exp (s q) / (∑ q', if keep q' then exp (s q') else 0) * v q else 0 := by
    refine Finset.sum_congr rfl fun q _ => ?_
    by_cases h : keep q <;> simp [softmaxOn, h]
  rw [hL, sum_restrict hn keep hk (fun q => exp (s q) / (∑ q', if keep q' then exp (s q') else 0) * v q), hZ]
  refine Finset.sum_congr rfl fun p _ => ?_
  simp [softmaxOn]

/-- Attention restricted to the admitted prefix. -/
theorem attn_restrict {hh dk : ℕ} (p : Attn hh dk) (X M : Seq L (hh * dk)) :
    p.apply (fun _ _ => true) (fun i => X (Fin.castLE hn i)) (fun j => M (Fin.castLE hn j)) =
      fun i => p.apply (fun _ j => keep j) X M (Fin.castLE hn i) := by
  funext i
  simp only [Attn.apply]
  congr 2
  funext a c
  exact (smax_restrict hn keep hk
    (fun j => dot (splitHeads (h := hh) (dk := dk) (linear p.Wq (X (Fin.castLE hn i))) a)
      (splitHeads (h := hh) (dk := dk) (linear p.Wk (M j)) a) / Real.sqrt dk)
    (fun x => splitHeads (h := hh) (dk := dk) (linear p.Wv (M x)) a c)).symm

/-- One encoder layer commutes with the restriction. -/
theorem layer_restrict {hh dk : ℕ} (p : EncLayer hh dk) (x : Seq L (hh * dk)) :
    p.apply (fun _ => true) (fun i => x (Fin.castLE hn i)) = fun i => p.apply keep x (Fin.castLE hn i) := by
  have ha := attn_restrict hn keep hk p.att (fun i => p.n1.apply (x i)) (fun i => p.n1.apply (x i))
  funext i
  simp only [EncLayer.apply, Pi.add_apply]
  rw [ha]

/-- The stack commutes with the restriction. -/
theorem iterLayers_restrict {hh dk : ℕ} : ∀ (m : ℕ) (fs : Fin m → EncLayer hh dk) (x : Seq L (hh * dk)),
    iterLayers m (fun l => (fs l).apply (fun _ => true)) (fun i => x (Fin.castLE hn i)) =
      fun i => iterLayers m (fun l => (fs l).apply keep) x (Fin.castLE hn i)
  | 0, _, _ => rfl
  | m + 1, fs, x => by
    simp only [iterLayers]
    rw [layer_restrict hn keep hk (fs 0) x]
    exact iterLayers_restrict m (fun i => fs i.succ) _

end restrict

/-- `slotKeep` admits exactly the prefix `[0, slotLen)`. -/
theorem slotKeep_iff {s : Shape} (e : Example s) (j : Fin s.K) (q : Fin s.Lp) :
    slotKeep e j q = true ↔ q.val < slotLen e j := by
  unfold slotKeep slotLen
  have := q.isLt
  cases hr : e.real j <;> simp

/-- **#14 closed.** -/
theorem slotPack_holds : SlotPackClaim := by
  intro h dk nEnc nDec s P e j p
  unfold slotEncPacked slotEnc encStack
  have := iterLayers_restrict (slotLen_le e j) (slotKeep e j) (slotKeep_iff e j) nEnc P.enc (slotIn P e j)
  rw [this]

end ScmdReal.Arch.Proofs
