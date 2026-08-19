---
name: stage-audit
description: "Audit committed and in-flight SCMD work against the staged plan, the module contracts, config/gates.toml and the references/ library — then write or refresh WORK_REVIEW.md, re-executing every Verify command so the review is trustworthy rather than merely plausible. Use when asked to review the work so far, check conformity with the plan, audit a stage before claiming it green, verify that reports and logs support what a commit claims, check that a stage's external claims and citations hold against references/, re-audit or refresh WORK_REVIEW.md, or check whether its findings still hold. Triggers on: 'review the work', 'audit the plan', 'check conformity', 'is S3 really green', 'verify the evidence', 'do the citations hold', 'refresh WORK_REVIEW', 'is the review still accurate'."
---

# Stage audit — conformity of the built work against the plan

You are auditing, not building. The deliverable is `WORK_REVIEW.md` at the repo root: a list of
findings, each measured against a named piece of plan text, each carrying a command that a sceptic
can run to confirm or refute it.

The project's own honesty controls (`CLAUDE.md`, "Working rules that are enforced, not suggested")
apply to this review too. A finding you cannot make someone else reproduce is not a finding.

## Hard rules

1. **Never re-run the test suite.** Test execution is the working thread's job and a re-run
   invalidates nothing. Read `reports/_raw/*.json` — every pytest session writes one, with per-test
   outcomes, `tier_seconds`, `not_run` reasons, attestations, `git_sha` and `git_dirty`.
2. **Publish the exact bytes you ran.** Not a tidied version, not a generalised version, not the
   same idea re-typed. *Editing a command after running it discards its verification*, and this is
   the error that has actually occurred, three times, every time by someone who had verified an
   ancestor of the command and believed they had complied:
   - a script published with `r.get("proofs")`; what was run was `r.get("proofs") or r.get("decls")`
     — "simplified" for publication, and the published form divides by zero
   - a grep published repo-wide as `grep -rn "axiom" scmd/ tests/` claiming "silent"; what was run
     was scoped to four files — "broadened" for publication, and the published form hits the
     extractor's declaration-keyword regex
   - a command put into *this skill* as a re-derivation step, never run on this host, where it
     exits 2

   If you must reshape a command for readability, **re-run the reshaped form** and paste its real
   output. Copy from your transcript, never from memory.
3. **Never write "absent", "undisclosed" or "nowhere" until you have searched everywhere this
   project puts prose.** See *Before you claim something is missing* below. The one substantive
   error of the first edition was calling a deviation undisclosed when it was recorded in a test
   comment.
4. **The artifact under audit does not get to narrate itself.** `gates.toml` counts its own
   revisions, reports summarise their own status, commit messages characterise their own scope.
   Quote these as *claims*, then check them independently. The first edition repeated
   `gates.toml`'s "the second revision that loosens a bound"; the independent count is three, under
   an exclusion the file states but does not total.
5. **A mechanism is a hypothesis until measured.** "Non-elaborating files probably contribute empty
   dep sets" is plausible, consequential, and was false. Measure before it reaches the file; if it
   clears, publish it as cleared (rule 7).
6. **Do not fix what you find.** Report it. A patched finding is one the working thread never learns
   from, and the review loses its function as a record.
7. **Report cleared hypotheses too.** An adversarial check that the work survives belongs in the
   file — it is what stops the next reviewer re-spending the time, and it is evidence of the review's
   own good faith.
8. **Assume the tree moves under you.** The working thread commits while you write, and an audit can
   go stale in under an hour — findings have been closed between a review being drafted and being
   published. Re-derive immediately before publishing; see *Freshness* in the trust pass.
9. **Distinguish three kinds of gap**, because they have different remedies: unfinished work · a
   module-contract element absent from the code · work that is correct but recorded where the
   evidence chain cannot see it.

## Before you claim something is missing

This project records deviations deliberately and in prose, in at least six places — since
2026-08-01 that includes `references/`: `SOLUTIONS.md` records survey decisions per open problem
(four say "no external solution, and here is the in-repo `file:line` that already does it"),
`DISCREPANCIES.md` records citation defects both fixed and still open, and `notes/<key>.md` records
what a source actually supports. An absence claim is only as good as the search behind it, so run
all of these before writing one:

```bash
grep -rn "<thing>" scmd/ tests/ tools/ config/          # code and, critically, test comments
grep -rn -i "deviat\|budgeted\|the plan\|instead of\|WAS \|revised" config/gates.toml tests/
git log --all --grep="<thing>" -i                        # commit messages carry rationale here
grep -rn "<thing>" reports/*.md CLAUDE.md whitepaper.md
grep -rn -i "<thing>" references/SOLUTIONS.md references/DISCREPANCIES.md references/notes/
```

Then say what you found *and where*. "Recorded in a test comment but not in `gates.toml` or the
report" is a different, narrower and more useful finding than "undisclosed" — and the difference is
the working thread's good faith. When you find no disclosure anywhere, say which searches you ran.

## Sources, in order of authority

| source | what it settles |
|---|---|
| `config/gates.toml` | the pre-registered thresholds, `required_tiers`, `required_measurements`, `do_not_proceed_if` |
| `plan/plan.md` + the phase's `objective.md` | module contracts, per-stage acceptance criteria, the design decisions taken and why. **`objective.md` is the plan text a stage is audited against** — cite it by `plan/P<n>-<name>/objective.md` §S<stage>. Its sibling `caveats.md` / `gates.md` / `grounding.md` are digests and pointers: quote them as *claims* and check them against the authority (rule 4), exactly as you would `gates.toml`'s self-narration. A phase document that disagrees with `gates.toml`, `SCOREBOARD.md`, `reports/*.json` or `reports/gaps/*.json` is a **finding**, and the drift is the finding — not the number. |
| `~/.claude/plans/read-the-whitepaper-design-warm-micali.md` | the superseded single-document plan, kept unmodified. Editions 1–6 of `WORK_REVIEW.md` were audited against it, so a finding that cites it stays valid; a **new** finding cites `plan/` instead. |
| `reports/<stage>-<module>.json` + `.md` | what was claimed, and the computed `status` |
| `reports/_raw/*.json` | what actually ran — the only record of a red that was later fixed |
| `$data_root` artifacts on **both hosts** | `SUMMARY.json`, `measurements.json`, `run.log` from corpus passes |
| `references/` — `INDEX.md`, `notes/<key>.md`, `pdf/`, `SOLUTIONS.md`, `DISCREPANCIES.md` | what an external source actually says; whether an open problem already has an answer, in-repo or external; the frozen pre-correction whitepapers (`whitepaper.v*.orig.md`) |
| the source | last, and only to confirm presence or absence |

Resolve paths, never assume them:

```bash
python -c "from scmd.common.paths import load_host_config as l; c=l(); print(c.data_root, c.corpus_root)"
ssh node1 'ls -la /data/scmd/corpus/*/'      # long runs happen on node1; artifacts stay there
```

## The passes

Run them in order. Stop only if the repo is in a state where the question is moot.

### 1 — State

`git log --oneline -25`, `git status --short`, `git branch -vv`, `reports/SCOREBOARD.md`. Establish
which stage is claimed green, which is in flight, and how much is uncommitted. Read the plan's stage
row and module contract for the stage under audit before looking at any code.

### 2 — The committed evidence re-derives

```bash
python tools/scoreboard.py verify        # re-derives each .md from its .json, recomputes evidence_id
```

This is a re-derivation, not a test run — it is always in scope. Any row that is not `ok` is a
BLOCKER and stops the audit.

### 3 — Commit trailers against reality

For each stage commit: `git log -1 --format='%B' <sha>`. Check `Plan item:` names the stage's plan
row, `Host:` matches the host whose attestation appears in the report, `Report:` exists in the index,
and the `Tests:` counts match a session in `reports/_raw/`. `.githooks/commit-msg` enforces the
shape; you are checking the *content* against the session record it summarises.

### 4 — Plan criteria against gates

For the stage under audit, put the plan's acceptance-criteria row beside
`gates.toml`'s `required_measurements` and `[<stage>.thresholds]`, **clause by clause — not criterion
by criterion**. Criteria in that table are semicolon-separated compounds, and each clause is a
separate checkable claim. Classify each: **gated** · **report-only** · **absent**.

Splitting matters more than it sounds. S2's *"`corpus_mini` < 500 KB covering all 10 categories"* is
one criterion and two clauses; the first edition of this review checked the categories, found them
enforced per-category by a test, and never weighed the bytes — missing a 3.3× overrun that was
sitting in a row it had already read. Write the clauses out as a list first, then check them.

**Cite each clause to its document.** The staged plan's stage row and the M1 module contract are
different texts with different force, and requirements in the contract do not appear in the row. The
first edition attributed the contract's *"60 decls … plus 20 over-count traps … and 20 broken
proofs"* to the S2 row, which asks only for size and category coverage — inflating the apparent
miss. When the two differ, quote both and say which is the weaker.

A criterion that became `report-only` is the quiet failure mode — `status` computes to `green`
without it ever being able to fail. Two of S2's did. Report every one, with the measured value beside
the plan's figure.

### 5 — Threshold movement

```bash
grep -n "REVISED\|# was\|was [0-9]" config/gates.toml
```

Every pre-registered number that moved needs: the measurement that contradicted it, the reason it is
the *threshold* that was wrong rather than the work, and a commit that carries both.

**Count the revisions yourself** (hard rule 4). The file narrates its own revision history in prose
— "the one revision that lowers a number", "the second that loosens a bound" — and those phrases
carry stated exclusions that the file never totals. Enumerate every moved number across all stages,
then compare your count with the file's self-description and report both. Report the aggregate too:
a reader of `SCOREBOARD.md` sees greens, not the thresholds that moved to produce them.

**Pre-registration is a commit timestamp, never an mtime.** A threshold described as pre-registered
while sitting in an uncommitted file is anchored to nothing. Check `git status` on `gates.toml`
before accepting any such claim, and say so while it is still cheap to fix.

### 6 — Measurements against artifacts

Re-derive corpus figures from the artifact rather than trusting `measurements.json`; the project
builds every measurement to be re-derivable without a Lean toolchain, so use that property:

```bash
python -m scmd.lean.cli corpus-summary     # S2 — reads extract_v2/records.jsonl
python -m scmd.lean.cli deps-summary       # S3 — reads deps_v2/deps.jsonl
```

Both are host-local: they read `$data_root`, and a corpus artifact produced on node1 exists there
only unless someone copied it. On the laptop `corpus-summary` currently exits 2 with *"no records
at …"*. That is not a finding — it is a reason to `ssh node1` and re-derive there, or to check
whether the file was copied before concluding anything about it.

Then **attack the numbers**. Form the hypothesis that would make them flattering and test it
directly. Worked example from the first audit: 173 of 8,169 files did not elaborate cleanly, so
their proofs might contribute empty dependency sets — deflating the mean and inflating zero-dep,
manufacturing exactly the drift that forced a threshold revision. Measured by splitting `deps.jsonl`
on `problems`: clean files mean 2.5884 / zero 0.2625, problem files mean 2.5013 / zero 0.2405. The
bias runs the *other* way and is negligible. That check belongs in the file as a cleared hypothesis.

### 7 — Contract elements present in the code

Walk the module contract clause by clause and grep for each named element. This is what finds the
gaps no test records — a missing conjunct, a missing field, a fixture never built. Anything absent
here outranks everything else in the review, because by the project's own rule
(`xfail(strict=True)` + a GAP id is the only way to record a known gap) an unrecorded absence is one
nobody is holding.

### 8 — External claims against the reference library

The stage's evidence — report prose, `gates.toml` comments, its plan row, whitepaper sections
amended at the stage — increasingly leans on papers. `references/` is the archived proof for those
claims: `INDEX.md` the map, `notes/<key>.md` the verbatim quotes, `pdf/` the sources, `SOLUTIONS.md`
the open-problem survey, `DISCREPANCIES.md` the citation audit with its still-open items. Three
rules first:

- **Verify a number against the archived PDF, never against a search.** A web-retrieved summary
  misreported `prabhudesai2025diffusion`'s critical-compute constant as `2.12×10^15` (actual:
  `2.12×10^1.956`) — a correct constant made to look 13 orders of magnitude wrong. The check is
  local and cheap: `pdftotext -q references/pdf/<id>.pdf - | grep -n '<phrase>'`.
- **Do not re-litigate provenance.** Every arXiv ID in the library was fetched and title-checked on
  a date `CLAUDE.md`'s citation-hygiene block records. Authenticity is settled; what the paper
  *says* is what you audit.
- **A paper narrates itself too** — hard rule 4 applies to sources. `leang2026pythagoras`'s prose
  quotes a 23-point AR-vs-diffusion gap; its own context-matched control puts it at 11.4. Quote the
  table, not the abstract.

Then, for the stage under audit:

1. **Every bib key the evidence leans on** exists in `scmd.bib` and `INDEX.md` and has a note in
   `references/notes/` whose quote reproduces from the PDF. Four-surface consistency (`INDEX.md` ↔
   `scmd.bib` ↔ `CLAUDE.md`'s table ↔ whitepaper Appendix B) is asserted by
   `tests/unit/test_refs_library.py` — read its outcome from `reports/_raw/` (hard rule 1), then
   spot-check one key by hand across all four surfaces.
2. **Date every citation against the measurement it sits beside.** Prose carries no timing; the git
   log does. A citation or gate committed *before* the measurement ran is a pre-registration; one
   added after is a corroboration and must say so — WR-11's distinction, and the one property that
   cannot be repaired after the fact. MePo beside the BM25 sweep is corroboration (the sweep ran
   first); the near-miss four-sided checks are pre-registerable exactly as long as the bank pass has
   not run. A plan row moved by a literature pass gets pass 5's treatment: the source that moved it,
   and a commit that carries both.
3. **`SOLUTIONS.md` dispositions are claims, and some are commitments.** A row that names in-repo
   code (`ident_atoms` selects on `kind == "TermInfo"`) is checked by resolving its `file:line` — a
   moved function makes the survey stale, and the next searcher pays for it. A row that names a
   measurable ("report `refuted_frac` beside `reject_frac`", "sample the false-negative rate per
   `k1`", "measure preservation bias at S10") is classified exactly like a pass-4 clause: **gated ·
   report-only · prose-only** — and prose-only is a finding, rule 9's third kind of gap: a
   commitment recorded where the evidence chain cannot see it.
4. **Whitepaper amendment discipline.** Diff `whitepaper.md` against the frozen
   `references/whitepaper.v1.1.orig.md`: no **[m]** figure altered (a superseded figure gains a new
   row with its own provenance, never an edit), every `DISCREPANCIES.md` item marked ✅ APPLIED
   actually landed, its still-open items still open, and any new external claim in the amended
   sections has a note with a verbatim quote, not a paraphrase.

## Writing the findings

One section per finding, in this shape:

```markdown
### WR-NN
**One-line claim.** · SEVERITY · stage · STATUS

Plan text, quoted, with its source (module contract / stage row / honesty controls).

Observed, with file:line and measured numbers.

Why it matters — in terms of a claim the project rests on, not in the abstract.

**Verify:** a command you have run.
**Close by:** the evidence that retires it.
```

Severity: **BLOCKER** (trips a `do_not_proceed_if`, or a contract element is absent) · **MAJOR** (a
criterion unmet, unmeasurable or silently downgraded) · **MINOR** (the work is right, the record of
it is not). Status: `OPEN` · `IN FLIGHT` (someone is demonstrably working it — cite the artifact
mtime or the diagnosis in a draft) · `CLOSED (<evidence>)` · `WONTFIX (<reason>)`.

**When a finding fits two severities, choose by remedy, and say which you chose.** A criterion
exceeded but honestly recorded reads as MAJOR under "unmet" and MINOR under "the record is wrong";
which it is depends on whether closing it changes the *work* or the *record*. WR-09 sits exactly on
that line and is filed MAJOR because the bytes really are 3.3× over, not because the disclosure was
inadequate. Ambiguity here is real — resolve it visibly rather than silently.

IDs are monotonic and never reused. Keep a summary table at the top and a
**"Checked and found sound — do not re-litigate"** section at the bottom.

Where a criticism is narrower than it first looks, say so in the finding. "Recorded in a test comment
but not in the evidence chain" is a different and more useful statement than "undisclosed", and the
difference is the working thread's good faith.

## The trust pass — run this before every publish

The review's value is entirely in its reproducibility, so verify it the way you verify the work:

1. **Provenance.** For each `Verify` command, find the point in your transcript where you ran it and
   confirm the published bytes are identical. Any command you cannot point at — because you tidied
   it, broadened it, or composed it while writing — is unverified no matter how confident you are.
   This check catches the failure that rule 2 exists to prevent, and it is the one to run first
   because it is the one that has actually failed.
2. Execute **every** `Verify` command in the file, verbatim, in a fresh shell — including the ones
   whose provenance checked out, since the tree may have moved.
3. Compare each output against what the finding claims. A command that errors, returns nothing when
   the text implies output, or returns output when the text says "silent", is a defect **in the
   review**.
   **A `Verify` whose evidence is PROSE cannot detect its own closure, and this has now cost four
   findings.** A bare `grep` for a defective sentence is satisfied by the paragraph that *repairs*
   that sentence, so the finding keeps reproducing after it is fixed — WR-96's mechanism, and how
   WR-70 survived two editions, WR-109 three days, and WR-103 three days. Any `Verify` that greps
   prose must be written so a fix changes its output: either pin an expected count
   (`grep -c '<defect>' <file>   # expect 0`), or match the defective sentence **without** its
   correction marker (`grep -n '<defect>' <file> | grep -v 'REPLACED\|SUPERSEDED\|CORRECTED'`), or
   assert the *repaired* string is absent. Prefer a command that reads the artifact the claim is
   about — a JSON field, a `git log -S`, a line count — over one that reads a sentence about it.
4. Confirm every quoted plan sentence exists in the plan, every quoted paper sentence reproduces
   from its note or archived PDF (`pdftotext -q references/pdf/<id>.pdf - | grep -n '<phrase>'`),
   and every `file:line` still resolves — including the ones inside `references/SOLUTIONS.md` rows
   you relied on.
5. Confirm each severity: is the contract element really absent, or did you grep for the wrong
   string? Did you run the searches in *Before you claim something is missing*?
6. **Freshness.** The working thread commits while you write, and a long audit goes stale in under an
   hour — WR-08 was closed by the working thread between the review being written and the skill being
   tested against it. Immediately before publishing, re-run step 2 on the findings whose subject
   matter is under active work, and check mtimes on the modules and artifacts you cited:

   ```bash
   git status --short && git log --oneline -3
   ls -la --time-style=+%H:%M:%S scmd/lean/*.py "$(python -c 'from scmd.common.paths import load_host_config as l; print(l().data_root)')"/corpus/*/measurements.json
   ```

   Anything newer than the evidence you cited gets re-derived before it ships. Stamp the file with
   the audit's own time so the next reader knows what it was true of.

Traps that have already bitten, all worth a second look:

- **`reports/_raw/*.json` truncates `longrepr`.** A failure count read from a truncated assertion
  message may be wrong. Re-derive from the artifact, or say the message was truncated.
- **Record keys are not what you'd guess.** `deps.jsonl` rows hold `decls`, not `proofs`. Print
  `sorted(r.keys())` on one row before writing a script into the file.
- **Greps false-positive on Lean vocabulary.** `grep axiom` hits the extractor's declaration-keyword
  regex. Grep for the *checking* strings (`sorryAx`, `axioms_ok`, `#print axioms`) and scope to the
  files that would implement it.
- **`n_failed: 0` means every file produced a record, not that every file elaborated.** The other
  field is `n_files_ok`, and the two differ by 173.
- **A green scoreboard row does not mean the plan's criteria were gated.** Pass 4 exists for this.
- **A deviation recorded in a test comment never reaches the evidence chain.** Credit the disclosure,
  report the locus.
- **A web-retrieved summary is not a source.** The one that misreported a constant by 13 orders of
  magnitude read perfectly plausibly. If the PDF is in `references/pdf/`, nothing else is evidence.
- **"No precedent" is scoped to a literature.** §7.1's near-miss claim was true of the retrieval
  literature it was written against and false of theorem proving (`wu2025alchemy`). Before reporting
  an unsupported novelty claim, ask which literature it was written against — and check
  `references/SOLUTIONS.md`, which may already record the answer.
- **A citation beside a number does not date it.** Corroboration and pre-registration read
  identically in prose; only the git timeline separates them (pass 8, item 2).

## Re-auditing an existing WORK_REVIEW.md

When asked whether the review still holds:

1. Run the trust pass over the whole file. A finding whose `Verify` command no longer reproduces is
   either fixed or stale — determine which, do not assume the former.
2. For each apparently-fixed finding, check the `Close by` clause is actually satisfied. A gold
   oracle that reaches 1.0 by dropping the failing rows from its fixture has not been closed.
3. Move closed findings to `CLOSED (<commit or evidence_id>)` in place — never delete them. The
   history of what was wrong is the reason the file is trusted.
4. Add new findings with fresh IDs; run passes 1–8 again on anything committed since the last audit.
5. `references/` moves too — the library took two survey passes in a single day, and the second one
   reversed a §7.1 claim. A finding about an unsupported or unsourced claim may have been closed by
   a `SOLUTIONS.md` or `DISCREPANCIES.md` row rather than by a commit to code; check both before
   calling it stale, and credit the row as the closing evidence.
6. Update the pointer lines in `CLAUDE.md` and the plan if the blocking count changed.

## Wiring

`WORK_REVIEW.md` lives at the repo root — never under `reports/`, which holds only generated
artifacts and would fail `scoreboard.py verify`. It is referenced from two places, because the plan
lives outside the repo and is not auto-loaded: a note above the plan's stage table, and a paragraph
in `CLAUDE.md` after the plan pointer. Both name the blocking findings explicitly. Keep them in sync
with the file.
