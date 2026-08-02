# P3 — gate details

> **`config/gates.toml` `[S6]`, `[S7]`, `[S7b]`, `[S8]` are authoritative.** Values below are
> snapshots. `[S7b]` is the largest block in the file and the one to read in full before touching
> anything in this phase.

---

## `[S6]` — shard schema, once-only build, three splits

| | |
|---|---|
| required tiers | `unit`, `cpu`, `measure` |
| required measurements | `shard.n_examples`, `shard.sufficiency_frac`, `shard.leakage_count`, `shard.near_dup_frac`, `premise.under_lp_frac` |

| key | role |
|---|---|
| `sufficiency_frac` | **1.0, no exceptions.** §3's guarantee. Emitting an example with a missing slot makes it false. |
| `leakage_count_max` | 0, on all three splits |
| `near_dup_frac_max` | Jaccard ≥ 0.9 cross-split, with offenders listed |
| `holdout_file_count` | 408 — byte-identical to the tokenizer split, by construction not by test |
| `premise_under_lp_frac_min` | 0.90 — **the F2 gate**. If it fails, `Lp` moves and §5.4 is re-measured. |
| `lp_resolved` | 64 as committed at S6. **Resolved to 80 at `[S8b]`** (2026-08-02) by the pre-registered ladder rule on the mixed population; re-pinned into §5.4 at P4. The finetuning-surface question is Track B's. |
| `novel_premises_test_frac` ± tol | ≈ 5% per LeanDojo |

**`do_not_proceed_if`** — any sufficiency violation, even one; or any split overlap; or the
deps-removed builder reachable by default.

**Why dropping is correct until GAP-M2-001's join lands.** 34,978 of 196,929 parsed blocks (17.8%)
are dropped because a resolved dependency has no declaration record. Emitting them with a missing
slot would make §3's sufficiency guarantee false — which is exactly what `sufficiency_frac = 1.0`
exists to prevent. The corpus is 160,654 against §3.2's 182,250, which moves §7.2's data-ceiling
arithmetic and is recorded as such.

---

## `[S7]` — BM25 hard negatives, near-miss bank · **RED**

| | |
|---|---|
| required tiers | `unit`, `cpu`, `lean`, `measure` |
| required measurements | `bm25.k1`, `bm25.b`, `bm25.mean_rank_true_deps`, `bm25.discriminability_gap`, `nearmiss.per_example`, `nearmiss.reject_frac` |

| key | role |
|---|---|
| `bm25_vs_bruteforce_tol` | 1e-9 |
| `gold_in_hard_negatives_max` | 0, **exact** — a true dep in a hard-negative list is a corrupted label |
| `nearmiss_per_example_min` | **the failing gate.** 1.776 measured against 3. |
| `discriminability_gap_report_only` | the gold ↔ hard gap is reported, not gated — and it came back **negative**, the good direction for R2 |
| `hard_over_random_min` | the tier must at least beat random |
| `nearmiss_inconsistent_max` | 0 — survives the tier's withdrawal; its live rationale is now `[S7b]`'s |
| `bm25_false_negative_frac_report_only` | `qu2021rocketqa`'s rate — **not yet measured**, deferred to S16 |
| `primed_name_frac_report_only` | |

### Why the row stays RED, and why that is correct

`nearmiss.per_example` measures a construction the project **withdrew the same day** the number
landed. There were three options and only one is honest:

| option | why not |
|---|---|
| move the threshold to 1.7 | moving a bar to fit a result, on a tier nobody will build |
| delete the gate | the measurement happened, cost 69.7 REPL-hours, and is the evidence the redesign rests on |
| **leave it red and say why** | ✅ the row is a true statement about a real measurement of an abandoned construction |

GAP-M2-004 is `superseded-at-S7b` — **not closed** (nothing was repaired) and **not dropped**.

**`do_not_proceed_if` was RESTATED 2026-08-01 (WR-44)** against the tiers that still exist. Until
S7b it also demanded near-misses be "FOUR-sidedly REPL-verified" and rejected a mutant whose own
binder set is inconsistent. The bank ran **three**-sided; the fourth side was pre-registered before
any code for it existed and was never measured. `refuted_frac` was **removed** as row 10 of the
pre-registration table — it turned "the battery did not close it" into a certificate for a statement
asserted to be FALSE, and no slot is now false.

---

## `[S7b]` — the v1.2 redesign · **the fork clause has FIRED**

| | |
|---|---|
| required tiers | `unit`, `cpu`, `lean`, `measure` |
| required measurements | `hyp.standalone_frac`, `hyp.joint_frac`, `hyp.lp_at_gate` — **`paraphrase.*` rows land with `paraphrase.py` itself** |

### Rendering — all five PASSED at `8890d99`

| key | role |
|---|---|
| `hyp_standalone_frac_min` | 0.99 |
| `hyp_joint_frac_min` | 0.99 — K premises from K different files in one scope |
| `hyp_unparseable_max` | 0 |
| `hyp_lp_at_gate_report_only`, `hyp_rung_mix_report_only` | the `Lp` measurement and the five-rung ladder mix |

**The bar predates the instrument, and that is checkable.** 0.99 was committed at `4d3c289`;
`scmd/lean/hypo.py` first appears at `ff65c29`. The probe corroborated a committed number rather
than motivating it — WR-37's point, and the reason the timeline is stated rather than asserted.

### Substrate — the fork clause

| key | role |
|---|---|
| `hyp_gold_elab_frac_min` | 0.95 · **measured 0.0721** |
| `hyp_gold_universe_frac_max` | 0.01 · **measured 0.6633** |
| `hyp_gold_fail_{rw_motive,instance,harness,other,def_premise}_report_only` | the failure taxonomy; `harness` measured at 0.0155, which exonerates the apparatus |
| `hyp_gold_control_real_names_report_only` | the control arm — 85% universe-class with the proof byte-unmodified |
| `hyp_gold_shared_universes_report_only` | the diagnostic that recovered **nothing** |
| `hyp_gold_excluded_no_rendering_report_only` | |

Both gated keys were committed at `b9cdea8`, **before the harness existed**; evidence at `b606c78`.

**What the clause says a firing MEANS — read this before acting.** The clause states that either
half firing means the loss is material in R12's sense, the "exclude and count" branch is **closed**,
and the action R12 names — return to substitute-back, which forfeits `paraphrase` — is a **FORK the
maintainer decides, not a fix this stage may apply**. So:

> **A firing here STOPS the stage rather than moving a bar.**

This is the most important sentence in the phase. The gate was written to make the fork a decision
rather than a drift, and it worked exactly as intended.

**The minted-globals branch needs its own pre-registered bar before it is run.** Same discipline:
the bar lands in `[S7b]` first, then the 1,500-target sample re-runs under a minted builder with the
same harness and the same strata.

### Paraphrase — pre-registered, `paraphrase.py` not yet written

| key | role |
|---|---|
| `paraphrase_equiv_proved_frac` | 1.0 |
| `paraphrase_planted_negative_rejected` | a known non-equivalent pair must be refused |
| `paraphrase_label_valid_frac` | 1.0, gated **over emitted examples** — the gold proof re-elaborated against the paraphrased slot |
| `paraphrase_label_prerepair_frac_report_only` | the rate before certificate repair |
| `paraphrase_cert_coverage_weighted_report_only` | **citation-weighted certificate coverage — this bounds `p`** |
| `paraphrase_cert_tactic_split_report_only` | closing tactic per certificate |
| `paraphrase_operator_mix_report_only`, `paraphrase_operator_yield_report_only` | `arg_swap` dominance is a type-level operator signature |
| `paraphrase_per_example_report_only` | |
| `mixture_endpoint` | `[0.10, 0.25, 0.65]` — the 3-tier endpoint; the **schema major bump** |
| `mixture_realised_report_only` | |
| `name_collision_max` | 0 |
| `nearmiss_inconsistent_max` | 0 — hypothesis rejection, retained from `xin2024deepseekprover` |

**Every one of these was committed while `paraphrase.py` verifiably did not exist.** That is
pre-registration in the full sense WR-11 established, and it is the property that cannot be repaired
afterwards.

---

## `[S7c]` — the slot-scope probation · Track B

| | |
|---|---|
| gated keys | **two, deliberately** — a control and an imported requirement; findings stay report-only |
| fixture | `tests/fixtures/slot_closure.json` (host recorded — `[m]` provenance asserted by test, not comment) |

| key | role |
|---|---|
| `slot_closure_gold_witness_frac_min` | the instrument's **control** — gold must resolve (~1.0) or the script is reading its own bug and every other row is void. **PASSES at 0.9977.** |
| `slot_closure_per_example_usable_frac_min` | **0.99**, derived from §3's sufficiency argument (a slot the verifier's scope cannot name = a missing slot), not from any measurement. Currently failed by the design on **both** substrates: minted_full 0.947006, hypothesis_full 0.952118. Binds the commit that lands an S7c report; deliberately not in `required_measurements` until then. |
| per-tier resolvability, K=64 per-example, mixture-under-filter | **report-only** — turning a number the phase just learned into its own bar is the move WR-20 refuses |

`test_the_findings_are_report_only_until_a_host_re_derives_them` and
`test_the_measured_host_is_recorded_so_the_m_marker_has_provenance` enforce the block's shape.

---

## `[S8b]` — pretraining corpus freeze · Track A · **block landed before the code**

In `gates.toml` as of 2026-08-02, ahead of every line of S8b implementation — the same
bar-predates-instrument discipline WR-37 verified for `[S7b]`. Required tiers `unit, cpu, measure`;
**no `lean` tier, and its absence is an assertion** — S8b is Lean-free by construction, and
declaring a tier the stage cannot populate is `[S1]`'s lesson.

| key | role |
|---|---|
| `sufficiency_frac` | 1.0, re-measured on `corpus_v2` — unchanged, no exceptions |
| `leakage_count_max` | 0 on all three splits, re-measured |
| `mixture_realised_maxdev` | **gated at 0.0041** against the 3-tier endpoint `[0.10, 0.25, 0.65]` — the re-measure GAP-M2-005 has been waiting for. Not a new number: it is `k_freq_maxdev`'s 3σ binomial bound at p=0.25, n=100k. |
| `name_collision_max` | 0. The **universe is specified once, in `[S7b]`** (488,820 public names, including the 130,180 ambient ones — S7c's correction); this block points at it and `test_gates_name_collision_universe.py` enforces that there is exactly one specification. |
| `names_suffixed_frac` ± tol | 0.0735 ± 0.010, plus `names_underscores_mean` 1.888 ± 0.20 — cited-name morphology, re-derived `[m]` 2026-08-02. GAP-M2-003's surviving constraint, now carrying §9's argument: the inverted ablation pair must differ in memorability alone. |
| `names_per_epoch` | **`false`** — the declared knob, decided: names are a pure function of `(corpus_id, example_id, slot)` with no epoch term, so C2's repetition argument keeps meaning what §7.2 measured. |
| `position_impossible_dep_count` | 0 — the 958 self-cites + 135 below-target cites do not ship |
| `premise_under_lp_frac_min` | 0.90 **on the mixed population** — the arbiter of the GAP-M2-001 bank join |
| `lp_ladder` | `[64, 80, 96, 112, 128]`. **The rule was pre-registered, the value measured after** — and the rule fired: the mixed population gives **0.8994 at 64** and **0.9439 at 80**, so `lp_resolved = 80`. A miss by 0.0006 is exactly the shape that invites rounding a bar; having the rule first is what made it a decision. **The join stands** — a rung cleared, so the refuse-and-ship-SOURCE-only branch is not reached. Cost: 4,224 → 5,248 encoder tokens/example. |
| `shard_schema`, `config_schema`, `readers_refuse_v1` | 2, 2, true — the 3-tier major bump stated as a threshold so the report carries it |
| `slot_chi2_max`, `k_freq_maxdev`, `dataloader_ex_per_s_min` | S8's assembly gates re-measured against `corpus_v2` |
| `default_draw_filtered`, `slot_text_style` | `false`, `"SOURCE"` — what does not change, pre-registered so it cannot drift |

**The mixture gate forces a construction change, and that is the point.** `tier_counts` allocates
the integer remainder by largest fractional part, which is deterministic and *biased*: at K=8 the
exact split `(0.5, 1.25, 3.25)` hands the remainder to `random`, over-serving the smallest weight at
the small arities. Simulated over corpus_v1's real `|gold|` distribution and the real `choose_k`
stream, allocator only **[d]**: largest-remainder `maxdev 0.0033`, stochastic rounding `0.0004`.
Largest-remainder would *pass* — with 20% of the budget left for every real corpus effect, i.e. a
gate measuring its own rounding rule. S8b moves the remainder onto the per-example rng, so
`E[realised] = nominal` and a firing means a **pool** cannot supply the mixture. S6's `Lp`
precedent: the threshold does not move, the thing it measures does.

**`do_not_proceed_if`** inherits S6's and S8's clauses, and adds the Track A/Track B boundary with
two live instruments: `test_the_default_draw_is_unfiltered` and
`test_paraphrase_py_is_not_written_at_s8b` (`tests/unit/test_gates_s8b_scope.py`). Either firing is
scope creep into a maintainer decision.

---

## `[S8]` — per-epoch assembler, dataset, ablations

| | |
|---|---|
| required tiers | `unit`, `cpu` |
| required measurements | `assemble.slot_chi2`, `assemble.k_freq_maxdev`, `assemble.dataloader_ex_per_s` |

| key | role |
|---|---|
| `slot_chi2_max` (df 63), `slot_obs_over_exp_maxdev` | §7.1 requires gold-slot uniformity explicitly; the named failure is **the pointer head learning a position prior** |
| `k_freq_maxdev` | `K ~ U{8,16,32,64}` |
| `curriculum_sum_tol` | 1e-9 at 1,001 points |
| `dataloader_ex_per_s_min` | 707.4 |

**`do_not_proceed_if`** — gold-dependency slot positions not uniform over `[0, K)`; or epoch 37 built
alone differing from epoch 37 built in sequence.

**Re-measured after S7b.** The mixture gate is re-measured against the new endpoint, and
`batch_golden.npz` plus the fixtures regenerate through `make fixtures-review --accept`.
GAP-M2-005's supersession is evidence, not a pass.

---

## Cross-cutting: what `SCOREBOARD.md` shows and why

| stage | row | read it as |
|---|---|---|
| S6 | green | valid; its re-entry executes inside S8b |
| S7 | **RED** | true. One gate, on a withdrawn tier. The stale-gate warning cleared when node1 re-emitted at `42c3ea7`. |
| S7b | green | green **on the rendering half**. The substrate keys fired and stopped the stage; the one standing stale-gate warning across all committed reports is S7b's, and it **rides the fork decision**. |
| S7c | *(no row)* | S7c makes no stage claim — its fixture is not a stage report; two gated keys live in `gates.toml`, one passing, one binding the future S7c report |
| S8b | *(none yet)* | the next Track A stage; its row appears when its report lands |
| S8 | green | valid; its 3-tier re-entry executes inside S8b |
