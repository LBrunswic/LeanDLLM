# Proposal: the action vocabulary for code-tree training (block 2)

*Analysis, not evidence.* Nothing here is adopted, gated or `[m]`. Written 2026-10-12 on node1 for
Step 2 of `doc/tree-train/plan-2026-10-12.md`.

**Where the figures come from.**

- `m1` means `/data/scmd/data/x064/m1.json`.
- **probe** means a read-only CPU pass run on 2026-10-12 and not committed. It read
  `/data/scmd/data/x064/full-v2/raw`, which is `laptop/full-stripon`, with 186,012 rows.
  - It reuses `walk`, `null_index` and `ident_class` from `tools/measure/tree_census.py`
    (:113, :131, :175).
  - It is restricted to the 178,717 view rows.
  - The kind ranking and the legality table are fitted on the **161,461 rows that are train-side
    in both splits** (`/data/scmd/shards/corpus_v5e_ml_view/splits.json`). They are checked on the
    17,256 test-side rows (the **pool**) and on its `test1000` subset.
  - Wrappers follow M2b. `paren` is transparent, except around a term `·`, where it becomes the
    constructor `⟨cdot-paren⟩` (2,026 train occurrences, rank 96). `hygieneInfo` is dropped.
  - C1's `vocab.py` must re-derive every probe figure before it is quoted.

## 1. Path A: the tree alphabet

### 1.1 Constructors: K = 500 or 1,000

| | K = 500 | K = 1,000 | source |
|---|---|---|---|
| node occurrences covered, corpus | 0.998231 | 0.999854 | m1 |
| node occurrences covered, test1000, corpus ranking | 0.998147 | 0.999910 | probe |
| whole proofs covered, corpus / test1000 | 0.975 / 0.968 | 0.997 / 0.998 | m1 `coverage_rows_fully_covered_by_topK` |
| view rows needing ≥ 1 escape (all / test1000) | 3,566 (2.0%) / 33 | 312 (0.17%) / 4 | probe |
| escapes / lexemes inside them | 5,601 / 29,249 | 418 / 2,388 | probe |
| train occurrences of the K-th kind | 31 | 2 | probe |
| scoped kinds inside the top-K | 56 of 473 | 288 of 473 | m1 `scoped_kinds` |

- **Recommendation: K = 500**, a train-frequency floor of about 30 (505 kinds occur ≥ 30 times; 686
  occur ≥ 10, cst2k's `word_floor`). K = 1,000's extra rows are each seen 2–31 times in 161k
  proofs, so they would be nearly untrained; the escape covers that text with trained cst2k ids.
- **`⟨other/L⟩` escape.** The escaped subtree is emitted as a flat span of L cst2k ids, chained
  left to right. Proposed: exact L from 1 to 32, refusing any row with a longer escape.
  - 98.79% of escapes have ≤ 32 lexemes; the maximum is 140 (probe). At most 68 escapes would be
    refused, which is ≤ 0.04% of rows. *Estimate: lexemes are a stand-in for cst2k ids.*
  - Escapes are mostly notation. 2,423 of the 5,601 are scoped kinds, and 346 of the 695 escaped
    kinds are scoped. A span must be encoded under its declaration's open scopes
    (`symbolise(kind="proof", scopes=…)`).
- **`choice` nodes** (Lean's ambiguity node): there are 1,741 in view rows (probe). The proposal is
  to collapse each to its first alternative, with K6 checking that the round trip holds. It should
  not become a constructor.

### 1.2 Lists: `null/k`

Coverage of child counts, pooled over the 302 variable-length `null` slots (probe):

| ≤ 8 | ≤ 16 | ≤ 32 | max |
|---|---|---|---|
| 0.98553 | 0.99777 | 0.99986 | 93 |

m1's top 60 of its 328 slots give 0.98680 / 0.99770 / 0.99978.

Rows holding a list longer than 16 children: train 2.65%, test1000 5.4%. Longer than 32: 0.14% and
0.3%.

**Proposal: exact `null/0` … `null/32`, plus `null/more`.** `null/more` covers the first 32 children
and continues the list in a sibling chunk, which the printer splices.

- Lengths count children, separators included. This matches M1's `null/{len}`.
- No coarse buckets. A bucket leaves the exact length to a second decision.

### 1.3 The four choice atoms

The four slots hold seven spellings: `↦`/`=>`, `:`/`|`/`.`, and `,`/`;` (m1 `choice_atom_slots`).
**All seven are already cst2k syntax rows** (probe). The proposal is to emit them as cst2k ids,
masked per slot, which adds no new rows.

### 1.4 Leaves

| class | free leaves | emitted as | ids | probe check |
|---|---|---|---|---|
| local | 1,031,707 | a cst2k local row (`x₀…h₆₃`, `this`, machine names) | 1 | 799,025 of 799,032 map to a row; the 7 misses are dotted locals the census mis-classed |
| global | 738,832 | pointer `V_out+j`, core, or `⟨self⟩` through `inject_const` (assemble2 :381-402) | 1 | the sequence must equal `proof_holes` (a C1 test) |
| field projection | 153,174 | `⟨dotted/k⟩`, then k pieces | 1 + k | see below |
| numeral / `fieldIdx` | 94,682 | `⟨num/k⟩`, then one `n0–n9` or `n.` per character | 1 + k | 70,112 of 70,407 are 1 character, max 12, no non-digits; `'100'` encodes to 3 base ids |
| other (named argument, universe, aesop feature, simp set) | 19,459 | an `s`-word row | 1 | 11,934 match by string and 1,808 do not, e.g. `x₀`, `Nonempty` |

Free-leaf counts are m1 `all.ident_classes` and `all.atoms`.

- **Field projections.** k is 2 for 100,827 leaves, 3 for 18,548, 4 for 1,813, ≥ 5 for 161 and 1
  for 3,332. The head of a dotted leaf is a local or a pointer. cst2k turns each suffix piece into a
  HOLE (`symbols.py:10`), so the suffix pieces are pointers or core, and `h₀.1` ends in numeral
  characters.
- **`<unk>` is impossible.** `Cst2k.encode` raises `EncodeRefusal` instead
  (`tokenizer.py:214`), and every view row encoded. String, character and name literals are refused
  upstream (`lex.py:35`), and none occur.
- **What the 1,808 misses mean.** They are census mis-classifications, not encoding gaps. So
  **`leaves.py` must join tree leaves to ids by aligning spans with `Cst2k.id_offsets`**, never by
  string and never by `ident_class`.

### 1.5 Per-slot legality table

A slot is (nearest non-`null` ancestor kind, folded child index), as in `tree_census` :131.

**A purely empirical table is not a safe mask** (probe, K = 500):

- Fitted on train, it has 2,024 slots and 10,832 (slot, action) pairs, up to 198 at
  `app` argument 0.
- It **forbids gold in 23 of the test1000 proofs and in 383 of the 17,256 pool proofs (2.2%)**.
  Almost all of these are a known kind at a slot it never filled in train, such as `⊗ₜ` under `*`.

**Proposed: category closure.**

- A slot that admits any `term`, `tactic` or `conv` kind admits the whole category plus the escape.
- A term slot also admits identifier and literal leaves.
- An optional seen present may also be absent (`null/0`).
- `*_aux` kinds stay exact.

| K | slots | entries | **auto-filled (single constructor)** | gold forbidden, test1000 | gold forbidden, pool |
|---|---|---|---|---|---|
| 500 | 2,024 | 3,996 | **1,104 (54.5%)** | 2 | 25 (0.14%) |
| 1,000 | 3,538 | 6,772 | 2,011 | 2 | 45 |

The residue is notation-argument slots seen only with identifiers; for example `«termGal(_/_)»` never
held an `app`. Lean's grammar, meaning each parser argument's category, is the right source.
Corpus closure is a stopgap.

### 1.6 Decisions per proof after auto-fill

Probe, K = 500, closed mask:

| population | mean | p50 | p90 | per cst2k token | records auto-filled |
|---|---|---|---|---|---|
| train, 1 in 25 (n = 6,465) | 38.9 | 17 | 96 | 1.264 | 36.5% |
| test1000 | 58.3 | 21 | 162 | 1.241 | 35.0% |

- 72% of decisions are structural and 28% are leaves.
- Escape spans are 0.6% of decisions at K = 500 and 0.06% at K = 1,000.
- K does not change the decision count.
- Compare m1's pruned figure of 1.2944 (`decisions_vs_tokens`).

### 1.7 `TreeLayout` and R9

**Id layout.** `IdLayout` is untouched, and `cons_base = overflow_id + 1`.

| part | rows at K = 500 |
|---|---|
| kinds (`⟨cdot-paren⟩` included) | 500 |
| `null/0…32` and `null/more` | 34 |
| `⟨other/1…32⟩` | 32 |
| `⟨dotted/1…8⟩` | 8 |
| `⟨num/1…12⟩` | 12 |
| choice atoms (cst2k ids) | 0 |
| **n_cons** | **586** |

At K = 1,000, n_cons is 1,086. `proposal-arch.md` assumes about 540; Step 3 must reconcile the two.

**Effect on R9's band.** The output softmax is `[V_out ; K ; n_cons]`. Unmasked, the exchangeable
point K/(V_out+K+n_cons) falls only modestly. For the `none` arm at K = 128 it moves from 0.0476
to 0.0391. **The mask is what moves it.**

- At the 54.5% of slots that are auto-filled, and at tactic and aux slots, the pointer is illegal.
- At a term slot about 432 non-pointer rows are legal: 236 term kinds, 32 + 12 + 8 escape/num/dotted
  rows, about 143 local rows, `⟨self⟩`, and core. The exchangeable point there is about 0.23.
  *Estimate.*

**Proposal: state R9 in tree mode only at positions where a global leaf is legal, after the mask.**

- Measure it per position against K/(L_legal + K), where L_legal is the number of legal non-pointer
  rows at that position.
- Keep the band at 0.5–2.0 (`gates.toml`:2131-2132). It stays report-only until the maintainer
  re-states it.
- Calibrate on masked logits (`_calibrate_pointer`, `scmd.py`:932). Calibrating against the
  unmasked point would set the gate bias about 5× low.

**Tied or untied.** The vocabulary logits are tied to `encoder.emb` today (`scmd.py`:1162).
Constructors never appear in encoder streams, so tying means one `tree_cons` table that serves as
both the decoder input row and the output row. That is 586 × 512 = 0.30M parameters, 0.63% of
47.49M. **Recommendation: tied, with no arm.** `proposal-graph.md`'s `tree_parent` must read the
same table.

## 2. Path B (flat cst2k)

M0 (`m0.json`, `seeds.*.settings`) shows what removes decode errors:

| setting | decode errors | residual syntax errors |
|---|---|---|
| `seq` | 0.016 / 0.028 | |
| `l1` | **0.0** | |
| `l1seq` | **0.0** | 0.114 / 0.140, nearly all parse errors |

The l1 sampler mask already removes every template decode error, so a template-free alphabet would
fix nothing that has been measured. **Do not amend cst2k.**

An l1-masked training loss could be its own arm, but it should come after a CPU instrument: measure
the probability mass the `none` e100 model puts on l1-illegal ids at gold positions. If that mass is
below 1%, there should be no arm.

## 3. Open questions for the maintainer

1. **K = 500 or 1,000.** The recommendation is 500, a floor of about 30 train occurrences.
2. **Scoped notation.** There are 473 scoped kinds, 56 of them in the top 500, and they account for
   43% of escapes. Is escaping them acceptable, or should scoped kinds get a per-module block?
3. **Escape policy.** Either cap L at 32 and refuse longer rows (≤ 0.04%), or raise the cap.
4. **Legality source.** Corpus closure forbids gold in 0.14% of the pool. A Lean grammar dump needs
   a new Lean-side mode. Should the mask be hard or soft until that dump exists?
5. **`choice` nodes.** Should each collapse to its first alternative?
6. **Long lists.** Use `null/more` chunks, or escape lists longer than 32 children?
7. **R9.** Should it be re-stated per position after the mask?

## 4. Experiment arms implied

| knob | GPU arm? | how to decide |
|---|---|---|
| K = 500 vs 1,000 | **No** (a pilot costs 2.0–2.7 days, [S43f]; 3.3% of rows do not justify it) | CPU instrument: escape rows, held-out legality, K6/gold round trip for both. Choose 1,000 only if K = 500 escapes in > 5% of test1000 rows or escape round trips fall below 0.99. |
| legality mask in the loss, on vs off | Only as an ablation of X-066, and only if X-066 is positive | — |
| tied vs untied constructors | No | — |
| path B l1-masked loss | Not until the instrument in §2 runs | — |

## 5. Costs and kill conditions

**Cost.** CPU only: the probe took 26 s wall, 82 CPU-s for 186k rows on 4 cores. No GPU.

**Kill and refusal conditions** (report-only):

- **V1.** The closed mask forbids any **train** gold proof: that is a bug. If it forbids more than
  0.5% of the held-out pool, the mask becomes soft (a logit prior).
- **V2.** Escapes appear in more than 5% of test1000 rows, or escape spans exceed 2% of decisions:
  raise K.
- **V3.** Tree leaves fail to align with `id_offsets`, or the global-leaf sequence differs from
  `proof_holes`: refuse the row. Above 1% of rows, stop C1.
- **V4.** A trained model emits escapes at more than twice gold's rate, which means the escape has
  become a shortcut.
- **V5.** After calibration, pointer mass at positions where a global is legal falls outside the
  band.
- **V6.** K6's re-inflation of stripped trees (`paren`, `hygieneInfo`, `choice`) is below 0.99.
