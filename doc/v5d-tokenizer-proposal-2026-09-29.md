# corpus_v5d tokenizer proposal: `cst2k`

**2026-09-29, node1. A PROPOSAL; NOTHING IS ADOPTED.** Nothing moves: no `gates.toml` key, config,
tier, `VOCAB_SIZES` entry, plan row or `[m]` figure.

This document specifies the tokenizer corpus_v5d would ship, end to end:
- what the model reads and writes, and why a new tokenizer is owed at all (§1–§3);
- how each class of source text becomes tokens (§4), and how tokens become Lean again (§5);
- how the table is fitted (§6), how it meets the model (§7), and how it would be gated (§8);
- **the open questions, each tied to the experiment or knowledge that grounds it and to the
  experiment that would close it (§9)**;
- the order of work (§10) and the risks (§11).

**It is meant to be read alone.** Every number needed to judge it is stated here, with the source
that measured it; the sources are for checking, not for reading first. It extends two documents on
this branch, the vocabulary-2k conclusions (V2K) and the nameless-types study (NT). It adds one
measurement, **M6**, which sizes what the ~2k studies' streams could not see (§4.0).

**Working name: `cst2k`**, the constitutional syntax tokenizer at 2,048 rows `[x]`.

**Tags.** Evidence:

| tag | meaning |
|---|---|
| `[m]` | measured: by M6 here, or by the cited source |
| `[d]` | derived by the cited source; `[d★]` derived here (Appendix B re-derives each) |
| `[r]` | a constitutional article or a ruling |
| `[c]` | a fact about the code |
| `[lit]` | the literature, as reviewed by the cited knowledge base |
| `[x]` | this proposal's design choice; not a finding |

Open questions (§9) are marked by what closes them: **[R]** a maintainer ruling, **[M]** a
measurement, **[T]** a training run. Citations are `ALIAS:line`; aliases are defined in §12.

**Terms.**

| term | meaning |
|---|---|
| row | one training example: a TARGET statement, a BASE of K premise slots, a gold PROOF |
| slot | one BASE premise, shown to the encoder as its type |
| reference | a token that denotes a constant or a local without spelling it: a slot pointer or a local index (CONST:92-94) |
| pointer `V + j` | the reference to slot j; the output head scores it, and v5c's target reads it too |
| handle `η` | a per-row, per-load identity token for a slot; read-only (NT [A1]) |
| `⟨c⟩` | one anonymous token for a constant a slot's type writes that is not a slot of the row (NT [A2]) |
| base symbols | the closed classes of §3.1, before merging |
| template | a merge containing one *hole*, filled by the next reference or local token |
| T2L | templates that absorb only a lone hole and never cross a line break (TT:26-31) |
| TT units | the length of TT's lexeme streams: one per lexeme, one per numeral character, one per line break in proofs (TTtool:69-95) |

## 0. Summary

1. **A new tokenizer is owed whatever else v5d decides.**
   - **Art. 13** requires a tokenizer fit to comment-free text. ms16k's fit text was 21.11%
     comments (CONST:432-434), so every committed tokenizer fails it (CONST:611).
   - **Art. 1** forbids spelling a constant in any stream, slot types included. v5c spells every
     constant in slot types (NT:98-102) and, M6 finds, every field-notation suffix (§4.0).
   - **Art. 4**, canonical locals, is v5d's by ruling (CONST:466, REL:505).
   - **Art. 6** refuses `<unk>`: under ms16k, v5c refused 2,038 blocks for it (REL:453).
2. **`cst2k` is a Lean-informed front end plus a small merge table** (§2).
   - Lean's own facts decide what every identifier is: a constant (a reference), a local (a
     canonical index), a declared ambient constant, or syntax. They come from M1 and are stored
     in the declaration database (Art. 12).
   - Lean's own lexer splits the rest into syntax lexemes.
   - About 780 **T2L** merges group the syntax. A merge never absorbs two names and never
     crosses a line.
   - References are resolved per load, at assembly:
     - in the proof, a pointer;
     - in the target, a pointer carrying its handle;
     - in a slot's type, a handle, or `⟨c⟩` for a constant outside the row.
3. **The vocabulary is 2,048 rows** (§3):
   - 1,268 base rows: 8 specials, 42 layout rows, 19 numeral characters, 974 syntax lexemes,
     87 scoped-notation characters, 136 local indices, 1 declared ambient constant and 1
     self-reference row;
   - 780 merges.

   Outside V sit the K pointers, which are written, and 256 handles plus `⟨c⟩`, which are only
   read.
4. **Lengths** [d★], as a fraction of the constitutional base:
   - TT measured 0.703 for statements and 0.735 for proofs (TT:45).
   - M6's corrections, below, bring them to about 0.77–0.80.
   - Against ms16k that is about 0.57–0.59× for statements and 0.68–0.71× for proofs. This is
     rough: the three populations differ (§4.0).
5. **What M6 found on 60,000 v5c rows** [m]:
   - **Field-notation suffixes.** Examples: `h.symm`, `mul_eq_zero.mp`, `(f x).le`.
     - They are 3.04% of statement units and 3.08% of proof units, in 70.7% of rows.
     - Lean resolved 99.2% and 99.0% of them to a constant, and 98% of those constants are not
       BASE slots.
     - There are 11,730 distinct suffix words: 885 cover 90% of occurrences, and 7,844 cover 99%.
   - **Consequence.** A closed class of suffix rows cannot fit a 2k vocabulary. The only
     names-free encoding is a reference to the constant Lean resolved, which puts those constants
     in BASE (**Q2**). The cost per row is +1 slot at p50, +7 at p90 and +22 at p99. Rows over
     k_max 208 go from 0 to 0.038%.
   - **Labels.**
     - Named arguments are 0.12% of statement units and 0.19% of proof units.
     - Constructor, field and eliminator labels are 0.007% and 0.11%.
   - **Locals.**
     - Unresolved heads, mostly locals, are 72–75% of all name-like heads; constant references
       are 25–28%.
     - That answers the reference split COMPARISON.md could not measure (CMP:88-89).
   - **Literals and layout.**
     - String and character literals: **zero** in 60,000 rows.
     - Proof indentation uses 26 widths. All but one of 481,867 line breaks are within 64.
     - **70.9% of statements span several lines**; TT's statement streams carried no layout.
   - **Scoped notation.** The global token table lexes scoped notation as identifiers: `𝓞` 38,250
     times, `ℍ` 6,761, `SL` at least 2,590 (**Q9**).
6. **Seven gates are proposed** (§8), modelled on `[S4]`/`[S5]`:
   - a canonical round trip of 1.0;
   - zero `<unk>`, with every refusal itemised;
   - zero spelled constants in every stream;
   - 1.000 re-elaboration of decoded gold;
   - span alignment of at least 0.995;
   - pure-path parity;
   - a certified `fit_text`.
7. **There are 25 open questions** (§9): 11 rulings (Q2 and Q4 also need a measurement), 12
   measurements (Q11 also needs a ruling) and 2 training runs. Six rulings gate everything else
   (§10 step 1):
   - Q1, templates;
   - Q2, suffixes;
   - Q3, labels;
   - Q5, the four amendments [A1]–[A4];
   - Q6, the declared ambient list;
   - Q8, literals.
8. **Nothing here shows that a model proves more.** The test is a matched training pair,
   cst2k on v5d against ms16k on v5c, read on verified pass@32 (**Q25**). It is not registered.

## 1. Requirements

### 1.1 From the constitution [r]

Constitution text at `corpus/constitution` @ `463377e`. That commit is **local only**; origin is at
`7c9928a`.

| article | rule | what the tokenizer must do | source |
|---|---|---|---|
| Art. 1(a) | "One token, one tactic, declaration, constant or term", in a target statement, a gold proof **and a slot's own type**. Slot names are randomised; "only tactic names and declared ambient constants may be memorised" | no row that spells a constant, or any part of one; no stream a model reads that spells one | CONST:124-131 |
| Art. 2 | `A` = the Lean language plus a corpus's **declared** ambient constants, "each becoming one vocabulary token" | one row per declared constant, spliced (training cannot make one atomic, BENCH:134-137); v5c declares `[inferInstance]` | CONST:147-159, FRZ:12-13 |
| Art. 3 | the boundary is what statement and proof **name**, as `.ilean` resolved it: "the first piece of a dotted atom; labels exempt" | a reference for every boundary occurrence; §4.0 shows the "first piece" clause leaves suffixes with no encoding (Q2) | CONST:95-97, CONST:188-193, CONST:204-209 |
| Art. 4 | locals renamed in first-binding order, `x₀…`, `h₀…`; "a rename that breaks an `rcases` pattern, a named argument … or a `case` tag is a refused row". Whether a name is a local "is decided by the binder table, never by the spelling" | local-index rows; the renamer runs before tokenization | CONST:236-239, CONST:243-244 |
| Art. 5 | the tokenizer is a corpus input, named in the spec and folded into `corpus_id` | the artifact key and its sha live in the spec | CONST:253-255 |
| Art. 6 | "an unknown token is not `<unk>`"; missing information drops the row under a named reason | encoding **refuses**, and never emits `<unk>` | CONST:272-274 |
| Art. 8 | one contract on both sides of training | the evaluator decodes with the same table and rules | CONST:297-299 |
| Art. 12 | the corpus is a declaration database | references are stored by constant id, and resolved per view | CONST:344-357 |
| Art. 13 | no comment in any stream; the fit text passes the same check, and `CARD.json` carries a `fit_text` record: `comments = "stripped"`, the stripper, and the text's sha256 | strip by blanking before lexing; certify the fit text | CONST:382-404 |

### 1.2 From the model [c]

- **Specials.** The eight specials occupy ids 0–7 **inside** V, and "`V` is the total"
  (M `scmd/common/schemas.py:139-155`).
- **No pointer rows.** There are "deliberately NO `<ptr:i>` tokens in any vocabulary". A resolved
  pointer is fed back as `emb(PREMISE_ID) + ptr_in(pooled[k])` (M `scmd/common/schemas.py:157-160`,
  M `scmd/model/scmd.py:778`).
- **Target pointers.** v5c embeds them the same way, from the premise encoder's pooled vector
  (M `@0fc3df9 scmd/model/encoder.py:159-163`).
- **What the load check refuses.** `check_vocab_layout` refuses:
  - a vocabulary of the wrong size, or a V outside `VOCAB_SIZES = (16384, 32768)`;
  - a special off its id;
  - any `<ptr:` row;
  - a non-contiguous id range.

  (M `scmd/tok/artifacts.py:225-251`, M `scmd/common/schemas.py:137`.) **A 2,048-row table
  needs a new `VOCAB_SIZES` entry** (V2K T13).
- **Pointer calibration.** R9's bands are relative to the exchangeable pointer mass `K/(V+K)`,
  0.00389 at the pilot tier (M `scmd/model/heads.py:239-241`).
- **Shape.** The GPU knowledge base wants V divisible by 64 (M `references/gpu/notes/shapes.md:39`).

### 1.3 What corpus_v5c ships: the baseline [m]

- **Tokenizer: ms16k.**
  - A newline plus its indentation becomes one `↵<n>` marker, and spaces become Metaspace `▁`
    (M `scmd/tok/codec.py:58-60`).
  - It round-trips 393,857 of 393,857 corpus texts byte-exactly, with 0 `<unk>` (S26:55-56),
    measured on the tactic-complete twin `ms16kt`.
- **Shard.**
  - 697,393 rows.
  - Geometry: `k_max` = `d_max` = 208, `lp` 256, `lt` 8,192, `ly` 16,384, `name_lp` 8 (MAN).
  - Its largest BASE is exactly 208 (REL:463).
- **References.**
  - Target and proof carry dependency-indexed pointers.
  - A dotted name is pointed only at its first piece, and "the projection stays text"
    (M `@0fc3df9 scmd/tok/align.py:308-310, :327-329`).
- **What stays spelled.**
  - Every constant inside a slot's type (NT:98-102).
  - The randomised slot names: 3.08 ms16k tokens each (V5B:143-144).
  - Locals, under their source names.
- **Known defects, fixed in v5d by ruling** (REL:482):
  - 16,229 targets keep their keyword and written name (GAP-M2-033);
  - 9,432 statements carry proof text (GAP-M2-032).

## 2. The design at a glance

```
source (records, .ilean refs, binder tables: M1, stored in the database)
  │ 1. render       target without keyword/own name; slot = full telescope [A3]; comments blanked
  │ 2. rename       locals → x_i / h_i / u_i in first-binding order [A4]            (M1 facts)
  │ 3. lex          Lean's lexer, with the declaration's own token table            (M4)
  │ 4. classify     each identifier: reference (constant id) · local · ambient · self · label
  │                 each dotted suffix: reference (Q2) · refuse
  │ 5. symbolise    syntax lexemes, layout, numeral characters → base symbols; names → holes
  │ 6. merge        T2L templates over the base symbols (≈780 merges)
  │ 7. serialise    per stream: vocabulary ids + reference entries by constant id   (the shard)
  ▼
assembly, per load (M2)
  proof:       reference → pointer V + j          (written by the model)
  target:      reference → pointer V + j, embedded with its slot's handle
  slot types:  reference → handle η_π(j) if the constant is slot j of this row, else ⟨c⟩
```

- **Who owns what.** M1 supplies every Lean fact, and nothing else spawns Lean. M4 owns stages
  3–7. M2 owns assembly. M3 owns the embeddings.
- **What the tokenizer never sees.** It sees no names: a constant leaves stage 4 as a constant id,
  and a local as an index.

## 3. The vocabulary

### 3.1 Inventory

| block | rows | written / read | what | grounding |
|---|---:|---|---|---|
| specials | 8 | both | `<pad> <mask> <target> <base> <premise> <proof> <eos> <unk>`, ids 0–7. `<unk>` stays for the layout check and is never emitted (Art. 6) | M `scmd/common/schemas.py:143-155`; CONST:272-274 |
| layout | 42 | both | `↵n`: a line break plus the next line's indentation n. One row per width the fit text uses, n ≤ 64 | TTa: 42 widths on TT's streams; M6: 26 in proofs and 29 in statements over 60,000 rows |
| numeral characters | 19 | both | `0`–`9`, `A`–`F`, `e`, `x`, `.`, spelled one character per token | TTa; SYN:44; KB:158-160 |
| syntax lexemes | 974 | both | every reserved token, and every tactic/conv/grind word at a head (plus `only`), that the fit text uses | TTa. SYN counts 979 over whole statements and proofs, keywords included: 686 reserved, 291 non-reserved, and the two literal placeholders its code counts (SYN:37-41, SYNtool:230-231) |
| scoped-notation characters | 87 | both | characters no global token matches: `≫` `⊗` `𝟙` `∞` `⟮` `⟯` `⥤` … | SYN:43 |
| local indices | 136 | both | `x₀…x₆₃`, `h₀…h₆₃`, `u₀…u₇` | NT:305-326 |
| declared ambient | 1 | both | `inferInstance` | FRZ:12-13; MG:6 |
| self | 1 | both | `⟨self⟩`: the target's own name, in a recursive proof (Q7) | M6 `stream.proof.ref_base.self` |
| **base** | **1,268** | | | [d★] |
| T2L merges | 780 | both | templates over the base symbols | TT:44-45, TT:54-56, TT:65-76 |
| **V** | **2,048** | | 32 × 64 | M `references/gpu/notes/shapes.md:39` |
| slot pointers | K | written in the proof, read in target and proof | `V + j`, outside V | M `scmd/common/schemas.py:157-160` |
| handles | 256 | read only | `η₀…η₂₅₅`, drawn per row and per load; input-only ids outside V + K | NT:526-542 |
| `⟨c⟩` | 1 | read only | an unslotted constant in a slot's type; input-only | NT:544-550 |

**The sizing rule** [x]: the base is every symbol the fit text uses, in closed classes; the merges
fill the rest of V. The counts above are TT's measured alphabet (TTa) with its three placeholders
replaced:
- `P` is not a row: a hole is filled by the reference or local token that follows it.
- `<str>` and `<char>` are not rows: literals are refused (Q8).

The specials, local indices, ambient row and self row are added to that alphabet.

### 3.2 Why each block has its size

- **Layout.** A width the fit text never uses would be an untrained row, and with a tied table
  rare output rows degrade the whole embedding [lit] (KB:33-36).
  - So a row exists per width *used*, not per width from 0 to 64. A wider indentation refuses
    the row.
  - M6 finds one break of 481,867 over 64 in the proofs sampled, and odd widths in 0.063% of
    breaks.
- **Numerals.** 95.4% of numerals are one character, and 1.7% are not decimal [m] (M6
  `numerals`). SYN counts 4,936 distinct numerals over the corpus, 61 of them covering 99% of
  occurrences (SYN:44).
  - Spelled by digit, they cost 19 rows.
  - TT let numeral characters merge like any other symbol, so `^ 2` can become a template
    (TTtool:87-88).
  - The literature warns against merging digits or index values: a number chunked two ways
    looks like two spellings [lit] (KB:158-160, KB:243-245). Only multi-character numerals are
    exposed to that, 4.6% of them.
  - Default: TT's recipe. An arm that isolates digits from merges is part of Q19.
- **Syntax.** Lean's lexer over the environment's token table:
  - 1,159 reserved tokens, and 527 tactic words among 1,713 category leading words;
  - an identifier counts as syntax only when it is such a word at a tactic head (SYN:30-35).

  974 of these occur in TT's streams (TTa); 41, 141 and 301 cover 90%, 99% and 99.9% of
  occurrences (SYN:42). The rare ones stay rows: this is a closed class, and a character
  fallback would spell syntax (Q20).
- **Local indices.** 64 + 64 + 8 rows cover the p99 row: 72 locals per row at p99, an upper
  bound, and universe parameters at p99 5 (NT:305-326). Overflow refuses the row (Q11).
- **Merges.** TT measured T2L only at 900 merges (0.703 statements / 0.735 proofs). T2 lost 3.1
  points on statements (0.708 → 0.739) and 3.3 on proofs (0.697 → 0.730) going from 900 merges to
  512 (TT:41, TT:44). So 780 merges should cost about a point [d★] (Q19).

### 3.3 What sits outside V, and why

- **Pointers** are the output space's second half, as today (M `scmd/common/schemas.py:157-160`).
- **Handles and `⟨c⟩` are assembly-time and read-only** [x]. They get input-only ids past V + K,
  embedded by a separate learned table of 257 rows.
  - NT placed them inside V with an output mask (NT:475).
  - Outside V the parameters are the same, the output softmax needs no mask, and V stays
    exactly the language the model writes.
  - That is also what `check_vocab_layout` assumes: V is the tokenizer's vocabulary, contiguous
    from 0.

## 4. Encoding, class by class

### 4.0 M6: what a names-free stream must still encode

The ~2k studies lexed every identifier as ONE placeholder `P` and every literal as one symbol
(TTtool:82-95). What a placeholder hides had never been counted.

**M6 counts it** (`tools/measure/stream_inventory.py`; output
`doc/v5d-tokenizer-proposal-2026-09-29/inventory.json`, tool sha `278706a8469d0a6f`).
- **Sample.** The 60,000 v5c rows NT's M4 draws (seed 0), row for row: mathlib 16,783, P2M
  39,388, FLT definitions 1,384, FLT theorem shims 2,445.
- **Streams.** Each row's statement after its keyword and own name (v5d's target), and its gold
  proof.
- **Lexer.** The Lean-rules lexer of `syntax_budget.py`, read from `tok/v5c-small-vocab`.
- **Join.** Every lexeme is joined to the elaborator's `.ilean` references in `atlas.sqlite`.
- **Denominator.** TT units: 5,765,705 in statements and 6,918,412 in proofs.

**What each identifier is** [m] (M6 `stream.*.events`):

| per stream | statements | proofs |
|---|---:|---:|
| references: a written name's first piece Lean resolved | 576,601 | 690,818 |
| … to a BASE dependency / declared ambient / the declaration itself / other | 576,523 / 75 / 0 / 3 | 688,689 / 1,986 / 131 / 12 |
| unresolved heads (locals, by the lexical proxy): lowercase / capitalised | 1,074,673 / 684,374 | 1,352,345 / 413,908 |
| **constant references as a share of name-like heads** | **24.7%** | **28.1%** |
| dotted suffix pieces | 175,270 (3.04% of units) | 213,362 (3.08%) |
| … resolved by Lean to a constant | 99.2% | 99.0% |
| … of those, a BASE dependency of the row | 1.8% | 2.4% |
| numeric projections (`h.1`) | 19,116 | 35,642 |
| labels: named arguments / other | 6,712 / 424 | 13,278 / 7,744 |

- **Unresolved heads are mostly locals.** The most frequent capitalised ones are type variables
  (`K` `A` `F` `L` `R` `M`, M6 `unresolved_head_top`), mostly bound nowhere in the signature
  text: NT's M3 section-variable gap seen from the other side.
- **Scoped notation hides among them.** Some unresolved heads are scoped notation the global token
  table does not carry (Q9).

**Suffixes** [m]. A suffix is any dotted piece after a written name's first piece. By head (proofs,
M6 `stream.proof.events`):

| head | example | proofs | share |
|---|---|---:|---:|
| a term | `(f x).symm` | 70,176 | 32.9% |
| a lowercase local | `h.symm` | 69,938 | 32.8% |
| a capitalised local | `P.asIdeal` | 57,043 | 26.7% |
| a reference | `mul_eq_zero.mp` | 14,816 | 6.9% |
| a leading dot | `.inl` | 1,389 | 0.7% |

- **Frequency.** 70.7% of rows carry at least one suffix: p50 2, p90 13, p99 88 per row. Per row
  that is 2.23 for mathlib, 7.78 for P2M, 3.62 for FLT definitions and 16.29 for FLT theorem shims
  (M6 `per_row`, `suffix_pieces_per_row_by_library`).
- **Vocabulary.** There are 11,730 distinct suffix words; 885 cover 90% of occurrences, 7,844 cover
  99% and 11,342 cover 99.9% (M6 `suffix_all_coverage`).
- **What they resolve to.** The most frequent constants are
  `IsDedekindDomain.HeightOneSpectrum.adicCompletion` (10,535), `Iff.mp` (9,290), `Iff.mpr`
  (8,918), `Eq.symm` (6,438) and `Nat.Prime` (6,057) (M6 `suffix_resolved_const_top`).

**Putting those constants in BASE** [m] (M6 `base_widening`). Together with the constants resolved
labels reach:

| per row | p50 | p90 | p99 | max | rows over 64 | over 128 | over 208 |
|---|---:|---:|---:|---:|---:|---:|---:|
| depth-1 dependencies | 7 | 23 | 70 | 204 | 1.28% | 0.105% | 0 |
| constants added | 1 | 7 | 22 | 72 | | | |
| widened BASE | 8 | 28 | 89 | 261 | 2.21% | 0.315% | 0.038% |

**Labels** [m] (M6 `label_*`):
- **Rates.** Named arguments are 0.12% of statement units and 0.19% of proof units. Other labels
  are 0.007% and 0.11%.
- **Other labels, in proofs:**
  - case alternatives: 3,297 resolved by Lean, 2,961 not;
  - structure fields: 1,389;
  - `case` tags: 78.
- **Rows.** 15.8% of rows carry a label.
- **Vocabulary.** Excluding named arguments there are 709 distinct label words; 119 cover 90% of
  occurrences and 628 cover 99%. The most frequent are `zero` `succ` `add` `mem` `tmul` `toFun`
  `empty` `smul`.
- **Resolved but not slots.** 3,095 proof labels resolve to a constant that is not a dependency.

**Literals, numerals, layout** [m]:
- **Literals.** String and character literals: **0** in 60,000 rows (M6 `strings.n`). The 110
  statements and 4 proofs holding a `"` hold it only in a comment (M6
  `texts_with_a_double_quote`).
- **Proof layout.** 481,867 line breaks over 26 distinct widths, p50 4, p99 12 and max 65 (M6
  `layout`).
- **Statement layout.** **70.9% of statements span lines**: 218,826 breaks, 3.80% of statement
  units, 29 widths, max 40 (M6 `statement_layout`). TT's statement streams carried no layout.
- **Numerals.** Above, §3.2.

**What M6 cannot see.**
- **Its classes are lexical plus `.ilean`.**
  - "Local" is an upper bound, since it is whatever is neither resolved nor syntax.
  - A label is found by position (`| c … =>`, `(x :=`, `{ f :=`, `case t`), with its rules
    pinned in `tests/unit/test_stream_inventory.py`.
- **It reads v5c's statements, not v5d's rendering.** [A3]'s telescopes are not in them.
- **Its population differs from TT's and CMP's**:
  - M6: v5c rows;
  - TT: all v5 declarations, 10% of modules held out;
  - CMP: corpus_v5b rows.

  Figures combined across them are marked `[d★]` and are rough.

### 4.1 Comments (Art. 13)

- Comments are blanked, not cut, before lexing, so every remaining token keeps its column
  (CONST:390-392).
  - Instruments: `scmd.data.compliance.strip_comments` and `comment_spans`, at `463377e`.
  - The lexer skips comments anyway; blanking is what keeps a slot or target from carrying one
    into the fit text.
- **Scale.** 22,714 v5c rows (3.26%) carry comment text in some stream (CONST:599).
- **Elaboration.** A stripped statement or proof must still elaborate, or the row is refused
  (CONST:397-398).

### 4.2 Rendering the three streams (the tokenizer's input)

These are v5d's renderer's rules, stated because the tokenizer is fitted to their output.

| stream | v5d renders | why |
|---|---|---|
| target | the statement after its keyword and own name; no proof text | GAP-M2-033 and GAP-M2-032, fixed in v5d by ruling (REL:482) |
| slot type | handle first, then the declaration's **full** telescope [A3], then the type; no randomised name | [A1], NT:526-542; [A3], NT:552-557. 69.84% of v5c slot types omit a binder their declaration's type has (NT:280) |
| proof | the gold proof, comment-free | — |

### 4.3 Locals (Art. 4, [A4])

- **Renaming.** Locals are renamed **in the text, before lexing**, by an M1 pass that holds each
  declaration's binder table:
  - `x_i` for data, `h_i` for proofs and `u_i` for universe parameters, in first-binding order;
  - each slot type is renamed within itself.
- **What the rename must handle** (NT:314-322):
  - `intro` names are in 32.3% of proofs, and `rcases` patterns in 18.8%. Both are renamed
    consistently.
  - `this` occurs 10,603 times in the proofs sampled (M6 `unresolved_head_top`). An anonymous
    `have` becomes a named one.
  - **Named arguments** (8.2% of proofs) and the labels of an eliminator's `using` alternatives
    name a **callee's** binders. They take the callee's canonical names, and the decoder must map
    them back (Q4).
- **The data/proof split needs Lean.** Whether a local is data or a proof depends on its binder's
  sort, and the spelling cannot say (NT:332-333).

### 4.4 Lexing

- **Lean's own lexing** (SYN:24-35):
  - identifier characters by `isIdFirst`/`isIdRest`;
  - longest match against the token table;
  - a keyword wins over an identifier at equal length;
  - a tactic word counts as syntax only at a tactic head.

  Pre-tokenization matters more than the merge algorithm or V [lit] (KB:21-23). Splitting by
  Lean's lexer leaves 0 of 4,096 BPE rows gluing a bracket to a name, where the whitespace split
  leaves 844 (GT:180-193).
- **Scope.** The token table must be **the declaration's own**, with its `open scoped` notation
  (Q9). The global table under `import Mathlib` lexes `𝓞` 38,250 times, `ℍ` 6,761 and `SL` at
  least 2,590 as identifiers (M6 `unresolved_head_top`), and M6 counts them as locals.
- **Unicode.** No normalisation: NFKC merges 352 classes of distinct Lean lexemes (GT:151-167).

### 4.5 Identifiers, in priority order [x]

1. **At a label position** (Q3):
   - a case alternative's constructor, or a structure field, becomes a reference to the constant
     Lean resolved;
   - a named argument, or an eliminator alternative's label, becomes the callee's canonical local
     (Q4);
   - anything else refuses the row, `unresolved_label`.
2. **A written name's first piece that Lean resolved** becomes a reference by constant id. The
   exceptions:
   - a declared ambient constant becomes its row;
   - the declaration itself becomes `⟨self⟩`.
3. **Each dotted suffix piece** becomes a reference to the constant Lean resolved there (Q2). An
   unresolved suffix refuses the row: 1.0% of proof suffixes are unresolved (M6).
4. **A local, by the binder table**, becomes its canonical index.
5. **Anything else** refuses the row, `unresolved_identifier` (CONST:272-274). No unresolved
   identifier is ever taken for a local.

### 4.6 Layout and whitespace

- **Line breaks.** A line break becomes `↵n`, as in the S4 codec, in **every** stream: statements
  span lines in 70.9% of rows (M6).
- **Within-line whitespace** is dropped. The decoder re-inserts it by rule (§5; Q16).
- **Overflow.** A width with no row refuses the row, `layout_overflow`.

### 4.7 Numerals and literals

- **Numerals** are spelled one character per token (§3.2).
- **String and character literals refuse the row**, `literal_unsupported` [x]. None occur in the
  60,000 rows sampled (M6), so the refusal costs no measured row (Q8).

### 4.8 Templates (T2L)

- **What a merge may contain.** Merges run over the base symbols, where every name is a hole
  `P`. A merge may absorb a hole only when the hole stands **alone** between syntax. `P P` is
  never merged, and nothing merges across a `↵` (TT:26-31; TTtool:262-266).
- **Why `P P` is excluded.** `P P` costs one token plus two holes, one *more* than the two names
  alone. Unconstrained BPE spent 50+ rows on such merges (TT:65-70).
- **Span alignment.** T2L keeps every line start a token boundary, which is what span masking
  needs (TT:73-76). Alignment then holds by construction (BENCH:98-102).
- **Suffixes add holes.** `x₃.symm` becomes `x₃`, `.` and a pointer. A refit learns `. P`
  templates wherever they pay.

### 4.9 Serialisation and assembly

**In the shard:**
- **Target and proof** store references dependency-indexed, as v5c does. The dependency list
  grows by the suffix and label constants (§4.0 prices it).
- **Slot types** store references **by constant id**. Handles are drawn per load, so a slot's
  tokens depend on the row (NT:593-597).

**At assembly** (M2), per load:
- a proof reference becomes pointer `V + j`;
- a target reference becomes pointer `V + j`, embedded with its slot's handle (§7);
- a slot-type reference becomes handle `η_π(j)` if the constant is slot j of this row, else
  `⟨c⟩`.

## 5. Decoding

The evaluator scores a decoded proof in the target's true environment (Art. 8). Decoding is:

1. **Ids to symbols.** A template's holes are filled left to right by the reference and local
   tokens that follow it, from a per-template **arity table** (Q15).
2. **Pointers to names.**
   - A pointer becomes the constant's real name.
   - **A suffix pointer becomes the last component of its constant, after the dot.** `Eq.symm`
     after `x₃ .` gives `x₃.symm`. Generalised field notation resolves `x.f` to `C.f`, where `C`
     is the head of `x`'s type or a parent structure's namespace, so the written word should be
     the last component [x]. The REPL check (Q16) is what confirms it.
   - A label pointer becomes the last component likewise.
3. **Locals and specials to names.**
   - A local becomes its canonical name.
   - A callee-bound local becomes the callee's **original** binder name (Q4).
   - `⟨self⟩` becomes the target's name.
4. **Layout and spacing.**
   - `↵n` becomes a newline plus n spaces.
   - Tokens on a line are joined by rule: no space inside `x.f`, after `(`/`[`/`⟨`/`@`, or before
     `)`/`]`/`⟩`/`,`; one space elsewhere (Q16).
5. **The check.** The decoded gold must re-elaborate (§8 gate 4). Two hazards are known and
   unmeasured:
   - **Spacing that changes the parse**: `h.symm` against `h .symm` (TT:101-103).
   - **Hanging alignment.** A continuation line may be indented to a column *inside* the line
     above: a tactic block opened mid-line by `by`. Renaming, and rendering real names, move
     that column (Q17).

## 6. Fitting

- **The text** [r]: the v5d view's own rendered streams (target, proof and slot types) over the
  train split, comment-free, with 10% of **modules** held out for scoring (TT:18-19).
  - The tokenizer's training data is "the corpus, not mathlib's files" (V2K T6, ruled
    2026-09-25).
  - Which *population* is fitted is Q18.
- **The recipe**, TT's T2L arm (TTtool:256-284):
  - every base symbol becomes one Supplementary-PUA character, and every hole the ASCII `P`;
  - HF BPE runs with `initial_alphabet` = the base symbols, `min_frequency` 2 and
    `max_token_length` 16;
  - a `Split` pre-tokenizer isolates adjacent holes and every layout symbol;
  - merges = 2,048 − the base count.
- **Scoring** counts tokens plus holes, and **asserts coverage**. HF's BPE with no `unk` "silently
  drops" symbols it has no entry for, and TT's first scoring run was wrong for that reason
  (TT:121-124).
- **The card** (`CARD.json`) records:
  - the `fit_text` record (Art. 13);
  - the base class counts;
  - the template arity table;
  - the population spec and the split;
  - `pure.py` parity.
- **Parity.** The pure-Python path (`scmd/tok/pure.py`) must match the HF path id for id
  (V5B:404-405).

## 7. The model interface

| part | cst2k | today (pilot, ms16k) |
|---|---|---|
| tied embedding | 2,048 × d | 16,384 × d; at d = 512 that frees 7,340,032 parameters, 1.75 decoder layers (V2K N1) |
| read-only table | 257 × d (handles + `⟨c⟩`) [x] | — |
| target pointer input | `emb(PREMISE_ID) + ptr_in(pooled[j]) + emb_η(η_π(j))` [x] (NT §5) | `emb(PREMISE_ID) + target_ptr_embed(pooled, j)` |
| output | joint softmax over 2,048 + K | 16,384 + K |
| R9's exchangeable mass `K/(V+K)` | 0.0303 at K = 64; 0.0922 at K = 208 [d★] | 0.00389 at K = 64 |
| `VOCAB_SIZES` | needs 2,048, a new artifact key and a tier carrying it (V5B:398-409) | (16384, 32768) |

- **The `[S9]` pointer bands must be re-derived before any run** (Q24), because they are stated
  as multiples of `K/(V+K)`.
- **What the model writes.** Syntax and template rows, local indices, the ambient and self rows,
  layout, digits and pointers.
- **The reference split.** Under Q2's default, pointers become 29.9% of name-like tokens in
  statements and 33.9% in proofs [d★]. Heads alone give 24.7% and 28.1%.

## 8. Proposed gates (not registered)

| # | key (proposed) | bound | modelled on | instrument |
|---|---|---|---|---|
| 1 | `tok.cst.canonical_roundtrip_frac` | 1.0 over every stream of fit and held-out text: `decode(encode(canon(x))) = canon(x)` and `encode(decode(ids)) = ids` | `roundtrip_frac = 1.0` (G:948) | none |
| 2 | `tok.cst.unk` and refusals by reason | `<unk>` = 0; every refusal counted under its reason (§4) | `unk_rate_max = 0.0` (G:949); Art. 7 | none |
| 3 | `tok.cst.spelled_constants` | 0 in target, proof **and slot types** | Art. 1(c): decode with pointers as a sentinel, resolve what is left (CONST:136-141) | partial: `spelled_constants` at `463377e` reads targets and proofs |
| 4 | `tok.cst.repl_clean_frac` | 1.000 on a pinned 200-proof sample: decoded gold, with real names, canonical locals and canonical spacing, re-elaborates | `repl_clean_frac_min = 1.0` (G:991); the planned Art. 4 test (CONST:246-247) | none |
| 5 | `tok.cst.span_alignment_frac`, `…_separable_frac` | ≥ 0.995, = 1.0 | G:992, G:1003; ms16kt measured 0.99723 and 1.0 (S26:59-60) | ready for T2L by construction; asserting it is not built |
| 6 | `tok.cst.pure_parity` | 1.0, id for id | V5B:404-405 | none |
| 7 | `tok.cst.fit_text_certified` | the card's `fit_text` record re-derives | Art. 13(a)2 (CONST:399-401) | partial: `tokenizer_fit_violation` at `463377e` |
| r | report-only | base-class counts; F95%@100 by class (KB:66-68); lengths against ms16k | V2K T5 | partial |

## 9. Open questions

Each question gives:
- **what is known**, with its source;
- **the default this proposal takes**;
- **what closes it**, with the instrument's state and cost.

States:
- **ready**: the tool exists and runs as is;
- **partial**: the tool needs an extension;
- **none**: nothing exists.

**Index.**

| # | question | closes by | default |
|---|---|---|---|
| Q1 | May a template fuse a tactic word with following syntax (`exact (P`)? | R | yes (T2L) |
| Q2 | Are field-notation suffixes constant occurrences, and does BASE carry them? | R, then M | yes: a suffix is a reference; BASE widened |
| Q3 | How are labels encoded? | R | resolved: reference; callee-bound: local; else refuse |
| Q4 | How does a callee-bound name decode back to Lean? | R/M | the decoder finds the callee; else refuse |
| Q5 | [A1]–[A4]: handles, `⟨c⟩`, full telescopes, the Art. 4 rules | R | adopt as NT proposes |
| Q6 | The declared ambient list; `inferInstanceAs` | R | `[inferInstance]` only |
| Q7 | A `⟨self⟩` row for recursive proofs | R | yes |
| Q8 | Refuse string and character literals? | R | refuse |
| Q9 | Scoped notation the global token table misses | M | per-scope token tables |
| Q10 | Identifiers that are neither constants nor locals | M | syntax where Lean says so; else refuse |
| Q11 | Local-index caps and overflow | M/R | 64 / 64 / 8; refuse overflow |
| Q12 | Layout rows and the overflow policy | M | widths used, ≤ 64; refuse wider |
| Q13 | Premises with no statement record | M | render the bank type with references labelled |
| Q14 | Characters the base cannot represent | M | refuse; names no longer reach the alphabet |
| Q15 | Hole order and the arity table | R | left to right; arity from the template |
| Q16 | Canonical spacing | M | rule-based join; refuse what fails |
| Q17 | Layout after renaming (hanging alignment) | M | absolute `↵n`; measure |
| Q18 | The fit population | R | the v5d view as trained, all sources |
| Q19 | The merge budget and V | M | V = 2,048, 780 merges |
| Q20 | Are rare closed-class rows exempt from F95%@100? | R | yes, audited |
| Q21 | Separate holes for constants and locals? | M | one hole |
| Q22 | Binder groups and the flagship tail | M | render and template; cap the tail |
| Q23 | One joint table, two tables, or an untied read side? | T | one joint table, tied |
| Q24 | R9's bands at `K/(V+K)` ≈ 0.03–0.09 | M | re-derive before any run |
| Q25 | Does any of this prove more? | T | — |

### Rulings on what a token may be

**Q1 [R]. May a template fuse a tactic word with following syntax?**
- *Known.* T2L templates such as `exact (P` or `simp only [` never split a name and never cross
  a line, "But they do fuse a tactic word with the syntax that follows it" (TT:93-96).
  - T2L-900 reaches 0.703 on statements and 0.735 on proofs of the constitutional base
    (TT:44-45).
  - It is "the arm consistent with the masking design" (TT:73-76).
  - This is V2K's D1.
- *Default.* Allowed: a template is syntax, and each hole is still one reference.
- *Closes by.* A ruling on Art. 1(a)'s "one token, one tactic" (CONST:124).

**Q2 [R, then M]. Are field-notation suffixes constant occurrences, and does BASE carry them?**
- *Known: the constitution disagrees with itself.*
  - It defines an occurrence as any "position … at which a constant is used" (CONST:89-91), and
    Art. 1 makes every occurrence one reference (CONST:124-127).
  - But the boundary takes "the first piece of a dotted atom" (CONST:95-97).
  - v5c follows the second: "the projection stays text", and only a first piece is pointable
    (M `@0fc3df9 scmd/tok/align.py:308-310, :327-329`).
- *Known: M6* (§4.0).
  - Suffixes are 3.04% and 3.08% of units, in 70.7% of rows.
  - Lean resolved 99% of them, to constants that are BASE dependencies only 1.8–2.4% of the time.
  - 69.6% of rows carry at least one resolved suffix constant outside their dependencies (M6
    `rows_with_frac`).
  - 885 distinct words cover 90% of occurrences, and 7,844 cover 99%.
- *The options.*
  - **(a) A suffix is a reference** to the constant Lean resolved, and BASE carries it.
    - BASE grows: +1 slot at p50, +7 at p90, +22 at p99, +72 at most.
    - Rows over k_max 208 go from 0 to 0.038%; rows over 64 from 1.28% to 2.21%.
    - The decoder prints the last name component (§5).
    - The pointer head then chooses `Iff.mp` against `Iff.mpr` by the slots' content, which is
      C1's selection over a presented set [x].
  - **(b) A closed class of suffix words.** It cannot fit: 885 words buy 90% coverage. Worse,
    a word such as `symm` denotes whichever constant the head's type selects, so a row for it
    memorises a name, which Art. 1(a) allows only for tactic names and declared ambient
    constants (CONST:128-129).
  - **(c) Spelling.** A names-free vocabulary has no rows to spell with.
- *Default.* (a). It is the only option compatible with a ~2k names-free vocabulary; without it,
  about 70% of rows cannot be written.
- *Closes by.*
  - A ruling amending Art. 3's boundary: field-notation constants are boundary, and Art. 1's
    instrument reads them.
  - Then a mini_C build measuring K, refusals and lengths (V2K §10 item 1). Instrument: **none**
    for the build; M6 is **ready** for the census; the `ref` table already holds every suffix's
    constant, with `first_piece = 0` (M `@0fc3df9 scmd/data/corpus_db.py:441-443`).

**Q3 [R]. How are labels encoded?**
- *Known.*
  - Labels are exempt from the boundary: a structure-instance field label, a match-pattern
    constructor and a case-alternative label are "syntax positions … and are never rewritten"
    (CONST:204-209).
  - v5c's audit counts 35,166 label references (REL:475).
  - M6's counts are in §4.0.
- *Default.*
  - A constructor or field label that Lean resolved becomes a reference, with BASE widened;
    its constants are inside Q2's widening figures.
  - A named argument, or an eliminator alternative's label, becomes the callee's canonical local
    (Q4).
  - Anything else refuses the row.
  - The 2,961 proof alternatives Lean did not resolve are the population to triage first. Each
    is either a label Lean does not record, such as a `using` eliminator's minor-premise name, or
    a catch-all pattern variable. The split is unmeasured.
- *Closes by.* A ruling on "never rewritten" under a names-free vocabulary, then the renamer's
  counts. Instrument: M6 **ready**; renamer **none**.

**Q4 [R/M]. How does a callee-bound name decode back to Lean?**
- *Known.*
  - [A4] rewrites a named argument `(x := …)` to the callee's canonical binder name, or refuses
    the row (NT:559-570). Named arguments are in 8.2% of proofs (NT:318).
  - But Lean resolves the name against the callee's **declared** binder names. The decoder must
    therefore map `x₂` back to `motive`, which needs the callee, and the callee is the head of
    an application that may be a pointer, a local or a term.
  - `using`-eliminator labels have the same shape.
- *Default.* The decoder finds the callee from the application head when it is a pointer, and
  the row is refused otherwise.
- *Closes by.* The REPL decode experiment below (Q16) on rows carrying named arguments; M6's
  `label_named_arg` counts size it. Instrument: **none**.

**Q5 [R]. [A1]–[A4].**
- *Known.* NT §7 (NT:521-570):
  - **[A1] Handles.** Namelessness costs 0.029–0.045 MRR on easy slates and gains 0.050 on
    BM25-hard ones (NT:197-199).
  - **[A2] `⟨c⟩`.** Stub slots would put 11–21% of rows over k_max (NT:256), and row-local
    identity adds ≤ 0.005 (NT:213).
  - **[A3] Full telescopes.** 69.84% of slot types are unfaithful (NT:280).
  - **[A4] The Art. 4 rules**, sized in NT:305-326.
- *Default.* Adopt all four as NT proposes. This proposal assumes them throughout.
- *Closes by.* Rulings. Only the training pair (Q25) says whether they prove more.

**Q6 [R]. The declared ambient list.**
- *Known.*
  - v5c declares `[inferInstance]` (FRZ:12-13).
  - `.ilean` does not record `inferInstanceAs` in `Subalgebra.isDomain := inferInstanceAs (…)`,
    which "Needs a ruling: add from a second source, refuse the row, or declare it" (MG:27).
  - Every declared constant is one spliced row (BENCH:134-137).
- *Default.* `[inferInstance]` only; rows that need `inferInstanceAs` are refused and counted.
- *Closes by.* A ruling (V2K D7).

**Q7 [R]. `⟨self⟩`.**
- *Known.*
  - A recursive proof names its own declaration, which is never a slot: 131 references in the
    proofs sampled (M6 `stream.proof.ref_base.self`), and 1,624 over the full corpus
    (REL:475).
  - The target stream no longer carries the name (GAP-M2-033).
- *Default.* One written row, decoded to the target's name.
- *Closes by.* A ruling; the alternative is to refuse those rows.

**Q8 [R]. Literals.**
- *Known.*
  - None occur in 60,000 v5c rows (M6).
  - TT's alphabet held `<str>` and `<char>` placeholders, so literals occur somewhere among the
    849,937 declarations TT lexed. Where, and how often, is unmeasured.
- *Default.* Refuse, `literal_unsupported`.
- *Closes by.* A ruling, and a count over the full shard.

### Encoding: measurements

**Q9 [M]. Scoped notation.**
- *Known.*
  - SYN lexed with the global table under `import Mathlib` + `import FinalCheck`: 1,159 reserved
    tokens (SYN:30-31). Single characters no global token matched were counted as 87
    scoped-notation characters (SYN:43).
  - Multi-character and letter-like scoped tokens were lexed as identifiers instead: `𝓞`
    (26,223 + 12,027), `ℍ` (4,582 + 2,179) and `SL` (≥ 2,590) in M6's sample.
  - Notation is syntax under Art. 2 (CONST:151-152).
- *Default.* Lex each declaration with its scope's token table, and give each scoped token a
  syntax row.
- *Closes by.* An M1 dump of the token table under each `open scoped` set, then an M6 re-count.
  Instrument: **partial** — `syntax_budget.py tokens` dumps the global table through the REPL.
  Cost: REPL minutes.

**Q10 [M]. Identifiers that are neither constants nor locals.**
- *Known.*
  - M6 counts as "local" whatever `.ilean` did not resolve and the lexer did not call syntax.
    That includes rcases pattern syntax: `rfl`, 7,424 times in the proofs sampled. It can also
    include option names, attribute names and tactic-configuration fields, which M6 does not
    separate.
  - Art. 4 decides local-ness "by the binder table, never by the spelling" (CONST:243-244).
- *Default.* Syntax where Lean's parser says so; otherwise refuse, `unresolved_identifier`.
- *Closes by.* The renamer's binder table, and an M6 re-count against it. Instrument: **none**.

**Q11 [M/R]. Local caps.**
- *Known.*
  - Locals per row reach 72 at p99; that is an upper bound. Universe parameters reach 5 at p99
    (NT:305-326).
  - Indices must be atomic and capped, with an overflow policy [lit] (KB:243-247).
- *Default.* 64 `x` rows, 64 `h` rows and 8 `u` rows; overflow refuses the row, about 1% at
  most.
- *Closes by.* The renamer's exact counts. Instrument: **none**.

**Q12 [M]. Layout.**
- *Known.* §3.2. M6: proofs use 26 widths and statements 29; one proof break exceeds 64. TT's
  streams use 42 widths (TTa), after clamping at 64 (TTtool:46, TTtool:76).
- *Default.* A row per width used, up to 64; anything wider refuses the row.
- *Closes by.* The widths counted on the v5d fit text. Instrument: M6 **ready**.

**Q13 [M]. Premises with no statement record.**
- *Known.*
  - 12–15% of drawn slots have no `.ilean` statement record (NT:229-231), and only 84.4% of BASE
    premises have one (SYN:81-82).
  - 3,899 v5c blocks were refused as unrenderable (REL:449).
  - Their bank renderings are printed types, whose references are not labelled.
- *Default.* Label the bank renderings' references from the kernel type (scmdb `type_refs`, NT's
  kernel cross-check); failing that, use `⟨c⟩` in slot types, which are read only.
- *Closes by.* A labelling pass over the bank (M1). Instrument: **none**.

**Q14 [M]. Characters the base cannot represent.**
- *Known.*
  - Under ms16k, 2,038 v5c blocks were refused for `<unk>` (REL:453).
  - Under a mathlib-counted alphabet, 42 FLT/P2M glyphs cost 236 rows (4.9%) of the benchmark's
    v5c sample (BENCH:197-200).
  - `limit_alphabet` silently turns every boundary into `<unk>` if a codec marker is dropped
    (GT:123-131).
- *Default.* In cst2k, names never reach the vocabulary, so a Fraktur local such as `𝔛` is a
  canonical index. Only notation and numeral characters can be unknown, and they refuse.
- *Closes by.* A character census over the v5d fit text. Instrument: **partial** (TT's `streams`).

### Decoding

**Q15 [R]. Hole order and arity.**
- *Known.* "A template's holes are filled by the following pointer/index tokens in order. The
  sampler must know each template's arity, which is a table of 2k integers" (TT:97-100). This is
  V2K's D4.
- *Default.* Left to right; the arity table is shipped in the card; the sampler masks a hole
  count that cannot close.
- *Closes by.* A ruling, plus the round-trip gate (§8 gate 1).

**Q16 [M]. Canonical spacing.**
- *Known.*
  - "A detokenizer needs spacing rules (`h.symm` vs `h .symm`, `f (x)`), and its output must
    re-elaborate in the REPL before any length here counts as a claim about Lean" (TT:101-103).
  - Whitespace is load-bearing in SCMD: the legacy whitespace split round-tripped 3.4% of
    multi-line `pp_type` strings (GT:199-204).
- *Default.* Join by rule (§5); a row whose canonical form fails to re-elaborate is refused and
  counted.
- *Closes by.* Detokenize a pinned sample and re-elaborate it through S3's verifier (§8 gate 4;
  V2K §10 item 2). Instrument: **none**. Host: REPL. Cost: minutes per 200 proofs.

**Q17 [M]. Layout after renaming.**
- *Known.* `↵n` carries absolute widths. A line aligned to a mid-line column of the line above
  moves when names change length.
- *Default.* Keep absolute widths; count failures in Q16's experiment. If they matter, encode
  those lines relative to their anchor column.
- *Closes by.* The same experiment. Instrument: **none**.

### Fitting

**Q18 [R]. The fit population.**
- *Known.*
  - V5B: "Which population the tokenizer serves is the decision, not a detail". A fit to v5b as
    trained, whose tokens are 91% FLT, matches ms16k only at about 21k entries on mathlib, while
    a balanced fit gains on every set at once (V5B:51-54).
  - M6 finds the streams differ by library too: suffixes per row are 2.23 for mathlib against
    7.78 for P2M.
  - This is V2K's D6.
- *Default.* The v5d view as trained, all sources, modules held out. Check it against a balanced
  fit on every held-out set before freezing.
- *Closes by.* A ruling, plus two fits and their held-out scores. Instrument: **ready**
  (`type_tok.py bpe`, about 5 min, once v5d streams exist).

**Q19 [M]. The merge budget and V.**
- *Known.*
  - TT's merge ladder: 256, 512 and 900 merges give 22%, 26% and 29% (TT:54-56).
  - The small-data literature puts the optimum near 2k [lit] (KB:128-136).
  - 988 of 2,025 rows carry 99% of tokens (CMP:98).
- *Default.* V = 2,048 with 780 merges.
- *Closes by.* A T2L ladder at 512, 780, 900 and 1,500 merges on v5d streams, scored on held-out
  modules. Instrument: **ready**.

**Q20 [R]. Rare closed-class rows.**
- *Known.*
  - Gowda's rule: take the largest V at which ≥ 95% of types occur ≥ 100 times [lit] (KB:66-68).
  - It is missed only by the base: 534 of 1,126 base rows occur fewer than 100 times, against 32
    of 899 merges, and together they carry 0.016% of tokens (CMP:93-99).
  - Rare tied output rows degrade the embedding [lit] (KB:33-36).
- *Default.* Exempt, because a closed class cannot shrink without spelling. Audit per-row update
  counts during the pilot.
- *Closes by.* A ruling; V2K §10 item 4 has the counts. Instrument: **partial**.

**Q21 [M]. Separate holes for constants and locals?**
- *Known.* "`P` does not distinguish constants from locals… unmeasured" (TT:104-105). Locals are
  72–75% of name heads (M6). This is V2K's D3.
- *Default.* One hole type.
- *Closes by.* A TT arm with two hole symbols, which only the renamer's classification can feed.
  Instrument: **partial**. Cost: CPU minutes.

**Q22 [M]. Binder groups and the flagship tail.**
- *Known.*
  - Top-level `{…}`/`[…]` binder groups are 14.7% of mathlib statement lexemes (TT:80-89).
  - [A3] adds more: a median 31 ms16k tokens where missing (NT:283).
  - Back-references save 2.8% on mathlib and 19.9% on P2M (TT:82).
  - The flagship tail "needs either a cap or a DAG encoding" (SYN:116-117). This is V2K's D8.
- *Default.* Render the binders and let templates absorb them; cap the tail by geometry; no
  back-references in v5d.
- *Closes by.* A T2L fit on [A3]-rendered slot types. Instrument: **partial**.

### Model and proving

**Q23 [T]. One joint table, or more?**
- *Known.*
  - A statement-only table gains about 1.5 points on types and costs 10 on proofs. "The lever is
    not *which text* the merges are fitted to; it is *what a merge may contain*" (TT:58-63).
  - Input and output embeddings reward capacity differently, which is unmeasured here
    (V5B:417-420). These are V2K's D9 and D15.
- *Default.* One joint table, tied.
- *Closes by.* A training arm. Instrument: **none**.

**Q24 [M]. R9's bands.**
- *Known.* `[S9]` bands the pointer mass at `[0.5, 2.0]` × `K/(V+K)` (M
  `scmd/model/heads.py:54`). That mass is 0.0303 at V = 2,048 and K = 64, and 0.0922 at
  K = 208 [d★].
- *Default.* Re-derive the bands before any run.
- *Closes by.* `pointer_mass` at initialisation on the cst2k tier. Instrument: **partial** (the
  function exists, M `scmd/model/heads.py:236-241`).

**Q25 [T]. Does any of this prove more?**
- *Known.* Nothing yet.
  - The pointing floors in NT are non-neural (NT:227-228).
  - The signature-channel campaign's lesson is that pointing gains need not become proofs
    (V2K; NT §2).
- *Test.* cst2k on v5d against ms16k on v5c, at equal geometry and budget, read on verified
  pass@32 (V2K §10 item 7; NT:579).
- *Closes by.* The training pair. Instrument: **none**. It needs §10 steps 1–7. Cost: about 1.5
  pilot-days per arm plus two builds.

## 10. Adoption path

| step | what | owner | depends on |
|---|---|---|---|
| 1 | Rulings Q1, Q2, Q3, Q5, Q6, Q8; push `463377e` (Art. 13) | maintainer | — |
| 2 | Renamer: binder tables, sorts, callee-canonical rewrite, `this`; per-scope token tables; suffix and label references in the database | M1 | 1 |
| 3 | The `cst2k` front end, symboliser and fit; card; `pure.py` parity; tests with negative controls (Art. 10, NC-9/NC-10) | M4 | 2 |
| 4 | Shard schema: slot-type references by constant id, widened dependency lists; assembly of handles and `⟨c⟩`; refusals itemised | M2 | 3 |
| 5 | Pre-register §8's gates as a stage block | maintainer | 3 |
| 6 | Build on mini_C: lengths, refusals, REPL decode (Q2, Q16, Q17) | M2/M1 | 4, 5 |
| 7 | Model: `VOCAB_SIZES`, the handle table, R9 bands, a tier | M3 | 6 |
| 8 | The matched training pair (Q25) | runs | 7 |

## 11. Risks

1. **A silent reference bug.** The front end joins text to Lean's references by offset. A suffix
   or handle naming the wrong slot raises nothing; target pointers were "the highest-risk silent
   bug" of v5c (REL:385-386).
2. **Refusals compound, and three are unmeasured.**
   - Measured: layout (1 break in 481,867), literals (0 of 60,000 rows), k_max after widening
     (0.038%).
   - Unmeasured: unresolved identifiers (Q10), label residue (Q3) and decode failures
     (Q16/Q17).
3. **Decoding is the fragile half.** Spacing, alignment, named arguments and arity all fail at
   the verifier, not at encode time.
4. **Every length here is an estimate** across three populations (§4.0), and none is a shard.
5. **Sources are fragile.**
   - Art. 13's commit is local.
   - CMP, KB and GT are untracked in other worktrees.
   - V5B is unpushed.

## 12. Sources

Line numbers refer to the file at the stated revision.

| alias | what | where | state |
|---|---|---|---|
| **M6** | this proposal's measurement, cited by JSON key | `doc/v5d-tokenizer-proposal-2026-09-29/inventory.json`; tool `tools/measure/stream_inventory.py` (sha `278706a8469d0a6f`), tests `tests/unit/test_stream_inventory.py` | this branch |
| **NT** | the nameless-types study, [A1]–[A4], M1–M5 | `doc/v5d-nameless-types-2026-09-29.md` (this branch, `c11a308`) | local |
| **V2K** | the vocabulary-2k conclusions, T1–T14, N1–N14, D1–D16 | `doc/vocab-2k-conclusions-2026-09-28.md` (this branch) | local |
| **CONST** | the corpus constitution, amendment rows 1–5 | `corpus/constitution` @ `463377e` : `doc/corpus-constitution.md` | **local only** (origin at `7c9928a`) |
| **TT**, **SYN**, **BENCH** | type templates; the syntax budget; small plain BPE | `tok/v5c-small-vocab` @ `3bcebbd` : `doc/type-tok-2026-09-25.md`, `doc/syntax-budget-2026-09-25.md`, `doc/tok-vocab-bench-v5c-2026-09-25.md` | pushed |
| **TTtool**, **SYNtool** | TT's and SYN's instruments | same ref : `tools/measure/type_tok.py`, `tools/measure/syntax_budget.py` | pushed |
| **TTa** | TT's alphabet and symbol map: 974 syntax lexemes, 87 scoped-notation characters, 42 layout widths, 19 numeral characters, 3 placeholders (classified here) | `/data/scmd/tok/type_tok_v1/alphabet.json` (sha256 `ebd58b93c807690d…`), `symbols.json` (`58ddbe705b9c552e…`) | node1 data |
| **REL** | the v5c release notes | `corpus/v5c-premise-boundary` @ `0fc3df9` : `doc/corpus-v5-releases.md` | pushed |
| **FRZ**, **MG**, **MAN** | the v5c freeze handoff; the v5c mini gate; the v5c shard manifest | `/data/scmd/handoff/v5c-freeze-2026-09-28.md`, `/data/scmd/handoff/v5c-mini-gate-2026-09-27.md`, `/data/scmd/shards/corpus_v5c/manifest.json` | node1 data |
| **V5B** | the corpus_v5b vocabulary study | `worktree-bridge-cse_014CamU76GWGL7zw8X3pW2cw` @ `99fc1dc` : `doc/vocab-size-study-2026-09-24.md` | not pushed |
| **CMP** | `COMPARISON.md`: v5b in 2,025-row units | `…/bridge-cse_01HXxywqLMCQGAzCZLL1UHZu/literature/scmd-architecture/COMPARISON.md` | untracked |
| **KB** | the tokenizer-geometry review | `…/bridge-cse_01HXxywqLMCQGAzCZLL1UHZu/literature/tokenizer-geometry/SYNTHESIS.md` | untracked |
| **GT** | GraphTokennizer's tokenizer grounding | `/home/maxbrain/GraphTokennizer/doc/tokenizer-grounding.md` | untracked |
| **S26**, **G** | the S26 tokenizer report; the gates | `reports/S26-M4-tokenizer.md`, `config/gates.toml` (this branch) | pushed |
| **M** | code; `@0fc3df9` marks the v5c freeze | this branch, or `corpus/v5c-premise-boundary` @ `0fc3df9` | pushed |

## Appendix A: reproduce M6

```bash
PY=(env PYTHONNOUSERSITE=1 ~/miniconda3/envs/scmd/bin/python)
S=(systemd-run --user --scope -q -p MemoryMax=30G ionice -c2 -n7)
"${S[@]}" "${PY[@]}" tools/measure/stream_inventory.py --out doc/v5d-tokenizer-proposal-2026-09-29
# about 90 s on node1; reads the v5c shard's prov, atlas.sqlite, names.txt, deps_ilean_v5c.jsonl,
# canon_v9/records.jsonl, and the lexer from tok/v5c-small-vocab
```

- **Determinism.** A same-seed re-run is identical apart from `elapsed_s` and `argv`.
- **Unit tests.** `tests/unit/test_stream_inventory.py` pins:
  - where a reference's suffix starts;
  - which position makes a name a label rather than a local;
  - that `rcases` alternatives, `n + 1` patterns and `have` binders stay locals;
  - how `_root_.` resolves;
  - how coverage breaks ties.

## Appendix B: the `[d★]` figures

Every `[d★]` figure is derived from M6's JSON and from two published ratios:
- TT's T2L-900 lengths, 0.703 for statements and 0.735 for proofs of the base (TT:45);
- CMP's target-unit ratios to ms16k, 0.52 and 0.65 (CMP:46-47).

The script:

```python
import json
d = json.load(open("doc/v5d-tokenizer-proposal-2026-09-29/inventory.json"))
S, P = d["stream"]["statement"], d["stream"]["proof"]
for n, s, tt, cmp, lay in (("stmt", S, 0.703, 0.52, d["statement_layout"]["breaks_per_tt_unit"]),
                           ("proof", P, 0.735, 0.65, 0.0)):
    ev, u = s["events"], s["tt_units"]
    heads = ev["ref"] + ev["local"] + ev["cap"]
    suf = s["suffix_pieces"] / u                      # +1 token per suffix (a `.P` template) or +2
    lo, hi = tt + lay + suf, tt + lay + 2 * suf
    print(n, "pointer share", ev["ref"] / heads,
          "with suffix pointers", (ev["ref"] + s["suffix_pieces"]) / (heads + s["suffix_pieces"]),
          "length vs base", (lo, hi), "vs ms16k", (cmp * lo / tt, cmp * hi / tt))
print("R9", {(V, K): K / (V + K) for V in (2048, 16384) for K in (64, 208)})
print("base", 8 + 42 + 19 + 974 + 87 + 136 + 1 + 1, "merges", 2048 - 1268)
```

Output (rounded):

| figure | statements | proofs |
|---|---:|---:|
| constant references as a share of name-like heads | 0.2469 | 0.2812 |
| … with suffix pointers | 0.2994 | 0.3386 |
| length as a fraction of the base | 0.771–0.802 | 0.766–0.797 |
| … as a fraction of ms16k | 0.571–0.593 | 0.677–0.705 |

- **R9.** `K/(V+K)` is 0.0303 at V = 2,048 and K = 64, and 0.0922 at K = 208. At V = 16,384 it
  is 0.00389 and 0.0125.
- **Base.** 1,268 rows, leaving 780 merges.
- **What the lengths include.** Suffixes (one or two tokens each) and statement layout (3.80% of
  units) are added to TT's measured ratios. They leave out [A3]'s telescopes, handles and the
  merges a refit would learn around suffixes. So they are bounds on direction, not a prediction.
