# P7 — grounding

## Whitepaper sections that bind

| § | what it constrains |
|---|---|
| §3 | the `B ∪ A` clause — the *only* place that says where references must come from, and therefore the whole reason `verify()` has a stage 2 |
| §9 | the pass@k protocol, the open `n` (**pinned here at n=64, k ∈ {1,8,32}**), the five ablations, the premise-precision metric, and the two qualifications on the 43.0% line. **Amended at S7b/S15**: ablation-pair inversion, the paraphrase pair, slot-indexed utilisation, admissibility reporting, the deployment scope note. |
| §11 P3 | the "1 day eval" budget the full campaign must fit inside |
| §10 | R1 (memorisation), R2 (distractor quality), R3 (ambient reach), R7 (source vs kernel) — all read off this phase's numbers |

## External references

| key | binds | local |
|---|---|---|
| `chen2021codex` | §9's pass@k estimator — the definition `bruteforce_agree` checks against. **It requires `n ≥ k`, not `n > k`**: SCMD's `n > k` rule is its own, on a variance argument, and citing this paper for it was an error corrected 2026-08-02. What Codex calls biased is the plug-in `1 − (1 − p̂)^k`. | [notes](../../references/notes/chen2021codex.md) · [pdf](../../references/pdf/2107.03374.pdf) |
| `zhong2026parallelism` | **AFP and Kendall's τ, transcribed from §5.1 Eq. (6)/(7) with the quote in the docstring** (§3 is Preliminaries — the pointer was wrong until 2026-08-02, as was the name: AFP is Average Finalization *Parallelism*). Eq. (7) is τ-a and the paper states no tie handling. Also **R5**. | [notes](../../references/notes/zhong2026parallelism.md) · [pdf](../../references/pdf/2601.15593.pdf) |
| `zhu2025premise` | §1.1, §9 — the **43.0%** LeanHammer calibration line, which is an **upper bound, not a realised score**, and whose premises are **kernel-level while ours are source-level** | [notes](../../references/notes/zhu2025premise.md) · [pdf](../../references/pdf/2506.07477.pdf) |
| `yang2023leandojo` | §7.3's `novel_premises` split, evaluated here | [notes](../../references/notes/yang2023leandojo.md) · [pdf](../../references/pdf/2306.15626.pdf) |
| `yu2026revise` | **preservation bias** — measured at S10, confirmed here as a flat repair curve | [notes](../../references/notes/yu2026revise.md) · [pdf](../../references/pdf/2606.01026.pdf) |
| `first2023baldur` | §6 repair — **bounds C3** | [notes](../../references/notes/first2023baldur.md) · [pdf](../../references/pdf/2303.04910.pdf) |
| `chen2024premiseorder` | §9's BASE-shuffled arm, run on **both** arms — >30% lost to premise permutation alone on models that read premises as a prompt | [notes](../../references/notes/chen2024premiseorder.md) · [pdf](../../references/pdf/2402.08939.pdf) |
| `qu2021rocketqa` | the `retrieval-hard` false-negative rate, which lands on **premise precision** and therefore on how **R2** is read | [notes](../../references/notes/qu2021rocketqa.md) · [pdf](../../references/pdf/2010.08191.pdf) |

## Lean knowledge base

| note | why it matters here |
|---|---|
| [kernel-and-axioms](../../references/lean/notes/kernel-and-axioms.md) | `axioms_ok`; `native_decide` is clean, error-free and `sorry`-free and **only `#print axioms` sees it** |
| [sufficiency-source-vs-kernel](../../references/lean/notes/sufficiency-source-vs-kernel.md) | **R7** — a `simp` proof naming zero premises consumes 16 constants; the explicit version consumes 2 |
| [ambient-reach](../../references/lean/notes/ambient-reach.md) | **R3** — the default simp set is 97,393 lemmas, 27% of the premise universe, free through one admissible token |
| [hypothesis-style](../../references/lean/notes/hypothesis-style.md) | GAP-M2-009 — why `verify.py`'s admissibility stage stays |
| [minted-globals](../../references/lean/notes/minted-globals.md) | the fork candidate; if it wins, `verify()` builds a minted prelude rather than a binder list |
| [syntax-and-parsing](../../references/lean/notes/syntax-and-parsing.md) | **why `eval.gold_oracle_pass1` reads 0.985 and P8 is stopped** — the three mechanisms behind the three failing gold proofs, two of them M1's. Probes `E-resolution-is-relative-to-the-import-closure`, `E-import-mathlib-offers-a-nearer-namespace-match` |
| [infotrees](../../references/lean/notes/infotrees.md) | `TermInfo` is the only filter that is right by construction; and the codepoint offset convention every span here inherits |

## Gap ledger

| gap | state | bearing on this phase |
|---|---|---|
| **GAP-M2-008** | `open-measured-at-S7b` | **decides whether the oracle can reach 1.000 at all** |
| **GAP-M2-009** | open, recorded | admissibility stage stays; report its rejection rate |
| **GAP-M4-001** | `fix-implemented-at-S7b` | **this is `[S15]`'s stop clause.** Its three residuals ARE S15's three failing gold proofs, and `eval.gold_oracle_pass1` = `tok.repl_clean_canonical_frac` = 197/200. Its `blocks` field must gain `S15` — a node1 job, since the report and the ledger are coupled by test |
| **GAP-M7-001** | `open-measured-at-S15` | two of its sentences are refuted by files already in the repo: the populations are IDENTICAL (one fixture), and failure 3 is a harness artifact rather than a corpus defect. Corrected in the same re-emission |

## Re-derivation

```bash
SCMD_TIERS=unit,cpu,lean,gpu make test
python -m scmd.eval.cli oracle --n 200          # must be 1.000
python tools/scoreboard.py emit --module M7 --stage S15
```

Fixtures consumed: `corpus_mini` (S2, with its 20 over-count traps and 20 broken proofs carrying the
REPL's actual error positions), `ckpt_tiny` (S12), `batch_golden.npz` (S8).
