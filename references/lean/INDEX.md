# Lean knowledge base — what the system does, pinned to the version we run

Every SCMD stage so far learned Lean the hard way. S2 lost 9,636 theorem headers to `set_option … in`
nesting a declaration. S3 mis-resolved 16.2% of mathlib because a dotted declaration name opens its
own namespace. S7 lost 54 of 158 mutants in a file because an unknown tactic is a **parse** error
`first` cannot catch. None of it was unknowable in advance.

**This is the place to look before rediscovering.** It is not a Lean tutorial: a note is written only
when something in this repo needs it, and every note names that consumer on a `**Consumer:**` line
that `tests/unit/test_lean_kb.py` requires.

## How a claim is pinned

| kind of claim | evidence |
|---|---|
| structural (*"`ConstantInfo` has eight variants"*) | a `file:line` quote from the pinned toolchain source at `~/.elan/toolchains/leanprover--lean4---v4.31.0/src/lean/` |
| behavioural (*"`first` commits to the first tactic that succeeds"*) | a **probe** — a Lean command in `scmd/lean/probes.py` whose reply is recorded in `tests/fixtures/lean_probes/replies.json` |
| measurable over mathlib (*"7.35% of cited names are suffixed"*) | a script under `tools/measure/`, re-derivable with no Lean toolchain |

Pinned at **Lean v4.31.0 · mathlib `fabf563a` · REPL `0cc6026`**, recorded in the fixture header and
asserted against `scmd/common/schemas.py`.

**Registry: 52 probes.** That figure is the size of `scmd.lean.probes.PROBES` *now*, and
`tests/unit/test_kb_status.py` derives it from the module rather than reading it here — so this line
cannot go stale in the way the green-run record below did. The live suite is therefore **50 tests**:
one per probe plus `test_the_recorded_replies_were_produced_by_this_registry`. Do not read a
historical "N passed" record as a statement about the registry's current size; the two are different
quantities and this KB has already conflated them once.

```bash
make lean-probes                                   # re-run the sweep (~8 s, one session)
SCMD_TIERS=unit python -m pytest tests/unit/test_lean_kb.py            # consistency, no Lean
SCMD_TIERS=lean python -m pytest tests/integration/test_int_lean_probes.py   # live, one test per claim
```

**A failing probe is not a stale fixture.** It is a fact about Lean having changed, and the note
citing it is now making a claim about a version nobody runs. Read the diff, fix the note, then
`make lean-probes-force`.

**Probe suite last verified green: 2026-08-03 on `hyperlolipop`, AT 48 PROBES — one behind the
registry.** `f7616f7`, later the same day, added the 49th
(`E-open-ambiguity-is-resolved-by-elaboration`) and ran only `test_tok_align`, saying "full tier
follows on node1"; no green record at 49 was ever written. So the paragraph below is an accurate
record of a run that happened, and it is **not** a statement that today's registry is green. The
owed run is one `SCMD_TIERS=lean` invocation. *(Reconstructed 2026-08-09 from
`git log -- scmd/lean/probes.py`: 46 at `56eb372` → 48 at `7c9276f` → 49 at `f7616f7`.)*

With the two
`syntax-and-parsing` probes added for `[S15]`'s fired stop clause: **49 passed · 0 failed** — all 49
`tests/integration/test_int_lean_probes.py` tests, the 48 probes then in the registry plus the
registry check — with
`test_lean_kb` 12 passed. `make lean-probes-force` re-recorded the fixture and the diff is **+30 / -2
lines**: the 46 prior observations are byte-identical and the two new ones are pure additions, so
nothing about Lean moved. The new pair carries its own second header
(`import Mathlib.CategoryTheory.Galois.Action`) because the claim it pins is precisely that the
answer depends on which environment asks — the sweep is 14.2 s with both headers.

Previous green: 2026-08-02T10:51Z on `node1`. At `a3ef0d7` plus the
minted-globals pass (recorded and committed in the same commit, per the no-local-Lean rule):
**47 passed · 0 failed** — all **47** `tests/integration/test_int_lean_probes.py` tests, the 46
probes plus the registry check — with `test_lean_kb` 12 passed and `make lean-probes` in the same
tree reproducing the committed fixture byte-for-byte ("unchanged"); the 35 prior observations are
byte-identical, the 11 minted-globals observations pure additions. Recorded here with the count and
host, not only a session id, because `reports/_raw/` is gitignored and a session id is a pointer
readable only on the host that ran it (WORK_REVIEW WR-42). Previous green: 2026-08-01T23:04:47Z on
`node1` at `37cd7f3` — 63 passed, the 36 probe tests then collected, pinning `hyperlolipop`'s
replies from a second host.

## Notes

### K — kernel, type theory, sufficiency

| note | grounds | probes |
|---|---|---|
| [kernel-and-axioms](notes/kernel-and-axioms.md) | `verify.py`'s `axioms_ok`; `AMBIENT_V1.axioms` | `K-native-decide-axioms`, `K-sorry-axioms` |
| [sufficiency-source-vs-kernel](notes/sufficiency-source-vs-kernel.md) | **R7**, §3's guarantee, R1/R3's reading | `K-print-axioms-is-not-a-constant-closure`, `K-theorem-values-are-opaque-by-default`, `K-elaborator-introduces-unwritten-constants` |
| [ambient-reach](notes/ambient-reach.md) | §3's `A`; **R3**; `canon.py` | `K-default-simp-set-size`, `K-decide-constant-use` |
| [hypothesis-style](notes/hypothesis-style.md) | **S7b's substrate** — `paraphrase`, §3's admissibility, R1 | `K-hypothesis-universes-are-rigid`, `K-a-global-premise-is-polymorphic`, `K-mathlib-is-in-scope-so-admissibility-is-not-structural`, `K-an-explicit-class-binder-is-a-local-instance`, `K-sixty-four-unused-binders-are-warnings-only` |
| [minted-globals](notes/minted-globals.md) | **the GAP-M2-008 fork** — the candidate substrate that replaces binder slots with a minted private prelude | `K-a-minted-private-theorem-is-polymorphic`, `K-a-minted-def-premise-is-polymorphic`, `K-a-section-variable-is-a-binder-and-as-rigid`, `K-a-minted-def-is-the-def-not-an-opaque-variable`, `K-the-minted-name-does-not-reach-the-real-name-in-a-goal`, `K-a-paraphrase-minted-theorem-carries-the-paraphrase-form`, `K-minted-universes-must-be-declared-under-autoimplicit-false`, `K-a-minted-slot-may-always-be-a-def-and-not-always-a-theorem`, `K-a-minted-def-of-class-type-is-not-an-instance`, `K-a-let-slot-in-the-statement-is-simp-unfoldable`, `K-a-sixty-four-declaration-minted-prelude-is-warning-free` |

### E — environment and declarations

| note | grounds | probes |
|---|---|---|
| [constantinfo](notes/constantinfo.md) | GAP-M2-001; `NameUniverse` | `E-constantinfo-variants`, `E-constantinfo-census` |
| [generated-declarations](notes/generated-declarations.md) | **GAP-M2-001** — the 9,328 typeless premises | `E-generated-recursor-has-no-source`, `E-equation-lemmas-are-lazy` |
| [names-and-visibility](notes/names-and-visibility.md) | `deps.py`'s `resolve`; `verify.py`'s admissibility | `E-protected-open`, `E-dotted-decl-opens-namespace`, `E-private-name-mangling` |

### T — tactics, syntax, infotrees

| note | grounds | probes |
|---|---|---|
| [infotrees](notes/infotrees.md) | S2's extraction; **GAP-M4-001**; GAP-M1-002 | `T-infotree-original-drops-roots`, `T-infotree-full-keeps-roots`, `T-tactic-spans-are-nested` |
| [tactic-framework](notes/tactic-framework.md) | S7's battery; `canon.py`; S15's repair | `T-unknown-tactic-is-a-parse-error`, `T-first-commits-on-progress`, `T-simp-alone-cannot-close-it`, `T-first-with-done-backtracks` |
| [pretty-printing](notes/pretty-printing.md) | **GAP-M2-006** — `scmd/lean/hypo.py`; GAP-M2-001's render decision | `T-pp-is-namespace-relative`, `T-pp-proofs-elides-to-an-unparseable-marker`, `T-pp-omits-binder-types-it-thinks-are-inferable`, `T-pp-sanitizes-shadowed-names-with-a-dagger` |
| [syntax-and-parsing](notes/syntax-and-parsing.md) | **GAP-M4-001** and **`[S15]`'s fired stop clause** — which written atoms are term references, and in which environment | `E-resolution-is-relative-to-the-import-closure`, `E-import-mathlib-offers-a-nearer-namespace-match` |
| [binder-names](notes/binder-names.md) | **S7b's name randomiser** — the `paraphrase.py` contract's legality rules; GAP-M2-003's fix-shape; L-6 | `T-a-dotted-name-is-not-a-binder`, `T-a-keyword-is-not-a-binder`, `T-a-binder-shadows-the-global-lemma`, `T-shadowing-under-open-is-not-ambiguous` |

### N — mathlib conventions

| note | grounds | evidence |
|---|---|---|
| [naming-convention](notes/naming-convention.md) | **GAP-M2-003** — 82.9% suffixed against 7.35% | `tools/measure/naming_rates.py` |
| [library-structure](notes/library-structure.md) | **GAP-M2-012** — the `sibling` tier's supply; §7.3's splits; the import closure the verifier runs in | `tools/measure/{sibling_supply,slot_closure}.py` |
| [to-additive](notes/to-additive.md) | GAP-M2-001; the name generator | `E-to-additive-pair` |
| [signature-keys](notes/signature-keys.md) | **GAP-M2-002** — Lean's own tokenisation of a type (`DiscrTree`), and what it does and does not carry; the premise-slot token budget | `E-discr-tree-key-is-conclusion-only`, `E-discr-tree-key-is-mostly-wildcard`, `E-discr-tree-key-drops-universes-but-the-rendering-shows-them` |

## The fifteen findings these passes produced

Facts nothing in the repo recorded before, each with its probe:

1. **The default simp set is 97,393 lemmas** — 27% of the premise universe, reachable by one
   admissible token without occupying a `BASE` slot (`ambient-reach`).
2. **A `simp` proof that names zero premises consumes 16 constants**, one of them an ordinary mathlib
   lemma; an explicit proof of the same shape consumes 2. That is R7's gap, measured
   (`sufficiency-source-vs-kernel`).
3. **Equation lemmas do not exist until something asks for them**, and asking mutates the
   environment — so a whole-environment dump cannot see them, and GAP-M2-001's fix inherits the
   problem (`generated-declarations`).
4. **Generated declarations DO carry source positions**, pointing at the parent command. The reason
   S2 has no record is its keying, not a missing position — which changes the fix from "recover a
   position" to "ask for a type" (`generated-declarations`).
5. **Cited names differ systematically from declared names** — 7.35% suffixed against 5.50%, 1.888
   underscores against 1.378. GAP-M2-003's target population is *cited*, and using the declared rate
   would set it 1.85 pp too low (`naming-convention`).

6. **A printed type is relative to the open namespaces, and `pp.fullNames` is not the fix** —
   re-printing in the ROOT scope is, because the printer's shortening is computed against the same
   scope that will parse the string back. 0.450 -> 0.807 standalone at no token cost, where
   `pp.fullNames` on top of it changes nothing (`pretty-printing`).

7. **A hypothesis cannot be universe-polymorphic.** The same premise used at two universes in one
   term is clean as a global constant and a type mismatch as a binder — a universe parameter is
   rigid inside its own declaration. A target whose proof needs that cannot be written in
   hypothesis style at all, and the rate is unmeasured (`hypothesis-style`).
8. **Hypothesis-style does not make admissibility structural.** A proof can ignore every slot and
   cite the global constant; the only complaint is an unused-variable warning. The slot's type has
   to be elaborated, which needs `import Mathlib`, which is the same scope that makes every mathlib
   lemma reachable by name. `verify.py`'s admissibility stage is not retired (`hypothesis-style`).

9. **A binder that collides with a mathlib lemma silently shadows it — for `exact` and for `simp`
   alike, with no warning and no ambiguity even under `open`.** Lean will never flag a generated
   slot name that collides with a constant, so the randomiser's no-collision check has to be its
   own, against the environment's name table (`binder-names`). The legality rules Lean *does*
   enforce: a dotted name is refused by the elaborator ("must be atomic"), a keyword by the parser.

10. **An explicit binder of class type IS a local instance.** The design expected only `[inst : …]`
    binders to join the instance set; measured, `(p : Fintype α)` fills `Fintype.card α`'s instance
    argument with `p`. An instance premise in an ordinary slot works, and GAP-M2-008 has one less
    failure mode to bucket (`hypothesis-style`).

11. **Universe rigidity is a property of BINDING, and minting a slot as a fresh private
    declaration removes it at the source.** The exact shape that fails as a binder — and, probed,
    fails identically as a section `variable` — elaborates clean as
    `private theorem s.{u} : β := @real_name`, used at two universes in one proof, with the bank's
    defeq check reused as the witness; the one-command cost is indistinguishable from the binder
    telescope at K = 59 (0.903 s against 0.919 s median) and the prelude is quieter
    (`minted-globals`).
12. **A minted def premise is the def, but the slot name and the real name stay two simp atoms.**
    `simp [slot]` is legal and defeq-transparent — the "not a proposition or let-declaration" class
    dissolves — yet nothing rewrites a REAL-name goal through the slot name at any reducibility
    (`def` and `abbrev` alike), so goal-side unfolds convert from illegal to directionally failed
    (`minted-globals`).

13. **A tactic keyword can suffix-match a dependency, and the set that says so is already in the
    repo.** `dep_occurrences` matches a dep by any dotted suffix, so the dep `Finset.induction` is
    matched by the bare tactic keyword `induction`; `NON_IDENTIFIER_TOKENS` (132 tokens) contains it
    and `resolve_deps` already skips those, while the occurrence matcher never asks. One membership
    test, and exactly 1 of 602 occurrences on the gold fixture is affected (`syntax-and-parsing`).
14. **Name resolution is a property of the ENVIRONMENT, not of the name and the scopes.** The same
    source, the same namespaces and the same `open`s select two DIFFERENT constants under the
    target's own import closure and under `import Mathlib` — because `import Mathlib` supplies a
    nearer namespace match that the file cannot see. SCMD resolves against a whole-mathlib name dump
    and verifies in the file's prefix environment, so `deps` can carry a name the target cannot
    mention. This is S7b's pretty-printer asymmetry one layer down, and it is unmeasured corpus-wide
    (`syntax-and-parsing`).
15. **An infotree `ident` range is not guaranteed to be identifier-aligned.** A `TermInfo` node can
    report a one-character range sitting *inside* a longer identifier; `ident_atoms`'s macro guard
    admits it, because a one-character slice does lex as one atom. The missing condition is
    maximality — reject when a neighbouring character is an identifier char or `.` — and it rejects
    exactly the 5 spurious fragments and nothing else on the target that exposed it
    (`syntax-and-parsing`).

Open questions, including the two that could change a shipped behaviour, are in
[OPEN.md](OPEN.md).

## Not yet written

Three topics with named consumers and no note. Listed so the gap is visible rather than implied.
(`syntax-and-parsing` and `library-structure` were on this list and are now written — `[S15]`'s
fired stop clause and `[S8b]`'s RED `tier_mix_maxdev` forced them.)

| topic | consumer |
|---|---|
| `type-theory` | §3's formal statement of "a proof exists" — universes, impredicative `Prop`, proof irrelevance, quotients |
| `simp-and-automation` | `canon.py` — simp sets, `simp only`, discrimination trees, `norm_num` extensions, why `exact?` must never be admissible |
| `errors-and-positions` | S15's repair loop — severity, the codepoint convention, mapping an error to a tactic span |
