import ScmdReal.Dv.Layout

/-!
# Dv.Decode — `decode_proof_dv`'s reading of a drawn canvas (computable)

`scmd.data.view.decode2.decode_proof_dv` turns an A6 canvas in joint columns into Lean text in three stages:
1. **read the columns** (`decode2.py:249-306`): cut at the first `<eos>`, drop `<pad>`/`<mask>`, and read each kept
   column as a static token, a constant (a pointer at entry `j`, which must exist), a statement binder (a pointer at a
   target position, which must be a LOCAL DECLARATION of the served example), a proof use (a pointer at an EARLIER
   kept proof position holding an ALLOCATE — D6 at decode), or a proof declaration (ALLOCATE of a kind); anything
   else raises `DvDecodeError`;
2. **number** the entities with `allocate` (the producer's own numbering function) over the served entries, the
   target and the read proof, refusing a numbering that is not a D8 serialisation or whose pre-proof part differs
   from the producer's;
3. **name** them (a constant by `render_pointer`'s rule, a statement binder by the header's name, a proof declaration
   by a fresh canonical name) and render the text through the tokenizer's name slots.

Stage 1 is modelled here, exactly (`readCols`). Stages 2–3 are the data side's numbering and the tokenizer — the
same class of function as the flat arms' decoder, which `ScmdReal.Gpu.Setup.decode` takes as a parameter
(`DecodeIsTokClaim`) — and are the parameter `render` of `decodeProof`. A draw whose columns fail stage 1 is a
decode failure (`none`) whatever `render` is (`decodeProof_error`).

Sources (`~/LeanDLLM-lp2`, `47b70ba`): `scmd/data/view/decode2.py:231-357`, `scmd/tok/render.py:69-77`
(`DROPPED`, `split_at_eos`), `scmd/eval/v5e_draw.py:349-417` (`dv_text`, `draw_target_dv`).
-/

namespace ScmdReal.Dv

open Scmd.Geometry

/-- What stage 1 reads of the served example: its entry count, and which target offsets are local declarations
(`dyn ≥ 0`, anchor `local`, `is_decl`). src: scmd/data/view/decode2.py:284-295 -/
structure DecodeEnv where
  nEntries : Nat
  targetLocal : Nat → Bool

/-- One read occurrence of the proof: a static id; a constant (entry `j`); a statement binder (target offset `p`); a
use of the proof declaration at kept position `q`, with its kind; a proof declaration of a kind code.
src: scmd/data/view/decode2.py:279-306 -/
inductive Occ
  | tok (x : Nat)
  | const (j : Nat)
  | stmtLocal (p : Nat)
  | proofUse (q kind : Nat)
  | proofDecl (kind : Nat)
  deriving Repr, DecidableEq

/-- Stage 1's refusals (`DvDecodeError`). src: scmd/data/view/decode2.py:286-305 -/
inductive DecodeError
  | noEntry (j : Nat)
  | notBinder (p : Nat)
  | notEarlierDecl (q j : Nat)
  | past (x : Nat)
  deriving Repr, DecidableEq

/-- `split_at_eos`: everything before the first `<eos>`. src: scmd/tok/render.py:72-77 -/
def splitAtEos (ids : List Nat) : List Nat := ids.takeWhile (· ≠ eosId)

/-- `DROPPED = {<pad>, <mask>}`. src: scmd/tok/render.py:69 -/
def dropped (x : Nat) : Bool := x == padId || x == maskId

/-- One kept column `x` at canvas position `j`, read against the layout whose proof block is the drawn canvas
(`alloc_base = proof_base + len(cols)`) and the cut canvas `cut`. src: scmd/data/view/decode2.py:281-305 -/
def readCol (L : Layout) (env : DecodeEnv) (cut : List Nat) (j x : Nat) : Except DecodeError Occ :=
  match L.col x with
  | .static v => .ok (.tok v)
  | .entry e => if e < env.nEntries then .ok (.const e) else .error (.noEntry e)
  | .target p => if env.targetLocal p then .ok (.stmtLocal p) else .error (.notBinder p)
  | .proof q =>
    if h : q < j ∧ q < cut.length then
      (if !dropped cut[q] && L.isAlloc cut[q] then .ok (.proofUse q (cut[q] - L.allocBase + 1))
       else .error (.notEarlierDecl q j))
    else .error (.notEarlierDecl q j)
  | .alloc a => .ok (.proofDecl (a + 1))
  | .past x => .error (.past x)

/-- **Stage 1** (`decode_proof_dv` up to `allocate`): the read occurrences of the kept columns, in order, or the first
refusal. `L.ly` must be the canvas length (`len(cols)`). src: scmd/data/view/decode2.py:249-306 -/
def readCols (L : Layout) (env : DecodeEnv) (cols : List Nat) : Except DecodeError (List Occ) :=
  let cut := splitAtEos cols
  ((List.range cut.length).zip cut).filter (fun jx => !dropped jx.2) |>.mapM (fun jx => readCol L env cut jx.1 jx.2)

/-- **`decode_proof_dv`**: stage 1 here, stages 2–3 (`allocate`, the names, the tokenizer) the parameter `render`;
`none` is a decode failure (the record's `decode_error`). The layout is the draw's, its proof block the canvas
length. src: scmd/data/view/decode2.py:231-357, scmd/eval/v5e_draw.py:349-357, 404-417 -/
def decodeProof (L : Layout) (env : DecodeEnv) (render : List Occ → Option String) (cols : List Nat) :
    Option String :=
  match readCols { L with ly := cols.length } env cols with
  | .ok occs => render occs
  | .error _ => none

/-- A canvas whose columns fail stage 1 is a decode failure whatever the numbering and the tokenizer do. -/
theorem decodeProof_error (L : Layout) (env : DecodeEnv) (render : List Occ → Option String) (cols : List Nat)
    (err : DecodeError) (h : readCols { L with ly := cols.length } env cols = .error err) :
    decodeProof L env render cols = none := by
  simp [decodeProof, h]

/-- A canvas past the first `<eos>` is never read: two canvases with the same prefix up to their first `<eos>` read
the same. -/
theorem readCols_cut (L : Layout) (env : DecodeEnv) (a b : List Nat) (h : splitAtEos a = splitAtEos b) :
    readCols L env a = readCols L env b := by
  simp only [readCols, h]

/-- An ALLOCATE column is read as a declaration of its kind, whatever position it sits at. -/
theorem readCol_alloc (L : Layout) (env : DecodeEnv) (cut : List Nat) (j c x : Nat) (hx : L.alloc c = some x) :
    readCol L env cut j x = .ok (.proofDecl c) := by
  obtain ⟨_, hcol⟩ := L.alloc_isAlloc c x hx
  have hc : 1 ≤ c := by
    simp only [Layout.alloc] at hx
    split_ifs at hx with h
    exact h.1
  simp only [readCol, hcol, Except.ok.injEq, Occ.proofDecl.injEq]
  omega

/-- **D6 at decode**: a proof pointer is read only when it names an EARLIER kept position holding an ALLOCATE. -/
theorem readCol_proof (L : Layout) (env : DecodeEnv) (cut : List Nat) (j x q k : Nat)
    (h : readCol L env cut j x = .ok (.proofUse q k)) :
    q < j ∧ ∃ hq : q < cut.length, L.isAlloc cut[q] = true ∧ dropped cut[q] = false := by
  unfold readCol at h
  cases hc : L.col x with
  | proof q' =>
    rw [hc] at h
    simp only at h
    split_ifs at h with h1 h2
    · simp only [Except.ok.injEq, Occ.proofUse.injEq] at h
      obtain ⟨rfl, -⟩ := h
      simp only [Bool.and_eq_true, Bool.not_eq_eq_eq_not, Bool.not_true] at h2
      exact ⟨h1.1, h1.2, h2.2, h2.1⟩
  | entry e' => rw [hc] at h; simp only at h; split_ifs at h <;> cases h
  | target p' => rw [hc] at h; simp only at h; split_ifs at h <;> cases h
  | static v => rw [hc] at h; cases h
  | alloc a => rw [hc] at h; cases h
  | past y => rw [hc] at h; cases h

end ScmdReal.Dv
