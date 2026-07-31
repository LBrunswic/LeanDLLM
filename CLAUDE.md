# LeanDLLM — SCMD

## What this project is

**SCMD** (Set-Conditioned Masked Diffusion) is a proposed from-scratch, Lean-in/Lean-out masked
diffusion prover. Input: a `TARGET` Lean statement plus `BASE`, a list of premise statements carrying a
**sufficiency guarantee** (a proof of `TARGET` exists using only `BASE` + a frozen ambient theory `A`).
Output: Lean proof source. Training instances are manufactured from mathlib4 by taking a theorem, its
source-level dependencies as `BASE`, and padding with distractors.

Current state: **implementation in progress. S0…S6 green. `reports/SCOREBOARD.md`
is authoritative — read it first.** The staged plan lives at
`~/.claude/plans/read-the-whitepaper-design-warm-micali.md` (19 stages, S0…S18).

**`WORK_REVIEW.md` audits the built work against that plan.** Third edition, 2026-07-31 16:50 UTC,
with closes worked since: **26 findings · 22 closed · 4 open, none blocking.** Every close claimed by
`f7b676f` and `9085797` was re-verified and every one holds; WR-03 (the corpus canonicalisation run)
and WR-21 (the superseded-`deps_v2` defaults) closed after that edition shipped, in `2a85254` and
`b1ce008`. What remains is record-level: WR-22, WR-24, WR-25, WR-26. Read it before claiming a stage,
close findings in the commit that carries the evidence, and re-audit with the **`stage-audit`** skill
(`.claude/skills/stage-audit/`), which re-runs every `Verify` command and checks each `Close by`
clause was really satisfied rather than merely claimed.

**Next action: S7 — `bm25.py` and `nearmiss.py`, the distractor retrieval tiers.** S8's label
builder inherits **GAP-M4-001** (a position-aware occurrence filter).

**S6 moved `Lp` from 32 to 64, and that is the most expensive correction in the project.** A
truncation budget cannot be sized from a mean. Over the 100,853 distinct premises any dep set
cites, rendered as mathlib's own signature at ms16k **[m]**:

| `Lp` | 24 | **32** | 40 | 48 | 56 | **64** | 80 |
|---|---|---|---|---|---|---|---|
| distinct premises fitting | 0.400 | **0.611** | 0.755 | 0.844 | 0.896 | **0.928** | 0.962 |
| weighted by citation | 0.592 | 0.772 | 0.869 | 0.921 | 0.949 | 0.965 | 0.981 |

GAP-F2-001 estimated 0.668; it is 0.611, and the fallback `gates.toml` named (`Lp→40`) reaches
0.755. **Encoder length went 2,176 → 4,224 tokens/example, so §5.4's ms/step, epochs/day, peak VRAM
and the 2.39-day / 21.5-hour headlines are superseded and pending re-measurement at S9 on node1.**
They are marked as pending in §5.2/§5.4 rather than silently left standing.

The corpus is at `$data_root/shards/corpus_v1` — **160,654 examples**, sufficiency 1.0, zero
leakage on all three splits, `corpus_id 6776fcb5c8fd4521`. Re-derivable with `make shards` (node1).

S4 and S5 are done and **GAP-TOK-001 is closed**. `scmd/tok/artifacts/{ms32k,ms16k}/tokenizer.json`
are committed beside a `CARD.json` recording the split, alphabet and holdout figures; `legacy/` is
the read-only exhibit. Every figure **[m]**, re-derivable with `make tok-holdout` (no Lean
toolchain), `make tok-roundtrip` and `make tok-align` (node1 — they read S2's `records.jsonl`), and
`make tok-repl` (a live REPL):

| | legacy | ms32k | ms16k |
|---|---|---|---|
| chars/token, 408-file holdout | **4.8094** | **4.0888** | **3.8206** |
| holdout files recovered | **0 / 408** | 408 / 408 | 408 / 408 |
| corpus texts recovered | — | **393,857 / 393,857** | **393,857 / 393,857** |
| `<unk>` | — | 0 | 0 |
| proofs above `Ly`=384 | — | 0.58% | 0.69% |

S5: span↔token alignment **0.9967**, separability **1.000000**, gold-label render **1.0** over
196,929 blocks, and 200/200 gold proofs still verify after `decode(encode(p))`.

Six things S4/S5 learned that later stages must not rediscover:

- **A destructive pre-tokenizer cannot be fixed by adding a decoder.** `WhitespaceSplit` throws the
  separators away at ENCODE time. The layout has to become tokens: `↵<n>` for a newline plus its
  indent, Metaspace for the rest. Both markers occur 0 times in mathlib, and `LayoutCodec.check`
  raises rather than producing an ambiguous string.
- **Metaspace maps *any* whitespace to a space on decode** — a tab would round-trip to a space with
  nothing raised, GAP-TOK-001 one layer down. The codec accepts `' '` and `'\n'` only.
- **A leading space in the codec is worth 2.74% of the corpus's tokens.** Every statement and proof
  is a FRAGMENT starting at position 0, so without it each one pays the unmerged bare form of its
  first word. The 408-file holdout cannot see this — one file is one fragment — and HF's
  `prepend_scheme="always"` is not a fix: it adds conditionally and strips unconditionally.
- **`sorted(glob.glob(...))` is not `sorted(Path.rglob(...))`.** `'.'` sorts before `'/'` as a
  character and after it as a boundary, so the two orders differ from index 12 of mathlib. Same
  8,169 files, same 7,761/408 sizes, and **34 of 408 holdout files different** once the seed-0
  shuffle turns order into membership. `scmd.tok.split` is the one definition.
- **Masking granularity cost 3.40% of the token budget, deliberately.** A tactic ends immediately
  before `;`, `)` or `⟩` often enough that BPE merged the two and alignment was 0.9609. Nothing
  reaches the pre-registered 0.995 without isolating `)`; isolating it *everywhere* costs 5.00% and
  a pre-token-*final* one costs 3.40%. The whole ten-point frontier is in `[S4.thresholds]`. Note
  `span_separable_frac` was **1.000000 before and after** — no tactic ever shared a token with
  another tactic, so §6's masking was never at risk; the 3.40% buys boundary exactness, not
  correctness.
- **A pointer label cannot be made by substituting into a tokenisation.** `simp only [Set.mem_setOf]`
  tokenises as `▁[Set.mem` + `_setOf]`: the premise shares tokens with both brackets. Labels are
  built by cutting the codec string at the occurrence and encoding the pieces, which is also what
  makes the render exact by construction.

S3 is done. Its artifact is `$data_root/corpus/deps_v3/deps.jsonl` (one JSON line per module, every
theorem's resolved `deps`), re-derivable with `python -m scmd.lean.cli deps-summary` and no Lean
toolchain. Headline figures, all **[m]**: mean `|deps|` **2.5955** against §3.2's v1 7.785, K=64
coverage **0.99985**, zero-dependency **25.8%**, elaborator-confirmed **84.4%**, local hypotheses in
`deps` **0**, gold-proof oracle **1.000** over 200 targets. The corpus canonicalisation pass is at
`$data_root/corpus/canon_v1/canon.jsonl` — 10,846 attempts, yield **0.8649**, **23,663 premises made
explicit**, zero-dep 0.2918 → 0.0480 on that bucket, 13.9 min at 16 workers.

Four things S3 learned that later stages must not rediscover:

- **A dotted declaration NAME opens its own namespace.** `theorem Foo.b : True := a` resolves `a` to
  `Foo.a`; `theorem b2` does not. 16.2% of mathlib declarations write part of the namespace into the
  name, and reading the namespace as `full_name` minus `source_name` silently mis-resolves all of
  them. `namespace_of` is `full_name` minus its LAST component.
- **`Target.render` must preserve that prefix and the value separator.** Renaming to a bare
  `scmd_target` moves the proof out of its namespace; and the separator is not always `:=` — it is
  `=>` for equation-compiler alternatives and structure fields, `<|` for a piped value. `value_sep`
  carries it verbatim.
- **The cheap verifier stage may only reject what it can justify.** It has no `usedConstants`, so it
  must defer on an ambiguous name; and its lexer must skip comments and dot-notation on a term, or it
  rejects correct proofs for premises that exist only in prose.
- **`verified` is three conjuncts.** `closed ∧ admissible ∧ axioms_ok`. `native_decide` is clean,
  error-free and `sorry`-free, and only `#print axioms` sees it.
- **A declaration's context must be built as a CHAIN, never per target.** The contexts of one file's
  targets are nested, and the REPL retains every environment it creates whatever a cache does with
  its reference. Elaborating the full prefix per target took node1 from 90 GB available to 2 and had
  to be killed; elaborating one prefix per chunk and a small delta per target ran the same work in
  13.9 min with memory flat at 87 GB.

Four things S2 learned, kept because they still bind:

- **`infotree: "full"` is mandatory.** The cheaper `"original"` returns *zero* declarations: it filters
  out the `CommandInfo` declaration roots. There is no cheaper rung, so the "size ladder" question is
  closed. What works instead: never RETAIN a full infotree, a heavy-file admission gate
  (`HeavyGate`, 8 of 16 workers), size-scaled timeouts, and interleaved scheduling. Sixteen concurrent
  heavy files reached 71 GB of 94 and blew every budget; the shipped configuration holds ~36 GB.
- **`set_option … in` / `open … in` / `variable … in` NEST the declaration.** Reading only infotree
  roots lost 9,636 theorem headers — 5.2% — spread over 2,855 files so thinly that no per-file check
  saw it. `wrapped_decl` unwraps a level at a time, and the wrapper text is kept as `prefix_source`
  because a proof that only elaborates under `set_option maxHeartbeats 400000 in` will not verify
  without it. **S3's verifier must re-emit the prefix.**
- **`private` declarations are in the corpus** (2,736 of them), recovered via `privateToUserName?`.
  They are legitimate TARGETs and never premises — no other module can cite them — so §7's premise
  universe must filter on `is_private`.
- **177 files do not elaborate cleanly under the REPL** and 40 more have failing decl dumps. NOT
  heartbeat exhaustion — the lakefile sets no heartbeat option, and a 14-file sample contains zero.
  It sets `pp.unicode.fun`, `autoImplicit false` and `maxSynthPendingDepth 3`, and re-applying those
  fixes 6 of the 7 sampled files that had a real elaboration error; the other 7 of 14 fail only the
  decl dump. `env_cache.declaration_context` re-applies all three, so S3's verifier is unaffected.

§3.2's v1 corpus figures are a regex over source lines, not a count of declarations; §3.2 now carries
v2 tables beside them for both the corpus counts and `|deps|`, and `gates.toml` records every gate
that has moved, removals included. Measured pool throughput
on node1: 15.09× at 24 workers, ~0.74 GB marginal Pss per worker — CPU-bound, not RAM-bound.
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
- Both hosts run **conda** environments, and node1's is `~/miniconda3/envs/scmd` (python 3.13.14,
  torch 2.10.0+cu128). It replaced a `--system-site-packages` venv on 2026-07-30, after a workstation
  update moved the system python 3.13 → 3.14 and removed 3.13: the venv's interpreter resolved to
  3.14, its `lib/python3.13` tree became unreachable, and the torch it had inherited from
  `~/.local/lib/python3.13` was left serving no interpreter at all. **A venv does not own its python;
  a conda env does**, and §2.2/§5.4's throughput figures are only comparable while the interpreter and
  the torch build stay pinned by the project rather than by apt. `PYTHONNOUSERSITE=1` is mandatory —
  a conda interpreter puts the user site *ahead* of its own site-packages, and the orphaned 3.13 tree
  is still there — so the `Makefile` exports it and `conda activate scmd` sets it.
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
| `scmd/tok/` | **M4** — artifacts, layout codec, encode/decode, pointer rendering, alignment. `pure.py` is a second implementation of encode/decode for node1 (no `tokenizers` there) and is parity-tested id-for-id against the HF path on every committed fixture. |
| `scmd/data/` | **M2** — shard schema, splits, distractors, per-epoch assembly, ablations. `splits.file` CALLS `scmd.tok.split.seed0_split` rather than reimplementing it, so "byte-identical" is true by construction. `ablate.DepsRemoved` requires `acknowledged=True`. |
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

### Known gaps

**No blocking gap is open.** GAP-TOK-001 — the shipped `lean_ws32k.json` had `decoder: null` and a
`WhitespaceSplit` pre-tokenizer, so `decode()` destroyed all whitespace, newlines and indentation —
**closed at S4**, evidence in `reports/S4-M4-tokenizer.md` and the ledger at `reports/gaps/S4.json`.
The legacy artifact stays vendored read-only and is pinned by a NEGATIVE test in both directions:
4.8094 chars/token and **0 of 408** holdout files recovered, so the defect stays measurable instead
of becoming a paragraph.

**GAP-M2-001, opened at S6 and the one S7/S8 must act on.** 34,978 of 196,929 parsed blocks (17.8%)
are dropped because at least one resolved dependency has no declaration record in S2's extraction,
so there is no type to put in a BASE slot — 9,328 of the 110,181 cited premises are environment
names (auto-generated projections, recursors, `to_additive` derivations) that a SOURCE extraction
never produced a record for. The corpus is 160,654 against §3.2's 182,250, which moves §7.2's
data-ceiling arithmetic. The fix is one `import Mathlib` REPL pass for those 9,328 types, the same
shape as `env-names`. Dropping is correct until then: emitting an example with a missing slot would
make §3's sufficiency guarantee false, which `sufficiency_frac = 1.0` exists to prevent.

Four gaps remain, none blocking. **GAP-M4-001** is the one S8 must act on: `dep_occurrences` matches
a premise by TEXT, so it also matches an identifier that is not a term reference, and expanding a
case-alternative label to its full name breaks the proof — `| one =>` becomes `| Submonoid.one =>`
and Lean answers `Invalid alternative name`. Measured: `tok.repl_clean_canonical_frac` 196/200. The
string property is unaffected (`render_exact_frac` 1.0 over 196,929 blocks); the fix is a
position-aware occurrence filter, which belongs to S6 because S6 builds the labels.

The rest: **GAP-M1-002** and **GAP-M3-001** (both in `reports/S0-M0-harness.md`; M1-002's ledger
entry still reads `open` although `scmd/lean/tactics.py` implements the fix — the record was never
updated at S2, and the next audit should settle it), and **GAP-F2-001**, whose 66.8%-fit figure S4
invalidated by retraining the artifact it was measured on. S6 re-measures it.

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
