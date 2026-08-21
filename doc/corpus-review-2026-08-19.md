# What corpus_v3 actually is — a review of the frozen 79-source Lean corpus

**2026-08-19 · commit `1113108` · host node1 · corpus_id `4495a6dfe922184d` · ambient_version 2 ·
tokenizer `ms16k` · eval pin mathlib `fabf563a`**

Analysis, not evidence. Nothing here moves a threshold, writes into `reports/`, or fixes a defect.
Every figure is either quoted from a committed report with its `corpus_id`, or measured today by a
named pass under `tools/measure/`-grade discipline — and `tools/measure/` cannot satisfy a gate
(WR-45), so none of it is evidence either. Where a figure is new, it says so.

**Which of the three this is.** `doc/lean-dataset-review.md` (2026-08-08) reviewed **corpus_v2**;
`doc/corpus-review-2026-08-15.md` reviewed **`corpus_v3_pilot`** (`cf260241367513e2`, two sources,
192,272 examples). This reviews a **third, different corpus**: `corpus_v3`, the 79-source freeze,
which did not exist when either was written and which `[S21]` certified green four hours before this
review began. Where those two are quoted it is for movement, and their numbers come from the
precedent rather than being recomputed.

**Lean-free by constraint, and the constraint is named.** `s29-main150m` has owned node1's card since
2026-08-16 (99% util at the time of writing), so nothing here spawns a REPL, a `lake`, or a CUDA
context. Every claim that needs the elaborator is listed in §9 with the cost it would take, not
guessed at.

**Adversarially verified.** Six lanes produced findings; independent agents were then tasked to
*refute* each lane's strongest three claims. §8 records what did not survive, because that is the
part a later reader cannot reconstruct.

---

## 1 · The headline

Measured today from the shard's own ragged offset arrays, independently of the emitter
(cumulative sum differenced at the offsets — never `np.add.reduceat`, which mishandles the 29.87% of
rows that are empty in `premise_len`):

| | |
|---|---:|
| examples | **257,349** |
| declared sources / emitting / excluded | **79 / 67 / 13** |
| mathlib's share | **192,853 (74.94%)** |
| gold (theorem, premise) slot writes | **616,881** |
| mean gold deps per row | **2.397** |
| max gold deps on one row, against `K_MAX = 64` | **59** |
| zero-gold rows | **76,870 (29.87%)** |
| sufficiency violations *as gated* | **0** |
| name-level split leakage | **0** |
| `<unk>` tokens shipped | **6,376** — corpus_v2 shipped **0** |
| premise slots **cut** at the `Lp − NAME_LP = 72` cap | **22,221 (3.60%)** — 22,825 sit *at* the cap, of which 604 are full types (§8) |
| rows carrying at least one at-cap slot | **18,493 (7.19%)** |
| `yield_vs_v2` | **1.334549** (re-derives: 257,349 / 192,836) |

`Lt = 128`, `Ly = 384`, `Lp = 80` (of which `NAME_LP = 8`), `K_MAX = 64`, `V = 16,384`, `d_max = 208`
— **identical to corpus_v2**. So `[S21]`'s "different task, not a bigger corpus_v2" rule is about
content and about `ambient_version`, not about shape.

---

## 2 · The one thing to take away

**corpus_v3 is a quarter non-mathlib, and three independent mechanisms remove most of that quarter
before it reaches the model. A fourth, unrelated to the widening, is the largest single regression in
the corpus's history.**

The freeze's own headline is `yield_vs_v2 = 1.334549` — 64,496 new rows, 99.97% of them non-mathlib
(§7.1). That number is honest as a description of the *artifact*. It is not a description of what
the S22 pilot will train on:

| | corpus | three-way trainable |
|---|---:|---:|
| all rows | 257,349 | **195,151** |
| mathlib | 192,853 (74.94%) | **169,214 (86.71%)** |
| non-mathlib | 64,496 (25.06%) | **25,937 (13.29%)** |

The non-mathlib corpus is **40.2% trainable** against mathlib's **87.7%**, and **13 emitting sources
contribute exactly zero trainable rows** — physlib 4,946, quantumalg 2,718, mathfin 1,156 and ten
others, 10,970 examples in all. The cause is the temporal split (§4). Nothing gates it: `[S21]`'s
accounting identity checks that a source *emits*, never that it is *trainable*, and
`shard.examples_per_source` is report-only.

Two more mechanisms cut the same way, and both are properties of instruments sized on mathlib:

- **6,376 `<unk>` tokens** ship in the corpus, against corpus_v2's **0** on the same tokenizer
  artifact. mathlib contributes zero of them; `foundation` alone carries 5,883, over 27.1% of its
  rows (§3).
- **`Lt = 128` and `Ly = 384` drop non-mathlib blocks 5–40× harder** than mathlib's 0.85% / 0.69% —
  `curve25519dalek` 36.78% over `Lt`, `arklib` 17.92%, `quantumalg` 17.66% (§3).

So the libraries corpus_v3 exists to add are the ones the corpus's mathlib-fitted machinery treats
worst, at three independent points, and each is invisible in every aggregate the freeze reports.

**The fourth finding is not about the widening at all.** Pointer-label coverage regressed from
**4.5975%** of gold citations unlabelled on corpus_v2 to **14.2533%** on corpus_v3 — 3.1× — and it is
**not** a multi-library effect: restricted to declaration names present in both corpora it still
reads 13.47%. The cause is one branch added to `scmd/tok/align.py` at `bb2c307` (2026-08-03), 21
hours *after* corpus_v2 was frozen (§5). This is GAP-RUNS-016's shape exactly — supervision absent,
every aggregate unchanged — and it is the finding that would most change what an S22 run measures.

**And S22 cannot start at HEAD.** The training path has no route to corpus_v3's own extraction, so
the run refuses before its first step (§6). That refusal is the audit's strongest positive: the guard
built after GAP-RUNS-016 does exactly its job.

---

## 3 · The machinery is fitted to mathlib, and the corpus is now a quarter something else

Three instruments were sized on mathlib and never re-fitted. Each is invisible in the freeze's own
rows, and each falls almost entirely on the libraries corpus_v3 exists to add.

### 3.1 · 6,376 `<unk>` tokens ship, against corpus_v2's zero

Counted as id 7 across `target.u16` + `proof.u16` + `premise.u16`. Confirmed four times
independently — by two lanes, by an adversarial pass, and by this synthesis — each writing its own
code:

| | corpus_v2 | corpus_v3 |
|---|---:|---:|
| tokens | 21,240,825 | 32,212,454 |
| `<unk>` | **0** | **6,376** |
| rows carrying one | 0 | **2,107 (0.819%)** |
| — of which in `proof` | 0 | **818, in 257 rows** |

mathlib contributes **zero**. `foundation` carries 5,883 over **1,908 of its 7,044 rows (27.1%)`,
`plfl` 42.55%, `cslib` 6.45%, `quantuminfo` 2.68%, `linglib` 0.6%. Held-out exposure: 82 `file`-test
rows, 48 `novel_premises`-test, 109 `temporal`-test.

**The identification is pinned, not assumed.** `sha256(scmd/tok/artifacts/ms16k/tokenizer.json)` =
`20a1bae6…` = the manifest's `tokenizer_id` (`scmd/common/ids.py:82` — the id *is* the file sha);
ms32k hashes to `3bf03484…`. In that artifact `added_tokens[7].content == "<unk>"`, matching
`scmd/common/schemas.py:150 UNK_ID = 7`. **It is not padding**: `<pad>` is id 0, and the arrays are
genuinely ragged — `cumsum(premise_len)` matches `premise.off`'s diffs on all 257,349 rows, so the
`.u16` files hold live content only.

**(b) Code.** `scmd/tok/pure.py:211` — `ids = [self.vocab.get(s, UNK_ID) for s in self._symbols(word)]`.
A character outside the vocabulary becomes `<unk>` with no raise and no counter. `scmd/data/build.py`
encodes target (`:343`), proof and premise (`:422`) and checks **length only**; `count_unk` exists at
`scmd/tok/hf.py:85` and `scmd/tok/pure.py:262` and is called nowhere in `scmd/data/`. `n_uncodable = 0`
is therefore true and about a different thing — it counts `LayoutCodec.check` refusals, not alphabet
coverage.

**(c) Warrant — and it exists, which is what makes this a defect rather than an omission.**
`[S4.thresholds].unk_rate_max = 0.0` (`config/gates.toml:793`), whose reason
`scmd/tok/measure.py:102-104` states verbatim: *"an `<unk>` in a proof is a character the model can
never emit"*. It is read at exactly two sites, both fed by `scmd/tok/cli.py:172-173`, whose default
population is `ARTIFACT_DIRS["extract"]` = `extract_v2` (`scmd/lean/corpus.py:88`) — **corpus_v2's
extraction, regardless of `--shard`**. `[S21].required_measurements` is 13 keys and none matches
`unk`. So the rule that forbids this exists, is correct, and was never pointed at the corpus that
broke it.

The mechanism is out-of-alphabet codepoints in 27 libraries: `𞁒` (arklib), `Ŵ` and `𝚺`
(foundation), `⫠` (cslib), and linglib's IPA — ə ŋ ʔ ʃ ɔ ɛ — which mathlib has no reason to contain.
The consequence is not only `unk_rate_max`: the characters are **unrecoverable**, so
`[S4].roundtrip_frac = 1.0` would also fail on this population. A cslib row decodes to
`by simpa using ( (G := fun i => (G i)<unk>)).symm`, and a quantuminfo row collapses `D<unk>_ 1` and
`D<unk>_ α` toward the same surface — two different notations becoming one string.

### 3.2 · Round-trip is byte-exact everywhere the alphabet reaches

The complement, and it is a positive worth the same rigour. Over 20,000 sampled rows decoded
**per slot** rather than over the concatenated array: `target` 19,854/19,854 exact, untruncated
`premise` 45,629/45,629 exact, **zero** failures in any row the alphabet covers. All 262 failures
carry `<unk>`. So the codec machinery survives 25% non-mathlib intact; the **alphabet** does not.

Two independent implementations agree: `scmd/tok/pure.py` and the HF path return identical ids on
**5,796/5,796** texts drawn from twelve sources, including texts carrying codepoints neither was
trained on.

**The tab guard holds and it fired.** Exactly three declarations in all 79 sources contain U+0009 —
`Ramare2016.lemma_3_2_a/b/c` in `primenumbertheoremand` — and `CODEC.check`
(`scmd/tok/codec.py:207-212`) refuses all three. They never reach an encoder because the tabs sit in
a docstring that `target_text` strips, so `n_uncodable = 0` is *correct* rather than a missed check.
`tests/unit/test_tok_codec.py:60-71` parameterises over `\t \r \x0b \x0c` and NBSP and **can fail**.
GAP-TOK-001's mechanism stays closed.

### 3.3 · `Lt` and `Ly` cut the new libraries up to 43× harder

Over the build's exact population (`is_thm and proof_source`, reproducing **278,838** blocks):

| source | blocks | over `Lt = 128` | over `Ly = 384` (exact labels) |
|---|---:|---:|---:|
| **mathlib** | 196,936 | **0.85%** | **0.64%** |
| curve25519dalek | 938 | **36.78%** | 14.71% |
| arklib | 2,505 | 17.92% | 9.62% |
| quantumalg | 3,737 | 17.66% | — |
| mathfin | 1,600 | 17.12% | 13.12% |
| primenumbertheoremand | 3,154 | 14.08% | 11.98% |

`Lt` and `Ly` **drop** rather than truncate (`scmd/data/build.py:344`, `:379` — both `continue`), so
the corpus preferentially deletes the *longest* theorems from the libraries that are already
thinnest. The obvious objection — that a raw encoding overstates the `Ly` rate — was tested and
fails: computing the **exact** label sequence for every candidate block moves mathlib 0.69% → 0.64%
and curve25519dalek 15.57% → 14.71%, so the ratio is 22.6× raw and **22.8× exact**.

The cause is measurable: chars/token degrades from mathlib's **3.8455** to `linglib` **3.0794**,
`foundation` **2.9377**, `leanmlir` **2.4859`. A library at 2.75 chars/token spends ~38% more of a
fixed budget on the same content. `[S4.thresholds].ms16k_chars_per_token = 3.8206 ± 0.01` is gated on
the mathlib holdout alone.

**Warrant: none, and the narrowing matters.** `[S19]` *does* gate per-source **admission**
(`source_usable_proof_decls_min = 100`, `source_sorry_frac_max = 0.2`,
`source_file_bytes_max = 262144`). What exists nowhere is a per-source row about the **geometry** —
`[S21]`'s per-source rows (`examples_per_source`, `own_name_coverage_min`, `spans_by_source`) are all
report-only. A library can lose 37% of its theorems to `Lt` and every gate stays green.

### 3.4 · A third mathlib-fitted seam: the environment disambiguates a colliding instance, the extractor does not

`shard.own_name_coverage_min = 0.847291` is report-only, and its committed row says the mechanism is
unexplained: *"the entry names a source it cannot explain (`flt`: 0 unbuilt modules, 243 missing
names)"*. It is explicable, and the explanation is a second library meeting mathlib.

**357 emitted rows / 347 distinct names (0.139% of the corpus)** across 23 sources are absent from
their own source's `env-names` table. **344 of them are anonymous `instance` declarations** — checked
against the raw `stmt_source`, every one parsing as `instance [modifiers] [binders] :` with no
author-given identifier, not merely an `inst` prefix. When a generated instance name collides with
one already in the environment, Lean appends `_<packageNameLowerCamel>`:

```
instFactPrimeValNat_fLT   FLT.Mathlib.NumberTheory.Padics.HeightOneSpectrum
instFactPrimeValNat       Mathlib.NumberTheory.Padics.HeightOneSpectrum
```

The environment dump carries the disambiguated name; the source-level extraction, elaborating in the
file's own closure, does not. Stripping the extraction's trailing numeric disambiguator first, the
suffixed twin is present for **344 of 344 instances — no exceptions** (`_fLT`, `_mathlib`,
`_lean4Lean`, `_brauerGroup`, `_aPAP`, `_pFR`, `_toMathlib`, …). This is **not** GAP-M2-023's
unbuilt-module cause: flt has 170 modules and 174 oleans.

**The other 13 are a different, pre-registered mechanism**, and they refute the universal claim: they
are ordinary named theorems in two `linglib` modules that `config/sources/v3-module-drops.json`
**deliberately** removes from linglib's `env-names` import header for declaration collisions — and
that file's `_why` predicts the number, *"13 from `Syllogistic.Trees`"*.

**The report's "243" is a hardcoded string literal** at `scmd/data/cli.py:2625`, not computed from
anything. It was copied from GAP-M2-023's 2026-08-17 *pre-freeze* diagnostic over the whole extracted
population — where the same paragraph also says **240**, which is the figure that re-derives (flt: 240
of 2,017 extracted decls, 0.8810 exactly). So the ledger disagrees with itself and the committed
report propagates the wrong half. The row's own computed pair, `(860, 1015)`, gives **155 rows**.
Nothing tests the literal.

**The harm cannot be measured by counting citations, and this is the part to carry.** Citations of
the 347 missing names across all 795,630 in `deps.jsonl`: **0** — and also 0 for their suffixed
twins. That is not evidence of nil harm: **a name absent from the table cannot be resolved, so it can
never appear in `deps.jsonl` by construction.** The count is 0 whether the harm is nil or total. The
committed row says as much itself (*"`sufficiency_frac` cannot see it, because it is checked against
the same truncated `deps.jsonl`"*), and GAP-M2-023's ledger lists the citation question as **not
measured**. It remains not measured; answering it needs Lean.


---

## 4 · The temporal split does what it was designed to do, and the design has two unpriced consequences

### 4.1 · The pilot review's §7.1 defect is genuinely fixed

`doc/corpus-review-2026-08-15.md` predicted that a single global rank over the pooled file list would
hold out **zero** mathlib files at 79 sources. That was measured on 2026-08-15, and
`[S21.thresholds].temporal_anchor = "mathlib"` was pre-registered the **same day**, before the v3
shard existed — the only window in which it could be chosen rather than fitted. The rule now is: the
anchor's own newest 1/20 fixes a **date**, and every file of every source at or after it is held out.
A missing or undated anchor raises rather than falling back.

It works. mathlib holds **370 of 7,410 = 4.99%**, exactly its intended 5%. And
`temporal_split_multi` — which the pilot review found had *no test at all* — now carries seven,
including one asserting `gates.toml`'s `temporal_anchor` equals `splits.TEMPORAL_ANCHOR`. An
independent reimplementation reproduces the shard's temporal assignment with **symmetric difference
0** over 41,325 test names, from the 79 checkouts, all verified at their pinned revisions.

### 4.2 · For the 66 downstream libraries it is a library holdout — and that is the rule working

Non-mathlib loses **3,519 of 5,618 decl-bearing files = 62.6%**, and membership is all-or-nothing for
**34 of 66** sources — 13 at 100%, 21 at 0%. (The splits lane reported 27; the correct figure is
larger, so the lane understated its own effect.)

**Calling this "a library holdout rather than a time holdout" is rhetoric, and this review does not
make that charge.** A library written entirely after 2026-03-24 *is* 100% later work under a
date rule, `splits.py:355-365` says so, and `[S22]`'s own block anticipates the aggregate in writing
("the 65 downstream libraries are young, so the temporal split alone takes 16.08%"). The design is
realised, not contradicted.

**One mechanism sub-claim was refuted and replaced by a bigger one.** The pilot review's FR-9 blamed
`--no-renames` (`scmd/data/splits.py:250`). Re-dating eight repositories under `--no-renames`,
git's default rename detection, and `--find-renames=100%` shows **zero** date differences for
physlib, mathfin, latticecrypto, polyfun and quantumalg — their concentration is real repository
history (a mass initial import), not the flag. But the flag *is* causal, and enormously, for a source
the claim never named: **`linglib` holds 17,202 rows under `--no-renames` against 3,576 under rename
detection — a 13,626-row swing, 5.3% of the corpus and 33% of the entire temporal holdout, turned by
one git flag.** Renamed paths never appear as `A`, so under rename detection they are undated, sorted
oldest, and land in **train** (`splits.py:284`). Concentration and all-or-nothing membership are
associated beyond chance (10/12 against 11/39 at ≥10 decl-bearing files, Fisher two-sided
**p = 0.00158**).

### 4.3 · Consequence one: 16% of the corpus is held out for a split nothing evaluates

The temporal test set is **35,740 of 41,377 rows = 86.4% non-mathlib**, while
`[S21].eval_source_pin` is mathlib `fabf563a` and every pass@k scores the `file` split's 200 pinned
targets. `[S22].required_measurements` is `run.epochs_per_day`, `run.peak_vram_gb`,
`eval.pass1_file`, `eval.pass32_file` — **no S22 measurement reads the temporal split at all**.
So 41,377 rows are removed from training for a holdout the stage does not score.

Compounding it, **49,186 rows (19.11%) are held out by some split and train-side on `file`** — 35,362
of them non-mathlib, **54.8% of the entire non-mathlib corpus**. They are neither trained on nor in
any evaluation population.

### 4.4 · Consequence two: the yield gate and the epoch price count different populations

This is the sharpest structural finding in the review, and it is a **specification gap, not a
violation** — the gate text pins its own numerator explicitly.

| | corpus_v2 | corpus_v3 | ratio |
|---|---:|---:|---:|
| emitted rows | 192,836 | 257,349 | **1.334549** ← gated, `yield_refuse_below = 1.25` |
| three-way trainable rows | 168,807 | 195,151 | **1.156060** ← ungated |
| held out | 12.46% | **24.17%** | |

`[S21]`'s yield rule exists to answer *"is there materially more unique mathematics to train on"*,
and it refuses the freeze below 1.25. Measured on emitted rows it reads 1.334549 and passes. Measured
on the rows the S22 run will actually train on — the population `[S22].epochs_per_day = 62.82` is
itself derived from — it reads **1.156060, below the same block's own refusal rung**.

Both numbers are correct and the gate is satisfied as written: `config/gates.toml:3334` states
"WHAT THE NUMERATOR MUST BE: `shard.n_examples` of the FROZEN shard". The gap is that the hold-out
fraction **doubled** between the two corpora (12.46% → 24.17%), which no projection in
`plan/P10-corpus/objective.md` anticipated, so a ratio of emitted rows no longer proxies a ratio of
trainable ones.

### 4.5 · The near-duplicate check reads one split of three, and misses every cross-library twin

`cmd_build` near-dup-checks `splits[0]` alone (`scmd/data/cli.py:2249`) — GAP-M2-014, which on
corpus_v2 left 63% of the held-out population unchecked and on corpus_v3 leaves **49,186 of 62,198 =
79.08%**, including the whole temporal side.

The cross-library vector the gate was written for is realised. Of the 27 cross-source statement
near-duplicates, **10 straddle a split boundary** — and **none of the 10 straddles `file`**, the one
split that is checked. Five straddle `temporal`, five `novel_premises`. (`as_dict` truncates
`offenders` to 20, alphabetically by discovering declaration rather than by Jaccard, so the stored
list shows 8; the missing 7 were recovered by re-running the same algorithm over the M–Z tail.)

Reading all ten statements: **eight are genuine restatements** — `Chebyshev.pi_ge'` and
`Chebyshev.primeCounting_ge'` differ only in whitespace; `Complex.Convex.rectangle_subset` ↔
`rectangle_in_convex`; `Azumaya.small_comm_square` ↔ `IsAzumaya.mulLeftRight_comp_congr`. **Two are
genuinely different theorems** (carleson's `ENNReal.rpow_{le,lt}_rpow_iff_of_neg`, where the
hypothesis flips `0 < z` → `z < 0`). `novel_premises` holds out a theorem citing a premise no
training theorem cites, and a cross-library restatement in training defeats precisely that.

Nothing compensates: `assert_no_leakage` compares declaration **names** and is blind to two names for
one statement; `cross_source_duplicates` finds all 27 but has no split awareness and, by its own
docstring, **no drop path**.

---

## 5 · Pointer supervision regressed 3.1×, and one line added after corpus_v2 froze is 76% of it

This is the largest single regression in the corpus's history and nothing in the project measures it.

**(a) Measurement.** A pointer label is a proof id `j >= V = 16,384`, decoding to dep index `j − V`
(`manifest.extra.labels = "dep_indexed_v1"`; `scmd/data/shard.py:229-236` raises on
`j >= V + k_max` with the message *"Labels are DEP-indexed, not slot-indexed"*).

| | corpus_v2 | corpus_v3 |
|---|---:|---:|
| gold slots | 429,538 | 616,881 |
| gold citations pointed at by nothing | **19,748 (4.5975%)** | **87,926 (14.2533%)** |
| rows with gold slots and zero pointer labels | **4,620** | **13,757** |

The corpus_v2 column is the instrument's calibration: it reproduces GAP-M4-002's committed triple
byte-for-byte, and it was reproduced independently by an adversarial pass writing its own reader.

**It is not a multi-library effect.** Restricted to declaration names present in *both* corpora, the
v3 rate is **13.47%**; composition explains ≈0.8 pp of the 9.66 pp move.

**(b) Code, and it is dated.** `scmd/tok/align.py:429` — `if a.text in binders:` → `non_term`, fed
by `binders = local_binders(stmt_source, proof_source)` at `:397`. Added at **`bb2c307`,
2026-08-03 15:07 UTC**, whose commit body names it *"BINDER COLLISION (M4)"*. `corpus_v2`'s manifest
is stamped **2026-08-02 18:05 UTC** — 21 hours earlier — and `extract_v2/records.jsonl` already
carried `stmt_source`, so the activation is purely the code.

The decisive evidence is a counterfactual on **corpus_v2's own inputs**, at HEAD:

| configuration | unpointed on a 21,699-slot v2 sample |
|---|---:|
| corpus_v2 shard as shipped | 989 = **0.0455781** |
| re-run at HEAD, `stmt_source` ON | 2,269 = 0.1045670 |
| re-run at HEAD, `stmt_source` OFF | 989 = **0.0455781** — exact |

corpus_v2 was provably built with the rule off. Ablation on corpus_v3's emitted rows (reproducing the
shard with **zero** residual — as-built 12,579/88,044 = 0.1428717 both ways):

| configuration | unpointed |
|---|---:|
| as built | 14.2872% |
| binder rule off | **7.039%** |
| `uncertain` rule off | 11.753% |
| both off | **4.455%** — corpus_v2's level |

The binder rule's marginal cost is **6,382 slots = 50.7% of all unpointed, and 75.6% of the v2→v3
regression**. The `uncertain` rule (genuinely new — v3's deps carry `ambiguous`/`unconfirmed` keys
that `deps_v3` did not) accounts for 2.58 pp, bounded above by the build's own
`n_uncertain_left_as_written = 17,082`.

**The mechanism is a missing stop character.** `local_binders`' step-2 scan
(`scmd/lean/deps.py:672-678`) breaks on `=>`, `↦`, `:=`, `;`, `\n` — **not on `:`** — so
`have key : Nat.succ_pos n := Nat.succ_pos n` swallows the type and demotes the genuine term
reference on the right of `:=`. Reproduced minimally:

```
local_binders(stmt, proof)              -> ['Nat.succ_pos', 'key', 'n']
dep_occurrences(..., stmt_source=stmt)  -> occurrences []   non_term [Nat.succ_pos x2]
dep_occurrences(...)                    -> occurrences [Nat.succ_pos x2]
```

`_BINDER_STOP` at `scmd/lean/deps.py:639` **does** contain `:` and is dead — one hit in the whole
tree, its own definition.

**(c) Warrant — two, and they point opposite ways.** `local_binders`' own docstring
(`scmd/lean/deps.py:643`) says **"NEVER load-bearing"**, arguing correctly that over-collection is
safe *for `verify.py`*, where stage 2 re-derives admissibility. There is no stage 2 in `align.py`: an
over-collected name costs supervision, permanently, in frozen arrays. And eight lines earlier
`align.py:421` carries exactly the carve-out this branch lacks — `if hits[0] in unsure and
a.text != hits[0]:`, with the comment *"a fully-written name is what it says regardless of what the
token would resolve to"*. Two branches, one reasoned, one not.

How wrong is the demotion? Of the 6,382 slots lost solely to it, **1,221 (19.1%)** are demoted on an
occurrence written as a **dotted** name — which cannot be a Lean local binder, so those are provably
wrong: `Set.mem_range`, `Ideal.span`, `IsScalarTower.toAlgHom`, `MvPolynomial.uniqueAlgEquiv`.
**2,768 (43.4%)** are demoted on an occurrence written as the dep's full name. At most 45% could be
the legitimate shadowing case the rule was written for.

**Nothing measures any of this.** `[S21]` has no pointer-label row; no `gates.toml` stage has a
threshold on unpointed slots. GAP-M4-002 is `open-measured-at-S17` and its headline is still
corpus_v2's 4.60%, because the 2026-08-07 audit measured a corpus built before `bb2c307` existed. Its
own claim that *"the fixture pin keeps the numbers from regressing silently meanwhile"* is false:
`tests/unit/test_missing_gold.py:169-186` asserts literals from a committed corpus_v2 dictionary and
never opens a shard, so it was green through the entire 3.1× regression.

**A corollary that belongs to another stage.** A v2-input rebuild at HEAD does **not** reproduce
corpus_v2's `proof.u16`. That bears directly on `[S25].v2_array_identity`, which WR-98 already
reports no committed code emits.

---

## 6 · S22 cannot start at HEAD — and the refusal that stops it is the best thing here

**(a) Measurement, run live.** The training path resolves its corpus inputs with an empty-string
`Namespace`:

```
_corpus_inputs(Namespace(host='node1', records='', deps=''))
  -> /data/scmd/corpus/extract_v2/records.jsonl
  -> /data/scmd/corpus/deps_v3/deps.jsonl
corpus_v3 manifest expects:  records_sha d3cacad4...  deps_sha aaf41026...
```

Those are **corpus_v2's** artifacts. corpus_v3 was built from `/data/scmd/corpus/v3d/{extract,deps,
hypo}`, whose three sha256 match `manifest.extra` exactly (re-hashed by two independent passes).

**(b) Code.** `scmd/train/run.py:786` — and the call is deliberate, not sloppy: the comment above it
records that M5 must not import M1, so path resolution is delegated to M2, which owns the versioned
directory names. `ARTIFACT_DIRS` (`scmd/lean/corpus.py:88-89`) has one `EXTRACT_DIR`/`DEPS_DIR` pair
and no shard-aware route. The resolved paths feed `premise_universe` → `premise_rest` →
`PremisePools.build` — i.e. the entire premise universe and distractor pool.

**(c) The guard fires, and this is the audit's strongest positive.** `_corpus_input_check`
(`scmd/train/run.py:939-988`), reached unconditionally through `build_provenance` → `shard_identity`
(`:1058`), re-hashes the live artifacts against the manifest's three shas and raises `RunError`.
corpus_v3's manifest carries all three; corpus_v2's `extra` carries only `hyp_bank_sha`, so v2 took
the "unrecorded" branch and v3 does not. **A `pilot40m-v3` launch refuses before its first step
rather than silently training on corpus_v2's premise universe.** That is GAP-RUNS-016's lesson
generalised into a mechanism, and it works.

**The defect is that the preflight does not know.** `make s22-preflight` runs
`scmd/train/cli.py:628 cmd_corpus_preflight`, which calls **only** `check_ambient_version`. Its own
docstring says it exists so *"the refusal costs a second rather than a day"* — and the refusal that
will actually fire is not the one it checks. `configs/pilot40m-v3.toml` documents the preflight as
the thing to run before launching.

**What this means for the fix, and why it is not one line.** Bumping `EXTRACT_DIR`/`DEPS_DIR` to
v3d's paths makes the run start *and* silently re-points every other caller that passes empty
strings — the five instruments `doc/corpus-review-2026-08-15.md` §8 identified, plus
`tools/measure/premise_frequency.py:80` — at corpus_v3, while their committed fixtures are corpus_v2
artifacts. It would also break every corpus_v2 re-derivation. The route wanted is shard-aware
resolution (the manifest already carries the three shas), not a constant bump.

---

## 7 · What is sound, at the same rigour

An unbalanced review is not trusted on its negatives, and this is the larger part.

### 7.1 · The identity is real, and its inputs are load-bearing

`corpus_id` re-derives to `4495a6dfe922184daf9d70ed2c17df8ab49ce441a10a0920e73a89698c643ef3`
**exactly** from `manifest.extra` — verified independently twice. What makes that evidence rather
than a tautology is the counterfactuals: `ambient_version = 1` gives `625cb849d6b91274`, swapping the
first two sources gives `e5c8bad1c482ab49`, dropping the source list gives `a2a43386fa76f943`. So
`[S21]`'s central claim — *two runs under different `A` are not comparable, and corpus_v3 is a
different task* — is enforced by construction rather than asserted (`scmd/common/ids.py:117-124`,
`scmd/lean/ambient.py:112`).

The three declared input artifacts hash to the bytes on disk: `/data/scmd/corpus/v3d/{deps,extract,
hypo}` = `aaf41026…` / `d3cacad4…` / `e60abba9…`, matching `manifest.extra`. Every figure in this
review that touched a corpus artifact went through those verified files.

**The source order is pinned in a committed config and guarded.** `config/hosts/node1.toml`'s 79
`[[lean.sources]]` pairs are ordered-equal to `manifest.extra.sources` and to
`LEGACY_CORPORA["4495a6dfe922184d"]`. The lane-file worry that `acquire.py` sorts by yield is
discharged: that sort feeds the sweep plan, and `--emit-sources` writes from the frozen artifact.

### 7.2 · The boundary guards can actually fail — established by mutation, not by reading

The project's characteristic defect is a test that cannot go red. Four boundary guards were tested by
mutating a scratch copy of the tree and running the suite:

| mutation | caught by |
|---|---|
| `is_premise` consults the module constant instead of the table's own prefixes | `test_an_undeclared_library_is_silently_ambient_which_is_why_this_is_a_test` — fails **on its assertion** |
| `ambient_version_of` always returns 1 | `test_the_ambient_version_is_computed_and_the_constant_never_moves` + one more |
| `_owner_rank` drops the mathlib-by-name term | `test_a_name_two_libraries_declare_is_credited_to_mathlib_not_to_the_alphabet` |
| `corpus_id` stops folding `sources` | three tests, including the parametrised re-derivation of all three published ids |

**A methodological warning worth keeping**, because it is this project's own trap arriving inside the
audit: the first mutation run reported "nothing catches it", falsely — a symlinked `conftest.py`
inserts the real repo root at `sys.path[0]`, so pytest imported the *unmutated* package while a bare
`python -c` imported the mutated one. A guard that skips is indistinguishable from one that
succeeded. Any future mutation testing here must probe `scmd.__file__` from inside pytest.

### 7.3 · `emitted_sorry_count = 0` is enforced, at the right granularity, by two detectors

597 blocks were dropped by the screen (`scmd/data/build.py:304-307`), and the reported zero is
re-measured over **emitted names only** by `classify_sorry` (`scmd/data/splits.py:874-907`) — a
whole-token regex `(?<![\w'!?])sorry(?![\w'!?])` **unioned** with the atom lexer's view. Not a file
grep and not a substring match: `sorry₁` and `sorryAx` do not match. Removing either half reddens
three named tests; removing the screen reddens a fourth. GAP-M2-026 recorded that the pre-fix probe
read **450**, so this bound went from unenforced to doubly enforced in one stage.

### 7.4 · The premise arithmetic is exactly reproducible from the build's own inputs

Replaying `premise_rest` + `encode_continuation` over the three verified inputs regenerates the
shard's premise geometry with **616,881 slots, 0 arity mismatches, 0 length mismatches** — every
stored length equals `min(true_rest_len, 72)` — and re-derives `premise.under_lp_frac = 0.917096` to
six digits. That is the strongest form of agreement available without Lean: a second implementation
reaching the same array.

### 7.5 · Contamination on the real training set is *lower* than corpus_v2's

Measured against the true 195,151-row training intersection rather than the build's larger train
side:

| population | corpus_v3 | corpus_v2 |
|---|---:|---:|
| union of held-out sides | **0.1995%** (124/62,143) | 0.3704% (89/24,029) |
| `temporal` | **0.0581%** | 0.1241% |
| `novel_premises` | **0.4898%** | 0.5809% |

The multi-library widening **diluted** contamination rather than adding to it, and
`novel_premises` — the rate GAP-M2-014 flagged as above its bound on corpus_v2 — has come below it.

### 7.6 · `K_MAX` still never binds, and the corpus is genuinely wider

Max gold deps on any row is **59** against `K_MAX = 64`, with zero rows at the ceiling — measured
from the offsets in this synthesis. Distinct premises cited rose from 105,567 to **149,842 (+41.9%)**.
And the citation topology answers a question the pilot review left open: every substantial
non-mathlib source cites mathlib heavily (median ≈45%), so the premise universe genuinely widens
rather than fragmenting into islands. What is *not* there is spoke-to-spoke citation — the maximum
non-self, non-mathlib share is `arklib` at 4.0%, and nearly every source is below 1%. corpus_v3 is
one hub with 66 spokes.

### 7.7 · The accounting identity works, including its own trap

`shard.source_count` reads **67** against a target string `"79 - 13 excluded"` (= 66), which looks
like a failure and is not. The verdict is computed from
`required_emitters = (emitting ∩ configured) − excluded` = 66, plus 13 excluded, = 79 configured
(`scmd/data/cli.py:2567-2591`). The gate text anticipated in writing that `n_sources` counts excluded
emitters and that "a source that vanished and a source excluded-but-emitting CANCEL in the
arithmetic", so it compares the required emitters instead — and the committed report's own reason
string prints `EXCLUDED YET EMITTING: manual`. `config/sources/v3-exclusions.json` (committed at
`cdca732`) is `==` to `SUMMARY.detail.source_exclusions`: same 13 names, same 13 reasons, every
reason inside `EXCLUSION_REASONS`. WR-117's "committed without its config" limb is closed.

The residual is presentational: the row *prints* an arithmetic (67 + 13 vs 79) that does not balance
while passing on one that does.

---

## 8 · What did not survive verification

Recorded because a later reader cannot reconstruct it, and because the corrections are as
informative as the findings. Every lane's three strongest claims were handed to an independent agent
prompted to refute them.

**One conclusion was refuted outright, and it is the one this review would otherwise have led with.**
The variety lane measured within-source near-duplication at **6.60% non-mathlib against 7.13%
mathlib** and concluded *"the non-mathlib rows are not more templated than mathlib"*. The numbers
survived every attack — reproduced under an exact pigeonhole prefix filter with **no false
negatives**, and by brute-force O(n²) on four sources, agreeing to the row. The **conclusion** is
false. The statistic is quadratically N-dependent (both members of a pair must be in the population),
and the populations differ 3× pooled and 10–160× per source. Size-matched:

| mathlib sampled at N = | rate | compared with |
|---|---:|---|
| 192,808 (full) | 7.13% | — |
| **64,541** | **2.95%** | non-mathlib pooled 6.69% → **2.3×** |
| **17,547** | **0.88%** | linglib 5.90% → **6.7×** |
| **7,044** | **0.45%** | foundation 10.89% → **24×** |

At every matched size, mathlib is the **less** redundant corpus. The lane had itself discovered this
sampling mechanism while explaining an earlier error of its own and did not apply it to its own
conclusion.

**A "regression" that is not one.** The variety lane reported the zero-gold stratum's
extraction-artefact half growing 13,926 → 16,842 (+20.9%) "unrepaired". True arithmetically, and
misleading: mathlib carries the entire pre-existing class **unchanged** (13,931 rows against v2's
13,926, sharing 13,920 of 13,921 names) and the new libraries *dilute* it — the rate **fell** 7.22% →
6.54% while the corpus grew 33.5%. The real finding is per-source spread: flt 29.4%, foundation
22.1%, brauergroup 21.2% against linglib 1.42%, physlib 1.46%.

**A numerator settled between two lanes.** Both agreed the published `shard.premise_truncated` rate
of 2.81% is a cross-population ratio; they disagreed on the correction, 3.60% against 3.70%. The
answer is **3.60% (22,221 / 616,881)**. A replay of the build's premise arithmetic from its three
verified inputs measured the difference **directly** rather than by subtraction: **604 slot writes
are premises whose untruncated rest is exactly 72 tokens** — 410 distinct premises, cited 604 times —
so they fill the budget without being cut. The repo already pinned that distinction:
`tests/unit/test_missing_gold.py:186` asserts `builder_n_premise_truncated <= slots_at_lp_cap` with
the docstring *"the at-cap count is the UPPER bound; exactly-full types land here too"*.

The supporting mechanism was also corrected: `n_deps_total` is **not** incremented before every
filter. Three screens precede it (`n_cross_source_loser` 89, `n_unbuilt_module` 1,351,
`n_sorry_bearing` 597), so **19,452** of the 21,489 dropped blocks contribute to the denominator, not
all of them. The cross-population charge stands; the sentence supporting it did not.

**Shares corrected, mechanism intact.** The labels lane attributed 58% of unpointed slots to the
binder rule; on the emitted population it is **50.7%** (and 75.6% of the v2→v3 regression). Its
`uncertain`-rule share moves 1.8 pp → **2.58 pp**, bounded above by the build's own
`n_uncertain_left_as_written = 17,082`. Its ablation figures move to 7.039% / 4.455%. The
attack *strengthened* the claim in two places: the as-built ablation reproduces the shard with zero
residual once run on emitted rows, and the corpus_v2 counterfactual proves the code root without
reference to any v3 measurement.

**A derivation mislabelled as a measurement.** `k_freq_maxdev = 0.014370` is an **expectation**
`[d]`, not `[m]`; at n = 257,349 a seed-0 run should read ≈0.01446 ± 0.0009. And the closed form
`E[maxdev] = P(|gold|>8)/4` reproducing it to six decimals is **algebraically tautological** given a
uniform draw and a raise-to-fit — the agreement proves nothing. The non-circular validation is that
the same estimator predicts corpus_v2's **measured** 0.012705 to within 0.000092. The driver is the
corpus's `|deps|` tail thickness (P(|gold|>8) 0.050452 → 0.057478), not a sampler defect, so
"worse than v2" must not be read as a code regression.

**A prediction that cannot currently be tested.** The distractors lane claimed `retrieval_hard` "will
again be exactly 0.000000 in the corpus_v3 pilot". The mechanism is verified — `hard_by_decl` reaches
`ScmdDataset` from no code path on any branch — but §6 means the run cannot start at all, so the
outcome is conditional. That lane's finding is also largely a **restatement** of
`doc/corpus-review-2026-08-15.md` §4; its genuinely new increment is confirmation at HEAD for
`configs/pilot40m-v3.toml`.

**A long-standing project figure is a conflation.** `decls.txt` carries **68 duplicated names over 80
extra rows** (multiplicity 2×61, 3×5, 4×1, 7×1). `CLAUDE.md` and `scmd/data/cli.py:2485` both say
corpus_v2's `decls.txt` "has 9 duplicate declaration names" — corpus_v2 has **8 names / 9 extra
rows**, so 9 was always the row count. `SUMMARY`'s `n_intra_source_extra_rows` is defined by
subtraction (`splits.py:776`) and is therefore rows; the number of duplicated *names* is computed
nowhere.

**Two figures that shifted under scrutiny without changing anything.** The zero-gold total is
**76,856–76,872** depending on how duplicate names are collapsed (188 names are duplicated in
`deps.jsonl`), not a single 76,870. And per-source row attribution is not unique: three methods give
mathlib **192,853 / 192,814 / 192,808**, so every per-source row count in this review carries ±50.
At block level, by contrast, `rec["library"]` equals `owning_source(file)` on **278,838 of 278,838** —
the ambiguity is in joining emitted rows to blocks by name, because the shard records no per-row
provenance.

**A universal claim refuted, and replaced by a stronger one.** The provenance lane claimed **every**
emitted name missing from its own source's `env-names` table is an anonymous instance, at 153/153 for
flt. Three of its four headline numbers were wrong: the corpus total is **357 rows / 347 names**, not
351; flt's row figure is **155** (153 after deduplicating names, a population switch the lane did not
declare); and the keyword histogram is **344 `instance` + 13 `theorem`**, so the universal quantifier
fails. It also enumerated 7 of the 23 affected sources, omitting mathlib's own 52. What survived, and
strengthened: the suffix mechanism holds for **344 of 344** instances once the extraction's numeric
disambiguator is stripped, against the lane's ~93%. And its "bounded harm: 3 of 795,630 citations"
is **0**, and is the wrong instrument entirely (§3.4).

**A claim whose framing was sharpened rather than broken.** `manual` — excluded `not_a_proof_corpus`
— does have one theorem in the shard, row 238,018, with an empty `BASE` confirmed from `premise_len`.
But the better description is not "an excluded source emitted a row": twelve of the thirteen excluded
sources have **zero rows in `deps.jsonl`**, so `manual`'s row is a **zero-gold row whose gold
premises were never computed**. Its proof names two constants and `Manual.` *is* in
`cfg.lean.premise_prefixes`, so `Manual.Toml.buildTypes` would have occupied a slot.
`sufficiency_violations` cannot see it, because it compares the shard against the same empty deps.
The other twelve emit nothing for unrelated reasons — `leanbridge` (89 candidate blocks) and `game`
(53) are removed by the unbuilt-module screen, `tutorial` has no theorem-with-proof at all. The corpus
is clean of twelve of thirteen by a different screen, not by the exclusion.

**A claim that understated itself.** The `env-names` refusal being writer-side only is worse than
"two stale tables": **no env-names step in the sweep finished after the guard landed at `9e02479`**,
77 of the 78 tables on disk predate it, and the guard has run in production **exactly once** —
linglib's 2026-08-17 re-run, which passed. Two of the 77 unexamined tables meet its refusal condition
today. Its bar is also *zero own rows*, and several emitting sources sit barely above it: `bet` 88,
`legendreqf` 100, `coinductive` 155.

---

## 9 · What was not measured, and why

**No Lean, no REPL, no GPU** — `s29-main150m` has owned node1's card throughout. The consequences,
each with the cost it would take:

- **Whether a decoded corpus_v3 proof still elaborates.** The one check that covers codec, labels and
  budgets at once. The 257 rows with `<unk>` in the proof provably cannot compile; the open question
  is whether the 1,678 `<unk>`-bearing *targets* are still well-formed statements. Cost: ~45 min for
  a ~600-target draw stratified over `foundation`/`quantuminfo`/`arklib`, at **8 workers, not 16**
  (the S15 memory-cliff figure: 30.789 checks/s at 10 GB against 15.5–23.7/s at ~80 GB).
- **Whether the 87,926 unlabelled citations are elaboration-correct.** They almost certainly are —
  an unrewritten occurrence already elaborated, which is the demotion rule's actual guarantee. It is
  a guarantee about the *string*, not about the supervision.
- **`repl_clean_canonical_frac` / `eval.gold_oracle_pass1` on corpus_v3.** `[S15]` requires them
  equal. Both need Lean; neither is quoted here.
- **Whether the `_<packageLowerCamel>` instance names are what Lean actually elaborates** (§7 / the
  provenance finding). That rests on the name tables' own rows plus the naming pattern, not on an
  elaborator answer.
- **Whether a model can exploit the truncation tell.** Premise slots cut at the cap are 3.60% of
  gold writes against ~8.04% of the drawable distractor universe — a 2.2× surface asymmetry on
  exactly the axis §7.1 requires distractors not to be separable on. Needs a checkpoint.
- **The realised tier mixture, slot histogram and name-collision count on corpus_v3.** Not merely
  unrun: `scmd.data.cli assemble` cannot address the shard (`BUILD_DIR = "corpus_v2"`,
  `scmd/data/build.py:66`), has no `--shard`, has no `S21` in its `--stage` choices, and
  `assemble_measurements` hard-indexes `gate["k_freq_maxdev"]` and three siblings that
  `[S21.thresholds]` does not define — so `assemble --stage S21` would raise `KeyError`. It also
  overwrites `tests/fixtures/batch_golden.npz`, which this review may not do.
- **`cross_source_duplicates` was not re-executed** — its own record says 2,522 s. Its arithmetic was
  verified (53/257,269 = 0.000206; the 80-row partition; 70 multi-library names against 89 dropped
  loser blocks) and its truncated tail recovered, but the 27 pairs are the artifact's number.
- **A v3 BM25 sweep.** ~10 min of CPU and a fresh 395 MB `hard_negatives.json` that no run would
  read (§6, and `hard_by_decl` reaches the loop from no code path). Motion, not progress.
- **`python -m scmd.lean.cli selfcheck`** — deliberately skipped against a live run; the same facts
  were established from `manifest.extra`, the host TOML and the three input shas.

---

## 10 · Proposed actions

An action that would move or add a threshold is a **proposal, never a step**, and it must say whether
the window for pre-registering it is still open. `plan/P10-corpus/AMENDMENT-2026-08-15.md` is the
worked precedent. Nothing below was done.

| # | action | cost | unblocks | needs a gate? | owner |
|---|---|---|---|---|---|
| **A1** | Give the training path a shard-aware route to its corpus inputs (the manifest already carries the three shas) — **not** an `ARTIFACT_DIRS` constant bump, which silently re-points every empty-string caller | ~4 h | **S22 starting at all** (§6) | no (code) | working thread |
| **A2** | Extend `cmd_corpus_preflight` to re-hash `records`/`deps`/`hyp_bank` against the manifest, so the refusal that will fire is the one the preflight checks | ~1 h | A1; costs a second instead of a launch | no | working thread |
| **A3** | Decide what 6,376 `<unk>` means: retrain ms16k on the v3 union (changes `tokenizer_id`, hence `corpus_id`, hence a rebuild), drop the 2,107 rows, or accept and record | decision; retrain+rebuild ≈ 1 day | every claim that the corpus is emittable (§3.1) | **yes** — `[S21]` declares no `tok.*` row and `[S4].unk_rate_max` is scoped to a mathlib population | **maintainer** |
| **A4** | Add an `<unk>` counter to `BuildStats` **and** a one-pass scan of the emitted arrays | ~1 h | catching source #80 before it ships | no | working thread |
| **A5** | Decide the binder-demotion regression: give `align.py:429` the carve-out `align.py:421` already has (`and a.text != hits[0]`), or add `:` to the step-2 stop set, or record that 14.25% unpointed is accepted | ~3 h + rebuild | **~69,500 gold citations of pointer supervision** before a 100-epoch run learns without them (§5) | no (restores prior behaviour) | working thread → **maintainer** for the accept branch |
| **A6** | Add a pointer-coverage row to `[S21]`/`[S22]` — `unpointed_gold_frac`, report-only at minimum | ~2 h | making A5 observable rather than audit-only | **yes** | **maintainer** |
| **A7** | Decide whether the yield rule should read trainable rows (1.156) beside emitted rows (1.334549) | decision | knowing whether the corpus is materially bigger *for the run* (§4.4) | **yes** — and the window is **closed**: the shard exists, so this is a proposal for the *next* freeze, disclosed as post-hoc | **maintainer** |
| **A8** | Either score the `temporal` split at S22 or record why 41,377 rows are held out for a split nothing evaluates | decision | §4.3 | **yes** — `[S22].required_measurements` | **maintainer** |
| **A9** | Re-decide `--no-renames` for non-mathlib repos, or pin `linglib`'s dating explicitly | ~1 day design | 13,626 rows (5.3% of the corpus) currently decided by one git flag (§4.2) | **yes** | **maintainer** |
| **A10** | Fix `near_duplicate_pairs(splits[0], …)` to check all three splits | ~2 h | 79.08% of the held-out population (§4.5), GAP-M2-014's deferred fix | no | working thread |
| **A11** | Make the five `_corpus_inputs` instruments refuse on `records_sha`/`deps_sha` mismatch | ~2 h | trusting **any** v3 measurement from a shipped instrument | no | working thread |
| **A12** | Make the `env-names` refusal reader-side as well as writer-side, and re-dump or reject the two pre-guard tables | ~2 h | the next build, not this one | no | working thread |
| **A13** | Correct three report strings that state literals rather than measurements: `scmd/data/cli.py:2433-2435`'s corpus_v2 constants (`0.928`/`7.2%`/`0.965`/`3.5%`), `:2437`'s interpolated `holdout_file_count` ("from 408 files" against a measured 946), and `:2625`'s hardcoded "243 missing names" (computed value 155; the ledger it was copied from says 240) | ~1 h | report rows that state their own corpus's numbers | no (prose) | `stage-audit` |
| **A14** | Correct the "9 duplicate declaration names" figure in `CLAUDE.md` and `scmd/data/cli.py:2485` — it is 8 names / 9 rows on v2, 68 names / 80 rows on v3 | ~30 min | — | no (prose) | `stage-audit` |
| **A15** | Update GAP-M4-002's headline from corpus_v2's 4.60% and record that its fixture pin cannot detect a regression | ~30 min | — | no (ledger) | `stage-audit` |

**A1 and A2 are the only ones on the critical path**, because S22 cannot start without A1. **A5 is the
one that most changes what S22 measures**, and it is cheap; deciding it after the run is deciding it
too late. **A3 is the only one that would change `corpus_id`.**

**Deliberately not proposed:** rebuilding corpus_v3 to fix any of this. It is ~48 min of CPU
(`wall_s = 2890`) plus the deps/extract chain, it changes `corpus_id`, and A3/A5 should be decided
first — a rebuild under an unresolved tokenizer and an unresolved label rule would have to be
discarded. Also not proposed: building a v3 BM25 cache (§9), or per-cause label-drop counters, which
produce no number until a rebuild.

---

## 11 · Fragility register

**Which code must not change without measuring the corpus again.** Ranked by silence × blast radius,
not by how likely anyone is to touch it. An entry is earned only with all four fields, and
`Guarded by:` must say whether the named test *can actually fail* — several below were established by
mutating a scratch copy of the tree and running the suite, which is the only way to know.

### FR-1 · The premise/ambient boundary
**Code:** `scmd/lean/ambient.py:284` — `return m is not None and m.startswith(self.premise_prefixes)`
(and `:289`). The expression, not the module: `self.premise_prefixes` rather than the constant.
**Holds:** a declaration is a premise iff its module is under one of the 79 sources' prefixes.
`ambient_version = 2`, `corpus_id 4495a6df…`.
**Silent failure:** replacing `self.premise_prefixes` with `DEFAULT_PREMISE_PREFIXES` makes **64,416
non-mathlib emitted declarations ambient** — free, never occupying a `BASE` slot. No error, no log
line, and `sufficiency_frac` still reads 1.0 because sufficiency is checked against the ambient it
was handed.
**Guarded by:** `test_an_undeclared_library_is_silently_ambient_which_is_why_this_is_a_test`
(`tests/unit/test_corpus_sources.py:42`). **Verified by mutation: it fails, on its assertion, not on
an import.** This is the project's worst hazard and it is the best-guarded thing in it.

### FR-2 · `align.py`'s binder demotion — *the live one*
**Code:** `scmd/tok/align.py:429` — `if a.text in binders:`, fed by `:397`
`binders = local_binders(stmt_source, proof_source) if stmt_source else frozenset()`.
**Holds:** pointer supervision. **87,926 of 616,881 gold citations unlabelled (14.2533%)** on
`4495a6df…`, of which this line causes 50.7%.
**Silent failure:** already occurred, at 3.1×, undetected for sixteen days. Widening
`_BINDING_HEADS`, or changing a stop character in `deps.py:672-678`, moves tens of thousands of
pointer labels. Nothing errors: the *string* is unchanged (an unrewritten occurrence is
elaboration-safe by definition), so `render_exact_frac` stays 1.0, `sufficiency_frac` stays 1.0,
`n_examples` is identical — and **`corpus_id` does not move, because it folds input digests and build
config, not code.**
**Guarded by:** `tests/unit/test_tok_align.py:229` (one hand-written `Hom.h` case) and
`test_lean_deps.py:304,311` (two hand-written binder sets). All three can fail **only on their own
literals**; no test reads a corpus-scale label rate, and `gates.toml` has no unpointed row at any
stage. `tests/unit/test_missing_gold.py:169-186` looks like the guard and is not — it asserts
corpus_v2 literals from a committed fixture, never opens a shard, and was green throughout.

### FR-3 · The tokenizer's alphabet against its corpus
**Code:** `scmd/tok/pure.py:211` — `ids = [self.vocab.get(s, UNK_ID) for s in self._symbols(word)]`
(and the HF path's equivalent), reached from `scmd/data/build.py:343` and `:422`, neither of which
counts the result.
**Holds:** every emitted token is in-vocabulary. **Already violated**: 6,376 `<unk>` in 32,212,454
ids, against corpus_v2's 0 in 21,240,825 on the same artifact.
**Silent failure:** any new source, mathlib pin or notation change adds `<unk>` with no raise and no
counter. `n_uncodable` counts `LayoutCodec.check` refusals — a different thing — and reads 0, which
is correct and reassuring and irrelevant.
**Guarded by:** **nothing on the build path.** `[S4].unk_rate_max = 0.0` is a real bound that *can*
fail, but only over whatever `--records` it is handed, and `scmd/tok/cli.py:172-173` defaults to
`extract_v2`. It cannot fail for corpus_v3 unless someone passes v3's records by hand. No test reads
a shard and counts id 7.

### FR-4 · `ARTIFACT_DIRS` as the only route to a corpus's inputs
**Code:** `scmd/lean/corpus.py:88-89` — `EXTRACT_DIR = "extract_v2"`, `DEPS_DIR = "deps_v3"`, reached
with empty-string args from `scmd/train/run.py:786` and `:970`, `scmd/data/cli.py:565-570`, and seven
`tools/measure/` passes.
**Holds:** the S22 run refuses rather than training on corpus_v2's premise universe — because the
shas differ (§6).
**Silent failure:** bumping the constants to v3d's paths makes the run start *and* silently
re-points every empty-string caller, including instruments whose committed fixtures are corpus_v2
artifacts, and breaks every corpus_v2 re-derivation. Nothing errors; the files exist at both paths.
Demonstrated in the other direction: `holdout_contamination.py --shard corpus_v3` finds only **23,639
of 62,143** held-out names in `extract_v2` and would exit 0 having skipped 62% of its own population.
**Guarded by:** `_corpus_input_check` (`run.py:939-988`) guards the *training* path and works. It
cannot see a caller that resolves to the right corpus for the wrong reason, and it guards no
instrument.

### FR-5 · `deps_by_name.get(name, ())`
**Code:** `scmd/data/build.py:311` — `deps = list(deps_by_name.get(name, ()))`.
**Holds:** 16,828 emitted names (6.54%) take the default and receive an empty `BASE`;
`sufficiency_frac = 1.0`.
**Silent failure:** `.get(…, ())` cannot distinguish "resolved to zero dependencies" from "was never
resolved". Any upstream shrink — a name table going empty, a dump snippet regressing, a module
dropped from a header — converts lost dependencies into short `BASE` sets, and `sufficiency_frac`
cannot see it because it is re-checked against the same dict. This is the same expression
`config/sources/v3-exclusions.json` cites as its reason for excluding `leanbridge` rather than
repairing it, firing on 6.5% of the shipped corpus under a different cause.
**Guarded by:** `shard.own_name_coverage_min` is the only live detector, is **report-only**, and is a
*proxy* — it sees a source's own target names, not the premises its rows cite. A corpus_v2 control
(7.22%) shows v3 is not a regression, which is the one reassuring thing here.

### FR-6 · The exclusion list is read at one site, and it is the reporting one
**Code:** `scmd/common/paths.py:635` `source_exclusions()`, whose sole call site is
`scmd/data/cli.py:2315` — written into `SUMMARY.detail` for the accounting row. `build_examples`
(`scmd/data/build.py:222-320`) takes `keep_files`, `unbuilt`, `sorry_names`, `own_names`, `source_of`
and **no exclusion set**.
**Holds:** 13 exclusions; config `==` SUMMARY; `sources.excluded_count = 13`.
**Silent failure:** adding a source to `v3-exclusions.json` to balance the identity changes **no row
of the shard** — the source keeps emitting. `manual`, excluded `not_a_proof_corpus`, has one theorem
in the corpus with an empty `BASE`.
**Guarded by:** `tests/unit/test_data_build_cmd_seam.py:289-356` exercises the identity's verdict for
missing/excluded/emitting combinations and can fail. **Nothing asserts that an excluded source emits
zero rows** — the tests read the accounting row, never the shard.

### FR-7 · The non-anchor stamp comparison in the temporal split
**Code:** `scmd/data/splits.py:372` —
`held |= {f for st, _, f, name in keyed if name != anchor and st >= cut_stamp}`.
**Holds:** 3,889 of 13,028 files held (mathlib 370/7,410 = 4.99%, non-mathlib 3,519/5,618 = 62.6%),
41,377 rows = 16.06%, and the 13 zero-trainable sources.
**Silent failure:** changing `>=` to `>`, changing `TEMPORAL_ANCHOR`, or **re-pinning mathlib
forward** — which moves the cut date and rescues whole libraries into training — moves tens of
thousands of rows with no error. `assert_no_leakage` passes, both sides stay non-empty,
`shard.temporal_test_frac` is report-only by pre-registration, and `basis` is free text nothing
parses.
**Guarded by:** seven tests at `tests/unit/test_data_splits.py:602-748`, including a
`gates.toml`-vs-code anchor check, all asserting values on synthetic dates and all able to fail. None
constrains the realised proportion on a real corpus, and no gate bounds `temporal_test_frac`.

### FR-8 · `--no-renames` applied to 78 non-mathlib repositories
**Code:** `scmd/data/splits.py:250` — `"--no-renames"` in the `git log` argv, whose docstring
justifies it *for mathlib*.
**Holds:** every file-creation date, hence the temporal partition. **`linglib`: 17,202 rows held
under the flag against 3,576 without it.**
**Silent failure:** dropping the flag or adding `--follow` re-dates every renamed library — a
13,626-row swing (5.3% of the corpus, 33% of the temporal holdout) with no error, because renamed
paths never appear as `A` and undated files sort oldest into train (`splits.py:284`).
`file_creation_dates` returns a full, well-formed dict either way; nothing looks at its entropy.
**Guarded by:** **nothing.** No test passes a rename through `file_creation_dates`; only offset
*parsing* is tested.

### FR-9 · `near_duplicate_pairs(splits[0], …)`
**Code:** `scmd/data/cli.py:2249`.
**Holds:** `shard.near_dup_frac = 0.00392` against a bound of 0.005 — 78% of the bound, the tightest
judged margin in the freeze — describing 20.92% of the held-out population.
**Silent failure:** reordering the `splits` list at `cli.py:2245` (putting `temporal` first reads more
naturally) re-points the gated row at a different split with a different rate, and `[S21]` still
renders green because the row exists and has a number. Changing `SHINGLE_N` or the blocking cutoff
moves the measured rate without changing one byte of the corpus.
**Guarded by:** no test asserts that `splits[0]` is the `file` split or that the gated row's
population is the one its prose names. GAP-M2-014 names the defect and defers the fix.

### FR-10 · The `env-names` refusal is writer-side only
**Code:** `scmd/lean/cli.py:865` `own = own_modules_in_table(src, u)` inside `cmd_env_names`; the
reader at `:1175` checks only `if not names.is_file():`.
**Holds:** 78 tables on disk, **0 `.rejected`**, and two (`leanbridge`, `flttest`) meeting the
refusal condition `own_modules_in_table(...) == ∅` — both written *before* the guard landed at
`9e02479`.
**Silent failure:** a table written before the guard, or by any other path, is loaded with only an
existence check, and every citation it cannot resolve becomes a dropped dependency rather than an
error — GAP-M1-008's mechanism, which cost 23.4% of one source's declarations.
**Guarded by:** the writer path only. **Nothing re-checks at load.** Harmless for *this* corpus (both
sources are excluded and emit zero rows); the entry is about the next build.

### FR-11 · `BUILD_DIR` as the assemble pass's shard
**Code:** `scmd/data/build.py:66` — `BUILD_DIR = "corpus_v2"`, read at `scmd/data/cli.py:1047` and
`tools/measure/sibling_supply.py:171`.
**Holds:** every `assemble.*`/`names.*` figure in the repo is of `9831f3a0501bc66a`. There is no v3
counterpart, and `assemble --stage S21` would `KeyError` on four thresholds `[S21]` does not define.
**Silent failure:** flipping it to `"corpus_v3"` to make `assemble` see v3 also re-points `make
shards`, whose `--out` is optional and whose write has no overwrite guard — i.e. the frozen shard is
overwritten. Both directories exist and both are valid shards, so nothing errors.
**Guarded by:** nothing that can fail here. `test_data_corpus_identity` checks `LEGACY_CORPORA` ids,
a different property.

---

## 12 · Method, and what would falsify this

**Six lanes, six adversarial passes, and the corrections are the evidence the method worked.** One
central conclusion was refuted outright (§8's near-duplication reading), one universal claim was
refuted and replaced by a stronger one (§3.4), two "regressions" turned out to be dilutions, one
derivation was relabelled from `[m]` to `[d]`, one numerator was settled between two lanes by direct
measurement, and one lane's own headline was corrected **upward** by its adversary. A review whose
findings all survive has not been checked.

**What is quoted and what is measured.** Every figure in §1 was computed for this review from the
shard's offset arrays. Everything attributed to `[S21]` is quoted from `reports/S21-M2-dataset.json`
with its `evidence_id 2c65cd5d3ee58611`. Nothing here writes into `reports/`, and nothing here can:
`tools/scoreboard.py verify` exits 0 with its three pre-existing stale-gate warnings unchanged, and
`git status` shows this file as the only addition.

**The three things a reader should not over-read.**

1. **Per-source row counts carry ±50.** Three attribution methods give mathlib 192,853 / 192,814 /
   192,808, because the shard records no per-row provenance. At *block* level the ambiguity vanishes
   (`rec["library"]` equals `owning_source(file)` on 278,838 of 278,838), so per-source *rates* are
   sound and per-source *counts* are approximate. The one exception is §4's per-source split table,
   which was reproduced against `SUMMARY.detail.examples_per_source` with zero mismatches by two
   independent replays of the build's own sequence.
2. **Jaccard ≥ 0.9 is a heuristic with no external warrant.** `grep -rni "jaccard|shingle|minhash"
   references/ whitepaper.md` returns one unrelated hit. The threshold and the normalisation both
   originate in `scmd/data/splits.py` and `config/gates.toml` and nothing else. Two of the ten
   straddling pairs in §4.5 are genuinely different theorems.
3. **Nothing here was verified through Lean.** The claim most needing it is §3.1's: whether the
   1,678 `<unk>`-bearing *targets* are still well-formed statements. §9 prices that check.

**What would falsify the central finding.** §2 rests on the claim that the corpus is 25%
non-mathlib and the trainable set 13.3%. It falls if either the per-source attribution is wrong — it
was reproduced three independent ways with zero mismatches, including through a build-time path
(`manifest.extra.tactic_spans.spans_by_source`) that never touches `splits.py` — or if the S22 run
uses a different split predicate, which `configs/pilot40m-v3.toml`'s inherited
`split = "file,temporal,novel_premises"` and pinned `n_examples = 195151` rule out. I could not break
it and neither could an agent instructed to.

**And the corpus is sound where it claims to be sound.** `corpus_id` re-derives to 64 hex characters
with its inputs provably load-bearing; the premise/ambient boundary — this project's worst hazard —
is guarded by a test that mutation testing shows *does* fail; `emitted_sorry_count = 0` went from
unenforced to doubly enforced in one stage; the premise arithmetic replays exactly from the build's
own inputs; contamination on the real training set is *lower* than corpus_v2's; `K_MAX` never binds;
and the guard built after GAP-RUNS-016 will refuse the S22 run rather than let it train on the wrong
premise universe. The defects are almost all in the layer that *reads* the corpus, not in the corpus
— which is the same conclusion `doc/corpus-review-2026-08-15.md` reached about the pilot, at a
different scale and for different reasons.
