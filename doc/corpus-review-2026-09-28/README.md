# corpus_v5c hand review + corpus-review lanes (2026-09-28, node1)

Subject: /data/scmd/shards/corpus_v5c, corpus_id d8edcd7502f2560e (frozen [S43c], branch
corpus/v5c-premise-boundary @ 0fc3df9). Analysis, not evidence.

- `build_dossiers.py` — the 200-row sample, stratified by atlas `role`, seed 20260928:
  library/mathlib 60 · solution_helper 60 · solution 30 · theorem_shim 25 · definition_support 25.
  Run from the v5c worktree:
  `cd ~/LeanDLLM/.claude/worktrees/v5c && PYTHONPATH=$PWD PYTHONNOUSERSITE=1 ~/miniconda3/envs/scmd/bin/python /data/scmd/scratch/v5c-review/build_dossiers.py`
  (~75 s: two passes over canon_v9/records.jsonl).
- `dossiers/row_<i>.{md,json}` — for each row:
  - the model's view of target and proof, with pointers ⟦Pj⟧;
  - the same streams annotated with the hidden premise names;
  - every gold slot, with the premise's own source record (build semantics: the first record
    carrying a pp_type), or its bank type;
  - the row's own record (stmt_source, proof_source, pp_type).
- `batches/batch_NN.txt` — 10 batches of 19–21 rows each, balanced by dossier size (LPT).
- `results/batch_NN.jsonl` — reviewer output, one JSON object per row.
- `lanes/<lane>.md` — the six corpus-review lanes' reports.
