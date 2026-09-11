# What makes a good SCMD training example — the criteria, and what warrants each

**2026-08-20, amended 2026-08-21 · commit `1113108` · host node1 · corpus_v2 `9831f3a0501bc66a` ·
corpus_v3 `4495a6dfe922184d` · instrument `tools/measure/example_quality.py`**

**Amendment 2026-08-21:** C2 gains its strictly stronger form (C2′) from another session's
gold-control finding, re-derived here before adoption. It converts C2 from a ceiling argument into a
per-row admission criterion, adds the C1 x C2' disjointness result (the two screens compose; the
usable evaluation universe is 130/200), records that option 2 of C2′'s fork is not expressible in
the current data model plus the `corpus_id`-vs-digest hole that exposed, separates C1-as-ground-truth
from C1-as-proxy, and adds P6 and P7. **Amended again 2026-08-22** with S29's measured partition
(`60cf8d31e82dc1a6`) and the 109x pass@1 price of pointer-blindness.
`doc/gold-control-ceiling.md` is the source for C2'; nothing else in this document moved.

Specification and analysis, not evidence. `tools/measure/` cannot satisfy a `required_measurement`
(WR-45), so nothing here is evidence and nothing here moves a threshold. Every proposed cap in §5 is
a **proposal requiring pre-registration before a v4 shard exists** — this project's central rule, and
the reason this document precedes any build.

**Why it exists.** The maintainer's v4 direction asks for *a priori* statement/proof/definition
quality criteria grounded in the pilot runs, the v2/v3 measurements, and common sense. The evidence
for those criteria was already in the project — spread across GAP-RUNS-006, GAP-M4-002, GAP-M7-007,
GAP-M2-016 and four `tools/measure/` fixtures — but **it existed only as corpus-wide scalars.** There
was no per-example quality flag anywhere, in corpus_v1, corpus_v2 or corpus_v3. This document states
the criteria; `tools/measure/example_quality.py` computes them per row.

---

## 1 · A criterion here is a stratification axis and a cap — never a filter

This is a constraint, not a style preference, and it is stated by the project's own ledger.
GAP-RUNS-006's fix clause refuses outright removal of the zero-gold class:

> *"a prover must learn that some goals need no premise, and removing them trains a model that
> always points."*

So every criterion below is an axis to **sample along**. The failure mode a filter creates is
symmetric to the one it fixes, and the corpus already demonstrates both directions: 31.5% zero-gold
rows produce a model whose accepted proofs are 50/83 the literal string `rfl`, while a corpus with
*no* zero-gold rows would train a model that cites a premise for a goal that needs none.

The second constraint is comparability. `ambient_version` is 1 for corpus_v2 and 2 for corpus_v3, and
`[S21]`'s gate text makes the consequence a rule rather than a caveat: *"two runs under different `A`
are not comparable"*. Any v4 that keeps `ambient_version = 1` can be compared to corpus_v2's
accumulated evidence; one that does not, cannot. Criteria are cheap; a new ambient theory is not.

---

## 2 · The instrument

```bash
python tools/measure/example_quality.py --shard corpus_v3                   # ~10 s
python tools/measure/example_quality.py --shard corpus_v2 \
    --records /data/scmd/corpus/extract_v2/records.jsonl \
    --deps    /data/scmd/corpus/deps_v3/deps.jsonl                          # ~5 s
```

It writes per-row vectors (`--rows out.npz`) and the aggregate JSON. **It resolves its inputs by
content hash and refuses to guess** — corpus_v3's manifest carries `records_sha`/`deps_sha`, so the
pass hashes candidates and selects the match; corpus_v2 predates the field, so it refuses to pick a
default and demands explicit paths. That is the direct fix for the defect
`doc/corpus-review-2026-08-15.md` §8 found in five shipped instruments, which read corpus_v2's
extraction under a corpus_v3 `--shard`, exit 0, with the error invisible in the headline figures.

**Eight corpus_v2 figures reproduce committed values from independent instruments exactly**, and
`tests/unit/test_measure_example_quality.py` asserts each against the fixture that already carried
it: `gold_slots` 429,538 · `zero_gold` 60,746 · `no_deps_record` 13,926 · `zero_gold_genuine` 46,820
· `rows_with_slots_but_no_pointer` 4,620 · `unpointed_gold_slots` 19,748 · `slots_at_cap` 13,801 ·
`rows_with_a_capped_slot` 11,308. The last is the sharpest: `corpus_shape.py`'s docstring records its
first draft reporting 13,717 there because `np.add.reduceat` mishandles empty groups. Landing on
11,308 is evidence that the *grouping* is right, not merely the total.

---

## 3 · The criteria

### C1 · The statement is not closable by a constant tactic — **strongest, and unapplicable directly**

**Evidence.** GAP-M7-007: a zero-parameter policy closes **53 of 200** held-out targets (0.2650);
`by aesop` alone closes 45. Decomposed, the pilot scores **0.34434** on the 53 reachable and
**0.01701** on the 147 complement — a **20.2×** ratio. And the *behaviour* differs, not just the
score: on hard targets accepted proofs cite `BASE` **75.3%** of the time at median 28 chars, against
**26.7%** and 3 chars on reachable ones. This is already the project's ranking key —
`tests/fixtures/main150m_eval_prereg.json` names *"C1 verified pass@32 on the AMBIENT-COMPLEMENT
stratum"* as `ranking_key.primary`.

**Why it cannot be applied as a filter.** Measuring it is 15 tactics × 257,349 rows at ~6.7 s/target
≈ **480 CPU-days** of REPL. The corpus-scale criterion must be a proxy.

**The proxy, and its measured error.** `single_atom_proof OR zero_gold`, calibrated against the
53-name ground truth over the **200 scored targets** (not over the 53, which would make precision 1.0
by construction — a bug this pass shipped with for one run and which
`test_the_ambient_proxy_is_scored_against_all_200_targets_not_only_the_53_reachable` now prevents):

| | |
|---|---:|
| precision | **0.6032** |
| recall | **0.7170** |
| true / false positive | 38 / 25 |
| false negative | 15 |

So the proxy finds about 72% of ambient-reachable targets and about 40% of what it flags is not one.
**That error must be carried wherever the proxy is used.** A cap set on it is a cap on a noisy
estimate, which is an argument for capping gently and for spending the REPL on a stratified *sample*
to sharpen the estimate rather than on the whole corpus.

### C2 · `n_gold ≥ 1`, and the gold premises are actually present

**Evidence.** Two independent measurements. Gold-control ceilings differ structurally —
**0.9489** on has-gold rows against **0.8413** on zero-gold — so on zero-gold rows even a perfect
model is scored against a lower bar. And `deps_removed_floor = 0.907582` over the 135,699 eligible
rows says the has-gold population genuinely load-bears on `BASE` for ~91% of its members, which is
the closest thing the project has to a per-example *"this example tests selection"* predicate.

**The stratum splits, and the halves are not alike.** Of corpus_v2's 60,746 zero-gold rows,
**46,820 are genuinely zero-dependency** and **13,926 have no `deps.jsonl` record at all** —
GAP-RUNS-009's `instance`-keyword population, whose gold proofs cite real premises and which are
therefore **unsolvable by construction**. The first half is legitimate corpus and must be capped, not
cut. The second half is a defect and should be repaired at the extraction (the `deps_v4` /
`--population elaborator` route), not filtered.

#### C2′ · The strictly stronger form: is every constant the *verifier charges* in `BASE`?

*Added 2026-08-21 from `doc/gold-control-ceiling.md` (another session's finding, re-derived here
before adoption — failing sets 17/16/17/16 across four gold-controls, intersection 16, union 17,
stability **0.941**, and 12 of 17 carrying `outside_base`).*

C2 as stated above is warranted by gold-control *ceilings* — the same instrument, one level less
sharp. The sharper question is available and has been measured: **`--gold-control` replaces the
sampler with the identity on `batch["proof"]`, hands the harness the known-correct mathlib proof, and
it still fails on ~8% of targets.** Of those, **12 of 200 = 6.0% (Wilson 95% CI [3.0%, 9.7%]) fail
because the gold proof cites constants the extractor never put in `BASE`.**

**Why `sufficiency_frac = 1.0` cannot see it.** `sufficiency_violations`
(`scmd/data/build.py:474`) compares **slot count to dep count** — "did every dep the extractor found
get a slot". That is answerable only in the extractor's own terms, so it is 1.0 substantially by
construction. It and the gold-control are not in contradiction; the build's check simply cannot pose
the stronger question. **A corpus can be green on sufficiency and still ship rows no rule-abiding
model can solve.**

**It is deterministic, not variance.** 16 of 17 failing targets are identical across two model tiers
(47M/145M), two vocabularies (ms16k/ms32k) and three checkpoints. The model contributes nothing, so
this is a fixed property of those corpus rows and of the verification path.

**The failures concentrate in `instance` declarations**, and what is missing is what typeclass
resolution and category-theory automation charge — `Category.assoc`, `Category.comp_id`,
`CompactSpace`, `Valued.v`. That is the documented `deps`-vs-`usedConstants` divergence, the same
mechanism as R7 and the 97,393-lemma default simp set. Three failures are stamped
`correct_but_inadmissible`: **Lean accepts the proof and the admissibility rule rejects it.**

##### C2′ is mostly not a new population, and the instrument now says so per row

Integrating this criterion rather than merely recording it produced a result that changes what to do
about it. Decomposing the 12 against flags the assessment already computes:

| of the 12 BASE-incomplete targets | count |
|---|---:|
| have **no `deps` record** (GAP-RUNS-009's class) | **9** |
| carry the **`instance`** keyword | **9** — the same 9 |
| **residue: neither** | **3** |

The residue is named, because three rows is small enough to name:
`CategoryTheory.CartesianMonoidalCategory.associator_hom_fst`,
`CategoryTheory.InjectiveResolution.isoRightDerivedObj_inv_naturality`,
`FirstOrder.Language.age.fg_substructure`.

And the reason those two flags coincide is not a coincidence of this sample. Measured corpus-wide by
`example_quality.py`, **`is_instance` and `no_deps_record` are the same population**:

| | corpus_v2 | corpus_v3 |
|---|---:|---:|
| `is_instance` | 13,925 (7.22%) | 16,838 (6.54%) |
| `no_deps_record` | 13,926 (7.22%) | 16,842 (6.54%) |
| instance **with** a deps record | **0** | 1 |
| no-deps-record **not** an instance | **1** | 5 |

On corpus_v2 *every* instance declaration lacks a deps record and exactly one no-record row is not an
instance. `test_is_instance_and_no_deps_record_are_the_same_population` pins it with a
symmetric-difference bound so a rebuild that pulled them apart would go red.

**What that does to the fork below: it collapses from three options to two.** "Exclude `instance`
declarations as TARGETs" and "repair GAP-RUNS-009" are not alternatives — they are the same action
described from two sides. And it re-scales the finding honestly: the headline is **6.0% of the
pinned set is BASE-incomplete**, but **1.5% (3 of 200) is BASE-incomplete for a reason this corpus
does not already flag.** Those two numbers are very different inputs to a v4 decision, and only the
second is new.

##### The static proxy for C2′ is REFUTED, and the negative result is pinned

The obvious way to make C2′ a corpus-scale flag is `usedConstants − ambient − BASE > 0`. It does not
work, and `scmd/lean/verify.py:527-552` says why: the verifier resolves **atoms written in the
proof** (`ident_atoms` over the proof's character range) and consults `usedConstants` only to
disambiguate them. `usedConstants` is a much larger set — a `simp` proof charges constants whose
names never appear in the text — so the flag fires indiscriminately. Measured on the 190 scoreable
pinned targets:

| threshold | precision | recall |
|---|---:|---:|
| ≥ 1 | 0.031 | 1.000 |
| ≥ 10 | **0.040** | 1.000 |
| ≥ 20 | 0.040 | 0.667 |

No threshold rescues it, and recall is misleading anyway — only 3 of the 12 are scoreable at all,
because the other 9 have no spans or no deps record. **C2′ needs Lean and cannot be had statically.**
Pinned as a negative result in `test_the_used_constants_proxy_for_c2prime_does_not_work` so the next
session does not spend an afternoon rediscovering it.

**Direction of the bias, so it is weighed correctly: harder, not easier.** An unwinnable row is a
floor on pass@k common to both arms and cancels in a paired comparison, so R4-style contrasts are
unaffected. It corrupts only **absolute** pass@k claims, by roughly 8 points — any figure from these
corpora should be read against a ceiling of **~0.92**, not 1.00.

**The fork this forces, and it is TWO implementable branches plus one that needs a schema change
first.** It is usually written as three equal options; it is not.

1. **Widen `BASE`** to what elaboration charges — larger `K`, and `BASE` stops being "the
   source-level dependency set", which is a change to what §3 promises. *Implementable;*
   `ambient_version` stays 1, so comparability with corpus_v2 survives.
3. **Exclude `instance` declarations as TARGETs** — and this is **not a separate option**: measured
   above, `is_instance` and `no_deps_record` are the same rows (corpus_v2: 0 instances have a deps
   record). So option 3 and "repair GAP-RUNS-009" are one action, and taking it addresses 9 of C2′'s
   12 at a stroke. *Implementable;* `ambient_version` stays 1. It costs 7.22% of corpus_v2 / 6.54%
   of corpus_v3 if done by exclusion, and nothing if done by repair — which is the argument for
   repair.

2. **Widen the ambient theory `A`** to absorb typeclass-resolution constants — **not expressible in
   the current data model.** `AmbientTheory` (`scmd/lean/ambient.py:178`) has exactly seven fields —
   `version`, `toolchain`, `premise_module_prefixes`, `automation`, `structural`, `keywords`,
   `axioms` — and **there is no constant-set field**. Ambience is decided by
   `is_ambient_module(module)` = `not module.startswith(self.premise_module_prefixes)` (`:209`), a
   pure **module-prefix** test. Verified: every constant these failures charge is `Mathlib.`-prefixed
   and reads `is_premise = True` —

   | constant | module |
   |---|---|
   | `CategoryTheory.Category.assoc` | `Mathlib.CategoryTheory.Category.Basic` |
   | `CategoryTheory.Category.comp_id` | `Mathlib.CategoryTheory.Category.Basic` |
   | `CompactSpace` | `Mathlib.Topology.Defs.Filter` |
   | `Valued.v` | `Mathlib.Topology.Algebra.Valued.ValuationTopology` |

   So "absorb these into `A`" cannot be *said*. Saying it requires adding a field, which moves the
   test-pinned digest `0d7206a64be4000c` — the different-task bump by another door. Option 2 is a
   schema proposal, not a build setting.

#### An identity hole this exposed, and it is not option 2's fault

`AmbientTheory.digest` is content-addressed over all five declared sets and is test-pinned in three
places. But **`corpus_id` folds the integer, not the digest**: `scmd/data/cli.py:2109` passes
`ambient_version=ambient_version_of(cfg.lean.premise_prefixes)`, and `ambient_version_of`
(`ambient.py:112`) is literally `1 if tuple(premise_prefixes) == DEFAULT_PREMISE_PREFIXES else 2`.
The integer is a function of **one** of the five sets. Demonstrated, and reproduced independently by
two sessions:

| widen this declared set | digest | `ambient_version` |
|---|---|---:|
| *(pinned, unmodified)* | **`0d7206a64be4000c`** | **1** |
| `automation` | moved — *value depends on the mutation* | **1** |
| `structural` | moved — *value depends on the mutation* | **1** |
| `keywords` | moved — *value depends on the mutation* | **1** |
| `axioms` | moved — *value depends on the mutation* | **1** |
| `premise_module_prefixes` (append `"Batteries."`) | **`69fa93c8c75274c5`** | **2** ← the only one |

**Only two digests here are figures and the rest are not, which matters if you try to reproduce
this.** A widened-set digest is a function of *what you appended*: appending `"scmd_probe"` to
`automation` gives `665595cdc418e14a` and appending `"polyrith"` gives `7104aa3021d3be6d`. Both are
correct and they disagree, so quoting either as a constant invites a false refutation of a finding
that is sound. The pinned digest and the `"Batteries."` row are stable — the second reproduced
byte-identically across two independent derivations, and it is also the only row that carries the
claim.

**Four of the five ambient sets can change while every `corpus_id` produced still claims version 1.**
This is not an active bug — the digest test goes red, which is visible and is the guard working — but
the two guards do not back each other up: the digest is the strong one and does not travel in the
published identity, while the integer travels and is the weak one. Whoever re-pins the digest to
proceed has nothing left stopping the id from claiming version 1. A v4 that touches `automation`,
`structural`, `keywords` or `axioms` should treat the re-pin as the decision point, because the
`corpus_id` will not record that anything happened.

**v3 was frozen without this rate being measured, and it has never been measured on v3 at all** —
no Lean, REPL or GPU has touched corpus_v3. Nothing about the freeze is invalidated; the number is
*unknown*, not bad. But no v3 figure should quote an absolute pass@k until it is.

#### C1 × C2′ · The two screens are DISJOINT, so they compose — and 35% of the pinned set fails one

*Cross-cut proposed by `leandllm-37`, re-derived here from `ambient_baseline.json` and the
gold-control payloads.*

The ambient-reachable set and the gold-control failures do not overlap **at all**, and the two
criteria are therefore additive rather than redundant:

| | |
|---|---:|
| pinned universe | 200 |
| ambient-reachable (C1) | 53 |
| gold-control failures (C2′) | 17 — of which 12 `BASE`-incomplete |
| **overlap** | **0** |
| expected if independent | 4.50 |
| **P(overlap = 0)**, hypergeometric N=200 K=53 n=17 | **0.0041** |

Verified against both the S16 payload (17 failures) and S29's (16); the union is 17 and the overlap
is 0 either way (P = 0.0041 and 0.0058 respectively).

**The mechanism is explicable, not lucky.** An ambient-reachable target is one a single word closes,
so its goal is simple and its gold proof does not lean on typeclass machinery. C2′'s failures are
`instance` declarations where elaboration charges what source-level extraction never saw. Two
different tails of the same distribution.

**The consequence for evaluation is the part to carry:**

> **53 ambient-trivial + 17 unwinnable + 130 genuinely informative = 200.** The usable evaluation
> universe is **130/200 = 65.0%**, not "200 minus whichever screen you applied last."

**130/200 is arithmetic on two measured sets, not an estimate**: 200 − |53 ∪ 17| with the union
disjoint, so 200 − 70 = 130 exactly. It carries no confidence interval. The figure that *does* carry
one, and the one to hedge if either is hedged, is C2′'s **6.0% Wilson [3.0%, 9.7%]** — that is a rate
estimated from 12 of 200, while 130 is a count of a partition.

A pass@k quoted over all 200 is diluted from both ends at once — by a floor of rows any constant
tactic closes and by a ceiling of rows no rule-abiding model can close. If v4 admits on both
criteria it removes **35% of the pinned set**, which is a large enough change to the evaluation
population that it must be **pre-registered before the v4 shard exists**, not discovered afterwards.

#### The partition, measured on a real campaign — S29, 2026-08-22

*Added after `reports/S29-runs-runs.json` landed green (`evidence_id 60cf8d31e82dc1a6`,
`99451ca`). The decomposition below is `leandllm-37`'s, computed over this section's partition;
the aggregate rows are quoted from the report and the stratified ones are **not in it**.*

Committed rows, all over the 200 pinned `file`-split targets at 256 draws × 2 variants:

| row | value | source |
|---|---:|---|
| `eval.pass128_file` (baseline) | **0.228102** | S29 report, `60cf8d31e82dc1a6` |
| `eval.pass128_file_c1` | **0.276159** | same |
| `eval.gold_control` | **0.92** | same — **C2′'s ceiling, now a committed row** |
| `run.ptr_frac_gold` | 0.005480 | same (against s18's 0.0) |

The stratified decomposition — **computed by `leandllm-37`, not a row in any report**:

| stratum | n | baseline p@128 | C1 p@128 | ever-solved (C1) |
|---|---:|---:|---:|---:|
| ambient-reachable (C1) | 53 | 0.6779 | 0.7123 | 39/53 |
| **informative** | **130** | **0.0745** | **0.1345** | **19/130** |
| unwinnable (C2′) | 17 | 0.0000 | 0.0000 | 0/17 |
| all 200 | 200 | 0.2281 | 0.2762 | 58/200 |

**Three readings, and the third is the one that matters for v4.**

1. **The ambient floor is 0.2650 at *every* k**, because a deterministic zero-parameter policy has
   pass@k = pass@1. So the headline 0.2762 sits 1.1 points above a floor that no amount of sampling
   moves — and on the 53 the model scores **0.7123 against the one-word tactic's 1.000**, i.e. it is
   *worse* than a policy it could trivially imitate.
2. **A hybrid beats either alone**: ambient policy where it fires, model elsewhere, reaches
   53 + 19 = **72/200 = 0.36**.
3. **The headline survives none of this.** 0.2762-vs-0.2650 averages a stratum with a 20.2× ratio, a
   stratum that is unwinnable by construction, and the 130 rows that are actually the experiment —
   where the C1 arm nearly doubles the baseline (0.0745 → 0.1345). That is the number a v4 should be
   read on, and it is why P7 proposes pre-registering the scored population.

**And the pointer-blindness is now priced in verified proofs rather than telemetry.**
`eval.pass1_file` reads **0.000937** for `s18-main150m` (`reports/S18-runs-runs.json`, RED,
`004e28971dfefb36`) against **0.102246** for `s29-main150m` — **109.1×**. GAP-RUNS-016 was visible
for 263,800 steps as `ptr_frac_gold = 0.0` in a store nobody read; this is what it cost. Note the two
runs differ in training corpus (`run.corpus_is_pinned` is `37a4dffa1fb8eb4e`, the ms32k re-encoding,
for s29) while sharing the eval population, so the ratio prices the correction and not the corpus.

**The 65% does NOT depend on C1's proxy accuracy, and conflating the two is easy — this document did
it once.** Two different objects wear the name C1:

| | on the 200 pinned targets | at corpus scale |
|---|---|---|
| what C1 is | **ground truth** — the 15-tactic REPL battery, `reachable_decls` | a **proxy**, `single_atom OR zero_gold` |
| accuracy | exact by construction | precision **0.603**, recall **0.717** |
| what it licenses | **P7**, the evaluation universe | **P5**, report-only; too noisy to cap on |

The disjointness result uses the *measured* 53, not the proxy's prediction, so `P(overlap = 0) =
0.0041` is evidence about the two screens' **independence** — that they measure different things —
and says nothing about how well the proxy finds its own class. A noisy screen that is provably
orthogonal to a sharp one still composes with it. **The proxy's 0.603 bounds corpus-scale admission
and bounds nothing about whether 130/200 is the right usable universe.**

#### Two reporting traps in this evidence, so a later reader does not repeat them

1. **`/data/scmd/gold-control-v3.log` is not a corpus_v3 measurement.** Dated 2026-08-05, two weeks
   before v3 froze; it writes to `s16_v1/pass1-gold-control.json` and its content is the v2-era S16
   pilot (366/400, 0.915). The "v3" is a third revision of the run *script*. **Sweeping for v3
   evidence by filename finds it and is wrong.**
2. **The gold-control stderr log misstates its own draw count — but the JSON payload does not.**
   `scmd/eval/cli.py:541` prints `n_draws` before `:576`'s `if args.gold_control:` overrides it to 2
   (the gold proof is deterministic, so `n > k` needs only 2), so the log says `n=4` while reporting
   400 candidates. The payload is internally consistent: `n_targets=200`, `n_draws=2`,
   `n_candidates=400`. **Quote the artifact, never the log.**

Separately and not this document's to fix: these payloads carry `held_out=False` as a hardcoded
literal (`scmd/eval/cli.py:647`), dating from when GAP-RUNS-004 was open. That gap has closed and the
data *is* held out, so the field currently misreports. Owned by the S29 verdict thread.

### C3 · The gold proof is long enough to be a proof and short enough to survive decoding

**Evidence.** Splice damage is monotone in gold length: **0.1023 → 0.1589 → 0.2123 → 0.2661 →
0.4484** across the character quintiles cut at 15 / 41 / 75 / 156.6, and in the pilot **194 of 800
draws spliced with zero successes**. Below the window the example is degenerate (C4). The supported
window is roughly quintiles 2–4, **~15–160 gold characters**.

`example_quality.py` uses `proof_anatomy.py`'s cuts verbatim so the two instruments bucket
identically. Measured distribution:

| quintile (gold chars) | corpus_v2 | corpus_v3 |
|---|---:|---:|
| 1 (≤15) | 59,293 | 67,075 |
| 2 (15–41) | 55,061 | 72,478 |
| 3 (41–75) | 30,423 | 42,151 |
| 4 (75–157) | 24,354 | 35,641 |
| 5 (>157) | 23,705 | 40,004 |

### C4 · The gold proof is not a single automation atom

**Evidence.** `rfl` is gold on **24 of 63** zero-gold pilot targets; `by aesop` is gold on **0 of
200** while closing **45**. GAP-M7-007 states the consequence: *"the floor is a scoring-rule artifact
the training distribution never rewards."* Measured: **23,164 rows (12.01%)** of corpus_v2 and
**24,875 (9.67%)** of corpus_v3 — and the class is almost perfectly nested inside C2's, with
**24,778 of 24,875** v3 atom rows also zero-gold. C4 and C2 are therefore *not* independent axes and
a cap should be set on their union, not on each.

### C5 · The gold slots carry pointer labels

**Evidence.** An example that presents premises and supervises none of them trains the model *not* to
point. corpus_v2: **19,748 of 429,538 gold citations unlabelled (4.5975%)**, in 4,620 rows.
corpus_v3: **87,926 of 616,881 (14.2533%)**, in 13,757 rows — a **3.1× regression** whose cause
(`scmd/tok/align.py:429`, added 21 h after corpus_v2 froze) is a code defect, not a corpus property.
GAP-RUNS-016 is the same shape at run scale: main-150M trained 263,800 steps at `ptr_frac_gold = 0.0`
and nothing noticed.

**This is a repair, not a criterion.** No v4 should cap on it; it should be fixed before v4 is built,
and the flag exists so that the fix is observable per row rather than as one fraction.

### C6 · The example is emittable — no `<unk>`, no `sorry`

**Evidence.** corpus_v2 ships **0** `<unk>` in 21,240,825 tokens. corpus_v3 ships **6,376** on the
same tokenizer artifact — 818 of them inside proofs, so those gold proofs are not recoverable from
their own encoding and can never verify. `[S4].unk_rate_max = 0.0` exists and states the reason
(*"an `<unk>` in a proof is a character the model can never emit"*) but is scoped to a mathlib
population by `scmd/tok/cli.py:172-173`, so no gate read it for corpus_v3. Separately, GAP-M2-026
records 450 `sorry`-bearing declarations reaching the corpus_v3 probe before the screen landed.

This is a **hard** criterion, and the only one here that should be a refusal rather than a cap: a row
whose proof cannot be emitted has no training value at any sampling rate.

### C7 · The example is not one instance of a template — **weakest as implemented, and it says so**

**Evidence.** GAP-M2-016: three admitted corpus_v3 sources are 75–99% one data dump or certificate
tree, `table_N_rowN_kN_margin` repeats 1,425 times, and the admission bar that let them in is a
*lexical declaration count* that cannot tell 11,307 proofs from one template instantiated 11,307
times.

**But the flag as computed is not yet a usable detector, and this must not be glossed.**
`template_family_ge_min` (name family ≥ 20 after collapsing digits and primes) fires on **16,054
corpus_v2 rows — 8.3%, and corpus_v2 is mathlib alone.** mathlib legitimately has large name
families. So the flag currently measures "belongs to a large name family", which is a *superset* of
"is a template instance". Using it as a cap would penalise mathlib's regular naming. It needs either
a statement-similarity term (the within-source near-duplicate machinery in `scmd/data/splits.py`
already exists) or a per-source prior. **Recorded as insufficient rather than shipped as a
criterion.**

---

## 4 · Where the two corpora actually stand

| flag | corpus_v2 | corpus_v3 |
|---|---:|---:|
| rows | 192,836 | 257,349 |
| zero-gold | 60,746 (**31.50%**) | 76,870 (**29.87%**) |
| — genuinely zero-dependency | 46,820 | 60,028 |
| — no deps record (defect) | 13,926 | 16,842 |
| — of which `instance` | **13,925** | **16,837** |
| `is_instance` | 13,925 (7.22%) | 16,838 (6.54%) |
| single-atom gold proof | 23,164 (12.01%) | 24,875 (9.67%) |
| atom **and** zero-gold | 23,083 | 24,778 |
| rows with gold slots and no pointer | 4,620 | **13,757** |
| unpointed gold citations | 4.5975% | **14.2533%** |
| rows with a truncated premise slot | 11,308 | 18,493 |
| rows carrying `<unk>` | **0** | 1,779 |

**Per source on corpus_v3** — the axis corpus_v2 could not have:

| source | rows | zero-gold | atom | unpointed | rows w/ `<unk>` |
|---|---:|---:|---:|---:|---:|
| mathlib | 192,853 | 0.312 | 0.120 | **0.135** | 0 |
| linglib | 17,547 | 0.374 | 0.035 | 0.163 | 27 |
| foundation | 7,044 | **0.401** | 0.039 | **0.217** | **1,630** |
| physlib | 4,946 | 0.142 | 0.023 | 0.103 | 0 |
| comppoly | 2,813 | 0.122 | 0.009 | 0.196 | 1 |
| quantumalg | 2,718 | 0.118 | 0.001 | 0.167 | 0 |
| primenumbertheoremand | 2,133 | **0.055** | 0.006 | 0.181 | 0 |
| carleson | 2,008 | 0.101 | 0.013 | 0.156 | 0 |

Two readings worth stating. **mathlib's own unpointed rate is 0.135 on corpus_v3 against 0.046 on
corpus_v2**, which confirms from a third direction that C5's regression is code, not composition.
And the non-mathlib sources are *better* than mathlib on C2 and C4 — `primenumbertheoremand` is 5.5%
zero-gold and 0.6% single-atom against mathlib's 31.2% and 12.0%. The libraries v3 added are, on the
quality axes that have evidence behind them, **denser in real proofs than mathlib is**. That is an
argument for the target-only admission route in the v4 plan, and against the assumption that
non-mathlib material is lower quality.

---

## 5 · Proposed caps — proposals, not decisions

Each needs pre-registration in `config/gates.toml` **before** a v4 shard exists, and each needs the
W4 controlled pair to say whether it helps at all. None of these is a filter.

| # | proposal | current v2 | rationale |
|---|---|---:|---|
| P1 | cap the **union** of {zero-gold, single-atom} at a pre-registered fraction | 31.6% | C2 ∪ C4; they are 99.6% nested so one cap governs both |
| P2 | **refuse** rows carrying `<unk>` or `sorry` | 0 on v2, 1,779 on v3 | C6 — no training value at any rate |
| P3 | repair, do not cap, the no-deps-record class — **which is the `instance` class, and doing so addresses 9 of C2′'s 12** | 13,926 (= 13,925 instances) | C2's second half; the `deps_v4` route |
| P4 | fix C5 before building, and gate `unpointed_gold_frac` report-only thereafter | 4.60% | it is a code defect with a known cause |
| P5 | report the C1 proxy per row, cap nothing on it yet | — | precision 0.60 is too noisy to cap on |
| **P6** | **bound the C2′ residue — the rows BASE-incomplete for a reason P3 does not fix.** Needs Lean; the static proxy is refuted | **1.5%** (3/200) after P3, from 6.0% [3.0, 9.7] before | **C2′ — a row whose own gold proof is inadmissible is unwinnable, and `sufficiency_frac` is structurally blind to it. The bound is a floor on every pass@k the corpus can report** |
| **P7** | **pre-register the evaluation universe as the C1/C2′ complement, and report pass@k over it** | 130/200 = **65.0%** | the two screens are disjoint (P = 0.0041), so a figure over all 200 is diluted from both ends at once. Changing the scored population after a shard exists is the move this project refuses by name |

**Deliberately not proposed:** a cap on C7 (the detector is not sound, §3), and any per-source quality
bar — GAP-M2-016's lesson is that source-level admission is the wrong granularity, and the per-source
table above is for *reading*, not for gating.

---

## 6 · What none of this can tell you

**Nothing in this project has ever shown that corpus composition changes a downstream number.** There
is no ablation, no influence measure, and `eval_metric` has zero rows across every run. The only two
comparable arms differ by 7.375 pp *against* SCMD, half the discordance is host noise (11 of 200
targets flip on the same checkpoint), and the one 150M run was pointer-blind.

So every criterion above is a hypothesis with a measured *correlate*, not a demonstrated cause. The
controlled pair — two matched pilot-40M arms differing only in corpus composition, scored on the
ambient-complement stratum at pass@32 — is what would change that, and it is the reason the v4 plan
puts it before the corpus rather than after.

> **2026-09-11 — THE VEHICLE FOR THIS EXPERIMENT CHANGED; THE EXPERIMENT DID NOT.** corpus_v4 was
> dropped by executive decision and corpus_v5 and its variants take over
> (`doc/corpus-v4-audit-2026-08-22.md`, retirement banner). corpus_v4 was never built, so nothing
> here is retracted and the paragraph above still names work that is owed — **the controlled pair
> has still never been run.** Two inputs to it were measured on 2026-09-07 and are re-usable by
> whatever corpus runs it: the `zero_gold ∪ single_atom` union is 31.54% of corpus_v2's rows but
> only **12.29% of its supervised proof tokens** (32.98% / 13.47% over the trained three-way
> intersection), so the screen costs a quarter of what the row count suggests; and 99.65% of
> single-atom rows are also zero-gold, so the union is the zero-gold class plus 81 rows. Nothing
> about corpus_v5's composition or admission rule is recorded here, because none has been
> specified.


And one ceiling that applies to every absolute figure this project quotes: the gold-control never
reaches 1.0. Read pass@k against **~0.92**, not 1.00 (C2′). The rate is unmeasured on corpus_v3.

Two further limits. **corpus_v3 has never been evaluated at all**: no Lean, no REPL and no GPU has
touched it, so every v3 figure here is static analysis of a frozen artifact. And **per-source row
counts carry ±50** — three attribution methods give mathlib 192,853 / 192,814 / 192,808, because the
shard records no per-row provenance. Per-source *rates* are unaffected; per-source *counts* are
approximate.
