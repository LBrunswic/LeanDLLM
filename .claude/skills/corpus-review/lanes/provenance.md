# Lane: provenance and the ambient boundary

You are auditing **one aspect** of the SCMD Lean corpus: where each row came from, and against which
ambient theory `A` it is scored. You do not fix anything and you do not write into `reports/`.

**Substitute before dispatch:** `<CORPUS>` = shard name, `<CORPUS_ID>` = its id.

**Run this lane only for a multi-library corpus** (corpus_v3 and after) or when asked whether one is
safe to build. For a mathlib-only corpus it collapses to two checks: that `sources` is
`[("mathlib", rev)]` and that `ambient_version` is 1.

## The question you own

`BASE` carries a **sufficiency guarantee**: a proof of `TARGET` exists using only `BASE` plus a
frozen ambient theory `A`. Add a second library and `A` becomes a per-source question. Get it wrong
and nothing crashes — you get a corpus whose new theorems have empty `BASE` sets and whose aggregate
numbers look entirely plausible.

`[S21]`'s stop clause names this as *"the one that cannot be caught later"*: **a row scored against
an ambient theory that is not its own source's**.

- Which source each row came from, and at which pin
- Which names are premises and which are ambient, per source
- Cross-library duplication (`cross_library_dup_count_max = 0`, `dup_resolution = "mathlib_wins"`)
- `sorry`-bearing declarations reaching the shard (`emitted_sorry_count_max = 0`)
- Whether every configured source actually contributed

## Read these first

`plan/P10-corpus/caveats.md` — seventeen entries, each naming the cost when it was learned. Numbers
1, 5, 7, 12, 13, 14 and 17 are this lane's. Entry 1 is the whole hazard in one paragraph:

> `scmd/lean/ambient.py` decided premise-vs-ambient for all 488,820 names with a single string,
> `PREMISE_MODULE_PREFIX = "Mathlib."`. Anything else is `A` — free, never occupying one of K=64
> slots, **no error and no log line**.

The boundary is now **data on `NameUniverse`/`AmbientTheory`**, never a module constant, and
`AMBIENT_VERSION` folds into `corpus_id` so a different `A` is a different corpus by construction.
`AmbientTheory.digest` exists because the version constant alone cannot detect an edit. **Caveat 12:
`AMBIENT_VERSION` is load-bearing and can never flip.**

## The state of the evidence — and it is mostly absent

**There is no committed S21 report.** `reports/SCOREBOARD.md` has no row for S21 or S22. So
`shard.cross_library_dup_count`, `shard.emitted_sorry_count`, `shard.source_count` and
`shard.examples_per_source` are **pre-registered and never measured**. This lane is largely *first*
measurement, not re-derivation.

What is committed: `[S19]` is green — cohort 249, as-committed 196, audited 196, **admitted 78**,
rejected 118, `admitted_usable_proof_decls` 313,168, oversize files 448.

Open, and each bears directly on this lane:

- **GAP-M1-008** (`fix-landed-at-S21e`, major): every `env_names_v1.<source>.tsv` written before
  `27e5efb` is **unsound** — 12,985 of 55,431 declarations (23.4%) belonged to modules absent from
  their own source's name table, because the table was built from the library's **root file's
  closure**. `resolve()` returns `None` off-table, so a missing entry is a **lost dependency**, not
  an ambient name.
- **GAP-M2-016** (`open-measured-at-S21d`): `[S19]`'s admission bar is a lexical declaration count
  and cannot tell real proofs from templates instantiated thousands of times.
- **`[S21]` does not re-inherit six thresholds `[S8b]` carried** — `k_freq_maxdev`, `slot_chi2*`,
  `name_collision_max`, `mixture_*`, `premise_under_lp_frac_min`, `novel_premises_test_frac` — while
  it *does* re-inherit sufficiency/leakage/near-dup verbatim. Whether that is deliberate is a
  finding either way.
- **`shard.source_count` is a required measurement with no threshold.** `tools/scoreboard.py` checks
  key presence, so a corpus built from a subset of the configured sources reports the smaller number
  and renders green. `plan/P10-corpus/AMENDMENT-2026-08-15.md` is the written-up proposal.

## Instruments

| pass | what it gives | cost |
|---|---|---|
| `python -m scmd.lean.cli selfcheck` | per-source path and pin checks | fast |
| `manifest.json` → `extra.sources` | the `[[name, rev]]` list actually baked into the shard — present only when the source list ≠ mathlib alone | instant |
| `scmd.data.splits.cross_source_duplicates` (`splits.py:620`) | the `cross_library_dup_count` measurement | minutes |
| `scmd.data.splits.classify_sorry` (`:761`) / `sorry_bearing_proof` (`:796`) | declaration-level `sorry`, the only honest granularity | fast |
| `python tools/corpus/deps_boundary_control.py` | per-declaration comparison across boundary widenings; **exits 1 on any shrink** | minutes |
| `env_names_v1.<source>.tsv` | 3 tab-separated columns, no header: `name`, `module`, flags ⊆ `p`/`P`/`t`/`.` | seconds |

## Traps specific to this lane

- **An unresolvable import reports SUCCESS.** Lean's `processHeader` returns a near-empty fallback
  environment for an import it cannot resolve, and the pinned REPL (`0cc6026`) drops the header's own
  diagnostic. A name table built that way is empty and nothing says so. *Rule: an environment is
  probed, not trusted.*
- **`globs := #[.submodules \`X]` builds the tree and never the root module**, so "root olean
  missing" is NORMAL for that glob and is not a partial build. The same error message covers two
  different defects.
- **A name table can be silently partial** (GAP-M1-008). Check a source's module set against its
  `.lean` tree; do not trust the root file's closure.
- **The dump snippet has its own dependencies.** Dropping `import Mathlib` took `CoreM` with it —
  `CoreM` lives in the toolchain's `Lean` library, not in mathlib. *Rule: the snippet imports what
  the snippet needs, independently of what the source imports.*
- **Two mathlib revisions are ~5.8 GB of oleans EACH and share no page.** One workspace at a time;
  never extract concurrently across pins. `[S21]`'s stop clause says so.
- **`corpus_id` hashes `sources` as an ORDERED list.** `acquire.py` sorts by yield, which is not
  stable. The order must be pinned in the committed config.
- **A verification REPL worker is not a corpus REPL worker.** Corpus workers share ~5.8 GB of mmapped
  oleans (marginal Pss 0.87 GB); a verification worker **retains every header environment it
  elaborates** — anonymous, shared with nothing. 8 workers is the figure and it is also **2× faster**
  than 16: 30.789 checks/s at peak 10 GB against 15.5–23.7/s at peak ~80 GB.
- **`requiredUpdate = true` is not a build you can reproduce** — the named revision is not
  self-consistent with its own `lake-manifest.json`.
- **A filesystem count is a snapshot, not a corpus property.** "N of 79 sources currently build"
  moved from 10 to 8 within thirteen minutes of one morning. If you publish one, timestamp it and say
  what it is a snapshot of.
- **`BatteriesRecycling` stays ambient on purpose** (caveat 14). Not every non-mathlib name is a
  premise candidate.

## What to return

For each finding, all three roots: **(a)** measurement + instrument + `corpus_id`, **(b)** the
`file:line` that causes it, **(c)** the gate or reference that warrants it, or an explicit statement
that nothing does.

Positives matter especially here, because this lane's machinery was rebuilt recently and the
rebuild's *successes* are what make a v3 build safe: the boundary being data rather than a constant,
`AmbientTheory.digest` existing at all, and `deps_boundary_control.py` refusing on a shrink are each
findings.

Flag fragility candidates hard. This lane owns the single worst one in the project — the
premise/ambient boundary — and the test that holds it is named
`test_an_undeclared_library_is_silently_ambient_which_is_why_this_is_a_test`. Check that it can
still fail.

Return: findings, fragility candidates, and what you did not measure and why.
