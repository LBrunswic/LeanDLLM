# corpus v5e view: what is built and what it measures (2026-10-04)

**Branch** `corpus/v5e-view2` (worktree `~/LeanDLLM-v5e-view`), cut from `corpus/v5e` @ `d3fd612`.
`corpus/v5e` is merged in twice: @ `5394b32` (the v5e model) and @ `6c87da4` (cst2k's base stage). **Contract**
`doc/v5e-view-design-2026-10-04.md`, §5 as corrected on 2026-10-04 (the model's 11-row role table);
**plan** Phase 5 ("The example format", "Index tokens", "Code"); **gate keys** the `[S43e]` draft
(`~/LeanDLLM-v5e/doc/v5e-S43e-draft-2026-10-04.md`, not registered). The v5d builder (`build.py`,
`source.py`, `encode.py`, `decode.py`, `splits.py`, …) is untouched; v5e is new modules beside it.

**Status.** Everything below runs end to end on the v5e-mathlibonly **4A** release (`b0e240dc…`) at
the `symbols` stage, and nothing here is trained on. There are two builds:
- with the **stand-in** tokenizer, which carries the term family. The `[S43e]` figures (§3) are
  this view's;
- with **cst2k's base**, whose term entry is still owed (its O1). It measures cst2k's refusals and
  writes the fit text of the merges (§3.2).

The Phase B database and cst2k's O1 are what turn this development view into the `[S43e]` view
(§4, §5).

## 1. What is built

| module | what | design § |
|---|---|---|
| `scmd/data/view/term.py` | the term family: a port of scmd-bench gtok `SExpr(named, backref)` (`v5e/lean-batch` `d03d7db`) over the database DAG; every constant a `Hole(const_id)`; canonical binder names (header binders read one for one off the print's binder groups); `%colon` at the header split (`after_colon`); universe parameters `uᵢ`; a store with FORMAT.md's merkle/alpha digests and a parser | §2 target, Q1, D10 |
| `scmd/data/view/source2.py` | a scmdb/5 release: numpy columns for constants, renders by byte offset, the vendored reader for proof references; the features, and the weaker source a spec may accept for each (counted) | §1 |
| `scmd/data/view/standin.py` | the cst2k **stand-in** (§3's interface: `base`, `symbolise`, `symbolise_term`, `encode`, `decode`, `save`/`load`) | §3 |
| `scmd/data/view/roles.py` | row kinds as the model's role ids (0 pad, 1 target, 2…10 kinds) | §5 |
| `scmd/data/view/cutoff.py` | cutoff_v1 = SYM-total@64 (E3b); SYM@c; P5@K (target-first), a switch of the assembly | §2 context, NC-20 |
| `scmd/data/view/distract.py` | per-load distractors: F (popularity-matched, default), U, and the retrieval-hard tier H_match / H_top (BM25 over kernel type references) | §2 BASE, Q6 |
| `scmd/data/view/index.py` | the per-load injection π into `[0, H)`, shown constants first, `⟨c⟩` on overflow only; D1's rule | §4, D1, NC-17/18 |
| `scmd/data/view/core.py` | the D7 arms' core lists (recipes), resolved at assembly by name and `decl_uid` | §4, D7 |
| `scmd/data/view/shard2.py` | format `scmd-view/2`: pre-assembly streams (ids with HOLE −1, the holes' const ids), W, tactic spans, D1 lists; the universe of slot streams with their segments | §3–§4 |
| `scmd/data/view/build2.py` | the builder: rows → examples (Article 7 accounting); the universe with companions (D4) | §2 |
| `scmd/data/view/assemble2.py` | assembly per load (gold, distractors, context, K bucket, slot order, π, hole filling); `collate_v5e` and `check_v5e_batch` (the model's batch contract) | §4, §6 |
| `scmd/data/view/decode2.py` | a proof stream back to Lean text by name (the oracle's input) | §7 |
| `scmd/data/view/splits2.py` | α-classes on the alpha digest; the novel-premises effect size (Q5) | plan "splits.py" |
| `scmd/data/view/audit2.py`, `probes2.py` | the `[S43e]` keys, by paths the builder does not take | gate draft |
| `scmd/data/view/cli2.py` | `build`, `splits`, `cores`, `audit`, `probes`, `fit-text` (cst2k's fit text), `term-symbols` (the term family's symbols, for cst2k's O1) | — |
| `config/views/v5e-mathlibonly-4a.toml`, `…-4a-cst2k.toml` | the development view specs of the 4A release: the stand-in, and cst2k's base | — |
| `config/views/cores/{none,lean_core,top100}.json` | the D7 arms' lists, built from the train side of this view's `file` split, with their recipes | D7 |

The vendored reader moved to scmd-bench `45a8084` (`v5e/builder`). It reads scmdb/5 and is
unchanged for scmdb/4: its diff is additive, and the v5d view tests pass on it. The v5d builder's
output does not move. Its `view_id` does, since `code_sha` folds the reader and the view package.

**The batch** (`collate_v5e`) is the one `corpus/v5e`'s model reads (`doc/v5e-model-2026-10-04.md`
§7), and `check_v5e_batch` enforces every value rule the model leaves to the collate.
`tests/unit/test_view_model_contract.py` runs a v5e `Scmd`'s MDLM loss on assembled batches in
three core arms.

On the full 4A view, a seeded 2,048 train examples per arm were assembled, bucketed by K and
collated at the pilot's geometry (Lt 256, Ly 384, Lp 80, batches of 32). They pass
`check_v5e_batch` in `none`, `lean_core` and `top100` (66 / 65 / 67 batches;
`doc/v5e-view-build-2026-10-04/batch_contract.py`, `standin.batch_contract.json`). With the
stand-in's base symbols, the cut is counted in the batch's `truncated`:
- 15.7% of targets and 1.8% of proofs;
- 53.0% / 63.0% / 57.7% of slots in the three arms.

## 2. Decisions taken here, and deviations from the contract

- **Distractors and the context are drawn per LOAD, not stored.** The shard holds what depends on
  neither the arm nor the load: streams, W, D1 lists and the universe. BASE = W \ core(arm) plus
  F-drawn distractors (`max(8, |G|)`, at most `k_max − |G|`), and the context is dealt from the target
  and BASE at assembly. So one shard serves the three arms and every epoch, and the per-epoch
  resampling the C2 argument rests on is kept.
- **The K bucket is the smallest of {16, 32, 64, 128} that holds BASE ∪ context**, not a uniform
  draw. A uniform K = 16 would cut the 64-row context and break the coverage rule. Past 128, context
  rows are cut from the end of the deal and counted (D8).
- **A distractor candidate's popularity is counted over the TRAIN rows the loader serves** (W minus
  the arm's core), so a test row's gold never weights a training draw.
- **The term family keeps `mdata` and `autoParam`'s syntax.** The two lossy transforms exist and are
  named, but are off by default: the gate wants identity 1.0, and a stripped term is not the statement
  of record. So a term stream can carry an `mdata` payload or a string literal as one symbol (§4).
- **Slots in the term family show the full telescope before `%colon`.** A target's colon follows its
  author (`after_colon`).
- **Binder names in the term family.**
  - Header binders take the names the print gives them. They are read one for one off the print's
    top-level binder groups: `(x₁ x₂ : α)` is two, and `[C α]` is one with no name.
  - An unnamed or machine-named instance binder (`inst_scmdbₖ`, from an explicit print) is `_`.
  - Every other binder is numbered after the header's. Its x/h comes from an approximate
    is-a-proposition test, and these binders are counted (`targets_binders_numbered_here`).
  - A target whose print does not align is refused (`target_header_unaligned`). On 4A that happens
    to no row. The build's manifest refuses none this way, and a scratch pass over every `ok` row
    found all 36,865 term-family targets aligned: 36,818 emitted, and 47 cut for other reasons.
- **A slot's print that spells a constant outside its spans** (NC-11) is not served. The slot falls
  back to its kernel term, which spells nothing, and this is counted (`view_print_spells_a_name`).
- **Universe names in the print family stay as printed** (`u_1`, `v`). The database records no span
  for a level parameter, and an `alpha_univ` print's names need not be the kernel's. The term family
  renames them `uᵢ`. This is an open question for cst2k's `u₀…u₇` rows.
- **Roles** follow the model's table (0 pad, 1 target, kinds 2…10, `n_roles = 11`), per the
  coordinator's correction of §5.
- **`v5e.surface_probe_auc_folded_max`** is computed as `[S43d]` defined it: the largest folded AUC
  of a single probe. The combined logistic (E3b's instrument) is reported beside it, and it is
  stricter.
- **The gold oracle is not run** (`v5e.gold_oracle_whole_view_frac` empty, §5). The decoding half
  (`decode2`) is built and checked against the database text.
- **With cst2k, W is the proof's holes**, which is the tokenizer's own reading of the denoting spans.
  It is checked against the database's spans, and a row where they differ is cut
  (`tokenizer:holes_differ_from_spans`).
- **cst2k has no term-family entry yet** (its O1). With `Cst2k.base()`:
  - a term-family target is cut (`tokenizer:term_family_unsupported`);
  - a slot whose only view is its term leaves the universe;
  - a row whose gold has no encodable view is cut (`gold_unencodable`);
  - a slot carries no companion, because the `%eqn`/`%ctor` markers are term symbols with no base
    row (`companions_without_marker_row`).
  The stand-in build carries all of these, and its figures (§3) are the view's. The cst2k build
  measures cst2k's refusals and writes the fit text.
- **The fit text** (`cli2 fit-text`) takes the rows that are train-side in both splits, at the
  curriculum endpoint (epoch 99, seed 0, arm `none`). It holds each example's target and proof, and every slot segment
  that load shows, as merge views, one line per served text. So it is weighted toward slot views,
  which is what the model reads most. Its record is the fit text's path with the suffix `.json`,
  where `scmd.tok.cst.fit` reads it. Every served text is written, and `comment_free_checked`
  counts the ones `comment_spans` finds comment-free, so a text with a comment makes the fit refuse
  instead of dropping out of the fit text unseen.
- **A leading dot is syntax in cst2k** (`.mk`): a name written after a dot that follows no term is
  its last component (`decode2`). The stand-in keeps the dot inside the hole, as v5d did.

## 3. Measured on the 4A release

All figures are `[m]`: node1, 2026-10-04, on the v5e-mathlibonly 4A release (`b0e240dc…`), with the
stand-in at the `symbols` stage. The build ran at `0fdc241`, and the splits and the core lists at
`2d37856`. The audit and the probes in the evidence ran at `ad8ce3d`
(`logs/measure2-4a.head`). The evidence is in `doc/v5e-view-build-2026-10-04/`, and the shard (492 MiB) is at
`/data/scmd/scratch/v5e/view/v5e-ml-4a-dev`. Lengths are in the stand-in's BASE symbols: one per
identifier, digit, character, space run or line break. cst2k's base is comparable, and its merges
compress further (§5 of its note: about ×0.5 on prints, ×0.6 on proofs).

**The build** took 1 h 10 min of wall time, peaking at 6.39 GiB RSS (6,699,400 KiB): 4,050 s for
the rows, 137 s for the universe. View `e3118b53…`; the stand-in's V is 4,658 symbols.

**Article 7, rows.** 254,161 rows were read, and 184,914 emitted. The refusals sum exactly to the
rest:

| reason | rows |
|---|---:|
| `status:not_written` | 67,276 |
| `status:refused` | 1,463 |
| `status:elab_failed` | 61 |
| `spelled_outside_reference` (NC-11; its 535 hits by gap shape: notation front 394, unrecorded 137, aesop rule 3, by-ascription 1) | 350 |
| `duplicate` | 96 |
| `w_over_k_max` | 1 |
| `target_header_unaligned` | 0 |

Of the 185,361 `ok` rows, 99.76% are emitted. The builder's later dedup fix (`5e3eadf`) cuts 2 more.

**Families.**
- Targets: print 148,096 (0.801), term 36,818 (0.199).
- Universe slots: print 0.793, term 0.207.
- Term targets whose binders are numbered here (not header binders): 99,140 binders.

**The weaker 4A sources were used, and counted:**
- `row_check_kernel` 36,818: every term-family target;
- `eqns` 18,680: universe definitions with no realized equation (27,319 − 8,639);
- `structures` 3,498: inductives whose constructors were read off the DAG.

### The `[S43e]` keys

| key | measured | draft gate | note |
|---|---|---|---|
| `v5e.database_id` | `b0e240dc…` | the Phase B release | 4A |
| `v5e.db_verify_ok` | true | true | the release's `VALIDATE.json` |
| `v5e.db_row_check_kernel` | **false** | true | Phase B |
| `v5e.db_after_colon_frac` | 0.999946 | 1.0 | over `ok` and `refused` text rows |
| `v5e.db_referenced_definitions_with_equations_frac` | **0.3387** (9,471 of 27,961); 0.3312 (9,516 of 28,729) one step down, as scmd-bench `78ea9fd` reads it | ≥ 0.99 | realized equations only; Phase B's `eqns` |
| `v5e.target_identity_frac` | **1.0** (184,914) | 1.0 | print: decodes byte for byte to the faithful print; term: `parse` gives `dag/alpha.b16` |
| `v5e.slot_identity_frac` | **1.0** (157,908 slots, 171,454 segments) | 1.0 | each segment, companions included |
| `v5e.write_set_in_base_frac.none` / `.lean_core` / `.top100` | **1.0 / 1.0 / 1.0** | 1.0 | 20,000 assembled rows per arm; also 1.0 on 9,011 rows (363 modules) with W re-derived from the database, and statically over all 184,914 rows |
| `v5e.cutoff_proof_independent` | **true** (0 of 20,000 differ) | true | the context recomputed from target and shuffled BASE, without proof or W |
| `v5e.spelled_names` | **0** | 0 | NC-11 over every print segment of the universe (129,757) and the targets and proofs of 9,011 sampled rows, each text first decoded from the shard, holes written as the database wrote them, and found byte-identical to the database's |
| `v5e.reference_violations` | **0** (9,011 rows) | 0 | the proof's holes are its outermost denoting spans, and the decoded proof is the database's byte for byte |
| `v5e.anon_on_shown_constant` | **0** | 0 | NC-18 |
| `v5e.gold_oracle_whole_view_frac` | not run | 1.0 | §5 |
| `v5e.view_comment_rows` | **0** | 0 | |
| `v5e.unk_rows` | 0 | 0 | 0 by construction with the stand-in (it interns every symbol); cst2k counts its refusals instead (§3.2) |
| `v5e.shown_definitions_with_equations_frac` | **0.4865** (185,772 of 381,817 shown) | 1.0 | realized equations only; Phase B |
| `v5e.index_overflow_frac` | **0.01695** at H = 512 over whole streams; **0** within Lt/Lp | ≤ 0.001 | see H below |
| `v5e.surface_probe_auc_folded_max` | **0.5441** (`n_reference_tokens`); combined logistic 0.5767 | ≤ 0.55 | default draw F; below |
| `v5e.alpha_dups_within_train` | **2** (fixed in the builder at `5e3eadf`) | 0 | 2 pairs with the same statement up to binder names and the same encoded proof |
| `v5e.cross_split_alpha_twins` | **0** | 0 | |
| `v5e.novel_premises_auc_deviation` | **0.0057** (AUC 0.4943) | ≤ 0.05 | 9,859 held-out premises of 118,827 |
| `v5e.family_shares` | targets 0.801 / 0.199; slots 0.793 / 0.207 | report | |
| `v5e.out_of_context_indices` | 180 / 312 / 451 / 701 (q50 / q90 / q99 / max) | report | per example, distinct constants shown by no row |
| `v5e.context_rows_by_role` | definition 328,565; class 248,746; structure/inductive 219,823; constructor 8,821; theorem 5,069; other 362; axiom/opaque 8 | report | 20,000 examples, arm `none` |
| `v5e.definitional_share` | — | report | needs E4/OPAQUE (4C) |
| `v5e.retrieval_hard_tier_tell` | **0.6278** combined (largest single probe 0.6153) | report | H_match, 5,000 rows |
| `v5e.H` | **1,024** over whole streams; **512** within Lt/Lp | report | D1's rule |
| `v5e.V` | 4,658 (stand-in) | report | cst2k's base: 1,846, V = 2,560 |

### The tells

The probes run on assembled examples: arm `none`, epoch 99, seed 0, a seeded 20,000 of the `file`
split's 175,237 train rows (H_match on 5,000 of them). They compare 85,831 gold slots against
181,555 distractors. Each figure is the within-example AUC, folded `max(a, 1 − a)` [m]:

| draw | bank_regex | slot_len | n_reference_tokens | n_shown_relations | carries_equations | family | role | largest single | **combined** |
|---|---|---|---|---|---|---|---|---|---|
| **F, role × length (the default)** | 0.522 | 0.529 | **0.544** | 0.516 | 0.500 | 0.513 | 0.500 | **0.5441** | **0.5767** |
| F, + family | 0.531 | 0.525 | 0.546 | 0.506 | 0.500 | 0.500 | 0.500 | 0.5455 | 0.5733 |
| **F, + constant density** (`role_len_refs`) | 0.505 | **0.534** | 0.502 | 0.504 | 0.501 | 0.503 | 0.500 | **0.5335** | **0.5036** |
| U (uniform, E3's draw) | 0.538 | 0.504 | 0.634 | 0.609 | 0.507 | 0.502 | 0.500 | 0.6337 | 0.6730 |
| H_match (retrieval-hard, reported) | 0.541 | 0.548 | 0.615 | 0.602 | 0.503 | 0.507 | 0.501 | 0.6153 | 0.6278 |

What the table shows:
- **The default passes `[S43d]`'s definition** (the largest single probe, 0.544), but not the
  combined logistic (0.577). Its largest tell is that gold slots name fewer constants per symbol
  than the popularity-matched distractors of their role and length.
- **Matching distractors on constant density as well brings every probe to 0.534 or below,** the
  combined one included (0.504). The two single probes the table leaves out (`rest_begins_colon`,
  `n_companions`) are at 0.511 and 0.501 there. The cost is a weak length tell (0.534) from the density strata's
  nearest-bucket fallbacks: 1,464 against the default's 37. This is the candidate default for the
  maintainer (§6).
- **Popularity matters,** as E3b found: U tells at 0.67 through popularity's correlates (density,
  relations).
- **The retrieval-hard tier keeps a relational tell** (n_shown_relations 0.60), as E3b found.
- **`carries_equations` (NC-21's probe) stays between 0.500 and 0.507 under every draw:**
  companions travel with every shown definition alike.
- **The sample matters.** A first run took the first 20,000 train rows, which are a few neighbouring
  modules in database order, and read bank_regex at 0.59 (that run was replaced, and its output was
  not kept); the seeded sample reads 0.52. The probes now sample at random.
  - H_match took the first 5,000 rows of the sorted seeded sample. Those are 24.7% of database
    order, so its figures carry some module locality. The code now draws them at random.

### What else the build measures

- **Splits.**
  - `file`: 364 of 7,267 families are held out; 9,677 test rows.
  - `novel_premises`: 9,949 test rows.
  - Train rows in both splits: 166,547. Frozen evaluation rows forced test-side: 750.
  - α-classes: 148 shared, closed with 13 row-by-split moves to the test side.
- **Core lists** (from the `file` split's 175,237 train rows; recipes in each file):
  - `top100` has 100 constants, from `rfl` (24,829 rows) down to `lt_of_le_of_lt` (400);
  - `lean_core` has 171 constants (the model's placeholder is 256), from `rfl` and `Eq` to
    `Sum.elim` (177 rows; the floor is 0.1% × 175,237 = 175.2, so 176 rows);
  - all resolve by name and `decl_uid`.
- **Companions.**
  - 31.6% of the universe's definitions carry realized equations; 99.9% of its inductives carry
    constructors (93 constructors cut past 8).
  - In assembled examples, 48.7% of shown definitions carry equations.
- **K buckets** (arm `none`, 20,000 rows): 16: 4; 32: 2,939; 64: 11,754; 128: 5,303.
  - Per example (q50 / q90 / q99 / max): slots 52 / 77 / 126 / 128, context 40 / 64 / 64 / 64,
    distractors 8 / 10 / 31 / 64, gold 2 / 10 / 31 / 124.
  - 4,560 context rows were cut past 128 (D8).
  - The core arms shift the mix: `lean_core` has 2,324 at 32 and 14,119 at 64; `top100` has 679 at 32.
- **Lengths, in base symbols** (q50 / q90 / q99 / max):
  - targets: 100 / 451 / 2,281 / 16,078, of which print 86 / 169 / 304 and term 446 / 1,660 / 3,953;
    15.8% exceed Lt = 256;
  - proofs: 19 / 115 / 513 / 3,969; 1.7% exceed Ly = 384;
  - slots: 100 / 515 / 2,401 / 16,079, of which print 87 / 200 / 1,108 and term 369 / 1,540 / 3,967;
    62% exceed Lp = 80.
- **The term family is about five times the print.** 40.7% of its non-hole symbols are universe
  instantiations (`%univ`, `%lp`, level operators, `uᵢ`, and their parentheses); the census is in
  `/data/scmd/scratch/v5e/view/o1/`. Dropping them would be a named lossy transform, and identity
  would then hold only modulo universe levels.
- **H** (D1: the smallest power of two ≥ 400 with overflow ≤ 0.1% of examples):
  - distinct constants per example (target, slots, companions; arm `none`) are 233 / 391 / 543 / 809
    over whole streams, and 119 / 181 / 272 / 387 within Lt = 256 and Lp = 80;
  - overflow shares at H = 256 / 384 / 400 / 512 / 1,024 are 0.42 / 0.11 / 0.086 / 0.017 / 0 whole,
    and 0.015 / 0.00005 / 0 / 0 / 0 within Lt/Lp;
  - so the rule gives 1,024 for π over every constant of the example, and 512 for π over what the
    collated geometry keeps (§6, question 2).

### 3.2 The build on cst2k's base, and the fit text

Not completed on 4A. The build was stopped at 170,000 of 254,161 rows when the view moved to Phase B
(§3.3), and its fit text is Phase B's. At 170,000 rows it had emitted 70,571 and refused, by reason:
- `status:not_written` 49,834; `tokenizer:term_family_unsupported` 23,869; `gold_unencodable` 21,680;
- `tokenizer:undeclared_word` 1,912; `status:refused` 1,041; `tokenizer:noncanonical_local` 512;
- `tokenizer:unresolved_identifier` 247; `spelled_outside_reference` 139; `tokenizer:unseen_token` 73;
- `status:elab_failed` 61; `duplicate` 45; `tokenizer:span_misaligned` 7;
  `tokenizer:literal_unsupported` 6; `tokenizer:unseen_local` 2; `w_over_k_max` 1.

(`logs/build-cst2k.log`, `logs/measure2_4a.log`.)

### 3.3 The Phase B release

The coordinator moved the view to Phase B on 2026-10-04 (about 18:50Z), first to **build 4**
(`/data/scmd/scratch/v5e/ml/release-b4`, `43fd01bc…`, provisional). At 19:33Z they named **build 5**
the final Phase B release: `/data/scmd/scratch/v5e/ml/release-b5`, `0b031c70…`, hash-verified, built
by scmd-bench v5e/lean-batch `248efc6`. The view, the cst2k fit streams and the `[S43e]` figures pin
build 5. Two runs were stopped on the way:
- the 4A cst2k build, at 170,000 of 254,161 rows (the retrieval-hard re-run on 4A was dropped with it);
- the build-4 stand-in build, at 90,000 rows: 54,198 emitted; refused `status:not_written` 35,457,
  `status:refused` 272, `spelled_outside_reference` 37, `duplicate` 30, `target_header_unaligned` 6
  (`logs/b4/build.log`).

What changed in the code to read Phase B, with no weaker source:
- **The reader** is scmd-bench v5e/builder `1ca1aef`, the merged Phase B batch, pinned in
  `/data/git/scmd-bench.git`. Its reader is `248efc6`'s byte for byte, and it reads 4A, build 4 and
  build 5.
- **A definition's equations are its own `eqns` record when it has one** (build 5: the lemmas Lean
  answered with, in Lean's order, whatever their names, such as `irreducible_def`'s
  `Complex.exp_def`). Otherwise the name rule over `relations/equations.jsonl` applies, as on 4A and
  build 4.
- **D4's population is the reader's.** `v5e.db_referenced_definitions_with_equations_frac` now counts
  the showable definitions any row references, any side, plus one step down. These are the
  definitions the database's `eqns` stage asks Lean about: kind `def`, role `definition`, and not
  internal, a matcher, a no-confusion, reserved or an auxiliary recursor. This is the gate's
  "31,091 of 31,096". `v5e.shown_definitions_with_equations_frac` counts the shown slots in that
  population, and every slot of role `definition` is reported beside it. The 4A figures above used
  the statement-side reading, and that reading stays in the audit as
  `db_statement_referenced_definitions_with_equations_frac`.
- **A split is the database's.** `cli2 splits --reuse <view>/splits.json` gives a view the sides of a
  reference view whose rows it holds. Without that, cst2k's refusals would shift which families
  `file` holds out, and a row could be test in one view and in the fit text of another.
- **The known gap the coordinator named:** 20 category-theory rows are refused by the kernel-type
  check, because the injected header comes back beta-reduced. They are `refused`, so no view serves
  them; the audit counts refused rows by verdict (`db_refused_rows_by_check`).

The measure-tier tests build 1,500 rows of each release, and they pass on both. On Phase B, no
fallback is accepted or used, the constructors come in declaration order, and a slot carries
equations exactly when its definition has some. cst2k's base builds the Phase B rows, and its fit
text goes through `scmd.tok.cst.fit`.

## 4. The tokenizer: what the view calls, and what cst2k still owes

cst2k's base stage is merged here (`corpus/v5e` `6c87da4`). The builder takes the tokenizer as a
parameter and calls only design §3's interface. The stand-in (`standin.py`) takes the same calls,
so either one can build a view.

**What the view passes per text** (cst2k's note §6):
- **a print** (target or slot): every span that carries a constant, with its raw kind; the binder
  table's `(start, end, name)` occurrences; `kind="print"`;
- **a proof**: every reference with the view's kind (the denoting ones become holes); the binder
  table (its `local` records and `fvar` occurrences, the names the statement binds, the rename's
  canonical names); the namespaces the declaration opens (`scopes.active_namespaces |
  inner_opens`, as `tools/measure/cst2k_release.py` does); the tactic records; `kind="proof"`.

**What the view does with the result:**
- a refusal (`SymbolRefusal`, `EncodeRefusal`) is a cut row or an absent view, counted by its
  `reason`;
- the holes `encode` returns are W;
- a base encoding is one id per symbol, so the symbol offsets map tactic spans onto ids.

**What cst2k still owes the view** (none of these is in the view's code):
1. **A term-family entry (O1).** Its symbol classes are listed in
   `/data/scmd/scratch/v5e/view/o1/term_streams.jsonl.census.json`: 78,515 streams, 684 distinct
   symbols, 48.7M occurrences. The streams themselves, with holes as `P`, are in
   `term_streams.jsonl` beside it. The classes are:
   - 25 keywords (`%v %lp %univ %^= %^ %= %pi %ls %lmax %lz %d %c %i %sort %lam %colon %nat %s %mdata
     %limax %let %nd1 %proj %nd0 %str`);
   - the parentheses;
   - canonical binder names (`x₀…` past 64, `h₀…`, `_`) and universe names (`u₀…u₁₂…`);
   - 390 distinct numerals, 380 of them multi-digit, each written as one symbol (cst2k spells
     digits);
   - 1,048 `mdata` payload occurrences (29 distinct JSON payloads) and 3 string literals (1
     distinct).

   The view also needs rows for the companion markers `%eqn` and `%ctor`.
2. **Offsets per id once merges exist**, so tactic spans map onto a merged stream. `token_ranges`
   needs `[start, end)` per id; the base gives it per symbol.
3. **Universe names** (O4). The print family keeps `u_1`, `v` as written, and the term family names
   them `uᵢ`.
4. **The fit.** `cli2 fit-text` writes the merge views of a cst2k-base view's train streams (rows
   train-side in both splits; endpoint load; arm `none`), with the comment check in the sidecar.
   §3.2 measures it on 4A. The term family joins the fit text once O1 lands. The sidecar is where
   `python -m scmd.tok.cst.fit` reads it, and a measure-tier test fits 64 merges through that CLI
   on a 1,500-row fit text. The fit itself writes `scmd/tok/artifacts/cst2k`, which this branch does
   not touch, so it is the tokenizer branch's step.

## 5. The Phase B database: what build 5 provides, and what it still lacks

Build 5 (`0b031c70…`) has every feature the 4A release lacked, so the view accepts no weaker source
(the measure tests check that no fallback is accepted or used):
- **`eqns`.** 48,594 constants carry Lean's own lemma list. The equations index covers 52,547
  definitions, and the database's `referenced_definitions_have_equations` misses 30 of 31,205: 5
  empty-match definitions and 25 private matcher splitters, kinds the stage never asks about. A shown
  definition's companions are its `eqns` record (§3.3). On 4A only realized equations existed.
- **`relations/structures.jsonl` and `ctors`**: 5,525 structures, and constructors in declaration
  order. On 4A the constructors were read off the DAG, in const-id order.
- **`row_check_kernel`**: every `ok` row (186,012: 184,127 `alpha`, 1,885 `exact`) was checked
  against the STORED kernel type. 812 rows were refused: `elab_error` 521, `uses_local_notation` 234,
  `aux_proof_not_standalone` 27, `defeq_inst` 20, `no_split` 10. The 20 `defeq_inst` rows are the known
  category-theory gap, whose injected header comes back beta-reduced. They are `refused`, so no view
  serves them. On 4A, a term-family target's proof had been checked against its print.
- **L0-only renders**: all 361,188 renders are at level 0.

What it still lacks, for the view:
- **`OPAQUE.jsonl`** (4C), so `v5e.definitional_share` stays empty. scmd-bench `1ca1aef` carries the
  stage's code (`scmdb/opaque.py`), but this release has no output from it.
- **A DAG node per render span.** The spans still carry Lean's `pos` only. So the term family reads
  its header names off the print's binder groups, and a target whose print groups its binders
  differently from the kernel is cut (`target_header_unaligned`, §3B). An example is
  `AlexandrovDiscrete.sup`: its source binds two anonymous hypotheses before the colon, and its
  print shows them as arrows.

## 6. Open questions for the maintainer

1. **The tell bound under the default draw** (§3, "The tells").
   - The default F passes `[S43d]`'s single-probe definition at 0.544, but not the combined
     logistic, at 0.577.
   - F matched on constant density as well (`strata = "role_len_refs"`, a switch of the assembly)
     passes both, at 0.534 and 0.504. **Proposed as the default.**
   - The gate draft does not say which definition it gates.
2. **H, against what the model reads** (§3). Overflow is measured two ways: over whole slot
   streams, which is what assembly injects today, and within Lt/Lp. Drawing π only over the
   constants inside the collated geometry would make overflow a function of Lp. That is a model-side
   question.
3. **Lp, and long slots.** Companions make slots long (§3, lengths). The options are to cap
   companions (as constructors are capped at 8), to raise Lp, or to accept the truncation, which is
   counted.
4. **`mdata` payloads and string literals in term streams.** They are kept for identity, so a term
   stream can carry a JSON payload or a string as one symbol. The alternatives are to strip them
   (losing identity 1.0 on those terms) or to have cst2k tokenize them (O1).
5. **Universe names in the print family** (`u_1`, `v`). They stay as printed; canonical names are
   O4 / Phase B.
6. **The K policy.** K is the smallest bucket that holds BASE ∪ context, not a uniform draw (§2).
7. **Distractors and context per load, not stored** (§2). This was decided here; the design doc
   leaves it implicit.
8. **`⟨self⟩` is decoded as the target's last name component**, which resolves inside its own
   body. The oracle should confirm it on the recursive rows: 0 on 4A's sample.

## 7. What the training pipeline reads

The training data path (`corpus/v5e-pipe`, cut from this branch at `2f565a7`) consumes
`scmd/data/view/assemble2.py`. **Its API has not changed since `2f565a7`.** What changed beside it
is additive:
- `Shard2.tokenizer()` returns cst2k for a shard cst2k built; it returned None before. The returned
  tokenizer is refused when its `tokenizer_id` is not the shard's.
- `splits2.restrict` and `cli2 splits --reuse`.
- `decode2`'s leading-dot rule.

**One example per load:**
1. `shard = Shard2(view)`. The build-5 stand-in view is `/data/scmd/scratch/v5e/view/v5e-ml-b5`,
   and `splits.json` sits beside it.
2. `train = splits2.train_rows(json.load(splits.json), shard, ["file"])`. Add `"novel_premises"` for
   the rows that are train-side in both splits.
3. `ids, _ = core.load_arm(arm).resolve(by_name, uid)`. The lists are
   `config/views/cores/{none,lean_core,top100}.json`; `by_name` maps a constant's name to its id and
   `uid` maps an id to its `decl_uid`, both from `shard.consts`.
4. Build the assembler:
   ```
   asm = V5eAssembler(shard, Arm(arm, tuple(ids)), vocab_size=man["tokenizer"]["vocab_size"],
                      self_id=man["tokenizer"]["self_id"], pool_rows=train, H=spec.index_pool,
                      k_max=spec.k_max, buckets=spec.k_buckets, c_max=spec.c_max, draw=spec.draw,
                      cutoff=spec.cutoff, strata="role_len")
   ```
   `man` is the shard's manifest and `spec` is `ViewSpec2.load(<the view's toml>)`. `pool_rows` must
   be the train rows, so that a test row's gold never weights a training draw.
5. `a = asm.assemble(i, seed=run_seed, epoch=e)`. This is a pure function of `(seed, epoch, i)`.
   Distractors, the context, K, the slot order and π are all drawn per load.

**Batches.** Bucket the loads by `a.k`, then call `collate_v5e(batch, lt=, ly=, lp=, k=bucket,
layout=asm.layout)`. It raises `BatchContractError` on any breach of the model's contract.
`torch_collate_v5e` takes the same arguments and returns tensors. `truncated` counts every cut.

**The id space is the arm's** (`asm.layout`): `V`, `V_out = V + n_core`, the pointers, then
`index_base`, then `overflow_id`. So the model's `vocab_size`, `n_core`, `k_max` and `H` must match
the shard's manifest, the arm's list and the spec.

**What is not training data yet.**
- The stand-in view is measured, never trained on. Its V is the stand-in's base symbol count
  (4,658 on 4A), not cst2k's 2,560. Its lengths are base symbols, about twice what cst2k's merges
  will give. At the pilot's geometry it cuts many slots (§3, the batch contract).
- Training data needs cst2k at the `encode` stage: its O1 (the term family), then the fit on this
  view's fit text, then a rebuild with `Cst2k.load()` (spec `stage = "encode"`). The split must be
  `--reuse`d from the stand-in view so the fit text stays train-only.
- Decisions the spec leaves open (§6): the distractor strata (`role_len`, or `role_len_refs`, which
  passes the combined tell), H (512 or 1,024), and companions against Lp.
