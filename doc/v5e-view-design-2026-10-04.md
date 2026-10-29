# corpus v5e view: the example contract (design, 2026-10-04)

**What this fixes.** It fixes one contract shared by the three pieces Phase 5 and Phase 6 build in
parallel:
- the view builder (`scmd/data/view/`, the shard `scmd-view/2`);
- the `cst2k` tokenizer (`scmd/tok/cst/`);
- the model (`scmd/model/`, branch `corpus/v5e-model`).

**What it does not do.** It decides nothing the maintainer has not ruled or adopted as a provisional
default (plan `please-take-over-corpus-agile-ocean.md`, "Decisions in force"). The open parameters
are marked **[open]**, with the experiment that sets each one.

Sources:
- the rulings of 2026-10-03: Q1, the kernel term is the statement of record; Q2, the L0 print only,
  and names are never served;
- the provisional defaults D1–D13 and Q3–Q7;
- `doc/v5d-tokenizer-proposal-2026-09-29.md` (cst2k), `doc/v5d-nameless-types-2026-09-29.md`;
- the v5e ancestor study (E1–E4, `doc/v5e-ancestor-study-2026-10-04.md`);
- scmd-bench `docs/FORMAT.md` (scmdb/5, Phase B).

## 1. The database a view reads

A v5e view reads one scmdb/5 database (a release, `RELEASE.json`-bound) with these features:
- `premise_rule_v3`: a row's premises keep the equation lemmas its proof cites; `equations` and
  `unfolds` are on the row;
- `relations`: `relations/equations.jsonl` (definition → its equation lemmas) and
  `relations/aliases.jsonl`;
- `text_layer`: the L0 print of every constant, with its verdict and spans; each row's canonical
  proof text with its reference spans;
- `row_check_kernel` (Phase B): every `ok` row's proof was checked against the stored kernel type;
- `eqns` (Phase B): every definition the target theory uses has equation lemmas, generated where no
  olean held them (`generated: true`).

Until the Phase B (4B) database exists, the view is developed against the v5e-mathlibonly 4A release
(`b0e240dc…`, on node1 at `/data/scmd/scratch/v5e/ml/release`). It has neither `row_check_kernel`
nor `eqns`. A builder must read the features and REFUSE a configuration that needs a feature the
database lacks, never fall back silently.

## 2. One example

An example is one served row: a target theorem T with an `ok` text row.

| part | content | notes |
|---|---|---|
| **target** | T's statement, read whole | print family: the L0 print, if its verdict is `exact`, `alpha` or `alpha_univ` (D10). Otherwise term family: the kernel statement as a `dag_backref` s-expression with canonical binder names and a `%colon` marker at the header split (`after_colon`). Either way every constant is an index token (§4) or a core token. |
| **W** | the proof's denoting spans, as constants (VIEW-19 fixed in `ddeae85`) | the gold write-set; W ⊆ BASE ∪ core ∪ A must hold for 1.0 of rows (Article 14) |
| **BASE** | gold slots, W \ core(arm), plus distractors | distractors are matched to gold on role and length and, by default, drawn in proportion to gold popularity (F); a retrieval-hard tier is built and reported, not used by default (E3b; proposed, awaiting a ruling) |
| **context** | `cutoff_v1(target, BASE, core)`: rows shown so the target and the slots can be read | never sees the proof or W (NC-20). Proposed default, SYM-total@64: the target is one more row, and 64 depth-1 rows are dealt round-robin over {target} ∪ BASE. Target-first budgets leak gold (within-example AUC 0.869 at 16 under F); SYM-total@64 under F is the only measured cell under 0.55 that also keeps the target's depth-1 rows (E3b, a post-hoc pick, awaiting a ruling) |
| **companions** | each shown definition's equation lemmas; each shown structure's constructors, at most 8 | they travel with every shown row (gold, distractor or context) inside that row's slot, so they are no gold tell (D4) |
| **proof** | the database's canonical proof text | each denoting hole is a POINTER (a gold slot), a CORE token, or `⟨self⟩`; labels and named arguments come from the declared vocabulary (D6) |

A slot is `[its own index token] + its row's view + its companions`, with a row-kind ROLE (§5). A
slot's view is the L0 print if faithful, else the term s-expression, as for the target.

## 3. Streams and the tokenizer (cst2k)

The tokenizer turns the database's text into ids. It never sees a name: the builder hands it each
text with its reference spans resolved to constant ids, and its locals resolved by the canonical
rename. The interface, which the tokenizer owns and the builder calls:

```python
tok = Cst2k.load(card_dir)                     # V, base symbol classes, merges, arity table, CARD.json
sym = tok.symbolise(text, refs, locals)        # lex (Lean's lexer, the declaration's token table),
                                               # classify, base symbols; a reference is a HOLE
                                               # carrying its constant id
ids, holes = tok.encode(sym)                   # merged ids in [0, V); `holes` = [(position, const_id)],
                                               # filled at assembly (§4)
text = tok.decode(ids, filled)                 # the inverse; `filled` names each hole
```

**Before the merges are fit**, `Cst2k.base()` encodes with one id per base symbol. The builder runs
on it end to end (`build --stage symbols`). The merges are then fit on the train split's symbol
streams, and the view is rebuilt (`--stage encode`). The `view_id` folds the `tokenizer_id`.

**V** follows the pre-registered rule: 2,048, or 2,560 if the base exceeds 1,536 rows. Specials
(ids 0–7), layout, numeral characters, syntax lexemes, scoped-notation characters, local indices,
`⟨self⟩` and the declared ambient rows are in V. Pointers, core tokens, index tokens and `⟨c⟩` are
not.

## 4. Ids, per load

The model's id space, static per model (`k_max` = its most slots, `H` = `index_pool`):

| ids | what | written / read |
|---|---|---|
| `[0, V)` | cst2k's vocabulary | both |
| `[V, V + n_core)` | CORE tokens, one per constant of the arm's named core (D7) | both |
| `[V_out, V_out + k_max)`, `V_out = V + n_core` | POINTERS: slot j is `V_out + j` | written in the proof, read as decoder input |
| `[V_out + k_max, V_out + k_max + H)` | INDEX tokens η₀…η_{H−1} | read only: target and slot views |
| `V_out + k_max + H` | `⟨c⟩`, an overflow index | read only |

**Assembly, per load** (`assemble2.py`):
1. Draw the slot order (a permutation of BASE ∪ context), the K bucket (16/32/64/128) and the
   injection π from the example's constants to `[0, H)`. π is uniform and drawn on its own RNG
   stream, seeded by (load seed, example).
2. Fill each hole:
   - in the proof: a pointer to its slot, a core token, or `⟨self⟩`;
   - in the target and in slot views: the index token `η_π(c)`, or a core token.
   A constant in no slot still gets its index (unanchored). `⟨c⟩` is used only when the example has
   more than H distinct constants, and never for a shown constant (NC-18).
3. Emit `slot_handle[j] = π(c_j)` and `premise_role[j]`.

The three D7 arms share one shard. Their core lists are `config/views/cores/{none,lean_core,top100}.json`,
resolved at assembly. A core constant is a core token everywhere and never a slot.

## 5. Roles

A slot's ROLE is its row KIND. It is never gold, distractor or context status, which would be a gold
tell. The role ids reserve 0 for padding and 1 for the target stream, the model's convention
(`corpus/v5e-model`, 2026-10-04):

| id | role |
|---|---|
| 0 | pad |
| 1 | the target stream |
| 2 | theorem |
| 3 | definition |
| 4 | structure or inductive |
| 5 | class |
| 6 | constructor |
| 7 | projection |
| 8 | instance |
| 9 | axiom or opaque |
| 10 | other |

That makes `n_roles = 11`. (This document's first version listed ten roles with the target at 0. It
was corrected the same day, before either side shipped.)

## 6. The batch the model reads (collate)

The tensors are today's, plus two:

| tensor | shape | meaning |
|---|---|---|
| `target`, `target_mask` | (B, Lt) | ids per §4; `Lt = 256` at the pilot |
| `premise`, `premise_len`, `premise_mask` | (B, K, Lp), (B, K), (B, K) | slot views, each starting with its own index token |
| `premise_role` | (B, K) | §5; role 0 for padded slots |
| `slot_handle` | (B, K) | `π(c_j)` in `[0, H)`, −1 for padding |
| `proof`, `proof_mask` | (B, Ly) | ids per §4: tokens, core, pointers `< V_out + K` |

## 7. Verification

A sampled proof is decoded back to Lean text: pointers become their constants' names, core tokens
theirs, locals their canonical names, `⟨self⟩` the target's. Labels follow the database's rules
(VIEW-01's field-position fix, `481cefc`). The text is checked by scmd-bench `rowcheck` in KERNEL
mode (`scmdb/rowcheck.py`, `"mode": "kernel"`, the default from `ae1a1b8`): the proof is elaborated
against the row's STORED kernel type, injected into the header. A view's statement text is
therefore never re-elaborated. The statement is the kernel term (Q1), and its fidelity is the
identity verdict (D10), which the view gates separately. `scmd/lean/v5e_verify.py` wraps it (only
`scmd/lean/` talks to Lean).

## 8. Open parameters, and what sets them

| parameter | default until set | set by |
|---|---|---|
| cutoff_v1's budget and symmetry | SYM-total@64 (proposed, E3b) | the maintainer's ruling; the [S43e] tell gate (folded ≤ 0.55) on the built view |
| distractor draw | F, popularity-matched (proposed, E3b) | the maintainer's ruling; the retrieval-hard tier once popularity-weighted |
| H | 512 | D1's rule: smallest power of two ≥ 400 with overflow ≤ 0.1% of examples |
| V | 2,048 | cst2k's base count (§3) |
| the definitional bucket (D5) and the opaque policy (G7) | proposed: shown definitions transparent; per-row needs recorded (E4: 67% of rows need a shown body) | the maintainer's ruling (G7); `OPAQUE.jsonl` (4C) |
| leancore's list | — | D7's arm definition, committed under `config/views/cores/` before [S43f] |
