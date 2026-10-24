import Core.Core
import Scmd.Verify
import Scmd.Evidence.DiffCommon

/-!
# Evidence.DiffDense — `Verify.DenseGuardInvariantClaim` (#21) as a replayed link

**The External.** The verifier's dense-name inversion under `--dense-names derive`
(`scmd.lean.v5e_dense.invert_candidates` → scmd-bench's `scmdb.dense_invert`, the pinned checkout
`~/scmd-bench-lead/v6-wpd`, over the v6a release `v6a-59a84fd0825ec6e1`): the External's own `W.invert`. It is
sent a candidate text and answers the text the verifier would send to Lean. `tools/evidence/diff_dense.py` sends
it a seeded sample of served proofs (rows of `text/rows.jsonl` carrying a canonical local) and variants that put a
forbidden token NEXT TO a local (`x₁.sorry`, `(x₁)native`, `«x₁»`, `x₁ extern`, a trailing `sorry`, a leading
`#eval`, `+ native` in a comment, `x₁'`, `x₁!`), and logs `drawn → sent`.

**The model** predicts the drawn text back, with the tolerance the claim needs: the sent text's guard verdict is
the drawn text's (`(textGuard sent).isSome = (textGuard drawn).isSome`). The link (`DenseLink`) is a premise;
`invariant_of_link` gives `DenseGuardInvariantClaim W` for a semantics whose `invert t` is the External's function.

**Why it should hold, stated so a refutation is read right.** `dense_invert` renames only canonical LOCAL tokens
(`compact.scan`'s `LOCAL`: `[xh]` and a subscript numeral, `scmdb/compact.py:40-50`) to canonical names
(`compact.cname`), as one simultaneous bijective substitution. A canonical name is an ASCII start character then
subscript digits, which are continuation characters of BOTH guards (`Verify.contChar`; Python's `_IDENT`), so the
substitution changes no token boundary of either guard and only ever replaces a token piece that contains a
subscript — and no forbidden token contains one. The harness also checks each pair differs only inside such
tokens (`only_locals`). The release's NAME SCAN (every served local and every `renamed` original through both
guards) is replayed by `Smoke/DiffTextGuard.lean` on its names files.

No Mathlib, no `import Lean`.
-/

namespace Scmd.Evidence.DiffDense
open Scmd.Verify Scmd.Evidence

abbrev surface : Core.Surface := { Input := String, Obs := String }

def actuator : Core.Actuator surface :=
  { id := "scmd.lean.v5e_dense.invert_candidates (scmdb.dense_invert) via tools/evidence/diff_dense.py",
    channel := .script, admits := fun _ => true }

def model : Core.Model surface :=
  { MState := Unit, predict := fun _ s => s, next := fun _ _ => (),
    near := fun s _ o => (textGuard o).isSome == (textGuard s).isSome }

def domain : Core.Domain surface := fun _ => true

/-- **The link**: the inversion keeps the guard's verdict. A premise. -/
def DenseLink (E : Core.External surface) : Prop := Core.Link E model domain (fun _ _ => True)

/-- **The claim from the link**, for a semantics whose inversion of each target is the External's function. -/
theorem invariant_of_link {T : SCMDB.Constitution.TT} (W : Semantics T) {E : Core.External surface}
    (hL : DenseLink E) (hE : ∀ t s, ∃ st st', E.step st s (W.invert t s) st') : DenseGuardInvariantClaim W := by
  intro t s
  obtain ⟨st, st', hst⟩ := hE t s
  have ⟨hn, _⟩ := hL st () s (W.invert t s) st' rfl trivial hst
  simpa [model] using hn

/-- One log line: drawn, sent, kind, substitutions, only-locals flag, Python's two verdicts. -/
structure Line where
  drawn : String
  sent : String
  kind : String
  nSubst : Nat
  onlyLocals : Bool
  pyDrawn : String
  pySent : String

def parseLine (l : String) : Option Line :=
  match fields l with
  | [d, s, k, n, o, pd, ps] => do
    pure { drawn := ← unhex d, sent := ← unhex s, kind := k, nSubst := ← natOf n, onlyLocals := o == "1",
           pyDrawn := pd, pySent := ps }
  | _ => none

def classOf (x : Line) : Core.Class := Core.classify model domain () { n := 0, input := x.drawn, obs := x.sent }

theorem replay_map (ms : Unit) (xs : List (Core.Observation surface)) :
    Core.replay model domain ms xs = xs.map (Core.classify model domain ()) := by
  induction xs generalizing ms with
  | nil => rfl
  | cons x xs ih => exact congrArg (List.cons _) (ih _)

/-- @mirror the harness's output on node1. -/
def logPath : String := "/data/scmd/scratch/lp2-evidence/dense/inversion.tsv"

/-- A transcribed sanity pair (`x₂ ↦ x₃` next to a forbidden token and not). -/
theorem sanity :
    (textGuard "exact (x₃)native").isSome = (textGuard "exact (x₂)native").isSome ∧
    (textGuard "simp [h₁₂]").isSome = (textGuard "simp [h₀]").isSome := by decide

end Scmd.Evidence.DiffDense
