# clune2024duper — Duper: A Proof-Producing Superposition Theorem Prover for Dependent Type Theory

Joshua Clune, Yicheng Qian, Alexander Bentkamp, Jeremy Avigad. ITP 2024, LIPIcs 309, 10:1–10:20.
No arXiv preprint, so no `pdf/<id>.pdf` archive — it is open access at LIPIcs.

**Retrievable source** (checked 2026-08-02; 20 pp., 10:1–10:20):

- landing page — <https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ITP.2024.10>
- direct PDF — <https://drops.dagstuhl.de/storage/00lipics/lipics-vol309-itp2024/LIPIcs.ITP.2024.10/LIPIcs.ITP.2024.10.pdf>

```
curl -sSL -o duper.pdf https://drops.dagstuhl.de/storage/00lipics/lipics-vol309-itp2024/LIPIcs.ITP.2024.10/LIPIcs.ITP.2024.10.pdf
```

**Substantiates:** §7.1's substrate fork (GAP-M2-008) — the working precedent that a premise must
stay a *declaration-level* universe-polymorphic fact, instantiated per use.

> ## ⚠ Read this before citing Duper for "minting"
>
> **Duper is NOT a precedent for minting environment declarations, and the first edition of this
> note over-read it as one.** Duper's Skolem symbols are *internal clause symbols*, introduced by
> the clausification rules of Figure 1 and carried through the saturation loop. The paper never
> `addDecl`s them, and it could not: §2 fixes the contract as *"Given a goal state and lemma list,
> Duper will attempt to produce a proof term t such that E(Γ ⊢ t : p)"* — the **same** environment
> `E` it was given, with no new declarations in it. The Skolems exist only inside proof search and
> are discharged during reconstruction. Figure 1's own caption calls `skS` *"a fresh Skolem
> function of type α₁ → ... → αₙ → β → β"*, i.e. a symbol in a clause, not a declaration in an
> environment.
>
> **The in-toolchain precedent for minting is `Lean.Meta.mkAuxLemma`** (pinned v4.31.0,
> `src/lean/Lean/Meta/Tactic/AuxLemma.lean:43`), which really does add private universe-polymorphic
> `thmDecl`s to the environment mid-elaboration. Cite that for minting. Cite Duper only for the
> narrower — and genuinely load-bearing — claim below: that per-use universe instantiation of a
> *named, declaration-level* fact is what makes multi-universe usage possible at all.
>
> **And Duper prefers not to be in that regime.** Its stated first choice is monomorphisation
> ("Duper's preferred method"); per-use instantiation is what it falls back on when
> monomorphisation cannot be applied. See the caveat at the foot of this note.

**Verbatim (§4.3, *Universe Levels*):**

> "Some problems require Duper to reason about universe polymorphic theorems and inductive types
> with universe level parameters. In many cases, these complications can be eliminated at the
> preprocessing stage by way of the monomorphization procedure described in Section 5. When
> feasible, this is Duper's preferred method of addressing universe polymorphism. Unfortunately,
> the procedure described in Section 5 cannot be applied to all problems."

`pdftotext -q duper.pdf - | grep -n "Duper’s preferred method"`

> "During proof reconstruction, Duper must occasionally instantiate universe polymorphic facts
> with specific universe levels. In some cases, Duper must even instantiate the same fact
> multiple times with different universe levels."

`pdftotext -q duper.pdf - | grep -n "instantiate the same fact"`

The section's worked example is SCMD's failure mode verbatim, working: a premise
`theorem singletonListNotEmpty.{u} : ∀ α : Type u, ∀ z : α, ¬[z].isEmpty` needed at `Type 1`
**and** `Type 2` in one goal — possible exactly because the premise remains a global constant
whose levels are metavariables per use, which is what a hypothesis binder forecloses.

> "the Skolem symbols that Duper generates in Figure 1's Clausify∃1 and Clausify∀1 are universe
> polymorphic, so some machinery is needed both to generate the initial Skolem symbols and to
> keep track of their parameters across inferences."

`pdftotext -q duper.pdf - | grep -n "the Skolem symbols that Duper generates"`

Read narrowly, this says only that a *symbol introduced during search* has to carry universe
parameters and have them tracked across inferences. It is evidence that universe-polymorphic
symbol creation is tractable machinery, not evidence that anyone ships premises as new
declarations.

**Caveats:**

- **Duper is a search tool, not a substrate.** Its monomorphisation-first preference is the
  reminder that per-use instantiation is the *fallback* for ATPs, adopted here as the *first*
  resort — not because SCMD knows better, but because SCMD's constraint (the verifier must see the
  shown statement, at deployment, with no conjecture known in advance) rules the field's default
  out. See `references/SOLUTIONS.md`'s S7b fork row, which states this the same way.
- **Nothing here measures the cost of adding declarations.** The K≈64 minted-prelude cost is a
  local `[m]` measurement (`tools/measure/minted_cost.py`), not something this paper reports.
