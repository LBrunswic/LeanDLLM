# Evidence for `doc/v5d-thesis-review-2026-10-03.md`

Scratch root: `/data/scmd/scratch/v5d/ml-review/q3-thesis/` on node1. Inputs: the v5d-mathlibonly
release copy, `/data/scmd/scratch/v5d/ml-review/release/` (`database_id 258bae4d…`). Every script is
read-only over it and ran on node1 on 2026-10-03 under `systemd-run --user --scope -p MemoryMax=6G`
beside B-7; `*.time` is each run's `/usr/bin/time -v`.

- `m2_m6_slates.py` → `.txt`, `.json`: M2 (how large an example's context must be: the proof's
  write-set, the statement's read-set, their unions and the type cone, against K = 32 and 64; the
  distinct index tokens an example shows) and M6 (the proof's non-denoting spans, named arguments,
  label vocabulary). A cluster sample: 1,000 seeded modules, 24,961 served rows, read through the
  vendored reader's `proof_records_of` and the view's `occurrence_kind`.
- `m3_identity.py` → `.txt`, `.json`: M3 (without names, which constants a view can tell apart: type
  skeletons with constants renamed by first occurrence, over every served statement's read-set; with
  constructors, and with bodies).
- `m4_m7_core_lengths.py` → `.txt`, `.json`: M4 (how much a declared core or notation would cover)
  and M7 (target lengths as term and hybrid views; the equation lemmas served proofs use).

Elsewhere: the definitional census is
`doc/corpus-review-2026-10-03-v5d-mathlibonly/q3-context/unfold_census_v2.*`, and the view-growth,
read-back cut and L0 measurements are in that directory's `q2-ladder/`.

## Verify

    cd doc/v5d-thesis-review-2026-10-03 && sha256sum -c SHA256SUMS
