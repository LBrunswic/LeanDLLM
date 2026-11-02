import ScmdReal.Dv.Arch

/-!
# Dv.Equivariance — `[S9]` restated on "entries with their anchors"

`scmd.model.dv`'s docstring: "The entry block is the pointer head's bilinear score against the pooled keys, so a
permutation of the entries permutes that block and nothing else ([S9] restated on "entries with their anchors",
`doc/v6-dv-design-2026-10-20.md` §3)." Proved here, as `ScmdReal.Arch.forward_equivariant` proves it for the flat
arms: present the same entries in the order `σ` — every per-entry field moved, and every REFERENCE to an entry (a
constant occurrence's declaring entry, in the entries and in the target) relabelled by `σ` — and relabel the
canvas's entry pointers by `σ`; then at every proof position the logit at the relabelled column is the logit at the
column, and the two supports agree. The target block, the proof block and ALLOCATE are untouched.

It holds because every cross-entry interaction is a sum over entries (the stub mentions), a gather by an entry index
that `σ` relabels consistently, or a sum over memory keys (cross-attention, `Arch.Attn.apply_perm_keys`).
-/

noncomputable section

open Real Scmd.Geometry

namespace ScmdReal.Dv

open ScmdReal

variable {h dk nEnc nDec : ℕ} {s : Shape}

/-! ## Relabelling -/

/-- The pointer column of entry `j`. -/
def entryOut (s : Shape) (j : Fin s.K) : OutId s := ⟨dvVOut + j.val, by unfold nOut; omega⟩

theorem colOf_entryOut (j : Fin s.K) : colOf (entryOut s j) = .entry j := by
  have h1 : ¬ (entryOut s j).val < dvVOut := by show ¬ dvVOut + j.val < dvVOut; omega
  have h2 : (entryOut s j).val < dvVOut + s.K := by show dvVOut + j.val < dvVOut + s.K; omega
  unfold colOf
  rw [dite_eq_right_of_eq_false (eq_false h1), dite_eq_left_of_eq_true (eq_true h2)]
  exact congrArg OutCol.entry (Fin.ext (show dvVOut + j.val - dvVOut = j.val by omega))

theorem eq_entryOut {x : OutId s} {j : Fin s.K} (h : colOf x = .entry j) : x = entryOut s j := by
  unfold colOf at h
  by_cases h1 : x.val < dvVOut
  · rw [dite_eq_left_of_eq_true (eq_true h1)] at h; cases h
  · rw [dite_eq_right_of_eq_false (eq_false h1)] at h
    by_cases h2 : x.val < dvVOut + s.K
    · rw [dite_eq_left_of_eq_true (eq_true h2)] at h
      injection h with hj
      apply Fin.ext
      show x.val = dvVOut + j.val
      rw [← hj]
      show x.val = dvVOut + (x.val - dvVOut)
      omega
    · rw [dite_eq_right_of_eq_false (eq_false h2)] at h
      split at h
      · cases h
      · split at h <;> cases h

/-- Relabel the entry pointers by `σ`, fixing every other column. -/
def relabel (σ : Equiv.Perm (Fin s.K)) (x : OutId s) : OutId s :=
  match colOf x with
  | .entry j => entryOut s (σ j)
  | _ => x

/-- The block of a relabelled column. -/
def OutCol.mapEntry (σ : Equiv.Perm (Fin s.K)) : OutCol s → OutCol s
  | .entry j => .entry (σ j)
  | c => c

theorem colOf_relabel (σ : Equiv.Perm (Fin s.K)) (x : OutId s) : colOf (relabel σ x) = (colOf x).mapEntry σ := by
  unfold relabel
  cases hc : colOf x with
  | entry j => simp [colOf_entryOut, OutCol.mapEntry]
  | _ => simp [hc, OutCol.mapEntry]

theorem isDeclCol_relabel (σ : Equiv.Perm (Fin s.K)) (x : OutId s) : isDeclCol (relabel σ x) = isDeclCol x := by
  unfold isDeclCol
  rw [colOf_relabel]
  cases colOf x <;> rfl

theorem relabel_mask (σ : Equiv.Perm (Fin s.K)) (x : OutId s) :
    ((relabel σ x).val == maskId) = (x.val == maskId) := by
  unfold relabel
  cases hc : colOf x with
  | entry j =>
    have hx := eq_entryOut hc
    subst hx
    simp only [entryOut, maskId, dvVOut, vTok]
    have a : ¬ (2560 + (σ j).val = 1) := by omega
    have b : ¬ (2560 + j.val = 1) := by omega
    simp [a, b]
  | _ => rfl

/-! ## The permuted example -/

/-- Present the same entries in the order `σ`: the entry now at `σ j` is the one that was at `j`, and every reference
to an entry is relabelled. -/
def Example.permute (σ : Equiv.Perm (Fin s.K)) (e : Example s) : Example s where
  prem j := e.prem (σ.symm j)
  len j := e.len (σ.symm j)
  real j := e.real (σ.symm j)
  stub j := e.stub (σ.symm j)
  pKind j := e.pKind (σ.symm j)
  pDecl j := e.pDecl (σ.symm j)
  pEntry j p := (e.pEntry (σ.symm j) p).map σ
  pFirst j := e.pFirst (σ.symm j)
  target := e.target
  tMask := e.tMask
  tKind := e.tKind
  tDecl := e.tDecl
  tEntry i := (e.tEntry i).map σ
  tFirst := e.tFirst

/-- The memory permutation induced by `σ`. -/
def memPerm (σ : Equiv.Perm (Fin s.K)) : Equiv.Perm (Fin (s.Lt + s.K * s.Lp)) :=
  (memEquiv s).symm.trans
    ((Equiv.sumCongr (Equiv.refl _) (Equiv.prodCongr σ.symm (Equiv.refl _))).trans (memEquiv s))

section perm

variable (P : Params h dk nEnc nDec) (σ : Equiv.Perm (Fin s.K)) (e : Example s)

theorem map_eq_some_iff (o : Option (Fin s.K)) (k : Fin s.K) : o.map σ = some k ↔ o = some (σ.symm k) := by
  cases o <;> simp [Equiv.eq_symm_apply]

theorem permute_pEntry (j : Fin s.K) (p : Fin s.Lp) : (e.permute σ).pEntry j p = (e.pEntry (σ.symm j) p).map σ := rfl

theorem permute_tEntry (i : Fin s.Lt) : (e.permute σ).tEntry i = (e.tEntry i).map σ := rfl

/-- `streamIn` reads an entry reference only through whether it exists and the content it selects. -/
theorem streamIn_congr_entry {L d : ℕ} {α β : Type} (base : Seq L d) (kind : Fin L → ℕ) (decl : Fin L → Bool)
    (entry : Fin L → Option α) (entry' : Fin L → Option β) (first : Fin L → Option (Fin L))
    (content content' : Fin L → Vec d) (he : ∀ p, (entry p).isSome = (entry' p).isSome)
    (hc : ∀ p, (entry p).isSome = true → content p = content' p) :
    streamIn base kind decl entry first content = streamIn base kind decl entry' first content' := by
  funext p
  unfold streamIn
  rw [he p]
  congr 1
  by_cases hp : 0 < kind p ∧ (entry' p).isSome = true ∧ decl p = false
  · rw [ite_eq_left hp, ite_eq_left hp, hc p ((he p).trans hp.2.1)]
  · rw [ite_eq_right hp, ite_eq_right hp]

theorem slotX_permute (j : Fin s.K) : slotX P (e.permute σ) j = slotX P e (σ.symm j) := by
  unfold slotX
  exact streamIn_congr_entry (slotBase P e (σ.symm j)) (e.pKind (σ.symm j)) (e.pDecl (σ.symm j))
    (fun p => (e.pEntry (σ.symm j) p).map σ) (e.pEntry (σ.symm j)) (e.pFirst (σ.symm j)) _ _
    (fun p => by simp) (fun _ _ => rfl)

theorem slotEnc_permute (j : Fin s.K) : slotEnc P (e.permute σ) j = slotEnc P e (σ.symm j) := by
  simp only [slotEnc, slotX_permute]; rfl

theorem pooled_permute (j : Fin s.K) : pooled P (e.permute σ) j = pooled P e (σ.symm j) := by
  simp only [pooled, slotEnc_permute]; rfl

theorem stubOf_permute (k : Fin s.K) : stubOf (e.permute σ) k = stubOf e (σ.symm k) := rfl

theorem mentM_permute (j : Fin s.K) (p : Fin s.Lp) (k : Fin s.K) :
    mentM (e.permute σ) j p k = mentM e (σ.symm j) p (σ.symm k) := by
  have : (decide ((e.permute σ).pEntry j p = some k)) = decide (e.pEntry (σ.symm j) p = some (σ.symm k)) := by
    simp only [Example.permute, map_eq_some_iff]
  simp only [mentM, this, stubOf_permute]
  rfl

theorem sSumM_permute (k : Fin s.K) : sSumM P (e.permute σ) k = sSumM P e (σ.symm k) := by
  unfold sSumM
  rw [← Equiv.sum_comp σ]
  refine Finset.sum_congr rfl fun j _ => Finset.sum_congr rfl fun p _ => ?_
  rw [mentM_permute, slotEnc_permute, Equiv.symm_apply_apply]

theorem sCntM_permute (k : Fin s.K) : sCntM (e.permute σ) k = sCntM e (σ.symm k) := by
  unfold sCntM
  rw [← Equiv.sum_comp σ]
  refine Finset.sum_congr rfl fun j _ => Finset.sum_congr rfl fun p _ => ?_
  rw [mentM_permute, Equiv.symm_apply_apply]

theorem vecEnc_permute (k : Fin s.K) : vecEnc P (e.permute σ) k = vecEnc P e (σ.symm k) := by
  simp only [vecEnc, sCntM_permute, sSumM_permute, stubOf_permute, pooled_permute]

theorem targetX_permute : targetX P (e.permute σ) = targetX P e := by
  unfold targetX
  refine streamIn_congr_entry (targetBase P e) e.tKind e.tDecl (fun i => (e.tEntry i).map σ) e.tEntry e.tFirst _ _
    (fun i => by simp) (fun i _ => ?_)
  show (match (e.permute σ).tEntry i with | some k => vecEnc P (e.permute σ) k | none => 0) =
    (match e.tEntry i with | some k => vecEnc P e k | none => 0)
  rw [permute_tEntry]
  cases e.tEntry i with
  | none => rfl
  | some k =>
    show vecEnc P (e.permute σ) (σ k) = vecEnc P e k
    rw [vecEnc_permute, Equiv.symm_apply_apply]

theorem targetEnc_permute : targetEnc P (e.permute σ) = targetEnc P e := by
  simp only [targetEnc, targetX_permute]; rfl

theorem mentT_permute (i : Fin s.Lt) (k : Fin s.K) : mentT (e.permute σ) i k = mentT e i (σ.symm k) := by
  have : (decide ((e.permute σ).tEntry i = some k)) = decide (e.tEntry i = some (σ.symm k)) := by
    simp only [Example.permute, map_eq_some_iff]
  simp only [mentT, this, stubOf_permute]
  rfl

theorem sSum_permute (k : Fin s.K) : sSum P (e.permute σ) k = sSum P e (σ.symm k) := by
  simp only [sSum, sSumM_permute, mentT_permute, targetEnc_permute]

theorem sCnt_permute (k : Fin s.K) : sCnt (e.permute σ) k = sCnt e (σ.symm k) := by
  simp only [sCnt, sCntM_permute, mentT_permute]

theorem pooledFinal_permute (k : Fin s.K) : pooledFinal P (e.permute σ) k = pooledFinal P e (σ.symm k) := by
  simp only [pooledFinal, sCnt_permute, sSum_permute, stubOf_permute, pooled_permute]

theorem slotMem_permute (j : Fin s.K) (p : Fin s.Lp) :
    slotMem P (e.permute σ) j p = slotMem P e (σ.symm j) p := by
  unfold slotMem
  rw [slotEnc_permute]
  have hk : (e.permute σ).pKind j p = e.pKind (σ.symm j) p := rfl
  have hkeep : slotKeep (e.permute σ) j p = slotKeep e (σ.symm j) p := rfl
  rw [hk, hkeep, permute_pEntry]
  congr 1
  cases e.pEntry (σ.symm j) p with
  | none => rfl
  | some k =>
    show (if 0 < e.pKind (σ.symm j) p ∧ slotKeep e (σ.symm j) p = true then
        linear P.Win (pooledFinal P (e.permute σ) (σ k)) else 0) =
      (if 0 < e.pKind (σ.symm j) p ∧ slotKeep e (σ.symm j) p = true then linear P.Win (pooledFinal P e k) else 0)
    rw [pooledFinal_permute, Equiv.symm_apply_apply]

theorem memory_permute : memory P (e.permute σ) = fun m => memory P e (memPerm σ m) := by
  funext m
  unfold memory memPerm
  simp only [Equiv.trans_apply, Equiv.symm_apply_apply]
  rcases (memEquiv s).symm m with t | ⟨j, p⟩
  · simp [targetEnc_permute]
  · simp [slotMem_permute]

theorem memKeep_permute : memKeep (e.permute σ) = fun m => memKeep e (memPerm σ m) := by
  funext m
  unfold memKeep memPerm
  simp only [Equiv.trans_apply, Equiv.symm_apply_apply]
  rcases (memEquiv s).symm m with t | ⟨j, p⟩
  · rfl
  · rfl

theorem entryKind_permute (j : Fin s.K) : entryKind (e.permute σ) j = entryKind e (σ.symm j) := rfl

theorem targetBinder_permute (i : Fin s.Lt) : targetBinder (e.permute σ) i = targetBinder e i := rfl

/-! ## The canvas, relabelled -/

variable (y : DvCanvas s)

/-- The canvas with every entry pointer relabelled by `σ`. -/
def relabelCanvas : DvCanvas s := fun t => relabel σ (y t)

theorem binderLive_relabel (q : Fin s.Ly) : binderLive (relabelCanvas σ y) q = binderLive y q :=
  isDeclCol_relabel σ (y q)

theorem kindQ_relabel (q : Fin s.Ly) : kindQ (relabelCanvas σ y) q = kindQ y q := by
  unfold kindQ relabelCanvas
  rw [colOf_relabel]
  cases colOf (y q) <;> rfl

theorem kindAt_permute (t : Fin s.Ly) : kindAt (e.permute σ) (relabelCanvas σ y) t = kindAt e y t := by
  unfold kindAt
  have : colOf (relabelCanvas σ y t) = (colOf (y t)).mapEntry σ := colOf_relabel σ (y t)
  rw [this]
  cases colOf (y t) with
  | entry j => simp [OutCol.mapEntry, entryKind_permute]
  | proof q => simp [OutCol.mapEntry, kindQ_relabel]
  | _ => rfl

theorem declAt_relabel (t : Fin s.Ly) : declAt (relabelCanvas σ y) t = declAt y t := by
  unfold declAt relabelCanvas
  rw [colOf_relabel]
  cases colOf (y t) <;> rfl

theorem tokAt_relabel (t : Fin s.Ly) : tokAt (relabelCanvas σ y) t = tokAt y t := by
  unfold tokAt relabelCanvas
  rw [colOf_relabel]
  cases colOf (y t) <;> rfl

theorem decBase_permute (t : Fin s.Ly) :
    decBase P (e.permute σ) (relabelCanvas σ y) t = decBase P e y t := by
  simp only [decBase, kindAt_permute, declAt_relabel, tokAt_relabel]

theorem anchorAt_permute (t : Fin s.Ly) :
    anchorAt P (e.permute σ) (relabelCanvas σ y) t = anchorAt P e y t := by
  unfold anchorAt
  have : colOf (relabelCanvas σ y t) = (colOf (y t)).mapEntry σ := colOf_relabel σ (y t)
  rw [this]
  cases colOf (y t) with
  | entry j => simp [OutCol.mapEntry, pooledFinal_permute]
  | target p => simp [OutCol.mapEntry, targetEnc_permute]
  | proof q => simp [OutCol.mapEntry, binderLive_relabel, decBase_permute]
  | _ => rfl

theorem decIn_permute : decIn P (e.permute σ) (relabelCanvas σ y) = decIn P e y := by
  funext t
  simp only [decIn, decBase_permute, anchorAt_permute]

theorem copyRef_relabel (t : Fin s.Ly) : copyRef (relabelCanvas σ y) t = copyRef y t := by
  unfold copyRef
  have : colOf (relabelCanvas σ y t) = (colOf (y t)).mapEntry σ := colOf_relabel σ (y t)
  rw [this]
  cases colOf (y t) with
  | proof q => simp [OutCol.mapEntry, binderLive_relabel]
  | _ => rfl

theorem bindStep_relabel (x : Seq s.Ly (h * dk)) : bindStep P (relabelCanvas σ y) x = bindStep P y x := by
  funext t
  simp only [bindStep, copyRef_relabel]

theorem decLayerAt_permute (Lstar : ℕ) (l : Fin nDec) :
    decLayerAt P Lstar (e.permute σ) (relabelCanvas σ y) l = decLayerAt P Lstar e y l := by
  funext x
  unfold decLayerAt
  rw [bindStep_relabel, memory_permute, memKeep_permute]
  unfold Arch.DecLayer.apply
  simp only
  rw [Arch.Attn.apply_perm_keys (P.dec l).crossAtt (fun _ j => memKeep e j) _ (memory P e) (memPerm σ)]

theorem decHidden_permute (Lstar : ℕ) :
    decHidden P Lstar (e.permute σ) (relabelCanvas σ y) = decHidden P Lstar e y := by
  have hl : decLayerAt P Lstar (e.permute σ) (relabelCanvas σ y) = decLayerAt P Lstar e y := by
    funext l; exact decLayerAt_permute P σ e y Lstar l
  unfold decHidden
  rw [hl, decIn_permute]

/-- **Entry-permutation equivariance of A6's joint logits** (`[S9]` restated on entries with their anchors):
permuting the entries by `σ` (references relabelled) and relabelling the canvas's entry pointers gives, at every
proof position, the same logit at the relabelled column. -/
theorem jointLogits_equivariant (α : ℝ) (Lstar : ℕ) (t : Fin s.Ly) (c : OutId s) :
    jointLogits P α Lstar (e.permute σ) (relabelCanvas σ y) t (relabel σ c) = jointLogits P α Lstar e y t c := by
  unfold jointLogits
  simp only [decHidden_permute]
  rw [colOf_relabel]
  cases colOf c with
  | entry j => simp [OutCol.mapEntry, pooledFinal_permute]
  | target p => simp [OutCol.mapEntry, targetEnc_permute]
  | _ => rfl

/-- **… and of both supports.** -/
theorem supportTrain_equivariant (t : Fin s.Ly) (c : OutId s) :
    supportTrain (e.permute σ) (relabelCanvas σ y) t (relabel σ c) = supportTrain e y t c := by
  unfold supportTrain
  rw [colOf_relabel]
  cases colOf c with
  | entry j => simp [OutCol.mapEntry, Example.permute]
  | proof q =>
    simp only [OutCol.mapEntry, relabelCanvas, isDeclCol_relabel, relabel_mask]
  | _ => rfl

theorem supportSample_equivariant (t : Fin s.Ly) (c : OutId s) :
    supportSample (e.permute σ) (relabelCanvas σ y) t (relabel σ c) = supportSample e y t c := by
  unfold supportSample
  rw [colOf_relabel]
  cases hc : colOf c with
  | proof q => simp only [OutCol.mapEntry, relabelCanvas, isDeclCol_relabel]
  | _ => exact supportTrain_equivariant σ e y t c

/-- Corollary: the vocabulary, target, proof and ALLOCATE logits are unchanged (`relabel` fixes those columns). -/
theorem jointLogits_invariant_off_entries (α : ℝ) (Lstar : ℕ) (t : Fin s.Ly) (c : OutId s)
    (hc : ∀ j, colOf c ≠ .entry j) :
    jointLogits P α Lstar (e.permute σ) (relabelCanvas σ y) t c = jointLogits P α Lstar e y t c := by
  have hr : relabel σ c = c := by
    unfold relabel
    cases h : colOf c with
    | entry j => exact absurd h (hc j)
    | _ => rfl
  have := jointLogits_equivariant P σ e y α Lstar t c
  rwa [hr] at this

/-- Corollary: the pointer logit of entry `σ j` after the permutation is that of entry `j` before. -/
theorem entry_equivariant (α : ℝ) (Lstar : ℕ) (t : Fin s.Ly) (j : Fin s.K) :
    jointLogits P α Lstar (e.permute σ) (relabelCanvas σ y) t (entryOut s (σ j)) =
      jointLogits P α Lstar e y t (entryOut s j) := by
  have hr : relabel σ (entryOut s j) = entryOut s (σ j) := by simp [relabel, colOf_entryOut]
  rw [← hr]
  exact jointLogits_equivariant P σ e y α Lstar t (entryOut s j)

end perm

end ScmdReal.Dv
