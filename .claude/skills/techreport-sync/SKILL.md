---
name: techreport-sync
description: "Reconcile doc/techreport/ against what the SCMD project has actually become — gates.toml, SCOREBOARD, reports/, the gap ledgers, WORK_REVIEW and references/ — then update the LaTeX, re-stamp it to the commit carrying the corrections, rebuild, and refresh the maintainer's Dropbox copy. Use when asked to check the technical report against the project, refresh or update the report, find inaccuracies in it, check whether it is still true, bring it up to date with recent work, review it for clarity or self-containedness, or re-emit the PDF after the project has moved. Triggers on: 'update the report', 'is the report still accurate', 'check the techreport', 'the report is stale', 'refresh the tech report', 'review the report', 'compare the report to the project', 're-stamp the report'."
---

# Techreport sync — reconciling the report with what the project now is

The deliverable is an updated `doc/techreport/`, re-stamped and rebuilt: the same document, saying
true things about a repository that has moved. You are **transcribing, not measuring** — that phrase
is on the report's own title page and it is the whole contract. Every number in the report belongs
to an authority elsewhere in the repo. Your job is to find the ones that no longer do.

This is not `stage-audit`. That skill audits the *work* and writes findings into `WORK_REVIEW.md`.
This one audits the *document* and edits the document. When they collide — when the report is right
and the authority looks wrong — you stop and hand it to `stage-audit`. You never fix an authority
from here.

**Scope it before you start.** The report is ~86 pages across 24 `.tex` files. A full re-read every
time is neither affordable nor useful, and pass 0 exists to tell you which sections can be skipped.
What makes selective re-derivation honest is §1.4's *"what this revision re-derived"* paragraph:
whatever you did not check, that paragraph must say is carried forward unchecked.

## Hard rules

1. **No `[m]` figure is ever edited.** Project-wide rule, and it binds hardest here because a
   report is exactly where an edit looks harmless. A superseded measurement keeps its value and
   gains a pointer: `\superseded{341.9}{225.533}`, or a new row with its own provenance beside the
   old one. If you find yourself changing a digit inside `\meas{}`, you are doing the wrong thing.
2. **Authority order, and prose never wins.** `config/gates.toml` for thresholds and
   pre-registration · `reports/SCOREBOARD.md` for stage status · `reports/*.json` for `[m]` figures
   · `reports/gaps/*.json` for gap state · `WORK_REVIEW.md` for what an audit found. `CLAUDE.md`,
   `plan/*.md` and `whitepaper.md` are *narrative* — they are frequently the freshest thing in the
   repo and frequently the wrongest, and where they disagree with a `.json` the `.json` wins.
   `plan/TO-PLAN.md` is a post-it whose own header forbids it from carrying an `[m]`; the report's
   unsourced `enc_proj` 71.3% came from there and contradicted the report's own table.
3. **A proposal the repository has already implemented is a factual error, not staleness.** This is
   the highest-damage class and the easiest to miss, because the sentence still parses. At the last
   sync the report proposed F-16's stratification and F-18's payload keys; both had been
   pre-registered in `gates.toml` two commits earlier. A reader would have concluded the project had
   not done work it had done — and the report's whole claim on attention is that it does not do that.
4. **Never widen into `scmd/`, `config/gates.toml`, or `reports/`.** This is a document pass. It
   touches `doc/techreport/**` and nothing else. Re-emitting a report or moving a threshold from
   here would put a number into the evidence chain that no test produced.
5. **Build with `make`, never a bare `latexmk`.** `make -C doc/techreport all` runs
   `latexmk -pdf -outdir=build`. A bare `latexmk scmd-techreport.tex` writes the PDF and eleven aux
   files *into the source directory* — and you then inspect the stale `build/scmd-techreport.pdf`,
   see your edits missing, and start debugging the wrong thing. This has happened; it was caught
   only because page 1 still carried the old commit hash.
6. **The report's stamp is a claim about itself.** Check it (pass 0) rather than believing it. The
   last sync stamped `c2e7f0e` and the repository was 28 commits past it within a day.
7. **Every command in this file has been run on this repo.** Keep it that way. If you add a step,
   run it first and paste real output — a command that has never executed is the documented way
   these skill files rot.

## The surface map

Which authority governs which part of the report. Read it the other way too: a commit that touched
the left column tells you which sections to re-read.

| report | governed by |
|---|---|
| `00-roadmap`, §1.3 *Where the project stands* | `plan/plan.md` phase table · `reports/SCOREBOARD.md` (authoritative for any stage's colour) |
| §2 corpus | `reports/S6,S7,S7b,S8,S8b*.json` · `corpus_id` · `reports/gaps/S7b.json`, `S8b.json` |
| §3 architecture, §4 objective | `scmd/model/` · `reports/S9,S10*.json` · `\gategate{S9}` |
| §5 training | `reports/S11,S12*.json` · `references/gpu/notes/` (throughput, VRAM, the four-axis register) |
| §6 convergence | `reports/S16-runs-runs.json` · `reports/gaps/S16.json`, `S17.json` · the run store on node1 |
| §7 evaluation, the R4 gate | `\gategate{S17}` and `[S17.thresholds]` · `reports/S14,S15*.json` · `scmd/eval/` |
| §8 findings, §9 recommendations | `references/notes/`, `INDEX.md`, `DISCREPANCIES.md` · `gates.toml`'s pre-registration table · `WORK_REVIEW.md` |
| Part IV §10–§18 (G1…G7) | `references/INDEX.md` Tier G · `references/gpu/notes/optimizations.md` · the report's own `tab:flopsplit` |
| App A provenance | every host attestation in `reports/*.json` |
| App B contradictions | `references/DISCREPANCIES.md` |

## The five drift classes

Classify every finding as one of these before writing anything. The class decides the remedy, and
two of them are not "update a number".

**1 · REFUTED** — an authority now contradicts a claim the report makes. The report asserts
something false. *Worked example:* §6.6 said the sampler asymmetry "ran against the arm that has to
win"; `GAP-M3-005` refuted the companion direction claim and `gates.toml` now writes the direction
**unmeasurable until an AR checkpoint exists**. Remedy: restate to the ledger's own hedge, and name
the two asymmetries apart rather than softening one sentence.

**2 · LANDED** — the report proposes what the repo has since built (hard rule 3). Remedy: the
report already has an idiom for this — F-3, F-10 and F-13 each carry a *"What landed"* block, and
`tab:recs` marks the row **done** with the residue shown beside it. Follow it exactly, and say what
landed *beyond* what the finding asked for: F-18 asked for per-target counts and got
`_records_seed` and `_append_once` too, which are what make the number reproducible. Recording that
the repository over-delivered is the finding's own correction.

**3 · ORPHANED** — a new measurement or gap with no home in the report. Cheapest to find (`checks.py`
does it) and easiest to under-weight, because nothing in the document is wrong — it is merely
silent. Grade by whether the orphan changes how an *existing* section reads. `GAP-M7-004` (the
repair loop has no producer: three disablers on the CLI path and its sampler pinned at T = 0) does
— §4.6 called that curve merely "not yet exercised". The zero-gold/has-gold pass@1 inversion
(0.2778 against 0.0237, the stratum with nothing to select outscoring C1's own regime by 11.7×) is
the sharpest datum the project has on C1 and the report gave only the *ceiling* strata.

**4 · ARITHMETIC** — an internal identity that does not close. Re-derive rather than trusting;
`tab:flopsplit` has been checked end to end for all three tiers and is exact, so when a paragraph
disagrees with it, the paragraph is wrong. Watch denominators above all: `56.9%` is the pad share of
the **premise block** (5,120 positions), not of the memory (`n_s` = 5,248, where it is 55.5%), and
three sites asserted the wrong one. Watch marker inflation in the other direction too — G2's
packing row was marked `\proj{}` when `arch_bench` has an `[m]` for it, and the card's percentages
were `\proj{}` when they are plain arithmetic from `tab:flopsplit` and should be `\derived{}`.
`\proj{}` means *a transfer whose argument is the evidence*; it is not a synonym for "uncertain".

**5 · STRUCTURAL** — cross-references, numbering, labels. Cheap, and it is what a reader trips over
first. Part IV was drafted with six generations and had **G4 inserted mid-draft**; seven `\cref`s
and one "the fifth"/"the sixth" contradiction survived. Any insertion into an ordered series should
be followed by a sweep of every ordinal *word* as well as every `\cref` — the build catches broken
labels, never a correct label pointing at the wrong idea.

**And a sixth thing, which is not drift.** The report's stated reader has **elementary Lean and deep
neural-network knowledge**. Every sync should re-ask what that reader cannot resolve. The last one
found: the risk register (`R1…R14`) cited throughout with six risks never glossed; *admissible* used
20+ times before its §7.1 definition; the two verifier stages named but never explained; and
§2.1's 182,904 vs §2.7's 196,929 never reconciled, when the difference **is** `GAP-RUNS-009`
(182,904 + 14,025 = 196,929, exactly) and stating it turns a list of numbers into one mechanism.

## The passes

### 0 — Census

```bash
python .claude/skills/techreport-sync/checks.py
```

Five closure checks: stamp drift and which authorities moved · gap ids cited vs the ledger, both
directions · bibliography closure against **both** the worktree and HEAD · gate-key triage · build-log
baselines. Each prints its own false-positive classes. A closure check cannot tell you whether a
sentence is true; it exists so the reading pass never spends attention on what a set difference
would have found.

The bibliography check runs against HEAD as well as the worktree for a reason: the report has cited
keys that existed only in an *uncommitted* `scmd.bib` from a parallel session, so it built here and
would not build from a clean checkout. That is a real defect and invisible to `latexmk`.

### 1 — Read the commits, not the diff

`checks.py` prints every commit subject since the stamp. Read the **messages** — this project writes
the finding into the subject line ("the ambient floor is measured and pre-registered — a
zero-parameter policy scores 0.2650 against the pilot's 0.10375"), so the log is a fast index of what
changed *conceptually*. Then open the diffs for the authority files it flagged, in this order:

```bash
STAMP=$(grep -oP '(?<=\\reportcommit\}\{)[^}]*' doc/techreport/scmd-techreport.tex)
git diff $STAMP..HEAD -- config/gates.toml reports/gaps/ reports/SCOREBOARD.md
git log  $STAMP..HEAD --format='%h %s' -- WORK_REVIEW.md CLAUDE.md
```

`gates.toml`'s diff is the one to read closely and slowly. A new key there is either a class-2
LANDED (the report proposes it) or a class-3 ORPHAN (the report is silent), and its *comment* is
usually the pre-registration rationale in full — that comment is often better prose than anything
the report currently has on the subject, and it is quotable.

### 2 — The reading pass

Use the surface map to pick sections; read each against its authority with the five classes in hand.
Two habits that pay for themselves:

- **Open the `reports/*.json` beside the section, not the `.md`.** The rendered markdown is
  generated from the JSON and can lag it.
- **Attack the flattering reading.** Where the report and an authority agree, ask whether they agree
  because both are right or because the report copied the authority's own self-narration. A report
  quoting a gate's comment is quoting a claim.

### 3 — Arithmetic and structure

Re-derive every identity the report states, and every percentage in a Part IV card, from
`tab:flopsplit` and the geometry (`L_t` 128 · `K` 64 · `L_p` 80 · `L_y` 384 · `n_s` = 128 + 64×80 =
5,248). Where a card's number comes from a paper rather than from SCMD's own table, it is `\proj{}`
and the card must show *which* — G7's `2.89×` is `izacard2021fid`'s measurement, and SCMD's own
table gives 3.05× via the 91.8% `n_s`-dependent share, not 1.87× via the encoder share a reader
would reach for. Show both.

Then sweep ordinals and `\cref`s across Part IV if anything moved in the series.

### 4 — Write the update

Use the report's existing idioms; do not invent new ones.

| situation | idiom |
|---|---|
| a figure superseded | `\superseded{old}{new}`, or a new row with its own `[m]` provenance |
| a proposal that landed | a **`What landed (date, sha)`** block inside the finding, `tab:recs` row → **done**, residue shown |
| a claim an authority refuted | restate to the authority's own words, and say the direction is undecided if it is |
| a new measurement | `\meas{}` with host and date; §6 names its host, so anything you add there must too |
| an arithmetic result | `\derived{}` — reserve `\proj{}` for a cross-model/scale transfer |
| a gap | `\gapid{GAP-...}`, and check it against the ledger's `state` string, not your memory of it |

Two composition rules that are easy to get wrong. **Do not fix an overfull hbox by rewording a
sentence that carries a number** — factor a common `\code{}` prefix out, or insert `\allowbreak`
inside the long token. Rewording is how a figure quietly changes. And **a defensive hedge is not a
correction**: "may be" added to a refuted claim leaves the claim in the document. Restate it.

### 5 — Re-stamp, rebuild, verify

Re-stamp only if the maintainer wants it — it is a real decision, because a stamp asserts the whole
document was read against that commit. If you stamp, you must also extend §1.4's *"what this
revision re-derived"* paragraph to name the surface you actually checked, so that everything else is
explicitly carried forward unchecked.

```bash
make -C doc/techreport all                      # NEVER a bare latexmk — hard rule 5
python .claude/skills/techreport-sync/checks.py # section 5 re-reads the fresh log
python tools/scoreboard.py verify               # must stay EXIT=0; a doc pass cannot move it
python -m pytest tests/unit/test_refs_library.py tests/unit/test_refs_quotes.py \
                 tests/unit/test_reports_gap_prose.py -q
pdfinfo doc/techreport/build/scmd-techreport.pdf | grep -i pages
```

Baselines as of 2026-08-08: **0** LaTeX errors · **0** undefined control sequences · **0** undefined
citations · **0** undefined references · **2** `undefined` (pre-existing font-shape warnings in
`02-corpus.tex` and `11-arch-lit.tex`) · **4** overfull hboxes · 86 pages. Ship no regression on any
row. Then confirm by eye that page 1 carries the *new* commit — the one check that catches hard
rule 5's failure.

### 6 — Republish to Dropbox

The maintainer's reading copy lives at `~/Dropbox/LeanDLLM-literature/scmd-techreport-<date>.pdf`,
and a sync that rebuilds the PDF is not finished until that copy moves. It is the only place the
report exists outside the build directory, so a stale copy there is a stale report *in the only form
anyone reads*.

**Look at the overwrite target before writing over it** — this is the whole reason the step is
written down rather than left to a `cp`. Both sides identify themselves on page 1:

```bash
for f in doc/techreport/build/scmd-techreport.pdf ~/Dropbox/LeanDLLM-literature/scmd-techreport-*.pdf; do
  printf '%-58s %s pages  ' "$(basename $f)" "$(pdfinfo "$f" | awk '/^Pages/{print $2}')"
  pdftotext -f 1 -l 1 -q "$f" - | grep -oE 'commit [0-9a-f]{7,}' | head -1
done
```

**The filename is a judgement call, so confirm it.** Same name for a corrected revision of the same
edition — shared links keep resolving, and the commit on page 1 distinguishes the two. A new
`scmd-techreport-<newdate>.pdf` for a genuinely new edition, one written against different runs.
Getting this wrong is not recoverable by a second copy: overwriting an edition someone else is
citing destroys it, and minting a new name for a correction leaves the wrong one in circulation.

Then copy, and **wait for the daemon rather than assuming it** — `cp` returning does not mean the
file left the machine:

```bash
cp doc/techreport/build/scmd-techreport.pdf ~/Dropbox/LeanDLLM-literature/scmd-techreport-<date>.pdf
dropbox filestatus ~/Dropbox/LeanDLLM-literature/scmd-techreport-<date>.pdf   # poll until "up to date"
```

`dropbox status` reports the daemon overall (`À jour` on this host's French locale — the CLI is
localised, so match on the per-file `up to date` from `filestatus`, which is not). Report the page
count and commit of what actually landed, not of what you built.

## Traps that have already bitten

- **The PDF is a build product and never enters git.** `doc/techreport/.gitignore` covers `build/`.
  Do not add it, and do not commit unless asked.
- **A bare `latexmk` builds to the wrong place** (hard rule 5). The symptom is edits that "did
  nothing".
- **`plan/TO-PLAN.md` is not an authority.** Its own header says so. A figure sourced there needs a
  real one before it enters the report.
- **A per-step ratio over a rare class is noise.** §6.3's `ptr_frac_gold` is ~0.6%; read the bucketed
  `series_pack`, never a step row. This bit the project once already, at S16's pre-flight.
- **`\pend` that is no longer pending is class 2.** Sweep all eleven `\pend`/`\pendat` uses whenever
  a run finishes; they are the report's own list of things that were going to change.
- **A gap's `state` string is not binary.** The ledger writes `open-measured-at-S17`,
  `fix-written-inert-at-S17`, `fix-implemented-at-S7b`, `superseded-at-S7b`, `closed-by-withdrawal`.
  "Implemented" is not "closed", and the report must use the ledger's distinction, not a paraphrase.
- **Report status is computed, not asserted.** `SCOREBOARD.md` is authoritative for a stage's colour
  and `INCOMPLETE` is not a milder green. Three stages are RED **on purpose**, each with its red rows
  named — a sync that "fixes" the report to call them green has broken it.
- **Both hosts commit, and the report is built on the laptop.** Anything you add to §5/§6 needs the
  host that produced it named, because the report is otherwise scrupulous about this and an unhosted
  `[m]` reads as node1.

## Wiring

- Skill lives at `.claude/skills/techreport-sync/` — `SKILL.md` plus `checks.py`.
- The report's identity is two lines at the top of `doc/techreport/scmd-techreport.tex`:
  `\reportcommit` and `\reportdate`. They appear on the title page, in the `\thanks`, and in the
  abstract; changing the macro changes all three.
- Section files are `doc/techreport/sections/NN-name.tex`, included in order from the root file.
  Part IV is `10`…`18`; a new generation means renumbering, so prefer appending.
- Macros are in `macros.tex` (`\meas` `\derived` `\proj` `\pend` `\superseded` `\gategate` `\gapid`
  `\wrfind` `\cnum` `\code`, the `gencard`/`litverdict`/`wrbox` boxes, the TikZ block vocabulary).
  Reuse them; a new marker is a new convention and needs the maintainer.
- The reading copy is `~/Dropbox/LeanDLLM-literature/scmd-techreport-<date>.pdf`; refreshing it is
  pass 6, not an afterthought. A rebuild that stops at `build/` has not reached anyone.
