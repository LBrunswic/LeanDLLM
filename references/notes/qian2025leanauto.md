# qian2025leanauto — Lean-auto: An Interface between Lean 4 and Automated Theorem Provers

Yicheng Qian, Joshua Clune, Clark Barrett, Jeremy Avigad. CAV 2025. arXiv:2505.14929.
Archived: `pdf/2505.14929.pdf` (42 pp., title page verified 2026-08-02).

**Substantiates:** §7.1's substrate fork (GAP-M2-008) — the Lean-4-specific statement of the
hammer tradition's two moves for universe-polymorphic premises. **What is the paper's and what is
this project's inference is now separated below**; the first edition of this note ran them
together.

**Verbatim** (§3, *Encoding-based Translation and Monomorphization*):

> "Monomorphization is sound, produces small translation results, and preserves
> term structures during translation. However, monomorphization is incomplete,
> since it is not always possible to find an appropriate formula in the less expressive
> logical system that reflects the original formula in the more expressive logical
> system."

`pdftotext -q references/pdf/2505.14929.pdf - | grep -n 'Monomorphization is sound'`

§4, *An Overview of Lean-auto* — the universe-lifting stage, **quoted in full**, because the
sentence the first edition cut is the one that matters:

> "Universe lifting translates HOL∗ into HOL. Conceptually, it erases all the
> universe level information in the input expression. However, implementing it
> as a sound translation procedure in Lean 4 requires a decent amount of work.
> Details about universe lifting are given in Appendix E."

`pdftotext -q references/pdf/2505.14929.pdf - | grep -n 'Universe lifting translates HOL'`

**Correction, 2026-08-02 — the paper does NOT say universe erasure is tolerable only under a
kernel re-check.** The first edition of this note, and `SOLUTIONS.md` following it, attributed to
lean-auto the claim that erasing universe levels is legitimate *because* the resulting proof is
reconstructed and re-checked by Lean's kernel against the real statements. The paper says close to
the reverse on both halves:

- **Universe lifting is presented as a sound translation, not a tolerated unsoundness.** It is
  realised by the `GLift` inductive (Appendix E, Definition 9: `structure GLift.{u, v} (α : Sort u)
  : Sort (max u (v + 1))`), Theorem 4 states that `HOL∗` and `HOL` are equivalent in provability in
  both directions, and Theorem 5 constructs the `Up`/`Down` families satisfying bijectivity and
  congruence. The sentence quoted above says implementing it soundly "requires a decent amount of
  work" — i.e. the work was done, not skipped.
- **A kernel re-check is not guaranteed.** Proof reconstruction is available for one of the three
  ATP families evaluated ("Currently, Lean-auto only supports proof reconstruction for native
  provers, utilizing a verified checker implemented in Lean-auto", §8). For the others:

  > "For other ATPs, if the ATP successfully finds a proof, Lean-auto will
  > mark the problem as solved in Lean 4, but will generate a warning to indicate
  > that Lean-auto trusts the ATPs' output."

  `pdftotext -q references/pdf/2505.14929.pdf - | grep -n 'mark the problem as solved in Lean 4'`

**How it bears on the fork — this project's reasoning, not the paper's.** Two things carry over,
and both are inferences SCMD draws, stated here so a later reader does not re-attribute them:

1. lean-auto's instantiations come from a saturation loop matching instances *occurring in the
   problem*, so they must be discoverable in advance. A model-generated proof at deployment does
   not guarantee that — the same constraint `blanchette2013enctypes` states as monomorphisation's
   "nonmodular nature".
2. Universe lifting is sound *as a translation into an ATP's logic*, where the ATP's answer is a
   search result that Lean either reconstructs or explicitly flags as trusted. SCMD's substrate IS
   the final kernel check: there is no downstream step in which a lifted statement could be
   re-related to the real one, and a `GLift`-wrapped premise is not the premise the model was
   shown, which is precisely what the paraphrase-soundness constraint forbids. So the erasure move
   is unavailable *here* — a fact about SCMD's setting, not a criticism of lean-auto's.

Both moves therefore corroborate the minted-globals candidate (keep declaration-level
polymorphism; instantiate per use) rather than compete with it.
