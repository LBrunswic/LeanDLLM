# fixtures — CHANGELOG

Every mechanical regeneration of a committed fixture, with the reason it was accepted.
Written only by `tools/fixtures.py --accept`; a hand-written row here is a row that did not happen.

| date (UTC) | fixture | git | reason |
|---|---|---|---|
| 2026-08-02 | `schemas_golden` | `6b15828` | S8b: DISTRACTOR_TIERS 4->3, near_miss withdrawn, SHARD/CONFIG_SCHEMA major bump |
| 2026-08-02 | `schemas_golden` | `6fe870b` | S8b: NAME_LP reserves the randomised slot name's budget inside Lp |
| 2026-08-02 | `schemas_golden` | `1eeb0dd` | S8b: LP 64 -> 80, the smallest lp_ladder rung clearing 0.90 on the mixed population |
| 2026-08-02 | `batch_golden` | `95c5fb4` | S8b: corpus_v2 — 3-tier mixture, randomised slot names, Lp=80, the bank join |
| 2026-08-03 | `schemas_golden` | `b63d8ce` | P4: six model.*_p4 rows re-measured at Lp = 80 (WR-53); the Lp = 32 rows are kept |
| 2026-08-04 | `schemas_golden` | `79a56a0` | S9: the adopted stack re-pin — eight model.*_adopted rows added beside the untouched Lp=32 and _p4 sets, none edited |
| 2026-08-05 | `schemas_golden` | `440adf1` | S17-prep: two [d] epochs_per_day rows for the 168,807-row train-side intersection (GAP-RUNS-004); no existing row edited |
| 2026-10-19 | `schemas_golden` | `665ebd7` | v6 WP-0: V6_SLICES and SPLIT_NAMES_ALL added beside SPLITS (additive, no schema bump) |
