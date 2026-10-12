# Tree-structured proofs: specification (X-064, M5)

**Status: COMPLETED DRAFT, 2026-10-12, node1. Every design choice here is a PROPOSAL for the
maintainer to rule on.** The skeleton (`53b235a`, branch `exp/tree-feasibility`, 2026-10-11) was
written before M0–M4 had any number, and every decision that depended on a measurement carried a
`TODO(Mx)` marker. This revision fills each marker from the measured artifacts. Nothing here is
adopted, nothing is a `gates.toml` row, and the guide values and kill criteria in §8 are
**report-only**. The measurements and their guide values are defined in the approved plan
(`~/.claude-main/plans/encapsulated-weaving-lollipop.md`) and in `plan/EXPERIMENTS.md` row X-064.
The feasibility report is `doc/tree-proofs-feasibility-2026-10-12.md`. Appendix A maps each former
marker to the figure that filled it.

**The artifacts every figure below comes from** (all on node1; `/data/scmd/data/x064` is a symlink
to `~/ssd-scmd/data/x064`):

| measurement | artifact | reducer (this branch) | committed doc |
|---|---|---|---|
| M0 | `/data/scmd/data/x064/m0.json` | `tools/measure/x064_m0.py` | `doc/x064-morning-2026-10-12.md` §1 |
| M1 | `/data/scmd/data/x064/m1.json` | `tools/measure/tree_census.py` | morning report §3 |
| M2 (R1/R2) | `/data/scmd/data/x064/full-v2/summary.json` | `tools/measure/tree_fullcorpus.py` | `doc/tree-fullcorpus-r1r2-2026-10-11.md` |
| M2b (mutants) | `/data/scmd/data/x064/m2_mutants.json` | `tools/measure/tree_mutants.py` | `doc/tree-mutants-r1-2026-10-12.md` |
| M3 | `/data/scmd/data/x064/m3.json` | `tools/measure/tree_goals.py m3` | `doc/tree-goals-holes-m3m4-2026-10-12.md` |
| M4 | `/data/scmd/data/x064/m4.json` | `tools/measure/tree_goals.py m4` | same |

The feasibility report re-ran all six reducers on 2026-10-12 and found every output identical to
the committed artifact (its §0 and §6).

**What is proposed (the maintainer's proposal of 2026-10-11, restated).** Generate the proof as a
Lean **surface `Syntax`** tree (a DAG once binder back-edges are added) rather than as a flat cst2k
id stream. The pieces:

- grammar constructors instead of tokens;
- an embedding of the proof status, meaning the goal at each hole;
- subtree masking, where a mask hides a node and everything below it, decoded along a partial order;
- compiler feedback from elaborating partial proofs whose holes are written as `?_`.

**Why it was on the table.** On the 881-target floor complement of `[S43f]`, most draws fail before
Lean checks any proof content (`doc/s43f-cases-2026-10-11.html`, "How the draws fail"): decode
errors (41% of complement draws), Lean parse errors, and names used as tactics. The plan gives these
as about 41% / 20% / 6%.

**What M0 changed about that motivation.** Sequential commitment on the flat stream
(`max_take_per_step = 1`, 512 steps) removes **80.6% (seed 1) and 77.2% (seed 2)** of the syntax
failures (decode + parse) of the default sampler, on the same 200 complement targets and the same
card (`m0.json`, `seeds.<s>.settings.seq.all.syntax_error_rate.relative_reduction`). The class
"tactic keyword elaborated as a term" falls from 0.0210 to 0.0003 (seed 1) and from 0.0246 to 0.0009
(seed 2) (`tactic_as_term_rate`). What is left after sequential commitment is mostly **meaning**:
0.733 / 0.726 of draws are rejected by elaboration for reasons other than parsing, against
0.109 / 0.126 parse errors and 0.016 / 0.028 decode errors (`mix_variant`). So **the tree can no
longer be motivated mainly by syntax**. This spec therefore motivates it by **goal feedback and
localised repair (C3)**, and keeps validity by construction as a secondary property.

**What this document is not.** It is not a design commitment, and it does not price a training run.
§6 states plainly that the proposal moves SCMD toward tree-autoregression, and §8 states what would
kill it.

---

## 1. Representation

### 1.1 The object

The proof is the `Syntax` that Lean's parser produces for the text after the declaration's value
separator. That text is a `term`, and a `by` block is a `term` whose child is a `tacticSeq`. The tree
is taken **at the declaration's own token table**, because Lean's token table is mutable inside a file
(`doc/integration-candidates.md` B3, `:165`). So the tree, and the constructor set it is written in,
are facts about the pin (mathlib at v4.33.1, library `/data/scmd/lean/library-v4.33.1`) and about the
scopes the declaration opens. They are not facts about "Lean". M1 measures how much this matters:
**473 node kinds are declared `scoped`/`local`**, with 19,578 occurrences in 6,727 of the 186,012
gold trees (`m1.json`, `scoped_kinds`; its `scoped_summary.rows` 8,738 sums each kind's tree count). A tree exists only in its module's context.

Lean's `Syntax` has four shapes (`syntaxJson`, `~/scmd-bench-probe/lean/scmd-export/ScmdExport/Dag.lean:118`):
`node kind args`, `atom val`, `ident raw val preresolved`, `missing`. The oracle's syntax mode
(scmd-bench-tree `exp/proof-syntax`, `7121862`) emits the tree with UTF-8 byte positions. **The
model's tree carries no `SourceInfo`** (§2): the canonical print is a function of the tree alone.
Positions are kept only in the oracle's output, where §5's error localisation needs them to map a
Lean message to a node of the printed text.

### 1.2 Node kinds as constructors

- **One constructor per `SyntaxNodeKind`** in a top-K vocabulary, plus an **escape** (below). The
  output alphabet of the tree decoder at an expandable hole is this constructor set, plus the leaf
  classes of §1.4.
- **Atoms inside a node are not emitted when the slot determines them.** M1 defines a slot as (the
  nearest non-`null` ancestor's kind, the child index, list indices folded) and calls it determined
  when the whole corpus shows one constructor there. Of 4,693 slots, **3,289 are determined**
  (`m1.json`, `n_determined_slots` / `n_slots`). Of the 3,376,388 atoms in the corpus, 3,281,706 are
  keywords or punctuation, and **3,169,003 of those (96.6%) sit at a determined slot**, so they are
  not decisions (`all.atoms`). `by`, `:=`, `[`, `,` and `=>` follow from the kind.
- **The residue is the choice atoms**: atoms at a slot with more than one spelling. M1 finds **4 such
  slots** (`choice_atom_slots`): `fun`'s arrow (`↦` 32,700 / `=>` 30,942), `group`'s separator
  (`:` / `|` / `.`), and the two structure-instance field separators (`,` / `;`). They carry 112,703
  atoms (`all.atoms.keyword_or_punct_choice_slot`). Each is one atom-choice leaf.
- **Vocabulary size (M1).** 1,348 distinct kinds over all 186,012 gold trees (`all.n_distinct_kinds`).
  Coverage of node occurrences: **56 / 252 / 610 / 1,063 kinds for 90 / 99 / 99.9 / 99.99%**
  (`all.coverage_kinds_for_occurrence_frac`). On the 1,000 `[S43f]` test targets alone, 384 kinds
  occur. Ranked by corpus frequency, 619 kinds cover 99.9% of the test targets' node occurrences; the
  351 in `test1000_rows.coverage_kinds_for_occurrence_frac` ranks kinds by the test set's own
  frequency, a vocabulary fitted to the evaluation set. **The guide (≤ ~500 kinds at 99.9%) is missed on
  the whole corpus (610) and on the test population (619)** (corrected 2026-10-12 by
  `doc/tree-proofs-feasibility-check-2026-10-12.md`, row 73). Coverage by vocabulary size:

  | top-K kinds (corpus ranking) | node occurrences covered, corpus | whole proofs fully covered, corpus | whole proofs fully covered, test 1,000 |
  |---|---|---|---|
  | 300 | 0.993313 | 0.925698 (172,191) | 0.907 |
  | **500** | **0.998231** | **0.975453 (181,446)** | **0.968** |
  | 1,000 | 0.999854 | 0.997043 (185,462) | 0.998 |

  Source: `m1.json`, `all.coverage_rows_fully_covered_by_topK` and
  `test1000_rows.coverage_rows_fully_covered_by_topK`. The node-occurrence column is a cumulative sum
  over `m1.json`'s `all_kinds_ranked`, computed for this spec (a few lines of Python, not a
  committed reducer).
- **Where the tail comes from.** 889 kinds are mathlib's (2.47% of occurrences), 414 core, 24
  batteries, 21 aesop (`all.origin_kinds`, `all.origin_occurrences`). The 473 scoped kinds above
  belong to the mathlib tail. The tail is notation.
- **Tail policy (proposal).** Top-K kinds plus an **`⟨other-kind⟩` escape** whose subtree is emitted
  as a flat cst2k span under X-063's l1 grammar (the §1.3 overflow encoding). Refusing the rows
  instead would drop 2.5% of the corpus at K = 500 and 0.3% at K = 1,000. **K = 500** is the proposed
  default; **K = 1,000** is the alternative for the maintainer (feasibility report §7, decision 3).
  `biagiola2026alignment` (§7) warns that an incomplete constrainer can be worse than none, so the
  escape must be a full fallback, not a refusal.

### 1.3 Variable arity

Lean's `many`, `sepBy` and `many1` produce `null` nodes with a variable number of children. M1
measured them directly:

- **Only two non-`null` kinds have variable arity**: `group` (arity 0/1/2) and
  `Lean.Parser.Term.inferInstanceAs` (2/3) (`variable_arity_kinds`). Every other kind has a fixed
  arity, so its children are fixed holes.
- **328 slots hold a variable-length `null` list** (`variable_length_null_slots.n`). The largest:

  | list | occurrences | length distribution |
  |---|---|---|
  | application arguments (`Term.app`, child 1) | 504,330 | 1: 305,000 · 2: 139,173 · 3: 38,392 · ≥ 4: 21,765 · max 35 |
  | tactic sequence (`tacticSeq1Indented`) | 207,462 | one tactic in 102,203; elements and separators alternate; max 79 children (40 tactics) |
  | `rwRuleSeq` rules | 88,240 | one rule in 35,644; long tail |
  | optionals (`optConfig`, `rwRule`'s `←`, `simpLemma` modifiers, `Termination.suffix`) | 149k–212k each | length 0 or 1 |

  Source: `m1.json`, `variable_length_null_slots.top`.
- **Proposal: explicit lengths.** Every list slot gets an **arity head**: the parent's expansion
  predicts the list's length, bucketed, and opens that many sibling holes. An optional is a list of
  length 0 or 1. This is how M1's decision counts treat lists (one decision per `null`). A cons-list
  is rejected for terms, because it makes depth grow with length. The tactic sequence keeps an
  explicit length too, and §4.2 chains its elements.
- **Overflow**: a list longer than the top bucket, or one under an escaped kind, is a flat span.
- **Separators are determined** by the list kind (they are among the determined atoms above), except
  the structure-instance separators listed as choice atoms.

### 1.4 Leaves (atoms of meaning)

M1 counts **2,037,854 free leaves** in the corpus: 1,943,172 free identifiers (every identifier
except `hygieneInfo`'s anonymous one) and 94,682 literal atoms (`m1.json`, `all.atoms`). By class:

| leaf class | count | share of free leaves | share of free identifiers | how it is emitted |
|---|---|---|---|---|
| **local** (a binder, or a use of a bound variable) | 1,031,707 | 0.5063 | 0.5309 | a canonical `x₀…x₆₃` / `h₀…h₆₃` row (Article 4), see §1.5 |
| **global** constant | 738,832 | 0.3626 | 0.3802 | a **BASE pointer** (slot `j`, ids `[V_out, V_out + k_max)`) if the constant is in BASE, else a **core token** (`[V, V_out)`), or `⟨self⟩` |
| **field** (generalized field notation, `h.trans`) | 153,174 | 0.0752 | 0.0788 | a field-name leaf in `[0, V)`, resolved by Lean against the head's type |
| other (named arguments, universes, aesop features, unresolved) | 19,459 | 0.0095 | 0.0100 | syntax words in `[0, V)` (D6 vocabulary) |
| **literal** (numerals, strings) | 94,682 | 0.0465 | — | a leaf sequence, one symbol per character |

Sources: `m1.json`, `all.ident_classes`, `all.ident_classes_frac_of_free`, `all.atoms`; the "share of
free leaves" column divides by 2,037,854. On the test 1,000 the identifier split is
0.497 / 0.416 / 0.077 / 0.010 (`test1000_rows.ident_classes_frac_of_free`). The finer split
(`all.ident_fine`) has 739,662 local uses against 277,622 local binder names, and 731,834 constant
references.

The `IdLayout` ranges are those of v5e (`scmd/data/view/assemble2.py:429`, view design
`~/LeanDLLM-v5e-train/doc/v5e-view-design-2026-10-04.md` §2, §4). INDEX tokens (`η`, `⟨c⟩`) are
**never** emitted, as in v5e.

**The l1 grammar's NAME class becomes a leaf type.** A hole that Lean's grammar marks as an
identifier position can take only identifier leaves. A tactic-position hole takes only tactic
constructors. "Name used as a tactic" therefore cannot be written: it is **unreachable rather than
unlikely**, the `yang2019astactic` property (§7). M0 shows that on the flat stream sequential
commitment already makes it rare (0.0003 / 0.0009 of draws); the tree makes it impossible.

**The encoder side does not change.** Target and slot views stay cst2k flat streams with index
tokens. Only the proof stream becomes a tree. The pointer head's target set, `[vocab; pointer]`
(R9), is preserved: at a global-identifier hole the decoder ranks pointers, core tokens and
`⟨self⟩` against each other, as it does today.

### 1.5 Binder back-edges (tree to DAG)

A local leaf refers to the node that introduced it. Two representations:

- **(i) Canonical index rows (today).** The binder table names locals `x₀, x₁, …` in introduction
  order, and the leaf is the row.
- **(ii) A pointer to the binder node** (`kogkalidis2024quill`: *"substituting the de Bruijn index
  with a pointer to the node introducing the referent."*). A local can then only point at a binder in
  scope.

Scope differs by sublanguage: term binders scope over their subtree; tactic binders (`intro`,
`obtain`, `have` in tactic mode) scope over the **later siblings** of the same `tacticSeq` and their
descendants.

**Hygiene (M2).** R1 holds under strict `Syntax.structEq` on all 186,012 gold trees with printer v2
(§2), and `structEq` compares identifiers including their macro scopes. So **no gold proof's round
trip depends on a macro-scoped name surviving the canonical print.** The corpus has 269,451
anonymous `hygieneInfo` identifiers in 69,853 trees (`m1.json`, `all.ident_fine.hygieneInfo_anonymous`,
`all.wrappers.hygieneInfo`). They are parser-internal and are re-inflated, not emitted (§1.7).

**Proposal: (i) for the first build**, because it is what v5e trains on and the binder table exists.
M1 measures 277,622 local binder names against 739,662 local uses (`all.ident_fine`), about 2.7
uses per binder. **Not measured**: binder nodes per proof (median, p99) and the share of local uses
whose binder is a tactic-sequence sibling rather than an ancestor. These decide whether (ii) is worth
its extra id space. They are a follow-up census over the same raw trees, not a blocker.

### 1.6 Layout and whitespace

`Syntax` without `SourceInfo` carries no layout. The cst2k byte-exact layout guarantee is therefore
**given up for the proof stream** and replaced by §2's canonical form: the verified text is the
canonical print, not the source text. M2 shows this costs nothing in acceptance (R2 = 1.0). The print
is byte-identical to the stored source in 113,450 of 186,012 rows (0.610), which the maintainer ruled
is not required (`doc/tree-fullcorpus-r1r2-2026-10-11.md`, v2).

### 1.7 Wrappers: what the model emits and what is restored (M2b)

M2b removed parser-internal wrapper nodes from 2,000 gold trees and asked whether the printer, alone
or after Lean's parenthesizer, gives the tree back (`m2_mutants.json`, run v7):

| wrapper | trees holding it (corpus) | R1 after removal, printer alone | R1 after removal, parenthesizer path | proposal |
|---|---|---|---|---|
| `paren` (grouping) | 66,407 (0.357) | 0.013928 (10/718) | **0.998607 (717/718)** | **drop**: the parenthesizer restores it |
| `paren` scoping a cdot function, `(· + 1)` | 2,052 (0.011) | — | scope lost in 7 of 22 sampled (0.318) | **keep** as a node kind (or a distinct `cdot-scope` kind) |
| `hygieneInfo` | 69,853 (0.376) | 0.025199 | 0.025199 | **re-inflate** from a per-kind arity table |
| empty `optConfig` | 92,590 trees hold an `optConfig` | 0 | 0 | **re-inflate** |
| empty `null` | every tree (24,529 removed in the 2,000) | 0 (the formatter throws on every tree) | 0 | **re-inflate** |

Corpus counts come from `m1.json` (`all.wrappers`) and `m2_mutants.json` (`paren`: 66,407 trees and
230,590 parens; 2,052 trees and 2,655 parens scoping a cdot). Removing an empty `optConfig` is the
dangerous case: in 1,022 of the 1,026 trees the formatter **silently** truncates the tactic block
(`mpr h₁ := by`), with no error (`doc/tree-mutants-r1-2026-10-12.md`).

**Proposal.** The model's tree omits grouping parens, `hygieneInfo`, empty `optConfig` and empty
`null` nodes. A deterministic **re-inflation pass** keyed by node kind restores each kind's fixed
arity. M1's finding that only two kinds have a variable arity is what keeps that table small. Then
Lean's parenthesizer, with the M2b repairs and guards (`Mutate.lean` on scmd-bench-tree
`exp/proof-syntax-mut`, `ce5f085`), restores the parens, and printer v2 prints. **The re-inflation
table is not built and not measured.** It is the first engineering item if the tree is pursued
(feasibility report §7, decision 4).

---

## 2. The canonical form and its bijection (M2)

**Definitions.**

- `parse : Text → Syntax`: Lean's parser at the declaration's token table.
- `print : Syntax → Text`: **printer v2** (scmd-bench-tree `exp/proof-syntax` `7121862`,
  `lean/scmd-oracle/ScmdOracle/Print.lean`). It **strips all `SourceInfo` before formatting**, so the
  print depends on the tree alone. Lean's formatter would otherwise read the original whitespace and
  comments from an atom's `SourceInfo`, which a model's tree does not have.
- **The canonical form of a gold proof `p`** is `c(p) = print(parse(p))`.

**The maintainer's two rules** (plan, "M2 = exactly two rules"):

- **R1**: tree → text → tree is the identity: `parse(print(T)) ==_structEq T`.
- **R2**: gold → tree → printed text is accepted by the kernel-mode row check.

Nothing else is required: no text → tree → text identity, and no byte identity.

**Measured (M2), whole v5e corpus, the 186,012 `ok` rows of release-b5:**

| printer | R1 | R2 | joint | failures | source |
|---|---|---|---|---|---|
| v1 (Lean's `ppCategory` as is) | 0.994683 (185,023) | 0.994855 (185,055) | 0.994683 | 989 | `/data/scmd/data/x064/full/summary.json` |
| **v2** (`7121862`, `SourceInfo` stripped) | **1.0** (186,012) | **1.0** (186,012) | **1.0** | **0** | `/data/scmd/data/x064/full-v2/summary.json` |

All 989 v1 failures were printer defects, in seven mechanisms (553 `;` line breaks, 400 missing
antiquotation formatters, 26 identifier escapes, 6 trailing separators, 4 others). v2 repairs each
with a general rule and has **no regression** (`v2_vs_v1.regressions = 0`)
(`doc/tree-fullcorpus-r1r2-2026-10-11.md`). The guide (≥ 0.99) is met on the whole corpus, not only
on the 1,000 + 20,000 sample the plan asked for.

**R1 on trees that never came from text (M2b).** A model builds trees the parser never produced. On
mutants of 2,000 gold trees (seed 20261012), R1 with the printer alone and with the parenthesizer
path (`m2_mutants.json`, v7):

| mutation | n | printer alone | parenthesizer path |
|---|---|---|---|
| `id` (control) | 2,000 | 1.000000 | 1.000000 |
| sibling `swap` | 2,380 | 0.955882 | **0.996218** |
| `graft` from another proof | 6,178 | 0.857235 | **0.994497** |
| `list_drop` | 2,368 | 0.999155 | 0.999155 |
| `list_dup` | 2,418 | 0.996691 | 1.000000 |

Most printer-alone failures are trees that need a paren the parser would have produced. So **the
print pipeline for a model's tree is: re-inflate (§1.7) → parenthesize (with the M2b guards) →
printer v2.** Type-correctness of mutants was not asked for and was not measured.

**Scope of the claim.** R1 and R2 are measured on v5e's mathlib-only corpus at the v4.33.1 pin.
v6a's measurement belongs to scmd-lead (a post-P5 sidecar that ports `7121862`). A corpus with a
different token table needs its own run.

---

## 3. Proof status: the goal at each hole (M3)

**What it is.**

- At an **expandable tactic hole**: the list of goals the next tactic faces (`TacticInfo.goalsBefore`).
- At a **term hole**: the expected type, which `?_` reports as the goal of a new metavariable.
- After a tactic: `goalsAfter`, which is the next sibling's `goalsBefore`.

**Proposal: goals at TACTIC nodes only**, for training and for feedback. Term holes get no goal,
because §4 generates terms whole inside a tactic and M4 shows that term holes elaborate unreliably
(§5).

**Measured (M3), 21,000 gold proofs (1,000 test + 20,000 train, seed 20261011)** (`m3.json`,
`populations`):

- **Coverage 1.0**: every `TacticInfo` of the 11,361 proofs that have one carries goals before and
  after, with **0** pretty-printing failures (`coverage_pp`). The stronger item-level check (every
  written tactic has a goals entry at its range) gives 0.99956: six `positivity` items in five train
  proofs miss (`coverage_items`).
- **Term-mode share**: **9,639 of the 21,000 proofs (0.459)** have no `TacticInfo` at all, and **376
  of the 1,000 test proofs (0.376)** (`n_term_mode_no_tacticinfo`). For those proofs the status
  channel reduces to the root's expected type, i.e. the target, which the encoder already reads.
- **Goal size, in cst2k ids** (distinct goals; an identifier counts as one name slot, as in the proof
  stream):

  | population | p50 | p90 | p99 | max | summed over a proof's distinct goals, p50 / p90 / p99 |
  |---|---|---|---|---|---|
  | test | 89 | 235 | 436 | 591 | 254 / 1,868 / 8,975 |
  | train | 82 | 182 | 337 | 5,091 | 195 / 1,183 / 5,027 |
  | all | 82 | 186 | 345 | 5,091 | 198 / 1,214 / 5,292 |

  Goals open before a tactic: mean 1.075, and exactly one goal in 0.938 of cases
  (`goals_per_tactic`, all). Distinct goals per proof: p50 3 (all), 4 (test). 7.2% of goal strings
  contain `⋯`, an elided proof term (`goals_with_elided_proof_term`).
- **Goals almost never name a BASE premise**: 72 of 60,479 distinct goals (0.0012) contain a BASE
  premise's full name, and 1,565 (0.026) contain a dotted suffix of one (`base_mention`). **A goal
  embedding is not a substitute for BASE pointers.**

**Budget.** One goal fits beside `Ly = 512` at p99 (345 ids). The **sum over a proof's goals does
not**, at the tail (p90 1,214, p99 5,292). So the proposal is **per-hole attachment**: each open
tactic hole reads only its own `goalsBefore` (mean 1.075 goals) as a cross-attention memory entry
beside the slot memory, truncated at a budget still to be chosen (p99 = 345 ids suggests 384).
Splicing all of a proof's goals into the decoder's sequence is ruled out by the p90.

**Train/test asymmetry (M4).** At sampling time the goals come from Lean, on a partial proof that may
have drifted from gold. M4 measures the in-distribution upper bound: on gold cuts, a tactic-tail
hole's goal equals the gold `goalsBefore` at that node for **0.9953** of 422 holes (`tac_tail`) and
0.9918 of 122 (`tac2`), whitespace-normalised (`m4.json`, `hosts.node1.by_family`). On drifted
partial proofs there is no gold to compare with. That remains the central risk of the status
channel.

**Encoding.** A goal is rendered **through the v5e type view**: constants become index tokens
`η_π(c)` or core tokens, with the same injection π as the example's target and slots, and locals
become their canonical rows. The M3 sizes above were measured on the goal's text with names as name
slots; the view rendering's length is a follow-up measurement.

---

## 4. Masking, the forward and reverse process, and what stays "diffusion"

### 4.1 State space

A state is a tree whose nodes are **revealed** or **masked**. A mask hides a node and everything
below it, so the revealed set is an ancestor-closed subtree containing the root, and the masked
region is a set of **frontier holes**. A masked subtree has no positions until its root constructor
is chosen. Generation is therefore **top-down expansion**, and the number of sequential steps is at
least the depth of the tree.

**Measured (M1)**, per proof over the 186,012 gold trees (`m1.json`, `all.per_proof`):

| | p50 | p90 | p99 | max |
|---|---|---|---|---|
| depth | 10 | 21 | 32 | 64 |
| nodes, incl. `null` | 21 | 108 | 440 | 3,469 |
| kinds, excl. `null` | 11 | 61 | 265 | 2,200 |
| cst2k proof tokens | 13 | 77 | 288 | 511 |
| **decisions, pruned** | **20** | **108** | **451** | 3,550 |

Over the corpus there are **1.2944 decisions per cst2k token after pruning (1.5736 naive)**:
7,333,210 decisions against 5,665,143 tokens, over the 178,717 rows that tokenize
(`all.decisions_vs_tokens`); 1.2559 on the test 1,000. **A tree has more choices than the flat stream
has tokens.** Its gain, if any, is validity by construction and goal feedback, not a shorter output.

**The minimum sequential depth is about the flat proof's length.** The median tree needs at least 10
sequential expansions. The median flat proof is 13 cst2k tokens, and M0's sequential sampler commits
one token per step. So on the median proof a top-down tree decoder is not materially more parallel
than the flat sequential sampler, and it is less parallel than the default flat sampler, which
commits a short proof in about one step. **Frontier width was not measured.** It is the follow-up
census that would give the maximum parallelism.

### 4.2 The partial order

Proposal:

1. **parent ≺ child** (forced by §4.1).
2. **Terms are generated whole inside a tactic.** A tactic's term arguments are not separate frontier
   holes for feedback (§5). They are expanded inside the tactic's own generation, in parallel across
   arguments (application arguments, anonymous-constructor components, `simp [..]` entries), and the
   tactic is checked only when it is complete.
3. **The tactic sequence is a chain: `t_i ≺ t_{i+1}`.** The goal `t_{i+1}` faces is `t_i`'s
   `goalsAfter`, and tactic binders scope forward (§1.5). This is the only order under which M4's
   reliable holes (tactic tails, 0.992) exist at every step.
4. **Focus blocks are unordered**: `·` bullets and `case` alternatives after a goal split each own one
   goal and are parallel.

**M0 on rule 3.** Sequential commitment on the flat stream removes 77–81% of syntax failures and
roughly triples pass@1 (0.0457 → 0.1425, seed 1; 0.0316 → 0.1194, seed 2) at no training cost
(`m0.json`). A strict chain therefore costs nothing that ordering has not already been shown to buy.
The relaxed variant (later tactics revealed before earlier ones, without goals) is dropped: it gets
no hole goals. M4's `tac_mid` diagnostic, which replaces one non-last tactic and keeps the rest,
elaborates in **0.0** of 119 cuts, because the tactics after the hole run on the wrong goal
(`m4.json`).

### 4.3 Forward process

Draw a **random linear extension** σ of `≺` over the gold tree's `n` nodes. Draw `m ~ U{0, …, n−1}`.
Reveal the first `m` nodes of σ and mask the rest. The revealed set is an order ideal of `≺` by
construction. Under rule 2, nodes inside one tactic's terms are ordered only by parent ≺ child; under
rule 3, the tactic items are a chain.

### 4.4 Loss and the analogue of `1/t`

v5e trains a `1/t`-weighted masked cross-entropy over `[vocab; pointer]` (`scmd/model/objective.py`,
`t_weight = "inv_t"`). Its correctness check is the identity `E_t E_q[(1/t)·Σ_masked c_i] = Σ_i c_i`
(`objective.py:30`).

**The one-node estimator (exact).** For a fixed σ, let `ℓ_i = −log p(x_{σ_i} | x_{σ_<i}, goals)`.
Score only the **next** node σ_{m+1}, with weight `n`, for `m ~ U{0, …, n−1}`. Then
`E_m[n · ℓ_{m+1}] = Σ_i ℓ_i`, the any-order autoregressive negative log-likelihood along σ, and the
average over σ gives the any-order bound. This holds by the uniformity of `m` alone. Its cost is one
scored node per example.

**Open: the multi-hole estimator.** Scoring every frontier hole needs, for each hole, the probability
that it is the next node of a uniformly random linear extension given the revealed prefix. That
probability is not uniform over the frontier in general. Until it is derived and tested, the
one-node estimator is the proposal. Either way, an `[S10]`-style identity test, analogous to
`objective.py:30`, must fail if the weight and the forward process disagree.

- Goals are conditioning (§3) and are never scored.
- The legality mask at a hole (its syntactic category, §1.4) is a mask over a single frontier node,
  so `dang2026automatadiffusion`'s objection to per-position masking on a flat canvas does not apply
  in the same form (§7).

### 4.5 Reverse process (sampling)

Start from the root hole. At each step, expand part of the frontier: the next tactic of each open
chain (rule 3), each focus block in parallel (rule 4), and a tactic's terms whole (rule 2). Rank by
confidence, as `ConfidenceSampler` does today. Stop when the frontier is empty. Two properties differ
from the flat sampler:

- **No length to choose.** `<pad>`, `<eos>` and their failure modes (R10; GAP-M3-005) have no
  counterpart.
- **Every intermediate state renders as Lean text with `refine ?_` at the open tactic holes**, through
  §1.7's pipeline. This is what makes §5 possible.

### 4.6 What remains "diffusion"

What stays diffusion-like: training over random linear extensions; parallel commitment across focus
blocks and term arguments; remasking a revealed subtree (§5). What is lost: revealing a late tactic
before an earlier one, which is the specifically non-autoregressive capability of a flat MDLM. Under
the proposed chain, the tactic level **is** autoregressive. §6 states the consequence.

---

## 5. The denoise and Lean feedback loop (M4)

**The loop, per draw.**

1. Render the current partial tree (§1.7). Every open tactic hole is written `refine ?_`, with one
   `· refine ?_` per goal when more than one goal is open, as M4's `tac_tail` cut does. **Never
   `sorry`**, because rowcheck accepts `sorry` silently.
2. Elaborate with `rowcheck` `"mode": "syntax"` and holes. Read back the goal at each `?_` (it feeds
   §3) and every non-hole error with its position.
3. **Error localisation.** Map each error position to the smallest node of the **printed** text whose
   range contains it, remask that tactic's subtree, and down-weight the choice that produced it.
4. Expand the frontier (§4.5) conditioned on the new goals. Repeat until the frontier is empty and
   elaboration reports no error, or until the step budget runs out.
5. **Every check has its own wall-clock and heartbeat limit.** M4 found that `repeat refine ?_` and
   `repeat apply ?_` never terminate, because the body never fails. Each held a worker past the 600 s
   module timeout, twice (`/data/scmd/data/x064/m34/out/hang/`), and no heartbeat limit bounds them.
   A sampling loop will generate such proofs.

**Measured: does "only hole diagnostics" hold on correct prefixes?** On 1,531 cuts of 300 gold test
proofs (seed 20261012; `m4.json`, `hosts.node1.by_family`; node1 and hyperlolipop agree on all 2,289
outputs):

| cut | n | elaborates with only hole diagnostics (strict) | hole goal = gold goal |
|---|---|---|---|
| **tactic tail → `refine ?_`** | 389 | **0.9923** | 0.9953 (422 holes) |
| two tactic tails | 61 | 0.9508 | 0.9918 |
| one term → `?_` | 639 | **0.4742** (0.640 with the better of `?_` and `_`) | — |
| all six families | 1,531 | 0.6244 | 0.940 |

The guide (≥ 0.95) is **met at tactic granularity and missed at term granularity**. A `?_` is a
synthetic-opaque metavariable that unification never assigns, so any implicit argument that would be
inferred through the cut term stays open. A later tactic that consumes the term fails downstream (265
of the 711 non-hole errors), and some hole types are undetermined (124). This is why the proposal
puts holes, goals and feedback at tactic granularity only (§3, §4.2).

**Cost model (measured inputs).**

    wall_feedback ≈ N_targets × D × R × latency / W   (+ module loads, once per module per pass)

- `latency`: the M4 headline **mean** `request_ms`, failing tail included: **681 ms on node1**
  (p50 90, p90 742, p99 17,653) and 585 ms on hyperlolipop (`m4.json`, `cost_model`). With the module
  loaded, the clean median is ~25–31 ms of elaboration (`elab_ms` p50). **The tail prices the loop,
  not the median**, and a per-check cap moves it toward the clean distribution.
- `W = min(cpus, floor(cap / p90 RSS))`. Worker peak RSS: p90 1,474 MB, max 1,818 MB. **Memory does not
  grow with requests** in one loaded worker: 100 checks peak at the same RSS as 1.
- Module loads: 653 modules for the 1,000 test targets, 1.84 CPU-h per pass on node1.

| pool | W | checks/s | 1,000 targets × 32 draws × 1 / 4 / 16 rounds | × 128 draws × 1 / 4 / 16 |
|---|---|---|---|---|
| node1 CPUs 16–31, 24 GB | 16 | 23.5 | 0.49 / 1.63 / 6.17 h | 1.63 / 6.17 / 24.33 h |
| one 24-CPU remote, 56 GB | 24 | 35.2 | 0.33 / 1.09 / 4.11 h | 1.09 / 4.11 / 16.2 h |

Source: `m4.json`, `cost_model.node1.table` and the remote rows. The skeleton's placeholder `W ≤ 6`
assumed ~4 GB per worker; the measured ~1.5 GB allows 16 workers within 24 GB.

**Cheaper fallback**: elaborate only the completed tree, and use step 3's localisation for one repair
pass (C3's loop), at `D × (1 + repairs)` checks per target.

**Snapshot reuse** (`shen2026snapshotting`, §7). M4 measured with the module loaded and found that
amortisation dominates: 5,100 ms per request at 1 request per loaded module, against 295 ms at 100
(node1, median over 12 modules; `m4.json`, `amortisation`). A loop must keep the module loaded across
all of a target's draws and rounds.

---

## 6. What C1, C2 and C3 become

**The honest headline: this moves SCMD toward tree-structured autoregression.** Top-down expansion
forces at least `depth` sequential steps (median 10, §4.1), and the proposal chains tactic sequences
(§4.2). Under the chain, the tactic level is autoregressive. What remains of diffusion is listed in
§4.6.

- **C1 (selection and arrangement over a presented set).** *Selection* is unchanged: global
  identifier holes still rank BASE pointers through the pointer head (§1.4). *Arrangement* moves from
  positions in a flat block to constructors in a tree, with order freedom only across focus blocks
  and term arguments. **C1 stops being an argument for diffusion over AR** and becomes an argument
  for a structured action space.
- **C2 (repetition tolerance, R_D\* ≈ 513).** A model trained on random linear extensions of a
  chain-heavy order is close to an AR model. Whether it inherits masked diffusion's tolerance of
  repeated epochs is **unmeasured**, and the spec claims nothing. `du2026a3` is the relevant
  challenge: its note quotes *"A3 outperforms diffusion-based models while maintaining flexible
  decoding"*, and frames diffusion's single-step dependency as one that *"limits modeling depth and
  often yields lower sample quality and stability than autoregressive (AR) models"*. The note also
  records that A3 is not evaluated in the repeated-epoch regime C2 is about.
- **The R4 history binds the reading.** On the matched pilot pair, the AR arm beat SCMD at verified
  pass@1: **0.18125 against 0.10750, McNemar exact p = 0.0347** at 200 × 4 (`config/gates.toml`, the
  retirement block above `[S17]`, pre-registration row 16). SCMD failed to parse at **3.15–3.86×**
  the AR arm's rate (`plan/TO-PLAN.md:488`). R4 was retired as mis-specified on 2026-08-11, but the
  paired evidence still reads against SCMD on that metric. **M0 now adds a within-SCMD version of the
  same finding**: making the flat sampler commit one token at a time, i.e. making it more
  autoregressive, cuts syntax failures by 77–81% and triples pass@1. A tree decoder that recovers
  syntax by becoming more autoregressive is **consistent with** that evidence and does not rebut it.
  Any tree comparison must include **two controls**: the flat sequential sampler (M0's `seq`, the
  incumbent) and a fixed-order tree-AR arm (the same tree, constructors and status channel, decoded
  in one fixed linear extension). Without them a gain cannot be credited to the tree, or to its
  diffusion-like parts. `zhong2026parallelism` is a second headwind: its note records that MDLMs
  underperform comparable AR systems, attributed to *"weakened inter-token dependencies in parallel
  probabilistic modeling"*, and that it is not a from-scratch, set-conditioned study.
- **C3 (localised, verifier-guided repair).** This is **the claim the proposal strengthens most, and
  after M0 it is the main motivation.** M3 and M4 show that the payload exists and is cheap at tactic
  granularity: goals at every tactic (coverage 1.0), a tactic-tail hole that elaborates in 0.992 of
  cuts with the right goal in 0.995, and a ~31 ms median per check with the module loaded. Under §5 a
  Lean error maps to a tactic subtree, and remasking that subtree is a native state of §4.1.
  `kapur2024syntaxtrees` is the precedent for edit-under-validity with search; its note's caveats
  bound the transfer (a small graphics CFG and a cheap, differentiable feedback signal, against a
  slow, binary kernel verdict).
- **Block diffusion is the in-between point.** `arriola2025blockdiffusion` (diffusion within blocks,
  AR across blocks, per the note's verified facts) is the flat analogue of the proposal: a tactic is a
  block generated whole, and the chain is AR across blocks. Its note's caveat applies unchanged: an
  error early in the chain invalidates what is conditioned on it, which is what §5's remasking is for.

### 6.1 Relation to the sampler result

The default `ConfidenceSampler` (32 steps, a quota of `n0/32` over the whole `Ly = 512` block, mostly
`<pad>`) commits most of a short proof in about one step (`scmd/model/sample.py:470-490`). M0
separated that from linearisation:

| seed / card | setting | syntax failures (decode + parse) | pass@1 | pass@8 |
|---|---|---|---|---|
| 1 / node1 | default (`off`, 200 × 160) | 0.6442 | 0.0457 | 0.0930 |
| | `seq` (one token per step, 200 × 32) | **0.1250** | **0.1425** | 0.1808 |
| 2 / ws-rtx4090 | default | 0.6760 | 0.0316 | 0.0785 |
| | `seq` | **0.1542** | **0.1194** | 0.1784 |

Source: `m0.json`, `seeds.<s>.settings.seq.all`. The 200 targets are the same for every row and all
lie in the floor complement; each seed's rows come from that seed's `[S43f]` `none` epoch-100
checkpoint, drawn on the same card. **Sequential commitment already removes about 80% of syntax
failures** (relative reduction 0.806 / 0.772). What a tree would add on top is the removal, by
construction, of the remaining 0.109–0.126 parse errors and 0.016–0.028 decode errors, plus goal
feedback.

**Cost.** Sequential drawing is **14.8–17.9× slower per draw** than the default, depending on which
manifest supplies the denominator (feasibility report §1). At matched compute, seq pass@8 against the
default's pass@128 on the same targets is **+0.031 [−0.012, +0.075] (seed 1) and +0.040 [−0.005,
+0.086] (seed 2)**: ahead, but **not significantly** (paired bootstrap over targets; feasibility report
§1). The main session's `l1seq160` job (a sequential sampler with an exact early stop, the pass@128
run) is **pending**, and no figure from it is cited here.

So the tree competes with a sampler that costs no training and already captures most of the syntax
gain. The tree's case rests on what the sampler cannot give: goals at each step, and repair.

---

## 7. Precedents (J.2 / J.3 and the diffusion notes)

Each row cites its key and quotes `references/notes/<key>.md` verbatim. A claim with no quote in the
note is not made.

| key | what it supports here | verbatim, from the note |
|---|---|---|
| `yang2019astactic` | a grammar action space for ITP, so a syntactically impossible tactic is unreachable (§1.4) | "We develop ASTactic, a deep learning-based model that generates tactics as programs in the form of abstract syntax trees (ASTs)." |
| `rabinovich2017asn` | a decoder whose structure follows the output tree; the well-formedness / well-typedness / executability ladder, which here is constructors, §3 goals and §5 verification | "The outputs are represented as abstract syntax trees (ASTs) and constructed by a decoder with a dynamically-determined modular structure paralleling the structure of the output tree." · "do not account for much richer structural constraints on outputs—including well-formedness, well-typedness, and executability." |
| `yin2018tranx` | the grammar as external knowledge that constrains the output space (§1.2) | "using information from the syntax of the target MR to constrain the output space and model the information flow" |
| `yin2017syntacticneural` | ASTs as free supervision from a parser, which M2 shows holds for Lean at the pin. The note's own caveat is that the "standard parsers" clause is where Lean differs (B3) | "ASTs can be deterministically generated for all well-formed programs using standard parsers provided by the PL" |
| `kogkalidis2024quill` | binder back-edges as pointers to the introducing node (§1.5); structural rather than nominal | "substituting the de Bruijn index with a pointer to the node introducing the referent." · "The baseline Transformer collapses, utterly and completely failing at capturing the task." |
| `bauer2023mlfmf` | mathlib published as syntax trees beside a reference graph; precedent for exporting per-entry trees | "Each data set represents the corresponding library in two ways: as a heterogeneous network, and as a list of s-expressions representing the syntax trees of all the entries in the library." |
| `kapur2024syntaxtrees` | edit-under-validity combined with search (§5, C3) | "iteratively edit[s] [code] while preserving syntactic validity, which makes it easy to combine this neural model with search" |
| `muendler2025constraineddiffusion` | the flat alternative: CFG-constrained diffusion by additive infilling. A tree decoder makes its question trivial, since every state is completable by construction | "reducing constrained decoding to the more general additive infilling problem, which asks whether a partial output can be completed to a valid word in the target language." |
| `dang2026automatadiffusion` | why per-position legality is unsound on a flat canvas (§4.4) | "Because constraints operate globally, masking tokens independently at each position is not enough: locally valid tokens can still combine into invalid sequences." |
| `jin2026epic` | the cost of CFG constraining on a flat diffusion sampler, which the tree pays instead in depth | "Existing methods, however, can be up to four times slower than unconstrained decoding. More importantly, they substantially diminish one of the key advantages of" |
| `zhang2026lookahead` | why prefix parsers do not port to a partially filled canvas | "Existing parsers are generally restricted to processing complete prefixes (i.e., prefixes containing no ungenerated token), which naturally aligns with the" |
| `biagiola2026alignment` | **the warning**: an incomplete constrainer is worse than none. The §1.2 tail policy is an incompleteness choice, which is why the escape is a full fallback | "when the constrainer is incomplete, unconstrained decoding significantly outperforms constrained decoding in terms of functional correctness." · "only about 6% of compilation errors in generated TypeScript code are purely syntactic," |
| `park2024grammaraligned` | constraining distorts the sampled distribution, which matters because the ranking key is pass@32 | "distribution, leading to outputs that are grammatical but appear with likelihoods that are not proportional to the ones given by the LLM, and so ultimately are low-quality." |
| `xu2025minimalistproof` | the alternative: shrink the language instead | "its core design comprises only 10 proof operations, each with clear semantic distinctions." |
| `aniva2024pantograph` | before and after goals per tactic as a machine interface (§3) | "it can extract the before- and after-goal states of tactic executions, which are usually not" |
| `shen2026snapshotting` | the cost of re-elaborating a proof state per branch (§5) | "We observe that this overhead arises from a mismatch between the structure of proof search and its execution model: branching is implemented via repeated reconstruction of proof states rather than direct reuse." |
| `willsey2020egg`, `schneider2025slottedegraphs` | out of scope for this spec. They represent **sets of equivalent terms**, not one generated tree | egg: "An e-graph efficiently represents a congruence relation over many expressions." · slotted: "Our slotted e-graph represents terms that differ only by (bound or free) variable names uniquely." |

**Caveat that binds the whole table.** Every grammar-action-space entry is autoregressive
(`doc/integration-candidates.md:299-330`, "every entry is autoregressive"). This spec's §4 gives one
answer to whether a tree can be denoised: random linear extensions of a partial order whose tactic
level is a chain. That answer is a design, not a result. `biagiola2026alignment`'s 6% is the
TypeScript counterpart of M0's finding that, once commitment is sequential, most failures are not
syntactic.

---

## 8. Kill criteria

### 8.1 The feasibility criteria, read against the measurements

Each criterion is tied to one measurement and its guide value from the plan. All are **report-only**:
they say what the maintainer should read as a stop, not what a gate refuses. "Fires" means that, by
the plan's own guide, the tree decoder should not be built **for that reason**, and the problem goes
to the named cheaper path.

| id | measurement | kill if | measured | reading | routes to |
|---|---|---|---|---|---|
| **K0** | M0, within card | sequential commitment removes **most** syntax errors and name-as-tactic errors | syntax failures 0.644 → 0.125 (s1) and 0.676 → 0.154 (s2), relative reduction 0.806 / 0.772; tactic-as-term 0.021 → 0.0003 and 0.025 → 0.0009 (`m0.json`) | **FIRES for the syntax motivation.** The failure was mostly one-step commitment, not linearisation | adopt sequential commitment (with the early stop) in the sampler; motivate any tree by feedback (C3) |
| **K1** | M1 census | more than ~500 kinds for 99.9% node coverage, or an unbounded variadic tail | 610 kinds on the corpus, 619 on test (corpus ranking); top-500 covers 0.9982 of nodes and 0.9755 of proofs; 328 list slots, longest list 79 children (`m1.json`) | **borderline**: missed on the corpus and on test; bounded by an escape | top-K + escape (§1.2); not a kill |
| **K2** | M2 R1/R2 | < 0.99 of gold proofs both round-trip and verify | R1 = R2 = 1.0 on 186,012 (`full-v2/summary.json`); mutants 0.994–1.0 with the parenthesizer (`m2_mutants.json`) | **does not fire** | — |
| **K3** | M3 goals | coverage < 0.99, or goals that cannot sit beside `Ly` | coverage 1.0; one goal p99 345 ids; sum per proof p99 5,292 (`m3.json`) | **does not fire** with per-hole attachment. 46% of proofs are term-mode and get no intermediate goal | per-hole goal memory (§3) |
| **K4** | M4 holes | < 0.95 of gold cuts elaborate with only hole diagnostics, or the cost model exceeds the eval budget | tactic tail 0.9923, two tails 0.9508; term 0.4742; 1.63 h for 1,000 × 32 × 4 rounds on node1's spare CPUs (`m4.json`) | **fires at term granularity; does not fire at tactic granularity** | holes and feedback at tactic level only (§4.2, §5) |
| **K5** | M1 depth against size | median depth close to the node count (the tree is a chain) | depth p50 10 against 21 nodes and 13 cst2k tokens (`m1.json`) | **does not fire** on nodes. But the minimum sequential depth is close to the flat token count, so the tree buys little parallelism over the flat sequential sampler | the fixed-order tree-AR control (§6) is mandatory |

### 8.2 Forward kill criteria, if the maintainer chooses to build (proposals)

These are proposed now so that a later build is read against rules fixed before it runs. They would
need a pre-registration commit of their own; nothing here pre-registers them.

| id | when | kill if | reason |
|---|---|---|---|
| **K6** | before any training | the re-inflation table (§1.7) cannot give R1 ≥ 0.99 on M2b's `strip_all` mutants through the parenthesizer path | the model's tree format would not round-trip |
| **K7** | first trained tree pilot, within card | verified pass@32 on the 881-target complement is not above the **flat sequential sampler** (M0's `seq`, or its early-stop successor) on the same checkpoint family at matched sampling compute, by a paired bootstrap at 95% | the incumbent already captures the syntax gain (§6.1) |
| **K8** | same pilot | the tree arm does not beat the **fixed-order tree-AR** control | a gain could not be credited to the diffusion-like parts (§6) |
| **K9** | feedback loop | the loop's gain in verified pass@32 over the same model without feedback is not worth its cost under the §5 model | feedback is the tree's remaining motivation |
| **K10** | any time | a per-check time limit cannot be enforced (non-terminating `repeat` checks hold workers) | the loop is unsafe to run unattended |

**What survives every kill.** M3's goal extraction and M4's tactic-tail holes are useful to C3's
repair loop on the **flat** model (GAP-M7-003's missing payload, per the J.1 index row for
`aniva2024pantograph`) even if no tree decoder is built. A flat proof can be cut at a tactic boundary
and re-elaborated with `refine ?_`, and its goal read back, at 0.992 reliability on gold.

---

## Appendix A. Where each former `TODO` was filled

| former marker | section | filled by | source |
|---|---|---|---|
| `TODO(M0)` | §4.2, §8 K0 | syntax failures 0.644 → 0.125 and 0.676 → 0.154; K0 fires | `m0.json` |
| `TODO(M1)` | §1.2 | 1,348 kinds; 56 / 252 / 610 / 1,063 for 90 / 99 / 99.9 / 99.99%; 4 choice-atom slots; top-K + escape; coverage at K = 300 / 500 / 1,000 | `m1.json` |
| `TODO(M1)` | §1.3 | 2 variable-arity kinds; 328 list slots with their length distributions; explicit lengths | `m1.json` |
| `TODO(M1)` | §1.5 | 277,622 binder names and 739,662 local uses; binder nodes per proof and the sibling-scope share **not measured** | `m1.json` |
| `TODO(M1)` | §4.1, §5, §8 K5 | depth p50 / p90 / p99 10 / 21 / 32; 1.2944 decisions per token; frontier width **not measured** | `m1.json` |
| `TODO(M2)` | §1.5 | R1 under strict `structEq` is 1.0, so no round trip depends on macro scopes | `full-v2/summary.json` |
| `TODO(M2)` | §2, §8 K2 | R1 = R2 = 1.0 (v2), 0.994683 / 0.994855 (v1); mutants | `full-v2/summary.json`, `m2_mutants.json` |
| `TODO(M3)` | §3, §8 K3 | coverage 1.0; goal size p50 82, p99 345; term-mode share 0.459; per-hole attachment | `m3.json` |
| `TODO(M4)` | §3 | hole goal = gold goal in 0.9953 of tactic-tail holes | `m4.json` |
| `TODO(M4)` | §5, §8 K4 | 0.9923 / 0.4742; 681 ms mean, 31 ms median; ~1.5 GB per worker; the cost table | `m4.json` |
| `TODO(derivation)` | §4.4 | one-node estimator derived (exact); the multi-hole weight stays **open** | this document |
