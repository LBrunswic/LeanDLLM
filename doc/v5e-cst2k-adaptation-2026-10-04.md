# cst2k for corpus v5e: what changed from the proposal, and what the release measures (2026-10-04)

**Status: the BASE stage.** `Cst2k.base()` works end to end on the v5e-mathlibonly 4A release, and its
artifact is committed (`scmd/tok/artifacts/cst2k/`, `stage: "base"`). The merges, the fitted card
and the certification figures follow in this note's later sections, in later commits.

**What this note is.** The proposal (`doc/v5d-tokenizer-proposal-2026-09-29.md`, "the proposal")
specified cst2k for corpus_v5d. Corpus v5e changed what the tokenizer is given and what it may
write: the rulings of 2026-10-03, the provisional defaults of 2026-10-04 and the example contract
(`doc/v5e-view-design-2026-10-04.md`, "the design"). This note says, row by row, what was adopted,
what changed and why, and what is measured. Figures carry their provenance (§8); every `[m]` figure
is this repo's measurement of the release `b0e240dc…` on node1.

## 1. What changed, and why

| proposal | v5e | why |
|---|---|---|
| a reference becomes a slot pointer, a handle or `⟨c⟩` per stream (§2, §4.9) | a reference is a **hole** carrying its constant id; the view fills it at assembly (pointer, core token, index token, `⟨self⟩`; design §4) | ruling Q2 (2026-10-03): names are never served, and a view's constants are index tokens. The tokenizer never sees a name and never chooses the filler |
| handles `η` and `⟨c⟩` are read-only rows past V + K (§3.3) | index tokens and `⟨c⟩` belong to the view's id space, outside V (design §4) | the same ruling; V is exactly what the model writes |
| a declared ambient row `inferInstance` (§3.1) | no ambient row | the release declares no ambient constant (`AMBIENT.json`: `[]`); D7's core tokens replace the mechanism and live outside V. `BaseRule.ambient` keeps the row class for a database that declares one |
| `⟨self⟩` (Q7) | kept: one row, a hole filler written at assembly | design §2-§3 |
| the fit text: the v5d view's three streams (§6) | until the view exists: every `ok` row's proof and every **L0 print whose verdict is identity** (exact, alpha, alpha_univ), train split | ruling Q2 (L0 print only) and D10 (identity). The term family (the kernel statement as a `dag_backref` s-expression, design §2) does not exist yet and is **not** in the fit text (§7, O1) |
| the split: 10% of modules held out (§6) | the same, provisionally: `sha256("20261004:" + module)` | plan, Phase 5; recorded in the card (`population.split`) to be replaced by the view's own train split |
| Lean's lexer with "the declaration's own token table" (§4.4, Q9) | Lean v4.33.1's lexer, ported rule by rule (`lex.py`), over the table `scmd-probe tokens` dumped from `import Mathlib` (1,138 global tokens, 250 namespaces of scoped ones) | the plan names the dump; the per-declaration scopes come from a source-reading stand-in (`scopes.py`) until the database records them (§6) |
| within-line whitespace dropped, re-inserted by rule (§4.6, §5, Q16) | **byte-exact**: a space is a symbol, except the one space Lean's lexer needs between two identifier-like neighbours (`f x`, `fun x₀`, `at h₀`, `x ^ 2`), which is implied by the classes of the two symbols | the plan's choice (byte-exact within-line spaces). The implied space costs no token where most spaces are, and makes the decoder's spacing a function of symbol classes alone |
| layout `↵n` for widths used, wider refused (`layout_overflow`, §4.6) | `↵0`…`↵64` are rows; a wider break is `↵64` plus spaces | every width 0-64 occurs in the release `[m]`; writing a wider one with spaces keeps the round trip exact with no refusal |
| local rows `x₀…x₆₃`, `h₀…h₆₃`, `u₀…u₇` (§3.1, Q11) | `x₀…x₆₃`, `h₀…h₆₃`, and `this`; the render pass's machine locals (`x_scmdb0`, `inst_scmdb0`) by the word floor; **no `u` rows** | the database keeps each declaration's universe names as written (`u_1`, `v`, `max`), so a universe name is a syntax word (§2). Lean binds `this` under a name the source never writes at the binder, which the canonical rename does not touch |
| one hole type for constants and locals (Q21's default) | kept: in the merge view a constant and a local are both `P`; a local's filler is its index row, a constant's is a hole | a template never holds a name, so a name is always exactly one token and the syntax around it is shared |
| labels, named arguments, case tags: references or the callee's local (Q3, Q4) | **syntax words from a declared vocabulary** (D6); a word of an open class is a row when ≥ 10 fit texts use it | D6, adopted 2026-10-04. The cost is measured (§4) and is the largest refusal this tokenizer makes (§7, O2) |
| numeric projections (`h.1`) counted apart (§4.0) | a **hole**: Lean records the projection's constant at the digit (`identProj`), so it denotes like any field suffix (Q2) | the database's own occurrence record |
| string and character literals refused (Q8) | refused, and so are name and raw-string literals; any comment refuses (Article 13: the texts are comment-free) | §4.7 |

## 2. The symbols

A text becomes a sequence of symbols (`symbols.py`), each one class:

| class | key | what |
|---|---|---|
| hole | `P` | a denoting reference span (term, field suffix, leading dot, alias, a render's head), trimmed to the name: an explicit `@`, a leading `.` and a `.{u}` instantiation stay syntax |
| local | `x` + name | a local of the binder table: a span the caller marks or a name the text binds. Non-canonical ones refuse (`noncanonical_local`); index ≥ 64 refuses (`local_overflow`) |
| syntax | `s` + text | a token of the table; a character no token starts; or a WORD (an identifier-shaped lexeme the table does not hold) at a position the grammar makes syntax |
| numeral | `n` + char | one character of a numeral or a field index |
| layout | `l` + n | a line break and the next line's indentation |
| space, glue | `_`, `g` | a written space; a missing implied space (after an escaped `«name»`) |

**Words, by position** (`WORD_CLASSES`), most specific first: the database's `label`, `option` and
`auxlocal` spans; a universe level (`Type u`, `.{u}`, `Sort (max u v)`); a named argument `(α := …)`;
a structure field `{ toFun := …`; a goal tag (`case t`, `?t`, an `induction` alternative); a
tactic record's head word; inside a tactic, `only`/`says`, an `aesop` clause word, an rcases `rfl`,
a simp-set name in a simp list; and last a `notation` span, or, in a print, a scoped notation word
the root scope does not hold. Anything else refuses the text (`unresolved_identifier`): no
unresolved identifier is ever taken for a local or for syntax.

**The token table per text.** A print is lexed with the global table; a proof with the global table
plus the scoped tokens of the namespaces its declaration opens. Every scoped token that begins like
an identifier and is not one (`MDiffAt[`, `𝓝[`, `C(`, `ℝ≥0`) is on in every scope: the delaborator
prints scoped notation in a root-scope render (GAP-M2-037), and no identifier can be read as one.

## 3. The base and V

The base rule (`fit.BaseRule`, recorded in the card): closed by construction (specials, `⟨self⟩`,
space, glue, layout 0-64, the 128 canonical locals and `this`); closed classes the fit text samples
(numeral characters, tokens, tactic words, keywords, pattern words, options, simp sets: every one
used); open classes at the floor (universe names, named arguments, labels, goal tags, notation
words, machine locals: ≥ 10 fit texts). `auxlocal` names are never rows.

At the floor of 10, on the release's train split `[m]`:

| class | rows | | class | rows |
|---|---:|---|---|---:|
| specials | 8 | | tactic words | 254 |
| `⟨self⟩`, space, glue | 3 | | labels (D6) | 341 |
| layout `↵0…↵64` | 65 | | universe names | 91 |
| numeral characters | 11 | | named arguments (D6) | 54 |
| locals `x₀…x₆₃`, `h₀…h₆₃`, `this` | 129 | | options | 20 |
| machine locals (`x_scmdb0`, `inst_scmdb0`, …) | 13 | | notation words | 15 |
| tokens of the table | 818 | | goal tags | 14 |
| | | | simp sets, keywords, namespaces | 10 + 7 + 1 |
| **base** | **1,854** | | | |

Every layout width 0-64 occurs (the widest break, 64, 4,791 times: blanked comment lines);
11 numeral characters (`0`-`9` and `.`); 818 of the table's tokens.

**V = 2,560** by the pre-registered rule (2,048, or 2,560 if the base exceeds 1,536 rows), leaving
**706 merges**. The model's placeholder `V5E_V_TOK = 2048` (corpus/v5e 5394b32) is therefore wrong
for this base.

**The floor decides which side of the rule V lands on**, and it was chosen at 10 before V was
computed, from the refusal counts alone. The whole trade-off, measured on the same census
(`floors.json`; served texts refused because a word they use is not a row):

| word floor | base | V | merges | proofs refused (train / held) | prints refused (train / held) |
|---:|---:|---:|---:|---:|---:|
| 1 | 5,533 | — | — | 532 / 190 | 0 / 626 |
| 3 | 4,816 | — | — | 1,113 / 291 | 63 / 717 |
| 5 | 2,639 | — | — | 1,602 / 401 | 3,825 / 804 |
| 8 | 2,003 | 2,560 | 557 | 2,332 / 486 | 5,157 / 833 |
| **10** | **1,854** | **2,560** | **706** | **2,576 / 507** | **5,575 / 859** |
| 15 | 1,678 | 2,560 | 882 | 3,081 / 579 | 6,040 / 872 |
| 20 | 1,594 | 2,560 | 966 | 3,375 / 615 | 6,415 / 972 |
| 30 | 1,526 | 2,048 | 522 | 3,991 / 736 | 6,779 / 986 |
| 50 | 1,469 | 2,048 | 579 | 4,651 / 803 | 7,404 / 1,049 |

Below a floor of about 8 the base no longer fits even 2,560 rows (the rule has no third value). A
floor of 30 or more lands on V = 2,048 at the price of about 1,600 more refused proofs (0.9 points)
and 1,300 more refused prints. Moving the floor to reach a V would be choosing a threshold after
measuring it, so the default stays at 10 and the choice is the maintainer's (§7, O2).

## 4. Refusals

Over the texts a v5e view would serve (every `ok` proof; every L0 print with an identity verdict),
at the floor of 10 `[m]`:

| stream | served | refused while symbolising | refused by the base | kept |
|---|---:|---:|---:|---:|
| proofs | 185,361 | 1,306 | 3,083 | 180,972 (97.63%) |
| prints | 268,397 | 758 | 6,434 | 261,205 (97.32%) |

By reason:

| reason | proofs | prints | what it is |
|---|---:|---:|---|
| `noncanonical_local` | 947 | — | a binder the database's rename did not reach: `split_ifs with h` (321 of `h` alone), `generalize_proofs h'`, `induction hp : …`, `generalizing` lists. Article 4 refuses; the database owes the rename (§6) |
| `unresolved_identifier` | 344 | 623 | an identifier no reference, local or grammar position explains. Proofs: field notation on a local inside equation-compiler arms with no reference span (`(h₀.iterate x₃).comp h₀`), `‹x₁.Prime›` (GAP-M2-036's assumption type), non-renamed binders with no local record. Prints: a repeated subterm whose head carries no span (the middle `Set` of `Set x₁ → Set x₁ → Set x₁`, render c1992), `_x₀`-style binders. Each would otherwise spell a name |
| `span_misaligned` | 13 | 1 | two denoting spans on one name with different constants (`h₀.map_min` in `simp_rw`), a span starting on no name |
| `local_overflow` | 2 | 16 | a 65th local of one kind |
| `literal_unsupported` | — | 118 | a name literal (`` `rintroPat ``) in a meta-level signature |
| undeclared label (D6) | 1,610 | 6,034 | a field or alternative label under the floor; prints: structure instances `{ toFun := …, map_bot' := … }` |
| `auxlocal` | 599 | — | a `where`/`let rec` helper's name: a definition the proof makes, never a row |
| undeclared named argument | 443 | — | `(hf := …)`, `(n := 3)`: a callee's binder name under the floor |
| undeclared goal tag | 348 | — | `case`, `next`, `?tag`, `| alt` names under the floor |
| undeclared universe / notation / token / other | 142 | 400 | universe names and notation words under the floor; 139 texts use a token that only held-out texts use |

A refused PRINT is not necessarily a lost row: the view serves the term family (the kernel
statement as an s-expression, design §2) where the print family does not apply.

## 5. Lengths, round trip, parity, alignment, spelled constants

**Base lengths** (one id per symbol, a name one id), served texts kept `[m]`:

| stream | texts | p50 | p90 | p99 | max | mean |
|---|---:|---:|---:|---:|---:|---:|
| statements (`stmt` prints: targets, theorem slots) | 149,150 | 76 | 150 | 270 | 952 | 87.4 |
| signatures (`sig` prints: other slots) | 118,489 | 57 | 136 | 281 | 931 | 70.2 |
| proofs | 184,055 | 15 | 97 | 446 | 4,746 | 43.0 |

**Symbol round trip** `[m]`: `render(symbolise(x)) == x` byte for byte on **every** text that
symbolises, 359,329 prints (all levels) and 184,055 proofs: 0 failures.

(The merge-stage figures, the id round trip, pure/HF parity, span alignment and the spelled-constant
count follow with the fit.)

## 6. What the view builder must provide

The view calls `Cst2k.base()` now and `Cst2k.load()` after the fit, with, per text:

1. **Reference spans** with kinds, as `scmd.data.view.source` classifies them (`occurrence_kind`):
   denoting ones become holes; `label`/`option`/`notation`/`auxlocal` ones are read as positions.
2. **The binder table**: for a print its `locals` spans; for a proof the `local` records and `fvar`
   occurrences mapped into the proof, plus the names the statement binds (its print's locals) and
   the rename's pairs. `tools/measure/cst2k_release.py: proof_inputs` is the reference.
3. **A proof's tactic records** `(start, end, kind)`, through `proof_records_of(t, ("tactic",))`.
4. **A proof's open scopes**: the namespaces its declaration opens. Today `scopes.active_namespaces`
   reads them off the module's source (a stand-in, comments blanked first); the database should
   record them per declaration, as Lean knew them.
5. **`kind="print"` or `kind="proof"`** (`Cst2k.symbolise`).

At assembly the view writes each hole (`ids[p] == HOLE_ID`, `holes = [(p, const_id)]`) as a pointer,
a core token, an index token or `⟨self⟩` (`tok.self_id`), and decodes with `tok.decode(ids, filled)`
where `filled` names every name slot (`tok.name_slots(ids)`).

What the view does not have yet, and the tokenizer needs:
- **the vendored reader at scmdb/5.** The pinned one (scmd-bench 3fe533f) lists formats up to
  scmdb/4, and `ScmdbTextLayer` refuses anything but scmdb/4. Its text-layer code is byte-identical
  to v5e/builder's (45a8084…4b5e7cf), so `cst2k_release.py` admits scmdb/5 for the text layer
  alone, and says so in the card; the view must re-vendor (`SCMDB_READER.json`) before it reads 4A
  or Phase B;
- **its train split**, to replace the provisional module split (§1) as the fit population;
- **the term family's s-expressions** for the targets and slots whose print is not served (O1).

## 7. Open questions

| # | question | state | closes by |
|---|---|---|---|
| O1 | The term family (s-expression targets and slots, design §2) is not in the fit text, because it does not exist yet. Its symbols (`(`, `)`, `%colon`, binder names, `dag_backref` markers) may need rows the print family never uses | open | the view's term family, then a re-census; V may move |
| O2 | The word floor for D6's open classes sets the base and so V (§3): 10 gives 1,854 rows and V = 2,560; ≥ 30 gives V = 2,048 and refuses ~1,600 more proofs. Resolved field labels could instead be references (the proposal's Q3 default), which removes the largest refusal (1,610 proofs, 6,034 prints) but conflicts with D6 | **maintainer** | a ruling on the floor (or on labels as references) |
| O3 | `where`/`let rec` helper names (599 proofs) are refused: they name a definition the proof makes. A rename to canonical helper rows would keep them | open | the database's rename, or a ruling |
| O4 | Universe names stay as written (91 rows: `u_1`, `v`, `u₁`, `max`). D10's canonical universe names would collapse the class to the proposal's `u₀…u₇` | open | Phase B's canonical universe names |
| O5 | Locals the rename missed (947 proofs, `noncanonical_local`) | database | Phase B's rename of `split_ifs with`, `generalize_proofs`, `induction h :` binders |
| O6 | The token table is `import Mathlib`'s, not each module's: a token a module cannot see can still win a longest match. Measured impact: none observed (every text round-trips and no reference span is cut by a token) | measured, low | a per-module table, if a defect appears |
| Q9 | Scoped notation (the proposal's Q9) | **closed** | per-declaration scopes (`scopes.py`) plus the notation fronts; 0 `CHAR` lexemes outside refused texts would be the measure (reported with the fit) |
| Q8 | Literals | **closed** | refused: 118 prints, 0 proofs |
| Q11 | Local caps | **closed** | 64/64; 18 texts overflow |
| Q12 | Layout | **closed** | all 65 widths 0-64 are rows; wider breaks are written with spaces, never refused |
| Q16 | Canonical spacing | **closed** by the byte-exact choice | spaces are symbols; the one space the lexer needs between identifier-like neighbours is implied |

## 8. Provenance

All on node1, 2026-10-04, from this branch's working tree, capped
(`systemd-run --user --scope -p MemoryMax=16G nice -n 10 ionice -c2 -n7`, 8 workers):

```bash
PY=(env PYTHONNOUSERSITE=1 ~/miniconda3/envs/scmd/bin/python)
DB=/data/scmd/scratch/v5e/ml/release          # v5e-mathlibonly 4A, database_id b0e240dc…
TOK=/data/scmd/scratch/v5e/tokens/tokens-mathlib.json   # sha256 357583ac…, Lean 819816b2
"${PY[@]}" tools/measure/cst2k_release.py census --db $DB --tokens $TOK \
    --out /data/scmd/tok/cst2k_v1/census --workers 8 --texts           # ~3 min
"${PY[@]}" tools/measure/cst2k_release.py floors --census /data/scmd/tok/cst2k_v1/census \
    --floors 1 2 3 5 8 10 15 20 30 50
"${PY[@]}" tools/measure/cst2k_release.py base --census /data/scmd/tok/cst2k_v1/census \
    --db $DB --tokens $TOK --out scmd/tok/artifacts/cst2k --word-floor 10
```

Evidence: `/data/scmd/tok/cst2k_v1/census/` with `SHA256SUMS` (`census.json` 43cb9e3c…,
`floors.json` 7b701b90…, `texts.jsonl` 401a864f…). The base artifact's `tokenizer_id` is
`8db6c76ecf691530…` (`CARD.json`), re-derived at every load.
