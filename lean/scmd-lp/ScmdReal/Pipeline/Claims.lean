/-!
# Pipeline.Claims — an open claim as a value the elaborator checks

The headline's tier counts one `.untested` status per open claim its chain rests on (`ScmdReal.Pipeline.chainClaims`,
`ScmdReal.Tree.laneClaims`). Round 3 found those lists were strings: nothing tied a name to its declaration, so a
rename or deletion left a stale entry and a new `…Claim` was silently omitted. An `OpenClaim` carries the declaration
ITSELF (`stmt`), so a list of them is checked by the elaborator: a renamed or deleted claim breaks the build of every
list carrying it. `Check.lean` checks the other two directions over the environment: every entry's `name` is its
`stmt`'s head constant, and every `…Claim` the package declares is in a list.

`stmt` is the claim's declaration as a term: a `Prop` when the claim has no parameters, otherwise the family of
`Prop`s over its parameters (`@Foo : X → Prop`). It is NOT the universal closure `∀ x, Foo x`: several claims are
statements about one particular object (`TokIdDerivesClaim idOf canon files` is about the REAL `tokenizer_id_of`),
and their closure over every parameter is false. The chain rests on each at the parameters the world supplies, which
no Lean value names; what is carried is the statement.

Imports nothing (prelude only).
-/

namespace ScmdReal.Pipeline

universe u

/-- **An open claim**: its declaration name, and the declaration itself (`stmt`, of type `Stmt`). Built with
`OpenClaim.of`, which lifts the declaration's type to `Type 1`, so one list holds claims over `Type` and over
`Type 1` parameters alike. -/
structure OpenClaim : Type (u + 1) where
  name : String
  Stmt : Type u
  stmt : Stmt

/-- The open claim `name`, carrying the declaration `stmt` (write `@Foo` for a claim with parameters). -/
def OpenClaim.of {T : Type u} (name : String) (stmt : T) : OpenClaim.{max u 1} :=
  { name, Stmt := ULift.{1} T, stmt := ULift.up stmt }

/-- One `.untested`-to-be per claim: the names of a list, in order. -/
def OpenClaim.names (cs : List OpenClaim.{1}) : List String := cs.map (·.name)

end ScmdReal.Pipeline
