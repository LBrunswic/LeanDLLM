# Adversarial verification A — the variety, provenance and distractors lanes (nine claims)

**2026-09-29 · host node1 · code `corpus/v5c-premise-boundary` @ `0fc3df9` (`~/LeanDLLM/.claude/worktrees/v5c`;
every `file:line` below is in that tree) · corpus_id `d8edcd7502f2560e53864e5f8ea995408613d3b739ee253490532574cb0e2386`.**

Analysis, not evidence. Read-only, no Lean, no REPL, no `lake`. Scratch: `/data/scmd/scratch/v5c-review/tmp/verify_lanes_A/`.
I read the lanes' scripts to learn exactly what they counted, but I re-ran none of them. Every figure below
comes from an instrument I wrote. Where that instrument calls a repo function (`premise_rest`,
`encode_continuation`, `assemble`, the three `from_host` guards), the function is the object under test, not
the lane's harness.

---

## 0 · Verdicts

| claim | verdict | my figure | notes |
|---|---|---|---|
| **V1** statement repeats: 140,025 rows (20.08%); 18.54% within the trainable set | **CONFIRMED** | 140,025 (20.08%); 209,405 rows (30.03%) in a class of 2 or more; 115,841 of 624,660 (18.54%) trainable | Text-level decode, own name stripped as an exact string on all 697,393 rows, my own `prov` join, trainable set from `splits.json`. The partition equals the lane's class for class. 20 of 20 seeded classes are genuine repeats. |
| **V2** `[S41]`'s 800-file diversity figure understates duplication (9.66% → 29.95%; 6.90% → 34.44%) | **CONFIRMED-WITH-CORRECTION**: understated more than claimed | Under `[S41]`'s frame (800 of all 29,511 Sol files, 10 seeds): name-canonical proof key 8.45% → **29.95%**, statement key 4.58% → **34.44%**. Lexical proof-body key, the kind `[S41]` used: **12.17% → 62.59% (5.1×)**; lexical statement key 7.43% → 59.77% | The lane's full-N figures reproduce exactly. Its 800-file figures depend on its frame (only files that carry helper rows). Its name-canonical key cannot match cross-file copies that cite their own file's local helpers, because those names carry the per-file `P2MW.S_<stem>` namespace. So 29.95% is a lower bound. |
| **V3** P2M is 65.8% of rows, 91.6% of proof tokens, 89.9% of proof-pointer tokens; mathlib 27.7 / 6.8 / 8.4 | **CONFIRMED** | 65.82 / 91.55 / 89.85; mathlib 27.71 / 6.82 / 8.39 | From the raw `proof.off`/`proof.u16` arrays, with library taken from the `prov` → record line. Atlas columns equal my counts on all 697,393 rows; 16 seeded rows checked by hand. These are token shares. No v5c training view exists, so the effective supervision weights are not yet decided. |
| **P1** `corpus_id` folds the stock binary; 239,975 skeleton, 457,418 unattested (65.6%, all P2M); no row's record comes from the stock binary | **CONFIRMED-WITH-CORRECTION**: the counts are exact, but the last clause is **refuted** | Attested: skeleton 239,975, none 457,418, stock 0. By GCP run: **171,676 unattested rows (24.6% of the corpus; 21,127 lines) were written in runs v2–v5, which the project's own code and documentation attribute to the stock binary `559dfbb1`**. A further 71,666 come from v6 and 214,076 from v7, both on the skeleton binary but written before the provenance field existed or without it. | "Absence of an attestation" was read as "not written by". The corpus is mixed-binary: about 75.4% skeleton and about 24.6% stock (by documentation only), and it folds one digest. `cli.py:2317` is the cause. |
| **P2** slot text by bare name: 533/373 and 307/200 (provenance) against 3,659 and 342/233 (labels) against 341 (distractors) | **CONFIRMED-WITH-CORRECTION** (every figure reproduces, but no lane's reading of it is right, and all missed half the class) | Resolved from `.ilean` (Lean's own declaring module): **4,647 wrong-record slots / 3,750 rows** = 3,659 own-module + **988 imported**. **Visible** text differs in **937 slots / 860 rows / 69 premises** (341 own + 596 imported). Visible *and* structurally different: **241 slots / 223 rows / 29 premises** | See §P2. 533 and 307 compare `pp_type`, which the model never sees. 325 of the 533 display exactly the correct text. Distractors' 341 is the right own-module visible count. The slot verifier's 395 includes 54 differences the renderer strips. |
| **P3** at least 92.62% of proof tokens are machine-generated; attributed FLT modules hold 0.56% | **CONFIRMED** (with a bound caveat) | FLT 93.181%, attributed 0.560% (3,892 rows, 112 of the 127 listed files present), remainder 92.621%. Verbatim whole-declaration Mathlib copies outside ATTRIBUTION: 0.000% of proof tokens (at most 3 rows) | Every quote checked verbatim; the repository has 1 commit. "At least" rests on the repository's own statement that unlisted text is agent-written. ATTRIBUTION §4–5 disclaims passages under about 8 lines, and I could not bound those below declaration level. |
| **D1** no shipped path builds a v5c BASE (three guards); 8,661 rows unassemblable; `k_freq_maxdev` 0.098 against 0.0041 | **CONFIRMED-WITH-CORRECTION** | All three guards fire, reproduced by calling them read-only: lp 256 vs 80; records sha `c9e9691dff300e1c` unmatched; 592,750 of 12,340,928 = 4.8031%. **8,661** rows have more than 64 gold (16.87% of solutions). Closed-form expected maxdev is 0.0982 | The comparison with 0.0041 is one `[S8b]` §1b.1 itself records as asserting "a law §3 makes FALSE". On the row `[S8b]` says tests what the project controls (`k_freq_vs_predicted_maxdev`, bound 0.0041), v5c's draw deviates by at most 0.000225 and would **pass**. The finding of substance is the 8,661 rows, not the 24×. |
| **D2** 30.42% of gold is bank-rendered; the regex flags 97.5% at 0.44% FPR; P(gold \| regex) = 0.965 | **CONFIRMED-WITH-CORRECTION** | 2,306,132 of 7,581,162 = **30.42%**. Artifact check on 30,000 seeded slots: 100% of typed slots equal their SOURCE rendering and 100% of untyped slots their BANK rendering. TPR 0.9752 per distinct premise but **0.9021 per gold-slot occurrence**; FPR 0.00437; P(gold \| regex) 0.9653 / 0.9683 | 97.5% is per premise, not per slot: frequent vocabulary types such as ` : ℕ → Type` escape the regex. A parameter-free rule of mine ("rest starts with ` : `") has TPR 1.0000 at FPR 0.1467, so the asymmetry is structural. The cause has two sides: `build.py:655-671` as well as `run.py:1066-1068`. |
| **D3** `random` is 73% foreign P2M; only 2 of 29,511 Sol files import another solution module; the surface ranker gets 0.723 / 0.657 against 0.268 (v2: 0.578 / 0.495 against 0.163) | **CONFIRMED-WITH-CORRECTION** | Universe 72.96% P2M; random slots 72.96% foreign P2M. Direct imports: 2. **Transitively, through `Theorems.*` shims, 21,804 of 29,511 Sol modules (73.9%) import other Sol modules**. Even so, only **0.46%** of foreign-P2M random slots are public and inside the target's closure. My own assemblies: v5c **0.732 / 0.666** against 0.271; v2 **0.592 / 0.514** against 0.169 | The conclusion survives but the evidence was the wrong instrument: direct imports rather than the transitive closure. The project's own variants doc §1.3 says Sol files reach other solutions through their shims. The R-precision numbers are stable under a fresh sample, seed and ranker. |

**None of the nine is caught by a row in `config/gates.toml`'s `[S43c]` block** (`:5022-5096`). Its required rows
(`:5026-5031`) read no near-duplication, no record provenance, no per-source share, no slot text, no
distractor, no separability and no K statistic.

---

## 1 · Instruments I built (none of them is a lane's)

| script | what it does | differs from the lane's by |
|---|---|---|
| `r0_deps.py`, `r1_records.py` (40 s), `r2_rows.py` | One pass over `canon_v9/records.jsonl` → 68,440 lines / 849,937 declarations. Row → my own cumulative declaration ordinal → record line → (module, full_name) → `deps_ilean_v5c.jsonl` | Join by `prov` through my own counter, not through the atlas `module` column. Result: 0 name mismatches with `decls.txt`, all rows `is_thm` ∧ proof, `len(deps) == n_slots` on 697,393 of 697,393 |
| `r3_keys.py` (29 s) | Decode target and proof as text (runs + one `CODEC.decode`); strip the own name as the exact string `decls[i] + ' '`; pointer → dep name | The variety lane stripped the name by a token-boundary heuristic and hashed token ids |
| `r5_srctext.py` | Lexical keys from the records: whitespace-normalised `proof_source`, and the statement with keyword and written name removed (`_from_source`) | The instrument type `[S41]` used; no lane used it |
| `r4_applog.py` | Every canonical line located byte-for-byte in the 9.1 GB append log (68,438 of 68,440 matched); run boundaries taken from `pull.log` | The provenance lane read only the `provenance` key |
| `p2_ilean.py`, `p2_verify.py` | For every slot whose dep name is declared in more than one module, the citing module's `.ilean` gives the declaring module `c.m` of the constant used *under the row's own declaration*. Token-level check against the shard | All three lanes and the slot verifier *assumed* "own module declares it ⇒ Lean used it", and none resolved the other cases |
| `d2_bank.py` + inline | Bank share by my typed set; 30,000-slot artifact check against both renderings | The lane inferred rendering class from names |
| `d3_imports.py` | FLT import graph from `.lean` headers (handles `public`/`meta`/`all`); transitive Sol→Sol closure as bitsets | The lane grepped direct imports with `^import P2M\.(Sol\|Derive)` |
| `d3_rank.py`, `d3_assemble_mine.py` | My own containment, regex flags and seeded tie-breaking; my own assemblies through the repo's `assemble()` (row seed 4242, assembly seed 3, epoch 5) for **both** corpora | Different sample, draw and ranker code |

---

## V1 · One row in five repeats another row's statement — **CONFIRMED**

- **Figure.** 557,368 distinct statements over 697,393 rows. **140,025 redundant (20.08%)**; 209,405 rows (30.03%) sit in
  a class of 2 or more. The three-way trainable set from `splits.json` (name-keyed; it agrees with the atlas columns
  on every row) has 624,660 rows, of which **115,841 are redundant (18.54%)**. The proof key gives 139,593
  (20.02%), which also matches the lane. The exact-string strip succeeded on all rows, and every pointer marker
  count matched.
- **Independence.** A different decode path, a different name strip and a different join, yet the result is the
  same partition as the lane's: 557,368 classes each way and 557,368 joint cells. The lane's token heuristic lost
  nothing.
- **Hand check** (`v1_handcheck.txt`, seed 20260928, 20 classes, 3 members shown each). All 20 are genuine repeats
  once the own name is removed:
  - 14 are helper-only classes of 2 to 37 copies, each copy in a different solution file under a different
    pipeline sub-namespace (`ECL_TransvPlumb` / `ECL_EqGen` / `ECL_StrictMeet`, …);
  - 2 are helper plus a `Definitions` copy;
  - 3 are solution/shim pairs, and 1 is a helper restating its own file's solution.

  Several statements depend on section variables that are invisible in the text (`Δ`, `A`, `K F`), which is the
  lane's own caveat. One class carries GAP-M2-033's leak in every copy (`… scoped instance
  moduleFinite_ringOfIntegers : ⟦Module.Finite⟧ (𝓞 K) (𝓞 E)`).
- **Code root.** The lane's (b), `scmd/data/build.py:441-445`, is where the only de-duplication lives (cross-source,
  by name). It is **not the cause**, only the absence of a screen. The copies are made upstream by the FLT pipeline:
  helper blocks are re-declared per solution file, and each flagship ships as solution plus shim. They are admitted
  by the population predicate `scmd/tok/corpus.py:112,124` (`is_thm and proof_source`, with no dedup or role term).
- **Gate.** None in `[S43c]`. `[S21].near_dup_frac_max` bounds held-out against train only (0.345 RED in the build,
  GAP-M2-029) and is not among `[S43c]`'s required rows. No row reads within-train redundancy.

## V2 · `[S41]`'s helper-diversity figure does not survive scale — **CONFIRMED-WITH-CORRECTION** (understated)

- **Quote checked.** `config/gates.toml:4745-4763`: "THE RULE WAS SCOPE AND IS NOW DIVERSITY … measured before the rule
  was rewritten (800 Sol files, 17,096 helpers, seed 0 …) distinct proof bodies … 0.8971 · rows in a duplicate class
  … 16.045% … THE HELPERS ARE NOT FILLER AND THE MEASUREMENT SAYS SO".
- **My measurement** (`v2_scaling.txt`). Frame: 800 / 3,000 / 10,000 / all of the **29,511 Sol files on disk**, which
  is `[S41]`'s frame, 10 seeds each. Population: v5c helper rows. My rule agrees with atlas role 2 on 697,387 of
  697,393 rows.

| helper rows in a duplicate class | 800 files | 3,000 | 10,000 | all 29,511 | ratio |
|---|---:|---:|---:|---:|---:|
| **lexical proof body** (whitespace-normalised `proof_source`; `[S41]`'s kind) | 12.17% (sd 1.62) | 24.48% | 43.28% | **62.59%** | **5.1×** |
| lexical statement (keyword + written name removed) | 7.43% | 19.92% | 39.46% | **59.77%** | 8.0× |
| lexical (statement, proof) pair | 6.55% | 18.42% | 37.48% | **57.89%** | 8.8× |
| name-canonical proof (the lane's key) | 8.45% (sd 0.61) | 14.26% | 22.13% | **29.95%** | 3.5× |
| name-canonical statement (the lane's key) | 4.58% | 12.23% | 23.32% | **34.44%** | 7.5× |

- **Reading.** The lane's full-N figures reproduce to the digit. Its 800-file figures (9.66%, 6.90%) come from
  sampling among the 21,560 files that carry helper rows; `[S41]` sampled among all Sol files, and there they read
  8.45% and 4.58%. More important, the name-canonical key **splits** copies whose proofs cite their own file's local
  helpers, because a pointer resolves to `P2MW.S_<stem>.…`. The model never sees that name: it sees a pointer and a
  slot text. Under the lexical key, **62.6% of helper rows sit in a duplicate proof class at full N**, against 12.2%
  in an 800-file draw. `[S41]`'s own 16.045% was measured on the pre-screen population (it names `rfl` ×503,
  `Iff.rfl` ×70 and `by decide` ×45), so my post-screen 12.2% is the right analogue.
- **Code root.** Not code. The cause is a sampling design that sees 2.7% of the files and hence a small fraction of
  cross-file pairs. The admission rule it justified is `gates.toml:4776-4785` (`local_helpers_rule`).
- **Gate.** Nothing bounds within-train redundancy. `[S41]`'s arbiter bounds only the admitted fraction.

## V3 · The proof language is P2M — **CONFIRMED**

- **Figure** (`v3_shares.txt`, from the raw arrays and my `prov` library attribution):

| library | rows | proof tokens | proof-pointer tokens | non-pointer proof tokens | target tokens |
|---|---:|---:|---:|---:|---:|
| flt_p2m (solutions + helpers) | 65.82% | **91.55%** | **89.85%** | 91.73% | 72.96% |
| mathlib | 27.71% | **6.82%** | **8.39%** | 6.65% | 8.08% |
| flt_theorems | 4.16% | 0.41% | 0.36% | 0.42% | 17.93% |
| flt_definitions | 2.31% | 1.21% | 1.40% | 1.19% | 1.03% |

  Totals are 84,277,481 proof tokens and 8,118,843 proof pointers. The atlas `proof_len` and `n_prem_uses` equal my
  counts on all 697,393 rows.
- **Hand check** (`v3_handcheck.txt`, 16 seeded rows). The module prefix matches the library on 16 of 16, and the
  decoded marker count equals the pointer count on 16 of 16. 11 of the 16 are flt_p2m. Row 140536
  (`Besicovitch.TauPackage.color_lt`) carries a `/- … -/` comment in its proof, which is Article 13's concern and not
  this claim's.
- **Caveat on meaning.** These are token counts. What a model learns depends on the view: the lane's own table puts
  mathlib at 17.7% of proof tokens at 128×384×64, and no v5c training view exists.
- **Code root.** `scmd/tok/corpus.py:112,124` (no role term) plus the `flt_p2m` source admission is the cause.
  **Gate.** None: `[S21]` requires `shard.examples_per_source` (`:3297`) with no bound, and `[S43c]` has nothing.

## P1 · Record provenance — **CONFIRMED-WITH-CORRECTION** (counts exact, one inference refuted)

- **Counts, my join** (`r2_rows.py`):

  | rows by source | skeleton `c0e00824` | no provenance key |
  |---|---:|---:|
  | mathlib | 193,253 | 0 |
  | flt_theorems | 29,018 | 0 |
  | flt_definitions | 16,114 | 0 |
  | flt_p2m | 1,590 | **457,418** |

  That gives **239,975** skeleton-attested, **457,418** unattested (65.59%, all P2M) and 0 stock-attested. The
  manifest's `extra.repl_binary_sha256` is `559dfbb1…`, the host pin (`config/hosts/node1-v5.toml:60`), passed at
  `scmd/data/cli.py:2317` and folded at `scmd/common/ids.py:131-132`.
- **What the lane did not check: which binary wrote the unattested lines** (`r4_applog.py`, `r4.out`). I located
  each canonical line in the append log and read the run boundaries from `pull.log`: 29,235 lines at the end of v5
  (2026-09-14T05:31:07Z, matching `doc/corpus-v5-gcp-run-2026-09-14-skeleton.md`'s "29,235 record lines"), then
  32,039 at the end of v6, then v7 from 2026-09-19T23:31Z.

  | unattested P2M lines by run | lines | rows | binary, per the project's own record |
  |---|---:|---:|---|
  | v2–v5 (append index < 29,235) | 21,127 | **171,676** | **stock `559dfbb1`**, per `scmd/lean/corpus.py:760-761` ("stock `559dfbb1…` for runs v2-v5, the skeleton `c0e00824…` from v6") and the skeleton doc `:33`. Unverified at the time: the GCP REPL shipped without `.git` and printed `repl @ ?`, so "any binary would have been accepted" (`doc/corpus-v5-gcp-run-2026-09-13.md:199-203`) |
  | v6 (29,235–32,038) | 2,804 | 71,666 | skeleton, but written before the `provenance` field existed (`379aded`, 2026-09-19 23:58) |
  | v7 (≥ 32,039, no key) | 5,357 | 214,076 | skeleton: `extract.v7.log:1` reads "=== v7: full heavy tail, skeleton REPL 2026-09-19T23:31:17Z ===", yet no key was written |

  So **"no row's record comes from the stock binary" is refuted.** About 171,676 rows (24.6% of the corpus) came,
  by the project's own account, from the very binary `corpus_id` folds. What is true is that no record *attests*
  it. The corpus is mixed-binary: about 525,717 rows (75.4%) skeleton, 239,975 attested and 285,742 by run log; and
  about 171,676 (24.6%) stock, by documentation only. Folding one digest is wrong in either direction, which makes
  the lane's structural point sharper than it stated.
- **Code root.** `cli.py:2317` is the cause of what gets folded, because the host pin wins over the records. The
  canonicaliser fills `no_provenance` only under `--require-provenance` (`tools/corpus/v5_canonical_records.py:52,
  67`), so `CANON.json`'s empty list means "not checked".
- **Gate.** None. `[S43c]` has no provenance row, and compliance's Article 5 test
  (`test_article5_deps_carry_their_boundary_digest`, passed) reads the deps digest only.

## P2 · Slot text keyed by bare name — **CONFIRMED-WITH-CORRECTION**, with a reconciliation of all five figures

**Instrument.** For each of the 6,462 gold slots whose dep name is declared in more than one module, I read the
citing module's `.ilean`. There each reference is keyed `{"c":{"m": declaring module, "n": mangled name}}` and each
usage carries its enclosing declaration. The resolution is the constant used under the row's own declaration or its
auxiliaries. All 6,462 resolve to exactly one module (0 unresolved, 0 ambiguous). **All 6,462 shard slots equal,
token for token, the rendering of the first record carrying a `pp_type`** (`cli.py:179`), so my emulation of the
build is exact (`p2_verify.py`).

**Own-module half**: Lean resolved the row's own module's declaration, and the build rendered another module's
record. This is the population all four earlier counts measured (`p2_crosstab.txt`, `p2_premises.txt`):

| raw source (slot verifier's test) | shown slot text | elaborated `pp_type` | slots | premises | rows |
|---|---|---|---:|---:|---:|
| same | same | same | 2,961 | 406 | 2,426 |
| same | same | differs, skeleton same | 154 | 25 | 114 |
| same | same | differs, skeleton differs | 149 | 17 | 87 |
| differs | same | same | 32 | 7 | 30 |
| differs | same | differs, skeleton same | 19 | 8 | 18 |
| differs | same | differs, skeleton differs | 3 | 2 | 3 |
| differs | **differs** | same | 133 | 10 | 133 |
| differs | **differs** | differs, skeleton same | 53 | 9 | 47 |
| differs | **differs** | differs, skeleton differs | **155** | 22 | 138 |
| **total** | | | **3,659** | **464** | **2,944** |

Every published figure is one cell or one margin of this table:

| figure | who | what it counts | in this table |
|---|---|---|---|
| **3,659 / 464 / 2,944** | labels, slot verifier, distractors | own-module slots rendered from another module's record, whatever the text | total ✓ |
| **533 / 373** | provenance | `pp_type` differs (exact) | 154+149+19+3+53+155 ✓. **325 of the 533 show exactly the correct text**; the lane's wording "533 slots show another module's declaration" is wrong, since all 3,659 do |
| **307 / 200** | provenance | `pp_type` identifier-blind skeleton differs | 149+3+155 ✓. Only 155 of these are visible |
| **342 / 233** | labels | `pp_type` differs after qualifier strip and α-renaming | my qualifier-strip step gives 348 / 239, consistent with it; still a `pp_type` comparison |
| **341** | distractors | **rendered slot text differs** (what the model sees) | 133+53+155 ✓: **the right own-module count of visible errors** (304 rows, 37 premises) |
| **3,264 / 395 (52 premises)** | slot verifier | raw `stmt_source` identical / different (whitespace-normalised, `_root_.` dropped) | ✓. 395 = 341 visible + **54 differences the renderer strips** (keyword, written name, attributes, docstring), which the model never sees. The "3,264 word-for-word P2M copies" are 3,228 P2M plus 36 `Definitions` records, and **303 of them are the same words elaborating to a different type** in the two files (section variables and `open`s). They are harmless for the shown text, but that is not the same as the same statement |

**Imported half, which no lane or verifier counted.** Here the row's module declares none of the candidates, Lean
resolved an **imported** declaration, and the build rendered a different module's record, usually a `private`
re-proof in some other Sol file that is not in scope:

| | slots | premises | rows |
|---|---:|---:|---:|
| wrong record | **988** | 41 | 829 |
| shown text differs | **596** | 32 | 557 |
| shown text differs and structurally different | 86 | 7 | 86 |

Provenance flagged these as 1,103 "needs the import closure" and labels as 1,238 with 91 "different". Neither was
resolved; `.ilean`'s `c.m` resolves them without computing any closure.

**So which figure is right depends on the question:**
- slots rendered from a declaration other than Lean's: **4,647 / 3,750 rows / 503 premises**, plus 13 where the
  resolved module has no `pp_type` record;
- slots whose **shown text** differs from the right declaration's rendering: **937 / 860 rows / 69 premises**
  (341 own + 596 imported);
- visible **and** structurally different statements: **241 / 223 rows / 29 premises**.

**Hand check** (`p2_handcheck.txt`, 16 seeded visible cases, 8 own and 8 imported):
- 2 are genuinely different statements: `AlgebraicCurve.Place.ord_pow'` shown without `(hg : g ≠ 0)`, and
  `ValuationSubring.charP_residueField_of_liesOverPrime` shown as the generalisation over any field `L` with an
  explicit `hq : q.Prime` instead of `AlgebraicClosure ℚ` with `[Fact ℓ.Prime]`;
- 1 is arguable: `WeierstrassCurve.torsionField` shown with an explicit `(n : ℕ)` where the true one has none written;
- the rest are the same statement respelled: section binders dropped, `M₂` for `Matrix (Fin 2) (Fin 2) ℝ`, or a
  leaked `def _root_.…` keyword and written name on either side.

One imported case was confirmed from the sources. `P2M/Sol/S_AlgebraicCurve_RationalFunctionField_ord_X_sub_C.lean:19`
imports `Theorems.Thm_AlgebraicCurve_Place_evalAt_algebraMap`, the public theorem with `{K F : Type*} [Field K] …`
spelled out. The slot instead shows the `private theorem _root_.AlgebraicCurve.Place.evalAt_algebraMap (v : Place K F)
(a : K)` of another Sol file (`…_Annulus_…_eq_of_depth_eq.lean:46`), which is not in scope. The claim's own example
is confirmed: `I_zero` / `irrational_pi` show `abbrev I : Bool → Type max u v` (UniqueProds) where the right
declaration renders ` def I (n : ℕ) (θ : ℝ) : ℝ`. Note that the correct rendering leaks `def I` too, because
`private def` is not in `_KEYWORDS`.

**Code root.** `scmd/data/cli.py:179` (first record per name wins) and `scmd/data/build.py:649-651` (name-keyed
render cache and `types.get(d)`) are **the cause, for both halves**. Their enabler is that records carry
privates under user names (`scmd/lean/ilean.py`'s demangle drops `c["m"]`, as the labels lane found).
**Gate.** None reads slot text against the row's environment. Article 11 is untested, and mutation M4 passes.

## P3 · At least 92.62% machine-generated proof text — **CONFIRMED** (with a caveat on the bound)

- **Figure** (`p3_attrib.txt`). FLT holds 93.181% of proof tokens. My parse of `ATTRIBUTION.md` finds 127 repository
  files: §1 90, §2 14, §3 2, §4 22; 72 `P2M/Sol` and 55 `Definitions`. 112 of them are present as row modules, with
  3,892 rows and **0.560%** of proof tokens. The remainder is **92.621%**.
- **Test of the subtraction** (`p3_copies.txt`). Could unlisted FLT text be verbatim Mathlib, and so human-written?
  - FLT rows whose lexical (statement, proof) equals a Mathlib row's: 6 (2 outside ATTRIBUTION), 0.000%;
  - proof body of at least 20 tokens equal to a Mathlib row's: 14 rows, 0.002%, only 1 outside ATTRIBUTION;
  - at least 50 tokens: 6 rows, 0 outside.

  Whole-declaration copying does not dent the bound. Shared runs shorter than a declaration (ATTRIBUTION §4 lists
  only runs of about 8 lines or more; §5 disclaims shorter passages and upstream files never copied into its tree)
  cannot be measured without the upstream texts. They are the one unbounded caveat. Subtracting whole attributed
  modules, even where the extent is below 100%, errs on the conservative side.
- **Quotes, verbatim.**
  - `README.md:98-100`: "The Lean sources were produced by AI agents building on human-written open-source Lean, with
    Lean as the arbiter … names are machine-generated".
  - `ATTRIBUTION.md:7`: "The Lean files of this repository were assembled by AI agents and were published without
    their comments".
  - `formalization.yaml:19-20` (`authors: - "Anthropic"`), `:90-92` (`automation: methods: - method: "agent"`) and
    `:107` (`status: "self-assessed"`).
  - `git rev-list --count HEAD` = 1: `aa2d8b34`, Anthropic <noreply@anthropic.com>, 2026-09-03 19:12:20.
- **Code root.** Not a cause. The lane's root is where the omission lives: the freeze reports no source or
  authorship row. **Gate.** None in `[S43c]`.

## D1 · No shipped path builds a v5c BASE — **CONFIRMED-WITH-CORRECTION**

- **Guards, called read-only by me** (`d1_guards.txt`):
  - `ShardReader(shard_root/corpus_v5c)` → `ShardError: shard was built with lp=256 and this checkout has 80`
    (`run.py:1052`);
  - `_corpus_inputs(shard='corpus_v5c')` → `REFUSED: no records candidate matches the shard's recorded sha
    c9e9691dff300e1c` (candidates `v3d/extract` → `d3cacad4…`, `extract_v2` → `eeabdb5e…`; `run.py:1064`);
  - `load_hard_negatives` falls back to corpus_v2's cache, and `drop_undrawable_hard` against **my** 663,488-name
    drawable set → `RunError 592750 of 12340928 … (4.8031%) … above the 1% bound` (`run.py:1146-1147`).

  `check_contract` runs before the geometry check and passes for an ms16k spec.
- **Code survey.** Every assembly path opens `ShardReader` with the geometry check on: `from_host` (training, four
  `scmd/eval/cli.py` sites, `tools/measure/pad_confidence.py`), `scmd/data/cli.py` `cmd_assemble`, and
  `cmd_spans_audit` (`:1738`). The four `check_geometry=False` readers (`cli.py:2465`,
  `tools/corpus/cited_outside_base.py`, `tools/measure/hard_negatives_build.py`, `tools/corpus/shard_metrics.py`)
  assemble nothing. The claim holds.
- **K.** From the raw `premise_len` offsets, **8,661 rows** (1.242%) have gold above 64:

  | role | rows > 64 |
  |---|---:|
  | solution | 4,775 (**16.87%** of solutions) |
  | helper | 2,957 |
  | shim | 849 |
  | library | 76 |
  | definition | 4 |

  None exceeds 208, and 5 sit at exactly 208. The closed form over assemblable rows gives
  E[P(K=8,16,32,64)] = (0.1518, 0.2701, 0.2973, 0.2808) and E[maxdev] = **0.0982**, against the lane's single draw
  of 0.0980. E[distractors] is 23.16 per row, E[gold/K] 0.3768 (the lane's 0.377 is this per-example mean; the
  ratio of sums would be 0.299), and P(K = gold) is 2.52%.
- **Correction.** `[S8b]` §1b.1 (`gates.toml:1768-1802`) records that `k_freq_maxdev` against uniform "asserts a
  law §3 makes FALSE". It keeps 0.0041 RED deliberately (unsatisfiable once P(|gold| > 8) > 0.0164; v5c's is
  0.393), and it adds `k_freq_vs_predicted_maxdev` (bound 0.0041) as "the row that tests what we actually
  control". On v5c the lane's own draw sits within 0.000225 of the closed form at every rung, so that row would
  **pass**. "0.098, 24× [S8b]'s 0.0041" measures §3's sufficiency raise, not a defect. The substantive findings are
  the 8,661 unassemblable rows and the dense BASE.
- **Code root.** `run.py:1052/1064/1146-1147` are guards, where the refusal happens, and they work.
  `schemas.py:133` (`K_CHOICES`) with `assemble.py:207-211` (raise) causes the 8,661. **Gate.** `[S43c]` gates
  nothing of assembly, and `[S8b]`'s rows are not re-inherited.

## D2 · The bank form marks gold — **CONFIRMED-WITH-CORRECTION**

- **Share.** 2,306,132 of 7,581,162 = **30.42%** (48,126 distinct). Proof-only gold: 1,075,554 of 4,176,206 =
  25.75%.
- **Artifact check** (30,000 slots, seed 20260928). 20,865 typed slots equal the SOURCE rendering and 9,135 untyped
  slots equal the BANK (`HYP`) rendering: 100% agreement, so the share is a property of the shard bytes, not of
  a name rule.
- **Regex** (the lane's pattern, applied to my own renderings; `d2_regex.txt`). TPR is **0.9752 per distinct
  bank-rendered premise** but **0.9021 per gold-slot occurrence**. The frequent vocabulary types it misses have no
  `∀`, binder or `u_n`: ` : ℕ → Type`, ` : Type`, ` : Type u → Type u`. FPR on the 663,488 drawable premises is
  0.00437, and it fires on 2.01% of source-rendered gold slots. My flags agree with the lane's on all 265,744
  assembled slots. **P(gold | regex) = 0.9653 (start) / 0.9683 (end)** over uniform rows (0.979 over stratified
  rows); a whole-corpus analytic estimate gives about 0.969.
- **"Fitted on nothing".** I cannot audit the intent, but the asymmetry does not depend on the regex. Every bank
  rest begins ` : ` (`HYP` is `name + SEP + body`), against 14.67% of drawable source rests. My parameter-free rule
  "rest starts with ` : `" has **TPR 1.0000 at FPR 0.1467**.
- **"A form no distractor can take".** True: `from_host` never loads the bank (`run.py:1066-1068` uses
  `premise_universe`'s typed names). Distractors can still take a pp-*like* form through
  `_from_source(name, stmt_source or pp_type)` (`premise.py:95`), and those are most of the 0.44% false positives.
- **Code root.** The cause has two sides: `build.py:655-671` sends gold to the bank `HYP` rendering, and
  `run.py:1066-1068` (with `cli.py:176-181`) keeps the pool typed-only. The claim cites only the second.
  **Gate.** No separability row exists anywhere.

## D3 · The random tier is foreign P2M, and the surface solves two-thirds — **CONFIRMED-WITH-CORRECTION**

- **Composition.** The drawable universe is 663,488 names: P2M 484,096 (**72.96%**), mathlib 19.81%, Theorems
  4.26%, Definitions 2.97%. 18.69% of the P2M names are `private`. Re-attributed by my records, the lane's random
  slots are 72.96% foreign P2M.
- **Imports** (`d3_imports.py`). **Direct**: 2 of 29,511 Sol files import `P2M.Sol`/`P2M.Derive`, matching the
  lane. But **21,281 Sol files import at least one `Theorems.*` shim** (3.62 on average), and every
  `Theorems.Thm_X` imports `P2M.Sol.S_X` (`Theorems/Thm_AlgebraicCurve_Place_evalAt_algebraMap.lean:3`).
  **Transitively, 21,804 Sol modules (73.9%) import at least one other Sol module**; the closure size is p50 8, p90
  784, max 29,510. The project's own `doc/corpus-v5-variants-2026-09-11.md` §1.3 says so: "a Sol file's
  `import Theorems.Thm_*` lines reach other solutions *through* their shims". "Only 2 of 29,511" is therefore the
  wrong instrument for "in scope nowhere".
- **What the closure changes** (`d3_scope.txt`, the lane's assembled uniform rows):

  | foreign-P2M random slots | start | end |
  |---|---:|---:|
  | total | 23,919 | 10,718 |
  | private | 4,410 (18.4%) | 1,944 |
  | public, outside the target's transitive closure | 19,399 (81.1%) | 8,720 |
  | **public, inside the target's transitive closure** | **110 (0.46%)** | **54 (0.50%)** |

  So the conclusion survives: 99.5% of them are not nameable where the target is proved.
- **Ranker** (`d3_rank.py`, `d3_assemble_mine.py`). Results in R-precision / chance / normalised:

  | | start | end |
  |---|---|---|
  | my features on the lane's BASEs | 0.7229 / 0.2678 / 0.622 | 0.6569 / 0.2678 / 0.531 |
  | **my own v5c assembly** (1,500 rows, row seed 4242, assembly seed 3, epoch 5; 44 DistractorErrors) | **0.7319 / 0.2706 / 0.632** | **0.6657 / 0.2706 / 0.542** |
  | **my own v2 assembly** (1,500 rows, same seeds, `hard=()` as pre-S32 runs trained) | **0.5915 / 0.1691 / 0.508** | **0.5139 / 0.1691 / 0.415** |

  Containment-only and regex-only reproduce as well (v5c 0.628/0.550 and 0.567/0.562). The comparative conclusion,
  that v5c's BASE is more surface-solvable than corpus_v2's by about 0.12 normalised, is stable. Ties in the lane's
  harness are broken by shuffled slot position, so there is no bias; mine are seeded.
- **Code root.** `distractors.py:484-488` (random uniform over drawable names) with `PremisePools.build`
  (`:208-244`) over `premise_universe` causes the 73%. The ranker's success is the sum of D2's bank tell and
  containment. **Gate.** None. `[S7c]`'s slot-closure 0.99 bar is corpus_v2's, and no separability or
  tier-composition row exists.

---

## What the lanes got wrong or missed

1. **P2's imported half is missed by every lane and by the slot verifier.** 988 wrong-record slots, 596 of them
   visibly different, because all of them assumed "own module declares it ⇒ Lean used it" and left the rest as
   "needs the import closure". `.ilean`'s `c.m` resolves every case with no closure computation. The visible total is
   **937 slots / 860 rows**, not 341.
2. **P2's headline figures measure the elaborated type, not the slot.** 325 of provenance's 533 display exactly the
   correct text, and 133 visible differences have identical `pp_type`, so no `pp_type` comparison can find them. The
   slot verifier's 395 includes 54 differences the renderer strips. Its "3,264 harmless P2M copies" are 3,228 P2M plus
   36 `Definitions` records, and 303 of them are the same words with a different elaborated statement.
3. **P1 reads "no attestation" as "not written by".** The project's own docstring (`scmd/lean/corpus.py:760-761`) and
   run logs attribute the 171,676 rows from v2–v5 to the stock binary. The corpus is mixed-binary, about 75/25.
4. **D3's import evidence is direct-only.** The transitive closure through `Theorems` shims reaches other solutions
   from 73.9% of Sol files. The conclusion still holds, at 0.46% in scope.
5. **V2 is understated.** Under `[S41]`'s own kind of instrument, 62.6% of helper rows are in a duplicate proof class
   at full N, against 12.2% at 800 files.
6. **D1's 24× headline compares against a bound `[S8b]` itself documents as unsatisfiable by construction.** The row
   `[S8b]` built to test the sampler, `k_freq_vs_predicted_maxdev`, would pass on v5c.
7. **D2's 97.5% is per distinct premise.** Per gold slot it is 90.2%.
8. **The code roots are sometimes the place, not the cause:**
   - V1's `build.py:441-445` is the absence of a screen;
   - D1's `run.py` lines are guards that work;
   - D2's cause has two sides (`build.py:655-671`);
   - P3's root is where the omission lives.

   The genuine causes are P1 `cli.py:2317`, P2 `cli.py:179` + `build.py:649-651`, V3 `tok/corpus.py:112,124`,
   D1 `schemas.py:133` + `assemble.py:207-211`, and D3 `distractors.py:484-488`.

## Re-derivation

From `/data/scmd/scratch/v5c-review/tmp/verify_lanes_A/`, with
`PYTHONNOUSERSITE=1 OMP_NUM_THREADS=4 ~/miniconda3/envs/scmd/bin/python`, run in this order:

1. `r0_deps.py` (3 s)
2. `r1_records.py` (40 s)
3. `r2_rows.py` (11 s) → P1 counts, V3 base
4. `r3_keys.py` (29 s) → V1
5. `r5_srctext.py` (46 s) → V2
6. `r4_applog.py` (13 s, page-cached) → P1 by run
7. `p2_ilean.py`, then `p2_verify.py` → P2
8. `d2_bank.py` → D2
9. `d3_imports.py` → D3 imports
10. `d3_rank.py`, then `d3_assemble_mine.py v2 1500` and `d3_assemble_mine.py v5c 1500` (10–16 s each) → D3

The inline passes wrote `v1_result.txt`, `v1_handcheck.txt`, `v2_scaling.txt`, `v3_shares.txt`, `v3_handcheck.txt`,
`p2_crosstab*.txt`, `p2_premises.txt`, `p2_handcheck.txt`, `p3_attrib.txt`, `p3_copies.txt`, `d1_guards.txt`,
`d2_regex.txt`, `d2_pgold.txt`, `d3_scope.txt` and `d3_universe.txt`. The peak RSS of any pass was under 6 GB.
