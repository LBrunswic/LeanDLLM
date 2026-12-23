# lean_growth: public Lean 4 source on GitHub, quarter by quarter

This produces `paper/icml/data/lean_growth.json` for the page-1 growth figure. It holds the
quarterly series, the composition, the top repositories, the deduplication savings, bytes/token,
the tail diagnostics, and the verdict and caveats.

## What is counted

The size of **distinct** public `.lean` source on GitHub at each quarter end, 2024-12-31 to
2026-12-23: bytes, lines, files (distinct blobs) and repositories.

* **Exact copies.** Files are deduplicated by **git blob SHA** across all repositories. A file
  vendored or copied verbatim is counted once and attributed in this order: libraries and
  landmarks first, then by repository creation date. Near-copies (one edited line) are not merged.
* **Stale copies.** A blob in some repository's tree at date d is also dropped if one of these
  had already published it on its main branch before d:
  * mathlib4, lean4, batteries, or Lean 3 mathlib;
  * any cloned 2026 landmark.

  Such a blob is an old version of a library or landmark file, not new source (`history.py`).
* **Excluded:**
  * forks (GitHub's fork flag);
  * any path with a component `.lake/`, `lake-packages/`, `build/` or `_target/`;
  * Lean 3 projects (`leanpkg.toml` at the root and no lakefile).
* **Time.** A repository counts from its GitHub `created_at`. Content is read from the default
  branch at the last commit before each quarter end, plus `riemann-hypothesis@original`, the
  mirrored submission.

## Method

1. **`enumerate`.** Finds every non-fork public repository whose GitHub *primary* language is
   Lean, using the search API. The `created:` range is bisected until each slice has at most
   1,000 results. Result: 42,617 repositories.
2. **`languages`.** Fetches GitHub linguist bytes for every repository with a pack of at least
   10 MB (4,543 repositories).
3. **`head 1500`.** Measures the head exactly: the 12 landmark/core repositories in
   `head.py:LANDMARKS` plus the top 1,500 by linguist Lean bytes. That is 1,509 Lean 4
   repositories, covering about 96% of linguist Lean bytes among repositories of 10 MB and up.
   It uses three back ends:
   * a bare clone for mathlib4 and the big landmarks (`clone_big.sh`), read with
     `git rev-list -1 --before` and `git ls-tree -r -l`;
   * the REST trees API, which gives blob SHAs and sizes without downloading content; a truncated
     tree is walked as a depth-first prefix, re-listing only the directories it cut short;
   * for trees too large for one REST call, `git fetch --depth=1 <commit>` of exactly the
     quarter-end commits into a scratch repository, deleted after counting.

   Commit lookups use GraphQL `history(until:)`, with REST as a fallback.
4. **`history`.** Reads main-branch blob histories of the libraries and cloned landmarks from
   `git log --raw`. lean4, batteries and Lean 3 mathlib use blobless clones, since only trees are
   needed.
5. **`tail`, `tailhistory`.** Estimates the other 41,081 repositories from a stratified random
   sample of 850 (seed 0), taken by pack size: A ≥ 10 MB, B 1–10 MB, C 100 KB–1 MB, D < 100 KB.
   * HEAD trees come from GraphQL, with REST as a fallback.
   * The 319 sampled repositories created by 2026-09-30 are snapshotted exactly at every quarter,
     so the tail's time profile is measured rather than interpolated.
   * Estimator: post-stratified ratio over 16 cells (4 sizes × 4 creation eras).
     `tail_cell(d) = Σ novel_i(d) / Σ aux_i × Σ_cell aux_j`. Here aux is linguist Lean bytes for
     stratum A and pack KB for B–D. `novel` means bytes not in the head at any date and not in any
     library or landmark history.
   * Band: the 5th–95th bootstrap percentiles per cell. The low end also drops blobs that occur
     in two or more sampled repositories (widely copied templates).
6. **`lines`.** Exact newline counts for every blob of a cloned or shallow-fetched repository
   (4.66 M blobs). Other blobs use bytes/line by size class (≤1 MB, >1 MB), pooled over the
   exact blobs. A byte-weighted REST sample of 300 blobs is the cross-check.
7. **`tokens`.** Bytes/token is measured two ways:
   * **curated** (`tokens.py`): ~1 MB of whole files from each of mathlib4, Anthropic FLT,
     riemann-hypothesis@original, openai/math and Stacks;
   * **population-weighted per quarter** (`tokens_population.py`): 150 distinct blobs drawn from
     that quarter's deduplicated head set with probability proportional to size, using the first
     256 KB of each.

   Tokenizers: Qwen3-8B, DeepSeek-Prover-V2-7B, GPT-2, cl100k and o200k (`tokenizer.json` on
   node1). The quarterly token columns use the population-weighted ratio.
8. **`aggregate`.** Writes the JSON.

## Commands (node1)

```bash
cd paper/icml/tools/lean_growth
export LEAN_GROWTH_WORK=/data/scmd/scratch/lean-growth   # default; caches, clones, snapshots
python3 measure.py enumerate
python3 measure.py languages
bash    clone_big.sh
python3 measure.py head 1500
python3 measure.py history
python3 measure.py tail
python3 measure.py tailhistory
python3 measure.py lines
python3 measure.py tokens        # runs tokens.py + tokens_population.py under ~/miniconda3/envs/scmd-hf
python3 measure.py aggregate
```

`python3 measure.py all 1500` runs every step in order.

Every REST and GraphQL response is cached under `$LEAN_GROWTH_WORK/cache/`, keyed by URL or by
query text. `aggregate`, and any re-run of a step, replays from disk without spending quota.

The committed run's working set is about 20 GB:

| path under `$LEAN_GROWTH_WORK` | size |
|---|---|
| `cache/` | 14 GB |
| `clones/` | 3.9 GB |
| `snap/` | 1.7 GB |

**Quota.** The REST core quota (5,000/h) is the binding cost. Shallow fetches and GraphQL exist
mainly to keep the head within it.

**Wall time.** About 3 h on 2026-12-23. Enumeration took 35 min at the search rate limit.
