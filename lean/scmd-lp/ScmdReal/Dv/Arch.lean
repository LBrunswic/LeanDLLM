import ScmdReal.Arch
import ScmdReal.Objective
import ScmdReal.Sampler
import ScmdReal.Dv.Layout

/-!
# Dv.Arch — A6's forward pass over ℝ: `dv_encode`, the bind layer, the joint DV heads

The A6 model (`Scmd` with `dv = True`, the tiers `pilot_v6_dv` / `micro_v6_dv` / `small_v6_dv`) as a real
function of one example: its `K` entries (each its head first, R13's stubs included), its target, and a proof canvas
in the JOINT columns `[V_out | K | Lt | Ly | 4]` (`Dv.Layout`) in; logits over those columns and their SUPPORT out
(`-∞` is a `false` in the support, as in `ScmdReal/Arch.lean`).

What the switch makes (`_dv_tier`, `scmd.py:1080-1083`): `n_core = 0` (so `V_out = 2560`), no index pool, no roles
(the segment table is the pre-v5e two rows: `seg[1]` on every entry token, `seg[0]` on the target), no anchoring,
no `pool_own` (an entry pools over its whole real length), `dynamic_size = 2048` (a data contract only, no
parameter), `dv_bind_layer = n_dec / 2`. The DV module's parameters (`DvModule`, `dv.py:174-228`): `kind` (4 × d),
`decl`, `unknown` (d each), `alloc` (d → 4, with bias), `proof_k` (d × d) and `bind` (d × d, zero at init).

The encoder (`dv_encode`, `dv.py:276-374`):
* the SLOT PASS: an entity occurrence reads `KIND[kind] + is_decl · DECL` instead of a vocabulary row, plus its
  position and `seg[1]`; a non-first occurrence adds the layer-0 state of its entity's first occurrence in the entry
  (identity, the binder rule applied to constants); a constant USE adds `UNKNOWN` (no pooled vector exists yet);
  then the shared stack, the final norm, and the masked mean over the entry's real tokens (`pooled`);
* P-5's STUB anchors: a stub entry's vector is the mean memory state over its mentions in the shown entries (and,
  after the target pass, the target), `UNKNOWN` when it has none yet;
* the TARGET PASS: the same input rule with the entry anchors (`ptr_in` of the pooled vectors) as the content of a
  constant use, then the shared stack;
* the LATE anchors: every constant occurrence of the slot memory adds its entry's final vector; the memory is
  `[Enc(target) ; anchored entry tokens]`.

The decoder (`dv_hidden`, `dv.py:425-459`): a canvas position reads its static row, or its entity input
(`KIND[kind] + DECL` at an ALLOCATE) plus an anchor — an entry's `ptr_in(pooled)`, a target binder's
`ptr_in(state)`, an earlier proof binder's layer-0 input (or `UNKNOWN` while that binder is still masked); then the
decoder stack, where at the input of layer `L* = dv_bind_layer` (when `L* > 0`) every proof use with a live binder
adds `bind(x_{L*}[binder])` — **the bind layer** (`DvModule`'s docstring).

The heads (`dv_head_blocks`, `dv.py:462-482`): the tied vocabulary (`<mask>` excluded), the pointer head's bilinear
score against the entries' final pooled keys (absent entries excluded), against the target states (non-binders
excluded) and against the decoder's own final proof states through `proof_k` (the TRAINING rule admits an earlier
position holding a committed declaration or still masked, `proof_candidates`; the SAMPLING rule, D6,
`dv_sampling_mask`, only a committed declaration), and ALLOCATE's four logits.

Idealisations, stated: exact ℝ; the padded slot pass (`slot_pack`'s packed pass and `_compact_memory` drop or
reorder only masked positions, which attention never reads: `Arch.Attn.apply_congr_keys`, `Arch.Attn.apply_perm_keys`
— the same reading as `Arch.SlotPackClaim`); indices out of range (which torch's gather would refuse) are excluded
by the types (`Option (Fin K)` for an entry reference, `Fin` for a canvas column). `α` is R9's scale on `ptr_q`, an
input (`1` on a checkpoint), as in `ScmdReal/Arch.lean`.

Sources (`~/LeanDLLM-lp2`, `47b70ba`): `scmd/model/dv.py:174-507`, `scmd/model/scmd.py:1080-1088, 1336-1362,
1746-1776`, `scmd/model/encoder.py:219-278`, `scmd/model/heads.py:146-185`, `scmd/model/layers.py:185-494`.
-/

noncomputable section

open Real Scmd.Geometry

namespace ScmdReal.Dv

open ScmdReal
open ScmdReal.Arch (EncLayer DecLayer iterLayers maskedMean)

/-! ## Shapes and the joint column space -/

/-- One batch's canvases: `K` entries of width `Lp`, a target of `Lt` positions, a proof canvas of `Ly`. The
positional tables bound them (`pos_enc` has `max(Lt, Lp) = 1024` rows, `pos_dec` `Ly = 512`); `K` is the batch's
own entry count (`k_max` caps nothing under `dv`, `scmd.py:1075`). src: scmd/train/dv.py:94-108 -/
structure Shape where
  K : ℕ
  Lp : ℕ
  Lt : ℕ
  Ly : ℕ
  hLp : Lp ≤ lp
  hLt : Lt ≤ lt
  hLy : Ly ≤ ly

/-- The batch's `DvLayout`. -/
def Shape.layout (s : Shape) : Layout := layoutOf s.K s.Lt s.Ly

/-- The joint output dimension `V_out + K + Lt + Ly + 4`. -/
abbrev nOut (s : Shape) : ℕ := dvVOut + s.K + s.Lt + s.Ly + nKinds

/-- A joint column. -/
abbrev OutId (s : Shape) := Fin (nOut s)

theorem nOut_eq_layout (s : Shape) : nOut s = s.layout.nOut := by
  simp [nOut, Shape.layout, layoutOf, Layout.nOut, Layout.allocBase, Layout.proofBase, Layout.targetBase]

theorem dvVOut_le_nOut (s : Shape) : dvVOut ≤ nOut s := by unfold nOut; omega

instance (s : Shape) : NeZero (nOut s) := ⟨by have := dvVOut_le_nOut s; unfold dvVOut vTok at this; omega⟩

/-- A joint column read as its block, with in-range indices. -/
inductive OutCol (s : Shape)
  | static (v : Fin dvVOut)
  | entry (j : Fin s.K)
  | target (p : Fin s.Lt)
  | proof (q : Fin s.Ly)
  | alloc (a : Fin nKinds)

/-- The block of a joint column (`DvLayout.classes`). -/
def colOf {s : Shape} (x : OutId s) : OutCol s :=
  if h1 : x.val < dvVOut then .static ⟨x.val, h1⟩
  else if h2 : x.val < dvVOut + s.K then .entry ⟨x.val - dvVOut, by omega⟩
  else if h3 : x.val < dvVOut + s.K + s.Lt then .target ⟨x.val - (dvVOut + s.K), by omega⟩
  else if h4 : x.val < dvVOut + s.K + s.Lt + s.Ly then .proof ⟨x.val - (dvVOut + s.K + s.Lt), by omega⟩
  else .alloc ⟨x.val - (dvVOut + s.K + s.Lt + s.Ly), by have := x.isLt; unfold nOut at this; omega⟩

/-- The index form of a block, as `Layout.col` reads a column id. -/
def OutCol.toCol {s : Shape} : OutCol s → Col
  | .static v => .static v.val
  | .entry j => .entry j.val
  | .target p => .target p.val
  | .proof q => .proof q.val
  | .alloc a => .alloc a.val

/-- **The typed block of a column is the layout's**: `colOf` and `Layout.col` agree on every joint column. -/
theorem colOf_toCol {s : Shape} (x : OutId s) : (colOf x).toCol = s.layout.col x.val := by
  have hx := x.isLt
  have hn := nOut_eq_layout s
  have eE : s.layout.entryBase = dvVOut := rfl
  have eT : s.layout.targetBase = dvVOut + s.K := rfl
  have eP : s.layout.proofBase = dvVOut + s.K + s.Lt := rfl
  have eA : s.layout.allocBase = dvVOut + s.K + s.Lt + s.Ly := rfl
  unfold colOf
  split_ifs with h1 h2 h3 h4
  · rw [s.layout.col_static (by omega)]; rfl
  · rw [s.layout.col_entry (by omega) (by omega)]; simp [OutCol.toCol, eE]
  · rw [s.layout.col_target (by omega) (by omega)]; simp [OutCol.toCol, eT]
  · rw [s.layout.col_proof (by omega) (by omega)]; simp [OutCol.toCol, eP]
  · rw [s.layout.col_alloc (by omega) (by omega)]; simp [OutCol.toCol, eA]

/-- `<mask>`, `<pad>`, `<eos>` as joint columns (static ids below `V_out`). -/
def maskOut (s : Shape) : OutId s := ⟨maskId, lt_of_lt_of_le (by decide) (dvVOut_le_nOut s)⟩
def padOut (s : Shape) : OutId s := ⟨padId, lt_of_lt_of_le (by decide) (dvVOut_le_nOut s)⟩
def eosOut (s : Shape) : OutId s := ⟨eosId, lt_of_lt_of_le (by decide) (dvVOut_le_nOut s)⟩

theorem colOf_mask (s : Shape) : colOf (maskOut s) = .static ⟨maskId, by decide⟩ := by
  simp [colOf, maskOut, maskId, dvVOut, vTok]

/-- A committed DECLARATION at a canvas position: an ALLOCATE column (never `<mask>`, a static id). -/
def isDeclCol {s : Shape} (x : OutId s) : Bool :=
  match colOf x with
  | .alloc _ => true
  | _ => false

/-- `isDeclCol` is `Layout.isAlloc` (and so `Layout.isDecl`: an ALLOCATE column is never `<mask>`). -/
theorem isDeclCol_iff {s : Shape} (x : OutId s) : isDeclCol x = s.layout.isAlloc x.val := by
  have hc := colOf_toCol x
  have hi := s.layout.isAlloc_iff x.val
  unfold isDeclCol
  cases h : colOf x with
  | alloc a =>
    rw [h] at hc
    exact (hi.mpr ⟨_, hc.symm⟩).symm
  | static v => rw [h] at hc; exact (Bool.eq_false_iff.mpr fun hh => by obtain ⟨b, hb⟩ := hi.mp hh; rw [← hc] at hb; cases hb).symm
  | entry j => rw [h] at hc; exact (Bool.eq_false_iff.mpr fun hh => by obtain ⟨b, hb⟩ := hi.mp hh; rw [← hc] at hb; cases hb).symm
  | target p => rw [h] at hc; exact (Bool.eq_false_iff.mpr fun hh => by obtain ⟨b, hb⟩ := hi.mp hh; rw [← hc] at hb; cases hb).symm
  | proof q => rw [h] at hc; exact (Bool.eq_false_iff.mpr fun hh => by obtain ⟨b, hb⟩ := hi.mp hh; rw [← hc] at hb; cases hb).symm

/-! ## Parameters -/

/-- Every parameter of an A6 model of width `d = h·dk`. Names follow `Scmd.named_parameters()`: `E = encoder.emb`
(tied output table, `V_out = 2560` rows), `Penc = encoder.pos_enc` (1024 rows), `Pdec = pos_dec` (512), `seg =
encoder.seg` (`n_roles or 2 = 2` rows), the shared encoder stack and its final LN, the decoder and `nf`, the pointer
head's `ptr_in`, `ptr_q`, `ptr_k`, `balance`, and `DvModule`'s `kind`, `decl`, `unknown`, `alloc` (weight and bias),
`proof_k` and `bind`. src: scmd/model/encoder.py:219-222, scmd/model/scmd.py:1233-1260, 1336-1348,
scmd/model/heads.py:146-165, scmd/model/dv.py:202-213 -/
structure Params (h dk nEnc nDec : ℕ) where
  E : Mat dvVOut (h * dk)
  Penc : Mat lt (h * dk)
  Pdec : Mat ly (h * dk)
  seg : Mat 2 (h * dk)
  enc : Fin nEnc → EncLayer h dk
  encNorm : LN (h * dk)
  dec : Fin nDec → DecLayer h dk
  decNorm : LN (h * dk)
  Win : Mat (h * dk) (h * dk)
  Wq : Mat (h * dk) (h * dk)
  Wk : Mat (h * dk) (h * dk)
  β : ℝ
  kind : Mat nKinds (h * dk)
  decl : Vec (h * dk)
  unknown : Vec (h * dk)
  allocW : Mat nKinds (h * dk)
  allocB : Vec nKinds
  proofK : Mat (h * dk) (h * dk)
  bind : Mat (h * dk) (h * dk)

/-- The parameter record of a tier. -/
abbrev TierParams (t : Tier) := Params t.h (Arch.tierDk t) t.nEnc t.nDec

/-- `dv_bind_layer = n_dec // 2` (`_dv_tier`). src: scmd/model/scmd.py:1083 -/
def bindLayerOf (t : Tier) : ℕ := t.nDec / 2

/-! ## One example -/

/-- One row of an A6 batch as `collate_dv` writes it (`dv.py:52-67`'s schema): per entry its static ids (`<pad>` at
an entity), real length, mask and stub flag; per entry token its entity kind (0 a syntax token, 1..4), its
is-declaration flag, the entry declaring it (a constant; `none` = `−1`) and the offset of its entity's first
occurrence in the entry (`none` = `−1`); the target the same way. src: scmd/train/dv.py:109-150 -/
structure Example (s : Shape) where
  prem : Fin s.K → Fin s.Lp → ℕ
  len : Fin s.K → ℕ
  real : Fin s.K → Bool
  stub : Fin s.K → Bool
  pKind : Fin s.K → Fin s.Lp → ℕ
  pDecl : Fin s.K → Fin s.Lp → Bool
  pEntry : Fin s.K → Fin s.Lp → Option (Fin s.K)
  pFirst : Fin s.K → Fin s.Lp → Option (Fin s.Lp)
  target : Fin s.Lt → ℕ
  tMask : Fin s.Lt → Bool
  tKind : Fin s.Lt → ℕ
  tDecl : Fin s.Lt → Bool
  tEntry : Fin s.Lt → Option (Fin s.K)
  tFirst : Fin s.Lt → Option (Fin s.Lt)

variable {h dk nEnc nDec : ℕ} {s : Shape}

/-! ## The input rule -/

/-- The static lookup `emb(id)` (`V_out` rows; an id past them raises in torch and reads `0` here, outside the
domain). src: scmd/model/encoder.py:256-264 -/
def embed (P : Params h dk nEnc nDec) (i : ℕ) : Vec (h * dk) :=
  if hv : i < dvVOut then P.E ⟨i, hv⟩ else 0

/-- `entity_input`: `KIND[kind − 1] + is_decl · DECL` (`(kind − 1).clamp(min = 0)`; a code past 4 raises in torch
and reads `0` here). src: scmd/model/dv.py:225-228 -/
def entityIn (P : Params h dk nEnc nDec) (k : ℕ) (dcl : Bool) : Vec (h * dk) :=
  (if hk : k - 1 < nKinds then P.kind ⟨k - 1, hk⟩ else 0) + (if dcl then P.decl else 0)

/-- A position's layer-0 base: the entity input at an entity occurrence (`kind > 0`), the static row otherwise, plus
its position and segment rows. src: scmd/model/dv.py:309-313, 343-346 -/
def baseIn (P : Params h dk nEnc nDec) (tok k : ℕ) (dcl : Bool) (pos seg : Vec (h * dk)) : Vec (h * dk) :=
  (if 0 < k then entityIn P k dcl else embed P tok) + pos + seg

/-- `_stream_input`: the base, plus — at a non-first occurrence of an entity — the base of its first occurrence in the
stream (identity), plus `content` at every constant USE (an entity occurrence with a declaring entry that is not a
declaration). src: scmd/model/dv.py:259-273 -/
def streamIn {L d : ℕ} {α : Type} (base : Seq L d) (kind : Fin L → ℕ) (decl : Fin L → Bool)
    (entry : Fin L → Option α) (first : Fin L → Option (Fin L)) (content : Fin L → Vec d) : Seq L d := fun p =>
  base p +
    (match first p with
     | some f => if 0 < kind p ∧ f ≠ p then base f else 0
     | none => 0) +
    (if 0 < kind p ∧ (entry p).isSome ∧ decl p = false then content p else 0)

/-- The shared encoder stack, then its final LN (`enc_final_norm`). src: scmd/model/encoder.py:559-565, 633-635 -/
def encStack (P : Params h dk nEnc nDec) {L : ℕ} (keep : Fin L → Bool) (x : Seq L (h * dk)) : Seq L (h * dk) :=
  fun i => P.encNorm.apply (iterLayers nEnc (fun l => (P.enc l).apply keep) x i)

/-! ## The slot pass -/

/-- An entry's real tokens: `p < premise_len`, entry real (`tok_mask`). src: scmd/model/dv.py:299 -/
def slotKeep (e : Example s) (j : Fin s.K) (p : Fin s.Lp) : Bool := decide (p.val < e.len j) && e.real j

/-- An entry token's base: entity or static, `pos_enc[p]`, `seg[1]` (no roles). src: scmd/model/dv.py:307-313 -/
def slotBase (P : Params h dk nEnc nDec) (e : Example s) (j : Fin s.K) : Seq s.Lp (h * dk) := fun p =>
  baseIn P (e.prem j p) (e.pKind j p) (e.pDecl j p) (P.Penc (Fin.castLE (s.hLp.trans Arch.lp_le_lt) p))
    (P.seg ⟨1, by decide⟩)

/-- The slot pass's input: identity in the entry, `UNKNOWN` at every constant use. src: scmd/model/dv.py:314 -/
def slotX (P : Params h dk nEnc nDec) (e : Example s) (j : Fin s.K) : Seq s.Lp (h * dk) :=
  streamIn (slotBase P e j) (e.pKind j) (e.pDecl j) (e.pEntry j) (e.pFirst j) (fun _ => P.unknown)

/-- Entry `j` encoded alone (the `(B·K, Lp)` reshape). src: scmd/model/dv.py:315-320 -/
def slotEnc (P : Params h dk nEnc nDec) (e : Example s) (j : Fin s.K) : Seq s.Lp (h * dk) :=
  encStack P (slotKeep e j) (slotX P e j)

/-- `pooled_j`: the masked mean over the entry's real tokens (`pool_own = False`). src: scmd/model/dv.py:321 -/
def pooled (P : Params h dk nEnc nDec) (e : Example s) (j : Fin s.K) : Vec (h * dk) :=
  maskedMean (slotKeep e j) (slotEnc P e j)

/-! ## P-5: the stub anchors -/

/-- A real stub entry (`entry_stub & premise_mask`). src: scmd/model/dv.py:283 -/
def stubOf (e : Example s) (k : Fin s.K) : Bool := e.stub k && e.real k

/-- A mention of stub `k` in the entries: a constant use (not a declaration) of entry `k` at a real token.
src: scmd/model/dv.py:326-329 -/
def mentM (e : Example s) (j : Fin s.K) (p : Fin s.Lp) (k : Fin s.K) : Bool :=
  decide (0 < e.pKind j p) && !e.pDecl j p && decide (e.pEntry j p = some k) && slotKeep e j p && stubOf e k

/-- Sum and count of the memory states over stub `k`'s mentions in the entries. src: scmd/model/dv.py:330-333 -/
def sSumM (P : Params h dk nEnc nDec) (e : Example s) (k : Fin s.K) : Vec (h * dk) :=
  ∑ j, ∑ p, if mentM e j p k then slotEnc P e j p else 0

def sCntM (e : Example s) (k : Fin s.K) : ℝ := ∑ j, ∑ p, if mentM e j p k then (1 : ℝ) else 0

/-- The anchor of entry `k` during the target pass: a stub with mentions takes their mean, a stub without one
`UNKNOWN`; every other entry `ptr_in(pooled_k)`. src: scmd/model/dv.py:334-339 -/
def vecEnc (P : Params h dk nEnc nDec) (e : Example s) (k : Fin s.K) : Vec (h * dk) :=
  if stubOf e k = true ∧ 0 < sCntM e k then linear P.Win ((sCntM e k)⁻¹ • sSumM P e k)
  else if stubOf e k = true then P.unknown
  else linear P.Win (pooled P e k)

/-! ## The target pass -/

/-- A target position's base: entity or static, `pos_enc[i]`, `seg[0]` (the target role without roles).
src: scmd/model/dv.py:342-346, scmd/model/encoder.py:277-278 -/
def targetBase (P : Params h dk nEnc nDec) (e : Example s) : Seq s.Lt (h * dk) := fun i =>
  baseIn P (e.target i) (e.tKind i) (e.tDecl i) (P.Penc (Fin.castLE s.hLt i)) (P.seg ⟨0, by decide⟩)

/-- The target pass's input: identity, and the declaring entry's anchor at a constant use. src: scmd/model/dv.py:347-348 -/
def targetX (P : Params h dk nEnc nDec) (e : Example s) : Seq s.Lt (h * dk) :=
  streamIn (targetBase P e) e.tKind e.tDecl e.tEntry e.tFirst (fun i =>
    match e.tEntry i with
    | some k => vecEnc P e k
    | none => 0)

/-- The encoded target. src: scmd/model/dv.py:349-351 -/
def targetEnc (P : Params h dk nEnc nDec) (e : Example s) : Seq s.Lt (h * dk) :=
  encStack P e.tMask (targetX P e)

/-! ## The final stub vectors, the late anchors and the memory -/

/-- A mention of stub `k` in the target. src: scmd/model/dv.py:354-356 -/
def mentT (e : Example s) (i : Fin s.Lt) (k : Fin s.K) : Bool :=
  decide (0 < e.tKind i) && !e.tDecl i && decide (e.tEntry i = some k) && e.tMask i && stubOf e k

def sSum (P : Params h dk nEnc nDec) (e : Example s) (k : Fin s.K) : Vec (h * dk) :=
  sSumM P e k + ∑ i, if mentT e i k then targetEnc P e i else 0

def sCnt (e : Example s) (k : Fin s.K) : ℝ := sCntM e k + ∑ i, if mentT e i k then (1 : ℝ) else 0

/-- `pooled_final`: a stub with any mention, in the entries or the target, takes their mean; every other entry its
pooled vector. These are the pointer KEYS and `Encoded.pooled`. src: scmd/model/dv.py:360-361 -/
def pooledFinal (P : Params h dk nEnc nDec) (e : Example s) (k : Fin s.K) : Vec (h * dk) :=
  if stubOf e k = true ∧ 0 < sCnt e k then (sCnt e k)⁻¹ • sSum P e k else pooled P e k

/-- An entry token's memory entry: its encoded state plus, at a real constant occurrence, its entry's final anchor
`ptr_in(pooled_final)`. src: scmd/model/dv.py:362-364 -/
def slotMem (P : Params h dk nEnc nDec) (e : Example s) (j : Fin s.K) (p : Fin s.Lp) : Vec (h * dk) :=
  slotEnc P e j p +
    (if 0 < e.pKind j p ∧ slotKeep e j p = true then
      (match e.pEntry j p with
       | some k => linear P.Win (pooledFinal P e k)
       | none => 0)
    else 0)

/-- Memory positions: the target's, then every entry's in entry-major order. -/
def memEquiv (s : Shape) : Fin s.Lt ⊕ (Fin s.K × Fin s.Lp) ≃ Fin (s.Lt + s.K * s.Lp) :=
  (Equiv.sumCongr (Equiv.refl _) finProdFinEquiv).trans finSumFinEquiv

/-- The cross-attention memory `[Enc(target) ; anchored entry tokens]`. src: scmd/model/dv.py:367-370 -/
def memory (P : Params h dk nEnc nDec) (e : Example s) : Seq (s.Lt + s.K * s.Lp) (h * dk) := fun m =>
  Sum.elim (targetEnc P e) (fun jp => slotMem P e jp.1 jp.2) ((memEquiv s).symm m)

/-- The memory mask: real target tokens, real entry tokens. src: scmd/model/dv.py:368 -/
def memKeep (e : Example s) : Fin (s.Lt + s.K * s.Lp) → Bool := fun m =>
  Sum.elim e.tMask (fun jp => slotKeep e jp.1 jp.2) ((memEquiv s).symm m)

/-- A target position is a STATEMENT BINDER: a real local declaration. src: scmd/model/dv.py:371 -/
def targetBinder (e : Example s) (i : Fin s.Lt) : Bool := e.tDecl i && e.tMask i && isLocalKind (e.tKind i)

/-- An entry's head kind (`p_kind[:, :, 0]`, `0` for a padded entry). src: scmd/model/dv.py:372 -/
def entryKind (e : Example s) (j : Fin s.K) : ℕ :=
  if e.real j then (if hp : 0 < s.Lp then e.pKind j ⟨0, hp⟩ else 0) else 0

/-! ## The decoder: `proof_inputs` and `dv_hidden` -/

/-- A canvas over the joint columns (`<mask>` is the static column `maskId`). -/
abbrev DvCanvas (s : Shape) := Fin s.Ly → OutId s

/-- A proof binder at `q` is LIVE: the canvas holds a committed declaration there. src: scmd/model/dv.py:395-396 -/
def binderLive (y : DvCanvas s) (q : Fin s.Ly) : Bool := isDeclCol (y q)

/-- A proof pointer's kind: its binder's ALLOCATE kind when the binder is live, `1` otherwise.
src: scmd/model/dv.py:397-398 -/
def kindQ (y : DvCanvas s) (q : Fin s.Ly) : ℕ :=
  match colOf (y q) with
  | .alloc a => a.val + 1
  | _ => 1

/-- The kind a canvas position is read with (`proof_inputs`' `kind`). src: scmd/model/dv.py:399-404 -/
def kindAt (e : Example s) (y : DvCanvas s) (t : Fin s.Ly) : ℕ :=
  match colOf (y t) with
  | .static _ => 0
  | .entry j => entryKind e j
  | .target p => e.tKind p
  | .proof q => kindQ y q
  | .alloc a => a.val + 1

/-- The position is an ALLOCATE (`decl`). -/
def declAt (y : DvCanvas s) (t : Fin s.Ly) : Bool :=
  match colOf (y t) with
  | .alloc _ => true
  | _ => false

/-- The static id embedded: the column itself on the static block, `<pad>` at an entity. src: scmd/model/dv.py:388 -/
def tokAt (y : DvCanvas s) (t : Fin s.Ly) : ℕ :=
  match colOf (y t) with
  | .static v => v.val
  | _ => padId

/-- A position's layer-0 decoder input (`xb`): entity or static, plus `pos_dec[t]`. src: scmd/model/dv.py:437-440 -/
def decBase (P : Params h dk nEnc nDec) (e : Example s) (y : DvCanvas s) (t : Fin s.Ly) : Vec (h * dk) :=
  (if 0 < kindAt e y t then entityIn P (kindAt e y t) (declAt y t) else embed P (tokAt y t)) +
    P.Pdec (Fin.castLE s.hLy t)

/-- What a pointer adds at the input: an entry's `ptr_in(pooled_final)`, a target position's `ptr_in(state)`, an
earlier proof binder's layer-0 input (`UNKNOWN` while it is masked). src: scmd/model/dv.py:441-449 -/
def anchorAt (P : Params h dk nEnc nDec) (e : Example s) (y : DvCanvas s) (t : Fin s.Ly) : Vec (h * dk) :=
  match colOf (y t) with
  | .entry j => linear P.Win (pooledFinal P e j)
  | .target p => linear P.Win (targetEnc P e p)
  | .proof q => if binderLive y q then decBase P e y q else P.unknown
  | _ => 0

/-- The decoder's input. -/
def decIn (P : Params h dk nEnc nDec) (e : Example s) (y : DvCanvas s) : Seq s.Ly (h * dk) := fun t =>
  decBase P e y t + anchorAt P e y t

/-- The binder a proof use copies from at the bind layer: its target `q` when that binder is live.
src: scmd/model/dv.py:454 (`copy = in_p & binder_live`) -/
def copyRef (y : DvCanvas s) (t : Fin s.Ly) : Option (Fin s.Ly) :=
  match colOf (y t) with
  | .proof q => if binderLive y q then some q else none
  | _ => none

/-- **The bind layer's copy**: every proof use with a live binder adds `bind(x[binder])`. src: scmd/model/dv.py:457 -/
def bindStep (P : Params h dk nEnc nDec) (y : DvCanvas s) (x : Seq s.Ly (h * dk)) : Seq s.Ly (h * dk) := fun t =>
  x t + (match copyRef y t with
    | some q => linear P.bind (x q)
    | none => 0)

/-- The copy runs at the input of layer `L*` when `L* > 0` (`bind` exists only then). src: scmd/model/dv.py:209, 456 -/
def bindAt (Lstar : ℕ) (l : Fin nDec) : Bool := decide (0 < Lstar ∧ l.val = Lstar)

/-- Decoder layer `l`, with the copy before it at `L*`. src: scmd/model/dv.py:455-458 -/
def decLayerAt (P : Params h dk nEnc nDec) (Lstar : ℕ) (e : Example s) (y : DvCanvas s) (l : Fin nDec)
    (x : Seq s.Ly (h * dk)) : Seq s.Ly (h * dk) :=
  (P.dec l).apply false (memory P e) (memKeep e) (if bindAt Lstar l then bindStep P y x else x)

/-- **`dv_hidden`**: the decoder's final-normed state over a canvas. src: scmd/model/dv.py:425-459 -/
def decHidden (P : Params h dk nEnc nDec) (Lstar : ℕ) (e : Example s) (y : DvCanvas s) : Seq s.Ly (h * dk) :=
  fun t => P.decNorm.apply (iterLayers nDec (decLayerAt P Lstar e y) (decIn P e y) t)

/-! ## The heads -/

/-- The pointer query `α · ptr_q(h)` (`α`: R9's scale, `1` on a checkpoint). -/
def query (P : Params h dk nEnc nDec) (α : ℝ) (x : Vec (h * dk)) : Vec (h * dk) := linear (α • P.Wq) x

/-- One bilinear pointer score `(α ptr_q h)·key / √d + balance`. src: scmd/model/heads.py:174-175, dv.py:474-479 -/
def ptrScore (P : Params h dk nEnc nDec) (α : ℝ) (x key : Vec (h * dk)) : ℝ :=
  dot (query P α x) key / Real.sqrt (h * dk : ℕ) + P.β

/-- **The joint logits** at position `t` over `[V_out | K | Lt | Ly | 4]`: the tied vocabulary, the pointer head
against the entries' final pooled keys (`ptr_k`), against the target states (`ptr_k`), against the decoder's own
final proof states (`proof_k`), and ALLOCATE's affine head. src: scmd/model/dv.py:462-490 -/
def jointLogits (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (e : Example s) (y : DvCanvas s) (t : Fin s.Ly) :
    Vec (nOut s) := fun c =>
  let H := decHidden P Lstar e y
  match colOf c with
  | .static v => P.E.mulVec (H t) v
  | .entry j => ptrScore P α (H t) (linear P.Wk (pooledFinal P e j))
  | .target p => ptrScore P α (H t) (linear P.Wk (targetEnc P e p))
  | .proof q => ptrScore P α (H t) (linear P.proofK (H q))
  | .alloc a => P.allocW.mulVec (H t) a + P.allocB a

/-- **The TRAINING support** (`dv_decode`): every static id but `<mask>`; a real entry; a statement binder; an
EARLIER proof position holding a committed declaration or still masked (`proof_candidates(resolved_only = False)`,
R14); every ALLOCATE. src: scmd/model/dv.py:410-422, 470-481 -/
def supportTrain (e : Example s) (y : DvCanvas s) (t : Fin s.Ly) (c : OutId s) : Bool :=
  match colOf c with
  | .static v => v.val != maskId
  | .entry j => e.real j
  | .target p => targetBinder e p
  | .proof q => decide (q < t) && (isDeclCol (y q) || (y q).val == maskId)
  | .alloc _ => true

/-- **The SAMPLING support** (D6, `dv_sampling_mask` over `dv_decode`): a proof pointer only at an earlier COMMITTED
declaration. src: scmd/model/dv.py:493-499 -/
def supportSample (e : Example s) (y : DvCanvas s) (t : Fin s.Ly) (c : OutId s) : Bool :=
  match colOf c with
  | .proof q => decide (q < t) && isDeclCol (y q)
  | _ => supportTrain e y t c

/-! ## The network as the objective's and the sampler's denoiser -/

/-- The objective's denoiser for one scored row: the logits of any canvas, and the training support read on the
row's NOISY canvas `yN` (the one the objective scores, `score_positions`). src: scmd/model/objective.py:1036-1046 -/
def objNet (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (e : Example s) (yN : DvCanvas s) :
    Objective.Denoiser s.Ly (nOut s) where
  logits y t := jointLogits P α Lstar e y t
  support t := supportTrain e yN t

/-- A sampler canvas (`none` = `<mask>`) as a joint canvas. -/
def fillMask (c : Sampler.Canvas s.Ly (nOut s)) : DvCanvas s := fun t => (c t).getD (maskOut s)

/-- The sampler's denoiser: the logits on the canvas with `<mask>` at every masked position, the SAMPLING support.
src: scmd/model/dv_sample.py:110-114 -/
def sampNet (P : Params h dk nEnc nDec) (α : ℝ) (Lstar : ℕ) (e : Example s) : Sampler.Denoiser s.Ly (nOut s) where
  logits c t := jointLogits P α Lstar e (fillMask c) t
  support c t := supportSample e (fillMask c) t

/-! ## Support facts -/

/-- `<mask>` is never in either support. -/
theorem supportTrain_mask (e : Example s) (y : DvCanvas s) (t : Fin s.Ly) : supportTrain e y t (maskOut s) = false := by
  simp [supportTrain, colOf_mask]

theorem supportSample_mask (e : Example s) (y : DvCanvas s) (t : Fin s.Ly) :
    supportSample e y t (maskOut s) = false := by
  simp [supportSample, colOf_mask, supportTrain]

/-- **D6 is a refinement**: the sampling support is contained in the training support. -/
theorem supportSample_le (e : Example s) (y : DvCanvas s) (t : Fin s.Ly) (c : OutId s)
    (h : supportSample e y t c = true) : supportTrain e y t c = true := by
  unfold supportSample at h
  unfold supportTrain
  cases hc : colOf c with
  | proof q =>
    rw [hc] at h
    simp only [Bool.and_eq_true, decide_eq_true_eq] at h
    simp [h.1, h.2]
  | _ => rw [hc] at h; try simpa only [supportTrain, hc] using h

/-- **A local is used after its binder**: no proof pointer at a position `q ≥ t` is ever supported at `t`. -/
theorem supportTrain_proof_lt (e : Example s) (y : DvCanvas s) (t : Fin s.Ly) (c : OutId s) (q : Fin s.Ly)
    (hc : colOf c = .proof q) (h : supportTrain e y t c = true) : q < t := by
  simp only [supportTrain, hc, Bool.and_eq_true, decide_eq_true_eq] at h
  exact h.1

/-- **D6 at sampling**: a supported proof pointer names an earlier position holding a committed declaration. -/
theorem supportSample_proof_decl (e : Example s) (y : DvCanvas s) (t : Fin s.Ly) (c : OutId s) (q : Fin s.Ly)
    (hc : colOf c = .proof q) (h : supportSample e y t c = true) : q < t ∧ isDeclCol (y q) = true := by
  simp only [supportSample, hc, Bool.and_eq_true, decide_eq_true_eq] at h
  exact h

/-- An absent entry's pointer is outside both supports. -/
theorem supportTrain_absent (e : Example s) (y : DvCanvas s) (t : Fin s.Ly) (c : OutId s) (j : Fin s.K)
    (hc : colOf c = .entry j) (hj : e.real j = false) : supportTrain e y t c = false := by
  simp [supportTrain, hc, hj]

/-- A target position that is not a statement binder is never pointed at. -/
theorem supportTrain_nonbinder (e : Example s) (y : DvCanvas s) (t : Fin s.Ly) (c : OutId s) (p : Fin s.Lt)
    (hc : colOf c = .target p) (hp : targetBinder e p = false) : supportTrain e y t c = false := by
  simp [supportTrain, hc, hp]

/-- **At the all-`<mask>` canvas (`t = 1`, where every reverse trajectory starts) no proof column is in the
sampling support**: the pointer block a position can use is exactly the example's entries and statement binders —
what `dv_r9_calibrate` counts as the declarations (`dv.py:583-588`). -/
theorem supportSample_allMask_proof (e : Example s) (t : Fin s.Ly) (c : OutId s) (q : Fin s.Ly)
    (hc : colOf c = .proof q) : supportSample e (fun _ => maskOut s) t c = false := by
  have hm : isDeclCol (maskOut s) = false := by simp [isDeclCol, colOf_mask]
  simp [supportSample, hc, hm]

/-- The training support at the vocabulary block is every id but `<mask>`, so it is never empty (`V_out ≥ 2`):
`softmaxOn` is a distribution at every position. -/
theorem supportTrain_nonempty (e : Example s) (y : DvCanvas s) (t : Fin s.Ly) :
    ∃ c, supportTrain e y t c = true := by
  refine ⟨padOut s, ?_⟩
  simp [supportTrain, colOf, padOut, padId, maskId, dvVOut, vTok]

theorem supportSample_nonempty (e : Example s) (y : DvCanvas s) (t : Fin s.Ly) :
    ∃ c, supportSample e y t c = true := by
  refine ⟨padOut s, ?_⟩
  simp [supportSample, supportTrain, colOf, padOut, padId, maskId, dvVOut, vTok]

/-! ## The bind layer -/

/-- With `bind = 0` (its init, `DvModule.init_`) the copy adds nothing. -/
theorem bindStep_zero (P : Params h dk nEnc nDec) (hb : P.bind = 0) (y : DvCanvas s) (x : Seq s.Ly (h * dk)) :
    bindStep P y x = x := by
  funext t
  simp only [bindStep]
  cases copyRef y t <;> simp [hb, linear]

/-- **At init the model is the identity-only one** (`bind` starts at zero, `DvModule`'s docstring): with `bind = 0`
the decoder's state does not depend on which layer copies. -/
theorem decHidden_bind_zero (P : Params h dk nEnc nDec) (hb : P.bind = 0) (L L' : ℕ) (e : Example s)
    (y : DvCanvas s) : decHidden P L e y = decHidden P L' e y := by
  have : ∀ Ls, decLayerAt P Ls e y = fun l x => (P.dec l).apply false (memory P e) (memKeep e) x := by
    intro Ls; funext l x
    unfold decLayerAt
    split <;> simp [bindStep_zero P hb]
  unfold decHidden
  rw [this L, this L']

/-- `L* = 0` copies nothing (`bind` is not built): the identity-only model. -/
theorem decLayerAt_bind0 (P : Params h dk nEnc nDec) (e : Example s) (y : DvCanvas s) (l : Fin nDec)
    (x : Seq s.Ly (h * dk)) : decLayerAt P 0 e y l x = (P.dec l).apply false (memory P e) (memKeep e) x := by
  simp [decLayerAt, bindAt]

/-- The registered DV tiers copy at a layer strictly inside the stack (`0 < L* < n_dec`, `ScmdConfig`'s check
`0 ≤ dv_bind_layer < n_dec`, `scmd.py:537-539`). -/
theorem bindLayer_inside : ∀ t ∈ [pilotV6, microV6, smallV6], 0 < bindLayerOf t ∧ bindLayerOf t < t.nDec := by
  decide

end ScmdReal.Dv
