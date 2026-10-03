# Lane hand-a (and hand-b): rows read by hand

Read COMMON.md first. Your sample is `/data/scmd/scratch/v5d/ml-review/sample.json`, key `"hand-a"`
(hand-b: key `"hand-b"`): 100 database rows (hand-b: 99), seeded and stratified by Mathlib area and
status.
Read EVERY row; do not sub-sample.

For each row, read its dossier (`dossiers/<row>.md`, and `<row>.json` for exact fields; see
COMMON.md). It holds the text row (statement render, proof, status, check, renamed pairs), the
statement references, the proof's records (references with provenance and syntax kind, locals,
tactic spans; the row check's references inside written-out notation are marked `"row": true`),
the original declaration from `text/src/<module>.lean` with the file's context lines, and the
kernel row. Do NOT call `Database.row_text` or `render` (13 GB; see COMMON.md). When the dossier is
not enough (a `variable` line it missed, a notation defined elsewhere), read the full source file
or the module records directly. Then judge, and write one JSON line per row to
`lanes/<lane>/rows.jsonl`:
- `statement`: is the rendered statement the SAME proposition as the source's (the render is the
  delaborated kernel type)? Are binders split before/after the colon as the source writes them? Are
  all bound names canonical (`x₀`, `h₀`, …)? Any `⋯`, `✝`, `sorry`, `@`-noise, unreadable
  elaboration artefacts (instance arguments spelled out, `↑` everywhere), or a statement that only
  makes sense with context the row lacks?
- `proof`: is the proof the source's proof with comments blanked and locals renamed (and nothing
  else, except written-out local notation)? Does the layout still read as Lean?
- `references`: for EVERY reference span in the statement and the proof, is the constant it names
  the one the text means? Check field pieces (`h.symm`), leading dots (`.inl`), aliases, case
  labels (`| zero =>`), structure-instance labels (`{ x := … }`), named arguments, `simp [foo]`
  lists, `‹T›`, aesop clauses, notation. Is any constant SPELLED in the text with no span over it?
- `row`: would this teach a model something real about proving, or is it degenerate (a shim, a
  one-token closure, an auto-generated lemma, meta code)?
Each verdict field is `ok` / `minor` / `defect` with a one-line `why` and, for a defect, the exact
text. Then aggregate: rates per verdict, every defect class with counts and row ids, and what the
sample shows the database does WELL. Your report is `lanes/<lane>/report.md`.
