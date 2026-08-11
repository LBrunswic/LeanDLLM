# P11 — grounding

**Whitepaper.** §2.3 (data-constrained regime — the corpus-size expectation this phase tests),
§7 (the corpus construction the frozen v3 extends), §9 (the eval protocol pass@32 inherits its
verification semantics from). The pass@1-headlined gate this phase's standard replaces is §10's
R4, retired 2026-08-11 — `config/gates.toml`'s retirement block above `[S17]` is the record.

**Decisions.** The 2026-08-09 ranking-key decision: `plan/laptop-architecture-track.md` §3
(verified pass@32 as the ranking key, ambient-complement stratum primary). The 2026-08-11
executive decision: `plan/plan.md`, "The 2026-08-11 executive decision — R4 retired,
method-first".

**References** (keys in `references/scmd.bib`; notes in `references/notes/`):

| key | why here |
|---|---|
| `chen2021codex` | the pass@k estimator `eval.pass32_file` routes through (`scmd/eval/passk.py`, S14-verified against enumeration) |
| `prabhudesai2025diffusion` | C2 / the data-constrained scaling expectation a larger corpus tests |
| `muennighoff2023scaling` | R_D* — repeated-data tolerance under the grown corpus |
| `olausson2026twotemperatures` | confidence ordering maximises pass@1 and flattens pass@k — why the pass@32 headline interacts with sampler settings; anchor settings are pinned, not swept, here |
| `zhu2025premise` | the 43.0% calibration line stays P9's, with both qualifications — not this phase's |

**Measurements already in hand.**
- `doc/pass256-audit.md` + `tests/fixtures/scmd_passk256.json` — the pass@k curve shapes and
  costs on the v2 pilot (sampling 3.4 h / verification 19 min at 200×256×2); protocol template.
- `tests/fixtures/ambient_baseline.json` — the floor decomposition to re-measure (caveat 5).
- `reports/S19-M2-dataset.md` — the 78-source admission and the +68.9% declaration floor.
- `plan/P10-corpus/caveats.md` §17 — the pilot-shard shrink and its S21e repair.

**Gap ledger.** None open against this phase at creation. GAP-M1-007 (S21's lexer desync) and
GAP-RUNS-009's `deps_v4` reservation belong to P10 and bind the freeze, not the run.

**Re-derivation.** `[S22]`'s rows re-derive from the S22 report once emitted; until then the
phase carries no `[m]` figure of its own. The frozen shard's `corpus_id` and the S21e freeze
commit are the provenance chain every S22 figure will cite.
