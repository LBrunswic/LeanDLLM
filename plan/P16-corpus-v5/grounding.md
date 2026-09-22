# P16 grounding — what this is built on

Pointers only. Where a number appears, its authority is named beside it.

## The two repositories

| | `anthropics/fermats-last-theorem` | `openai/NavierStokesAndEuler` |
|---|---|---|
| toolchain | `leanprover/lean4:v4.33.1` | `leanprover/lean4:v4.34.0-rc2` |
| mathlib rev | `db584cd6d46c92f209a44c0f1c829460d327499d` | `85e3a25e006c35636f0e53b0e9296caca2685bc0` |
| lakefile | `lakefile.lean`, package `flt_e2e`, libs `P2M`/`Definitions`/`Theorems`/`FinalCheck` | `lakefile.toml`, targets `NavierStokes`/`Euler`/`ComparatorChallenges` |
| lean options | `autoImplicit false`, `maxHeartbeats 4000000`, `synthInstance.maxHeartbeats 400000`, `backward.isDefEq.respectTransparency.types false` | `autoImplicit false`, `warningAsError true` (Euler) |
| created | 2026-09-04 | 2026-09-08 |
| license | Apache-2.0 | Apache-2.0 |
| `.lean` files / bytes [m] | ≥45,938 / ≥1,018,640,905 (tree truncated — floors) | 2,486 / 32,437,656 |

All rows [m] 2026-09-09 from `raw.githubusercontent.com` and the GitHub trees API against `main`.
Re-derive with the commands below.

**[AMENDED 09-11] THE FLT FIGURES WERE FLOORS AND ARE NOW MEASUREMENTS.** The checkout is at
`$data_root/lean/library-v4.33.1/flt`, HEAD `aa2d8b34692b16c70f699536de0d8e75b9a3e9ef` (committed
2026-09-03T19:12:20Z):

| | grounding's floor | measured **[m]** node1 |
|---|---:|---:|
| `.lean` files (excl. `.lake`) | >=45,938 | **60,478** |
| `.lean` bytes | >=1,018,640,905 | **1,170,622,459** |
| ratio to mathlib v4.31.0 by bytes | >=10.75x | **12.36x** |

The announcement's **60,475 modules** is confirmed exactly, and is not the file count:
29,513 (`P2M`) + 29,511 (`Theorems`) + 1,450 (`Definitions`) + 1 (`FinalCheck`), with two
`verification/` files outside any `lean_lib`. Per subtree: `P2M/Sol` 29,511 files / 882,277,860 B,
`Theorems` 29,511 / 275,562,739 B, `Definitions` 1,450 / 12,773,212 B. mathlib `db584cd6` carries
**8,311** modules against v4.31.0's 8,169. The lakefile's four `leanOptions`, the nine manifest
dependencies and the `flt_e2e` package name are all confirmed as `grounding` states them.

**External claims, not ours, recorded as claims:** 60,475 modules, 29,511 theorems, ~533,000 local
helper lemmas, ~13.5M lines, three standard axioms, no omitted proofs; the proof follows
Darmon–Diamond–Taylor and adapts pieces from the Imperial College FLT project and flt-regular.
Source: `anthropic.com/research/formalizing-fermats-last-theorem`. `[S41]` measures each of these
that it depends on rather than citing it.

## Whitepaper

- **§3** — the ambient theory `A`. P16 makes `A` *per-module* for the first time (caveats §1).
- **§7.1** — the distractor tiers the merged premise universe feeds; §7 also carries the
  `is_private` premise filter that caveats §4 puts under decision.
- **C1** — the claim P16 strengthens: `P2M/Sol/` is **29,511** presented sets with a
  machine-checked sufficiency guarantee. **[AMENDED 09-11]** 29,513 is `P2M`'s file count; and the
  presented set is delimited by its imports for only 5,491 of them (caveats §3).
- **C2** — `prabhudesai2025diffusion`, `muennighoff2023scaling` (R_D\* ≈ 513). The claim P16
  **retires the premise of** rather than tests (objective §"The claim this changes").

## In-repo authorities

| for | read |
|---|---|
| thresholds | `config/gates.toml` `[S40]`…`[S43]` (to be written), `[S19]`/`[S20]`/`[S21]` for the inherited rows |
| why the port is a checkout | `plan/P10-corpus/objective.md` §"The decision that shapes the whole phase" |
| the ambient boundary's mechanism | `scmd/lean/ambient.py` module docstring; `ambient_version_of` |
| why `AMBIENT_VERSION` is computed, never edited | `plan/P10-corpus/caveats.md` §12 |
| the eval-pin deferral P16 takes | `plan/P10-corpus/objective.md` §"Module contract"; `[S21].eval_source_pin` |
| `corpus_id`'s inputs | `scmd/common/ids.py:93-107`, `scmd/data/build.py:395-472` |
| the source list | `scmd/common/paths.py` `CorpusSource` |
| why the REPL is library-agnostic | `scmd/lean/repl.py:270` (`lake env printenv`), `:585` (`run_file`) |
| file-scope context handling (`set_option … in`) — the model for §1's subtraction | S2's `wrapped_decl`, `prefix_source` |
| the deps pass's cost of record | `$data_root/corpus/deps_v3/SUMMARY.json`, `wall_s = 5954.7` |
| worker counts: corpus 16, verification 8 | `CLAUDE.md` S15 close, operational fact (1) |
| the opt-in host-file pattern | `config/hosts/node1-v3.toml` |

## Re-derivation commands

```sh
# the pins and manifests of both repos (no clone)
for f in lean-toolchain lakefile.lean lakefile.toml lake-manifest.json; do
  curl -sfL "https://raw.githubusercontent.com/anthropics/fermats-last-theorem/main/$f"
done

# file counts and bytes (note: FLT's tree response is TRUNCATED; treat as a floor)
curl -sfL "https://api.github.com/repos/anthropics/fermats-last-theorem/git/trees/main?recursive=1"

# mathlib at our current pin, for the ratio
find /data/scmd/lean/library-v4.31.0/.lake/packages/mathlib/Mathlib -name '*.lean' | wc -l
find /data/scmd/lean/library-v4.31.0/.lake/packages/mathlib/Mathlib -name '*.lean' \
     -printf '%s\n' | awk '{s+=$1} END{print s}'
```

## Gap ledger

**GAP-M1-017 is open** (`reports/gaps/S41.json`, minor, blocks nothing): the FLT build peaked at
**76.0 GB** of `free` used against `[S41].build_peak_mem_gb_max = 70.0`, so S41 is committed RED on
that one row while its other eight pass. The bound was written when the two subset phases had each
measured 41 GB; the Theorems-and-P2M pass on `nproc = 32` is what exceeded it. The build itself
completed — 60,475/60,475 modules, 0 errors — so what the row records is the bound being wrong about
the whole build, not the build failing. It stays as pre-registered until someone moves it in a
commit that says why. This paragraph replaces *"No P16 gap is open"*, which was written before the
S41 measurement and was still standing after it.

**GAP-M1-007** (the char-literal desync behind S21's guillemet lexer hang) is
inherited and is expected to matter more here, not less — caveats §6.
