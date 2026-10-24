import Core.Core
import Scmd.Verify
import Scmd.Evidence.DiffCommon

/-!
# Evidence.DiffTextGuard — `Verify.textGuardRefinesClaim` (#22) as a replayed link

**The External.** Python's `scmd.lean.v5e_verify.text_guard` (`~/LeanDLLM-lp2`, `v6/gen1` @ `47b70ba`,
`scmd/lean/v5e_verify.py:103,239-255`), sent one text and answering the first forbidden token or `None`. It is
reached by `tools/evidence/diff_textguard.py`, which calls the function in-process for every text of its log and
writes one line per text: the text hex-encoded, a tab, the answer hex-encoded or `-` (channel `script`).

**The model.** Lean's `Scmd.Verify.textGuard` of the same text, and a ONE-SIDED tolerance: an observed refusal must
be predicted (`!o.isSome || p.isSome`), while a Lean refusal Python does not make is within tolerance. That is the
claim's direction — the ASCII guard refuses at least what Python refuses — and nothing more. (Its 23,454 Lean-only
refusals are the converse failing: why the verifier MODEL guards with the External's own classes,
`Scmd.Verify.textGuardU W.uclass`.)

**Scope, precisely.** This link is evidence about the ASCII INSTANCE `textGuard = textGuardU asciiClass`, one-sided,
and about nothing else: its 2,694,712 corroborations say Python's refusals are among the ASCII guard's, and a refusal
only the ASCII guard makes counts as corroborating. It says nothing about `textGuardU W.uclass`, the instance the
verifier model reads, except on all-ASCII texts (`textGuardU_ascii`). That instance is replayed TWO-SIDED, at Python's
own classes, on the same log by `Scmd.Evidence.DiffTextGuardU` (`Smoke/DiffTextGuardU.lean`). Neither log replays
`searchTacticU`.

**The link** (`GuardLink`) is a premise. `refines_of_link` turns it into `textGuardRefinesClaim` for the External's
function: the claim is what the link says of every text. Its status is computed by `Smoke/DiffTextGuard.lean`
from the replay log (`logPath`): fuzzed strings (seeded, weighted towards forbidden tokens, Unicode letters, the
subscript ranges, guillemets, `#`, `+native` with spaces) and every distinct drawn text the fleet has written.

No Mathlib, no `import Lean`.
-/

namespace Scmd.Evidence.DiffTextGuard
open Scmd.Verify

/-- The surface: a text in, Python's guard answer out. -/
abbrev surface : Core.Surface := { Input := String, Obs := Option String }

/-- The harness: `diff_textguard.py` calling `text_guard` in-process. -/
def actuator : Core.Actuator surface :=
  { id := "scmd.lean.v5e_verify.text_guard via tools/evidence/diff_textguard.py", channel := .script,
    admits := fun _ => true }

/-- One log line: `hex(text) TAB (hex(answer) | -)`. -/
def parseLine (l : String) : Option (String × Option String) :=
  match Scmd.Evidence.fields l with
  | [t, a] => do
    let text ← Scmd.Evidence.unhex t
    if a == "-" then pure (text, none) else
      let ans ← Scmd.Evidence.unhex a
      pure (text, some ans)
  | _ => none

/-- The observable: one line's answer field (the text is the observation's input). -/
def observable : Core.Observable surface :=
  { id := "diff_textguard log line", instrument := actuator.id, channel := .script,
    read := fun bs => do
      let ls ← Scmd.Evidence.logLines bs
      match ls with
      | [l] => (parseLine l).map Prod.snd
      | _ => none }

/-- The model: `textGuard`, one-sided. -/
def model : Core.Model surface :=
  { MState := Unit, predict := fun _ s => textGuard s, next := fun _ _ => (),
    near := fun _ p o => !o.isSome || p.isSome }

/-- Every text is in the domain. -/
def domain : Core.Domain surface := fun _ => true

/-- **The link**: Python's guard refuses only texts Lean's refuses. A premise. -/
def GuardLink (E : Core.External surface) : Prop := Core.Link E model domain (fun _ _ => True)

/-- **The claim from the link**: for the function the External computes, `textGuardRefinesClaim` holds. -/
theorem refines_of_link {E : Core.External surface} (hL : GuardLink E) (pythonGuard : String → Option String)
    (hE : ∀ s, ∃ st st', E.step st s (pythonGuard s) st') : textGuardRefinesClaim pythonGuard := by
  intro s hs
  obtain ⟨st, st', hst⟩ := hE s
  have ⟨hn, _⟩ := hL st () s (pythonGuard s) st' rfl trivial hst
  simp only [model] at hn
  revert hn hs
  cases pythonGuard s <;> cases textGuard s <;> simp

/-- The observations of a parsed log. -/
def observations (xs : List (String × Option String)) : List (Core.Observation surface) :=
  (xs.zip (List.range xs.length)).map (fun ((t, a), n) => { n, input := t, obs := a })

/-- The status a log computes. -/
def statusOf (xs : List (String × Option String)) : Core.Status :=
  Core.status (Core.replay model domain () (observations xs))

/-- The model is stateless, so its replay is a map: each observation classified on its own. -/
theorem replay_map (ms : Unit) (xs : List (Core.Observation surface)) :
    Core.replay model domain ms xs = xs.map (Core.classify model domain ()) := by
  induction xs generalizing ms with
  | nil => rfl
  | cons x xs ih => exact congrArg (List.cons _) (ih _)

/-- One parsed line's class (what the streaming reader folds; `replay_map` + `Scmd.Evidence.status_foldl` make the
fold's status `statusOf`'s). -/
def classOf (x : String × Option String) : Core.Class :=
  Core.classify model domain () { n := 0, input := x.1, obs := x.2 }

/-- Exact agreement on refusal (`isSome` both ways) — reported beside the link, not part of it. -/
def agrees (x : String × Option String) : Bool := (textGuard x.1).isSome == x.2.isSome

/-- @mirror the harness's output path on node1 (`$data_root/scratch/lp2-evidence`). -/
def logPath : String := "/data/scmd/scratch/lp2-evidence/textguard/obs.tsv"

/-- A fixed sanity log, transcribed: Python's answers on four texts (run 2026-10-24) and the status they compute. -/
def sanity : List (String × Option String) :=
  [("by sorry", some "sorry"), ("by simp [Nat.add_comm]", none), ("exact «sorry»", some "sorry"),
   ("by decide +native", some "native"), ("αsorry", none)]

theorem sanity_status : statusOf sanity = .corroborated := by decide

end Scmd.Evidence.DiffTextGuard
