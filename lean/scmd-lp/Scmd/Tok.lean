import Scmd.Geometry
import Constitution

/-!
# Tok — the cst2k_v6 tokenizer's interface, its round-trip contract, and the proof decoder

What this file formalises, and from where (`~/LeanDLLM-v6`, `47b70ba`):

* the tokenizer as a value: `scmd/tok/cst/tokenizer.py:140-295` (`Cst2k`: `tokenizer_id`, `V`,
  `self_id`, `encode`, `decode(ids, filled)`, `name_slots`). The merges are not reimplemented: the
  tokenizer is a *parameter*, and what this file states is the contract it is held to;
* the round-trip contract, stated in the constitution's own terms: `SCMDB.Constitution.V08`
  (`spec/Constitution.lean`, LC.V.08) takes `encode : List Nat → Option (List Nat)` and
  `decode : List Nat → List Nat` over code points; `Tokenizer.cpEncode`/`cpDecode` are this
  tokenizer at that grain, and `v08_of_roundTrip` builds `V08` from `Tokenizer.RoundTrip` plus the
  six clauses the tokenizer alone cannot supply;
* the proof decoder: `scmd/data/view/decode2.py:85-149` (`decode_proof`) with
  `scmd/tok/render.py:69-77` (`DROPPED`, `split_at_eos`). A total function with an explicit
  `DecodeError`; Python raises `PointerError`/`DecodeError`/`ValueError` where this returns
  `.error`.

The world-facing side is in three more modules: `Scmd.Tok.Fit` (the cst2k_v6 fit — `cst2k_release.py
census|base|fit` — as an External whose model predicts the pinned artifact, `cst2kV6Id` included, by the
V rule), `Scmd.Tok.Codec` (the Python encode/decode, through the certification pass `cst2k_release.py
measure`, as an External linked to this interface: the round trip is its predicted observation), and
`Scmd.Tok.Observable` (their JSON parsers).

No Mathlib and no `import Lean`.
-/

namespace Scmd.Tok
open Scmd.Geometry

/-! ## The tokenizer -/

/-- @mirror cst2k_v6 `tokenizer_id` (`scmd/tok/artifacts/cst2k_v6/CARD.json`, the fitted artifact
the v6a encode view was built with; manifest `tokenizer.tokenizer_id`). It is the fit External's
predicted observation (`Scmd.Tok.Fit.pinnedCard`, `Fit.fit_real`), corroborated by the 2026-10-24
read-back of the committed card (`Fit.log20261024`); `Fit.TokIdDerivesClaim` names its derivation. -/
def cst2kV6Id : String := "1fe53b24973496ab2a92f906ea4c4450997d3ac743e4572cc52482b3058f2303"

/-- A tokenizer at the grain the pipeline uses it.
src: scmd/tok/cst/tokenizer.py:140-295

* `encode` — a text to ids in `[0, V)`, or a refusal (`EncodeRefusal`: Article 6, never `<unk>`);
* `decode` — ids to text (`decode(ids, [])` on a stream with no name slot);
* `nameSlots` — `name_slots(ids)`: the positions of `ids` a name fills, in order (an id outside
  `[0, V)`, `⟨self⟩`, or a template's filler, Q15);
* `decodeFilled` — `decode(ids, filled)` with `strip_specials`: the text with `filled[k]` at the
  `k`-th name slot; `none` where Python raises `DecodeError` (a special inside a text, a template
  short of a filler, a fill count that does not match). -/
structure Tokenizer where
  id : String
  vocab : Nat
  selfId : Nat
  encode : String → Option (List Nat)
  decode : List Nat → String
  nameSlots : List Nat → List Nat
  decodeFilled : List Nat → List String → Option String

/-- The tokenizer the gen-1 view and every gen-1 tier read: cst2k_v6, `V = 2560`, `⟨self⟩ = 8`.
src: scmd/train/v5e.py:245-262 (the `contract` clauses on the tokenizer) -/
def Tokenizer.IsCst2kV6 (T : Tokenizer) : Prop :=
  T.id = cst2kV6Id ∧ T.vocab = vTok ∧ T.selfId = Geometry.selfId

/-- **The round-trip clause**: every text the tokenizer does not refuse decodes back exactly.
Refusals are allowed here and counted by `V08` against a pre-registered ceiling. -/
def Tokenizer.RoundTrip (T : Tokenizer) : Prop :=
  ∀ x ids, T.encode x = some ids → T.decode ids = x

/-- Every id an encoding emits is a tokenizer id (`encode`'s docstring: ids in `[0, V)`). -/
def Tokenizer.InVocab (T : Tokenizer) : Prop :=
  ∀ x ids, T.encode x = some ids → ∀ i ∈ ids, i < T.vocab

/-! ## The tokenizer at the constitution's grain (V08) -/

/-- A string as code points: the constitution's `cps`. -/
abbrev cps (s : String) : List Nat := SCMDB.Constitution.cps s

/-- `encode` over code points. A list that is not the code points of a string (a surrogate, a
value past `0x10FFFF`) is refused: `String.ofList ∘ map Char.ofNat` would silently replace it. -/
def Tokenizer.cpEncode (T : Tokenizer) (x : List Nat) : Option (List Nat) :=
  let s := String.ofList (x.map Char.ofNat)
  if cps s = x then T.encode s else none

/-- `decode` over code points. -/
def Tokenizer.cpDecode (T : Tokenizer) (ids : List Nat) : List Nat := cps (T.decode ids)

/-- The round-trip clause at code-point grain: exactly the type of `V08.roundTrip` for
`encode := T.cpEncode`, `decode := T.cpDecode`. -/
theorem Tokenizer.cp_roundTrip (T : Tokenizer) (h : T.RoundTrip) :
    ∀ x ids, T.cpEncode x = some ids → T.cpDecode ids = x := by
  intro x ids he
  dsimp only [Tokenizer.cpEncode] at he
  unfold Tokenizer.cpDecode
  split at he
  · next hx => rw [h _ _ he]; exact hx
  · cases he

/-- A refusal at string grain is a refusal at code-point grain, for every string. -/
theorem Tokenizer.cpEncode_cps (T : Tokenizer) (s : String) : T.cpEncode (cps s) = T.encode s := by
  unfold Tokenizer.cpEncode
  have hs : String.ofList ((cps s).map Char.ofNat) = s := by
    simp [cps, SCMDB.Constitution.cps, List.map_map, Function.comp_def, Char.ofNat_toNat]
  rw [hs]
  simp

/-- **V08 from the round-trip clause.** `T.RoundTrip` supplies `V08`'s `roundTrip` field; the other
six are facts about the fit and the measurement, not about the tokenizer's code, and are taken as
hypotheses (they are what `cst2k_release.py measure` and the card certify). -/
theorem v08_of_roundTrip {C : Type} (T : Tokenizer) (hT : T.RoundTrip)
    {fitText extra : List (List Nat)} {splits : List (SCMDB.Constitution.Row C → SCMDB.Constitution.Side)}
    {D : SCMDB.Constitution.Database C} {ceiling : SCMDB.Constitution.Tolerance}
    {m : SCMDB.Constitution.Measurement}
    (hfit : fitText = SCMDB.Constitution.trainTexts splits D)
    (hclean : ∀ x ∈ fitText, SCMDB.Constitution.hasCommentCP x = false)
    (hmeas : m.key = ceiling.key ∧
      m.count = some (SCMDB.Constitution.refusedCount T.cpEncode (SCMDB.Constitution.v08Texts D extra)) ∧
      m.population = (SCMDB.Constitution.v08Texts D extra).length)
    (hpre : SCMDB.Constitution.Preregistered ceiling m)
    (hbelow : ceiling.ceiling < m.population)
    (href : SCMDB.Constitution.refusedCount T.cpEncode (SCMDB.Constitution.v08Texts D extra) ≤ ceiling.ceiling) :
    SCMDB.Constitution.V08 T.cpEncode T.cpDecode fitText extra splits D ceiling m :=
  ⟨hfit, hclean, T.cp_roundTrip hT, hmeas, hpre, hbelow, href⟩

/-- Under V08, the round-trip rate over the population is at least `population − ceiling`: the
constitution's `v08_roundtrip_over_input`, read for this tokenizer. -/
theorem roundTrip_rate {C : Type} (T : Tokenizer) {fitText extra : List (List Nat)}
    {splits : List (SCMDB.Constitution.Row C → SCMDB.Constitution.Side)}
    {D : SCMDB.Constitution.Database C} {t : SCMDB.Constitution.Tolerance}
    {m : SCMDB.Constitution.Measurement}
    (h : SCMDB.Constitution.V08 T.cpEncode T.cpDecode fitText extra splits D t m) :
    (SCMDB.Constitution.v08Texts D extra).length ≤
      SCMDB.Constitution.roundTripHits T.cpEncode T.cpDecode (SCMDB.Constitution.v08Texts D extra)
        + t.ceiling :=
  (SCMDB.Constitution.v08_roundtrip_over_input h).1

/-! ## The proof decoder — `scmd/data/view/decode2.py:85-149` -/

/-- How a name slot is written: `Decoded2.names`' `how`. -/
inductive How
  | pointer | core | self
  deriving Repr, DecidableEq

/-- Why a proof stream has no Lean text. Python raises one `PointerError` for the first five; the
split is this file's, so a refusal says which id kind it was.
src: scmd/data/view/decode2.py:108-120 (`named`), scmd/tok/cst/decode.py:65-97 -/
inductive DecodeError
  /-- `η_h` in a proof: an index token is read-only. -/
  | indexId (h : Nat)
  /-- `⟨c⟩` in a proof: read-only. -/
  | overflowId
  /-- A pointer `V_out + j` past this example's slots. -/
  | pointerPastSlots (j : Nat)
  /-- An id past the whole input space. -/
  | outOfRange (x : Nat)
  /-- A core token whose constant the view does not have (`core[j] is None`, or no `j`-th entry). -/
  | coreAbsent (x : Nat)
  /-- A name slot holding a plain token (a tokenizer whose `nameSlots` breaks its own contract). -/
  | notAName (x : Nat)
  /-- A name-slot position outside the stream. -/
  | slotPosition (j : Nat)
  /-- `tok.decode(ids, filled)` raised (a special inside a text, a short template). -/
  | tokenizer
  /-- The `k`-th sentinel is not in the decoded text (`sent.index` raised `ValueError`). -/
  | sentinelMissing (k : Nat)
  deriving Repr, DecidableEq

/-- What `decode_proof` is told about one example.
src: scmd/data/view/decode2.py:85-86

* `slots` — `slot_consts`: pointer `V_out + j` is `slots[j]`;
* `core` — `core[j]` is core token `V_tok + j`'s constant, `none` when the view lacks it;
* `target` — the target's constant, which `⟨self⟩` names;
* `write c how prev` — the name written for constant `c` after the text `prev`: `_name` /
  `render_pointer` (last component in field position or after a leading dot, `_root_.` and the
  full name elsewhere), `display(user_parts(..)[-1:])` for `⟨self⟩`, and the `bare` rewrite. A
  parameter: it reads the database's name table, which no stream carries. -/
structure ProofEnv where
  slots : List Nat
  core : List (Option Nat)
  target : Nat
  write : Nat → How → String → String

/-- The decoded proof: its text and each written name's `(start, end, const, how)` in it.
src: scmd/data/view/decode2.py:66-77 (`Decoded2`, without `id_spans`) -/
structure Decoded where
  text : String
  names : List (Nat × Nat × Nat × How)

/-- `<pad>` and `<mask>`, which a decode drops. src: scmd/tok/render.py:69 -/
def dropped (x : Nat) : Bool := x == padId || x == maskId

/-- Everything before the first `<eos>`; no `<eos>` means the whole stream. src: scmd/tok/render.py:72-77 -/
def cutEos (ids : List Nat) : List Nat := ids.takeWhile (· != eosId)

/-- The stream `decode_proof` reads: cut at `<eos>`, `<pad>`/`<mask>` dropped.
src: scmd/data/view/decode2.py:104-106 -/
def kept (ids : List Nat) : List Nat := (cutEos ids).filter (fun x => !dropped x)

/-- One name slot's id to its constant, by the id layout (`Geometry.kind`).
src: scmd/data/view/decode2.py:108-120 -/
def named (E : ProofEnv) (x : Nat) : Except DecodeError (Nat × How) :=
  if x = Geometry.selfId then .ok (E.target, .self) else
  match kind x with
  | .core =>
    match E.core[x - vTok]? with
    | some (some c) => .ok (c, .core)
    | _ => .error (.coreAbsent x)
  | .pointer j =>
    match E.slots[j]? with
    | some c => .ok (c, .pointer)
    | none => .error (.pointerPastSlots j)
  | .index h => .error (.indexId h)
  | .overflow => .error .overflowId
  | .outOfRange => .error (.outOfRange x)
  | .special => .error (.notAName x)
  | .token => .error (.notAName x)

/-- Resolve every name slot's id, left to right; the first failure is the error.
src: scmd/data/view/decode2.py:122 (`consts = [named(seq[j]) for j in slots]`) -/
def resolveAll (E : ProofEnv) : List Nat → Except DecodeError (List (Nat × How))
  | [] => .ok []
  | x :: xs =>
    match named E x with
    | .error e => .error e
    | .ok c =>
      match resolveAll E xs with
      | .error e => .error e
      | .ok cs => .ok (c :: cs)

/-- The ids at the name-slot positions. -/
def idsAt (seq : List Nat) : List Nat → Except DecodeError (List Nat)
  | [] => .ok []
  | j :: js =>
    match seq[j]? with
    | none => .error (.slotPosition j)
    | some x =>
      match idsAt seq js with
      | .error e => .error e
      | .ok xs => .ok (x :: xs)

/-- The `k`-th name slot's placeholder while the text is decoded: `chr(0xF0000 + k)`
(Supplementary Private Use Area-A). src: scmd/data/view/decode2.py:51,80-81 -/
def sentinel (k : Nat) : Char := Char.ofNat (0xF0000 + k)

/-- `s` split at the first occurrence of `c`: what is before it and what is after it. -/
def splitAtChar (c : Char) : List Char → Option (List Char × List Char)
  | [] => none
  | x :: xs =>
    if x = c then some ([], xs) else
    match splitAtChar c xs with
    | none => none
    | some (a, b) => some (x :: a, b)

/-- Replace each sentinel, left to right, by its constant's name written for the text before it.
`k` is the next sentinel, `acc` the final text so far, `rest` the undecoded remainder.
src: scmd/data/view/decode2.py:131-145 -/
def fillSentinels (write : Nat → How → String → String) :
    Nat → List Char → List Char → List (Nat × How) → List (Nat × Nat × Nat × How) →
    Except DecodeError Decoded
  | _, acc, rest, [], names => .ok { text := String.ofList (acc ++ rest), names := names.reverse }
  | k, acc, rest, (c, how) :: cs, names =>
    match splitAtChar (sentinel k) rest with
    | none => .error (.sentinelMissing k)
    | some (before, after) =>
      let prev := acc ++ before
      let rep := (write c how (String.ofList prev)).toList
      fillSentinels write (k + 1) (prev ++ rep) after cs
        ((prev.length, prev.length + rep.length, c, how) :: names)

/-- **The proof decoder.** `ids` (gold or sampled) to Lean text, or the reason there is none.
src: scmd/data/view/decode2.py:85-149 (`decode_proof`, cst2k branch, `offsets=False`)

Order as in Python: cut and drop, name slots, resolve every slot (an index id, `⟨c⟩` or a pointer
past the slots fails here), decode with sentinels, then write each name. -/
def decodeProof (T : Tokenizer) (E : ProofEnv) (ids : List Nat) : Except DecodeError Decoded :=
  let seq := kept ids
  match idsAt seq (T.nameSlots seq) with
  | .error e => .error e
  | .ok xs =>
    match resolveAll E xs with
    | .error e => .error e
    | .ok consts =>
      let fills := (List.range consts.length).map (fun k => String.singleton (sentinel k))
      match T.decodeFilled seq fills with
      | none => .error .tokenizer
      | some sent => fillSentinels E.write 0 [] sent.toList consts []

/-! ## What the decoder never does -/

theorem cutEos_append_eos (pre post : List Nat) (h : eosId ∉ pre) :
    cutEos (pre ++ eosId :: post) = pre := by
  induction pre with
  | nil => simp [cutEos]
  | cons a t ih =>
    have ha : a ≠ eosId := fun e => h (e ▸ List.mem_cons_self ..)
    have ht : eosId ∉ t := fun m => h (List.mem_cons_of_mem _ m)
    simp only [cutEos, List.cons_append, List.takeWhile_cons, bne_iff_ne, ne_eq, ha,
      not_false_eq_true, ↓reduceIte, List.cons.injEq, true_and]
    exact ih ht

/-- **The decoder never reads past the first `<eos>`**: whatever follows it, the result is the same. -/
theorem decodeProof_eos_blind (T : Tokenizer) (E : ProofEnv) (pre post post' : List Nat)
    (h : eosId ∉ pre) :
    decodeProof T E (pre ++ eosId :: post) = decodeProof T E (pre ++ eosId :: post') := by
  have hk : kept (pre ++ eosId :: post) = kept (pre ++ eosId :: post') := by
    simp only [kept, cutEos_append_eos _ _ h]
  simp only [decodeProof, hk]

/-- The stream the decoder reads holds no `<eos>`, `<pad>` or `<mask>`. -/
theorem kept_clean (ids : List Nat) : ∀ x ∈ kept ids, x ≠ eosId ∧ x ≠ padId ∧ x ≠ maskId := by
  intro x hx
  simp only [kept, List.mem_filter] at hx
  obtain ⟨hc, hd⟩ := hx
  have he : x ≠ eosId := by
    have := List.all_eq_true.mp (List.all_takeWhile (p := (· != eosId)) (l := ids)) x hc
    simpa using this
  simp only [dropped, Bool.not_or, Bool.and_eq_true, Bool.not_eq_eq_eq_not, Bool.not_true,
    beq_eq_false_iff_ne, ne_eq] at hd
  exact ⟨he, hd.1, hd.2⟩

/-- **An index id always errors**: `η_h` is never a writable name. -/
theorem named_index (E : ProofEnv) (h : Nat) (hh : h < indexPool) :
    named E (indexBase + h) = .error (.indexId h) := by
  have hself : indexBase + h ≠ Geometry.selfId := by
    simp only [indexBase, vOut, vTok, nCore, kMax, Geometry.selfId]; omega
  have hk : kind (indexBase + h) = .index h := by
    simp only [indexPool] at hh
    have h1 : ¬ (indexBase + h < nSpecial) := by simp only [indexBase, vOut, vTok, nCore, kMax, nSpecial]; omega
    have h2 : ¬ (indexBase + h < vTok) := by simp only [indexBase, vOut, vTok, nCore, kMax]; omega
    have h3 : ¬ (indexBase + h < vOut) := by simp only [indexBase, vOut, vTok, nCore, kMax]; omega
    have h4 : ¬ (indexBase + h < outDim) := by simp only [indexBase, outDim, vOut, vTok, nCore, kMax]; omega
    have h5 : indexBase + h < overflowId := by
      simp only [overflowId, indexBase, vOut, vTok, nCore, kMax, indexPool]; omega
    unfold kind
    simp only [h1, h2, h3, h4, h5, ↓reduceIte, Nat.add_sub_cancel_left]
  simp only [named, hself, ↓reduceIte, hk]

/-- `⟨c⟩` always errors. -/
theorem named_overflow (E : ProofEnv) : named E overflowId = .error .overflowId := by
  have hself : overflowId ≠ Geometry.selfId := by decide
  have hk : kind overflowId = .overflow := by decide
  simp only [named, hself, ↓reduceIte, hk]

/-- One unwritable name anywhere among the slots fails the whole resolution. -/
theorem resolveAll_error_of_mem (E : ProofEnv) {x : Nat} {e : DecodeError}
    (hx : named E x = .error e) : ∀ xs, x ∈ xs → ∃ e', resolveAll E xs = .error e' := by
  intro xs hm
  induction xs with
  | nil => cases hm
  | cons y ys ih =>
    simp only [resolveAll]
    cases hy : named E y with
    | error e₀ => exact ⟨e₀, rfl⟩
    | ok c =>
      cases hm with
      | head => rw [hx] at hy; cases hy
      | tail _ hm' =>
        obtain ⟨e', he'⟩ := ih hm'
        exact ⟨e', by simp [he']⟩

/-- **A proof whose name slots hold an index id has no text.** -/
theorem decodeProof_index_errors (T : Tokenizer) (E : ProofEnv) (ids xs : List Nat)
    (hxs : idsAt (kept ids) (T.nameSlots (kept ids)) = .ok xs) (h : Nat) (hh : h < indexPool)
    (hm : indexBase + h ∈ xs) : ∃ e, decodeProof T E ids = .error e := by
  obtain ⟨e', he'⟩ := resolveAll_error_of_mem E (named_index E h hh) xs hm
  exact ⟨e', by simp only [decodeProof, hxs, he']⟩

end Scmd.Tok
