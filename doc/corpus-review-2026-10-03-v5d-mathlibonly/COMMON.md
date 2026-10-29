# corpus_v5d-mathlibonly review — instructions every lane follows

You are one lane of an extensive quality review of **corpus_v5d-mathlibonly**: a scmd-bench
database of Mathlib (pin db584cd6, Lean v4.33.1), `database_id 258bae4d…`, built 2026-10-02/03 on
the remote `ws-rtx5080-third`. The last `scmdb build` + `scmdb release` ran at scmd-bench `3fe533f`
(branch `v5d/reader-refs`) and re-verified every stage ("reused, verified"; a stage key folds that
stage's code digest, so every stage's code is `3fe533f`'s). Spec: `corpora/v5d-mathlibonly.toml`
(`bfa9ba9`) with the remote's paths. 8,311 modules selected, 8,310 elaborated. It is the Mathlib
part of corpus_v5d, which LeanDLLM will train on through VIEWS (amendment row 7: the corpus is a
tokenizer-agnostic database; a training set is a view of it).

## Where things are (node1)
- The release: `/data/scmd/scratch/v5d/ml-review/release/` (a directory; `MANIFEST.json` names
  `database_id`).
- The reader, stdlib only: `/home/maxbrain/scmd-bench-v5d-reader/reader/scmdb_reader.py`
  (`Database(path)`: `.rows()`, `.text_rows()`, `.row_text(i)`, `.render(c, form)`,
  `.proof_refs_of(t)`, `.statement_refs_of(t)`, `.proof_records_of(t, kinds)`,
  `.module_records(m)`, `.source(m)`, `.constants`, `.display(i)`, `.closure(...)`,
  `.verify()`).
- The format: `/home/maxbrain/scmd-bench-v5d-reader/docs/FORMAT.md`. Read the parts your lane needs
  before measuring anything. It says what every field means and what the builder guarantees.
- The builder's code: `/home/maxbrain/scmd-bench-v5d-reader/` (`scmdb/`,
  `lean/scmd-export/ScmdExport/*.lean`).
- LeanDLLM (view, compliance tools): `/home/maxbrain/LeanDLLM-v5d-view/` (branch corpus/v5d-view):
  `scmd/data/view/`, `scmd/data/compliance.py`, `tools/corpus/compliance_bundle.py`,
  `tests/compliance/test_database.py`, `doc/corpus-constitution.md` (the rules a corpus must meet).
- The previous review, whose defect classes this review re-measures:
  `/home/maxbrain/LeanDLLM-v5d-view/doc/corpus-review-2026-09-28.md` (corpus_v5c).
- The workspace sources (for comparing a row with what the author wrote):
  `/data/scmd/lean/library-v4.33.1/flt/.lake/packages/mathlib/` (read only).

## Hard rules
1. **Read only.** Never edit anything outside `/data/scmd/scratch/v5d/ml-review/lanes/<your lane>/`.
   No git commits, no pushes, no edits to any repository, no edits to the release.
2. **node1 is running a 30-hour build (B-7) that must not be disturbed.** Never kill a process you
   did not start. Every Python run that reads the database goes through a capped scope:
   `systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0 nice -n 15 ionice -c2 -n7 env PYTHONNOUSERSITE=1 /home/maxbrain/miniconda3/envs/scmd/bin/python <script>`
   Stream large files (`rows.jsonl`, `text/rows.jsonl`, `text/renders.jsonl`, module records)
   rather than loading everything. No Lean, `lake`, REPL or `scmdb rowcheck` unless your lane's
   brief says so. Run ONE database-reading process at a time (never several capped scopes in
   parallel). Your cap is 4 GB unless your brief raises it.
   **The reader's random-access helpers build whole-table indexes, measured on this database:**
   `row_text(i)` and `render(c, form)` hold EVERY render in memory (**13.3 GB**), `constants`
   **3.2 GB**, `names` 0.7 GB; `by_uid`/`lookup` build more on top. None of them fits a 4 GB cap, so
   do not call them in scale work: stream `text_rows()`, `renders()`, `rows()`,
   `module_records(m)` and `_jsonl(path / "constants.jsonl")`, and keep only the projection you need
   (for example `{const_id: name_id}`). Note `Database.display(i)` takes a NAME id: a constant's name
   is `display(constants[c]["name"])`. `proof_records_of(t)` / `proof_refs_of(t)` are cheap (one
   module's records), and take the text row `t` from `text_rows()`.
3. **Never guess a field.** Print the keys of one record before using it.
4. **Every claim carries its evidence:** the number, how it was measured (script path under your lane
   dir), and example row ids / constant names someone can re-check. Separate MEASURED (a script
   counted it) from JUDGED (you read rows and decided). If you sample, say how (seeded, stratified
   by what) and how many.
5. **Report the good with the same rigour as the bad.** A guarantee you verified independently is a
   finding. A defect needs: what is wrong, how often, an example, and (where you can) the code
   `file:line` that causes it.
6. **Do not fix anything.** Record it.

## Per-row dossiers (the hand lanes' input, usable by any lane)
`/data/scmd/scratch/v5d/ml-review/dossiers/<row>.md` and `<row>.json`, for the 199 sampled rows of
`sample.json` (`make_sample.py`, seed 20261003: 179 `ok` rows stratified by Mathlib area and 20
`refused` stratified by check; `hand-a` 100 rows, `hand-b` 99). Built by `make_dossiers.py` on the
remote (it needs `row_text`), from the same release (same `database_id`). Each holds the text row,
the statement render with every span and its constant's full name, the stored proof with every
record `proof_records_of` maps into it (`occ`, `tactic`, `local`), the source declaration with the
file's `namespace`/`variable`/`open`/`notation` lines above it, and the kernel row (premises,
references with role and side, axioms, flags). A dossier is a convenience, not evidence: if one
looks wrong, check the release itself, and report a dossier bug as such.

## Deliverable
- `/data/scmd/scratch/v5d/ml-review/lanes/<lane>/report.md`: findings ranked by severity
  (blocker / major / minor / good), each with evidence; then what you could not check and why.
- `/data/scmd/scratch/v5d/ml-review/lanes/<lane>/findings.json`: a list of
  `{"id", "severity", "claim", "measured_or_judged", "number", "examples", "evidence_path", "code"}`.
- Your final message: the top findings in under 400 words, with the report's path.
