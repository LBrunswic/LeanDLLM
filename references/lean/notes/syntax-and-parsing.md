# syntax-and-parsing — which written atoms are term references, and in which environment

**Consumer:** **GAP-M4-001** (`dep_occurrences`'s position filter, `scmd/tok/align.py`);
**`[S15]`'s fired `do_not_proceed_if`** (`eval.gold_oracle_pass1` 0.985); `ident_atoms`
(`scmd/lean/deps.py`) and `verify.py`'s stage 2; S4/S5's pointer labels.

**Status (2026-08-03): all three mechanisms below are REPAIRED** — §1 by the positional
keyword guard in `dep_occurrences` (`_is_tactic_head`), §2 by namespace-relative open
candidates in `resolve` with `prefer` deciding (plus the fixture builder counting
closure-unnameable deps, `deps_not_in_closure` — this note's §2 count, measured), §3 by
`ident_atoms`' maximality rule — and `eval.gold_oracle_pass1` = `tok.repl_clean_canonical_frac` = 1.000000
over the regenerated fixture, the identity now enforced in `scoreboard.py verify`. The
derivations below are kept as written.

SCMD rewrites a proof before it verifies it. §5.3 gives a premise one slot rendering one string, so
an abbreviated occurrence in the source has to be expanded to the name the slot carries — that is
`canonical_text`, and 69.1% of proofs are touched by it (`tok.canonicalised_proof_frac`). The
rewrite is only safe if two questions have the same answer for every atom it touches:

1. **is this written atom a term reference at all?** — and
2. **does the name it resolves to mean the same thing where the proof will be verified?**

`[S15]` measured what happens when either answer is wrong. Three of 200 gold proofs fail
(`eval.gold_oracle_pass1 = 0.985`, the same 197/200 as `tok.repl_clean_canonical_frac`), and the
three are one instance of each of the three mechanisms below. None is a property of the model, and
**none of the three is closed by the offsets-emitting pass `references/SOLUTIONS.md` proposed** —
one is an M4 token-set check and two are M1 defects.

## 1 · A lexer atom is not a term reference, and a tactic keyword is the cheap case

`dep_occurrences` (`scmd/tok/align.py`) matches a dep by TEXT, against `lean_atoms`, and a dep is
matched by its whole name **or by any dotted suffix**. So the dep `Finset.induction` is matched by
the bare word `induction` — and `induction` in tactic-head position is the tactic keyword, not a
term. Rewritten, `induction s using Finset.induction with` becomes
`Finset.induction s using Finset.induction with`, and an unknown tactic is a **parse** error that no
`first` combinator can catch (`T-unknown-tactic-is-a-parse-error`). That is
`IsNonarchimedean.apply_sum_le`.

**The set that already answers this is in the repo and this call site does not consult it.**
`scmd.lean.ambient.NON_IDENTIFIER_TOKENS` is 132 tokens — `AUTOMATION_TACTICS | STRUCTURAL_TACTICS |
LEAN_KEYWORDS` — and `induction` is in it. `resolve_deps` skips those tokens when it resolves;
`dep_occurrences` never asks. Measured over all 200 rows of `tests/fixtures/gold_oracle.jsonl`:
**602 occurrences, of which exactly 1 is keyword-shaped**, and it is this target's `induction`
**[m]**. So the guard is one membership test and its collateral on the fixture is zero.

The general rule, of which this is the third instance the project has paid for (case-alternative
labels after `|`, then the name half of `name := value`, now tactic heads): **a position filter
built from text will keep finding new positions.** `ident_atoms` selects on the elaborator's own
`TermInfo` nodes and is the only filter that is right by construction rather than by enumeration
(`T-infotree-full-keeps-roots` — `"full"` carries 16 `TermInfo` nodes for a one-line theorem;
`"original"` carries none, and none of the declaration roots either).

## 2 · Name resolution is a property of the ENVIRONMENT, not of the name and the scopes

This is the one worth reading twice, because every document in the repo that describes it describes
it wrongly, including the audit that found the failure.

`CategoryTheory.PreGaloisCategory.exists_lift_of_mono` lives in
`Mathlib/CategoryTheory/Galois/Full.lean`, under `namespace CategoryTheory` → `namespace
PreGaloisCategory` with `open Limits Functor`, and writes `Sigma.desc`. **Two constants end in
`Sigma.desc`:**

| name | module | what it is |
|---|---|---|
| `CategoryTheory.Limits.Sigma.desc` | `…Limits.Shapes.Products` | the **coproduct** descent — what this proof means |
| `CategoryTheory.Sigma.desc` | `…CategoryTheory.Sigma.Basic` | sigma **categories** — a different theorem |

`E-resolution-is-relative-to-the-import-closure` elaborates that exact source under the file's own
import (`Mathlib.CategoryTheory.Galois.Action`) and gets the coproduct one — type `(∐ f ⟶ P)` —
while `#check @CategoryTheory.Sigma.desc` in the same environment answers **`Unknown identifier`**.
`E-import-mathlib-offers-a-nearer-namespace-match` elaborates the *identical* source under
`import Mathlib` and the sigma-category constant exists, so Lean's own longest-namespace-prefix rule
selects it instead.

**Both elaborations are correct Lean.** The defect is that SCMD asks the question in the wrong
environment: `resolve` (`scmd/lean/deps.py`) ranks `namespace` prefixes, then `open`ed namespaces,
then root — Lean's rule, faithfully — against a name table dumped from **`import Mathlib`**
(536,783 rows). In the file, the nearer candidate does not exist and cannot win. In the dump it does.
So the extractor writes `CategoryTheory.Sigma.desc` into `deps`, `canonical_text` writes it out in
full, and the verifier — running in the target's true prefix environment, correctly — answers
``Unknown identifier `CategoryTheory.Sigma.desc` ``.

Note what this is **not**. It is not the S7b pretty-printing lesson (`T-pp-is-namespace-relative`):
the name is not unprintable, it is *wrong*. It is not "a resolved full name the declaration's own
scope will not parse back", which is what both gap ledgers say — the scope parses it back fine, the
constant just is not there. And it is not an `open`-handling bug: under `import Mathlib` the same
`open Limits` yields the same answer Lean itself gives, so the resolver's ranking is faithful.

**It is the same asymmetry S7b measured on the pretty-printer, one layer down: SCMD extracts in one
environment and verifies in another.** S7b's answer there was to print in the scope that will parse
the string back. The answer here is the same shape — **resolve against the declaration's own import
closure**, or, as the cheaper guard that would have caught it on the day, *check that every resolved
dep is nameable in the target's closure and count the ones that are not*. It bears on §3's
sufficiency guarantee rather than only on this harness: a `deps` entry the target's file cannot
mention is not a premise that file's proof could have used.

**Both landed at [S15], and the count came back 0.** `resolve` now offers each `open` target
relative to the enclosing namespace as well as at the root — `open Limits` inside `namespace
CategoryTheory` opens `CategoryTheory.Limits`, so the coproduct constant is reachable at all — with
those candidates ranked LAST, below root, and `prefer` selecting among them. The rank is measured,
not stylistic: offered in open-rank position they flipped 19 of 200 rows and broke admissibility
wherever the two sides' `prefer` differ in reach. And `build_gold` asks the live session
`#check @name` for every dep `usedConstants` does not confirm, reporting `deps_not_in_closure` per
row: **0 over the regenerated 200**.

## 2b · An `open` can make a token AMBIGUOUS, and Lean does not break the tie by scope

The subtler half of the same surface, and the one that survived every fix above.
`BoundedVariationOn.vectorMeasure_singleton` sits in a file that really does `open ENNReal`, and
**two** constants end in `sub_right_inj`:

| name | statement |
|---|---|
| `sub_right_inj` | `∀ {G} [AddGroup G] {a b c : G}, a - b = a - c ↔ b = c` |
| `ENNReal.sub_right_inj` | `∀ {a b c : ENNReal}, a ≠ ⊤ → b ≤ a → c ≤ a → (a - b = a - c ↔ b = c)` |

SCMD's resolver ranks `open` above root and picks the `ENNReal` one. Lean picks the root one — and
`E-open-ambiguity-is-resolved-by-elaboration` shows why: the probe elaborates
`open ENNReal in example (a b c : ℝ) … := by have := sub_right_inj.mp h` and it is **clean**. An
ambiguous identifier in Lean is not resolved by scope rank at all; the alternatives are elaborated
and the one that typechecks survives. Scope rank is a coin flip exactly where the token is
overloaded.

That is invisible until something REWRITES the token: the source elaborates fine, and it was the
canonicalisation to the full name that broke the gold proof (bisected occurrence by occurrence — 28
rewrites, reverted one at a time, and only this one clears it). No heuristic separates the cases —
root-preference fixes this row and breaks `Finset.lcm_dvd_iff` two rows away, where the namespace
ranking is right. So the rule is the conservative one this repo uses everywhere else: **an
occurrence whose dep M1 flagged ambiguous AND could not confirm is left as WRITTEN**, which is
elaboration-safe by construction, and counted. Priced first: 930 rewritten occurrences on the
fixture, 91 with more than one real-constant candidate, 12 that `usedConstants` does not settle.

## 3 · An infotree `ident` range is not guaranteed to be identifier-aligned

`Profinite.NobelingProof.GoodProducts.linearIndependentAux` is rejected `inadmissible` with
`outside_base: ['Profinite.NobelingProof.e']` — a name that occurs nowhere in the source, nowhere in
the canonical text, and in none of the target's 21 deps.

Stage 1 is **not** the cause, contrary to both ledgers and to the audit: `admissibility()` returns
`(True, ())` on the source and on the canonical text alike, and the verdict records
`decided_at = 'stage2'`. The offender is an atom stage 2 built from a mis-ranged node — a `TermInfo`
`ident` whose reported range is `[1044, 1045)`, one character sitting **inside** the identifier
`Profinite.NobelingProof.isClosed_proj`: the final `e` of the `Profinite` component. `resolve('e')`
under namespace `Profinite.NobelingProof.GoodProducts` then finds `Profinite.NobelingProof.e`, which
is a real def, a real premise, and not in BASE.

`ident_atoms`'s macro guard asks only that the slice contain no whitespace and lex as a single atom
whose text equals the slice. A one-character fragment satisfies both. **The missing condition is
maximality:** reject a range whose immediate neighbours are identifier characters or `.`. Checked
against the full node dump of both runs, that rule rejects exactly the five mis-ranged fragments the
canonical run produces (`'P'`, `'r'`, `'nit'`, `'N'`, `'e'`) and rejects nothing in the source run
(68 of 68 kept).

Two consequences worth carrying. The canonical text is implicated only because the rewrite makes
identifiers long enough for a mid-identifier fragment to *be* a resolvable name — the defect is in
the extractor and the rewrite merely exposes it. And **the offsets-emitting pass would be fed from
these same nodes**, so the maximality rule has to land before or with it, or the offsets artifact
ships junk rows that every later consumer re-derives as junk. `ident_atoms` also feeds
`verify.py`'s stage 2 and `fixtures.py`, so changing its guard changes `deps.jsonl` and therefore
`deps.mean_v2` and `deps.k64_coverage_v2` — it needs an `[S3]` re-measurement, not just a unit test.

## The offset convention, restated because this is where a reimplementation goes wrong

Positions from the REPL are `{line, column}` with **1-indexed lines, 0-indexed columns, counted in
CODEPOINTS** — see `infotrees`. Python strings are codepoint-indexed so the conversion is direct,
and `Atom.char_end = char_start + len(text)` counts codepoints for the same reason. A byte-indexed
implementation passes every ASCII test and misaligns on the first line containing `𝕜` or `∀`.

## What the three failures have in common, and what they cost

They are one measurement — `tok.repl_clean_canonical_frac` at S5 and `eval.gold_oracle_pass1` at
S15 are the **same 197/200** over the same fixture, the same `dep_occurrences` configuration and the
same verifier; the eval path's extra round trip through `render_proof` is separately measured exact
(`eval.oracle_render_exact_frac = 1.0`). At S5 the row is report-only and reads `pass`; at S15 it is
a `do_not_proceed_if` and stops P8. **The same number was a passing row for two days and is now the
project's blocking gate**, which is the argument for the cross-report check rather than for two
independently-maintained rows.

One configuration difference is worth closing at the same time: `scmd/data/build.py` calls
`dep_occurrences(..., used_constants=...)`, and all three oracle paths call it with neither
`used_constants` nor `term_spans`. **The oracle therefore measures a strictly weaker filter than the
corpus is built with**, so its 197/200 is a lower bound on the corpus's own rate and the two are not
comparable until the fixture carries the same inputs.
