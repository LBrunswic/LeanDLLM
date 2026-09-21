> **RETIRED 2026-09-11 — corpus_v4 IS DROPPED BY EXECUTIVE DECISION. corpus_v5 AND ITS VARIANTS
> TAKE OVER.**
>
> **Nothing below is withdrawn and nothing is retracted.** This document audits a thread, and its
> central finding — *"corpus_v4 does not exist as an artifact"* — is why the retirement is clean:
> there is no shard, no `corpus_id`, no gate stanza, no report row and no `[m]` figure anywhere in
> the project that depends on corpus_v4. `grep corpus_v4 config/gates.toml` returns nothing and
> `$data_root/shards/corpus_v4*` does not exist, both checked on the day of retirement. So no
> threshold moves, no report is re-emitted, and no measurement changes: what ends is a plan, not a
> result. The readiness findings below stay true of the corpus they were measured on and are the
> reason this file is kept rather than deleted.
>
> **What is NOT claimed.** corpus_v4 was not built and then rejected — it was never built, so this
> is not evidence that a quality-screened corpus fails. The question it was to answer is still open
> and is inherited rather than closed: `doc/corpus-quality-criteria.md` §6 asks for *"two matched
> pilot-40M arms differing only in corpus composition, scored on the ambient-complement stratum at
> pass@32"*, and that experiment has still never been run. The measured inputs for it survive and
> are re-usable — the `zero_gold ∪ single_atom` union is **31.54% of corpus_v2's rows but only
> 12.29% of its supervised proof tokens** (32.98% and 13.47% over the trained three-way
> intersection), measured 2026-09-07 with `tools/measure/example_quality.py`, so the screen is much
> cheaper in supervision than in rows.
>
> **What supersedes it: corpus_v5, and its pre-registration is `plan/P16-corpus-v5/gates.md`.**
> corpus_v5 is **P16, stages [S40]-[S43]**, with the v5 pilot at P17/[S44]; the four stanzas are in
> `config/gates.toml`. The plan tree is the durable address and is what this line points at rather
> than any single document. Nothing about v5's composition, admission rule, source set or schedule
> is recorded HERE — that belongs to P16 and inventing a successor's design in its predecessor's
> retirement note is the unsourced-claim move this project refuses. (Two things a reader would most
> likely have guessed are in fact false, which is the argument for the restraint: v5's zero-gold
> population behaves differently from corpus_v2's, and its module count is not its target count.)
>
> **Consequence for the 2026-09-07 six-card round.** corpus_v4 was arm F of that round's plan and
> is dropped rather than deferred; the card it would have taken went to a second seed of the
> corpus_v3 contrast, which is the same question (does corpus composition move the ambient
> complement) asked with a corpus that exists.

# corpus_v4 — a readiness audit

**2026-08-22 · HEAD `3ac2bd3` · host node1 · corpus_v2 `9831f3a0501bc66a` · corpus_v3
`4495a6dfe922184d` · instruments `tools/measure/example_quality.py`, `tools/scoreboard.py verify`**

**This document audits and does not decide.** It moves no threshold, no ledger entry and no constant.
Every figure is either re-derived live on node1 with the command shown, or quoted from a named
artifact with its path. Where a figure disagrees with a committed document, both are given and the
disagreement is the finding.

**What it audits.** The maintainer asked for a full audit of corpus_v4 and a path to its freeze. The
first thing the audit has to report is that **corpus_v4 does not exist as an artifact**, so what is
audited is the *readiness of the thread that would build it*: whether its criteria are warranted,
whether its instruments hold, whether its prerequisite decisions are executable, and what stands
between it and a shard that can legitimately be frozen.

**Baseline established first:** `python tools/scoreboard.py verify` → **EXIT=0**, three expected
stale-gate warnings (S16 `epochs_per_day`, S7b, S8b), 28 reports re-derived. Nothing in this audit
changed that; it is re-run at the end of every repair.

---

## 1 · corpus_v4 does not exist, and that is the first finding

Stated once with its commands so the next session does not re-derive it.

| checked | result |
|---|---|
| `ls /data/scmd/shards/` | `corpus_v1 corpus_v2 corpus_v2_ms16ks_d8 corpus_v2_ms16ks_tele corpus_v2_ms32k corpus_v2ref corpus_v2s corpus_v3 corpus_v3_pilot corpus_v3_probe_v2bank` — **no `corpus_v4`** |
| `ls /data/scmd/corpus/` | `canon_v1 deps_v2 deps_v3 deps_v3b deps_v3n_ctrl extract_v2 extract_v3 hypo_v1 sigkeys_v1 v3c v3d` — **no `deps_v4`** |
| `grep -n '^\[S[0-9]' config/gates.toml` | stages run S0…**S31**; no v4 block |
| pre-registration table | rows 1…**30**; no v4 row |
| `ls plan/` | P0…P14; **no `P*-v4*` phase** |
| `grep -rn corpus_v4 . --exclude-dir=.git --exclude-dir=references` | **3 hits, all `doc/` prose** |

What exists is a design thread across four documents — `doc/corpus-quality-criteria.md` (C1–C7, C2′,
proposals P1–P7), `doc/deps-v4-escalation.md` (GAP-RUNS-009's four options and the 2026-08-21 run),
`doc/gold-control-ceiling.md` (C2′'s source) and `doc/corpus-review-2026-08-19.md` (A1–A15 and eleven
fragility entries). The thread is substantial and, as §2 finds, largely sound. What it is not is a
plan: it names a phase that does not exist and an experiment that does not exist (§6).

---

## 2 · The criteria are warranted — every calibration figure reproduces

Re-run live, both shards, ~15 s total:

```bash
python tools/measure/example_quality.py --shard corpus_v3
python tools/measure/example_quality.py --shard corpus_v2 \
    --records /data/scmd/corpus/extract_v2/records.jsonl \
    --deps    /data/scmd/corpus/deps_v3/deps.jsonl
```

**All eight corpus_v2 calibration figures reproduce exactly** — the set
`doc/corpus-quality-criteria.md` §2 claims are independently reproduced by prior instruments:

| figure | claimed | re-derived |
|---|---:|---:|
| `gold_slots` | 429,538 | **429,538** |
| `zero_gold` | 60,746 | **60,746** |
| `no_deps_record` | 13,926 | **13,926** |
| `zero_gold_genuine` | 46,820 | **46,820** |
| `rows_with_slots_but_no_pointer` | 4,620 | **4,620** |
| `unpointed_gold_slots` | 19,748 | **19,748** |
| `slots_at_cap` | 13,801 | **13,801** |
| `rows_with_a_capped_slot` | 11,308 | **11,308** |

Every corpus_v3 figure in that document's §4 table reproduces too — 257,349 rows, zero-gold 76,870,
`no_deps_record` 16,842, `is_instance` 16,838, single-atom 24,875, unpointed 87,926/616,881 =
0.142533, `unk_rows` 1,779, `unk_in_proof` 818. The C2′ population identity holds
(`instance_with_a_deps_record` 1, `no_deps_record_not_instance` 5 on v3; 0 and 1 on v2).

**The instrument's provenance discipline is real, and it is the model the other five should copy.**
On corpus_v3 it reports `records_provenance: sha-matched d3cacad4e51ada7f`; on corpus_v2 it reports
`UNVERIFIED: shard manifest records no sha` and names the only candidate rather than guessing. That
is the direct fix for the defect §8 of the 2026-08-19 review found in five shipped instruments — and
those five still do not have it (§3, A11).

### 2.1 · One figure is shard-dependent and the document does not say which shard it quotes

`doc/corpus-quality-criteria.md` §3 gives the C1 proxy's calibration as precision **0.6032**, recall
0.7170, TP/FP 38/25, FN 15, and carries it through P5 and §"The 65% does NOT depend on C1's proxy
accuracy". Re-derived:

| shard measured | proxy positives in the 200-target universe | TP | FP | precision |
|---|---:|---:|---:|---:|
| corpus_v2 | 63 | 38 | 25 | **0.6032** |
| corpus_v3 | 62 | 38 | 24 | **0.6129** |

The 0.6032 is corpus_v2's. The proxy is `single_atom_proof OR zero_gold` evaluated over *the shard
being measured*, so it necessarily moves with the shard, and a v4 will produce a third value. **Not
an error — a missing qualifier**, and it matters because P5's whole justification is "precision 0.60
is too noisy to cap on". Whatever v4 quotes must name its shard.

### 2.2 · C7 is honest about being unusable, and that reproduces too

`template_family_ge_min` fires on 16,054 corpus_v2 rows (8.3%) and **18,850** on corpus_v3 — and
corpus_v2 is mathlib alone, which is the document's own argument that the flag measures "belongs to a
large name family" rather than "is a template instance". Re-derived and unchanged. C7 correctly
proposes no cap.

---

## 3 · Not one of the fifteen proposed actions has landed

`doc/corpus-review-2026-08-19.md` §10 proposed A1–A15 three days ago. Checked individually at HEAD:

| # | action | landed? | evidence at HEAD |
|---|---|---|---|
| A1 | shard-aware corpus-input route | **no** | `scmd/data/cli.py:582` still resolves through `ARTIFACT_DIRS` only; ten callers |
| A2 | preflight re-hashes the three inputs | **no** | `cmd_corpus_preflight` (`scmd/train/cli.py:627`) checks `ambient_version` only — one `sha` reference in the whole file |
| A3 | the `<unk>` decision | *decision* | open — D2 below |
| A4 | `<unk>` counter in `BuildStats` | **no** | `BuildStats` (`scmd/data/build.py:70`) has eleven drop counters, `unk` occurs 0 times |
| A5 | the binder demotion | **no** | `scmd/tok/align.py:429` still has no carve-out; `_BINDER_STOP` (`scmd/lean/deps.py:639`) still dead, one hit in the tree, its own definition |
| A6 | a pointer-coverage row in `[S21]`/`[S22]` | **no** | `unpointed` occurs 0 times in `config/gates.toml` |
| A7 | yield rule on trainable rows | *decision* | open — D3 |
| A8 | score the `temporal` split or record why not | *decision* | open |
| A9 | `--no-renames` re-decision | *decision* | open — D4 |
| A10 | near-dup over all three splits | **no** | `scmd/data/cli.py:2288,2295` both still `near_duplicate_pairs(splits[0], …)` |
| A11 | the five instruments refuse on sha mismatch | **no** | `ambient_baseline.py`, `gold_render_check.py`, `holdout_contamination.py`, `premise_frequency.py`, `missing_gold.py` — each calls `_corpus_inputs` twice and contains **0** sha references; `example_quality.py` contains 9 |
| A12 | `env-names` refusal reader-side | **no** | no reader-side guard found |
| A13 | three literal report strings | **no** | `scmd/data/cli.py:2472-2476` still prints `0.928`/`7.2%`/`0.965`/`3.5%` and the interpolated holdout count; `:2664` still prints "243 missing" |
| A14 | the "9 duplicate declaration names" figure | **no** | `CLAUDE.md:88` unchanged |
| A15 | GAP-M4-002's headline | **no** | `reports/gaps/S17.json` still `open-measured-at-S17` with the corpus_v2 4.60% headline and the claim *"The fixture pin keeps the numbers from regressing silently meanwhile"*, which the 2026-08-19 review disproved |

**Eleven code/record items, zero landed.** That is not a criticism of the intervening three days —
they went to the S27/S29/S18 emissions, the WL campaign pre-registration and the merge, all of which
`WORK_REVIEW.md`'s seventeenth edition documents. It is a statement about what a v4 build would
inherit if it started today: **A5 in particular means a v4 corpus would freeze the same 3.1× pointer
regression into new arrays**, and it is the cheapest item on the list.

---

## 4 · The `deps_v4` decision is not executable at HEAD, and both blockers verify

`doc/deps-v4-escalation.md` §7 names two. Both reproduce.

### 4.1 · §7.1 — the boundary trap, confirmed and now quantified

`cmd_resolve_deps` takes the premise boundary as the **union over sources**, deliberately and with
the reasoning written out (`scmd/lean/cli.py:1193-1198`):

> The premise boundary is the UNION over sources — `cfg.lean.premise_prefixes`, NOT the selected
> source's alone … `--source` narrows which FILES are resolved; **it must not narrow the BOUNDARY**.

Live on node1 at HEAD:

```
premise_prefixes: ('Mathlib.', 'Batteries.', 'AddCombi.', 'Algolean.', …)   n = 79
```

`deps_v3` was resolved against `('Mathlib.',)`. `1113108` deleted `config/hosts/node1-v3.toml` and
folded all 79 `[[lean.sources]]` into `config/hosts/node1.toml`, and **`config/hosts/` now contains
exactly two files**, neither of which expresses a narrow boundary. There is **no `--boundary` flag** —
`premise_prefixes` occurs three times in `scmd/lean/cli.py` and never as an argument. So a
`deps_v4` pass run today widens the population *and* the boundary in one artifact, which is exactly
the collision `plan/P10-corpus/caveats.md` §16 exists to prevent.

**The escalation document's own amendment is right that this does not block the pre-flight** —
`cmd_gold_fixtures` (`:243`) and `cmd_s3_measure` (`:368`) call `NameUniverse.load(names)` with the
`DEFAULT_PREMISE_PREFIXES = ("Mathlib.",)` default, and only `cmd_resolve_deps` reads config. That
distinction is confirmed and it is why option (d) was executable. It does not extend to the pass.

**What is new here: the same trap has a second exit, and it lands on comparability.** `corpus_id`
folds `ambient_version_of(cfg.lean.premise_prefixes)` (`scmd/data/cli.py:2141`), and
`ambient_version_of` is `1 if tuple(premise_prefixes) == DEFAULT_PREMISE_PREFIXES else 2`
(`scmd/lean/ambient.py:112`). With node1's config now carrying 79 prefixes, **every corpus built on
node1 at HEAD is `ambient_version = 2`.** `doc/corpus-quality-criteria.md` §1 offers as a live design
choice that *"any v4 that keeps `ambient_version = 1` can be compared to corpus_v2's accumulated
evidence"*. **That option is not reachable from any committed host config.** It is not lost — it needs
a config or a flag — but it is currently an option the document offers and the tree cannot supply.

*Checked and NOT a finding:* `[S20]`'s `corpus.legacy_ids_stable` and `corpus.v2_reverify_exit` are
unaffected. `tools/measure/corpus_plumbing.py:107-125` re-derives both legacy ids "with no `sources`
argument and with the explicit one-source list", constructing that list programmatically rather than
reading the host config, and `v2_reverify_exit` is `scoreboard.py verify` over the committed reports.
The retirement of `node1-v3.toml` does not strand either row. This was investigated as a suspected
finding and is recorded as cleared, because the next reader will suspect it too.

### 4.2 · §7.2 — the control tool cannot express the control, confirmed line by line

`tools/corpus/deps_boundary_control.py` (4,339 bytes, unchanged since 2026-08-11):

- `:62` `both = set(old) & set(new)` · `:63` `only_new = set(new) - set(old)` — and
  **`set(old) - set(new)` appears nowhere in the file.** A pass that silently dropped declarations
  prints `CONTROL: PASS`.
- it never asserts *what* the additions are;
- `--out`/JSON: none — the tool prints and returns;
- **`grep -rln deps_boundary_control tests/` returns nothing. There is no unit test.**

The pre-registered control is *"every declaration present in `deps_v3` must have an IDENTICAL dep set
in `deps_v4`, and a single mismatch stops the pass"*. The tool can express neither half of that.

**Consequence for the plan: the control must be written before the pass, not after**, and it is a
prerequisite of every branch of D1 that runs a pass — which is (a) and (c).

---

## 5 · The `corpus_id` identity hole reproduces, including both published digests

Re-derived live rather than quoted:

| declared set widened | digest | `ambient_version` |
|---|---|---:|
| *(unmodified)* | **`0d7206a64be4000c`** | 1 |
| `automation` += `polyrith` | **`7104aa3021d3be6d`** | **1** |
| `premise_module_prefixes` += `Batteries.` | **`69fa93c8c75274c5`** | **2** |

Both non-trivial digests reproduce byte-identically to the values
`doc/corpus-quality-criteria.md` publishes. `AmbientTheory` has seven fields, five of them declared
sets; `corpus_id` folds the **integer**, which is a function of one of the five. So four of five sets
can change while every id produced still claims version 1.

This is not an active bug — the digest is test-pinned in three places and goes red on an edit, which
is the guard working. It is a **sequencing hazard for v4**: whoever re-pins the digest in order to
proceed has nothing left stopping the published id from claiming version 1. If v4 touches
`automation`, `structural`, `keywords` or `axioms`, the re-pin commit is the decision point.

---

## 6 · Two things the thread rests on do not exist

**`W4` — the controlled pair.** `doc/corpus-quality-criteria.md:510` conditions *every* proposed cap
on it:

> Each needs pre-registration in `config/gates.toml` **before** a v4 shard exists, and each needs the
> W4 controlled pair to say whether it helps at all.

`grep -rn 'W[1-5]\b' --include=*.md --include=*.toml` over the tree excluding `references/` returns
**exactly one hit: that sentence.** There is no W-series, no W4, no queue file, no gate. The
document's own §6 states the gap plainly — *"Nothing in this project has ever shown that corpus
composition changes a downstream number"* — and then names the instrument that would fix it by a
label that appears nowhere else. **A criteria document whose validation instrument is a dangling
reference is a finding, not a footnote**, and it is the single biggest gap between the thread and a
defensible freeze.

**"the v4 plan."** Cited twice (`:502`, `:537`) as though it were a document. No `plan/P*-v4*`
directory exists; `plan/plan.md`'s phase table ends at P14.

**And the guard that would have caught the first one is vacuous.** `[S32]` will declare
`required_measurements`, and the test that is supposed to make that safe —
`test_every_gate_with_required_measurements_is_satisfiable`
(`tests/unit/test_harness_report.py:722`) — asserts only:

```python
assert all(isinstance(k, str) and "." in k for k in keys), \
    f"{s}: measurement keys should be dotted, got {keys}"
```

It checks that a key contains a dot. It cannot detect a key with no producer, which is WR-79's
durable half and WR-121's finding against `[S31]`. **Any `[S32]` written under this guard can declare
its own decision rule and never notice that nothing computes it.** Strengthening it is a
prerequisite of Phase 2, not a nice-to-have.

---

## 7 · The yield arithmetic — what the proposed screens actually cost

**This is new. No document in the thread computes it, and it changes one of D1's options.**

Computed from `example_quality.py --rows`, per row, over both shards:

```
v3 emitted            257,349   x1.3345 vs corpus_v2's 192,836
[S21] yield_refuse_below = 1.25  ->  needs 241,045
```

| screen applied as a filter | rows kept | × vs corpus_v2 | against `yield_refuse_below = 1.25` |
|---|---:|---:|---|
| P2 alone — refuse `<unk>` | 255,570 | **1.3253** | **PASSES** |
| P2 + P3-as-exclusion — drop the no-deps-record class | 239,285 | **1.2409** | **REFUSED** |
| P2 + P1-as-filter — drop {zero-gold ∪ single-atom} | 179,381 | **0.9302** | **REFUSED**, and *smaller than corpus_v2* |

Three readings, and the second is the one that changes a decision.

1. **P2 as a hard refusal is affordable.** Refusing every `<unk>`-bearing row costs 1,779 rows =
   0.69% and still clears the bar at ×1.3253. So **the cheap branch of D2 does not break the yield
   rule** — a tokenizer retrain can be chosen for its own merits, not forced by arithmetic.
2. **`doc/deps-v4-escalation.md` §9 prices option (b) — "drop the rows" — as cost `free`. It is not
   free: it lands at ×1.2409, which REFUSES the freeze**, 1,760 rows short of the bar. That converts
   (b) from the safe fallback into the option that cannot be taken without also moving a
   pre-registered threshold — the move WR-20 refuses. *(Conditional, and the condition is stated:
   `yield_refuse_below` is `[S21]`'s with `yield_baseline_examples = 192836` pinned explicitly, so it
   binds v4 only if v4 carries it forward against the same baseline. If v4's baseline is corpus_v3
   instead, ×1.25 needs 321,687 and no screen-based v4 reaches it from v3's material at all — the
   growth would have to come from new sources or from the P3 repair.)*
3. **P1 as a filter is catastrophic and the criteria document is right to forbid it** — ×0.9302, a
   corpus *smaller than corpus_v2*. The rule *"a criterion is a stratification axis and a cap, never
   a filter"* was argued from GAP-RUNS-006's ledger clause; this is the arithmetic that independently
   compels it.

**And P3 is confirmed to be a repair rather than a screen, by construction.** Of corpus_v3's 16,842
no-deps-record rows, **16,842 — all of them — are inside the P1 union**, because a row with no deps
record is zero-gold by definition. So P3 as an exclusion removes nothing P1 does not already cover,
while P3 as a *repair* moves those rows out of the union: 76,967 → **60,125 (23.36%)**, reproducing
the escalation document's 29.87% → 23.33% to within the atom-not-zero-gold residue. The two framings
are the same action seen from opposite sides, exactly as `doc/corpus-quality-criteria.md` §C2′ says.

---

## 8 · The v4 readiness register

One row per obligation. **Blocking** means a v4 shard frozen without it carries a defect this project
already knows about.

| # | obligation | kind | blocking? | cost | state |
|---|---|---|---|---|---|
| V1 | repair the binder demotion (A5) | code | **yes** — freezes the 3.1× regression into new arrays | ~3 h + rebuild | Phase 1 R1 |
| V2 | shard-aware corpus-input route (A1/A2) | code | for the v4 *pilot*, not the build | ~5 h | Phase 1 R2 |
| V3 | `<unk>` counter + emitted-array scan (A4) | code | no — observability | ~1 h | Phase 1 R3 |
| V4 | near-dup over all three splits (A10) | code | **yes** — 79.08% of the held-out population unchecked | ~2 h | Phase 1 R4 |
| V5 | five instruments refuse on sha mismatch (A11) | code | **yes** — no v4 measurement is trustworthy without it | ~2 h | Phase 1 R5 |
| V6 | make the `required_measurements` guard real (§6) | code | **yes** — `[S32]` is unsafe under a vacuous guard | ~2 h | Phase 1 R7 |
| V7 | the `deps_v4` boundary route (§4.1) | code | only if D1 runs a pass | ~3 h | after D1 |
| V8 | the `deps_v4` control, with a unit test (§4.2) | code | only if D1 runs a pass | ~4 h | after D1 |
| V9 | record corrections A13/A14/A15 | record | no | ~2 h | Phase 1 R6 |
| V10 | `[S32]` pre-registration | pre-reg | **yes** — the window closes when the shard exists | ~4 h + approval | Phase 2 |
| V11 | define W4, or record that the caps ship unvalidated (§6) | pre-reg | **yes** | design | Phase 2 |
| V12 | `ambient_version` reachability for v4 (§4.1) | decision | **yes** if comparability with v2 is wanted | config | D5 *(new)* |
| D1 | the `deps_v4` / GAP-RUNS-009 branch | decision | **yes** | — | maintainer |
| D2 | `<unk>` — retrain vs refuse | decision | **yes** | — | maintainer, now priced (§7) |
| D3 | yield rule on trainable rows (A7) | decision | no | — | maintainer |
| D4 | `--no-renames` (A9) | decision | no | — | maintainer |

**D5 is new and is this audit's**: whether v4 must be reachable at `ambient_version = 1`. §4.1 shows
no committed host config can produce it, and `doc/corpus-quality-criteria.md` §1 treats it as an
available choice. Either a narrow-boundary route is built, or that paragraph is corrected.

### What the maintainer's two deferred decisions now have that they did not

- **D1.** (d) is spent at **0.9637**; (c) alone reaches **0.9845, not 1.000** and needs a
  dot-notation repair that does not exist; the `K_MAX` exposure is **measured at zero**, refuting §6's
  7.2% estimate and removing one reason to prefer (b); and **(b) is not free — it refuses the yield
  gate at ×1.2409** (§7). Both §7.1 and §7.2 must be built before (a) or (c) can run.
- **D2.** Refusing `<unk>` rows costs 0.69% and clears the yield bar at ×1.3253 (§7), so the retrain
  is a quality decision rather than a forced one.

---

## 9 · Fragility register — delta since 2026-08-19

FR-1…FR-11 were established three days ago by mutation testing. None of the code they name has
changed (§3: zero of eleven code items landed), so **all eleven stand verbatim**. Two move:

- **FR-2 · `align.py`'s binder demotion — *the live one*.** Retired by Phase 1 R1 if the repair
  lands; the guard R1 adds (a test that opens a real shard) is what makes it stay retired, since
  `tests/unit/test_missing_gold.py:169-186` asserts literals from a committed dictionary and never
  opens a shard, which is why it was green through the entire 3.1× regression.
- **FR-12 · the `required_measurements` guard, NEW.** `test_every_gate_with_required_measurements_is_satisfiable`
  cannot fail for the reason it exists. *Guarded by:* nothing — the test named for this is the one
  that is vacuous. *Blast radius:* every future stage block, `[S32]` included.

---

## 10 · Method, and what would falsify this

Every measurement in §2, §4, §5 and §7 was re-executed on node1 at `3ac2bd3` with the command shown;
none is quoted from a prior document without re-derivation. §3's table was established by reading the
code at each cited `file:line`, not by reading commit messages. §7 is computed from
`example_quality.py --rows`' per-row vectors, and it is the only section producing figures that
appear in no prior document — falsify it by re-running the two `--rows` passes and recomputing the
three masks.

**One suspected finding was investigated and cleared** (§4.1, on `[S20]`'s rows), and it is recorded
rather than dropped because the next reader will suspect the same thing.

**What this audit did not do.** It ran no Lean, no REPL and no GPU — the card is `s28-pilot40m-repro`'s
until 2026-08-26 — so C2′'s rate is still unmeasured on corpus_v3, exactly as
`doc/corpus-quality-criteria.md` says. It did not price the `deps_v4` pass beyond that document's own
2.75–3.0 h band. And it takes no decision: D1 through D5 are the maintainer's.

---

## 11 · AMENDMENT, same day — what Phase 1 landed, and the two findings it produced

*Appended rather than rewritten. §1–§10 are the audit as measured at `3ac2bd3` and are left
unedited; this section is what happened next, at `cb5227a…385b7a2`. §3's table said "not one of the
fifteen has landed", which was true when written and is now false for six of them.*

| # | action | state |
|---|---|---|
| A1 | shard-aware corpus-input route | **LANDED** `f27ed39` — `scmd/data/inputs.py`; corpus_v3 resolves to `v3d/` and reads `corpus_inputs: verified` for the first time |
| A2 | preflight re-hashes the three inputs | **LANDED** `f27ed39` — `make s22-preflight` passes with all three sha-matched |
| A4 | `<unk>` counter in `BuildStats` | **LANDED** `385b7a2` — per surface; reported, not enforced |
| A5 | the binder demotion | **LANDED** `9a0032c` — 22,991 corpus_v3 gold citations recovered for a future build |
| A10 | near-dup over all three splits | **LANDED** `385b7a2` — as two **report-only** rows; the gated row's population is unchanged |
| A11 | five instruments refuse on sha mismatch | **LANDED** `f27ed39` |
| A14 | the duplicate-name figure | **PARTLY** `385b7a2` — both `splits.py` docstrings corrected; `CLAUDE.md:88` deliberately not touched (another session holds that file modified in the shared worktree), **still owed** |
| A15 | GAP-M4-002's headline | **LANDED** `385b7a2` — `fix-implemented-at-S32`, with the false fixture-pin guarantee withdrawn |
| A3, A6, A7, A8, A9 | — | decisions and pre-registration; unchanged, and D1–D5 below are where they sit |
| A12, A13 | env-names reader-side; three literal report strings | **still open** |

### 11.1 · A5's proposed repair was not safe, and the refutation is the durable part

`doc/corpus-review-2026-08-19.md` A5 offered three options as equals: the carve-out
`a.text != hits[0]`, adding `:` to `local_binders`' step-2 stop set, or accepting the rate. Two of
the three do not survive contact with the code.

**Adding `:` to `local_binders` globally is unsafe**, because `local_binders` is `verify.py`'s.
That module's stage 1 *"may fail to reject, never wrongly reject"* (`scmd/lean/verify.py:34`), and
over-collection is one of the three named things that buy it that asymmetry. Narrowing the set
turns a local it no longer recognises into a challenged atom — a wrong rejection stage 2 never
revisits. So the colon fix is opt-in (`stop_at_colon`, default `False`) and only `scmd.tok.align`
opts in.

**`a.text != hits[0]` is not provably safe either.** For a dep whose full name has no dot, that test
is satisfied by a bare identifier, and a bare identifier is what a local binder looks like —
`local_binders`' own docstring names `sq` and `abs` as common local names that *do* resolve to a
premise. Measured: it recovers 27,202 corpus_v3 slots against the adopted rule's 22,991, but only
7,070 of what it adds are dotted, so **~74% of the extra rests on an assumption**. It is
implemented, documented with that arithmetic, and left unselected.

What was adopted is provable on both halves: a Lean local binder is one identifier and can never be
a dotted path; and step 2's scan breaking on `:=` but not on a bare `:` is a **mis-scan**, not a
policy — `_BINDER_STOP` already contained `:` and had one occurrence in the tree, its own
definition.

### 11.2 · The guard §6 predicted would fail now measures the failure, and it is 12 keys

`tools/measure/gate_key_producers.py` judges each of the **237** declared `required_measurements`
keys satisfiable three generous ways. **Twelve survive all three** — no producer under a full
literal, a suffix literal, or any of the 81 f-string templates in the tree:

| stage | keys | what they are |
|---|---|---|
| `[S31]` | `eval.pointer_mrr_delta_{tele,gnn,combo}` | **the stanza's own stated rule for whether the WL channel transfers** |
| `[S31]` | `run.epochs_per_day_*`, `run.peak_vram_gb_*` | the per-arm throughput rows |
| `[S25]` | `train.p_tac_{loss_final,step_ms_frac}` | emitter lands with the S25 report |
| `[S7c]` | `slot_closure.gold_witness_frac` | predates the current emitter |

This confirms **WR-121 mechanically** rather than by grep, and refines it: WR-121 named six keys,
of which `eval.pass32_ambient_complement_*` does clear on a template, while
`run.epochs_per_day_*`/`run.peak_vram_gb_*` do not — so the count is nine for `[S31]`, not six, and
the decision-rule family is the sharp one either way. `[S31]` authorises three 100-epoch arms.

The test asserts that **set**, so a new unsatisfiable key goes red and so does closing one. It is a
prerequisite of §12: a `[S32]` written under the old guard could declare its own decision rule
against nothing and never notice.

### 11.3 · What did NOT change, stated because it is the constraint the phase ran under

`git diff config/gates.toml` is **empty across all four commits**. No shard was rebuilt, so every
figure in §2 and §7 still describes the artifacts on disk: A5's repair changes what a **future**
build emits and nothing that ships today, and GAP-M4-002 says so in its own entry. `scoreboard.py
verify` is EXIT=0 with the same three pre-existing stale-gate warnings and no new one. The suite
went 3,474 → 3,488 passing, 0 failed throughout.

**The readiness register's §8 rows move accordingly**: V1–V6 are done, V9 is partly done, and the
blocking set is now **V7, V8, V10, V11 plus D1–D5** — of which only V10/V11 can be worked without a
maintainer decision, and both are pre-registration.


---

## 12 · AMENDMENT — the maintainer drops linglib (2026-08-22), and §7's yield arithmetic changes

*Second amendment, same day. §1–§11 stand; this records a scope decision taken after them and the
three things it moves.*

**The decision.** `linglib` is excluded from corpus_v4 —
`config/sources/v4-exclusions.json`, reason `maintainer_quality_decision`, a **new** term in
`EXCLUSION_REASONS`. It is deliberately not one of the six existing terms: those state a
*capability* (does not build, no declarations, not a proof corpus) and linglib is none of those. It
builds, it has declarations, it is a proof corpus, and it was **admitted** to corpus_v3 on
2026-08-17 by the pre-registered caveat-25 pre-flight. A judgement about the corpus and a fact about
a source should not share a vocabulary.

**A separate ledger, because corpus_v3 is frozen.** v3's `source_accounting` identity is
`shard.source_count + |exclusions| == 79` over the v3 file, and v3 shipped *with* linglib
contributing 17,547 rows. Adding linglib there would make a frozen corpus's own identity claim
something false. `source_exclusions(corpus="v4")` selects; the default stays v3.

### 12.1 · What it costs, and it closes the size question in both directions

| | rows | × corpus_v2 | × corpus_v3 |
|---|---:|---:|---:|
| corpus_v3 | 257,349 | 1.3345 | 1.0000 |
| minus linglib | 239,802 | **1.2436** | 0.9318 |
| minus linglib, minus `<unk>` | 238,050 | **1.2345** | 0.9250 |

**That refuses `[S21]`'s pre-registered `yield_refuse_below = 1.25` by 1,243 rows**, and it refuses
any rule of the form *"bigger than its predecessor"*. §7 of this audit priced option (b) against
the 1.25 bar; the same bar now bites the corpus itself.

**The response is to replace the rule, not to lower it**, and the draft says so in the stanza:
`[S21]`'s yield gate exists because P10's objective *was* size. corpus_v4's objective is that every
emitted row is solvable and verifiable. A size refusal is the wrong gate for that phase, and
lowering its bar until the corpus passed would be fitting a threshold to an outcome. What replaces
it gates the quantity a size gate was a proxy for — **rows that test selection at all**:

```
solvable_rows_min = 175000      # v4 base carries 168,500 BEFORE deps_v4 and 184,536 after,
                                # so this CANNOT be reached without the repair working
zero_gold_frac_max = 0.27       # corpus_v3 0.2987 -> v4 predicted 0.2248; the bar sits between
yield_report_only = true        # the row count is reported, never gated
```

**Disclosed rather than buried: corpus_v4 is expected to be SMALLER than corpus_v3**, by ~19,300
rows (7.5%). If a size floor is wanted anyway, ×1.20 of corpus_v2 (231,403) is the largest bar v4 is
expected to clear.

### 12.2 · What it buys, and it answers D2 without a threshold decision

Measured over v3d's 401,997 declaration texts:

| | codepoints ms16k cannot represent | retrain coverage @ `ALPHABET_MIN_COUNT = 20` | residue |
|---|---:|---:|---:|
| with linglib | **667** | 83.6% | 2,310 occ — CJK 749, Hiragana 186, Cyrillic 158 |
| **without linglib** | **103** | **96.1%** | 340 occ — MATHEMATICAL 107, Latin 57, box 30 |

**linglib is 564 of the 667 unrepresentable codepoints — 85% of the alphabet gap** — even though
only 27 of the 1,779 emitted `<unk>` rows are its (those are `foundation`'s). So the residue's
*character* changes, not just its size: from "cannot spell a natural language" to "cannot spell a
handful of rare operators". **This retires the `ALPHABET_MIN_COUNT` question §11 raised**: at the
shipped 20, dropping to 2 would now buy 340 → ~30 occurrences for ~500 vocabulary entries. Keep 20.

It also removes the corpus's worst within-source duplication — 0.040243, **8.05× the 0.005 split
gate**, on per-language boilerplate (`Basque.Pronouns.has_all_persons` vs
`Galician.Pronouns.has_all_persons` at Jaccard 1.0). That is criterion C7's target and precisely the
class C7's own detector cannot separate from mathlib's legitimate naming.

### 12.3 · What is NOT claimed

**linglib is not low quality on the axes with evidence behind them.**
`doc/corpus-quality-criteria.md` §4 measures it at **0.374 zero-gold and 0.035 single-atom** against
mathlib's 0.312 and 0.120 — *fewer* degenerate proofs than mathlib. This is a scope decision about
what SCMD's corpus should contain, taken with its costs on the record, and the ledger entry says so
in as many words so that a later reader does not reconstruct a quality argument that was not made.


---

## 13 · AMENDMENT — `ms16kv4` is trained, and the `<unk>` gap closes 64×

*Third amendment, same day. A6 of the corpus_v4 plan, executed.*

`ms16kv4` = ms16kt's recipe trained on the **union of every admitted source's own seed-0 train half,
minus linglib and minus the 14 sources the v4 ledger excludes** — 65 of 79 sources, 13,133 train
files against mathlib's 7,761. ms16k and ms32k stay **byte-frozen**; a new key is the only way to
change an alphabet without orphaning corpus_v1/v2/v3, the s17 checkpoints and every committed
`[S4]`/`[S5]` figure. Asserted, not promised: their cards still read 3.8206 and 4.0888.

### 13.1 · The headline

| measured on the **same** union holdout (658 files) | `<unk>` | tokens | rate |
|---|---:|---:|---:|
| ms16k | **322** | 2,591,697 | 0.012424% |
| **ms16kv4** | **5** | 2,424,437 | **0.000206%** |

**64×.** The initial alphabet goes 458 → **647** codepoints. `chars_per_token` is 3.5319 on the
union holdout — a **new row**, not a moved one: `[S4]`'s 3.8206 is ms16k on *mathlib's* 408 files
and nothing about it changes.

**Mathlib's split is preserved exactly inside the union** — 408 of 408 holdout files, sha
`76acfc79bb438b1a` unmoved — because the split is per-source and unioned, never one shuffle over the
concatenation. That is `[S20]`'s reasoning for `holdout_file_count`, applied to the tokenizer.

### 13.2 · Four things the enumeration found, none of them visible from mathlib

1. **A directory can be named `*.lean`.** `CBirkbeck/LeanBridge` ships `LeanBridge/Mathlib/Units.lean/`
   as a directory, and `glob` matched it — `read_text` then raised `IsADirectoryError`.
   `corpus_files_glob_order` now filters to files; mathlib's 8,169, its order and its split sha are
   unmoved by the filter.
2. **13 of 13,133 train files are uncodable** — no-break space (U+00A0) and tab, which
   `LayoutCodec.check` refuses by design because Metaspace would round-trip either to a space with
   nothing raised. They are **skipped and counted**, which is what `scmd.data.build` already does
   with `n_uncodable`; raising would make the tokenizer refuse to exist over a defect the corpus
   tolerates by dropping a row.
3. **The codec's two markers still occur 0 times** across the union train half. That property was
   established on mathlib and is the codec's whole basis; it survives 65 sources.
4. **A card must not let a SKIP read as a FAILURE.** `roundtrip_files` 654 of 658 decomposes as 1
   skipped + **3 genuine failures**, and each of the 3 is a file carrying one of the residual
   unrepresentable characters (U+200C, U+1D5F9, U+2AB0 — 5 `<unk>` tokens in total, matching the
   card). `n_holdout_skipped` is now a card field so the two cannot be confused.

### 13.3 · One guard, and one gap, both found by getting a number wrong first

**The guard.** The first draft of the skip logic reported `measured 0, ok 0, skipped 658` as a clean
result. Cause: `measure_holdout` takes the RAW `tokenizers.Tokenizer`, and passing a
`LeanTokenizer`/`PureTokenizer` double-encodes (they codec-encode inside `.encode()`), tripping the
`↵` guard on every file with a newline — i.e. all of them. That is `EvalHarness._draw` exactly: a
guard that skips is indistinguishable from one that passed. `measure_holdout` now **refuses** above
a 10% skip rate and names the cause.

**GAP-M4-003, filed.** Chasing a 3-vs-4 discrepancy between the two paths found that
**`PureTokenizer.decode` drops a leading space that the HF decoder preserves, with byte-identical
ids** — on **ms16k, ms32k and ms16kv4 alike**, so it predates corpus_v4 entirely. It was never seen
because no mathlib file begins with a space and `pure.py`'s parity fixtures are mathlib fragments;
`CLAUDE.md`'s parity claim is about *ids*, which is the half that agrees. No shard row is affected —
the build encodes statements and proofs, which never begin with a space — so it is **pinned in both
directions rather than repaired**, because `[S5]`'s figures come through the HF path and changing
pure silently would move which is authoritative.


---

## 14 · AMENDMENT — Phase A closes at 7 of 7, and the sweep is running

*Fourth amendment. `deps_v4` launched 2026-08-22T20:04Z; everything downstream of it is built.*

| item | what landed |
|---|---|
| **A7** | `DROP_COUNTERS` — one list, from which both `n_dropped` and the report's breakdown are derived |
| **A4** | `tools/corpus/gold_screen.py` — the oracle over the repaired rows, sharded, refusing on partial |
| **C5** | `f2-gate` is tokenizer-aware; the **gated** `Lp` row no longer hardcodes ms16k |
| — | `make v4-{skip,deps,control,screen,build}` and `report-S32` |

### 14.1 · WR-48 and WR-122 are one defect, and the guard written for the first could not catch the second

A screen is added, its counter reaches `n_dropped`, the hand-written itemisation is not updated.
WR-48 was fixed **by adding one clause by hand**; WR-122 is what that bought — three more screens,
2,037 rows, and **597 `sorry`-bearing blocks screened out of the frozen corpus with the number
appearing zero times in its committed report**, beside a zero-tolerance `emitted_sorry_count` the
screen is what satisfies.

The arithmetic was never wrong — `n_dropped` re-derives exactly on corpus_v3, 21,489 = 21,489,
unaccounted 0. The defect lived entirely in the prose, which is why two auditors found it by hand
and no test did.

**And WR-48's own guard could not have caught WR-122.** It asserted the clauses *sum* to the stated
total, over a fixture that left the three new counters at **zero** — so a **missing** clause and a
**zero** clause were indistinguishable. It now also asserts the clause **count**: a reason at zero
must still be named.

**A phrase rule, because violating it is silent.** The breakdown is `", ".join(f"{n} {phrase}")` and
the guard parses it back, so a phrase must start with a letter and contain no `(` or `,`. I made
both mistakes writing the list — a bracket took the parse to 7 clauses of 13, a leading backtick to
12 — and each time the guard read a *short sum*, which is indistinguishable from the defect it
exists to catch.

### 14.2 · An ordering bug caught by its own test

corpus_v4's `<unk>` refusal was written beside the counters it feeds — which is **after**
`n_emitted += 1`. Refusing there would have made `n_blocks == n_emitted + n_dropped` false: the
identity all of the above rests on, broken by the commit that repaired its reporting. The scan is
hoisted above the increment and `test_a_refused_row_is_not_also_counted_as_emitted` is what says so.

### 14.3 · C5 was a named risk, and checking it found the worse half

The plan said: *"`f2-gate` takes `--lp`/`--name-lp` but no `--which`, so check what tokenizer it
resolves before trusting `premise.under_lp_frac` for v4."* Two sites:

1. the comparison loop iterated `TRAINABLE` — a report, now `--which`-able;
2. **the mixed-population block called `open_tok("ms16k")` outright** — and that block is not a
   report. It is the shard's own arithmetic and it produces `premise.under_lp_frac`, the row
   `[S8b]`'s `lp_ladder` arbitrated `Lp = 80` on and `[S21]` gates.

A corpus_v4 f2 run would have arbitrated its ladder on ms16k while the corpus is built with
`ms16kv4` — same vocabulary size, 647 codepoints against 458, different token counts. **`TRAINABLE`
is deliberately not grown**: eight sites read it, including `[S4]`'s and `[S5]`'s loops and
`tok-train`'s default, and every one would silently gain an artifact.

### 14.4 · One measurement that stopped a wrong conclusion

The sweep's early rate read 0.23 files/s against v3d's 0.827 — a 3.6× slowdown that would have made
the pass ~30 h and invited a redesign. A controlled comparison on the same 40 files: **`--population
elaborator` costs 2%** (170.1 s vs 173.7 s). The slowdown was my own `pytest` runs competing for
cores; the rate recovered to 0.31 as they stopped. **The population is not the cost**, and the
estimate stands.

---

## 15 · AMENDMENT — the screen could never have run, and the crash was the *safe* half

*Fifth amendment, 2026-08-25 · node1 · the first attempt to execute `v4-screen`.*

`deps_v4` finished and `v4-control` ran, so step 3 was the pending job. It was run, and **all eight
shards died in under a second**. The tool refused to write a drop list, which is the refusal doing
its job: a list covering less than the population would admit unverified rows under a screen that
claims to have checked them.

**`gold-fixtures` resolves every row as `mathlib_root / file`.** The screen's population is the
repair's own — 16,791 rows — and it is not mathlib:

| | rows | share |
|---|---|---|
| `Mathlib/` | 14,031 | 83.6% |
| 41 further libraries | 2,760 | 16.4% |
| **distinct library roots** | **42** | — |

The first `ArkLib/…` path raised `FileNotFoundError` and took the shard with it. `gold-fixtures`
and `s3-measure` are the **only two corpus commands that never got `--source`**; `extract-corpus`,
`env-names` and `resolve-deps` have had it since the multi-library work landed. Nothing had noticed
because every previous caller drew from mathlib.

### 15.1 · The name table is the half that would not have announced itself

The crash is loud, and a loud failure is the cheap kind. The second defect is not: `s3-measure`
scores against **the host's mathlib name table**, and `A` is per-source. A non-mathlib row verified
against mathlib's `A` is `[S21]`'s stop clause word for word — sufficiency is checked against the
ambient it was *given*, so the row reads 1.0 while being unprovable from its own `BASE`.

Had the path bug been fixed alone, the screen would have completed, emitted a plausible drop list,
and been wrong in the direction that reads as a pass. That is why both are repaired in one commit,
and why a path root belonging to no configured source is now a **hard error** rather than a skip.

### 15.2 · Sequential across sources, and it is `[S21]` again

42 workspaces of oleans held at once is the S15 OOM one module along, so sources run one at a time
and parallelism stays *within* a source, where every shard reads the same workspace. Shards are
capped by size as well as by `--shards`: eight REPL starts over a 17-name library is all overhead.
**57 shards over 42 sources, ~2.2 h of scoring** against the 1.5 h the single-root plan promised.

### 15.3 · Two things found by getting the environment wrong first

**The screen was launched on the wrong interpreter and restarted.** `make`'s `PY ?= python3`
resolved to `/home/maxbrain/miniconda/bin/python3` (3.13.11) — the orphaned tree `CLAUDE.md` warns
about and WR-105 recorded — not the project env `~/miniconda3/envs/scmd` (3.13.14). It ran, which
is the problem: **GAP-M2-019 is that the corpus is not reproducible across Python versions**, and
the drop list is a corpus gate. Killed at 10 minutes and relaunched with `PY=` set explicitly.
Note that killing it left **eight orphaned REPLs holding ~2 GB each**; the parent's death does not
take them, and the memory does not come back until they are killed by name.

**node1 can no longer run the unit tier green.**
`test_dry_run_reports_a_missing_shard_instead_of_raising` fails because `run.require_cuda` cannot
resolve CUDA — the card left the bus on 2026-08-24 and `nvidia-smi` is not installed any more. The
error names the Xid-79 shape itself. 3,317 pass; this one is a fact about the host, and it will
fail on every commit from node1 until a card is back.

### 15.4 · What is NOT claimed

The screen has not finished and **no drop list exists**. `v4-control` still reads **FAIL** on its 8
unattributable rows; they are measured as **cited by nothing across all 462,455 declarations** and
unable to be targets at all (no extraction record), so they cannot reach the shard — but the
disposition is held until the screen has scored them, rather than being adjudicated by that
measurement. Step 4 onward is unchanged and unstarted.
