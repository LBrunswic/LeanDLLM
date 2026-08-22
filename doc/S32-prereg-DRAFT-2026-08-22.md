# `[S32]` — corpus_v4, the pre-registration DRAFT

**2026-08-22 · node1 · DRAFT FOR THE MAINTAINER. Nothing here is committed to
`config/gates.toml`, and that is the point: committing a cap IS the act of pre-registering it, and
the window is open only because no v4 shard exists.**

Read `doc/corpus-v4-audit-2026-08-22.md` first — this draft is its §8 register turned into a block.
Every number below is either measured and cited, or is a **rule** rather than a value, in `[S8b]`'s
`lp_ladder` shape: pre-register the response to a measurement, not the measurement.

**What is NOT claimed.** No corpus_v4 exists. No arm has run. Nothing here says the criteria improve
a downstream number — `doc/corpus-quality-criteria.md` §6 is explicit that *"nothing in this project
has ever shown that corpus composition changes a downstream number"*, and §W4 below is the whole
reason that sentence still stands.

---

## 0 · The three decisions this block CANNOT be written without

Drafted around them rather than assuming them, so the block is reviewable now.

| | decision | what the draft assumes | where it bites |
|---|---|---|---|
| **D1** | `deps_v4` / GAP-RUNS-009 | that P3 is taken as a **repair**, not an exclusion | if (b) is chosen instead, `yield_vs_v3` fails — §7 of the audit |
| **D2** | `<unk>`: retrain vs refuse | that rows are **refused** (the cheap branch) | `unk_row_count_max = 0` below; a retrain would instead move `tokenizer_id`, hence `corpus_id` |
| **D5** | is `ambient_version = 1` required? | that v4 is **ambient 2**, like v3 | if comparability with corpus_v2 is wanted, no committed host config can supply it |

---

## 1 · The block

```toml
[S32]
module = "M2"
title = "corpus_v4: the quality criteria as caps, the pointer repair carried into the arrays, and a scored population fixed before the shard exists"
required_tiers = ["unit", "cpu", "measure"]
required_measurements = ["shard.n_examples", "shard.yield_vs_v3", "shard.sufficiency_frac",
                         "shard.leakage_count", "shard.near_dup_frac",
                         "shard.near_dup_frac_temporal", "shard.near_dup_frac_novel_premises",
                         "shard.unpointed_gold_frac", "shard.unk_row_count",
                         "shard.emitted_sorry_count", "shard.source_count",
                         "shard.examples_per_source", "corpus.legacy_ids_stable"]
do_not_proceed_if = """
THE POINTER REPAIR IS NOT IN THE ARRAYS. `shard.unpointed_gold_frac` at or above corpus_v3's
0.142533 means the build ran with `scmd.tok.align`'s pre-S32 binder rule and has frozen a known,
repaired, 3.1x regression into new arrays — 87,926 of 616,881 gold citations presented and
supervised by nothing (GAP-M4-002). The repair is priced at 22,991 recovered citations
(`tools/measure/binder_rule_price.py`, both corpora, 2026-08-22), so this row is a CHECK THAT THE
BUILD USED THE REPAIRED CODE and not a new bar. It is the one row here whose failure means "rebuild",
not "decide".

Or a row is emitted that cannot be emitted at all (`unk_row_count`, `emitted_sorry_count`). This is
the only HARD criterion in `doc/corpus-quality-criteria.md` and the reason is stated there: a row
whose proof cannot be represented has no training value at any sampling rate, and 818 of
corpus_v3's `<unk>` are inside PROOFS, so those gold proofs are not recoverable from their own
encoding and can never verify. `[S4].unk_rate_max = 0.0` already says this and was scoped to a
mathlib population by `scmd/tok/cli.py`, so no gate read it for a 79-source corpus; this is that
bound, applied where the rows actually are.

Or the corpus is not materially bigger than the one it replaces (`shard.yield_vs_v3`). Same rule as
`[S21]`'s and the same reasoning, re-based: a corpus that is not bigger does not answer the question
the next pilot exists to ask. THE BASELINE MOVES TO corpus_v3's 257,349 and the refusal rung is
stated below rather than inherited, because 1.25 x corpus_v2 is a bar corpus_v3 already cleared and
re-using it would make this gate decoration.

Or a CAP was set by looking at the measurement. Every bound in [S32.thresholds] is either a value
carried unchanged from an earlier stage, or a LADDER whose response is fixed here before any v4
count exists. A cap fitted to the corpus it is capping is the move WR-20 refuses, and the
`lp_ladder` precedent at [S8b] is what this shape is copied from.

Or the scored population is decided after the shard exists. `[S32.thresholds].eval_population` is
pre-registered here for the reason `doc/corpus-quality-criteria.md` P7 gives: the C1 and C2' screens
are DISJOINT (P(overlap = 0) = 0.0041, hypergeometric N=200 K=53 n=17), so a pass@k over all 200
targets is diluted from both ends at once — by a floor of rows any constant tactic closes and a
ceiling of rows no rule-abiding model can close. Changing a scored population after seeing a score
is the move this project refuses by name.
"""

[S32.thresholds]
# ── carried UNCHANGED from [S21]. Not re-derived, not re-tuned: a v4 that relaxed a v3 bound
#    would be a different task wearing a version number. ────────────────────────────────────────
sufficiency_frac = 1.0
leakage_count_max = 0
near_dup_frac_max = 0.005
emitted_sorry_count_max = 0
novel_premises_test_frac = 0.05
novel_premises_test_frac_tol = 0.001
source_accounting = true

# ── P2, THE ONE HARD CRITERION AND THE ONLY NEW REFUSAL ──────────────────────────────────────────
# Priced BEFORE it was written, which is what makes it a decision rather than an aspiration:
# refusing every `<unk>`-bearing row costs corpus_v3 1,779 rows = 0.69% and leaves the yield at
# x1.3253 of corpus_v2 (`doc/corpus-v4-audit-2026-08-22.md` §7). So this bound does NOT force the
# tokenizer retrain — D2 stays a quality decision. If the retrain is taken instead, this row stays
# at 0 and simply becomes easy to satisfy, which is the right relationship between the two.
unk_row_count_max = 0

# ── P4 / A6, AND IT IS A CHECK NOT A BAR ─────────────────────────────────────────────────────────
# corpus_v2 0.045975, corpus_v3 0.142533, and the repair takes a rebuild to 0.105332 measured on
# corpus_v3's own inputs (`tools/measure/binder_rule_price.py`). The bound is set at corpus_v2's
# level ROUNDED UP rather than at the repaired prediction, deliberately: predicting the post-rebuild
# value and then gating on the prediction would be fitting a threshold to an estimate. What this
# catches is a build that ran the OLD code, which is a mechanical fact and the only failure mode
# worth stopping a freeze for.
unpointed_gold_frac_max = 0.11

# ── P1, AS A LADDER. THE CAP IS NOT A VALUE AND MUST NOT BECOME ONE BEFORE THE BUILD ─────────────
# C2 u C4 — {zero-gold} u {single-atom gold proof} — measured 0.31544 on corpus_v2 and 0.29910 on
# corpus_v3, and the two classes are 99.6% nested so ONE cap governs both.
#
# WHY A CAP AND NEVER A FILTER, and the arithmetic that compels it. GAP-RUNS-006's fix clause says
# outright removal is wrong -- "a prover must learn that some goals need no premise, and removing
# them trains a model that always points". Independently: applying P1 as a filter takes corpus_v3
# to 179,381 rows = x0.9302 of corpus_v2, i.e. SMALLER THAN THE CORPUS IT REPLACES, and refuses its
# own yield gate. The rule below therefore caps by SAMPLING at assembly, never by dropping at build.
ambient_union_frac_ladder = [0.30, 0.25, 0.20]
# THE RESPONSE, fixed before the count exists. The realised union is REPORTED; if it exceeds the
# first rung the per-epoch assembler down-samples the union to that rung and records the realised
# rate, and the shard is NOT rebuilt. Below the first rung nothing happens at all. No rung is a
# refusal, because there is no evidence that any particular rate is better -- see W4.
ambient_union_response = "downsample_at_assembly"

# ── THE YIELD RULE, RE-BASED ON corpus_v3 ────────────────────────────────────────────────────────
# [S21]'s rule with its baseline moved, and the move is the whole content: 1.25 x corpus_v2 =
# 241,045 is a bar corpus_v3 already clears at 257,349, so inheriting it verbatim would be
# decoration. Re-based, x1.10 of corpus_v3 = 283,084.
#
# WHY 1.10 AND NOT 1.25. corpus_v3 already took the multi-library growth: mathlib contributes
# 192,853 of its 257,349 and all 64,496 of the growth came from the 66 new libraries. v4's growth
# is NOT another library sweep -- it is the P3 repair (16,842 rows recovered from unsolvable to
# has-gold, which changes their VALUE and not the row count) minus P2's 1,779 refusals. So a v4 at
# the same source list is expected to be roughly FLAT in rows and much better in content, and a
# 1.25 bar would refuse a corpus that did exactly what it was asked to do. 1.10 says "meaningfully
# bigger or a stated reason", which is the honest ask.
yield_baseline_examples = 257349          # corpus_v3, corpus_id 4495a6dfe922184d
yield_ladder = [1.10, 1.25]
yield_refuse_below = 1.00                 # BELOW corpus_v3 AT ALL is the refusal.

# ── P7, THE SCORED POPULATION, PRE-REGISTERED BEFORE THE SHARD ───────────────────────────────────
# 53 ambient-trivial + 17 unwinnable + 130 informative = 200, and the two screens are disjoint at
# P = 0.0041. The headline is reported over the INFORMATIVE stratum; the other two are reported
# beside it and never averaged into it. Measured on a real campaign at S29: baseline pass@128
# 0.0745 on the informative 130 against 0.2281 over all 200, i.e. the all-200 figure is three times
# the one that is actually the experiment.
eval_population = "ambient_complement"
eval_population_n = 130
eval_report_strata = ["ambient_reachable", "informative", "unwinnable"]

# ── P5, REPORT-ONLY AND SAYING WHY ───────────────────────────────────────────────────────────────
# The C1 proxy is `single_atom_proof OR zero_gold`. Precision 0.6032 on corpus_v2 and 0.6129 on
# corpus_v3 -- IT IS SHARD-DEPENDENT, which `doc/corpus-quality-criteria.md` quotes without saying
# which shard it measured. Too noisy to cap on; carried so the next reader has the number and its
# provenance together.
c1_proxy_report_only = true
```

---

## 2 · Pre-registration table rows

Appended to `config/gates.toml`'s table, which currently ends at row 30.

```
# | 31| S32   | [S32] +               | (absent) -> full    | not yet  | corpus_v4 pre-registered  |
# |   |       | [S32.thresholds]      | stanza              |          | BEFORE the shard exists.  |
# |   |       |                       |                     |          | Additive: no existing     |
# |   |       |                       |                     |          | threshold, tier or clause |
# |   |       |                       |                     |          | moves, and `git diff` on  |
# |   |       |                       |                     |          | this file shows it        |
# | 32| S32   | yield baseline        | 192836 (v2) ->      | 257349   | [S21]'s rule RE-BASED on  |
# |   |       | yield_refuse_below    | 257349 (v3);        | measured | corpus_v3 and its refusal |
# |   |       |                       | 1.25 -> 1.00        |          | LOOSENED, because v4's    |
# |   |       |                       |                     |          | growth is content not     |
# |   |       |                       |                     |          | rows. DISCLOSED as a      |
# |   |       |                       |                     |          | loosening, with the       |
# |   |       |                       |                     |          | reasoning in the stanza   |
```

**Row 32 is the one to argue with.** It loosens a refusal, which is the direction this project
treats as suspect, and it is written as its own row rather than buried in row 31 so that it cannot
be missed. The argument is in the stanza: v4's improvement is the P3 repair changing 16,842 rows
from unsolvable to has-gold, which moves no row count at all. If the maintainer prefers the bar
stay at ×1.25 of corpus_v2 (= 241,045, already cleared) the rule becomes decoration; at ×1.25 of
corpus_v3 (= 321,687) it can only be met by another library sweep, which is a different project.

---

## 3 · `plan/P15-v4corpus/` — the four documents

| file | content |
|---|---|
| `objective.md` | the property that must hold at the end: *every example is emittable, its gold premises are present, and the corpus knows which of its rows are informative* |
| `caveats.md` | D1–D5; the `ambient_version` reachability trap; that no shard was rebuilt for the S32 repairs so v4 is the first corpus to carry them; the `corpus_id`-vs-digest hole |
| `gates.md` | this block, quoted, with each threshold's provenance |
| `grounding.md` | `doc/corpus-quality-criteria.md`, `doc/corpus-review-2026-08-19.md`, `doc/corpus-v4-audit-2026-08-22.md`, `doc/deps-v4-escalation.md`, `doc/gold-control-ceiling.md` |

Plus a P15 row in `plan/plan.md` — and note `test_no_phase_keyed_row_calls_a_stage_done_that_the_scoreboard_does_not_carry` (WR-114's mechanism) means that row must not call S32 done.

---

## 4 · W4 — the gap this draft cannot close by itself

`doc/corpus-quality-criteria.md:510` conditions **every** proposed cap on *"the W4 controlled
pair"*. `W4` occurs exactly once in the tree: in that sentence. There is no W-series.

**The honest options are two, and this draft does not choose.**

1. **Define it and run it.** Two matched pilot-40M arms differing only in corpus composition,
   scored at verified pass@32 on the ambient-complement stratum. Cost: ~2× 1.4 days on the card, and
   the card is committed to S28 until 2026-08-26. It would be the first evidence in this project's
   history that corpus composition changes a downstream number.
2. **Ship the caps without it, and say so.** Then `[S32]`'s stanza must state that every cap is
   a hypothesis with a measured *correlate* and no demonstrated cause — which is
   `doc/corpus-quality-criteria.md` §6's own wording, promoted from a caveat into the gate.

What is not an option is leaving the reference dangling. Under option 2, `doc/corpus-quality-
criteria.md:510` must be edited in the same commit, because a criteria document conditioning its
caps on an instrument that does not exist reads as though one does.

---

## 5 · What still has no producer, and must before this block is committed

`tools/measure/gate_key_producers.py` reports **zero unsatisfiable keys** for the block above — the
two that would have been (`shard.unpointed_gold_frac`, `shard.unk_row_count`) gained producers at
`7ff44c4`, and `shard.near_dup_frac_{temporal,novel_premises}` at `385b7a2`. `shard.yield_vs_v3` is
the one **new** key and it does NOT yet exist: `shard.yield_vs_v2` is the current producer's name.
Renaming or adding it is a one-line change in `scmd/data/cli.py` and is owed by the commit that
lands this stanza, not before.

Run before committing:

```bash
python tools/measure/gate_key_producers.py          # must still report exactly the 12 known keys
python -m pytest -q tests/unit/test_gate_key_producers.py
python tools/scoreboard.py verify                   # EXIT=0
```
