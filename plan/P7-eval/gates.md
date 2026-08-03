# P7 — gate details

> **`config/gates.toml` `[S14]`, `[S15]` are authoritative.** Values below are snapshots.

---

## `[S14]` — pass@k estimator and diagnostics

| | |
|---|---|
| required tiers | `unit`, `cpu` |
| required measurements | `passk.bruteforce_agree`, `afp.fixture_exact`, `tau.fixture_exact` |

| key | role |
|---|---|
| `bruteforce_agree` | 1.0 — the estimator against exhaustive enumeration for all `n ≤ 12` |
| `n_gt_k_enforced` | true — `pass_at_k` **raises** when `n ≤ k` |

**`do_not_proceed_if`** — `pass_at_k` does not raise when `n ≤ k`.

The shortest `do_not_proceed_if` in the file, and it guards the most-quoted number in the project.

---

## `[S15]` — eval harness, five ablations, gate machinery

| | |
|---|---|
| required tiers | `unit`, `cpu`, `lean`, `gpu` |
| required measurements | `eval.gold_oracle_pass1`, `eval.verify_per_s` |

| key | role |
|---|---|
| `gold_oracle_pass1` | **1.0, no tolerance.** If gold proofs do not verify, every pass@k number afterwards measures the harness rather than the model. **MEASURED 0.985 (197/200) and the clause FIRED — P8 is stopped.** See below: the bar did not move, and the three failures are characterised. |
| `corrupted_gold_pass1` | 0.0 — the oracle must also be able to say no |
| `verify_per_s_min` | 8.0 at 16 workers, **re-measured**: the 1–5 s/check estimate predates the K-slot substrate |
| `naive_estimator_in_passk_rows` | 0 — enforced in the store, not only at the call site |

**`do_not_proceed_if`** — the gold-proof oracle is below 1.000. **It fired at `d273b3d`.**

### What the firing is, and why it unblocks rather than blocks

S15 measured its own stop clause honestly, landed RED, refused to move the bar, and recorded three
characterised failures. What no document connected until 2026-08-03 is that those three are
**GAP-M4-001's three named residuals**, on the same 200-row `gold_oracle.jsonl` that S3's own oracle
scores **1.000** on — and that `eval.gold_oracle_pass1` and `[S5]`'s `tok.repl_clean_canonical_frac`
are the **same 197/200**, the latter committed as a report-only `pass`.

Re-derived against a live REPL (`references/lean/notes/syntax-and-parsing.md`, two probes), the three
are **three different mechanisms in two modules**, and only one of them is M7's:

| # | target | owner | mechanism | cost to fix |
|---|---|---|---|---|
| 1 | `IsNonarchimedean.apply_sum_le` | **M4** | the tactic keyword `induction` suffix-matches the dep `Finset.induction`; an unknown tactic is a **parse** error | one membership test against `NON_IDENTIFIER_TOKENS`, which already contains it — **1 of 602** occurrences on the fixture |
| 2 | `CategoryTheory.PreGaloisCategory.exists_lift_of_mono` | **M1** | a **misresolution**: two constants end in `Sigma.desc`, and `import Mathlib` offers a nearer namespace match than the target's own closure contains | resolve against the declaration's import closure, or at minimum count deps absent from it |
| 3 | `Profinite.NobelingProof.GoodProducts.linearIndependentAux` | **M1** | a `TermInfo` ident range covering one character *inside* a longer identifier; **not** stage-1 conservatism — `admissibility()` is clean and the verdict says `decided_at='stage2'` | one maximality condition in `ident_atoms`'s guard |

**So P8 is blocked on three small defects with named owners, not on an unknown and not on the
corpus** — and *not* on "an offsets-emitting pass", which `references/SOLUTIONS.md` proposed and
which closes only row 1. Two of the three are M1's, so P7 cannot close this alone.

**Three things must land together with the re-measurement**, all pre-registered in `[S15.thresholds]`:
`oracle_agrees_with_tok_repl_canonical` (the two rows are one quantity and a cross-report check in
`scoreboard.py verify` asserts it — WR-58's `Close by`), `oracle_fail_by_mechanism_report_only` (so
an emission prints the decomposition), and `oracle_uses_the_corpus_filter_configuration` — today the
oracle calls `dep_occurrences` with neither `used_constants` nor `term_spans` while `build.py`
passes the former, so **the oracle measures a weaker filter than the corpus is built with** and
197/200 is a lower bound. Fixing that changes the fixture's sha256 and therefore both attestations:
one commit, both reports.

**The ledger edits are a node1 job and are deliberately not done from a laptop.**
`test_the_committed_report_carries_the_gap_ledger_it_was_emitted_from` couples each report to its
ledger, so editing `reports/gaps/S5.json` (GAP-M4-001's `blocks` must gain `S15`) or
`reports/gaps/S15.json` (GAP-M7-001's "different populations" and "failure 3 is a corpus defect"
sentences are both refuted) without re-emitting turns the tree red. Both ledger corrections land in
the commit that re-emits S5 and S15 on a host with a REPL.

---

## The oracle is upstream of everything, including its own stage

`scmd.eval.cli oracle --n 200` is the last link in the end-to-end chain that runs **before any GPU
time is spent**:

```bash
python -m scmd.lean.cli selfcheck --with-lean
python -m scmd.tok.cli verify --holdout
python -m scmd.data.cli stats --shards $SCMD_DATA/shards/<corpus_id>
python -m scmd.model.cli invariance --tier pilot --dtype fp64,fp32,bf16
python -m scmd.eval.cli oracle --n 200          # ← must be 1.000
python -m scmd.train.run --config configs/smoke.toml --steps 200
python -m scmd.report.cli freeze --run <run_id> && python -m scmd.report.cli verify …
```

**Two v1.2 links must land before the oracle can even be attempted:** the corpus rebuild (substrate
+ randomised names + 3-tier mixture, schema major bump) and the gold-proof rewrite to slot names.
Whether it *can* reach 1.000 is decided by P3's substrate fork and by label validity — not by
anything in this phase.

---

## Two things this phase must report that are not gated

**The admissibility-rejection rate**, beside pass@k. GAP-M2-009 withdrew the claim that the
substrate makes admissibility structural, so stage 2 of `verify()` is still rejecting candidates and
the rate is a fact about the task, not a diagnostic.

**Which protocol produced each number.** The probe protocol (200 theorems, `n=4`, no repair, every
10 epochs) and the full campaign (`n=64`, pool=16) are not comparable, and a row that does not say
which it came from will eventually be compared to one from the other.
