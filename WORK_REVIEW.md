# WORK_REVIEW — conformity audit of the build against the staged plan

**Review of:** `ca227b5` — S3 claimed green at `9085797`, with `64656c5`, `b212a99` and two wip
commits on top · **third edition, re-audited 2026-07-31 16:50 UTC**
**Reviewed against:** `~/.claude/plans/read-the-whitepaper-design-warm-micali.md` (module contracts, stage
acceptance criteria, honesty controls) and `config/gates.toml`.
**Reviewer:** a separate audit thread, via the `stage-audit` skill. No tests were re-run; every
finding is derived from committed reports, `reports/_raw/*.json` session records, the artifacts under
`$data_root` on both hosts, and the source. Every `Verify` command below was executed verbatim during
this pass — including all 20 inherited from the second edition, every one of which still reproduces.

**Standing: 26 findings · 4 open (none blocking) · 22 closed.**
**Worked since this edition shipped:** **WR-21 CLOSED** (`b1ce008`) — the artifact directory names
are one constant, the `Makefile` asks the CLI where they are, `deps-summary` re-derives the committed
report row for row, and four tests keep the three readers from splitting apart again. **WR-03 CLOSED**
(`2a85254`) — the corpus canonicalisation run itself: 10,846 attempts, yield 0.8649, 23,663 premises
made explicit, both pre-registered directions holding. The remainder of that clause was the half
`b212a99` had re-opened the finding for.
**Freshness:** re-derived at **16:50 UTC** against `ca227b5`. The tree moved twice during this pass:
`d671d40` (canon-corpus driver) at 16:31 and `ca227b5` (job chunking) at ~16:37, both wip commits on
the canonicalisation driver WR-03's remainder needs. Neither carries a test session; the S3
re-derivation still runs at HEAD, checked below.

**The third edition.** The second (13:00Z) was written against `f7b676f` + an uncommitted tree and
left 13 findings open. `9085797` claims to close all of them, and **on the evidence it does: every
one of the 13 verifies, including the three that were blocking.** The gold oracle reached 200/200 in
a session where `axioms_ok` genuinely fired (WR-17), the lean-tier idempotence assertion executed
instead of skipping (WR-18), `canon.yield` was measured at 0.9333 with both directional deltas
(WR-03, WR-04), and the two closes that could have been bought cheaply — the oracle and the v1
containment control — were not: the six named failures are still in the fixture and the containment
came back at 91.8% rather than the plan's 100%, reported as a contradiction rather than smoothed.
`b212a99` then re-opened WR-03 to PARTIAL on its own initiative, because the corpus canonicalisation
*run* is a deliverable and a 120-proof sample is not it.

What this edition finds is smaller than what the last one found, and one piece of it is load-bearing:
**the command CLAUDE.md names as S3's toolchain-free re-derivation reads the superseded corpus**
(WR-21) — `deps-summary` and `make report-S3` both default to `deps_v2`, while the committed report's
figures come from `deps_v3`, and every row still prints PASS. Four smaller findings follow it.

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
| [WR-22](#wr-22) | MINOR | S3 | the S3 commit attests a session that did not produce the S3 report | **OPEN** |
| [WR-23](#wr-23) | MINOR | process | this file's bodies contradicted its own summary table for three commits | **CLOSED** (this edition) |
| [WR-24](#wr-24) | MINOR | S3 | `deps.files_ok`'s source string pairs the row with a different partition | **OPEN** |
| [WR-25](#wr-25) | MINOR | docs | the heartbeat correction is an `[m]` figure with no re-derivation path | **OPEN** |
| [WR-26](#wr-26) | MINOR | process | `SCOREBOARD.md` shows S3 green with no mark for two substituted criteria and a deferred deliverable | **OPEN** |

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
**`canon.yield` never measured; the corpus canonicalisation run has not happened.** · BLOCKER · S3 · **PARTIAL** (`canon.yield` 0.9333 measured; the corpus pass is deferred to S5 and recorded as a deviation)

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
**The S3 commit attests a session that did not produce the S3 report.** · MINOR · S3 · OPEN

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
**`deps.files_ok`'s source string pairs the row with a different partition.** · MINOR · S3 · OPEN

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

---

### WR-25
**The heartbeat correction is an `[m]` figure with no re-derivation path.** · MINOR · docs · OPEN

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

---

### WR-26
**`SCOREBOARD.md` shows S3 green with no mark for two substituted criteria and a deferred deliverable.** · MINOR · process · OPEN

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

---

## Checked and found sound — do not re-litigate

Recorded so the next reviewer does not spend the time twice.

- **All five committed reports re-derive, and the stale-gate warning is gone.**
  `python tools/scoreboard.py verify` → `ok` on S0, S0b, S1, S2 **and S3**, each with its evidence_id
  recomputed from its own content, `EXIT=0`, no warnings. The S2 re-emission that WR-09 and WR-10
  needed also cleared the `corpus_mini_bytes_max None -> 4000000` drift the second edition recorded.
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

## Summary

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
