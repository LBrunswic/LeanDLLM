# X-064 M2b: R1 on trees that never came from text, and whether `paren` must be a node kind

*2026-10-12. Plan item X-064 (the proof-tree axis), measurement M2b. Analysis only: no `config/gates.toml`
threshold or `[m]` figure is touched, and nothing here is a gate.*

## What was asked

The maintainer's rule **R1** says that tree → printed text → re-parsed tree is the identity under
`Syntax.structEq`, which ignores `SourceInfo`. Printer v2 (scmd-bench-tree `7121862`,
`ScmdOracle/Print.lean`) gives R1 = R2 = 1.0 on all 186,012 parsed gold trees of v5e
(`doc/tree-fullcorpus-r1r2-2026-10-11.md`).

A model that generates trees will build trees the parser never produced. This study measures R1 on
mutants of gold trees. It also answers the paren question: **can `paren` leave the model's
vocabulary, with Lean's parenthesizer restoring it?**

## How

All the code is unpushed: the Lean mutate mode and the request maker live on scmd-bench-tree
`exp/proof-syntax-mut`, and the reducer lives on this branch.

- **The Lean mode.** `"mode": "mutate"` lives in `lean/scmd-oracle/ScmdOracle/Mutate.lean`, with a
  docs section in `docs/proof-syntax.md`. It parses the gold proof in its declaration's scope: the
  module's environment just before the declaration, plus its namespace and `open`s. It parses only
  and elaborates nothing, and the statement is replaced by `: True`. It then derives seeded mutants of
  the tree **in Lean**:
  - `swap`: two sibling subtrees of one parser category are exchanged.
  - `graft`: a `term`/`tactic` subtree is replaced by one of the same category from another gold
    proof of the same module. There are two donors per tree: 3,978 come from the same module and 22
    from other modules, and 3,994 of them parse.
  - `list_drop` / `list_dup`: an element of a `sepBy`/`many` list (≥ 2 items, or a tactic sequence) is
    dropped or duplicated, keeping the separators consistent.
  - `strip_*`: a wrapper is removed everywhere, and the mutant is compared modulo the same strip.
    The wrappers are `paren` (to its term), `hyg` (`hygienicLParen` → `(`, every `hygieneInfo` node),
    `optcfg` (every empty `optConfig`), `null` (every empty `null` node), and `all` of them together.
  - `id`: no mutation, as the control.
- **The two paths.** Every mutant is printed and re-parsed twice:
  1. printer v2 alone, which gives `R1`;
  2. Lean's parenthesizer (`PrettyPrinter.parenthesize`, the root kind's), then two repairs of its
     OUTPUT, then printer v2. If that print does not come back, the guards below run and the result
     is printed and checked again. This path gives `R1 with parenthesizer`. It is measured against
     the tree actually printed, which differs from the mutant only by parens.
- **The population.** `scmdb/syntax_probe.py make-mutants` drew 2,000 gold trees with
  `random.Random(20261012)` from the 186,012 `ok` rows, stratified into thirds by node count (cut at
  21 and 50 nodes; 667/667/666). The trees span 1,494 modules. Requests:
  `/data/scmd/data/x064/m2b/req/mutants.jsonl` (+ `.meta.json`).
- **The run.** `syntax_shard run`, 16 jobs on ws-rtx5080-bottom (`~/x064`, spec `~/x064/spec-mut.toml`).
  Each full pass took 287 s. The smokes, the debugging and the Lean-tier tests ran on node1 CPUs 16-31
  in `scmdtree.slice`, ≤ 6 jobs, from `~/ssd-scmd`.
- **The outputs.** Raw per-module outputs are in `/data/scmd/data/x064/m2b/v1/` … `v7/`, one directory per printer-path
  revision on the same requests. The reducer
  is `tools/measure/tree_mutants.py`. **Headline: `/data/scmd/data/x064/m2_mutants.json` (run v7).**
  The earlier reductions are `/data/scmd/data/x064/m2b/m2_mutants.v<k>.json`.

## Headline (v7, `/data/scmd/data/x064/m2_mutants.json`)

| type | n | R1, printer alone | parse fails | R1, Lean parenthesizer (v1) | R1, + repairs, no guards | **R1, final** | final parse fails |
|---|---|---|---|---|---|---|---|
| `id` (control) | 2,000 | **1.000000** | 0 | 1.000000 | 1.000000 | **1.000000** | 0 |
| `swap` | 2,380 | 0.955882 | 0.002101 | 0.981092 | 0.984874 | **0.996218** | 0 |
| `graft` | 6,178 | 0.857235 | 0.036096 | 0.981871 | 0.982357 | **0.994497** | 0.000971 |
| `list_drop` | 2,368 | 0.999155 | 0 | 0.999155 | 0.999155 | **0.999155** | 0 |
| `list_dup` | 2,418 | 0.996691 | 0 | 0.999173 | 0.999173 | **1.000000** | 0 |
| `strip_paren` | 718 | 0.013928 | 0.161560 | 0.986072 | 0.986072 | **0.998607** | 0 |
| `strip_hyg` | 754 | 0.025199 | 0 (print error 0.417772) | 0.025199 | 0.025199 | 0.025199 | 0 |
| `strip_optcfg` | 1,026 | 0 | 0 | 0 | 0 | 0 | 0 |
| `strip_null` | 2,000 | 0 (print error 1.0) | — | 0 | 0 | 0 | — |
| `strip_all` | 2,000 | 0 (print error 1.0) | — | 0 | 0 | 0 | — |

Notes on the table:

- **What `n` counts.** A `strip_*` count is the number of trees holding that wrapper; the rest are not
  applicable (for `strip_paren`, 1,282 trees). The control's R1 = 1.0 on both paths shows that the
  parse-only path reproduces printer v2's R1 on gold. Separately, the 6-module gold smoke below shows
  that this branch's syntax mode is byte-identical to `7121862`.
- **The "Lean parenthesizer (v1)" column** comes from run v1 on the same mutants, with the same seeds
  (`m2b/m2_mutants.v1.json`). It used Lean's parenthesizer plus only one repair, the `hygieneInfo`
  form. That repair is needed for `structEq` at all: the parenthesizer builds `(…)` with an
  unhygienic quotation, whose `hygieneInfo` carries a `_hyg` name the parser never produces.
- **By category.** `swap` scores R1 0.878613 on terms and 0.988415 on tactics, and 0.989884 / 1.0 with
  the parenthesizer. `graft` scores 0.820831 on terms and 0.988798 on tactics, and 0.993387 / 0.998506
  with the parenthesizer. The strata show no trend.
- **Sites excluded as ungrammatical.** `graft` with the parenthesizer reaches 0.997079 (6,144/6,162)
  without its 16 ungrammatical sites, and `swap` reaches 1.0 (2,371/2,371) without its 9. These are
  sites the generator should not have used:
  - below a `choice` node, whose alternatives must cover ONE text;
  - a donor subtree taken from one alternative of a choice;
  - a `_` that is a binder name, a `binderIdent` whose node kind is a term's.

### What fails without the parenthesizer, and why that is not the printer

Most mutants that fail on printer v2 alone are **trees the parser cannot produce**. Lean's parenthesizer
changes such a mutant, which is to say it would add a paren. That happens for:

- `swap`: 101 of 2,380 (0.042437);
- `graft`: 807 of 6,178 (0.130625);
- `list_dup`: 19 of 2,418;
- `id`: 6 of 2,000. The parenthesizer is not idempotent on parsed trees: it adds redundant parens to
  six gold trees, which still come back.

R1 alone holds on 0.985081 of swaps and 0.980451 of grafts that the parenthesizer leaves unchanged.

The largest strict-path classes, with examples in the JSON (`failure_categories`, 10 each):

- **`mismatch [tree needs parens]`**: swap 67, graft 575, strip_paren 590.
  Example `mut:422558`: `SetLike.coe_injective <| Set.image_image _ _ subset_adjoin x₀ h₀`, where the
  grafted application needed parens as an argument.
- **`parse_error [tree needs parens]: unexpected token 'by'`**: graft 88 + 25 + 18 + 11. A `by` block
  was grafted where an argument goes, as in `exact h₀ _ _ by rw [...] (h₃ h₂.2)` (`mut:349783`).
- **`letPatDecl` vs `letIdDecl`**: swap 13. A swap put an application in a `let` pattern, and
  `let f a b := v` re-parses as a function definition (`mut:260395`).
- **A tactic block absorbing what follows**: swap 8, list_dup 2. Examples are `· simp; t`,
  `conv_lhs => rw [..]; rfl` and a duplicated `classical`, whose block is printed at its own column
  (`mut:336086`).

## The printer-path fixes (both numbers kept)

Every v1 failure class on the parenthesizer path was inspected through its examples (`"debug": true`). Where the mutant was grammatical and a text that
parses back to it exists, the failure is the print pipeline's, and it was fixed. All the fixes are in
`Mutate.lean`, **after** the parenthesizer. **`Print.lean` (printer v2) is unchanged.**

1. **`normTacParen`.** Lean's tactic parenthesizer builds `(t)` with `` `(tactic|($t)) ``, which splices
   `t` where the grammar has a `tacticSeq`. The formatter then prints **nothing** for the whole
   sequence, silently (`:= by`). Fix: put the body back in `tacticSeq (tacticSeq1Indented [t])`.
   Fired on 9 swaps and 3 grafts.
2. **Guards.** They run **only when the parenthesized tree did not come back**: none fired on the 2,000
   `id` trees, and they fired on 29 swaps, 80 grafts and 9 strip_paren mutants. Each one parenthesizes:
   1. a `by` block that ends a child and is followed in the same node by a token its tactic block
      would take or refuse (`by simp <| x`, `(by simp).f`, `by simp;` in a sequence);
   2. the head `L` of a projection `L.F` whose field is an identifier and whose `L` ends in an
      identifier, `_`, `..` or an identifier-like notation token. The lexer reads `h.e`, `_.f`,
      `x.a.b`, `ℂ.f` and `f ...g` as one token, and the parenthesizer only reasons about precedence;
   3. a `let`/`have` pattern that is an application or an identifier;
   4. a tactic-sequence item whose block would absorb the items after it: before `;`, any block
      (`(· simp); t`); before a line break, a block printed at the item's own column (`classical`);
   5. a tactic whose right spine ends in a block, before a combinator (`(· simp) <;> t`).
3. **Parenthesizer failure.** When the parenthesizer throws (`uncaught backtrack exception`), the mutant
   goes to the guards unparenthesized.

The effect, all on identical mutants:

| type | v1 (Lean parenthesizer + hygieneInfo form) | v7 (+ repairs and guards) |
|---|---|---|
| `swap` | 0.981092 | 0.996218 |
| `graft` | 0.981871 | 0.994497 |
| `list_dup` | 0.999173 | 1.000000 |
| `strip_paren` | 0.986072 | 0.998607 |

Each revision ran on the same 2,000 requests. Below, R1 with the parenthesizer is given for
swap / graft / list_dup / strip_paren; `m2b/m2_mutants.v<k>.json` has the full figures.

| run | change | swap | graft | list_dup | strip_paren |
|---|---|---|---|---|---|
| v1 | Lean's parenthesizer + `hygieneInfo` form | 0.981092 | 0.981871 | 0.999173 | 0.986072 |
| v2 | + `normTacParen`, guards 1–3 applied always | 0.9929 | 0.9924 | 0.9996 | 0.9861 |
| v3 | guards only as a verified fallback (none fire on gold) | 0.9929 | 0.9924 | 0.9996 | 0.9861 |
| v4 | + guard 4, guards for `strip_paren`, the ungrammatical-site flags | 0.9958 | 0.9935 | 1.0000 | 0.9944 |
| v5 | + guard 5, guard 2 on notation tokens, parenthesizer-failure fallback | 0.9962 | 0.9945 | 1.0000 | 0.9944 |
| v6 | binder-hole flag widened (classification only) | 0.9962 | 0.9945 | 1.0000 | 0.9944 |
| v7 | guard 2 on `..`; exact-gold and cdot-scope fields | 0.996218 | 0.994497 | 1.000000 | 0.998607 |

**Gold re-check (R1/R2 on this branch's binary).** The 6-module smoke (`full-v2/req/smoke.modules.txt`,
429 rows, run on bottom; `/data/scmd/data/x064/m2b/gold-smoke6/`) gives R2 429/429 and R1 429/429.
`status`, `printed`, `rt_status`, `rt_syntax_equal` and `syntax` are **identical, row for row**, to
`7121862`'s full-v2 output (`full-v2/laptop/full-stripon/`).

### What still fails with the parenthesizer (v7)

Out of 6,162 grammatical grafts, 18 still fail. None of these classes was fixed:

- **The parenthesizer throws (`uncaught backtrack exception`), 9.** The two inspected are grafts into the
  binder part of a structure-instance field (`{ f _ := … }`). The binder-hole rule does not catch them,
  so they are probably ungrammatical sites rather than printer failures.
- **`let` body layout, 3** (`expected ';' or line break`). In a `let` inside a term
  (`⟨let ⟨a, b⟩ := e⏎ body, …⟩`), the formatter puts the body one column right of `let`. The value's
  application then takes the body as an argument. A text exists; the formatter's layout does not
  produce it.
- **`rcases`-pattern parse errors, 2.** One is a pattern absorbing the next induction alternative's
  `|` (`… with (rfl | h₀)⏎| cons …`); the other is `-[`.
- **One each:** a `Std` `…` range notation the parenthesizer does not parenthesize, `using`,
  `letPatDecl`, and a block absorbed in a sequence.

`list_drop`'s two failures are a `{x}` choice and `letIdDecl`/`letPatDecl`. `strip_paren`'s one failure is
a `..` ellipsis ending a `fun` argument, which re-attaches once the paren is gone (`mut:265777`).

## The paren verdict

> **Drop `paren` from the model's vocabulary as a grouping node, with one exception: the paren that
> scopes a cdot function (`(· + 1)`). That paren must stay a node kind (or a distinct `cdot-scope`
> node). The other wrappers (`hygieneInfo`, empty `optConfig`, empty `null` nodes) cannot be dropped
> and restored by the parenthesizer at all.**

The numbers behind it (`paren` in `m2_mutants.json`):

- **Without the parenthesizer, a paren-free tree does not round-trip.** R1 modulo paren is **0.013928**
  (10/718); the print fails to parse in 0.161560 of trees and re-parses wrongly in the rest. This
  holds across all three strata (0.050847 / 0.010870 / 0.010526).
- **With Lean's parenthesizer the tree comes back.** R1 modulo paren is **0.986072** (708/718) with
  Lean's parenthesizer and the `hygieneInfo` form (v1), and **0.998607** (717/718) with this branch's
  print pipeline (v7). The one failure is a `..` ellipsis ending a `fun` argument.
- **The cdot-scope exception.** A paren whose term holds a free `·` is the scope of a cdot function,
  and dropping it changes what the tree means. **A comparison modulo paren cannot see this**, which is
  why the scope was measured separately:
  - **22** of the 718 sampled paren-bearing trees hold such a paren, and all 22 pass R1 modulo paren;
  - in **7 of the 22 (0.318)**, the re-parse does NOT have the scope back
    (`cdot_scopes_all_restored` 15/22). Examples: `(·.map _)` → `·.map _` (`mut:452509`), and
    the re-parse `have : log ‖· + x₀‖ = log ‖· - -x₀‖`, where both scopes are lost (`mut:747736`).

  Corpus-wide, over the 186,012 gold trees of the full-v2 syntax run:
  - **66,407 trees (0.357004)** hold a `paren`, 230,590 parens in all;
  - **2,052 trees (0.011032)** hold a cdot-scoping paren, 2,655 of them, which is 0.011514 of all
    parens.
- **The parenthesizer does not put back the gold's own parens.** The re-parse equals the GOLD tree,
  every paren where the source had one, for 634 of 718 trees (0.883008). The other 84 have parens the
  parenthesizer does not need: redundant human parens, or scopes. This is why the identity has to be
  stated modulo paren.
- **The other wrappers.** These are not precedence and have no parenthesizer. Removing them leaves a
  node of the wrong arity for its kind:
  - `hygieneInfo` (754 trees): the formatter throws on 0.417772 and **silently prints nothing for the
    enclosing tactic block** (`:= by`) on most of the rest. R1 is 0.025199 on both paths.
  - Empty `optConfig` (1,026 trees): R1 is **0**. 1,022 of the failures are silent truncations of the
    tactic block (`mpr h₁ := by`). This is the dangerous case: no error is raised.
  - Empty `null` nodes (all 2,000 trees; 24,529 removed): the formatter throws on every tree.

  Restoring them needs a grammar-directed re-inflation keyed by node kind, which a parenthesizer is
  not. So they stay in the representation, or the model's tree format must carry each kind's full
  arity.

## Caveats

- **Grammar-respecting is a node-kind rule**: same parser category, so `term ↔ term` and
  `tactic ↔ tactic`. Four kinds of site break it, and they are reported apart rather than silently
  dropped (`ungrammatical_sites` per type):
  - a `hole` used as a binder name;
  - a `choice` node;
  - a parser that uses a category parser directly;
  - a list detector that cannot tell `optional(a >> b)` from a two-item list. It is restricted to
    `,`/`;`/`<;>`/line-break separators.
- **Type-correctness of mutants was not asked for and was not measured.** R1 here is parse-level only.
- **The `: True` statement.** Re-parsing uses `: True` in place of the statement. The proof's parse does
  not read the statement, and the `id` control agrees with printer v2's elaborated R1 = 1.0.
- **Seeds.** Mutant choice is Lean's `mkStdGen` seeded per request (`seed` in the request).
  Re-running a request reproduces its mutants, and the lean-tier test checks this.

## Reproduce

    # requests (no Lean): scmd-bench-tree-mut
    python3 -m scmdb.syntax_probe make-mutants ~/ssd-scmd/scratch/v5e/ml/release-b5 \
        --shapes-dir /data/scmd/data/x064/full-v2/laptop/full-stripon --out /data/scmd/data/x064/m2b/req/mutants.jsonl
    # run (bottom, ~5 min at 16 jobs)
    python3 -m scmdb.syntax_shard run ~/x064/spec-mut.toml --requests ~/x064/m2b/req/mutants.jsonl \
        --modules-file ~/x064/m2b/req/all.modules.txt --out-dir ~/x064/m2b/v7 --jobs 16 --allowed-cpus 0-23 \
        --slice scmdx064.slice --slice-cap-gb 40 --cap-gb 8 --heavy-cap-gb 16 --reserve-gb 8
    # reduce (this repo)
    python tools/measure/tree_mutants.py --dirs /data/scmd/data/x064/m2b/v7 \
        --requests /data/scmd/data/x064/m2b/req/mutants.jsonl --out /data/scmd/data/x064/m2_mutants.json \
        --label "v7 (final)" --corpus-dir /data/scmd/data/x064/full-v2/laptop/full-stripon \
        --compare v1=/data/scmd/data/x064/m2b/m2_mutants.v1.json

A single tree's mutants can be inspected by adding `"debug": true` to its request. This adds the
mutant's tree, Lean's unrepaired format, the re-parse, and the parenthesized and guarded trees.
