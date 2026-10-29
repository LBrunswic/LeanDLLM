/-!
# SCMD module contracts

A declaration, in core Lean 4 with no imports, of the modules the SCMD pipeline is built from and
of the contracts and protocols between them. The maintainer asked for six on 2026-09-30:

* the `scmd-bench-v2` dataset builder;
* the tokenizer (M4 `scmd.tok`);
* the architecture (M3 `scmd.model`);
* training (M5 `scmd.train`);
* the sampler (`scmd/model/sample.py`, `repair.py`);
* evaluation (M7 `scmd.eval`).

The spec also covers the three layers they cross through: M0's identity and schema layer, M2's
shard, and M1's verifier.

**What this file is.** It states each contract precisely and proves the ones that have content.
A proof here is about the model in this file, never about the Python.

**How it touches the code.** Every clause carries tags:

* `@enforced`, `@gate`, `@measured` or `@order` name where the tree enforces the clause.
* `@prose` means the clause is only written down.
* `@violated CF-NN` means the code breaks it today. The finding is defined in
  `doc/module-contracts.md`.

`tools/spec_contracts.py` resolves every tag. `tests/unit/test_spec_contracts.py` fails when a tag
stops resolving, and `tests/integration/test_int_lean_spec_contracts.py` elaborates this file
through M1's REPL and audits the axioms of every theorem. The clause register
`doc/module-contracts-register.md` is generated from this file; do not edit it by hand.

**Modelling rules.**

* No `axiom`, `opaque`, `partial`, `unsafe`, `sorry` or `native_decide`. Abstract carriers
  (constants, statements, scores) are structure fields or variables, so every theorem holds of
  every implementation.
* An interface (`Iface`) holds data and operations. Each contract clause is a separate `Prop`, so
  an implementation that breaks one can still be written down.
* A structure that carries assumptions has a concrete instance in this file, so the assumptions
  are consistent. A headline theorem comes with a counterexample (`cex_…`) wherever showing that a
  hypothesis is needed is cheap.
-/

namespace SCMD

/-! ## Common — M0: the frozen constants, the schema majors, and identity -/

namespace Common

/-! ### Frozen constants, mirrored by value

Each `def` below carries `@mirror`. `tools/spec_contracts.py` compares its literal with the Python
constant, so a constant that moves in `scmd/common/schemas.py` turns the unit tier red until this
file moves with it. The Lean names are camel-cased so they cannot collide with core's `LT` class. -/

/-- @mirror scmd.common.schemas.LT -/
def lt : Nat := 128
/-- @mirror scmd.common.schemas.LY -/
def ly : Nat := 384
/-- @mirror scmd.common.schemas.LP -/
def lp : Nat := 80
/-- @mirror scmd.common.schemas.K_MAX -/
def kMax : Nat := 64
/-- @mirror scmd.common.schemas.D_MAX -/
def dMax : Nat := 208
/-- @mirror scmd.common.schemas.NAME_LP -/
def nameLp : Nat := 8
/-- @mirror scmd.common.schemas.K_CHOICES -/
def kChoices : List Nat := [8, 16, 32, 64]
/-- @mirror scmd.common.schemas.VOCAB_SIZES -/
def vocabSizes : List Nat := [2560, 16384, 32768]
/-- @mirror scmd.common.schemas.PAD_ID -/
def padId : Nat := 0
/-- @mirror scmd.common.schemas.MASK_ID -/
def maskId : Nat := 1
/-- @mirror scmd.common.schemas.TARGET_ID -/
def targetId : Nat := 2
/-- @mirror scmd.common.schemas.BASE_ID -/
def baseId : Nat := 3
/-- @mirror scmd.common.schemas.PREMISE_ID -/
def premiseId : Nat := 4
/-- @mirror scmd.common.schemas.PROOF_ID -/
def proofId : Nat := 5
/-- @mirror scmd.common.schemas.EOS_ID -/
def eosId : Nat := 6
/-- @mirror scmd.common.schemas.UNK_ID -/
def unkId : Nat := 7
/-- @mirror scmd.common.schemas.N_SPECIAL -/
def nSpecial : Nat := 8
/-- @mirror scmd.common.schemas.PTR_IN_VOCAB -/
def ptrInVocab : Bool := false
/-- @mirror scmd.common.schemas.SHARD_SCHEMA -/
def shardSchema : Nat := 2
/-- @mirror scmd.common.schemas.CONFIG_SCHEMA -/
def configSchema : Nat := 2
/-- @mirror scmd.common.schemas.METRIC_SCHEMA -/
def metricSchema : Nat := 1
/-- @mirror scmd.common.schemas.CKPT_SCHEMA -/
def ckptSchema : Nat := 1
/-- @mirror scmd.common.schemas.REPORT_SCHEMA -/
def reportSchema : Nat := 2
/-- @mirror scmd.common.schemas.AMBIENT_VERSION -/
def ambientVersion : Nat := 1
/-- @mirror scmd.common.schemas.PINNED_LEAN_TOOLCHAIN -/
def pinnedLeanToolchain : String := "leanprover/lean4:v4.31.0"
/-- @mirror scmd.common.schemas.PINNED_MATHLIB_REV -/
def pinnedMathlibRev : String := "fabf563a7c95a166b8d7b6efca11c8b4dc9d911f"
/-- @mirror scmd.common.schemas.PINNED_REPL_COMMIT -/
def pinnedReplCommit : String := "0cc6026"
/-- @mirror scmd.common.schemas.SPLITS -/
def splits : List String := ["file", "temporal", "novel_premises"]
/-- @mirror scmd.common.schemas.DISTRACTOR_TIERS -/
def distractorTiers : List String := ["random", "sibling", "retrieval_hard"]
/-- @mirror scmd.common.schemas.PASSK_N -/
def passkN : Nat := 64
/-- @mirror scmd.common.schemas.PASSK_KS -/
def passkKs : List Nat := [1, 8, 32]
/-- @mirror scmd.common.schemas.SPECIAL_TOKENS -/
def specialTokens : List String := ["<pad>", "<mask>", "<target>", "<base>", "<premise>", "<proof>", "<eos>", "<unk>"]

/-! ### What the constants guarantee each other -/

/-- The eight special tokens sit inside every trained vocabulary. -/
theorem specials_inside_every_vocab : ∀ V ∈ vocabSizes, unkId < V ∧ nSpecial ≤ V := by decide

/-- A pointer label fits uint16 however it is indexed. On disk a pointer is `V + j` with
`j < D_MAX` (the dependency index); after assembly it is `V + k` with `k < K_MAX` (the slot). -/
theorem labels_fit_uint16 : ∀ V ∈ vocabSizes, V + dMax ≤ 65535 ∧ V + kMax ≤ 65535 := by decide

/-- The encoder's memory is `Lt + K_MAX · Lp` tokens: 5,248 at the frozen geometry. -/
theorem memory_length : lt + kMax * lp = 5248 := by decide

/-- Every per-epoch `K` is a positive arity no larger than `K_MAX`. -/
theorem kChoices_within_kMax : ∀ k ∈ kChoices, 1 ≤ k ∧ k ≤ kMax := by decide

/-- The pinned protocol draws strictly more samples than any `k` it reports. -/
theorem passk_n_exceeds_every_k : ∀ k ∈ passkKs, k < passkN := by decide

/-! ### Versioned artifacts -/

/-- A content hash, as the code stores it: a sha256 hex string or a prefix of one. -/
abbrev Digest := String

/-- An artifact carrying its schema major beside its payload. -/
structure Versioned (α : Type) where
  major : Nat
  body : α

/-- A reader for one schema major: it returns the payload or refuses with a reason. -/
abbrev Reader (α : Type) := Versioned α → Except String α

/-- Readers refuse an unknown schema major, with no best-effort path. A `uint16` shard misread as
`uint32` trains on garbage and looks fine in every log line.
@clause MC.COM.01
@enforced scmd/common/schemas.py::require_schema
@enforced tests/unit/test_data_shard.py::test_an_unknown_schema_major_is_refused_with_no_best_effort_path -/
def RefusesUnknownMajor {α : Type} (known : Nat) (read : Reader α) : Prop :=
  ∀ v : Versioned α, v.major ≠ known → ∃ e, read v = .error e

/-- Within one major a schema only grows: a new optional field needs no bump, and any change to
the meaning or dtype of an existing field needs one.
@clause MC.COM.02
@enforced tests/unit/test_common_schemas.py::test_constants_match_the_committed_golden
@prose scmd/common/schemas.py "ADDITIVE-ONLY within a major" -/
def AdditiveWithinMajor (old new : Versioned (List String)) : Prop :=
  old.major = new.major → ∀ f ∈ old.body, f ∈ new.body

/-- The inputs `corpus_id` folds (`scmd/common/ids.py`). `sources` and `replBinarySha256` enter
the hash only when they differ from the single-library default, so the legacy ids do not move. -/
structure CorpusIdInputs where
  mathlibRev : String
  replCommit : String
  ambientVersion : Nat
  tokenizerId : Digest
  buildConfig : List (String × String)
  sources : List (String × String)
  replBinarySha256 : Option String

/-- Every artifact is content-addressed, and `corpus_id` folds every input that can change one
training example, the tokenizer included: a different tokenizer or ambient theory is a different
task.
@clause MC.COM.03
@enforced scmd/common/ids.py::corpus_id
@enforced tests/unit/test_data_corpus_identity.py::test_changing_any_one_input_digest_changes_the_corpus_id
@see CF-33 -/
def CorpusIdFoldsInputs (corpusId : CorpusIdInputs → Digest) : Prop :=
  ∀ a b : CorpusIdInputs, corpusId a = corpusId b → a = b

/-- The identities a run records. A matched comparison is only a comparison when both arms saw the
same data. -/
structure Identity where
  tokenizerId : Digest
  corpusId : Digest
  shardManifestSha : Digest
  configHash : Digest

/-- Two arms are matched on data when their tokenizer, corpus and shard identities agree. The
config itself is compared field by field, over `MATCHED_FIELDS` (`System.MatchedPair`).
@clause MC.COM.04
@enforced scmd/train/run.py::matched_pair_diff
@enforced tests/unit/test_train_run.py::test_the_provenance_row_carries_everything_the_matched_comparison_needs
@prose scmd/common/ids.py "the gate asserts the first four are equal" -/
def SameData (a b : Identity) : Prop :=
  a.tokenizerId = b.tokenizerId ∧ a.corpusId = b.corpusId ∧ a.shardManifestSha = b.shardManifestSha

/-- The packages under `scmd/`, for stating import rules. -/
inductive Module
  | common | lean | data | model | tok | train | report | eval | pm | rl
  deriving DecidableEq

/-- Only M1 talks to Lean: no other package may spawn `lake`, `lean` or the REPL. (M2's
`nearmiss.py` asks M1 for sessions and spawns nothing.)
@clause MC.COM.05
@prose plan/P1-lean/objective.md "Nothing else in the repo may spawn one"
@prose scmd/lean/__init__.py "Owns every lake/lean/repl subprocess" -/
def OnlyLeanSpawnsLean (spawns : Module → Prop) : Prop :=
  ∀ m, spawns m → m = .lean

end Common

/-! ## Alphabet — the `[vocab ; pointer]` output space, shared by M4, M2, M3 and M7 -/

namespace Alphabet

/-- The decoder's output alphabet: `V` vocabulary words, then `K` pointer slots. -/
abbrev Out (V K : Nat) := Fin (V + K)

/-- Word `w` of the vocabulary. -/
def Out.word {V K : Nat} (w : Fin V) : Out V K := Fin.castAdd K w

/-- Pointer to BASE slot `k`: the id `V + k` (`scmd.tok.render.pointer_id`). -/
def Out.ptr {V K : Nat} (k : Fin K) : Out V K := Fin.natAdd V k

/-- Read an output id as a word or a pointer. -/
def Out.view {V K : Nat} (o : Out V K) : Fin V ⊕ Fin K :=
  if h : o.val < V then .inl ⟨o.val, h⟩ else .inr ⟨o.val - V, by omega⟩

/-- Write a word or a pointer as an output id. -/
def Out.ofView {V K : Nat} : Fin V ⊕ Fin K → Out V K
  | .inl w => Out.word w
  | .inr k => Out.ptr k

theorem Out.view_ofView {V K : Nat} (s : Fin V ⊕ Fin K) : (Out.ofView s).view = s := by
  cases s with
  | inl w => simp [Out.ofView, Out.word, Out.view]
  | inr k =>
    simp only [Out.ofView, Out.ptr, Out.view, Fin.natAdd]
    split
    · omega
    · congr 1; ext; simp

theorem Out.ofView_view {V K : Nat} (o : Out V K) : Out.ofView o.view = o := by
  unfold Out.view
  split
  · rfl
  · simp only [Out.ofView, Out.ptr, Fin.natAdd]; ext; simp; omega

/-- The output space is `V + K` ids: every word and every slot has exactly one id, and pointer ids
start at `V`. No vocabulary contains a pointer token (`PTR_IN_VOCAB = False`).
`Out.view_ofView` and `Out.ofView_view` make the convention a lossless tagged union.
@clause MC.ALP.01
@enforced scmd/common/schemas.py::out_dim
@enforced scmd/tok/render.py::pointer_id
@enforced tests/unit/test_tok_artifacts.py::test_no_pointer_token_is_in_any_vocabulary -/
def PointerConvention (V K : Nat) : Prop :=
  (∀ s : Fin V ⊕ Fin K, (Out.ofView s).view = s) ∧ (∀ o : Out V K, Out.ofView o.view = o)

theorem pointerConvention_holds (V K : Nat) : PointerConvention V K :=
  ⟨Out.view_ofView, Out.ofView_view⟩

/-- A permutation of the `n` BASE slots. Core Lean has no `Equiv`. -/
structure Perm (n : Nat) where
  toFun : Fin n → Fin n
  invFun : Fin n → Fin n
  left_inv : ∀ i, invFun (toFun i) = i
  right_inv : ∀ i, toFun (invFun i) = i

/-- The inverse permutation. -/
def Perm.symm {n : Nat} (σ : Perm n) : Perm n := ⟨σ.invFun, σ.toFun, σ.right_inv, σ.left_inv⟩

/-- Move a pointer from slot `k` to slot `σ k`; words are untouched. -/
def relabel {V K : Nat} (σ : Perm K) (o : Out V K) : Out V K :=
  match o.view with
  | .inl w => Out.ofView (.inl w)
  | .inr k => Out.ofView (.inr (σ.toFun k))

/-- A partially revealed proof of `L` positions; `none` is a masked position. -/
abbrev Canvas (L : Nat) (α : Type) := Fin L → Option α

/-- Relabel every committed pointer on a canvas. -/
def Canvas.relabel {V K L : Nat} (σ : Perm K) (y : Canvas L (Out V K)) : Canvas L (Out V K) :=
  fun i => (y i).map (Alphabet.relabel σ)

/-- How a model of vocabulary `Vm` reads a raw label: below `Vm` a word, then `K` pointers
(`scmd.model.heads.split_ptr_in_ids`). -/
def readLabel (Vm K ℓ : Nat) : Option (Fin Vm ⊕ Fin K) :=
  if h : ℓ < Vm then some (.inl ⟨ℓ, h⟩)
  else if h' : ℓ - Vm < K then some (.inr ⟨ℓ - Vm, h'⟩)
  else none

/-- How a shard of vocabulary `Vs` writes the label of pointer slot `k`. -/
def ptrLabel (Vs : Nat) {K : Nat} (k : Fin K) : Nat := Vs + k.val

/-- Render output ids: a word stays a word, and a pointer becomes the name in its slot. -/
def render {V K : Nat} {N : Type} (names : Fin K → N) (ys : List (Out V K)) : List (Fin V ⊕ N) :=
  ys.map fun o => match o.view with
    | .inl w => .inl w
    | .inr k => .inr (names k)

/-- A BASE shuffle is invisible after rendering: move the names with the slots, relabel the
pointers, and the rendered proof does not change. -/
theorem render_shuffle {V K : Nat} {N : Type} (σ : Perm K) (names : Fin K → N)
    (ys : List (Out V K)) :
    render (names ∘ σ.invFun) (ys.map (relabel σ)) = render names ys := by
  induction ys with
  | nil => rfl
  | cons y ys ih =>
    simp only [List.map_cons, render] at *
    rw [ih]; congr 1
    unfold relabel
    cases y.view <;> simp [Out.view_ofView, Function.comp, σ.left_inv]

theorem relabel_relabel_symm {V K : Nat} (σ : Perm K) (o : Out V K) :
    relabel σ (relabel σ.symm o) = o := by
  conv => rhs; rw [← Out.ofView_view o]
  unfold relabel
  cases o.view with
  | inl w => simp [Out.view_ofView]
  | inr k => simp [Out.view_ofView, Perm.symm, σ.right_inv]

/-- The committed tokens of a canvas, left to right. -/
def Canvas.toList {L : Nat} {α : Type} (y : Canvas L α) : List α :=
  (List.finRange L).filterMap y

theorem Canvas.toList_relabel {V K L : Nat} (σ : Perm K) (y : Canvas L (Out V K)) :
    (Canvas.relabel σ y).toList = y.toList.map (Alphabet.relabel σ) := by
  unfold Canvas.toList Canvas.relabel
  rw [List.map_filterMap]

end Alphabet

/-! ## Kernel — an abstract type checker, and the two notions of sufficiency

Whitepaper §3 poses an instance `(TARGET, BASE)` with a *sufficiency guarantee*: some proof exists
that cites only BASE and the ambient theory `A`. The code checks that guarantee in two different
places, and they do not check the same thing. This section says what each one means. -/

namespace Kernel

/-- An abstract type checker, just rich enough to say what each corpus certificate buys.

* `refs π` — the constants a proof term cites.
* `checks Γ π τ` — `π` proves `τ` in environment `Γ`.
* `refines Γ Γ'` — `Γ'` holds everything `Γ` does at the same types, possibly with more bodies.
* `axiomatize E P` — `E` with the bodies of the constants in `P` replaced by axioms of their own
  type. This is scmd-bench-v2's roundtrip, and it is what a hypothesis-style binder does.

Weakening (`mono`) is the one law type checking needs here. `axiomatize_unused` says hiding the
body of a constant the proof never cites cannot break it. That is sound for theorem-role
constants — all a BASE slot ever holds — because nothing unfolds a theorem the proof does not
cite. -/
structure TT where
  Const : Type
  Expr : Type
  Env : Type
  refs : Expr → List Const
  checks : Env → Expr → Expr → Prop
  refines : Env → Env → Prop
  mono : ∀ {Γ Γ' : Env} {π τ : Expr}, refines Γ Γ' → checks Γ π τ → checks Γ' π τ
  axiomatize : Env → (Const → Prop) → Env
  axiomatize_refines : ∀ (E : Env) (P : Const → Prop), refines (axiomatize E P) E
  axiomatize_unused : ∀ {E : Env} {P Q : Const → Prop} {π τ : Expr},
    (∀ c, Q c → c ∉ refs π) → checks (axiomatize E P) π τ →
      checks (axiomatize E (fun c => P c ∨ Q c)) π τ

/-- Sufficiency as the verifier checks it: some proof checks in the full environment `E` and cites
only BASE and `A`. The verifier elaborates `theorem <ns>.scmd_target … := π` with real names in
the target's header environment, then runs the admissibility check.
@clause MC.KER.01
@enforced scmd/lean/verify.py::verify
@gate S3.thresholds.gold_oracle_min
@measured reports/S3-M1-lean.json::verify.gold_oracle -/
def Sufficient (T : TT) (E : T.Env) (τ : T.Expr) (B : List T.Const) (A : T.Const → Prop) : Prop :=
  ∃ π, T.checks E π τ ∧ ∀ c ∈ T.refs π, c ∈ B ∨ A c

/-- Sufficiency as whitepaper §3 v1.2 poses it and as scmd-bench-v2's roundtrip certifies it:
some proof checks with every BASE premise reduced to its statement, and cites only BASE and `A`.
The verifier does not elaborate this form (CF-31).
@clause MC.KER.02
@prose whitepaper.md "the instance is posed hypothesis-style"
@upstream scmd-bench-v2@c2f5c57:scmdb/stages/roundtrip.py
@violated CF-31 -/
def SufficientHyp (T : TT) (E : T.Env) (τ : T.Expr) (B : List T.Const) (A : T.Const → Prop) :
    Prop :=
  ∃ π, T.checks (T.axiomatize E (· ∈ B)) π τ ∧ ∀ c ∈ T.refs π, c ∈ B ∨ A c

/-- The hypothesis-style notion implies the verifier's, by weakening.
@serves MC.KER.02
@headline -/
theorem hyp_implies_full {T : TT} {E : T.Env} {τ : T.Expr} {B : List T.Const}
    {A : T.Const → Prop} (h : SufficientHyp T E τ B A) : Sufficient T E τ B A :=
  let ⟨π, hc, hr⟩ := h
  ⟨π, T.mono (T.axiomatize_refines E _) hc, hr⟩

/-- Sufficiency with some BASE premises KEPT REAL: every other BASE premise is reduced to an axiom of
its type. scmd-bench-v2's roundtrip certifies a row this way when the all-axiom check refuses it and
leaving a premise real rescues it: `Acc.rec` computes only on a real `Acc.intro`, so a proof by
well-founded recursion needs it (`Source.Roundtrip`). `SufficientHyp` is the case `keep = []`. -/
def SufficientHypKeeping (T : TT) (E : T.Env) (τ : T.Expr) (B keep : List T.Const)
    (A : T.Const → Prop) : Prop :=
  ∃ π, T.checks (T.axiomatize E (fun c => c ∈ B ∧ c ∉ keep)) π τ ∧ ∀ c ∈ T.refs π, c ∈ B ∨ A c

/-- Keeping nothing real is exactly the hypothesis-style notion.
@serves MC.KER.02 -/
theorem keeping_nil_iff {T : TT} {E : T.Env} {τ : T.Expr} {B : List T.Const}
    {A : T.Const → Prop} : SufficientHypKeeping T E τ B [] A ↔ SufficientHyp T E τ B A := by
  have h : (fun c => c ∈ B ∧ c ∉ ([] : List T.Const)) = (· ∈ B) := by
    funext c
    apply propext
    simp
  simp only [SufficientHypKeeping, SufficientHyp, h]

/-- Whatever is kept real, the verifier's notion still holds, by weakening.
@serves MC.KER.02 -/
theorem hyp_keeping_implies_full {T : TT} {E : T.Env} {τ : T.Expr} {B keep : List T.Const}
    {A : T.Const → Prop} (h : SufficientHypKeeping T E τ B keep A) : Sufficient T E τ B A :=
  let ⟨π, hc, hr⟩ := h
  ⟨π, T.mono (T.axiomatize_refines E _) hc, hr⟩

/-- The toy checker's judgement. A statement is `[g]`, and a proof is the list of constants it
cites. `g` is proved by citing `g`, or, when `g = 2` and constant `1`'s body is visible (`Γ`), by
citing `1` and unfolding it. -/
def toyChecks (Γ : Bool) (π τ : List Nat) : Prop :=
  ∃ g, τ = [g] ∧ (g ∈ π ∨ (g = 2 ∧ 1 ∈ π ∧ Γ = true))

theorem toyChecks_of_cites {Γ : Bool} {π τ : List Nat} (h : toyChecks Γ π τ) (h1 : 1 ∉ π) :
    ∀ Γ', toyChecks Γ' π τ := by
  intro Γ'
  obtain ⟨g, hτ, hg⟩ := h
  refine ⟨g, hτ, ?_⟩
  rcases hg with hg | ⟨_, h1', _⟩
  · exact Or.inl hg
  · exact absurd h1' h1

/-- A concrete checker satisfying every law of `TT`: the laws are consistent, and the
counterexamples below are about a real instance. The environment is whether constant `1`'s body is
visible. -/
noncomputable abbrev Toy : TT where
  Const := Nat
  Expr := List Nat
  Env := Bool
  refs := id
  checks := toyChecks
  refines := fun Γ Γ' => Γ = true → Γ' = true
  mono := by
    intro Γ Γ' π τ h ⟨g, hτ, hg⟩
    exact ⟨g, hτ, hg.imp id (fun ⟨h2, h1, hΓ⟩ => ⟨h2, h1, h hΓ⟩)⟩
  axiomatize := fun E P => @ite _ (P 1) (Classical.propDecidable _) false E
  axiomatize_refines := by
    intro E P h
    by_cases hp : P 1
    · simp [hp] at h
    · simpa [hp] using h
  axiomatize_unused := by
    intro E P Q π τ hQ hc
    by_cases hq : Q 1
    · exact toyChecks_of_cites hc (hQ 1 hq) _
    · by_cases hp : P 1
      · simp only [hp, true_or, if_true] at hc ⊢; exact hc
      · simp only [hp, hq, or_self, if_false] at hc ⊢; exact hc

/-- The converse of `hyp_implies_full` fails. A gold proof that elaborates in the full environment
(the verifier's notion) may still depend on unfolding a BASE premise's body. So "the gold proof
elaborated" is strictly weaker than scmd-bench-v2's roundtrip.
@serves MC.KER.02
@headline -/
theorem cex_fullEnv_not_hyp :
    Sufficient Toy true [2] [1] (fun _ => False) ∧
      ¬ SufficientHyp Toy true [2] [1] (fun _ => False) := by
  refine ⟨⟨[1], ⟨2, rfl, Or.inr ⟨rfl, by simp, rfl⟩⟩, by simp⟩, ?_⟩
  rintro ⟨π, hc, hr⟩
  have hax : Toy.axiomatize true (· ∈ [1]) = false := by simp [Toy]
  rw [hax] at hc
  obtain ⟨g, hτ, hg⟩ := hc
  simp at hτ
  subst hτ
  rcases hg with hg | ⟨_, _, hf⟩
  · have := hr 2 hg; simp at this
  · exact absurd hf (by decide)

/-- `cex_fullEnv_not_hyp`'s row is exactly the one the roundtrip rescues: keeping its one premise
real certifies it, where axiomatizing every premise refuses it. `PFun.fixInduction_spec` is this row
with `Acc.intro` for constant `1`.
@serves MC.KER.02 -/
theorem cex_transparent :
    SufficientHypKeeping Toy true [2] [1] [1] (fun _ => False) ∧
      ¬ SufficientHyp Toy true [2] [1] (fun _ => False) := by
  refine ⟨⟨[1], ?_, by simp⟩, cex_fullEnv_not_hyp.2⟩
  have hax : Toy.axiomatize true (fun c => c ∈ [1] ∧ c ∉ [1]) = true := by simp [Toy]
  rw [hax]
  exact ⟨2, rfl, Or.inr ⟨rfl, by simp, rfl⟩⟩

end Kernel

/-! ## Source — the corpus-source contract: one interface, two sources

The trainer depends on rows, each a TARGET with a BASE and a gold proof, and on the promise that
every row is sufficient. Two sources could provide them, and they promise different things.

* **scmd-bench-v2's release** (the builder, `~/scmd-bench-v2`). The kernel re-checks every row with
  its premises reduced to axioms, save any its proof needs real (`transparent`). No release reaches
  LeanDLLM's main branch today (CF-01).
* **The as-built path.** M1's REPL extraction writes `records.jsonl` and `deps.jsonl`, and M2
  builds the shard from them. Its "sufficiency 1.0" only compares two counts (CF-04).

A **view** of a release (amendment row 7, in force on the unmerged branch `corpus/v5d-view`) is
how the first source reaches training. Its BASE is read from the text, not from the kernel term,
so it carries its own evidence (`OracleAccepts`). -/

namespace Source

open Kernel

/-- One training instance, whatever produced it. -/
structure Row (T : TT) where
  target : T.Expr
  base : List T.Const
  gold : T.Expr

/-- What the trainer depends on: rows proved in one environment under one ambient theory. -/
structure Iface (T : TT) where
  env : T.Env
  ambient : T.Const → Prop
  rows : List (Row T)

/-- Every row a source hands the trainer is sufficient in the verifier's sense. This is the one
promise the task makes (whitepaper §3), whichever source keeps it.
@clause MC.SRC.01
@enforced scmd/data/build.py::sufficiency_violations
@gate S8b.thresholds.sufficiency_frac
@measured reports/S8b-M2-dataset.json::shard.sufficiency_frac
@see CF-01
@risk R7 -/
def RowsSufficient (T : TT) (s : Iface T) : Prop :=
  ∀ r ∈ s.rows, Sufficient T s.env r.target r.base s.ambient

/-! ### Source 1: scmd-bench-v2's release -/

/-- A row as scmd-bench-v2 writes it. `premises` are the Prop-typed constants that literally occur
in the gold term, at the kernel-term level. `transparent` is the roundtrip's record for the row
(`sufficiency.jsonl`), not a `rows.jsonl` field: the premises the certificate leaves real, empty
for every row the all-axiom check accepts. -/
structure ScmdbRow (T : TT) extends Row T where
  premises : List T.Const
  transparent : List T.Const := []

/-- The roundtrip certificate for one row: with every premise outside `transparent` reduced to an
axiom of its type, the kernel still accepts the gold term. A row the all-axiom check refuses is
checked again with each single premise left real, then with all of them, and the first premises
that suffice are recorded (`Acc.rec` computes only on a real `Acc.intro`, so a proof by well-founded
recursion needs one: the compliance subset's `PFun.fixInduction_spec`). At `c2f5c57` no premise is
left real, which is the case `transparent = []`.
@clause MC.SRC.02
@upstream scmd-bench-v2@6755c9d:scmdb/stages/roundtrip.py
@upstream scmd-bench-v2@adbe6e2:docs/FORMAT.md -/
def Roundtrip (T : TT) (E : T.Env) (r : ScmdbRow T) : Prop :=
  T.checks (T.axiomatize E (fun c => c ∈ r.premises ∧ c ∉ r.transparent)) r.gold r.target

/-- The premise partition: every constant the gold term cites is a premise or ambient. The reader
re-derives it (`premise_partition_rederived`, `references_rederived`).
@clause MC.SRC.03
@upstream scmd-bench-v2@c2f5c57:reader/scmdb_reader.py::Database.verify -/
def PremisesOfTerm (T : TT) (A : T.Const → Prop) (r : ScmdbRow T) : Prop :=
  ∀ c ∈ T.refs r.gold, c ∈ r.premises ∨ A c

/-- A view's BASE holds every premise, and its other slots (the distractors) are not cited by the
gold proof. A corpus_v5d view does not promise the first half: its BASE is the text's depth-1 set,
so a premise the gold term reaches with no written name is not in it (`OracleAccepts`).
@clause MC.SRC.04
@enforced tests/unit/test_data_distractors.py::test_no_drawn_distractor_is_a_gold_dependency_or_the_target -/
def ViewCovers (T : TT) (r : ScmdbRow T) : Prop :=
  (∀ c ∈ r.premises, c ∈ r.base) ∧ ∀ c, c ∈ r.base → c ∉ r.premises → c ∉ T.refs r.gold

/-- A scmdb row is sufficient in the hypothesis-style sense, keeping its `transparent` premises
real, given its roundtrip certificate, its premise partition and a view that covers it. Reducing
the distractors to axioms as well is harmless, because the gold proof never cites them. The
roundtrip only ever leaves a premise real (`htp`).
@serves MC.SRC.02
@headline -/
theorem scmdb_row_sufficient (T : TT) (E : T.Env) (A : T.Const → Prop) (r : ScmdbRow T)
    (hrt : Roundtrip T E r) (hpt : PremisesOfTerm T A r) (hv : ViewCovers T r)
    (htp : ∀ c ∈ r.transparent, c ∈ r.premises) :
    SufficientHypKeeping T E r.target r.base r.transparent A := by
  refine ⟨r.gold, ?_, fun c hc => (hpt c hc).imp_left (hv.1 c)⟩
  have h := T.axiomatize_unused (Q := fun c => c ∈ r.base ∧ c ∉ r.premises)
    (fun c hq => hv.2 c hq.1 hq.2) hrt
  have hP : (fun c => (c ∈ r.premises ∧ c ∉ r.transparent) ∨ (c ∈ r.base ∧ c ∉ r.premises)) =
      (fun c => c ∈ r.base ∧ c ∉ r.transparent) := by
    funext c
    apply propext
    constructor
    · rintro (⟨hp, ht⟩ | ⟨hb, hp⟩)
      · exact ⟨hv.1 c hp, ht⟩
      · exact ⟨hb, fun ht => hp (htp c ht)⟩
    · rintro ⟨hb, ht⟩
      by_cases hp : c ∈ r.premises
      · exact Or.inl ⟨hp, ht⟩
      · exact Or.inr ⟨hb, hp⟩
  rw [hP] at h
  exact h

/-- The three preconditions `scmdb/release.py` checks before it publishes anything. -/
structure ReleaseInputs where
  validateOk : Bool
  roundtripOk : Bool
  constitutional : Bool

/-- `scmdb.release.release`: refuse unless validation and the kernel roundtrip are green and the
database is constitutional (its boundary is all premises, and `A` is declared by exact name).
@clause MC.SRC.05
@upstream scmd-bench-v2@c2f5c57:scmdb/release.py::release
@see CF-03 -/
def release (s : ReleaseInputs) : Except String Unit :=
  if !(s.validateOk && s.roundtripOk) then .error "validation or the kernel round trip is not green"
  else if !s.constitutional then .error "refusing to release a NON-constitutional database"
  else .ok ()

/-- A release is published exactly when all three preconditions hold. -/
theorem release_ok_iff (s : ReleaseInputs) :
    release s = .ok () ↔ s.validateOk = true ∧ s.roundtripOk = true ∧ s.constitutional = true := by
  cases hv : s.validateOk <;> cases hr : s.roundtripOk <;> cases hc : s.constitutional <;>
    simp [release, hv, hr, hc]

/-- Publishing never overwrites. An existing release directory is kept when it is identical, and
refused otherwise.
@clause MC.SRC.06
@upstream scmd-bench-v2@c2f5c57:scmdb/release.py::release -/
def publish {α : Type} [DecidableEq α] (existing : Option α) (new : α) : Except String α :=
  match existing with
  | none => .ok new
  | some old => if old = new then .ok old else .error "releases are never overwritten"

theorem publish_never_overwrites {α : Type} [DecidableEq α] {old new x : α}
    (h : publish (some old) new = .ok x) : x = old ∧ old = new := by
  simp only [publish] at h
  by_cases heq : old = new
  · rw [if_pos heq] at h; cases h; exact ⟨rfl, heq⟩
  · rw [if_neg heq] at h; cases h

/-- A published scmdb release: its rows, what its green stages certify about them, and its
identity. `database_id` is the sha256 of `{format, files, boundary}` and folds no tokenizer
(`scmdb/stages/database.py`). -/
structure Release (T : TT) where
  databaseId : Common.Digest
  env : T.Env
  ambient : T.Const → Prop
  rows : List (ScmdbRow T)
  inputs : ReleaseInputs
  roundtrip_green : inputs.roundtripOk = true → ∀ r ∈ rows, Roundtrip T env r
  validate_green : inputs.validateOk = true → ∀ r ∈ rows, PremisesOfTerm T ambient r
  /-- The roundtrip leaves only premises real: each retry drops one premise, or all of them, from
  the axiomatised list. -/
  transparent_premises : inputs.roundtripOk = true → ∀ r ∈ rows, ∀ c ∈ r.transparent, c ∈ r.premises

/-- What a published release buys the trainer. Every row of a view that covers its premises is
sufficient in both senses: the hypothesis-style one by the certificates, with its `transparent`
premises kept real, and the verifier's by weakening.
@serves MC.SRC.01
@serves MC.SRC.05
@headline -/
theorem release_sufficient (T : TT) (rel : Release T) (hpub : release rel.inputs = .ok ())
    (hview : ∀ r ∈ rel.rows, ViewCovers T r) :
    ∀ r ∈ rel.rows, SufficientHypKeeping T rel.env r.target r.base r.transparent rel.ambient ∧
      Sufficient T rel.env r.target r.base rel.ambient := by
  intro r hr
  obtain ⟨hv, hrt, _⟩ := (release_ok_iff rel.inputs).mp hpub
  have h := scmdb_row_sufficient T rel.env rel.ambient r (rel.roundtrip_green hrt r hr)
    (rel.validate_green hv r hr) (hview r hr) (rel.transparent_premises hrt r hr)
  exact ⟨h, hyp_keeping_implies_full h⟩

/-- A covered row the all-axiom check accepted (no premise kept real) is sufficient in exactly
the hypothesis-style sense whitepaper §3 v1.2 poses. That is every row of the compliance subset
but one.
@serves MC.SRC.02 -/
theorem release_sufficient_hyp (T : TT) (rel : Release T) (hpub : release rel.inputs = .ok ())
    (hview : ∀ r ∈ rel.rows, ViewCovers T r) :
    ∀ r ∈ rel.rows, r.transparent = [] → SufficientHyp T rel.env r.target r.base rel.ambient := by
  intro r hr h0
  have h := (release_sufficient T rel hpub hview r hr).1
  rw [h0] at h
  exact keeping_nil_iff.mp h

/-- scmd-bench-v2's roles partition every constant. Declared-ambient constants (by exact name) are
ambient; Prop-typed constants that are neither projections nor instances are premises; everything
else is vocabulary. A function of each constant, so the partition holds by construction.
@clause MC.SRC.07
@upstream scmd-bench-v2@c2f5c57:scmdb/roles.py
@see CF-02 -/
inductive Role
  | premise
  | vocabulary
  | ambient
  deriving DecidableEq

/-- `scmdb/stages/examples.py`'s premise rule v1: the first test that fires decides the role. -/
def roleOf (declaredAmbient isProp isProjection isInstance : Bool) : Role :=
  if declaredAmbient then .ambient
  else if isProp && !isProjection && !isInstance then .premise
  else .vocabulary

/-! ### Source 2: the as-built path, M1 records → M2 shard -/

/-- A row as LeanDLLM builds it today. M1's records give the gold proof, and `deps.jsonl` may or
may not carry a dependency record for it. -/
structure AsBuiltRow (T : TT) extends Row T where
  deps : Option (List T.Const)

/-- `scmd/data/build.py`: a missing record becomes the empty list (`deps_by_name.get(name, ())`),
where Article 6 says the row should be refused. -/
def AsBuiltRow.depsOrEmpty {T : TT} (r : AsBuiltRow T) : List T.Const := r.deps.getD []

/-- The check the build runs and reports as `shard.sufficiency_frac`: as many gold slots as deps.
It compares two counts. It re-checks nothing, and a row with no record passes it as 0 = 0.
@clause MC.SRC.08
@enforced scmd/data/build.py::sufficiency_violations
@violated CF-04 -/
def CountCheck {T : TT} (goldSlots : Nat) (r : AsBuiltRow T) : Prop :=
  goldSlots = r.depsOrEmpty.length

/-- S3's gold oracle, as a hypothesis: the row has a record, and its gold proof checks and cites
only those deps and `A`. It is measured, at 1.000 over a 200-target fixture, not proved.
@clause MC.SRC.09
@gate S3.thresholds.gold_oracle_min
@measured reports/S3-M1-lean.json::verify.gold_oracle -/
def GoldUsesOnlyDeps (T : TT) (E : T.Env) (A : T.Const → Prop) (r : AsBuiltRow T) : Prop :=
  ∃ ds, r.deps = some ds ∧ T.checks E r.gold r.target ∧ ∀ c ∈ T.refs r.gold, c ∈ ds ∨ A c

/-- The as-built path's sufficiency rests on the oracle hypothesis, not on the count check: given
the oracle and a BASE that holds every dep, the row is sufficient.
@serves MC.SRC.09
@headline -/
theorem records_sufficient_of_oracle (T : TT) (E : T.Env) (A : T.Const → Prop) (r : AsBuiltRow T)
    (ho : GoldUsesOnlyDeps T E A r) (hb : ∀ c ∈ r.depsOrEmpty, c ∈ r.base) :
    Sufficient T E r.target r.base A := by
  obtain ⟨ds, hds, hc, hr⟩ := ho
  refine ⟨r.gold, hc, fun c hcr => (hr c hcr).imp_left fun hd => hb c ?_⟩
  simp [AsBuiltRow.depsOrEmpty, hds, hd]

/-- The count check buys nothing on its own. A row with no deps record passes it as 0 = 0 and is
still not sufficient.
@serves MC.SRC.08
@serves CF-04
@headline -/
theorem cex_bookkeeping :
    ∃ r : AsBuiltRow Toy, r.deps = none ∧ CountCheck 0 r ∧
      ¬ Sufficient Toy true r.target r.base (fun _ => False) := by
  refine ⟨⟨⟨[2], [], []⟩, none⟩, rfl, rfl, ?_⟩
  rintro ⟨π, ⟨g, hτ, hg⟩, hr⟩
  simp at hτ
  subst hτ
  rcases hg with hg | ⟨_, h1, _⟩
  · have := hr 2 hg; simp at this
  · have := hr 1 h1; simp at this

/-- The as-built shard is not self-contained. A run reads `records.jsonl` and `deps.jsonl` live,
and the deps are keyed by declaration name, which repeats (the last duplicate wins). Article 9
forbids name keys.
@clause MC.SRC.10
@enforced scmd/train/run.py::ShardSource.from_host
@violated CF-05 -/
def KeyedByPosition {R K : Type} (rows : List R) (key : R → K) : Prop :=
  (rows.map key).Nodup

/-! ### Amendment row 7: the tokenizer-agnostic database and its views

Adopted 2026-10-01 on `corpus/v5d-view` (`97ce141`), not on `corpus/constitution`, which still
carries the draft (`2ad62f5`). Neither branch is merged. -/

/-- Row 7: the corpus is a scmdb release pinned by `database_id`, which folds no tokenizer, and a
training set is a view. `view_id` folds the database, the tokenizer, the view spec (geometry
included), the split spec's bytes and a digest of the view code and the vendored reader
(`scmd/data/view/spec.py::view_id`). A view build refuses every database but its pinned one
(`ViewBuilder.__init__`, NC-14). Row 7(iv)'s other half, a run refusing a shard whose `view_id`
differs from its config's, is not built: the run records `view_id` and compares the universe
sidecar's bytes, and no config names a `view_id` (CF-34).
@clause MC.SRC.11
@branch corpus/v5d-view@97ce141:doc/corpus-constitution.md state=partial
@see CF-33
@see CF-34 -/
structure ViewSpec where
  databaseId : Common.Digest
  tokenizerId : Common.Digest
  geometry : List (String × Nat)
  viewSpecDigest : Common.Digest
  splitSpecDigest : Common.Digest
  viewCodeDigest : Common.Digest

/-- A view build refuses a database other than the one its spec pins. -/
def ViewPinsDatabase {α : Type} (build : ViewSpec → Common.Digest → Except String α) : Prop :=
  ∀ v d, d ≠ v.databaseId → ∃ e, build v d = .error e

/-- A corpus_v5d view's evidence that a row is sufficient: its gold oracle, as a hypothesis on the
row. The view's BASE is the text's depth-1 set, every constant a denoting reference span of the
statement or proof names, plus distractors (`scmd/data/view/build.py::gold_of`). It is not the
release row's `premises`.
The oracle has three conditions:
1. Lean accepts the decoded gold against the decoded target in the declaration's own scope, at the
   database's pin. That is scmd-bench's `scmdb rowcheck`, spawned by `scmd.lean.v5d_oracle` (CF-03).
2. Every reference token resolves to its constant.
3. Every constant the text denotes is at a reference token, or is the target itself.
What the elaborated term reaches with no written name records no denoting occurrence: an instance,
or a lemma `simp` found by itself. Article 3's term half reports that surplus and does not require
it in BASE. Here it is `S`, with a recursive call to the target counted in it.
Measured, not proved: all 5,172 rows of an ms16k view of the compliance subset (database
`43a60b63…`) passed (`corpus/v5d-view`'s `reports/gaps/S43d.json`). The pinned 1,000 of `[S43d]`
wait for the full database.
@clause MC.SRC.12
@branch corpus/v5d-view@71bd7ef:scmd/data/view/oracle.py state=live-subset
@see CF-03 -/
def OracleAccepts (T : TT) (E : T.Env) (A S : T.Const → Prop) (r : Row T) : Prop :=
  T.checks E r.gold r.target ∧ ∀ c ∈ T.refs r.gold, c ∈ r.base ∨ A c ∨ S c

/-- What the oracle buys a view row: the verifier's sufficiency, with the surplus counted as
ambient. It is the as-built path's shape (`records_sufficient_of_oracle`), with the boundary read
from the text, and it is weaker than `release_sufficient`: no axiom is involved.
@serves MC.SRC.12
@headline -/
theorem view_sufficient_of_oracle (T : TT) (E : T.Env) (A S : T.Const → Prop) (r : Row T)
    (ho : OracleAccepts T E A S r) : Sufficient T E r.target r.base (fun c => A c ∨ S c) :=
  ⟨r.gold, ho.1, ho.2⟩

/-- The surplus is load-bearing, so the view does not inherit `release_sufficient`. Suppose a
gold proof reaches premise `1` with no written name. Its view row has an empty BASE and passes
the oracle. It does not cover the release row, whose premises hold `1`. And it is not sufficient
under `A` alone.
@serves MC.SRC.12
@serves MC.SRC.04
@headline -/
theorem cex_view_surplus :
    OracleAccepts Toy true (fun _ => False) (· = 1) ⟨[2], [], [1]⟩ ∧
      ¬ ViewCovers Toy { target := [2], base := [], gold := [1], premises := [1] } ∧
      ¬ Sufficient Toy true [2] [] (fun _ => False) := by
  refine ⟨⟨⟨2, rfl, Or.inr ⟨rfl, by simp, rfl⟩⟩, by simp⟩, fun hv => by simpa using hv.1 1, ?_⟩
  rintro ⟨π, ⟨g, hτ, hg⟩, hr⟩
  simp at hτ
  subst hτ
  rcases hg with hg | ⟨_, h1, _⟩
  · have := hr 2 hg; simp at this
  · have := hr 1 h1; simp at this

end Source

/-! ## Constitution — the corpus constitution's thirteen articles

Ratified on the unmerged branch `corpus/constitution`, where amendment rows 1–6 are in force and
row 7 is a draft. The unmerged branch `corpus/v5d-view` merged it and adopted row 7 (`97ce141`,
`Source.ViewSpec`), so rows 1–7 are in force there. The articles bind the corpus a builder produces
and every view of it. Each `state=` is that branch's own enforcement map, and an article whose
state differs on the two branches carries one `@branch` per branch. -/

namespace Constitution

/-- What a view shows for one row: every constant occurrence (in the target, the gold proof and the
slots' own types), the row's boundary, its BASE, and the declared ambient theory. -/
structure Subject (C : Type) where
  occurrences : List C
  boundary : List C
  base : List C
  declaredAmbient : C → Prop

/-- Article 1. Constants are references, never names: every occurrence is one token — a pointer to
a BASE slot, or a declared-ambient constant's own token. Since row 7 it holds at two levels: in a
database one occurrence is one reference span, and in a view one span is one token. On the
compliance subset's database the strict check is `xfail(strict)` on three recorded gaps
(GAP-M2-036…038, `corpus/v5d-view`'s ledger), and the view refuses the rows they touch.
@clause MC.CON.01
@branch corpus/constitution@44159e5:doc/corpus-constitution.md state=live
@see CF-32
@branch corpus/v5d-view@535f8b0:doc/corpus-constitution.md state=live-subset -/
def art1 {C : Type} (s : Subject C) : Prop :=
  ∀ c ∈ s.occurrences, c ∈ s.base ∨ s.declaredAmbient c

/-- Article 2. The ambient theory is Lean syntax plus constants a corpus declares by exact name.
Nothing is ambient by default, by module path or by host config. The evaluator's `AMBIENT_V1`
makes every non-`Mathlib.` constant ambient by module prefix (CF-30).
@clause MC.CON.02
@branch corpus/constitution@44159e5:doc/corpus-constitution.md state=live-subset
@branch corpus/v5d-view@535f8b0:doc/corpus-constitution.md state=live-subset
@violated CF-30 -/
def art2 {C : Type} (ambient : C → Prop) (declared : List C) : Prop :=
  ∀ c, ambient c ↔ c ∈ declared

/-- Article 3, source half. The boundary is the depth-1 constants the target and its proof name, as
the elaborator resolved them; BASE carries the boundary minus `A`.
@clause MC.CON.03
@branch corpus/constitution@44159e5:doc/corpus-constitution.md state=live -/
def art3 {C : Type} (s : Subject C) : Prop :=
  ∀ c ∈ s.boundary, ¬ s.declaredAmbient c → c ∈ s.base

/-- Article 3, term half. The kernel term's references are recorded and checked; its surplus over
the source boundary is reported, not required.
@clause MC.CON.04
@branch corpus/constitution@44159e5:doc/corpus-constitution.md state=partial -/
def art3Term {C : Type} (termRefs recorded : List C) : Prop :=
  ∀ c ∈ termRefs, c ∈ recorded

/-- Article 3 is exactly what makes Article 1 total. When every occurrence is a boundary constant,
a BASE that carries the boundary minus `A` gives every occurrence its one token.
@serves MC.CON.01
@serves MC.CON.03
@headline -/
theorem art3_makes_art1_total {C : Type} (s : Subject C)
    (hocc : ∀ c ∈ s.occurrences, c ∈ s.boundary) (h3 : art3 s) : art1 s := by
  intro c hc
  by_cases ha : s.declaredAmbient c
  · exact Or.inr ha
  · exact Or.inl (h3 c (hocc c hc) ha)

/-- Article 4. Locals are canonical: binders are renamed `x₀, x₁, …` and hypotheses `h₀, h₁, …`,
in order of first binding, and the renamed proof must still elaborate. Row 4 deferred it to
corpus_v5d, the first corpus built under it. scmd-bench's elab pass renames every printed binder,
and its row check refuses a row whose canonical form does not elaborate.
@clause MC.CON.05
@branch corpus/constitution@44159e5:doc/corpus-constitution.md state=deferred
@branch corpus/v5d-view@535f8b0:doc/corpus-constitution.md state=live-subset -/
def art4 (locals : List String) (canonical : Nat → String) : Prop :=
  ∀ i (h : i < locals.length), locals[i] = canonical i

/-- Article 5. Every input that decides a row is an input of the corpus: it is named in a committed
spec, folds into `corpus_id`, and a consumer refuses an artifact recorded under another digest.
@clause MC.CON.06
@branch corpus/constitution@44159e5:doc/corpus-constitution.md state=partial
@branch corpus/v5d-view@535f8b0:doc/corpus-constitution.md state=partial
@see CF-34 -/
def art5 (deciding folded : List String) : Prop :=
  ∀ x ∈ deciding, x ∈ folded

/-- Article 6. Refuse, never default: a row missing information it needs is refused under a named
reason, never built from a default. The as-built path defaults a missing deps record to the empty
list (CF-04).
@clause MC.CON.07
@branch corpus/constitution@44159e5:doc/corpus-constitution.md state=partial
@violated CF-04 -/
def art6 {α β : Type} (build : Option α → Except String β) : Prop :=
  ∃ e, build none = .error e

/-- Article 7. Every row is accounted for: the input count equals the rows emitted plus every
refusal, itemised by reason.
@clause MC.CON.08
@branch corpus/constitution@44159e5:doc/corpus-constitution.md state=partial
@enforced tests/unit/test_data_drop_accounting.py::test_n_dropped_is_the_sum_of_the_declared_counters_and_nothing_else -/
def art7 (nIn nEmitted : Nat) (refusals : List Nat) : Prop :=
  nIn = nEmitted + refusals.foldr (· + ·) 0

/-- Article 8. One admissibility contract on both sides of training: the corpus's gold proofs and
the evaluator are held to the same boundary and the same `A`. There are three `A`s today (CF-30).
@clause MC.CON.09
@branch corpus/constitution@44159e5:doc/corpus-constitution.md state=not-built
@violated CF-30 -/
def art8 {C : Type} (corpusA evalA : C → Prop) : Prop :=
  ∀ c, corpusA c ↔ evalA c

/-- Article 9. Rows are keyed by position, never by name: `decls.txt` repeats names by
construction.
@clause MC.CON.10
@branch corpus/constitution@44159e5:doc/corpus-constitution.md state=live
@enforced tests/unit/test_data_splits.py::test_split_indices_is_positional_because_decl_names_repeat
@violated CF-05 -/
def art9 {R K : Type} (rows : List R) (key : R → K) : Prop :=
  (rows.map key).Nodup

/-- Article 10. A guard is proven by making it fail: every compliance check ships with a mutated
input or configuration under which it must fire.
@clause MC.CON.11
@branch corpus/constitution@44159e5:doc/corpus-constitution.md state=partial -/
def art10 {G I : Type} (guards : List G) (control : G → I) (fires : G → I → Bool) : Prop :=
  ∀ g ∈ guards, fires g (control g) = true

/-- Article 11. Every slot carries a true statement: distractors are drawn from real premises, and
a presented paraphrase is proved equivalent to what it replaces.
@clause MC.CON.12
@branch corpus/constitution@44159e5:doc/corpus-constitution.md state=not-built -/
def art11 (slots : List Prop) : Prop :=
  ∀ β ∈ slots, β

/-- The hypothesis-style substrate stated in Lean's own logic: a solution to an instance proves
the goal from the slots taken as hypotheses. -/
def Solves (slots : List Prop) (goal : Prop) : Prop :=
  (∀ β ∈ slots, β) → goal

/-- Article 11(b). One false slot solves every target without selecting anything, which is why
the near-miss tier was withdrawn.
@serves MC.CON.12
@headline -/
theorem false_slot_trivializes (slots : List Prop) (h : False ∈ slots) (goal : Prop) :
    Solves slots goal :=
  fun hall => (hall False h).elim

/-- With every slot true, a solution proves the goal outright: BASE adds nothing the environment
did not already hold.
@serves MC.CON.12 -/
theorem true_base_solution_is_real (slots : List Prop) (goal : Prop) (htrue : art11 slots)
    (hs : Solves slots goal) : goal :=
  hs htrue

/-- Depth-`k` reachability over the stored reference graph `g`: `e` is at most `k` reference steps
from `d`. -/
inductive InClosure {D : Type} (g : D → List D) : Nat → D → D → Prop
  | self {k : Nat} {d : D} : InClosure g k d d
  | step {k : Nat} {d e f : D} : f ∈ g d → InClosure g k f e → InClosure g (k + 1) d e

/-- Article 12. The corpus is a database of declarations with its reference graph stored, so the
depth-`k` closure of any row is a query that needs no Lean. A training set is a view whose BASE
carries the target's depth-1 references minus `A`. On `corpus/v5d-view` both halves are built, in
scmdb/4 and in the view (`gold_of`), and the LeanDLLM tests the Article names are not written.
@clause MC.CON.13
@branch corpus/constitution@44159e5:doc/corpus-constitution.md state=not-built
@branch corpus/v5d-view@535f8b0:doc/corpus-constitution.md state=partial
@upstream scmd-bench-v2@c2f5c57:reader/scmdb_reader.py::Database.closure -/
def art12 {D : Type} (g : D → List D) (target : D) (base : List D) (ambient : D → Prop) : Prop :=
  ∀ e, InClosure g 1 target e → e ≠ target → ¬ ambient e → e ∈ base

/-- Closures grow with depth.
@serves MC.CON.13 -/
theorem closure_mono {D : Type} (g : D → List D) {k k' : Nat} (h : k ≤ k') {d e : D}
    (hc : InClosure g k d e) : InClosure g k' d e := by
  induction hc generalizing k' with
  | self => exact .self
  | step hf _ ih =>
    obtain ⟨j, rfl⟩ : ∃ j, k' = j + 1 := ⟨k' - 1, by omega⟩
    exact .step hf (ih (by omega))

/-- A direct reference is in every closure of depth at least one.
@serves MC.CON.13 -/
theorem depth1_sub_closure {D : Type} (g : D → List D) {k : Nat} (hk : 1 ≤ k) {d e : D}
    (he : e ∈ g d) : InClosure g k d e :=
  closure_mono g hk (.step he .self)

/-- Article 13. Comments are not data. No token stream carries comment text, and the text a
tokenizer was fit to must be certified comment-free by a `fit_text` record on its card. No card
carries one (CF-12).
@clause MC.CON.14
@branch corpus/constitution@44159e5:doc/corpus-constitution.md state=live-subset
@branch corpus/v5d-view@535f8b0:doc/corpus-constitution.md state=live-subset
@violated CF-12 -/
def art13 {Tok : Type} (streams : List (List Tok)) (isComment : Tok → Bool) (fitTextStripped : Bool) :
    Prop :=
  (∀ s ∈ streams, ∀ t ∈ s, isComment t = false) ∧ fitTextStripped = true

end Constitution

/-! ## Tokenizer — M4 `scmd.tok`

M4 owns the artifacts, the layout codec, encode and decode, and pointer rendering. It must not
decide *what* text is tokenised; that is M2's. -/

namespace Tokenizer

open Alphabet

/-- A tokenizer as the rest of the pipeline sees it (`hf.LeanTokenizer`, `pure.PureTokenizer`): an
artifact key, its content id, the strings it promises to round-trip, and encode and decode over its
`V` word ids. Pointers are not words: they live only in the output space (`Alphabet.Out`). -/
structure Iface (V : Nat) where
  key : String
  id : Common.Digest
  admissible : String → Prop
  encode : String → List (Fin V)
  decode : List (Fin V) → String

/-- The frozen vocabulary layout. `V` is a trained size, and the eight specials sit at ids 0–7
inside it. No `<ptr:*>` token exists.
@clause MC.TOK.01
@enforced scmd/tok/artifacts.py::check_vocab_layout
@enforced tests/unit/test_tok_artifacts.py::test_every_artifact_has_the_frozen_vocabulary_layout
@enforced tests/unit/test_tok_artifacts.py::test_check_vocab_layout_actually_rejects_each_way_it_can_be_wrong -/
def VocabLayout (V : Nat) (tokenAt : Fin V → String) : Prop :=
  V ∈ Common.vocabSizes ∧
    (∀ i : Fin V, ∀ h : i.val < Common.specialTokens.length,
      tokenAt i = Common.specialTokens[i.val]'h) ∧
    ∀ i : Fin V, ¬ (tokenAt i).startsWith "<ptr:"

/-- Round trip: decoding the encoding of an admissible string gives it back, byte for byte. A
string is admissible when the layout codec accepts it (`codec_roundtrip_iff`) and every character
is in the artifact's alphabet; any other character becomes `<unk>`.
@clause MC.TOK.02
@enforced tests/unit/test_tok_tokenizer.py::test_every_committed_source_file_round_trips_through_both
@gate S4.thresholds.roundtrip_frac
@gate S4.thresholds.unk_rate_max
@measured reports/S4-M4-tokenizer.json::tok.roundtrip_frac -/
def RoundTrip {V : Nat} (t : Iface V) : Prop :=
  ∀ s, t.admissible s → t.decode (t.encode s) = s

/-- Distinct admissible texts never share a token sequence.
@serves MC.TOK.02 -/
theorem roundtrip_injective {V : Nat} (t : Iface V) (h : RoundTrip t) {s s' : String}
    (hs : t.admissible s) (hs' : t.admissible s') (he : t.encode s = t.encode s') : s = s' := by
  rw [← h s hs, ← h s' hs', he]

/-- The layout codec's newline marker, `↵`. It occurs zero times in mathlib. -/
def nlMarker : Char := '↵'
/-- The Metaspace space marker, `▁`. -/
def spMarker : Char := '▁'

/-- A model of the codec's character map. A newline becomes `↵`, and any other whitespace becomes
`▁`: that is Metaspace's behaviour, and the reason a tab cannot survive. -/
def encChar (c : Char) : Char :=
  if c = '\n' then nlMarker else if c.isWhitespace then spMarker else c

/-- The inverse map on the codec's side. -/
def decChar (c : Char) : Char :=
  if c = nlMarker then '\n' else if c = spMarker then ' ' else c

/-- What the codec accepts for one character: not a marker, and no whitespace but space and
newline. -/
def AdmissibleChar (c : Char) : Prop :=
  c ≠ nlMarker ∧ c ≠ spMarker ∧ (c.isWhitespace = true → c = ' ' ∨ c = '\n')

/-- The codec refuses a marker character, and any whitespace Metaspace would silently turn into a
space, rather than producing an ambiguous string (`LayoutCodec.check`).
@clause MC.TOK.03
@enforced scmd/tok/codec.py::LayoutCodec.check
@enforced tests/unit/test_tok_codec.py::test_encode_refuses_the_marker_characters_rather_than_producing_an_ambiguous_string
@enforced tests/unit/test_tok_codec.py::test_encode_refuses_whitespace_metaspace_would_silently_turn_into_a_space
@gap GAP-TOK-001 -/
def Admissible (s : List Char) : Prop :=
  ∀ c ∈ s, AdmissibleChar c

theorem decChar_encChar_iff (c : Char) : decChar (encChar c) = c ↔ AdmissibleChar c := by
  unfold AdmissibleChar
  by_cases hw : c.isWhitespace = true
  · have h4 : ((c = ' ' ∨ c = '\t') ∨ c = '\r') ∨ c = '\n' := by
      simpa [Char.isWhitespace] using hw
    rcases h4 with ((rfl | rfl) | rfl) | rfl <;> decide
  · have hw' : c.isWhitespace = false := by simpa using hw
    by_cases ha : c = nlMarker
    · subst ha; decide
    · by_cases hb : c = spMarker
      · subst hb; decide
      · have h1 : c ≠ '\n' := fun h => by subst h; exact absurd hw' (by decide)
        simp [decChar, encChar, h1, hw', ha, hb]

/-- GAP-TOK-001's lesson as a theorem: the codec round-trips a text exactly when the text is
admissible. No decoder can buy round trip back. A lossy map at encode time, or a marker already
in the text, loses the text for good.
@serves MC.TOK.03
@headline -/
theorem codec_roundtrip_iff (s : List Char) : s.map (decChar ∘ encChar) = s ↔ Admissible s := by
  induction s with
  | nil => simp [Admissible]
  | cons c s ih =>
    simp only [List.map_cons, List.cons.injEq, Function.comp, Admissible, List.mem_cons,
      forall_eq_or_imp]
    rw [decChar_encChar_iff, ih]
    rfl

/-- The two implementations agree id for id on every admissible string. They are compared on
ms16k, ms16kt, ms32k and ms32kt only (CF-11). They disagree on literal special spellings such as
`<mask>` in the text (CF-10).
@clause MC.TOK.04
@enforced tests/unit/test_tok_tokenizer.py::test_the_two_implementations_agree_id_for_id_on_real_declarations
@violated CF-10
@see CF-11 -/
def Parity {V : Nat} (hf pure : Iface V) : Prop :=
  ∀ s, hf.admissible s → hf.encode s = pure.encode s

/-- A tokenizer's identity is the sha256 of its artifact's bytes. A shard records it, and a run
compares it (`Shard.VocabContract`).
@clause MC.TOK.05
@enforced scmd/common/ids.py::tokenizer_id -/
def ContentId {V : Nat} (t : Iface V) (sha256 : String → Common.Digest) (artifactBytes : String) :
    Prop :=
  t.id = sha256 artifactBytes

/-- ms32k extends ms16k id for id: every ms16k word keeps its id and its decoding. An ms16k shard's
words therefore decode under ms32k, but its pointers must still be read at ms16k's offset
(`Shard.vocab_contract_iff`).
@clause MC.TOK.06
@enforced tests/unit/test_main150m_eval_prereg.py::test_ms32k_is_a_strict_superset_of_ms16k_id_for_id
@see CF-11 -/
structure Extends {V₁ V₂ : Nat} (t₁ : Iface V₁) (t₂ : Iface V₂) : Prop where
  le : V₁ ≤ V₂
  decode_eq : ∀ ids : List (Fin V₁), t₂.decode (ids.map (Fin.castLE le)) = t₁.decode ids

/-- M4 does not import M1: the tokenizer never talks to Lean. `scmd/tok/align.py` imports
`scmd.lean` inside two functions (CF-09).
@clause MC.TOK.07
@prose scmd/tok/complete.py "M4 does not import M1"
@violated CF-09 -/
def DoesNotImportLean (imports : Common.Module → Common.Module → Prop) : Prop :=
  ¬ imports .tok .lean

/-- `scmd.tok.render.render_proof`. A word renders as itself; pointer `V + k` renders as the REAL
name in slot `k`, never the randomised name the model read. A pointer past the end of BASE raises
`PointerError` rather than rendering empty.
@clause MC.TOK.08
@enforced scmd/tok/render.py::render_proof
@enforced tests/unit/test_tok_render.py::test_a_pointer_renders_as_the_premise_occupying_that_slot
@enforced tests/unit/test_tok_render.py::test_a_pointer_past_the_end_of_base_raises_rather_than_rendering_empty
@gate S5.thresholds.render_exact_frac
@measured reports/S5-M4-tokenizer.json::tok.render_exact_frac -/
def renderChecked {V K : Nat} {N : Type} (names : List N) :
    List (Out V K) → Except String (List (Fin V ⊕ N))
  | [] => .ok []
  | o :: os =>
    match o.view with
    | .inl w => (renderChecked names os).map (.inl w :: ·)
    | .inr k =>
      if h : k.val < names.length then (renderChecked names os).map (.inr names[k.val] :: ·)
      else .error "PointerError"

end Tokenizer

/-! ## Shard — M2 `scmd.data`: the manifest, the per-epoch example, and the splits

M2 owns the shard schema, the splits, distractors, per-epoch assembly and the ablations. It must
not spawn Lean or import torch. -/

namespace Shard

open Alphabet

/-- The manifest's `geometry` block (`scmd.data.shard.ShardGeometry`). -/
structure Geometry where
  vocabSize : Nat
  lt : Nat
  ly : Nat
  lp : Nat
  kMax : Nat
  dMax : Nat
  nameLp : Nat
  deriving DecidableEq

/-- This checkout's geometry at vocabulary `V`. -/
def Geometry.current (V : Nat) : Geometry :=
  ⟨V, Common.lt, Common.ly, Common.lp, Common.kMax, Common.dMax, Common.nameLp⟩

/-- The fields of `manifest.json` the contracts read. -/
structure Manifest where
  schema : Nat
  corpusId : Common.Digest
  tokenizerId : Common.Digest
  geometry : Geometry

/-- A shard is read only at this checkout's schema and geometry, and at the geometry of the model
reading it. `assert_current` checks the first two. Nothing compares a model tier's `lt`, `ly` or
`lp` with the shard's, and `PILOT_V5` differs (CF-08).
@clause MC.SHD.01
@enforced scmd/data/shard.py::ShardGeometry.assert_current
@enforced tests/unit/test_data_shard.py::test_every_geometry_field_is_checked_not_just_lp
@violated CF-08
@see CF-06 -/
def GeometryAgrees (m : Manifest) (modelLt modelLy modelLp modelKMax : Nat) : Prop :=
  m.schema = Common.shardSchema ∧ m.geometry = Geometry.current m.geometry.vocabSize ∧
    modelLt = m.geometry.lt ∧ modelLy = m.geometry.ly ∧ modelLp = m.geometry.lp ∧
      modelKMax = m.geometry.kMax

/-- The vocabulary contract (GAP-RUNS-016's repair). The shard's tokenizer is the run's, and the
shard's `V` is the model's pointer offset. It is checked before the GPU lease, and again by every
consumer that opens a shard.
@clause MC.SHD.02
@enforced scmd/data/shard.py::vocab_contract
@enforced scmd/train/run.py::check_shard_vocab_contract
@enforced scmd/train/run.py::ShardSource.check_contract
@enforced tests/unit/test_train_run.py::test_main150m_as_shipped_is_refused_against_the_shard_it_trained_on
@gap GAP-RUNS-016 -/
def VocabContract (m : Manifest) (runTokenizerId : Common.Digest) (modelV : Nat) : Prop :=
  m.tokenizerId = runTokenizerId ∧ m.geometry.vocabSize = modelV

/-- Every pointer label a shard writes reads back as its own slot exactly when the model's `V` is
the shard's. This is why the contract's second half exists.
@serves MC.SHD.02
@headline -/
theorem vocab_contract_iff (Vs Vm K : Nat) (hK : 0 < K) :
    (∀ k : Fin K, readLabel Vm K (ptrLabel Vs k) = some (.inr k)) ↔ Vs = Vm := by
  constructor
  · intro h
    have h0 := h ⟨0, hK⟩
    simp only [readLabel, ptrLabel] at h0
    split at h0
    · simp at h0
    · split at h0
      · simp at h0; omega
      · simp at h0
  · rintro rfl k
    simp [readLabel, ptrLabel]

/-- GAP-RUNS-016, generalised. When the model's vocabulary is larger than the shard's by at least
`K`, every pointer label reads as an ordinary word, and the model never sees a pointer.
@serves MC.SHD.02
@headline -/
theorem gap_runs_016 (Vs Vm K : Nat) (h : Vs + K ≤ Vm) (k : Fin K) :
    ∃ w : Fin Vm, readLabel Vm K (ptrLabel Vs k) = some (.inl w) := by
  have hk := k.isLt
  have hlt : Vs + k.val < Vm := by omega
  exact ⟨⟨Vs + k.val, hlt⟩, by unfold readLabel ptrLabel; rw [dif_pos hlt]⟩

/-- The incident's own numbers. corpus_v2 is ms16k-encoded (pointer labels `16384 + slot`),
`main150m.toml` said ms32k (`V = 32,768`), and `K = 64`: all 64 pointer labels were read as
words, for 263,800 steps.
@serves MC.SHD.02 -/
theorem gap_runs_016_main150m (k : Fin 64) :
    ∃ w : Fin 32768, readLabel 32768 64 (ptrLabel 16384 k) = some (.inl w) :=
  gap_runs_016 16384 32768 64 (by decide) k

/-- Neither half of the contract is redundant. A shard encoded with ms16k and read with ms16kt
(both `V = 16,384`) passes the `V` check and fails the id check. An ms16k shard read with the right
tokenizer by the MAIN tier (`V = 32,768`) passes the id check and fails the `V` check, which is
GAP-RUNS-016's configuration.
@serves MC.SHD.02 -/
theorem vocab_conjuncts_independent :
    let m : Manifest := ⟨2, "corpus_v2", "ms16k", Geometry.current 16384⟩
    (m.geometry.vocabSize = 16384 ∧ ¬ VocabContract m "ms16kt" 16384) ∧
      (m.tokenizerId = "ms16k" ∧ ¬ VocabContract m "ms16k" 32768) := by
  simp [VocabContract, Geometry.current]

/-- On disk a proof label points into the example's dependency list: `V + j` with `j < D_MAX`,
never a BASE slot (`dep_indexed_v1`).
@clause MC.SHD.03
@enforced tests/unit/test_data_shard.py::test_a_proof_label_indexes_the_dep_list_and_not_a_base_slot
@see CF-07 -/
abbrev DiskLabel (V D : Nat) := Out V D

/-- Assembly re-points dependency `j` to the slot it was dealt: `V + j` becomes `V + slotOf j`
(`assemble.py:257-258`). Words are untouched.
@clause MC.SHD.04
@enforced scmd/data/assemble.py::assemble
@enforced tests/unit/test_data_assemble.py::test_the_proof_points_at_the_slot_the_premise_actually_occupies -/
def repoint {V D K : Nat} (slotOf : Fin D → Fin K) (o : DiskLabel V D) : Out V K :=
  match o.view with
  | .inl w => Out.ofView (.inl w)
  | .inr j => Out.ofView (.inr (slotOf j))

/-- Re-pointing preserves the rendered proof, as long as each dependency's name sits in the slot it
was dealt. `Alphabet.render_shuffle` is the special case `D = K`.
@serves MC.SHD.04
@headline -/
theorem repoint_render {V D K : Nat} {N : Type} (slotOf : Fin D → Fin K) (depNames : Fin D → N)
    (slotNames : Fin K → N) (hnames : ∀ j, slotNames (slotOf j) = depNames j)
    (ys : List (DiskLabel V D)) :
    render slotNames (ys.map (repoint slotOf)) = render depNames ys := by
  induction ys with
  | nil => rfl
  | cons y ys ih =>
    simp only [List.map_cons, render] at *
    rw [ih]; congr 1
    unfold repoint
    cases y.view <;> simp [Out.view_ofView, hnames]

/-- And it loses nothing: with slots dealt injectively, the training label determines the disk
label.
@serves MC.SHD.04 -/
theorem repoint_injective {V D K : Nat} (slotOf : Fin D → Fin K)
    (hinj : ∀ a b, slotOf a = slotOf b → a = b) (x y : DiskLabel V D)
    (h : repoint slotOf x = repoint slotOf y) : x = y := by
  rw [← Out.ofView_view x, ← Out.ofView_view y]
  unfold repoint at h
  cases hx : x.view <;> cases hy : y.view <;> rw [hx, hy] at h <;>
    have h' := congrArg Out.view h <;>
    simp only [Out.view_ofView, Sum.inl.injEq, Sum.inr.injEq, reduceCtorEq] at h'
  · rw [h']
  · rw [hinj _ _ h']

/-- The per-epoch arity (`assemble.py:200-212`). Keep the drawn `k` when the gold fits; else take
the smallest choice that holds it; more gold than any choice is a refusal, never a truncation.
@clause MC.SHD.05
@enforced scmd/data/assemble.py::assemble
@enforced tests/unit/test_data_assemble.py::test_k_is_raised_rather_than_gold_truncated_when_the_draw_is_too_small
@enforced tests/unit/test_data_assemble.py::test_more_gold_than_K_MAX_is_an_error_and_never_a_silent_drop -/
def raiseK (choices : List Nat) (k d : Nat) : Option Nat :=
  if d ≤ k then some k else choices.find? (fun c => decide (d ≤ c))

/-- The rule never truncates the gold premises.
@serves MC.SHD.05
@headline -/
theorem raiseK_covers {choices : List Nat} {k d k' : Nat} (h : raiseK choices k d = some k') :
    d ≤ k' := by
  unfold raiseK at h
  split at h
  · cases h; assumption
  · simpa using List.find?_some h

/-- At the frozen choices the rule refuses only when the gold outnumbers `K_MAX`. -/
theorem raiseK_defined {k d : Nat} (hd : d ≤ Common.kMax) :
    (raiseK Common.kChoices k d).isSome := by
  unfold raiseK
  split
  · rfl
  · rw [List.find?_isSome]
    exact ⟨64, by simp [Common.kChoices], by simpa [Common.kMax] using hd⟩

/-- A batch M2 builds never exceeds `K_MAX` slots: a drawn choice stays a choice, and a raised one is
a choice too. This discharges the architecture's unchecked `K ≤ k_max` (CF-14) for batches built by
M2, and only for those.
@serves MC.SHD.05
@serves CF-14 -/
theorem raiseK_within_kMax {k d k' : Nat} (hk : k ∈ Common.kChoices)
    (h : raiseK Common.kChoices k d = some k') : k' ≤ Common.kMax := by
  have hall := Common.kChoices_within_kMax
  unfold raiseK at h
  split at h
  · cases h; exact (hall k hk).2
  · exact (hall k' (List.mem_of_find?_eq_some h)).2

/-- Slots are dealt by a uniform permutation: the gold premises land in each slot equally often,
never first. The deal is injective, so no two dependencies share a slot.
@clause MC.SHD.06
@enforced tests/unit/test_data_assemble.py::test_gold_slots_are_uniform_over_K_conditional_on_K
@enforced tests/unit/test_data_assemble.py::test_the_first_slots_are_not_where_the_gold_lives -/
def DealtInjectively {D K : Nat} (slotOf : Fin D → Fin K) : Prop :=
  ∀ a b, slotOf a = slotOf b → a = b

/-- Slot names are randomised, and a pure function of `(corpus_seed, example_id)`: the epoch does
not move them.
@clause MC.SHD.07
@enforced scmd/data/names.py::NamePool.names_for -/
def NamesPure (names : Nat → Nat → Nat → List String) : Prop :=
  ∀ seed ex e₁ e₂, names seed ex e₁ = names seed ex e₂

/-- Per-epoch assembly is pure: epoch `e` built alone equals epoch `e` built in sequence.
@clause MC.SHD.08
@enforced tests/unit/test_data_assemble.py::test_epoch_37_built_alone_equals_epoch_37_built_in_sequence -/
def EpochPure {α : Type} (alone inSequence : Nat → List α) : Prop :=
  ∀ e, alone e = inSequence e

/-- The dtypes that cross the M2 → M5 seam. `collate` stores ids as `int32`, and `torch_collate`
promotes every integer array to `int64` before the loss sees it. `F.cross_entropy` has no integer
kernel below 64 bits.
@clause MC.SHD.09
@enforced scmd/data/dataset.py::torch_collate
@enforced tests/unit/test_data_dataset.py::test_torch_collate_hands_torch_the_dtypes_torch_can_compute_with -/
inductive DType
  | int32
  | int64
  | bool
  deriving DecidableEq

/-- `torch_collate`'s promotion: integers widen to 64 bits, and masks stay boolean. -/
def promote : DType → DType
  | .int32 => .int64
  | .int64 => .int64
  | .bool => .bool

theorem promote_never_int32 (d : DType) : promote d ≠ .int32 := by
  cases d <;> decide

/-- Which side of one split a row is on. -/
inductive Side
  | train
  | test
  deriving DecidableEq

/-- A row is trainable when it is on the train side of EVERY split. The trainable set is the
three-way intersection (168,807 rows of corpus_v2), not one split's complement.
@clause MC.SHD.10
@enforced tests/unit/test_data_splits.py::test_the_train_side_is_the_intersection_of_every_split -/
def Trainable {R : Type} (splitsOf : List (R → Side)) (r : R) : Prop :=
  ∀ s ∈ splitsOf, s r = .train

/-- A trainable row is never on the test side of any split.
@serves MC.SHD.10 -/
theorem trainable_excludes_every_test_side {R : Type} {splitsOf : List (R → Side)} {r : R}
    (h : Trainable splitsOf r) : ∀ s ∈ splitsOf, s r ≠ .test := by
  intro s hs hsr
  have := h s hs
  rw [hsr] at this
  cases this

/-- No test-side row leaks into training, and near-duplicates across the file split stay under the
pre-registered bound.
@clause MC.SHD.11
@enforced tests/unit/test_data_splits.py::test_leakage_raises_and_names_the_offender
@gate S8b.thresholds.leakage_count_max
@gate S8b.thresholds.near_dup_frac_max
@gate S43.thresholds.frozen_eval_population_leak_max -/
def NoLeakage {R : Type} (trainRows testRows : List R) : Prop :=
  ∀ r ∈ trainRows, r ∉ testRows

/-- A pointer label fits uint16 however it is indexed (`Common.labels_fit_uint16`). The code checks
`V + K_MAX`, but a disk label is `V + j` with `j < D_MAX = 208`, so the check that exists is not
the one the disk format needs (CF-07).
@clause MC.SHD.12
@enforced scmd/data/shard.py::ShardGeometry.check
@violated CF-07 -/
def LabelsFitUint16 (V : Nat) : Prop :=
  V + Common.dMax ≤ 65535

end Shard

/-! ## Arch — M3 `scmd.model`: construction, the forward contract, the matched arms

M3 owns every `nn.Module`, the objectives, the samplers and the repair loop's tensor surgery. It
must not import M1: repair takes an injected `verify_fn`, and the model never learns that Lean
exists. -/

namespace Arch

open Alphabet

/-- `ScmdConfig`, restricted to the fields a contract reads. -/
structure Config where
  vocabSize : Nat
  lt : Nat
  ly : Nat
  lp : Nat
  kMax : Nat
  causal : Bool

/-- The model's output width is `V + K_MAX`: the joint `[vocab ; pointer]` softmax.
@clause MC.ARC.01
@enforced scmd/common/schemas.py::out_dim
@enforced scmd/model/scmd.py::ScmdConfig.out_dim -/
def Config.outDim (c : Config) : Nat := c.vocabSize + c.kMax

/-- The matched AR arm is the same config with `causal` set; nothing else changes.
@clause MC.ARC.02
@enforced scmd/model/scmd.py::ScmdConfig.matched_ar
@enforced tests/unit/test_model_scmd.py::test_the_ar_arm_differs_from_the_diffusion_arm_in_exactly_one_field
@enforced tests/unit/test_model_scmd.py::test_the_two_arms_have_identical_parameter_counts
@measured reports/S9-M3-model.json::model.ar_arm_params_match -/
def Config.matchedAr (c : Config) : Config := { c with causal := true }

theorem matchedAr_differs_only_in_causal (c : Config) :
    c.matchedAr.causal = true ∧ { c.matchedAr with causal := c.causal } = c := by
  cases c; simp [Config.matchedAr]

/-- The model as the sampler sees it: a score and a support flag for every position and output id,
given the target, the BASE slots and the current canvas. The pointer head is generic in `K`, so no
parameter has a `K`-sized axis (`k_axis_params = 0`), and a checkpoint cannot record its `K`.
@clause MC.ARC.03
@enforced scmd/model/scmd.py::Scmd.k_axis_offenders
@enforced tests/unit/test_model_scmd.py::test_no_parameter_has_a_K_sized_axis
@measured reports/S9-M3-model.json::model.k_axis_params
@see CF-17 -/
structure Forward (V K L : Nat) (Tgt Pr S : Type) where
  score : Tgt → (Fin K → Pr) → Canvas L (Out V K) → Fin L → Out V K → S
  support : Tgt → (Fin K → Pr) → Canvas L (Out V K) → Fin L → Out V K → Bool

/-- Slot equivariance (§5.1). Shuffling BASE permutes the pointer scores with the slots and leaves
the word scores alone. It is structural: each premise is encoded independently, with no
slot-index embedding. The gates bound its floating-point error.
@clause MC.ARC.04
@enforced tests/unit/test_model_encoder.py::test_permutation_invariance_at_fp64_over_200_seeded_permutations
@enforced tests/unit/test_model_encoder.py::test_bf16_cannot_meet_an_fp32_bound_so_the_claim_becomes_argmax_stability
@gate S9.thresholds.perm_rel_err_fp64_max
@gate S9.thresholds.perm_rel_err_fp32_max
@measured reports/S9-M3-model.json::model.perm_rel_err_fp64 -/
def Equivariant {V K L : Nat} {Tgt Pr S : Type} (f : Forward V K L Tgt Pr S) (σ : Perm K) :
    Prop :=
  ∀ t base y i o,
    f.score t (base ∘ σ.invFun) (Canvas.relabel σ y) i (relabel σ o) = f.score t base y i o

/-- The output constraint (`heads.apply_output_constraints`). `<mask>` is never in support, and
neither is a pointer to an absent slot: both logits are `−∞`. The sampler relies on this; it checks
neither itself (CF-24).
@clause MC.ARC.05
@enforced scmd/model/heads.py::apply_output_constraints
@enforced tests/unit/test_model_heads.py::test_mask_is_forbidden_unconditionally_and_not_only_at_sampling_time
@see CF-24
@risk R9 -/
def OutputConstraint {V K L : Nat} {Tgt Pr S : Type} (f : Forward V K L Tgt Pr S) (kAct : Nat) :
    Prop :=
  ∀ t base y i o, f.support t base y i o = true →
    match o.view with
    | .inl w => w.val ≠ Common.maskId
    | .inr k => k.val < kAct

/-- Every knob two matched arms must share is in `MATCHED_FIELDS`, so `matched_pair_diff` sees it.
`dropout_dec` is missing, though `scmd.py` says the list forbids varying it; `p_tac` and
`k_choices` are missing too (CF-13).
@clause MC.ARC.06
@enforced scmd/train/run.py::matched_pair_diff
@enforced scmd/train/run.py::MATCHED_FIELDS
@violated CF-13 -/
def MatchedFieldsCover (matched knobs : List String) : Prop :=
  ∀ k ∈ knobs, k ∈ matched

/-- A batch's arity never exceeds the model's `k_max`. Nothing checks it: `split_ptr_in_ids`
clamps the slot instead (CF-14). `Shard.raiseK_within_kMax` shows every M2-built batch satisfies it.
@clause MC.ARC.07
@enforced scmd/model/heads.py::split_ptr_in_ids
@violated CF-14 -/
def BatchArityFits (k kMax : Nat) : Prop :=
  k ≤ kMax

/-- One default per knob: the objective's `p_tac` default is 0.5 (`noise.P_TAC`) while
`configs/base.toml` sets 0.0 (CF-15).
@clause MC.ARC.08
@enforced scmd/model/noise.py::P_TAC
@violated CF-15 -/
def DefaultsAgree {α : Type} (codeDefault configDefault : α) : Prop :=
  codeDefault = configDefault

/-- M3 imports neither M1 nor M2 nor M4. The first rule is tested; the other two are prose, and
hold today (CF-16).
@clause MC.ARC.09
@enforced tests/unit/test_model_repair.py::test_scmd_model_never_imports_scmd_lean
@prose plan/P4-model/objective.md "Must not import M1"
@prose scmd/model/scmd.py "M3 does not import M2/M4"
@see CF-16 -/
def ModelImportRules (imports : Common.Module → Common.Module → Prop) : Prop :=
  ¬ imports .model .lean ∧ ¬ imports .model .data ∧ ¬ imports .model .tok

/-- The training objective (§6). Mask each proof token with probability `t`, weight the masked
cross-entropy by `1/t`, and never corrupt TARGET or BASE. With `p_tac`, whole tactics mask as
units.
@clause MC.ARC.10
@enforced scmd/model/noise.py::Schedule.weight
@gate S10.thresholds.nelbo_rel_err_max
@gate S10.thresholds.tactic_atomic_frac
@measured reports/S10-M3-model.json::obj.nelbo_rel_err -/
def NelboWeight (t : Nat) (tMax : Nat) : Prop :=
  0 < t ∧ t ≤ tMax

/-- A decoding rule: from a score oracle and the current canvas, the next canvas. -/
abbrev Rule (V K L : Nat) (S : Type) :=
  (Fin L → Out V K → S) → Canvas L (Out V K) → Canvas L (Out V K)

/-- The rule commutes with relabelling: relabelled scores give the relabelled canvas. Argmax with
ties broken by slot index does not (`cex_lowest_index_tiebreak`). -/
def RuleEquivariant {V K L : Nat} {S : Type} (ρ : Rule V K L S) (σ : Perm K) : Prop :=
  ∀ sc y, ρ (fun i o => sc i (relabel σ.symm o)) (Canvas.relabel σ y) = Canvas.relabel σ (ρ sc y)

/-- `n` rounds of a deterministic decode. -/
def decodeN {V K L : Nat} {Tgt Pr S : Type} (f : Forward V K L Tgt Pr S) (ρ : Rule V K L S)
    (t : Tgt) (base : Fin K → Pr) : Nat → Canvas L (Out V K) → Canvas L (Out V K)
  | 0, y => y
  | n + 1, y => decodeN f ρ t base n (ρ (f.score t base y) y)

theorem decodeN_equivariant {V K L : Nat} {Tgt Pr S : Type} (f : Forward V K L Tgt Pr S)
    (ρ : Rule V K L S) (σ : Perm K) (hf : Equivariant f σ) (hρ : RuleEquivariant ρ σ)
    (t : Tgt) (base : Fin K → Pr) :
    ∀ n y, decodeN f ρ t (base ∘ σ.invFun) n (Canvas.relabel σ y) =
      Canvas.relabel σ (decodeN f ρ t base n y) := by
  intro n
  induction n with
  | zero => intro y; rfl
  | succ n ih =>
    intro y
    simp only [decodeN]
    have hsc : f.score t (base ∘ σ.invFun) (Canvas.relabel σ y) =
        fun i o => f.score t base y i (relabel σ.symm o) := by
      funext i o
      have := hf t base y i (relabel σ.symm o)
      rw [relabel_relabel_symm] at this
      exact this
    rw [hsc, hρ, ih]

/-- §9's "BASE shuffled at eval → identical" ablation, as a theorem of two contracts: an
equivariant model and an equivariant decoding rule. Decoding from the all-masked canvas under a
shuffled BASE renders exactly the proof decoded under the original. For SCMD the ablation is
therefore a tautology up to floating point, and the AR arm's number is the one that carries
information (whitepaper §5.1).
@serves MC.ARC.04
@headline -/
theorem shuffle_invariant {V K L : Nat} {Tgt Pr S N : Type} (f : Forward V K L Tgt Pr S)
    (ρ : Rule V K L S) (σ : Perm K) (hf : Equivariant f σ) (hρ : RuleEquivariant ρ σ)
    (t : Tgt) (base : Fin K → Pr) (names : Fin K → N) (n : Nat) :
    render (names ∘ σ.invFun) (decodeN f ρ t (base ∘ σ.invFun) n (fun _ => none)).toList =
      render names (decodeN f ρ t base n (fun _ => none)).toList := by
  have h0 : Canvas.relabel σ (fun _ : Fin L => (none : Option (Out V K))) = fun _ => none := rfl
  have h := decodeN_equivariant f ρ σ hf hρ t base n (fun _ => none)
  rw [h0] at h
  rw [h, Canvas.toList_relabel, render_shuffle]

/-- Swap the two slots of a two-slot BASE. -/
def swap2 : Perm 2 where
  toFun := fun i => ⟨1 - i.val, by omega⟩
  invFun := fun i => ⟨1 - i.val, by omega⟩
  left_inv := by intro i; ext; simp; omega
  right_inv := by intro i; ext; simp; omega

/-- Exact invariance needs a tie-break that commutes with the shuffle. A model whose scores are
all tied is perfectly equivariant. A rule that breaks ties by the lowest slot index still renders a
different premise once BASE is swapped. Floating-point near-ties (the `[S9]` bf16 argmax gate) are
the same failure in practice.
@serves MC.ARC.04
@headline -/
theorem cex_lowest_index_tiebreak :
    let f : Forward 0 2 1 Unit String Nat := ⟨fun _ _ _ _ _ => 0, fun _ _ _ _ _ => true⟩
    let ρ : Rule 0 2 1 Nat := fun _ _ => fun _ => some (Out.ptr ⟨0, by decide⟩)
    Equivariant f swap2 ∧
      render ((fun k : Fin 2 => if k.val = 0 then "p" else "q") ∘ swap2.invFun)
          (decodeN f ρ () ((fun k : Fin 2 => if k.val = 0 then "p" else "q") ∘ swap2.invFun) 1
            (fun _ => none)).toList ≠
        render (fun k : Fin 2 => if k.val = 0 then "p" else "q")
          (decodeN f ρ () (fun k : Fin 2 => if k.val = 0 then "p" else "q") 1
            (fun _ => none)).toList := by
  refine ⟨fun _ _ _ _ _ => rfl, ?_⟩
  decide

end Arch

/-! ## Sampler — `scmd/model/sample.py` and `scmd/model/repair.py`

The samplers live in M3's code; the maintainer names them a module of their own. A sampler turns
scores into a proof one unmasking step at a time. `ConfidenceSampler` reveals the most confident
positions; `ArSampler` reveals the leftmost; `RepairLoop` re-masks a span and asks again. -/

namespace Sampler

open Alphabet

/-- One denoising step. Carry-over: a revealed position is never revised. Progress: at least one
masked position is revealed.
@clause MC.SMP.01
@enforced scmd/model/heads.py::carry_over_unmask
@enforced tests/unit/test_model_sample.py::test_carry_over_never_revises_a_position_the_trajectory_already_resolved
@enforced tests/unit/test_model_sample.py::test_a_partially_resolved_start_keeps_every_surviving_token_bitwise -/
structure Step {L : Nat} {α : Type} (s s' : Canvas L α) : Prop where
  carry : ∀ i, (s i).isSome → s' i = s i
  progress : ∃ i, (s i).isNone ∧ (s' i).isSome

/-- How many positions are still masked. -/
def maskedCount {L : Nat} {α : Type} (s : Canvas L α) : Nat :=
  (List.finRange L).countP (fun i => (s i).isNone)

theorem countP_lt_of_mono {β : Type} {p q : β → Bool} :
    ∀ {l : List β}, (∀ x ∈ l, p x = true → q x = true) →
      (∃ x ∈ l, q x = true ∧ p x = false) → l.countP p < l.countP q
  | [], _, ⟨x, hx, _⟩ => by simp at hx
  | a :: l, hmono, ⟨x, hx, hqx, hpx⟩ => by
    simp only [List.countP_cons]
    have ih_le : l.countP p ≤ l.countP q :=
      List.countP_mono_left (fun y hy => hmono y (List.mem_cons_of_mem a hy))
    rcases List.mem_cons.mp hx with rfl | hx'
    · simp [hqx, hpx]; omega
    · have ih := countP_lt_of_mono (fun y hy => hmono y (List.mem_cons_of_mem a hy))
        ⟨x, hx', hqx, hpx⟩
      have ha := hmono a (List.mem_cons_self)
      cases hpa : p a <;> cases hqa : q a
      all_goals simp_all
      all_goals omega

theorem Step.masked_lt {L : Nat} {α : Type} {s s' : Canvas L α} (h : Step s s') :
    maskedCount s' < maskedCount s := by
  unfold maskedCount
  apply countP_lt_of_mono
  · intro i _ hi
    cases hs : s i with
    | none => rfl
    | some a =>
      have := h.carry i (by simp [hs])
      simp [this, hs] at hi
  · obtain ⟨i, hn, hs⟩ := h.progress
    exact ⟨i, List.mem_finRange i, hn, by simpa using hs⟩

theorem maskedCount_le {L : Nat} {α : Type} (s : Canvas L α) : maskedCount s ≤ L := by
  unfold maskedCount
  calc (List.finRange L).countP _ ≤ (List.finRange L).length := List.countP_le_length
    _ = L := List.length_finRange

/-- Termination. Whatever the scores and the order, a chain of denoising steps over `L` positions is
at most `L` steps long.
@serves MC.SMP.01
@headline -/
theorem steps_le_length {L : Nat} {α : Type} (n : Nat) (c : Nat → Canvas L α)
    (h : ∀ j, j < n → Step (c j) (c (j + 1))) : n ≤ L := by
  have key : ∀ j, j ≤ n → maskedCount (c j) + j ≤ maskedCount (c 0) := by
    intro j
    induction j with
    | zero => intro; omega
    | succ j ih =>
      intro hj
      have := (h j (by omega)).masked_lt
      have := ih (by omega)
      omega
  have := key n (Nat.le_refl n)
  have := maskedCount_le (c 0)
  omega

/-- The block quota (`ConfidenceSampler._quota`). Step `s` finalises `remaining − target s`
positions, at least one while anything remains, where `target` is the rounded linear schedule.
@clause MC.SMP.02
@enforced scmd/model/sample.py::ConfidenceSampler._quota
@enforced tests/unit/test_model_sample_selection.py::test_the_quota_schedule_terminates_in_exactly_steps_and_never_overdraws
@enforced tests/unit/test_model_sample_selection.py::test_the_quota_never_exceeds_remaining -/
def blockQuota (target : Nat → Nat) (s rem : Nat) : Nat :=
  if rem = 0 then 0 else max 1 (rem - target s)

theorem blockQuota_le (target : Nat → Nat) (s rem : Nat) : blockQuota target s rem ≤ rem := by
  unfold blockQuota; split <;> omega

theorem blockQuota_pos (target : Nat → Nat) (s rem : Nat) (h : 0 < rem) :
    0 < blockQuota target s rem := by
  unfold blockQuota; split <;> omega

/-- Masked positions left after the first `s` steps. -/
def remaining (target : Nat → Nat) (n0 : Nat) : Nat → Nat
  | 0 => n0
  | s + 1 => remaining target n0 s - blockQuota target (s + 1) (remaining target n0 s)

/-- The schedule never overdraws, and whatever the rounding does in between, a target that reaches
zero at the last step `S` leaves nothing masked: the loop is exactly `S` steps long.
@serves MC.SMP.02
@headline -/
theorem block_quota_completes (target : Nat → Nat) (n0 S : Nat) (hS : 0 < S)
    (h0 : target S = 0) : remaining target n0 S = 0 := by
  obtain ⟨S', rfl⟩ : ∃ S', S = S' + 1 := ⟨S - 1, by omega⟩
  simp only [remaining, blockQuota, h0]
  split <;> omega

/-- The sampler never returns `<mask>`: a position still masked after the last step is filled with
its argmax.
@clause MC.SMP.03
@enforced scmd/model/sample.py::ConfidenceSampler.sample -/
def Complete {L : Nat} {α : Type} (y : Canvas L α) : Prop :=
  ∀ i, (y i).isSome

/-- R10. `<pad>` is excluded from confidence ranking, so an over-confident `<pad>` tail cannot end
a proof early.
@clause MC.SMP.04
@enforced tests/unit/test_model_sample.py::test_pad_is_excluded_from_ranking_so_an_over_confident_tail_cannot_truncate_the_proof
@risk R10 -/
def PadNotRanked {V K : Nat} (rankable : Out V K → Bool) : Prop :=
  ∀ w : Fin V, w.val = Common.padId → rankable (Out.word w) = false

/-- Re-mask a span: the repair loop's surgery (`repair.remask`). -/
def remask {L : Nat} {α : Type} (span : Fin L → Bool) (s : Canvas L α) : Canvas L α :=
  fun i => if span i then none else s i

/-- Repair (§6, claim C3). Re-mask exactly the tactic span enclosing Lean's error position and
re-denoise. Every position outside the span keeps its token bitwise, and there are at most four
rounds.
@clause MC.SMP.05
@enforced scmd/model/repair.py::RepairLoop.run
@enforced tests/unit/test_model_repair.py::test_an_example_that_needed_no_repair_is_left_untouched_by_another_example_s_round
@enforced tests/unit/test_model_repair.py::test_the_loop_terminates_within_the_pre_registered_round_budget
@gate S10.thresholds.repair_locality_exact
@gate S10.thresholds.repair_rounds_max -/
def RepairLocal {L : Nat} {α : Type} (span : Fin L → Bool) (before after : Canvas L α) : Prop :=
  ∀ i, span i = false → (before i).isSome → after i = before i

/-- C3's locality follows from carry-over alone. After re-masking a span, any chain of denoising
steps leaves every position outside the span as it was. No corrector model and no extra rule is
needed.
@serves MC.SMP.05
@headline -/
theorem repair_is_local {L : Nat} {α : Type} (span : Fin L → Bool) (s : Canvas L α) (n : Nat)
    (c : Nat → Canvas L α) (h0 : c 0 = remask span s) (h : ∀ j, j < n → Step (c j) (c (j + 1))) :
    RepairLocal span s (c n) := by
  intro i hi hs
  have : ∀ j, j ≤ n → c j i = s i := by
    intro j
    induction j with
    | zero => intro; simp [h0, remask, hi]
    | succ j ih =>
      intro hj
      have e := ih (by omega)
      have := (h j (by omega)).carry i (by rw [e]; exact hs)
      rw [this, e]
  exact this n (Nat.le_refl n)

/-- A tempered draw is seeded, so it can be reproduced. The harness refuses an unseeded multi-draw.
The repair loop's rounds sample at `T = 0.7` with no generator (CF-22).
@clause MC.SMP.06
@enforced tests/unit/test_eval_harness.py::test_a_tempered_multi_draw_with_no_generator_is_refused_rather_than_unreproducible
@gap GAP-M7-005
@violated CF-22 -/
def Seeded (hot : Bool) (generator : Option Nat) : Prop :=
  hot = true → generator.isSome

/-- AR decoding, as one unmasking ORDER: reveal the leftmost masked position. -/
def arStep {L : Nat} {α : Type} (tok : Fin L → α) (s : Canvas L α) : Canvas L α :=
  match (List.finRange L).find? (fun i => (s i).isNone) with
  | none => s
  | some j => fun i => if i = j then some (tok i) else s i

/-- The matched AR arm decodes left to right, one position a step (`ArSampler`). That is one
unmasking order among many, so every theorem about `Step` covers the AR arm too.
@clause MC.SMP.07
@enforced scmd/model/sample.py::ArSampler.sample -/
def IsLeftToRight {L : Nat} {α : Type} (tok : Fin L → α) (s s' : Canvas L α) : Prop :=
  s' = arStep tok s

/-- AR's leftmost-first reveal is a `Step` while anything is masked.
@serves MC.SMP.07 -/
theorem arStep_is_step {L : Nat} {α : Type} (tok : Fin L → α) (s : Canvas L α)
    (h : ∃ i, (s i).isNone) : Step s (arStep tok s) := by
  unfold arStep
  split
  · rename_i hnone
    obtain ⟨i, hi⟩ := h
    have := List.find?_eq_none.mp hnone i (List.mem_finRange i)
    simp_all
  · rename_i j hj
    have hjm : (s j).isNone = true := List.find?_some (p := fun i => (s i).isNone) hj
    refine ⟨fun i hi => ?_, ⟨j, hjm, by simp⟩⟩
    by_cases hij : i = j
    · subst hij; simp_all
    · simp [hij]

/-- `scmd.db.frames.frames_of`'s rule: frame `s` shows position `i` exactly when
`0 < resolved_at[i] ≤ s`.
@clause MC.SMP.08
@enforced scmd/db/frames.py::frames_of
@violated CF-23 -/
def framesOf {L : Nat} {α : Type} (y : Fin L → α) (r : Fin L → Nat) (s : Nat) : Canvas L α :=
  fun i => if 0 < r i ∧ r i ≤ s then some (y i) else none

/-- Carry-over propagates along a chain: a revealed token survives to the end. -/
theorem carry_chain {L : Nat} {α : Type} (n : Nat) (c : Nat → Canvas L α)
    (h : ∀ j, j < n → Step (c j) (c (j + 1))) (i : Fin L) :
    ∀ s, s ≤ n → (c s i).isSome → c n i = c s i := by
  intro s hs hsome
  have : ∀ m, s + m ≤ n → c (s + m) i = c s i := by
    intro m
    induction m with
    | zero => intro; rfl
    | succ m ih =>
      intro hm
      have e := ih (by omega)
      have := (h (s + m) (by omega)).carry i (by rw [e]; exact hsome)
      rw [show s + (m + 1) = s + m + 1 by omega, this, e]
  have := this (n - s) (by omega)
  rwa [show s + (n - s) = n by omega] at this

/-- A trajectory is reconstructible from its final proof and each position's reveal step, because a
denoising chain only ever reveals.
@serves MC.SMP.08 -/
theorem reconstruct {L : Nat} {α : Type} (n : Nat) (c : Nat → Canvas L α)
    (h : ∀ j, j < n → Step (c j) (c (j + 1))) (y : Fin L → α) (hfull : ∀ i, c n i = some (y i))
    (r : Fin L → Nat) (hr : ∀ i s, s ≤ n → ((c s i).isSome ↔ r i ≤ s)) :
    ∀ s, s ≤ n → ∀ i, c s i = if r i ≤ s then some (y i) else none := by
  intro s hs i
  by_cases hle : r i ≤ s
  · rw [if_pos hle, ← hfull i]
    exact (carry_chain n c h i s hs ((hr i s hs).mpr hle)).symm
  · rw [if_neg hle]
    have hnone : (c s i).isSome = false := by
      cases hcs : (c s i).isSome
      · rfl
      · exact absurd ((hr i s hs).mp hcs) hle
    cases hc : c s i
    · rfl
    · rw [hc] at hnone; simp at hnone

/-- `frames_of` gets a frame right exactly for the positions not revealed at step 0. It hides every
position whose `resolved_at` is 0. That is each repair survivor under `ConfidenceSampler`'s
convention, and position 0 under `ArSampler`'s zero-based one (CF-23).
@serves MC.SMP.08
@serves CF-23
@headline -/
theorem framesOf_correct_iff {L : Nat} {α : Type} (y : Fin L → α) (r : Fin L → Nat) (s : Nat)
    (i : Fin L) :
    framesOf y r s i = (if r i ≤ s then some (y i) else none) ↔ r i ≠ 0 := by
  unfold framesOf
  by_cases h0 : r i = 0
  · simp [h0]
  · have hpos : 0 < r i := Nat.pos_of_ne_zero h0
    simp [hpos, h0]

/-- Guidance needs a caller-built unconditional batch; with `guidance_scale ≠ 1` and none, the
sampler refuses. No driver builds one, so the guided path has never run (CF-25).
@clause MC.SMP.09
@enforced scmd/model/sample.py::ConfidenceSampler.sample
@see CF-25 -/
def GuidanceHasBatch (guided : Bool) (uncondBatch : Option Unit) : Prop :=
  guided = true → uncondBatch.isSome

end Sampler

/-! ## Train — M5 `scmd.train`: the run lifecycle, provenance, checkpoints and resume

M5 is `tomllib` plus frozen dataclasses. It fixes the order a step runs in, records where a run
came from, and resumes from a checkpoint. -/

namespace Train

/-- The phases of one run (`build_runner`, `Runner.fit`, `daemon.finalize`). -/
inductive Phase
  | specChecked | deviceResolved | vocabChecked | leased | provenanced | storeOpen
  | fitting | finalized | failed
  deriving DecidableEq

/-- The run lifecycle. The spec is checked, the device resolved, and the shard's vocabulary
contract checked BEFORE the GPU lease. Then provenance is built, the store row opened, and the run
fits. Any phase before `finalized` may fail, and systemd's `ExecStopPost` finalizes the row.
@clause MC.TRN.01
@order scmd/train/run.py::build_runner : resolve_device < check_shard_vocab_contract < acquire < build_provenance < open_run
@enforced scmd/train/daemon.py::finalize
@enforced tests/unit/test_train_daemon.py::test_finalize_writes_the_terminal_status_and_the_first_verdict_wins -/
inductive Next : Phase → Phase → Prop
  | device : Next .specChecked .deviceResolved
  | vocab : Next .deviceResolved .vocabChecked
  | lease : Next .vocabChecked .leased
  | prov : Next .leased .provenanced
  | store : Next .provenanced .storeOpen
  | fit : Next .storeOpen .fitting
  | step : Next .fitting .fitting
  | finish : Next .fitting .finalized
  | fail (p : Phase) : p ≠ .finalized → Next p .failed

/-- The phases a run has been through, newest first. -/
inductive Reach : Phase → List Phase → Prop
  | start : Reach .specChecked [.specChecked]
  | next {p q : Phase} {tr : List Phase} : Reach p tr → Next p q → Reach q (q :: tr)

/-- No run holds the GPU without having passed the vocabulary check. That is GAP-RUNS-016's repair,
as a property of every trace; the `@order` tag checks the code keeps the order.
@serves MC.TRN.01
@headline -/
theorem vocab_checked_before_lease {p : Phase} {tr : List Phase} (h : Reach p tr)
    (hl : Phase.leased ∈ tr) : Phase.vocabChecked ∈ tr := by
  induction h with
  | start => simp at hl
  | next hr hn ih =>
    rcases List.mem_cons.mp hl with heq | hl'
    · rw [← heq] at hn
      cases hn
      exact List.mem_cons_of_mem _ (by cases hr; simp_all)
    · exact List.mem_cons_of_mem _ (ih hl')

/-- What a run records about where it came from (`RunProvenance`). -/
structure Provenance where
  runId : String
  corpusId : Common.Digest
  configHash : Common.Digest
  tokenizerId : Common.Digest
  shardManifestSha : Common.Digest
  gitSha : String
  gitDirty : Bool
  isGate : Bool

/-- Provenance is complete and immutable: a missing field is refused, and so is reopening a run
with different provenance. A gate run from a dirty tree, or from one that names no commit, is
refused.
@clause MC.TRN.02
@enforced scmd/train/metrics.py::REQUIRED_PROVENANCE
@enforced scmd/train/metrics.py::MetricStore.open_run
@enforced tests/unit/test_train_metrics.py::test_incomplete_provenance_is_refused_field_by_field
@enforced tests/unit/test_train_metrics.py::test_a_dirty_tree_is_refused_for_a_gate_run_and_recorded_for_a_scratch_one
@enforced tests/unit/test_train_metrics.py::test_reopening_a_run_with_a_different_corpus_is_a_hard_error_with_a_diff -/
def GateRunClean (p : Provenance) : Prop :=
  p.isGate = true → p.gitDirty = false ∧ p.gitSha ≠ ""

/-- A checkpoint's three digests. -/
structure Checkpoint where
  ptSha : Common.Digest
  doneSha : Option Common.Digest
  metaPtSha : Common.Digest

/-- A checkpoint is valid when its `.done` marker exists and equals both the `.pt`'s sha256 and the
digest its meta recorded. The marker is written last, after an fsync.
@clause MC.TRN.03
@enforced scmd/train/ckpt.py::validate
@enforced tests/unit/test_train_ckpt.py::test_a_pt_without_its_done_marker_is_refused
@enforced tests/unit/test_train_ckpt.py::test_a_truncated_pt_is_caught_by_the_marker
@enforced tests/unit/test_train_ckpt.py::test_latest_valid_walks_back_past_the_interrupted_write -/
def Checkpoint.Valid (ck : Checkpoint) : Prop :=
  ck.doneSha = some ck.ptSha ∧ ck.metaPtSha = ck.ptSha

/-- `n` steps of a deterministic trainer. -/
def iter {σ : Type} (f : σ → σ) : Nat → σ → σ
  | 0, s => s
  | n + 1, s => iter f n (f s)

theorem iter_add {σ : Type} (f : σ → σ) (n m : Nat) (s : σ) :
    iter f m (iter f n s) = iter f (n + m) s := by
  induction n generalizing s with
  | zero => simp [iter]
  | succ n ih =>
    simp only [iter]; rw [ih]
    rw [show n + 1 + m = (n + m) + 1 by omega]; rfl

/-- Bitwise resume. Save after `n` steps, load in a new process, and `m` more steps equal `n + m`
uninterrupted steps.
- The gated probe draws its masks from the global RNG.
- The real objective draws from a private generator the snapshot does not hold, so a real resume
  probably replays the masking stream (CF-18).
- The producer does not compare the numpy RNG either (CF-21).
@clause MC.TRN.04
@enforced tests/unit/test_train_loop.py::test_resume_is_bitwise_across_a_new_process
@gate S11.thresholds.resume_bitwise
@measured reports/S11-M5-training.json::train.resume_bitwise
@violated CF-18
@see CF-21 -/
def ResumeBitwise {σ κ : Type} (step : σ → σ) (save : σ → κ) (load : κ → σ) : Prop :=
  ∀ s₀ n m, iter step m (load (save (iter step n s₀))) = iter step (n + m) s₀

/-- A snapshot that captures the whole state gives bitwise resume.
@serves MC.TRN.04
@headline -/
theorem resume_exact_of_complete {σ κ : Type} (step : σ → σ) (save : σ → κ) (load : κ → σ)
    (complete : ∀ s, load (save s) = s) : ResumeBitwise step save load := by
  intro s₀ n m
  rw [complete, iter_add]

/-- A snapshot that drops state the step reads loses bitwise resume. The state here is
`(weights, generator)`, the step reads the generator, and the snapshot drops it. That is CF-18's
mechanism: the objective's private generator is outside `RngSnapshot`.
@serves MC.TRN.04
@serves CF-18
@headline -/
theorem resume_breaks_when_snapshot_drops_read_state :
    ∃ (step : Nat × Nat → Nat × Nat) (save : Nat × Nat → Nat) (load : Nat → Nat × Nat),
      ¬ ResumeBitwise step save load := by
  refine ⟨fun p => (p.1 + p.2, p.2 + 1), fun p => p.1, fun w => (w, 0), fun h => ?_⟩
  have := h (0, 5) 1 1
  revert this
  decide

/-- One optimizer step, in P5's pinned order:
- the learning rate comes from a step-indexed closed form;
- gradients accumulate over micro-batches;
- the norm is taken before clipping, on unscaled gradients;
- then clipping, then the optimizer step, then exactly one EMA update.

The epoch is set before any index is taken.
@clause MC.TRN.05
@order scmd/train/loop.py::Trainer.run_step : lr < zero_grad < _backward < grad_global_norm < clip_grads_ < opt.step < ema.update
@enforced tests/unit/test_train_loop.py::test_indices_before_set_epoch_are_refused
@gate S11.thresholds.ema_rel_err_max
@gate S11.thresholds.accum_rel_l2_max_fp32
@gate S12.thresholds.grad_norm_is_preclip -/
structure StepCounters where
  step : Nat
  emaUpdates : Nat

/-- One step advances the step counter and the EMA exactly once each. -/
def runStep (c : StepCounters) : StepCounters :=
  ⟨c.step + 1, c.emaUpdates + 1⟩

/-- EMA updates equal optimizer steps: `run_step` asserts `ema.n_updates == step`.
@serves MC.TRN.05 -/
theorem ema_updates_eq_steps (n : Nat) :
    (iter runStep n ⟨0, 0⟩).emaUpdates = (iter runStep n ⟨0, 0⟩).step := by
  suffices ∀ c : StepCounters, c.emaUpdates = c.step →
      (iter runStep n c).emaUpdates = (iter runStep n c).step from this _ rfl
  induction n with
  | zero => intro c h; exact h
  | succ n ih => intro c h; exact ih _ (by simp [runStep, h])

/-- A run with no gold pointer for fifty consecutive real-shard steps is refused: GAP-RUNS-016's
backstop, in case the contract check is ever bypassed.
@clause MC.TRN.06
@enforced scmd/train/run.py::Runner._ptr_guard
@enforced tests/unit/test_train_run.py::test_fifty_zero_pointer_steps_on_a_real_shard_refuse_the_run -/
def PointerGuard (refuses : Nat → Bool) : Prop :=
  ∀ streak, 50 ≤ streak → refuses streak = true

/-- The in-loop evaluation runs on its schedule. `at_step_zero` asks for a score before training,
and it never fires, because `_maybe_eval` runs only after a completed step (CF-19).
@clause MC.TRN.07
@enforced scmd/train/run.py::Runner._maybe_eval
@violated CF-19 -/
def EvalScheduleHonoured (due evaluated : Nat → Bool) : Prop :=
  ∀ s, due s = true → evaluated s = true

/-- M5 imports neither M1 nor M7. The first rule is tested. The second is stated in `evalspec.py`
and contradicted there, and `run.py` imports `scmd.eval.inloop` lazily (CF-20).
@clause MC.TRN.08
@enforced tests/unit/test_train_run.py::test_scmd_train_never_imports_scmd_lean
@prose scmd/train/evalspec.py "and never the other way"
@violated CF-20 -/
def TrainImportRules (imports : Common.Module → Common.Module → Prop) : Prop :=
  ¬ imports .train .lean ∧ ¬ imports .train .eval

/-- What eval reads from a checkpoint: the architecture is taken from the weights themselves, the
arm from the resolved config, and sampling runs inside the EMA weights.
@clause MC.TRN.09
@enforced scmd/eval/smoke.py::load_eval_model -/
def EvalReadsEma (samplesWithEma : Bool) : Prop :=
  samplesWithEma = true

end Train

/-! ## Eval — M7 `scmd.eval`, and the verifier boundary into M1

M7 owns `pass_at_k`, the harness, the ablations and the gate machinery. It hands every candidate to
M1's verifier; it never spawns Lean itself. -/

namespace Eval

/-- An evaluation protocol (`EvalProtocol`). -/
structure Protocol where
  name : String
  n : Nat
  ks : List Nat
  repairRounds : Nat
  pool : Nat
  hot : Bool

/-- `EvalProtocol.__post_init__`'s refusals, taken at configuration time rather than after a
campaign: a name, at least one sample, at least one `k` with every `k < n`, a pool, and a tempered
sampler whenever more than one sample is drawn.
@clause MC.EVL.01
@enforced scmd/eval/harness.py::EvalProtocol.__post_init__
@enforced tests/unit/test_eval_harness.py::test_a_greedy_protocol_above_one_sample_is_refused
@enforced tests/unit/test_eval_harness.py::test_a_protocol_with_no_k_is_refused
@enforced tests/unit/test_eval_harness.py::test_the_two_shipped_protocols_are_the_ones_the_plan_pins -/
def Protocol.Valid (p : Protocol) : Prop :=
  p.name ≠ "" ∧ 1 ≤ p.n ∧ p.ks ≠ [] ∧ (∀ k ∈ p.ks, k < p.n) ∧ 1 ≤ p.pool ∧
    (1 < p.n → p.hot = true)

/-- The FULL protocol: `n = 64`, `k ∈ {1, 8, 32}`, four repair rounds, a pool of 16, at `T = 0.7`. -/
def full : Protocol := ⟨"full", Common.passkN, Common.passkKs, 4, 16, true⟩

/-- The PROBE protocol: `n = 4`, `k = 1`, no repair. -/
def probe : Protocol := ⟨"probe", 4, [1], 0, 4, true⟩

theorem shipped_protocols_valid : full.Valid ∧ probe.Valid := by
  simp [Protocol.Valid, full, probe, Common.passkN, Common.passkKs]

/-- Binomial coefficients by Pascal's rule. Core Lean has no `Nat.choose`. -/
def choose : Nat → Nat → Nat
  | _, 0 => 1
  | 0, _ + 1 => 0
  | n + 1, k + 1 => choose n k + choose n (k + 1)

theorem choose_zero_of_lt : ∀ {n k : Nat}, n < k → choose n k = 0
  | _, 0, h => absurd h (Nat.not_lt_zero _)
  | 0, _ + 1, _ => rfl
  | n + 1, k + 1, h => by
    simp only [choose]
    rw [choose_zero_of_lt (by omega), choose_zero_of_lt (by omega)]

theorem choose_pos : ∀ {n k : Nat}, k ≤ n → 0 < choose n k
  | _, 0, _ => by simp [choose]
  | 0, _ + 1, h => absurd h (by omega)
  | n + 1, k + 1, h => by
    simp only [choose]
    have := choose_pos (n := n) (k := k) (by omega)
    omega

theorem choose_mono_succ (n k : Nat) : choose n k ≤ choose (n + 1) k := by
  cases k with
  | zero => simp [choose]
  | succ k => simp only [choose]; omega

theorem choose_mono {m : Nat} (k : Nat) : ∀ {n : Nat}, m ≤ n → choose m k ≤ choose n k
  | _, .refl => Nat.le_refl _
  | _, .step h => Nat.le_trans (choose_mono k h) (choose_mono_succ _ k)

/-- Codex's unbiased estimator, `1 − C(n−c, k) / C(n, k)`, with `n > k` required at call time. That
is SCMD's rule, not Codex's: at `n = k` the estimate is 0 or 1 per problem and says nothing about
the sampling distribution.
@clause MC.EVL.02
@enforced scmd/eval/passk.py::pass_at_k
@enforced tests/unit/test_eval_passk.py::test_pass_at_k_raises_when_n_is_not_greater_than_k
@gate S14.thresholds.n_gt_k_enforced
@gate S14.thresholds.bruteforce_agree
@measured reports/S14-M7-eval.json::passk.bruteforce_agree -/
def passAtK (n c k : Nat) : Rat :=
  1 - (choose (n - c) k : Rat) / (choose n k : Rat)

/-- Every draw failed: the estimate is 0.
@serves MC.EVL.02 -/
theorem passAtK_none (n k : Nat) (hk : k ≤ n) : passAtK n 0 k = 0 := by
  have hpos : (0 : Rat) < (choose n k : Rat) := Rat.natCast_pos.mpr (choose_pos hk)
  unfold passAtK
  rw [Nat.sub_zero, Rat.div_def, Rat.mul_inv_cancel _ (Rat.ne_of_gt hpos), Rat.sub_self]

/-- Fewer than `k` draws failed: the estimate is 1.
@serves MC.EVL.02 -/
theorem passAtK_sure (n c k : Nat) (h : n - c < k) : passAtK n c k = 1 := by
  unfold passAtK
  rw [choose_zero_of_lt h, Rat.div_def]
  simp [Rat.zero_mul, Rat.sub_eq_add_neg, Rat.add_zero]

/-- More successes never raise the failure weight `C(n−c, k)`, so the estimate is monotone in the
number verified.
@serves MC.EVL.02 -/
theorem fail_weight_antitone (n c c' k : Nat) (h : c ≤ c') :
    choose (n - c') k ≤ choose (n - c) k :=
  choose_mono k (by omega)

/-- A valid protocol never divides by zero: every `k` it reports has `C(n, k) > 0`.
@serves MC.EVL.01
@serves MC.EVL.02 -/
theorem valid_protocol_denominator_pos (p : Protocol) (hp : p.Valid) :
    ∀ k ∈ p.ks, 0 < choose p.n k := by
  intro k hk
  exact choose_pos (Nat.le_of_lt (hp.2.2.2.1 k hk))

/-- A pass@k estimate, carrying its own proof that `n > k`. -/
structure PassAtKEstimate where
  n : Nat
  c : Nat
  k : Nat
  n_gt_k : k < n
  c_le_n : c ≤ n

/-- The degenerate `n = k` estimate, which is a different type. -/
structure NaiveEstimate where
  n : Nat
  c : Nat

/-- A pass@k row carries a `PassAtKEstimate`, never a `NaiveEstimate`. The store refuses a naive
estimate in a pass@k row, and here the types do.
@clause MC.EVL.03
@enforced scmd/eval/passk.py::pass_at_k_naive
@enforced tests/unit/test_train_metrics.py::test_the_naive_estimator_may_not_enter_a_passk_row
@gate S15.thresholds.naive_estimator_in_passk_rows -/
structure PassAtKRow where
  metric : String
  estimate : PassAtKEstimate

/-- The protocol's temperature reaches the sampler, whether the sampler keeps it on a `.cfg` or on
itself. A sampler it cannot reach is refused rather than drawn from greedily.
@clause MC.EVL.04
@enforced scmd/eval/harness.py::_set_temperature
@enforced tests/unit/test_eval_harness.py::test_a_sampler_whose_temperature_cannot_be_set_is_refused_rather_than_drawn_from
@enforced tests/unit/test_eval_harness.py::test_the_protocols_temperature_reaches_a_sampler_that_keeps_it_on_itself -/
def TemperatureReaches (settable : Bool) (drawn : Bool) : Prop :=
  drawn = true → settable = true

/-- The stages one evaluation passes through. -/
inductive Stage
  | draw | render | verify | repair | record
  deriving DecidableEq

/-- The harness pipeline, per draw.
1. Set the protocol's temperature and sample.
2. Render each candidate with the REAL names in BASE, not the randomised names the model read.
3. Verify it in the target's own header environment.
4. Optionally repair, then record.
@clause MC.EVL.05
@order scmd/eval/harness.py::EvalHarness.run : _draw < _score < _repair
@order scmd/eval/harness.py::EvalHarness._draw : _set_temperature < sample
@order scmd/eval/harness.py::EvalHarness._score : render_candidate < verify
@enforced tests/unit/test_eval_harness.py::test_the_pointer_renders_the_real_name_not_the_one_the_model_read -/
def pipeline : List Stage :=
  [.draw, .render, .verify, .repair, .record]

/-- Every pass@k the harness computes reaches the metric store as an `eval_metric` row. It does not:
the only production writer logs held-out loss, and pass@k goes to a JSON payload (CF-26).
@clause MC.EVL.06
@enforced scmd/train/metrics.py::MetricStore.log_eval
@violated CF-26 -/
def PassAtKStored (stored computed : List PassAtKEstimate) : Prop :=
  ∀ e ∈ computed, e ∈ stored

/-- M7 imports M1 only lazily and never imports M9. M7 imports M9 at two sites (CF-29, filed as
WR-112).
@clause MC.EVL.07
@enforced tests/unit/test_eval_harness.py::test_importing_the_harness_pulls_in_neither_lean_nor_a_tensor_library
@gap WR-112
@violated CF-29 -/
def EvalImportRules (imports : Common.Module → Common.Module → Prop) : Prop :=
  ¬ imports .eval .rl

/-- What `#print axioms` told the verifier. -/
inductive AxiomReply
  | listed (axioms : List String)
  | noAxioms
  | unusable

/-- The verifier's axiom check (`verify._axioms_ok`): every listed axiom must be allowed. An
unusable reply — a REPL error, no environment, empty text — reads as allowed, so the check fails
open (CF-27).
@clause MC.VER.01
@enforced scmd/lean/verify.py::_axioms_ok
@violated CF-27 -/
def axiomsOk (allowed : List String) : AxiomReply → Bool
  | .listed axs => axs.all (· ∈ allowed)
  | .noAxioms => true
  | .unusable => true

/-- M1's verdict on one candidate. -/
structure Verdict where
  admissible : Bool
  correct : Bool
  axiomReply : AxiomReply

/-- The only success pass@k may count: `verified = admissible ∧ correct ∧ axioms_ok`.
- `correct` means clean with no `sorry`.
- `admissible` means every reference is in BASE or `A`.
- `axioms_ok` catches `native_decide`, which elaborates cleanly and proves nothing to the kernel.
@clause MC.VER.02
@enforced scmd/lean/verify.py::Verdict.verified
@gate S15.thresholds.gold_oracle_pass1
@measured reports/S15-M7-eval.json::eval.gold_oracle_pass1
@see CF-28 -/
def Verdict.verified (allowed : List String) (v : Verdict) : Bool :=
  v.admissible && v.correct && axiomsOk allowed v.axiomReply

/-- What `verified` actually says, disjunct by disjunct, the fail-open one included.
@serves MC.VER.01
@serves MC.VER.02 -/
theorem verified_iff (allowed : List String) (v : Verdict) :
    v.verified allowed = true ↔ v.admissible = true ∧ v.correct = true ∧
      (v.axiomReply = .unusable ∨ v.axiomReply = .noAxioms ∨
        ∃ axs, v.axiomReply = .listed axs ∧ ∀ a ∈ axs, a ∈ allowed) := by
  cases v with
  | mk adm cor rep =>
    cases rep with
    | listed axs => simp [Verdict.verified, axiomsOk, List.all_eq_true, and_assoc]
    | noAxioms => simp [Verdict.verified, axiomsOk]
    | unusable => simp [Verdict.verified, axiomsOk]

/-- The fail-open case, concretely: a candidate whose axioms were never inspected still counts as
verified, even with an empty allowlist.
@serves MC.VER.01
@serves CF-27
@headline -/
theorem cex_fail_open : ∃ v : Verdict, v.verified [] = true ∧ v.axiomReply = .unusable :=
  ⟨⟨true, true, .unusable⟩, rfl, rfl⟩

/-- Stage 1 of the verifier (Python, no REPL) may only reject what it can justify: a name that
resolves unambiguously outside BASE. So it changes a verdict's cost and never its content.
@clause MC.VER.03
@enforced tests/unit/test_lean_verify.py::test_stage1_changes_the_cost_of_a_verdict_and_never_its_content -/
def Stage1Sound {X : Type} (stage1Rejects fullAdmissible : X → Bool) : Prop :=
  ∀ x, stage1Rejects x = true → fullAdmissible x = false

end Eval

/-! ## System — the seams, composed

Each theorem here needs contracts from two or more modules at once: the ones a single module's
tests cannot see. -/

namespace System

open Alphabet

/-- The identities a run carries across the seams. -/
structure Pipeline where
  tokenizerId : Common.Digest
  tokenizerV : Nat
  manifest : Shard.Manifest
  model : Arch.Config
  ckptCorpusId : Common.Digest

/-- A pipeline is compatible when every identity agrees across the seams:
- the shard's tokenizer is the run's, and the shard's `V` is the tokenizer's and the model's;
- the model's `k_max` is the shard's;
- the checkpoint eval loads was trained on the shard being evaluated.

Nothing compares the model tier's geometry with the shard's (CF-08).
@clause MC.SYS.01
@enforced scmd/train/run.py::check_shard_vocab_contract
@enforced scmd/train/run.py::shard_identity
@gap GAP-RUNS-016
@violated CF-08 -/
structure Compatible (p : Pipeline) : Prop where
  tokenizer : p.manifest.tokenizerId = p.tokenizerId
  vocab : p.manifest.geometry.vocabSize = p.tokenizerV
  model_vocab : p.model.vocabSize = p.manifest.geometry.vocabSize
  kmax : p.model.kMax = p.manifest.geometry.kMax
  corpus : p.ckptCorpusId = p.manifest.corpusId

/-- In a compatible pipeline the model reads every pointer label the shard wrote as that slot.
@serves MC.SYS.01
@headline -/
theorem compatible_reads_pointers {p : Pipeline} (h : Compatible p)
    (k : Fin p.manifest.geometry.kMax) :
    readLabel p.model.vocabSize p.manifest.geometry.kMax (ptrLabel p.manifest.geometry.vocabSize k)
      = some (.inr k) := by
  rw [h.model_vocab]; simp [readLabel, ptrLabel]

/-- GAP-RUNS-016 cannot happen to a compatible pipeline: no pointer label reads as a word.
@serves MC.SYS.01
@headline -/
theorem compatible_excludes_gap_runs_016 {p : Pipeline} (h : Compatible p)
    (k : Fin p.manifest.geometry.kMax) :
    ¬ ∃ w, readLabel p.model.vocabSize p.manifest.geometry.kMax
      (ptrLabel p.manifest.geometry.vocabSize k) = some (.inl w) := by
  rintro ⟨w, hw⟩
  rw [compatible_reads_pointers h k] at hw
  cases hw

/-- The renderer never raises on a proof whose every pointer is inside BASE. -/
theorem render_total {V K : Nat} {N : Type} (names : List N) :
    ∀ ys : List (Out V K), (∀ o ∈ ys, ∀ k, o.view = .inr k → k.val < names.length) →
      ∃ out, Tokenizer.renderChecked names ys = .ok out
  | [], _ => ⟨[], rfl⟩
  | o :: os, h => by
    obtain ⟨out, hout⟩ := render_total names os (fun o' ho' => h o' (List.mem_cons_of_mem _ ho'))
    simp only [Tokenizer.renderChecked]
    split
    · rename_i w _
      exact ⟨.inl w :: out, by rw [hout]; rfl⟩
    · rename_i k hk'
      have hk := h o List.mem_cons_self k hk'
      exact ⟨.inr names[k.val] :: out, by rw [dif_pos hk, hout]; rfl⟩

/-- The three-way division of labour behind every emitted pointer, as one theorem:
1. The model puts no support on a pointer to an absent slot (`Arch.OutputConstraint`).
2. The sampler commits only tokens in support.
3. The renderer receives the real names of the `kAct` present slots.

So the renderer never raises. The sampler itself checks nothing (CF-24): drop any one of the three
and `PointerError` is the only backstop.
@clause MC.SYS.02
@enforced scmd/tok/render.py::render_proof
@enforced scmd/model/heads.py::apply_output_constraints
@see CF-24 -/
def SupportRespecting {V K L : Nat} {Tgt Pr S : Type} (f : Arch.Forward V K L Tgt Pr S)
    (ys : List (Out V K)) : Prop :=
  ∀ o ∈ ys, ∃ t base y i, f.support t base y i o = true

/-- End to end: under the output constraint and a support-respecting sampler, every emitted pointer
renders to a name in BASE.
@serves MC.SYS.02
@headline -/
theorem pipeline_pointer_sound {V K L : Nat} {Tgt Pr S N : Type} (f : Arch.Forward V K L Tgt Pr S)
    (names : List N) (hc : Arch.OutputConstraint f names.length) (ys : List (Out V K))
    (hs : SupportRespecting f ys) : ∃ out, Tokenizer.renderChecked names ys = .ok out := by
  apply render_total
  intro o ho k hk
  obtain ⟨t, base, y, i, hsupp⟩ := hs o ho
  have := hc t base y i o hsupp
  rw [hk] at this
  exact this

/-- A matched comparison: the two arms saw the same data, agree on every matched config field, and
differ structurally only in `causal`.
@clause MC.SYS.03
@enforced scmd/train/run.py::matched_pair_diff
@enforced tests/unit/test_train_run.py::test_the_perf_knobs_are_matched_fields_and_an_unmatched_pair_is_visible
@see CF-13 -/
def MatchedPair (a b : Common.Identity) (fields : List String) (cfgA cfgB : String → String) :
    Prop :=
  Common.SameData a b ∧ ∀ f ∈ fields, cfgA f = cfgB f

end System

end SCMD
