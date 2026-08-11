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
which is why extraction elaborates source in the first place). Bounded and batteries-specific: 179
of 1,933 theorem headers (11.6%), and every other admitted source is mathlib-DOWNSTREAM, so its
closure carries Lean meta by construction. Accepted for the pilot and recorded here rather than
patched around; if a later source hits it at scale, the fix is a dump-less fallback (source-parse
only), not a cleverer snippet.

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

Verified beside it, from the same build: cross-source duplicate `full_name`s among emitted = **0**;
`n_uncodable` unchanged (ms16k covers batteries text outright); mean `|deps|` 2.5955 → 2.623 and
`n_deps_total` +8,396 — the 5,556-name shift, visible end to end.
