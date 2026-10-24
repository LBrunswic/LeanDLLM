import ScmdReal.Tensor
import ScmdReal.Optim
import ScmdReal.Objective
import Scmd.Geometry

/-!
# Arch — the gen-1 forward pass over ℝ

The v6 gen-1 model (`Scmd` with a `PILOT_V6` / `MICRO_V6` / `SMALL_V6` config) as a real function: one example,
its `K` premise slots and its noisy proof canvas in; logits over the joint output space `[0, V_out + K)` and the
SUPPORT of the softmax out. `-∞` does not exist over ℝ, so every place the Python writes `-inf` (absent slots, the
`<mask>` id) is a `false` in the support and `softmaxOn` excludes it.

What is modelled (the v6 switches, `scmd/model/scmd.py:1049-1054` on `PILOT_V5E`'s `scmd.py:984-987`, every one
of them ON; the full `ScmdConfig` record, the 43-key registry and the switch values are `ScmdReal/Arch/Tiers.lean`,
whose `ArchConfig.Modelled` is exactly this list and holds for `pilot_v6` / `micro_v6` / `small_v6` only):

* `index_pool = H = 1024`, `n_roles = 11`, `anchor = "late"`, `pool_own`, `core_shown`, `n_core = 500`;
* `slot_pack` is modelled by the PADDED path: over ℝ the packed pass equals it on every real position and only
  drops or reorders masked ones (`encoder.py:361-406`). The key fact is proved here as `Attn.apply_congr_keys`
  (attention reads a key only where the mask admits it) and `Attn.apply_perm_keys` (key order is irrelevant);
* `enc_final_norm = True`, `dual_key = False`, `null_channel = False`, `ptr_gate = False`, `encoder_kind = "set"`,
  `sig_bag = False`, `target_pointers = False`, `tree = False`, `dv = False`, `dropout_dec = 0` (all defaults of
  `ScmdConfig`, `scmd.py:212-436`). The A4 tree decoder (`tree`, `scmd.py:385-404`) and the A6 DV module (`dv`,
  `scmd.py:427-434`) are NOT modelled; their objectives are named in `ScmdReal/Objective/Variants.lean`;
* `causal` is a parameter: `false` for the diffusion arms, `true` for A5's matched AR arm (`ar40m-v6.toml`).

Also here: the parameter sites with what the AdamW decay mask reads of each (`ParamSite`), the pointer auxiliary's
slot BCE (`ptrAuxMean`, for `ptr_aux_weight > 0`), and R9's init specification (`R9MassSpec`; the bisection solve
itself, `heads.py:403-486`, is not modelled — `α` below is its output, `1` on a checkpoint).

Sources: `scmd/model/scmd.py` (`Scmd.decoder_input`/`core_input`/`pointer_input`/`_decoder_hidden`/`decode`,
1650-1745), `scmd/model/encoder.py` (`SetEncoder`, 177-641), `scmd/model/layers.py` (`masked_mean`,
`MultiHeadAttention`, `EncoderLayer`, `DecoderLayer`, 185-494), `scmd/model/heads.py` (`PointerHead`,
`apply_output_constraints`, 131-257), all at `47b70ba`.

The headline theorem is `forward_equivariant`: permuting the premise slots (with their roles, lengths, handles)
and relabelling the canvas's pointer ids by the same `σ` leaves the vocabulary logits unchanged and permutes the
pointer logits and the support by `σ`. It is proved from the shape, as the Python claims (`encoder.py:1-12`):
each slot is encoded alone, every cross-slot interaction is a sum over slots or over memory keys.
-/

noncomputable section

open Real Scmd.Geometry

namespace ScmdReal.Arch

/-! ## Shapes -/

/-- The table positions a batch can use: the encoder's shared positional table is `max(Lt, Lp) = Lt` rows
(`encoder.py:220`). -/
theorem lp_le_lt : lp ≤ lt := by decide

/-- One batch's canvas shape. Each axis is the bucketed length of a length-bucketed micro-batch, bounded by the
frozen geometry (`v5e.contract`, `scmd/train/v5e.py:208-296`; `Scmd.decoder_input` refuses `Ly' > Ly`,
`scmd.py:1666-1667`). src: scmd/model/encoder.py:409-418, scmd/model/scmd.py:1666-1667 -/
structure Shape where
  /-- target canvas `Lt' ≤ 1024` -/
  Lt : ℕ
  /-- proof canvas `Ly' ≤ 512` -/
  Ly : ℕ
  /-- presented slots `K ≤ k_max = 128` -/
  K : ℕ
  /-- slot width `Lp' ≤ 256` -/
  Lp : ℕ
  hLt : Lt ≤ lt
  hLy : Ly ≤ ly
  hK : K ≤ kMax
  hLp : Lp ≤ lp

/-! ## Layers -/

/-- One encoder layer: pre-LN self-attention then pre-LN FFN, both residual. src: scmd/model/layers.py:417-434 -/
structure EncLayer (h dk : ℕ) where
  n1 : LN (h * dk)
  att : Attn h dk
  n2 : LN (h * dk)
  ff : FFN (h * dk) (ffMult * (h * dk))

/-- `x += Att(LN₁ x)` with the key padding mask `keep`; `x += FFN(LN₂ x)`. The fused `kv` projection of the Python
is `Attn.Wk`/`Attn.Wv` (its two row halves). src: scmd/model/layers.py:432-434 -/
def EncLayer.apply {h dk L : ℕ} (p : EncLayer h dk) (keep : Fin L → Bool) (x : Seq L (h * dk)) :
    Seq L (h * dk) :=
  let a : Seq L (h * dk) := fun i => p.n1.apply (x i)
  let x1 : Seq L (h * dk) := x + p.att.apply (fun _ j => keep j) a a
  x1 + fun i => p.ff.apply (p.n2.apply (x1 i))

/-- One decoder layer: self-attention, cross-attention into the memory, FFN; all pre-LN and residual.
src: scmd/model/layers.py:437-494 -/
structure DecLayer (h dk : ℕ) where
  n1 : LN (h * dk)
  selfAtt : Attn h dk
  n2 : LN (h * dk)
  crossAtt : Attn h dk
  n3 : LN (h * dk)
  ff : FFN (h * dk) (ffMult * (h * dk))

/-- The decoder self-attention mask: none (every proof position, `<pad>` included, is a key), or causal `j ≤ i` for
the A5 arm (`_sdpa_mask`'s `tril(diagonal = k_len - q_len)` with `q_len = k_len`). src: scmd/model/layers.py:230-260 -/
def selfAllow {L : ℕ} (causal : Bool) (i j : Fin L) : Bool := !causal || decide (j ≤ i)

/-- `x += SelfAtt(LN₁ x)`; `x += CrossAtt(LN₂ x, M, memKeep)`; `x += FFN(LN₃ x)`. Dropout is `0`.
src: scmd/model/layers.py:468-494 -/
def DecLayer.apply {h dk L Lk : ℕ} (p : DecLayer h dk) (causal : Bool) (M : Seq Lk (h * dk))
    (memKeep : Fin Lk → Bool) (x : Seq L (h * dk)) : Seq L (h * dk) :=
  let a : Seq L (h * dk) := fun i => p.n1.apply (x i)
  let x1 : Seq L (h * dk) := x + p.selfAtt.apply (selfAllow causal) a a
  let x2 : Seq L (h * dk) := x1 + p.crossAtt.apply (fun _ j => memKeep j) (fun i => p.n2.apply (x1 i)) M
  x2 + fun i => p.ff.apply (p.n3.apply (x2 i))

/-- Apply `n` layers in order `0, 1, …, n-1` (an `nn.ModuleList` loop).
src: scmd/model/encoder.py:559-560, scmd/model/scmd.py:1727-1728 -/
def iterLayers {α : Type} : (n : ℕ) → (Fin n → α → α) → α → α
  | 0, _, x => x
  | n + 1, f, x => iterLayers n (fun i => f i.succ) (f 0 x)

/-- The masked mean: the mean over the positions `m` admits, exactly `0` when it admits none (fix 2).
src: scmd/model/layers.py:185-204 -/
def maskedMean {L n : ℕ} (m : Fin L → Bool) (x : Seq L n) : Vec n :=
  let c : ℕ := (Finset.univ.filter (fun p => m p = true)).card
  fun k => if c = 0 then 0 else (∑ p, if m p then x p k else 0) / c

/-! ## Parameters -/

/-- Every parameter of a v6 gen-1 model of width `d = h·dk`. Names follow `Scmd.named_parameters()`:
`E = encoder.emb` (tied output table, `V_out` rows), `IDX = encoder.index` (`H + 1` rows, the last is `⟨c⟩`),
`Penc = encoder.pos_enc` (`max(Lt, Lp) = 1024` rows), `Pdec = pos_dec` (`Ly = 512`), `seg = encoder.seg` (the role
table, 11 rows), `U = encoder.unanchored`, `enc`/`encNorm` the shared stack and its final LN, `dec`/`decNorm` the
decoder and `nf`, `Win Wq Wk β` = `ptr.ptr_in`, `ptr.ptr_q`, `ptr.ptr_k`, `ptr.balance`.
src: scmd/model/scmd.py:1233-1260, scmd/model/encoder.py:219-253, scmd/model/heads.py:146-165 -/
structure Params (h dk nEnc nDec : ℕ) where
  E : Mat vOut (h * dk)
  IDX : Mat (indexPool + 1) (h * dk)
  Penc : Mat lt (h * dk)
  Pdec : Mat ly (h * dk)
  seg : Mat nRoles (h * dk)
  U : Vec (h * dk)
  enc : Fin nEnc → EncLayer h dk
  encNorm : LN (h * dk)
  dec : Fin nDec → DecLayer h dk
  decNorm : LN (h * dk)
  Win : Mat (h * dk) (h * dk)
  Wq : Mat (h * dk) (h * dk)
  Wk : Mat (h * dk) (h * dk)
  β : ℝ

/-- The head width of a tier, `d / h`. -/
def tierDk (t : Tier) : ℕ := t.d / t.h

/-- The parameter record of a tier. -/
abbrev TierParams (t : Tier) := Params t.h (tierDk t) t.nEnc t.nDec

/-- Every tier's width is exactly `h · dk`, so `TierParams t` is a model of width `t.d`. -/
theorem tier_width : ∀ t ∈ tiers, t.h * tierDk t = t.d := by decide

/-! ## One example -/

/-- `ROLE_TARGET`, the role row the target stream reads. src: scmd/model/encoder.py:69, 277-278 -/
def roleTarget : Fin nRoles := ⟨1, by decide⟩

/-- One example as the collate hands it to `Scmd.encode` (`target`, `target_mask`, `premise`, `premise_len`,
`premise_mask`, `premise_own_len`, `premise_role`, `slot_handle`), ids as `Nat` read through `Geometry.kind`.
`handle j = none` is the Python's `-1`. src: scmd/model/encoder.py:409-418 -/
structure Example (s : Shape) where
  target : Fin s.Lt → ℕ
  targetMask : Fin s.Lt → Bool
  prem : Fin s.K → Fin s.Lp → ℕ
  len : Fin s.K → ℕ
  ownLen : Fin s.K → ℕ
  real : Fin s.K → Bool
  role : Fin s.K → Fin nRoles
  handle : Fin s.K → Option (Fin indexPool)

variable {h dk nEnc nDec : ℕ} {s : Shape}

/-! ## Ids, read through `Geometry.kind` -/

/-- A core id (`[V_tok, V_out)`), the `is_core` test of `_anchor_core`. src: scmd/model/encoder.py:302-312 -/
def isCore (i : ℕ) : Bool := decide (kind i = .core)

/-- The handle `h` of an index token `η_h` (`kind i = .index h`), `none` for every other id (`⟨c⟩` included: it is
never anchored). src: scmd/model/encoder.py:317-327 -/
def handleOf (i : ℕ) : Option (Fin indexPool) :=
  if hi : indexBase ≤ i ∧ i - indexBase < indexPool then some ⟨i - indexBase, hi.2⟩ else none

/-- `handleOf` agrees with `Geometry.kind`. -/
theorem handleOf_isSome_iff (i : ℕ) : (handleOf i).isSome = true ↔ ∃ a, kind i = .index a := by
  have e1 : indexBase = 3188 := by decide
  have e2 : outDim = 3188 := by decide
  have e3 : overflowId = 4212 := by decide
  have e4 : vOut = 3060 := by decide
  have e5 : indexPool = 1024 := rfl
  have e6 : vTok = 2560 := rfl
  have e7 : nSpecial = 8 := rfl
  unfold handleOf kind
  split_ifs <;> simp only [Option.isSome_some, Option.isSome_none, exists_const, true_iff, false_iff,
    IdKind.index.injEq, exists_eq', Bool.false_eq_true] <;> omega

/-- The input embedding, `SetEncoder._embed`: `E[i]` below `V_out`, `IDX[i - η₀]` for an index id or `⟨c⟩`. A pointer
id or an id past `⟨c⟩` raises in Python; here it reads `0` (never reached under the collate's contract).
src: scmd/model/encoder.py:256-268 -/
def embed (P : Params h dk nEnc nDec) (i : ℕ) : Vec (h * dk) :=
  if hv : i < vOut then P.E ⟨i, hv⟩
  else if hx : indexBase ≤ i ∧ i - indexBase < indexPool + 1 then P.IDX ⟨i - indexBase, hx.2⟩
  else 0

/-! ## The slot pass -/

/-- The slot's real tokens: `p < premise_len j`, slot real (`tok_mask`). src: scmd/model/encoder.py:487 -/
def slotKeep (e : Example s) (j : Fin s.K) (p : Fin s.Lp) : Bool := decide (p.val < e.len j) && e.real j

/-- The pooled tokens under `pool_own`: the first `min(own_len, len)` tokens of a real slot.
src: scmd/model/encoder.py:566-571 -/
def ownKeep (e : Example s) (j : Fin s.K) (p : Fin s.Lp) : Bool :=
  decide (p.val < min (e.ownLen j) (e.len j)) && e.real j

/-- A slot position's encoder input: `embed(premise) + P_enc[p] + seg[role_j]`.
src: scmd/model/encoder.py:548-552, 270-275 -/
def slotIn (P : Params h dk nEnc nDec) (e : Example s) (j : Fin s.K) : Seq s.Lp (h * dk) := fun p =>
  embed P (e.prem j p) + P.Penc (Fin.castLE (s.hLp.trans lp_le_lt) p) + P.seg (e.role j)

/-- The shared encoder: `n_enc` layers with key mask `keep`, then the final LN on every position.
src: scmd/model/encoder.py:559-565, 633-635 -/
def encStack (P : Params h dk nEnc nDec) {L : ℕ} (keep : Fin L → Bool) (x : Seq L (h * dk)) :
    Seq L (h * dk) :=
  fun i => P.encNorm.apply (iterLayers nEnc (fun l => (P.enc l).apply keep) x i)

/-- Slot `j` encoded ALONE (the `(B·K, Lp)` reshape). src: scmd/model/encoder.py:555-565 -/
def slotEnc (P : Params h dk nEnc nDec) (e : Example s) (j : Fin s.K) : Seq s.Lp (h * dk) :=
  encStack P (slotKeep e j) (slotIn P e j)

/-- The pointer key of slot `j`, `pooled_j`: the masked mean over its own statement (`pool_own`); exactly `0` for an
absent slot. src: scmd/model/encoder.py:567-577 -/
def pooled (P : Params h dk nEnc nDec) (e : Example s) (j : Fin s.K) : Vec (h * dk) :=
  maskedMean (ownKeep e j) (slotEnc P e j)

/-- `a_j = ptr_in(pooled_j)`, slot `j` read as an input (the handle table's rows).
src: scmd/model/encoder.py:617-621, scmd/model/heads.py:178-185 -/
def anchorVec (P : Params h dk nEnc nDec) (e : Example s) (j : Fin s.K) : Vec (h * dk) :=
  linear P.Win (pooled P e j)

/-- The handles the REAL slots carry (a padded slot's is masked to `-1`). src: scmd/model/encoder.py:611-614 -/
def shown (e : Example s) (j : Fin s.K) : Option (Fin indexPool) := if e.real j then e.handle j else none

/-- The late anchor of handle `hh`: the sum of `a_j` over the real slots carrying it (one, by the collate's
distinctness check), or `U` when no slot does (named but not shown). src: scmd/model/encoder.py:329-343 -/
def anchorH (P : Params h dk nEnc nDec) (e : Example s) (hh : Fin indexPool) : Vec (h * dk) :=
  if ∃ j, shown e j = some hh then ∑ j, (if shown e j = some hh then anchorVec P e j else 0) else P.U

/-- The core id a real slot opens with (`core_shown`), `none` otherwise. src: scmd/model/encoder.py:296-300 -/
def slotCore (e : Example s) (j : Fin s.K) : Option ℕ :=
  if hp : 0 < s.Lp then
    (if e.real j && isCore (e.prem j ⟨0, hp⟩) then some (e.prem j ⟨0, hp⟩) else none)
  else none

/-- The core anchor of core id `c`: `Σ a_j` over the slots showing `c`, `0` when none does (`x` kept).
src: scmd/model/encoder.py:302-315 -/
def coreAnchor (P : Params h dk nEnc nDec) (e : Example s) (c : ℕ) : Vec (h * dk) :=
  ∑ j, (if slotCore e j = some c then anchorVec P e j else 0)

/-- What an id adds through late anchoring: the handle anchor at `η_h`, the core anchor at a core id, `0` else.
src: scmd/model/encoder.py:329-343, 302-315, 615-627 -/
def anchorTerm (P : Params h dk nEnc nDec) (e : Example s) (i : ℕ) : Vec (h * dk) :=
  (match handleOf i with
    | some hh => anchorH P e hh
    | none => 0) +
  (if isCore i then coreAnchor P e i else 0)

/-! ## The target pass and the memory -/

/-- A target position's encoder input: `embed(t_i) + anchors + P_enc[i] + seg[ROLE_TARGET]` (no live mask: masked
target positions are never read). src: scmd/model/encoder.py:578-584, 615-631 -/
def targetIn (P : Params h dk nEnc nDec) (e : Example s) : Seq s.Lt (h * dk) := fun i =>
  embed P (e.target i) + anchorTerm P e (e.target i) + P.Penc (Fin.castLE s.hLt i) + P.seg roleTarget

/-- The encoded target, through the SAME stack. src: scmd/model/encoder.py:631-635 -/
def targetEnc (P : Params h dk nEnc nDec) (e : Example s) : Seq s.Lt (h * dk) :=
  encStack P e.targetMask (targetIn P e)

/-- A slot's memory entry: its encoded token plus, at a live position, the anchors added AFTER encoding.
src: scmd/model/encoder.py:606-627 -/
def slotMem (P : Params h dk nEnc nDec) (e : Example s) (j : Fin s.K) (p : Fin s.Lp) : Vec (h * dk) :=
  slotEnc P e j p + (if slotKeep e j p then anchorTerm P e (e.prem j p) else 0)

/-- Memory positions: the target's, then every slot's in slot-major order (`view(b, k*lp, d)`; `(j, p) ↦ j·Lp + p`).
src: scmd/model/encoder.py:606, 637 -/
def memEquiv (s : Shape) : Fin s.Lt ⊕ (Fin s.K × Fin s.Lp) ≃ Fin (s.Lt + s.K * s.Lp) :=
  (Equiv.sumCongr (Equiv.refl _) finProdFinEquiv).trans finSumFinEquiv

/-- The cross-attention memory `[Enc(target) ; anchored slot tokens]`. src: scmd/model/encoder.py:606, 636-641 -/
def memory (P : Params h dk nEnc nDec) (e : Example s) : Seq (s.Lt + s.K * s.Lp) (h * dk) := fun m =>
  Sum.elim (targetEnc P e) (fun jp => slotMem P e jp.1 jp.2) ((memEquiv s).symm m)

/-- The memory mask: real target tokens, real slot tokens. src: scmd/model/encoder.py:607, 638 -/
def memKeep (e : Example s) : Fin (s.Lt + s.K * s.Lp) → Bool := fun m =>
  Sum.elim e.targetMask (fun jp => slotKeep e jp.1 jp.2) ((memEquiv s).symm m)

/-! ## The decoder and the head -/

/-- The joint output space `[0, V_out) ⊕ [V_out, V_out + K)` as Lean reads it. -/
abbrev OutId (s : Shape) := Fin (vOut + s.K)

/-- `<premise>` as a row of `E` (what a pointer id is looked up as). src: scmd/model/heads.py:229-242 -/
def premiseRow : Fin vOut := ⟨premiseId, by decide⟩

/-- The decoder's input at proof position `i` holding `y`: an ordinary id is `E[y] + P_dec[i]` (plus, for a core id,
the core anchor of the slot showing it); a pointer `V_out + j` is `E[<premise>] + a_j + IDX[handle_j]` (no handle
row when the slot has none — `core_shown`) `+ P_dec[i]`. An index id can never be a canvas id: the canvas ranges
over the output space. src: scmd/model/scmd.py:1650-1705, scmd/model/encoder.py:280-294 -/
def decIn (P : Params h dk nEnc nDec) (e : Example s) (i : Fin s.Ly) (y : OutId s) : Vec (h * dk) :=
  P.Pdec (Fin.castLE s.hLy i) +
  match finSumFinEquiv.symm y with
  | .inl v => P.E v + (if isCore v.val then coreAnchor P e v.val else 0)
  | .inr j => P.E premiseRow + anchorVec P e j +
      (match e.handle j with
        | some hh => P.IDX hh.castSucc
        | none => 0)

/-- The decoder stack's normalised output `h_i = LN(dec out)`. src: scmd/model/scmd.py:1707-1729 -/
def decHidden (P : Params h dk nEnc nDec) (causal : Bool) (e : Example s) (y : Fin s.Ly → OutId s) :
    Seq s.Ly (h * dk) := fun i =>
  P.decNorm.apply
    (iterLayers nDec (fun l => (P.dec l).apply causal (memory P e) (memKeep e)) (fun i => decIn P e i (y i)) i)

/-- Vocabulary logits, tied: `ℓᵛ = E · h` (no `√d`). src: scmd/model/scmd.py:1738-1741 -/
def vocabLogits (P : Params h dk nEnc nDec) (x : Vec (h * dk)) : Vec vOut := P.E.mulVec x

/-- Pointer logits, `(α W_q h)·(W_k pooled_j)/√d + β`. `α` is R9's scale on `ptr_q` (`heads.py:405-486`,
`scmd.py:1534-1540`), an INPUT: `1` for a checkpoint, whose `ptr_q` already carries it.
src: scmd/model/heads.py:167-176 -/
def ptrLogits (P : Params h dk nEnc nDec) (α : ℝ) (e : Example s) (x : Vec (h * dk)) : Vec s.K := fun j =>
  dot (linear (α • P.Wq) x) (linear P.Wk (pooled P e j)) / Real.sqrt (h * dk : ℕ) + P.β

/-- The joint logits over `V_out + K`. src: scmd/model/heads.py:244-257 -/
def jointLogits (P : Params h dk nEnc nDec) (α : ℝ) (e : Example s) (x : Vec (h * dk)) : Vec (vOut + s.K) :=
  fun k => Sum.elim (vocabLogits P x) (ptrLogits P α e x) (finSumFinEquiv.symm k)

/-- The softmax support: every vocabulary id but `<mask>` (fix 3), every REAL slot's pointer (absent slots are
`-inf`). src: scmd/model/heads.py:176, 244-257 -/
def support (e : Example s) : OutId s → Bool := fun k =>
  Sum.elim (fun v => decide (v.val ≠ maskId)) e.real (finSumFinEquiv.symm k)

/-- What one forward pass returns: logits and support per proof position. -/
structure Out (s : Shape) where
  logits : Fin s.Ly → Vec (vOut + s.K)
  support : Fin s.Ly → OutId s → Bool

/-- `Scmd.forward`: encode once, decode the canvas, both heads. src: scmd/model/scmd.py:1909-1920 -/
def forward (P : Params h dk nEnc nDec) (α : ℝ) (causal : Bool) (e : Example s) (y : Fin s.Ly → OutId s) :
    Out s where
  logits i := jointLogits P α e (decHidden P causal e y i)
  support _ := support e

/-- The output distribution at position `i`. -/
def probs (o : Out s) (i : Fin s.Ly) : Vec (vOut + s.K) := softmaxOn (o.support i) (o.logits i)

/-! ## Support facts -/

/-- Outside its support a `softmaxOn` is exactly `0` (the ℝ reading of a `-inf` logit). -/
theorem softmaxOn_out {n : ℕ} (S : Fin n → Bool) (x : Vec n) (i : Fin n) (hi : S i = false) :
    softmaxOn S x i = 0 := by
  simp [softmaxOn, hi]

/-- The id of pointer `j`. -/
def ptrId (j : Fin s.K) : OutId s := finSumFinEquiv (.inr j)

/-- An absent slot's pointer is outside the support. -/
theorem support_absent (e : Example s) (j : Fin s.K) (hj : e.real j = false) : support e (ptrId j) = false := by
  simp [support, ptrId, hj]

/-- … so it carries probability exactly `0`. -/
theorem probs_absent (P : Params h dk nEnc nDec) (α : ℝ) (c : Bool) (e : Example s) (y : Fin s.Ly → OutId s)
    (i : Fin s.Ly) (j : Fin s.K) (hj : e.real j = false) : probs (forward P α c e y) i (ptrId j) = 0 := by
  exact softmaxOn_out _ _ _ (support_absent e j hj)

/-- `<mask>` is never in the support. -/
theorem support_mask (e : Example s) : support e (finSumFinEquiv (.inl ⟨maskId, by decide⟩)) = false := by
  simp only [support, Equiv.symm_apply_apply, Sum.elim_inl]
  decide

/-- `<mask>` carries probability exactly `0` at every position. -/
theorem probs_mask (P : Params h dk nEnc nDec) (α : ℝ) (c : Bool) (e : Example s) (y : Fin s.Ly → OutId s)
    (i : Fin s.Ly) : probs (forward P α c e y) i (finSumFinEquiv (.inl ⟨maskId, by decide⟩)) = 0 := by
  exact softmaxOn_out _ _ _ (support_mask e)

/-- An absent slot pools to exactly `0` (fix 2's contract: "zero pooled means absent"). -/
theorem pooled_absent (P : Params h dk nEnc nDec) (e : Example s) (j : Fin s.K) (hj : e.real j = false) :
    pooled P e j = 0 := by
  funext k
  have hc : (Finset.univ.filter (fun p => ownKeep e j p = true)).card = 0 := by
    simp [ownKeep, hj]
  simp only [pooled, maskedMean, hc, ite_true, Pi.zero_apply]

/-! ## Attention ignores key order and masked keys -/

theorem softmaxOn_perm {n : ℕ} (S : Fin n → Bool) (x : Vec n) (pm : Equiv.Perm (Fin n)) :
    softmaxOn (fun j => S (pm j)) (fun j => x (pm j)) = fun j => softmaxOn S x (pm j) := by
  funext i
  unfold softmaxOn
  rw [Equiv.sum_comp pm (fun j => if S j then exp (x j) else 0)]

/-- Attention is invariant under a permutation of its keys (with their mask). -/
theorem Attn.apply_perm_keys {hh dk Lq Lk : ℕ} (p : Attn hh dk) (allow : Fin Lq → Fin Lk → Bool)
    (X : Seq Lq (hh * dk)) (M : Seq Lk (hh * dk)) (pm : Equiv.Perm (Fin Lk)) :
    p.apply (fun i j => allow i (pm j)) X (fun j => M (pm j)) = p.apply allow X M := by
  funext i
  simp only [Attn.apply]
  congr 2
  funext a c
  rw [softmaxOn_perm (allow i) (fun j => dot (splitHeads (h := hh) (dk := dk) (linear p.Wq (X i)) a)
    (splitHeads (h := hh) (dk := dk) (linear p.Wk (M j)) a) / Real.sqrt dk) pm]
  exact Equiv.sum_comp pm (fun j => softmaxOn (allow i) (fun j => dot (splitHeads (h := hh) (dk := dk)
    (linear p.Wq (X i)) a) (splitHeads (h := hh) (dk := dk) (linear p.Wk (M j)) a) / Real.sqrt dk) j *
    splitHeads (h := hh) (dk := dk) (linear p.Wv (M j)) a c)

theorem softmaxOn_congr {n : ℕ} (S : Fin n → Bool) (x x' : Vec n) (hx : ∀ j, S j = true → x j = x' j) :
    softmaxOn S x = softmaxOn S x' := by
  funext i
  unfold softmaxOn
  have hsum : (∑ j, if S j then exp (x j) else 0) = ∑ j, if S j then exp (x' j) else 0 :=
    Finset.sum_congr rfl fun j _ => by by_cases hj : S j <;> simp [hj, hx]
  by_cases hi : S i <;> simp [hi, hx, hsum]

/-- Attention reads a key only where the mask admits it: memories agreeing on admitted keys give the same output.
This is why `slot_pack` (which recomputes or drops masked positions only) is the padded path over ℝ. -/
theorem Attn.apply_congr_keys {hh dk Lq Lk : ℕ} (p : Attn hh dk) (keep : Fin Lk → Bool)
    (X : Seq Lq (hh * dk)) (M M' : Seq Lk (hh * dk)) (hM : ∀ j, keep j = true → M j = M' j) :
    p.apply (fun _ j => keep j) X M = p.apply (fun _ j => keep j) X M' := by
  funext i
  simp only [Attn.apply]
  congr 2
  funext a c
  rw [softmaxOn_congr keep _ (fun j => dot (splitHeads (h := hh) (dk := dk) (linear p.Wq (X i)) a)
    (splitHeads (h := hh) (dk := dk) (linear p.Wk (M' j)) a) / Real.sqrt dk) (fun j hj => by rw [hM j hj])]
  refine Finset.sum_congr rfl fun j _ => ?_
  by_cases hj : keep j
  · rw [hM j hj]
  · simp [softmaxOn, hj]

/-! ## Slot-permutation equivariance -/

/-- Present the same slots in the order `σ`: the slot now at `σ j` is the one that was at `j`. -/
def Example.permute (σ : Equiv.Perm (Fin s.K)) (e : Example s) : Example s where
  target := e.target
  targetMask := e.targetMask
  prem := fun j => e.prem (σ.symm j)
  len := fun j => e.len (σ.symm j)
  ownLen := fun j => e.ownLen (σ.symm j)
  real := fun j => e.real (σ.symm j)
  role := fun j => e.role (σ.symm j)
  handle := fun j => e.handle (σ.symm j)

/-- Relabel the pointer ids by `σ`, fixing every vocabulary id. -/
def relabel (σ : Equiv.Perm (Fin s.K)) : Equiv.Perm (OutId s) :=
  finSumFinEquiv.symm.trans ((Equiv.sumCongr (Equiv.refl _) σ).trans finSumFinEquiv)

/-- The memory permutation induced by `σ`. -/
def memPerm (σ : Equiv.Perm (Fin s.K)) : Equiv.Perm (Fin (s.Lt + s.K * s.Lp)) :=
  (memEquiv s).symm.trans
    ((Equiv.sumCongr (Equiv.refl _) (Equiv.prodCongr σ.symm (Equiv.refl _))).trans (memEquiv s))

section perm
variable (P : Params h dk nEnc nDec) (σ : Equiv.Perm (Fin s.K)) (e : Example s)

theorem pooled_permute (j : Fin s.K) : pooled P (e.permute σ) j = pooled P e (σ.symm j) := rfl

theorem anchorVec_permute (j : Fin s.K) : anchorVec P (e.permute σ) j = anchorVec P e (σ.symm j) := rfl

theorem anchorH_permute (hh : Fin indexPool) : anchorH P (e.permute σ) hh = anchorH P e hh := by
  have hex : (∃ j, shown (e.permute σ) j = some hh) ↔ ∃ j, shown e j = some hh :=
    ⟨fun ⟨j, hj⟩ => ⟨σ.symm j, hj⟩, fun ⟨j, hj⟩ => ⟨σ j, by simpa [shown, Example.permute] using hj⟩⟩
  have hsum : (∑ j, if shown (e.permute σ) j = some hh then anchorVec P (e.permute σ) j else 0) =
      ∑ j, if shown e j = some hh then anchorVec P e j else 0 :=
    Equiv.sum_comp σ.symm (fun j => if shown e j = some hh then anchorVec P e j else 0)
  unfold anchorH
  by_cases hc : ∃ j, shown e j = some hh
  · rw [ite_eq_left (hex.2 hc), ite_eq_left hc, hsum]
  · rw [ite_eq_right (fun h' => hc (hex.1 h')), ite_eq_right hc]

theorem coreAnchor_permute (c : ℕ) : coreAnchor P (e.permute σ) c = coreAnchor P e c :=
  Equiv.sum_comp σ.symm (fun j => if slotCore e j = some c then anchorVec P e j else 0)

theorem anchorTerm_permute (i : ℕ) : anchorTerm P (e.permute σ) i = anchorTerm P e i := by
  unfold anchorTerm
  rw [coreAnchor_permute]
  cases handleOf i with
  | none => rfl
  | some hh => simp only [anchorH_permute]

theorem targetEnc_permute : targetEnc P (e.permute σ) = targetEnc P e := by
  have : targetIn P (e.permute σ) = targetIn P e := by
    funext i
    simp only [targetIn, anchorTerm_permute]
    rfl
  unfold targetEnc
  rw [this]
  rfl

theorem slotMem_permute (j : Fin s.K) (p : Fin s.Lp) :
    slotMem P (e.permute σ) j p = slotMem P e (σ.symm j) p := by
  unfold slotMem
  rw [anchorTerm_permute]
  rfl

theorem memory_permute : memory P (e.permute σ) = fun m => memory P e (memPerm σ m) := by
  funext m
  unfold memory memPerm
  simp only [Equiv.trans_apply, Equiv.symm_apply_apply]
  rcases hm : (memEquiv s).symm m with t | ⟨j, p⟩
  · simp [targetEnc_permute]
  · simp [slotMem_permute]

theorem memKeep_permute : memKeep (e.permute σ) = fun m => memKeep e (memPerm σ m) := by
  funext m
  unfold memKeep memPerm
  simp only [Equiv.trans_apply, Equiv.symm_apply_apply]
  rcases hm : (memEquiv s).symm m with t | ⟨j, p⟩
  · rfl
  · rfl

theorem decIn_permute (i : Fin s.Ly) (y : OutId s) :
    decIn P (e.permute σ) i (relabel σ y) = decIn P e i y := by
  unfold decIn relabel
  simp only [Equiv.trans_apply, Equiv.symm_apply_apply]
  rcases finSumFinEquiv.symm y with v | j
  · simp [coreAnchor_permute]
  · simp only [Equiv.sumCongr_apply, Sum.map_inr]
    rw [anchorVec_permute, Equiv.symm_apply_apply]
    simp [Example.permute]

theorem decHidden_permute (causal : Bool) (y : Fin s.Ly → OutId s) :
    decHidden P causal (e.permute σ) (fun i => relabel σ (y i)) = decHidden P causal e y := by
  have hin : (fun i => decIn P (e.permute σ) i (relabel σ (y i))) = fun i => decIn P e i (y i) := by
    funext i; exact decIn_permute P σ e i (y i)
  have hl : (fun l => ((P.dec l).apply causal (memory P (e.permute σ)) (memKeep (e.permute σ)) :
        Seq s.Ly (h * dk) → Seq s.Ly (h * dk))) =
      fun l => ((P.dec l).apply causal (memory P e) (memKeep e) : Seq s.Ly (h * dk) → Seq s.Ly (h * dk)) := by
    funext l x
    rw [memory_permute, memKeep_permute]
    unfold DecLayer.apply
    simp only
    rw [Attn.apply_perm_keys (P.dec l).crossAtt (fun _ j => memKeep e j) _ (memory P e) (memPerm σ)]
  unfold decHidden
  rw [hin, hl]

theorem jointLogits_permute (α : ℝ) (x : Vec (h * dk)) (k : OutId s) :
    jointLogits P α (e.permute σ) x (relabel σ k) = jointLogits P α e x k := by
  unfold jointLogits relabel
  rw [Equiv.trans_apply, Equiv.trans_apply, Equiv.symm_apply_apply]
  rcases finSumFinEquiv.symm k with v | j
  · rw [Equiv.sumCongr_apply, Sum.map_inl, Equiv.refl_apply, Sum.elim_inl, Sum.elim_inl]
  · rw [Equiv.sumCongr_apply, Sum.map_inr, Sum.elim_inr, Sum.elim_inr]
    unfold ptrLogits
    rw [pooled_permute, Equiv.symm_apply_apply]

theorem support_permute (k : OutId s) : support (e.permute σ) (relabel σ k) = support e k := by
  unfold support relabel
  rw [Equiv.trans_apply, Equiv.trans_apply, Equiv.symm_apply_apply]
  rcases finSumFinEquiv.symm k with v | j
  · rw [Equiv.sumCongr_apply, Sum.map_inl, Equiv.refl_apply, Sum.elim_inl, Sum.elim_inl]
  · rw [Equiv.sumCongr_apply, Sum.map_inr, Sum.elim_inr, Sum.elim_inr]
    show e.real (σ.symm (σ j)) = e.real j
    rw [Equiv.symm_apply_apply]

/-- **Slot-permutation equivariance.** Permuting the slots by `σ` and relabelling the canvas's pointer ids by `σ`
gives, at every proof position, the same logit at the relabelled id and the same support. -/
theorem forward_equivariant (α : ℝ) (causal : Bool) (y : Fin s.Ly → OutId s) (i : Fin s.Ly) (k : OutId s) :
    (forward P α causal (e.permute σ) (fun i => relabel σ (y i))).logits i (relabel σ k) =
        (forward P α causal e y).logits i k ∧
      (forward P α causal (e.permute σ) (fun i => relabel σ (y i))).support i (relabel σ k) =
        (forward P α causal e y).support i k := by
  refine ⟨?_, support_permute σ e k⟩
  unfold forward
  dsimp only
  rw [decHidden_permute, jointLogits_permute]

/-- Corollary: vocabulary logits are unchanged. -/
theorem vocab_invariant (α : ℝ) (causal : Bool) (y : Fin s.Ly → OutId s) (i : Fin s.Ly) (v : Fin vOut) :
    (forward P α causal (e.permute σ) (fun i => relabel σ (y i))).logits i (finSumFinEquiv (.inl v)) =
      (forward P α causal e y).logits i (finSumFinEquiv (.inl v)) := by
  have h := (forward_equivariant P σ e α causal y i (finSumFinEquiv (.inl v))).1
  simpa [relabel] using h

/-- Corollary: the pointer logit of slot `σ j` after the permutation is that of slot `j` before. -/
theorem pointer_equivariant (α : ℝ) (causal : Bool) (y : Fin s.Ly → OutId s) (i : Fin s.Ly) (j : Fin s.K) :
    (forward P α causal (e.permute σ) (fun i => relabel σ (y i))).logits i (ptrId (σ j)) =
      (forward P α causal e y).logits i (ptrId j) := by
  have h := (forward_equivariant P σ e α causal y i (ptrId j)).1
  simpa [relabel, ptrId] using h

end perm

/-! ## `slot_pack` -/

/-- A slot's real length on the packed path: `min(premise_len, Lp)` for a real slot, `0` for a padded one. -/
def slotLen (e : Example s) (j : Fin s.K) : ℕ := if e.real j then min (e.len j) s.Lp else 0

theorem slotLen_le (e : Example s) (j : Fin s.K) : slotLen e j ≤ s.Lp := by
  unfold slotLen; split_ifs <;> omega

/-- The packed slot pass (`slot_pack`, `encoder.py:361-406`): the slot's real tokens alone, no key mask. -/
def slotEncPacked (P : Params h dk nEnc nDec) (e : Example s) (j : Fin s.K) : Seq (slotLen e j) (h * dk) :=
  encStack P (fun _ => true) (fun p => slotIn P e j (Fin.castLE (slotLen_le e j) p))

/-- **Closed** (#14, `ScmdReal.Arch.Proofs.slotPack_holds`): the packed pass equals the padded one at every real
token — attention reads only admitted keys (`Attn.apply_congr_keys`) and the admitted keys of the padded pass are
exactly the packed sequence, so an `Lp`-key attention restricts to its `slotLen`-key prefix. -/
def SlotPackClaim : Prop :=
  ∀ (h dk nEnc nDec : ℕ) (s : Shape) (P : Params h dk nEnc nDec) (e : Example s) (j : Fin s.K)
    (p : Fin (slotLen e j)), slotEncPacked P e j p = slotEnc P e j (Fin.castLE (slotLen_le e j) p)

/-! ## The parameter sites and the decay mask -/

/-- Every parameter tensor of `Params`, by the module it belongs to in `Scmd.named_parameters()`.
src: scmd/model/scmd.py:1233-1260, scmd/model/encoder.py:219-253, scmd/model/layers.py:325-331, 417-470,
scmd/model/heads.py:146-165 -/
inductive ParamSite
  | E | IDX | Penc | Pdec | seg | U
  | encLN | encAttn | encFF | encNorm
  | decLN | decAttn | decFF | decNorm
  | ptrIn | ptrQ | ptrK | balance
  deriving Repr, DecidableEq

/-- What the decay mask reads of a site: rank and module kind. The five tables are `nn.Embedding`s, `U` and `β`
plain parameters (ranks 1 and 0), every attention / FFN / pointer matrix a bias-free `nn.Linear`.
src: scmd/train/loop.py:362-387 -/
def ParamSite.info : ParamSite → Optim.TensorInfo
  | .E | .IDX | .Penc | .Pdec | .seg => ⟨2, .embedding⟩
  | .U => ⟨1, .other⟩
  | .encLN | .encNorm | .decLN | .decNorm => ⟨1, .layerNorm⟩
  | .encAttn | .encFF | .decAttn | .decFF | .ptrIn | .ptrQ | .ptrK => ⟨2, .other⟩
  | .balance => ⟨0, .other⟩

/-- **The decayed sites are exactly the Linear matrices**: attention, FFN and the three pointer projections. -/
theorem decays_iff (p : ParamSite) :
    Optim.decays p.info = true ↔ p ∈ [.encAttn, .encFF, .decAttn, .decFF, .ptrIn, .ptrQ, .ptrK] := by
  cases p <;> decide

/-- The sites the Muon hybrid moves to Muon (`optim.muon_params`: the 2-D Linear weights of the encoder and decoder
LAYER STACKS — the fused `kv` is ONE matrix there). src: scmd/train/optim.py:40-53 -/
def ParamSite.muon : ParamSite → Bool
  | .encAttn | .encFF | .decAttn | .decFF => true
  | _ => false

/-! ## The pointer auxiliary (`ptr_aux_weight > 0`) -/

/-- The target summary: the masked mean of the encoded target. src: scmd/model/objective.py:675-678 -/
def targetSummary (P : Params h dk nEnc nDec) (e : Example s) : Vec (h * dk) :=
  maskedMean e.targetMask (targetEnc P e)

/-- A slot's auxiliary score: the pointer head at the target summary. src: scmd/model/objective.py:679 -/
def auxScore (P : Params h dk nEnc nDec) (e : Example s) (j : Fin s.K) : ℝ :=
  ptrLogits P 1 e (targetSummary P e) j

/-- A slot is gold iff some proof position carries its pointer id `V_out + j` (labels, not a collate key).
src: scmd/model/objective.py:668-673 -/
def goldSlot (proof : Fin s.Ly → ℕ) (j : Fin s.K) : Prop := ∃ i, proof i = vOut + j.val

open scoped Classical in
/-- One row's BCE sum over its real slots, and their count. src: scmd/model/objective.py:680-682 -/
def ptrAuxSum (P : Params h dk nEnc nDec) (e : Example s) (proof : Fin s.Ly → ℕ) : ℝ :=
  ∑ j, if e.real j then bceWithLogits (auxScore P e j) (if goldSlot proof j then 1 else 0) else 0

def ptrAuxCount (e : Example s) : ℕ := (Finset.univ.filter (fun j => e.real j = true)).card

/-- A micro-batch's auxiliary `aux`: the mean BCE over every real slot of every row (`Objective.MicroScored.aux`). -/
def ptrAuxMean (P : Params h dk nEnc nDec) (rows : List ((s : Shape) × Example s × (Fin s.Ly → ℕ))) : ℝ :=
  (rows.map (fun r => ptrAuxSum P r.2.1 r.2.2)).sum / ((rows.map (fun r => ptrAuxCount r.2.1)).sum : ℝ)

theorem ptrAuxSum_nonneg (P : Params h dk nEnc nDec) (e : Example s) (proof : Fin s.Ly → ℕ) :
    0 ≤ ptrAuxSum P e proof := by
  unfold ptrAuxSum
  refine Finset.sum_nonneg fun j _ => ?_
  split_ifs <;> first | exact le_refl 0 | exact bceWithLogits_nonneg _ _ (by norm_num) (by norm_num)

/-! ## R9: the init's pointer mass -/

/-- The pointer half's total probability at a position (`pointer_mass`). src: scmd/model/heads.py:295-302 -/
def pointerMass (o : Out s) (i : Fin s.Ly) : ℝ := ∑ j : Fin s.K, probs o i (ptrId j)

/-- The exchangeable mass `K/(V_out + K)`. src: scmd/model/heads.py:317-323 -/
def exchangeableMass (vO K : ℕ) : ℝ := (K : ℝ) / (vO + K)

/-- At the v6 geometry (`K = k_max = 128`, `V_out = 3060`): `128/3188 ≈ 0.04015` (`Geometry.r9PointerMass`). -/
theorem exchangeableMass_v6 : exchangeableMass vOut kMax = 128 / 3188 ∧
    ((r9PointerMass.1 : ℝ) / r9PointerMass.2 = exchangeableMass vOut kMax) := by
  constructor
  · simp only [exchangeableMass, vOut, vTok, nCore, kMax]; norm_num
  · simp only [exchangeableMass, r9PointerMass, vOut, vTok, nCore, kMax]; push_cast; ring

/-- The all-`<mask>` canvas (`y_noisy` of the calibration batch, the `t = 1` endpoint). -/
def maskCanvas (s : Shape) : Fin s.Ly → OutId s := fun _ => finSumFinEquiv (.inl ⟨maskId, by decide⟩)

/-- **R9's mass specification on the initial parameters** (fix 6, `scmd.py:1480-1556`): on the calibration batch
(`_calibration_batch`, seeded off the init generator, `scmd.py:1364-1402`), at the all-mask canvas, the mean pointer
mass is `r9_target_ratio · K/(V_out + K)`. A property the Gpu model's `initOf` is to satisfy; the bisection that
achieves it (and the argmax-rate plateau, `heads.py:424-486`) is NOT modelled, so this is a specification, not a
theorem about any computed init. -/
def R9MassSpec (P : Params h dk nEnc nDec) (cal : List ((s : Shape) × Example s)) (target : ℝ) : Prop :=
  (cal.map (fun r => ∑ i, pointerMass (forward P 1 false r.2 (maskCanvas r.1)) i)).sum =
    target * ((cal.map (fun r => r.1.Ly)).sum : ℝ)

/-! ## The A5 decoder is causal -/

/-- A sequence map whose output at `i` reads its input at positions `j ≤ i` only. -/
def PrefixDet {L a b : ℕ} (f : Seq L a → Seq L b) : Prop :=
  ∀ x x' : Seq L a, ∀ i, (∀ j : Fin L, j ≤ i → x j = x' j) → f x i = f x' i

theorem PrefixDet.pointwise {L a b : ℕ} (g : Fin L → Vec a → Vec b) :
    PrefixDet (fun (x : Seq L a) i => g i (x i)) := fun x x' i h => by simp only [h i le_rfl]

theorem PrefixDet.comp {L a b c : ℕ} {f : Seq L a → Seq L b} {g : Seq L b → Seq L c} (hf : PrefixDet f)
    (hg : PrefixDet g) : PrefixDet (fun x => g (f x)) := fun x x' i h =>
  hg (f x) (f x') i fun j hj => hf x x' j fun k hk => h k (le_trans hk hj)

theorem PrefixDet.residual {L a : ℕ} {f : Seq L a → Seq L a} (hf : PrefixDet f) :
    PrefixDet (fun x => x + f x) := fun x x' i h => by
  simp only [Pi.add_apply, h i le_rfl, hf x x' i h]

/-- Causal self-attention is prefix-determined: query `i` reads keys `j ≤ i` only. -/
theorem selfAttn_prefixDet {hh dk L : ℕ} (p : Attn hh dk) :
    PrefixDet (fun (A : Seq L (hh * dk)) => p.apply (selfAllow true) A A) := by
  intro A A' i h
  simp only [Attn.apply]
  have hi := h i le_rfl
  congr 2
  funext a c
  have hallow : ∀ j, selfAllow true i j = true → A j = A' j := fun j hj => h j (by simpa [selfAllow] using hj)
  rw [softmaxOn_congr (selfAllow true i) _
    (fun j => dot (splitHeads (h := hh) (dk := dk) (linear p.Wq (A' i)) a)
      (splitHeads (h := hh) (dk := dk) (linear p.Wk (A' j)) a) / Real.sqrt dk)
    (fun j hj => by rw [hi, hallow j hj])]
  refine Finset.sum_congr rfl fun j _ => ?_
  by_cases hj : selfAllow true i j = true
  · rw [hallow j hj]
  · simp [softmaxOn, Bool.eq_false_iff.mpr hj]

/-- Cross-attention into a fixed memory is prefix-determined (it reads the query position alone). -/
theorem crossAttn_prefixDet {hh dk L Lk : ℕ} (p : Attn hh dk) (keep : Fin Lk → Bool) (M : Seq Lk (hh * dk)) :
    PrefixDet (fun (X : Seq L (hh * dk)) => p.apply (fun _ j => keep j) X M) := by
  intro X X' i h
  simp only [Attn.apply, h i le_rfl]

/-- A causal decoder layer is prefix-determined. -/
theorem decLayer_prefixDet {hh dk L Lk : ℕ} (p : DecLayer hh dk) (M : Seq Lk (hh * dk)) (keep : Fin Lk → Bool) :
    PrefixDet (fun (x : Seq L (hh * dk)) => p.apply true M keep x) := by
  have h1 : PrefixDet (fun (x : Seq L (hh * dk)) => x + p.selfAtt.apply (selfAllow true)
      (fun i => p.n1.apply (x i)) (fun i => p.n1.apply (x i))) :=
    PrefixDet.residual ((PrefixDet.pointwise (fun _ v => p.n1.apply v)).comp (selfAttn_prefixDet p.selfAtt))
  have h2 : PrefixDet (fun (x : Seq L (hh * dk)) => x + p.crossAtt.apply (fun _ j => keep j)
      (fun i => p.n2.apply (x i)) M) :=
    PrefixDet.residual ((PrefixDet.pointwise (fun _ v => p.n2.apply v)).comp (crossAttn_prefixDet p.crossAtt keep M))
  have h3 : PrefixDet (fun (x : Seq L (hh * dk)) => x + fun i => p.ff.apply (p.n3.apply (x i))) :=
    PrefixDet.residual (PrefixDet.pointwise (fun _ v => p.ff.apply (p.n3.apply v)))
  exact (h1.comp h2).comp h3

theorem iterLayers_prefixDet {L a : ℕ} : ∀ (n : ℕ) (f : Fin n → Seq L a → Seq L a), (∀ l, PrefixDet (f l)) →
    PrefixDet (fun x => iterLayers n f x)
  | 0, _, _ => fun x x' i h => h i le_rfl
  | n + 1, f, hf => fun x x' i h => by
    simp only [iterLayers]
    exact iterLayers_prefixDet n (fun l => f l.succ) (fun l => hf l.succ) (f 0 x) (f 0 x') i
      (fun j hj => hf 0 x x' j fun k hk => h k (le_trans hk hj))

/-- **The A5 decoder is causal** (`causal = True`, `ar40m-v6.toml`): the logits at `i` read the canvas at `j ≤ i`
only — the encoder, the memory and every cross-attention key are canvas-independent, and decoder self-attention is
`tril`-masked. This is `Objective.Causal` for the forward pass the A5 objective scores. -/
theorem forward_causal (P : Params h dk nEnc nDec) (α : ℝ) (e : Example s) :
    Objective.Causal ({ logits := fun y i => (forward P α true e y).logits i, support := fun _ => support e } :
      Objective.Denoiser s.Ly (vOut + s.K)) := by
  intro y y' i hy
  show jointLogits P α e (decHidden P true e y i) = jointLogits P α e (decHidden P true e y' i)
  congr 1
  unfold decHidden
  congr 1
  exact iterLayers_prefixDet nDec _ (fun l => decLayer_prefixDet (P.dec l) (memory P e) (memKeep e))
    _ _ i (fun j hj => by simp only [hy j hj])

end ScmdReal.Arch
