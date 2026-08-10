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
