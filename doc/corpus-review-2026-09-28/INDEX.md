# Evidence for `doc/corpus-review-2026-09-28.md`

This directory holds the committed text evidence of the corpus_v5c review. corpus_id is
`d8edcd7502f2560e`. It is a **byte-for-byte mirror** of the review's scratch root,
`/data/scmd/scratch/v5c-review/`, on node1, taken on 2026-09-29.
- Every path below is relative to that root.
- The lane reports cite their scripts by absolute scratch path, and the same relative path here
  holds the committed copy.
- Analysis, not evidence, like the review itself: nothing here is a gated measurement.

## What is here

| path | what |
|---|---|
| `README.md`, `CONTEXT.md`, `REVIEWER_BRIEF.md` | the review's setup, and the brief the ten hand reviewers followed |
| `build_dossiers.py`, `sample.json`, `build.log`, `batches/` | the 200-row sample (seed `20260928`, stratified by atlas role) and its ten batches |
| `results/batch_*.jsonl`, `aggregate.{py,json}` | **the hand review**: one reviewer verdict per row, and the aggregation |
| `lanes/*.md` | the six corpus-review lanes, each with re-derivation commands |
| `verify_*.md` | the four refutation passes |
| `concept_census.{py,json}`, `binder_gap.{py,json}`, `dag_closure.json`, `slot_lengths.json`, `draft_reasons.md`, `lead_notes.md` | the lead's instruments and notes |
| `tmp/<lane or reviewer>/*.{py,sh,md}` | every script the lanes, reviewers and verifiers ran, plus their notes (`tmp/lead/fr_*.md` are the per-lane fragility registers) |
| `tmp/provenance/mutate.{sh,log}` | the mutation script and its log |
| `SHA256SUMS` | sha256 of every file above **and** of the 400 dossiers, which are not committed |

## What is not here, and where it is

| what | where | how to get it back |
|---|---|---|
| `dossiers/row_<i>.{md,json}` (400 files, 7.8 MB) | the archive below, and scratch | re-run `build_dossiers.py` from the v5c worktree (command in `README.md`, about 75 s) and check it with `SHA256SUMS` |
| small outputs of the `tmp/` scripts (under 300 KiB each) | the archive below, and scratch | re-run the script that wrote them |
| 208 bulk outputs of 300 KiB or more (pickles, npz, large JSON; about 13 GB) | scratch only | re-derivable by the committed scripts; not archived |
| `tmp/provenance/mut/` (a mutated copy of the v5c tree, 49 MB) | scratch only | `tmp/provenance/mutate.sh` regenerates it from the pristine v5c worktree |
| `tmp/reviewer08/constitution.md` | not copied | a byte copy of `doc/corpus-constitution.md` at `463377e` |

**The archive.** It holds the whole scratch root minus the files of 300 KiB or more, `tmp/provenance/mut/`
and `*.pyc`, which leaves 1,033 files including all 400 dossiers.
- Path: `/data/scmd/archive/corpus-review-2026-09-28.tar`, on node1's `/data` RAID.
- Size: 18,964,480 bytes.
- sha256: `8554d9cd197fc813c460e0b50e21b756efc9dc6b0c35334e3b60ba947861af89`.

## Verify

```bash
# the committed copy (dossiers are absent here, so they are skipped)
cd doc/corpus-review-2026-09-28 && sha256sum -c --quiet --ignore-missing SHA256SUMS
# the scratch original, dossiers included
cd /data/scmd/scratch/v5c-review && sha256sum -c --quiet <repo>/doc/corpus-review-2026-09-28/SHA256SUMS
# the archive
sha256sum /data/scmd/archive/corpus-review-2026-09-28.tar
```
