# corpus_v5c — the distractors lane: is `BASE` an honest selection problem?

**2026-09-28 · host node1 · corpus_id `d8edcd7502f2560e` · code: `corpus/v5c-premise-boundary` @ `0fc3df9`
(`~/LeanDLLM/.claude/worktrees/v5c`, every `file:line` below is in that tree) · tokenizer ms16k.**

Analysis, not evidence. Nothing here moves a threshold, writes into `reports/`, or edits any repository.
No Lean, no REPL, no GPU. Every figure is either measured today by a script under
`/data/scmd/scratch/v5c-review/tmp/distractors/` (named inline, re-derivation commands in §9) or quoted
from `[S43c]` / CONTEXT.md. Figures marked **[d]** are derived; everything else was measured. The
measurements call the repo's own functions: `premise_universe`, `_modules_of`, `premise_rest`,
`PremisePools.build`, `_name_pool`, `assemble`, `choose_k`, `load_hard_negatives`,
`drop_undrawable_hard`, `build_index`.

**Positive controls, so the rest can be trusted.** From the shard's own pointer arrays this lane
re-derives `[S43c]`'s `v5c.unpointed_gold_frac` **0.001568** and `…_proof_only` **0.371222** exactly,
and `v5c.target_pointers` **6,666,982** to the token. The `(module, name)` deps join gives every one
of the 697,393 rows exactly its shard slot count. And on 3,000 random rows, **23,109 of 23,109**
source-rendered gold slots are token-identical to what the distractor path would render for the same
premise. All **10,295 of 10,295** bank-rendered gold slots match the `HYP` rendering
(`render_parity.py`). So the universe and the rendering classes below are the build's own.

---

## 0 · The answer

The lane's question: does `BASE` pose an honest selection problem? **No one can answer it for v5c yet,
because no v5c `BASE` exists.** The shard stores only gold slots. The one code path that would add
distractors, `ShardSource.from_host`, refuses a v5c shard at three separate guards, and the
constitution leaves the distractors and K to a view spec nobody has written (Article 12(a)3). Past
those guards, the shipped K rule cannot assemble **8,661 rows**. That includes **16.9%** of the FLT
flagship `solution` rows.

Assemble what the code would build anyway: the shipped `assemble()`, `hard=()`, 3,901 rows at each
end of the curriculum. That `BASE` is dense and leaks by form:

- **Gold is 37.7%** of an assembled BASE on average. On corpus_v2 it was 11.6%.
- **30.4% of all gold slots** are rendered from the hypothesis bank. No distractor can take that form,
  because bank premises are never drawable. A fixed regex flags 97.5% of them at a 0.44% false-positive
  rate, so **P(gold | regex) = 0.965** inside assembled BASEs.
- **73% of `random` distractors** are declarations local to some *other* FLT P2M solution file. Only
  2 of 29,511 solution files import another solution module, so those names are in scope nowhere the
  target is proved. They are lexically far from the target (containment AUC **0.815**).
- **The `retrieval_hard` tier realises 0.000.** It cannot fill, and the 65% endpoint weight moves
  onto `sibling`.
- The **`sibling` tier is honest**: containment AUC **0.525**, which is chance.

A zero-parameter rule that never reads a type does most of the selection. It ranks slots by the regex
first, then by token overlap with the target. At R-precision it recovers **72.3% / 65.7%** of the
proof's non-target gold slots (curriculum start / end), against **26.8%** chance. The same harness on
corpus_v2 gives **57.8% / 49.5%** against 16.3% chance. Normalised, v5c is **0.62 / 0.53** and v2 is
**0.50 / 0.40**. **v5c's `BASE` is more surface-solvable than the corpus the project already trained
on.** The increase at the curriculum start is 0.125 normalised. The larger part, ≈0.07, is the regex's
added contribution, which roughly doubled because the bank share of gold went from 12.0% to 30.4%.
The rest, ≈0.055, is containment (§2.7).

What holds up:
- Slot positions are uniform.
- Every remapped target and proof pointer lands on a gold slot, never on a distractor.
- The ban on drawing gold as a distractor holds under the build's key.
- The sibling tier is hard.
- A v5c BM25 tier, if built, would be hard too: gold-vs-hard gap **−91.5**, gold in the hard list
  **0**.

---

## 1 · The assembly path a v5c run would use

### 1.1 The path exists in code and is refused at every guard

The one production builder of a dataset over a real shard is `scmd/train/run.py:1034`
(`ShardSource.from_host`). It calls `scmd/data/dataset.py` (`ScmdDataset`), which calls
`scmd/data/assemble.py` (`assemble`), which calls `scmd/data/distractors.py` (`sample_distractors`).
By its own `check_contract` docstring (`run.py:976-978`), `sampler_screen`, `heldout_loss`,
`scmd.eval.cli` and the probe tools *"all reach the shard through `from_host`"*. Here is what happens,
in call order, when it is given `shard = corpus_v5c` (`from_host_blockers.json`). Each result comes
from calling the repo function read-only.

| # | step | what happens on corpus_v5c | kind |
|---|---|---|---|
| 1 | `run.py:1052` `ShardReader(cfg.shard_root / spec.shard)` | **ShardError**: *"shard was built with lp=256 and this checkout has 80"* (`shard.py:397-398`, `assert_current` `:91-104`) | guard fires |
| 2 | `run.py:1064` `_corpus_inputs(shard=…)` | **REFUSED**: *"no records candidate matches the shard's recorded sha c9e9691dff300e1c"*. The resolver looks only at `corpus/v3d/extract` and `corpus/extract_v2`. | guard fires |
| 3 | `run.py:1146-1147` `load_hard_negatives` then `drop_undrawable_hard` | There is no `hard_negatives-corpus_v5c.json`, so it **falls back to corpus_v2's cache** (`inputs.py:315-325`). Then **RunError**: 592,750 of 12,340,928 entries (**4.8031%**) are not in v5c's universe, above `HARD_UNDRAWABLE_MAX = 0.01` (`run.py:1224`) | guard fires |
| 4 | `assemble.py:207-211` | **DistractorError** on every draw for the **8,661** rows whose gold count exceeds 64 = `max(K_CHOICES)` (`schemas.py:133`) | crash, not a guard |
| 5 | `run.py:1164` `deps_by_decl=load_deps(deps_path)`, used at `dataset.py:159` | Gold lists are keyed **by name, last record wins**; the build keyed **(module, name)** (`build.py:489-493`). **212 rows** raise `CorpusDriftError` (`assemble.py:183`). **699 rows** pass silently with another declaration's gold names (§4.1). | crash + silent |
| 6 | `run.py:952` `torch_collate(…)` with no geometry | `collate` defaults to `k_max=64, lp=80, lt=128, ly=384` (`dataset.py:237-240`) and would truncate silently at `:275` and `:281-282` if steps 1–5 were bypassed | latent |

Three of the six steps are guards, and they fire correctly. That is a positive (§3). The training
preflight also refuses a model whose `target_pointers` switch disagrees with the manifest
(`run.py:1486`, `:1515`; `164f248`), and no shipped config sets it.

**So the `BASE` measured below is what the code would build once steps 1–3 are threaded through, not
what any run has seen.** The harness (`assemble_offline.py`) reproduces `from_host`'s calls exactly,
with three stated deviations:

1. The reader is opened with `check_geometry=False`.
2. Gold lists use the build's `(module, name)` key.
3. Slot rests are tokenised at the shard's own `lp = 256`, which is the same as
   `build_slot_tokens(rests, tok, lp=256)`.

`hard=()` is used, because no v5c cache exists and the fallback is refused.

### 1.2 K: the geometry says 208, the code says {8, 16, 32, 64}

The manifest's `k_max = 208` is the gold capacity and the pointer-label alphabet (`geometry.d_max`).
It is **not** a K distribution:

- `choose_k` draws `U{8,16,32,64}` (`assemble.py:64-72`, `schemas.py:133`).
- A draw smaller than the gold count is raised to the smallest choice that fits (`assemble.py:203-212`).
- `ScmdDataset` refuses any `k_choices` outside `K_CHOICES` (`dataset.py:120-124`).

The atlas says otherwise. `tools/corpus/shard_metrics.py:336-339` writes into `atlas.json["absent"]`
that *"the assembled BASE is `k_max` slots … the assembled BASE size is the run's k_max"*. The code
contradicts that (§4.4).

Exact census at run_seed 0, epoch 0, example_id = shard row (`kfreq_exact.py`,
`distractor_counts_exact.json`), over all 697,393 rows:

| | value |
|---|---:|
| rows the shipped rule cannot assemble (gold count > 64) | **8,661 (1.242%)**: solution 4,775 (**16.9%** of 28,313), solution_helper 2,957, theorem_shim 849, definition_support 4, library 76 |
| `k_drawn_maxdev` (the sampler) | **0.000382**, uniform |
| `k_freq_maxdev` (what the model sees) | **0.098013** (K=8 0.151987 · 16 0.270067 · 32 0.297345 · 64 0.280601). That is **24×** `[S8b]`'s 0.0041 (`gates.toml:1694`) and **7.7×** corpus_v2's measured 0.012705 |
| closed form `P(K=8) = P(gold ≤ 8)/4` | 0.149916 over all rows (0.1518 over assemblable rows), against a measured 0.151987 |
| rows whose K is raised | **101,585 (14.6%)** |
| distractors per row, mean · p10/p50/p90 | **23.15** · 3 / 15 / 59 |
| rows with **zero** distractors (gold count = K) | **17,452 (2.53%)**; solution 3.85%, shim 4.25% |
| rows with fewer distractors than gold slots | **31.9%** |
| mean gold share of K | **0.377** (corpus_v2, same rule: **0.116**, `chance.py`) |

These are the gold means the caller quoted: flt_p2m library **12.897** (helpers 11.27, flagship
solutions 37.67) and flt_theorems **18.844** (`k_census.json`). At those sizes the sufficiency raise
dominates. Gold is **60.6%** of a flagship solution's BASE and **52.6%** of a theorem shim's.

**"At k_max 208" has no meaning in the shipped code.** If a view spec fixed K = 208 [d]:

- distractors per row would be 208 − gold, a mean of **197.1**;
- gold share would be about 5%;
- slot tokens per example would be 208 × 256 = **53,248**. That is 10.4× the pilot's 64 × 80, and the
  encoder input is Lt + K × Lp. This is not a cost any `[S9]`-family row has measured.

Any K > 64 also needs `collate`'s `k_max` threaded through. Otherwise `a.premises[:k_max]`
(`dataset.py:281`) silently drops slots beyond 64 (see FR-3).

### 1.3 Tier mixture, pools, and what is realised

**Pools** (`universe.py`, `gold_forms.json`). These are exactly what `from_host` builds (`run.py:1066-1068`,
`:1106-1107`), with inputs sha-checked against the manifest:

| pool | size | composition |
|---|---:|---|
| drawable universe (`random`) = cited names with a `pp_type` record | **663,488** | P2M **484,096 (72.96%)** · mathlib 131,432 (19.81%) · flt_theorems 28,246 (4.26%) · flt_definitions 19,714 (2.97%) |
| cited names | 723,928 | the other 60,440 have no `pp_type`, so they are bank-rendered or refused |
| bank-rendered **gold** premises (never drawable) | **48,126** distinct | of the bank's 59,095 entries |
| `sibling` source (`distractors.py:246-276`, `MIN_SIBLING_POOL = 4`) | per target | same module for **94.3%** of sibling slots, namespace fallback for 5.7%. Theorem shims are 100% namespace: the shim's module has fewer than 4 drawable premises. |

**Realised tier mixture** (`analysis2.json`, 1,978 uniformly sampled rows, 45,091 distractor slots per
end):

| | random | sibling | retrieval_hard |
|---|---:|---:|---:|
| §7.1 nominal, start (`schemas.py:203`) | 0.70 | 0.25 | 0.05 |
| **realised, start** | **0.727** | **0.273** | **0.000** |
| §7.1 nominal, end (`schemas.py:204`) | 0.10 | 0.25 | 0.65 |
| **realised, end** | **0.325** | **0.675** | **0.000** |
| sibling's own-share ceiling `min(want, eligible)` | — | 0.2309 against a want of 0.2500 | — |

The endpoint misses the nominal by **0.65** on `retrieval_hard`, against a `[S8b]` budget of 0.0041
(`gates.toml:1759`). The cause is the missing cache, not the sampler. `_redistribute`
(`distractors.py:503-530`) moves the share hardest-first, as designed, and `TierDraw.shortfall`
records it. **GAP-M2-012's sibling shortfall reproduces on v5c in its per-tier form (0.019), but it is
now irrelevant.** Siblings are what absorbs the missing tier, so the endpoint `BASE` is two-thirds
same-file siblings.

---

## 2 · Is `BASE` honest? The measurements

### 2.1 The residual problem, once the target has spoken

`--target-pointers` (ruling 2) means the TARGET's own pointer tokens name gold slots
(`target_reveal.json`, all 697,393 rows):

- **44.76%** of gold slots are pointed at by the target. By role: shim 94.7%, solution 48.4%,
  library 43.8%, helper 38.6%, definition 43.4%.
- They account for only **12.4%** of the proof's slot choices.
- **1.69%** of rows have every proof-pointed slot already named by the target.

So the target does not solve selection. The honest problem is the proof-only gold: **55.1%** of gold
slots, **5.39** per row on average, to be found among **28.6** slots the target does not point at.
Chance precision there is **0.283**; on corpus_v2 it was 0.169 (`chance.json`). That is the
denominator for everything below. These two are exact expectations over the K draw and all rows. The
§2.7 table uses 0.268 / 0.163 instead: the same quantity averaged over the sampled rows with
0 < m < candidates, which is the estimator matched to R-precision.

### 2.2 Tell 1: bank form marks gold, by construction

**Cause, two lines apart:**
- A gold premise with no `pp_type` record is rendered from the hypothesis bank through
  `premise_rest(style=HYP)` (`build.py:655-671`, `premise.py:97`). Its rest always starts
  `" : "` and carries the elaborator's form: `∀ {α : Type u_1} [inst : …]`, `… → Prop`,
  `@OfNat.ofNat Nat (nat_lit 11) …`.
- The distractor pool is built from `premise_universe`'s typed names only (`run.py:1066-1068`,
  `cli.py:176-181`). So **no distractor can ever be bank-rendered.**

| measurement | value |
|---|---:|
| gold slots bank-rendered, all rows (`gold_forms.json`) | **2,306,132 of 7,581,162 = 30.42%** |
| … target-pointed / **proof-only** | 1,218,690 / **1,075,554 (25.76% of proof-only gold)** |
| … by role | shim 39.7% · solution 33.4% · library 32.8% · helper 28.3% · definition 27.5% |
| a fixed regex written from `HYP`'s shape, fitted on nothing (`hypform_universe.json`) | true positives **97.52%** of 48,126 bank-rendered premises · false positives **0.437%** of 663,488 drawable premises |
| inside assembled BASEs: **P(gold \| regex)** | **0.965** start · **0.968** end |
| regex rate: proof-only gold / random / sibling | 27.5% / 0.47% / 0.40% |
| same rates on corpus_v2 (`v2_baseline.json`) | gold bank rate **12.0%**, gold regex 14.1%, distractor 0.9% |

**Which premises these are is the maintainer's reason 3 seen from this side** (`bank_kinds.json`,
v5c environment name tables, weighted by the 2,306,132 bank-rendered gold slots):

| | by module family | by kind |
|---|---|---|
| split | mathlib **64.2%** · core (`Init`/`Lean`/`Std`) **26.8%** · FLT Definitions 6.9% · P2M 2.0% · Batteries 0.2% | **vocabulary** (def/structure/class/instance) **63.8%** · theorems 36.2% |

Two causes:
- Core constants became premises under the "** minus A" boundary. They have no `pp_type` records,
  because records cover the four sources only, so every one of them is bank-rendered.
- The concept vocabulary (`CommRing`, `Algebra`, `IsDomain`, … in dossier row 668563) is rendered the
  same way.

**The concepts are exactly the slots in the gold-only form.** Counted by distinct names instead, the
picture differs: 23,342 of the 48,126 bank-only premises are rarely-cited P2M locals, and 40,437 of the
48,126 are theorems. The citation weighting is what puts the concepts on top.

**Warrant:**
- None for the asymmetry itself.
- §7.1 says distractors must not be separable ("single largest risk to the validity of the result",
  `whitepaper.md:988`).
- R2, "distractors trivially separable" (`whitepaper.md:1703`).
- Article 11(a) and 12(a)3 leave distractors to a view spec that does not exist.
- The asymmetry is inherited from GAP-M2-001's join, and nothing gated its size. It was 12% on v2 and
  is 30% on v5c.

### 2.3 Tell 2: library of origin. The `random` tier is foreign P2M

**Cause.** `random` is uniform over the drawable NAMES (`distractors.py:484-488`, `PremisePools.build`
`:208-244`). The universe is **72.96%** P2M solution-file locals. The FLT workspace shows that a
solution file imports `P2M.Util`, `Mathlib` (or pieces of it), `Definitions.*` and `Theorems.*`, and
that **only 2 of 29,511** `P2M/Sol/*.lean` files import another `P2M.Sol`/`P2M.Derive` module (grep of
`/data/scmd/lean/library-v4.33.1/flt/P2M/Sol`). The consequences, measured (`foreign_p2m.json`,
`analysis2.json`):

- **73.0%** of `random` distractors are P2M declarations **from a solution file other than the
  target's**. Their names are in scope in no environment the target is proved in. `sibling` is 0.3%.
- **97.2%** of assembled rows at the curriculum start, and **75.6%** at the end, carry at least one
  such slot.
- By role, gold is P2M for 0% of library rows, 16.1% of proof-only gold overall, and 5.3% of shims
  (their solution). `random` is 73% P2M for every role.
- Token containment between a slot and the target (non-pointer tokens) separates proof-only gold from
  `random` at **AUC 0.815**, and from `sibling` at **AUC 0.525**, which is chance. Medians: gold 0.30,
  random 0.13, sibling 0.29.

This is §7.1's warned-of topic filter, amplified by one number: the universe is three-quarters P2M.

**It also bears on Article 11(a)**: *"Every BASE slot — boundary or distractor — states something true
in the environment the target is proved in"* (`corpus/constitution:doc/corpus-constitution.md:333`).
A foreign-P2M slot's premise does not exist in that environment. Whether its TYPE still elaborates
there depends on the constants it mentions, and that is not measured (§8). S7c's R15
(`whitepaper.md:1716`, `[S7c] slot_closure_per_example_usable_frac_min = 0.99`, `gates.toml:1602`) is
the same question at corpus_v2's scale. On v5c the structural upper bound on a random draw's
usability is about **0.27 per slot** [d], for any target outside the drawing file.

**Warrant:** none for the composition. `whitepaper.md:1003` defines `random` as *"uniform over the
library"*, and never says which library once there are four.

### 2.4 Tell 3: length, popularity and truncation

**Cause.** Gold is drawn by citation, which favours short, general lemmas. `random` is drawn
uniformly by name, which favours the long P2M tail. The medians of rest tokens (`analysis2.json`)
are:
- proof-only gold **22**;
- `random` **38**;
- `sibling` **33**.

AUC for "shorter is gold" is **0.66** against all distractors (0.656 / 0.639 at start / end). Ranking
the untargeted slots shortest-first alone reaches R-precision **0.554** against 0.268 chance. Share of
slots whose rest sits at the 248-token cap: `random` **6.52%**, `sibling` 4.74%, proof-only gold
**1.36%** (4.8× lower). The same popularity mechanism exists on corpus_v2: shortest-first there is
0.335 against 0.163 chance, the same ~2.06× lift, so **this tell is inherited, not new**.

**Latent and worse.** Suppose someone relaxes step 1 of §1.1 the obvious way (`check_geometry=False`,
which is what every v5c instrument including this lane does) without threading the geometry through.
Then:
- `ScmdDataset(lp=LP=80)` cuts gold slots, whose rests are up to 248 tokens, at 80 (`dataset.py:97`,
  `assemble.py:242, 251`);
- `build_slot_tokens(rests, tok)` cuts distractor rests at 72 (`dataset.py:214-234`, `:233`).

Over the 1,978 uniform rows [d] (`lp80_asymmetry.json`): **5.19%** of gold slots and **0.02%** of
distractors would sit at exactly 80 tokens, so **P(gold | slot length 80) = 0.990**. A gold slot
could be longer than any distractor carrying the same name.

### 2.5 Tell 4: a theorem shim's answer restates its target

The one proof-only gold slot of every theorem shim is the P2M `….solution` (28,685 source-rendered +
334 bank-rendered, of 29,019). Its text is the target statement with names where the target has
pointers (dossier row 668563: TARGET `(P : Type u) [⟦P0⟧ P] … : ⟦P1⟧ A_q ∧ ⟦P2⟧ A_q`, solution slot
`(P : Type u) [CommRing P] … : IsDomain A_q ∧ IsIntegrallyClosed A_q`). The proof is
`by p2m_exact_reverting @_root_.⟦Pj⟧`.

Among the untargeted slots, token containment ranks the solution first in **84.0%** (start) and
**78.7%** (end) of shim rows, against **11.3%** chance. That is over 393 assembled shim rows: 400 were
sampled and 7 have more than 64 gold slots. That makes 29,018 rows (4.2% of the corpus) whose
selection is "find the slot that looks like the question".

### 2.6 Weak signals, recorded so they are not re-derived

- **Keyword leak.** `premise._KEYWORDS` (`premise.py:72-74`) lacks `private lemma`,
  `protected abbrev` and similar. `_from_source` (`premise.py:138-159`) then drops the modifier as if
  it were the name, and keeps `lemma foo …`, **leaking the real short name into the slot**. This is
  GAP-M2-033's slot twin. Rates: drawable **3.39%**, proof-only gold **1.35%**, distractors **3.3%**,
  so **P(gold | leak) = 0.22** (`analysis3.json`). This one leans towards the *distractor*; it is also
  a name leak for everyone.
- **Comments** in rests: drawable 0.074%, gold 0.288%, proof-only gold 0.059%. Too rare to separate.
  Article 13 owns it.
- **Position.** Gold slot χ² against uniform, per K: 1.80 (df 7), 5.73 (15), 14.88 (31), 35.23 (63),
  all far below df + 3√(2df). No positional tell (§3).

### 2.7 The integrating number: how much does the surface solve?

Among the slots the target does not point at, rank by (regex hit, then token containment) and take the
top *m*, where *m* is the row's number of proof-only gold slots. This is R-precision. Nothing is
fitted.

| | v5c start | v5c end | v2 start | v2 end |
|---|---:|---:|---:|---:|
| surface ranker R-precision | **0.723** | **0.657** | 0.578 | 0.495 |
| chance | 0.268 | 0.268 | 0.163 | 0.163 |
| normalised `(R − c)/(1 − c)` [d] | **0.62** | **0.53** | 0.50 | 0.40 |
| containment only | 0.615 | 0.534 | 0.514 | 0.422 |
| regex only (ties random) | 0.570 | 0.571 | — | — |

By role at the end (R-precision / chance): library 0.587 / 0.176 · helper 0.671 / 0.317 · solution
0.792 / 0.361 · shim 0.749 / 0.113 · definition 0.606 / 0.248.

**Reading.** A ranker that reads no Lean does roughly two-thirds of v5c's residual selection. It does
more of it than on corpus_v2, whose pilot pass@1 was already read against a 26.5% ambient floor
(GAP-M7-007).

Decomposition at the start [d]:

| | containment alone (normalised) | combined (normalised) | regex adds |
|---|---:|---:|---:|
| v5c | 0.474 | 0.621 | 0.147 |
| corpus_v2 | 0.419 | 0.496 | 0.077 |

So of the 0.125 gap, 0.055 is containment and ≈0.07 is the bank tell's doubled reach. On gold, the
regex rate goes 14.1% → 27.5%.

The curriculum moves the number the right way (0.72 → 0.66), because siblings replace foreign P2M.
The bank-form tell is untouched by the curriculum.

### 2.8 What a `retrieval_hard` tier would add: a BM25 probe

This is a probe of 300 targets with at least one proof-only gold slot, not the cache (`bm25_probe.json`).
It uses the same `build_index` / `(k1, b) = (20, 1)` / `name + rest` documents / `target_text` query /
`exclude=[decl, *deps]` as `_hard_lists` (`cli.py:1331-1379`). Index: 663,488 documents, 1,108,310
terms, 36 s to build, 8.2 GB peak RSS.

| | value |
|---|---:|
| `gold_in_hard_negatives` | **0** (exclusion is structural, `bm25.py` `top`) |
| mean BM25 score, gold vs top-16 hard | 109.60 vs 201.06, **gap −91.46**: negative is the good direction, as on v2 (−21.82) |
| hard-negative library mix | P2M 68.6% · mathlib 25.0% · definitions 3.5% · theorems 2.9% |
| … same module as the target / **foreign P2M** | 36.0% / **36.8%** |
| … regex hit | 0.33%: **the bank tell survives this tier**, since bank premises are never indexed |
| gold slots present in the index | 69.9%; the rest are bank-rendered |
| median rest chars, hard vs source-rendered gold | 76 vs 51: **the length tell survives too** |

So a v5c cache would make the endpoint lexically hard and halve the foreign-P2M share. It would fix
neither the bank tell nor the length tell.

Cost: the probe's 300 queries ran in ~20.5 s, about **68 ms/target**. Over 697,393 targets that is
**~13 CPU-hours** [d] for `tools/measure/hard_negatives_build.py --shard corpus_v5c`. The tool itself
reads gold names with `load_deps` (name-keyed, see §4.1), so fix that first.

---

## 3 · What holds, with the same rigour

1. **Remapped pointers name only gold slots.** Over 3,901 + 3,901 assembled rows, **46,730**
   (slot, target-pointer) and **47,244** (slot, proof-pointer) incidences land on gold slots, and
   **0** land on a distractor. The target remap (`assemble.py:264`) that the release doc called *"the
   highest-risk silent bug"* is in place and works.
2. **The ban invariant holds under the build's key.** `draw` bans `{target, *gold}` at selection
   (`distractors.py:444`) and re-checks after (`:494-499`). No `DistractorError` for a drawn gold
   premise in 7,802 row-assemblies.
3. **Rendering parity.** A source-rendered gold slot is token-identical to the same premise drawn as
   a distractor: 23,109 / 23,109. So the only rendering asymmetry is the bank one (§2.2). Both paths
   call `premise_rest(style=SOURCE)` on `premise_universe`'s output (`build.py:651-654`,
   `run.py:1066-1068`).
4. **No positional tell.** χ² per K is well inside uniform (§2.6). The shuffle is its own derived
   stream (`assemble.py:233-234`). Slot names come from one per-example pool indexed by position
   (`assemble.py:241-254`), so names cannot separate gold from distractor.
5. **The sampler is uniform.** `k_drawn_maxdev = 0.000382` over 697,393 rows. All of the 0.098 comes
   from the sufficiency raise, which is GAP-M2-011's closed form at v5c's gold tail.
6. **`sibling` is a real hard tier.** Containment AUC against gold is 0.525–0.530. It comes from the
   same file for 94.3% of its slots. On v5c it can supply far more than its nominal share (it
   realises 0.675 at the end).
7. **C1's regime now covers 99.2% of rows.** Zero-gold rows are **5,419 (0.78%)**, against corpus_v2's
   31.5%.
8. **Three guards fire exactly as designed** on a shard they were not written for: the geometry
   refusal, the sha-resolved inputs (the 2026-08-19 §6 defect does not recur), and
   `HARD_UNDRAWABLE_MAX`.
9. **A v5c BM25 tier would be genuinely hard**: gap −91.5, 0 gold in hard lists (§2.8).
10. **The name pool** has 0 collisions against the table it checks (`env_names_v1.tsv`).

---

## 4 · Cross-lane findings this lane surfaced

These belong to other lanes (labels, splits, stage-audit). They are recorded here because they
change what `BASE` holds.

### 4.1 The training path keys gold by name; the build keyed it by environment

`run.py:1164` passes `load_deps` (`tok/corpus.py:148-156`, name-keyed, last record wins) into
`ScmdDataset.__getitem__` (`dataset.py:159`). The build used `load_deps_by_module`
(`tok/corpus.py:159-185`, `build.py:489-493`). Over all rows (`deps_key.json`):

- **911 rows** get a different list;
- **212** fail `assemble`'s count check (`CorpusDriftError`);
- **699** pass it with other declarations' names;
- **698** of those leave **1,440 true gold premises out of the ban set**. That lets a distractor
  duplicate a gold slot's text, and `Assembled.names`, which evaluation decodes pointers through,
  names the wrong premise.

`assemble.py:191-199` says order and identity are *"caught once per run … by `deps_sha`"*. Here the
bytes are identical and only the key differs, so `deps_sha` cannot see it.
`tests/unit/test_data_deps_by_module.py:85-137` covers the build and the sufficiency re-read only.
`tools/measure/hard_negatives_build.py` also uses `load_deps`.

### 4.2 341 gold slots render another environment's declaration

`premise_universe` keys types by NAME, first record wins (`cli.py:176-181`). 591 premise names carry
`pp_type` records in several modules. In **3,659** gold slots the row's own module declares the
premise but another module's record wins. In **341** of them the rendered text differs, 322 of them
in P2M helper rows (`dup_premise_text.json`). Example: row 61,754 in `Mathlib.Analysis.Convex.Intrinsic`
cites its own `aux` (`(interior s).Nonempty ↔ …`) and is shown `Mathlib.Analysis.Calculus.FDeriv.Pow`'s
`aux` (`f x •> ∑ i ∈ …`). The same keying sends **3,209** rows' sibling lookup to another file's
module (`distractors.py:272`, `_modules_of` `cli.py:1280-1294`).

### 4.3 The slot-name pool is collision-checked against corpus_v2's environment

`_name_pool` loads `env_names_v1.tsv` (`cli.py:1270`), which is mathlib at corpus_v2's pin. Against
v5c's own tables (`env_names_v5_mathlib.tsv` and the three FLT tables) **6 of 65,536** pool names are
real root-level constants: `bound`, `bound'`, `cast_pi`, `norm_det`, `tprod_nonneg`, `tprod_zero`
(`name_collisions.json`). `[S7b]`/`[S8b] name_collision_max = 0` (`gates.toml:1490`, `:1877`) is not
re-inherited by `[S43c]`. At K = 64, about 0.6% of examples [d] would carry one.

### 4.4 The atlas misstates BASE size

`tools/corpus/shard_metrics.py:336-339` writes *"the assembled BASE is `k_max` slots … the assembled
BASE size is the run's k_max"* into every atlas's `absent` block. It is 8–64 slots per the code
(§1.2). A view spec written from the atlas would plan for 208.

---

## 5 · Findings with their three roots

| # | finding | (a) measurement · instrument · corpus_id | (b) cause, `file:line` | (c) warrant |
|---|---|---|---|---|
| F1 | No v5c `BASE` can be built: `from_host` refuses (geometry, inputs, hard-negative fallback), and the view that should specify distractors and K does not exist | step table §1.1 · repo functions called read-only · `d8edcd75` | `run.py:1052, :1064, :1146-1147`; `shard.py:397-398`; `inputs.py:315-325`; `run.py:1224` | Article 12(a)3 (*"distractors are the view's choice, recorded in the view's spec; so is the K budget"*). **No v5c view spec exists.** `[S43c]` (`gates.toml:5022-5096`) gates none of assembly. |
| F2 | 8,661 rows (16.9% of flagships) cannot be assembled; `k_freq_maxdev` 0.098 | `kfreq_exact.py` · all 697,393 rows · `d8edcd75` | `schemas.py:126,133`; `assemble.py:203-212`; `dataset.py:120-124` | `[S8b] k_freq_maxdev = 0.0041` (`gates.toml:1694`), not re-inherited. Nothing warrants K ≤ 64 for a 208-wide corpus. |
| F3 | `retrieval_hard` realises 0.000 against a 0.65 endpoint; `sibling` realises 0.675 | `assemble_offline.py` + `analyse2.py` · 1,978 uniform rows · `d8edcd75` | no v5c cache; fallback refused at `run.py:1146-1147`; redistribution at `distractors.py:490-493, 503-530` | §7.1 curriculum (`schemas.py:203-204`); `[S8b] mixture_realised_maxdev = 0.0041` (`gates.toml:1759`), not re-inherited |
| F4 | Bank form marks gold: 30.42% of gold slots (63.8% of them concept vocabulary, 26.8% core); P(gold \| regex) 0.965 | `gold_forms.py` (all rows), `hypform_universe.json`, `analyse2.py` · `d8edcd75` | `build.py:655-671` (gold via HYP) vs `run.py:1066-1068` + `cli.py:176-181` (pool = typed names only) | **Nothing warrants it**; §7.1 / R2 (`whitepaper.md:988, 1703`) forbid separable distractors |
| F5 | `random` is 73.0% foreign P2M; 97.2% / 75.6% of rows carry one; containment AUC 0.815 | `universe.py`, `foreign_p2m.json`, `analysis2.json`, import grep · `d8edcd75` | `distractors.py:484-488`; `PremisePools.build` `:208-244` over `premise_universe` | Article 11(a) (*"true in the environment the target is proved in"*); §7.1's topic-filter warning; R15 (`whitepaper.md:1716`). Nothing warrants uniform-over-names across four libraries. |
| F6 | Length and popularity: proof-only gold median 22 tokens vs 38 / 33; at-cap 1.4% vs 6.5% | `analysis2.json` · `d8edcd75` | `distractors.py:486` (uniform by name) against citation-weighted gold | Inherited from v2 (same lift); no gate |
| F7 | A zero-parameter ranker recovers 0.72 / 0.66 of proof-only gold (chance 0.27); v2 0.58 / 0.50 | `analyse2.py`, `v2_baseline.py` · `d8edcd75` / `9831f3a0` | the sum of F4–F6 | R2's reading (`whitepaper.md:1703`). **No separability row exists anywhere.** |
| F8 | Theorem shims: the answer restates the target (top-1 by containment 84% / 79% vs 11%) | `analyse2.py` · 393 assembled shim rows · `d8edcd75` | the corpus: shim statement = solution statement (`atlas.py` role 3) | none; GAP-M2-032/033 do not cover it |
| F9 | 911 rows mis-keyed at assembly (212 crash, 699 silent) | `deps_key.py` · `d8edcd75` | `run.py:1164`, `dataset.py:159`, `tok/corpus.py:148-156` | `--deps-by-module`'s own rationale (`tok/corpus.py:159-172`); the `[S43c]` do-not-proceed clause on *"a deps record that is not its own"* |
| F10 | 341 gold slots render another environment's declaration | `dup_premise_text.py` · `d8edcd75` | `cli.py:176-181` (name-keyed types) | Article 11(a); nothing gates slot text against the row's environment |
| F11 | Latent LP=80 truncation tell (P(gold \| len 80) = 0.99) if the geometry check is bypassed | `lp80_asymmetry.json` [d] | `dataset.py:97, 214-234`; `run.py:1163` passes neither `lp` | guarded only by `shard.py:91-104` |
| F12 | Name pool checked against the wrong environment (6 collisions) | `name_collisions.py` | `cli.py:1270` | `gates.toml:1490/1877` `name_collision_max = 0`, not re-inherited |
| P1–P10 | the positives of §3 | as cited there | as cited there | `gold_in_hard_negatives_max = 0` (`gates.toml:1165`), `slot_chi2_max` (`:1692`), `k_drawn_maxdev` (`:1719`) all met where measurable |

The two RED rows the brief names (GAP-M2-011, GAP-M2-012) are **not re-reported as discoveries**:

- GAP-M2-011's closed form predicts v5c's K=8 frequency at 0.1518 against a measured 0.1520.
- GAP-M2-012's sibling shortfall appears at 0.019. It is now dwarfed by a different shortfall:
  retrieval_hard's 0.65.

---

## 6 · Fragility register (candidates)

### FR-1 · The assembly-side deps key
**Code:** `scmd/train/run.py:1164` (`deps_by_decl=load_deps(deps_path)`) feeding `scmd/data/dataset.py:159`.
**Holds:** each row's gold names, which are its ban set, its `Assembled.names` (the eval decoder) and
its sibling lookup. On v5c: 911 rows differ from the build's `(module, name)` record.
**Silent failure:** already present. 699 rows pass `assemble.py:183`'s count-only check with the
wrong names, and 1,440 true gold premises go unbanned.
**Guarded by:** `assemble.py:183`, which catches only the 212 length mismatches. `deps_sha` cannot:
same bytes, different key. `test_data_deps_by_module.py:85-137` never constructs the dataset. No test
crosses `from_host` with a multi-environment corpus.

### FR-2 · The drawable pool is typed-names-only
**Code:** `scmd/train/run.py:1066-1068` (`rests` over `premise_universe`) and `scmd/data/cli.py:176-181`,
against `scmd/data/build.py:655-671` (gold falls back to the bank).
**Holds:** whether a rendering form can mark gold. It does today, for 30.42% of gold slots.
**Silent failure:** any change that grows the untyped share of the boundary grows the gold-only form,
and no row moves. The share went 12.0% → 30.4% from v2 to v5c. Candidates: more structure or class
constants, a wider "** minus A" boundary, another library without `pp_type` records.
**Guarded by:** nothing. No separability measurement exists.

### FR-3 · K and slot geometry are schema constants, not shard fields
**Code:** `scmd/common/schemas.py:126` (`K_MAX = 64`), `:133` (`K_CHOICES`), `:123` (`LP = 80`); used at
`assemble.py:207-211`, `dataset.py:97, 120-124, 237-240, 281`, `dataset.py:214-234`.
**Holds:** which rows assemble (8,661 cannot), BASE size, and gold/distractor truncation parity.
**Silent failure:** two ways.
- Widening `K_CHOICES` without threading `k_max` into `collate` makes `a.premises[:k_max]` drop slots
  beyond 64 silently.
- Relaxing the reader's geometry check without threading `lp` into both `build_slot_tokens` and
  `ScmdDataset` gives P(gold | slot length 80) = 0.99.

**Guarded by:** `ShardGeometry.assert_current` (`shard.py:91-104`) alone. It is correct, and it is the
thing a v5c run will be tempted to switch off (every v5c instrument opens with `check_geometry=False`).

### FR-4 · `random` = uniform over drawable names, across libraries
**Code:** `scmd/data/distractors.py:484-488` with `PremisePools.build` (`:208-244`).
**Holds:** the `random` tier's composition, which is 73.0% foreign P2M on v5c, and the topic tell.
**Silent failure:** adding a library shifts the tier in proportion to its NAME count, which no gate
reads. P2M's per-file helpers dominate by count, not by relevance.
**Guarded by:** nothing. `[S43c]` has no tier-composition, library-mix or usability row. `[S7c]`'s 0.99
usability bar (`gates.toml:1602`) is corpus_v2's.

### FR-5 · Name-keyed type records under multi-environment names
**Code:** `scmd/data/cli.py:176-181` (`name not in types`: first record wins) and `:1280-1294`
(`_modules_of`: first record wins).
**Holds:** slot text for 591 duplicated premise names. 341 gold slots are currently wrong, and 3,209
rows' sibling module.
**Silent failure:** `records.jsonl` is an append log (WR-128). Re-ordering or re-appending records
changes which declaration a slot shows, with every count unchanged.
**Guarded by:** `records_sha` pins bytes, not semantics. Nothing compares a slot's text with the row's
own environment.

### FR-6 · The hard-negative fallback and its bound
**Code:** `scmd/data/inputs.py:315-325` (fallback to corpus_v2's cache) and `scmd/train/run.py:1224`
(`HARD_UNDRAWABLE_MAX = 0.01`).
**Holds:** whether a v5c run starts with a foreign cache. Today it refuses, at 4.80%.
**Silent failure:** if the bound is raised, or the v5c universe shrinks towards v2's, a v5c run would
draw `retrieval_hard` from lists built against corpus_v2's gold sets for 26.6% of its target names.
The provenance string records the fallback, but nothing gates on it.
**Guarded by:** the 1% bound, which fires. `test_data_hard_negatives.py:83` checks by AST that the
keyword is passed.

---

## 7 · Proposed actions

Nothing below was done. An action that would add a gate is a **proposal**, and the window is open,
because no v5c run exists yet.

| # | action | cost | unblocks | needs a gate? | owner |
|---|---|---|---|---|---|
| **A1** | **Write the v5c view spec** (Article 12(a)3): the K distribution (a policy for the 8,661 rows with more than 64 gold, and whether K > 64 exists at all); tier weights; the `random` pool's scope (**exclude foreign-P2M**: the target's import closure, or its own library plus mathlib); and the rendering policy for untyped premises (A4) | decision + ~1 day code | any v5c run; F1/F2/F3/F5 | **yes**: re-inherit or re-state `[S8b]`'s `k_freq_maxdev`, `slot_chi2*`, `mixture_*`, `name_collision_max` for the view | **maintainer** |
| **A2** | Thread the manifest's geometry through `from_host`: `ShardReader`, `build_slot_tokens(lp=…)`, `ScmdDataset(lp=…)`, `collate(k_max, lp, lt, ly)`. Never a bare `check_geometry=False`. Add one test that crosses the seam with a real wide shard. | ~4 h | FR-3; step 1 of §1.1 | no (code) | working thread |
| **A3** | Key assembly deps by `(module, name)`: `load_deps_by_module` in `from_host`, the row's own module from `prov`/atlas, and make `assemble` compare names, not only counts. Same fix in `hard_negatives_build.py`. | ~2 h | F9 / FR-1 (911 rows) | no | working thread |
| **A4** | Remove the bank-form tell: **one rendering per premise for gold and distractors alike**. Either make bank-typed premises drawable with the same HYP rest gold uses, or render every slot in one style. The first is ~2 h and no Lean, but still leaves a residual tell (bank premises are ~7% of names against 30% of gold). The second is a corpus change. | 2 h to 1 day + rebuild | F4, the largest single tell | **yes**, see A5 | **maintainer** (rendering policy) |
| **A5** | Pre-register a **separability row** for every view: this lane's zero-parameter R-precision and per-feature AUCs (regex, containment, length), report-only first, with corpus_v2's 0.58 / 0.50 as the reference. Promote the scratch harness to `tools/measure/base_separability.py` plus a fixture. | ~3 h | R2 becomes measurable before a run | **yes** (report-only) | maintainer to pre-register; working thread to build |
| **A6** | Build the v5c BM25 cache **after A3**: `tools/measure/hard_negatives_build.py --shard corpus_v5c` | **~13 CPU-h** [d] (68 ms/target measured on 300), ~8 GB RSS | `retrieval_hard`'s 0.65 endpoint | no, unless A1 re-inherits the tier rows | working thread |
| **A7** | Decide theorem shims for the selection view: drop them, or present the solution in a form that is not a restatement | decision | F8 (29,018 rows) | yes (view spec) | **maintainer** |
| **A8** | Point `_name_pool` at the shard's own environment tables | ~1 h | F12 | yes: `name_collision_max = 0` in the view gate | working thread |
| **A9** | Key `premise_universe`'s types and `_modules_of` by `(module, name)` where the row's environment is known | ~3 h + rebuild | F10 (341 slots), 3,209 sibling lookups | no | working thread (labels lane owns the slot-text half) |
| **A10** | Correct `shard_metrics.py:336-339`'s "BASE is k_max slots" | 10 min | F-atlas | no | stage-audit |

**On the critical path: A1 and A2**, since nothing trains on v5c without them. **A4 and A5 change what
a v5c pass@k means**, and they are cheapest before the first run. **A3 is a correctness fix** whatever
A1 decides.

---

## 8 · What was not measured, and why

- **Whether a model exploits any tell.** That needs a checkpoint trained on a v5c view, and none
  exists. The surface ranker is an upper bound on what a *lexical* shortcut gives, not a model
  result.
- **Nameability of every distractor in the target's verification scope** (S7c's `slot_closure`).
  - The foreign-P2M bound is structural: import lines plus universe composition.
  - The 10,110 P2M solution files that import only parts of Mathlib were not closure-checked.
  - Whether a foreign slot's *type* elaborates in the target's environment needs Lean, or a
    constant-level scan of every rest. About 1 h of CPU for the scan.
- **BM25 `k1`/`b` sweep on v5c.** The probe used the shipped (20, 1) only, on 300 targets. The sweep is
  ~10 min per the brief at v2's scale, and 6.6× the index here. It writes into `measure_dir`, which
  this lane may not do.
- **The false-negative rate of hard negatives** (`qu2021rocketqa`: can a top-scoring non-dependency
  close the goal?). That needs the REPL: ~1 h at 8 workers for a 300-target sample.
- **Epochs other than 0.** The draw is pure in `(seed, epoch, id)`. The tells are properties of the
  pools and renderings, not of an epoch, so a second epoch would re-sample the same distributions.
- **A full-corpus assembly.** 3,901 + 3,901 row-assemblies plus exact full-corpus K, pointer and form
  censuses. The per-row tier draw is the one thing sampled rather than counted.
- **The paraphrase transformation.** It does not exist in code.
- **Hand-review cross-checks.** The 200-row dossiers' `results/` were not merged here. Row 668563 is
  quoted as an example only.

---

## 9 · Re-derivation

Everything runs from the v5c worktree:

```bash
cd ~/LeanDLLM/.claude/worktrees/v5c
export PYTHONPATH=$PWD PYTHONNOUSERSITE=1 OMP_NUM_THREADS=4
PY=~/miniconda3/envs/scmd/bin/python; S=/data/scmd/scratch/v5c-review/tmp/distractors
$PY $S/k_census.py            # K rule per role, rows > 64                 (atlas only, 2 s)
$PY $S/target_reveal.py       # target/proof pointer sets; reproduces [S43c] 0.001568 / 0.371222
$PY $S/chance.py              # chance precision v5c vs corpus_v2
$PY $S/kfreq_exact.py         # exact k_freq_maxdev / k_drawn_maxdev over 697,393 rows (15 s)
$PY $S/universe.py            # repo passes -> universe.pkl (87 s, 5.4 GB peak)
$PY $S/gold_forms.py          # bank share, library, pointing class over 7,581,162 gold slots (27 s)
$PY $S/render_parity.py       # 23,109/23,109 source + 10,295/10,295 bank slots identical
$PY $S/bank_kinds.py          # what the gold-only form holds: 63.8% vocabulary, 26.8% core (7 s)
$PY $S/assemble_offline.py 400 2000   # repo assemble(): 1,923 strat + 1,978 uniform rows x 2 (29 s)
$PY $S/analyse2.py            # mixture, separability, R-precision
$PY $S/analyse3.py            # keyword leak, chi-square
$PY $S/v2_baseline.py         # same harness on corpus_v2 (16 s)
$PY $S/hard_fallback.py       # corpus_v2 cache fallback -> RunError 4.8031%
$PY $S/deps_key.py            # 911 / 212 / 699 rows
$PY $S/dup_premise_text.py    # 341 wrong-environment slots (78 s, two records passes)
$PY $S/name_collisions.py     # 6 collisions against v5c tables
$PY $S/extras.py              # regex TPR/FPR, foreign-P2M, LP=80 asymmetry, exact distractor counts,
                              # sibling source, want-vs-ceiling, pointer incidences (20 s)
systemd-run --user --scope -q -p MemoryMax=10G env PYTHONPATH=$PWD PYTHONNOUSERSITE=1 $PY $S/bm25_probe.py  # 90 s, 8.2 GB
```

Outputs sit beside the scripts as `*.json`. `from_host_blockers.json` records the refusal chain, with
the three refusal messages as the repo functions returned them. The FLT import count is
`find /data/scmd/lean/library-v4.33.1/flt/P2M/Sol -name '*.lean' -print0 | xargs -0 grep -l -E
'^import P2M\.(Sol|Derive)' | wc -l`, which returns 2.
