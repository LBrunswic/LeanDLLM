# Review: the module contracts, their organisation and their classification

**2026-09-30, node1. Report-only.** This reviews:
- commit `5280730`:
  - `spec/SCMDContracts.lean`;
  - `doc/module-contracts.md`;
  - the generated register;
  - `tools/spec_contracts.py` and its two tests.
- the certification dashboard, `tools/contracts_dashboard.py` and its test. It was read as an uncommitted draft at about 22:40 UTC and imported read-only. It was then re-checked against what the other session committed:
  - `9477ac5`, the dashboard;
  - `9939ec7`, a five-line render fix;
  - `06e8588`, the first certification record, taken from `9939ec7`'s clean tree: 47 certified, 24 violated, 14 not in tree, 9 unchecked, 0 failing, and 75 theorems proved.

  The spec did not change after `5280730`, so every clause id here is current.

Nothing in the reviewed work is edited. No clause, tag, finding, register row, gate, report or ledger moves.

**What this pass adds.** Four new files; none edits the reviewed work:
- `spec/contracts-taxonomy.toml`: one judged row per clause. It records scope, constraint type, class, mode, conformance and why, plus `disputes` where the judgement disagrees with the spec's own tags.
- `tools/contracts_taxonomy.py`. It checks the sidecar against the spec, and derives two facets from the spec: `depth` (how much the Lean adds) and `evidence` (what the tree runs). It renders the page, and it measures the package import graph (`--imports`).
- `doc/module-contracts-taxonomy.md`: generated; do not edit.
- `tests/unit/test_contracts_taxonomy.py`: 21 unit tests, 15 of them planted-defect controls.

**Read this if** you are about to act on `doc/module-contracts.md`, route one of its findings, or extend the Lean spec or its dashboard.

---

## 0 · Verdict

- **The mechanics hold.** Every checkable claim in `5280730`'s trailer re-executes:
  - the resolver reports 0 problems;
  - 33 of 33 unit tests pass;
  - all 75 theorems compile under plain Lean v4.31.0, and each rests only on the standard axioms (§1).

- **The findings register is mostly right, and it undercounts.** Of CF-01…CF-33, re-verification confirms 26. Five are partly right, one cites the wrong line, and one is refuted:
  - **CF-07 is refuted.** The uint16 guard it calls wrong is the right one, and the spec tags a correct guard `violated`.
  - Five confirmed findings are understated (CF-09, CF-13, CF-25, CF-29, CF-32).
  - Verification also surfaced **ten issues the register does not have** (§5.2). The largest: the guided sampler returns `<mask>`, and the axiom check passes a `native_decide` proof whenever Lean's reply is reworded.

- **The organisation cannot answer the maintainer's questions.** `AREA` mixes three kinds of thing:
  - modules: TOK, SHD, ARC, TRN, SMP, EVL, VER;
  - concepts: ALP, KER, SYS;
  - a governing document: CON.

  One status per clause also mixes "how is it checked?" with "does it hold?". Separate facets fix both (§2).

- **By class: 14 structural, 42 intent-carrying, 38 boilerplate.** The Lean pays off where it should, on intent: a `@headline` theorem touches 22 of the 42 intent clauses. It adds little to boilerplate (27 of 38 are restatements no theorem touches) and little to structure (9 of 14 are P0/P1).

- **"Enforced" and "certified" overstate, and they would mislead a reader of the dashboard (MCR-01…03).**
  - **The task's one promise is shown as enforced.** `MC.SRC.01`, every row is sufficient, is filed `enforced`, and the committed certification (`06e8588`) records it **certified**, on the count check that the spec's own `cex_bookkeeping` proves buys nothing. Meanwhile the project's ledger (`GAP-RUNS-008`) measures the promise **false on 1.67–6.60% of rows**.
  - **Cited tests rarely test their clause.** Of 25 clauses whose cited tests were graded, only **2** are exercised as stated: 17 partly, 5 weakly (the test passes whatever production does), and 1 not at all.

- **Structure is the weakest part.** It is also what the maintainer asked about most directly (§3):
  - five structural clauses prohibit imports over an abstract relation that nothing derives from code;
  - the measured graph has **39 package edges**. The spec rules on eight pairs, four of those appear in the graph, and three of the four are breaches;
  - the graph has **3 cycles**;
  - ownership, produces/consumes, the identity chain and the injection points exist only in prose.

- **Recommendation, in one line.** Keep the Lean for intent and structure, and demote boilerplate to tags. Split the status into derived evidence and typed conformance. Grade each citation's coverage. Add a structural layer that the measured import graph is checked against (§6).

---

## 1 · What was re-executed

| check | how | result |
|---|---|---|
| tags resolve; register current | `python tools/spec_contracts.py --check` | **0 problems** |
| the drift guard's suite | `SCMD_TIERS=unit pytest tests/unit/test_spec_contracts.py` | **33 passed**, as the trailer says |
| the proofs | plain `lean` v4.31.0 over a `/tmp` copy of the spec, with `#print axioms` appended for all 75 theorems. The spec imports nothing, so no REPL linters are involved | exit 0. **14** theorems use no axiom, **11** use `propext`, **41** use `propext, Quot.sound`, **9** use all three. No `sorryAx`, and no non-standard axiom |
| the dashboard's best case | its `clause_evidence` and `clause_level`, imported read-only, with every cited test assumed to pass | **47 certified, 9 unchecked, 24 violated, 14 not-in-tree**. The committed record `06e8588` agrees exactly, with 0 failing |
| CF-01…CF-33 | three independent read-only passes, each opening every cited `file:line`. CF-10, CF-14, CF-25 and CF-27 were run as CPU or stub probes | §5 |
| do the cited tests test the clause? | 25 clauses, each graded against its own statement | §4, MCR-03 |
| the package import graph | `python tools/contracts_taxonomy.py --imports` (AST: module-level vs inside a function) | 39 edges (Appendix A) |

The lean-tier test (`tests/integration/test_int_lean_spec_contracts.py`) was not re-run. It elaborates through M1's REPL, whose Mathlib import is I/O-bound on `/data`; for the proofs, the plain-`lean` run covers what it checks.

---

## 2 · How to organise the contracts

### 2.1 The facets

The spec answers "which area" and "which single status". The maintainer's questions need five judged facets, and two more are **derived** so they cannot drift. Each vocabulary is closed, checked by the test, and defined on the generated page.

| facet | answers | values | source |
|---|---|---|---|
| **scope** | what is the clause about? | repo · package · seam · unit · artifact · corpus · run · experiment · config · system · process | judged |
| **type** | what kind of constraint? | shape · identity · version · dependency · order · functional · refusal · determinism · symmetry · soundness · coverage · statistical · termination | judged, primary first |
| **class** | boilerplate, intent-carrying or structural? | structural · intent · boilerplate, plus `also` | judged by the rule in §2.2 |
| **mode** | a rule, or a model of the code? | normative · as-is | judged |
| **conformance** | does the code satisfy it, and if not, *how* not? | holds · holds-sampled · holds-unchecked · wrong-guard · unguarded-risk · defect · dependency-breach · doc-drift · decision-pending · coverage-gap · external · planned | judged, primary first. It is checked against the spec's tags; a disagreement must be stated under `disputes` |
| **depth** | how much does the Lean add? | P0 a name or type · P1 a restated Prop no theorem touches · P2 a theorem proves something about it · P3 a `@headline` theorem touches it | derived |
| **evidence** | what does the tree run? | test · gate · measured · order, combined; otherwise code only · prose · external · planned | derived from the tags |

**Why status must split in two.** The spec's status is the strongest tag, and that loses information both ways:

- **`enforced` (54 clauses) includes 8 whose only evidence is that a cited function exists:** `MC.TOK.05`, `SHD.07`, `ARC.01`, `SMP.03`, `SMP.07`, `SMP.09`, `TRN.09` and `SYS.02`. The dashboard levels them *unchecked*; the register and the doc's counts still say *enforced*.
- **`violated` (24 clauses) covers at least seven situations that need different owners:**
  - a runtime defect: CF-04, CF-18, CF-19, CF-22, CF-23, CF-26, CF-27;
  - a broken import rule: CF-09, CF-20, CF-29;
  - an unguarded but reachable risk: CF-08, CF-14;
  - two defaults that disagree: CF-15;
  - a missing attestation: CF-12;
  - a pending ruling: CF-30, CF-31;
  - in one case, **no violation at all**: CF-07, refuted.
- **Seven clauses are both tested-green and `violated`:** `MC.CON.10`, `TOK.04`, `SHD.01`, `SMP.06`, `TRN.04`, `TRN.08` and `EVL.07`. One status cannot say which limb is which.

### 2.2 The class rule, and the close calls

The first rule that applies wins:

1. **structural**: the clause's content is a relationship between modules or repositories, and it stays one when every value in it is replaced by an opaque token. That covers ownership, dependency direction, dataflow (who produces what for whom), division of labour, hand-off order, and how the seams compose.
2. **intent**: a well-engineered pipeline without SCMD's claims (C1–C3), risks (R1–R11) or task definition would state it differently, or not at all. The task definition covers sufficiency, BASE, `A`, pointers, randomised names and matched arms.
3. **boilerplate**: everything else.

Rule 1 is narrow on purpose, to honour "not merely types and runtime constraints":
- a dtype or geometry agreement *at* a seam is not structural (`MC.SHD.09`, `SHD.01`: boilerplate);
- a runtime identity check at a seam is not structural either. `MC.SHD.02` is filed intent, because its `V`-as-pointer-offset limb exists only because of the pointer convention.

What *is* structural:
- the dependency rules and ownership of the Lean runtime;
- the builder-to-trainer hand-off;
- the orders in which modules hand work to one another (the run lifecycle, the eval pipeline);
- the composition of the seams (`Compatible`);
- the division of labour behind an emitted pointer;
- Articles 8 and 12;
- the one dataflow edge the design assumes and the code lacks (pass@k to the store).

The close calls; each row's `why` in the sidecar has the reasoning:

| clause | filed | could be | why it is filed so |
|---|---|---|---|
| `MC.SHD.02`, the vocabulary contract | intent (also boilerplate) | structural | a runtime equality check; its intent limb is `V` as the pointer offset |
| `MC.SYS.01`, `Compatible` | structural (also intent) | boilerplate | it composes the four seams into one pipeline, and that composition is the relationship |
| `MC.COM.03`, `corpus_id` folds inputs | intent (also boilerplate) | boilerplate | hashing is boilerplate; *which* inputs define a task (the tokenizer, `A`) is a decision, and row 7 contests it |
| `MC.COM.04`, `ARC.02`, `ARC.06`, `SYS.03` (matched arms) | intent | boilerplate | matched comparison is good practice in general; here it is the design of the AR-vs-diffusion claim |
| `MC.TOK.02`, round trip | boilerplate | intent | losslessness is a precondition for emitting Lean, not a thesis choice |
| `MC.SHD.10`, trainable = intersection | intent | boilerplate | it follows from scoring one checkpoint on three held-out populations |
| `MC.EVL.06`, pass@k reaches the store | structural (also boilerplate) | boilerplate | its content is a dataflow edge, and the edge is absent |
| `MC.CON.06/07/08/10/11` (Articles 5, 6, 7, 9, 10) | boilerplate | intent | codified engineering practice. The *task* articles (1–4, 8, 11–13) are filed intent or structural |

### 2.3 What the counts say

| class | P0 | P1 | P2 | P3 | total | evidence is code only, prose or none |
|---|---:|---:|---:|---:|---:|---:|
| structural | 2 | 7 | 1 | 4 | 14 | 5 |
| intent | 2 | 13 | 5 | 22 | 42 | 6 |
| boilerplate | 1 | 27 | 5 | 5 | 38 | 11 |
| **total** | 5 | 47 | 11 | 31 | **94** | 22 |

- **52 of 94 clauses (55%) are P0 or P1.** For them the Lean declaration names the rule and types its parameters, nothing more, and it is only as good as its tags. That is not a defect in itself: a typed name is a place to hang a proof later. But it is the honest size of "declared in Lean": the file **formalises 42** clauses and **names 52**.
- **The intent P1 clauses are where more Lean would pay.** There are 13:
  - `MC.COM.03`, `COM.04`;
  - `CON.02`, `CON.04`, `CON.05`, `CON.14`;
  - `SHD.06`, `SHD.07`;
  - `ARC.06`, `ARC.10`;
  - `SMP.04`, `TRN.06`, `SYS.03`.

  `MC.ARC.10` is the extreme case: the objective C2 rests on is modelled as `0 < t ∧ t ≤ tMax` over `Nat`, which says nothing about the `1/t` weight, or about TARGET and BASE never being corrupted.
- **Boilerplate is 27 of 38 at P1.** Lean effort there buys little the tests do not already buy (§6, item 6).

---

## 3 · Structural: module relationships, as declared and as measured

### 3.1 What exists

| structural fact | clause | in the Lean model | checked in code |
|---|---|---|---|
| M1 owns the Lean runtime | `MC.COM.05` | an abstract `spawns` predicate | nothing. It holds by scan: no subprocess outside `scmd/lean` starts lake, lean or the REPL, and `pm/supervisor.py` runs generic job argvs |
| import prohibitions for M4, M3, M5, M7 | `MC.TOK.07`, `ARC.09`, `TRN.08`, `EVL.07` | `¬ imports a b` over an abstract relation | one test per rule, covering only the M1 edge. `EVL.07`'s guard never looks at `scmd.rl` |
| builder to trainer: one interface, two sources | `Source.Iface`, `MC.SRC.01/05` | yes: `release_sufficient` ties the release gate to sufficiency | upstream only |
| the run lifecycle across M2, M5 and M0 | `MC.TRN.01` | yes: `Next`, `vocab_checked_before_lease` | `@order` in `build_runner` |
| the eval hand-off, M3 → M4 → M1 → M3 | `MC.EVL.05` | a `List Stage` constant, no property | `@order` in three functions |
| the seams composed | `MC.SYS.01` | yes: `Compatible`, two theorems | code-only citations; the geometry limb is unchecked, and a mismatch is silent (CF-08) |
| the pointer division of labour | `MC.SYS.02` | yes: `pipeline_pointer_sound` | code-only citations |
| one `A` for corpus and evaluator | `MC.CON.09` | `∀ c, corpusA c ↔ evalA c` | not built (CF-30) |
| database plus views | `MC.CON.13`, `MC.SRC.11` | closure lemmas; `ViewSpec` is a type | upstream / planned |

### 3.2 The measured import graph

`python tools/contracts_taxonomy.py --imports` walks every `scmd/**/*.py` AST and records each import of one `scmd` package by another. It marks each import as module-level or inside a function. Appendix A has the full table.

- **There are 39 edges.** The spec declares a rule for eight package pairs, and four of those appear in the graph:
  - three are breaches:
    - `tok → lean`: 11 imports, not the 3 CF-09 counts. `tok/cli.py` accounts for 8 of them, among them `run_gold_oracle`;
    - `train → eval`: CF-20;
    - `eval → rl`: 3 sites, not the 2 of CF-29 and WR-112, because `eval/cli.py:361` imports `scmd.rl.s24`.
  - `eval → lean` keeps its lazy-only rule: 23 imports, all inside functions.
- **There are three cycles**, each closed on one side by an import inside a function:
  - `data ↔ tok`: `tok/cli.py:510` imports `scmd.data.premise`. No document mentions this cycle.
  - `train ↔ eval`: `train/run.py:1963` imports `scmd.eval.inloop` lazily, and `eval/inloop.py:67` imports `scmd.train.evalspec` at module level.
  - `eval ↔ rl`: `rl/s24.py` imports `scmd.eval` at module level.
- **Undeclared edges contradict the prose map** in `doc/module-contracts.md` §1:
  - **`data → lean`: 38 imports in 7 files.** Most fetch pure-string utilities: `lean_atoms`, `strip_attributes`, `ARTIFACT_DIRS`. But `data/goldhyp.py:687` builds a `ReplPool`, just as `data/nearmiss.py:1038` does. So the repo map's *"`nearmiss.py` is the one M2 module that talks to Lean"* is stale, and so is `MC.COM.05`'s parenthesis. That only M1 *spawns* Lean still holds.
  - **`data → model`:** `data/cli.py:1933-1934` imports `scmd.model.noise` and `scmd.model.objective`, which puts M2 downstream of M3 for one measurement.
  - **M2 imports torch**, lazily, although the map says M2 "must not import torch". The map's "must not" column is not a clause, so nothing checks it.
  - **`report → lean`:** 4 lazy imports. M6 is in no clause.

**What the graph says about the design.** There are two points here, beyond the violations.
- **M1 plays two roles that the import rules conflate:**
  - it owns the Lean *runtime* (pools, REPL sessions);
  - it is a library of Lean *syntax knowledge* (the lexer, the tactic sets, the ambient name lists, artifact paths). M2, M4 and M6 legitimately need that library without ever touching Lean.

  "M4 does not import M1" means "M4 does not depend on the Lean runtime". Read that way, `align.py` complies in spirit, and `tok/cli.py:607`'s `run_gold_oracle` is the real breach.
- **The CLIs are composition roots.** `tok/cli.py`, `data/cli.py`, `eval/cli.py` and `report/cli.py` carry most cross-package edges, and no rule says whether the prohibitions bind them.

### 3.3 What is missing

The §1 map, the §2 identity table and the TODAY/PLANNED diagram state these in prose, but no clause states them:

- **Ownership, a single writer per artifact.** M2 owns the shard schema, M4 the tokenizer artifacts, M5 the store and checkpoints, and M7 the pass@k payloads.
- **Produces and consumes.** M1 writes `records.jsonl` and `deps.jsonl`, and they are read by M2 *and by M5*. CF-05's "the shard is not self-contained" is a structural fact, and `MC.SRC.10` models only its key-uniqueness half. The name-keying is not hypothetical: `deps_v3` has 4 duplicated names whose deps differ, and corpus_v2's `decls.txt` has 6 rows under them.
- **The identity chain.** For each id: who computes it, who records it, who compares it. Only `corpus_id` and `tokenizer_id` have clauses, and only the tokenizer comparison has a guard.
- **The injection points that keep the dependency rules true.**
  - Repair takes an injected `verify_fn` (`scmd/model/repair.py:21-26`), so M3 never learns that Lean exists.
  - The harness takes a sampler.

  Neither is a clause.
- **Packages the `Module` enum omits.**
  - `scmd.db` is cited by `MC.SMP.08` yet has no constructor.
  - `scmd.bench` and `scmd.cloud` have none.
  - The sampler has none, although the maintainer names it a module.

  M6 (report) and M8 (pm) are constructors with no clause. M8's own rule, *imported by none*, holds (no edge enters `pm`), and the spec states it nowhere.

### 3.4 A structural layer (a sketch; not built here)

This is the smallest addition that turns the structural claims from prose into checked facts. It is core Lean, and every relation is a finite list, so `decide` proves the whole-graph facts:

```lean
namespace SCMD.Structure
inductive Module | common | lean | leanSyntax | data | tok | model | sampler | train | eval
                 | report | pm | rl | db | bench | cloud | builder
inductive Artifact | records | deps | hypBank | tokenizer | shard | batch | checkpoint
                   | metricStore | verdict | passkPayload | release | view
/-- The library layer's allowed imports. CLIs are composition roots, listed separately. -/
def mayImport : List (Module × Module) := [...]
def writer : Artifact → Module := ...                      -- a single writer
def readers : Artifact → List Module := ...
theorem library_imports_acyclic : Acyclic mayImport := by decide
theorem every_read_artifact_has_a_writer : ... := by decide
theorem only_lean_reaches_the_runtime : ∀ m, Reaches mayImport m .lean → m = .lean := by decide
```

The Python half then compares `import_graph()` (in `tools/contracts_taxonomy.py`) with `mayImport`, library and CLI layers apart. A new edge becomes a red test, which is what `MC.COM.05` and the four import clauses claim today without checking.

---

## 4 · Findings on the work (MCR-01 … MCR-12)

Severity follows `WORK_REVIEW.md`'s scale. None is a BLOCKER: the reviewed work is report-only and moves no gate.

**MCR-01 (MAJOR): one status per clause conflates enforcement with conformance.** The evidence is in §2.1.
- *Consequence:* the register's "54 enforced" includes 8 clauses with no executable evidence. Its "24 violated" merges runtime defects with pending rulings, doc drift and one refuted finding. And 7 clauses are both tested-green and violated.
- *Close by:* the register and dashboard carry evidence and conformance as two columns, and the doc's counts use both. The sidecar is one way to do this now; spec tags, once ratified, are the durable way.

**MCR-02 (MAJOR): the task's one promise is shown as enforced, while the ledger measures it false on a fraction of rows.**
- `MC.SRC.01` ("every row a source hands the trainer is sufficient") cites `build.py::sufficiency_violations`, gate `S8b.thresholds.sufficiency_frac` and measurement `shard.sufficiency_frac`.
- All three are the count check that `MC.SRC.08` describes and `cex_bookkeeping` proves buys nothing. `shard.sufficiency_frac` is computed as `1.0 if n_examples and not n_viol` (`scmd/data/cli.py:2542`).
- The register files it `enforced`, and the committed certification (`06e8588`) records it **certified**.
- Meanwhile `GAP-RUNS-008` (`reports/gaps/S17.json`, open) measures 12,997 of corpus_v2's 196,929 parsed blocks (**6.60%**, a lower bound) whose gold proof cites a premise its own BASE does not contain. Over the population S3 extracted, the figure is **1.67%**. `doc/corpus-quality-criteria.md` §C2′ finds 12 of 200 gold-controls failing for that reason.
- The spec cites neither `GAP-RUNS-008` nor `GAP-RUNS-009`. `MC.KER.01` and `MC.SRC.09` also level **certified**, from a 200-target oracle: a sample, not every row.
- *Close by:* `MC.SRC.01` cites `GAP-RUNS-008` and is filed violated, or sampled. The count check is not cited as its enforcement. No clause about *every row* is levelled certified from a sample or from bookkeeping. The sidecar records this under `disputes`.

**MCR-03 (MAJOR): a cited test passing does not show that its clause holds.** Of 25 clauses whose cited tests were graded against the clause's own statement:
- **2 MATCH**: `MC.SHD.08` and `ARC.02`. `ARC.02`'s first test is near-tautological, since `matched_ar` is `replace(self, causal=True)`.
- **17 PARTIAL**, among them:
  - `MC.COM.01`: the cited `require_schema` is on neither the reader's path nor the test's;
  - `MC.ARC.04`: the canvas is all `<mask>`, so committed pointer ids are never relabelled;
  - `MC.SRC.04`: distractors are checked against the deps list, never against the proof;
  - `MC.SYS.03`: passes with CF-13's fields missing.
- **5 WEAK**, each passing whatever production does:
  - `MC.CON.08`: the test asserts `n_dropped` equals its own definition. Its fixture — 0 blocks, 0 emitted, 91 dropped — breaks the clause's identity and passes;
  - `MC.TRN.04`: a test-local loss draws from the global RNG, so the test passes whatever CF-18's truth;
  - `MC.VER.03`: a fake session with no infotree makes stage 2 reuse stage 1's lexer;
  - `MC.COM.02`: a golden-file tripwire that never checks "change ⇒ bump";
  - `MC.TOK.06`: single-id decode cannot tell `▁quot` from `quot`.
- **1 MISMATCH**: `MC.COM.04`'s test records one run's identities and never compares two arms'. The comparison exists, uncited, at `report/s16.py:142`.

The committed certification (`06e8588`) records `MC.CON.08`, `COM.04` and `VER.03` as **certified**: two WEAK tests and the MISMATCH.

`@order` is weaker than it reads, too. It checks first occurrences lexically. In `run_step` it sees SAM's `clip_grads_` first, sees `opt.step` only in the no-scaler branch, and ignores `unscale_`. So *certified*, as committed, means "the cited evidence passed", and for most clauses that is less than "the clause holds".
- *Close by:* each `@enforced tests/…` citation carries a coverage grade (match / partial / weak), and the dashboard shows the weakest. Or the level is renamed "cited evidence passes". The WEAK five get tests that could fail.

**MCR-04 (MAJOR): the structural layer is thin, held in prose, and partly stale (§3).**
- Five structural clauses are negative predicates over an abstract relation that no code populates.
- The graph has 39 edges and 3 cycles, and the spec rules on eight package pairs.
- Two findings are understated: `tok → lean` is 11 imports, not 3 (CF-09), and `eval → rl` has 3 sites, not 2 (CF-29).
- `goldhyp.py` builds a REPL pool, contradicting "the one M2 module".
- The enum misses four packages.
- *Close by:* the §3.4 layer. At least three things are needed:
  - the `Module` enum covers every package under `scmd/`;
  - the import clauses are checked against `import_graph()`;
  - the library/CLI distinction and M1's two roles are written down.

**MCR-05 (MINOR): CF-07 is refuted, and the spec tags a correct guard `violated`.**
- `Example.check` runs on every written example (`scmd/data/shard.py:283`), and it enforces three things:
  - `len(premises) ≤ K_MAX` (`:229`);
  - `len(premises) == len(deps)` (`:231`);
  - every label is `j < V + K_MAX` with `j − V < len(deps)` (`:243-247`).
- A disk label is therefore below `V + K_MAX`, and `ShardGeometry.check`'s `V + K_MAX < 65536` (`:79`) is exactly the bound the format needs. `D_MAX` bounds nothing.
- What is wrong is prose:
  - `schemas.py:127-128` (*"D_MAX … bounds the label alphabet above `V`"*);
  - `MC.SHD.03`'s `j < D_MAX`;
  - `MC.SHD.12`, which models `V + D_MAX` and is tagged `@violated CF-07`.
- It is a lesson about "read, not run": a finding that reads one check and not the guard beside it can invert the verdict.
- *Close by:* withdraw CF-07. Correct the `D_MAX` comment and the two clauses, and give `labels_fit_uint16` a `@serves` tag for the bound that holds.

**MCR-06 (MINOR): the Lean says less than several docstrings.** In each case the docstring asserts more than the body states, so the register overstates what is formalised:

| clause | the docstring asserts | the Lean states |
|---|---|---|
| `MC.ARC.10` | the MDLM NELBO: the `1/t` weight, TARGET and BASE never corrupted, tactic masking | `0 < t ∧ t ≤ tMax` over `Nat` |
| `MC.ARC.03` | no parameter has a `K`-sized axis | a `Forward` structure of two functions, with no parameters in the model |
| `MC.SHD.06` | a uniform permutation, gold never first | injectivity only |
| `MC.SHD.11` | no leakage, and a near-duplicate bound | exact membership only |
| `MC.COM.02` | no change of meaning or dtype within a major | field names never removed |
| `MC.COM.03` | changing any input changes `corpus_id` | **injectivity**. The code refutes it and the tests require collisions: `sources=None` ≡ `[("mathlib", rev)]`, `repl_binary_sha256=None` ≡ `""`, and the sha is case-insensitive |
| `MC.SHD.05` / `raiseK_within_kMax` | "discharges CF-14 for batches built by M2" | only for a drawn `K`. The `FixedK` ablation accepts any `k ≥ 1`, and by reading, collate truncates a `k` above 64 silently |
| `MC.SMP.02` / `block_quota_completes` | "the loop is exactly `S` steps" | each step takes exactly its quota. In code a step can take fewer, and completion comes from the last-step override and the post-loop fill |

*Close by:* tighten the Lean where it can carry the claim. `ARC.10` can: model the weight, and prove that the corruption mask excludes TARGET and BASE. Otherwise, narrow the docstring to what its body says.

**MCR-07 (MINOR): three clauses model defects, and their `violated` means the opposite of everyone else's.**
- The three are `MC.SRC.08` (the count check as written), `MC.SMP.08` (`frames_of` as written) and `MC.VER.01` (`_axioms_ok` as written, fail-open included).
- Each faithfully models the code. What is wrong is the code.
- For `SMP.08` a normative reference exists (`reconstruct`). For `VER.01` none does: **no clause says the axiom check must fail closed**, so fixing CF-27 has no contract to satisfy.
- It would also break a unit test: `tests/unit/test_lean_verify.py:182-186` asserts `verified` through a fake session that answers `#print axioms` with no messages, which pins fail-open implicitly.
- *Close by:* a `mode` on each clause; a normative fail-closed clause beside `MC.VER.01`; and that test rewritten to state its intent.

**MCR-08 (MINOR): one rule is filed several times.**
- `MC.SRC.10` and `MC.CON.10` have identical bodies: `(rows.map key).Nodup`.
- The matched-comparison rule is split four ways: `COM.04`, `ARC.02`, `ARC.06` and `SYS.03`.
- `n > k` lives in four places: `Common.passk_n_exceeds_every_k`, `EVL.01`, `EVL.02` and `PassAtKEstimate.n_gt_k`.
- The vocabulary contract is `SHD.02`, and again inside `SYS.01`.
- The import rules are spread across five clauses.
- *Close by:* one clause per rule; the rest become theorems or `@see` references.

**MCR-09 (MINOR): `@serves` is incomplete.** Seven theorems prove a clause and do not say so, so the register's "serves" column reads "—" for them:

| theorem | proves |
|---|---|
| `labels_fit_uint16` | `SHD.12` |
| `release_ok_iff` | `SRC.05` |
| `publish_never_overwrites` | `SRC.06` |
| `pointerConvention_holds` | `ALP.01` |
| `matchedAr_differs_only_in_causal` | `ARC.02` |
| `shipped_protocols_valid` | `EVL.01` |
| `promote_never_int32` | `SHD.09` |

The derived depth counts mentions as well as `@serves`, so it is not fooled; the register is.

**MCR-10 (MINOR): the headlines are uneven, and one needs its scope stated.**
- Several `@headline` theorems are one step: `cex_fail_open` is `rfl`, `false_slot_trivializes` is *ex falso*, `true_base_solution_is_real` is *modus ponens*, and `ema_updates_eq_steps` is counter arithmetic.
- The substantive headlines are these:
  - `vocab_contract_iff`;
  - `decodeN_equivariant` / `shuffle_invariant`;
  - `steps_le_length` / `repair_is_local`;
  - `block_quota_completes`, `codec_roundtrip_iff`, `framesOf_correct_iff`;
  - `scmdb_row_sufficient` / `release_sufficient` / `cex_fullEnv_not_hyp`;
  - `repoint_render` / `repoint_injective`;
  - `pipeline_pointer_sound`.
- `shuffle_invariant` takes a deterministic `Rule`, so it covers greedy decoding only. At `T > 0`, `scmd/model/sample.py:1198-1203` draws with `torch.multinomial`, and there invariance holds in distribution, not draw by draw.
- The `[S17]` shuffle gate already uses greedy draws (`scmd/eval/cli.py:1128`). The wording of §3.6 in `doc/module-contracts.md` should say so.

**MCR-11 (MINOR): the findings register, re-verified.** §5.1 has the table. The corrections change routing in four places:
- **CF-04 already exists as a gap**: it is `GAP-RUNS-009` (`reports/gaps/S17.json`), so filing a new gap would duplicate it.
- **CF-07 is refuted** (MCR-05).
- **CF-29's "already WR-112" is incomplete**: the `s24` import is in neither record.
- **CF-32 is incomplete**: it omits Articles 4, 7, 10 and 13.

**MCR-12 (MINOR): the dashboard as committed (`9477ac5`, `9939ec7`).**
- It groups and filters only by `AREA` and level. Joining `spec/contracts-taxonomy.toml` on clause id gives class, scope, type and conformance filters, and a class × level chart.
- `@gate` and `@measured` evidence is read from *committed* reports, which is right. But it makes *certified* a statement about an old measurement's verdict, so the page should show that row's report date beside the level (it has the field).
- `_stems` binds a threshold key to a measurement row by name stem, with a loose fallback on equal target values. It binds every current `@gate` correctly, and four have no row. It is still a heuristic, so an explicit `@measured` beside each `@gate` would remove the guess.

---

## 5 · The findings register, re-verified

### 5.1 CF-01 … CF-33

Verdicts: **26 confirmed, 5 partly, 1 line drift, 1 refuted.** "Kind" says what sort of non-conformance each finding is:
- (a) a runtime defect;
- (b) true but unguarded;
- (c) the wrong guard;
- (d) doc drift;
- (e) a pending decision;
- (f) a test-coverage gap;
- (g) external or upstream.

| id | verdict | kind | what re-verification adds |
|---|---|---|---|
| CF-01 | confirmed | e, g | `/data/scmd-bench/releases` is absent. `/data/scmd-bench/release/`, singular, holds only a 2026-09-13 `scmd-bench-v1-train.tar`. `scmd/bench/` is the unrelated fleet module |
| CF-02 | confirmed | d, g | `database.py:18` writes `scmdb/3`, and `FORMAT.md:1` says `/2`. The v5d `FORMAT.md` already discloses its own lag |
| CF-03 | **partly** | e, g | `db584cd6` is pinned in `corpora/*.toml`, not in `scmd-export`. LeanDLLM itself carries the builder's pins in `config/hosts/node1-v5.toml:50-51`. The mismatch is between the builder and LeanDLLM's *frozen verifier*, not between the two repositories |
| CF-04 | confirmed | a, c | Already ledgered as **GAP-RUNS-009**, and disclosed at `build.py:14-18` (14,025 record-less rows). `gates.toml:1632` promises "gold_deps ⊆ BASE", which a count cannot check. See MCR-02 |
| CF-05 | confirmed | a, e | `deps_v3` has 4 duplicated names whose deps differ, and corpus_v2's `decls.txt` has 6 rows under them. `_corpus_input_check` refuses drift only when the manifest recorded a sha, and corpus_v2's did not |
| CF-06 | confirmed | d | — |
| CF-07 | **refuted** | d | The guard is right, and `D_MAX` bounds nothing (MCR-05) |
| CF-08 | confirmed | b, f | **Settled.** The outcome is silent misuse, not an error. `PILOT_V5` on a corpus_v2 batch has a 5,248-token memory against its 2,944, logits `V + 64` wide against `V + 32`, and slots 40 and 63 both clamped to 31. MFU is computed from the tier's geometry. No shipped config selects `PILOT_V5` |
| CF-09 | confirmed, **understated** | d, f | `tok/cli.py` adds 8 imports (lines 193–627). No import-boundary test exists for `scmd.tok`, while M3 and `scmd.rl` each have one |
| CF-10 | confirmed (re-run) | a (latent), f | `tokenizers` 0.22.2 is installed. `<pad>`, `<unk>` and ms16ks diverge the same way. The corpus build chooses pure or HF by `--pure`, and training uses HF |
| CF-11 | **partly** | f | ms16kv4 has a one-string parity assertion (`test_tok_v4_artifact.py:77`). The cited line is 35, not 36. Re-running: 0 mismatches over corpus_mini's 66 texts for ms16ks and ms16kv4, and ms32k ⊃ ms16k holds on all 16,384 ids |
| CF-12 | confirmed | e, g | The constitution's own enforcement map records the same gap |
| CF-13 | confirmed, **understated** | b, d | Also missing: `beta1`, `beta2`, `eps`, `schedule_total_steps` and the eleven P17 optimiser-arm knobs |
| CF-14 | confirmed | b, f, latent a | CPU probe: `PILOT_V5`, with `k_max = 32`, takes a `K = 64` batch without error |
| CF-15 | confirmed | d | Every production `MdlmObjective` passes `p_tac`, so the 0.5 default is never used. `base.toml:92-96` gives a stale reason (GAP-M5-007 is fixed) |
| CF-16 | confirmed | b, f | The measured graph shows `scmd.model` importing `scmd.common` only |
| CF-17 | **partly** | d | The S9 row carries a verdict (`==` 0) that `scoreboard.py` enforces. It is only absent from `required_measurements` |
| CF-18 | confirmed by reading, **not run** | a, c, d | A fresh-process resume rebuilds `MdlmObjective(seed=spec.seed)`, so its `t` and mask draws replay from the start. `objective.py:411-412` wrongly says `[S11]` checks this |
| CF-19 | confirmed | a, f | `at_step_zero` defaults to `True`, and three configs set it |
| CF-20 | confirmed | d | The import is at `run.py:1963`. `inloop.py:67` imports `scmd.train.evalspec` at module level, so the two packages form a cycle |
| CF-21 | confirmed | b, d, f | The `steps_per_epoch` supersession note stops at 3,014, while runs use 2,638 (`gates.toml:2544`) |
| CF-22 | confirmed, **latent** | a, c | No production `EvalHarness` passes `repair=` |
| CF-23 | confirmed, **latent** | a, b, f | **Settled.** Nothing emits repair-survivor `resolved_at`. AR position 0 reaches `frames_of` only through `sampler_screen --arm ar --record-trajectories`, and no AR trajectory dump exists |
| CF-24 | **partly** | b, latent a | The −∞ for absent slots is at `heads.py:171`, not in the cited range. `PointerError` backstops pointers only; `render` drops a `<mask>` id silently |
| CF-25 | line drift, **understated** | f, latent a, d | The refusal is at `sampler_screen.py:119-123`. The guided path is **broken**, not merely unexercised (§5.2, item 1) |
| CF-26 | confirmed | a, f | M6's `passk_cells` and `ablation_rows` can never fill from a real run |
| CF-27 | confirmed | a, e, f | Seven fail-open paths (§5.2, item 2). Stub probes of a timeout, an error reply, and a reworded reply naming `Lean.ofReduceBool` all verified `True` |
| CF-28 | confirmed | d | The test name is at `verify.py:628`. `harness.py:1000-1001` repeats the stale claim |
| CF-29 | confirmed | c, d | A third site, `eval/cli.py:361` (`scmd.rl.s24`), is in neither WR-112 nor `MC.EVL.07` |
| CF-30 | confirmed | d, e | The three `A`s were quoted and checked, and AMBIENT_V1's digest `0d7206a64be4000c` re-derived. The whitepaper's "Lean core" is narrower than AMBIENT_V1's "everything not under `Mathlib.`" |
| CF-31 | confirmed | d, e | The return is at `verify.py:219`. The whitepaper disagrees with itself: §3 poses the hypothesis style, and §7.1 says "the fork is open" |
| CF-32 | confirmed, **incomplete** | e, f | It also omits Articles 4 (deferred), 7 (not yet run over the subset), 10 (NC-1…NC-7 not built) and 13 (build side not built) |
| CF-33 | **partly** | e | `build.py:717` records tokenizer-free `records_sha` and `deps_sha`. What is missing is a *named* tokenizer-free corpus identity |

### 5.2 New issues the register does not have

These were found while verifying the register, and each was checked against the code. None is routed here; each is the maintainer's to route.

1. **The guided sampler returns `<mask>` (latent; CF-25's path).**
   - `decode` always applies the output constraint (`scmd/model/scmd.py:826`), so the unconditional and conditional logits are both −∞ at `MASK_ID`.
   - `u + w·(c − u)` (`sample.py:570`) is then NaN at `MASK_ID`, and at every absent slot.
   - `torch.argmax` returns the NaN index, `<mask>`, at `T = 0` (checked arithmetically), and `multinomial` raises at `T = 0.7`.
   - The comment at `sample.py:566-568` claims this order *avoids* NaN.
   - It is latent because `sampler_screen` refuses guidance and no driver builds `batch_uncond`.
2. **The axiom check fails open in seven ways (CF-27, sharpened).**
   - The `#print axioms` round trip times out, the REPL is dead, the JSON is unparseable, or Lean returns any error.
   - The reply is empty, or it lacks the phrase `depends on axioms:`. In that last case a `native_decide` proof verifies.
   - `_rendered_name` asks for `<ns>.scmd_target`, but `render` renames only `theorem` and `lemma` statements. So any other keyword queries a constant that does not exist, which is an error, and the check passes. Whether such targets occur in the eval sets was not checked.
3. **`render` drops `<mask>` silently.** `DROPPED = {PAD_ID, MASK_ID}` (`scmd/tok/render.py:69,89`). So `MC.SYS.02`'s "`PointerError` is the only backstop" holds for pointers only, and a `<mask>` a sampler emits vanishes from the rendered proof.
4. **An abort after `unscale_` breaks the next step under a GradScaler (latent).**
   - `loop.py:947` calls `scaler.unscale_` before the finiteness check at `:957-959`.
   - `_abort` never calls `scaler.update()`, so the next `unscale_` raises.
   - This was confirmed by reading, and by the verifier's CPU `GradScaler` probe, which was not re-run here.
   - It is latent because no caller passes `scaler=`.
5. **The `FixedK` ablation can truncate gold.** It accepts any `k ≥ 1` (`ablate.py:196-205`), and `assemble` keeps `k` when the gold fits. By reading, `collate` truncates a `k` above 64 to 64 slots (`dataset.py:266`). That contradicts `MC.SHD.05`'s "never a truncation" for that ablation. Checked by reading only.
6. **`MATCHED_FIELDS` misses the optimiser knobs:** `beta1`, `beta2`, `eps`, `schedule_total_steps` and eleven P17 arm knobs (CF-13, widened).
7. **`objective.py:411-412` claims `[S11]` covers the private generator's resume.** It does not (CF-18).
8. **The `D_MAX` comment is wrong** (`schemas.py:127-128`; MCR-05).
9. **The spec's `MC.COM.03` is contradicted by the tests it cites.** Collisions are required behaviour (MCR-06).
10. **Three package cycles**, one of which (`data ↔ tok`) no document mentions (§3.2).

---

## 6 · Recommendations, in order

1. **Split status into derived evidence and typed conformance** in the register, the doc's counts and the dashboard (MCR-01). The sidecar supplies conformance now. Once the vocabulary is ratified, move it into the spec as tags (`@scope`, `@type`, `@class`, `@mode`, `@conformance`); the sidecar's keys map one-to-one.
2. **Stop certifying "every row" from a sample or from bookkeeping** (MCR-02). Re-cite `MC.SRC.01` with `GAP-RUNS-008` and `GAP-RUNS-009`, and file `KER.01` and `SRC.09` as sampled.
3. **Grade each test citation's coverage, and fix the five WEAK tests** (MCR-03). Until then the dashboard's top level reads "cited evidence passes", not "certified".
4. **Build the structural layer** (§3.4, MCR-04). Start cheap: make the `Module` enum complete, and check the import clauses against the measured graph. Then take the two design decisions §3.2 surfaces: M1's syntax/runtime split, and whether CLIs are exempt.
5. **Withdraw CF-07, and add the missing normative clauses** (MCR-05, MCR-07): an axiom check that fails closed, and a `frames_of` that reconstructs.
6. **Spend Lean on the 13 intent P1 clauses, not on boilerplate** (§2.3), starting with `MC.ARC.10`. Keep boilerplate as named, tagged clauses; its evidence is tests.
7. **Merge the duplicates, complete `@serves`, and narrow the eight overclaiming docstrings** (MCR-06, MCR-08, MCR-09).
8. **Route §5.2** alongside the register. Items 1 and 2 bear directly on how far a verified pass@k can be trusted.

---

## 7 · Open decisions for the maintainer

- **Is a runtime identity check at a seam "structural"?** This review says no, filing `SHD.02` as intent, and files the *composition* of those checks (`SYS.01`) as structural. If you count every seam contract as a module relationship, six clauses move to structural (`SHD.01`, `SHD.02`, `SHD.09`, `ARC.07`, `EVL.04`, `TRN.09`), giving 20 structural and 36 boilerplate.
- **Are CLIs bound by the import rules?** If they are, `tok/cli.py` and `data/cli.py` each breach several rules. If they are not, write the exemption down.
- **Does M1 split?** A `scmd.lean.syntax` layer, or a move into M0, would take the lexer, the tactic sets and `ARTIFACT_DIRS`. That dissolves most of `data → lean` and all of `align.py`'s breach, at the cost of one package boundary.
- **Which sufficiency is the contract?** `MC.KER.01` or `KER.02` (CF-31), already on your list. Both are filed intent / decision-pending until you rule.

---

## Appendix A · The measured package import graph at `5280730`

Generated by `python tools/contracts_taxonomy.py --imports`:
- "top-level" is a module-level import; "lazy" is an import inside a function body.
- "declared" is the spec's rule for the pair, if it has one.
- A **bold** rule is breached.

| from | to | top-level | lazy | declared | files |
|---|---|---:|---:|---|---|
| bench | common | 1 | 2 | undeclared | `fleet.py` 1, `ledger.py` 2 |
| cloud | common | 2 | 1 | undeclared | `cli.py` 2, `gcp.py` 1 |
| data | common | 14 | 12 | undeclared | `ablate.py` 1, `assemble.py` 2, `bm25.py` 2, `build.py` 4, `cli.py` 8, `dataset.py` 1, `distractors.py` 2, `names.py` 1, `premise.py` 1, `shard.py` 3, `splits.py` 1 |
| data | lean | 0 | 38 | undeclared | `atlas.py` 4, `cli.py` 17, `goldhyp.py` 8, `inputs.py` 3, `nearmiss.py` 4, `premise.py` 1, `splits.py` 1 |
| data | model | 0 | 2 | undeclared | `cli.py` 2 |
| data | tok | 4 | 26 | undeclared | `atlas.py` 1, `build.py` 3, `cli.py` 20, `dataset.py` 1, `goldhyp.py` 1, `premise.py` 2, `shard.py` 1, `splits.py` 1 |
| db | common | 2 | 0 | undeclared | `frames.py` 1, `mirror.py` 1 |
| db | data | 0 | 4 | undeclared | `mirror.py` 2, `schema.py` 2 |
| db | tok | 0 | 2 | undeclared | `frames.py` 1, `ingest.py` 1 |
| eval | common | 6 | 11 | undeclared | `ablations.py` 1, `cli.py` 2, `gate.py` 3, `harness.py` 1, `heldout.py` 4, `inloop.py` 1, `passk.py` 1, `smoke.py` 3, `trace.py` 1 |
| eval | data | 0 | 16 | undeclared | `ablations.py` 2, `cli.py` 11, `gate.py` 1, `heldout.py` 1, `smoke.py` 1 |
| eval | lean | 0 | 23 | lazy only · MC.EVL.07 | `agreement.py` 4, `cli.py` 7, `gate.py` 8, `harness.py` 3, `smoke.py` 1 |
| eval | model | 2 | 15 | undeclared | `cli.py` 5, `gate.py` 2, `graddiag.py` 1, `harness.py` 2, `heldout.py` 1, `inloop.py` 3, `smoke.py` 2, `variants.py` 1 |
| eval | rl | 0 | 3 | **forbidden · MC.EVL.07** | `agreement.py` 1, `cli.py` 2 |
| eval | tok | 0 | 12 | undeclared | `agreement.py` 1, `cli.py` 1, `gate.py` 3, `harness.py` 4, `smoke.py` 2, `trace.py` 1 |
| eval | train | 1 | 11 | undeclared | `cli.py` 5, `gate.py` 2, `graddiag.py` 1, `inloop.py` 1, `smoke.py` 3 |
| lean | common | 12 | 2 | undeclared | `ambient.py` 2, `cli.py` 3, `corpus.py` 3, `env_cache.py` 1, `fixtures.py` 1, `pool.py` 1, `probes.py` 2, `repl.py` 1 |
| model | common | 7 | 5 | undeclared | `cli.py` 4, `heads.py` 1, `noise.py` 1, `objective.py` 1, `repair.py` 1, `s10_gate.py` 2, `sample.py` 1, `scmd.py` 1 |
| pm | common | 3 | 1 | undeclared | `cli.py` 2, `snapshot.py` 1, `supervisor.py` 1 |
| pm | report | 1 | 0 | undeclared | `registers.py` 1 |
| pm | train | 5 | 2 | undeclared | `cli.py` 1, `jobs.py` 1, `queue.py` 1, `snapshot.py` 1, `supervisor.py` 3 |
| report | common | 8 | 1 | undeclared | `cli.py` 2, `freeze.py` 1, `queries.py` 2, `render.py` 3, `serve.py` 1 |
| report | data | 0 | 2 | undeclared | `cli.py` 1, `s30.py` 1 |
| report | eval | 3 | 0 | undeclared | `denoise.py` 1, `s18.py` 1, `s38.py` 1 |
| report | lean | 0 | 4 | undeclared | `cli.py` 4 |
| report | model | 0 | 2 | undeclared | `s30.py` 2 |
| report | tok | 0 | 1 | undeclared | `cli.py` 1 |
| report | train | 3 | 4 | undeclared | `cli.py` 3, `freeze.py` 1, `queries.py` 1, `render.py` 1, `s16.py` 1 |
| rl | common | 4 | 0 | undeclared | `gate.py` 3, `policy.py` 1 |
| rl | eval | 1 | 0 | undeclared | `s24.py` 1 |
| rl | model | 3 | 2 | undeclared | `env.py` 1, `gate.py` 3, `policy.py` 1 |
| tok | common | 8 | 4 | undeclared | `artifacts.py` 3, `cli.py` 2, `corpus.py` 1, `hf.py` 1, `pure.py` 1, `render.py` 1, `train_bpe.py` 3 |
| tok | data | 0 | 1 | undeclared | `cli.py` 1 |
| tok | lean | 0 | 11 | **forbidden · MC.TOK.07** | `align.py` 3, `cli.py` 8 |
| train | common | 17 | 5 | undeclared | `ckpt.py` 2, `cli.py` 5, `daemon.py` 1, `loop.py` 4, `metrics.py` 4, `run.py` 6 |
| train | data | 0 | 25 | undeclared | `cli.py` 2, `run.py` 23 |
| train | eval | 0 | 1 | **forbidden · MC.TRN.08** | `run.py` 1 |
| train | model | 0 | 8 | undeclared | `cli.py` 1, `run.py` 7 |
| train | tok | 0 | 4 | undeclared | `run.py` 4 |
