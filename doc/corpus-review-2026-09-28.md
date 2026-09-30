# What corpus_v5c actually is — 200 examples read by hand, six lanes, four refutation passes

**2026-09-28 · commit `463377e` (`corpus/constitution`) · host node1 · corpus_id `d8edcd7502f2560e` ·
v5c code `0fc3df9` (`corpus/v5c-premise-boundary`, built at `508d056`) · tokenizer `ms16k`**

**Evidence, committed 2026-09-29:** `doc/corpus-review-2026-09-28/` is a byte-for-byte mirror of
the scratch root below: notes, instruments, results and scripts. Its `INDEX.md` says what is there,
what is archived instead (the dossiers), and how to verify it against `SHA256SUMS`.

Analysis, not evidence. Nothing here moves a threshold, writes into `reports/` or fixes a defect.
- Every figure is either quoted from a committed report with its `corpus_id`, or measured today by a
  pass named beside it. Those passes are scratch analysis under
  `/data/scmd/scratch/v5c-review/`: none is a gated measurement and none can satisfy a gate.
- `file:line` references are to the v5c worktree (`~/LeanDLLM/.claude/worktrees/v5c`, `0fc3df9`)
  unless another branch is named.
- Nothing here spawned Lean. Every question that needs the elaborator is priced in §9 instead.

**Which of the three this is.** A different corpus.
- The precedents reviewed corpus_v2 (`doc/lean-dataset-review.md`), `corpus_v3_pilot`
  (`doc/corpus-review-2026-08-15.md`) and corpus_v3 (`doc/corpus-review-2026-08-19.md`).
- Nothing has reviewed corpus_v5b or corpus_v5c. corpus_v5c was frozen GREEN as `[S43c]` hours before
  this review began (`reports/S43c-M2-dataset.md`, evidence `33a8529702c76859`, on the v5c branch).

**Why now.** On 2026-09-28 the maintainer called corpus_v2 and corpus_v5b **monumental failures**,
for three reasons:
1. docstrings in the dataset;
2. the concept and theorem DAG cannot be extracted;
3. mathematical concepts are given by name rather than by their internal structure.

corpus_v5c is the successor built that week. The maintainer asked for an in-depth audit of it, with
200 examples reviewed by hand. The constitution (`doc/corpus-constitution.md` on `corpus/constitution`)
is the standard applied throughout, including Article 13, adopted the same day.

**Method.** Four parts, run in parallel:
1. **Hand review.** 200 rows drawn at random, stratified by atlas role (seed `20260928`): mathlib 60 ·
   P2M solution helper 60 · P2M flagship solution 30 · FLT theorem shim 25 · FLT definition support 25.
   - Ten reviewers each read about 20 rows by hand against a common brief with ten checks (C1–C10).
   - Each row came as a dossier: what the model reads and writes, the hidden premise names, every gold
     slot against its premise's own source record, and the row's original source.
   - The dossiers are `/data/scmd/scratch/v5c-review/dossiers/`, the brief is `REVIEWER_BRIEF.md`, and
     the results are `results/batch_*.jsonl`.
2. **Six lanes** from the `corpus-review` skill: variety, tokenization, labels, distractors, splits and
   provenance. Their full reports are in `lanes/*.md`.
3. **Four adversarial verifiers**, each told to refute the strongest claims with its own
   instruments. §5 records what survived.
4. **Lead measurements** on the maintainer's three reasons at corpus scale (§2).

---

## 1 · The verdict

**corpus_v5c repairs what it set out to repair, and fails all three of the maintainer's reasons.**

The repair is real:
- v5b gave a premise-universe constant no BASE slot in 22.5% of rows. v5c's lexer audit puts it at
  0.34%.
- Every first-piece constant the source writes is in BASE and pointed. This was confirmed by hand in
  every one of the 200 rows and at scale: 99.83% of proof references are pointed (labels lane).
- Target and proof round-trip byte-exactly over all 697,393 rows.
- Zero-gold rows fell from 31.5% (v2) to 0.78%.

But the row is still a string of names, not a structure:

| the maintainer's reason | on corpus_v5c | § |
|---|---|---|
| (1) docstrings in the dataset | **still present.** **33,837 rows (4.85%)** carry comment text: 22,714 a lexer can see, and 11,123 more whose `--` marker the renderer consumed (verified). Slot occurrences with a doc comment rose from 4,056 (v5b) to 19,900 (v5c). | 2.1 |
| (2) the concept/theorem DAG cannot be extracted | **extractable from the database, never from a row.** `atlas.sqlite` holds 21.8M `.ilean` references and closes to 91.1% of referenced constants. Slot texts carry 0% pointers, so no row states a single edge between premises, and the graph is keyed by name. | 2.2 |
| (3) concepts by name, not structure | **most of BASE.** 84.1% of concept slots with a record show only a signature. 86.5% of type declarations are filed under an auxiliary's name, which turns 11.2% of slot occurrences into bare bank types. 0.78% of slot occurrences are empty. 19.4% state their premise without an explicit argument the constant takes, and 90.6% of rows carry a slot missing some binder. Reviewers counted 1,874 of 2,042 concepts (91.8%) reaching the model by name or bare type. Distinct concepts render to identical text (`Group`/`CommGroup`/`AddCommGroup` = `: Type u_1 → Type u_1`). | 2.3 |

And five further defects have no gate, and some are not recorded anywhere:

| defect | size | § |
|---|---|---|
| **At least 92.6% of proof tokens are machine-generated.** The FLT repository says "produced by AI agents", and the freeze never mentions it. | P2M is 65.8% of rows and 91.6% of proof tokens | 4.1 |
| **Held-out is partly in training.** 35.4% of `file` held-out rows have a byte-identical (statement, proof) twin in training, 57.2% of held-out FLT helpers. `novel_premises` is an alphabetical slice holding 15,610 shims. | 17.9% of all held-out rows | 4.5 |
| **29,017 theorem-shim rows are one template:** `by p2m_exact_reverting @_root_.⟦P⟧`, pointing at a slot that restates the target. This breaks the host config's own rule. | 4.16% of rows, 44.7% of `novel_premises` test | 4.1 |
| **Pointers where no reference exists.** 60,675 proof pointers are placed by the text fallback, and ≥ 90.9% of those are wrong (verified): `rfl` patterns (18,829 rows), section-variable locals such as `v` ↦ `Valued.v`, notation, case labels. Another 22,654 proof and 6,884 target pointers sit on structure-instance field labels. | 24,370 rows | 4.2 |
| **No code path builds a v5c BASE.** Assembled offline, gold is recognisable by form alone: P(gold \| bank-form regex) = 0.965. | all rows | 4.4 |

**The pattern behind most of it: v5c's green gates measure the pipeline against itself.**
- `sufficiency_frac = 1.0` compares BASE with the same deps list it was built from.
- Every round-trip metric compares the shard with the renderer that produced it.
- The near-dup signature begins with the declaration's own name, so renamed copies cannot match.
- The frozen-eval leak check matches exact names, so a renamed eval target trains.
- The degenerate screen is an exact list of closer strings, and the shim template is not on it.

Each is green by construction (§6).

---

## 2 · The maintainer's three reasons, measured on corpus_v5c

These instruments are the lead's. They live in `/data/scmd/scratch/v5c-review/` and are run from the
v5c worktree. All figures were measured on node1 on 2026-09-28 over `d8edcd7502f2560e`.

### 2.1 · Docstrings in the dataset: still present, and undercounted by the instrument written for them

- **Rows with comment text a lexer can see.** Article 13's corpus-wide audit
  (`tools/corpus/comment_audit.py`, committed at `463377e`) finds **22,714 rows (3.26%)**:
  - target 271;
  - proof 1,924, of which 61 carry a doc comment;
  - slot occurrences 21,829, of which **19,900 carry a doc comment**.
- **Why v5c is worse than v5b on slots:** 4,056 slot occurrences with a doc comment in v5b, 19,900 in
  v5c. BASE now carries the statement's vocabulary (constitution amendment row 3), and a class or
  structure rendered from source brings its fields' `/-- … -/` with it (`CompleteSpace`,
  `Irreducible`, `BorelSpace`).
- **The instrument undercounts.**
  - Mechanism, found by reviewer 01 and verified by the lead:
    - `strip_attributes` (`scmd/lean/verify.py:101`, the loop at `:124-136`) removes `@[…]` and a
      leading `/-- -/`, but stops at a `--` line comment.
    - `_from_source` (`scmd/data/premise.py:138-159`) then drops the first whitespace-delimited token,
      the `--`, **as if it were the declaration's written name**.
  - Example: `mul_inv_cancel₀`'s source `@[simp high] -- should take priority over
    \`IsUnit.mul_inv_cancel\` ⏎ lemma mul_inv_cancel₀ (h : a ≠ 0) : a * a⁻¹ = 1` becomes the slot
    ` should take priority over \`IsUnit.mul_inv_cancel\` lemma mul_inv_cancel₀ (h : a ≠ 0) : a * a⁻¹ = 1`.
    - That is the comment prose, the keyword and the premise's **real name**, which slot-name
      randomisation exists to hide.
    - The lemma is cited by about 5,000 declarations.
  - Size (verified, `verify_slots.md` claim 1): **15,219 slot occurrences, 13,291 rows, 210
    premises**. 13,624 of those occurrences (129 premises) are invisible to Article 13's lexer:
    `comment_spans` returns `[]` because no marker is left. 40/40 hand-checked, and the mechanism
    holds for 210/210 premises.
  - Targets too: `target_text` goes through the same `_from_source`. 152 targets start, after the own
    name, with marker-less comment prose, and 139 are invisible to the audit (`SeparationQuotient.mk_zpow`).
  - **Corrected Article 13 figures for v5c:** rows 33,837 (4.85%, not 22,714); slot occurrences 35,453
    (540 premises, not 21,829); targets 410 (not 271).
  - The committed constitution table is a lower bound (A8), and so are its v2 and v5b rows, which went
    through the same renderer.
  - Behind an eaten marker, whole attributes survive too, including their embedded docstrings
    (`@[to_additive /-- The element of … -/, implicit_reducible]` in `MulOpposite.op`, 470 occurrences).
- **The tokenizer.** ms16k, the tokenizer of v1/v2/v3/v5b/v5c, was fit to whole mathlib files, of whose
  characters 21.11% are comments (Article 13(b)). 2,087 of its ids (12.7%) are almost entirely comment
  vocabulary and carry 0.23% of v5c's tokens (tokenization lane).
- **Code:** `scmd/lean/verify.py:101` and `scmd/data/premise.py:138-159` as above; `premise.py:147`
  flattens whitespace, which turns a line comment into a swallower of everything after it.
  Row 16627's whole conclusion ends up inside a comment.
- **Warrant:** constitution Article 13. corpus_v5c predates it and fails it (the four Article 13 tests
  are red on the amended subset).

### 2.2 · The concept and theorem DAG: now extractable, but only from the database, never from a row

- **The graph exists.**
  - `atlas.sqlite`'s `ref` table holds **21,840,686** `.ilean` source references: statement
    10,124,219, proof 11,716,467, with first-piece flags.
  - They come from **844,313** of the per-declaration atlas's **849,937** declarations: definitions
    and instances as well as theorems, whose bodies appear as `proof` references.
  - Of the **765,836** distinct constants referenced, **697,563 (91.1%)** have a declaration row of
    their own, so the graph can be walked through them. **68,273 (8.9%)** are leaves with no
    out-edges: core, generated names, projections.
  - Instrument: `dag_closure.json`.
- **The graph is keyed by name.** 1,300 referenced names are declared more than once, and the build
  already renders 3,659 slots from the wrong same-named record (§4.2, labels F4).
- **A real change from v2.** corpus_v2's only graph (`deps_v3/deps.jsonl`) held proof→premise edges
  for theorems only: 182,904 declarations, 474,723 edges, 25.8% of declarations with none.
- **What still fails the reason: the training row.**
  - A row carries its depth-1 BASE as rendered text.
  - Pointers are **0%** of slot tokens, so no slot refers to another slot, and no row carries a
    depth-2 edge.
  - The graph lives beside the corpus in a 3 GB sidecar, keyed by name rather than by the declaration
    ids Article 12 asks for.
- **Code:** `scmd/data/build.py:642-705` renders each dep's `premise_rest` text; `tools/corpus/shard_metrics.py`
  writes `ref`.
- **Warrant:** Article 12 is not built in LeanDLLM. scmd-bench-v2's `constants.jsonl` (type, value,
  refs, ids) is the id-keyed form, and nothing consumes it.

### 2.3 · Concepts by name, not structure: measured, and it is most of BASE

`concept_census.py` counts what fills each of **7,581,162 slot occurrences over 671,070 distinct
premises**. It uses build semantics: a premise's type record is the FIRST record carrying a
`pp_type` (`scmd/data/cli.py:176-181`), and otherwise the slot is the bank's type.

| filled by | occurrences | share |
|---|---:|---:|
| a hypothesis-bank type (no record carries a `pp_type`: projections, constructors, generated names, and most types; see below) | 2,306,132 | 30.4% |
| `theorem` / `lemma` | 2,683,911 | 35.4% |
| a **concept** with a record: `def` 26.8%, `abbrev` 6.2%, `structure` 0.7%, `class` 0.4%, `instance` 0.2% | 2,591,116 | 34.2% |
| … of which the slot shows **only a signature**, with no body, fields or constructors | **2,178,054** | **84.1% of concepts** |

**Why types reach BASE as bare bank types.**
- `scmd/lean/extract.py:567` keys records by selection range (`by_sel = {m.sel: m …}`), and a type
  shares that range with its auxiliaries.
- So only **719 of 5,336** inductive/class/structure records carry the type's own name. **4,617
  (86.5%)** sit under `.rec`, `.recOn`, `.casesOn`, `.mk` or `.noConfusion`. Examples:
  `PosNum → PosNum.rec`, `NoncompactSpace → .recOn`, `structure Polynomial → Polynomial.rec`.
  - Confirmed exactly by the slot verifier; 25/25 records were classified correctly.
  - Reviewer 03's sample rates overstate it: over the population, 393/2,975 structures and 261/2,012
    classes carry their own name.
- **Consequence:** 3,239 cited types become bank types, **851,323 slot occurrences (11.2%) in 324,685
  rows (46.6%)**.
- **The fix has a trap.** Repairing the filing without repairing the statement/value split would move
  907 types (419,278 occurrences) from a bank type to an EMPTY slot.
- **Hybrid records.** A misfiled record pairs an auxiliary's `full_name` and `pp_type` with the
  type's source, so any consumer that joins by name inherits the mismatch.
- `CommRing`, `Field`, `Subgroup` and `Scheme` therefore arrive as `: Type u_1 → Type u_1`.

**Four ways a concept's slot is wrong, not merely thin.**
- **Empty.** 59,334 slot occurrences (0.78%) have zero tokens, in 53,466 rows (7.67%), over 831
  premises. Four independent derivations agree: the lead, reviewers 03, 04 and 06.
  - Largest: `IntermediateField` 11,179, `NumberField.InfinitePlace` 9,867, `Module.Basis` 3,454.
  - Cause: a structure record whose `stmt_source` is only its docstring (the `structure …` block
    landed in `proof_source`), or an untyped `def X := body`.
  - `premise.py:159` returns the bare name when the rest is empty, and `build.py:654` accepts it. Only
    the bank path refuses an empty type (`premise.py:130`).
  - No document or gap mentions empty slots.
- **Arguments missing.** A section `variable` is not in `stmt_source`, so the slot omits arguments the
  constant takes.
  - Example: `MulAction.fixedPoints` is shown `: Set α`; its type is `(M α) → [Monoid M] →
    [MulAction M α] → Set α`.
  - Verified (`verify_slots.md` claim 3): **1,471,522 slot occurrences (19.4% of all) omit an
    explicit binder**. The lead's first estimate of 16.5% was a lower bound.
  - Counting any named binder: 3,983,480 occurrences, 52.5% of all and 75.5% of record-rendered ones,
    in **90.6% of rows**.
  - Instance binders: 44.2% of all occurrences.
  - Precision checked in the `.lean` files: 65/65 omitted binders are an in-scope `variable`.
  - The same mechanism hits targets: **504,187 (72.3%) omit a named binder** of their elaborated type,
    and 414,526 (59.4%) omit an instance binder. Reviewers found targets that are open terms with seven
    free variables (10665).
- **Collapsed.** Distinct concepts render to identical text:
  - `Group`, `CommGroup` and `AddCommGroup`, all `: Type u_1 → Type u_1` (665676);
  - `Function.Injective` and `Function.Surjective` (623895, 686509);
  - `IsCocycle₁` and `IsCoboundary₁` (both `(f : G → A) : Prop`, so "H¹ = 0" reads "X f → X f");
  - `Antivary` and `Monovary`, whose row 165682 is token-identical to 165681 apart from the own name
    though it states the mirror implication.

  43 of the 200 sampled rows contain identical slot texts. Because slot names are random, BASE cannot
  tell these slots apart.
- **Body shown by accident.** The 15.9% of concept slots that show a body are `where`/`:=` sources
  rendered verbatim, flattened onto one line, often truncated at Lp, with field docstrings and tactic
  proofs inside.
  - Example: `map_pow`, cited by 11,601 declarations, ships `| 0 => by rw [...] | n + 1 =>`.
  - That is a separate defect (§4.3), not a presentation of structure.

**It is load-bearing.** Reviewers found proofs that unfold a definition whose body BASE never shows,
so the model must recall it. This happened in 7 of 19 rows in one batch and 7 of 21 in another:
`rw [torsionIdeal]` against the slot `(n : ℕ) : Ideal A`; `unfold cosetA; split`; `rw [rv, …]`.

**Warrant:** Article 12(a)1 asks for a declaration's own type and, for a transparent definition, its
body. No v5c gate measures any of this.

---

## 3 · What 200 examples read by hand show

Ten reviewers, 200 rows, all returned (`results/batch_*.jsonl`; `aggregate.py`). Verdicts by role:

| role (share of v5c) | n | good | usable with defects | unusable | major or blocker |
|---|---:|---:|---:|---:|---:|
| library / mathlib (27.7%) | 60 | 4 | 51 | 5 | 30 |
| P2M solution helper (61.8%) | 60 | 2 | 56 | 2 | 36 |
| P2M flagship solution (4.1%) | 30 | 1 | 28 | 1 | 24 |
| FLT theorem shim (4.2%) | 25 | 0 | 10 | **15** | 23 |
| FLT definition support (2.3%) | 25 | 1 | 24 | 0 | 11 |

Role-weighted to the corpus, with a 95% half-width from stratified variance:

| | share of rows |
|---|---:|
| unusable | 7.0% ± 3.5% |
| good, meaning no defect beyond those every row shares | 4.1% ± 3.3% |
| a slot fidelity defect (C6) | 76.9% ± 6.4% |
| a field-notation constant reaching the model spelled out (C4) | 77.5% ± 7.1% |
| BASE judged insufficient (C5; mostly field notation, which is outside BASE by design, §4.2) | 47.5% ± 8.6% |
| a wrong pointer (C3, excluding the harmless `@_root_.` split) | 7.6% ± 4.1% |
| comment text in any stream (C8) | 8.1% ± 4.7% |
| weak or degenerate as an example (C9) | 25.9% ± 6.6% |

- **Every one of the 200 targets begins with the declaration's own name.** Across the corpus that
  name is 22.7% of all target tokens (tokenization lane).
- **Concepts:** reviewers counted 2,042 and found 1,874 (91.8%) given by name or bare type only.

**What the reviewers found solid, with the same rigour:**
- Proof fidelity (C2) held in 198 of 200 rows: the decoded proof is `proof_source` with pointers
  substituted, layout, blank lines and bullets intact.
- Every first-piece `.ilean` reference lands on the correct slot. Several reviewers rebuilt rows
  byte-for-byte from the source plus the references (reviewer 00: 16 rows, including all 261 proof
  pointers of 295470).
- Case labels, named arguments, tactic `rfl` and `inferInstance` are handled as the rules intend.
- Leading docstrings and attributes, including `@[to_additive /-- … -/]`, are stripped.
- No row has an unused slot, apart from the field-label class in §4.2.
- Rich examples exist: 349314, 318579, 15793, 55046, 362950, 253497, 261295, 325239 are proofs of
  58–82 lines that select many lemmas.

**What they found wrong, by frequency.** Rows carrying a defect code, by role (mathlib / helper /
solution / shim / definition):

| code | rows | by role |
|---|---:|---|
| CONCEPT-BY-NAME | 186 | 56 / 55 / 29 / 23 / 23 |
| SPELL-FIELD (field notation spelled) | 154 | 41 / 47 / 30 / 20 / 16 |
| SLOT-ARTEFACT (empty, typeless or pp-explicit slot) | 112 | 23 / 41 / 23 / 16 / 9 |
| T-OTHER (mostly section variables or local notation invisible in the target) | 94 | 34 / 39 / 2 / 2 / 17 |
| SLOT-PROOF / SLOT-BODY (proof or body text in a slot) | 57 / 56 | |
| BASE-MISSING | 52 | 20 / 15 / 11 / 0 / 6 |
| VAL-RESTATES / VAL-BOILERPLATE / VAL-DEGENERATE | 37 / 27 / 23 | the shims dominate the first two |
| SLOT-TRUNC | 25 | |
| SLOT-COMMENT | 18 | |
| PTR-ON-LOCAL | 16 | |
| VAL-LEAK | 10 | |

Reviewers did not record T-SELFNAME uniformly: some used the code, others only the boolean. The
boolean is authoritative: 200/200.

**The reviewers' cross-row patterns, each reported by at least three reviewers independently:**
- section variables invisible in targets and slots;
- field notation bypassing BASE;
- the statement/proof split falling at the last child and leaking bodies into slots;
- `_KEYWORDS` too narrow, so the keyword and real name leak (`def card`, `noncomputable def pi`);
- the `rfl`-pattern and `Valued.v`-local pointer errors;
- theorem shims as one template.

§4 carries each at corpus scale.

---

## 4 · Findings by lane

Each finding gives the measurement, the code that causes it, and the warrant, or says that nothing
warrants it. The lanes' full reports, with re-derivation commands, are in
`/data/scmd/scratch/v5c-review/lanes/`. §5 records which figures the verifiers confirmed or corrected.

### 4.1 · What the model would imitate (variety, provenance)

- **The corpus is one generator's FLT proofs with a mathlib stratum.**
  - P2M solutions and helpers are **65.8% of rows, 91.6% of proof tokens and 89.9% of proof-pointer
    tokens**. Mathlib is 27.7% of rows and 6.8% of proof tokens.
  - The FLT repository says **"produced by AI agents"** (README), "assembled by AI agents"
    (ATTRIBUTION), and `method: "agent"` (`formalization.yaml`), and its history is a single commit.
  - **At least 92.62% of proof tokens are machine-generated.** Human-attributed FLT modules hold 0.56%.
    Verified with an independent ATTRIBUTION parse (127 files) and every quote. Verbatim
    whole-declaration mathlib copies outside ATTRIBUTION are 0.000%.
  - The style differs from mathlib's: `have` is 29.3% of tactics against 13.1%, `simp` 7.1% against
    19.4%, the median proof is 44 tokens against 11, and 17% of proofs are term-mode against 49%.
  - One subject, `ModularCurve`, is 19.78% of all rows.
  - Warrant: `plan/P10-corpus/caveats.md` §9 requires this disclosure in the report's first paragraph
    and in whitepaper §7, and both have **0 mentions**. No gate bounds any role's share.
- **29,017 of 29,018 theorem-shim rows are one template: `by p2m_exact_reverting @_root_.⟦P⟧`.**
  - The single pointer is to the P2M `.solution`. The lead verified the pairing: for 27,597 of 28,263
    shims whose solution is a row, the statement after the name is identical.
  - The cited slot is truncated at Lp in 13,634 shims (46.99%): verified, with 38 slots of exactly
    248 tokens that are not cut. 12,787 of them (44.1%) lose the statement's conclusion.
  - `is_degenerate` is 0 for all 29,018.
  - The host config says this source **"MUST CONTRIBUTE ALMOST NO ROWS"** (`config/hosts/node1-v5.toml:128-146`).
    It prescribed a `[S42]` check "anywhere near 29,511", and nothing implements it.
  - Cause: the degenerate screen matches only argument-less closers from an exact list
    (`scmd/lean/corpus.py:372-388`, `:506-512`). The copies themselves are admitted upstream
    (`scmd/tok/corpus.py:112,124`).
  - The shims are 17.9% of target tokens and 27,193 of the 47,040 cross-library duplicate pairs
    (57.8% of GAP-M2-029).
- **One row in five repeats another row's statement:** 140,025 rows (20.08%), 18.54% within the
  trainable set.
  - 25.4% of names are exact copies of another row; the largest group has 102 copies.
  - P2M helpers are copied across solution files: 40,091 classes over 147,780 helpers, up to 133 files
    for one lemma.
  - `[S41]` admitted helpers "for diversity" on an 800-file sample, but under a fixed key the
    duplicate rates scale with N.
    - On the lane's key: proof duplicates go from 8.45% on 800 files to 29.95% on all files,
      statement duplicates from 4.58% to 34.44% (the verifier re-derived these on `[S41]`'s own frame,
      10 seeds).
    - On a lexical proof-body key, the kind `[S41]` used, it goes from 12.17% to **62.59%**. The lane's
      key cannot match copies that cite their own file's `P2MW.S_<stem>` locals, so its figure is a
      lower bound.
  - Nothing de-duplicates within a corpus: `build.py:441-445`'s `keep_files` works only across
    sources and by name.
- **67,089 rows (9.62%) are degenerate or a one-slot lookup:**
  - the shims;
  - 22,549 proofs that are a single pointer to `rfl` or `Iff.rfl`. The 18,585 mathlib `:= rfl` rows are
    kept to preserve corpus_v2's id (`scmd/common/paths.py:509-523`), a reason that does not apply to
    v5c;
  - 5,563 term aliases;
  - 9,959 one-call automation proofs.
- **The hardest problems are missing.** The 207 largest `P2M/Sol` files, 105 MB or 11.9% of the
  bytes, emit no rows. The cause is a byte cap written for data dumps (`scmd/lean/corpus.py:406-422`,
  `gates.toml:3230`). A further 138 mathlib modules (5,859 theorems) were dropped as not-ok.
- **Selection demand is thin.** 44.8% of gold slots are the statement's own vocabulary. Proof-only
  slots have a median of 3 per row (1 on mathlib), and 12.19% of rows select no library lemma at all.

### 4.2 · Are the labels true? (labels)

- **As strings, yes.** All 8,118,843 proof pointers and 6,666,982 target pointers sit on a written form
  of `deps[j]`.
  - 99.25% of proof pointers and 100% of target pointers match an `.ilean` reference at the same span.
  - 99.83% of proof references to a BASE constant are pointed.
  - The build's own label code re-run on 3,000 rows reproduces the arrays id-for-id.
- **F2: the text-rule fallback mislabels.** 60,675 proof pointers (0.75%, 24,370 rows) sit where
  `.ilean` recorded no reference, and ≥ 55,155 of them (90.9%) are not references to their slot's
  constant:

  | class | pointers |
  |---|---:|
  | `rfl` in an rcases/obtain/rintro pattern | 35,832 |
  | a section-variable local (`v` ↦ `Valued.v`, mathlib row 174716) | 14,962 |
  | `R[X]` / `Γ(` notation | 3,530 |
  | case labels (`\| C c =>` ↦ `MvPolynomial.C`) | 800 |
  | `from` / `choose` | 27 / 114 |

  - A hand sample outside the `rfl` class found 72 of 80 wrong.
  - **Verified** (`verify_pointers.md`, its own join, decoder and aligner): the same 60,675 unbacked
    pointers in 24,370 rows.
    - Pattern `rfl`: **18,829 rows (2.70%), 35,826 pointers**, 31/31 precision.
    - Local by name suffix: 15,396 pointers in 2,522 rows. Only `Valued.v` is a true local (29/29);
      `Polynomial.X` is notation (`K[X]`), `MvPolynomial.C` a case label, and `Real.pi` correct.
  - **The consequence is confirmed from Lean's source** (`RCases.lean:278-286`).
    - A literal `rfl` in a pattern runs `subst`, and any other name only binds a hypothesis. So once
      the slot gets a random name, the gold proof changes meaning.
    - 213 pointers in 124 rows go to `Iff.rfl`/`Set.Subset.rfl`-class slots. These break the proof even
      with real names: row 26600 renders `rintro h x y Iff.rfl`.
    - A local `v` becomes `Valued.v`: 420062's gold reads `one_lt_absNorm Valued.v`, which is ill-typed.
    - The same pattern `rfl` is plain text in 36,939 rows and a pointer in 18,829, depending only on
      whether `rfl` is a dep somewhere else in the proof.
  - Cause: the text fallback, `scmd/tok/align.py:580-667`.
    - Suffix matching happens at `:508-513` and `:583`.
    - The binder guard `scmd/lean/deps.py:642-701` never reads `variable`, and at `:697-698` it drops
      `rfl` from the binder set.
    - Case labels enter through the `used_constants` rescue at `:651-655`.
    - The fallback's own docstring (`align.py:314`) promises it fires "never on a local's field".
  - Nothing warrants this, and no test feeds the fallback any of these shapes.
- **F3: structure-instance field labels become BASE slots.**
  - 34,043 slots in 10,279 rows exist only because `.ilean` records the field labels (verified:
    38,509 slots in 11,892 rows).
  - 21,141 proof pointers and at least 3,374 target pointers sit on labels (verified: 23,708 and
    5,772). The pointer verifier also measured
    22,654 proof pointers in 8,052 rows on labels written at LINE START, which the label test
    (`align.py:380-397`, only after `(`, `{` or `,`) cannot see. It also measured 6,884 target pointers
    in 3,346 rows, where `build.py:563-575` applies no label test at all. So the reviewers' "field
    labels are in BASE but never pointed" holds only for the comma form.
  - 11,888 of the 11,890 slots behind `unpointed_gold_frac` are this class.
  - Causes: `tools/corpus/ilean_occurrences.py:117-119` flags only case-alternative labels,
    `ilean_deps.py:124` keeps the rest as deps, `align.py:380-397` guards one shape, and `build.py:564-575`
    has no guard on the target path.
  - The constitution exempts labels (Article 3(a)2).
- **F4: a slot shows another declaration.** Slot text is keyed by bare name, first record wins
  (`cli.py:179-180`, `build.py:649`), and `ilean.py:63` drops the declaring module.
  - Verified (`verify_slots.md`): **3,659 slot occurrences** (464 premises, 2,944 rows) are rendered
    from another module's record, although the row's own module declares the name.
    - 3,652 of these are `private`.
    - 3,264 are word-for-word identical P2M copies, so the content is harmless.
    - **395 occurrences (52 premises) show a different statement.**
  - Examples:
    - `irrational_pi`'s private `I : ℕ → ℝ → ℝ` is shown as `UniqueProds`' `I : Type u → Type v →
      Bool → Type (max u v)`;
    - `Real.b_pos` (`0 < b`) is shown as `OfDigits`' `{b : ℕ} (digits : ℕ → Fin b) : 0 < b`.
  - **Reconciled (verifier A, resolving every multi-declared slot with Lean's own `.ilean`
    resolution).**
    - 4,647 slots in 3,750 rows are rendered from the wrong record: the 3,659 own-module ones above,
      plus **988 imported ones** that every lane missed. Those rows import a public declaration,
      usually a `Theorems.*` shim, and are shown a private copy from another solution file.
    - The text the model sees differs in **937 slots / 860 rows** (341 own-module + 596 imported), and
      is structurally different in 241 slots / 223 rows.
    - The lanes' 533/373, 307/200 and 342/233 compare `pp_type`, which the model never sees; 325 of
      the 533 display the correct text.
    - The 395 raw-source differences are the 341 visible ones plus 54 that the renderer strips.
    - In 16 seeded visible cases read against the sources, only 2–3 were genuinely different
      statements (`ord_pow'` shown without `g ≠ 0`).
  - `--deps-by-module` repaired the deps, not the types.
  - This breaks Articles 11 and 3(a)4. Flipping the rule to last-wins passes 27 of 27 tests (mutation M4).
- **F5: written names dropped from the boundary** (`scmd/lean/ilean.py:161-167`):
  - leading-dot identifiers: 27,903 references in 11,818 rows;
  - `export` aliases: 6,411 in 2,676 rows (`Coalgebra.counit`, `MeasureTheory.volume`; the qualified
    `Coalgebra.comul` has 0 references and 1,961 rows write it);
  - parenthesised or ascribed identifiers: 3,111.

  Row 77882's proof needs `.of_natIso`, its BASE is empty, and `n_resolved_outside_base` reads 0.
- **F6: the constitution contradicts itself on field notation.**
  - Article 1(a) says every occurrence of a constant is one token. The Definitions and Article 3 build
    depth 1 from written first pieces, which excludes `x.foo`.
  - At stake: 4,425,323 field-notation occurrences, plus 740,917 `.1`/`.2` projections.
  - Verified over corpus rows: field-notation **theorems** outside BASE number 438,356 references in
    173,161 rows (24.8%). The lane's 459,943 / 26.3% counted every declaration.
    - Including core kernel theorems (`Iff.mp`, `Eq.symm`): 969,052 proof references in 280,060 rows
      (40.2%); adding the statement side, 42.1% of rows.
    - **16,165 rows have a proof made entirely of such references, and 2,887 of those have an empty
      BASE.**
  - The hand review found whole proofs made of them. 149912 and 30166 have an empty BASE, and their
    proofs are recalled dot-notation constants.
  - **This needs a maintainer ruling** (§8).
- **`sufficiency_frac = 1.0` is true by construction.** `build.py:798-823` compares slot counts with the
  same deps list the loop emitted, `cli.py:2666` reduces that to a binary, and the deps are the `.ilean`
  references themselves (`ilean_deps.py:102-125`). The gate cannot read below 1.0 for any
  boundary-shaped defect.
- **F9: GAP-M2-032 leaks labels.** In 8,790 of its 9,432 rows, at least 287,789 target pointers sit
  inside the proof text the statement carries, so the premise selection arrives pre-labelled in the
  target. The ledger does not say so.
- **GAP-M2-032 is itself undercounted** (verifier).
  - A depth-0 scan finds value text in the target in **20,291 rows (2.91%)**, 10,892 of them outside
    the ledger's rule; another 4,485 show only `where` and a field label. Precision 35/35.
  - In 13,149 rows the target holds more of the proof than the proof stream does. In 3,199 rows the
    remaining "proof" is 12 characters or fewer (`by ring`, `‹_›`).
  - Cause: `scmd/lean/extract.py:648-656`. At `:654-656`, any `by` block reaching the end of the
    declaration overrides the split point, which covers about 76% of rows. At `:651-653`, the widest
    node ending at the declaration's end takes over.
- **F14: the evaluator's boundary is not the corpus's.** Its module-prefix rule treats 621,011 core
  slots (8.2%) as free (Article 8).

### 4.3 · Does text survive, and is it the right text? (tokenization, and the hand review)

- **Survives, exactly.**
  - All 697,393 targets and proofs decode to `target_text` / `proof_source`.
  - 625,296 of 625,296 untruncated distinct slots decode exactly, and 45,774 of 45,774 cut ones decode
    to a prefix.
  - A 20,000-row rebuild gives identical ids under the HF and pure tokenizers.
  - The refusal replay reproduces all eight counters.
  - There are 0 `<unk>` in 365.6M tokens, and spans never share a token.
  - 99.6% of proof pointers are placed by `.ilean`.
- **But it is the wrong text in five ways**, all from rendering statements from source text through
  `premise.py:138-159`.
  - **Flattening** (`premise.py:147`) changes meaning:

    | hazard | targets | slot writes |
    |---|---:|---:|
    | multi-line `by` blocks | 10,137 | 103,129 |
    | `where` bodies | 2,167 | 289,201 |
    | `--` swallowing the text after it | 339 | 15,747 |

    Also, `let x := v` and its body run together (19,451 targets contain `let`/`have`, an upper bound).
  - **GAP-M2-032/033 hit slots, and the ledger records targets only.** With the ledger's own rules,
    which reproduce its target counts exactly:
    - keyword and written name kept: 20,786 premises, 140,755 slot writes, 95,259 rows (13.7%);
    - proof text in the statement: 12,498 premises, 90,799 writes, 74,944 rows.

    Missing keyword combinations include `private def` (8,100), `private lemma` (4,209),
    `private noncomputable` (4,050), `noncomputable abbrev` (2,250), `protected def` and
    `scoped instance`. On the target side, the verified depth-0 scan finds 20,291 rows with value
    text, 10,892 of them outside the ledger's rule (§4.2).
  - **Lp truncation.**
    - 76,913 slot writes are cut, over 45,774 premises.
    - **21,687 premises lose their entire conclusion.**
    - 40–48% of flagship-solution and shim rows carry a cut slot, against 0.61% of mathlib rows.
    - The build report's text still says "Lp=80" (`cli.py:2653`).
  - **Empty and typeless slots** (§2.3): 264,863 slot occurrences, in 27.8% of rows, show binders
    with no type (`Set` ↦ `(α : Type u)`, 58,499 times).
  - **`<unk>` refusals remove subjects, not random rows.**
    - All 2,038 are FLT, and 77% are driven by U+0304, the combining macron in `ℚ̄`.
    - P2M `RationalLattice` lost 51.6% of its rows and `GaloisRep` definitions 50%.
    - 312 rows were refused only because of a slot.
    - The existing `ms16kv4` represents 1,742 of the 2,038.
- **ms16k is a poor fit.** It compresses v5c at 3.04 / 3.33 / 3.10 characters per token (target /
  proof / slot) against its card's 3.82. FLT names fragment: `p2m_exact_reverting` is 7 tokens in every
  shim.

### 4.4 · Is BASE an honest problem? (distractors)

- **No v5c BASE exists, and no shipped path can build one.**
  - `ShardSource.from_host` refuses v5c at the geometry check (lp 256 against 80; `run.py:1052`),
    then at records resolution (`:1064`), then at the hard-negative fallback bound (`:1146-1147`,
    `:1224`).
  - `K_CHOICES` tops out at 64, so **8,661 rows cannot be assembled**, including 16.9% of flagship
    solutions (`scmd/common/schemas.py:133`, `assemble.py:207-211`).
  - The lane compared `k_freq_maxdev` (0.098) with `[S8b]`'s 0.0041. That comparison is void, because
    `[S8b]` §1b.1 itself records that bar as unsatisfiable. Its predicted-law row would pass on v5c
    (≤ 0.000225). The 8,661 rows are the finding (verifier).
  - Article 12(a)3 gives the choice of view to a view spec, and none exists.
- **Assembled offline with the repo's code:**
  - mean K 32.5 and gold 37.7% of BASE (v2: 11.6%);
  - tier mixture random .727 / sibling .273 / hard **0** at the start, and .325 / .675 / 0 at the end,
    against the nominal (.10, .25, .65).
- **Bank form marks gold.**
  - 30.42% of gold slots are bank-rendered, and those premises are never drawable (`run.py:1066-1068`).
  - A regex fitted on nothing flags 97.5% of such premises, 90.2% of such gold slots, at a 0.44%
    false-positive rate, so **P(gold | regex) = 0.965**.
  - The tell is structural: the parameter-free rule "the rest starts with ` : `" has TPR 1.0 at FPR
    0.147 (verifier).
  - The cause has two sides: `build.py:655-671` (gold falls back to the bank) and `run.py:1066-1068`
    (distractors cannot).
- **The random tier is 73% foreign P2M** (`distractors.py:484-488`).
  - Direct Sol→Sol imports are rare, but through the `Theorems.*` shims 73.9% of Sol modules import
    other solutions (verifier's correction).
  - Still, only 0.46% of foreign-P2M random slots are public and in the target's scope (Article 11).
  - A rule that reads no Lean (the bank regex, then token overlap with the target) recovers
    **0.723 / 0.657** of proof-only gold against 0.268 chance. On v2 the same harness gives 0.578 /
    0.495 against 0.163. The verifier re-derived this on a new sample and seed: 0.732 / 0.666 against
    0.271, and on v2 0.592 / 0.514 against 0.169.
  - The sibling tier is honest (AUC 0.525).
- **Also found here:**
  - `from_host` keys gold lists by name where the build keyed them by (module, name). 212 rows would
    crash, and 699 would pass silently with 1,440 true gold premises outside the gold ban.
  - The slot-name pool is collision-checked against corpus_v2's names, and 6 collide with real v5c
    constants.
- **Holds:**
  - remapped pointers land on gold;
  - slot positions are uniform;
  - `k_drawn_maxdev` is 0.000382;
  - a BM25 probe says a v5c hard tier would be genuinely hard: gold-in-hard 0, gap −91.5. Its cache is
    about 13 CPU-hours.

### 4.5 · Do train and held-out stay apart? (splits)

- **By name, yes.** Leakage is 0, all three splits re-derive, and `splits.json` agrees with the atlas
  on all 697,393 rows.
- **By content, no.**
  - **12,570 of the 35,468 `file` held-out rows (35.4%)** have a trainable row with a byte-identical
    statement body and proof. The rate is **57.2%** for held-out FLT helpers, and 17.9% (13,002 of
    72,733) across all held-out rows.
  - Verified per row with exact proof bytes: 12,510 (35.3%), 56.9% and 17.8%. 11,850 of them are
    identical even in slot content.
  - 11 of the 47,040 cross-source pairs involve mathlib. Held-out mathlib is clean: 0.6% / 0.6% / 1.7%.
- **The per-file split tears FLT problems across the wall.** 2,637 of 2,798 FLT problems with a
  held-out row straddle `file`, because P2M and Theorems are shuffled as separate sources
  (`splits.py:192-195`, `node1-v5.toml:103-151`). The family split that fixes this exists only on the
  unpushed `worktree-bridge-cse_011T8FpNDxvBqdHPiFJvz3eR`.
- **`novel_premises` is an alphabetical slice.**
  - Every eligible theorem ties at rarity 1 (`splits.py:546-553`), so the held-out set is exactly the
    first 34,716 of 223,489 eligible names, from `ADEInequality.admissible_E6` to
    `LinearMap.toMvPolynomial_constantCoeff`.
  - It holds out 0 flagship solutions, and 15,610 of its names are shims whose only "novel" premise is
    their own solution, which trains with the identical statement. The lead verified 15,320 such pairs.
  - **Verified on both corpora.** On corpus_v2 the held-out set is exactly the first 9,641 of 40,045
    eligible names, `ADEInequality.Admissible.one_lt_sumInv` … `Equiv.optionCongr_one`: letters A–E
    only, 33.6% CategoryTheory. **R4's condition 3 was read on that slice.** The tie is guaranteed by
    the code, not a data accident: every eligible theorem has a premise cited once, so the sort falls
    back to name (`splits.py:546-553`, unchanged since S6).
- **The near-dup instrument cannot see renamed copies.**
  - Its statement begins with the declaration's own name (`cli.py:2505` → `premise.py:158`), against
    its own docstring (`splits.py:613-616`), so it misses exact copies: 3,412 of 12,542 on `file`,
    77 of 86 on `temporal`.
  - It drops numerals and single-letter binders, so `x^2` matches `x^3`.
  - Removing the name moves `temporal` from 12 to 178 and `file` from 12,213 to 16,356.
  - Nothing in `references/` supports the Jaccard ≥ 0.9 policy or the 0.005 bound.
- **One renamed eval target trains.** pinned200's `Set.sep_setOf` is `Set.sep_ofPred` at the new pin,
  with the identical statement and an `rfl` proof, and it is trainable.
  `frozen_eval_population_leak` still reads 0, because matching is by exact name (`splits.py:507-509`).
- **Also:**
  - GAP-M2-029 misattributes its offenders: they are FLT shims, not mathlib.
  - GAP-M2-013 puts 147 trainable rows on the wrong side.
  - `holdout_contamination.py` cannot open v5c (`ShardError`).

### 4.6 · Which records, which binary, which rule? (provenance)

- **`corpus_id` attests one REPL binary; the records come from two.**
  - It folds the stock binary `559dfbb1` from the host file (`cli.py:2317`, the cause).
  - Attested by the records themselves: 239,975 rows skeleton `c0e00824`, 457,418 none, 0 stock.
  - The verifier located each canonical line in the append log and took run boundaries from `pull.log`:
    - 171,676 of the unattested rows (24.6% of the corpus) were written in runs v2–v5, which the project
      attributes to the stock binary (`scmd/lean/corpus.py:760-761`);
    - the rest were written by the skeleton binary without a provenance key.

    So the corpus is mixed-binary: about 75.4% skeleton, 24.6% stock by documentation. Yet it folds
    one digest.
  - `CANON.json`'s `no_provenance: []` is filled only under `--require-provenance`
    (`tools/corpus/v5_canonical_records.py:67`), which was not passed.
  - The harm is probably small: the two binaries agree on 39 of 41 heavy files.
  - Correction to earlier notes: `canon_v9/records.jsonl` is the deduplicated one-line-per-module file
    (68,440 lines), not the append log.
- **`mathlib_wins` is applied to the wrong duplicates.**
  - All 246 names claimed by more than one source involve a private declaration, which is a distinct
    constant.
  - 210 blocks were dropped, 133 of them public theorems, and the TOML's source order decided 209.
  - Reversing the tie-break drops 995, and no test fails (M6).
- **Other provenance gaps:**
  - `[S43c]` omits the two rows `[S43]` is red on, `ambient_version` and the eval pin (GAP-M2-030/031).
  - `ambient_version = 2` is computed from a prefix list that v5c's boundary does not use
    (`cli.py:2319`).
  - The deps stamp check reads only the first 4,096 lines, and accepts a spliced file
    (`ilean_deps.py:246`).
- **Holds, and strongly:**
  - 697,393 unique ordinals, with 0 name mismatches;
  - four independent source attributions agree on every row;
  - all input hashes match, and `corpus_id` re-derives;
  - 68,440 of 68,440 record source hashes match the workspace;
  - `A = [inferInstance]` is committed, pinned and stamped on all 68,198 deps lines;
  - the boundary guards fail under mutation, as they should (M1, M2, M5, M7).

---

## 5 · What the refutation passes did to these claims

*From the four verifiers' reports: `verify_slots.md`, `verify_pointers.md`, `verify_lanes_A.md` and
`verify_lanes_B.md`. Each was told to refute. Each re-derived its claims with its own join, decoder or
search, and hand-checked seeded samples.*

**Nothing was refuted. Most figures moved, and three moved in a direction that changes the reading:**
1. corpus_v2's `novel_premises` slice is confirmed alphabetical, and R4 was read on it.
2. Article 13's committed v5c figures are about a third too low.
3. Wrong-declaration slots are 2.5× what the lanes counted, once imported copies are included.

**No gate on the v5c branch catches any of the 23 claims verified here.**

| claim | verdict | final figure | precision / check |
|---|---|---|---|
| comments whose marker was eaten (§2.1) | confirmed, corrected | 15,219 slot occurrences, 13,291 rows, 210 premises; 13,624 invisible to the lexer. Plus 152 targets (139 invisible). **Article 13 on v5c: 33,837 rows (4.85%), 35,453 slot occurrences, 410 targets** | 40/40; mechanism 210/210 premises |
| types filed under an auxiliary's name (§2.3) | confirmed | 719 of 5,336 own-named, 4,617 (86.5%) misfiled. Consequence: 851,323 slot occurrences (11.2%) in 324,685 rows become bank types | 25/25 |
| section variables dropped (§2.3) | confirmed; every earlier figure a lower bound | slots: explicit 19.4% of occurrences; any named binder 52.5% of occurrences, 90.6% of rows. Targets: 72.3% named, 59.4% instance | 65/65 checked in the `.lean` files |
| body or proof text in slots (§4.3) | confirmed, corrected for false positives | top-level `:=`: 133,074 occurrences / 103,975 rows; ends mid-declaration: 122,472 / 100,239; `:=` or `where`: 468,163 / 271,158 (421,492 / 255,795 without class field lists) | 20/20 · 18/20 · 19/20 |
| shim's solution slot cut at Lp (§4.1) | confirmed, corrected | 13,634 (46.99%), not 13,672; conclusion lost in 12,787 (44.1%) | 18/18 |
| pattern `rfl` pointers (§4.2) | confirmed, corrected | 18,829 rows (2.70%), 35,826 pointers, none `.ilean`-backed. 213 point at `Iff.rfl`-class slots and break the proof even with real names | 31/31; Lean's `RCases.lean:278-286` confirms the semantics |
| locals pointed by name suffix (§4.2) | confirmed, corrected | 15,396 pointers in 2,522 rows. Only `Valued.v` is a true local; `X` is notation, `C` a case label, `Real.pi` correct | 37/43 (29/29 `Valued.v`) |
| field notation outside BASE (§4.2) | confirmed, corrected | over corpus rows: 438,356 theorem references in 173,161 rows (24.8%); with core kernel theorems 40.2% of rows. 16,165 rows' proofs consist of nothing else, 2,887 with an empty BASE | 20/20 references; 16/16 rows |
| proof text in the target (§4.2) | confirmed; GAP-M2-032 undercounts | value text in 20,291 targets (2.91%), 10,892 outside the ledger's rule; the target out-holds the proof in 13,149 rows | 35/35 |
| field labels as BASE slots (§4.2) | confirmed, corrected | 38,509 label-only slots in 11,892 rows; 23,708 proof and 5,772 target pointers on labels; 11,854 of 11,890 unpointed slots are labels. The verifier of pointers adds 22,654 proof pointers on line-start labels | 40/40, 40/40, 20/20 |
| GAP-M2-032 leaks labels (§4.2) | confirmed, narrowed | 311,866 target pointers after the statement's own `:=`/`where`, in 9,266 rows. The real leak: 28% of the slots the remaining proof uses are already pointed in the target, and all of them in 1,008 rows | — |
| `sufficiency_frac` true by construction (§4.2) | confirmed | a synthetic proof needing `Eq.symm` via `h.symm` gets BASE = [] and the gate reads 1.0. 843 real rows write `Coalgebra.counit`/`comul`; 399 of 400 checked have no slot for it | code read end to end |
| round trip exact (§4.3) | confirmed | all 697,393 targets and proofs align; every pointer covers a dotted suffix of its dep. 607 swallow an `@`; 61 sit on field notation (a string check only) | full corpus |
| flattening hazards (§4.3) | confirmed, corrected | `--` swallows code in 202 targets (62 in the statement itself, including row 16627) and 1,635 slot writes. The lane's larger count mixed in the eaten-marker class. Multi-line `by` targets mostly sit in proof text that should not be there | row 16627 word for word |
| `<unk>` refusals (§4.3) | confirmed | 2,040 by census (build 2,038), 0 mathlib; U+0304 in 77.3%; ms16kv4 represents 1,742 | — |
| content copies across the split (§4.5) | confirmed, corrected | `file`: 12,510 of 35,468 (35.3%); held-out helpers 56.9%; all held-out 17.8%. 11,850 are identical even in slot content; 55 mathlib rows share an FLT body | exact bytes |
| `novel_premises` alphabetical (§4.5) | **confirmed on v5c and corpus_v2** | v5c: the first 34,716 of 223,489. **corpus_v2: the first 9,641 of 40,045, `ADEInequality.Admissible.one_lt_sumInv` … `Equiv.optionCongr_one`, letters A–E only, 33.6% CategoryTheory. R4's condition 3 was read on this slice** | zero-difference set equality |
| near-dup signature carries the name (§4.5) | confirmed | the build's rows reproduce exactly (12,213 / 12 / 15,099). Name removed: `temporal` 178, `file` 16,340; 3,406 of 12,488 exact copies unflagged | 15/15 misses have name-free Jaccard 1.0 |
| statement redundancy (§4.1) | confirmed | 140,025 rows (20.08%); 18.54% of trainable rows | 20/20 classes |
| `[S41]`'s 800-file diversity (§4.1) | confirmed, **worse** | lexical proof-body key: 12.17% → 62.59% across all files | 10 seeds |
| P2M token mass (§4.1) | confirmed | 91.55% of proof tokens, 89.85% of proof pointers | raw arrays |
| provenance binary (§4.6) | confirmed, corrected | 24.6% of rows are stock-binary by run history, not 0%. A mixed-binary corpus folds one digest | run boundaries from `pull.log` |
| wrong-declaration slots (§4.2) | confirmed, corrected, reconciled | 4,647 wrong-record slots in 3,750 rows; visible text differs in 937 slots / 860 rows; structurally different 241 / 223. The lanes' figures were `pp_type` comparisons over the own-module half | all 6,462 multi-declared slots resolved via `.ilean` |
| machine authorship (§4.1) | confirmed | 92.621% of proof tokens | independent ATTRIBUTION parse |
| no v5c BASE; K (§4.4) | confirmed, corrected | the three guards fire as stated; 8,661 rows unassemblable. The 0.098-against-0.0041 comparison is void, because `[S8b]` itself records that bar as unsatisfiable | guards called read-only |
| bank form marks gold (§4.4) | confirmed, corrected | P(gold \| regex) = 0.965 / 0.968, with TPR 0.902 per slot. The structural rule "rest starts with ` : `" has TPR 1.0 | 30,000 slots byte-checked |
| foreign-P2M random tier (§4.4) | confirmed, corrected | 72.96% foreign P2M, but 73.9% of solution modules import other solutions through shims, not 2 of 29,511; only 0.46% of foreign random slots are public and in scope. Ranker 0.732 / 0.666 against v2's 0.592 / 0.514 | new sample, seed and ranker |

**Code roots the verifiers corrected.**
- The text fallback is `scmd/tok/align.py:580-667`, not `:545-576`, which is the `.ilean` path.
- The value split is `scmd/lean/extract.py:648-656`.
- The unassemblable rows come from `scmd/common/schemas.py:133` with `assemble.py:207-211`.
- The random tier's composition comes from `scmd/data/distractors.py:484-488`.
- The copies are admitted upstream by `scmd/tok/corpus.py:112,124`; `build.py:441` is where a dedup
  would go, not the cause.

---

## 6 · Synthesis: green by construction

The best findings join lanes, and one theme runs through all six. **Each of v5c's green rows compares
the pipeline with itself:**

| row | why it cannot go red on the defect it names |
|---|---|
| `sufficiency_frac = 1.0` | compares BASE with the deps list BASE was built from (§4.2) |
| `render_exact_frac`, every round trip, `n_label_error` | compare the shard with the renderer that produced it, so a renderer defect stays at 1.0 (tokenization FR-T2; GAP-M4-001's precedent) |
| `near_dup_frac` | the signature begins with the declaration's own name, so a renamed copy never matches (§4.5) |
| `frozen_eval_population_leak = 0` | exact names, so renames pass (§4.5) |
| `is_degenerate` | an exact closer list, and the shim template has an argument (§4.1) |
| `leakage_count = 0` | name-level, while 35.4% of `file` held-out rows are content copies (§4.5) |
| `rows_outside_base_frac` | a lexer audit of first pieces, which cannot see field notation, leading dots, aliases or eaten markers (§4.2) |

**What held-out pass@k would measure on v5c.**
- On `novel_premises`, about 40–45% of rows are shims: point at the slot that restates the target.
- On `file`, a third of rows (57% of FLT helpers) are recall of a proof trained on verbatim.
- On mathlib held-out and on the frozen eval populations, the corpus is clean (0.6–1.7% exact copies;
  3/580 and 1/191).

Any v5c-trained number should be reported per role and per split. A pooled held-out pass@k would mostly
measure template-matching and recall.

**The three reasons share one mechanism: statements rendered from source text, keyed by name.**
- Docstrings get in because comments live in source text.
- Concepts arrive by name because `stmt_source` stops at the type, the type's record is filed under
  `.rec`, and the section's `variable`s are elsewhere in the file.
- The DAG never reaches a row because a slot is text, not a reference.
- The wrong-declaration slots, the collapsed concepts, the keyword and name leaks, the flattening
  hazards and the empty slots all follow from the same choice.

The renderer can be patched: widen `_KEYWORDS`, cut at `:=`, strip comments, add section variables.
Each patch is a new heuristic over source text, and tokenization FR-T1 shows the patches will
silently misplace every target pointer unless the references are regenerated with them. **The
structural fix is to render from terms, not text.** scmd-bench-v2 already reads statements and proofs
as kernel terms from `.olean`s, keyed by declaration id, with `type`, `value` and `refs` per constant.
That removes all three reasons by construction. It is the path the maintainer set for v6.

---

## 7 · Fragility register

This is the code that must not change without measuring the corpus again. It is ranked by silence ×
blast radius, and the entries are the lanes'; the full four-field text for each is in its lane report.
Throughout, **`corpus_id` folds input digests and a labels tag, not code**, so a rule change on the
same inputs rebuilds to the same id with different arrays (labels lane).

| id | code | what silently changes | guarded by |
|---|---|---|---|
| FR-L1 | `scmd/tok/align.py:549-553`, `:583`, `:589-599`, `:651-655`; `scmd/lean/deps.py:642-701` | the 60,675 text-fallback pointers (≥ 55,155 wrong); any binder-head or stop-char edit moves tens of thousands | `test_tok_align.py:637` asserts the fallback exists; nothing feeds it a section variable or an rcases `rfl` |
| FR-T1 | `scmd/data/build.py:564-575` (target pointers from frozen offsets) | every v5d renderer fix (keywords, `:=` cut, comments) shifts every later offset; pointers land on the wrong spans, with no error unless `occurrences.jsonl` is regenerated | nothing at build; the GAP-M2-032/033 fix clauses say it in prose |
| FR-T2 | `scmd/data/premise.py:138-159`, `build.py:322-330`, `:654` | every round-trip metric is relative to the renderer it would judge | nothing at corpus scale |
| FR-L3 / FR-P1 | `scmd/data/cli.py:176-181` (first record wins), `build.py:649`, `scmd/lean/ilean.py:63`, `:157` | which of 5,465 same-named declarations renders 6,462 slots; a record reorder or a new source moves it | nothing (M4 passes 27/27) |
| FR-L2 | `tools/corpus/ilean_occurrences.py:117-119`, `ilean_deps.py:124`, `align.py:380-397` | 34,043 label slots and all of `unpointed_gold_frac`; a style change flips thousands | one comma/brace test |
| FR-L5 | `build.py:821`, `cli.py:2666` | `sufficiency_frac` reads 1.0 whatever the deps rule | nothing that reads a proof |
| FR-V1 / FR-P4 | `scmd/lean/corpus.py:372-388`, `:506-512` | the 29,018 shims and 2,565 FLT `Iff.rfl` rows survive; the host config's count check has no producer | literal-string tests only |
| FR-S1 | `scmd/data/splits.py:548` (`novel_premises` tie-break) | any change to eligible names slides the alphabetical cut | nothing; a lexicographic slice satisfies every test |
| FR-S2 | `cli.py:2505` (near-dup signature = `target_text`) | v5d's GAP-M2-032/033 fixes move every near-dup row without the corpus changing | unit tests feed name-free bodies |
| FR-S3 | `splits.py:192-195` with `node1-v5.toml:103-151` | adding one file keeps 396 of 1,475 held-out files; one rename keeps 72 | nothing on the v5c branch |
| FR-2 / FR-T3 | `scmd/train/run.py:1066-1068`, `:1106-1107` against `build.py:655-671` | the bank-form gold tell (30.4%); a latent 72-token distractor budget against gold up to 248 | geometry refusal only |
| FR-1 | `run.py:1164` → `scmd/data/dataset.py:159` | 911 rows' gold lists and gold bans on a multi-environment corpus | a count check that catches 212 |
| FR-3 | `scmd/common/schemas.py:123-133` (`K_MAX`, `K_CHOICES`, `LP`) | 8,661 rows unassemblable; `collate` silently drops slots past 64 if geometry is threaded half-way | `ShardGeometry.assert_current` alone |
| FR-V2 | `ilean_deps.py:125-131` (statement-first dep order) | dep order is a label for any consumer that skips `assemble()` (shims = last slot, 29,017/29,018) | tests of `assemble()` only |
| FR-P2 | `cli.py:2317` (binary from the host file) | records from any binary build under the host's pin | nothing at build time |
| FR-P3 | `splits.py:713` (cross-source tie-break by name and TOML order) | 210 dropped blocks; reversed, 995 | mathlib-vs-other test only |
| FR-L4 | `ilean.py:161-167` (`written_matches`) | what BASE can contain: aliases, leading dots, 2.9M notation references | pins `ℕ` and `1` only |
| FR-S4 / FR-S5 | `cli.py:2500-2501` (first file of a duplicated name); `splits.py:507-509` (exact-name eval forcing) | a duplicated name's side; renamed eval targets train | a synthetic xfail; name-level tests |
| FR-V3 / FR-P8 | `scmd/lean/corpus.py:406-422`, `gates.toml:3230`; mathlib without `lean_options` | 207 largest solution files and 138 mathlib modules absent | nothing in `[S43c]` |
| FR-L6 / FR-P5 | `ilean_deps.py:246-256` (stamp probe of 4,096 lines) | a spliced deps file passes | a 2-line fixture |
| FR-T4 | `build.py:715` (`--refuse-unk` opt-in) | the next build without the flag ships `<unk>` | `[S43c].unk_rows_max`, this freeze only |
| FR-V5 | `config/sources/v5c-ambient.json` | declaring `rfl` ambient removes 92,006 slots and 18,585 rows' only pointer | token-ness only |
| FR-L8 | `scmd/data/atlas.py:937-941` | eight atlas columns read 0 where the value is unmeasurable | nothing |

---

## 8 · Proposed actions

Every action that moves or adds a threshold is a **proposal**, and its gate is the maintainer's.
- The window for pre-registering a v5d gate is open: no v5d build exists.
- The window for re-gating v5c is closed. v5c is frozen, and any new v5c row would be a bar added after
  the measurement it governs.

| # | action | cost / host | unblocks | gate? | owner |
|---|---|---|---|---|---|
| A1 | **Decide v5c's future.** Train on it with per-role, per-split reporting and the disclosures below, or treat it as superseded by the term-level v6 corpus (§6). | a decision | everything below | — | **maintainer** |
| A2 | **Rule on field notation, projections, leading dots and aliases.** Article 1(a) against the first-piece rule (labels F6); 4.43M occurrences at stake. | a ruling plus an amendment | Articles 1 and 3 on every future corpus | constitution | **maintainer** |
| A3 | **Rule on the shims.** Enforce the host config's "almost no rows" (a view filter, about 1 hour, no rebuild), or reverse it in writing. | 1 h | `novel_premises`; 44.7% of its test side | view spec | **maintainer** |
| A4 | **Re-draw `novel_premises`** with a real rarity signal or a seeded draw, and group copied helpers and problem families on one side. | hours plus a rebuild | honest held-out numbers | yes (v5d) | **maintainer** |
| A5 | **Restrict the text fallback.** Read section `variable` binders; never point pattern `rfl`, case labels or notation. Fix the label exemption at the deps stage and in the target (labels L1/L2). | about 1 day | 55k wrong pointers, 34k label slots | report-only row, then a gate (v5d) | working thread |
| A6 | **Key premise renderings by declaring module** (L3), and key assembly gold by (module, name) (distractors A3). | about 2–4 h | 3,659 wrong-declaration slots; 911 rows' gold bans | no | working thread |
| A7 | **Record slot-side GAP-M2-032/033,** empty slots, dropped section variables and the eaten-marker comments as gap entries, and correct GAP-M2-029's attribution. | minutes | the ledger saying what the corpus ships | no | via `stage-audit` |
| A8 | **Correct Article 13's committed figures** in `doc/corpus-constitution.md`. On v5c they are 33,837 rows / 35,453 slot occurrences / 410 targets, not 22,714 / 21,829 / 271; the v2 and v5b rows are lower bounds by the same mechanism. Make `comment_audit.py` render from `stmt_source` so it sees eaten markers. | about 1 h | Article 13's own measurement | no | lead or working thread |
| A13 | **Record in R4's history** (the retirement block and pre-registration row 16, via `stage-audit`) that condition 3 was read on an alphabetical A–E slice of corpus_v2 (33.6% CategoryTheory). R4 is retired, and the record should still say what it measured. | minutes | the historical record | no | via `stage-audit` |
| A9 | **Pre-register v5d rows** for within-training redundancy, per-role composition, a non-tautological sufficiency check (a Lean gold-render oracle on a pinned sample), and gold/distractor separability. | hours of drafting | v5d's freeze meaning something | **yes** | **maintainer** |
| A10 | **Disclose machine authorship** in the report's first paragraph and in whitepaper §7, as `caveats.md` §9 requires. | minutes | reading any v5c result | no | working thread |
| A11 | **Lean checks priced here:** decoded-gold elaboration on a pinned sample (tokenization A-T8, 3–4 h to build, 1–4 h on node1); a gold-render oracle on the 4,212 rows of wrong fallback pointers (labels L5, about 15 min). | 15 min to 8 h | whether the flattened and relabelled rows still verify | report-only | working thread |
| A12 | **Prefer the term-level corpus.** Wire LeanDLLM to consume a scmd-bench-v2 release by `database_id`, which removes all three reasons by construction. | days | Article 12 | yes (v6) | **maintainer** |

A2 and A3 are the two that change what every other number means, so they should be decided first.
A8 corrects this project's own Article 13 figure, committed on 2026-09-28 at `463377e`, and should
land before anyone quotes it.

---

## 9 · Not measured, and why

- **Whether decoded and flattened gold still elaborates.** Needs Lean; priced as A11. Neither of
  `[S15]`'s paired numbers exists for v5c.
- **Whether any tell is exploited.** No v5c-trained checkpoint exists, and no training config opts
  into a v5c shard.
- **Whether copied helpers mean the same thing in both problems.** Needs a REPL pass over sampled
  pairs.
- **Near-duplicates at Jaccard 0.9 within training.** Only exact, name-canonical keys were computed,
  which gives a lower bound.
- **The 1,103 ambiguous multi-module slots.** Resolving them needs import-closure resolution: about 1–2
  hours, no Lean.
- **The kernel-term surplus per row.** The atlas's surplus join is empty, because the scmd-bench FLT
  base failed its roundtrip.
- **Style beyond the atlas tactic classifier,** and per-line authorship inside FLT, for which no finer
  record than ATTRIBUTION.md exists.

---

## Appendix · Where everything is

- Scratch root: `/data/scmd/scratch/v5c-review/`. Analysis, not evidence.
  - **Its text evidence is committed** at `doc/corpus-review-2026-09-28/`: every path below, the
    dossiers excepted, byte for byte.
  - The dossiers and the small script outputs are archived at
    `/data/scmd/archive/corpus-review-2026-09-28.tar` (sha256 `8554d9cd…`).
  - The roughly 13 GB of bulk outputs stay in scratch, re-derivable by the committed scripts.
  - `doc/corpus-review-2026-09-28/INDEX.md` has the table and the verification commands.
  - `README.md`, `CONTEXT.md` and `REVIEWER_BRIEF.md`: the review's setup.
  - `build_dossiers.py` and `dossiers/row_<i>.{md,json}`: the 200-row sample (seed `20260928`) and its
    dossiers.
  - `results/batch_*.jsonl` and `aggregate.py`: the hand review.
  - `lanes/{variety,tokenization,labels,distractors,splits,provenance}.md`: the lane reports, each with
    re-derivation commands. Their scripts are under `tmp/<lane>/`.
  - `verify_*.md`: the refutation passes.
  - Lead instruments: `concept_census.{py,json}`, `binder_gap.{py,json}`, `dag_closure.json`,
    `slot_lengths.json`, `lead_notes.md`.
- The constitution and Article 13: `doc/corpus-constitution.md` on `corpus/constitution` @ `463377e`.
