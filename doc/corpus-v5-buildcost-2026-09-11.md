# corpus_v5's build cost, measured in stages rather than priced

**2026-09-11, node1** (i9-14900K, 24c/32t, 93 GB, `/data` 47 T free). Companion to
`doc/corpus-v5-preflight-2026-09-11.md`. Nothing here is a gated measurement — no
`measurements.json`, no `required_measurement` satisfied. These are the figures
`flt.build_wall_s`, `flt.build_peak_rss_gb` and `flt.build_workers` will be produced from when
`[S41]` is written.

`plan/P13-corpus-v5/caveats.md` §5 calls the build cost *"the one real unknown"* and prescribes the
method rather than a number:

> **S26 entry criterion: build one `lean_lib` target (start with `Definitions`, 1,450 files) and
> record wall-clock, peak RSS and worker count in the report BEFORE committing to the full build.
> Extrapolate by bytes, then state the extrapolation as `[d]` with its derivation.**

That is what this file is. Each stage is recorded before the next is entered.

## Stage A — mathlib at v4.33.1, then `Definitions`

| phase | wall | targets | exit | errors |
|---|---:|---:|---:|---:|
| mathlib `db584cd6` at v4.33.1, from source | **1,847 s** (30.8 min) | 8,711 | 0 | 0 |
| FLT `Definitions` (1,450 modules) | **1,691 s** (28.2 min) | 1,575 | 0 | 0 |

`toolchain.v5_mathlib_oleans` = **8,322** (the v4.31 analogue is 8,176).

mathlib from source cost 31 minutes, not the hours the missing cache implied. The pre-flight's
fork — take FLT's declared v4.33.1 and build mathlib, or port the workspace back to mathlib's
v4.33.0 and use the cache — is therefore settled by measurement in favour of the faithful branch,
and at a price small enough that the alternative never needed considering. **Recording it because
the decision was taken before the number existed**, and the number is what makes it cheap rather
than principled-but-expensive.

## The memory figure, and the instrument that got it wrong first

Stage A's sampler summed per-process RSS across the `lean` fleet and reported **215.0 GB peak on a
93 GB machine**. It is not a near miss or a units error: mathlib's oleans are **mmapped and
shared**, so every worker's RSS counts the same physical pages and the sum is meaningless.

This is CLAUDE.md's S15 operational fact arriving in a new place — *"mathlib's ~5.8 GB of oleans
are mmapped and SHARED (marginal Pss 0.87 GB)"* — and it is the reason that fact is recorded as an
operational fact rather than a footnote. The honest figure is the machine's own:

| phase | peak `free` used | peak workers | peak load1 | sum-of-RSS (**double-counts shared pages — not a memory figure**) |
|---|---:|---:|---:|---:|
| mathlib | **41 GB** | 37 | 96.2 | 194.8 |
| `Definitions` | **41 GB** | 37 | 66.2 | 215.0 |

41 GB of 93 with `nproc = 32` and no jobs cap. **Lake 5 has no `-j`/`--jobs` flag at all** — the
v4.31 `lake --help` lists neither, and `lake build -j 24` and `lake build --jobs=24` both fail with
`unknown option`. Concurrency is `nproc`, so `flt.build_workers` is **32** and is not a free
parameter without `taskset`. There is headroom, so nothing needs capping — but a corpus build is
not a verification pool and the 8-worker rule does not transfer here in either direction.

## The extrapolation, and why `Theorems` is being built before `P2M`

Stage A gives one point, and one point cannot separate the **per-file** cost (dominated by loading
a mathlib-sized import closure) from the **per-byte** cost (elaborating the file's own content).
That matters because the two scalings disagree, and how much they disagree depends on the target:

| target | files | bytes | mean B/file | `import Mathlib` | by files (×20.35) | by bytes | spread |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Definitions` **[m]** | 1,450 | 12,773,212 | 8,809 | 71.7% | — | — | — |
| `Theorems` | 29,511 | 275,562,739 | 9,338 | 65.8% | **9.56 h** | **10.13 h** (×21.57) | 1.06× |
| `P2M` | 29,513 | 882,277,989 | 29,895 | 76.4% (Sol) | **9.56 h** | **32.42 h** (×69.07) | **3.39×** |

All `[d]` from the 1,691 s measurement, derivation in the column headers.

`Theorems`' files are nearly the same size as `Definitions`' (9,338 B against 8,809) and open
Mathlib at nearly the same rate (65.8% against 71.7%), so for that target the two estimators agree
to 6% and either is usable: **≈10 h**. `P2M`'s files are 3.4× larger and the estimators disagree by
3.4×, which is not an error bar — it is the statement that the answer depends entirely on a
coefficient stage A cannot measure.

So `Theorems` is being built next, which it must be regardless, and its wall-clock is the second
point. Fitting `t_file = a + b·bytes` on the two points separates the import cost from the
elaboration cost and turns `P2M`'s 9.6-to-32.4 h range into a prediction with a derivation.
`P2M` is **not** started before that fit exists.

Running as of **2026-09-11T11:34Z**: `/data/scmd/lean/flt-stage-b.sh`, log
`$data_root/lean/flt-stage-b/theorems.log`, telemetry `theorems.rss.csv` (sampling `free`, with the
RSS sum kept only as a labelled shared-page diagnostic).

## THE EXTRACTION CONSTRAINT IS RAM PER HEAVY FILE, AND IT DOES NOT YIELD TO MORE CORES

**2026-09-12, measured mid-run on the representative pilot.** The run stalled at 33 of 200 files
for fifteen minutes, which looked like a hang and is not. `ps` and `/proc/*/smaps_rollup` over the
pool, 8 workers with `heavy_slots = 4`:

| pid | elapsed | CPU | Rss | Pss | **Anonymous** |
|---|---:|---:|---:|---:|---:|
| 1440395 | 55:16 | 25:17 | 19.6 GB | 14.0 GB | **11.9 GB** |
| 1445005 | 51:44 | 23:11 | 18.2 GB | 12.6 GB | 9.8 GB |
| 1457106 | 42:05 | 22:26 | 16.1 GB | 11.2 GB | 9.5 GB |
| 1464401 | 36:31 | 02:20 | 21.9 GB | 16.5 GB | 11.5 GB |
| four more | — | **00:00** | 92 MB | — | — |

**Four workers are pinned on heavy files at 9.5–11.9 GB of ANONYMOUS memory each; the other four
are idle at 92 MB with zero CPU time.** Anonymous memory is private — it is shared with nothing,
unlike the ~6 GB of mmapped oleans every worker maps in common — so it scales linearly with
concurrency and is the quantity that decides how many heavy files can run at once.

**This is CLAUDE.md's S15 operational fact at an order of magnitude.** That one reads: *"a
verification worker RETAINS every header environment it elaborates — anonymous memory, shared with
nothing — and 16 of them killed a worker at `anon-rss 8.3 GB`."* Here **one extraction worker on
one file** exceeds the figure that killed a sixteen-worker pool. The rule's shape transfers and its
number does not.

**So the heavy-slot cap is not a tuning knob with headroom.** At `heavy_slots = 4` the box reads
52 GB used of 93. Six slots would be ~66 GB of anon plus shared — tight; eight would not fit. The
available gain is about **1.5x**, from a limit set by RAM, on a machine with 32 threads that
cannot use them: the four idle workers are idle because every remaining file is heavy and the
slots are full.

**What that does to the projection.** `P2M/Sol` has **6,358 heavy files** (21.7% of the admitted
29,304, carrying 65.4% of the bytes). The heavy files in flight have burned 22–25 CPU-minutes each
and have not finished. At four concurrent and ~25 minutes apiece that is on the order of
**550 hours — three weeks** — for the heavy tail alone, and raising the cap to six only reaches
about two. These are order-of-magnitude figures from four in-flight files, not a measurement; the
representative run's completion replaces them.

**The options this opens, none of them taken here.** (a) Accept a multi-week CPU pass — it is
CPU-only and the GPU belongs to another track, so it costs calendar rather than contention.
(b) Exclude the heavy tail, which is 21.7% of files and 65.4% of bytes and *the hardest targets* —
a corpus-composition decision with a real cost, not an optimisation. (c) The `.ilean` route in the
section below: if the expensive residue is `pp_type` and the infotree `spans`, a two-tier pass
could avoid elaborating heavy files for the fields the build already recorded. (d) A box with more
RAM. **This is exactly the kind of choice `caveats.md` §5 meant by "a known multi-day, entered
deliberately"** — and it is the maintainer's, not mine.

## LAKE ALREADY WROTE THE DECLARATION INVENTORY, AND NOTHING IN THIS PROJECT READS IT

**2026-09-12.** `lake` emits a `.ilean` beside every `.olean` — LSP metadata — and FLT has
**60,474** of them from the build already paid for. Each carries a `decls` map: full name ->
declaration range -> selection range. `grep -rn "ilean" scmd/` returns **nothing**.

**The exact census, no REPL, ~6 minutes of reading JSON [m] node1:**

| subtree | modules | declarations | mean/module | median | max |
|---|---:|---:|---:|---:|---:|
| `P2M` | 29,513 | **680,123** | 23.04 | 7 | 1,573 |
| `Theorems` | 29,511 | **29,558** | **1.00** | 1 | 2 |
| `Definitions` | 1,450 | **30,033** | 20.71 | 12 | 305 |
| **total** | 60,474 | **739,714** | | | |

**Four things fall out, and two of them are gate rows.**

1. **`flt.local_lemma_count` = 650,612** — `P2M`'s 680,123 minus the 29,511 `theorem solution`.
   The announcement's "≈533,000" **understates it by 22.1%**, and my own lexical extrapolation of
   622,166 was 4.6% low. This is the exact figure, and `[S41]` can stop calling it a claim.
2. **`Theorems` is 1.00 declarations per module, max 2.** An independent confirmation of the shim
   finding from a completely different instrument — the compiler's own output rather than a
   lexical draw. 29,511 modules, 29,558 declarations, no helpers anywhere in the subtree.
3. **`Definitions` carries 30,033 declarations over 1,450 modules, and that is a surprise.** Its
   module count made it look like ~1,450 definitions; it is a premise pool the size of the whole
   `Sol` target set. Anything sizing the `Definitions` source from its file count is wrong by 20x.
4. **FLT is 739,714 declarations against mathlib's 100,853-name premise universe — 7.33x.**

**AND IT RETROSPECTIVELY JUSTIFIES REPLACING `[S41]`'s ARBITER.** The original one — kept in the
gate block's history — stopped the phase if the premise universe fell outside `[0.5x, 5x]` of
mathlib's 100,853, i.e. `[50,426, 504,265]`. FLT alone is **739,714**, so that arbiter would have
**fired on the true value**. It was replaced on 2026-09-11 because the maintainer rejected its
scope-based rule in favour of a diversity one; it turns out it was also calibrated on an
assumption about size that the artifact does not satisfy. A band written around a guess fires on
the measurement.

**What the ileans cannot do, stated so this is not read as a shortcut.** Comparing a real
extraction record against the ilean, the split is clean: **free** are `full_name`, `decl_start`,
`decl_end`, `name_pos`, and everything derivable by slicing the file with those ranges
(`char_start/end`, `stmt_source`, `proof_source`, `keyword`, `value_sep`). **Not free** are
`pp_type`, which needs the environment, and `spans` — the infotree tactic spans, which is the
expensive part and the thing S5's alignment and `[S25]`'s tactic masking consume.

So ileans do not replace the extraction pass. What they offer is (a) these census figures at
zero cost, and (b) **a correctness control extraction has never had**: the compiler states which
declarations each module produced, so a pass that finds a different set is wrong, and
`records.jsonl`'s existing `n_unjoined` / `n_unmatched_elaborator` counters are counting exactly
that gap without anything to check them against.

**The larger implication is recorded and NOT acted on.** If the expensive residue is only
`pp_type` and `spans`, an extraction pass measured in weeks is re-deriving data the build already
wrote to disk. Restructuring that is an M1 redesign with its own pre-registration, not a thing to
slip into a corpus phase at 02:30.

## `--limit N` IS A PREFIX, NOT A SAMPLE — and for FLT the prefix is the cheapest corner

**2026-09-12, and it would have produced a schedule wrong by a large factor.** The `[S42]`
extraction pilot was run as `extract-corpus --source flt_p2m --limit 200`, on the assumption that
200 files is 200 files. `--limit`'s help text is accurate — *"attempt only the first N pending
files"* — and `corpus.py` applies it as `todo = todo[:limit]`. It is a **prefix of a sorted
enumeration**, and file size turns out to be strongly correlated with position:

| 200 `P2M/Sol` files | heavy (>= 40 KB) | mean file |
|---|---:|---:|
| **the first 200 alphabetically** — what the pilot measured | **1.00%** | **7,711 B** |
| a seed-0 random 200 | 20.50% | 31,423 B |
| the population (29,511 files) | **22.29%** | **29,896 B** |

The prefix is **3.9x lighter per file** than the population and carries **22x fewer heavy files**.
Whatever the cause — alphabetical order clusters by mathematical area, and the early areas have
short proofs — the correlation is real, and it means the pilot measured the cheap corner and
called it the corpus.

**It also explains the pilot's own shape, which looked like something else.** The run reported
0.08 -> 0.12 -> 0.16 files/s and I read the acceleration as the env cache warming. Then it did 198
files in ~16 minutes and spent 35 more on the last two — because the first 200 alphabetically
contain exactly **2** heavy files, and they are the entire tail. One of them failed:
`timeout — REPL timed out after 626s`. A representative 200 has **41**.

**The correct instrument is `--redo-modules`**, which takes an explicit module list and
re-extracts *"EXACTLY those and nothing else"*. A seed-0 sample of 200 written that way has 41
heavy files and a mean of 31,423 B — **1.05x the population mean**, which is what a sample is
supposed to look like.

**And `--redo-modules` refused the first sample I built, correctly.** A seed-0 draw over all
29,511 files contains ~1.4 oversize ones by expectation and mine had 2, so the flag raised
`SystemExit` rather than extracting 198 and reporting success. Its docstring is the reason: *"A
NAMED MODULE THAT MATCHES NOTHING IS A HARD ERROR. The whole point of this flag is to repair
records that were silently short, so a typo'd or screened-out name resolving to 'extract fewer
files, report success' would reproduce the failure it exists to undo."* The fix is to draw from
the **admitted** population (29,304 after the size screen), which is the honest sample anyway —
the corpus can only contain what survives enumeration. Redrawn: mean 26,931 B against the
admitted population's 26,515, heavy 21.00% against 21.74%, ratio **1.016**.

**HEADER AMORTISATION CANNOT RESCUE THIS, and that is worth knowing before anyone builds it.**
The obvious optimisation for a corpus where every file opens the whole library is to cache header
environments and reuse them. Measured over all 29,511 `P2M/Sol` files:

- **22,650 distinct import sets — 76.75% of files have one nobody else has.**
- Only 30.7% share an import set with any other file.
- The one big class is `('Mathlib', 'P2M.Util')` at **2,516 files (8.5%)**; the next is 61.
- Imports per file: mean **10.22**, median 7.

So a header cache would amortise 8.5% of the corpus and miss the rest. That is a property of FLT's
design — each `Sol` file imports exactly the `Thm_` modules its proof consumes — and no caching
strategy changes it.

**WHICH RELOCATES THE COST, and the relocation is inference and not yet measurement.** If imports
were the cost, recycling every 20 files at ~7 s per `import Mathlib` over 8 workers is ~22 minutes
across the whole source — negligible. So the time is very likely going into ELABORATING the
proofs, which are mean 1,075 ms16k tokens, up to 22,623, under `maxHeartbeats 800000`. That is
consistent with the heavy tail dominating both pilots and with the 626 s timeout landing on a
heavy file. **Stated as the inference it is**: what has been measured is that headers are 76.75%
unique and that heavy files dominate the wall-clock; that elaboration rather than import is the
consumer is the explanation that fits, not a profile. If S42's cost matters enough to attack, the
profile is the next measurement and it is cheap.

**FLT'S PREFIXES ARE STRUCTURED AND `[S41]`'s SUBTRACTIVE INSTRUMENT IS LOAD-BEARING FOR THEM.**
Independently measured by the `p18/proof-variants` session over a seed-0 500-file draw
(`doc/proof-variants-preflight-2026-09-12.md` §4.1): **267 distinct prefix command-sets**, the
most common being `(attribute, import, namespace, open, set_option)` at 56 files, then
`(import, namespace, open, set_option)` at 34 and the same plus `universe` at 27. (The tuples are
sorted sets, so `attribute` leading is alphabetical rather than textual — it means the set
CONTAINS an `attribute` command, which matches the 48.4% of Sol files carrying `attribute [-...]`
measured here.) Their conclusion cuts against their own convenience and is worth carrying: a
`header` cannot be taken lexically as "the file cut at the declaration", because scoring an FLT
declaration against MATHLIB's `A` would mis-attribute every premise the file subtractively
removed — silently, with plausible numbers.

**The general form, because this is not really about FLT.** A `--limit` flag is for *"stop early,
I only want to see it work"*; using it for *"tell me what the full pass will cost"* is a different
question that needs a different draw, and nothing in the flag's name says so. corpus_v2's pilots
got away with it because mathlib's file sizes do not correlate with its enumeration order the way
FLT's do. The cost model is the thing to be suspicious of: `P2M/Sol`'s heavy 22.29% of files carry
**65.4%** of its bytes, so any estimate that weights files equally is measuring the wrong variable.

## Stage B superseded itself: `Theorems` IS the `P2M` build

**Corrected 17:30Z, from the artifact rather than from the plan.** Stage B was launched to build
`Theorems` alone, as the second point of a `t = a + b·bytes` fit that would then price `P2M`. It
is not a second point, because **`lake build Theorems` builds `P2M/Sol` transitively**: every
`Theorems/Thm_*.lean` imports its matching `P2M/Sol/S_*.lean` (that is the shim structure — see
`doc/corpus-v5-variants-2026-09-11.md` §1.3), so a `Thm` olean cannot exist without its `Sol`
olean. Measured mid-run at 17:29Z:

| target | oleans |
|---|---:|
| `Definitions` | 1,450 (complete) |
| `Theorems` | 19,750 |
| **`P2M/Sol`** | **19,762** |

The two track each other one-for-one, which is the mechanism confirming itself.

**Three consequences, and the first two delete work.**

1. **The two-point fit is moot.** Its whole purpose was to separate the per-file import cost from
   the per-byte elaboration cost so that `P2M`'s 9.6-to-32.4 h range could be collapsed to a
   prediction. There is no range left to collapse — `P2M` is being built now, at the observed
   rate, and the prediction is replaced by the measurement. §5's "`P2M` is not started until
   `t_file = a + b*bytes` is fitted on both" is **discharged by the build's own structure**, not
   by the fit.
2. **The full-build estimate below is superseded and was 2-4x too pessimistic.** "~21 h to ~44 h"
   assumed `Theorems` and `P2M` were sequential passes over their own bytes. They are one pass:
   from 11:34:34Z to an ETA of ~22:00Z is **~10.5 h** for all three `lean_lib` targets.
3. **The decaying rate is explained rather than worrying.** Modules/min went 72 -> 45 -> 36 over
   the run, which read like thermal decay or memory pressure and is neither: each `Theorems` olean
   now costs its `Sol` olean too, and `P2M/Sol` is 882 MB of FLT's 1,170 MB against `Theorems`'
   276 MB. The build is doing 3.2x the work per counted module that its counter suggests.

**And it is the GPU KB's finding 23 with the sign flipped.** That finding is *"a benchmark
sharing the card reads exactly like a thermal curve, and the power column is the tell — more watts
for less of your work means the watts are someone else's."* Here the decay also read as thermal,
and the work was not someone else's: it was **mine, uncounted**, because the counter was modules
and the cost was bytes in a tier the counter does not name. Same reading error, opposite
direction, and the tell was in a table I had written myself four hours earlier — `P2M` 882 MB
against `Theorems` 276 MB, in the extrapolation section above. A rate that surprises you is a
question about what you are counting before it is a question about the machine.

**What this cost to not notice earlier**: nothing, because the build was launched anyway and the
`P2M` pass it was deferring is the pass that has been running since 11:34Z. What it would have
cost to act on the fit: a second full build of work already done. The lesson is the one `[S41]`'s
own entry criterion is about, arriving from the other side — **read the artifact, not the driver
script**. `$data_root/lean/flt-stage-b.sh`'s closing line still prints *"STOP: P2M is NOT built
here"*, and it has been false since the first minute.

## DONE — 2026-09-12T00:47:34Z, and the axiom claim is machine-checked

The whole FLT world is built on node1, **zero errors end to end**.

| phase | wall | result |
|---|---:|---|
| mathlib `db584cd6` at v4.33.1, from source | 1,847 s | 8,322 oleans |
| FLT `Definitions` (1,450 modules) | 1,691 s | 1,450 oleans |
| FLT `Theorems` + `P2M` (one pass) | **47,574 s** | 29,511 + 29,513 oleans |
| FLT `FinalCheck` | 822 s | 1 olean, **69,181 jobs** |
| **total** | **51,934 s = 14.43 h** | **60,475 / 60,475 modules** |

`START 2026-09-11T11:34:34Z · DONE 2026-09-12T00:47:34Z` for the long pass; `exit 0`,
`error_lines 0`, `max_workers 41`, `nproc 32`.

**THE AXIOM CLAIM IS NOT QUOTED HERE, IT IS REPRODUCED.** `FinalCheck.lean` does not merely print
the axioms — it pins them:

```lean
/-- info: 'fermat_last_theorem' depends on axioms: [propext, Classical.choice, Quot.sound] -/
#guard_msgs in
#print axioms fermat_last_theorem
```

`#guard_msgs` **fails the build** if the message differs by a character, so a successful build *is*
the check. It succeeded, and `flt_mathlib` — FLT's statement of the theorem in mathlib's own
`FermatLastTheorem` form — reports the same three axioms at `FinalCheck.lean:8`. So
`grounding.md`'s external claim *"three standard axioms, no omitted proofs"* is now an
**independent reproduction on this host**, not a citation. Together with the lexical `sorry` count
of 0 over 60,473 files, that is `flt.emitted_sorry_count_max = 0` in its strongest available form.

**The wall-clock against the three estimates, because getting this wrong twice is the record:**
21–44 h by bytes before the transitive build was known → ~10.5 h after → **14.43 h measured**. The
first was pessimistic, the correction optimistic, the truth between. The tail decayed to ~24
modules/min as the heavy `Sol` files came up, which is the same fact as `P2M/Sol` being 882 MB of
FLT's 1,170.

**`peak_mem_used_gb` reads 76 AND THAT FIGURE IS CONTAMINATED — do not promote it to
`flt.build_peak_rss_gb`.** It is the machine's used memory, and unit-test suites ran concurrently
with the build throughout the day. Clean samples taken before any test run read **41–58 GB**. The
honest statement is that the build alone peaked somewhere in that band and the 76 is an upper
bound on the box, not a measurement of the build. `[S41]` should re-measure it on a quiet pass or
report the band with this caveat attached; it must not inherit 76 silently.

## The pre-completion projections, kept because they are what the schedule was entered under

## Total so far, and what it means for the schedule

**SUPERSEDED by the section above; kept because it is the projection the schedule was entered
under.** mathlib 30.8 min + `Definitions` 28.2 min = **59 min of the FLT world built**. The
remainder is `Theorems` ≈10 h and `P2M` somewhere in 9.6–32.4 h, so the full build lands between
**~21 h and ~44 h** — a known multi-day-or-less, entered deliberately, which is precisely what §5
asked for:

> If the full build turns out to be multi-day, that is a schedule fact, not a blocker — it is CPU
> on a box whose GPU is busy with P11 — but it must be a *known* multi-day, entered deliberately.

It is CPU-only and does not contend with the GPU. Peak memory 41 GB of 93 leaves the card's host
side clear.
