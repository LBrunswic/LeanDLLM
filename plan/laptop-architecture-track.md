# The laptop architecture track

**Opened 2026-08-09 by maintainer decision**, concurrent with S18's main-150M run on node1. The
decision has two halves and this document is the second one: *move to main-150M anyway, and in the
meantime let the laptop explore other architectures — implement them, train them on the laptop,
evaluate them on the laptop.* The third clause — **evaluate systematically at pass@32+** — is a
project-wide policy and is written up in §3, because it changes an existing tool rather than only
this track.

This document is a **protocol and a costed menu**. It adopts nothing. Per `doc/techreport/`'s
framing rule, architecture proposals are the maintainer's; what a track document may do is say what
each candidate would cost, what it would confound, and what would count as an answer.

---

## 0 · Why the laptop can do this, and the two things it can never claim

`hyperlolipop` is an i9-13980HX, 45 GB RAM, **RTX 4090 Laptop 16 GB at a 150 W cap**, torch
2.13.0+cu130, `data_root` on a 1.8 TB NVMe. It has the full Lean tier — the pinned REPL at
`0cc6026` and mathlib v4.31.0 with all 8,176 oleans — so **it can verify**, which is the whole
reason a pass@k ranking is possible here at all.

Two refusals stand and neither is negotiable:

- **No throughput, MFU or peak-VRAM claim.** Different part, 150 W against node1's 450 W, different
  torch build. Those live in the `gpu24` tier and a stage gate never accepts a laptop attestation.
  A ranking of architectures by *quality at equal compute* is fine; a claim about ms/step is not.
- **No cross-host comparison of a drawn number.** `GAP-M7-008` measured the pass@1 draw
  non-reproducible across hosts: the same checkpoint, same seed, same `n`, gave 11 of 200 targets
  flipping binary solved status — larger than the 4-target net effect `[S17]`'s 2 pp margin asks
  for. **Every arm in a sweep must be drawn on the same host as every other arm**, and a laptop arm
  may never be compared to a node1 number. This is why the control arm is re-run here rather than
  quoted from node1.

One more, from the machine rather than the method: CLAUDE.md records that this laptop **reboots
thermally under a sustained suite and loses the run silently**. Every arm therefore checkpoints per
epoch and every sweep runs under the supervisor with a resume job, exactly as node1's queues do.

---

## 1 · The substrate already exists

`configs/micro.toml` was written for this and says so in its first line: *"the `micro` tier:
architecture search on the laptop, on the real corpus."*

| | MICRO | PILOT | why it matters |
|---|---|---|---|
| parameters | 11.1M | 47.2M | |
| `d` / `h` / `n_enc` / `n_dec` | 256 / 8 / 3 / 4 | 512 / 8 / 6 / 6 | |
| fwd+bwd FLOPs | **21.3%** of pilot | — | a sweep arm is affordable |
| `Lt`, `Ly`, `Lp`, `K_MAX`, vocab | **identical to PILOT** | — | a sweep varies architecture and nothing else |
| train split | the same three-way intersection, 168,807 rows | same | `heldout_loss.py` scores the exact complement |
| `ckpt.retain` | 64 | 16 → **64** (2026-08-09) | `GAP-RUNS-012` |

**100 epochs at this tier is ~21 h on this card**, which is the wrong unit for a sweep. `tools/sweep.py`
already does the right thing: **equal compute per arm via `--steps N`**, never equal epochs.

### The confound this tier carries, stated before any ranking is read

`micro.toml`'s own header names it and it must not be lost in the transfer: the 16,384-token
vocabulary is fixed by the data contract, so shrinking `d` shrinks the body quadratically and the
embedding only linearly. **MICRO puts 39.0% of its parameters in the embedding against the pilot's
17.8%.** That is `zhao2026mobilellmr1`'s confound reproduced inside this project's own design — the
same mechanism that made MobileLLM-R1 ship 15 layers where MobileLLM shipped 30 — and it is a
specific reason to distrust a **depth** ranking from this tier, which is awkward because depth is
the first thing Tier G.1 says to vary. Any depth arm must be read against that, or run at a width
where the embedding share matches the pilot's.

---

## 2 · The candidate menu, costed for a 16 GB / 150 W card

From the library's Tier G.1 (architecture) and G.6 (the macro-design axis), which together survey
this and adopt nothing. Ordered by cost on **this** machine, which is a different ordering from the
literature's.

| # | candidate | source | activation memory | what it would answer |
|---|---|---|---|---|
| 1 | **DWA / DenseFormer** | `pagliardini2024denseformer` | **none new** — re-reads activations backprop already retains | the cheapest member of the whole G.6 lineage, and the **only one with a data-constrained claim** (better performance at the same data and similar parameters). Fits 16 GB by construction. |
| 2 | **Packing** (`cu_seqlens`) | GPU KB, `notes/optimizations.md` | none | not an architecture, but **the largest unclaimed win at 1.866×** — ~35% of every training FLOP is spent on `<pad>` (mean premise 34.5 tokens in an 80-token slot). Its one unmeasured risk is that `compile` contributes 1.19× *because* every shape is static. Cheapest real speedup and it makes every later arm cheaper. |
| 3 | **MUDDFormer** | `xiao2025muddformer` | small | **0.23% parameters and 0.4% computation** for 1.8×–2.4× compute-equivalence at 405M/7B tokens. Best ratio in the lane; the arm reaching lowest in scale. |
| 4 | **Depth at iso-parameters** | `raffel2020t5`, `tay2022scale`, `turc2019wellread` | none | whether "SCMD is too shallow" survives. **Run it knowing the dissent**: `narang2021modifications` is the closest setting in the lane — 223M encoder-decoder, span-corruption denoising, iso-parameter, five seeds — and finds depth 6→24L spanning **0.026 nats, non-monotone**, against 0.049 from a single activation change. Treat that as the null hypothesis, and read §1's embedding confound first. |
| 5 | **HC, `n = 4`** | `zhu2025hyperconnections` | **fourfold residual stream**; `xie2025mhc` measures ~`n×` I/O per residual layer and "often necessitating gradient checkpointing" | the headline of the lane, and the worst fit for 16 GB. Also: **`n = 1` is WORSE than a plain residual** (2.822 vs 2.811 at OLMo-1B/500B), so there is no cheap version. `n = 8` buys 0.002 nats — the axis saturates early. |

**Two things to carry into every one of these.** The "overhead is negligible" claim is a **FLOP**
claim and the axis that binds is **memory traffic** — `xie2025mhc` measures 6.7% wall-clock at
`n = 4` *after* fused kernels, selective recomputation and pipeline overlap, so read 6.7% as a
floor (`DISCREPANCIES.md` G-11). And **every refereed empirical arm in this lane is 405M–27B,
single-pass, decoder-only, AR** — SCMD is 11.1M here, ~100 epochs over 21.2M tokens,
encoder-decoder, masked-diffusion, with a pointer head. Nothing transfers by assumption.

**MoE is not on this menu**, deliberately: routing at 11M buys nothing one card can use, and
`[S17]`'s matched-pair rule would require matching a router across both R4 arms. The macro axis is
open to SCMD precisely because the micro axis is not (`xie2025mhc` §2).

---

## 3 · The ranking key changes, and this is the substantive decision

`tools/sweep.py` today ranks arms on **held-out loss**, and its docstring gives a good reason for
not using training loss (the corpus is seen ~100 times, so a training-loss ranking ranks
memorisation). That reasoning is right and the fix it chose is still not sufficient, because the
library says loss is the wrong key **for this specific decision**:

> `tay2022scale`'s encoder-only-scaled `Small 32EL` (143M) beats the 1.6× larger 223M `Base`
> downstream — **on the worse pre-training loss of the two**.

`doc/techreport/` already calls that *"independent corroboration of R4: selecting SCMD's
architecture on validation NELBO picks the wrong model."* A sweep that ranks on held-out loss is
that mistake, executed. **The executive decision of 2026-08-09 — evaluate systematically at
pass@32+ — makes verified pass@32 the ranking key**, with held-out loss retained and reported
beside it precisely so the inversion is *visible* when it happens rather than silently obeyed.

### It costs approximately nothing, and that is measured

| | draws | sampling | verification | total |
|---|---|---|---|---|
| the old `PROBE` (n = 4, pass@1) | 800 | ~95 s | ~1,658 s, un-pooled | **1,753 s** [m] node1 |
| n = 64, pass@{1, 8, 32} | 12,800 | ~1,520 s [m] | ~168 s pooled at 76 verdicts/s [m] | **~1,690 s** [d] |

Sixteen times the draws for the same wall clock, because the old probe spent ~95% of itself inside
the un-pooled verifier and pooled verification measured **30.75×** faster
(`tests/fixtures/verify_accel_controls.json`, which also reproduces all 800 committed verdicts with
0 status disagreements). pass@32 is not a cost increase over what was already being paid — it is
what that budget now buys. Scaled to MICRO on this card the per-arm evaluation is ~20 min.

### The risk in the new key, named before it bites

**At 11.1M parameters and a short step budget, pass@32 may be at or below the ambient floor, and a
ranking of numbers that are all floor is a ranking of noise.** `GAP-M7-007` measured a
zero-parameter policy closing **53 of 200** targets (0.2650) and `by aesop` alone **45** (0.2250);
the 47.2M pilot at 100 epochs reaches pass@32 = 0.23184 with 50 ever-solved. A micro arm will start
below that.

The mitigation is already built and is `tab:ambient`'s partition: **report pass@32 on the
ambient-complement stratum as the primary key** — the 147 targets no constant tactic reaches, where
the pilot arm scores 0.01701 against 0.34434 on the reachable 53. That is where a model's own
contribution lives, and it is the only stratum in which a micro-scale ranking can be about the
architecture rather than about the default simp set. Report the aggregate beside it; never rank on
it alone.

### What must be pre-registered before any arm draws

Same discipline as the sampler campaign, which is the template that worked:

1. The arm list, by name, in a table — not a fork per arm.
2. The step budget per arm, equal across arms, fixed in advance.
3. The ranking key (**ambient-complement pass@32**), the tie-break, and the reported-beside set
   (aggregate pass@{1,8,32}, held-out loss, ever-solved count).
4. A **control arm**: the shipped MICRO architecture, drawn on this host under identical conditions.
   Not quoted from node1 — see §0.
5. The falsification clause: what result would mean the *instrument* failed rather than the arm.
6. A machine-readable twin under `tests/fixtures/*_prereg.json`, and a timestamp test proving the
   protocol precedes every result it governs.

And the standing prohibition, copied verbatim from the sampler screen because it is what kept that
campaign clean: **`config/gates.toml` takes no diff from this track.** Output goes through
`tools/measure/`, never `scmd.eval.cli`, so a sweep is *structurally incapable* of producing a
gated row rather than merely careful about it.

---

## 4 · What this track is not

- **Not on R4's critical path.** `WR-79` is the project's only open BLOCKER — `[S17]`'s six `gate.*`
  rows have no producer — and it is retired by the day-build of 2026-08-10 and the verdict queue,
  not by anything here.
- **Not a source of any figure S18 may quote.** Different host, different part, different tier.
- **Not a substitute for the diagnosis.** `WR-83` stands: node1's DIAGNOSE FIRST list was never
  executed. That is about node1, and moving work to the laptop does not discharge it.

## 5 · Suggested first move

**Candidate 2, packing**, before any architecture arm — it is the largest measured unclaimed win
(1.866×), it is not an architecture change so it needs no new pre-registration to *measure*, and
every arm after it is ~1.9× cheaper. Its one open risk is stated in the register and is exactly the
kind a micro-tier run can settle cheaply: `compile` contributes 1.19× *because* every shape is
static, and real `cu_seqlens` packing is not.

Then **candidate 1, DWA** — no new activation memory, the only data-constrained claim in the G.6
lineage, and the cheapest way to find out whether the macro axis does anything at all at this scale
before anyone prices HC's fourfold stream against a 16 GB card.
