## 2 · The maintainer's three reasons, measured on corpus_v5c

These are the reasons the maintainer gave on 2026-09-28 for calling corpus_v2 and corpus_v5b
"monumental failures". Each is measured here on v5c at corpus scale. Instruments live in
`/data/scmd/scratch/v5c-review/`, run from the v5c worktree. All figures are `[d]` node1,
2026-09-28, corpus_id `d8edcd7502f2560e`.

### 2.1 · Reason 1, docstrings in the dataset — still present, and v5c made the slot side worse

- **Rows:** Article 13's corpus-wide audit (`tools/corpus/comment_audit.py`, committed at
  `463377e`) finds **22,714 rows (3.26%)** carrying comment text:
  - target 271;
  - proof 1,924, of which 61 have a doc comment;
  - slot occurrences 21,829, of which **19,900 carry a doc comment**.
- **Why the slot side got worse:** v5b had 4,056 slot occurrences with a doc comment. v5c's BASE
  carries the statement's vocabulary (constitution amendment row 3), and a class or structure slot
  rendered from source brings its fields' `/-- … -/` along.
- **Tokenizer:** ms16k was fit to whole files, 21.11% of whose characters are comments.
- **Code root:** only the leading doc comment of a signature is removed, by `scmd/lean/verify.py:101`
  `strip_attributes`, which `scmd/data/premise.py` `_from_source` calls.
- **Warrant:** constitution Article 13, adopted the same day. v5c predates it and is non-compliant by
  construction.

### 2.2 · Reason 2, the concept and theorem DAG — now extractable, but only from the database, never from a row

- **The graph exists.** `atlas.sqlite`'s `ref` table holds **21,840,686** `.ilean` source
  references (statement 10.12M, proof 11.72M) from **844,313** of the per-declaration atlas's
  **849,937** declarations. That covers definitions and instances as well as theorems, whose body
  references appear as `proof`.
- **How far it closes by name:** of the **765,836** distinct constants referenced, **697,563
  (91.1%)** have a declaration row of their own, so the graph can be walked through them. **68,273
  (8.9%)** have none: core `Init`/`Std`/`Lean` constants, auto-generated names and projections are
  leaves with no out-edges.
- **1,300** referenced names are declared more than once, so a name-keyed walk is ambiguous there
  (Article 9).
- **This is a real change from corpus_v2.** v2's only graph (`deps_v3/deps.jsonl`) held proof→premise
  edges for theorems only: 182,904 declarations, 474,723 edges, 25.8% with none.
- **What still fails reason 2 is the training row.** A row carries its depth-1 BASE as rendered text.
  Pointers occupy **0%** of slot tokens, so no slot refers to another slot, and a row carries no
  depth-2 edge. The graph lives beside the corpus in a 3 GB sidecar, keyed by name, not by the
  declaration ids Article 12 asks for.
- **Code:**
  - `scmd/data/build.py`, where the premise loop renders `premise_rest(d, …)` text for each dep;
  - `tools/corpus/shard_metrics.py`, which writes `ref`.
- **Warrant:** Article 12, not built in LeanDLLM; scmd-bench-v2's `constants.jsonl` is the
  id-keyed version.

### 2.3 · Reason 3, concepts by name, not structure — measured, and it is most of BASE

`concept_census.py` counts what fills each BASE slot occurrence, using build semantics: a premise's
type record is the FIRST record carrying a `pp_type`, and otherwise the slot is the hypothesis
bank's type. There are **7,581,162 slot occurrences over 671,070 distinct premises**.

| filled by | occurrences | share |
|---|---:|---:|
| a hypothesis-bank type (no record: projections, constructors, generated constants) | 2,306,132 | 30.4% |
| `theorem` / `lemma` | 2,683,911 | 35.4% |
| a **concept** with a record (`def` 26.8%, `abbrev` 6.2%, `structure` 0.7%, `class` 0.4%, `instance` 0.2%, `inductive` ~0) | 2,591,116 | 34.2% |
| … of which the slot shows **only a signature**, with no body, fields or constructors | **2,178,054** | **84.1% of concepts** |

- **What that means:**
  - A definition reaches the model as its type. `Set.BijOn` is `(f : α → β) (s : Set α) (t : Set β)
    : Prop`, and `Ideal` is `(R : Type u) [Semiring R]`. `WeierstrassCurve.Projective` is `: Type r`.
  - The model can learn what a concept IS only from how lemmas use its name.
  - The 15.9% of concept slots that do show a body are `where`/`:=` sources rendered verbatim,
    truncated at Lp, with field docstrings and proof terms inside. That is a defect of its own, not
    a presentation of structure.
- **Code:**
  - `scmd/data/premise.py` `_from_source` keeps binders and type and drops the value;
  - a def's `stmt_source` ends at its type.
- **Warrant:** Article 12(a)1 asks for a declaration's own type and, for a transparent definition,
  its body. Nothing in v5c's gates measures this.

### 2.4 · Three slot defects no gate measures

These were found while measuring 2.3. The instruments are `binder_gap.py` and `slot_lengths.json`.

- **A slot omits arguments its constant takes.** SOURCE rendering reads `stmt_source`, and a file's
  `variable (R K : Type*) …` is not in it.
  - `MulAction.fixedPoints` is shown as `: Set α`. Its elaborated type is `(M α) → [Monoid M] →
    [MulAction M α] → Set α`.
  - `IsDedekindDomain.FiniteAdeleRing` is shown as `: Type _`.
  - A P2M `abbrev XA : Scheme.{u}` is used as `XA c A`.
  - **1,253,865 of 7,581,162 slot occurrences (16.5%)**, over 166,808 distinct premises, state a
    premise without at least one explicit binder of its `pp_type` telescope.
  - The count comes from a heuristic parse. Precision on a uniform sample of 40 flagged premises was
    39/40; the one miss belongs to the next class. It is a lower bound, because implicit and instance
    binders are not counted.
  - The model is shown a type that does not match the arity it must use.
- **A slot is empty.** **59,334 slot occurrences (0.78%)** have zero tokens, in 53,466 rows (7.67%).
  Examples are structure constructors and structures whose source signature leaves nothing after the
  name, such as `NonemptyInterval.mk` and `IntermediateField`. The model sees a random name and
  nothing else.
- **A slot keeps its keyword, and often the real name.** **140,759 occurrences (1.86%)** over 20,788
  distinct premises begin with `lemma`/`def`/`noncomputable abbrev`/… because `premise._KEYWORDS`
  misses modifier combinations. `lemma MulAction.injective (g : α) : …` shows the premise's real name,
  which is the one thing slot-name randomisation exists to hide. This is GAP-M2-033's slot-side twin;
  the gap is filed for targets only.
- **Truncation at Lp:** 77,192 slot occurrences (1.02%) hit the 248-token rest cap, in 51,230 rows
  (7.35%).
