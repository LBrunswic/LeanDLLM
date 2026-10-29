# Tokenization lane: corpus_v5c

**2026-09-28 · code: worktree `corpus/v5c-premise-boundary` @ `0fc3df9` (`git diff 508d056 0fc3df9 --
scmd/` is empty, so this is the code that built the shard) · host node1 · corpus_id
`d8edcd7502f2560e53864e5f8ea995408613d3b739ee253490532574cb0e2386` · tokenizer ms16k `20a1bae6…`**

This is analysis, not evidence. Every figure below was measured on 2026-09-28 by one of the scratch
instruments in `/data/scmd/scratch/v5c-review/tmp/tokenization/`, or it is quoted with its source.
Nothing here can satisfy a gate, and nothing was written into any repository. No Lean was run.

This review covers a **different corpus** from the tokenization baselines. The S4/S5 figures in the lane
brief are mathlib-era (corpus_v2), and they are cited, not recomputed. `[S43c]` declares no `tok.*`
row, so corpus_v5c has **no committed round-trip, render or compression figure of its own**. That makes
most of what follows a first measurement.

---

## 0 · The lane's five questions, answered

1. **Does text survive the round trip? Yes, byte-exactly, relative to what the build meant to
   encode.** This holds over the **full population**, not a sample:
   - All 697,393 targets and all 697,393 proofs decode back to the build's own text.
   - All 7,581,162 slot writes equal the premise's rendering re-encoded from `records.jsonl`.
   - The build's own code reproduces the shard's ids and spans exactly on a 20,000-row stratified
     sample, with the HF tokenizer and with `PureTokenizer`.

   The catch is the phrase *relative to what the build meant to encode*. Targets and slots are **not
   the source**: `_from_source` flattens all whitespace, and it strips only a leading docstring and
   leading attributes. On 10⁴–10⁵ slot writes that changes what the text means (§3 N1, N2).

2. **Truncation:**
   - `Lt` and `Ly` never truncate. They refuse, and they refused 174 blocks, all FLT giants.
   - `Lp` cuts **76,913 slot writes (1.01%)** of **45,774 distinct premises**.
     - **21,687 of those premises (28,247 writes) lose their entire conclusion**: the kept prefix ends
       before the top-level `:`.
     - The cuts sit in FLT flagship and theorem-shim rows. 39.5% and 47.7% of those rows carry an
       at-cap slot, against 0.61% of mathlib rows.

3. **Layout and indentation.** Proofs are intact:
   - every proof is byte-exact, including indentation (deepest indent 65 spaces, longest proof 967
     lines);
   - no tab, CR or NBSP occurs in any of 849,937 statements or proofs.

   Targets and slots carry **no layout at all**: 0 layout tokens in either array, by design. That
   design is warranted only for pretty-printer wrapping, not for source text (N1).

4. **The 2,038 `<unk>` refusals** are **all FLT** and **subject-selective**:
   - By source: flt_p2m 1,966 (1,792 helpers, 174 flagship solutions), flt_theorems 44,
     flt_definitions 28, mathlib 0.
   - By subject: P2M `RationalLattice` lost **51.6%** of its rows, P2M `GaloisRep` 10.6%, and flt_definitions'
     `GaloisRep.*` 50% (24 of 48), `PadicAlgCl` 7.6%, `ValuationSubring` 4.5%.
   - By character: U+0304 COMBINING MACRON (the `ℚ̄` notation) drives 1,577 of them (77%), then `Ẑ`
     (164 rows), `ĵ`, `⨳`.
   - 312 rows were refused **only because a BASE slot** carries such a character; their own target and
     proof are clean.
   - The existing `ms16kv4` artifact represents 1,742 of the 2,038 (85.5%), and it represents all 573
     characters v5c ships.

5. **Is ms16k a good fit for v5c's streams? No, on four measured counts.**
   - **Compression.** v5c's streams encode at 3.04 (target), 3.33 (proof) and 3.10 (slot) chars/token,
     against the card's 3.8206.
   - **Alphabet.** 2,038 blocks are refused (item 4).
   - **Comment vocabulary.** 2,087 ids (12.7%) are ≥ 90% comment vocabulary in the fit text, and they
     carry 0.23% of v5c's tokens.
   - **Fragmented FLT vocabulary.** `CerednikDrinfeld` and `LanglandsTunnell` cost 9 tokens each, and
     the shim tactic `p2m_exact_reverting` costs 7 tokens × 29,018 proofs. The pieces that do exist,
     such as `eld` and `arti`, were learned from mathlib *comments*.

   It also fails Article 13(a)(2): no `fit_text` record. The `ms16kv4` alternative fixes the alphabet
   but not the fit (§3 N5).

---

## 1 · Instruments

All instruments are run from the v5c worktree with
`PYTHONPATH=$PWD PYTHONNOUSERSITE=1 OMP_NUM_THREADS=4 nice -n 10 ~/miniconda3/envs/scmd/bin/python <script>`.
Outputs sit beside each script in `/data/scmd/scratch/v5c-review/tmp/tokenization/`.

| id | script | what it does | wall · peak RSS |
|---|---|---|---|
| T1 | `t1_arrays.py` | Full-corpus census of the shard's arrays: tokens, pointers, `<unk>`, specials, layout tokens per stream; vocab use; length distributions; at-cap slots | 2.4 s |
| T2 | `t2_fullpop.py` | **Every row.** Decodes target and proof (one layout decode, a marker per pointer) and aligns them against `target_text(decl)` and `proof_source`. Every text run must match byte-for-byte, and every marker must consume a written form of `deps[j]`. Compares every slot write to the records-derived re-encoding. Truncation anatomy; flatten hazards. Uses no `scmd.tok.align` code | 4 min 18 s · 8.6 GB |
| T3 | `t3_exact.py` | 20,000 rows (4,000 per role, seed 13013) re-labelled with the build's own call sequence (`build.py:543-640`), with HF **and** Pure, compared id-for-id. Per-stream chars/token under ms16k and ms16kv4. Replays the build's refusal chain over all 6,577 non-emitted blocks | 2 min 35 s · 4.1 GB |
| T3b | `t3b_unk_all.py` | T3's replay with every `<unk>` refusal dumped (subjects, characters) | 28 s |
| T4 | `t4_commentvocab.py` | Re-tokenises ms16k's own 7,761 train files (split sha `76acfc79`, the card's) as whole files and attributes each token to comment or code, using the constitution's `comment_spans`, copied into `common.py`. Joins the result with v5c's per-id usage | 44 s |
| T5 | `t5_render_fidelity.py` | The ledger's own GAP-M2-032/033 rules, applied verbatim to targets **and every distinct slot**, weighted by citation, plus comment-lead, own-name and body-`:=` flags | 1 min 46 s · 1.8 GB |
| T6 | inline → `t6_name_tokens.json` | Target tokens spent on the target's own spelled name | 20 s |
| T7 | inline → `t7_spans.json` | Tactic-span separability over all 2,370,153 stored span pairs | 60 s |
| T9 | inline → `t9_v4_alphabet.json` | Is every character v5c ships in ms16kv4's alphabet? | 2 s |
| T10 | `t10_ptr_origin.py` | On T3's sample, which proof pointers the elaborator (`.ilean`) placed and which the text rules placed | 1 min |
| probes | inline | GAP-M4-003 decode probe; the `@`-swallow scan; the exotic-whitespace scan; the truncation-counter reconciliation; bank-vs-source surface features | seconds–1 min |

**Cross-checks that license the instruments:**
- **T5 reproduces the ledger's target counts exactly:** GAP-M2-032 9,432 and GAP-M2-033 16,229. Those
  counts come from the maintainer's `/data/scmd/data/v5c/analysis/target_defects.py`.
- **T3's replay reproduces every build refusal counter exactly:**
  - cross-source 210 · `<unk>` 2,038 · unrenderable 3,890 + 9 (bank-refused) = 3,899 · aesop/grind
    186 · no source 1 · over K 69 · over Lt 162 · over Ly 12;
  - total 6,577, with **0 blocks emittable but not emitted**.
- **T4 agrees with an independent instrument.** T4 finds 16,256 ms16k ids used on the tokenizer's own
  train files. The v5b vocabulary study (`tools/measure/vocab_study.py`, branch
  `worktree-bridge-cse_014CamU76GWGL7zw8X3pW2cw`, not merged) reports the same **16,256**.
- **T4 matches the constitution.** It reproduces Article 13's 21.11% comment share of ms16k's fit
  characters exactly (18,183,644 / 86,148,648).
- **T2 matches Article 13's corpus-wide audit.** T2 counts 21,842 slot writes carrying comment text; the
  audit counts 21,829.

---

## 2 · Positives

Each positive is given with its three roots: (a) the measurement, (b) the code that holds it, (c) the
warrant.

### P1 · Every target and every proof decodes byte-exactly to the text the build encoded
- **(a) Measurement.**
  - T2 over all 697,393 rows: `target_ok` = `proof_ok` = 697,393 in every role, 0 alignment failures.
  - Every pointer consumes a written form of its own dep:
    - proof pointers (8,118,843 = T1's count): all `exact` or dotted-`suffix`;
    - target pointers (6,666,982): all `exact` or dotted-`suffix`, **0 `other`**. 607 of them also
      swallow a `@` (N6).
  - T3, on 20,000 rows (4,000 per role): decoding with pointer → `deps[j]` equals `canonical_text` for
    20,000/20,000 proofs and 20,000/20,000 targets. corpus_id `d8edcd75…`.
- **(b) Code.**
  - Labels are built by cutting the canonical string at each occurrence and encoding the pieces
    (`scmd/tok/align.py:733-806`). `_emit_labels` refuses a cut that does not spell the slot's name
    (`:792-794`).
  - The model-side renderer resolves pointers and then decodes the layout **once**
    (`scmd/tok/render.py:80-108`), which is the only order that keeps spaces around pointers.
- **(c) Warrant.** `[S4].roundtrip_frac = 1.0` (`config/gates.toml:999`) and S5's
  `render_exact_frac = 1.0` are mathlib-scoped. **No `[S43c]` row measures this on v5c.**

### P2 · Every slot write equals its records-derived rendering, and the cache is consistent
- **(a) Measurement.** T2, all 7,581,162 writes: `ids_equal` 7,581,162, `ids_differ` 0.
  - 671,070 distinct premises: 622,944 rendered from a record's `stmt_source`, 48,126 from the bank;
    **0 through the `pp_type → _from_source` path**, which would delete the type's first token.
  - Of the untruncated distinct premises, 625,296/625,296 decode exactly.
  - Of the cut ones, 45,774/45,774 decode to a **prefix** of their rest: no cut splits a layout marker
    or garbles text.
  - T3 sample: 320,489/320,489 slot writes equal under `PureTokenizer` too.
- **(b) Code.** `scmd/data/build.py:644-703`: one cached rendering per premise, `encode_continuation`
  (`scmd/tok/align.py:707-730`), and prefix truncation (`build.py:696-702`).
- **(c) Warrant.** §5.3's rule that one slot serves every occurrence (the `build.py:645-648` comment).
  No gate measures it on v5c.

### P3 · The build re-derives exactly with its own code, and the model-side decoder agrees with the build-side encoder
- **(a) Measurement.** T3, on 20,000/20,000 sampled rows:
  - target ids, proof ids and span pairs recomputed with the HF tokenizer the build used equal the
    shard;
  - `PureTokenizer` gives the same ids, which is Pure ≡ HF parity on v5c text, FLT included;
  - `sample_bad = []`.
- **(b) Code.** The build calls HF (`scmd/data/cli.py:2187-2192`; `v5c_run.sh` passes no `--pure`).
  Every node1 decode path is `PureTokenizer` (`scmd/tok/pure.py:239-250`).
- **(c) Warrant.** `pure.py`'s docstring (lines 11-13) promises parity. Until now that promise was tested
  on mathlib fixtures (`tests/unit/test_tok_tokenizer.py:47-70`); this extends it to FLT.

### P4 · Refusal accounting is exact, and `<unk>` is truly zero
- **(a) Measurement.**
  - T1: **0 id 7** in 365,648,814 non-pointer tokens across the target, proof and premise arrays, and
    0 special ids 0–6 in content.
  - T3's replay reproduces all eight refusal counters of `[S43c]` `v5c.refusals`. Every one of the
    6,577 non-emitted blocks is attributed.
- **(b) Code.**
  - The `<unk>` scan (`scmd/data/build.py:707-720`) runs before `n_emitted` so the identity holds. It
    filters pointers before scanning (`:712`).
  - `DROP_COUNTERS` is the single itemisation (`:95-121`).
- **(c) Warrant.** `[S43c.thresholds].unk_rows_max = 0` ("--refuse-unk is mandatory (Article 6)",
  `config/gates.toml:5054`); Article 7.

### P5 · Proof layout survives in full, and the codec's refusal classes are empty on v5c
- **(a) Measurement.**
  - T2: all 697,393 proofs are byte-exact, and 493,695 of them are multi-line.
  - There are 5,755,788 layout tokens, 6.83% of proof tokens (T1). The atlas records a deepest indent
    of 65 and 967 lines at most.
  - Exotic-whitespace scan: **0** characters matching `[^\S \n]` in the `stmt_source` or
    `proof_source` of all 849,937 declarations, and `n_uncodable = 0`.
- **(b) Code.** `scmd/tok/codec.py:199-227` (the check, then `↵<n>` plus Metaspace) and `:271-289`
  (decode).
- **(c) Warrant.** GAP-TOK-001 and `codec.py:3-13`: "Lean 4 is indentation-sensitive".

### P6 · Tactic spans stay separable on v5c, and they are exact where they exist
- **(a) Measurement.**
  - T7 over all 2,370,153 stored span pairs: **0** token overlaps between antichain spans, 0 nested,
    0 out of bounds, 0 empty.
  - The build's exactness: 2,367,966/2,370,153 = 0.99908 (manifest).
  - T3: span pairs re-derive exactly on 20,000 rows.
  - Coverage: 538 of the 519,415 rows the atlas flags `has_tactic_proof` lack spans. The 46% of mathlib rows without spans
    are term-mode proofs.
- **(b) Code.** `scmd/tok/align.py:871-923` maps spans through the label construction's own cut
  arithmetic. The trailing-delimiter split is `scmd/tok/artifacts.py` `TRAILING_DELIMS`.
- **(c) Warrant.** `[S5].span_separable_frac_min = 1.0` (`config/gates.toml:1054`), whose comment
  (`:1050-1053`) names exactly this silent failure. Mathlib-scoped; no v5c row.

### P7 · 99.6% of proof pointers sit where the elaborator's own reference starts
- **(a) Measurement.** T10 on T3's sample: the build's `n_resolved_pointed` over applied occurrences is
  335,387/336,700 = **99.61%**.

  | role | elaborator-placed |
  |---|---:|
  | solutions | 99.74% |
  | helpers | 99.06% |
  | shims | 100% |
  | Definitions | 99.47% |
  | mathlib | 99.61% |

  The build ran **without** [S15]'s don't-rewrite-an-uncertain-resolution rule: `full_build.log`
  says "predates the ambiguous/unconfirmed name lists", and `deps_carry_uncertain = False`. Its
  exposure is therefore at most the ≤1,313 text-rule occurrences in the sample, of which ≤618 rewrite
  an abbreviated form.
- **(b) Code.** `dep_occurrences(pointer_rules="v3", resolved_refs=…)` (`scmd/tok/align.py:454`),
  called from `scmd/data/build.py:602-609`.
- **(c) Warrant.** The release doc's §"Pointer rules v3"
  (`doc/corpus-v5-releases.md:285-318`).

### P8 · `Lt` and `Ly` are not binding
- **(a) Measurement.** T3's replay: `Lt` refused 162 blocks (84 flagship solutions, 76 theorem shims,
  2 helpers) and `Ly` refused 12 (all flagship solutions). That is 0.025% of blocks, 0 of them mathlib.

  | | refused blocks' length | largest emitted |
  |---|---|---|
  | `Lt` | 8,198–21,992 tokens (median 9,779; median statement 36,706 chars) | target 8,190 tokens |
  | `Ly` | 16,639–33,503 tokens | proof 15,890 tokens |

- **(b) Code.** `scmd/data/build.py:586-588` and `:638-640`. Both drop the block rather than truncate
  it.
- **(c) Warrant.** v5b chose a superset geometry "as wide as the format allows"
  (`doc/corpus-v5-releases.md:112-130`). Narrowing is a training-time choice (`tools/corpus/v5_filter.py`).

---

## 3 · Negatives

### N1 · Targets and slots are whitespace-flattened, and on this corpus flattening changes meaning
- **(a) Measurement.** Flatten hazards on the **stripped source**, over the whole population:

  | hazard | targets (rows) | slots (distinct / writes) |
  |---|---:|---:|
  | multi-line `by` block (`by␤…`, GAP-M2-032's shape): `by t1␤  t2` becomes `by t1 t2`, a different parse | 10,137 | 14,042 / 103,129 |
  | multi-line `where` (fields lose their `sepByIndent` separators, so the flat text does not parse) | 2,167 | 14,854 / 289,201 |
  | `--` line comment followed by more text (flattening pulls the text **into** the comment) | 339 (mathlib) | 396 / 15,747 |
  | leading comment whose `--` marker the name-dropping step **deletes** (prose, then keyword, then the real name) | 152 | 210 / 15,219 |

  Verbatim from shard decodes:
  - row 16627 `NonUnitalSubalgebra.map_toSubmodule`: `{f : F} : -- TODO: introduce a better coercion … (⟦1⟧ f S).toSubmodule = ⟦2⟧ (⟦3⟧ f) S.toSubmodule`.
    The entire conclusion sits inside a line comment.
  - row 16558 `NonUnitalAlgHom.map_smul`: `NonUnitalAlgHom.map_smul Marked as `@[simp]` because … can't be. protected theorem map_smul (f : A →ₛₙₐ[φ] B) …`.
  - slot `mul_inv_cancel₀` (5,087 citations): `should take priority over `IsUnit.mul_inv_cancel` lemma mul_inv_cancel₀ (h : a ≠ 0) : a * a⁻¹ = 1`.
    Its source is `@[simp high] -- should take priority…␤lemma mul_inv_cancel₀ …`.

  71% of targets (495,201) had a multi-line source statement. T1 finds 0 layout tokens in the target
  and premise arrays.
- **(b) Code.**
  - `scmd/data/premise.py:147`: `s = _WS.sub(" ", strip_attributes(stmt_source)).strip()`.
    `_from_source` renders every target (`scmd/data/build.py:322-330`) and every SOURCE slot
    (`:654`).
  - `strip_attributes` (`scmd/lean/verify.py:101-156`) removes only a leading `/--` and `@[…]`.
  - The name-dropping loop (`premise.py:152-156`) deletes whatever token comes first. On a
    comment-led statement, that token is `--`.
- **(c) Warrant: none for source text.**
  - The only stated reason is "THE PRETTY-PRINTER'S LINE BREAKS ARE NOT CONTENT"
    (`premise.py:19-25`), and it is about `pp_type` wrapping.
  - The codec exists because layout *is* content (`codec.py:3-13`).
  - The constitution's stripper blanks rather than cuts "so every remaining token keeps its COLUMN, and
    two tokens on different lines stay on different lines" (corpus/constitution
    `scmd/data/compliance.py:295-305`).
  - `_from_source` dates from `86ec885c` (2026-07-31), so this is **not a v5c regression**. What is new
    is v5c's scale of multi-line FLT statements and definition bodies.

### N2 · GAP-M2-032 and GAP-M2-033 also hit SLOTS, and the ledger scopes both to targets
- **(a) Measurement.** T5 applied the ledger's own rules verbatim:
  `LEAK = :=\s*by\s*\n` on `stmt_source`, and the `KW` modifier/keyword rule on the rendered text.
  Validation: those rules reproduce the target counts, 9,432 and 16,229, exactly. On slots:

  | rule | distinct premises | slot writes | rows with ≥1 such slot |
  |---|---:|---:|---:|
  | GAP-M2-033's (keyword + written name kept) | **20,786** | **140,755** | **95,259 (13.7%)** |
  | GAP-M2-032's (statement carries proof text) | **12,498** | **90,799** | **74,944 (10.7%)** |
  | comment-led (marker deleted, N1) | 210 | 15,219 | 13,291 |
  | own short name spelled inside the slot (superset) | 23,027 | 246,087 | 169,140 |
  | depth-0 `:=` (a body or a proof) | 37,853 | 431,733 | 255,939 |

  Top cited, from dossier decodes:
  - `CongruenceSubgroup.Gamma0` (12,136 citations) is a 65-token flattened `where` body with tactic
    proofs.
  - `Nat.card` (9,617) reads `def card (α : Type*) : ℕ`.
  - `Real.pi` (4,953) reads `noncomputable def pi : ℝ`.
- **(b) Code.** `scmd/data/premise.py:72-74` (`_KEYWORDS` lacks `protected def`, `protected
  noncomputable def`, `private lemma`, `instance (priority := …)` and similar) and `:148-159`. The
  statement/proof boundary comes from `records.jsonl`'s `stmt_source`.
- **(c) Warrant.**
  - Article 1(a): "Slot names presented to the model are randomised; what a slot is *called* carries
    no information".
  - Article 13(a)(1), for the comment cases.
  - The GAP-M2-032/033 `fix` clauses ("v5d: cut `stmt_source` at the declaration's own `:=`"; "widen
    `_KEYWORDS`") would fix slots too, because the renderer is shared. The ledger and the v5d plan
    should say so, since the slot volume is **8.7×** (keyword rule, writes against target rows) and
    **9.6×** (proof-text rule) the target volume.

### N3 · `Lp` truncation: where it falls, and what it removes
- **(a) Measurement.** T1 and T2:
  - 77,192 writes sit at the cap: 76,913 cut and 279 exact fits.
  - Cut writes by role:

    | role | cut writes | rows with an at-cap slot |
    |---|---:|---:|
    | flagship solutions | 26,361 (2.47%) | ≤ 11,175 of 28,313 (39.5%) |
    | theorem shims | 15,148 (2.77%) | ≤ 13,853 of 29,018 (47.7%) |
    | helpers | 33,697 (0.69%) | ≤ 24,610 (5.7%) |
    | Definitions | 452 | — |
    | mathlib | 1,255 (0.13%) | ≤ 1,171 (0.61%) |

  - Distinct cut premises: 45,774 (6.82% of 671,070) — P2M 28,436, Theorems 12,309, bank 4,476,
    Mathlib 390, Definitions 163.
  - **21,687 of them (28,247 writes) keep only binders; the whole conclusion is cut.** This is a lower
    bound, SOURCE style only: a HYP slot's `: ∀ …` form hides the binder/conclusion split.
  - Kept fraction of the rest's characters: p10 0.13, p50 0.53, p90 0.91.
  - 38.6% (17,648) of cut premises carry `:=` text, so the budget is being spent on a body or a proof
    (ties to N2).
- **(b) Code.** `scmd/data/build.py:696-702` (`toks[:geom.lp - geom.name_lp]`).
- **(c) Warrant.** `premise.py:9-14`: "a premise whose type is cut off is a slot the pointer head cannot
  distinguish … it fails silently". The F2 gate `premise_under_lp_frac_min = 0.90` is over distinct
  premises and was never re-applied to v5c. Nothing bounds lost conclusions.
- **Report-row defect (small).** The number committed in `SUMMARY.json`,
  `shard.premise_truncated = 77,697`, **reconciles exactly** as 76,913 emitted + 782 in unk-refused
  blocks + 2 in bank-refused blocks. The truncation at `build.py:701` runs before the refusals at
  `:704-720`. The row's prose is also stale:
  - it says "cut at Lp=80", because `scmd/data/cli.py:2653` imports the frozen `LP as geom_lp`;
  - it hard-types corpus_v2's "0.928 … 7.2% … 0.965 … 3.5%" (`:2786-2787`);
  - `shard.holdout_file_count` says "from 408 files" (`:2790`).

  This is the 2026-08-19 review's action A13, recurring. The same cross-population shape affects
  `manifest.extra.target_pointers.n_pointers = 6,902,640` against 6,666,982 shipped: the counter
  increments at `build.py:583`, before the `Lt`, `Ly` and `<unk>` screens.

### N4 · The `<unk>` refusal removes a mathematical subject, not random rows
- **(a) Measurement.** T3/T3b, all 2,038:
  - **By source:** all FLT. flt_p2m 1,966 (helpers 1,792, solutions 174), flt_theorems 44,
    flt_definitions 28.
  - **By stream:** target 1,523 rows, premise slot 1,397, proof 823. **312 are premise-only.** The
    top premise-only culprits are `LanglandsTunnell.CubicInduction.AdelicEpstein.epsteinPlus` (15
    rows), `…P2MMultOR.decRing` (11+11) and `GaloisRep.inertiaRing` (10).
  - **By character:**

    | character | rows | in ms16kv4? |
    |---|---:|---|
    | U+0304 COMBINING MACRON (`ℚ̄`, e.g. `abbrev inertiaField (A : ValuationSubring ℚ̄) : IntermediateField ℚ ℚ̄`) | 1,577 | yes |
    | `Ẑ` (`u : Ẑˣ`) | 164 | **no** |
    | `ĵ` | 69 | no |
    | `⨳` | 67 | yes |
    | `ĉ` | 49 | yes |
    | 13 more | ≤ 17 each | — |

  - **By subject (loss rate):**

    | subject | refused / (refused + emitted) | rate |
    |---|---:|---:|
    | P2M `RationalLattice` | 94 / 182 | **51.6%** |
    | flt_definitions `GaloisRep.*` | 24 / 48 | **50.0%** |
    | P2M `GaloisRep` | 243 / 2,294 | **10.6%** |
    | P2M `PadicAlgCl` | — | 7.6% |
    | P2M `ValuationSubring` | — | 4.5% |
    | P2M `ModularCurve` (1,082 rows) | — | 0.85% |
    | corpus | — | 0.29% |

  - **Counterfactual:** `ms16kv4` covers every character in 1,742 of the rows (85.5%), and all 573
    characters v5c currently ships (T9), so it creates no new `<unk>`.
- **(b) Code.**
  - `scmd/tok/pure.py:211`: a character outside the vocabulary maps to `UNK_ID`.
  - The refusal is `scmd/data/build.py:707-720` (`--refuse-unk`).
  - The alphabet is ms16k's 1,459 single-character entries, fit on mathlib `fabf563a`
    (`scmd/tok/artifacts/ms16k/CARD.json`).
- **(c) Warrant.**
  - `[S4].unk_rate_max = 0.0` (`gates.toml:1000`) and `[S43c].unk_rows_max = 0`
    (`gates.toml:5054`). "An `<unk>` in a proof is a character the model can never emit"
    (`scmd/tok/measure.py:102-104`).
  - The refusal is right. **What is unwarranted is its selectivity:** nothing records a per-subject
    loss, and `ms16kv4` was built for exactly this (`scmd/tok/artifacts.py`, the `ms16kv4` spec: "a
    gold proof carrying a character the tokenizer cannot represent … can never verify").

### N5 · ms16k fits v5c's streams poorly, and its fit text violates Article 13(a)(2)
- **(a) Measurement.**
  - **Compression** (T3, plain encode of the build's texts, 20,000-row sample):
    - pooled target **3.035**, proof **3.332**, slot **3.099** chars/token, against the card's
      holdout **3.8206**;
    - mathlib rows: target 3.59, proof 4.11, slot 3.11. FLT roles: 3.0–3.5.
    - ms16kv4 is no better (pooled 3.020 / 3.304 / 3.072).
  - **Vocabulary** (T1, T4):
    - 14,690 of 16,384 ids occur in v5c; 1,686 non-special ids never occur. The v5b study found
      1,685.
    - The top 1% of ids carry 63.0% of tokens.
    - In ms16k's own fit text (22,356,796 tokens, 20.03% of them in comments), **2,087 ids (12.7%) are
      ≥ 90% comment vocabulary**, 3,546 are ≥ 50%, and 949 occur *only* in comments. The ≥ 90% group
      carries **849,416 v5c tokens (0.23%)**.
  - **FLT fragmentation:**

    | text | tokens |
    |---|---:|
    | `CerednikDrinfeld` (`▁C er ed n ik D rin f eld`) | 9 |
    | `LanglandsTunnell` | 9 |
    | `p2m_exact_reverting` (every theorem-shim proof) | 7 |
    | the `P2MW.S_` prefix | 6 |
    | `Nat.succ_le_iff` | 2 |

    Pieces learned only from mathlib comments carry FLT names: `eld` has 20 comment uses and 0 code
    uses in the fit, and **86,670** uses in v5c; `arti` has 6 and **47,662**.
  - **The target spells its own full name first** (T6; prefix-checked on every 997th row, 0
    mismatches). That is **22.7% of all target tokens** (19,257,516), and **35.8%** for helper rows
    (38.6 tokens, 127.8 chars, 3.31 chars/token).
- **(b) Code.**
  - `scmd/tok/artifacts/ms16k/CARD.json` has no `fit_text` record, and was trained on 7,761 whole
    mathlib files.
  - The build chooses `--which ms16k` (default), and `manifest.tokenizer_id = 20a1bae6…`.
- **(c) Warrant.** Constitution Article 13(a)(2) (corpus/constitution
  `doc/corpus-constitution.md:399-405`): "The text a corpus's tokenizer is fit to passes the same
  check … A card without that record is a violation". NC-10 records ms16k as red. The 3.8206 in
  `[S4.thresholds]` (`gates.toml:997`) is a whole-file mathlib figure and does not describe v5c.
  Precedent: the v5b study (branch `worktree-bridge-cse_014CamU76GWGL7zw8X3pW2cw`,
  `doc/vocab-size-study-2026-09-24.md`) reached the same reading on v5b. This review cites that study
  and did not re-run it.

### N6 · 607 target pointers swallow an explicit-mode `@`
- **(a) Measurement.** T2's marker classes give `at_suffix` / `at_exact` 607 in targets and 0 in
  proofs. The scan confirms it: `Int.floorRing_floor_eq : @FloorRing.floor = @Int.floor` ships as
  `⟦j⟧ = ⟦k⟧`, and its canonical rendering is `FloorRing.floor = Int.floor`, which is a different
  elaboration.
- **(b) Code.** `scmd/data/build.py:572-573` steps over `_root_.` only. The `.ilean` statement range
  covers `@name` (`tools/corpus/ilean_occurrences.py:139-141` compares the text with `@` included).
- **(c) Warrant.** Proofs keep `@` as text: the v2 `_root_.` rule's intent, per
  `doc/corpus-v5-releases.md:263-269` and `align.py`'s `POINTER_RULES` comment. Nothing warrants
  dropping it in targets. Model view only: the verifier builds statements from records.

### N7 · 30.4% of gold slot writes use a rendering no distractor can have (cross-lane: distractors)
- **(a) Measurement.**
  - T2: 2,306,132 of 7,581,162 gold slot writes (48,126 distinct premises, core `Init`/`Std`
    constants among them) are **bank-rendered (HYP)**.
  - On the 79,921 distinct deps of T3's sample and the non-emitted blocks, a HYP rest begins
    ` : ∀` **71.0%** of the time, against **0.24%** for SOURCE rests.
  - At training time, the drawable distractor universe is built only from records with a `pp_type`,
    rendered SOURCE, so no distractor is ever HYP-style.
- **(b) Code.**
  - `scmd/train/run.py:1066-1068` (`rests` from `premise_universe`, SOURCE only) and `:1106-1107`
    (`drawable=set(rests)`).
  - Against that, gold slots are rendered HYP at `scmd/data/build.py:656-661`.
- **(c) Warrant.** The run's own principle for the sig channel (`run.py:1070-1073`): gold rendered one
  way and distractors another "would hand the model a gold/distractor separator". No test compares
  the two rendering styles.
- **Latent sibling.** `run.py:1163` calls `build_slot_tokens(rests, tok)` with the frozen `LP` and
  `NAME_LP` defaults (`scmd/data/dataset.py:215`), which give a 72-token budget. v5c's gold rests go
  to 248, and 469,397 gold writes are ≥ 72 tokens. It is inert today only because
  `ShardReader(check_geometry=True)` refuses v5c's geometry (`scmd/data/shard.py:91-103`).

### N8 · GAP-M4-003 is a double decode in its own pinning test, not a Pure/HF divergence
- **(a) Measurement.** Probe on `" /-\nhello\n-/\n"`:
  - the ids are equal;
  - `raw.decode(ids) == pure.decode_codec(ids) == '  /- ↵0 hello ↵0 -/ ↵0'`, byte for byte;
  - `pure.decode(ids)` returns the text exactly.

  The failure the ledger records comes from `CODEC.decode(pure.decode(ids))`. That applies the codec
  twice, because `PureTokenizer.decode` already calls `self.codec.decode` (`scmd/tok/pure.py:248-250`),
  and so it strips a second leading space. `Pure.decode` ≡ `LeanTokenizer.decode` on every
  leading-space probe tried.
- **(b) Code.**
  - `tests/unit/test_tok_v4_artifact.py:79` compares `CODEC.decode(raw.decode(…))` (one codec pass)
    with `CODEC.decode(pure.decode(…))` (two).
  - The test's message instructs "close GAP-M4-003" by making the second equal the text. That is
    reachable only by making `pure.decode` stop applying the codec.
  - `tests/unit/test_tok_tokenizer.py:56-70` asserts `hf.decode(ids) == pure.decode(ids) == t` and
    would catch that change, so the harm is guarded.
- **(c) Warrant.** GAP-M4-003 (`reports/gaps/S17.json`) states "the IDS ARE IDENTICAL" and "pure
  returns the text without its first character". The first half holds and the second does not. The
  ledger is wrong, and CONTEXT's use of the id ("decoding each run separately drops the run's leading
  space") names a different, real trap: the per-run LEAD strip, which `render_proof` avoids.

### N9 · The end-to-end property is unmeasured on v5c, and most rendered proofs differ from their source
- **(a) Measurement.** T3: the canonical text (pointers → full names) equals `proof_source` for only
  3,884 of 16,000 non-shim sampled proofs, so 75.7% differ:

  | role | canonical = source |
  |---|---:|
  | solutions | 8.0% |
  | helpers | 21.6% |
  | Definitions | 25.1% |
  | mathlib | 42.5% |
  | shims | 100% |

  The only FLT elaboration evidence is the records-based gold control: 0.9770 over 174 targets, v1/v2
  text rules, not v5c's labels (`doc/corpus-v5-round2-2026-09-20.md:133`).
- **(b) Code.** `canonical_text` (`scmd/tok/align.py:679-704`) writes full names without `_root_.`. A
  full name can therefore be captured by a same-named nested namespace, which is [S15]'s
  `CategoryTheory.Sigma.desc` class.
- **(c) Warrant.** `[S15]` requires `repl_clean_canonical_frac` = `eval.gold_oracle_pass1`. Neither is
  measured for v5c.

---

## 4 · Fragility register candidates

### FR-T1 · Target-pointer coordinates are frozen at extraction and trusted at build
**Code:**
- `scmd/data/build.py:564-575` builds `tocc` from `target_refs`, which are stored in target-text
  coordinates, and checks nothing about `tgt_text[s0:e0]` (only `_root_.` is stepped over).
- The coordinates were made at extraction by `tools/corpus/ilean_occurrences.py:122-145` through
  `from_source_with_map` (`scmd/data/premise.py:162-216`), with the renderer as it stood then.

**Holds:** 6,666,982 target pointers, each over a written form of its constant (T2: 0 `other`), on
`d8edcd75…`.

**Silent failure:** any edit to `_from_source` or `strip_attributes` shifts every later offset if
`occurrences.jsonl` is not regenerated. That includes every edit v5d is scheduled to make:
- widening `_KEYWORDS` (GAP-M2-033);
- cutting at `:=` (GAP-M2-032);
- stripping comments (Article 13).

The build then replaces whatever characters now sit in `[s0, e0)` with a pointer.
`_emit_labels`' check (`align.py:792`) is true by construction, and `n_target_label_error` counts
exceptions only. `corpus_id` moves only through `resolved_refs_sha`, and a stale file keeps its sha.

**Guarded by:** the extraction-time text check (`ilean_occurrences.py:139-141`), which cannot see a
later renderer. `tests/unit/test_data_premise.py:198-220` checks map self-consistency on hand-written
strings. **Nothing re-checks at build.** A mutation would pass the suite. The GAP-M2-032/033 fix
clauses say to "regenerate the target references in the same change", which is prose, not a guard.

### FR-T2 · Every round-trip metric is relative to the renderer it would need to judge
**Code:** `scmd/data/premise.py:138-159` (`_from_source`), `scmd/data/build.py:322-330`
(`target_text`) and `:654` (SOURCE slots).

**Holds:** P1/P2's exactness, and N1/N2's defect counts (T5: 20,786 / 12,498 distinct slots; the
ledger's 16,229 / 9,432 targets).

**Silent failure:** a renderer change moves hundreds of thousands of target and slot texts, and every
existing figure stays at 1.0. `render_exact_frac`, T2's alignment and the build's `n_label_error` all
compare the shard against the **same** renderer's output. That is exactly how GAP-M4-001 passed
`render_exact_frac` at 1.0.

**Guarded by:** nothing at corpus scale. The rules that measure fidelity to the source exist only as a
maintainer analysis script (`/data/scmd/data/v5c/analysis/target_defects.py`) and this lane's T5.
Neither is a test or a gate row.

### FR-T3 · Gold and distractor slots are rendered through different universes
**Code:**
- `scmd/train/run.py:1066-1068` and `:1106-1107`: `drawable = set(rests)`, from `premise_universe`,
  SOURCE only;
- `scmd/data/build.py:656-661`: gold falls back to bank HYP;
- `scmd/train/run.py:1163` → `scmd/data/dataset.py:215`: the frozen `LP`/`NAME_LP` budget.

**Holds:** gold/distractor indistinguishability on surface features, which §7.1 requires.

**Silent failure:** today, 30.4% of gold writes are in a style no distractor has (N7). The moment the
geometry refusal is relaxed for a v5c-geometry run, a second tell opens silently: 72-token distractors
against gold rests up to 248 tokens, with 469,397 gold writes ≥ 72.

**Guarded by:** `ShardReader.assert_current` (`scmd/data/shard.py:91-103`) refuses v5c's geometry
today, so the second tell is guarded loudly. **Nothing** guards the first. The `[S30]` sha check
(`run.py:1098-1103`) covers only the sig suffix.

### FR-T4 · `<unk>` refusal is opt-in
**Code:** `scmd/data/build.py:715` (`if refuse_unk and …`), switched by `--refuse-unk` in
`/data/scmd/data/v5c/scripts/v5c_run.sh`.

**Holds:** 0 `<unk>` in 365,648,814 tokens, with 2,038 refused.

**Silent failure:** a v5d/v6 build without the flag ships `<unk>` rows. The counters `n_unk_rows` and
`shard.unk_row_count` are report-only under `[S21]`, which is how corpus_v3 shipped 6,376.

**Guarded by:** `[S43c].unk_rows_max = 0` (`gates.toml:5054`), for this freeze only. Nothing makes the
flag the default.

---

## 5 · Proposed actions

| # | action | cost | unblocks | needs a gate? | owner |
|---|---|---|---|---|---|
| A-T1 | **Record the slot side of GAP-M2-032/033** in the ledger, from T5's rule-identical counts (20,786 / 12,498 distinct; 140,755 / 90,799 writes), and fold slots into v5d's fix | ~1 h ledger; the fix is v5d's | a v5d fix that covers 8.7× / 9.6× more text than the target-only ledger implies | no for the ledger; a gated slot row → **maintainer** | working thread → maintainer |
| A-T2 | **Decide the flattening of SOURCE text** (N1). Options: (i) strip comments first by blanking (Article 13) and cut statements at their own `:=` (GAP-M2-032's fix), which removes most `by`/comment hazards from theorem statements; (ii) for definition and structure slots whose body is kept, keep its newlines through the codec (costs `↵` tokens) or drop the body; (iii) accept and record | design ~2 h; rebuild 3.6 h + occurrences regen ~12 min (`ilean_full2.log`: 701.7 s) | slot and target text that parses as Lean; reason (3)'s "internal structure" arriving un-mangled | **yes**: Article 12/13 interplay, and a new row | **maintainer** |
| A-T3 | **Decide the tokenizer.** `ms16kv4` recovers 1,742 / 2,038 refusals (including the `ℚ̄`, U+0304, rows) with no new `<unk>`, but is also whole-file fit (NC-10 red). The compliant route is a refit on comment-stripped text including FLT, with a `fit_text` card | refit minutes (ms16k: `train_wall_s` 14.3); re-encode and rebuild 3.6 h; changes `tokenizer_id` → `corpus_id` | the GaloisRep / RationalLattice / PadicAlgCl rows; Article 13(a)(2) | **yes**: tokenizer choice and Article 13 card | **maintainer** |
| A-T4 | **Build-side guards for target refs:** check `tgt_text[s0:e0]` is a written form of `c` (count `n_target_ref_text_mismatch` and refuse), and step over `@` as `_root_.` is (N6, FR-T1) | ~1–2 h + tests; takes effect at the next build | FR-T1; 607 `@` sites | no (counter + refusal) | working thread |
| A-T5 | **Correct GAP-M4-003**: replace `test_tok_v4_artifact.py:79`'s double decode with a same-layer comparison, record the probe, and close or re-scope the gap | ~30 min | a ledger that stops prescribing a harmful `pure.decode` change | no | working thread → `stage-audit` |
| A-T6 | **Fix the stale report prose**: `cli.py:2653` `LP as geom_lp` → the build's geometry; drop the corpus_v2 literals (`:2786-2787`) and "408 files" (`:2790`); state that `n_premise_truncated` and `manifest…n_pointers` count refused blocks (77,697 = 76,913 + 784; 6,902,640 vs 6,666,982) | ~1 h | report rows that describe their own corpus (A13 of 2026-08-19, recurring) | no (prose) | `stage-audit` |
| A-T7 | **Match gold and distractor rendering universes** before the first v5c-trained run. Add bank-typed premises to the drawable set, rendered HYP, **or** measure gold-vs-distractor surface separability at assembly; thread the shard geometry into `build_slot_tokens` | ~2–3 h code, no rebuild | a v5c run whose pointer head cannot key on `: ∀` or on length | a separability bound would be **yes**; the window is open (no config opts into v5c yet) | distractors lane → working thread → maintainer |
| A-T8 | **Decoded-gold elaboration on v5c.** Take a stratified draw (200 per role = 1,000 rows) of **shard rows**, render with `render_proof(ids, deps)`, verify in each target's own environment via M1's `run_gold_oracle` with `--host node1-v5` and the per-source name table, with a `--corrupt` negative control, and report beside [S15]'s pair. CODE PARTIAL: `render_proof`, `run_gold_oracle` and `gold-fixtures --names-from` exist, and nothing turns shard rows into a fixture | instrument ~3–4 h; run ~1–4 h on node1 at **8** REPL workers (the FLT control cost 2,828 s for 174 targets ≈ 16 s/target; mathlib ≈ S15's 30.8 checks/s), no GPU | the only check that covers codec + labels + canonical rendering + budgets at once (N9) | **yes**, if it is to gate v5c/v5d training. Pre-register the bar **before** running | working thread + **maintainer** for the bar |
| A-T9 | **Add report-only rows for truncation anatomy**: cut writes, distinct cut premises, conclusion-lost premises, by role | ~1 h row code | making N3 visible at every build | **yes** (pre-register before v5d's build) | **maintainer** |
| A-T10 | **Promote T2 + T5 into `tools/measure/`** (a corpus-scale round-trip plus a fidelity-to-source instrument with a fixture and test), so a renderer change is measured (FR-T2) | ~3 h | FR-T2; every later build | no (instrument); rows would be report-only | working thread |

- **Critical path:** A-T8 is the only action that answers "can Lean check what the model emits".
- **Order:** A-T1, A-T2 and A-T4 should land **together** in v5d, because FR-T1 couples them.
- **Deliberately not proposed:**
  - a v5c rebuild on its own, because A-T2 and A-T3 each change `corpus_id` and should be decided
    first;
  - re-running the v5b vocabulary study;
  - a whole-file holdout round trip for FLT, because T2 covers every text the corpus ships and the
    whitespace scan covers the codec's refusal classes.

---

## 6 · What was not measured, and why

- **Whether a decoded v5c gold proof elaborates** needs Lean, so it was not run. It is priced as
  A-T8. [S15]'s `repl_clean_canonical_frac` and `eval.gold_oracle_pass1` are likewise not measured
  for v5c, and they must be measured together.
- **Whether the flattened targets and slots "mean" something different to Lean**, as opposed to
  textually changing a parse, needs Lean to parse them. N1's classes are syntactic hazards found by a
  lexer (the constitution's `comment_spans`, copied) and by regexes, not parse failures.
- **Assembly-time slot names** (the `NAME_LP = 8` half): names are drawn per epoch and are not in the
  shard. Their token cost at ms16k is not re-measured.
- **The 408-file holdout** figures (S4) were not recomputed, per the brief. The FLT whole-file round
  trip was not run, for the reason given in §5.
- **Separability of cut slots against distractors, and the exploitability of `: ∀`**: that needs
  assembled batches or a checkpoint, and it belongs to the distractors lane (A-T7).
- **Per-source chars/token on the full population:** T3 is a 20,000-row sample, weighted by role
  (4,000 each), so its pooled figures over-weight small roles. The per-role figures are the ones to
  read.
- **The conclusion-lost count for HYP (bank) slots**: their `: ∀ …` form puts binders inside the type,
  so N3's 21,687 is a SOURCE-only lower bound.

---

## 7 · Cross-lane notes (for synthesis)

- **Labels.** P7's 99.6% elaborator placement makes the missing [S15] uncertain rule nearly moot. N6's
  `@` swallow and FR-T1 are label-construction issues.
- **Distractors.** N7 (HYP-only gold, and the latent 72-versus-248-token budget) and N3 (cut slots are
  gold-only surface) are distractor-separability questions.
  - `run.py:1164` passes `deps_by_decl=load_deps(deps_path)`, which keys by name, into
    `ScmdDataset`, while v5c's BASE is keyed by `(module, name)`.
  - Worth a look by the labels and distractors lanes. Not measured here.
- **Variety.** Every v5c target opens with its own spelled name. That is 22.7% of target tokens and
  35.8% on helpers, and it encodes the P2M problem name in the namespace (a VAL-LEAK vector).
- **Hand review.** The dossier builder's slot decode strips the rest's leading space. That is cosmetic
  and harmless. Its bank "first wins" rule equals the build's "last wins" (0 duplicate bank names), so
  there is no DOSSIER-ERROR there.

---

## 8 · The three claims I would stake the lane on, with re-derivation

**Claim 1. The round trip is byte-exact over the full population, and the build re-derives exactly
from its own code.**
- All 697,393 targets and proofs decode to `target_text`/`proof_source`, with every pointer over a
  written form of its dep.
- All 7,581,162 slot writes equal the records-derived re-encoding.
- On 20,000 stratified rows, ids and spans re-derive exactly under HF and Pure.

```
cd ~/LeanDLLM/.claude/worktrees/v5c && export PYTHONPATH=$PWD PYTHONNOUSERSITE=1 OMP_NUM_THREADS=4
nice -n 10 ~/miniconda3/envs/scmd/bin/python /data/scmd/scratch/v5c-review/tmp/tokenization/t2_fullpop.py   # 4.3 min, 8.6 GB
nice -n 10 ~/miniconda3/envs/scmd/bin/python /data/scmd/scratch/v5c-review/tmp/tokenization/t3_exact.py     # 2.6 min, reads t2's pickle
```

**Claim 2. `_from_source` ships GAP-M2-032/033 into slots at 8.7× and 9.6× the target volume.** The
ledger's own rules, reproducing its target counts exactly (9,432 and 16,229), find:
- 20,786 distinct premises / 140,755 slot writes / 95,259 rows keeping keyword + written name;
- 12,498 / 90,799 / 74,944 carrying statement proof text.

```
cd ~/LeanDLLM/.claude/worktrees/v5c && PYTHONPATH=$PWD PYTHONNOUSERSITE=1 OMP_NUM_THREADS=4 \
  nice -n 10 ~/miniconda3/envs/scmd/bin/python /data/scmd/scratch/v5c-review/tmp/tokenization/t5_render_fidelity.py   # 1.8 min
```

**Claim 3. The 2,038 `<unk>` refusals are all FLT, 312 are slot-only, and 1,742 (85.5%) are
representable under the existing ms16kv4.** The replay reproduces all eight refusal counters exactly.

```
# after t2_fullpop.py:
cd ~/LeanDLLM/.claude/worktrees/v5c && PYTHONPATH=$PWD PYTHONNOUSERSITE=1 OMP_NUM_THREADS=4 \
  nice -n 10 ~/miniconda3/envs/scmd/bin/python /data/scmd/scratch/v5c-review/tmp/tokenization/t3b_unk_all.py   # 30 s
# (t3_exact.py prints the same `unk` block plus the per-character table)
```
