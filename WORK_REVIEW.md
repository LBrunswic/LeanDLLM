# WORK_REVIEW — conformity audit of the build against the staged plan

**Review of:** working tree at `b3968e9` + uncommitted S3 work · 2026-07-31
**Reviewed against:** `~/.claude/plans/read-the-whitepaper-design-warm-micali.md` (module contracts, stage
acceptance criteria, honesty controls) and `config/gates.toml`.
**Reviewer:** a separate audit thread. No tests were re-run; every finding is derived from committed
reports, `reports/_raw/*.json` session records, the artifacts under `$data_root`, and the source.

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
| [WR-01](#wr-01) | BLOCKER | S3 | `verify()` has two conjuncts, not three — `axioms_ok` does not exist | OPEN |
| [WR-02](#wr-02) | BLOCKER | S3 | gold-proof oracle 0.9700, below the `gold_oracle_min = 1.0` do-not-proceed bar | IN FLIGHT |
| [WR-03](#wr-03) | BLOCKER | S3 | `canon.yield` never measured; the corpus canonicalisation run has not happened | OPEN |
| [WR-04](#wr-04) | MAJOR | S3 | canonicalisation's pre-registered directional prediction has no measurement key | OPEN |
| [WR-05](#wr-05) | MAJOR | S2→S3 | "60/60 exact dep-set equality" is unimplementable — the fixture was never built | OPEN |
| [WR-06](#wr-06) | MAJOR | S3 | `deps_v2(t) ⊆ deps_v1(t)` per-theorem containment unimplemented, though tooled for | OPEN |
| [WR-07](#wr-07) | MAJOR | S3 | 60,167 elaborator-unconfirmed deps accepted on an unquantified explanation | OPEN |
| [WR-08](#wr-08) | MAJOR | S3 | deps figures carry no corpus-coverage qualifier (173 files not ok, 362 with problems) | OPEN |
| [WR-09](#wr-09) | MAJOR | S2 | `corpus_mini` is 1.67 MB against a 500 KB criterion; disclosed only in a test comment | OPEN |
| [WR-10](#wr-10) | MINOR | S2 | two acceptance criteria silently became `report-only` | OPEN |
| [WR-11](#wr-11) | MAJOR | process | `canon_yield_min` claims pre-registration from an uncommitted file | OPEN |
| [WR-12](#wr-12) | MINOR | process | three thresholds have moved, all downward, with no single place that says so | OPEN |
| [WR-13](#wr-13) | MINOR | docs | CLAUDE.md names an S3 input that S3 does not read | OPEN |
| [WR-14](#wr-14) | MINOR | docs | `whitepaper.md` cites a report that does not exist yet | OPEN |
| [WR-15](#wr-15) | MINOR | process | ~3,400 uncommitted lines in one working tree, no intermediate commits | OPEN |

---

### WR-01
**`verify()` has two conjuncts, not three — `axioms_ok` does not exist.** · BLOCKER · S3 · OPEN

The M1 module contract: *"`AMBIENT_V1` is **data**, versioned in git (structural + automation tactic
sets, **allowed axioms `propext, Classical.choice, Quot.sound`**). `verify()` is a **two-stage
gate**: `closed ∧ admissible ∧ axioms_ok`."*

Observed: `scmd/lean/verify.py:224` is `return self.admissible and self.correct`. `AmbientTheory`
(`scmd/lean/ambient.py:119`, instantiated at `:146`) carries `automation`, `structural`, `keywords`
and no axiom set. `sorryAx`, `axioms_ok`, `allowed_axioms` and `#print axioms` occur **nowhere** in
`scmd/`, `tests/` or `config/`, and the word `axiom` appears in the codebase only as a Lean
declaration keyword in the extractor's header regex (`scmd/lean/extract.py:75`) — never as something
checked.

`sorry` is caught independently through `n_sorries`, so the exposure is narrower than the missing
conjunct suggests — but it is not empty. `native_decide` discharges a goal through
`Lean.ofReduceBool` / `Lean.trustCompiler`, which is exactly the escape hatch an axiom check exists
to catch, and §9's "verified pass@k" is the number that inherits the hole. This is the one item in
this review that is neither unfinished work nor a recording problem: a named element of the module
contract is absent, and nothing in the suite or the reports says so.

**Verify:** `grep -rn "sorryAx\|axioms_ok\|allowed_axioms\|print axioms" scmd/ tests/ config/` and
`grep -rn axiom scmd/lean/verify.py scmd/lean/ambient.py tests/unit/test_lean_{verify,ambient}.py` —
both currently silent.
**Close by:** an `axioms` field on `AMBIENT_V1` (bumping `AMBIENT_VERSION` deliberately turns
`test_the_declared_sets_are_frozen_by_digest` red, which is the designed signal); a third conjunct in
`Verdict.verified`; and a lean-tier test in which a `native_decide` proof is `correct` and
**not** `verified`. If the decision is instead to accept `native_decide` into `A`, that is a
`WONTFIX` — but it must be written into `AMBIENT_V1` as data and into §3, not left implicit.

---

### WR-02
**Gold-proof oracle at 0.9700, below the do-not-proceed bar.** · BLOCKER · S3 · IN FLIGHT

`gates.toml` `[S3]`: *"…or the gold-proof oracle is below 1.0"* is a `do_not_proceed_if` clause, and
`gold_oracle_min = 1.0`.

Last lean-tier execution (`reports/_raw/2026-07-31T112109Z-hyperlolipop.json`, 363 s, exit 1):
`gold-proof oracle 0.9700 over 200 targets; 6 failed`, the first being
`Height.iSup_fun_eq_max [incorrect] outside=[]`. Marked IN FLIGHT rather than OPEN because
`tests/fixtures/gold_oracle.jsonl` was regenerated at 12:39, after that run, and because
`whitepaper.md`'s §3.1 amendment already names `Height.iSup_fun_eq_max` and the dotted-declaration
namespace rule as the diagnosis — the failure is understood, not merely observed.

The classification in the assertion message is the thing to preserve: `inadmissible` means `deps.py`
missed a premise the proof names, `incorrect` means the environment or the rendering is wrong. All
six being `incorrect` with `outside=[]` says this is a rendering/context bug, not a dependency bug.

**Verify:** `SCMD_TIERS=unit,cpu,lean python -m pytest tests/integration/test_int_lean_verify.py::test_the_gold_proof_oracle_is_one -q`
**Close by:** 200/200 in a lean-tier session recorded under `reports/_raw/`, with the six named
declarations retained in the fixture (a fix that works by dropping them from `gold_oracle.jsonl` is
not a fix; if any is genuinely unposable — see the 910 self-recursive proofs — say so in the
fixture generator with a reason, and report the reduced `n`).

---

### WR-03
**`canon.yield` never measured; the corpus canonicalisation run has not happened.** · BLOCKER · S3 · OPEN

S3's deliverable list is *"`deps.py`, `canon.py`, `ambient.py`, `verify.py`, `env_cache.py`;
**corpus canonicalisation run**"*, and `canon.yield` is in `required_measurements`.

Observed: `tests/fixtures/canon_sample.jsonl` does not exist on either host; no measurement file
anywhere carries a `canon.yield` key; `scmd/lean/canon.py` has no corpus driver — only
`cmd_canon_fixtures` (sample emitter) and `run_canon_sample`. `cmd_s3_measure` states the
consequence itself: *"canon.yield will be ABSENT and the stage cannot be green."*

Note the scope shape: as built, `canon.yield` is a fixture-sample measurement, not a corpus pass.
That may be the right call for a gate number, but it is a narrowing of the deliverable and should be
stated as one — §3.1's mitigation 1 is a claim about the corpus, and 26.1% of the corpus is what it
has to act on.

**Verify:** `ls tests/fixtures/canon_sample.jsonl; grep -rl canon.yield /media/maxbrain/DATA/scmd /data/scmd 2>/dev/null`
**Close by:** `canon-fixtures` emitted and committed, `s3-measure` run against a live REPL, and
`canon.yield` present with a verdict in the merged measurements. If the corpus-wide pass is deferred
past S3, record that as an explicit deviation with the reason and the stage that picks it up.

---

### WR-04
**Canonicalisation's pre-registered directional prediction has no measurement key.** · MAJOR · S3 · OPEN

Plan, S3 acceptance: *"zero-dep **reduced** and mean `|deps|` **increased** by canonicalisation"*.
`scmd/lean/canon.py`'s own docstring restates it: *"those are the two directions that mean the hole
is being filled rather than the data being churned."*

Observed: `canon_measurements()` (`scmd/lean/canon.py:236`) emits exactly one row, `canon.yield`.
There is no `canon.zero_frac_delta`, no `canon.mean_delta`, and no key for either in
`[S3.thresholds]`. `zero_frac_v2_min = 0.112093` does **not** cover this: it is a floor on the
*extractor's* output (v2 ≥ v1), and the measured 0.2605 passes it by moving in the opposite
direction from the one canonicalisation is supposed to produce.

This matters more after S3's own measurement than before it. The bucket §3.1 exists to convert is
**26.1% of proofs, not 11.2%** — more than twice the size v1 suggested — so `yield` alone (a rate
over attempts) cannot tell you whether the hole shrank.

**Verify:** `grep -n "def canon_measurements" -A25 scmd/lean/canon.py` and
`python -c "import tomllib;print(tomllib.load(open('config/gates.toml','rb'))['S3'])"`
**Close by:** two measurement rows with pre-registered directions (`< 0.2605` and `> 2.581`
respectively, on the canonicalised population), emitted by the same command that emits
`canon.yield`.

---

### WR-05
**"60/60 exact dep-set equality" is unimplementable — the fixture was never built.** · MAJOR · S2→S3 · OPEN

S3's first acceptance criterion is *"60/60 exact dep-set equality"*; the plan's sample S3 commit
message spells it out as `M1-C-03  60/60 fixtures: extracted deps == hand-verified deps (exact set
equality)`. The M1 contract specifies what S2 was to emit: *"60 decls stratified over … plus 20
**over-count traps** with `must_not_contain`, and 20 broken proofs with the REPL's actual error
positions."*

Observed in `tests/fixtures/corpus_mini/`: **33 decls**, `must_not_contain` on **0** of them, no
hand-verified dependency sets, no broken-proof set. No test in `tests/unit/test_lean_deps.py`,
`test_lean_verify.py` or `tests/integration/test_int_lean_verify.py` references `corpus_mini` at
all. Unlike WR-09, no deviation is recorded anywhere for this.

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
**Close by:** either (a) extend `cli fixtures` to emit the traps and the hand-verified dep sets and
add the exact-set-equality test — the plan's intent; or (b) record a deviation in `gates.toml` that
says the exactness direction is covered by *what* instead, and add that check. Option (b) is
legitimate but must name a test, not a rationale.

---

### WR-06
**`deps_v2(t) ⊆ deps_v1(t)` per-theorem containment unimplemented.** · MAJOR · S3 · OPEN

Plan, honesty controls: *"the assertions are: per-theorem `deps_v2(t) ⊆ deps_v1(t)` on all 60
fixtures (additions require an individually-justified whitelist entry); directional `mean(v2) ≤
mean(v1)`, `K64_coverage(v2) ≥ 0.99614`, `zero_dep(v2) ≥ 0.112093`; bounded drift."*

Observed: the three directional assertions and the drift bound are all live as measurements. The
**per-theorem containment is not**, and neither is the whitelist mechanism — despite
`tools/measure/deps_v1_baseline.py` having grown `--per-theorem` explicitly for it (*"so v2 can be
checked for the containment the staged plan predicts rather than only the two means being
compared"*). Nothing in `tests/` or `Makefile` invokes that flag.

Containment is the assertion that catches a v2 dep that is *not* in v1 — i.e. an invented premise —
which none of the mean/coverage/drift comparisons can see. It is also the natural home for the
exactness direction WR-05 leaves uncovered, and the tool for it already exists.

**Verify:** `grep -rn "per_theorem\|per-theorem" tests/ scmd/ Makefile` → silent.
**Close by:** a `cpu_int`-tier test comparing v2 against a committed `--per-theorem` v1 extract over
the fixture set, with any addition carrying a named justification.

---

### WR-07
**60,167 elaborator-unconfirmed deps accepted on an unquantified explanation.** · MAJOR · S3 · OPEN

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

**Verify:** re-read `deps.jsonl` and bucket the unconfirmed deps by the syntactic position of the
written token (simp-argument list vs elsewhere).
**Close by:** a sampled audit — 100 unconfirmed deps, classified, with the distribution in the
measurement's `source` string. If the unfired-argument bucket dominates, the gate is justified as
written and this closes. If it does not, `0.80` is the wrong instrument.

---

### WR-08
**Deps figures carry no corpus-coverage qualifier.** · MAJOR · S3 · OPEN

`SUMMARY.json` on node1 reports `n_files_ok = 7996` of 8,169 — **173 files did not elaborate
cleanly** — and 362 files carry a non-empty `problems` list. The run's `n_failed: 0` means every file
produced a *record*, not that every file elaborated. Neither number appears as a measurement row,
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
**Close by:** a `deps.files_ok` (or equivalent) report-only measurement row, with the clean-vs-problem
split above in its `source` string.

---

### WR-09
**`corpus_mini` is 1.67 MB against a 500 KB criterion.** · MAJOR · S2 · OPEN

S2's acceptance criterion: *"`corpus_mini` < 500 KB covering all 10 categories"*. The fixtures budget
for the **entire** suite is *"~820 KB committed; >256 KB items ship as generator + sha256"*.

Observed: `git ls-tree -r -l HEAD tests/fixtures/corpus_mini` → 16 files, **1,674,192 bytes**. The 10
categories are met and are individually enforced by `test_every_category_is_populated`.

To the work's credit this is **not** silently exceeded: `tests/unit/test_lean_extract.py:96–103`
states *"The plan budgeted 500 KB; the real figure is ~1.7 MB because 35 modules' pruned infotrees
plus their sources are carried so extraction is replayed on real input rather than on a summary.
Pruning already cut it 12× from 19.5 MB. Recorded as a deviation rather than silently exceeded"*, and
asserts 4 MB total / 2 MB per file, the latter matching `.githooks/pre-commit`.

The gap is where it is recorded. It appears in a test comment and in **neither `config/gates.toml`
nor `reports/S2-M1-lean.md`** — so a reader of the committed evidence chain, which is the artefact
this project's whole reporting scheme exists to make sufficient on its own, does not learn that an S2
criterion was exceeded 3.3×. S2 is `green` and the overrun is invisible from the report.

**Verify:** `git ls-tree -r -l HEAD tests/fixtures/corpus_mini | awk '{s+=$4} END {print s}'`
**Close by:** a `fixtures.corpus_mini_bytes` report-only measurement in the S2 evidence, or a
`[S2.thresholds]` entry recording the revised budget and the reason — the same treatment
`theorem_headers_min` got. Re-emitting S2 is cheap; the tests already pass.

---

### WR-10
**Two S2 acceptance criteria silently became `report-only`.** · MINOR · S2 · OPEN

The S2 stage row asks for *"≈221,262 decls / 186,442 names"*. `reports/S2-M1-lean.md` emits
`corpus.declarations_v2 = 248,902` and `corpus.distinct_names_v2 = 248,885`, both with
`target: report-only`, so neither can fail. That is +12.5% and +33.5% against the plan's figures.

The divergence is plausibly correct — v2 counts all declaration kinds joined to an elaborator record,
including the 2,736 `private` declarations recovered via `privateToUserName?` that v1 never saw — and
both are printed beside their v1 values, so this is visible rather than hidden. What is missing is
the sentence saying *why* a criterion became a report. Contrast `theorem_headers_min`, where exactly
this situation was handled properly and at length.

**Verify:** compare the S2 row in the plan against the measurements table in `reports/S2-M1-lean.md`.
**Close by:** one paragraph in `[S2]` explaining the population difference, as was done for the
header floor.

---

### WR-11
**`canon_yield_min` claims pre-registration from an uncommitted file.** · MAJOR · process · OPEN

`config/gates.toml` states: *"PRE-REGISTERED BEFORE THE FIRST CANONICALISATION RUN — written here
while `canon.yield` had never been measured, so this is a prediction and not a description."*

The claim is consistent with every artefact I can see (no canon sample, no canon measurement, no
canon corpus output anywhere). But `config/gates.toml` is **modified and uncommitted**, so the
pre-registration is currently anchored to nothing stronger than a file mtime — and the mtime is
12:02, inside the same working session as the rest of the S3 work.

This is the one process finding that is cheap now and impossible later: once `s3-measure` has run,
no amount of care can restore the claim's force.

**Verify:** `git status --short config/gates.toml` → ` M`.
**Close by:** commit `config/gates.toml` **before** the first `s3-measure` invocation that produces a
`canon.yield`. A one-line commit is enough; what matters is that the threshold has a commit
timestamp that precedes the measurement's.

---

### WR-12
**Three thresholds have moved, all downward, with no single place that says so.** · MINOR · process · OPEN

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

**Close by:** a `## Threshold revisions` table in `SCOREBOARD.md` (or `gates.toml`'s header), one row
per move: stage, key, from, to, measured value, and a one-line reason. Regenerated, not authored.

---

### WR-13
**CLAUDE.md names an S3 input that S3 does not read.** · MINOR · docs · OPEN

CLAUDE.md: *"the artifact S3 consumes is at `$data_root/corpus/extract_v2/records.jsonl` (675 MB)"*.

`cmd_resolve_deps` (`scmd/lean/cli.py:432`) does not open it. It re-runs all 8,169 files through the
REPL, and it has to: dependency resolution needs per-atom `isBinder` from the infotree, which
`records.jsonl` does not carry. The design is right; the documentation is wrong, and the cost — a
second ~100-minute corpus pass — is real and worth stating rather than discovering.

**Close by:** correct the sentence in CLAUDE.md, naming `deps_v2/deps.jsonl` as S3's output and
saying that S3 re-derives rather than consumes, with the `isBinder` reason.

---

### WR-14
**`whitepaper.md` cites a report that does not exist.** · MINOR · docs · OPEN

The §3.2 v2 amendment reads *"evidence `reports/S3-M1-lean.md`"*. That file has not been generated.
Harmless if both land in the same commit; a dangling citation in the whitepaper if they do not.

**Close by:** emit the S3 report in the same commit as the whitepaper amendment, or drop the citation
until it exists.

---

### WR-15
**~3,400 uncommitted lines in one working tree.** · MINOR · process · OPEN

Six new `scmd/lean` modules, five new test files, one measure tool, plus 1,178 modified lines across
eight tracked files — none committed since `b3968e9`. S1 carried six intermediate commits for the
same volume of work and said so in its message. The plan's "one commit per plan item" makes a single
S3 commit correct at the end; it does not make an uncommitted working tree safe in the middle.

**Close by:** intermediate commits (the S1 precedent, `git -c core.hooksPath=/dev/null` for ones
carrying no evidence claim), or simply landing S3.

---

## Checked and found sound — do not re-litigate

Recorded so the next reviewer does not spend the time twice.

- **All four committed reports re-derive.** `python tools/scoreboard.py verify` → `ok` on S0, S0b,
  S1, S2, each with its evidence_id recomputed from its own content.
- **The node1 deps run is what the whitepaper says it is.** `SUMMARY.json` on node1 records
  `n_attempted/n_records/n_requested = 8169`, `n_failed: 0`, `wall_s 6022.5` (100.4 min), 16 workers,
  0 crashes, 0 timeouts, 0 retries, `mathlib fabf563a`, `repl 0cc6026` — matching §3.2's v2 provenance
  line and Appendix A4b exactly.
- **The corpus figures are re-derivable without Lean.** `measurements.json` was regenerated on the
  laptop from a copied `deps.jsonl` and reproduces the run's numbers; the gate set has since grown
  four keys and re-derivation still works. That property is doing its job.
- **The deps figures are not biased by non-elaborating files.** Measured; see WR-08's table.
- **The whitepaper amendment discipline is correct, and exceeds what was asked.** v2 rows sit beside
  v1 rather than replacing them, both K-coverage rows are given, Appendix A gains a new provenance
  entry (A4b) and a second caveat on A4 stating that the prediction's direction was right and its
  magnitude was not, with the cause. No `[m]` figure was altered.
- **S2 is attested on both hosts** with identical tier sets and identical counts — stronger than the
  scoreboard row conveys and stronger than the plan requires.
- **The latest suite is green where it ran.** 2026-07-31T11:30:16Z, hyperlolipop, `unit,cpu`: 408
  tests, 407 passed, 1 skipped, 0 failed, 0 budget violations, unit tier 0.77 s. The single red in the
  preceding session (`test_the_namespace_is_taken_exactly_never_reconstructed`) was fixed within the
  minute — ordinary red→green iteration, not a suppressed failure.
- **No S3 report exists and `SCOREBOARD.md` has no S3 row.** Correct: with WR-02 red and WR-03 absent,
  `status` would compute to `INCOMPLETE`, and nothing has been claimed that isn't true.

## Summary

The dependency half of S3 is done and its evidence survives inspection — including two adversarial
checks (the drift decomposition, the problem-file bias) that it passes. The canonicalisation half has
code and unit tests but has never run against anything, and its two pre-registered directional
measurements do not exist (WR-03, WR-04). Two gates are red or absent, which is why the stage is
correctly unclaimed.

The finding that would otherwise go unnoticed is **WR-01**: `axioms_ok` is in the module contract, is
absent from the code, and — unlike everything else here — is recorded by no test, no GAP id and no
report. Per the project's own rule, a known gap that is not `xfail(strict=True)` with a GAP id is a
gap nobody is holding.
