# Method facts — DATA side (v6: database v6a, view v6b)

Collected 2026-12-11 on node1, read-only. Abbreviations: **SB** = `~/scmd-bench-v2`; **R** = the
LeanDLLM bridge worktree. Line numbers are as of this date. Two items were gathered by sub-agents and
spot-checked: `Sufficient`, `sufficient_full`, `Certified`, `certified_sufficient`, `view_sufficient`
and `closureList_*` were re-read verbatim. Every other `lc` theorem name comes from the sub-agent
reading `certify/lean`. **Re-open the file before quoting any of those.**

---

## 1. scmd-bench: from compiled Lean workspace to certified database

**Input.** The input is a built Lake workspace: its `.olean` files and its `.ilean` reference spans.
- Small `lake exe`s that link only `Lean` read terms from the compiled environment. The REPL is never used (SB/README.md:5-19).
- `attest` refuses any workspace whose toolchain differs from the one the exporter links (SB/README.md:113-117).
- The v6 workspace is at `/data/scmd/lean/library-v4.34.0/v6` (README.md:174).

**Libraries and versions** (SB/corpora/v6a.toml:30-32, :63).

| item | pin |
|---|---|
| Lean | v4.34.0 |
| mathlib | `5ed2965` |
| FLT (`flt_e2e`) | `8ab54f3` |
| NavierStokesAndEuler | `6dfaa42` |
| Lean core `lean4` | `293d5d0` (supplies `Init` and `Std`) |

- FLT and NS were ported to v4.34.0 (SB/ports/*/PORT.md).
- Target modules: 72,794, of which 1,136 are core (Init 648, Std 488).
- Import closure: 74,396 modules and 2,054,203 constants (release MANIFEST `source`).

**Pipeline** (SB/README.md:67-84). The builder runs these stages in order:

| stage | what it does |
|---|---|
| `attest` | checks the workspace |
| `export` | per module: target constants get type and proof DAGs |
| `elab` | re-elaborates the target modules and checks them against the build (`.ilean`, `Expr.equal`) |
| `eqns` | collects equation lemmas |
| `merge` | builds **one global hash-consed DAG** and one constant table |
| `sources` | locates reference occurrences in the source |
| `ambient` | builds the ambient theory A |
| `examples` | partitions each row's constants; enumerates exclusions |
| `relations` | records relations between declarations |
| `render` | renders text |
| `text` | builds the text layer |
| `database` | writes the database |
| `validate` | runs an independent one-file reader, `reader/scmdb_reader.py`, which shares no code with the builder |
| `roundtrip` | the kernel gate (below) |

- `build` exits non-zero unless both `validate` and `roundtrip` are green.
- The `database_id` is the sha256 of the manifest, so two databases with the same id are byte-identical (README.md:16-19).
- The builder since 2026-10-30 is the Lean program `scmd-build`. It is byte-for-byte at parity with the retired Python builder (README.md:33, :53-65).

**Dependency DAG.**
- Each row stores its statement and proof as **lambda terms**: DAG expression ids into the global hash-consed DAG, `Expr.equal` to the kernel's own terms (README.md:8-10; SB/docs/FORMAT.md:191-204).
- A row's dependencies are the constants its kernel terms reference. Internal auxiliaries (`isInternalDetail`) are expanded transitively (FORMAT.md:206-210; SB/scmdb/stages/examples.py:1-15).
- The constitution models the graph as `graph : C → List C`. Transitive closure is `closureList`, proved sound and complete: `closureList_sound` (SB/spec/Constitution.lean:995) and `closureList_complete` (:1012).

**Partition of a row's constants** (FORMAT.md:206-232; examples.py:151, 240-258).
1. **ambient**: the constant is in the declared ambient list.
2. **premise**: otherwise, its type is a proposition and it is neither a projection nor an instance (`premise_ok`).
3. **vocabulary**: everything else — definitions, inductives, constructors, recursors, classes, instances, projections.

Equation lemmas (`eq_<n>`, `eq_def`, `eq_unfold`) of non-internal declarations are kept as constants rather than expanded (rule v3).

Every theorem is either a row or an exclusion, never both: **theorems = rows + exclusions**. Each exclusion carries exactly one reason, first match wins (examples.py:41-49, 65):
- `AUX_OF_PARENT`
- `GENERATED`
- `NO_VALUE`
- `SORRY`
- `NONSTANDARD_AXIOM`
- `EXCLUDED_BY_SPEC`

**The ambient theory A** (SB/corpora/v6a.toml:156-163; SB/docs/V6A-PLAN.md:293-302, ruling D-9).
- A is **an explicitly declared list of 500 Lean-core constants**. In the spec's words: "500 names, sorted, unique, all lean4, no theorems, inductives with their ctors and rec, closed under type references".
- Nothing is ambient by module, by prefix or by host. That is article DB02, `∀ c ∈ D.ambient, c ∈ D.constants` (Constitution.lean:775). Before this rule a mathlib corpus had 175,840 ambient constants (SB/docs/ACCEPTANCE.md:18).

Measured from the release's `ambient.jsonl`:

| | breakdown |
|---|---|
| modules | 28 in total. Top five: Init.Prelude 297, Init.Core 89, Init.Data.List.Basic 29, Init.Data.Int.Basic 18, Init.GetElem 10 |
| kinds | def 180, ctor 113, inductive 100, rec 100, quot 4, axiom 3 |
| content | the logical and data foundation: `Eq`, `And`, `Exists`, `False`, `Acc`, `Nat`, `List`, `Int`, `Fin`, `Classical.choice`, … |

- **No theorem is ambient.** So every lemma a proof cites must be a presented premise.
- The maintainer's ruling: "It must contain Core; what the tokenizer allocates on top is free."
- 963,973 rows cite at least one ambient constant.

**Round-trip gate** (SB/scmdb/stages/roundtrip.py:1-26; FORMAT.md:244-259). It has three parts:
- **(i) Round trip.** For every constant, the rebuilt type, value and level parameters are `Expr.equal` to the environment's, binder names included.
- **(ii) Replay.** The kernel re-checks every theorem under a fresh name.
- **(iii) Sufficiency.** For every row, each premise is replaced by a fresh **axiom of the same type**, and the kernel must still accept the proof.
  - If it refuses, the builder retries with single premises left real, then with all of them. The premises it had to keep real are recorded as `transparent`.
  - Rows the check cannot judge are capped at ≤ 0.1% (`UnjudgedTolerance`, Constitution.lean:1062).

v6a results (SB/docs/RESULTS.md:16-23):
- 2,195,742 / 2,195,742 constants `Expr.equal`.
- 1,727,157 theorems replayed.
- 981,796 rows sufficient, 30 unjudged (0.003%), 0 refused.

*Caveat for the paper:* the spec's `Certified.kernel` axiomatises `termRefs \ transparent`, which covers every role. The stage axiomatises only `premises`, the Prop-typed constants (roundtrip.py:263). **Claim the stage's version:** premises are replaced by axioms, and definitions stay transparent.

**The checker `lc`** (SB/certify/README.md:3-63; SB/certify/TCB.md; SB/certify/CERTIFICATE.json).

*What it is.*
- `lc-kernel` is a set of Rust decision procedures, one per constitutional article. They are **extracted to Lean by Charon + Aeneas**.
- Each extracted function carries a Lean proof that it terminates without panicking and returns `PASS` exactly when the article holds.
- The certificate covers 41 functions and 37 negative controls. The proofs use only the axioms `propext`, `Quot.sound` and `Classical.choice` (Lean v4.31.0).
- The binary recomputes its own kernel hash and refuses to run if the kernel is not the certified one.

*Theorem shape.* Every correctness theorem is a Hoare triple of the form `f args ⦃ v => (v = PASS ↔ Article …) ∧ (v = PASS ∨ v = FAIL) ⦄` (namespace `lc_kernel`):

| theorem | location | content |
|---|---|---|
| `db02_decides_DB02` | Link.lean:150 | `v = PASS ↔ DB02 (mkDb rows n graph ambient dig)`: the ambient list lies inside the constant table |
| `db12_decides_DB12` | Link.lean:126 | under `RowsDecode`: `v = PASS ↔ (offsets well-formed) ∧ DB12 (…)`. DB12 is **closure of the reference graph**: every row's references are constants, and every graph edge stays inside the table (Constitution.lean:871) |
| `db04_correct` | Correct/DB04.lean:209 | local-name canonicity of the stored texts |
| `db04b_decided` | Correct/Binders.lean:23 | binder links |
| `db13_correct` | Correct/DB13.lean:248 | flat form only; with `db13_pass_implies_DB13` and `db13_fail_refutes_DB13` |
| `db07_correct` / `db07_pass_iff` | Q.lean:770, 891 | accounting: every input theorem is a row or an exclusion |
| `dv1_correct`, `dv2_correct`, `dv3_correct`, `dv5_correct`, `dv6_correct`, `segorder_correct` | Correct/DV.lean:407 ff. | the **view** articles: `v = PASS ↔ input wf ∧ ∀ s ∈ examples, DVk s` |
| `pin_guard_correct` | Pin.lean:85 | the release digest matches the pin |

*Not covered by `lc`.*
- No certified function exists for **sufficiency** (DB03, DB03k, DB03r) or for DB09; the kernel round trip decides those. DB01, "no spelled names", is measured only.
- Trusted but unproved (TCB.md:89-107): the driver's parsing, the token scan, name→constant resolution, the meaning of the bridge definitions, and the toolchains themselves.

---

## 2. The row

**Database row** (`rows.jsonl`, FORMAT.md:191-204).

| field | content |
|---|---|
| `const` | the target constant |
| `statement`, `proof` | root ids into the DAG (the **kernel term**) |
| `premises`, `vocabulary`, `ambient` | the partition above |
| `references` | `[const, role, side]` |
| `equations`, `unfolds` | equation lemmas used; definitions unfolded |
| `axioms` | axioms the row depends on |
| `flags` | per-row flags |
| `sizes` | node, tree and depth counts for statement and proof; `n_premises`; `premise_occ` |

**Text layer** (`text/rows.jsonl`, FORMAT.md:295-414).
- `stmt` is Lean's own print of the statement. `proof` is the **source proof text**, tactic or term as the author wrote it. Lean reads each back before it is stored.
- **Reference spans** map each constant occurrence to a constant id (`row_refs`).
- Locals are recorded as `[s, e, binder, name, is_binding]`.
- `locals_dense` renumbers locals in order of first occurrence.
- Status of a text row: `ok` 846,326, `refused` 3,861, `elab_failed` 571, `not_elaborated` 29,512, `not_written` 101,556.

**Abstract model** (`Row C`, Constitution.lean:653-671).
- `statement`, `proof : List (Piece C)`: the text with constant pieces.
- `references`: the source boundary, from `.ilean`.
- `termRefs`: the kernel-term boundary.
- `transparent`.

**Two surfaces in the view** (R/doc/v5e-view-design-2026-10-04.md:43-52).
- **target, print family**: the L0 print, when Lean's read-back verdict is exact, alpha or alpha_univ.
- **target, term family**: otherwise, the kernel statement as an s-expression with DAG back-references and canonical binders.
- **proof**: always the canonical *source text* (tactic or term), never the kernel term.

v6a encode view: 556,042 rows, of which **print 432,393 and term 123,649** (R/doc/v6-view-build-2026-10-19.md:171-174).

---

## 3. The constitution (R/doc/corpus-constitution.md, v1 adopted 2026-09-25; Lean form SB/spec/Constitution.lean)

**Core rule.** Every constant a statement or proof uses is a **reference**, never a spelled name. Concretely, it is one of:
- a BASE slot pointer;
- a local index, which is a canonical binder name;
- a declared-ambient constant's own token;
- `⟨c⟩`, an anonymous overflow (constitution:97-103).

The ambient theory is Lean syntax (tactics, keywords, notation) plus the explicit 500-name list. **No library constant is ambient by default, Init and Std included** (Art. 2, :175-194). In Lean this is `DB01`: `∀ r ∈ D.rows, ∀ s ∈ synRuns r.statement ++ synRuns r.proof, spells s = false` (Constitution.lean:760).

**Articles in brief.**

| article | rule | lines |
|---|---|---|
| Art 1 | one span = one reference = one token; slot names randomised | :142-156 |
| Art 3 | the **boundary** is depth-1: the constants that statement and proof *name*, as resolved by the elaborator (`.ilean`). **BASE ⊇ boundary \ A** | :218-248 |
| Art 4 | locals canonical, renamed in first-binding order (`x₀…`, `h₀…`); a rename that breaks elaboration refuses the row | :266-271 |
| Art 6 | refuse, never default: no empty BASE, no `<unk>` | :308-312 |
| Art 7 | every row accounted for | :323-326 |
| Art 8 | gold and evaluator share one admissibility contract | :333-337 |
| Art 9 | rows keyed by position, not name | :347-351 |
| Art 11 | **every slot states something true**: distractors are real premises, never mutants | :371-376 |
| Art 12 | the corpus is a database of declarations plus the dependency graph; **a training set is a view** of it | :382-404 |
| Art 13 | no comments in any stream | :422-455 |

**How names are hidden.**
- The tokenizer never sees a constant name. Each reference span becomes a HOLE carrying a constant id (view-design:57-68). At assembly the hole becomes one of:
  - a **pointer** `V_out + j` to slot j, in proof streams;
  - an **index token** `η_{π(c)}`, in target and slot streams (read-only);
  - a core token, for an ambient constant;
  - `⟨self⟩`, for the target itself.
- Each slot opens with its own index token (its **handle**). That handle is how a constant mentioned inside another slot's type, or inside the target, is linked back to the slot that presents it.
- Locals: dense, canonical binder tokens `x₀…`, `h₀…`, `u₀…`, capped at 64 (R/scmd/tok/artifacts/cst2k_v6/CARD.json; R/scmd/lean/v5e_dense.py:1-10).

**Slot rendering.** A slot is `[own index token] + its constant's OWN type (print or term family) + companions`. Companions are the equation lemmas and up to 8 constructors.
- The slot is **not** the whole type cone.
- Ancestors are presented as **context** slots instead (`cutoff.py`): a round-robin over {target} ∪ BASE of each row's D1 (kernel type references minus instances and projections), most specific first, up to 64 rows. The context never looks at the proof or the write-set (R/scmd/data/view/cutoff.py:1-14).
- Each slot also carries a role id: 11 roles by declaration kind, **never** by gold or distractor status (view-design:106-126).

---

## 4. The view: one training example

**Geometry** (R/config/views/v6b-ml-cst2k-encode.toml:34-38).

| parameter | value |
|---|---|
| Lt (target stream) | 1024 |
| Ly (proof stream) | 512 |
| Lp (per slot) | 256 |
| k_max (slots) | 128 |
| K buckets | 16 / 32 / 64 / 128 |
| index pool H | 1024 |

- An over-long target or proof refuses the row at build: `target_over_lt` 38,489, `proof_over_ly` 20,627 (ruling R17; view-build:175-176, :236-238).
- An over-long slot is truncated at Lp and marked. About 11% of assembled slots are truncated (view-build:238-239; assemble2.py:662).

**Assembly**, per (seed, epoch) load (R/scmd/data/view/assemble2.py:1-26):
1. **G** = W \ core, where W is the **write-set**: the constants the proof text denotes.
2. **Distractors**: |D| = max(8, |G|), capped at k_max − |G|.
3. **Context**: up to 64 rows (see §3).
4. **Slots** = BASE ∪ context. When the total exceeds k_max, context is cut first.
5. **Slot order**: a uniform random permutation, fresh per load.
6. **π**: a uniform random injection of the example's constants into [0, H), fresh per load.

**Distractor draw** (R/scmd/data/view/distract.py:1-28).
- Each gold constant opens a **stratum** keyed by (role, ⌊log₂ slot length⌋), and one distractor is drawn from that stratum.
- Default mode **F**: draws are weighted by popularity, i.e. the number of train rows for which the constant is gold.
- `U` (uniform) and `H_match` / `H_top` are reported only. The H modes are retrieval-hard: BM25 over kernel type-reference sets.
- There is no sibling tier (v6b toml:60-62).
- Distractors are real library declarations (Art. 11).

Measured per example: target q50/q99 = 65/880 ids; proof 24/435; slot 57/868; slots per example q50/q90/q99 = 65/94/128 (view-build:210-221).

**Sufficiency guarantee.**
- *Database level.* The round trip proves `Certified` (above).
- *View level.* Any proof hole not covered by a slot, core or self is a `write_set_missing` error, and it raises on the training path (assemble2.py:483-496).
- *Audit.* The view audit reports 0 reference violations, 0 `<unk>` rows, and target and slot identity 1.0 (view-build:195-199).
- *The theorem.* Lean's `view_sufficient` (Constitution.lean:1964) lifts sufficiency from the boundary to the presented BASE (statement in §9).

---

## 5. Held-out design A (v6b) — R/doc/v6b-holdout-2026-10-24.md

**Motivation.** v6a drew test rows per row. As a result 98.7–99.9% of init, std and ns_euler test targets had a *trainable sibling in their own module* (:14-18).

**Three sides** (:32-36, :103-108):
- **train**;
- **test**, the evaluated rows;
- **held**, kept out of training and not evaluated.

**Draws per slice:**
- **mathlib**: `test1000`, carried over by name plus statement-α (:41-44).
- **p2m** (FLT): 38 families, carried by name (:45-49).
- **ns_euler, init, std**: *whole modules*, taken in seeded family-hash order (seed 20261019) until the slice reaches ≥ 250, 1,000 and 1,000 rows respectively. No RNG is consumed (:50-54).
- **held**: v5e's 364 held families, plus every row whose write-set names one of v5e's 9,882 held premises (9,634 of them resolve) (:58-66).

**Twin rule.** Rows are grouped into statement-α-equivalence classes. Any twin of a test row is itself test or held, never train (:71-85).

**Guards**, each re-counted to 0 (:89-92):
- `cross_split_alpha_twins`
- `same_module_train_siblings`
- `test_outside_own_slice`
- `held_premise_gold_in_train`

**Final sizes** (:268):

| slice | evaluated | modules taken |
|---|---|---|
| mathlib | 961 | — |
| p2m | 702 | — |
| ns_euler | 267 | 15 |
| init | 1,011 | 27 |
| std | 1,157 | 32 |
| **total** | **4,098** | |

Also: 21,958 held and not evaluated; 529,986 trainable. "Definitions" (18,164 rows) is train-only (ruling R3).

**Proof-level near-duplicate strata, reported and not filtered** (R/scmd/eval/strata.py:21-71).
- **D0**: the proof's token stream, with each constant hole replaced by its first-occurrence index and the target by SELF, is identical to some train row's.
- **NEAR1**: the same stream expanded to base symbols, with layout dropped, matches a train row up to one deletion on each side. Applies to sequences of ≤ 200 symbols.

Counts as D0/NEAR1 of evaluated (R/doc/v6-gen1-implementation-2026-10-19.md:1243-1245):

| slice | D0 / NEAR1 |
|---|---|
| mathlib | 408 / 506 of 961 |
| p2m | 186 / 206 of 702 |
| ns_euler | 33 / 43 of 267 |
| init | 602 / 693 of 1,011 |
| std | 757 / 806 of 1,157 |

**Report these strata alongside headline pass@k.** Template-identical proofs are a large share of every slice.

**Disclosed exception.** The tokenizer was not refit after the new split, so 2,405 evaluated rows were in its fit text (:117-128).

---

## 6. Tokenizer cst2k_v6 and the index pool

Source: R/scmd/tok/artifacts/cst2k_v6/CARD.json and view-build:101-153.
- **Base**: Lean's own lexer, with names removed as holes. **Merges**: 303 "T2L" merges.
- **Word floor 20**, ruled 2026-10-19. Floor 10 gave a 3,038-row base and negative merges.
- **V = 2,560** by the V rule "2048, or 2560 if base > 1536"; the base has 2,257 rows.
- **8 specials**: `<pad> <mask> <target> <base> <premise> <proof> <eos> <unk>`. `<unk>` is never emitted. `⟨self⟩` is id 8.
- Locals take 129 rows in the base plus 18 `local_machine` rows.
- The tokenizer has **no constant-name tokens**.

**Id layout** (view-design:82-90; assemble2.py:22-26):

| ids | meaning |
|---|---|
| `[0, V)` | vocabulary |
| `[V, V + n_core)` | **core tokens**: 413 of the 500 ambient constants are live, 87 are idle (R/config/views/cores/ambient500.json; view-build:192-194) |
| `V_out + j`, j < k_max | **pointers**: the only way a proof can name a non-ambient constant. "The j-th slot of *this* load", re-randomised every load, so a vocabulary row for "slot j" cannot be learned |
| next H = 1024 | **index tokens**, used in target and slot streams. They link mentions to slots through π, which is also re-drawn per load. A pointer in the proof and its slot's handle denote the same constant |
| last | `⟨c⟩`, overflow |

H = 1024 is the smallest power of two ≥ 400 with ≤ 0.1% overflow; measured overflow is 0.08% (ruling R16; view-build:225-230).

---

## 7. Verifying a generated proof

**Decode** (R/scmd/data/view/decode2.py:1-23; oracle2.py:11-24). The proof stream is mapped back to Lean source:
- A **pointer** becomes its constant's name: the last component in field position, otherwise the bare name if it resolves to itself, otherwise `_root_.`-qualified.
- A **core token** becomes its name.
- `⟨self⟩` becomes the target.
- An **index token** in a proof is an error.
- Dense locals are mapped back to the original binder names (`--dense-names derive`, v6 default R1; on renamed rows derive passes 50/50 against 40/50; R/doc/v6-verifier-2026-10-19.md:104-107).

**Check** (R/scmd/lean/v5e_verify.py:1-15). The checker is scmd-bench `rowcheck` in KERNEL mode.
- It elaborates `theorem <name> <STORED kernel type> := <proof>` in the declaration's **own scope, just before the declaration**: original imports and namespace, without the declaration itself or anything after it.
- It accepts iff the verdict is `exact` or `alpha`.
- Toolchain and workspace are as in §1 (v6-verifier:12-19).

**Accept rule** = closed ∧ admissible ∧ axioms_ok (R/scmd/eval/harness.py:243; v5e_verify.py:16-105).
- **Closed**: the check passes with no `sorry` and none of the text-guard keywords (`sorry`, `native_decide`, …).
- **Admissible**: the citation check. Every constant the proof text denotes must lie in slots ∪ core ∪ the release's ambient ∪ {target}.
  - Search tactics (`exact?` and similar) are refused.
  - A failure is recorded as `refused_citation` (v5e_verify.py:66-80).
- **Axioms_ok**: `#print axioms` ⊆ {`propext`, `Classical.choice`, `Quot.sound`}.

---

## 8. Headline sizes (round freely)

| object | size | source |
|---|---|---|
| target theorems in scope | 1.72 M | SB/docs/V6A-PLAN.md:150-152 |
| database rows (v6a = v6b builder) | **981,826**; plus 742,723 exclusions (AUX_OF_PARENT 712,683, GENERATED 30,040) | SB/README.md:32 |
| rows by library | FLT/P2M 633 k · mathlib 258 k · NS 42 k · core 48 k | text/rows.jsonl `module` |
| constants | 2.20 M (target zone 2.08 M, boundary 112 k, ambient 500) | MANIFEST |
| encode view rows | **556,042** (print 432 k, term 124 k) | view-build:171-174 |
| v6b trainable rows | **529,986** (8,282 steps/epoch at batch 64); A1 subset (Mathlib + Init + Std) 201,912 | gen1:1164-1171 |
| v6b evaluated | 4,098 (5 slices); held 21,958 | holdout:268 |

---

## 9. Statable theorems (already in Lean, SB/spec/Constitution.lean — core Lean, no imports, no axiom, sorry or native_decide; :18-19)

`TT` (:359-376) is an abstract type theory. Its fields are:
- `checks E π τ`: π checks against τ in environment E;
- `refs π`: the constants π references;
- `axiomatize E S`: E with the constants in S replaced by axioms of their type;
- `mono`, `axiomatize_refines`, `opaqueSafe`, `axiomatize_unused`.

**Definition** (`Sufficient`, :380-382), verbatim:
```lean
def Sufficient (T : TT) (E : T.Env) (τ : T.Expr) (B keep : List T.Const) (A : T.Const → Prop) : Prop :=
  ∃ π, T.checks (T.axiomatize E (fun c => c ∈ B ∧ c ∉ keep)) π τ ∧ ∀ c ∈ T.refs π, c ∈ B ∨ A c
```

**Theorem `sufficient_full`** (:385). An axiomatised certificate gives a real proof in the full environment that cites only B ∪ A:
`Sufficient T E τ B keep A → ∃ π, T.checks E π τ ∧ ∀ c ∈ T.refs π, c ∈ B ∨ A c`.

**Structure `Certified`** (:1044-1047). It is what the round trip establishes per row:
- `kernel : T.checks (T.axiomatize E (fun c => c ∈ r.termRefs ∧ c ∉ r.transparent)) (gold r) (stmt r)`
- `partition : ∀ c ∈ T.refs (gold r), c ∈ r.termRefs ∨ c ∈ D.ambient`

**Theorem `certified_sufficient`** (:1053): `Certified … r → Sufficient T E (stmt r) r.termRefs r.transparent (· ∈ D.ambient)`.

**Theorem `view_sufficient`** (:1964, article LC.V.02). It states **sufficiency by construction for the presented BASE**, including its distractors.
- Hypotheses:
  - `Sufficient T E τ refs keep A`;
  - every boundary constant is presented (`∀ c ∈ refs, c ∈ B`);
  - `keep ⊆ refs`;
  - every extra slot (a distractor or context row) is non-ambient and `opaqueSafe` (a theorem, or kept real).
- Conclusion: `Sufficient T E τ B keep A`.
- Gloss: **adding true, opaque-safe distractors never destroys sufficiency.**

**Theorems `closureList_sound` and `closureList_complete`** (:995, :1012). They say the computed dependency closure equals the inductive `InClosure` relation. DB12 is the decidable statement that the graph is closed in the constant table.

**Consistency witness `db_constitutional`** (:3410). A concrete database satisfying `Constitutional`, so the article set is jointly satisfiable. Negative controls are at :3685-3730.

**Checker correctness.** The `lc_kernel.*_correct` and `*_decides_*` theorems of §1: each extracted Rust decision procedure returns PASS ⇔ its article holds. The release's audited articles are DB02, DB04, DB04b, DB05, DB07, DB12, DB13 and the view articles DV1–DV6/SegOrder. Sufficiency itself is decided by the Lean kernel in the round trip, **not** by `lc`.

**Simple derived facts** worth one line each:
- **Pointer invariance.** Slot order and π are uniform per load, so a proof is a function of slot *content*, not position.
- **Write-set sufficiency.** Every view row has W \ core ⊆ BASE, guarded by `write_set_missing`.
- **Accounting.** Theorems = rows + exclusions, with exactly one reason each (`db07_pass_iff`).

## Open caveats to resolve before writing
- **Article 14 is not adopted.** It says the target is read, the proof written, and W ⊆ BASE ∪ A. It exists only as a draft (R/doc/v5d-rulings-DRAFT-2026-10-03.md:94-96), although the code enforces it.
- **Spec and code disagree on what the round trip axiomatises** (§1): all of `termRefs` in the spec, Prop-typed premises only in the stage.
- **The Constitution.lean header** says v4.33.1 while its toolchain file pins v4.34.0. The certify proofs use v4.31.0.
- **No v6 gold-oracle pass rate** was found in the v6 docs. If the paper needs one, measure it.
