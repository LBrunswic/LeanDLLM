# Lane before-after: the same Mathlib theorems in corpus_v5c and in this database

Read COMMON.md first. corpus_v5c (`/data/scmd/shards/corpus_v5c`, corpus_id d8edcd75…) is the
shard the 2026-09-28 review (`doc/corpus-review-2026-09-28.md`) found failing. Its review evidence
and decoding tools are in `/data/scmd/scratch/v5c-review/` (read its README.md and CONTEXT.md first:
they say how to decode a v5c row and its slots). corpus_v5d exists to repair it; this lane measures
whether it did, on the theorems both contain. Match rows by (module, full name) — never by name
alone: names repeat.
1. Coverage: how many of v5c's Mathlib rows have a row here, and vice versa; why the rest differ.
2. Re-measure, on the matched rows, each defect the v5c review reported, in v5c and here:
   - comment text in the target, proof or a slot (v5c: 4.85% of rows overall, many with the marker
     eaten by the renderer);
   - pointers where no reference exists (`rfl` patterns, section-variable locals, case labels,
     notation) and pointers on structure-instance field labels;
   - empty slots, slots missing binders, concepts reaching the model as a bare type or a name;
   - gold recognisable by form (a bank-form regex).
3. What a model reads, side by side, for 30 matched rows (seeded): v5c's decoded target, proof and
   gold slots against this database's statement, proof and depth-1 constants' signatures. Which is
   more faithful to Mathlib, which is more readable, what each loses.
4. BASE size: v5c's gold count against the depth-1 set here, and why they differ.
Be strict about matching and about which corpus a number is of. Every number names its corpus.

Your cap is `MemoryMax=6G` (not COMMON.md's 4G), one process at a time.
