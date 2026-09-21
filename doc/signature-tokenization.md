# Is a theorem's signature tokenizable?

**2026-08-17, node1.** Report-only. Nothing here moves a gate, and `git diff config/gates.toml` over
the commit carrying it is empty.

**Evidence:** `tests/fixtures/signature_{keys,tokens,ranking,ranking_modelview,match}.json` and
`slot_buckets.json`, pinned by `tests/unit/test_measure_signature_{keys,ranking,modelview,match}.py`.
Producers: `tools/measure/signature_{keys,tokens,ranking,match}.py` and `slot_buckets.py`, all four
with `make` targets. The Lean facts are probes
`E-discr-tree-key-is-conclusion-only`, `E-discr-tree-key-is-mostly-wildcard`,
`E-discr-tree-key-drops-universes-but-the-rendering-shows-them`, explained in
`references/lean/notes/signature-keys.md`.

---

## The question

A theorem is a typed block `A_1..A_p → B`. Assembling a proof is choosing which block, oriented how,
plugged where; tactics either recognise that the construction is done or rotate a block to fit.
That framing becomes a computation only if a block's **signature** is representable. So: is it
tokenizable, what does it cost, and does a typed representation actually rank premises better than
the lexical one we ship?

Lean answered the first part before the question was asked, and this repo had never used the answer:
`DiscrTree` appears in the tree only as incidental mathlib names in
`tests/fixtures/lean_names_sample.txt`.

---

## 1. Yes — and the alphabet has seven symbols

`Lean/Meta/DiscrTree/Types.lean:16-24`:

```
star | other | lit ℓ | fvar id arity | const name arity | arrow | proj struct idx arity
```

`mkPath` flattens any `Expr` into a flat `Array Key` over it, and `simp`, `exact?`, `apply?` and
`aesop` all index on that. The file's own first word is **"(Imperfect)"**: it over-approximates the
candidate set deliberately, and real unification runs on what survives. Cheap tokenized filter,
expensive exact check — structurally the same architecture SCMD already has, model proposing and
`verify.py` deciding.

### It indexes the conclusion and discards every hypothesis

`#discr_tree_key mul_le_mul`, on a lemma with **14 binders**:

```
@LE.le _ _ (@HMul.hMul _ _ _ _ _ _) (@HMul.hMul _ _ _ _ _ _)
```

Not one binder appears. `mkKey` runs `forallMetaTelescopeReducing` first, turning every hypothesis
into a metavariable, then paths the result type only. That is the right design for *which lemma's
output fits this hole* and the wrong shape for *which inputs does this block need* — so the
extraction here paths each binder's type as well, which the telescope has already materialised.

### Three findings that correct the Lego framing

**`q = 1` always.** Lean has one conclusion; multi-output is encoded through `∧`, `∃` or a
structure. The plug side is a single head symbol and the socket side is a telescope whose later
sockets' types mention earlier sockets' variables. Blocks are schemas, not interchangeable bricks.

**Two thirds of a key path is `star` — 0.6531 measured over 110,180 premises**, against 0.3023
`const`. The mechanism is `ignoreArg`: instance-implicit arguments are wildcards because they are
"morally canonical", proofs are wildcards by proof irrelevance.

**Three quarters of a theorem's sockets fill themselves.** Over 766,826 binders: implicit 316,131,
instImplicit 263,696, explicit **186,308 — 24.3%**, strictImplicit 691. The mean theorem has 6.96
binders and only ~1.7 of them are things a caller chooses. The combinatorial problem is materially
smaller than the arity suggests, and the key path says so structurally.

### And the rendering is not the representation

`keysAsPattern` reconstructs each `.const` through `mkConstWithLevelParams`, so it prints universe
parameters the key sequence does not carry:

| | |
|---|---|
| raw keys | `const Eq 3 · const Nat 0 · const List.length 2 · star · const HAppend.hAppend 6 · …` |
| `keysAsPattern` | `Eq.{u_1} Nat (List.length.{u_1} _ (HAppend.hAppend.{u, v, w} …))` |

`Main.lean`'s header is explicit — *"Universe levels are ignored"*. So the toolchain's own pattern
string is both longer and **unfaithful**, and anything serialising keys should build from the `Key`
constructors. That universe-blindness is also the representation's honest limit as a *fit*
predicate, and it is the wall GAP-M2-008 measured from the other side: two blocks with identical
key paths can still fail to compose, because a universe parameter is rigid inside its own
declaration (0.6633 of gold proofs fail on that class).

### Extraction is nearly free

**110,180 of 110,181 cited premises in 85.7 s, one REPL session, 1,285.8/s.** The two failures are
`[anonymous]` and one declaration whose name is not a writable identifier. `#discr_tree_key`'s
`getType` is a plain `getConstInfo` lookup — no elaboration, no per-declaration context chain — so
this sits in `premise_axioms.py`'s cost class (110,181 names / 102 s), not the hypo bank's
(49.4 min × 20 workers).

Paths are longer than the toolchain's own `initCapacity = 8` suggests: conclusion **mean 31.54,
p50 18, p90 66, p99 234, max 2,649**; telescope p50 36, p90 111. The distribution is skewed rather
than shifted, which is why every encoding below is a depth-limited prefix.

---

## 2. What it costs in tokens — and the question is the wrong way round

The instinct is that extra tokens cost extra. Here they mostly do not, and the reason is measured.

A premise slot's rest is capped at `Lp − NAME_LP = 72`. Over 100,852 premises the rest averages
29.33 tokens, leaving **45.09 free positions per slot**. And `references/gpu/notes/packing.md`
measured the cross-attention mask's sparsity at **0.0000** — 20–60 real tokens in an 80-position
slot means no 128-wide key block is ever empty, so FlexAttention computes every block regardless of
`premise_len`.

**A signature that fits in existing pad therefore changes no shape and adds no FLOPs.** It converts
waste into signal. So the number to report is a *fit fraction*, not a mean:

| encoding | mean tokens | fits free | fits free (citation-weighted) |
|---|---|---|---|
| `head_sockets` (head + binder kinds) | **8.93** | 0.9360 | **0.9689** |
| `depth8` (first 8 keys, compact) | **14.50** | 0.9261 | **0.9646** |
| `depth16` | 22.20 | 0.8707 | 0.9335 |
| `depth24` | 27.32 | 0.7877 | 0.8848 |
| `depth32` | 30.79 | 0.7188 | 0.8414 |
| `full` (whole conclusion path) | 35.18 | 0.6664 | 0.8040 |

**The answer: ~14.5 tokens buys a depth-8 DiscrTree key prefix, free for 96.5% of citation-weighted
slots.** The whole path does not fit — a third of premises would have to grow the slot.

Truncation is not a hack. A discrimination tree matches by descending from the root, so the first
*N* keys **are** its top *N* levels; a depth-limited prefix is what the data structure itself uses
at every internal node. (For reference, the toolchain's own `keysAsPattern` rendering costs ~2.50
tokens per key against the compact form's ~1.67, and carries universe parameters that are not part
of the key — so it is the wrong serialisation on both counts.)

---

## 3. Does it rank better than BM25?

See `signature_ranking.json`. The setup exists because GAP-M2-002 records something a typed signal
is the natural answer to: **the gold↔hard-negative gap is negative** (−21.8217; gold 32.6674 against
54.4892 for the top-16 hard negatives over 1,920 targets). The hard negatives are *lexically closer*
to the target than the gold premises are.

The comparison is attributable because only the document representation changes: `Bm25Index` now
takes a `terms` callable, the query side routes through `index.terms_fn`, and `sweep`,
`discriminability`, `score_all` and `ranks_of` — including the pessimistic tie policy — run
unmodified. Same estimator, same population, same 50-cell grid. The `lexical` arm is the control and
must reproduce the committed 8,698.15 and −21.8217, or nothing else is comparable.

The objective was pre-registered in the script's docstring before the run (WR-20): primary is
mean-rank-of-true-deps; recall@10/@64 and the gap are report-only; three arms — lexical, signature,
hybrid — all declared in advance, the hybrid precisely because a hybrid that wins is the likeliest
outcome and the least useful one to discover afterwards.

The control reproduced **8698.15 and −21.8217 to the digit**.

| arm | mean rank | recall@10 | recall@64 | gap | argmin `k1` |
|---|---|---|---|---|---|
| lexical (control) | 8698.15 | 0.2356 | 0.4095 | −21.82 | 20.0 |
| signature d4 | 43520.47 | 0.0664 | 0.1503 | −12.19 | **6.0** |
| signature d8 | 36946.38 | 0.1123 | 0.2115 | −15.94 | **10.0** |
| signature d16 | 32303.91 | 0.1342 | 0.2480 | −20.93 | 20.0 |
| signature d32 | 29245.70 | 0.1422 | 0.2597 | −25.14 | 20.0 |
| signature full | 28231.34 | 0.1466 | 0.2662 | −27.08 | 20.0 |
| hybrid d4 | 8598.09 | 0.2433 | 0.4130 | −27.95 | 20.0 |
| hybrid d8 | 8270.93 | 0.2468 | 0.4165 | −29.08 | 20.0 |
| hybrid d16 | 8122.58 | 0.2454 | 0.4285 | −30.67 | 20.0 |
| hybrid d32 | 7808.47 | 0.2496 | 0.4306 | −32.22 | 20.0 |
| **hybrid full** | **7532.51** | **0.2511** | **0.4320** | **−32.87** | 20.0 |

**Four readings, in descending order of how much they should change anyone's mind.**

**(1) The typed representation alone is a much worse retriever — 3.2× worse at best.** That is not
surprising once the census is in hand: 65.3% of every path is `star` (dropped as a stopword), and
the conclusion head is `Eq/3` for 40% of the universe, so a typed document's highest-idf positions
are shared with tens of thousands of others. A key path identifies a *shape*, and shape alone is a
weak retrieval key.

**(2) The union beats lexical on every reported metric, monotonically in depth** — 8698.15 →
7532.51, a **13.4% reduction** in mean-rank-of-true-deps, with recall@10 and recall@64 moving the
same way. That last part matters more than the headline: GAP-M2-002's sharpest complaint is that
the pre-registered objective and the head of the ranking *disagree* for `k1`, and `retrieval-hard`
draws from the head. Here they agree, so this improvement does not have to be traded against the
tier's own draw.

**(3) The gap widens to −32.87, and that is the good direction.** A negative gap means the top-16
hard negatives outscore the gold premises — the tier is *not* filterable by the retriever's own
score, which is what §7.1 wants of it. The hybrid makes the tier harder in the sense that R2 cares
about.

**(4) GAP-M2-002's missing interior optimum is a property of the lexical representation, not of the
corpus.** The lexical arm reproduces the boundary argmin (`k1 = 20`), but `signature_d4` picks
`k1 = 6.0` and `signature_d8` picks `k1 = 10.0` — interior points of the same grid. The gap's
diagnosis ("Lean has no stopwords, so saturating a repeated symbol is wrong") is about term
statistics under a lexical view, and a typed view of the same corpus has term statistics that do
saturate. That narrows the gap rather than closing it.

**The caveat this round carried — and it is now DISCHARGED, in the same direction.** What §3
measured is DiscrTree keys as a *bag of BM25 terms*, and a `DiscrTree` is a prefix trie with
unification semantics, so the flattening discarded the structure that makes `exact?` work. Reading
(1) therefore bounded *that encoding* and was explicitly not evidence about typed premise retrieval.

§3b removes the hedge: the real trie, the real `getMatch`, the metric declared before the run.
**The conclusion survives.** A discrimination tree does narrow the universe by 74× — but zero of 466
scorable targets return a candidate set that fits `K_MAX = 64`, and on the telescope query it
reaches 12.1% of gold dependencies from 2,556 candidates where BM25 reaches 41.0% from 64. BM25's
*top ten alone* finds more gold than the trie's 1,359-candidate conclusion set.

So both encodings agree, and the honest framing follows from them: **the signature is a
complementary channel, never a replacement retriever.** That is the claim this project may make.

**It adopts nothing.** `_hard_lists`' cache key stays `target_text_v2`, the shipped `k1=20, b=1.0`
is untouched, and GAP-M2-002's re-decision against verified pass@1 remains owed. A 13.4% mean-rank
improvement is not a licence to re-pick the tier's parameterisation — that decision was
pre-registered against verified pass@1 and this is not that.

---

## 3b. The DiscrTree-native experiment — the trie itself, not a bag of its keys

`tools/measure/signature_match.py`. Build a real `DiscrTree Name` over all 100,853 premises
(8.5 s, 29.9 s end to end) and query it with `getMatch` — the same call `exact?` makes. Metric
declared before the run, because a trie returns a *set* and mean-rank does not apply: (a) the
fraction of a target's gold dependencies present in the candidate set, readable only against (b)
the size of that set.

| query | gold in match | macro | candidates (mean) | p50 | targets with ≤64 candidates |
|---|---|---|---|---|---|
| conclusion | 0.0703 | 0.1101 | 1,359 | 1,306 | **0 of 466** |
| telescope (∪ binder types) | 0.1214 | 0.1566 | 2,556 | 2,702 | **0 of 466** |
| *BM25 anchor* | *0.4095* | — | *64* | — | *all* |

The trie works as designed — a 74× narrowing of the universe on the conclusion query. But the
pre-registered like-for-like cell is **empty**: not one target in 466 returns a `BASE`-sized
candidate set. And where the comparison can be made at all, BM25 reaches 41.0% of gold from 64
candidates while the telescope query reaches 12.1% from 2,556. BM25's *top ten* finds more gold than
the trie's 1,359-candidate conclusion set.

The telescope query beats the conclusion query as predicted — `getMatch` on a conclusion asks
`exact?`'s question ("which single lemma closes this goal"), and a multi-step proof cites premises
that never match the final goal. Both were declared so the conclusion figure could not be reported
alone.

**One process note worth keeping.** At Lean's default 200,000 heartbeats — which are per *command*,
and this pass is one command — the `#eval` died at `whnf` after 193 of 500 targets and printed a
perfectly well-formed result for the prefix that ran, within a few points of the true figures.
Nothing in the output said it was partial. `set_option maxHeartbeats 0` is the fix; surfacing
`lean_errors` in the emitted record is the detector; and `test_the_pass_ran_to_completion` is why a
future truncated run is a red test rather than a plausible number.

## 4. Heterogeneous premise slots — MEASURED, THEN DROPPED

**Withdrawn 2026-08-17 by maintainer decision**: a 1.5–1.95× projection that needs a capacity rule
it does not have, perturbs §7.1's uniform-permutation requirement, and buys a constant factor rather
than a capability. The measurement stays because it is evidence — the leakage test below is a fact
about the corpus whoever revisits packing will need — but nothing is built on it and the fragility
register should read it as closed rather than pending.

The same 45 free positions, spent the other way. `packing.md` prices removing the pad at a measured
**1.866×** and names its one unpriced risk: `torch.compile` contributes 1.19× *because* every shape
is static, and real packing makes the batch's total length vary per step.

**Bucketing dodges that risk**, and the design point is where you bucket. `encoder.py:169` already
folds K into the batch — the reshape is `(B·K, Lp)` — so a micro-batch pools 32 × 64 = **2,048
slots**. Per-bucket counts concentrate far more tightly there than per example, which is what would
let capacities be fixed, and fixed capacities keep every shape static with one compiled variant per
width.

### The leakage test comes first, because it can kill the idea

`assemble.py:7-9` records §7.1 calling a uniform slot permutation **mandatory** — *"else the pointer
head learns position priors"* — and `gold_slot_histogram` tests it by chi-square at 1e-9. Grouping
slots by length puts gold premises non-uniformly over positions whenever gold and distractor lengths
differ.

They differ. Gold slots average **23.39** tokens (reproducing `corpus_shape`'s committed figure
through an independent path) against the distractor universe's **26.91**; Cohen's *d* = **−0.2185**,
and gold is **enriched 1.197×** in the shortest bucket of a 24/40/56/80 ladder, depleted 0.71–0.79×
in the rest. Small, but not zero: bucket membership carries real information about which slot holds
the answer. This is GAP-M2-003's suffix tell in a new costume, and the project has paid for that
shape once already.

Note what the model does *not* object to: S9's invariance (`perm_rel_err_fp64` 2.5e-16 against
1e-12) holds under any permutation and no encoder layer sees across slots, so a length-derived slot
*order* violates nothing there. The hazard is entirely on the data side.

### The prize, and the capacity rule that does not work yet

| ladder | mean width | projected speedup | pool overflow @5% margin | @10% |
|---|---|---|---|---|
| 80 (shipped) | 80.00 | 1.000× | 0.000 | 0.000 |
| 40/80 | 45.05 | 1.569× | 0.203 | 0.050 |
| 32/56/80 | 38.17 | 1.767× | 0.363 | 0.155 |
| 24/48/80 | 35.06 | 1.873× | 0.303 | 0.078 |
| 24/40/56/80 | 32.95 | 1.954× | 0.525 | 0.223 |

Zero truncation in every ladder. Cost is interpolated from `packing.md`'s three measured points
(80 → 229.95 ms, 48 → 152.27, 35 → 123.23; fitted `ms = 39.05 + 2.382·Lp`, residuals < 1.2 ms), so
figures below `Lp = 35` extrapolate slightly past the measured range and should not be read as
beating the 1.866× packing ceiling.

**The capacity rule is the open problem.** A flat percentage margin is wrong: a bucket holding 5% of
slots fluctuates far more in relative terms than one holding 65%, so the small buckets overflow
first — 52.5% of pools overflow at a 5% margin on the best ladder. Margins have to be set per bucket
in units of its own standard deviation. That is a fix, not a refutation, but it is unbuilt.

### The two ideas compete, and here is the exchange rate

Every signature token is a token the packing win no longer removes:

| signature size | ladder mean width | speedup |
|---|---|---|
| 0 | 32.95 | 1.954× |
| 9 (`head_sockets`) | 39.60 | 1.721× |
| 15 (`depth8`, p50) | 45.90 | 1.547× |
| 22 (`depth16`) | 52.63 | 1.397× |
| 35 (`full`) | 65.81 | 1.173× |

So §2's "free" is free *against today's geometry*, and costs ~0.23× of a hypothetical packing win
against tomorrow's. Both claims are true; neither is complete without the other.

---

## 5. The measurement that changes the case: what the model actually sees

§3's comparison gave the lexical arm something the model does not have.

**`opaque_names` is the DEFAULT since S8b.** Slot names come from a 65,536-name randomised pool
assigned by slot POSITION after the shuffle (`assemble.py:236-253`), and the shard's `premise` array
is **rest-only** — decode any corpus_v2 row and every slot begins at the space that preceded the
deleted name; `decls.txt` is targets-only. Real names survive only in `deps.jsonl` → `Assembled.names`,
which `collate` never puts in the batch.

But `bm25.py:41-44` builds the tier's documents as `name : type` on the stated grounds that the name
*"is evidence the model has too"*. Measured over the same 100,853-premise universe: the name is
**16.63% of term occurrences and 22.55% of distinct terms** — the higher share because
`statement_terms` explodes `Nat.succ_le_iff` into whole + components + fragments, high-idf by
construction. Filed as **GAP-M2-020**.

Four arms, pre-registered before the run, control reproducing 8698.15 / −21.8217 to the digit:

| arm | document | mean rank | recall@10 | recall@64 | gap |
|---|---|---|---|---|---|
| `lexical` (control) | real name + rest | 8698.15 | 0.2356 | 0.4095 | −21.82 |
| `lexical_rest` | rest only — what the shard carries | **12944.88** | 0.1459 | 0.2938 | −23.76 |
| `lexical_slot` | randomised name + rest | **14147.60** | 0.1627 | 0.2854 | −20.57 |
| `signature_d8` | keys only | 36946.38 | 0.1123 | 0.2115 | −15.94 |
| `hybrid_rest_d8` | rest ∪ keys | **11157.20** | 0.2020 | 0.3373 | −30.65 |
| `hybrid_slot_d8` | slot ∪ keys | 11901.57 | 0.1999 | 0.3415 | −28.07 |

**Three readings.**

**(1) The real name is worth half the lexical retriever's performance** — 8698.15 → 12944.88, +48.8%,
with recall@10 falling 38%. The tier ranks with a fifth of its vocabulary that the model is
structurally denied, and it is the rare, discriminative fifth.

**(2) The randomised name is worse than no name at all** — 14147.60 against rest-only's 12944.88, a
further 9.3%. It is not neutral noise: `names.VOCAB` is the 245 most-cited lowercase fragments of
mathlib's own cited names, so a drawn name like `add_le_comm'` carries real mathlib words that
spuriously match a query mentioning `add` or `le` — a random draw from the query's own vocabulary.
The corollary for the model is the load-bearing one: **~3.08 tokens of every slot are not merely
uninformative but actively misleading**, and the model must learn to ignore them.

**(3) The typed channel is worth 2.8× more where the model actually lives** — 13.81% in the model
view against 4.91% in the full view, same depth-8 encoding, same estimator, same population. That is
the finding this pass was run for.

**And the pre-registered direction is only partly met, which is recorded rather than rounded.** The
declaration was *"if `lexical_rest` degrades materially and `hybrid_rest_d8` recovers **most** of
that degradation"*. The first limb holds. The second does not on the primary objective: 1787.68 of
4246.73 is **42.1%** — a large minority, not most. It does hold on recall@10 (62.5% recovered). The
honest summary is that the typed channel recovers a large minority of what removing the name costs
and is worth materially more in the model's view than in the full view — **not** that it replaces
the name.

## What is owed

- **The cross-library measurement, and it is the decisive one for the scaling claim.** Three facts
  that were not previously connected: `scmd/data/distractors.py` contains the string "source" zero
  times, so after the v3 merge a mathlib target's `retrieval_hard` slots are drawn by BM25 over the
  *union* universe; nothing in the repo measures whether the other 78 libraries follow mathlib's
  naming convention (`tools/measure/naming_rates.py` reads mathlib only); and a lexical retriever
  leans on the name for 22.55% of its distinct terms while a type signature is
  convention-independent by construction. Prediction, declared now: **the lexical arm degrades
  across library boundaries and the typed arm does not.** Metric fixed in advance —
  mean-rank-of-true-deps and recall@64 computed per owning source, lexical vs hybrid, mathlib the
  reference stratum. **Blocked**: the v3 deps phase has run 0 steps, so no non-mathlib source has
  gold dependency sets and there is nothing to rank.
- Whether a signature channel survives S9's invariance suite, and what it does to the pointer key —
  `encoder.py:182` pools the whole slot with `masked_mean` and that pooled vector is the pointer
  head's only key, so signature tokens enter it with no code diff.
- `OpaqueNames.apply` (`scmd/data/ablate.py:102-122`) is a pre-S8b relic: it does `body.find(" : ")`
  on rest-only text and `dataset.py:115` calls it with `tokenizer=None`, so it would raise; and
  `eval/ablations.py:99` still maps `names_opaque → opaque_names` although the arm's meaning
  inverted to *real* names at S8b, with no wrapper implementing the inverted arm. §9's problem, not
  this work's, but it is written down now.
- Whether a signature channel survives S9's invariance suite — untested, and
  `main_perm_rel_err_fp32` has 4.93e-07 of headroom against its 1e-5 bar.
- `ShardGeometry.lp` is a single scalar whose `assert_current()` refuses a mismatch, so a bucketed
  geometry has no manifest representation today; `mem_len = lt + k_max·lp` is a scalar everywhere
  and the slot→offset map is implicit in `encoder.py:183-184`.
- GAP-M2-002's own re-decision against verified pass@1. Nothing here discharges it.

---

## The literature — added 2026-08-17, `doc/signature-tokenization-literature.md`

Everything above was measured without citing anything, because `references/` had nothing to cite: a
grep of `scmd.bib` for graph, GNN, Weisfeiler-Lehman or AST returned three entries, none about
representing a term. **Tier I** (46 references, five lanes) is that gap, and the reading is
`doc/signature-tokenization-literature.md`. It changes no number here. It changes how three of them
should be read, and it corrects one claim above.

**The correction, and it is §2's.** This document defends depth truncation with *"a discrimination
tree matches by descending from the root, so the first N keys **are** its top N levels"*. That is
true of the **trie** and it is why §3b's conclusion query returns a mean of 1,359 candidates with no
target in 466 reaching a `BASE`-sized set — the over-approximation is the descent working as
designed. It is *not* the sense in which the literature says "depth-k". `narayanan2017graph2vec`
defines a depth-*d* object as everything reachable in *d* hops; a *d*-prefix of a linearised path
follows one branch and drops the fan-out. The two established depth-*k* encodings of a term are a
**multiset of length-3 term walks** (`jakubuv2017enigma`) and a **height-*k* subtree pattern per
node** (`shervashidze2011wl`), and this encoding is neither. The ladder measured above is a prefix
ladder; the sentence overstated what it is a ladder *of*.

**Three readings that change.**

- **`star` at 0.65305 is a choice with a known repair.** `kaliszyk2012flyspeck` ran the four-arm
  variable-normalisation experiment over a typed library and names what the coarsest arm loses —
  whether two occurrences were the same variable. `ivanov2018anonymouswalk` shows that recording the
  *pattern of first occurrences* keeps renaming-invariance and reconstructs a bounded-radius
  subgraph exactly. Renumbering stars by first occurrence needs no Lean pass.
- **§3's "load-bearing caveat" has a name and a mechanism.** `morris2021wlsurvey`: subgraph-feature
  representations "correspond to enumerating particular classes of subgraphs" compared by "finding
  exactly matching pairs" — no partial credit for a near miss. That is why the signature-alone arm
  reads 36946.38 while the hybrid improves monotonically, and it bites on `bm25.py` (where exact
  match binds) far harder than on the encoder (where a learned embedding can place near-miss atoms
  together). The two consumers must not be conflated, and `signature_ranking.py` measures only one.
- **The telescope is the cheapest unexploited signal here.** §3b already measured the direction —
  telescope query 0.1214 gold-in-match against the conclusion query's 0.0703, *predicted before the
  run* — and `signature_keys.py:87-88` already computes `mkPath` per binder type and keeps only the
  length. `nagashima2018pamper`, `schulz2013fvindexing` and `kaliszyk2012flyspeck` all read the
  whole formula rather than its conclusion, and with slot names randomised the binder side is where
  the compensating signal would have to come from.

**One warning the review adds that this document could not.** `zhang2026graphtokeneval` measures six
graph-tokenizing LLMs whose structural tokens are present, receive attention across layers, and are
**not used**. That is GAP-RUNS-016's shape from outside the project. If a signature channel is ever
shipped, it needs a pre-registered gold-control reading from step 1 — not a row in the store that
nobody reads.

**Nothing in the review is adopted, and it moves no gate.** The two candidates it identifies as one
flag and one command from a number — arity-anonymised keys (`jakubuv2020enigmaanon`) and encoding
the telescope — are named as measurable, not as recommended.
