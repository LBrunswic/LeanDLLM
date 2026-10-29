# Lane renders: statements and concepts by structure

Read COMMON.md first. The maintainer's third reason against v5c was "concepts by name, not
structure": slots showed names or bare types. In this database every statement and every
constant's signature is the delaborated KERNEL type, with a span on each constant (`text/renders.jsonl`).
Measure, over ALL renders:
1. Status per form (`stmt`, `sig`): `exact`, `alpha*`, `defeq_inst`, `too_long`, `elab_error`,
   `inaccessible`, `mismatch`, `binder_info_mismatch`, and the ladder level used (L0..L3+). What
   share of statements is only `defeq_inst` (read back up to instances), and is that a problem for
   a reader? Look at 20 examples of each non-exact status.
2. Text quality: length distribution; renders containing `⋯`, `✝`, `sorry`, `@`, `↑` heavy
   coercion chains; universe noise; renders whose binders are not canonical.
3. Spans: does every constant node have a span or a recorded hidden reason (FORMAT.md)? Renders
   with zero spans; head spans whose text is not the constant's name (`render_heads_resolve` is
   checked by validate: confirm it independently on a sample).
4. Collapsed concepts: distinct constants whose `sig` render TEXT is identical. v5c had
   `Group`/`CommGroup`/`AddCommGroup` all as `: Type u_1 → Type u_1`. Count classes of identical
   texts among, say, classes/structures/definitions, and judge whether a model could tell them apart.
5. Faithfulness by hand: 40 `stmt` renders (seeded) against the source declaration: same
   proposition? anything lost (implicit arguments a reader needs, `variable`s, instance arguments)?
6. Article 12: for 20 random rows, query the depth-2 closure through the stored graph
   (`Database.closure`) and check it is sane and computed without Lean.

Your cap is `MemoryMax=8G` (not COMMON.md's 4G), one process at a time.
