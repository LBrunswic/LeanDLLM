# blanchette2013enctypes — Encoding Monomorphic and Polymorphic Types

Jasmin C. Blanchette, Sascha Böhme, Andrei Popescu, Nicholas Smallbone. TACAS 2013; journal
version LMCS 12(4), 2016. arXiv:1609.08916. Archived: `pdf/1609.08916.pdf` (52 pp., LMCS title
page verified 2026-08-02).

**Substantiates:** §7.1's substrate fork (GAP-M2-008) — the canonical taxonomy of what can be done
with polymorphic facts in a less expressive setting (monomorphisation, type arguments, tags,
guards, erasure), and the 2013 statement of exactly the constraint that rules monomorphisation out
as a deployment substrate.

**Verbatim:**

> "heuristically instantiate all type variables with suitable ground types, taking as many copies
> of the formulas as desired. Finite monomorphisation is generally incomplete [7], but by
> eliminating type variables it considerably simplifies the generated formulas"

> "Finite monomorphisation is simple and effective, but its incompleteness can be a cause for
> worry, and its nonmodular nature makes it unsuitable for some applications that need to export
> an entire polymorphic theory independently of any conjecture."

The second quote is SCMD's deployment constraint stated thirteen years early: a substrate must
present premises *independently of any conjecture*, because at inference the needed instantiation
is not known in advance. Provenance of the tradition:

> "Type arguments are reminiscent of System F; they are described by Meng and Paulson [13], who
> also consider full type erasure and polymorphic type tags."

(Meng & Paulson, JAR 2008, is the origin; this paper is the systematic treatment.)

**Caveats:** the setting is HOL type variables, not universe levels — the analogy to GAP-M2-008 is
structural (schematic-at-the-declaration vs fixed-at-the-binder), and the repo's own probes carry
the Lean-specific half.
