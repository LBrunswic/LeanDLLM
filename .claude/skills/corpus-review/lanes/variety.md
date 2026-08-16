# Lane: example variety

You are auditing **one aspect** of the SCMD Lean corpus: whether its examples are varied enough to
learn from, and where they are not. You do not fix anything and you do not write into `reports/`.

**Substitute before dispatch:** `<CORPUS>` = shard name (e.g. `corpus_v2`), `<CORPUS_ID>` = its id
from `manifest.json`. Every figure you report names the corpus it is of.

## The question you own

Is `<CORPUS>` *diverse*, and along which axes is it not? Variety here is not an aesthetic property —
it decides what a masked-diffusion model can learn and how `pass@k` should be read. Specifically:

- **Length** — target, proof and premise-rest distributions against their budgets `Lt = 128`,
  `Ly = 384`, `Lp = 80` (of which `NAME_LP = 8`, so the premise rest is capped at 72).
- **Subject and provenance** — spread over modules, namespaces and (for a multi-library corpus)
  source libraries. A corpus that is 95% one namespace is a different object from one that is not.
- **Proof style** — tactic vs term proofs, one-tactic proofs, the automation tail (`simp`, `aesop`,
  `norm_num`, `decide`), structured `·`/`case` proofs.
- **Citation demand** — how many premises a proof actually needs, and how concentrated the cited
  premise universe is.
- **Degenerate and near-degenerate rows** — zero-gold rows, one-token proofs, rows whose proof is a
  single automation call, and templated/machine-generated families that inflate a count without
  adding variety.

## Already measured — cite, do not recompute

`doc/lean-dataset-review.md` §2 and §3 carry these for `corpus_v2` (`9831f3a0501bc66a`), each from a
committed instrument with a fixture:

- proof length: mean 25.59, **p50 = 11**, p90 63, max 384; **live fraction of `Ly` = 6.7%**
- target: mean 32.47, p50 29, live 25.4%; premise rest: mean 23.39, live 32.5%
- the `Ly` ladder: truncation 3.65% at 128, 0.74% at 256, 0% at 384
- citation demand: **49.02% of premises cited exactly once**, top-64 share 8.07%, Gini 0.634,
  max deps on one theorem **55** against `K_MAX = 64` — so `K_MAX` never truncates a gold set
- **60,746 rows (31.50%) have zero gold slots**, of which 13,926 have no deps record at all
  (GAP-RUNS-009) and 46,820 are genuinely zero-dependency proofs

Your job is what these do **not** cover. Do not re-derive them; quote them and move on.

## Where variety is currently unmeasured — the real work

1. **Subject spread.** Nothing reports the distribution of rows over mathlib's top-level namespaces
   or over files. `decls.txt` gives one full name per row; the namespace is the name minus its
   **last** component (a dotted declaration name opens its own namespace — see below).
2. **Proof-style spread.** `records.jsonl` decl rows carry `has_tactic_proof`, `keyword`, `n_spans`
   and per-span `kind`. Nothing aggregates them. A corpus whose proofs are 60% single-tactic is a
   different training problem from one whose proofs are structured.
3. **Templated families.** GAP-M2-016 (`open-measured-at-S21d`) records that `[S19]`'s admission bar
   is a **lexical declaration count** and cannot tell 3,642 real proofs from 11 templates
   instantiated thousands of times. Two detectors are recorded as catching all three generated
   sources: **median file size**, and **more than four files over 256 KB**. For a multi-library
   corpus this is the highest-value variety question there is.
4. **Near-identical statement families** *within* the training side (as distinct from across the
   train/test boundary, which is the `splits` lane's).

## Instruments

| pass | what it gives | cost |
|---|---|---|
| `python tools/measure/corpus_shape.py --shard <CORPUS>` | length distributions, `Ly` ladder, strata, truncation | **seconds** (reads offset arrays only) |
| `python tools/measure/premise_frequency.py --top 200` | citation head/tail, `K_MAX` headroom, zero-gold decomposition | ~30 s |
| `python -m scmd.lean.cli corpus-summary` | re-derives S2's headline rows from `records.jsonl` | minutes, no Lean |
| `python -m scmd.lean.cli deps-summary` | re-derives S3's rows from `deps.jsonl` | minutes, no Lean |
| `ShardReader` + `decls.txt` | anything namespace- or name-shaped | seconds |

`tools/measure/` passes are structurally incapable of writing into a stage directory, so none of
them can satisfy or disturb a gate. Read `tools/measure/corpus_shape.py`'s docstring before writing
any new pass — it is the template.

## Traps specific to this lane

- **`np.add.reduceat` mishandles empty groups**, and 31.5% of rows are empty in `premise_len`. The
  first draft of `corpus_shape.py` reported 13,717 truncated-slot rows against the true 11,308.
  Difference a cumulative sum at the offsets instead.
- **`ARRAYS` in `scmd/data/shard.py:40` names five arrays and only four exist on disk** — there is
  no `dep_index.u16`. Use `ShardReader`, or open `target`/`proof`/`premise`/`premise_len` explicitly.
- **A dotted declaration NAME opens its own namespace.** `namespace_of` is the full name minus its
  **last** component, not minus the source name — 16.2% of mathlib declarations write part of the
  namespace into the name, and getting this backwards mis-buckets all of them.
- **`decls.txt` has 9 duplicate names** over corpus_v2's 192,836 rows. Any `{name: row}` map silently
  loses rows. Index positionally.
- **A count is not variety.** `[S19]` admits a source on 100 usable proof declarations; three
  admitted sources are largely machine-generated. Report bytes-per-theorem and median file size
  beside any declaration count.
- **`records.jsonl` has two different `file` keys**: the row-level one is relative to the package
  root, the decl-level one is absolute.

## What to return

For each finding, all three roots:

- **(a) measurement** — the number, the instrument, the `corpus_id`
- **(b) code** — the `file:line` that *causes* the property, not the one that reports it
- **(c) warrant** — the gate, whitepaper section or reference that says it should hold, **or an
  explicit statement that nothing does**

Report **positives with the same rigour as defects** — "`K_MAX` never binds, max 55 against 64" is a
finding. Flag anything that looks like a *fragility-register* candidate: a line of code whose change
would alter a variety property with no error and no failing test.

Return: findings (positive and negative), fragility candidates, and an explicit list of what you did
**not** measure and why.
