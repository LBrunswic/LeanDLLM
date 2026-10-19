"""SWEEP: run N configurations at equal compute and rank them on HELD-OUT loss.

    python tools/sweep.py --batch lr --steps 4000 --dry-run     # print the plan, run nothing
    python tools/sweep.py --batch lr --steps 4000
    python tools/sweep.py --batch depth --steps 4000 --resume

NOT A GATED MEASUREMENT AND STRUCTURALLY UNABLE TO BECOME ONE. Every run it launches is
`--tier micro`, which `config/hosts/*.toml` allows only where `gpu24` is refused, and the artifact
carries `not_a_measurement` saying so. A sweep RANKS configurations against each other; it does not
produce a number any `required_measurement` could consume.

WHY IT EXISTS. There is no multi-run driver in this project. `tools/measure/arch_bench.py` is a
forward+backward wall-clock bench — it measures ms/step and MFU and never trains — and
`make s16-smoke` runs exactly one arm. So "which architecture" has been answered from the literature
(Tier G, 206 entries) and never from this corpus.

**IT RANKS ON HELD-OUT LOSS, NOT TRAINING LOSS, AND THAT IS THE WHOLE POINT.** The corpus is seen
~100 times by a full run and `eval_metric` was empty across every run this project had ever made
until 2026-08-08 — so a sweep ranked on training loss would rank memorisation. Each arm's final
checkpoint is scored through `scmd.eval.heldout` over the complement of the train intersection, the
same 24,029 rows `tools/measure/heldout_loss.py` uses, which are measured 0.37% contaminated.

EQUAL COMPUTE, NOT EQUAL EPOCHS. `--steps` caps every arm at the same optimizer-step count, which is
the only budget under which two architectures are comparable — an arm that is 20% cheaper per step
would otherwise be handed 20% more data. The cost of that choice is stated rather than hidden: a
cheaper arm finishes sooner and its idle time is not returned to it.

WHAT A BATCH IS. A named list of `--set key=value` overrides, one per arm, in `BATCHES`. Adding a
batch is a code change on purpose: an arm list that could be typed at the shell is an arm list
nobody can reproduce from the repo.
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import time
import pathlib
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

REPO = Path(__file__).resolve().parents[1]

#: `name -> [(arm_name, {config key: value}), ...]`. The keys are `--set` paths into the resolved
#: config, so a typo is refused by `apply_overrides` rather than silently ignored.
#:
#: The architecture axes (`d`, `n_enc`, `n_dec`, `h`) are not `--set` paths of their own, because they
#: live in `scmd.model.scmd.TIERS` and not in the config. The `arch` batch below reaches them the
#: cheap way the note that used to sit here did not spot: `run.model_tier` IS a config key
#: (`configs/base.toml`), validated against `TIERS` at `scmd/train/run.py:730`, so a NAMED tier is
#: reachable by `--set` the moment it exists. No `Variant` mechanism and no change to this driver —
#: adding a rung is adding a `ScmdConfig` beside `MICRO`, which is also what makes the rung
#: reviewable as a diff instead of as a command line.
BATCHES: dict[str, list[tuple[str, dict[str, str]]]] = {
    # `configs/pilot40m.toml` ships `warmup_steps = 2000` with Adam's default beta2, and
    # `ma2021warmup`'s own rule `2/(1 - beta2)` returns 40 at 0.95 and 2,000 at 0.999 — so the two
    # numbers come from different recipes and `[S9.thresholds]` records the inconsistency without
    # resolving it. This is the cheapest arm that can.
    "warmup": [
        ("warmup40", {"optim.warmup_steps": "40"}),
        ("warmup400", {"optim.warmup_steps": "400"}),
        ("warmup2000", {"optim.warmup_steps": "2000"}),
    ],
    # S16 measured lr3e4 beating lr6e4 by 8.96% at 20 epochs, with lr6e4 blowing up in epoch 1
    # (mean pre-clip grad norm 7.17, 44.5% of steps clipped) and never catching up. That was two
    # points at the pilot tier; this is the axis at four.
    "lr": [
        ("lr1e4", {"optim.peak_lr": "1e-4"}),
        ("lr3e4", {"optim.peak_lr": "3e-4"}),
        ("lr6e4", {"optim.peak_lr": "6e-4"}),
        ("lr1e3", {"optim.peak_lr": "1e-3"}),
    ],
    # `xu2026dataconstrained` contradicts §8.1's wd = 0.1 for both arms and names insufficient AR
    # regularisation as the reason a diffusion advantage shrinks. R4 cannot vary it per arm without
    # breaking `MATCHED_FIELDS`, so what it can do is know what the axis is worth.
    # S30's pre-registered screen — the WL-channel campaign's 7 arms at equal steps, micro tier
    # ([S30].thresholds: screen_arms = 7, screen_steps = 25000, ranked on held-out gold-premise
    # pointer MRR with pass@k floor-noise REPORTED BESIDE, never ranked on). The two token-suffix
    # arms name their sibling shards; `data.n_examples` for each is the sibling's own trainable
    # count (filled from the built manifests, refused by `shard_identity` on any drift). The
    # promotion rule lives in the [S30] block, not here: top-2 non-control arms by MRR,
    # sign-consistent across both seeds; `ptraux` is report-only and never promotable.
    "s30_screen": [
        ("s30-ctl", {}),
        ("s30-tele-tok", {"data.shard": "corpus_v2_ms16ks_tele", "data.tokenizer": "ms16ks",
                          "data.n_examples": "168806"}),
        ("s30-d8-tok", {"data.shard": "corpus_v2_ms16ks_d8", "data.tokenizer": "ms16ks",
                        "data.n_examples": "168806"}),
        ("s30-tele-bag", {"run.model_tier": "micro_sig"}),
        ("s30-gnnlib", {"run.model_tier": "micro_gnn"}),
        ("s30-bag-gnn", {"run.model_tier": "micro_gnnsig"}),
        ("s30-ptraux", {"objective.ptr_aux_weight": "0.5"}),
    ],
    # THE SECOND SEED, AND IT IS BEING WRITTEN BEFORE SEED 0 HAS EVER RUN — which is the only time
    # it can honestly be written. `[S30.thresholds].screen_seed_confirm = 2` and its promotion rule
    # ("the top-3 non-control arms confirmed at a second seed", sign agreeing) had NO executable
    # second seed: this batch did not exist while the stanza that requires it did. Defining it now
    # means the arms that get confirmation are fixed in advance rather than chosen after the first
    # ranking, which is the discipline `s33_screen_s1` and `s34_screen_s1` were written under and
    # the reason all seven are here rather than the three the rule strictly needs.
    "s30_screen_s1": [
        ("s30s1-ctl", {"seed": "1"}),
        ("s30s1-tele-tok", {"seed": "1", "data.shard": "corpus_v2_ms16ks_tele",
                            "data.tokenizer": "ms16ks", "data.n_examples": "168806"}),
        ("s30s1-d8-tok", {"seed": "1", "data.shard": "corpus_v2_ms16ks_d8",
                          "data.tokenizer": "ms16ks", "data.n_examples": "168806"}),
        ("s30s1-tele-bag", {"seed": "1", "run.model_tier": "micro_sig"}),
        ("s30s1-gnnlib", {"seed": "1", "run.model_tier": "micro_gnn"}),
        ("s30s1-bag-gnn", {"seed": "1", "run.model_tier": "micro_gnnsig"}),
        ("s30s1-ptraux", {"seed": "1", "objective.ptr_aux_weight": "0.5"}),
    ],
    # [S33]'s screen — the content-depth family, and the dose ordering it extends.
    #
    # FIVE ARMS, and the two that matter against each other are `cdepth` and `cdepthground`: the
    # same walk rendered two ways, one spelling every constant it reaches, the other writing `*`
    # for anything outside `sigatoms`'s frozen top-256. The promotion rule is in `[S33]` and was
    # written before either shard was built — higher pointer MRR with the sign agreeing across both
    # seeds takes the single 100-epoch slot, a tie inside the noise floor goes to `cdepth`.
    #
    # `s33-d8` IS THE INCUMBENT, RE-RUN HERE RATHER THAN QUOTED. [S30]'s screen has never emitted,
    # and a d8 number from another host on another day is not a comparison — GAP-M7-008 measured
    # 11/200 targets flipping on an identical checkpoint across hosts. One card, one screen, one
    # ranking.
    #
    # `data.n_examples` per arm is the sibling's own TRAINABLE count — the three-way train-side
    # intersection of file/temporal/novel_premises, not the shard's row count — filled from the
    # built manifests; `shard_identity` refuses any drift rather than re-deriving the schedule.
    # Measured 2026-08-25: control 168,807, d8 168,806, all three content-depth siblings 168,797.
    # The ten-row gap is the ms16ks re-encode dropping over-length rows, the same shape as ms32k's
    # +413 in the other direction; it is disclosed here rather than discovered by a refusal.
    "s33_screen": [
        ("s33-ctl", {}),
        ("s33-d8", {"data.shard": "corpus_v2_ms16ks_d8", "data.tokenizer": "ms16ks",
                    "data.n_examples": "168806"}),
        ("s33-cdepth", {"data.shard": "corpus_v2_ms16ks_cdepth", "data.tokenizer": "ms16ks",
                        "data.n_examples": "168797"}),
        ("s33-cdepthground", {"data.shard": "corpus_v2_ms16ks_cdepthground",
                              "data.tokenizer": "ms16ks", "data.n_examples": "168797"}),
        ("s33-cdepthrand", {"data.shard": "corpus_v2_ms16ks_cdepthrand",
                            "data.tokenizer": "ms16ks", "data.n_examples": "168797"}),
    ],
    # THE SECOND SEED, DEFINED NOW AND NOT AFTER THE FIRST RANKS. [S30]'s promotion rule needs the
    # sign to agree across two seeds, and a repo that only ever defined seed 0 would be choosing
    # WHICH arms deserve confirmation after seeing which ones won. All five arms are re-run.
    "s33_screen_s1": [
        ("s33s1-ctl", {"seed": "1"}),
        ("s33s1-d8", {"seed": "1", "data.shard": "corpus_v2_ms16ks_d8", "data.tokenizer": "ms16ks",
                    "data.n_examples": "168806"}),
        ("s33s1-cdepth", {"seed": "1", "data.shard": "corpus_v2_ms16ks_cdepth", "data.tokenizer": "ms16ks",
                        "data.n_examples": "168797"}),
        ("s33s1-cdepthground", {"seed": "1", "data.shard": "corpus_v2_ms16ks_cdepthground",
                              "data.tokenizer": "ms16ks", "data.n_examples": "168797"}),
        ("s33s1-cdepthrand", {"seed": "1", "data.shard": "corpus_v2_ms16ks_cdepthrand",
                            "data.tokenizer": "ms16ks", "data.n_examples": "168797"}),
    ],
    # ── [S34]: THE READOUT SCREEN. Six arms, and the pairing is the whole design: every dual arm
    # has a single-stream TWIN on the same shard, at the same steps, on the same card. A dual arm
    # beating the CONTROL would only say it has a channel — `s33-ctl` 0.1378 vs `s33-d8` 0.1751
    # already measured that, on another box — so the contrast the clause decides on is
    # `-dual` minus `-tok`, and `cdepthrand-dual` is the WHICH-constants control beside it.
    #
    # NO ARM VARIES THE DATA AND THE ARCHITECTURE AT ONCE. `*-tok` arms are `micro`, `*-dual` arms
    # are `micro_dual`, and the two differ ONLY in how a slot is pooled into its pointer key: same
    # vocabulary, same width, same depth, same shard, +1.18% parameters (the two key projections
    # and the fallback vector). A dose ordering read off arms that moved both axes would be
    # confounded, which is [S30]'s H1/H2 distinction and the reason the twins cost four arms.
    "s34_screen": [
        ("s34-ctl", {}),
        ("s34-d8-tok", {"data.shard": "corpus_v2_ms16ks_d8", "data.tokenizer": "ms16ks",
                        "data.n_examples": "168806"}),
        ("s34-d8-dual", {"data.shard": "corpus_v2_ms16ks_d8", "data.tokenizer": "ms16ks",
                         "data.n_examples": "168806", "run.model_tier": "micro_dual"}),
        ("s34-cdepth-tok", {"data.shard": "corpus_v2_ms16ks_cdepth", "data.tokenizer": "ms16ks",
                            "data.n_examples": "168797"}),
        ("s34-cdepth-dual", {"data.shard": "corpus_v2_ms16ks_cdepth", "data.tokenizer": "ms16ks",
                             "data.n_examples": "168797", "run.model_tier": "micro_dual"}),
        ("s34-cdepthrand-dual", {"data.shard": "corpus_v2_ms16ks_cdepthrand",
                                 "data.tokenizer": "ms16ks", "data.n_examples": "168797",
                                 "run.model_tier": "micro_dual"}),
    ],
    # THE SECOND SEED, DEFINED NOW AND NOT AFTER THE FIRST RANKS — [S33]'s rule, same reason: a repo
    # that only ever defined seed 0 would be choosing WHICH arms deserve confirmation after seeing
    # which ones won. All six are re-run.
    "s34_screen_s1": [
        ("s34s1-ctl", {"seed": "1"}),
        ("s34s1-d8-tok", {"seed": "1", "data.shard": "corpus_v2_ms16ks_d8",
                          "data.tokenizer": "ms16ks", "data.n_examples": "168806"}),
        ("s34s1-d8-dual", {"seed": "1", "data.shard": "corpus_v2_ms16ks_d8",
                           "data.tokenizer": "ms16ks", "data.n_examples": "168806",
                           "run.model_tier": "micro_dual"}),
        ("s34s1-cdepth-tok", {"seed": "1", "data.shard": "corpus_v2_ms16ks_cdepth",
                              "data.tokenizer": "ms16ks", "data.n_examples": "168797"}),
        ("s34s1-cdepth-dual", {"seed": "1", "data.shard": "corpus_v2_ms16ks_cdepth",
                               "data.tokenizer": "ms16ks", "data.n_examples": "168797",
                               "run.model_tier": "micro_dual"}),
        ("s34s1-cdepthrand-dual", {"seed": "1", "data.shard": "corpus_v2_ms16ks_cdepthrand",
                                   "data.tokenizer": "ms16ks", "data.n_examples": "168797",
                                   "run.model_tier": "micro_dual"}),
    ],
    # ── [S34]'s ATTRIBUTION CONTROL, and it is a triple rather than a single arm on purpose.
    # The screen's `d8-tok`/`d8-dual` live on ws-rtx4090; this runs on ws-rtx5080-bottom, so all
    # THREE are re-trained here and the comparison is self-contained on one card. A null arm trained
    # on one box against twins trained on another would price the host as well as the switch.
    #
    # `micro_null` is `micro_dual` with the split disabled: stream A becomes the flat masked mean the
    # `-tok` arm computes and stream B the learned `no_sig` constant on every slot. Same shard, same
    # tokens, same steps, same parameter count, and an init that differs from the dual arm's in
    # exactly two R9-solved scalars.
    #
    # WHAT EACH CONTRAST PRICES. A constant second half CANCELS in a slot ranking, so `null - tok` is
    # a PLACEBO whose expectation is ~0 under both hypotheses — it is not a capacity measurement, and
    # reading it as one is the mistake this comment exists to prevent. The decision contrast is
    # `dual - null`, and [S34.promotion]'s branch rule is written against it.
    "s34_null": [
        ("s34n-d8-tok", {"data.shard": "corpus_v2_ms16ks_d8", "data.tokenizer": "ms16ks",
                       "data.n_examples": "168806"}),
        ("s34n-d8-dual", {"data.shard": "corpus_v2_ms16ks_d8", "data.tokenizer": "ms16ks",
                       "data.n_examples": "168806",
                          "run.model_tier": "micro_dual"}),
        ("s34n-d8-null", {"data.shard": "corpus_v2_ms16ks_d8", "data.tokenizer": "ms16ks",
                       "data.n_examples": "168806",
                          "run.model_tier": "micro_null"}),
    ],
    # The second seed, defined now rather than after the first ranks — [S33]/[S34]'s rule.
    "s34_null_s1": [
        ("s34ns1-d8-tok", {"seed": "1", "data.shard": "corpus_v2_ms16ks_d8", "data.tokenizer": "ms16ks",
                       "data.n_examples": "168806"}),
        ("s34ns1-d8-dual", {"seed": "1", "data.shard": "corpus_v2_ms16ks_d8", "data.tokenizer": "ms16ks",
                       "data.n_examples": "168806",
                            "run.model_tier": "micro_dual"}),
        ("s34ns1-d8-null", {"seed": "1", "data.shard": "corpus_v2_ms16ks_d8", "data.tokenizer": "ms16ks",
                       "data.n_examples": "168806",
                            "run.model_tier": "micro_null"}),
    ],
    # ── DOES `tele-bag` SURVIVE PAST THE FLOOR? Two more seeds of the ONLY arm [S30]'s screen
    # authorises. Its paired delta over the control was +0.007443 and +0.007126 — both intervals
    # excluding zero, sign agreeing — against a run-to-run floor of 0.0074 taken from v2's duplicate
    # pairs. An effect that equals the floor to three decimals is exactly the case two seeds cannot
    # settle, and it decides whether [S31] gets one arm or none.
    #
    # TWO ARMS ONLY, not the whole screen: the contrast is `tele-bag` against `ctl` on the SAME
    # shard (corpus_v2 — the bag is a model change, not a data change), so the other five arms would
    # buy nothing here and cost 8 h. Both must also run on the card the first two seeds ran on,
    # which is why these batches exist rather than a `--seed` flag.
    #
    # THE RULE, FIXED BEFORE THEY DRAW: `tele-bag` clears the floor only if its paired delta is
    # positive with a CI excluding zero in ALL FOUR seeds and the four-seed mean exceeds 0.0074.
    # Otherwise [S30] authorises NO [S31] arm, and that is the finding.
    "s30_telebag_s2": [
        ("s30s2-ctl", {"seed": "2"}),
        ("s30s2-tele-bag", {"seed": "2", "run.model_tier": "micro_sig"}),
    ],
    "s30_telebag_s3": [
        ("s30s3-ctl", {"seed": "3"}),
        ("s30s3-tele-bag", {"seed": "3", "run.model_tier": "micro_sig"}),
    ],
    "wd": [
        ("wd0", {"optim.weight_decay": "0.0"}),
        ("wd0.1", {"optim.weight_decay": "0.1"}),
        ("wd0.3", {"optim.weight_decay": "0.3"}),
    ],
    # DEPTH AT EQUAL BODY CAPACITY — the ladder in `scmd/model/scmd.py` beside `MICRO`. Four
    # architecture rungs at depth 5/7/14/20 whose bodies (`total - embedding`) span 3.0%, with the
    # encoder:decoder ratio held in [0.67, 0.75] so shape is not a second axis. Read that module's
    # comment before this table: the embedding share moves 27.6% -> 42.5% across the rungs and
    # CANNOT be held while the body is, which is the confound `configs/micro.toml`'s header names.
    #
    # THREE OF THE SIX ARMS ARE THE SAME ARCHITECTURE, AND THAT IS THE POINT. `plan/P14-tuning/`'s
    # selection rule 2 refuses to read a delta smaller than the seed-noise floor, and this project
    # has never measured that floor. `l7s0/l7s1/l7s2` are the control at seeds 0/1/2: they buy the
    # floor and the control in the same batch, so the ranking is readable the night it is run
    # instead of waiting on a separate one. Rank the four architectures only against a delta that
    # clears the spread of these three.
    #
    # `run.model_tier` is in `IMMUTABLE_PROVENANCE`, so each arm needs its own `run_id` — which
    # `_plan` already gives it.
    # THE MICRO-BATCH IS PER ARM AND THE EFFECTIVE BATCH IS NOT. Every arm is 64 = micro x accum,
    # which is what `configs/micro.toml` argues must be held; the split is forced by a 16 GB card,
    # measured 2026-08-19 with `scmd.model.cli throughput --advisory` (a laptop figure, advisory by
    # construction, used to SIZE the run and never quoted as a result):
    #
    #     rung  depth   d   micro accum  peak VRAM  ms/micro-step  ms/optimizer-step
    #     l5      5    304   16     4     10.43 GB      278.8            1,115
    #     l7      7    256   32     2      9.79 GB      293.4              587   <- the control
    #     l14    14    184    8     8      9.54 GB      320.3            2,562
    #     l20    20    152    8     8     12.24 GB      453.3            3,627
    #
    # `l14` at micro 16 and `l20` at micro 16 both refuse to allocate. Leaving the config's 32 in
    # place would have OOMed two of six arms several hours into a night, which is what the
    # pre-flight probe existed to catch.
    #
    # AND THE WALL-CLOCK COLUMN IS ITSELF A RESULT, read it before costing a deeper batch. The rungs
    # are near-iso-FLOP by construction (depth x d^2 is 462k for l20 against 459k for the control)
    # and l20 still costs 6.2x the control's wall clock. That is not arithmetic, it is occupancy:
    # at d = 152 the head dimension is 19 and the per-layer matmuls stop filling the card, so depth
    # is bought at a price this tier's FLOP accounting does not show. On node1's part the ratio
    # would differ; it is a fact about a 4090 Laptop, not about the architecture.
    "arch": [
        ("l5", {"run.model_tier": "micro_l5",
                "optim.micro_batch": "16", "optim.accum_steps": "4"}),
        ("l7s0", {"run.model_tier": "micro", "seed": "0",
                  "optim.micro_batch": "32", "optim.accum_steps": "2"}),
        ("l7s1", {"run.model_tier": "micro", "seed": "1",
                  "optim.micro_batch": "32", "optim.accum_steps": "2"}),
        ("l7s2", {"run.model_tier": "micro", "seed": "2",
                  "optim.micro_batch": "32", "optim.accum_steps": "2"}),
        ("l14", {"run.model_tier": "micro_l14",
                 "optim.micro_batch": "8", "optim.accum_steps": "8"}),
        ("l20", {"run.model_tier": "micro_l20",
                 "optim.micro_batch": "8", "optim.accum_steps": "8"}),
    ],
    # ══ [S37] — THE CONFIG SCREEN OF THE 2026-09-07 SIX-CARD ROUND. ═════════════════════════════
    #
    # The twelve arms are `_S37_ARMS` below and the five seed batches are built from it — see the
    # note there for why this one list is expanded rather than typed out five times, and why that
    # is still a code change rather than a command line.
}


# ══ [S37]'s ARM LIST, AND THE FIVE SEEDS BUILT FROM IT ═══════════════════════════════════════════
#
# TWELVE ARMS AT **PILOT** TIER, `--config configs/pilot40m-screen.toml --steps 21104`, which is 8
# epochs of 2,638. Everything in that sentence is a correction to how this project has screened
# before, and each part is measured rather than argued:
#
#   * **PILOT, NOT `micro`.** `doc/ceiling-review-2026-09.md` §3.3 ran the owed instrument — pointer
#     MRR on the 100-epoch checkpoints — and the micro screen DOES NOT TRANSFER. Gains shrink ~3.5x
#     (cdepth-dual +83.6% -> +23.5%, d8-dual +78.6% -> +3.7%) and the ORDER inverts: `d8-dual`
#     dominated `s32-d8` at micro and falls below it at pilot. Three 100-epoch arms were authorised
#     on that ranking. This batch does not repeat it.
#   * **8 EPOCHS IS A RANK PROXY AND NOT A LEVEL PROXY.** Same document, §2.3: pass@32 reaches
#     0.2190 by epoch 16 against a final 0.2700. 8 is half of that and is what five seeds cost on
#     the fleet that exists — 12 arms x 8 epochs is 32.4 h on a 4090 and 44.0 h on a 5080, so the
#     screen clears in under two days on every card at once. The honest price is stated at
#     `dropout_dec` in `configs/pilot40m-screen.toml`: 8 repetitions is a real repetition regime and
#     is still short of the 100 the axis is about, so dropout's screen result is a lead, not a
#     verdict, and it gets a 100-epoch arm whichever way it reads.
#   * **AND THE COSINE FINISHES.** `_plan` injects `optim.schedule_total_steps = steps` into every
#     arm, which is why this batch can ask the LR question at all: the committed `lr` and `warmup`
#     batches above ranked arms that all finished at >= 99.98% of peak LR (GAP-RUNS-019).
#
# THE AXES, and every one of them is a value nobody chose rather than a value someone tuned:
#
#   lr        1e-4 / 6e-4 / 1e-3 against the shipped 3e-4. S16 compared 3e-4 and 6e-4 at 20 epochs
#             and it is the one comparison this project has; it was run under the bug.
#   warmup    x beta2, the 2x2 minus the shipped corner. `ma2021warmup`'s `2/(1 - beta2)` gives 40
#             at 0.95 and 2,000 at 0.999, so `warmup 2000 + beta2 0.95` — what has always shipped —
#             is neither. The two CONSISTENT corners are `w40b95` and `w2000b999`.
#   dropout   0.1 (§8.1's own decoder value, never implemented until 2026-08-09 and never run at any
#             value) and 0.2. The pilot's memorisation gap is 1.94x; `xue2023repeat` measures +1.2
#             under repetition with an optimum at 0.2-0.3.
#   p_tac     §8.1's 0.5, on `corpus_v2s` — corpus_v2 REBUILT WITH SPANS, 192,846 rows,
#             `n_with_spans` 102,448, train-side three-way intersection **168,818** (re-derived
#             2026-09-06; note `steps_per_epoch` is 2,638 for it and for corpus_v2 alike, so the two
#             are step-comparable). GAP-M5-007 said the objective was unreachable; the shard that
#             reaches it has existed for weeks.
#   ptraux    0.1. Expected NOT to help — §3.4 of the ceiling review found a +83.6% pointer MRR
#             buying 3.18x FEWER proofs on the informative complement — and here to confirm that
#             from the objective side rather than the representation side.
#
# `ptac0` IS NOT REDUNDANT WITH `ctl` AND MUST NOT BE DROPPED. corpus_v2s carries its own
# `corpus_id` (2a063f6c33c8d9f1 against corpus_v2's 9831f3a0501bc66a) and 10 more rows. Reading
# `ptac50` against `ctl` would price the corpus as well as the objective; reading it against `ptac0`
# prices only the objective. Same reason `[S34]`'s promotion rule says "beats ITS OWN single-stream
# twin", not "beats the control".
_S37_ARMS: list[tuple[str, dict[str, str]]] = [
    ("ctl", {}),
    ("lr1e4", {"optim.peak_lr": "1e-4"}),
    ("lr6e4", {"optim.peak_lr": "6e-4"}),
    ("lr1e3", {"optim.peak_lr": "1e-3"}),
    ("w40b95", {"optim.warmup_steps": "40", "optim.beta2": "0.95"}),
    ("w2000b999", {"optim.warmup_steps": "2000", "optim.beta2": "0.999"}),
    ("w40b999", {"optim.warmup_steps": "40", "optim.beta2": "0.999"}),
    ("drop01", {"optim.dropout_dec": "0.1"}),
    ("drop02", {"optim.dropout_dec": "0.2"}),
    ("ptac0", {"data.shard": "corpus_v2s", "data.n_examples": "168818"}),
    ("ptac50", {"data.shard": "corpus_v2s", "data.n_examples": "168818",
                "objective.p_tac": "0.5"}),
    ("ptraux", {"objective.ptr_aux_weight": "0.1"}),
]

#: FIVE SEEDS, ONE PER CARD, AND THE CARD IS THE REASON THERE ARE FIVE.
#:
#: The round has six cards of three kinds (node1's 4090, a borrowed 4090, four 5080s), and the
#: obvious schedule — spread 24 runs over whatever is free — CONFOUNDS ARM WITH CARD. Two arms
#: trained on different cards differ by arm AND by card: bf16 accumulation order, cuBLAS/cuDNN
#: heuristics that key on SM count, and Inductor's per-device autotuning all differ between sm_89
#: and sm_120. This repo already records that reduction order moves its numbers — `[S9.thresholds]`
#: notes the invariance figure is not invariant to the compile/flex switches (6.668e-07 bare against
#: 4.584e-07 compiled) — and `train.resume_bitwise` is a gated row precisely because bitwise
#: identity is a per-host property.
#:
#: It would matter at exactly this effect size. S30's four-seed follow-up measured the across-seed
#: sd of its delta at 0.023204 against a within-seed half-width of 0.006349: the arm effects being
#: ranked here are SMALLER THAN SEED NOISE, and a card-induced divergence of the training trajectory
#: is seed-like in character. Confounded with card, the ranking would not be attributable.
#:
#: So: ONE SEED PER CARD, every arm of that seed on that card. Then every arm-vs-arm and
#: arm-vs-control contrast is WITHIN one card, and card is perfectly confounded with SEED — which is
#: acceptable because seed is a nuisance factor the across-seed statistic already integrates over.
#: It costs only the order in which jobs are assigned to queue files, and it buys five seeds where
#: the previous screens had two. What it costs honestly: seeds 2 and 3 differ by seed AND card, so
#: no single-seed contrast may be read, and every arm row carries its card id so the confound is
#: visible rather than silent.
#:
#: EXPANDED FROM ONE LIST RATHER THAN TYPED FIVE TIMES, and that does not weaken this module's rule
#: that "an arm list that could be typed at the shell is an arm list nobody can reproduce from the
#: repo". The rule is about REPRODUCIBILITY FROM THE REPO, not about literal characters: this
#: expansion is in the file, under version control, and `test_the_sweep_plans_equal_compute_per_arm`
#: pins the resulting key set, so adding or dropping a seed is still a visible diff. Five copies of
#: twelve arms would have been sixty lines in which one transposed override could hide.
BATCHES.update({
    f"s37_screen{'' if s == 0 else f'_s{s}'}": [
        (f"s37{'' if s == 0 else f's{s}'}-{arm}",
         ({} if s == 0 else {"seed": str(s)}) | sets)
        for arm, sets in _S37_ARMS
    ]
    for s in range(5)
})


# ══ P17 Phase 1 — built from the pre-registration, never typed ═════════════════════════════════════
#: `tests/fixtures/p17_prereg.json` fixes the arm SHAPES before Phase 0 and records the realised
#: values (w_a, w_b, cart_p, pad_norm, eps, peak LR) in `phase1_realised` after Phase 0's rules run
#: and BEFORE any arm launches. Until that block exists no `p17_screen_*` batch is registered, so an
#: arm cannot be launched on a value nobody measured. Seeds/cards per the fixture: seed 0 node1, seed
#: 1 ws-rtx4090, seed 2 split over the two ws-rtx5080-top cards with a control on EACH card.
def _p17_batches() -> dict[str, list[tuple[str, dict[str, str]]]]:
    fixture = REPO / "tests" / "fixtures" / "p17_prereg.json"
    if not fixture.is_file():
        return {}
    realised = json.loads(fixture.read_text(encoding="utf-8")).get("phase1_realised")
    return _p17_arms(realised) if realised else {}


def _p17_arms(realised: dict[str, Any]) -> dict[str, list[tuple[str, dict[str, str]]]]:
    """The four P17 seed batches from a `phase1_realised` block. Pure, so it is testable before the
    block exists."""
    from scmd.model.objective import PAD_NORMS

    common = {"optim.peak_lr": str(realised["peak_lr"]), "optim.eps": str(realised["eps"])}
    if str(realised["pad_norm"]) not in PAD_NORMS:
        # The objective's own vocabulary (`base` / `weighted` / `content`); a realised block naming
        # anything else would be refused at every arm's `RunSpec.check` after the batch launched.
        raise ValueError(f"phase1_realised.pad_norm {realised['pad_norm']!r} is not one of "
                         f"{PAD_NORMS}")
    pad = {"objective.pad_norm": str(realised["pad_norm"])}
    arms: list[tuple[str, dict[str, str]]] = [("ctl", {})]
    weights = [("wa", realised["w_a"])] + ([("wb", realised["w_b"])] if realised.get("w_b") else [])
    arms += [(n, {"objective.pad_weight": str(w), **pad}) for n, w in weights]
    arms += [("eos", {"objective.eos_terminator": "true"})]
    arms += [(f"eos-{n}", {"objective.eos_terminator": "true", "objective.pad_weight": str(w), **pad})
             for n, w in weights]
    cart = {"objective.t_weight": "cart", "objective.cart_p": str(realised["cart_p"])}
    arms += [("cart", cart), ("eos-cart", {"objective.eos_terminator": "true", **cart})]
    if realised.get("spread_ratio"):
        ratio = str(realised["spread_ratio"])
        arms += [("spread", {"optim.lr_spread": "loguniform", "optim.lr_spread_ratio": ratio}),
                 ("cycle", {"optim.lr_spread": "cycle", "optim.lr_spread_ratio": ratio,
                            "optim.lr_spread_block": str(realised["spread_block"])})]
    arms = [(n, common | sets) for n, sets in arms]
    out = {"p17_screen": [(f"p17-{n}", sets) for n, sets in arms],
           "p17_screen_s1": [(f"p17s1-{n}", {"seed": "1"} | sets) for n, sets in arms]}
    half = [a for a in arms if a[0] != "ctl"]
    out["p17_screen_s2a"] = [(f"p17s2a-{n}", {"seed": "2"} | sets)
                             for n, sets in [arms[0], *half[0::2]]]
    out["p17_screen_s2b"] = [(f"p17s2b-{n}", {"seed": "2"} | sets)
                             for n, sets in [arms[0], *half[1::2]]]
    return out


BATCHES.update(_p17_batches())


def _plan(batch: str, steps: int, config: str, *, tag: str = "") -> list[dict[str, Any]]:
    """One job per arm. `sets` gains `optim.schedule_total_steps = steps` — see GAP-RUNS-019.

    WITHOUT THAT LINE A SWEEP RANKS AN EARLY TRANSIENT. `--steps` caps how many optimizer steps run
    and never touched `LrSchedule`, whose `total_steps` comes from `epochs x steps_per_epoch` =
    263,800. So every arm of the 2026-08-09 `lr` and `warmup` batches finished at >= 99.98% of its
    peak LR: the `lr` ranking measured descent speed at constant near-peak LR over 1.5 epochs (real,
    but not an answer about a completed schedule, and its winner sat at the grid edge), and the
    `warmup` ranking compared warmup FRACTIONS of 1%/10%/50% of the budget against 0.015%/0.15%/0.76%
    in the real run. Both are retired as inputs to any decision;
    `doc/training-retrospective.md` section 5 is the reading.

    An arm may still override it — `BATCHES` entries are applied AFTER, so a batch that deliberately
    varies the schedule length can.
    """
    if batch not in BATCHES:
        raise SystemExit(f"unknown batch {batch!r}; known: {sorted(BATCHES)}")
    return [{"arm": arm, "run_id": f"sweep{tag}-{batch}-{arm}",
             "sets": {"optim.schedule_total_steps": str(steps), **sets},
             "config": config, "steps": steps}
            for arm, sets in BATCHES[batch]]


def _steps_done(run_id: str) -> int:
    """The step a `--resume` of `run_id` would START from, or 0 if the run is new.

    READ FROM THE CHECKPOINT, NOT FROM THE STORE, and the difference is not academic. The store's
    max step runs AHEAD of the newest checkpoint by up to `ckpt.every_steps` — steps are logged every
    step and checkpointed every 500 — so `sweep-arch-l7s1` has store rows to 4,266 and a newest
    checkpoint at 4,000. `--resume` restores the CHECKPOINT and the store rolls back to meet it, so
    budgeting off the store's 4,266 would hand the arm 1,010 remaining steps where it needs 1,276 and
    quietly finish it 266 steps short of every arm it is compared against.
    """
    from scmd.common.paths import load_host_config
    from scmd.train import ckpt as ckpt_mod
    from scmd.train.run import RunPaths
    try:
        stem = ckpt_mod.latest_valid(RunPaths(load_host_config().run_dir(run_id)).ckpt)
    except (FileNotFoundError, OSError):
        return 0
    if stem is None:
        return 0
    return int(pathlib.Path(stem).stem.split("_")[-1])


def _train(job: dict[str, Any], *, extra: list[str]) -> int:
    """One arm, trained to EXACTLY `job["steps"]` optimizer steps whether or not it starts at zero.

    GAP-RUNS-022. `--resume` on this driver resumes at ARM granularity — it skips arms already in the
    artifact — and until 2026-08-19 an arm that was itself interrupted could never be finished: this
    function passed neither `--resume` nor an adjusted budget, so the trainer restarted at step 1 and
    `MetricStore` refused it (`AppendOnly: step 1 was already logged (last = 4266)`). The arm's run id
    was then poisoned for good, and `l7s1` — one of three seed-floor arms — died that way 554 s in.

    AND `--resume` ALONE WOULD HAVE BEEN WORSE THAN THE BUG. `scmd/train/run.py:1601` reads `--steps`
    as "this many MORE steps" (`want = args.steps`, then `fit` does `target = trainer.step + want`),
    so a resumed arm would have trained 4,000 + 5,276 and quietly received 1.76x the compute of every
    arm it is compared against. Equal compute is the only reason a sweep can rank at all, so the
    remaining budget is computed here and the two flags are passed together or not at all.
    """
    done = _steps_done(job["run_id"])
    want = int(job["steps"]) - done
    if done and want <= 0:
        print(f"  {job['run_id']}: already at {done}/{job['steps']} steps — training skipped",
              file=sys.stderr)
        return 0
    if done:
        print(f"  {job['run_id']}: resuming at {done}/{job['steps']} — {want} steps remain",
              file=sys.stderr)
        extra = [*extra, "--resume"]
    cmd = [sys.executable, "-m", "scmd.train.run", "--config", job["config"],
           "--run-id", job["run_id"], "--steps", str(want), *extra]
    for k, v in job["sets"].items():
        cmd += ["--set", f"{k}={v}"]
    print(f"  $ {' '.join(cmd)}", file=sys.stderr)
    return subprocess.run(cmd, cwd=REPO, check=False).returncode


def _score(job: dict[str, Any], *, draws: int, limit: int, out_dir: Path) -> dict[str, Any] | None:
    """The arm's final checkpoint, on the held-out complement. Ranking currency."""
    dest = out_dir / f"{job['run_id']}.json"
    cmd = [sys.executable, "tools/measure/heldout_loss.py", "--run", job["run_id"],
           "--config", job["config"], "--draws", str(draws), "--out", str(dest)]
    # THE ARM'S OWN OVERRIDES, FORWARDED — and their absence outlived a whole campaign.
    # `_train` applies `job["sets"]` and the scorers did not, so every [S34] arm was measured
    # through the BATCH config: twelve arms across four shards sharing one `design_sha`, and
    # the dual arms scored on a corpus with no `<sig>` in it — i.e. with the readout under
    # test switched off. `run.py` refuses that pairing at training time; this path never
    # reaches that guard, which is why the forwarding has to happen here.
    for _k, _v in job["sets"].items():
        # DATA AND MODEL ONLY — deliberately NOT `seed`, and not `optim.*`. `heldout_design` takes
        # `run_seed=spec.seed`, so forwarding an arm's training seed would move the scored
        # POPULATION with it and make the seed-0 and seed-1 measurements of one arm two different
        # measurements. The seed belongs to the weights; the shard, the tokenizer and the model tier
        # are what decide what is being scored, and they are the ones that were missing.
        if _k.startswith("data.") or _k == "run.model_tier":
            cmd += ["--set", f"{_k}={_v}"]
    if limit:
        cmd += ["--limit", str(limit)]
    # The LAST checkpoint only: a sweep ranks finished arms, and scoring every checkpoint of every
    # arm is the full curve pass, which is a different (and much longer) job.
    from scmd.common.paths import load_host_config
    from scmd.train import ckpt as ckpt_mod
    from scmd.train.run import RunPaths

    cfg = load_host_config()
    stems = ckpt_mod.list_checkpoints(RunPaths(cfg.run_dir(job["run_id"])).ckpt)
    if not stems:
        print(f"  {job['run_id']}: no checkpoint to score", file=sys.stderr)
        return None
    last = max(int(p.stem.split("_")[-1]) for p in stems)
    cmd += ["--steps", str(last)]
    print(f"  $ {' '.join(cmd)}", file=sys.stderr)
    if subprocess.run(cmd, cwd=REPO, check=False).returncode != 0:
        return None
    return json.loads(dest.read_text(encoding="utf-8"))


def _score_mrr(job: dict[str, Any], *, limit: int, out_dir: Path) -> dict[str, Any] | None:
    """Held-out gold-premise pointer MRR — the S30 screen's RANKING key (2026-08-09's held-out
    discipline plus `doc/graph-tokenizer-wl.md`'s currency; held-out NELBO stays reported beside,
    because `tay2022scale`'s inversion is why loss alone stopped being the key)."""
    dest = out_dir / f"{job['run_id']}-mrr.json"
    cmd = [sys.executable, "tools/measure/pointer_mrr.py", "--run", job["run_id"],
           "--config", job["config"], "--out", str(dest)]
    # THE ARM'S OWN OVERRIDES, FORWARDED — and their absence outlived a whole campaign.
    # `_train` applies `job["sets"]` and the scorers did not, so every [S34] arm was measured
    # through the BATCH config: twelve arms across four shards sharing one `design_sha`, and
    # the dual arms scored on a corpus with no `<sig>` in it — i.e. with the readout under
    # test switched off. `run.py` refuses that pairing at training time; this path never
    # reaches that guard, which is why the forwarding has to happen here.
    for _k, _v in job["sets"].items():
        # DATA AND MODEL ONLY — deliberately NOT `seed`, and not `optim.*`. `heldout_design` takes
        # `run_seed=spec.seed`, so forwarding an arm's training seed would move the scored
        # POPULATION with it and make the seed-0 and seed-1 measurements of one arm two different
        # measurements. The seed belongs to the weights; the shard, the tokenizer and the model tier
        # are what decide what is being scored, and they are the ones that were missing.
        if _k.startswith("data.") or _k == "run.model_tier":
            cmd += ["--set", f"{_k}={_v}"]
    if limit:
        cmd += ["--limit", str(limit)]
    print(f"  $ {' '.join(cmd)}", file=sys.stderr)
    if subprocess.run(cmd, cwd=REPO, check=False).returncode != 0:
        return None
    return json.loads(dest.read_text(encoding="utf-8"))


def main() -> int:
    from scmd.common.paths import load_host_config

    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--batch", required=True, help=f"one of {sorted(BATCHES)}")
    ap.add_argument("--config", default="configs/micro.toml")
    ap.add_argument("--steps", type=int, required=True, help="EQUAL optimizer steps per arm")
    ap.add_argument("--draws", type=int, default=2, help="`t` midpoints per row when scoring")
    ap.add_argument("--limit", type=int, default=4096,
                    help="held-out rows to score (0 = all 24,029). 4096 is ~6x cheaper and enough "
                         "to RANK; the full set is for a published curve, not for a sweep")
    ap.add_argument("--resume", action="store_true", help="skip arms already in the artifact")
    ap.add_argument("--dry-run", action="store_true", help="print the plan and exit")
    ap.add_argument("--tag", default="",
                    help="suffix the run ids: `sweep<tag>-<batch>-<arm>`. NEEDED WHENEVER "
                         "`configs/micro.toml` HAS MOVED — the id is the store's key, so reopening "
                         "`sweep-lr-lr3e4` under a changed `config_hash` raises ProvenanceDrift. "
                         "The 2026-08-09 batches are un-tagged and are kept as GAP-RUNS-019's "
                         "evidence; do not overwrite them.")
    ap.add_argument("--out", default="",
                    help="artifact directory, or a path ending .json (its parent is used)")
    args = ap.parse_args()

    cfg = load_host_config()
    plan = _plan(args.batch, args.steps, args.config, tag=args.tag)
    # `--out` naming a FILE is how `$data_root/data/sweeps/warmup.json/` became a directory
    # containing `warmup.json` on 2026-08-09. Accept either spelling rather than mkdir the file.
    out_dir = Path(args.out) if args.out else Path(cfg.data_root) / "data" / "sweeps"
    if out_dir.suffix == ".json":
        out_dir = out_dir.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / f"{args.batch}{args.tag}.json"

    print(f"sweep {args.batch!r}: {len(plan)} arms x {args.steps} steps on {args.config} "
          f"(host {cfg.name})", file=sys.stderr)
    # THE TIER IS READ FROM THE CONFIG, NOT ASSERTED. This line used to say "Every arm is --tier
    # micro", which was true of every batch that existed when it was written and became false the
    # moment `s37_screen` ran at `pilot40m-screen` (the micro screen's rankings do not transfer —
    # `doc/ceiling-review-2026-09.md` §3.3). A banner that names the wrong tier is worse than no
    # banner: it is a disclosure a reader would rely on. The first clause does not change with the
    # tier and is the load-bearing half.
    from scmd.common import config as _config_mod
    _tier = str(_config_mod.resolve(args.config, ())["run"]["tier"])
    print(f"A SWEEP RANKS; IT MEASURES NOTHING GATED. Every arm is --tier {_tier}; "
          f"`check_host_allows` refuses it on any host whose `tiers_allowed` omits it.",
          file=sys.stderr)
    for j in plan:
        print(f"  {j['arm']:12s} {j['sets']}", file=sys.stderr)
    if args.dry_run:
        return 0

    done: dict[str, Any] = {}
    if args.resume and dest.is_file():
        prev = json.loads(dest.read_text(encoding="utf-8"))
        if prev.get("steps") == args.steps and prev.get("batch") == args.batch:
            done, redo = resumable(prev.get("arms", []))
            print(f"resuming: {len(done)} arms already run at this step budget", file=sys.stderr)
            if redo:
                print(f"  re-running {len(redo)} arm(s) whose train did not exit 0: "
                      f"{', '.join(redo)}", file=sys.stderr)

    t0 = time.time()
    arms: list[dict[str, Any]] = list(done.values())
    for i, job in enumerate(plan, start=1):
        if job["arm"] in done:
            continue
        print(f"[{i}/{len(plan)}] {job['arm']}", file=sys.stderr)
        ta = time.time()
        rc = _train(job, extra=[])
        row: dict[str, Any] = {"arm": job["arm"], "run_id": job["run_id"], "sets": job["sets"],
                               "train_rc": rc, "train_s": round(time.time() - ta, 1)}
        if rc == 0:
            scored = _score(job, draws=args.draws, limit=args.limit, out_dir=out_dir)
            if scored and scored.get("checkpoints"):
                c = scored["checkpoints"][-1]
                row["step"] = c["step"]
                row["heldout"] = {k: v["loss"] for k, v in c["populations"].items()}
                row["se_unpaired"] = {k: v.get("se_unpaired") for k, v in c["populations"].items()}
                # Kept so the ranking below can be PAIRED. Two arms score the same chunks under the
                # same corruptions (common random numbers by design), so the between-example term —
                # this theorem is harder than that one — cancels exactly in the difference.
                row["per_chunk"] = c.get("per_chunk", {})
                row["design_sha"] = scored["design"]["design_sha"]
                row["autocast"] = scored["provenance"].get("autocast", "")
            mrr = _score_mrr(job, limit=args.limit, out_dir=out_dir)
            if mrr:
                row["mrr"] = mrr["mrr"]
                row["mrr_pairs"] = mrr["n_pairs"]
                row["zero_gold_frac"] = mrr["zero_gold_frac"]
        arms.append(row)
        _write(dest, args, cfg, arms, t0)
        h = row.get("heldout", {}).get("union")
        print(f"  {job['arm']}: held-out union {h if h is None else round(h, 6)} "
              f"({row['train_s']:.0f}s train)", file=sys.stderr)

    # THE TWO RANKING KEYS, AND WHY BOTH SURVIVED THE MERGE. `_pair_against_best` is the paired
    # machinery on held-out union and it runs UNCONDITIONALLY — it is what the `--resume` file
    # carries, so a batch scored today stays comparable to one scored before S30 existed. The MRR
    # branch below changes only what is PRINTED as the primary order: for the `s30_screen` batch the
    # question is whether a channel helps the POINTER, and held-out union averages that ~0.6% class
    # away (the S16 lesson — a per-step ratio of a rare class is noise). Paired deltas are printed
    # beside it either way, so nothing the loss key would have said is lost.
    ranked = sorted((a for a in arms if a.get("heldout")),
                    key=lambda a: a["heldout"]["union"])
    _pair_against_best(ranked)
    _write(dest, args, cfg, arms, t0)

    with_mrr = [a for a in arms if a.get("mrr") is not None]
    if with_mrr:
        print("\nRANKING (held-out pointer MRR, higher is better — the S30 key; held-out loss and "
              "its PAIRED delta against the loss-best arm beside):", file=sys.stderr)
        for r, a in enumerate(sorted(with_mrr, key=lambda a: -a["mrr"]), start=1):
            h = a.get("heldout", {}).get("union")
            pv = a.get("paired_vs_best") or {}
            tail = f"  Δ {pv['delta']:+.6f} ± {pv['se_delta']:.6f}" if pv.get("se_delta") else ""
            print(f"  {r}. {a['arm']:14s} mrr {a['mrr']:.6f}  "
                  f"heldout {h if h is None else round(h, 6)}{tail}  {a['sets']}", file=sys.stderr)
    else:
        print("\nRANKING (held-out union, lower is better). Deltas are PAIRED against the best arm:",
              file=sys.stderr)
        for r, a in enumerate(ranked, start=1):
            p = a.get("paired_vs_best") or {}
            tail = ""
            if r > 1 and p.get("se_delta"):
                tail = (f"  Δ {p['delta']:+.6f} ± {p['se_delta']:.6f}  z {p['z']:+.2f}"
                        f"  gain {p['pairing_gain']:.2f}x")
            elif r == 1:
                tail = "  (reference)"
            print(f"  {r}. {a['arm']:12s} {a['heldout']['union']:.6f}{tail}  {a['sets']}",
                  file=sys.stderr)

    unresolved = [a["arm"] for a in ranked[1:]
                  if (a.get("paired_vs_best") or {}).get("z") is not None
                  and abs(a["paired_vs_best"]["z"]) < 2.0]
    if unresolved:
        print(f"  UNRESOLVED AT THIS BUDGET (|z| < 2 against the best arm): {unresolved}. "
              f"`plan/P14-tuning/objective.md` clause 2: a delta below the noise floor is not a "
              f"ranking. Grow seeds or abandon the batch — do not read the order.", file=sys.stderr)
    if len({a["design_sha"] for a in ranked if a.get("design_sha")}) > 1:
        print("  WARNING: arms were scored under DIFFERENT held-out designs; the ranking is not "
              "a comparison.", file=sys.stderr)
    print(f"wrote {dest}", file=sys.stderr)

    # A batch whose arms were KILLED did not do what it was asked, and must not report success.
    # `scmd.pm.supervisor` records a job terminal on its exit code and then SKIPS it on resume, so
    # exiting 0 here made the 2026-08-31 card reclaim invisible one layer out: three killed arms,
    # both telebag jobs logged "ok", and the relaunched supervisor stopped in 65 ms with
    # "resuming: 2 job(s) already terminal in the log". The ranking is still written — it is the
    # honest partial record — but the exit code says the batch is incomplete.
    killed = incomplete_arms(arms)
    if killed:
        print(f"  INCOMPLETE: {len(killed)} arm(s) did not train to the step budget "
              f"({', '.join(killed)}). Re-run this batch; --resume keeps the finished arms and "
              f"picks each killed arm up from its last checkpoint.", file=sys.stderr)
        return 1
    return 0


def _pair_against_best(ranked: list[dict[str, Any]]) -> None:
    """Paired `arm - best` on the union, in place. THE POINT OF COMMON RANDOM NUMBERS.

    Every arm scores the same chunks under the same corruptions, so the between-example term is
    common and cancels exactly in the per-chunk difference. What survives is the sd of that
    difference, which is what actually bounds how small a change this budget can resolve — and it is
    typically far smaller than either arm's marginal `se_unpaired`.

    Reported rather than assumed: `pairing_gain` is `se_unpaired / se_delta`, so a batch where
    pairing bought nothing says so instead of looking precise.
    """
    if len(ranked) < 2:
        return
    best = ranked[0]
    ref = (best.get("per_chunk") or {}).get("union")
    for a in ranked[1:]:
        cur = (a.get("per_chunk") or {}).get("union")
        if not ref or not cur or len(cur) != len(ref):
            a["paired_vs_best"] = {"note": "per-chunk vectors absent or misaligned — this arm was "
                                           "scored by a heldout_loss.py that did not persist them"}
            continue
        d = [y - x for x, y in zip(ref, cur)]
        n = len(d)
        mean = sum(d) / n
        sd = math.sqrt(sum((x - mean) ** 2 for x in d) / (n - 1)) if n > 1 else 0.0
        se = sd / math.sqrt(n) if n else float("nan")
        se_unpaired = (a.get("se_unpaired") or {}).get("union")
        a["paired_vs_best"] = {
            "reference_arm": best["arm"], "n_chunks": n, "delta": mean, "sd_delta": sd,
            "se_delta": se, "z": (mean / se if se else float("nan")),
            "se_unpaired_for_scale": se_unpaired,
            "pairing_gain": (se_unpaired / se) if (se and se_unpaired) else None,
        }


#: The selection rule, as FILES rather than as a paragraph someone remembers. `plan/P14-tuning/`'s
#: objective says "`tools/sweep.py` sha256s this file and stamps `selection_rule_sha` into every
#: artifact, so pre-registration is a property of the record rather than of the order someone
#: remembers doing things" — and until 2026-08-19 nothing did it. That is WR-79's shape (a document
#: asserting a mechanism with no producer) in this phase, caught by reading `_write`.
SELECTION_RULE = ("plan/P14-tuning/objective.md", "plan/P14-tuning/gates.md",
                  "plan/P14-tuning/caveats.md", "plan/P14-tuning/grounding.md")


def _selection_rule_sha() -> dict[str, str]:
    """sha256 per protocol document, so a rule edited after a batch ran is VISIBLE in the artifact.

    Missing rather than fatal: a batch may legitimately run in a tree where the phase has not
    landed, and a recorded `"absent"` is a better record than a crash or a silent omission.
    """
    from hashlib import sha256
    out: dict[str, str] = {}
    for rel in SELECTION_RULE:
        f = REPO / rel
        out[rel] = sha256(f.read_bytes()).hexdigest() if f.is_file() else "absent"
    return out


def incomplete_arms(arms: list[dict[str, Any]]) -> list[str]:
    """Arms whose train did not reach the step budget, in `arms` order.

    `train_rc is None` is not a kill — it is a row from before the key existed, and the caller
    cannot tell success from failure there, so it is not reported as one.
    """
    return [a["arm"] for a in arms if a.get("train_rc") not in (0, None)]


def resumable(prev_arms: list[dict[str, Any]]) -> tuple[dict[str, Any], list[str]]:
    """Split a previous run's arms into (done, must-re-run).

    An arm whose train did not exit 0 was KILLED, not run — SIGKILL from an OOM killer or from
    another tenant reclaiming the card. It must NOT count as done: otherwise ``--resume`` skips
    it forever and the batch reports a one-armed comparison as if it were complete. Its row is
    replaced by the re-run's; the kill itself stays in the job log.
    """
    all_prev = {a["arm"]: a for a in prev_arms}
    done = {k: v for k, v in all_prev.items() if v.get("train_rc") == 0}
    return done, sorted(set(all_prev) - set(done))


def _write(dest: Path, args: Any, cfg: Any, arms: list[dict[str, Any]], t0: float) -> None:
    dest.write_text(json.dumps({
        "selection_rule_sha": _selection_rule_sha(),
        "batch": args.batch,
        "config": args.config,
        "steps": args.steps,
        "heldout_draws": args.draws,
        "heldout_limit": args.limit,
        "host": cfg.name,
        "ranked_on": "held-out loss over the complement of the train intersection — NEVER training "
                     "loss, because the corpus is seen ~100 times and a training-loss ranking would "
                     "rank memorisation",
        "not_a_measurement":
            "a sweep RANKS configurations against each other. Every arm is --tier micro, which this "
            "host allows only where gpu24 is refused, and no figure here can satisfy a "
            "`required_measurement`.",
        "arms": arms,
        "wall_s": round(time.time() - t0, 1),
    }, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
