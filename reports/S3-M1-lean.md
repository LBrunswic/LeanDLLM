# S3 · M1 (lean) — Dependency resolution, canonicalisation, ambient A, two-stage verifier

**Status: green** · evidence_id `21329aa72a887e42` · git `b16e3d3ddaf3` (parent of the commit carrying this report)

> Tree was dirty at generation time. Expected for a stage report: the code this report describes is staged, not yet committed. A *training* run refuses a dirty tree instead, since its numbers would be attributable to no commit.

Plan item: Dependency resolution, canonicalisation, ambient A, two-stage verifier

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 686 | 0 | 0 | 0 | 2.4 |
| cpu | 112 | 0 | 0 | 0 | 2.7 |
| lean | 98 | 0 | 0 | 0 | 787.6 |
| **total** | **896** | **0** | 0 | 0 | |

Required tiers (gates.toml): `['unit', 'cpu', 'lean']`

### Attested on `hyperlolipop`

- tiers executed: `['unit', 'cpu', 'lean']` (declared `['unit', 'cpu', 'lean']`)
- python 3.12.13 · Linux-7.0.0-28-generic-x86_64-inconnu-with-glibc2.43
- pytest -q · 838.0s
- lean: repl `0cc6026` · mathlib `fabf563a7c95` · `import Mathlib` 3.34s · canary goal `x : ℝ
⊢ 0 ≤ |x|`
- cpu: 11 fixture(s) hashed

### Not run

Deselected by tier, not skipped. A not-run test is never a pass.

- measure/tier-not-selected: 23

## Measurements

| key | measured | target | tol | source | verdict |
|---|---|---|---|---|---|
| `canon.mean_delta` | 2.1817 | 0.0 | >= | paired over the same 10846 proofs: mean |deps| 1.1161 -> 3.2978, 23663 premises made explicit | pass |
| `canon.mean_delta_sample` | 2.35 | — | — | paired over the same 120 proofs: mean |deps| 1.1250 -> 3.4750, 282 premises made explicit | pass |
| `canon.yield` | 0.8649 | 0.5 | >= | 9381/10846 whole-proof canonicalisable calls rewritten to an explicit form the REPL re-verified (2348 of the sample were bare, i.e. named no premise at all). Per tactic: aesop 182/222, simp 9122/10536, simp_all 77/88. Outcomes: accepted 9381, error 644, repl-rejected 551, no-new-premises 257, no-suggestion 13. 23663 premises made explicit | pass |
| `canon.yield_sample` | 0.9333 | — | — | 112/120 whole-proof canonicalisable calls rewritten to an explicit form the REPL re-verified (24 of the sample were bare, i.e. named no premise at all). Per tactic: aesop 4/5, simp 105/112, simp_all 3/3. Outcomes: accepted 112, no-new-premises 4, repl-rejected 4. 282 premises made explicit | pass |
| `canon.zero_frac_delta` | -0.2438 | 0.0 | <= | paired over the same 10846 proofs: zero-dep 0.2918 -> 0.0480. Not compared against the corpus 0.2605: this population is whole-proof automation calls only, so its baseline is high by construction | pass |
| `canon.zero_frac_delta_sample` | -0.2583 | — | — | paired over the same 120 proofs: zero-dep 0.3000 -> 0.0417. Not compared against the corpus 0.2605: this population is whole-proof automation calls only, so its baseline is high by construction | pass |
| `deps.confirmed_frac_tactic` | 0.844 | 0.8 | >= | 326643/387024 deps of TACTIC proofs are also in the elaborator's `usedConstants` (plan M1-C-05). This compares the extractor to the ELABORATOR rather than to §3.2's v1 baseline, which S3 measured to be counting a different quantity. The residue is written-but-unfired `simp` arguments, which must still be in BASE for the gold proof to elaborate | pass |
| `deps.distinct_premises` | 110181 | report-only | — | distinct constants that appear in any dependency set | pass |
| `deps.files_ok` | 7995 | report-only | — | 7995 of 8169 files elaborated cleanly; 362 carry a non-empty `problems` list. The split below partitions on `problems` (7807 / 362), not on `ok` (7995 / 174) — the two partitions differ by 188 files. The run's `n_failed = 0` means every file produced a RECORD, not that every file elaborated, and the obvious worry is that non-elaborating files contribute empty dependency sets — deflating the mean and inflating zero_frac, i.e. manufacturing the very drift that forced `deps_mean_drift_max` upward. Measured, they do not: clean files 166871 proofs, mean 2.6033, zero 0.2599; problem files 16033 proofs, mean 2.5138, zero 0.2389. The problem population has a LOWER zero-dep rate and a near-identical mean, so the bias is negligible and runs opposite to the flattering direction | pass |
| `deps.k64_coverage_v2` | 0.99985 | 0.99614 | >= | fraction of proofs whose full dependency set fits K=64; §3.2 [m] v1 = 0.99614 | pass |
| `deps.local_hyps_in_deps` | 0 | 0 | <= | structural: a binder's name is excluded before resolution, so a local cannot reach `deps` at all. 553 local(s) WOULD have resolved to a premise had `isBinder` been ignored, and 16630 dot-notation projection(s) on a local were excluded — that pair IS Appendix A4's over-count | pass |
| `deps.mean_drift` | 0.6666 | 0.75 | < | |v2 - v1| / v1 against §3.2 [m] 7.785 | pass |
| `deps.mean_v2` | 2.5955 | 7.785 | <= | source-level premises over 182904 proofs; §3.2 [m] v1 = 7.785 (tactic 4.053, term 1.003) | pass |
| `deps.over_count_v1` | 17183 | report-only | — | Appendix A4's defect, counted: 553 local binder(s) that WOULD have resolved to a premise had `isBinder` been ignored, plus 16630 dot-notation projection(s) on a local. Both are excluded from `deps` by construction, which is what makes `local_hyps_in_deps = 0` a structural fact rather than an observation | pass |
| `deps.proofs` | 182904 | report-only | — | 95487 tactic-mode, 87417 term-mode (47.8%) | pass |
| `deps.self_recursive` | 958 | report-only | — | 958 of 182904 proofs (0.52%) cite the theorem they prove — structural recursion and equation-compiler alternatives. §3 cannot pose these: the TARGET would have to appear in its own BASE. Excluded from the fixture sets and from §7's instance manufacture, counted rather than dropped | pass |
| `deps.zero_frac_v2` | 0.258092 | 0.112093 | >= | proofs with no source-level premise — §3.1's automation-only bucket; §3.2 [m] v1 = 0.112093 | pass |
| `verify.gold_oracle` | 1.0 | 1.0 | >= | 200/200 human proofs verify against their own extracted BASE in their own declaration context. Verdicts: ok 200. 52 session recycles, 432.9s | pass |

## Do not proceed if

> Any local hypothesis appears in any extracted dependency set (that is the Appendix-A over-count bug
> and it would put non-premises into BASE, making the sufficiency guarantee a statement about
> nothing); or a canonicalisation is accepted without REPL confirmation; or the gold-proof oracle is
> below 1.0.

## Tier budget violations

- lean: 787.6s > 720s budget

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.
