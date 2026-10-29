# cst2k for corpus v5e: what changed from the proposal, and what the 4A release measures (2026-10-04)

**Status on 2026-10-05 (§9, §10 supersede the 4A figures below for everything they cover).** O1 is
closed: cst2k has a term-family entry (`scmd/tok/cst/term.py`). The base was re-censused on the Phase
B release, build 5 (`0b031c70…`), over print, proof AND term texts, on the view's own split. It is
1,908 rows, so **V stays 2,560** by the pre-registered rule (652 merges). The merges are fit on the
view's train-split fit text, print and term family (§10).

**Status on 2026-10-04.**
- **The base stage is committed** (`scmd/tok/artifacts/cst2k/`, card `stage: "base"`). The view can
  build on `Cst2k.base()` now (`build --stage symbols`).
- **The merges wait for the view's train-split symbol streams**, as the plan has it. To make the
  certification gates work before then, the fit was run once on a PROVISIONAL fit text: the 4A
  release's served texts on a provisional module split. That fit lives in the evidence directory
  (`/data/scmd/tok/cst2k_v1/fit_provisional/`), not in the tree. The six CPU-checkable gates
  **pass on it, over every text of the release** (§5).
- **The Phase B database** will need the census, the base, the fit and the measurement re-run
  (§8 gives the commands). The base, and so possibly V, will move with it.

**What this note is.** The proposal (`doc/v5d-tokenizer-proposal-2026-09-29.md`) specified cst2k
for corpus_v5d. Corpus v5e changed two things: what the tokenizer is given, and what it may write.
The sources of those changes are:
- the rulings of 2026-10-03;
- the provisional defaults of 2026-10-04;
- the example contract (`doc/v5e-view-design-2026-10-04.md`, "the design").

This note says what was adopted, what changed and why, and what is measured. Every figure is this
repo's measurement `[m]` of the release `b0e240dc…` on node1, with provenance in §8.

## 1. What changed, and why

| proposal | v5e | why |
|---|---|---|
| a reference becomes a slot pointer, a handle or `⟨c⟩`, per stream (§2, §4.9) | a reference is a **hole** carrying its constant id; the view fills it at assembly with a pointer, a core token, an index token or `⟨self⟩` (design §4) | ruling Q2 (2026-10-03): names are never served. The tokenizer never sees a name, and never chooses the filler |
| handles `η` and `⟨c⟩` are read-only rows past V + K (§3.3) | index tokens and `⟨c⟩` belong to the view's id space, outside V (design §4) | the same ruling. V is exactly what the model writes |
| one declared ambient row, `inferInstance` (§3.1) | no ambient row | the release declares none (`AMBIENT.json` is `[]`). D7's core tokens replace the mechanism, and they live outside V. `BaseRule.ambient` keeps the class for a database that does declare one |
| `⟨self⟩` (Q7) | kept: one row, a hole filler written at assembly | design §2-§3 |
| the fit text is the v5d view's three streams (§6) | until the view exists, the fit text is every `ok` row's proof and every **L0 print whose verdict is identity** (exact, alpha, alpha_univ), on the train split | ruling Q2 (L0 print only) and D10 (identity). The term family's s-expressions do not exist yet (§7, O1) |
| the split holds out 10% of modules (§6) | the same, provisionally: `sha256("20261004:" + module)` | plan, Phase 5. Recorded in the card, to be replaced by the view's train split |
| Lean's lexer with "the declaration's own token table" (§4.4, Q9) | Lean v4.33.1's lexer, ported rule by rule (`lex.py`). The table is `scmd-probe tokens`' dump of `import Mathlib`: 1,138 global tokens and 250 namespaces of scoped ones | the plan names the dump. Per-declaration scopes come from a source-reading stand-in (`scopes.py`) until the database records them (§6) |
| within-line whitespace dropped and re-inserted by rule (§4.6, §5, Q16) | **byte-exact**: a space is a symbol, except the one space Lean's lexer needs between two identifier-like neighbours (`f x`, `fun x₀`, `at h₀`, `x ^ 2`), which the classes of the two symbols imply | the plan's choice. The implied space costs no token where most spaces are, and the decoder's spacing is a function of symbol classes alone |
| layout `↵n` for the widths used; a wider one refused (`layout_overflow`) | `↵0`…`↵64` are rows; a wider break is `↵64` plus spaces | every width 0-64 occurs in the release `[m]`. Writing a wider break with spaces keeps the round trip exact, with no refusal |
| local rows `x₀…x₆₃`, `h₀…h₆₃`, `u₀…u₇` (§3.1, Q11) | `x₀…x₆₃`, `h₀…h₆₃` and `this`; the render pass's machine locals by the word floor; **no `u` rows** | the 4A release keeps universe names as written (`u_1`, `v`, `max`), so they are syntax words (§2, O4). Lean binds `this` under a name no binder writes, so the rename never touches it |
| one hole type for constants and locals (Q21's default) | kept. In the merge view a constant and a local are both `P`; a local's filler is its index row, a constant's is a hole | a template never holds a name, so a name always costs exactly one token |
| labels, named arguments, case tags: references or the callee's local (Q3, Q4) | **syntax words from a declared vocabulary** (D6). A word of an open class is a row when at least 10 fit texts use it | D6, adopted 2026-10-04. It is the largest refusal this tokenizer makes (§4, O2) |
| numeric projections (`h.1`) counted apart (§4.0) | a **hole**: Lean records the projection's constant at the digit (`identProj`) | the database's own occurrence record |
| string and character literals refused (Q8) | refused, and so are name and raw-string literals. Any comment refuses (Article 13: the texts are comment-free) | §4.7 |
| T2L's split: adjacent names and line breaks isolated (TT:26-31) | the same, and also **`;` and `<;>` isolated, and every piece ends after `by`** (`:= by` stays one token) | span alignment: plain T2L gave 0.978 on a sample, against the gate's 0.995. 58% of the misses were a token holding `by` and the tactic after it; 34% held `;` and a neighbour. With the two rules the full release gives 0.99720 (§5) |
| spelled constants read by Article 1(c)'s resolver (gate 3) | the same resolver, with each hit attributed to the symbol it lands on. Hits on a **token of Lean's table**, a tactic name at a tactic head, a canonical local, and D2/D6's declared vocabulary are reported but not counted | Article 1(c)'s lexer has no token table. It reads `[X]` (Polynomial's notation token) as the name `X`, and a scoped notation `I` in a root-scope print as the constant `I`. Neither is a name in Lean's reading |
| — | a `where`/`let rec` helper's name is never encoded, even where the same string is a row of another class | it names a definition the proof makes (§7, O3) |

## 2. The symbols

A text becomes a sequence of symbols (`symbols.py`). Each symbol is one of these classes:

| class | key | what |
|---|---|---|
| hole | `P` | a denoting reference span (a term, a field suffix, a leading dot, an alias, a render's head), trimmed to the name. An explicit `@`, a leading `.` and a `.{u}` instantiation stay syntax |
| local | `x` + name | a local of the binder table: a span the caller marks, or a name the text binds. A non-canonical one refuses (`noncanonical_local`); an index of 64 or more refuses (`local_overflow`) |
| syntax | `s` + text | a token of the table, a character no token starts, or a WORD (an identifier-shaped lexeme the table does not hold) at a position the grammar makes syntax |
| numeral | `n` + char | one character of a numeral or a field index |
| layout | `l` + n | a line break, and the next line's indentation |
| space, glue | `_`, `g` | a written space; a missing implied space (after an escaped `«name»`) |

**Words, by position** (`WORD_CLASSES`), most specific first:
- the database's own spans: `label`, `option` and `auxlocal`;
- a universe level (`Type u`, `.{u}`, `Sort (max u v)`);
- a named argument `(α := …)`, or a discharger's tactic (`(disch := positivity)`);
- a structure field (`{ toFun := …`);
- a goal tag: `case t`, `?t`, `with | t`, an `induction` alternative;
- a tactic record's head word, or the word after `by`, `;` or `<;>` in a print's auto-parameter;
- inside a tactic: `only`/`says`, an `aesop` clause word, a `grind` modifier, an rcases `rfl`, a
  simp-set name in a simp list;
- `open … in` namespaces, and `+opt` configuration items;
- last, a `notation` span, or, in a print, a scoped notation word that the root scope does not hold.

Anything else refuses the text (`unresolved_identifier`). No unresolved identifier is ever taken
for a local or for syntax.

**The token table per text.**
- A print is lexed with the global table.
- A proof is lexed with the global table plus the scoped tokens of the namespaces its declaration
  opens.
- Every scoped token that begins like an identifier and is not one (`MDiffAt[`, `𝓝[`, `C(`, `ℝ≥0`)
  is on in every scope. The delaborator prints scoped notation in a root-scope render
  (GAP-M2-037), and no identifier can be read as one of these tokens.

## 3. The base and V

The base rule (`fit.BaseRule`, recorded in the card) has three parts:
- **closed by construction:** the specials, `⟨self⟩`, the space and the glue, layout 0-64, the 128
  canonical locals and `this`;
- **closed classes the fit text samples, every one used:** numeral characters, tokens, tactic
  words, keywords, pattern words and options;
- **open classes, at the floor of 10 fit texts:** universe names, named arguments, labels, goal
  tags, notation words, namespaces, simp sets and machine locals.

`auxlocal` names are never rows.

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
| | | | keywords, simp sets, namespaces | 7 + 2 + 1 |
| **base** | **1,846** | | | |

Every layout width from 0 to 64 occurs; the widest break, 64, occurs 4,791 times (blanked comment
lines). The 11 numeral characters are `0`-`9` and `.`. The base uses 818 of the table's tokens.

**V = 2,560** by the pre-registered rule (2,048, or 2,560 if the base exceeds 1,536 rows), leaving
**714 merges**. The model's placeholder `V5E_V_TOK = 2048` (corpus/v5e 5394b32) is therefore wrong
for this base.

**The floor decides which side of the rule V lands on.** It was chosen at 10 from the refusal
counts alone, before V was computed. The whole trade-off, measured on the same census
(`floors.json`), counts the served texts refused because a word they use is not a row:

| word floor | base | V | merges | proofs refused (train / held) | prints refused (train / held) |
|---:|---:|---:|---:|---:|---:|
| 1 | 5,533 | — | — | 532 / 190 | 0 / 626 |
| 3 | 4,814 | — | — | 1,116 / 291 | 63 / 717 |
| 5 | 2,634 | — | — | 1,612 / 401 | 3,825 / 804 |
| 8 | 1,996 | 2,560 | 564 | 2,351 / 487 | 5,157 / 833 |
| **10** | **1,846** | **2,560** | **714** | **2,604 / 508** | **5,575 / 859** |
| 15 | 1,670 | 2,560 | 890 | 3,109 / 580 | 6,040 / 872 |
| 20 | 1,585 | 2,560 | 975 | 3,427 / 616 | 6,415 / 972 |
| 30 | 1,517 | 2,048 | 531 | 4,043 / 737 | 6,779 / 986 |
| 50 | 1,460 | 2,048 | 588 | 4,703 / 804 | 7,404 / 1,049 |

- Below a floor of about 8, the base no longer fits even 2,560 rows; the rule has no third value.
- A floor of 30 or more lands on V = 2,048. It costs about 1,670 more refused proofs (0.9 points)
  and 1,330 more refused prints.
- Moving the floor to reach a V would be choosing a threshold after measuring it. So the default
  stays at 10, and the choice is the maintainer's (§7, O2).

## 4. Refusals

This table covers the texts a v5e view would serve: every `ok` proof, and every L0 print with an
identity verdict. It uses the floor of 10 and the encoder's own decision `[m]`:

| stream | served | refused while symbolising | refused by the base | kept |
|---|---:|---:|---:|---:|
| proofs | 185,361 | 1,306 | 3,117 | 180,938 (97.61%) |
| prints | 268,397 | 758 | 6,434 | 261,205 (97.32%) |

By reason (served texts; a proof refused for words of two classes is counted under both, so the base's rows sum past 3,117):

| reason | proofs | prints | what it is |
|---|---:|---:|---|
| `noncanonical_local` | 947 | — | a binder the database's rename did not reach: `split_ifs with h` (`h` alone is 321 of them), `generalize_proofs h'`, `induction hp : …`, `generalizing` lists. Article 4 refuses these, and the database owes the rename (§6) |
| `unresolved_identifier` | 344 | 623 | an identifier that no reference, local or grammar position explains (detailed after the table). Each would otherwise spell a name |
| `span_misaligned` | 13 | 1 | two denoting spans on one name with different constants (`h₀.map_min` in `simp_rw`), or a span starting on no name |
| `local_overflow` | 2 | 16 | a 65th local of one kind |
| `literal_unsupported` | — | 118 | a name literal (`` `rintroPat ``) in a meta-level signature |
| label under the floor (D6) | 1,610 | 6,034 | a field or alternative label used by fewer than 10 fit texts. In prints these are structure instances, `{ toFun := …, map_bot' := … }` |
| `where`/`let rec` helper names | 604 | — | a definition the proof makes; never a row |
| named argument under the floor | 443 | — | `(hf := …)`, `(n := 3)`: a callee's binder name |
| goal tag under the floor | 348 | — | `case`, `next`, `?tag` and `\| alt` names |
| other words under the floor, unseen tokens | 174 | 400 | universe names, notation words, simp sets and namespaces; 139 texts use a token that only held-out texts use |

The `unresolved_identifier` row has these sources:
- **proofs:** field notation on a local inside equation-compiler arms, with no reference span
  (`(h₀.iterate x₃).comp h₀`); `‹x₁.Prime›` (GAP-M2-036's assumption type); non-renamed binders
  with no local record;
- **prints:** a repeated subterm whose head carries no span (the middle `Set` of
  `Set x₁ → Set x₁ → Set x₁`, render c1992), and `_x₀`-style binders.

A refused PRINT is not necessarily a lost row: where the print family does not apply, the view
serves the term family (design §2). Over EVERY text of the release (all verdicts and levels),
`measurements.json` itemises the same reasons. That includes the renders the view would never serve:
23,494 undeclared words and 6,696 unseen machine locals.

## 5. The certification gates, and the lengths

These are the `[S43e]` cst2k rows (`doc/v5e-S43e-draft-2026-10-04.md`), measured with the
**provisional** fit over **every** text of the release: 361,187 renders with text and 185,361 `ok`
proofs, of which 509,068 encode `[m]`.

| key | measured | gate | verdict |
|---|---:|---|---|
| `v5e.cst2k_round_trip_frac` | **1.0** (509,068 of 509,068) | 1.0, byte-exact text → symbols → ids → text | PASS |
| `v5e.cst2k_unk` | **0** | 0; every refusal named (§4) | PASS |
| `v5e.cst2k_spelled_constants` | **0** | 0 | PASS |
| `v5e.cst2k_span_alignment_frac` | **0.99720** (255,153 outermost tactic spans) | ≥ 0.995 | PASS |
| `v5e.cst2k_pure_parity` | **true** (1.0, token for token) | true | PASS |
| `v5e.cst2k_fit_text_certified` | **true** | true | PASS |
| `v5e.V` | **2,560** (base 1,846, 714 merges) | reported | — |

Notes on the rows:
- **Spelled constants.** The resolver hits that are not counted are reported by class:
  - 1,183 on tokens of the table (`[X]`, `log⁺`);
  - 376 on the scoped notation token `I` (the unit interval) in root-scope prints;
  - 454 on D6 labels;
  - 4 on tactic names at tactic heads;
  - 9 on canonical locals that share a name with a constant (`h₀`).

  No hit lands on any other class.
- **Separability.** Span separability is 0.99998: 4 of 255,153 spans share a token with a
  neighbour. `[S43e]`'s draft does not gate it, while S5 gated it at 1.0.
- **The seventh gate.** "Decoded gold re-elaborates" is the view's `gold_oracle_whole_view_frac`,
  and it is not measured here.
- **Merges.** 714 merges: 228 pure syntax, then templates with 1, 2, 3 and 4 holes (310, 140, 35
  and 1). No merge holds two adjacent names.

**Lengths** of the served texts that encode `[m]`, as p50 / p90 / p99. "fitted" is cst2k with the
provisional merges, a name counted as one token. "base" is one id per symbol. "ms16k" is today's
pilot tokenizer on the same text, names spelled.

| stream | texts | fitted | base | ms16k | fitted/base | fitted/ms16k (total; median per text) |
|---|---:|---|---|---|---:|---:|
| statements (`stmt` prints: targets, theorem slots) | 148,764 | 39 / 78 / 147 | 76 / 150 / 269 | 57 / 122 / 236 | 0.514 | 0.657; 0.667 |
| signatures (`sig` prints: other slots) | 112,441 | 27 / 67 / 148 | 54 / 127 / 262 | 42 / 111 / 257 | 0.520 | 0.612; 0.625 |
| proofs | 180,938 | 10 / 57 / 255 | 15 / 92 / 421 | 14 / 77 / 342 | 0.621 | 0.729; 0.742 |
| held-out modules only: statements / signatures / proofs | 15,763 / 10,272 / 19,123 | 40 / 79 / 139; 28 / 67 / 152; 10 / 55 / 232 | | | 0.514 / 0.518 / 0.624 | 0.654 / 0.622 / 0.725 |

Held-out modules compress as the train split does, so the merges carry over. Against ms16k, the
proofs land at the proposal's estimate (0.68-0.71, §0) and the statements above it (0.57-0.59).
The v5e statements are whole L0 prints, with telescopes and universe names, which the proposal's
populations were not. The base column is not the proposal's "constitutional base": that base had no
space symbols, so the two fractions are not comparable.

## 6. What the view builder must provide

Per text, the view calls `Cst2k.base()` now, and `Cst2k.load()` after the fit, with:
1. **Reference spans with kinds**, as `scmd.data.view.source` classifies them (`occurrence_kind`).
   Denoting spans become holes; `label`, `option`, `notation` and `auxlocal` spans are read as
   positions.
2. **The binder table.** For a print, its `locals` spans. For a proof: the `local` records and
   `fvar` occurrences mapped into the proof, the names the statement binds (its print's locals),
   and the rename's pairs. `tools/measure/cst2k_release.py: proof_inputs` is the reference
   implementation.
3. **A proof's tactic records** `(start, end, kind)`, from `proof_records_of(t, ("tactic",))`.
4. **A proof's open scopes**: the namespaces its declaration opens. Today
   `scopes.active_namespaces` reads them off the module's source, with comments blanked first. This
   is a stand-in; the database should record each declaration's scopes as Lean knew them.
5. **The text's kind**: `kind="print"` or `kind="proof"` (`Cst2k.symbolise`).

At assembly, the view writes each hole as a pointer, a core token, an index token or `⟨self⟩`
(`tok.self_id`): `ids[p] == HOLE_ID`, with `holes = [(p, const_id)]`. It decodes with
`tok.decode(ids, filled)`, where `filled` names every name slot (`tok.name_slots(ids)`). The sampler
must close every template it writes with that template's arity of names (`tok.arity(id)`).

**For the fit.** At the curriculum endpoint, the view writes the train split's served texts (targets,
slot views, proofs) as `tok.merge_view(sym)`, one per line. Beside that file goes `<file>.json`:
`{"comment_free_checked": n, "population": {…}}`, with `n` counted by `comment_spans` on the source
texts. The fit is then `python -m scmd.tok.cst.fit --fit-text F --base scmd/tok/artifacts/cst2k --out
scmd/tok/artifacts/cst2k`. It writes `tokenizer.json` and the fitted card, and the view folds the new
`tokenizer_id` into its `view_id`.

What the view does not have yet, and the tokenizer needs:
- **The vendored reader at scmdb/5.** The pinned reader (scmd-bench 3fe533f) lists formats up to
  scmdb/4, and `ScmdbTextLayer` refuses anything else. Its text-layer code is byte-identical to
  v5e/builder's (45a8084…4b5e7cf), so `cst2k_release.py` admits scmdb/5 for the text layer alone,
  and says so in the card. The view must re-vendor (`SCMDB_READER.json`) before it reads 4A or
  Phase B.
- **Its train split**, to replace the provisional module split (§1) as the fit population.
- **The term family's s-expressions**, for the targets and slots whose print is not served (O1).

## 7. Open questions

| # | question | state | closes by |
|---|---|---|---|
| O1 | The term family (s-expression targets and slots, design §2) is not in the fit text, because it does not exist yet. Its symbols (`(`, `)`, `%colon`, binder names, `dag_backref` markers) may need rows that the print family never uses | open | the view's term family, then a re-census. V may move |
| O2 | The floor for D6's open classes sets the base, and so V (§3). A floor of 10 gives 1,846 rows and V = 2,560; a floor of 30 or more gives V = 2,048 and refuses about 1,670 more proofs. Alternatively, resolved field labels could be references (the proposal's Q3 default). That removes the largest refusal (1,610 proofs, 6,034 prints), but it conflicts with D6 | **maintainer** | a ruling on the floor, or on labels as references |
| O3 | `where`/`let rec` helper names (604 proofs) are refused: they name a definition the proof makes. A rename to canonical helper rows would keep them | open | the database's rename, or a ruling |
| O4 | Universe names stay as written (91 rows: `u_1`, `v`, `u₁`, `max`). D10's canonical universe names would collapse the class to the proposal's `u₀…u₇` | open | Phase B's canonical universe names |
| O5 | Locals the rename missed (947 proofs, `noncanonical_local`) | database | Phase B's rename of `split_ifs with`, `generalize_proofs` and `induction h :` binders |
| O6 | The token table is `import Mathlib`'s, not each module's, so a token a module cannot see can still win a longest match | measured, low | every text round-trips, and no reference span is cut by a token outside the 15 `span_misaligned` texts (13 proofs, 2 prints). A per-module table, if a defect appears |
| O7 | The pre-tokenizer's tactic-boundary rules (`;`, `<;>`, cut after `by`) were chosen after a sample measurement, as S5's were (`gates.toml`'s `[S4]` table) | disclosed | the maintainer, with `[S43e]`'s registration |
| Q9 | Scoped notation | **closed** | per-declaration scopes (`scopes.py`) plus the notation fronts |
| Q8 | Literals | **closed** | refused: 118 served prints, 0 proofs |
| Q11 | Local caps | **closed** | 64 and 64; 18 served texts overflow |
| Q12 | Layout | **closed** | all 65 widths 0-64 are rows; wider breaks are written with spaces, never refused |
| Q15 | Hole order and arity | **closed** | left to right; the arity is the template's count of `P` (`Cst2k.arity`, the card's `templates`) |
| Q16 | Canonical spacing | **closed** by the byte-exact choice | spaces are symbols; the one space the lexer needs between identifier-like neighbours is implied |
| Q19 | The merge budget | open | V's rule fixes it at 714 for this base; a ladder (`--merges`) is the instrument |

## 8. Provenance

All runs were on node1, 2026-10-04, from this branch's working tree, capped with
`systemd-run --user --scope -p MemoryMax=16G nice -n 10 ionice -c2 -n7`:

```bash
PY=(env PYTHONNOUSERSITE=1 ~/miniconda3/envs/scmd/bin/python)
T=tools/measure/cst2k_release.py
DB=/data/scmd/scratch/v5e/ml/release          # v5e-mathlibonly 4A, database_id b0e240dc…
TOK=/data/scmd/scratch/v5e/tokens/tokens-mathlib.json   # sha256 357583ac…, Lean 819816b2
E=/data/scmd/tok/cst2k_v1
"${PY[@]}" $T census  --db $DB --tokens $TOK --out $E/census --workers 8 --texts      # ~3 min
"${PY[@]}" $T floors  --census $E/census --floors 1 2 3 5 8 10 15 20 30 50
"${PY[@]}" $T base    --census $E/census --db $DB --tokens $TOK --out scmd/tok/artifacts/cst2k --word-floor 10
"${PY[@]}" $T streams --db $DB --artifact scmd/tok/artifacts/cst2k --census $E/census --out $E/fit_text
"${PY[@]}" $T fit     --fit-text $E/fit_text/fit_text.txt --base scmd/tok/artifacts/cst2k --out $E/fit_provisional
"${PY[@]}" $T measure --db $DB --artifact $E/fit_provisional --census $E/census \
    --fit-text $E/fit_text/fit_text.txt --out $E/measure_provisional --workers 6           # ~5 min
```

Evidence lives under `/data/scmd/tok/cst2k_v1/`, with a `SHA256SUMS` in each directory:
- `census/`: `texts.jsonl` 401a864f…, `floors.json` 897166a4…;
- `fit_text/`: `fit_text.txt` 5aa5f67e…, 396,985 texts, 0 with a comment;
- `fit_provisional/`: `tokenizer.json` a7f7a331…, `tokenizer_id` 4ad1d82c22304ec4…;
- `measure_provisional/`: `measurements.json` 53cf181a…, `texts.jsonl` 3ff6505f….

The summaries travel with this note in `doc/v5e-cst2k-adaptation-2026-10-04/`: `census.json`,
`floors.json`, `words.json` (every word by class, with counts), `fit_text.json`,
`CARD.provisional.json` (the provisional fit's card) and `measurements.json` (the six rows, the
lengths and the refusals), with a `SHA256SUMS`.

The committed base artifact's `tokenizer_id` is `2f87e9eba4680547…` (`CARD.json`). It re-derives at
every load, and `tests/unit/test_tok_cst_release.py` (the `measure` tier) re-derives the base from
the census, a sample round trip, and the six rows from the per-text evidence.

## 9. O1: the term family, and the base on build 5 (2026-10-05)

**What a term stream becomes** (`scmd/tok/cst/term.py`). The view writes a kernel statement as a
`dag_backref` S-expression: symbol strings, with a `Hole(c)` where a constant stands
(`scmd.data.view.term`). There is no Lean text to lex, so each symbol maps to a class directly:

| term symbol | key | class |
|---|---|---|
| a `Hole(c)` | `P` | hole, filled at assembly as in a print |
| `%v`, `%pi`, `%lp`, `%colon`, … | `t` + symbol | **term keyword**, new and closed: every keyword the fit text uses |
| the view's companion markers `%eqn`, `%ctor` | `t` + symbol | **term marker**, new, two rows by construction |
| `(`, `)`, `_` | `s(`, `s)`, `s_` | the print family's token rows |
| `x₀…x₆₃`, `h₀…h₆₃` | `x` + name | Article 4's local rows; an index of 64 or more refuses (`local_overflow`, Q11 unchanged) |
| `u₀…` | `s` + name | the print family's universe word class (`su₀` was already one of its words), at the floor |
| a numeral | `n` + digit, per digit | numeral characters; the grammar never puts two numerals side by side, and `adjacent_numerals` refuses one that does |
| an ANNOTATION payload of `%mdata`: a KVMap whose every entry is a boolean under a one-component name (`[[[["s","noindex"]],"bool",true]]`, `_inaccessible`, `borrowed`, `noImplicitLambda`) | `s` + payload | **annotation word**, new and open, at the word floor |
| any other `%mdata` payload, `%str`'s literal | — | refused, `literal_unsupported` (Q8, as for prints) |

- **No term stream spells a constant.** Its rows are keywords, brackets, `_`, canonical names, digits
  and annotation payloads. An annotation's only words are its keys, Lean's term-annotation options
  (the certification checks each key against every constant's name, §10). Every other literal is
  refused: build 5's term streams carry `mdata` payloads that do spell names (`_patWithRef` holds
  `Prod`, `Lean.Parser.Term.hole`), and string literals that are names (`"propext"`).
- **Why annotations are rows.** A first base refused every payload. That cut 844 term streams on build
  5, and 792 of them carried only boolean annotations. 252 of those were equation-lemma companions, of
  pattern-matching definitions (`_inaccessible`) and of simp lemmas (`noindex`). Without them the view
  could not serve the equations of definitions such as `List.get`, which the signed companions gate
  asks for. Refusing them would also have cut 414 term-family targets.
- **A term stream's text** is its symbols joined by single spaces. `Cst2k.decode_term(ids, fills)`
  gives the symbols back, and `term_text` gives the text.
- **`Cst2k.symbolise_term`** is the entry the view calls (`build2.term_stream`). The stand-in has had
  the same entry from the start.

**The census** (`tools/measure/cst2k_release.py census --term-streams --view-splits`, node1,
2026-10-05, 1 min 35 s, 2.0 GiB RSS) [m]:
- **Texts.** Every render with text (361,188), every `ok` proof (186,012), and the term streams the
  stand-in view of build 5 writes (95,971: 37,087 targets and 58,884 slot segments,
  `/data/scmd/scratch/v5e/view/o1-b5/term_streams.jsonl`).
- **The split is the view's** (`v5e-ml-b5/splits.json`), replacing the provisional module split of
  §1:
  - a row is train when it is train-side in both splits;
  - a target's print or term stream goes with its row;
  - a slot's print or term stream is train;
  - 465 `ok` proofs whose row no view emits are `none`.
- **Symbol round trip:** 0 failures, term streams included.
- **Refusals before the base**, by stream:
  - term: `literal_unsupported` 52 (other payloads and string literals), `local_overflow` 49;
  - render: `unresolved_identifier` 889, `literal_unsupported` 155, `local_overflow` 58,
    `span_misaligned` 2;
  - proof: `noncanonical_local` 948, `unresolved_identifier` 348, `span_misaligned` 13,
    `local_overflow` 2.
- **Lengths in base symbols** (p50 / p90 / p99): renders 72 / 159 / 352, proofs 15 / 97 / 447, term
  streams 420 / 1,665 / 4,187. A term stream's multi-digit numerals are spelled digit by digit.

**The base at the word floor of 10** (`base`, the pre-registered rule): **1,908 rows**, so
**V = 2,560** and **652 merges**. The rows by class:

| class | rows | | class | rows |
|---|---:|---|---|---:|
| specials, `⟨self⟩`, space, glue | 11 | | tokens of the table | 816 |
| layout `↵0…↵64` | 65 | | tactic words | 255 |
| numeral characters | 11 | | labels (D6) | 367 |
| locals and `this` | 129 | | universe names | 107 |
| machine locals | 13 | | named arguments (D6) | 43 |
| **term keywords** | **24** | | options | 21 |
| **term markers** | **2** | | notation words, goal tags | 15 + 16 |
| **annotation words** | **4** | | keywords, simp sets, namespaces | 7 + 1 + 1 |

- Against 4A's base of 1,846 rows: the term family adds 30 rows (24 keywords, 2 markers, 4
  annotations) and 16 universe names (`u₀…u₁₉`). The rest moves with the release and the view's split.
  The four annotations are `noindex`, `_inaccessible`, `borrowed` and `noImplicitLambda`.
  `save_info` is under the floor.
- The floors (`floors.json`, same census): a floor of 8 gives 2,077 rows and 30 gives 1,568, both
  V = 2,560; 50 gives 1,503 and V = 2,048. The floor stays 10, as pre-registered.
- **Served train texts the base refuses at floor 10:** 2,525 proofs, 6,083 renders and 14 term streams
  (`undeclared_word` and its kin: 8 for a universe name, 6 for an annotation). Labels lead (1,251
  proofs, 5,907 renders), then `where` helpers (544 proofs).
- The card records the census's sha256, the view split's path and sha256, and the term-streams file
  (`CARD.json` `population`). The base's `tokenizer_id` is `6bedefb6be1469c0…`. A first base that
  refused every annotation (1,903 rows, `b465c051…`) was committed at `c0d0a76` and replaced before
  any view was built on it.

Evidence: `/data/scmd/tok/cst2k_v2/census/` (`texts.jsonl` and the rest). The summaries `census.json`,
`floors.json` and `words.json`, the run's `census.time` and `census.head`, and a `SHA256SUMS` are in
`doc/v5e-cst2k-adaptation-2026-10-04/b5/`.

## 10. The merge fit on the view's fit text, and the certification (2026-10-05)

**The fit text** is the cst2k-base view of build 5 at the O1 base: `v5e-mathlibonly-b5-cst2k.toml`,
view `c8275a07…`, at `/data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-o1`. That view emits 180,837 rows
(print 144,641, term 36,196) and serves a universe of 154,222 slots.
- **Population.** It takes the rows train-side in both splits, 163,172 of them, at the curriculum
  endpoint (epoch 99, seed 0, arm `none`). Each contributes its target, its proof and every slot
  segment its endpoint load shows, print and term family.
- **Size.** 15,879,042 lines, 7.1 GB: 163,172 targets (32,558 term), 163,172 proofs and 15,552,698
  slot segments (4,688,648 term).
- **Comments.** Every text was checked comment-free, so `comment_free_checked` equals the line count.
- The record is `b5/fit_text.json`; the text's sha256 is `a8cb7f56…`.

**The fit** (`python -m scmd.tok.cst.fit`, node1, 1 min 53 s, 3.0 GiB RSS) [m]: 652 merges over the
1,908-row base, so **V = 2,560**. 398 merges are templates: by arity, 216 hold 1 name, 127 hold 2,
45 hold 3, 8 hold 4 and 2 hold 5. The other 254 are pure syntax. The fitted artifact is
`scmd/tok/artifacts/cst2k/` at stage `fitted`. Its **`tokenizer_id` is
`e0e67e4c7047112ce8df5a546e83afadb7b5ab041bd1a90e9cd1e30f52315b5d`**, its base `6bedefb6…`.

**The certification** (`cst2k_release.py measure`, node1, 8 min 14 s, 8.8 GiB RSS) [m]. It covers
every render with text, every `ok` proof, and the 95,079 term streams the base view writes (targets
and every slot segment). Of these 640,940 texts, 620,672 encode; the refusals are counted by reason
in `b5/measurements.json`.

| key | measured | gate | verdict |
|---|---:|---|---|
| `v5e.cst2k_round_trip_frac` | **1.0** (renders 345,290, proofs 181,642, term streams 93,740) | 1.0 | PASS |
| `v5e.cst2k_unk` | **0** | 0 | PASS |
| `v5e.cst2k_spelled_constants` | **0** (hits only on exempt classes: tokens 1,297, scoped notation tokens 390, labels 488, tactic heads 6, canonical locals 9; no annotation key is a constant's name) | 0 | PASS |
| `v5e.cst2k_span_alignment_frac` | **0.997988** (255,975 spans; separable 0.999984) | ≥ 0.995 | PASS |
| `v5e.cst2k_pure_parity` | **true** (1.0, token for token) | true | PASS |
| `v5e.cst2k_fit_text_certified` | **true** (sha256 re-derived, 15,879,042 of 15,879,042 checked comment-free) | true | PASS |
| `v5e.V` | **2,560** (base 1,908, 652 merges) | report | — |

**Lengths in fitted tokens** (served texts; p50 / p90 / p99; and the ratios to the base and to ms16k):

| stream | texts | fitted | base | fitted / base | fitted / ms16k |
|---|---:|---|---|---:|---:|
| statements (`stmt` prints) | 148,939 | 43 / 87 / 162 | 76 / 150 / 269 | 0.569 | 0.727 |
| signatures (`sig` prints) | 112,563 | 29 / 74 / 162 | 54 / 127 / 262 | 0.565 | 0.665 |
| proofs | 181,642 | 14 / 80 / 353 | 15 / 92 / 420 | **0.863** | **1.013** |
| term targets | 36,196 | 147 / 622 / 1,732 | 446 / 1,731 / 4,237 | 0.357 | — |
| term slot segments | 57,544 | 133 / 570 / 1,648 | 399 / 1,592 / 4,088 | 0.358 | — |

- **The merges went to what the fit text holds most, the term family's slot segments.** Those
  segments are long and are repeated in every load that shows them. Term streams shrink to 0.36 of
  their base length.
- **Proofs barely compress.** They are 0.86 of their base length and about ms16k's length. On 4A's
  provisional print-only fit they were 0.62 of base.
- This follows from the pre-registered fit population (the view's train streams at the endpoint load,
  weighted toward slot views), and it is reported, not changed. A proof is what the model writes, so
  this is a question for the maintainer: the fit text could be counted once per distinct text, or
  the merges split between the families.
- The ms16k ratio is not given for the term family: ms16k spells names, and a term stream has none.

Evidence: `/data/scmd/tok/cst2k_v2/{census,measure,term_streams.jsonl,fitted}`. The summaries are in
`doc/v5e-cst2k-adaptation-2026-10-04/b5/`: `fit_text.json`, `fit.log`, `fit.time`, `CARD.fitted.json`,
`measurements.json`, `measure.time`, and `inputs.sha256` (the fit text's and the term streams'), with
a `SHA256SUMS`. `tests/unit/test_tok_cst_release.py` (the `measure` tier) re-derives the committed
base from the census, round-trips a sample of build 5 through it, and re-derives the six rows from
the per-text evidence.

**What stays open.** O2 (the word floor, a maintainer's ruling), O3 (`where` helpers), O4 (universe
names: the print family keeps `u_1`, `v`; the term family writes `uᵢ`, and both are words of one
class), O5 (the locals the rename missed) and O6 (the module token table) stand as in §7. O1 is closed
(§9). The per-id offsets the view needed for tactic spans are `Cst2k.id_offsets`.

## 11. Per-scope binder numbering (ruling A, 2026-10-05)

`scmd.tok.cst.term.fold_binders` renumbers a term stream's binders per scope:
- A binder named past the 64-row cap (Q11, unchanged) takes the smallest index of its kind that no
  binder in scope uses.
- Every `%v` reference is re-pointed and its shadow count recomputed.
- The kernel term, and so its alpha digest, does not change, and binders under the cap keep their
  names.

The view calls it before `symbolise_term`.

**What it touches, and what it does not.** Locals are `P` in the merge view, so neither the base nor
the merges see the names:
- base rows: unchanged;
- V: 2,560;
- `tokenizer_id`: `e0e67e4c…`, unchanged;
- no refit (the fit weighting is ruled B).

On build 5's training view it folded 45 streams, and no stream is refused `local_overflow` any more
(`doc/v5e-view-build-2026-10-04.md` §3E). The certification of §10 stands: the 49 term streams it
counted as `local_overflow` are now folded by the view before they reach the tokenizer.
