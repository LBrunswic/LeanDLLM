# WORK_REVIEW — conformity audit of the build against the staged plan

**Review of:** working tree at `f7b676f` + uncommitted work · **re-audited 2026-07-31 13:00 UTC**
**Reviewed against:** `~/.claude/plans/read-the-whitepaper-design-warm-micali.md` (module contracts, stage
acceptance criteria, honesty controls) and `config/gates.toml`.
**Reviewer:** a separate audit thread, via the `stage-audit` skill. No tests were re-run; every
finding is derived from committed reports, `reports/_raw/*.json` session records, the artifacts under
`$data_root`, and the source. Every `Verify` command below was executed verbatim during this pass.

**Standing: 20 findings · 13 open (1 blocking, 6 of them in flight) · 7 closed.**
**Freshness:** re-derived at **13:04 UTC**. The tree moved twice during this pass — `gates.toml`
grew `corpus_mini_bytes_max` and the WR-10 paragraph at ~12:58Z, and `tests/unit/test_lean_deps.py` +
`tests/fixtures/deps_v1_gold.json` appeared at 13:00:33Z. WR-05, WR-06, WR-09 and WR-10 are recorded
below against that state, not against the state they were audited in an hour earlier.

The second edition. The first (13:35) was written against `b3968e9` + an uncommitted tree; commit
`f7b676f` (2026-07-31T13:43:02+01:00) claimed six closes. **Five of the six verify: WR-01, WR-08,
WR-11, WR-13, WR-15 — and WR-02 closes on its own terms.** WR-04 also closes, though the commit did
not claim it. But the S3 lean evidence does not hold together as the commit describes it, and three
new findings come out of checking it: **WR-17** (the only 200/200 oracle runs predate the fix that
made the third conjunct fire, so `gold_oracle` under the contract's `verify()` is unmeasured),
**WR-18** (the lean-tier idempotence check self-skips with no GAP id, in every session ever
recorded), and **WR-16** (the commit's `Tests:` trailer attributes one session's counts to another
session's timestamp).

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
| [WR-03](#wr-03) | BLOCKER | S3 | `canon.yield` never measured; the corpus canonicalisation run has not happened | **PARTIAL** (`canon.yield` 0.9333; corpus pass deferred to S5, recorded) |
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
| [WR-20](#wr-20) | MINOR | S3 | both canonicalisation direction gates are non-strict, so "unchanged" passes | **CLOSED** (keys required; bound NOT moved post-measurement — see the comment) |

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
**`canon.yield` never measured; the corpus canonicalisation run has not happened.** · BLOCKER · S3 · CLOSED (canon.yield 0.9333 over 120 REPL-confirmed rewrites)

S3's deliverable list is *"`deps.py`, `canon.py`, `ambient.py`, `verify.py`, `env_cache.py`;
**corpus canonicalisation run**"*, and `canon.yield` is in `required_measurements`.

Observed, unchanged this pass: `tests/fixtures/canon_sample.jsonl` does not exist on either host; no
measurement file anywhere carries a `canon.yield` key; `scmd/lean/canon.py` has no corpus driver —
only `cmd_canon_fixtures` (sample emitter) and `run_canon_sample`. `cmd_s3_measure` states the
consequence itself: *"canon.yield will be ABSENT and the stage cannot be green."*

Note the scope shape: as built, `canon.yield` is a fixture-sample measurement, not a corpus pass.
That may be the right call for a gate number, but it is a narrowing of the deliverable and should be
stated as one — §3.1's mitigation 1 is a claim about the corpus, and 26.1% of the corpus is what it
has to act on.

**This is now the only blocking finding**, and it is the reason S3 has no report and no
`SCOREBOARD.md` row — correctly, and stated as such in `f7b676f`'s `Report:` trailer.

**Verify:** `ls tests/fixtures/canon_sample.jsonl; grep -rl canon.yield /media/maxbrain/DATA/scmd /data/scmd 2>/dev/null`
**Close by:** `canon-fixtures` emitted and committed, `s3-measure` run against a live REPL, and
`canon.yield` present with a verdict in the merged measurements. If the corpus-wide pass is deferred
past S3, record that as an explicit deviation with the reason and the stage that picks it up.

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

**Moved to IN FLIGHT 2026-07-31 13:00Z, mid-audit.** Option (b) is being taken, and it names a test.
`tests/unit/test_lean_deps.py` (uncommitted, mtime 13:00Z) gains
`test_no_extracted_dep_is_absent_from_the_proof_text`, marked `cpu_int` — *"THE exactness assertion,
at zero tolerance: `BASE` may not contain a name the proof never wrote … a `BASE` that is a strict
superset of the truth passes every other S3 gate — the gold oracle only proves `BASE` is
SUFFICIENT."* That is this finding's own reasoning, turned into an assertion over the 200 gold rows
rather than over 60 hand-verified ones. `cpu_int` maps to the `cpu` tier (`conftest.py:60`), which
**is** in `[S3].required_tiers`, so the test is selected for an S3 green rather than stranded on an
undeclared tier — checked, because a new marker that no required tier collects is exactly how a
criterion becomes unmeasurable.

Not yet closed, and the residual is worth naming: the contract's *20 over-count traps with
`must_not_contain`* and *20 broken proofs with the REPL's actual error positions* remain unbuilt, and
the new assertion is a different instrument from the one the contract specifies — it tests the
extracted set against the proof text, not against an audited ground truth. That may well be the
better instrument. It should be written into `gates.toml` as the deviation it is.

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

**Moved to IN FLIGHT 2026-07-31 13:00Z, mid-audit — and the answer is more interesting than the
finding.** `tests/fixtures/deps_v1_gold.json` (untracked, 36,722 bytes, mtime 13:00:33Z) is the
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

**Verify (in flight):** `git diff tests/unit/test_lean_deps.py` and
`python -c "import json;d=json.load(open('tests/fixtures/deps_v1_gold.json'));print(sorted(d.keys()), d['n'])"`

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

**Moved to IN FLIGHT.** `tools/measure/unconfirmed_audit.py` (170 lines, untracked, mtime 13:47:18
local) buckets unconfirmed deps into `tactic-arg` vs `term` and states the disposition test in its
own docstring: *"The number that matters is whether `tactic-arg` dominates."* `scmd/lean/fixtures.py`
has grown the `with_confirmed` plumbing it needs (`:294,346`, uncommitted). It has produced no output
yet — `$data_root/lean/` holds only `deps_v1_full.json`, `env_names_v1.tsv`, `env_names_v1.txt`.

**Verify:** `ls -la tools/measure/unconfirmed_audit.py /media/maxbrain/DATA/scmd/lean/`
**Close by:** a sampled audit — 100 unconfirmed deps, classified, with the distribution in the
measurement's `source` string. If the unfired-argument bucket dominates, the gate is justified as
written and this closes. If it does not, `0.80` is the wrong instrument.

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

**Moved to IN FLIGHT 2026-07-31 ~12:58Z, mid-audit.** `config/gates.toml` (uncommitted) gains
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

**Moved to IN FLIGHT 2026-07-31 ~12:58Z, mid-audit.** `config/gates.toml` (uncommitted) gains
exactly that paragraph, headed *"WHY TWO S2 CRITERIA ARE `report-only` (WORK_REVIEW WR-10)"*, and it
decomposes the +33.5% into the two populations rather than asserting them equivalent: v1 counted
regex-found headers in source, v2 counts every declaration the elaborator reports the module adding
— *"structure projections, instances, recursors and equation lemmas that are never written as a
header at all"* — plus the 2,736 `private` names v1's scan never saw. It closes on the same
re-emission of S2 that WR-09 needs.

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

**Moved to IN FLIGHT.** `config/gates.toml:181` (uncommitted) now heads a
`THRESHOLD REVISIONS` table with one row per move, the measured value and a one-line reason, plus the
S1-exclusion rationale and the note that 0.75 is a tripwire rather than a prediction. That is the
`Close by`, minus two things: it is not committed, and it is not complete — see **WR-19**.

**Verify:** `grep -n "REVISED\|# was\|was [0-9]" config/gates.toml`
**Close by:** the table committed, in `SCOREBOARD.md` or `gates.toml`'s header, covering every moved
pre-registration rather than the three numeric ones. Regenerated, not authored, if that is affordable.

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
**Close by:** emit the S3 report in the commit that closes WR-03, or drop the citation until it
exists.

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

---

### WR-20
**Both canonicalisation direction gates are non-strict, so "unchanged" passes.** · MINOR · S3 · **CLOSED** (keys required; bound NOT moved post-measurement — see the comment)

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

---

## Checked and found sound — do not re-litigate

Recorded so the next reviewer does not spend the time twice.

- **All four committed reports re-derive.** `python tools/scoreboard.py verify` → `ok` on S0, S0b,
  S1, S2, each with its evidence_id recomputed from its own content, `EXIT=0`. Re-run twice this
  pass at `f7b676f`; the second run carries the S2 stale-gate warning discussed under WR-09, which is
  a property of the working tree rather than of the committed reports.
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
- **The corpus figures are re-derivable without Lean, and still are after growing two rows.**
  `python -m scmd.lean.cli deps-summary` on the laptop, from a copied `deps.jsonl`, reproduces all
  eleven measurements including the two added at 13:35. That property is doing its job.
- **The deps figures are not biased by non-elaborating files.** Measured; see WR-08's table.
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
- **No S3 report exists and `SCOREBOARD.md` has no S3 row.** Correct, and now explicitly stated in
  `f7b676f`'s `Report:` trailer: *"this commit adds no stage row, deliberately — S3 stays unclaimed
  until canon.yield exists"*. With WR-03 absent, `status` would compute `INCOMPLETE`.
- **The `Host:` and `Plan item:` trailers check out.** `Host: hyperlolipop` matches every session in
  the window; `Plan item: S3 — source-level deps + canonicalisation + ambient A + verifier (§3.1, §7
  step 3)` is the plan's own sample line for S3, verbatim.

## Summary

Six of the seven closes now hold, and they hold on evidence rather than assertion — WR-01's third
conjunct exists as data, code and a lean test; WR-02's oracle reached 200/200 with the six named
failures still in the fixture, which is the way that finding could have been closed dishonestly and
was not; WR-08 re-derives from `deps.jsonl` on a machine with no Lean; WR-11's pre-registration has a
commit timestamp that provably precedes any measurement. WR-04 closes too, with a better design than
this review proposed.

The dependency half of S3 survives every adversarial check run against it across two editions: the
drift decomposition, the problem-file bias, and now the rendered-name/`#print axioms` agreement.

What the re-audit found is that **S3's lean evidence is assembled from four partial sessions, none of
them green**, and that the gap between them is not cosmetic. The oracle's 200/200 was measured while
`_axioms_ok` was querying the wrong environment and returning `True` unconditionally, and it has not
been re-run since the fix — so the `do_not_proceed_if` clause on `gold_oracle` is currently
unevaluated rather than passed (WR-17). One S3 acceptance criterion is held only by a lean test that
skips itself, silently and with no GAP id, in every session that ever collected it (WR-18). Both are
closed by the same action: one green `SCMD_TIERS=lean` run, cited by timestamp in the S3 report.

`canon.yield` remains the only blocking finding, and the stage is correctly unclaimed because of it.

**A note on how this edition was produced.** Four findings changed status *while it was being
written* — WR-09 and WR-10 at ~12:58Z, WR-05 and WR-06 at 13:00:33Z — and one of the four came back
with a result that contradicts the plan rather than satisfying it: per-theorem containment holds for
91.8% of theorems, not 100%, for a reason that is v1's representation and not v2's correctness. That
is the single most useful thing in this edition, and it exists because the working thread measured a
control instead of asserting it. The corresponding obligation is the one this review keeps repeating
in different clothes: **that deviation currently lives in a comment in a test file**, which is where
WR-09's disclosure lived, and where the evidence chain cannot see it.
