# blanchette2013enctypes — Encoding Monomorphic and Polymorphic Types

Jasmin C. Blanchette, Sascha Böhme, Andrei Popescu, Nicholas Smallbone. TACAS 2013; journal
version LMCS 12(4), 2016. arXiv:1609.08916. Archived: `pdf/1609.08916.pdf` (52 pp., LMCS title
page verified 2026-08-02).

**Substantiates:** §7.1's substrate fork (GAP-M2-008) — the canonical taxonomy of what can be done
with polymorphic facts in a less expressive setting (monomorphisation, type arguments, tags,
guards, erasure), and the 2013 statement of exactly the constraint that rules monomorphisation out
as a deployment substrate.

> **Quotes re-extracted 2026-08-02.** The first edition of this note misquoted all three passages
> — it wrote *"Finite monomorphisation"* where the paper writes **"Heuristic monomorphisation"**,
> *"as many copies of the formulas as desired"* where the paper writes **"finitely many copies of
> each formula if desired"**, cited `[7]` where the paper cites `[12, §2]`, and attributed to the
> paper a sentence about **System F** that does not occur in it at all (`System F` has zero hits in
> the PDF). Every quote below is now the archived PDF's own text, with the `pdftotext | grep` line
> that reproduces it. What changed in the argument is stated after each quote; the nonmodularity
> point, which is the one this note is load-bearing for, survives verbatim and unweakened.

**Verbatim** (§5.6, *Heuristic Monomorphisation*, and §6's opening paragraph):

> "1. Heuristically instantiate all type variables with suitable ground types, taking finitely
> many copies of each formula if desired."

`pdftotext -q references/pdf/1609.08916.pdf - | grep -n 'Heuristically instantiate all type variables'`

> "Heuristic monomorphisation is generally incomplete [12, §2] and often overlooked in the
> literature, but by eliminating type variables it considerably simplifies the generated formulae,
> leading to very efficient encodings."

`pdftotext -q references/pdf/1609.08916.pdf - | grep -n 'monomorphisation is generally incomplete'`

> "Heuristic monomorphisation is simple and effective, but its incompleteness can be a cause
> for worry, and its nonmodular nature makes it unsuitable for some applications that need
> to export an entire polymorphic theory independently of any conjecture."

`pdftotext -q references/pdf/1609.08916.pdf - | grep -n 'nonmodular nature makes it unsuitable'`

**What the corrected wording changes, and what it does not.** Nothing in the third quote moved, so
SCMD's use of it is unaffected: it is the deployment constraint stated thirteen years early — a
substrate must present premises *independently of any conjecture*, because at inference the needed
instantiation is not known in advance. The first two quotes get *stronger*, not weaker, once
corrected. "Heuristic" is the paper's own name for the incomplete procedure (its complete
counterpart, §6.1's *complete monomorphisation*, is infinitary and translates one formula into a
generally infinite set — unusable as a substrate for a different reason), so calling it "finite"
blurred exactly the distinction the paper draws. And "taking finitely many copies of **each
formula** if desired" is a tighter bound than the mis-transcribed "as many copies of the formulas
as desired": the copies are per-formula and chosen by a heuristic, which is why the procedure is
conjecture-dependent in the first place.

Provenance of the tradition (§9, *Related Work*):

> "Type arguments are described by Meng and Paulson [22], who also consider full type erasure and
> polymorphic type tags and present a translation of axiomatic type classes."

`pdftotext -q references/pdf/1609.08916.pdf - | grep -n 'Type arguments are described by Meng and Paulson'`

(Meng & Paulson, JAR 2008, is the origin; this paper is the systematic treatment. The withdrawn
"reminiscent of System F" gloss was not the paper's — it is not in the PDF — and nothing in this
repo rested on it.)

**Caveats:** the setting is HOL type variables, not universe levels — the analogy to GAP-M2-008 is
structural (schematic-at-the-declaration vs fixed-at-the-binder), and the repo's own probes carry
the Lean-specific half.
