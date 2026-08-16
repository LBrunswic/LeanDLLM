# P10 caveats — what will bite you

Every entry names its source and the cost when it was learned.

## 1. A second library is SILENTLY ambient, and that is the whole hazard

`scmd/lean/ambient.py` decided premise-vs-ambient for all 488,820 names with a single string,
`PREMISE_MODULE_PREFIX = "Mathlib."`. Anything else is `A` — free, never occupying one of K=64
slots, **no error and no log line**. A naive multi-library build does not crash; it produces a
corpus whose new theorems have empty `BASE` sets and whose aggregate numbers look entirely
plausible.

**Rule:** the boundary is data on `NameUniverse`/`AmbientTheory`, never a module constant. Asserted
by `test_an_undeclared_library_is_silently_ambient_which_is_why_this_is_a_test`.

## 2. `requiredUpdate = true` is not a build you can reproduce

Reservoir builds each package twice: as committed, and after re-resolving dependencies.
`requiredUpdate = true` means it only succeeded after `lake update` — the named revision is not
self-consistent with its own `lake-manifest.json`, so checking it out reproduces the manifest, not
the build.

**Cost when learned:** the first cohort selection rule took the most recent build and picked
`requiredUpdate` revisions for compfiles, pfr and FLT — all three of which have clean as-committed
builds a few weeks older. **Rule:** prefer as-committed, then most recent within that class. A
staler snapshot is free; a hole in the provenance chain is not.

## 3. Byte counts cannot come from GitHub's `/languages` API

It silently excludes files marked `linguist-generated` in `.gitattributes`, so
`teorth/equational_theories` reports 2.65 MB against 9.94 MB in the raw tree. **Rule:** measure on
a checkout.

## 4. The per-file size bound is necessary and NOT sufficient

`[S19].source_file_bytes_max = 262144` is 3.5× mathlib's largest file (75,441 bytes over all 8,169
[m] node1 2026-08-10) and it excluded **1,445 MB across 448 files** in the first sweep. But
`CBirkbeck/LeanBridge` still passed the rubric with 3,657 theorems and 140 MB of counted bytes —
**38.5 KB per theorem against mathlib's 0.53** — because it splits LMFDB tables into sub-bound
files. What catches it is the staging measurement: 99.7% of its bytes are under `ForMathlib/`.

**Rule:** read `staging_bytes` and bytes-per-theorem beside the oversize count, never instead of it.

## 5. `ForMathlib/` staging is universal, not occasional — and it is DEDUPED, not dropped

Carleson self-reports **9.6k of its 35.6k lines** are destined for upstreaming. A lemma proved
downstream AND already upstreamed is two examples, one name, two proofs — near-duplicate
contamination, and worse across the train/test boundary, because `novel_premises` holds out a
theorem citing a premise no training theorem cites and a duplicate defeats exactly that.

**The first design dropped `ForMathlib/`-shaped subtrees by path, and that is withdrawn
(2026-08-10).** Path-dropping is a cheap proxy for a property `[S21].cross_library_dup_count_max = 0`
already measures directly, and it fails hard on the live data: **`CBirkbeck/LeanBridge` has 3,642
usable proof declarations of which nearly all sit inside its 140.4 MB staging tree**, so dropping by
path discards the proofs in order to avoid the tables — which the per-file size bound has already
removed (420 oversize files). The rule was never in `config/gates.toml`, only in plan prose, so
nothing pre-registered moved.

**Rule:** keep the subtree, let name-and-statement dedup decide, and keep `staging_bytes` reported
so the size of the overlap stays visible before the merge rather than after it.

## 6. A file-level `sorry` grep is noise

It scores 27 of mathlib's own 8,169 files, essentially all docstrings and tactic documentation.
**Rule:** count at the DECLARATION level, over `theorem`/`lemma`, with `sorry` matched as a whole
token — not `sorryAx`, not `my_sorry`.

## 7. Two mathlib revisions are ~5.8 GB of oleans EACH and share no page

The S15 lesson one module along: a verification worker RETAINS every header environment it
elaborates — anonymous memory, shared with nothing — and 16 of them killed a worker at
`anon-rss 8.3 GB`. **Rule:** one workspace at a time. Never extract concurrently across pins.

## 8. The project's own harness was capped at S18

`STAGE`, `STATE_ROW`, `BOARD_ROW` and `STAGE_ID` in `tests/unit/test_plan_tree.py` each carried
their own copy of `S(?:1[0-8]|[0-9])[bc]?`, and `.githooks/commit-msg` a sixth. Adding `[S19]`
reported it as *unclaimed by any phase*, which was true and was not why — no phase row COULD claim
it, because the parser could not read the id. The four test copies are now one `_S`.

## 9. A negative control that was never drawn reads exactly like one that passed

`[S19]`'s stop clause named four repos the rubric MUST reject — `teorth/analysis`,
`google-deepmind/formal-conjectures`, `teorth/equational_theories`, `leanprover-community/con-nf` —
and the first sweep put **none** of them through it. All four fail to build as-committed at
v4.31.x, so none is in the cohort, so none was in the audited 196; `rejected_count = 118` was 118
tooling and micro-repos, and the clause read as satisfied on a control it had not run. That is the
S16 `EvalHarness._draw` lesson one module along: a guard that SKIPS is indistinguishable in the
output from one that succeeded.

**Drawn on 2026-08-10 through the same `audit_tree`, the clause's description of all four is false:**

| repo | rev | theorems | `sorry` | proved |
|---|---|---:|---:|---:|
| `teorth/equational_theories` | `7e276a2d0` | 8,617 | 2 | **8,615** |
| `leanprover-community/con-nf` | `55b939a3a` | 2,844 | **0** | **2,844** |
| `google-deepmind/formal-conjectures` | `e7964ca5f` | 4,085 | 2,699 | **1,386** |
| `teorth/analysis` | `ffa7001c3` | 2,537 | 1,220 | **1,317** |

`con-nf` and `equational_theories` are **complete formalizations** excluded from cohort A by their
PIN (v4.21.0-rc3, v4.29.1) and not by their content — which makes them **cohort-B acquisition
candidates worth 11,459 proved theorems between them**, found by a test built to reject them.
`formal-conjectures`, called *"statements with no proofs at all"*, carries 1,386 proved. And under
the 2026-08-10 scope decision — all proofs are admitted, exercises included — `teorth/analysis`'s
1,317 are content.

**Rule:** a control asserts a property of the INSTRUMENT, not a belief about named inputs. The row
now gated is `control_sorry_frac_spread_min` — four repos spanning 0.000 to 0.661 cannot be produced
by a pass silently returning zeros — with the admitted count reported beside it. Gating at zero
would have reported RED for a property that is not defective, and a false RED costs what a false
green costs.

## 10. The `measure` tier is NOT host-independent, and one test proves it

`tests/unit/test_data_assemble_measure.py::test_the_committed_golden_batch_rebuilds_from_the_shard`
**passes on node1 (Python 3.13.14) and fails on hyperlolipop (Python 3.12)** against the identical
shard — same `corpus_id 9831f3a0501bc66a`, same `array_sha` for every array, verified by comparing
both hosts' manifests. The difference is one distractor slot: golden `1468`, rebuilt `7048` at
`premise[0][1][2]`.

It is **not a regression and not hash-seed noise**. It reproduces at `14be7ed` (before any P10
work), at `bcd8ae9^` (before the S16 pre-flight's `_EligibleView` rewrite, which is therefore
exonerated of the 16.2× optimisation having moved the draw), and at `cadb1d6` — *the commit that
generated the fixture*. It is stable across `PYTHONHASHSEED` 0, 1 and 12345, so nothing is iterating
a set.

**Cost when learned:** S20's report cannot be emitted green from the laptop, because `[S20]`
requires the `measure` tier and `status` is computed — one failing test in a required tier is RED,
and `INCOMPLETE` is not a milder green. **Rule:** emit any report whose `required_tiers` include
`measure` from node1, and treat "the `measure` tier has run green on both hosts" as a claim with a
known exception rather than a property. The mechanism — which of `random.sample`, the pool
construction or a version-dependent ordering moves between 3.12 and 3.13 — is not diagnosed here and
is worth a gap of its own if a second figure ever depends on it.

## 11. The deps re-resolution costs 99 minutes, not a night — the fixture on disk says so

The plan priced corpus_v3's corpus-wide deps re-resolution as "an overnight node1 job".
`deps_v3/SUMMARY.json` records `wall_s = 5954.7` for all 8,169 files at 16 workers. 8,344 files at
8 nice'd workers ≈ 3.4 h. **Rule:** before pricing a pass, read the SUMMARY of the last time it
ran; the number is committed precisely so nobody re-estimates it from fear.

## 12. `AMBIENT_VERSION` is load-bearing and can never flip

`AMBIENT_V1` is **constructed from the constant** (`ambient.py`), and its digest `0d7206a64be4000c`
is frozen by test and baked into every S15 oracle figure and both of R4's completed arms. Setting
the constant to 2 would silently rewrite what `AMBIENT_V1` *is* while every consumer kept its name.
`[S21].ambient_version = 2` is satisfied through `corpus_id`'s input instead:
`ambient_version_of(premise_prefixes)` — 1 exactly for `("Mathlib.",)`, 2 for any widening — with
the constant and `schemas_golden.json` untouched. **Rule:** a frozen artifact's version constant is
part of the artifact; new versions are computed at the call site, never edited into the constant.

Verified beside it: the flip cannot reach eval even by misuse. `scmd/eval/` and `verify.py` read
the frozen `AMBIENT_V1`; the only production reader of `cfg.lean.premise_prefixes` is
`cmd_resolve_deps` (`scmd/lean/cli.py:851`). And the flip itself is an **opt-in file** —
`config/hosts/node1-v3.toml` via `--host`/`SCMD_HOST` — so `node1.toml` stays byte-identical and
every run that does not name it, R4's live verdict queue included, sees the world it always saw.

## 13. The workspace's revision is not the cohort's, and the corpus pins what it extracts

Reservoir audited `leanprover-community/batteries` at `9647daaa8c`; the frozen workspace holds
**`fa08db58`** — whatever mathlib v4.31.0's own manifest resolved. The `[[lean.sources]]` entry
pins the workspace rev, `verify_pins` checks against it, and the tree was re-audited lexically at
that rev: **1,928 usable theorems in 256 files** (cohort said 1,922 — the drift is one release of
batteries). **Rule:** for a source already inside a lake workspace, the manifest's rev is the pin
and the audit is re-run at it — free, no fetch, now that `audit_tree`'s skip guard is relative to
the audited root (it was absolute, so any tree under `.lake/packages/` audited as zero files with
`ok: true`; fixed and pinned 2026-08-10).

## 14. `BatteriesRecycling` stays ambient, on purpose

The batteries package ships a second module tree — the deprecation holding pen, 1,514 names in the
env table. `subdir = "Batteries"` excludes it from enumeration (its shims are not targets worth
learning) and `premise_prefixes = ["Batteries."]` leaves its names in `A` — a deprecation alias is
ambient the way `Init` is. Cohort A also needs **no new env-names dump**: one workspace is one
`import Mathlib` environment is one table, and `env_names_v1.tsv` already carries 5,556
`Batteries.*` rows. Per-source tables are a cohort-B (own-pin) concern.

## 15. A dump that runs in the file's own environment may assume nothing beyond core Lean

`DumpModuleDecls.lean` projected `ci.isThm` — a MATHLIB helper (`Mathlib/Lean/Expr/Basic.lean`),
reachable from every mathlib file and from no batteries file. **All 175 batteries files failed
their decl dump at once** while the run's aggregate measurement rows all read PASS (8,344 files
extracted, headers ≥ bar, spans 0) — one source silently contributing zero usable blocks inside a
green summary. The fix inlines mathlib's own definition (`match ci with | .thmInfo _ => true`),
behaviour-identical for every existing record; `DumpEnvNames.lean` carried the same helper latently
(it runs after `import Mathlib`) and was fixed in the same motion.

**Rule:** after extracting a new source, read the per-source `ok` count from the records, never the
aggregate summary — a source-shaped hole hides inside corpus-shaped totals. Second rule: any Lean
snippet the harness injects must elaborate against core alone, because it runs in whatever
environment the extracted file happens to have.

**And "core alone" has a floor the harness cannot go below.** After the fix, 101 of 175 extract and
the remaining 74 fail on `Unknown identifier CoreM`: files whose import closure carries no Lean
metaprogramming API at all cannot elaborate ANY dump snippet — `ppExpr` needs `MetaM`, ranges need
`CoreM`, and imports cannot be added mid-environment (declaration ranges do not survive oleans,
which is why extraction elaborates source in the first place). Bounded for batteries at 179
of 1,933 theorem headers (11.6%). Accepted for the pilot and recorded here rather than
patched around; if a later source hits it at scale, the fix is a dump-less fallback (source-parse
only), not a cleverer snippet.

**THE "EVERY OTHER ADMITTED SOURCE IS MATHLIB-DOWNSTREAM" CLAIM IS WITHDRAWN AS UNVERIFIED
(2026-08-11).** This paragraph used to argue the floor away with it — *"so its closure carries Lean
meta by construction"* — and nobody had checked. Reading the audited declaration mixes, several
admitted sources look mathlib-INDEPENDENT and therefore at the same risk: `digama0/lean4lean`
(1,572 usable, kernel work over core), `leanprover-community/auto` (1,099), `Verilean/sparkle`
(2,094), `bergmannjg/Regex` (355), `AfonsoBitoque/LeanServer` (912), `leanprover/verso-manual` (254),
`datokrat/Iterator` (157) — **~6,700 usable declarations at CoreM-floor risk**, against the 179
headers this caveat was written about. The claim was load-bearing (it is why the fallback was not
built) and it was an assertion.

**Rule:** before the sweep, grep each admitted repo's `lake-manifest.json` for a mathlib require and
record which sources are downstream, which are dependencies, and which are neither. It is one grep
per repo and it decides whether step 6 of `objective.md`'s entry criteria is worth +122 examples or
much more. GAP-M1-008 already names the observable — the per-source `ok` count at S21d — but a
number read during the sweep is a number read too late to plan around.

## 16. `deps_v4` is a reserved name, and the boundary widening must not squat it

GAP-RUNS-009's repair (option d, decided 2026-08-07) designates `deps_v4` for the
**population** widening (`--population elaborator`), pre-registers its control — every declaration
in `deps_v3` keeps an IDENTICAL dep set, additions only — **and its Phase 2 is currently REFUSED by
a fired pre-flight rule** (elaborator-population gold oracle < 1.000; the escalation is the
maintainer's, coupled to GAP-M1-006). The S21c **boundary** widening changes dep sets *on purpose*
(every theorem citing a batteries lemma gains deps), so it would violate that artifact's own control
by design. Two orthogonal widenings, two artifacts, two controls:

| widening | artifact | control | state |
|---|---|---|---|
| population (`elaborator`) | `deps_v4` | per-decl dep sets identical to `deps_v3`, additive only | REFUSED, maintainer's |
| boundary (`Batteries.` premise) | **`deps_v3b`** | per-decl `deps ⊇ deps_v3`, delta exclusively `Batteries.*` | S21c, this round |

**Rule:** before naming an artifact, grep the gap ledgers for the name — a pre-registered plan may
already own it, controls attached. The S21e freeze reconciles the two (both widenings in one pass)
only after the maintainer decides GAP-RUNS-009's escalation.

## 17. Admitting a library as premises makes its MISSING types mathlib's problem

corpus_v3_pilot emits **192,272 examples — 564 fewer than corpus_v2 — while adding 1,196 batteries
rows.** The arithmetic: −1,760 mathlib rows, of which the dominant term is
`n_unrenderable_premise` 139 → **2,142**. Mechanism: the widened boundary turned ~4,286
Batteries-declared names into premises; a mathlib block citing one must render that premise's TYPE
into a `BASE` slot, and for names declared in the 74 CoreM-floor files there is no record and no
bank entry — so the block is dropped whole, which is why `sufficiency_frac` still reads 1.0 (§6's
rule: an example whose deps cannot all be presented is not emitted at all). The resolver-drift dep
`congr_arg` costs rows the same way (`no type record for 'congr_arg'`, visible in `drop_examples`).

**The repair is already invented and is S21e work, not a new mechanism:** GAP-M2-001's bank join —
one `import Mathlib` REPL pass rendering the missing names' types defeq-verified (S7b's
`render_premise`), joined where S2 records are absent. The affected universe is small (hundreds of
names, not 9,328). **Rule:** when a boundary widens, the premise-rendering coverage must widen with
it, or the cost lands as silently smaller yield from OTHER sources' rows.

**AND THE COST DOES NOT RECUR PER SOURCE — this is the correction that reframes the phase
(2026-08-11).** The −1,760 happened because a MATHLIB block can cite a Batteries name, and it can do
that only because batteries is one of mathlib's own dependencies. Of the 77 admitted non-mathlib
sources, **exactly two are mathlib dependencies**: `leanprover-community/batteries` and
`leanprover-community/aesop` (303 usable theorems). Every other admitted source is *downstream* of
mathlib and is **never cited by a mathlib block**, so it cannot take mathlib rows away. The
cross-contamination term recurs **once more, smaller** — for aesop — and then stops.

What DOES scale with source count is the *within-source* version: a source's own blocks citing its
own unrecorded names. In the pilot that term is ~243 blocks (2,003 unrenderable drops minus the
1,760 mathlib rows — arithmetic, not a committed measurement; only the aggregate 2,142 is in the
ledger). **So the pilot is the WORST CASE, not a rate**, and reading it as a per-source tax
under-predicts corpus_v3 as badly as reading +68.9% literally over-predicts it. The bank join
(step 1 of `objective.md`'s entry criteria) is still mandatory and still must run inside the sweep
pass — it is ~4,042 in-scope Batteries names at 0.027 s each, about two minutes at 20 workers, for
the best examples-per-unit-of-work ratio in the whole ledger by two orders of magnitude.

Verified beside it, from the same build: cross-source duplicate `full_name`s among emitted = **0**;
`n_uncodable` unchanged (ms16k covers batteries text outright); mean `|deps|` 2.5955 → 2.623 and
`n_deps_total` +8,396 — the 5,556-name shift, visible end to end.

## 18. A source's name table can be silently PARTIAL, and the loss is a dropped dependency

`_lib_modules` returned `[Sub]` whenever `<Sub>.lean` existed beside the `<Sub>/` tree, on lake's
convention that a root file imports its library. Most root files do not: `LeanBridge.lean` is
literally `import LeanBridge.Example`, and `BET.lean` imports 3 of its 16 modules and comments out
12. The dumped table then held only that one file's transitive closure. Over the 46 tables the
2026-08-13/14 sweep wrote, **12,985 of 55,431 declarations (23.4%) belong to modules absent from
their own source's table**, leanbridge at 11,606/11,606 = 100%.

Nothing downstream could have caught it, and that is the part worth keeping. `resolve()`
(`scmd/lean/deps.py:487`) answers `None` for a token absent from the universe, so the citation
becomes a LOST dependency rather than an ambient one — it leaves `deps.jsonl` with nothing raised.
**A table is never WRONG about what it contains.**

**Rule:** a table's module set is checked against the source's own `.lean` tree, never assumed from
a root file. Fixed at `27e5efb`; every table written before it is DISCARDED, which is why v3c is
kept unmodified as evidence and no corpus_v3 artifact may be built from a v3c table.

## 19. An unresolvable import reports SUCCESS, and the probe that catches it can be defeated

Lean's `processHeader` answers an import it cannot resolve with a near-empty fallback environment
plus a diagnostic in the header's own `messages`; the pinned REPL (`0cc6026`) threads that value
into `Command.mkState` and never copies it into the reply. When the whole command is import lines
there are no later messages, so the caller sees `ok=True`, `errors=[]` and a real environment id for
an environment that does not contain `Nat`. `9bcd8b6` added the probe that catches it: `#check Nat`
against the established environment.

**Then `b6626e8` defeated that probe with its own fix.** Dropping `import Mathlib` took `CoreM` with
it (caveat 20), so `import Lean` is now prepended to every source's header unconditionally — and
`Nat` is in `import Lean`'s closure. The probe now answers *"core is here"* for an environment in
which none of the source resolved. Measured 2026-08-15, both re-run after that fix: `leanbridge`
returned `rc 0` in 18.49 s with a table of exactly 153,759 rows — `Lean` 67,188 + `Init` 47,433 +
`Std` 39,138 and nothing else — holding ZERO `LeanBridge.*` and ZERO `Mathlib.*`, against 2,205
`.lean` files; `flttest` returned 539,943 rows with `Mathlib` and `FLT` and ZERO `FLTTest.*`. The
sweep recorded both `done`.

**Rule:** a sentinel must live in the thing under test. Probing for a name the HARNESS imports tests
the harness. `env-names` now refuses a source whose table holds no row from its own module tree
(`own_modules_in_table`) and moves the refused table to `.rejected` so no later phase reads it;
the sweep re-derives the same count from the artifact, so a table written before the check existed
cannot resume as settled. GAP-M1-009.

## 20. The dump snippet has its own dependencies — caveat 15, a second time

Caveat 15's rule is *"any Lean snippet the harness injects must elaborate against core alone,
because it runs in whatever environment the extracted file happens to have."* It fired again, from
the other direction. `DumpEnvNames.lean:59` is `#eval show CoreM Unit from do`, and `CoreM` is not
core — it lives in the toolchain's `Lean` library, which mathlib had been importing transitively.
Dropping `import Mathlib` (caveat 18's fix) therefore took `CoreM` with it, and **9 of 79 sources**
died at `DumpEnvNames.lean:59:11` with `Unknown identifier 'CoreM'` — coinductive, existentialrules,
ffi, foam, heaplang, itree, leanbridge, possiblyinfinitetrees, ssg — every one a library that does
not itself import `Lean`.

**Rule:** the snippet imports what the SNIPPET needs, independently of what the source imports, and
the two import lists are written as two things. Recurrence rather than a new fact is the point: the
first instance was read as "assume nothing beyond core", which is unachievable for a snippet needing
`CoreM`. The achievable form is "declare your own dependency", and `import Lean` is a toolchain
module present in every workspace at the REPL's own version, so it cannot collide the way `Mathlib`
did.

## 21. Admission is per-REPO; sources are per-LIB; and a structural criterion cannot see emptiness

`config/sources/v4.31-acquired.json` holds **78 repo** records, each with one `audited_usable`
declaration count. The 79 `[[lean.sources]]` are those repos' **libs** expanded — and **14 repos
contribute more than one**. Every lib inherits its repo's count: `ImperialCollegeLondon/FLT` reads
`audited_usable: 1052` for both `FLT` and `FLTTest`. The lib names say what the population is —
`AlgoleanTests`, `CslibTests`, `FLTTest`, `LatticeCryptoTest`, `PrimeCertTest`, `VCVioTest`,
`Tutorial`, `LMLTutorial`, `Dashboard`, `Utils`.

The freeze dropped 5 of them (`palamedestest`, `polyfuntest`, `lentiltest`, `inprogress`,
`hashsigtest`) on a **structural** criterion, stated in its own commit: *"algoleantests stays, it has
a module root and so does not meet the rootless criterion."* Having a module root says nothing about
having declarations. **`FLTTest` has a module root and ZERO declarations** — 8 lines over two files,
`import FLTTest.MathlibCompatibility` and then a comment plus `import Mathlib` / `import FLT`. It is
a CI compatibility target, it passed the freeze, and it is the extract phase's `zero_yield`.

**Rule:** a per-lib source needs a per-lib measurement. Where the rubric measures the repo, record
the inheritance explicitly, and prefer a predicate over the lib's own content to one over its
directory shape. `config/sources/v3-exclusions.json` is where a lib that cannot contribute is named,
with a reason from a fixed vocabulary — because the only alternative is a source vanishing from a
green corpus.

## 22. Three code fixes inside a running fleet, because no single source was smoke-tested first

`env-names` was re-run across all 79 sources before any *non-mathlib* source had been taken end to
end. The sweep then paid for three defects in sequence — caveat 18 at `9bcd8b6`+`27e5efb`, caveat 20
at `b6626e8`, caveat 19 found afterwards by audit rather than by the run — across **two sweep runs**,
v3c spanning 8.89 h and v3d 16.30 h, with 24.27 h of commit time between the first fix and the third.
Each fix invalidated the tables written before it.

**Rule:** run one source of EACH CLASS end to end before committing the fleet — here that would have
been one mathlib-downstream source, one mathlib-free source, and one whose lakefile leaves its lib
out of `defaultTargets`. The classes are cheap to enumerate from the config and were not.

**And a second rule the same run earned:** a long sweep's own record is mutable state. Quoting
"14 of 79" from it, as `9bcd8b6`'s message did, produces a number that was true for one minute — it
read 10 at 08:07Z and 8 at 08:20Z the same morning (WR-101). Quote a sweep figure with the timestamp
it was read at, or do not quote it.

## 23. A repair applied to one of two identical snippets, and the phase where it was NOT applied

`b6626e8` gave `DumpEnvNames.lean` its own `import Lean` and caveat 20 was written as though the
`CoreM` problem were closed. It was closed for `env-names`. **There are two dump snippets**, and the
other one — `DumpModuleDecls.lean`, sent by `scmd.lean.extract` into the environment `run_file`
produced — opens `#eval show CoreM Unit from do` for exactly the same reason and was not touched. It
could not be: that pass *receives* an environment and cannot add an import to one, which is why the
repair had to be a second snippet against a second environment rather than a second import.

The cost was already on disk when caveat 20 was written: **235 of v3d's 11,478 extract records
contributed zero declarations** — batteries 59 of 175, existentialrules 51 of 51, foam 38 of 38,
game 29 of 414, and one mathlib module. GAP-M1-010 carries the measurement.

Two things make this worth a caveat rather than a ledger line alone.

**It is per-MODULE, not per-source, so no per-source check could see it.** mathlib and batteries both
contain affected modules, and both are sources whose aggregate looks healthy. The sweep, the
per-source status and `headers_parsed_frac 0.9818` were all consistent with a clean run.

**And the fix that landed for the sibling phase actively hid it.** Caveat 20 names nine sources that
died at `DumpEnvNames.lean:59:11`; six of those nine are in the 235, and once `b6626e8` made their
*name tables* correct, the natural reading was that the `CoreM` family was done. A repair is scoped
to a call site, not to a cause.

**Rule:** when a fix is written for a shared cause, grep for the cause rather than the file — here
`grep -rn CoreM scmd/lean/lean_src/` returns both snippets and would have cost one minute. And state
the scope in the caveat: caveat 20 should have read *"the env-names dump snippet"*, not *"the dump
snippet"*, and this one says so rather than editing it.

## 24. A global RANK is not a global DATE, and one of them stops measuring at 79 sources

`temporal_split_multi` held out the newest 1/20 of the **pooled** file list. That is the same thing
as a cut date only while the sources' histories overlap, and at 79 they do not. Measured 2026-08-15:
mathlib's pin has newest file `2026-06-13T14:25:04Z`, **2,109 non-mathlib files are newer**, and the
holdout is 1,672 — so **mathlib held out ZERO of its 9,719 dated files**, and `linglib` took 684 of
the 1,672 (41%). The split would have stopped measuring *"can it prove things written later"* and
started measuring *"can it prove things written elsewhere, in another library's notation."* Worse,
`[S21].eval_source_pin` scores on mathlib `fabf563a`, so a temporal holdout with no mathlib file in
it has **no scorable target at all**.

The function's own docstring argued for the global cut on the grounds that *"recency is comparable
across repositories"*. That is right, and it is an argument for a shared **date** — the pooled rank
was standing in for one, and the substitution is invisible until the histories separate.

**Nothing could have caught it, and that is the part to carry forward.** `assert_no_leakage` passes.
The holdout is still ~5% of files. `shard.temporal_test_frac` is report-only by pre-registration.
The `basis` string that would have shown it is free text nothing parses. And `temporal_split_multi`
**had no test at all** — the sibling `temporal_split` had four.

**Rule:** a split rule stated as a FRACTION OF A POOL changes meaning when the pool changes
composition, and a multi-source corpus changes the pool by construction. When a rule is generalised
from one source to many, re-derive what it selects — do not check only that it still selects the
right *number*. Every quantity that would have flagged this was a count, and every count was fine.

**And a second, cheaper rule:** `basis` was designed to carry exactly the fact that was missing. It
now reports how much of the anchor was actually held, because a free-text field nobody parses is
still read by people — but only if the number is in it.

## 25. A quarter of the entire gain is one linguistics library nobody has looked inside

*(Written 2026-08-11 as caveat 18 in the laptop's working tree; renumbered at the 2026-08-16 reconciliation because node1's lineage had written 18–24 meanwhile. `linglib`'s later history — the empty-environment `env-names` failure, `temporal_anchor` — is in caveats 19–24.)*

`hawkrobe/linglib` is **32,472 usable proof declarations — 25.4% of the whole 127,798-declaration
non-mathlib pool**, and it is the second-largest admitted source after mathlib itself. Both size
projections in `objective.md` live or die on it, and until this entry no document in the tree
mentioned it.

Its shape is unlike every other admitted source [m], `config/sources/v4.31-audit.json`: **31,782
theorems and only 728 lemmas across 2,951 files, alongside 27,028 `def`s**, and its largest file is
`Linglib/Data/WALS/Languages.lean` at **289,190 bytes** — a WALS language-typology data table, over
the 262,144-byte bound and therefore already excluded from the count. That is caveat 4's data-dump
shape wearing a theorem-shaped mask, and the hypothesis it raises is specific: if those 31,782
theorems are per-language boilerplate generated over a typology table, they are near-duplicates of
each other and admitting them inflates the corpus with rows that teach one fact.

**THE GATE THAT LOOKS LIKE IT WOULD CATCH THIS DOES NOT.** `near_dup_frac_max = 0.005` measures
normalised-statement Jaccard **across the train/test split** — it is a contamination check, not a
redundancy check. Per-language boilerplate is uniformly distributed across any split, so it passes
the gate at any duplication rate whatsoever. Nothing currently in the pipeline measures
*within-source* redundancy.

**The pre-flight, and its rule, fixed here before it runs.** Extract linglib ALONE and first, ahead
of the 77-source sweep (step 2 of `objective.md`'s entry criteria), and measure two things: its
realised examples per usable declaration, against batteries' 0.6236 and mathlib's 0.9651; and its
**within-source** near-duplicate rate, computed with `near_duplicate_pairs`
(`scmd/data/splits.py`) over a partition of its own statements rather than over a train/test split.

**Rule, pre-registered:** if within-source near-dup exceeds `near_dup_frac_max` by more than an
order of magnitude (> 0.05), linglib is admitted **report-only** and excluded from the frozen shard,
and the report states the re-baselined projection — 95,326 non-mathlib declarations, so +59k at the
batteries rate to +92k at the mathlib ceiling, i.e. the yield ladder's first rung is still clearable
without it but the second is not. Written down now, while the answer is unknown, for the same reason
`yield_ladder` is: a rule chosen after seeing the number is not a rule, and this is a source large
enough that the temptation would be real.

**Not a suspicion of the maintainers and not a defect in the rubric.** `[S19]`'s admission rule is
`usable = proof_decls − sorry_proof_decls` and linglib passes it honestly. The rubric was
pre-registered to be blind to content, deliberately; this entry is the content check the rubric was
never meant to do, applied once, to the one source big enough for it to matter.

## 26. Reservoir is a registry, not a census — the web sweep behind S21d's widened backlog

*(Written 2026-08-11 as caveat 19; renumbered at the 2026-08-16 reconciliation.)*

**Found 2026-08-11, executing the maintainer's instruction to dispatch agents and find new Lean
libraries online.** Every discovery figure this project had ever recorded came from one channel:
Reservoir index membership. GitHub's own language index sees **28,078** repos reporting Lean as
primary language, **6,215** of them at `size >= 64 KB` — the recall-safe floor for the
100-usable-decl rubric — against Reservoir's 796 packages. The sweep that closed the gap is
`tools/corpus/github_discovery.py` plus four parallel web agents (community indexes, academic
artifacts, non-GitHub forges, teaching/named projects), and its artifact set is
`config/sources/web-2026-08-11-{candidates,audit,admitted}.json`. Five things it found that the
next discovery pass must not rediscover:

- **The famous projects are almost all REGISTERED — just not v4.31-buildable.** Every recall
  anchor checked (PNT+, Carleson, FLT, PFR, physlib, cslib, compfiles, SciLean, con-nf,
  equational_theories, DeGiorgi, the Millennium-Prize repo…) is a Reservoir member; what keeps
  them out of corpus_v3 is the PIN, not discovery. The web sweep's real value is the long tail —
  **5,985 candidates outside Reservoir** (300 already at v4.31, 3,681 at other Lean-4 pins) —
  plus the class Reservoir and `language:Lean` both structurally miss: Lean inside a repo whose
  primary language is something else. `cedar-policy/cedar-spec` (Lean spec in a Rust monorepo)
  and `hrmacbeth/math2001` (GitHub labels it HTML) are the pinned test anchors for that class.
- **The biggest "new sources" by declaration count are mathlib COPIES.** Fresh re-uploads of
  mathlib4 under other owners (`Axiomatic-AI/mathlib4`, `banr1/forked-mathlib4-26-0`, …) carry
  ~188k "usable" declarations each and are invisible to GitHub's fork filter because they were
  pushed, not forked. `audit_tree` now counts files under a top-level `Mathlib/`, `Batteries/` or
  `Std/` directory (`vendored_lib_files`), and the admit pass CLASSIFIES rows with a >0.5 shadow
  fraction rather than headline-ing them — the pre-registered admission rule itself did not move.
- **The code-search channel is honestly truncated and says so.** `filename:lean-toolchain`
  reports 14,016 hits and the API serves 1,000; the artifact records `truncated: true` with both
  numbers. The `size >= 64 KB` floor on the language channel is the other named cap.
- **Off-GitHub Lean 4 is real but small: ~50 non-mirror originals across all forges.** Codeberg
  is the only forge with reliable language-tagged search; GitLab.com's search API lost both its
  authenticated-scope and language filters (name-substring matching only, drowning in
  "lean manufacturing"); Bitbucket and Gitee have essentially nothing original; institutional
  GitLabs contribute one CNRS teaching cluster (plmlab.math.cnrs.fr). Sizeable finds are
  single-author and under ~1 MB. The 55 forge rows are `pin_class = "unclassified_host"`.
- **A paper lead is a pointer, not a candidate.** 33 academic rows name a formalization whose
  repo URL exists only inside a PDF or Zenodo/DROPS archive; they are recorded as
  `pin_class = "paper_pointer"` with their evidence URLs and never fed to a git fetch. Mining
  them — and the two repo-enumeration datasets the academic agent surfaced (LEAN-GitHub,
  SorryDB) — is future discovery work, named here so it is not lost.

**Naming: this is S21d's pre-step, not a stage.** `[S22]`–`[S24]` were claimed by the 2026-08-11
executive decision (v3 pilot, M9, policy finetuning) while this sweep was being planned under the
working name S22; the collision was caught before anything landed. The discovery owes no gate rows
— its figures are report-only until S21d's report cites them — so it takes no stage number at all.

**What the backlog consumer must know.** The S21d acquisition order remains
`v4.31-admitted.json`'s (the Reservoir cohort, 78 sources); the web sweep APPENDS its
`pin_class = "pin_v431"` admitted rows (mathlib-shadow rows excluded) in the same
usable-descending order. The `other_pin` admitted pool is the first real SIZING of cohort B — but
it is web-only: Reservoir members at non-v4.31 pins (PNT+, Carleson, FLT, …) have no audit rows
yet, so the cohort-B total is a floor until a Reservoir-members-at-other-pins audit runs. That
audit is enumerable from the committed index clone and costs one `source_audit.py --cohort` run
per pin window.

**The audit's final figures (2026-08-11, hyperlolipop, 4,036 repos at 12 workers, 1 failure — a
website lead misrouted by a `.git`-substring test that also matched `.github.io`, since fixed).**
**2,131 admitted / 1,905 rejected** by the unchanged `[S19]` rubric; 34 mathlib-shadow rows
carrying 4,540,286 declarations excluded from every headline counter. Clean admitted:
**187 sources at v4.31 (494,499 usable proof decls)**, **1,902 at other pins (4,268,925)**, 8 on
other forges (9,018). **Quote the median, never the sum**: median 382 usable decls, p90 ≈ 3,025 —
the sum is dominated by a head the top-level-dir instrument cannot see (restructured mathlib
copies like `zpconn/cuboctahedron` at 188,735; aggregations like `leanprover/downstream-lean4`;
mathlib exploded by a splitting tool, 312,464; generated certificate dumps at 100,000 decls in
203 files). Deciding which head rows are real is CONTENT-level work — the same within-source
near-dup pre-flight the linglib rule (§25) pre-registered, applied per-repo at S21d extraction
time — not another discovery-time heuristic. The backlog is ordered so the question only ever
needs answering for the row currently at the top.
