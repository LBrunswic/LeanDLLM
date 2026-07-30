# LeanDLLM — SCMD

## What this project is

**SCMD** (Set-Conditioned Masked Diffusion) is a proposed from-scratch, Lean-in/Lean-out masked
diffusion prover. Input: a `TARGET` Lean statement plus `BASE`, a list of premise statements carrying a
**sufficiency guarantee** (a proof of `TARGET` exists using only `BASE` + a frozen ambient theory `A`).
Output: Lean proof source. Training instances are manufactured from mathlib4 by taking a theorem, its
source-level dependencies as `BASE`, and padding with distractors.

Current state: **implementation in progress. S0, S0b, S1 green; S2 INCOMPLETE. `reports/SCOREBOARD.md`
is authoritative — read it first.** The staged plan lives at
`~/.claude/plans/read-the-whitepaper-design-warm-micali.md` (19 stages, S0…S18).

**Next action: finish S2.** `scoreboard.py` reports it INCOMPLETE because the corpus-wide extraction
over the 8,169 files has not run, so four `required_measurements` in `config/gates.toml` are
unreported: `corpus.theorem_headers_seen`, `corpus.parsed_blocks_v2` (floor **182,250** — the
source-regex baseline is a floor the REPL extractor must beat, not a target), `corpus.declarations_v2`
(≈221,262) and `corpus.distinct_names_v2` (≈186,442). The extractor and its 240 tests are done and
green; only the measurement is missing. **S3 is gated on it** — do not start dependency resolution on
an extractor whose corpus-wide behaviour is unverified.

One obstacle to plan for: `infotree: "full"` returns the entire elaboration tree, which killed a REPL
session outright on a large module and produced 19.5 MB of fixtures before pruning. A corpus run needs
`ReplPool` (which replaces a poisoned worker), `prune_infotree` on anything retained, and probably a
per-file size ladder. Measured pool throughput on node1: 15.09× at 24 workers, ~0.74 GB marginal Pss
per worker, so 24 workers cost ~18 GB of 94 — the pool is CPU-bound, not RAM-bound.
`whitepaper.md` is v1.1 and is being amended to v1.2 as each stage measures a correction (v1.1 will
be preserved at `references/whitepaper.v1.1.orig.md`, as v1.0 already is). No `[m]` figure is ever
altered — new measurements are added as new rows with their own provenance.

Target hardware is `node1` (i9-14900K / 94 GB / 1× RTX 4090 24 GB, 161 TFLOPS BF16 measured).
Two tiers: **pilot-40M** (47.0M params, 100 epochs in 21.5 h) and **main-150M** (144.8M, 2.39 days).

### Where you are, and where node1 is

**You are almost certainly NOT on node1.** Development happens on the laptop `hyperlolipop`
(RTX 4090 *Laptop*, 16 GB VRAM, 45 GB RAM, no `/data`); node1 is remote and reachable as
`ssh node1`. Consequences worth internalising before running anything:

- The laptop **can** run the Lean tier — the pinned REPL is built at `0cc6026` and mathlib v4.31.0
  has all 8,176 oleans. It **cannot** carry a throughput, MFU or peak-VRAM claim: different GPU
  part, different power cap, torch 2.13.0+cu130 against node1's measured 2.10.0+cu128. Those live
  in the `gpu24`/`measure` tiers, which are node1-only, and a stage gate refuses a laptop
  attestation for them.
- `origin` is a **bare repo on node1** at `/data/git/LeanDLLM.git`. Both hosts commit. From node1
  that path is local, so a multi-day run records its own results with no network.
- All generated data lives at `$data_root` (`/data/scmd` on node1), **outside the repo tree** — not
  a `.gitignore` entry but a path that cannot be committed at all.
- Nothing is hardcoded and nothing environmental comes from `__file__`: paths resolve through
  `config/hosts/<hostname>.toml`. An unknown host is a hard error, deliberately, because a fallback
  would silently point at the wrong mathlib. Run `make doctor` first when anything looks wrong.

### Repo map

| path | what |
|---|---|
| `scmd/common/` | paths, config, **frozen schemas**, rng, ids, logging. No heavy imports — `import scmd` must work on a bare interpreter. |
| `scmd/lean/` | **M1** — the only module that talks to Lean. Nothing else may spawn `lake`/`lean`/`repl`. |
| `scmd/tok/` | **M4** — artifacts, layout codec, encode/decode, pointer rendering, alignment. |
| `scmd/data/` | **M2** — shard schema, splits, distractors, per-epoch assembly, ablations. |
| `scmd/model/` | **M3** — architecture, objectives, samplers, repair. Never imports `scmd.lean`. |
| `scmd/train/` | **M5** — loop, EMA, checkpoints, metric store, supervisor. |
| `scmd/eval/` | **M7** — pass@k, the five §9 ablations, the R4 gate. |
| `scmd/report/` | **M6** — dashboard; the same `render()` produces the live page and the committed report. |
| `config/gates.toml` | **pre-registered** required tiers and thresholds per stage. Moving one needs a commit that says why. |
| `reports/` | committed evidence: one `<stage>.json` + rendered `.md` per stage, plus `SCOREBOARD.md`. |

### Working rules that are enforced, not suggested

- **Tiers, not skips.** `SCMD_TIERS` selects; an unselected tier is *deselected at collection*, and
  a **selected** tier whose dependency is missing is a **session error**. A skipped Lean test is
  exactly the evidence a commit claims to carry, so it must never pass silently.
- **`status` is computed.** `green` needs every tier `gates.toml` declares to have executed, zero
  failures, zero XPASS, and every capability attestation to validate. `INCOMPLETE` is not a milder
  green. `tools/scoreboard.py verify` re-derives each report and runs in `pre-commit`.
- **Reports are generated, never written.** `make report STAGE=S1 MODULE=M1` runs the suite itself.
- **The `Host:` trailer is checked against `hostname`.** You cannot commit `Host: node1` from the
  laptop. Commit from the host that ran the tests.
- **`xfail(strict=True)` with a GAP id is the only way to record a known gap** — fixing it turns the
  suite red, which forces the report update.

### Known blocking gap

**GAP-TOK-001**: the shipped `lean_ws32k.json` has `decoder: null` and a `WhitespaceSplit`
pre-tokenizer, so `decode()` destroys all whitespace, newlines and indentation. Lean 4 is
indentation-sensitive, so that artifact **cannot emit compilable multi-line Lean** and verified
pass@k is unmeasurable on it — §4's *compression* numbers stand, but §11's "P1 done" does not. Fixed
at S4 by a Metaspace + layout-codec retrain of both 16k and 32k (measured 4.238 / 3.941 chars/token,
byte-exact round-trip). The legacy artifact stays vendored read-only, pinned at 4.809 by test and
never trained on. Four further gaps (GAP-M1-001/002, GAP-M3-001, GAP-F2-001) are recorded in
`reports/S0-M0-harness.md`.

### The three claims the project rests on

- **C1** — with `BASE` given and sufficient, proving becomes *selection and arrangement over a finite
  presented set*, the regime where discrete diffusion beats autoregression.
- **C2** — masked diffusion tolerates ~100 epochs of repeated data (R_D\* ≈ 513) where AR saturates far
  sooner, so the same 31.6M-token corpus supports a much larger diffusion model.
- **C3** — masked diffusion makes *localised*, verifier-guided proof repair native rather than bolted on.

### The gate

**R4 kills the project.** Do not start the 2.4-day main run until pilot-40M beats a matched
autoregressive baseline on verified pass@1. Everything else is downstream of that.

---

## Reference library

`references/` is the archived evidence for every external claim in the whitepaper. Read
`references/INDEX.md` first — it has the full table, a coverage-by-claim matrix, and provenance.

| what | where |
|---|---|
| Full index + coverage matrix | `references/INDEX.md` |
| Per-paper notes (verbatim quotes, caveats) | `references/notes/<key>.md` |
| Archived PDFs | `references/pdf/<arxiv-id>.pdf` — 28 of 29 |
| BibTeX | `references/scmd.bib` |
| **Citation audit** | `references/DISCREPANCIES.md` |
| Pre-correction whitepaper | `references/whitepaper.v1.0.orig.md` |

### Index

Keyed as in `scmd.bib`. "Substantiates" points at the whitepaper section that needs it.

| key | paper | substantiates | local |
|---|---|---|---|
| `prabhudesai2025diffusion` | Diffusion Beats AR in Data-Constrained Settings (NeurIPS 2025) | **C2**, §2.3, §7.2 | [notes](references/notes/prabhudesai2025diffusion.md) · [pdf](references/pdf/2507.15857.pdf) |
| `ye2025beyond` | Beyond Autoregression / MGDM (ICLR 2025) | **C1** | [notes](references/notes/ye2025beyond.md) · [pdf](references/pdf/2410.14157.pdf) |
| `muennighoff2023scaling` | Scaling Data-Constrained LMs (NeurIPS 2023) | **C2** — origin of R_D\* | [notes](references/notes/muennighoff2023scaling.md) · [pdf](references/pdf/2305.16264.pdf) |
| `zhu2025premise` | Premise Selection for a Lean Hammer | §1.1, §9 — the 43.0% bar | [notes](references/notes/zhu2025premise.md) · [pdf](references/pdf/2506.07477.pdf) |
| `wang2026diffusionproof` | Diffusion-Proof | §1.1, **C3** | [notes](references/notes/wang2026diffusionproof.md) · [pdf](references/pdf/2606.19315.pdf) |
| `leang2026pythagoras` | Pythagoras-Prover | §6 tactic masking, §2.2, **R8** | [notes](references/notes/leang2026pythagoras.md) · [pdf](references/pdf/2606.12594.pdf) |
| `sahoo2024mdlm` | MDLM (NeurIPS 2024) | §6 forward process, `1/t` NELBO | [notes](references/notes/sahoo2024mdlm.md) · [pdf](references/pdf/2406.07524.pdf) |
| `first2023baldur` | Baldur (ESEC/FSE 2023) | §6 repair — **bounds C3** | [notes](references/notes/first2023baldur.md) · [pdf](references/pdf/2303.04910.pdf) |
| `du2026a3` | A3: AR Models Rival Diffusion at ANY-ORDER Generation | **challenges C1/C2 and R4** | [notes](references/notes/du2026a3.md) · [pdf](references/pdf/2601.13228.pdf) |
| `vinyals2015pointer` | Pointer Networks (NeurIPS 2015) | §5.3 pointer head | [notes](references/notes/vinyals2015pointer.md) · [pdf](references/pdf/1506.03134.pdf) |
| `zaheer2017deepsets` | Deep Sets (NeurIPS 2017) | §5.1 invariance | [notes](references/notes/zaheer2017deepsets.md) · [pdf](references/pdf/1703.06114.pdf) |
| `lee2019settransformer` | Set Transformer (ICML 2019) | §5.1 mechanism + cost | [notes](references/notes/lee2019settransformer.md) · [pdf](references/pdf/1810.00825.pdf) |
| `karpukhin2020dpr` | Dense Passage Retrieval (EMNLP 2020) | §7.1 distractor tiers | [notes](references/notes/karpukhin2020dpr.md) · [pdf](references/pdf/2004.04906.pdf) |
| `robertson2009bm25` | BM25 and Beyond (FnTIR 2009) | §7.1 `retrieval-hard` | [notes](references/notes/robertson2009bm25.md) · *no pdf* |
| `yang2023leandojo` | LeanDojo / ReProver (NeurIPS 2023) | §1.1, §7.3 `novel_premises` | [notes](references/notes/yang2023leandojo.md) · [pdf](references/pdf/2306.15626.pdf) |
| `xin2025realprover` | REAL-Prover | §1.1 premise-conditioned AR | [notes](references/notes/xin2025realprover.md) · [pdf](references/pdf/2505.20613.pdf) |
| `ren2025deepseekproverv2` | DeepSeek-Prover-V2 | §9 scale context | [notes](references/notes/ren2025deepseekproverv2.md) · [pdf](references/pdf/2504.21801.pdf) |
| `hoffmann2022chinchilla` | Chinchilla (NeurIPS 2022) | §2.3 every optimal N | [notes](references/notes/hoffmann2022chinchilla.md) · [pdf](references/pdf/2203.15556.pdf) |
| `chowdhery2022palm` | PaLM (JMLR 2023) | §2.2 MFU definition | [notes](references/notes/chowdhery2022palm.md) · [pdf](references/pdf/2204.02311.pdf) |
| `chen2021codex` | Codex | §9 pass@k estimator | [notes](references/notes/chen2021codex.md) · [pdf](references/pdf/2107.03374.pdf) |
| `zhong2026parallelism` | Parallelism & Generation Order in MDLMs | §9 AFP/τ, **R5** | [notes](references/notes/zhong2026parallelism.md) · [pdf](references/pdf/2601.15593.pdf) |
| `arriola2025blockdiffusion` | Block Diffusion / BD3-LM (ICLR 2025) | §6 length, **R6/R8** | [notes](references/notes/arriola2025blockdiffusion.md) · [pdf](references/pdf/2503.09573.pdf) |
| `nie2025llada` | LLaDA | §6 sampling, **R10** | [notes](references/notes/nie2025llada.md) · [pdf](references/pdf/2502.09992.pdf) |
| `wu2025fastdllm` | Fast-dLLM | §6 parallel decoding | [notes](references/notes/wu2025fastdllm.md) · [pdf](references/pdf/2505.22618.pdf) |
| `wu2025fastdllmv2` | Fast-dLLM v2 | §1.1, **R11** | [notes](references/notes/wu2025fastdllmv2.md) · [pdf](references/pdf/2509.26328.pdf) |
| `sun2023difusco` | DIFUSCO (NeurIPS 2023) | §5.3 subset-selection precedent | [notes](references/notes/sun2023difusco.md) · [pdf](references/pdf/2302.08224.pdf) |
| `kapur2024syntaxtrees` | Diffusion On Syntax Trees | scale-up: typed denoising | [notes](references/notes/kapur2024syntaxtrees.md) · [pdf](references/pdf/2405.20519.pdf) |
| `shao2026constrained` | Constrained Code Generation with Discrete Diffusion | scale-up: constraints in the loop | [notes](references/notes/shao2026constrained.md) · [pdf](references/pdf/2605.16829.pdf) |
| `wu2021int` | INT (ICLR 2021) | §11 P5 saturation generator | [notes](references/notes/wu2021int.md) · [pdf](references/pdf/2007.02924.pdf) |

---

## Citation hygiene

**All post-cutoff arXiv IDs in this project are real and verified — do not re-litigate them.**
`2606.19315`, `2606.12594`, `2605.16829`, `2601.15593`, `2601.13228` were each fetched and confirmed on
2026-07-29. Nothing in the whitepaper's bibliography is fabricated, and every load-bearing number
(43.0%, R_D\* 513/32, 6M/303M/13B, `C_crit ≈ 192·U^2.174`) is confirmed verbatim against the archived
PDF.

**Prefer `references/pdf/` over re-searching.** The audit found that a web-retrieved summary misreported
`prabhudesai2025diffusion`'s critical-compute fit as `2.12×10^15 · U^2.174` (actual:
`2.12×10^1.956 · U^2.174`), which made a correct constant look 13 orders of magnitude wrong. Quotes in
`notes/` are reproducible with `pdftotext -q references/pdf/<id>.pdf - | grep -n '<phrase>'`.

**When editing `whitepaper.md`:**
- Never alter a figure marked **[m]** — those are this repo's own measurements of mathlib/`node1` and
  are not externally verifiable. **[d]** marks derived quantities; show the derivation.
- Cite by bib key inline (e.g. `` `sahoo2024mdlm` ``) and add a row to Appendix B.
- New external claims need a note file in `references/notes/` with a verbatim quote, not a paraphrase.

**Open items from the audit** (`references/DISCREPANCIES.md`, "Unsourced risks"): ten design risks
surfaced from the sources. Four were added to §10 as **R8–R11** (length-driven diffusion instability,
pointer/vocab logit competition, `<pad>` early termination, cheap AR→diffusion adaptation). The
remaining six are logged but not applied — notably that `C_crit` is a validation-loss crossover while
R4's gate is pass@1, and that C2's repetition tolerance was fitted on natural language rather than
Lean.
