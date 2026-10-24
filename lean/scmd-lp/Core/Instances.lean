import Core.Core
/-! # The two surfaces every project has: the sandbox (evidence) and the human (intent). Both are instances. -/
namespace Core

namespace Sandbox

/-- Evidence as an instance: argv in; exit code and stdout hash out. -/
abbrev surface : Surface := { Input := List String, Obs := Nat × String }

/-- The model of a check: it predicts an expected exit and hash per argv; `exitOnly` relaxes the tolerance to the
exit code. A test suite has no state worth modelling. -/
def model (expected : List String → Nat × String) (exitOnly : List String → Bool) : Model surface :=
  { MState := Unit, predict := fun _ argv => expected argv, next := fun _ _ => (),
    near := fun argv p o => if exitOnly argv then p.1 == o.1 else p == o }

end Sandbox

namespace Human

/-- What can be sent to a human: nothing (listen), or a rendering with a request to confirm it. -/
inductive Prompt
  | listen
  | confirm (rendering : String)

/-- The human surface: prompts in; words, or a confirmation sha, out. -/
abbrev surface : Surface := { Input := Prompt, Obs := String }

/-- The model of the human. Spontaneous words are never predicted and always corroborate: they are the ground truth.
A confirmation is predicted to be the sha of exactly what was rendered; anything else refutes the rendering. -/
def model (sha : String → String) : Model surface :=
  { MState := Unit,
    predict := fun _ p => match p with | .listen => "" | .confirm r => sha r,
    next := fun _ _ => (),
    near := fun p pred o => match p with | .listen => true | .confirm _ => pred == o }

end Human

end Core
