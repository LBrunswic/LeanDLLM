# Variety lane — what corpus_v5c is made of, and where it is not varied

**2026-09-28 · code `corpus/v5c-premise-boundary` @ `0fc3df9` (built at `508d056`) · host node1 ·
corpus_id `d8edcd7502f2560e` (`d8edcd7502f2560e53864e5f8ea995408613d3b739ee253490532574cb0e2386`) ·
tokenizer ms16k · geometry lt 8192 × ly 16384 × lp 256 (name_lp 8) × k_max 208**

Analysis, not evidence. Read-only: nothing here edits a repository, `reports/` or `gates.toml`. No
Lean, no REPL. Every v5c figure below was measured today by a scratch pass under
`/data/scmd/scratch/v5c-review/tmp/variety/` (`a01`…`a23`, each a few lines of numpy over
`atlas.npz` / `atlas.sqlite`, or over the shard's offset arrays joined to
`/data/scmd/data/v5c/deps_ilean_v5c.jsonl`; the slowest pass is 25 s). Only top templates and
samples were decoded. corpus_v2 figures (`9831f3a0501bc66a`) are quoted from
`doc/lean-dataset-review.md` and are baselines, not re-measured. `[S43c]` figures are quoted from
`reports/S43c-M2-dataset.json` / `SUMMARY.json` and are not re-derived here unless stated.

**Which of the three this is:** a different corpus from both precedents. corpus_v5c is four
sources of which three are one AI-agent-written FLT repository (`flt/README.md`: "The Lean sources
were produced by AI agents … written to be checked rather than read: names are machine-generated").

---

## 0 · The lane's answer

**corpus_v5c is not a bigger mathlib corpus. It is an FLT-pipeline corpus with a mathlib stratum,
and on the axes that decide what a diffusion prover learns it is narrower than its row count.**

- **What the model learns to WRITE is P2M.** Helpers and flagship solutions are 65.8% of rows but
  **91.6% of proof tokens and 89.9% of proof-pointer tokens**; mathlib is 27.7% of rows and **6.8%
  / 8.4%** (§1). One FLT subject, `ModularCurve`, is **19.78% of all rows** — more than mathlib's
  four largest top-level theories combined.
- **One-fifth of the rows repeat another row's statement** (20.08%, 140,025 rows; 18.54% inside the
  three-way trainable set), through three mechanisms: each flagship statement ships twice (solution
  + `Theorems` shim, identical in **97.59%** of 28,263 pairs); P2M helper blocks are copied across
  solution files (40,091 classes over 147,780 helper rows, up to 133 files per lemma); and 14.52% of
  helper rows are exact (statement, proof) copies (§2.5).
- **9.62% of rows (67,089) are degenerate or a one-slot lookup by construction** — 29,018 shims
  whose proof is the same 12-token line, 22,549 single-pointer `rfl`/`Iff.rfl` proofs, 5,563
  single-pointer term aliases, 9,959 one-call automation proofs that select nothing (§2.1–2.4). The
  shims are the case a written rule forbade (`config/hosts/node1-v5.toml:128-146`).
- **The positive is large and real**: zero-gold rows fell from corpus_v2's **31.50% to 0.78%**, the
  slot order is provably shuffled at assembly, the flagship solutions are highly varied, and the
  deps join is exact on every row (§4). But 44.8% of gold slots are now the **statement's own
  vocabulary**, so the lemma-selection demand is the proof-only 55.1% — median **3** slots per row,
  **1** on mathlib — and 12.19% of rows select no library lemma at all (§3.3).

---

## 1 · What the model actually learns from this mix

**How the loss weights the mix (code, not assumption).** `collate` pads every proof to the fixed
`ly` (`scmd/data/dataset.py:252`); `corrupt` masks every position of that canvas, tail included
(`scmd/model/noise.py:362-363`); the objective scores tail positions at `pad_weight = 1.0` by default
(`scmd/model/objective.py:417`, `:527-532`) and folds a weighted SUM over masked positions
(`:180-212`). So the **total loss mass per example is roughly constant (row-weighted)**, while the
**content and pointer supervision is proof-token-weighted**. Both views are needed:

| role (atlas `role`) | rows | share | 3-way trainable share | proof tokens | proof pointer tokens | target tokens | gold slots |
|---|---:|---:|---:|---:|---:|---:|---:|
| `solution_helper` (P2M local lemma) | 430,695 | 61.76% | 65.38% | **66.49%** | **68.66%** | 54.77% | 64.0% |
| `library` (mathlib `db584cd6`) | 193,253 | 27.71% | 26.05% | **6.82%** | **8.39%** | 8.08% | 13.1% |
| `theorem_shim` (FLT `Theorems.*`) | 29,018 | 4.16% | 2.04% | 0.41% | 0.36% | **17.93%** | 7.2% |
| `solution` (flagship `….solution`) | 28,313 | 4.06% | 4.30% | **25.06%** | **21.19%** | 18.19% | 14.1% |
| `definition_support` (FLT `Definitions.*`) | 16,114 | 2.31% | 2.22% | 1.21% | 1.40% | 1.03% | 1.6% |
| totals | 697,393 | | 624,660 (89.57%) | 84,277,481 | 8,118,843 | 84,805,542 | 7,581,162 |

(`a12_mass.py`, `a14_straddle.py`; re-derivable from `atlas.sqlite` in one query, §8.) Note the
target column: **36.1% of all target tokens are flagship statements, each shown twice** (solution
and shim, §2.1).

**V1 · The proof language the model is trained on is 91.6% P2M.**
- **(a)** above, `d8edcd7502f2560e`. At a narrower view the mathlib share rises but P2M still
  dominates: at `128×384×64` mathlib is 17.7% of proof tokens and helpers 77.7% (`a12`). The style
  differs measurably (`a02`, atlas tactic families, share of tactic spans): P2M is a `have`-chain
  language — `have`-family 27.3% (helpers) / 36.4% (solutions) against mathlib 13.1% — and
  simp-light — simp-family 7.9% / 4.4% against mathlib 19.4%; structured proofs (tactic depth ≥ 2)
  are 14.59% of helpers and 44.23% of solutions against 2.89% of mathlib.
- **(b)** `scmd/tok/corpus.py:112, :124` — the build's population predicate is `is_thm and
  proof_source` with no role term, so every theorem of every P2M solution file is a candidate row;
  `config/hosts/node1-v5.toml:98-116` admits `flt_p2m` (29,513 modules) as a row source.
- **(c)** `[S41]`'s `local_helpers_rule` (`config/gates.toml:4745-4785`) admits helpers **for
  diversity** — "the question is whether they contribute to proof diversity" — on an 800-file
  measurement that §2.5 shows understates cross-file duplication ~3–5×. **Nothing warrants the
  resulting shares**: no gate bounds any role's or source's share of rows or of proof tokens
  (`[S21].examples_per_source` is report-only), and C1/C2 in the whitepaper are stated about the
  task, not about whose proofs teach it.

**Subject.** All rows by atlas `subject` (`a09_subject.py`): 456 subjects, effective number
(exp entropy) 33.7; **`ModularCurve` 137,944 = 19.78%**, `AutomorphicForm` 8.98%,
`LanglandsTunnell` 7.38%, `AlgebraicGeometry` 5.33%, `CerednikDrinfeld` 5.02%, then mathlib's
`Algebra` 4.73%. FLT alone (504,140 rows): 437 subjects, effective 21.1, top-1 27.36%, top-5 63.54%.
mathlib alone: 30 top-level theories (effective 15.7, top-1 `Algebra` 16.01%), 1,179 two-level
topics (effective 291.8), 2,251 top-level namespaces by name (effective 198.7, `<root>` 11.44%).
Helpers are 98.59% under the pipeline namespace `P2MW`, so the name axis says nothing about them —
the atlas's module-path `subject` is the right axis (`scmd/data/atlas.py:171-176`). Per FLT problem
(`solution_key`): 21,560 problems carry helper rows, p50 10, p90 50, p99 142, max 382; the top 10%
of problems hold 43.53% of all helpers.

**What a narrower training view would keep** (`a02_style.py`; a row is kept iff `target_len ≤ lt`,
`proof_len ≤ ly`, `n_premises ≤ k`, the build's own `>` tests at `scmd/data/build.py:534,586,638`):

| view | rows kept | solutions kept | shims kept | role mix of kept (lib / helper / sol / shim / def) |
|---|---:|---:|---:|---|
| 128×384×64 (v5a's) | 81.1% | **21.7%** | 28.8% | 33.7 / 61.1 / **1.1** / 1.5 / 2.7 |
| 256×512×64 | 90.8% | 42.2% | 55.1% | 30.4 / 62.7 / 1.9 / 2.5 / 2.5 |
| 512×1024×128 | 95.9% | 64.8% | 76.3% | 28.9 / 62.7 / 2.7 / 3.3 / 2.4 |
| 1024×2048×208 | 98.3% | 82.3% | 88.7% | 28.2 / 62.3 / 3.4 / 3.8 / 2.3 |

The geometry is a role filter: the flagship solutions — the richest selection problems (§4, P5) —
are the first thing a narrow view deletes. No training config for v5c exists yet (every shipped tier
refuses the shard until one opts into target pointers), so which row applies is undecided.

---

## 2 · Templated, degenerate and re-proved strata

| stratum (disjoint) | rows | lib | helper | sol | shim | def | instrument |
|---|---:|---:|---:|---:|---:|---:|---|
| shim: `by p2m_exact_reverting @_root_.⟦P⟧` | 29,018 | — | — | — | 29,018 | — | `a05`, `a19`, sqlite |
| single pointer to `rfl` / `Iff.rfl` | 22,549 | 19,984 | 2,173 | 1 | — | 391 | `a21` |
| single pointer to another constant (term alias `:= foo`) | 5,563 | 4,068 | 1,274 | 93 | — | 128 | `a21` |
| tactic proof, ≤ 1 span, no pointer (`by simp`, `by ring`, `by grind`, …) | 9,959 | 6,017 | 3,688 | 147 | — | 107 | `a21` |
| **total** | **67,089 (9.62%)** | 30,069 (15.56%) | 7,135 (1.66%) | 241 (0.85%) | 29,018 (100%) | 626 (3.88%) | |

(28 further single-pointer rows point at `trivial`/`True.intro` and are in neither pointer row.)

### 2.1 · V2 — The `Theorems` shims are one template, and a written rule said they must not be rows

- **(a)** `d8edcd7502f2560e`, `atlas.sqlite`: 29,018 `theorem_shim` rows; **29,017** have
  `proof_len = 12`, `n_tactics = 1`, and exactly one proof pointer (`a01`, sqlite §8). Decoded: the
  proof is `by p2m_exact_reverting @_root_.⟦P⟧`, and in dep order the pointer is the **last** slot
  in 29,017 of 29,018 (`a19`) — the flagship `P2MW.S_<stem>.solution`, whose canonical statement is
  **identical** to the shim's in 27,583 of 28,263 pairs (97.59%, `a07`). 47.12% of those pointed
  solution slots sit at the 248-token rest cap. 29,018 is **98.3%** of the 29,511 shim modules.
  12,739 shims are three-way trainable (2.04% of trainable rows); `novel_premises` holds out 15,610.
- **(b)** `scmd/lean/corpus.py:372-374, :380, :386-388` — the degenerate screen's closer sets are
  `{decide, decide +kernel, native_decide}`, term `{rfl}` and the opt-in menu `{rfl, simp, norm_num,
  omega, trivial}`; `degenerate_closer` matches the whole proof by exact string (`:506-512`), so
  `p2m_exact_reverting @_root_.X` passes. The screen's own boundary rule (`:367-371`, "`by simp
  [foo]` never is [degenerate], because naming `foo` is exactly the selection") treats any named
  constant as selection — which a restatement lookup is not. `scmd/tok/corpus.py:112, :124` then
  admits the block.
- **(c)** **Warranted against, twice, in writing**: `config/hosts/node1-v5.toml:128-146` — "THIS
  SOURCE IS ADMITTED AS A PREMISE UNIVERSE AND MUST CONTRIBUTE ALMOST NO ROWS … 29,511 rows of 'cite
  the one thing' would be 13% of the corpus teaching that `BASE` selection is a one-element lookup …
  `[S42]` SHOULD CHECK THAT AND NOT ASSUME IT: if `flt_theorems` emits a row count anywhere near
  29,511, the screen is not reaching `p2m_exact_reverting`"; and
  `doc/corpus-v5-variants-2026-09-11.md:137-140` — "`Theorems` must not become 29,511 training
  targets." No gate row implements the check (`grep` of `[S42]`, `[S43]`, `[S43c]` for
  shim/Theorems: none), and no later dated decision reverses the rule. At v5a's narrow geometry the
  risk was masked (7,808 shims, 1.4%) because `lt = 128` dropped 73% of them; the wide geometry
  un-masked it. **The prediction fired and nothing read it.**

### 2.2 · V3 — The `rfl` stratum: a degenerate class kept by an inherited reason, and one the screen misses

- **(a)** `d8edcd7502f2560e`: `is_degenerate` = 18,659 rows, **all mathlib** (9.66% of mathlib);
  18,585 of them have the proof `⟦rfl⟧` (`a10`). Decoded samples (`a18`): `Int.fib_one : ⟦P0⟧ 1 = 1`
  → proof `⟦P1⟧`, slot P1 ` : ∀ {α : Sort u_1} {a : α}, a = a`. Separately, **`⟦Iff.rfl⟧` is the
  whole proof of 3,964 rows** — 2,173 helpers, 391 definitions, 1 solution and 1,399 mathlib — and
  `is_degenerate` is 0 on them.
- **(b)** mathlib: `scmd/common/paths.py:509-523` refuses `drop_degenerate_proofs` on source 0 as a
  load error. `rfl` is a slot at all because the ambient `A` is one constant
  (`config/sources/v5c-ambient.json`, `inferInstance`) and core constants are BASE
  (`scmd/data/ilean_deps.py:5-10`, `:121-122`); `rfl` is a gold slot in 92,006 rows (13.19%).
  FLT `Iff.rfl`: `DEGENERATE_TERM_PROOFS = {"rfl"}` (`scmd/lean/corpus.py:380`) and the opt-in menu
  has no `Iff.rfl`.
- **(c)** The mathlib refusal's stated reason is corpus_v2's freeze: "screening its declarations
  moves corpus_v2's corpus_id `9831f3a0501bc66a`, which `[S20].legacy_corpus_v2_id` pins" and "the
  freeze is deliberately one-variable" (`paths.py:510-517`; `config/sources/generated-subtrees.json`
  `defaults._why`). **That reason does not bind corpus_v5c**, which is a different mathlib
  (`db584cd6`), a different ambient and a different corpus_id — so the 18,585 rows are kept by an
  argument about a different artifact. The screen's own motivation text says such a row "teaches
  selection over BASE nothing". For `Iff.rfl`, `[S41]`'s own measurement named it (`gates.toml:4764-4765`,
  "`rfl` x503, `Iff.rfl` x70, `by decide` x45") and claimed "the screen that removes the rest already
  exists" (`:4776-4777`) — it does not reach `Iff.rfl`; **nothing warrants the 2,565 FLT survivors**.

### 2.3 · V4 — Term aliases: 5,563 proofs that are one other constant

- **(a)** `d8edcd7502f2560e` (`a21`): 5,563 rows whose whole proof is one pointer to a non-`rfl`
  constant (mathlib 4,068, helpers 1,274): the statement restates (or specialises) a slot. Top
  pointed: `inf_le_left` 80, `Subtype.val_injective` 44, `Subtype.coe_injective` 43.
- **(b)** Nothing screens them: `test_a_proof_that_selects_anything_is_not_degenerate`
  (`tests/unit/test_corpus_screens.py:303-313`) pins `"Nat.le_refl n"` — a term citation — as NOT
  degenerate, deliberately.
- **(c)** Deliberate by the screen's rule ("a term-mode citation" is selection). Recorded as a
  near-degenerate stratum, not a defect: selecting the one slot whose type *is* the target is a real
  but trivial selection. Nothing sizes it.

### 2.4 · V5 — One-call automation that selects nothing

- **(a)** `d8edcd7502f2560e` (`a21`, `a23`): 9,959 rows are a tactic proof of ≤ 1 span with no
  pointer (mathlib 6,017 — `by simp` 1,535 + `by⏎simp` 566, `by grind` 455 + 258, `by aesop`
  154 + 69, `by cat_disch` 254, `‹_›` 270; helpers 3,688 — `by ring` 882, `by simp` 287 + 255,
  `by group` 109). Beside them: 5,419 zero-gold rows (`SUMMARY.detail.build.n_no_deps` = 5,419 =
  atlas `n_premises = 0`, two routes agreeing).
- **(b)** `scmd/data/build.py:722-723` — `if not deps: stats.n_no_deps += 1` counts and **emits**.
- **(c)** `[S41].local_helpers_rule = "nonempty_deps_and_not_degenerate"` (`gates.toml:4783`)
  admits a helper only with a non-empty dep set; **no build code enforces its non-empty half**
  (`local_helpers_rule` occurs only in `tools/measure/v5_flt_audit.py:208`, which prints it), and
  1,565 zero-gold helpers ship. Under v5c's depth-1 rule the half is near-vacuous anyway (statement
  vocabulary makes deps non-empty), so the rule's intent — "a proof that selects nothing is not a
  training example for it" (`gates.toml:4776-4777`) — is measured in §3.3 instead.

### 2.5 · V6 — Re-proved and copied: one row in five repeats another row's statement

**Instrument** (`a03` → `a06` → `a07`): each row's TARGET with its leading own name stripped and
every pointer replaced by the NAME of the constant it denotes (joined positionally to its own
`(module, full_name)` deps record); two rows are twins iff these byte strings are equal. This is
the statement **as the model reads it** (section variables are invisible in both). It is exact, so
it is a **lower bound** on `[S21]`'s Jaccard-0.9 near-duplication; the 16,229 GAP-M2-033 rows that
keep a keyword after the name cannot match and lower it further.

- **(a)** `d8edcd7502f2560e`: 557,368 distinct statements over 697,393 rows — **140,025 redundant
  rows (20.08%)**; 30.03% of rows are in a class of ≥ 2. Inside the three-way trainable set:
  **115,841 of 624,660 (18.54%)**. By role (in a class ≥ 2 / within-role redundancy): helpers
  **34.86% / 25.07%**, solutions 97.49% / 0.26%, shims 95.17% / 0.24%, definitions 6.07% / 0.74%,
  mathlib **1.58% / 0.83%**. Class composition: helper-only 39,545 classes over 143,743 rows;
  shim+solution 25,718 / 51,566; helper+shim+solution 1,780 / 6,134 (1,476 helpers restate their
  own file's solution); mathlib-only 1,400 / 3,003.
  - **Helper copies are cross-file**: 40,091 helper-only classes span ≥ 2 solution files (278 stay
    within one), covering 147,780 helpers (34.31%); files per class p50 2, p90 6, **max 133**.
    37.81% of helpers carry a local name suffix that ≥ 2 files share (`a17`). Worked family
    (`a22`): `…ord_nonneg_of_mem {f : F} (hf : f ∈ v.toValuationSubring) : 0 ≤ v.ord f` is a helper
    in **133 solution files**, under different sub-namespaces (`WAff1`, `W11AbelDiff`,
    `AlgebraicCurve.Place.TraceDifferentBound`, …), 7 distinct proofs, **118 identical**.
  - **Exact (statement, proof) copies**: 62,525 helper rows (14.52%) are redundant copies (`a17`).
    By proof alone (name-canonical): 20.02% of all rows redundant; mathlib 19.92%, helpers 22.69%,
    solutions 0.54% (`a07`).
  - **The rate is N-dependent, and `[S41]` measured it at N = 800 files** (`a16`, five seeds, one
    fixed key): helper rows in a duplicate PROOF class 9.66% (sd 0.25) at 800 files → 16.61% at
    3,000 → 24.61% at 10,000 → **29.95% at all 21,560**; duplicate STATEMENT class 6.90% →
    **34.44%**; exact (statement, proof) pair 3.65% → **20.27%**. Pairs need both members in the
    sample, so a sample of 3.7% of the files sees a small fraction of the cross-file mass — the
    same quadratic trap `doc/corpus-review-2026-08-19.md` §8 recorded for the v3 variety lane.
- **(b)** Nothing de-duplicates within a corpus: the only duplicate screen on the build path is
  `keep_files` (`scmd/data/build.py:441-445`, cross-SOURCE, by NAME — 210 losers); `[S21]`'s
  near-duplicate check is a judgement over held-out vs train and never drops a row. The copies
  originate upstream in the FLT pipeline (helper blocks re-declared per solution file); the corpus
  inherits them through `scmd/tok/corpus.py:112, :124`.
- **(c)** `[S41]` (`gates.toml:4748-4763`): "distinct proof bodies … 0.8971", "rows in a duplicate
  class … 16.045%", "THE HELPERS ARE NOT FILLER AND THE MEASUREMENT SAYS SO" — measured over 800 of
  29,511 files; its diversity premise does not survive scaling (29.95% under this key at full N,
  3.1× the 800-file value under the same key). `[S21].near_dup_frac_max = 0.005` bounds held-out
  vs train only, and has no external citation (the 2026-08-19 review's §12 finding). **Nothing
  warrants or bounds within-train redundancy.**
- **Cross-lane (splits lane owns it):** the same families are the `near_dup_frac = 0.345029` failure
  (GAP-M2-029). Held-out rows with an exact twin in the three-way trainable set (`a14`): `file`
  25.64% (shims 86.10%, solutions 40.74%, helpers 32.65%, mathlib 1.29%), `novel_premises` 41.65%
  (shims 90.88%), `temporal` 1.46%.

**Statement SHAPE** (pointers kept as first-occurrence indices, names abstracted — `a04`): 51.92% of
rows share a shape with another row (mathlib 16.83%, helpers 62.92%); the top shape
`<name> : ⟦P0⟧ ⟦P1⟧` covers 1,446 rows. Much of that is natural (`Injective f`, `Continuous f`);
reported as the upper envelope of statement monotony, not as a defect.

**Proof TEMPLATES** (pointers abstracted to one symbol — `a04`, `a05`): 357,530 distinct templates;
60.20% of rows share theirs, **12.50% sit in a template of ≥ 1,000 rows** (mathlib 18.72%, helpers
4.69%, solutions 0.36%). Top: the shim line 29,017 · `⟦P⟧` 28,074 · `by simp [⟦P⟧]` 4,203 ·
`by rw [⟦P⟧, ⟦P⟧]` 3,956 · `by rw [⟦P⟧, ⟦P⟧, ⟦P⟧]` 3,391 · `⟦P⟧ _` 2,527 — the first 40 templates
cover 14.75% of the corpus.

### 2.6 · V7 — A byte cap written for data dumps removes the 207 largest flagship problems

- **(a)** Filesystem census (`a13`, `a20`): `P2M/Sol` has **207 files over 262,144 B** (105,282,079
  B = **11.93% of P2M/Sol bytes**, mean 509 KB, max 1,649,185 B); they emit **0 solution and 0 helper
  rows** — the modules are absent from `records.jsonl` — while **146 of their shims remain**, each
  a row whose proof points at a solution the corpus never shows proved. GAP-M2-016's two detectors
  on v5c: median file size mathlib 7,621 B / flt_p2m 15,293 B (2.0×) / Theorems 2,532 B /
  Definitions 4,809 B; files over 256 KB mathlib 0 / **flt_p2m 207** / 0 / 0. Bytes per emitted
  row: mathlib 502, flt_p2m 1,922, flt_theorems 9,496, flt_definitions 793.
- **(b)** `scmd/lean/corpus.py:406-422` `gates_file_bytes_max` → `config/gates.toml:3230`
  `source_file_bytes_max = 262144`, a per-file exclusion at enumeration.
- **(c)** The cap's warrant is the data dump — "What it catches is the data dump: LeanBridge ships a
  single 56,421,608 byte LMFDB table" (`scmd/lean/corpus.py` docstring of `gates_file_bytes_max`,
  `[S19]`). **Nothing warrants applying it to P2M solution files**, where it deletes the longest
  genuine proofs; GAP-M2-016's `fix` proposed the ">4 files over the bound" detector as a SOURCE
  signal precisely because the per-file exclusion "never rejects a SOURCE" and hides its count —
  here it fires at 207 and is read by no v5c row.

---

## 3 · Length, subject and citation demand by role and library

### 3.1 · Lengths (`a01`, atlas; tokens are ms16k ids, a pointer is one token)

| role | target p50 / p90 / p99 / max | proof p50 / p90 / p99 / max | gold slots p50 / p90 / p99 / max | slot rest mean / p50 / p90 | tactics p50 |
|---|---|---|---|---|---:|
| mathlib | 30 / 57 / 122 / 2,105 | **11** / 66 / 304 / 3,458 | 4 / 10 / 27 / 114 | 22.1 / 16 / 43 | 1 |
| helper | 80 / 162 / 601 / 8,177 | 42 / 303 / 1,380 / 13,834 | 8 / 23 / 57 / 208 | 28.0 / 19 / 55 | 4 |
| solution | 233 / 1,213 / 5,397 / 8,190 | 249 / 2,071 / 6,203 / 15,890 | 27 / 82 / 152 / 208 | 32.5 / 17 / 67 | 14 |
| shim | 223 / 1,154 / 5,323 / 8,190 | **12 / 12 / 12 / 61** | 14 / 38 / 81 / 146 | 28.2 / 14 / 54 | 1 |
| definition | 45 / 88 / 209 / 1,308 | 22 / 143 / 664 / 12,065 | 6 / 15 / 33 / 73 | 26.5 / 19 / 53 | 2 |
| **all** | 69 / 181 / 1,187 / 8,190 | 26 / 255 / 1,637 / 15,890 | 7 / 23 / 70 / 208 | 27.9 / 18 / 54 | 2 |

- **mathlib's shape is corpus_v2's**: proof p50 11 in both; target p50 30 against v2's 29 (the v5c
  target counts each constant as one pointer token and begins with the declaration's name).
- **`K_MAX` now binds**, reversing corpus_v2's "max 55 against 64": 69 rows were refused over 208
  (`[S43c]` `n_over_kmax`), 5 sit at exactly 208, and **8,661 rows exceed 64** — 4,775 of them
  flagship solutions (**16.9% of all solutions**), 2,957 helpers, 849 shims, 76 mathlib. Cause:
  depth-1 BASE carries the statement's vocabulary (`scmd/data/ilean_deps.py:102-132`); warrant:
  Article 3 (vocabulary is boundary). Mean gold slots 10.87 against v2's 2.23 (429,538 / 192,836).
- **Slot rests**: 7,581,162 slots, mean 27.88, p50 18, p90 54; 1.02% at the 248 cap; 6.09% would
  exceed corpus_v2's 72.
- **Target composition — the own name**: the leading declaration name is **22.7% of all target
  tokens**; for helpers it is 38.6 tokens on average, **35.8% of their target** (the parent
  problem's stem plus a pipeline sub-namespace). Cause: `scmd/data/build.py:329`
  (`render_premise(decl["full_name"], …)`). Warrant: the constitution lists "every target begins
  with the declaration's own name … so the statement tells the model which theorem it is" as a
  construction DEFECT (`corpus/constitution:doc/corpus-constitution.md:560-562`). This lane only
  sizes it.

### 3.2 · Citation demand (`a06` → `a08`; premise origin from `env_names_v1.flt_p2m.tsv`)

| population | citations | distinct premises | cited once | top-1 | top-64 | top-1000 | Gini |
|---|---:|---:|---:|---|---:|---:|---:|
| corpus_v2 (quoted) | 429,538 | 105,567 | 49.02% | `mul_comm` 0.451% | 8.07% | 27.47% | 0.634 |
| v5c all gold slots | 7,581,162 | 671,070 | **57.24%** | **`Fin` 1.337%** | **20.57%** | 50.78% | **0.876** |
| v5c slots the TARGET points at | 3,393,066 | 128,148 | 33.89% | `Fin` 2.671% | 34.72% | 70.36% | 0.909 |
| v5c PROOF-ONLY slots (lemma selection) | 4,176,206 | 622,767 | 64.79% | `rfl` 2.087% | 16.68% | 43.76% | 0.818 |

v5c's citation demand has **both a head v2 lacked and a longer tail**. The head is statement
vocabulary and core: `Fin` 101,333, `rfl` 92,006, `Algebra.algebraMap` 72,557, `Set` 58,499,
`Field` 52,558, `CommRing` 47,601, `congrArg` 34,551. The tail is P2M's file-local helpers: 483,283
distinct P2M premises carry only 12.94% of citations. By origin (all slots): Mathlib 63.29%,
Definitions 14.23%, P2M 12.94%, core `Init` 8.12%, Theorems 1.34%, Batteries/Lean 0.07%.

Roots: **(b)** the head is caused by depth-1 BASE carrying statement vocabulary and core constants
(`scmd/data/ilean_deps.py:5-10`, `:125-131`; `A` = `[inferInstance]` only), the tail by same-module
private helpers being boundary (constitution Article 3 item 4). **(c)** Article 3 warrants both; no
gate bounds concentration, and corpus_v2's reading that citation demand "has a long tail and no
head" — the number `doc/lean-dataset-review.md` §2 gave GAP-M2-002's "Lean has no stopwords" —
**does not transfer to v5c**: the head exists (top-64 20.57%, Gini 0.876) and it is types and `rfl`.
Anything tuned on v2's headless distribution (BM25 saturation, frequency-matched distractor draws)
should be re-checked by the distractors lane.

### 3.3 · Selection demand — what the proof must choose that the target does not show

From the arrays (`a03`, `a04`, `a11`; slots classified by whether the target and/or the proof
points at them):

| role | target-only | both | proof-only | unpointed | rows with ≥1 proof-only | library-lemma selections / row: mean · p50 · p90 | rows selecting NO library lemma |
|---|---:|---:|---:|---:|---:|---|---:|
| mathlib | 40.5% | 3.3% | 56.1% | 0.12% | 86.58% | 2.49 · **1** · 6 | **50,826 (26.30%)** |
| helper | 29.6% | 8.9% | 61.3% | 0.13% | 94.65% | 6.30 · 4 · 14 | 31,566 (7.33%) |
| solution | 37.5% | 10.9% | 51.2% | 0.40% | 98.74% | 17.68 · **9** · 47 | 386 (1.36%) |
| shim | 94.7% | 0.0% | 5.3% | 0.00% | 100% | 1 · 1 · 1 (the solution) | 1 |
| definition | 36.3% | 7.1% | 56.6% | 0.08% | 91.63% | 3.95 · 2 · 9 | 2,230 (13.84%) |
| **all** | **36.97%** | **7.79%** | **55.09%** | 0.157% | 92.73% | 5.43 · **3** · 13 | **85,009 (12.19%)** |

("Library" = not core `Init`/`Std`/`Lean`/`Batteries`. The 12.19% splits into 34,324 rows whose
proof-only slots are all core — mostly `⟦rfl⟧` — and 50,685 whose proof points at nothing the target
does not already name.) The unpointed total, 11,890 / 7,581,162 = 0.001568, reproduces `[S43c]`'s
`unpointed_gold_frac` exactly, and target-only + unpointed = 0.3713 reproduces its proof-only
0.371222 — an independent route agreeing.

**Reading it.** 44.8% of gold slots are named by the TARGET, which carries pointers to them, so they
are identifiable without selection; of the slots the proof points at, 12.4% are also target-named
(copyable) and 87.6% must be selected. The C1 regime is therefore: median 3 lemma selections per row
(mathlib 1), against a BASE whose gold part is 45% vocabulary. That is warranted — Article 3 makes
vocabulary boundary and the maintainer's criterion is "what the model must be able to WRITE" — but
it means `n_premises` (mean 10.87) overstates selection demand ~2×, and any stratification of
pass@k by `|BASE|` should use proof-only counts.

### 3.4 · Proof style (`a02`, atlas)

| | mathlib | helper | solution | shim | definition |
|---|---:|---:|---:|---:|---:|
| term-mode | 49.42% | 16.68% | 22.75% | 0% | 30.33% |
| exactly one tactic span | 18.84% | 10.47% | 3.68% | 100% | 14.00% |
| any `case`-family tactic | 14.07% | 34.74% | 54.85% | 0% | 22.73% |
| any `have`-family tactic | 12.39% | 45.38% | 67.39% | 0% | 27.40% |
| any automation (`aesop`,`omega`,`linarith`,…) | 2.70% | 6.97% | 11.93% | 0% | 4.23% |
| tactic depth ≥ 2 (structured) | 2.89% | 14.59% | 44.23% | 0% | 6.66% |
| `private` | 0.92% | 20.45% | 0% | 0% | 4.90% |

Keywords: `theorem` 594,704 · `lemma` 78,340 · `instance` 24,349 (mathlib 13,861, helpers 9,830).

Roots: **(a)** atlas tactic-family columns over `spans[]`, `d8edcd7502f2560e`; **(b)** the columns
are `scmd/data/atlas.py` `TACTIC_FAMILIES` (a reading, not a cause) — the cause of the spread is the
source mix of §1 (`scmd/tok/corpus.py:112, :124`); **(c)** nothing warrants a style mix; the
P2M/mathlib contrast is recorded because a pass@k on mathlib targets is read after training on a
`have`-chain language ~13× larger by proof tokens (helpers + solutions 91.55% against mathlib 6.82%).

---

## 4 · Positives, at the same rigour

**P1 · The zero-gold stratum collapsed from 31.50% to 0.78%.**
(a) `d8edcd7502f2560e`: 5,419 rows with no gold slot (atlas `n_premises = 0`) = `SUMMARY.detail.
build.n_no_deps` 5,419; `n_no_deps_record` 0; against corpus_v2's 60,746 (31.50%, 13,926 with no
record). (b) `scmd/data/ilean_deps.py:102-132` (depth 1 = everything the statement and proof name,
statement first, minus `A`) and `scmd/data/build.py:494-498` (`--require-deps-record`). (c)
Articles 3 and 6 of the constitution. **Qualified by §3.3**: a non-empty BASE is not a selection —
12.19% of rows still select no library lemma.

**P2 · The joins are exact, on every row, by two independent routes.**
(a) Every one of 697,393 rows joins its own `(module, full_name)` record of `deps_ilean_v5c.jsonl`,
and `len(deps) == n_premises` on **all 697,393** (`a06`); independently the atlas joins by `prov`
ordinal with `n_exact = 697,393`, 0 unjoined. (b) `scmd/data/build.py:488-492` (`deps_by_key`,
`--deps-by-module`) and `scmd/tok/corpus.py:117-126` (`_decl_ord` on every declaration). (c)
Article 9 (rows keyed by position, never by name) — the 2026-09-27 duplicate-name collision is
provably absent from this shard.

**P3 · The dep-order shortcut exists in the shard and is closed at assembly.**
(a) In dep order the shim's pointer is the last slot in 29,017 / 29,018 rows and every proof-only
slot follows every target-named one (`a19`, `ilean_deps.py:125-131`). (b) `scmd/data/assemble.py:234`
shuffles the slot order per example per epoch; `:257-264` re-point proof and target;
`scmd/data/dataset.py:192` is the only caller in `scmd/`. (c) §7.1 "the slot order is a uniform
permutation — mandatory" (`assemble.py:8`); guarded by `tests/unit/test_data_assemble.py:130,144,381`.

**P4 · The flagship solutions are the most varied stratum in the corpus.**
(a) `d8edcd7502f2560e`: within-role proof redundancy 0.54% (97.1% distinct name-canonical proofs);
9.82% share a pointer-abstracted template; proof p50 249 tokens; 44.23% structured; p50 9 library
lemmas selected; 98.74% select at least one slot the target does not name. (b) one `….solution` per
P2M file (`scmd/data/atlas.py:237-247`). (c) This is C1's regime stated literally. The pity is §1's
last table: a narrow view keeps 21.7% of them.

**P5 · mathlib's stratum is comparable to corpus_v2 and internally varied.**
(a) Proof p50 11 (v2 11); 30 theories / 1,179 topics / 2,251 namespaces (effective 15.7 / 291.8 /
198.7); within-mathlib statement redundancy 0.83%. (b) mathlib is extracted whole
(`config/hosts/node1-v5.toml:89-95`). (c) No gate asks for a spread; the positive is relative to v2.

**P6 · The screens that exist do what they say, and v5c ships no `sorry`.**
(a) `is_degenerate` = 0 on all 504,140 FLT rows with the screen ON (`node1-v5.toml:111,126,155`);
`native_decide` 0 corpus-wide. The atlas's 2 `has_sorry` rows are instrument false positives —
`stop` is a binder name in `BirdDet.sumFrom_induct` (`scmd/data/atlas.py:116` regex includes
`stop`) — while the gated `emitted_sorry_count` is 0. (b) `scmd/lean/corpus.py:476-513`,
`apply_degenerate_screen` at `:1033`. (c) `[S41].local_helpers_rule`'s degenerate half.

---

## 5 · Instruments — what could read corpus_v5c

- **`tools/measure/corpus_shape.py` cannot read v5c**: `ShardReader(...)` with the default
  `check_geometry=True` raises `ShardError: shard was built with lp=256 and this checkout has 80`
  (`scmd/data/shard.py:100`), and its `LY_LADDER` is fixed at 96…384. Replaced by atlas columns
  (`target_len`, `proof_len`, `n_premises`, … are written from the offsets by
  `tools/corpus/shard_metrics.py`, which opens with `check_geometry=False` by design).
- **`tools/measure/premise_frequency.py` cannot read v5c**: the same geometry refusal, and it joins
  `load_deps` by NAME, which `--deps-by-module` exists to avoid. Replaced by `a06` (positional
  `(module, full_name)` join, verified `len(deps) == n_premises` on every row).
- **The atlas** (`atlas.npz`, `atlas.sqlite`) served every other question in seconds; its module-path
  `role`/`subject` rules (`scmd/data/atlas.py:171-176, 237-247`) are the classification every
  per-role figure here rests on (tested at `tests/unit/test_data_atlas.py:298-341` on literals).

---

## 6 · Fragility register candidates

Ranked by silence × blast radius. "Guarded by" says whether the test can fail.

### FR-V1 · The degenerate screen is an exact-string closer list, and the shim closer is not on it
**Code:** `scmd/lean/corpus.py:372-374`, `:380`, `:386-388` (the three closer sets) and `:506-512`
(`tac in DEGENERATE_TACTIC_PROOFS or tac in extra`; `body in DEGENERATE_TERM_PROOFS`), applied at
extraction (`:1033`).
**Holds:** FLT `is_degenerate` 0 of 504,140; the 29,018 shim rows (4.16%) and 2,565 FLT `⟦Iff.rfl⟧`
rows survive; corpus_id `d8edcd7502f2560e`.
**Silent failure:** widening the list (e.g. adding `p2m_exact_reverting …` or `Iff.rfl`), or
changing the comment strip / whitespace collapse at `:503`, moves up to ~31.6k FLT rows and the role
mix at the next extraction; narrowing it re-admits the `decide`/`rfl` tail. Nothing errors, every
gated `[S43c]` row stays green, and the per-role share is read by no row. The check the host config
prescribed — "`[S42]` SHOULD CHECK … if `flt_theorems` emits a row count anywhere near 29,511" — has
no producer; it fired at 29,018 unobserved.
**Guarded by:** `tests/unit/test_corpus_screens.py:289-359` — can fail, but only on literal proof
strings; no test or gate reads a per-source or per-role degenerate count on a real corpus.

### FR-V2 · Dep order is statement-first; only the assembly shuffle keeps it from being a label
**Code:** `scmd/data/ilean_deps.py:125-131` (`take(target_refs)` before `take(refs)`) and
`scmd/data/assemble.py:234` (`.shuffle(perm)`), `:257-264` (re-pointing).
**Holds:** in the shard, 29,017 / 29,018 shim proofs point at the LAST dep; all 4,176,206
proof-only slots sit after the target-named ones. After assembly, gold is uniform over K.
**Silent failure:** any consumer that presents slots in dep order — a probe or eval path that reads
the shard directly, a `k = |deps|` view, the denoise DB or a GNN channel — turns "point at the slots
after the ones the target names" into a positional rule: shims are solved 100% by "last slot" and
pass@k inflates with no error.
**Guarded by:** `tests/unit/test_data_assemble.py:130` (`…gold_slots_are_uniform_over_K…`), `:144`
(`…first_slots_are_not_where_the_gold_lives`), `:381` (target re-pointing) — they can fail, but
only for `assemble()`; they cannot see a consumer that never calls it.

### FR-V3 · A per-file byte cap written for data dumps decides which flagship problems exist
**Code:** `scmd/lean/corpus.py:406-422` (`gates_file_bytes_max`) → `config/gates.toml:3230`
(`source_file_bytes_max = 262144`), applied per file at enumeration.
**Holds:** 207 `P2M/Sol` files (105,282,079 B, 11.93% of P2M/Sol bytes) contribute 0 solution and 0
helper rows; 146 of their shims remain as rows.
**Silent failure:** moving the cap, or a pipeline revision that writes longer solution files,
changes which (the hardest) problems exist in the corpus. The excluded count is logged at extraction
and read by no v5c report row; no error.
**Guarded by:** the tests of the threshold READ (the injectable `gates_path`) guard where the
number comes from, not what it removes from FLT. Nothing reports excluded problems per source.

### FR-V4 · Nothing de-duplicates within a corpus
**Code:** `scmd/data/build.py:441-445` — `keep_files`, the only duplicate screen on the build path,
cross-SOURCE and by NAME.
**Holds:** 20.08% statement-redundant rows (18.54% within trainable); 14.52% of helpers are exact
(statement, proof) copies.
**Silent failure:** a pipeline re-run or a new source that copies blocks inflates `n_examples` and
the effective epoch count of the copied mass with no counter; `v5c.rows_vs_v5b` and every gated row
stay green.
**Guarded by:** nothing within training. `[S21].near_dup_frac` reads held-out vs train only and is
report-only in `[S43c]`.

### FR-V5 · `A` is one constant, so core vocabulary is BASE — and the `rfl` stratum is "point at the rfl slot"
**Code:** `config/sources/v5c-ambient.json` (A = `[inferInstance]`), read at
`scmd/data/ilean_deps.py:59` and applied at `:121-122`; rule stated at `:5-10`.
**Holds:** core is 8.2% of gold slots; `rfl` is a slot in 92,006 rows (13.19%) and the whole proof
of 18,585; 34,324 rows' only proof-only selections are core.
**Silent failure:** declaring one more common core constant ambient (Article 2 permits declaration)
removes its slot from every row that names it — for `rfl`, 92,006 slots gone and the 18,585 `⟦rfl⟧`
rows become proofs with no pointer at all; for `Fin`, 101,333 slots. `corpus_id` moves (the ambient
sha is folded), but no gate bounds zero-gold, proof-only or no-selection rates, so the change in
what the corpus teaches is visible only as a new id.
**Guarded by:** `test_article2_declared_ambient_is_one_token` checks token-ness, not effect.

---

## 7 · Proposed actions

| # | action | cost | unblocks | needs a gate? | owner |
|---|---|---|---|---|---|
| **V-A1** | Enforce or reverse the written rule on shims: exclude `role = theorem_shim` from every training view (keep `Theorems.*` as premises), or record a dated decision that 29,018 one-slot lookups are intended | view filter: ~1 h (atlas `role` + a selection like `v5_filter.py`), no rebuild; or a block rule at v5d | the claim that selection is not taught as a one-element lookup (`node1-v5.toml:128-146`) | **yes** if it changes a pre-registered view or count; window **open** for v5d | **maintainer** |
| **V-A2** | Pre-register a within-train redundancy row (name-canonical statement and (statement, proof) keys, as in `a06`) and a dedupe rule for views — e.g. one row per (statement, proof): −62,525 helper rows; decide whether a shim/solution pair counts as one | keys: 25 s; filter ~1 h | reading 100 epochs over a corpus 1/5 repeated as 100 epochs; `[S41]`'s diversity premise | **yes**; window open for v5d | **maintainer** |
| **V-A3** | Correct `[S41]`'s diversity measurement in its own comment: add the full-N rates beside the 800-file sample (proof-dup 9.66% → 29.95%, statement 6.90% → 34.44%, exact pairs 3.65% → 20.27%) | ~30 min, prose | an admission rule argued from a number that scales ~3× | no threshold moves (prose in `gates.toml` needs a commit saying why) | `stage-audit` |
| **V-A4** | Re-decide the mathlib degenerate asymmetry for v5-family builds (its reason — hold `9831f3a0501bc66a` — does not bind v5c) and add `Iff.rfl` to the screen for acquired sources; the per-closer counts required by `scmd/lean/corpus.py:384-385` are here: mathlib `:= rfl` 18,585, `Iff.rfl` 1,399; FLT `Iff.rfl` 2,565 | code ~1 h (`paths.py:509` gains a per-host opt-in) + the v5d rebuild already planned | 22,549 rows whose only lesson is "point at the rfl slot" | **yes** (moves counts); maintainer | **maintainer** |
| **V-A5** | Decide whether `source_file_bytes_max` applies to `P2M/Sol`; if not, extract the 207 files | decision; extraction of 105 MB of the longest proofs: hours on `lean8` (GCP, CPU-only is fine) at ≤ 8 workers + rebuild | the hardest 0.7% of flagship problems exist in the corpus | **yes** (`[S19]` scope) | **maintainer** |
| **V-A6** | Carry per-role/per-source variety rows in every v5-family freeze and training view, report-only: rows, proof tokens, pointer tokens, trainable share, the four §2 strata, statement redundancy — including under the view's own geometry | ~2 h (all columns exist in the atlas) | knowing what a run trains on; the §1 geometry table | **yes** (new report-only rows) | **maintainer** |
| **V-A7** | Make `corpus_shape.py` and `premise_frequency.py` v5-aware: `check_geometry=False` like `shard_metrics.py`, a ladder from the manifest geometry, a positional `(module, name)` deps join | ~2 h | re-deriving this lane with committed instruments | no | working thread |
| **V-A8** | Drop `stop` from the atlas's `_SORRY_RE` or require term position (2 false positives) | 15 min | an atlas column that can be read as a sorry count | no | working thread |

**Deliberately not proposed:** a within-train Jaccard near-duplicate screen before V-A2's exact
keys are decided — exact keys already find 20%, and a heuristic threshold with no external warrant
(the 2026-08-19 review's §12 point 2) should not be the first rule.

---

## 8 · The three claims this lane stakes itself on

1. **The 29,018 `Theorems` shim rows are one 12-token template that points at a restatement of the
   target, contrary to a written rule.** 29,017 have `proof_len = 12`, one tactic, one pointer; 12,739
   are three-way trainable; their solution twin's statement is identical in 97.59% of pairs.
   ```
   sqlite3 -readonly /data/scmd/shards/corpus_v5c/atlas.sqlite "SELECT COUNT(*), SUM(proof_len=12), SUM(n_tactics=1), SUM(n_prem_uses=1 AND n_prem_uses_distinct=1), SUM(split_file=0 AND split_temporal=0 AND split_novel_premises=0) FROM rows WHERE role=3;"
   # -> 29018|29017|29017|29017|12739
   cd ~/LeanDLLM/.claude/worktrees/v5c && PYTHONNOUSERSITE=1 ~/miniconda3/envs/scmd/bin/python /data/scmd/scratch/v5c-review/tmp/variety/a19_shimslot.py   # last-slot 29017, cap 47.12%
   ```
2. **One row in five repeats another row's statement (20.08%; 18.54% of the trainable set), and
   `[S41]`'s 800-file helper-diversity figure understates it ~3× at full N.**
   ```
   cd ~/LeanDLLM/.claude/worktrees/v5c && for s in a03_arrays a06_names a07_dups a14_straddle a16_sample; do PYTHONNOUSERSITE=1 OMP_NUM_THREADS=4 ~/miniconda3/envs/scmd/bin/python /data/scmd/scratch/v5c-review/tmp/variety/$s.py; done
   # a07: "redundant rows (N - distinct) = 140025 (20.08%)"; a14: "redundant 115841 (18.54%)";
   # a16: 800 files 9.66% / 6.90% / 3.65%  ->  21560 files 29.95% / 34.44% / 20.27%   (~1.5 min total)
   ```
3. **What the model learns to write is P2M: helpers + solutions are 65.8% of rows but 91.6% of proof
   tokens and 89.9% of proof-pointer tokens; mathlib is 6.8% / 8.4%.**
   ```
   sqlite3 -readonly /data/scmd/shards/corpus_v5c/atlas.sqlite "SELECT role, COUNT(*), ROUND(100.0*SUM(proof_len)/(SELECT SUM(proof_len) FROM rows),2), ROUND(100.0*SUM(n_prem_uses)/(SELECT SUM(n_prem_uses) FROM rows),2) FROM rows GROUP BY role;"
   # role 1 (solution) 25.06 / 21.19 · role 2 (helper) 66.49 / 68.66 · role 5 (mathlib) 6.82 / 8.39
   ```

---

## 9 · What was not measured, and why

- **Near-identical (Jaccard ≥ 0.9) families within training.** Only exact name-canonical keys were
  computed; they are a lower bound. A within-train run of the build's prefix-filter search is
  minutes, not done because V-A2 should decide the exact rule first and the threshold has no
  external warrant.
- **Whether twin statements mean the same thing.** Section variables are invisible in both target
  texts, so two twins can differ in context (e.g. `v : Place K F` under different `variable`s). That
  needs Lean (elaborate both headers); cost ~1 h at 8 workers for a stratified 500-pair draw. For
  training the relevant fact — identical input text — is what was measured.
- **Whether the 5,563 term aliases restate or specialise their slot.** A defeq check per row; Lean.
- **Per-token loss under a real v5c training config.** None exists (every shipped tier refuses the
  shard until one opts into target pointers), so the mix is priced by rows and tokens at four
  candidate geometries rather than by a run, and nothing here says what a model trained on it
  learns empirically — that needs a checkpoint.
- **Proof style from `records.jsonl` span kinds beyond the atlas's tactic families.** The atlas
  already aggregates spans per row; an 8.7 GB re-scan was not worth the incremental axis.
- **The 200-row hand review.** Owned by the reviewer batches under `results/`; not read here, so no
  finding here is corroborated or contradicted by it.
- **Distractor-side variety** (what the drawn slots look like) — the distractors lane's; distractors
  are not in the shard.
- **Round-trip / truncation correctness of the templates decoded here** — the tokenization lane's;
  decoding here followed CONTEXT's one-call rule and was used only to name templates.
