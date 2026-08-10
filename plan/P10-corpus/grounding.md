# P10 grounding — what this is built on

Pointers only. Where a number appears, its authority is named beside it.

## Whitepaper

- **§3** — the ambient theory `A`, and why moving its boundary moves `|deps|`, K-coverage, the
  sufficiency guarantee and pass@1 together.
- **§7.1** — the distractor tiers the merged premise universe feeds.
- **C2** — `prabhudesai2025diffusion`, `muennighoff2023scaling` (R_D\* ≈ 513). The claim this phase
  exists to make testable rather than assumed.

## In-repo authorities

| for | read |
|---|---|
| thresholds | `config/gates.toml` `[S19]`/`[S20]`/`[S21]` |
| the ambient boundary's mechanism | `scmd/lean/ambient.py` module docstring |
| `corpus_id`'s inputs | `scmd/common/ids.py:93-107`, `scmd/data/build.py:395-472` |
| the source list | `scmd/common/paths.py` `CorpusSource` |
| why the REPL is library-agnostic | `scmd/lean/repl.py:270` (`lake env printenv`), `:585` (`run_file`) |
| the three split definitions | `scmd/data/splits.py` — `novel_premises` is already library-agnostic |

## External

- **Reservoir index** — `github.com/leanprover/reservoir-index`, mirrored git, 796 packages,
  `<owner>/<pkg>/{metadata,versions,builds}.json`, refreshed 2–3×/week on a rota.
- **mathlib's deprecation policy** — leanprover-community Library Style Guidelines: *"Deprecated
  declarations can be deleted after 6 months."* The six-month half-life of the only automated
  bridge that exists, and the reason this phase does not port.
- **Sibling-project migration KB** — `~/LeanAI/.pm/agents/dependency-steward/kb/` (SK1 pin audit,
  SK2 lake mechanics, SK3 the 4.27→4.31 rename catalog, SK6a the bump playbook) and
  `~/LeanAI/deps/README.md` for the one-mathlib-per-workspace rule and the ~30M-token port pricing.

## Re-derivation commands

```
python tools/corpus/reservoir_cohort.py --index <clone> --clone --coverage \
    --out config/sources/v4.31-cohort.json
python tools/corpus/source_audit.py --cohort config/sources/v4.31-cohort.json \
    --work <scratch> --out config/sources/v4.31-audit.json
python tools/scoreboard.py verify          # [S20]'s v2_reverify_exit row
```

## Gap ledger

No P10 gap is open yet. Two known limits of the S19 instrument are recorded in `caveats.md` §4 and
§6 rather than as gaps, because both are properties of a deliberately lexical pre-filter and are
resolved by S21's REPL pass, which is exact.
