# Public Lean 4 on GitHub, by quarter — findings

Measured 2026-12-23T12:53:22Z on node1 by `measure.py` (method and commands: `README.md`). Data:
`paper/icml/data/lean_growth.json`, which is the authority; this file is a reading of it.

## Table

| quarter end | distinct bytes [90% band] | Qwen3 tokens | bytes/token | repos | mathlib4 | 2026 landmarks |
|---|---|---|---|---|---|---|
| 2024-Q4 | 524 MB [409 MB–744 MB] | 0.19 B | 2.72 | 2,988 | 69.5 MB | 0 MB |
| 2025-Q1 | 612 MB [479 MB–864 MB] | 0.22 B | 2.75 | 3,553 | 74.1 MB | 0 MB |
| 2025-Q2 | 837 MB [650 MB–1.20 GB] | 0.30 B | 2.79 | 4,342 | 77.9 MB | 0 MB |
| 2025-Q3 | 1.05 GB [750 MB–1.65 GB] | 0.37 B | 2.86 | 4,898 | 81.2 MB | 0 MB |
| 2025-Q4 | 1.23 GB [887 MB–1.98 GB] | 0.40 B | 3.04 | 5,783 | 87.4 MB | 0 MB |
| 2026-Q1 | 2.01 GB [1.38 GB–3.17 GB] | 0.71 B | 2.83 | 7,648 | 93.7 MB | 0 MB |
| 2026-Q2 | 9.05 GB [6.19 GB–12.83 GB] | 6.17 B | 1.47 | 9,966 | 98.6 MB | 0 MB |
| 2026-Q3 | 61.13 GB [53.60 GB–70.63 GB] | 36.84 B | 1.66 | 15,827 | 102.2 MB | 1.21 GB |
| 2026-Q4 (to 23 Dec) | 437.98 GB [418.63 GB–459.45 GB] | 280.99 B | 1.56 | 41,312 | 105.1 MB | 5.66 GB |

Distinct = deduplicated by blob SHA across repositories; forks, `.lake/`, Lean 3 and stale vendored copies of
mathlib / lean4 / batteries / the 2026 landmarks excluded. The head (largest repositories, 1,510 at
the last quarter) is measured exactly from history; the tail is estimated and carries the band. Token columns
use each quarter's own byte-weighted sample ratio: the late-2026 population is numeral-heavy and Qwen3 splits
digits, so it runs ~1.6 bytes/token against ~2.9 for curated source (mathlib, FLT, RH, openai/math, Stacks).

## Largest contributors at the last quarter

1. `RoryStolzenberg/sausage-conjecture-certs`: 21.5 GB, 149,509 files
2. `Fernadoo/econcs-lab`: 6.7 GB, 25,554 files
3. `open-goat/pequalnp-proofs`: 6.6 GB, 101,466 files
4. `lefttosolve2/open-math-agents`: 6.2 GB, 179,028 files
5. `Centauria/Elkies28`: 6.1 GB, 8,091 files
6. `consulojichannel/-jp-houritu`: 6.0 GB, 370 files
7. `TensorLean/TensorLean.proof`: 5.8 GB, 6,349 files
8. `lixiang90/forest-unimodality`: 5.8 GB, 31,599 files

These are machine-generated: certificate dumps and numeral-heavy files. GitHub's own language statistics
agree (checked 2026-12-23 with `gh api repos/<r>/languages`): sausage-conjecture-certs to the byte
(21,530,374,266), -jp-houritu 6.00 GB, econcs-lab 6.91 GB and Elkies28 6.31 GB before cross-repository
deduplication.

## The Introduction's claim (`sections/1-intro.tex`)

> public Lean went from 85 MB of source at the end of 2025, essentially mathlib, to about 9 GB in December 2026, a hundredfold in one year (1-intro.tex:44)

85 MB matches mathlib4 alone at end-2025, but mathlib was ~7% of distinct public Lean 4 then, so 'essentially mathlib' fails; '9 GB in December 2026' is ~50x too low (it matches the 2026-Q2 level); growth was >300-fold, not 100-fold. Growth factor over 2026: 357× (band 212–518×).

## Caveats

- GitHub only: GitLab, Codeberg, self-hosted forges, arXiv/Zenodo tarballs and private repos are not counted.
- Enumeration uses search language:Lean (PRIMARY language); repos with Lean as a secondary language are missed unless named.
- Forks excluded by GitHub's fork flag; default branches only (plus riemann-hypothesis@original).
- Repos count from GitHub created_at (private-then-public repos counted early); deleted repos are invisible, so past quarters are survivorship lower bounds.
- Blob-SHA dedup merges exact copies only; near-copies inflate the total (upper bound on semantically distinct source).
- Tail (16% of bytes at 2026-Q4, 42% at 2024-Q4) is a post-stratified ratio estimate from 850 sampled repos; between-tail duplication is not merged.
- Lean 3 excluded by root-file heuristic plus Lean 3 mathlib history; other Lean 3 inside Lean 4 repos would count.
- Machine- vs human-written is not measured; 2026 growth is dominated by repos created after July 2026, much of it generated (certificates, enumerations); bytes in >1 MB files are reported separately as a conservative marker.
- Token totals use per-quarter population-weighted bytes/token (150 byte-weighted draws, ~+-10%); Qwen3/DeepSeek split digits, so numeral-heavy generated files cost ~1 byte/token.
