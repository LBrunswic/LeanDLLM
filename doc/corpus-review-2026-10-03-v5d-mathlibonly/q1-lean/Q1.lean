import Mathlib.Order.BooleanSubalgebra
import Mathlib.Data.Finset.Defs

open Lean Meta Elab Command

-- The two STORED texts of v5d-mathlibonly, read back the way the build does: an axiom over the text.
axiom rt_coe_top {x₀ : Type u_2} [BooleanAlgebra.{u_2} x₀] :
    Eq.{u_2 + 1} (↑Top.top.{u_2} : Set.{u_2} x₀) Set.univ.{u_2}
axiom rt_mem_coe {x₀ : Type u_1} {x₁ : x₀} {x₂ : Finset x₀} : x₁ ∈ ↑x₂ ↔ x₁ ∈ x₂

-- The row check: the gold proofs elaborate against the stored texts.
theorem rc_coe_top {x₀ : Type u_2} [BooleanAlgebra.{u_2} x₀] :
    Eq.{u_2 + 1} (↑Top.top.{u_2} : Set.{u_2} x₀) Set.univ.{u_2} := rfl
theorem rc_mem_coe {x₀ : Type u_1} {x₁ : x₀} {x₂ : Finset x₀} : x₁ ∈ ↑x₂ ↔ x₁ ∈ x₂ := Iff.rfl

/-- inductives, structures, classes, or definitions whose type ends in a Sort -/
def isTypeFormer (env : Environment) (n : Name) : Bool :=
  match env.find? n with
  | some (.inductInfo _) => true
  | some (.defnInfo v) => v.type.getForallBody.isSort
  | some (.axiomInfo v) => v.type.getForallBody.isSort
  | _ => false

def typeFormers (env : Environment) (e : Expr) : Array Name :=
  (e.getUsedConstants.filter (isTypeFormer env)).qsort Name.lt

def report (rt orig : Name) : CommandElabM Unit := liftTermElabM do
  let env ← getEnv
  let a ← getConstInfo rt
  let b ← getConstInfo orig
  if a.levelParams.length != b.levelParams.length then
    logInfo m!"{orig}: universe parameter counts differ"; return
  let ta := a.type.instantiateLevelParams a.levelParams (b.levelParams.map Level.param)
  let tb := b.type
  let di ← withTransparency .instances <| isDefEq ta tb
  let dr ← withTransparency .reducible <| isDefEq ta tb
  let fa := typeFormers env ta
  let fb := typeFormers env tb
  logInfo m!"{orig}\n  alpha-equal: {ta.eqv tb}\n  defeq at .reducible: {dr}\n  defeq at .instances: {di}\n  type formers, original: {fb}\n  type formers, read-back: {fa}\n  in original, missing from read-back: {fb.filter (!fa.contains ·)}"
  withOptions (fun o => o.setBool `pp.explicit true |>.setBool `pp.universes false) do
    logInfo m!"  original : {tb}\n  read-back: {ta}"

run_cmd report ``rt_coe_top ``BooleanSubalgebra.coe_top
run_cmd report ``rt_mem_coe ``Finset.mem_coe
