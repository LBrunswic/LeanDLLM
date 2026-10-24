import ScmdReal.Arch
import ScmdReal.Objective.Variants
import Scmd.Tree

/-!
# Tree — A4's tree decoder over ℝ: what it reads differently from the flat decoder, its output space, the
legality-masked objective, and the frontier weights

`Scmd.decode_tree` (`scmd/model/scmd.py:1779-1907`) runs the flat model's decoder stack over a NODE CANVAS and
cross-attends to the encoded TARGET and `BASE` exactly as `decode` does. Modelled here as real functions, with
`ScmdReal.Tensor`'s primitives and `ScmdReal.Arch`'s layers reused unchanged (`DecLayer`, `Attn`, `LN`, `FFN`,
`iterLayers`, `selfAllow`). The deltas, each with its `src`:

1. **The input id is read by range** (`tree_decoder_input`): a vocabulary/core row `E[v]` (`<mask>` at a hole,
   `⟨self⟩`, `<pad>`), a pointer `E[<premise>] + pointer_input(j)` (the flat path's), or a CONSTRUCTOR row
   `tree_cons[c]` — one tied table, input row = output row (D16). `CanvasId`, decoded from the integer by
   `decodeId`.
2. **The decoder PE** (D17): `struct` = `tree_depth[depth] + tree_child[child] + [parent_cons > 0]·tree_cons[pc−1]
   + tree_slot[slot + 1] + Σ_levels [code > 0]·tree_path[level, code − 1]`, or `preorder` = `pos_dec[rank]`
   clamped at `ly − 1` (D9), the rank computed from the STRUCTURE (`tree_structure`), never from storage order.
3. **The self-attention hides pad rows** (`self_mask = canvas_mask`; the flat path passes none) and optionally
   adds a per-layer, per-head bias over `TREE_N_REL = 22` ancestor relations (`anc_bias`, zero-initialised).
   `attnB` is `Attn.apply` with that bias added to the scores; `attnB_zero`: at bias 0 it IS `Attn.apply`, and
   `treeLayer_flat`: with every position real and no bias the tree layer IS `Arch.DecLayer.apply` — so the zero-init
   `anc_bias` model computes the struct-PE model's function, as `scmd.py:1308-1336` claims.
4. **The output space is `[vocab V_out | pointers K | constructors n_cons]`** (`heads.tree_output`): the first
   `V_out + K` columns are the flat head's — tied vocabulary logits (fix 3: `<mask>` excluded), the pointer head
   (absent slots excluded) — and the constructor block `tree_cons · h`, raw. NO legality mask in the model: D10's
   mask (`Scmd.Tree.legalMask`) is applied by the objective and the sampler (`denoiser`'s support).

The objective (`TreeMdlmObjective`, D14) is `Objective.TreeRow` (`ScmdReal/Objective/Variants.lean`) over the
`denoiser` built here; the state, the scored holes and their weights `n · π(v|S)` come from the collate
(`Scmd.Tree.drawArrays`). `frontier_weights_sum`: the weights of one state sum to `n` exactly — so
`loss_sum / denom` is the per-decision NELBO.

Not modelled: the dead-row rule of a causal query whose every earlier key is padding (made permissive and
never scored, `layers.py:243-252` — over ℝ its output is 0 here); the eager-flex refusal (`decode_tree`'s
`RuntimeError`, a property of torch, not of the function). The TreeAr control's "no position reads its own gold"
is `TreeArNoPeekPrefixClaim` (closed, `ScmdReal.Tree.NoPeek.treeArNoPeekPrefix_holds`: no id at or after `p`, no
feature of any kind after `p`); `TreeArNoPeekClaim` is its round-6 special case.
-/

noncomputable section

open Real

namespace ScmdReal.Tree

open ScmdReal ScmdReal.Arch

/-! ## 1. The canvas the decoder reads -/

/-- A canvas position's input id, decoded by range (`tree_decoder_input`): a vocabulary/core row, a resolved
pointer, or a constructor. src: scmd/model/scmd.py:1805-1834 -/
inductive CanvasId (V K nCons : ℕ)
  | tok (v : Fin V)
  | ptr (j : Fin K)
  | cons (c : Fin nCons)

/-- Decode an integer canvas id under a layout: `[0, V_out)` a row, `[V_out, V_out + K)` a pointer (`K ≤ k_max`),
`[cons_base, cons_base + n_cons)` a constructor; anything else (an index id `η_h`, `⟨c⟩`) is `none` — it reaches
`emb` out of range, which raises (`tree_decoder_input`). -/
def decodeId (lay : Scmd.Tree.TreeLayout) (K : ℕ) (x : ℕ) : Option (CanvasId lay.vOut K lay.nCons) :=
  if h : x < lay.vOut then some (.tok ⟨x, h⟩)
  else if h2 : x < lay.vOut + K then some (.ptr ⟨x - lay.vOut, by omega⟩)
  else if h3 : lay.consBase ≤ x ∧ x < lay.consBase + lay.nCons then some (.cons ⟨x - lay.consBase, by omega⟩)
  else none

/-- A revealed constructor's input id decodes to itself (the canvas writes `cons_base + c`). -/
theorem decodeId_cons (lay : Scmd.Tree.TreeLayout) (K : ℕ) (hK : K ≤ lay.kMax) (c : Fin lay.nCons) :
    ∃ c', decodeId lay K (lay.consBase + c) = some (.cons c') ∧ c'.val = c.val := by
  have hb := lay.consBase_gt
  have h1 : ¬ lay.consBase + c.val < lay.vOut := by omega
  have h2 : ¬ lay.consBase + c.val < lay.vOut + K := by omega
  have h3 : lay.consBase ≤ lay.consBase + c.val ∧ lay.consBase + c.val < lay.consBase + lay.nCons := by omega
  refine ⟨⟨c.val, c.isLt⟩, ?_, rfl⟩
  simp [decodeId, h1, h2, h3]

/-- What `tree_structure` / `features` hand the decoder at each position, already decoded: the id, whether the
position is real, the struct-PE indices (each clamped as the batch clamps them; `slotRow` is `slot + 1`, `0` at a
pad; a path level is `none` for code `0`), the pre-order rank (clamped at `Ly − 1`) and the relation bucket of
every pair (`0` where either is a pad). src: scmd/model/scmd.py:1150-1222, 1835-1855; scmd/data/tree/canvas.py:455-515 -/
structure Canvas (L V K nCons nSlots Ly : ℕ) where
  id : Fin L → CanvasId V K nCons
  real : Fin L → Bool
  depth : Fin L → Fin Scmd.Tree.maxDepth
  child : Fin L → Fin Scmd.Tree.maxChild
  parentCons : Fin L → Option (Fin nCons)
  slotRow : Fin L → Fin (nSlots + 1)
  path : Fin L → Fin Scmd.Tree.pathLen → Option (Fin Scmd.Tree.pathCodes)
  rank : Fin L → Fin Ly
  rel : Fin L → Fin L → Fin Scmd.Tree.nRel

/-- What `Scmd.encode` hands the tree decoder (`Encoded`): the cross-attention memory and its mask, the pointer
keys' input (`pooled_j`), the real slots, and `pointer_input(j)` (`a_j + IDX[handle_j]` on the flat path). -/
structure Encoded (Lk K d : ℕ) where
  mem : Seq Lk d
  memKeep : Fin Lk → Bool
  pooled : Fin K → Vec d
  slotReal : Fin K → Bool
  ptrIn : Fin K → Vec d

/-- The v6 encoder's output as the tree decoder would read it (`Arch`'s memory, mask, pooled keys and
`pointer_input`): the only ℝ encoder formalised, and what an A4 tier on the v6 geometry would cross-attend to. -/
def ofArch {h dk nEnc nDec : ℕ} {s : Shape} (P : Params h dk nEnc nDec) (e : Example s) :
    Encoded (s.Lt + s.K * s.Lp) s.K (h * dk) where
  mem := memory P e
  memKeep := memKeep e
  pooled := pooled P e
  slotReal := e.real
  ptrIn j := anchorVec P e j + match e.handle j with
    | some hh => P.IDX hh.castSucc
    | none => 0

/-! ## 2. The tree tables -/

/-- The tree decoder's parameters at width `d = h·dk`: the shared output table `E` (`V` rows, tied) with its
`<premise>` row, `pos_dec` (`Ly` rows, read by the pre-order PE), the decoder stack and `nf`, the pointer head
(`ptr_q`, `ptr_k`, `β`), and the tree tables (D15-D17): `tree_cons` (`n_cons` rows, input = output), `tree_depth`,
`tree_child`, `tree_slot` (`n_slots + 1`), `tree_path` (`PATH_LEN × CODES`), `tree_anc` (`n_dec × h × 22`).
src: scmd/model/scmd.py:1308-1336 -/
structure TreeParams (h dk nDec V nCons nSlots Ly : ℕ) where
  E : Mat V (h * dk)
  premiseRow : Fin V
  Pdec : Mat Ly (h * dk)
  dec : Fin nDec → DecLayer h dk
  decNorm : LN (h * dk)
  Wq : Mat (h * dk) (h * dk)
  Wk : Mat (h * dk) (h * dk)
  β : ℝ
  cons : Mat nCons (h * dk)
  tdepth : Mat Scmd.Tree.maxDepth (h * dk)
  tchild : Mat Scmd.Tree.maxChild (h * dk)
  tslot : Mat (nSlots + 1) (h * dk)
  tpath : Fin Scmd.Tree.pathLen → Mat Scmd.Tree.pathCodes (h * dk)
  anc : Fin nDec → Fin h → Fin Scmd.Tree.nRel → ℝ

/-- `tree_pe`, and `anc_bias`, and whether the decoder is causal (the TreeAr control). -/
inductive Pe
  | struct | preorder
  deriving DecidableEq, Repr

structure TreeCfg where
  pe : Pe := .struct
  ancBias : Bool := false
  causal : Bool := false
  deriving DecidableEq, Repr

variable {h dk nDec V K nCons nSlots Ly L Lk : ℕ}

/-! ## 3. What the decoder reads -/

/-- The input embedding by range: `E[v]`, `E[<premise>] + pointer_input(j)`, or `tree_cons[c]`.
src: scmd/model/scmd.py:1822-1834 -/
def inputEmb (P : TreeParams h dk nDec V nCons nSlots Ly) (enc : Encoded Lk K (h * dk)) :
    CanvasId V K nCons → Vec (h * dk)
  | .tok v => P.E v
  | .ptr j => P.E P.premiseRow + enc.ptrIn j
  | .cons c => P.cons c

/-- The struct PE: depth + child + the parent's constructor row (when it has one) + slot + the path code summed over
levels. src: scmd/model/scmd.py:1835-1850 -/
def structPE (P : TreeParams h dk nDec V nCons nSlots Ly) (c : Canvas L V K nCons nSlots Ly) (i : Fin L) :
    Vec (h * dk) :=
  P.tdepth (c.depth i) + P.tchild (c.child i) +
  (match c.parentCons i with | some pc => P.cons pc | none => 0) + P.tslot (c.slotRow i) +
  ∑ l, match c.path i l with | some code => P.tpath l code | none => 0

/-- The decoder's input at position `i`: the id's row plus the PE. src: scmd/model/scmd.py:1805-1855 -/
def decIn (P : TreeParams h dk nDec V nCons nSlots Ly) (cfg : TreeCfg) (enc : Encoded Lk K (h * dk))
    (c : Canvas L V K nCons nSlots Ly) (i : Fin L) : Vec (h * dk) :=
  inputEmb P enc (c.id i) + match cfg.pe with
    | .struct => structPE P c i
    | .preorder => P.Pdec (c.rank i)

/-- Attention with an additive per-head bias on the scores (`attn_bias`, the boolean mask folded in as `-inf`,
`layers.py:85-89`): `Attn.apply` with `+ bias a i j`. -/
def attnB {hh dk' Lq : ℕ} (p : Attn hh dk') (allow : Fin Lq → Fin Lq → Bool) (bias : Fin hh → Fin Lq → Fin Lq → ℝ)
    (X : Seq Lq (hh * dk')) : Seq Lq (hh * dk') := fun i =>
  let q := splitHeads (h := hh) (dk := dk') (linear p.Wq (X i))
  let k := fun j => splitHeads (h := hh) (dk := dk') (linear p.Wk (X j))
  let v := fun j => splitHeads (h := hh) (dk := dk') (linear p.Wv (X j))
  let heads : Fin hh → Vec dk' := fun a =>
    let w := softmaxOn (allow i) (fun j => dot (q a) (k j a) / Real.sqrt dk' + bias a i j)
    fun cc => ∑ j, w j * v j a cc
  linear p.Wo (mergeHeads heads)

/-- **At bias 0 the biased attention is `Attn.apply`** (self-attention: the keys are the queries). -/
theorem attnB_zero {hh dk' Lq : ℕ} (p : Attn hh dk') (allow : Fin Lq → Fin Lq → Bool) (X : Seq Lq (hh * dk')) :
    attnB p allow (fun _ _ _ => 0) X = p.apply allow X X := by
  funext i
  simp only [attnB, Attn.apply, add_zero]

/-- One tree decoder layer: self-attention over the REAL keys (and, causal, the earlier ones) with the relation bias,
cross-attention into the memory, FFN; pre-LN, residual. src: scmd/model/layers.py:468-494, scmd/model/scmd.py:1897-1902 -/
def treeLayer (p : DecLayer h dk) (causal : Bool) (real : Fin L → Bool) (bias : Fin h → Fin L → Fin L → ℝ)
    (M : Seq Lk (h * dk)) (memKeep : Fin Lk → Bool) (x : Seq L (h * dk)) : Seq L (h * dk) :=
  let a : Seq L (h * dk) := fun i => p.n1.apply (x i)
  let x1 : Seq L (h * dk) := x + attnB p.selfAtt (fun i j => real j && selfAllow causal i j) bias a
  let x2 : Seq L (h * dk) := x1 + p.crossAtt.apply (fun _ j => memKeep j) (fun i => p.n2.apply (x1 i)) M
  x2 + fun i => p.ff.apply (p.n3.apply (x2 i))

/-- **With every position real and no relation bias, the tree layer IS the flat decoder layer.** -/
theorem treeLayer_flat (p : DecLayer h dk) (causal : Bool) (M : Seq Lk (h * dk)) (memKeep : Fin Lk → Bool)
    (x : Seq L (h * dk)) :
    treeLayer p causal (fun _ => true) (fun _ _ _ => 0) M memKeep x = p.apply causal M memKeep x := by
  simp only [treeLayer, DecLayer.apply, Bool.true_and, attnB_zero]

/-- The bias layer `l` adds: `tree_anc[l, a, rel(i, j)]` under `anc_bias`, nothing otherwise.
src: scmd/model/scmd.py:1872-1876, 1899-1901 -/
def ancBias (P : TreeParams h dk nDec V nCons nSlots Ly) (cfg : TreeCfg) (c : Canvas L V K nCons nSlots Ly)
    (l : Fin nDec) : Fin h → Fin L → Fin L → ℝ :=
  fun a i j => if cfg.ancBias then P.anc l a (c.rel i j) else 0

/-- The normalised decoder output `x = nf(dec(…))` at every canvas position. src: scmd/model/scmd.py:1857-1904 -/
def hidden (P : TreeParams h dk nDec V nCons nSlots Ly) (cfg : TreeCfg) (enc : Encoded Lk K (h * dk))
    (c : Canvas L V K nCons nSlots Ly) : Seq L (h * dk) := fun i =>
  P.decNorm.apply (iterLayers nDec
    (fun l => treeLayer (P.dec l) cfg.causal c.real (ancBias P cfg c l) enc.mem enc.memKeep)
    (fun i => decIn P cfg enc c i) i)

/-- **A zero-initialised `anc_bias` computes the no-bias model's function** (`tree_anc` is zeros at init). -/
theorem hidden_anc_zero (P : TreeParams h dk nDec V nCons nSlots Ly) (cfg : TreeCfg) (enc : Encoded Lk K (h * dk))
    (c : Canvas L V K nCons nSlots Ly) (h0 : ∀ l a r, P.anc l a r = 0) :
    hidden P cfg enc c = hidden P { cfg with ancBias := false } enc c := by
  have h1 : ∀ cf : TreeCfg, ∀ l, ancBias P cf c l = fun _ _ _ => 0 := by
    intro cf l; funext a i j; unfold ancBias; split_ifs <;> simp [h0]
  funext i
  simp only [hidden, h1]
  rfl

/-! ## 4. The output space `[vocab | pointers | constructors]` -/

/-- An output index of the tree head. -/
abbrev OutIdx (V K nCons : ℕ) := Fin (V + K + nCons)

/-- The three blocks of an output index. -/
def split3 (o : OutIdx V K nCons) : Fin V ⊕ Fin K ⊕ Fin nCons :=
  match finSumFinEquiv.symm o with
  | .inl vk => match finSumFinEquiv.symm vk with
    | .inl v => .inl v
    | .inr j => .inr (.inl j)
  | .inr c => .inr (.inr c)

/-- The tree head's logits: tied vocabulary `E · x`, the pointer head `(W_q x)·(W_k pooled_j)/√d + β`, and the
constructor block `tree_cons · x`. src: scmd/model/heads.py:260-270, 167-176; scmd/model/scmd.py:1905-1907 -/
def outLogits (P : TreeParams h dk nDec V nCons nSlots Ly) (enc : Encoded Lk K (h * dk)) (x : Vec (h * dk)) :
    Vec (V + K + nCons) := fun o =>
  match split3 o with
  | .inl v => (P.E.mulVec x) v
  | .inr (.inl j) => dot (linear P.Wq x) (linear P.Wk (enc.pooled j)) / Real.sqrt (h * dk : ℕ) + P.β
  | .inr (.inr c) => (P.cons.mulVec x) c

/-- The model's own support (`apply_output_constraints` on the first `V_out + K` columns): every vocabulary id but
`<mask>` (fix 3), every REAL slot's pointer; the constructor block raw (all finite). -/
def baseSupport (enc : Encoded Lk K (h * dk)) (o : OutIdx V K nCons) : Bool :=
  match split3 o with
  | .inl v => decide (v.val ≠ Scmd.Geometry.maskId)
  | .inr (.inl j) => enc.slotReal j
  | .inr (.inr _) => true

/-- `decode_tree`: logits at every position (no legality). -/
def decodeTree (P : TreeParams h dk nDec V nCons nSlots Ly) (cfg : TreeCfg) (enc : Encoded Lk K (h * dk))
    (c : Canvas L V K nCons nSlots Ly) : Fin L → Vec (V + K + nCons) := fun i => outLogits P enc (hidden P cfg enc c i)

/-- An output index as a canvas input id (what a revealed node carries back): `cons_output(c) ↦ cons_base + c`. -/
def ofOut (o : OutIdx V K nCons) : CanvasId V K nCons :=
  match split3 o with
  | .inl v => .tok v
  | .inr (.inl j) => .ptr j
  | .inr (.inr c) => .cons c

/-- **The denoiser the objective and the sampler read**: the canvas's ids from an output-space canvas (`ofOut`), its
structure fixed by the state, and the support = the model's own ∧ D10's legality at each position's slot
(`legal i o`, `Scmd.Tree.legalMask` at `slot i`) — the mask both training and sampling apply (D27).
src: scmd/model/tree_objective.py:116-168 -/
def denoiser (P : TreeParams h dk nDec V nCons nSlots Ly) (cfg : TreeCfg) (enc : Encoded Lk K (h * dk))
    (c : Canvas L V K nCons nSlots Ly) (legal : Fin L → OutIdx V K nCons → Bool) :
    Objective.Denoiser L (V + K + nCons) where
  logits y := decodeTree P cfg enc { c with id := fun i => ofOut (y i) }
  support i o := baseSupport enc o && legal i o

/-- One `TreeMdlmObjective` row: the denoiser, the canvas (output space, `<mask>` at the holes), the gold per scored
hole and its weight `n · π(v|S)` — `Objective.TreeRow`, whose `treeNum`/`treeDen` are the loss sum and the
denominator. src: scmd/model/tree_objective.py:160-222 -/
def treeRow (P : TreeParams h dk nDec V nCons nSlots Ly) (cfg : TreeCfg) (enc : Encoded Lk K (h * dk))
    (c : Canvas L V K nCons nSlots Ly) (legal : Fin L → OutIdx V K nCons → Bool) (canvas : Fin L → OutIdx V K nCons)
    (gold : Fin L → Option (OutIdx V K nCons)) (w : Fin L → ℝ) : Objective.TreeRow L (V + K + nCons) :=
  { net := denoiser P cfg enc c legal, canvas, gold, w }

/-- The TreeAr control's input (`TreeArObjective.shifted`): the canvas ids shifted right by one with `bos` (`<proof>`)
first, every structural feature at its own position. src: scmd/model/tree_objective.py:236-247 -/
def shifted (c : Canvas L V K nCons nSlots Ly) (bos : CanvasId V K nCons) : Canvas L V K nCons nSlots Ly :=
  { c with id := fun i => if hi : i.val = 0 then bos else c.id ⟨i.val - 1, by omega⟩ }

/-- The TreeAr control's no-peek property in its ROUND-6 form — CLOSED (`ScmdReal.Tree.Proofs.treeArNoPeek_holds`;
also `NoPeek.treeArNoPeek_of_prefix`). What it states is narrow: two canvases that agree on EVERY structural feature at
EVERY position and on the whole `rel`, and on the ids before `p`, give the same logits at `p` once shifted — so the
logits read no gold ID at or after `p`. It says nothing about future gold STRUCTURE; `TreeArNoPeekPrefixClaim` does.
src: scmd/model/tree_objective.py:236-247, scmd/model/canvas.py:568-586 -/
def TreeArNoPeekClaim (P : TreeParams h dk nDec V nCons nSlots Ly) (cfg : TreeCfg) (enc : Encoded Lk K (h * dk))
    (bos : CanvasId V K nCons) : Prop :=
  cfg.causal = true → ∀ (c c' : Canvas L V K nCons nSlots Ly) (p : Fin L),
    (∀ i, c.real i = c'.real i ∧ c.depth i = c'.depth i ∧ c.child i = c'.child i ∧ c.parentCons i = c'.parentCons i ∧
      c.slotRow i = c'.slotRow i ∧ c.path i = c'.path i ∧ c.rank i = c'.rank i) → c.rel = c'.rel →
    (∀ i : Fin L, i.val < p.val → c.id i = c'.id i) →
    decodeTree P cfg enc (shifted c bos) p = decodeTree P cfg enc (shifted c' bos) p

/-- **#28 — the TreeAr decoder does not peek** (CLOSED, `ScmdReal.Tree.NoPeek.treeArNoPeekPrefix_holds`): under the
causal mask, the logits of the shifted canvas at `p` read no canvas content after `p` in ANY feature, and no id at
`p`: two canvases agreeing on their ids before `p`, on their structural features (`real`, depth, child, parent
constructor, slot, path, rank) at positions `≤ p`, and on `rel` between positions `≤ p`, give the same logits at `p`,
whatever they hold elsewhere. Position `p`'s OWN structural features are read — `TreeArObjective.shifted` puts each
at its own position by design. This is what lets `TreeArObjective` score all `n` decisions in one pass.
src: scmd/model/tree_objective.py:236-247, scmd/model/canvas.py:568-586 -/
def TreeArNoPeekPrefixClaim (P : TreeParams h dk nDec V nCons nSlots Ly) (cfg : TreeCfg)
    (enc : Encoded Lk K (h * dk)) (bos : CanvasId V K nCons) : Prop :=
  cfg.causal = true → ∀ (c c' : Canvas L V K nCons nSlots Ly) (p : Fin L),
    (∀ i : Fin L, i.val ≤ p.val → c.real i = c'.real i ∧ c.depth i = c'.depth i ∧ c.child i = c'.child i ∧
      c.parentCons i = c'.parentCons i ∧ c.slotRow i = c'.slotRow i ∧ c.path i = c'.path i ∧ c.rank i = c'.rank i) →
    (∀ i j : Fin L, i.val ≤ p.val → j.val ≤ p.val → c.rel i j = c'.rel i j) →
    (∀ i : Fin L, i.val < p.val → c.id i = c'.id i) →
    decodeTree P cfg enc (shifted c bos) p = decodeTree P cfg enc (shifted c' bos) p

/-! ## 5. The weights sum to `n` -/

/-- **One state's `frontier` weights sum to `n`** — so `denom = Σ w = Σ_examples n`, and accumulation over unequal
micro-batches is exact (`tree_objective.py:26-28`). -/
theorem frontier_weights_sum (t : Scmd.Tree.PartialTree) (n : ℕ) (h : t.available ≠ []) :
    (((t.weights n .frontier).getD []).map (·.2)).sum = n := by
  simp only [Scmd.Tree.PartialTree.weights, Scmd.Tree.PartialTree.probs, Option.map_some, Option.getD_some,
    List.map_map]
  have hl : (t.available.length : ℚ) ≠ 0 := by
    have := List.length_pos_iff.mpr h; exact_mod_cast this.ne'
  have : (t.available.map ((fun x : ℕ × ℚ => x.2) ∘ (fun x : ℕ × ℚ => (x.1, (n : ℚ) * x.2)) ∘
      (fun v => (v, (1 : ℚ) / (t.available.length : ℚ))))) =
      List.replicate t.available.length ((n : ℚ) * (1 / t.available.length)) := by
    rw [List.eq_replicate_iff]; simp
  rw [this, List.sum_replicate, nsmul_eq_mul]
  field_simp

/-! ## 6. The sampler's draw over ℝ -/

/-- `TreeSampler._draw` at one hole, `T > 0`: the inverse-CDF draws from the TEMPERED masked distribution
`softmax(masked / T)`; the mask is D10 ∧ real pointer slots ∧ budget (`Scmd.Tree.Sampler.holeMask`). At `T = 0`
the draw is the masked argmax. src: scmd/model/tree_sample.py:553-563 -/
def drawDist {n : ℕ} (mask : Fin n → Bool) (x : Vec n) (T : ℝ) : Vec n := softmaxOn mask (fun o => x o / T)

/-- The confidence a commit is ranked by: the UNTEMPERED probability of the drawn id under the masked
distribution (`ConfidenceSampler`'s ranking). -/
def confidence {n : ℕ} (mask : Fin n → Bool) (x : Vec n) (o : Fin n) : ℝ := softmaxOn mask x o

/-- A masked-out id is never drawn: its tempered probability is exactly 0. -/
theorem drawDist_masked {n : ℕ} (mask : Fin n → Bool) (x : Vec n) (T : ℝ) (o : Fin n) (h : mask o = false) :
    drawDist mask x T o = 0 := by
  simp [drawDist, softmaxOn, h]

end ScmdReal.Tree
