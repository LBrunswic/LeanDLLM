# Graph tokenization and lossy graph embedding — the literature behind a depth-*k* signature

**2026-08-17, node1. Report-only.** Nothing here moves a gate, nothing is adopted, and
`git diff config/gates.toml` over the commit carrying it is empty. No `[m]` figure is altered; every
SCMD number below is quoted from a fixture already in the tree.

**Companion to `doc/signature-tokenization.md`**, which asks the question empirically and cites
nothing. This is the reading: 46 archived references (`references/INDEX.md` **Tier I**, five lanes),
what they say the shipped encoding *is*, a ranked menu of nine alternatives priced on the axes this
project already measures, and what the literature does and does not answer about the five things
that document leaves open.

**The framing, in one line.** A typed lambda-term is a labelled graph — not by analogy:
`blaauwbroek2024hashingcontext` proves that context-sensitive α-equivalence on λ-terms *coincides
exactly with bisimulation* when the terms are read as graphs. That theorem is what licenses
importing fifty years of term indexing and a decade of graph representation learning into a question
about Lean premise slots, and without it the transfer would be hand-waving.

---

## 0. What this establishes, and what it does not

**Establishes.** (a) The depth-*k* idea has three established forms and SCMD ships the weakest of
them. (b) `star`, at 65.305% of every key path, is a *choice* with a measured cost in the nearest
comparable setting and a known cheap repair. (c) The two literatures that should answer this
question do not cite each other, and neither contains a formal-mathematics entry — `signature_tokens.py`
appears to be the only measurement anywhere of what a depth-*k* structural code of a dependent-type
premise costs in tokens. (d) There are at least four alternative encodings that can be measured with
the instruments already in the tree, and three more that cannot.

**Does not establish.** No candidate below is recommended for adoption; the choice is the
maintainer's, per `doc/techreport/`'s framing rule. No number from the literature is transferred to
SCMD — every entry's note names its scale and what does not carry. Nothing here discharges
GAP-M2-002, which still owes a `k1`/`b` re-decision against verified pass@1, and nothing here
touches GAP-M2-020 (the retrieval tier ranking with a name the model cannot see).

**The one thing that would make this review wrong.** If a depth-*k* structural code of a Lean
premise turned out to carry no signal the rendered type does not already carry, the whole tier would
be a literature review of an irrelevance. `doc/signature-tokenization.md` §5 is the evidence against
that: in the model's own view — rest-only slots, which is what corpus_v2 actually carries — adding
depth-8 keys moves mean-rank-of-true-deps from **12944.88 to 11157.20** and recall@10 from 0.1459 to
0.2020. That is a large minority of what deleting the real name cost, recovered by structure alone.
It is not nothing, and it is not the name.

---

## 1. The five lanes, and why there are two literatures rather than one

| lane | n | what it knows | what it does not |
|---|---|---|---|
| **I.1** ATP/ITP term features and term indexing | 10 | what a term's features *are*, engineered by people who ran provers on Mizar and Flyspeck for a decade | nothing about token budgets or sequence models; its consumers are linear classifiers, GBDTs and tries |
| **I.2** neural formula-graph representations in ITP | 9 | how to build a faithful, name-invariant graph of a formula, and what representation choices cost | it produces *vectors*. Not one entry serialises a term into tokens |
| **I.3** graph tokenization for language models | 10 | how to compress structure into a handful of discrete tokens an LM consumes | it has never seen a term. Its graphs are citation networks, molecules and product catalogues |
| **I.4** lossy graph embedding and what depth-*k* cannot see | 10 | the formal parent of depth-*k* encoding, and the bounds on it | its blind spots are all *cyclic* and term DAGs are acyclic; nobody has checked whether the bounds bite here |
| **I.5** structure into a transformer, and α-equivalence | 7 | where a structural signal can enter a model, and the canonical identity on λ-terms | the tree-position and subterm-sharing constructions are mutually incompatible as stated |

**The gap is the finding.** Lane I.1/I.2 and lane I.3 do not cite each other. The theorem-proving
survey (`li2024dltpsurvey`) traces the structural line through FormulaNet, Olšák and Paliwal and
contains **no tokenization work at all**; the discrete-tokenization survey
(`li2025discretetokensurvey`) catalogues eight VQ variants across vision, audio, video and
recommendation and contains **no formal-mathematics entry**. SCMD needs both halves: the first knows
what a premise's features are, the second knows how to fit them in 45.094 free positions.

---

## 2. What SCMD already ships, in the literature's own vocabulary

`signature_keys.py:75-108` runs `withReducible <| forallMetaTelescopeReducing ci.type`, takes
`mkPath` of the conclusion, and renders the `DiscrTree.Key` constructors compactly. Four names for
that object, none of them new:

- **It is path indexing.** `schulz2012fingerprint` places discrimination trees, path indexing and
  fingerprint indexing in one family, citing Graf's *Term Indexing* (LNAI 1053, 1995). Lean's
  `DiscrTree` is a member; SCMD's C0 is a fifty-year-old encoding, and saying so is not a criticism
  — it is what makes the rest of this tier applicable.
- **It was built as a unification pre-filter.** Over-approximation is free in a prover because real
  unification runs afterwards. **SCMD has no second stage.** The same over-approximation is genuine
  ambiguity here, and §3b's own measurement is what that looks like: the conclusion query returns a
  mean of 1,359 candidates and *no target in 466* gets a `BASE`-sized set.
- **It is a linearisation, and the literature's depth-*k* objects are not.** ENIGMA's are a
  **multiset of top-down term-tree walks of length 3** (`jakubuv2017enigma`); WL's are a **height-*i*
  subtree pattern per node** (`shervashidze2011wl`, §2.2: *"the compressed labels li (v) correspond
  to subtree patterns of height i rooted at v"*). `narayanan2017graph2vec` states the distinction
  that matters: a *d*-hop neighbourhood is everything reachable in *d* hops, and a *d*-prefix of a
  linearised path is one branch. **`signature_tokens.json`'s ladder measures the prefix.** The doc's
  own defence — that a trie descends from the root so the first *N* keys are its top *N* levels — is
  true of the *trie*, and it is exactly why the trie over-retrieves.
- **Its consumer is a bag, and so is most of this literature's.** `jakubuv2017enigma`'s features go
  into a vector "whose i-th member specifies how often the i-th feature appears"; `shervashidze2011wl`
  compares label histograms; `ivanov2018anonymouswalk`'s guarantee is about a *distribution* of
  walks. So the bag is not an SCMD shortcut. What the bag costs is a separate question, answered in
  §4.1.

**And `star` is the majority of it.** 0.65305 of emitted keys, against const 0.30234, proj 0.01636,
other 0.01096, lit 0.00981, arrow 0.00745, fvar 3.3e-05. Three entries speak to that directly:

> "The normalization of variable names is an interesting topic. It is good if the premise selectors can notice some similarity between two terms with variables," … "On the other hand, total normalization to just one generic variable name removes also the information that the variables in a particular subterm were (not) equal." — `kaliszyk2012flyspeck` §5

`ivanov2018anonymouswalk` gives the repair: record a walk's *pattern of first occurrences* rather
than deleting identity, and the distribution "is sufficient for reconstruction of a subgraph induced
by all vertices within a fixed distance". Name-free **and** co-reference-preserving.
`xu2018gin` says why it matters formally — a `star` key is the maximally non-injective label, and
non-injective aggregation puts an encoding strictly *below* the 1-WL bound rather than at it.

---

## 3. The candidate menu

**Axes.** The first three have instruments in the tree and are quoted from committed fixtures; the
last three are judgement calls with their grounds named.

| axis | instrument | the number to beat |
|---|---|---|
| **T** token cost | `tools/measure/signature_tokens.py` | `depth8` 14.50 mean, 0.9646 fits-free citation-weighted |
| **R** retrieval gain, model view | `tools/measure/signature_ranking.py` | `hybrid_rest_d8` 11157.20 mean rank vs `lexical_rest` 12944.88 |
| **P** packing cost | `tools/measure/slot_buckets.py` | 9 tok → 1.7214× against 1.9535× at 0 tok on the best ladder |
| **N** name-invariance | — (I.1/I.2) | slot names randomised since 2026-08-01; const keys are 30.234% of the path |
| **I** `[S9]` invariance risk | `make s9-measure` | `main_perm_rel_err_fp32` headroom 4.93e-07 against 1e-5 |
| **B** blast radius | — | what has to change: a renderer, a Lean pass, an artifact, or `encoder.py` |

**Ranked by cost-to-first-measurement**, which is the only ordering this review is entitled to
impose. Nothing below is a recommendation.

### C0 · shipped baseline — depth-truncated `DiscrTree` conclusion key path
Literature name: path indexing (I.1). **Measured on every axis.** Its two known weaknesses are that
it is a linearisation rather than a neighbourhood (§2) and that its `star` majority is the deleting
kind of anonymisation. Everything below is measured against it.

### C1 · arity-anonymised keys — replace `Name/arity` with an arity-only symbol
**Source:** `jakubuv2020enigmaanon` §3 — symbols of arity *n* map to one abstract name, so two
statements differing by a consistent renaming get *identical* vectors by construction.
**T** shorter (one token per const instead of a name), **N** maximal, **B** a rendering change in
`signature_keys.py`'s `Key` printer plus a re-run of two existing sweeps. **No Lean pass, no new
artifact.**
**The catch, and it is measured:** `paliwal2019graphrepr` finds variable blinding costs **12.6
points** of proofs closed. That is a different node class (variables, not constants) — see
`references/DISCREPANCIES.md` **I-1** — but the direction is a warning, and `jakubuv2020enigmaanon`
itself says features merge and compensates with statistics. Against SCMD's 40%-`Eq/3` head census,
arity-only will merge aggressively.
**Verdict: the cheapest decision-relevant experiment on the menu, and the outcome is informative
either way**, because randomised names are already committed.

### C2 · term-walk multisets — ENIGMA's vertical features, plus horizontal cuts
**Source:** `jakubuv2017enigma` §3.2, `chvalovsky2019enigmang` §3.1 (*"Vertical Features are
(top-down-)oriented term-tree walks of length 3"*; *"Horizontal Features are horizontal cuts of a
term tree"*).
**T** unmeasured; a multiset of triples over a mean-31.535-key path is plausibly larger than the path
itself, so this is the one candidate that may not fit the free budget. **R** unmeasured. **N**
unchanged from C0. **B** a transformation of the existing key array — the path already carries arity,
so the branching can be reconstructed without a new Lean pass, *if* `mkPath`'s flattening is
invertible enough to recover parent-child structure. **That invertibility is the thing to check
first, and nothing in the tree answers it.**
**Why it matters:** this is the closest published prior art to "a depth-*k* tokenization of a term",
and SCMD is not doing it. `crouse2019subgraphpooling` and `wang2017deepgraph`'s treelets are the
neural votes for the same shape.

### C3 · WL-*k* relabelling of the `Expr` DAG
**Source:** `shervashidze2011wl` (the construction, `O(hm)`), `narayanan2017graph2vec` (labels as
*words*), `yang2023vqgraph` (the learned variant).
**T** controllable by construction. **R** unmeasured. **N** depends on the initial labelling. **B**
**a new Lean pass** — the `Expr` DAG has to be exported, which `signature_keys.py` deliberately
avoids by consuming `mkPath`'s output at 1,285.8 premises/s with no elaboration. That is the real
cost line and it should be stated rather than elided.
**Two bounds to carry:** `xu2018gin`/`morris2018wlneural` cap it at 1-WL, and
`narayanan2016subgraph2vec` names the arithmetic obstacle — **diagonal dominance**, the feature space
growing faster than sharing. `ms16k` is 16,384 tokens *total*; a depth-3 WL vocabulary over 100,853
premises is plausibly larger, and hashing it down (`morris2016hashkernels`, `jakubuv2019mizar`) buys
the width back at the price of collisions that nothing downstream can undo.

### C4 · encode the telescope, not just the conclusion
**Source:** `nagashima2018pamper` (108 hand-written assertions as a whole representation),
`schulz2013fvindexing` (feature-vector indexing over the clause), `kaliszyk2012flyspeck` (types kept,
recursively).
**T** cheap in the `head_sockets` style (8.93 tokens today carries head + binder kinds; adding
telescope *head symbols* is a bounded extension). **R** unmeasured but §3b gives the prior: the
telescope query beat the conclusion query on gold-in-match, 0.1214 against 0.0703, **as predicted
before the run**. **N** unchanged. **B** none — `signature_keys.py:87-88` already computes
`mkPath` per binder type and records only the *length*.
**This is the cheapest unexploited signal SCMD has measured.** `n_tele_keys` mean 54.91,
`n_binders` mean 6.96 over a census of 316,131 implicit / **263,696 instImplicit** / 186,308
explicit / 691 strictImplicit binders, and Lean's own `#discr_tree_key` discards hypotheses
entirely — so anything binder-side is signal no `DiscrTree` consumer has ever had. It is also the
channel that most directly compensates for randomised names, which is what
`references/DISCREPANCIES.md` **I-1** concludes.

### C5 · sharing-aware / DAG codes
**Source:** `paliwal2019graphrepr` (**subexpression sharing is the best representation at every hop
count ≥ 4** — 49.95% proofs closed at 12 hops against AST's 45.67%), `blaauwbroek2024tacticianweb`
(*"Two terms are equal if and only if their graph encodings are equal (bisimilar)"*),
`blaauwbroek2024hashingcontext` (`O(n log n)` canonical hash, same hash iff equivalent).
**T** unmeasured; sharing *shortens* by construction, which bears directly on `star` at 65.305%.
**B** a Lean pass plus a hash implementation over Lean's constructor set — the bisimulation theorem
is proved for Coq terms and Lean's `Expr` adds `mdata`, `letE`, metavariables and universe levels.
**Two warnings.** First, `paliwal2019graphrepr`'s *leaf sharing* arm compresses 40% and lands
**below the zero-hop baseline** at every hop count: a structurally sensible compression can be
strictly worse than doing nothing. Second, an iff-hash is the *lossless* end of the axis and gives
no similarity gradient at all; its use here is as the sharing primitive *inside* a depth-*k* code,
not as the code.

### C6 · learned discrete codes — RQ-VAE semantic IDs over a structural embedding
**Source:** `rajput2023tiger` (a tuple of codewords), `wang2024gqt` (**tokenizer training decoupled
from model training**, residual quantization giving hierarchical codes), `luo2024nodeids` (6–15
dimensions of int4, one code per neighbourhood radius), `yang2023vqgraph` (codes over local
substructure), `ju2025semanticidhandbook` (the ablations and the reproducibility warning).
**T** the only candidate that comfortably fits a 4–8 token budget at high fidelity. **B** the
largest: a trained artifact to pin, version and re-derive, in a project where `tokenizer_id` is the
sha256 of committed bytes precisely because retraining is not bit-reproducible across library
versions.
**Its own literature's warnings, in order of severity.** (1) `zhang2026graphtokeneval` measures six
graph-token LLMs whose tokens are present, attended to across layers, and **not used** — which is
GAP-RUNS-016 arriving from outside, and the reason any C6 build needs a gold-control from step 1.
(2) `li2025discretetokensurvey` names codebook collapse as the first failure mode, and a
100,853-premise universe quantised into a few hundred codes has an obvious collapse risk. (3)
`ju2025semanticidhandbook` exists because re-implementation in this area is hard and open-source
implementations are scarce: C6 is a research project, not an adopted recipe.
**And one structural constraint.** `perozzi2024graphtoken`'s soft tokens are available to the
*encoder* only. SCMD's decoder emits discrete tokens and selects premises by *pointing at a slot*
(`vinyals2015pointer`, §5.3), where TIGER *generates* the identifier — R9's pointer/vocab logit
competition is the register entry that says those two should not be naively combined.

### C7 · fixed-width fingerprints
**Source:** `schulz2012fingerprint` (*"short, constant length vectors of samples of term positions"*),
`schulz2013fvindexing` (the feature list as the tuning surface).
**T** fixed by construction, which is what `ShardGeometry.lp`'s scalar-with-`assert_current()` shape
wants and what a depth ladder cannot give. **B** a sampling-position design over dependent-type
`Expr`s, which the papers do not supply for this logic.
**Why it is on the menu at all:** §4's bucketing prize (1.9535× at a mean width of 32.95) was
measured and dropped, partly because a flat 5% margin overflows 52.5% of pools. A fixed-width code
makes the capacity question disappear rather than solving it.

### C8 · depth-tagged atoms, and where the tag should live
**Source:** `shiv2019treepe` (put the tree position in the *positional encoding*),
`dufter2021positioninfo` (the three injection points: position embeddings, attention manipulation,
input preprocessing).
`sig_terms_factory` already emits each atom twice, bare and depth-prefixed (`3:Eq/3`), spending
vocabulary and length to encode a number. **B** for the positional-encoding version: `encoder.py`,
and therefore `[S9]`'s invariance suite (headroom 4.93e-07 against 1e-5) and P5's bitwise resume.
Materially larger than any encoding-only candidate.
**And a real incompatibility, unresolved in the literature:** tree positions presume a unique root
path per node, and subexpression sharing (C5) gives a node several parents. You can have tree
positions or you can have sharing; nobody has published both.

### Summary table

| | T (tokens) | R (rank) | N (name-free) | B (blast radius) | measurable today? |
|---|---|---|---|---|---|
| **C0** shipped | 14.50 @ d8 | 11157.20 | partial (`star` only) | — | ✓ measured |
| **C1** arity-anonymised | ↓ likely | ? | **full** | renderer | ✓ **one flag + two sweeps** |
| **C2** term walks | ↑ risk | ? | as C0 | key-array transform | ✓ *if* `mkPath` is invertible |
| **C3** WL-*k* over the DAG | tunable | ? | init-dependent | **new Lean pass** | ✗ |
| **C4** telescope keys | +small | ? (prior: 0.1214 vs 0.0703) | as C0 | **none — already computed** | ✓ **cheapest signal** |
| **C5** sharing / DAG codes | ↓ likely | ? | full | Lean pass + hash | ✗ |
| **C6** learned codes | **4–8** | ? | full | **trained artifact** | ✗ |
| **C7** fixed-width fingerprint | fixed | ? | design-dependent | sampling design | ✗ |
| **C8** depth tags in the PE | 0 | ? | as C0 | `encoder.py` + `[S9]` | ✗ |

**Two candidates are one command and one flag from a number: C1 and C4.** Both re-use
`signature_keys.py`'s existing extraction and both feed the existing `signature_ranking.py` harness,
whose control reproduces the committed 8698.15 / −21.8217 to the digit. Neither needs Lean, a GPU,
or a new artifact.

---

## 4. What the literature says about the five open questions

### 4.1 "The load-bearing caveat" — is a bag of terms the right consumer?

`doc/signature-tokenization.md:197` flags that what was measured is DiscrTree keys **as a bag of
BM25 terms**, so reading (1) is evidence about *this encoding* and not about typed premise retrieval
in general. The literature answers in three parts and they do not agree.

**The bag is the field's default, not a shortcut.** ENIGMA counts feature occurrences into a vector;
the WL subtree kernel compares label histograms; anonymous-walk embeddings' reconstruction guarantee
is about a *distribution*. Three independent lines converge on bagging structural atoms.

**But the bag is also where the brittleness lives**, and `morris2021wlsurvey` names it precisely:

> "limitation, in particular of the most efficient graph kernels, is that their feature vector representation corresponds to enumerating particular classes of subgraphs, and kernel computation corresponds to finding exactly matching pairs of these subgraphs in two graphs"

Exact match, no partial credit for a near miss. That predicts exactly the shape SCMD measured: the
signature-alone arm is **36946.38** in the model view (28,231.34 in the full view, 3.2× worse than
lexical) while the *hybrid* improves monotonically with depth. A bag of rare structural atoms scored
by term overlap is brittle in the way this sentence describes.

**And the two consumers are different.** `narayanan2016subgraph2vec` diagnoses the same brittleness
as *diagonal dominance* and its remedy is a learned embedding in which co-occurring substructures
sit near each other. SCMD has two consumers: `scmd/data/bm25.py`, where distractors are drawn and
exact match genuinely binds, and the *encoder*, where a learned embedding table can place near-miss
atoms together. **`signature_ranking.py` measures only the first.** Reading its 3.2× as a verdict on
typed retrieval conflates them, which is what the doc's caveat already says and what this tier now
explains.

**The instrument the literature offers instead: `purgal2021study`'s decoder probe** — train a small
decoder off the representation and measure what it recovers (they use top symbol and subtree
embeddings). For SCMD that is: from the depth-8 code alone, recover `head` and `n_binders` over the
110,180-premise fixture, and report the rate. No Lean, no GPU-days, and it answers "what does depth-8
throw away" directly rather than through BM25.

### 4.2 The per-bucket σ capacity rule

Two answers, neither of them the flat-percentage margin that overflows 52.5% of pools.
**`schulz2012fingerprint`**: make the width *fixed* by sampling a pre-chosen list of term positions,
so capacity is not a variable. **`wang2024gqt`**: make the code *residual*, so truncating it degrades
gracefully — where truncating a key path amputates a subtree, dropping the last RVQ code drops the
finest refinement. `luo2024nodeids` is the third shape: one code per neighbourhood radius, so the
consumer chooses its own depth.

`fatemi2023talklikeagraph` adds the reason a single width was always going to be uncomfortable:
performance depends on the encoding, the task, **and the structure of the object being encoded**.
SCMD's premise universe has p50 18 keys and p99 234 — one depth for all premises is exactly the
assumption that finding warns against, and `slot_buckets.py` independently reinvented the relaxation.

### 4.3 Does a signature channel survive `[S9]`'s invariance suite?

The literature does not answer this — it is a property of `scmd/model/encoder.py`, not of an
encoding — but it does say the property is *the right one to demand*. `olsak2019property` §2 is
explicit that its network is invariant under reordering of literals and of clauses, alongside
renaming; permutation invariance over a presented set is a first-class design requirement in this
lane, not an SCMD peculiarity.

What the literature *does* flag is a hazard the doc has already found from the other side.
`encoder.py:182` pools the whole slot with `masked_mean`, and that pooled vector is the pointer
head's only key — so signature tokens enter the pointer key with **no code diff**. `xu2018gin`'s
result is that mean-pooling is a non-injective multiset aggregation: adding structural atoms to a
mean-pooled key changes what the pointer can distinguish, in a direction nothing has measured.
`make s9-measure` and the pointer-mass band are the instruments; both are owed either way.

### 4.4 No manifest representation for a bucketed geometry

Unchanged by the literature — `ShardGeometry.lp` is a scalar with `assert_current()` and
`mem_len = lt + k_max·lp` is scalar everywhere. What the literature contributes is that the two
candidates which *avoid* the problem (C7's fixed width, C6/`wang2024gqt`'s residual codes) are the
same two that need the most new machinery, so this is a real trade rather than an oversight.

### 4.5 GAP-M2-002's re-decision against verified pass@1

**Untouched, and this review does not discharge it.** What the tier adds is context that makes the
gap's shape legible rather than anomalous. `blaauwbroek2024lgarsurvey` records that the
premise-selection line went symbol overlap → normalised subterms → term walks → term graphs, with
TF-IDF weighting as what made the string-feature era work — BM25 is its saturating successor. So a
typed signal is the field's own answer to precisely the condition GAP-M2-002 records (a *negative*
gold↔hard gap: hard negatives lexically closer to the target than the gold premises are). And the
interior `k1` optima that appear only in the typed arms — 6.0 at `signature_d4`, 10.0 at
`signature_d8`, against the boundary 20.0 everywhere else — are the first evidence that
term-frequency saturation behaves differently on structural atoms than on Lean source tokens. Both
are report-only. `k1=20, b=1.0` is untouched.

---

## 5. Four findings that bind on work already in the tree

1. **The shipped depth-*k* encoding is a path prefix, and the literature's depth-*k* objects are
   neighbourhoods.** C2 and C3 are the two established alternatives, and C2 may be reachable from the
   key array already in hand.
2. **`star` is a choice.** 65.305% of the path is the *deleting* kind of anonymisation;
   `ivanov2018anonymouswalk` gives the non-deleting kind, and renumbering stars by first occurrence
   is a rendering change with no new pass.
3. **Anonymisation's price is 12.6 points in the nearest measured setting, and SCMD has already paid
   it.** `paliwal2019graphrepr` against four entries recommending name-invariance — reconciled in
   `references/DISCREPANCIES.md` **I-1** (different node classes, different mechanisms, different
   information sources). The consequence is that the telescope (C4) is worth more here than it would
   be in a named setting.
4. **A channel the model routes around costs tokens and buys nothing.**
   `zhang2026graphtokeneval` measures exactly that failure in six systems; SCMD has lived it once
   (GAP-RUNS-016: 263,800 steps with `ptr_frac_gold = 0.0` in the store, unread). Any signature
   channel needs a pre-registered gold-control from step 1.

---

## 6. What is NOT claimed

- **No candidate is recommended and none is adopted.** `config/gates.toml` is unchanged; no
  `required_measurement` names a signature key; no stage owns this work. `doc/signature-tokenization.md`
  remains report-only and its own conclusion — *"nothing is adopted and the `fix` above is
  undischarged"* — stands.
- **No number from Tier I is transferred to SCMD.** Every figure quoted from a reference is quoted
  with its setting: first-order clausal logic in saturation provers, Coq under Tactician, frozen
  billion-parameter LLMs on synthetic graph QA, molecule and social-network classification. SCMD is a
  47M/145M encoder-decoder masked-diffusion prover over dependent type theory, ~100 epochs over 21.2M
  tokens. Nothing here is a number for it.
- **The C2 invertibility question is open and load-bearing.** Whether ENIGMA-style walk multisets can
  be recovered from `mkPath`'s flattened key array — rather than requiring a fresh `Expr` traversal —
  decides whether C2 is a cheap experiment or a Lean pass. Nothing in this repo answers it.
- **Whether 1-WL's bound bites on term DAGs is unmeasured everywhere.** The known blind spots are
  cyclic and term DAGs are acyclic with sharing. It is a cheap check (hash each premise's depth-*k*
  refinement, count collisions over the 100,853-premise universe) and it is nobody's published
  result, including this project's.
- **The scaling prediction in `doc/signature-tokenization.md`'s "What is owed" is untouched by this
  review** — that the lexical arm degrades across library boundaries and the typed arm does not. It
  is blocked on the v3 deps phase, and this tier neither supports nor undermines it.

---

## Provenance

46 references, `references/INDEX.md` Tier I, added 2026-08-17. 42 fetched from arXiv (HTTP 200,
`application/pdf`, title page checked with `pdftotext -f 1 -l 1` against the expected title before
any note was written); 4 are NO_PDF classics fetched from JMLR, the NeurIPS proceedings and the
author's own index at eprover.org, hand-checked once with the same fragment extractor the test uses.
Every quote in every note reproduces from the archived bytes under
`tests/unit/test_refs_quotes.py`. One disagreement is recorded as `references/DISCREPANCIES.md`
**I-1**; four rows were added to `references/SOLUTIONS.md`, three of them in the
"searched, and nothing exists" section.
