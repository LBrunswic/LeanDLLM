# qian2025leanauto — Lean-auto: An Interface between Lean 4 and Automated Theorem Provers

Yicheng Qian, Joshua Clune, Clark Barrett, Jeremy Avigad. CAV 2025. arXiv:2505.14929.
Archived: `pdf/2505.14929.pdf` (42 pp., title page verified 2026-08-02).

**Substantiates:** §7.1's substrate fork (GAP-M2-008) — the Lean-4-specific statement of the
hammer tradition's two moves for universe-polymorphic premises, and why neither is available as a
verification substrate.

**Verbatim:**

> "Monomorphization is sound, produces small translation results, and preserves term structures
> during translation." (§3)

> "Monomorphization is incomplete, since it is not always possible to find an appropriate formula
> in the less expressive logical system." (§3)

> "Universe lifting translates HOL* into HOL. Conceptually, it erases all the universe level
> information in the input expression." (§4)

**How it bears on the fork:** lean-auto's instantiations come from a saturation loop matching
instances *occurring in the problem* — they must be discoverable in advance, which a
model-generated proof at deployment does not guarantee (the same constraint
`blanchette2013enctypes` states as monomorphisation's "nonmodular nature"). Universe erasure is
legitimate for lean-auto only because its output goes to an ATP for *search* and the resulting
proof is reconstructed and re-checked by Lean's kernel against the real statements — SCMD's
substrate IS the final kernel check, so the erasure move is unavailable. Both moves therefore
corroborate the minted-globals candidate (keep declaration-level polymorphism; instantiate per
use) rather than compete with it.
