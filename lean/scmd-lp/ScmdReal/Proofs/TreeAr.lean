import ScmdReal.Tree

/-!
# #28 — the TreeAr decoder does not peek (`TreeArNoPeekClaim`)

A map `F : Seq L d → Seq L d` is PREFIX-LOCAL when its output at every position `≤ q` depends only on its input at
positions `≤ q`. Pointwise maps, causal biased self-attention, cross-attention (whose queries are pointwise and whose
keys are the fixed memory), residual sums and composition are prefix-local; so is every causal `treeLayer` and the
stack. The shifted canvas's inputs at positions `≤ p` read the canvas ids at positions `< p` only, so the logits
at `p` read nothing at or after `p`.
-/

noncomputable section

open Real Finset

namespace ScmdReal.Tree.Proofs

open ScmdReal ScmdReal.Arch ScmdReal.Tree

/-- Prefix-locality. -/
def PrefixLocal {L d : ℕ} (F : Seq L d → Seq L d) : Prop :=
  ∀ (q : ℕ) (x x' : Seq L d), (∀ i : Fin L, i.val ≤ q → x i = x' i) → ∀ i : Fin L, i.val ≤ q → F x i = F x' i

variable {L d : ℕ}

theorem PrefixLocal.comp {F G : Seq L d → Seq L d} (hF : PrefixLocal F) (hG : PrefixLocal G) :
    PrefixLocal (fun x => G (F x)) := fun q x x' hx => hG q _ _ (hF q x x' hx)

theorem PrefixLocal.res {F : Seq L d → Seq L d} (hF : PrefixLocal F) : PrefixLocal (fun x => x + F x) := by
  intro q x x' hx i hi
  simp only [Pi.add_apply]
  rw [hx i hi, hF q x x' hx i hi]

theorem prefixLocal_pointwise (g : Vec d → Vec d) : PrefixLocal (L := L) (fun x i => g (x i)) := by
  intro q x x' hx i hi
  simp only [hx i hi]

/-- A query's attention output reads the query sequence at that position only. -/
theorem attn_query_congr {hh dk Lq Lk : ℕ} (p : Attn hh dk) (allow : Fin Lq → Fin Lk → Bool)
    (X X' : Seq Lq (hh * dk)) (M : Seq Lk (hh * dk)) (i : Fin Lq) (h : X i = X' i) :
    p.apply allow X M i = p.apply allow X' M i := by
  simp only [Attn.apply, h]

/-- Biased self-attention at `i` reads the queries at `i` and the keys its mask admits. -/
theorem attnB_congr {hh dk Lq : ℕ} (p : Attn hh dk) (allow : Fin Lq → Fin Lq → Bool)
    (bias : Fin hh → Fin Lq → Fin Lq → ℝ) (X X' : Seq Lq (hh * dk)) (i : Fin Lq) (hi : X i = X' i)
    (hX : ∀ j, allow i j = true → X j = X' j) :
    attnB p allow bias X i = attnB p allow bias X' i := by
  simp only [attnB]
  rw [hi]
  congr 2
  funext a cc
  have hw := softmaxOn_congr (allow i)
    (fun j => dot (splitHeads (h := hh) (dk := dk) (linear p.Wq (X' i)) a)
      (splitHeads (h := hh) (dk := dk) (linear p.Wk (X j)) a) / Real.sqrt dk + bias a i j)
    (fun j => dot (splitHeads (h := hh) (dk := dk) (linear p.Wq (X' i)) a)
      (splitHeads (h := hh) (dk := dk) (linear p.Wk (X' j)) a) / Real.sqrt dk + bias a i j)
    (fun j hj => by rw [hX j hj])
  rw [hw]
  refine Finset.sum_congr rfl fun j _ => ?_
  by_cases hj : allow i j
  · rw [hX j hj]
  · simp [softmaxOn, hj]

variable {h dk : ℕ}

/-- Causal biased self-attention over pre-normalised inputs is prefix-local. -/
theorem prefixLocal_selfAtt (p : Attn h dk) (n1 : LN (h * dk)) (real : Fin L → Bool)
    (bias : Fin h → Fin L → Fin L → ℝ) :
    PrefixLocal (fun x => attnB p (fun i j => real j && selfAllow true i j) bias (fun i => n1.apply (x i))) := by
  intro q x x' hx i hi
  refine attnB_congr p _ bias _ _ i (by simp only [hx i hi]) fun j hj => ?_
  have hji : j.val ≤ i.val := by
    simp only [selfAllow, Bool.not_true, Bool.false_or, Bool.and_eq_true, decide_eq_true_eq] at hj
    exact hj.2
  simp only [hx j (by omega)]

/-- Cross-attention into a fixed memory is prefix-local (its queries are pointwise). -/
theorem prefixLocal_crossAtt {Lk : ℕ} (p : Attn h dk) (n2 : LN (h * dk)) (M : Seq Lk (h * dk))
    (mk : Fin Lk → Bool) :
    PrefixLocal (L := L) (fun x => p.apply (fun _ j => mk j) (fun i => n2.apply (x i)) M) := by
  intro q x x' hx i hi
  exact attn_query_congr p _ _ _ M i (by simp only [hx i hi])

/-- **A causal tree layer is prefix-local.** -/
theorem prefixLocal_treeLayer {Lk : ℕ} (p : DecLayer h dk) (real : Fin L → Bool) (bias : Fin h → Fin L → Fin L → ℝ)
    (M : Seq Lk (h * dk)) (mk : Fin Lk → Bool) :
    PrefixLocal (treeLayer p true real bias M mk) := by
  have e : treeLayer p true real bias M mk =
      fun x => (fun x2 => x2 + (fun x i => p.ff.apply (p.n3.apply (x i))) x2)
        ((fun x1 => x1 + p.crossAtt.apply (fun _ j => mk j) (fun i => p.n2.apply (x1 i)) M)
          ((fun x => x + attnB p.selfAtt (fun i j => real j && selfAllow true i j) bias
            (fun i => p.n1.apply (x i))) x)) := by
    funext x; rfl
  rw [e]
  exact ((prefixLocal_selfAtt p.selfAtt p.n1 real bias).res.comp
    (prefixLocal_crossAtt p.crossAtt p.n2 M mk).res).comp
    (prefixLocal_pointwise (L := L) (fun v => p.ff.apply (p.n3.apply v))).res

/-- The stack of prefix-local layers is prefix-local. -/
theorem prefixLocal_iter : ∀ (m : ℕ) (fs : Fin m → Seq L d → Seq L d), (∀ l, PrefixLocal (fs l)) →
    PrefixLocal (iterLayers m fs)
  | 0, _, _ => fun _ _ _ hx => hx
  | m + 1, fs, hfs => by
    have : iterLayers (m + 1) fs = fun x => iterLayers m (fun i => fs i.succ) (fs 0 x) := by
      funext x; rfl
    rw [this]
    exact (hfs 0).comp (prefixLocal_iter m _ fun l => hfs l.succ)

variable {nDec V K nCons nSlots Ly Lk : ℕ}

/-- **#28 closed.** -/
theorem treeArNoPeek_holds (P : TreeParams h dk nDec V nCons nSlots Ly) (cfg : TreeCfg)
    (enc : Encoded Lk K (h * dk)) (bos : CanvasId V K nCons) : TreeArNoPeekClaim (L := L) P cfg enc bos := by
  intro hc c c' p hs hrel hid
  have hreal : c.real = c'.real := funext fun i => (hs i).1
  have hbias : ∀ l, ancBias P cfg (shifted c bos) l = ancBias P cfg (shifted c' bos) l := by
    intro l; funext a i j; simp only [ancBias, shifted, hrel]
  have hin : ∀ i : Fin L, i.val ≤ p.val →
      decIn P cfg enc (shifted c bos) i = decIn P cfg enc (shifted c' bos) i := by
    intro i hi
    obtain ⟨_, hd, hch, hpc, hsl, hpa, hrk⟩ := hs i
    have hidi : (shifted c bos).id i = (shifted c' bos).id i := by
      simp only [shifted]
      split
      · rfl
      · exact hid _ (by simp only; omega)
    simp only [decIn, structPE, hidi]
    simp only [shifted, hd, hch, hpc, hsl, hpa, hrk]
  have hl := prefixLocal_iter nDec
    (fun l => treeLayer (P.dec l) true c'.real (ancBias P cfg (shifted c' bos) l) enc.mem enc.memKeep)
    (fun l => prefixLocal_treeLayer _ _ _ _ _) p.val _ _ hin p (le_refl _)
  show outLogits P enc (P.decNorm.apply (iterLayers nDec (fun l => treeLayer (P.dec l) cfg.causal
      (shifted c bos).real (ancBias P cfg (shifted c bos) l) enc.mem enc.memKeep)
      (fun i => decIn P cfg enc (shifted c bos) i) p)) =
    outLogits P enc (P.decNorm.apply (iterLayers nDec (fun l => treeLayer (P.dec l) cfg.causal
      (shifted c' bos).real (ancBias P cfg (shifted c' bos) l) enc.mem enc.memKeep)
      (fun i => decIn P cfg enc (shifted c' bos) i) p))
  rw [hc, show (shifted c bos).real = c'.real from hreal, show (shifted c' bos).real = c'.real from rfl]
  simp only [hbias]
  rw [hl]

end ScmdReal.Tree.Proofs
