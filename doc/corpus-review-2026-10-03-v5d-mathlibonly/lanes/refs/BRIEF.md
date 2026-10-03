# Lane refs: references at scale (all rows)

Read COMMON.md first. Article 1 at the database level says every constant occurrence in stored text
is exactly one reference span, mapped to one declaration id, with a kind. Measure that over ALL
`ok` rows, statements and proofs, not a sample.
1. Distribution of statement span kinds (`head`, `head_abbrev`, `notation`, `label`, …) and of proof
   occurrence provenances (`term`, `field`, `auxlocal`, `syntax`, `option`, `docelab`) and syntax
   kinds, plus the `row` references (written-out notation). Report the counts.
2. NC-11 (constants spelled outside every reference span), over ALL rows. The instrument is
   LeanDLLM's `scmd.data.compliance.unreferenced_occurrences`, on `RowView`s built exactly as
   `tools/corpus/compliance_bundle.py::database_bundle` builds them (read both). Building them needs
   the reader's whole render index (~17 GB), more than node1 may give a lane beside B-7, so the lead
   ran it on the remote over EVERY row and copied the output to `/data/scmd/scratch/v5d/ml-review/nc11/`:
   `nc11_all.py` (the script), `hits.jsonl` (one line per hit: row, status, module, name, part,
   token, constant, start, shape, gap, context), `summary.json`, `run.log`. It ran LeanDLLM
   `9616663` plus one uncommitted patch (`/data/scmd/scratch/v5d/ml-review/view-option-null.patch`:
   the view skips an option occurrence whose `const` is null; it cannot change an NC-11 hit, which
   reads spans only, but say so if you find otherwise). Your job: classify every hit by its
   recorded gap shape (`UNRECORDED_SHAPES`: GAP-M2-036…038; expect the manifold-notation residual
   GAP-M2-037). Anything in no recorded shape is a finding: read every unrecorded hit (or, if there
   are hundreds, all of one class and a seeded sample of the rest, saying how). Then cross-check the
   instrument's input on a seeded sample of ≥2,000 rows by a path of your own that fits 8 GB: for
   those rows only, keep their renders while streaming `text/renders.jsonl`, and build the spans
   yourself; you should reproduce the hits on those rows exactly.
   The compliance suite on this database: `nc11/bundle150.json` is a 150-row database bundle the lead
   built on the remote with `compliance_bundle.py --database --subset nc11/review150.json`
   (`review150.json`: a seeded draw of 150 from the review's dev sample). Run
   `tests/compliance/test_database.py` on it (its docstring says how; `SCMD_TIERS=unit,measure`), from
   `/home/maxbrain/LeanDLLM-v5d-view`, and report every test's outcome.
3. Correctness of spans at scale: for `original` proof occurrences of a constant, the text at the
   span should be the constant's name or a dotted suffix of it (open namespaces), or a field piece,
   leading dot or alias. Count every case that is none of these, by category, with examples.
4. The kernel/text gap: each row's kernel `references` (rows.jsonl) against the constants its TEXT
   denotes (the depth-1 set). How many kernel constants never appear in the text (Article 3's
   surplus: instances, simp lemmas, auto-bound), per row and in total, and the most common ones.
5. v5c's pointer defects, re-measured here: a `rfl` pattern, a section-variable local named like a
   constant (`v` vs `Valued.v`), a structure-instance field label, a case label: is any of them
   recorded as a constant reference of kind `term`? Count.
Report the good with the same rigour: what you verified holds everywhere.
