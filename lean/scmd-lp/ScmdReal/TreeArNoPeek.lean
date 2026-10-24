import ScmdReal.Tree

/-!
# #28, as the docstring states it — the TreeAr decoder reads nothing at or after its position

`ScmdReal.Tree.TreeArNoPeekPrefixClaim`: under the causal mask, the logits of the SHIFTED canvas at position `p`
are the same for two canvases that agree only on their ids BEFORE `p`, their structural features AT OR BEFORE `p`, and
their relation codes between positions at or before `p`. At every position after `p` the two canvases may differ in
EVERY feature (id, `real`, depth, child, parent constructor, slot, path, rank, `rel`), and at `p` in the id. So the
control is blind to future gold ids AND to future gold tree structure. What it does read at `p` is `p`'s own
structural features — `TreeArObjective.shifted` puts every structural feature at its own position by design
(`scmd/model/tree_objective.py:236-247`).

The proof: a map pair `(F, F')` is PREFIX-EQUAL at `q` when equal inputs at positions `≤ q` give equal outputs at
positions `≤ q`. Pointwise maps, residuals and composition preserve it; causal biased self-attention with masks and
biases that agree on the `≤ q` corner has it (a query at `i ≤ q` admits only keys `j ≤ i`); cross-attention into a
fixed memory has it. So the two decoder stacks are prefix-equal at `p`, and the shifted inputs agree at `≤ p`.
Self-contained over `ScmdReal.Tree` (no other proof module is imported).
-/

noncomputable section

open Real Finset

namespace ScmdReal.Tree.NoPeek

open ScmdReal ScmdReal.Arch ScmdReal.Tree

variable {L d : ℕ}

/-- Two maps agree on the prefix `≤ q` whenever their inputs do. -/
def PrefixEq (q : ℕ) (F F' : Seq L d → Seq L d) : Prop :=
  ∀ (x x' : Seq L d), (∀ i : Fin L, i.val ≤ q → x i = x' i) → ∀ i : Fin L, i.val ≤ q → F x i = F' x' i

theorem PrefixEq.comp {q : ℕ} {F F' G G' : Seq L d → Seq L d} (hF : PrefixEq q F F') (hG : PrefixEq q G G') :
    PrefixEq q (fun x => G (F x)) (fun x => G' (F' x)) := fun x x' hx => hG _ _ (hF x x' hx)

theorem PrefixEq.res {q : ℕ} {F F' : Seq L d → Seq L d} (hF : PrefixEq q F F') :
    PrefixEq q (fun x => x + F x) (fun x => x + F' x) := by
  intro x x' hx i hi
  simp only [Pi.add_apply]
  rw [hx i hi, hF x x' hx i hi]

theorem prefixEq_pointwise (q : ℕ) (g : Vec d → Vec d) :
    PrefixEq (L := L) q (fun x i => g (x i)) (fun x i => g (x i)) := by
  intro x x' hx i hi
  simp only [hx i hi]

/-- Biased self-attention at `i` under two masks and two biases: equal when the masks agree at `i`, the queries
agree at `i`, and every admitted key and its bias agree. -/
theorem attnB_congr2 {hh dk Lq : ℕ} (p : Attn hh dk) (allow allow' : Fin Lq → Fin Lq → Bool)
    (bias bias' : Fin hh → Fin Lq → Fin Lq → ℝ) (X X' : Seq Lq (hh * dk)) (i : Fin Lq)
    (ha : allow i = allow' i) (hi : X i = X' i)
    (hX : ∀ j, allow i j = true → X j = X' j ∧ ∀ a, bias a i j = bias' a i j) :
    attnB p allow bias X i = attnB p allow' bias' X' i := by
  simp only [attnB]
  rw [hi, ← ha]
  congr 2
  funext a cc
  have hw := softmaxOn_congr (allow i)
    (fun j => dot (splitHeads (h := hh) (dk := dk) (linear p.Wq (X' i)) a)
      (splitHeads (h := hh) (dk := dk) (linear p.Wk (X j)) a) / Real.sqrt dk + bias a i j)
    (fun j => dot (splitHeads (h := hh) (dk := dk) (linear p.Wq (X' i)) a)
      (splitHeads (h := hh) (dk := dk) (linear p.Wk (X' j)) a) / Real.sqrt dk + bias' a i j)
    (fun j hj => by rw [(hX j hj).1, (hX j hj).2 a])
  rw [hw]
  refine Finset.sum_congr rfl fun j _ => ?_
  by_cases hj : allow i j
  · rw [(hX j hj).1]
  · simp [softmaxOn, hj]

variable {h dk : ℕ}

/-- **Causal biased self-attention over pre-normalised inputs, under two `real` masks and two biases that agree on
the `≤ q` corner, is prefix-equal at `q`.** -/
theorem prefixEq_selfAtt (q : ℕ) (p : Attn h dk) (n1 : LN (h * dk)) (real real' : Fin L → Bool)
    (bias bias' : Fin h → Fin L → Fin L → ℝ) (hr : ∀ j : Fin L, j.val ≤ q → real j = real' j)
    (hb : ∀ a (i j : Fin L), i.val ≤ q → j.val ≤ q → bias a i j = bias' a i j) :
    PrefixEq q (fun x => attnB p (fun i j => real j && selfAllow true i j) bias (fun i => n1.apply (x i)))
      (fun x => attnB p (fun i j => real' j && selfAllow true i j) bias' (fun i => n1.apply (x i))) := by
  intro x x' hx i hi
  have hle : ∀ j : Fin L, selfAllow true i j = true → j.val ≤ i.val := by
    intro j hj
    simp only [selfAllow, Bool.not_true, Bool.false_or, decide_eq_true_eq] at hj
    exact hj
  refine attnB_congr2 p _ _ bias bias' _ _ i ?_ (by simp only [hx i hi]) fun j hj => ?_
  · funext j
    by_cases hs : selfAllow true i j = true
    · rw [hr j (by have := hle j hs; omega)]
    · simp only [Bool.not_eq_true] at hs
      simp [hs]
  · have hji : j.val ≤ i.val := hle j (by simp only [Bool.and_eq_true] at hj; exact hj.2)
    exact ⟨by simp only [hx j (by omega)], fun a => hb a i j hi (by omega)⟩

/-- Cross-attention into a fixed memory is prefix-equal to itself (its queries are pointwise). -/
theorem prefixEq_crossAtt {Lk : ℕ} (q : ℕ) (p : Attn h dk) (n2 : LN (h * dk)) (M : Seq Lk (h * dk))
    (mk : Fin Lk → Bool) :
    PrefixEq (L := L) q (fun x => p.apply (fun _ j => mk j) (fun i => n2.apply (x i)) M)
      (fun x => p.apply (fun _ j => mk j) (fun i => n2.apply (x i)) M) := by
  intro x x' hx i hi
  simp only [Attn.apply, hx i hi]

/-- **Two causal tree layers whose `real` masks and biases agree on the `≤ q` corner are prefix-equal at `q`.** -/
theorem prefixEq_treeLayer {Lk : ℕ} (q : ℕ) (p : DecLayer h dk) (real real' : Fin L → Bool)
    (bias bias' : Fin h → Fin L → Fin L → ℝ) (M : Seq Lk (h * dk)) (mk : Fin Lk → Bool)
    (hr : ∀ j : Fin L, j.val ≤ q → real j = real' j)
    (hb : ∀ a (i j : Fin L), i.val ≤ q → j.val ≤ q → bias a i j = bias' a i j) :
    PrefixEq q (treeLayer p true real bias M mk) (treeLayer p true real' bias' M mk) := by
  have e : ∀ (rl : Fin L → Bool) (bs : Fin h → Fin L → Fin L → ℝ), treeLayer p true rl bs M mk =
      fun x => (fun x2 => x2 + (fun x i => p.ff.apply (p.n3.apply (x i))) x2)
        ((fun x1 => x1 + p.crossAtt.apply (fun _ j => mk j) (fun i => p.n2.apply (x1 i)) M)
          ((fun x => x + attnB p.selfAtt (fun i j => rl j && selfAllow true i j) bs
            (fun i => p.n1.apply (x i))) x)) := by
    intro rl bs; funext x; rfl
  rw [e real bias, e real' bias']
  exact ((prefixEq_selfAtt q p.selfAtt p.n1 real real' bias bias' hr hb).res.comp
    (prefixEq_crossAtt q p.crossAtt p.n2 M mk).res).comp
    (prefixEq_pointwise (L := L) q (fun v => p.ff.apply (p.n3.apply v))).res

/-- Stacks of layerwise prefix-equal layers are prefix-equal. -/
theorem prefixEq_iter (q : ℕ) : ∀ (m : ℕ) (fs gs : Fin m → Seq L d → Seq L d), (∀ l, PrefixEq q (fs l) (gs l)) →
    PrefixEq q (iterLayers m fs) (iterLayers m gs)
  | 0, _, _, _ => fun _ _ hx => hx
  | m + 1, fs, gs, h => by
    have e : ∀ ks : Fin (m + 1) → Seq L d → Seq L d,
        iterLayers (m + 1) ks = fun x => iterLayers m (fun i => ks i.succ) (ks 0 x) := by
      intro ks; funext x; rfl
    rw [e fs, e gs]
    exact (h 0).comp (prefixEq_iter q m _ _ fun l => h l.succ)

variable {nDec V K nCons nSlots Ly Lk : ℕ}

/-- **#28 in the docstring's strength.** -/
theorem treeArNoPeekPrefix_holds (P : TreeParams h dk nDec V nCons nSlots Ly) (cfg : TreeCfg)
    (enc : Encoded Lk K (h * dk)) (bos : CanvasId V K nCons) :
    TreeArNoPeekPrefixClaim (L := L) P cfg enc bos := by
  intro hc c c' p hs hrel hid
  have hreal : ∀ j : Fin L, j.val ≤ p.val → (shifted c bos).real j = (shifted c' bos).real j :=
    fun j hj => (hs j hj).1
  have hbias : ∀ l a (i j : Fin L), i.val ≤ p.val → j.val ≤ p.val →
      ancBias P cfg (shifted c bos) l a i j = ancBias P cfg (shifted c' bos) l a i j := by
    intro l a i j hi hj
    simp only [ancBias, shifted, hrel i j hi hj]
  have hin : ∀ i : Fin L, i.val ≤ p.val →
      decIn P cfg enc (shifted c bos) i = decIn P cfg enc (shifted c' bos) i := by
    intro i hi
    obtain ⟨_, hd, hch, hpc, hsl, hpa, hrk⟩ := hs i hi
    have hidi : (shifted c bos).id i = (shifted c' bos).id i := by
      simp only [shifted]
      split
      · rfl
      · exact hid _ (by simp only; omega)
    simp only [decIn, structPE, hidi]
    simp only [shifted, hd, hch, hpc, hsl, hpa, hrk]
  have hl := prefixEq_iter p.val nDec
    (fun l => treeLayer (P.dec l) true (shifted c bos).real (ancBias P cfg (shifted c bos) l) enc.mem enc.memKeep)
    (fun l => treeLayer (P.dec l) true (shifted c' bos).real (ancBias P cfg (shifted c' bos) l) enc.mem enc.memKeep)
    (fun l => prefixEq_treeLayer p.val _ _ _ _ _ _ _ hreal (hbias l)) _ _ hin p (le_refl _)
  show outLogits P enc (P.decNorm.apply (iterLayers nDec (fun l => treeLayer (P.dec l) cfg.causal
      (shifted c bos).real (ancBias P cfg (shifted c bos) l) enc.mem enc.memKeep)
      (fun i => decIn P cfg enc (shifted c bos) i) p)) =
    outLogits P enc (P.decNorm.apply (iterLayers nDec (fun l => treeLayer (P.dec l) cfg.causal
      (shifted c' bos).real (ancBias P cfg (shifted c' bos) l) enc.mem enc.memKeep)
      (fun i => decIn P cfg enc (shifted c' bos) i) p))
  rw [hc, hl]

/-- The round-6 statement follows (it assumes more agreement). -/
theorem treeArNoPeek_of_prefix (P : TreeParams h dk nDec V nCons nSlots Ly) (cfg : TreeCfg)
    (enc : Encoded Lk K (h * dk)) (bos : CanvasId V K nCons)
    (hP : TreeArNoPeekPrefixClaim (L := L) P cfg enc bos) : TreeArNoPeekClaim (L := L) P cfg enc bos := by
  intro hc c c' p hs hrel hid
  exact hP hc c c' p (fun i _ => hs i) (fun i j _ _ => by rw [hrel]) hid

end ScmdReal.Tree.NoPeek
