# Evidence for `doc/corpus-review-2026-10-03-v5d-mathlibonly.md`

This directory mirrors the review's scratch root, `/data/scmd/scratch/v5d/ml-review/` on node1. Every
relative path in the review resolves here.

## What is here (committed: 695 files, 7.3 MB)

- `COMMON.md`, `lanes/<lane>/BRIEF.md`, `verify/BRIEF.md`: the instructions every lane and
  verifier followed.
- `lanes/<lane>/` and `verify/<verifier>/`: `report.md`, `findings.json` or `verdicts.json`,
  every script, and every output under 200 KB. Subagents could not write `.md` files, so each
  report was saved verbatim from the agent's hand-back by `extract_report.py`.
- `sample.json` with `make_sample.py`, and `make_dossiers.py`: the seeded hand-review sample and
  its dossier builder. The dossiers themselves are in the archive.
- `nc11/`: NC-11 over every row (`nc11_all.py`, `hits.jsonl`, `summary.json`, `run.log`) and
  the 150-row database bundle (`review150.json`, `bundle150.json`).
- `view/`: the dev view's spec, build script and log, oracle script and outputs (`oracle-pinned`,
  `oracle-dev1000`, `oracle-view01`), pins, `shard/manifest.json` and `shard/view_audit.json`.
- `check_copy.py` / `check_copy.json`: the node1 copy of the release against its manifest.
- `view-option-null.patch`: the view fix, committed as `37986a7`.
- `q1-lean/`, added 2026-10-03 with the maintainer's ruling on A-3. `Q1.lean` reads the two RND-03
  examples back in Lean v4.33.1 (`out.txt`, `time.txt`, `README`). `term_cost.py` measures what
  serving the kernel term costs against the print (`term_cost.txt`, `term_cost.json`).
- `q2-ladder/`, added 2026-10-03 with the maintainer's ruling on A-6. `probe.out.0` is
  `scmd-export render-probe` on seven statements, one per rung, with every lower rung's text.
  `l0_status.py`, `l0_refs.py` and `gw_first_gen.py` measure L0 sufficiency, what an L0 print
  references, and the first generation of the expected cut (their `.txt` outputs). `gw_cut.py`
  simulates the whole cut over all 33,340 failing statements (`gw_cut.txt`, `gw_cut.json`; the
  per-cut rows, `gw_cut_rows.json`, stay in scratch and are listed in `BULK.tsv`). `view_growth.py`
  measures how the context grows with depth when names are replaced by index tokens
  (`view_growth.txt`, `view_growth.json`, and a 500-statement trial).
- `q3-context/`, added 2026-10-03 with the maintainer's thesis on target, proof and context.
  `unfold_census_v2.py` counts the proofs that look inside a definition (`unfold_census_v2.txt`,
  `.json`). `unfold_census.py` is the first, blind version, kept with its output: it read the
  rows' `references`, where every `f.eq_N` is already dissolved.

## What is archived instead (444 files, 194 MB)

The dossiers and every non-cache output from 200 KB to 20 MB are in
`/data/scmd/archive/corpus-review-2026-10-03-v5d-mathlibonly.tar`.

- sha256: `bc451427a00a9929433c2bbb07b9834dde308400007f58b696421a108986adef`
- Extract it here to restore the scratch layout.

## What stays in scratch, re-derivable (33 files, 3.4 GB)

`BULK.tsv` lists them, with sizes: `.pkl` caches and outputs over 20 MB. The committed scripts
regenerate each one from the release, which is kept in two places:
- `/data/scmd/scratch/v5d/ml-review/release/` on node1;
- `ws-rtx5080-third:/home/jiaming/scmd/v5d-ml/releases/v5d-mathlibonly-258bae4d0f4e1d05/`.

## Verify

`SHA256SUMS` covers the committed and the archived files: 1,139 lines, paths relative to this
directory.

    cd doc/corpus-review-2026-10-03-v5d-mathlibonly && sha256sum --ignore-missing -c SHA256SUMS
    # after extracting the archive here, without --ignore-missing: every line OK
