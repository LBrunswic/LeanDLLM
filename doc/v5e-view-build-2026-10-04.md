# corpus v5e view: what is built and what it measures (2026-10-04)

**Branch** `corpus/v5e-view2` (worktree `~/LeanDLLM-v5e-view`), cut from `corpus/v5e` @ `d3fd612`.
`corpus/v5e` is merged in twice: @ `5394b32` (the v5e model) and @ `6c87da4` (cst2k's base stage). **Contract**
`doc/v5e-view-design-2026-10-04.md`, §5 as corrected on 2026-10-04 (the model's 11-row role table);
**plan** Phase 5 ("The example format", "Index tokens", "Code"); **gate keys** the `[S43e]` draft
(`~/LeanDLLM-v5e/doc/v5e-S43e-draft-2026-10-04.md`, not registered). The v5d builder (`build.py`,
`source.py`, `encode.py`, `decode.py`, `splits.py`, …) is untouched; v5e is new modules beside it.

**Status (2026-10-05, late).** The training view of build 5 is `v5e-ml-b5-cst2k-encode3`, view
`545a1e67…`, after the maintainer's rulings on the `[S43e]` rows (§3E), and every gated row passes.
Before it came `v5e-ml-b5-cst2k-encode2`, view `22d64a79…`, with cst2k FITTED (`tokenizer_id` `e0e67e4c…`, V = 2,560) after its O1 (the term
family), at the maintainer's geometry of 2026-10-05 (Lt 1,024, Ly 512, Lp 256, H 1,024). Its
`[S43e]` figures are §3D, and the report is `reports/S43e-M2-dataset.md`. The first training view, at
Lt 256 (`851facd3…`, §3C), was superseded the same day. Two development views of build 5 came before
them, at the `symbols` stage:
- the **stand-in**, which carried the term family before cst2k could (§3B; its figures were the
  `[S43e]` figures until 2026-10-05);
- **cst2k's base** before O1 (§3B, end), and after it (§3C), whose train streams are cst2k's fit text.

The same code was first measured on the **4A** release (`b0e240dc…`, §3). Those figures are kept
with their provenance.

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

- **Added 2026-10-05, for the training view (§3C):**
  - **H = 1,024, by D1's rule**, in the encode spec. The design's 512 was a placeholder "until set".
  - **Geometry refusals at the encode stage**: a target over Lt or a proof over Ly cuts the row
    (counted by family), because the training source refuses such a cut at collate.
  - **The D7 lists are rebuilt from the training view's own `file` train split.**
  - **`v5e.shown_definitions_with_equations_frac` takes the signed reading**: over the shown
    definitions that HAVE lemmas. Those Lean gives none are `v5e.shown_definitions_without_lemmas`.
  - **The gold oracle's 2,000 rows were drawn from the DATABASE** (seed 20261005) and committed
    before the training view was built. A row the view does not serve is reported by why.
  - **`deps_removed`** exists in the assembler for evaluation only (§3C).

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

## 3B. Measured on the Phase B release, build 5, with the stand-in (the `[S43e]` figures until 2026-10-05; superseded by §3C)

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

## 3C. The first training view: build 5 with cst2k fitted, at Lt 256 (superseded by §3D)

**Superseded the same day.** The maintainer's geometry rulings of 2026-10-05 (Lt 1,024, Ly 512, the
slot read at 256) moved the spec, and the view was rebuilt (§3D). Everything below is the Lt-256 view
`851facd3…` as measured. It is kept because it is the record of what that geometry cut, and because
§3D measures the same code and differs only in the geometry.

All figures are `[m]`: node1, 2026-10-05, on build 5 (`0b031c70…`). The two pipelines and their logs
are in `doc/v5e-view-build-2026-10-04/b5-encode/` (`base_pipeline.sh`, `final_pipeline.sh`,
`pipeline.log`). Lengths are in FITTED cst2k tokens.

**What changed to get here** (each its own commit, in order):
1. cst2k gained its term-family entry (O1, `scmd/tok/cst/term.py`). Boolean mdata annotations became
   words of their own class. The base was re-censused on build 5 with the term streams and the
   view's split: 1,908 rows, V = 2,560 (`doc/v5e-cst2k-adaptation-2026-10-04.md` §9).
2. The cst2k-base view of build 5 was rebuilt with the term family: view `c8275a07…`, 180,837 rows
   (print 144,641, term 36,196), 38 min 57 s. Its train streams at the endpoint load are the fit
   text: 15,879,042 lines, both families. The merges were fit on it: 652 merges, `tokenizer_id`
   `e0e67e4c…`, all six cst2k gates PASS (the note's §10).
3. The encode-stage spec (`config/views/v5e-mathlibonly-b5-cst2k-encode.toml`) adds two settings:
   - **H = 1,024 by D1's rule.** The base specs' 512 was the design's placeholder. On the stand-in
     view, examples overflowed at 0.052 with H = 512 and at 0 with H = 1,024.
   - **Geometry refusals on**, as the training source requires (pipeline note §8.1). A row whose
     target exceeds Lt = 256 or whose proof exceeds Ly = 384, in fitted tokens, is cut and counted.
     A slot over Lp is cut at collate and marked, never refused.
4. The encode-stage view: 1 h 08 min, 8.05 GiB RSS, 259 MiB on disk. Its split is the stand-in
   view's (`splits --reuse`). Its D7 lists were rebuilt from its own train split.

**The view.** `/data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode`:
- `view_id` **`851facd33641d7377625af00a67ce6994fd6f1601dbca0ee0cc4b1faa191bcc6`**;
- `tokenizer_id` **`e0e67e4c7047112ce8df5a546e83afadb7b5ab041bd1a90e9cd1e30f52315b5d`**;
- V = 2,560, `self_id` 8, H = 1,024, k_max 128, Lt / Ly / Lp = 256 / 384 / 80;
- companion markers `%eqn` = 1882 and `%ctor` = 1883, one row each.

**Article 7, rows, per family.** The counts close per family and in total (`identity: true`):

| outcome | print | term | total |
|---|---:|---:|---:|
| **emitted** | **143,311** | **24,905** | **168,216** |
| `status:not_written` | 40,739 | 26,598 | 67,337 |
| `target_over_lt` (geometry, encode stage) | 206 | 11,171 | 11,377 |
| `tokenizer:undeclared_word` | 2,570 | 624 | 3,194 |
| `proof_over_ly` (geometry, encode stage) | 1,124 | 120 | 1,244 |
| `tokenizer:noncanonical_local` | 783 | 156 | 939 |
| `status:refused` (the kernel-type check) | 498 | 314 | 812 |
| `tokenizer:unresolved_identifier` | 379 | 59 | 438 |
| `spelled_outside_reference` (NC-11) | 333 | 17 | 350 |
| `duplicate` | 69 | 30 | 99 |
| `tokenizer:unseen_token` | 41 | 8 | 49 |
| `gold_unencodable` | 23 | 9 | 32 |
| `tokenizer:literal_unsupported` | 8 | 17 | 25 |
| `tokenizer:local_overflow` | 0 | 18 | 18 |
| `target_header_unaligned` | 0 | 15 | 15 |
| `tokenizer:span_misaligned` | 13 | 0 | 13 |
| `tokenizer:unseen_local` | 2 | 0 | 2 |
| `w_over_k_max` | 1 | 0 | 1 |
| rows | 190,100 | 64,061 | 254,161 |

- Of the 186,012 `ok` rows, 168,216 are emitted (90.4%). The stand-in view emitted 185,547.
- **The largest cut is the term family's target length:** 11,171 term targets are longer than
  Lt = 256 fitted tokens (30.9% of the 36,196 that encode). After the cut, term targets are
  98 / 207 / 250 tokens (q50 / q90 / q99) and print targets 42 / 85 / 153.
- cst2k's own refusals (`tokenizer:*`) total 4,678 rows. `undeclared_word` (D6's floor) leads; the rest are named
  in the cst2k note §4 and §9.
- **Splits** (the stand-in view's, restricted to these rows): `file` holds out 8,711 test rows and
  `novel_premises` 8,308. **Trainable `n_examples`: 159,505 over `file`, and 152,256 train-side in
  both splits** (`data.n_examples` for `split = ["file", "novel_premises"]`).
- **D7 lists**, rebuilt from this view's `file` train split (`config/views/cores/`): `lean_core`
  holds **156** constants (the 4A list held 171; the model's placeholder is 256) and `top100` holds
  100. All resolve by name and `decl_uid`.

**The universe and companions.**
- 141,233 slots: print 0.821, term 0.179. Targets are print 0.852, term 0.148.
- 24,537 slots have the role `definition`. 23,176 of them carry equations, and 3,401 of 3,410
  inductives carry constructors (75 constructors cut past 8).
- 28 companions do not encode. 21 definitions that HAVE lemmas carry none, because their only lemma
  does not encode:
  - 13 term statements bind more than 64 `x`s (`local_overflow`, Q11's cap), e.g.
    `DFinsupp.sigmaCurry.eq_1` and `WriterT.monad.eq_1`;
  - 5 carry a string literal (`%str`): `eqComm`, `iffComm`, `norm_det`, `Matrix.cons_val`,
    `ExistsAndEq.existsAndEq`;
  - 2 carry a `_patWithRef` mdata payload, which spells syntax idents (`Ordinal.veblenWith`,
    `SSet.stdSimplex.nonDegenerateEquiv'`);
  - 1 carries an annotation under the word floor (`Nat.maxPowDvdDiv.go`).

**Lengths in fitted tokens, and Lp** (`b5-encode/shape.json`; q50 / q90 / q99 / max):

| stream | q50 / q90 / q99 / max | over its bound |
|---|---|---:|
| targets | 46 / 110 / 224 / 256 | 0 over Lt (the build refuses longer ones) |
| proofs | 13 / 73 / 247 / 384 | 0 over Ly (likewise) |
| universe slots, handle and own view only | 43 / 116 / 489 / 4,890 | **18.5%** over Lp = 80 (print 10.3%, term 56.4%) |
| universe slots with companions | 53 / 231 / 949 / 10,327 | **30.8%** over Lp (print 23.7%, term 63.5%); 14.8% over 2·Lp |
| slots as assembled (2,048 train rows, epoch 5) | arm `none` 45 / 202 / 557 / 5,381 | **27.1%** over Lp; `lean_core` 33.3%, `top100` 30.2% |

- Before the merges, the pipeline's cst2k-base smoke view cut 9.7% of its slots at Lp. That view was
  print family only and served nearly no companions. After the merges and with both families, 27-33%
  of assembled slots are cut. The cut falls on the term family's own views and on the companions
  that follow a slot's own view.
- Every cut is marked per example (`premise_cut`) and counted (`truncated`). In every arm all batches
  pass `check_v5e_batch` at the pilot geometry (67 / 67 / 66 batches of 32).

**K and the index tokens** (the audit's 20,000 assembled rows, epoch 0, seed 0):
- **K mix, arm `none`:** 16: 112; 32: 3,203; 64: 12,007; 128: 4,678 (0.6% / 16.0% / 60.0% / 23.4%).
  `lean_core`: 11 / 2,580 / 14,366 / 3,043. `top100`: 0 / 789 / 14,512 / 4,699.
- Per example (q50 / q90 / q99 / max), arm `none`: slots 50 / 75 / 110 / 128, gold 2 / 8 / 23 / 65,
  distractors 8 / 8 / 23 / 63, context 39 / 64 / 64 / 64. 400 context rows were cut past 128 (D8).
- **Index overflow:** 0 examples at H = 1,024 in every arm. Over whole streams the shares by H are
  0.487 / 0.169 / 0.144 / **0.0288** / 0 at 256 / 384 / 400 / **512** / 1,024. Within Lt/Lp they are
  0.222 / 0.008 / 0.005 / 0 / 0. Distinct constants per example are 252 / 429 / 579 / 913 over whole
  streams and 191 / 298 / 376 / 507 within Lt/Lp.

### The `[S43e]` keys on the Lt-256 view

The audit (`cli2 audit --rows 20000`, 4 min 09 s), the probes (`cli2 probes`, 4 min 01 s), the
kernel-mode oracle (`cli2 oracle`) and cst2k's certification. The emitter is `make s43e-measure`
(`scmd/report/s43e.py`), and the report is `make report-S43e`.

`make s43e-measure` emits 36 of the 37 required keys. **Four rows FAIL, and `v5e.definitional_share`
is not emitted**, so the stage is **RED** (the report's own status is in §3C, "The report").

| key | measured | gate | verdict | note |
|---|---|---|---|---|
| `v5e.database_id` | `0b031c70…` | the pinned release | PASS | build 5 |
| `v5e.db_verify_ok` | true | true | PASS | `VALIDATE.json` |
| `v5e.db_row_check_kernel` | true | true | PASS | |
| `v5e.db_after_colon_frac` | **0.999946** | 1.0 | **FAIL** | over `ok` and `refused` text rows; the 10 refused `no_split` have none by definition. Over `ok` rows, 1.0 (§6, 11) |
| `v5e.db_referenced_definitions_with_equations_frac` | 0.999039 | ≥ 0.99 | PASS | 30 of 31,205 missing |
| `v5e.db_structures_rederived` | true | true | PASS | |
| `v5e.target_identity_frac` | **1.0** (168,216) | 1.0 | PASS | print byte for byte; term parsed back to `dag/alpha.b16` through `decode_term` |
| `v5e.slot_identity_frac` | **1.0** (141,233 slots, 169,419 segments: print 120,403, term 49,016) | 1.0 | PASS | companions included |
| `v5e.write_set_in_base_frac.none` / `.lean_core` / `.top100` | **1.0 / 1.0 / 1.0** | 1.0 | PASS | 20,000 assembled rows per arm; 1.0 also with W re-derived from the database (9,080 rows, 351 modules), and statically on every row |
| `v5e.cutoff_proof_independent` | true (0 of 20,000 differ) | true | PASS | |
| `v5e.spelled_names` | 0 | 0 | PASS | every print segment of the universe and the sampled rows' targets and proofs |
| `v5e.reference_violations` | 0 | 0 | PASS | 9,080 rows; every decoded proof is the database's text with the holes written as written |
| `v5e.anon_on_shown_constant` | 0 | 0 | PASS | all three arms |
| `v5e.gold_oracle_whole_view_frac` | **0.999449** (1,815 of 1,816) | 1.0 | **FAIL** | kernel mode; one decoded proof writes `intro _root_.rfl` (below) |
| `v5e.view_comment_rows` | 0 | 0 | PASS | |
| `v5e.unk_rows` | 0 | 0 | PASS | |
| `v5e.shown_definitions_with_equations_frac` | **0.999862** (362,989 of 363,039 shown slots) | 1.0 | **FAIL** | the signed reading; 21 definitions whose only lemma does not encode (§3C, companions) |
| `v5e.index_overflow_frac` | 0.0 | ≤ 0.001 | PASS | H = 1,024 by D1's rule (0.0288 at 512) |
| `v5e.surface_probe_auc_folded_max` | **0.5587** (`n_reference_tokens`) | ≤ 0.55 | **FAIL** | default draw F, role × length; combined 0.5871 (below) |
| `v5e.alpha_dups_within_train` | 0 | 0 | PASS | |
| `v5e.cross_split_alpha_twins` | 0 | 0 | PASS | |
| `v5e.novel_premises_auc_deviation` | 0.009282 | ≤ 0.05 | PASS | |
| `v5e.cst2k_round_trip_frac` | 1.0 | 1.0 | PASS | cst2k note §10 |
| `v5e.cst2k_unk` | 0 | 0 | PASS | |
| `v5e.cst2k_spelled_constants` | 0 | 0 | PASS | |
| `v5e.cst2k_span_alignment_frac` | 0.997988 | ≥ 0.995 | PASS | |
| `v5e.cst2k_pure_parity` | true | true | PASS | |
| `v5e.cst2k_fit_text_certified` | true | true | PASS | |
| `v5e.family_shares` | targets 0.852 / 0.148; slots 0.821 / 0.179 | report | — | |
| `v5e.out_of_context_indices` | 202 / 353 / 491 / 797 | report | — | q50 / q90 / q99 / max |
| `v5e.context_rows_by_role` | definition 320,756; class 235,845; structure/inductive 211,200; constructor 7,757; theorem 4,074; other 388; axiom/opaque 7 | report | — | arm `none` |
| `v5e.definitional_share` | **not emitted** | report | — | needs the database's per-row opaque needs (4C, `OPAQUE.jsonl`), which build 5 lacks |
| `v5e.retrieval_hard_tier_tell` | 0.6671 | report | — | combined; largest single 0.5810 |
| `v5e.shown_definitions_without_lemmas` | 596 constants (5,710 shown slots) | report | — | 16 in D4's population (simprocs, `Rat.div`, the empty-match definitions); the rest `rfl`, `_auto` constants, matchers |
| `v5e.H` | 1,024 | report | — | D1's rule |
| `v5e.V` | 2,560 | report | — | base 1,908, 652 merges |

**The four failures, their causes, and the fix each would need** (the gate is not moved):
1. `db_after_colon_frac` is a reading question, not a defect. The fix is a ruling on the
   population: the rows a view can serve (`ok`), which gives 1.0.
2. `gold_oracle_whole_view_frac`: one row. `NumberField.Embeddings.pow_eq_one_of_norm_eq_one`
   writes `intro rfl`. The database records `rfl` there as a denoting reference (a `fun` binder that
   resolves to a `[match_pattern]` constant is a pattern). `decode2` writes a pointer outside field
   position as `_root_.rfl`, and Lean then elaborates `intro _root_.rfl` differently (`simp` made no
   progress later). The fix: write a name bare where it resolves to itself in the declaration's
   scope, or as the source wrote it in a binder pattern.
3. `shown_definitions_with_equations_frac`: 21 definitions with lemmas carry none, because the lemma
   does not encode. 13 exceed Q11's binder cap in the term family; 5 hold a string literal, 2 a
   `_patWithRef` payload, 1 an annotation under the floor. The fixes: number term binders per scope
   (§6, 13); for literals, a ruling.
4. `surface_probe_auc_folded_max`: the tells sit at 0.55-0.56 under every F stratification measured
   (below). The fixes are maintainer decisions (§6, questions 1 and 12): Prop-typed `def`s as
   theorems, and density strata on coarser length buckets.

### The tells on the Lt-256 view

Arm `none`, epoch 99, seed 0, a seeded 20,000 of the `file` split's train rows: 74,434 gold slots
against 173,373 distractors (the retrieval-hard tier: a seeded 5,000). Each figure is the
within-example AUC, folded `max(a, 1 − a)` [m]:

| draw | bank_regex | slot_len | n_reference_tokens | n_shown_relations | carries_equations | n_companions | rest_begins_colon | family | role | largest single | combined |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **F, role × length (the default)** | 0.501 | 0.554 | **0.559** | 0.540 | 0.556 | 0.556 | 0.546 | 0.504 | 0.500 | **0.5587** | 0.5871 |
| F, + family | 0.504 | 0.553 | 0.556 | 0.539 | 0.557 | 0.556 | 0.547 | 0.500 | 0.500 | 0.5566 | 0.5863 |
| F, + constant density (`role_len_refs`) | 0.510 | 0.557 | 0.546 | 0.526 | 0.543 | 0.543 | 0.535 | 0.503 | 0.500 | 0.5574 | 0.5703 |
| U (uniform) | 0.515 | 0.572 | 0.629 | 0.560 | 0.554 | 0.554 | 0.546 | 0.505 | 0.500 | 0.6290 | 0.6540 |
| H_match (retrieval-hard, reported) | 0.537 | 0.563 | 0.581 | 0.566 | 0.559 | 0.558 | 0.563 | 0.518 | 0.500 | 0.5810 | 0.6671 |

- **The default draw misses the bound: 0.5587 against ≤ 0.55.** Three tells sit near 0.55:
  - `n_reference_tokens`: gold slots name fewer constants per token than the popularity-matched
    distractors of their role and length, as on the stand-in views;
  - `carries_equations` and `n_companions`: `rfl` and the other Prop-typed `def`s have the role
    `definition` but no lemmas, and they are the gold slots proofs write most (§6, question 12);
  - `slot_len`: lengths are now fitted tokens, and the term family's slots are long.
- **On this view the density strata no longer pass.** On the stand-in view they gave 0.5254. Here
  they give 0.5574, with `slot_len` now the largest: 19,172 nearest-bucket fallbacks, because the
  density refinement leaves strata too thin in fitted-token lengths.
- The retrieval-hard tier's tell is 0.6671 combined (largest single probe 0.5810), report-only.

### The gold oracle (kernel mode)

`cli2 oracle` (`scmd/data/view/oracle2.py`, 19 min 04 s wall, 4,514 CPU-s in the workers' slice):
- **The sample.** 2,000 `ok` rows of the DATABASE, drawn by a keyed hash (seed 20261005) and
  committed before the training view existed (`tests/fixtures/v5e_gold_oracle_sample.json`, 1,474
  modules). 1,816 are view rows; 184 are not, cut by the view's own counted refusals, mostly
  `target_over_lt`.
- **The path.** Each view row is assembled (arm `none`, load 0) and its proof decoded by `decode2`
  through the fitted tokenizer: 7,490 names written, from pointers, core tokens and `⟨self⟩`. It is
  then checked by scmd-bench's rowcheck in KERNEL mode, through `scmd.lean.v5e_verify` (cherry-picked
  from corpus/v5e-eval): the stored type injected, exact or alpha only, the text guard and the axiom
  audit.
- **The pins.** scmd-bench `1ca1aef`, `corpora/v5e-mathlibonly.toml` (sha256 `bc74b25f…`),
  workspace `/data/scmd/lean/library-v4.33.1/flt` at v4.33.1, Mathlib `db584cd6`.
- 212 decoded texts are byte-identical to the database's. The rest write a name differently: a
  pointer is written fully qualified, `_root_.`, outside field position.

**Result: 1,815 of 1,816 accepted, 0.999449.** The one rejection is the `intro _root_.rfl` row
(the table above, failure 2).

**The first run found a verifier bug.** It accepted 1,780 and rejected 36. In 35 of the 36, Lean
rejected the AUDIT's own text: `let some n := …` in a module that opens `Finsupp`, `WithTop`, `Part`
or `OnePoint` is an ambiguous pattern. The audit now writes `.some n` (`7b64239`), and the real
oracle re-checks it on `Polynomial.C_1`. The first run's outputs are kept as
`oracle-run1.*` in `/data/scmd/scratch/v5e/view/logs/b5-o1/`. The bug is the evaluation branch's
too: there it would reject correct model proofs in those modules.

### `deps_removed`, for evaluation

`V5eAssembler(..., ablation="deps_removed", acknowledged=True, strict=False)` builds `[S43f]`'s
report-only control (`eval.s43f_deps_removed_ratio.<arm>`):
- **What it does.** It deletes the gold write set from BASE and keeps the slot count. Each gold slot
  is replaced by a distractor from the same pool, draw and stratum (matched to that gold slot), on
  an RNG stream of its own, so the load's other distractors and its context draw do not move. A
  removed gold constant the context would deal back is kept out, and counted.
- **It cannot reach training.**
  - It needs the acknowledgement, as v5d's `DepsRemoved` did.
  - It needs `strict=False`; the training source assembles with `strict=True` (Article 14
    enforced), and so cannot build it.
  - `collate_v5e` refuses an ablated example unless `allow_ablation="deps_removed"` names it.
- **The proof.** The ablated example's gold proof points at slots that no longer exist. Collate
  therefore serves no proof for it (all pad, mask off), and the control scores the model's own
  draws.
- Each guard has a negative control (`tests/unit/test_view_deps_removed2.py`, sabotaged copies).

## 3D. The training view at the 2026-10-05 geometry, before the rulings (superseded by §3E)

**Why it was rebuilt.** The maintainer ruled the pilot's geometry on 2026-10-05; the coordinator
relayed the rulings from corpus/v5e-train (`doc/v5e-review-2026-10-05.md` §5-§9 there):
- Lt is capped at 1,024 and Ly at 512, both refused at build;
- a slot is read up to 256 tokens (Lp = 256), its own view first and its companions after; training
  counts the cut;
- proofs get an explicit `<eos>`, so the spec's new `proof_eos` refuses a proof that would not leave
  it a position.
The training side's contract check (`scmd.train.v5e.contract`) compares `lt`, `ly`, `lp`, `k_max`
and `index_pool` with the model tier and refuses a mismatch. Nothing else changed: the same code,
tokenizer, split and D7 recipe as §3C. The method and the causes of each failing row are as there.

All figures are `[m]`: node1, 2026-10-05 (`rebuild_pipeline.sh`; logs and outputs in
`doc/v5e-view-build-2026-10-04/b5-encode/rebuild/`).

**The view.** `/data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2` (1 h 17 min, 8.2 GiB RSS,
306 MiB on disk):
- `view_id` **`22d64a796c9ae7984700ad602bb4a81e6883430899a726cb3685739cb1aa4333`**;
- `tokenizer_id` **`e0e67e4c7047112ce8df5a546e83afadb7b5ab041bd1a90e9cd1e30f52315b5d`**, V = 2,560;
- the manifest's `view.spec.geometry`: **`lt` 1024, `ly` 512, `lp` 256, `k_max` 128, `k_buckets`
  [16, 32, 64, 128], `index_pool` 1024, `refuse` true, `proof_eos` true**.
- **Segment table:** every one of the 150,627 universe entries has one, and its first segment is the
  slot's own view (handle + own view), as `Shard2.segments(c)[0]`. **0 fallbacks.**

**Article 7, rows, per family** (`identity: true`):

| outcome | print | term | total |
|---|---:|---:|---:|
| **emitted** | **144,046** | **34,666** | **178,712** |
| `status:not_written` | 40,739 | 26,598 | 67,337 |
| `tokenizer:undeclared_word` | 2,570 | 624 | 3,194 |
| `target_over_lt` (Lt 1,024) | 0 | 1,350 | 1,350 |
| `tokenizer:noncanonical_local` | 783 | 156 | 939 |
| `status:refused` (the kernel-type check) | 498 | 314 | 812 |
| `proof_over_ly` (Ly 512, with its `<eos>`) | 595 | 180 | 775 |
| `tokenizer:unresolved_identifier` | 379 | 59 | 438 |
| `spelled_outside_reference` (NC-11) | 333 | 17 | 350 |
| `duplicate` | 69 | 30 | 99 |
| `tokenizer:unseen_token` | 41 | 8 | 49 |
| `gold_unencodable` | 23 | 9 | 32 |
| `tokenizer:literal_unsupported` | 8 | 17 | 25 |
| `tokenizer:local_overflow` | 0 | 18 | 18 |
| `target_header_unaligned` | 0 | 15 | 15 |
| `tokenizer:span_misaligned` | 13 | 0 | 13 |
| `tokenizer:unseen_local` | 2 | 0 | 2 |
| `w_over_k_max` | 1 | 0 | 1 |
| rows | 190,100 | 64,061 | 254,161 |

- 178,712 of the 186,012 `ok` rows (96.1%) are emitted, against 168,216 at Lt 256. The term
  family's length cut falls from 11,171 to 1,350 rows: 96.3% of the 36,196 encodable term rows are
  kept.
- **Trainable `n_examples`:** 169,404 over `file` (9,308 test), 169,617 over `novel_premises`
  (9,095 test), and **161,458 train-side in both** (`split = ["file", "novel_premises"]`).
- **D7 lists**, rebuilt from this view's `file` train split: `lean_core` **164**, `top100` 100,
  `none` 0.

**Lengths in fitted tokens** (q50 / q90 / q99 / max; `b5-encode/rebuild/shape.json`):
- targets 48 / 152 / 674 / 1,024 (print 42 / 86 / 159 / 586, term 139 / 511 / 923 / 1,024);
- proofs 13 / 77 / 288 / 511 (none over Ly with its `<eos>`);
- **slots against the 256 cap:**
  - own view with its handle: 44 / 135 / 668 / 4,890, of which **4.7%** are over 256 (print 0.1%,
    term 22.7%);
  - with companions: 54 / 277 / 1,068 / 10,327, of which **10.8%** are over 256 (print 6.2%, term
    28.8%) and 4.5% over 512;
  - as assembled (2,048 train rows, epoch 5): 7.1% / 8.8% / 8.0% over 256 in the three arms.
- The shard cuts no slot: each stream holds its full own view and every companion that encodes.
  `collate_v5e` cuts at `lp` and marks each cut (`premise_cut`), and training does its own packing.

**K, H and the index tokens** (the audit's 20,000 rows, arm `none`):
- K mix 16: 117, 32: 3,174, 64: 11,486, 128: 5,223 (0.6 / 15.9 / 57.4 / 26.1%). `lean_core`:
  11 / 2,601 / 13,792 / 3,596. `top100`: 3 / 747 / 13,896 / 5,354.
- **Index overflow at H = 1,024: 0** in every arm. The shares by H over whole streams are
  0.509 / 0.203 / 0.174 / 0.045 / 0 at 256 / 384 / 400 / 512 / 1,024; within Lt/Lp (1,024 / 256)
  they are 0.472 / 0.144 / 0.115 / 0.012 / 0. **D1's rule gives H = 1,024** at the new geometry,
  over whole streams and within it.
- Distinct constants per example: 260 / 451 / 620 / 905 over whole streams, 248 / 410 / 520 / 726
  within Lt/Lp.
- Per example: slots 51 / 76 / 116 / 128, gold 2 / 9 / 26 / 67, distractors 8 / 9 / 26 / 64,
  context 40 / 64 / 64 / 64; 1,444 context rows were cut past 128 (D8).
- The id layout per arm (`none` / `lean_core` / `top100`): V_out 2,560 / 2,724 / 2,660;
  index_base 2,688 / 2,852 / 2,788; overflow_id = index_base + 1,024. All 66 batches per arm pass
  `check_v5e_batch` at Lt 1,024, Ly 512, Lp 256.

### The `[S43e]` keys on the training view

`make s43e-measure` (`V5E_VIEW` = the rebuilt view) emits 36 of the 37 required keys. **Four rows
FAIL**, the same four as on the Lt-256 view, **and `v5e.definitional_share` is not emitted**. Each
failure is recorded with its cause and fix in `reports/gaps/S43e.json` (GAP-M2-039..043).

| key | measured | gate | verdict |
|---|---|---|---|
| `v5e.database_id` | `0b031c70…` | the pinned release | PASS |
| `v5e.db_verify_ok` / `v5e.db_row_check_kernel` / `v5e.db_structures_rederived` | true / true / true | true | PASS |
| `v5e.db_after_colon_frac` | **0.999946** | 1.0 | **FAIL** (GAP-M2-039: the 10 rows refused `no_split`) |
| `v5e.db_referenced_definitions_with_equations_frac` | 0.999039 | ≥ 0.99 | PASS |
| `v5e.target_identity_frac` | **1.0** (178,712) | 1.0 | PASS |
| `v5e.slot_identity_frac` | **1.0** (150,627 slots, 180,129 segments: print 124,415, term 55,714) | 1.0 | PASS |
| `v5e.write_set_in_base_frac.none` / `.lean_core` / `.top100` | **1.0 / 1.0 / 1.0** | 1.0 | PASS (also with W from the database: 9,022 rows, 359 modules) |
| `v5e.cutoff_proof_independent` | true | true | PASS |
| `v5e.spelled_names` / `v5e.reference_violations` / `v5e.anon_on_shown_constant` | 0 / 0 / 0 | 0 | PASS |
| `v5e.gold_oracle_whole_view_frac` | **0.999482** (1,929 of 1,930) | 1.0 | **FAIL** (GAP-M2-040: `intro _root_.rfl`) |
| `v5e.view_comment_rows` / `v5e.unk_rows` | 0 / 0 | 0 | PASS |
| `v5e.shown_definitions_with_equations_frac` | **0.999839** (372,330 of 372,390) | 1.0 | **FAIL** (GAP-M2-041: 24 definitions; 16 over the binder cap, 5 string literals, 2 `_patWithRef`, 1 under the floor) |
| `v5e.index_overflow_frac` | 0.0 | ≤ 0.001 | PASS (H 1,024) |
| `v5e.surface_probe_auc_folded_max` | **0.5609** | ≤ 0.55 | **FAIL** (GAP-M2-042) |
| `v5e.alpha_dups_within_train` / `v5e.cross_split_alpha_twins` | 0 / 0 | 0 | PASS |
| `v5e.novel_premises_auc_deviation` | 0.009282 | ≤ 0.05 | PASS |
| the six `v5e.cst2k_*` rows | 1.0, 0, 0, 0.997988, true, true | as signed | PASS (cst2k note §10) |
| `v5e.family_shares` | targets 0.806 / 0.194; slots 0.796 / 0.204 | report | — |
| `v5e.out_of_context_indices` | 208 / 374 / 531 / 792 | report | — |
| `v5e.context_rows_by_role` | definition 328,122; class 239,962; structure/inductive 214,924; constructor 8,228; theorem 4,962; other 376; axiom/opaque 11 | report | — |
| `v5e.definitional_share` | **not emitted** | report | — (GAP-M2-043: needs 4C) |
| `v5e.retrieval_hard_tier_tell` | 0.6633 | report | — |
| `v5e.shown_definitions_without_lemmas` | 901 constants (18 in D4's population: simprocs, `Rat.div`, `PEmpty.elim`, `Vector3.nil`) | report | — |
| `v5e.H` / `v5e.V` | 1,024 / 2,560 | report | — |

### The tells

The default draw gives **0.5609** (`n_reference_tokens`) and 0.5896 combined, on 78,216 gold slots
against 176,066 distractors. By probe: `bank_regex` 0.503, `slot_len` 0.556, `n_reference_tokens`
0.561, `n_shown_relations` 0.542, `carries_equations` 0.557, `n_companions` 0.557,
`rest_begins_colon` 0.547, `family` 0.504, `role` 0.500. The density strata give 0.5613
(`slot_len`, 19,768 fallbacks) and 0.5732 combined. U gives 0.6304 and the retrieval-hard tier
0.6633 combined. The picture is §3C's, and so are the causes.

### The gold oracle

The same pinned 2,000 rows (`tests/fixtures/v5e_gold_oracle_sample.json`), the same path and pins as
§3C (kernel mode, scmd-bench `1ca1aef`, the audit fixed at `7b64239`). 21 min 44 s wall, 4,508
CPU-s. Of the 2,000 pinned rows, 1,930 are view rows (70 are cut by the view's own counted
refusals); 8,392 names were written, and 222 texts are byte-identical to the database's.

**1,929 of 1,930 accepted: 0.999482.** The one rejection is the same row as at Lt 256,
`NumberField.Embeddings.pow_eq_one_of_norm_eq_one` (`intro _root_.rfl`, GAP-M2-040).

## 3E. The training view after the rulings of 2026-10-05 (the `[S43e]` figures)

**What changed** from §3D, each by a ruling the coordinator relayed, and the amendment applied in
`a25ce6e`. The tokenizer did not change: `tokenizer_id` `e0e67e4c…`, V 2,560, no new base row and no
refit (fit weighting ruled B).
- **Equations (ruled A).** Term-family binders are numbered per scope (`scmd.tok.cst.term.fold_binders`,
  `37acebd`). A binder past the 64-row cap takes the smallest index free in its scope, and references
  and shadow counts are recomputed. 45 streams were folded, and no stream is refused `local_overflow`
  any more. `shown_definitions_with_equations_frac` reads over definitions whose lemmas are
  encodable. The rest are `v5e.shown_definitions_unencodable_lemmas`, report-only.
- **Bare names** (`decode2.bare_resolver`, `d81bf3a`). A pointer is written `N`, not `_root_.N`,
  where no namespace active for the declaration holds `ns.N`. `intro _root_.rfl` was a fresh binder
  pattern.
- **`db_after_colon_frac`** reads over the served (`ok`) rows.
- **The tell bound** is 0.60, ruled B, post-hoc. Nothing in the view changed for it.
- **`v5e.definitional_share`** comes from 4C's per-row needs:
  `/data/scmd/scratch/v5e/ml/opaque-b5/OPAQUE.jsonl`, sha256 `499d1807…`, release `0b031c70`.

All figures are `[m]`: node1, 2026-10-05 (`rebuild3_pipeline.sh`; evidence in
`doc/v5e-view-build-2026-10-04/b5-encode/rebuild3/`).

**The view.** `/data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3` (1 h 40 min, 7.8 GiB RSS):
- `view_id` **`545a1e673ea1b6fbf3cba6a522b9341627db8cf2fd2f6f44d4f4c518377b38b3`**;
- `tokenizer_id` `e0e67e4c7047112ce8df5a546e83afadb7b5ab041bd1a90e9cd1e30f52315b5d` (unchanged);
- the manifest's geometry: lt 1024, ly 512, lp 256, k_max 128, k_buckets [16, 32, 64, 128],
  index_pool 1024, refuse true, proof_eos true;
- the segment table is present for all 150,644 universe entries, each starting with the slot's own
  view: **0 fallbacks**.

**Article 7 per family** (`identity: true`):

| outcome | print | term | total |
|---|---:|---:|---:|
| **emitted** | **144,049** | **34,668** | **178,717** |
| `status:not_written` | 40,739 | 26,598 | 67,337 |
| `tokenizer:undeclared_word` | 2,570 | 624 | 3,194 |
| `target_over_lt` | 0 | 1,369 | 1,369 |
| `tokenizer:noncanonical_local` | 783 | 156 | 939 |
| `status:refused` | 498 | 314 | 812 |
| `proof_over_ly` | 595 | 181 | 776 |
| `tokenizer:unresolved_identifier` | 379 | 59 | 438 |
| `spelled_outside_reference` | 333 | 17 | 350 |
| `duplicate` | 69 | 30 | 99 |
| `tokenizer:unseen_token` | 41 | 8 | 49 |
| `gold_unencodable` | 20 | 5 | 25 |
| `tokenizer:literal_unsupported` | 8 | 17 | 25 |
| `target_header_unaligned` | 0 | 15 | 15 |
| `tokenizer:span_misaligned` | 13 | 0 | 13 |
| `tokenizer:unseen_local` | 2 | 0 | 2 |
| `w_over_k_max` | 1 | 0 | 1 |

- `tokenizer:local_overflow` is gone: it was 18 rows in §3D.
- 19 more term targets now encode, but are over Lt.
- **Trainable `n_examples`:** 161,461 train-side in both splits, 169,408 over `file`, 169,621 over
  `novel_premises`.
- **D7 lists** (`config/views/cores/`, from this view's `file` train split): `lean_core` 164,
  `top100` 100.
- **Shape:**
  - 4.7% of own views and 10.8% of slots with companions exceed 256 tokens. The shard cuts none.
  - Targets and proofs are within Lt and Ly; the longest proof is 511 tokens.
  - Index overflow at H 1,024 is 0 (0.046 at 512).
  - K mix in arm `none`: 127 / 3,248 / 11,302 / 5,323.
  - All batches pass the model's contract in every arm.

### The `[S43e]` keys: every gated row passes

| key | measured | gate |
|---|---|---|
| `v5e.database_id`, `db_verify_ok`, `db_row_check_kernel`, `db_structures_rederived` | `0b031c70…`, true, true, true | as signed |
| `v5e.db_after_colon_frac` | **1.0** (186,012 of 186,012 served rows; 0.999946 over ok + refused) | 1.0 |
| `v5e.db_referenced_definitions_with_equations_frac` | 0.999039 | ≥ 0.99 |
| `v5e.target_identity_frac` / `v5e.slot_identity_frac` | 1.0 (178,717) / 1.0 (150,644 slots, 180,173 segments) | 1.0 |
| `v5e.write_set_in_base_frac.none` / `.lean_core` / `.top100` | 1.0 / 1.0 / 1.0 | 1.0 |
| `v5e.cutoff_proof_independent` | true | true |
| `v5e.spelled_names` / `reference_violations` / `anon_on_shown_constant` | 0 / 0 / 0 | 0 |
| `v5e.gold_oracle_whole_view_frac` | **1.0** (1,930 of 1,930 pinned view rows, kernel mode; 804 decoded texts byte-identical to the database's) | 1.0 |
| `v5e.view_comment_rows` / `v5e.unk_rows` | 0 / 0 | 0 |
| `v5e.shown_definitions_with_equations_frac` | **1.0** (373,028 of 373,028 shown slots whose lemmas are encodable) | 1.0 |
| `v5e.index_overflow_frac` | 0.0 | ≤ 0.001 |
| `v5e.surface_probe_auc_folded_max` | **0.5602** (`n_reference_tokens`; combined 0.5949) | ≤ 0.60 (amended) |
| `v5e.alpha_dups_within_train` / `cross_split_alpha_twins` | 0 / 0 | 0 |
| `v5e.novel_premises_auc_deviation` | 0.009282 | ≤ 0.05 |
| the six `v5e.cst2k_*` | 1.0, 0, 0, 0.997988, true, true | as signed |
| `v5e.shown_definitions_unencodable_lemmas` | 5 constants (40 shown slots), all `literal_unsupported`: `eqComm`, `ExistsAndEq.existsAndEq`, `Matrix.cons_val` (a `%str`), `Ordinal.veblenWith`, `SSet.stdSimplex.nonDegenerateEquiv'` (a `_patWithRef` payload) | report |
| `v5e.definitional_share` | **0.628944** of 178,717 rows need a body (print 0.622427, term 0.656023) | report |
| `v5e.shown_definitions_without_lemmas` | 887 (19 in D4's population) | report |
| `v5e.family_shares`, `out_of_context_indices`, `context_rows_by_role`, `retrieval_hard_tier_tell`, `H`, `V` | targets 0.806 / 0.194; 208 / 376 / 527 / 820; …; 0.6629; 1,024; 2,560 | report |

GAP-M2-039..043 are closed in `reports/gaps/S43e.json`, each with what closed it.

**The oracle.** The same pinned 2,000 rows, 1,930 of them view rows. 32 min 10 s, 6,685 CPU-s in the
workers' slice. 8,392 names were written.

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

**What cst2k owed the view, and where each stands (2026-10-05):**
1. **A term-family entry (O1): done.** `Cst2k.symbolise_term` / `decode_term` / `term_text`
   (`scmd/tok/cst/term.py`). The view calls it as it called the stand-in's. A cst2k view serves both
   families, and its companions are opened by the `%eqn`/`%ctor` rows (§3C).
2. **Offsets per id once merges exist: done.** `Cst2k.id_offsets`: a merged token covers its symbols,
   and a template's names belong to it. The encode view maps 226,703 tactic spans with 0 unmapped.
3. **Universe names (O4): open.** The print family keeps `u_1`, `v` as written, and the term family
   writes `uᵢ`. Both are words of one class at the floor, so no row is lost to it.
4. **The fit: done.** It ran on the O1 base view's fit text, both families. The committed artifact is
   fitted, `e0e67e4c…`, V = 2,560 (cst2k note §10).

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

Updated 2026-10-05 for the training view (§3C). Where a question was answered or changed, the old
reading is kept in a sentence.

1. **The tell bound under the default draw** (§3C and §3D, "The tells"). On the training view the
   default F gives **0.5609** (single probe) and 0.5896 (combined), against ≤ 0.55 (0.5587 and
   0.5871 at Lt 256). The density strata, which
   passed on the stand-in view (0.5254), give 0.5574 here. Their strata are too thin in fitted-token
   lengths: 19,172 nearest-bucket fallbacks. Two causes can be removed at their source:
   - `rfl` and the other Prop-typed `def`s are shown as definitions without lemmas (question 12);
   - gold slots are less dense in constants than distractors of their role and length. Density
     strata on coarser length buckets are the instrument.
   Neither is a ruling this branch can make. The gate stays where it was signed.
2. **H: answered by D1's rule.** The training view takes H = 1,024: 0 overflow, against 0.0288 at
   512. The rule was applied, not chosen; the 512 of the base specs was the design's placeholder
   "until set". Drawing π over the collated window instead (0 overflow from 512 up) remains a
   model-side alternative.
3. **Lp, and long slots: answered by the 2026-10-05 ruling.** Training reads a slot up to 256 tokens,
   its own view first, and counts the cut itself. At 256, 4.7% of own views and 10.8% of slots with
   companions are over (§3D); at the old Lp = 80 it was 18.5% and 30.8% (§3C).
4. **mdata payloads and string literals.** Partly answered by cst2k's O1. A boolean annotation is a
   word (`noindex`, `_inaccessible`, `borrowed`, `noImplicitLambda`). Any other payload and every
   string literal refuses, because it can spell a name. On the training view that leaves 25 rows,
   18 slots and 7 equation lemmas (§3C, companions).
5. **Universe names in the print family** (`u_1`, `v`). They stay as printed, as words of the
   universe class beside the term family's `uᵢ` (cst2k's O4).
6. **The K policy.** K is the smallest bucket that holds BASE ∪ context, not a uniform draw (§2).
7. **Distractors and context per load, not stored** (§2). This was decided here; the design doc
   leaves it implicit.
8. **`⟨self⟩` is decoded as the target's last name component**, which resolves inside its own
   body. No emitted row's proof names its own target (`n_self_holes` 0), so the oracle cannot test it.
9. **D4's population against what the view shows**, now under the signed reading. The equations gate
   counts the shown definitions that HAVE lemmas: 0.999839 on the training view (§3D; 0.999862 at
   Lt 256). The 60 shown slots short of 1.0 are 24 definitions whose only lemma does not encode
   (questions 13 and 4). `v5e.shown_definitions_without_lemmas` is 901 distinct constants (596 at
   Lt 256):
   - 16 are in D4's population: simprocs, `Rat.div`, and the empty-match definitions this view shows;
   - the rest are `def`s outside it: `rfl`, autoParam `_auto` constants, matchers.
10. **The 15 term-family targets whose print groups the header differently** (`target_header_unaligned`,
    §5). Accept the cut, or have the database record a DAG node per render span.
11. **`v5e.db_after_colon_frac` over which rows.** It is 1.0 over `ok` rows. Over `ok` and `refused`
    rows it is 0.999946: the 10 rows refused `no_split` have no split by definition. The emitter reads
    `ok` and `refused` rows, the literal "every text row", so the row is RED. Over the rows a view can
    serve it would be 1.0.
12. **A Prop-typed `def` (`rfl`, `HEq.rfl`, `Iff.eq`, …) has the role `definition`** (kind `def`),
    while its database role is `premise`. It is a gold tell in arm `none` (`carries_equations`
    0.556 on the training view). The proposal is the role `theorem` for them; it needs a rebuild.
13. **The term family's binder cap.** Q11 caps locals at 64 per kind, and a term stream numbers
    every binder of the statement. On the training view (§3D) 18 targets exceed it, and so do 27
    term views of constants (slots and companions alike); for 16 definitions, the view that exceeds it
    is their only equation lemma.
    Numbering binders per scope (a name need only be unique among the binders in scope) would keep
    them under the cap with identity intact. It is a change to `term.py` and a rebuild.
14. **Term targets and Lt: answered by the 2026-10-05 ruling.** At Lt 256, 11,171 term-family targets
    (30.9%) were refused (§3C). At Lt 1,024, 1,350 are (3.7%, §3D).
15. **The fit text's weighting** (cst2k note §10). The endpoint load's slot segments dominate it, so
    the merges went to term-family slot views, and proofs compress only to 0.86 of base (0.62 on
    4A's print-only provisional fit). A proof is what the model writes.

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

**What the launch takes from this branch (2026-10-05, the view of §3E):**

| what | value |
|---|---|
| the view | `/data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3`, its spec `config/views/v5e-mathlibonly-b5-cst2k-encode.toml` |
| `data.view_id` | `545a1e673ea1b6fbf3cba6a522b9341627db8cf2fd2f6f44d4f4c518377b38b3` |
| the tokenizer | cst2k fitted, `tokenizer_id` `e0e67e4c7047112ce8df5a546e83afadb7b5ab041bd1a90e9cd1e30f52315b5d`, **V = 2,560**, `self_id` 8 |
| `data.n_examples` | **161,461** for `split = ["file", "novel_premises"]`; 169,408 for `["file"]` |
| the manifest's `view.spec.geometry` | `lt` **1024**, `ly` **512**, `lp` **256**, `k_max` 128, `k_buckets` [16, 32, 64, 128], `index_pool` **1024**, `refuse` true, `proof_eos` true |
| segment table | present for all 150,644 universe entries, the first segment the slot's own view: **0 fallbacks** |
| D7 lists | `config/views/cores/`, from this view's `file` train split: `lean_core` **164**, `top100` 100, `none` 0 |
| id layout per arm | V_out = 2,560 / 2,724 / 2,660 and index_base = 2,688 / 2,852 / 2,788 (`none` / `lean_core` / `top100`); overflow_id = index_base + 1,024 |
| K mix (arm `none`, the audit's 20,000) | 16: 0.6%, 32: 16.2%, 64: 56.5%, 128: 26.6% |

- **The model configs must match** (the source refuses a mismatch): `index_pool` 1,024; the
  Lean-core tier's `n_core` **164**; V 2,560; `lt`/`ly`/`lp` 1,024 / 512 / 256.
- **Collate.** The view refused every target over Lt and every proof that would not fit Ly with its
  `<eos>`. The shard keeps every slot whole (own view, then each companion, each opened by a
  `%eqn`/`%ctor` row and the companion's handle). The training side packs and cuts at 256 and counts.
- **Evaluation.** The eval harness renders a sampled proof with `decode2.decode_proof` through the
  fitted tokenizer, passing `bare=decode2.bare_resolver(...)` over the row's active namespaces as
  the oracle does (`oracle2.row_namespaces`), and checks it with `scmd.lean.v5e_verify` (fixed at
  `7b64239`: the audit's `.some` pattern). The `deps_removed` control is
  `V5eAssembler(..., ablation="deps_removed", acknowledged=True, strict=False)`, collated with
  `allow_ablation="deps_removed"`.

**One example per load:**
1. `shard = Shard2(view, verify=True)`, the view above (`v5e-ml-b5-cst2k-encode3`), with `splits.json` beside it.
2. `train = splits2.train_rows(json.load(splits.json), shard, ["file", "novel_premises"])`.
3. `ids, _ = core.load_arm(arm).resolve(by_name, uid)`. The lists are
   `config/views/cores/{none,lean_core,top100}.json`. `by_name` maps a constant's name to its id and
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
5. `p = asm.plan(i, seed=run_seed, epoch=e)`, bucket by `p.k`, then `a = asm.assemble(i,
   seed=run_seed, epoch=e, plan=p)`. A load is a pure function of `(seed, epoch, i)`: distractors, the
   context, K, the slot order and π are all drawn per load.

**Batches.** Call `collate_v5e(batch, lt=, ly=, lp=, k=bucket, layout=asm.layout)` on each bucket. It
raises `BatchContractError` on any breach of the model's contract, and on an ablated example unless
`allow_ablation` names it. `torch_collate_v5e` takes the same arguments and returns tensors.

**The id space is the arm's** (`asm.layout`): `V`, `V_out = V + n_core`, the pointers, then
`index_base`, then `overflow_id`. So the model's `vocab_size`, `n_core`, `k_max` and `H` must match
the shard's manifest, the arm's list and the spec.

**What is still open for training** (§6): the tell bound (question 1) and the fit text's weighting
(15). Neither blocks a build; each changes what the pilot reads.
