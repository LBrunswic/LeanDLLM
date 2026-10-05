# corpus v5e view: what is built and what it measures (2026-10-04)

**Branch** `corpus/v5e-view2` (worktree `~/LeanDLLM-v5e-view`), cut from `corpus/v5e` @ `d3fd612`.
`corpus/v5e` is merged in twice: @ `5394b32` (the v5e model) and @ `6c87da4` (cst2k's base stage). **Contract**
`doc/v5e-view-design-2026-10-04.md`, §5 as corrected on 2026-10-04 (the model's 11-row role table);
**plan** Phase 5 ("The example format", "Index tokens", "Code"); **gate keys** the `[S43e]` draft
(`~/LeanDLLM-v5e/doc/v5e-S43e-draft-2026-10-04.md`, not registered). The v5d builder (`build.py`,
`source.py`, `encode.py`, `decode.py`, `splits.py`, …) is untouched; v5e is new modules beside it.

**Status.** Everything below runs end to end on the v5e-mathlibonly **Phase B** release, **build 5**
(`0b031c70…`, `/data/scmd/scratch/v5e/ml/release-b5`), at the `symbols` stage, and nothing here is
trained on. Build 5 is the release the `[S43e]` figures pin (§3B). There are two builds of it:
- with the **stand-in** tokenizer, which carries the term family. The `[S43e]` figures are this
  view's;
- with **cst2k's base**, whose term entry is still owed (its O1). It measures cst2k's refusals and
  writes the fit text of the merges (§3B).

The same code was first measured on the **4A** release (`b0e240dc…`, §3). Those figures are kept
with their provenance and are not the `[S43e]` figures. What still stands between this view and
training data is cst2k's O1 and its fit (§4, §7). Build 5's two gaps for the view are in §5.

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
| `scmd/data/view/splits2.py` | α-classes on the alpha digest; the novel-premises effect size (Q5); one split per database (`restrict`: a view takes the sides of a reference view that holds its rows) | plan "splits.py" |
| `scmd/data/view/audit2.py`, `probes2.py` | the `[S43e]` keys, by paths the builder does not take | gate draft |
| `scmd/data/view/cli2.py` | `build`, `splits`, `cores`, `audit`, `probes`, `fit-text` (cst2k's fit text), `term-symbols` (the term family's symbols, for cst2k's O1) | — |
| `config/views/v5e-mathlibonly-{4a,b4,b5}.toml`, `…-cst2k.toml` | the view specs of the 4A release and of Phase B builds 4 and 5 (the stand-in, and cst2k's base); Phase B's accept no weaker source | — |
| `config/views/cores/{none,lean_core,top100}.json` | the D7 arms' lists, built from the train side of the `file` split, with their recipes (4A's at `b3824f7`, build 5's since) | D7 |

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
- **What opens a companion** (`[companions] marker`). With a term entry, it is the term family's
  `%eqn`/`%ctor`. Without one (cst2k's base, before its O1), it is a line break at width 0: one layout
  symbol in both tokenizers. No faithful print holds one: Lean's printer indents every continuation
  line, and 0 of build 5's 268,397 faithful prints break a line at width 0. No term stream holds a
  line break either. One marker is enough, because a definition's companions are its equations and an
  inductive's are its constructors, never both. Until this was added, a cst2k build served no
  companion at all; the coordinator found it.

## 3. Measured on the 4A release (superseded for the `[S43e]` keys by §3B)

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

## 3B. Measured on the Phase B release, build 5: the `[S43e]` figures

All figures are `[m]`: node1, 2026-10-04, on build 5 (`0b031c70…`), with the stand-in at the
`symbols` stage. Every step ran at `605b547`, as one pipeline (`doc/v5e-view-build-2026-10-04/b5/`:
`head`, `pipeline.log`, `measure_phaseb.sh`). The shard (559 MiB) is
`/data/scmd/scratch/v5e/view/v5e-ml-b5`, view `9503e695…`; the stand-in's V is 5,416. Lengths are in
base symbols, as in §3.

**The build** took 1 h 15 min of wall time (4,405 s for the rows, 83 s for the universe), peaking at
7.08 GiB RSS (7,424,172 KiB). No weaker source was accepted or used.

**Article 7, rows, per family.** A row's family is the one its statement takes: print when its L0
print is faithful, else the kernel term. Every outcome is counted under it, and the counts close
per family and in total:

| outcome | print | term | total |
|---|---:|---:|---:|
| emitted | 148,460 | 37,087 | 185,547 |
| `status:not_written` | 40,739 | 26,598 | 67,337 |
| `status:refused` (by the kernel-type check: `elab_error` 521, `uses_local_notation` 234, `aux_proof_not_standalone` 27, `defeq_inst` 20, `no_split` 10) | 498 | 314 | 812 |
| `spelled_outside_reference` (NC-11; its 535 hits by gap shape: notation front 394, unrecorded 137, aesop rule 3, by-ascription 1) | 333 | 17 | 350 |
| `duplicate` | 69 | 30 | 99 |
| `target_header_unaligned` | 0 | 15 | 15 |
| `w_over_k_max` | 1 | 0 | 1 |
| rows | 190,100 | 64,061 | 254,161 |

Of the 186,012 `ok` rows, 99.75% are emitted. Against 4A: 633 more rows are emitted, the 61
`elab_failed` rows are gone, 651 fewer rows are `refused`, and 15 term-family targets are cut whose
print groups the header binders differently from the kernel (§5).

**Families.** Targets: print 0.800, term 0.200. Universe slots: print 0.791, term 0.209. There are
158,497 slots and 188,904 segments (print 130,020, term 58,884), companions included.

**Companions (D4).**
- The universe holds 27,415 slots of role `definition`. 25,174 of them are in D4's population (what
  the database's `eqns` stage asks Lean about, §3.3), and 25,152 of those carry equations.
- The 22 that do not fall in two groups:
  - 5 definitions by empty match (`Fin2.elim0`, `List.Pi.nil`, `Multiset.Pi.empty`, `PEmpty.elim`,
    `Vector3.nil`). They are among the 30 the database's own check reports missing; the rest are 25
    private matcher splitters, which no slot shows.
  - 17 the view shows that the database's population does not hold: 16 simprocs (`Nat.reduceAdd`,
    `reduceIte`, …) and `Rat.div`. The view's W is the proof TEXT's denoting spans, so
    `simp only [Nat.reduceAdd]` shows the simproc. The database's population is the proof TERM's
    references, where a simproc never occurs.
- The other 2,241 slots of role `definition` are outside D4's population: internal details (2,124,
  all autoParam syntax constants, `_auto_N` and `_autoParam`), matchers (85), auxiliary recursors (15),
  Prop-typed definitions (13) and no-confusions (4). None carries equations.
- 3,497 of 3,500 inductives carry constructors, in declaration order; 93 constructors are cut past 8.
- **Most equation lemmas have no faithful print.** Of the universe's equation-lemma companion
  segments, 24,669 are term family and 1,768 print family; the constructors split 2,831 print and
  1,139 term. Only 1,625 of the 25,152 definitions with equations have a printed equation lemma.
  So a tokenizer without the term family (cst2k's base, before O1) can serve D4's equations for at
  most 6.5% of definitions. Either cst2k's O1 or L0 prints of the generated lemmas would lift that.

### The `[S43e]` keys on build 5

| key | measured | draft gate | note |
|---|---|---|---|
| `v5e.database_id` | `0b031c70…` | the Phase B release | build 5 |
| `v5e.db_verify_ok` | **true** | true | `VALIDATE.json`: every check ok |
| `v5e.db_row_check_kernel` | **true** | true | every `ok` row `alpha` or `exact` against the stored type |
| `v5e.db_after_colon_frac` | **1.0** over `ok` rows; 0.999946 over `ok` and `refused` | 1.0 | the 10 rows refused `no_split` have none, by definition |
| `v5e.db_referenced_definitions_with_equations_frac` | **0.999039** (30 missing of 31,205) | ≥ 0.99 | the reader's population; the database's own check gives the same 30 |
| `v5e.db_structures_rederived` | **true** | true | the release's verify |
| `v5e.target_identity_frac` | **1.0** (185,547) | 1.0 | print: byte for byte; term: `dag/alpha.b16` |
| `v5e.slot_identity_frac` | **1.0** (158,497 slots, 188,904 segments) | 1.0 | companions included |
| `v5e.write_set_in_base_frac.none` / `.lean_core` / `.top100` | **1.0 / 1.0 / 1.0** | 1.0 | 20,000 assembled rows per arm; 1.0 also with W re-derived from the database on 9,536 rows (363 modules), and statically on every row |
| `v5e.cutoff_proof_independent` | **true** (0 of 20,000 differ) | true | |
| `v5e.spelled_names` | **0** | 0 | every print segment of the universe (130,020) and the 9,536 sampled rows' targets and proofs |
| `v5e.reference_violations` | **0** | 0 | 9,536 rows |
| `v5e.anon_on_shown_constant` | **0** | 0 | NC-18, all three arms |
| `v5e.gold_oracle_whole_view_frac` | not run | 1.0 | §6 |
| `v5e.view_comment_rows` | **0** | 0 | |
| `v5e.unk_rows` | 0 | 0 | the stand-in interns every symbol; cst2k's refusals are its own figures (§3B, cst2k) |
| `v5e.shown_definitions_with_equations_frac` | **0.997109** (374,543 of 375,629 shown) | 1.0 | D4's population; the 1,086 shown without are the 22 definitions above. Over every slot of role `definition`: 0.979146. Under the reading the coordinator proposes to the maintainer (shown definitions that HAVE lemmas): **1.0**, since a slot carries equations exactly when the database has some (a measure test checks it) |
| `v5e.index_overflow_frac` | **0.05175** at H = 512 over whole streams; **0** within Lt/Lp | ≤ 0.001 | see H below |
| `v5e.surface_probe_auc_folded_max` | **0.5565** (`n_reference_tokens`); combined logistic 0.5876 | ≤ 0.55 | default draw F; **0.5254** and 0.5212 with density strata (`role_len_refs`); below |
| `v5e.alpha_dups_within_train` | **0** | 0 | |
| `v5e.cross_split_alpha_twins` | **0** | 0 | |
| `v5e.novel_premises_auc_deviation` | **0.009282** (AUC 0.4907) | ≤ 0.05 | 9,882 held-out premises of 119,171 |
| `v5e.family_shares` | targets 0.800 / 0.200; slots 0.791 / 0.209 | report | |
| `v5e.out_of_context_indices` | 212 / 375 / 553 / 837 (q50 / q90 / q99 / max) | report | |
| `v5e.context_rows_by_role` | definition 328,499; class 240,329; structure/inductive 217,979; constructor 8,794; theorem 5,103; other 374; axiom/opaque 11 | report | arm `none`, 20,000 examples |
| `v5e.definitional_share` | — | report | no `OPAQUE.jsonl` (§5) |
| `v5e.retrieval_hard_tier_tell` | **0.6490** combined (largest single probe 0.6198) | report | H_match, a seeded 5,000 of the 20,000 |
| `v5e.H` | **1,024** over whole streams; **512** within Lt/Lp | report | D1's rule |
| `v5e.V` | 5,416 (stand-in) | report | cst2k's base: 1,846 rows, V = 2,560 |

The `cst2k_*` keys belong to the tokenizer's certification, not to this view.

### The view's shape on build 5

- **K buckets** (20,000 rows, arm `none`): 16: 27; 32: 3,291; 64: 11,333; 128: 5,349. 5,030 context
  rows were cut past 128 (D8).
  - `lean_core`: 16, 2,501, 13,908, 3,575. `top100`: 4, 749, 13,862, 5,385.
  - Per example (q50 / q90 / q99 / max): slots 52 / 77 / 128 / 128, context 40 / 64 / 64 / 64,
    distractors 8 / 10 / 32 / 64, gold 2 / 10 / 32 / 114.
- **Index overflow and H.**
  - Distinct constants per example (target, slots, companions; arm `none`) are 264 / 455 / 642 / 965
    over whole streams, and 130 / 196 / 292 / 380 within Lt = 256 and Lp = 80.
  - The overflow shares at H = 256 / 384 / 400 / 512 / 1,024 are 0.52 / 0.21 / 0.18 / 0.052 / 0 over
    whole streams. Within Lt/Lp they are 0.023 at H = 256 and 0 from 384 up.
  - Companions made the whole streams longer than on 4A (0.017 at H = 512 there). So H = 512 now holds
    only if π is drawn over what the collated geometry keeps (§6, question 2).
- **Lengths, in base symbols** (q50 / q90 / q99 / max):
  - targets: 100 / 454 / 2,305 / 16,078 (print 86 / 169 / 304, term 446 / 1,671 / 4,048); 15.9%
    exceed Lt = 256;
  - proofs: 19 / 115 / 515 / 3,969; 1.7% exceed Ly = 384;
  - slots: 113 / 820 / 3,081 / 46,048 (print 98 / 422 / 2,099, term 410 / 1,793 / 4,930); 67.3%
    exceed Lp = 80. Against 4A's 62%, the companions have lengthened them.
  - Per universe slot, unweighted: the handle and the slot's own view are 92 / 380 / 2,085 / 16,079
    (57.3% over 80), against 113 / 820 / 3,081 / 46,048 with companions (67.3%; 36.0% over 160).
    The own view alone is 80 / 164 / 296 / 1,060 in the print family (49.7% over 80, 10.7% over 160)
    and 344 / 1,432 / 3,608 / 16,079 in the term family (86.2% over 80).
  - Every cut is counted, never silent: `collate_v5e` marks each cut stream per example (§7).
- **Splits.**
  - `file`: 364 of 7,277 families are held out, with 9,719 test rows.
  - `novel_premises`: 9,979 test rows.
  - 167,084 rows are train-side in both; 752 frozen evaluation rows are forced test-side.
  - α-classes: 146 shared, closed with 15 row-by-split moves.
- **Core lists**, from the `file` split's 175,828 train rows, committed in `config/views/cores/`:
  - `lean_core` holds the same 171 constants as 4A's, in a slightly different order;
  - `top100` swaps one constant: `CategoryTheory.NatTrans.app` comes in, `lt_of_le_of_lt` goes out.

### The tells on build 5

The probes ran at `c1b89d2`, whose assembly is the same as `605b547`'s load for load (§7). They
use arm `none`, epoch 99, seed 0, and a seeded 20,000 of the `file` split's train rows: 85,775 gold
slots against 181,170 distractors. The retrieval-hard tier uses a seeded 5,000 of them. Each figure is
the within-example AUC, folded `max(a, 1 − a)` [m]:

| draw | bank_regex | slot_len | n_reference_tokens | n_shown_relations | carries_equations | n_companions | rest_begins_colon | family | role | largest single (`[S43d]`'s four and equations) | **combined** |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **F, role × length (the default)** | 0.502 | 0.514 | **0.556** | 0.529 | 0.551 | 0.551 | 0.547 | 0.504 | 0.500 | **0.5565** | **0.5876** |
| F, + family | 0.506 | 0.514 | 0.555 | 0.527 | 0.551 | 0.551 | 0.547 | 0.500 | 0.500 | 0.5554 | 0.5859 |
| **F, + constant density** (`role_len_refs`) | 0.508 | 0.513 | 0.525 | 0.503 | 0.507 | 0.507 | 0.514 | 0.509 | 0.500 | **0.5254** | **0.5212** |
| U (uniform) | 0.515 | 0.509 | 0.640 | 0.579 | 0.552 | 0.552 | 0.551 | 0.508 | 0.500 | 0.6402 | 0.6678 |
| H_match (retrieval-hard, reported) | 0.523 | 0.535 | 0.620 | 0.605 | 0.559 | 0.559 | 0.551 | 0.508 | 0.500 | 0.6198 | 0.6490 |

What the table shows:
- **The default draw fails the draft bound on build 5** under either definition: 0.5565 for the
  largest single probe, 0.5876 combined (4A: 0.5441 and 0.5767). The density strata pass both, at
  0.5254 and 0.5212. **So `role_len_refs` is proposed as the default** (§6, question 1). Its cost is
  the nearest-bucket fallbacks: 10,070 against the default's 33.
- **Phase B's equations bring a new tell in arm `none`: `rfl`.** `rfl` is a `def` whose type is a
  proposition. Its role in the view is `definition` (kind `def`), but D4's population leaves it out
  (its database role is `premise`), so it carries no equations. It is also the gold slot proofs
  write most: 401 times in 3,000 sampled examples. Gold definitions carry equations in 80.2% of
  slots and distractor definitions in 92.5%, so `carries_equations` and `n_companions` read 0.551.
  The density strata bring them to 0.507. In the `lean_core` and `top100` arms `rfl` is a core
  token, never a slot. Giving a Prop-typed `def` the role `theorem` would remove the tell at its
  source, but that changes the role table's reading and needs a rebuild (§6, question 12).
- **The retrieval-hard tier keeps its relational tell** (n_shown_relations 0.605), as on 4A.

### cst2k's base on build 5 (before its O1)

The same rows built with `Cst2k.base()` (spec `v5e-mathlibonly-b5-cst2k.toml`, companions opened by a
width-0 line break, §2), at `c1b89d2` (`b5/head-part2`). It took
59 min 30 s of wall time and 6.29 GiB RSS (`b5/build-cst2k.time`). The view is
`/data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k`, view `b66f791c…`, and it takes the stand-in view's
split (`splits --reuse`). Its accounting closes (`identity: true`) [m]:

| outcome | print | term | total |
|---|---:|---:|---:|
| emitted | 110,170 | 0 | 110,170 |
| `tokenizer:term_family_unsupported` | — | 37,117 | 37,117 |
| `gold_unencodable` (a gold slot with no encodable view) | 34,262 | — | 34,262 |
| `tokenizer:undeclared_word` | 2,741 | — | 2,741 |
| `tokenizer:noncanonical_local` | 783 | — | 783 |
| `tokenizer:unresolved_identifier` | 379 | — | 379 |
| `tokenizer:unseen_token` / `span_misaligned` / `literal_unsupported` / `unseen_local` | 102 / 13 / 8 / 2 | — | 125 |
| the database's and the view's own cuts (`status:*`, NC-11, `duplicate`, `target_header_unaligned`, `w_over_k_max`) | 41,640 | 26,944 | 68,584 |

- The universe holds 90,132 slots (the stand-in view: 158,497). 30,352 slots whose only view is their
  term leave it (`view_term_refused:term_family_unsupported`), and 16,934 companions do not encode.
- Of the 17,045 definitions in D4's population, 1,441 carry equations: a printed equation lemma is
  rare on build 5 (§3B, companions).
- The fit text (`b5/cst2k.fit_text.json`): 100,604 train rows at the endpoint load, 6,583,783 texts
  (targets, proofs and slot segments), all checked comment-free. It holds the print family only.

This is the state cst2k's O1 changes: a term entry removes the first two rows of the table and the
universe's term-only slots (§4).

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
1. **A term-family entry (O1).** On build 5, its census is
   `/data/scmd/scratch/v5e/view/o1-b5/term_streams.jsonl.census.json`: 95,971 streams, 1,429
   distinct symbols (4A: 78,515 and 684). The streams themselves, with holes as `P`, are in
   `term_streams.jsonl` beside it. The classes are:
   - 25 keywords (`%v %lp %univ %^= %^ %= %pi %ls %lmax %lz %d %c %i %sort %lam %colon %nat %s %mdata
     %limax %let %nd1 %proj %nd0 %str`);
   - the parentheses;
   - 404 canonical binder and universe names: `x₀` to `x₃₀₃`, far past cst2k's 64 local rows, and
     `h₀…`, `_`, `u₀…`;
   - 891 numerals, 881 of them multi-digit, each written as one symbol (cst2k spells digits). Most
     are `dag_backref` indices (`%= 388`, `%^= 88`): build 5's generated equation lemmas are large
     terms that share subterms;
   - 38 distinct `mdata` payloads (1,269 occurrences) and 69 distinct string literals (86).

   Without O1, a cst2k view also leaves out 93% of D4's equation lemmas, which are term family on
   build 5 (§3B). The companion marker no longer waits for O1: a width-0 line break opens a companion
   when the tokenizer has no term entry (§2).
2. **Offsets per id once merges exist**, so tactic spans map onto a merged stream. `token_ranges`
   needs `[start, end)` per id; the base gives it per symbol.
3. **Universe names** (O4). The print family keeps `u_1`, `v` as written, and the term family names
   them `uᵢ`.
4. **The fit.** `cli2 fit-text` writes the merge views of a cst2k-base view's train streams (rows
   train-side in both splits; endpoint load; arm `none`), with the comment check in the sidecar.
   §3B measures it on build 5. The term family joins the fit text once O1 lands. The sidecar is where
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

1. **The tell bound under the default draw** (§3 and §3B, "The tells").
   - On 4A the default F passed `[S43d]`'s single-probe definition at 0.544, but not the combined
     logistic, at 0.577. On build 5 it fails both: 0.5565 and 0.5876.
   - F matched on constant density as well (`strata = "role_len_refs"`, a switch of the assembly)
     passes both: 0.534 and 0.504 on 4A, 0.5254 and 0.5212 on build 5. **Proposed as the default.**
   - The gate draft does not say which definition it gates.
2. **H, against what the model reads** (§3, §3B). Overflow is measured two ways: over whole slot
   streams, which is what assembly injects today, and within Lt/Lp. Drawing π only over the
   constants inside the collated geometry would make overflow a function of Lp. That is a model-side
   question.
   - On build 5, Phase B's equations make the whole streams long: overflow at H = 512 is 5.2%
     (1.7% on 4A), so D1's rule gives 1,024.
   - Within Lt/Lp, overflow is 0 from H = 384 up, so 512 holds there.
3. **Lp, and long slots.** Companions make slots long (§3B, lengths): on build 5, 67.3% of slots
   exceed Lp = 80 in base symbols (62% on 4A). The options are to cap companions (as constructors
   are capped at 8), to raise Lp, or to accept the truncation, which is counted.
4. **`mdata` payloads and string literals in term streams.** They are kept for identity, so a term
   stream can carry a JSON payload or a string as one symbol. The alternatives are to strip them
   (losing identity 1.0 on those terms) or to have cst2k tokenize them (O1).
5. **Universe names in the print family** (`u_1`, `v`). They stay as printed; canonical names are
   O4 / Phase B.
6. **The K policy.** K is the smallest bucket that holds BASE ∪ context, not a uniform draw (§2).
7. **Distractors and context per load, not stored** (§2). This was decided here; the design doc
   leaves it implicit.
8. **`⟨self⟩` is decoded as the target's last name component**, which resolves inside its own
   body. The oracle should confirm it on the recursive rows. No emitted row's proof names its own
   target, on 4A or on build 5 (`n_self_holes` 0).
9. **D4's population against what the view shows** (§3B, companions). The database asks Lean for the
   equations of the definitions the proof TERMS reference. The view shows the constants the proof
   TEXT names, so 16 simprocs and `Rat.div` are shown without equations, and
   `v5e.shown_definitions_with_equations_frac` is 0.9971, not 1.0. The 5 empty-match definitions
   account for the rest. Either the gate's population leaves out simprocs (and whatever Lean gives
   no lemma for), or the `eqns` stage also asks about the text's references.
10. **The 15 term-family targets whose print groups the header differently** (`target_header_unaligned`,
    §5). Accept the cut, or have the database record a DAG node per render span.
11. **`v5e.db_after_colon_frac` over which rows.** It is 1.0 over `ok` rows. Over `ok` and `refused`
    rows it is 0.999946, because the 10 rows refused `no_split` have no split by definition.
12. **A Prop-typed `def` (`rfl`, `HEq.rfl`, `Iff.eq`, …) has the role `definition`** (kind `def`),
    while its database role is `premise`. On build 5 that is a gold tell in arm `none` (§3B, the
    tells). The proposal is the role `theorem` for them; it needs a rebuild of the view.

## 7. What the training pipeline reads

The training data path (`corpus/v5e-pipe`, cut from this branch at `2f565a7`) consumes
`scmd/data/view/assemble2.py` and `decode2.py`.

**What changed since `2f565a7`.** Every change is additive, and every load is the same, bit for bit:
4,800 loads of build 5 (400 examples, two loads each, three arms, two strata) are identical before
and after, and they assemble 2-3 times faster (2.4-3.5 ms to 0.8-2.0 ms an example).
- `V5eAssembler.plan(i, *, seed, epoch, draw=None) -> PlanV5e`: steps 1-5 of a load (gold,
  distractors, the context, the slot order, K) as a frozen record: `slots`, `tiers`, `k` and the
  draw's counts.
- `V5eAssembler.k_of(i, *, seed, epoch, draw=None) -> int`: the plan's K, with no stream filled.
- `V5eAssembler.assemble(i, *, seed, epoch, draw=None, plan=None)`: given the plan from a bucketing
  pass, it does not run steps 1-5 again. It refuses another load's plan.
- The read streams (the target and every slot) are filled in one vectorised pass over a dense
  const-id table.
- `collate_v5e` marks every cut, per example: `target_cut`, `proof_cut` (B,), `premise_cut` (B, K)
  and `premise_full_len` (B, K), the slot's length before the cut. `truncated` still counts per
  batch.
- `decode2.decode_proof` goes through the tokenizer's own `decode(ids, filled)`. With cst2k,
  `name_slots(ids)` gives every name slot, the fillers of a fitted template (a merged token whose
  merge view holds `P`) included. Before this, a cst2k proof could not be decoded. Names exist only in
  this text, handed to the verifier.
- `Shard2.tokenizer()` returns cst2k for a shard cst2k built; it returned None before. The returned
  tokenizer is refused when its `tokenizer_id` is not the shard's. `splits2.restrict` and
  `cli2 splits --reuse` are new.

**One example per load:**
1. `shard = Shard2(view)`. The build-5 stand-in view is `/data/scmd/scratch/v5e/view/v5e-ml-b5`,
   and `splits.json` sits beside it.
2. `train = splits2.train_rows(json.load(splits.json), shard, ["file"])`. Add `"novel_premises"` for
   the rows that are train-side in both splits.
3. `ids, _ = core.load_arm(arm).resolve(by_name, uid)`. The lists are
   `config/views/cores/{none,lean_core,top100}.json`, built from build 5's train split: `lean_core`
   holds 171 constants (the model's placeholder is 256), `top100` holds 100. `by_name` maps a
   constant's name to its id and `uid` maps an id to its `decl_uid`, both from `shard.consts`.
4. Build the assembler:
   ```
   asm = V5eAssembler(shard, Arm(arm, tuple(ids)), vocab_size=man["tokenizer"]["vocab_size"],
                      self_id=man["tokenizer"]["self_id"], pool_rows=train, H=spec.index_pool,
                      k_max=spec.k_max, buckets=spec.k_buckets, c_max=spec.c_max, draw=spec.draw,
                      cutoff=spec.cutoff, strata="role_len")
   ```
   `man` is the shard's manifest and `spec` is `ViewSpec2.load(<the view's toml>)`. `pool_rows` must
   be the train rows, so that a test row's gold never weights a training draw.
5. `p = asm.plan(i, seed=run_seed, epoch=e)`, bucket by `p.k`, then `a = asm.assemble(i,
   seed=run_seed, epoch=e, plan=p)`. A load is a pure function of `(seed, epoch, i)`: distractors, the
   context, K, the slot order and π are all drawn per load.

**Batches.** Call `collate_v5e(batch, lt=, ly=, lp=, k=bucket, layout=asm.layout)` on each bucket. It
raises `BatchContractError` on any breach of the model's contract. `torch_collate_v5e` takes the
same arguments and returns tensors.

**The id space is the arm's** (`asm.layout`): `V`, `V_out = V + n_core`, the pointers, then
`index_base`, then `overflow_id`. So the model's `vocab_size`, `n_core`, `k_max` and `H` must match
the shard's manifest, the arm's list and the spec.

**What is not training data yet.**
- The stand-in view is measured, never trained on. Its V is the stand-in's base symbol count (5,416
  on build 5), not cst2k's 2,560. Its lengths are base symbols, about twice what cst2k's merges will
  give. At the pilot's geometry it cuts most slots (§3B, lengths).
- Training data needs cst2k at the `encode` stage: its O1 (the term family), then the fit on this
  view's fit text, then a rebuild with `Cst2k.load()` (spec `stage = "encode"`). The split must be
  `--reuse`d from the stand-in view, so that the fit text stays train-only.
- Without O1, a cst2k view serves the print family only, and so few of D4's companions: 93% of
  build 5's equation-lemma companions are term family (§3B).
- Decisions the spec leaves open (§6): the distractor strata (`role_len`, or `role_len_refs`, which
  passes the combined tell), H (512 or 1,024), and companions against Lp.
