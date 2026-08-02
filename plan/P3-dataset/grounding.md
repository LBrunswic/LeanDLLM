# P3 — grounding

## Whitepaper sections that bind

| § | what it constrains |
|---|---|
| §3 | the sufficiency guarantee; **amended at S7b** with the hypothesis-style substrate definition |
| §3.2 | corpus counts — v1's are a regex over source lines; v2 tables sit beside them |
| §5.1 | permutation invariance, which is why gold-slot uniformity is gated |
| §5.2 | **the `Lp` decision** — measured here; **resolved for the pretraining corpus at S8b** (`under_lp` on the mixed population), re-pinned into §5.4 at P4; the 128-token finetuning-surface question is Track B's |
| §5.3 | "the only route to the right slot is through the type" — what truncation attacks |
| §7 | the frequency table (a factor-100 error, corrected); tokenise once, not per epoch — **amended at S8** |
| §7.1 | the distractor tier table + the name-randomisation clause — **amended at S7b** |
| §7.2 | the data-ceiling argument, which the 160,654 corpus moves |
| §7.3 | the three splits; the temporal split deviates in *wording* (file-creation date, not per-declaration blame) and says so |
| §9 | premise precision, the ablation pair inversion, the paraphrase pair |
| §10 | R1, R2, R12–R14 |

## External references — and what each one changed

| key | binds | local |
|---|---|---|
| `robertson2009bm25` | §7.1's `retrieval-hard` | [notes](../../references/notes/robertson2009bm25.md) · *no pdf* |
| `meng2009relevance` | **GAP-M2-002's measured shape** — MePo scores `m/n` (i.e. `b = 1`) and has no `k1` at all. **Corroboration, not prediction: the sweep ran first.** | [notes](../../references/notes/meng2009relevance.md) · *no pdf* |
| `qu2021rocketqa` | the `retrieval-hard` **false-negative rate** — 70% of top-ranked unlabelled items were positives in QA. Deferred to S16, sampled per `k1`. Lands on §9's premise precision and on **R2**. | [notes](../../references/notes/qu2021rocketqa.md) · [pdf](../../references/pdf/2010.08191.pdf) |
| `wu2025alchemy` | §7.1's `near-miss` — **the same mutation, the inverse filter** (110k → 6M kept because they stay *provable*). The argument for the equivalence check, and the warning that was read backwards. | [notes](../../references/notes/wu2025alchemy.md) · [pdf](../../references/pdf/2410.15748.pdf) |
| `xin2024deepseekprover` | **hypothesis rejection** (`… : False` from the slot's own binders) — retained and pre-registered. Also "prove the negation", whose `refuted_frac` is **withdrawn with the tier it served**. | [notes](../../references/notes/xin2024deepseekprover.md) · [pdf](../../references/pdf/2405.14333.pdf) |
| `karpukhin2020dpr` | §7.1's distractor-tier construction | [notes](../../references/notes/karpukhin2020dpr.md) · [pdf](../../references/pdf/2004.04906.pdf) |
| `mikula2024magnushammer` | §7.1's dense-retrieval tier | [notes](../../references/notes/mikula2024magnushammer.md) · [pdf](../../references/pdf/2303.04488.pdf) |
| `mirzadeh2025gsmsymbolic` | §7.1's central assertion; **R2** at scale | [notes](../../references/notes/mirzadeh2025gsmsymbolic.md) · [pdf](../../references/pdf/2410.05229.pdf) |
| `chen2024premiseorder` | §5.1's motivation (>30% lost to premise permutation alone) and §9's shuffled arm — consumed at P8 | [notes](../../references/notes/chen2024premiseorder.md) · [pdf](../../references/pdf/2402.08939.pdf) |
| `yang2023leandojo` | the `novel_premises` split definition | [notes](../../references/notes/yang2023leandojo.md) · [pdf](../../references/pdf/2306.15626.pdf) |

**Tier F** — the five references behind the minted-globals candidate: Carneiro's "no universe
binding operations", Duper's per-use instantiation of declaration-level facts (its fallback — its
Skolems are internal clause symbols, never environment declarations; the minting precedent is
`mkAuxLemma` in the pinned toolchain), LEGO-Prover's globals-never-binders reification, and the
hammer moves that each fail a constraint. See `references/INDEX.md`.

## Lean knowledge base — the notes that ground this phase

| note | grounds | probes |
|---|---|---|
| [hypothesis-style](../../references/lean/notes/hypothesis-style.md) | **the substrate** — `paraphrase`, §3's admissibility, R1 | `K-hypothesis-universes-are-rigid`, `K-a-global-premise-is-polymorphic`, `K-mathlib-is-in-scope-so-admissibility-is-not-structural`, `K-an-explicit-class-binder-is-a-local-instance`, `K-sixty-four-unused-binders-are-warnings-only` |
| [minted-globals](../../references/lean/notes/minted-globals.md) | **the GAP-M2-008 fork candidate** — 11 probes added at `56eb372` | `K-a-minted-private-theorem-is-polymorphic`, `K-a-minted-def-premise-is-polymorphic`, `K-a-section-variable-is-a-binder-and-as-rigid`, `K-a-minted-def-is-the-def-not-an-opaque-variable`, `K-the-minted-name-does-not-reach-the-real-name-in-a-goal`, `K-a-paraphrase-minted-theorem-carries-the-paraphrase-form`, `K-minted-universes-must-be-declared-under-autoimplicit-false`, `K-a-minted-slot-may-always-be-a-def-and-not-always-a-theorem`, `K-a-minted-def-of-class-type-is-not-an-instance`, `K-a-let-slot-in-the-statement-is-simp-unfoldable`, `K-a-sixty-four-declaration-minted-prelude-is-warning-free` |
| [pretty-printing](../../references/lean/notes/pretty-printing.md) | **GAP-M2-006** — `scmd/lean/hypo.py`; the root-scope fix | `T-pp-is-namespace-relative`, `T-pp-proofs-elides-to-an-unparseable-marker`, `T-pp-omits-binder-types-it-thinks-are-inferable`, `T-pp-sanitizes-shadowed-names-with-a-dagger` |
| [binder-names](../../references/lean/notes/binder-names.md) | **the name randomiser's legality rules**; GAP-M2-003's fix-shape | `T-a-dotted-name-is-not-a-binder`, `T-a-keyword-is-not-a-binder`, `T-a-binder-shadows-the-global-lemma`, `T-shadowing-under-open-is-not-ambiguous` |
| [tactic-framework](../../references/lean/notes/tactic-framework.md) | S7's battery | `T-unknown-tactic-is-a-parse-error`, `T-first-commits-on-progress`, `T-simp-alone-cannot-close-it`, `T-first-with-done-backtracks` |
| [naming-convention](../../references/lean/notes/naming-convention.md) | GAP-M2-003 — 82.9% suffixed against 7.35% **cited** | `tools/measure/naming_rates.py` |
| [generated-declarations](../../references/lean/notes/generated-declarations.md) | **GAP-M2-001** — the 9,328 typeless premises | `E-generated-recursor-has-no-source`, `E-equation-lemmas-are-lazy` |

**Two probe findings that changed a design expectation, not just a note:**

- **A binder that collides with a mathlib lemma silently shadows it** — for `exact` and for `simp`
  alike, with **no warning and no ambiguity even under `open`**. Lean will never flag a generated
  slot name that collides. The randomiser's no-collision check has to be its own, against the
  environment's name table.
- **An explicit binder of class type IS a local instance.** The design expected only `[inst : …]`
  binders to join the instance set. So the substrate's instance question is
  `maxSynthPendingDepth` at K=64, not reachability — a refutation, recorded as one.

## Gap ledger

`reports/gaps/S6.json`, `reports/gaps/S7.json`, `reports/gaps/S7b.json`, `reports/gaps/S8.json`.

| gap | state | one line |
|---|---|---|
| **GAP-M2-001** | open, fix landed as a side effect | 9,263 of 9,328 rendered. **What remains is the join in `scmd/data/build.py`.** 17.8% is an upper bound. |
| **GAP-M2-002** | open, report-only | no interior optimum; head and tail disagree; re-decide at S16 |
| **GAP-M2-003** | `superseded-at-S7b` | 82.9% suffixed. Moot twice over — but **its constraint binds the new randomiser**. |
| **GAP-M2-004** | `superseded-at-S7b` | `per_example` 1.776 of 3.0 — the S7 RED |
| **GAP-M2-005** | `superseded-at-S7b` | realised mixture off by 0.2618 |
| **GAP-M2-006** | **closed at S7b** | the binder rendering; evidence `8f10a22088a17d8a` |
| **GAP-M2-007** | open | `Lp` re-derived against the verified rendering; the pretraining cut is S8b's, the finetuning cut Track B's |
| **GAP-M2-008** | **`open-measured-at-S7b`** | universe rigidity. **The fork.** Artifacts: `$data_root/data/goldhyp_v1/` on node1. |
| **GAP-M2-009** | open, recorded | admissibility is not structural; `verify.py` stage 1 stays |
| **GAP-M4-001** | open, inherited by S8's label builder | position-aware occurrence filter; `references/SOLUTIONS.md` #2 |
| **GAP-F2-001** | superseded at S6 | 0.611 measured against an estimated 0.668 |

## `references/SOLUTIONS.md` — read before searching for a library

Two rows land squarely in this phase, and **both say the work is already in-repo**:

- **#1 — GAP-M2-001.** No external solution and none needed. `lean_src/DumpEnvNames.lean` already
  walks the whole `import Mathlib` environment and already binds `ci`; `DumpModuleDecls.lean`
  already does `ppExpr ci.type`. The real decisions are local: `render_premise`'s `_from_source`
  deletes a leading token and would mangle a `pp_type`, and a pp_type slot truncates far more often —
  so `premise.under_lp_frac` must be re-measured on the **mixed** population.
- **#2 — GAP-M4-001.** The filter already exists. `ident_atoms` (`scmd/lean/deps.py`) selects on
  `kind == "TermInfo"`; `dep_occurrences` (`scmd/tok/align.py`) calls the pure lexer `lean_atoms`
  instead. **A call-site change, not a search.**

## Re-derivation

```bash
make shards                                     # node1 — rebuilds corpus_v1
python -m scmd.data.cli stats --shards $SCMD_DATA/shards/<corpus_id>
python tools/scoreboard.py emit --module M2 --stage S7b
python tools/scoreboard.py verify reports/
```

`make nearmiss` **will not run again** — the tier is withdrawn and the 109 MB bank is kept as the
paraphrase tier's raw material.

Measurement scripts: `tools/measure/naming_rates.py` (cited vs declared name morphology);
`tools/measure/slot_closure.py` (S7c — slot-scope resolvability, the filtered-draw pricing, and the
position-impossible dep census; fixture `tests/fixtures/slot_closure.json`, `[m]` node1).
Artifacts on node1: `$data_root/shards/corpus_v1`, `$data_root/data/goldhyp_v1/`.
