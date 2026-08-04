# P0 — grounding

## Whitepaper sections that bind

| § | what it constrains here |
|---|---|
| §2.1 | the software row — *amended at S12, because as written it describes no host that exists* |
| §2.2 | the MFU table, measured under torch 2.10.0+cu128 — the reason `[S0b]` pins the build |
| §5.4 | ms/step, epochs/day, wall-clock — same pin, same reason. Re-measured at P4 at `Lp = 80`, then re-pinned 2026-08-04 for the adopted stack; "2.39 days" is the pilot's unoptimised figure, and the current pair is **1.57 / 4.52 days** |
| §9 | the matched-comparison argument, which rests entirely on content-addressed identity being in every checkpoint and run row |

## In-repo authorities

| file | what it is |
|---|---|
| `config/gates.toml` | pre-registered thresholds — authoritative |
| `config/hosts/{node1,hyperlolipop}.toml` | every path; unknown host is a hard error |
| `config/env.lock.json` | what `scmd/env_guard.py` asserts at every entrypoint |
| `scmd/common/schemas.py` | the four frozen schemas + the pinned toolchain/mathlib/REPL revisions |
| `conftest.py` | tier selection, attestation, the `pytest_runtest_logreport` hook |
| `tools/scoreboard.py` | `emit` (runs the suite) · `verify` (re-derives) · `index` (SCOREBOARD.md) |
| `.githooks/commit-msg` | the four required trailers and the `Host:` check |
| `reports/S0-M0-harness.md`, `reports/S0b-M0-harness.md` | committed evidence |

## Gap ledger

No gaps opened here. Two gaps are *recorded* in `reports/S0-M0-harness.md` and belong to later
phases:

| gap | lands in | note |
|---|---|---|
| **GAP-M1-002** | P1 | REPL `Tactic` spans are codepoint-indexed and `InfoTree.tactics` returns nested nodes. `scmd/lean/tactics.py` implements the fix but the ledger entry still reads `open` — the record was never updated at S2, and the next audit should settle it. |
| **GAP-M3-001** | P4 | `model.py` pools premises with `xp.mean(1)` over all slots including `<pad>`. |

## Re-derivation

```bash
make test                                            # unit tier, < 20 s
python tools/scoreboard.py emit --module M0 --stage S0
python tools/scoreboard.py verify reports/           # re-derives; non-zero on any drift
make doctor                                          # host config, interpreter, torch, paths
```

## External references

P0 cites no paper. It is the only phase that does not — everything it builds is a control on how
the other phases are allowed to make claims.

The two documents that govern how external claims are used anywhere in the project:

- `references/INDEX.md` — 45 entries, 43 archived PDFs, coverage-by-claim matrix.
- `references/DISCREPANCIES.md` — the citation audit, including the "Unsourced risks" list.

And the rule they enforce: **prefer `references/pdf/` over re-searching.** A web-retrieved summary
once misreported `prabhudesai2025diffusion`'s critical-compute fit by 13 orders of magnitude. Quotes
in `notes/` are reproducible with
`pdftotext -q references/pdf/<id>.pdf - | grep -n '<phrase>'`.
