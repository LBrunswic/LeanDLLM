# Block 1: the corpus v5e view for code-tree training (paths A and B)

*Analysis, not evidence.* Measured on node1, 2026-10-12, using ad hoc read-only scripts (`/tmp/pv/*.py`, not
committed). C1 must re-implement and re-measure them. No gate or `[m]` figure moves.

**Inputs:**

- the view `/data/scmd/shards/corpus_v5e_ml_view` (view_id `545a1e67…`, 178,717 examples);
- the trees `/data/scmd/data/x064/full-v2/laptop/full-stripon/` (7,278 files, 186,012 rows);
- `/data/scmd/data/x064/m1.json`;
- `tests/fixtures/eval_populations_v5e.json`.

**Method:**

- **Sample:** 2,002 rows (449 files in `random.Random(20261012)` order, at most 5 rows each).
- **Full pass:** every row (4 processes on cores 16–19, 72 CPU-s, 263 MB RSS).
- **Cross-check:** recounting slots gives 4,693, of which 3,289 are determined. Both equal m1.json.

## 1. Path A: the `scmd-tree/1` sidecar

### 1.1 Layout

The sidecar is a directory `tree/` beside the view, indexed by view example `i`; the 7,295 tree-only rows are excluded.
Ragged arrays use shard2's `<name>.i32`+`.off` (`scmd/data/view/shard2.py:9-12`). Positions are in pre-order.

| array | per | content |
|---|---|---|
| `const.i64` | example | copy of `examples/const.i64`, checked equal |
| `node.i32` | position | TreeLayout local id: constructor (top-K kind), `null/k`, choice atom, `⟨other/L⟩`, `⟨dotted/k⟩`, leaf marker |
| `parent.i32`, `child.u8` | position | parent position (−1 at the root); child index |
| `cls.u8` | position | constructor, list-head, choice-atom, local, global, self, word (field/label/config), literal, escape-head, escape-token |
| `val.i32` | position | cst2k id for local, word, literal and escape tokens; `HOLE_ID` for globals |
| `holes.i32` | global leaf | const id; must equal `examples/proof_holes` exactly |
| `rule.u8` | global leaf | which alignment rule matched (§1.3) |
| `slot.u16` | position | slot category, i.e. anchor kind plus folded path (`tools/measure/tree_census.py:113-131`), used by the legality mask and the PE |
| `tok.i32` | position, 2 ints | `[first, last)` of the node in the view's `proof` token stream (§1.4) |

Globals stay `HOLE` + const id, as in the view. `TreeAssembler` therefore reuses the factored-out `inject_const(c)`
(`scmd/data/view/assemble2.py:381-402`) on every load.

**Manifest fields:**

- `format`, `view_id`;
- sha256 of the view's `manifest.json`, `const.i64` and `proof_holes.i32`;
- the splits sha `50e6e397…` and the population sha `6d09b412…`;
- `tokenizer_id` `e0e67e4c…`;
- `tree_source_sha` (over the 7,278 files' sha256) and the printer commit `7121862`;
- `vocab_sha`, `K`, `determined_slots_sha`, `reinflate_sha`, `Ln_cap`, `code_sha`;
- rule counts, the refusal ledger, and canvas statistics.

### 1.2 Wrapper strip and the re-inflation table

**What is stripped:**

- `Term.paren`, unless a `Term.cdot` sits under it before any nested paren. The brackets are dropped and the inner
  term is lifted.
- `hygieneInfo`.
- An `optConfig` whose children are all empty.
- An empty `null` at a *determined* slot.

An empty `null` at a non-determined slot is a decision, so it stays as `null/0`.

In the 1,898 joined sample rows the strip removed:

| wrapper | instances | rows |
|---|---|---|
| parens | 2,436 | 761 |
| cdot-scoping parens (kept, not removed) | 22 | 19 |
| empty `optConfig` | 1,869 | 946 |
| `hygieneInfo` | 2,871 | 806 |

**The re-inflation table** is keyed by (kind, child index). It is fixed because only `group` and `inferInstanceAs`
vary in arity (m1.json `variable_arity_kinds`). Each entry is one of:

- `emit`;
- `atom:<spelling>` (a determined atom);
- `node:<kind>` (a determined node, auto-filled);
- `hygieneInfo`;
- `null/0`;
- `optConfig?` (insert the empty optConfig if absent).

The table is built from all 186,012 rows. `strip ∘ reinflate = identity` is checked in Python on every row; K6 stays
the Lean gate.

### 1.3 Join on `c`, and the global-leaf check

**Join coverage.** All 178,717 view rows have a tree row on `c` (186,012 − 178,717 = 7,295 tree-only). In the sample,
1,898 of 2,002 rows (94.8%) join.

**Global-leaf sequence.** Walk each ident leaf and each `fieldIdx` atom in document order. For each, take every
`refs` record that has `kind = term`, provenance `original`, and no binder flag, and whose span lies inside the leaf.
That gives the head plus any `identProj` field constants. Then:

- a `dotIdent` leaf also takes the record starting at its dot;
- an `auxlocal` use becomes ⟨self⟩;
- private names are normalised.

Notation-introduced constants (`synthetic` records, `termℝ`, `Real.termπ`, …) are never leaves and never view holes.

**Aligner.** A greedy one-pass match against `proof_holes`, with the view as the authority. Four rules apply. Counts
are rows in the full corpus:

| rule | in view | not in view |
|---|---|---|
| `fieldIdx_proj`: `.1`/`.2` resolved to a projection constant | 15,888 (8.9%) | 6 |
| `alt_label` (`\| zero =>`) | 65 | 2,175 |
| config / named argument (`+contextual`) | 412 | 724 |
| `view_resolved`: no ref, the view resolved it (aesop `add simp [x]`) | 652 | — |

**Result:**

| scope | strict | with rules | residual |
|---|---|---|---|
| sample (1,898) | 0.8957 | **0.99684** | 6 |
| full (178,717) | 0.89207 | **0.99796** | **364 (0.204%)** |
| test 1,000 | — | 998 | 2 (c 374580, 387732) |

**What the 364 residual rows are.** By tag: `exact` 300, `identProj` 50, `dotIdent` 12, other 2. They are pattern
constants: `rfl` in anonymous-constructor/rcases patterns (`anonymousCtor` is the commonest anchor, 145), struct-instance
LVals, `choice` nodes, and alt labels my anchor rule missed. These are rule gaps, not data defects.

### 1.4 Escapes and the byte↔token map

**The map is exact.** Decode the view's proof with each hole filled by the tree's own spelling of its ref span
(`Cst2k.decode`; drop the dot for `dotIdent`). The result is **byte-identical** to the tree row's proof text in 3,126
of 3,126 aligned rows (120 random files). So `tok` is exact under `token_ranges`' snap-outward rule
(`scmd/data/view/build2.py:104-117`).

**Escape payloads** are slices of the view's own tokens, holes included. No second encoder is involved.

**Escape rates:**

| K | rows with an escape | escape share of positions |
|---|---|---|
| 500 | 3,624 (2.03%), of which 32 are test targets | 0.47% |
| 1,000 | 417 (0.23%) | — |

### 1.5 Refusals become root escapes

**Ledger classes:**

- `no_tree_row` (0);
- `align:<tag>` (364);
- `respell_mismatch` (0 in the sample);
- `reinflate_not_identity`;
- `canvas_over_cap`;
- `local_not_canonical`;
- `word_not_in_vocab`;
- `literal_unencodable`.

**Proposal:** a refused row becomes a single root `⟨other/L⟩` carrying the view's own proof tokens. Both paths then
train the same 178,717 rows without touching path B's loader. This is the full fallback that
`doc/tree-proofs-spec.md` §1.2 asks for.

### 1.6 Splits and the test population

- **Splits.** `TreeSource` reads `splits.json` (`assignment_by_id`, keyed by const id) through the same Shard2, so the
  split is inherited by construction.
- **Population.** The fixture's 1,000 `const_ids` all have tree rows. The floor complement (881) depends only on the
  targets and the floor.
- **Refusal on mismatch.** `TreeSource` refuses on any view_id, `const`, splits or population sha mismatch.
- **Gold positive control.** It needs all 1,000 targets as non-escape trees. 998 qualify today, so the two aligner
  gaps must close before X-065.

### 1.7 Canvas size and Ln

**What a position is:**

- every kind node after the strip, determined nodes included;
- `null/k` heads;
- `null/0` at non-determined slots;
- choice atoms;
- ident leaves;
- literal characters;
- escapes, with the leaf count standing in as an estimate of span length.

K = 500, full corpus:

| | p50 | p90 | p99 | p99.9 | max | mean |
|---|---|---|---|---|---|---|
| positions | 22 | 110 | **387** | 622 | **835** | 46.12 |
| decisions (not determined) | 19 | 93 | 323 | 522 | 757 | 39.08 |
| flat proof tokens | 13 | 77 | 288 | 464 | 511 | 31.70 |
| positions, test 1,000 | 27 | 177 | 506 | — | 710 | 66.4 |

**Relative to the flat proof:** 1.455 positions and 1.233 decisions per flat token. M1's pruned figure is 1.294; the
paren strip accounts for the difference.

**`null/0` alone is 1,715,519 positions, 20.8% of the total.**

**Rows over each candidate cap:**

| cap | rows over | test targets over |
|---|---|---|
| 512 | 651 | 10 |
| 640 | 126 | 3 |
| 768 | 5 | 0 |
| 1024 | 0 | 0 |

**Proposal: `Ln` cap = 1024.** It refuses nothing and is a power-of-two bucket. It is a cap on the sampler's frontier,
not a fixed sampling canvas: a growing tree leaks no length.

## 2. Path B: the flat view, unchanged

**What `spans` holds.** The outermost non-container tactic steps. Code: `TACTIC_CONTAINERS` at `build2.py:65-67`,
`outermost()` plus `token_ranges` at `:455-463`, read at `assemble2.py:403-404`, carried at
`scmd/train/v5e.py:409-416,470`.

**Coverage over all 178,717 examples:**

- 97,480 examples (54.5%) carry spans: 55.5% of the print family and 50.6% of the term family. The rest are term-mode
  proofs.
- Spans per example: p50 2, p90 5, p99 11, max 35. 42.1% of span-bearing examples have exactly one span.
- Span length: p50 10, p90 34, p99 134, max 508 tokens.
- Spans cover 0.856 of the tokens in span-bearing examples. No span ends beyond `Ly`.

**What it misses: nesting.** In the 1,092 tactic rows of the sample there are 7,094 non-container tactic records but
only 3,084 outermost spans (**2.30×**). Steps inside `·`, `have … := by` and `<;>` are invisible.

**Consequences for the path B arms:**

- **`p_tac > 0` (X-071)** is config only (`scmd/model/noise.py:322-395`). It is all-or-nothing for 23% of examples
  (single span), and token-level for the 45.5% that have no spans.
- **Block-AR (X-070)** needs nothing new for fixed token blocks.
- **Flat repair (X-072)** can cut at outermost boundaries now. Nested cuts need nested spans.

**Optional additive sidecar `flatspans/`:** (first, last, depth, parent) per tactic step, built from the tree rows'
`tactics` records through the §1.4 map. The view itself does not change.

Aside: 48,818 proof tokens (0.86%) are runs of blank layout left by erased comments. Path A drops them; path B learns
them.

## 3. Open questions for the maintainer

1. Set the `Ln` cap at 1024 (no refusals) or 768 (5 rows root-escaped)?
2. `null/0` makes up 20.8% of positions. Should it be explicit or implicit-by-default? This is the largest lever on
   canvas size.
3. `fieldIdx` projections (8.9% of rows): the flat path emits a pointer (`.2` → `Iff.mpr`). Should the tree keep the
   literal (R1/R2 measured) or rewrite it to a pointer (matches B; R2 unmeasured)?
4. The view treats alt labels (65 in view, 2,175 not) and config items (412 in view, 724 not) inconsistently. Follow it
   per occurrence (my proposal), or normalise?
5. Residual misalignments: root escape (my proposal), or exclude from both paths?
6. Is `flatspans/` wanted for X-070 and X-072?

## 4. Experiment arms

The view itself needs none. Two candidate one-knob arms, both after X-065:

- **`tree_null0 = explicit | implicit`.** Overlaps with block 2 (vocabulary) and graph PE (i).
- **`span_source = outermost | nested`** for X-071 and X-070. Needs `flatspans/`; overlaps with X-071.

K = 500 vs 1,000 belongs to block 2.

## 5. Costs and kill conditions

**Cost:**

- *Measured:* the full-corpus parse, slot recount, alignment and canvas take 72 CPU-s. The respell check runs at about
  0.3 ms per row.
- *Estimate:* a full build (strip, reinflate identity, ids, writes) takes 5–10 CPU-minutes, i.e. 5–8× the measured
  pass.
- *Estimate:* disk is about 8.24M positions × 25 B ≈ 0.2 GB, against 135.6 MB for the view's `examples/`.

**Refuse to load** on any mismatch of view_id, `const`, splits sha or population sha.

**Kill the build** if any of these holds:

| condition | measured |
|---|---|
| root-escape share > 1% | 0.204% |
| respell byte-exact < 0.999 | 1.0 in the sample |
| `reinflate_not_identity` > 0.1% | — |
| any row over the `Ln` cap | 0 at 1024 |
| escape rows > 3% at the chosen K | 2.03% at 500 |

**Block X-065** until all 1,000 test targets are non-escape trees (998 now).
