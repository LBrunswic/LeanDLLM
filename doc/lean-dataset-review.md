# What corpus_v2 actually is — a review of the Lean dataset

**2026-08-08 · corpus_id `9831f3a0501bc66a` · mathlib `fabf563a` · tokenizer `ms16k`**

Analysis, not evidence. Every figure is either measured by a committed instrument (named inline) or
quoted from a committed report or gap ledger. Nothing here is new policy and nothing here moves a
threshold.

**Why it exists.** The corpus is described across nineteen reports, thirteen gap ledgers, and a
whitepaper section, and the four facts that most change how a reader should read `pass@1` are in
none of those places together. A person asking "what is this dataset" currently has to assemble it.

---

## 1 · The headline

| | |
|---|---:|
| examples | **192,836** |
| trained on (three-way split intersection) | **168,807** (87.54%) |
| held out (union of the three test sides) | **24,029** (12.46%) |
| distinct premises cited | **105,567** |
| gold (theorem, premise) citations | **429,538** |
| sufficiency violations | **0** |
| name-level split leakage | **0** |

`Lt = 128`, `Ly = 384`, `Lp = 80` (of which `NAME_LP = 8`), `K_MAX = 64`, `V = 16,384`.

Two independent passes agree on the 429,538 — `corpus_shape.py` counts entries in the shard's ragged
`premise_len` array, `premise_frequency.py` joins `deps.jsonl` against `decls.txt`. No shared code,
no shared intermediate. That agreement is the licence for everything below.

---

## 2 · The shape, measured for the first time

`BuildStats` counts what each budget **rejected** — `n_over_ly`, `n_over_lt`, `premise_truncated` —
and nothing reported the distributions those budgets were chosen against.

| | mean | p50 | p90 | p99 | max | **live fraction** |
|---|---:|---:|---:|---:|---:|---:|
| proof (`Ly = 384`) | 25.59 | **11** | 63 | 233 | 384 | **6.7%** |
| target (`Lt = 128`) | 32.47 | 29 | 54 | 96 | 128 | 25.4% |
| premise rest (cap 72) | 23.39 | 19 | 45 | 72 | 72 | 32.5% |

**The median proof is eleven tokens, so 93.3% of every sequence the decoder scores is `<pad>`.**
`Ly = 384` was chosen on one tail statement — "0.69% of proofs exceed it" — which says nothing about
the body. `references/gpu/notes/optimizations.md` prices the *premise* side of this waste at ~35% of
training FLOPs and packing at 1.866×; the proof side is four times emptier and is in none of those
estimates.

What a shorter budget would cost, priced (`corpus_shape.py --ladder`):

| `Ly` | 128 | 192 | 256 | 320 | 384 |
|---|---:|---:|---:|---:|---:|
| proofs truncated | 3.65% | 1.61% | **0.74%** | 0.26% | 0% |

`Ly` is a schema field; moving it changes `corpus_id`, so this is a post-R4 question. What was
missing was the ability to ask it.

### Citation demand has a long tail and no head

| | |
|---|---:|
| premises cited **exactly once** | **51,745 (49.02%)** |
| most-cited (`mul_comm`) | 1,939 = **0.451%** of citations |
| top-64 share | 8.07% |
| top-1000 share | 27.47% |
| Gini | 0.634 |
| max deps on one theorem | **55**, against `K_MAX = 64` |

Two consequences. **GAP-M2-002's stated reason for BM25's missing interior optimum — "Lean has no
stopwords" — is now a number**: there is no saturable head to saturate. And **`K_MAX` never truncates
a gold set** (`over_k_max = 0`), so every `k_freq_maxdev` deviation GAP-M2-011 is RED on concerns
what *distractors* do with the spare slots, not gold being squeezed out.

---

## 3 · Four facts that change how `pass@1` reads

Each is committed somewhere; none of them is anywhere together.

**a. A third of the corpus is outside C1's regime.** 60,746 rows (**31.50%**) have zero gold slots
(GAP-RUNS-006). With `BASE` 100% distractors there is nothing to select, and *any* premise citation
is `outside_base` and therefore inadmissible — so the only admissible proofs cite nothing. The
audit measured the consequence: pass@1 is **0.2183** on the zero-gold stratum against **0.0511** on
has-gold, a 4.3× stratification.

**b. That stratum has two causes, and they are now separated.** 13,926 of the 60,746 are rows with
**no deps record at all** — `iter_blocks` selects on the elaborator's `is_thm` while the dependency
extraction covered source-keyword `parsed_pairs`, so an `instance` block ships with `BASE = ∅` while
its gold proof still cites real premises (GAP-RUNS-009). The remaining **46,820** are genuinely
zero-dependency proofs. `[S17.thresholds]`'s `pass1_stratify_by_no_deps_record` pre-registered
reporting them apart because their gold-control ceilings differ structurally; the split is computed
in `tests/fixtures/premise_frequency.json`.

**c. 6.60% of parsed blocks have a gold proof citing a premise their own `BASE` lacks**
(GAP-RUNS-008) — but **76.5% of that mass is (b) one level down**, and over the population S3
actually extracted the rate is **1.67%**.

**d. Every `pass@1` sits under a harness ceiling of 0.915.** The gold control feeds the *gold proof*
through the probe, whose only correct answer is 1.0, and gets 366/400 (GAP-RUNS-005). It is
disclosed rather than divided out.

**And one more, from 2026-08-07:** a zero-parameter policy — emit one tactic word — closes **53 of
200 held-out targets (0.2650)** under the same verifier, against the pilot's `pass@1` of 0.10375
(GAP-M7-007). On the 53 reachable targets the arm scores 0.344; on the other 147, 0.017.

---

## 4 · The held-out set is clean

Measured today, because a held-out loss curve is being published against it
(`holdout_contamination.py`, Jaccard ≥ 0.9 on shingled source signatures, against the **168,807-row
training intersection**):

| population | near-twins in training | |
|---|---:|---|
| union (24,029) | **89 = 0.3704%** | |
| `file` | 26 = 0.2648% | reproduces `shard.near_dup_frac` exactly |
| `temporal` | 7 = 0.1241% | **never measured before** |
| `novel_premises` | 56 = **0.5809%** | **never measured before** |

`cmd_build` checks `splits[0]` alone, so two of the three test sides — **63% of the held-out
population** — had never been checked at all. `novel_premises` carries 2.19× `file`'s rate and is
the split R4's condition 3 is read on.

---

## 5 · What the corpus does not currently support

**§6's tactic-granular masking has never run.** `p_tac = 0.0` in `configs/base.toml`, inherited by
every tier, because `collate` ships no `spans` — the string does not occur in `scmd/data/dataset.py`.
So the objective masks token-wise, and §6's claim about tactic granularity is unmeasured
(GAP-RUNS-003). Closing it needs a shard schema bump, a `collate` key, and a config flip.

**Two S8b gates are RED and both are about the distractor mixture, not about gold.** `k_freq_maxdev`
0.012705 against 0.0041 (GAP-M2-011) and `tier_mix_maxdev` 0.0390 (GAP-M2-012), the latter because
the `sibling` pool cannot be filled — realised 0.2110 against a nominal 0.25, with
`mixture_vs_achievable_maxdev` exactly 0.0, which acquits the sampler and indicts the specification.

**65 cited premises have no usable rendering in either source**, and the blocks citing them are
dropped. GAP-M2-001 records the count and **no fix text, no composition, and no owner**. §2's tail
says where they live: 49% of the premise universe is cited exactly once, so unless these 65 are in
the head they are a handful of rows. That is checkable and has not been checked.

**9 declaration names are duplicated** across 192,836 rows (GAP-M2-013), so name → row is
one-to-many. `split_indices` scans positionally, which is why it is correct; anything keyed by name
is not. The count fell out of today's contamination pass independently (168,807 rows resolving to
168,798 names).

---

## 6 · What is measured now, and what still is not

Built today, each `tools/measure/X.py` → `tests/fixtures/X.json` → a test:

- `corpus_shape.py` — length distributions, the `Ly` ladder, strata, truncation
- `premise_frequency.py` — citation distribution, `K_MAX` headroom, the zero-gold decomposition
- `holdout_contamination.py` — near-twins across the real train/test boundary

Still unmeasured, and each with the reason:

- **Per-cause label-drop counters** (GAP-M4-002's own prescribed fix). `dep_occurrences`' `non_term`
  demotions, its `ambiguous` bare `continue`, and `gold_labels`' overlap skip reach no `BuildStats`
  field, which is why 4,620 rows and 19,748 slots were invisible until an audit scan. Adding the
  counters is a **build-side** change that produces no number until a rebuild — and the rebuild is
  refused by GAP-RUNS-009's own pre-flight rule (65/67 = 0.9701 against `[S3].gold_oracle_min = 1.0`)
  until GAP-M1-006 is decided. Building a counter nothing can currently increment would be motion.
- **Per-tier distractor difficulty.** BM25 has a sweep and near-miss had three-sided REPL
  verification, but nothing scores a realised shard's slots by tier for "was this actually hard".
  The `random` tier has no quality measure at all. GAP-M2-002's second half — per-`k1` false-negative
  sampling, `qu2021rocketqa` — is exactly this and is owed by S17.
- **L-7 / R7's source-vs-kernel gap.** The recipe is written in `references/lean/OPEN.md` and the
  `#eval` exists. Deliberately not run: a corpus-scale figure would create an `[m]` with no
  pre-registered gate behind it.

---

## 7 · The one thing a reader should take away

The corpus is **sound where it claims to be sound** — sufficiency 1.0, zero leakage, 0.37%
contamination on the population a held-out loss is computed over, `K_MAX` never binding, two
independent passes agreeing on 429,538 citations.

What it is **not** is uniform. A third of it presents no premises to select from, half its premise
universe appears exactly once, 93% of its decoder sequence is padding, and the tactic-granularity
the objective was designed around has never been switched on. Every one of those is recorded
somewhere; the risk was never that they were hidden, it was that reading `pass@1` as a single number
averages across all of them.
