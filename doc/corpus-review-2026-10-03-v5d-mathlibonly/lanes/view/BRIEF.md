# Lane view: is it trainable? A dev view and the gold oracle

Read COMMON.md first. LeanDLLM trains on VIEWS of the database (`scmd/data/view/`). The lead has
built a dev view (ms16k tokenizer, Lt 128, Ly 384, Lp 80, K up to 64; not the certified tokenizer
the real view will use) and run the gold oracle on a pinned stratified sample. Their outputs are in
`/data/scmd/scratch/v5d/ml-review/view/` (copied from the idle remote `ws-rtx5080-third`, where they
were built so as not to compete with B-7 for node1's memory):
- `view.toml` (the dev view spec, with the [S43d] split spec `config/views/splits/v5d.toml`),
  `build.sh`, `build.log` (the build's own output and `/usr/bin/time -v`, so peak RSS and wall);
- `shard/` (`manifest.json` with `extra.view` and its `stats`; `view_audit.json`, the audit; the
  splits file; the universe sidecar);
- `oracle-pinned.json`: the gold oracle on `tests/fixtures/v5d_oracle_sample.json`, the [S43d]
  pinned 1,000 pairs drawn from corpus_v5c before any v5d database existed. Only its Mathlib pairs
  can be in this database; the FLT pairs report `absent_from_database` by design, not by defect;
- `oracle-dev1000.json` and `pins-dev1000.json` (with `make_pins.py`): the oracle on a seeded
  (20261003) sample of 999 `ok` rows stratified by Mathlib area.
Analyse them; do not rebuild the view and do not run Lean. LeanDLLM's code that produced them is
`/home/maxbrain/LeanDLLM-v5d-view` at `9616663` (`scmd/data/view/`).
1. The view's accounting: rows read = emitted + every refusal. Each refusal reason: how many, 10
   examples each, and whether the refusal is the view's choice (geometry) or a database defect
   (`spelled_outside_reference`, `written_out_notation`, `gold_unrenderable`).
2. The audit (`scmd/data/view/audit.py`'s rows): depth1_in_base, pointer_without_reference,
   reference_token_violations, view_comment_rows, unk, duplicates, collapsed concepts per row.
3. The oracle: every failure, classified (decoding, classifier, a real database error); the pass
   rate by area. A pass means Lean accepted the decoded row and every reference token resolved.
4. Surface probes, if the audit ran them: can gold be told from distractors by form?
Say plainly which numbers are properties of the database and which are properties of this dev view.
5. The splits (`shard/splits.json`, the [S43d] split spec `config/views/splits/v5d.toml`, code
   `scmd/data/view/splits.py`). Its stats report `novel_premises_lexicographic_p = 0.000399`, below
   [S43d]'s pre-registered `novel_premises_lexicographic_p_min = 0.01` (`config/gates.toml:5374`,
   committed in `60af9c9` on 2026-09-30, before any v5d database existed), so that rule row would
   read RED on this view. The lead's quick reading: |z| = 3.54 at n = 8,341 held vs 92,982 rest, so
   |AUC − 0.5| ≈ 0.012, nothing like the A–E slice (≈ 0.45) the rule exists to catch. A significance
   test at this n detects ANY namespace composition difference of the rarest premises. Measure it
   properly: the held-out premises' lexicographic rank distribution against the rest (AUC, the
   share in each alphabet decile, the top-level namespace composition of held vs rest), whether the
   draw is a slice in any sense, and what an effect-size criterion would read. Say plainly that a
   change to a pre-registered bound is the maintainer's decision and would be post-measurement. Also
   the rest of the split: family hold-out (343 of 6,844 families), test fractions (file 8,703 and
   novel_premises 8,479 of 157,996 rows), α-class closure (9 rows), and the frozen-population rows
   (611): were they all forced test-side, and do frozen names match only `Mathlib.*` rows?
