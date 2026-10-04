# P16 gates — what must be pre-registered, and what stops the phase

`config/gates.toml` is the authority. This document is the *specification* the `[S40]`…`[S43]`
blocks are written from, and it exists so that the blocks are written **before** anything is
measured.

**Stage and phase numbers, corrected 2026-09-11 at the refold.** This phase was drafted as P13 /
S25-S28 against a tree at `3616c91`, and on the live trunk all six are taken: `plan/P13-masking/`
and `plan/P14-tuning/` exist, `config/gates.toml` carries `[S25]`...`[S28]` and reaches `[S34]`, and
S35-S39 are consumed by run-phase commits. The phase is **P16** (P15 is claimed by the `p15/round`
and `p15/canvas-ladder` branches) on stages **S40-S43**, with P17's pilot at **S44**. Two regexes
capped the stage at 39 by construction and both are widened in the same commit as this line:
`.githooks/commit-msg`'s subject check, and `_S` in `tests/unit/test_plan_tree.py` — which would
otherwise have read `S40` as `S4`, a stage P2 already claims, and failed on the collision rather
than on the cap.

**First action of the phase is to land the four blocks, empty of results.** WR-79's shape — a
`required_measurement` held up by prose with no producer — is the failure this phase is most exposed
to, because four of its measurements describe instruments that do not exist yet.

## `[S40]` — the second toolchain, landed INERT

`required_tiers = ["unit", "cpu"]`. The whole stage is a negative claim: adding a v4.33.1 world
changes nothing about the v4.31 one.

| row | asserts |
|---|---|
| `toolchain.v5_repl_builds` | a REPL binary exists at v4.33.1 and answers a trivial command |
| `toolchain.v5_mathlib_oleans` | every mathlib module at `db584cd6` has an olean (the v4.31 analogue is 8,176) |
| `toolchain.v2_corpus_id_unmoved` | `9831f3a0501bc66a` |
| `toolchain.v3_corpus_id_unmoved` | `cf260241367513e2` |
| `toolchain.ambient_v1_digest` | `0d7206a64be4000c` |
| `toolchain.node1_toml_unmoved` | `config/hosts/node1.toml` byte-identical |
| `toolchain.verify_exit` | `tools/scoreboard.py verify` EXIT=0 |

**Four of these seven were already satisfied on 2026-09-11, before the block existed**, and the
block is written to be measured again by its own producer rather than to inherit them:
`toolchain.v5_repl_builds` (a REPL at v4.33.1 answers a command and imports Mathlib + `P2M.Util`),
`toolchain.v5_mathlib_oleans` (**8,322**, against v4.31's 8,176), and the inert half — `make doctor`
reports the v4.31 world untouched (repl `0cc6026`, 8,176 oleans, `fabf563a`) and the 68
corpus-identity and ambient-digest unit tests pass, which is `v2_corpus_id_unmoved`,
`v3_corpus_id_unmoved` and `ambient_v1_digest` by a different instrument. Evidence:
`doc/corpus-v5-preflight-2026-09-11.md`, `doc/corpus-v5-buildcost-2026-09-11.md`.

**One row acquires a caveat the draft could not know.** `toolchain.v5_repl_builds` cannot be
satisfied by an unmodified upstream pin: the REPL repo has **no v4.33.1 commit** — it goes v4.33.0
(`bbeedf3`) to v4.34.0-rc1 — so the v4.33.1 REPL is `bbeedf3` with its `lean-toolchain` bumped one
line. The row must record the local modification, not just the commit, or `repl_commit` names a
tree that does not reproduce the binary.

**`do_not_proceed_if`:** any of the four unmoved rows moves. A second toolchain that perturbs the
first is not a second toolchain, it is a re-pin — and a re-pin is a decision this phase did not take
(objective §"The two decisions", fork 1).

## `[S41]` — FLT built, audited, and its subtractive ambient measured

| row | asserts |
|---|---|
| `flt.modules_built` | count; the announcement's 60,475 is the external claim, ours is the measurement |
| `flt.build_wall_s`, `flt.build_peak_rss_gb`, `flt.build_workers` | the §5 subset measurement, then the full build |
| `flt.emitted_sorry_count_max = 0` | inherited from `[S21]`, unchanged, and the row FLT should trivially pass |
| `flt.subtractive_modules` | modules carrying `attribute [-simp]` / `[-instance]` — **report-only at first sight**, gated once its distribution is known |
| `flt.p2m_prefix_parse_frac` | per-source dump success; **per-source, not global** (caveats §2) |
| `flt.sol_targets` | the `P2M/Sol/` count — **29,511, measured** (this row read "expect 29,513" in the draft, which is `P2M`'s FILE count including `Util.lean` and `Derive/`; three documents carried it) |
| `flt.local_lemma_count` | the ≈533k helpers, measured |

**Pre-register as a RULE with an arbiter, before counting** (caveats §4): whether a local/private
helper enters the premise universe. Write the rule and its fallback branch in the block; do not
choose after seeing which branch gives the bigger corpus. That is the move WR-20 refuses.

**`do_not_proceed_if`:** `flt.p2m_prefix_parse_frac` is high **globally** while any single
`lean_lib` target is at zero — the S21c batteries failure exactly (all 175 dumps failed inside a
green summary). And: the §5 subset build was not run, i.e. `flt.build_wall_s` has only a full-build
value and no subset value beside it, which means the phase entered a multi-day pass by estimate.

**The second limb is DISCHARGED and the clause keeps it anyway.** The §5 entry criterion ran on
2026-09-11 before any full target was started: mathlib `db584cd6` from source at v4.33.1 in
**1,847 s** (8,322 oleans, 0 errors), then `Definitions` alone — 1,450 modules — in **1,691 s**,
0 errors. The clause stays written because it is the rule, and a discharged rule that is deleted
cannot fire for the next target.

**`flt.build_peak_rss_gb` has a named instrument, because the obvious one is wrong by 5x.**
Summing per-process RSS over the `lean` fleet reported **215.0 GB on a 93 GB machine**: mathlib's
oleans are mmapped and SHARED, so every worker's RSS counts the same physical pages. That is
CLAUDE.md's S15 operational fact ("marginal Pss 0.87 GB") in a new place. The row is measured from
the machine's own used memory — **41 GB of 93** for both phases — and a sum-of-RSS figure is
refused, not converted.

**`flt.build_workers` is not a free parameter.** Lake 5 has no `-j`/`--jobs` flag at all; both
spellings fail with `unknown option` and neither appears in `--help`. Concurrency is `nproc` = 32
unless a `taskset` wrapper is introduced, so the row records 32 and the verification pool's
8-worker rule does not transfer here in either direction.

## `[S42]` — extraction

Inherits `[S21]`'s dep rows, re-measured on the v5 population, plus:

| row | asserts |
|---|---|
| `extract.resolver_vs_imports_agree_frac` | the control of caveats §3 — **over 5,491 targets, not 29,513**, and see the split below |
| `extract.cross_revision_dup_frac` | mathlib `db584cd6` against mathlib `fabf563a` — the new dedup axis (caveats §8) |
| `extract.near_dup` | re-measured; the v2/v3 figures (0.002648 / 0.002657) are **provenance, not a bound** |
| `extract.k64_coverage` | `[S21]`'s bar, on the new population |
| `extract.sufficiency` | 1.0, 0 violations — unchanged and non-negotiable |
| `extract.leakage` | 0 on all three splits |

**THE CONTROL POPULATION IS NOT THE TARGET POPULATION, measured 2026-09-11.** caveats §3 treats
FLT as *"C1's input format, produced by someone else, at 29,513 instances"* — a `BASE` delimited
for free by the `import Theorems.Thm_*` lines. Over all 29,511 `P2M/Sol` files **[m]**:

| | has >=1 `Theorems.Thm_*` import | no `Thm_` import |
|---|---:|---:|
| **imports `Mathlib`** | 15,790 | 6,750 |
| **no `Mathlib` import** | **5,491** | 1,480 |

**22,540 (76.4%) open all of Mathlib**, so their import list does not bound `BASE` and cannot
disagree with a resolver about the mathlib half. The row therefore splits in two, and a single
global fraction over 29,511 is refused because it would average a real control against 22,540
targets where the control is vacuous:

- `extract.resolver_vs_imports_agree_frac` — the **strong** form, over the **5,491** targets whose
  imports delimit the whole presented set;
- `extract.resolver_vs_flt_imports_subset_frac` — the **weak** form, over the **21,281** targets
  citing at least one `Thm_`: resolved FLT-internal deps must be a subset of the `Thm_` imports,
  and it says nothing about mathlib.

Both are worth measuring and they are different questions. Where `Thm_` imports exist there are
mean **3.616** of them, median 2 — comparable to S3's mean `|deps|` of 2.5955 over mathlib, which
is the reading that makes FLT a corpus rather than a different kind of object.

**`do_not_proceed_if`:** either form is materially below S3's 84.4% elaborator-confirmation rate
without a named mechanism. FLT's imports are a machine-checked ground truth; a resolver that
disagrees with them at scale is reporting a defect in itself, and the report must say which. And:
only one of the two forms was measured, which is the shape of averaging away the control.

## `[S43]` — the freeze, and the two specifications this phase must not default

`ambient_version = 3`, computed at the call site, constant untouched (caveats §11).

**Two rows have no default and must be decided by pre-registered rule:**

1. **`temporal_cut`** — per-source or global (caveats §7). Both are defensible and they answer
   different questions once one source is 10.75× the other. State the rule and its arbiter *before*
   the measurement.
2. **`eval_source_pin`** — `[S21]`'s value cannot hold; an FLT target does not exist at `fabf563a`.
   This is the deferred work P10 named and P16 takes (objective, final section). The freeze commit
   carries it or the phase has not finished.

Also in the freeze commit, not after it: the `[S44]` throughput re-pin. `epochs_per_day` moving in a
later commit than the corpus it describes is WR-53 and WR-66's shape, twice observed.

**Nothing pins `shard.n_examples`, deliberately** — P10's rule, unchanged. corpus_v5's size is the
measurement, not the target.

## `[S43d]` — corpus_v5d, a tokenizer-agnostic database and its first view

Pre-registered 2026-09-30, before the v5d database exists. The maintainer's ruling of 2026-09-29
makes the tokenizer a downstream choice. So the corpus is a scmd-bench database (scmdb/4: text with a
reference span per constant occurrence, kernel terms, the graph; no tokens), and a training set is a
VIEW that LeanDLLM builds of it. The draft that states both rulings is
`doc/v5d-rulings-DRAFT-2026-09-29.md`, and amendment row 7 in it is still NOT in force.

Two populations are gated. Every row is chosen so it is not green by construction: its instrument is
a code path the builder does not use, or Lean itself.
- **The database**: verify re-derived by the reader alone, and the refusal fractions (render,
  elaboration, stripping, row check). Fidelity is 1.0: `.ilean` agreement, environment types. There
  are zero comment characters, zero text-provenance occurrences and zero non-canonical locals.
- **The first view**: the depth-1 recomputation, the gold oracle on a pinned 1,000, one reference =
  one token, no pointer without a reference, splits without twins or frozen-population leaks, surface
  probes at AUC ≤ 0.55, and `novel_premises` not a lexicographic slice.

The block records what preceded it: scmd-bench's pilot (38 modules) and its 400-module probe runs
measured the database's refusal rates on a sample. Two draft bounds missed on the first measurement.
The maintainer chose to reduce the refusals rather than move them, and none moved.

## `[S43e]` — corpus v5e, the Phase B database's view and the cst2k tokenizer

Signed 2026-10-04, before the view was measured on the Phase B release (scmd-bench `v5e/builder`
`1ca1aef`, release `v5e-mathlibonly-0b031c70`). The rulings it rests on:
- Q1: the kernel term is the statement of record.
- Q2: names are never served; a shown constant is a per-load index token followed by its statement.
- G3: the kernel-type row check is the check of record.
- G7 (settled): shown definitions are transparent, with their equation lemmas as companions.

It gates two things.
- **The view.** The database pin and its kernel row check. Identity on targets and slots. Article
  14 in every D7 arm. A context independent of the proof. No spelled name anywhere. The whole decoded
  view passes the kernel-mode gold oracle. The surface tell on the symmetric 64-row context, which
  cutoff_v1 settled after measuring and which is therefore re-measured here. The splits.
- **cst2k.** Its certification gates.

One correction was made at signing. The equations gate counts only the shown definitions that have
lemmas; the few Lean gives none are counted and reported.

## `[S43f]` — the first v5e pilot: D7's named core, three arms

Signed 2026-10-04, before any arm launched.
- **Design.** Three arms (no core, Lean's core, the top 100 constants) × 2 seeds × 100 epochs at
  pilot-40M, with the pre-registered 60-epoch fallback.
- **Score.** Verified pass@32 at v4.33.1, checked in kernel mode, on the complement of the ambient
  floor, over 1,000 seeded test rows committed before launch.
- **Decision rule.** A core arm replaces `none` only if its paired gain is positive on both seeds and
  its bootstrap interval excludes zero.

Three choices were made at signing:
- the population above, re-cut from the plan's because the older frozen rows may fall in v5e's
  train split;
- the gold-removed control is report-only;
- a stop clause at the epoch-16 checkpoint returns the arms to the maintainer if pointer emission
  has collapsed. The CPU smoke of 2026-10-04 saw that happen.

A change to the model or the objective re-opens the block.

## Standing rules that do not move

- `emitted_sorry_count_max = 0`.
- `sufficiency = 1.0`, `leakage = 0`. A bigger corpus does not buy a softer guarantee.
- The `Host:` trailer is checked against `hostname`. S41/S42's figures are node1's.
- `xfail(strict=True)` with a GAP id is the only way to record a known gap.
- Every `do_not_proceed_if` clause must name a **live instrument**
  (`test_every_stop_condition_names_a_live_instrument`), so the four blocks cannot be written
  against measurements nothing computes.
