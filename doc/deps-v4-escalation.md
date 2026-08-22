# `deps_v4` — the escalation GAP-RUNS-009 returned to the maintainer

**2026-08-21 · commit `4ac538c` · host node1 · for the maintainer · decision required**

> **AMENDED 2026-08-21, after option (d) was green-lit and Path A ran.** Three changes, two of them
> corrections to this document's own claims:
>
> 1. **§7.1 does NOT block the pre-flight, and this document over-read it.** It is a **Phase 2**
>    statement. Only `cmd_resolve_deps` passes `cfg.lean.premise_prefixes`
>    (`scmd/lean/cli.py:1198`); `cmd_gold_fixtures` (`:243`) and `cmd_s3_measure` (`:368`) call
>    `NameUniverse.load(names)`, whose default is `DEFAULT_PREMISE_PREFIXES = ("Mathlib.",)`. The
>    boundary is data on the `NameUniverse` object and `verify`/`_resolve` take that object as a
>    parameter — they never read config. Verified live before scoring: the loaded universe's
>    `premise_prefixes` is `('Mathlib.',)` and `AMBIENT_V1.digest` is `0d7206a64be4000c`.
>    **Option (d) was executable at HEAD with no config work.**
> 2. **§8's worker note was wrong for this path.** `run_gold_oracle` is a serial loop over one
>    `SessionCycler` (`scmd/lean/corpus.py:2098-2124`) bounded by `--rss-gb 6`, deliberately —
>    *"Measured: 200 targets in one session reached the point where the REPL closed its output
>    stream."* The 8-workers-not-16 figure is the **eval** verification pool and does not apply.
>    The pre-flight takes one REPL and cannot contend with a concurrent suite.
> 3. **§12 is new and it supersedes §9's recommendation.** Both paths ran. The 0.9701 reproduces
>    exactly on node1 with today's code, and the pre-registered 200-target draw **refuses again at
>    0.9637** — with a third failure mechanism that no ledger names, which means **option (c) alone
>    no longer reaches 1.000**. Read §12 before §9.



**This document recommends and does not decide.** It moves no threshold, no ledger entry and no
constant. `FIELD_HEAD_RULE` is still `False` and this document did not touch it. Nothing here is
evidence: every figure is either quoted from a named artifact with its path, or is a derivation with
the arithmetic shown.

**Why it exists.** GAP-RUNS-009's Phase 1 pre-flight fired its own pre-registered rule on 2026-08-07
and, in the rule's own words, *"the choice returns to the maintainer"*. It has sat there since. The
corpus_v4 work has now measured what the repair is worth and what it costs, and both were unknown
when the choice was handed over — so this is the same decision with the numbers filled in.

---

## 1 · The rule, as pre-registered

It lives in `reports/gaps/S17.json` under `GAP-RUNS-009`, field `fix`. It is **not** a
`config/gates.toml` row — there is no `gates.toml` key naming the elaborator population or
`deps_v4`. It pre-registers the *rule* rather than a value, in `[S8b]`'s `lp_ladder` pattern:

> **PHASE 1 — THE PRE-FLIGHT, AND ITS RULE IS PRE-REGISTERED HERE BEFORE THE MEASUREMENT EXISTS** …
> draw a seeded 200-target gold-oracle fixture over the `elaborator` population
> (`gold-fixtures --population elaborator`, names committed so the draw is an INPUT — the S15
> lesson), score it against `[S3].gold_oracle_min = 1.0` AS IT STANDS … **1.000 → proceed to Phase
> 2. Below 1.000 → the pass is REFUSED, `[S3]`'s `do_not_proceed_if` has fired on its own terms, and
> the choice returns to the maintainer** (restrict (d) to the non-`where` subset, or fall back to
> option (c)). **The bar is not lowered either way, and no threshold moves in either branch.**

The bound it points at is real: `config/gates.toml:609`, `gold_oracle_min = 1.0`, inside
`[S3.thresholds]`.

## 2 · What actually fired was not that measurement

The pre-registration says **200 targets, seeded, on node1**. What fired:

> **PHASE 1 PRE-FLIGHT RAN 2026-08-07 AND ITS PRE-REGISTERED RULE FIRED: 65/67 = 0.9701 against
> `[S3].gold_oracle_min = 1.0`** … [m] hyperlolipop — a LAPTOP PROBE, explicitly not the
> pre-registered node1 measurement: 67 targets over 18 files, drawn seeded from the join-miss
> population and **deliberately STRATIFIED ~50/50 on the risk class rather than sampled at its
> natural 27.24%**.

So the fired measurement is **67 targets, on the laptop, at 1.8× the natural rate of the risk
class**. The ledger says so itself and does not hide it. That matters for option (d) below: re-running
the rule *as written* is **executing the pre-registration**, not escalating it.

## 3 · The entire shortfall is one mechanism

Stratified, the same probe reads:

| stratum | score |
|---|---:|
| non-`where` | **34/34 = 1.0000** |
| `where` | **31/33 = 0.9394** |

Both failures are GAP-M1-006. In a `where`-style declaration S2 records the field body as the proof,
so `proof_source` opens with `<field> <args> := <value>` — and **the field label is a binding
occurrence, not a citation**. The ledger's verdict is unambiguous:

> **THE EXTRACTOR IS RIGHT AND THE VERIFIER IS WRONG**: `deps_one` resolves atoms from the INFOTREE
> (`ident_atoms`, `kind == "TermInfo"`) and a field label produces no `TermInfo` node, so `deps: []`
> is correct; stage 1 resolves atoms from the LEXER, where the label is another identifier.

It is GAP-M4-001's mechanism at a third consumer. And the widened population does not *create* it —
it *exposes* it: the shape is **11.22% of the 14,025-block instance population (1,573 rows) against
0.39% of `parsed_pairs` (720 rows), a 29× difference**.

## 4 · GAP-M1-006's blocker has expired, and the flip is priced

The repair is written, measured, and switched off — `FIELD_HEAD_RULE = False`,
`scmd/lean/verify.py:305`. Three facts the decision turns on:

- **Its stated blocker expired.** The ledger records: *"THE STATED BLOCKER EXPIRED 2026-08-11, AND
  THE SWITCH DOES NOT MOVE WITH IT (ledger-only update, 2026-08-13)"* — it stayed inert on a
  successor rule, that the corpus_v3 freeze then in flight was **boundary-only, one variable per
  freeze**. The stated earliest turn-on is *"a post-S21 commit"*. **corpus_v3 froze at
  `fe2ef82`/`1113108`. That condition is met at HEAD.**
- **The flip can only move verdicts inadmissible → admissible**, so it can only *lower* R1's
  `deps_removed_floor`. `tools/measure/field_head_floor.py` prices it over all 135,699 eligible
  corpus_v2 rows in 56 s of CPU without editing `verify.py`: **0.907582 → 0.907479, 14 rows,
  Δ −0.000103**.
- **That figure is not a gate.** The ledger corrects its own earlier framing: *"`deps_removed_floor`
  IS NOT a `gates.toml` THRESHOLD — no such key exists"*. The flip moves a reported field's fourth
  decimal. For scale, the non-theorem filter GAP-RUNS-008 refused moved **7,123** rows.

And the ledger itself names the honest third route, declining to take it unilaterally:

> The diagnosis supports a THIRD the rule did not anticipate: repair GAP-M1-006 in
> `verify._challengeable` … **That is legitimate rather than bar-moving, because it changes the
> HARNESS and not the threshold, the population or the draw.**

## 5 · What the repair is worth — measured 2026-08-20/21, and new since the choice was handed over

**The population is not what it was thought to be.** `tools/measure/example_quality.py` measured, per
row, that `is_instance` and `no_deps_record` are **the same population**:

| | corpus_v2 | corpus_v3 |
|---|---:|---:|
| `is_instance` | 13,925 (7.22%) | 16,838 (6.54%) |
| `no_deps_record` | 13,926 (7.22%) | 16,842 (6.54%) |
| instance **with** a deps record | **0** | 1 |
| no-deps-record **not** an instance | **1** | 5 |

So "exclude `instance` TARGETs" and "repair GAP-RUNS-009" are **the same action**, not two options.

**It is also most of the gold-control ceiling.** `doc/gold-control-ceiling.md` measured 12 of 200
pinned targets whose gold proof cites constants absent from `BASE`. Itemised (fixture
`tests/fixtures/example_quality.json`, `c2prime_ground_truth`): **9 of the 12 have no deps record and
all 9 are `instance`**; the residue is 3 — two `lemma`, one `theorem`. So the repair addresses **75%
of that finding** and leaves a **1.5%** residue.

**The corpus-level prize:**

| | before | after the repair |
|---|---:|---:|
| corpus_v2 zero-gold | 60,746 (**31.50%**) | 46,820 (**24.28%**) |
| corpus_v3 zero-gold | 76,870 (**29.87%**) | 60,028 (**23.33%**) |

These rows are not merely low-value — they are **unsolvable by construction**: `BASE = ∅` while the
gold proof cites real premises, so no rule-abiding model can ever solve them, and they depress every
absolute pass@k as a floor.

## 6 · What the repair costs — also new, and it is not free

- **62.5% of the population cannot be recovered statically.** Of corpus_v2's 13,926 no-deps-record
  rows, **8,700 (62.5%) have no tactic spans at all** (term-mode) and 5,226 (37.5%) do. The repair
  therefore requires real elaboration; there is no shortcut.
- **It touches the geometry.** On the spans-bearing rows, the premise-classified constants charged
  run to a **median of 20, p90 56, max 278**, and **7.2% (378 rows) would exceed `K_MAX = 64`**.
  Those rows would be dropped by the `K_MAX` screen rather than repaired, unless `K` moves — and `K`
  is in `corpus_id`. *(Upper bound: `usedConstants` is a larger set than the source-level deps S3's
  resolver emits. The pre-flight's own 67 targets measured mean `|deps|` **1.716**, p90 3, max 13,
  **zero over `K_MAX`** — so the true figure is probably far smaller. The two estimates disagree by
  an order of magnitude and **nothing has measured the real one**.)*
- **A static shortcut does not exist, and this was tested rather than assumed.** The obvious proxy —
  `usedConstants − ambient − BASE > 0` — scores **precision 0.031**, best **0.040** at any threshold,
  because `verify.py:527-552` resolves atoms *written in the proof* and consults `usedConstants` only
  to disambiguate. Pinned as a negative result in
  `test_the_used_constants_proxy_for_c2prime_does_not_work`.

## 7 · Two blockers that are in no plan document

### 7.1 · The boundary trap — a `deps_v4` pass at HEAD would move two variables at once

`1113108` retired `config/hosts/node1-v3.toml` and folded all 79 `[[lean.sources]]` into
`config/hosts/node1.toml`. And `cmd_resolve_deps` takes the premise boundary as the **union over
sources** — `scmd/lean/cli.py:1195-1198`:

> The premise boundary is the UNION over sources — `cfg.lean.premise_prefixes`, NOT the selected
> source's alone … `--source` narrows which FILES are resolved; **it must not narrow the BOUNDARY**.

So `resolve-deps --population elaborator --source mathlib` on node1 today produces a **population
*and* boundary** widening — exactly the collision `plan/P10-corpus/caveats.md` §16 exists to prevent,
arriving from the opposite direction:

> Two orthogonal widenings, two artifacts, two controls.

**No committed host config now reproduces `deps_v3`'s narrow boundary.** This must be resolved before
any pass. It is a configuration question, not part of the decision below — but the decision cannot be
executed without it.

### 7.2 · The control is inadequate, and the pre-registered one cannot pass as written

The pre-registered control is:

> **every declaration present in `deps_v3` must have an IDENTICAL dep set in `deps_v4`**, and a
> single mismatch stops the pass, since a widened population must be purely additive.

`tools/corpus/deps_boundary_control.py` cannot express it:

- It computes `both = set(old) & set(new)` and `only_new = set(new) - set(old)` and **never computes
  `set(old) - set(new)`**. A pass that silently *dropped* declarations prints `CONTROL: PASS`. That
  is not hypothetical — `deps_v3n_ctrl` is a self-declared INCOMPLETE run with a crashed module.
- It **never asserts what the additions are**. For this widening the expected `only_new` is exactly
  the elaborator-minus-source-keyword set — measured at **+14,030** for v3d mathlib and **17,033**
  across all 79 sources (`instance` 17,028, `def` 3, empty-keyword 2). Nothing checks that.
- No JSON output, no `measurements.json` row, **no unit test**.

And the control **cannot pass against `deps_v3` at all**, for a reason unrelated to this gap: nine
S15 resolver commits separate the artifacts, and the same tool run on the caveat-16 pairing already
fails at **249 superset violations / 1.2288% drift**, of which *"the whole failure is the code
term"*. S21c solved this by running a **same-code narrow control** and comparing against *that*.
`deps_v4` needs the same construction, which **doubles the pass**. The existing `deps_v3n_ctrl`
cannot serve: INCOMPLETE, pre-S21e code, and its narrow boundary is no longer expressible (§7.1).

## 8 · Cost, from the artifacts

| pass | host · workers | wall | source |
|---|---|---:|---|
| `deps_v3` (corpus_v2 mathlib, `source_keyword`) | node1 · **16** | **99.2 min** | `deps_v3/SUMMARY.json` `run` (`wall_s` 5954.7, `pool.workers` 16) |
| v3d deps, **mathlib alone** | node1 · **8** | **2.74 h** | `v3d/sweep.json` mathlib step (`wall_s` 9875.85, 182,906 decls) |
| v3d deps, whole 79-source sweep | node1 · **8** | **12.90 h** | `v3d/sweep.json` (Σ 46,437 s over 79 steps) |

**A mathlib-only `deps_v4` at 8 workers is ~2.75–3.0 h**, taken from the measured mathlib step at
exactly that host and worker count, plus a marginal for the +7.67% widened population that **is
recorded nowhere** — so the band is baseline-plus-reasoning, not a measurement. Peak RSS 6.0–6.5 GB.
**REPL/CPU only; it does not touch the GPU.** Double it if §7.2's paired narrow control is run.

**There is no Makefile target** — `deps_v4` appears in no Makefile line in the repo, and
`tools/corpus/sweep_sources.py` has no `--population` flag. The pass is hand-invoked. Note the
oft-quoted "99 minutes" is the **16-worker** figure and will be missed by ~1.7× at 8.

## 9 · The four options

The rule named two; the ledger named a third; §2 makes a fourth available.

| | option | cost | what it buys | what it forfeits |
|---|---|---|---|---|
| **(a)** | restrict the widening to the **non-`where` subset** | pass + a subset rule | most of the 13,926 | leaves a carve-out in the population that has to be justified forever |
| **(b)** | fall back to option (c): **drop** the rows | free | honesty | 7.22% of corpus_v2, and the rows stay unsolvable in every prior figure |
| **(c)** | **flip `FIELD_HEAD_RULE`** and re-run the pre-flight | 1 line + 172 s + `field_head_floor.py` 56 s | the pre-flight should reach 1.000 | a reported field's 4th decimal; forces a ledger update in the same commit |
| **(d)** | **re-run the pre-flight as written** — node1, n=200, natural rate | ~172 s + a fixture draw | executes the pre-registration that was never executed | nothing |

**Recommendation: (d), then (c) if it still lands short.**

(d) costs almost nothing and is not an escalation at all — the pre-registration specified 200 targets
on node1 and what fired was 67 on the laptop at 1.8× the natural risk rate. Running it as written is
the project's own rule being followed. It will probably still land below 1.000, because 2/2 of the
shortfall is one mechanism that (d) does not fix — but *"probably"* is exactly what a pre-registered
measurement exists to replace.

Then (c), because the ledger already argues it is *"legitimate rather than bar-moving"*, its stated
blocker has expired, its cost is priced at 14 rows on a non-gated field, and it is reversible.

**(b) is the option to take if the geometry cost in §6 turns out to be real** — if a meaningful
fraction of the repaired rows exceed `K_MAX`, they are dropped anyway and the pass buys less than it
appears to. That number is unmeasured and the two available estimates differ by an order of
magnitude; **(d) would measure it as a by-product**, which is a second reason to do (d) first.

## 10 · What is owed, whichever option is taken

1. **Resolve §7.1** — a host config or a `--boundary` flag that lets a pass narrow the boundary to
   mathlib. Without it no `deps_v4` is interpretable.
2. **Write the control §7.2 describes**: coverage (`deps_v3_ctrl ⊆ deps_v4`, zero rows lost),
   identity on the intersection (zero tolerance), and the identity of the addition set (== the
   elaborator-minus-source-keyword population, keyword histogram checked). Machine-readable, with a
   unit test — the existing tool has none.
3. **Run the paired same-code narrow control**, or accept that the comparison is confounded by nine
   resolver commits.
4. **Measure the `K_MAX` exposure** of the repaired dep sets before committing to a rebuild.
5. **Move the ledger entries in the commit that carries the evidence**, not before. If (c) is taken,
   `test_a_where_clause_field_head_is_not_a_term_reference` (`xfail(strict=True)`) turns the suite
   **red by design** — that is the mechanism working, and it forces GAP-M1-006's entry to move in the
   same commit.

## 11 · Re-derivation

```bash
# the fired pre-flight, its stratification, and the rule
python -c "import json;[print(e['fix']) for e in json.load(open('reports/gaps/S17.json')) if e['id']=='GAP-RUNS-009']"
python -c "import json;[print(e['fix']) for e in json.load(open('reports/gaps/S17.json')) if e['id']=='GAP-M1-006']"

# the population identity and the itemised 9 (committed at 4ac538c)
python -c "import json;d=json.load(open('tests/fixtures/example_quality.json'));print(json.dumps(d['c2prime_ground_truth'],indent=1))"
python tools/measure/example_quality.py --shard corpus_v3          # ~10 s, sha-resolved

# the costs
python -c "import json;d=json.load(open('/data/scmd/corpus/deps_v3/SUMMARY.json'));print(d['run']['wall_s'], d['run']['pool']['workers'])"
python -c "import json;s=json.load(open('/data/scmd/corpus/v3d/sweep.json'));print(s['workers'], sum(x['wall_s'] for x in s['steps'] if x['phase']=='deps'))"

# the priced flip, without editing verify.py
python tools/measure/field_head_floor.py                            # ~56 s CPU
```

---

## 12 · Option (d) RAN — and it refuses again, for a reason that changes option (c)

**2026-08-21, node1, HEAD `9789ae2`.** The maintainer green-lit (d). Both halves ran. Regime control
first: the loaded universe's `premise_prefixes` is `('Mathlib.',)` and `AMBIENT_V1.digest` is
`0d7206a64be4000c`, so this is the corpus_v2 ambient regime and the numbers are comparable to
2026-08-07's.

### 12.1 · Path A — the replication. The harness has not moved.

Re-ran the **committed 67-name draw** (`tests/fixtures/runs009_preflight_names.jsonl`) with today's
code:

| | 2026-08-07 (hyperlolipop) | 2026-08-21 (node1, HEAD `9789ae2`) |
|---|---|---|
| extracted | 67/67 | **67/67, `n_missing` 0** |
| mean `\|deps\|` · zero-dep · over `K_MAX` | 1.716 · 14 · 0 | **1.716 · 14 · 0** |
| **score** | **65/67 = 0.9701** | **65/67 = 0.9701** |
| failures | 2, both `where`-field-head | **the same 2, the same 2 missing constants** |

`CompletelyPositiveMap.instCompletelyPositiveMapClass` (missing
`CompletelyPositiveMap.map_cstarMatrix_nonneg'`) and
`CategoryTheory.Functor.IsCoverDense.full_sheafPushforwardContinuous` (missing
`CategoryTheory.Functor.map_surjective`). **Byte-identical across nine-plus resolver commits and a
change of host.** So the refusal was never a laptop artifact and never harness drift; it stands on
its own terms. §2's "the fired measurement was not the pre-registered one" is still true — but it was
not *wrong*.

### 12.2 · Path B — the pre-registered draw, at the natural rate

Maintainer decision, 2026-08-21: draw from the **join-miss subset** (the population the repair is
about) rather than the elaborator superset (where 200 targets would contain ~14 join-miss rows and
answer nothing), and **do not stratify**.

`tools/corpus/runs009_draw.py` enumerates the population and draws it; the enumeration returns
**exactly 14,025**, matching the ledger to the digit. Seed 0, 200 names over 186 files, written to
`tests/fixtures/runs009_preflight200_names.jsonl` **before** scoring, and `--verify` reproduces it.
The drawing script for the original 67 was never committed — this one is.

```
extracted 193/200 (7 no longer re-extract) · 186 files · mean |deps| 2.192 · 43 zero-dep · 0 over K_MAX
scored    186/193 = 0.9637  against gold_oracle_min = 1.0     REFUSED
```

### 12.3 · The seven failures, classified — and this is the finding

The rule requires the `where`/non-`where` split and nothing automates it. Classified against
`_FIELD_HEAD` directly (the recogniser returns `None` unconditionally while `FIELD_HEAD_RULE` is
`False`, so it cannot be used as a classifier as-is):

| mechanism | n | would `FIELD_HEAD_RULE` defer it? |
|---|---:|---|
| `<field> <args> := <value>` field head (GAP-M1-006) | **4** | yes — both the narrow and the wide form |
| **leading-dot proof** — `.of_le ENat.LEInfty.out` → `ContDiff.of_le`; `.trans ‹_› inferInstance` → `trans` | **2** | **no** |
| term citation genuinely outside `BASE` — `IsTriangulated.mk' (by …)` | **1** | **no** |

**Therefore: flipping `FIELD_HEAD_RULE` takes the pre-flight from 0.9637 to 0.9845, NOT to 1.000.**

That contradicts this document's own §9 expectation that option (c) "should reach 1.000", and it is
the single most consequential thing the run produced. The 2026-08-07 probe's two failures were *both*
field-head, which is why the mechanism looked like the whole story; at the natural rate over a
larger draw it is **4 of 7**, and a **third mechanism** — dot-notation resolution against the
expected type — appears that no ledger entry names.

The risk class itself is **16/193 = 8.29%** (narrow) or 19/193 = 9.85% (wide) in the drawn
population, against the ledger's 11.22% of join-miss. Consistent.

### 12.4 · What this does to the four options

- **(d) is now spent.** It was worth doing: it proved the harness stable (12.1), produced the
  pre-registered measurement for the first time, and found the third mechanism. It did not clear the
  bar.
- **(c) is no longer sufficient on its own.** 0.9845 < 1.000. It would need the dot-notation
  mechanism diagnosed and repaired as well — and that repair does not exist, is not written, and has
  no ledger entry.
- **(a) — restrict to the non-`where` subset — is unchanged in cost and now looks better by
  comparison**, because the carve-out it needs is the same size it always was while (c)'s value
  fell.
- **(b) — drop the rows — is unchanged**, and remains the option to take if the geometry cost is
  real. On that: the drawn population measures mean `|deps|` **2.192**, max well under `K_MAX`, and
  **0 over 64** — consistent with the 2026-08-07 probe and **refuting the 7.2% `usedConstants`
  estimate** in §6. The `K_MAX` exposure of this repair is now measured at **zero**, which removes
  one of the reasons to prefer (b).

**Nothing was acted on.** `FIELD_HEAD_RULE` is still `False`, no threshold moved, no ledger entry
moved. Artifacts: `/data/scmd/lean/runs009_preflight{,200}_{gold.jsonl,measurements.json,oracle.json}`.

---

## 13 · ACTED ON 2026-08-22 — option (e), and §12.3's prediction is corrected by 1 target

**The maintainer took a FIFTH option this document did not consider: repair the population, VERIFY
the repaired rows, and DROP what the verifier cannot justify.** §9's four options all treat the gold
oracle as a *gate* on a sample. Option (e) treats it as a *screen* on the population, which turns
`[S3].gold_oracle_min = 1.0` from a bar the pre-flight keeps missing into a property of what ships.
No threshold moves in either direction, which is why it was available all along.

### 13.1 · `FIELD_HEAD_RULE` is flipped, and it reaches 0.9793 — not the 0.9845 §12.3 predicted

Same committed 200-name draw (`tests/fixtures/runs009_preflight200_names.jsonl`, 193 extracted),
node1, 502.8 s, 48 recycles:

| | before | after |
|---|---:|---:|
| score | **186/193 = 0.9637** | **189/193 = 0.9793** |
| failures | 7 | 4 |

**§12.3 classified FOUR failures as the field-head mechanism and the flip fixed THREE** —
`LieSubalgebra.instIsOrderedAddMonoid`, `SMulCommClass.nnrat`, `Submodule.symmetric_isOrtho`. The
fourth, `SSet.Subcomplex.Pairing.RankFunction.instIsWellOrderContinuousFunctor` (missing
`…RankFunction.m`), is field-head-**shaped** and the live rule does not defer it. That classification
was done by hand against `_FIELD_HEAD` while the recogniser returned `None` unconditionally — §12.3
says so itself — and this is the cost of that: one row in seven. **The document is corrected here
rather than the rule widened**, because widening it is exactly the 371-row variant §4 already
priced and rejected.

The floor re-derives to the digit: `deps_removed_floor` 0.907582 → **0.907479**, 14 rows,
Δ −0.000103 (`tools/measure/field_head_floor.py`, all 135,699 eligible corpus_v2 rows, 44 s).

### 13.2 · The residue is 4 targets = 2.07%, and it is what option (e) is for

| target | missing constant | mechanism |
|---|---|---|
| `HomotopyCategory.instIsTriangulatedIntUp` | `HomotopyCategory.mappingCone_triangleh_distinguished` | a genuine citation outside `BASE` |
| `SSet.Subcomplex.Pairing.RankFunction.instIsWellOrderContinuousFunctor` | `…RankFunction.m` | field-head shape the rule does not catch |
| `instContMDiffSMulOfSomeENatTopOfLEInfty` | `ContDiff.of_le` | leading-dot resolution against the expected type |
| `instFiniteTypeAway` | `trans` | the same |

Three of the four are harness mechanisms and one is real. A fourth rule would chase two of them and
is refused for the reason stage 1 exists: it *may fail to reject, never wrongly reject*, and every
rule added to it moves it toward being the expensive stage. corpus_v4 screens instead.

### 13.3 · What §9's table now reads as

- **(a), (c)** — subsumed. (c) is taken (13.1) and does not reach 1.000 alone, as §12.4 predicted.
- **(b) — "drop the rows", priced `free` in §9 — IS NOT FREE.** Measured 2026-08-22: excluding the
  no-deps-record class lands corpus_v3-equivalent at **×1.2409**, which **refuses** `[S21]`'s
  pre-registered `yield_refuse_below = 1.25` by 1,760 rows. Taking it means also moving a
  threshold, which is the move WR-20 refuses. `doc/corpus-v4-audit-2026-08-22.md` §7.
- **(e)** — taken. Cost: the ~14 h `deps_v4` sweep it shares with (a)/(c), plus the oracle over the
  repaired rows.

