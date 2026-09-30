## 6 · Fragility register (candidates)

### FR-1 · The assembly-side deps key
**Code:** `scmd/train/run.py:1164` (`deps_by_decl=load_deps(deps_path)`) feeding `scmd/data/dataset.py:159`.
**Holds:** each row's gold names, which are its ban set, its `Assembled.names` (the eval decoder) and
its sibling lookup. On v5c: 911 rows differ from the build's `(module, name)` record.
**Silent failure:** already present. 699 rows pass `assemble.py:183`'s count-only check with the
wrong names, and 1,440 true gold premises go unbanned.
**Guarded by:** `assemble.py:183`, which catches only the 212 length mismatches. `deps_sha` cannot:
same bytes, different key. `test_data_deps_by_module.py:85-137` never constructs the dataset. No test
crosses `from_host` with a multi-environment corpus.

### FR-2 · The drawable pool is typed-names-only
**Code:** `scmd/train/run.py:1066-1068` (`rests` over `premise_universe`) and `scmd/data/cli.py:176-181`,
against `scmd/data/build.py:655-671` (gold falls back to the bank).
**Holds:** whether a rendering form can mark gold. It does today, for 30.42% of gold slots.
**Silent failure:** any change that grows the untyped share of the boundary grows the gold-only form,
and no row moves. The share went 12.0% → 30.4% from v2 to v5c. Candidates: more structure or class
constants, a wider "** minus A" boundary, another library without `pp_type` records.
**Guarded by:** nothing. No separability measurement exists.

### FR-3 · K and slot geometry are schema constants, not shard fields
**Code:** `scmd/common/schemas.py:126` (`K_MAX = 64`), `:133` (`K_CHOICES`), `:123` (`LP = 80`); used at
`assemble.py:207-211`, `dataset.py:97, 120-124, 237-240, 281`, `dataset.py:214-234`.
**Holds:** which rows assemble (8,661 cannot), BASE size, and gold/distractor truncation parity.
**Silent failure:** two ways.
- Widening `K_CHOICES` without threading `k_max` into `collate` makes `a.premises[:k_max]` drop slots
  beyond 64 silently.
- Relaxing the reader's geometry check without threading `lp` into both `build_slot_tokens` and
  `ScmdDataset` gives P(gold | slot length 80) = 0.99.

**Guarded by:** `ShardGeometry.assert_current` (`shard.py:91-104`) alone. It is correct, and it is the
thing a v5c run will be tempted to switch off (every v5c instrument opens with `check_geometry=False`).

### FR-4 · `random` = uniform over drawable names, across libraries
**Code:** `scmd/data/distractors.py:484-488` with `PremisePools.build` (`:208-244`).
**Holds:** the `random` tier's composition, which is 73.0% foreign P2M on v5c, and the topic tell.
**Silent failure:** adding a library shifts the tier in proportion to its NAME count, which no gate
reads. P2M's per-file helpers dominate by count, not by relevance.
**Guarded by:** nothing. `[S43c]` has no tier-composition, library-mix or usability row. `[S7c]`'s 0.99
usability bar (`gates.toml:1602`) is corpus_v2's.

### FR-5 · Name-keyed type records under multi-environment names
**Code:** `scmd/data/cli.py:176-181` (`name not in types`: first record wins) and `:1280-1294`
(`_modules_of`: first record wins).
**Holds:** slot text for 591 duplicated premise names. 341 gold slots are currently wrong, and 3,209
rows' sibling module.
**Silent failure:** `records.jsonl` is an append log (WR-128). Re-ordering or re-appending records
changes which declaration a slot shows, with every count unchanged.
**Guarded by:** `records_sha` pins bytes, not semantics. Nothing compares a slot's text with the row's
own environment.

### FR-6 · The hard-negative fallback and its bound
**Code:** `scmd/data/inputs.py:315-325` (fallback to corpus_v2's cache) and `scmd/train/run.py:1224`
(`HARD_UNDRAWABLE_MAX = 0.01`).
**Holds:** whether a v5c run starts with a foreign cache. Today it refuses, at 4.80%.
**Silent failure:** if the bound is raised, or the v5c universe shrinks towards v2's, a v5c run would
draw `retrieval_hard` from lists built against corpus_v2's gold sets for 26.6% of its target names.
The provenance string records the fallback, but nothing gates on it.
**Guarded by:** the 1% bound, which fires. `test_data_hard_negatives.py:83` checks by AST that the
keyword is passed.

---

