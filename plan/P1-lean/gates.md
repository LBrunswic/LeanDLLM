# P1 — gate details

> **`config/gates.toml` `[S1]`, `[S2]`, `[S3]` are authoritative.** Values below are snapshots.

## `[S1]` — REPL driver, GAP-M1-001 fix, `ReplPool`

| | |
|---|---|
| required tiers | `unit`, `lean` |
| required measurements | `lean.import_wall_s`, `lean.reused_cmd_s`, `lean.marginal_pss_gb`, `lean.pool_speedup_16`, `lean.pool_total_pss_gb_24` |

| key | role |
|---|---|
| `reused_cmd_s_max` | a warm command must stay warm — the GAP-M1-001 contamination signature is this number rising to ~9 s |
| `import_over_reuse_min` | the import/reuse ratio; proves the environment is actually being reused rather than rebuilt |
| `pool_speedup_16_min`, `pool_speedup_24_min` | the pool is worth its complexity |
| `marginal_pss_gb_max`, `pool_total_pss_gb_max_24` | what sets pool size under 94 GB |
| `orphan_processes_max` | hard zero, after 100 induced crashes |

**`do_not_proceed_if`** — a timeout classified as not-clean rather than as a timeout; or the session
not poisoned after a timeout; or **the REPL absent on node1**, which would leave the `lean` tier
INCOMPLETE for every later stage.

That last clause is the one to notice: it is a gate on one stage that exists to protect the
*evidence chain* of eight later ones.

---

## `[S2]` — extraction, tactic spans, fixtures

| | |
|---|---|
| required tiers | `unit`, `cpu`, `lean` |
| required measurements | `corpus.theorem_headers_seen`, `corpus.parsed_blocks_v2`, `corpus.declarations_v2`, `corpus.distinct_names_v2` |

| key | role |
|---|---|
| `theorem_headers_min`, `parsed_blocks_min` | **floors, not targets.** The source-regex baseline is what the REPL extractor must beat. A REPL pass that parses *fewer* blocks than a regex has a bug. |
| `span_text_exact_frac` | 1.0 against the REPL's own `tactic` text, byte-exact |
| `corpus_mini_bytes_max` | keeps the committed fixture set small enough to stay in git |

**`do_not_proceed_if`** — span extraction not byte-exact against the REPL's own text; or a failure
on a Unicode-heavy line (a byte-indexed implementation passes the ASCII case and fails this one); or
the REPL extractor parsing fewer blocks than the regex floor.

---

## `[S3]` — deps, canonicalisation, ambient `A`, verifier

| | |
|---|---|
| required tiers | `unit`, `cpu`, `lean` |
| required measurements | `deps.mean_v2`, `deps.k64_coverage_v2`, `deps.zero_frac_v2`, `canon.yield`, `canon.zero_frac_delta`, `canon.mean_delta`, `verify.gold_oracle` |

| key | role |
|---|---|
| `local_hyps_in_deps_max` | **hard zero.** This is the Appendix-A over-count bug; a local hypothesis in `deps` puts a non-premise into `BASE` and makes the sufficiency guarantee a statement about nothing. |
| `gold_oracle_min` | 1.0. If gold proofs do not verify, everything downstream measures the harness. |
| `k64_coverage_v2_min`, `deps_mean_v2_max`, `zero_frac_v2_min` | **directional predictions of the whitepaper**, not tolerances. Appendix A predicts the REPL extractor *tightens* the regex baseline, so v2 must have lower mean, higher coverage and more zero-dep. If one fails, the whitepaper is wrong — not the test. |
| `deps_mean_drift_max` | bounds how far "tighter" may go before it is a bug rather than a fix |
| `deps_confirmed_frac_tactic_min` | the elaborator-confirmed share |
| `canon_yield_min`, `canon_zero_frac_delta_max`, `canon_mean_delta_min` | canonicalisation must reduce zero-dep and increase mean `|deps|`, or it is not doing its job |

**`do_not_proceed_if`** — any local hypothesis in any extracted dependency set; or a canonicalisation
accepted without REPL confirmation; or the gold-proof oracle below 1.0.

**Disclosed deviation:** `SCOREBOARD.md` shows `dev = 1` for S3. Read the `DEVIATION` block in
`gates.toml` `[S3]` before reading the row as an unqualified green.

---

## The `measured-v1` vs `measured-v2` contract

Not a gate block, but it is judged here and it is the sharpest thing in the phase.

The committed histogram digest is the **frozen source-regex measurement** and never changes. The
production REPL-resolved extractor produces v2. The assertions:

- per-theorem `deps_v2(t) ⊆ deps_v1(t)` on all 60 fixtures — additions require an
  individually-justified whitelist entry;
- directional: `mean(v2) ≤ mean(v1)`, `K64_coverage(v2) ≥ 0.99614`, `zero_dep(v2) ≥ 0.112093`;
- bounded drift: `|Δmean| / 7.785 < 0.40`.

These are **falsifiable predictions of the whitepaper**. Treating a failure as a test bug is the
error the whole construction is designed to prevent.
