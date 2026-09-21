# What corpus_v3_pilot actually is — a review of the first multi-library Lean corpus

**2026-08-15 · commit `e39796d` · host node1 · corpus_id `cf260241367513e2` · mathlib `fabf563a` + batteries `fa08db58` · tokenizer `ms16k`**

Analysis, not evidence. Nothing here moves a threshold, writes into `reports/`, or fixes a defect.
Every figure is either quoted from a committed report with its `corpus_id`, or measured today by a
named pass under `tools/measure/`-grade discipline — and `tools/measure/` cannot satisfy a gate
(WR-45), so none of it is evidence either. Where a figure is new, it says so.

**Which of the three this is.** `doc/lean-dataset-review.md` (2026-08-08) reviewed **corpus_v2**. This
reviews a **different corpus**: `corpus_v3_pilot`, the only v3 shard on node1, which has **no
committed report and no `SCOREBOARD.md` row**. Most figures below are therefore first measurements.
Where corpus_v2 is quoted it is for movement, and its numbers come from the precedent rather than
being recomputed.

**Every claim here was adversarially verified.** Six lanes produced findings; six independent agents
were then tasked to *refute* each lane's strongest three claims. Four claims were corrected, one
central positive was refuted, one field was found fabricated, and three survived attacks that
strengthened them. §9 records what did not survive, because that is the part a later reader cannot
reconstruct.

---

## 1 · What this corpus is, and what it is not

| | |
|---|---:|
| examples | **192,272** (from 198,286 parsed blocks) |
| sources | **2** — mathlib `fabf563a`, batteries `fa08db58` |
| — mathlib rows | **191,076** (99.378%) |
| — batteries rows | **1,196** (**0.622%**) |
| gold (theorem, premise) citations | **426,399** |
| distinct premises cited | **105,619** |
| zero-gold rows | **60,789 (31.62%)** |
| three-way trainable intersection | **168,335 (87.55%)** |
| sufficiency violations *as gated* | 0 — **and 4 real ones, §5.3** |
| leakage | **0** |
| `ambient_version` | **2** (recovered, §2) |

`Lt = 128`, `Ly = 384`, `Lp = 80` (of which `NAME_LP = 8`), `K_MAX = 64`, `V = 16,384` — geometry
identical to corpus_v2.

**It is a two-source pilot that predates the source freeze.** The shard was written **2026-08-11
00:57 UTC**; the 79-source list was frozen at `7ee30de`, **2026-08-13 23:08 UTC**. So this is not a
79-source build that lost 77 sources — it is a genuine pilot, and every figure here describes two
libraries. Nothing in it transfers to the frozen corpus. `config/hosts/node1-v3.toml` now resolves
to 79 premise prefixes, so **`make shards` today would produce a different `corpus_id`**, and the
boundary that produced `cf260241…` is recoverable only from git history.

**It is smaller than the single-library corpus it extends** — 192,272 against corpus_v2's 192,836.
§3 is why.

**On every axis `doc/lean-dataset-review.md` measured, it is statistically indistinguishable from
corpus_v2**: proof mean 25.18 / p50 **11** / 6.6% live of `Ly`; target mean 32.45; premise rest mean
23.50; Gini 0.6321; cited-once 49.09%; max deps on one theorem **55** against `K_MAX = 64`. It is
not a more varied corpus. It is corpus_v2 minus 1,790 mathlib rows plus 1,226 new ones.

---

## 2 · The ambient boundary is right, and proving it took a preimage certificate

`[S21]` calls a row scored against the wrong ambient theory *"the one that cannot be caught later."*
The shard stores no `ambient_version` and no `AmbientTheory.digest` — `manifest.json`'s `extra`
carries `deps_sha`, `hyp_bank_sha`, `k_max`, `labels`, `lp`, `lt`, `ly`, `premise_style`,
`records_sha`, `sources` and nothing else. The value is nevertheless **recoverable**, because
`corpus_id` is a keyed hash over a small candidate space.

Reconstructing the preimage from the manifest's own fields and sweeping **128 candidates** (8
`repl_commit` variants × `ambient_version` 0–7 × `sources` present/omitted), **exactly one matched**:

```
repl_commit="0cc6026", ambient_version=2, sources present
  → cf260241367513e2f5eea5391b19b73e438a123dc53ef1a1b9e7cc5a1d2d3c52   (exact, 64/64 hex)
```

A sha256 match is a joint certificate over the whole tuple, so it *pins* `repl_commit` rather than
assuming it — a wrong `repl_commit` yields no match at any `ambient_version`, not a shifted one.

**(b)** `scmd/common/ids.py:114-123`; `scmd/data/build.py:382-389` computes `cid` from
`build_config` *before* `extra["sources"]` is added, which is exactly the decomposition the
reconstruction assumes. `scmd/data/cli.py:1700` is the sole production caller and passes
`ambient_version_of(cfg.lean.premise_prefixes)`.
**(c)** `[S21.thresholds] ambient_version = 2`, and `plan/P10-corpus/caveats.md` entry 12, which is
also the reason `AMBIENT_VERSION = 1` at `scmd/common/schemas.py:66` is **correct and deliberate**:
a frozen artifact's version constant is part of the artifact, and new versions are computed at the
call site. That is not a defect and should not be re-raised as one.

**What this does not buy.** `ambient_version_of` returns 2 for *any* tuple ≠ `("Mathlib.",)`, so the
hash proves the boundary was **widened**, not that it was batteries. That comes from `extra.sources`.

### The widening did what it was supposed to do

Caveat 1's hazard — a second library silently landing in ambient `A`, free, never occupying a slot,
no error and no log line — is **refuted four ways**. Premise universe 358,640 → **362,926** public
names. **714 distinct Batteries-module premises are cited by 2,821 declarations**, of which 869
emitted rows spend real `K = 64` slots on 536 of them. `BatteriesRecycling`'s 1,514 deprecation-pen
names stay ambient, as caveat 14 designs, and contribute **zero** emitted rows.

**A trap worth recording, because it is the first thing a reviewer writes and it looks plausible.**
The boundary tests a **module**, not a name. Counting deps whose *name* starts with `Batteries.`
gives **145** distinct premises against the true **714** (4.92×) — and at the declaration level
**139 against 2,821, a 20.3× undercount**. A name-prefix audit sees 5% of the affected declarations
and concludes the widening barely fired.

### And the boundary control is exactly clean — though not for the reason first offered

`tools/corpus/deps_boundary_control.py` run on the pairing `plan/P10-corpus/caveats.md` entry 16
names (`deps_v3 → deps_v3b`) **fails**: 249 superset violations, 2,247 drifted decls (1.2288%).
Run on the code-invariant pairing (`deps_v3n_ctrl → deps_v3b`) it **passes at 0 violations and
0.0000% drift** while still adding 2,191 Batteries deps. Verification went further than the tool
and tested set *equality*: `deps_v3b` restricted to non-Batteries is **byte-for-byte the same
dependency relation** as the narrow control, **0 exceptions of 182,810**. The decomposition is
additive and the two 249-element violation sets are identical, so the whole failure is the **code**
term — nine S15 resolver commits between the artifacts — and the **boundary term is perfect**.

**Two limits, both real.** The control cannot see the 1,372 batteries-as-target declarations, so
**36% of Batteries dep occurrences (1,217 of 3,408) are outside every pairing** — the widening is
validated over mathlib targets only. And `deps_v3n_ctrl` is a self-declared **INCOMPLETE** run
(`Mathlib.Data.Prod.Basic` crashed; `run.log` ends *"the run is INCOMPLETE"*). Its "same code"
status is **not** establishable from any artifact: neither `SUMMARY.json` records a git sha, both
are resume builds whose bulk came from unlogged earlier sessions, and `ce20015` — which modifies
`scmd/lean/deps.py` itself — landed between them. The conclusion survives because the exact-equality
result is the evidence; the timestamp reasoning never was. See **FR-7**.

---

## 3 · What a second library actually cost: five `alias` lines

This is the finding that explains why a multi-library corpus came out smaller, and it is the
review's best example of a root cause three layers below the symptom.

`Batteries/Logic.lean:66-70` contains five lines of the form `alias congr_arg := congrArg`. The
environment-name table therefore attributes `congr_arg` to module **`Batteries.Logic`**. Adding
`premise_prefixes = ["Batteries."]` promoted it from free ambient theory to a **premise that must
occupy a `BASE` slot**. But an `alias` produces an elaborator record with no parser root, so
`scmd/lean/extract.py:654` emits **no `Decl`** — no `pp_type`, no `stmt_source` — and the S7b bank
(`hypo_v1`, whose sha is byte-identical to corpus_v2's, never rebuilt over the widened universe) has
never rendered it. `scmd/data/build.py:233-237` then drops **the whole citing block**.

Verified structurally rather than by inference: `is_premise("congr_arg")` is **False** under
`node1` and **True** under `node1-v3`.

| | |
|---|---:|
| rows in v2 absent from v3 | **1,790** |
| — dropped for an unrenderable premise | **1,783 (99.61%)** |
| — with a `congr_*` alias among the missing | **1,567 (87.54%)** |
| — with some other `Batteries.*` name | 49 (2.74%) |
| — with **no** Batteries name at all | **167 (9.33%)** |
| rows gained | **1,226** (1,196 batteries + 30 mathlib) |
| net | **−564** |
| `n_unrenderable_premise` | **139 → 2,142** (15.4×) |

**Adding batteries added 1,196 rows and cost 1,783.** Net variety change is negative.

The consequence measured from the other side, and the two agree: **a declaration citing a batteries
premise is 3.2× less likely to reach the corpus** — 30.80% against 97.81%. The obvious confound is
controlled: batteries-citing declarations do carry more deps (mean 5.48 vs 2.58), but the penalty
holds within every `|deps|` stratum, and direct standardisation onto the batteries `|deps|`
distribution moves the crude **3.175** to an adjusted **3.095**.

**(c) Warrant.** `scmd/common/paths.py:101-105` states the hazard in its own words. Caveat 17 states
the mechanism and the net figure. **Nothing bounds `n_unrenderable_premise`**, it is in no
`required_measurements`, and no committed document explains the 139 → 2,142 move. The drop is
**biased, not random**: it removes precisely the theorems citing `congr_arg`-class lemmas.

**The scaling risk is the point.** Every source added widens the boundary for *every other source*,
and can promote more alias/auxiliary names into unrenderable premises. Five lines in one small
library cost 0.93% of the corpus. Nothing prices this before a build.

**Not a finding, recorded so it is not re-derived:** the loss is diffuse, not concentrated — worst
top-level namespace is `Multiset` at 5.60%, `CategoryTheory` loses 1.13%. Subject coverage is
essentially unharmed.

---

## 4 · The finding that outranks the corpus: `retrieval_hard` has never been in a training run

This is a training-path defect surfaced by a corpus review. Per this skill's rules it is recorded
here and handed to `stage-audit`; it is **not** filed as a WR finding, and nothing here fixes it.

`scmd/train/run.py:717-719` constructs the production dataset with three keyword arguments and
**`hard_by_decl` is not among them**. It defaults to `{}` (`dataset.py:81`), so `hard=()` reaches
`sample_distractors`, `_take([], …)` returns nothing, and `_redistribute` pushes the tier's entire
weight onto `sibling` then `random`. Because `RETRIEVAL_HARD` is appended to `got.tiers` only inside
`add()` over picked names, the realised fraction is **exactly** zero — a proof, not a simulation.

The measurement is credible because it has a positive control: the same harness, given the real hard
lists, reproduces the committed `assemble` measurements **to six decimals**.

| distractor-slot mixture | random | sibling | retrieval_hard |
|---|---:|---:|---:|
| §7.1 pre-registered endpoint | 0.10 | 0.25 | **0.65** |
| control (`hard` supplied) — reproduces `measurements.json` | 0.100254 | 0.211033 | 0.688714 |
| **what the pilot trained on** | **0.405575** | **0.594425** | **0.000000** |
| **what every `pass@k` was drawn on** (§4.1) | **0.740183** | **0.259817** | **0.000000** |

Realised deviation from nominal is **0.344**, against a gated `mixture_realised_maxdev = 0.0041`.

**Exhaustiveness.** `hard_by_decl`/`hard_negatives` occur in 17 places, **none** in `scmd/train/` or
`scmd/eval/`. No mutation, no `__post_init__`, no subclass, no lazy load; `epoch()` re-clones the
empty dict forever. `_hard_lists` — the only reader of `hard_negatives.json` — has exactly **one**
caller, the S8b measurement pass. There is no by-design statement anywhere: `whitepaper.md:986/1027`,
`gates.toml:1083-1084`, `doc/techreport/sections/02-corpus.tex:132` and `plan/P3-dataset/caveats.md:109`
all describe the annealed mixture as **the training curriculum**.

**Blast radius is 14 production paths**, not the five eval entry points: `eval/cli.py` ×4,
`eval/smoke.py`, and ten `tools/measure/` probes — including **`ambient_baseline.py`**, which
produced GAP-M7-007's ambient-floor result, and **`heldout_loss.py`**.

**On R4's completed arms, state the evidence class precisely.** Both arms recorded `git_dirty = 0`,
and at each recorded `git_sha` the construction in `run.py` is byte-identical to HEAD's;
`git log -S"hard_by_decl" --all` shows the argument was never wired into `ShardSource`, which first
appears after it. That is **provenance-anchored code inspection**. It is *not* an observation of what
the dataloader emitted, because **no run artifact anywhere records a realised tier mixture** — the
17 step keys in `metrics.jsonl` do not include one. Four short-lived 2026-08-11 rows name commits not
present in this repository and could not be checked.

### 4.1 · Every `pass@k` was drawn at curriculum progress 0.0

All four eval entry points call `src.base.epoch(0)` and never `set_epoch`;
`epoch_progress(0, 100) = 0.0` returns `CURRICULUM_START` exactly. So evaluation `BASE` is the
*start* mixture while the final epoch trained on the *end* mixture.

**This does not damage R4's paired comparison** — distractors are pure in
`(run_seed, epoch, example_id)`, both arms used seed 0 and `epoch(0)`, so both saw byte-identical
`BASE` sets and McNemar's discordant-cell test is unaffected. What it damages is **external
validity**: every published `pass@k` was drawn on 74.0% uniform-random distractors.

### 4.2 · This supersedes a pre-registered RED

GAP-M2-012's sibling shortfall — the gate `[S8b]` deliberately refused to widen, with its
`sibling_scope_ladder` and its ceiling arithmetic — is a property of **the measurement pass only**.
In the run that happened, `sibling` realised **0.594** at the endpoint, 2.4× its nominal demand, with
no shortfall to explain. GAP-M2-011 and GAP-M2-012 were separately confirmed **unmoved on v3 to five
decimals** (`k_freq` closed form 0.012472; sibling ceiling 0.222594 against a 0.250155 demand), and
batteries cannot move them: it adds 621 drawable premises of 102,156 (0.6%).

---

## 5 · Labels

### 5.1 · Pointer supervision fell 2.94×, and it is CODE, not corpus

| | corpus_v2 `9831f3a0…` | corpus_v3_pilot `cf260241…` |
|---|---:|---:|
| gold slots | 429,538 | 426,399 |
| **unpointed gold slots** | 19,748 (**4.5975%**) | **57,578 (13.5033%)** |
| rows with gold slots and **zero** pointer labels | 4,620 | **10,980** |

Controlled on a matched population (188,620 rows with identical gold-slot counts, 411,277 slots each
side): 19,088 → 55,554, **24,697 rows worse, 15 better**. Not batteries, not the block population,
not the dep sets.

The crux is an experiment on the **inputs**, not only the code — running the shipped
`dep_occurrences` at HEAD over corpus_v2's own inputs gives **44,660 (10.397%)**, neither figure:

| inputs | shipped | −uncertain | −binder | −both |
|---|---:|---:|---:|---:|
| v2 (`extract_v2`+`deps_v3`) | 44,660 | 44,660 (**no change**) | **19,748** | 19,748 |
| v3 (`extract_v3`+`deps_v3b`) | 57,578 | 44,195 | 33,124 | 19,467 |

- **The local-binder rule (`scmd/tok/align.py:429`, `bb2c307`) is pure code.** Toggling it off at
  HEAD over v2's inputs returns **19,748 / 4,620 bit-exact** with the shipped corpus_v2 shard.
- **The uncertain rule (`align.py:421`, `f7616f7`) is data-gated and contributes zero on v2** —
  `deps_v3` emits no `ambiguous`/`unconfirmed` name lists, and the commit added emitter and consumer
  together. It is **new information exposed by a re-extraction, not a regression**, and should be
  judged on its merits rather than reverted alongside.
- **Corpus content contributes ~nothing, in the good direction**: both rules off, v3 reads 4.5654%
  against v2's 4.5975%.

**The important part, which the count alone hides: the binder rule is deleting TRUE labels.**
`local_binders` (`scmd/lean/deps.py:580`) says in its own docstring that it is *"deliberately
over-collecting"* and **"NEVER load-bearing"** — over-collection is safe in `verify.py` stage 1,
where it can only fail to reject, and is **unsafe in `dep_occurrences`, where it deletes gold
pointer labels**. Of the 23,564 lost slots in declarations carrying elaborator spans, **22,463
(95.33%) name a constant listed in that declaration's own `usedConstants`** — provably real
references. Mechanisms: `_top_level_groups` reads any top-level bracket group without a `:` as a
binder group, so `[TopologicalSpace β]` yields `TopologicalSpace` and a `rw [zpow_natCast, inv_pow]`
inside `stmt_source` yields `inv_pow`.

**(c) Warrant. There is no `unpointed` or pointer-coverage row anywhere in `config/gates.toml`.**
GAP-M4-002's ledger pins 4,620 / 19,748 / 4.60% — and `shard_labels` occurs in exactly two files,
both test fixtures. **No committed code emits it** (the WR-98 shape). The fixture is correct, which
is why nobody would notice it had gone stale by 2.94×.

`usedConstants` is the ready-made discriminator, and `align.py:447` already consults it — it rescues
409 slots.

### 5.2 · The corpus's ambient boundary and the evaluator's disagree

`scmd/eval/cli.py:241` calls `NameUniverse.load(table)` **bare**, so evaluation runs at
`DEFAULT_PREMISE_PREFIXES = ("Mathlib.",)` — `ambient_version` **1** — while the corpus is
`ambient_version` **2**. Of 17 `NameUniverse.load`/`from_rows` sites under `scmd/` and `tools/`,
exactly **one** passes the config's prefixes (`scmd/lean/cli.py:1125`).

Impact: **536 distinct names, 1,156 gold citations, 869 emitted rows (0.452%)** — and the asymmetry
is **total**: all 536 are premises under the corpus boundary and ambient under the evaluator's.

**Direction matters and is the opposite of the intuitive one.** Eval is *more permissive*: a
batteries name in a generated proof is classified ambient, never enters `outside_base`, and is
admitted **free without occupying a slot**. A v3-trained model is scored under a rule where 536 names
it was trained to point at cost nothing — which **inflates `pass@k` against the corpus's own
contract**. `ablate.DepsRemoved` is not a no-op there (it empties `BASE` wholesale) but is
systematically weaker: inlined mathlib names are rejected, inlined batteries names are free.

It does **not** show on gold proofs — over 20,000 rows, stage-1 inadmissibility differs on **exactly
2** (`HomologicalComplex.instFaithfulGradedObjectForget`, `Quot.Subsingleton`, both `Batteries.Logic`)
— because a gold proof's batteries citations are in `BASE` by construction. Only that delta should be
quoted; the absolute counts did not reproduce across two implementations.

**(c)** `[S21].eval_source_pin` pins the eval mathlib **revision**, not the premise **boundary** —
orthogonal axes. `[S21]` declares `ambient_version = 2` and `[S22]` `ambient_version_required = 2`
with no eval carve-out. So the asymmetry **contradicts a gate rather than being sanctioned by one**.

### 5.3 · Sufficiency `1.0` is near-tautological, and four rows violate it today

**This was the review's most attractive positive and it does not hold as stated.**

`scmd/tok/corpus.py:126` `load_deps` is **last-wins on `full_name`**, and `scmd/data/build.py:215`
reads the same collapsed dict — so builder and checker share the defect. `deps_v3b` has **4
duplicate `full_name`s with different modules and different dep lists**, and **5 emitted rows carry
another declaration's `BASE`**, four of them genuine sufficiency violations:

- row 8687 `aux` @ `Pow.Deriv` — proof cites `smul_eq_mul, one_mul, ContinuousLinearMap.smulRight_apply…`;
  `BASE` is `FDeriv.Pow`'s ten `Finset.*`/`pow_*` lemmas. **Zero overlap.**
- row 30670 `SimpleGraph.aux` @ `Copy` — cites `edgeSet_nonempty`; got `Triangle.Removal`'s six.
- row 62910 `inv_eq_of_mul` @ `Group.Defs` — cites `left_inv_eq_right_inv`; got `GroupWithZero`'s three.
- row 94684 `aux` @ `Convex.Intrinsic`; and row 48133 `Real.b_pos` (spurious rather than insufficient).

`gates.toml:730` gates `sufficiency_frac = 1.0` and `SUMMARY.json` reports 0 violations. Five rows of
192,272 is small; the point is that **the gate is structurally blind to this class**, and
`gates.toml:2982` calls the duplicate-name collision *"positionally-handled"* — true of `splits`,
**false of dep assignment**.

Worse, the check is close to a tautology: `build.py:253` constructs `slots` *from* the dep list and
`:285` iterates the same list, so `sufficiency_frac` can only fail if `write_shard` corrupted the
offsets.

**What does hold, on the right population:** over the 426,399 emitted gold citations, **0** fall
outside `("Mathlib.","Batteries.")`, **0** are absent from the env table, **0** are private. (The
483,106 figure names the whole `deps_v3b` artifact, not the corpus.) *Trap for re-derivers:*
`env_names_v1.tsv` has 1,339 duplicate name keys and a naive last-wins dict produces a spurious
out-of-boundary hit on `List.orderedInsert`; `from_rows` routes `p`-flagged rows to
`private_modules` correctly.

`emitted_sorry_count = 0` holds but **near-vacuously** — no substring `sorry` exists in any emitted
row at all, so the atom-lexer-versus-regex distinction the gate was written for is unexercised.

### 5.4 · 7.28% of rows ship an empty `BASE` because extraction failed

**14,002 emitted rows (7.28%) have no `deps_v3b` record at all** — 216 files failed — and
`build.py:215` `deps_by_name.get(name, ())` turns that absence into **zero dependencies** with no
distinct counter. Those rows train labelled as needing no premises while their gold proofs cite real
ones, and `sufficiency_frac` is vacuously 1.0 on every one, because it compares against the same
defaulted `want = 0`.

This is GAP-RUNS-009 recurring in v3, on top of the ~24% genuinely zero-dependency proofs. The
zero-gold stratum is **part extraction failure, not all mathematics** — and `n_no_deps = 60,789`
decomposes exactly: **14,002 no-record + 46,787 empty-record**.

---

## 6 · What is sound, at the same rigour

These are load-bearing and several are stronger than the defects.

**Round-trip and layout survive the second library.** Batteries texts round-trip **2,714 / 2,714**
with **0 `<unk>`**, and the mathlib half reproduces S4's committed `roundtrip_frac = 1.0` over
393,857 texts exactly — which is what licenses reading the batteries row beside it. Across all
**21,099,839** ids in the shipped shard, `UNK_ID = 7` occurs **0** times. Codec markers `↵` and `▁`
occur 0 times in all 8,344 `.lean` files of both libraries, extending `codec.py`'s mathlib-only claim.

**All four S5 gates pass on v3 — first measurement.** `span_alignment_frac` **0.996699** (≥0.995),
`render_exact_frac` **1.0** over 136,989 blocks with 0 errors, `ms16k_over_ly_frac` **0.006864**
(≤0.02), and `span_separable_frac` **1.000000** over **332,343** outermost tactic spans. No tactic
shares a token with another tactic on a two-library corpus — the property §6's masking rests on,
and the best positive in this review.

**Zero leakage is structural.** `assert_no_leakage` (`splits.py:91`) raises *during* the build, so a
non-zero value is unreachable rather than merely unobserved.

**The multi-source refactor did not disturb mathlib's file split.** `file_split_multi` runs
`seed0_split` **inside each source** and unions, rather than shuffling the concatenation — and it
*calls* `scmd.tok.split.seed0_split` rather than reimplementing it. Result: `408/8169 sha 76acfc79`,
**byte-identical to corpus_v2**. The exact hazard the design anticipated did not fire. The global
temporal cut likewise landed on the *identical* timestamp (`2026-03-24T15:19:16Z`) — see §7 for why
that does not survive to 79 sources.

**`K_MAX` still never truncates a gold set** — max 55, `over_k_max = 0` — and it is structural:
`build.py:230-232` **drops** rather than truncates, which is the mechanism that makes
`sufficiency_frac` meaningful at all.

**Contamination across all three splits, first measurement for v3:** union **0.3718%**, `file`
0.2657% (reproducing the shard's own `near_dup_frac` through a strictly smaller train side),
`temporal` 0.1245%, `novel_premises` **0.5825%**. Counts identical to corpus_v2 and **zero offenders
involve batteries**.

**The cross-library gates pass, and the expensive half actually ran.** `cross_library_dup_count = 0`
with `statement_half_ran = true` over 192,263 statements — worth stating because this project's
characteristic failure is a guard that skips and reads as success. `emitted_sorry_count = 0`.
`source_count = 2`, `examples_per_source` mathlib 191,076 / batteries 1,196, summing to every row.
All four are `[S21]` `required_measurements` **never before measured**.

**`novel_premises` lands proportional per source without being told to** — batteries 5.100%, mathlib
4.999% — because it reads dep names and no path at all.

**`gold_in_hard_negatives = 0` over the whole corpus**, not S7's 1,920-target sample: 192,827
targets, **12,340,928 entries**, 0 gold, 0 self-references. And the hard tier is genuinely diverse —
**99.22%** of the drawable universe appears in some list, top-64 share 1.78%. (Both describe an
artifact §4 shows no training run consumed.)

**A v3 training run fails loudly today.** `_corpus_input_check` re-hashes the live inputs and raises,
so the silent-mismatch risk lives in `tools/measure/`, not in the training path.

**Neither source trips either of GAP-M2-016's template detectors** — 0 files over 256 KB, bytes per
theorem within 23% across sources.

---

## 7 · What the 79-source freeze has not been tested for

Every figure above describes two libraries. Three mechanisms get materially worse at 79, and one
breaks outright.

### 7.1 · The temporal split collapses — mathlib would hold out **zero** files

`temporal_split_multi` (`splits.py:296`) takes a **single global cut** over all sources' files sorted
by creation date. Re-running that rule across all 79 declared sources moves the cut
`2026-03-24T15:19:16Z → 2026-06-26T20:17:32Z`, and:

| scenario | files | holdout | **mathlib held out** |
|---|---:|---:|---:|
| all 79, on-disk | 19,662 | 983 | **0 / 8,169** |
| minus the 2 `env-names` failures | 16,704 | 835 | **0** |
| measured emitted-set where measured | 14,865 | 743 | **0 / 7,401** |

**57 of 79 sources contribute nothing**; the holdout is taken over by `linglib` (365), `quantumalg`
(179), `physlib` (79). The `temporal` split would silently stop measuring *"can it prove things
written later"* and start measuring *"can it prove things written elsewhere, in another library's
notation."*

**This is urgent rather than theoretical, and the objection that would have killed it fails.** The
natural rebuttal — that many of the 79 sources do not build (WR-101/102) — describes the **`v3c`**
sweep and is **stale**: the `v3d` sweep shows **79 of 79 sources have their own oleans built and 77
of 79 pass `env-names`**. Only `linglib` and `utils` fail, and `linglib` fails with 2,949/2,949
oleans present — a REPL header-resolution failure, not a missing build. Robustness: mathlib's pin has
newest file `2026-06-13`, **1,625 non-mathlib files are newer**, and mathlib stays at zero down to a
realised yield of **~0.5** (~0.8 excluding linglib and the seven zero-decl sources) against a
measured median yield of **0.904**. Corroborating: **21** sources have ≥90% of files newer than the
current cut; **18** have none newer.

**Nothing can catch it.** `assert_no_leakage` passes, `test_frac` still lands near 5% of files, the
`basis` string is free text explicitly never parsed, `shard.temporal_test_frac` is report-only by
pre-registration — and **`temporal_split_multi` has no test at all**. Its docstring (`:274-278`)
argues for a global cut on the grounds that *"recency is comparable across repositories"*, which is
sound when histories overlap and is what fails here.

Compounding it: `--no-renames` (`splits.py:221`) is correct for mathlib and inverts for a repo whose
directory was renamed wholesale — **29 of 79 sources have ≥50% of dated files on a single timestamp,
12 at 100%**. Mis-dating makes files look *newer*, and a global cut selects the newest.

### 7.2 · The alias mechanism scales with every source added

§3 cost 0.93% of the corpus from five lines in one library, because the bank was never rebuilt over
the widened universe. Nothing prices this before a build and nothing bounds it after.

### 7.3 · Three guards are structurally inert at two sources

`cross_library_dup_count = 0` is honest but a **weak test of its own hazard**: batteries is a
*dependency* inside mathlib's lake workspace, so the two share one import closure and Lean refuses
duplicate declarations — the name half is structurally zero, not measured zero. The gate was written
for the `ForMathlib/` upstreaming vector, which is untested until a downstream project with a staging
subtree is in the build. Likewise `_name_pool` reads exactly **one** env-names table, adequate here
only because batteries is inside `import Mathlib`; and `NameUniverse.from_rows` resolves public-name
collisions **last-wins**, currently inert because a single-`import Mathlib` dump produces none.

### 7.4 · Per-source holdout adequacy is already marginal

Batteries' held-out sides are **1 file** (`temporal`) and **2 contributing files** (`file`). Any
per-library claim rests on that.

---

## 8 · Five instruments silently read the wrong corpus

Not two incidents — one pattern. `ambient_baseline.py:175`, `gold_render_check.py:96`,
`premise_frequency.py:81`, `holdout_contamination.py:64` and `missing_gold.py:85` all pass
`Namespace(host=cfg.name, records="", deps="")`, so `_corpus_inputs` (`scmd/data/cli.py:556-558`)
falls back to `EXTRACT_DIR = "extract_v2"` / `DEPS_DIR = "deps_v3"` (`scmd/lean/corpus.py:87-88`) —
**corpus_v2's artifacts** — regardless of `--shard`.

Demonstrated, both directions:

- `premise_frequency.py --shard corpus_v3_pilot` reports **421,306 citations / 104,480 premises**
  against a true **426,399 / 105,619**, exit 0. Gini reads 0.6322 against 0.6321 and top-64 8.06%
  against 8.08% — **the error is invisible in exactly the headline figures**. `_corpus_inputs` is
  called *before* `ShardReader`, so no manifest field can reach it even in principle.
- `holdout_contamination.py --shard corpus_v3_pilot` renders **191,067 of 192,263** statements,
  dropping **exactly the 1,196 batteries rows**, exit 0. It also loses **1,073 train-side
  statements**, so the near-dup *numerator* can be understated too. It hides at `splits.py:454`
  `if d not in statements: continue`, which shrinks the denominator.

**The licence this costs.** `doc/lean-dataset-review.md` calls the two-instrument agreement at
429,538 *"the licence for everything below."* That licence **does not transfer to v3** — the shipped
instruments disagree there. It was re-established by hand for this review (426,399 from the shard's
ragged offsets and from a `deps_v3b` join, no shared code), but no committed instrument reproduces it.

**A fix exists and is cheap.** The v3 manifest already carries `extra.records_sha` and `deps_sha`.
Every one of these tools could refuse on mismatch instead of silently reading the wrong extraction.

---

## 9 · What did not survive verification

Recorded because a later reader cannot reconstruct it, and because an unbalanced review is not
trusted on its negatives.

- **"Five alias lines caused 89.7% of the loss"** — the four per-alias row counts overlap and were
  summed as disjoint. True union **1,567 = 87.54%**; the batteries widening overall explains 90.28%;
  **~9% of the loss has no batteries name at all** and is an unrelated co-occurring cause.
- **"60.6% of batteries files produce zero declarations, so batteries is under-extracted"** —
  counts right, inference wrong. **90 of those 106 files legitimately contain no theorems**
  (`def`/`instance`/tactic/`macro` shims; batteries is partly a tooling library). Only 16 are
  genuinely under-extracted, and **the mechanism is ours**: all 74 `ok=False` files are zero-Decl,
  59 failing on `Unknown identifier CoreM` — the REPL-dump shape `b6626e8` already names. The honest
  figure is **batteries theorem coverage 87.9% against mathlib's 99.66%**.
- **"`pp_type` carries the out-of-vocabulary codepoints"** — fabricated. They appear in
  `stmt_source` (12 decls) and `proof_source` (3), and in `pp_type` **zero** times. `❰`/`❱` occur
  **38** times in `ProofWanted.lean`, not 40.
- **"1,205 slots leak the source keyword"** — the count is **1,211** (a `noncomputable abbrev`
  category was dropped; `1,211 − 6 = 1,205` confirms it), the stated denominators reproduce from no
  identifiable universe, and the figure that matters is the **shipped** one: **1,109 distinct slots /
  3,935 instances of 426,399 = 0.923%**.
- **"…which partly defeats the S8b name randomisation"** — as a *gate* claim, refuted: no gate
  promises a name-free slot body, and `slot_text_style = "SOURCE"` is pre-registered. It lands only
  against the project's own narrowest phrasing (`whitepaper.md:1225`, *"no training instance
  associates a real mathlib name with its statement"*), where **139 of the 1,211 leak the full dotted
  name**. The exposed text is `doc/techreport/sections/02-corpus.tex:57`, which drops the qualifier
  and says randomisation *"closes the name-memorisation channel by construction."* A defect in an
  unqualified claim, not in the corpus.
- **"26.7% of `retrieval_hard` is a sibling, so GAP-M2-012 is half a labelling artifact"** — the four
  percentages are exact and the draw-order mechanism was *strengthened* (a controlled toggle shows the
  ban effect is **100%** of the 0.011074 ceiling gap, not "plausibly"). But the governing predicate is
  sibling-*pool* membership (**0.1661**), not namespace (0.2669), and the 26.7% → 0.011074 bridge is
  off by ~10× as a proportional prediction. "Half" also understates: relabelling more than **fully**
  covers the shortfall. All of it is superseded by §4.2 anyway.
- **"batteries rows are 4× more automation-heavy"** — arithmetically right under one reconstruction
  and fragile: the 7.44% rests on **63 `by grind` proofs**, and neighbouring definitions collapse the
  gap to 1.45× or 1.23×. Quoted here only with that stated.
- **"the boundary control is a same-code control"** — refuted as a *warrant*; the conclusion survives
  on set equality instead (§2).
- **"GAP-M2-013's leak is eval contamination, since corpus_v2"** — it is **coverage**, not
  contamination (the held-out file contributes exactly 2 declarations and both are the twins, so
  nothing's score can be inflated), and it dates from **corpus_v1**. Census is **8** duplicated names
  / 9 extra rows; CLAUDE.md's "9 duplicate names" is loose.
- **"the unpointed regression is two code commits"** — 65.9% pure code, 35.4% code×data interaction,
  **0% corpus**. The uncertain rule contributes **zero** on corpus_v2 and is new information exposed
  by re-extraction, not a regression.
- **Non-findings, checked and dismissed:** `AMBIENT_VERSION = 1` in `schemas.py` is correct per
  caveat 12; `node1-v3.toml` parses to exactly 79 sources (the 3 extra greps are commented out).

---

## 10 · Proposed actions

An action that would move or add a threshold is a **proposal, never a step**, and the window for
pre-registering it must still be open. `plan/P10-corpus/AMENDMENT-2026-08-15.md` is the worked
precedent.

| # | action | cost | unblocks | needs a gate? | owner |
|---|---|---|---|---|---|
| A1 | Decide what `retrieval_hard`'s absence means for every published `pass@k` and for R4's arms (§4) | decision; re-runs are days | every claim about `BASE` composition | **yes** — `[S8b]` gates a mixture no run used | **maintainer** |
| A2 | Wire `hard_by_decl` into `ShardSource.from_host`, or record in writing that training omits the tier | ~1 h + a v3 `hard_negatives` build (~80 min) | A1 | no (code) | working thread |
| A3 | Record a realised tier mixture per run | ~2 h | makes A1 observable rather than inferred | no | working thread |
| A4 | Re-decide the temporal split before the 79-source freeze (§7.1) | ~1 day design | the `temporal` split meaning anything at 79 sources | **yes** — per-source cut or floor is a new rule | **maintainer** |
| A5 | Add a test for `temporal_split_multi` | ~2 h | A4 | no | working thread |
| A6 | Stop `dep_occurrences` consulting `local_binders`; use `usedConstants` (§5.1) | ~3 h + rebuild | 24,912 slots of true pointer supervision | no (restores prior behaviour) | working thread |
| A7 | Make the five `_corpus_inputs` tools refuse on `records_sha`/`deps_sha` mismatch (§8) | ~2 h | trusting any v3 measurement | no | working thread |
| A8 | Reconcile the evaluator's premise boundary with the corpus's (§5.2) | ~4 h | `pass@k` meaning what `[S21]` says | **yes** — `[S21]`/`[S22]` declare `ambient_version = 2` with no eval carve-out | **maintainer** |
| A9 | Fix `load_deps`' last-wins collapse (§5.3) | ~2 h + rebuild | `sufficiency_frac` meaning what it claims | no | working thread |
| A10 | Correct S4's `tok.unk_ms16k` prose: 456 is the seed, the alphabet is 1,459 (§6) | ~30 min | predicting whether source #3 is `<unk>`-safe | no (prose) | `stage-audit` |
| A11 | Add an `<unk>` counter to `BuildStats` **and** a one-pass scan of emitted arrays | ~1 h | catching an out-of-alphabet source at 79 | no | working thread |
| A12 | Correct `02-corpus.tex:57`'s unqualified name-memorisation claim (§9) | ~15 min | — | no (prose) | `techreport-sync` |
| A13 | Update GAP-M2-013's ledger: coverage not contamination, since corpus_v1, condition already met | ~30 min | — | no (ledger) | `stage-audit` |
| A14 | Rebuild `hypo_v1` over the widened premise universe before the freeze (§3, §7.2) | REPL hours, node1 | the alias-drop mechanism at 79 sources | no | working thread |

**A11 is worth proposing where the per-cause label-drop counters were not.** Those are build-side
and produce no number until a rebuild the pre-flight refuses; here the *check* half is free — a
one-pass numpy scan of the emitted arrays costs seconds and needs no rebuild.

**Deliberately not proposed:** re-running the 79-source build to measure any of this. It is hours,
it changes `corpus_id`, and A4/A8 should be decided first — a build under an unresolved temporal rule
and a mismatched eval boundary would have to be discarded.

---

## 11 · Fragility register

**Which code must not change without measuring the corpus again.** Ranked by silence × blast radius.

### FR-1 · `hard_by_decl` reaching the training loop
**Code:** `scmd/train/run.py:717-719` — the `ScmdDataset(...)` keyword list; `scmd/data/dataset.py:81`
`self.hard_by_decl = hard_by_decl or {}`.
**Holds:** §7.1's curriculum endpoint, 0.65 of distractor slots. Realised: **0.000000**.
**Silent failure:** already occurred, across every run in the store. An absent keyword becomes an
empty dict becomes an empty pool becomes a shortfall becomes a redistribution — every step a
designed, log-free path. `TierDraw.shortfall` records it and nothing in the loop reads `TierDraw`.
**Guarded by:** nothing. `test_the_retrieval_hard_tier_draws_only_from_the_precomputed_list` passes a
list explicitly; no test constructs a production `ShardSource` and inspects tier composition —
`test_train_run.py:306` calls `from_host` *"the classmethod nobody runs in the `unit` tier."*
Deleting the argument from `cli.py:1122` goes red; from `run.py` it is a no-op, because it was never
there.

### FR-2 · `dep_occurrences`' demotion ladder
**Code:** `scmd/tok/align.py:411` (tactic head), `:421` (uncertain), `:429` (**local binder**),
`:436` (`ambiguous` → bare `continue`), `:443/:448`.
**Holds:** pointer supervision — **57,578 of 426,399 gold slots unpointed (13.50%)**,
`cf260241367513e2`. Only the uncertain branch reaches a counter, and it counts occurrences of the
*smaller* cause.
**Silent failure:** widening any branch deletes gold pointer labels wholesale. `sufficiency_frac`
stays 1.0, `n_emitted` stays put, `render_exact_frac` stays 1.0, and **`corpus_id` does not move,
because the code is not hashed**. This already happened undetected between v2 and v3, at 2.94×.
**Guarded by:** `tests/unit/test_missing_gold.py` — which asserts **corpus_v2's** literals from a
fixture **no committed code emits**. It cannot go red on a v3 regression because it never reads a v3
shard. Effectively unguarded, and there is no `unpointed` row anywhere in `gates.toml`.

### FR-3 · The premise boundary is a parameter at one call site and a default at sixteen
**Code:** `scmd/lean/ambient.py:88` `DEFAULT_PREMISE_PREFIXES`; the sole prefix-passing caller is
`scmd/lean/cli.py:1125`. `scmd/eval/cli.py:241` and every `tools/measure/*` use the default.
**Holds:** 869 emitted rows carry a `BASE` slot the evaluator treats as ambient.
**Silent failure:** every source added widens the corpus boundary and **not** the evaluator's.
`sufficiency_frac` stays 1.0 by construction, admissibility becomes monotonically more permissive,
`pass@k` inflates, `DepsRemoved` weakens. At 79 sources the affected mass is ~60× the pilot's 0.45%.
**Guarded by:** nothing executable. `[S21].do_not_proceed_if` states the property in prose, and
`test_every_stop_condition_names_a_live_instrument` checks that the clause *names* an instrument, not
that the boundaries agree.

### FR-4 · The trailing dot in `premise_prefixes = ["Batteries."]`
**Code:** `config/hosts/node1-v3.toml:68`, consumed at `scmd/lean/ambient.py:284`
`m.startswith(self.premise_prefixes)`.
**Holds:** `BatteriesRecycling`'s 1,514 deprecation-pen names stay in `A`; 0 emitted rows from it.
**Silent failure:** writing `["Batteries"]` admits **+1,012 public names** — a deprecation holding pen
becoming citable `BASE` material. `str.startswith` accepts either; nothing errors, nothing logs, the
corpus gets slightly bigger and entirely plausible. `CorpusSource.prefixes` supplies the dot
correctly (`paths.py:177`); the hazard is exactly the hand-written override.
**Guarded by:** **nothing.** `BatteriesRecycling` appears in the entire repo only at
`plan/P10-corpus/caveats.md:169`. No test asserts a premise prefix ends with `.`.

### FR-5 · `_corpus_inputs`' empty-string fallback, in five tools
**Code:** `scmd/lean/corpus.py:87-88` (`extract_v2`, `deps_v3`) reached via `scmd/data/cli.py:556-558`
from `ambient_baseline.py:175`, `gold_render_check.py:96`, `premise_frequency.py:81`,
`holdout_contamination.py:64`, `missing_gold.py:85`.
**Holds:** every citation, contamination and ambient-floor figure any of them produces.
**Silent failure:** demonstrated in both directions (§8). Exit 0, plausible numbers, no `corpus_id`
in the output to catch it. `ambient_baseline.py` carries this **and** FR-1, so GAP-M7-007's ambient
floor has two independent defects.
**Guarded by:** fixtures pinned to corpus_v2, which pass forever precisely because `deps_v3` is the
*correct* join for corpus_v2.

### FR-6 · `load_deps` is last-wins on `full_name`, and the sufficiency check shares the dict
**Code:** `scmd/tok/corpus.py:126`; consumed at `scmd/data/build.py:215` and re-read by the check at
`:343-356`.
**Holds:** `sufficiency_frac = 1.0`. **Already violated on 4 rows** (§5.3).
**Silent failure:** a declaration whose name collides inherits another's `BASE`; builder and checker
agree because they read the same collapsed dict. Any change to record ordering moves which twin wins,
with no id and no count changing.
**Guarded by:** the gate itself, through the same defective function. `gates.toml:2982` asserts the
collision is *"positionally-handled"* — true of `splits.py:820`, false here.

### FR-7 · No corpus artifact records the code revision that produced it
**Code:** `deps_*/SUMMARY.json` and `run.log` record `repl_commit` and host; **no git sha**.
**Holds:** every code-versus-boundary attribution, including §2's.
**Silent failure:** two artifacts built at different HEADs are indistinguishable from two built at
the same one. Both `deps_v3b` and `deps_v3n_ctrl` are **resume** builds whose bulk came from unlogged
earlier sessions, and `deps_v3n_ctrl` is a self-declared INCOMPLETE run — neither fact is visible in
its `SUMMARY.json`'s headline fields. The first attempt to date them by wall-clock reached the wrong
conclusion.
**Guarded by:** nothing.

### FR-8 · `drop_degenerate_proofs` is off for mathlib and batteries and on for all 77 others
**Code:** `config/hosts/node1-v3.toml` — set on every acquired source, absent on the two the pilot is
made of.
**Holds:** 19,290 `rfl` rows (**10.03%**), 3,727 one-word-automation rows (3,726 of them zero-gold),
28,611 rows both zero-gold and ≤3 tokens.
**Silent failure:** flipping it on for mathlib deletes ~10% of the corpus with no error; leaving it
off for a later source admits a generated `rfl` family. Aggregate length and namespace statistics stay
plausible either way — proof p50 is 11 tokens with or without.
**Guarded by:** nothing. GAP-M7-007 measures the *consequence* (a zero-parameter policy closes
26.50% of held-out targets) and nothing keys back to the corpus.

### FR-9 · `--no-renames` transfers mathlib's dating policy to every acquired repo
**Code:** `scmd/data/splits.py:221`.
**Holds:** every file-creation date, hence the whole `temporal` partition.
**Silent failure:** a wholesale rename or squashed initial commit collapses a library onto one
timestamp, always **newer** than truth — 29 of 79 sources already, 12 at 100%. Combined with FR-10,
a squashed young repo can take the entire temporal holdout. `file_creation_dates` returns a full,
well-formed dict; nothing looks at its entropy.
**Guarded by:** nothing — only offset *parsing* is tested (`test_corpus_sources.py:819`).

### FR-10 · The global temporal cut has no per-source floor
**Code:** `scmd/data/splits.py:296` `cut = len(keyed) - len(keyed) // divisor`.
**Holds:** `shard.temporal_test_frac` and every held-out-by-date claim.
**Silent failure:** measured — at 79 sources **mathlib contributes 0 of 8,169 files**. The split still
holds out ~5% of files, `assert_no_leakage` passes, and the only visible trace is the `basis` string,
which `splits.py:65` declares free text and never parses.
**Guarded by:** nothing. **`temporal_split_multi` has no test at all.**

### FR-11 · The BPE alphabet is a side effect, and the gate pins the seed
**Code:** `scmd/tok/train_bpe.py:152-154` — `BpeTrainer(…, initial_alphabet=…)` with **no
`limit_alphabet`**.
**Holds:** `<unk> = 0` at every layer of `cf260241…`, because the realised vocabulary carries
**1,459** single-character tokens — mathlib's entire 1,457-codepoint alphabet plus `↵` and `▁`.
Verified: `1,459 + 14,917 merges + 8 specials = 16,384`, `byte_fallback: false`.
**Silent failure:** adding `limit_alphabet=458` — a natural "make the code match
`[S4].initial_alphabet = 456`" cleanup — collapses the alphabet to the seed. `tok.initial_alphabet`
still reads 456 and **passes**; the holdout `unk` rows are computed over the same mathlib the alphabet
came from and stay 0. **1,001 of the 1,459 realised members are not in the seed**, and 16 holdout
codepoints (139 occurrences) lie outside it — a BPE merge can never introduce a codepoint, so those
would become id 7, ship in the shard, and decode to the literal string `<unk>`.
**Guarded by:** nothing that can fail. `[S4].unk_rate_max = 0.0` is evaluated over `records.jsonl` at
the **v2 default path** (FR-5), and `[S21]` declares no `tok.*` measurement at all.

### FR-12 · No `<unk>` counter exists on the build path
**Code:** `scmd/data/build.py:74-79` `BuildStats`; `count_unk`/`UNK_ID` occur **zero** times in
`scmd/data/`, `scmd/train/`, `scmd/model/`, `scmd/eval/`, `scmd/lean/`, `scmd/report/`.
**Holds:** 0 `UNK_ID` over the shard's three arrays.
**Silent failure:** batteries **already carries three codepoints outside the vocabulary** — U+200C,
and `❰`/`❱`, which `Batteries/Util/ProofWanted.lean:68` makes *legal Lean term syntax*
(`syntax … "❰" ident "❱" : term`). They reach 13 declarations and no slot, held out by three unrelated
accidents. Encoding `'❰foo❱'` through the real artifact yields `<unk>foo<unk>` — round-trip **FALSE**,
text unrecoverable. `n_uncodable` counts codec refusals, a different thing.
**Guarded by:** nothing. The existing guard is a **declaration-kind filter, not a charset filter**.

### FR-13 · `_KEYWORDS` is a closed list against an open grammar
**Code:** `scmd/data/premise.py:72`, consumed at `:148-156`.
**Holds:** 110,205 of 111,410 slots render as `<name> <binders> : <type>`.
**Silent failure:** already failing on **1,211** render-universe slots / **1,109 shipped slots
(0.923%)**. `_KEYWORDS` has `"protected theorem "` but not `"protected def "`, so the keyword loop
misses and the drop-the-written-name loop eats the **modifier** instead — leaving the real name
visible (`Finset.prod` → `<random-name> def prod [CommMonoid M] …`). Modifiers seen: `protected`
1,003, `noncomputable` 148, **`public` 59**, `scoped` 1. Any new Lean modifier widens it, and the
output is a *plausible-looking* slot that no string metric moves.
**Guarded by:** nothing. `render_exact_frac` concerns the proof rendering; `names.collision_count`
checks the randomised pool, not whether the source name survived beside it.

### FR-14 · `hypo_v1`'s sha is folded into `corpus_id`; its **coverage** is not checked
**Code:** `scmd/data/build.py:233`.
**Holds:** bank 109,370 names against 111,730 distinct cited premises; 2,142 blocks dropped, 85.2% on
Batteries names.
**Silent failure:** every boundary widening admits names the bank has never rendered; the block is
dropped, an ungated counter increments, `emit_frac` moves 0.9792 → 0.9697, and nothing reads it.
**Guarded by:** nothing — `n_unrenderable_premise` is in no `required_measurements` and has no
threshold.

---

## 12 · The one thing a reader should take away

**The corpus machinery is sound and the corpus is honest; what is not sound is the layer that reads
it.** Sufficiency, leakage, round-trip, span separability, `K_MAX` headroom, the cross-library gates
and the per-source file split all hold — several verified more strictly here than the gates require,
and the ambient widening does exactly what `[S21]` demanded, provable to 64 hex characters.

The defects are almost all in *consumers and instruments*: a training loop that never received the
distractor tier the whitepaper calls the largest risk to validity, an evaluator scoring v3 rows under
v2's ambient boundary, five measurement tools silently reading corpus_v2, a label pass deleting true
pointers with a helper whose own docstring says it must never be load-bearing, and a sufficiency check
that shares its defect with the builder it checks.

And the corpus itself is not yet the thing the plan describes. `corpus_v3_pilot` is 99.4% mathlib. It
cost 1,783 mathlib rows to gain 1,196 batteries ones, because five `alias` lines crossed an ambient
boundary no gate watches. At 79 sources that mechanism scales, the temporal split stops being
temporal, and three of the guards that read clean here are structurally inert at two sources. **The
time to decide those is before the freeze, not after the build.**
