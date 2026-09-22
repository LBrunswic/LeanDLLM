# corpus_v5 extraction — the skeleton REPL (2026-09-14)

Continues `doc/corpus-v5-gcp-run-2026-09-13.md`.

## Evidence for adoption

- **Mechanism** ("Lean Speedup" peer, from the REPL source): `InfoTree.toJson` pretty-prints every
  `TermInfo` (syntax, expr, expected type) and `allTactics` snapshots a proof state and pretty-prints
  goals per tactic; no corpus record reads any of it. `tools/repl_patches/repl-bbeedf3-skeleton.patch`
  (sha256 `511d7a2b…`, `3b6ef34`) adds `"skeleton": true`, serialising only kind / stx.kind / range /
  isBinder and tactic pos / endPos / text / usedConstants; ranges come from the same
  `Syntax.toRange` on the same three `Info` constructors as stock.
- **Equivalence, node1** (peer's raw rows, re-tallied here from `/data/scmd/tmp_leancost/profile_[CDEF]*.jsonl`):
  41 distinct files in `skel_pair` mode on the shipped fused `extract_one`, whole records compared
  (elapsed only excluded): **39 identical on both records, 0 differing**, 2 uncomparable because the
  STOCK run exceeded the 5,400–7,200 s measurement budget (skeleton 42 s / 71 s, clean). 1,648
  declarations and 1,430 deps rows compared. The peer's own 43 / 41 / 2 / 0 adds
  `smoke_skel.jsonl` (1,057 B and 10,147 B, both identical); those two ran on the prototype binary
  rather than the rebuild, which is why this record quotes the `profile_[CDEF]` row set. Covers every size decile of the heavy sample, its
  top-stratum median/p90/max, and notation3 / `@[simps]` / notation / macro / `set_option … in` /
  `to_additive`.
- **Reproducibility**: `build_skeleton_repl.sh` from a fresh clone gives binary sha256 `c0e00824…`
  on node1 AND on v5x — bit-identical across machines.
- **Gate on v5x** (`/tmp/v5_skel_check.py`, fused records, stock vs skeleton, FLT options):

  | file | bytes | records | deps | stock | skeleton |
  |---|---:|---|---|---:|---:|
  | S_AlgebraicCurve_Place_eq_of_comap_… | 20,014 | equal | equal | 121.7 s | 17.2 s |
  | S_LanglandsTunnell_RankinSelberg_exists_isCompact_… | 40,097 | equal | equal | 423.3 s | 32.0 s |

## Provenance of corpus_v5 P2M

Records written by v2–v5 came from the STOCK v5 binary (`559dfbb1…`); from v6 on, from the SKELETON
binary (`c0e00824…`, `[lean] repl_skeleton = true`). Equality of the two on whole fused records is
the evidence above, not an assumption; `corpus_id` must fold the binary digest and the patch digest,
and the build that folds them is still to be written.

## v6 (deployed 05:32Z)

v5 stopped at ~7,500 / 8,687 (29,235 record lines, 21,127 deps rows pulled to node1 first).
Phase A: resume over < 40 KB (remaining files plus every timeout, which has no record).
Phase B: the maintainer's 1,000-file heavy sample (`--redo-modules`). Projected ~1 h together on
the skeleton, against ~3 h + ~20 h on stock. 8 h wall-clock cap.

**Open for the maintainer**: the other 5,372 heavy files. Peer projection on the skeleton: 32.7
node1 CPU-h [28.6–36.8] for the whole ≥40 KB tail, ≈ 90 v5x worker-hours [d] with the 2.76x factor
— about 1.3 h wall at 72 workers, ~$10.

## v6 result (ended 06:38Z, box powered itself off)

| phase | files | wall | failures |
|---|---:|---:|---|
| A: remaining < 40 KB + every stock timeout | 1,781 | 26 min | 2 timeouts |
| B: heavy sample (`--redo-modules`, 1,000) | 1,000 | 32 min | 1 `ScannerStalled` in `lean_atoms` (148 KB; Python lexer, not Lean) |

For comparison, the same work on the stock REPL was projected at ~3 h + ~20 h.

**corpus_v5 FLT P2M extraction as it stands** (`/data/scmd/corpus/v5_p2m_gcp/`, node1; last record per
module), tallied from the pulled artifacts:

- **23,931 modules with records AND deps rows**, all `ok`: 22,932 of the 22,934 files < 40 KB and
  999 of the 1,000-file heavy sample. 13 modules have a record and no deps row (a stock-era record
  whose fused re-extraction timed out or stalled).
- **240,408 parsed pairs; 255,627 deps rows.**
- `|deps|` over deps rows — 0: **16.1%**, 1–2: **27.2%**, 3–8: **34.9%**, >8: **21.9%**; mean **6.35**
  (light 6.49, heavy sample 5.72). For scale, mathlib's deps_v3 reads 25.8% zero-dependency and mean
  2.5955, and `doc/passk-by-deps-2026-09-12.md` measures the current model at pass@32 0.0035 on 3–8
  and 0.0000 above 8 — **56.8% of this corpus's rows sit in those two bands.**

Not yet done: the other 5,372 heavy files (maintainer's decision), the gold-control on this
extraction, and the build that folds binary + patch digests into `corpus_id`.
