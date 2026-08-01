# to-additive — one source declaration, two constants

**Consumer:** GAP-M2-001 (a component of the 9,328 typeless cited premises);
`naming-convention`'s generator; §7's premise universe and the `sibling` distractor tier.

## What it is

`@[to_additive]` on a multiplicative declaration generates the additive one: `mul_comm` yields
`add_comm`, `mul_one` yields `add_zero`. The generated declaration is a real constant with a real
proof — not an alias, not a notation.

`E-to-additive-pair` confirms both halves exist and both carry declaration ranges:

```
mul_comm exists=true ranges=true
add_comm exists=true ranges=true
mul_one  exists=true ranges=true
add_zero exists=true ranges=true
```

and both `add_comm` and `mul_comm` report module `Mathlib.Algebra.Group.Defs` — the image is
attributed to the module where the attribute ran, not to a synthetic one.

## Why it lands in GAP-M2-001

`add_comm` is cited by mathlib proofs, has a type the elaborator will print, and has a source
position. What it does not have is a **source declaration**: no line in `Mathlib/Algebra/Group/Defs.lean`
spells `theorem add_comm`. S2's extraction is a pass over declarations parsed from source, so the
multiplicative name produces a record and the additive one does not.

This is the same shape as recursors and projections (`generated-declarations`) but with a different
cause, and it matters because the population is large and *heavily cited* — the additive forms of
group lemmas are among the most-used names in the library.

**Unmeasured, and cheap:** how many of the 9,328 are `to_additive` images. The attribute's own
extension can be queried for the multiplicative↔additive relation, which would both size this
component and give the join a way to recover a type by looking at the source declaration instead of
the image. `OPEN.md`.

## The name-generation rule, for `naming-convention`'s generator

The translation is dictionary-driven over name components: `mul`→`add`, `one`→`zero`, `inv`→`neg`,
`div`→`sub`, `pow`→`nsmul`/`zpow`→`zsmul`, `prod`→`sum`, `Monoid`→`AddMonoid`, `Group`→`AddGroup`.
`@[to_additive existing]` and an explicit name argument override it where the mechanical result
would be wrong or already taken.

Two consequences for a generated near-miss name:

- **The additive and multiplicative name spaces are both populated and both plausible.** A generator
  that flips `mul`→`add` in a name without flipping the type produces exactly the mismatch S7
  already closed one instance of: a name saying `add` over a statement about `*` is a classifier no
  real mathlib lemma offers.
- **Collision risk is structurally higher here than elsewhere.** For any lemma in a `to_additive`
  family, both spellings of the name are usually taken, so a mutation that renames along this axis
  is likely to hit a real constant — which `nearmiss.py` already guards by checking candidates
  against the environment's name table before use.
