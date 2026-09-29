# corpus_v5d: tokenizer and embedding choices for nameless, faithful types

**2026-09-29, node1. NOT A GATED MEASUREMENT, and nothing is adopted.** Nothing moves: no
`gates.toml` key, config, tier, `VOCAB_SIZES` entry, plan row or `[m]` figure.

This is a design study with CPU measurements on corpus_v5c's own rows.
- The instrument is `tools/measure/nameless_types.py`, with tests in
  `tests/unit/test_nameless_types.py`.
- The outputs are `doc/v5d-nameless-types-2026-09-29/*.json`.

Every proposal that needs a constitutional ruling is marked **[A1]–[A4]** (§7). Each carries the
evidence for it and the cost of staying compliant as currently written.

**Evidence tags.**

| tag | meaning |
|---|---|
| `[m]` | measured here, or by the cited source |
| `[d]` | derived |
| `[lit]` | from the literature |
| `[r]` | a ruling or constitutional article |
| `[x]` | this study's design reasoning; not a finding |

Citation aliases are defined in §10.

## 0. Summary

1. **The question reduces to identity.**
   - Premise pointing is mostly *which constants two statements share* (WL:121, GTTR:42).
   - Art. 3 puts every constant a target writes into BASE: only 7 of 144,082 sampled target
     references fall outside it (M1).
   - So a nameless design keeps the whole target↔premise signal **iff slot types refer to BASE
     constants by the same per-row identity the target uses.** v5c spells them instead.
2. **Handles [A1].**
   - One token per slot, under a permutation re-drawn at every load. This is Hermann et al.'s
     "abstract entity markers", "randomly permute[d] … whenever a data point is loaded" (HERM).
   - It replaces the 8-token random slot name.
   - Every reference to slot j inside the target and inside other slots' types is its handle. The
     proof keeps `V + j`.
3. **Measured on 20,000 v5c rows (M1).**
   - The target's own references already reveal **63.9%** of gold.
   - For the proof-only lemmas, the nameless view (handles + notation) scores:
     - **0.505** against **0.534** for spelled names on the slates a v5c run draws today;
     - **0.463** against **0.413** on the BM25-hard tier the curriculum ends on.
   - **Namelessness costs little, and only where the task is easy.**
4. **Non-BASE constants in slot types: one anonymous token `⟨c⟩` [A2].**
   - Stub slots, the literal reading of Art. 1, would put 11–21% of rows over k_max 208 (M2).
   - Row-local identity for such constants adds ≤ 0.005 MRR.
5. **A faithful telescope [A3].**
   - **69.8%** of v5c slot types omit binders their declaration's type has: 57.4% miss instance
     binders, and 68.3% use a variable they never bind (M3).
   - Rendering them is the in-stream form of the proxy's largest effect (telescope keys, +0.041).
   - It costs a median 31 ms16k tokens where missing.
6. **Locals: Art. 4 canonical names [A4].**
   - `x_i`/`h_i`/`u_i` in first-binding order. 64 + 64 + 8 rows cover the p99 row (M4).
   - **Named arguments** in 8.2% of proofs refer to a *callee's* binder names. They must be
     rewritten with the callee's canonical names, or refused.
   - The x/h split needs Lean.
7. **Lengths.**
   - Handles shorten slots 9.5%, almost all of it from the name (M5).
   - The faithful telescope costs more, so a v5d slot is about 17% longer in ms16k units unless
     templates absorb the instance binders.
8. **Embeddings.**
   - The syntax table stays tied.
   - Handles and `⟨c⟩` are learned, read-only rows masked from the output.
   - `x/h/u` are learned rows.
   - A resolved pointer's input adds its handle's embedding.
   - R9 bands are re-derived.
   - **No add-on structure channel**: every one SCMD built failed to convert to pass@32
     (CR:170-178).
9. **Tokenizer.**
   - Art. 13 forces a refit anyway. Fit the constitutional base plus T2L templates on the v5d stream
     (comment-free, handles, canonical locals).
   - Handles, locals and `⟨c⟩` are fixed rows outside the merge table.
10. **Nothing here is a proving result.** The test is a pilot-scale pass@32 pair: v5d representation
    against v5c (§8). It is not registered.

## 1. The question and its constraints

**The question** (maintainer, 2026-09-28): which tokenizer and embedding choices let the corpus_v5d
model do two things.
1. Represent the internal structure of types **faithfully and without names**.
2. Find the right features for **proof building**, meaning premise pointing and tactic choice.

**The constraints are the constitution's** [r]:

| article | rule | source |
|---|---|---|
| Art. 1 | "One token, one tactic, declaration, constant or term." It holds in a target statement, a gold proof **and a slot's own type**. A reference is a slot pointer `V + j` or a local index. | CONST:124-129, CONST:92-94 |
| Art. 2 | The ambient theory is Lean syntax plus the declared constants. In v5c that is `[inferInstance]`. | CONST:145-159, FRZ:12-13 |
| Art. 3 | The boundary is what the target statement and gold proof **write** (`.ilean`), and BASE ⊇ boundary − A. | CONST:186-193 |
| Art. 4 | Locals are canonical: `x₀…` for terms and `h₀…` for hypotheses, in first-binding order. A rename that breaks an `rcases` pattern, a named argument or a `case` tag refuses the row. **Deferred to corpus_v5d.** | CONST:236-239, CONST:466 |
| Art. 12 | The corpus is a declaration database, and a training set is a view of it. | CONST:342-357 |
| Art. 13 | *New*, amendment row 5, 2026-09-28, at `463377e`, **local only, not yet on origin**. No comment in any token stream. The tokenizer must be fit to comment-free text. ms16k's fit text is 21.11% comments, so **every committed tokenizer fails it and v5d needs a new tokenizer anyway**. | CONST:380-400, CONST:432, CONST:585 |

**What corpus_v5c ships** (FRZ; MAN):
- 697,393 rows, ms16k.
- The target and the proof carry pointers.
- **Every constant inside a slot's own type is spelled as BPE subwords.** Art. 1 names slot types,
  but nothing checks them.
- Slots carry randomised names of up to `name_lp = 8` tokens.
- Locals keep their source names.

## 2. What is already known

**Premise pointing is mostly constant identity.**
- The controlled proxy is GraphTokennizer: 1.4M parameters, K = 16 slots, names stripped, 3 seeds.
  - A non-neural constant-overlap ranker scores MRR 0.6752 on the clean `file_test` fold (GTTR:42).
  - The bag of constant labels carries 0.0660 bits about the gold relation, against 0.0331 for the
    pretty-printed text (WL:121).
  - Its v6 campaign ends: "The channel is a bag of constants; the structure wrapped around them is
    inert" (GT6-commit).
  - Destroying constant identity (arity anonymisation) costs −0.0374 MRR on `file_test` (WL:37).
  - Variable discipline (nominal, de Bruijn or first-occurrence) is null (WL:78-85).
  - Telescope keys are the largest positive effect, +0.0414 (WL:35).
  - One warning: its "novel premises" fold is about 95% training targets, so only `file_test`
    generalises (GT sweep).
- **No arm ever kept identity while removing spelling.** That is corpus_v5d's case, and M1 below
  measures it on SCMD's own slates.

**Add-on structure channels do not convert** [m]. SCMD built:
- signature suffixes (`d8`, `tele`, `cdepth`);
- a telescope bag;
- a GNN over `deps.jsonl` edges;
- a dual-key readout.

They moved micro-tier MRR, but the gain shrank about 3.5× at pilot scale (CR:47, CR:208). On the
informative complement **every signature arm proves worse than the control**: pass@32 0.054000 for
the control against 0.017006–0.048955 for the arms (CR:170-178). The four-seed tele-bag lands at
−0.009429, so `[S30]` authorises no `[S31]` arm (S30T:26-27).

**What Lean attends to** [m]:
- DiscrTree keys only the conclusion and is "(Imperfect)" (SIGK:38, SIGK:64).
- 66.9% of key symbols are `star` (SIGK:83).
- A theorem has 6.96 binders on average, of which instImplicit are 263,696 and explicit 24.3%
  (SIGT:68).
- First-order applicability of a gold premise to the stated goal holds for only 4.8% of gold pairs
  (WL:131).

**Data exists for exact nameless types.** scmd-bench-v2's scmdb/3 stores hash-consed kernel DAGs:
- de Bruijn bound variables;
- four binder kinds;
- α-digests;
- `type_refs`.

Only `mathlib-compliance` (7,183 rows) is green end to end; `flt-base` is unreleased (SB sweep).
This study uses it as a cross-check.

## 3. The measurements

All measurements ran on node1 at the provenance recorded in each JSON.

### M1: what each representation can use to point

**Method.**
- **Sample:** 20,000 corpus_v5c rows, 5,000 per library, seed 0.
- **Slates:** drawn as training draws them, with `choose_k`, then `sample_distractors` over the
  671,070-premise universe.
- **Regimes, three of them:**
  - curriculum start;
  - curriculum end without hard negatives. That is what a v5c run draws today: no v5c BM25 cache
    exists, so the hard tier redistributes;
  - curriculum end *with* the project's own BM25 hard tier. This one is rebuilt here, with
    k1 = 20 and b = 1 over name plus slot text, for 4,000 rows.
- **Scores:**

| score | what it measures |
|---|---|
| `ptr` | the target names the slot |
| `id` | \|T ∩ C(slot)\|, i.e. what handles carry (§4.2) |
| `id2` | `id` plus non-BASE constants shared with the target's vocabulary slots |
| `syntax` | notation overlap, with no identity |
| `id_syn` | `id` + `syntax`: everything a nameless slot shows |
| `name` | BM25 of the target as shipped against the slot text as shipped, names spelled |

- **Views:**
  - the **lemma view**: proof-only gold against distractors, with vocabulary gold removed;
  - the **known view**: the same, restricted to slots whose type has a record.

**The invariant the design rests on holds** [m] (NT-pointing `invariant_target_refs_in_base`).
- 7 of 144,082 constant references in sampled targets fall outside BASE (0.005%).
- So identity restricted to BASE carries the whole target↔slot overlap. This matches the manifest's
  794 unslotted of 6,902,640 target pointers (MAN).

**The target already reveals most of the gold** [m].
- **63.9%** of gold slots are *vocabulary*: constants the target statement itself writes, which a
  target pointer or handle marks directly.
- v5c already carries target pointers, so this share helps v5c and v5d alike.
- The comparison that separates the designs is the remaining **proof-only lemmas**.

**Proof-only lemma MRR, known view** [m]. Rows scored: 17,118 in each of the first two regimes and
3,452 in the BM25-hard regime. The last column is the paired per-row difference with a 95% bootstrap
interval.

| regime | `id` | `id2` | `syntax` | **`id_syn`** (nameless) | **`name`** (spelled) | `name − id_syn` |
|---|---:|---:|---:|---:|---:|---|
| start: random-heavy | 0.5115 | 0.5165 | 0.5024 | **0.5459** | **0.5912** | +0.0454 [+0.0429, +0.0481] |
| end, no hard tier (**what a v5c run draws today**) | 0.4679 | 0.4692 | 0.4671 | **0.5053** | **0.5338** | +0.0286 [+0.0258, +0.0313] |
| end, **BM25-hard tier** (the curriculum's 0.65 endpoint) | 0.4186 | 0.4210 | 0.4337 | **0.4628** | **0.4131** | **−0.0497** [−0.0579, −0.0416] |

Readings:
1. **Namelessness costs little, and costs it where the task is easiest.**
   - Against random and sibling distractors, spelled names lead by 0.029–0.045 MRR. That is
     topical, lexical matching, which those tiers fail by design.
   - Against the hard tier the curriculum ends on, **the nameless view wins by 0.050**. Those
     distractors were chosen by BM25 over spelled text, which is precisely what defeats `name`; the
     *ordering* in this regime is therefore partly by construction. What is not by construction is
     that identity plus notation holds up where spelling collapses.
2. **Identity and notation are complementary.** Each alone scores about the same:
   `id − syntax` = +0.009 / +0.001 / −0.015. Together they gain +0.029–0.044 over `syntax`
   (NT-pointing `id_syn_minus_syntax`, all intervals excluding 0).
3. **Row-local identity for non-BASE constants adds almost nothing to pointing.**
   `id2 − id` = +0.0050 / +0.0013 / +0.0024. The target cannot name a non-BASE constant, so such
   identity can only link slot to slot. That is the evidence behind [A2]'s single anonymous token.
4. **By library** (end regime, `id_syn` vs `name`):

   | library | `id_syn` | `name` |
   |---|---:|---:|
   | mathlib | 0.3566 | 0.3892 |
   | P2M | 0.2709 | 0.3318 |
   | FLT definitions | 0.3117 | 0.3499 |
   | FLT theorem shims | 0.9867 | 0.9747 |

   The shims are single-reference `exact` proofs.

**Caveats on this measurement.**
- **A non-neural score is a floor on what a model can learn, not a forecast of it.**
  GraphTokennizer's text model beat its overlap ranker by about 7 points (GTTR:50).
- **Some slots have no recorded type.** 12–15% of slots lack an `.ilean` statement record. They are
  environment-generated names or bank renderings, and they score 0 on every scheme. The lemma view
  including them shows the same pattern:
  - start: `name` 0.5120, `id_syn` 0.4797;
  - hard: `name` 0.3705, `id_syn` 0.4157.
- **Premise counts follow v5c's source BASE**, not the kernel term's.

### M2: constants inside slot types that are not slots of the row

These are the same slates. A constant counts here if some slot's type writes it but it is neither a
slot of the row, nor ambient, nor the target (NT-pointing `m2`). All figures are per row, [m].

**Distinct unslotted constants** (p50 / p90 / p99 / max):

| regime | p50 | p90 | p99 | max |
|---|---:|---:|---:|---:|
| start | 66 | 188 | 265.5 | 383 |
| end | 42 | 157 | 254 | 409 |
| hard | 33 | 84 | 145 | 233 |

**The same, with stub slots, handle links and sharing:**

| per row | start | end | end, hard |
|---|---|---|---|
| unslotted constants shared by ≥ 2 slots, p50 / p90 | 7 / 34 | 9 / 36 | 6 / 23 |
| … shared by two gold slots, mean | 1.3 | 1.3 | 1.3 |
| **K with stub slots**, p50 / p90 | 98 / 252 | 73 / 218 | 62 / 146 |
| **rows over k_max 208 with stub slots** | **20.7%** | **11.3%** | 1.1% |
| handle links (slot types naming another slot of the row), p50 / p90 | 10 / 56 | 17 / 98 | 22 / 122 |

**What this settles.**
- **Stub slots do not fit.** Art. 1 read literally closes BASE under slot types' references, which
  puts 11–21% of training-regime rows over k_max, and triples the median K.
- **Anonymous tokens cost nothing extra in length:** one token per occurrence, like a handle. Only
  their identity is lost, and M1's `id2` says that identity is worth ≤ 0.005 MRR for pointing.
- **The in-stream reference graph is real.** Slot types name other slots of the same row 10–22 times
  at p50. That is the edge set the `[S30]` GNN read from `deps.jsonl`, now present in the token
  stream as handles.

### M3: how faithful a source-rendered slot type is

**Method.** 100,000 premises of the v5c universe, seed 0 (NT-telescope).
- The binders a source-rendered slot's signature (plus its type's leading `∀`) binds are compared
  with the leading telescope `pp_type` prints.
- A binder counts as missing if either:
  - `pp_type` binds it, the source does not, and the source uses it by name (a section variable); or
  - it is an instance binder `pp_type` shows beyond the source's own instance groups.
- The kernel cross-check below validates the instance count against the kernel telescope.

| [m] | value |
|---|---|
| **premise slot types missing a binder their declaration's type has** | **69.84%** |
| … missing a variable the slot text uses by name | 68.35% (p50 2 names, p90 4) |
| … missing instance binders | 57.44% (p50 2, p90 6, p99 12) |
| ms16k tokens to render the missing binders, when missing | p50 31 / p90 82 / p99 188 / mean 41.2 |
| by library: mathlib / FLT definitions / P2M / FLT theorem shims | 87.9% / 85.0% / 68.7% / 0.7% |
| rendered slot text still carrying a comment (Art. 13) | mathlib 0.44%; FLT 0% |

**Reading.** A v5c slot usually shows `AddCommMonoid (fixedPoints G A)` with `G` and `A` *free*, and
without the `[Group G]`-style instances the kernel type requires (NT-telescope `examples`).

That is unfaithful twice over:
- the type's variables are unbound;
- its instance requirements are invisible.

It also blocks Art. 4 in slot types, because a free variable has no binder to take a canonical name
from. Hence [A3].

### M4: what a canonical-locals rename must handle

**Method.** 60,000 v5c rows, seed 0, statement and proof lexed by Lean's rules (NT-locals).
- The lexer is the one in `syntax_budget.py`, read from `tok/v5c-small-vocab`.
- A local is an identifier the `.ilean` view does not resolve to a constant and that is not a parser
  category's leading word, first segment only. That makes these counts an **upper bound** on binder
  names.

| [m] | p50 | p90 | p99 | max |
|---|---:|---:|---:|---:|
| distinct locals in the statement | 3 | 9 | 36 | 163 |
| … in the proof | 2 | 15 | 62 | 340 |
| … per row | 5 | 18 | 72 | 404 |
| universe parameters per declaration | 1 | 2 | 5 | 18 |

**Rename-sensitive constructs, share of proofs:**

| construct | all | mathlib | P2M |
|---|---:|---:|---:|
| `intro`/`fun` names | 32.3% | 21.5% | 39.2% |
| `rcases`/`obtain`/`rintro` patterns | 18.8% | 7.4% | 25.1% |
| **named arguments `(x := …)`** | **8.2%** | 3.5% | 10.7% |
| `induction`/`cases`/`match … with` alternatives | 3.7% | | |
| `‹…›` | 0.38% | | |
| `case`/`next` tags | 0.05% | | |
| `rename_i` | 0.015% | | |

**Reading.**
- **Caps.** 64 `x` plus 64 `h` rows cover the p99 row. Overflow refuses the row under Art. 6, and
  that affects at most about 1% of rows. `u_i` needs about 8 rows, since p99 is 5.
- **Consistent renaming.** `intro` names and `rcases` patterns are ordinary: the renamer rewrites
  binder and use together.
- **Named arguments are the real hazard.** In 8.2% of proofs (10.7% of P2M), `(x := …)` names a
  binder of the **callee**, whose own type is a slot renamed separately. [A4] rewrites it to the
  callee's canonical name, or refuses the row.
- The `x`/`h` split needs each binder's sort. That is a Lean-side fact the renamer must get from
  the elaborator or scmdb binder types, not from spelling.

### M5: what handles cost in length

**Method.** 40,000 premises of the v5c universe, seed 0 (NT-lengths).
- **Today** = the untruncated ms16k REST plus the random slot name's mean of 3.08 tokens
  (V5B:143-144).
- **Handle** = 1 handle plus the REST, cut at every written constant. The pieces are encoded
  separately, exactly as the shard builds pointer labels, and each constant is charged 1 token.

| [m] | today | handle |
|---|---:|---:|
| tokens per slot, p50 / p90 / p99 | 41.1 / 166.2 / 1,354.1 | 38 / 155 / 1,202 |
| mean | 109.2 | 98.9 (**0.905×**) |
| slots fitting Lp 64 / 80 / 128 / 256 | 70.2% / 77.4% / 87.0% / 93.5% | 73.1% / 79.6% / 88.0% / 94.0% |

**Reading.** Handles shorten slots by 9.5%, but **almost all of it is the name.**
- The freed tokens per slot are p50 2.08 (3.08 → 1) and mean 10.3.
- A written constant saves a **net 0.31 tokens** once cut out.
  - Source slots write names short, relative to open namespaces, at p50 4 references per slot.
  - Cutting at a reference splits the brackets BPE had merged into the name (BENCH:106-122).
- So handles are length-neutral on the constants and pay for themselves on the name.

**The trade-off to see plainly** [d, from M3 and M5]:
- [A3]'s faithful telescope adds p50 31 tokens in 69.8% of slots, about 29 tokens per slot on
  average.
- That outweighs the handles' 10.3.
- A v5d slot is therefore **about 17% longer than v5c's** unless templates absorb the instance
  binders. `[P : P P]`-shaped groups are exactly the lone-hole templates T2 learns (TT:65-70).
- On the constitutional 2k vocabulary the absolute lengths shrink further (V2K §4); this
  measurement is in ms16k units.

### Kernel cross-check (scmdb `mathlib-compliance`)

**Scope.** 20,000 boundary and target constants of scmdb `63bf5732…`, of which 6,052 join a v5c
record by name (NT-kernel).

| [m] | value |
|---|---|
| share of a premise's `.ilean` statement refs that its kernel `type_refs` also holds | mean **93.0%**, p50 100% |
| share of kernel `type_refs` no written name gives (surplus) | mean **80.9%**, p50 87.5% |
| source vs kernel Jaccard | p50 0.125 |
| **pp instance-binder count = kernel instImplicit count** | **99.1%** of 6,063 telescopes |
| pp leading-binder count = kernel Π-binder count | 60.8% |

**Reading.**
1. **The source view's references are a faithful subset of the kernel's.** The surplus
   (instances, coercions, notation constants) is what Art. 3 records but does not put in BASE,
   which agrees with the constitution's 81% (CONST:368-369).
2. **M3's instance count is validated** at 99.1%. The total-binder mismatch is structural and does
   not touch M3's metric: the kernel counts anonymous hypothesis arrows (`p → q`) and every binder
   of the type, while the parser stops at the first non-bracket group.
3. **The kernel is the right source for [A3]'s binders where the printer elides.** Its binder
   infos are exact.

## 4. The representation, element by element

Each element gives the recommendation, why, and what was weighed against it.

**4.1 Constants the target and proof write: pointers, unchanged.**
- v5c already ships target and proof pointers. 63.9% of gold is reached this way (M1).
- The output head keeps scoring `V + j` against the slot's pooled representation. That preserves
  permutation equivariance, which an index vocabulary for slots would break (ARN-shr:126).

**4.2 BASE constants inside the target and inside slot types: per-row handles [A1].**
- Every slot gets **one handle token** `η_{π(j)}`. It is drawn from a fixed pool of H ≥ k_max rows
  (H = 256 at v5c's 208) under a permutation π **re-drawn every time the example is loaded**.
- The slot's text begins with its handle, and every reference to slot j elsewhere in encoder input
  is written `η_{π(j)}`. That covers the target statement and other slots' types.
- Why:
  - It closes v5c's undisclosed Art. 1 violation for every slot-to-slot reference.
  - It keeps the whole target↔slot overlap signal, by the M1 invariant.
  - It turns the 10–22 per-row slot-to-slot references (M2) into an in-stream graph that
    attention reads by token equality. No two-pass encoder, no GNN, no K-indexed parameter.
- It **replaces the randomised multi-token slot name** (mean 3.08 ms16k tokens, budget 8) with one
  token, which resolves vocab-2k open decision D5.
- **Precedent** [lit, verified in the paper body, not in `references/`]: Hermann et al. 2015 made
  reading comprehension depend on the document rather than on world knowledge. They
  "replace all entities with abstract entity markers according to coreference" and "randomly
  permute these entity markers whenever a data point is loaded" (HERM, §3). The handle is that
  device applied to BASE.
- **Weighed against:**
  - A two-pass encoder embedding an in-text reference as `ptr_in(pooled[j])`, Quill's "pointer to
    the node introducing the referent" (QUILL:66). It carries the referent's content rather than
    just its identity. But it needs a second encoder pass over the 63.9%-of-compute encoder, and
    nothing measures its gain. It is a later arm (§8).
  - Spelled names, the status quo. They violate Art. 1, and M1 shows they win only on easy slates.

**4.3 Constants inside slot types that are not slots of the row: one anonymous token `⟨c⟩` [A2].**
- M2 prices the alternatives:
  - stub slots put 11–21% of rows over k_max;
  - row-local indices `ζ_i` buy ≤ 0.005 MRR (M1, `id2`).
- `⟨c⟩` costs one token per occurrence, the same as a handle.
- If a later arm finds slot-to-slot identity matters for *generation* rather than pointing, `ζ_i`
  is the upgrade. It is the same shape, needs no new mechanism, and needs caps: M2's p99 of
  145–265 distinct constants per row.

**4.4 Locals: Art. 4 canonical names, in first-binding order [A4].**
- `x_i` for data, `h_i` for proofs, `u_i` for universe parameters. The same names are used in the
  target, the proof and every slot type.
- Why canonical names rather than de Bruijn:
  - The proof is a **tactic script**, which names hypotheses (`intro x₀ h₀`, `exact h₁`), so de
    Bruijn cannot be written there.
  - A de Bruijn index spells one variable differently at every binder depth.
  - Canonical names give a variable one token at its binder and at every use, which attention
    matches by equality.
  - The proxy found the discipline null for pointing (WL:78-85), so nothing is lost by choosing
    the form proofs need.
- Caps and the rename-sensitive constructs are M4 (64 `x` + 64 `h` rows cover the p99 row, `u_i`
  needs about 8, and named arguments in 8.2% of proofs need a callee-aware rewrite).

**4.5 Binder telescope: render section variables into slot types [A3].**
- M3 finds that **69.8%** of premise slot types omit binders their declaration's type has, and 57.4%
  omit instance binders.
- The kernel type carries these binders, and `pp_type` prints them. A slot that omits them misstates
  the premise's type and hides its instance requirements. Those requirements are exactly what the
  telescope channel measured as the largest positive effect (WL:35).
- It is not free: +31 tokens at p50 where missing, more than handles save (M5). T2 templates
  that absorb `[P : P P]`-shaped instance groups are the mitigation (TT:65-70).

**4.6 Implicit content and coercions: keep the source rendering.**
- Implicit content is 92% of an elaborated statement (WL:142-146), and the model writes proofs in
  source.
- Structure-replacing arms lost on the proxy (WL:33).
- The scmdb kernel view serves identity and closure computations, not the token stream.
- Coercion arrows (`↑`) stay syntax. They are the pretty-printer's one known non-injectivity: 147
  strings, 329 statements (WL:108-111).

**4.7 Comments: stripped** (Art. 13). M3 counts what remains in rendered slot text: 0.44% of mathlib
slot texts and none of FLT's.

**4.8 Syntax vocabulary: the constitutional base plus T2L templates, refit on the v5d stream.**
- Art. 13 forces a refit anyway. Fit on text that is comment-free, handle-rewritten and
  canonical-local (V2K T2–T12).
- Handles, locals and `⟨c⟩` are **fixed rows outside the merge table**. Merges may absorb a lone
  handle or local as a template hole, but never two adjacent references (TT:65-70).

## 5. Embeddings

| rows | count | read / written | embedding |
|---|---|---|---|
| syntax + templates | ~2,025 | both | the tied table, as today (V2K N1–N2) |
| handles `η_i` | H = 256 | **read only** | learned. Masked out of the output softmax: the proof points with `V + j` |
| local indices `x_i`, `h_i`, `u_i` | caps from M4 | both | learned |
| `⟨c⟩` | 1 | read only | learned; masked from the output |
| pointers `V + j` | K | written | the input side is `emb(PREMISE_ID) + ptr_in(pooled[j])` (M `scmd/model/scmd.py:778`). **Add `emb(η_{π(j)})`** so a resolved pointer carries the same identity its handle carries in the encoder `[x]` |

Notes.
- **Handles are learned, not fixed codes.** The per-load permutation already guarantees a handle
  carries no information across rows. Learning only has to make H rows distinguishable, which is
  the same job a positional table does. Fixed random orthogonal codes are the fallback if handle
  rows are found to drift into meaning.
- **The output vocabulary is small.** It is syntax plus local indices; handles and `⟨c⟩` are never
  written, because what the proof writes is depth-1, hence in BASE, hence a pointer.
  - R9's exchangeable mass `K/(V_out+K)` is therefore about 0.03 at K = 64 (V2K N7).
  - The `[S9]` bands must be re-derived there.
- **Positions stay learned absolute, per slot** (the `(B·K, Lp)` reshape). A tree or structural
  positional encoding is not indicated: the proxy nulls are structure, order and sharing (WL:78-85,
  WL:169-173).
- **No add-on structure channel.** Every channel SCMD built displaced slot budget and did not
  convert
  (§2). Identity now travels in-stream as handles, at 1 token per reference.

## 6. Features for proof building

**What the evidence says the model should be able to see.**
1. **Which constants a target and a premise share.** This is the dominant pointing signal on the
   proxy (WL:121, GTTR:42). With handles it is exact inside a row (M1 invariant).
2. **Notation.** Relations and operators (`≤`, `∑`, `⁻¹`, `∣`) are syntax under Art. 2. They carry
   as much as identity does alone, and complement it (M1: `id` ≈ `syntax`, `id_syn` > both).
3. **The telescope, including instance binders.** It was the largest positive proxy effect
   (WL:35), and it is incomplete in v5c slots (M3). Rendering it faithfully [A3] is the in-stream
   form of that channel.
4. **Local structure through canonical names.** A hypothesis keeps one token from its binder to its
   last use, and `h`/`x` marks proof vs data [A4].

**What namelessness costs.**
- **Name morphology**: `_comm`, `_assoc`, `mul_`, `le_` pieces that relate constants across rows.
- M1 bounds its pointing value at +0.029–0.045 MRR over the nameless view on easy slates, and
  −0.050 on hard ones.
- On the proxy's clean fold, name *pieces* were worth +0.002–0.007 (WL:71-76). In a
  nameless corpus that signal must come from types, which is what [A3] and handles make available.

**What not to add.**
- Static features about applicability. First-order matching of a gold premise to the stated goal
  holds for 4.8% of gold pairs (WL:131): premises are used inside proofs, not at the root.
- Macro-tactic tokens. See the vocab-2k and literature notes (V2K T4; KB:173-187).

## 7. Proposed amendments

Each amendment gives the proposed rule, what it changes, and the cost of staying compliant as
written instead. **None is adopted**; each is the maintainer's to rule on.

**[A1] Handles as the encoder-side encoding of a slot reference** (Art. 1 and its definitions,
CONST:92-94, CONST:124-129).
- *Rule:*
  - Inside the target statement and inside any slot's own type, a reference to BASE slot j is
    written as the row's handle for j: one token from a fixed pool of H ≥ k_max handle tokens,
    under a permutation re-drawn at every load.
  - Each slot's text begins with its own handle.
  - The gold proof keeps `V + j`.
  - A handle carries no information across rows.
- *Changes:*
  - Slot text becomes row-dependent. The per-premise REST cache must store references by constant
    id, and assembly must substitute handles, as it already remaps target pointers
    (`assemble.py`, the v5c remap).
  - The randomised slot name (`NamePool`, `name_lp = 8`) is retired.
- *Compliance as written:* Art. 1 already requires slot-type constants to be references, and today
  **no test checks slot types at all**. Without A1, a slot-type reference to a BASE constant has no
  defined encoding.

**[A2] One anonymous token for constants a slot's type writes that are not in the row** (Art. 1's
violation clause).
- *Rule:* such a constant is written `⟨c⟩`, one token, never spelled.
- *Compliance as written* means closing BASE under slot types' references: stub slots. M2 puts that
  at a p90 K of 218–252, with **11–21% of rows over k_max 208**.
- *Upgrade path:* row-local `ζ_i`, if a generation arm shows slot-to-slot identity matters (M1:
  ≤ +0.005 for pointing).

**[A3] A slot's type is its declaration's full type** (Art. 12 views; the open GAP-M2-035
section-variable ruling).
- *Rule:* the telescope includes the section-variable binders the kernel type carries, rendered in
  source syntax: from `pp_type`, or kernel binder infos where the printer elides.
- *Cost* (M3): binders are missing in 69.8% of premise slot types; rendering them costs p50 31 / p90
  82 / p99 188 ms16k tokens there (mean 41.2).

**[A4] How Art. 4 is implemented in v5d.**
- *Rule:*
  - Canonical names by first binding: `x_i` for data, `h_i` for proofs, `u_i` for universe
    parameters.
  - Applied to the target, the proof **and every slot type**, each renamed within itself.
  - A named argument `(x := …)` names the **callee's** binder. It is rewritten to the callee's
    canonical name, since the callee is a slot renamed by the same rule, or the row is refused.
  - `rcases`/`obtain` patterns, `case` tags and `intro` names are renamed consistently.
  - The renamed gold must re-elaborate (CONST:236-239's planned test).
- *Sizing* (M4): locals per row p99 72 (an upper bound), so 64 `x` + 64 `h` rows, with overflow
  refused (≤ ~1% of rows). Named arguments occur in 8.2% of proofs (10.7% of P2M), `rcases`-style
  patterns in 18.8%, `intro` names in 32.3%.

## 8. What remains untested

**Nothing here is a proving result.** The tests that would make it one are GPU work. None is
registered in `plan/EXPERIMENTS.md`; the `experiment-spec` skill is the route if asked.

| # | arm | question | cost |
|---|---|---|---|
| 1 | **v5d representation vs v5c at pilot scale, verified pass@32** | the only proving test. Handles + `⟨c⟩` + canonical locals + [A3] telescope, against spelled slot types, at equal geometry and budget | about 1.5 pilot-days per arm, plus a v5d build |
| 2 | GraphTokennizer "identity without spelling" arm on `file_test` | the one untested proxy cell: constants replaced by row-local handles, against named and arity-anonymised twins | GPU-hours, 1.4M parameters. The frozen `data/v1` lives on the laptop only |
| 3 | `⟨c⟩` vs `ζ_i` | does slot-to-slot identity of non-BASE constants matter for generation? | inside arm 1's budget as a second v5d arm |
| 4 | [A3] on vs off | does a faithful telescope convert? This is the in-stream form of the proxy's largest effect | one extra arm |
| 5 | two-pass referent embedding | handles plus `ptr_in(pooled[j])` inside slot text, Quill-style | an encoder change; after arm 1 |
| 6 | canonical names vs de Bruijn in slot types | the proxy says null for pointing; generation is untested | low priority |

Lessons from the channel campaign bind all of these (§2):
- measure at pilot scale, because micro over-promised about 3.5×;
- read pass@32, not only MRR;
- carry a null-channel or placebo control.

## 9. Risks

1. **Row-dependent slot text.** Today a slot's tokens are cached per premise (`build.py`'s REST
   cache). With handles they depend on the row. The cache must hold references by constant id,
   substituted at assembly. That is the same seam as the v5c target remap, and **the highest-risk
   silent bug**: a handle naming the wrong slot raises nothing (compare REL:385-386 on target
   pointers).
2. **The renamer needs Lean.**
   - The `x`/`h` split needs each binder's sort.
   - Named arguments tie a proof to a callee's binder names.
   - The renamed gold must re-elaborate.
   - **No renamer exists on any branch**; today's check is a regex (SB sweep).
3. **[A3] lengthens slots** by a median 31 ms16k tokens (p90 82) in the 69.8% of slots that miss
   binders. That is paid against `Lp`, and M5 shows handles refund only part of it. Net, a v5d slot
   is about 17% longer than v5c's in ms16k units (M5).
4. **Unknown slot types.** 12–15% of drawn slots have no `.ilean` statement record. In v5d their
   bank renderings need their references labelled too, or `⟨c⟩` stands in for all of them.
5. **Transfer.** The pointing floors here are non-neural. The channel campaign's lesson is that
   pointing gains need not become proofs (CR:177). Arm 1 is the test, and nothing here substitutes
   for it.
6. **Art. 13's commit is local.** `463377e` is not on origin. The tokenizer refit it forces is real,
   but its text could still change.

## 10. Sources

Line numbers refer to the file at the stated revision.

| alias | source | where | state |
|---|---|---|---|
| **NT-pointing, NT-telescope, NT-locals, NT-lengths, NT-kernel** | this study's outputs | `doc/v5d-nameless-types-2026-09-29/{pointing,telescope,locals,lengths,kernel}.json` (each carries `provenance`: `tool_sha`, input hashes, seed) | this branch |
| **CONST** | the corpus constitution, amendment rows 1–5 | `corpus/constitution` @ `463377e` : `doc/corpus-constitution.md` | **local only** (origin at `7c9928a`) |
| **FRZ** | the v5c freeze handoff | `/data/scmd/handoff/v5c-freeze-2026-09-28.md` | node1 data |
| **MAN** | the v5c shard manifest, `extra.target_pointers` | `/data/scmd/shards/corpus_v5c/manifest.json` | node1 data |
| **REL** | the v5c release notes | `corpus/v5c-premise-boundary` @ `0fc3df9` : `doc/corpus-v5-releases.md` | pushed |
| **WL** | GraphTokennizer's findings for SCMD, byte-identical to GraphTokennizer's copy | `origin/main` @ `856e3a4` : `doc/graph-tokenizer-wl.md` | pushed |
| **GTTR** | the GraphTokennizer technical report, provenance appendix | `~/GraphTokennizer` @ `8a616b6` : `doc/techreport/sections/A-provenance.tex` | GraphTokennizer repo |
| **GT6-commit** | GraphTokennizer's v6 verdict, and its contrasts | commit `18ef98d` message; `reports/v6/contrasts.md` | GraphTokennizer repo |
| **GT sweep** | the novel-fold contamination, re-derived here | 9,176 of 9,641 `novel_premises`-test names (95.18%) are `file`-train in `/data/scmd/shards/corpus_v2/splits.json`; GraphTokennizer trains on `file`-train (`configs/v1_p.toml:30`, `gtok/data/build.py:263`) | [d] |
| **CR** | the ceiling review | `origin/main` @ `856e3a4` : `doc/ceiling-review-2026-09.md` | pushed |
| **S30T** | the four-seed tele-bag verdict | `origin/main` : `doc/s30-telebag-four-seeds-2026-09-03.md` | pushed |
| **SIGK**, **SIGT** | Lean KB signature keys; the signature-tokenization study | `origin/main` : `references/lean/notes/signature-keys.md`, `doc/signature-tokenization.md` | pushed |
| **SB sweep** | scmd-bench-v2's data model; the Art. 4 check is the regex `^[xh][₀₁₂₃₄₅₆₇₈₉]+$` | `~/scmd-bench-v2` @ `c2f5c57` : `docs/FORMAT.md`, `reader/scmdb_reader.py`; `corpus/constitution` @ `463377e` : `scmd/data/compliance.py:54` | — |
| **V2K** | the vocabulary-2k conclusions | `doc/vocab-2k-conclusions-2026-09-28.md` (this branch) | local |
| **V5B** | the corpus_v5b vocabulary study | `worktree-bridge-cse_014CamU76GWGL7zw8X3pW2cw` @ `99fc1dc` : `doc/vocab-size-study-2026-09-24.md` | not pushed |
| **TT**, **BENCH** | type templates; small-vocabulary BPE | `tok/v5c-small-vocab` @ `3bcebbd` : `doc/type-tok-2026-09-25.md`, `doc/tok-vocab-bench-v5c-2026-09-25.md` | pushed |
| **ARN-shr** | the architecture KB note on span pointers | `…/bridge-cse_01HXxywqLMCQGAzCZLL1UHZu/literature/scmd-architecture/notes/shrivastava2021span.md` | untracked |
| **QUILL** | `kogkalidis2024quill` | `origin/main` : `references/notes/kogkalidis2024quill.md` | pushed |
| **KB** | the tokenizer-geometry review | `…/bridge-cse_01HXxywqLMCQGAzCZLL1UHZu/literature/tokenizer-geometry/SYNTHESIS.md` | untracked |
| **HERM** | Hermann et al. 2015, "Teaching Machines to Read and Comprehend", NIPS 2015, arXiv 1506.03340v3 | quotes from §3, checked against the PDF text on 2026-09-29 | **not in `references/`**; archive it before any whitepaper use |
| **M** | model code | `origin/main` @ `856e3a4` : `scmd/model/scmd.py` | pushed |

## Appendix: reproduce

```bash
PY=(env PYTHONNOUSERSITE=1 ~/miniconda3/envs/scmd/bin/python); T=tools/measure/nameless_types.py
O=doc/v5d-nameless-types-2026-09-29
S=(systemd-run --user --scope -q -p MemoryMax=30G ionice -c2 -n7)
"${S[@]}" "${PY[@]}" $T --out $O pointing --per-library 5000 --hard-rows 4000   # 6 min, ~10 GB RSS (BM25 index)
"${S[@]}" "${PY[@]}" $T --out $O telescope --limit 100000
"${S[@]}" "${PY[@]}" $T --out $O locals --limit 60000
"${S[@]}" "${PY[@]}" $T --out $O lengths --limit 40000
"${S[@]}" "${PY[@]}" $T --out $O kernel --limit 20000
```

Checks behind this document:
- **Determinism.** A same-seed re-run reproduced all five JSONs content-identical (provenance
  timing aside), at `tool_sha` `82e48881b6d50066`: the sha256 of `tools/measure/nameless_types.py`
  as committed.
- **Unit tests.** `tests/unit/test_nameless_types.py` covers tie handling, the identity scores,
  binder parsing, construct flags and universe parsing.
- **Citations.** Every `ALIAS:line` citation was re-opened at its pinned revision.
