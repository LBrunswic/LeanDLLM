# refused, class `mismatch`: 4 of 4 (seed 20261003)

## row 3832 `AddMonoidHom.associator_apply` (Mathlib.Algebra.Ring.Associator)

- check `mismatch`, raw `mismatch`, tags `[]`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `[]`

err:
```
(AddMonoidHom.instFunLike.{u_1, u_1} #4 #4 ((AddMonoid.toAddZeroClass.{u_1} #4 #3.1.1.1.1).1) ((AddMonoid.toAddZeroClass.{u_1} #4 #3.1.1.1.1).1)).1  ≠  associator.{u_1} #4 #3 #2
```

source declaration:
```lean
@[simp]
theorem associator_apply : associator a b c = _root_.associator a b c := rfl
```

stored statement render:
```lean
{x₀ : Type u_1} [NonUnitalNonAssocRing x₀] (x₁ x₂ x₃ : x₀) :
  ((AddMonoidHom.associator x₁) x₂) x₃ = associator x₁ x₂ x₃
```

stored canonical proof:
```lean
:= rfl
```

## row 10360 `Algebra.TensorProduct.comm_toLinearEquiv` (Mathlib.RingTheory.TensorProduct.Maps)

- check `mismatch`, raw `mismatch`, tags `[]`, stmt `stmt`
- render: status `defeq_inst` level `0` tries `[[0, 'defeq_inst']]` err ``
- renamed: `[]`

err:
```
AlgEquiv.{uR, max uA uB, max uA uB}  ≠  LinearEquiv.{uR, uR, max uA uB, max uA uB} #7 #7 #4.1 #4.1 (RingHom.id.{uR} #7 (Semiring.toNonAssocSemiring.{uR} #7 #4.1)) (RingHom.id.{uR} #7 (Semiring.toNonAssocSemiring.{uR} #7 #4.1))
```

source declaration:
```lean
@[simp] theorem comm_toLinearEquiv :
    (Algebra.TensorProduct.comm R A B).toLinearEquiv = _root_.TensorProduct.comm R A B := rfl
```

stored statement render:
```lean
(x₀ : Type uR) (x₁ : Type uA) (x₂ : Type uB)
  [CommSemiring x₀] [Semiring x₁] [Algebra x₀ x₁] [Semiring x₂] [Algebra x₀ x₂] :
  ↑(Algebra.TensorProduct.comm x₀ x₁ x₂) = TensorProduct.comm x₀ x₁ x₂
```

stored canonical proof:
```lean
:= rfl
```

## row 10410 `Algebra.TensorProduct.lid_toLinearEquiv` (Mathlib.RingTheory.TensorProduct.Maps)

- check `mismatch`, raw `mismatch`, tags `[]`, stmt `stmt`
- render: status `defeq_inst` level `0` tries `[[0, 'defeq_inst']]` err ``
- renamed: `[]`

err:
```
AlgEquiv.{uR, max uA uR, uA}  ≠  LinearEquiv.{uR, uR, max uA uR, uA} #4 #4 #2.1 #2.1 (RingHom.id.{uR} #4 (Semiring.toNonAssocSemiring.{uR} #4 #2.1)) (RingHom.id.{uR} #4 (Semiring.toNonAssocSemiring.{uR} #4 #2.1))
```

source declaration:
```lean
@[simp] theorem lid_toLinearEquiv :
    (TensorProduct.lid R A).toLinearEquiv = _root_.TensorProduct.lid R A := rfl
```

stored statement render:
```lean
(x₀ : Type uR) (x₁ : Type uA) [CommSemiring x₀]
  [Semiring x₁] [Algebra x₀ x₁] : ↑(Algebra.TensorProduct.lid x₀ x₁) = TensorProduct.lid x₀ x₁
```

stored canonical proof:
```lean
:= rfl
```

## row 56833 `Coalgebra.TensorProduct.lid_toLinearEquiv` (Mathlib.RingTheory.Coalgebra.TensorProduct)

- check `mismatch`, raw `mismatch`, tags `[]`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `[]`

err:
```
CoalgEquiv.toLinearEquiv.{u_5, max u_5 u_9, u_9} #5 #3 (TensorProduct.{u_5, u_5, u_9} #5 #3 #5 #4 #3.1.1 #2 (Semiring.toModule.{u_5} #5 #3.1) #1) #4 (TensorProduct.addCommMonoid.{u_5, u_5, u_9} #5 #3   ≠  TensorProduct.lid.{u_5, u_9}
```

source declaration:
```lean
@[simp]
theorem lid_toLinearEquiv :
    (Coalgebra.TensorProduct.lid R P) = _root_.TensorProduct.lid R P := rfl
```

stored statement render:
```lean
{x₀ : Type u_5} {x₁ : Type u_9}
  [CommSemiring x₀] [AddCommMonoid x₁] [Module x₀ x₁] [Coalgebra x₀ x₁] :
  CoalgEquiv.toLinearEquiv (Coalgebra.TensorProduct.lid x₀ x₁) = TensorProduct.lid x₀ x₁
```

stored canonical proof:
```lean
:= rfl
```

