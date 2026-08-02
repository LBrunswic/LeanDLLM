# clune2024duper — Duper: A Proof-Producing Superposition Theorem Prover for Dependent Type Theory

Joshua Clune, Yicheng Qian, Alexander Bentkamp, Jeremy Avigad. ITP 2024, LIPIcs 309, 10:1–10:20.
Open access: https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ITP.2024.10 — a LIPIcs
publication with no arXiv preprint, so no `pdf/<id>.pdf` archive; the quotes below were extracted
from the fetched LIPIcs PDF on 2026-08-02 and are reproducible against it.

**Substantiates:** §7.1's substrate fork (GAP-M2-008) — the working precedent that a premise must
stay a *declaration-level* universe-polymorphic fact, instantiated per use; and the precedent for
**minting** fresh universe-polymorphic symbols mid-proof.

**Verbatim (§4.3, Universe Levels):**

> "Some problems require Duper to reason about universe polymorphic theorems and inductive types
> with universe level parameters. In many cases, these complications can be eliminated at the
> preprocessing stage by way of the monomorphization procedure described in Section 5. When
> feasible, this is Duper's preferred method of addressing universe polymorphism. Unfortunately,
> the procedure described in Section 5 cannot be applied to all problems."

> "During proof reconstruction, Duper must occasionally instantiate universe polymorphic facts
> with specific universe levels. In some cases, Duper must even instantiate the same fact
> multiple times with different universe levels."

The section's worked example is SCMD's failure mode verbatim, working: a premise
`theorem singletonListNotEmpty.{u} : ∀ α : Type u, ∀ z : α, ¬[z].isEmpty` needed at `Type 1`
**and** `Type 2` in one goal — possible exactly because the premise remains a global constant
whose levels are metavariables per use, which is what a hypothesis binder forecloses.

> "the Skolem symbols that Duper generates in Figure 1's Clausify∃1 and Clausify∀1 are universe
> polymorphic, so some machinery is needed both to generate the initial Skolem symbols and to
> keep track of their parameters across inferences."

**Caveats:** Duper is a search tool, not a substrate — its monomorphisation-first preference
(quote one) is the reminder that per-use instantiation is the *fallback of last resort* for ATPs,
adopted here as the *first* resort because SCMD's constraint (the verifier must see the shown
statement) rules the alternatives out.
