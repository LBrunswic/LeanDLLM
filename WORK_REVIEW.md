# WORK_REVIEW — conformity audit of the build against the staged plan

**Review of:** `4d3c289` — S7 committed **RED**, S8 green, and the two S7b design commits that
withdrew the `near-miss` tier and chose the hypothesis-style substrate ·
**sixth edition, re-audited 2026-08-01 13:55 UTC**
**Reviewed against:** `~/.claude/plans/read-the-whitepaper-design-warm-micali.md` (module contracts, stage
acceptance criteria, honesty controls), `config/gates.toml`, and the `references/` library under
pass 8: quotes against archived PDFs, `SOLUTIONS.md` dispositions resolved to `file:line`, and the
whitepaper amendment discipline against the frozen v1.1.
**Reviewer:** a separate audit thread, via the `stage-audit` skill. No tests were re-run; every
finding is derived from committed reports, `reports/_raw/*.json` session records, the artifacts under
`$data_root` on **both hosts**, and the source. Every `Verify` command below was executed verbatim
during this pass.

**Standing: 44 findings · 0 open · 0 in flight · 44 closed. None blocking.** The last open
finding, [WR-31](#wr-31), closed 2026-08-02: its ledger half landed through the full four-tier S5
re-emission on node1 (`bde7564`, green, 1002 passed · 0 failed, evidence `973edaf3d6e08b50`),
after `bbfd88f` and `539a3a3` removed the two harness collisions the closing attempt surfaced.
Re-derived by counting the table at this closure, not copied forward — 44 rows, 44 **CLOSED**.

> **Status recorded 2026-08-01 ~17:00 UTC, at `8890d99`.** The sixth edition was written against
> `ff65c29` plus an uncommitted `[S7b]` block; the working thread has since acted on the finding
> that mattered. **WR-37's rendering half is closed** — `[S7b]` committed at `13fc7ce` *before*
> `hypo-bank` reported, all five keys measured and passed at `8890d99`, and the comment corrected in
> the direction the finding pointed. Its **paraphrase half is untouched** and still pre-registerable
> in the full sense, so the finding stays IN FLIGHT rather than closed. **WR-44 is unchanged and now
> overdue**: `[S7]` still carries `nearmiss_refuted_frac_report_only` and a four-sided
> `do_not_proceed_if` gating a withdrawn tier, and `gates.toml` has been touched twice since without
> reconciling them. **WR-38 is unchanged** — nothing evaluates `do_not_proceed_if` at any stage,
> which is why S7b's four-clause block passed unread. **WR-40 is unchanged**: the stale BM25 numbers
> in `CLAUDE.md` are still there, deliberately.
>
> New since the edition, and not yet audited: **S7b is green** (`bdf4b603907bb94e`, 925 tests across
> unit/cpu/lean/measure), GAP-M2-006 and GAP-M2-007 are closed, **GAP-M2-008 is opened MAJOR and
> unmeasured** (a hypothesis cannot be universe-polymorphic), GAP-M2-009 is closed by withdrawal
> (hypothesis-style does not make admissibility structural), and GAP-M2-001 has a measured fix
> awaiting a join. A seventh edition should audit those four claims and the three scanner defects the
> pre-registered gates caught — the audit's own question being whether a gate catching three real
> bugs is evidence the gates work or evidence the code was under-reviewed before them.
>
> **Post-merge note, recorded at the 2026-08-01 merge of `wr/integration` (four `wr/*` branches on
> `53e72ee`).** The block above is kept as the record it was; every "unchanged" in it has since
> moved, on the branches rather than on main. **WR-37's paraphrase half is pre-registered** in
> `[S7b.thresholds]` while `paraphrase.py` still does not exist — the window was used, not lost —
> and the finding CLOSES. **WR-44's reconciliation landed**: `nearmiss_refuted_frac_report_only`
> removed as row 10 of the pre-registration table, `[S7]`'s four-sided clause restated against the
> tiers that exist. **WR-38 closed** by `test_every_stop_condition_names_a_live_instrument` — the
> cheaper honest option, with full clause evaluation left as the stronger future one. **WR-40 and
> WR-35 closed**: the corrected BM25 series (8,698; gold 32.6674 against 54.4892) now stands in the
> ledger and `CLAUDE.md`, so the sixth edition's rule "leave the stale paragraph in place" dies with
> the finding it served. The sixth edition's own standing — 17 open · 1 in flight · 26 closed — and
> its seventh-edition questions remain the record of what was true when written; the standing line
> at the top is the merged table's count. Whether `8890d99`'s byte-checked bank copy unblocks
> WR-31's ledger half on this host is the seventh edition's to settle, not this note's to assert.
**Freshness:** re-derived at **13:55 UTC** against `4d3c289`, then **again at 15:10 and 15:25 UTC
against `ff65c29`**, which landed while this edition was being written — the freshness rule earning
its place for the third edition running, and twice within this one. At the final re-derivation the
working tree is actively moving: `config/gates.toml`, `scmd/data/{cli,premise}.py`,
`scmd/lean/{cli,corpus}.py` modified and `tests/integration/test_int_lean_hypo.py` untracked, all of
it S7b rendering work. Findings below are stated against `ff65c29` plus the uncommitted `[S7b]`
block, and WR-37 says which is which.
`python tools/scoreboard.py verify` returns `EXIT=0` on all ten
reports and — for the first time since the fourth edition — **warning-free**: the S6 stale-gate
warning the fifth edition recorded is cleared, because `3698361` committed the `[S6.thresholds]`
keys and re-emitted S6. node1 is two commits behind with `M scmd/data/cli.py` uncommitted, which
matters only for WR-35's artifact and is stated where it does.

**What `ff65c29` changed for this audit, checked rather than assumed.** It is S7b's rendering work —
`scmd/lean/hypo.py`, a five-rung ladder, and a `hypo-bank --sample` probe reporting **0.9925
standalone over 400 cited premises**. It touches none of the eight new findings' subjects except
one, and it makes that one sharper: **WR-37's ≥ 0.99 clause now has an instrument**, so the clause
can no longer be pre-registered in `gates.toml` — only transcribed, with its timeline stated. WR-37
carries the update inline. `config/gates.toml` is still untouched since `3698361`
(`git log --oneline -1 -- config/gates.toml`), so WR-37 and WR-44 both stand as written. The commit
also swept this file's in-progress sixth edition into itself; the 51 lines added afterwards are the
sixth-edition summary and nothing else was displaced.

**Trust-pass scope, stated rather than implied.** `Verify` was re-executed verbatim for the ten
findings that were open, the four closed this edition, and the eight new ones — 22 commands.
Findings closed at S2/S3 and stable across two prior editions were **not** re-run. Where a command
is published below it is the one that ran; the WR-42 probe count was corrected from a looser first
grep (28) to the exact figure (**23**) before publication, which is rule 2 doing its job.

**The fifth edition shipped stale, and it shipped stale inside the commit that fixed it.** It was
committed in `737ce03` still showing WR-27 and WR-28 as `IN FLIGHT`, when its own parent `3698361`
had already closed both and recorded the closures in `reports/gaps/S7.json`. The file was one commit
behind its own evidence at the moment it landed — the failure its rule 8 exists to prevent, and the
first thing this edition repairs.

**What this edition finds is two pre-registration/enforcement gaps and six record-level defects.**
The one worth acting on today: `gates.toml` has **no `[S7b]` section at all** (**WR-37**), so all
seven of the plan's S7b acceptance clauses — including a ≥ 0.99 bar that CLAUDE.md and the plan both
call *"gated"* — live in prose alone. That is WR-34's shape recurring one stage later, and the
window is open exactly as long as `paraphrase.py` does not exist. Its sibling is structural:
**nothing evaluates `do_not_proceed_if`, at any stage** (**WR-38**) — `scoreboard.py` copies the
string and renders it, and the only test asserts it is non-empty. S7's clause demands *four-sided*
verification against a three-sided bank, `status_reasons` never mentions it, and S8 proceeded to
green. The record-level six: a gap not superseded with its siblings (**WR-39**), a committed report
that contradicts itself on BM25 with CLAUDE.md propagating the losing half (**WR-40**), a candidate
denominator that silently excludes 941 unlabelled failures (**WR-41**), a commit disclaiming a lean
run its own tree records (**WR-42**), a `Tests:` trailer matching no session (**WR-43**), and
`gates.toml` lagging the S7b withdrawal (**WR-44**).

**What came through clean.** The whitepaper amendment discipline: 261 lines of diff against the
frozen v1.1 and **zero** `[m]` figures altered or removed, with Appendix B recording the v1.1
Alchemy misreading explicitly rather than quietly correcting it. The S7 bank re-derives from the
artifact exactly — 128,911 mutants, 45,300 premises, 10,798 chunks, 0 failed. The 1.776 decomposition
is arithmetically exact in both directions. And `nearmiss_per_example_min = 3` was **not moved**
despite S7 going red on it: the RED was committed instead, which is the WR-20 discipline holding
under the most pressure it has faced.

## How to use this file

Each finding has an ID, a severity, the plan text it is measured against, the observed state, a
**Verify** command a worker can run to confirm or refute it independently, and a **Close by** clause
stating what evidence retires it. **A finding is closed by evidence, not by assertion** — the same
rule the project applies to itself. When you close one, edit its status line here in the same commit
that carries the evidence.

Severity:

| | meaning |
|---|---|
| **BLOCKER** | trips a `do_not_proceed_if`, or a module-contract element is absent from the code |
| **MAJOR** | an acceptance criterion is unmet, unmeasurable, or silently downgraded |
| **MINOR** | the work is right and the record of it is not |

Status values: `OPEN` · `IN FLIGHT` (someone is demonstrably working it) · `CLOSED (<evidence>)` ·
`WONTFIX (<reason>)`.

## Findings

| id | sev | stage | one line | status |
|---|---|---|---|---|
| [WR-01](#wr-01) | BLOCKER | S3 | `verify()` has two conjuncts, not three — `axioms_ok` does not exist | **CLOSED** (`f7b676f`) |
| [WR-02](#wr-02) | BLOCKER | S3 | gold-proof oracle 0.9700, below the `gold_oracle_min = 1.0` do-not-proceed bar | **CLOSED** (`_raw/…T123337Z`) |
| [WR-03](#wr-03) | BLOCKER | S3 | `canon.yield` never measured; the corpus canonicalisation run has not happened | **CLOSED** (corpus pass: 10,846 attempts, yield 0.8649, 23,663 premises made explicit) |
| [WR-04](#wr-04) | MAJOR | S3 | canonicalisation's pre-registered directional prediction has no measurement key | **CLOSED** (`f7b676f`) |
| [WR-05](#wr-05) | MAJOR | S2→S3 | "60/60 exact dep-set equality" is unimplementable — the fixture was never built | **CLOSED** (deviation recorded in `[S3.thresholds]`; exactness test named) |
| [WR-06](#wr-06) | MAJOR | S3 | `deps_v2(t) ⊆ deps_v1(t)` per-theorem containment unimplemented, though tooled for | **CLOSED** (`test_no_extracted_dep_is_absent_from_the_proof_text`, zero tolerance) |
| [WR-07](#wr-07) | MAJOR | S3 | 60,167 elaborator-unconfirmed deps accepted on an unquantified explanation | **CLOSED** (audited: 93.8% of the residue is tactic arguments) |
| [WR-08](#wr-08) | MAJOR | S3 | deps figures carry no corpus-coverage qualifier (173 files not ok, 362 with problems) | **CLOSED** (`deps.files_ok`) |
| [WR-09](#wr-09) | MAJOR | S2 | `corpus_mini` is 1.67 MB against a 500 KB criterion; disclosed only in a test comment | **CLOSED** (`corpus_mini_bytes_max`, S2 re-emitted `fe72a2a3`) |
| [WR-10](#wr-10) | MINOR | S2 | two acceptance criteria silently became `report-only` | **CLOSED** (population paragraph in `[S2.thresholds]`, S2 re-emitted) |
| [WR-11](#wr-11) | MAJOR | process | `canon_yield_min` claims pre-registration from an uncommitted file | **CLOSED** (`f7b676f`) |
| [WR-12](#wr-12) | MINOR | process | three thresholds have moved, all downward, with no single place that says so | **CLOSED** (pre-registration-changes table at the head of `[S3]`) |
| [WR-13](#wr-13) | MINOR | docs | CLAUDE.md names an S3 input that S3 does not read | **CLOSED** (`f7b676f`) |
| [WR-14](#wr-14) | MINOR | docs | `whitepaper.md` cites a report that does not exist yet | **CLOSED** (`reports/S3-M1-lean.md` emitted, `3decf036829b68d9`) |
| [WR-15](#wr-15) | MINOR | process | ~3,400 uncommitted lines in one working tree, no intermediate commits | **CLOSED** (`f7b676f`) |
| [WR-16](#wr-16) | MINOR | S3 | the S3 commit's `Tests:` trailer gives one session's counts under another's timestamp | **CLOSED** (green lean session `2026-07-31T134403Z`, 454p 0f) |
| [WR-17](#wr-17) | MAJOR | S3 | the oracle's only 200/200 runs predate the fix that made `axioms_ok` fire | **CLOSED** (oracle 200/200 re-run WITH `axioms_ok` firing, same session) |
| [WR-18](#wr-18) | MAJOR | S3 | the lean-tier idempotence check self-skips, with no GAP id, in every recorded session | **CLOSED** (idempotence test executes and passes, same session) |
| [WR-19](#wr-19) | MINOR | process | the new revisions table says "every" and lists 3 of 6 pre-registration moves | **CLOSED** (7 rows, removals included) |
| [WR-20](#wr-20) | MINOR | S3 | both canonicalisation direction gates are non-strict, so "unchanged" passes | **CLOSED** (keys required) · bounds **WONTFIX** (post-measurement tightening refused, with reason) |
| [WR-21](#wr-21) | MAJOR | S3 | the documented re-derivation and `make report-S3` both read the superseded `deps_v2` | **CLOSED** (`b1ce008`) |
| [WR-22](#wr-22) | MINOR | S3 | the S3 commit attests a session that did not produce the S3 report | **CLOSED** (`scoreboard.py trailer` — the block is generated, sessions named; history immutable) |
| [WR-23](#wr-23) | MINOR | process | this file's bodies contradicted its own summary table for three commits | **CLOSED** (this edition) |
| [WR-24](#wr-24) | MINOR | S3 | `deps.files_ok`'s source string pairs the row with a different partition | **CLOSED** (partition clause in the source string; S3 re-emitted) |
| [WR-25](#wr-25) | MINOR | docs | the heartbeat correction is an `[m]` figure with no re-derivation path | **CLOSED** (`tools/measure/{nonelab_audit,dot_on_local_rate}.py` + fixtures; the letter does not reproduce — mechanism holds, 8.6% superseded at 0.49%) |
| [WR-26](#wr-26) | MINOR | process | `SCOREBOARD.md` shows S3 green with no mark for a substituted criterion | **CLOSED** (generated `dev` column, counted from `gates.toml`'s `DEVIATION` blocks; unmarked disclosures surface once marked) |
| [WR-27](#wr-27) | MAJOR | S6 | two split-fraction rows carry a target and a tolerance and cannot fail; temporal is 0.0304 against a displayed 0.05 | **CLOSED** (`3698361`) |
| [WR-28](#wr-28) | MINOR | S6 | `shard.premise_truncated` reads "cut at Lp=." and pairs a per-occurrence count with a distinct-premise percentage | **CLOSED** (`3698361`) |
| [WR-29](#wr-29) | MINOR | S6 | the near-duplicate basis changed after `pp_type` missed the gate; absent from the table that says "every gate that has moved" | **CLOSED** (row 9 of the pre-registration table, with the Lp-vs-near-dup distinction stated under it) |
| [WR-30](#wr-30) | MINOR | process | the `measure` tier has no capability attestation, and `CLAUDE.md` says a gate refuses a laptop one | **CLOSED** (`artifact_sha` attestation, enforced from `REPORT_SCHEMA` 2; schema-1 reports exempt; `CLAUDE.md` sentence corrected) |
| [WR-31](#wr-31) | MINOR | S5 | `render_exact_frac`'s population is 135,672 proofs; the gap ledger and `CLAUDE.md` restate it as 196,929 blocks | **CLOSED** (both `CLAUDE.md` lines corrected; the ledger sentence landed by full four-tier S5 re-emission on node1 — `bde7564`, green, evidence `973edaf3d6e08b50`) |
| [WR-32](#wr-32) | MINOR | S4 | the S4 commit's `evidence_id` and test count resolve to nothing in the tree, and the report does not say it was re-emitted | **CLOSED** (`superseded` field + `scoreboard.py supersede`; the S4 report now names `2bfe6c5` and the dangling `f58b07fd7b63826d`) |
| [WR-33](#wr-33) | MAJOR | process | `bm25.hard_over_random` was measured 16 minutes after the fourth edition's warning, with its gate still uncommitted | **CLOSED** (`3698361` — the record; the pre-registration itself is unrepairable and the comment says so) |
| [WR-34](#wr-34) | MAJOR | S7 | the amended S7 near-miss criteria are prose-only while the bank pass consuming their window runs | **CLOSED** (`3698361`, pre-registration half only — enforcement is [WR-38](#wr-38)) |
| [WR-35](#wr-35) | MINOR | docs | CLAUDE.md's S7 narrative quotes a gold/hard pair that matches no artifact on either host | **CLOSED** (with [WR-40](#wr-40) — CLAUDE.md quotes the committed report's pair, labelled `k1=20, b=1`) |
| [WR-36](#wr-36) | MINOR | docs | `SOLUTIONS.md` states a §9 control in the present tense against an empty `scmd/model/` | **CLOSED** (clause added: "specified at S9 (plan), not yet code") |
| [WR-37](#wr-37) | MAJOR | S7b | `gates.toml` had no `[S7b]` section — all seven acceptance clauses prose-only, including one called "gated" | **CLOSED** (`13fc7ce` committed the rendering half, all five keys then PASSED at `8890d99`; paraphrase half pre-registered in `[S7b.thresholds]` ahead of `paraphrase.py`; probe-timeline comment corrected) |
| [WR-38](#wr-38) | MAJOR | process | nothing evaluates `do_not_proceed_if`, at any stage; S7's four-sided clause never fired and S8 proceeded | **CLOSED** (`test_every_stop_condition_names_a_live_instrument` — the cheaper honest option; full clause evaluation remains the stronger future one) |
| [WR-39](#wr-39) | MINOR | S7→S8 | GAP-M2-003 was not superseded with its two siblings, and still says it blocks a green S8 | **CLOSED** (superseded-at-S7b in both ledgers, `blocks` emptied, both reports propagated; pinned by the ledger↔report test) |
| [WR-40](#wr-40) | MINOR | S7 | the committed S7 report contradicts itself on BM25; CLAUDE.md propagates the pre-fix half | **CLOSED** (ledger re-derived from the shipped grid and propagated; pinned by `tests/unit/test_reports_gap_prose.py`) |
| [WR-41](#wr-41) | MINOR | S7 | the bank's published candidate denominator silently excludes 941 unlabelled failures | **CLOSED** (`context-failed` terminal code + closed `REASON_CODES` set; denominator restated as 225,953; bank re-derives exactly) |
| [WR-42](#wr-42) | MINOR | S7b | `737ce03` disclaims a lean run its own tree records — 23 probe tests green, uncredited | **CLOSED** (`references/lean/INDEX.md` records 835p · 0f · 23 probe tests · hyperlolipop 10:42:36Z; `737ce03` immutable) |
| [WR-43](#wr-43) | MINOR | S8 | `eb55806`'s `Tests:` trailer says 689 passed; no session on either host reports 689 | **CLOSED** (`scoreboard.py trailer` + a commit-msg counts check; `eb55806` itself immutable) |
| [WR-44](#wr-44) | MINOR | S7b | `gates.toml` has not moved since `3698361` and now lags the S7b withdrawal | **CLOSED** (`refuted_frac` removed as row 10 of the pre-registration table; `[S7]` clause restated; `nearmiss_inconsistent_max` carries its paraphrase rationale) |

---

### WR-01
**`verify()` has two conjuncts, not three — `axioms_ok` does not exist.** · BLOCKER · S3 · **CLOSED** (`f7b676f`)

The M1 module contract: *"`AMBIENT_V1` is **data**, versioned in git (structural + automation tactic
sets, **allowed axioms `propext, Classical.choice, Quot.sound`**). `verify()` is a **two-stage
gate**: `closed ∧ admissible ∧ axioms_ok`."*

Observed at the time of the first edition: `scmd/lean/verify.py:224` was `return self.admissible and
self.correct`. `AmbientTheory` carried `automation`, `structural`, `keywords` and no axiom set.
`sorryAx`, `axioms_ok`, `allowed_axioms` and `#print axioms` occurred **nowhere** in `scmd/`,
`tests/` or `config/`.

**Verify:** `grep -rn "sorryAx\|axioms_ok\|allowed_axioms\|print axioms" scmd/ tests/ config/`
**Close by:** an `axioms` field on `AMBIENT_V1` (bumping `AMBIENT_VERSION` deliberately turns
`test_the_declared_sets_are_frozen_by_digest` red, which is the designed signal); a third conjunct in
`Verdict.verified`; and a lean-tier test in which a `native_decide` proof is `correct` and
**not** `verified`.

**Closed 2026-07-31, verified this pass.** All three clauses land, and the *"absent from the code"*
condition that made this a BLOCKER is gone. `Verdict.verified` is
`self.admissible and self.correct and self.axioms_ok` (`scmd/lean/verify.py:246`);
`AMBIENT_V1.axioms = ALLOWED_AXIOMS` is data (`scmd/lean/ambient.py:153,179`); `_axioms_ok`
(`:313`) runs `#print axioms` on the reply env and parses against the allowlist; the lean-tier test
is `test_a_native_decide_proof_is_correct_and_not_verified`
(`tests/integration/test_int_lean_verify.py:213`), asserting `v.correct` **and**
`not v.axioms_ok and not v.verified` — it passed at `2026-07-31T12:42:19Z`. The digest signal fired
as designed: `test_the_declared_sets_are_frozen_by_digest` went red at 12:30:46Z and green at
12:31:08Z, and `tests/unit/test_lean_ambient.py:110` records the move `ed819f8b…` → the new digest
with its reason. The allowlist shape is justified by measurement rather than by convention — at this
pin `native_decide` cites a *generated* `…_native.native_decide.ax_1` rather than
`Lean.ofReduceBool`, which a denylist would have missed.

Two residuals, both filed separately rather than left inside this close: the check has never run
across the oracle population (**WR-17**), and the lean tier has no green session (**WR-16**).

---

### WR-02
**Gold-proof oracle at 0.9700, below the do-not-proceed bar.** · BLOCKER · S3 · **CLOSED** (`reports/_raw/2026-07-31T123337Z-hyperlolipop.json`)

`gates.toml` `[S3]`: *"…or the gold-proof oracle is below 1.0"* is a `do_not_proceed_if` clause, and
`gold_oracle_min = 1.0`.

Observed at the first edition: `reports/_raw/2026-07-31T112109Z-hyperlolipop.json`, exit 1,
`gold-proof oracle 0.9700 over 200 targets; 6 failed`, the first being
`Height.iSup_fun_eq_max [incorrect] outside=[]`.

**Verify:**
```bash
python -c "import json;r=[json.loads(l) for l in open('tests/fixtures/gold_oracle.jsonl')];print(len(r),'Height.iSup_fun_eq_max' in {x['full_name'] for x in r})"
```
→ `200 True`
**Close by:** 200/200 in a lean-tier session recorded under `reports/_raw/`, with the six named
declarations retained in the fixture (a fix that works by dropping them from `gold_oracle.jsonl` is
not a fix; if any is genuinely unposable — see the 910 self-recursive proofs — say so in the
fixture generator with a reason, and report the reduced `n`).

**Closed 2026-07-31, verified this pass — and it closed the honest way.** `test_the_gold_proof_oracle_is_one`
passed at `2026-07-31T12:19:25Z` **and** at `12:33:37Z`. The fixture is still 200 rows and
`Height.iSup_fun_eq_max` is still in it, so the number was not bought by dropping the failures. The
diagnosis in `f7b676f`'s message is specific and matches the code: `namespace_of` read the namespace
as `full_name` minus `source_name`, so `Target.render` moved a dotted declaration out of the
namespace Lean opens for its body — `scmd/lean/verify.py:187-194` records the measurement (*"5 of 200
gold proofs failed that way with `Unknown identifier`, in files that have no `namespace` command at
all"*). The 910 self-recursive proofs were excluded **and counted** (`deps.self_recursive`), which is
exactly the treatment the `Close by` asked for.

What this close does **not** cover, and why WR-17 exists: at 12:33:37Z `_axioms_ok` was being handed
the header env, so the third conjunct was inert. The 200/200 is a true measurement of
`closed ∧ admissible`; it is not yet a measurement of `closed ∧ admissible ∧ axioms_ok`.

---

### WR-03
**`canon.yield` never measured; the corpus canonicalisation run has not happened.** · BLOCKER · S3 ·
**CLOSED** (corpus pass: 10,846 attempts, yield 0.8649, 23,663 premises made explicit)

S3's deliverable list is *"`deps.py`, `canon.py`, `ambient.py`, `verify.py`, `env_cache.py`;
**corpus canonicalisation run**"*, and `canon.yield` is in `required_measurements`.

Observed at the second edition: `tests/fixtures/canon_sample.jsonl` did not exist on either host; no
measurement file anywhere carried a `canon.yield` key; `scmd/lean/canon.py` had no corpus driver —
only `cmd_canon_fixtures` (sample emitter) and `run_canon_sample`. `cmd_s3_measure` stated the
consequence itself: *"canon.yield will be ABSENT and the stage cannot be green."*

Note the scope shape: as built, `canon.yield` is a fixture-sample measurement, not a corpus pass.
That may be the right call for a gate number, but it is a narrowing of the deliverable and should be
stated as one — §3.1's mitigation 1 is a claim about the corpus, and 25.8% of the corpus is what it
has to act on.

**Verify:**
```bash
ls -l tests/fixtures/canon_sample.jsonl
python -c "import json;m=json.load(open('reports/S3-M1-lean.json'))['measurements'];print({x['key']:x['measured'] for x in m if x['key'].startswith('canon')})"
```
→ `78173 Jul 31 14:12 tests/fixtures/canon_sample.jsonl`, then
`{'canon.mean_delta': 2.35, 'canon.yield': 0.9333, 'canon.zero_frac_delta': -0.2583}`
**Close by:** `canon-fixtures` emitted and committed, `s3-measure` run against a live REPL, and
`canon.yield` present with a verdict in the merged measurements. If the corpus-wide pass is deferred
past S3, record that as an explicit deviation with the reason and the stage that picks it up.

**First half closed 2026-07-31 at `9085797`, verified this pass; second half explicitly deferred at
`b212a99`.** `tests/fixtures/canon_sample.jsonl` is committed (78,173 bytes, 120 proofs over 59
modules) and all three canon rows carry verdicts in `reports/S3-M1-lean.json`: yield 0.9333 (112/120,
per tactic aesop 4/5, simp 105/112, simp_all 3/3; outcomes accepted 112, no-new-premises 4,
repl-rejected 4), zero-dep 0.3000 → 0.0417, mean |deps| 1.125 → 3.475, 282 premises made explicit.
The `do_not_proceed_if` clause *"a canonicalisation is accepted without REPL confirmation"* is
structural in `canon.py:232`, which records `repl-rejected: {status}` rather than accepting.

**The reason this stays PARTIAL is the working thread's own, not this review's.** `b212a99` re-opened
it: *"I closed WR-03 on the yield number and did not do the second half of its own `Close by` … a
finding closed on half its clause is a finding closed by assertion."* The deviation now sits in
`[S3.thresholds]` as a `DEVIATION:` block naming the deliverable, the 25.8%-of-182,904 bucket it acts
on, the fact that no shard carries a canonicalised proof yet, and **S5** as the stage that picks it
up — with the reason (S5 is the first stage that writes training instances, so an earlier pass
produces an artifact nothing reads). That is the `Close by`'s second sentence, satisfied.

**Remaining to close:** the corpus pass itself, at S5. It is demonstrably in flight — `d671d40`
(`canon_targets`, `canon_one`, `canonicalise_corpus`, `summarise_canon` at `corpus.py:1365+`) and
`ca227b5` (job chunking for bounded memory). A `/data/scmd/corpus/canon_trial/` directory existed on
node1 at 15:37Z and was gone by 15:43Z, which is a smoke test being re-run, not evidence of a pass.
**Do not read a `canon_trial/` artifact as the deliverable when it reappears:** the deliverable is a
canonicalised corpus that a shard builder reads, and the gate for it is S5's.

**Closed: the corpus pass ran, and its numbers live in the committed report rather than here.**
`2a85254` (2026-07-31, *"S3(M1): the corpus canonicalisation run — 10,846 attempts, 23,663 premises
made explicit"*) re-emitted `reports/S3-M1-lean.json` with all three canon rows re-measured over the
corpus population, verdicts attached: `canon.yield` **0.8649** (9,381/10,846 whole-proof automation
calls rewritten to an explicit form the REPL re-verified; per tactic aesop 182/222, simp
9,122/10,536, simp_all 77/88), `canon.mean_delta` 2.1817 (mean |deps| 1.1161 → 3.2978),
`canon.zero_frac_delta` −0.2438 (zero-dep 0.2918 → 0.0480 on that bucket). The artifact is
`$data_root/corpus/canon_v1/canon.jsonl`, not a `canon_trial/` directory — the warning above was
heeded. The summary table has carried this closure since; this paragraph is the body catching up to
it, which is WR-23's defect class recurring and is recorded as such.

---

### WR-04
**Canonicalisation's pre-registered directional prediction has no measurement key.** · MAJOR · S3 · **CLOSED** (`f7b676f`)

Plan, S3 acceptance: *"zero-dep **reduced** and mean `|deps|` **increased** by canonicalisation"*.
`scmd/lean/canon.py`'s own docstring restates it: *"those are the two directions that mean the hole
is being filled rather than the data being churned."*

Observed at the first edition: `canon_measurements()` emitted exactly one row, `canon.yield`. No
`canon.zero_frac_delta`, no `canon.mean_delta`, no key for either in `[S3.thresholds]`.

**Verify:**
```bash
python -c "import tomllib;t=tomllib.load(open('config/gates.toml','rb'))['S3']['thresholds'];print({k:v for k,v in t.items() if k.startswith('canon')})"
```
→ `{'canon_yield_min': 0.5, 'canon_zero_frac_delta_max': 0.0, 'canon_mean_delta_min': 0.0}`
**Close by:** two measurement rows with pre-registered directions (`< 0.2605` and `> 2.581`
respectively, on the canonicalised population), emitted by the same command that emits
`canon.yield`.

**Closed 2026-07-31, verified this pass — and the implementation is better than the `Close by` asked
for.** `canon_measurements` (`scmd/lean/canon.py:271`) now emits three rows: `canon.yield`,
`canon.zero_frac_delta` and `canon.mean_delta`, all from the same function, with thresholds
pre-registered in the same commit. The finding proposed absolute bounds against the corpus figures
(0.2605, 2.581); what shipped is a **paired** delta over the same population, and the `source` string
says why the corpus baseline is the wrong comparator here (*"this population is whole-proof
automation calls only, so its baseline is high by construction"*). Paired is the stronger design and
this review's suggestion was the weaker one.

The residual — both deltas are gated non-strictly, so a no-op passes — is small enough to be its own
finding rather than a reason to leave this open: **WR-20**. Whether the rows ever produce a number
is **WR-03**.

---

### WR-05
**"60/60 exact dep-set equality" is unimplementable — the fixture was never built.** · MAJOR · S2→S3 · **CLOSED** (deviation recorded in `[S3.thresholds]`; exactness test named)

S3's first acceptance criterion is *"60/60 exact dep-set equality"*; the plan's sample S3 commit
message spells it out as `M1-C-03  60/60 fixtures: extracted deps == hand-verified deps (exact set
equality)`. The M1 contract specifies what S2 was to emit: *"60 decls stratified over … plus 20
**over-count traps** with `must_not_contain`, and 20 broken proofs with the REPL's actual error
positions."* The stage row is the weaker text — it asks only for size and category coverage; the
contract is where the traps and the hand-verified sets are required.

Observed, unchanged this pass: **33 decls**, `must_not_contain` on **0** of them, no hand-verified
dependency sets, no broken-proof set. No test in `tests/unit/test_lean_deps.py` or
`test_lean_verify.py` references `corpus_mini` at all. Unlike WR-09, no deviation is recorded
anywhere for this.

The consequence is directional and worth stating precisely. What replaced the 60/60 check —
`verify.gold_oracle` (200 rows) and `deps.confirmed_frac_tactic` — tests that `deps` is
**sufficient**: the human proof elaborates against its own extracted `BASE`. `local_hyps_in_deps = 0`
is structural and strong. But **nothing tests that `deps` contains nothing extra** against an audited
ground truth, and over-collection is precisely the Appendix-A4 direction the criterion was written
for. A dependency set that is a strict superset of the truth passes every gate S3 currently has.

**Verify:**
```bash
python -c "import json;r=[json.loads(l) for l in open('tests/fixtures/corpus_mini/decls.jsonl')];\
print(len(r), sum(1 for x in r if x.get('must_not_contain')), sum(1 for x in r if x.get('deps')))"
grep -rn corpus_mini tests/unit/test_lean_deps.py tests/unit/test_lean_verify.py
```
→ `33 0 0`, then silent.
**Close by:** either (a) extend `cli fixtures` to emit the traps and the hand-verified dep sets and
add the exact-set-equality test — the plan's intent; or (b) record a deviation in `gates.toml` that
says the exactness direction is covered by *what* instead, and add that check. Option (b) is
legitimate but must name a test, not a rationale.

**Was IN FLIGHT at the second edition (13:00Z, mid-audit).** Option (b) was being taken, and it named
a test.
`tests/unit/test_lean_deps.py` (uncommitted, mtime 13:00Z) gains
`test_no_extracted_dep_is_absent_from_the_proof_text`, marked `cpu_int` — *"THE exactness assertion,
at zero tolerance: `BASE` may not contain a name the proof never wrote … a `BASE` that is a strict
superset of the truth passes every other S3 gate — the gold oracle only proves `BASE` is
SUFFICIENT."* That is this finding's own reasoning, turned into an assertion over the 200 gold rows
rather than over 60 hand-verified ones. `cpu_int` maps to the `cpu` tier (`conftest.py:60`), which
**is** in `[S3].required_tiers`, so the test is selected for an S3 green rather than stranded on an
undeclared tier — checked, because a new marker that no required tier collects is exactly how a
criterion becomes unmeasurable.

**Closed 2026-07-31 at `9085797`, verified this pass — and it closed on the harder half of its own
`Close by`.** The deviation is now a 24-line `DEVIATION` block at the head of `[S3.thresholds]`, not
a comment in a test file. It states the contract text it departs from, that `corpus_mini` has 33
decls with `must_not_contain` on none, and what covers the exactness direction instead: the zero-
tolerance proof-text assertion, the containment figure, and `local_hyps_in_deps_max = 0` as a
structural fact. Both named tests ran and passed in the S3 evidence session at the `cpu` tier
(`test_no_extracted_dep_is_absent_from_the_proof_text`,
`test_v2_containment_in_v1_is_recorded_rather_than_assumed`, session `2026-07-31T14:10:45Z`), and
both assert non-vacuously — the first iterates all 200 gold rows and fails on any dep absent from its
proof text; the second pins `contained ≥ 0.90` and `unseen/n_deps ≤ 0.06`.

The block's last paragraph is the reason this is a close and not a dodge: *"The difference that
remains: these test the extracted set against the PROOF TEXT and against v1, not against an audited
ground truth. 20 hand-verified traps would be a stronger instrument for the specific case of a name
that IS written and still should not be a premise. That is deferred, not discharged."* Stating the
residual is what the finding asked for. **Residual, for whoever builds the traps:** the proof-text
assertion matches a dep against any dotted prefix or final component of any atom in the proof, so it
catches an *invented* name and not a *mis-resolved* one — a written `foo` resolved to the wrong
`A.foo` passes it. The traps are the instrument for that, and they are still owed.

---

### WR-06
**`deps_v2(t) ⊆ deps_v1(t)` per-theorem containment unimplemented.** · MAJOR · S3 · CLOSED (exactness asserted directly; containment recorded, see below)

Plan, honesty controls: *"the assertions are: per-theorem `deps_v2(t) ⊆ deps_v1(t)` on all 60
fixtures (additions require an individually-justified whitelist entry); directional `mean(v2) ≤
mean(v1)`, `K64_coverage(v2) ≥ 0.99614`, `zero_dep(v2) ≥ 0.112093`; bounded drift."*

Observed, unchanged this pass: the three directional assertions and the drift bound are all live as
measurements. The **per-theorem containment is not**, and neither is the whitelist mechanism —
despite `tools/measure/deps_v1_baseline.py:158` having grown `--per-theorem` explicitly for it
(*"so v2 can be checked for the containment the staged plan predicts rather than only the two means
being compared"*, `:38`). Nothing in `tests/` or `Makefile` invokes that flag.

Containment is the assertion that catches a v2 dep that is *not* in v1 — i.e. an invented premise —
which none of the mean/coverage/drift comparisons can see. It is also the natural home for the
exactness direction WR-05 leaves uncovered, and the tool for it already exists.

**Verify:** `grep -rn "per_theorem\|per-theorem" tests/ scmd/ Makefile`. The scope deliberately
excludes `tools/`, where the flag *does* exist — it is the absence of a *caller* that was the
finding. **This command was silent when the finding was written and is no longer**: as of 13:00Z it
returns three hits, all of them the in-flight work below (`deps_v1_gold.json:2`,
`test_lean_deps.py:405,439`). Silence now means a regression, not a confirmation.
**Close by:** a `cpu_int`-tier test comparing v2 against a committed `--per-theorem` v1 extract over
the fixture set, with any addition carrying a named justification.

**Was IN FLIGHT at the second edition — and the answer is more interesting than the finding.**
`tests/fixtures/deps_v1_gold.json` (36,722 bytes, now tracked) is the
committed `--per-theorem` v1 extract this finding asked for, and
`test_v2_containment_in_v1_is_recorded_rather_than_assumed` compares against it. The measured
containment is **91.8%**, not 100% — so the plan's honesty control does not hold, and the working
thread's diagnosis is a representation difference rather than a defect:

> *v1 records the WRITTEN TOKEN. `isUnit_C.mp` and `mem_orbit_iff.mp` are stored whole. v2 records
> the RESOLVED CONSTANT … because `resolve` falls back to the longest resolving PREFIX. v1's
> universe is names DECLARED IN MATHLIB SOURCE, found by regex. v2's is the environment's 536,783-row
> table, so v2 sees constants v1's scan never had a name for.*

The whitelist mechanism is being dropped in favour of reporting the fraction and asserting the thing
`⊆` was a proxy for at zero tolerance (WR-05's new test). That is a defensible substitution — a
whitelist of ~8% of 194 theorems would be a list nobody reads — but it is a **deviation from a
named honesty control**, and it is currently recorded only in a comment block in the test file. That
is the WR-09 locus problem repeating: credit the disclosure, and move it to `gates.toml` where the
evidence chain can see it.

**Closed 2026-07-31 at `9085797`, verified this pass — and the deviation left the test file.** The
whitelist mechanism the plan's honesty control specifies is gone, deliberately, and the substitution
is recorded in `[S3.thresholds]`'s `DEVIATION` block rather than in a comment: *"it holds for 91.8%
of theorems and 4.91% of deps are unseen by v1. All 27 of those are written in their proof, so the
shortfall is v1's — v1 stores WRITTEN TOKENS against a regex-derived universe, v2 stores RESOLVED
CONSTANTS against the environment's 536,783-row table."* That is the WR-09 locus problem **not**
repeating, which was this finding's last outstanding clause.

`test_v2_containment_in_v1_is_recorded_rather_than_assumed` pins the figure with real bounds
(`contained/paired ≥ 0.90`, `unseen/n_deps ≤ 0.06`, `paired ≥ 190`) and its docstring states the
asymmetry that makes those the right bounds: *"A DROP means v2 started finding things v1 did not,
which is the direction worth a second look; a rise is fine."* Note what the pairing rests on —
`deps_v1_gold.json:2` records that the v1 baseline was run corpus-wide and *then* restricted to the
gold theorems, because restricting the extractor to 54 files would also restrict its resolution
universe to 1,245 names and make the comparison meaningless. That is the correct construction and it
is easy to get wrong.

---

### WR-07
**60,167 elaborator-unconfirmed deps accepted on an unquantified explanation.** · MAJOR · S3 · CLOSED (audited: 93.8% of the residue is tactic arguments)

The plan's criterion is *"every dep ∈ `∪ usedConstants`"* — universal. What shipped is
`deps_confirmed_frac_tactic_min = 0.80`, measured **0.8437** (324,776 of 384,943 over tactic-mode
proofs).

The stated rationale is sound in kind: *"a `simp [foo]` argument that never fires is written in the
source, must be in `BASE` for the gold proof to elaborate, and leaves no trace in the proof term."*
That is a real phenomenon and it justifies a residue. It does not justify **this** residue, because
nobody has measured what fraction of the 60,167 it accounts for. If unfired simp arguments are 5% of
them, the other 95% is an extractor defect wearing a correct explanation — and it would inflate every
`BASE` with names the proof never needed, which is the same failure mode as the Appendix-A4
over-count arriving by a different route.

**Was IN FLIGHT at the second edition.** `tools/measure/unconfirmed_audit.py` (untracked then)
buckets unconfirmed deps into `tactic-arg` vs `term` and states the disposition test in its own
docstring: *"The number that matters is whether `tactic-arg` dominates."*

**Verify:**
```bash
cat tests/fixtures/unconfirmed_audit.json
```
→ `n_proofs 190, n_deps 829, n_unconfirmed 130; buckets tactic-arg 122, term 7, no-token 1`
**Close by:** a sampled audit — 100 unconfirmed deps, classified, with the distribution in the
measurement's `source` string. If the unfired-argument bucket dominates, the gate is justified as
written and this closes. If it does not, `0.80` is the wrong instrument.

**Closed 2026-07-31 at `9085797`, verified this pass, and it closed the way the finding asked —
by measuring, not by arguing.** The audit ran over 190 tactic-mode proofs / 829 deps / 130
unconfirmed: **tactic-arg 122 (93.8%), term 7 (5.4%), no-token 1 (0.8%)**. The stated cause accounts
for 94% of the residue rather than an unexamined fraction of it, so `deps_confirmed_frac_tactic_min =
0.80` is justified as written. The distribution is in `gates.toml:314-325` beside the gate, and the
tool and its output are both committed (`tools/measure/unconfirmed_audit.py`,
`tests/fixtures/unconfirmed_audit.json`), with four worked examples per bucket — enough to check the
classifier's judgement by hand rather than take the bucket counts on trust.

The comment says the counterfactual out loud — *"Had `term` dominated, 0.80 would have been the wrong
instrument and the residue an over-count wearing a correct explanation"* — which is the sentence that
makes this a disposition rather than a rationalisation. **Residual, minor:** nothing re-runs the
audit, so the fixture is a snapshot rather than a regression check. At 130 unconfirmed deps the
93.8% carries roughly ±4 pp, which does not threaten the conclusion.

---

### WR-08
**Deps figures carry no corpus-coverage qualifier.** · MAJOR · S3 · **CLOSED** (`deps.files_ok`, in `f7b676f`)

`SUMMARY.json` on node1 reports `n_files_ok = 7996` of 8,169 — **173 files did not elaborate
cleanly** — and 362 files carry a non-empty `problems` list. The run's `n_failed: 0` means every file
produced a *record*, not that every file elaborated. Neither number appeared as a measurement row,
while S2 did carry the analogous `corpus.unjoined_theorem_headers = 8`.

**This one is cheap to close and closes favourably.** The obvious worry is that non-elaborating files
contribute empty dependency sets, deflating `mean_v2` and inflating `zero_frac_v2` — manufacturing
exactly the drift that forced the `deps_mean_drift_max` revision. Measured directly from
`deps.jsonl`:

| population | proofs | mean \|deps\| | zero_frac |
|---|---|---|---|
| files with no problems | 166,871 | 2.5884 | 0.2625 |
| files with problems | 16,033 | 2.5013 | 0.2405 |
| **corpus** | **182,904** | **2.5808** | **0.2605** |

Problem files have a *lower* zero-dep rate and a near-identical mean. The bias is negligible and runs
opposite to the direction that would flatter the revision. So the figures are sound — they are just
reported without the qualifier that proves it.

**Verify:**
```bash
python - <<'EOF'
import json
p="/media/maxbrain/DATA/scmd/corpus/deps_v2/deps.jsonl"
a=[0,0,0]; b=[0,0,0]
for line in open(p):
    r=json.loads(line); t = b if (r.get("problems") or []) else a
    for pr in (r.get("decls") or []):
        d=pr.get("deps")
        if d is None: continue
        t[0]+=1; t[1]+=len(d); t[2]+= (len(d)==0)
for n,t in (("clean",a),("problem",b)):
    print(f"{n:8s} {t[0]:7d} proofs  mean {t[1]/t[0]:.4f}  zero {t[2]/t[0]:.4f}")
EOF
```
→ `clean 166871 proofs mean 2.5884 zero 0.2625` / `problem 16033 proofs mean 2.5013 zero 0.2405`.
**Close by:** a `deps.files_ok` (or equivalent) report-only measurement row, with the clean-vs-problem
split above in its `source` string.

**Closed 2026-07-31, re-verified this pass.** `python -m scmd.lean.cli deps-summary` re-derives
**eleven** rows from `deps.jsonl` with no Lean toolchain, all PASS, the last two being
`deps.files_ok = 7996` and `deps.self_recursive = 910`. The `files_ok` `source` string carries the
clean-vs-problem split verbatim, including the sentence naming the hypothesis it defeats (*"the
obvious worry is that non-elaborating files contribute empty dependency sets … Measured, they do
not"*). Emitted by `deps_measurements` at `scmd/lean/corpus.py:1194,1209`. The qualifier is
reproducible, not asserted.

*(Note for the next reader: `deps-summary` prints the stats block before the measurements block, and
piping it through `head -40` truncates exactly at the point where `files_ok` would appear. That cost
this pass a false alarm.)*

**Re-checked at the third edition, and the `Verify` above is now historical.** Both the script's path
and the numbers in the table belong to `deps_v2`, the pre-namespace-fix pass; the corpus has since
been re-run and the committed report's figures come from `deps_v3`. The script reproduces exactly as
published — it just re-derives a superseded artifact, which is **WR-21**. The same split on
`deps_v3` gives clean 166,871 proofs / mean 2.6033 / zero 0.2599 against problem 16,033 / 2.5138 /
0.2389; the conclusion is unchanged and the bias still runs the harmless way. The v3 table is in the
sound list below. The row's own partition label is **WR-24**.

---

### WR-09
**`corpus_mini` is 1.67 MB against a 500 KB criterion.** · MAJOR · S2 · CLOSED (corpus_mini_bytes_max in [S2.thresholds], with the reason)

S2's acceptance criterion: *"`corpus_mini` < 500 KB covering all 10 categories"* — one criterion, two
clauses. The fixtures budget for the **entire** suite is *"~820 KB committed; >256 KB items ship as
generator + sha256"*.

Observed, unchanged this pass: 16 files, **1,674,192 bytes**. The 10 categories are met and are
individually enforced by `test_every_category_is_populated`.

To the work's credit this is **not** silently exceeded: `tests/unit/test_lean_extract.py:98-100`
states *"The plan budgeted 500 KB; the real figure is ~1.7 MB because 35 modules' pruned infotrees
plus their sources are carried so extraction is replayed on real input rather than on a summary.
Pruning already cut it 12x from 19.5 MB. Recorded as a deviation rather than silently exceeded"*, and
asserts 4 MB total / 2 MB per file, the latter matching `.githooks/pre-commit`.

The gap is where it is recorded. It appears in a test comment and in **neither `config/gates.toml`
nor `reports/S2-M1-lean.md`** — so a reader of the committed evidence chain, which is the artefact
this project's whole reporting scheme exists to make sufficient on its own, does not learn that an S2
criterion was exceeded 3.3×. S2 is `green` and the overrun is invisible from the report. Filed MAJOR
rather than MINOR by remedy: the bytes really are 3.3× over, so closing it changes the work or the
pre-registered budget, not just the prose.

**Verify:** `git ls-tree -r -l HEAD tests/fixtures/corpus_mini | awk '{s+=$4} END {print s}'` → `1674192`
**Close by:** a `fixtures.corpus_mini_bytes` report-only measurement in the S2 evidence, or a
`[S2.thresholds]` entry recording the revised budget and the reason — the same treatment
`theorem_headers_min` got. Re-emitting S2 is cheap; the tests already pass.

**Was IN FLIGHT at the second edition (~12:58Z, mid-audit).** `config/gates.toml` gained
`corpus_mini_bytes_max = 4_000_000   # was 500_000; measured 1,674,192` under a rationale block that
names this finding, states the 12× pruning, and says why summaries were the worse trade (*"a fixture
that cannot reproduce the failure it exists to catch is not cheaper, it is decorative"*). That is the
second of the two `Close by` options.

**One thing this surfaced that is worth keeping.** Adding the threshold makes the committed S2 report
attest against a gate set that no longer exists, and `scoreboard.py verify` now says so:

```
ok   S2-M1-lean.json  [green]  c8091e6e795a27f6  ⚠ stale gate: corpus_mini_bytes_max None -> 4000000
```

It is a **warning, not a failure** — `EXIT=0` — and `tools/scoreboard.py:577-581` says that is
deliberate (*"NOT a failure: the report is internally honest, it simply attests against a gate that
has since moved"*). The reasoning is right. The consequence is that until S2 is re-emitted, a green
row exists for a stage that never faced this threshold, and `SCOREBOARD.md` — which is what a reader
actually reads — carries no mark at all. Re-emitting S2 closes the finding and the drift together.

**Closed 2026-07-31 at `9085797`, verified this pass — including the drift.** The threshold is
committed with its rationale, S2 was re-emitted (`fe72a2a302415c23`, attested on both hosts,
`unit,cpu,lean`), and `tools/scoreboard.py verify` now returns five clean `ok` rows with **no
stale-gate warning**. The 3.3× overrun is disclosed in `gates.toml` rather than only in a test
comment, which was the locus half of the finding.

Note what the close does **not** include, deliberately and correctly: no `fixtures.corpus_mini_bytes`
measurement row exists, so nothing re-measures the byte count in the evidence chain. The enforcement
lives in `tests/unit/test_lean_extract.py:98-100` (4 MB total / 2 MB per file, the latter matching
`.githooks/pre-commit`), which is a test rather than a gate. The `Close by` offered either route.

---

### WR-10
**Two S2 acceptance criteria silently became `report-only`.** · MINOR · S2 · CLOSED (population paragraph in [S2.thresholds])

The S2 stage row asks for *"≈221,262 decls / 186,442 names"*. `reports/S2-M1-lean.md:46-47` emits
`corpus.declarations_v2 = 248902` and `corpus.distinct_names_v2 = 248885`, both with
`target: report-only`, so neither can fail. That is +12.5% and +33.5% against the plan's figures.

The divergence is plausibly correct — v2 counts all declaration kinds joined to an elaborator record,
including the 2,736 `private` declarations recovered via `privateToUserName?` that v1 never saw — and
both are printed beside their v1 values, so this is visible rather than hidden. What is missing is
the sentence saying *why* a criterion became a report. Contrast `theorem_headers_min`, where exactly
this situation was handled properly and at length.

**Verify:** `grep -n "declarations_v2\|distinct_names_v2\|report-only" reports/S2-M1-lean.md`
**Close by:** one paragraph in `[S2]` explaining the population difference, as was done for the
header floor.

**Closed 2026-07-31 at `9085797`, verified this pass.** `config/gates.toml` carries exactly that
paragraph, headed *"WHY TWO S2 CRITERIA ARE `report-only` (WORK_REVIEW WR-10)"*, and it decomposes
the +33.5% into the two populations rather than asserting them equivalent: v1 counted regex-found
headers in source, v2 counts every declaration the elaborator reports the module adding —
*"structure projections, instances, recursors and equation lemmas that are never written as a header
at all"* — plus the 2,736 `private` names v1's scan never saw. S2 was re-emitted on the same
commit, so the paragraph and the report it explains are in the same tree.

The two rows are still `report-only`, which is the right outcome and not a residual: the plan's
figures count a different population, so gating on them would enforce a comparison that does not
hold. What the finding asked for was the sentence saying so, and the sentence exists.

---

### WR-11
**`canon_yield_min` claims pre-registration from an uncommitted file.** · MAJOR · process · **CLOSED** (`f7b676f`)

`config/gates.toml` states: *"PRE-REGISTERED BEFORE THE FIRST CANONICALISATION RUN — written here
while `canon.yield` had never been measured, so this is a prediction and not a description."*

Observed at the first edition: `config/gates.toml` was modified and uncommitted, so the
pre-registration was anchored to nothing stronger than a file mtime.

**Verify:** `git log -1 --format=%cI f7b676f; git show f7b676f:config/gates.toml | grep -c canon_yield_min`
→ `2026-07-31T13:43:02+01:00` and `1`.
**Close by:** commit `config/gates.toml` **before** the first `s3-measure` invocation that produces a
`canon.yield`. A one-line commit is enough; what matters is that the threshold has a commit
timestamp that precedes the measurement's.

**Closed 2026-07-31, verified this pass.** `canon_yield_min`, `canon_zero_frac_delta_max` and
`canon_mean_delta_min` are all in the committed tree at `f7b676f`, timestamped
2026-07-31T13:43:02+01:00, and **no `canon.yield` exists anywhere yet** (WR-03's verify is still
silent on both hosts). So the pre-registration is anchored to a commit that provably precedes the
measurement — the one thing about this finding that becomes impossible to fix after the fact. The
commit message says so in its own first paragraph, which is the right place for it.

**Do not re-open on the `Verify` output alone.** `git status --short config/gates.toml` still prints
` M`, because the working tree has since added WR-12's revisions table. The command reproduces; the
finding does not.

---

### WR-12
**Three thresholds have moved, all downward, with no single place that says so.** · MINOR · process · CLOSED (threshold-revisions table at the head of [S3])

- S1: `pool_speedup_16_min` 14.0 → 10.0 (and an absolute import floor removed entirely)
- S2: `theorem_headers_min` 183,683 → 183,482
- S3: `deps_mean_drift_max` 0.40 → 0.75

Each revision is justified in place and at length, and the justifications are strong — S3's in
particular reproduced §3.2's v1 extractor *exactly* before moving anything, then decomposed 181
exactly-paired theorems to show that 36.2% of v1's tokens are not proof text at all. That is the
right way to move a pre-registered number.

The internal bookkeeping is also self-consistent: S2's comment calls itself *"the one revision in
this file that lowers a number"* and S3's calls itself *"the second"*, both excluding S1's on the
stated ground that S1's originals *"were authored before any number existed"* — a real distinction
between a guess and a contradicted prediction.

The residual risk is not any single revision but the aggregate, which no artefact currently reports.
A reader of `SCOREBOARD.md` sees four greens and no indication that three thresholds moved to get
there. Note also that `deps_mean_drift_max = 0.75` sits 12% above the 0.669 it was written to
accommodate; as a *regression tripwire* — which is what the comment says it now is — that is
appropriately tight, but it is no longer a prediction.

**Verify:** `grep -n "REVISED\|# was\|was [0-9]" config/gates.toml`
→ nine lines, at `47, 61, 83, 122, 133, 150, 177, 272, 305`.
**Close by:** the table committed, in `SCOREBOARD.md` or `gates.toml`'s header, covering every moved
pre-registration rather than the three numeric ones. Regenerated, not authored, if that is affordable.

**Closed 2026-07-31 at `9085797`, verified this pass.** `config/gates.toml:181-224` heads a
`PRE-REGISTRATION CHANGES — every gate that has moved, in one place` table, committed, with seven
rows: the from→to, the measured value, and a one-line reason for each. It carries the S1-exclusion
rationale and the note that `deps_mean_drift_max = 0.75` sits 12% above the 0.669 it accommodates and
is now a tripwire rather than a prediction. The completeness half is **WR-19**, also closed.

Two clauses of the `Close by` were not taken, and both are defensible. The table is authored, not
regenerated — for six rows across a file nobody edits mechanically that is the cheaper correct
choice. And it lives in `gates.toml` rather than `SCOREBOARD.md`, so the aggregate is still invisible
to a reader of the scoreboard, which was this finding's actual worry. That residue is now **WR-26**'s
territory rather than this finding's: what the scoreboard cannot show is no longer only moved
thresholds but substituted plan criteria.

---

### WR-13
**CLAUDE.md names an S3 input that S3 does not read.** · MINOR · docs · **CLOSED** (`f7b676f`)

CLAUDE.md said: *"the artifact S3 consumes is at `$data_root/corpus/extract_v2/records.jsonl` (675 MB)"*.

`cmd_resolve_deps` does not open it. It re-runs all 8,169 files through the REPL, and it has to:
dependency resolution needs per-atom `isBinder` from the infotree, which `records.jsonl` does not
carry. The design was right; the documentation was wrong, and the cost — a second ~100-minute corpus
pass — is real and worth stating rather than discovering.

**Verify:** `git show f7b676f:CLAUDE.md | grep -n "does not read that file"`
**Close by:** correct the sentence in CLAUDE.md, naming `deps_v2/deps.jsonl` as S3's output and
saying that S3 re-derives rather than consumes, with the `isBinder` reason.

**Closed 2026-07-31, verified this pass.** CLAUDE.md now carries a dedicated paragraph — *"**S3 does
not read that file, and cannot.** Dependency resolution needs the per-atom `isBinder` flag from the
infotree, which `records.jsonl` does not carry … So `resolve-deps` re-runs all 8,169 files through
the REPL, a second ~100-minute pass"* — naming `deps_v2/deps.jsonl` as the output and `deps-summary`
as the toolchain-free re-derivation. All three clauses of the `Close by` are met, including the cost.

---

### WR-14
**`whitepaper.md` cites a report that does not exist.** · MINOR · docs · **CLOSED** (`reports/S3-M1-lean.md` emitted, `3decf036829b68d9`)

The §3.2 v2 amendment reads *"evidence `reports/S3-M1-lean.md`"* (`whitepaper.md:329`). That file has
not been generated: `reports/` holds S0, S0b, S1, S2 and no S3.

**Slightly worse than at the first edition, and worth re-stating for that reason.** The first edition
said *"harmless if both land in the same commit"*. They did not: the citation was committed in
`f7b676f` and the report was deliberately not emitted (correctly — WR-03 is unmeasured, so `status`
would compute `INCOMPLETE`). So the dangling citation is now in the committed whitepaper.

**Verify:** `grep -n "S3-M1-lean" whitepaper.md; ls reports/`
→ `whitepaper.md:345` and `reports/S3-M1-lean.json` + `.md` both present.
**Close by:** emit the S3 report in the commit that closes WR-03, or drop the citation until it
exists.

**Closed 2026-07-31 at `9085797`, verified this pass.** The first option was taken: the report was
emitted in the commit that closed WR-03's measurable half, so the citation resolves. `python
tools/scoreboard.py verify` returns `ok  S3-M1-lean.json  [green]  3decf036829b68d9`, `EXIT=0`, and
`SCOREBOARD.md` carries the S3 row. The citation and its target are now in the same tree.

---

### WR-15
**~3,400 uncommitted lines in one working tree.** · MINOR · process · **CLOSED** (`f7b676f`)

Six new `scmd/lean` modules, five new test files, one measure tool, plus 1,178 modified lines across
eight tracked files — none committed since `b3968e9`. S1 carried six intermediate commits for the
same volume of work and said so in its message.

**Verify:** `git status --short`
**Close by:** intermediate commits (the S1 precedent, `git -c core.hooksPath=/dev/null` for ones
carrying no evidence claim), or simply landing S3.

**Closed 2026-07-31, verified this pass.** S3 landed. At 13:04Z the working tree holds five modified
files (`CLAUDE.md`, `WORK_REVIEW.md`, `config/gates.toml`, `scmd/lean/fixtures.py`,
`tests/unit/test_lean_deps.py`) and three untracked paths (`.claude/`,
`tests/fixtures/deps_v1_gold.json`, `tools/measure/unconfirmed_audit.py`) — the WR-05/06/07/09/10/12
work in progress, not a stage's worth of unlanded code. The commit names WR-15 as a reason for its
own timing, which is the `Close by`'s second option taken deliberately. Expect this count to move;
the finding is about a *stage* sitting uncommitted, not about a clean tree.

---

### WR-16
**The S3 commit's `Tests:` trailer gives one session's counts under another session's timestamp.** · MINOR · S3 · **CLOSED** (green lean session `2026-07-31T134403Z`, 454p 0f)

Plan, §"one commit per stage": the message's `Tests:` line summarises the session that produced the
evidence, and `.githooks/commit-msg` enforces the shape. The staged plan's sample S3 message ties
`Report:` to a *"blob hash"* and an *"`evidence_id`"* precisely because *"linking with no forge uses
three pieces because each fails differently"* — the trailer is the link, so its contents have to
resolve.

`f7b676f`'s trailer reads:

> `lean tier: 12 passed · 1 failed (session OOM, since fixed) at 2026-07-31T12:19:25Z,`
> `gold-proof oracle 200/200; axiom tests 2 passed after the reply-env fix`

Four lean sessions exist in that window, and no single one matches that line:

| session | outcome | failed | skipped |
|---|---|---|---|
| `12:19:25Z` | exit 1 · 10p 1f 1s | `test_canonicalisation_makes_a_simp_proofs_premises_explicit` | idempotence |
| `12:33:37Z` | exit 1 · 12p 1f 1s | `test_a_native_decide_proof_is_correct_and_not_verified` | idempotence |
| `12:41:41Z` | exit 1 · 2p 1f | `test_a_native_decide_proof_is_correct_and_not_verified` | — |
| `12:42:19Z` | exit 0 · 2p | — | — |

The counts (`12 passed · 1 failed`) belong to `12:33:37Z`; the timestamp and the *"session OOM"*
diagnosis belong to `12:19:25Z`, whose failure is `error: header env failed (crash): REPL returned
nothing (stream closed)` — consistent with the OOM story and genuinely fixed by `SessionCycler`
(the same test passes at 12:33:37Z). Neither session is green, and the *"axiom tests 2 passed"* run
is a **two-test** invocation, not a tier. **There is no green lean-tier session for S3.** The
`unit, cpu` half of the trailer is exact: `410 passed · 0 failed · 1 skipped` matches `12:42:34Z`
(pre-commit) and `12:47:18Z` (post-commit).

Also unresolved: `Acceptance: … all 8 deps measurements PASS`. `deps-summary` re-derives **11**
rows — 6 gated, 5 report-only — all PASS. The claim is conservative rather than inflated, but 8 is
not a count of anything the artifact currently produces.

Why it matters: the trailer is the only place S3's lean evidence is described at all, since no S3
report exists. A reader reconciling it against `reports/_raw/` finds no session that matches, and the
project's whole reporting scheme rests on that reconciliation being possible. This is filed MINOR
by remedy — the underlying tests really did pass, one at a time; it is the record that is wrong.
The substantive half is WR-17.

**Verify:**
```bash
python - <<'EOF'
import json, glob
for p in sorted(glob.glob("reports/_raw/2026-07-31T12*.json")):
    r = json.load(open(p))
    if "lean" not in r["tiers_executed"]: continue
    c = {}
    for t in r["results"]: c[t["outcome"]] = c.get(t["outcome"], 0) + 1
    bad = [t["nodeid"].split("::")[-1] for t in r["results"] if t["outcome"] in ("failed", "error")]
    skip = [t["nodeid"].split("::")[-1] for t in r["results"] if t["outcome"] == "skipped"]
    print(f"{r['started_at']} exit={r['exitstatus']} n={len(r['results'])} {c}")
    for n in bad:  print("    FAILED  ", n)
    for n in skip: print("    SKIPPED ", n)
EOF
```
**Close by:** one green `SCMD_TIERS=lean` session recorded under `reports/_raw/`, cited by its own
timestamp in the S3 report's attestation. That closes WR-17 and WR-18 in the same run, and makes this
finding moot rather than needing a message amendment.

**Closed 2026-07-31 at `9085797`, verified this pass — three green lean sessions, not one.**
`2026-07-31T13:44:03Z`, `T14:10:45Z` and `T14:20:14Z` each ran `unit, cpu, lean`, exit 0, 455
collected, **454 passed · 0 failed · 1 skipped**, and the counts in the new trailer match them
exactly. The single skip is `test_repo_configs_all_resolve`, which the trailer names and explains
(*"S9/S11 configs, not yet populated"*); its docstring says the same, and it is an S0 harness test
with nothing yet to check rather than a suppressed S3 result. The `Acceptance:` line now reads *"15
measurements, 0 failing"*, which is the number the report actually carries.

**The residue is WR-22.** The trailer cites session `2026-07-31T134403Z`; the report's
`provenance.runs[0].started_at` is `2026-07-31T14:10:45Z`. Both are green with identical counts, so
nothing is misstated about the tests — but the specific clause of this `Close by` was *cited by its
own timestamp in the S3 report's attestation*, and the two documents name different sessions. Filed
separately rather than left inside this close.

---

### WR-17
**The oracle's only 200/200 runs predate the fix that made `axioms_ok` fire.** · MAJOR · S3 · **CLOSED** (oracle 200/200 re-run WITH `axioms_ok` firing, same session)

`gates.toml` `[S3]` `do_not_proceed_if`: *"…or the gold-proof oracle is below 1.0"*, with
`gold_oracle_min = 1.0`. The M1 contract defines what the oracle is measuring: *"`verify()` is a
**two-stage gate**: `closed ∧ admissible ∧ axioms_ok`."*

`test_the_gold_proof_oracle_is_one` counts a target as a success iff `v.verified`, and
`Verdict.verified` is now `admissible ∧ correct ∧ axioms_ok` (`scmd/lean/verify.py:246`). So the
oracle is the third conjunct's only population-scale test. Sequence, from `reports/_raw/`:

| time | event |
|---|---|
| `12:19:25Z` | oracle **passed** — `AMBIENT_V1.axioms` did not exist yet (no axiom test in the session) |
| `12:33:37Z` | oracle **passed**; `test_a_native_decide_proof…` **failed**, reporting `axioms_ok: True` in 0.176 s |
| `12:41:41Z` | same failure again |
| `12:42:19Z` | reply-env fix; the two axiom tests pass — **the oracle is not re-run** |

`scmd/lean/verify.py:318-321` documents the bug in its own words: *"Measured: with the header env
passed by mistake, the `native_decide` test reported `axioms_ok = True` in 0.18 s, which is the check
not running rather than the check succeeding."* The 12:33:37Z longrepr shows exactly that —
`elapsed_s=0.175509`, `axioms_ok=True`.

So at every moment the oracle has been green, `_axioms_ok` was querying an environment in which the
rendered declaration does not exist, hitting `unknown identifier`, and taking the deliberate
non-committal `return True, ()` branch. **200/200 is a true measurement of `closed ∧ admissible` and
has never been a measurement of the contract's three conjuncts.** With the fix in, the oracle makes
200 additional `#print axioms` round trips it has never made, and each can now report a name outside
the allowlist — `#print axioms` is transitive, so a gold theorem resting anywhere on
`Lean.ofReduceBool` reports it.

Why it matters: `gold_oracle_min = 1.0` is a `do_not_proceed_if` clause, and WR-01 was closed on the
strength of the third conjunct existing. Between them the two changes mean the clause is currently
**unevaluated** rather than passed — which is not the same as failing, and is exactly the state that
looks like a pass in a summary. `test_an_ordinary_proof_rests_only_on_the_declared_axioms` passing at
12:42:19Z is real evidence that ordinary mathlib proofs clear the allowlist, but it is one theorem,
not 200.

**Verify:**
```bash
python - <<'EOF'
import json, glob
for p in sorted(glob.glob("reports/_raw/2026-07-31T12*.json")):
    r = json.load(open(p))
    for t in r["results"]:
        if t["nodeid"].endswith(("test_the_gold_proof_oracle_is_one",
                                 "test_a_native_decide_proof_is_correct_and_not_verified")):
            print(r["started_at"], t["outcome"], t["nodeid"].split("::")[-1])
EOF
```
→ oracle passes at 12:19:25Z and 12:33:37Z; the axiom test fails at 12:33:37Z and 12:41:41Z and
first passes at 12:42:19Z, after the last oracle run.
**Close by:** `test_the_gold_proof_oracle_is_one` green in a session **later than** the reply-env
fix, i.e. in the same session that closes WR-16. If any gold target now fails on axioms, that is a
finding about mathlib rather than about this code — report it as one and keep the row, per WR-02's
`Close by`. Worth recording in the same breath: what the 200 extra `#print axioms` calls cost the
tier's wall time, since S15 asks for ≥ 8 verifications/s.

**Closed 2026-07-31 at `9085797`, verified this pass — and this was the sharpest of the twenty.**
In every one of the three green lean sessions, `test_the_gold_proof_oracle_is_one` **and**
`test_a_native_decide_proof_is_correct_and_not_verified` both ran and both passed, in the same
session. The ordering that made the old 200/200 inert is gone: the reply-env fix precedes all three
runs, so the oracle's 200 targets each made the `#print axioms` round trip that the earlier runs
skipped, and none reported a name outside the allowlist. `gold_oracle_min = 1.0` is now **evaluated
and passed** under the contract's three conjuncts, rather than passed under two.

The cost clause of the `Close by` is answered too, and it is worth carrying into S15. The
`verify.gold_oracle` row records its own pass as **373.5 s for 200 verifications with 70 session
recycles** — **0.54 verifications/s**, an order of magnitude under S15's ≥ 8/s. (The `lean` tier's
490.2 s over 39 tests is a separate run of the same oracle inside pytest, not the same 373.5 s.)
That rate is a cold-start oracle over 200 distinct declaration contexts, not the steady-state repair
loop S15 measures, but the gap is large enough that S15 should not assume it closes by itself.

**Verify:**
```bash
python -c "import json;m=json.load(open('reports/S3-M1-lean.json'));print([x for x in m['measurements'] if x['key']=='verify.gold_oracle'][0]['source']);print(m['tests']['by_tier']['lean'])"
```

---

### WR-18
**The lean-tier idempotence check self-skips, with no GAP id, in every recorded session.** · MAJOR · S3 · **CLOSED** (idempotence test executes and passes, same session)

S3 acceptance criterion: *"canonicalisation idempotent and **statement byte-identical**"*. Honesty
controls, restated in `CLAUDE.md:110-113`: *"**Tiers, not skips.** … A skipped Lean test is exactly
the evidence a commit claims to carry, so it must never pass silently"*, and *"`xfail(strict=True)`
with a GAP id is the only way to record a known gap"*.

`tests/integration/test_int_lean_verify.py:277-288` is the against-a-real-elaborator idempotence
check. Its third line is:

```python
if not first.accepted:
    pytest.skip(f"no rewrite to check idempotence on ({first.reason})")
```

It skipped in **both** lean sessions that collected it (12:19:25Z and 12:33:37Z) — so
`canonicalise("by simp", …)` on `n + 0 = n` was not accepted in either, and the assertion
`second.reason == "not-automation"` **has never executed against a real elaborator**. The skip
carries `gap_id: null` and `xfail: false` in the session record, and appears nowhere in
`config/gates.toml`, `reports/*.md`, `CLAUDE.md`, `whitepaper.md`, or any commit message — searched
with the four `stage-audit` "before you claim something is missing" greps, all silent apart from the
`pytest.skip` line itself.

**The criticism is narrower than it first looks, and the narrowing matters.** Idempotence *is*
tested, at the unit tier, against a scripted session: `tests/unit/test_lean_canon.py:169`
(`test_canonicalisation_is_idempotent`), which passes in the green 410-test `unit,cpu` sessions. The
statement-byte-identity clause is likewise covered at `:160`
(`test_canonicalisation_never_touches_the_statement`). So the *logic* is held. What is not held is
the criterion against a live elaborator — and, more sharply, the skip is silent: a run in which
canonicalisation degrades to a no-op is reported by this test as neither a pass nor a failure but as
nothing at all.

There is a second reading worth putting on the record because it points at WR-03. The sibling test
`test_canonicalisation_makes_a_simp_proofs_premises_explicit` is written to pass when
`r.reason == "no-suggestion"` — legitimately, since Lean not suggesting anything is not this code's
fault. Between the two, the lean tier currently contains **no** observation of an accepted
canonicalisation, while `canon_yield_min = 0.50` predicts a majority of attempts are accepted. That
is not evidence against the threshold — different targets, and `n + 0 = n` is a poor `simp?`
candidate — but it is the reason WR-03 cannot be closed by the existing lean tests.

Filed MAJOR rather than MINOR by remedy: closing it changes the *work* (make the test run, or convert
the skip to `xfail(strict=True)` with a GAP id), not the record.

**Verify:**
```bash
grep -rn "skip" tests/integration/test_int_lean_verify.py
```
→ one hit, line 285. Then the WR-16 session script above, whose `SKIPPED` lines name this test in
both sessions.
**Close by:** either a target on which `canonicalise` is accepted, so the assertion runs (the
`canon_sample.jsonl` WR-03 needs is the natural source of one); or `xfail(strict=True)` with a GAP id
recorded in `reports/S0-M0-harness.md` alongside GAP-M1-001/002. Not a bare `pytest.skip`.

**Closed 2026-07-31 at `9085797`, verified this pass — the first option was taken.**
`test_canonicalisation_is_idempotent_against_the_real_elaborator` **executed and passed** in all
three green lean sessions (`13:44:03Z`, `14:10:45Z`, `14:20:14Z`), where in both earlier sessions it
had skipped. So the assertion `second.reason == "not-automation"` has now run against a live
elaborator, and the S3 criterion *"canonicalisation idempotent and statement byte-identical"* is held
at the lean tier and not only at the unit tier. Its sibling
`test_canonicalisation_makes_a_simp_proofs_premises_explicit` also passes, so the lean tier now
contains a real observation of an accepted canonicalisation — which is what the second reading of
this finding said was missing, and what made `canon_yield_min` untested against live Lean.

**Residual, and it is the mechanism rather than the measurement.** The bare `pytest.skip` guard is
still at `tests/integration/test_int_lean_verify.py:285`, unchanged. It does not fire today because
the target is now one Lean accepts, but a future mathlib or REPL pin that stops accepting it would
put this test back to reporting neither a pass nor a failure. The `Close by` explicitly permitted
this route, so the finding closes; the guard is worth converting the next time the file is touched.

**Verify (close):**
```bash
python - <<'EOF'
import json, glob
for p in sorted(glob.glob("reports/_raw/2026-07-31T1[34]*.json")):
    r = json.load(open(p))
    if "lean" not in r["tiers_executed"]: continue
    for t in r["results"]:
        if t["nodeid"].endswith("test_canonicalisation_is_idempotent_against_the_real_elaborator"):
            print(r["started_at"], t["outcome"])
EOF
```

---

### WR-19
**The new revisions table says "every" and lists 3 of 6 pre-registration moves.** · MINOR · process · **CLOSED** (7 rows, removals included)

`config/gates.toml:181` (uncommitted) heads the WR-12 table with: *"THRESHOLD REVISIONS — every
pre-registered number that has moved, in one place"*, and its body adds *"All three moved
DOWNWARD"*.

Counted independently rather than taken from the file — the audit rule that the artifact does not get
to narrate itself. Every pre-registered value in `gates.toml` that has changed since it was written:

| # | stage | what moved | from → to | in table? |
|---|---|---|---|---|
| 1 | S0b | `torch_from_user_site` | `true` → `false` | **no** |
| 2 | S1 | `import_wall_s_max` | `25.0` → **removed**, replaced by `import_over_reuse_min = 8.0` | **no** |
| 3 | S1 | `pool_speedup_16_min` | `14.0` → `10.0` | yes |
| 4 | S1 | `required_tiers` | `["unit","cpu","lean"]` → `["unit","lean"]` | **no** |
| 5 | S2 | `theorem_headers_min` | `183683` → `183482` | yes |
| 6 | S3 | `deps_mean_drift_max` | `0.40` → `0.75` | yes |

Rows 2 and 4 are visible in `git log -p` on `a73cb82` and `2ca53ae`; row 1 at `gates.toml:47-61`.
**Every one of the six is justified in place, at length, and none is hidden** — row 4's comment is
among the best in the file (*"Declaring a tier a stage cannot populate makes INCOMPLETE the permanent
state and trains the reader to ignore it"*). The finding is only about the table's completeness
claim, and it is worth making because the table exists precisely to be the one place a sceptic can
read instead of the whole file.

Rows 2 and 4 also matter more than the numeric moves the table does list: removing a threshold and
removing a required tier both make `green` easier to reach, and neither shows up as a number changing.
The table's framing — *"number"*, *"all three moved DOWNWARD"* — cannot express either.

**Verify:**
```bash
grep -n "REVISED\|# was\|was [0-9]" config/gates.toml
git log -p --all -S"import_wall_s_max" -- config/gates.toml | head -30
git log -p -S'required_tiers = ["unit", "lean"]' --oneline -- config/gates.toml | head -20
```
**Close by:** six rows, or a heading that says what the table's scope actually is (e.g. "numeric
thresholds"), plus a second short list for removals. Either is fine; claiming "every" while listing
half is not.

**Closed 2026-07-31 at `9085797`, verified this pass — seven rows, and the count was re-derived
rather than accepted.** `config/gates.toml:181` now reads *"PRE-REGISTRATION CHANGES — every gate
that has moved, in one place"*, and the table carries all six this finding enumerated plus
`corpus_mini budget 500 KB → 4 MB` from WR-09, which landed after the finding was written. The
heading no longer says "number", and the two removals are rows 2 and 4 with a paragraph under the
table explaining that neither shows up as a number changing — *"REMOVING a threshold and REMOVING a
required tier both make `green` easier to reach"*, which is this finding's own argument.

Counted independently once more against the file at `ca227b5`: `grep -n "REVISED\|# was\|was [0-9]"`
returns nine lines (`47, 61, 83, 122, 133, 150, 177, 272, 305`) — five moved values with their `# was`
markers, plus four `REVISED` headers — and the two removals are only in `git log -p`. Seven changes,
seven rows. **No eighth move found.**

---

### WR-20
**Both canonicalisation direction gates are non-strict, so "unchanged" passes.** · MINOR · S3 · **CLOSED** (reporting half) · **WONTFIX** (bounds half, with a reason this review accepts)

Plan, S3 acceptance: *"zero-dep **reduced** and mean `|deps|` **increased** by canonicalisation"*.

`canon_zero_frac_delta_max = 0.0` with `tol: "<="` and `canon_mean_delta_min = 0.0` with `tol: ">="`.
A canonicaliser that changed nothing produces deltas of exactly `0.0` and **passes both**.
`scmd/lean/canon.py:296` says so in the code: *"Negative is the passing direction; zero means the
rewrite changed nothing."*

**Narrow, and deliberately filed that way.** `canon_yield_min = 0.50` gates that at least half of
attempts are accepted, and an accepted rewrite by construction names premises the bare call did not —
so deltas of exactly zero alongside a passing yield are close to impossible. The gates are not
load-bearing against the realistic failure. What they are is *not the plan's assertion*: "reduced"
and "increased" are strict, and a threshold that admits the null result is a weaker pre-registration
than the one the plan wrote. Since these numbers were pre-registered ten minutes before this review
and have never run, changing them now costs nothing and after `s3-measure` costs the claim.

Second, smaller point: neither key is in `[S3].required_measurements`, which lists only `canon.yield`
among the three. They are emitted by the same function, so they cannot go missing in practice — but
`status` would compute `green` without them.

**Verify:**
```bash
python -c "import tomllib;t=tomllib.load(open('config/gates.toml','rb'))['S3']['thresholds'];print({k:v for k,v in t.items() if k.startswith('canon')})"
```
→ `{'canon_yield_min': 0.5, 'canon_zero_frac_delta_max': 0.0, 'canon_mean_delta_min': 0.0}`
**Close by:** strict bounds (a small negative max and a small positive min, chosen for what "the hole
is being filled" means rather than for what the data will turn out to be), and both keys added to
`required_measurements` — committed before `s3-measure` runs, for WR-11's reason.

**Half closed, half declined 2026-07-31 at `9085797` — and the decline is correct.** The reporting
clause landed: `[S3].required_measurements` now lists all three canon keys, so `status` cannot
compute green without them. The bounds clause was refused, and the refusal is the better reading of
this project's own rule. `gates.toml:372-384` states it: *"Its remedy — strict bounds — was
conditioned on committing them 'before `s3-measure` runs', and by the time the finding was read
`s3-measure` had already run twice. Tightening a threshold after seeing the number it judges is the
thing this file exists to prevent, and it does not become acceptable because the direction is
stricter."*

**This review accepts that and records that it was this review's suggestion that was wrong.** The
`Close by` carried its own precondition and the precondition had expired; a stricter bound authored
against a known measurement is still a bound authored against a known measurement. What the file does
instead is publish the measured deltas beside the null (`-0.2583` against `≤ 0.0`, `+2.35` against
`≥ 0.0`) and note that the null is unreachable in practice while `canon_yield_min = 0.50` holds. A
reader can see the margin, which is what the strict bound was for.

**The residual is real and is deferred, not discharged:** the pre-registered gates for S3's two
directional predictions admit the null result, and no S3 artifact can fail on a canonicaliser that
changes nothing. If the corpus pass at S5 re-measures these keys on a new population, that is the
moment to pre-register strict bounds — before it runs.

---

### WR-21
**The documented re-derivation and `make report-S3` both read the superseded `deps_v2`.** · MAJOR · S3 · **CLOSED**

`CLAUDE.md:23-24`: *"Its artifact is `$data_root/corpus/deps_v3/deps.jsonl` (one JSON line per module,
every theorem's resolved `deps`), **re-derivable with `python -m scmd.lean.cli deps-summary`** and no
Lean toolchain."* The property that command is named for is the one this project leans on hardest —
every S3 headline figure is marked **[m]** and none is externally verifiable, so re-derivability from
a committed artifact is the whole of the evidence.

`cmd_deps_summary` defaults to `deps_v2`, not `deps_v3` (`scmd/lean/cli.py:537`). `deps_v2` is the
**pre-namespace-fix** corpus pass, superseded by the re-run `9085797` describes: *"`namespace_of`
dropped the namespace a DOTTED DECLARATION NAME opens for its own body … so the corpus pass was
re-run from scratch under the fix."* Both artifacts are still on both hosts, and the documented
command reads the old one. Every row prints **PASS**:

| key | `deps-summary` (v2, the documented command) | `reports/S3-M1-lean.md` (v3) |
|---|---|---|
| `deps.mean_v2` | 2.5808 | **2.5955** |
| `deps.mean_drift` | 0.6685 | **0.6666** |
| `deps.zero_frac_v2` | 0.260547 | **0.258092** |
| `deps.confirmed_frac_tactic` | 0.8437 | **0.844** |
| `deps.over_count_v1` | 17158 | **17183** |
| `deps.distinct_premises` | 109188 | **110181** |
| `deps.files_ok` | 7996 | **7995** |
| `deps.self_recursive` | 910 | **958** |

Two further paths carry the same default, and the second is the sharper one:

- `cmd_resolve_deps` writes to `deps_v2` unless `--out` is passed (`cli.py:498`), so `make deps`
  resumes into the stale directory rather than producing v3.
- **`Makefile:79` — the committed `report-S3` recipe — merges `deps_v2/measurements.json`.** So the
  generator that the working rule *"Reports are generated, never written"* points at does not
  regenerate the committed S3 report. It would emit `2.5808 / 0.260547 / 7996 / 910`, a different
  `evidence_id`, and still compute `green`, because every one of those values clears its gate.

Why it matters: a sceptic following `CLAUDE.md` gets numbers that disagree with the committed report
in the fourth significant figure and in four report-only counts, with nothing to tell them which is
authoritative and no failure to alert them. The figures in the report are the correct ones — `deps_v3/SUMMARY.json`
records `host: node1`, `mathlib fabf563a`, `repl 0cc6026`, `n_records 8169`, `n_failed 0`, and its
measurement block is byte-for-byte what the report carries. It is the *defaults* that point at the
superseded run, not the evidence.

**Verify:**
```bash
python -m scmd.lean.cli deps-summary | tail -12
python -m scmd.lean.cli deps-summary --out /media/maxbrain/DATA/scmd/corpus/deps_v3 | tail -12
grep -n "deps_v2\|deps_v3" scmd/lean/cli.py Makefile
```
**Close by:** `deps_v3` as the default in `cmd_deps_summary`, `cmd_resolve_deps` and `Makefile:79` —
or, better, a single resolved constant so the three cannot drift apart again — plus a re-run of
`tools/scoreboard.py verify` to confirm the report the recipe now produces is the report that is
committed. If `deps_v2` is being kept deliberately as the pre-fix baseline, say so where it lives and
make the default explicit rather than positional.

**Closed on the second option, which is the one that cannot recur.** The names now live in exactly
one place — `corpus.ARTIFACT_DIRS`, beside `CORPUS_SUBDIR` — and `cmd_deps_summary`,
`cmd_resolve_deps`, `cmd_extract_corpus` and `cmd_canon_corpus` all read it. `SUPERSEDED_DEPS_DIR`
answers the finding's last sentence: `deps_v2` is kept deliberately, it is named as superseded where
it is defined, and it is reachable only as `corpus-path deps-superseded`, never as a default.

The `Makefile` no longer spells a versioned directory at all. `report-S2` and `report-S3` interpolate
`python -m scmd.lean.cli corpus-path {extract,deps} --file measurements.json`, so the recipe and the
CLI cannot disagree — there is nothing left for them to disagree about.

Re-derivation now reproduces the committed report exactly, every row:

```
$ python -m scmd.lean.cli deps-summary | tail -12
  PASS deps.mean_v2                         2.5955 <= 7.785
  PASS deps.mean_drift                      0.6666 < 0.75
  PASS deps.k64_coverage_v2                0.99985 >= 0.99614
  PASS deps.zero_frac_v2                  0.258092 >= 0.112093
  PASS deps.local_hyps_in_deps                   0 <= 0
  PASS deps.confirmed_frac_tactic            0.844 >= 0.8
  PASS deps.over_count_v1                    17183 — report-only
  PASS deps.distinct_premises               110181 — report-only
  PASS deps.proofs                          182904 — report-only
  PASS deps.files_ok                          7995 — report-only
  PASS deps.self_recursive                     958 — report-only
```

Read that against the finding's own table: every value is now the right-hand column
(`reports/S3-M1-lean.md`), and none is the left-hand one. The four report-only counts that used to
differ — 17183/110181/7995/958 against v2's 17158/109188/7996/910 — agree exactly.

Four tests hold it there, and two of them would have caught the original defect:
`test_deps_summary_defaults_to_the_authoritative_pass` pins the default behaviourally (it asserts on
the path the command reports looking for, and that `deps_v2` is not it);
`test_no_versioned_artifact_dir_is_written_twice_in_the_source` walks the AST of everything under
`scmd/` and `tools/` and fails on any exact-match literal of a versioned directory outside
`corpus.py`; `test_the_makefile_asks_the_cli_where_the_artifacts_are` does the same for the
`Makefile`; and `test_corpus_path_resolves_every_artifact_and_rejects_an_unknown_one` checks the
resolver, including that a directory *name* is not accepted as a key.

**One thing the finding did not ask for, found while closing it.** `make report-S3` begins with
`make deps`, and `resolve-deps` is resumable — so on a complete corpus the second invocation
attempts zero files and returns an all-zero `RunStats`, which `cmd_resolve_deps` then wrote straight
over `SUMMARY.json`'s `run` block. Every measurement would have been identical, because
`summarise_deps` re-reads `deps.jsonl` — so regenerating the report would have silently destroyed
the record of the pass that produced it (wall time, crashes, timeouts, retries) and nothing would
have looked wrong. `_preserve_run_block` keeps the original and files the no-op under
`reverified_no_op`; `test_a_no_op_resume_does_not_overwrite_the_run_that_produced_the_artifact`
covers all three branches. Regenerating a report must not be able to destroy the evidence for it.

**That fix was half of one, and the other half showed up on real data.** `deps_v3` was produced on
node1 and its `deps.jsonl` copied to the laptop; `make deps` there resumed to a no-op, the run block
was correctly kept — and `host`, `mathlib_rev`, `repl_commit` and `env_names` were still rewritten
from the current host, so `SUMMARY.json` claimed node1's 8,169-file / 5,954.7 s run under
`host: hyperlolipop`. Mixed provenance is worse than either half: it produces a record that looks
complete and is wrong, where an overwritten one at least looks overwritten. `_preserve_provenance`
carries those four fields with the run block they describe and records the re-deriving host as
`reverified_on`, which is real information and just not the run's.

**The extraction pass had the same shape and neither fix.** `make report-S2` begins with
`make corpus` exactly as `report-S3` begins with `make deps`; `cmd_extract_corpus` wrote
`stats.as_dict()` straight into `SUMMARY.json`. It now goes through both helpers. Because this
hazard has now been found once per pass, the guard is structural rather than another example:
`test_every_corpus_pass_that_writes_a_run_record_preserves_it_on_a_no_op` walks `cli.py`'s AST and
fails any `cmd_*` that writes `SUMMARY.json` or `RUN.json` without calling the preservation helpers —
which is the only thing that covers the pass that has not been written yet.

---

### WR-22
**The S3 commit attests a session that did not produce the S3 report.** · MINOR · S3 ·
**CLOSED** (`scoreboard.py trailer` — the block is generated, sessions named; history immutable)

WR-16's `Close by`, satisfied in every other respect: *"one green `SCMD_TIERS=lean` session recorded
under `reports/_raw/`, **cited by its own timestamp in the S3 report's attestation**."*

`9085797`'s trailer reads `attestation: repl 0cc6026 · mathlib fabf563a · session 2026-07-31T134403Z`,
and its body says *"Re-run: session 2026-07-31T134403Z, 454 passed, 0 failed."*
`reports/S3-M1-lean.json`'s `provenance` gives `generated_at 2026-07-31T14:19:15Z` and
`runs[0].started_at 2026-07-31T14:10:45Z`. The report was produced by the 14:10:45Z session; the
commit names 13:44:03Z.

**This is much narrower than WR-16 and is filed only because it is the same defect recurring.** Both
sessions are green, both are `unit, cpu, lean`, both are 454 passed · 0 failed · 1 skipped, and both
attest the same repl and mathlib revisions — so no claim about the tests is wrong. What is wrong is
the link: the trailer is the pointer from the commit to the session, and it points at a different
one. `reports/_raw/` is `.gitignore`d, so this pointer is the only durable statement of which run the
evidence came from, and it disagrees with the report it accompanies.

**Verify:**
```bash
python -c "import json;p=json.load(open('reports/S3-M1-lean.json'))['provenance'];print(p['generated_at'], [r['started_at'] for r in p['runs']])"
git log -1 --format=%B 9085797 | grep -n "session 2026"
```
→ `2026-07-31T14:19:15Z ['2026-07-31T14:10:45Z']`, then two lines both naming `2026-07-31T134403Z`.
**Close by:** nothing needs re-running — cite `2026-07-31T14:10:45Z` in the next commit that touches
S3, or add a line to `reports/S3-M1-lean.md` naming the session, which is where a reader looks first.
Better still, have `scoreboard.py emit` print the session id it used so the trailer is copied rather
than recalled.

**Re-verified at the fourth edition, and the shape has changed rather than closed.** S3 was
re-emitted at `78731a8` from session `2026-07-31T16:46:40Z`, and that commit's attestation line reads
`repl 0cc6026 · mathlib fabf563a` — **no session id at all**. So the mis-pointing is gone, by
removal: there is nothing left to point at the wrong session. None of the three `Close by` routes was
taken. `tools/scoreboard.py:509-511` still prints only `Host:` and `Report: … evidence_id`, and
`grep -n session reports/S3-M1-lean.md` matches only the phrase "session recycles" inside a
measurement's source string. Checked across every stage commit since: `8b91f1b`, `2bfe6c5` and
`86ec885` name no session either, so the practice was dropped project-wide rather than fixed. Stays
**OPEN** at MINOR, restated: the durable pointer from a commit to the run that produced its report
does not exist, and `reports/_raw/` is `.gitignore`d, so nothing else supplies it.

**Verify (fourth edition):**
```bash
python -c "import json;p=json.load(open('reports/S3-M1-lean.json'))['provenance'];print(p['generated_at'], [r['started_at'] for r in p['runs']])"
for s in 78731a8 8b91f1b 2bfe6c5 86ec885; do echo -n "$s: "; git log -1 --format=%B $s | grep -i "session\|attestation:" | head -2; echo; done
```

**Closed 2026-08-01, by the durable route the third `Close by` named.** `tools/scoreboard.py` now
prints the complete commit-trailer block — `trailer --stage S --module M` on demand, and `emit`
ends by printing the same block — with the `Tests:` counts taken from the report's own totals, the
tiers from its `provenance.runs`, and one `session <raw-log key> · <tiers> · started <ts>` line per
run, so the pointer from a commit to the run that produced its report is copied from the tool
rather than recalled. The session id is the `reports/_raw/` filename, which is gitignored — the
counts and hosts printed beside it are the durable half, and the block carries both for exactly
that reason. The three historical instances (WR-16, this finding, WR-43) are immutable history and
stay recorded as they stand; the mechanism makes the class unreproducible for future commits rather
than repairing the past. The enforcement half is in WR-43's closing paragraph. Pinned by
`test_render_trailer_prints_the_reports_own_totals_and_sessions`.

---

### WR-23
**This file's bodies contradicted its own summary table for three commits.** · MINOR · process · **CLOSED** (this edition)

The project's own rule, which this file exists to apply: *"A finding is closed by evidence, not by
assertion — when you close one, edit its status line here in the same commit that carries the
evidence."*

`9085797` rewrote the summary table to CLOSED for thirteen findings and updated five bodies. It left
the rest as they stood, so at `b212a99` the file simultaneously said, in its own header, *"Standing:
20 findings · 13 open (1 blocking, 6 of them in flight) · 7 closed"*, and, in its table, that
nineteen were closed. WR-03's body still read *"Observed, unchanged this pass: `tests/fixtures/canon_sample.jsonl`
does not exist on either host"* and *"This is now the only blocking finding"* — both false since
`9085797` — while its table row already said PARTIAL. WR-05, WR-06, WR-07 and WR-12 read *"Moved to
IN FLIGHT"*; WR-14 and WR-16 through WR-20 carried no closing paragraph at all.

Meanwhile `CLAUDE.md` said *"All 20 findings from the S2/S3 audit are CLOSED by evidence"* and the
plan's pointer paragraph said *"13 open and one of those blocking"*. Three documents, three different
standings, none of them the tree's.

Why it matters: the file is cited from `CLAUDE.md` and from the plan as the thing to read **before
claiming a stage**. A reader who opened it after `9085797` was told the stage still had a blocking
finding against it, which would have been a reason not to proceed to S4.

**Verify:** `git show b212a99:WORK_REVIEW.md | grep -n "Standing:\|Moved to IN FLIGHT\|only blocking finding"`
**Close by:** every body brought into agreement with its status line, and the two pointers
(`CLAUDE.md`, the plan's stage-table note) updated in the same pass.

**Closed by this edition.** Each of the eleven stale bodies now carries a dated closing paragraph
naming the evidence and the commit; WR-03 reads PARTIAL in both places; the header standing is
re-derived from the table. The pointers in `CLAUDE.md` and the plan are updated alongside. Recorded
rather than silently fixed, because the failure mode — updating the index and not the entries — is
one that will recur every time a commit closes several findings at once.

---

### WR-24
**`deps.files_ok`'s source string pairs the row with a different partition.** · MINOR · S3 ·
**CLOSED** (2026-08-01)

The row exists because of WR-08, whose `Close by` asked for *"a `deps.files_ok` (or equivalent)
report-only measurement row, with the clean-vs-problem split above in its `source` string."*

`reports/S3-M1-lean.md:38` reads: *"**7995 of 8169** files elaborated cleanly; **362** carry a
non-empty `problems` list … Measured, they do not: **clean files** 166871 proofs, mean 2.6033, zero
0.2599; **problem files** 16033 proofs, mean 2.5138, zero 0.2389."*

Every number is correct and I re-derived all of them from `deps_v3/deps.jsonl`. But they are two
different partitions of the corpus presented as one. `files_ok = 7995` counts records with `ok` true
(`corpus.py:1063`), leaving 174 not-ok; the clean/problem split is on the `problems` list, which is
**7,807 / 362**. The sentence reads as though the 166,871 proofs come from the 7,995 files, and they
do not — they come from the 7,807. The two partitions differ by 188 files.

Why it matters: this row is the qualifier that makes the corpus figures defensible, and its whole
function is to let a reader check that the non-elaborating population is not deflating the mean. A
reader who takes the split at face value checks the wrong denominator. The finding it defeats is
still defeated — see the sound list below, where I re-derive both partitions — but the row should
say which one it is reporting.

**Verify:**
```bash
python - <<'EOF'
import json
p="/media/maxbrain/DATA/scmd/corpus/deps_v3/deps.jsonl"
n=ok=noprob=0
for line in open(p):
    r=json.loads(line); n+=1
    ok += bool(r.get("ok")); noprob += not (r.get("problems") or [])
print("files", n, "ok", ok, "no-problems", noprob)
EOF
```
→ `files 8169 ok 7995 no-problems 7807`
**Close by:** one clause in the `source` string — *"the split below partitions on `problems`
(7,807 / 362), not on `ok`"* — or report the split on `ok` instead. Either is a one-line change to
`deps_measurements` at `corpus.py:1194`, and re-emitting S3 is cheap.

**Re-verified at the fourth edition: unchanged, and S3 was re-emitted in between without picking it
up.** `78731a8` regenerated the whole S3 report (`945b90485f7e00aa`, 18 measurements), so the row was
rewritten and still reads *"7995 of 8169 files elaborated cleanly; 362 carry a non-empty `problems`
list … clean files 166871 proofs"*. The two partitions — 7,995/174 on `ok` and 7,807/362 on
`problems` — are still presented as one. Stays **OPEN**.

**Verify (fourth edition):**
```bash
python -c "
import json;d=json.load(open('reports/S3-M1-lean.json'))
for m in d['measurements']:
    if m['key']=='deps.files_ok': print(m['source'])"
```

**Closed 2026-08-01.** The `source` string at `deps_measurements` (`scmd/lean/corpus.py`) now says,
immediately after the two lead figures: *"The split below partitions on `problems` (7807 / 362),
not on `ok` (7995 / 174) — the two partitions differ by 188 files."* — the exact clause the Close
by asked for, with every number derived from `summary` fields rather than written as a literal, so
a re-run cannot leave it stale. S3 was re-emitted on this laptop through its own recipe
(`deps-summary --write` for the deps rows — the documented toolchain-free re-derivation over the
same `deps.jsonl` — then `s3-measure` re-run live: gold oracle 200/200, canon sample 0.9333
reproduced exactly, then the unit,cpu,lean suite). All 18 measurements pass and no figure moved;
only the sentence saying which partition the split reports did. Both Verify commands now return
the amended string.

---

### WR-25
**The heartbeat correction is an `[m]` figure with no re-derivation path.** · MINOR · docs ·
**CLOSED** (2026-08-01)

Citation hygiene, `CLAUDE.md`: *"Never alter a figure marked **[m]** — those are this repo's own
measurements of mathlib/`node1`."* The force of that rule comes from those measurements being
checkable in-repo, since none of them is externally verifiable.

`64656c5` publishes two: *"0 of 14 sampled non-elaborating files are heartbeat exhaustion **[m]**"*
and *"6 of the 7 with a real error clear under mathlib's leanOptions **[m]**"*. Both are now in
`whitepaper.md:315-325` and in `CLAUDE.md`'s S2 list.

**This is disclosed, in three places, and the credit belongs to the working thread** — the commit
message, `whitepaper.md`'s §3.2 amendment and `scmd/lean/env_cache.py:50-58` all state it, and the
whitepaper amendment is exemplary in saying which half of the S2-era claim was right (the cause) and
which was wrong (the mechanism). What is missing is the instrument. There is no script, no fixture,
no measurement row and no list of the 14 files: the grep below returns two comment lines and one
false positive, and `$data_root/lean/` holds only the v1 baseline files. Every other S2/S3 `[m]`
figure has a named re-derivation — `corpus-summary`, `deps-summary`,
`tests/fixtures/unconfirmed_audit.json` — and this one has the commit message.

A second figure of the same kind sits at `scmd/lean/verify.py:67`: *"Measured on a 14-file sample,
that is **8.6%** of the kernel-confirmed premises"*, for dot-notation-on-a-local. Same sample size,
different claim, same absence of an instrument. Whether it is the same 14 files is not derivable
either. Close them together.

Why it matters: the figure did real work. It overturned a recorded S2 claim, it is the stated reason
`env_cache.declaration_context` re-applies three options, and it bounds a known defect at *"2.1% of
files"* for every later stage. A reader who wants to know whether 14 was enough, or which files were
in the sample, cannot find out.

**Verify:**
```bash
grep -rn "heartbeat" scmd/ tests/ tools/ config/
ls -la /media/maxbrain/DATA/scmd/lean/
```
→ three hits: `env_cache.py:56`, `env_cache.py:58`, and `tests/fixtures/lean_names_sample.txt:4363`
(`Mathlib.Linter.CountHeartbeats…`, a false positive on Lean vocabulary — the fixture is a name
dump). Then `deps_v1_full.json`, `env_names_v1.tsv`, `env_names_v1.txt` only.
**Close by:** the sampler committed under `tools/measure/` with its output as a fixture, in the shape
`unconfirmed_audit.json` already set — the 14 module names, the bucket each fell in, and the error
text for the one that neither options nor the dump explain. It is a small script and it is the
difference between a measurement and a recollection.

**Re-verified at the fourth edition: still OPEN, and the published `Verify` above needs re-scoping to
keep reproducing.** `ls tools/measure/` gives `deps_v1_baseline.py`, `s0b_env.py`,
`unconfirmed_audit.py` and nothing else, so no sampler was added and the finding is untouched. But
the grep as published no longer returns three hits: `scmd/data/nearmiss.py` (**untracked S7 work**,
not yet a stage claim) uses `set_option maxHeartbeats` for its three-sided mutant checks and
contributes nine matches that have nothing to do with this finding. Scoping the search to
`scmd/lean/` restores exactly the original three — `env_cache.py:56`, `env_cache.py:58`, and the
`lean_names_sample.txt:4363` false positive on Lean vocabulary — so use the form below.

**Verify (fourth edition):**
```bash
ls tools/measure/
grep -rn "heartbeat" scmd/lean/ tests/ tools/ config/
```
→ three files and no sampler, then the same three hits the finding was written against.

**Closed 2026-08-01, with one figure superseded rather than reproduced.** Two instruments now exist
under `tools/measure/`, each with a committed fixture in the `unconfirmed_audit` shape.
`nonelab_audit.py` recovers the population from S2's own records — **177 `ok = false` files**, which
the artifact partitions as 137 elaboration-error / 39 dump-only / 1 neither, so the recorded
*"177 … and 40 more"* was 177 TOTAL — and re-runs a seed-0 draw of 14 through the bare REPL and
again with `MATHLIB_LEAN_OPTIONS` inserted after the last import
(`tests/fixtures/nonelab_audit.json`: module names, bucket each fell in, error text verbatim). The
original 14-file list was never recorded, so this is an equivalent seeded re-derivation, and it
does **not** reproduce the letter: **1 of 14** is heartbeat exhaustion bare (not 0) — and that one
clears under `maxSynthPendingDepth 3`, the timeout being synthesis work the option removes —
**7 of 11** real errors clear (not 6 of 7), and **2 of 14** are dump-only (not 7 of 14). The
mechanism the figures carried (no lakefile heartbeat option; the missing `leanOptions` as cause)
survives its own re-measurement; the fractions were draw-dependent. The 4 uncleared files share one
recorded cause: `Unknown identifier` on a same-module `private` declaration — REPL visibility, not
options. The 8.6% sibling needed no sample at all: `dot_on_local_rate.py` joins `n_dot_on_local`
(deps_v3) to span `used_constants` ∩ premise universe (extract_v2) over all 182,899 proofs, no Lean
— **16,630 / 3,389,082 = 0.49%**, and no candidate denominator (5.0% per confirmed dep, 3.5% per
dep, 9.1% per proof) reaches 8.6% (`tests/fixtures/dot_on_local_rate.json` records them all).
whitepaper §3.2 (both sites), `CLAUDE.md`'s S2 bullet, `env_cache.py` and `verify.py` now carry the
new measurements beside the old figures with re-derivation pointers; no `[m]` figure was altered.

---

### WR-26
**`SCOREBOARD.md` shows S3 green with no mark for two substituted criteria and a deferred deliverable.** · MINOR · process ·
**CLOSED** (generated `dev` column, counted from `gates.toml`'s `DEVIATION` blocks; unmarked disclosures surface once marked)

This is WR-12's unanswered half, restated at the level it actually bites. WR-12 asked for the moved
thresholds in one place and got a good table in `gates.toml`; the concern it was written for was
*"a reader of `SCOREBOARD.md` sees four greens and no indication that three thresholds moved to get
there"*, and that reader is still unserved.

At S3 the gap is wider than thresholds. Three of the plan's S3 items were not delivered as written,
each disclosed at length and honestly in `config/gates.toml`:

| plan text | what stands instead | where it is disclosed |
|---|---|---|
| *"60/60 exact dep-set equality"* against hand-verified sets + 20 over-count traps | a zero-tolerance proof-text assertion over 200 gold rows, plus a pinned 91.8% containment figure | `[S3.thresholds]` `DEVIATION` block |
| *"every dep ∈ `∪ usedConstants`"* — universal | `deps_confirmed_frac_tactic_min = 0.80`, measured 0.844, residue audited at 93.8% tactic-arg | `deps_confirmed_frac_tactic_min` comment |
| *"corpus canonicalisation run"* (a deliverable) | a 120-proof fixture sample; the corpus pass moves to S5 | `canon_yield_min` `DEVIATION` block |

`SCOREBOARD.md`'s S3 row is `green · 454p · unit,cpu,lean · hyperlolipop · 3decf036829b68d9`. Nothing
in it, and nothing in `reports/S3-M1-lean.md`, indicates that any plan criterion was substituted or
deferred. **The row is not lying** — `status` is documented as computing over tiers, failures, XPASS
and attestations, and it does exactly that. But `SCOREBOARD.md` is what a reader actually reads, and
the project's own framing is that the committed evidence chain should be sufficient on its own.

**Verify:**
```bash
grep -c "DEVIATION" config/gates.toml; grep -n "S3 " reports/SCOREBOARD.md
```
→ `2`, then the S3 row with no deviation marker.
**Close by:** a `deviations` count or column in the report schema, fed from `gates.toml`, so the
scoreboard row for a stage that substituted a criterion is visibly different from one that met every
criterion as written. A footnote per stage would do; the point is that it be generated, not
remembered.

**Re-verified at the fourth edition: still OPEN, and NARROWER by one row — the published `Verify`
output above is stale in a way that is good news.** `grep -c "DEVIATION" config/gates.toml` now
returns **1**, not 2. The block that went is the canonicalisation deferral: the corpus pass ran at
`2a85254` and `gates.toml:377` now reads *"`canon.yield` IS the corpus canonicalisation run — the S3
deliverable, delivered."* So the table in this finding drops to two substitutions, not three:

| plan text | what stands instead | where it is disclosed |
|---|---|---|
| *"60/60 exact dep-set equality"* against hand-verified sets + 20 over-count traps | a zero-tolerance proof-text assertion over 200 gold rows, plus a pinned 91.8% containment figure | `[S3.thresholds]` `DEVIATION` block (`gates.toml:283`) |
| *"every dep ∈ `∪ usedConstants`"* — universal | `deps_confirmed_frac_tactic_min = 0.80`, measured 0.844, residue audited at 93.8% tactic-arg | `deps_confirmed_frac_tactic_min` comment |

The quoted S3 scoreboard row is also stale — it is now `green · 463p · unit,cpu,lean · hyperlolipop ·
945b90485f7e00aa` after the `78731a8` re-emission — and it still carries no deviation marker. The
finding is unchanged in kind and has grown a second instance at S6: **WR-29**'s basis change is
likewise invisible from `SCOREBOARD.md`, and unlike these two it decided whether a gate was met.

**Verify (fourth edition):**
```bash
grep -c "DEVIATION" config/gates.toml; grep -n "S3 \|S6 " reports/SCOREBOARD.md
```

**Closed 2026-08-01, by the generated route the `Close by` insisted on.** `render_index` now emits
a `dev` column: `_gate_deviations()` parses `config/gates.toml`'s raw text on every regeneration —
the blocks are comments, invisible to `tomllib` — attributing each line containing `DEVIATION` to
the stage section above it, and the index header explains the column in place. The S3 row now reads
`green · 1`; every other stage reads `—`. It is generated, not remembered: `verify` re-derives
`SCOREBOARD.md` on every reports-touching commit, so adding or removing a `DEVIATION` block
surfaces as a stale-scoreboard failure until `scoreboard.py index` is re-run, which is the designed
loop. Parsing is deliberately tolerant (unreadable file → no marks) so a concurrent `gates.toml`
edit cannot turn the indicator into a blocker; three unit tests pin the counting, the missing-file
degradation and the rendered column. **The honest residue:** the column counts what `gates.toml`
*marks*. The second S3 substitution lives in the `deps_confirmed_frac_tactic_min` comment without
the word `DEVIATION`, and WR-29's S6 basis change likewise — both stay invisible until their
comments carry the marker, a one-word edit each in a file another workstream owns this wave. That
is the mechanism working as specified: the scoreboard now reflects exactly what the
pre-registration file discloses, and an undisclosed substitution is WR-29's finding, not this one's.

---

### WR-27
**Two split-fraction rows carry a target and a tolerance and cannot fail.** · MAJOR · S6 · **CLOSED** (`3698361`)

**Closed 2026-08-01, verified this pass.** `[S6.thresholds]` now pre-registers
`novel_premises_test_frac = 0.05` with `novel_premises_test_frac_tol = 0.005`, and the rendered row
is judged against them: `reports/S6-M2-dataset.md:65` shows `0.049998 | 0.05 | +/- 0.005` with its
population stated (8,032 of 34,265 eligible theorems). `shard.temporal_test_frac` is now
**report-only** with its FILE basis named — *"the split holds out 5% of FILES and this is the
fraction of DECLARATIONS that lands in it"* (`:68`) — so the 0.030427 is no longer displayed against
a 0.05 it was never compared to. `tests/unit/test_data_build_rows.py` pins the general form. The
closure is on the honest side of the two available: the row that could legitimately be judged is
judged, and the row that could not is demoted rather than given a bound it would pass.

Plan, S6 acceptance criteria: *"temporal + novel_premises ≈5%"*. It is one criterion and two clauses,
and both are reported as measurement rows with a numeric target:

| row | measured | target | tol | verdict |
|---|---|---|---|---|
| `shard.temporal_test_frac` | **0.030427** | 0.05 | `~` | pass |
| `shard.novel_premises_test_frac` | 0.049998 | 0.05 | `~` | pass |

**Neither verdict is computed.** `scmd/data/cli.py` defines its row builder as
`def row(key, measured, target, tol, source, ok=None)` returning
`"verdict": "pass" if (ok is None or ok) else "fail"`, and the `shard.temporal_test_frac` and
`shard.novel_premises_test_frac` calls pass **five** arguments. Every other gated row in the same
list passes a sixth — `shard.sufficiency_frac` passes `suff >= float(gate["sufficiency_frac"])`,
`shard.near_dup_frac` passes `nd["frac"] <= want_nd`, `premise.under_lp_frac` passes
`pilot["frac_under"] >= want` — so the mechanism is present, correct, and used everywhere except
here. *(Cited by string rather than by line: `scmd/data/cli.py` is under active S7 edit and its line
numbers moved twice during this pass. The `Verify` below greps.)*

The `0.05` is not a pre-registered threshold either. It is a literal in the emitter:
`[S6.thresholds]` is `{sufficiency_frac, leakage_count_max, holdout_file_count, near_dup_frac_max,
premise_under_lp_frac_min, lp_resolved}` and contains no key for either split fraction. So the
criterion reaches the report as a number with no gate behind it and no pre-registration behind the
number.

Why it matters, and it is not only bookkeeping. `0.030427` is **39% below the figure it is displayed
against**, and the report renders it `pass`. A reader of
`reports/S6-M2-dataset.md:61` sees `| 0.030427 | 0.05 | ~ | … | pass |` and can only conclude that
`~` is a tolerance wide enough to admit it. There is no tolerance; there is no comparison. The row's
own `source` string gives the honest reading — *"newest 360 of 7204 files by
`git log --diff-filter=A` creation date"*, and 360/7204 = 4.997% — so the split **is** 5% of files
and 3.04% of declarations, and the row compares a declaration fraction against a target that was met
on files. That is a defensible construction reported against the wrong denominator, not a bad split.
But nothing in the evidence chain says which basis the criterion is judged on, and nothing would have
changed had the fraction come back at 0.005.

This is the failure mode pass 4 of the audit exists for, arriving one layer below `report-only`: a
row marked `report-only` is honest about being ungated, and these two are not marked `report-only`.

Filed **MAJOR** by remedy, and the choice is genuinely contestable: under "the record is wrong" it
reads MINOR, since the split is 5% on its own basis. It is MAJOR because closing it changes the
emitter — either the rows become `report-only` with the file-basis stated, or `[S6.thresholds]` gains
two pre-registered bounds and the rows pass an `ok` — and because until then S6 is green with an
acceptance criterion that no artifact can fail.

**Verify:**
```bash
grep -n "verdict\": \"pass\" if (ok is None" scmd/data/cli.py
grep -n "shard.temporal_test_frac\|shard.novel_premises_test_frac\|shard.premise_truncated" scmd/data/cli.py
python -c "import tomllib;g=tomllib.load(open('config/gates.toml','rb'));import json;print(json.dumps(g['S6'].get('thresholds',{}),indent=1))"
```
→ one `ok is None` line per row-builder family, the three five-argument calls, and a
`[S6.thresholds]` of exactly `{sufficiency_frac, leakage_count_max, holdout_file_count,
near_dup_frac_max, premise_under_lp_frac_min, lp_resolved}` — no split-fraction key. **Line numbers
will differ from any earlier run**: this file gained the S7 `bm25`/`nearmiss` subcommands at 22:49Z
and the three calls moved from 364/370/372 to 652/658/660 within four minutes. What must hold is that
the two `~` calls carry no sixth argument.
**Close by:** either mark both rows `report-only` and say in the `source` string that the ≈5% is a
share of **files** — which is what was built and is a fine answer — or pre-register
`temporal_test_frac_min`/`novel_premises_test_frac_min` in `[S6.thresholds]` and pass an `ok`.
Pre-registering after the measurement is the move WR-20 refused, so if the second route is taken the
bound belongs to the population it will next be measured on, not to this one. A test that no
five-argument `row(...)` call carries a non-`report-only` `tol` would stop the class rather than the
instance.

**Re-verified at the fifth edition: the fix is written, tested and UNCOMMITTED — moved to IN
FLIGHT, and it takes both routes at once, each on the split it fits.** The working-tree
`scmd/data/cli.py` re-emits `shard.temporal_test_frac` as `report-only` with the denominator stated
in the `source` string (*"the split holds out 5% of FILES and this is the fraction of DECLARATIONS
that lands in them, which is lower because newer files are smaller"*), and judges
`shard.novel_premises_test_frac` — the split that IS constructed on declarations — against
`novel_premises_test_frac = 0.05 ± 0.005`, pre-registered at `config/gates.toml:604-605`
(uncommitted). The class guard this finding asked for exists:
`tests/unit/test_data_build_rows.py` asserts *"a row is either `report-only` with a `—` target, or
it names a target AND was handed a computed"* `ok`, green at `2026-08-01T00:58:35Z`. The S6
artifact's measurement rows were regenerated in place — `$data_root/shards/corpus_v1/SUMMARY.json`
carries the new rows, with the pre-fix file preserved at `$data_root/corpus_v1/SUMMARY.json` (same
`corpus_id 6776fcb5c8fd4521`, differing only in the fixed rows; name or remove that stray copy at
the re-emission, it sits at an artifact-looking path).

Three things keep it from CLOSED. (1) Nothing is committed and S6 has not been re-emitted, so the
committed report still carries the vacuous rows and `scoreboard.py verify` now warns `⚠ stale gate:
novel_premises_test_frac None -> 0.05` — the WR-09 drift shape, which the same commit clears.
(2) The bound was written after the measurement it will first be judged against (`0.049998`,
committed at `86ec885`), which is the move this finding's own `Close by` restricted: *"the bound
belongs to the population it will next be measured on, not to this one."* The gates comment argues
the tolerance is the split's *construction slack* — the selector crosses the target by at most one
declaration in a few thousand, so any honest tolerance passes it — which is fair and is written in
the right place; what is owed beside it is one sentence in the re-emitted row saying the verdict on
THIS build is retroactive. (3) The gate keys sit in an uncommitted file, which is WR-11's defect —
and at S7 scale it is **WR-33**, where the window actually closed.

**Verify (fifth edition):**
```bash
python tools/scoreboard.py verify 2>&1 | grep S6
grep -n "novel_premises_test_frac" config/gates.toml
git log -S "novel_premises_test_frac" --oneline -- config/gates.toml
```
→ the stale-gate warning on an otherwise-`ok` S6 row; keys at 604–605; and the `git log` silent —
no commit carries them yet.

---

### WR-28
**`shard.premise_truncated` reads "cut at Lp=." and pairs a per-occurrence count with a
distinct-premise percentage.** · MINOR · S6 · **CLOSED** (`3698361`)

**Closed 2026-08-01, verified this pass.** `reports/S6-M2-dataset.md:66` now reads *"premise slot
WRITES cut at Lp=64, over 474740 dep-set memberships (1.65%). Per CITATION, not per premise"* and
names the distinct-premise figure separately as `premise.under_lp_frac`. Both halves of the original
defect are gone: the missing `detail['lp']` is replaced by the geometry constant (the artifact's
`detail` still has no `lp` key — verified — so the row no longer interpolates one), and each of the
three populations is stated against what it is a fraction of. 7,845 / 474,740 = 1.6525%, which
re-derives from the committed `SUMMARY.json`.

`reports/S6-M2-dataset.md:59`: *"premise slots cut at Lp=. The F2 gate's other side: 7.2% of premises
exceed 64 tokens even after S6 doubled the budget"*, measured **7845**.

Two defects in one generated row, and the first is mechanical. The `shard.premise_truncated` row in
`scmd/data/cli.py` interpolates `f"premise slots cut at Lp={detail.get('lp', '')}."`, and the build's
`detail` has no `lp` key — re-derived from the artifact itself, whose `detail` keys are `ablations,
array_sha, build, corpus_id, host, n_examples, n_sufficiency_violations, near_dup, near_dup_pptype,
novel_premise_violations, out, splits, sufficiency_violations, tokenizer_id, wall_s, which`. So the
committed report says "Lp=." The same module reads `lp = int(detail["lp"])` successfully in
`f2_measurements`, where the f2-gate detail *does* carry it; the two builders were not written
against the same dict.

The second is arithmetic. `stats.n_premise_truncated += 1` at `scmd/data/build.py:154` fires inside
the per-dep loop, and the memo one line above stores the **untruncated** token list
(`premise_cache[d] = toks`, then `toks = toks[:geom.lp]` rebinds only the local), so a premise over
`Lp` is counted again at every citation. 7,845 is therefore a count of **truncated slot writes**, not
of premises: 7845 / 474,740 dep-set memberships = **1.65%**. The "7.2%" beside it is a hand-typed
constant — it is `1 − premise.under_lp_frac` = 1 − 0.928054, a fraction of the **100,853 distinct**
premises, from a different row of the same report. And the report's own citation-weighted row
(`premise.under_lp_weighted_ms16k` = 0.965436) predicts 3.46% of memberships, not 1.65%.

So the row shows three quantities that do not reconcile and labels the count with the percentage of a
fourth. **I have not measured why 1.65% falls below the weighted prediction of 3.46%** and will not
guess: the plausible reading is that dropping 34,978 examples for an untypeable premise also removes
citations of long ones, but that is a hypothesis and this review's rule is that a mechanism is a
hypothesis until measured.

Why it matters: this row is the reported residue of GAP-F2-001 — the gap whose correction cost the
project §5.4's entire throughput table. It is the number a reader checks to see what Lp=64 still
fails to present, and as written it cannot be checked against anything.

**Verify:**
```bash
grep -n "n_premise_truncated += 1" scmd/data/build.py
python - <<'EOF'
import json
d=json.load(open('/media/maxbrain/DATA/scmd/shards/corpus_v1/SUMMARY.json'))
det=d['detail']; b=det['build']
print("host:", det.get('host'), "| lp key present:", 'lp' in det, "| keys:", sorted(det.keys()))
print("build:", {k:v for k,v in b.items() if isinstance(v,int)})
EOF
```
→ `154`, then `lp key present: False` and `n_premise_truncated: 7845`, `n_deps_total: 474740`.
**Close by:** carry `lp` into the build detail so the string resolves, and state which population the
count is over — *"7,845 truncated slot writes over 474,740 dep-set memberships (1.65%); the
distinct-premise figure is `premise.under_lp_frac`'s 7.2%"* — or count distinct premises instead.
Re-emitting S6 is cheap.

**Re-verified at the fifth edition: fixed in the working tree, uncommitted — moved to IN FLIGHT
(the same pending commit as WR-27).** The emitter now interpolates
`Lp={detail.get('lp', geom_lp)}` so the string resolves against the old detail dict too, and the
`source` states each number against its own denominator: *"premise slot WRITES cut at Lp=64, over
474740 dep-set memberships (1.65%). Per CITATION, not per premise … the distinct-premise figure is
`premise.under_lp_frac` (0.928 … so 7.2% not fitting) and the citation-weighted one is
`premise.under_lp_weighted_ms16k` (0.965, so 3.5%) — three populations, three numbers, and only
this one is a count"* (`scmd/data/cli.py:934-941`, working tree; already live in
`$data_root/shards/corpus_v1/SUMMARY.json`). The counter itself deliberately stays per-citation and
is now labelled as one — the `Close by`'s first route. The mechanism this finding declined to guess
(why 1.65% of memberships sits below the citation-weighted prediction of 3.46%) remains unmeasured;
the row now exposes the discrepancy instead of hiding it, which is the honest floor. Open until the
commit lands and S6 is re-emitted.

**Verify (fifth edition):**
```bash
grep -n "three populations, three numbers" scmd/data/cli.py
diff <(python -m json.tool /media/maxbrain/DATA/scmd/corpus_v1/SUMMARY.json) <(python -m json.tool /media/maxbrain/DATA/scmd/shards/corpus_v1/SUMMARY.json) | grep -E '^[0-9]'
```
→ the fixed row in the emitter (`:959` at this pass), and exactly four hunks — `416c416`
(premise_truncated), `432,434c432,434` (temporal), `440c440`/`442c442` (novel_premises) — the
WR-27/28 rows and nothing else: same build, same `corpus_id`, pre-fix vs post-fix measurement rows.

---

### WR-29
**The near-duplicate basis changed after `pp_type` missed the gate, and is absent from the table that
says "every gate that has moved".** · MINOR · S6 · **CLOSED** (row 9 of the pre-registration table)

`config/gates.toml:181` heads the pre-registration table: *"PRE-REGISTRATION CHANGES — every gate that
has moved, in one place"*, and the paragraph WR-19 put under it explains why removals are in it:
*"REMOVING a threshold and REMOVING a required tier both make `green` easier to reach and neither
shows up as a number changing."*

`near_dup_frac_max = 0.005` did not move. The **basis** did, and it decided the outcome:

| basis | measured | against 0.005 |
|---|---|---|
| elaborator `pp_type` | 0.005641 (47 of 8332) | **miss** |
| mathlib source signature | 0.00264 (22 of 8332) | pass |

The change is disclosed, and disclosed in the right place — not in a test comment this time but in
the **committed report**, `reports/S6-M2-dataset.md:56`: *"The basis was changed after `pp_type`
missed the gate, so both are reported; the source rendering is also the text the shard actually
carries."* Both numbers are emitted, the losing one as `shard.near_dup_frac_pptype`. The commit
message narrates the whole thing including the two bugs found on the way. The good faith is not in
question and the substantive argument is strong: the shard carries the source signature, so
near-duplication *of the text a model could memorise* is the more correct instrument, and the plan's
criterion — *"near-duplicate Jaccard ≥0.9 cross-split ≤ 0.5% with offenders listed"* — names no
rendering, so the source basis is a legitimate reading of it rather than a substitution.

What is missing is the row in the table. `grep -n "near_dup" config/gates.toml` returns two lines,
both the threshold, neither the basis; the pre-registration table has eight rows and none of them is
this. A sceptic reading the one place the file offers as "instead of the whole file" does not learn
that a gate was met by changing what it measures after seeing that it was not.

The sharper reason to file it is an inconsistency **inside the same commit**. At `gates.toml:585-588`
S6 refuses exactly this move for `Lp`: *"The occurrence-weighted curve … reaches 0.90 at Lp=48 … it
is NOT what was pre-registered — the gate names premises, not citations. Choosing it after seeing
that it would have cost half as much is the move this project refuses (WR-20), so it is reported and
not gated."* Two post-measurement basis questions, one commit, opposite treatment, and only one of
them flagged as the move the project refuses. Both may well be right — the Lp basis was
pre-registered and the near-dup basis was not — but that distinction is the thing to write down.

Filed **MINOR** by remedy: the plan's criterion does not name a basis, so the work stands and what
changes is the record. A reader who thinks the criterion implies the elaborator's rendering would
file it MAJOR, because on that reading S6 is RED at 0.005641.

**Verify:**
```bash
grep -n "near_dup" config/gates.toml
grep -rn -i "basis was changed\|basis changed" scmd/ tests/ config/ reports/*.md CLAUDE.md
```
→ `546` and `555` only, then three hits, all in `scmd/data/cli.py` and `reports/S6-M2-dataset.md`,
none in `config/gates.toml`.
**Close by:** a ninth row in the pre-registration table — *"S6 · near_dup basis · pp_type → source
signature · 0.005641 → 0.00264 · the shard carries the source rendering, so that is the text a model
could memorise"* — and one sentence saying why this is a different case from the `Lp` basis the same
commit refused to change.

**Closed 2026-08-01, on branch `wr/gates-reconciliation`.** The pre-registration table now carries
row 9 exactly as the `Close by` worded it, and the paragraph under the table (beside the ROW 8 one)
states the distinction this finding asked to be written down: the `Lp` basis was itself
pre-registered — *"the gate names premises, not citations"* — so changing it post-measurement would
have moved a registered definition and was refused; the near-dup criterion registered only a number
and no rendering, so adopting the basis the shard actually carries is an interpretation recorded
after the fact, not a definition changed after it — but it decided the outcome, which is why it is
in the table. Verified: `grep -n "near_dup" config/gates.toml` now returns the table row beside the
two threshold lines, and `tools/scoreboard.py verify` re-derives all ten committed reports at
EXIT=0 (clause and comment edits do not touch the embedded gates).

---

### WR-30
**The `measure` tier has no capability attestation, and `CLAUDE.md` says a gate refuses a laptop
one.** · MINOR · process · **CLOSED** (`artifact_sha` attestation, enforced from `REPORT_SCHEMA` 2;
schema-1 reports exempt; `CLAUDE.md` sentence corrected)

Plan, honesty controls: *"**Capability attestation** — declaring a tier is not evidence it ran, so
each tier emits something only the real dependency can produce."* The plan then names three:
`lean` → import wall-clock, repl rev, mathlib rev, a canary goal; `gpu` → device, VRAM, measured
TFLOPS; `cpu` → fixture sha256s. **It does not name `measure`,** so nothing is absent from the code
that the contract required — this is not a BLOCKER.

`CLAUDE.md:157-160` goes further than the plan does: *"Those live in the `gpu24`/`measure` tiers,
which are node1-only, and a stage gate refuses a laptop attestation for them."* For `gpu24` that is
true and implemented — `tools/scoreboard.py:187-193` fails a `gpu24` run on a card under 23 GB with
the words *"throughput and peak-VRAM claims are node1-only"*. For `measure` there is no branch at
all: `_attestation_problems` tests `lean` at `:156`, `gpu24` at `:187` and `cpu` at `:194`, and
nothing else. S4, S5 and S6 each executed `measure` on `hyperlolipop` and each is green.

In substance the laptop runs are defensible and three of the four `measure` tests genuinely
re-derive: `test_every_holdout_row_passes_its_pre_registered_threshold` and
`test_the_card_beside_each_artifact_matches_a_fresh_measurement` recompute chars/token over the
408-file holdout from this host's mathlib, and
`test_the_real_split_is_7761_and_408_with_the_committed_hash` re-derives the seed-0 partition and
checks its sha256 against the artifact card — I ran that last one independently and it reproduces
(see the sound list). The fourth,
`test_the_corpus_pass_is_present_and_its_rows_follow_from_its_own_counts`, checks that node1's
corpus artifact is internally consistent, which is arithmetic on a file rather than a re-run.

So the real state is: **the corpus-scale passes that produce S4's 393,857-text round-trip, S5's
330,350 spans and S6's whole build ran on node1 and are recorded in the evidence chain only as an
authored `[node1]` marker inside a `source` string** — e.g.
`premise.under_lp_frac`'s *"100853 DISTINCT premises [node1]"*. That marker is `detail["host"]`, set
from `cfg.name`, where every `scmd.data.cli` entry point resolves
`cfg = load_host_config(args.host or None)` — so it is machine-derived by default and overridable
with `--host`. It is good practice and it is not an attestation.

Why it matters: `CLAUDE.md` is the file a new session reads first, and it states an enforcement that
does not exist. Someone trusting it would believe a laptop `measure` run had been refused, when three
have been accepted.

**Verify:**
```bash
grep -n "if \"gpu24\" in executed\|if \"cpu\" in executed\|if \"lean\" in executed" tools/scoreboard.py
grep -n "node1-only" CLAUDE.md
grep -rn "pytest.mark.measure\|pytestmark = pytest.mark.measure" tests/
```
→ `156`, `187`, `194` and no `measure` branch; `CLAUDE.md:159`; and the marker on
`tests/unit/test_tok_measure.py:23` plus `tests/unit/test_tok_split.py:110`.
**Close by:** either correct `CLAUDE.md` to say that `gpu24` is host-gated and `measure` is not, or
give `measure` an attestation of the same kind as the others — the natural one is the host and
`SUMMARY.json` sha256 of every corpus artifact a `measure` test read, which is the `cpu` tier's
`fixture_sha` pattern applied to `$data_root`. The second is better: it would make "this figure was
produced on node1" checkable rather than stated, which is the property every other tier has.

**Closed 2026-08-01, by the better of the two routes, plus the sentence fix.** `conftest.py` now
mirrors the `cpu` pattern exactly: an `artifact_sha` fixture records host + sha256 of every
`$data_root` artifact a `measure` test reads (`note_artifact`, session-scoped so the module-scoped
artifact fixtures can call it), and `pytest_sessionfinish` writes `attestation["measure"] = {host,
artifact_sha256}` whenever the tier executed — an empty map included, so "ran but attested
nothing" is visible rather than absent. `tools/scoreboard.py` `_attestation_problems` refuses a
`measure` run with no artifact hashes, **gated on `REPORT_SCHEMA >= 2`** (bumped 1 → 2 with the
golden regenerated): S4, S5 and S6 executed `measure` before the contract existed, and recomputing
their status against today's requirement would have flipped committed green evidence to INCOMPLETE
under `verify` — the finding's own warning. Verified: all ten committed reports still re-derive
EXIT=0. The helper is wired at the artifact-read points of `test_data_measure.py` (records.jsonl,
deps.jsonl), `test_data_assemble_measure.py` (the shard manifest) and `test_tok_measure.py`
(`roundtrip/SUMMARY.json` + `measurements.json`); `test_tok_split.py`'s measure test reads only
mathlib and committed cards, so it has nothing under `$data_root` to attest. `CLAUDE.md`'s sentence
is corrected to what is now true — `gpu24` is host-gated by VRAM, `measure` is corpus-scale, runs
green on both hosts, and is *checkable* rather than host-refused. Residue, deliberate:
`test_data_hyp_measure.py` (S7b, under active edit by the main thread this wave) does not yet call
`artifact_sha`; once node1's bank lands, its `bank_path` fixture should hash `hypo.jsonl` the same
way, or the first schema-2 S7b report with `measure` required will come back INCOMPLETE — which is
the mechanism asking for exactly that one line. Pinned by
`test_measure_tier_must_record_artifact_hashes_at_schema_2`,
`test_schema_1_reports_predate_the_measure_attestation_contract` and
`test_note_artifact_hashes_the_bytes_and_caches_by_path`.

---

### WR-31
**`render_exact_frac`'s population is 135,672 proofs; the gap ledger and `CLAUDE.md` restate it as
196,929 blocks.** · MINOR · S5 · **CLOSED** (2026-08-02)

S5 acceptance criterion: *"`render_proof` on gold labels reproduces the canonicalised source for all
182,250"*. The measurement is `tok.render_exact_frac = 1.0`, and its own `source` string is exact
about what it covers: *"135672 proofs with >=1 premise [node1]: gold pointer labels, rendered,
compared to the source byte for byte. 0 error(s)"*. That is the right population — a proof citing no
premise has no pointer label to render — and the row is honest.

Three restatements are not. `reports/gaps/S5.json` (the committed gap ledger) says of GAP-M4-001:
*"`tok.render_exact_frac` (the string property) is unaffected at **1.0 over all 196,929 blocks**"*.
`CLAUDE.md:229` repeats it verbatim, and `CLAUDE.md:59` says *"gold-label render **1.0** over 196,929
blocks"*. The S5 commit message has it both ways — its measurement table gives *"135,672 proofs"* and
its prose gives *"Measured over all 196,929 blocks: 1.0, zero errors"*.

196,929 is the parsed-block count, and 135,672 of those blocks have at least one premise: the claim
overstates the population of a gated `1.0` by **45%**. Nothing about the measurement is wrong and
nothing downstream changes numerically — but the sentence it appears in is the one bounding
GAP-M4-001's blast radius, i.e. exactly the place where the size of the unaffected population is the
argument. The same pattern is visible and correctly handled one row away:
`tok.span_alignment_frac`'s source says *"330350 outermost tactic spans over 105933 proofs"*, another
sub-population, stated as one.

**Verify:**
```bash
python -c "
import json;d=json.load(open('reports/S5-M4-tokenizer.json'))
for m in d['measurements']:
    if m['key'] in ('tok.render_exact_frac','tok.span_alignment_frac'): print(m['key'],m['measured'],'|',m['source'])"
grep -n "196,929 blocks" CLAUDE.md
python -c "import json;print([g['summary'][-160:] for g in json.load(open('reports/gaps/S5.json'))])"
```
**Close by:** *"1.0 over the 135,672 blocks that carry a premise, of 196,929 parsed"* in
`reports/gaps/S5.json` and both `CLAUDE.md` lines. The ledger is committed evidence, so this is a
re-emission of S5 rather than a prose edit.

**Partial 2026-08-01, and the blocked half names a new collision.** Both `CLAUDE.md` lines — the
S5 headline and the GAP-M4-001 paragraph — now read *"1.0 over the 135,672 blocks that carry a
premise, of 196,929 parsed"*. The ledger half was executed and then withheld: the re-emission was
attempted through S5's own recipe (`tok-repl` re-run live — detokenised 200/200 and canonical
196/200 both reproduce — merged with the align pass's committed node1 measurements, then
`emit` with tiers unit,cpu,lean,measure), and the suite came back **915 passed, 4 failed — all four
in `tests/unit/test_data_hyp_measure.py`**, S7b's measure-tier artifact gate added in `13fc7ce`:
on a host without `$data_root/corpus/hypo_v1/hypo.jsonl` and `$data_root/data/hyp_v1/`, the
`measure` tier is a session error by design ("run `make hypo-bank` on this host"), and the bank
exists only on node1, mid-way through its 551-chunk rendering pass. The RED report that emission
produced was discarded, not committed. Committing the one-sentence ledger fix without a re-emission
would put `reports/gaps/S5.json` in contradiction with the copy of itself embedded in the committed
`reports/S5-M4-tokenizer.json` — the WR-23 shape — so it waits. **To finish:** when the S7b bank
and `hyp-gate` output exist on the emitting host, apply *"1.0 over the 135,672 blocks that carry a
premise, of 196,929 parsed — a proof citing no premise has no pointer label to render"* to the
GAP-M4-001 summary in `reports/gaps/S5.json` and re-run `make report STAGE=S5 MODULE=M4
TIERS=unit,cpu,lean,measure MEASUREMENTS=<align+repl merge> GAPS=reports/gaps/S5.json`. Note the
collision itself outlives this finding: every S4/S5 re-emission now transits S7b's artifact gate on
whatever host emits.

**Closed 2026-08-02.** The ledger half landed the way the finding demanded — a full four-tier
re-emission, on the host that holds every artifact the measure tier gates on.
`reports/gaps/S5.json`'s GAP-M4-001 summary now ends *"unaffected at 1.0 over the 135,672 blocks
that carry a premise, of 196,929 parsed — a proof citing no premise has no pointer label to
render"*, and the emission that embeds it is committed at `bde7564`: node1, 1002 passed ·
0 failed across unit/cpu/lean/measure, status green with zero reasons, evidence
`973edaf3d6e08b50`, `verify` EXIT=0. The collision the PARTIAL note named was real and had a
second half: a 2026-08-02 attempt on node1 — bank present, every S5 gate green, canonical
197/200 — still came back RED, once because the WR-39 drift tripwire turns the one emission
that repairs a ledger edit red, and once because an inherited schema-1 hyperlolipop run can
never satisfy the schema-2 measure-attestation contract from another host. Both were fixed at
the harness rather than stepped around: `539a3a3` (emit refuses ledger drift pre-write and
stands the tripwire down for exactly the stage being emitted) and `bbfd88f` (an inherited
pre-contract run is carried as `historical` evidence with WR-30's reasoning; the current run
must still attest, and this one does — host + 5 artifact sha256s). The re-emitted report is
also the first to carry `tok.repl_clean_canonical_frac` at 197/200 = 0.985, the
occurrence-filter figure `03442e7` measured into `$data_root` and left pending exactly this
emission; the gated `tok.repl_clean_frac` held at 200/200 live. Ledger, report and `CLAUDE.md`
now agree on the population in the same committed tree — the WR-23 shape refused, then
closed.

---

### WR-32
**The S4 commit's `evidence_id` and test count resolve to nothing in the tree, and the report does
not say it was re-emitted.** · MINOR · S4 · **CLOSED** (`superseded` field +
`scoreboard.py supersede`; the S4 report now names `2bfe6c5` and the dangling `f58b07fd7b63826d`)

Plan, on the commit convention: *"Linking with no forge uses three pieces because each fails
differently: the **relative path**, the **blob hash** … and the **`evidence_id`** (ties the message to
the session that produced the numbers)."*

`8b91f1b`'s trailer reads `Tests: 537 passed · 0 failed · 1 skipped` and
`Report: reports/S4-M4-tokenizer.md   evidence_id f58b07fd7b63826d`, and its headline is
`ms32k 4.2326 / ms16k 3.9370`. All three were true of the tree at `8b91f1b` — I checked
`git show 8b91f1b:reports/S4-M4-tokenizer.json`, which gives exactly `f58b07fd7b63826d` and 537
passed. Two hours later `2bfe6c5` retrained both artifacts for span alignment and re-emitted S4, so
the committed report is now `59c1f6bad931ee74`, 561 passed, 4.0888 / 3.8206.

**The substance is disclosed and disclosed well.** The S5 commit says so at length —
*"Both artifacts retrained, S4 re-emitted at 4.0888 / 3.8206"*, and *"They describe an artifact that
no longer exists"* of the old figures — `gates.toml`'s revisions table carries it as row 8 with the
ten-point frontier beside it, and `CLAUDE.md`'s table gives the new numbers. Nothing is hidden.

What is missing is the pointer in the other direction. `reports/S4-M4-tokenizer.md` carries no
sentence saying it was regenerated after S5's retrain. **Read the grep below carefully — it is not
silent, and every hit is a false positive for this finding**: six lines match, and all six are the
word "retrain" used of S4's own work (the title *"ms32k + ms16k retrained"*, the `lead_invariance`
rows' *"realised after retraining"*, and both gap-ledger entries' *"retrain 16k and 32k"*). None of
them says the report itself was re-emitted. Its only tell is a machine-generated header line,
`git 8b91f1bb6291 (parent of the commit carrying this report)`, which is accurate and which a reader
must already suspect the answer to in order to read. So a reader following S4's own trailer —
the three-piece link the plan specifies precisely so it fails loudly — finds an `evidence_id` that
matches nothing, a test count that matches nothing, and compression figures that differ from the
report by 3.5%, with the explanation two commits away.

Filed **MINOR**: the commit was internally honest when made and history is immutable, so no evidence
is wrong. The remedy is a line in the S4 report, and the general form is worth more than the
instance — a re-emission that supersedes an earlier stage's report should say so in the report.

**Verify:**
```bash
git show 8b91f1b:reports/S4-M4-tokenizer.json | python -c "import json,sys;d=json.load(sys.stdin);print('evidence_id',d['evidence_id'],'totals',d['tests']['totals'])"
python -c "import json;d=json.load(open('reports/S4-M4-tokenizer.json'));print('evidence_id',d['evidence_id'],'totals',d['tests']['totals'])"
git log -1 --format='%h %cI' -- reports/S4-M4-tokenizer.json
grep -n -i "retrain\|supersed\|re-emit" reports/S4-M4-tokenizer.md
```
**Close by:** one generated line in a re-emitted report naming the stage commit that superseded it
and why — or, since `scoreboard.py` already knows both `evidence_id`s, a `superseded` field in the
report schema. Nothing needs re-running.

**Closed 2026-08-01, by the `superseded`-field route, and "nothing needs re-running" turned out to
be load-bearing rather than convenient.** The field is OPTIONAL and rendered only when present, so
all nine other committed reports re-render byte-identically; it reaches a report either at emit
time (`emit --superseded-by/--superseded-reason`) or retroactively through the new
`scoreboard.py supersede`, which is deliberately narrower than an edit: everything evidential —
tests, runs, measurements, gaps, the embedded gate, `report_schema` — is byte-untouched, `status`
is recomputed and the command refuses if it would change, and the `evidence_id` is re-derived by
the same tool that derived it, so `verify` accepts the rewrite while a hand edit still fails. The
S4 report now opens with *"Superseded by re-emission at `2bfe6c5`"* and names everything the
8b91f1b trailer dangles on: `f58b07fd7b63826d`, 537 passed, 4.2326 / 3.9370, against this file's
561 passed and 4.0888 / 3.8206. Its evidence_id moved `59c1f6bad931ee74` → `96e5429ece8c47cb` and
`verify` is EXIT=0 across all ten stages. A full fresh re-emission was considered and rejected for
two reasons worth recording: at today's HEAD the `measure` tier fails by construction on every
host — `test_data_hyp_measure.py` session-errors on the missing S7b `hypo_v1/hypo.jsonl`, which the
laptop does not have and node1 is mid-way through rendering — and a fresh run would also replace
the S4-era 561-passed evidence with today's counts, making the report describe a 2026-08-01 session
rather than the stage it documents. Pinned by two unit tests
(`test_superseded_note_renders_only_when_present`,
`test_supersede_subcommand_rewrites_in_place_and_verify_accepts`).

---

### WR-33
**`bm25.hard_over_random` was measured 16 minutes after the fourth edition's warning, with its gate
still uncommitted.** · MAJOR · process · **CLOSED** (`3698361` — the record)

**Closed 2026-08-01, verified this pass, and closed in the only way it could be.** A
pre-registration that did not happen cannot be made to have happened, so the remedy was never going
to be a gate — it was to stop the file claiming one. `config/gates.toml:632-638` now states the
timeline outright: *"This key was written into the working tree in the same session that ran `make
bm25`, and it was NOT committed before the measurement … So this is a transcription of a criterion
the PLAN pre-registered, not a pre-registration by this file."* It then bounds its own weakness
correctly — the bound is 0.0 and the direction is the plan's, so there was nothing to tune —
without using that to reclaim the stronger claim. `git log -S "hard_over_random_min" -- config/gates.toml`
returns exactly one commit, `3698361`, confirming the key was uncommitted when the laptop measured
51.6929. **"The plan pre-registered it" and "`gates.toml` pre-registered it" are now distinguished
in the file itself**, which is the distinction WR-11 established and the whole of what this finding
asked for.

WR-11, the rule this project set for itself: *"a pre-registration is anchored by a **commit**
timestamp and never by an mtime."* The fourth edition's sound list, stamped 22:50 UTC 2026-07-31,
applied it to exactly this key, in advance: *"The uncommitted `gates.toml` edit adds
`hard_over_random_min = 0.0` … it needs to land before the `bm25` pass that judges it, not
alongside it … Nothing is wrong yet; this is the window in which it stays right."*

Observed: the bm25 measurement pass wrote
`/media/maxbrain/DATA/scmd/data/bm25_v1/measurements.json` at **2026-07-31T23:06:31Z** — sixteen
minutes after that sentence — and node1's at **2026-08-01T00:56:55Z**, both carrying
`bm25.hard_over_random = 51.6929` with `target 0.0` and `verdict: pass`. As of this edition no
commit anywhere carries `hard_over_random_min`: `git log -S "hard_over_random_min" -- config/gates.toml`
is silent, and the key sits in the working-tree `gates.toml:631` on both hosts (hash-identical).
The same applies to `primed_name_frac_report_only` (`:636`), though that one is declaredly not a
gate.

Why it matters, stated carefully because the number itself is not in doubt: nobody will suspect a
`> 0.0` direction bound was fitted to a measured 51.69. What is lost is the *property* — the commit
timeline is the only thing that separates a prediction from a corroboration (WR-11; pass 8's
citation-dating rule), and for this key no commit can now precede the measurement. The comment in
the file — *"TRANSCRIBED FROM THE PLAN'S S7 ROW … pre-registered there and simply never written
here"* — was true when the fourth edition quoted it at 22:50Z; committed unamended *after* the
measurement, it will read as a clean pre-registration that the git log contradicts. The anchor that
remains is real but weaker: the plan row's own text, plus the fourth edition's contemporaneous
quote — and both of those live outside the committed tree tonight.

**Verify:**
```bash
git log -S "hard_over_random_min" --oneline -- config/gates.toml
TZ=UTC ls -la --time-style=+%FT%TZ /media/maxbrain/DATA/scmd/data/bm25_v1/measurements.json
python -c "import json;print([(r['key'],r['measured'],r['target'],r['verdict']) for r in json.load(open('/media/maxbrain/DATA/scmd/data/bm25_v1/measurements.json')) if r['key']=='bm25.hard_over_random'])"
```
→ silent; `2026-07-31T23:06:31Z`; `[('bm25.hard_over_random', 51.6929, 0.0, 'pass')]`.
**Close by:** commit `config/gates.toml` now, with the comment amended to carry the true order —
written 2026-07-31 before the sweep (the fourth edition's quote is the contemporaneous record),
measured 23:06Z / 00:56Z, committed at `<sha>` — i.e. a recovered criterion whose anchor is the
plan row and this file's record, not a claim of commit-anchored pre-registration. The general form:
after this, no threshold sitting in an uncommitted file may be described as "pre-registered" —
WR-11 said it once, and it has now cost a real key its anchor.

---

### WR-34
**The amended S7 near-miss criteria are prose-only, and the bank pass consuming their
pre-registration window has been running since 00:43Z.** · MAJOR · S7 · **CLOSED** (`3698361`,
pre-registration half only — enforcement is [WR-38](#wr-38))

**Closed 2026-08-01 on the half that could not be repaired later, which is the half that mattered.**
`3698361` landed `nearmiss_inconsistent_max = 0`, `nearmiss_refuted_frac_report_only = true` and
`bm25_false_negative_frac_report_only = true`, and moved the `do_not_proceed_if` to four-sided,
**before any code computing them existed** — and the commit says so in terms that invite the check:
*"No code computes it and none is written, so this commit precedes its measurement — the one
property that cannot be repaired afterwards."* Verified against the tree at HEAD:
`grep -n "refuted" scmd/data/nearmiss.py` returns **nothing**, and
`grep -c "inconsistent" tests/integration/test_int_data_nearmiss.py` returns **0**. So the claim is
true, and it is true in the strong direction — the keys are older than any instrument that could
have been tuned to them. The CLAUDE.md sentence saying the bank *"has not run"* is gone.

**What this closure does not cover, and why it is a separate finding.** Pre-registering a clause and
*enforcing* one are different acts, and only the first happened. The four-sided `do_not_proceed_if`
is not evaluated by anything (`tools/scoreboard.py` copies and renders it), the standing test that
substitutes for it still reads *"three-sidedly"* (`tests/unit/test_data_measure.py:156`), and S8
proceeded to green past a three-sided bank. That is **WR-38**, filed fresh rather than left inside
this one, because its remedy is a mechanism change and this one's was a commit ordering.

The plan's S7 row, as amended by the 2026-08-01 literature pass: *"near-miss verification now
**four-sided** — the three above plus **hypothesis rejection** (`… : False` from the mutant's own
binders, `xin2024deepseekprover`) — planted equivalent mutant rejected, **planted
inconsistent-hypothesis mutant rejected**, per-operator yield reported, and **`refuted_frac`** …
reported beside it"*, plus *"**the `retrieval-hard` false-negative rate sampled and reported**"*
(`qu2021rocketqa`). And the plan's own instruction beneath its stage-table note: the near-miss
criteria *"still need a `config/gates.toml` pre-registration commit that lands **before** `make
nearmiss` — WR-11 is the precedent, and it is the one property that cannot be repaired
afterwards."*

Observed, five clauses, at 01:15–01:20Z:

- `make nearmiss` has been running on node1 since **00:43:14Z** (PID 3221357, `-w 24`), with
  **1,106 of 10,798 chunks** already in `nearmiss.jsonl`. No `gates.toml` commit preceded it —
  the plan's own "lands before `make nearmiss`" clause is already unmet.
- The running `scmd/data/nearmiss.py` — hash-identical between laptop and node1 — implements
  **three** sides (`r1`/`r2`/`r3`); `grep -n "refuted" scmd/data/nearmiss.py` finds nothing, and
  there is no `… : False` battery. Meanwhile the `hypothesis drop/weaken` operator — the named
  producer of the inconsistent binder set that side 4 exists to catch — is implemented and running.
- `tests/integration/test_int_data_nearmiss.py` has `test_a_planted_equivalent_mutant_is_rejected`
  and **no planted inconsistent-hypothesis test** — the new acceptance clause has no test.
- `config/gates.toml` — committed and working-tree alike — carries **no key** for `refuted_frac`,
  hypothesis rejection, or the false-negative rate (`grep -n "refuted\|false_negative"
  config/gates.toml` is silent); the working-tree `[S7]` adds only `hard_over_random_min` and
  `primed_name_frac_report_only`. And the committed `[S7].do_not_proceed_if` still reads
  *"near-misses are not **three**-sidedly REPL-verified"* (`gates.toml:615`) where the plan row now
  demands four.
- `CLAUDE.md:49` says *"The bank pass has not run, so `gates.toml` can still carry these as
  pre-registrations"* — false since 00:43Z, in the file a new session reads first. (Line numbers in
  CLAUDE.md are as of this pass; the file is uncommitted and moving.)

**The narrower, fairer statement, per this file's own rule:** the commitments are recorded — in
`references/SOLUTIONS.md:61`, `whitepaper.md:747` (marked "pending at S7"),
`references/DISCREPANCIES.md:385`, `CLAUDE.md:41-49` and the plan row — specifically, consistently,
and with the right sources. Every one of those surfaces is prose, and every one of them is
uncommitted tonight. That is rule 9's third kind of gap: work recorded where the evidence chain
cannot see it.

Why it matters: what remains cleanly pre-registerable is shrinking while the run progresses.
`nearmiss.per_example` and `nearmiss.reject_frac` are committed keys and are fine. The four-sided
keys can still get a commit that precedes *their* measurement — no code computes them yet, so the
window for "pre-registered before the fourth-side pass" is genuinely open — but the plan's stated
bar was "before `make nearmiss`", and that bar has passed. Every chunk the run lands converts a
little more of "predicted" into "described". And if S7 is later claimed green against the committed
gates as they stand, it will be green against a stage row it no longer satisfies — pass 4's quiet
failure mode arriving at S7 with the criteria one file away.

**Verify:**
```bash
ssh node1 'ps -o lstart=,etimes= -p 3221357; wc -l /data/scmd/data/nearmiss_v1/nearmiss.jsonl'
grep -n "refuted" scmd/data/nearmiss.py; grep -n "refuted\|false_negative" config/gates.toml
grep -n "three-sidedly" config/gates.toml
grep -n "has not run" CLAUDE.md
grep -c "inconsistent" tests/integration/test_int_data_nearmiss.py
```
→ the live process and a growing line count; both greps silent; `615`; `49`; `0`.
**Close by:** a `gates.toml` commit that lands **before any fourth-side code runs**, carrying: the
`[S7]` keys for `nearmiss.refuted_frac` (report-only, as SOLUTIONS.md specifies) and the
hypothesis-rejection side with its planted-inconsistent-mutant test named; the false-negative-rate
key (report-only, never a filter, sampled per `k1` per GAP-M2-002's note); `do_not_proceed_if`
amended to four-sided; and the true timeline in the comment (bank sides 1–3 ran first — reject_frac
on the running bank is a *description*; the fourth side and `refuted_frac` are the *predictions*).
Plus the one-word correction in CLAUDE.md ("has not run" → "is running"/"has run").

---

### WR-35
**CLAUDE.md's S7 narrative quotes a gold/hard pair that matches no artifact on either host.** ·
MINOR · docs · **CLOSED** (2026-08-01, with WR-40)

`CLAUDE.md:91` (as of this pass — the file is uncommitted and moving): *"the **gold↔hard gap is
NEGATIVE** (gold 23.77 against 39.47 for the top-16 hard negatives)"*.

Measured, and the two hosts agree to the last digit (seed 0, same 2,000 queries): at the selected
`k1=20, b=1` the artifact says `gold_mean 32.377`, `hard_mean 55.566`, `gap −23.189`; at the prose
defaults `k1=1.2, b=0.75` it says `21.2562` / `36.2488`, `gap −14.9926`. Neither pair is
23.77/39.47 — plausibly the output of an earlier iteration of `bm25.py`, quoted into CLAUDE.md and
never refreshed after the final run. The direction, the conclusion, and R2's reading are all
unchanged; the two numbers a reader would actually grep for are unfindable. Note the coincidence
that makes this worth fixing rather than shrugging at: the *gap* the artifact reports, −23.189, is
numerically close to the *gold mean* CLAUDE.md quotes, 23.77 — a reader trying to reconcile them
has two ways to be wrong.

**Verify:**
```bash
grep -n "23.77" CLAUDE.md
python -c "
import json
d=json.load(open('/media/maxbrain/DATA/scmd/data/bm25_v1/SUMMARY.json'))['detail']
for k in ('discriminability','discriminability_default'):
    x=d[k]; print(k, x['gold_mean'], x['hard_mean'], x['gap'])"
```
→ `91`, then `32.377 55.566 -23.189` and `21.2562 36.2488 -14.9926`.
**Close by:** quote the artifact — either pair, labelled with its parameterisation — or drop the
parenthetical. CLAUDE.md is uncommitted, so this costs one line before it ever becomes evidence.

**Closed 2026-08-01, with WR-40.** CLAUDE.md no longer quotes the orphan pair: its BM25 paragraph
now reads *gold 32.6674 against 54.4892 for the top-16 hard negatives at the selected `k1=20, b=1`,
over 1,920 targets — gap −21.8217*, which is the committed report's `bm25.discriminability_gap` row
quoted with its parameterisation, as the Close-by asked. One thing this finding's own Verify block
no longer shows: the two hosts stopped agreeing when node1's `SUMMARY.json` was re-measured with
the retrieval-hard query fix (discriminability 32.6674 / 54.4892 there) while the laptop's artifact
still carries the pre-fix run (32.377 / 55.566, `best.mean_rank` 10,000.95). The committed report
is the anchor; the laptop's `bm25_v1` wants a re-run whenever that pass next runs on this host, and
until then its SUMMARY is the stale half of a pair this file once recorded as agreeing.

---

### WR-36
**`SOLUTIONS.md` states a §9 control in the present tense against an empty `scmd/model/`.** ·
MINOR · docs · **CLOSED** (2026-08-01)

`references/SOLUTIONS.md:46` (the `xue2025anyorder` row): *"SCMD already holds architecture fixed —
`ScmdConfig.causal` is the only structural difference, with `assert scmd.n_params() ==
ar.n_params()`."*

`scmd/model/` contains `__init__.py` and nothing else. `ScmdConfig`, `n_params` and the assert
exist in exactly one place: the plan's S9 row (plan line 128). The sentence's claim is right as a
*design* fact — the control is specified, and it does predate the paper — but the file's own
standing rule is that rows cite *"the in-repo code that already does the work"*, and its own
warning is that a stale reference *"makes the survey stale, and the next searcher pays for it"*.
A reader grepping for `ScmdConfig` tonight finds only this file claiming it exists. Every other
`file:line` in SOLUTIONS.md resolves — checked this pass: `deps.py`'s `kind == "TermInfo"` at
`:624`, `align.py`'s `lean_atoms` at `:231/:243`, `DumpEnvNames.lean` binding `ci` at `:64` and
reading `ci.isThm` at `:85`, `DumpModuleDecls.lean`'s `ppExpr ci.type` at `:71` — which is why this
one line is worth one clause.

**Verify:**
```bash
grep -n "ScmdConfig.causal" references/SOLUTIONS.md; ls scmd/model/
```
→ `46`, then `__init__.py` only.
**Close by:** one clause in the row — "specified at S9 (plan), not yet code" — or the S9 skeleton
landing, whichever comes first.

**Closed 2026-08-01.** The row now reads *"specified at S9 (plan), not yet code: `scmd/model/` is
empty"* — the first of the two closes the finding offered, since the S9 skeleton has not landed.
"already holds" became "holds" in the same clause, so nothing in the sentence claims present-tense
code any more. The design fact and the priority claim (*"the control predates the paper"*) are
untouched: both were checked correct when the finding was written. Verify now returns the amended
row at `references/SOLUTIONS.md:46` and `scmd/model/` still lists `__init__.py` only, which is
exactly what the row now says.

---

### WR-37
**`gates.toml` has no `[S7b]` section — all seven acceptance clauses are prose-only, including one
the project calls "gated".** · MAJOR · S7b · **CLOSED** — rendering half `13fc7ce`, measured at
`8890d99`; paraphrase half pre-registered by branch `wr/gates-reconciliation`, merged 2026-08-01

**STATUS RECORDED 2026-08-01, after the working thread acted.** `[S7b]` and `[S7b.thresholds]` were
committed in **`13fc7ce`**, and `hypo-bank` reported on node1 only afterwards — so the block's
*"PRE-REGISTERED BEFORE THE MEASUREMENT"* header is now a timestamp and not an assertion, which is
the single act this finding asked for. All five keys were then measured at **`8890d99`** and all five
passed: `hyp.standalone_frac` 0.992639, `hyp.joint_frac` 1.0 at K=64, `hyp.unparseable` 0, plus the
two report-only rows. The *"probe that motivated the number"* sentence is corrected in the same
commit, in the direction this finding pointed — the bar predates the instrument.

**What kept it IN FLIGHT: the paraphrase half.** None of the six paraphrase clauses had a key,
`scmd/data/paraphrase.py` still did not exist, and they therefore remained pre-registerable in
the full sense — a window that closes the moment that file does exist. The account below is the
finding as first written and is left intact.

**Closed at the 2026-08-01 merge of `wr/integration`.** Branch `wr/gates-reconciliation`
pre-registered all six paraphrase clauses in `[S7b.thresholds]` — `nearmiss_inconsistent_max = 0`
restated under its `3698361` timestamp, `paraphrase_equiv_proved_frac = 1.0`,
`paraphrase_planted_negative_rejected = true`, per-operator yield and per-example report-only,
`mixture_endpoint = [0.10, 0.25, 0.65]` with the realised mixture report-only, and
`name_collision_max = 0` — while `scmd/data/paraphrase.py` still does not exist, so the window this
finding held open was used in the full sense WR-11 established rather than lost. All three
`Close by` clauses have now landed.

The plan's S7b row states the acceptance criteria: *"no slot statement is false (the `… : False`
hypothesis-rejection check retained from `xin2024deepseekprover` and already pre-registered as
`nearmiss_inconsistent_max = 0`); every paraphrase REPL-proved equivalent to its original; a planted
NON-equivalent paraphrase rejected; per-operator yield reported; `paraphrase.per_example` and the
realised three-tier mixture reported against the **new** endpoint `(0.10, 0.25, 0.65)`; and no
committed name matches a mathlib constant."* It closes: *"gate it at >= 0.99 standalone elaboration
before `Lp` is frozen or the corpus rebuilt."* CLAUDE.md restates that as *"gated at ≥ 0.99
standalone elaboration"*.

Observed: `grep -n "^\[S" config/gates.toml` lists **39 sections, `[S0]` through `[S18.thresholds]`,
and no `[S7b]`**. `grep -n -i "s7b\|paraphrase\|standalone" config/gates.toml` returns nothing
relevant — its five hits are S4 threshold-table rows and unrelated `0.99` bounds. So:

| clause | key | status |
|---|---|---|
| no slot statement is false | `nearmiss_inconsistent_max = 0`, in `[S7.thresholds]` | **gated**, but see WR-44 |
| every paraphrase REPL-proved equivalent | — | **absent** |
| a planted non-equivalent paraphrase rejected | — | **absent** |
| per-operator yield reported | — | **absent** |
| `paraphrase.per_example` | — | **absent** |
| realised mixture vs `(0.10, 0.25, 0.65)` | — | **absent** |
| no committed name matches a mathlib constant | — | **absent** |
| ≥ 0.99 standalone elaboration | — | **absent**, and called "gated" in two documents |

`tests/unit/test_harness_report.py:397` iterates the sections *present in* `gates.toml`
(`assert g.get("do_not_proceed_if", "").strip()`), so a stage with no section is invisible to the one
test that polices stage gates. Nothing else asserts that the plan's stage list and `gates.toml`'s
agree — searched `scmd/ tests/ tools/ config/`.

Why it matters: this is **WR-34's shape one stage later**, and WR-34 is the finding this project
acted on within hours because pre-registration is the one property that cannot be repaired
afterwards. Calling a bound "gated" in CLAUDE.md and the plan while no key exists is the specific
error WR-33 was about, arriving before the measurement rather than after it.

**Twice overtaken while this edition was written, and the second time by the fix.** Status is
**IN FLIGHT**, not OPEN, and the account below is what the working thread should check rather than a
demand.

*First*, at 15:02:32+01:00, `ff65c29` landed `scmd/lean/hypo.py` and a `hypo-bank --sample` probe
that **measured the ≥ 0.99 clause**: *"ladder standalone over 400 cited premises: 0.9925 [m,
probe]"*. The commit claims nothing from it — *"nothing gated — `Lp` stays unfrozen until the full
pass reports"* — but an instrument now existed where none had.

*Second*, during this file's own trust pass, `[S7b]` and `[S7b.thresholds]` appeared in
`config/gates.toml` at lines 685 and 698. **They are uncommitted** —
`git log --oneline -1 -- config/gates.toml` still returns `3698361` and `git status --short` returns
` M config/gates.toml` — which is the one thing that must change, and change before `hypo-bank`
finishes on node1. Pass 5's rule is explicit and is WR-11's whole subject: *a threshold described as
pre-registered while sitting in an uncommitted file is anchored to nothing.* The section's own
header calls itself *"PRE-REGISTERED BEFORE THE MEASUREMENT, DELIBERATELY (WR-33, WR-34)"*, and
that claim is true only from the commit that carries it.

**What was written is stronger than what this finding asked for**, and the rendering half is
substantively closed: `hyp_standalone_frac_min = 0.99` and `hyp_joint_frac_min = 0.99` are gated,
`hyp_unparseable_max = 0` gates the `⋯`/`✝` markers, `hyp_lp_at_gate` and `hyp_rung_mix` are
report-only with reasons, and the `do_not_proceed_if` has four clauses including *"the rendering
accepted for a slot is not DEFEQ to the premise it claims to present, which is the failure a
parse-only check cannot see"* — a gate against the specific weakness `4d3c289`'s own probe had.
`hyp_joint_frac_min` gates the K-from-K-files property no earlier stage faced.

**Two things remain, and the second is small but worth the line.** (1) **The paraphrase half is
still absent.** The new keys gate GAP-M2-006's rendering sub-step; none of the six paraphrase
clauses from the plan's S7b row has a key — no `paraphrase.per_example`, no equivalence check, no
planted-negative rejection, no per-operator yield, no mixture against `(0.10, 0.25, 0.65)`, no
name-collision check. `grep -n "^hyp_\|^paraphrase" config/gates.toml` returns five `hyp_` keys and
nothing else. `scmd/data/paraphrase.py` still does not exist, so all six are pre-registerable in the
full sense today, exactly as this finding first said. (2) **The comment's self-description is
modest in the wrong direction.** It says *"The laptop probe that motivated the number is a SAMPLE"*
— but `0.99` is in CLAUDE.md at `4d3c289` line 85 and in the plan's S7b row, while
`git log --diff-filter=A -- scmd/lean/hypo.py` returns `ff65c29`. The bar predates the probe, so the
probe cannot have motivated it, and the real timeline is **better** than the comment claims: this is
not a number chosen against a sample, it is a number the plan set before any instrument existed and
`gates.toml` is now recording. Worth correcting because WR-33 taught this project that the exact
shape of a pre-registration claim is the thing readers rely on, and here the file undersells itself.

**Verify:**
```bash
grep -n "^\[S7b\|^hyp_\|^paraphrase" config/gates.toml
git log --oneline -1 -- config/gates.toml; git status --short config/gates.toml
git log --oneline --diff-filter=A -- scmd/lean/hypo.py
git show 4d3c289:CLAUDE.md | grep -n "0.99 standalone"
```
→ `685:[S7b]`, `698:[S7b.thresholds]`, `710:hyp_standalone_frac_min = 0.99`,
`716:hyp_joint_frac_min = 0.99`, `721:hyp_unparseable_max = 0`, `726:hyp_lp_at_gate_report_only`,
`731:hyp_rung_mix_report_only` — and no `paraphrase` key; then
`3698361 S7(M2): the two distractor tiers …` with ` M config/gates.toml`;
`ff65c29 S7b(M1): a premise as a binder type …`;
`85:≥ 0.99 standalone elaboration.** Ledger: reports/gaps/S7b.json`.
**Close by:** the `[S7b]` section **committed**, before `hypo-bank` reports on node1 — that single
act converts the strongest claim in the block from an assertion into a timestamp. Then the six
paraphrase clauses added in the same section, still ahead of `paraphrase.py`; and the
*"probe that motivated the number"* sentence corrected to the real order, since the plan set 0.99
at `4d3c289` and nothing measured it until `ff65c29`.

**Closed 2026-08-01, in three parts — the first the working thread's own.** (1) `13fc7ce`
committed `[S7b]`/`[S7b.thresholds]`, the single act this finding said converts the header's claim
into a timestamp, before `hypo-bank` reported on node1. (2) The paraphrase half is now
pre-registered on branch `wr/gates-reconciliation`, still ahead of `paraphrase.py`, which does not
exist in the tree: `nearmiss_inconsistent_max` restated under its committed name so S7b's own gate
carries clause 1 with its `3698361` timestamp traceable, `paraphrase_equiv_proved_frac = 1.0`,
`paraphrase_planted_negative_rejected = true`, `paraphrase_operator_yield_report_only`,
`paraphrase_per_example_report_only`, `mixture_endpoint = [0.10, 0.25, 0.65]` with
`mixture_realised_report_only`, and `name_collision_max = 0` — gated vs report-only exactly as the
plan's row words each clause, each key with a comment saying why its bound is what it is. (3) The
*"probe that motivated the number"* sentence now states the real order: 0.99 set at `4d3c289`,
`hypo.py` first at `ff65c29`, so the bar predates the instrument and the probe's 0.9925 is a
sample that arrived after it. One deliberate omission, left to the maintainer:
`required_measurements` still lists only the `hyp.*` keys, because adding `paraphrase.*` rows
there would flip a rendering-half S7b report to INCOMPLETE mid-flight — which measurement keys the
stage must produce belongs to the commit that lands `paraphrase.py`.

---

### WR-38
**Nothing evaluates `do_not_proceed_if`, at any stage.** · MAJOR · process ·
**CLOSED** (`test_every_stop_condition_names_a_live_instrument`, the finding's own cheaper option)

The plan's honesty controls make `do_not_proceed_if` the strongest gate a stage has, and
`config/gates.toml` treats it that way — every stage from S0 to S18 carries one, and
`tests/unit/test_harness_report.py:389` states the intent exactly: *"A stage with no
`do_not_proceed_if` has no gate — it has a wish."*

Observed — `grep -rn "do_not_proceed_if" scmd/ tools/ tests/`, every hit accounted for:

- `tools/scoreboard.py:275` copies the string into the report dict.
- `tools/scoreboard.py:404,406` renders it as a markdown blockquote.
- `tests/unit/test_harness_report.py:397` asserts only that the string is **non-empty**.
- `tests/unit/test_harness_report.py:418` content-checks exactly one clause of one stage
  (`"fixed-order AR" in gates["S17"]["do_not_proceed_if"]`).
- the remaining hits are docstrings and comments in `scmd/data/{build,splits,ablate}.py` and two test
  files, where a developer has *hand-mirrored* a clause into a threshold or an assertion.

So enforcement is by convention: a clause binds only where someone separately wrote a matching
threshold key or test. Where that mirroring is done it works well — S8's *"gold-dependency slot
positions are not uniform"* is genuinely backed by `slot_chi2_max` and `slot_obs_over_exp_maxdev`,
and S6's deps-removed clause by `ablate.py:52`. **S7 is the case where it was not done.** Its clause
reads *"near-misses are not FOUR-sidedly REPL-verified"*; the bank is three-sided by the commit's own
account (*"there is no `: False` battery in `scmd/data/nearmiss.py`"*); `reports/S7-M2-dataset.json`'s
`status_reasons` contains the single entry *"measurement nearmiss.per_example failed: 1.776 vs 3.0"*
and no mention of the clause; and `eb55806` committed S8 green past it. The standing test that
substitutes for the clause still encodes the **old** requirement —
`tests/unit/test_data_measure.py:156`: *"The `do_not_proceed_if`: a near-miss that is not
three-sidedly verified is not a near-miss"* — so `3698361`'s amendment to four-sided changed the
gate's text and nothing that reads it.

**Severity, resolved visibly** because this finding sits exactly on the line the skill warns about.
It reads **BLOCKER** under *"trips a `do_not_proceed_if`"* and **MINOR** under *"the work is right
and the record of it is not"*. Filed **MAJOR**: the clause actually tripped governs the `near-miss`
tier, withdrawn at S7b, so nothing is blocked today and calling it a BLOCKER would be theatre. But
the mechanism is not stage-local and does not go away — it is live for S9 through S18, including
S17's *"No exceptions — this is the 2.4-day spend"* and the R4 gate the whole project is downstream
of. A clause that only binds when someone remembers to mirror it is a wish for exactly as long as
nobody checks, and this is the first time the check has been run.

Why it matters: `status` being **computed, never authored** is the project's central honesty control,
and `SCOREBOARD.md` says so in its own header. `do_not_proceed_if` is the one part of a stage gate
that is authored and never computed — the exception sits inside the mechanism built to prevent
exceptions.

**Verify:**
```bash
grep -rn "do_not_proceed_if" tools/scoreboard.py tests/unit/test_harness_report.py tests/unit/test_data_measure.py
```
→ `scoreboard.py:275` (copy), `:404,406` (render); `test_harness_report.py:389,397` (non-empty),
`:418` (one stage); `test_data_measure.py:156` (*"three-sidedly"*).
**Close by:** either machine-checkable clauses (each `do_not_proceed_if` decomposed into named keys
that `compute_status` evaluates, so a tripped clause lands in `status_reasons`), or — the cheaper
honest option — a test asserting every clause names at least one key or test id that exists, so a
clause amended without an instrument turns the suite red. Updating `test_data_measure.py:156` to
four-sided is necessary either way and is not sufficient on its own.

**Closed 2026-08-01, on branch `wr/gates-reconciliation`, by the cheaper honest option — with the
stronger one recorded as the future direction, in the test's own docstring.** The convention is now
enforced: `test_every_stop_condition_names_a_live_instrument` (in `test_harness_report.py`, beside
the non-emptiness check it strengthens) asserts every stage's clause names at least one
backtick-quoted identifier resolving to a key in that stage's own `[thresholds]` or to a test
function under `tests/`. Run against the gates file as it stood one commit earlier, the test fails
**19 of 21 stages** — every clause except S7's and S7b's named nothing resolvable — which is the
measure of how much enforcement-by-convention was a wish; all 21 clauses were brought into
conformance in the same commit, each pointing at instruments that already existed (`slot_chi2_max`,
`resume_bitwise`, `test_a_timeout_poisons_the_session`, …), so the edits added pointers, not
gates. S17's pinned *"fixed-order AR"* phrase is untouched and `test_harness_report.py:418` still
passes. `test_data_measure.py:156`'s docstring no longer encodes the dead three-sided requirement —
it now names the restated `[S7]` clause, the WR-38 mechanism, and why the row-level check outlives
the tier; the stale quote at the head of `test_int_data_nearmiss.py` is corrected the same way.
Committed reports were not re-emitted: they embed the clause text they were generated against, and
`tools/scoreboard.py verify` re-derives all ten at EXIT=0.

---

### WR-39
**GAP-M2-003 was not superseded with its two siblings, and still says it blocks a green S8.**
· MINOR · S7→S8 · **CLOSED** (2026-08-01)

`737ce03` states the disposition rule and states it well: GAP-M2-004 and GAP-M2-005 *"move to
`superseded-at-S7b` — NOT closed, because nothing was repaired, and NOT dropped, because they are
correct measurements of the construction being abandoned. The distinction is the whole point of the
ledger."*

Observed — the rule was applied to two of the three near-miss gaps:

| gap | measures | state at HEAD | `blocks` |
|---|---|---|---|
| GAP-M2-004 | `nearmiss.per_example` 1.776 | `superseded-at-S7b` | `['S8']` |
| GAP-M2-005 | realised mixture off by 0.2618 | `superseded-at-S7b` | `[]` |
| **GAP-M2-003** | **near-miss mutant names 82.9% suffixed** | **`open-inherited-from-S7`** | **`['S8']`** |

GAP-M2-003 measures the same withdrawn construction as its siblings — the *names of near-miss
mutants*, generated by `mutant_name` from operators that no longer exist — and is moot twice over
under S7b, which withdraws the tier **and** randomises every slot name, making the suffix tell
unexpressible rather than merely unmeasured. Yet it still reads `open-inherited-from-S7`, and both
committed reports render it as live work: `reports/S7-M2-dataset.md:61` and
`reports/S8-M2-dataset.md:53`, the latter adding *"S8 owns it because S8 samples the slots"* — of a
stage committed green. CLAUDE.md:131 says *"GAP-M2-003, and S8 must act on it"* in the present tense.

Searched for any disclosure: `grep -rn "GAP-M2-003" scmd/ tests/ tools/ config/ reports/*.md
CLAUDE.md whitepaper.md references/` returns ten hits, all restating it as open — including
`references/lean/OPEN.md:21` and `references/lean/notes/naming-convention.md`, which exist to serve
it. Nothing anywhere records that the tier it measures was withdrawn.

Why it matters: it is small but it is precisely the failure mode the supersession vocabulary was
invented to prevent, applied inconsistently within a single commit. A reader takes `blocks: ['S8']`
literally — the ledger is the machine-readable half of the evidence chain — and either does work
that cannot apply or concludes the ledger's `blocks` field is decorative. GAP-M2-004 keeping
`blocks: ['S8']` while marked superseded has the same smell in milder form.

**Verify:**
```bash
python -c "
import json
for f in ('S7','S8'):
    for g in json.load(open(f'reports/gaps/{f}.json')):
        if g['id'].startswith('GAP-M2-00'): print(f, g['id'], g['state'], g['blocks'])"
```
→ `S7 GAP-M2-004 superseded-at-S7b ['S8']` · `S7 GAP-M2-003 open-measured-at-S7 ['S8']` ·
`S7 GAP-M2-002 open-measured-at-S7 []` · `S8 GAP-M2-005 superseded-at-S7b []` ·
`S8 GAP-M2-003 open-inherited-from-S7 ['S8']`.
**Close by:** GAP-M2-003 moved to `superseded-at-S7b` with a `superseded_by` clause naming name
randomisation, `blocks` emptied on it and on GAP-M2-004, S7 and S8 re-emitted, and CLAUDE.md:131's
sentence retired — or, if some part of it survives the redesign (a randomised name still needs a
suffix distribution that does not betray its tier), that part restated as a *new* gap against
`paraphrase`, which is a different claim and deserves its own id.

**Closed 2026-08-01.** GAP-M2-003 is `superseded-at-S7b` in both ledgers with a `superseded_by`
clause naming name randomisation — moot twice over, since the tier is withdrawn AND no slot name is
derived from an original any more — and `blocks` is emptied on it in both files and on GAP-M2-004
in S7's. The Verify block now returns `superseded-at-S7b []` on every near-miss row. Both reports
carry the change: S7 via the render-only propagation WR-40's closure describes (node1 owns its
lean+measure tiers and is mid-pass), S8 the same way rather than by re-emission, because a
laptop re-emission is no longer clean — `tests/unit/test_data_hyp_measure.py` (measure tier,
landed with S7b) fails hard without `corpus/hypo_v1/hypo.jsonl`, which exists only on node1, so an
honest `unit,cpu,measure` run here would go RED on a missing S7b artifact and an `unit,cpu` run
would drop the committed measure attestation. The maintainer's clean re-emission, after the
rendering pass finishes, is `make report-S8` on a host holding the S7b hypo bank — node1, or this
laptop once `hypo_v1` is synced (the target merges `assemble_v1/measurements.json` and passes
`GAPS=reports/gaps/S8.json` itself).
The surviving concern is recorded inside the supersession prose rather than as a new id, as the
Close-by allowed: a randomised name still has a suffix distribution, and it must match the
cited-premise population (7.35% suffixed — `naming-convention`), or the suffix is the tell with the
opposite sign; that constraint belongs to S7b's acceptance. CLAUDE.md's *"and S8 must act on it"*
sentence is retired, its supersession paragraph now lists all three siblings, and
`references/lean/notes/naming-convention.md`'s consumer header records the handover to the
randomised-name generator. The durable half is
`test_the_committed_report_carries_the_gap_ledger_it_was_emitted_from` in
`tests/unit/test_reports_gap_prose.py`: embedded gaps must equal the stage's ledger for every stage
that has one — red against HEAD's S8 drift (*"S8-M2-dataset.json embeds a different gap list than
gaps/S8.json"*), green after, so the next ledger edit that is not propagated is a failing test
rather than a sixth-edition finding.

---

### WR-40
**The committed S7 report contradicts itself on BM25, and CLAUDE.md propagates the losing half.**
· MINOR · S7 · **CLOSED** (2026-08-01)

The project's re-derivability discipline rests on `tools/scoreboard.py verify`, which re-derives each
`.md` from its `.json` and recomputes `evidence_id`. `3698361` records that the BM25 sweep was
re-measured after the retrieval-hard query defect was fixed: *"Re-measured: mean_rank_true_deps
10,001 -> 8,698 over 135,694 eligible targets."*

Observed, all four numbers from the **same committed report**:

| where | figure |
|---|---|
| `reports/S7-M2-dataset.md:45` — the measurement row | `bm25.mean_rank_true_deps` **8698.15**, recall@10 **0.2356** |
| `:42` — `bm25.grid` at `"20.0/1.0"` | **8698.15** ✓ agrees |
| `:62` — GAP-M2-002's summary, same JSON | *"11,028 at k1=2, 10,311 at 6, 10,131 at 10, 10,001 at 20"*, recall@10 **0.1965** |
| `:40` — `bm25.discriminability_gap` | gold **32.6674** against **54.4892**, gap −21.8217 |

The gap summary's series matches **no column** of the grid printed twenty lines above it: at `b=1.0`
the committed grid reads 9397.47 / 8901.03 / 8782.84 / 8698.15 for `k1` = 2 / 6 / 10 / 20. It is the
pre-fix measurement, carried unchanged into the commit that re-measured it. CLAUDE.md:137 repeats
the stale series verbatim, and CLAUDE.md:141 quotes *"gold 23.77 against 39.47"* — a pair matching
neither the committed report (32.6674 / 54.4892) nor the laptop artifact (32.377 / 55.566) nor its
`discriminability_default` variant (21.2562 / 36.2488). That last part is **WR-35**, which stays open
as the narrower half of this.

Why it matters, beyond the numbers: `verify` catches drift *between* the `.json` and the `.md` and
recomputes the `evidence_id` over both — which is why the contradiction survives at `EXIT=0`. Prose
carried inside the `.json` (gap `summary` and `fix` strings, row `source` strings) is authoritative
by fiat and is never checked against the measurements sitting beside it in the same file. GAP-M2-002
is the demonstration that the two can disagree by 15% and ship green. And CLAUDE.md is the file the
project instructs every session to read first, so the losing half is the half in front of the next
reader.

**Verify:**
```bash
grep -o '"20.0/1.0": [0-9.]*' reports/S7-M2-dataset.md
grep -o 'bm25.mean_rank_true_deps` | [0-9.]*' reports/S7-M2-dataset.md
grep -o '11,028 at k1=2[^.]*' reports/S7-M2-dataset.md
grep -o 'gold premises score [0-9.]* against [0-9.]*' reports/S7-M2-dataset.md
grep -n "10,001 at 20\|23.77 against 39.47" CLAUDE.md
```
→ `8698.15` · `8698.15` · the 11,028 series · `gold premises score 32.6674 against 54.4892` ·
CLAUDE.md `137` and `141`.
**Close by:** GAP-M2-002's summary re-derived from the shipped grid and S7 re-emitted; CLAUDE.md's
BM25 paragraph brought to the committed figures. The durable half is a check that a gap `summary`
quoting a measurement key's value agrees with that key — or, failing that, a rule that gap prose
cites keys rather than restating numbers.

**Closed 2026-08-01.** GAP-M2-002's summary in `reports/gaps/S7.json` is re-derived from the
shipped grid — 9,397 / 8,901 / 8,783 / 8,698 at `k1` = 2/6/10/20, `b=1.0`, each figure labelled to
`bm25.grid` — and the head/tail disagreement restated from the re-measured artifact: recall@10
peaks at `k1=3.0` (0.2609) against 0.2356 at the selected 20, so the disagreement survives the
query fix with different numbers. The ledger was propagated into `reports/S7-M2-dataset.{json,md}`
through `tools/scoreboard.py`'s own `compute_status`/`render_md`/`evidence_id` machinery — the
gaps array replaced from its hand-maintained source, measurements and provenance untouched, status
still RED, `verify` EXIT=0 — because a full S7 re-emission needs node1's lean+measure artifacts and
node1 is mid-pass; the clean re-emission there, once the rendering pass finishes, is
`make report-S7`. The same propagation carried GAP-M2-004's already-committed supersession into
the report for the first time. CLAUDE.md's BM25 paragraph now carries the committed figures with
their parameterisation and its "trust the report over this paragraph" caveat is retired;
`references/notes/meng2009relevance.md` had quoted the same stale series and is updated with it.
The durable half is `tests/unit/test_reports_gap_prose.py`: a gap-prose `N at k1=K` series must
agree with `bm25.grid` in the same report (±1, the rounding width), and a `falls to X at the
selected k1=K` recall claim must agree with the `recall@10` the measurement row itself states —
both checked in the embedded gaps AND the ledgers, both red against the pre-fix prose
(*"prose says 11,028 at k1=2, the grid beside it says 9397.47"*), green after. The general form the
Close-by names first — any gap number checked against any key — is not implementable without false
positives, because gap prose legitimately restates numbers no measurement key carries (operator
yields, premise counts, per-suffix rates); the two idioms that actually failed are pinned instead,
and the ledger↔report equality check lands with WR-39.

---

### WR-41
**The bank's published candidate denominator silently excludes 941 unlabelled failures.**
· MINOR · S7 · **CLOSED** (2026-08-01)

S7's own stated lesson, from `3698361`: every alternative in the battery ends `| sorry`, *"which also
turns 'unproved' and 'did not elaborate' into a count (errors, sorries) instead of a match on Lean's
message text."* The commit reports *"486,139 commands, 225,012 candidates, 128,911 verified over
45,300 premises"*, and GAP-M2-004's `fix` field builds on it: *"50,388 of 225,012 candidates (22.4%)
died `ill-formed` at side 1."*

Measured fresh from the artifact this pass, on node1, classifying every mutant's `reason` against the
six codes the pipeline emits:

| bucket | count |
|---|---|
| `ok` | 83,129 |
| `ill-formed` | 50,388 |
| `ok-eq-na` | 45,782 |
| `provable` | 37,353 |
| `repl-error` | 6,107 |
| `equivalent` | 2,253 |
| **classified total** | **225,012** ← the published figure |
| **unlabelled — a raw Lean error payload as the `reason`** | **941** |
| **true total** | **225,953** |

The 941 carry strings like `context: [{'severity': 'error', 'pos': …, 'data': 'unexpected
identifier; expected command'}]` in place of a code — the exact shape the `| sorry` design was meant
to eliminate, surviving in the one field that classifies the outcome. Consequences are small and
uniform: `reject_frac` is **0.4271** on the classified subset against **0.4295** on the true set, and
"22.4% ill-formed" is 22.39% against 22.30%. The accepted counts are unaffected and re-derive
exactly (128,911 / 45,300 / 10,798 chunks / 0 not-ok).

Why it matters: not for the withdrawn tier, where the consequence is nil — for what reuses it. S7b's
`paraphrase` tier is *S7's side 3 inverted*, running the same battery through the same `reason`
field, and its acceptance criterion is *"every paraphrase REPL-proved equivalent to its original"*.
A denominator that silently drops 0.42% of attempts into an unnamed bucket is the difference between
"every" and "every one we managed to classify". The `equivalent` count of **2,253** that S7b's supply
argument rests on comes from this same histogram, so the instrument is load-bearing for the redesign
even though the tier is not.

**Verify:**
```bash
ssh node1 '~/miniconda3/envs/scmd/bin/python - <<PY
import json
CODES = {"ok", "ok-eq-na", "ill-formed", "provable", "repl-error", "equivalent"}
hist, unlabelled, chunks, bad = {}, 0, 0, 0
for line in open("/data/scmd/data/nearmiss_v1/nearmiss.jsonl"):
    r = json.loads(line); chunks += 1; bad += not r["ok"]
    for m in r["mutants"]:
        reason = m.get("reason")
        if reason in CODES: hist[reason] = hist.get(reason, 0) + 1
        else: unlabelled += 1
print("chunks", chunks, "not-ok", bad)
print("classified", sum(hist.values()), sorted(hist.items(), key=lambda x: -x[1]))
print("unlabelled", unlabelled, "total", sum(hist.values()) + unlabelled)
PY'
```
→ `chunks 10798 not-ok 0` · `classified 225012 [('ok', 83129), ('ill-formed', 50388), ('ok-eq-na',
45782), ('provable', 37353), ('repl-error', 6107), ('equivalent', 2253)]` · `unlabelled 941 total
225953`.
**Close by:** a terminal reason code for the unclassified bucket (it is a parse failure of the
generated command, distinct from `ill-formed` and from `repl-error`), the denominator restated as
225,953 wherever it appears, and — the part that carries forward — the paraphrase driver asserting
that every mutant's `reason` is a member of the code set, so an unlabelled outcome is a red test
rather than a silent exclusion.

**Closed 2026-08-01.** The bucket has its terminal code: `CONTEXT_FAILED = "context-failed"` in
`scmd/data/nearmiss.py`, beside a closed `REASON_CODES` set of all eight outcomes. The contract is
asserted at three layers — `NearMissVerdict.__post_init__` refuses a payload as a `reason`,
`nearmiss_one` asserts membership on every row it emits (its context-failure row now writes the
code with the payload in `detail`, and its exception path writes plain `repl-error` instead of
`repl-error: <ExcName>`), and `terminal_reason` classifies at read time, grandfathering exactly the
two legacy shapes the shipped bank contains and RAISING on anything else — so `summarise_bank`
over a future artifact with an unnameable outcome is a crash, not a smaller denominator. The
shipped bank re-derives exactly under the new classifier: 225,012 classified candidates + 941
`context-failed` = 225,953 rows, accepted 128,911 over 45,300 premises unchanged, `reject_frac`
0.4271 and every `by_reason` count identical, verified over the laptop's byte-identical copy of
`nearmiss_v1/nearmiss.jsonl` (chunks 10,798 / not-ok 0, matching this finding's node1 Verify).
`reject_frac` deliberately keeps its candidate denominator — a context failure is an attempt that
produced no candidate, not a candidate that failed a side — and the restatement is in the prose
that publishes it: `as_dict` now exposes `n_rows`, the `nearmiss.reject_frac` source states the
full row count beside the candidate count, the `nearmiss.per_example` source derives its
`ill-formed` share instead of hand-typing "22.4% of the 225,012", and GAP-M2-004's ledger `fix`
reads *"50,388 of the artifact's 225,953 rows (22.3%)"* with the split stated. The ledger is
propagated into the committed S7 `.json`; the two `225,012` strings still visible in the committed
`.md` are measurement `source` prose from the node1 emission and will correct themselves on
`make report-S7` there, since the emitter now derives them. New unit tests (4, in
`test_data_nearmiss.py`) pin the code set, the two grandfathered shapes, the constructor assert
and the read-time raise; the 14 REPL-backed integration tests still pass against the changed
driver. **Carried forward, unbuilt:** `paraphrase.py` does not exist yet — when it is written it
MUST reuse `REASON_CODES` (or its own closed set) and assert membership on every row it emits,
exactly as `nearmiss_one` now does; the requirement is stated on `REASON_CODES`'s own docstring
where the S7b author will read it.

---

### WR-42
**`737ce03` disclaims a lean run its own tree records — 23 probe tests green, uncredited.**
· MINOR · S7b · **CLOSED** (`references/lean/INDEX.md` records 835p · 0f · 23 probe tests ·
hyperlolipop 10:42:36Z; `737ce03` immutable)

The project's rule is that a skipped Lean test is *"exactly the evidence a commit claims to carry,
so it must never pass silently"*. `737ce03`'s trailer applies that rule to itself and, unusually,
errs toward under-claiming: *"the lean tier was not re-run after `scmd/lean/probes.py` entered the
tree, so this commit does not attest it"*, and in the body, *"the lean tier was last green at 798
passed BEFORE those files appeared, and I did not re-run it."*

Observed: `reports/_raw/2026-08-01T104236Z-hyperlolipop.json` — started **10:42:36Z**, one hour
thirty-five minutes *before* the commit's 12:17:27Z — ran tiers `['unit', 'cpu', 'lean']` at
`eb558067` **dirty** and reports **835 passed, 0 failed**, of which **23** are
`tests/integration/test_int_lean_probes.py` (22 probes plus
`test_the_recorded_replies_were_produced_by_this_registry`). Two further lean-only sessions at
10:40:13Z and 10:53:09Z ran the same 23, all passing. `probes.py` was demonstrably in the tree: the
tests could not have collected otherwise.

**The narrower reading, which is the fair one.** The commit's scoping sentence — *"that code is
committed on its author's evidence, not on mine, and the Tests line says only what I ran"* — is
defensible and is the reason this is MINOR rather than a misattestation. What is not defensible is
the factual clause: the lean tier **was** re-run after `probes.py` entered the tree, by the tree's
own record, and the accurate statement is *"I did not re-run it; the references pass did, at
10:42:36Z, 835 passed."* The distinction matters because the two sentences license different
conclusions — one says the evidence does not exist, the other says it exists and belongs to someone
else.

Why it matters: the effect is a green that is real and invisible. `SCOREBOARD.md` has no S7b row (no
report, correctly — nothing was measured), so the only place the probe suite's status could be
recorded is a commit trailer, and the trailer disclaims it. `references/lean/INDEX.md` tells readers
a failing probe is *"a fact about Lean having changed"* — a claim that needs the suite to have run
somewhere a reader can find. Today it ran and nothing points at it.

**Verify:**
```bash
python -c "
import json
d=json.load(open('reports/_raw/2026-08-01T104236Z-hyperlolipop.json'))
print('started', d['started_at'], '| tiers', d['tiers_executed'], '| sha', d['git_sha'][:8])
print('passed', sum(1 for r in d['results'] if r['outcome']=='passed'),
      '| failed', sum(1 for r in d['results'] if r['outcome']=='failed'),
      '| probe tests', sum(1 for r in d['results'] if 'test_int_lean_probes' in r['nodeid']))"
git log -1 --format='%cI' 737ce03
```
→ `started 2026-08-01T10:42:36Z | tiers ['unit', 'cpu', 'lean'] | sha eb558067` ·
`passed 835 | failed 0 | probe tests 23` · `2026-08-01T13:17:27+01:00`.
**Close by:** one line wherever the probe suite's status is claimed — the commit is immutable, so
this closes in `references/lean/INDEX.md` or the next stage report — naming the session
`2026-08-01T104236Z-hyperlolipop` and its 835/0. Note `reports/_raw/` is gitignored, so a session id
is a pointer to a host-local file; the durable form records the count and the host, not just the id.

**Closed 2026-08-01, in the durable form the `Close by` specified.** The session file's numbers
were re-verified first with this finding's own `Verify` command — `started 2026-08-01T10:42:36Z ·
tiers ['unit', 'cpu', 'lean'] · sha eb558067 · dirty True · 835 passed · 0 failed · 23 probe
tests` — and `references/lean/INDEX.md` now carries a *"Probe suite last verified green"* paragraph
directly under the sentence that needed it (*"a failing probe is a fact about Lean having
changed"*), recording the timestamp, host, tiers, tree sha, both counts and the 22-probes-plus-
registry-check composition, with the reason the counts are written out: `reports/_raw/` is
gitignored, so the session id alone is readable only on the producing host. `737ce03` is immutable
and its disclaimer stands in history; the green it disclaimed is now credited where the probe
contract is stated. The paragraph names this finding, so a future edition can trace why it exists.

---

### WR-43
**`eb55806`'s `Tests:` trailer says 689 passed; no session on either host reports 689.**
· MINOR · S8 · **CLOSED** (`scoreboard.py trailer` + a commit-msg counts check; `eb55806` itself
immutable)

`.githooks/commit-msg` enforces the trailer's shape; the plan's honesty controls make its *content*
a claim about a session that ran. `eb55806` claims *"689 passed · 0 failed · 0 xfailed · 0 xpassed,
tiers executed: unit, cpu, measure"*.

Observed: the S8 report's totals are **758 passed, 0 failed, 59 not-run** — `unit` 638, `cpu` 103,
`measure` 17 — and `SCOREBOARD.md` renders `758p 59nr`. The report's provenance names one run,
started `2026-08-01T05:09:05Z`, and `reports/_raw/2026-08-01T050905Z-hyperlolipop.json` reports
exactly 758 passed / 0 failed / 59 not-run over `['unit','cpu','measure']` at `3698361`-dirty. A scan
of all 264 laptop sessions for a 689-passed total returns **the empty list**; node1 holds 30 sessions
and was not the S8 host. The tier list in the trailer is right and only the count is wrong, so this
is a transcription defect rather than a different session being cited.

Why it matters: it is the third instance of one class — WR-16 (counts from one session under
another's timestamp) and WR-22 (a commit attesting a session that did not produce its report) are the
first two, and both are recorded in this file as MINOR. Three instances make it a pattern rather than
a slip, and the pattern is that the `Tests:` line is hand-copied while everything around it is
generated. `reports/_raw/` being gitignored means a reader cannot check the trailer from a clone at
all — only from the host that ran it — which is what makes a wrong count durable.

**Verify:**
```bash
python -c "import json;d=json.load(open('reports/S8-M2-dataset.json'));print(d['tests']['totals'], {k:v['passed'] for k,v in d['tests']['by_tier'].items()})"
git log -1 --format=%B eb55806 | grep -n "passed"
python -c "
import json,glob
hits=[p for p in glob.glob('reports/_raw/*.json')
      if sum(1 for r in (json.load(open(p)).get('results') or []) if r.get('outcome')=='passed')==689]
print('laptop sessions with 689 passed:', hits)"
```
→ `{'errors': 0, 'failed': 0, 'not_run': 59, 'passed': 758, …} {'cpu': 103, 'measure': 17, 'unit': 638}` ·
`61:Tests:      689 passed · 0 failed · 0 xfailed · 0 xpassed` · `laptop sessions with 689 passed: []`.
**Close by:** the durable fix is to generate the `Tests:` block from the report rather than type it
— `tools/scoreboard.py` already holds every field the trailer needs. Failing that, a `commit-msg`
hook check that the claimed totals match the named report's `tests.totals`, which would have caught
all three instances of this class.

**Closed 2026-08-01, both halves of the `Close by` rather than either.** Generation:
`scoreboard.py trailer` prints the whole block from the report's own totals, and `emit` now ends by
printing the same block (WR-22's closing paragraph has the shape). Enforcement:
`.githooks/commit-msg` calls `scoreboard.py trailer-check`, which fires only when the commit
STAGES the report its `Report:` trailer names — the exact shape of this defect — and then requires
the message to state that report's passed count (and its failed count when non-zero) somewhere in
the message. Deliberately lenient beyond that: the `Tests:` line may lead with the committing
session's own counts, and a commit citing an unchanged report is never examined, so the S7b design
commits (`737ce03`…`3605d52`, which name `reports/S8-M2-dataset.md` beside a 798-passed unit/cpu
session) pass untouched. Replayed over the whole history: 13 commits staged the report their
trailer names, `eb55806` alone flags — for exactly the 689-against-758 this finding records — and
every honest commit passes. A mismatch exits 2 and prints the expected count; anything the check
cannot judge (no `Tests:` line, no staged report, unparseable JSON, tooling failure) stays silent,
so a false positive cannot block a commit. `eb55806` itself is immutable and stays wrong; the class
is caught by construction from here on. Pinned by six unit tests in
`tests/unit/test_harness_report.py` (`test_trailer_check_*`, `test_strip_commit_comments_*`,
`test_render_trailer_*`).

---

### WR-44
**`gates.toml` has not moved since `3698361` and now lags the S7b withdrawal.** · MINOR · S7b ·
**CLOSED** (branch `wr/gates-reconciliation`, same commit as WR-37's paraphrase half)

`737ce03` withdrew `refuted_frac` with the tier it served, and stated why: *"it certified statements
asserted to be FALSE, and no slot is now false."* CLAUDE.md carries the same sentence. It also states
what survives: *"`xin2024deepseekprover`'s hypothesis rejection … is retained and pre-registered"*.

Observed: `git log --oneline -1 -- config/gates.toml` returns **`3698361`** — the file has not been
touched by either S7b commit. At HEAD, therefore:

- `nearmiss_refuted_frac_report_only = true` is still at `config/gates.toml:671`, a pre-registered
  key for a quantity the design has withdrawn.
- `[S7]`'s `do_not_proceed_if` still requires near-misses to be *"FOUR-sidedly REPL-verified"* and
  still describes *"a near-miss … whose own binder set is inconsistent"* — a construction no longer
  built.
- the comment block over `nearmiss_inconsistent_max` — the key CLAUDE.md and the plan both say is
  **retained** for `paraphrase` — justifies it entirely in terms of `drop_hypothesis` /
  `weaken_hypothesis` / `strengthen_hypothesis`, three operators that no longer exist. Its stated
  rationale ("a mutated binder set can be INCONSISTENT") no longer describes anything the pipeline
  does, while its new rationale (a paraphrase with an inconsistent binder set is still a degenerate
  fact in a slot) appears only in the commit message and CLAUDE.md.

Why it matters: this is rule 9's third kind of gap — work that is correct but recorded where the
evidence chain cannot see it. The *design* is clear and consistently stated across three documents;
the pre-registration file, which is the one machine-read surface and the one a future reader is told
records "every gate that has moved", contradicts all three. A retained key whose stated reason has
evaporated is also the weaker form of pre-registration: it survives as a number without an argument,
and the argument is what stops it being renegotiated later. Distinct from **WR-37**, which is about
keys that do not exist; this is about keys that exist and now describe the wrong thing.

**Verify:**
```bash
git log --oneline -1 -- config/gates.toml
grep -n "nearmiss_refuted_frac_report_only" config/gates.toml
grep -n "FOUR-sidedly" config/gates.toml
```
→ `3698361 S7(M2): the two distractor tiers …` · `671:nearmiss_refuted_frac_report_only = true` ·
`615:True dependencies appear in any row's hard-negative list; or near-misses are not FOUR-sidedly`.
**Close by:** the same commit that adds `[S7b]` (WR-37) reconciling `[S7]`: `refuted_frac` removed
with a line saying it was withdrawn rather than deleted silently, the `do_not_proceed_if` restated
against the tiers that exist, and `nearmiss_inconsistent_max` either moved to `[S7b.thresholds]` or
kept in place with its paraphrase rationale written beside it. A row in the pre-registration-changes
table for the removal, since that table's own standing rule is that **removing** a threshold is the
change least visible as a number.

**Closed 2026-08-01, on branch `wr/gates-reconciliation`, in the commit that completes WR-37 — as
the `Close by` asked.** `nearmiss_refuted_frac_report_only` is removed with a withdrawal note left
in its place and row 10 in the pre-registration table; `[S7]`'s `do_not_proceed_if` now gates only
the two BM25 keys that still measure anything and records the withdrawal of the four-sided clause
explicitly rather than deleting it; and `nearmiss_inconsistent_max` takes the *kept in place*
option — its `3698361` timestamp stays traceable, its comment block now carries the live paraphrase
rationale, and the three dead operators appear only as the thing the original comment justified the
key by. It is additionally restated in `[S7b.thresholds]` under the same name, so the stage that
will actually measure it carries it too. Verified after the change:
`grep -n "nearmiss_refuted_frac_report_only" config/gates.toml` returns only the withdrawal note,
and `tools/scoreboard.py verify` is EXIT=0 with a ⚠ stale-gate warning against the committed S7
report — the drift channel doing what it exists to do: the report attests a gate that has since
legitimately moved, and re-running the stage is the recorded fix, not a re-emission.

---

## Checked and found sound — do not re-litigate

Recorded so the next reviewer does not spend the time twice. The first seven are from the sixth
edition and cover S7, S8 and the two S7b design commits; the next eight are from the fifth and cover
the in-flight S7 work and the 2026-08-01 references pass; the following six are from the fourth and
cover S4–S6.

- **The whitepaper's v1.2 amendment discipline is clean, including where it had most reason not to
  be.** `737ce03` rewrote §7.1 to withdraw a tier the paper had described as its novel contribution.
  Diffed against the frozen `references/whitepaper.v1.1.orig.md`: 261 changed lines, 20 removals, and
  `grep -c "^<.*\[m\]"` returns **0** — not one `[m]` figure altered or deleted. Every new figure
  arrives as a new line carrying its own `[m]`. And Appendix B (`whitepaper.md:1203`) records the
  error rather than the correction: *"Cited in v1.1 as the near-miss operation with the **inverse**
  test; v1.2 withdrew that tier and read the precedent the right way round."* A paper that quietly
  fixed a misreading would look identical in every other respect.
- **`wu2025alchemy`'s 110k→6M reproduces verbatim from the archived PDF**, so the claim the whole
  redesign is argued against is sound. `pdftotext -q references/pdf/2410.15748.pdf - | grep -n
  "110k\|6M\|110,657"` → line 26 *"from 110k to 6M"*, line 86 *"110,657 to 6,326,649"*. Checked
  against the PDF and not against a search, per the rule that exists because a web summary once
  misreported a constant by 13 orders of magnitude.
- **The S7 bank re-derives from the artifact exactly.** Independently recomputed from
  `/data/scmd/data/nearmiss_v1/nearmiss.jsonl` on node1: **10,798** chunks with **0** not-ok,
  **128,911** accepted mutants, **45,300** distinct premises carrying one, and `equivalent` = **2,253**
  — the figure S7b's paraphrase-supply argument rests on. Every headline in `3698361` matches to the
  unit. (The candidate *denominator* does not; that is WR-41, and it is the only thing in the bank's
  reporting that moved under checking.)
- **The 1.776 decomposition is arithmetically exact in both directions**, which is worth stating
  because a failing gate's explanation is exactly where a plausible-sounding mechanism goes
  unchecked. `2.6083 × (1 − 0.3191) = 1.7760` reproduces `nearmiss.per_example` from the
  with-deps mean and the zero-dep fraction; `1.776 / 0.5185 = 3.4253` reproduces the commit's
  claimed *"~3.43 at full premise coverage"*. Two independent decompositions of the same shortfall,
  both closing.
- **`nearmiss_per_example_min = 3` was not moved, and S7 was committed RED instead.** This is the
  most pressure the WR-20 discipline has been under: the gate was missed by 41%, the stage was the
  last before a green run of S8, and the threshold had a defensible re-reading available (the strict
  "mutation of THIS target's dependencies" reading caps the achievable mean below 3 on a corpus a
  third of which has no dependency). The re-reading is recorded in GAP-M2-004 as *"a decision, not a
  bug, and it is recorded rather than taken here"*, and the number stayed. `SCOREBOARD.md` carries
  the RED.
- **The shard re-derives.** `manifest.json` on node1: `corpus_id 6776fcb5c8fd452181f17b19…`,
  `n_examples 160654` — matching CLAUDE.md's short form and S6's committed figure.
- **S7's commit trailer matches a real node1 session.** `reports/_raw/2026-08-01T044135Z-node1.json`
  (host-local; `reports/_raw/` is gitignored) started 04:41:35Z for 575.65 s, and the report's
  provenance names the same run with tiers `unit(571) cpu(103) lean(59) measure(13)` = **746**,
  attesting repl `0cc6026` and mathlib `fabf563a7c95`. The trailer's counts, tiers, host and
  attestation all check out — which is what makes WR-43's S8 trailer stand out rather than read as
  house style.

- **The two hosts' BM25 artifacts agree to the last digit.** `bm25_v1/SUMMARY.json` on hyperlolipop
  (23:06Z) and node1 (00:56Z) were produced independently and report identical values on every
  field checked: `mean_rank 10000.95`, `gap −23.189`, `hard_over_random 51.6929`,
  `gold_in_hard 0`, seed 0, 2,000 queries. The pass is deterministic and host-independent — a
  stronger property than any gate asks for, and it is what makes WR-35's mismatched prose stick
  out.
- **Every committed `[S7]` gate the code claims, it meets non-vacuously.**
  `bruteforce_max_abs_err 2.84e-14` against the 1e-9 tolerance over 1,935 pairs;
  `gold_in_hard_negatives = 0` over a real population (30,912 hard negatives across 1,932 targets,
  6,724 gold pairings — the zero is counted, not implied); the idf clamp is implemented
  (`Bm25Params.idf_floor`) and its worth measured rather than asserted (4 of 198,322 terms).
- **GAP-M2-002's ledger re-derives from the artifact.** `reports/gaps/S7.json` says recall@10 peaks
  at `k1=3.0` (0.2211) and falls to 0.1965 at the selected `k1=20`; recomputed from
  `SUMMARY.json`'s grid, the argmax over `recall_at_10` is exactly `k1=3.0, b=1.0, 0.2211`, and the
  selected cell reads 0.1965 with `mean_rank 10000.95`. The head/tail disagreement is real and
  stated, and the ledger's refusal to re-pick the objective after seeing it names WR-20 correctly.
- **The per-chunk resume CLAUDE.md promises is real.** `nearmiss.py` keys resume on `module#i`
  chunks (`modules_already_done`, `n_skipped_resume`), so the live run can be killed for the
  WR-34 gates commit at the cost of at most one chunk — relevant tonight, and checked before
  saying so.
- **The cross-host divergence is S8-only.** `nearmiss.py`, `bm25.py` and `config/gates.toml` are
  md5-identical between laptop and node1; the only file that differs is `cli.py`, and the diff is
  entirely `cmd_assemble`/`assemble_measurements` and their parser — S8 work the bank pass never
  imports. The volume of uncommitted work (S7 + S8-ward modules + the references pass + this file,
  on two hosts) is WR-15's shape recurring and is noted, not filed: the practice is sanctioned
  pre-commit, and the one file where sitting uncommitted has a real cost is `gates.toml` — which is
  WR-33 and WR-34, filed.
- **The three-sided near-miss suite went green before the bank launched.** `SCMD_TIERS=lean`
  session `2026-08-01T00:51:28Z`: 14 passed, 0 failed, sha `86ec885` dirty — the planted-equivalent
  rejection, the small-import-closure battery parse, the counts-not-message-text outcome read, and
  the context-chain elaboration all executed against a live REPL 8 minutes before `make nearmiss`
  started. What is missing from that suite is WR-34's fourth side, not rigour in the three it has.
- **The 2026-08-01 references pass survives pass 8.** Every load-bearing quote checked reproduces
  from its archived PDF: RocketQA's *"70% of"*-positives finding, GSM-Symbolic's *"seemingly
  relevant but ultimately inconsequential"* and *"up to 65%"*, Premise-Order's *"performance drop
  of over 30%"*, DeepSeek-Prover's *"conclusively demonstrating the unprovability of the other"*,
  Alchemy's *"from 110k to 6M"*, and Pythagoras's three bars (86.1 / 74.6 / 63.25) behind
  DISCREPANCIES item 10. The frozen `references/whitepaper.v1.1.orig.md` is byte-identical to
  HEAD's `whitepaper.md`; the working-tree amendment touches no `[m]` line (0 of its removed lines
  carry the marker); §7.1's two design amendments are marked **pending at S7** in the text and in
  Appendix B. Four-surface consistency is green in `reports/_raw/` (`test_refs_library.py`, 15
  passed at `2026-08-01T00:54:04Z`) and `wu2025alchemy` was spot-checked by hand across
  `INDEX.md:89`, `scmd.bib:414`, CLAUDE.md's table and Appendix B. The two no-PDF references
  (`meng2009relevance`, `robertson2009bm25`) disclose it in their notes, MePo's with a stable
  author-copy URL for its quotes.
- **`SOLUTIONS.md`'s in-repo dispositions resolve.** All four "no external solution" rows name
  code that exists at the named place: `deps.py:624` (`kind == "TermInfo"`), `align.py:231/243`
  (`lean_atoms`), `DumpEnvNames.lean:64/85` (binds `ci`, reads `ci.isThm`),
  `DumpModuleDecls.lean:71` (`ppExpr ci.type`). The one presentation defect found is in the *other*
  table and is WR-36.

- **All eight committed reports re-derive.** `python tools/scoreboard.py verify` → `ok` on S0, S0b,
  S1, S2, S3, **S4, S5 and S6**, each evidence_id recomputed from its own content, `EXIT=0`, no
  stale-gate warning. The S4 row re-derives at `59c1f6bad931ee74`, i.e. as re-emitted (WR-32 is about
  the trailer, not the report). *(Fifth edition: still `ok` × 8 at `EXIT=0`, but the warning-free
  half is historical — the uncommitted `[S6.thresholds]` keys now print a stale-gate warning on the
  S6 row; see WR-27's fifth-edition paragraph.)*
- **The S6 file split is byte-identical to the tokenizer's, and it is true by construction rather
  than by a test comparing two implementations.** `scmd.data.splits.file` calls
  `scmd.tok.split.seed0_split`. Re-derived independently on this host against the artifact card:

  ```bash
  python - <<'EOF'
  import json
  from scmd.common.paths import load_host_config
  from scmd.tok.split import seed0_split
  from scmd.tok.artifacts import artifact
  cfg = load_host_config()
  s = seed0_split(cfg.lean.mathlib_root)
  card = json.loads(artifact("ms16k").card_path.read_text(encoding="utf-8"))
  print("train/holdout:", len(s.train), len(s.holdout))
  print("split sha256 :", s.sha256)
  print("card  sha256 :", card["split_sha256"], "MATCH" if s.sha256==card["split_sha256"] else "MISMATCH")
  EOF
  ```

  → `7761 408`, sha `76acfc79bb438b1a6dc94dd9c51caef2dff32ffa351fdcf96f9a98d3b455fc1a`, **MATCH**, and
  the shard's own `splits.file.basis` records the same prefix. The S4 commit's `sorted(glob.glob())`
  vs `sorted(Path.rglob())` finding — 34 of 408 holdout files differ once a seed-0 shuffle turns
  order into membership — is therefore not merely documented but structurally prevented.
- **`shard.sufficiency_frac = 1.0` is bought by the drops, and the row says so.** The obvious worry:
  a `do_not_proceed_if` clause reaching 1.0 because every example that could not satisfy it was
  removed. That is exactly what happens — 34,978 of 36,275 drops are a dep with no type record — and
  the `source` string states it in the same sentence as the number: *"an example whose deps cannot
  all be presented is not emitted at all, which is the only honest route to 1.0"*, with GAP-M2-001
  opened for the cause and `shard.n_examples` itemising all six drop reasons. Re-derived from
  `SUMMARY.json`: `n_blocks 196929`, `n_dropped 36275` = `27 + 34978 + 157 + 1113 + 0 + 0`,
  `n_emitted 160654`. The arithmetic closes and the deflation is disclosed, not discovered.
- **`shard.leakage_count = 0` is structurally unreachable, and that too is stated.** The emitter is
  literally `leak = sum(1 for s in detail["splits"].values() if False)`. The real enforcement is
  `assert_no_leakage(splits)` in `cmd_build`, which raises during the build before
  any measurement is emitted, and the `source` string says *"a non-zero value here cannot be reached
  — the number exists so the report states it rather than implying it"*. A hardcoded zero would be a
  finding if it were undisclosed; it is disclosed, and the check it restates is real.
- **S6 refused the post-measurement basis swap that would have been cheapest.** The citation-weighted
  premise curve reaches 0.90 at `Lp=48` against the distinct curve's `Lp=64` — half the encoder cost
  — and `gates.toml:585-588` declines it on the ground that *"the gate names premises, not
  citations"* and cites WR-20 by name. That is this file's own rule applied unprompted, at real
  expense. (The sibling case where the basis *was* changed is WR-29; the difference between them is
  what that finding asks to be written down.)
- **S7 is in flight and is not claiming anything.** `scmd/data/{bm25,nearmiss}.py` and their two test
  files are untracked, and `scmd/data/cli.py` + `config/gates.toml` are modified-uncommitted for the
  same work; the three most recent `reports/_raw/` sessions (`22:27:07Z`, `22:28:05Z`, `22:28:12Z`)
  are 23–25-test `unit` runs at sha `86ec885`, i.e. iteration on those files. No S7 report exists,
  `SCOREBOARD.md` has no S7 row, and `[S7]` in `gates.toml` was pre-registered **before** the work —
  `required_tiers`, six `required_measurements`, and `discriminability_gap_report_only = true` with
  the reason (a large gold-vs-hard gap is R2's signature and must be visible per commit).
  **One thing to watch at S7's landing, flagged now while it is still cheap.** The uncommitted
  `gates.toml` edit adds `hard_over_random_min = 0.0` — a real threshold, and a good one: its comment
  says it was *"TRANSCRIBED FROM THE PLAN'S S7 ROW … pre-registered there and simply never written
  here"*, which is a criterion being recovered rather than invented. But WR-11's rule is that a
  pre-registration is anchored by a **commit** timestamp and never by an mtime, so it needs to land
  before the `bm25` pass that judges it, not alongside it. The same applies to
  `primed_name_frac_report_only`. Nothing is wrong yet; this is the window in which it stays right.
- **The S2 re-emission's stale-gate warning is gone.** The `corpus_mini_bytes_max None -> 4000000`
  drift the second edition recorded no longer appears in `scoreboard.py verify`.
- **`#print axioms` names a declaration that `render` actually created, on all 200 gold rows.** The
  worry: `Target.render` swaps the last name component only under a `theorem`/`lemma` keyword, while
  `_axioms_ok` asks about `_rendered_name(target)` computed from `source_name`. If the two ever
  disagree, `#print axioms` errors, and `_axioms_ok`'s deliberate `return True, ()` on an unusable
  reply turns the disagreement into a **silent pass** — the third conjunct switching itself off for a
  whole class of targets, which is the same defect WR-17 describes arriving by a different route.
  Measured over the committed fixture: `200 rows, 0 where "#print axioms <name>" would name a
  declaration render did not create`. Cleared. *Residual, unmeasured and stated as such:* the keyword
  list in `render` is `("theorem", "lemma")` only, so a `def`/`instance`/`abbrev` target would take
  the silent branch. The gold fixture contains none, and `deps.jsonl` does not carry `stmt_source`,
  so the corpus-wide share is not derivable from the committed artifact.
- **The node1 deps run is what the whitepaper says it is.** `SUMMARY.json` on node1 records
  `n_attempted/n_records/n_requested = 8169`, `n_failed: 0`, `wall_s 6022.5` (100.4 min), 16 workers,
  0 crashes, 0 timeouts, 0 retries, `mathlib fabf563a`, `repl 0cc6026` — matching §3.2's v2 provenance
  line and Appendix A4b exactly.
- **The corpus figures are re-derivable without Lean — from the right directory.** `python -m
  scmd.lean.cli deps-summary --out $data_root/corpus/deps_v3` reproduces all eleven measurements in
  `reports/S3-M1-lean.md` exactly, on a laptop, from a copied `deps.jsonl`. The property holds. What
  does not hold is the *default path*, which is **WR-21**.
- **The deps figures are not biased by non-elaborating files — re-measured on `deps_v3`.** The second
  edition cleared this hypothesis on `deps_v2`; the corpus has since been re-run under the namespace
  fix, so it was re-derived rather than carried over:

  | population | proofs | mean \|deps\| | zero_frac |
  |---|---|---|---|
  | files with no problems (7,807) | 166,871 | 2.6033 | 0.2599 |
  | files with problems (362) | 16,033 | 2.5138 | 0.2389 |
  | **corpus (8,169)** | **182,904** | **2.5955** | **0.2581** |

  Problem files again have a *lower* zero-dep rate and a slightly lower mean, so the bias is
  negligible and runs opposite to the direction that would flatter `deps_mean_drift_max`. Matches the
  report's `deps.files_ok` source string to four decimals. (The partition label is **WR-24**.)
- **The gold-oracle fixture is not stacked with easy targets.** The worry: 200 rows chosen to make
  `verify.gold_oracle = 1.0` easy would make a `do_not_proceed_if` clause decorative. Measured over
  the committed fixture — mean |deps| **2.78** against the corpus 2.5955, zero-dep **0.2950** against
  0.2581, max 31. The fixture is slightly *harder* than the corpus on the mean and carries a
  representative zero-dep share. Cleared. *Worth knowing rather than fixing:* 59 of the 200 have an
  empty `BASE`, so for those rows the oracle tests rendering and declaration-context reconstruction
  rather than premise sufficiency — which is the corpus's own proportion, not a selection effect.
- **`ca227b5` and `d671d40` are wip commits with no test session, and that is bounded.** Both touch
  `scmd/lean/corpus.py` and `cli.py`, which hold `deps_measurements` — the S3 re-derivation path. The
  diff is additive (`corpus.py:1365+`, a new `ReplOutcome` import, new CLI subcommands), and
  `deps-summary` runs clean at `ca227b5` and reproduces the committed report from `deps_v3`. The
  practice itself is sanctioned: WR-15's `Close by` names wip commits with no evidence claim as the
  intended route, and `.githooks/commit-msg` is bypassed for exactly that reason.
- **The digest freeze on `AMBIENT_V1` behaved exactly as designed.** Adding `axioms` changed the
  digest, `test_the_declared_sets_are_frozen_by_digest` went red at 12:30:46Z, and the move is
  recorded with its reason at `tests/unit/test_lean_ambient.py:110-114`. `AMBIENT_VERSION` was
  deliberately not bumped, on the stated ground that `ambient.py` was untracked when the earlier
  digest existed, so no `corpus_id` was ever computed under it — checked: `ambient.py` has no history
  before `f7b676f`. Sound.
- **The whitepaper amendment discipline is correct, and exceeds what was asked.** v2 rows sit beside
  v1 rather than replacing them, both K-coverage rows are given, Appendix A gains a new provenance
  entry (A4b) and a second caveat on A4 stating that the prediction's direction was right and its
  magnitude was not, with the cause. No `[m]` figure was altered.
- **S2 is attested on both hosts** with identical tier sets and identical counts — stronger than the
  scoreboard row conveys and stronger than the plan requires.
- **The `unit,cpu` tier is green and its reds were ordinary iteration.** `12:47:18Z` at `f7b676f`:
  411 collected, 410 passed, 1 skipped, exit 0. The two reds earlier in the day
  (`test_the_namespace_is_taken_exactly_never_reconstructed` at 11:29:47Z,
  `test_the_declared_sets_are_frozen_by_digest` at 12:30:46Z) were each green in the next session
  within the minute. Not suppressed failures.
- **The `Host:` and `Plan item:` trailers check out, on all four S3-era commits.**
  `Host: hyperlolipop` matches every session in the window; `Plan item: S3 — source-level deps +
  canonicalisation + ambient A + verifier (§3.1, §7 step 3)` is the plan's own sample line for S3,
  verbatim. `Report:` names a tracked path in every case. The one trailer that does not check out is
  the attestation's session id — **WR-22**.
- **The `[S3]` `do_not_proceed_if` clauses are all clear, and two of the three are structural rather
  than observational.** *Local hypotheses in `BASE`*: `deps.local_hyps_in_deps = 0` because a binder's
  name is excluded before resolution, with the counterfactual counted (553 locals that *would* have
  resolved, plus 16,630 dot-on-local projections — `deps.over_count_v1 = 17183`, which is
  Appendix A4's defect measured rather than argued). *Canonicalisation accepted without REPL
  confirmation*: `canon.py:232` records `repl-rejected: {status}` and cannot adopt an unconfirmed
  rewrite; 4 of 120 were rejected, so the branch is exercised. *Oracle below 1.0*: 200/200 under three
  conjuncts, see WR-17.
- **The verifier's 5-case matrix and the "wrong `simp only` rejected" criterion are both real tests,
  not prose.** `test_case_1_gold_proof_with_gold_base_verifies` … `test_case_5_a_repl_failure_is_an_
  error_not_a_verdict` at `tests/unit/test_lean_verify.py:182-218`, and
  `test_a_wrong_simp_only_rewrite_is_rejected` in the lean tier, passed in all three green sessions.
- **The one skipped test in every S3 session is legitimate and disclosed three ways.**
  `test_repo_configs_all_resolve` skips because `configs/` is empty until S9/S11 populate it. Its
  docstring says so, every commit trailer names it, and it is an S0 harness test with nothing yet to
  check — not a suppressed S3 result. It is not the `pytest.skip`-without-a-GAP-id pattern WR-18
  objected to, because there is no gap: the feature does not exist yet.
- **`reports/_raw/` is `.gitignore`d by design, and several `Verify` commands in this file depend on
  it.** The raw sessions are inputs to `scoreboard.py`, not evidence — the committed `.json` + `.md`
  are. The consequence, stated once so nobody rediscovers it: WR-16, WR-17 and WR-18's session-level
  commands reproduce only on `hyperlolipop`, where those files live. Everything else in this review
  reads committed artifacts or `$data_root`.

## Summary — sixth edition

**Four commits landed at once, and the two that carry measurements survive checking better than the
two that carry only prose.** S7 (`3698361`) and S8 (`eb55806`) hold up under re-derivation: the bank
recomputes to the unit from the artifact, the shard's `corpus_id` and 160,654 examples reproduce, the
failing gate's explanation decomposes exactly two different ways, and S7's trailer matches a real
node1 session with its attestation intact. The S7b commits (`737ce03`, `4d3c289`) are design
decisions with nothing measured, and they say so — but three of this edition's eight findings are
about what the redesign did *not* update: `gates.toml` (WR-37, WR-44) and the gap ledger (WR-39).

**WR-37 was filed, overtaken twice, and is now IN FLIGHT — the audit's own freshness rule earning
its place three times in one edition.** It began as: `gates.toml` has no `[S7b]` section at all, so
seven acceptance clauses — one of which CLAUDE.md and the plan both call *"gated"* — exist only as
prose, WR-34's shape one stage later. Then `ff65c29` landed mid-write with `scmd/lean/hypo.py` and a
probe measuring the ≥ 0.99 clause at **0.9925 over 400 premises**, giving that clause an instrument.
Then, during this file's trust pass, `[S7b]` and `[S7b.thresholds]` appeared in the working tree —
five keys, a four-clause `do_not_proceed_if`, and a header naming WR-33 and WR-34. It is stronger
than the finding asked for and it gates the DEFEQ failure a parse-only check cannot see.

**Two things remain and both are one commit away.** The section is **uncommitted**
(`git log -1 -- config/gates.toml` still returns `3698361`), and a threshold described as
pre-registered from an uncommitted file is anchored to nothing — WR-11's exact subject, and the
claim becomes true the moment it lands, which must be before `hypo-bank` reports on node1. And the
paraphrase half is still absent: the new keys gate GAP-M2-006's rendering, while
`paraphrase.per_example`, the equivalence check, the planted-negative rejection and the mixture
against `(0.10, 0.25, 0.65)` have no keys and no code, so they are pre-registerable in the full
sense today. One correction runs the other way: the block's comment credits the laptop probe with
*motivating* 0.99, but 0.99 is in CLAUDE.md at `4d3c289` and `hypo.py` first appears at `ff65c29` —
the bar predates the instrument, so the real timeline is better than the file claims for itself.

**WR-38 is the one that outlives this stage.** Nothing evaluates `do_not_proceed_if` — anywhere,
for any stage. `scoreboard.py` copies the string and renders it as a blockquote; the only test
asserts it is non-empty. Enforcement happens where a developer separately hand-wrote a threshold or
an assertion, which is often (S8's uniformity clause, S6's deps-removed clause) but was not for S7:
its clause demands four-sided verification, the bank is three-sided by the commit's own account,
`status_reasons` never mentions it, and S8 shipped green past it. It is filed MAJOR rather than
BLOCKER because the clause that actually tripped governs a withdrawn construction — but the
mechanism is live through S18, including the R4 gate the project's own README says kills it. In a
codebase whose central control is *"`status` is computed, never authored"*, `do_not_proceed_if` is
the part that is authored and never computed.

**Four findings closed, and one of them closed in the only way it could.** WR-27 and WR-28 are
repaired in the report rows themselves, with populations named and the row that could not be judged
demoted rather than given a bound it would pass. WR-33 could not be fixed — a pre-registration that
did not happen cannot be made to have happened — so it closed by making `gates.toml` say so, and the
file now distinguishes "the plan pre-registered it" from "`gates.toml` pre-registered it" in its own
text. WR-34 closed on the half that mattered, verifiably: the keys are older than any code that
could compute them, which `grep -n "refuted" scmd/data/nearmiss.py` returning nothing still confirms.

**And the fifth edition shipped stale inside the commit that fixed it** — committed in `737ce03`
still marking WR-27 and WR-28 `IN FLIGHT` after its own parent had closed both. That is this file's
rule 8 catching this file, and it is worth leaving in the record: an audit written against a moving
tree goes stale in hours, and the remedy is re-deriving immediately before the write rather than
trusting a check made earlier in the same session.

**Nothing here blocks S7b.** GAP-M2-006 does, and it is correctly scoped: no hypothesis-ready premise
rendering exists, `Lp` is not frozen, the corpus is not rebuilt, and `4d3c289` records all three as
consequences rather than proceeding on the expectation that `pp_type` would work. Refusing to freeze
a geometry against a rendering that does not elaborate is the same judgment as committing S7 RED
rather than re-reading its gate.

---

## Summary — fifth edition

**No commit has landed since S6, so this edition audits motion rather than claims: the S7
measurement passes ran, the references library took its second same-day pass, the WR-27/28 fixes
were written — all of it uncommitted, on two hosts, with the near-miss bank pass live on node1
while this was written.** All eight committed reports still re-derive at `EXIT=0`; the S6 row now
carries a stale-gate warning that the WR-27 commit is expected to clear.

**The work is ahead of its record, in the one place where the record cannot catch up later.** The
fourth edition warned at 22:50Z that `hard_over_random_min` had to be committed before the bm25
pass that judges it; the pass ran at 23:06Z and the key is still uncommitted on both hosts — the
pre-registration property WR-11 named is now unrecoverable for that key, and the comment that says
"pre-registered … simply never written here" will read as clean history unless it is amended before
it lands (**WR-33**). The same clock is running on the near-miss half: the literature pass rewrote
the plan's S7 row to demand four-sided verification, `refuted_frac` and a sampled false-negative
rate, and tonight those criteria exist in prose alone — no gates key, no code, no planted test, a
`do_not_proceed_if` still reading "three-sidedly" — while the bank pass their pre-registration was
supposed to precede has been running since 00:43Z under a CLAUDE.md sentence that says it "has not
run" (**WR-34**). Both findings close the same way: one `gates.toml` commit, now, carrying the new
keys and the *true* timeline — sides 1–3 and `hard_over_random` are descriptions; the fourth side
and `refuted_frac` are still predictions, and stay so only until someone writes the code without
the commit.

**WR-27 and WR-28 are fixed the way this file asked, and are one commit from closing.** The
temporal row is `report-only` with its file basis stated; `novel_premises_test_frac` is judged
against a bound in `[S6.thresholds]` rather than a literal in the emitter; the class guard exists
(`test_data_build_rows.py`); the truncation row states its three populations against their own
denominators; and the S6 artifact's rows were regenerated with the pre-fix file preserved beside
them. What is owed: the commit, the S6 re-emission, and one sentence acknowledging that the
novel-premises verdict on *this* build is retroactive.

**The references pass survives its first audit cleanly.** Every quote checked reproduces from the
archived PDF, the frozen v1.1 is byte-identical to HEAD's whitepaper, no `[m]` figure moved, the
four surfaces agree (and a test now asserts it), and SOLUTIONS.md's in-repo dispositions resolve to
real `file:line`s. Two documentation nits: CLAUDE.md quotes a gold/hard pair no artifact contains
(**WR-35**), and SOLUTIONS.md states the §9 architecture control in the present tense against an
empty `scmd/model/` (**WR-36**).

**Nothing blocks the bank pass finishing or S8 starting. Two things must precede S7's claim:** the
gates commit (WR-33/WR-34 — before any fourth-side code runs, and the resume is per-chunk, so even
killing the run for it costs one chunk), and the S6 re-emission (WR-27/WR-28). The eight open
findings inherited from earlier editions (WR-22, WR-24, WR-25, WR-26, WR-29…WR-32) all reproduce
unchanged and none grew.

---

## Summary — fourth edition

**S4, S5 and S6 are green on evidence that re-derives, and none of the six new findings threatens a
number.** All eight reports pass `scoreboard.py verify` at `EXIT=0`. The stages themselves are the
best work in the project so far: GAP-TOK-001, four stages old and the one blocker that made verified
pass@k unmeasurable, is closed with a negative test pinning the defective artifact in both directions;
S5 bought span exactness at a measured 3.40% of the token budget with the whole frontier tabulated
and said plainly that it bought exactness and not correctness; and S6 doubled `Lp` rather than let a
gate be met by a formatting choice, then published the cost — §5.4's throughput table superseded —
instead of absorbing it.

**One finding matters.** `shard.temporal_test_frac` and `shard.novel_premises_test_frac` are rendered
with a target of `0.05` and a tolerance glyph, and no comparison runs behind either: the row builder
returns `pass` whenever the caller omits its `ok` argument, and those two calls omit it. The `0.05`
appears nowhere in `gates.toml`. The temporal figure is `0.030427`, 39% below the number it is
displayed against, and the report says `pass` (**WR-27**). The split is genuinely 5% *of files*, so
the construction is fine and the row is judged on the wrong denominator with no gate behind it — but
that is a sentence nobody has written, and until someone does, an S6 acceptance criterion cannot
fail.

**Five are record-level and cheap.** A generated row that reads "cut at Lp=." and pairs a
per-occurrence count with a distinct-premise percentage (**WR-28**). A near-duplicate basis changed
after `pp_type` missed the gate — disclosed in the committed report, absent from the table that says
"every gate that has moved", and treated oppositely to the `Lp` basis question in the same commit
(**WR-29**). A `measure` tier with no capability attestation, under a `CLAUDE.md` sentence claiming a
gate refuses a laptop one (**WR-30**). A gated `1.0` whose 135,672-proof population is restated as
196,929 blocks in the committed gap ledger and twice in `CLAUDE.md` (**WR-31**). And an S4 trailer
whose `evidence_id`, test count and headline figures resolve to nothing, because S5 correctly
re-emitted the report and nothing in the report says so (**WR-32**).

**Of the four findings inherited open, all four still stand, and two of their published `Verify`
outputs have gone stale in ways worth knowing.** WR-25's grep now collides with S7's untracked
`nearmiss.py`, which uses `set_option maxHeartbeats` — scope it to `scmd/lean/`. WR-26's
`grep -c DEVIATION` now returns 1 rather than 2, because the canonicalisation deferral was
*delivered* at `2a85254`; that finding narrows to two substituted criteria. WR-22 changed shape: S3
was re-emitted at `78731a8` and that commit names no session at all, so the mis-pointing is gone by
removal and the durable pointer it asked for was never built. WR-24 is untouched by an S3
re-emission that rewrote the row it is about.

**Nothing here blocks S7.** GAP-M2-001 remains the gap S7/S8 must act on and is correctly scoped:
dropping an example with an unpresentable premise is the only behaviour consistent with
`sufficiency_frac = 1.0`, and the fix — one `import Mathlib` pass for 9,328 types — is named.

---

## Summary — third edition

**All thirteen findings that `9085797` claims to close do close, and they close on evidence.** The
three that were blocking are the ones worth naming: `verify()` has its third conjunct as data, code
and a lean test that asserts a `native_decide` proof is `correct` and **not** `verified`; the gold
oracle reached 200/200 in sessions where `axioms_ok` genuinely fired, so the `do_not_proceed_if`
clause is evaluated rather than merely unfailed; and `canon.yield` was measured at 0.9333 with both
directional deltas beside it.

Two of those closes could have been bought cheaply and were not, which is the part that tells you
what kind of work this is. The oracle's six named failures are still in `gold_oracle.jsonl` — the
number was earned by fixing `namespace_of`, not by dropping the rows. And the v1 containment control
came back at **91.8%, contradicting the plan's honesty control**, and was published as a
contradiction with a diagnosis (v1 stores written tokens against a regex universe; v2 stores resolved
constants against the environment's) rather than quietly dropped. `b212a99` then re-opened WR-03 on
its own initiative, on the ground that *"a finding closed on half its clause is a finding closed by
assertion"* — which is this file's rule applied by the working thread to itself, unprompted.

The dependency half of S3 has now survived every adversarial check run against it across three
editions: the drift decomposition, the problem-file bias (re-measured on `deps_v3`, not carried
over), the rendered-name/`#print axioms` agreement, and the gold fixture's difficulty distribution.

**What this edition found is one thing that matters and four that are tidy-ups.** The command
`CLAUDE.md` names as S3's toolchain-free re-derivation reads the *superseded* corpus, as does the
committed `make report-S3` recipe (**WR-21**). Nothing is wrong with the numbers in the report — the
`deps_v3` artifact is the right one and reproduces it exactly — but the documented route to checking
them lands on `deps_v2` and reports PASS on every row, which is the failure mode this project's whole
re-derivability discipline exists to prevent. It is a defaults bug, not an evidence bug, and it is
cheap to close.

The rest: a commit attesting a session that did not produce its report (**WR-22**, WR-16's shape
recurring), a `files_ok` row whose split partitions on a different field (**WR-24**), two 14-file
`[m]` figures with no instrument behind them (**WR-25**), and the aggregate that `SCOREBOARD.md`
still cannot show — that S3 is green with two plan criteria substituted and one deliverable deferred,
each disclosed at length in `gates.toml` and nowhere a scoreboard reader will look (**WR-26**).

**Nothing here blocks S4.** GAP-TOK-001 is unaffected by any of it.

**A note on how this edition was produced.** The tree moved twice while it was being written —
`d671d40` at 16:31 and `ca227b5` at ~16:37, both wip work on the canonicalisation driver WR-03's
remainder needs — and one artifact moved under a claim mid-draft: a `canon_trial/` directory existed
on node1 at 15:37Z and was gone by 15:43Z, six minutes later. A sentence citing it had already been
written and was removed rather than published. That is the freshness rule earning its place, and it
is the reason this file re-derives immediately before it ships rather than trusting a check made an
hour earlier.
