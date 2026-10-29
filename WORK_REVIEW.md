# WORK_REVIEW — conformity audit of the build against the staged plan

**Eighteenth edition — SCOPED to P16 / corpus_v5 (S40, S41, S42), audited 2026-09-19 23:20 UTC** at
`e05f9b7` on `corpus/v5-build` (the `corpus/v5-flt` lineage, 35 commits `2e0c35d..645fb52`, merged
with `p15/round` at `4e4625d` in this same worktree; the merge is `e05f9b7`). **This edition did NOT
re-run the seventeenth edition's `Verify` commands** — its 42 open findings stand as of 2026-08-22 and
are not re-verified here; the P16 lineage touched none of their subjects. It audits the corpus_v5 work
only: the four gate blocks, the FLT build, the P2M extraction and its provenance.

> **2026-10-29 — not re-audited since this edition.** The standing below still agrees with the
> findings table (`scmd.pm.registers.findings()`: 133 · 88 closed · 45 open). No edition has audited
> the corpus_v5c–v5e and v6 work (S43c–S50), which reached `main` with the `v6/gen1` merge of that
> date; the next `stage-audit` pass owes it.

**Standing: 133 findings · 88 closed · 45 open · 0 in flight** (as published; WR-126, WR-127, WR-129 and
WR-130 closed by the working thread on 2026-09-20; WR-131 and WR-132 were filed by it from the first
full corpus_v5 build, 2026-09-20 13:20Z — see their sections). Nothing is filed BLOCKER. **Four
new findings** ([WR-126](#wr-126)–[WR-129](#wr-129)): two are the record lagging the work (an S40
that is measured green and never emitted; a plan cell that still says the gate blocks do not exist),
two are the work itself — the extraction artifact carries **no provenance a freeze can key on**
(8,095 superseded records, two REPL binaries, one options fix, no marker for any of them, and the
host file that would re-extract on node1 pins the *other* binary), and the eval entry points still
**cannot verify an FLT target** (four call sites, no `sources`), which is the gold control the
extraction's own run record says is owed. **What came through clean is most of it, and every
number the S42 commit claims re-derives to the unit** from the artifact on node1 — see the
eighteenth-edition block under *Checked and found sound*, which carries the exact scripts.

> **The tree is stable.** `corpus/v5-flt`'s last commit is 2026-09-14 17:12Z; the artifact under
> `/data/scmd/corpus/v5_p2m_gcp/` has been byte-stable since 2026-09-14 06:37Z (twelve hourly pulls
> reading identical line counts and byte sizes). No test was run by this audit; the only pytest
> session in this worktree's `reports/_raw/` is the merge's own 83-test check. `tools/scoreboard.py
> verify` at the merge: **EXIT=0, 32 rows `ok`**, the same three long-standing stale-gate warnings.


**Review of:** `3ac2bd3` — the **45 commits since the sixteenth edition's audit point** (`bf555dd`):
the corpus_v3 **FREEZE** (257,349 examples at ×1.3345, all 13 required rows pass), the S27/S29/S18
emission batch that turned three measured campaigns into committed rows, the S26 signature
instruments, the **WL-channel campaign** pre-registered as `[S30]`/`[S31]`, and the merge that
reunited the laptop's S9b/S17/G.7 lineage with node1's · **seventeenth edition, audited 2026-08-22
11:05 UTC**

**Standing: 125 findings · 83 closed · 42 open · 0 in flight.** **Nothing is filed BLOCKER.**
Four close — [WR-86](#wr-86), [WR-91](#wr-91), [WR-98](#wr-98), [WR-115](#wr-115) — and three of the
four close because a lineage that could not see the finding had already answered it, which is this
file's recurring failure mode rather than the tree's. Five are new; **two of them are older findings'
own predictions coming true**, and **the fifth was found by the freshness pass, on a commit that
landed while this edition was being written**.

> **THE CARD IS BUSY WHILE THIS PUBLISHES, AND THE TREE MOVED DURING THE AUDIT.**
> `s28-pilot40m-repro` (pid 2309767) started **2026-08-22T10:29:05Z** and is past step 3,500 of a
> 100-epoch pilot reproduction control — the run `[S31]`'s clause makes the entry ticket for the
> three WL variant arms. It launched from **`43a53b2`**, and `3ac2bd3` landed **3m38s later**;
> re-deriving against the new HEAD changed nothing in the gate diff and produced one new finding,
> [WR-125](#wr-125). `git status --short` reads one untracked techreport patch besides this file;
> `config/gates.toml` is clean, so nothing published here is anchored to an mtime. **No test was run
> by this audit and nothing touched CUDA.** `tools/scoreboard.py verify` at publish: **EXIT=0, every
> row `ok`**, the same three long-standing stale-gate warnings (S7b, S8b, S16's
> `epochs_per_day 63.57 -> 72.62`), no new one.

**Zero numeric threshold value moved in 45 commits — and for the first time in this file's history a
threshold was REMOVED.** Parsing `gates.toml` at both ends and diffing every scalar: **44 keys added,
1 removed, 0 values changed** (the one "changed" key is `[S21].required_measurements`, a list that
gained two rows). The removal is `[S21.thresholds].cross_library_dup_count_max = 0`, and it is
disclosed to a standard this audit could not improve on: **40 lines** above the replacement row
naming the date (2026-08-18), stating that it moved **before any corpus_v3 example count existed**
(verified — the move is `5d00e62`, the freeze `fe2ef82`, 20 hours later), giving four reasons *none
of which is the number*, explaining why the old row **was never satisfiable** (no code path can drop
a statement-level cross-source near-duplicate) and why its name half **is zero by construction**
(`mathlib_wins` deletes the loser before emission), and taking the replacement bound `0.005` from
`near_dup_frac_max` rather than fitting a fresh constant. The old row is deleted rather than
commented out, deliberately, so no later reader mistakes a dead threshold for a live one.

**Four new findings.** **[WR-121](#wr-121)** (MAJOR) is [WR-79](#wr-79)'s durable half recurring for
the fourth time, and WR-79 predicted it in writing: `[S31]` — pre-registered 2026-08-21 to authorise
**three 100-epoch pilot arms** — declares 30 `required_measurements`, of which **six have no
producer**, and the six are exactly the two families its own clause names as *the* decision rule
(`eval.pointer_mrr_delta_*`, "transfer of the proxy result is decided on") and *the* adoption headline
(`eval.pass32_ambient_complement_*`). Both strings occur **0 times under `scmd/`**. The generic guard
WR-79's *Close by* asked for exists **by name** —
`test_every_gate_with_required_measurements_is_satisfiable` — and asserts only that the keys are
dotted strings. **[WR-122](#wr-122)** (MAJOR) is [WR-48](#wr-48)'s, also recurring, also on the
priority-1 deliverable: corpus_v3's `shard.n_examples` row states *"Dropped 21489"* and then itemises
**19,452**, and the missing **2,037** is exactly `n_sorry_bearing` (597) + `n_unbuilt_module` (1,351) +
`n_cross_source_loser` (89) — three drop paths added to `BuildStats.n_dropped` without being added to
the sentence whose whole job is to name drop reasons. The guard *written for WR-48*
(`test_the_drop_breakdown_sums_to_the_total_it_states`) passes, because it hand-writes its own
`n_dropped` in a synthetic fixture and never crosses the seam to the real builder — S16's own lesson,
in the test written to prevent the defect it now cannot see. **597 `sorry`-bearing blocks were screened
out of the frozen corpus and the number appears 0 times in the committed report**, beside a
zero-tolerance `emitted_sorry_count = 0` that the screen is what satisfies. **[WR-123](#wr-123)**
(MAJOR): a committed run-stage report records **nothing** about whether the RUN it scores came from a
clean tree — `run.git_dirty` lives in the store and is rendered in M6's live dashboard, and no
emitter puts it in a row. `[S27]`, now green and cited as the entry ticket by `[S28]`, `[S29]`,
`[S30]` and `[S31]`, scores two runs that **both** read `git_dirty = 1`, while the report's own
boilerplate asserts *"A training run refuses a dirty tree instead, since its numbers would be
attributable to no commit"* — [WR-75](#wr-75)'s sentence, now misdescribing the runs the report
exists to score. `git_diff_sha`, the one function that would make a dirty run reproducible in
principle, has **zero callers**. **[WR-124](#wr-124)** (MINOR) is against this file: **7 of the 42
open findings' `Verify` blocks are wrapped in `ssh node1`**, which fails on publickey *from node1* —
the host the project has run on since 2026-08-15 and the host the data is on — and three more
([WR-118](#wr-118)/[WR-119](#wr-119)/[WR-120](#wr-120)) carry no `Verify` block at all. All ten are
repaired in this edition. **[WR-125](#wr-125)** (MAJOR) was found by the freshness pass and is the
sharpest thing in the range: `[S30].do_not_proceed_if` read *"The [S28] control launch on node1 DOES
NOT START until the HANDOFF.md hardware prescription (Memtest86+ overnight pass, DRAM one notch down)
is on record"*, `s28-pilot40m-repro` started at **10:29:05Z** from `43a53b2` — that tree, that clause,
no Memtest86+ pass — and the *"or its DATED WAIVER"* limb plus the emitter branch that makes a waiver
pass (`ok = bool(md.get("passed")) or bool(md.get("waived"))`, replacing `ok = bool(md.get("passed"))`)
were committed at **10:32:43Z**, three minutes and thirty-eight seconds after the launch. Pre-registration
row 30's own column reads *"waiver predates the S28 launch"*, which is true of the `$data_root`
record file (10:27Z) and false of the clause and the emitter. The decision is the maintainer's and is
not in question; what moved after the fact is the rule.

**Two open findings sharpen and one is now worse than filed.** **[WR-71](#wr-71)** was a hypothetical
about R4's machinery; it now bites two `is_gate = 1` runs. **16 of the 19 runs in the store read
`status = 'running'` with `finished_at IS NULL`, and the only 3 that carry a `finished_at` are the 3
that FAILED** — `s18-main150m` and `s29-main150m`, both complete and both `is_gate = 1`, still read
`running`, so `declare_comparison`/`decide_comparison` still cannot fire. Its `Verify`'s `systemctl … | grep -c scmd` limb now returns **7** and reads as
*"units exist"*: all seven are transient `systemd-run` scratch units, all failed, none a training unit
and none carrying `ExecStopPost=finalize`. **[WR-108](#wr-108) narrows to one limb**: the R4 retirement
did reach `doc/techreport/` (four section files carry it; `00-roadmap.tex` no longer says *"kills the
project"*), but **F-20 still says the six `gate.*` rows are computed nowhere** at
`08-gaps.tex:97` against 5–9 hits each under `scmd/`. **[WR-116](#wr-116) narrows to its durable
half**: the merge recomputed every library count correctly (`353` bib = `353` notes = `341` PDFs + `12`
NO_PDF, and `CLAUDE.md` now states 353/341/12), while nothing still checks a count `CLAUDE.md` or
`INDEX.md` *states* — `CLAUDE.md:1369` reads *"the library is **269**"*. **[WR-93](#wr-93) narrows to
`HANDOFF.md`**, where the sharpening is the point: line 207 still reads *"**R4 is the gate, and R4 kills
the project.** Do not start the 3.96-day main run until pilot-40M…"* — against a gate retired
2026-08-11 and a main run that has now finished **twice**.

**What came through clean is the larger part, and four items deserve naming.** **The corpus grew
where it was supposed to**: mathlib contributes **192,853** rows to corpus_v3 against corpus_v2's
192,836 — a delta of **17** — so all **64,496** of the growth is the 66 new libraries, and
GAP-M2-018's two-source regression (the pilot came in 564 examples *smaller*) is repaired rather than
diluted. `n_examples = 257,349` **re-derives from the artifact's bytes** without reading any
measurement file (`premise.off` is 2,058,800 bytes = 8 × 257,350 offsets). **The merge is the most
careful thing in the range**: it is a merge rather than a rebase *because* three committed reports pin
`provenance.git_head` at commits reachable only from one side, it says in its own message that no test
would have caught a rebase ("an integrity defect and not a mechanical one"), and all three SHAs
`cat-file -e` and are ancestors of HEAD. **`MIN_KEYS` and `NO_PDF` were RECOMPUTED from the merged
tree rather than taken from either side**, which is the one thing that would have silently re-broken
the `keys - pdfs == NO_PDF` set-equality. And **`61beb5f` discloses a defect nobody would have found
by reading**: `make report-S27` adopted a *concurrent session's* 3,264-test run because `newest_raw()`
picks by mtime — self-filed as [WR-118](#wr-118), and the status guard held only by luck.

**Reviewed against:** `config/gates.toml` (parsed at both ends, not grepped), `plan/plan.md`,
`reports/SCOREBOARD.md`, the committed reports, `reports/_raw/` (451 sessions), `reports/gaps/*.json`,
`tests/`, the source, `/data/scmd/metrics.sqlite3` (read-only), `/data/scmd/shards/corpus_v3/`,
`/data/scmd/data/s30_v1/`, `~/GraphTokennizer` at `942b589`, `doc/techreport/` and its built PDF,
node1's user systemd journal and the live process table.

---

**The sixteenth edition's header follows, kept because its reasoning still reads.**

**Review of:** `bf555dd` — the **43 commits since the fifteenth edition's audit point** (`bc1f02a`):
the 2026-08-16 reconciliation merge, S21's corpus_v3 repairs, the S18 pointer-blind finding and the
guard it forced, the S27 correction-ladder rung, S28's pre-registration and same-week deferral, and
**S29's live ~3.9-day main run** — plus the uncommitted working tree, 216 paths, of which 156 are the
Tier I/J reference expansion · **sixteenth edition, audited 2026-08-18 10:48 UTC**

**Standing: 120 findings · 79 closed · 41 open · 0 in flight** *(WR-118/119/120 filed by the
working session on 2026-08-22, not by an audit edition — the same shape as the S21e thread
filing three gap entries against itself; **WR-115 CLOSES** at `61beb5f`. Previously 117 · 78 ·
39 as reconciled at `973d93c`,
2026-08-19 — see the reconciliation note below; the edition as authored at `bf555dd` read
**74 closed · 42 open · 1 in flight**)*. **Nothing is filed BLOCKER.**
[WR-102](#wr-102) **CLOSES**, and it closes in the way this file exists to catch: by `27e5efb`
(2026-08-14), which removed the refuted comment and replaced it with one naming all **11** sources by
name — *three days before the finding was published*. The fifteenth edition was authored on a lineage
that did not carry that commit, and the reconciliation merge brought the fix in after the finding.
The audit was right and was already answered; only the two records did not meet.

> **THE CARD IS COMMITTED AND THE TREE IS DIRTY WHILE THIS PUBLISHES.** `s29-main150m` (pid 3172315)
> is **21 h 32 m** into the corrected ~3.9-day main run — step 62,215 of ~264,400 at 10:55:36Z, holding 22,552 MiB — launched **22 seconds after `bf555dd` was committed**, from the
> pinned worktree `~/LeanDLLM-s29`. `git status --short` reads **216** entries and did not move during
> this audit; `config/gates.toml` is **clean**. **No test was run by this audit and nothing touched
> CUDA.** `tools/scoreboard.py verify` at publish: **EXIT=0, every row `ok`**, the same three
> long-standing stale-gate warnings (S7b, S8b, S16's `epochs_per_day 63.57 -> 72.62`), no new one.

> **RECONCILIATION, 2026-08-19, at `973d93c`.** A pass over the open set found that **the audit,
> not the tree, was stale in five places** — which is [WR-96](#wr-96)'s mechanism operating on this
> file. **[WR-109](#wr-109) CLOSES** (`c1abd58`, 2026-08-16 — all three P9-main documents carry
> `REPLACED`/`SUPERSEDED`, verified) and **[WR-96](#wr-96) CLOSES** (the trust-pass rule landed in
> `.claude/skills/stage-audit/SKILL.md`). Four more are **narrowed against their own Verify blocks,
> each re-run**: [WR-93](#wr-93) (the `plan/plan.md` limb is fixed; the CLAUDE.md line drifted
> `:374` → `:508-511`), [WR-94](#wr-94) (three tests now read `node1-v3.toml`, but all three collapse
> it to a **set**, so ORDER is the residue), [WR-91](#wr-91) (the keys have producers now; the
> binding does not — `grep -rn '"S22"'` returns 0 and `ladder-gate` is restricted to S28/S29), and
> [WR-62](#wr-62) (re-verified: the pytest guard exists, `foreign_compute_apps` occurs **0** times
> under `scmd/`, so the measurement CLIs are still unguarded).

> **ADDENDUM, 2026-08-18 14:52 UTC, at `5d00e62` — four commits and four hours after this edition
> published, two of its four new findings are already closed.** `cdca732`, `79b356d`, `e4c8b90` and
> `5d00e62` landed the S21e extraction repairs, eight S21e gap entries, the v3 config files and this
> edition itself. **[WR-114](#wr-114) CLOSES on both limbs** — the two `test_gap_ledgers` repairs and
> the P9 cell's rewording are committed, and re-deriving the guard's predicate over
> `git show HEAD:plan/plan.md` returns **0 violations**. **[WR-117](#wr-117) CLOSES** —
> `config/sources/v3-exclusions.json` is committed with all 12 entries, and the close condition's one
> ambiguity is resolved in the finding itself. **[WR-115](#wr-115) STANDS, untouched**: `make
> report-S27` has still not run, `git log --all -- 'reports/S27*'` is still empty, `SCOREBOARD.md`
> still computes no S27 row, and `s29-main150m` is still running against a `[S29]` clause that cites a
> green nothing computed. The finding whose subject was *the record* closed in four hours; the finding
> whose subject was *the evidence* did not, which is the distinction worth carrying.

**Zero numeric threshold moved in 43 commits, and this edition checked it structurally rather than by
grep.** Parsing `gates.toml` at both ends and diffing every scalar: **97 keys added, 0 removed, 2
changed — and both changes are additive** (`[S21].required_measurements` gained `shard.yield_vs_v2`
and `sources.excluded_count`; `[S21].do_not_proceed_if` gained a *new refusal*). The one prose edit
to a stop clause **strengthens** it. That property now holds over 97 commits.

**Four new findings, and the first two are one decision seen from two sides.** A fifth was drafted
and withdrawn during this edition's own trust pass — see the note at the end of this header.
[WR-114](#wr-114) (MAJOR): `ae8a29c` wrote the bold span **`[S27] EMITTED GREEN 2026-08-17`** into
`plan/plan.md`, which turns `test_plan_tree.py::test_no_phase_keyed_row_calls_a_stage_done_that_the_scoreboard_does_not_carry`
— a guard committed **one commit earlier** — RED, because `SCOREBOARD.md` computes no row for S27;
its `Tests:` trailer cites a real 97-passed session over exactly that file set which ran **70 seconds
before the span existed**. `bf555dd` shipped on top without disclosing the red, HEAD is still red on
it 21 hours later, the repair exists only in the working tree — and the live S29 run records
`git_sha = bf555dd2, git_dirty = 0`, so its provenance is that HEAD. [WR-115](#wr-115) (MAJOR): the
`[S29].do_not_proceed_if` stanza that authorises this spend *after* deferring its reproduction control
rests on *"[S27] emitted GREEN on all 26 rows before this launch"* — and that green exists in no
committed report, no `SCOREBOARD.md` row, and therefore never passed `tools/scoreboard.py`'s own
INCOMPLETE refusal. The 26 rows do all read `pass` in `$data_root` (re-derived here); what is absent
is the computation this project reserves the word for. [WR-116](#wr-116) is against the in-flight Tier I/J
pass, and its force is a contrast rather than a number: **every** library count `CLAUDE.md` states is
stale (`260 entries, 254 archived PDFs` against **340/329**; `43 of 45`, unchanged since `737ce03`;
`256`; `six in 248` against 11) while **every** count a test reads was updated correctly by the same
pass — `.githooks/large-allowlist` says 329 and is asserted against the directory, `NO_PDF` says 11 and
is asserted by set equality. The defect is the missing guard, and the precedent for it sits four lines
away in the same file. [WR-117](#wr-117) (IN FLIGHT) is the one hedge on WR-103's close:
`source_accounting` is committed and the exclusion list that sets its strictness is not, and it has
gone from **3 to 12** entries, moving the must-emit count from 76 to 67.

**All forty-one open findings carried in were re-verified where a command exists; none closes beyond WR-102 and
none was found stale.** Three sharpen. **[WR-101](#wr-101) sharpens hard**: `scmd/lean/cli.py:666`
still says *"Measured 2026-08-14: 14 of the 79 configured sources were in this state"*, and the
re-derivation today returns **0** — the finding read 10 at 08:07 and 8 at 08:20 on 2026-08-14, and the
snapshot has now decayed to nothing while the docstring holds. **[WR-105](#wr-105)/[WR-64](#wr-64)/[WR-65](#wr-65)**
stand and their window has closed: no session since 2026-08-14 executed a `gpu24` tier, the journal
records no further attempt, and the card is now committed for ~3 more days. **[WR-71](#wr-71)** stands
with a sharper statement of its own mechanism: **15 of the 18 runs in the store read
`finished_at IS NULL`, and the only 3 that carry it are the 3 that FAILED** — every run that
*completed*, s18-main150m's 100 epochs included, still reads `running`. **[WR-91](#wr-91)** stands
narrowly: producers for `eval.pass32_file` now exist, but `ladder-gate`'s `--stage` is
`choices=("S28", "S29")`, so `[S22]`'s rows still have no reachable one.

**What came through clean is the larger part, and two items deserve naming.** **The correction worked.**
`s29-main150m` reads `ptr_frac_gold` **mean 0.005481** (min 0.001674, max 0.015713) over 62,215 steps,
against `s18-main150m`'s **0.0 at both min and max over all 263,800** — GAP-RUNS-016's instrument, the
one nobody read for 3.96 days, now reads a live rate, and all three of the stage's gated live rows sit
inside bands pre-registered before the run began (`epochs_per_day` **26.067** against 26.02 ± 10%,
peak VRAM **14.191** against 14.50, gold-pointer inside `[0.001154, 0.028845]`). **And the two derived
pins re-derive exactly**: `26.08 × 2638/2644 = 26.0208 → 26.02`, and `14.206 × 1.02 = 14.49 → 14.50`,
the second disclosed in place as a *successor* pin with the sentence *"[S18]'s own bar is NOT moved —
its row stays red in its own stage, which is the record."* Separately, the WR-79/WR-91/WR-98 shape was
tested on all three new blocks and **does not reproduce**: every row `[S27]`, `[S28]` and `[S29]`
declare has a producer, built as an f-string family in `scmd/report/s27.py` and `scmd/report/ladder.py`
— a literal grep says "no producer" for 16 of S27's 16 rows and is simply wrong. See
[Checked and found sound](#checked-and-found-sound--do-not-re-litigate).

**Reviewed against:** `config/gates.toml` (parsed at both ends, not grepped), `plan/plan.md`,
`reports/SCOREBOARD.md`, the committed reports, `reports/_raw/` (293 sessions), `reports/gaps/*.json`,
`tests/`, the source, `/data/scmd/metrics.sqlite3` (read-only), `/data/scmd/data/s27_v1/`,
`/data/scmd/corpus/v3c/sweep.json`, `references/pdf/`, node1's user journal and the live process table.
**Reviewer:** a separate audit thread via the `stage-audit` skill, on node1. **A refresh was already
in flight in the working tree when this began** — `WORK_REVIEW.md` carried an uncommitted 2026-08-18
close of [WR-103](#wr-103) — and it is kept rather than overwritten.

**One finding was drafted and withdrawn by this edition's own trust pass, and it is recorded because
the skill's rule 7 asks for it.** A MINOR row was written against the Tier I/J pass for *"nearly
doubling the machine-unverifiable quote surface — 5 new `NO_PDF` entries carrying 37 verbatim block
quotes no test can ever re-check"*, with `CLAUDE.md`'s *"only six in 248"* as the plan text. Executing
its own Verify block refuted the interesting half: `NO_PDF` is a maintained frozenset in
`tests/unit/test_refs_library.py:63-68`, asserted by **set equality** at `:209`, so such an entry
cannot be added silently; the constant's comment says the doubling was deliberate and why; and each of
the five notes discloses better than the six incumbents do. What survived is only the stale aggregate
in `CLAUDE.md`, which is [WR-116](#wr-116). Two of that draft's three Verify annotations were also
wrong on execution — a `grep -c` published as *"0 — no guard reads the totals"* returns 1 (it matches
`2606.12594`), and one published as *"silent"* prints two lines. Both were corrected against their real
output before publication rather than reworded, which is rule 2 doing the work it exists for.

> **The fifteenth edition's header follows, kept as history. `reports/SCOREBOARD.md` settles status.**

**Review of:** `bc1f02a` — the **one commit since the fourteenth edition's audit point**, which is
that edition's own publication plus the two figure corrections it forced; and `9bcd8b6`, which landed
**three minutes before that publication and is outside the fourteenth edition's stated range**, so
this is the first pass over it · **fifteenth edition, audited 2026-08-14 08:20 UTC**

**Standing: 107 findings · 71 closed · 36 open · 0 in flight** *(as authored on node1 on 2026-08-14 —
the 2026-08-16 reconciliation then merged the laptop's independent 2026-08-11 audit as edition 13b,
adding six OPEN findings renumbered WR-108…WR-113: merged standing **113 findings · 71 closed · 42
open**; the note under the fourteenth edition's header explains)*. **Nothing is filed BLOCKER** and
nothing in this edition changes that. [WR-100](#wr-100) **CLOSES on both its limbs**, and it closes
the way the project's own discipline prescribes: `bc1f02a` corrected the transcribed total in place
(3,551 → **3,511**, re-derived here at 3,511 with `table_N_rowN_kN_margin` = **1,425** exact, as in
the edition), and restated all four surviving `37.2%` loci — `scmd/common/paths.py`,
`scmd/lean/corpus.py`, `config/sources/generated-subtrees.json` and `tests/unit/test_corpus_screens.py`
— against the 0.295–0.364 range with both chunkers named and the words *"do not restate it"*. The
derived `20,477 of 32,599` that inherited the withdrawn denominator is gone rather than reworded.

> **THE BOX IS BUSY AND THE TREE IS MOVING WHILE THIS PUBLISHES, and two of this edition's figures
> moved inside it.** `s18-main150m` (pid 2048351) is **1 d 15 h 19 m** into its 3.96-day gate run
> holding 23,650 MiB; the corpus_v3 sweep was **stopped at 08:06:29Z** mid-`validator` and replaced
> by `scmd-build-roots.service`, which finished `DONE` at 08:14:49Z; and `git status --short` went from
> **clean at 08:04 to 10 entries at 08:19 and 13 at publish** — modified `doc/techreport/sections/*.tex`
> plus an untracked `21-after-gate.tex`, i.e. a `techreport-sync` pass started under this audit
> (`reports/_raw/` grew from 155 to 164 sessions in the same window). **No test
> was run by this audit and nothing touched CUDA.** `tools/scoreboard.py verify` at publish:
> **EXIT=0, every row `ok`**, the same three long-standing stale-gate warnings (S7b, S8b, S16's
> `epochs_per_day 63.57 -> 72.62`), no new one. `git diff 7ee30de..bc1f02a -- config/gates.toml` is
> **empty** — zero threshold movement continues, now over 54 commits.

**All thirty open findings were re-verified, Verify blocks executed verbatim. One closes, none
narrows, twenty-nine stand** — WR-48, WR-51, WR-60, WR-62, WR-64, WR-65, WR-66, WR-71, WR-75, WR-76,
WR-79, WR-80, WR-81, WR-82, WR-85, WR-86, WR-87, WR-88, WR-89, WR-90, WR-91, WR-92, WR-93, WR-94,
WR-95, WR-96, WR-97, WR-98, WR-99, each with its published command re-run in this checkout. Three
sharpenings worth carrying: **WR-90 recurs a sixth time** — `bc1f02a`'s own trailer says 2,729 passed
where both sessions at its tree state record 2,726, exactly the +3 the finding predicts, with the
5-xfail/skip bookkeeping accounting for the rest; **WR-89**'s run is now 112,543 steps deep with the
same 14.2006 GB maximum against a 13.870 bound; and **WR-71**'s mechanism holds while its observation
does not — six `scmd-*` systemd units now exist on node1 where the finding counted zero, and every one
of them is a transient `systemd-run` unit whose `ExecStopPost` is **empty**, so `finished_at` is still
written by nothing.

**Seven new findings, and five of them come from two records this project has never audited: the
corpus_v3 sweep's own `sweep.json` and node1's systemd journal.** [WR-101](#wr-101): `9bcd8b6`'s
cohort — *"14 OF 79, filesystem-verifiable without Lean"*, and the shipped docstring says
*"Measured 2026-08-14: 14 of the 79 configured sources"* — is a snapshot of a **mutable filesystem**
that read 10 at 08:07 and **8 at 08:20**, and the class it names is **27 of the 75 swept sources**, of
which the filesystem half sees only the smaller part; worse, the repair its own error message
prescribes (`lake build <Lib>`) was tried on 7 of them by the working thread during this audit and
**left 5 still missing their root olean**. [WR-102](#wr-102): for **11** of the 17 sources that fail
with the new probe's diagnostic the workspace contains **no mathlib at all**, so what did not resolve
is `Mathlib`, not the source's module the message blames — and `scmd/lean/cli.py:652`'s comment
asserting *"every acquired source builds against mathlib at our pin"* is refuted per-workspace,
without Lean. [WR-103](#wr-103): `7ee30de` verified the frozen 79-source list with `selfcheck`, whose
per-source check is `Path(s.module_root).is_dir()` — 79 directories exist — while `[S21]` pins no
bound relating that 79 to `shard.source_count`, so a corpus_v3 built today from 48 usable sources
would go green with nothing red. [WR-105](#wr-105): the two `gpu24` commands WR-64 and WR-65 call
*"one command from discharged"* **were run on 2026-08-12 at 06:08 and 06:10 UTC and both failed**, on
an interpreter (`~/miniconda/bin/python`) whose torch resolves from the orphaned
`~/.local/lib/python3.13` user-site tree `CLAUDE.md` warns about — and the attempt is recorded nowhere
in the repo. The other three are [WR-104](#wr-104) (GAP-M2-016's corrected entry still carries a total
40 below re-derivation under its own stated regex), [WR-106](#wr-106) (four of the fourteenth
edition's Verify blocks do not print what they say, one of them because it was run in an agent
worktree where `reports/_raw/` does not exist) and [WR-107](#wr-107) (the priority-1 corpus pass is
driven by shell scripts in a session-scoped `/tmp` scratchpad under transient units).

**What came through clean.** `bc1f02a` is a model correction commit: it fixed **only** what the audit
refuted as a figure, said so in its own message, left every finding it disagreed with unfixed and
recorded rather than argued, moved no threshold, and propagated the BLOCKER re-scope into `CLAUDE.md`
and `plan/plan.md` per the skill's wiring rule while keeping every earlier edition's paragraph as
labelled history. GAP-M2-016's correction is disclosed in the entry rather than silently applied
(*"corrected in place rather than annotated because it was a transcription of a total no lexer
reproduces"*) and names both re-derivers. `9bcd8b6`'s two guards are real and mutation-proven, and its
mechanism story — `processHeader` answers an unresolvable import with a near-empty environment plus a
diagnostic the pinned REPL drops — **reproduces from the sweep record on 17 sources**, which is
stronger evidence than the commit claims for itself. The sweep driver's resume semantics survive
adversarial reading: an orphaned `running` step (there is one, `validator`) re-runs **without**
`--retry-failed`, because `UNFINISHED_STATUSES` holds `running` and the comment that used to say
otherwise was corrected. And S18 is the first run in the store with `is_gate = 1` **and**
`git_dirty = 0`, which is the discipline WR-71 and WR-75 were written about, exercised.

**Reviewed against:** `config/gates.toml`, `plan/plan.md`, `reports/SCOREBOARD.md`, the committed
reports and their `reports/_raw/` sessions (164 at publish), `reports/gaps/*.json`, `tests/`, the source,
`$data_root` artifacts on node1 (read-only), **node1's user and kernel journals**, the live process
table, `nvidia-smi`, and `/data/scmd/corpus/v3c/sweep.json` — snapshotted at
`sha256 3f601bb93a0ff2965f0e6491434deea8a99288c9295598a40222e750ed8e1edb` because the in-flight sweep
rewrites it. **Reviewer:** a separate audit thread via the `stage-audit` skill, run on node1 so that
`reports/_raw/` and `$data_root` were both present — see [WR-106](#wr-106) for why that matters.

> **The fourteenth edition's header follows, kept as history. `reports/SCOREBOARD.md` settles
> status.**

**Review of:** `7ee30de` — the **53 commits since the thirteenth edition**: the S17 aftermath and
R4's retirement, S19/S20's multi-library plumbing, S21c/S21d/S21e's acquisition and the corpus_v3
freeze in flight, S23 green, S24's RL gate campaign with its OOM incident, the S18 main-150M launch,
the S25 span ledger, and the 2026-08-13 Track B closures ·
**fourteenth edition, audited 2026-08-14 00:20 UTC**

**Standing: 100 findings · 30 open · 0 in flight · 70 closed.** **The BLOCKER does not stand, and it
is retired by evidence rather than by decision.** [WR-79](#wr-79) is **re-scoped BLOCKER → MAJOR**:
all six `gate.*` rows now have producers (`scmd/eval/verdict.py:52-54` and the four-command CLI,
`de5ec9e`/`068f46b`), and the obligation to measure them is void under the 2026-08-11 retirement,
whose block says so in the plainest available words — *"nothing is owed"*. What survives is the half
the finding itself called durable, and it survives because it **recurred**: `[S22]`, priority 1 of
the same decision, declares two `required_measurements` with zero producers, and the only all-stage
guard for that property asserts the keys contain a dot ([WR-91](#wr-91)).

> **THE CARD IS BUSY AND THE BOX IS LOADED WHILE THIS PUBLISHES.** `s18-main150m` (pid 2048351) is
> **1 d 07 h** into a 3.96-day gate run holding 23,650 MiB, and `scmd-sweep-v3c.service` is running
> the corpus_v3 sweep on 16 CPU workers — the concurrency `393fe21` reversed the sequencing limb to
> allow, corroborated live. **No test was run by this audit** and nothing touched CUDA;
> `reports/_raw/` is untracked and host-local, so its 146 sessions were read from node1's shared
> checkout. `tools/scoreboard.py verify` at publish: **EXIT=0, every row `ok`**, with the same three
> long-standing stale-gate warnings (S7b, S8b, S16's `epochs_per_day 63.57 -> 72.62`) and no new
> one. `git diff ff4008b..HEAD -- config/gates.toml` is **+630/−4**, and the four removed lines are
> all inside `[S18].do_not_proceed_if` — **zero numeric thresholds moved in 53 commits**, and
> `_gate_deviations()` is unchanged at `{S3: 1, S9: 2, S16: 4, S18: 3}`.

**All twenty open findings were re-verified, Verify blocks executed verbatim. Three close, four
narrow, thirteen stand.** **Closed:** [WR-83](#wr-83) — the skip-decision the finding said was
missing exists, dated 2026-08-11, in `config/gates.toml` beside `[S18.thresholds]` (*"WR-83
WITHDRAWN — RISK ACCEPTED"*), propagated to `plan/TO-PLAN.md` §5 and the P9 cell, and **before** the
2026-08-12 launch; [WR-84](#wr-84) — both stale techreport sentences corrected and p = 0.0002 landed
in `sec:eval-armpair` (`829832d`/`8481707`); [WR-70](#wr-70) — satisfied at `71c33a2`, **an ancestor
of the thirteenth edition's own audit point**, which is a finding against this file and is filed as
[WR-96](#wr-96). **Narrowed:** [WR-60](#wr-60) (the write-back landed; two of its citations do not
hold — [WR-95](#wr-95)), [WR-62](#wr-62) (a real `gpu24` idle guard now refuses a contended pytest
session — exercised live — while the `gpu` tier and the non-pytest `s9-measure` CLI stay unguarded),
[WR-80](#wr-80) (down to `HANDOFF.md` alone; `plan/plan.md:111` now carries the full AR result),
[WR-85](#wr-85) (the `\meas{}` carrier fixed with a disclosed footnote; `doc/heldout-curves.md:44`
still prints 0.321241). **Standing unchanged and re-derived:** WR-48, WR-51, WR-64, WR-65, WR-66,
WR-71, WR-75, WR-76, WR-81, WR-82, WR-86, WR-87 — with two sharpenings worth carrying: WR-76's
ungated loss limb is now ungated a **second** time, in `[S22]`, on the priority-1 stage; and
WR-81's predicted cost is being paid, `eval_metric` still holding **0 rows** across all 15 runs while
the 3.96-day main run trains on training loss alone.

**Thirteen new findings, six of them MAJOR, and the two that matter most are about artifacts rather
than prose.** [WR-88](#wr-88): `corpus_v2` does not rebuild to 192,836 — the control at the span
refactor's *parent* already emits **192,846** from inputs whose mtimes predate the frozen build, so
GAP-M2-015's attribution to the span pass is refuted by the `_ctrl` row it cites one sentence
earlier, and `[S20]`'s legacy-id clause cannot see it because it re-hashes a frozen input vector
instead of rebuilding. [WR-98](#wr-98): none of that can be bisected, because
`git log --all -S'v2_array_identity'` returns **one commit — the ledger's** — so the builder behind
both shards and behind the failing row that buys the `measure` tier its green exists on no branch.
[WR-89](#wr-89): `[S18]`'s VRAM limb fired at **step 2, 5.76 s in**, the spend has continued 31 h,
the threshold was rightly not moved — and no document records a decision to *proceed* under a fired
stop clause, while `gates.toml:2588` still quotes the bench's 12.611 where the limb's own
`run.peak_vram_gb` belongs. [WR-90](#wr-90): a fixture monkeypatches conftest's session global, so
three of `test_gpu24_idle_guard.py`'s nine results are silently missing from every `reports/_raw/`
session since `de082ec` — visible as a +3 drift in five commit trailers, in the artifact this audit
reads. [WR-92](#wr-92): corpus_v3's content screens were fitted over the 57 acquired checkouts,
delete rows from a gated count, and are pre-registered nowhere — three commits before the same round
refused a gate row on WR-20 grounds. [WR-99](#wr-99): the runaway bound written for the S24 OOM
samples between candidates and at admission, while the kernel's dump shows one worker at **95.6 GB**
inside one candidate. The seven MINOR ones are [WR-93](#wr-93) (the three reader-facing documents
describe a card doing something else, and every guard anchors on an *emitted report* so a running
stage is invisible), [WR-94](#wr-94), [WR-95](#wr-95), [WR-96](#wr-96), [WR-97](#wr-97) and
[WR-100](#wr-100) — the one the parent session asked for by name: GAP-M2-016's corrected figures,
re-derived here against `/data/scmd/lean/sources-v4.31`.

**What came through clean, and it is most of the work.** The pre-registration discipline is the
strongest it has been: 18 table rows, each of rows 15–18 landing in the commit carrying its own
change, and **row 18 — the only unsafe-direction move in the range** — states its cost, keeps the
sentence it replaced unedited, and answers WR-20's falsifiability question against itself. The R4
retirement block is the most disclosed decision in the project's history: it records what is *not*
claimed (R4 did not pass; the only paired evidence reads against SCMD) and answers, unprompted, that
the retirement would not have been written had that evidence read the other way. `c53f1cd` is a
model ledger commit — 22 lines, one file, refusing a post-hoc gate row on exactly the principle
[WR-92](#wr-92) finds bent elsewhere, and rejecting an attempt to rewrite a committed report's
`evidence_id`. `cbb1b57`'s refusals are each driven through `main` with a documented mutation proof
and an accepting control arm. **Every `Tests:` trailer checked matches a session** (the +3 is
[WR-90](#wr-90)'s instrument defect, not a trailer defect), the 2026-08-13 shared-run disclosure is
**accurate** — the three changes are genuinely file-disjoint and the union run was `F=0` — and
quoting a suite line with one named, characterised, isolated-and-passing environmental failure is
more honest than the alternatives. Seven `[m]` figures quoted in commit messages were re-derived and
**all seven hold**. Most of GAP-M2-016 re-derives exactly against
`/data/scmd/lean/sources-v4.31` — `table_N_rowN_kN_margin` **1,425** invariant across every lexer
variant tried, all four over-cap file sizes, every median, `lean4-mlir`'s 129-outside and 0.9909,
and linglib's method-(i) rate to four decimals — with two exceptions filed as [WR-100](#wr-100). And
the whitepaper diff is eleven lines of Appendix B: **no `[m]` figure was edited**, and one Tier H
quote spot-checked against `references/pdf/2604.08564.pdf` reproduces verbatim.

**Reviewed against:** `config/gates.toml`, `plan/plan.md` and its phase documents,
`reports/SCOREBOARD.md`, the committed reports, `reports/gaps/*.json`, `reports/_raw/`'s 146
sessions, `tests/`, `$data_root` artifacts on node1 (read-only), the kernel journal, the metric
store, `nvidia-smi` and the live process table. **Reviewer:** a separate audit thread via the
`stage-audit` skill, orchestrating six verification lanes; every finding published here was
re-derived by the publishing thread before it went in, and the Verify blocks are the bytes that were
run. **This edition audits the session that produced the work it audits, including the session that
spawned it, at the session lead's explicit request that nothing be softened.**

> **RECONCILIATION NOTE, 2026-08-16.** Two "fourteenth editions" of this file were written
> independently: this one (node1, 2026-08-14 00:20 UTC, at `7ee30de`, WR-88…WR-100) and the
> laptop's of 2026-08-11 12:30 UTC at `3616c91` (published at `df22847`, WR-88…WR-93), because
> node1's checkout had not fetched since the branch was created and the two lineages met only
> at the 2026-08-16 merge. **This lineage's numbering is canonical** — it is the one cited in
> `config/gates.toml`, `plan/`, the ledgers and code comments. The laptop's edition is kept in
> full below as **edition 13b** and its six findings are renumbered **WR-108…WR-113** (each
> section states the id it was filed under); the three gap ids it names — filed as GAP-M1-008,
> GAP-M2-015, GAP-M2-016 in the laptop's then-uncommitted `S21.json` — are GAP-M1-011, GAP-M2-018,
> GAP-M2-019 for the same reason. None of the six duplicates a finding of this lineage; all six
> are OPEN, so the merged standing is this header's plus six open. Its pre-registration "row 17"
> (the `[S21]` yield rule) becomes row 22 when committed; p13/masking's rows 18/19 became 20/21.

> **Edition 13b's header follows, kept as history — the laptop's independent 2026-08-11 audit,
> renumbered as described above.**

**Review of:** `3616c91` — the **34 commits since the thirteenth edition's audit point** (`ff4008b`):
the six `gate.*` producers landing, **R4's retirement by executive decision**, the P10 corpus_v3
stages S19/S20/S21c, the P11/P12 plan blocks, and **S23 — the M9 RL/GFN denoising-policy module,
green from node1** · **edition 13b, audited 2026-08-11 12:30 UTC**

**Standing: 93 findings · 23 open · 0 in flight · 70 closed.** **THE BLOCKER IS CLOSED.**
[WR-79](#wr-79) is discharged on both halves: the six `gate.*` rows have producers
(`scmd/eval/verdict.py`, and `s17-pass1`/`s17-score`/`s17-shuffle`/`s17-gate` in `scmd/eval/cli.py`,
landed `de5ec9e`/`068f46b`), and `916399a` retired the gate itself, so nothing is owed. Each of the
six dotted keys now returns 5–9 hits under `scmd/` where the thirteenth edition measured zero.
**Two more close** — [WR-83](#wr-83) against the dated skip-decision the finding said was missing
(`config/gates.toml` beside `[S18.thresholds]`, *"the maintainer accepts the hardware risk … in
favour of calendar time"*; the diagnosis itself is still unrun and the risk is unchanged), and
[WR-84](#wr-84) on both halves. One narrows: [WR-85](#wr-85) — the techreport figure is corrected
and *disclosed as a correction* in its own table note, and only `doc/heldout-curves.md:44` still
carries 0.321241.

> **THE TREE IS MOVING AS THIS PUBLISHES, AND ONE FINDING BELOW IS ABOUT THE PART THAT IS
> UNCOMMITTED.** Nineteen tracked files and three untracked ones are dirty — the S21d corpus_v3
> source-discovery work, and with it `[S21]`'s **entire yield rule** ([WR-111](#wr-111)). A second
> session (`fix-tactic-spans-shard-boundary`, branch `p13/masking`) messaged this thread mid-audit
> announcing pre-registration rows 18–19 for `[S25]`/`[S26]`; nothing of theirs is in the tree yet
> and nothing below reads it. `tools/scoreboard.py verify` re-run at this publish: **every row
> `ok`**, the same three long-standing stale-gate warnings (S7b, S8b, S16's `epochs_per_day 63.57
> -> 72.62`), no new one.

**Pass 5 is clean to a degree worth stating: `git diff ff4008b..HEAD -- config/gates.toml` removes
or changes ZERO threshold lines in 34 commits.** The diff is purely additive — `[S19]`…`[S24]`,
`[S23]`'s two gated rows, `[S21]`'s cross-source rows — and the two changes that are *not* numbers
are both in the pre-registration table with their own narration: **row 16**, the first row in this
project that retires a gate rather than re-pinning one, and **row 17**, the first whose "measured"
column cites a figure the file itself labels as not-evidence. Row 16 records what is NOT claimed
(R4 did not pass; the protocol never ran; the only paired evidence reads against SCMD at
p = 0.0347) and answers the falsifiability question in its own text (*"had the paired pass@1 read
FOR SCMD, this retirement would not have been written"*). That is WR-20's refused move taken
deliberately, as an executive decision, with the adverse evidence beside it — and this audit's
judgement is that the disclosure is the strongest available form of it.

**Six new findings, and five of the six are the same shape: a decision that moved the project and
did not move the documents that carry it.** [WR-108](#wr-108) (**MAJOR**): the 2026-08-11 retirement
did not reach `doc/techreport/`. The shipped PDF — built 2026-08-10 14:00, stamped `829832d`, and
the copy in the maintainer's Dropbox — and every LaTeX source in the tree still present R4 as the
live kill gate (`01-intro.tex:34` *"must beat a matched autoregressive baseline … before the
multi-day main run is allowed to start"*; `00-roadmap.tex:89` *"which **kills the project**"*), and
**F-20, the report's own rank-1 recommendation, still claims the six `gate.*` rows are computed
nowhere — contradicted by a paragraph eleven lines earlier in the same document.** WR-83 is quoted
there as open. `916399a`'s own "what moved" list does not name `doc/techreport/`, and no document
records it as owed. [WR-109](#wr-109) (MAJOR): `plan/P9-main/`'s three documents still gate S18 on
the **replaced** limb — `objective.md:6` *"**Depends on:** P8 **passed** — no exceptions"*,
`caveats.md` §1 titled *"There is no branch where this runs without S17 passing"*, `gates.md:18`
quoting the clause verbatim — while `plan/plan.md`'s P9 row was updated in the same commit; and
`gates.md`'s "verbatim" quote was already stale by one re-pin before the retirement touched it
(*"the 6.2-day spend"* against a committed *"4.52-day"*). [WR-110](#wr-110) (MINOR):
`plan/P12-rl/objective.md:12` reads **State: not started** against a green S23 — and WR-77's guard
cannot see it, because the stage id and `**State:**` fall on **different lines** after a wrap and
the guard reads `line[:m.start()]`. [WR-111](#wr-111) (MINOR): `[S21]`'s yield rule — `yield_ladder`,
`yield_refuse_below`, the `shard.yield_vs_v2` required measurement and pre-registration row 17 —
exists in **no commit on any branch**; `git log --all -S yield_ladder` is empty. Its substance is
sound and its own row is unusually candid about its evidence, but pre-registration is a commit
timestamp, and this is the moment at which saying so is cheap. [WR-112](#wr-112) (MINOR): M9's module
contract says *"nothing imports M9"* and M7 imports it at two sites — including
`scmd/eval/agreement.py:81`, the one that **produces S23's own gated `rl.reward_oracle_agreement`
row**. [WR-113](#wr-113) (MINOR): `6a19946`'s `Tests:` trailer reads *"unit green through this
branch's commits"* while `test_gap_ledgers.py` had two live failures introduced by `ce20015` on
that same branch — the six commits after it all disclosed the red in their own trailers and this
one did not.

**What came through clean, verified rather than assumed.** S23's session record matches its trailer
to the digit on node1 (`2026-08-11T104347Z-node1`, sha `e11d5321`, `git_dirty False`, 2,726 passed,
169 not_run) — found in the second checkout `~/LeanDLLM-s23`, not the primary one. M9's *"never
spawns Lean"* contract holds under an AST check that reads function bodies too. The DDPD
fixed-planner identity S23's parity row cites reproduces from the archived PDF at
`2410.06264` line 635. Every open finding's `Verify` block was executed verbatim; node1's store
still reads all eight runs `finished_at = NULL` / `is_gate = 0`, all three comparisons `undecided`,
and `eval_metric` at 0 rows. And the working thread filed **three gap entries against itself**
during this window — GAP-M1-011, GAP-M2-018 and **GAP-M2-019, the corpus not being reproducible
across Python versions** — the last of which is the most consequential thing found in these 34
commits and was found by the project, not by this audit.

**Reviewed against:** `plan/plan.md`, `plan/P9-main/`, `plan/P10-corpus/`, `plan/P11-v3pilot/`,
`plan/P12-rl/`, `config/gates.toml`, `reports/gaps/*.json`, the committed reports,
`reports/_raw/` on both hosts, `doc/techreport/` and its built PDF, `references/` (Tier H), and
node1's live metric store, boot record and DMI tables (all read-only). **Reviewer:** a separate
audit thread, via the `stage-audit` skill. **No tests were re-run.**

> **The thirteenth edition's header follows, kept as history. `reports/SCOREBOARD.md` settles
> status.**

**Review of:** `ff4008b` — the **five commits since the twelfth edition's audit point** (`5db58dc`
the pass@1 payload provenance, `2fa4101` the GAP-M7-009 ledger entry, `aa8c0b1` the goldpath queue,
`2249df9` the techreport's AR-arm correction, `ff4008b` its stamp), plus a full trust pass over the
twelfth edition itself, which was found **complete but unpublished** in the working tree ·
**thirteenth edition, audited 2026-08-09 21:45 UTC**

**Standing: 87 findings · 20 open · 0 in flight · 67 closed.** **The BLOCKER stands.**
[WR-79](#wr-79) reproduces with live corroboration this edition adds: node1's three `r4_pass1_*`
comparison rows still read `verdict='undecided'`, `decided_at=NULL`, `evidence_json='{}'` — a full
day after both arms' terminal checkpoints exist — and none of the five new commits implements any of
the six `gate.*` rows. `5db58dc`'s diff has zero `gate.` occurrences; `aa8c0b1`'s queue feeds
`[S17.thresholds].pass1_r10_reachability_report_only`, a report-only row, **not** the six (its own
header's first "cannot do" line says so: *"It measures P(gold), and R4 gates on P(verified)"*); and
the one S17-shaped guard found since, `tests/unit/test_pm_registers.py:176-177`, asserts
count-and-prefix — the same class as the dotted-string check WR-79 already names.

> **Publication note.** The twelfth edition was authored by a separate audit session at `b38bf58`
> and never committed; three of the five commits (`aa8c0b1`, nine seconds after its last write,
> then `2249df9` and `ff4008b`) landed after it could see them. This pass committed it
> **byte-identical** first (`0daa5c9`), so each edition's text has its own sha, then applied its
> own changes. One defect in its header is recorded in `0daa5c9`'s message rather than edited: its
> stamp reads "21:10 UTC" while its last write was 21:06 local = **20:06 UTC** — the stamp records
> local time as UTC. `tools/scoreboard.py verify` re-run at this publish: **every row `ok`**, the
> same three long-standing stale-gate warnings, no new one. `git diff b38bf58..ff4008b --
> config/gates.toml` is **empty** — zero threshold movement continues. node1's card is running the
> p256 sampler campaign (slice 3/4 at 192 draws, supervisor PID 3949570 holding `gpu0.lease`); the
> n=64 process the twelfth edition saw live was queue job p256-a and finished OK at 20:06:59Z.

**All fifteen open findings were re-verified this edition, Verify blocks executed verbatim, and
every one reproduces.** Ten unchanged: [WR-51](#wr-51), [WR-60](#wr-60), [WR-62](#wr-62),
[WR-64](#wr-64), [WR-65](#wr-65), [WR-66](#wr-66), [WR-70](#wr-70), [WR-71](#wr-71) (now
sharper: both completed R4 arms sit at step 263,800 and the store still reads them
`status='running'`, `finished_at=NULL`, `is_gate=0`), [WR-75](#wr-75), [WR-76](#wr-76). One
narrowed: [WR-48](#wr-48) — its second Close-by conjunct was satisfied at `0110451` and its
generator fix landed at `94cf373` with a summing test, so only the node1 record refresh remains;
its stale label-slip paragraph is corrected in place this edition. The twelfth edition's four
([WR-79](#wr-79)–[WR-82](#wr-82)) all reproduce, with one expected perturbation: WR-80's first
grep is no longer silent, but both hits are the audit's own pointer paragraphs describing the
finding (`CLAUDE.md:141`, `plan/plan.md:342` as this publishes), not the project recording the
result — the distinction verified by reading each diff hunk.

**What the five commits did well, verified rather than assumed.** `2249df9`'s techreport correction
was checked figure-by-figure against `tests/fixtures/r4_pilot_arm_comparison.json`,
`tests/fixtures/heldout_curves.json` and node1's store: every McNemar (b=6/c=17 → p re-derived
0.034690), every strata, parse, splice, sensitivity, host-reproducibility, held-out-slope and
wall-clock figure reproduces (AR 34.6044 h to the digit; epoch-mean losses 0.490566→0.109827 and
0.361514→0.001332 exact; pair 68.36 h = 2.848 days) — with two exceptions filed as
[WR-84](#wr-84)/[WR-85](#wr-85). `ff4008b`'s two-commit stamp design is sound (a commit cannot
carry its own hash, so the stamp commit's parent is the corrections commit and says so), the PDF
was rebuilt in the stamp commit's minute with page 1 reading `2249df9`, and the Dropbox copy is
byte-identical. `2fa4101`'s *"splice was not recoverable mass"* is **fixture-backed and
test-enforced**, not prose (`tests/fixtures/scmd_passk64.json`, 51,200 Lean-verified candidates;
`test_passk64.py::test_repairing_the_splice_does_not_raise_pass_at_1` green). All five commit
trailers conform to `.githooks/commit-msg` and **every numeric `Tests:` claim matches a
`reports/_raw/` session** — matched at the parent sha with `git_dirty: True`, the store's actual
mechanism for pre-commit runs — including `5db58dc`'s eight new tests, which first ran 4-failed and
caught a real defect before landing green.

**Five new findings.** [WR-83](#wr-83) (**MAJOR**): `CLAUDE.md`'s **DIAGNOSE FIRST** list —
overnight Memtest86+, DRAM to 5200/4800, the 12VHPWR/PSU check, written after the second
memory-detection failure in five days — was executed **nowhere**: node1 has not rebooted since
2026-08-07 10:49 UTC (Memtest86+ needs its own boot; no memtest image exists in `/boot`), DRAM
still reads Configured 5600 MT/s @ 1.1 V, and no execution or decision record exists anywhere the
absence protocol reaches — while the matched-AR arm's 34.6 h and two further days of GPU campaigns
ran on the undiagnosed box, and the 3.96-day main run is next. [WR-84](#wr-84) (MINOR): `2249df9`
said the report claimed "three times" that the arm had not finished; there were at least five, and
two survive into the committed sections, the rebuilt PDF and the Dropbox copy
(`00-roadmap.tex:81` *"is running now"*, `08-gaps.tex:55` *"at epoch 96 of 100"*) — and the
held-out-best **p = 0.0002**, the statistic most decisive against SCMD, appears nowhere in the
LaTeX. [WR-85](#wr-85) (MINOR): one `\meas{}` figure fails re-derivation — AR held-out epoch 1
reads 0.321241 against the fixture's 0.321236013, inherited from `doc/heldout-curves.md:44`, which
has disagreed with the fixture it landed beside since `836b1f0`; the sole mismatch among every
figure this audit recomputed. [WR-86](#wr-86) (MINOR): committed `HANDOFF.md` lists
`references/train/` in its four-KB table with *"read `INDEX.md` first"* — a directory that exists
only on the unmerged `kb/training-review` branch (8 commits, 71 files, +4,160), so the second
maintainer's briefing points at content their clone does not have. [WR-87](#wr-87) (MINOR):
`CLAUDE.md`'s Known-gaps section contradicts the ledgers on three ids — GAP-M4-001 *"Open, not
closed"* against `closed-at-S15` in `S5.json`+`S8.json`, GAP-M3-001 among *"Five gaps remain"*
against `closed-at-S9`, GAP-F2-001 *"S6 re-measures it"* against `closed-at-S6` — the
authority table's own rule (`reports/gaps/*.json` wins) applied to the briefing every session
loads first.

**Reviewed against:** `plan/plan.md`, `plan/P8-gate/`, `config/gates.toml`, `reports/gaps/*.json`,
the committed reports and `reports/_raw/` session records, `tests/fixtures/`, `doc/techreport/`,
and node1's live metric store, process table, GPU, kernel journal and DMI tables (all read-only).
**Reviewer:** a separate audit thread, via the `stage-audit` skill, orchestrating seven
verification agents. **No tests were re-run.** Every `Verify` command in the five new findings was
executed verbatim by the publishing thread during this pass.

> **The twelfth edition's header follows, kept as history. `reports/SCOREBOARD.md` settles status.**

**Review of:** `b38bf58` — the **71 commits since the eleventh edition**, all of them S17: the
matched-AR arm finishing and both arms being scored, the **pass@1 audit** and its ambient floor, the
**held-out loss** the project had never had, the **checkpoint-retention** loss, the **cross-host
reproducibility** measurement, the **sampler-mitigation campaign** with its two amendments, the PM
layer, `HANDOFF.md` and `doc/node1-hardware-ops.md` ·
**twelfth edition, audited 2026-08-09 21:10 UTC**

**Standing: 82 findings · 15 open · 0 in flight · 67 closed.** **One is filed BLOCKER — the first
since WR-03**, and it is not a discovery: the project diagnosed it first and put it on its own
critical path. What this edition adds is that it is nowhere the evidence chain can see it.

> **THE TREE MOVED THREE TIMES DURING THIS PASS AND IS MOVING NOW.** `b38bf58` landed at 20:53 local
> while this was being written — a correction of two refuted *mechanism* claims, committed on its own
> rather than folded into a results commit. Then `reports/gaps/S17.json` gained **GAP-M7-009**
> (`2fa4101`, 21:0x), the working thread ledgering its own post-hoc diversity-floor amendment as a
> gap; that is precisely the move [WR-79](#wr-79)'s locus argument asks for elsewhere, and it is
> worth saying they made it unprompted and against themselves. `scmd/eval/cli.py` and an untracked
> `tests/unit/test_eval_pass1_sampler_record.py` were also uncommitted, and landed as **`5db58dc`**
> during the trust pass — checked against [WR-79](#wr-79) rather than assumed harmless: it touches
> `scmd/eval/cli.py` and one test, implements no `gate.*` row, and all six still return zero hits.
> node1's card is held by `tools/measure/sampler_screen.py` (pid 3949573) running the family-C
> shortlist at n = 64. Everything below was re-derived against `b38bf58` plus that working tree, and
> says which. `tools/scoreboard.py verify` re-run at publish time: **every row `ok`**, with the three
> long-standing stale-gate warnings (S7b, S8b, and S16's `epochs_per_day 63.57 -> 72.62`) and no new
> one.

**What the campaign did well, stated first because it is most of the work and because two of its
habits are new.** The **first internally-matched pass@1 reads against SCMD** — AR 0.18125 against
SCMD 0.10750, +7.375 pp, McNemar exact p = 0.0347 — and it was committed under its own headline
(`cf15263`, *"the AR arm wins the pilot pass@1 by 7.4 pp"*) with the uncomfortable sub-result stated
in the commit body rather than buried (*"the AR arm's advantage is LARGER on `has_gold` … 'AR wins
because it reaches ambient tactics better' predicts the opposite ordering and does not fit"*). The
**obligation `plan/P8-gate/objective.md:97` pre-registered before either arm ran** — report the AR
arm's best epoch beside epoch 100 — fired at the far end of what it anticipated and was discharged
**by measurement, resolving against SCMD**: at AR's held-out optimum the McNemar p goes from 0.0347
to **0.0002**, and GAP-RUNS-011 says in those words that *"the matched-schedule reading was the
generous one to SCMD"*. The **sampler campaign amended a pre-registered floor after a variant had a
number and wrote the objection to itself** (`plan/P8-gate/sampler-screen.md` §4.1: *"That is the
strongest form of the objection WR-20 exists to raise, and the three clauses below are mitigation
rather than defence"*), named which of its three rationale clauses is the post-hoc one, kept the
original EMPTY verdict as a committed artifact, and turned the floor into a **negative control**
(`distinct_frac_anchor_must_fail`) — then corrected its own commit message the next morning, because
the amendment frees a *family*, not a variant. And **every statistic this audit could re-derive,
re-derived exactly**: four McNemar exact p-values, the strata recombination, the ambient
decomposition. Pass 5 is clean — **zero thresholds moved in 71 commits**.

**Four new findings.** [WR-79](#wr-79) (**BLOCKER**): `[S17]`'s six `required_measurements` —
`gate.deps_removed_ratio`, `gate.mcnemar_p`, `gate.pass1_gap_pp`, `gate.novel_premises_gap_pp`,
`gate.shuffle_identical_frac`, `gate.opaque_rel_drop` — have **no implementation**. The string
`gate.mcnemar_p` occurs in exactly one file in the repository: `config/gates.toml:2204`, where it is
declared. It is richly recorded in *prose* — `plan/TO-PLAN.md` §7, `plan/plan.md`'s P8 cell,
`doc/review-2026-08-08.md` §0, `doc/pm-dashboard.md`, four queue files, two techreport sections — and
it is in **no `reports/gaps/*.json` entry, under no `xfail(strict)` with a GAP id, and behind no S17
analogue of `test_every_required_measurement_key_can_be_emitted`**. The generic guard that names
itself for this job, `test_every_gate_with_required_measurements_is_satisfiable`, checks only that
the keys are dotted strings — and `tests/unit/test_report_s16.py:68` already says so of it in its own
docstring: *"The check … promises and does not do."* [WR-80](#wr-80) (MAJOR): the three documents a
reader is told to read first carry the SCMD arm's 0.10375 and the ambient floor and **none of them
records that the AR arm finished, was scored twice, and won**. `HANDOFF.md` — written from scratch at
19:55 on 2026-08-09, **15.6 hours after** `cf15263`, as the onboarding document for a second
maintainer — lists *"three things about the gate that a newcomer would otherwise read wrong"* and the
arm comparison is not among them; `CLAUDE.md` was edited at 20:02 the same evening and does not carry
it; `plan/plan.md`'s P8 cell still reads *"its matched-AR arm is **running**, ETA 2026-08-08"*.
[WR-81](#wr-81) (MINOR): `eval_metric` still has **0 rows**, `MetricStore.log_eval` still has zero
production callers and `Runner.fit` still has no eval branch — all three honestly disclosed in
`HANDOFF.md` §5 — but the in-loop half, deferred for a good stated reason (`config_hash` is in
`IMMUTABLE_PROVENANCE` and the AR arm had to stay resumable), is tracked in no TO-PLAN item and no gap
ledger, and the blocker that deferred it is gone. [WR-82](#wr-82) (MINOR): GAP-RUNS-011's headline
claim rests on epoch 88 being the SCMD arm's held-out minimum, and GAP-RUNS-012 — **in the same
file** — says that is *"NOT a claim the data supports"*. Neither entry names the other;
`doc/heldout-curves.md` reconciles them and the ledger a later reader greps does not.

**Re-verified open and unchanged:** [WR-48](#wr-48) (verbatim from node1: 4,093 stated, 2,998
itemised), [WR-51](#wr-51), [WR-60](#wr-60), [WR-62](#wr-62), [WR-64](#wr-64) (four changed keys,
headroom still 4.927e-07), [WR-65](#wr-65), [WR-66](#wr-66) (row tightened, ledger still
`open-not-yet-under-test`), [WR-70](#wr-70) (`{'bm25': 0, 'k1': 0, 'retrieval': 0, 'rocketqa': 0}`),
[WR-71](#wr-71), [WR-75](#wr-75), [WR-76](#wr-76). **WR-71 is now more consequential, not less:**
both R4 arms are complete and all eight runs in node1's store still read `status='running',
finished_at=NULL` with `is_gate = 0`, so neither arm of the pair the gate reads was ever eligible for
the pre-registration guard. **Three findings' `Verify` blocks had drifted and are corrected in place
this edition** — WR-60's two line anchors (`whitepaper.md:1506` → `1552`, `configs/pilot40m.toml:63`
→ `91`) and its trailing "returns nothing" sentence, WR-65's pasted output, WR-66's three line
numbers. Those are defects in *this file*, found by the trust pass, and they are the reason it runs.

**Reviewed against:** `plan/plan.md`, `plan/P8-gate/{objective,sampler-screen}.md`,
`config/gates.toml`, `reports/gaps/*.json`, the committed reports, `reports/_raw/` session records,
`references/pdf/`, and node1's live metric store and GPU. **Reviewer:** a separate audit thread, via
the `stage-audit` skill. **No tests were re-run.** Six read-only measurements were taken: node1's run
table, its `eval_metric` count, its compute-apps list, the `corpus_v2` measurement source string, a
`pdftotext` reproduction, and `tools/scoreboard.py verify`. Every `Verify` command below was executed
verbatim during this pass.

> **The eleventh edition's header follows, kept as history. `reports/SCOREBOARD.md` settles status.**

**Review of:** `790e2fa` — the 32 commits since the tenth edition: the **S16 pilot smoke** and its
nineteenth report (RED on one row, routed to GAP-RUNS-007), seven new gap entries including the
missing-gold corpus scan, **GAP-RUNS-004's hold-out landing** (`f7f6a87`) with the fourth
`epochs_per_day` re-pin in the same commit, and **S17's hardware incident record** (`790e2fa`) ·
**eleventh edition, audited 2026-08-07 12:55 UTC**

**Standing: 78 findings · 11 open · 0 in flight · 67 closed.** Nothing is filed BLOCKER. **Five closed on the night of 2026-08-07** — WR-72, WR-73, WR-74, WR-77 and WR-78 — with WR-70's ledger half and WR-71's stated cheap alternative also taken; the closure notes are in the table below and the work is at `71c33a2` and `0284606`.

> **THE TREE MOVED TWICE WHILE THIS WAS BEING WRITTEN, AND BOTH MOVES ARE THE REASON [WR-71](#wr-71)
> IS FILED FIRST.** At **12:16:34Z today** the S17 SCMD pilot arm wrote its last checkpoint — step
> 263,800 of 263,800, epoch 99, **100 epochs complete** — and at **12:37:25Z**, twenty-one minutes
> later, `s17-pilot40m-ar` was created and is now training. **R4's pair is in flight as this
> publishes.** Every finding below about the gate's own machinery is therefore live, not
> prospective, and the two cheapest ones are cheap only while the AR arm is young.

**What the emission itself did well, stated first because it is most of the work.** S16 landed **RED
on one row and said so in its own commit title**, with the red routed to a ledger entry that names
the mismatch rather than arguing with it: `[S16].do_not_proceed_if` says *"SUSTAINED grad norm"* and
`StoreView.r8_baseline` returns a **peak** ratio, the two have disagreed since before any run
existed, and the stage **kept the gated row's definition, its bound and its verdict** and added a
report-only companion measuring the clause's own quantity (3.55 against 5.0, 0 of 547 buckets). That
is WR-20's rule applied to the project's own gate under pressure to pass. The three-arm table it
produced — SCMD @ 3e-4 peak 189.50 / sustained 3.55, AR @ 3e-4 8.87 / 1.31, SCMD @ 6e-4 41943.33 /
**429.31 with 19 of 547 buckets over 5×** — separates an arm whose spikes are clipped from one that
is genuinely unstable, which is a real result and independently corroborates [WR-60](#wr-60). The
`pass1_nonzero` row took three attempts and the report **discloses its harness ceiling** (gold
control 366/400) instead of dividing it out. And GAP-RUNS-004 was `xfail(strict=True)` from S16 until
the split landed, so **closing it turned the suite red and forced the work** — the marker doing
exactly what `CLAUDE.md` claims for it.

**Eight new findings, and the two that matter are both about R4's own machinery rather than about
the smoke.** [WR-71](#wr-71) (MAJOR): the pre-registration guard that makes R4's comparison a
pre-registration **cannot fire on node1**. `declare_comparison` and `decide_comparison` both
condition their refusal on `run.finished_at is not None`; `finished_at` is written only by
`finish_run`, which `run.py:1336` deliberately does not call because `ExecStopPost=finalize` is meant
to; **no scmd systemd unit exists on node1**, so all eight runs in the store — including the
completed 100-epoch gate arm — read `status='running'`, `finished_at=NULL`. The three `r4_pass1_*`
rules *are* genuinely pre-registered (declared 10 s before the SCMD arm's run row existed), but by
timestamp luck, not by the mechanism. The same run carries `is_gate = 0`, so `--gate`'s three
R4-grade refusals never ran on the arm R4's verdict comes from. [WR-70](#wr-70) (MAJOR): the plan
keys **two deferred decisions to S16** — the BM25 `k1`/`b` re-decision against verified pass@1 and
`qu2021rocketqa`'s per-`k1` false-negative sampling — with an explicit escape clause (*"the decision
escalates to S17's full campaign — **and the report says so**"*). The committed S16 report contains
**zero occurrences** of `bm25`, `k1`, `retrieval` or `rocketqa`, GAP-M2-002 still reads
`open-measured-at-S7` with `blocks: []`, and `scmd/eval/diagnostics.py:85` asserts *"S16 samples it
per `k1`"* in the present tense.

**Then six records that lag their own work, four of them one commit old.** [WR-72](#wr-72): the
fourth `epochs_per_day` re-pin (63.57 → **72.62**) moved the gate row and the two live plan
documents, and **every derived calendar still reads 1.57 days per arm and 3.15 days for the pair** —
including `[S16].do_not_proceed_if` itself, `plan/plan.md`'s P8 cell, four places in `whitepaper.md`
and three in `CLAUDE.md`, and the S17 incident commit's own *"R4's pair needs 75.6 h"* argument. The
completed arm settles it: **121,519 s = 33.76 h = 1.41 days**, pair **67.5 h = 2.81 days**.
[WR-73](#wr-73): the PRE-REGISTRATION CHANGES table gained rows 11–13 on 2026-08-04 to close
[WR-68](#wr-68) and was superseded the next day — no row 14, and its own parenthetical still quotes
`{S3: 1, S9: 2, S16: 3, S18: 2}` where `_gate_deviations()` now returns `{S3: 1, S9: 2, S16: 4,
S18: 3}`. [WR-74](#wr-74): `reports/gaps/S17.json` is read by **nothing** — the coupling test
iterates reports, S17 has none — and it carries GAP-RUNS-004 at `fix-landed-at-S17` while
`reports/gaps/S16.json` carries the same id at `open-blocks-S17`. [WR-75](#wr-75): the generated
report boilerplate says *"A **training** run refuses a dirty tree"*, which is true only of a `--gate`
run; the S16 report's own `run.ar_*` rows come from `s16-ar-lr3e4`, recorded `git_dirty = 1`.
[WR-76](#wr-76): of `[S16].do_not_proceed_if`'s three clauses only two have a measurement row — *"loss
is not decreasing by epoch 5"* has none at any stage, and neither does the plan's `loss_by_t[0]`
criterion, although `step_metric.loss` and `loss_t0…t9` are recorded every step. [WR-77](#wr-77):
`plan/plan.md`'s P8 row and `plan/P8-gate/objective.md:7` both read **"not started"** with S16 on the
board and a completed 100-epoch arm on disk.

**And one that is filed only because the control is missing, not because anything is wrong.**
[WR-78](#wr-78): R4's two arms were launched from **different commits** — `f7f6a87` and `5bf9b72` —
and nothing in the project compares them. This audit checked the scary reading and it does not hold:
`git diff --name-only f7f6a87..5bf9b72` touches only plan prose, the scoreboard, the S17 ledger and a
new measurement tool, **no file under `scmd/`, `configs/` or `config/`**, so the two arms run
byte-identical training code. `matched_pair_diff` compares config fields and `run.arms_matched_fields_differ`
compares 11 of 18 run-record fields; neither compares code, and on a pair where a `scmd/` file *had*
moved the difference would be invisible.

**Re-verified open and unchanged:** [WR-48](#wr-48) (the drop breakdown still sums to 2,998 against
4,093, verbatim from node1), [WR-51](#wr-51), [WR-62](#wr-62) (no idle guard landed and the `gpu24`
tier still has none), [WR-64](#wr-64)/[WR-65](#wr-65) (no `_adopted` invariance or resume row exists
in any committed report — **and the 100-epoch R4 arm has now run on the adopted stack with both
conditions still NOT TAKEN**), [WR-66](#wr-66) (GAP-M5-006 still `open-not-yet-under-test`, and its
`fix` prose now also carries a superseded `steps_per_epoch = 3,014` against the split's 2,638).
[WR-60](#wr-60) **narrows**: option (c) of its own `Close by` — *"pre-register a peak-LR point in
`[S16]`'s smoke tier and take the answer from it"* — was **run and measured** (0.1973 against 0.2158,
which this audit reproduced exactly as last-500-step means from node1's store), and the answer has
not been written back into `configs/pilot40m.toml`, whose comment still lists all three options as
open.

**Reviewed against:** `plan/plan.md`, `plan/P8-gate/objective.md` (the plan text S16 and S17 are
audited against), `config/gates.toml`, `reports/gaps/*.json`, the committed reports, node1's
`reports/_raw/` session records and `$data_root` artifacts, and node1's live metric store.
**Reviewer:** a separate audit thread, via the `stage-audit` skill. No tests were re-run. Five
measurements were taken by this audit, all read-only and none on the GPU: the per-epoch loss series
for all three smoke arms, the last-500-step loss means, the S17 arm's step/VRAM/MFU series across the
fault, the run and comparison tables, and `_gate_deviations()` on the shipped `gates.toml`. Every
`Verify` command below was executed verbatim during this pass.

> **The tenth edition's header follows, kept as history. `reports/SCOREBOARD.md` settles status.**

**Review of:** `631452d` — the six commits since the ninth edition's unblocking pass, which are the
**adopted stack**: the adoption rule pre-registered (`786dba1`), the code landed **inert**
(`79a56a0`), the flip with every derived figure re-pinned in the same commit (`d788b62`), and S9
re-emitted against the new pins (`631452d`), plus `0110451` (R4's own power) and `c0aca5a` (WR-46's
widened guard) ·
**tenth edition, audited 2026-08-04 15:30 UTC**

**Standing: 69 findings · 7 open · 0 in flight · 62 closed.** Nothing is filed BLOCKER.

> **Acted on the same day, 2026-08-04, by a propagation pass over the gate and the documents.**
> [WR-67](#wr-67) and [WR-68](#wr-68) are **CLOSED**; [WR-66](#wr-66)'s threshold half is closed and
> its ledger half needs node1; [WR-63](#wr-63)/[WR-64](#wr-64)/[WR-65](#wr-65) are now disclosed at
> the site that pre-registered them — `[S9.thresholds]`'s rule reads **PARTIALLY SATISFIED**, per
> row, and names the two conditions never taken and the recipe that does not re-derive. **No
> measurement was invented and no `[m]` figure was edited**; the one threshold that moved,
> `[S16].peak_vram_gb_max` 22.318 → **11.533**, is arithmetic on a committed `[m]` and discharges an
> instruction written before that number existed. [WR-69](#wr-69) opened as the durable half of
> WR-67, because a propagation pass is what the class keeps getting and is not what stops it.
>
> **Then a second pass closed the instrument findings, 2026-08-04.** [WR-63](#wr-63) and
> [WR-69](#wr-69) are **CLOSED**; [WR-64](#wr-64) and [WR-65](#wr-65) keep their status because the
> *measurement* still needs node1, but both stop being "structurally unmeasurable" — the switches now
> reach `invariance_over_seeds` and `resume_bitwise`, `make s9-measure` defaults to the path the run
> configs ship, and every throughput and resume row names the program it measured. **Two results came
> out of building the instruments**: the invariance figure **moves** under compile (6.668e-07 →
> 4.584e-07 at the `perm` tier), which is the confirmation WR-64 was inferring from byte-identical
> rows; and **bitwise resume holds under `torch.compile`** (0 of 287 tensors, CPU), which is the
> first evidence for `impl_must_pass_s11_resume` in either direction. Ten new tests, 1954 → **1964**.

**The adopted stack is real and the two-commit discipline worked** — landing inert first is what made
the port's own step time readable (341.906 against a pin of 341.916, with the flags off), the four
re-pinned rows re-derive to 0.23% and 0.12% across two independent draws, and `[S16]`/`[S18]`'s
`epochs_per_day` were re-derived arithmetically in the same commit rather than left to go RED because
the model got faster. Every arithmetic claim in `[S9]`'s, `[S16]`'s and `[S18]`'s new DEVIATION blocks
re-derives exactly (63.5719, 22.1266, 22.3179, 13.8699, 1.516×, 1.370×), and
`matched_pair_diff(pilot40m, ar40m)` is still `{}` with both switches in `MATCHED_FIELDS`.

**What this edition found is that the block's own five adoption conditions were not all discharged,
and three of them cannot be, because the instruments do not carry the switches.** `786dba1`
pre-registered `impl_equiv_rel_err_max`, `impl_equiv_dtype`, `impl_adopt_min_speedup`,
`impl_must_pass_s9_invariance`, `impl_must_pass_s11_resume` and `impl_default_off_until_measured`.
The first two are genuinely gated — tests read them from `gates.toml`. The two that name a *risk* are
read by nothing and were not measured: [WR-64](#wr-64) shows S9's invariance rows are **byte-identical**
to the pre-flip report, so the suite ran on the unoptimised path, on a row whose headroom
(4.93e-7) is smaller than the measured flex-vs-dense fp32 difference (1.276e-6); [WR-65](#wr-65) shows
`train.resume_bitwise` is produced by a script that calls `build(tier)` and a CLI with no perf flag at
all — the identical instrument gap the same commit diagnosed and fixed for `throughput()`, one module
along. [WR-63](#wr-63) is the third of the same shape: `make s9-measure` — the documented and only
re-derivation path — passes neither flag, so it reproduces 341.9 ms against a committed 226.1, and
the four `[m]` source strings never say which configuration they were taken under.

**Two more, both about a promise the file made to itself.** [WR-66](#wr-66): `[S16]`'s block says
*"the commit that runs them is the commit that tightens this row"*, GAP-M5-006's two `gpu24` tests ran
and passed in the emitting session, micro-16 came back **10.485 GB**, and the row is still the
micro-32 bound at 22.318 — a gate 2.13× above what the run it gates will produce, with the ledger
still reading `open-not-yet-under-test`. [WR-67](#wr-67): the re-pin reached `gates.toml` and
`CLAUDE.md` and stopped there — `whitepaper.md` §5.4/§10/§11, the plan tree's exit criteria, two live
`do_not_proceed_if` strings and `[S17]`'s own seed-cost argument still quote the superseded calendars.
That is WR-53's class for the third time, and WR-50's new guard states honestly that it cannot see it.
[WR-68](#wr-68) is WR-19's defect recurring: the PRE-REGISTRATION CHANGES table still says *"every
gate that has moved, in one place"* and does not carry the eight keys the three DEVIATION blocks moved.

**Closed and narrowed this edition.** [WR-55](#wr-55) **CLOSED** (`0110451`) — both plan documents now
record the criterion as discharged rather than met, with the `<unk>` half answered exactly (**0 in
21,240,825 tokens** over `corpus_v2`'s own arrays) and the unmeasured half named. [WR-51](#wr-51)
narrows: its own *"cheapest first cut"* landed (`gate_mde_pp_report_only` with alpha and power, plus
two report-only companions), and it stays OPEN on the weight-decay half and `n_seeds_min`, which
`[S17]` deliberately declines to pin. [WR-62](#wr-62) is independently corroborated from node1's
session records and its `Verify` block is replaced, because the published one contained a placeholder
and could not execute.

> **The ninth edition's header follows, kept as history. `reports/SCOREBOARD.md` settles status.**

**Review of:** `b63d8ce` — the 12 commits since the eighth edition, which are the emissions:
**S9 RED, S11 green, S12 green, S15 RED — and `[S15]`'s `do_not_proceed_if` has FIRED**
(`eval.gold_oracle_pass1` 0.9850 against a pre-registered 1.0) ·
**ninth edition, audited 2026-08-03 07:20 UTC**

> **This header describes the state at `b63d8ce` and is superseded on two counts (2026-08-04).**
> `[S15]`'s stop clause is **RESOLVED** and S15 is **green** (`15bd9989b0d809f8`); S10 and S13 are
> emitted. The correction was already inline below and in [WR-58](#wr-58) — it is repeated here
> because the first four lines of this file are what a reader sees, and they said RED. An edition
> header is a snapshot and stays one; `reports/SCOREBOARD.md` is what settles status, by this
> project's own authority table.
**Reviewed against:** `plan/plan.md`, `plan/P7-eval/objective.md` and `plan/P4-model/objective.md`
(the plan text a stage is audited against), `config/gates.toml`, `reports/gaps/*.json`, the
committed reports, node1's `$data_root` artifacts, and `references/SOLUTIONS.md` under pass 8.
**Reviewer:** a separate audit thread, via the `stage-audit` skill. No tests were re-run; every
finding is derived from committed reports, `reports/_raw/*.json` session records, node1's artifacts,
one measurement taken by this audit (`canonical_text` against `proof_source` on the three failing
targets, no Lean), and the source. Every `Verify` command below was executed verbatim during this
pass.

**Standing: 62 findings · 5 open · 0 in flight · 57 closed.** Nothing is filed BLOCKER.
[WR-62](#wr-62) opened 2026-08-04 and was observed rather than reasoned: a report emitted while
another process held the GPU came back `RED` with three failures that the identical suite, on an idle
card, does not have. `gpu_probes.py` refuses to start in that condition; **the tier that emits
committed evidence does not.**
[WR-50](#wr-50) and [WR-56](#wr-56) closed 2026-08-04, both as tests, and **WR-50's fired unperturbed
on its first run** — `plan/plan.md:323` was restating `eval.gold_oracle_pass1 = 0.985` against a
committed 1.0, WR-58 having closed underneath it. The live instance the finding predicted, found by
the check the finding asked for, on the day it was written.
Two more landed the same day outside an edition, both found by reading `configs/` against the documents
that pin it: [WR-60](#wr-60) (the pilot runs at half §8.2's peak LR, undisclosed) **OPEN**, and
[WR-61](#wr-61) (main-150M shipped a micro-batch that OOMs and contradicts its own gate) **CLOSED**.
Their shared class is that **no control in this project re-derives a config against the gate whose
thresholds were measured against it** — `verify` checks reports against gates, and `configs/` is an
input to every measurement that is checked by review alone.
`[S15]`'s `do_not_proceed_if` fired at the ninth edition and is **RESOLVED** (2026-08-03):
the three mechanisms are repaired, `eval.gold_oracle_pass1` and
`tok.repl_clean_canonical_frac` are re-measured TOGETHER at 1.000000 over the regenerated
fixture, and the identity between the two rows is enforced by `scoreboard.py verify` — see
[WR-58](#wr-58), CLOSED.

> **Updated 2026-08-03 by the P4/P6 emission pass. [WR-57](#wr-57) is CLOSED, both halves.** S13
> (`9344630aac701f19`) and S10 (`76cc4ac9e416d7a0`) emitted, so **`SCOREBOARD.md` now has a row for
> every stage the project has built** — nineteen — and **P4 and P6 are complete**. The plan's
> phase-start rule is reconciled with the rule Track A actually ran under, and P8's `state` cell
> says **STOPPED** rather than "joins the tracks". Track A's build is finished; what remains before
> the pilot + matched-AR runs is hardware, not code — node1 needs memtest and a soak
> (`node1-crash-loop-and-ram-loss`) before it carries ~4.8 days of continuous measurement.

> **Updated 2026-08-03 by the unblocking pass**, which acted on this edition rather than only
> recording it. **WR-53, WR-54 and WR-59 are CLOSED** — `[S16]` and `[S18]` re-pinned against P4 in
> `[S9]`'s DEVIATION shape, the `dev` column counting block headers, and every stale throughput
> figure in the whitepaper, the plan tree and `CLAUDE.md` restated with the pilot/main collision
> called out on the lines that carry it. **WR-58 is narrowed and its own mechanism reading is
> corrected on two of three**: the three failing gold proofs are three *different* mechanisms in two
> modules, only one of which the offsets pass closes, and two new Lean probes pin the one nobody had
> characterised. **GAP-M2-011 and GAP-M2-012 now have pre-registered rules** rather than deferred
> questions. Two new knowledge-base notes were written — `syntax-and-parsing` and
> `library-structure`, both of which the KB had listed as named gaps.
> What did **not** move: no `[m]` figure was altered, no failing bound was widened, and the two gap
> ledgers stay untouched because their reports are coupled to them by test and re-emitting needs a
> host this pass did not have.
**WR-52 closed** at `d672d4b`, on the finding's own diagnosis — the commit message quotes the
refusal string verbatim and adds `GAPS=reports/gaps/S9.json` to both M3 targets. **WR-57 narrows**
to S10 and S13, the two stages still without a `SCOREBOARD.md` row. WR-53, WR-54, WR-55 and WR-56
re-verify unchanged, and WR-48, WR-50 and WR-51 stand.

> **The one finding that matters this edition is WR-58, and it is not a criticism of S15.** S15
> measured its stop clause honestly, landed RED, said "P8 does not start" in the commit title, and
> recorded three characterised failures. What no document connects is that **those three failures
> are GAP-M4-001's three named residuals — the same three targets, by name, measured at S7b as
> `tok.repl_clean_canonical_frac` 197/200 and committed in the S5 report as a `pass`, because
> there the row is report-only.** `eval.gold_oracle_pass1 = 0.985` and
> `tok.repl_clean_canonical_frac = 0.985` are the same 197/200. So the kill gate's precondition is
> blocked by an M4 gap with a surveyed fix and a named owner, not by an unknown — and two claims in
> GAP-M7-001's own prose are contradicted by evidence already in the repo.
The 49 closed at the eighth edition and before all still hold — `python tools/scoreboard.py verify`
returns `EXIT=0` on all **seventeen** committed reports with the one expected S7b stale-gate
warning, and **no threshold moved at all** in these 11 commits
(`git diff eee5a03..HEAD -- config/gates.toml` is empty). Three stages emitted from node1 against
the gates as written, and two of them came back RED — which is the reporting scheme doing exactly
what it was built for.

**What the emissions say.** S9 is RED on one row and green on the structural claim: permutation
invariance fp64 **2.48e-14** against a 1e-12 bar, `k_axis_params = 0`, `ar_arm_params_match = True`,
params 47.2156 / 145.3532 M inside ±1.5, and the four re-pinned throughput figures confirmed to
within 0.09% after node1's memory-controller fault was repaired — the one red is
`model.main_bf16_argmax_agree` 0.995469, carried as GAP-M3-003 and now `xfail(strict=True)`. S11 and
S12 are green from node1 with `gpu24` executed: resume bitwise 0/287 tensors differing, accum
9.226e-08, EMA 2.115e-15, store write overhead 0.000161, query 0.0108 ms, and an MFU of **0.366032**
taken from a real step rather than defaulted. And S15 is RED on the row that stops the project.

**Then the eighth edition's six.** All still open except WR-52, and WR-53 is the one that should
move before S16: `[S16].epochs_per_day = 111.8 ± 15%` still gates the 20-epoch smoke run against a
measured 41.9, and `plan/P8-gate/`'s three documents ordered that re-pin before P4 ran.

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
| [WR-45](#wr-45) | MAJOR | S8b | `make report-S8b` cannot emit a RED report — the measurement passes are inside the report recipe and abort it | **CLOSED** (`23c2f70` — `s8b-measure` split out, `report-S14` unchained, `test_makefile_report_recipes.py` makes the rule structural) |
| [WR-46](#wr-46) | MAJOR | S8b | a second gated row fails (`assemble.tier_mix_maxdev` 0.0562 against 0.0041) and no ledger, plan document or brief records it | **CLOSED** (`23c2f70`/`a96f2e5` — GAP-M2-012 opened with `sibling_supply.py` behind it; a failing row with no OPEN ledger entry is now a red test) |
| [WR-47](#wr-47) | MAJOR | S8b | corpus_v2's `[m]` figures are stated in `CLAUDE.md` and `plan/plan.md` while `SCOREBOARD.md` has no S8b row and no report exists | **CLOSED** (`0c8fec6`/`cadb1d6` — `reports/S8b-M2-dataset.{json,md}` committed from node1, `SCOREBOARD.md` row RED, `verify` ok `ce7e67f7e3bb1cb2`) |
| [WR-48](#wr-48) | MINOR | S8b | `shard.n_examples`'s drop breakdown sums to 2,998 against its own stated 4,093 — the missing 1,095 is this stage's own new filter | **OPEN** (narrowed at the thirteenth edition: the generator fix + summing test landed at `94cf373` and the CLAUDE.md label slip closed at `0110451`; only the node1 record refresh — the next `make shards`/S8b re-emit — remains) |
| [WR-49](#wr-49) | MINOR | docs | `whitepaper.md` §5.2 still states `Lp = 64` / 4,224 tokens/example as current after S8b resolved 80 / 5,248 | **CLOSED** (`e6be251` — §5.2 carries the S8b row, the 8,320-token geometry relocated to the verifier-facing surface; the §5.4 half is now [WR-53](#wr-53)) |
| [WR-50](#wr-50) | MINOR | process | `test_plan_tree.py` checks the tree's structure, not the numbers its documents restate — and the index row already disagrees with its own phase document | **CLOSED** (2026-08-04) — `94cf373` closed the stage-state half; the `[m]`-figure half is now `test_an_m_figure_the_plan_restates_matches_the_committed_report_it_cites`, which **fired unperturbed on its first run**, naming `plan/plan.md:323` restating `eval.gold_oracle_pass1 = 0.985` against a committed 1.0 |
| [WR-51](#wr-51) | MAJOR | design | `[S17]` holds weight decay equal across the R4 arms, and that one choice is measured elsewhere to invert the AR-vs-diffusion verdict | **OPEN** — narrowed twice: the power half is now pre-registered in `[S17.thresholds]` (`0110451`); the per-arm regularisation and `n_seeds_min` are not |
| [WR-52](#wr-52) | MAJOR | S9 | `make report-S9` is refused before pytest starts — the recipe passes no `--gaps` and `reports/gaps/S9.json` exists | **CLOSED** (`d672d4b` — both M3 targets pass `GAPS=reports/gaps/S9.json`; S9 emitted `5e8ff0e1f2342d8b`) |
| [WR-53](#wr-53) | MAJOR | S9→S16/S18 | P4's re-pin was ordered for `[S16]`/`[S18]` too and landed only in `[S9]`: `epochs_per_day = 111.8` stands against a measured 41.9 | **CLOSED** (both blocks re-pinned with DEVIATIONs; §5.4/§8/§10/§11, the plan tree and `CLAUDE.md` follow; `_p4` companion rows in `MEASURED` keep every `[m]`) |
| [WR-54](#wr-54) | MINOR | S9 | the DEVIATION block calls `pilot_peak_vram_gb_max = 24.141` "a bound the card cannot reach"; under its own unit the card is 25.281 GB | **CLOSED** (parenthetical restated against the measured 25.281 GB in `[S9]`, and `[S16]` states the same in its own block) |
| [WR-55](#wr-55) | MINOR | S9 | the P4 entry criterion "re-measure fertility and `<unk>` over corpus_v2" is in two plan documents and nowhere else | **CLOSED** (`0110451`) |
| [WR-56](#wr-56) | MINOR | process | WR-46's guard is scoped to the assemble artifact; six new stages ship measurement passes it cannot see | **CLOSED** (2026-08-04) — the rule extracted to `unnamed_failing_rows()`, walked over every `$data_root/data/*/measurements.json` by `test_measure_ledger_coverage.py`; 12 pass on node1's 13 artifacts |
| [WR-57](#wr-57) | MINOR | process | six stages are committed with no `SCOREBOARD.md` row, and the plan's start rule reads `green` | **CLOSED 2026-08-03** — all nineteen stages on the board (S13 `9344630aac701f19`, S10 `76cc4ac9e416d7a0`), and `plan/plan.md` states the RED-dependency rule Track A ran under plus P8's STOPPED state |
| [WR-58](#wr-58) | MAJOR | S15 | `[S15]`'s stop clause is GAP-M4-001: the same three targets, already measured 197/200 at S7b and committed as a report-only `pass` | **CLOSED** (2026-08-03) — three mechanisms repaired in two modules, both rows re-measured together at 1.000000, identity enforced in `scoreboard.py verify` |
| [WR-59](#wr-59) | MINOR | process | `SCOREBOARD.md`'s `dev` column counts DEVIATION *lines*, not blocks — `[S9]` reads 2 for one block, because the block quotes the sentence ordering the count | **CLOSED** (`DEVIATION_HEADER` anchors on `^#\s*DEVIATION`; two tests, one pinning the shipped file at `{S3:1, S9:1, S16:1, S18:1}`) |
| [WR-60](#wr-60) | MAJOR | S16 | `configs/pilot40m.toml` runs at **half** §8.2's specified pilot peak LR, and no file in the repo records the deviation | **OPEN** — narrowed twice: the sweep was run (3e-4 wins, 0.1973 vs 0.2158, both re-derived from node1's `step_metric` this edition) and `475f024` writes the decision back into `configs/pilot40m.toml:92-109` with both caveats. Two of its citations do not hold and the pairing clause is claimed rather than satisfied — [WR-95](#wr-95); WR-60 closes with it |
| [WR-61](#wr-61) | MAJOR | S18 | `configs/main150m.toml` shipped `micro_batch = 16`, which OOMs on node1 and contradicts its own gate; three other documents said 8 | **CLOSED** (2026-08-04) — moved to 8 × 8, effective batch unchanged at 64 |
| [WR-62](#wr-62) | MAJOR | process | the `gpu24` tier has no idle guard, so a report emitted while anything else holds the card carries contaminated rows and spurious failures — observed, 3 tests | **OPEN** — narrowed at `de082ec`: a real guard now refuses a **selected `gpu24` pytest session** while another process holds the card (exercised live this edition — `foreign_compute_apps()` returns the S18 run at 23,650 MB), and an idle session attests `[]`. Two limbs stand: the `gpu` tier is deliberately excluded (`test_gpu24_idle_guard.py:129-137` asserts it carries no key), and the **silent half the finding called the worse one** is untouched — `grep -rn foreign_compute_apps scmd/` is empty, so `make s9-measure`'s non-pytest CLI still writes `[m]` rows with no idle check. And the guard's own test file is [WR-90](#wr-90) |
| [WR-63](#wr-63) | MAJOR | S9 | `make s9-measure` passes neither perf flag, so the documented re-derivation of the four re-pinned rows returns 341.9 ms against a committed 226.1 — and the `[m]` source strings never name the configuration | **CLOSED** — `PERF ?= --compile-model --flex-cross-attention`, `_perf_provenance()` in every throughput row, both pinned by tests |
| [WR-64](#wr-64) | MAJOR | S9 | `impl_must_pass_s9_invariance` is not discharged: the committed invariance rows are byte-identical to the pre-flip report, and the headroom on the row carrying S9's stop clause is smaller than the measured flex-vs-dense difference | **OPEN** — instrument built and the figure **confirmed to move** under compile; one `gpu24` command from discharged |
| [WR-65](#wr-65) | MAJOR | S9→S11 | `impl_must_pass_s11_resume` is not discharged and cannot be: `resume_bitwise`'s loop script calls `build(tier)` and `s11-gate` has no perf flag — the instrument gap the same commit fixed for `throughput()` | **OPEN** — instrument built; **bitwise resume holds under `torch.compile`** (0/287, CPU). The flex half needs CUDA |
| [WR-66](#wr-66) | MAJOR | S16 | GAP-M5-006's pre-registered trigger fired — both `gpu24` tests ran, micro-16 measured 10.485 GB — and the row its own block promised to tighten, the ledger state and two plan documents all stand unmoved | **OPEN** — row tightened to **11.533** and the P8 documents follow; the S12 ledger half needs node1 |
| [WR-67](#wr-67) | MINOR | docs | the adopted-stack re-pin reached `gates.toml` and `CLAUDE.md` only; the whitepaper, the plan tree, two live `do_not_proceed_if` strings and `[S17]`'s seed-cost argument still quote the superseded calendars | **CLOSED** (propagation pass) — the durable half, a check of plan prose against `gates.toml` thresholds, is [WR-69](#wr-69) |
| [WR-68](#wr-68) | MINOR | process | the PRE-REGISTRATION CHANGES table says "every gate that has moved" and omits the eight keys the three DEVIATION blocks moved — WR-19's defect, recurring | **CLOSED** (rows 11–13 added, with the `dev` column named as the second register) |
| [WR-69](#wr-69) | MINOR | process | nothing compares plan prose against `config/gates.toml` thresholds — WR-50's guard reads committed reports only, and by its own statement cannot see a ± tolerance or a figure narrated in words | **CLOSED** — `test_a_gate_threshold_the_plan_restates_matches_config_gates_toml`, perturbation-tested on all three shapes after its first draft was found vacuous |
| [WR-70](#wr-70) | MAJOR | S16 | the two decisions the plan keys to S16 — BM25 `k1`/`b` against verified pass@1, and per-`k1` false-negative sampling — did not land, and the escalation clause written for exactly that case ("and the report says so") is unexercised | **CLOSED** (`71c33a2`) — the Close-by is an OR and its ledger branch was satisfied on 2026-08-07: GAP-M2-002 sits on `reports/gaps/S17.json` as `open-escalated-to-S17` invoking the escape clause by name, and `scmd/eval/diagnostics.py:84-90` now reads *"S16 DID NOT SAMPLE IT"*. Closed at the fourteenth edition, two editions late — see [WR-96](#wr-96) for why the re-verification did not catch it |
| [WR-71](#wr-71) | MAJOR | S17 | R4's pre-registration guard cannot fire: `finished_at` is written only by a systemd unit that does not exist on node1, so every run reads `finished_at = NULL` — and the gate arm itself ran `is_gate = 0` | **OPEN** — the finding's own cheap alternative is TAKEN (2026-08-07 night): `tests/fixtures/r4_prereg.json` + `tests/unit/test_r4_preregistration.py` copy node1's `comparison`/`run` rows and check the three rules against `[S17.thresholds]` from a clone. Both halves are now assertions that BREAK when repaired. The preferred fix still needs a relaunch · **SHARPENED 2026-08-22**: all **20** runs in the store read `status = 'running'` and `finished_at IS NULL`, `s18-main150m` and `s29-main150m` (both `is_gate = 1`, both complete) included. The `Verify`'s `systemctl | grep -c scmd` limb now returns 7 and is MISLEADING — all seven are failed transient `systemd-run` units, none a training unit, none carrying `ExecStopPost=finalize`; the limb is corrected in this edition |
| [WR-72](#wr-72) | MINOR | docs | the fourth `epochs_per_day` re-pin moved the row and left every calendar derived from it at 1.57 days/arm and 3.15 days/pair — including `[S16].do_not_proceed_if`; the completed arm measures 33.76 h | **CLOSED** (2026-08-07 night) — and the calendar is a MEASUREMENT now, not a derivation: the arm cost **33.67 h = 1.403 days**, pair **2.81 days**, against 1.377 days [d] from 72.62. `[S16].do_not_proceed_if`, the `[S9]` consequence block and four plan documents re-priced; every earlier figure kept beside it |
| [WR-73](#wr-73) | MINOR | process | the PRE-REGISTRATION CHANGES table stops one move short one day after WR-68 closed it, and its own `dev`-count parenthetical is stale against `_gate_deviations()` | **CLOSED** (2026-08-07 night) — row 14 added, and the narration no longer TRANSCRIBES the counts: two tests, `test_every_stage_with_a_deviation_block_appears_in_the_pre_registration_table` and `test_the_pre_registration_table_does_not_transcribe_the_deviation_counts` |
| [WR-74](#wr-74) | MINOR | process | `reports/gaps/S17.json` is read by no test — the coupling test iterates reports and S17 has none — and it contradicts `reports/gaps/S16.json` on GAP-RUNS-004's state | **CLOSED** (2026-08-07 night) — `tests/unit/test_gap_ledgers.py` walks `reports/gaps/*.json` directly: seven tests over shape, `state` phase, every `tests/…py::name` resolving to a file AND a `def`, ids pinned, orphan ledgers named. **It earned itself immediately** — `GAP-M7-006` was about to be issued a second time |
| [WR-75](#wr-75) | MINOR | S16 | the generated report boilerplate claims "a *training* run refuses a dirty tree" unconditionally; only a `--gate` run does, and the S16 report's own AR rows come from a run recorded `git_dirty = 1` | **OPEN** · **SHARPENED 2026-08-22**: the same unconditional sentence now sits in the committed `reports/S27-runs-runs.md`, whose two scored runs BOTH read `git_dirty = 1`. The run-level half is filed separately as [WR-123](#wr-123) |
| [WR-76](#wr-76) | MINOR | S16 | `[S16].do_not_proceed_if`'s loss clause has no measurement row at any stage, and neither does the plan's `loss_by_t[0]` criterion — both instruments are recorded every step | **OPEN** |
| [WR-77](#wr-77) | MINOR | process | `plan/plan.md`'s P8 row and `plan/P8-gate/objective.md:7` read "not started" against an emitted S16 and a completed 100-epoch arm; WR-50's state guard is anchored on stage rows, not phase rows | **CLOSED** (2026-08-07 night) — both cells restated, and the new guard `test_no_phase_reads_not_started_when_one_of_its_stages_has_emitted_a_report` found a THIRD in `plan/P6-report/objective.md`, against an S13 green since 2026-08-03 |
| [WR-78](#wr-78) | MINOR | S17 | R4's two arms were launched from different commits and nothing compares code between them — verified harmless on this pair, undetectable on the next | **CLOSED** (2026-08-07 night) — filed as GAP-RUNS-010 with a real check: `test_the_two_arms_ran_from_different_commits_and_the_diff_is_recorded_as_harmless` runs `git diff --name-only` between the arms' shas and fails on any path under `scmd/`, `configs/` or `config/`. Passes today: 7 files, none of them code |
| [WR-79](#wr-79) | ~~BLOCKER~~ MAJOR | S17 | `[S17]`'s six `required_measurements` have no implementation, and the absence is recorded only in prose — no gap ledger entry, no `xfail(strict)`, and the guard named for this job checks only that the keys are dotted strings | **OPEN — RE-SCOPED** (fourteenth edition, BLOCKER → MAJOR). The BUILD half is **closed**: all six rows have producers (`scmd/eval/verdict.py:52-54` `REQUIRED_ROWS`, the `s17-pass1`/`s17-score`/`s17-gate`/`r4-decide` CLI, `de5ec9e`/`068f46b`). The MEASURED half is void by decision, not by evidence — the 2026-08-11 retirement block states *"nothing is owed"* and S17 emits no report. What stands is the DURABLE half: no gates→emitter guard exists at any stage, and the practice recurs at `[S22]` — [WR-91](#wr-91) · **STANDS on the durable half, and [WR-121](#wr-121) is its fourth instance** — the guard its *Close by* asks for exists by NAME (`test_every_gate_with_required_measurements_is_satisfiable`) and asserts only that keys contain a dot |
| [WR-80](#wr-80) | MAJOR | S17 | the three documents a reader is told to read first carry the SCMD arm's number and the ambient floor; none records that the AR arm finished and won by 7.375 pp — `HANDOFF.md` was written 15.6 h after that result | **OPEN** — narrowed to `HANDOFF.md` alone: `916399a` put the full record in `plan/plan.md:111` (AR 0.18125 = 145/800 vs SCMD 0.10750 = 86/800, +7.375 pp, p = 0.0347, p = 0.0002 at AR's held-out best) and `CLAUDE.md:32`/`:895` carry the headline with "R4 did not pass". `git diff ff4008b..HEAD -- HANDOFF.md` is **empty** across all 53 commits; §5 still gives 0.10375 with no AR number — and now also forbids a run that is running ([WR-93](#wr-93)) |
| [WR-81](#wr-81) | MINOR | S17 | `eval_metric` still has 0 rows and `Runner.fit` still has no eval branch; the held-out curve lives outside the store, and the in-loop half is in no TO-PLAN item and no gap ledger although its stated blocker is gone | **OPEN** |
| [WR-82](#wr-82) | MINOR | S17 | GAP-RUNS-011's headline rests on a minimum GAP-RUNS-012 says the data does not support; the two entries are in the same file and neither names the other | **OPEN** |
| [WR-83](#wr-83) | MAJOR | runs | `CLAUDE.md`'s "DIAGNOSE FIRST" list (overnight Memtest86+, DRAM to 5200/4800, the 12VHPWR/PSU check) was executed nowhere and no decision to skip it is recorded — while the AR arm's 34.6 h and two further days of GPU campaigns ran on the undiagnosed box, with the 3.96-day main run next | **CLOSED** (`config/gates.toml`, the *"WR-83 WITHDRAWN — RISK ACCEPTED (maintainer, 2026-08-11)"* line beside `[S18.thresholds]`, with `plan/TO-PLAN.md` §5 and `plan/plan.md`'s P9 cell amended the same day — **before** the 2026-08-12 launch). The finding asked for a diagnosis *or* a recorded skip-decision; the decision exists and is dated. The diagnostics were still never run (boot 0 unchanged at 2026-08-07 10:49:00Z, DRAM 5600 MT/s @ 1.1 V) and `CLAUDE.md:374-377` still prescribes them — that residual is [WR-93](#wr-93) |
| [WR-84](#wr-84) | MINOR | S17 | `2249df9` said the techreport claimed "three times" that the AR arm had not finished; there were at least five, two survive into the committed sections and the shipped PDF — and the held-out-best p = 0.0002, the statistic most decisive against SCMD, appears nowhere in the LaTeX | **CLOSED** (`829832d`/`8481707`) — both named loci corrected (`00-roadmap.tex` now *"has also completed"*, `08-gaps.tex:53-55` *"both S17 arms are complete"*), and p = 0.0002 landed at `07-evaluation.tex:311` inside `sec:eval-armpair` with `\wrfind{WR-84}` and the one-sided omission admitted. Two residuals recorded rather than held open: no durable check in `techreport-sync/checks.py`, and node1's local PDF is still the pre-correction 108-pp build (the corrected one was made on hyperlolipop) |
| [WR-85](#wr-85) | MINOR | S17 | one `\meas{}` figure fails re-derivation: AR held-out epoch 1 reads 0.321241 against the fixture's 0.321236013, inherited from `doc/heldout-curves.md:44`, which has disagreed with the fixture it landed beside since `836b1f0` | **OPEN** — narrowed: the `\meas{}` carrier is corrected at `06-convergence.tex:366` with a disclosed footnote crediting the finding (`829832d`), but `doc/heldout-curves.md:44` — the source the footnote itself blames — still prints 0.321241, untouched in this range, and no check binds document to fixture |
| [WR-86](#wr-86) | MINOR | docs | committed `HANDOFF.md` lists `references/train/` in its four-KB table ("read `INDEX.md` first") — a directory that exists only on the unmerged `kb/training-review` branch, so the newcomer's briefing points at content their clone does not have | **CLOSED (`43a53b2`)** — the merge brought `kb/training-review` in; `git ls-files references/train` returns 10 tracked files and `INDEX.md`/`OPEN.md`/`notes/` are present in a fresh clone |
| [WR-87](#wr-87) | MINOR | docs | `CLAUDE.md`'s Known-gaps section contradicts the ledgers on three ids — GAP-M4-001 "Open, not closed" vs `closed-at-S15`, GAP-M3-001 among "Five gaps remain" vs `closed-at-S9`, GAP-F2-001 "S6 re-measures it" vs `closed-at-S6` — against the authority table's own rule that the ledger wins | **OPEN** — re-verified verbatim; all three survive, the prose byte-identical, at `CLAUDE.md:850/868/877` (the line numbers drifted exactly as the finding predicted) |
| [WR-88](#wr-88) | MAJOR | S25/S8b | `corpus_v2` does not rebuild to 192,836: the control at the span refactor's parent already emits 192,846 from unchanged inputs, so GAP-M2-015's attribution to the span pass is refuted by its own `_ctrl` row — and `[S20]`'s legacy-id clause cannot see it, because it re-hashes a frozen input vector rather than rebuilding | **OPEN** |
| [WR-89](#wr-89) | MAJOR | S18 | `[S18].do_not_proceed_if`'s `peak_vram_gb_max` limb fired at step 2 (5.76 s in) and the 3.96-day spend has continued for 31 h; the threshold was rightly not moved, but no document records a decision to proceed under a fired stop clause, and `gates.toml` still quotes a bench figure where the limb's own quantity belongs | **OPEN** |
| [WR-90](#wr-90) | MAJOR | process | `test_gpu24_idle_guard.py` monkeypatches conftest's session global, so 3 of its 9 results are silently absent from every `reports/_raw/` session since `de082ec` — the +3 drift visible in five commit trailers, in the artifact this audit and `scoreboard.py` read | **OPEN** |
| [WR-91](#wr-91) | MAJOR | S22 | `[S22]` (priority 1) declares `eval.pass1_file` and `eval.pass32_file`, and no emitter is reachable for that stage; the only all-stage guard for the property asserts the keys contain a dot | **CLOSED (`1113108`)** — `s18-gate --stage {S18,S22}`, a `"S22"` entry in `_PIN_PROVENANCE` and an `S22_DIR` data path bind all four keys to a reachable emitter; `test_report_s18.py:206` asserts `set(gates["S22"]["required_measurements"]) <= _keys(rows)`. The DURABLE half moves to [WR-121](#wr-121) |
| [WR-92](#wr-92) | MAJOR | S21 | corpus_v3's content screens were fitted over the 57 acquired checkouts, delete rows from a gated count, and are pre-registered nowhere — three commits before the same round refused a gate row on WR-20 grounds | **OPEN** |
| [WR-93](#wr-93) | MINOR | docs | `plan/plan.md`'s P9 cell reads "not started", `HANDOFF.md:208` forbids starting the main run, and `CLAUDE.md` still prescribes a withdrawn diagnosis — while `s18-main150m` holds the card; both plan guards anchor on emitted reports and `HANDOFF.md` is read by no test | **OPEN — narrowed 2026-08-19**: the `plan/plan.md` limb is FIXED (the P9 cell now reads "run COMPLETE 2026-08-16 12:59:47 UTC"). Two limbs stand, and the CLAUDE.md line drifted from `:374` to **`:508-511`**; the same withdrawn prescription is also un-restated at `HANDOFF.md:59-60`, a locus the finding did not name · **NARROWED 2026-08-22 to the `HANDOFF.md` limb alone**: `plan/plan.md:112` no longer reads "not started"; `HANDOFF.md:207` still reads "**R4 is the gate, and R4 kills the project.** Do not start the 3.96-day main run…" against a gate retired 2026-08-11 and a main run finished twice (s18, s29) |
| [WR-94](#wr-94) | MINOR | S21 | "an order that cannot drift" is prose: no test asserts the ORDER of `config/hosts/node1-v3.toml`'s source list | **OPEN — narrowed 2026-08-19**: the Verify no longer reproduces. Three tests now read the file (`test_corpus_screens.py:811`, `test_common_paths.py:177`, `test_corpus_sources.py:919`, landed with `cdca732`) — but all three collapse it to a **set** (`{s["subdir"] for s in _v3_sources()}` at `:828`, `:855`, `:921`), so order remains unasserted. That residue is the finding, and it is one assertion beside the existing `_v3_sources()` helper |
| [WR-95](#wr-95) | MINOR | S16 | the WR-60 write-back cites four `run.lr6e4_*` rows that carry no loss for a loss claim, `0.2158` appears in no report, and the commit's "satisfied by reference" β2/warmup record does not exist | **OPEN** |
| [WR-96](#wr-96) | MINOR | process | a `Verify` clause that greps for prose is satisfied by the prose that repairs it — how WR-70 survived two editions after being fixed | **CLOSED 2026-08-19** — the rule landed in `.claude/skills/stage-audit/SKILL.md`'s trust pass step 3: a prose `Verify` must pin an expected count, exclude the correction marker, or read the artifact rather than a sentence about it. Filed with the three further victims this edition found — WR-70 (two editions), [WR-109](#wr-109) and [WR-103](#wr-103) (three days each) |
| [WR-97](#wr-97) | MINOR | S23 | `[S23]`'s gated row is produced by a live REPL pass while the stage requires no `lean` tier and the artifact it reads carries no host, sha or commit | **OPEN** |
| [WR-98](#wr-98) | MAJOR | S25 | no committed code on any ref can emit the ten rows in `s25_v1/measurements.json` — the failing row that buys the `measure` tier its green comes from a builder that exists on no branch | **CLOSED (`4ac538c`)** — `git log --all -S'v2_array_identity'` now returns **10** commits, not 1; `scmd/data/cli.py:1716/1742/1762` emit `shard.spans_exact_frac`, `shard.v2_array_identity` and its control from committed code |
| [WR-99](#wr-99) | MAJOR | S24 | the runaway bound added for GAP-RUNS-014 samples only between candidates and at admission; its own docstring names the pool-level ceiling and the 8-worker envelope as what stands in the residual window, and the kernel dump shows one worker at 95.6 GB against seven at 2.6 MB — so that mitigation had ~90 GB of slack while the box died | **OPEN** |
| [WR-100](#wr-100) | MINOR | S21 | GAP-M2-016's "3,551 templated declarations" returns 3,511 under two independent lexers and no lexer choice explains it (its total is 40 lower while its ≥20× class is 40 higher); and the 37.2% headline it withdraws survives as a live measured claim in four files, one of them the module implementing the screen | **CLOSED** (`bc1f02a` — both limbs: the total corrected in place to 3,511 with the correction disclosed in the entry, and all four `37.2%` loci restated against the 0.295–0.364 range. The residual total is [WR-104](#wr-104)) |
| [WR-101](#wr-101) | MAJOR | S21 | `9bcd8b6`'s "cohort 14 of 79, filesystem-verifiable without Lean" is a snapshot of mutable filesystem state (10 at 08:07, 8 at 08:20) and sees only part of the class it names — 27 of the 75 swept sources fail on it, and the `lake build` its error prescribes left 5 of 7 roots still missing | **OPEN** |
| [WR-102](#wr-102) | MAJOR | S21 | 11 of the 17 empty-environment sources have no mathlib in their workspace, so the unresolvable import is `Mathlib` and not the module the diagnostic blames — refuting `scmd/lean/cli.py:652`'s "every acquired source builds against mathlib at our pin" without running Lean | **CLOSED** 2026-08-14 (`27e5efb`) — three days BEFORE the finding was published, on a lineage the fifteenth edition's checkout did not carry: the comment is gone, `import Mathlib` is dropped whenever a source is selected, and the replacement comment names all 11 sources plus the 6 collision cases |
| [WR-103](#wr-103) | MAJOR | S21 | the source-list freeze was verified by `selfcheck`, whose per-source check is `Path(module_root).is_dir()`, and `[S21]` pinned no relation between the frozen 79 and `shard.source_count` — so a corpus_v3 built from the 48 sources that currently work would go green | **CLOSED 2026-08-15** (`ee6226d`) — the finding's own suggested close landed as `[S21.thresholds].source_accounting = true`, before any v3 shard existed |
| [WR-104](#wr-104) | MINOR | S21 | GAP-M2-016's corrected entry still carries 7,688 total / 5,805 IEANTN against 7,728 / 5,839 re-derived under the entry's own stated regex — the same 40 the correction moved off the ≥20× class — while its new note quantifies the denominator's sensitivity as 2 | **OPEN** |
| [WR-105](#wr-105) | MAJOR | process | the two `gpu24` commands WR-64/WR-65 call "one command from discharged" were run on 2026-08-12 and both failed in seconds, on an interpreter whose torch comes from the orphaned `~/.local` user-site tree; the attempt exists only in a transient systemd journal | **OPEN** |
| [WR-106](#wr-106) | MINOR | process | four of the fourteenth edition's Verify blocks do not print what they say — one because it was run in an agent worktree where the untracked `reports/_raw/` does not exist, one because it names a ref that exists nowhere | **OPEN** |
| [WR-107](#wr-107) | MINOR | S21 | the priority-1 corpus_v3 sweep, its resume logic and the root-build repair all ran from `/tmp/claude-1000/<session-uuid>/scratchpad/*.sh` under transient units, so what produced v3's name tables is recorded in neither the repo nor `$data_root` | **OPEN** |
| [WR-108](#wr-108) | MAJOR | docs | the 2026-08-11 R4 retirement did not reach `doc/techreport/`: the LaTeX and the shipped/Dropbox PDF present the kill gate as live and decisive, F-20 still claims the six `gate.*` rows are computed nowhere against a paragraph eleven lines earlier in the same document, and WR-83 is quoted as open | **OPEN** (edition 13b, filed as WR-88) · **NARROWED 2026-08-22 to the F-20 limb**: four techreport sections carry the retirement and `00-roadmap.tex` no longer says "kills the project", but `08-gaps.tex:97` still says none of the six `gate.*` rows is computed, against 5–9 hits each under `scmd/` |
| [WR-109](#wr-109) | MAJOR | S18 | `plan/P9-main/`'s objective, caveats and gates all still gate S18 on the REPLACED `do_not_proceed_if` limb — "P8 **passed** — no exceptions", "There is no branch where this runs without S17 passing" — while `plan/plan.md`'s P9 row was updated in the same commit; and `gates.md`'s verbatim quote was already stale by one re-pin | **CLOSED 2026-08-16** (`c1abd58`) — verified 2026-08-19: `objective.md:6` reads `~~P8 passed~~ **REPLACED**`, `caveats.md:5` `~~…~~ **SUPERSEDED 2026-08-11**`, `gates.md:21` **THAT LIMB IS REPLACED** and names its own stale calendar quote. All three limbs repaired; this row was stale, not the plan (edition 13b, filed as WR-89) |
| [WR-110](#wr-110) | MINOR | S23 | `plan/P12-rl/objective.md:12` reads **State: not started** against a green S23, and WR-77's guard cannot see it: the stage id and `**State:**` fall on different lines after a wrap, and the guard reads only `line[:m.start()]` | **OPEN** (edition 13b, filed as WR-90) |
| [WR-111](#wr-111) | MINOR | S21 | `[S21]`'s whole yield rule — `yield_ladder`, `yield_refuse_below`, the `shard.yield_vs_v2` required measurement and pre-registration row 17 — is in no commit on any branch, so a rule described as pre-registered is anchored to an mtime | **CLOSED** 2026-08-16 (edition 13b, filed as WR-91) — the rule landed as pre-registration row 22 in the reconciliation's S21(M2) commit, still before any v3 shard exists |
| [WR-112](#wr-112) | MINOR | S23 | M9's module contract says "nothing imports M9" and M7 imports it at two sites, one of which produces S23's own gated `rl.reward_oracle_agreement` row; the deviation is disclosed in the source's docstrings and in no plan document | **OPEN** (edition 13b, filed as WR-92) |
| [WR-113](#wr-113) | MINOR | process | `6a19946`'s `Tests:` trailer claims "unit green through this branch's commits" while two `test_gap_ledgers` failures introduced by `ce20015` on that branch were live; the six commits after it each disclosed the red and this one did not | **OPEN** (edition 13b, filed as WR-93) |
| [WR-114](#wr-114) | MAJOR | process | `ae8a29c` wrote the bold span `[S27] EMITTED GREEN` into `plan/plan.md`, turning a guard committed one commit earlier RED because `SCOREBOARD.md` has no S27 row; its `Tests:` trailer cites a real 97-passed session that ran 70 seconds BEFORE the span existed, `bf555dd` shipped on top undisclosed, HEAD is still red on three guards, and the live `s29-main150m` records that HEAD with `git_dirty = 0` | **CLOSED 2026-08-18** (`79b356d` + `e4c8b90`) — both limbs, 4 h after this edition published: the ledger repairs landed (`ORPHAN_LEDGERS` gains `S27`, the entry gains its `fix` field) and the P9 cell was reworded, so the guard simulation over HEAD's `plan/plan.md` returns 0 violations. [WR-115](#wr-115), the un-emitted green itself, is untouched by both |
| [WR-115](#wr-115) | MAJOR | S29 | `[S29].do_not_proceed_if`, the stanza authorising a ~3.9-day spend after deferring its reproduction control, rests on "[S27] emitted GREEN on all 26 rows" — a status with no committed report, no `SCOREBOARD.md` row, and therefore no pass through `tools/scoreboard.py`'s own INCOMPLETE refusal; the 26 rows do all read `pass` in `$data_root` | **CLOSED (`61beb5f`)** — `reports/S27-runs-runs.json` is committed **green**, 26/26 rows, `evidence_id 3a9ebcfddf56d412`, and `SCOREBOARD.md` carries one `S27` row. Emitted BEFORE the S29 report, which is the order that makes the citation true rather than retrospectively excused |
| [WR-116](#wr-116) | MINOR | docs | all four library counts `CLAUDE.md` states are stale (260/254, "43 of 45" since `737ce03`, 256, "six in 248") against 340/329/11 — while every count a test reads was updated correctly by the same pass (`.githooks/large-allowlist` 329, `NO_PDF` 11), so the defect is the missing guard, not the numbers | **OPEN** · **NARROWED 2026-08-22 to the durable half**: the merge recomputed every count correctly (353 bib = 353 notes = 341 PDFs + 12 NO_PDF; `CLAUDE.md` now states 353/341/12) and nothing still guards a count the PROSE states — `CLAUDE.md:1369` reads "the library is **269**" |
| [WR-117](#wr-117) | MINOR | S21 | `source_accounting` — the committed refusal that closes WR-103 — takes its strictness entirely from `config/sources/v3-exclusions.json`, which is uncommitted and has gone from 3 to 12 exclusions since the gate landed, moving the must-emit count from 76 to 67 | **CLOSED 2026-08-18** (`cdca732`) — the file landed committed with all 12 entries, and the close condition is met on the reading that matters: the only existing v3 shard is the TWO-source pre-freeze pilot, which the identity cannot judge |
| [WR-118](#wr-118) | MAJOR | S27/S29 | `scoreboard.py emit` publishes a report attributing a test session it did NOT run: `newest_raw()` takes the newest `reports/_raw/*.json` by MTIME with no check that the session is this emission's. Observed 2026-08-22 — pytest failed to start and the report adopted a CONCURRENT session's 3,264-test run | **OPEN** — the status guard held (tiers ['unit','cpu'] vs six required → INCOMPLETE) and the artifacts were discarded, but had the borrowed session covered all six tiers the emission would have computed GREEN on another process's evidence. Impossible when one session owned the box; not impossible now |
| [WR-119](#wr-119) | MAJOR | S4 | `test_the_legacy_artifact_is_read_only_on_disk` asserts a property GIT CANNOT CARRY — git tracks the executable bit and nothing else, so `scmd/tok/artifacts/legacy/lean_ws32k.json` checks out `-rw-rw-r--` in any fresh clone while node1's tree has `-r--r--r--` | **OPEN** — GAP-TOK-001's protection is ABSENT on every new checkout: the exhibit that must never be trained on is writable the moment someone clones. The repair is a conftest or Makefile step that SETS the bit, not a test that assumes it survived |
| [WR-120](#wr-120) | MAJOR | all | **A committed record naming an UNCOMMITTED artifact — one shape, three instances in one day**, none visible on the machine holding both halves because the tests glob the working tree: whitepaper.md's Appendix B cited 340 bib keys against a 260-key committed `scmd.bib`; six committed Makefile targets invoked tools absent from HEAD; `reports/gaps/S17.json` cited a test absent from HEAD | **OPEN on the durable half.** All three instances fixed (`9789ae2`, `19a204f`), but NOTHING checks that a test's inputs are committed. `commit-msg` checks that a report NAMED by a commit is staged — the same class one artifact along — and would have caught none of the three · **EXTENDED 2026-08-22 — a fourth instance, on the document authorising the next spend**: `doc/graph-tokenizer-wl.md` and `CLAUDE.md` both name `~/GraphTokennizer/doc/techreport/build/gtok-techreport.pdf`, which does not exist on node1, and the headline delta `0.0414` returns **zero files** anywhere in that checkout |
| [WR-121](#wr-121) | MAJOR | S31 | `[S31]` — pre-registered 2026-08-21 to authorise three 100-epoch pilot arms — declares 30 `required_measurements` and **six have no producer**: `eval.pointer_mrr_delta_{tele,gnn,combo}` and `eval.pass32_ambient_complement_{tele,gnn,combo}`, both strings 0 times under `scmd/`. The clause names them as THE transfer rule and THE adoption headline | **OPEN — DECISION-RULE HALF CLOSED 2026-08-25.** The transfer rule is built: `tools/measure/pointer_mrr_delta.py` computes the paired bootstrap (design-sha, host and empty-intersection refusals in the tool) and `scmd.report.cli s33-gate` emits `eval.pointer_mrr_delta_*`, so all three [S31] arm rows and [S33]'s two are satisfiable and their `KNOWN_UNSATISFIABLE` entries are deleted. The ADOPTION HEADLINE half **stands**: `eval.pass32_ambient_complement_*` still has no producer. The durable half is closed separately — `tools/measure/gate_key_producers.py` + `test_gate_key_producers.py` are the generic guard [WR-79](#wr-79)'s *Close by* asked for, and it is what forced this entry |
| [WR-122](#wr-122) | MAJOR | S21 | corpus_v3's `shard.n_examples` states "Dropped 21489" and itemises **19,452**; the missing **2,037** is exactly `n_sorry_bearing` 597 + `n_unbuilt_module` 1,351 + `n_cross_source_loser` 89. **597 `sorry`-bearing blocks were screened out of the frozen corpus and the number appears 0 times in the committed report**, beside a zero-tolerance `emitted_sorry_count = 0` the screen is what satisfies | **OPEN** — [WR-48](#wr-48) recurring on the priority-1 deliverable; the guard written FOR WR-48 passes because it hand-writes `n_dropped` in a synthetic fixture and never crosses the seam to `BuildStats.n_dropped` |
| [WR-123](#wr-123) | MAJOR | S27 | a committed run-stage report records **nothing** about whether the RUN it scores came from a clean tree. `[S27]` — green, and the entry ticket `[S28]`/`[S29]`/`[S30]`/`[S31]` all cite — scores two runs that both read `git_dirty = 1`, while its own boilerplate says a training run refuses a dirty tree. `git_diff_sha`, the one function that would make a dirty run reproducible, has **zero callers** | **OPEN** — the information exists in the store and in M6's live dashboard and reaches no evidence-chain row; `git_dirty` is also satisfied by a single untracked file, which the boolean cannot distinguish from uncommitted source |
| [WR-124](#wr-124) | MINOR | this file | **7 of 42 open findings' `Verify` blocks are wrapped in `ssh node1`**, which fails on publickey FROM node1 — the host the project has run on since 2026-08-15 and the host the data is on — and [WR-118](#wr-118)/[WR-119](#wr-119)/[WR-120](#wr-120) carry no `Verify` block at all | **CLOSED (this edition)** — all ten repaired: the seven `ssh` wrappers stripped to the local commands that were always underneath, and the three missing blocks written and run |
| [WR-125](#wr-125) | MAJOR | S30/S28 | `[S30].do_not_proceed_if` said the `[S28]` launch **"DOES NOT START until the HANDOFF.md hardware prescription … is on record"**. `s28-pilot40m-repro` started **10:29:05Z** from `43a53b2` — that clause, no Memtest86+ pass — and the *"or its DATED WAIVER"* limb plus the emitter branch that makes a waiver pass landed at **10:32:43Z**, 3m38s later | **OPEN** — the maintainer's decision is not in question and the record file predates the launch by 2 minutes; the CLAUSE and the EMITTER do not, and pre-registration row 30's "waiver predates the S28 launch" is true only of the record file |
| [WR-126](#wr-126) | MINOR | S40 | `[S40]` is measured GREEN on every row (`/data/scmd/data/s40_v1/`, 2026-09-11) and **no report is emitted, no SCOREBOARD row exists** — eight days of a passing stage held in a `$data_root` directory | **CLOSED** (2026-09-19 — `reports/S40-M6-dashboard.md` emitted GREEN from node1, in the commit carrying this line) |
| [WR-127](#wr-127) | MINOR | P16 | `plan/plan.md`'s P16 cell still reads *"No gate block exists yet and no report is emitted"* and *"`P2M` waits on the two-point fit"* — false since `a57b88e` (13:12Z the same day) and `6ac0e8c` (Theorems IS the P2M build) | **CLOSED** (2026-09-19 — the cell rewritten to the state the commits and artifacts record, same commit as WR-126) |
| [WR-128](#wr-128) | MAJOR | S42 | `records.jsonl` is an append log — **32,039 lines, 23,944 modules, 8,095 superseded** — with **no run, binary, options or host marker on any record**; runs v2–v5 elaborated on the stock REPL (`559dfbb1…`), v6 on the skeleton (`c0e00824…`); the **13 record-only modules are all 217–261 KB and include `S_FLT_fermatLastTheorem`**; `config/hosts/node1-v5.toml` pins the STOCK digest with no `repl_skeleton`, so a node1 continuation would run the other binary; and the skeleton digest appears in no host file, gate row or ledger | **OPEN, narrowed** — `record_provenance` (`scmd/lean/corpus.py`) now puts `{repl_binary_sha256, repl_skeleton, lean_options, repl_commit, code_sha}` on every record and deps row a v5 host writes; `corpus_id` folds a host's pinned `repl_binary_sha256` (2026-09-20, legacy ids unmoved by test); `tools/corpus/v5_canonical_records.py` writes the last-line-per-module file a freeze may read and refuses a line without provenance under `--require-provenance`. Still open: the 32,039-line artifact's own lines carry no provenance, and `node1-v5.toml` still pins the stock binary |
| [WR-129](#wr-129) | MAJOR | S42 | The four eval entry points call `prepare_targets(rows, mathlib_root)` with no `sources`, so an FLT row is a **loud refusal** — no gold control and no verified pass@k can run on corpus_v5 | **CLOSED** (2026-09-20 — the FLT gold control RAN: `gold_oracle = 0.9770` over 174 targets re-extracted on the stock v4.33.1 REPL, render-exact 1.0, scored against `env_names_v1.flt_p2m.tsv`; the 4 failures are GAP-M4-001's class — `Invalid alternative name` on a case label expanded to its full name, three times, and one field projection — a harness artifact already characterised on mathlib, not FLT; `/data/scmd/data/s42_v1/flt_gold_oracle.log`) |
| [WR-130](#wr-130) | MINOR | S42 | `scmd/eval/cli.py`'s `_lean_bits` read the ambient table from `<data_root>/lean/env_names_v1.tsv` unconditionally — on `node1-v5` that is the **v4.31 mathlib table**, so a v5/FLT gold control would have scored admissibility against the wrong `A` with nothing raised | **CLOSED** (2026-09-20 — `oracle --names` and `_lean_bits(cfg, names)`; the default is unchanged for every pre-v5 caller) |
| [WR-131](#wr-131) | MAJOR | S43 | The frozen eval populations are TRAINABLE on corpus_v5: **186 of `heldout600` and 142 of `pinned200`** are train-side in all three of the probe build's splits, and **179 + 36 are absent** (renamed, removed or dropped at `db584cd6`) — `[S43].frozen_eval_population_leak_max = 0` would fire on the freeze | **CLOSED** (2026-09-20 — the repair ran: 775 of 800 present, forced test-side, 25 absent; and its FIRST version broke `novel_premise_violations` 0 -> 20 by forcing membership into a property-defined split, so the forcing is now confined to `file`, the one split whose membership is a seeded partition) |
| [WR-132](#wr-132) | MINOR | S42/S43 | `shard.near_dup_frac` reads **0.237869** on corpus_v5 (v2 0.002648, v3 0.002657) and it is not the two-revision axis (v5 carries mathlib once): P2M's helper population is near-duplicated at the statement level (pp_type 0.3199). `[S42]` pre-registered `near_dup` report-only on first sight, so S42 is green; the build's `[S21]`-keyed row fails at the same number and the FREEZE has no rule for it | **OPEN** — a decision the freeze commit must carry: a bound written against this distribution, or a dedup rule for generated helpers |
| [WR-133](#wr-133) | MAJOR | S19/S43 | The admission rubric's generated-content test reads `.gitattributes` and nothing else, so **`jcreedcmu/Noperthedron` is ADMITTED at the v4.33.1 pin on 101,064 proof declarations — 100,254 of them `private theorem r_<n> : RangeOk … := by decide +kernel`, written by `scripts/gen_kernel_chunks.py`**, 43% of the whole cohort's yield. Every one is private (never a premise), cites nothing, and is dropped by the degenerate screen — so admitting it costs kernel-reduction REPL hours and yields ZERO rows, the exact failure `source_audit.py`'s docstring says it exists to prevent | **OPEN** — the number is corrected in `doc/corpus-v5-releases.md` (27 repos, 131,553); changing the RUBRIC moves an S19 admission gate and is the maintainer's |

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

### WR-45
**`make report-S8b` cannot emit a RED report — the measurement passes run inside the report recipe and abort it.** · MAJOR · S8b · **CLOSED** (`23c2f70`)

`plan/P3-dataset/objective.md` §S8b: *"Report: `reports/S8b-M2-dataset.md`; the shard rebuild runs on
node1 (`make shards`)."* And the honesty controls (`CLAUDE.md`, "Working rules that are enforced,
not suggested"): *"Reports are generated, never written. `make report STAGE=S1 MODULE=M1` runs the
suite itself."* S7's committed RED is the precedent the working thread invokes by name — `801981b`:
*"S8b will land RED on that row and say this."*

Observed. `Makefile:228` is the only report recipe in the file that puts its **measurement passes**
inside the report chain:

```
report-S8b: ## S8b's evidence chain: f2 + shards + assemble, the suite, the report (node1)
	$(PY) -m scmd.data.cli f2-gate --bank $$($(PY) -m scmd.lean.cli corpus-path hypo)
	$(PY) -m scmd.data.cli --pure assemble --stage S8b \
	  --examples $(or $(EXAMPLES),192836) -w $(or $(WORKERS),6)
	$(PY) -m scmd.lean.cli merge-measurements ... --out /tmp/s8b_all.json
	$(MAKE) report STAGE=S8b MODULE=M2 TIERS=unit,cpu,measure ...
```

Both passes end `return 1 if any(m["verdict"] == "fail" for m in ms) else 0`
(`scmd/data/cli.py:1470`, and the same line at `:226`, `:379`, `:951`, `:1612`), so make aborts at
the second recipe line and never reaches `merge-measurements` or `make report`. `report-S6`,
`report-S7` and `report-S8` are all built the other way round — they start from
`measurements.json` files that a **separate** target (`bm25`, `nearmiss`, `assemble`) already wrote,
which is exactly why S7 was able to commit RED.

This is not hypothetical: it is what happened. The last line of node1's
`/data/scmd/logs-s8b-chain3.log`, written 19:27:11 UTC on 2026-08-02, is

```
  FAIL assemble.k_freq_maxdev                                           0.012705 <= 0.0041
  ...
  FAIL assemble.tier_mix_maxdev                                           0.0562 <= 0.0041
wrote /data/scmd/data/assemble_v1/measurements.json and /data/scmd/data/assemble_v1/SUMMARY.json
make: *** [Makefile:219: report-S8b] Error 1
```

At the commit that run used (`801981b`), `Makefile:219` is the `--pure assemble --stage S8b` line —
confirmed with `git show 801981b:Makefile | sed -n '214,224p'`, where the sixth line printed is line
219. So the abort is the assemble pass, and no S8b report was produced. `git log --all --oneline --
'reports/S8b*'` is empty on every branch, and node1's working tree has none either.

Why it matters. **`R4` is downstream of a corpus whose status the evidence chain has never
computed.** The project's central discipline is that `status` is computed and a RED is committed
rather than repaired away — S7 is the proof it works. Here the *recipe* makes the RED unreachable:
the one path that would have written the report is the path that fails when there is something to
report. The remedy is one line of Makefile, and it is the difference between "S8b is red on two rows
and here is the report that says so" and the current state, in which nothing in the repo says
anything at all.

**Verify:**
```bash
grep -n "report-S8b" -A6 Makefile && sed -n '1470p' scmd/data/cli.py && ssh node1 'tail -3 /data/scmd/logs-s8b-chain3.log'
```
**Close by:** `report-S8b` restructured so the report generator runs regardless of the measurement
passes' exit codes (the shape `report-S6`/`report-S7`/`report-S8` already use — a separate
`s8b-measure` target, or `-` prefixes on the two pass lines), and `reports/S8b-M2-dataset.{json,md}`
committed from node1 with whatever `status` the rows compute to. `report-S14` has the same shape
(`s14-gate` inline at `Makefile:224`) and did not bite only because S14 is green; fixing one and not
the other leaves the trap set.

---

**Closed 2026-08-02 at `23c2f70`, twenty-two minutes after this finding was written, and closed
structurally rather than locally.** `s8b-measure` is now its own target (`Makefile:235`) and
`report-S8b` (`:240`) starts at `merge-measurements`, the shape `report-S6`/`S7`/`S8` already used;
`report-S14` no longer chains `s14-gate`, so the trap this finding said was still armed is
disarmed too. The durable half is `tests/unit/test_makefile_report_recipes.py` — three tests, one
of which (`test_a_report_recipe_only_merges_and_emits`) asserts the rule for every report recipe
while `test_the_exempt_recipes_still_exist_and_still_chain_a_pass` names and counts the five
inherited recipes that do chain a pass, so the exemption is enumerated rather than implicit. The
commit's own account is exact: *"the report became unreachable at exactly the moment there was
something to report."*

**Verify (re-run at close):** `grep -n "^s8b-measure\|^report-S8b" -A6 Makefile` shows the split;
`grep -n "^def test_" tests/unit/test_makefile_report_recipes.py` shows the three tests.

---

### WR-46
**A second gated row fails on corpus_v2, and no ledger, plan document or brief records it.** · MAJOR · S8b · **CLOSED** (`23c2f70`, `a96f2e5`)

`config/gates.toml` `[S8b.thresholds]`: `mixture_realised_maxdev = 0.0041`, and
`assemble.tier_mix_maxdev` is in `[S8b].required_measurements`. The block's own comment states what
a firing means: *"A firing then means a POOL cannot [supply the mixture], which is a finding about
mathlib and not about us."* The honesty controls make the recording rule explicit: *"`xfail(strict=True)`
with a GAP id is the only way to record a known gap."*

Observed. `/data/scmd/data/assemble_v1/measurements.json` on node1 (19:27:10 UTC, the latest run)
carries **two** rows with `"verdict": "fail"`, not one:

| key | measured | target | verdict |
|---|---|---|---|
| `assemble.k_freq_maxdev` | 0.012705 | 0.0041 | **fail** |
| `assemble.tier_mix_maxdev` | **0.0562** | 0.0041 | **fail** |

The mechanism is in the row's own generated source string: realised
`{'random': 0.1003, 'retrieval_hard': 0.706, 'sibling': 0.1938}` against the nominal
`(0.10, 0.25, 0.65)`. `sibling` runs **0.0562 short** and the shortfall lands on `retrieval_hard`,
which runs **0.056 long** — conserved to the last digit, which is `_redistribute` doing exactly what
`scmd/data/distractors.py:54` says it does. This is the gate's designed-for case: the sibling pool
cannot supply a quarter of 64 slots, which is a fact about mathlib's module sizes.

`reports/gaps/S8b.json` carries five entries — GAP-M2-001, -003, -005, -010, -011 — and only
GAP-M2-011 is `open-red-at-S8b`. Its summary ends *"and S8b is RED on it"*, singular.
`plan/P3-dataset/objective.md:18` says *"RED on `k_freq_maxdev` (GAP-M2-011)"*, singular.
`plan/plan.md:72` and `CLAUDE.md` say only *"BUILT"*.

**The timing is the part worth stating precisely, because it changes what this is.** `801981b`
(20:00:41 +0100 = 19:00:41 UTC) diagnosed the mixture gate's *first* firing at 0.1304, fixed the
`--hard-k` cap that caused it, and said *"mixture re-runs at the derived depth"*. `7473e1b`
(20:17:01 +0100 = 19:17:01 UTC) opened GAP-M2-011 and said *"S8b will land RED on this row"*. Both
predate the re-run, so at write time the expectation that the mixture would come back inside the
bound was reasonable. The re-run finished at **19:27:10 UTC** with the mixture still failing — and
the three commits after it (`53e2c03`, `aea7cbc`, `8cfc561`, 19:57–20:38 UTC) updated `CLAUDE.md`,
the plan tree and this file **without** picking it up. This is a record that stopped one run short,
not a concealment; the fix is one ledger entry.

Why it matters. The first firing was ours (a cache depth we chose) and was correctly diagnosed as
ours. The second is the corpus, which is what `[S8b]` promoted this row from report-only to gated in
order to find. A gate that fires, finds the thing it was written to find, and is recorded nowhere is
the exact failure the `xfail`+GAP-id rule exists to prevent — and it is the second time in this
project's history that the mixture has been off (GAP-M2-005), which makes "the sibling pool is thin"
a claim P4's slot geometry should hear before it pins anything.

**Verify:**
```bash
ssh node1 'python3 -c "
import json
m=json.load(open(\"/data/scmd/data/assemble_v1/measurements.json\"))
print([(r[\"key\"], r[\"measured\"], r[\"target\"]) for r in m if r[\"verdict\"]==\"fail\"])
"' && python -c "
import json
print([(e['id'], e['state']) for e in json.load(open('reports/gaps/S8b.json'))])
"
```
**Close by:** a gap-ledger entry in `reports/gaps/S8b.json` for the realised-mixture miss, naming the
sibling pool as the mechanism and the 0.0562/0.056 conservation as its evidence; and
`plan/P3-dataset/objective.md` §S8b, `plan/plan.md`'s P3 row and `CLAUDE.md` saying **two** red rows
rather than one. If the row is instead judged to be measuring the wrong thing, that is `[S8b]`'s
own precedent for GAP-M2-011 — say so in advance and at P4's entry, not after the firing.

---

**Closed 2026-08-02 at `23c2f70` and `a96f2e5`, and the close is larger than the finding.**
**GAP-M2-012** is open in `reports/gaps/S8b.json` as `open-red-at-S8b`, so the ledger now names both
reds. Behind it is `tools/measure/sibling_supply.py` (209 lines, `[m]` node1) and
`tests/unit/test_measure_sibling_supply.py`, which measure the **ceiling** under every legal reading
of §7.1's *"same file / same namespace"* rather than asserting the pool is the cause: 0.203288 as
shipped, 0.222107 with the target's real module, 0.233219 with the two unioned, against a demand of
0.250196. **No rule clears the bound** — the widest leaves a floor of 0.016977, 4.1× the bar — and
the ceiling *falls with K* (0.223743 at K=8 to 0.194002 at K=64) because a mathlib file holds 15.7
cited premises while the tier wants ~15 of them at K=64. The bar did not move and the gated row was
not swapped for the passing one beside it.

The durable half is `test_a_failing_row_is_named_by_an_open_gap_in_that_stages_ledger`
(`tests/unit/test_data_assemble_measure.py:140`): **a failing measurement row with no OPEN entry in
its stage's gap ledger is a red suite.** Its docstring cites this finding by name. A red row stays
allowed — committing one is S7's discipline — and leaving one unnamed no longer is. `a96f2e5` also
fixes the path collision underneath: two stages write `$data_root/data/assemble_v1/` over two
different corpora and the artifact did not record which, so S8b's rows were being judged against
`[S8]`'s bounds; `detail["stage"]` now travels with the pass.

Inside the close is a defect measured and deliberately not fixed: `PremisePools.module_of` is keyed
by the premise universe, so a target no theorem cites — 108,165 of 192,836 — has no module entry and
*"same file"* silently degrades to *"same namespace"* for 56% of the corpus. Repairing it takes the
zero-eligible count 16,784 → 2,885 and the ceiling 0.203288 → 0.222107, is **non-monotone** (50,046
examples lose pool, 40,507 gain), and still does not clear 0.250196. Patching it in response to a
firing, for a gain that does not clear the gate, is the move WR-20 refuses — so it is scheduled at
P4's entry with GAP-M2-011. See *"Two reds, one decision surface"* below for what that decision has
to weigh, including a coupling to S7c that neither ledger currently records.

**Verify (re-run at close):**
```bash
python -c "
import json
print([(e['id'], e['state']) for e in json.load(open('reports/gaps/S8b.json'))])
" && grep -n "def test_a_failing_row_is_named_by_an_open_gap" tests/unit/test_data_assemble_measure.py
```

---

### WR-47
**corpus_v2's `[m]` figures are stated as established while `SCOREBOARD.md` has no S8b row and no report exists.** · MAJOR · S8b · **CLOSED** (`0c8fec6`, re-emitted `cadb1d6`)

> **Closed at the eighth edition, in full and on the harder branch.** `0c8fec6` emitted
> `reports/S8b-M2-dataset.{json,md}` from node1 with a **RED** computed status, and `cadb1d6`
> re-emitted it after the `PremisePools.build(drawable=…)` repair — evidence
> `ce7e67f7e3bb1cb2`, 1,128 passed / 0 failed / 115 not_run, tiers `unit,cpu,measure`.
> `SCOREBOARD.md` carries the row, `python tools/scoreboard.py verify` returns `ok S8b-M2-dataset.json
> [RED]`, and both red rows are named by OPEN ledger entries. The finding asked for the emission and
> the emission ran; it did not ask for a green, and a RED report is the artifact a failing stage
> should produce.
> **Verify:** `python tools/scoreboard.py verify | grep S8b; grep -c "S8b" reports/SCOREBOARD.md`

`plan/plan.md`'s authority table, written by this project about itself:

> | for | the authority is | never |
> |---|---|---|
> | whether a stage is green | `reports/SCOREBOARD.md` (computed) | a status word in `objective.md` |
> | a measured `[m]` figure | the committed `reports/<stage>-*.json` | a figure quoted in `caveats.md` |

Observed. `CLAUDE.md` states, as settled fact: *"`corpus_v2` is **192,836 examples** at `Lp = 80`,
`corpus_id 9831f3a0501bc66a`"*, *"sufficiency 1.0, zero leakage on all three splits, near-dup
0.002648, `novel_premises` 0.049998"*, the nine-column mixed-population `Lp` ladder, and
*"Encoder length went 2,176 → 4,224 → 5,248 tokens/example"*. `plan/plan.md:72` carries
*"**S8b BUILT** (`corpus_v2`, 192,836 examples at `Lp = 80`)"*. Every one of those figures lives in
`$data_root` on node1 and in prose, and nowhere else: `reports/SCOREBOARD.md` has **no S8b row**,
`git log --all --oneline -- 'reports/S8b*'` returns nothing on any branch, and node1's working tree
has no S8b report either. `tools/scoreboard.py verify` — the mechanism that re-derives every `.md`
from its `.json` and recomputes `evidence_id` — cannot see corpus_v2 at all.

I ran the full absence battery before writing this. `grep -rn "S8b" reports/SCOREBOARD.md` → no
match; `git log --all --grep="S8b report" -i` → empty; `grep -rn -i "S8b" CLAUDE.md whitepaper.md`
→ six hits, none saying the report is outstanding; `grep -rn -i "pending|not yet emitted" plan/`
→ four hits, all about §5.4's throughput figures. `plan/P3-dataset/objective.md` names
`reports/S8b-M2-dataset.md` in the future tense under "Gates", which is the closest thing to a
disclosure and does not say the emit was attempted and failed.

**The contrast inside the same file is what makes this a finding rather than a schedule note.**
`[S7c]` handles the identical situation explicitly, and correctly: *"Deliberately NOT in
`required_measurements` — no S7c report is emitted yet, so nothing computes a status against it; it
binds the commit that lands one."* `[S8b]` puts thirteen keys in `required_measurements` and says
nothing about the report. One stage tells the reader where its evidence stands; the other does not.

Why it matters. This is rule 9's third kind of gap — work that is very probably correct, recorded
where the evidence chain cannot see it. **P4 and P5 consume `corpus_v2`**, and `plan/plan.md` makes
S8b a hard dependency of both (*"A phase does not start before everything it depends on is `green`
on `SCOREBOARD.md`"*). On the authority the project chose for itself, S8b is not green, not RED, and
not INCOMPLETE — it has no state. A reader following the plan's own instruction to read
`SCOREBOARD.md` as *"the authoritative state of what is actually green"* would conclude S8b has not
started.

Reported as MAJOR under "an acceptance criterion is unmeasurable" rather than MINOR under "the
record is wrong", by the remedy test: closing it requires the emission to run and be committed, not
a sentence edited. It shares a root cause with **WR-45** and should close with it.

**Verify:**
```bash
grep -c "S8b" reports/SCOREBOARD.md; git log --all --oneline -- 'reports/S8b*'; ls reports/ | grep -i s8b; echo "ls-grep rc=$?"
```
**Close by:** `reports/S8b-M2-dataset.{json,md}` committed from node1 with its computed status, an
S8b row in `SCOREBOARD.md`, and `python tools/scoreboard.py verify` returning `ok` for it. Until
then, one sentence in `CLAUDE.md` and `plan/plan.md`'s P3 row saying the figures are `$data_root`
measurements awaiting emission — the treatment `[S7c]` already gives itself.

---

### WR-48
**`shard.n_examples`'s drop breakdown sums to 2,998 against its own stated 4,093.** · MINOR · S8b · **OPEN**

> **Re-verified unchanged at the eleventh edition, 2026-08-07.** The `Verify` command below runs
> verbatim on node1 today and returns the same source string and the same `itemised: 2998`. Nothing
> in the 32 commits since the tenth edition touched the row.

> **Re-derived at the eighth edition, and it got harder rather than staler.** The string is now in
> the **committed** report, not only in node1's artifact — `reports/S8b-M2-dataset.json`,
> `shard.n_examples`, verdict `pass`, byte-identical to the artifact text quoted below. The
> `Verify` command no longer needs node1:
> ```bash
> python -c "import json; print([r['source'] for r in json.load(open('reports/S8b-M2-dataset.json'))['measurements'] if r['key']=='shard.n_examples'][0]); print('itemised:', 26+139+1171+1662)"
> ```
> The position-impossible row two entries away states its own count as *"958 self-citing blocks + 137
> citing an own-module premise declared at or below them"* — 1,095 — so both halves of the
> reconciliation are in the same committed file and only the sum is missing.

`config/gates.toml` `[S8b.thresholds]` §3: *"`position_impossible_dep_count = 0` … Zero, exactly,
because a positional impossibility is not a rate: one such slot is one example whose `BASE` could
not be assembled in the scope the verifier uses."*

Observed. The `shard.n_examples` row in `/data/scmd/shards/corpus_v2/measurements.json` reads:

> emitted of 196929 parsed blocks [node1]. Dropped 4093: 26 over K_MAX, 139 with a premise that has
> no type record, 1171 over Ly, 1662 over Lt, 0 uncodable, 0 label errors

26 + 139 + 1171 + 1662 = **2,998**. The stated total is **4,093**, and 4,093 − 2,998 = **1,095** —
which is exactly this stage's own new position-impossible filter (958 self-citing blocks + 137
below-target cites, per the `shard.position_impossible_dep_count` row two lines away). The
arithmetic is right and the itemisation is one category short: the largest single new drop reason
S8b introduced, 27% of all drops, is invisible in the breakdown that exists to explain them.

The rest of the accounting is exact, and worth recording so nobody re-derives it: 160,654 + 34,839
recovered (no-type-record drops 34,978 → 139) − 1,014 newly over `Ly` (157 → 1,171) − 549 newly over
`Lt` (1,113 → 1,662) − 1,095 position-filtered + 1 (`K_MAX` 27 → 26) = **192,836**, to the unit.
`CLAUDE.md`'s gloss — *"corpus_v1's 160,654 plus the bank join's recovery, less the position
filter's 1,095"* — omits the ~1,563 blocks the longer recovered population pushed over `Ly`/`Lt`,
which is the second-largest term.

A smaller label slip rides along. `CLAUDE.md` attributes *"958 self-cites + 137 below-target cites"*
to **S7c**; `tests/fixtures/slot_closure.json` records S7c's own counts as
`self_dep_examples 958` and `misresolved_below_dep_examples` **135**, over its 134,184 eligible
targets. 137 is corpus_v2's count over 196,929 parsed blocks. `gates.toml` §3 and
`plan/P3-dataset/objective.md` both say 135 and both attribute it to S7c, correctly; only
`CLAUDE.md` pairs S7c's name with the corpus's number. Two populations, one label — WR-31's class.

> **Corrected at the thirteenth edition — the paragraph above is history.** The label slip it
> describes was repaired at `0110451` (2026-08-04): committed `CLAUDE.md` now reads *"958
> self-citing + **137** citing an own-module premise declared at or below the target (S7c measured
> the second at **135** over its 134,184 eligible targets; two populations … — WR-48)"* — exactly
> the disambiguation asked for. The generator fix and
> `test_the_drop_breakdown_sums_to_the_total_it_states` landed at `94cf373` (2026-08-02), whose own
> message records the caveat that keeps this finding open: *"the string is baked into node1's
> `shards/measurements.json`, so the corrected itemisation reaches the record only when `make
> shards` next runs."* The open remainder is the record refresh alone.

Why it matters. The drop ledger is how §7.2's data-ceiling argument is audited: every block not
emitted is a training example the corpus does not have, and GAP-M2-001's whole case was made by
counting them. A breakdown that silently omits a quarter of its own total is the kind of row a later
reader reconciles by assuming they misread it.

**Verify:**
```bash
PYTHONNOUSERSITE=1 /home/maxbrain/miniconda3/envs/scmd/bin/python -c "
import json
m=json.load(open('/data/scmd/shards/corpus_v2/measurements.json'))
print([r['source'] for r in m if r['key']=='shard.n_examples'][0])
print('itemised:', 26+139+1171+1662)"
```
```
emitted of 196929 parsed blocks [node1]. Dropped 4093: 26 over K_MAX, 139 with a premise that has no type record, 1171 over Ly, 1662 over Lt, 0 uncodable, 0 label errors
itemised: 2998
```
*(De-`ssh`ed at the seventeenth edition — [WR-124](#wr-124). The store and `$data_root` are LOCAL on
node1 and an `ssh` hop back to it fails there on publickey; the finding reproduces unchanged. Its corpus_v3
successor is [WR-122](#wr-122).)*
**Close by:** the `shard.n_examples` source string itemising the position-filtered blocks with the
others, so the listed reasons sum to the stated total; and `CLAUDE.md` either citing 135 to S7c or
citing 137 to the corpus_v2 build.

---

### WR-49
**`whitepaper.md` §5.2 still states `Lp = 64` / 4,224 tokens/example as current, after S8b resolved 80 / 5,248.** · MINOR · docs · **CLOSED** (`e6be251`)

> **Closed at the eighth edition.** `e6be251` gave §5.2 the row the finding asked for — *"Resolved
> at S8b for the pretraining corpus — `Lp = 80`, by a rule pre-registered before the curve was
> measured"*, with the mixed-population ladder and `corpus_v2`'s `corpus_id` — and it did the thing
> the finding did **not** ask for and that makes the close durable: the 8,320-token hypothesis-style
> geometry was *relocated* rather than deleted, to the verifier-facing premise surface it actually
> sizes, and the "three options and one owner" sentences now end *"it is not what the pretraining
> corpus is built on, and the row below is what pretraining resolved instead"*. No `[m]` figure was
> altered. **The §5.4 half of the same amendment discipline did not follow and is now
> [WR-53](#wr-53)** — §5.4's headlines still read "pending re-measurement at P4" after P4 measured
> them.
> **Verify:** `sed -n '640,650p' whitepaper.md; grep -n "^lp_resolved" config/gates.toml`

The amendment discipline (`CLAUDE.md`, "When editing `whitepaper.md`"): *"No `[m]` figure is ever
altered — new measurements are added as new rows with their own provenance"*, and v1.2 is
*"amended in stage by stage with the measurement that forces each"* (`whitepaper.md:17`).

Observed. `whitepaper.md:628`: *"Encoder length is therefore **128 + 64×64 = 4,224**
tokens/example, not 2,176: the dominant term doubles."* `:641-643`: *"Three options and one owner:
**accept 8,320**, **cut `K_MAX`** …, or **move the coverage gate**; the choice is S9's entry
criterion … and `Lp` stays not frozen until it is taken."* `:643-644`: *"The committed `corpus_v1` shard
was built at `Lp = 64` under the source-signature rendering and is rebuilt after this decision."*

S8b took that decision, by the rule `[S8b]` pre-registered rather than by an owner's judgement:
`lp_ladder = [64, 80, 96, 112, 128]`, `premise_under_lp_frac_min = 0.90`, measured 0.8994 at 64 and
0.9439 at 80, `lp_resolved = 80`. `corpus_v2` shipped with `"lp": 80` in its manifest and the
encoder at 128 + 64×80 = **5,248**. The whitepaper carries none of it: §5.2's current-state
sentences describe a shard that has been superseded, and its pending markers point at *S9's* entry
criterion for a decision S8b already made under a different rule.

Note what this is **not**. No `[m]` figure has been altered — the S6 and S7b measurements at
`Lp = 64` and `Lp = 128` are correct for the populations they name (SOURCE-only, and hypothesis-style
respectively), and S8b's is a third population (mixed SOURCE + bank, name charged at `NAME_LP = 8`).
The defect is that the section's *current-state* claims were never given the new row, so a reader
gets a superseded geometry with no marker on the line that carries it.

Why it matters. §5.4's throughput headlines — ms/step, epochs/day, peak VRAM, "100 epochs in 21.5 h"
— are all sized off encoder length, and P4 re-pins them against whatever §5.2 says the geometry is.
Same root cause as **WR-47**: the whitepaper is amended per stage as each measures, and S8b has no
emission to hang an amendment on.

**Verify:**
```bash
sed -n '628p;643,644p' whitepaper.md && grep -n "^lp_resolved" config/gates.toml && ssh node1 'python3 -c "
import json; print(json.load(open(\"/data/scmd/shards/corpus_v2/manifest.json\"))[\"geometry\"])
"'
```
**Close by:** §5.2 carrying an S8b row — the mixed-population ladder, `Lp = 80`, 5,248
tokens/example, `corpus_v2` — added beside the existing rows with its own `[m]`, and the "S9's entry
criterion" sentences restated against what the pre-registered ladder actually decided.

---

### WR-50
**`test_plan_tree.py` checks the tree's structure, not the numbers its documents restate — and the index row already disagrees with its own phase document.** · MINOR · process · **OPEN — narrowed**

> **The primary clause closed at `94cf373`; the finding is narrowed, not closed.** Two tests landed,
> in the two directions the commit message distinguishes:
> `test_no_plan_document_calls_a_stage_green_that_the_scoreboard_does_not` (the direction an
> executing agent acts on) and `test_a_phase_document_names_the_red_its_own_stage_landed_on`. The
> disagreement the finding named is gone — `plan/plan.md:72` now reads *"**S8b BUILT** … RED on
> **two** rows … `k_freq_maxdev` (GAP-M2-011) and `tier_mix_maxdev` (GAP-M2-012 …)"*, naming both.
> **What is not built is the second conjunct of the `Close by`:** *"any `[m]` figure it restates
> matches the committed report or artifact row it cites"*. Nothing in `test_plan_tree.py` reads a
> `reports/*.json` measurement, and the tree restates figures by design. [WR-53](#wr-53) is that
> hole with a live instance in it — `plan/P8-gate/gates.md` restates `111.8 ± 15%` beside a warning
> that it is stale, and the measurement that superseded it landed with no check between them. The
> two new tests read `SCOREBOARD.md`'s *status column* and `gates.toml`'s *block names*; neither
> opens a `reports/*.json` or reads a threshold **value**.
> **Verify:** `grep -n "^def test_" tests/unit/test_plan_tree.py; grep -n "reports\|gates.toml" tests/unit/test_plan_tree.py`

`plan/plan.md`'s own rule for the documents it indexes: *"Numbers appear in these documents anyway,
because a caveat with the number redacted is not a caveat. Every one is marked with where it came
from, and it is a **snapshot**: if it disagrees with the authority, the authority wins and the
document is stale — fix it in the same commit."* And `b4e0e49`'s title: *"the plan becomes a tree,
and the tree is checkable."*

Observed. `tests/unit/test_plan_tree.py` is 107 lines and carries three tests —
`test_every_phase_in_the_table_has_its_four_support_documents`,
`test_every_relative_link_in_the_plan_tree_resolves`,
`test_every_pre_registered_stage_is_claimed_by_exactly_one_phase`. All three passed at
`reports/_raw/2026-08-02T201636Z-hyperlolipop.json`. None of them reads `config/gates.toml`,
`reports/*.json` or `reports/gaps/*.json`, so nothing checks a restated number against the authority
the plan's own table names for it.

It has already drifted, inside the tree, in the direction that matters most:

- `plan/P3-dataset/objective.md:18` — *"**BUILT** (2026-08-02) … RED on `k_freq_maxdev`
  (GAP-M2-011)"*.
- `plan/plan.md:72`, the index row the same tree tells an executing agent to read **first** —
  *"**S8b BUILT** (`corpus_v2`, 192,836 examples at `Lp = 80`)"*, with no mention of the red.

So the two documents disagree about whether the stage is red, and the one that mentions it is the
one the plan's own instructions rank second. (Both are in any case one row short — see
**WR-46**.)

Why it matters. This is precisely the failure `tests/unit/test_reports_gap_prose.py` was built for
after WR-40, one document class over: gap prose that restates a measurement is now checked against
the rows beside it, and a half-updated series is a red test rather than a paragraph. The plan tree
restates gate thresholds, `[m]` figures and gap states by design, is explicitly declared auditable
(*"A phase document is a claim about what the work should be, and it is as auditable as the work"*),
and has none of that machinery. The mechanism exists; it has not been pointed here.

**Verify:**
```bash
grep -n "^def test_" tests/unit/test_plan_tree.py; sed -n '18p' plan/P3-dataset/objective.md; sed -n '72p' plan/plan.md | grep -o "S8b BUILT[^;]*"
```
**Close by:** a test in the shape of `test_reports_gap_prose.py` — a phase document's stage-state
line agrees with `reports/SCOREBOARD.md` (or says "no report emitted"), and any `[m]` figure it
restates matches the committed report or artifact row it cites. Cheapest first cut: assert that the
`plan.md` index row and the phase `objective.md` agree on each stage's state string.

---

### WR-51
**The R4 gate holds weight decay equal across arms, and that single choice is measured elsewhere to invert the AR-vs-diffusion verdict — the gate as pre-registered cannot return an interpretable answer.** · MAJOR · design · **OPEN** — narrowed at the tenth edition: the power half landed at `0110451`

> **Narrowed 2026-08-04.** The `Close by` below names a *"cheapest first cut that closes nothing but
> surfaces everything: a report-only `gate.mde_pp` row"*, and that cut has landed —
> `config/gates.toml:2030-2036` carries `gate_mde_pp_report_only = true` with
> `gate_mde_pp_alpha = 0.01` (the same alpha as `mcnemar_p_max`, so the two describe one test),
> `gate_mde_pp_power = 0.80`, and two report-only companions (`gate_discordant_frac_report_only`,
> `gate_pass1_ci_report_only`) so the MDE is readable rather than a bare number. The block states the
> mechanism this finding turns on — McNemar's power lives entirely in the discordant cell, so the
> better §9 matches the arms the less power the test has — and pins it with no measurement of either
> arm in hand, which is what makes it a pre-registration.
> **What has not moved, and is why this stays OPEN:** `[S17]` still holds one shared `wd` across the
> two arms with no per-arm regularisation or epoch-count selection, and `n_seeds_min` is explicitly
> *"NOT PINNED HERE, DELIBERATELY"* (`:2038`) because two pre-registration documents disagree (2 per
> arm in `doc/techreport/sections/07-gaps.tex` F-3, ≥3 in `plan/P8-gate/caveats.md`) at a real
> per-seed cost. Declining to settle a maintainer's budget question by typing is the right call; the
> finding stands because the arms are still not separately tuned and the run is still one seed each.

`config/gates.toml` `[S17]` pre-registers a paired comparison at `pass1_gap_pp_min = 2.0` and
`n_theorems_min = 1000`, and `plan/P8-gate/gates.md` states the project's own standard for it:
*"a gate that can only say pass/fail cannot express 'passed, against a test we know is weak'."*
`xue2025anyorder` is already cited for the principle that an AR/MDM comparison is *architecturally*
confounded unless the arms match, and `ScmdConfig.causal` is deliberately the only structural
difference between them.

Observed (Tier G, 2026-08-03). `xu2026dataconstrained` runs this comparison directly at 257M and
reports, verbatim: *"With wd = 0.1, we reproduce the finding that dLLM (3.60) outperforms
multi-epoch AR (3.88). Large weight decay dramatically improves both: it reduces AR loss to 3.42
and, when ported to dLLM, reduces dLLM loss to 3.48."* **The winner changes on the one
hyperparameter §8.1 fixes identically for both arms.** `gao2025whatmakes` and
`kim2026infinitecompute` (optimal wd 0.8–3.2, optimal epochs 8–16) corroborate independently, and
`zhang2025redllm` shows parameter- vs compute-matching inverting an encoder-decoder verdict by the
same mechanism.

Three further gaps in the same clause, each sourced in `plan/P8-gate/caveats.md` §§12–15:

- **No power calculation.** `pass1_gap_pp_min` is 2.0 pp; `miller2024errorbars` puts ~500–1,000
  targets behind a **5** pp gap at 80% power, so `n_theorems_min = 1000` is likely underpowered for
  the threshold actually asserted. `card2020power`: McNemar's power lives in the **discordant**
  cell — so the project's matching discipline and its statistical power pull against each other.
- **No seed budget.** `wang2026blockwise` (4M–134M, from scratch, 8 seeds) reports "frequent
  optimization failures"; the gate reads single runs.
- **One checkpoint on a curve that inverts.** `ni2025superdata`'s crossover arrives later for
  smaller models; SCMD at 47M is ~21× below any measured point.

Why it matters. Every other honesty control in P8 — R1 evaluated first, pairing, `inconclusive` as
a first-class verdict, `repair_rounds_headline = 0`, the `du2026a3` caveat riding inside
`do_not_proceed_if` — exists to stop a result reshaping the criterion that judges it. This is the
same failure one level up: the *criterion itself* embeds an untested hyperparameter choice that the
literature measures as decisive. A gate that fires either way depending on `wd` is not a kill gate.
And the failure is asymmetric in the dangerous direction: a **pass** authorises the 2.4-day main run,
and Type-M error means a barely-significant pass overstates its own effect.

> **Narrowed at the ninth edition — the power calculation exists now, and it is worse than this
> finding estimated.** `b63d8ce`'s reference pass computed McNemar's minimum detectable effect over
> `gates.toml`'s own constants and logged it in `references/DISCREPANCIES.md` under *"Two
> derived-prose defects are logged, not yet applied"*: at `n_theorems_min = 1000` and
> `mcnemar_p_max = 0.01`, the MDE at 80% power is **3.42 pp at discordance ψ=0.10 and 4.83 pp at
> ψ=0.20**, so the achieved power *at the gate's own 2 pp floor* is **28% and 12%**. The two clauses
> are jointly satisfiable only for ψ ≤ 3.4%, and 80% power at 2 pp needs **n ≈ 2,900–5,800**. The
> row then declines to move the threshold — *"choosing n or the effect floor after seeing this
> arithmetic is the move WR-20 refuses unless the reasoning is committed with it"* — and names the
> cheap next step: *"Measure ψ at the 20-epoch smoke first — it is the only unknown."* That is the
> right call, and it settles this finding's second bullet **as arithmetic**. It does not close the
> finding: the number is prose-only, in `DISCREPANCIES.md`, and reaches neither `[S17]` nor
> `SCOREBOARD.md` — rule 9's third kind of gap. The weight-decay bullet and the seed budget are
> untouched.
> **Verify (ninth edition):** `grep -n "3.42 pp\|4.83 pp\|2,900" references/DISCREPANCIES.md`

**Verify:**
```bash
pdftotext -q references/pdf/2606.06888.pdf - | grep -n "3.60\|3.42\|3.48"
sed -n '/^\[S17\]/,/^\[S18\]/p' config/gates.toml | grep -n "pass1_gap_pp_min\|n_theorems_min\|n_samples"
grep -n "wd 0.1\|weight decay" plan/P8-gate/caveats.md | head
```
**Close by:** `[S17]` gaining (a) a per-arm regularisation and epoch-count selection, pre-registered
with `declared_at` before either run finishes, rather than a single shared `wd`; (b) a
`mde_pp_max` threshold derived from `n_theorems_min` × `n_samples` and asserted ≤ `pass1_gap_pp_min`;
and (c) a `n_seeds_min`. Cheapest first cut that closes nothing but surfaces everything: a
report-only `gate.mde_pp` row, so the first S16 emission prints the number the gate is currently
silent about.

---

### WR-52
**`make report-S9` is refused before pytest starts — the recipe passes no `--gaps` while `reports/gaps/S9.json` exists.** · MAJOR · S9 · **CLOSED** (`d672d4b`)

> **Closed at the ninth edition, and closed on the finding's own diagnosis.** `d672d4b` quotes the
> refusal string verbatim — *"`--gaps (none)` differs from the committed ledger
> `reports/gaps/S9.json`"* — reads it the way the finding does (*"That refusal is the propagation
> rule working exactly as WR-39 built it"*), and adds `GAPS=reports/gaps/S9.json` to **both** M3
> targets, `report-S9` and `report-S10`, since M3's two stages share one ledger. S9 then emitted
> from node1 at `d69dc30`, RED on one row, evidence `5e8ff0e1f2342d8b`. The generalisation the
> `Close by` asked for — a fourth test asserting that every `report-S<n>` with a
> `reports/gaps/S<n>.json` passes it — was **not** built, and that residual is folded into
> [WR-56](#wr-56) rather than kept open here: both are the same request, that a guard which fired
> once become a rule.
> **Verify:** `grep -A 4 "^report-S9:" Makefile; grep -A 4 "^report-S10:" Makefile`

`plan/P4-model/objective.md` §S9 makes the emission the stage's deliverable, and `[S9]` declares ten
`required_measurements` and four `required_tiers`. `CLAUDE.md`, "Working rules that are enforced":
*"**Reports are generated, never written.** `make report STAGE=S1 MODULE=M1` runs the suite itself."*
The route to a report is the recipe; there is no other.

Observed. `tools/scoreboard.py:732-738` refuses an emission whose `--gaps` differs from the committed
ledger — WR-39's guard, and correct:

```python
gaps: list[dict[str, Any]] = []
if args.gaps:
    gaps = json.loads(Path(args.gaps).read_text(encoding="utf-8"))
ledger = REPORTS / "gaps" / f"{args.stage}.json"
if ledger.exists() and gaps != json.loads(ledger.read_text(encoding="utf-8")):
    raise SystemExit(f"refusing to emit {args.stage}: ...")
```

`Makefile:245-247`'s `report-S9` passes `STAGE`, `MODULE`, `TIERS` and `MEASUREMENTS` and **no
`GAPS`**, while `reports/gaps/S9.json` holds four entries. So `gaps == []`, the ledger is non-empty,
and the recipe exits before the suite runs. Running it verbatim returns the refusal, quoted below.
The three recipes written in the same hour — `report-S11`, `report-S12`, `report-S15` — all pass
`GAPS=reports/gaps/S<n>.json`, as does `report-S8b`; `report-S9` and `report-S10` do not, and only S9
has a ledger for the guard to trip on.

**What makes this the WR-45 class rather than a typo.** `23c2f70` closed WR-45 by making the rule
*structural*: `tests/unit/test_makefile_report_recipes.py` asserts that a report recipe only merges
and emits, with its exemptions enumerated. Its three tests are
`test_the_makefile_still_has_report_recipes`, `test_a_report_recipe_only_merges_and_emits` and
`test_the_exempt_recipes_still_exist_and_still_chain_a_pass` — none reads the argument list for
`GAPS`, so the property "a stage with a committed ledger passes it to its own emitter" is checked
nowhere. The test written to stop a report becoming unreachable does not cover the second way a
report becomes unreachable, which arrived nine hours later.

Why it matters. S9's report is the artifact `plan/plan.md` makes P5's precondition, and it is the
only place the four re-pinned throughput numbers, GAP-M3-002's vanished fp32 margin and GAP-M3-003's
RED row become committed evidence rather than a ledger. It is also the stage where a refusal is
least likely to be noticed: `make report-S9` needs node1's `gpu24` tier, so the operator who finally
runs it will be on the host where a two-second failure looks like a configuration problem.

Filed MAJOR by the remedy test — closing it changes the Makefile and a test, not a sentence.

**Verify:**
```bash
grep -A 3 "^report-S9:" Makefile
python tools/scoreboard.py emit --stage S9 --module M3 --tiers unit,cpu
```
Output at `eee5a03`:
```
report-S9: ## S9's evidence chain: the suite and the report. Run `make s9-measure` first
	$(MAKE) report STAGE=S9 MODULE=M3 TIERS=unit,cpu,gpu,gpu24 \
	  MEASUREMENTS=$$($(PY) -m scmd.model.cli data-path --file measurements.json)
refusing to emit S9: --gaps (none) differs from the committed ledger reports/gaps/S9.json. The ledger is the source — edit it first if the gaps moved, then pass --gaps reports/gaps/S9.json.
```
**Close by:** `GAPS=reports/gaps/S9.json` on `report-S9`, and a fourth test in
`test_makefile_report_recipes.py` asserting that every `report-S<n>` whose `reports/gaps/S<n>.json`
exists passes it — which is a property of the pair, so it also covers the next stage to grow a
ledger. `report-S10` and `report-S13` need no `GAPS` today and would be covered correctly by the
same rule, since neither has a ledger file.

---

### WR-53
**P4's re-pin was pre-registered for `[S16]` and `[S18]` as well, and landed only in `[S9]`: `epochs_per_day = 111.8` still gates the smoke run against a measured 41.9.** · MAJOR · S9 → S16/S18 · **CLOSED (2026-08-03)**

> **Closed by the re-pin the three plan documents ordered.** `[S16]` and `[S18]` now carry DEVIATION
> blocks in `[S9]`'s shape — old and new visible, the measurement cited, the pre-registration quoted
> from `plan/P8-gate/gates.md` and `plan/P9-main/gates.md`, and the falsifiability test stated
> (`[S18].peak_vram_gb_max` **passed** at 15.2 and is re-pinned anyway, which is `[S9]`'s
> `main_peak_vram_gb` precedent). **42.0 ± 15% / 24.141** and **16.2 ± 10% / 14.863**.
> Both stop clauses moved with their pins — "before spending 21.5 h" → 2.38 days, "the 2.4-day
> spend" → 6.2 days — because a re-pin that leaves a `do_not_proceed_if` quoting a stale number is
> half a fix.
>
> **Four things the close turned up that the finding did not name.** (1) `[S16]`/`[S18]`'s
> `epochs_per_day` is asserted against `schemas.py`'s frozen `MEASURED` by
> `test_gate_thresholds_reference_the_measured_values`, so editing the gate alone goes red; six
> `_p4` companion rows were added in the `_s4`/`_s5` shape and the test re-pointed, and it now also
> asserts the +10% VRAM rule — which immediately found that `[S9]`'s `main_peak_vram_gb_max` was
> derived from 13.509 where the committed row is 13.51160. `[S18]` uses the committed row (14.863)
> and `[S9]`'s pin is left as written, with the 0.003 GB explained in the block. (2) **main-150M was
> measured at micro-batch 8** — `throughput()` takes the largest of `(32,16,8,4,2,1)` that fits, and
> 16 OOM'd — so its VRAM row *falls* while the model stays the same size, and `configs/main150m.toml`
> specifies a micro-batch that does not run. (3) `[S16]`'s VRAM pin had a trap: the run is
> configured at micro-16, whose projection is 12.595, **below** the standing 12.9 — carrying the old
> pin would have passed by coincidence. The gated bound is the only `[m]` (micro-32) and the
> projection rides beside it report-only until GAP-M5-006 measures it. (4) §5.4's `stretch` tier was
> **not** re-measured by P4, so it is marked still-pending rather than scaled.
>
> §5.4 gained a second table rather than an edit; §2.3's "VRAM — not binding" is **refuted**; §7.2's
> presentation arithmetic is re-derived at 192,836 × 5,632 with the recovered FLOP constant stated
> as recovered; §8.1/§8.2 carry companion rows and the pilot/main collision note; §10 and §11 are
> re-totalled at 114.4 GPU-hours with the P2 arms serial. No `[m]` figure was altered.

`plan/P8-gate/gates.md:17`, committed at `HEAD`, is an instruction and not an observation:

> | `epochs_per_day` ± `epochs_per_day_tol_frac` | 111.8 ± 15% — **⚠ measured at `Lp = 32`; re-pin against P4** |

`plan/P8-gate/objective.md:20` repeats it — *"111.8 epochs/day ± 15% (re-pinned against P4's
re-measurement …)"* — and `plan/P8-gate/caveats.md:109` a third time: *"111.8 epochs/day and the VRAM
cap both predate S6's `Lp` move. **Re-pin against P4's …**"*. `whitepaper.md:665` orders the same
thing from the other side: *"the '100 epochs in 21.5 h' headline are re-pinned against this geometry
at P4 on node1"*.

Observed. P4 re-measured on node1 at `25685bf` (2026-08-03) and the `[S9]` DEVIATION block records
the result and its three consequences — pilot **341.916 ms/step**, **21.946 GB**, **41.9 epochs/day**,
*"100 epochs is **2.39 days** and not §5.4's 21.5 hours"*; main **221.936 ms**, **13.509 GB**,
**16.2 epochs/day**. The block's own justification for re-pinning is general, not `[S9]`-specific:
*"a pin describing a geometry that no longer exists is stale whichever side of it the new
measurement lands on"*. Four lines of `config/gates.toml` were not visited by it:

| line | key | pinned | P4 measured | verdict if run |
|---|---|---|---|---|
| 1600 | `[S16].epochs_per_day` (± 15%) | **111.8** | 41.9 (pilot) | **fails by 2.7×** |
| 1602 | `[S16].peak_vram_gb_max` | 12.9 | 21.946 at micro-32 · 11.45 projected at micro-16 | depends on a split decided in GAP-M5-006 |
| 1658 | `[S18].epochs_per_day` (± 10%) | **41.9** | 16.2 (main) | **fails by 2.6×** |
| 1660 | `[S18].peak_vram_gb_max` | 15.2 | 13.509 | passes |

`[S16]`'s two are the ones that bite: `run.epochs_per_day` and `run.peak_vram_gb` are both in
`[S16].required_measurements`, so the 20-epoch smoke run — the stage whose whole purpose is to catch
a problem *"before spending 21.5 h"* — is pre-registered to land RED on a row whose correct value has
been on disk since `25685bf`.

**The whitepaper half carries a trap.** `whitepaper.md:1307` still reads `| | wall-clock | **2.39
days** | 41.9 epochs/day **[m]** |` for **main-150M**, and `:1315` still gives the pilot *"111.8
epochs/day, 100 epochs in 21.5 hours"*. After P4, `2.39 days` and `41.9 epochs/day` are the
**pilot's** numbers and main's are `6.2 days` / `16.2` — the same two figures, moved down one tier.
Lines 630, 718 and 1201 still say the headlines are *"pending re-measurement at P4"*, which they no
longer are. (The line numbers moved at `b63d8ce`, which grew Appendix B by 260 lines; the sentences
did not.) This is WR-48's failure mode with higher stakes: a reader reconciles by assuming they
misread the tier.

Why it matters. This is not "a document is stale". `[S16]`'s `do_not_proceed_if` is the last cheap
checkpoint before the multi-day spend, and a gate pre-registered against a superseded geometry
produces exactly one of two bad outcomes — a RED that gets waived because everyone knows why it
fired, which is `do_not_proceed_if` becoming advisory; or a re-pin taken *after* the run, which is
WR-20's move with a three-day gap to hide in. The whole value of `plan/P8-gate/gates.md`'s ⚠ marker
is that it is discharged **before** the measurement is read, and P4 is where that was scheduled.

**Verify:**
```bash
grep -n "^epochs_per_day = \|^peak_vram_gb_max = \|^pilot_step_ms\|^main_step_ms\|^pilot_peak_vram_gb_max\|^main_peak_vram_gb_max" config/gates.toml
grep -n "111.8" plan/P8-gate/gates.md plan/P8-gate/objective.md plan/P8-gate/caveats.md
grep -n "21.5 h\|2.39 day\|pending re-measurement\|PENDING" whitepaper.md | head -12
```
**Close by:** `[S16]` and `[S18]` re-pinned in the same DEVIATION shape `[S9]` already uses — old and
new values both visible, the measurement cited, `SCOREBOARD.md`'s `dev` column counting it — or, if
the maintainer prefers to carry them, a ledger entry saying so in the terms GAP-M5-001 uses for
`steps_per_epoch` (*"the pre-registered pair is the record of what was predicted"*). Either is
defensible; silence is not, because the same plan documents ordered the re-pin three times. And
§5.4's table gaining the P4 row, with the pilot/main collision called out on the line that carries
it.

---

### WR-54
**The `[S9]` DEVIATION block calls `pilot_peak_vram_gb_max = 24.141` "a bound the card cannot reach"; under the row's own unit the card is 25.281 GB and the gate is live.** · MINOR · S9 · **CLOSED (2026-08-03)**

> **Closed as the finding asked** — the parenthetical is restated against the measured capacity, in
> `[S9]` and again in `[S16]`'s new block, both stating the decimal-GB convention explicitly and
> both saying the gate **can** fire. §2.3 and §5.4 carry the same figure, so a reader meeting 24.141
> anywhere now meets 25.281 beside it. The decision to write the pin as the +10% rule gives it is
> unchanged, which is what the finding said was right.

`config/gates.toml` `[S9.thresholds]`, the DEVIATION block, consequence 2:

> **§2.3's "VRAM — not binding" is FALSE at this geometry.** The pilot peaks at 21.95 GB of node1's
> 24, so the +10% rule that produced the other pins yields 24.141 — **a bound the card cannot
> reach**. It is written here anyway, exactly as the rule gives it, because a pin that is quietly
> tightened to the hardware limit hides that the headroom is gone.

Observed. The row is measured by `scmd/model/cli.py:368`, `peak = torch.cuda.max_memory_allocated() /
1e9` — **decimal GB**, the same convention as `vram_gb` at `:102`. Under that convention node1's card
is not 24: `torch.cuda.get_device_properties(0).total_memory` is **25,280,839,680 bytes = 25.281 GB**
(23.545 GiB). So the pin sits **1.14 GB below** the device's own reported capacity, and an allocation
of 24.141 GB — 22.48 GiB, leaving ~1.06 GiB for the CUDA context and the allocator's
reserved-but-unallocated headroom — is tight rather than impossible. The gate can fire.

The claim is true in GiB (24.141 GiB > 23.545 GiB) and false in the unit the row is measured and
written in. That is the only defect here: the *decision* to write the pin as the rule gives it is
right, the three consequences drawn from the measurement are right, and the arithmetic behind
consequence 3 does not depend on the slip — `2 × 21.946 = 43.9 GB` against 25.281 exceeds the card
under any convention, so the two R4 arms genuinely cannot co-reside.

Why it matters. The sentence instructs the next reader that a live gate is vacuous, and vacuous gates
are the thing this file has spent four editions on (WR-27's two split-fraction rows, WR-20's
non-strict direction gates). If a future pilot run at micro-32 comes back at 24.5 GB, the row fires
and the block says it can't — so it reads as an instrument fault rather than as the card being full.
Filed MINOR by the remedy test: closing it changes one parenthetical, not the pin.

**Verify:**
```bash
grep -n "pilot_peak_vram_gb_max\|cannot reach" config/gates.toml
grep -n "max_memory_allocated\|total_memory" scmd/model/cli.py
ssh node1 'source ~/miniconda3/etc/profile.d/conda.sh && conda activate scmd && PYTHONNOUSERSITE=1 python -c "
import torch; p=torch.cuda.get_device_properties(0)
print(p.name, \"total_memory bytes\", p.total_memory, \"=> GB(1e9)\", round(p.total_memory/1e9,3), \"=> GiB\", round(p.total_memory/2**30,3))"'
```
Output at `eee5a03`: `NVIDIA GeForce RTX 4090 total_memory bytes 25280839680 => GB(1e9) 25.281 => GiB 23.545`.
**Close by:** the parenthetical restated against the measured capacity — "24.141 GB against the
card's 25.281 GB, i.e. ~1.1 GB of allocator headroom" — or the block adopting GiB explicitly and the
measurement changing with it. Either makes the row's falsifiability match what the block says about
it.

---

### WR-55
**The P4 entry criterion "re-measure tokenizer fertility and `<unk>` over the real `corpus_v2` premise surface" is stated in two plan documents and executed nowhere.** · MINOR · S9 · **CLOSED** (`0110451`)

> **Closed 2026-08-04 by the tenth edition, on the second branch of the `Close by` below.** Both
> documents now strike the criterion through and record that it was *discharged, not met* —
> `plan/P4-model/objective.md:41-65` and `plan/P2-tokenizer/objective.md:91-98`. The `<unk>` half is
> answered exactly and on the real surface: **0 in 21,240,825 tokens** over `corpus_v2`'s own
> `premise`/`proof`/`target` arrays, and structurally so, because `NamePool.build` rejects a
> candidate name over `max_name_tokens`. The fertility half is recorded as subsumed by `[S8b]`'s
> `lp_ladder`, which measured the quantity fertility would have been a proxy for, on the mixed
> population, against a rule pre-registered before the numbers existed. And the residue is named
> rather than implied: no chars/token figure exists for the rendered-premise distribution, so S4's
> **3.8206** describes source text only and must not be quoted as if it described corpus_v2. That
> last sentence is what makes this a close rather than a quiet drop.

`plan/P4-model/objective.md:41`, under **Entry criterion — re-pin §5.4 at the `Lp` S8b resolved**:

> - **Re-measure tokenizer fertility and `<unk>` over the real `corpus_v2` premise surface.** S4's
>   guarantees were measured on mathlib *source* text; **randomised names** (now in the pretraining
>   corpus, per S8b) and any joined pp_type renderings are a different distribution.

`plan/P2-tokenizer/objective.md:91` records the same obligation from the owning phase's side —
*"**P4/S9 entry criterion** — tokenizer fertility and `<unk>` are re-measured over the **rendered**
…"* — and `plan/P2-tokenizer/caveats.md:103` makes it a do/don't row: *"Re-measure fertility when the
*distribution* changes (rendered premises ≠ source text) | Carry an S4 figure into a stage that
encodes something else"*.

Observed. The full absence battery returns nothing outside those plan documents:
`grep -rn -i "fertility" scmd/ tests/ tools/ config/ reports/ CLAUDE.md whitepaper.md` → no match;
`git log --all --grep="fertility" -i` → empty; no `<unk>` row exists in `[S8b]` or `[S9]`'s
`required_measurements`; `grep -rn "unk\|UNK" scmd/data/` finds only unrelated `unknown ablation` /
`unknown tactic` strings. The entry criterion was neither executed nor disclosed as skipped, in a
commit (`10c8393`) whose message otherwise walks the entry work item by item.

**What this audit measured, so that the finding is a record defect rather than an open risk.** The
`<unk>` half is the one that could have been silent and expensive, so it was taken directly off the
frozen shard on node1 — `UNK_ID = 7` (`scmd/common/schemas.py:150`), counted over every token in all
three arrays:

| array | tokens | `<unk>` |
|---|---|---|
| `premise.u16` | 10,046,071 | **0** |
| `proof.u16` | 4,934,147 | **0** |
| `target.u16` | 6,260,607 | **0** |

So `corpus_v2` is clean, and the mechanism is structural rather than lucky: `NamePool.build`
(`scmd/data/names.py`) *rejects* any candidate name whose encoding exceeds `max_name_tokens` and
reports `name_lp = max(len(t))`, so the `NAME_LP = 8` budget that the S8b `Lp` ladder was measured
against is enforced at generation time and cannot be exceeded by a draw. The fertility half is
also mostly subsumed: `[S8b]`'s `premise.under_lp_frac` measured the mixed SOURCE + bank population
directly, which is the decision fertility feeds.

Why it matters. Narrowly — this is a criterion that was quietly not executed, and the reason it is
worth a finding rather than a shrug is that `plan/P2-tokenizer/caveats.md` lists the *exact* failure
("carry an S4 figure into a stage that encodes something else") as a hazard it had already paid to
learn. A criterion that two documents ask for, that a stage silently skips, and that nobody notices
is the same failure one level up.

**Verify:**
```bash
grep -rn -i "fertility" scmd/ tests/ tools/ config/ reports/ CLAUDE.md whitepaper.md; echo "(no output above = absent)"
grep -n "fertility" plan/P2-tokenizer/objective.md plan/P4-model/objective.md
ssh node1 'cd /data/scmd/shards/corpus_v2 && python3 -c "
import numpy as np, json
print(json.dumps({n: [int(a.size), int((a==7).sum())] for n in [\"premise\",\"proof\",\"target\"] for a in [np.fromfile(n+\".u16\",dtype=np.uint16)]}))"'
```
**Close by:** either a `tok.corpus_v2_chars_per_token` / `tok.corpus_v2_unk_count` pair in
`[S9.thresholds]` as report-only rows measured by `s9-measure` — cheap, since the shard is already
token ids and the count above is a one-liner — or the two plan documents recording that the
criterion was discharged by `premise.under_lp_frac` plus `NamePool`'s construction-time bound, with
the `<unk>` count stated. The second is honest and costs a paragraph; what is not acceptable is the
criterion continuing to stand unexecuted while P5 and P6 are built on top of it.

---

### WR-56
**WR-46's structural guard is scoped to one measurement artifact; six stages now ship passes it cannot see.** · MINOR · process · **OPEN**

`a96f2e5`'s commit message states the rule it was making structural:

> The second test is WR-46 made structural. … So: **every failing row must be named by an OPEN entry
> in that stage's gap ledger, or the suite goes red.** It would have caught the omission on the day
> it happened.

Observed. The test is
`tests/unit/test_data_assemble_measure.py:147::test_a_failing_row_is_named_by_an_open_gap_in_that_stages_ledger`,
and its second line fixes its reach: `p = measure_dir("assemble", host_cfg.data_root) /
"measurements.json"`. It reads the **assemble** artifact and no other. Its internals are right — it
asserts the ledger file exists before reading it, and matches on the short key so a ledger naming
only the gate key fails (which is what `b84b740` fixed the day it landed) — but "that stage's" is
resolved from the assemble artifact's own `detail["stage"]`, so the rule is enforced for S8/S8b and
for nothing else.

Since then six stages have shipped measurement passes with the same row shape: `s9-measure`,
`s10-measure`, `s11-measure`, `s12-measure`, `s13-measure`, `s15-measure`. One of them has a failing
row today — node1's `/data/scmd/data/s9_v1/measurements.json` carries 21 rows, of which
`model.main_bf16_argmax_agree 0.99546875 vs 1.0` is `verdict: fail`. It **is** named by an OPEN entry
(`GAP-M3-003`, `open-red-at-S9`, whose summary quotes `bf16_argmax_agree_min = 1.0` and the measured
0.995469). So the property holds — by the working thread's own discipline, which is exactly what the
test was written to stop relying on.

Why it matters. The guard's value is that it fires *on the day*, on a host the author is not
watching. Six of the seven artifacts it should cover are outside it, and the seventh is the one that
already had an audit finding attached. This is not a criticism of the closure: WR-46 was closed on
the artifact it was about. It is the generalisation that the next stage will need, and it is cheapest
now, while the six passes all still write the same `{key, measured, target, tol, source, verdict}`
row.

**Verify:**
```bash
grep -rn "def test_a_failing_row_is_named_by_an_open_gap" -A 20 tests/ | grep -n "measure_dir\|ledger\|failing"
ssh node1 'python3 -c "
import json
rows=json.load(open(\"/data/scmd/data/s9_v1/measurements.json\"))
print(\"rows\", len(rows))
for r in rows:
    if r.get(\"verdict\")==\"fail\": print(\"  FAIL\", r[\"key\"], r[\"measured\"], \"vs\", r[\"target\"])"'
python -c "import json; print([g['id'] for g in json.load(open('reports/gaps/S9.json')) if 'bf16_argmax_agree' in g['summary']])"
```
**Close by:** the assertion lifted into a shared helper that every `*_measure.py` suite calls with
its own stage and artifact path — or, cheaper and equivalent, a single test that walks
`$data_root/data/*/measurements.json`, reads each artifact's `stage`, and applies the same rule. The
per-artifact version is worth keeping as well, since it runs where the pass runs.

---

### WR-57
**Six stages are committed with no `SCOREBOARD.md` row, and the plan's phase-start rule reads `green`.** · MINOR · process · **CLOSED 2026-08-03**

> **CLOSED — both halves, at `2f8b122` / `159d13b` / this commit.** The last two emissions landed:
> **S13 green `9344630aac701f19`** (`unit, cpu`; 933.7 ms on a 3M-row store against a 5,000 ms bound,
> byte-stable) and **S10 green `76cc4ac9e416d7a0`** (`unit, cpu, lean, gpu` on node1; 2003 passed, 3
> xfailed-strict). `SCOREBOARD.md` now carries a row for **every stage the project has built** —
> nineteen of them — so the instrument `plan/plan.md` names as authoritative no longer omits 22
> commits' worth of work.
>
> The blocker on S13 was exactly what `e06fa4c` said it was, and it dissolved on its own: *"`make
> report` runs the whole suite, and the tree is currently red on `test_refs_library.py` against a
> CONCURRENT session's uncommitted references work"*. That session merged at `b63d8ce` and the
> ninth edition's own pass at `7c9276f`; the emission then cost nothing but running it. Worth
> keeping as the mechanism rather than the anecdote: **an unrelated session's uncommitted files can
> block an unrelated stage's report**, because `make report` runs the whole suite by design and
> that design is what makes a report unfakeable.
>
> **S10's four rows reproduced bit for bit on both hosts** — 0.001041 / 1 / 0.003633 / 1 — so the
> stage's gate is host-independent, which the gate never asked for and which is worth having on the
> record given how much of this project's evidence is node1-only. (The laptop's own emission never
> finished: it rebooted thermally mid-suite. All computation moved to node1 by the maintainer's
> instruction on the same day.)
>
> **The second half — the reconciliation — is now written**, which was the part that could cost
> someone a day. `plan/plan.md`'s phase section states the rule Track A actually ran under: a RED
> dependency does not stop a phase provided (1) no `do_not_proceed_if` fired, and (2) every red row
> is named and routed forward to a phase that will decide it, in a document rather than in a commit
> message. Both conditions are shown for the two real cases (P4 on a RED S8b, P5 on a RED S9). And
> the distinction the finding asked for is drawn in the same breath: **a fired stop clause is not a
> colour and does stop the phase**, so P8's `state` cell now reads *"STOPPED — not started"* with
> `[S15]`'s fired clause named, instead of *"joins the tracks"*. P4, P5 and P6's cells carry their
> evidence ids rather than the word "Track A".
> **Verify:** `grep -c "^| S" reports/SCOREBOARD.md` → 19; `ls reports/ | grep -cE "^S[0-9]+b?-.*\.md$"` → 19;
> `grep -n "does not stop a phase" plan/plan.md`; `grep -n "STOPPED" plan/plan.md`

> **Four of the six emitted at the ninth edition.** `d69dc30` (S9, RED, `5e8ff0e1f2342d8b`),
> `14d0b83` (S11, green, `21ed65b768263c8a`), `50ce57f` (S12, green, `252767dd994af569`) and
> `d273b3d` (S15, RED, `703b4dff30c1ce47`), all from node1 with their required tiers executed.
> **S10 and S13 still have no row and no report**, and they are the two that need it least and
> would cost least: S13 requires `unit, cpu` only and its four rows are measured and passing on the
> laptop; S10 needs `gpu` and `lean`. The second half of the finding — that `plan/plan.md` says a
> phase does not start before its dependencies are `green` while P4 started on a RED S8b and P7's
> S15 has now itself landed RED — is untouched, and is now larger than when it was written, because
> **P8's dependency P7 is RED by a fired stop clause** and the plan's phase table still shows P8 as
> *"joins the tracks"*.
> **Verify:** `grep -E "^\| S(9|10|11|12|13|15) " reports/SCOREBOARD.md; ls reports/ | grep -E "^S(10|13)-"; echo "rc=$?"`

`plan/plan.md`, "The phases":

> Order is strict **within a track**. **A phase does not start before everything it depends on is
> `green` on `SCOREBOARD.md`.** `green` is computed — required tiers executed, zero failures, zero
> XPASS, every capability attestation validating — and `INCOMPLETE` is not a milder green.

And its authority table: *"whether a stage is green | `reports/SCOREBOARD.md` (computed) | a status
word in `objective.md`"*.

Observed. Between `8cfc561` and `eee5a03`, S9, S10, S11, S12, S13 and S15 were built and committed —
**90 files changed, 28,879 insertions**. `reports/SCOREBOARD.md` has **thirteen rows** and none of them is
S9, S10, S11, S12, S13 or S15; `ls reports/` shows no `S9-*`, `S10-*`, `S11-*`, `S12-*`, `S13-*` or
`S15-*` report. Meanwhile P4's dependency, S8b, is on the board as **RED**. So on the authority the
project chose for itself, P4 started on a RED dependency and P5, P6 and P7's S15 started on
dependencies with no state at all.

**The decisions behind this are individually sound, and each is disclosed — which is why this is
MINOR and about the record.** `[S8b]`'s `do_not_proceed_if` names sufficiency, leakage, name
collision, position-impossible deps, `readers_refuse_v1`, the in-closure filter and `paraphrase.py`;
neither red row is in it, so nothing was overridden. `plan/P4-model/objective.md` routes both reds to
P4's entry explicitly and `6665a2d` decided them there — by **adding** two gates rather than widening
the two that fired, with the WR-20 test written out. Every unemitted stage says so in its own commit
trailer, in the right words: *"S9 emits after node1 takes the four throughput rows"*, *"S12 stays
INCOMPLETE until node1 supplies the MFU row"*, *"S13's report is NOT emitted here"*.

**What is absent is the reconciliation.** Nothing in `plan/plan.md` says that "green on
`SCOREBOARD.md`" was, for Track A, superseded by "no `do_not_proceed_if` fired and the reds are
routed forward" — and that distinction is load-bearing, because it is the difference between a stage
gate and a stage's colour. The absence battery finds no disclosure: `grep -rn -i "red.*depend\|not
green\|proceed on a red" plan/ CLAUDE.md` → no match; `git log --all --grep="proceed.*red" -i` →
empty. `[S7c]` is the precedent for how this is done well and the seventh edition already quoted it:
*"Deliberately NOT in `required_measurements` — no S7c report is emitted yet, so nothing computes a
status against it; it binds the commit that lands one."*

**One of the six is emittable today.** S13 requires `unit, cpu` only, both its
`required_measurements` are on this laptop's `$data_root` (`dash.render_ms_3m_rows` 1017.3 against a
5000.0 bound, `dash.byte_stable` True) and its other two measured rows pass. `e06fa4c` says why it
did not land: *"`make report` runs the whole suite, and the tree is currently red on
`test_refs_library.py` against a CONCURRENT session's uncommitted references work"* — which is true,
and is the correct call. It is worth stating plainly all the same: the one stage whose evidence chain
is complete is blocked by an unrelated in-flight session's uncommitted files.

Why it matters. `plan/plan.md` tells an executing agent to read `SCOREBOARD.md` as *"the
authoritative state of what is actually green"* and to read exactly three things before starting.
An agent doing that today concludes P4 through P7 have not started, and the 22 commits that built
them are invisible to the instrument the plan names. Filed MINOR because the remedy is a paragraph
in `plan/plan.md` plus the emissions already scheduled — but it is the finding most likely to cost
someone a day.

**Verify:**
```bash
git log --oneline 8cfc561..HEAD | wc -l; grep -c "^| S" reports/SCOREBOARD.md
grep -E "^\| (S9|S10|S11|S12|S13|S15) " reports/SCOREBOARD.md; echo "rc=$?"
ls reports/ | grep -E "^S(9|10|11|12|13|15)-"; echo "rc=$?"
grep -n "does not start before" plan/plan.md
```
**Close by:** the emissions (`report-S9` needs [WR-52](#wr-52) first; `report-S13` needs only a green
tree), and one sentence in `plan/plan.md`'s phase table stating the rule actually in force for Track
A — that a dependency may be RED provided no `do_not_proceed_if` fired and the red rows are named and
routed. `[S7c]`'s comment is the model.

---

### WR-58
**`[S15]`'s stop clause is GAP-M4-001 — the same three targets, already measured at S7b as 197/200 and committed in the S5 report as a report-only `pass`.** · MAJOR · S15 · **CLOSED** (2026-08-03)

`config/gates.toml` `[S15]`, the `do_not_proceed_if`:

> The gold-proof oracle is below 1.000 (`gold_oracle_pass1`). If gold proofs do not verify, every
> pass@k number afterwards measures the harness rather than the model.

It fired. `reports/S15-M7-eval.json`: `eval.gold_oracle_pass1 = 0.985`, verdict `fail`, status RED,
and `d273b3d`'s title says *"P8 does not start"*. **None of that is the finding.** S15 measured its
own stop clause on the host that has a REPL, landed RED, refused to move the bar (*"the threshold IS
the definition of the instrument being trustworthy"*), and recorded three characterised failures.
That is the gate working.

The finding is what no document connects. `reports/gaps/S15.json` GAP-M7-001 names the three
failures and calls them *"each in a class this project has already documented"*, then says:

> It is NOT a regression against S3, whose gold-proof oracle is 1.000: S3 verifies the extracted
> proof directly, while S15 goes assemble → `render_proof` → verify **over a different target
> sample**, so the two measure different paths over different populations. The comparison to make
> next is the same 200 targets through both paths.

**Observed — the comparison has already been made, twice, and both results are committed.**

1. **The populations are identical.** `scmd/eval/cli.py:205` sets `GOLD_FIXTURE =
   "gold_oracle.jsonl"` and `_gold_rows` reads `tests/fixtures/gold_oracle.jsonl` — the same
   200-row fixture S3's `verify.gold_oracle` scores 1.000 on (`reports/S3-M1-lean.json`: *"200/200
   human proofs verify against their own extracted BASE in their own declaration context"*). All
   three of S15's failing targets are rows of that fixture. `gate.py:471-479` says so in its own
   docstring — S15 asks *"a strictly larger"* question over the same triples. The "different
   populations" half of the ledger's caveat is wrong; only the path differs.

2. **The three failures are GAP-M4-001's three residuals, by name.** `reports/gaps/S5.json`,
   GAP-M4-001, `fix-implemented-at-S7b`, written 2026-08-02 — *"the three residual failures are the
   SAME three that failed before the filter, each now characterised"*:

   | GAP-M4-001's residual | S15's failure | Lean's complaint |
   |---|---|---|
   | (1) *"`induction s using Finset.induction` — the written TACTIC KEYWORD `induction` suffix-matches the dep"* | `IsNonarchimedean.apply_sum_le` | `unknown tactic` |
   | (2) *"`CategoryTheory.Sigma.desc` — a resolved full name the declaration's own scope will not parse back"* | `CategoryTheory.PreGaloisCategory.exists_lift_of_mono` | ``Unknown identifier `CategoryTheory.Sigma.desc` `` |
   | (3) *"the cheap verifier's stage 1 rejects it citing `Profinite.NobelingProof.e`, a token the original never writes"* | `Profinite.NobelingProof.GoodProducts.linearIndependentAux` | `outside_base: ['Profinite.NobelingProof.e']` |

   Three for three, including the *token* named in residual (3).

3. **The number is the same number.** GAP-M4-001: *"RE-MEASURED over the 200 gold proofs against a
   live REPL (`make tok-repl`, node1): `tok.repl_clean_canonical_frac` **197/200**"*. S15:
   `eval.gold_oracle_pass1` = 0.985 = **197/200**, `by_status {"ok": 197, "incorrect": 2,
   "inadmissible": 1}`. And `reports/S5-M4-tokenizer.json` carries
   `tok.repl_clean_canonical_frac = 0.985` with `target "—"`, `tol "report-only"`, verdict
   **`pass`**.

**This audit measured the mechanism rather than inferring it**, because rule 5 requires it and
because it decides the remedy. Running `canonical_text` on the three targets' own fixture rows — no
Lean, no REPL — shows exactly what the eval path hands the verifier that S3 never did:

- `apply_sum_le`: `induction s using Finset.induction with` → **`Finset.induction s using
  Finset.induction with`**. The dep `Finset.induction` is in `deps`; the tactic keyword `induction`
  suffix-matches it and is rewritten into tactic-head position. S7's lesson, exactly: an unknown
  tactic is a **parse** error.
- `exists_lift_of_mono`: `Sigma.desc` → **`CategoryTheory.Sigma.desc`**, and
  `CategoryTheory.Sigma.desc` **is** in `deps` and **is** in node1's 534,409-name environment table
  — so this is not a bad resolution, it is a name that will not parse back inside its own
  `namespace CategoryTheory`. Twelve further rewrites in the same proof (`functorToAction` →
  `CategoryTheory.PreGaloisCategory.functorToAction`, and so on) are harmless; one is not.
- `linearIndependentAux`: nine rewrites, none of them `e`. `Profinite.NobelingProof.e` is a real
  constant, is **not** in that target's 21-name `deps`, and appears nowhere in the source text —
  which matches residual (3)'s reading (stage-1 conservatism on rewritten text) and **contradicts**
  GAP-M7-001's *"failure 3 is the one that would be a corpus defect rather than a harness one"*.

Why it matters, in three consequences that change what happens next.

- **The remedy is named and owned.** GAP-M7-001 offers *"repair the three, or characterise the
  population they come from and exclude it"*. Neither is the cheapest true option:
  `references/SOLUTIONS.md` row GAP-M4-001 already surveyed it — *"`ident_atoms` (`kind ==
  "TermInfo"`) is still the authoritative filter and `DepResolution.as_dict()` still emits no
  offsets, so an offsets-emitting pass is what closes it"*, with the call site at
  `scmd/lean/deps.py:581`. A tactic keyword produces no `TermInfo` node; neither does a name in a
  position that will not parse back. **P8's precondition is blocked on an M4/M1 pass, not on an
  unknown**, and the exclusion branch would be excluding the three targets that measure the defect.
- **The report-only row is how it travelled.** At `[S5]` the gated key is `repl_clean_frac_min =
  1.0` over the *non-canonical* round trip; the canonical rate has no bar and reads `pass`. That is
  legitimate and nobody claimed otherwise — but it is pass 4's quiet failure mode with the largest
  possible blast radius: the quantity that would later *be* a `do_not_proceed_if` sat as a passing
  report-only row for two days, and S8b, S9, S11 and S12 were built above it.
- **1.5% is a floor under every later number, and it is not random.** The three failures are
  concentrated in one mechanism, so the population they bias is proofs whose premises are written
  abbreviated — `tok.canonicalised_proof_frac = 0.691064`, i.e. the rewrite touches 69% of proofs.
  A harness floor that correlates with the corpus's own naming style is not a constant that cancels
  between the R4 arms; it is a filter on which theorems can be scored at all.

Filed MAJOR by the remedy test: closing it changes code (`term_spans`, the offsets pass) and two
ledger entries, not a sentence. It is filed against **S15** rather than S5 because S15 is where the
clause fires, and it is emphatically **not** a claim that S15 did the wrong thing.

**Verify:**
```bash
python -c "
import json
rows={json.loads(l)['full_name'] for l in open('tests/fixtures/gold_oracle.jsonl')}
print('fixture rows:', len(rows))
for t in ['CategoryTheory.PreGaloisCategory.exists_lift_of_mono','IsNonarchimedean.apply_sum_le','Profinite.NobelingProof.GoodProducts.linearIndependentAux']:
    print(' ', t, 'in S3 fixture =', t in rows)"
grep -n "GOLD_FIXTURE = " scmd/eval/cli.py
python -c "
import json
print([ (m['key'], m['measured'], m['tol'], m['verdict']) for m in json.load(open('reports/S5-M4-tokenizer.json'))['measurements'] if m['key']=='tok.repl_clean_canonical_frac'])
print([ (m['key'], m['measured'], m['tol'], m['verdict']) for m in json.load(open('reports/S15-M7-eval.json'))['measurements'] if m['key']=='eval.gold_oracle_pass1'])"
python -c "
import json
g=[x for x in json.load(open('reports/gaps/S5.json')) if x['id']=='GAP-M4-001'][0]
import re
print(re.search(r'RE-MEASURED.{0,120}', g['fix'], re.S).group(0))"
```
And the mechanism, which needs no Lean:
```bash
python - <<'EOF'
import json, difflib
from scmd.tok.align import canonical_text, dep_occurrences
rows={}
for l in open('tests/fixtures/gold_oracle.jsonl'):
    r=json.loads(l); rows[r['full_name']]=r
for t in ["IsNonarchimedean.apply_sum_le"]:
    r=rows[t]; deps=list(r['deps']); slots={d:i for i,d in enumerate(deps)}
    al=dep_occurrences(r['proof_source'], deps)
    canon=canonical_text(r['proof_source'], al.occurrences, deps, slots)
    for line in difflib.unified_diff(r['proof_source'].splitlines(), canon.splitlines(),
                                     'source','canonical', lineterm='', n=0):
        print(line)
EOF
```
> **Narrowed 2026-08-03, and the finding's own mechanism reading was wrong on two of the three.**
> The three failures were re-derived against a live REPL and node1's env table, and pinned with two
> new probes (`E-resolution-is-relative-to-the-import-closure`,
> `E-import-mathlib-offers-a-nearer-namespace-match`). They are **three different mechanisms in two
> modules**, not three instances of one M4 defect:
>
> 1. **M4, and cheaper than either ledger says.** `induction` is already in
>    `NON_IDENTIFIER_TOKENS` (132 tokens) and `resolve_deps` already skips those; `dep_occurrences`
>    never asks. One membership test. Measured over the whole fixture: **602 occurrences, exactly 1
>    keyword-shaped**, and it is this target's.
> 2. **M1, and it is a MISRESOLUTION.** This finding says *"this is not a bad resolution, it is a
>    name that will not parse back inside its own `namespace`"* — that is wrong. **Two** constants
>    end in `Sigma.desc`. Under the target's own import the written name means the coproduct
>    `CategoryTheory.Limits.Sigma.desc`; under `import Mathlib` a nearer namespace match exists and
>    Lean's own rule selects it. SCMD resolves against a whole-mathlib dump and verifies in the
>    file's prefix environment. Both probes above are that pair.
> 3. **M1, and NOT stage 1.** This finding reads it as *"stage-1 conservatism on rewritten text"*,
>    inheriting GAP-M4-001's wording. `admissibility()` returns `(True, ())` on the source and the
>    canonical text alike and the verdict records `decided_at='stage2'`. The offender is a
>    `TermInfo` ident whose range covers one character **inside** a longer identifier, which
>    `ident_atoms`'s macro guard admits because a one-character slice does lex as one atom.
>
> **So the remedy is three changes in two modules, and the offsets-emitting pass closes only the
> first** — `references/SOLUTIONS.md`'s row said it closes the gap and is corrected. Worse, the
> offsets pass would be fed from the very nodes defect 3 is in, so the maximality rule has to land
> before or with it.
>
> **What landed here.** `references/lean/notes/syntax-and-parsing.md` (the KB's own named gap, with
> the two probes; 49 probe tests green live); whitepaper §3.1's resolution paragraph and §5.3's
> label-direction paragraph; `[S15.thresholds]`'s three pre-registered clauses —
> `oracle_agrees_with_tok_repl_canonical` (WR-58's `Close by` in gate form),
> `oracle_fail_by_mechanism_report_only`, and `oracle_uses_the_corpus_filter_configuration`, which
> records a fourth thing nobody had noticed: **the oracle calls `dep_occurrences` with neither
> `used_constants` nor `term_spans` while `build.py` passes the former, so it measures a weaker
> filter than the corpus is built with and 197/200 is a lower bound**. `plan/P7-eval/{gates,
> objective,grounding}.md` carry the table and the ownership, and `objective.md`'s *"no rewriting"*
> sentence is corrected — it was the sentence S15's RED is measured against, and S15's
> implementation was right.
>
> **Still open, and it is a node1 job**: the two ledger edits (GAP-M4-001's `blocks` gaining `S15`;
> GAP-M7-001's two refuted sentences) cannot land from a laptop, because
> `test_the_committed_report_carries_the_gap_ledger_it_was_emitted_from` couples each report to its
> ledger and re-emitting S5 and S15 needs a REPL. And the three code changes are unwritten.

**Close by:** GAP-M7-001 rewritten to name GAP-M4-001 as its root cause (dropping the "different
populations" sentence and the "failure 3 is a corpus defect" reading, both of which the fixture
refutes); GAP-M4-001's `blocks` field gaining `S15`, so the ledger the plan names as authority for
gap state says which gate it holds; and then the offsets-emitting pass behind `term_spans`, after
which `eval.gold_oracle_pass1` and `tok.repl_clean_canonical_frac` should be re-measured **together**
and agree — that agreement is the check that the two rows are one quantity.

> **CLOSED 2026-08-03.** The `Close by` is discharged with one deliberate substitution.
> GAP-M7-001 is rewritten with its two refuted sentences dropped and GAP-M4-001 named as
> root cause; GAP-M4-001's ledgers now SAY which gate the gap held — as closing prose
> rather than a live `blocks` entry, because both gaps close in the same commit and a
> closed gap must not render live blockage. The third clause asked for the offsets-emitting
> pass; the unblocking pass had already corrected that remedy (it closes only mechanism 1),
> and what landed instead is the three-changes-in-two-modules shape: the positional keyword
> guard in `dep_occurrences` (M4 — positional, because `ext` and `congr` are tactic
> keywords AND real premises' written forms in term position), namespace-relative open
> candidates in `resolve` with `prefer` deciding (M1 — the one place BOTH the extraction
> and stage 2 apply; a fixture-local repair was tried and refuted before running, because
> stage 2 could not have re-derived it), and `ident_atoms`' maximality rule (M1). Plus the
> configuration parity: fixture rows carry `used_constants` and every oracle path passes
> it. The two rows were then re-measured TOGETHER from node1 over the regenerated fixture —
> both 1.000000 — and the agreement is enforced from here on by `cross_report_problems` in
> `scoreboard.py verify`. GAP-M7-002 closed alongside: `eval.verify_per_s` measured against
> a real 16-worker `ReplPool`. One regeneration finding, disclosed in GAP-M7-001's closing
> prose: the gold-oracle DRAW is code-dependent — the regenerated fixture shares ZERO rows
> with the Jul-31 one, a drift a control build at the fix commits' parent proves
> pre-existing — so the four historically-failing targets are pinned in
> `tests/fixtures/oracle_regressions.jsonl` and verified by a dedicated lean-tier test,
> the way `legacy/` pins GAP-TOK-001 — and the draw itself is now an INPUT
> (`gold-fixtures --names-from`), so the committed 200 are re-extracted rather than re-drawn.
>
> **Three defects were found by the EMISSION rather than by the measurement pass, which is the
> argument for emitting rather than reporting a number.** (a) The suite built `OracleRow` without
> `uncertain` while the measurement built it with — 0.995 against 1.000 over one fixture, the same
> configuration-drift class this finding is about, in the test harness; both now go through one
> builder. (b) `Finset.lcm_dvd`'s entire proof is `lcm_dvd_iff.2`, a TERM whose single atom sits at
> offset 0 — a "tactic head" by any positional test — so the stage-1 defer swallowed the only
> citation and an EMPTIED base looked admissible, breaking R1's floor; the defer is now scoped to
> tactic-mode proofs. (c) `verify_throughput` at 16 workers OOMed node1, and 8 workers measured
> **30.789 checks/s at peak 10 GB** against 15.5-23.7/s at ~80 GB — the eval budget's worker curve
> was backwards past the memory cliff.
>
> **One thing is deliberately NOT closed: GAP-M1-004** (filed as GAP-M1-003 and **renumbered**, see
> below). The repaired atom rules are on the corpus
> extraction path, so a fresh `resolve-deps` no longer reproduces `deps_v3/deps.jsonl` — measured
> against a control at the parent commit, same 200-declaration draw: **7/200 declarations, +18/-0
> dep entries, purely additive**. Every committed artifact still re-derives from its own bytes;
> what closing it costs is an extraction, `make shards`, and S6/S8b re-emitted under a new
> `corpus_id` that P4/P5/P6 attested against. That is a pilot-schedule decision, recorded with its
> number rather than taken.
>
> **The id was a collision, and the renumber is the correction.** `reports/S1-M1-lean.json` has
> carried `GAP-M1-003` since `9247994` for an unrelated finding — pool speedup is sublinear, 98% at
> 4 workers falling to 63% at 24, severity low, state `accepted-with-measurement`. S1 predates the
> per-stage ledger convention (`plan/P1-lean/grounding.md`: "S1–S3 opened no ledger of their own"),
> so nothing cross-checks ids across reports and two live gaps sat under one id, each rendering
> under `## Open gaps` in a different report. The S15 entry is now **GAP-M1-004**.

---

### WR-59
**`SCOREBOARD.md`'s `dev` column counts DEVIATION *lines*, not blocks — `[S9]` reads 2 for one block, and the second occurrence is the sentence ordering the count.** · MINOR · process · **CLOSED (2026-08-03)**

> **Closed by the `Close by`'s own cheapest correct cut, and it had to land before the WR-53 re-pin
> rather than after.** `_gate_deviations` now matches `DEVIATION_HEADER = ^#\s*DEVIATION`, so a
> quotation mid-sentence stops counting; the docstring says why. Two tests:
> `test_a_deviation_quoted_inside_a_justification_does_not_count` (the mechanism, on a synthetic
> file carrying `[S9]`'s exact shape) and
> `test_the_committed_gates_file_discloses_one_block_per_re_pinned_stage`, pinning the shipped file
> at `{'S3': 1, 'S9': 1, 'S16': 1, 'S18': 1}`. `SCOREBOARD.md` regenerated: S9's `dev` is **1**.
> The ordering matters — `[S16]` and `[S18]`'s blocks quote the plan documents that ordered them,
> exactly as `[S9]` does, so under the old counter the column would have read 2 · 2 · 2 for three
> disclosures and stopped meaning anything at the moment three stages carried one.

`reports/SCOREBOARD.md`'s own legend, generated by `render_index`:

> A number in `dev` counts the `DEVIATION` **blocks** `config/gates.toml` discloses for the stage —
> a plan criterion substituted or moved rather than met as written.

Observed. `tools/scoreboard.py:70-90`, `_gate_deviations`, counts lines: *"a `[S3...]` header names
the stage, and each **line** containing `DEVIATION` under it counts one"*. `config/gates.toml`
`[S9]` contains exactly **one** DEVIATION block, whose header is line 1427, and its justification
quotes the plan document at line 1430:

> `plan/P4-model/gates.md`: these four keys "are stale by construction (measured at `Lp = 32`) and
> must be re-pinned as a **DEVIATION** block that `SCOREBOARD.md` counts, old and new values both
> visible"

So the counter counts the instruction to count. `_gate_deviations()` returns `{'S3': 1, 'S9': 2}`
and the S9 row renders `dev = 2` for one disclosure. `grep -n "DEVIATION" config/gates.toml` returns
three lines in the whole file: 311 (S3's block), 1427 (S9's block) and 1430 (the quotation).

Why it matters. The `dev` column is **WR-26's remedy** — the mechanism that stops a scoreboard reader
seeing a green row without seeing that a criterion was substituted to produce it. Its value is that
the number is trustworthy without opening `gates.toml`; a count inflatable by prose is also
deflatable by prose, and the docstring's own defence (*"robust by construction against concurrent
edits"*) is about not crashing, not about counting right. This is the first stage where the two
readings diverge, and it diverged on the word "DEVIATION" appearing inside a justification — which
is exactly where careful blocks will keep putting it.

Filed MINOR by the remedy test: the work is right, one disclosure was made and made well; the record
of it says two.

**Verify:**
```bash
python -c "
import sys; sys.path.insert(0,'tools')
from scoreboard import _gate_deviations
print(_gate_deviations())"
grep -n "DEVIATION" config/gates.toml
grep -E "^\| S9 " reports/SCOREBOARD.md
```
**Close by:** counting block *headers* rather than occurrences — the blocks are already
distinguishable, since a header is `# DEVIATION` at the start of a comment line and the quotation is
mid-sentence — plus a unit test pinning `{'S3': 1, 'S9': 1}` so the next stage that quotes the word
inside a justification does not move the column. Cheapest correct cut: anchor the match to
`^#\s*DEVIATION`.

---

### WR-60
**`configs/pilot40m.toml` runs at half §8.2's specified pilot peak LR, and no file in the repo records the deviation.** · MAJOR · S16 · **OPEN** (found 2026-08-04, disclosed at the config site the same day)

> **NARROWED at the eleventh edition, 2026-08-07 — option (c) of the `Close by` below was executed
> and its answer has not been written back.** S16 ran a third arm at 6e-4 (`s16-scmd-lr6e4`, 20
> epochs, same seed and same everything else) and the committed report carries four `run.lr6e4_*`
> rows labelled *"(WR-60)"*, so the string `6e-4` now occurs in a report and the third `Verify`
> command below no longer returns nothing. **3e-4 wins on every window tried**: last-500-step mean
> loss **0.1973** against **0.2158**, last-100 0.1999 / 0.2184, last-1,000 0.1986 / 0.2174, final
> epoch 0.1959 / 0.2152 — all reproduced by this audit from node1's store. And R8 separates them
> harder than the loss does: at 6e-4 the sustained ratio is **429.31 with 19 of 547 buckets over
> 5×**, against 3.55 and 0 of 547 at 3e-4.
>
> **What is still owed is the sentence, and the finding's own text said so before the run.**
> `configs/pilot40m.toml:76-90` still presents all three options as open and ends *"the choice … is
> the maintainer's"*, so a reader of the config in six months finds an undecided question beside a
> settled measurement. Two honest caveats belong in whatever records it: the sweep was **not**
> pre-registered in `[S16.thresholds]` — no LR key exists there — so this is a comparison run and
> read after the fact, and keeping the incumbent is the mildest possible version of that (no
> threshold moves, and the measurement agrees with the value already shipped); and one point at 20
> epochs is not a pilot-length claim.

`whitepaper.md:1506`, §8.2, specifying the pilot tier against §8.1's main-tier row:

> Identical except: d=512, heads=8, n_enc=4, n_dec=6, vocab=16,384 (47.0M **[m]**); **peak LR 6e-4**;
> micro-batch 32, accum 2 (64 effective)

Observed. `configs/pilot40m.toml:63` reads `peak_lr = 3e-4` — which is not a considered pilot value
but `configs/base.toml:63`'s §8.1 **main-tier** number, inherited and never overridden. The tier's
other §8.2 departures are all present and several are commented at length; this one is absent.

**And it is absent everywhere, not merely here.** The string `6e-4` occurs in no file under
`configs/`, `scmd/`, `plan/`, in `config/gates.toml`, in any `reports/*.md`, or in this file. Nor
does `peak_lr` appear in any committed report. So the pilot arm — **the arm R4's kill gate runs on**
— is configured at half its specified learning rate, and nothing anywhere says so or says why.

Why MAJOR rather than MINOR, when the number may well be the better one. Two reasons, neither about
the value. **R4 reads a negative result as a fact about masked diffusion.** §9's whole design is that
the two arms differ in one flag; an undisclosed halving on the SCMD side is not a matched-pair defect
(the AR arm inherits the same `base.toml`) but it is a *readability* defect — a reader reconciling
the run against §8.2 finds a factor of two and no explanation, which is exactly the position WR-11
and WR-20 exist to prevent anyone being in. And **it is the one hyperparameter `[S16]` could still
settle cheaply**: a peak-LR point at the 20-epoch smoke tier is affordable, and after the pilot it
is not.

The literature does not obviously favour §8.2, which is why the value is left alone.
`wen2025optimizers` Figure 1 names peak LR 6e-4 — from the GPT-3 recipe, SCMD's exact §8.2 value —
as the **under-tuned baseline** it measures up to a 2× speedup against. `li2025steplaw` pushes the
other way: `references/DISCREPANCIES.md` already records SCMD's 6e-4/3e-4 pair as *"2x-10x below
Step Law's prediction on every reading of D"*. And `shleifer2021normformer`'s 125M rows move
perplexity by **0.02** across a 5× peak-LR change, which is the reason to suspect it matters less
than the factor of two suggests. Three sources, three directions: this is a decision to make and
record, not a defect to patch.

**Verify:** *(re-anchored at the twelfth edition — the two line numbers below drifted as
`whitepaper.md` and `configs/pilot40m.toml` grew, and the third command's claim was superseded by
the eleventh edition's own narrowing. Both are corrected rather than restated.)*
```bash
grep -n "peak LR 6e-4" whitepaper.md               # §8.2, now line 1552; was 1506
grep -n 'peak_lr' configs/pilot40m.toml            # 3e-4, now line 91; was 63
grep -rn '6e-4' configs/ scmd/ plan/ config/gates.toml reports/*.md WORK_REVIEW.md
```
The third command **no longer returns nothing**: since S16 ran the 6e-4 arm it also returns four
`run.lr6e4_*` rows in `reports/S16-runs-runs.md` and their emitters in `scmd/report/`. That is the
narrowing recorded in the box at the top of this finding, not a new fact — the finding stands on
`configs/pilot40m.toml` still presenting all three options as open.

**Close by:** the maintainer choosing among (a) restore 6e-4, (b) keep 3e-4 as a recorded decision
with its reasoning, or (c) pre-register a peak-LR point in `[S16]`'s smoke tier and take the answer
from it — and the choice landing in `configs/pilot40m.toml` beside the existing disclosure, in the
same commit as the `β2`/`warmup` question `configs/base.toml` now records. Closing this by editing
the number alone, without recording which of the three was chosen, re-creates the finding.

---

### WR-61
**`configs/main150m.toml` shipped `micro_batch = 16`, which OOMs on node1 and contradicts its own gate.** · MAJOR · S18 · **CLOSED (2026-08-04)**

> **Closed by moving the file to 8 × 8.** The effective batch is unchanged at 64, so `steps_per_epoch`
> stays 3,014 and `total_steps` 301,400 — both functions of the effective batch alone — and no
> threshold, schedule or derived calendar figure moves. The header now carries the arithmetic and the
> reason 16 is *not* being restored under `torch.compile`.

P4 measured this tier at the shipped `Lp = 80` geometry and could not run micro-16 at all; the
measurement that exists is micro-**8**, 221.848 ms, 13.512 GB. Three committed documents state the
consequence — `config/gates.toml:1929-1935` (*"main-150M no longer fits at 16 … §8.1's effective
batch of 64 now needs 8× accumulation on this tier rather than 4×"*), whitepaper §8.1's companion
table, and `CLAUDE.md` — and `[S18]`'s own `epochs_per_day` derivation,
`86,400 × 8 / (0.22184751 × 192,836) = 16.16`, uses the 8 literally.

The config was the one place it never landed. Run as written it would have died at launch, or — had
it fitted — peaked near 23.10 GB against a committed `main_peak_vram_gb_max` of **14.860**, blowing
its own pin by 55%.

**What makes this worth a finding rather than a typo** is that the project's controls were all
looking the other way. `tools/scoreboard.py verify` re-derives *reports* against *gates*; nothing
re-derives a *config* against either. Four documents agreed and the fifth — the only one a run
actually reads — disagreed, and no test could see it. The class is live: `configs/` is an input to
every measurement and is checked by nothing but review.

**Verify:**
```bash
git show 6c59d5d:configs/main150m.toml | grep -n 'micro_batch\|accum_steps'   # 16 / 4
sed -n '1929,1935p' config/gates.toml                                          # "no longer fits at 16"
python -c "print(86400*8/(0.22184751*192836))"                                 # 16.16 — the pin's own 8
```

**Close by:** *(done)* the config reading `micro_batch = 8`, `accum_steps = 8`. The remaining
generalisation — a check that every `configs/*.toml` agrees with the `[S*]` block whose thresholds
were measured against it — is filed as the open half of this finding's class and is not claimed here.

> **The class has two more instances, found the same day while adopting the GPU stack, and both were
> fixed in the commit that found them rather than filed.** They are recorded here because they are
> the same defect wearing different clothes: **a measurement and the thing it is supposed to measure,
> connected by nothing that checks.**
>
> 1. **`throughput()` could not see the switch.** It takes a MODEL and never read `[perf]`, so
>    `make s9-measure` timed the unoptimised path whatever any config said. A speedup the
>    measurement pass cannot express is a speedup that can never be pinned — the 1.5× was
>    unpinnable, not merely unpinned. Fixed with `--compile-model` / `--flex-cross-attention`.
> 2. **`throughput()` times the largest micro-batch that FITS, not the one the config ships.** The
>    two agreed only while memory was tight. `torch.compile` returning 1.66 GB made the ladder reach
>    micro-16 at the main tier — where `configs/main150m.toml` ships 8 and `[S18]` derives from 8 —
>    so a row pinned from the free ladder would have described a configuration nothing runs. This is
>    WR-61 arriving from the instrument side instead of the config side, and it is plausibly *how*
>    WR-61 happened. Fixed with `--batches` and a per-tier default.
>
> A third instance was caught by a test rather than by reading:
> `test_step_time_and_peak_vram_at_the_re_pinned_Lp` kept calling `throughput(build(tier))` after the
> pin moved to the adopted stack, so it measured 341.9 against a pin of 225.5 and read a 1.5×
> *improvement* as a regression. **Every reader of a threshold has to be moved when the threshold
> moves**, and this project now has three readers of `[S9]`'s four rows: the CLI, this test, and
> `schemas.MEASURED`.

---

### WR-62
**The `gpu24` tier has no idle guard, so a report emitted while anything else holds the card carries contaminated rows and spurious failures.** · MAJOR · process · **OPEN** (observed 2026-08-04)

> **Re-verified unchanged at the eleventh edition, 2026-08-07, and the exposure has grown.**
> `grep -rn "foreign_compute_apps" --include=*.py .` outside `gpu_probes.py` still returns nothing:
> the probe suite refuses a busy card and the tier that emits committed evidence still does not.
> What changed is the context — S16 emitted a `gpu24` tier from node1 while three 20-epoch arms had
> been running on that card for two days, and R4's AR arm is on it now. Any `gpu24` emission taken
> before the pair finishes is taken on a shared card by construction.

Observed, not reasoned. `make report-S9` was started on node1 while a `scmd.model.cli s9-gate`
measurement pass was still on the card. It emitted a report — **`RED`, evidence
`0bba8e09a2ba335c`, "1967 passed · 3 failed"** — and the three were:

```
tests/unit/test_train_run.py::test_the_pilot_at_micro_16_fits_the_card_with_room_for_an_intruder
tests/unit/test_train_run.py::test_the_measured_mfu_is_at_most_one_and_in_the_hand_written_band
tests/unit/test_train_run.py::test_the_logged_grad_norm_series_reads_as_preclip
```

Re-run on a card verified idle, the identical suite is **1970 passed · 0 failed · 1 xfailed**
(evidence `b14d2d537e3fab72`). Nothing in the repo changed between the two runs. The first two
failures are transparently contention — one asserts VRAM headroom *for an intruder* while a real
intruder held 13.5 GB, the other asserts an MFU band — and the third is on the same GPU path.

**Why this is MAJOR rather than an operator error.** It is an operator error, and that is the point:
this project's whole reporting scheme exists so that a claim cannot rest on someone having been
careful. `references/gpu/INDEX.md` already states the rule — *"Both tools measure a card they assume
they own… `gpu_probes.py` now refuses when it is not"* — and its finding 2 is the same failure
caught once already, on the thermal probe, where a co-resident `arch_bench` sweep made throughput
appear to DOUBLE at t ≈ 60 s. The guard exists in `tools/measure/gpu_probes.py`
(`foreign_compute_apps()`, `--allow-shared` to override). **It does not exist in the tier that emits
committed evidence.**

Two consequences, and the second is the worse one. A contaminated run can emit `RED` and be read as
a real regression — the failing rows name real thresholds. And a contaminated run can equally emit
figures that merely *pass*: `model.pilot_step_ms` has a ±25% tolerance, so a 20% contention penalty
lands inside it and is committed as an `[m]` throughput row with nothing to distinguish it. The
first is noisy; the second is silent, and it is the one that would put a wrong number in
`gates.toml`.

> **Independently corroborated and the `Verify` block replaced, tenth edition 2026-08-04.** The
> published command contained a `<this commit>` placeholder and two greps against `reports/_raw/`,
> which `.gitignore:53` excludes from the repo entirely — so the block could not execute anywhere,
> and on the laptop it could not execute at all. It is replaced below with what this audit ran.
> node1's session record confirms the story exactly and adds one detail the finding did not have:
> the contended session `2026-08-04T140108Z` is the one with **`git_dirty: False`**, i.e. the emitting
> run on a clean tree, and it is the only session of the five that failed those three tests. Two later
> sessions at the same `git_sha` returned `1970 passed · 0 failed`. The "3 failures on a contended
> card, 0 on an idle one, same code" claim is a fact about the record, not a reconstruction.
> **And `reports/_raw/` being untracked is itself worth one sentence**: it is the only record of a red
> that was later fixed, it is host-local, and several `Close by` clauses in this file cite `_raw`
> paths as closing evidence. Those citations are checkable only on the host that produced them.

**Verify:**
```bash
git show 631452d:reports/S9-M3-model.json | python -c "import json,sys;print(json.load(sys.stdin)['evidence_id'])"
PYTHONNOUSERSITE=1 /home/maxbrain/miniconda3/envs/scmd/bin/python -c "
import json,glob,collections
for f in sorted(glob.glob('reports/_raw/2026-08-04T14*-node1.json')):
    d=json.load(open(f)); c=collections.Counter(r['outcome'] for r in d['results'])
    print(f.split('/')[-1], d['git_sha'][:8], 'dirty', d['git_dirty'], 'exit', d['exitstatus'], dict(c))"
```
```
b14d2d537e3fab72
2026-08-04T140021Z-node1.json d788b62a dirty True  exit 1 {'passed': 1968, 'skipped': 1, 'failed': 2}
2026-08-04T140108Z-node1.json d788b62a dirty False exit 1 {'passed': 1967, 'skipped': 1, 'failed': 3}
2026-08-04T140636Z-node1.json d788b62a dirty True  exit 5 {}
2026-08-04T140643Z-node1.json d788b62a dirty True  exit 0 {'passed': 1970, 'skipped': 1}
2026-08-04T141247Z-node1.json d788b62a dirty True  exit 0 {'passed': 1970, 'skipped': 1}
```

**Close by:** `conftest`'s `gpu`/`gpu24` probe refusing to select the tier when
`nvidia-smi --query-compute-apps` reports a process this session does not own — the same check
`gpu_probes.foreign_compute_apps()` already implements, with the same deliberate override
(`SCMD_ALLOW_SHARED_GPU=1`) so the escape hatch is explicit rather than accidental. A tier that
cannot execute honestly must be a **session error**, exactly as a selected tier with a missing
dependency already is; a card someone else is using is a missing dependency. Recording the
foreign-process list in the report's attestation, beside the host and the GPU name, would make the
condition checkable after the fact as well as before — which is what makes it evidence rather than a
habit.

---

### WR-63
**`make s9-measure` passes neither perf flag, so the documented re-derivation of the four re-pinned rows returns the unoptimised path — and the four `[m]` source strings never name the configuration they were taken under.** · MAJOR · S9 · **CLOSED** (2026-08-04)

> **Both halves closed, and both are structural rather than remembered.** The recipe defaults to the
> path the run configs ship — `PERF ?= --compile-model --flex-cross-attention`, with `make
> s9-measure PERF=` kept as the deliberate override, because probing the bare path is exactly how
> the "landed inert" comparison was taken. And `_perf_provenance()` (`scmd/model/cli.py`) puts the
> configuration **into every `*_step_ms` and `*_peak_vram_gb` row**, in all three states: `ADOPTED
> STACK`, `PARTIAL … no run config ships this pair`, or `UNOPTIMISED path — both [perf] switches
> OFF … NOT what configs/{pilot40m,main150m}.toml run`. Naming the off state too is the half that
> matters: a row silent when the flags are off makes the silence ambiguous the next time someone
> forgets to pass them.
> `test_the_s9_measurement_recipe_takes_the_path_the_run_configs_ship` pins the recipe and
> `test_a_throughput_row_names_the_perf_configuration_it_was_taken_under` pins all three strings.
> **The committed report keeps its old source strings until S9 is next emitted from node1** — which
> is correct, not residual: `verify` re-renders the `.md` from the `.json`, so a report is a record
> of what a pass said at the time, and the next emit is where the new provenance lands.

`CLAUDE.md`'s working rules: *"Reports are generated, never written"*, and every measurement in this
project is built to be re-derivable — `plan/plan.md`'s authority table makes `reports/*.json` the
authority for an `[m]` figure precisely because the number can be produced again. `Makefile`'s own
comment on the S9 target says *"Run `make s9-measure` first"*, so that recipe is the published path
to the four rows.

Observed. `Makefile:242-243` is `s9-measure: $(PY) -m scmd.model.cli s9-gate` — no arguments.
`scmd/model/cli.py:718-723` adds `--compile-model` and `--flex-cross-attention` as
`action="store_true"`, i.e. **default False**, and `_built_for_throughput` (`:659-684`) reads them
only from `args`; it consults no config. So `make s9-measure` on node1 today times the bare model and
returns ≈341.9 / 221.9 ms, against the committed `model.pilot_step_ms = 226.05` and
`model.main_step_ms = 161.80`. The committed rows were produced by a hand-typed invocation carrying
both flags, and nothing in the repo records the invocation.

The second half is the one a reader hits first. The four `source` strings in
`reports/S9-M3-model.json` narrate the **previous** re-pin and not this one — *"forward + backward +
fused AdamW at batch 32 … Pin re-taken at Lp = 80 (5248 encoder positions) … against the skeleton's
135.7 ms at Lp = 32"* — and the words `compile`, `flex` and `BlockMask` occur in **none of the four**.
A reader of `reports/S9-M3-model.md` therefore sees a 226 ms figure with no indication that it is
unreachable under the defaults in `configs/base.toml`, and `verify` cannot help: it re-derives the
report from its own JSON, not the JSON from the machine.

Why it matters: this is the third instance in one commit series of *"a threshold moved and one of its
readers did not follow"* — the commit message names two (the CLI's blindness to `[perf]`, and
`test_step_time_and_peak_vram_at_the_re_pinned_Lp` calling `throughput(build(tier))`). The recipe is
the third reader and it was not moved, so the evidence chain for R4's whole calendar now rests on a
number that the project's own re-derivation instruction does not reproduce. It is WR-21's class
(*"the documented re-derivation reads the superseded artifact"*), which is why it is filed MAJOR
rather than as a record defect: closing it changes the recipe, not the prose.

**Verify:**
```bash
sed -n '242,243p' Makefile
grep -n 'add_argument("--compile-model"' scmd/model/cli.py
python -c "import json;d=json.load(open('reports/S9-M3-model.json'));print(sum('compile' in m['source'] or 'flex' in m['source'] or 'BlockMask' in m['source'] for m in d['measurements'] if m['key'].endswith(('_step_ms','_peak_vram_gb'))))"
```
```
s9-measure: ## S9: invariance, params, R9 init, and (node1) ms/step + peak VRAM
	$(PY) -m scmd.model.cli s9-gate
718:    p.add_argument("--compile-model", action="store_true",
0
```

**Close by:** `s9-measure` passing the two flags (or reading them from
`configs/pilot40m.toml`/`main150m.toml`, which is the stronger form — the recipe would then follow the
configs automatically the next time a switch moves), **and** the four `source` strings naming the
perf configuration the row was taken under, so an `[m]` figure carries its own provenance the way
`[node1]` and the batch size already do. A test that asserts a `*_step_ms` row's source mentions the
switches whenever `[perf]` is non-default would make it structural rather than remembered.

---

### WR-64
**`impl_must_pass_s9_invariance = true` is not discharged: the committed invariance rows are byte-identical to the pre-flip report, so the suite ran on the unoptimised path — and the headroom on the row carrying S9's `do_not_proceed_if` is smaller than the measured flex-vs-dense difference.** · MAJOR · S9 · **OPEN** — instrument built 2026-08-04; the measurement is one `gpu24` command away

> **Re-verified at the eleventh edition, 2026-08-07, and the window to take it cheaply has closed.**
> `grep -c "main_perm_rel_err_fp32_adopted" reports/S9-M3-model.json` returns **0** — no committed
> report carries an invariance row taken under the adopted path. The change since the tenth edition
> is that **the 100-epoch R4 pilot arm has now been trained on that path**, with this condition and
> [WR-65](#wr-65) both still `NOT TAKEN` in `[S9.thresholds]`'s own accounting. The card is also no
> longer free: `make s9-measure` needs `gpu24` and the AR arm is holding 11.6 GB of it.

> **The instrument exists now, and building it produced the finding's own confirmation.**
> `invariance_over_seeds` takes `compile_model` / `flex_cross_attention` / `compile_mode`, `s9-gate`
> passes them from the same flags the throughput pass reads, and the pairing rule (`flex` requires
> `compile`) is enforced here as it is in `RunSpec.check` and `_built_for_throughput` — a third
> caller that silently allowed the pair would measure a path nothing runs and call it adopted.
> **The figure moves.** At the `perm` tier on CPU: `rel_err` **6.668e-07** bare against **4.584e-07**
> compiled **[m]**. Both are float noise at that width, and that is not the claim — the claim is that
> this measurement is *not invariant to the switches*, which is precisely why byte-identical rows
> across the flip were evidence the suite ran on the old path, and why the pilot/main figures have to
> be re-taken rather than assumed to carry over.
> **What remains is one command on node1:** `make s9-measure` (which now defaults to the adopted
> stack) re-takes all six invariance rows. If `main_perm_rel_err_fp32` clears 1e-5 with its 4.93e-07
> of headroom, the condition is discharged with evidence; if it does not, the project learns that
> before R4 rather than during it. Either way the new figures go **beside** the committed ones.

`config/gates.toml:1641`, pre-registered at `786dba1` before the code existed:

> `impl_must_pass_s9_invariance = true   # the WHOLE suite under the new path, not a subset`

and `:1613-1616` states what the rule buys: *"this rule selects on EQUIVALENCE AND SPEED … A variant
either computes the same function to `perm_rel_err_fp32_max` and passes S9's whole invariance suite,
or it is not adopted."* `[S9].do_not_proceed_if` names `perm_rel_err_fp32_max` explicitly.

Observed. Diffing the committed S9 report against the one `d788b62` replaced, **only the four
throughput/VRAM rows moved**. All six invariance rows — `perm_rel_err_fp64`, `perm_rel_err_fp32`,
`bf16_argmax_agree` and their `main_` siblings — plus `pad_slot_rel_err`, `r9_init_ptr_mass` and
`k_axis_params` are identical to sixteen significant figures. That is not a coincidence to be
explained: `test_flex_cross_attention_changes_no_value_the_model_computes` measures the flex-vs-dense
difference at **1.276e-06**, i.e. non-zero, so identical worst-case-over-200-permutations figures are
positive evidence the two passes ran the same kernels. The mechanism is in `cmd_s9_gate`:
`detail["throughput"]` is built with `_built_for_throughput(t, args)` and therefore honours the
flags, while `detail["invariance"]` calls `invariance_over_seeds(tier, …)`, which builds internally
with `build(tier)` and takes no perf argument at all (`scmd/model/cli.py:768-772`, `:591-603`). The
`gpu`-tier test that asserts the bound does the same (`tests/unit/test_model_scmd.py:362-366`).

Why it matters, and why this is not pedantry about a boolean. `model.main_perm_rel_err_fp32` is
**9.507264e-06** against a bar of **1e-5** — headroom **4.93e-7** — and the file already carries
GAP-M3-002 saying this row *"no longer has the ~20x margin it was pre-registered with, and how close
it sits depends on the CARD"* (the laptop measures 1.081e-5, outside). The flex-vs-dense fp32
difference measured at the real cross-attention shape is **1.276e-06**, which is **2.6× that
headroom**. So the untaken measurement is not a formality: re-running the invariance suite under the
adopted path is the one experiment that could move a row named in S9's stop clause, and it is exactly
the experiment the adoption rule pre-registered and the flip commit did not run. The rule's own logic
requires it — the whole argument for adopting on equivalence is that the equivalence was checked
where it matters.

Filed MAJOR under *"a criterion unmeasurable or silently downgraded"*, not BLOCKER: nothing has
fired, and the honest statement is that the answer is unknown rather than bad.

**Verify:**
```bash
git show d788b62:reports/S9-M3-model.json | python -c "
import json,sys
p={m['key']:m['measured'] for m in json.load(sys.stdin)['measurements']}
c={m['key']:m['measured'] for m in json.load(open('reports/S9-M3-model.json'))['measurements']}
print('changed:', sorted(k for k in c if p.get(k)!=c[k]))
print('main fp32', c['model.main_perm_rel_err_fp32'], 'headroom', 1e-5-c['model.main_perm_rel_err_fp32'])"
grep -n 'detail\["invariance"\]' -A 3 scmd/model/cli.py
```
```
changed: ['model.main_peak_vram_gb', 'model.main_step_ms', 'model.pilot_peak_vram_gb', 'model.pilot_step_ms']
main fp32 9.507264312863645e-06 headroom 4.927356871363561e-07
768:    detail["invariance"] = {
769-        tier: {dt: invariance_over_seeds(tier, dtype=dt, perms=args.perms, device=device,
770-                                         seeds=_seeds(args.seeds), chunk=args.chunk)
771-               for dt in args.dtypes.split(",")}
```

**Close by:** `invariance_over_seeds` taking the same two switches `_built_for_throughput` takes, and
`s9-gate` running the invariance pass under the adopted stack — then either the rows are unchanged
and `impl_must_pass_s9_invariance` is discharged with evidence, or `main_perm_rel_err_fp32` moves and
the project learns that before R4 rather than during it. Both invariance rows should be reported
under both paths if they differ, since `[m]` figures are added rather than edited. If the maintainer
decides the property transfers from the CPU `small`-tier equivalence test, that reasoning belongs in
`[S9.thresholds]` beside the row, which would also close this.

---

### WR-65
**`impl_must_pass_s11_resume = true` is not discharged and cannot be by the instrument that produces the row: `resume_bitwise`'s loop script builds the bare model and `s11-gate` has no perf flag.** · MAJOR · S9→S11 · **OPEN** — instrument built 2026-08-04, and the compile half **passes**

> **Re-verified 2026-08-07, with one piece of circumstantial evidence that is not the demonstration.**
> `grep -c "resume_bitwise_adopted" reports/S11-M5-training.json` returns **0**. Separately, the S17
> pilot arm **did** resume across a hard `Xid 79` fault under both switches, from step 253,248, and
> ran to 263,800 with `mfu` 0.5686 against a pre-fault 0.5679 and loss continuous across the seam —
> so the resume path works under the adopted stack in the ordinary sense. That is not
> `resume_bitwise`: nothing compared tensors, and the condition asks for bitwise equality because
> fusion changes reduction order. Worth recording so it is not mistaken for the discharge.

> **"cannot be" is repaired, and the first half of the answer is in.** `_LOOP_SCRIPT` takes
> `--compile-model` / `--flex-cross-attention`, `resume_bitwise()` forwards them to all three child
> processes and records them in its result, `s11-gate` exposes both (off by default, so the committed
> row is still reproduced by an invocation that passes nothing), and `_resume_perf()` puts the
> program the guarantee is *about* into the row's own source string.
> **Measured on this host: bitwise resume holds under `torch.compile`** — 40 steps against 20 +
> checkpoint + a new interpreter + 20, **0 of 287 tensors differing** under `torch.equal`, at the
> `perm` tier on CPU **[m]**. That is the half of the rule's stated risk ("fusion changes reduction
> order") that a laptop can answer, and it answers it in the good direction.
> **What remains needs CUDA:** `flex_attention` refuses a non-CUDA device by design, so the flex half
> and the shipped tiers are a node1 run — `make s11-measure` with both flags, recorded as
> `train.resume_bitwise_adopted` beside the existing row rather than over it.

`config/gates.toml:1642-1646`, pre-registered at `786dba1`, and it names its own risk:

> `impl_must_pass_s11_resume = true  # fusion changes reduction order, so bitwise resume is not implied`
> `                                  # by equivalence and must be re-demonstrated.`

Observed. `train.resume_bitwise` is produced by `scmd/train/cli.py`'s `resume_bitwise()`, which writes
`_LOOP_SCRIPT` to a temp file and runs it in three subprocesses. That script's model line is
`model = build(args.tier).to(args.device)` (`scmd/train/cli.py:181`) — no `use_flex_cross_attention`,
no `compile_model` — and the strings `compile` and `flex` occur **zero** times in the whole module,
so `s11-gate` has no flag to pass even if a caller wanted to. The committed row confirms what was
measured: `reports/S11-M5-training.md:44` reads *"40 steps straight against 20 + checkpoint + A NEW
INTERPRETER + 20, **on cpu** [node1]"*, at the `perm` tier, on the bare model. The two in-suite
resume tests (`tests/unit/test_train_loop.py`, CPU and CUDA) write the same `_LOOP_SCRIPT` and
inherit the same blindness.

Why it matters. This is the *identical* instrument gap `d788b62` diagnosed and fixed one module along,
and wrote up at length: *"`throughput()` takes a MODEL and never read `[perf]` … A measurement pass
that cannot express a change can never pin it."* `train.resume_bitwise` takes a tier string and never
reads `[perf]` either. The consequence is sharper here than for throughput, because the guarantee is
**bitwise** and `torch.equal` rather than `allclose` — the row's own source string says *"a resume
that is merely CLOSE diverges over the remaining 300,000 steps"* — and both switches are now ON in
`configs/pilot40m.toml` and `configs/main150m.toml`, i.e. in every run the guarantee is for. The rule
also leans on this row to forbid `max-autotune` (*"a cold Inductor cache after a restart can choose
differently"*); that argument is only as good as a demonstration that the *default* mode does not.

Filed MAJOR rather than MINOR by remedy: closing it changes the measurement pass, not the record.

**Verify:**
```bash
grep -n "model = build(args.tier)" scmd/train/cli.py
grep -c "compile\|flex" scmd/train/cli.py
grep -o "on cpu \[node1\]" reports/S11-M5-training.md | head -1
```
```
183:model = build(args.tier).to(args.device)
28
on cpu [node1]
```
*(Output re-taken at the twelfth edition. The first two lines have moved since this was written and
the movement is the finding's own narrowing, not a refutation: the count went `0` → **28** when the
instruments were built on 2026-08-04, so the CLI now carries the switches. The third line is
unchanged, which is the half still owed — `reports/S11-M5-training.md` still reports
`train.resume_bitwise` measured **on cpu**, so `impl_must_pass_s11_resume`'s flex half has still
never run on CUDA.)*

**Close by:** `_LOOP_SCRIPT` taking `--compile-model` / `--flex-cross-attention`, `s11-gate` carrying
the same two flags `scmd.model.cli` now has, and one `gpu24` run of `make s11-measure` with both ON
recorded beside the existing row — `train.resume_bitwise_adopted`, added rather than overwritten, so
the bare-path guarantee stays on the board. If the resume is **not** bitwise under `compile`, that is
a finding P5 needs before a 4.52-day run, and `[S11].do_not_proceed_if` already says what to do with
it (*"a GPU degradation … recorded as a named gap"*).

---

### WR-66
**GAP-M5-006's pre-registered trigger fired — its two `gpu24` tests ran and passed, and micro-16 was measured at 10.485 GB — and the row its own block promised the running commit would tighten, the ledger state, and two plan documents all stand unmoved.** · MAJOR · S16 · **OPEN** — the row moved 2026-08-04; the ledger half needs node1

> **Re-verified 2026-08-07: the ledger half is unchanged and has acquired a second staleness.**
> `reports/gaps/S12.json`'s GAP-M5-006 still reads `state = "open-not-yet-under-test"` — against two
> tests that ran and passed three days ago — and its `fix` prose now also carries
> `steps_per_epoch (3,014)` and `total_steps (301,400)`, which GAP-RUNS-004's hold-out superseded on
> 2026-08-05 with **2,638** and **263,800**. The entry is a paragraph about a measurement that has
> been taken, describing an epoch that no longer exists. Re-emitting S12 needs node1's `gpu24`.

> **Two of the three loci are closed.** `[S16].peak_vram_gb_max` is **11.533** (micro-16 measured
> 10.484909568 + 10%, the same rule every other VRAM pin here uses), disclosed as a third DEVIATION
> block that states plainly it is a *discharge of a pre-registered instruction* rather than a
> post-measurement move, and `test_gate_thresholds_reference_the_measured_values` now derives it from
> `model.pilot_micro16_peak_vram_gb_adopted` while separately asserting the superseded micro-32 cap
> still re-derives from its own un-edited measurement. `plan/P8-gate/{gates,caveats,objective}.md`
> follow, including GAP-M5-006's own answered decision rule (*"if it exceeds ~180 ms the halving is
> not free"* — measured 115.806 ms, so it is free at 2.6% per example). `epochs_per_day` was
> **deliberately not moved**: 63.57 is `[d]` from micro-32, the shipped micro-16 split measures 61.90,
> that is inside ±15%, and nothing pre-registered moving it — the difference between the two rows is
> exactly that one was ordered in advance and the other was not.
> **What keeps this OPEN:** `reports/gaps/S12.json` still reads `state = "open-not-yet-under-test"`
> with a `fix` calling the two tests *"written … and unrun"*. The ledger is coupled to the committed
> S12 report by `test_the_committed_report_carries_the_gap_ledger_it_was_emitted_from`, and the
> render-only sync that test's docstring describes **is not implemented as a command** — `scoreboard.py`
> offers `emit`, `supersede`, `verify`, `index`, `trailer`, `trailer-check` and nothing else. So the
> ledger moves when S12 is re-emitted from node1, and not before.

`config/gates.toml:1930-1933`, in `[S16.thresholds]`'s first DEVIATION block:

> *"So: the hard bound is the only `[m]` this project has (micro 32), and the micro-16 projection is
> carried beside it as report-only **until it is measured**. GAP-M5-006 is `open-not-yet-under-test`
> and its two `gpu24` tests are written and unrun; **the commit that runs them is the commit that
> tightens this row.**"*

Observed, and the trigger fired on all three of its clauses. (1) Both named tests —
`test_the_pilot_at_micro_16_fits_the_card_with_room_for_an_intruder` and
`test_the_measured_mfu_is_at_most_one_and_in_the_hand_written_band` — **ran in the `gpu24` tier and
passed** in the session that emitted the committed S9 report. (2) The measurement exists:
`config/gates.toml:1947-1949` now carries `pilot_micro16_peak_vram_gb_measured = 10.485` with
*"Step 115.806 ms, 61.90 epochs/day"*, and the block three lines above says so — *"is now MEASURED and
the projection was 1.20x high"*. (3) The row was **not** tightened: `peak_vram_gb_max = 22.318`
(`:1958`) is still the micro-32 bound + 10%, against a run that `configs/pilot40m.toml` launches at
`micro_batch = 16` and that has now been measured to peak at 10.485 GB. Under the block's own +10%
rule the micro-16 bound is **11.53**, so the shipped gate sits **2.13×** above anything the run it
gates can produce. `reports/gaps/S12.json`'s GAP-M5-006 still reads `state:
"open-not-yet-under-test"` and its `fix` still says the two tests *"are written, marked `gpu24`, and
unrun"*; `plan/P8-gate/gates.md:18` and `plan/P8-gate/caveats.md:116-120` restate the same.

The ledger's own decision rule is also answered and unrecorded: *"if it exceeds ~180 ms the halving is
not free and the split is a real trade rather than a free win"* — measured **115.806 ms**, so by
GAP-M5-006's own criterion the halving is free, and `gates.toml` independently prices it at 2.6% per
example. Nothing says so where the gap is read.

A second locus, same subject and worth fixing in the same commit: `[S9]`'s new DEVIATION block says
*"Each tier is timed at the micro-batch its OWN config ships and the previous pin used"* (`:1589`).
That is true of main (config 8, timed 8) and **false of the pilot** — `configs/pilot40m.toml` ships
`micro_batch = 16` and the row is timed at 32. Both `scmd/model/cli.py:687-690` and
`tests/unit/test_model_scmd.py:460-462` state the exception honestly (*"except that the pilot's
`[S9]`/`[S16]` rows were taken at the ladder's 32 and derive from 32"*); only the DEVIATION block
generalises. Given WR-61 was *"the config said 16 and four documents said 8"*, a sentence in
`gates.toml` asserting config-agreement that does not hold for one of two tiers is worth one edit.

Why it matters: `[S16]` is the cheap gate that protects a 3.15-day pilot pair, and its VRAM row cannot
fire for the configuration it gates. Tightening it is **discharging a pre-registration**, not the
post-measurement move WR-20 refuses — the block wrote the instruction down before the number existed,
which is the entire distinction.

**Verify:**
```bash
python -c "
import json
g=[x for x in json.load(open('reports/gaps/S12.json')) if x['id']=='GAP-M5-006'][0]
print('state:', g['state']); print('says unrun:', 'and unrun' in g['fix'])"
grep -n "pilot_micro16_peak_vram_gb_measured\|^peak_vram_gb_max" config/gates.toml
PYTHONNOUSERSITE=1 /home/maxbrain/miniconda3/envs/scmd/bin/python -c "
import json
d=json.load(open('reports/_raw/2026-08-04T141247Z-node1.json'))
print([(r['outcome'],r['tier']) for r in d['results'] if 'micro_16_fits_the_card' in r['nodeid'] or 'measured_mfu' in r['nodeid']])"
```
```
state: open-not-yet-under-test
says unrun: True
2126:pilot_micro16_peak_vram_gb_measured = 10.485    # report-only [m] node1 2026-08-04, adopted stack.
2162:peak_vram_gb_max = 11.533         # micro-16 measured 10.485 + 10% — the split `configs/pilot40m.toml`
2508:peak_vram_gb_max = 13.870         # measured 12.609 + 10%; was 14.863 (13.512 + 10%) unoptimised
```
*(Output re-taken at the twelfth edition. `[S16].peak_vram_gb_max` reads **11.533**, so the threshold
half of this finding is closed as the box above records; the three line numbers moved with
`gates.toml`'s growth. The ledger half is unchanged — `reports/gaps/S12.json`'s GAP-M5-006 still
reads `open-not-yet-under-test` and still says the tests are unrun, on a stage whose re-emit needs
node1's card, which R4 holds.)*
The third command returns `[('passed', 'gpu24'), ('passed', 'gpu24')]`. *(De-`ssh`ed at the
seventeenth edition — [WR-124](#wr-124); output re-taken locally and unchanged.)*

**Close by:** `[S16].peak_vram_gb_max` moved to the micro-16 measurement under the same +10% rule
(11.53), with the micro-32 bound kept visible in the block as every other re-pin here does;
GAP-M5-006 moved off `open-not-yet-under-test` with its 180 ms question answered at 115.806, which
needs an S12 re-emission because the ledger is coupled to the report by test; `plan/P8-gate/`'s two
documents following; and `[S9]`'s "its OWN config ships" sentence carrying the pilot exception the
code already states.

---

### WR-67
**The adopted-stack re-pin reached `config/gates.toml` and `CLAUDE.md` and stopped: the whitepaper, the plan tree's exit criteria, two live `do_not_proceed_if` strings and `[S17]`'s seed-cost argument still quote the superseded calendars.** · MINOR · docs · **CLOSED** (propagation pass, 2026-08-04)

> **Closed by propagating the re-pin, in the shape the project's own rule requires: additions, never
> edits.** `whitepaper.md` §5.4 gains a **third** table — the adopted stack at each tier's own
> micro-batch, plus the micro-16 row — beside the `Lp = 32` and P4 tables, both untouched; §5.2's
> geometry paragraph, §8.1's micro-batch table, §8.1's smoke-cost paragraph, §10's R4 gate paragraph
> and §11's phase table all restate against it, with each superseded figure struck through rather
> than removed (`~~2 × 57.2 h = 4.77 days~~ → 2 × 37.8 h = 3.15 days`). The plan tree follows in
> eight documents — `P8-gate/{objective,gates,caveats}.md`, `P9-main/{objective,gates,caveats,
> grounding}.md`, `P5-train/grounding.md`, `P0-harness/grounding.md`, `P4-model/gates.md`,
> `P3-dataset/objective.md` and `plan.md`'s P8 row. Inside `gates.toml`: `[S16]`'s and `[S18]`'s
> `do_not_proceed_if` strings now say 1.57 and 4.52 days, `[S17]`'s seed-pair cost is re-priced
> 4.8 → **3.15 days**, `[S9]`'s second DEVIATION block states the calendar consequence so
> consequence 3 of the block above it is not read as current, and the 62.58/21.81 paragraph is
> **labelled as the monkeypatch forecast it was** rather than corrected — a pre-registration is
> worth more with its prediction left visible beside the outcome.
> **What is deliberately not closed here is the durable half.** This is the third occurrence of the
> class, and a propagation pass does not stop a fourth. [WR-69](#wr-69) carries the check.

`plan/plan.md`'s rule for the tree, quoted in `tests/unit/test_plan_tree.py:213`: every restated
number *"is a **snapshot**: if it disagrees with the authority, the authority wins and the document
is stale — fix it in the same commit."* `d788b62`'s own `Acceptance:` line says *"every moved
threshold disclosed old-and-new"*.

Observed. `d788b62` touched 16 files and neither `whitepaper.md` nor anything under `plan/` is among
them. So:

* **`whitepaper.md` §5.4's table** (`:795-796`) is still the P4 row — 341.593 / 221.848 ms, 42.0 /
  16.2 epochs/day, **2.38 / 6.19 days** — with no adopted-stack row beside it. The project's rule is
  that a superseded `[m]` gains a new row rather than an edit, so the fix is an addition, not a
  correction. The same figures propagate to `:698`, `:1494`, `:1509`, `:1519`, `:1647` and the P2/P4
  cost table at `:1663-1665` (*"2 × 57.2 h = 4.77 days"*, now 3.15; *"6.19 days"*, now 4.52).
* **The plan tree's exit criteria**, which are what a phase executor reads:
  `plan/P8-gate/objective.md:21` still states **"42.0 epochs/day ± 15%"** and
  `plan/P9-main/objective.md:18` **"16.2 epochs/day ± 10%"**, against `gates.toml`'s 63.57 and 22.13.
  Neither `225.533`, `161.995`, `63.57` nor `22.13` occurs anywhere in `plan/`.
* **Two live `do_not_proceed_if` strings inside `gates.toml` itself**, which the reports emit
  verbatim: `[S16]`'s *"fix it before spending 2.4 DAYS on the pilot … is now 2.38 days"* (`:1877`)
  and `[S18]`'s *"this is the 6.2-day spend"* (`:2055`). Both are now 1.57 and 4.52.
* **`[S17]`'s seed-count argument** (`:2041`), written 2026-08-04 at `0110451` and correct when
  written: *"at ~4.8 days per extra seed pair the difference is real money."* A seed pair is now 3.15
  days. This one is load-bearing — it is the cost side of a decision the block explicitly leaves to
  the maintainer.
* **A prediction left reading as a result.** `[S9]`'s pre-registration paragraph (`:1669-1671`, from
  `786dba1`) says *"the adopted stack takes [S16] 42.0 -> 62.58 … and [S18] 16.2 -> 21.81"*. Those
  were derived from the monkeypatch's 229.1 / 164.3 ms; the realised values are 63.57 and 22.13, in
  the same file, and the paragraph now sits *below* the "SATISFIED 2026-08-04" note that quotes
  225.533. Nothing marks it as a forecast.

Why it matters: this is [WR-53](#wr-53)'s class for the third time — a re-pin landing in `gates.toml`
and not in the documents that restate it — and the guard built for exactly this at `c0aca5a` states
its own reach honestly and cannot reach here:
`test_an_m_figure_the_plan_restates_matches_the_committed_report_it_cites` checks *"the FIVE bare
`key value` restatements the tree currently carries"* and explicitly *"does not read the ± tolerances
in `gates.md`'s tables … figures narrated in words, or any number whose key the prose does not name"*.
Every instance above is one of those three exclusions. The gate values themselves are all correct, so
this is filed MINOR by remedy — closing it changes the record — but the recurrence is the point, and
the durable half is a check that compares plan prose against `gates.toml` **thresholds**, not only
against committed reports.

**Verify:**
```bash
grep -n "2.38 days\|6.19 days\|4.77 days" whitepaper.md | head -12
grep -rn "42.0 epochs/day ± 15%\|16.2 epochs/day ± 10%" plan/
grep -c "225.533\|161.995\|63.57\|22.13" whitepaper.md plan/P8-gate/objective.md plan/P9-main/objective.md
```
```
698:…the pilot's 100 epochs is 2.38 days and main's is 6.19 days…
795:| **pilot** | **47.216M** | 32 | **341.593** | … | **42.0** | **21.946 GB** | **2.38 days** **[d]** |
796:| **main**  | **145.353M** | **8** | **221.848** | … | **16.2** | **13.512 GB** | **6.19 days** **[d]** |
1663:| P2 | pilot-40M + matched AR baseline… | 2 × 57.2 h = 4.77 days, run sequentially [m/d] |
---
plan/P8-gate/objective.md:21:**Exit criteria.** **42.0 epochs/day ± 15%** …
plan/P9-main/objective.md:18:- **16.2 epochs/day ± 10%** — the escape clause on the old pin…
---
plan/P8-gate/objective.md:0
plan/P9-main/objective.md:0
whitepaper.md:0
```
(`plan/plan.md` is excluded from the third command on purpose: since this edition it contains
`63.57` and `22.13` in the pointer paragraph that names this finding, and counting the audit's own
note as propagation would be circular.)

**Close by:** a §5.4 row for the adopted stack added beside the P4 one (never replacing it), the
derived calendars restated wherever the whitepaper and the plan tree carry them, the two
`do_not_proceed_if` strings and `[S17]`'s per-seed cost updated, `[S9]`'s forecast paragraph marked as
a forecast — and, for the durable half, a test that reads `epochs_per_day`, `peak_vram_gb_max` and
`*_step_ms` out of `gates.toml` and fails when a plan document restates a different value, tolerances
included. That check would have caught WR-53 and this in the same run.

---

### WR-68
**The PRE-REGISTRATION CHANGES table says it lists "every gate that has moved, in one place" and does not carry the eight keys the three DEVIATION blocks moved.** · MINOR · process · **CLOSED** (2026-08-04)

> **Closed by the first of the two options below — rows, not a caveat.** `config/gates.toml` gains
> rows **11–13**: the `Lp` 32 → 80 re-pin of `[S9]`'s four rows, the adopted-stack re-pin of the same
> four, and `[S16]`/`[S18]`'s derived keys across both moves plus `[S16]`'s micro-16 tightening. They
> are compressed **by block** rather than by key, because a DEVIATION moves a set of rows for one
> reason and splitting them would lose the reason — the blocks themselves carry the arithmetic. The
> paragraph under the table now also names `SCOREBOARD.md`'s `dev` column as the second register and
> says what it currently reads (`{S3: 1, S9: 2, S16: 3, S18: 2}`), so a reader knows both exist and
> does not have to discover the second one the way this audit did.

`config/gates.toml:187-195`:

> `# PRE-REGISTRATION CHANGES — every gate that has moved, in one place (WORK_REVIEW WR-12, WR-19)`
> … *"Counted independently rather than taken from the numeric thresholds alone: an earlier version
> of this table said 'every pre-registered NUMBER that has moved' and listed three, which missed the
> two changes that matter most."*

Observed. The table has ten rows and none of them is a DEVIATION re-pin. Counted independently, the
DEVIATION blocks now move **eight distinct keys, twice each**: `[S9]`'s `pilot_step_ms`,
`main_step_ms`, `pilot_peak_vram_gb_max`, `main_peak_vram_gb_max` (`Lp` 32→80, then the adopted
stack), and `[S16]`/`[S18]`'s `epochs_per_day` and `peak_vram_gb_max` on the same two occasions —
sixteen moves in all, every one of them visible in an inline `# was …` comment and in a block, and
none in the table that claims totality. The file states no exclusion for them; the paragraph at
`:228-237` explains which rows are removals and why S1's changes are excluded from the *"revisions"*
count in the individual comments, and says nothing about DEVIATIONs.

Narrower than it sounds, and the narrowing is the working thread's good faith: there **is** a second
register, and it is generated rather than remembered — `SCOREBOARD.md`'s `dev` column, built for
WR-26 and fixed for WR-59, counts these blocks and currently reads `{S3: 1, S9: 2, S16: 2, S18: 2}`,
which this audit re-derived independently and confirms. So a reader of the scoreboard does see that
S9 discloses two. What is wrong is the single sentence claiming one place holds everything, which is
literally WR-19's finding (*"the new revisions table says 'every' and lists 3 of 6"*) with different
rows. Filed MINOR: the remedy is one sentence or ten rows, and no gate value is in question.

**Verify:**
```bash
sed -n '187,188p' config/gates.toml
python -c "
import re
t=open('config/gates.toml',encoding='utf-8').read().splitlines()
cur=None;out={}
for i,l in enumerate(t,1):
    m=re.match(r'^\[(S[^\].]+)',l)
    if m: cur=m.group(1)
    if re.match(r'^#\s*DEVIATION',l): out.setdefault(cur,[]).append(i)
print('DEVIATION blocks:', {k:len(v) for k,v in out.items()})"
grep -n "^pilot_step_ms\|^main_step_ms\|^pilot_peak_vram_gb_max\|^main_peak_vram_gb_max\|^epochs_per_day\|^peak_vram_gb_max" config/gates.toml
```
```
# PRE-REGISTRATION CHANGES — every gate that has moved, in one place (WORK_REVIEW WR-12, WR-19)
#
DEVIATION blocks: {'S3': 1, 'S9': 2, 'S16': 2, 'S18': 2}
1592:pilot_step_ms = 225.533           # was 341.906 unoptimised [m]; was 135.7 at Lp = 32. node1 2026-08-04
1593:main_step_ms = 161.995            # was 221.956 unoptimised [m]; was 181.1 at Lp = 32. node1 2026-08-04
1594:pilot_peak_vram_gb_max = 22.318   # measured 20.289 + 10%; was 24.141 (21.946 + 10%) unoptimised
1595:main_peak_vram_gb_max = 13.870    # measured 12.609 + 10%; was 14.860 (13.509 + 10%) unoptimised
1955:epochs_per_day = 63.57            # [d] from S9's 225.533 ms [m] node1 2026-08-04, adopted stack.
1957:epochs_per_day_tol_frac = 0.15
1958:peak_vram_gb_max = 22.318         # measured 20.289 + 10%; was 24.141 (21.946 + 10%) unoptimised
2105:epochs_per_day = 22.13            # [d] from S9's 161.995 ms [m] node1 2026-08-04, adopted stack.
2107:epochs_per_day_tol_frac = 0.10
2108:peak_vram_gb_max = 13.870         # measured 12.609 + 10%; was 14.863 (13.512 + 10%) unoptimised
```
Every one of those ten lines carries a `# was …` and none of them is a row in the table two thousand
lines above.

**Close by:** either the table gaining the DEVIATION re-pins as rows (with their `from -> to` and the
measurement that moved them, which the blocks already state), or its header sentence naming the
`dev` column as the other half — *"every gate moved outside a DEVIATION block; the blocks are counted
in `SCOREBOARD.md`'s `dev` column"* — so the claim of totality is true as written. The first is
better: a reader looking for "what moved" should not have to know that two registers exist.

---

### WR-69
**Nothing compares plan prose against `config/gates.toml` thresholds — WR-50's guard reads committed reports only, and by its own statement cannot see a ± tolerance or a figure narrated in words.** · MINOR · process · **CLOSED** (2026-08-04)

> **Closed by `test_a_gate_threshold_the_plan_restates_matches_config_gates_toml`, and the way it
> was validated is worth more than the test.** Its first draft **passed and was checking nothing**:
> the pattern required `**63.57**` with a closing `**` before the unit, and the tree writes
> `**63.57 epochs/day ± 15%**` with the unit inside the bold span, so it matched zero restatements
> and went green. That was caught by *perturbing `plan/P8-gate/objective.md` back to the pre-re-pin
> `42.0` and finding the test still green* — **a structural test that has never been seen to fail is
> a claim, not a check**, and this file has said so about other people's tests.
> The shipped version is perturbation-tested against **all three** shapes the tree uses, each
> reverted immediately after:
>
> | perturbation | what the check says |
> |---|---|
> | `P8-gate/objective.md` 63.57 → 42.0 | `restates epochs_per_day = 42.0` |
> | `P8-gate/gates.md` 11.533 → 24.141 | `restates peak_vram_gb_max = 24.141` |
> | `P9-main/gates.md` 22.13 → 16.2 | `restates epochs_per_day = 16.2` |
>
> Those are literally WR-53's and WR-67's live instances, so the check demonstrably catches the class
> it was written for. It is **scoped to `objective.md` and `gates.md`** — the documents `plan.md`'s
> own table says answer *"what property must hold when I stop"* and *"how is this stage judged"*.
> `caveats.md` and `grounding.md` are excluded on principle, not convenience: their job is
> provenance, every re-pin here is disclosed old-and-new, and running the check over `caveats.md`
> flagged *"`[S18]` carried the DEVIATION block: 16.2 epochs/day"* — a correct sentence about what
> P4 landed. A check that polices history is a check that will be silenced.

Opened 2026-08-04 as the durable half of [WR-67](#wr-67), which was closed by propagation. The class
has now recurred three times — WR-49 (§5.2 stale after S8b), WR-53 (`[S16]`/`[S18]` unvisited by P4's
re-pin), WR-67 (the plan tree and the whitepaper unvisited by the adopted stack's) — and each time
the remedy was a pass over the documents, which is exactly the remedy that does not prevent a fourth.

`plan/plan.md`'s authority table says a threshold's authority is `config/gates.toml` and nothing else,
and its rule for the tree is that a restated number *"is a **snapshot**: if it disagrees with the
authority, the authority wins and the document is stale — fix it in the same commit."* Two checks
exist and neither reaches thresholds. `test_an_m_figure_the_plan_restates_matches_the_committed_report_it_cites`
(the WR-50 half, `c0aca5a`) compares plan prose against `reports/*.json`, and states its own reach
with unusual honesty: *"It does not read the ± tolerances in `gates.md`'s tables (those are
thresholds and `test_gates_*.py` owns them), figures written as fractions … figures narrated in
words, or any number whose key the prose does not name."* But `test_gates_*.py` reads `gates.toml`
against `schemas.MEASURED` — it never opens a plan document. So the sentence *"those are thresholds
and `test_gates_*.py` owns them"* describes a division of labour in which the plan-side half is
owned by nobody, and WR-67's live instances sat in precisely that gap: `plan/P8-gate/objective.md`'s
`42.0 epochs/day ± 15%` against a `gates.toml` reading 63.57.

Narrow, and worth saying so: the gate values themselves were never wrong, `reports/SCOREBOARD.md` and
`gates.toml` remained authoritative throughout, and the honesty controls worked as designed at every
point where a *number* was in question. What is missing is one check on the *documents*.

**Verify:**
```bash
grep -rn "does not read the ± tolerances" tests/unit/test_plan_tree.py
grep -rn "read_text\|open(" tests/unit/test_gates_*.py | grep -c plan
```
```
tests/unit/test_plan_tree.py:223:    `eval.gold_oracle_pass1` 1.000000 twice in `plan/plan.md`. It does not read the ± tolerances in
0
```
Zero: the two `gates` tests that read a file read `config/gates.toml` and `scmd/data/distractors.py`.
The only `plan/` string in that directory is a docstring citation at `test_gates_s8b_scope.py:6`.

**Close by:** a test that reads `epochs_per_day`, `epochs_per_day_tol_frac`, `peak_vram_gb_max` and
the `*_step_ms` pins out of `gates.toml` and fails when a `plan/**/*.md` line restates a different
value for the same named key — tolerances included, since a `± 15%` is where two of the three
instances lived. The pattern is narrow enough to be reliable (`**<value> epochs/day ± <tol>%**` and
the `| key | value |` rows in each phase's `gates.md`) and the floor trick WR-50's test already uses
keeps the reach from silently decaying to zero. It would have caught WR-53 and WR-67 in the same run,
which is the test of whether it is worth writing.

---

## Two reds, one decision surface — what P4's entry has to weigh

Not findings. `23c2f70` and `a96f2e5` recorded both red rows correctly and deferred the *decision*
to P4's entry, which is right. This section is the audit's contribution to that decision: three
derivations that are checkable now and that neither ledger currently carries. Everything below is
re-derived from committed fixtures and node1 artifacts; the commands are at the foot.

### 1 · GAP-M2-011 has a closed form, so the "derive its bound" branch is already costed

The ledger offers two branches at P4: gate the drawn distribution and report the realised one, or
*"keep the realised row and derive its bound from the measured raise rate rather than from a
binomial that assumes no raising happens."* The second branch is cheaper than it looks, because the
bound is not merely derivable from a measured rate — it is a **closed form in one corpus property**.

`choose_k` draws `K` uniformly from `{8, 16, 32, 64}` and §3's sufficiency guarantee raises it to the
smallest rung that fits `|gold|`. Writing `a = P(|gold| ≤ 8)`, `b = P(8 < |gold| ≤ 16)`,
`c = P(16 < |gold| ≤ 32)`, `d = P(|gold| > 32)`, the realised law is exactly

```
P(8) = a/4        P(16) = (a+2b)/4        P(32) = (a+b+3c)/4        P(64) = (1+3d)/4
```

so every deviation is fixed by the gold-size tail, and the **maximum** one is always K=8's deficit:

```
E[k_freq_maxdev] = P(|gold| > 8) / 4
E[raises] / N    = [P(>8) + P(>16) + P(>32)] / 4
```

Measured over `corpus_v2` by joining the shard's `decls.txt` to `deps_v3` (192,836 examples, the
13,915 unmatched treated as `|gold| ≤ 8`): `P(>8) = 0.050452`, `P(>16) = 0.010952`,
`P(>32) = 0.000539`. The two predictions and the two measurements:

| | predicted | measured on `corpus_v2` | gap |
|---|---|---|---|
| `k_freq_maxdev` | **0.012613** | **0.012705** | 0.000092 — inside `k_drawn_maxdev`'s own 0.000545 |
| raises | **2,986** | **3,006** | 0.66% |

Three consequences worth having in front of the decision. **(a)** The current bound was never
satisfiable: 0.0041 would require `P(|gold| > 8) < 0.0164`, and mathlib's dependency tail is 3.1×
that. S8's 0.003869 was not the gate working, it was `P(>8) = 0.0155` on the pre-join corpus — the
join raised the tail, not the sampler's error. **(b)** The honest swap and the derived bound are not
equally informative. Gating `k_drawn_maxdev` alone tests the sampler and stops testing the raise
path entirely; gating `k_freq_maxdev` against `P(|gold|>8)/4 ± 3σ` tests **both**, and fires if
`choose_k` breaks, if the raise logic breaks, *or* if the dep-size tail moves away from the ledgered
value — which is exactly what happened between S8 and S8b and what nothing caught. **(c)** It is
free: `P(|gold| > 8)` is a property of `deps_v3` and the emitted decl list, computable with no
assemble pass, no Lean and no GPU, in about 90 seconds.

### 2 · GAP-M2-012's shortfall is coupled to S7c, and the coupling points the same way

The two open problems have been reasoned about separately. They are the same population seen twice,
and `tests/fixtures/slot_closure.json` already holds the number that connects them: **`sibling` is
the tier with near-gold slot resolvability.**

| tier | witness resolvable (minted) | type resolvable (hypothesis) |
|---|---|---|
| gold | 0.9977 | 0.9869 |
| **sibling** | **0.9974** | **0.9778** |
| retrieval_hard | 0.6486 | 0.7444 |
| random | 0.1794 | 0.2726 |

The reason is structural and is S7c's own: a same-file premise is inside the target's import closure
by construction, which is precisely what the header env requires. So `_redistribute` — correctly, by
its own stated rule, hardest-first — moves the sibling shortfall onto **the tier with the worst
closure rate but one**. Per distractor slot, that takes expected resolvability from the nominal
mixture's 0.688879 to the realised mixture's 0.669201, a loss of 0.019678; compounded over 64 slots
the per-example usability falls by a factor of **6.39×** on the minted substrate and **3.08×** on the
hypothesis substrate. (Ratios, which are robust; the per-example figures of record stay the
fixture's 2.427e-13 / 7.944e-10, which allocate slots per K rather than i.i.d.)

That does not change any decision by itself — 2.4e-13 and 3.8e-14 are both dead. What it changes is
the **ranking of the repair options**, because one of them is the only change that helps both:

- **Widening `sibling` to the target's import neighbourhood** (same module ∪ modules in its import
  closure at distance 1) is the one definition that scales with K *and* keeps every drawn slot in
  closure. The machinery exists: S7c already built the module graph and reports that 24,334 of
  24,844 Mathlib→Mathlib edges are `public import`
  (`slot_closure_visibility_upper_bound_report_only`). It would raise the ceiling above 0.250196 —
  a file's imports carry one to two orders more declarations than the file — and it moves Track B's
  usability number *up* while it does so.
- **Reordering the draw** so `sibling` precedes `retrieval_hard` is bounded and should not be
  proposed as a fix: `sibling_supply.py`'s own ceiling puts the ban cost at 0.203288 − 0.1938 =
  **0.009488**, 16.9% of the miss. Worth taking if the widening lands anyway; not worth taking alone.
- **Re-weighting the endpoint to what mathlib supplies** is the WR-20 move unless the *rule* is
  pre-registered first — the shape `[S8b]`'s `lp_ladder` used, and the reason that ladder is the
  precedent to copy here.

### 3 · The tier has two incompatible definitions in the project's own record

`references/notes/karpukhin2020dpr.md` maps SCMD's tiers onto DPR's negatives one-to-one, and puts
`sibling` opposite DPR's **type (3): "Gold: positive passages paired with other questions which
appear in the training set"** — not "same document". `whitepaper.md:810` defines it structurally:
*"same file / same namespace — shared vocabulary, no topic shortcut"*.

These are different tiers. DPR's gold-of-other-queries draws from the **cited-premise universe**
(110,181 names, 100,853 with types) and is therefore unbounded in K; the whitepaper's is a locality
predicate and is O(file size) in K — 15.7 cited premises per mathlib file against a demand of ~15.4
slots at K=64. **A mixture specified as a fraction of K is only satisfiable by pools that scale with
K, and `sibling` is the one tier that does not.** That is the root of GAP-M2-012, and it is a
specification defect in §7.1 rather than a fact about mathlib — the fact about mathlib is only the
constant.

The `sibling_supply.py` ceilings measure the whitepaper's reading, correctly, since that is what the
code implements. Before P4 chooses a number, it is worth recording which of the two tiers §7.1 meant:
the DPR reading dissolves the shortfall by construction, at the cost of the *"no topic shortcut"*
property that is the tier's stated purpose — and `qu2021rocketqa`'s row in `SOLUTIONS.md` already
warns that the two failure directions trade against each other. The import-neighbourhood proposal
above is a middle reading: locality preserved, supply unbounded in K.

**Verify (all three):**
```bash
ssh node1 'cd ~/LeanDLLM && PYTHONNOUSERSITE=1 ~/miniconda3/envs/scmd/bin/python' <<'PY'
import json, sys
from collections import Counter
sys.path.insert(0, ".")
from scmd.common.paths import load_host_config
root = load_host_config().data_root
mult = Counter(l.strip() for l in open(root/"shards"/"corpus_v2"/"decls.txt") if l.strip())
sizes = Counter()
for line in open(root/"corpus"/"deps_v3"/"deps.jsonl"):
    for d in json.loads(line).get("decls", []):
        if d.get("full_name") in mult:
            sizes[len(set(d.get("deps", [])))] += mult[d["full_name"]]
N = 192836
g8 = sum(v for k, v in sizes.items() if k > 8)
g16 = sum(v for k, v in sizes.items() if k > 16)
g32 = sum(v for k, v in sizes.items() if k > 32)
print("P(>8)", round(g8/N, 6), "P(>16)", round(g16/N, 6), "P(>32)", round(g32/N, 6))
print("predicted maxdev", round(g8/N/4, 6), "predicted raises", round((g8+g16+g32)/4))
PY

python -c "
import json
f=json.load(open('tests/fixtures/slot_closure.json'))['tiers']
wn={'random':.10,'sibling':.25,'retrieval_hard':.65}; wr={'random':.1003,'sibling':.1938,'retrieval_hard':.706}
for col in ('witness_resolvable','type_resolvable'):
    a=sum(wn[t]*f[t][col] for t in wn); b=sum(wr[t]*f[t][col] for t in wr)
    print(col, round(a,6), round(b,6), 'ratio^64 =', round((b/a)**64, 4))
"

grep -n "Gold: positive passages" references/notes/karpukhin2020dpr.md; sed -n '810p' whitepaper.md
```

---

### WR-70
**The two decisions the plan keys to S16 did not land, and the escalation clause written for exactly that case is unexercised.** · MAJOR · S16 · **OPEN**

`plan/P8-gate/objective.md` §S16, under the heading *"Two deferred decisions land at S16, keyed"*:

> 1. **The BM25 `k1`/`b` re-decision against verified pass@1** (GAP-M2-002's deferral). Mean rank was
>    the only objective available before a model existed; pass@1 is the objective it was a proxy for.
>    **If the smoke's pass@1 is too weak to separate the grid, the decision escalates to S17's full
>    campaign — and the report says so** rather than silently picking.
> 2. **The `retrieval-hard` false-negative sampling, per `k1`** (`qu2021rocketqa`). The instrument is
>    the surviving battery: run it on `TARGET` with the distractor substituted for the gold premise; a
>    success is a demonstrated false negative. **Sample the rate, do not filter on it.**

Observed. The committed `reports/S16-runs-runs.json` contains **zero occurrences** of `bm25`, `k1`,
`retrieval`, `rocketqa` or `escalat`. `[S16.thresholds]` gained four keys in these 32 commits
(`pass1_probe_targets`, `pass1_probe_draws`, `pass1_probe_split`, `pass1_train_control_report_only`)
and none of them is either decision. `reports/gaps/S7.json`'s GAP-M2-002 still reads
`open-measured-at-S7` with `blocks: []` — so the deferral is held by no ledger either. Classified by
pass 4: both clauses are **absent** — not gated, not report-only, and not recorded as escalated.

**And one file states the second one in the present tense.** `scmd/eval/diagnostics.py:85`:
*"false-negative rate is what makes that reading safe. **S16 samples it per `k1`.**"* That is WR-36's
class — a control asserted as built against code that does not do it — now inside the module whose
docstring a later reader will trust when interpreting `premise_precision`.

Why it matters, and it is not the BM25 grid. Escalating is very probably the *right* substantive
call: 86 of 800 verified proofs at 20 epochs cannot separate a 50-cell grid, which is precisely the
case the plan's escape clause anticipates. The defect is that the clause says **the report says so**
and the report says nothing, so the difference between "we looked and the signal was too weak" and
"nobody ran it" is not recoverable from the evidence chain — which is the whole property WR-11
established and the reason the clause was written in that shape. The second decision is not a record
gap at all: the per-`k1` false-negative sample was never taken, and `qu2021rocketqa`'s point is that
it bounds how §9's `premise_precision` may be read, which is an S17 input.

**Verify:**
```bash
python -c "import json; t=json.dumps(json.load(open('reports/S16-runs-runs.json'))).lower(); print({k: t.count(k) for k in ('bm25','k1','retrieval','rocketqa','escalat')})"
grep -n "S16 samples it per" scmd/eval/diagnostics.py
python -c "import json; print([(e['id'], e['state'], e['blocks']) for e in json.load(open('reports/gaps/S7.json')) if e['id']=='GAP-M2-002'])"
```
Returns `{'bm25': 0, 'k1': 0, 'retrieval': 0, 'rocketqa': 0, 'escalat': 0}`, the docstring line, and
`[('GAP-M2-002', 'open-measured-at-S7', [])]`.

**Close by:** either the S16 report carrying the escalation the plan's clause names — with the
pass@1 count that makes "too weak to separate the grid" a measurement rather than an opinion — or
GAP-M2-002's ledger moving to a state that names S17 as the owner and `blocks` saying so; and
`scmd/eval/diagnostics.py:85` restated in the tense that matches the code. The false-negative
sampling is work, not a record, and belongs wherever the maintainer decides it is affordable.

---

### WR-71
**R4's pre-registration guard cannot fire on node1, and the gate arm itself is not a gate run.** · MAJOR · S17 · **OPEN**

`plan/P8-gate/objective.md` §S16: *"**Pre-register R4 here.** Three `comparison` rows committed with
`declared_at` set **before the runs finish**. `inconclusive` is a first-class verdict."* And
`scmd/train/metrics.py:1385`, stating why the check is re-run at decision time:

> Re-checking that `declared_at` precedes both runs' `finished_at` at DECISION time is not
> redundant: `declare_comparison` can only see the runs that existed when it ran, and this is
> the moment where a rule written after the fact would be used.

**The three rules are genuinely pre-registered, and that part is sound.** node1's store holds
`r4_pass1_file`, `r4_pass1_temporal` and `r4_pass1_novel_premises`, declared
`2026-08-05T22:23:13Z` at `declared_git_sha f7f6a87`, naming arms `s17-pilot40m-scmd` /
`s17-pilot40m-ar`, with `rule_json` carrying `mcnemar_p_max 0.01`, `pass1_gap_pp_min 2.0`,
`n_theorems_min 1000`, `n_samples 64`, `denoise_steps 32` — declared **10 seconds before** the SCMD
arm's run row was created.

**But the mechanism that is supposed to guarantee that ordering is inert.** Both refusals are
conditioned on a column nothing writes:

- `metrics.py:1360` — `if row is not None and row.finished_at is not None:` (declare)
- `metrics.py:1403` — `if r is not None and r.finished_at is not None and utc_epoch(...) < declared:` (decide)

`finished_at` is set only by `_apply_status`, reached only from `finish_run`, and `run.py:1336`
declines to call it by design: *"NOT `finish_run` — `ExecStopPost=finalize` writes the terminal
status"*. **No scmd systemd unit exists on node1** (`systemctl --user list-units --all | grep -c
scmd` returns `0`), so nothing has ever called it. Every one of the eight runs in the store except
the one that *crashed at startup* reads `status='running'`, `finished_at=NULL` — including
`s17-pilot40m-scmd`, which completed all 100 epochs at 12:16:34Z today. A rule declared after that
run's curves were fully visible would have been accepted by both checks without a word.

**The same run carries `is_gate = 0`.** `--gate` is documented as *"R4-grade: refuses a dirty tree, a
synthetic corpus and an unnamed card"*, and it was not passed, so none of the three refusals ran on
the arm R4's verdict will be computed from. Here they would all have passed anyway — `git_dirty = 0`,
`corpus_id 9831f3a0…`, a named 4090 — so this is a missing guarantee rather than a wrong number. The
AR arm launched at 12:37:25Z has `is_gate = 0` too.

Why it matters. R4 is the project's kill gate and its credibility is *entirely* the claim that the
decision rule was fixed before the numbers existed. That claim is currently true and unfalsifiable
from the artifacts: it rests on two timestamps in a sqlite file, with the check that was built to
enforce it structurally unable to. This is WR-38's shape — a clause binding only where someone
separately did the right thing — one module along, on the one comparison that matters.

**Verify:**
```bash
grep -n "finished_at is not None" scmd/train/metrics.py
grep -n "NOT .finish_run." scmd/train/run.py
systemctl --user list-units --all 2>/dev/null | grep -c scmd
for u in $(systemctl --user list-units --all --plain --no-legend 2>/dev/null | awk '/scmd/{print $1}'); do
  printf '%-32s ExecStopPost=[%s]\n' "$u" "$(systemctl --user show "$u" -p ExecStopPost --value)"
done
PYTHONNOUSERSITE=1 /home/maxbrain/miniconda3/envs/scmd/bin/python -c "
import sqlite3
c=sqlite3.connect('file:/data/scmd/metrics.sqlite3?mode=ro',uri=True)
rows=list(c.execute('SELECT run_id,is_gate,status,finished_at FROM run ORDER BY created_at'))
print('runs', len(rows), '| running+NULL', sum(1 for r in rows if r[2]=='running' and r[3] is None))
for r in rows:
    if r[1]: print('  is_gate:', r)"
```
```
7
scmd-extract-v3d.service         ExecStopPost=[]
scmd-s11.service                 ExecStopPost=[]
scmd-s24-gate.service            ExecStopPost=[]
scmd-s24-one.service             ExecStopPost=[]
scmd-s9.service                  ExecStopPost=[]
scmd-sweep-v3d-2.service         ExecStopPost=[]
scmd-sweep-v3d.service           ExecStopPost=[]
runs 19 | running+NULL 16
  is_gate: ('s18-main150m', 1, 'running', None)
  is_gate: ('s29-main150m', 1, 'running', None)
```
*(De-`ssh`ed and STRENGTHENED at the seventeenth edition — [WR-124](#wr-124). The bare unit count was
the misleading limb: it now returns **7** and reads as "units exist", so the `ExecStopPost` loop is
added beside it. All seven are transient `systemd-run` scratch units, all failed, none a training
unit, and every one has an EMPTY `ExecStopPost` — so nothing on this box writes `finished_at`.)*
The grep returns `1360` and `1403`; the unit count is `0`; seven of eight rows read
`'running', None`.

*(Drift note, fifteenth edition — the mechanism holds and the third command's output does not.* The
unit count is now **5 or 6**, not 0: `scmd-s18`, `scmd-s9`, `scmd-s11`, `scmd-s24-gate`, `scmd-s24-one`
and, until it was collected at 08:06, `scmd-sweep-v3c-resume`. **Every one is a transient `systemd-run`
unit and `systemctl --user show <u> -p ExecStopPost --value` is empty for all five**, so nothing writes
`finished_at` and the finding stands unchanged: the store now holds **15** runs, of which **12** read
`status='running', finished_at=NULL`, including both completed R4 arms at step 263,800 and the live
`s18-main150m`. The one thing that did move in the finding's favour: `s18-main150m` is the first run
with `is_gate = 1`, so `--gate`'s three refusals applied to it. Four of those units are also
[WR-105](#wr-105).*)

**Close by:** the R4 arms running under the unit that calls `ExecStopPost=finalize` (or `run.py`
finalising on a clean exit), so `finished_at` exists and both checks bind; and the arms launched with
`--gate` so the R4-grade refusals actually execute. **Cheap now and not later** — the AR arm is a few
hundred steps into 263,800, and restarting it costs minutes. If the maintainer prefers not to touch a
live arm, the alternative that costs nothing is a committed copy of the three `rule_json`/`rule_sha`
rows with their `declared_at`, so the pre-registration is auditable from the repo rather than from a
host.

---

### WR-72
**The fourth `epochs_per_day` re-pin moved the row and left every calendar derived from it, including the stop clause that quotes one.** · MINOR · docs · **OPEN**

`config/gates.toml` `[S16.thresholds]`, the DEVIATION block landed 2026-08-05:

> DEVIATION — `epochs_per_day` re-derived 63.57 -> 72.62, 2026-08-05, in the SAME COMMIT as the
> split that changes its denominator. … `epochs_per_day = 63.57 x 192,836 / 168,807 = 72.62`

The re-pin is exemplary in itself: taken **while the row still passed** (72.62 sat inside the old
band by 0.67%), disclosed old-and-new, arithmetic shown, and propagated into the two plan documents
WR-69's guard reads. What did not move is everything the row is a numerator of.

Observed at HEAD. The pilot's 100-epoch calendar is `100 / 72.62 = 1.377 days`, the pair
`2.75 days`; both remain published as **1.57** and **3.15**:

- `config/gates.toml:1970` — `[S16].do_not_proceed_if`: *"fix it before spending **1.57 DAYS** on the
  pilot … 1.57 days is the adopted stack at **63.57 epochs/day**"*. The stop clause quotes, as its
  reason to care, a rate the same file no longer pins.
- `plan/plan.md:109`, the P8 state cell: *"the **1.57-day** pilot and the matched-AR arm sequentially
  (**3.15 days** for the pair)"*.
- `whitepaper.md:701`, `:846`, `:853`, `:1571`, `:1699`, `:1716`; `CLAUDE.md:651`, `:794`, `:822`;
  `configs/pilot40m.toml:105-106`; `configs/base.toml:125`;
  `references/gpu/notes/optimizations.md:196`; `references/gpu/OPEN.md:227`.

**Not all of these are the same kind of statement, and the distinction narrows the finding.**
`whitepaper.md` §5.4's table and the `configs/` and `references/gpu/` comments state a `[d]` from a
named ms/step **over a named shard** — `1.57 days` genuinely is `100 / 63.57` over 192,836 rows, so
they are correct arithmetic about a superseded epoch, and this project's own rule is that such a
figure gains a new row rather than being edited. The two that are simply **stale** are the ones that
say what the *next* run costs: `[S16].do_not_proceed_if`, which exists to price a mistake before it
is made, and `plan/plan.md`'s P8 cell, which tells whoever starts P8 what they are committing to.
- **And the S17 incident commit's own argument.** `790e2fa` reasons *"R4's pair needs **75.6 h** from
  a machine that failed at 33"* — 75.6 h is `200 / 63.57` days — in a commit whose headline
  measurement is that one arm ran 32.58 h for 96 of 100 epochs.

**The completed arm now settles it as a measurement rather than a derivation.** `s17-pilot40m-scmd`
finished 100 epochs at 12:16:34Z: `wall_s` 116,606.58 s before the fault plus 4,912.78 s after the
resume = **121,519 s = 33.76 h = 1.41 days**, so the sequential pair is **67.5 h = 2.81 days**. The
published 3.15 days overstates R4's calendar by 12%.

Why it matters, given the direction is favourable. The whole point of `[S16]`'s clause is to price a
mistake before it is paid for; a clause that misprices it by 12% in the *safe* direction is not
dangerous, but it is the fourth instance of WR-49 → WR-53 → WR-67's class, and it is the first to
appear **inside `config/gates.toml`**, the file the authority table names as winning on thresholds.
WR-69's guard cannot see it on two counts, both by construction: a calendar in days is a `[d]` of a
`[d]` with no threshold key, and the guard's glob is `plan/**/objective.md` + `plan/**/gates.md`,
which does not include `plan/plan.md`.

**Verify:**
```bash
grep -n "^epochs_per_day" config/gates.toml
grep -n "1.57 DAYS" config/gates.toml
grep -rn "1\.57\|3\.15 days" plan/plan.md | head -3
ssh node1 '~/miniconda3/envs/scmd/bin/python -c "
import sqlite3
c=sqlite3.connect(\"file:/data/scmd/metrics.sqlite3?mode=ro\",uri=True)
q=lambda s,*a: list(c.execute(s,a))[0]
pre=q(\"SELECT MAX(wall_s) FROM step_metric WHERE run_id=? AND step<=253248\",\"s17-pilot40m-scmd\")[0]
post=q(\"SELECT MAX(wall_s) FROM step_metric WHERE run_id=? AND step>253248\",\"s17-pilot40m-scmd\")[0]
print(\"total_s\", pre+post, \"= h\", (pre+post)/3600, \"= days\", (pre+post)/86400)
"'
```
**Close by:** the two live statements re-priced from 72.62 — `[S16].do_not_proceed_if` and
`plan/plan.md`'s P8 cell — with the completed arm's measured **33.76 h** stated beside the derivation
as the `[m]` it now is; the `[d]` tables gaining a row rather than an edit, in the shape §5.4 already
uses for its three throughput generations; and, for the durable half, WR-69's guard extended to
`plan/plan.md` or a check that a calendar restated in days agrees with `100 / epochs_per_day`.

---

### WR-73
**The PRE-REGISTRATION CHANGES table stops one move short, one day after WR-68 closed it — and its own `dev` parenthetical is stale.** · MINOR · process · **OPEN**

`config/gates.toml`, immediately under the table:

> ROWS 11-13 WERE ADDED 2026-08-04 (WORK_REVIEW WR-68), AND THE OMISSION THEY FIX IS THIS TABLE'S
> OWN RECURRING ONE. … There ARE two registers and the second is generated rather than remembered:
> `SCOREBOARD.md`'s `dev` column counts these blocks per stage from the raw text and currently reads
> `{S3: 1, S9: 2, S16: 3, S18: 2}`.

Observed. Exactly one commit later (`f7f6a87`, 2026-08-05) two new `DEVIATION` blocks landed and
three thresholds moved — `[S16].epochs_per_day` 63.57 → **72.62** and `[S18]`'s 22.13 → **25.28** —
and neither register followed. Row 13 still ends at `-> 63.57` and `41.9 -> 16.2 -> 22.13`; there is
no row 14. And the generated count the paragraph quotes as its own control now disagrees with it:
`_gate_deviations()` returns `{'S3': 1, 'S9': 2, 'S16': 4, 'S18': 3}`, which is also what
`SCOREBOARD.md`'s S16 row prints (`dev` = 4).

Why it matters. This is WR-19 → WR-68's defect a third time, and the third recurrence is the
argument: each remedy has been a pass over the table, and a pass is what does not prevent the next
one. The narration is the sharper half — hard rule 4 of this review's own skill exists because
`gates.toml` counts its own revisions, and here it does so against a number a function computes,
which makes the staleness checkable and therefore worth a check rather than a paragraph.

**Verify:**
```bash
python -c "import sys; sys.path.insert(0,'tools'); import scoreboard as sb; print(sb._gate_deviations())"
grep -n "currently reads" config/gates.toml
grep -n "| 13| S16" -A 6 config/gates.toml
```
The first returns `{'S3': 1, 'S9': 2, 'S16': 4, 'S18': 3}`; the second quotes `{S3: 1, S9: 2, S16: 3,
S18: 2}`; the third shows row 13 ending at 63.57 / 22.13 / 11.533.

**Close by:** row 14 for the 2026-08-05 hold-out re-pin, and the parenthetical either updated or —
better, since it will go stale again — replaced by a sentence pointing at `_gate_deviations()` and a
test asserting the table has one row per `DEVIATION` block. The latter is the only version of this
that closes the class rather than the instance.

---

### WR-74
**`reports/gaps/S17.json` is read by no test, and it contradicts `reports/gaps/S16.json` on the same gap id.** · MINOR · process · **OPEN**

`tests/unit/test_reports_gap_prose.py`, `test_the_committed_report_carries_the_gap_ledger_it_was_emitted_from`:

> `reports/gaps/<stage>.json` is the hand-maintained source; the report embeds a copy at emit
> time. … An edited ledger must be propagated … in the same commit that edits it. This makes the
> drift a red test instead of an audit finding.

Observed. The test is driven by reports, not ledgers — `for jp in sorted(REPORTS.glob("S*.json"))`,
then `ledger = REPORTS / "gaps" / f"{stage}.json"`, `if not ledger.exists(): continue`. There is no
`reports/S17-*.json`, so the S17 ledger is never reached. `test_measure_ledger_coverage.py` maps
`$data_root` artifact directories to stages and there is no `s17_v1`, so it does not reach it either;
`grep -rn "gaps/S17\|S17.json" tests/ tools/ scmd/ Makefile` returns nothing at all. The file
therefore carries two `major` entries — GAP-RUNS-008 (the missing-gold corpus scan) and GAP-RUNS-004
— under no check of any kind.

**The contradiction is deliberate and disclosed, which is why this is MINOR.** GAP-RUNS-004 appears
in `reports/gaps/S16.json` as `open-blocks-S17` (frozen there because the committed S16 report embeds
it) and in `reports/gaps/S17.json` as `fix-landed-at-S17`, and the S17 entry's own summary explains
the split: *"S16's ledger carries the entry as it stood when S16 was emitted … this is the closing
record."* That is the right call. What is missing is any control over it: nothing asserts that a gap
id appearing in two ledgers has one live state and one frozen one, and nothing asserts that a ledger
file corresponds to a stage that will emit.

Why it matters. The gap ledger is the project's only sanctioned record of a known defect, and its
integrity currently rests on a test that reaches a ledger *through* a report. A stage that files
gaps before it emits — which is exactly what S17 is doing, correctly, so that GAP-RUNS-008 is on the
record before pass@1 is read — is the case that test cannot see.

**Verify:**
```bash
grep -rn "gaps/S17\|S17.json" tests/ tools/ scmd/ Makefile
python -c "
import json
for f in ('reports/gaps/S16.json','reports/gaps/S17.json'):
    print(f, [(e['id'], e['state']) for e in json.load(open(f)) if e['id'] == 'GAP-RUNS-004'])
"
ls reports/ | grep -c '^S17'
```
The first is silent; the second prints `open-blocks-S17` and `fix-landed-at-S17`; the third prints
`0`.

**Close by:** a check that walks `reports/gaps/*.json` rather than `reports/*.json` — every entry's
`test:` path resolving (all ten currently do, see the sound section), every `id` appearing in at most
one ledger with a live state, and a ledger whose stage has no report being allowed but named.

---

### WR-75
**The generated report boilerplate claims a training run refuses a dirty tree; only a `--gate` run does, and the S16 report's own AR rows come from a dirty-tree run.** · MINOR · S16 · **OPEN**

`tools/scoreboard.py:413`, emitted into every report whose tree was dirty:

> Tree was dirty at generation time. Expected for a stage report: the code this report describes is
> staged, not yet committed. **A *training* run refuses a dirty tree instead, since its numbers
> would be attributable to no commit.**

Observed. `metrics.py:1024` — `if gate and prov.git_dirty:` — and the message beside it says the
opposite of the boilerplate in its last sentence: *"A non-gate run records git_dirty=1 and
proceeds."* `run.py:905` states the doctrine correctly too: *"`git_dirty` is RECORDED for every run
and REFUSED only for a gate one"*. So the refusal is real and narrow, and the boilerplate
generalises it.

**And the generalisation is live in the report that carries it.** `s16-ar-lr3e4` — the matched AR
arm whose numbers are the committed report's `run.ar_epochs_per_day`, `run.ar_peak_vram_gb`,
`run.ar_grad_norm_settled` and `run.ar_ptr_frac_pred` rows — is recorded `git_dirty = 1` at
`git_sha 9e9b1ef`. A reader who takes the blockquote at face value concludes those four rows came
from a committed tree; they did not, and the store is the only place that says so.

Why it matters, and why MINOR rather than MAJOR. Nothing is wrong with the *run*: a non-gate smoke
arm from a dirty tree is exactly what the doctrine permits, and the store recorded it honestly. What
is wrong is a generated sentence that upgrades a conditional guarantee into an unconditional one, in
the one place every report shows it. Closing it changes the record, not the work — which is the
severity test this review applies.

**Verify:**
```bash
sed -n '412,415p' tools/scoreboard.py
sed -n '1024,1028p' scmd/train/metrics.py
PYTHONNOUSERSITE=1 /home/maxbrain/miniconda3/envs/scmd/bin/python -c "
import sqlite3
c=sqlite3.connect('file:/data/scmd/metrics.sqlite3?mode=ro',uri=True)
for r in c.execute('SELECT run_id,is_gate,git_dirty,git_sha FROM run ORDER BY created_at'):
    if r[2]: print(r[0], 'is_gate',r[1], 'dirty',r[2], r[3][:8])"
```
```
s16-ar-lr3e4 is_gate 0 dirty 1 9e9b1ef4
pilot40m-scmd-20260811T140559Z-d0db6cae-839f78c2 is_gate 0 dirty 1 d0db6cae
s27-pilot40m-smoke is_gate 0 dirty 1 a772d39a
s27-main150m-smoke is_gate 0 dirty 1 a772d39a
s28-pilot40m-repro is_gate 0 dirty 1 43a53b2f
```
*(De-`ssh`ed at the seventeenth edition — [WR-124](#wr-124) — and filtered to the dirty rows, which is
what the finding is about. The population has grown from one run to FIVE, and two of them are the runs
`reports/S27-runs-runs.md` scores while printing this very sentence. The run-level half is
[WR-123](#wr-123).)*
**Close by:** the boilerplate saying *"a **gate** training run refuses a dirty tree; a non-gate run
records `git_dirty = 1` and proceeds"*, which is what the two modules it describes actually do.

---

### WR-76
**`[S16].do_not_proceed_if`'s loss clause has no measurement row at any stage, and neither does the plan's `loss_by_t[0]` criterion.** · MINOR · S16 · **OPEN**

`config/gates.toml` `[S16].do_not_proceed_if`, first clause: *"**Loss is not decreasing by epoch
5**; or R8 fires …; or R9 fires …"*. And `plan/P8-gate/objective.md` §S16's exit criteria: *"loss
decreasing by epoch 5; **grad norm settled below its warm-up peak by step 5,000** (R8) and
**`loss_by_t[0]` stable**; `ptr_frac_pred` inside the R9 band throughout"*.

Observed, clause by clause. `required_measurements` is
`["run.epochs_per_day", "run.peak_vram_gb", "run.grad_norm_settled", "run.ptr_frac_pred",
"run.pass1_nonzero"]`, and the committed report's fifteen measurement keys contain no loss row of any
kind. So of the stop clause's three limbs, R8 is gated (`run.grad_norm_settled`) and R9 is gated
(`run.ptr_frac_pred`); the loss limb is **absent**. `loss_by_t[0]` is absent as well.

**The instruments exist and are populated every step**, which is what makes this a record gap rather
than a hole: `step_metric` carries `loss` and `loss_t0 … loss_t9` for all 60,280 logged steps of each
arm. WR-38's guard passes because it requires only that *some* backticked identifier in a clause
resolve, and `r8_sustained_ratio_max` does — the test says so in its own docstring (*"this test is
the floor, not the ceiling"*), so this is the floor being the floor rather than the guard failing.

**This audit measured the clause rather than filing it as unknown**, and it does not fire. Mean loss
per epoch, epochs 0–5, `s16-scmd-lr3e4`: 0.4886, 0.3009, 0.2731, 0.2591, 0.2471, **0.2402** —
strictly decreasing, and `loss_t0` with it (0.4706 → 0.1695, one non-monotone step at epoch 5,
0.1687 → 0.1695). The AR arm and the 6e-4 arm are strictly decreasing too. So the report's
gap-prose assertion (*"loss decreases (0.1973 final)"*) is **true**; it is simply evidenced by a
final-window figure rather than by the quantity the clause names, and only in prose.

Why it matters. `[S16]`'s clause is the last thing standing between a defect and the pilot pair, and
one of its three limbs currently cannot be evaluated from any committed artifact. The cost of fixing
it is one row.

**Verify:**
```bash
python -c "
import tomllib, json
g = tomllib.load(open('config/gates.toml','rb'))
print(g['S16']['required_measurements'])
print([m['key'] for m in json.load(open('reports/S16-runs-runs.json'))['measurements']])
"
PYTHONNOUSERSITE=1 /home/maxbrain/miniconda3/envs/scmd/bin/python -c "
import sqlite3
c=sqlite3.connect('file:/data/scmd/metrics.sqlite3?mode=ro',uri=True)
for run in ('s16-scmd-lr3e4','s16-ar-lr3e4','s16-scmd-lr6e4'):
    print(run)
    for r in c.execute('SELECT epoch, COUNT(*), AVG(loss), AVG(loss_t0) FROM step_metric WHERE run_id=? GROUP BY epoch ORDER BY epoch LIMIT 3',(run,)):
        print('   epoch %2d  n=%-6d loss=%.4f  loss_t0=%s' % (r[0], r[1], r[2], ('%.4f'%r[3]) if r[3] is not None else 'None'))"
```
```
s16-scmd-lr3e4
   epoch  0  n=3014   loss=0.4886  loss_t0=0.4706
   epoch  1  n=3014   loss=0.3009  loss_t0=0.2418
   epoch  2  n=3014   loss=0.2731  loss_t0=0.2085
s16-ar-lr3e4
   epoch  0  n=3014   loss=0.3542  loss_t0=None
   epoch  1  n=3014   loss=0.1951  loss_t0=None
   epoch  2  n=3014   loss=0.1675  loss_t0=None
s16-scmd-lr6e4
   epoch  0  n=3014   loss=0.4487  loss_t0=0.4184
   epoch  1  n=3014   loss=0.3082  loss_t0=0.2447
   epoch  2  n=3014   loss=0.2898  loss_t0=0.2243
```
*(De-`ssh`ed at the seventeenth edition — [WR-124](#wr-124). `loss_t0` exists per step and is `None`
for the AR arm; no stage emits a row for it, which is the finding.)*
**Close by:** a `run.loss_decreasing_by_epoch_5` row (and a `run.loss_t0_*` companion) in the S16
measurement set, computed from the store the same way `run.grad_norm_sustained_report_only` is — the
values above are already in hand, so this is an emission, not an experiment.

---

### WR-77
**`plan/plan.md`'s P8 row and `plan/P8-gate/objective.md` read "not started" against an emitted S16 and a completed 100-epoch arm.** · MINOR · process · **OPEN**

`plan/plan.md`'s authority table gives `objective.md` the question *"what property must hold when I
stop"*, and `SCOREBOARD.md` is the authority for status. Both P8 documents state a state cell:

- `plan/plan.md:109` — *"**not started** — **clear to start** (2026-08-03) … Next: S16's 20-epoch
  smoke, then the 1.57-day pilot and the matched-AR arm sequentially"*
- `plan/P8-gate/objective.md:7` — *"**Stages:** S16, S17 · **Depends on:** P5, P6, P7 · **State:** not
  started"*

Observed. `SCOREBOARD.md` has carried an S16 row since `a67f14e` (RED, `dev` 4, evidence
`1c35bee7447daca2`), and node1 holds a completed 100-epoch S17 pilot arm plus a matched-AR arm
started at 12:37:25Z today. P8 is not "not started"; it is most of the way through S17.

**Why WR-50's guard does not catch it, which is the durable half.** `test_plan_tree.py:115` anchors
on `STATE_ROW = ^\|\s*\*{0,2}(S(?:1[0-8]|[0-9])[bc]?)\*{0,2}\s*\|` — a **stage** row whose first cell
is `S<n>` — and then fires only when the state cell says `green` against a non-green board. The P8
row's first cell is `**P8**`, so it is not matched at all; and `objective.md`'s `> **State:**` line is
prose, not a table row. The two shapes the tree uses for phase state are precisely the two the guard
does not read.

Why it matters. It is the smallest kind of drift and it is also the kind that made [WR-57](#wr-57)
necessary: the plan's own start rule reads state cells, and a phase that has produced a report and a
33-hour run while its document says "not started" is a document nobody is reading against reality.

**Verify:**
```bash
grep -n "State:" plan/P8-gate/objective.md
sed -n '109p' plan/plan.md | tr '|' '\n' | tail -2 | head -1
grep -n "^| S16" reports/SCOREBOARD.md
```
**Close by:** both cells restated (S16 emitted RED and routed; S17's SCMD arm complete, AR arm
running), and WR-50's state guard extended to the phase rows and to `objective.md`'s `**State:**`
line — the two shapes it currently cannot see.

---

### WR-78
**R4's two arms were launched from different commits, and nothing in the project compares code between them.** · MINOR · S17 · **OPEN**

`whitepaper.md` §9's design, restated in `plan/P8-gate/objective.md`: the comparison is defended as
**matched**, and `run.py`'s `MATCHED_FIELDS` is the machinery — nineteen config fields, with
`compile_model`, `flex_cross_attention` and (since `f7f6a87`) `split` in it *"so a `--set` cannot
unmatch the pair invisibly"*.

Observed. `s17-pilot40m-scmd` records `git_sha f7f6a87`, `s17-pilot40m-ar` records `git_sha 5bf9b72`
— three commits apart. Nothing compares them: `matched_pair_diff` compares resolved **config**
fields, and the S16 report's `run.arms_matched_fields_differ` row compares run records and states its
own reach honestly (*"Checked 11 of 18 matched fields; NOT checkable from a run's own record:
['autocast', 'compile_model', 'flex_cross_attention', 'model_tier', 'shard', 'source',
'tokenizer']"*). Neither reads `git_sha`, and neither could tell whether the two arms ran the same
program.

**On this pair it is harmless, and the check is one command.** `git diff --name-only
f7f6a87..5bf9b72` returns seven paths: `plan/TO-PLAN.md`, `plan/plan.md`, `reports/SCOREBOARD.md`,
`reports/gaps/S17.json`, `tests/fixtures/missing_gold.json`, `tests/unit/test_missing_gold.py`,
`tools/measure/missing_gold.py`. **No file under `scmd/`, `configs/` or `config/`**, so the two arms
run byte-identical training code and identical resolved configs. This finding is filed because the
audit had to establish that by hand, and because on a pair where one `scmd/` file *had* moved the
difference would be equally invisible — to `matched_pair_diff`, to the run-record check, and to the
comparison table's verdict.

Why it matters. §9's entire reading of a negative result — *"masked diffusion loses"* — depends on
the two arms differing in one flag. Seven of nineteen matched fields are already not checkable from
the run records, by the report's own disclosure; the code the arms ran is an eighth thing nobody
compares, and it is the one with the widest blast radius.

**Verify:**
```bash
ssh node1 '~/miniconda3/envs/scmd/bin/python -c "
import sqlite3
c=sqlite3.connect(\"file:/data/scmd/metrics.sqlite3?mode=ro\",uri=True)
for r in c.execute(\"SELECT run_id,git_sha,git_dirty FROM run WHERE run_id LIKE %s\" % (chr(39)+\"s17-pilot40m-%\"+chr(39))): print(r)
"'
git diff --name-only f7f6a87..5bf9b72
grep -n "MATCHED_FIELDS: Final" -A 6 scmd/train/run.py
```
**Close by:** `decide_comparison` refusing (or `declare_comparison` recording) a pair whose arms'
`git_sha` differ by a diff touching `scmd/`, `configs/` or `config/` — the same shape as
`matched_pair_diff`, one layer out; and the S17 report stating both arms' `git_sha` with that diff
beside them.

---

### WR-79
**`[S17]`'s six `required_measurements` have no implementation, and the absence is outside the evidence chain.** · BLOCKER · S17 · **CLOSED (2026-08-11 — `de5ec9e`/`068f46b` build the producers; `916399a` retires the gate)**

`config/gates.toml:2202-2205`, the stage block for the gate the project says kills it:

> ```
> required_measurements = ["gate.deps_removed_ratio", "gate.mcnemar_p", "gate.pass1_gap_pp",
>                          "gate.novel_premises_gap_pp", "gate.shuffle_identical_frac",
>                          "gate.opaque_rel_drop"]
> ```

And `plan/plan.md`'s P8 row, which is the plan text S17 is audited against: *"The kill gate. R1
first (deps-removed ≤ 0.20× and ≤ 5 pp), then a paired McNemar comparison against a matched AR arm,
then not-worse on `novel_premises`."*

Observed. **None of the six is computed anywhere.** Each of the six dotted keys returns zero hits
under `scmd/`. `mcnemar` occurs once in the whole of `scmd/` — `scmd/train/cli.py:597`, where
`r4-declare` copies `mcnemar_p_max` out of `gates.toml` into a comparison row, writing the *rule* and
not the statistic. There is no `s17-*` target in the `Makefile`. `MetricStore.decide_comparison`
(`scmd/train/metrics.py:1380`) has no caller outside `tests/`.

**This is not a discovery and the finding does not claim it as one.** The project found it first and
recorded it well: `doc/review-2026-08-08.md` §0 opens with the same table under the heading *"The
finding that re-cuts the critical path"*, `plan/TO-PLAN.md` §7 is *"R4's verdict has no
implementation — added 2026-08-08"*, `plan/plan.md`'s P8 cell says **THE CRITICAL PATH IS NOT THE
ARM**, and `doc/pm-dashboard.md` and four `plan/queue/*.toml` headers repeat it. The searches in the
skill's *Before you claim something is missing* protocol were all run and are in the `Verify` block:
code, tests, tools, config; `gates.toml` deviation vocabulary; `git log --all --grep`; the reports,
`CLAUDE.md` and `whitepaper.md`; and `references/{SOLUTIONS,DISCREPANCIES}.md`.

**What is absent is the record the project's own rules require, and it is absent three ways.**
`CLAUDE.md` states the rule: *"`xfail(strict=True)` with a GAP id is the only way to record a known
gap — fixing it turns the suite red, which forces the report update."* There is (1) **no
`reports/gaps/*.json` entry** for it — `reports/gaps/S17.json` carries **20 entries** as this
publishes, the twentieth (`GAP-M7-009`) filed by the working thread *during this audit* to ledger its
own post-hoc diversity-floor amendment, and several others opened the same week; none of them is
this; (2) **no `xfail(strict)`**
naming any `gate.*` row; and (3) **no S17 analogue of the test that exists for S16.**
`tests/unit/test_report_s16.py:66` is `test_every_required_measurement_key_can_be_emitted`, and its
docstring is the exact statement of the problem: *"The check
`test_every_gate_with_required_measurements_is_satisfiable` promises and does not do."* That generic
guard, at `tests/unit/test_harness_report.py:722`, asserts only
`isinstance(k, str) and "." in k`. So the one test whose name says it covers this is known — in
writing, in the repository — not to.

Why it matters, and why BLOCKER rather than MAJOR. The skill's severity rule is *"a contract element
is absent"*, and six of six is that rule's clearest possible case; the remedy changes the **work**,
not the record, which is the tie-break the skill asks for. But the substantive reason is narrower and
worse: **the one guard that could have caught this shape cannot see it.** WR-38 closed by making a
`do_not_proceed_if` name a live instrument, and `[S17]`'s clause does — it names
`deps_removed_ratio_max`, `deps_removed_abs_pp_max`, `mcnemar_p_max`, `pass1_gap_pp_min` and
`novel_premises_gap_pp_min`, all five of which are real keys in `[S17.thresholds]`. So
`test_every_stop_condition_names_a_live_instrument` **passes**, on a stop condition whose five named
thresholds apply to measurements no code produces. A threshold with no measurement reads exactly like
a threshold with one, and that is WR-38's finding displaced by one layer rather than closed.

Narrower than it may sound, in one respect worth stating: S17 has emitted no report and claims no
status, so nothing here says a green was computed past a hole. `tools/scoreboard.py` would refuse
`green` for each missing key, exactly as `test_a_declared_measurement_that_was_never_taken_blocks_green`
asserts. The defect is that the hole is held by prose and a work queue, in a project whose entire
method is that prose is not where obligations live.

**Verify:**
```bash
for k in deps_removed_ratio mcnemar_p pass1_gap_pp novel_premises_gap_pp shuffle_identical_frac opaque_rel_drop; do
  n=$(grep -rn "gate\.$k" scmd/ 2>/dev/null | wc -l); echo "gate.$k -> $n hits in scmd/"
done
grep -rn "mcnemar" scmd/
grep -n "^s17\|s17-" Makefile
grep -rn "decide_comparison" scmd/ tools/ tests/
grep -rn "gate\.mcnemar_p" scmd/ tests/ tools/ config/ reports/ CLAUDE.md whitepaper.md
python -c "
import json
print([e['id'] for e in json.load(open('reports/gaps/S17.json'))])"
sed -n '722,728p' tests/unit/test_harness_report.py
sed -n '66,74p' tests/unit/test_report_s16.py
```
*(Drift note, fifteenth edition: the first loop now prints **7, 5, 7, 6, 9 and 5** hits — the build
half the box above records as closed at `de5ec9e`/`068f46b`. The output below is the block as
published when the finding was BLOCKER and is left for the record; the durable half is unchanged, and
`test_every_gate_with_required_measurements_is_satisfiable` still asserts only that the keys contain a
dot. Filed as [WR-106](#wr-106)(3).)*

The first loop prints `0 hits` six times; `grep -rn mcnemar scmd/` returns the single
`scmd/train/cli.py:597` line; the `Makefile` grep is silent; `decide_comparison` resolves only to its
definition, a docstring and three test call sites; the repo-wide grep for `gate.mcnemar_p` returns
`config/gates.toml:2204` and nothing else; and the S17 ledger's id list contains no entry for it.

**Close by:** a `reports/gaps/S17.json` entry naming the six rows and their owner, **plus** the
durable half — an S17 `test_every_required_measurement_key_can_be_emitted`, or better, promoting the
generic guard so that a `required_measurements` key which no emitter can produce is a red test at
every stage rather than at the one stage someone remembered to write it for. Closing it by building
the six measurements alone, without the guard, leaves the next stage able to declare a row nothing
computes.

---

### WR-80
**The three documents a reader is told to read first do not record that the AR arm finished, was scored, and won.** · MAJOR · S17 · **OPEN** — narrowed 2026-08-11: `CLAUDE.md` and `plan/plan.md` now carry it at three sites each and the "matched-AR arm is running" string is gone; **`HANDOFF.md` still does not**, and now compounds — `HANDOFF.md:209` still frames the project on the retired gate (*"beats a matched autoregressive baseline on verified pass@1. Everything else is downstream"*)

`plan/plan.md`'s P8 row, the plan text under audit, as it stands today:

> S17's **SCMD arm is COMPLETE** at epoch 99 … and its **matched-AR arm is running**, ETA
> 2026-08-08. … Its first held-out pass@1 is **0.10375** (83/800 at n = 4 over 200 `file`-split
> targets)

And `HANDOFF.md` §5, *"Where the project actually is"*, which introduces its own list as *"Three
things about the gate that a newcomer would otherwise read wrong"*: the pair's 2.81-day cost, the
ambient floor, and the absence of a validation loss.

Observed. The AR arm finished, and `doc/r4-pilot-comparison.md` — committed at `cf15263`,
**2026-08-09 04:18** — reports both arms on the same 200 pinned targets, same host, same seed, same
`n = 4`: **SCMD 0.10750 (86/800) against AR 0.18125 (145/800)**, a 7.375 pp gap in the AR arm's
favour, b = 6, c = 17, McNemar exact **p = 0.0347**. GAP-RUNS-011 then scored AR at its held-out
optimum and the paired comparison became **b = 2, c = 19, p = 0.0002**. Neither figure appears in
`CLAUDE.md`, in `HANDOFF.md`, or in `plan/plan.md`'s P8 cell. `plan/plan.md`'s cell still says the AR
arm is running with an ETA two days past.

**The dates are what make this a finding rather than a lag.** `cf15263` landed at 04:18 on
2026-08-09. `HANDOFF.md` was **created** at 19:55 that evening (`c0987a7`) — 15.6 hours later — as
the orientation document for a second maintainer sharing the `maxbrain` account on node1, and
`CLAUDE.md` was edited at 20:02 (`5a0445f`) to point at it. Both were written after the result and
neither carries it. `plan/plan.md` has not been touched since 2026-08-08 19:08.

Narrower than "undisclosed", and the narrowing is the working thread's good faith: the result **is**
recorded, in five places — `doc/r4-pilot-comparison.md` (its own document, with eleven tests
recomputing every statistic from stored counts), `plan/TO-PLAN.md` §8, `reports/gaps/S17.json`
(GAP-RUNS-011), `tests/fixtures/r4_pilot_arm_comparison.json`, and
`plan/P8-gate/sampler-screen.md` §0. Nothing was hidden and the commit that landed it says so in its
own title. What is wrong is the **locus**, and the asymmetry in it: the ambient floor — the other
uncomfortable measurement of the same week — propagated into `gates.toml`, `CLAUDE.md`, `HANDOFF.md`
and `plan/plan.md` within hours, and this one propagated into none of them.

Why it matters, in terms of a claim the project rests on. `HANDOFF.md` §5 tells a newcomer *"R4 is
the gate, and R4 kills the project. Do not start the 3.96-day main run until pilot-40M beats a
matched autoregressive baseline on verified pass@1"* — and the only matched measurement that exists
says pilot-40M does not. A reader who takes those three documents as the briefing they are advertised
to be will believe the comparison is still pending. That is the position WR-11 and WR-20 exist to
stop anyone being in, and it is sharper here than in any earlier instance of the class because the
missing sentence is the one that reads against the project.

Filed MAJOR rather than MINOR deliberately, against the skill's own tie-break. By remedy this is a
record fix, which argues MINOR. It is filed MAJOR because the omitted item is the gate's own
provisional verdict, the documents concerned are the three a session is instructed to read first, and
two of the three were authored *after* the result — so this is not propagation lag, which is the
condition WR-53/WR-67/WR-72 were about.

Two qualifications belong in whatever records it, and both are already measured. The comparison is
**200 targets at n = 4, not R4**: `doc/r4-pilot-comparison.md` opens by saying so in a blockquote, and
GAP-M7-008 measured that host nondeterminism alone flips 11 of 200 targets against this comparison's
b + c = 23. And **both arms sit below a zero-parameter policy** (GAP-M7-007, 53/200).

**Verify:**
```bash
grep -n "7.375\|0.18125\|145/800" CLAUDE.md HANDOFF.md plan/plan.md
grep -rln "7.375" --include="*.md" --include="*.toml" --include="*.py" --include="*.json" . | grep -v "^./.git/"
grep -n "matched-AR arm is running" plan/plan.md
git log -1 --format='%h %ci' cf15263
git log --format='%h %ci %s' -- HANDOFF.md | tail -1
git log --format='%h %ci %s' -- CLAUDE.md | head -1
git log --format='%h %ci %s' -- plan/plan.md | head -1
```
The first command is **silent**. *(Drift note, thirteenth edition: once this edition's pointer
paragraphs were committed, the first command returns two hits — both inside the audit's own
WORK_REVIEW-pointer paragraphs describing this finding, `CLAUDE.md:141` and `plan/plan.md:342` as
of publication. A pointer describing the finding is not the project recording the result; the
finding stands.)* The second returns
`tests/unit/test_r4_pilot_arm_comparison.py`, `tests/fixtures/scmd_sampler_screen.json`,
`doc/r4-pilot-comparison.md`, `WORK_REVIEW.md` (this entry, from the twelfth edition onward),
`plan/TO-PLAN.md`, `reports/gaps/S17.json`, `plan/queue/2026-08-09-node1-crosstab.toml` and
`plan/P8-gate/sampler-screen.md` — and none of the three documents named above. The dates are
`cf15263 2026-08-09 04:18:04`, `c0987a7 2026-08-09 19:55:57`, `5a0445f 2026-08-09 20:02:22`,
`54b2193 2026-08-08 19:08:42`.

**Close by:** the arm comparison's headline and its two qualifications landing in `HANDOFF.md` §5's
list and in `CLAUDE.md`'s gate paragraph, and `plan/plan.md`'s P8 cell stating that the AR arm
completed and was scored at both epoch 100 and its held-out best. The durable half is the harder and
more valuable one: WR-77's guard
(`test_no_phase_reads_not_started_when_one_of_its_stages_has_emitted_a_report`) is anchored on
**report emission**, and S17 has no report, so nothing in the project can see a phase cell going
stale during a stage that runs for weeks without emitting. A guard anchored on the gap ledger's own
`[m]` claims — a phase cell may not describe a run as in flight when a committed ledger entry scores
it — would close the class rather than the instance.

---

### WR-81
**The held-out curve lives outside the store, and the in-loop half is tracked nowhere although its stated blocker is gone.** · MINOR · S17 · **OPEN**

`plan/plan.md`'s P8 row: *"Held-out loss now exists (`scmd/eval/heldout.py`, 2026-08-08) after
`eval_metric` was empty for the project's entire history; the curve that decides whether 100 epochs
is enough is 2 of 32 checkpoints."*

Observed, and the state is **honestly disclosed**, which is why this is MINOR and stated narrowly.
`HANDOFF.md` §5 still tells a newcomer, correctly and in the present tense: *"There is no validation
loss anywhere in this project. `eval_metric` has 0 rows across all 8 runs and `Runner.fit` has no
eval branch … `MetricStore.log_eval` exists, is tested, and has never been called."* All three
clauses re-verified today: `SELECT COUNT(*) FROM eval_metric` on node1's store returns **0**;
`grep -rn log_eval scmd/ tools/` returns eleven lines and **no production caller** — five are
docstrings, two are a synthetic store seeder (`metrics.py:1829/1831`), two a `scmd/eval/gate.py`
demo (`:280/283`), one the definition, and the last is `RunHandle.log_eval`
(`metrics.py:1590`), a one-line facade which `grep -rn "\.log_eval("` shows has no callers of its
own; and `Runner.fit` has no eval branch. `doc/heldout-curves.md` §0 says the same in the past tense and is accurate about what
changed.

What changed is that the curve now **exists**, as `tools/measure/heldout_loss.py` writing
`$data_root/data/heldout_loss/<run>.json` plus `tests/fixtures/heldout_curves.json` plus a document.
What did not change is that it reaches neither `eval_metric` nor any committed report, so M6's
dashboard cannot render it and no future run produces one while training.

**The reason it was built offline is stated and is a good one**, which is the second reason this is
MINOR. `3dde5f9`'s commit body: *"`config_hash` is in `IMMUTABLE_PROVENANCE` and covers the whole
resolved config, so adding an `[eval]` key moves six hashes including `ar40m`'s — and the matched-AR
arm is running. It could not `--resume` afterwards. … The in-loop half waits for the arm to finish,
and imports this same module so the online and offline numbers are one implementation rather than
two."* That is the right call and the right seam.

**The arm has finished.** The condition the deferral was keyed to is gone, and the owed half is in no
TO-PLAN item (§6 is checkpoint retention, §7 is the verdict) and in no `reports/gaps/*.json` entry —
the same locus defect as [WR-79](#wr-79), one size down. It matters because C2 is a claim about the
data-constrained regime that only a held-out curve can test, GAP-RUNS-011 has just produced this
project's first evidence for it from an offline pass, and the main-150M run at P9 will otherwise
train for four days producing training loss alone.

**Verify:**
```bash
PYTHONNOUSERSITE=1 /home/maxbrain/miniconda3/envs/scmd/bin/python -c "
import sqlite3
c=sqlite3.connect('file:/data/scmd/metrics.sqlite3?mode=ro',uri=True)
print('eval_metric total:', c.execute('SELECT COUNT(*) FROM eval_metric').fetchone()[0])"
grep -rn "log_eval" scmd/ tools/ | grep -v "def log_eval"
grep -n "def fit" -A 40 scmd/train/run.py | grep -n "eval\|log_eval\|heldout"
grep -rn "Runner.fit\|eval branch\|in-loop" plan/TO-PLAN.md plan/plan.md reports/gaps/S17.json
```
The store returns `eval_metric total: 0` — re-run locally at the seventeenth edition, 19 runs in
and still zero ([WR-124](#wr-124) de-`ssh`ed it); the `log_eval` grep returns a docstring line, one seeder
and one demo; the `Runner.fit` grep is **silent**; and the last command returns nothing.

**Close by:** the in-loop half landing now that no arm is resumable — or, if it is deliberately
deferred past R4 (a defensible choice: it moves `config_hash` for every config, and the R4 pair is
already trained), a `reports/gaps/S17.json` entry saying so with the condition that releases it, so
the obligation is held by the ledger rather than by one commit message.

---

### WR-82
**GAP-RUNS-011's headline rests on a minimum GAP-RUNS-012 says the data does not support, and neither entry names the other.** · MINOR · S17 · **OPEN**

`reports/gaps/S17.json`, GAP-RUNS-011's summary:

> **R4'S MATCHED 100-EPOCH SCHEDULE IS NOT NEUTRAL BETWEEN THE ARMS: IT IS NEAR-OPTIMAL FOR THE
> DIFFUSION ARM AND 92 EPOCHS PAST THE AR ARM'S OPTIMUM.** … The SCMD arm over the same epochs is
> **+0.71%** above its own best (0.223555 -> 0.225133).

`reports/gaps/S17.json`, GAP-RUNS-012's summary, four entries later in the same file:

> Within the late block the best point (epoch 88) beats the first (epoch 85) by 5.4e-05, which is
> inside resolution — so 'the minimum is at epoch 88' is NOT a claim the data supports, while 'the
> arm is past its optimum by epoch 85' is.

Observed. 0.223555 is the epoch-88 value, and RUNS-011's +0.71% is computed against it. RUNS-012
records that `ckpt.retain = 16` destroyed epochs 17–84 on both arms and that **14.2% of the SCMD
arm's total held-out descent happened inside that hole with no witness**. So +0.71% is a lower bound
on the arm's distance from its true optimum, and *"near-optimal for the diffusion arm"* — the
asymmetry the entry is named for — is an inference the surviving 32 checkpoints under-determine on
one side of the comparison. RUNS-011 hedges the **AR** side of exactly this, carefully and in
capitals (*"an OBSERVED minimum, lower than both neighbours, inside the surviving early block and
needing none of the missing epochs"*), and does not hedge the SCMD side. `grep RUNS-012` against
RUNS-011's entry returns nothing, and `grep RUNS-011` against RUNS-012's returns nothing.

Much narrower than it sounds, and the narrowing is most of the story: **the caveat exists, is
excellent, and is written where the argument is made.** `doc/heldout-curves.md:101-107` states it
better than this finding does — *"The honest statement is not 'the minimum is at epoch 88'; it is
the minimum lies somewhere in the 69-epoch hole `retain = 16` destroyed"* — and RUNS-012 exists at
all because someone went and filed it. Nothing here is undisclosed and no number is wrong.

Why it is worth a finding anyway. `reports/gaps/*.json` is the machine-readable register the project
treats as authoritative for gap state, `plan/plan.md`'s authority table says so, and it is what a
later reader greps when RUNS-011's headline turns up in the S17 report. A ledger entry that carries a
conclusion and a sibling entry that qualifies it, with no link in either direction, is the ledger
version of the defect WR-40 closed for report prose — and `test_reports_gap_prose.py` already
established that a gap's prose is checkable against the measurements beside it.

**Verify:**
```bash
python -c "
import json
for e in json.load(open('reports/gaps/S17.json')):
    if e['id'] in ('GAP-RUNS-011','GAP-RUNS-012'):
        b=json.dumps(e)
        print(e['id'], '| names RUNS-012:', 'RUNS-012' in b, '| names RUNS-011:', 'RUNS-011' in b)"
sed -n '101,107p' doc/heldout-curves.md
```
Prints `GAP-RUNS-011 | names RUNS-012: False | names RUNS-011: True` and
`GAP-RUNS-012 | names RUNS-012: True | names RUNS-011: False`, then the paragraph that gets it right.

**Close by:** GAP-RUNS-011's summary carrying one clause — that its SCMD-side +0.71% is measured
against the best *surviving* checkpoint and that GAP-RUNS-012 bounds what that leaves unknown — and,
for the durable half, `test_gap_ledgers.py` gaining a check that an entry whose conclusion another
entry in the same file qualifies names it, in the shape `test_reports_gap_prose.py` already uses.

---

### WR-83
**`CLAUDE.md`'s DIAGNOSE FIRST list was executed nowhere, no decision to skip it is recorded, and the box has since carried 2.5 more days of GPU work with the main run next.** · MAJOR · runs · **CLOSED (`916399a` — the dated skip-decision beside `[S18.thresholds]`; risk accepted, diagnosis still unrun)**

`CLAUDE.md`, the Next-action block, written after the 2026-08-07 crash (`Xid 79` at epoch 96 of the
SCMD arm, followed by a failed warm reboot at Q-Code 52 — the *second* memory-detection failure in
five days):

> The pair needs 75.6 h from a machine that failed at 33 and cannot detect a memory error, so
> **DIAGNOSE FIRST** — overnight Memtest86+, then DRAM down a notch to 5200/4800, then the
> 12VHPWR/PSU cabling and the PSU.

The same prescription stands in `references/gpu/notes/sustained.md` §5 (finding 24),
`references/gpu/OPEN.md` G-11, `doc/node1-hardware-ops.md` and `plan/TO-PLAN.md` §5.

Observed, each an observation rather than an inference. **(1) Memtest86+ cannot have run**: node1's
current boot began 2026-08-07 10:49:00 UTC and is continuous (`journalctl --list-boots`), Memtest86+
requires booting its own image, and no memtest image exists — `ls /boot/ | grep -i memtest` exits 1
and `/boot/efi/EFI/` contains only `BOOT` and `ubuntu`. **(2) DRAM was not downclocked**: `dmidecode
-t 17` reads `Configured Memory Speed: 5600 MT/s`, `Configured Voltage: 1.1 V` on both DIMMs — the
JEDEC setting the crash happened under. **(3) No PSU/cabling check is recorded anywhere the absence
protocol reaches**: the grep over `reports/ doc/ references/gpu/ plan/ CLAUDE.md` for execution
vocabulary (*ran, passed, complete, clean, result, downclocked, replaced, swapped, reseated,
checked*) returns only the prescriptions themselves, and `git log --all --grep="memtest" -i`
returns only the commits that carry them. Meanwhile the matched-AR arm ran **34.60 h**
(2026-08-07 12:37 → 2026-08-08 23:13) and the sampler campaigns have held the card since — the
box's kernel journal shows **zero** Xid/NVRM/MCE/ECC events since 2026-08-08, which is the good
outcome of a bet the record does not admit was placed.

Why MAJOR rather than MINOR, stated by the tie-break. Not because the bet was wrong — it was won,
and n = 1 survival was already this project's own framing for the crash itself. Because the
divergence between a standing instruction and the behaviour is **recorded nowhere**: no commit
message, queue header, TO-PLAN item or gap entry says "proceeding undiagnosed because X". The
remedy changes the *work* of whoever plans P9: `CLAUDE.md` still tells that person the diagnosis
stands between them and any long commitment, `HANDOFF.md` §5 does not mention it at all, and the
main-150M run — **3.96 days**, longer than both pilot arms combined, on non-ECC memory whose
failure mode is *silent* corruption — is the next thing the plan schedules on this box. The
instruction's own logic (a marginal period corrupts without an event, so "no events since" is weak
evidence) is why the clean journal above cannot close this finding.

Noted in passing, for the record rather than as a limb of the finding: `sudo -n` succeeds
passwordlessly on the shared `maxbrain` account — the observation that made the DMI read possible.

**Verify:**
```bash
ssh node1 'uptime; journalctl --list-boots --no-pager 2>/dev/null | tail -2'
ssh node1 'ls /boot/ | grep -i memtest; echo "memtest-grep-exit:$?"'
ssh node1 'sudo -n dmidecode -t 17 2>/dev/null | grep -iE "Configured Memory Speed|Configured Voltage" | sort -u'
grep -rniE "memtest.*(ran|passed|complete|clean|result)|downclocked|psu (replaced|swapped|reseated|checked)" reports/ doc/ references/gpu/ plan/ CLAUDE.md
```
The boot list shows boot 0 beginning `2026-08-07 10:49:00 UTC` and still current; the memtest grep
exits 1; dmidecode returns `5600 MT/s` / `1.1 V`; the final grep returns exactly one line —
`references/gpu/notes/sustained.md:232`, the prescription.

**Close by:** either the diagnostics performed with results recorded where the prescriptions live
(`sustained.md` §5 / `OPEN.md` G-11), or a dated decision record amending `CLAUDE.md`'s DIAGNOSE
FIRST paragraph and `plan/TO-PLAN.md` §5 — *before* the main-150M run commits 3.96 days to the same
box. The 2026-08-03 incident shows the shape: that gate was withdrawn *in writing, with a reason*
("the maintainer's own tinkering"), and this one has not been.

---

### WR-84
**`2249df9` corrected "three" stale claims about the AR arm and there were at least five; two survive into the shipped PDF — and the correction omits the one statistic most decisive against SCMD.** · MINOR · S17 · **CLOSED (`829832d`)**

`2249df9`'s subject: *"the matched AR arm finished, and the report said three times that it had
not."* The `techreport-sync` skill's rule is that the report is reconciled against what the project
has become, then re-stamped to the commit carrying the corrections — which `ff4008b` did.

Observed. Two in-flight claims survive the correction, in the committed sections, the PDF rebuilt
at `ff4008b` and the byte-identical Dropbox copy: `00-roadmap.tex:81` — *"matched AR arm started 21
minutes later and is running now"*, with the superseded 2.81-day doubling three lines later against
the corrected §6's measured 2.848 — and `08-gaps.tex:55` — *"AR arm is at epoch 96 of 100"*,
present tense. So the report *still* contradicts itself about whether R4's baseline has run: the
roadmap a reader hits first says running; §6/§7 say complete, measured, and won. Mitigation,
credited: `01-intro.tex` §1.4's new paragraph names its checked surface and says everything else is
*"carried forward unchecked"* — but the stale sentence in the roadmap is exactly the claim class
the commit's own subject says it was fixing.

Second limb. The held-out-best paired comparison — **b = 2, c = 19, McNemar p = 0.0002**, which
`doc/r4-pilot-comparison.md` §4 calls *"two orders of magnitude more decisive"* and GAP-RUNS-011
carries — appears **nowhere** in the LaTeX: `tab:armpair` reports the epoch-8 rate (0.15375) and
coverage, and omits the paired test. The omission is one-sided in the flattering direction — the
same asymmetry [WR-80](#wr-80) records for the orientation documents, reproduced inside the
document that was just corrected to fix it.

**Verify:**
```bash
grep -n "running now\|epoch 96" doc/techreport/sections/00-roadmap.tex doc/techreport/sections/08-gaps.tex
grep -rn "0\.0002" doc/techreport/sections/; echo "exit=$?"
```
Returns exactly `00-roadmap.tex:81` and `08-gaps.tex:55`, then `exit=1`.

**Close by:** the two sentences corrected and the p = 0.0002 row landing beside the p = 0.0347
headline in `sec:eval-armpair`, in a commit the stamp then moves to (the convention `ff4008b`
established); the durable half is a `checks.py` assertion that no section claims the AR arm in
flight while `tab:runs` reads `complete`.

---

### WR-85
**One `\meas{}` figure fails re-derivation, and its source document has disagreed with the fixture it landed beside since birth.** · MINOR · S17 · **OPEN** — narrowed 2026-08-11: the techreport half is repaired AND disclosed as a correction; `doc/heldout-curves.md:44` still reads 0.321241

The techreport's own convention: `\meas{}` marks a figure as this project's measurement, and the
audit standard everywhere else in the repo is that a committed figure re-derives from its committed
artifact.

Observed. `06-convergence.tex:366` reads `held-out, epoch 1 & \meas{0.500067} & \meas{0.321241}`;
the committed fixture's value is `0.321236013` (`tests/fixtures/heldout_curves.json`,
`arms.ar.series.union[0]`). The wrong digit string was inherited from `doc/heldout-curves.md:44`,
and `git log -S` shows both the document's 0.321241 and the fixture's 0.321236013 landed in the
**same commit**, `836b1f0` — the document has disagreed with its own fixture from the start.
Magnitude 5.0e-6, cosmetic, and it is not a rounding (0.321236013 rounds to 0.321236). It is the
**sole mismatch** among every figure this audit recomputed — the full McNemar set, the strata, the
ambient decomposition, all six held-out regression slopes, the wall-clocks and the epoch-mean
losses all reproduce exactly — which is precisely why the one that does not is worth a numbered
finding rather than a shrug: the `\meas{}` promise is what makes the other hundred trustworthy
without re-checking.

**Verify:**
```bash
grep -n "0.321241" doc/techreport/sections/06-convergence.tex doc/heldout-curves.md
python3 -c "
import json
print(json.load(open('tests/fixtures/heldout_curves.json'))['arms']['ar']['series']['union'][0])"
git log --all --oneline -S"0.321241" -- doc/heldout-curves.md
```
Returns the two carrier lines, then `0.321236013`, then the single commit `836b1f0`.

**Close by:** both carriers corrected from the fixture; durable half, the techreport's `checks.py`
(which already validates stamp figures) gaining the fixture-vs-document comparison for the held-out
table, in the shape `test_reports_gap_prose.py` established for gap prose.

---

### WR-86
**The second maintainer's briefing points at a knowledge base their clone does not have.** · MINOR · docs · **OPEN**

`HANDOFF.md` is *"the orientation a second maintainer needs"* (`c0987a7`), and `CLAUDE.md`'s first
line now sends every newcomer to it.

Observed. Committed `HANDOFF.md` references `references/train/` twice — line 117 (the branch table)
and line 241, which lists it in the **four-knowledge-bases table** beside three KBs that exist on
disk, with the same *"read `INDEX.md` first"* instruction as the others. The directory does not
exist in the tree: it lives only on `kb/training-review`, 8 commits ahead of `kb/nn-pretraining`
(71 files, +4,160/−101 — the fourth KB, Tier G.7's 13 tuning references, `plan/P10-tuning/`,
decoder dropout, `schedule_total_steps`, paired sweep arms). Both mentions disclose the branch —
the narrowing, and the working thread's good faith — but a newcomer following the table's
instruction in their first hour gets `ls: cannot access 'references/train': No such file or
directory`, in the one document written to prevent exactly that hour going badly.

**Verify:**
```bash
grep -n "references/train" HANDOFF.md
ls references/train 2>&1; echo "exit=$?"
git log --oneline kb/nn-pretraining..kb/training-review | wc -l
```
Returns lines 117 and 241, then the `ls` error with `exit=2`, then `8`.

*(Drift note, fifteenth edition: the third command now **errors** — `kb/nn-pretraining` exists on no
ref, `git branch -a --list '*kb*'` returns only `remotes/origin/kb/training-review` — and prints `0`
with a `fatal:` on stderr. The figure is right under the range that exists:
`git log --oneline origin/main..origin/kb/training-review | wc -l` returns **8**, and its first commit
adds `references/train/INDEX.md`. The first two limbs reproduce verbatim. Filed as
[WR-106](#wr-106)(2).)*

**Close by:** merging `kb/training-review` (its 8 commits carry code changes — decoder dropout,
`schedule_total_steps` — that need their own review, so this is not the audit's call to force), or
the table row gaining an explicit "unmerged — `git switch kb/training-review`" marker until it
lands.

---

### WR-87
**`CLAUDE.md`'s Known-gaps section contradicts the gap ledgers on three ids, against the authority rule it teaches.** · MINOR · docs · **OPEN**

`plan/plan.md`'s authority table, which `CLAUDE.md` itself summarises: gap state is settled by
`reports/gaps/*.json` — *"never the prose"*.

Observed, prose against ledger. **GAP-M4-001**: the Known-gaps section reads *"Open, not closed
(`fix-implemented-at-S7b`)"* and *"the one S8 must act on"* — the ledgers read **`closed-at-S15`**
in both `S5.json` and `S8.json`, and `CLAUDE.md`'s *own* S15 paragraph higher up records the
closure (WR-58, both rows 1.000000). **GAP-M3-001**: listed among *"Five gaps remain"* — `S9.json`
reads **`closed-at-S9`**. **GAP-F2-001**: *"S6 re-measures it"*, future tense — `S6.json` reads
**`closed-at-S6`** (the `S4.json` sibling entry legitimately stays open). So the *"Five gaps
remain, none blocking"* framing over-counts: of its five, the ledgers close two outright and one at
its acting stage. The fourth, **GAP-M1-002**, is the *disclosed* sibling — `CLAUDE.md` says in so
many words that its record is stale and *"the next audit should settle it"*; this audit verified
the substance (`scmd/lean/tactics.py` implements both named fixes — the codepoint-position class
and the `outermost()` antichain — while the record in `reports/S0-M0-harness.json` `gaps[2]` still
reads `open-not-yet-under-test`) and the record update is the working thread's to make, in the
commit that carries the evidence.

Why it matters at MINOR and not below: over-counting open gaps is the benign direction, but
`CLAUDE.md` is the briefing every session loads before anything else, its Known-gaps section is the
reader's model of what is owed, and the class — briefing prose diverging from the machine-readable
register — is [WR-80](#wr-80)'s class. `test_gap_ledgers.py` (WR-74's closure) checks the ledgers'
internal consistency and reference resolution; nothing checks the briefing against them.

**Verify:**
```bash
grep -n "Five gaps remain\|Open, not closed\|S6 re-measures it" CLAUDE.md
python3 -c "
import json
for f in ('S5','S8','S9','S6'):
    for e in json.load(open(f'reports/gaps/{f}.json')):
        if e['id'] in ('GAP-M4-001','GAP-M3-001','GAP-F2-001'):
            print(f'{f}.json', e['id'], e['state'])"
```
Returns the three prose lines (840, 858, 867 as this publishes — they drift with the file's upper
sections), then `closed-at-S15` twice, `closed-at-S9`, `closed-at-S6`.

**Close by:** the Known-gaps section re-derived against the ledgers — three sentences move to past
tense and the count corrects itself — plus GAP-M1-002 settled whichever way the working thread
decides, in the commit that carries the evidence. The durable half would extend WR-69's shape
(plan prose vs `gates.toml`) to `CLAUDE.md`'s gap-state claims, but a manual fix is proportionate
to three sentences.

---

### WR-88
**`corpus_v2` no longer rebuilds from unchanged inputs, and the ledger that found it blames the one pass its own control exonerates.** · MAJOR · S25/S8b · **OPEN**

`CLAUDE.md:606`, on the corpus every committed `[m]` figure from S8b onward is keyed to: *"`corpus_id
9831f3a0501bc66a`. Re-derivable with `make shards` (node1)"*. `[S20].do_not_proceed_if` states the
stake: *"a refactor that moves either has silently invalidated every report in `reports/` and every
figure keyed to those ids, R4's two completed arms included."*

Observed, on node1's disk. Three shards claim to be corpus_v2 or a control for it:

| shard | `n_examples` | `corpus_id[:16]` | spans arrays |
|---|---|---|---|
| `corpus_v2` (frozen, built 2026-08-02) | **192,836** | `9831f3a0501bc66a` | no |
| `corpus_v2ref` (control at the span refactor's **parent**, 2026-08-11 13:38) | **192,846** | `2a063f6c33c8d9f1` | no |
| `corpus_v2s` (the span build, 2026-08-11 13:33) | **192,846** | `2a063f6c33c8d9f1` | yes |

The two 2026-08-11 builds agree with each other and disagree with the frozen shard. `GAP-M2-015`
(`reports/gaps/S25.json`) reads the same disagreement the other way: *"THE SPAN-EMITTING BUILD WAS
SUPPOSED TO BE INERT AND IT IS NOT"*, and *"the span pass perturbed the rendering/encoding path in a
way that changed proof length for a handful of examples, and the identity control is what caught
it."* Its own control row says otherwise, in the source string it ships:
`shard.v2_array_identity_ctrl = True`, *"five arrays vs the same-inputs control at the refactor's
parent (`corpus_v2ref`): mismatches none, n_examples match"*. A build at the parent — before any
span code — already emits 192,846. **The span pass is inert; the divergence predates it.**

The inputs did not move either: `deps_v3/deps.jsonl` is dated 2026-07-31T13:59:01Z and
`extract_v2/records.jsonl` 2026-07-30T20:02:32Z, both **before** `corpus_v2/manifest.json`'s
2026-08-02T18:05:12Z, and both are what the 2026-08-11 builds read. The manifests agree on every
declared input — `lp 80`, `lt 128`, `ly 384`, `k_max 64`, `premise_style source`, `labels
dep_indexed_v1`, `hyp_bank_sha 46bef475…`, `tokenizer_id 20a1bae6…`, `seed 0` — and disagree on ten
examples. Every counter the ledger attributes to the span pass moves between `corpus_v2` and
`corpus_v2ref` and **none** moves between `corpus_v2ref` and `corpus_v2s`: `n_over_ly`
1171→1161→1161, `n_dropped` 4093→4083→4083, `n_recovered_via_bank` 33082→33090→33090,
`n_premise_truncated` 13481→13496→13496, while `n_blocks`, `n_deps_total`, `n_no_deps`,
`n_self_cite`, `n_over_kmax`, `n_over_lt`, `n_position_impossible_deps` and
`n_unrenderable_premise` are identical in all three. Two keys appear only in the new pair —
`deps_carry_uncertain` and `n_uncertain_decls` — and are the visible marker of the window in which
the build path moved.

**Stated exactly, because the overclaim is available and wrong.** This does not show that
`make shards` at HEAD emits 192,846: the builder that produced both new shards is **not committed**
(see [WR-98](#wr-98)), so the drift sits between the frozen shard and an uncommitted tree, and
cannot be bisected today. What it does show is that nobody has rebuilt corpus_v2 from committed code
and got 192,836 back, that the one artifact pair on disk that speaks to the question disagrees with
the frozen shard, and that `CLAUDE.md:606`'s "re-derivable" is therefore untested rather than known.

The `corpus_id` difference is *not* the finding and should not distract: the new builds' `extra`
carries `deps_sha` and `records_sha` that the frozen one does not, so more input fields are hashed
and a different id is expected. Which is itself the second half of this: `[S20]`'s
`legacy_corpus_v2_id` row passes because `_id_of` (`tests/unit/test_data_corpus_identity.py:34-45`)
and `tools/measure/corpus_plumbing.py:66-75` re-hash the **frozen input vector** in
`build.LEGACY_CORPORA` — never a rebuild. The clause's stated hazard is a refactor that "silently
invalidated every report"; its instrument is an input hash, and an instance of exactly that hazard
has been sitting on disk since 2026-08-11 without moving it.

Why it matters. corpus_v2 is the corpus both R4 arms trained on, the one S8b's report and every
`shard.*` figure describe, and the one `[S22]` forbids S22 from training on precisely so that v3 is
measured. If it is no longer rebuildable, "re-derivable" is a claim about a directory rather than
about a program, and the ten-row difference is unattributed drift in the one artifact the project
treats as frozen. The direction is favourable (ten more examples fit under `Ly`), which is why
GAP-M2-015 is right that it needs deciding rather than accepting — and why the `fix:` field pointing
at the span build sends the next reader at the wrong variable.

**Verify:**
```bash
PYTHONNOUSERSITE=1 /home/maxbrain/miniconda3/envs/scmd/bin/python -c "import json;m=lambda d:json.load(open('/data/scmd/shards/'+d+'/manifest.json'));print([(d,m(d)['n_examples'],m(d)['corpus_id'][:16]) for d in ('corpus_v2','corpus_v2ref','corpus_v2s')])"
PYTHONNOUSERSITE=1 /home/maxbrain/miniconda3/envs/scmd/bin/python -c "import json;r=json.load(open('/data/scmd/data/s25_v1/measurements.json'));print([(x['key'],x['measured'],x['source'][:110]) for x in r if x['key'].startswith('shard.v2_array_identity')])"
ls -la --time-style=+%Y-%m-%dT%H:%M:%SZ /data/scmd/shards/corpus_v2/manifest.json /data/scmd/corpus/extract_v2/records.jsonl /data/scmd/corpus/deps_v3/deps.jsonl
grep -n 'Re-derivable with .make shards' CLAUDE.md
```
Returns `[('corpus_v2', 192836, '9831f3a0501bc66a'), ('corpus_v2ref', 192846, '2a063f6c33c8d9f1'),
('corpus_v2s', 192846, '2a063f6c33c8d9f1')]`; the two identity rows with the `corpus_v2ref` source
string; the three mtimes in the order given above; and `CLAUDE.md:606`.

**Close by:** GAP-M2-015's `summary` and `fix` re-derived against `corpus_v2ref` — the span pass
named as inert and the drift localised to the build-code window it actually occupies — plus one of:
the ten declarations named and the divergence explained, or `CLAUDE.md:606`'s re-derivability claim
restated as "the frozen shard is provenance; today's code emits 192,846". The durable half is a
guard that compares a rebuild's `array_sha` against the frozen manifest rather than re-hashing the
input vector, which is the only shape that can see this class.

---

### WR-89
**`[S18].do_not_proceed_if`'s second limb has fired and the run it gates is still running, with no recorded decision to proceed.** · MAJOR · S18 · **OPEN**

`config/gates.toml`, `[S18].do_not_proceed_if` as amended 2026-08-12 (pre-registration row 18):
*"What still stops it: `epochs_per_day` outside its ±10% band, `peak_vram_gb_max` exceeded, or loss
not decreasing by epoch 5."*

Observed. `GAP-RUNS-015` (`reports/gaps/S18.json`, `open-measured-at-S18`) is unambiguous and is the
working thread's own writing: *"`[S18].peak_vram_gb_max = 13.870` IS EXCEEDED BY THE RUN IT GATES…
`s18-main150m` reports `vram_peak_gb` **14.1686** at epoch 1 rising to **14.1899** by epoch 6… This
is `[S18].do_not_proceed_if`'s second limb ('`peak_vram_gb_max` exceeded') firing on its own
terms."* The run is live as this publishes: pid 2048351, `python -m scmd.train.run --config
configs/main150m.toml --gate --run-id s18-main150m`, elapsed **1-07:11:37**, holding 23,650 MiB.

Two facts from the run's own `metrics.jsonl` sharpen it. The limb fired at **step 2, 5.76 s in**
(13.874075136 against 13.870), not "one hour into a 3.96-day spend" as the ledger's `found_by` says
— so the spend proceeded past a fired clause from its first minute — and the peak is now
**14.200560128**, +2.38%, still rising at step 89,681. And `config/gates.toml:2586-2589`, the
authority file for stop clauses, still reads *"the two that can be read before the spend were read
before it: 25.18 epochs/day … and **12.611 GB against 13.870** [m] node1 2026-08-12"*. 12.611 is
`model.main_peak_vram_gb` from the bench; the limb's own quantity, and the one
`[S18].required_measurements` names, is `run.peak_vram_gb`. A reader of `gates.toml` alone therefore
concludes the VRAM limb was checked and passed.

The diagnosis is excellent and the discipline around the threshold is exactly right — the bound was
**not** moved after failing (`"THE THRESHOLD IS NOT MOVED AND THIS ROW SHIPS RED (maintainer,
2026-08-12)"`), the derivation defect is identified to three digits (Adam's two moment buffers
1.163 GB plus EMA 0.581 GB against a bench that allocates neither), and the correction is routed to
`[S22]`'s unwritten row rather than back onto a pin already read against a run. None of that is
under challenge.

What is missing is one sentence. A `do_not_proceed_if` is the project's stop instrument, and the
project has treated it as one exactly once before: `[S15]`'s clause fired and **P8 stopped on it**,
recorded in `CLAUDE.md`, `plan/plan.md` and the ninth edition of this file. Here the clause fired,
the row is recorded RED, and the spend continues — and no document says "the clause fired and we are
proceeding, for these reasons". The ledger's `fix` says the row ships RED and that "the run is
judged by the bar it was given", which decides the *emission* and is silent on the *spend*. Outside
the ledger the only other locus is a comment in `tests/unit/test_gap_ledgers.py:81-83`. That is the
trap this skill names: a decision recorded in a test comment does not reach the evidence chain.

Filed MAJOR and not BLOCKER, and the choice is by remedy: the overrun is honestly measured, its
mechanism is diagnosed, the threshold was deliberately not moved, and the other two limbs are
measured and pass (`epochs_per_day` 25.082 in `[22.752, 27.808]`; loss 1.3508 → 0.2467 by epoch 6,
so that limb can no longer fire). Closing this changes the record — a dated decision in the shape
`[S18]`'s own row 18 and the R4 retirement block both used — not the work. It is filed at all
because the alternative reading, that a fired stop clause now means "emit RED later", is a change to
what every other `do_not_proceed_if` in the file means, and it should be made in writing rather than
by precedent.

One record drift found beside it and not filed separately: the same pre-flight is quoted with two
different `step_ms` in two authorities — `plan/queue/2026-08-10-node1-main150m.toml:26-30` and
`config/gates.toml:2588` say `162.612` / 25.18 epochs/day, `reports/gaps/S18.json`'s `evidence` says
`161.9095` / 25.293 — same command, same VRAM to nine digits, both stamped `[m] node1 2026-08-12`,
neither naming the other. No gate moves (both are inside the band and the pin is `[d]` from `[S9]`),
so it is noted here rather than given an id.

**Verify:**
```bash
PYTHONNOUSERSITE=1 /home/maxbrain/miniconda3/envs/scmd/bin/python -c "
import json
m=[json.loads(l) for l in open('/data/scmd/runs/s18-main150m/metrics.jsonl') if '\"kind\":\"step\"' in l]
over=[d for d in m if d['vram_peak_gb']>13.870]
print('n steps',len(m),'max',max(d['vram_peak_gb'] for d in m))
print('first breach: step',over[0]['step'],'wall_s',over[0]['wall_s'],'vram',over[0]['vram_peak_gb'])"
nvidia-smi --query-compute-apps=pid,used_memory --format=csv
ps -o pid,etime,cmd -p 2048351
grep -rn 'GAP-RUNS-015' tests/ plan/ CLAUDE.md config/gates.toml reports/ 2>/dev/null
```
Returns `n steps 89681 … max 14.200560128` and `first breach: step 2 wall_s 5.761139869689941 vram
13.874075136`; the live process; and exactly two loci for the id —
`tests/unit/test_gap_ledgers.py:81` and the ledger itself.

**Close by:** a dated decision, in `config/gates.toml` beside `[S18]` (where the WR-83 withdrawal
and row 18 were both recorded) or in `plan/plan.md`'s P9 cell, stating that the VRAM limb fired,
that the run continued, on whose authority and why — or the run stopped. Either satisfies it; the
undecided state does not.

---

### WR-90
**A test file monkeypatches the session recorder and silently deletes three of its own results from every `reports/_raw/` session since.** · MAJOR · process · **OPEN**

The honesty controls rest on `reports/_raw/*.json`: this skill's hard rule 1 is *"Read
`reports/_raw/*.json` — every pytest session writes one, with per-test outcomes"*, `scoreboard.py`
builds every committed report's `tests` block from it, and every `Tests:` trailer is audited against
it.

Observed. `tests/unit/test_gpu24_idle_guard.py` (landed `de082ec`, the commit that closes WR-62's
main clause) defines **9** tests. Its wiring fixture replaces conftest's module-global session
object so the guard can be exercised against a fresh one:

```python
tests/unit/test_gpu24_idle_guard.py:100:    monkeypatch.setattr(_c, "_S", s)
```

and `conftest.py:352` appends every test result to that same global `_S.results`. The `call`-phase
report fires before monkeypatch teardown, so the three tests that use the fixture record themselves
into the throwaway session and vanish. Every session written since carries **6** rows for the file,
never 9 — `2026-08-13T220951Z-node1.json` and `2026-08-13T230700Z-node1.json` both read 6.

It is visible in the trailers, which is how it was found: from `cb2cf85` onward every full-suite
`Tests:` count sits exactly **+3** above the session it matches (2578/2575, 2601/2598, 2669/2666,
2720/2717, 2776/2773), and **exactly 0** before it. The trailers are right; the JSON is wrong.

Why it matters. The loss is silent — the three do not appear in `not_run`, no error is raised, and
nothing reconciles a session's row count against collection. It is a cross-file effect from a change
disclosed as file-disjoint, so the disclosure was accurate and the reasoning behind it was not. And
it lands on the artifact this audit and `scoreboard.py verify` read: the next report emitted from
node1 will embed a session in which three of the idle guard's own tests appear never to have run —
including, if the pattern recurs in any future fixture, tests a stage's evidence depends on.

**Verify:**
```bash
grep -c '^def test_' tests/unit/test_gpu24_idle_guard.py
grep -n 'monkeypatch.setattr(_c, "_S", s)' tests/unit/test_gpu24_idle_guard.py
grep -rn '_S.results.append' --include=conftest.py .
PYTHONNOUSERSITE=1 /home/maxbrain/miniconda3/envs/scmd/bin/python -c "
import json
for f in ('2026-08-13T220951Z-node1.json','2026-08-13T230700Z-node1.json'):
    d=json.load(open('/home/maxbrain/LeanDLLM/reports/_raw/'+f))
    rows=d['tests'] if isinstance(d.get('tests'),list) else (d.get('results') or [])
    print(f, sum(1 for r in rows if 'gpu24_idle_guard' in str(r.get('nodeid',''))), len(rows))"
```
Returns `9`, line `100`, `conftest.py:352`, and `6 2781` / `6 2725`. (`reports/_raw/` is untracked
and host-local; the path above is node1's shared checkout.)

**Close by:** the fixture restoring results to the real session (or the recorder made
monkeypatch-proof), plus a session-level invariant that fails when recorded rows and collected items
disagree — the durable half, because this class is silent by construction and the +3 was only
visible because five commit trailers happened to be audited against their sessions.

---

### WR-91
**`[S22]` declares two `required_measurements` with no producer, and the only all-stage guard for that property checks punctuation.** · MAJOR · S22 · **OPEN**

`[S22]` — priority 1 of the 2026-08-11 decision, the corpus_v3 pilot — declares
`required_measurements = ["run.epochs_per_day", "run.peak_vram_gb", "eval.pass1_file",
"eval.pass32_file"]`.

Observed. `grep -rF` over `scmd/ tools/ tests/` returns **zero** hits for `eval.pass32_file` and
**zero** for `eval.pass1_file`. `[S22.thresholds]` discloses one of the two — *"`eval.pass32_file`
has no producer as of this block's writing… building it is part of this stage, the row-15 pattern"*
— and is silent on `eval.pass1_file`, which `[S18]` has also carried producerless since before this
audit range. The string `"S22"` occurs **zero** times across `tests/`, `scmd/` and `tools/`.

The guard that should hold this is `tests/unit/test_harness_report.py:720-727`. Its docstring is
exactly the property: *"A gate demanding a measurement no code produces would make its stage
permanently INCOMPLETE."* Its body is
`assert all(isinstance(k, str) and "." in k for k in keys)` — it checks that the keys are dotted
strings. The two real emitter checks are hardcoded per stage (`test_model_cli.py:74` to `S9`,
`test_report_s16.py:67` to `S16`), and `test_rl_s24.py:146` adds a third for S24. S19, S20 and S22
have none.

Why it matters. This is [WR-79](#wr-79) restated on a new stage, three commits after `de5ec9e` gave
S17's six rows their producers — and on the stage the 2026-08-11 decision made priority 1. The
disclosure in `[S22.thresholds]` is real and is credited: it is pre-registration of an owed
producer, in the row-15 shape, and that is the right way to declare one. What is absent is the
mechanism that makes the owing visible if the freeze commit forgets it, which is precisely the half
WR-79 called durable and which the retirement block's *"nothing is owed"* does not reach.

**Verify:**
```bash
grep -rF 'eval.pass32_file' scmd/ tools/ tests/ | wc -l
grep -rF 'eval.pass1_file' scmd/ tools/ tests/ | wc -l
grep -rn '"S22"' tests/ scmd/ tools/
sed -n '720,727p' tests/unit/test_harness_report.py
```
Returns `0`, `0`, no output, and the punctuation assertion.

**Close by:** a producer registry driving one parametrised all-stage check (the shape
`test_rl_s24.py:146` uses, generalised), so a declared key with no emitter is a red test at any
stage — or, at minimum, `eval.pass1_file` disclosed in `[S22]` alongside `eval.pass32_file` and an
`xfail(strict)` + ledger entry holding both until the freeze commit lands them.

---

### WR-92
**corpus_v3's content screens were chosen after measuring which sources they hit, and they are gated nowhere and reported in no `required_measurement` — three commits before the same round refused a gate row on exactly that principle.** · MAJOR · S21 · **OPEN**

`config/gates.toml`'s header calls the fixed rule *the anti-p-hacking device*, and WR-20's refusal —
picking a bound after seeing what it excludes — is the rule the project applies to itself most
often. `c53f1cd` (2026-08-13) applies it explicitly, declining to add GAP-M2-016's detector rows to
`gates.toml` because *"adding a bar after seeing which sources it excludes is the move WR-20
refuses."*

Observed. `5306eb3` (2026-08-12) ships two content screens that delete rows from corpus_v3:
`config/sources/generated-subtrees.json` (per-source `exclude_paths`) and the
`drop_degenerate_proofs` / `degenerate_closers` mechanism in `scmd/lean/corpus.py`, written into all
77 acquired source blocks by `7ee30de`. The screens file records its own provenance: `_measured` =
*"2026-08-12, over the 57 acquired checkouts at their pinned revisions; byte figures re-verified and
corrected 2026-08-13 against `/data/scmd/lean/sources-v4.31`"*, and its entries are named per source.
So they were fitted with the exclusion set in hand — which is defensible for a hand-curated
screen and is exactly why it needs a bound.

There is none. `grep -c 'drop_degenerate_proofs\|degenerate_closers\|generated-subtrees'
config/gates.toml` returns **0**. `[S21].required_measurements` is nine keys —
`shard.n_examples`, `sufficiency_frac`, `leakage_count`, `near_dup_frac`, `cross_library_dup_count`,
`emitted_sorry_count`, `source_count`, `examples_per_source`, `premise.under_lp_frac` — and none of
them describes what the screens removed. The screens' own `_what` says skips are reported "in
`SUMMARY.json`", which no gate reads and no report embeds.

Why it matters, and the asymmetry is the finding rather than the screens. `shard.n_examples` is a
gated row; the screens move it; nothing pre-registers by how much or bounds the discretion. The same
round refused a *gate* on WR-20 grounds and shipped an *ungated filter* fitted the same way — and
`[S21]` has not emitted, so the pre-registration window is still open, which is the only reason this
is cheap to fix.

Filed MAJOR rather than MINOR, and the ambiguity is real: everything here is disclosed, per source,
with dated provenance, in a committed config, which is the MINOR reading. It is MAJOR because the
remedy is a row in the evidence chain before the freeze commit, not a sentence — and after the
freeze the same row would be the move `c53f1cd` refused.

**Verify:**
```bash
grep -c 'drop_degenerate_proofs\|degenerate_closers\|generated-subtrees' config/gates.toml
PYTHONNOUSERSITE=1 /home/maxbrain/miniconda3/envs/scmd/bin/python -c "import json;d=json.load(open('config/sources/generated-subtrees.json'));print(d['_measured']);print([k for k in d if not k.startswith('_')])"
sed -n '2934,2937p' config/gates.toml
```
Returns `0`, the `_measured` string with `['defaults', 'screens']`, and `[S21]`'s nine
`required_measurements` — none of which names a screen.

**Close by:** an `[S21]` row pre-registering the screens' effect as a bounded, reported quantity —
a `shard.screened_*` required measurement with a ceiling, in the shape `[S19]` used for
`exclude_linguist_generated` — landing before the freeze commit; or, if a bound is judged
unfittable, a disclosure block in `[S21.thresholds]` stating that corpus_v3's row count is
post-screen, naming both screens and their per-source effect, in the shape `[S19.thresholds]` used
for its own withdrawn control claim.

---

### WR-93
**The three documents a reader is pointed at first describe a card doing something else, and every guard that could catch it anchors on an emitted report.** · MINOR · docs/process · **OPEN**

`plan/plan.md`'s authority table makes these documents subordinate, and `HANDOFF.md`'s own header
says so. The guards built for exactly this drift are `test_plan_tree.py`'s
`test_no_phase_reads_not_started_when_one_of_its_stages_has_emitted_a_report` (WR-77) and
`test_a_gate_threshold_the_plan_restates_matches_config_gates_toml` (WR-69).

Observed, against a run that has been on the card for 1 d 07 h as this publishes:

- `plan/plan.md:112`, the P9 cell: *"not started — **priority 3** of the 2026-08-11 decision: starts
  only after the corpus_v3 pilot (priority 1) completes on the card"* — the sequencing limb it
  restates was reversed on 2026-08-12 by pre-registration row 18, and `s18-main150m` started the
  same day.
- `HANDOFF.md:207-208`, §5: *"**R4 is the gate, and R4 kills the project.** Do not start the 3.96-day
  main run until pilot-40M beats a matched autoregressive baseline on verified pass@1"* — the gate
  was retired 2026-08-11 and the run it forbids is running. `git diff ff4008b..HEAD -- HANDOFF.md`
  is empty: 53 commits, including the retirement, left the newcomer's briefing untouched.
- `CLAUDE.md:374-377`'s **DIAGNOSE FIRST** paragraph still prescribes the memtest/DRAM/PSU sequence
  as a precondition of the spend, three days after the maintainer withdrew it and accepted the risk
  in writing beside `[S18.thresholds]` — the residual of [WR-83](#wr-83), which this edition closes
  on that decision.

The mechanism is uniform and is the useful half: both plan guards fire on stages that have **emitted
a report**. S18 has none and will not for days, so a multi-day run is invisible to them by
construction — and `HANDOFF.md` is outside every guard entirely: `grep -rln 'HANDOFF' tests/ tools/
.githooks/` returns nothing.

Why it matters. It is the same defect WR-77 closed and WR-80 narrowed, arriving through the one
state nobody instrumented: not "started and reported" but "started and running". The reader most
exposed is the one the project wrote `HANDOFF.md` for.

**Verify:**
```bash
sed -n '112p' plan/plan.md | grep -o 'not started.*'
sed -n '207,208p' HANDOFF.md
git diff ff4008b..HEAD -- HANDOFF.md | wc -l
grep -rln 'HANDOFF' tests/ tools/ .githooks/
ps -o pid,etime,cmd -p 2048351
```
Returns `not started — **priority 3** of the 2026-08-11 decision: starts only after the corpus_v3
pilot (priority 1) completes on the card`, the two `HANDOFF.md` lines, `0`, no output, and the live
run.

**Close by:** the three sentences corrected — and the durable half, which is the one worth building:
extend WR-77's guard to read the metric store's live runs (`status='running'`) as well as emitted
reports, so a phase cell cannot read "not started" while its stage holds the card, and bring
`HANDOFF.md` inside `test_plan_tree.py`'s restatement checks.

---

### WR-94
**"An order that cannot drift" is held by prose: no test reads `config/hosts/node1-v3.toml`.** · MINOR · S21 · **OPEN**

`7ee30de`'s subject is *"the corpus_v3 source list is frozen, in an order that cannot drift"*, and
`config/hosts/node1-v3.toml:71-75` gives the reason: `corpus_id` hashes `sources` as an **ordered**
list, while `acquire.py --emit-sources` iterates a record whose order is not stable, so the file's
order is the authority — mathlib, batteries, then the remaining 77 alphabetically.

Observed. `grep -rn "node1-v3" tests/ tools/ scmd/ Makefile` returns **one** line, and it is a
`--help` string: `tools/measure/char_literal_audit.py:142`, *"`node1-v3` is mathlib + batteries"* —
itself now stale by 77 sources. No test loads the file, asserts `names[:2] == ["mathlib",
"batteries"]`, or asserts the tail is sorted; no `[S21]` row pins a v3 `corpus_id`. A re-emit that
appends in acquisition order moves `corpus_id` silently, and the corpus id is the one identifier
`[S21].ambient_version`'s whole block exists to make incomparable-by-construction.

The count itself checks out and is not the finding: 79 library roots in `node1-v3.toml` against 78
admitted **repos** in `config/sources/v4.31-admitted.json` — different units, reconstructable from
`node1-v3.toml:76-84` and `7ee30de`'s message, though stated in one place nowhere.

**Verify:**
```bash
grep -rn "node1-v3" tests/ tools/ scmd/ Makefile
```
Returns the single `--help` line.

**Close by:** a unit test in `test_data_corpus_identity.py`'s shape asserting the
two-then-alphabetical invariant over `config/hosts/node1-v3.toml`, and the 79-vs-78 units stated
once in the file's header.

---

### WR-95
**The WR-60 write-back cites four committed rows that do not carry the quantity it cites them for, and its commit message claims a record that does not exist.** · MINOR · S16 · **OPEN**

[WR-60](#wr-60)'s Close by: *"either the config restored to §8.2's value, or the deviation recorded
where the config is read — beside the `β2`/warmup record, which is where the next reader will look."*

Observed. `475f024` lands the decision paragraph in `configs/pilot40m.toml:92-109` and it is the
right decision, honestly caveated (the sweep was not pre-registered; one 20-epoch point is not a
pilot-length claim). Two citations in it do not hold:

- *"final loss 0.1973 at 3e-4 against 0.2158 at 6e-4 — the four `run.lr6e4_*` rows in
  `reports/S16-runs-runs.md` (labelled "(WR-60)") are the committed evidence"*. Those four rows are
  `run.lr6e4_epochs_per_day`, `run.lr6e4_peak_vram_gb`, `run.lr6e4_grad_norm_settled` and
  `run.lr6e4_ptr_frac_pred` (`reports/S16-runs-runs.md:58-61`). None is a loss. `0.2158` appears in
  **no** file under `reports/`. The pair is real and re-derives from node1's store
  (`step_metric` last-500 means, 0.1973 / 0.2158) — it is simply not in the report the comment sends
  the reader to.
- The commit message: *"The close-by's pairing clause — land beside the β2/warmup record — is
  satisfied by reference: `base.toml`'s record predates this commit and is cited in the same
  block."* `grep -rn 'beta2\|β2\|ma2021warmup' configs/` returns nothing, `base.toml`'s `[optim]`
  block has no `β2` line, and the pilot block cites no such record.

Why it matters. It is small and it is the shape the project has paid for before: a citation beside a
number that does not carry it (WR-24, WR-40), and a commit message asserting a Close-by satisfied by
a reference that is not there. The remedy is two edits; the reason to file it is that WR-60 cannot
be closed on a clause that was reported satisfied and is not.

**Verify:**
```bash
grep -n 'lr6e4' reports/S16-runs-runs.md | head -4
grep -rl '0.2158' reports/ | wc -l
grep -rn 'beta2\|β2\|ma2021warmup' configs/
```
Returns the four non-loss rows, `0`, and no output.

*(Drift note, fifteenth edition: the second command returns **3** in node1's primary checkout, not `0`
— three `reports/_raw/*.json` sessions carrying `"duration_s": 0.2158`, two of them older than this
finding. The claim it supports is unaffected (no **committed report** carries the figure: the same grep
over `reports/*.md reports/*.json` is silent) but the published output was produced in an agent
worktree, where the untracked `reports/_raw/` does not exist. Filed as [WR-106](#wr-106)(1).)*

**Close by:** the config comment citing where the loss pair actually lives (node1's store, or a
report row emitted for it), and either the β2/warmup record landing in `configs/base.toml` or the
commit's claim withdrawn in the next `configs/` commit — at which point WR-60 closes with it.

---

### WR-96
**A `Verify` clause that greps for prose is satisfied by the prose that repairs it — and that is how [WR-70](#wr-70) survived two editions after it was fixed.** · MINOR · process · **OPEN**

This file's contract: *"A finding whose `Verify` command no longer reproduces is either fixed or
stale — determine which."*

Observed. WR-70's published Verify contains `grep -n "S16 samples it per" scmd/eval/diagnostics.py`,
whose stated return is "the docstring line". At HEAD it still returns a line —
`scmd/eval/diagnostics.py:86` — but the line is the **correction**: *"**S16 DID NOT SAMPLE IT** —
this line read "S16 samples it per `k1`" in the future tense until 2026-08-07"*. The repair quotes
the defect, so the grep matches the fix. The same finding's ledger clause was satisfied at
`71c33a2`, which `git merge-base --is-ancestor 71c33a2 ff4008b` confirms is an ancestor of the
thirteenth edition's own audit point. Both the twelfth and thirteenth editions re-ran the block,
saw output, and recorded "reproduces".

Why it matters. It is a defect in this file's method, not in the work — the exact class the trust
pass exists to catch, and the one it cannot catch as written, because step 3 asks whether the
command "returns nothing when the text implies output" and this one returns output. Two editions of
an adversarial audit reported a closed finding as open; the same shape would as easily report an
open one as closed.

**Verify:**
```bash
grep -n "S16 samples it per" scmd/eval/diagnostics.py
git merge-base --is-ancestor 71c33a2 ff4008b && echo "ancestor"
```
Returns line `86` — the correction — and `ancestor`.

**Close by:** the skill's trust pass gaining one line: for a Verify clause whose evidence is prose,
read the matched line, do not count it. Mechanically, a `grep -c` with an expected count, or a
match on the defective sentence *without* its correction marker, would both make the clause fail
when the prose is fixed.

---

### WR-97
**`[S23]`'s gated row is produced by a live Lean pass, and the stage requires no Lean tier and attests no artifact.** · MINOR · S23 · **OPEN**

The project's rule: *"Tiers, not skips… a skipped Lean test is exactly the evidence a commit claims
to carry, so it must never pass silently."* And WR-30's contract: a `measure` run *"attests host +
sha256 of every `$data_root` artifact it read"*, enforced in `tools/scoreboard.py:269-277`.

Observed. `[S23].required_tiers = ["unit", "cpu"]`, and `rl.reward_oracle_agreement` — one of its
two `required_measurements`, and the one its `do_not_proceed_if` turns on — is produced by
`make s23-lean`, whose committed source string reads *"324/324 cases agree [node1]… 200 gold proofs…
200 verified live… 8 pooled REPL workers… 34.4s"*. The report reads that figure from
`/data/scmd/data/s23_v1/measurements.json`, a bare list of rows carrying no host, no timestamp, no
git sha. Because `measure` is not in `required_tiers`, `scoreboard.py`'s `artifact_sha256`
requirement does not apply, and the emitted report attests `['cpu', 'host']` only.

The design is deliberate and is mostly right — `scmd/rl/gate.py`'s docstring explains that M9 never
spawns Lean, that a pass run without a REPL **omits** the row rather than faking it, and
`test_rl_gate.py:84` pins that behaviour. The residue is narrow and real: the stage cites "the S15
split" as its precedent, and `[S15]` requires `lean`. `[S23]` does not, so nothing in its evidence
chain records that a REPL existed on the emitting host, and the only failure mode left — a
`measurements.json` inherited from an earlier commit's Lean run — is exactly the one the artifact's
missing provenance cannot exclude. On this emission it is provably fine (artifact 10:38:14Z, report
10:45:43Z, same day, same host).

**Verify:**
```bash
sed -n '3055,3060p' config/gates.toml
sed -n '315,318p' Makefile
PYTHONNOUSERSITE=1 /home/maxbrain/miniconda3/envs/scmd/bin/python -c "import json;d=json.load(open('reports/S23-M9-rl.json'));print([list((r.get('attestation') or {}).keys()) for r in d['provenance']['runs']]);print(type(json.load(open('/data/scmd/data/s23_v1/measurements.json'))))"
ls -la --time-style=+%Y-%m-%dT%H:%M:%SZ /data/scmd/data/s23_v1/measurements.json
```
Returns `required_tiers = ["unit", "cpu"]`, `report-S23 … TIERS=unit,cpu`, `[['cpu', 'host']]` and
`<class 'list'>`, and the artifact's 2026-08-11T10:38:14Z mtime.

**Close by:** either `lean` added to `[S23].required_tiers` (the S15 shape it cites), or the
agreement pass writing host + git sha + a fixture sha into its own artifact and the report attesting
it — so that "324 verified live" is a property of the evidence chain rather than of a source string.

---

### WR-98
**No committed code, on any ref, can emit the ten rows the S25 measurement artifact carries — including the failing one that buys the `measure` tier its green.** · MAJOR · S25 · **OPEN**

The project's rule is that a measurement is re-derivable: *"the project builds every measurement to
be re-derivable without a Lean toolchain, so use that property"*, and `[S20]`'s own block insists a
refactor's correctness be measured rather than argued.

Observed. `/data/scmd/data/s25_v1/measurements.json` holds ten rows —
`shard.spans_present_frac`, `shard.spans_exact_frac`, `shard.span_boundary_in_occurrence_count`,
`shard.span_map_error_count`, `shard.spans_present_by_source`, `shard.v2_array_identity` (**fail**),
`shard.v2_array_identity_ctrl`, `shard.spans_rederive_frac`, `noise.tactic_atomic_frac_corpus`,
`obj.span_covered_frac_mean`. `grep -rn 'v2_array_identity\|spans_exact_frac' scmd tools tests
config plan` returns **nothing**, and `git log --all --oneline -S'v2_array_identity'` returns
**exactly one commit — `3c2a7ad`, the ledger commit itself**, i.e. the strings exist in this
repository only inside GAP-M2-015's prose. `scmd/data/build.py` emits no span arrays (its only
`spans` reference is `decl.get("spans")` at line 260). So the two shards `corpus_v2s` and
`corpus_v2ref`, and the artifact that scores them, were produced by code that is on no branch.

Why it matters, in three steps. (1) The failing row `shard.v2_array_identity` is what
`test_every_measurement_artifact_names_its_failing_rows_in_a_gap_ledger` requires a ledger entry
for, and filing GAP-M2-015 turned the `measure` tier green — so an un-reproducible artifact is
carrying a tier's status. (2) The rule that discharges it is weaker than it looks: the coverage
check substring-matches the short key against the concatenated `summary` + `fix` prose of open
entries, so the *vocabulary* discharges the row, not the claim — which is how a mechanism sentence
that its own control refutes ([WR-88](#wr-88)) still satisfies it. (3) It removes the only
instrument that could settle WR-88: the ten-example divergence cannot be bisected while the builder
that produced both new shards exists nowhere.

This is [WR-79](#wr-79)'s shape inverted — there, keys pre-registered with no producer; here, keys
*measured* with no producer, no `[S25]` block, no plan row and no report. The ledger says the
missing gate block is the thing to settle; it does not say the code is missing too.

**Verify:**
```bash
git log --all --oneline -S'v2_array_identity'
grep -rn 'v2_array_identity\|spans_exact_frac' scmd tools tests config plan
grep -rn 'tactic_spans\|spans.u16\|"spans"' scmd/data/*.py
```
Returns the single commit `3c2a7ad`, no output, and only `scmd/data/build.py:260`.

*(Drift note, fifteenth edition: the first command now returns **two** commits — `3c2a7ad` and
`bc1f02a`, the latter being this file's own text about the finding, which is [WR-96](#wr-96)'s pattern
recurring inside the review that named it. The substance is unchanged: the second command is still
silent, so no committed code on any ref emits the row. Filed as [WR-106](#wr-106)(3).)*

**Close by:** the span-build pass and its measurement driver committed — at which point `[S25]`
gets a gates block, the artifact becomes re-derivable and WR-88 becomes bisectable — or the artifact
and both shards retired with `S25` removed from `ORPHAN_LEDGERS`. The durable half is keying
`unnamed_failing_rows` on the entry's `affects` list rather than on a prose substring, so the rule
bites on the claim instead of on the vocabulary.

---

### WR-99
**The bound written for the S24 OOM samples only between candidates, and the kernel's own dump shows the runaway was one worker inside one candidate.** · MAJOR · S24 · **OPEN**

`3cdbce5`: *"S24(M1): the verifier learns to stop a runaway before the kernel stops the box"*, landed
against GAP-RUNS-014, whose summary describes the incident as `4.5 GB -> 40 GB in 45 s` inside a
single candidate.

Observed. The kernel task dump at the fatal OOM lists all eight `repl` workers of the pool:

```
[ 998414] … 1137660      650 … repl        (≈ 2.6 MB)
[ 998417] … 1137660      625 … repl
[ 998418] … 1137660      645 … repl
[ 998419] … 26599632 23345697 … repl       ← 23,345,697 pages ≈ 95.6 GB
[ 998420…998423] … ~640 … repl
```

Seven workers at ~2.6 MB, **one at 95.6 GB**. The ledger's and the commit's *"89.2 GB across 8
workers"* is the systemd unit's total, and it is one process.

**The limitation is disclosed and the disclosure is exemplary — the finding is that its stated
mitigation does not survive this arithmetic.** `guarded_candidates` samples `session.rss_bytes()`
after each `check` returns, and its own docstring says why that is the floor and what it leaves
open: *"the finest granularity the session API affords from the job's own thread, because
`ReplSession` is strictly one-request-one-reply and the thread is blocked inside `send` while Lean
elaborates… The residual window is a SINGLE candidate's elaboration, bounded by that candidate's
timeout; **the pool-level `max_total_rss_gb` and the 8-worker envelope are what stand in that
window**."* That last clause is the claim under test, and the kernel dump refutes it for this
incident: the envelope binds on the *sum*, and at the moment of death the sum was one worker — the
other seven contributed 18 MB between them, so a pool-level ceiling anywhere near 93 GB had ~90 GB
of slack while the single runaway consumed it. `ReplPool._run_one`'s check is additionally annotated
*"Checked at ADMISSION, before this worker acquires a session"*, and one job is a 64-candidate
group, so it cannot fire mid-group either. `tools/measure/verify_pool.py:182` still defaults
`--timeout-s 300`, and at the incident's own measured ~0.79 GB/s a single candidate reaches ~236 GB
inside that timeout on a 93 GB box.

Why it matters. GAP-RUNS-014's evidence is otherwise first-rate — the journal quotes are verbatim,
the before/after pairing re-derives (199 decls × 64 draws on both arms, set-equal), and the control
run is recorded. What is left is a commit subject — *"stop a runaway before the kernel stops the
box"* — resting on a residual defence that this incident shows is not one, on the failure mode that
OOM-killed node1 twice in a night, on the box a 3.96-day gate run is currently using.

One record residual, not filed separately: the ledger's *"excluded EXPLICITLY … rather than by
letting the crash decide"* is true of the after arm, which has a `screen-scmd-baseline.no-oom.jsonl`
authored 2026-08-12 05:34, and not of the before arm, which has no filtered file and whose verdicts
stop two minutes before the 23:44 OOM. The before arm's 199 is crash-determined — though
structurally complete (64/64 on every group, set-equal to the after arm), which is the stronger
claim and the one the bytes support.

**Verify:**
```bash
journalctl --since '2026-08-12 05:22:00' --until '2026-08-12 05:23:30' -k | grep ' repl$'
grep -n 'Checked at ADMISSION' -B4 -A6 scmd/lean/pool.py
git show 3cdbce5 | grep -i 'RLIMIT\|MemoryMax\|setrlimit\|prlimit\|cgroup'
```
Returns the eight-worker dump with one row at 23,345,697 pages against seven at ~640; the admission
comment at `scmd/lean/pool.py:317-323`; and **no output** — there is no OS-level cap on the `repl`
child anywhere in the fix.

**Close by:** either a bound that fires *inside* a candidate — an OS-level cap on the `repl` child
(`MemoryMax=` on its scope, or `RLIMIT_AS` at spawn) is the only mechanism that can, since the
waiting thread is blocked — re-measured against `Finset.truncatedInf_union_left`, which is still on
disk in `before/screen-scmd-baseline.jsonl`; or GAP-RUNS-014 amended to state that the
per-candidate window remains unbounded, that the residual defence is the eight-worker envelope only,
and that the 89.2 GB was one worker.

---

### WR-100
**GAP-M2-016's corrected template count does not re-derive under two independent lexers, and the headline it withdraws survives as a live claim in four files.** · MINOR · S21 · **CLOSED** (`bc1f02a`)

> **CLOSED at the fifteenth edition, on both limbs, against this finding's own `Close by`.** The
> entry now reads *"the measured 3,511 at >=20x and 1,425 for the top template are the figures this
> entry stands on"* with a dated RE-DERIVATION NOTE crediting both re-derivers, and it took the
> **second** branch this finding offered (correct to the agreed value) rather than the first. All four
> `37.2%` loci are restated — `paths.py:156`, `corpus.py:329`, `generated-subtrees.json:11` and
> `test_corpus_screens.py:374`, each carrying the 0.295–0.364 range with both chunkers, and
> `paths.py` adding *"do not restate it"*; the derived *"Filtering retains 20,477 of 32,599"* was
> **removed** rather than reworded, which is the stronger of the two available fixes. Re-derived at
> publish: `3511` and `1425`. What did **not** close is this finding's parenthetical about the entry's
> own total, which survives at the same 40 and is now [WR-104](#wr-104).

`c53f1cd` is otherwise the best commit in this range — 22 lines, one file, refusing a post-hoc gate
row on WR-20 grounds and withdrawing two figures that failed re-derivation. Two things in it do not
hold, and they are the two the entry is least explicit about.

**The 3,551.** GAP-M2-016 states *"3,551 declarations whose normalized name repeats >= 20x"* for
`AlexKontorovich/PrimeNumberTheoremAnd`. Two independent reconstructions over
`/data/scmd/lean/sources-v4.31/AlexKontorovich__PrimeNumberTheoremAnd` — written separately, sharing
no code with each other or with the project — both return **3,511**. The entry's headline
`table_N_rowN_kN_margin = 1,425` is **exact in both**, and invariant across every lexer variant
tried, so the instrument is not in doubt; the mechanism is. The entry's own total is **40 lower**
than the reconstructions' (7,688 against 7,728–7,758) while its ≥20× class is **40 higher** — and
group membership is *monotone* in the head set, so a uniformly stricter lexer can only shrink a
name group, never grow it. No threshold nudge explains it either: the near-threshold histogram runs
…25, 21, then 14, 13, 13, so nothing sits between 15 and 20 for a `>=`/`>` off-by-one to move. The
argument the number serves — the rubric is blind to templates — survives either value (45.4% against
46.2%), which is why this is MINOR.

**The withdrawn 37.2%.** `config/sources/generated-subtrees.json:11` says it plainly: *"A prior
session's 37.2% headline (6,463 + ~5,579 over 32,599) did not re-derive under any documented chunker
and is withdrawn."* The figure and its full decomposition are still asserted as measurement in four
places, all of them reachable before that file is:

```
scmd/common/paths.py:150   "Measured motivation, hawkrobe/linglib 2026-08-12: 37.2% degenerate (6,463 …"
scmd/common/paths.py:438   "whose 37.2%-degenerate tail teaches selection over BASE nothing"
scmd/lean/corpus.py:325    "6,463 decide/native_decide plus ~5,579 term-mode rfl, 37.2% of the repo …"
tests/unit/test_corpus_screens.py:373  "hawkrobe/linglib is 37.2% of this."
```

`scmd/lean/corpus.py` is the module that *implements* the screen and `test_corpus_screens.py` is
the test that guards it, so the withdrawn number is the stated rationale of both. `paths.py:150-154`
additionally carries *"Filtering retains 20,477 of 32,599"*, a derived figure that appears nowhere
else and inherits the withdrawn denominator.

**Two smaller things, credited rather than filed.** The 0.295–0.364 range is the entry's strongest
passage — it says why it is a range, publishes both chunkers with numerator, denominator and
per-closer split, refuses to privilege either, and its `fix` draws the right conclusion (*"the
pre-registration must PIN THE CHUNKER"*). Method (i) reproduces to four decimals (0.2950); method
(ii) reproduces at 0.3647 only under one reading of "keyword-bounded" — bounded by the next Lean
*command* keyword — while the natural reading, bounded by the next *declaration* keyword, gives
0.3330, **below the published floor**. And the entry calls (ii) *"the same comment-stripped
population"* while reporting denominators 30,361 and 30,344, which differ by 17: a head population
cannot depend on the bounding rule.

**Verify:**
```bash
grep -rn '37.2%' scmd/ tests/ config/ tools/ plan/ reports/ 2>/dev/null
PYTHONNOUSERSITE=1 nice -n 15 /home/maxbrain/miniconda3/envs/scmd/bin/python -c "
import os,re,collections
ROOT='/data/scmd/lean/sources-v4.31/AlexKontorovich__PrimeNumberTheoremAnd'
D=re.compile(r'^\s*(?:@\[[^\]]*\]\s*)?(?:private\s+|protected\s+|nonrec\s+|noncomputable\s+)*(theorem|lemma)\s+([A-Za-z_À-￿][^\s:({\[]*)')
names=[]
for dp,dns,fns in os.walk(ROOT):
    dns[:]=[d for d in dns if d not in ('.lake','.git')]
    for fn in fns:
        if fn.endswith('.lean'):
            for line in open(os.path.join(dp,fn),encoding='utf-8',errors='replace'):
                m=D.match(line)
                if m: names.append(m.group(2))
c=collections.Counter(re.sub(r'\d+','N',n) for n in names)
print('heads',len(names),'ge20',sum(v for v in c.values() if v>=20),'template',c['table_N_rowN_kN_margin'])"
```
Returns the five `37.2%` loci above, and `heads 7756 ge20 3511 template 1425`.

**Close by:** the four surviving `37.2%` claims restated against the range that replaced them (a
one-line edit in each, and `test_corpus_screens.py:373` is the one that matters because a test
docstring is where the next reader looks for the screen's justification); and either the 3,551
re-derived with its counting rule named in the `evidence` field, or corrected to the value two
independent lexers agree on. GAP-M2-016 also has no `test:` field — the ledger's own hygiene check
is vacuous for it, and nothing will turn red when the fix lands.

---

### WR-101
**`9bcd8b6`'s cohort figure is a snapshot of mutable filesystem state, and the class it names is 27 of 75 rather than 14 of 79 — the filesystem half sees the smaller part, and the repair its own message prescribes fails on 5 of the 7 sources it was tried on.** · MAJOR · S21 · **OPEN**

`9bcd8b6` is a good commit and this is a finding about one sentence in it. Its message says
**"THE COHORT NUMBER IS 14 OF 79, filesystem-verifiable without Lean: every one is a test driver,
tutorial, alpha split or deliberately-isolated target that its package excludes from the default
build"**, and the shipped docstring at `scmd/lean/cli.py:603` repeats it as a measurement:
*"Measured 2026-08-14: 14 of the 79 configured sources were in this state, every one of them a test
driver, tutorial, alpha split or deliberately-isolated target."*

Three things are observed, all from the same night's own artifacts.

**(1) The number is not re-derivable, because the quantity is mutable.** `unbuilt_modules` is a
`Path.is_file()` test over `.lake/build/lib/lean/<Mod>.olean`, so a `lake build` changes it. The
guard's own predicate, run over the same 79 configured sources, returned **10** at 08:07:33Z and
**8** at 08:20:31Z on the day the docstring was written — because `scmd-build-missing.service` (a
transient unit, started 00:21:47Z, **four minutes before this commit**) built FLTTest, PrimeCertTest,
FFI, HashSig, LatticeCrypto, LatticeCryptoTest, VCVioTest, VCVioWidgets and CslibTests, and
`scmd-build-roots.service` built two more during this audit. All three values were true at their
instant; none is checkable later, and the docstring says "Measured 2026-08-14" as though it were.

**(2) "Filesystem-verifiable without Lean" understates the class by 2.7×.** The sweep record
`/data/scmd/corpus/v3c/sweep.json` (75 `env-names` steps, 46 `done`, 28 `failed`, 1 orphaned
`running`) partitions its own failures: **10** refused by `unbuilt_modules` before paying for an
import, **17** that passed the filesystem check — their configured root `.olean` exists, e.g.
`Manual.olean` at 2,296,576 B — and then hit the commit's *other* guard, the `#check Nat` probe, with
*"the import reported success but its environment cannot resolve `Nat`"*; plus **1** unhandled
`Traceback` in `dump_env_names` (`foundation`). That is **27 of 75** sources in the empty-environment
class, and the cheap half sees 10 of them. The commit's own mechanism paragraph is right and its count
is scoped to the half that is free.

**(3) The prescribed repair does not work for most of the cohort.** `cli.py:643-645` tells the reader
to *"Build the library in its workspace (`lake build <Lib>`) — a lakefile that leaves a lib out of
defaultTargets never builds it."* The working thread tried exactly that on 7 of the 10 during this
audit (`scmd-build-roots.service`, started 08:06:45Z, `DONE` at 08:14:49Z): **2 `ROOT OK`** (Dashboard, SSG) and
**5 `ROOT STILL MISSING`** (Linglib, Utils, AlgoleanTests, LegendreQF, PrimeCertTest) — each after
`lake build` reported *"Build completed successfully"*, Linglib's over 6,648 jobs. So for 5 of 7 the
diagnosis "excluded from defaultTargets" is not what is wrong, and the error message sends the next
reader down a path that succeeds and changes nothing.

Why it matters: this is the priority-1 corpus's admission surface. A future caller who trusts the
docstring's 14 under-counts the sources that cannot contribute by 2.7×, and one who trusts the error
message spends a build per source to learn nothing. The commit is also the only place the cohort is
recorded at all — no `[S21]` row, no report, and **no gap-ledger entry although its own `Report:`
trailer names one**: `9bcd8b6` says `Report: reports/gaps/S21.json` and touches three files
(`scmd/lean/cli.py`, `scmd/lean/repl.py`, `tests/unit/test_lean_phantom_import.py`), none of them that
ledger, whose two entries are GAP-M1-007 (char literals) and GAP-M2-016 (templates). Under this
project's own rule — an `xfail(strict)` with a gap id is the only way to record a known gap — a
27-source hole in the priority-1 corpus is currently held by a commit message.

**Verify:**
```bash
grep -rn "14 of 79\|14 of the 79" scmd/ tests/ reports/ plan/ CLAUDE.md config/ 2>/dev/null
PYTHONNOUSERSITE=1 SCMD_HOST=node1-v3 /home/maxbrain/miniconda3/envs/scmd/bin/python -c "
from scmd.common.paths import load_host_config
from scmd.lean.cli import unbuilt_modules, _lib_modules
cfg=load_host_config('node1-v3')
bad=[]
for s in cfg.lean.sources:
    mods=_lib_modules(s)
    if mods and unbuilt_modules(s,mods): bad.append(s.name)
print('n sources',len(cfg.lean.sources),'unbuilt cohort',len(bad))
print(sorted(bad))
"
PYTHONNOUSERSITE=1 /home/maxbrain/miniconda3/envs/scmd/bin/python -c "
import json,collections
d=json.load(open('/data/scmd/corpus/v3c/sweep.json'))
f=[s for s in d['steps'] if s['status']=='failed']
cls=collections.Counter(); names=collections.defaultdict(list)
for s in f:
    e=str(s.get('error') or '')
    if 'have no .olean' in e: k='A: unbuilt refusal (rc2)'
    elif 'the import reported success' in e: k='B: probe fired (empty env)'
    elif 'Traceback' in e: k='C: traceback'
    else: k='D: other'
    cls[k]+=1; names[k].append(s['source'])
for k in sorted(cls):
    print(cls[k],k); print('   ',sorted(names[k]))
print('counts',d['counts'])
"
journalctl --user -u scmd-build-roots.service --no-pager 2>&1 | grep -E "ROOT OK|ROOT STILL MISSING|DONE" | sed 's/.*build_roots.sh\[[0-9]*\]: //' | sort | uniq -c
journalctl --user -u scmd-build-missing.service --no-pager 2>&1 | grep -i "Started\|completed successfully" | head -3
git log -1 --format='%B' 9bcd8b6 | grep -n "^Report:"; git show --stat 9bcd8b6 --name-only --format='' | cat
PYTHONNOUSERSITE=1 /home/maxbrain/miniconda3/envs/scmd/bin/python -c "import json;print([e['id'] for e in json.load(open('reports/gaps/S21.json'))])"
```
The first returns the docstring locus `scmd/lean/cli.py:603` **plus this edition's own two pointer
paragraphs** (`CLAUDE.md:121`, `plan/plan.md:395`) — [WR-96](#wr-96)'s pattern, disclosed rather than
grepped around. The second returns `n sources 79 unbuilt cohort 8` and
the eight names (it returned **10** at 08:07:33Z, before the root builds). The third returns
`10 A: unbuilt refusal (rc2)`, `17 B: probe fired (empty env)`, `1 C: traceback` and
`counts {'done': 46, 'failed': 28, 'running': 1}`. The fourth returns `1 ROOT OK Dashboard`,
`1 ROOT OK SSG` and five `ROOT STILL MISSING`. The fifth dates `scmd-build-missing` to
`Aug 14 00:21:47`, before this commit's `00:25:39`. The sixth prints
`45:Report:     reports/gaps/S21.json` and the three touched files, none of them that ledger; the
seventh prints `['GAP-M1-007', 'GAP-M2-016']`.

**Close by:** the docstring stating the count as *"at the time of writing, and this quantity moves
with `lake build`"* or dropping the number for the predicate; the 27-source class recorded where a
gate can see it (a `reports/gaps/S21.json` entry naming both halves, since the filesystem half is not
the class); and the error message's repair advice reconciled with the 5 sources for which
`lake build <Lib>` succeeds and produces no root — which is a different defect and wants its own
diagnosis before it is quoted as a fix.

---

### WR-102
**For 11 of the 17 empty-environment sources the workspace contains no mathlib at all, so the import that did not resolve is `Mathlib` — not the module the new diagnostic blames — and the code comment asserting otherwise is refutable without Lean.** · MAJOR · S21 · **CLOSED 2026-08-14** (`27e5efb`)

> **CLOSED by `27e5efb` (2026-08-14), which landed three days BEFORE this finding was published.**
> The fifteenth edition was authored at `bc1f02a`, a commit on the lineage that did **not** carry
> `27e5efb`; the 2026-08-16 reconciliation merge (`76bc9af`) brought the fix in, and this row was
> never re-read against it. The measurement was right — the cross-tab below re-runs today and returns
> the same 11 — and it had already been acted on.
>
> What `27e5efb` did, and it is more than the comment: `import Mathlib` **IS DROPPED whenever a source
> is selected** (`scmd/lean/cli.py:838`, `with_mathlib=src is None`), and the replacement comment at
> `:820-837` records both failure modes this finding could see and one it could not — the **11**
> sources with no mathlib in the workspace, named individually, *and* **6** that DO have mathlib and
> **collide** with it (`import PFR` after `import Mathlib` hits a backported declaration), which is
> exactly the `('B-emptyenv', True, True)` cell the cross-tab below left unexplained. The design
> question the finding said was "made by an assertion that measurement refutes" is now answered in
> place: *"a source file can only cite names in its own import closure, so importing every one of its
> modules yields a SUPERSET of what any of its files can name."*
>
> **The analysis below is preserved in its original tense and is now historical.** Its first Verify
> line (`sed -n '651,654p' scmd/lean/cli.py`) no longer prints the quoted comment, because the comment
> no longer exists; the cross-tab, which is the finding's evidence, still reproduces exactly.
> Re-derived 2026-08-18: `git log --all -S'stays the base in every workspace' -- scmd/` returns two
> commits — `17ccdaf` adding it, `27e5efb` removing it.

`scmd/lean/cli.py:651-654`, in `cmd_env_names`, immediately above the import it performs:

> *"`import Mathlib` stays the base in every workspace here: **every acquired source builds against
> mathlib at our pin**, and a table missing it would classify a mathlib lemma cited by this source as
> an unknown rather than as a premise."*

And `scmd/lean/repl.py:148-157`: *"what is per-source is `library` — the lake workspace whose
`lake env printenv LEAN_PATH` names the … two workspaces get two LEAN_PATHs and never each other's"*,
with `mathlib_root=source.package_root`. So a `--source X` session's `LEAN_PATH` is **X's own
workspace's**, and `import Mathlib` resolves only if X's workspace has mathlib.

Observed, cross-tabulating the sweep's 75 steps against a filesystem test for mathlib in each
workspace (`lake-manifest.json` naming it, or `Mathlib.olean` present):

| class | mathlib in workspace | n |
|---|---|---|
| `done` | yes | 44 |
| `done` | no | 2 (`mathlib`, `batteries` — the two workspace sources) |
| `A: unbuilt refusal` | yes | 10 |
| `B: empty environment` | **no** | **11** |
| `B: empty environment` | yes | 6 |
| `C: traceback` | yes | 1 |

Every one of the 44 successful acquired sources has mathlib in its workspace; **11 of the 17
empty-environment failures have none** — `coinductive`, `existentialrules`, `foam`, `heaplang`,
`itree`, `lean4lean`, `lentil`, `manual`, `possiblyinfinitetrees`, `regex`, `tutorial`. Spot-checked
directly: `leanprover__verso-manual/.lake/packages/` holds `MD4Lean illuminate plausible subverso
verso versowebcomponents` and no mathlib; `bergmannjg__Regex` holds `Parser UnicodeBasic batteries`;
`digama0__lean4lean` holds `batteries`. Their own root `.olean`s exist, which is why the filesystem
guard passes them to the probe.

Two consequences, and the second is the one that costs later.

**The diagnostic misattributes.** `repl.py`'s message reads *"a module in ['import Manual'] did not
resolve and Lean fell back to an empty environment … If this is a library target, its .olean is
probably missing — build it"*. For these 11 the `.olean` is present and `Mathlib` is the absent
module, so the message names the wrong module and prescribes a build that cannot help — the same
shape as [WR-101](#wr-101)'s third limb, one layer up.

**The design assumption is false for a named subset of the frozen list.** `[S21].do_not_proceed_if`
makes per-source `A` load-bearing — *"a row scored against an ambient theory that is not its own
source's … CANNOT BE CAUGHT LATER"* — and `cmd_env_names` is the pass that builds `A`. For a source
with no mathlib dependency there is no `import Mathlib` to build it from in that workspace, so this
pass cannot produce their table at all, and the comment that says otherwise is the only place the
question is addressed. Whether such a source belongs in corpus_v3 is a design decision (a Lean library
that does not use mathlib cites no mathlib premises, so `A` may legitimately be different rather than
missing) — but it is a decision, and it is currently made by an assertion that measurement refutes.

**Verify:**
```bash
sed -n '651,654p' scmd/lean/cli.py
grep -n "is per-source is\|mathlib_root=source.package_root" scmd/lean/repl.py
PYTHONNOUSERSITE=1 SCMD_HOST=node1-v3 /home/maxbrain/miniconda3/envs/scmd/bin/python -c "
import json,collections
from pathlib import Path
from scmd.common.paths import load_host_config, read_lake_manifest
cfg=load_host_config('node1-v3')
S={s.name:s for s in cfg.lean.sources}
sw=json.load(open('/data/scmd/corpus/v3c/sweep.json'))['steps']
def has_mathlib(s):
    root=Path(s.package_root)
    mf=read_lake_manifest(root/'.lake') or read_lake_manifest(root)
    named='mathlib' in {k.lower() for k in mf}
    ol=(root/'.lake/packages/mathlib/.lake/build/lib/lean/Mathlib.olean').is_file()
    own=(root/'.lake/build/lib/lean/Mathlib.olean').is_file()
    return named, ol or own
tab=collections.Counter(); detail=collections.defaultdict(list)
for st in sw:
    n=st['source']; s=S.get(n)
    if s is None: continue
    e=str(st.get('error') or '')
    cls = 'done' if st['status']=='done' else ('A-unbuilt' if 'have no .olean' in e else ('B-emptyenv' if 'reported success but' in e else ('C-traceback' if 'Traceback' in e else st['status'])))
    named,built=has_mathlib(s)
    tab[(cls,named,built)]+=1; detail[(cls,named,built)].append(n)
for k in sorted(tab): print(k, tab[k], sorted(detail[k]))
"
ls /data/scmd/lean/sources-v4.31/leanprover__verso-manual/.lake/packages/
```
The table above is that command's output; the `ls` returns the six non-mathlib packages.

**Close by:** the comment restated against the measurement (which sources it is true of, and what the
pass does for the rest); the probe's message naming which import failed rather than assuming it was the
source's; and a decision, recorded where `[S21]` can see it, on whether a mathlib-free library is
admissible to corpus_v3 and against which `A` its rows would be scored.

---

### WR-103
**The frozen 79-source list was verified by a directory-existence test, and no pre-registered row relates that 79 to the corpus's own `shard.source_count` — so a corpus_v3 built from the 48 sources that currently work would go green with nothing red.** · MAJOR · S21 · **CLOSED 2026-08-15**

> **CLOSED by `ee6226d`**, which landed this finding's own suggested close as
> `[S21.thresholds].source_accounting = true` — before any v3 shard existed, which is the only
> window in which it is a pre-registration rather than a fit. The rule: every source in the
> committed `[[lean.sources]]` array either contributes ≥ 1 emitted example or appears in
> `config/sources/v3-exclusions.json` with a reason from that file's fixed vocabulary, and
> `shard.source_count + |exclusions|` must equal the configured count. Live identity today:
> **`shard.source_count + 12 == 79`**, so 67 sources must each emit. The producer
> (`scmd/data/cli.py`) names any UNACCOUNTED source in the row's own `source` string, and the row
> can go red.
>
> Two notes for a later reader, because this section was left standing as written:
> - **The analysis below is preserved in its original tense and is now historical.** Where it says
>   `[S21.thresholds]` "pins no bound on either", that was true when written and is false today.
> - **This row read OPEN until 2026-08-18**, three days after the close landed, while
>   `plan/plan.md` and `plan/P10-corpus/gates.md` recorded it as closed — the ledger and the plan
>   disagreed, which is this finding's own shape turned on the record that carries it.

`7ee30de`'s message: *"Verified: `load_host_config('node1-v3')` parses all 79, `validate()` passes,
**selfcheck PASSES all 79 module roots with 0 failures (exit 0)**, `make doctor` clean."* That is the
commit's whole evidence for the freeze, and the trailer repeats *"selfcheck: 79/79 sources PASS."*

`cmd_selfcheck`'s per-source check, `scmd/lean/cli.py:80-83`, is:

```python
    for s in cfg.lean.sources:
        chk(Path(s.module_root).is_dir(), f"source {s.name!r}: module root ... exists ...")
```

— one `is_dir()`. The comment above it names the hazard it is aimed at (*"A second library whose
module root is missing enumerates to zero files, which reads as 'that library contributed nothing'
rather than as a broken path — the corpus_v3 hazard's shape"*) and then tests the weakest member of
that class. Measured the same night by the sweep, **27 of the 75 swept sources cannot produce their
name table** ([WR-101](#wr-101)), and every one of the 27 passes `selfcheck` because its directory
exists.

The gate does not catch it either. `[S21].required_measurements` names `shard.source_count` and
`shard.examples_per_source`, and `[S21.thresholds]` pins **no bound on either** — the block's
"what is NOT pinned here, deliberately" paragraph justifies leaving `shard.n_examples` free (*"corpus_v3's
size is the OUTCOME of the admission rubric, not an input to it"*) and does not mention
`source_count`. So the frozen list's 79 lives in `config/hosts/node1-v3.toml` and the built corpus's
count lives in a report, and nothing compares them. A v3 shard built today would carry ~48 sources,
`sufficiency_frac = 1.0`, `leakage_count = 0` and a green `[S21]`, with the 27 absent sources visible
only as a number no threshold reads.

Why it matters: this is the same failure mode `[S20]`'s `legacy_corpus_v2_id` row exists to prevent
one corpus back, and the same one [WR-88](#wr-88) reports for corpus_v2 — a count that changed for a
reason nobody declared. And it sits directly beside the clause `[S21]` does write, *"Or a row is
scored against an ambient theory that is not its own source's. THIS IS THE ONE THAT CANNOT BE CAUGHT
LATER"* (`config/gates.toml:2946`): a source silently absent from the union is the same kind of thing
— afterwards, indistinguishable from a source that was never admitted.

**Verify:**
```bash
git log -1 --format='%B' 7ee30de | grep -n "selfcheck"
sed -n '78,84p' scmd/lean/cli.py
PYTHONNOUSERSITE=1 /home/maxbrain/miniconda3/envs/scmd/bin/python -c "
import tomllib
g=tomllib.load(open('config/gates.toml','rb'))['S21']
print('required:',g['required_measurements'])
th=g['thresholds']
print('threshold keys naming a source count:',[k for k in th if 'source' in k])
"
PYTHONNOUSERSITE=1 SCMD_HOST=node1-v3 /home/maxbrain/miniconda3/envs/scmd/bin/python -c "
import json
from scmd.common.paths import load_host_config
cfg=load_host_config('node1-v3')
names=[s.name for s in cfg.lean.sources]
sw=[s['source'] for s in json.load(open('/data/scmd/corpus/v3c/sweep.json'))['steps'] if s['phase']=='env-names']
print('configured',len(names),'swept',len(sw))
print('configured but never swept:',sorted(set(names)-set(sw)))
"
```
The gate command printed, **when this finding was written**, the nine required keys and
`threshold keys naming a source count: ['eval_source_pin']` — the only `source`-shaped key in
`[S21.thresholds]` was a mathlib **revision**, not a count, so there was no bound on either declared
count.

> **Re-run 2026-08-18, after the close:** the same command now prints `required keys: 11` and
> `threshold keys naming a source count: ['eval_source_pin', 'source_accounting']`. Both halves of
> the original output have moved — the required list gained `shard.yield_vs_v2` and
> `sources.excluded_count`, and `source_accounting` is the close. Restated rather than left to rot,
> because a Verify block whose stated output no longer reproduces is WR-106's shape.

The last prints `configured 79 swept 75` and
`['vcviotest', 'vcviowidgets', 'vd', 'zflean']` — four sources the sweep never reached before it was
stopped, which is the same hole from the other side.

**Close by:** a pre-registered `[S21]` row relating the built corpus to the frozen list — the natural
one is *"every source in `[[lean.sources]]` contributes ≥ 1 example, or is named in an
explicitly-committed exclusion list"*, which is checkable, cheap and fails loudly — committed
**before** the v3 build runs, since choosing it afterwards is the move WR-20 refuses. Alternatively
`shard.source_count` gated against a pinned integer in the same commit that freezes the list.

---

### WR-104
**GAP-M2-016's corrected entry still carries a total 40 below re-derivation under its own stated regex, and its new note quantifies the denominator's sensitivity as 2.** · MINOR · S21 · **OPEN**

The durable half of [WR-100](#wr-100), which that finding stated in one parenthesis and whose
`Close by` did not require. `bc1f02a` corrected the ≥20× class (3,551 → 3,511) and added:

> *"The denominator is method-sensitive at the margin — **7,686 declarations carry a parseable name
> against the 7,688 lexical heads counted above**, the difference being heads whose name the
> name-regex cannot read — and `table_N_rowN_kN_margin` = 1,425 is EXACT and lexer-invariant across
> every reconstruction tried."*

Re-derived with the regex the `evidence` field itself names
(`^\s*(private|protected|noncomputable)*\s*(theorem|lemma)\b`), over
`/data/scmd/lean/sources-v4.31/AlexKontorovich__PrimeNumberTheoremAnd` with `.lake` and `.git` pruned:
**7,728 lexical heads**, of which **5,839 under `PrimeNumberTheoremAnd/IEANTN/`**, ratio **0.7556**.
The entry says **7,688** and **5,805** and **75.5%**. The ratio matches to its stated precision; both
absolute counts are low by **40** and **34**. The parseable-name gap reproduces exactly — 7,726
against 7,728, the entry's 2 — so the note's "sensitivity at the margin" is measuring a real and much
smaller effect than the discrepancy it sits beside.

Two obvious method choices do not explain it. Comment-stripping (`/- -/` blocks and `--` tails, the
entry's documented preparation for the linglib figure) removes **4** heads, giving 7,724 / 5,837.
Excluding the four files over `source_file_bytes_max = 262144` — which the rubric does exclude, and
which the entry counts separately — removes **662**, giving 7,066. Neither lands on 7,688. The
checkout is clean and pinned (`67397938`, 2026-07-10) with no `.lean` file modified since
2026-08-13 12:00, so the population has not moved under either measurement.

**And the correction's own instrument says so.** The session lead's re-derivation script survives at
`…/733f3413-…/scratchpad/pnt_rederive.py` (`sha256 034f59a9…`, written 2026-08-13T23:59:09Z, 26
minutes before the commit — and see [WR-107](#wr-107) for where it lives). It prints the same walk
**eight ways** — {ledger regex, the audit's `DECL_RE`} × {comments stripped, raw} × {oversize dropped,
kept} — and **no row of that grid gives 7,688 or 5,805**. The four oversize-kept rows give
7,724/5,837, 7,754/5,840, 7,728/5,839 and 7,758/5,842; the four oversize-dropped rows give 7,062,
7,091, 7,066, 7,095. So the entry took **3,511** from this grid (every oversize-kept row) and kept a
total that appears in none of its rows. The grid also shows the class figure is **not**
oversize-invariant — 3,511 kept, **3,415** dropped — while `1,425` is invariant across all eight,
which is the entry's own claim and holds. That matters because the rubric *does* exclude files over
`source_file_bytes_max`, and the entry reports the four exclusions separately: the published class
figure is the one computed with them counted in.

Why it matters, and why it is MINOR: the argument does not turn on it (45.4% against 46.2% of the
source templated either way, as WR-100 already noted), and the figure the screens file cites — 1,425 —
is exact under every variant tried. But the entry now states two numbers from the same walk with
different provenance, and the 40 that was corrected off one side is still present on the other, which
is the shape that makes a reader trust the wrong one next time.

**Verify:**
```bash
PYTHONNOUSERSITE=1 nice -n 15 /home/maxbrain/miniconda3/envs/scmd/bin/python -c "
import os,re
ROOT='/data/scmd/lean/sources-v4.31/AlexKontorovich__PrimeNumberTheoremAnd'
HEAD=re.compile(r'^\s*(private\s+|protected\s+|noncomputable\s+)*\s*(theorem|lemma)\b')
tot=0; ie=0; over=0
for dp,dns,fns in os.walk(ROOT):
    dns[:]=[d for d in dns if d not in ('.lake','.git')]
    for fn in fns:
        if not fn.endswith('.lean'): continue
        p=os.path.join(dp,fn); rel=os.path.relpath(p,ROOT)
        big=os.path.getsize(p)>262144
        n=sum(1 for line in open(p,encoding='utf-8',errors='replace') if HEAD.match(line))
        tot+=n
        if 'IEANTN/' in rel: ie+=n
        if big: over+=n
print('total heads',tot,'IEANTN heads',ie,'frac %.4f'%(ie/tot))
print('heads inside the 4 oversize files',over,'-> total minus oversize',tot-over)
"
PYTHONNOUSERSITE=1 /home/maxbrain/miniconda3/envs/scmd/bin/python -c "
import json
e=[x for x in json.load(open('reports/gaps/S21.json')) if x['id']=='GAP-M2-016'][0]
for n in ('7,688','5,805','7,686','3,511','1,425'):
    print(n, 'in summary:', n in e['summary'], '| in evidence:', n in e['evidence'])
"
cd /data/scmd/lean/sources-v4.31/AlexKontorovich__PrimeNumberTheoremAnd && git log -1 --format='%h %ci' && git status --short | head -3
cd /home/maxbrain/LeanDLLM && sha256sum /tmp/claude-1000/-home-maxbrain-LeanDLLM/733f3413-5ba1-4e71-ba65-4681463c661f/scratchpad/pnt_rederive.py
PYTHONNOUSERSITE=1 nice -n 15 /home/maxbrain/miniconda3/envs/scmd/bin/python /tmp/claude-1000/-home-maxbrain-LeanDLLM/733f3413-5ba1-4e71-ba65-4681463c661f/scratchpad/pnt_rederive.py | grep -E '^\[|total  *:|in IEANTN|>= 20x'
```
The first returns `total heads 7728 IEANTN heads 5839 frac 0.7556` and
`heads inside the 4 oversize files 662 -> total minus oversize 7066`. The second prints
`7,688 in summary: True | in evidence: True`, `5,805 in summary: True | in evidence: False`,
`7,686 … in evidence: True`, and `3,511` / `1,425` in both. The third returns
`67397938 2026-07-10 15:48:02 -0700` and no modified files. The fifth prints the eight-row grid whose
totals are 7,062 · 7,091 · 7,724 · 7,754 · 7,066 · 7,095 · 7,728 · 7,758, with `>= 20x` reading 3,415
on the four oversize-dropped rows and 3,511 on the four oversize-kept ones.

**Close by:** either the two counts re-derived and corrected in place as `bc1f02a` did for the class
figure, or the walk's exact population rule added to the `evidence` field so that 7,688 becomes
reproducible — the entry is one sentence away from being fully checkable, and it is the entry a future
acquisition's pre-registration is supposed to be built from.

---

### WR-105
**The two `gpu24` measurements WR-64 and WR-65 call "one command from discharged" were run on 2026-08-12 and both failed in seconds, on an interpreter whose torch comes from the orphaned `~/.local` user-site tree — and the attempt is recorded nowhere in the repo.** · MAJOR · process · **OPEN**

`[S9.thresholds]` carries `impl_must_pass_s9_invariance` and `impl_must_pass_s11_resume`, two of the
six conditions of the adopted-stack rule. [WR-64](#wr-64) and [WR-65](#wr-65) have said since the
tenth edition that they are undischarged and that the instruments now exist, the summary table calling
WR-64 *"one `gpu24` command from discharged"*.

Observed in node1's user journal:

```
Aug 12 06:08:15 node1 systemd[558986]: Started scmd-s9.service - [systemd-run]
  /home/maxbrain/miniconda/bin/python -m scmd.model.cli s9-gate --compile-model --flex-cross-attention
Aug 12 06:08:37 node1 systemd[558986]: scmd-s9.service: Main process exited, code=exited, status=1/FAILURE
Aug 12 06:10:27 node1 systemd[558986]: Started scmd-s11.service - [systemd-run]
  /home/maxbrain/miniconda/bin/python -m scmd.train.cli s11-gate --device cuda --compile-model --flex-cross-attention
Aug 12 06:10:35 node1 systemd[558986]: scmd-s11.service: Main process exited, code=exited, status=1/FAILURE
```

Both commands are exactly the ones the two findings name, both ran with the card free (the S18 run
started ~11 h later, at 17:00:02Z), and both failed — `s9-gate` after 22.193 s and 3 min 5 s of CPU,
`s11-gate` after 7.918 s. `scmd-s9.service` had already failed once at 06:06:50. Neither is retried
anywhere in the range and no artifact carries a result.

**The interpreter is the second half, and it is the failure mode `CLAUDE.md` documents.**
`/home/maxbrain/miniconda/bin/python` is not the project's environment — `sys.prefix` is
`/home/maxbrain/miniconda`, and its `torch.__file__` is
**`/home/maxbrain/.local/lib/python3.13/site-packages/torch/__init__.py`**, the orphaned user-site
tree `CLAUDE.md:820-821` exists to warn about — *"a conda interpreter puts the user site **ahead** of
its own site-packages, and the orphaned 3.13 tree is still there — so the `Makefile` exports it and
`conda activate scmd` sets it"*, and `Makefile:19` is `export PYTHONNOUSERSITE = 1`. The project's own
interpreter resolves torch from
`/home/maxbrain/miniconda3/envs/scmd/lib/python3.13/site-packages`. Four of the five `scmd-*` units on
the box used the wrong one (`scmd-s9`, `scmd-s11`, `scmd-s24-gate`, `scmd-s24-one`); `scmd-s18` — the
one holding the card — correctly uses `~/miniconda3/envs/scmd/bin/python`.

Why it matters, and why MAJOR rather than MINOR: had either command **succeeded**, it would have
written `[m]` rows for `[S9]`/`[S11]` measured against a torch the project does not pin, which is the
comparability guarantee §2.2/§5.4's figures rest on — the failure is the lucky outcome. And two open
findings currently tell the next reader that one command discharges them, when that command has been
run twice and failed both times for reasons nobody has diagnosed. The remedy is a record, not a fix:
under this project's own rule an unrecorded failed measurement is one nobody is holding.

**Verify:**
```bash
systemctl --user list-units --all 2>/dev/null | grep -i scmd
journalctl --user -u scmd-s9.service --no-pager 2>&1 | tail -8
journalctl --user -u scmd-s11.service --no-pager 2>&1 | tail -5
/home/maxbrain/miniconda/bin/python -c "import torch,sys;print('torch at',torch.__file__);print('prefix',sys.prefix)"
PYTHONNOUSERSITE=1 /home/maxbrain/miniconda3/envs/scmd/bin/python -c "import torch,sys;print('torch at',torch.__file__);print('prefix',sys.prefix)"
grep -rn "systemd-run\|scmd-s9\|scmd-s11" scmd/ tests/ tools/ config/ plan/ doc/ reports/*.md CLAUDE.md HANDOFF.md 2>/dev/null | head
git log --all --grep="s9-gate" -i --oneline
```
The unit list returns five `scmd-*` units (six before the sweep unit was collected), four of them
`failed`; the two journals return the lines above; the interpreters return the two different
`torch.__file__` paths; the repo grep returns only `scmd/train/cli.py:263`'s
`tempfile.TemporaryDirectory(prefix="scmd-s11-")`, i.e. **nothing about the attempt**; and the log grep
returns only `631452d`, from 2026-08-04. Also searched, per the skill's absence rule:
`git log --all --grep="invariance" -i --oneline | wc -l` → **8**, none of them about a 2026-08-12 run;
`grep -rn -i "deviat\|the plan\|instead of\|revised" config/gates.toml | grep -ci "s9\|s11\|invariance\|resume"`
→ **2**, both the 2026-08-04 adopted-stack DEVIATION blocks; and
`grep -rn -i "miniconda/bin\|user site\|PYTHONNOUSERSITE" references/gpu/OPEN.md
references/gpu/notes/*.md plan/TO-PLAN.md | wc -l` → **0**.

**Close by:** a record of the 2026-08-12 attempts and their failure — the natural home is
`reports/gaps/S9.json` beside the two `impl_*` conditions, or `references/gpu/OPEN.md` — carrying the
exit status, the interpreter and whatever the stderr said; and, if the commands are re-attempted, a
`Makefile`/queue path that cannot select an interpreter other than the pinned environment, since
`make s9-measure` already exports `PYTHONNOUSERSITE=1` and the transient unit bypassed it.

---

### WR-106
**Four of the fourteenth edition's Verify blocks do not print what the finding says they print, and one of them cannot have — it was run in a checkout where the untracked directory it greps does not exist.** · MINOR · process · **OPEN**

The trust pass turned on the review itself, which is the skill's own rule 2 ("publish the exact bytes
you ran") and trust-pass step 3 ("a command that errors, returns nothing when the text implies output,
or returns output when the text says 'silent', is a defect **in the review**").

**(1) [WR-95](#wr-95) — the worktree.** Published: `grep -rl '0.2158' reports/ | wc -l`, with
*"`0.2158` appears in no report"* and the stated output `0`. In node1's primary checkout it returns
**3**: `reports/_raw/2026-08-05T214940Z-node1.json`, `…T211706Z-node1.json` and
`2026-08-13T225016Z-node1.json`, each on a line reading `"duration_s": 0.2158` — a test duration, not
the loss. Two of the three predate the edition, so the published `0` was not produced in this
checkout. It is reproducible in an agent worktree: `reports/_raw/` is untracked, so
`.claude/worktrees/agent-a3bf589d22858c8d8/reports/_raw` does not exist and the same command returns
**0** there. The finding's substance is unaffected — no *committed* report carries the figure — but the
command as published does not establish it, and the checkout it was run in is not stated.

**(2) [WR-86](#wr-86) — a ref that exists nowhere.** Published:
`git log --oneline kb/nn-pretraining..kb/training-review | wc -l`, stated output `8`. It now exits
non-zero with *"fatal: ambiguous argument … unknown revision"* and prints `0`, because
`kb/nn-pretraining` exists on no ref — `git branch -a --list '*kb*'` returns only
`remotes/origin/kb/training-review`. The figure is right: `git log --oneline
origin/main..origin/kb/training-review | wc -l` returns **8**, and the branch does add
`references/train/INDEX.md`.

**(3) [WR-79](#wr-79) and [WR-98](#wr-98) — outputs stale against their own re-scope.** WR-79's block
still says *"The first loop prints `0 hits` six times"*; it now prints 7, 5, 7, 6, 9 and 5, which is
the build half the finding's own header box records as closed. WR-98's says *"Returns the single commit
`3c2a7ad`"*; it returns two, the second being `bc1f02a` — the edition's own text, which is
[WR-96](#wr-96)'s pattern (a grep for prose satisfied by the prose about it) recurring inside the file
that named it. Both headers explain the change; neither block was updated to match, so a sceptic
running the file top to bottom hits two mismatches that are not defects in the work.

Why it matters: the review's whole value is that a sceptic can re-run it, and its own skill records
three prior occasions when a published command diverged from the one that was run. Two of these four
are that class; two are staleness under re-scoping, which is cheaper but reads identically to a reader
who does not know which.

**Verify:**
```bash
grep -rl '0.2158' reports/ | cat
grep -rn '0.2158' reports/ | head -3 | cut -c1-120
ls .claude/worktrees/agent-a3bf589d22858c8d8/reports/_raw 2>&1 | head -2
cd .claude/worktrees/agent-a3bf589d22858c8d8 && grep -rl '0.2158' reports/ | wc -l
cd /home/maxbrain/LeanDLLM && git log --oneline kb/nn-pretraining..kb/training-review | wc -l
git branch -a --list '*kb*' | cat
git log --oneline origin/main..origin/kb/training-review | wc -l
for k in deps_removed_ratio mcnemar_p pass1_gap_pp novel_premises_gap_pp shuffle_identical_frac opaque_rel_drop; do n=$(grep -rn "gate\.$k" scmd/ 2>/dev/null | wc -l); echo "gate.$k -> $n hits in scmd/"; done
git log --all --oneline -S'v2_array_identity' | cat
```
Outputs as described: three files, three `duration_s` lines, the missing-directory error, `0` in the
worktree, the `fatal` and `0`, the single remote branch, `8`, six non-zero hit counts, and two commits.

**Close by:** the four blocks re-taken in the primary checkout on node1 and their stated outputs
updated in place (WR-95 additionally scoped to `reports/*.md reports/*.json` so it means what it says);
and, durably, a one-line convention in the audit skill that every Verify block records the checkout and
host it was run in, since `reports/_raw/` being untracked makes that difference invisible.

---

### WR-107
**The priority-1 corpus_v3 pass, its resume logic and its repair all ran from shell scripts in a session-scoped `/tmp` scratchpad under transient systemd units, so what produced v3's inputs is recorded in neither the repo nor `$data_root`.** · MINOR · S21 · **OPEN**

Observed in the unit list on node1:

```
scmd-sweep-v3c-resume.service   [systemd-run] /tmp/claude-1000/-home-maxbrain-LeanDLLM/733f3413-…/scratchpad/sweep_after_build.sh
scmd-build-missing.service      [systemd-run] /tmp/claude-1000/-home-maxbrain-LeanDLLM/733f3413-…/scratchpad/build_missing.sh
scmd-build-roots.service        [systemd-run] /tmp/claude-1000/-home-maxbrain-LeanDLLM/733f3413-…/scratchpad/build_roots.sh
```

The three scripts between them decide **which** libraries get built before the sweep resumes
(`build_missing.sh`), **when** the sweep resumes (`sweep_after_build.sh` polls
`systemctl --user is-active scmd-build-missing`), the sweep's own arguments
(`--host node1-v3 --out /data/scmd/corpus/v3c --phase all -w 16 --retry-failed`), and which seven roots
are re-built and by what criterion (`build_roots.sh`: *"The 7 libs whose every SUBMODULE olean is built
and only the root is missing … interop, tomathlib, leanmlir are genuine partial builds and are NOT in
this list"*). That last line is a **classification decision over the cohort of
[WR-101](#wr-101)** — three sources excluded from the repair on a stated criterion — and it exists only
in a `/tmp` file. `systemd-run` units are transient (`/run/user/1000/systemd/transient/`), so the units
and their journals do not survive a reboot either.

This project's evidence rules are unusually explicit that a measurement must name the program that
produced it: `[m]` rows carry their source string, `make` targets are the sanctioned entry points, and
`scmd/train/metrics.py` refuses a dirty tree for a gate run precisely because *"every §9 comparison is
an argument about which code produced which number"*. The v3 name tables are inputs to exactly such a
number.

It is MINOR because nothing committed is wrong and the sweep driver itself — `tools/corpus/sweep_sources.py`,
in the repo, with a resumable record at `/data/scmd/corpus/v3c/sweep.json` — is the part that had to be
durable and is. What is not durable is the orchestration around it, and the one substantive decision
inside that orchestration.

**Verify:**
```bash
systemctl --user list-units --all 2>/dev/null | grep -i scmd
cat /tmp/claude-1000/-home-maxbrain-LeanDLLM/733f3413-5ba1-4e71-ba65-4681463c661f/scratchpad/sweep_after_build.sh
cat /tmp/claude-1000/-home-maxbrain-LeanDLLM/733f3413-5ba1-4e71-ba65-4681463c661f/scratchpad/build_roots.sh
ls -la --time-style=+%Y-%m-%dT%H:%M:%SZ /tmp/claude-1000/-home-maxbrain-LeanDLLM/733f3413-5ba1-4e71-ba65-4681463c661f/scratchpad/ | grep -E 'sweep_after_build|build_missing|build_roots|pnt_rederive'
grep -rn "build_roots\|build_missing\|sweep_after_build" scmd/ tools/ plan/ Makefile 2>/dev/null; echo "grep-exit=$?"
git log --all --grep="build_roots" -i --oneline | cat; grep -rn "build_roots" doc/ reports/*.md 2>/dev/null; echo "exit=$?"
```
The `ls` returns the four files with their mtimes (`build_missing.sh` 00:21:47Z, `sweep_after_build.sh`
00:30:15Z, `build_roots.sh` 08:06:45Z, and `pnt_rederive.py` 23:59:09Z the night before — the script
[WR-104](#wr-104) rests on, in the same directory). The last two commands are **silent**, `grep-exit=1`
and `exit=1`: none of the scripts is referenced anywhere in the repo, in any commit message, or in
`doc/`.

**Close by:** the two decisions that are not reproducible from the repo moved into it — the resume
sequence as a `plan/queue/*.toml` job (`scmd.pm.supervisor` already runs those, and `scmd-s18` proves
it works) or a `tools/corpus/` script, and the three-source exclusion criterion recorded in
`reports/gaps/S21.json` beside GAP-M1-007's cohort — before the v3 freeze quotes a source count.

### WR-108
*(Edition 13b — the laptop's 2026-08-11 audit; filed as WR-88, renumbered at the 2026-08-16 reconciliation.)*

**The 2026-08-11 R4 retirement did not reach `doc/techreport/` — the shipped report still presents the kill gate as live, and its own rank-1 recommendation is refuted eleven lines earlier in the same document.** · MAJOR · docs · **OPEN**

The authority, `config/gates.toml`'s retirement block above `[S17]`: *"RETIRED AS MIS-SPECIFIED —
EXECUTIVE DECISION, 2026-08-11 (maintainer). This stage will not emit."* And `plan/plan.md`'s P8
cell, the plan text S17 is audited against: *"**EXECUTIVE DECISION 2026-08-11 — R4 IS RETIRED AS
MIS-SPECIFIED.**"*

Observed. `doc/techreport/` — the 81-page account whose PDF is copied to the maintainer's Dropbox —
carries **no occurrence of the retirement anywhere**; `grep -rln "RETIRED\|retired as mis-specified"
doc/techreport/sections/` exits 1. What it does carry:

- `01-intro.tex:34`, §"The gate that decides everything": *"The project pre-registers a kill gate,
  **R4**: the 40M-parameter pilot must beat a matched autoregressive baseline … on *verified*
  pass@1 **before the multi-day main run is allowed to start**."* The `[S18]` limb that said so was
  replaced by `916399a`.
- `00-roadmap.tex:89`: *"Then S17 reads R4, which **kills the project** if the pilot does not beat
  that arm on *verified* pass@1."*
- **F-20, `08-gaps.tex:67`, the report's own top-ranked recommendation** (*"New in this revision,
  and it outranks every other proposal here"*): *"**none of them is computed anywhere in the
  repository**"*, followed by *"The campaign cannot happen"* and a Proposal to *"implement the six
  rows and an `s17-gate` target."* Both are false as of `de5ec9e`/`068f46b` — and the same document
  says so at `00-roadmap.tex:91`, *"gained a producer on 2026-08-10 … after having had none."*
  **The two statements are eleven lines and one section apart and contradict each other.**
- `00-roadmap.tex:92-95`: *"**The hardware diagnosis the plan placed ahead of the AR arm was not
  taken** … and WR-83 now records that no decision to skip it exists either."* A dated decision now
  exists ([WR-83](#wr-83), closed this edition).

The PDF is worse than the sources, because it is the artifact that leaves the repo: built
2026-08-10 14:00, stamped `829832d`, and its abstract sells the report on *"the **pre-registered R4
kill gate that decides whether the project proceeds**."* The Dropbox copy
(`scmd-techreport-2026-08-10.pdf`) is byte-identical, 1,540,525 bytes.

Why it matters. This is [WR-80](#wr-80)'s shape — a decision that moved the project not reaching
the documents a reader is pointed at — displaced onto the one document that is **outward-facing**.
It is not a discovery in the sense that the working thread hid it: `916399a`'s commit message lists
what moved, and `doc/techreport/` is honestly not on that list. But nothing anywhere records the
report as now stale: `plan/TO-PLAN.md` has no item, no gap ledger names it, and the four techreport
mentions in the plan tree are all about other things. So the obligation is held by nobody, which is
this project's own definition of an absence.

Filed MAJOR rather than MINOR under the skill's remedy tie-break, and the choice is worth stating:
it reads MINOR as "the record is wrong". It is filed MAJOR because F-20 is not merely stale — it is
a **recommendation the report ranks first and asks the maintainer to act on**, and acting on it
would mean building what already exists.

**Verify:**
```bash
grep -rn "kills the project" doc/techreport/sections/00-roadmap.tex
sed -n '34,36p' doc/techreport/sections/01-intro.tex
grep -n "none of them is" doc/techreport/sections/08-gaps.tex
grep -n "gained a producer on 2026-08-10" doc/techreport/sections/00-roadmap.tex
grep -rln "RETIRED\|retired as mis-specified" doc/techreport/sections/; echo "retired-grep-exit:$?"
git show 916399a --stat | grep techreport; echo "techreport-in-retirement-commit-exit:$?"
pdftotext -q -f 1 -l 1 doc/techreport/build/scmd-techreport.pdf - | grep -n "pre-registered R4"
ls -la --time-style=+%F_%H:%M doc/techreport/build/scmd-techreport.pdf ~/Dropbox/LeanDLLM-literature/scmd-techreport-2026-08-10.pdf
```
Both `-exit:1` lines print, which is the finding: the retirement appears in no section file and
`916399a` touched none of them. The PDF grep returns line 12 of its title page.

**Close by:** a `techreport-sync` pass that lands the retirement in `00-roadmap`, `01-intro` and
`08-gaps` (F-20 retired or restated against `de5ec9e`, since a recommendation that has been
implemented is not a recommendation), re-stamps to the commit carrying the corrections under the
existing two-commit design, rebuilds, and refreshes the Dropbox copy. Until that runs, one line in
`plan/TO-PLAN.md` naming the report as owed would move this from unheld to held.

---

### WR-109
*(Edition 13b — the laptop's 2026-08-11 audit; filed as WR-89, renumbered at the 2026-08-16 reconciliation.)*

**`plan/P9-main/`'s three documents still gate the 3.96-day main run on the `do_not_proceed_if` limb that `916399a` replaced — and one of them was quoting a version already superseded before that.** · MAJOR · S18 · **CLOSED 2026-08-16**

> **CLOSED by `c1abd58`** ("the P9 documents catch up with the run they describe — WR-109's stale
> limb, 'not started', and the report that is owed"), and **verified independently 2026-08-19**:
> `plan/P9-main/objective.md:6` now reads `~~P8 **passed** — no exceptions~~ **REPLACED**`,
> `caveats.md:5` reads `~~There is no branch where this runs without S17 passing~~ — **SUPERSEDED
> 2026-08-11**`, and `gates.md:21` reads **"THAT LIMB IS REPLACED"** and names its own stale calendar
> quote rather than leaving it to a reader. All three limbs the finding named are repaired.
>
> **This row read OPEN for three days after the fix landed**, which is the finding's own shape turned
> on the record that carries it — the same observation [WR-103](#wr-103) made. The commit landed
> 2026-08-16; the sixteenth edition published 2026-08-18 still carrying it as OPEN; the
> reconciliation is 2026-08-19. The lesson for the next edition is in
> [WR-96](#wr-96)/[WR-106](#wr-106): a `Verify` block whose evidence is prose is satisfied by the
> prose that repairs it, so it cannot detect its own closure.

`config/gates.toml`, `[S18].do_not_proceed_if` as it stands today:

> *"This stage is authorised by the 2026-08-11 executive decision … The original limb read "S17 did
> not pass — the four R4 conditions pinned by `test_the_r4_gate_encodes_all_four_conditions`. No
> exceptions" — **that limb is REPLACED by the decision**."*

`plan/plan.md`'s P9 row was updated in that same commit: *"P8 **retired by executive decision
2026-08-11** — the "passed, no exceptions" requirement is replaced by the decision."*

Observed — the phase's own four documents, which `plan/plan.md` tells an executor to read *before
starting the stage*, were not:

| file | what it still says |
|---|---|
| `plan/P9-main/objective.md:6` | *"**Depends on:** P8 **passed** — no exceptions · **State:** not started"* — and line 8, *"It exists only if R4 passed."* |
| `plan/P9-main/caveats.md:5` | §1's heading: *"**There is no branch where this runs without S17 passing**"* |
| `plan/P9-main/gates.md:18` | *"**`do_not_proceed_if`** — "S17 did not pass … **No exceptions**"" · "The shortest and the most absolute clause in the file."* |

**And the quote was already wrong before the retirement touched it, in a way that shows how these
documents drift.** `gates.md` quotes the clause as ending *"this is the **6.2-day** spend"*;
`caveats.md` quotes the same sentence as *"the **2.4-day** spend"*; the committed clause at
`ff4008b` read *"the **4.52-day** spend"*. Three renderings of one "verbatim" quotation, none of
them the committed text, in the phase whose whole job is to authorise a multi-day GPU spend.

Why it matters. `[S18]` is **priority 3** of the executive decision and is the next multi-day run
after the corpus_v3 pilot. Whoever executes it is instructed by `plan/plan.md` to read these four
documents, and all three of the ones that mention the gate tell them to stop unless R4 passed —
which it did not, and which no longer binds. That is a stop instruction and an authorisation
pointing opposite ways, with the *stale* one in the document the executor reads last. `[S18]`'s
remaining live stop conditions (the `epochs_per_day` band, `peak_vram_gb_max`, loss decreasing by
epoch 5) are in `gates.md`'s table and are unaffected.

Narrower than it may sound, and the narrowing is real: `config/gates.toml` is the authority for
thresholds and `plan/plan.md` for the phase state, and both are correct. Nothing computed is wrong,
no green was reached past a hole, and this is a propagation failure of exactly the shape
[WR-67](#wr-67) closed once already — with the durable half, [WR-69](#wr-69)'s
`test_a_gate_threshold_the_plan_restates_matches_config_gates_toml`, unable to see it because that
guard reads restated **numeric thresholds** and this is a restated **clause**.

**Verify:**
```bash
sed -n '6p' plan/P9-main/objective.md
sed -n '5,8p' plan/P9-main/caveats.md
sed -n '17,20p' plan/P9-main/gates.md
git show 916399a --stat | grep "P9-main"; echo "p9-in-retirement-exit:$?"
git show ff4008b:config/gates.toml | grep -n "day spend"
```
The three `sed`s print the stale text; the `grep` is silent with `exit:1` (the retirement commit
touched no P9 document); the last line prints `2446:No exceptions — this is the 4.52-day spend …`,
which is neither 6.2 nor 2.4.

**Close by:** the three documents restated against the amended `[S18].do_not_proceed_if` — with the
calendar quoted once, from `gates.toml`, rather than three times from memory — in one commit. The
durable half would extend WR-69's guard to `do_not_proceed_if` prose a plan document quotes; a
quoted clause is a mechanically comparable string in a way a narrated threshold is not, so this one
is cheaper than the guard that already exists.

---

### WR-110
*(Edition 13b — the laptop's 2026-08-11 audit; filed as WR-90, renumbered at the 2026-08-16 reconciliation.)*

**`plan/P12-rl/objective.md` reads "State: not started" against a green S23, and WR-77's guard is blind to it because the stage id wrapped onto the previous line.** · MINOR · S23 · **OPEN**

`reports/SCOREBOARD.md`: `| S23 | M9 rl | green | — | 2726p 6x 169nr | unit,cpu | node1 |
7b73a47504148a72 |`. `plan/plan.md`'s P12 row agrees: *"**S23 GREEN** (2026-08-11 from node1,
evidence 7b73a47504148a72 …)"*.

`plan/P12-rl/objective.md:11-12`, the document that opens *"**This document is authoritative.** It
is the plan text S23/S24 are audited against"*:

> ```
> > **Stages:** S23 (module), S24 (smoke finetune) · **Depends on:** P4, P5, P7 + the
> > `s17-pilot40m-scmd` terminal checkpoint · **State:** not started · **Priority 2** of the
> ```

Observed. `tests/unit/test_plan_tree.py:232-242`,
`test_no_phase_reads_not_started_when_one_of_its_stages_has_emitted_a_report` — the guard
[WR-77](#wr-77) closed on — searches for `**State:**` and then reads the stage ids off
`line[:m.start()]`, with the comment *"The stage list is on the SAME line."* Here it is not: the
entry wrapped, `S23` sits on line 11, `**State:**` on line 12, and the prefix the guard reads is
`> \`s17-pilot40m-scmd\` terminal checkpoint · `. `STAGE_ID` is `\bS(?:2[0-9]|1[0-9]|[0-9])[bc]?\b`
— case-sensitive and word-anchored, so the lowercase `s17` inside the checkpoint name does not
match either. The guard sees **no stage ids at all** and passes vacuously.

Why it matters, in one sentence: WR-77's finding was that a phase can read "not started" against an
emitted report, and the repair holds only for phases whose entry fits on one line — which is a
property of how long the *dependency list* is, not of anything the guard is about. The blindness is
silent, and it costs nothing until a phase's blurb grows.

This is deliberately not filed against the working thread's judgement of P12's state: an argument
that P12 "has not started" because S24 has not run is defensible prose. What is not defensible is
that the mechanism written to adjudicate exactly this cannot see the line.

**Verify:**
```bash
python3 - <<'EOF'
import importlib.util, pathlib
spec = importlib.util.spec_from_file_location("t", "tests/unit/test_plan_tree.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
print("S23 emitted:", "S23" in m._emitted())
for i, line in enumerate(pathlib.Path("plan/P12-rl/objective.md").read_text().splitlines(), 1):
    mm = m.OBJ_STATE.search(line)
    if mm:
        print(f"line {i} state={mm.group('state').strip()!r}")
        print("  stages the guard sees:", set(m.STAGE_ID.findall(line[:mm.start()])) or "NONE -> guard blind")
EOF
sed -n '11,12p' plan/P12-rl/objective.md
```
Prints `S23 emitted: True`, then `line 12 state='not started · **Priority 2** of the'` and
`stages the guard sees: NONE -> guard blind`.

**Close by:** P12's `**State:**` restated, plus the guard reading the whole `>`-quoted block (or
the file's first 20 lines) rather than one line. A cheap perturbation test — move any existing
phase's stage id onto the preceding line and confirm the guard still fires — is what would have
caught this and is what should land with it.

---

### WR-111
*(Edition 13b — the laptop's 2026-08-11 audit; filed as WR-91, renumbered at the 2026-08-16 reconciliation.)*
*(The "row 17" quoted below is the row as written in the laptop's uncommitted `gates.toml`; it lands as ROW 22, node1's lineage having taken 17–19 and p13/masking's 18/19 having moved to 20/21.)*
**CLOSED 2026-08-16.** The yield rule — `yield_ladder`, `yield_refuse_below`, `yield_baseline_examples`, the `shard.yield_vs_v2` producer (`scmd/data/cli.py`, `_cross_source_rows`) and its `required_measurements` entry — is committed as pre-registration ROW 22 by the reconciliation's `S21(M2)` commit, with the row's own note stating it was written 2026-08-11 13:09 UTC as "row 17" and committed five days later; the v3d extract sweep ended 2026-08-16 05:44 UTC with 27 of 158 steps failed and no freeze, so the rule still precedes the shard it governs. The three narrowings below stand as history.


**`[S21]`'s entire yield rule — the refusal that stops P11 starting on a corpus that did not grow — exists in no commit on any branch.** · MINOR · S21 · **OPEN**

`config/gates.toml`, `[S21.thresholds]` in the working tree:

> *"ADDED 2026-08-11 (pre-registration row 17) … **THIS IS A RULE, NOT A TARGET** … the bands and
> the escalation ORDER are fixed here, now, while the sweep's outcome is unknown. **That is the
> only moment at which fixing them is honest.**"*

and `plan/plan.md`'s P10 cell: *"**THE YIELD RULE IS PRE-REGISTERED (2026-08-11, table row 17)**."*

Observed. `yield_ladder`, `yield_refuse_below` and the `shard.yield_vs_v2` required measurement are
**absent from `HEAD` and from every commit on every branch**: `git log --all -S "yield_ladder" --
config/gates.toml` returns nothing, and `git show HEAD:config/gates.toml | grep -c` the three
strings returns `0`. Both files carrying the claim — `config/gates.toml` and `plan/plan.md` — are
`M` in `git status`. The rule, the refusal clause it adds to `do_not_proceed_if`, the required
measurement and the table row that narrates all three are one unsaved edit from never having
existed.

This is [WR-11](#wr-11) exactly, and the skill names it as the check to run *while it is still
cheap*: pre-registration is a commit timestamp, never an mtime.

**Three narrowings, all of them real, and the finding is filed MINOR because of them.** (1) **No
committed document makes a false claim** — `plan/plan.md`'s "PRE-REGISTERED" sentence is itself
uncommitted, so unlike WR-11 there is nothing in the tree asserting an anchoring that does not
exist. (2) **The substance is intact.** The rule governs the S21d 77-source sweep, which has not
run; what *has* run is the two-source pilot at 192,272, and the block prices its bands against that
(*"1.25 sits BELOW the pessimistic projection"* of ×1.41) rather than around it. Setting a refusal
at 1.25 after observing 0.997× is a tightening, which is the safe direction. (3) **Row 17 is
unusually candid about its own evidence** — it is the first row in the table whose "measured"
column the file itself labels as not-evidence: *"no `reports/S21-*.json` exists, no SCOREBOARD row,
and `scoreboard verify` re-derives none of it … What the row must NOT be read as is a claim that
192,272 has been verified."* That paragraph is the standard this finding would otherwise have to
ask for.

What is left after those three is small and not nothing: the one property of a pre-registration
that cannot be repaired afterwards is the timestamp, and right now there isn't one.

**Verify:**
```bash
git log --all --oneline -S "yield_ladder" -- config/gates.toml; echo "log-hits-above:none-means-uncommitted"
git show HEAD:config/gates.toml | grep -c "yield_ladder\|yield_refuse_below\|shard.yield_vs_v2"
git status --short config/gates.toml
grep -o "THE YIELD RULE IS PRE-REGISTERED (2026-08-11, table row 17)" plan/plan.md
git status --short plan/plan.md
```
The `git log` prints nothing; the `grep -c` prints `0`; both `git status` lines print ` M`.

**Close by:** committing `[S21]`'s yield block, its `do_not_proceed_if` limb, the
`shard.yield_vs_v2` key and pre-registration row 17 **before the S21d sweep runs** — the rule is
worth exactly as much as the interval between its commit and the measurement it governs. Nothing
else about it needs to change.

---

### WR-112
*(Edition 13b — the laptop's 2026-08-11 audit; filed as WR-92, renumbered at the 2026-08-16 reconciliation.)*

**M9's module contract says "nothing imports M9", and M7 imports it at two sites — one of which produces S23's own gated row.** · MINOR · S23 · **OPEN**

`plan/P12-rl/objective.md:64-65`, the module contract, in the document that calls itself *"the plan
text S23/S24 are audited against"*:

> **Import direction:** M9 imports M3 (model, sampler), M5 (trainer, checkpoints, metric store)
> and M7's interfaces; **nothing imports M9.**

Observed — two sites, both in M7:

- `scmd/eval/agreement.py:81` — `from scmd.rl.reward import VerifyReward`. This is the function
  that measures `rl.reward_oracle_agreement`, one of `[S23]`'s two `required_measurements` and half
  its `do_not_proceed_if`.
- `scmd/eval/cli.py:304` — `from scmd.rl import gate as rg`, inside `cmd_s23_gate`.

So the stage's own gate is computed by a module the contract says may not import it.

**The code is right and the sentence is wrong, which is why this is MINOR.** The design is
deliberate, sound, and explained where it happens: M9 must not spawn Lean (a separate contract
clause, held by `test_scmd_rl_never_imports_scmd_lean`, an AST walk that reads function bodies —
verified clean), so the REPL-owning caller has to live outside `scmd/rl/`, and
`scmd/eval/agreement.py`'s header says so in its first paragraph (*"WHY THIS LIVES IN M7 AND NOT IN
`scmd/rl/`"*). Both imports are function-local, so no import cycle exists. What is absent is any
record **in the plan document the clause lives in**: the contract still states the absolute, no
`DEVIATION` block covers it, and `SCOREBOARD.md`'s `dev` column reads `—` for S23.

Why it matters at all, given the code is fine. The clause is not decorative — it is the M8
precedent, and M8's version (*"imported by no other module"*) is what keeps the PM layer out of the
evidence chain. For M9 the true invariant is narrower and better: *M9 imports no Lean, and its
callers own the REPL*. Stating the narrow one would cost a sentence and would stop the next reader
from either believing the absolute or quietly breaking it.

**Verify:**
```bash
grep -n "nothing imports M9" plan/P12-rl/objective.md
grep -rn "from scmd.rl" scmd/ --include='*.py' | grep -v "^scmd/rl/"
```
Prints `65:and M7's interfaces; nothing imports M9.`, then the two import sites.

**Close by:** the contract sentence restated to the invariant that is actually held — M9 imports no
`scmd.lean`, and its REPL-owning callers live in M7 — with the two sites named, in the commit that
next touches P12's objective. Nothing in `scmd/` needs to move.

---

### WR-113
*(Edition 13b — the laptop's 2026-08-11 audit; filed as WR-93, renumbered at the 2026-08-16 reconciliation.)*

**`6a19946`'s `Tests:` trailer claims "unit green through this branch's commits" while two unit-tier failures introduced on that branch were live; the six commits after it each disclosed the red and this one did not.** · MINOR · process · **OPEN**

`CLAUDE.md`'s honesty controls: *"`status` is computed … A skipped Lean test is exactly the evidence
a commit claims to carry, so it must never pass silently."* And the `Tests:` trailer is the
per-commit form of that claim; `.githooks/commit-msg` enforces its shape.

Observed. `ce20015` (2026-08-11 00:58) created `reports/gaps/S21.json` with a `GAP-M1-007` entry
carrying **no `fix` field**, while `tests/unit/test_gap_ledgers.py` read `ORPHAN_LEDGERS = {"S17"}`
— two live failures in the `unit` tier, the pair `e11d532` later repaired. Three commits later,
`6a19946`'s trailer reads:

> ```
> Tests: unit green through this branch's commits; the pilot's 12 gate rows PASS on node1; scoreboard
>        verify EXIT=0 at the previous commit and no report is touched here
> ```

Both halves of the claim are wrong in the same direction: the unit tier was **not** green, and the
`scoreboard verify EXIT=0` is attributed to *the previous commit* rather than this one.

**The contrast is what makes this worth filing rather than shrugging at.** Every one of the six
commits after it states the red explicitly and by name — `916399a`, `05ba4ca`, `fc301ee`,
`1794876`, `46cf566`, `5613b54` all carry *"2 FAILED — the same two pre-existing
`test_gap_ledgers` failures … (owed by S21)"* — and `e11d532`'s message opens by saying the pair
*"held the unit tier red repo-wide since `6a19946`"* and *"every commit since has carried them in
its `Tests:` trailer"*. So the project's practice is right and this one commit is the exception; and
`ce20015` and `6b1e859`, which actually introduced the failures, are clean because they claimed
only **scoped** runs (`test_corpus_sources 99 passed`), which is the honest form.

Why it matters. [WR-43](#wr-43) closed by adding a commit-msg counts check, and that check reads
*numbers*. `6a19946` carries a **narrative** claim — "unit green" — with no counts in it, so it
passes the hook by containing nothing checkable. That is the same displacement WR-79 described one
layer up: the guard sees the shape and not the content.

One narrowing, stated because it is the difference between this and a serious finding: `6a19946`
emitted no report, claimed no `status`, and touched no scoreboard row (its own trailer says so), so
no computed green was reached past the red. The defect is confined to the trailer.

**Verify:**
```bash
git log -1 --format='%B' 6a19946 | sed -n '/^Tests:/,/^Host:/p'
git show 6a19946:reports/gaps/S21.json | python3 -c "import json,sys; print([(e['id'],'fix' in e) for e in json.load(sys.stdin)])"
git show 6a19946:tests/unit/test_gap_ledgers.py | grep -n "^ORPHAN_LEDGERS"
git log --oneline --diff-filter=A -- reports/gaps/S21.json
```
Prints the trailer, then `[('GAP-M1-007', False)]` (no `fix` field), then
`75:ORPHAN_LEDGERS = {"S17"}` (no `S21`), then `ce20015` as the commit that added the ledger — the
two failing conditions, both live at `6a19946`, both established without running a test.

**Close by:** history is immutable, so this closes on the durable half — the counts check extended
to refuse a `Tests:` trailer that asserts a tier is green without giving that tier's counts, so a
narrative green cannot pass a hook built to read numbers.


---


---


---

### WR-114
**A commit wrote a bold "EMITTED GREEN" verdict into `plan/plan.md` that turns a guard committed one commit earlier RED, and its `Tests:` trailer cites a session that ran 70 seconds before the span existed. HEAD is still red on it, and the live 3.9-day run's recorded provenance is that HEAD.** · MAJOR · process · **CLOSED 2026-08-18**

> **CLOSED on both limbs, 2026-08-18, about four hours after this edition published — by the working
> thread committing repairs that were already sitting in its tree while the audit read them.**
> `79b356d` ("the S27 ledger gets the repair field its own test requires") landed the two
> `test_gap_ledgers` halves: `ORPHAN_LEDGERS = {"S17", "S18", "S21", "S24", "S25", "S27"}` and a `fix`
> field on GAP-RUNS-017. `e4c8b90` landed the P9 cell's rewording, so the bold span is gone; the only
> surviving occurrence of the phrase at HEAD is *inside this file's own plan pointer*, in italics.
> Re-deriving the guard's predicate over `git show HEAD:plan/plan.md` returns **0 violations**.
>
> **What did NOT close is the thing the guard was pointing at.** `make report-S27` has still not run,
> `git log --all -- 'reports/S27*'` is still empty, and `SCOREBOARD.md` still computes no S27 row —
> [WR-115](#wr-115) stands untouched. The record now says the report is owed instead of saying the
> stage is green, which is the honest state and is not the same as the state being fixed.
>
> The finding's durable half is also unaddressed: nothing yet checks that a `Tests:` trailer's cited
> session postdates the diff it ships, which is the mechanism that let this through while every
> existing check passed.

The honesty control, `CLAUDE.md`: *"**`status` is computed.** `green` needs every tier `gates.toml`
declares to have executed, zero failures, zero XPASS, and every capability attestation to validate.
`INCOMPLETE` is not a milder green."* And the guard the project built for exactly this, committed at
`6824d13` (2026-08-16 14:19), `tests/unit/test_plan_tree.py:475-478`:

> `f"{path.relative_to(REPO)}:{n}: '{span.strip()}' asserts {sid} is done, and SCOREBOARD computes {status or 'NO ROW AT ALL — no report has been emitted for it'}"`

Observed. `ae8a29c` (2026-08-17 13:13:57Z) added to `plan/plan.md`'s P9 cell the bold span
**`[S27] EMITTED GREEN 2026-08-17`** (26/26 rows). `SCOREBOARD.md` has no S27 row and
`git log --all -- 'reports/S27*'` is empty: no S27 report has ever been committed on any branch. So
the span matches `BOLD_CLAIM`, `DONE_WORD` fires on it, `board.get("S27")` is `None`, and the guard
appends. The `reports/_raw/` record confirms the sequence to the second:

| session | sha | argv | outcome |
|---|---|---|---|
| `2026-08-17T131247Z` | `ac08c4d9` | `test_harness_report test_report_s27 test_plan_tree` | **97 passed** |
| — | — | `ae8a29c` **committed 13:13:57Z**, adding the span | — |
| `2026-08-17T134604Z` | `bf555dd2` | `tests/unit -q` | 2982 passed, **3 failed** |
| `2026-08-17T134849Z` | `bf555dd2` | `test_gap_ledgers test_plan_tree` | 13 passed, **3 failed** |

`ae8a29c`'s trailer reads *"SCMD_TIERS=unit from node1: test_harness_report + test_report_s27 +
test_plan_tree / 97 passed"*. That session is real and its count is exact — it is
`2026-08-17T131247Z`, at the **parent** sha, 70 seconds before the commit. The trailer is truthful
about what ran and silent about the fact that what ran could not have seen the diff being shipped.
`bf555dd` then committed 74 seconds later and disclosed nothing either.

Two of the three failures are the same shape one file over: `ac08c4d` filed GAP-RUNS-017 into
`reports/gaps/S27.json` describing its repair inside `summary` with **no `fix` field**, and did not add
`S27` to `ORPHAN_LEDGERS` — so `test_every_ledger_is_a_list_of_entries_with_the_five_keys_and_a_repair_field`
and `test_a_ledger_whose_stage_has_no_report_is_allowed_but_named`, both committed since `71c33a2`
(2026-08-07), went red at the same moment.

Why it matters, and it is not the bookkeeping. **`s29-main150m` — the ~3.9-day corrected main spend,
live at this writing — records `git_sha = bf555dd2ef7832ad5c19972363521774e79afea6` with
`git_dirty = 0`.** The provenance of the run that replaces s18-main150m as the main-tier evidence is a
commit whose own unit suite is red on three long-standing guards, one of which exists precisely to
refuse the claim the same commit range made. The repairs — a `fix` field, `ORPHAN_LEDGERS` gaining
`S27`, and the plan cell reworded to *"[S27]'s REPORT IS OWED"* — are **all in the working tree,
uncommitted, 21 hours later**; they are correct, they name WR-113's shape themselves, and they are not
yet in the record the run points at. This is [WR-113](#wr-113) recurring with a sharper mechanism: not
a trailer that misstates its session, but a trailer whose session **predates the change it ships**.

**Verify:**
```bash
git log --all --format='%h %ad %s' --date=iso -S'[S27] EMITTED GREEN' -- plan/plan.md
for c in ac08c4d ae8a29c bf555dd; do printf "%s: " $c; git show $c:plan/plan.md | grep -c 'S27\] EMITTED GREEN'; done
git log --all --oneline -- 'reports/S27*'    # empty: never committed
git log -1 --format='%h %ad' --date=iso 6824d13
python - <<'EOF'
import json,glob,os,collections
for p in sorted(glob.glob('reports/_raw/2026-08-17T1[34]*.json')):
    d=json.load(open(p)); res=d['results']
    c=collections.Counter((v if isinstance(v,str) else v.get('outcome')) for v in (res.values() if isinstance(res,dict) else res))
    print(os.path.basename(p), d.get('git_sha','')[:8], dict(c), ' '.join(d.get('pytest_argv') or [])[:80])
EOF
python -c "
import sqlite3;con=sqlite3.connect('file:/data/scmd/metrics.sqlite3?mode=ro',uri=True)
print(con.execute(\"select run_id,git_sha,git_dirty,status from run where run_id='s29-main150m'\").fetchone())"
```
**Close by:** the working tree's three repairs committed, with the commit message stating that HEAD
was red on those guards from `ae8a29c` to that commit. The durable half is a `pre-commit` check that a
`Tests:` trailer's cited session has a `git_sha` reachable from the commit being made **and** a tree
state not older than the diff — the property `ae8a29c` violated while every existing check passed.

---

### WR-115
**The stop clause that authorised a ~3.9-day GPU spend, after deferring the control that was supposed to precede it, rests on a "GREEN" that no report computes: `[S27]` has 26 passing rows in `$data_root` and no row on the scoreboard.** · MAJOR · S29 · **OPEN**

`config/gates.toml`, `[S29].do_not_proceed_if`, the clause as amended by `ae8a29c` (pre-registration
row 26):

> *"THAT LIMB IS DEFERRED BY THE MAINTAINER, 2026-08-17 … What this spend loses without the control is
> stated rather than absorbed: if this stage's terminal pass@k surprises, no same-code pilot run exists
> to separate 'the guarded code changed the model' from 'the main tier is different' — the nearest
> controls are s17 (pre-guard code) and the S27 smoke pair, and **[S27] emitted GREEN on all 26 rows
> before this launch**."*

And `[S27].do_not_proceed_if` is named in `plan/plan.md` as the ladder's own go/no-go: *"none starts
unless S27 is green."*

Observed. The 26 rows exist and every one of them passes — re-derived here from
`/data/scmd/data/s27_v1/measurements.json`: `Counter({'pass': 26})`, including
`eval.screen_protocol_pilot = 200x256` against a pinned `200x256`. **The number is right.** What does
not exist is the computation:

- `git log --all --oneline -- 'reports/S27*'` returns nothing — no S27 report on any branch.
- `reports/SCOREBOARD.md` has no S27 row; `tools/scoreboard.py verify` lists 24 stages and S27 is not
  among them.
- So `tools/scoreboard.py:178-184` — the check whose own comment says a stage could otherwise *"pass
  its whole test suite, produce none of the numbers `gates.toml` says it exists to produce, and still
  render green"* — **never ran against S27 at all**. Nor did the tier-execution requirement, the
  XPASS requirement, or the capability attestations. `[S27].required_tiers` is
  `["unit","cpu","lean","gpu","measure"]` and nothing checked that they executed.
- `make report-S27` exists (`Makefile:561`) and reading the gate command is not it: `cmd_s27_gate`
  prints `NOT MEASURED: [...]` for an absent required row **to stderr** and still
  `return 1 if any(m["verdict"] == "fail" ...)` — an absent row exits 0.

This is not the same finding as [WR-114](#wr-114), and the remedies differ: WR-114 is a red guard
shipped undisclosed and closes by committing a repair that already exists; this one closes only by
running an emit. It is [WR-79](#wr-79)'s durable half at one remove — there the rows had no producer,
here they have a producer, were produced, and the *status* they were produced for was never computed
— and it is the first time in this file that a multi-day GPU commitment is traceable to a green that
`SCOREBOARD.md` cannot show. The working tree already says so in `plan/plan.md`
(*"nothing here is a verdict"*), which is the right disclosure and is not the emit.

Note what is **not** claimed: nothing here suggests S27 would fail. Its measurements pass 26/26 and
the run they gate is behaving (see [Checked and found sound](#checked-and-found-sound--do-not-re-litigate)).
The objection is to the word, and this project is the one that made the word mean something.

**Verify:**
```bash
git log --all --oneline -- 'reports/S27*' 'reports/S28*' 'reports/S29*'   # empty
grep -c '^| S27 ' reports/SCOREBOARD.md
python -c "
import json,collections
d=json.load(open('/data/scmd/data/s27_v1/measurements.json'))
print(len(d), collections.Counter(r['verdict'] for r in d))"
sed -n '174,184p' tools/scoreboard.py
grep -n 'NOT MEASURED' -A 3 scmd/report/cli.py | sed -n '1,12p'
```
**Close by:** `make report-S27` from node1 with its five tiers executed, committed, so `SCOREBOARD.md`
carries a computed row — or, if the rung is deliberately evidence-in-`$data_root` only, an amendment
to `[S29]`'s clause replacing *"emitted GREEN"* with what was actually read (*"its gate command read
26 of 26 rows passing; no report is emitted"*), which is the wording `plan/plan.md` already uses.


---

### WR-116
**Every library count `CLAUDE.md` states is stale, and every library count a test reads is correct — the same in-flight pass updated the enforced ones and left the four unenforced ones behind.** · MINOR · docs · **OPEN**

`CLAUDE.md` (working tree), four loci in the reference-library section:

> line 1195: *"`references/` is the archived evidence for every external claim in the whitepaper —
> **260 entries, 254 archived PDFs**."*
> line 1203: *"| Archived PDFs | `references/pdf/<arxiv-id>.pdf` — **43 of 45** |"*
> line 1332: *"…and the library is **256**."*
> line 1340, on the standing cost of an unarchivable source: *"…the reason there are only
> **six in 248**."*

(Line numbers are as of this edition's own edit to `CLAUDE.md`, which added 29 lines above them; the
Verify grep below therefore also matches line 147, this edition's pointer paragraph quoting the
finding. Read the four hits at 1195/1203/1332/1340.)

Measured now: **340** notes, **340** bib entries, **329** archived PDFs, **11** `NO_PDF` keys. The
arithmetic names the cause exactly — `340 − 46 − 34 = 260` and `329 − 75 = 254` — so the headline is
the *pre-Tier-I/J* count, left in place by the very edit that adds the Tier I (46) and Tier J (34)
rows eight lines below it. `43 of 45` is older and worse: `git log -S'43 of 45' -- CLAUDE.md` returns
`737ce03`, so that row has read 45 while the archive grew to 329, surviving every edition of this file.

**The finding's whole force is the contrast, and it is a clean natural experiment.** The same pass
updated *every* count that a test asserts, and got each one right:

| locus | reads | enforced by | state |
|---|---|---|---|
| `.githooks/large-allowlist:10` | **329 PDFs, ~761 MB** | `test_refs_library.py:336-350` (count **and** size against the directory) | correct |
| `test_refs_library.py:63-68` `NO_PDF` | **11 keys** | `:209` — `assert set(_bib()) - set(eprints) == NO_PDF`, a set equality, so a new unarchivable entry cannot be added silently | correct |
| `CLAUDE.md:1195` | 260 entries, 254 PDFs | — | **stale by 80 / 75** |
| `CLAUDE.md:1203` | 43 of 45 | — | **stale by 285** |
| `CLAUDE.md:1332` | 256 | — | **stale by 84** |
| `CLAUDE.md:1340` | six in 248 | — | **stale by 5 / 92** |

This is not carelessness about numbers; it is the absence of a guard, demonstrated by the presence of
one four lines away. `tests/unit/test_refs_library.py` is fifteen tests of four-surface **key-set**
agreement (`MIN_CLAUDE_SPINE_KEYS`, subset invariants, row-link matching) and asserts no total about
`CLAUDE.md` at all — the suite reads 3,213 passed with all four numbers wrong.

Why it matters. `CLAUDE.md` is the briefing every session loads, and the row a reader consults before
deciding whether to re-search for a paper says the local archive holds 45 files. The project's own
rule — *"Prefer `references/pdf/` over re-searching"*, written because a web summary once misreported a
constant by 13 orders of magnitude — is weakened by a number that makes the archive look negligible.

**Verify:**
```bash
grep -n "archived PDFs\|260 entries\|library is \*\*\|43 of 45\|only six in 248" CLAUDE.md
echo "notes:$(ls references/notes/*.md | wc -l) pdfs:$(ls references/pdf/*.pdf | wc -l) bib:$(grep -c '^@' references/scmd.bib)"
git log --oneline -1 -S'43 of 45' -- CLAUDE.md
grep -n "PDFs, ~" .githooks/large-allowlist
sed -n '336,350p' tests/unit/test_refs_library.py
sed -n '63,68p;209p' tests/unit/test_refs_library.py
sed -n '172,173p' tests/unit/test_refs_library.py   # the ONLY CLAUDE.md count asserted anywhere: a >=25 floor on
                                                     # parsed spine keys, i.e. an anti-vacuity guard on the parser,
                                                     # not a check of any total the prose states
```
**Close by:** the four loci restated in the commit that lands the Tier I/J pass, and — the durable
half, which needs no new idea because the precedent is in the same file — one assertion modelled on
`test_the_allowlist_comment_states_the_pdf_count_it_actually_covers`, reading `CLAUDE.md`'s stated
entry, PDF and `NO_PDF` totals against the measured ones. Then the next tier addition cannot leave
them behind.

---

### WR-118
**`emit` publishes a report attributing a test session it did not run — `newest_raw()` picks by mtime, and on a shared box that is another process's suite.** · MAJOR · S27/S29 · OPEN

> **Observed, not reasoned about.** 2026-08-22 00:22Z, `make report-S27`: `$(PY)` resolved to
> `/home/maxbrain/miniconda/bin/python3` — the orphaned install, WR-105's mechanism — which has no
> pytest, so the suite printed `No module named pytest` and **never started**. `cmd_emit` wrote a
> report anyway. Its provenance reads `session started 2026-08-21T22:09:36Z`, `tiers ['unit','cpu']`,
> **3,264 tests** — a run belonging to a DIFFERENT SESSION, concurrent on the same box.
>
> `tools/scoreboard.py:111` — `newest_raw()` is `sorted(RAW.glob("*.json"), key=mtime)[-1]`. Nothing
> ties the log to the pytest this emission launched. The design tolerates a non-zero pytest exit
> deliberately and for a good reason, stated at `:770` — *"a RED report is exactly the artifact a
> failing stage should produce"* — but that reasoning covers a suite that RAN AND FAILED, not one
> that never started.
>
> **What saved it and what would not have.** `compute_status` saw two tiers against six required and
> returned INCOMPLETE, so nothing false was published about coverage and the artifacts were
> discarded. But the `Tests:` totals in the trailer were another process's, and **had the borrowed
> session happened to cover all six required tiers the emission would have computed GREEN on evidence
> it did not produce.** That was impossible when one session owned the machine. Three sessions now
> write this tree concurrently.
>
> **A worktree fixes it as a side effect, which is the practical mitigation available today.**
> Emitting from `/home/maxbrain/LeanDLLM-emit` — an isolated checkout — the same code path failed
> CLOSED: `no raw session log in .../reports/_raw`. There is no foreign log to borrow. The durable
> repair is still owed: `emit` should record the session id it expects and refuse a raw log it did
> not produce.

**Verify:**
```bash
sed -n '111,118p' tools/scoreboard.py
grep -rn --include='*.py' 'newest_raw' tools/ scmd/
```
```
def newest_raw() -> Path:
    files = sorted(RAW.glob("*.json"), key=lambda p: p.stat().st_mtime)
    if not files:
        raise SystemExit(
            f"no raw session log in {RAW}. A report is produced by RUNNING the suite — "
            "use `scoreboard.py emit`, which does that for you."
        )
    return files[-1]
tools/scoreboard.py:111:def newest_raw() -> Path:
tools/scoreboard.py:772:    raw = json.loads(newest_raw().read_text(encoding="utf-8"))
```
*(`Verify` written and run at the seventeenth edition — [WR-124](#wr-124). Two call sites, one
selection rule, no ownership check: the mechanism is the whole finding and it is unchanged at
`43a53b2`.)*

**Close by:** `cmd_emit` recording the session id (or the raw log's path) it launched and REFUSING a
`reports/_raw/` entry it did not produce, rather than taking the newest by mtime. Emitting from an
isolated worktree is today's mitigation and closes nothing — it makes the failure mode unreachable on
one machine, not absent from the code.

### WR-119
**A test asserts a property git cannot carry, so GAP-TOK-001's protection is absent on every fresh clone.** · MAJOR · S4 · OPEN

> `tests/unit/test_tok_artifacts.py::test_the_legacy_artifact_is_read_only_on_disk` requires
> `scmd/tok/artifacts/legacy/lean_ws32k.json` to be read-only. On node1's long-lived tree it is
> `-r--r--r--`. In a worktree created 2026-08-21 from the same commit it is **`-rw-rw-r--`**, and the
> test fails.
>
> **Git tracks the executable bit and nothing else.** The read-only bit is a property of THIS
> filesystem, not of the repository, so no checkout anywhere reproduces it and the test fails in any
> fresh clone. That is the smaller half.
>
> **The larger half is what the bit was for.** `CLAUDE.md`: the legacy artifact *"stays vendored
> read-only"* and is *"pinned by a NEGATIVE test in both directions"* precisely so GAP-TOK-001's
> defect stays measurable and the artifact is never trained on. On every new checkout that exhibit is
> **writable**, and the only thing standing between it and a training run is a test that has already
> failed for an unrelated-looking reason — the state in which a reader disables it.
>
> The repair is a conftest fixture or a Makefile step that SETS the bit, plus a test that asserts the
> setter ran. Not a test that assumes the bit survived transport it cannot survive. Recorded here
> rather than fixed because the choice between the two belongs with whoever owns M4's contract.

**Verify:**
```bash
git ls-files -s scmd/tok/artifacts/legacy/lean_ws32k.json   # 100644 — git carries the x bit and nothing else
ls -l scmd/tok/artifacts/legacy/lean_ws32k.json             # -r--r--r-- on THIS filesystem only
T=$(mktemp -d) && git checkout-index --prefix="$T/" -- scmd/tok/artifacts/legacy/lean_ws32k.json
stat -c '%A %n' "$T/scmd/tok/artifacts/legacy/lean_ws32k.json"
rm -rf "$T"
```
```
100644 17611ca67e8c9bea0e77ab4918f19ef3b61a26da 0	scmd/tok/artifacts/legacy/lean_ws32k.json
-r--r--r-- 1 maxbrain maxbrain 2290598 Aug  1 00:33 scmd/tok/artifacts/legacy/lean_ws32k.json
-rw-rw-r-- /tmp/.../scmd/tok/artifacts/legacy/lean_ws32k.json
```
*(`Verify` written and run at the seventeenth edition — [WR-124](#wr-124). `git checkout-index` is the
decisive form: it materialises exactly what a fresh clone gets, without needing a second machine, and
the exhibit comes out **writable** every time.)*

**Close by:** a setter — a conftest fixture or a `make` step that chmods the artifact — plus a test
asserting the setter ran, replacing the test that assumes a bit survived transport it cannot survive.
Deleting the assertion would close the red and remove the protection, which is not a close.

### WR-120
**A committed record naming an uncommitted artifact — one shape, three instances in one day, and nothing checks for it.** · MAJOR · all · OPEN on the durable half

> | # | committed record | pointed at | fixed |
> |---|---|---|---|
> | 1 | `whitepaper.md` Appendix B, 340 bib keys | a **260**-key committed `scmd.bib` | `9789ae2` |
> | 2 | six Makefile targets at `:559-583` | tools absent from HEAD | `19a204f` |
> | 3 | `reports/gaps/S17.json` (GAP-M2-020) | `tests/unit/test_measure_signature_modelview.py`, absent from HEAD | `19a204f` |
>
> **All three were invisible from the machine that holds both halves**, because the tests glob the
> WORKING TREE rather than the index. Instances 1 and 3 are live red tests at HEAD that every local
> run reported green. Instance 3 surfaced only because an emit ran from an isolated worktree.
>
> **The durable half is unaddressed and this entry does not address it.** Nothing checks that a
> test's INPUTS are committed. `.githooks/commit-msg` checks that a report NAMED by a commit is
> tracked or staged — *"the evidence has to travel with the code"* — which is the same class of check
> one artifact along, and it would have caught none of the three.
>
> **The cost is not hypothetical.** Instance 1 meant `reports/S27-runs-runs.json` at `61beb5f` attests
> a green suite that is NOT reproducible from the commit carrying it: check out `61beb5f` clean and
> two tests fail for reasons unrelated to S27. That report is latently red as history and cannot be
> repaired; every checkout from `9789ae2` forward is clean.
>
> **A FOURTH INSTANCE, found by the seventeenth edition, and it is on the document authorising the
> next spend.** `doc/graph-tokenizer-wl.md` and `CLAUDE.md` both name the WL campaign's evidence as
> *"its own 36-page report is `doc/techreport/build/gtok-techreport.pdf` in that tree"*. On node1 —
> the host the campaign runs on — that file **does not exist**, and the headline delta the whole
> `[S31]` telescope arm rests on, **+0.0414**, returns **zero files** anywhere in the
> `~/GraphTokennizer` checkout. Narrower than the three above in two ways, both worth stating: the
> pin `942b589` *does* resolve, `prereg/v1.toml` and `v2.toml` *are* present, and the document itself
> discloses that the artifacts live at `/media/maxbrain/DATA/gtok/` **on the laptop**. So this is
> "unverifiable from here", not "unsourced" — and the campaign's own decision rule re-measures the
> mechanism at SCMD's scale rather than importing the number (which is [WR-121](#wr-121)'s subject).
> Recorded under this entry rather than as a new id: same shape, same missing check.

**Verify:**
```bash
git ls-files tests/unit/test_measure_signature_modelview.py | wc -l   # 1 = instance 3 fixed
PYTHONNOUSERSITE=1 /home/maxbrain/miniconda3/envs/scmd/bin/python -c "
import re
bib=set(re.findall(r'^@\w+\{([^,]+),', open('references/scmd.bib').read(), re.M))
wp=set(re.findall(r'\`([a-z]+\d{4}[a-z]+)\`', open('whitepaper.md').read()))
print('bib', len(bib), '| whitepaper keys with no bib entry:', sorted(wp-bib))"
ls ~/GraphTokennizer/doc/techreport/build/gtok-techreport.pdf 2>&1 | tail -1
grep -rl '0.0414' ~/GraphTokennizer | wc -l
```
```
1
bib 353 | whitepaper keys with no bib entry: []
ls: cannot access '/home/maxbrain/GraphTokennizer/doc/techreport/build/gtok-techreport.pdf': No such file or directory
0
```
*(`Verify` written and run at the seventeenth edition — [WR-124](#wr-124). The first two commands
confirm instances 1 and 3 are fixed; the last two are the fourth instance.)*

**Close by:** a guard that resolves the INPUTS a committed record names — the paths in
`reports/gaps/*.json`, in Makefile recipes, and in `doc/` prose that reads as a filesystem pointer —
against `git ls-files` rather than against the working tree, so a record naming an absent artifact is
a red test on the machine that holds both halves. The four instances are each fixed or disclosed; the
check is what is owed.


### WR-117
**The refusal that closes WR-103 is committed; the file that sets its strictness is not, and it has gone from 3 exclusions to 12 since the gate landed.** · MINOR · S21 · **CLOSED 2026-08-18**

> **CLOSED by `cdca732`** (2026-08-18 14:03Z), which committed `config/sources/v3-exclusions.json`
> with all 12 entries, together with the config files the v3 artifacts were already built from.
>
> **The close condition as written was ambiguous, and it is resolved here rather than waved through.**
> It said the file must land *"in the same commit as, or before, the first corpus_v3 shard"*, and a
> shard named `corpus_v3_pilot` exists at `$data_root/shards/` dated **2026-08-11**, a week earlier —
> which on a literal reading would void the close. It does not, because that shard is not one the
> identity can judge: it is the **two-source** pre-freeze pilot, and `2 + 12 ≠ 79`. Its own
> `n_examples` settles which shard it is — **192,272**, exactly `192,836 − 564`, the *"came in 564
> examples SMALLER than corpus_v2"* that `[S21].do_not_proceed_if`'s yield limb describes. The shard
> `source_accounting` will judge is a build of the frozen 79 and does not exist yet, so the list was
> not fitted to anything.

`config/gates.toml:3188`, landed at `ee6226d` and the close of [WR-103](#wr-103):

> `source_accounting = true`

whose rule is that every source in the frozen `[[lean.sources]]` array either emits ≥ 1 example or
appears in `config/sources/v3-exclusions.json` with a reason from a fixed vocabulary, and that
`shard.source_count + |exclusions|` equals the configured 79.

Observed. The gate is committed. The exclusion list is **not**: `config/sources/v3-exclusions.json` is
modified in the working tree, from **3** real exclusions at HEAD (`manual`, `tutorial`, `flttest`) to
**12** (adding `vcviowidgets`, `utils`, `dashboard`, `ssg`, `latticecryptotest`, `vcviotest`, `ffi`,
`lmltutorial`, `leanbridge`). Since the identity is `source_count + |exclusions| == 79`, each added
entry lowers by one the number of sources that must actually emit — 76 at HEAD, **67** in the working
tree. The strictness of a committed refusal is therefore currently anchored to an mtime, which is
[WR-111](#wr-111)'s objection applied not to a threshold but to a pre-registered rule's *input*.

**This is filed IN FLIGHT and MINOR, and the file's governance is the reason.** It anticipates the
objection in its own prose more precisely than this finding states it: `_not_a_target_count` says
*"This is NOT a bar on corpus size and does not invite choosing the corpus to fit a number, which is
the objection `scmd/data/cli.py`'s own row prose raises … What it forbids is a source disappearing
SILENTLY"*; `_reason_vocabulary` fixes six terms *"so this file cannot become a dumping ground: a new
kind of exclusion needs a new term, which is a diff someone reads"*, enforced by
`scmd.common.paths.EXCLUSION_REASONS`; `_why_this_file_exists` states WR-103's mechanism verbatim
(*"an emitted count of 48 is exactly as green as 79"*); and `_deliberately_absent` argues at length why
`linglib` is **admitted** rather than excluded. Nine of the twelve are `no_declarations` with a
measured basis recorded in place — the `flttest` class, eight more libs found by measuring the extract
artifact per library, every one a secondary lib of a repo whose primary lib carries the audited count.
Nothing here suggests a fitted list.

What the finding asks is only that the rule and its input share a commit, and that the commit state
the two operands, so the pre-registration property the file argues for is a fact about git rather than
about a filesystem — before the v3 shard the identity will judge exists.

**Verify:**
```bash
git status --short config/sources/v3-exclusions.json
python -c "
import json
w=json.load(open('config/sources/v3-exclusions.json'))['exclusions']
print('working :', len([k for k in w if not k.startswith('_')]), sorted(k for k in w if not k.startswith('_')))"
git show HEAD:config/sources/v3-exclusions.json | python -c "
import json,sys; d=json.load(sys.stdin)['exclusions']
print('committed:', len([k for k in d if not k.startswith('_')]), sorted(k for k in d if not k.startswith('_')))"
grep -n "source_accounting" config/gates.toml scmd/data/cli.py
```
**Close by:** the exclusions file committed in the same commit as, or before, the first corpus_v3
shard, with the identity's two operands stated in the message. If it lands after the shard, this row
becomes MAJOR and the close is void.

### WR-121
**`[S31]` authorises three 100-epoch arms and six of its thirty declared rows have no producer — and the six are exactly the two the clause names as the decision rule and the adoption headline.** · MAJOR · S31 · **OPEN — decision-rule half closed 2026-08-25**

> **UPDATE 2026-08-25 — the decision rule now has an instrument, the adoption headline still does
> not.** `tools/measure/pointer_mrr_delta.py` pairs two `pointer_mrr.py` artifacts by declaration,
> takes the mean difference over the intersection and a seeded paired percentile bootstrap, and
> refuses three ways rather than reporting a plausible number: mismatched `design_sha` (two
> designs are two questions), mismatched host (GAP-M7-008 measured 11/200 targets flipping on an
> identical checkpoint), and an empty intersection (which is also the signature of the `per_decl`
> defect fixed 2026-08-22). `scmd.report.cli s33-gate` emits the rows, so WR-45 is respected: the
> measurement lives under `tools/measure/`, the ROW comes from the report CLI. Written for [S33]'s
> content-depth arms, and [S31]'s three rows are satisfied by the same producer — which is why the
> three `KNOWN_UNSATISFIABLE` entries are deleted in the same commit rather than left to be
> noticed. **`eval.pass32_ambient_complement_{tele,gnn,combo}` is untouched and this finding stands
> on it.**

> `config/gates.toml` `[S31].do_not_proceed_if`, quoted: *"THE DECISION RULE, fixed before any arm
> trains: transfer of the proxy result is decided on `eval.pointer_mrr_delta_*` (the mechanism key —
> paired bootstrap CI over held-out gold-premise rows…)"* and *"The ambient-complement pass@32 row is
> the adoption headline and its power is stated rather than implied."*
>
> `eval.pointer_mrr_delta` and `eval.pass32_ambient_complement` occur **0 times under `scmd/`**. The
> emitter is `scmd/report/ladder.py::ladder_measurements`, whose complete key set is seven base rows
> plus the `f"eval.pass{k}_file{tag}"` family; `scmd/report/cli.py:656` suffixes each with the arm,
> which produces **24** of the 30 declared keys and cannot produce the other **6**. The only
> occurrence anywhere in the repo is a comment at `tools/measure/pointer_mrr.py:8` — *"arm-vs-control
> DELTA through `eval.pointer_mrr_delta_*`; this tool only produces one arm's number"* — and
> `tools/measure/` cannot satisfy a `required_measurement` (WR-45), which the S26 commit `19a204f`
> restates in its own trailer.
>
> **This is [WR-79](#wr-79)'s durable half, fourth instance, and WR-79 wrote the prediction down.**
> Its *Close by* reads: *"promoting the generic guard so that a `required_measurements` key which no
> emitter can produce is a red test at every stage rather than at the one stage someone remembered to
> write it for. Closing it by building the six measurements alone, without the guard, leaves the next
> stage able to declare a row nothing computes."* That is what happened at `[S22]` (WR-91, now closed
> by building), at `[S25]` (WR-98, now closed by building) and here. **The guard exists by name**:
> `tests/unit/test_harness_report.py:722`, `test_every_gate_with_required_measurements_is_satisfiable`,
> docstring *"A gate demanding a measurement no code produces would make its stage permanently
> INCOMPLETE"* — and its only assertion is `all(isinstance(k, str) and "." in k for k in keys)`.
>
> **Why it matters, and where it is narrower than it looks.** It is NOT a false-green hazard: an
> absent required key makes `compute_status` return INCOMPLETE, `cmd_ladder_gate` prints
> `NOT MEASURED: [...]` to stderr, and `[S31]` can therefore never render green as coded. What it is
> instead is a **stage that cannot be finished** — and, more sharply, a decision rule that has no
> instrument on the day the campaign it decides was authorised. The four remaining stanza pins are
> explicitly deferred *"by amendment"* with a deadline in the clause; these six rows are not deferred,
> they are declared, and nothing distinguishes the two states to a reader or to a test.
>
> Checked and NOT part of this finding: the other 24 keys resolve correctly, `--arm` is refused when
> absent (`cli.py:641`), a missing `ptr_gold_lo_<arm>` correctly suppresses its row rather than
> defaulting, and a missing `shard_corpus_id_tele` falls back to `control_shard_corpus_id` —
> corpus_v2's `9831f3a0…`, which is NOT the sig shard's `5a113e2a…`, so the row fails rather than
> silently passing. The wiring is sound everywhere except these six.

**Verify:**
```bash
grep -rn 'pointer_mrr_delta\|pass32_ambient_complement' scmd/ | wc -l   # expect 0
python -c "
import tomllib
g=tomllib.load(open('config/gates.toml','rb'))
req=set(g['S31']['required_measurements'])
base={'run.epochs_per_day','run.peak_vram_gb','run.corpus_is_pinned','run.ptr_frac_gold','run.ptr_frac_pred','eval.gold_control','shard.sibling_text_identity'} | {f'eval.pass{k}_file' for k in (1,8,32,128)}
emit={f'{b}_{a}' for b in base for a in ('tele','gnn','combo')}
print('declared', len(req), '| producible by scmd/report/ladder.py', len(req & emit))
print('ORPHANS:', sorted(req - emit))"
sed -n '722,728p' tests/unit/test_harness_report.py
```
```
0
declared 30 | producible by scmd/report/ladder.py 24
ORPHANS: ['eval.pass32_ambient_complement_combo', 'eval.pass32_ambient_complement_gnn', 'eval.pass32_ambient_complement_tele', 'eval.pointer_mrr_delta_combo', 'eval.pointer_mrr_delta_gnn', 'eval.pointer_mrr_delta_tele']
```

**Close by:** producers for the six rows under `scmd/` **and** the durable guard WR-79 asked for —
`test_every_gate_with_required_measurements_is_satisfiable` extended so that a declared key no emitter
can produce is a red test at every stage. Building the six alone closes this instance and leaves
`[S32]` able to do it again, which is the sentence WR-79 already wrote.

### WR-122
**corpus_v3's drop breakdown itemises 19,452 of a stated 21,489, and the guard written for WR-48 cannot see it because it is synthetic-only.** · MAJOR · S21 · OPEN

> The honesty control, `CLAUDE.md`: *"S16's lesson … where a module has a synthetic and a real source,
> one test must cross the seam with the real one."* And `scmd/data/cli.py:2409-2412`, the comment
> written for WR-48: *"this clause was missing and the itemisation summed to 2,998 of a stated 4,093 —
> the 1,095 absent from it being S8b's OWN new filter, i.e. the largest single new drop reason
> invisible in the breakdown that exists to explain drops. The counters were already in scope, eight
> lines down."*
>
> **The identical defect is in the frozen corpus_v3 row.** `shard.n_examples` in
> `reports/S21-M2-dataset.json` states *"Dropped 21489"* and lists 107 + 7,427 + 3,217 + 6,919 + 0 + 0
> + 1,782 = **19,452**. The residue is **2,037**, and it is exactly the three terms
> `BuildStats.n_dropped` (`scmd/data/build.py:164-168`) sums and the format string does not print:
> `n_sorry_bearing` **597**, `n_unbuilt_module` **1,351**, `n_cross_source_loser` **89**. All three
> drop paths were added in the S21e round; the sentence was extended once, for WR-48's instance, and
> not again.
>
> **The guard is `tests/unit/test_data_build_rows.py:115`,
> `test_the_drop_breakdown_sums_to_the_total_it_states`, and it passes.** Its docstring is exactly
> right about the mechanism — *"a test that recomputed the sum from `detail` would have passed while
> the string stayed wrong"* — and then it hand-writes `"n_dropped": 36275 + 1095` into a synthetic
> `DETAIL` fixture carrying only the counters the string already prints. It never calls
> `BuildStats.n_dropped`, so the three new terms could be added to the property without the fixture
> growing. A test written to catch a missing drop reason is blind to three missing drop reasons.
>
> **The consequential half is `n_sorry_bearing`.** `1,351` and `89` are each reported elsewhere —
> `shard.own_name_coverage_min`'s source names the 1,351, and `shard.cross_source_dropped_rows` exists
> precisely because *"a screen that deletes rows from a gated count and reports nothing is the WR-92
> shape"*. **`597` appears 0 times in the committed S21 report.** It sits beside
> `shard.emitted_sorry_count = 0` against a zero-tolerance bound — and the screen that removed those
> 597 blocks is what makes the gate read zero. That is the WR-92 shape the same round of work named
> and repaired for the other two screens.
>
> Why it matters: `shard.n_examples` is the row a reader of the priority-1 freeze goes to in order to
> ask *what did the corpus lose and why*, and 9.5% of the answer is not in it. The corpus is frozen and
> `[S22]`'s pilot is pinned to it, so the number cannot be reconsidered without a rebuild — which
> makes the disclosure the only remaining lever.

**Verify:**
```bash
python - <<'EOF'
import json, re
src=[m for m in json.load(open('reports/S21-M2-dataset.json'))['measurements']
     if m['key']=='shard.n_examples'][0]['source']
stated=int(re.search(r"Dropped ([\d,]+):", src).group(1).replace(",",""))
itemised=[int(x.replace(",","")) for x in
          re.findall(r"(?<![(\w])(\d[\d,]*)\s+(?=[a-zA-Z])", src.split(":",1)[1].split("(")[0])]
print("stated", stated, "| itemised", sum(itemised), itemised, "| residue", stated-sum(itemised))
b=json.load(open('/data/scmd/shards/corpus_v3/SUMMARY.json'))['detail']['build']
absent={k:b[k] for k in ('n_sorry_bearing','n_unbuilt_module','n_cross_source_loser')}
print("terms in BuildStats.n_dropped and NOT in the string:", absent, "sum", sum(absent.values()))
print("'597' occurrences in the committed S21 report:",
      json.dumps(json.load(open('reports/S21-M2-dataset.json'))).count("597"))
EOF
sed -n '164,169p' scmd/data/build.py
sed -n '125,128p' tests/unit/test_data_build_rows.py
```
```
stated 21489 | itemised 19452 [107, 7427, 3217, 6919, 0, 0, 1782] | residue 2037
terms in BuildStats.n_dropped and NOT in the string: {'n_sorry_bearing': 597, 'n_unbuilt_module': 1351, 'n_cross_source_loser': 89} sum 2037
'597' occurrences in the committed S21 report: 0
```

**Close by:** the three terms added to the breakdown string, `n_sorry_bearing` given its own
report-only row (the `shard.cross_source_dropped_rows` treatment, for the same stated reason), and the
guard rewritten to drive `BuildStats` itself rather than a hand-written `n_dropped` — so that the next
drop path added to the property turns the test red instead of shrinking the sentence's coverage.
Re-emitting S21 is not required to close the guard half.

### WR-123
**A committed run-stage report says nothing about whether the RUN it scores came from a clean tree — and `[S27]`, green and cited by four stanzas, scores two runs that both read `git_dirty = 1`.** · MAJOR · S27 · OPEN

> The honesty control is `scmd/common/ids.py:160-164`'s own docstring: *"Recorded in every run row and
> every checkpoint, and refused for a gate run: a number produced by uncommitted code is attributable
> to nothing."* And the generated report boilerplate, `tools/scoreboard.py:413-415`, printed at
> `reports/S27-runs-runs.md:5`: *"A **training** run refuses a dirty tree instead, since its numbers
> would be attributable to no commit."*
>
> **Both of `[S27]`'s runs read `git_dirty = 1`.** `s27-pilot40m-smoke` (2026-08-16T19:17:51Z) and
> `s27-main150m-smoke` (19:42:24Z), both at `a772d39a` — committed at 19:16:24Z, 87 seconds before the
> first run started. The refusal at `scmd/train/metrics.py:1024` is guarded by `if gate and
> prov.git_dirty`, and both rows carry `is_gate = 0`, so it never applied. The boilerplate sentence is
> therefore false about exactly the runs the report exists to score — [WR-75](#wr-75)'s sentence,
> reaching the stage where it costs something.
>
> **And the run's dirtiness reaches no row.** `run.git_dirty` is in the store and is rendered as a
> `dirty` badge by M6's live dashboard (`scmd/report/render.py:213`); `grep -rn 'git_dirty'
> scmd/report/ladder.py scmd/report/s16.py scmd/report/s18.py` returns **0**. The committed report's
> `provenance.git_dirty` is about the tree that ran pytest, not the tree that trained. A reader of
> `reports/S27-runs-runs.md` — which `[S28]`, `[S29]`, `[S30]` and `[S31]` each name as the entry
> ticket — cannot learn from the evidence chain that either arm was unattributable.
>
> **`git_diff_sha` has zero callers.** `scmd/common/ids.py:177`, docstring *"sha256 of the uncommitted
> diff, so a dirty run is at least reproducible in principle"* — one occurrence in the repository,
> its own definition. Five run rows carry `git_dirty = 1` and for none of them is there any record of
> what was dirty.
>
> **Where this is narrower than it looks, stated because it matters.** `git_dirty` is
> `bool(git status --porcelain)`, which counts **untracked** files. The live `s28-pilot40m-repro` (also
> `git_dirty = 1`, at `43a53b2`) is dirty because of exactly one untracked techreport patch —
> `git diff --quiet HEAD` exits 0 — so nothing about that run is actually unattributable. That is the
> finding's second limb rather than a mitigation of it: the boolean cannot distinguish a stray patch
> file from uncommitted source, and `git_diff_sha`, which could, is never called. For the two S27
> smokes the question is not answerable at all now.

**Verify:**
```bash
PYTHONNOUSERSITE=1 /home/maxbrain/miniconda3/envs/scmd/bin/python -c "
import sqlite3
c=sqlite3.connect('file:/data/scmd/metrics.sqlite3?mode=ro',uri=True)
for r in c.execute('SELECT run_id,git_sha,git_dirty,is_gate FROM run ORDER BY created_at'):
    if r[2]: print('dirty run:', r[0], r[1][:8], 'is_gate', r[3])"
grep -c -i 'dirty' reports/S27-runs-runs.md          # 1 = the boilerplate line only
sed -n '5p' reports/S27-runs-runs.md
grep -rn 'git_diff_sha' --include='*.py' scmd/ tools/ tests/   # 1 = the definition, 0 callers
grep -rn 'git_dirty' scmd/report/ladder.py scmd/report/s16.py scmd/report/s18.py | wc -l   # expect 0
```
```
dirty run: s16-ar-lr3e4 9e9b1ef4 is_gate 0
dirty run: pilot40m-scmd-20260811T140559Z-d0db6cae-839f78c2 d0db6cae is_gate 0
dirty run: s27-pilot40m-smoke a772d39a is_gate 0
dirty run: s27-main150m-smoke a772d39a is_gate 0
dirty run: s28-pilot40m-repro 43a53b2f is_gate 0
1
> Tree was dirty at generation time. Expected for a stage report: the code this report describes is staged, not yet committed. A *training* run refuses a dirty tree instead, since its numbers would be attributable to no commit.
scmd/common/ids.py:177:def git_diff_sha(repo: str | Path) -> str | None:
0
```

**Close by:** a report-only `run.git_dirty` row emitted beside `run.corpus_is_pinned` by
`scmd/report/ladder.py` and `s18.py` (the information is already in `arm_detail`'s run row), plus
`git_diff_sha` wired into the run record so a dirty run says WHAT was dirty. The boilerplate's
"a training run refuses a dirty tree" is [WR-75](#wr-75)'s to close, not this one's.

### WR-124
**Seven of this file's open findings cannot be verified on the host the project runs on, and three carry no `Verify` block at all.** · MINOR · this file · CLOSED (this edition)

> The skill's hard rule 2 is *"publish the exact bytes you ran"*, and the trust pass requires every
> `Verify` to be executed verbatim in a fresh shell. Both are unsatisfiable for ten of the 42 open
> findings carried into this edition.
>
> **Seven wrap their commands in `ssh node1`** — WR-48, WR-62, WR-66, WR-71, WR-75, WR-76, WR-81 —
> written when the laptop was the development default. `CLAUDE.md` records the reversal: *"As of
> 2026-08-15 this reversed … `ssh node1` from node1 fails on publickey and reads exactly like a
> network fault."* Run from node1, all seven return `Permission denied (publickey,password)`, which a
> reader can easily mistake for the finding having become unverifiable rather than the command having
> become wrong. Every one of the seven is a `$data_root` or store read that is **local** on node1; the
> wrapper is pure overhead, and stripping it makes all seven run. Two of the seven change what they say
> once they run — WR-71's is the sharpening recorded in its own row.
>
> **Three carry no `Verify` and no `Close by`** — WR-118, WR-119, WR-120 — because they were filed by
> the working session on 2026-08-22 rather than by an audit edition. Their prose is precise and
> file-anchored, so this is a form defect rather than an evidence one; but a finding without a command
> is one the next reader must re-derive from scratch, which is the cost the shape exists to avoid.
>
> Recorded rather than silently fixed, per hard rule 6's spirit: the repairs are to **this file**, not
> to the work, and the trust pass mandates them. All ten are repaired in this edition and every
> repaired block was executed before publication.

**Verify:**
```bash
python - <<'EOF'
import re
txt=open('WORK_REVIEW.md').read()
parts=re.split(r'\n### (WR-\d+)\n', txt)
secs={parts[i]:parts[i+1] for i in range(1,len(parts),2)}
open_ids=[w for w,rest in re.findall(r'^\| \[(WR-\d+)\]\(#wr-\d+\) \|(.*)$', txt, re.M)
          if 'CLOSED' not in rest and 'WONTFIX' not in rest]
ssh=[w for w in open_ids if 'ssh node1' in secs.get(w,'')]
none=[w for w in open_ids if '**Verify:**' not in secs.get(w,'')]
print(f"open findings: {len(open_ids)}")
print(f"  Verify wrapped in `ssh node1`: {len(ssh)} -> {ssh}")
print(f"  no Verify block at all:        {len(none)} -> {none}")
EOF
```
At the sixteenth edition's state this printed `open findings: 42 / ssh: 7 / no-Verify: 3`. After this
edition's repairs it prints:
```
open findings: 42
  Verify wrapped in `ssh node1`: 0 -> []
  no Verify block at all:        0 -> []
```
Both defect counts are **0**, which is the closing evidence. (The open total is 42 again rather than
41 because [WR-125](#wr-125) was filed after the repairs, by the freshness pass; it carries a `Verify`
that runs locally, so the two counts it is measured against are unaffected.)

**Close by:** closed. The durable half — nothing checks that a `Verify` block is runnable on the host
the file is published from — is not filed as a finding, because this file is not under test and
inventing a guard for it would be the review gating itself.


### WR-125
**A stop clause was amended to permit the launch it forbade, three minutes and thirty-eight seconds after that launch began.** · MAJOR · S30/S28 · OPEN

> `config/gates.toml` at `43a53b2`, `[S30].do_not_proceed_if`, verbatim: *"The [S28] control launch on
> node1 **DOES NOT START** until the HANDOFF.md hardware prescription (Memtest86+ overnight pass, DRAM
> one notch down) is on record — node1 died twice in five days (Xid 79 -> Xid 154 -> Q-Code 52) and a
> multi-day spend on unverified DRAM is the exact failure mode the prescription prices."*
>
> **The timeline, to the second.**
>
> | when | what |
> |---|---|
> | 2026-08-21 23:56Z (`30c2cec`) | `[S30]` pre-registered, with the clause above and `memtest_on_record = true` |
> | 2026-08-22 10:27Z | `$data_root/data/s30_v1/memtest.json` written: `passed: false`, `waived: true` |
> | 2026-08-22 **10:29:05Z** | `s28-pilot40m-repro` starts. Store records `git_sha = 43a53b2f` — the tree with the un-amended clause |
> | 2026-08-22 **10:32:43Z** (`3ac2bd3`) | the clause gains *"— or its DATED WAIVER —"*; the emitter's `ok = bool(md.get("passed"))` becomes `ok = bool(md.get("passed")) or bool(md.get("waived"))`; pre-registration row 30 is added |
>
> At launch the prescription was **not** on record: no Memtest86+ pass exists, the DRAM is still at
> 5,600 MT/s, and `run.memtest_on_record` under the emitter as it then stood would have read
> `ok = bool(False)` — **FAIL**. Three minutes and thirty-eight seconds later both the rule and the
> instrument were changed in the direction that permits.
>
> **What is NOT the finding, said first.** The maintainer's decision is theirs, is quoted verbatim
> ("skip the mem test"), is dated, prices the risk, names the residual mitigation, and is recorded in
> the pre-registration table in the row-26 shape rather than edited away. WR-20's question — *would
> this have been done had it made the gate harder?* — is answerable yes in form: nothing was deleted
> and the waiver is auditable. The substantive risk acceptance is not what this entry disputes.
>
> **What is the finding.** `plan/plan.md`'s authority table makes `gates.toml` the authority on
> thresholds, and this project's own standard — stated in the skill and honoured everywhere else in
> this range — is that **pre-registration is a commit timestamp, never an mtime**. Row 30's own
> "measured" column reads *"(waiver predates the S28 launch)"*. That is true of a JSON file under
> `$data_root`, which is outside the repository and cannot be committed at all; it is false of the
> clause text and false of the emitter branch, both of which postdate the launch. The one artifact
> that could have carried the pre-registration — `gates.toml` — is exactly the one that did not.
> `3ac2bd3`'s message says *"LAUNCHED on this commit's tree"*; the run row says `43a53b2f`.
>
> **Why it matters beyond three minutes.** The cost of doing it in the other order was zero: the
> commit existed, the decision existed at 10:27, and holding the launch for four minutes would have
> made the record unimpeachable. What the ordering costs instead is the property the whole
> pre-registration table exists to buy — that a reader can tell a rule written before a spend from a
> rule written to accommodate one — on the clause governing a campaign of four 100-epoch runs on a box
> with two undiagnosed hardware deaths. `[S31]`'s clause repeats the pattern's opposite and gets it
> right: the pins it cannot know yet are marked *"by amendment"* **with the amendment's deadline
> stated in advance**. That is the shape this launch was three minutes from having.

**Verify:**
```bash
git show 43a53b2:config/gates.toml | grep -n -A2 "control launch on node1"
git show 43a53b2:scmd/report/cli.py | sed -n '848p'
PYTHONNOUSERSITE=1 /home/maxbrain/miniconda3/envs/scmd/bin/python -c "
import sqlite3,json
c=sqlite3.connect('file:/data/scmd/metrics.sqlite3?mode=ro',uri=True)
print('run  ', c.execute(\"SELECT run_id,created_at,git_sha FROM run WHERE run_id='s28-pilot40m-repro'\").fetchone())
m=json.load(open('/data/scmd/data/s30_v1/memtest.json')); print('record', {k:m[k] for k in ('passed','waived','date')})"
git log -1 --format='%h %cI %s' 3ac2bd3
```
```
3941:exit, [S31] does not start, and the finding is the report. The [S28] control launch on node1 DOES
3942-NOT START until the HANDOFF.md hardware prescription (Memtest86+ overnight pass, DRAM one notch
3943-down) is on record — node1 died twice in five days (Xid 79 -> Xid 154 -> Q-Code 52) and a
        ok = bool(md.get("passed"))
run   ('s28-pilot40m-repro', '2026-08-22T10:29:05.910Z', '43a53b2f715caf05b2214dd028ef0bec7b57868a')
record {'passed': False, 'waived': True, 'date': '2026-08-22'}
3ac2bd3 2026-08-22T10:32:43Z S30(runs): the memtest limb is waived by decision, and the [S28] control launches on the record
```

**Close by:** pre-registration row 30's "measured" column corrected to state what actually predated
the launch (the `$data_root` record) and what did not (the clause limb and the emitter), with the
3m38s stated — the row-16 and row-26 treatment, which this file has twice found exemplary. No
threshold needs to move and the run does not need to stop; what is owed is that the record say which
of the three artifacts was in place when the card started. The durable half — nothing compares a
run's `git_sha` against the commit that amended the clause authorising it — is [WR-71](#wr-71)'s
neighbourhood and is not filed separately here.

### WR-126
**S40 is measured green on every row and has never been emitted.** · MINOR · S40 · CLOSED (2026-09-19, `reports/S40-M6-dashboard.md`)

> `plan/P16-corpus-v5/gates.md` §`[S40]`: *"The whole stage is a negative claim: adding a v4.33.1
> world changes nothing about the v4.31 one."* `CLAUDE.md`, working rules: *"Reports are generated,
> never written. `make report STAGE=S1 MODULE=M1` runs the suite itself."*

Observed: `/data/scmd/data/s40_v1/SUMMARY.json` (mtime 2026-09-11 13:16) carries `source: "s40-gate
[m] node1"` with every row `verdict: pass` — `v5_mathlib_oleans 8322`, `v5_repl_builds true`,
`v5_repl_pin "bbeedf3 + lean-toolchain: v4.33.0 -> v4.33.1"`, `v2_corpus_id_unmoved 9831f3a0501bc66a`,
`v3_corpus_id_unmoved 4495a6dfe922184d`, `ambient_v1_digest 0d7206a64be4000c`, `node1_toml_sha256_16
0856d641741d9099` against the same pin, `verify_exit 0`. `ls reports/ | grep S40` returns nothing;
`grep -c S40 reports/SCOREBOARD.md` is 0. Commit `6ac0e8c` records that `report-S40` was RED from
`2abe4c0` because `test_a_report_recipe_only_merges_and_emits` failed; at `e05f9b7` that test file
passes (83 passed, `reports/_raw/2026-09-19T230925Z-node1.json`), so the blocker is gone and the
emission simply never happened.

Why it matters: the four `unmoved` rows are the standing guard the block says they are worth more as
(*"the rows are worth more as a standing guard than they were as a gate"*), and a guard that lives
only under `$data_root` guards nothing — `scoreboard verify` cannot re-derive a row it has never seen.

**Verify:** `python3 -c "import json;d=json.load(open('/data/scmd/data/s40_v1/SUMMARY.json'));print([(m['key'],m['verdict']) for m in d['measurements']])"; ls reports/ | grep -c S40`
**Close by:** `reports/S40-M1-*.json` + `.md` committed with `evidence_id`, and a SCOREBOARD row.

### WR-127
**The plan's P16 cell stopped on the morning of 2026-09-11 and the phase ran three more days.** · MINOR · P16 · CLOSED (2026-09-19, same commit as WR-126)

> `plan/plan.md:124` (the P16 row), verbatim: *"`Theorems` started 2026-09-11T11:34:34Z; `P2M`
> waits on the two-point fit. **No gate block exists yet and no report is emitted, so nothing here is
> a computed verdict**"*.

Observed: `[S40]`–`[S43]` landed at `a57b88e` (2026-09-11 13:12:03Z); `6ac0e8c` found that
*"Theorems IS THE P2M BUILD"* so there was never a two-point fit to wait on; `56af37d` built all
60,475 modules; `645fb52` extracted 23,931 P2M modules. None of it reached the cell. The second half
of the quoted sentence is still true (no report is emitted — [WR-126](#wr-126)); the first half has
been false for eight days. `plan/plan.md` is the authority table's own entry point, so a reader
following `CLAUDE.md`'s *"read `plan/plan.md`'s row for your phase"* is told the gates do not exist.

**Verify:** `grep -c 'No gate block exists yet' plan/plan.md   # expect 0 once fixed; reads 1` and `grep -c '^\[S4[0-3]\]' config/gates.toml   # reads 4`
**Close by:** the cell rewritten to the state the commits record, in the commit that emits S40.

### WR-128
**The extraction artifact carries no provenance a freeze can key on, and the host file that would continue it on node1 pins the other binary.** · MAJOR · S42 · OPEN (narrowed 2026-09-19: the instrument exists — `record_provenance`; the artifact and `corpus_id` do not yet use it)

> `[S42]`'s own run record, `doc/corpus-v5-gcp-run-2026-09-14-skeleton.md` §"Provenance of corpus_v5
> P2M": *"Records written by v2–v5 came from the STOCK v5 binary (`559dfbb1…`); from v6 on, from the
> SKELETON binary (`c0e00824…`) … `corpus_id` must fold the binary digest and the patch digest, and
> the build that folds them is still to be written."* And `doc/corpus-v5-gcp-run-2026-09-13.md`
> §"The REPL pin could not tell binaries apart": *"`[lean] repl_skeleton = true` … is refused at load
> unless a digest is pinned, so a skeleton flag is always bound to the binary it was validated on."*

Observed, from the artifact on node1 (script under *Checked and found sound*, run 2026-09-19):

| quantity | value |
|---|---:|
| `records.jsonl` lines / distinct modules / superseded lines | 32,039 / 23,944 / **8,095** |
| record keys naming a run, binary, options set or host | **none** (keys: `decls elapsed_s file keyword_counts library module n_* ok pin problems source_bytes source_sha256 span_stats`) |
| modules with a record and no deps row | **13**, every one 217,821–260,928 B, including `P2M.Sol.S_FLT_fermatLastTheorem` and `P2M.Sol.S_fermat_last_theorem` |
| `config/hosts/node1-v5.toml` `[lean].repl_binary_sha256` | `559dfbb1…` — the **stock** binary; no `repl_skeleton` key |
| files in the tree containing `c0e00824` | `doc/corpus-v5-gcp-run-2026-09-14-skeleton.md`, `tools/repl_patches/README.md` — no host file, no gate row |

Three consequences. (1) The 13 record-only modules are stock-era by the run record's own account
("a stock-era record whose fused re-extraction timed out or stalled") — and the v2 run of 2026-09-13
11:25Z elaborated **without FLT's `leanOptions`**, the defect that made 19 of its first 79 records
`ok=false`. Whether these 13 predate that fix cannot be read from the artifact, because nothing on a
record says which run wrote it. (The v5x startup script — instance metadata, not the repo — says the
v3 deploy set aside v2's `ok=false` records as `records.noopts-notok.jsonl`, archived the full v2 file
as `out/records.v2-noopts-all.jsonl` (113,521,922 B in the bucket), and kept v2's `ok=true` records on
the claim *"an ok=true record is identical under them (identity-tested on node1 before this
deploy)"* — an identity test whose evidence is in no committed file. So the surviving records are
stock-with-options or stock-without-options-but-`ok`, and the artifact still cannot say which.) (2) A node1 continuation under `node1-v5.toml` runs the stock binary
while v6's 2,781 modules ran the skeleton; the two are proven record-identical on 39 files, but
`corpus_id` keys on `repl_commit`, which is `bbeedf3` for both — so the identity mechanism this
project built to refuse a silently different corpus cannot see the difference. (3) The elaboration
host was `v5x`, a cloud VM; the `Host: node1` trailer on `645fb52` attests the tally, not the
elaboration, and no record field attests either. The disclosure is complete and honest in two
`doc/` files. It is in no `reports/gaps/*.json`, under no `xfail(strict)`, and the freeze block
`[S43]` has no row that would refuse a records file with superseded lines or a records file whose
binary is not the host file's.

Filed MAJOR by remedy: closing it changes the artifact and the freeze, not a sentence.

**Verify:** `PYTHONNOUSERSITE=1 ~/miniconda3/envs/scmd/bin/python /tmp/v5_tally.py` (bytes below) then `python3 -c "import json;t=json.load(open('/tmp/v5_tally.json'));print(t['rec_lines'],t['rec_modules'],t['rec_dups'],t['rec_only'])"` — reads `32039 23944 8095 13`; and `grep -n 'repl_skeleton' config/hosts/node1-v5.toml; grep -rln 'c0e00824' . --exclude-dir=.git` — the first prints nothing, the second the two `doc/`/`tools/` files and this review only.
**Close by:** a per-record provenance field (run id, binary sha256, options applied) or a purge of every superseded line before the freeze reads it; `corpus_id` folding `repl_binary_sha256` and the patch digest; `node1-v5.toml` pinning the binary that wrote the records it will extend; and an `[S43]` row that refuses a records file with duplicate modules.

### WR-129
**No eval entry point can verify an FLT target, so the extraction's gold control cannot run.** · MAJOR · S42 · CLOSED (2026-09-20: gold_oracle 0.9770 over 174 FLT targets; the 4 failures are GAP-M4-001's class)

> `doc/corpus-v5-gcp-run-2026-09-13.md` §"Per-target contexts": *"**Still owed before any v5 gold
> control or verified pass@k**: the eval entry points (`scmd/eval/{gate,smoke,agreement}.py`) call
> `prepare_targets(rows, mathlib_root)` with no sources. For FLT rows that is now a loud refusal
> rather than a silent mathlib context."* `[S42].do_not_proceed_if`: *"Or `sufficiency` is below
> 1.0"* — sufficiency is a verifier claim.

Observed at `e05f9b7`: `scmd/eval/agreement.py:83`, `scmd/eval/gate.py:544`, `scmd/eval/gate.py:694`,
`scmd/eval/smoke.py:291` — all four `prepare_targets(rows, mathlib_root)`, none passes `sources=`.
The refusal is the right behaviour (it replaced a silent mathlib context — the S16 `getattr` lesson
applied). But the gold control on the extraction — S3's oracle re-run over FLT rows in their own
environment — is what would tell whether the 240,408 pairs are verifiable at all, and the skeleton
record lists it under *"Not yet done"* with no owner and no ledger entry.

Why it matters: `[S15]`'s stop clause fired on a gold oracle at 0.985; nothing has measured corpus_v5's
at all, and the heavy tail's records — the hardest targets — are the least likely to verify.

**Verify:** `grep -rn 'prepare_targets(' scmd/eval/ scmd/lean/cli.py` — four call sites, none with `sources`.
**Close by:** the CLI plumbing that passes the host's sources, and a gold control over an FLT sample with its rate committed as an `[S42]` row.

### WR-130
**The oracle's ambient table was chosen by `data_root`, not by the host's Lean world.** · MINOR · S42 · CLOSED (2026-09-20)

> `[S21]`'s `_env_names_path` docstring: *"`A` is per-source and cannot be merged … AT A DIFFERENT
> TOOLCHAIN IT IS A DIFFERENT SET … A row extracted at one pin and scored against another's `A` can
> be unprovable from its own `BASE` while `sufficiency_frac` still reads 1.0."*

Observed while wiring WR-129's gold control: `scmd/eval/cli.py:_lean_bits` built `NameUniverse` from
`<data_root>/lean/env_names_v1.tsv` with no host or source in the path. `node1.toml` and
`node1-v5.toml` share `data_root = /data/scmd`, so `--host node1-v5` would have verified FLT
targets in the v4.33.1 environment and judged admissibility against the v4.31 `import Mathlib`
table (38,657,548 B, 2026-07-30) — the S16 `getattr` shape: a default that succeeds instead of
refusing. Found before any v5 row was scored; the oracle now takes `--names`, refuses a path that
does not exist, and keeps the old default for every pre-v5 caller. The FLT gold control in flight
passes `env_names_v1.flt_p2m.tsv`, the table the fused extraction resolved against.

**Verify:** `grep -n 'def _lean_bits' -A3 scmd/eval/cli.py | grep -c names   # reads 2`
**Close by:** closed in the commit carrying this section.

### WR-131
**The frozen eval populations are trainable on corpus_v5 — 328 names in all three splits' train side, 215 absent.** · MAJOR · S43 · CLOSED (2026-09-20)

> `config/gates.toml` `[S43.thresholds]`: *"`heldout600` is disjoint from corpus_v2's TRAINED rows by
> construction … That construction does not carry to a new corpus. Measured on corpus_v3: 17 of the
> 600 are train-side in all three of v3's own splits … The check is two minutes and it runs BEFORE
> the freeze, never after."* `frozen_eval_population_leak_max = 0`.

Observed on the first full corpus_v5 build (`/data/scmd/shards/corpus_v5_probe`, 392,087 examples,
2026-09-20): `heldout600` — 186 trainable, 179 absent, 235 held out in some split; `pinned200` —
142 trainable, 36 absent, 22 held. The 215 absentees are mathlib declarations renamed, removed or
dropped between `fabf563a` and `db584cd6` (the cross-revision row counts 2,075 gone and 189
renamed), and a target the corpus does not carry cannot be scored on it. Both the measurement and
the mechanism exist: `tools/measure/eval_population_leak.py` (validated at corpus_v3's own 17) and
`scmd.data.splits.force_holdout` behind `build --hold-out-names`, which moves every present name
test-side in every split. Neither has been applied to a v5 build yet; the probe was built without.

**Verify:** `PYTHONNOUSERSITE=1 ~/miniconda3/envs/scmd/bin/python tools/measure/eval_population_leak.py --shard /data/scmd/shards/corpus_v5_probe --out /tmp/leak_v5.json; echo EXIT=$?` — reads `328 / 186 / 179 / 142 / 36`, EXIT=1.
**Close by:** the freeze build run with `--hold-out-names tests/fixtures/eval_populations.json`, the checker reading 0 on its splits, and the 215 absentees named in the freeze's report.

**Closed 2026-09-20, and the closure carries its own lesson.** The build ran with the flag: 775 of
the 800 names are present and forced test-side, 25 absent. The FIRST version of `force_holdout`
moved each name test-side in every split it was train-side in — 732 in `file`, 682 in `temporal`,
512 in `novel_premises` — and `shard.novel_premise_violations` went **0 -> 20**, because
`novel_premises`'s test side is DEFINED by "cites a premise with a corpus-wide citation count of
one" and 20 of the forced names cite nothing novel. The row caught it and the row was right:
membership in a property-defined split is not something a caller may assert. A name is trainable
only when it is train-side in ALL THREE splits, so forcing it in ONE suffices, and the forcing is
now confined to `file` — a seeded random partition, where which side a declaration lands on carries
no mathematical claim. `into` stays a parameter so the wrong thing is sayable and therefore
testable, never the default.

### WR-132
**corpus_v5's near-duplicate fraction is 0.238, ninety times corpus_v3's, and the freeze has no rule for it.** · MINOR · S42/S43 · OPEN

> `[S42.thresholds]`: *"`near_dup`'s v2/v3 figures (0.002648 / 0.002657) were measured across
> DIFFERENT libraries and are PROVENANCE, NOT A BOUND here … The row is report-only on its first
> sight for exactly that reason."*

Observed: `shard.near_dup_frac` 0.237869 over the file split, 0.31988 on `pp_type`, 0.0959 on the
novel-premises split, 0.0028 on the temporal split. The block expected the two-revision axis to
inflate it; that axis is between v5 and v2/v3, not inside v5, which carries mathlib once. The
mass is P2M's: 650,612 generated helpers with 16% in a duplicate class by proof body ([S41]'s
pre-measurement) and more by statement. S42 is green because the row was pre-registered
report-only; the build's own `[S21]`-keyed `shard.near_dup_frac` fails at the same number, so a
freeze judged by `[S21]`'s emitter is RED on it. Filed MINOR by remedy: the number is measured and
disclosed; what is missing is the rule.

**Verify:** `python3 -c "import json; print([(m['key'],m['measured'],m['verdict']) for m in json.load(open('/data/scmd/shards/corpus_v5_probe/measurements.json')) if 'near_dup' in m['key']])"`
**Close by:** a `[S43]` row — a bound written against the measured distribution, or a dedup rule for generated helpers — in a commit that says which and why.

### WR-133
**The admission rubric trusts a repository's own `.gitattributes` to declare generated content, and a 100,254-theorem generator does not declare it.** · MAJOR · S19/S43 · OPEN

> `tools/corpus/source_audit.py`, its own docstring: *"Most of that cohort is tooling: `aesop` is
> 137 files and **5** theorem-shaped declarations … Extracting them would cost REPL-hours and yield
> nothing."* `linguist_generated_globs` reads `.gitattributes` for `linguist-generated` markers and
> is the only generated-content test in the pass.

Observed, running the S19 rubric at the corpus_v5 pin on 2026-09-20: of 118 Reservoir candidates at
exactly `leanprover/lean4:v4.33.1`, 91 as-committed, 91 audited, **28 admitted carrying 232,617
usable proof declarations — and 101,064 of them (43.4%) are one repository**,
`jcreedcmu/Noperthedron`, 307 files. Its `decls` census reads `theorem: 100,254` against `lemma:
810`. Its files are `KernelCaseAnalysis/Gen/Validate0048.lean` and each opens

```
/-! GENERATED (scripts/gen_kernel_chunks.py): kernel validation of rows [872814, 876238). -/
private theorem r_872814 : RangeOk getRow 975329 872814 872878 := by decide +kernel
```

Its `.gitattributes` carries one line, an LFS filter, and no `linguist-generated` marker — so the
detector reported `generated_files: 0` correctly by its own definition and wrongly about the
repository. Three independent properties say what it is and the rubric reads none of them: the
proof is `by decide +kernel` (already in the degenerate screen's closer set, which counted 49 of
them in FLT), the declarations are `private` (S2's standing rule: never a premise), and the
dependency set is empty (`n_no_deps`). So the repository would be cloned, built, elaborated at
kernel-reduction cost, and contribute **zero** training rows.

Why it matters beyond the arithmetic: the maintainer's 5x target is being sized from this number.
Uncorrected it reads 4.7x from sources already on the shelf; corrected it reads 4.3x, and the
difference is the decision about whether to acquire at all.

**Verify:** `python3 -c "import json; d=json.load(open('config/sources/v4.33.1-audit.json')); r=[x for x in d['sources'] if 'Noperthedron' in x['full_name']][0]; print(r['proof_decls'], r['decls']['theorem'], r['generated_files'], r['sorry_frac'])"` — reads `101064 100254 0 0.0`.
**Close by:** a content-side generated-content test in the rubric (proof-shape concentration, or a `GENERATED` docstring scan) pre-registered as an S19 threshold change, or an explicit exclusion list carrying this repository and its reason.

## Checked and found sound — do not re-litigate

### Eighteenth edition — checked, and the corpus_v5 work survives

Every figure below was re-derived on node1 on 2026-09-19 from the artifacts, not from the commit
messages or the run records. The scripts are the exact bytes run.

- **Every count the S42 commit claims re-derives to the unit.** `645fb52`'s subject and body:
  23,931 modules / 240,408 pairs / 255,627 deps rows / `|deps|` 16.1 / 27.2 / 34.9 / 21.9% / mean 6.35
  / 22,932 of 22,934 light / 999 of 1,000 heavy / 13 record-only. Re-derived: `both 23931`,
  `pairs_both 240408`, `dep_rows_both 255627`, bands `0.1605 / 0.2717 / 0.3486 / 0.2192`,
  `mean_deps 6.3548`, `under40k_both 22932`, `heavy_both 999`, `rec_only 13`, and `sha_mismatch 0`
  between each module's record and its deps row, `rec_ok_false 0`, `dep_ok_false 0`, one `library`
  (`flt_p2m`) and one `pin` across all 23,944 records. The script, saved as `/tmp/v5_tally.py`:

  ```python
  import json, collections, sys
  base='/data/scmd/corpus/v5_p2m_gcp/'
  rec_last={}; rec_n=0; rec_dups=0
  for line in open(base+'records.jsonl'):
      rec_n+=1
      r=json.loads(line)
      if r['module'] in rec_last: rec_dups+=1
      rec_last[r['module']]={'ok':r['ok'],'bytes':r['source_bytes'],'pairs':r['n_parsed_pairs'],'ndecls':len(r['decls']),'nprob':len(r['problems']),'sha':r['source_sha256'],'lib':r['library'],'pin':r['pin']}
  dep_last={}; dep_n=0; dep_keys=None
  for line in open(base+'deps.jsonl'):
      dep_n+=1
      r=json.loads(line)
      if dep_keys is None and r['decls']: dep_keys=sorted(r['decls'][0].keys())
      dep_last[r['module']]={'ok':r['ok'],'pairs':r['n_parsed_pairs'],'decls':r['decls'],'sha':r['source_sha256']}
  both=set(rec_last)&set(dep_last)
  out={'rec_lines':rec_n,'rec_modules':len(rec_last),'rec_dups':rec_dups,'dep_lines':dep_n,'dep_modules':len(dep_last),
       'both':len(both),'rec_only':len(set(rec_last)-set(dep_last)),'dep_only':len(set(dep_last)-set(rec_last)),
       'rec_only_modules':sorted(set(rec_last)-set(dep_last)),
       'rec_ok_false':sum(1 for m in rec_last if not rec_last[m]['ok']),
       'dep_ok_false':sum(1 for m in dep_last if not dep_last[m]['ok']),
       'sha_mismatch':sum(1 for m in both if rec_last[m]['sha']!=dep_last[m]['sha']),
       'libs':dict(collections.Counter(v['lib'] for v in rec_last.values())),
       'pins':dict(collections.Counter(v['pin'] for v in rec_last.values())),
       'pairs_both':sum(rec_last[m]['pairs'] for m in both),
       'dep_rows_both':sum(len(dep_last[m]['decls']) for m in both),
       'dep_keys':dep_keys,
       'under40k_both':sum(1 for m in both if rec_last[m]['bytes']<40000),
       'heavy_both':sum(1 for m in both if rec_last[m]['bytes']>=40000),
       'rec_with_problems':sum(1 for m in rec_last if rec_last[m]['nprob']>0)}
  bands=collections.Counter(); tot=0; sol=collections.Counter(); helper=collections.Counter(); nd=0
  for m in both:
      for d in dep_last[m]['decls']:
          deps=d.get('deps'); 
          if deps is None: nd+=1; continue
          k=len(deps); tot+=1
          b='0' if k==0 else '1-2' if k<=2 else '3-8' if k<=8 else '>8'
          bands[b]+=1
          (sol if d.get('source_name')=='solution' or d.get('full_name','').endswith('.solution') else helper)[b]+=1
  out['bands']={b:[bands[b],round(bands[b]/tot,4)] for b in ['0','1-2','3-8','>8']}
  out['mean_deps']=round(sum(len(d['deps']) for m in both for d in dep_last[m]['decls'] if d.get('deps') is not None)/tot,4)
  out['no_deps_field']=nd
  out['solution_bands']=dict(sol); out['helper_bands']=dict(helper)
  hs=sum(helper.values()); out['helper_nonempty_frac']=round(1-helper['0']/hs,4) if hs else None
  out['sol_nonempty_frac']=round(1-sol['0']/sum(sol.values()),4) if sum(sol.values()) else None
  json.dump(out,open('/tmp/v5_tally.json','w'),indent=1)
  print(json.dumps({k:v for k,v in out.items() if k!='rec_only_modules'},indent=1))
  ```

- **The two missing light files and the one missing heavy-sample file are named, and they are the
  run record's own failures.** Light files admitted (`< 40000` B, `<= 262144` B cap): 22,934 =
  22,932 `Sol` + `P2M.Util` + one `Derive/` file; the two absent from the deps file are
  `…exists_existsToricDichotomyData_of_jZeroSemistableSpecialization` (30,782 B) and
  `…WeierstrassCurve_eq_of_veluQuotient2_j_eq_of_not_isIntegral_j` (12,277 B) — phase A's "2
  timeouts". The heavy sample's absentee is
  `P2M.Sol.S_LanglandsTunnell_CubicInduction_forall_pow_mul_norm_archZetaDual31_jacquetVector3_le` —
  phase B's one `ScannerStalled`. Population 29,513 P2M files → 29,306 admitted → 207 above the cap.

- **The skeleton-REPL equivalence tally re-derives: 41 distinct files, 39 identical on both records,
  2 uncomparable (stock `timeout`), 0 differing; 1,648 declarations and 1,430 deps rows compared.**
  The 41 cover every size band (`0-5000` ×4, `5000-15000` ×4, `15000-40000` ×4, `40000-80000` ×3,
  `80000-150000` ×3, `150000+` ×3), all ten heavy deciles plus `heavy-decile-9-upper` ×3, the six
  macro classes (`notation3`, `simps`, `set_option-in`, `local-notation`, `macro-syntax`,
  `to_additive`) and one `stock-over-900s-cpu`. The first attempt of this re-tally classified all 41
  as uncomparable because it looked for `elapsed_s` on the stock half; the key is `wall_s`, and the
  corrected script is what is published:

  ```python
  import json,glob,collections
  files={}
  for f in sorted(glob.glob('/data/scmd/tmp_leancost/profile_[CDEF]*.jsonl')):
      for l in open(f):
          r=json.loads(l)
          if r.get('mode')=='skel_pair': files.setdefault(r['file'],[]).append((f.split('/')[-1],r))
  c=collections.Counter(); unc=[]
  for fn,lst in files.items():
      f,r=lst[-1]
      if not r.get('ok') or not r['stock'].get('ok') or r['stock'].get('killed_over_budget'):
          c['uncomparable']+=1; unc.append((fn[-45:],r['stock'].get('outcome'),r['stock'].get('killed_over_budget'),r['skeleton'].get('wall_s'))); continue
      c['both_equal' if (r['extract_equal'] and r['deps_equal']) else 'DIFFER']+=1
  print('distinct files',len(files),dict(c)); print(unc)
  ```

- **The records' char offsets reproduce the ORIGINAL source exactly, so the options-appended
  elaboration copy shifted nothing that a label reads.** Hypothesis: `elaboration_path` hands the
  REPL a copy with FLT's `leanOptions` appended to the last import line, and positions are joined
  back to the original — a mis-join would corrupt every `char_start`/`char_end` after that line.
  Measured over 400 seed-0 modules, 4,979 declarations: `text[char_start:char_end]` starts with
  `stmt_source` **4,979/4,979**, ends with `proof_source` **4,979/4,979**, and equals
  `stmt_source + value_sep + proof_source` for **4,975** (the other 4 have `proof_source: null`).
  Cleared. (`decl_start`/`decl_end` are `[line, col]` pairs and are not what labels cut on.)

  ```python
  import json, random, collections
  root='/data/scmd/lean/library-v4.33.1/flt/'
  last={}
  for l in open('/data/scmd/corpus/v5_p2m_gcp/records.jsonl'):
      r=json.loads(l); last[r['module']]=r
  random.seed(0); mods=random.sample(sorted(last),400)
  stats=collections.Counter(); shown=0
  for m in mods:
      r=last[m]; text=open(root+r['file']).read(); lines=text.split('\n')
      for d in r['decls']:
          stats['decls']+=1
          cs,ce=d['char_start'],d['char_end']; seg=text[cs:ce]
          st=d['stmt_source'] or ''; pf=d['proof_source']
          if pf is None: stats['proof_none']+=1
          a=seg.startswith(st); b=(pf is None) or seg.endswith(pf); c=(pf is not None) and seg==st+(d['value_sep'] or '')+pf
          ln,col=d['decl_start']; e=(lines[ln][col:].startswith(d['keyword']) if ln<len(lines) else False)
          stats['stmt_prefix']+=a; stats['proof_suffix']+=b; stats['exact_concat']+=c; stats['line_col_keyword']+=e
          if not (a and b) and shown<2:
              shown+=1; print('MISMATCH',m[-50:],cs,ce,'\n seg[:80]=',repr(seg[:80]),'\n stmt[:80]=',repr(st[:80]),'\n seg[-60:]=',repr(seg[-60:]),'\n proof[-60:]=',repr((pf or '')[-60:]))
  print(dict(stats))
  ```

  The two records whose `problems` field is non-empty (`S_WeierstrassCurve_card_pos`, 217 B;
  `D_AutomorphicForm_ArchDirComplex_DecidableEq`, 129 B) are the same mechanism seen from the other
  side: the appended options parse as `set_option` roots on the last import line, and in a file this
  short their range resolves past the original's end and is reported. Both records are `ok: true`
  with their declaration extracted (1 and 0 respectively). Cosmetic, and evidence the join is done
  against the original.

- **The `.ilean` census re-derives exactly**: P2M 680,123 declarations over 29,513 modules (mean
  23.04, median 7, max 1,573), Theorems 29,558 over 29,511 (mean 1.00, max 2), Definitions 30,033
  over 1,450 (mean 20.71). `flt.local_lemma_count = 650612` is `680,123 − 29,511` — the module
  count, not the name: 29,517 declaration names end in `.solution`, so six helpers carry the suffix,
  and subtracting names would read 650,606. The committed figure is the defensible one.

  ```python
  import json, glob, os, statistics
  root='/data/scmd/lean/library-v4.33.1/flt/.lake/build/lib/lean'
  out={}
  for lib in ['P2M','Theorems','Definitions']:
      counts=[]
      for p in glob.iglob(f'{root}/{lib}/**/*.ilean', recursive=True):
          try: d=json.load(open(p))
          except Exception as e: counts.append(-1); continue
          counts.append(len(d.get('decls',{})))
      ok=[c for c in counts if c>=0]
      out[lib]={'modules':len(counts),'unreadable':counts.count(-1),'decls':sum(ok),'mean':round(sum(ok)/len(ok),2),'median':statistics.median(ok),'max':max(ok)}
      print(lib,out[lib],flush=True)
  sol=0
  for p in glob.iglob(f'{root}/P2M/Sol/*.ilean'):
      d=json.load(open(p)); sol+=sum(1 for k in d.get('decls',{}) if k.endswith('.solution') or k=='solution')
  out['p2m_sol_solution_decls']=sol
  out['local_helpers']=out['P2M']['decls']-sol
  print(json.dumps(out))
  json.dump(out,open('/tmp/ilean_census.json','w'))
  ```

- **`flt.modules_built = 60475` is a file partition, as the row says**: oleans under
  `.lake/build/lib/lean/` — P2M 29,513 + Theorems 29,511 + Definitions 1,450 + `FinalCheck.olean` =
  60,475. And **`v5_mathlib_oleans = 8322` uses the same definition as `make doctor`'s 8,176**: both
  `rglob("*.olean")` a build tree (`scmd/report/s40.py:44`, `scmd/common/doctor.py:171`), so the 8,322
  = 8,311 under `Mathlib/` + 10 under `Cache/` + `Mathlib.olean` is comparable to the v4.31 figure.

- **The heavy-tail sample re-derives byte-identically**: `tools/corpus/v5_heavy_sample.py
  --package-root /data/scmd/lean/library-v4.33.1/flt --out /tmp/hs_rederive.txt` → `population 6372;
  drew 1000 over 10 strata`, and `(module, stratum)` rows equal the committed
  `tests/fixtures/v5_heavy_sample.json` for all 1,000.

- **`[S42]` and `[S43]` are pre-registrations by timestamp.** The four blocks landed at `a57b88e`
  2026-09-11 13:12:03Z; `k_coverage_min_at_arm_k`, `hard_negative_coverage_min` and the
  eval-population rows at `6ac0e8c` 17:52Z; the first extraction artifact (`/data/scmd/corpus/
  v5_pilot_p2m`) is 2026-09-12 01:08. The self-narration *"[S42] AND [S43] ARE GENUINE
  PRE-REGISTRATIONS"* holds independently. **Zero threshold values moved** in the P16 blocks
  (`sed -n 4549,4970p config/gates.toml | grep -n 'REVISED\|# was\|was [0-9]'` hits only prose).

- **The helper-admission arbiter's pre-measurement is inside its band, on the half that is
  measurable now.** `[S41.thresholds].local_helpers_rule = "nonempty_deps_and_not_degenerate"` with
  arbiter `[0.60, 0.95]`. Over the 231,696 helper rows in the extracted deps (all non-`solution`
  declarations): **non-empty resolved dep set 0.8318** (solution rows: 0.9144). The degenerate
  screen has not been applied and can only lower it; the lexical prediction was 0.78–0.85. Not a
  gate result — the population is light-biased (22,932 light modules against 999 heavy) — but the
  arbiter's stop branch is not in sight.

- **`test_gate_key_producers` names every P16 key without a producer, with an owner**: S41 seven,
  S42 five (`near_dup` and `leakage` clear on S21's producers), S43 two. That is WR-79's shape
  handled the way WR-79 asked — the absence is counted, not silent.


### Seventeenth edition — checked, and the work survives

- **Zero numeric threshold VALUE moved in the 44 commits `bf555dd..43a53b2`, and the one REMOVAL is
  disclosed to a standard this audit could not improve on.** Structural diff of every scalar:
  **44 added, 1 removed, 0 changed** (the single "changed" key is `[S21].required_measurements`, a
  list). The removal, `[S21.thresholds].cross_library_dup_count_max = 0`, is the first threshold this
  project has ever deleted — and it carries 40 lines above the replacement stating the date, that it
  moved **before any corpus_v3 example count existed** (`5d00e62` 2026-08-18 14:27Z; the freeze
  `fe2ef82` 2026-08-19 10:09Z), four reasons *none of which is the number*, why the old bound was
  **never satisfiable** (no code path drops a statement-level cross-source near-duplicate) and why its
  name half is **zero by construction** (`mathlib_wins` deletes the loser pre-emission), and why the
  replacement bound is `near_dup_frac_max`'s 0.005 **taken rather than chosen**. The dead row is
  deleted rather than commented out, deliberately. `config/gates.toml` is clean in the working tree.
```bash
python - <<'EOF'
import tomllib, subprocess
def flat(d, pre=""):
    o={}
    for k,v in d.items():
        key=f"{pre}.{k}" if pre else k
        o.update(flat(v,key)) if isinstance(v,dict) else o.__setitem__(key,v)
    return o
def load(ref):
    b=subprocess.run(["git","show",f"{ref}:config/gates.toml"],capture_output=True).stdout
    return flat(tomllib.loads(b.decode()))
a,b=load("bf555dd"),load("HEAD")
ch=[k for k in set(a)&set(b) if a[k]!=b[k]]
print("added",len(set(b)-set(a)),"| removed",sorted(set(a)-set(b)),"| changed",ch)
EOF
git status --porcelain config/gates.toml   # empty
```
  → `added 44 | removed ['S21.thresholds.cross_library_dup_count_max'] | changed ['S21.required_measurements']`

- **corpus_v3 grew where it was supposed to, and the count re-derives from the artifact's bytes.**
  The adversarial hypothesis was that ×1.3345 is mostly a change in how mathlib extracts rather than
  66 new libraries. It is not: mathlib contributes **192,853** rows against corpus_v2's **192,836**, a
  delta of **17**, so all **64,496** of the growth is non-mathlib. That also means GAP-M2-018's
  two-source regression (the pilot came in 564 examples *smaller* than corpus_v2, because a widened
  premise boundary dropped mathlib rows whole) is **repaired rather than diluted by scale**.
  `n_examples` re-derives without reading any measurement file: `premise.off` is 2,058,800 bytes =
  8 × 257,350 offsets = 257,349 examples + 1.
```bash
PYTHONNOUSERSITE=1 /home/maxbrain/miniconda3/envs/scmd/bin/python - <<'EOF'
import json, os
eps=json.load(open('/data/scmd/shards/corpus_v3/SUMMARY.json'))['detail']['examples_per_source']
tot=sum(eps.values()); ml=eps['mathlib']
print(f"total {tot} | mathlib {ml} | corpus_v2 was 192836 | mathlib delta {ml-192836} | non-mathlib {tot-ml}")
print("n_examples re-derived from premise.off:", os.path.getsize('/data/scmd/shards/corpus_v3/premise.off')//8 - 1)
EOF
```
  → `total 257349 | mathlib 192853 | corpus_v2 was 192836 | mathlib delta 17 | non-mathlib 64496` /
  `n_examples re-derived from premise.off: 257349`

- **`shard.near_dup_frac_pptype` reads 0.009762 — 1.95× the bar its gated twin passes — and the
  recorded justification survives the sample.** The hypothesis worth testing was that the pp_type
  detector's overrun is the multi-library hazard showing up in the one measure best placed to see it
  (two libraries stating the same lemma with different surface syntax produce the same elaborated
  type). Pre-registration table **row 9** already discloses the basis change (`pp_type -> source`,
  motivated by 0.005641) and the row's own source string says *"The basis was changed after `pp_type`
  missed the gate"* — this is the WR-20 move recorded rather than hidden. All **20** offender pairs
  stored in `SUMMARY.json` are mathlib-internal duals and analogues (`AntisymmRel.refl` /
  `CompRel.refl`; `HasProjectiveDimensionLT.mk` / `HasInjectiveDimensionLT.mk`), which is exactly the
  false-positive mechanism row 9 names — *"`pp_type` opens every statement in a namespace with the
  same instance-binder preamble"*. **Stated as a sample, not a proof: 20 of 127 offenders are
  recorded**, and `decls.txt` carries no source column, so a name → library map is not available from
  the shard alone.
```bash
PYTHONNOUSERSITE=1 /home/maxbrain/miniconda3/envs/scmd/bin/python -c "
import json
nd=json.load(open('/data/scmd/shards/corpus_v3/SUMMARY.json'))['detail']['near_dup_pptype']
print(nd['n_near_dup'],'of',nd['n_test'],'=',nd['frac'],'| offenders recorded:',len(nd['offenders']))
for o in nd['offenders'][:4]: print('  ',o)"
```

- **The merge `43a53b2` is the most careful thing in the range, and every integrity claim in its
  message verifies.** It is a merge and not a rebase *because* three committed reports pin
  `provenance.git_head` at commits reachable only from one side — and the message says, unprompted,
  that no test resolves `git_head` against the object database, so a rebase would have been *"an
  integrity defect and not a mechanical one"*. All three SHAs `cat-file -e` and are ancestors of HEAD.
  `MIN_KEYS` and `NO_PDF` were **RECOMPUTED** from the merged tree rather than taken from either side,
  which is the one move that keeps the `keys - pdfs == NO_PDF` set-equality honest: 353 bib = 353
  notes, 341 PDFs, 12 NO_PDF, `MIN_KEYS = 353`. And it discloses an eighth file that **neither side
  broke alone** — `tier_of_checkpoint`'s geometry key collided 8 ways on the merged registry and
  returned `None` for `pilot` itself.
```bash
for f in reports/S18-runs-runs.json reports/S27-runs-runs.json reports/S29-runs-runs.json; do
  h=$(python -c "import json;print(json.load(open('$f'))['provenance']['git_head'])")
  git cat-file -e "$h" && git merge-base --is-ancestor "$h" HEAD && echo "$f  $h  ok"
done
grep -n "MIN_KEYS = " tests/unit/test_refs_library.py
```

- **Every commit trailer in the range that cites a session matches `reports/_raw/` to the digit.**
  Five commits cite one; all five sessions exist and their per-tier passed counts equal the trailer's
  (`fcb871b` 3498, `99451ca` 3498, `61beb5f` 3444, `1113108` 3411, `fe2ef82` 3395). Each session's own
  `git_sha` is the PARENT commit, which is what `make report` produces — the suite runs, then the
  report is written and committed — so the cited evidence never includes the report it ships. That is
  structural, disclosed in `462667f`'s ORPHAN_LEDGERS clause, and not [WR-114](#wr-114) recurring.
```bash
PYTHONNOUSERSITE=1 /home/maxbrain/miniconda3/envs/scmd/bin/python - <<'EOF'
import json, collections
for s in ['2026-08-22T004753Z-node1','2026-08-22T001759Z-node1','2026-08-21T222404Z-node1','2026-08-19T171352Z-node1','2026-08-19T094922Z-node1']:
    d=json.load(open(f'reports/_raw/{s}.json'))
    c=collections.Counter(r.get('outcome') for r in d['results'])
    print(s, 'git='+d['git_sha'][:8], 'dirty='+str(d['git_dirty']), 'exit='+str(d['exitstatus']), dict(c))
EOF
```

- **`[S30]`'s memtest waiver is not a gate that cannot fail, and the row means what it says** — but
  the ORDER in which it landed is [WR-125](#wr-125) and is not cleared here. What survives scrutiny:
  `run.memtest_on_record = True` passes on `$data_root/data/s30_v1/memtest.json` whose own `passed`
  field is **false** and `waived` true, and the emitter prints WHICH case it was into the row's source
  string (`WAIVED by maintainer`) rather than letting a waiver read as a pass; the threshold comment
  says *"OR its dated waiver"*; and **pre-registration row 30** carries the maintainer's verbatim
  words ("skip the mem test"), the date, the crash lineage and the remaining mitigation. This is a
  recorded risk-acceptance in the row-26 shape, not a bar quietly lowered. What it means substantively
  is worth restating rather than hiding: **the box that took `Xid 79 → Xid 154 → Q-Code 52` twice in
  five days now runs a 100-epoch control and three more 100-epoch arms undiagnosed, on non-ECC
  memory**, with per-epoch checkpoint + resume and `[S28]`'s own reproduction bands as the only
  mitigations. That is the maintainer's call, explicitly taken.

- **`[S31]`'s remaining wiring is sound, which is why WR-121 is precise about six rows and not thirty.**
  `--arm` is refused when absent (`scmd/report/cli.py:641`); a missing `ptr_gold_lo_<arm>` suppresses
  its row rather than defaulting to another arm's band; per-arm invocations MERGE by key into one
  stage file; and a missing `shard_corpus_id_tele` falls back to `control_shard_corpus_id` —
  corpus_v2's `9831f3a0…`, which is **not** the sig shard's `5a113e2a…`, so `run.corpus_is_pinned_tele`
  would FAIL rather than silently pass. The failure directions are all conservative.

- **`doc/graph-tokenizer-wl.md` does not overclaim, and the campaign it motivated does not import its
  numbers.** The document opens *"Report-only. Nothing here moves a gate, no `[m]` figure is altered,
  and no candidate is adopted"*, names its pin (`942b589`, which resolves), its task, its scale
  (1.39M params, premise pointing at K=16) and its distance from SCMD. The `[S31]` clause then decides
  transfer on SCMD's **own** `eval.pointer_mrr_delta_*` rather than on the external MRR. The external
  result selects the candidate; SCMD's gate is what would decide it. The separate problem — that the
  external numbers cannot be located on node1 — is [WR-120](#wr-120)'s fourth instance and not a
  criticism of the reasoning.


### Sixteenth edition — checked, and the work survives

- **Zero numeric threshold moved in the 43 commits `bc1f02a..bf555dd`, established structurally
  rather than by grep.** Parsing `config/gates.toml` at both ends and diffing every scalar:
  **97 keys added, 0 removed, 2 changed — and both changes are additive.**
  `[S21].required_measurements` gained `shard.yield_vs_v2` and `sources.excluded_count`;
  `[S21].do_not_proceed_if` gained a **new refusal** (the yield floor). The one stop-clause prose edit
  in the range *strengthens* the clause. `config/gates.toml` is clean in the working tree, so nothing
  is anchored to an mtime. Re-derive:
  ```bash
  git show bc1f02a:config/gates.toml > /tmp/gates_old.toml
  python - <<'EOF'
  import tomllib
  def flat(d,p=''):
      o={}
      for k,v in d.items():
          kk=f"{p}.{k}" if p else k
          o.update(flat(v,kk)) if isinstance(v,dict) else o.update({kk:v})
      return o
  old=flat(tomllib.load(open('/tmp/gates_old.toml','rb'))); new=flat(tomllib.load(open('config/gates.toml','rb')))
  print("changed:", [k for k in old if k in new and old[k]!=new[k]])
  print("removed:", [k for k in old if k not in new], " added:", len([k for k in new if k not in old]))
  EOF
  ```

- **The WR-79 / WR-91 / WR-98 shape was tested on all three new blocks and does NOT reproduce: every
  row `[S27]`, `[S28]` and `[S29]` declare has a producer.** A literal grep reports "no producer under
  `scmd/`" for **16 of S27's 16 rows**, all 6 of S28's/S29's `pass{32,128}` variants, and is simply
  wrong — the keys are built as f-string families (`scmd/report/s27.py` lines 62/75/107/116/129/149/161/175 and
  `scmd/report/ladder.py:141`), and the proof is that all 26 S27 rows exist and carry verdicts in
  `/data/scmd/data/s27_v1/measurements.json`. **Record this so the next audit does not file it:** for
  a stage whose rows are per-side or per-`k`, grep the family, not the key.
  ```bash
  grep -n 'f"eval.pass{k}_file\|f"run.smoke_steps_\|f"eval.gold_control_' scmd/report/s27.py scmd/report/ladder.py
  python -c "
  import json,collections; d=json.load(open('/data/scmd/data/s27_v1/measurements.json'))
  print(len(d), collections.Counter(r['verdict'] for r in d))"
  ```
  [WR-91](#wr-91) survives only in its narrow form: the producers exist but `ladder-gate`'s `--stage`
  is `choices=("S28", "S29")` (`scmd/report/cli.py:791`), so `[S22]`'s rows still have no reachable one.

- **The GAP-RUNS-016 correction WORKS, and this is the single most consequential thing checked here.**
  `s29-main150m` reads `ptr_frac_gold` **mean 0.005481, min 0.001674, max 0.015713** over 62,215
  logged steps (a LIVE run — the count advances between readings; the three statistics did not), against `s18-main150m`'s **0.0 at both min and max over all 263,800**. The instrument
  nobody read for 3.96 days now reads a live rate, inside the band `[0.001154, 0.028845]` that
  `[S29.thresholds]` pre-registered on 2026-08-16, before the run began on 2026-08-17.
  ```bash
  python -c "
  import sqlite3; con=sqlite3.connect('file:/data/scmd/metrics.sqlite3?mode=ro',uri=True)
  for r in ('s29-main150m','s18-main150m'):
      print(r, con.execute(f\"select count(*),avg(ptr_frac_gold),min(ptr_frac_gold),max(ptr_frac_gold) from step_metric where run_id='{r}'\").fetchone())"
  ```

- **All three of the live stage's gated rows sit inside bands pre-registered before its first step,
  and both derived pins re-derive exactly.** `epochs_per_day` **26.067** measured against `26.02 ± 10%`;
  peak VRAM **14.191 GB** against `14.50`; gold-pointer as above. The block's own derivations check
  out to the digit: s18's realised rate re-derives at **26.0935** under the `s16.epoch_rate` window
  rule and `26.08 × 2638/2644 = 26.0208 → 26.02`; s18's measured peak is **14.20574** and
  `14.206 × 1.02 = 14.490 → 14.50`. And the VRAM pin is disclosed as a *successor* rather than a moved
  bar, in the block's own words: *"[S18]'s own bar is NOT moved — its row stays red in its own stage,
  which is the record."* That is GAP-RUNS-015's instruction followed rather than quoted.

- **Tier I's load-bearing counterweight reproduces from the archived PDF.** `paliwal2019graphrepr`'s
  variable-blinding ablation — the 12.6-point cost `CLAUDE.md` says *"binds on work already in the
  tree"* — is exact: `pdftotext references/pdf/1905.10006.pdf` contains **49.95%**, **37.36%**,
  **45.67%**, **30.51%** and **31.00%**, and the conclusion sentence *"human-chosen variable names are
  important and should not be discarded, even when the resulting formula is semantically equivalent"*
  appears verbatim. `49.95 − 37.36 = 12.59`.

- **The Tier I/J pass DOUBLED the machine-unverifiable quote surface on purpose, said so in the file
  that enforces it, and disclosed each row better than the incumbents.** An earlier draft of this
  edition filed that as a finding; it does not survive contact with the code. `NO_PDF` in
  `tests/unit/test_refs_library.py:63-68` is a maintained frozenset asserted by **set equality** at
  `:209` (`assert set(_bib()) - set(eprints) == NO_PDF`), so a new unarchivable entry cannot be added
  silently; the constant's comment states the reason in place (*"This tier doubled the NO_PDF count on
  purpose: the alternative was a review of depth-k graph encodings that does not cite the
  Weisfeiler-Lehman subtree kernel"*); and each of the five new notes carries its venue, an explicit
  *"no arXiv preprint, so no `pdf/<id>.pdf` archive"*, a landing page and a direct URL, a page count, a
  `curl` line that recovers the exact bytes quoted, the date checked, and the sentence *"not covered by
  `tests/unit/test_refs_quotes.py`; they were hand-checked once on 2026-08-17."* Only the aggregate in
  `CLAUDE.md` lags, which is [WR-116](#wr-116).

- **`config/sources/v3-exclusions.json` anticipates its own audit.** `_not_a_target_count` states the
  WR-20 objection against itself and answers it; `_reason_vocabulary` fixes six terms enforced by
  `scmd.common.paths.EXCLUSION_REASONS` *"so this file cannot become a dumping ground"*;
  `_why_this_file_exists` states [WR-103](#wr-103)'s mechanism verbatim (*"an emitted count of 48 is
  exactly as green as 79"*); and `_deliberately_absent` argues at length that `linglib` is **admitted**,
  with the measurement (2,949 `.lean` files, 2,949 oleans, the only absent one the root a
  `` globs := #[.submodules `Linglib] `` lakefile never builds). [WR-117](#wr-117) asks only that it
  share a commit with the gate it arms.

- **Recent commit trailers match their sessions on the counts.** `88c054a`'s *"98 passed across
  report_s27/harness/eval_prereg"* is `2026-08-17T075228Z` exactly (98, those three files);
  `ae8a29c`'s *"97 passed"* is `2026-08-17T131247Z` exactly. [WR-114](#wr-114) is about *when* that
  session ran, not whether it did — the [WR-90](#wr-90) count-mismatch shape does **not** recur in this
  batch.

- **`tools/scoreboard.py verify` is EXIT=0 with every row `ok`**, carrying the same three
  long-standing stale-gate warnings (S7b, S8b, S16's `epochs_per_day 63.57 -> 72.62`) and no new one,
  across 43 commits that added 97 gate keys and three stage blocks.

Recorded so the next reviewer does not spend the time twice. **The first block is the fifteenth
edition's, over `bc1f02a` and `9bcd8b6`.**

- **`bc1f02a` fixed only what the audit refuted as a figure, and said so.** Its message states the
  rule it followed (*"WHAT IS FIXED HERE is only what the audit refuted as a FIGURE, because a wrong
  number keeps being read as right"*), and the diff bears it out: 8 files, 955 insertions of which 913
  are `WORK_REVIEW.md` itself, `config/gates.toml` untouched (`git diff 7ee30de..bc1f02a --
  config/gates.toml` is empty), and the four findings it disagreed with left recorded rather than
  argued. The wiring rule was followed — `CLAUDE.md:115` and `plan/plan.md:401` now read
  *"NOTHING IS FILED BLOCKER"* / *"was BLOCKER, re-scoped"*, with every earlier edition's paragraph
  kept and labelled as history.
- **The correction is disclosed inside the artifact it corrects.** GAP-M2-016 carries a dated
  RE-DERIVATION NOTE naming both independent re-derivers and stating why the fix was made in place
  rather than annotated. `[S21]`'s numeric thresholds did not move to accommodate it.
- **The sweep driver's resume semantics survive an adversarial read.** The obvious hazard — a
  supervisor-killed step stuck at `running` and therefore never retried — does not exist:
  `UNFINISHED_STATUSES = frozenset({"", "pending", "running"})` re-runs automatically, `TERMINAL_STATUSES`
  is `{"done", "skipped"}`, and the module's own comment records that the two axes *were* conflated
  once and were fixed (*"the comment here used to read 'everything else … is retried' while
  `plan_steps` guarded on `status not in ('pending','running')'"*). There is one such orphaned step
  right now (`env-names · validator`) and it will re-run without `--retry-failed`.
- **`9bcd8b6`'s mechanism reproduces more strongly than it claims.** Its story — a library excluded
  from `defaultTargets` is never built, `processHeader` answers the unresolvable import with a
  near-empty environment, and the pinned REPL drops the header's own diagnostic, so the caller sees
  `ok=True, errors=[]` — is corroborated on **17** sources by the sweep record, not just the one it was
  found on, and its `#check Nat` probe is what makes them visible at all. The finding against it
  ([WR-101](#wr-101)) is about the cohort count and the repair advice, not the mechanism.
- **S18's run is the first in the store with `is_gate = 1` and `git_dirty = 0`.** The gate discipline
  [WR-71](#wr-71) and [WR-75](#wr-75) were written about is exercised: `s18-main150m` reads
  `(1, 0, '48922eca…')` in `run`, against all fourteen earlier runs at `is_gate = 0`, one of which
  (`s16-ar-lr3e4`) is the `git_dirty = 1` row WR-75 quotes.
- **`bc1f02a`'s `Tests:` trailer matches its sessions, once WR-90 is accounted for.** The trailer's
  *"2729 passed · 1 failed · 2 skipped · 5 xfailed"* against
  `reports/_raw/2026-08-14T002802Z-node1.json`'s `{'passed': 2726, 'skipped': 7, 'failed': 1}`:
  skipped 7 = 2 + the 5 xfails, and passed differs by exactly the +3 [WR-90](#wr-90) predicts. The one
  failure is `test_the_resume_probe_can_be_taken_under_the_adopted_stack` in all three sessions at that
  tree state, which is the environmental flake the trailer names.
- **The 37.2% withdrawal is complete, including the derived figure.** All four loci restated, and
  `paths.py`'s *"Filtering retains 20,477 of 32,599"* — the derived number WR-100 flagged as
  inheriting the withdrawn denominator — is **gone**, not reworded. `test_corpus_screens.py:374`, the
  locus WR-100 called the one that matters, now reads *"a range, 0.295-0.364 by chunker, never the
  withdrawn 37.2%"*.

**The second block is the fourteenth edition's, over the 53 commits after `ff4008b`.**

- **Zero numeric thresholds moved in 53 commits.** `git diff ff4008b..HEAD -- config/gates.toml` is
  +630/−4 and the four removed lines are all inside `[S18].do_not_proceed_if`; `_gate_deviations()`
  is unchanged at `{S3: 1, S9: 2, S16: 4, S18: 3}`. Every new key in `[S19]`…`[S24]` was committed
  before the measurement it gates, checked by commit timestamp against the emitting report's
  `generated_at` — `[S19]`'s first tranche by 8 h 42 m, `[S20]`'s by 9 h, `[S23]`'s by 8 h 31 m, and
  `[S24]`'s disjointness limb before any driver existed. The one exception the file states about
  itself is `control_sorry_frac_spread_min = 0.50`, written the same day *after* its first draw
  refuted the claim it replaced — disclosed verbatim in the block (*"REWRITTEN THE SAME DAY AFTER ITS
  FIRST DRAW REFUTED THE CLAIM IT WAS BUILT ON"*), with both versions kept and the unsatisfiable
  original never committed. Not filed: the mitigations are the ones WR-20 asks for.
- **The PRE-REGISTRATION CHANGES table is at 18 rows, correctly numbered, and does not narrate its
  own counts** (`test_the_pre_registration_table_does_not_transcribe_the_deviation_counts` forbids
  it). Rows 15–18 each land in the commit carrying their own change. Row 18 is the only
  unsafe-direction move in the range and it applies WR-20's test to itself in writing, states the
  cost it imposes on the priority-1 pilot, keeps the replaced sentence unedited, and its two
  pre-spend limbs were read **before** the launch with the command and raw outputs committed at
  `plan/queue/2026-08-10-node1-main150m.toml:26-31` (`393fe21` 16:53:19Z, launch 17:00:02Z).
- **The R4 retirement block is the most disclosed decision in the project's history.** It records
  what is not claimed (R4 did not pass; the pre-registered protocol never ran; the only paired
  evidence reads against SCMD at p = 0.0347, p = 0.0002 at AR's held-out best), and answers the
  falsifiability question unprompted and against itself. Its "WHAT STAYS" paragraph is accurate: the
  six producers exist, the keys are unmoved, the 15 queue jobs are terminal `cancelled` in
  `/data/scmd/pm/queue-log-r4-rev3.jsonl`, and the three comparison rows are `undecided` exactly as
  it says they will remain.
- **The 2026-08-13 shared-run disclosure is accurate, and the one-failure trailers are honest.**
  `cb2cf85`/`de082ec`/`3cdbce5` are pairwise file-disjoint by `git show --stat`, the shared session
  `220951Z` really covers all three, and it was `F=0` so nothing was hidden in the union. The
  quoted environmental failure is named, characterised, and shown passing isolated three times
  (`224156Z` 12.76 s, `220802Z` 36.12 s, `225133Z` 11.65 s — the last matching `16ef3a2`'s "11.66s"
  to two decimals). Quoting a non-green suite line with its cause named is more honest than the
  alternatives and conforms to the project's own rule about what evidence a commit carries. Two
  observations offered rather than filed: the same practice on 2026-08-11 (`3e29ae3`, `3826342`,
  `17ccdaf`, one session `134935Z`) is **undisclosed**, and nothing mechanical enforces any of it —
  `.githooks/commit-msg` checks trailer shape and `Host:` only, and `scoreboard.py trailer-check`
  silently no-ops when `Report:` is a gap ledger (a list, so `.get("tests", {})` raises into a bare
  `except`).
- **`cbb1b57`'s "every refusal has been proven able to fire" holds.** Each gated-path refusal is
  driven through `main`, parameterised over multiple spellings including `..`-traversal, with a
  documented mutation proof *and* an accepting control arm. The one gap is small and worth naming
  rather than filing: the empty-source-list refusal (`sweep_sources.py:867-871`) has no test, and
  the module heads a block "THE FIVE REFUSALS" while its test module opens "Three of this driver's
  four refusals".
- **The 79-source freeze reconciles.** `config/hosts/node1-v3.toml` holds 79 unique library roots,
  head `['mathlib','batteries']`, tail alphabetical; `config/sources/v4.31-acquired.json` gives 57
  built repos contributing 82 libs, minus 5 rootless plus 2 in-workspace = 79, and the five dropped
  are exactly the five the commit names. The 78-vs-79 is a units difference (admitted **repos** vs
  library **roots**), reconstructable but stated in one place nowhere — the ordering half is
  [WR-94](#wr-94).
- **`c53f1cd` is a model ledger commit** — 22 lines, one file, refusing to add detector rows to
  `gates.toml` on WR-20 grounds and rejecting an attempt to rewrite a committed report's
  `evidence_id`. Its figure defects are [WR-100](#wr-100); its judgement is not in question.
- **The measure-tier ledger rule passes at HEAD.** Re-implementing `unnamed_failing_rows` and
  walking all 16 `$data_root/data/*/measurements.json`: six artifacts carry a failing row
  (`assemble_v1`, `nearmiss_v1`, `s16_v1`, `s24_v1`, `s25_v1`, `s9_v1`) and every one is named in an
  open ledger entry. `ORPHAN_LEDGERS` is asserted for **equality**, so the three 2026-08-12 joiners
  (S18, S24, S25) were a deliberate act with a written reason each.
- **S24's `required_measurements` are not WR-79's shape**: both `rl.policy_pass32_delta_pp` and
  `run.rl_wall_hours` have producers (`scmd/rl/s24.py:163,189`), the ledger's `scmd/rl/s24.py:184`
  citation is byte-exact, and the before/after pairing re-derives from the artifacts — 199 decls ×
  64 draws on both arms, verdict sets equal, the single dropped decl identified in both.
  GAP-RUNS-014's journal quotes reproduce verbatim, including the control run's 6 G peak.
- **The whitepaper amendment discipline holds.** `git diff ff4008b..HEAD -- whitepaper.md` is eleven
  added lines: one Appendix B tier heading and four Tier H rows. No `[m]` figure was touched. All
  four Tier H keys have notes and archived PDFs; `zhou2026attnsampler`'s "NP-hard" and
  "attention-matrix column sums" quotes reproduce from `references/pdf/2604.08564.pdf`.
- **`tools/scoreboard.py verify` is EXIT=0 with no new warning**, and the three stale-gate warnings
  are the long-standing S7b/S8b/S16 ones. S17 correctly has no report and no `SCOREBOARD.md` row;
  S19, S20 and S23 are green with their tiers as `gates.toml` declares them.

**The block below is edition 13b's — the laptop's independent 2026-08-11 audit — covering the 34
commits after `ff4008b`, as published.**

- **Zero threshold lines were removed or changed in 34 commits.** `git diff ff4008b..HEAD --
  config/gates.toml | grep -cE "^-[a-z_]+ *="` returns `0`. The whole diff is additive — `[S19]`
  through `[S24]`, `[S23]`'s two gated rows, `[S21]`'s cross-source and ambient rows — and the two
  non-numeric moves are both in the pre-registration table with their own narration (rows 16 and
  17). Under a retirement of the project's own kill gate, that is the strongest single fact in this
  edition.
- **The retirement is recorded to the standard the file demands, and this audit could not improve
  on the disclosure.** The block above `[S17]` states what is NOT claimed (R4 did not pass; the
  protocol never ran; the only paired evidence reads against SCMD, AR 0.18125 vs 0.10750,
  p = 0.0347, p = 0.0002 at AR's held-out best), calls the move *"the exact move WR-20 refuses"* in
  its own words, and answers the falsifiability question unprompted. `916399a`'s commit message
  repeats all of it. Whether the decision is *right* is the maintainer's; whether it is *recorded*
  is this audit's, and it is.
- **S23's session record matches its trailer to the digit** — but only in the second checkout.
  `2026-08-11T104347Z-node1.json` lives in `~/LeanDLLM-s23`, not `~/LeanDLLM`: sha `e11d5321`
  (= the report's `git_head`), `git_dirty False`, **2,726 passed, 169 not_run**, tiers `unit,cpu`,
  exactly as the commit claims. Worth knowing before concluding a session is missing.
  (`2026-08-10T100536Z-node1`, S20's, is on neither host — `reports/_raw/` is gitignored and
  prunable, so its counts are no longer independently checkable. Not filed: the report's own
  provenance carries `started_at 2026-08-10T10:05:36Z`, the host, the interpreter and the fixture
  attestation, and `scoreboard verify` re-derives the report `ok`.)
- **M9's "never spawns Lean" contract holds under an AST check that reads function bodies.**
  `tests/unit/test_rl_env.py::test_scmd_rl_never_imports_scmd_lean` walks every file in
  `scmd/rl/` and flags `scmd.lean` imports at any depth; it is green and the grep agrees. The
  REPL-owning half genuinely lives in M7 (`scmd/eval/agreement.py`), which is the right side of the
  boundary — see [WR-112](#wr-112) for the one sentence of the contract that does not match.
- **The DDPD identity S23's parity row cites reproduces from the archived PDF.** `liu2025ddpd`
  Remark 3.2, quoted in `references/notes/liu2025ddpd.md` and again in `rl.env_parity_frac`'s
  source string: *"Under this perspective, masked diffusion (Eq. (8)) can be interpreted as a
  denoiser-only modeling paradigm with a fixed planner."* `pdftotext -q
  references/pdf/2410.06264.pdf - | grep -n "denoiser-only"` puts it at line 635. **The phrase
  greps as two lines, not one** — `pdftotext` breaks it mid-quote, so a full-sentence grep returns
  nothing and looks like a failed reproduction. Grep a fragment.
- **Tier H's four citations are registered where the project says they should be**, and
  `jazbec2025unmasking` returning **0 hits in `CLAUDE.md`** is correct, not a miss: `CLAUDE.md`
  carries the tier row and the spine only, by its own stated policy (*"Everything below Tier B is a
  POINTER, not a table"*). It is in `references/INDEX.md` (2), `scmd.bib` (1) and the whitepaper's
  Appendix B (1).
- **Pre-registration table rows 15–17 are all present, and row 17 discloses against itself.** It is
  the first row whose "measured" column cites a figure the file labels as not-evidence, and it says
  so in three sentences rather than being caught doing it: *"192,272 is S21c's build log: no
  `reports/S21-*.json` exists, no SCOREBOARD row, and `scoreboard verify` re-derives none of it …
  What the row must NOT be read as is a claim that 192,272 has been verified."*
  `plan/plan.md`'s P10 cell repeats the disclaimer in its own words. [WR-111](#wr-111) is about the
  row's commit status, not its honesty.
- **Every open finding's `Verify` block was executed verbatim — all 23, `WR-60` excepted because it has none — and every one reproduces.** node1's
  store still reads all eight runs `finished_at = NULL` and `is_gate = 0` with `s17-pilot40m-scmd`
  at `status='running'` (WR-71), all three `r4_pass1_*` comparisons `undecided` with
  `decided_at NULL`, `eval_metric` at **0 rows** (WR-81), and `s16-ar-lr3e4` at `git_dirty = 1`
  (WR-75). WR-64's four changed rows and 4.927e-7 headroom, WR-66's `open-not-yet-under-test`,
  WR-70's `{bm25:0, k1:0, retrieval:0, rocketqa:0}` over the S16 report, WR-82's mutual
  non-reference, WR-86's absent `references/train/` and WR-87's three ledger contradictions all
  stand unchanged.
- **The working thread filed three gap entries against itself in this window, and one of them is
  the most consequential finding in the 34 commits.** GAP-M2-019: *"THE CORPUS IS NOT REPRODUCIBLE
  ACROSS PYTHON VERSIONS, AND `corpus_id` CANNOT SEE IT"* — the golden batch rebuilds differently
  on 3.12 and 3.13.14 against an identical shard and identical `array_sha`, reproducing at three
  ancestor commits including the one that generated the fixture, stable across three
  `PYTHONHASHSEED` values. It was found by trying to emit S20 from the laptop and reading a red
  required tier rather than working around it, it exonerates the `_EligibleView` rewrite by name,
  and it ships with a holding guard. Alongside it, GAP-M1-011 (the CoreM environment floor, bounded
  at 11.6% of one source) and GAP-M2-018 (admitting a library makes its missing types mathlib's
  problem: −564 examples). No finding below duplicates them.
- **`e11d532` repaired a suite-red debt by transcription and said so.** Both fixes are the ledger
  entry's own sentence moved into the field the schema requires, plus `S21` added to
  `ORPHAN_LEDGERS`; the commit explicitly offers the fix field back to the S21 session
  (*"nothing here changes what GAP-M1-007 claims, measures, or blocks"*). That is the right way to
  clear another thread's debt.

**The block below is the thirteenth edition's, covering the five commits after `b38bf58` and the
live re-derivations.**

- **All five commit trailers conform and every numeric `Tests:` claim matches a `reports/_raw/`
  session.** The matching mechanism, worth internalising: the store never carries a commit's own
  sha for its pre-commit run — each session records the **parent** sha with `git_dirty: True`.
  `5db58dc`'s "2565 passed · 5 xfailed · 0 failed" matches session `195612Z` exactly (the 5 xfails
  each carry a gap id); `2249df9`'s "269 passed" is exactly 15+251+3 in session `202729Z`. The
  eight new sampler-record tests first ran **4-failed** (session `195554Z`) and caught a real
  defect before landing green — the commit's own narrative, corroborated. Two caveats, noted not
  filed: three of the eight assert on `cli.py`'s *source text* via `SRC.index` ordering ("outside
  the demotion block" is enforced as textual position, which would not catch the records nested in
  a later conditional — the property does hold in the shipped code, read from the diff), and
  `cmd_s16_pass1`'s payload path itself has no executable test (it needs a checkpoint, the corpus
  and a live REPL).
- **`2fa4101`'s "the splice was not recoverable mass" is a measurement, not prose.** The figures
  live in `tests/fixtures/scmd_passk64.json` (51,200 Lean-verified candidates, node1,
  `measured_at 2026-08-09T17:05Z`): baseline `splice_frac` 0.236172 → A1 0.013359 with `pass@1`
  0.102109 vs 0.100 and solved 38 vs 33 — and
  `test_passk64.py::test_repairing_the_splice_does_not_raise_pass_at_1` asserts the inequalities on
  the fixture. GAP-M7-009's `test:` field names two live, green assertions.
- **`2249df9`'s transcriptions re-derive, fixture and store.** Every McNemar (b=6/c=17 →
  p = 0.034690, published 0.0347), every strata rate, the parse/splice/sensitivity decomposition,
  the host-reproducibility block (b=4/c=7, p = 0.548828), all six held-out regression slopes, the
  epoch-mean training losses (0.490566→0.109827, 0.361514→0.001332, the 317× ratio) and the
  wall-clocks (AR 34.6044 h; pair 68.36 h = 2.848 days) reproduce exactly — the two exceptions are
  filed as [WR-84](#wr-84) and [WR-85](#wr-85). One pre-existing wrinkle noted, not new: the
  store's SCMD `MAX(wall_s)` reads 32.39 h because the arm crashed and resumed, so the per-step
  column cannot carry its across-fault total; 33.76 h (the incident record) and CLAUDE.md's 33.67 h
  is a definitional wrinkle that predates these commits.
- **`ff4008b`'s two-commit stamp design is sound.** A commit cannot contain its own hash, so the
  stamp lands in a follow-on commit whose parent is the corrections commit and whose message says
  exactly that; the previous convention (stamp what was *read against*) was one-behind-forever, and
  the trade is disclosed. PDF rebuilt in the stamp commit's minute, 108 pages, page 1 reads
  `2249df9`, Dropbox copy byte-identical.
- **`aa8c0b1`'s queue is machine-parsed, and validates.** `scmd/pm/queue.py::parse_queue` is a
  strict parser, `scmd.pm.supervisor check` re-run read-only during this audit: 3 jobs, no `after`
  chains, exit 0. Caveat noted, not filed: no test parses committed `plan/queue/*.toml`, so the
  `Tests: supervisor check validates` trailer is a one-time manual claim — proportionate for a
  module that writes nothing any gate reads.
- **The five wr/* branches are all fully merged into HEAD** (`git rev-list --count HEAD..<b>` = 0
  for all five) and every merge claim in `HANDOFF.md`, `CLAUDE.md` and this file is accurate.
- **The p256 screen's verdict discipline held under temptation.** Its summary at 128 draws carries
  `"verdict_emitted": false` with `no_verdict_because` naming the protocol reason (the
  pre-registered thresholds apply at 8 draws and `distinct_frac` is not scale-invariant) and
  `"_doc": "NOT A GATED MEASUREMENT"` — the instrument refusing to emit a verdict off its
  registered scale.
- **Goldpath outputs are absent on node1, and that is the scheduled state**, not a failure: the
  queue is dated 2026-08-10, the p256 supervisor holds `gpu0.lease`, and the goldpath queue's own
  header forbids starting while it drains.
- **node1's kernel journal is clean since 2026-08-08** — zero Xid/NVRM/MCE/ECC hits — recorded as
  an observation, expressly not as the health guarantee [WR-83](#wr-83) explains it cannot be.

**The next nine are from the twelfth
edition and cover the S17 campaign — the arm comparison, the sampler screen, the held-out curves and
the reference tier.** Then eight from the eleventh
edition covering S16's emission and the S17 incident. Then seven from the tenth
edition covering the adopted stack. Then the next three are from the ninth
edition and cover the S9/S11/S12/S15 emissions; the five after those are from the eighth and cover
S9–S15; the six after those are from the seventh and cover S14, S7c and
`corpus_v2`; the next seven are from the sixth and cover S7, S8 and the two S7b design commits; the
eight after that are from the fifth and cover the in-flight S7 work and the 2026-08-01 references
pass; the following six are from the fourth and cover S4–S6.

- **Every statistic in the arm comparison re-derives exactly, computed independently from the stored
  counts.** Four McNemar exact two-sided p-values from `sum(C(n,i))/2^n`: the pilot comparison
  (b = 6, c = 17) → **0.034690** against a claimed 0.0347; SCMD ep100 vs AR ep8 (b = 2, c = 19) →
  **0.000221** against 0.0002; AR ep8 vs ep100 (b = 16, c = 10) → **0.326940** against 0.3269; and
  GAP-M7-008's accidental null control (b = 4, c = 7) → **0.548828** against 0.5488. The strata
  recombine into the headline candidate-weighted with no residue on either arm (548 + 252 = 800,
  30 + 56 = 86, 66 + 79 = 145), which is what
  `test_the_strata_recombine_into_the_headline_rather_than_replacing_it` was pre-registered to
  assert. `Verify:` the script in this edition's working notes —
  `python -c "from math import comb; ..."` — reproduces all four in one line each.

- **The ambient decomposition is single-host and its arithmetic closes on the anchor.** The obvious
  attack: GAP-M7-007 compares a *model's* per-target successes against a *constant-tactic battery*,
  and GAP-M7-008 measured that host nondeterminism flips 11 of 200 targets — so a decomposition that
  mixed hosts would be meaningless. It does not. `tests/fixtures/ambient_baseline.json` records
  `"host": "hyperlolipop"` and `[S17]`'s block anchors the arm at *"[m] hyperlolipop"* with 83/800.
  The decomposition closes on it exactly: `0.34434 × 212 = 73.0` reachable-target successes plus
  `0.01701 × 588 = 10.0` on the complement is **83**, the hyperlolipop total. The cross-host quote in
  `doc/r4-pilot-comparison.md` §1 (an ambient 45/200 from the laptop against node1 arm numbers) is
  safe for a different reason: the battery involves no model, no sampler and no CUDA RNG, so
  GAP-M7-008's mechanism — bf16 kernel selection and RNG stream layout — cannot reach it, and the
  REPL is pinned at `0cc6026` on both.

- **The sampler campaign's central self-imposed constraint holds, mechanically.**
  `plan/P8-gate/sampler-screen.md` opens with *"`config/gates.toml` gets no diff from this campaign …
  An empty `git diff config/gates.toml` across the whole campaign is itself one of the checks
  below."* `git diff --stat daf5d9a..HEAD -- config/gates.toml` is **empty**, and
  `tests/unit/test_sampler_screen_preregistration.py:148` asserts it structurally rather than by
  diff. The floor amendment's negative control is real code, not a promise:
  `test_the_degenerate_anchor_is_rejected_by_both_criteria_and_not_only_by_the_floor`
  (`tests/unit/test_passk64.py:157`) reads `B_anchor_topk1` from the committed screen and asserts it
  fails **both** criteria at the amended floor — 0.143× diversity against 0.70, and 0.694× dead_frac
  against 0.5 — so the degenerate case is rejected twice and `dead_frac` alone would still catch it.

- **The amended floor's value is not outcome-determining, which is the check the amendment itself
  does not make.** The worry a post-hoc `0.90 → 0.70` invites is that 0.70 was chosen to admit
  something at 0.71. It was not: the rule applies at `distinct_frac_thresholds_apply_at_draws = 8`,
  where all four family-C variants read **0.823–0.850** and the degenerate anchor reads **0.143**.
  Any floor in the open interval (0.143, 0.823) yields the identical shortlist, so the shipped value
  sits in the middle of a wide indifference band rather than at its edge. The n = 64 figure that
  clause 3 argues from (C1 at 0.718) is not the number the rule reads.

- **No `[m]` figure in `whitepaper.md` has been edited.** Diffed line-by-line against the frozen
  `references/whitepaper.v1.1.orig.md`: seven `[m]`-carrying lines are not present verbatim, and all
  seven turn out to be supersessions appended beside the original rather than replacements. §10's R3
  row now reads *"11.2% zero-dep proofs **[m]** — superseded by v2's **25.8%** **[m]**"*; R6's reads
  *"336-token p99 vs Ly=384 **[m]**; at ms16k the excluded tail is 0.69% **[m]**"*; and `2.39 days`,
  `41.9 epochs`, `17.1 GB` and `11.2%` each still occur two to five times in the current file. The
  no-edit rule held across the largest amendment window the whitepaper has had.

- **Pass 5 is empty: no threshold moved in 71 commits.** Parsed both `gates.toml` revisions with
  `tomllib` and compared every leaf: **zero** numeric or boolean values changed, **zero** keys
  removed, and the ten added keys are all `[S17.thresholds]` report-only rows or payload contracts
  (`pass1_ambient_*`, `pass1_payload_*`, `pass1_stratify_by_no_deps_record`,
  `pass1_r10_reachability_report_only`, `sampler_pad_commit_both_directions_report_only`). The only
  changed value in the whole file is prose — `S16.do_not_proceed_if`, re-priced for WR-72, which is
  closed. A campaign that produced this much measurement and moved no bar is the strongest single
  fact in this edition.

- **`scmd/pm/` really is inert, as `CLAUDE.md` claims.** The claim is *"writes nothing any gate reads
  and is imported by no other module"*, and it is the kind of claim that decays silently. Checked
  both halves: `grep -rn "scmd\.pm" scmd/ tools/` outside `scmd/pm/` returns **nothing**, and every
  write in the package goes to a caller-supplied `--out` path, a snapshot JSONL or a supervisor log —
  no `reports/`, no `$data_root` measurement artifact, no `gates.toml`.

- **The architecture sweep adopted nothing and could not have moved a running arm.** `8e5aee3` adds
  `MICRO` as a **new** `TIERS` key and `configs/micro.toml` as a **new** file, and its own acceptance
  line states the reason: *"no existing config's `config_hash` moves and the running matched-AR arm
  stays resumable."* `git diff --stat 790e2fa..HEAD -- configs/ config/` touches exactly three files
  — `gates.toml` (report-only additions), `configs/micro.toml` (new) and a host config. Neither
  `pilot40m.toml` nor `main150m.toml` nor `ar40m.toml` moved.

- **Tier G.6's quotes reproduce from the archived PDFs, and the library's own four-surface check is
  green.** Spot-checked the load-bearing G.6 claim — that hyper-connections at `n = 1` are *worse*
  than a plain residual — against `references/pdf/2409.19606.pdf`: `pdftotext | grep` returns both
  `2.811` and `2.822` at lines 789–790, matching `references/notes/zhu2025hyperconnections.md`'s
  table. `test_refs_library` and `test_refs_quotes` outcomes read from `reports/_raw/` rather than
  re-run (hard rule 1): **532 passed, 0 failed** across the last six sessions.

- **The S17 incident record's `[m]` figures reproduce from node1's store, to the digit.** This was
  the first thing checked, because `790e2fa` is the commit that re-prices R4's risk and it was
  written from a `journalctl` reading. Over the last 3,967 pre-fault rows of `s17-pilot40m-scmd`:
  mean `step_ms` **458.62** against the commit's 458.68 (the 0.06 is the truncated step at the
  fault, which the commit excluded), `vram_peak_gb` **10.842577408** flat to nine decimals against
  *"flat 10.843"*, mean `mfu` **0.5679** against *"MFU 0.569"*, and post-resume mean `mfu` **0.5686**
  including the compile warm-up step — the commit's 0.5697-vs-0.5694 pair is that series with the
  warm-up excluded. `step_ms` ≈ 458 is also the right number for a *reason*: `configs/pilot40m.toml`
  ships micro-16 × accum-4 and 4 × 115.806 ms = 463 ms, so the optimizer step and the pinned
  micro-batch step agree. The incident record is not a story told around a crash log.

- **The hold-out really landed in the run, not only in the config.** The strongest available check is
  the run's own shape: `s17-pilot40m-scmd` has `MAX(step) = 263,800` over 100 epochs, which is
  `ceil(168,807 / 64) = 2,638 × 100` exactly — the three-way intersection's count, not the shard's
  3,014. And the S16 arms, which pre-date the split, have 3,014 steps per epoch and 60,280 total,
  which is the shard's. The two populations are visible in the artifacts and each run is on the one
  its commit says.

- **The 0.1973-vs-0.2158 pair that decides the peak-LR question reproduces exactly, and it is the
  last-500-step mean.** `a67f14e` cites it as *"final loss"* without naming a window, which is the
  kind of figure an audit normally cannot check. It resolves: last 500 steps give **0.1973** and
  **0.2158** for `s16-scmd-lr3e4` and `s16-scmd-lr6e4`; last 100 give 0.1999 / 0.2184 and last 1,000
  give 0.1986 / 0.2174, and the final *epoch* means are 0.1959 / 0.2152. So the quoted pair is one
  consistent window on both arms, the ordering is stable under every window tried, and 3e-4 wins on
  all of them. [WR-60](#wr-60)'s narrowing rests on this.

- **GAP-RUNS-008's stratification is internally exact.** Every count in the missing-gold entry
  reconciles: 10,518 + 2,479 = **12,997**; 61,230 + 135,699 = **196,929**; 12,997 / 196,929 =
  **6.5998%**; 10,518 / 61,230 = **17.18%** against 2,479 / 135,699 = **1.83%**, ratio **9.40×**; and
  10,518 / 12,997 = **80.9%** of the defect in the zero-gold stratum. The two populations it and
  GAP-RUNS-006 use — 196,929 parsed blocks and 192,836 shard rows — are different and **both are
  named at every use**, which is WR-31's lesson applied without being asked.

- **Every gap ledger entry's `test:` path resolves to a real test function.** All ten across
  `reports/gaps/S16.json` and `reports/gaps/S17.json`, checked by resolving `def <name>` in the named
  file: `test_a_missing_measurement_produces_no_row_rather_than_a_passing_one`,
  `test_the_eligible_view_draws_exactly_what_the_full_scan_draws`,
  `test_the_objective_refuses_p_tac_without_the_spans_the_repl_supplies`,
  `test_value_sep_is_recovered_from_the_source_when_the_record_predates_the_field`,
  `test_the_sustained_row_is_a_different_quantity_and_cannot_become_the_gate`,
  `test_a_failing_candidate_names_its_target_because_a_count_does_not`,
  `test_the_ar_baseline_holds_the_same_pad_invariant_as_the_diffusion_arm`,
  `test_the_shard_the_runner_reads_is_the_train_side_of_a_split`,
  `test_missing_gold_is_a_property_of_the_corpus_not_of_the_eval_draw`. This is what
  [WR-74](#wr-74) is *not* about: the ledgers are well-formed, they are simply unchecked.

- **The S16 commit's trailer matches its session record exactly.** `2026-08-05T214940Z-node1.json`
  on node1: `exitstatus 0`, outcomes `{'passed': 2372, 'skipped': 3}` (pytest reports an xfail as
  skipped at the report hook; the trailer's *"3 xfailed"* is the same three),
  `tiers_executed ['unit','cpu','lean','gpu','gpu24','measure']` matching the declared set,
  `git_sha 440adf1aaff4` = the parent commit as the report's own header states, `not_run []`, and
  `budget_violations ['lean: 953.6s > 720s budget']` — which the report also prints rather than
  swallowing. `git rev-parse a67f14e:reports/S16-runs-runs.md` returns
  `1691f5bd297baa0c50b4e8e22c65f5037626ed68`, the blob the trailer names.

- **Only three thresholds moved in 32 commits, all disclosed, and nothing was removed.** Loading both
  revisions of `gates.toml` with `tomllib` and diffing every leaf: `[S16].epochs_per_day` 63.57 →
  72.62, `[S16].peak_vram_gb_max` 22.318 → 11.533, `[S18].epochs_per_day` 22.13 → 25.28. Each has a
  `DEVIATION` block above it; six keys were added (four `pass1_probe_*`/control keys in `[S16]`, two
  stratification keys in `[S17]`), all of them pre-registered *before* the instrument or the campaign
  they govern; and the removed set is empty. The one row that moved **while still passing** —
  `[S16].epochs_per_day`, 72.62 inside the old band by 0.67% — is the strongest available answer to
  `[S9]`'s own test question, and it was taken.

- **Both new citations resolve across all four surfaces.** `kim2025rainbowpadding`, which GAP-M3-004
  credits with predicting the `<pad>` leak *in writing on 2026-08-03*, and `chen2024premiseorder`,
  which `[S17]`'s condition 4 rests on, are each in `references/INDEX.md`, `references/scmd.bib` and
  `references/notes/`, with an archived PDF. The GAP-M3-004 claim is a **pre-registration in the
  strict sense** — the note predates the measurement — and it says so.

- **Every arithmetic claim in the three new DEVIATION blocks re-derives, and none of the derived
  figures was re-measured.** `86,400 × 32 / (0.225533 × 192,836) = 63.5719` → the pinned 63.57;
  `86,400 × 8 / (0.161995 × 192,836) = 22.1266` → 22.13; `20.289 × 1.10 = 22.3179` → 22.318;
  `12.609 × 1.10 = 13.8699` → 13.870; the speedups are 1.51599 and 1.37014 → 1.516× and 1.370×; the
  calendars are 1.573 and 4.520 days, so R4's pilot pair is 3.146 → the stated 3.15. `[S16]`'s old
  band `[35.7, 48.3]` genuinely excludes 63.57, so the claim that these rows *"would have gone RED
  because the model got faster"* is true rather than rhetorical. The `[S18]` block's own
  14.863-vs-14.860 paragraph (`:2073-2080`) pre-empts the obvious audit question and answers it
  correctly: `[S9]`'s pin came from the pre-emit run at 13.509 and the committed row is 13.51160, and
  re-deriving a committed stage's target to match a later block is the edit that makes a re-derived
  report stop re-deriving.

- **The two-commit discipline was real, and the inert commit is what makes the speedup readable.**
  `786dba1` (08:50 UTC, gates + CLAUDE.md only, no code) precedes `79a56a0` (09:40, the port with both
  defaults OFF) precedes `d788b62` (13:57, the flip). With the flags off the same pass returned
  `pilot_step_ms` **341.906** against a pin of **341.916** — three parts in a hundred thousand — which
  is a genuine null result for "the port changed nothing", and it is only available because the port
  landed before the flip. `impl_adopt_min_speedup = 1.05` is disclosed in the file as chosen after
  seeing 1.494×, which is the right disclosure and costs nothing, since it binds nothing at 1.36–1.49.

- **The arms are still matched, including on the two new switches.** `matched_pair_diff` over the
  shipped configs returns `{}`; `compile_model` and `flex_cross_attention` are both in
  `MATCHED_FIELDS` (`scmd/train/run.py:141`) although arm-symmetry alone would have permitted leaving
  them out; `configs/ar40m.toml` includes `pilot40m.toml`, so the AR arm inherits both. Verified with
  `RunSpec.load` on all three configs: pilot `True True` at micro 16 × accum 4, ar `True True` at
  micro 16, main `True True` at micro 8 × accum 8 — i.e. WR-61's fix is in the tree and the effective
  batch is 64 on every arm.

- **`main_perm_rel_err_fp32` sitting 5% below its bound is disclosed, not hidden — and it predates the
  adopted stack.** The first hypothesis this audit formed was that flex had degraded the fp32
  invariance figure from the ~4.4e-7/5.0e-7 that `[S9.thresholds]`'s comment still quotes. It had
  not: the values are identical in the pre-flip report, the S9 report's own source strings decompose
  them (vocab half 2.074e-06, pointer half 9.507e-06, *"essentially ALL of it is in the pointer
  half"*), the worst case is taken over three seeds rather than the first *"because the figure
  straddles its bound"*, and **GAP-M3-002** already says in the committed report that the row *"no
  longer has the ~20x margin it was pre-registered with, and how close it sits depends on the CARD"*,
  with the laptop's 1.081e-5 recorded as outside. That is the disclosure this audit would otherwise
  have asked for. The only residue is that `[S9.thresholds]`'s inline comment still quotes the
  superseded 4.4e-7/5.0e-7 pair; the ledger and the report both correct it, so it is noted here rather
  than filed. [WR-64](#wr-64) is a different claim — that the figure has never been *taken* under the
  adopted path — and stands.

- **`lee2024fp8` is cited in a live `[S17]` pre-registration block and is absent from `scmd.bib`;
  that is deliberate and the quote reproduces.** Pass 8 requires an external claim to resolve to an
  archived source. `references/gpu/INDEX.md:22` states the split — *"External claims are in
  sources.md, deliberately not in `scmd.bib`"* — the entry is `sources.md` S-14 marked `[local]`, the
  PDF is at `references/gpu/pdf/2405.18710-to-fp8-and-back-again.pdf`, and
  `pdftotext -q … | grep -n "diverged for 18 of 188"` returns line 113,
  *"we found that the BF16 models diverged for 18 of 188 runs"* — verbatim, matching both
  `notes/fp8.md:189` and the gate comment. The GPU KB is a second library, not an unsourced one.

- **The `Plan item:` trailer on all four adopted-stack commits names no row in `plan/plan.md`, and
  that is house style rather than a defect.** *"P4 — integrate the model/hardware optimisation
  knowledge base"* does not occur in the plan; neither does *"P7 (S15) — the fired stop clause,
  discharged"* (`06e0666`) nor *"P8 gate entry — close what can be closed without a GPU or a REPL"*
  (`0110451`/`c0aca5a`). `.githooks/commit-msg` enforces the `P<n>` shape and the trailer's presence,
  not a verbatim match, and every recent commit uses phase-plus-description. Checked so the next
  reviewer does not file it as WR-16's class.

- **The second stale-gate warning `verify` now prints is a new pre-registration, not a moved
  threshold.** The ninth edition recorded one expected warning (S7b); there are two. The S8b one is
  `k_freq_vs_predicted_maxdev`, `sibling_scope` and `sibling_scope_ladder` going `None -> value`,
  added by the unblocking pass at `7c9276f` **after** the S8b report was emitted — new keys, so the
  committed report's gate block predates them and `verify` says so. The drift string is the evidence
  and it is complete rather than truncated: every entry reads `None -> value`, so no existing number
  moved (a moved threshold would print `old -> new`). Note `k_freq_vs_predicted_maxdev` is a *new*
  key measuring deviation from the closed form, not the old `k_freq_maxdev` re-pointed. All four
  2026-08-04 commit messages disclose both warnings as pre-existing. `EXIT=0`, 19/19 re-derive:

  ```
  ok   S8b-M2-dataset.json  [RED]  ce7e67f7e3bb1cb2  ⚠ stale gate: k_freq_vs_predicted_maxdev None -> 0.0041; sibling_scope None -> file_or_namespace; sibling_scope_ladder None -> ['file', 'file_or_namespace', 'import_nbhd_d1', 'cited_universe']
  ```

- **S9's RED is one row, and the structural claim it exists to protect is intact.** The stage that
  matters most for §5.1 came back with `model.perm_rel_err_fp64 = 2.48e-14` against a 1e-12 bar —
  four orders of margin — `model.k_axis_params = 0`, `model.ar_arm_params_match = True`, and
  `matched_ar()` verified as `replace(self, causal=True)` at `scmd/model/scmd.py:157-159`, i.e.
  §9's "same premise encoder, same parameter count" is an identity rather than a claim. The single
  failing row is `model.main_bf16_argmax_agree` 0.995469, carried as GAP-M3-003 and now
  `xfail(strict=True)` with its id, so closing it turns the suite red. `[S9]`'s `do_not_proceed_if`
  names `perm_rel_err_fp64_max` and `perm_rel_err_fp32_max` and GAP-M3-001; none of the three
  fired, and the report says so rather than leaving the reader to check.

- **`references/SOLUTIONS.md`'s GAP-M4-001 row still resolves, and it is the row WR-58 turns on.**
  Pass 8 item 3 requires an in-repo `file:line` in a survey row to be checked rather than trusted:
  the row names `ident_atoms` selecting on `kind == "TermInfo"` as the authoritative filter, and
  `grep -n "def ident_atoms" scmd/lean/deps.py` returns **581**. The function has not moved, the
  survey is not stale, and the fix it names is still a call-site change plus an offsets-emitting
  pass — which is why WR-58 can say the remedy is owned rather than unknown.

- **No threshold moved in these 11 commits, including under a fired stop clause.**
  `git diff eee5a03..HEAD -- config/gates.toml` is empty. That is the strongest single observation
  in this edition: `[S15]`'s bar is 1.0, the measurement came back 0.985, and the commit that
  recorded it wrote *"The bar is not moved … never lower the threshold, because the threshold IS
  the definition of the instrument being trustworthy"* — then did not move it. WR-20's rule has now
  survived its hardest test in the project so far, which is the one where holding the bar stops the
  project rather than costing a re-measurement.

- **The encoder is not the 5,248-token-sequence-behind-a-boolean-mask the Tier G pass warns about,
  and the residual is measured at 1.42× on the operator rather than 5.49–8.00×.** The uncommitted
  Tier G notes tell P4 that *"the encoder must not be built as a 5,248-token sequence with a boolean
  mask … check this before model size if the re-pinned ms/step comes back large"*, and the re-pinned
  ms/step **did** come back large (341.916, 2.52× the old pin), so this was the first thing checked.
  It does not land. `scmd/model/encoder.py`'s premise stack is exactly the recommended fix and says
  so in its own docstring — *"Premises are folded into the batch (`(B, K, Lp) -> (B·K, Lp)`), the
  encoder stack runs, and nothing inside it can see another slot"* — and the mask that does exist is
  a **broadcast key-padding** mask, `key_padding_mask[:, None, None, :]` at `scmd/model/layers.py:122`,
  not an itemized `(Lq × Lk)` document mask. `dong2024flexattention`'s figure is scoped in its own
  words to *"SDPA kernels with itemized attention masks"* (`references/pdf/2412.05496.pdf`, line
  915). Measured at SCMD's real decoder cross-attention shape (`B=32, H=8, Lq=384, Lk=5248, Dh=64`),
  `attn_mask=None` against the shipped `(B,1,1,Lk)` bool mask: **bf16 1.970 → 2.799 ms/call (1.42×),
  peak 0.370 → 0.370 GB (1.00×)**; fp32 13.268 → 13.542 ms (1.02×). At six decoder layers,
  forward + backward, that is single-digit per cent of a 341.9 ms step and **zero** memory — so it
  cannot be the reason VRAM went binding, and `flex_attention` is an optimisation rather than a
  correction. **Host caveat, stated because this project enforces it:** taken on the laptop's RTX
  4090 *Laptop* under torch 2.13.0+cu130, not node1's desktop part on 2.10.0+cu128; the *ratio* is
  what is claimed, not the absolute ms.

- **`corpus_v2` contains zero `<unk>`, over every token in all three arrays.** 10,046,071 premise +
  4,934,147 proof + 6,260,607 target = **21,240,825 tokens, 0 occurrences of `UNK_ID = 7`.** The
  randomised-name distribution is the one thing in the corpus the ms16k artifact never saw during
  training, and it is clean; the mechanism is `NamePool.build` rejecting any candidate over
  `max_name_tokens`, so `NAME_LP = 8` is enforced at generation and not merely hoped for. This is
  the measured half of [WR-55](#wr-55) and the reason that finding is MINOR.

- **M3 does not import M1, and the boundary is asserted rather than observed.** Every `scmd.lean`
  string under `scmd/model/` is a docstring or comment *about* the prohibition —
  `scmd/model/__init__.py:1` (*"Never imports scmd.lean"*), `repair.py:34` and `:121`
  (re-implementing `enclosing_span`'s rule *against the specification* rather than importing it),
  `noise.py:221`, and `s10_gate.py:310` which is the check itself. `test_scmd_model_never_imports_scmd_lean`
  exists and has a recorded failure in `reports/_raw/2026-08-03T004253Z-hyperlolipop.json` followed
  by a pass at `T004423Z` — i.e. the test caught a real violation during S11's build and the
  violation was removed, which is the only evidence that makes a boundary test worth having.

- **A failing measurement turns a report RED whether or not `gates.toml` requires it.** Worth
  recording because S13 and S15 both ship measured rows that are *not* in their
  `required_measurements` (`dash.downsample_preserves_envelope`, `dash.external_urls`,
  `eval.ablation_arms_complete`, `eval.deps_removed_stage1_frac`), and the pass-4 hazard is a
  criterion that silently becomes report-only. It does not apply here: `compute_status`
  (`tools/scoreboard.py:152-155`) appends a reason for **any** measurement with `verdict == "fail"`,
  and the classifier at `:169` maps any reason containing `"failed"` to RED. A missing *required*
  measurement gives INCOMPLETE, which is the correct weaker verdict. Both `[S13]` rows that are
  gated by a threshold but absent from `required_measurements` are therefore live gates.

- **The `[S9]` re-pin passes the WR-20 test, and the diff is the evidence.** Two thresholds moved in
  22 commits: `pilot_peak_vram_gb_max` 12.9 → 24.141 (loosened 87%) and `main_peak_vram_gb_max`
  15.2 → 14.860 (**tightened**). A loosening after a measurement is the exact shape WR-20 refuses,
  and three things separate this one: the re-pin was **ordered in advance** by
  `plan/P4-model/gates.md` (*"stale by construction … must be re-pinned as a DEVIATION block that
  `SCOREBOARD.md` counts, old and new values both visible"*); the block writes the test out and
  applies it (*"would the re-pin have happened if the rows had PASSED? Yes"*); and
  `main_peak_vram_gb_max` **passed** at 13.509 against 15.2 and was re-pinned anyway, which is the
  only observation that distinguishes a rule from a rationalisation. `git diff 8cfc561..HEAD --
  config/gates.toml | grep -E "^-[a-z_0-9]+ *="` returns exactly those two lines. Separately, the
  two gates *added* at S8b's P4 entry (`k_drawn_maxdev`, `mixture_vs_achievable_maxdev`) sit beside
  the two RED rows rather than replacing them, and both RED rows still carry their original bounds.

- **S14's `bruteforce_agree = 1.0` re-derives from an enumeration written independently of the
  repo's.** The strongest available check on the stage, and it holds: over every `(n, c, k)` with
  `n ≤ 12` and `k < n`, an `itertools.combinations` enumeration written in this audit agrees with
  both `pass_at_k` (Figure 3's product, float) and `pass_at_k_exact` (the binomial ratio, exact
  rationals) — **638 triples, 0 mismatches**. 638 is also the right count arithmetically:
  `Σ_{n=2..12} (n+1)(n−1) = 650 − 1 − 11 = 638`. `pass_at_k(8, 2, 8)`, `(8, 2, 9)` and `(4, 2, 4)`
  each raise `PassAtKError`, so `[S14]`'s whole `do_not_proceed_if` is live rather than asserted.
  `python -c "from itertools import combinations; from fractions import Fraction; from
  scmd.eval.passk import pass_at_k, pass_at_k_exact; ..."` — the full command is in this audit's
  transcript and reproduces in seconds on any host.
- **All six hand-derived decoding orders reproduce exactly, including τ-b.** Recomputing C, D, ties,
  `T_eff`, AFP, τ-a and τ-b straight from each case's `steps` array in
  `tests/fixtures/decode_orders.json`: every stated pair count matches, and `two_blocks` gives τ-a
  0.600000 against τ-b 0.774597 — the report's 0.6 / 0.7746 to six figures, and its
  `tau.tie_deflation` of −0.174597 exactly. Worth one warning to the next reviewer: τ-b needs the
  full `√((n₀−n₁)(n₀−n₂))` correction. A quick `√((n₀−T)²)` gives 1.0 on `two_blocks` and makes the
  fixture look wrong; the fixture is right and the shortcut is not.
- **Both of S14's literature corrections verify against the archived PDFs, not against the repo's
  own account of them.** `pdftotext -q references/pdf/2107.03374.pdf -` line 164 reads *"we generate
  n ≥ k samples per task (in this paper, we use n = 200 and k ≤ 100)"* and Appendix A reads *"only
  the empirical estimate used by Kulal et al. (2019), and (1) are unbiased. Evaluating pass@k in an
  unbiased way with any number of samples n is important"* — so Codex requires `n ≥ k` and calls the
  `n = k` value unbiased, exactly as `[S14]`'s corrected comment says. `pdftotext -q
  references/pdf/2601.15593.pdf - | grep -ic "forward progress"` returns **0**; AFP is introduced at
  line 20 and defined in **§5.1** as *"Average Finalization Parallelism"*, with Eq. (6)
  `AFP = n / |{t | ∃i s.t. cᵢ = t}|` and Eq. (7) `τ = (C − D)/(n(n−1)/2)` and **no tie handling
  stated** — which is what makes reporting τ-b beside τ-a a recorded choice rather than a default.
  The threshold did not move with the justification, and refusing to move it is right: the variance
  argument is SCMD's own and survives intact.
- **S7c's per-example survival arithmetic reproduces from its own tier rates.** Under the
  `(0.10, 0.25, 0.65)` endpoint at K=64, `0.179433^6.4 · 0.997388^16 · 0.648598^41.6` = **2.42e-13**
  against the fixture's 2.427e-13 (minted), and `0.272648^6.4 · 0.977782^16 · 0.744448^41.6` =
  **7.9e-10** against 7.944e-10 (hypothesis). The ten-orders-of-magnitude claim the whole 2026-08-02
  reorganisation rests on is a correct derivation from measured per-tier rates, not a rhetorical
  figure. The laptop's independent 2,000-target corroboration inside `[S7c]` (agreeing within 0.004
  on every tier, different artifact copy, same pinned rev) is the right shape and is credited.
- **`corpus_v2`'s example count reconciles to the unit through five drop categories.** 160,654
  + 34,839 recovered (no-type-record drops 34,978 → 139) − 1,014 newly over `Ly` (157 → 1,171)
  − 549 newly over `Lt` (1,113 → 1,662) − 1,095 position-filtered + 1 (`K_MAX` 27 → 26) =
  **192,836**, which is the manifest's `n_examples`. The bank join did what GAP-M2-001 said it would
  and the length cost of the longer recovered population is real and accounted. (The *published
  breakdown* is one category short — that is WR-48, and it is a labelling defect, not an arithmetic
  one.)
- **`[S8b]`'s `do_not_proceed_if` is live in all seven clauses, and every one passes.** Sufficiency
  1.0, leakage 0, `names.collision_count` 0, `shard.position_impossible_dep_count` 0 in the artifact;
  `test_paraphrase_py_is_not_written_at_s8b` and `test_the_default_draw_is_unfiltered` both passed at
  `reports/_raw/2026-08-02T201636Z-hyperlolipop.json`, and `ls scmd/data/paraphrase.py` is a
  not-found. The scope discipline the stage was granted on — Track A takes none of Track B's
  decisions — held under a stage that had every incentive to borrow one, and WR-38's
  instrument-naming test is what makes the clause checkable at all.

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

## Summary — tenth edition

**The adopted stack is the best-executed threshold move in this project's history, and it stopped one
step short of its own rule.** Every process property the block promised was delivered: the rule was
written before the code, the code landed inert and *proved* it was inert (341.906 against a pin of
341.916), the flip carried node1's timing of the ported path rather than the monkeypatch's, both
derived calendars were re-derived arithmetically in the same commit instead of being allowed to go
RED because the model got faster, and `schemas.MEASURED` gained a third set of the same four
quantities rather than editing either of the first two. Two independent draws minutes apart agree to
0.23% and 0.12%. Every number this audit re-derived — the two `epochs_per_day`, the two +10% VRAM
caps, the two speedups, the three calendars, the `dev` count — comes out exactly.

**What did not happen is the measuring.** `786dba1` pre-registered six `impl_*` rows. Two are read by
tests and are genuinely gated. `impl_default_off_until_measured` is a process rule and was honoured.
The remaining three are read by nothing, and the two that name a *risk* were not discharged:
`impl_must_pass_s9_invariance` asked for the whole invariance suite under the new path and the
committed rows are byte-identical to the pre-flip report ([WR-64](#wr-64)); `impl_must_pass_s11_resume`
asked for bitwise resume to be re-demonstrated *because fusion changes reduction order*, and the pass
that produces `train.resume_bitwise` builds `build(tier)` on the CPU and has no flag to pass
([WR-65](#wr-65)). Both are the instrument gap the same commit series diagnosed brilliantly for
`throughput()` — *"a measurement pass that cannot express a change can never pin it"* — reappearing
in the two modules nobody thought to check. [WR-63](#wr-63) is the third: `make s9-measure`, the
published re-derivation, is the fourth reader of `[S9]`'s four rows and it did not move either.

**The pattern is worth naming, because it is not carelessness.** Each of these is a *reader of a
threshold that did not move when the threshold moved*, and the commit message itself counts three of
them and fixes all three. What it could not do is enumerate the readers it did not already know
about. The cheap structural answer is the one the project keeps arriving at from different
directions: a row that names a switch should be produced by a pass that can express the switch, and a
`Close by` that can be satisfied by prose will be.

**Two promises the file made to itself are also unkept**, and both were pre-registered, which is what
makes them findings rather than preferences: `[S16]`'s *"the commit that runs them is the commit that
tightens this row"* fired and the row did not move ([WR-66](#wr-66)), and the re-pin propagated to
`CLAUDE.md` but not to the whitepaper, the plan tree's exit criteria, two live `do_not_proceed_if`
strings, or `[S17]`'s per-seed cost argument ([WR-67](#wr-67)) — WR-53's class for the third time,
with the new guard honestly out of reach. [WR-68](#wr-68) is WR-19 recurring one register along.

**Nothing here questions the speedup.** 1.516× and 1.370× are measured through the pass `[S9]` pins
from, at each tier's own micro-batch, and they take R4's pilot pair from 4.77 days to 3.15. The
finding is narrower and it is about evidence: three of the four claims the adoption rule made about
*correctness* have not been taken under the configuration that now ships.

---

## Summary — ninth edition

**The kill gate's precondition has failed, and the project's own instruments had already measured
it.** `[S15]`'s `do_not_proceed_if` fired at 0.9850 — three of two hundred gold proofs do not
verify through the eval path — and S15 handled it exactly as the honesty controls require: RED
report, bar untouched, three failures characterised, *"P8 does not start"* in the commit title, two
of the three recorded as `xfail(strict=True)` with their gap ids so a repair cannot be silent. There
is nothing to criticise in the handling.

**What the audit adds is the identification.** Those three targets are GAP-M4-001's three named
residuals, one for one, including the token `Profinite.NobelingProof.e` that residual (3) quotes;
they are rows of the same 200-target fixture on which S3's oracle is 1.000; and `197/200` is the
figure S7b already measured as `tok.repl_clean_canonical_frac`, committed in the S5 report with
`tol: report-only` and verdict `pass`. So `eval.gold_oracle_pass1` and
`tok.repl_clean_canonical_frac` are one quantity read through two entry points, and the difference
between `pass` and a fired stop clause is which stage put a bar on it (**WR-58**). Two claims in
GAP-M7-001's prose are refuted by files already in the repo — the populations are identical, not
different; and failure 3 is the verifier-conservatism artifact GAP-M4-001 diagnosed, not a corpus
defect. This audit measured the mechanism without Lean: `canonical_text` rewrites the tactic keyword
`induction` into `Finset.induction`, and rewrites `Sigma.desc` into a `CategoryTheory.Sigma.desc`
that exists in the 534,409-name environment and will not parse back inside its own namespace.

**The consequence is better news than a fired stop clause usually is.** P8 is blocked on an M4/M1
pass that `references/SOLUTIONS.md` surveyed a day ago and whose call site (`scmd/lean/deps.py:581`)
still resolves — not on an unknown, and not on the corpus. The exclusion branch GAP-M7-001 offers
would be excluding the three targets that measure the defect.

**Everything else in these 11 commits is the reporting scheme working.** Three stages emitted from
node1 against the gates as written; two came back RED and both REDs are measurements rather than
test failures. S9's structural claim is intact with four orders of margin on the fp64 permutation
bound, its four throughput pins survived the host's memory-controller fault and were re-confirmed to
0.09%, and its one red row is `xfail`-strict with an id. S11 and S12 are green from node1 with
`gpu24` executed — bitwise resume across a process, and an MFU of 0.366032 taken from a real step
after `882f719` caught the denominator being read from the run config instead of the architecture.
**No threshold moved at all**, under a fired stop clause, which is WR-20's rule surviving the case
where holding the bar is expensive.

**WR-52 closed** on its own diagnosis. **WR-57 narrows to S10 and S13.** WR-53 is the one that
should move before anything else: `[S16].epochs_per_day = 111.8 ± 15%` still gates the smoke run
against a measured 41.9, and the plan ordered that re-pin three times before P4 ran. And **WR-59** is
small but worth fixing while it is one line: the `dev` column counts DEVIATION *lines*, so `[S9]`
reads 2 for one block — the second occurrence being the plan sentence that orders the count.

---

## Summary — eighth edition

**Six modules in one night, and the quality is not what the pace would predict.** S9, S10, S11, S12,
S13 and S15 landed inside one working night — M3, M5, M6 and M7's R4 layer, 28,879 inserted lines
over 90 files — and the things that usually go first under that pressure did not. The module
boundaries hold (`scmd.model` never reaches for `scmd.lean`, and its boundary test has a recorded
red-then-green during S11's build). `ScmdConfig.causal` is genuinely the only field the matched AR
arm differs in. The `1/t` objective is checked against a closed form and the sampler against a stub
built to be over-confident on `<pad>` — *"a natural checkpoint does not exhibit the failure, so a
natural fixture would have passed a broken sampler"*, which is the fixture-design argument this
project keeps having to re-make and made correctly here without being asked.

**The gap ledgers are the best artifact in this batch, and one of them is the reason two findings
below are MINOR rather than MAJOR.** `reports/gaps/{S9,S11,S12,S15}.json` carry 22 entries.
GAP-M5-006 does not just report 41.9 epochs/day — it establishes the *unit* first, by showing that
per-micro-batch is the only reading under which §5.4's own published pairs reproduce, then derives
the micro-16 projection from a parameter count rather than a guess, then names the half it cannot
measure. GAP-M5-001 declines to edit `gates.toml` because *"moving a pre-registered threshold after
measuring is the move WR-20 refuses"* and ships `SPEC_STEPS_PER_EPOCH` beside `STEPS_PER_EPOCH_V2`
instead. GAP-M5-007 states that §6's tactic-granular masking **cannot be switched on** — `collate`
ships no spans, so `p_tac > 0` raises and every run trains token-wise, which retires the only
consumer of the 3.40% of the token budget S5 spent on span exactness — and then argues the
mitigation *against its own severity*: *"Both R4 arms are affected identically, so the comparison is
not confounded."* That is a working thread auditing itself harder than this file would have.

**All six findings are one theme: the re-pin propagated to some places and not to others, and no
report can be emitted to catch it.** S9 re-measured §5.4 at `Lp = 80` on node1 and wrote the result
into `[S9.thresholds]` under a DEVIATION block that passes the WR-20 test three ways. The same four
quantities live again in `[S16]` and `[S18]`, at the superseded values, and
`plan/P8-gate/{gates,objective,caveats}.md` order that re-pin **three times** in a document committed
before P4 ran (**WR-53**). `[S16].epochs_per_day = 111.8 ± 15%` against a measured 41.9 is not a
stale document — it is the 20-epoch smoke run, whose entire purpose is to catch a problem before the
multi-day spend, pre-registered to land RED for a reason everyone will already know, which is how a
`do_not_proceed_if` becomes advisory. The whitepaper's §5.4 carries the same gap with a trap in it:
the stale **main** row reads "2.39 days | 41.9 epochs/day", which are now the **pilot's** numbers.

And the instrument that would surface it cannot run. **`make report-S9` is refused before pytest
starts** — no `--gaps` on a stage that has a ledger (**WR-52**) — which is WR-45's shape one layer
down, and the structural test written to close WR-45 checks the recipe's *shape* but not its
*arguments*. Six stages are committed with **zero `SCOREBOARD.md` rows** (**WR-57**), so the
instrument `plan/plan.md` tells an executing agent to read first shows P4 through P7 as not started.
One of the six, S13, is emittable today — both its required measurements are on disk and passing —
and is blocked only by a concurrent session's uncommitted references work turning
`test_refs_library.py` red.

**Three findings are record-level and one of them was measured rather than asserted.** The DEVIATION
block calls `pilot_peak_vram_gb_max = 24.141` *"a bound the card cannot reach"*; under the `/1e9`
convention the row itself uses, node1's card reports **25.281 GB** and the gate is live (**WR-54**) —
the slip is GB against GiB, the decision it sits inside is right, and the risk is that a future
firing reads as an instrument fault. A P4 entry criterion asked for by two plan documents was never
executed and never disclosed as skipped (**WR-55**); this audit ran the half that could bite and
`corpus_v2` has **0 `<unk>` in 21,240,825 tokens**, with `NamePool.build`'s construction-time bound
as the mechanism. And WR-46's guard turns out to read one artifact, so S9's genuinely failing row
(`model.main_bf16_argmax_agree` 0.995469) is named in its ledger by hand rather than by the test
(**WR-56**).

**What was attacked and held.** The Tier G pass's sharpest warning to P4 — *"the encoder must not be
built as a 5,248-token sequence with a boolean mask; check this before model size if the re-pinned
ms/step comes back large"* — was checked first, because the re-pinned ms/step *did* come back large.
It does not land: the encoder is already the `(B·K, Lp)` reshape the note recommends, the mask that
remains is a broadcast key-padding mask rather than the itemized document mask the 5.49–8.00× figure
is scoped to, and measured at SCMD's real cross-attention shape the penalty is **1.42× on the
operator in bf16 and 1.00× on peak memory**. So the 341.9 ms and 21.95 GB are properties of the
geometry, and WR-53's re-pin is the right response to them.

**Nothing here blocks P5's remaining work or the pretraining runs**, and one thing should precede
them: WR-53, because `[S16]` is the checkpoint those runs are supposed to pass through, and re-pinning
it *after* reading the smoke run's numbers is a move this file has spent four editions refusing.

---

## Summary — seventh edition

**The two stages that measured survive checking; the one that could not emit is where every finding
is.** S14 is green and it is the most independently verified stage in the project — its estimator
agrees with an enumeration written from scratch in this audit on 638 triples, its six decoding
orders reproduce by hand including τ-b, and both of the literature corrections it landed with check
out verbatim against the archived PDFs. S7c is probationary by construction, says so in its own gate
block, and its headline derivation reproduces to three significant figures. `corpus_v2` is, as far
as anything outside a report can tell, a good corpus: sufficiency 1.0, zero leakage, the bank join
landed, `Lp` resolved by a rule written before the curve, and 192,836 examples that reconcile to the
unit through five drop categories.

**Then the evidence chain stopped, and was repaired while this was being written.**
`report-S8b` was the only report recipe that ran its measurement passes inside the report target;
those passes exit 1 on a failing row, and make aborted at the assemble line — so a stage the plan
had *already pre-registered as red* produced no report at all (**WR-45**, closed `23c2f70`). The
second red row it hid is now GAP-M2-012 with an instrument behind it and a suite test that would
have caught the omission on the day (**WR-46**, closed `23c2f70`/`a96f2e5`). What remains open is
downstream of the emission that still has to run: `SCOREBOARD.md`, the authority the plan names for
stage state, has no S8b row while `CLAUDE.md` and `plan/plan.md` state ten of its figures as settled
(**WR-47**); §5.2 still describes the superseded geometry (**WR-49**).

**The open decisions are now better posed than when the audit started, and one of them is costed.**
GAP-M2-011's bound is a closed form in `P(|gold| > 8)`, which predicts the measured 0.012705 to
0.000092 and the 3,006 raises to 0.7% — so "derive the bound from the raise rate" is not a research
task but a 90-second query over `deps_v3`, and it yields a gate strictly more informative than
either the unsatisfiable bound or the honest swap. GAP-M2-012's shortfall lands on the tier with the
worst import-closure rate, which costs Track B another 6.39× per example that nothing currently
attributes to it. Both are in the section below, with their commands.

**The discipline that matters most held, and it is worth saying plainly.** `7473e1b` opened
GAP-M2-011 `open-red-at-S8b` *before* the emission, refused to swap the gated row for the
report-only one that would have turned it green, and named the WR-20 precedent while doing it —
twenty-five minutes before the run that would have made the swap tempting. `801981b` diagnosed the
mixture gate's first firing as **ours** (a `--hard-k` default we chose) rather than as a corpus
finding, and derived the fix instead of hand-picking a second number. No threshold has been weakened
since the sixth edition; the only two `do_not_proceed_if` edits in 89 commits *added* instrument
names. This is a project that pre-registers against itself and then loses one run's worth of record
to a Makefile ordering — which is a much better failure than the reverse.

**Nothing here blocks P4.** But P4's entry is where GAP-M2-011 says the K-uniformity gate should be
re-decided, and it is now also where the realised-mixture question lands: the sibling pool supplies
0.1938 of slots against a nominal 0.25, and that is a fact about mathlib's module sizes that the
slot geometry should hear before it is pinned. Both want the S8b report in front of them.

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
