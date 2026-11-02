import Scmd.Geometry
import Mathlib.Tactic.SplitIfs

/-!
# Dv.Layout — A6's joint output columns `[V_out | K | Lt | Ly | 4]` (computable)

A6 (the dynamic vocabulary, X-083 phase 2) has no per-id row: an entity occurrence is a LABEL of the serialisation,
and at a proof position the model scores ONE joint softmax over a static vocabulary block, a pointer at one of the
`K` entries, a pointer at one of the `Lt` target positions, a pointer at one of the `Ly` proof positions, or
ALLOCATE of one of the four entity kinds (`term`, `hyp`, `constant`, `type`). This file is that layout as natural
numbers: the block bases, the classification of a column id, the pointer and allocate tests, and R14's pairs read off
a gold proof. Everything here is computable and every fact is `decide`/`omega`.

The DV tiers drop the named core (`_dv_tier`: `n_core = 0`), so `V_out = vocab_size + n_core = 2560 = V_tok`
(`dvVOut`), not the flat tiers' `3060`.

Sources (`~/LeanDLLM-lp2`, `47b70ba`): `scmd/model/dv.py:83-151` (`DV_KINDS`, `DvLayout`), `:502-507`
(`couple_of_from_proof`), `scmd/model/scmd.py:602-605, 1080-1083` (`v_out`, `_dv_tier`), `scmd/train/dv.py:73-187`
(`collate_dv`: the columns the gold proof is written in).
-/

namespace ScmdReal.Dv

open Scmd.Geometry

/-- @mirror scmd.model.scmd.ScmdConfig.v_out on a DV tier: `vocab_size + n_core = 2560 + 0` (`_dv_tier` sets
`n_core = 0`). src: scmd/model/scmd.py:602-605, 1080-1083 -/
def dvVOut : Nat := vTok

theorem dvVOut_eq : dvVOut = 2560 := rfl

/-- @mirror scmd.model.dv.N_DV_KINDS — the four entity kinds `term, hyp, constant, type` (codes 1..4; 0 is a
syntax token). src: scmd/model/dv.py:85-87 -/
def nKinds : Nat := 4

/-- @mirror scmd.model.dv.LOCAL_KIND_CODES — a local's kind codes (`term`, `hyp`); a target pointer names only
these. src: scmd/model/dv.py:88-89 -/
def isLocalKind (k : Nat) : Bool := k == 1 || k == 2

/-- One batch's joint output columns (`DvLayout`): per batch, because `K`, `Lt` and `Ly` are the batch's tensor
widths. src: scmd/model/dv.py:100-131 -/
structure Layout where
  vOut : Nat
  k : Nat
  lt : Nat
  ly : Nat
  deriving Repr, DecidableEq

/-- `entry_base = V_out`. -/
def Layout.entryBase (L : Layout) : Nat := L.vOut
/-- `target_base = V_out + K`. -/
def Layout.targetBase (L : Layout) : Nat := L.vOut + L.k
/-- `proof_base = target_base + Lt`. -/
def Layout.proofBase (L : Layout) : Nat := L.targetBase + L.lt
/-- `alloc_base = proof_base + Ly`. -/
def Layout.allocBase (L : Layout) : Nat := L.proofBase + L.ly
/-- `n_out = alloc_base + 4`. -/
def Layout.nOut (L : Layout) : Nat := L.allocBase + nKinds

/-- The ALLOCATE column of an entity kind code `1..4`; `none` for any other code (the Python raises `DvError`).
src: scmd/model/dv.py:133-137 -/
def Layout.alloc (L : Layout) (kindCode : Nat) : Option Nat :=
  if 1 ≤ kindCode ∧ kindCode ≤ nKinds then some (L.allocBase + kindCode - 1) else none

/-- What one joint column id is: a static token, a pointer at entry `j`, at target position `p`, at proof position
`q`, ALLOCATE of kind code `a + 1`, or past the columns. src: scmd/model/dv.py:139-146 (`classes`) -/
inductive Col
  | static (v : Nat)
  | entry (j : Nat)
  | target (p : Nat)
  | proof (q : Nat)
  | alloc (a : Nat)
  | past (x : Nat)
  deriving Repr, DecidableEq

/-- The block of a column id (`DvLayout.classes`, one block per id). -/
def Layout.col (L : Layout) (x : Nat) : Col :=
  if x < L.entryBase then .static x
  else if x < L.targetBase then .entry (x - L.entryBase)
  else if x < L.proofBase then .target (x - L.targetBase)
  else if x < L.allocBase then .proof (x - L.proofBase)
  else if x < L.nOut then .alloc (x - L.allocBase)
  else .past x

/-- `is_pointer`: a pointer at a DECLARATION (entry, target binder, proof binder) — never an ALLOCATE column.
src: scmd/model/dv.py:148-150 -/
def Layout.isPointer (L : Layout) (x : Nat) : Bool := decide (L.entryBase ≤ x ∧ x < L.allocBase)

/-- An ALLOCATE column (`classes(y)["alloc"]`). -/
def Layout.isAlloc (L : Layout) (x : Nat) : Bool := decide (L.allocBase ≤ x ∧ x < L.nOut)

/-- A committed DECLARATION at a canvas position: live (not `<mask>`) and an ALLOCATE column. `<mask>` is a static id
(`1 < V_out`), so liveness is implied; it is kept to read as the Python does. src: scmd/model/dv.py:420 -/
def Layout.isDecl (L : Layout) (x : Nat) : Bool := x != maskId && L.isAlloc x

/-- The block bases are increasing. -/
theorem Layout.bases_le (L : Layout) :
    L.entryBase ≤ L.targetBase ∧ L.targetBase ≤ L.proofBase ∧ L.proofBase ≤ L.allocBase ∧ L.allocBase ≤ L.nOut := by
  simp only [Layout.entryBase, Layout.targetBase, Layout.proofBase, Layout.allocBase, Layout.nOut]
  omega

/-- `n_out = V_out + K + Lt + Ly + 4`. -/
theorem Layout.nOut_eq (L : Layout) : L.nOut = L.vOut + L.k + L.lt + L.ly + nKinds := by
  simp only [Layout.nOut, Layout.allocBase, Layout.proofBase, Layout.targetBase]

/-- The five blocks of `Layout.col`, each by its range. -/
theorem Layout.col_static (L : Layout) {x : Nat} (h : x < L.entryBase) : L.col x = .static x := by
  simp [Layout.col, h]

theorem Layout.col_entry (L : Layout) {x : Nat} (h1 : L.entryBase ≤ x) (h2 : x < L.targetBase) :
    L.col x = .entry (x - L.entryBase) := by
  have : ¬ x < L.entryBase := by omega
  simp [Layout.col, this, h2]

theorem Layout.col_target (L : Layout) {x : Nat} (h1 : L.targetBase ≤ x) (h2 : x < L.proofBase) :
    L.col x = .target (x - L.targetBase) := by
  have hb := L.bases_le
  have e1 : ¬ x < L.entryBase := by omega
  have e2 : ¬ x < L.targetBase := by omega
  simp [Layout.col, e1, e2, h2]

theorem Layout.col_proof (L : Layout) {x : Nat} (h1 : L.proofBase ≤ x) (h2 : x < L.allocBase) :
    L.col x = .proof (x - L.proofBase) := by
  have hb := L.bases_le
  have e1 : ¬ x < L.entryBase := by omega
  have e2 : ¬ x < L.targetBase := by omega
  have e3 : ¬ x < L.proofBase := by omega
  simp [Layout.col, e1, e2, e3, h2]

theorem Layout.col_alloc (L : Layout) {x : Nat} (h1 : L.allocBase ≤ x) (h2 : x < L.nOut) :
    L.col x = .alloc (x - L.allocBase) := by
  have hb := L.bases_le
  have e1 : ¬ x < L.entryBase := by omega
  have e2 : ¬ x < L.targetBase := by omega
  have e3 : ¬ x < L.proofBase := by omega
  have e4 : ¬ x < L.allocBase := by omega
  simp [Layout.col, e1, e2, e3, e4, h2]

theorem Layout.col_past (L : Layout) {x : Nat} (h : L.nOut ≤ x) : L.col x = .past x := by
  have hb := L.bases_le
  have e1 : ¬ x < L.entryBase := by omega
  have e2 : ¬ x < L.targetBase := by omega
  have e3 : ¬ x < L.proofBase := by omega
  have e4 : ¬ x < L.allocBase := by omega
  have e5 : ¬ x < L.nOut := by omega
  simp [Layout.col, e1, e2, e3, e4, e5]

/-- **An ALLOCATE column is exactly a column of the allocate block.** -/
theorem Layout.isAlloc_iff (L : Layout) (x : Nat) : L.isAlloc x = true ↔ ∃ a, L.col x = .alloc a := by
  have hb := L.bases_le
  have hd : L.isAlloc x = true ↔ L.allocBase ≤ x ∧ x < L.nOut := by simp [Layout.isAlloc]
  rw [hd]
  constructor
  · intro ⟨h1, h2⟩; exact ⟨_, L.col_alloc h1 h2⟩
  · intro ⟨a, ha⟩
    by_cases h1 : x < L.entryBase
    · rw [L.col_static h1] at ha; cases ha
    by_cases h2 : x < L.targetBase
    · rw [L.col_entry (by omega) h2] at ha; cases ha
    by_cases h3 : x < L.proofBase
    · rw [L.col_target (by omega) h3] at ha; cases ha
    by_cases h4 : x < L.allocBase
    · rw [L.col_proof (by omega) h4] at ha; cases ha
    by_cases h5 : x < L.nOut
    · exact ⟨by omega, h5⟩
    · rw [L.col_past (by omega)] at ha; cases ha

/-- **An ALLOCATE column is never a pointer** (`dv_position_classes`: an allocation is CONTENT). -/
theorem Layout.alloc_not_pointer (L : Layout) (x : Nat) (h : L.isAlloc x = true) : L.isPointer x = false := by
  simp only [Layout.isAlloc, Layout.isPointer, decide_eq_true_eq, decide_eq_false_iff_not] at h ⊢
  omega

/-- The ALLOCATE column of a kind is an allocate column, and of that kind. -/
theorem Layout.alloc_isAlloc (L : Layout) (c x : Nat) (h : L.alloc c = some x) :
    L.isAlloc x = true ∧ L.col x = .alloc (c - 1) := by
  simp only [Layout.alloc] at h
  split_ifs at h with hc
  cases h
  simp only [nKinds] at hc
  refine ⟨?_, ?_⟩
  · unfold Layout.isAlloc
    rw [decide_eq_true_iff]
    simp only [Layout.nOut, nKinds]
    omega
  simp only [Layout.col, Layout.entryBase, Layout.targetBase, Layout.proofBase, Layout.allocBase, Layout.nOut, nKinds]
  have h1 : ¬ L.vOut + L.k + L.lt + L.ly + c - 1 < L.vOut := by omega
  have h2 : ¬ L.vOut + L.k + L.lt + L.ly + c - 1 < L.vOut + L.k := by omega
  have h3 : ¬ L.vOut + L.k + L.lt + L.ly + c - 1 < L.vOut + L.k + L.lt := by omega
  have h4 : ¬ L.vOut + L.k + L.lt + L.ly + c - 1 < L.vOut + L.k + L.lt + L.ly := by omega
  have h5 : L.vOut + L.k + L.lt + L.ly + c - 1 < L.vOut + L.k + L.lt + L.ly + 4 := by omega
  simp only [h1, h2, h3, h4, h5, ↓reduceIte, Col.alloc.injEq]
  omega

/-- `<mask>`, `<pad>` and `<eos>` are static columns of every DV layout (`V_out ≥ 8`). -/
theorem Layout.specials_static (L : Layout) (hv : nSpecial ≤ L.vOut) :
    L.col maskId = .static maskId ∧ L.col padId = .static padId ∧ L.col eosId = .static eosId := by
  have h1 : maskId < L.vOut := by unfold maskId; unfold nSpecial at hv; omega
  have h2 : padId < L.vOut := by unfold padId; unfold nSpecial at hv; omega
  have h3 : eosId < L.vOut := by unfold eosId; unfold nSpecial at hv; omega
  simp only [Layout.col, Layout.entryBase, h1, h2, h3, ↓reduceIte, and_self]

/-- R14's pairs read off a gold proof in joint columns: at a proof use of a PROOF declaration, the declaration's
position; `none` (the Python's `−1`) elsewhere. The collate ships the same list as `couple_of`, from the example's
`couple` (checked there to agree with the pointers it implies). src: scmd/model/dv.py:502-507, scmd/train/dv.py:160-176 -/
def coupleOfFromProof (L : Layout) (y0 : List Nat) : List (Option Nat) :=
  y0.map fun x => match L.col x with
    | .proof q => some q
    | _ => none

/-- A DV layout at the shipped vocabulary. -/
def layoutOf (k lt ly : Nat) : Layout := { vOut := dvVOut, k, lt, ly }

/-- At the pilot's full canvases (`K = 128` entries, `Lt = 1024`, `Ly = 512`) the joint space has 4,228 columns. -/
theorem layout_full_nOut : (layoutOf kMax lt ly).nOut = 4228 := by decide

end ScmdReal.Dv
