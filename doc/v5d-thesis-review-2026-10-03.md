# The corpus constitution and the v5d design, reviewed against the target/proof/context thesis

**2026-10-03.** Analysis for the maintainer. It moves no bound or gate; what was adopted on
2026-10-04 is in the status below. The draft amendment rows it proposes are in
`doc/v5d-rulings-DRAFT-2026-10-03.md`.

**Status, 2026-10-04 (maintainer).** The draft defaults of §7 (D1–D6, D8–D13) are adopted as
provisional defaults for corpus v5e; D7 is to be settled by three pre-registered pilot arms; rows
8–12 are to be ruled after the v5e pilot. Until then they stay drafts, and the v5e gates list them,
and the DRAFT's re-readings of the `[S43d]` keys (its Part 2), as assumed.

- **Pins.** LeanDLLM `corpus/v5d-view` at `8e8b332` (unpushed; the constitution is unchanged since
  `535f8b0`). scmd-bench `v5d/reader-refs` at `ac3131c`, which is documentation only on top of
  `3fe533f`'s code (unpushed). Database `v5d-mathlibonly`, `database_id 258bae4d…`. Host node1.
- **Labels.** [m] measured on that database; [r] read from code or documents (file:line);
  [i] inferred. Every [m] figure is Mathlib-only.
- **Evidence.** New measurements are in `doc/v5d-thesis-review-2026-10-03/` (M2–M4, M6, M7). The
  definitional census is `q3-context/` and the view-growth and cut measurements are `q2-ladder/`,
  both in `doc/corpus-review-2026-10-03-v5d-mathlibonly/`.
- **Order.** The rows were drafted after these measurements were taken. That is disclosed here, as
  WR-20 requires.

Abbreviations: **C** = `doc/corpus-constitution.md`; **R** =
`doc/corpus-review-2026-10-03-v5d-mathlibonly.md` (Q1 is its "Ruling on A-3", Q2 its "Ruling on
A-6"); **WP** = `whitepaper.md`;
**NT** = `c11a308:doc/v5d-nameless-types-2026-09-29.md`; **TOK** =
`7966c1e:doc/v5d-tokenizer-proposal-2026-09-29.md`; **SB** = `~/scmd-bench-v5d-reader`.

## 1 · Verdict

The thesis is right about premises, and about where the work of proving lies. The constitution
already half-encodes it: theorem premises are axiomatised (C:232-235) and every slot is a statement
(C:371-380). The measurements locate three places where it is overstated:

1. **Without names, a constant's own type often does not identify it.** 79.6% of the statement
   references to constants are to a constant whose type has the same shape as another's (44.9% of
   the constants) [m]. Data constructors' types separate 72% of such class references and 84% of
   inductive ones, among those that have a `constructor`-role constructor (Prop-valued classes and
   inductives, whose constructors are filed as premises, were not measured: 22.6% and 39.5% of the
   collapsed), and leave the additive/multiplicative mirror merged. Bodies separate 67% of such
   definition references, among those whose body the release stores. Instances have only their
   types. Identity must come from notation, a declared named
   core, relations across rows, constructors or bodies.
2. **At least 15.1% of served proofs work inside a definition** [m]. Half of the equation lemmas
   those proofs use are longer than an 80-token slot [m].
3. **The proof writes names.** At most 4.1% of proofs write case or field labels, 4.1% named arguments or
   configuration items, and 31% notation [m]. Field suffixes are already pointers (ruling A2).

The constitution records neither of today's rulings. It makes text the statement of record (row
7(i)), and it defines depth 1 from source names for the target as well as the proof. Its violation
clause (C:156) cannot coexist with index tokens and a cutoff. The DRAFT proposes rows 8–12 and names
13 decisions. Four gate the rest: index-token stability (D1), notation (D2), what the target's
implicit constants become (D3), and a declared named core (D7).

## 2 · The thesis, made precise

The maintainer, 2026-10-03: *"For the context we merely need to understand how objects relate to
each other and how to assemble them. Their internal structure is less relevant or even irrelevant.
For the target and its proof, the internal matters. We have to actually build the proof."* Today's
rulings frame it: the kernel term is the statement of record (Q1, R:1059-1086); names are not
provided, and a cutoff chooses which referenced rows enter the context (Q2, R:1112-1128).

| | role | what the model gets | what must be faithful | internals |
|---|---|---|---|---|
| **target** | read, never written | its whole statement, every constant an index | the statement, exactly (identity, not defeq) | the statement's own structure drives the proof |
| **proof** | written | nothing: it is the output | every constant it writes must be pointable (BASE ∪ `A`) | built |
| **context** | read | each row as its type, constants as indices | each row's type | not shown, except a definition's defining equations |

One rule follows, and §4 (C8) shows why it is needed: **the context is computed from the target
and BASE only, never from the gold proof**. A context chosen by what the gold proof unfolds hands
the model the answer.

## 3 · What holds

- **Premises' internals are irrelevant** [m]. The sufficiency check replaces each premise with an
  axiom of its type, and all 254,161 rows still check; 4 need a premise's body. The swap is made in
  the top-level proof term only. 309,191 premise references inside auxiliaries, in 49,422 rows
  (19.4%), are never replaced (R:89-92, 285-299, 1187-1189; ACC-02, A-10).
- **Constants are references, never names.** This is the constitution's founding diagnosis (C:53-57)
  and Article 1. Q2 is its limit case.
- **Rows point at rows, and the cutoff is a view's choice over a stored graph** (C:386-405). The
  database already stores every kernel type, every constant's `type_refs` and `refs`, and each
  row's `references` with role and side [r] (FORMAT.md:104-128; scmdb/stages/merge.py:274-314).
- **Within types, any cutoff is cheap** [m]. Over 20,000 sampled served statements, the whole type
  cone is 24 rows and ~310 term-view tokens at the median (p99 145 rows / 3,508 tokens; max 307 /
  10,252), and every cone ends within 5 steps (`q2-ladder/view_growth.txt`).
- **The proof's write-set is small** [m]. A proof names a median of 2 constants it must point at
  (p90 10, p99 34, max 106), and 4.1% name none (`m2_m6_slates.txt`).

## 4 · What breaks

**C1 · Identity without names.** A view shows a row as its type with constants as indices. A type's
*skeleton* is that type with every constant renamed by first occurrence. Over the 41,683 constants
that served statements read (3,657,410 statement references: a constant counted once per served
statement whose type mentions it), 79.6% of references are to a constant whose skeleton another
constant shares; by constant, 44.9% [m] (`m3_identity.txt`):

| role | references | collapsed by type | separated by data constructors (role `constructor`) or a stored body, among the collapsed that have one |
|---|---:|---:|---|
| instance | 1,774,171 | 82.9% | — |
| definition | 609,682 | 68.3% | body: 67.4% |
| inductive | 463,400 | 91.0% | constructors: 84.5% |
| projection | 403,958 | 56.5% | — |
| class | 378,803 | 95.1% | constructors: 71.6% |
| premise | 10,915 | 30.5% | — |

Four of the twelve largest type classes say what is lost:
- ℕ, ℝ, ℂ, ℤ, `ENNReal` and 165 more types share one skeleton (115,083 references);
- `HAdd.hAdd`, `HMul.hMul`, `HPow.hPow`, `HSub.hSub` and 12 more share another (67,426);
- `LE.le`, `LT.lt`, `Dvd.dvd` and 26 more share a third (45,674);
- `Eq` shares one with `Ne`.

Constructor types separate most classes, but what they leave merged is the additive/multiplicative
mirror: `CommRing` with `AddCommGroup`, `CommGroup` and two more (25,886 references),
`AddCommMonoid` with `CommMonoid`, `Zero` with `One`, `Subgroup` with `AddSubgroup`, `MonoidHom`
with `AddMonoidHom`. Tactic choice depends on exactly these distinctions: `ring`, `linarith`,
`omega`, `norm_num` and the simp set apply by carrier and operation. With names hidden, identity can
come from five places: notation kept as syntax (D2), a declared named core (D7), relations across
rows (instances, lemmas), constructor types, and definition bodies. The review's "97.5% of collapsed
class or structure members have an accepted constructor signature that is unique in its group"
(R:189-192) compared text that still carried names, and counted class or structure members; without
names it is 71.6% of the collapsed class references that have a data constructor. Over all
collapsed class references that is 55.4% separated, 22.0% merged and 22.6% unmeasured (inductives
51.1% / 9.4% / 39.5%; definitions by body 59.3% / 28.7% / 12.0% with no stored body), because M3
read constructors by role `constructor`, and a Prop-valued constructor (`Fact.mk`, `And.intro`) has
role `premise`.

**C2 · Definitional proofs** [m] (`q3-context/unfold_census_v2.txt`). At least 27,984 of 185,361
served proofs (15.1%) look inside a definition:
- 21,276 (11.5%) are definitional only: `rfl`, `Iff.rfl`, `decide`;
- 6,708 (3.6%) use an equation lemma through `rw`, `simp` or `unfold`;
- 5,703 more (3.1%) use `show`, `change`, `dsimp`, `delta` or `unfold`, which can unfold without a
  trace.

Row 0, `ADEInequality.Admissible.one_lt_sumInv`, opens with `rw [Admissible]` and uses four equation
lemmas; the proof's case split is the definition's shape. The 3,089 equation lemmas served proofs
use have a median length of 82 term-view tokens (one per distinct node; p90 260, p99 762), and
50.6% exceed an 80-token slot (`m4_m7_core_lengths.txt`). An `rfl` row's whole difficulty is the
bodies of its own constants; without them in the context the model can only guess `rfl`.

**C3 · Assembly is partly internal.** Anonymous constructors, `obtain ⟨…⟩`, `.1`/`.2`,
`induction … with | zero | succ` and `intro` through a definition that unfolds to a `∀` all use
constructors, fields or bodies. The thesis absorbs this only if a context row's "type" includes the
constructors' and projections' types, and the defining equations (draft row 12).

**C4 · The target needs to be faithful, not to show its internals** [m] (`m4_m7_core_lengths.txt`).
The L0 print reads back as the same term for 82.0% of served statements while hiding instances
(any verdict but `defeq_inst`; under D10's identity, which also drops `alpha_norm` and `alpha_aux`,
80.1%: 148,496 of 185,361, `q2-ladder/l0_status.txt`).
As a term view the target is 93 tokens at the median and exceeds Lt = 128 for 35.3% of statements;
as a hybrid view (the L0 print where it reads back, else the term) it is 57 tokens and exceeds 128
for 12.0%. One encoding family per example is safer than mixing a term target with print slots [i].

**C5 · The proof writes names** [m] (`m2_m6_slates.txt`, 24,961 rows from 1,000 modules). Its
non-denoting spans stay text under C:154:
- labels in at most 4.1% of rows, from at most 448 distinct words (244 of them cover 90%, the two
  below included): the label kind also takes synthetic records, so the tactic names `cat_disch`
  (168, the most frequent word) and `finiteness` (54) are counted as labels (cf. HB-06);
- named arguments or configuration items in 4.1% (mostly the callee's binder names, which slot
  types hide behind canonical names, plus tactic configuration such as `(norm := …)`);
- notation in 31.2%;
- options in 0.8%, `where`/`let rec` helpers in 0.3%.

Field-notation pointers decode to the last name component (ruling A2), which needs the lemma to live
in the receiver's namespace; the model never sees namespaces [i]. The decoder already fails all 102
VIEW-01 rows (R:696-702).

**C6 · Relations are what an independently encoded slot cannot see.** Each statement is encoded
alone, and composition happens only in the decoder's cross-attention (WP:596-599, 626-632). An index
inside a slot carries no content when the slot is encoded, so relational identity (C1) falls to the
decoder. Structure channels added before did not convert: pass@32 0.017–0.049 for the channel arms
against 0.054 for the control, on the informative complement (NT:121-130). A pilot should test
this before the corpus commits to it [i].

**C7 · The checker sees more than the model.** The sufficiency check never makes a definition or an
instance opaque, and it keeps the statement real (Verify.lean:177-212; roundtrip.py:121-127) [r].
So a row can be "sufficient" while its proof depends on bodies the model is never shown. The task
has to say which of the two "sufficient" means.

**C8 · Context chosen from the gold proof leaks.** "Equations for the definitions the proof unfolds"
is right as a sufficiency check and wrong as a view rule. It is a leak, because it names the answer,
and a tell, because only gold slots would carry equations. Under the current role tell (gold is 28%
definitions and 24% classes, the universe 72% premises; R:736-737) it would be decisive [i]. The
context must be a function of the target and BASE, and a definition must show its equations
wherever it is shown, gold or distractor.

**C9 · A cheap type cone says types carry little.** The type cone is small because types bottom out
at sorts (`Real : Type`). That cheapness does not solve the context problem, and must not be read as
a reason to defer A-9: the thesis reshapes reason 3 (concepts by structure) but does not repair it.

## 5 · The constitution under the thesis

| clause | says [r] | verdict | draft row |
|---|---|---|---|
| Definitions, "Database" (C:110-111) | "one row per declaration, text with reference spans, kernel terms, and the graph" | tension: text first | 9 |
| Definitions, "row" (C:131-133 vs C:110, C:386) | an example, and one per declaration | erratum | 8 |
| Definitions, "Boundary" (C:114-119) | depth 1 = what statement and proof NAME; "first piece of a dotted atom"; the model needs the vocabulary "to WRITE the target" | conflict: the target is read, not written; first piece contradicts ruling A2 | 8, 11 |
| Definitions, "Term references" (C:120-122) | "include the boundary and a surplus" | erratum: they overlap it (row 2 found 1,201 of 8,803 declarations naming constants their term lacks) | 8 |
| Definitions, "Dependency graph" (C:123-126) | edges include "for a transparent definition, its body"; depth 2 = boundary of types | tension: depth by source names | 11, 12 |
| Art 1(a) (C:144-150) | one token per constant occurrence; slot names randomised | aligned in spirit; randomised names superseded by index tokens | 10 |
| Art 1 violation (C:156) | "a constant that is in neither BASE nor `A`" | conflict: every out-of-context index would violate it | 11 |
| Art 1, two levels (C:151-154) | "A non-denoting span is syntax and stays text" | tension: labels and named args reach the model as names (C5) | D6 |
| Art 2(a)1 (C:179-182) | notation is syntax | open: notation carries identity (C1, D2) | D2 |
| Art 2(a)2 (C:183-190) | declared ambient constants, one token each, by exact name | latent conflict: memorised named tokens with no row; the list is empty so far | D7 |
| Art 3(a) (C:220-230) | depth 1 read from source; "Two ground truths … source references define the boundary" | aligned for the proof, not for the target | 9, 11 |
| Art 3(a)1 (C:232-235) | premises axiomatised "proves the recorded term is the proof"; a transparent slot "carries its body" | overclaim (top-level only); body as text | 12 |
| Art 3(a)3 (C:242-246) | the surplus is recorded, not mandatory | aligned; reread for the target under D3 | 11 |
| Art 8 (C:335-337) | one boundary, one `A` | gap: the evaluator must pose the same cutoff and index policy | 11 |
| Art 11 (C:373-376) | every slot a true statement | aligned | — |
| Art 12(a)1 (C:386-390) | own type "and, for a transparent definition, its body", each constant a reference to its row | aligned on rows-as-references; body as text | 9, 12 |
| Art 12(a)3 (C:393-399) | "BASE MUST contain the target's depth-1 dependencies"; the view spec lists its policies | conflict with a cutoff for the target's read-set; no cutoff field | 10, 11 |
| Art 12(a)4 (C:400-405) | every ground-truth edge kept | aligned | — |
| Art 13 (C:426-427) | no comment in "a slot's type or body" | presupposes bodies; harmless | 12 |
| Row 4 (ii) (C:705) | "the target statement's constants are pointers" | superseded by index tokens | 11 |
| Row 7 (i) (C:708) | statements, proofs, types, values, field lists are text; "kernel terms are stored beside the text" | conflict with Q1 | 9 |
| Row 7 (iv) (C:708) | `database_id` folds "the renderer" | survives: the L0 print is still a database column | 10 |
| (absent) | ruling A2 (2026-10-01; recorded only in code: `scmd/data/view/spec.py:8, 92-95`, `tests/unit/test_view_spec.py:21`); ruling A3 (`scmd/data/view/build.py:6-7`) | unrecorded | 8 |

The draft rows answer each tension in this table, and §7 lists the decisions they leave open.

## 6 · The design under the thesis

### 6.1 Database (scmd-bench)
- **Aligned** [r]:
  - the exact kernel term with merkle and alpha digests (FORMAT.md:65-102);
  - per-constant `type`, `type_refs`, `refs` and role;
  - `after_colon` already recorded (scmdb/stages/sources.py:15, 412), which a kernel-type row check
    needs;
  - gtok's codecs round-trip by digest (gtok/arms.py:1-15).
- **To change** [r]:
  - `defeq_inst` acceptance (Render.lean:948-950, :601; sources.py:185);
  - the L0–L6 ladder and its row-check continuation (Render.lean:79-120; Elab.lean:1298-1330);
  - the row check elaborates print text (Elab.lean:743-793);
  - `value` exists only for target modules (export mode `types` elsewhere: Export.lean:116-119);
  - premise rule v1 dissolves `f.eq_N` into body constants (examples.py:228-230), which is why the
    first census was blind;
  - a `proj` node's structure is no edge (merge.py:291-293);
  - no `structures`, `aliases` or equation tables.
- **Cost**: the elab stage must re-run, about 30 h on node1 for B-7 (R:1023-1028).

### 6.2 View (LeanDLLM)
- The target is a print at any rung, `defeq_inst` included (source.py:57-59, 296-298). GOLD is the
  denoting spans of statement and proof (build.py:30-35, 122-133). A slot is a random name plus a
  `sig` print truncated to Lp (assemble.py:240-258; build.py:191-194).
- Inside slots every reference becomes `⟨c⟩`, which names no row (build.py:180-188). `handle` raises
  `NotImplementedError` (build.py:142-143). The dev view's tokenizer has no `⟨c⟩`, so its slots
  spelled 1,334,336 names (R:773).
- Context sizes for a view without names [m] (`m2_m6_slates.txt`):

  | context | rows, median | p99 | max | share over 64 |
  |---|---:|---:|---:|---:|
  | proof write-set W | 2 | 34 | 106 | 0.12% |
  | W ∪ the statement's read-set R1 | 20 | 90 | 177 | 4.2% |
  | W ∪ R1 without instances and projections | 10 | 46 | 122 | 0.27% |
  | W ∪ R1 as the print spans it | 8 | 43 | 159 | 0.26% |
  | W ∪ the type cone of R1 | 28 | 161 | 305 | 15.9% |

  Shown as term views, W ∪ R1 puts a median of 35 distinct index tokens into one example (p90
  101, p99 200, max 395). A per-example index pool of NT's 256 would cover p99, not the maximum.

### 6.3 Sufficiency check
Making definitions opaque needs five changes [r]:
1. substituted axiom types, added in dependency order (Verify.lean:194; the `axs` cache keys on
   name);
2. the statement rewritten too (Verify.lean:208);
3. substitution inside auxiliaries (Verify.lean:201-203), which is also A-10's fix;
4. a decision on instances, since instance-path defeq and `proj` reduction need instance values;
5. not dissolving `eq_N`, so that "the equation suffices" can be told from "the body is needed".

`SB/tests/lean/test_mini_pipeline.py:332-344` already passes a definition as a premise. It cannot
tell "unfolds" from "mentions", because the statement keeps the real definition.

### 6.4 `[S43d]`
Its view rows are anchored on prints, spans and the ladder. Part 2 of
`doc/v5d-rulings-DRAFT-2026-10-03.md` lists each key with what it becomes. None moves here; each
re-reading would be a dated `gates.toml` row the maintainer takes.

### 6.5 Model input
- **Whitepaper.**
  - BASE is full statements `name : type` (WP:185).
  - The pointer head splices the premise's name at decode (WP:732-735).
  - Encoding is per statement (WP:596-599).
  - There is no target/context asymmetry beyond budget (Lt 128, Lp 80; WP:583-584, 636, 693).
  - A def premise bound as a hypothesis is an opaque variable (WP:1289-1290). That measured limit is
    the thesis's definitional limit, seen from the substrate side.
- **Nameless types** (NT, unruled).
  - Its handle [A1] is the closest prior design to Q2's index token.
  - Its `⟨c⟩` [A2] erases the instance and coercion constants identity now needs (C1).
  - Its "keep the source rendering … kernel view serves identity and closure computations, not the
    token stream" (NT:453-459) is superseded by Q1 only for the record. D9 keeps a print where it is
    exact.
- **Tokenizer proposal** (TOK, unruled).
  - "It sees no names" (TOK:210-211) is Q2 at the token level.
  - Field suffixes and resolved labels need BASE widening, +1/+7/+22/+72 slots at p50/p90/p99/max
    on 60,000 v5c rows (TOK:341-348); ruling A2 already implies it for suffixes.
  - No question touches bodies.

## 7 · Open decisions

Each is the maintainer's. The draft states a default for each but D7, so that the rows can be read
whole.

| # | decision | options | informed by | draft default |
|---|---|---|---|---|
| D1 | index-token stability | per-load permutation from a pool H / fixed per row / global / global only for a declared core | M2: 35 distinct indices per example at the median, 395 at most | per-load, H ≥ 400 |
| D2 | notation | syntax (C:179-182) / an index token / Lean-core notation as syntax and Mathlib notation as an index | M4: 39.1% of the constant spans in L0 prints that read back are notation | syntax, with the identity it carries disclosed |
| D3 | the target's implicit constants | all in context / explicit only / opaque indices / the cutoff decides | M2: W ∪ R1 is over 64 for 4.2%; without instances and projections, 0.27% | the cutoff decides; out-of-context indices counted |
| D4 | equations and the gold tell | every shown definition carries its equations / equation rows as slots, drawn for distractors too | M7: 50.6% of used equation lemmas exceed 80 tokens | every shown definition carries them |
| D5 | instance bodies, `decide`, rfl-only rows | instances as relations, rfl/decide rows bucketed `definitional` / instance equations / a declared computing core / drop | census: 11.5% rfl/decide only | relations + bucket |
| D6 | labels, named args, case tags, options | a declared label vocabulary as text / labels as references / refuse | M6: labels 4.1% of rows (448 words, 244 for 90%; upper bounds, C5); named args 4.1% | declared vocabulary; named args answered separately |
| D7 | a declared named core | empty / measured top-N / Lean core (the `lean4` package, listed by exact name) | M4: top 100 constants cover 41.6% of statement references, top 1,000 79.5%; Lean core is 20.3% (base: the 3,708,151 statement-side references of `rows.jsonl`, not C1's 3,657,410 `type_refs`). M3 | must be ruled: the most consequential choice |
| D8 | where context rows go | BASE slots up to K / a separate non-pointable channel / appended to the target | M2: W ∪ the type cone of R1 is over 64 for 15.9% | BASE slots up to K, the rest cut and counted |
| D9 | target encoding | hybrid / term always / print always and refuse the rest | M7: term over 128 for 35.3%, hybrid 12.0% (targets only; slots and context rows unmeasured; the hybrid counts `alpha_norm`/`alpha_aux` prints, 1.9%, as faithful) | hybrid, the print where its verdict meets D10 |
| D10 | what "identity" accepts | `exact`/`alpha` / also `alpha_univ` / also `alpha_norm`, `alpha_aux` | R:1079-1081; `q2-ladder/l0_status.txt` (at L0: `alpha` 70.2%, `alpha_univ` 9.0%, `alpha_norm` 1.9%, `exact` 0.9%) | `exact` and `alpha`, universe names canonicalised |
| D11 | when the `[S43d]` re-readings are dated | with row 9 / all at once, once rows 9–12 are ruled / key by key, as each producer changes | DRAFT Part 2 | with row 9 |
| D12 | B-7's order (A-16) | one rebuild carrying rows 9, 10 and 12's builder work | R:1023-1028, 1047 | one rebuild |
| D13 | when the opaque-definition check is built | inside the one rebuild (D12) / after B-7, outside the stage keys / not built, and row 12 (iv) narrows the claim only | §6.3 | after B-7 |

## 8 · Measurements

**Run** [m], node1, under `MemoryMax=6G` beside B-7:
- `q3-context/unfold_census_v2.py`, all 185,361 rows (47 s, 0.8 GB). It corrects
  `unfold_census.py`, which read the dissolved `references` and counted 0.5%; every row v1 flags,
  v2 flags.
- `m2_m6_slates.py`, a cluster sample of 24,961 rows from 1,000 seeded modules; 0 rows unaligned.
- `m3_identity.py`, over all served statements' read-sets; 31 skeletons capped at 50,000 nodes.
  The adversarial check before this commit found that its first version never hashed the
  constructors (an operator-precedence slip), and read "constructors separate almost no classes".
  Fixed and re-run; the type-only and body figures did not change.
- `m4_m7_core_lengths.py`, over all served rows.

**Owed:**
- the Lean re-check with definitions opaque (§6.3, after B-7);
- pilot pass@32 arms for C6 and D1/D7 (route through `experiment-spec`; not registered);
- M5, Prop-valued `def` heads;
- M10, the folded AUC of "slot carries an equation";
- the relational cone (equations, constructors, projections, instance relations) and identity by
  relations, never measured: only the `type_refs` cone has been (C9).

## 9 · What this does not claim

- It does not claim the thesis is wrong. It locates where it holds by measurement and where it
  needs a rule.
- No figure here is a model result. Every count is a property of the database.
- M2 and M6 are a cluster sample, and their classifier is the view's own (FR-10).
- Token counts are structural (one per index, local, word or symbol); no tokenizer ran.
- Everything is Mathlib-only. FLT's density differs: TOK reports 3.62 dotted suffix pieces per row
  for FLT definitions and 16.29 for FLT theorem shims, against Mathlib's 2.23, on 60,000 v5c rows
  (TOK:332-334).

## 10 · The draft rows at a glance

| row | what it does |
|---|---|
| 8 | records rulings A2 and A3 and fixes the Definitions errata; no new rule |
| 9 | Q1: the kernel term is the statement of record, faithful means identity, the row check uses the kernel type |
| 10 | Q2: the L0 print only; names never served; index tokens; the view spec declares the index policy and the cutoff |
| 11 | a new Article 14: the target is read, the proof is written, the context is related; a new violation clause; depth on the stored graph; Article 8 poses the same cutoff |
| 12 | concepts as statements: definitions by defining equations, structures and classes by constructor and projection types, instances as relations; slot content a function of the constant alone; Article 3(a)1 narrowed to what is checked |
