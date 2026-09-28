# corpus_v5 — the rolling release

**Decided 2026-09-20 (maintainer).** corpus_v5 ships as a series rather than a single freeze. Each
release is a shard directory under `$data_root/shards/`, a `corpus_id` that folds every input, and a
row in the table below. Nothing here supersedes `[S43]`: the freeze block still decides
`ambient_version`, the temporal cut and the eval pin, and a release is only a release once
`scoreboard verify` can re-derive the report that names it.

| release | geometry (`lt` x `ly` x `lp` x `K`) | what it is for | state |
|---|---|---|---|
| **v5a** | 128 x 384 x 80 x 64 — the frozen constants | the corpus the pilot trains on, at the geometry every earlier corpus was built at, so a v2/v3/v5a comparison varies the DATA and nothing else | built 2026-09-20 |
| **v5b** | wide (below) | the corpus experiments select from: geometry and `K` questions become a row filter instead of a six-hour rebuild | spec below |
| **v5c** | v5b's | v5b with its **premise boundary repaired**: BASE is what the source writes (`.ilean`, depth 1 minus the declared ambient `A`), pointers in the TARGET, every refusal itemised | **built 2026-09-28**, 697,393 rows, `corpus_id d8edcd7502f2560e`; `[S43c]` GREEN (below) |

## Why two, and what a "selection" is allowed to mean

`build_examples` has exactly three drops that read the geometry — `len(target) > lt`,
`len(proof) > ly`, `|deps| > k_max` — and one field that does not drop at all: `lp` truncates a
slot's REST by PREFIX (`toks[:lp - name_lp]`). Every other drop reads the records, the deps or the
tokenizer: `n_no_deps`, `n_unrenderable_premise`, `n_self_cite`, `n_below_target`, the sorry screen,
the `<unk>` refusal, the cross-source loser. So:

> **A shard built at a wide geometry contains every row a narrower build would emit, and the
> narrower corpus is that row set plus a prefix truncation.**

That is a claim, so it is tested rather than asserted. `scmd.data.shard.geometry_selection` is the
one definition of the rule (`tests/unit/test_data_geometry_filter.py` pins the asymmetry, the
boundary — a row exactly at a budget is KEPT, because the build's test is `>` — and the refusal to
widen). `tools/corpus/v5_filter.py --verify-against <narrow shard>` checks the selection against a
build actually run at the target geometry, over the same blocks, and compares as a MULTISET because
`decls.txt` carries duplicate names by construction.

**What a selection cannot do.** A different tokenizer is different token ids, and no shard makes
that a filter. `tools/corpus/v5_budget_fit.py` answers the question a tokenizer change actually
asks — "how much would I keep" — in one pass over `records.jsonl` with no build, so the rebuild is
a decision taken on a number. A different premise style, ambient version or source list is likewise
a rebuild, and each of them already moves `corpus_id` by construction.

| change | selection over v5b | rebuild |
|---|---|---|
| `lt`, `ly`, `k_max` narrower | yes — rows drop | — |
| `lp` narrower | yes — slots truncate by prefix | — |
| `lt`/`ly`/`lp`/`k_max` WIDER than v5b | refused, loudly | yes |
| filter by `|BASE|`, slot length, span count | yes — the metrics sidecar | — |
| different tokenizer | no | yes (~6 h; price it with `v5_budget_fit.py` first) |
| different premise style / ambient / sources | no | yes |

## The metrics sidecar

`tools/corpus/shard_metrics.py --shard <dir>` writes `metrics.u16` + `metrics.json`: six `uint16`
columns per row in `decls.txt` order — `target_len`, `proof_len`, `n_premises`,
`max_premise_len`, `sum_premise_len`, `n_spans` — derived from the ragged offsets alone. 4.7 MB and
0.4 s for 392,087 rows, so any predicate over the corpus is a numpy expression rather than a pass
over 300 MB of token arrays. Selections bind to `corpus_id` AND to `decls.txt`'s sha256, and are
POSITIONAL: a `{name: index}` map is wrong on this corpus and the project has paid for that lesson
twice.

### The control, run 2026-09-20

Two builds over the SAME 3,000 modules — stratified across all four sources, because `--limit`
takes a PREFIX and a prefix of this corpus is P2M only, which makes the per-source temporal split
refuse with an empty test side — then the wide one filtered to the narrow geometry:

| | rows |
|---|---:|
| narrow build (128 x 384 x 80 x 64), `corpus_id a05e1a50e2a5ef0a` | 26,795 |
| wide build (1024 x 2048 x 160 x 128), `corpus_id 3b30ce48d4c62f79` | 27,673 |
| **selection of the wide shard at the narrow geometry** | **26,795** |
| multiset equality of the two name lists | **True** |

Drops charged by the selection: `over_lt` 852, `over_ly` 26, `over_kmax` 0 — and **1,552 of the
kept rows carry a slot the narrow `lp` truncates**, which the wide shard holds in full. So v5b is
not only more rows, it is more of each row.

Reproduce: `bash /tmp/geom_equiv.sh` (the two builds and the check), or directly —

```
python tools/corpus/shard_metrics.py --shard <wide>
python tools/corpus/v5_filter.py --shard <wide> --lt 128 --ly 384 --lp 80 --k-max 64   --verify-against <narrow>
```

`shard_metrics.py` opens the shard with `check_geometry=False`, and that is deliberate: every slice
it takes is offset-driven, so it never reads the checkout's constants. The guard it opts out of
exists for a consumer that ASSEMBLES at those constants (S6 moved `Lp` 32 -> 64 and a reader took
32 tokens of a 64-token slot); the training path builds its own reader and still gets the refusal.
A wide shard has to be measurable by the checkout that built it, or v5b cannot exist.

## The fit curve that chose v5b's geometry

`tools/corpus/v5_budget_fit.py`, ms16k, all 679,312 theorem/lemma blocks of the v9 extraction,
152 s **[m]** node1 2026-09-20 (`/data/scmd/data/s43_v1/budget_fit_ms16k.json`):

| source | n | LT<=128 | LT<=384 | LT<=768 | LT<=1024 | LY<=384 | LY<=1024 | LY<=2048 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| flt_p2m | 453,829 | 0.776 | 0.954 | 0.980 | **0.986** | 0.892 | 0.966 | **0.987** |
| mathlib | 180,289 | 0.991 | 0.999 | 1.000 | **1.000** | 0.993 | 0.999 | **1.000** |
| flt_theorems | 29,512 | 0.267 | 0.650 | 0.816 | **0.864** | 1.000 | 1.000 | **1.000** |
| flt_definitions | 15,682 | 0.958 | 0.996 | 0.999 | **1.000** | 0.973 | 0.996 | **0.999** |

Joint over all sources: 128x384 **0.790**, 256x512 0.896, 384x1024 0.942, 512x1536 0.960. The
`Theorems` shims are the outlier in `LT` because a shim's statement IS the theorem its solution
proves, and they are the population `LT` costs the most to keep.

## v5a — the current release

Built 2026-09-20 on node1 from the canonical v9 extraction (68,440 modules over four sources at
`leanprover/lean4:v4.33.1`), with S7b's hypothesis bank extended to corpus_v5's untyped premises,
the `[S43]` per-source temporal cut, and the frozen eval populations forced test-side.

## v5b — the wide release

**Geometry: `lt = 8192`, `ly = 16384`, `lp = 256`, `k_max = 208`** — as wide as the format allows,
so that the geometry stops being a decision this build takes on a later arm's behalf.

**This supersedes the `1024 x 2048 x 160 x 128` this section specified until 2026-09-20, and the
sentence that justified it was wrong on its own terms**: it read *"`k_max = 128` is the widest the
label alphabet allows (`d_max = 208` bounds it)"*, which states the bound and then does not take
it. `D_MAX` is 208, `ShardGeometry.check` refuses only `out_dim(vocab, k_max) >= 65536`, and
`16384 + 208` clears it — so 208 was always available and 128 was leaving an arm unreachable for no
reason. The shard on disk and `doc/corpus-v5-handout-2026-09-20.md` both carried the wider figure
while this file carried the narrower one; the artifact is the authority and the doc is corrected to
it.

The narrower rung is still the right READING of the fit table — FLT's `P2M/Sol` keeps 98.6% of
targets at `lt = 1024` and the next rung buys tenths of a point — but that argument prices which
geometry to TRAIN at, and v5b is not trained on. It is the superset every narrower corpus is
selected from, so its only job is to leave nothing out: `lt`/`ly` sit above even the `Theorems`
shims' tail, `lp = 256` is above the p99 of the untruncated slot distribution, and `k_max` is at
the ceiling. A narrowing from here is a real choice rather than a recovery from a truncation
already taken.

Same inputs and same code as v5a: the v9 extraction, the bank, the per-source temporal cut, the
frozen eval populations forced test-side. `corpus_id` moves by construction, because `build_config`
folds the geometry. The invocation is `/tmp/build_v5.sh v5b` — arguments literal or from a bash
array, never an unquoted variable: both relaunches on 2026-09-20 died in the first second on an
unquoted `$COMMON` in **zsh**, which does not word-split a parameter expansion, so argparse got the
whole string as one argument. It went unnoticed for two hours because the launcher counted matching
processes instead of reading the log. Check a launch by reading its log.

## What corpus_v5a is made of

Every emitted row attributed to its source and subject (`$data_root/data/s43_v1/v5_provenance.json`,
558,478 rows, 0 unattributed) **[m]** node1 2026-09-20:

| source | rows | share |
|---|---:|---:|
| FLT local helpers (inside `P2M/Sol` files) | 338,707 | 60.6% |
| mathlib `db584cd6` | 190,328 | 34.1% |
| FLT `Definitions` | 16,002 | 2.9% |
| FLT `Theorems` shims | 7,808 | 1.4% |
| FLT `theorem solution` | 5,633 | 1.0% |

FLT's rows carry 351 distinct subject areas, taken from the solution file each row lives in:
ModularCurve 97,158 · AutomorphicForm 43,216 · LanglandsTunnell 34,806 · CerednikDrinfeld 21,045 ·
AlgebraicGeometry 20,657 · AlgebraicCurve 17,041 · CuspForm 9,573 · WeierstrassCurve 8,953 ·
NumberField 8,165 · QuaternionAlgebra 4,589. mathlib's own: Algebra 30,673 · Analysis 20,764 ·
Data 19,200 · Topology 17,957 · CategoryTheory 15,847 · RingTheory 14,163.

**A local helper is mathematical development, not scaffolding**, and an earlier draft of this
document called it "auxiliary steps", which the measurements do not support: 89.71% have a distinct
proof body, 84.78% cite at least one premise at a median of 4, and their tactic profile is `rw`-led
where the solutions are `classical`-led (`[S41.thresholds]`). What IS true of them is narrower and
still worth knowing: 65,041 are `private`, so they can never be premises elsewhere, and their
subject label is their file's rather than their own.

## v5c — the premise-boundary repair (2026-09-25)

**Why.** Measured over the whole of v5b on node1, 2026-09-25: **22.5% of rows have a gold proof that
cites a premise-universe constant with no BASE slot** — FLT flagship solutions 57.8%, P2M helpers
28.9%, FLT definitions 5.6%, mathlib 8.1%. Such a name reaches the model as spelled-out vocabulary,
never as a pointer, so the row trains it to recall a library name rather than select from BASE; on
the `file` split, 70% of affected held-out rows have every missing name spelled out in some train
row, so held-out pass@k on FLT rewards recall. v5b's sufficiency guarantee holds only because the
ambient theory silently contains ~30k FLT theorems and definitions.

**Root cause, pinned.** `canon_v9/deps.jsonl` (v5b's deps) was resolved under
`premise_prefixes = (Mathlib., P2M.)` for P2M, and a boundary containing `Definitions.` for FLT's
Definitions source — each source under its own prefix plus mathlib. The rate, from
`deps_reresolve.py --arms` at `e250d58` over a 5% MODULE-hash draw (unit: declarations with a deps
record, n = 34,280), is the fraction whose re-resolved deps equal the recorded ones:

| source | n | `(Mathlib., P2M.)` | `+ Definitions.` | four-prefix union |
|---|---:|---:|---:|---:|
| flt_p2m | 23,095 | **0.766** | 0.625 | 0.594 |
| flt_definitions | 768 | 0.289 | **0.777** | 0.777 |
| mathlib | 8,956 | 0.908 | 0.908 | 0.908 |

(mathlib's 0.908 is the instrument's own ceiling, lexer against infotree.) The first sighting —
"8,460 declarations, 0.89 vs 0.625" — was a contiguous 600-line slice of `records.jsonl` under the
pre-`e250d58` resolver: a mechanism check, not a rate. So every `Theorems.*`/`Definitions.*`
citation from P2M resolved as AMBIENT. Secondary: same-module `private` helpers always resolve ambient
(`NameUniverse.is_premise` reads only public names), and 24,630 rows with NO deps record (mostly
`instance`s) are emitted with an empty BASE by `build.py`.

**The repair (maintainer, 2026-09-25: "option 2").** Patch `deps.jsonl` from an offline
re-resolution rather than re-elaborate: add the `Theorems`, `Definitions` and same-module `private`
classes (hand-checked real without exception); measure but do NOT patch the `Mathlib` class (about
half lexer noise); drop rows with no deps record. Same records, bank, geometry, splits rule and hold-out
as v5b; `corpus_id` moves through `deps_sha` and the `require_deps_record` fold.

**The instruments** (`scmd/data/premise_audit.py`, no Lean; each CLI is a thin driver):

| tool | question | cost |
|---|---|---|
| `tools/corpus/deps_reresolve.py` | what SHOULD each record's deps have been, by class — and (`--arms`) which boundary reproduces a recorded file | ~1 min over 9 GB, 16 workers |
| `tools/corpus/deps_patch.py` | apply chosen classes, refusing any addition the builder would drop the whole row for (unrenderable, position-impossible, over `k_max`) or that would take pointers from an existing dep (suffix collision); ledger by reason | minutes |
| `tools/corpus/cited_outside_base.py` | what the model is SHOWN: names still written in a shard's proofs, per library/role/class, test-split exposure; any shard (v2, v5b, v5c) | ~1 min at `--sample 20000` |
| `build --only-names` / `--require-deps-record` | a stratified mini build (a `--limit` prefix is one source on v5); drop the rows whose BASE nobody computed | — |
| atlas v3 columns | `n_resolved_outside_base`, `_flt`, `n_private_cited`, `has_patch` (+ joined `n_literal_outside_base`) in `atlas.sqlite` | part of the atlas pass |

And the guard that would have caught it: fused deps records now stamp `premise_prefixes`, and
`build` REFUSES a stamped deps file whose boundary differs from its own (an unstamped legacy file
warns).

**Sequence.** (1) full re-resolution + `--arms` re-confirmation; (2) patch + ledger; (3) a
stratified 5,000-name mini build pair, original vs patched + `--require-deps-record`, both audited —
**stop** if the patched side's FLT-class residual exceeds 0.5% of rows or refusals exceed 5% of
additions; (4) pre-register the v5c rows, build, atlas, audit, report.

### Phase 2, measured (node1, 2026-09-25, `a00dc73`)

**Re-resolution** (all 703,970 target declarations, 101 s). Additions by class, and the fraction the
elaborator's own `used_constants` confirms (rows with spans only — independent of the hand-check):

| class | rows gaining | names added | confirmed by `used_constants` |
|---|---:|---:|---:|
| `Theorems` | 40,955 | 86,683 | **0.994** |
| `Definitions` | 90,149 | 237,804 | **0.951** |
| same-module `private` | 53,710 | 135,963 | **0.963** |
| `Mathlib` (NOT patched) | 9,642 | 13,590 | 0.621 |

**Patch** (`deps_v5c.jsonl`, sha256 `a14416f9…`, byte-identical on re-run; 179 s at 16 workers):
146,281 declarations patched; 439,357 of 460,450 proposed additions accepted. **Refused 21,093
(4.58%)**: unrenderable 20,429 (13,187 `Definitions`, 7,242 `private` — no `pp_type` record and not
in the bank), over `k_max` 338, position-impossible 214, suffix collision 112. 3,834 accepted names
have no occurrence the label builder would point (a slot the proof does not write).

**The mini pair** (`mini_keep.txt`: 5,000 names, seed 20260925, stratified 1,000 flagship / 1,500
helpers / 1,500 mathlib / 500 definitions / 500 theorem shims; v5b's geometry; audited by
`cited_outside_base.py`, a LOWER bound; context borrowed from v5b's atlas by name):

| rows citing outside BASE | A: original deps (5,011 rows) | B: patched + `--require-deps-record` (4,859) |
|---|---:|---:|
| any class | 18.7% | **2.1%** |
| FLT boundary (`Theorems`/`Definitions`) | 11.5% | **0.3%** — gate <= 0.5%: PASS |
| same-module `private` | 5.3% | 0.7% |
| `Mathlib` (unpatched by decision) | 3.1% | 1.0% |
| flagship solutions, any class | 47.6% | 5.5% |

Refusals 4.58% against the 5% gate: PASS. **Residual**: 48 of mini_B's rows (0.99%) still spell a
patch-REFUSED constant (16 in the public classes); extrapolated by stratum to the full corpus, about
2,000 rows (0.3%) in the public classes and ~6,000 (~0.9%) with privates, bounded above by the
15,834 declarations carrying any refusal.

**HELD** before the full build (2026-09-25): the corpus-master session is putting the constitution
question — v5c's boundary comes from `--host node1-v5`, an unstamped deps file only warns, a refused
addition leaves its row emitted with the name spelled — to the maintainer. `build_v5c.sh v5c` is
written and not launched.

**A second defect the audit exposed, already in v5b — routed into v5c by the corpus-master session
the same day.** `in_base_unpointed` read 23% of rows: a premise that IS in BASE written out with no
pointer, which the model sees exactly as it sees a missing one. Two mechanisms, both in
`scmd/tok/align.py:dep_occurrences`: every FLT theorem shim writes `@_root_.P2MW…solution` and the
suffix map never strips `_root_.` (all 29,078 shims had their only premise spelled); and
generalised field notation on a constant (`Subgroup.mem_comap.mp`, `mul_eq_zero.mp`) lexes as one
dotted atom the suffix map cannot match. `build --pointer-rules v2` (`scmd.tok.align.POINTER_RULES`)
points both — `_root_.` and the projection stay as written text, the projection rule fires only when
`used_constants` charges the prefix's dep and not the whole dotted name, never on a local — and
folds `labels = dep_indexed_v2` into `corpus_id`. Re-measured on the same keep list (mini_B2,
`corpus_id fedef0cf…`, 530 `_root_` + 1,178 projection occurrences recovered):

| `in_base_unpointed` | A: original | B: patched | **B2: patched + v2** |
|---|---:|---:|---:|
| all rows | 23.1% | 23.9% | **3.8%** |
| theorem shims | 100% | 100% | **0%** |
| flagship solutions | 22.2% | 22.3% | 1.9% |
| P2M helpers | 12.8% | 13.3% | 1.4% |
| mathlib | 13.0% | 13.9% | 9.3% |

`render_exact_frac` over the same keep list (S5's pass, `scmd/tok/corpus.py:run`, now run at the
build's own `k_max` — it had rendered at the frozen 64 and counted every wider row an error):
**0.998818 / 0.998849 / 0.998849**, zero render errors; the same 5 proofs mismatch in all three arms,
the original deps included, so the residue is the v5 population's, not the patch's or v2's.

### Pointer rules v3 — the elaborator decides where it spoke (prototype, mini keep list only)

Approved design (corpus-master, 2026-09-25): `scmd/lean/ilean.py` reads the `.ilean` files the FLT
workspace's build wrote (`/data/scmd/lean/library-v4.33.1/flt` @ `aa2d8b34`, mathlib `db584cd6`;
lines 0-based, columns UTF-16 code units, privates mangled) and `tools/corpus/ilean_occurrences.py`
writes `occurrences.jsonl` — per `(module, declaration)`, each resolved reference inside the proof as
proof-relative codepoint offsets. `build --pointer-rules v3 --resolved-refs` lets a reference that
starts at an atom decide that atom; everywhere else the v2 text rules run.

**The gate first.** canon_v9 was extracted on GCP, the `.ilean`s built on node1 at the same pins. A
seeded 500-declaration sample across the four sources: **500/500 sources hash-identical** to the
records' `source_sha256`, **476/476 declaration ranges equal** after the line and UTF-16 shifts; the
24 names absent are 18 privates (stored mangled) and 6 generated declarations. Keep-list pass: 4,316
modules, 0 refused, all 5,012 declarations located; 119,063 references kept, and the ~13% of ranges
whose text is not a written form of their constant dropped — notation (`ℕ`→`Nat`, `.1`→`Prod.fst`,
scoped `GL`), which is not an identifier.

**Measured on the keep list** (`occurrences.jsonl` sha256 `e977b947…`, mini_B3 `corpus_id 00862f6a…`,
same 4,859 rows as B2):

| | B2 (v2) | B3 (v3) |
|---|---:|---:|
| `in_base_unpointed`, all rows | 3.7% | **0.3%** |
| … mathlib | 9.0% | **0.4%** |
| … flagship solutions | 1.9% | 0.7% |
| pointer occurrences (S5 pass) | 60,036 | **64,662** |
| `render_exact_frac` | 0.998849 | 0.998849 (0 errors; the same 5 `<unk>` rows) |
| [S15] uncertain occurrences left written | 269 | **83** |

Of v2's text-decided pointer occurrences, **98.9%** carry a reference at the same position and
**99.86%** of those agree on the constant; the 81 that disagree are the text rules mis-resolving
(`mul_smul` pointed at `Submodule.mul_smul` where Lean used `SemigroupAction.mul_smul`), which v3
corrects rather than follows. The uncertain residue does not fall to zero because 83 of those atoms
have no reference starting at them.

**Report-only, not patched: what the elaborator says BASE still lacks.** Counting the constants a
proof references — first pieces only, since a reference after a `.` is field notation §3.1(a)
excludes by design — that are premise-class and absent from the PATCHED deps: rows affected on the
keep list, `Mathlib` 896 / 5,012, `Definitions` 590, `Theorems` 123, private 93, `P2M` 43; mathlib
rows alone 172 / 1,500 (11.5%). The lexer audit's 2.0% was a lower bound and this is the exact one;
it includes the patch's own refusals (13,187 `Definitions` unrenderable corpus-wide) and names the
lexer never resolved. A patch drawn from these references instead of lexer atoms is the natural
successor to option 2, and goes to the maintainer with the v5c decision.

### Render before declaring ambient — the refused environment-only names (2026-09-25)

The maintainer's ruling (constitution amendment row 3 / Article 12): a corpus may DECLARE ambient
constants, but only what cannot be rendered is declared. The patch's 20,429 unrenderable refusals were
5,113 distinct constants with no `records.jsonl` row (1,356 public `Definitions`-class, 3,757 private
helpers). `tools/corpus/v5_bank.py` (S7b's defeq-verified ladder, per-chunk module scope) now also
opens EVERY private of a chunk's modules (`open private … from M`, measured to persist across REPL
commands) and refuses a printed `✝` by name. node1, 8 workers, `nice -n 10`, 48 chunks, **24 min**,
`/data/scmd/data/v5c/bank_v5c/` (with `REPORT.json`):

| class | names | rendered | failed | refused citations recovered |
|---|---:|---:|---:|---:|
| public (`Definitions`) | 1,356 | **1,330 (98.1%)** | 26 | 13,045 / 13,187 (98.9%) |
| private helpers | 3,757 | **3,618 (96.3%)** | 139 | 7,052 / 7,242 (97.4%) |

Rungs: root 3,555 · fix 851 · explicit 228 · analyzeI 199 · analyze 115. The **165 failures are the
declared-ambient candidates** (kinds: 79 other elaboration errors — mostly `invalid binder annotation`
and universe metavariables —, 41 no `#check` reply, 25 an inaccessible `✝` left, 17 `failed to
synthesize Fintype …`, 3 type mismatch); the largest by rows is
`AutomorphicForm.CuspidalSpectrum.toCuspSubcarrier_apply_coe` at 34. **Depth-2 edges:** 2,441 of the
3,618 rendered private slots name 3,745 OTHER privates of their module (2,943 distinct) — a view that
presents such a slot must also carry the privates its text names, or declare them.

### Design notes pending the maintainer (2026-09-25) — v5c is HELD on two rulings

**Held on:** (1) the depth-1 definition (BASE = the target's source references, minus a declared
ambient `A`; whether core Init/Std/Lean/Batteries stays ambient) and (2) pointers in the TARGET, which
conflict with two pre-registered items (`depgraph`'s S30 no-target→dep-edge rule, `gnn_no_target_dep_edge`,
and `objective._ptr_aux`'s "is this slot gold" auxiliary, which target pointers would leak). Ownership
decided by corpus-master: the **declaration database** (Article 12, one row per constant in the pinned
closure, type DAG and refs) is scmdb's (corpus-1); LeanDLLM builds the **views** — source text,
renderings, `.ilean` occurrences, tokenization, labels in target and proof, BASE = depth-1 minus
declared `A`, shards — joined by full name in the pinned environment with the base's `database_id`.

**Union of keep-list rows citing a constant outside the patched BASE** (by `.ilean`, first pieces,
mini_B3's 4,848 emitted rows): premise-class 1,145 (23.6%; flagship 50.1%, helpers 35.5%,
definitions 9.9%, mathlib 5.4%); core Init/Std/Lean/Batteries 1,602 (33.0%; mathlib 27.2%) — 470
distinct core constants, led by `rfl` 695 rows, `congrArg` 307, `Fin` 229, `Subtype.ext` 194,
`inferInstance` 163. The second number is the price of a syntax-only ambient.

**Depth-1 K** (distinct premise-class constants referenced in proof ∪ statement, minus the target;
p50 / p90 / p99 / max): ALL 7 / 33 / 96 / 171 (with core 8 / 36 / 105 / 180) against today's patched
BASE 2 / 17 / 68 / 136; flagship 25 / 73 / 141 / 171; theorem shims 14 / 35 / 75 / 102 (BASE 1
today — the statement IS the theorem); mathlib 3 / 9 / 23 / 56. **No row exceeds k_max 208**; against
64, 141 of 4,848 rows would (172 with core), nearly all flagship.

**Target labelling** (statement references carried into `target_text` by
`scmd.data.premise.from_source_with_map`): 19.0 references per row, 17.8 premise-class; 93.4% of rows
name at least one premise-class constant in the statement; 6.2 per row are not already in the proof's
references or deps (flagship 13.2, shims 16.9, mathlib 1.9). One token per reference SHORTENS `Lt`:
p50 76 → 71, p90 473 → 390, p99 2,966 → 2,403. Full corpus: 10,122,348 target references, 1,871 in
dropped parts (attributes, keyword, own name), 0 text mismatches.

**The shard-schema change for pointers in TARGET** (design only; a new manifest `labels` tag). MUST
change: `scmd/data/shard.py` `Example.check` (range-check target ids like the proof's);
`scmd/data/build.py` (build the target from `target_refs` — a target-side canonical text + labels);
**`scmd/data/assemble.py` (the per-epoch dep→slot remap `slot_of` is applied to the proof only — the
target needs the same remap or its pointers name the wrong slot; the highest-risk silent bug)**;
`scmd/data/ablate.py` `DepsRemoved` (expand target pointers) and `BaseShuffled` (remap them);
`scmd/model/encoder.py` (the target goes through `nn.Embedding(vocab_size)` — out of range at the
first batch; use `split_ptr_in_ids` plus the decoder's pointer input embedding over pooled slots,
shared by the AR arm); `scmd/model/objective.py` `_ptr_aux` (leak); `scmd/data/depgraph.py` (the S30
rule); `scmd/data/premise_audit.py` (decode with the sentinel); `tools/measure/pointer_mrr.py`,
`arch_bench.py` (leak / remap); tests `test_data_ablate.py:169-173`, `test_data_shard.py:131`. No
change: `write_shard`, `ShardReader`, collate, the eval verifier (builds the Lean statement from
records, never from shard ids), `render_proof`, the train loop and samplers. Meaning shift only:
`target_len` in shard_metrics / atlas / corpus_db / v5_filter. The assembly-time alternative (render
target pointers as the slot's randomised name tokens — no model change) violates ruling (ii), one
token per constant, and is recorded as the fallback only.

**Resume.** node1 artifacts and the exact commands are in `/data/scmd/handoff/corpus-2-2026-09-25.md`.

### Phase 3 — the mini gate, the rulings of 2026-09-28, and the freeze (node1)

**The 2026-09-27 mini gate was not green** (`/data/scmd/handoff/v5c-mini-gate-2026-09-27.md`). The
full build was held on four blockers.

1. **A duplicate-name deps collision.** `load_deps` keyed by full name and the last record won,
   while 1,351 names are declared in several FLT environments. 512 of them differ in their deps.
2. **Constants `.ilean` never records.** They were found to be of three kinds:
   - `inferInstanceAs` is builtin TERM SYNTAX at v4.33.1, not a constant reference; `.ilean` is
     right to record nothing.
   - Names inside `aesop (add ...)` and `grind [...]` arguments are resolved by the tactic itself.
   - Names in tactic branches that never ran (`first | rfl | simp [c]` after `rfl` closed the goal).
3. **C7's `n_resolved_not_in_deps == 0`, which failed by construction.** The deps rule excludes
   ambient, self, labels and continuation pieces on purpose, so a total of zero was never possible.
4. **A compliance suite that could not pass.** Article 5 read a key nothing writes, and most
   Article 1/2/3 offenders were false positives of the suite's own lexer.

**Repaired without a ruling** (`6831857`, `c6331e6`, `90c954e`, `ceab076`; corpus/constitution
`7c9928a`):
- `--deps-by-module`: the key `(module, full_name)` is unique over all 847,361 deps records and all
  703,970 blocks.
- The not-in-deps count split by class, both proof and target. Only `other` is bounded, at 0. The
  proof side in mini_E is 334 ambient, 255 label and 6 cont.
- Three instrument fixes:
  - `unpointed_gold_frac` counts target pointers;
  - the literal audit exempts the declaration's own name;
  - the database sidecars read a row's own deps record.
- The compliance bundle joins rows by ordinal and reads `deps_stamp` as Article 5's digest.
- The cross-source statement search now uses exact prefix filtering. On v5b, the rare/dense search
  it replaces took 108,320 s of a 119,841 s build. On 40,000 real statements it finds the same 151
  pairs in 1.8 s against 301.5 s.

**The maintainer's rulings, 2026-09-28.**
1. **Build now, and record compliance without judging it.** The suite's verdict is kept with its
   triage until the lexer is repaired on corpus/constitution. The lexer-independent rows stay gated.
2. **Refuse a row that names a constant only inside an `aesop`/`grind` argument no reference
   records.** Flag `--refuse-unrecorded-tactic-args`, counter `n_unrecorded_tactic_arg`. The flagged
   word must resolve, through the declaration's namespaces and opens, to a constant the corpus
   references.
3. **Disclose the two target-text defects and fix them in v5d.** See below: GAP-M2-032 and 033.

**Pre-registered before the build:** `[S43c]` at `508d056` (pre-registration row 38).

**The full build** (`/data/scmd/shards/corpus_v5c`, [m] node1 2026-09-28, code `508d056`): **697,393 rows**, `corpus_id d8edcd7502f2560e`, 3.60 h wall (v5b: 33.3 h, 30.1 h of it the cross-source search, now 56 s by prefix filtering). Of 703,970 blocks, 697,393 emitted and 6,577 refused, every one under its own counter:

| refusal | blocks |
|---|---:|
| `n_over_kmax` (over K_MAX) | 69 |
| `n_unrenderable_premise` (with a premise that has no type record) | 3,899 |
| `n_over_ly` (over Ly) | 12 |
| `n_over_lt` (over Lt) | 162 |
| `n_cross_source_loser` (declared by another source that owns the name) | 210 |
| `n_unk_refused` (carrying an <unk> the tokenizer cannot represent) | 2,038 |
| `n_target_no_source` (with no source statement to carry target pointers) | 1 |
| `n_unrecorded_tactic_arg` (naming a constant only inside an aesop/grind argument no reference records) | 186 |

| `[S43c]` row | measured | target | verdict |
|---|---|---|---|
| `v5c.accounting_identity` | {"n_blocks": 703970, "n_dropped": 6577, "n_emitted": 697393} | n_blocks == n_emitted + n_dropped (every refusal itemised, Article 7) | PASS |
| `v5c.sufficiency_frac` | 1 | >= 1.0 | PASS |
| `v5c.leakage_count` | 0 | <= 0 | PASS |
| `v5c.unk_rows` | 0 | <= 0 | PASS |
| `v5c.max_base_k` | 208 | <= 208 | PASS |
| `v5c.target_pointers` | 6666982 | >= 1 | PASS |
| `v5c.resolved_not_in_deps_other` | 0 | <= 0 | PASS |
| `v5c.target_ref_unslotted_other` | 0 | <= 0 | PASS |
| `v5c.rows_outside_base_flt_frac` | 5.2e-05 | <= 0.005 | PASS |
| `v5c.rows_outside_base_private_frac` | 7e-05 | <= 0.005 | PASS |
| `v5c.frozen_eval_population_leak` | 0 | <= 0 | PASS |
| `v5c.compliance_red_articles` | ["1", "2", "3", "4"] | report-only (maintainer 2026-09-28; C6 wanted a subset of ['4']; red outside it: ['1', '2' | report-only |
| `v5c.rows_outside_base_frac` | 0.003364 | report-only: every class, instrument false positives included ([S43c.thresholds]) | report-only |
| `v5c.unpointed_gold_frac` | 0.001568 | report-only: gold slots no proof OR target pointer names | report-only |
| `v5c.unpointed_gold_frac_proof_only` | 0.371222 | report-only: the pre-v5c definition (proof pointers alone) | report-only |
| `v5c.target_pointer_rows_frac` | 0.942804 | report-only: rows whose TARGET carries at least one pointer | report-only |
| `v5c.resolved_not_in_deps_by_class` | {"ambient": 23173, "cont": 266, "label": 35166, "self": 1624} | report-only: the by-design classes (ambient, self, label) | report-only |
| `v5c.rows_vs_v5b` | 0.998078 | report-only: v5c rows over corpus_v5b's 698,736 | report-only |

**The lexer audit** (a lower bound; `tools/corpus/cited_outside_base.py --records --deps`): 2,346 of 697,393 rows name a premise-universe constant outside BASE (0.34%, against v5b's 22.5% by record re-resolution and 10.0% by this audit's exact-name rule); FLT classes 36 rows, private 49.

**Compliance, recorded not judged:** 16 tests, 8 failed, red Articles ['1', '2', '3', '4'] (term half ['3']); Articles 5, 6 and 9 green. The full bundle gives the mini gate's verdict row for row, which is C7's consistency check. GAP-M2-035.

**Disclosed, fixed in v5d** (maintainer, 2026-09-28): the statement carries proof text in 9,432 rows (GAP-M2-032, heuristic rule; 5,118 of them with a remaining proof under 40 characters), and the target keeps the declaration keyword and written name in 16,229 rows (GAP-M2-033). Constants in tactic branches Lean never ran stay spelled out (GAP-M2-034, inside the report-only audit rate).

**`[S43c]` is EMITTED GREEN** (`reports/S43c-M2-dataset.md`, evidence `33a8529702c76859`,
session `2026-09-28T130435Z-node1`, tiers unit/cpu/measure: 4,589 passed, 0 failed). Every gated row
passes. The build's own `[S21]` judgement is still RED on `near_dup_frac` 0.345029 and
`cross_library_dup_frac` 0.088272, the two rows every v5 build fails (GAP-M2-029). `[S43c]` carries
both as report-only companions with that verdict attached, exactly as `[S43]` does.

**The database** (C5/C7; `/data/scmd/shards/corpus_v5c/atlas.sqlite`, 3.0 GB):
- `tools/measure/corpus_atlas.py`: 849,937 declarations, deps keyed by module, output at
  `/data/scmd/data/atlas/v5c`.
- `tools/corpus/shard_metrics.py --join exact`: 697,393 rows joined by `prov`, 0 unjoined.
  107 columns, including `n_literal_outside_base` from the audit.
- The `ref` table: 21,840,686 `.ilean` references (proof and statement, with their first-piece
  flags). 0 occurrence lines lack an atlas row.
- The `surplus` join slot (kernel-term references from scmd-bench's FLT declaration base, plan E) is
  EMPTY. That build stopped at its `roundtrip` stage (`scmd-export verify` segfault,
  `/data/scmd-bench/flt-base-build.log`), and an unverified base is not joined.

**What v5c does not claim.**
- The compliance suite's verdict is a record (GAP-M2-035), not a pass.
- The two target-text defects and the never-run tactic branches stay in the corpus (GAP-M2-032, 033,
  034), counted.
- Canonical locals (Article 4) are v5d's by ruling 6.

## Beyond v5c — the sources the 5x target needs

*(This heading read "v5c and beyond" until 2026-09-25, when the maintainer gave the name v5c to the
premise-boundary repair above; the acquisition plan below is unchanged.)*

**The maintainer's target (2026-09-20) is 5x corpus_v2 = 964,180 examples.** v5b's wide geometry is
the last lever the sources on hand can pull; the rest is acquisition, and it was sized on
2026-09-20 rather than estimated.

`reservoir_cohort.py --toolchain-prefix leanprover/lean4:v4.33` over the Reservoir index: 227
packages known to build at some v4.33, **118 at exactly `v4.33.1`** — corpus_v5's own toolchain, so
one REPL binary serves all of them — of which 91 build AS COMMITTED. `source_audit.py` cloned and
counted all 91 (0 failed); `source_admit.py` applied S19's rubric: **28 admitted, 63 rejected**,
232,617 usable proof declarations, none of them mathlib (mathlib's own Reservoir entry is built at
v4.33.0-rc2 and is not in this cohort — which crashed the admission pass on a division by
mathlib's count until it was guarded).

**One repository is 43% of that yield and is worth nothing — see WR-133.**
`jcreedcmu/Noperthedron` contributes 101,064 proof declarations, 100,254 of them generated
one-liners (`private theorem r_872814 : RangeOk getRow 975329 872814 872878 := by decide +kernel`,
307 files under `KernelCaseAnalysis/Gen/`), private, premise-free and dropped by the degenerate
screen. The corrected figure is **27 repositories, 131,553 usable proof declarations**, the largest
being linglib 29,772, QuantumAlg 26,897, kolmogorov_complexity 13,137, VCVio 7,360, ix 6,866,
formal_conjectures 5,997, Foundation 5,526, GameTheory 5,292, CompPoly 5,142, Arklib 5,060.

| lever | examples | running total | x v2 |
|---|---:|---:|---:|
| v5a (built) | 558,478 | 558,478 | 2.90 |
| v5b, wide geometry | *measuring* | ~690,000 | ~3.6 |
| + 27 v4.33.1 sources | ~125,000 | ~815,000 | ~4.2 |
| + the 4 negative controls S19 found are corpora (con-nf, equational_theories, analysis, formal-conjectures) | ~14,000 | ~829,000 | ~4.3 |
| **remaining to 5x** | **~135,000** | 964,180 | 5.00 |

The last ~135,000 has three candidates and each is a decision, not a task: **(a)** re-extract with a
wider TARGET population — `def`/`abbrev`/`instance` blocks have NO deps rows today because the
extraction ran `--population source_keyword`, so this is a REPL pass, not a filter, and it changes
what a training example IS; **(b)** `openai/NavierStokesAndEuler` at v4.34.0-rc2, deferred at the
pin decision, which needs a port or a third toolchain; **(c)** the 27 candidates at v4.33.0 /
v4.33.0-rc1 / v4.33.0-rc2, which are a toolchain minor away and would need their own REPL.

**The acquisition cost is the mathlib builds, not the clones.** Each source is its own workspace at
its own manifest revision, and mathlib from source at v4.33.1 measured 1,847 s once. 27 sources
sharing few revisions is the cheap case and 27 distinct revisions is ~14 CPU-hours before a single
theorem is extracted — which is what `acquire.py --skip-build` exists to price.
