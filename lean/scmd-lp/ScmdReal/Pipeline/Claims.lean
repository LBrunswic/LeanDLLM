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

/-! ## The other three registers: closed, refuted, premises

A claim leaves the open lists in one of three ways, and each way has its register, so nothing is dropped silently
(`Check.lean` checks every `…Claim` of the package is on SOME list):

* **closed** — proved: `ClosedClaim`, carrying the claim's declaration and the theorem itself (`TheoremRef`), so a
  rename or deletion of either breaks the build; `Check.lean` checks the theorem's name is its constant's and that
  the theorem's type mentions the claim. A closure may rest on named premises (`premises`, by name).
* **evidenced** — the claim's premise became a `Core.Link` with a replay log: an `EvidenceClaim`
  (`ScmdReal.Pipeline.Evidence`), whose status is COMPUTED from its log and folded into the headline in place of the
  hard `.untested` an open claim contributes.
* **refuted** — proved false as stated: `RefutedClaim`, naming the refutation and the corrected claim that replaces
  it on the chain.

A **premise** (`Premise`) is not a claim: it is an idealisation the maintainer ruled permanent (R-LP-2) or a
fact about Lean's compiled primitives the kernel cannot reduce. It is never replayed, so its status is `untested`
by computation (`Core.status []`), and anything resting on it is `open` at best. -/

/-- A theorem, carried as itself: its name and its proof (`thm : Thm`). -/
structure TheoremRef : Type where
  name : String
  Thm : Prop
  thm : Thm

/-- The theorem `name`, carrying the proof `h` (write `@foo`). -/
def TheoremRef.of (name : String) {P : Prop} (h : P) : TheoremRef := { name, Thm := P, thm := h }

/-- **A closed claim**: its declaration, the theorem proving it, the premises the proof takes (by name), and what was
closed. -/
structure ClosedClaim : Type 2 where
  claim : OpenClaim.{1}
  proof : TheoremRef
  premises : List String := []
  note : String := ""

/-- A claim closed by `t`. -/
def ClosedClaim.of (c : OpenClaim.{1}) (t : TheoremRef) (premises : List String := []) (note : String := "") :
    ClosedClaim := { claim := c, proof := t, premises, note }

/-- **A refuted claim**: its declaration, the refutation (a theorem whose type is the claim's negation at a witness),
and the name of the corrected claim that replaces it. -/
structure RefutedClaim : Type 2 where
  claim : OpenClaim.{1}
  refutation : TheoremRef
  replacedBy : String
  note : String := ""

/-- **A premise**: its declaration (an `OpenClaim` only as a carrier: a premise is not a claim) and the ruling or fact
that makes it permanent. -/
structure Premise : Type 2 where
  decl : OpenClaim.{1}
  ruling : String

/-- The premises' names, in order. -/
def Premise.names (ps : List Premise) : List String := ps.map (·.decl.name)

end ScmdReal.Pipeline
