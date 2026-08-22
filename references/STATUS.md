# What this project rests on, and how well each thing is pinned

**The knowledge-base viewpoint on current status.** `INDEX.md` maps a claim to the *papers* that bear
on it. This file maps a claim to the *evidence this repository actually holds* — which is a different
question, and usually a less comfortable one.

**How this file stays true.** The rows are **written**; every number in them is **derived from the
filesystem by `tests/unit/test_kb_status.py`**. That is a deliberate departure from "reports are
generated, never written", and the reason is structural rather than a matter of taste. That rule is
scoped to `reports/`, which `tools/scoreboard.py verify` re-derives from a suite run in `pre-commit`;
a file there that no `make report` recipe produces would either break `verify` or need an exemption.
More decisively, a *generated* status matrix would need a machine-readable claim→evidence registry
that does not exist, and whose rows would still be editorial judgements wearing the costume of data.
The mechanism this project actually uses to keep prose honest is
`test_gpu_kb.py::test_a_headline_finding_matches_the_reply_it_cites` — make the **prose** accountable
to the **fixture**. This file is that mechanism applied to itself.

It was written because the same defect was found three times in one afternoon: `references/lean/INDEX.md`
said "the 48 probes" against a registry of 49, and `CLAUDE.md` said "22 of them" against the same 49
and "23 findings" against a KB that lists 24. None of the three was caught by anything, because no
test had ever compared a *stated* count to a *derived* one.

---

## The grades

A grade is about the **strength of the pin**, never about whether the news is good.

| grade | means | the test you could run |
|---|---|---|
| **P** pinned | a probe, a committed fixture, **and** a test making the prose accountable to it | `make lean-probes` twice, diff empty |
| **M** measured | an `[m]` figure in a committed report, under a threshold pre-registered in `config/gates.toml` | `make verify` |
| **A** analysed | a committed fixture and a test that **recomputes** the claim — but **no named producer command**, so the fixture cannot be re-derived from the world | the unit test passes; nothing regenerates the fixture |
| **D** documented | prose in `doc/` naming its artifacts; no fixture, no consumer line, no test | read it and hope |
| **L** literature-only | Tier G says so; **this corpus has never said it** | none exists |
| **∅** unpinned | asserted somewhere and grounded nowhere | none exists |

**A is not a milder P, and the distinction is the point of this file.** Six fixtures in
`tests/fixtures/` are read by a test that recomputes their claims and written by nothing —
`grep -rn` over `tools/ scmd/ Makefile` finds no producer for `heldout_curves.json`,
`r4_pilot_arm_comparison.json`, `pass1_host_reproducibility.json`, `corpus_shape.json`,
`ambient_baseline.json` or `holdout_contamination.json`. They were copied in by hand. That is most of **Corrected 2026-08-19 at the `kb/training-review` rebase: `ambient_baseline.json` is no longer one of them — `tools/measure/ambient_baseline.py` emits it on the corpus lineage, which this KB's own branch could not see. Five, not six, and `test_the_producerless_fixtures_really_have_no_producer` is what caught it.**
what this project knows about its own training runs, and it is one `rm` from being unreproducible.

---

## The claim matrix

| claim | what rests on it | pinned by | grade | where the pin is missing | what would take it |
|---|---|---|---|---|---|
| **C1** — with `BASE` given and sufficient, proving is selection over a presented set | the entire architecture; the pointer head; R2 | Tier G (`ye2025beyond`, `sun2023difusco`); bounded by `du2026a3` | **L** | this corpus has never measured it, and on the current population it may not be measurable: of 83 verified draws, **55 are `zero_gold`** and **59 emitted no pointer and cited no `BASE` name** — the selection regime does not apply to most of what the model proves | a pass@1 stratified on gold count *with* pointer usage, over targets where selection is possible |
| **C2** — masked diffusion tolerates ~100 epochs where AR saturates far sooner | the whole data-constrained bet; the epoch budget | `tests/fixtures/heldout_curves.json` + `test_heldout_curves.py` (re-fits the OLS rather than reading a stored slope) | **A** | no producer command; `n = 1` (one corpus, one pair of runs); epochs 17–84 destroyed by `ckpt.retain = 16` | a `train-probes` registry entry with the artifact's sha256; a second seed pair |
| **C3** — repair is native rather than bolted on | §6's repair loop; `repair_rounds` | `first2023baldur` bounds it; `yu2026revise` names preservation bias | **∅** | **no repair-round measurement exists on this corpus.** The C3 repair-yield diagnostic has no producer, and the headline is `repair_rounds_headline = 0` by pre-registration | wire the diagnostic, or pre-register it away explicitly |
| **R4's gate** — SCMD beats a matched AR baseline on verified pass@1 | *everything*; it kills the project | `tests/fixtures/r4_pilot_arm_comparison.json` + `test_r4_pilot_arm_comparison.py` (recomputes McNemar) | **A**, and provisional | 200 targets at `n = 4` against R4's 1,000 at `n = 64`; `file` split only, so `[S17]` condition 3 has no reading at all; and **the six `gate.*` required measurements have no implementation** | `s17-gate`, the McNemar over paired outcomes, and a `decide_comparison` caller |
| **the ambient floor** — a zero-parameter one-tactic policy scores 0.2650 where the 47.2M arm scores 0.10750 | how every pass@1 margin must be read | `tests/fixtures/ambient_baseline.json`; `doc/pass1-audit.md` | **A** | no producer; measured on the `file` split only | the same decomposition on the other two splits |
| **the architecture** — depth 4+6, `d = 512`, `h = 8`, LayerNorm pre-norm, learned absolute positions, tied embeddings, 4×d GELU | every FLOP the project has spent | Tier G for the *choice*; `references/gpu/` for the *cost* (finding 18: head_dim off the multiple-of-8 grid is 6.4–10.4× in the kernel) | **L** for the choice, **M** for the cost | **nothing has measured what any architectural choice is worth in loss on this corpus.** `A-provenance.tex` grades depth "contested"; the closest control (`narang2021modifications`) spans 0.026 nats non-monotone over 6→24L | the P10 search tier — with the caveat that MICRO's 39.0% embedding share forbids a depth ranking |
| **the hyperparameters** — peak LR, warmup, β₂, ε, weight decay, EMA decay, dropout, `p_tac`, sampler temperature and steps | the loss curve, and therefore R4 | Tier G.4 for the literature; `A-provenance.tex` for the provenance | **L** / **∅** uniformly | **no hyperparameter on this corpus has ever been chosen by a search.** Four were unreachable from any config and are reachable as of 2026-08-09; decoder dropout was specified at 0.1 and had no implementation at all until the same day; and both LR comparisons the project owns ran under a truncated schedule (see `doc/training-retrospective.md` §5) | P10, after `optim.schedule_total_steps` lands |
| **the corpus** — 192,836 examples, `corpus_id 9831f3a0501bc66a`, 168,807 trainable after the three-way intersection | every run; the held-out complement | `corpus_shape.json`, `holdout_contamination.json` + their tests | **A** | no producer for either fixture | a `train-probes` entry per fixture |
| **the tokenizer** — ms16k/ms32k, 0 `<unk>`, alignment 0.9967, separability 1.000000 | every token budget | `reports/S4-M4-tokenizer.md`, `reports/S5-*` under `[S4.thresholds]` | **M** | — | — |
| **Lean's behaviour** — the default simp set is 97,393 lemmas; `first` commits; a dotted name opens its namespace | M1 entirely; R7; admissibility | 49 probes, `lean_probes/replies.json`, `test_lean_kb.py`, a live integration test, `make lean-probes-force` | **P** | the last recorded green run was at **48** probes; the 49th landed without one | one `SCMD_TIERS=lean` run |
| **the card** — AD102, 72 MiB L2, 1536 threads/SM, the reshape is 23.6× a materialised mask | every throughput and VRAM claim; R4's calendar | `gpu_probes/replies.json`, `test_gpu_kb.py`, idle attestation per draw | **P** | no Make target, no force gate, no structural re-probe test | `make gpu-probes` with `--force`, and a `gpu24` structural test |

**Read the shape, not the rows.** The two things the project buys hardware and Lean toolchains for —
the card and the toolchain — are grade **P**. The two things it exists to claim — C1 and C3 — are
grade **L** and **∅**. Everything about the training runs themselves is grade **A**: real evidence,
recomputed by tests, and produced by nothing. That asymmetry is the argument for `references/train/`.

---

## The four knowledge bases

Counts in this table are **derived by `tests/unit/test_kb_status.py`**, not remembered.

| KB | pins | notes | probes | fixture | unit test | live test | Make target | `OPEN.md` |
|---|---|---|---|---|---|---|---|---|
| `references/` | the literature | 353 | — | — | `test_refs_library.py`, `test_refs_quotes.py` | — | — | yes |
| `references/lean/` | the toolchain | 17 | 52 | `lean_probes/replies.json` | `test_lean_kb.py` | yes | `make lean-probes` | yes |
| `references/gpu/` | the card | 12 | 13 | `gpu_probes/replies.json` | `test_gpu_kb.py` | **no** | **no** | yes |
| `references/train/` | the run | 8 | 6 | `train_probes/replies.json` | `test_train_kb.py` | `measure` tier | `make train-probes` | yes |

`references/train/` **was** the hole this file existed to make visible, and it landed 2026-08-09 —
8 notes, 6 derived probes, a digested fixture, a unit test and a `--force`-gated Make target. What it
does NOT change is the grade of what it pins: the six fixtures still have no producer, so every
training claim stays **A**. The KB makes the evidence *checkable* (a moved input is now a red test);
it does not make it *re-derivable*. `references/train/OPEN.md` **T-1** is that remaining half.

It also has something the GPU KB still lacks — a Make target and a force gate — which is now the
only asymmetry left in the table.

---

## What this file may not do

It creates no `[m]` figure, moves no threshold, states no stage status, and satisfies no
`required_measurement`. `reports/SCOREBOARD.md` remains the authority on stage status,
`config/gates.toml` on thresholds, `reports/*.json` on `[m]` figures and `reports/gaps/*.json` on gap
state. A grade in this file is a statement about **evidence strength**, and it is deliberately not a
quantity any gate can read.
