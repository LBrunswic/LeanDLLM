# carneiro2019leantt — The Type Theory of Lean

Mario Carneiro. MS thesis, Carnegie Mellon University, 2019.
https://github.com/digama0/lean-type-theory/releases (v1.0 `main.pdf`) — a thesis with no arXiv
preprint, so no `pdf/<id>.pdf` archive; the quotes below were extracted from the fetched release
PDF on 2026-08-02 and are reproducible against it.

**Substantiates:** the foundational statement behind §7.1's substrate fork (GAP-M2-008): universe
polymorphism in Lean attaches to declarations only, so **no rendering of a premise as a binder can
preserve it** — the rigidity S7b measured is the type theory, not an implementation detail.

**Verbatim:**

> "Definitions in Lean are universe polymorphic, in the sense that they may contain free universe
> variables that are implicitly universally quantified at the point of definition, and
> applications of the constants include substitutions for all the universe variables involved in
> the definition."

> "(There are no universe binding operations, so all variables are free.)"

And the metatheoretic statement of the minted-globals move, from the Lean→Coq translation chapter
(run in the eliminating direction — duplicating constants per instantiation is how a system
*without* Lean's per-use reuse simulates it):

> "There are Lean terms that cannot be checked in Coq with this approach, because Lean can reuse
> the same constant at two different levels while Coq has to resolve both instances of the
> constant to the same level. But this does not affect the set of provable theorems, since
> 'universe polymorphism is a luxury'; for a concrete theorem at a fixed universe level we may
> make duplicates of Coq constants as necessary to represent different instantiations of Lean
> constants."

**Caveats:** the thesis formalises Lean 3's theory; Lean 4's universe machinery is the same on
this point (confirmed against the pinned v4.31.0 toolchain by the repo's own probes,
`K-hypothesis-universes-are-rigid` / `K-a-global-premise-is-polymorphic`).
