# carneiro2019leantt — The Type Theory of Lean

Mario Carneiro. MS thesis, Carnegie Mellon University, April 2019. No arXiv preprint, so no
`pdf/<id>.pdf` archive — it is distributed as a GitHub release.

**Retrievable source** (checked 2026-08-02; 44 pp., title page *"The Type Theory of Lean / Mario
Carneiro / April 16, 2019"*):

- landing page — <https://github.com/digama0/lean-type-theory/releases>
- direct PDF — <https://github.com/digama0/lean-type-theory/releases/download/v1.0/main.pdf>

Every quote below carries a chapter/section and a page number, and a `pdftotext | grep` line that
reproduces it once the file is fetched:

```
curl -sSL -o leantt.pdf https://github.com/digama0/lean-type-theory/releases/download/v1.0/main.pdf
```

**Substantiates:** the foundational statement behind §7.1's substrate fork (GAP-M2-008): universe
polymorphism in Lean attaches to declarations only, so **no rendering of a premise as a binder can
preserve it** — the rigidity S7b measured is the type theory, not an implementation detail.

> **Provenance corrected 2026-08-02.** The first edition of this note gave no section or page for
> either quote and mislabelled both. It is recorded here because the mislabelling is the kind that
> survives review: the sentences are verbatim, only their homes were wrong.

## §2.8 *Differences from Coq*, item 3 (p. 14)

> "Definitions in Lean are universe polymorphic, in the sense that they may contain free universe
> variables that are implicitly universally quantified at the point of definition, and applications
> of the constants include substitutions for all the universe variables involved in the
> definition."

`pdftotext -q leantt.pdf - | grep -n 'universe polymorphic, in the sense'`

This is the positive statement of the rigidity: the quantification point is *the definition*, and
a binder in a theorem's own telescope is not one.

## Ch. 6 *Soundness*, §6.1 *Proof splitting* (p. 33)

> "(There are no universe binding operations, so all variables are free.)"

`pdftotext -q leantt.pdf - | grep -n 'no universe binding operations'`

**Read it where it sits.** This is a parenthetical inside the definition of the set-theoretic
translation, immediately after *"Let UV(ℓ) denote the set of free universe variables in the level
expression ℓ, and similarly with UV(e)"* — it is there to justify that `UV` needs no binder case,
not as a design pronouncement about premises. It is still the sentence SCMD needs, and it is
*stronger* read this way rather than weaker: the thesis can define free-variable extraction with no
binder case **because the syntax of levels admits none anywhere in the theory**. There is nothing
for a hypothesis binder to bind. Do not cite it as if the thesis were discussing premise
representation; it is not, and it does not have to be.

## §2.8 *Differences from Coq*, item 3 (p. 14) — the duplicate-constants passage

**This is NOT a "Lean→Coq translation chapter".** The thesis has no such chapter. The passage is
the third bullet of the Coq-comparison section, three sentences after the quote above, and it is
comparing axiomatisations rather than describing a tool:

> "There are Lean terms that cannot be checked in Coq with this approach, because Lean can
> reuse the same constant at two different levels while Coq has to resolve both instances of
> the constant to the same level. But this does not affect the set of provable theorems, since
> "universe polymorphism is a luxury"; for a concrete theorem at a fixed universe level we may
> make duplicates of Coq constants as necessary to represent different instantiations of Lean
> constants."

`pdftotext -q leantt.pdf - | grep -n 'universe polymorphism is a luxury'`

**And read the caveat with it, because the repo currently uses this passage and
`blanchette2013enctypes` four lines apart in the whitepaper for opposite purposes.** The duplication
described here is **per-instantiation**: you make as many copies of a Coq constant as the *concrete
theorem at a fixed universe level* turns out to need. That is precisely the conjecture-dependent
move `blanchette2013enctypes`'s nonmodularity point disqualifies as a deployment substrate — you
cannot know at premise-presentation time which instantiations a not-yet-generated proof will use.
So this passage supports the *metatheoretic* claim (nothing is lost in provability by giving up
per-use reuse) and **not** the operational one (that duplicating per instantiation is a substrate
SCMD could ship). The minted-globals candidate's whole point is that it does *not* duplicate per
instantiation: it mints one declaration-level polymorphic constant per slot and lets each use
instantiate it, which is what keeps it conjecture-independent.

**Caveats:** the thesis formalises Lean 3's theory; Lean 4's universe machinery is the same on this
point (confirmed against the pinned v4.31.0 toolchain by the repo's own probes,
`K-hypothesis-universes-are-rigid` / `K-a-global-premise-is-polymorphic`).
