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

## 5. `ForMathlib/` staging is universal, not occasional

Carleson self-reports **9.6k of its 35.6k lines** are destined for upstreaming. A lemma proved
downstream AND already upstreamed is two examples, one name, two proofs — near-duplicate
contamination, and worse across the train/test boundary, because `novel_premises` holds out a
theorem citing a premise no training theorem cites and a duplicate defeats exactly that.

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
