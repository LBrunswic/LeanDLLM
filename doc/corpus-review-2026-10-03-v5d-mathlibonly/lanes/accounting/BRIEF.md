# Lane accounting: what is in, what is out, and why; the kernel layer

Read COMMON.md first.
1. Coverage. Every database row is a target `theorem` (`rows.jsonl`); exclusions are in
   `exclusions.jsonl` with reasons. Count rows and exclusions by reason. Independently, count the
   `theorem`/`lemma` declarations in the 8,311 Mathlib sources (a crude source grep is fine as a
   cross-check, say how crude) and reconcile with rows + exclusions + not-written twins.
2. Text statuses (`text/rows.jsonl`): `ok`, `refused` (with `check` and `tags`), `not_written`,
   `elab_failed`, `not_elaborated`. Counts, and per refusal reason 20 examples you READ and judge:
   is the refusal right (the row genuinely cannot stand alone), or is it a builder bug? In
   particular `elab_error`, `uses_local_notation`, `no_render`, `aux_proof_not_standalone`,
   `no_split`, `mismatch`. Which Mathlib areas lose the most rows?
   `not_written` is the largest non-`ok` class (67,276 of 254,161 rows, 26.5%; MANIFEST `text.rows`):
   break it down by mechanism (`to_additive` twins, `@[simps]`/`@[reassoc]`/`@[elementwise]`
   lemmas, `deriving`, structure-generated lemmas, …) with examples, and look hard for any theorem
   the author DID write in the source that landed in `not_written` (that would be a builder bug).
   Also say what the 61 `elab_failed` rows are.
3. The one module that failed elaboration (`Mathlib.CategoryTheory.Bicategory.Product`, a timeout,
   per the elab stage's `elab.json` in the build — its `_RUNINFO.json` has per-module timings): why is
   it slow? How many rows does it cost?
4. The kernel layer: `ROUNDTRIP.json` and `VALIDATE.json` in the release (every row sufficient with
   premises axiomatised, save the transparent ones: which?), the premise/vocabulary partition sizes,
   `axioms` and `flags` (native_decide), `sizes` distributions, and exact α-duplicates: rows with
   byte-identical statement and proof text (after canonical renaming) — how many, and are they
   genuine copies in Mathlib?
5. Validation: the build ran the reader's `verify()` as its `validate` stage, and the release carries
   the result (`VALIDATE.json`). Do NOT re-run `verify()` on node1: it peaked at 29 GB on this
   database, far over your cap, beside a 30-hour build. Read every check's result and counts from
   `VALIDATE.json`, and read the code of each check in `reader/scmdb_reader.py`: say for each what it
   really establishes, and flag any check whose name promises more than its code does.

Your cap is `MemoryMax=8G` (not COMMON.md's 4G), one process at a time.
