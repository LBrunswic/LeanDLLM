"""S12's run entrypoint: one process, one card, one record — and a number that names its commit.

WHAT THIS FILE IS DEFENDING, IN ONE SENTENCE
────────────────────────────────────────────
R4's whole value is *attributability* — "the AR baseline saw the same data, on the same card, from
this commit" — and every one of those clauses is a field that has to be captured at the moment the
run starts, because none of them can be reconstructed afterwards from a loss curve.

So this file is mostly refusals. It refuses a gate run from a dirty tree (`metrics.open_run`), a gate
run on a synthetic corpus, a gate run whose declared card is not the card underneath it, a run on a
tier this host is not allowed to claim, a config key nobody reads, and a second trainer on the one
GPU. What is left over is a training loop, and `scmd.train.loop.Trainer` already is that.

THE LOOP IS COMPOSED WITH, NOT SUBCLASSED — AND `sink=None` IS THE REASON
────────────────────────────────────────────────────────────────────────
`Trainer` accepts a metric sink and logs each step itself, using a CONSTANT `flops_per_step`. That
constant is wrong on the last step of every epoch, and not harmlessly: `IndexStream` stops at the
epoch boundary, so with 192,836 examples and an effective batch of 64 the final step of each epoch
carries **4 examples, not 64**, in roughly 4/64 of the wall time. A constant numerator over a short
denominator reports `mfu ≈ 6`, and `metrics.mfu` RAISES above 1.0 — so a 100-epoch run wired that way
dies at step 3,014 with an exception about the FLOP count.

This module therefore passes `sink=None` and builds the `StepRow` itself from the returned
`StepOutcome`, scaling the hand-written FLOP count by the examples the step actually carried. Three
things follow, and all three are why this is the right seam rather than a workaround: the MFU becomes
*correct* rather than merely non-raising; `vram_peak_gb` (which §5.4 needs and `Trainer` never fills)
gets logged; and the non-finite-step event survives, because `Trainer._abort` would have written it
through the sink this file declines to give it. The defect itself is recorded as GAP-M5-005 rather
than papered over, since the next caller to pass `sink=` will meet it.

THE FLOP COUNT IS HAND-WRITTEN, TERM BY TERM, BECAUSE §2.2 ASKS FOR THAT
───────────────────────────────────────────────────────────────────────
`plan/P5-train/gates.md`: "MFU is checked against a hand-written FLOP count, not against a library's
estimate", and the reason is that a profiler's estimate is a second implementation which can be wrong
in the same direction as the first. `flops_per_example` names six terms and each is arithmetic
anybody can check against `ScmdConfig`; `tests/unit/test_train_run.py` recomputes the total a second
way, from parameter counts and sequence lengths, and the two must agree.

One term is worth reading twice. §5.1 folds premises into the batch — `(B, K, Lp) -> (B·K, Lp)` —
so the encoder's self-attention is quadratic in `Lp` **per slot**, not in `Lt + K·Lp`. That is
`4·d·(Lt² + K·Lp²) = 3.5 GFLOP` against the `4·d·(Lt + K·Lp)² = 226 GFLOP` the naive reading gives:
a 65× difference on the term, and 2.1× on the whole forward pass. Permutation invariance is not
merely free here — it is what makes the geometry affordable at all.

`Lp = 80` COSTS 2.5× AND THE CONFIG COMMENTS CARRY THE ARITHMETIC
────────────────────────────────────────────────────────────────
§5.4's throughput table was measured at `Lp = 32`, an encoder of 2,176 tokens per example; the
shipped geometry is `Lt + K·Lp = 5,248`. P4 re-measured the pilot at 341.9 ms per micro-batch of 32
and a peak of **21.95 GB of 24**, which is 8.5% headroom on a card with a known lazy consumer — so
`configs/pilot40m.toml` moves the split to §8.1's 16×4 and shows its working. Nothing in that changes
a step count, because every step count is a function of the EFFECTIVE batch alone.

`[perf]` IS TWO KERNEL CHOICES, BOTH OFF, AND BOTH MATCHED ACROSS THE ARMS
─────────────────────────────────────────────────────────────────────────
`perf.compile_model` (O-1) and `perf.flex_cross_attention` (O-14) are the GPU knowledge base's
adopted stack — 1.494x pilot / 1.355x main measured together on node1, plus 1.66 GB of peak VRAM
back. They ship **off**, because every throughput and peak-VRAM pin in `config/gates.toml` was
taken with them off and `[S9.thresholds].impl_default_off_until_measured` says the commit that
flips a default is the commit that carries node1's measurement of the PORTED path — not of the
monkeypatch it was ported from.

Two refusals come with them. Flex without compile is refused (`check`), because FlexAttention is
reached through Inductor and the uncompiled fall-back materialises the full score matrix, which is
the cost the row exists to delete. And `max-autotune` is not reachable from a config at all:
`scmd.model.scmd.COMPILE_MODES` excludes it, so 2% cannot be bought with a compile-time
kernel-benchmarking step that makes bitwise resume a function of machine timing.

Both are in `MATCHED_FIELDS`. The register rates their arm-symmetry exposure as low and one could
argue they need not be — the reasoning for matching them anyway is written at the tuple.

WHAT `run_id` HAS TO CARRY, AND WHY IT IS MINTED HERE
────────────────────────────────────────────────────
`<tier>-<arm>-<stamp>-<git8>-<cfg8>`. Both hashes are in the name because two runs differing only in
a hyperparameter must be distinguishable in `ls`, in `git tag` and in a directory listing at hour 40
— and because the systemd unit writes it to a file that `ExecStopPost=finalize` reads back, so the
terminal status lands on the run that actually died rather than on the newest one.

`--branch-from`: ONE TRUNK, MANY COOLDOWNS, EACH A RUN OF ITS OWN
────────────────────────────────────────────────────────────────
V6 generation 1's A7 arm trains a WSD trunk that HOLDS its peak LR, and reads it through cooldown
branches: at trunk step `s`, a NEW run id continues the trunk's checkpoint under a schedule whose
decay starts exactly at `s` (`scmd.train.loop.cooldown_recipe(s, D)`: `schedule_total_steps = s + D`,
`decay_frac = D / (s + D)`, `schedule_shape = "wsd"`). `Trainer.branch` admits a config that differs
from the trunk's ONLY in the schedule's tail (`ckpt.BRANCH_ALLOWED`) and only if it reproduces the
trunk's `lr(k)` for every `k <= s` — so a branch at `s` run to `s + D` is bitwise a straight run of
the branch config from 0, and a cosine trunk is refused past its warmup by design. The branch's
checkpoints carry a `lineage` naming the parent run, step, `.pt` sha and config hash.

A branch needs a COMMITTED config (`configs/<trunk>-cd<D>.toml`, `include = "<trunk>.toml"` plus the
recipe's `[optim]` keys — `--set` cannot create `optim.schedule_shape` where the trunk's TOML does
not declare it), a NEW `--run-id` (the store refuses reopening the trunk's id under a changed
`config_hash`, and `--branch-from` refuses the parent's id outright), and an ABSOLUTE stop:
`--steps` is relative to the resumed step and over-shoots under a restart-with-same-argv wrapper
(GAP-RUNS-022), so `--stop-at-step N` caps at optimizer step `N` whoever launched it. The queue argv,
idempotent under `tools/run_until.py` / the overnight queue because `Runner.branch_from` resumes the
branch's OWN newest checkpoint once one exists and only otherwise reads the trunk's:

    python -m scmd.train.run --config configs/<trunk>-cd<D>.toml --run-id <trunk>-cd<s> \
        --branch-from <data_root>/runs/<trunk>/ckpt/step_000SSSSS --stop-at-step <s+D> --resume

The trunk stem must survive the trunk's own pruning (`ckpt.keep_epochs`, or `ckpt.keep_all = true`
with `retain = 0` — V6's step-keyed keep-everything switch, the only spelling `retain = 0` accepts).
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import os
import socket
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final, Mapping, Sequence

from scmd.common import config as config_mod
from scmd.common import schemas
from scmd.common.ids import git_dirty, git_sha, run_id as make_run_id, sha256_file, sha256_obj
from scmd.common.ids import tokenizer_id as tokenizer_id_of
from scmd.common.paths import HostConfig, load_host_config, repo_root
from scmd.train.compile_watch import CompileWatch, drain_into
from scmd.train import daemon as daemon_mod
from scmd.train import metrics as metrics_mod

from scmd.train.curriculum import CURRICULUM_KEYS, CurriculumError, CurriculumSpec

#: The arms §9 compares. Anything else is a typo, and a typo here reaches the `comparison` table.
from scmd.train.evalspec import EVAL_KEYS, EvalSpec

ARMS: Final[tuple[str, ...]] = ("scmd", "ar")

#: Every table a config may declare, and every key inside it. `RunSpec.from_resolved` refuses a key
#: that is not here — an unrecognised key in a committed TOML has no override to typo, so nothing
#: else in the pipeline would ever look at it and its author would never learn that.
_SCHEMA: Final[dict[str, tuple[str, ...]]] = {
    "run": ("arm", "tier", "model_tier", "epochs", "device", "gate", "require_cuda"),
    "data": ("source", "shard", "tokenizer", "n_examples", "split"),
    "optim": ("micro_batch", "accum_steps", "peak_lr", "floor_lr", "warmup_steps", "clip_norm",
              "weight_decay", "ema_decay"),
    "objective": ("p_tac", "ptr_aux_weight"),
    "precision": ("autocast",),
    "perf": ("compile_model", "flex_cross_attention"),
    "hardware": ("gpu_name", "peak_tflops"),
    "ckpt": ("every_steps", "retain", "pin_first"),
    "supervise": ("heartbeat_s", "intruder_poll_s", "trainer_cpus", "loader_cpus",
                  "loader_workers"),
}
#: Keys a config MAY declare and usually does not. They exist so a search tier can reach a knob the
#: two run configs must not move, and the mechanism is the whole point:
#:
#:   `config_hash` is `sha256_obj` of the RESOLVED config, so a key ABSENT from a config leaves that
#:   config's hash bit-identical. Declaring these in `configs/micro.toml` alone therefore reaches
#:   five axes without touching `pilot40m`/`ar40m`/`main150m`/`base`/`smoke` — whose hashes are the
#:   finished R4 arms' provenance, are recorded in `tests/fixtures/r4_prereg.json`, are in
#:   `IMMUTABLE_PROVENANCE`, and would break `--resume` on those runs if they moved.
#:
#: The loosening is ONE-DIRECTIONAL. An unknown key is still refused, for the reason `_require_exact`
#: gives; only a MISSING optional key is tolerated, and its default is today's shipped behaviour, so
#: a config that declares none of them resolves exactly as before. Every default here is inert by
#: construction and `tests/unit/test_train_optional_schema.py` is what says so.
_OPTIONAL: Final[dict[str, tuple[str, ...]]] = {
    "optim": ("beta1", "beta2", "eps", "schedule_total_steps", "dropout_dec",
              # P17's schedule and optimiser arms (see `scmd.train.loop.TrainConfig`).
              "schedule_shape", "decay_frac", "decay_shape", "cooldown_beta2", "optimizer",
              "muon_momentum", "sam_rho", "sam_adaptive", "lr_spread", "lr_spread_ratio",
              "lr_spread_block"),
    "data": ("k_choices",
             # K-bucketed batching (ported by hand from 13dfd81's bucketing half). Inert at its
             # default, so every config in the tree resolves and hashes as before.
             "k_bucket",
             # corpus v5e geometry (review 2026-10-05 §5): pad the target, proof and slot axes
             # to the batch's own power-of-two bucket under the model's caps. Inert by default.
             "len_bucket",
             # corpus v5e: the view a run is pinned to (constitution row 7(iv), CF-34's run half).
             # "" for every pre-v5e config, whose hash does not move.
             "view_id",
             # WPM-069 (WP-O): the sha256 of the view's splits.json the run is pinned to; "" (absent) for
             # every config before it, whose hash does not move. `scmd.train.v5e.identity` checks it.
             "splits_sha256",
             # code-tree training (`data.source = "tree"`, `scmd.train.tree`): the scmd-tree/1
             # sidecar beside the view, relative to `data_root` or absolute. "" for every other run.
             "tree_sidecar",
             # V6 (X-080, arm A1): the families (`scmd.train.curriculum.module_root_v1`) whose
             # train-universe rows the INDEX STREAM iterates. Absent/[] = every row, today's stream.
             "train_families",
             # V6 (X-088, arm A1b; ruling R12): `{n, seed}`, a seeded uniform subsample of the
             # train universe's rows the INDEX STREAM iterates. Absent/{} = every row.
             "train_subsample"),
    # P17: the pad / terminator / context-adaptive weighting knobs. Every default is the shipped
    # `MdlmObjective` bit for bit (`tests/unit/test_objective_pad_eos.py`).
    "objective": ("pad_weight", "pad_norm", "eos_terminator", "t_weight", "cart_p", "cart_prefix",
                  # X-071: block-AR masking (`scmd.model.noise.block_ar`). `p_block = 0` never
                  # calls it, so the objective is bitwise today's (`tests/unit/test_flat_inert.py`).
                  "p_block", "block_len", "block_unit",
                  # code-tree training (D14): the frontier policy π a tree tier's state is drawn
                  # under and weighted by (`scmd.data.tree.types.POLICIES`). Read only by a tree
                  # tier; any other value on a flat tier is refused as a knob that does nothing.
                  "tree_policy",
                  # X-074: which positions the AR arm's `ArObjective` scores
                  # (`scmd.model.objective.AR_SCORINGS`). The AR arm's OWN knob — refused on the
                  # diffusion arm, where it does nothing. `all` is every AR run to date, bit for
                  # bit.
                  "ar_scoring"),
    # corpus v5e, `[S43f]`: epochs whose end-of-epoch checkpoint is never pruned. Absent = none.
    # V6 (WP-F, review F7): `keep_all` keeps every checkpoint, keyed by step. Absent = false.
    "ckpt": ("keep_epochs", "keep_all"),
    # code-tree training (X-065..): feed the run seed into `ScmdConfig.init_seed`. The [S43f]
    # post-mortem (`pm/v5e-postmortem`, §2.3) found that seeds 1 and 2 of every arm started from
    # IDENTICAL weights, because `init_seed = 0` was never fed by the run seed — so a two-seed
    # campaign sampled data order and noise only. Absent = False = today's behaviour, bit for bit.
    "run": ("init_seed_from_run",),
}

#: Defaults for `_OPTIONAL`, and each one is the value the code already hardcoded.
#: `beta1`/`beta2`/`eps` were literals in `scmd/train/loop.py:274-275`, absent from `_SCHEMA`, and so
#: unreachable from TOML *and* from `--set` — which is why beta2 = 0.95, the row
#: `A-provenance.tex` grades INCONSISTENT (it implies warmup ~40 under `ma2021warmup`'s own
#: `2/(1-beta2)`, against a shipped 2,000), was not merely unswept but unsweepable.
#: `schedule_total_steps = 0` means "use `spec.total_steps`", i.e. the full `epochs x steps_per_epoch`
#: schedule. That is GAP-RUNS-019's repair: `--steps` caps how many steps RUN and must keep doing
#: exactly that, because `make s16-smoke` passes `--steps 60280` and redefining the flag would
#: silently redefine S16.
_OPTIONAL_DEFAULTS: Final[dict[str, Any]] = {
    "beta1": 0.9, "beta2": 0.95, "eps": 1e-8, "schedule_total_steps": 0,
    "dropout_dec": 0.0, "k_choices": "", "k_bucket": False, "len_bucket": False, "view_id": "", "splits_sha256": "", "keep_epochs": (),
    "train_families": (), "train_subsample": {},
    "keep_all": False,
    "pad_weight": 1.0, "pad_norm": "base", "eos_terminator": False, "t_weight": "inv_t",
    "cart_p": 0.0, "cart_prefix": True, "p_block": 0.0, "block_len": 32, "block_unit": "fixed",
    "schedule_shape": "cosine", "decay_frac": 0.0, "decay_shape": "linear", "cooldown_beta2": 0.0,
    "optimizer": "adamw", "muon_momentum": 0.95, "sam_rho": 0.0, "sam_adaptive": False,
    "lr_spread": "none", "lr_spread_ratio": 1.0, "lr_spread_block": 0,
    "init_seed_from_run": False,
    "tree_sidecar": "", "tree_policy": "frontier", "ar_scoring": "all",
}

#: P17's `[optim]` arm keys, in the order `RunSpec` and `TrainConfig` carry them.
OPTIM_ARM_KNOBS: Final[tuple[str, ...]] = ("schedule_shape", "decay_frac", "decay_shape",
                                           "cooldown_beta2", "optimizer", "muon_momentum",
                                           "sam_rho", "sam_adaptive", "lr_spread",
                                           "lr_spread_ratio", "lr_spread_block")

#: The P17 objective knobs, in the order `RunSpec`, `MATCHED_FIELDS` and `TrainConfig` read them.
OBJECTIVE_KNOBS: Final[tuple[str, ...]] = _OPTIONAL["objective"]

#: Tables a config may declare and `base.toml` deliberately does NOT.
#:
#: WHY A WHOLE OPTIONAL TABLE AND NOT A ROW IN `_SCHEMA`. `config_hash` is `sha256_obj` of the
#: RESOLVED config, so adding `[eval]` to `configs/base.toml` would move EVERY config's hash —
#: including `pilot40m`/`ar40m`, whose hashes are the finished R4 arms' provenance, sit in
#: `IMMUTABLE_PROVENANCE`, and are recorded in `tests/fixtures/r4_prereg.json`. That has already
#: happened once: `run.require_cuda`, added to `base.toml` by F-17, moved every hash and is why
#: `test_the_finished_arms_hash_exactly_as_their_pre_registration_records` is an xfail today
#: (GAP-RUNS-020). An ABSENT table leaves the resolved config byte-identical, so a run that does not
#: ask for an in-loop eval hashes exactly as it did before this mechanism existed.
#:
#: The loosening is one-directional, as `_OPTIONAL`'s is: an unknown table is still refused, and an
#: unknown KEY inside a declared optional table is still refused. Only absence is tolerated, and
#: absence means the documented default — which for `[eval]` is `enabled = false`.
#:
#: `[curriculum]` (V6, `scmd.train.curriculum`) is the second: absent, the run's stream is
#: `IndexStream` bit for bit; declared, it is `PhasedIndexStream` over the table's phases.
_OPTIONAL_TABLES: Final[dict[str, tuple[str, ...]]] = {"eval": EVAL_KEYS,
                                                       "curriculum": CURRICULUM_KEYS}

_TOP_LEVEL: Final[tuple[str, ...]] = ("schema_version", "seed")

SOURCES: Final[tuple[str, ...]] = ("synthetic", "shards", "tree")
AUTOCASTS: Final[tuple[str, ...]] = ("bf16", "fp32")

#: GAP-RUNS-016's in-loop guard: how many logged real-shard steps must ALL read
#: `ptr_frac_gold == 0` before `Runner._ptr_guard` refuses. 50 steps is 3,200 examples at either
#: tier's effective batch of 64 — the pilot logged zero such steps in 265,297, so a false stop is
#: not a realistic event, and a true stop costs ~1 minute of GPU instead of 3.96 days.
PTR_GUARD_STEPS: Final[int] = 50

#: The fields that must be EQUAL between §9's two arms. `run.arm` and `run.tier` are the permitted
#: difference; everything else being equal is what "matched" means, and `xue2025anyorder` is the
#: warning that the AR/MDM comparisons in the literature are architecturally confounded.
#: `perf.compile_model` and `perf.flex_cross_attention` ARE matched fields, and the reasoning is
#: worth keeping because the easy answer is the other one. Neither changes a parameter, a shape, the
#: data, the sampling or the optimiser, and the cross-attention FlexAttention path is structurally
#: identical in the two arms (cross-attention is never causal in either — `DecoderLayer`). So the
#: register rates their arm-symmetry exposure as low, and one could argue they need not be matched.
#: They are matched anyway for two reasons. First, fusion changes reduction order, so a compiled arm
#: and an eager arm differ numerically — small, but R4 plans ONE RUN PER ARM against a noise floor
#: nobody has measured, and `lee2024fp8` counted 18 of 188 bf16 runs diverging. An unforced
#: numerical difference between the arms is one more thing a 2-point result would have to survive
#: being asked about. Second, matching them costs exactly nothing: `configs/ar40m.toml` includes
#: `pilot40m.toml`, so both arms already inherit whatever `[perf]` says, and putting the keys here
#: turns "they happen to agree" into "they are checked to agree".
MATCHED_FIELDS: Final[tuple[str, ...]] = (
    "seed", "model_tier", "epochs", "source", "shard", "tokenizer", "n_examples", "split",
    "micro_batch",
    "accum_steps", "peak_lr", "floor_lr", "warmup_steps", "clip_norm", "weight_decay", "ema_decay",
    "autocast", "compile_model", "flex_cross_attention", "require_cuda",
    # S30: an objective knob is exactly the thing a matched pair must not differ in silently —
    # the ptraux probe is a different OBJECTIVE wearing the same architecture.
    "ptr_aux_weight",
    # P17: the same reasoning, and equal at their defaults, so every existing pair still diffs {}.
    "pad_weight", "pad_norm", "eos_terminator", "t_weight", "cart_p", "cart_prefix",
    # X-071: block-AR masking is an objective knob like the rest. Equal at its defaults.
    "p_block", "block_len", "block_unit",
    # K-bucketing: how a micro-batch is composed. Equal at its default.
    "k_bucket",
    # Length bucketing: the canvases a micro-batch is padded to. Equal at its default.
    "len_bucket",
    # corpus v5e: which view. Two runs pinned to different views did not see the same data.
    "view_id",
    # WPM-069: which held-out partition of it. Equal (absent) for every existing pair.
    "splits_sha256",
    # code-tree training: which sidecar, and which order policy. Equal at their defaults, so every
    # existing pair still diffs {}; X-068 (TreeAr) against X-067 reads `tree_policy` and the arm.
    "tree_sidecar", "tree_policy",
    # X-074: the AR arm's scoring rule. Equal at its default, so every existing pair still diffs {};
    # X-074 against the X-066 control reads it, BY RULING (2026-10-13, `configs/ar40m-v5e.toml`).
    "ar_scoring",
    # V6 `[curriculum]`: WHICH rows each step draws from. It changes the data, so two arms that
    # differ in it did not see the same corpus. Equal (disabled) for every existing pair.
    "curriculum_spec",
)


class RunError(RuntimeError):
    """Every refusal in this module. Raised before anything is allocated, wherever possible."""


class HeldoutEvalFailed(RunError):
    """The in-loop held-out eval failed in a run whose `[curriculum].advance` is "heldout".

    R22 (the maintainer, 2026-10-25), taking WP-M V09-01's option O2: there the eval is not a
    diagnostic but the INPUT to the run's data plan, so a read that raises — or that carries a
    non-finite row (V09-02, the same failure for this purpose) — ends the run. The rule it replaces
    dropped the evaluator, every remaining boundary fell on its cap with nothing a reader sees, and
    a resume rebuilt the evaluator mid-run: a mixed arm. A `RunError`, so `main()` prints the
    sentence and exits 2 rather than burying it under a traceback.
    """


# ══ the hand-written FLOP count ══════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class FlopCount:
    """Forward FLOPs for ONE example, term by term, plus the backward multiple.

    Six named terms rather than one number, because `[S12].mfu_le_one` is a check on this arithmetic
    and a check on a single opaque total tells whoever fails it nothing about which half is wrong.
    Every matmul is counted as `2·M·N·K` FLOPs; the backward pass is `2×` the forward, which is the
    standard accounting (one gradient-wrt-input matmul and one gradient-wrt-weight matmul per
    forward matmul) and is a PARAMETER here so a report can state which convention it used.

    **Rematerialisation is excluded by definition** (`chowdhery2022palm` §5, quoted in
    `metrics.mfu`). If activation checkpointing is ever switched on, its recompute must not enter
    this count, or the number stops being comparable with §2.2's table and with PaLM's own 46.2%.
    """

    #: `2 · 12d² · (Lt + K·Lp) · n_enc` — qkv+out (8d²/pos) and the MLP (16d²/pos), i.e. twice the
    #: 12d² parameters per encoder layer that `ScmdConfig.expected_params` counts.
    enc_proj: float
    #: `4·d·(Lt² + K·Lp²)·n_enc`. THE TERM TO READ TWICE: §5.1 runs the encoder on each slot alone,
    #: so this is quadratic in `Lp` per slot, not in `Lt + K·Lp`.
    enc_attn: float
    #: `2·(14d²·Ly + 2d²·(Lt + K·Lp))·n_dec` — self qkvo (4d²) + cross q,o (2d²) + MLP (8d²) at the
    #: `Ly` decoder positions, and cross k,v (2d²) at every memory position.
    dec_proj: float
    #: `4·Ly²·d·n_dec`. Counted DENSE for both arms: a causal kernel may do half of it, but the term
    #: is 0.8% of the forward pass and one accounting rule for two arms beats two rules for one.
    dec_self_attn: float
    #: `4·Ly·(Lt + K·Lp)·d·n_dec` — every proof position attends to every premise token, which is
    #: §5.3's "the only route to the right slot is through the type", priced.
    dec_cross_attn: float
    #: Tied vocab logits `2·d·V_out·Ly`, `PointerHead`'s three `d×d` (`ptr_q`/`ptr_in` at `Ly`,
    #: `ptr_k` at `K`) and the bilinear `2·Ly·K·d`. `V_out = V_tok + n_core` (corpus v5e): a D7
    #: core arm's core constants are rows of the tied table, scored at every position like any
    #: token, and `vocab_size` alone undercounted that arm by `2·d·n_core·Ly`. Equal to
    #: `vocab_size` for every pre-v5e tier. (Late anchoring's one-hot `bmm`, ~1.3 GFLOP forward
    #: per pilot example by the model note, is a gather written as a matmul and is not counted.)
    out_head: float
    backward_multiple: float = 2.0

    @property
    def forward(self) -> float:
        return (self.enc_proj + self.enc_attn + self.dec_proj + self.dec_self_attn
                + self.dec_cross_attn + self.out_head)

    @property
    def total(self) -> float:
        """Forward + backward, per example. The numerator §2.2's ratio is built from."""
        return self.forward * (1.0 + self.backward_multiple)

    def as_dict(self) -> dict[str, Any]:
        d = {k: float(v) for k, v in dataclasses.asdict(self).items()}
        d["forward"] = self.forward
        d["total"] = self.total
        return d


def flops_per_example(cfg: Any, *, backward_multiple: float = 2.0,
                      k: int | None = None) -> FlopCount:
    """`ScmdConfig` -> the six terms. Pure arithmetic; imports nothing and allocates nothing.

    `k` is the batch's premise axis: `k_max` unless the batch is K-bucketed, whose premise axis is
    its own bucket (`data.k_bucket`) — the encoder, the cross-attention and the pointer head all
    scale with it, so a K = 16 batch counted at K = 128 is a 5x overcount (`Runner.step_row`)."""
    d = int(cfg.d)
    dd = d * d
    lt, ly, lp = int(cfg.lt), int(cfg.ly), int(cfg.lp)
    if getattr(cfg, "tree", False):
        ly = int(cfg.tree_ln)               # the decoder runs over the node canvas, at its cap
    k = int(cfg.k_max) if k is None else int(k)
    mem = lt + k * lp
    n_enc, n_dec = int(cfg.n_enc), int(cfg.n_dec)
    v = int(cfg.vocab_size) + int(getattr(cfg, "n_core", 0))        # `heads.output_vocab`: V_out
    fc = FlopCount(
        enc_proj=2.0 * 12 * dd * mem * n_enc,
        enc_attn=4.0 * d * (lt * lt + k * lp * lp) * n_enc,
        dec_proj=2.0 * (14 * dd * ly + 2 * dd * mem) * n_dec,
        dec_self_attn=4.0 * ly * ly * d * n_dec,
        dec_cross_attn=4.0 * ly * mem * d * n_dec,
        out_head=2.0 * d * v * ly + 2.0 * dd * (2 * ly + k) + 2.0 * ly * k * d,
        backward_multiple=float(backward_multiple),
    )
    return _with_slot_graph(_with_tree_head(fc, cfg, ly), cfg, k)


def _with_slot_graph(fc: FlopCount, cfg: Any, k: int) -> FlopCount:
    """V-C3a's block (`ScmdConfig.slot_graph`) at `k` slots: Q, K, V and out, `4 · 2·k·d·64`, into
    `enc_proj`; `QKᵀ` and `attn·V`, `2 · 2·k²·64`, into `enc_attn`. The edge-type bias, the target key
    bias and the softmax are elementwise and not counted (PaLM's convention, `chowdhery2022palm`), and
    neither is the mention graph's boolean reduction. Identical in the arm and its graph-blind twin.
    Under 0.1% of a pilot example's forward FLOPs. A config without the knob is returned UNTOUCHED,
    so every other FLOP figure is bit for bit what it was."""
    if getattr(cfg, "slot_graph", "none") == "none":
        return fc
    d, k, a = int(cfg.d), int(k), _MGRAPH_D_ATTN
    return dataclasses.replace(fc, enc_proj=fc.enc_proj + 2.0 * k * d * a * 4,
                               enc_attn=fc.enc_attn + 4.0 * k * k * a)


#: `scmd.model.slot_graph.D_ATTN`, restated so the FLOP count stays pure arithmetic with no torch
#: import (`flops_per_example`'s rule); `test_model_slot_graph_wiring.py` prices the term with the
#: model's own constant, so the two cannot drift apart.
_MGRAPH_D_ATTN: Final[int] = 64


def _with_tree_head(fc: FlopCount, cfg: Any, ln: int) -> FlopCount:
    """The tree decoder's one extra matmul: the constructor logits `F.linear(x, tree_cons.weight)`,
    `2·d·n_cons·Ln` (`Scmd.decode_tree`). Everything else a tree step does is the flat decoder's
    arithmetic over `Ln` canvas positions instead of `Ly` proof positions — the caller passes the
    canvas length as `ly`. NOT counted, and stated as an ESTIMATE's limits: the struct PE (four
    embedding gathers and a 16-level path sum, `O(Ln·d)` adds, no matmul), the ancestor bias
    (`tree_structure`'s `O(Ln²)` boolean ops and one gather per layer) and the legality mask
    (`legal_mask` over the scored rows) — gathers and elementwise ops, which PaLM's convention
    (`chowdhery2022palm`) does not count either. A flat config is returned UNTOUCHED, so every
    flat FLOP figure is bit for bit what it was."""
    if not getattr(cfg, "tree", False):
        return fc
    return dataclasses.replace(fc, out_head=fc.out_head + 2.0 * int(cfg.d) * int(cfg.n_cons) * ln)


def real_flops_per_example(cfg: Any, *, t: int, s1: int, s2: int, k: int, ly: int,
                           backward_multiple: float = 2.0) -> FlopCount:
    """`flops_per_example` at ONE example's real encoder lengths: `t` target tokens, `s1 = Σ` and
    `s2 = Σ²` of its slots' token counts, `k` real slots; the decoder at its `ly` canvas (every
    canvas position is computed — the `<pad>` tail is part of the objective).

    Why not the caps or the bucket canvas: the encoder's padded keys are masked, flex skips masked
    blocks, and a packed slot row (`slot_pack`, up to 256) is mostly padding, so a dense count over
    any padded length exceeds the work done — `s43f-top100-s2` read mfu 1.008 on node1's 4090 at
    its canvas. Counted at real tokens this is PaLM's own convention (`chowdhery2022palm`: FLOPs
    per token actually processed) and a LOWER bound on the kernel's work, so it can under-read and
    cannot over-read. `flops_per_example(cfg, k=k)` with `lt = t`, `K·Lp = s1` and `K·Lp² = s2`
    is this exactly."""
    d = int(cfg.d)
    dd = d * d
    mem = int(t) + int(s1)
    n_enc, n_dec = int(cfg.n_enc), int(cfg.n_dec)
    v = int(cfg.vocab_size) + int(getattr(cfg, "n_core", 0))
    ly, k = int(ly), int(k)
    fc = FlopCount(
        enc_proj=2.0 * 12 * dd * mem * n_enc,
        enc_attn=4.0 * d * (int(t) * int(t) + int(s2)) * n_enc,
        dec_proj=2.0 * (14 * dd * ly + 2 * dd * mem) * n_dec,
        dec_self_attn=4.0 * ly * ly * d * n_dec,
        dec_cross_attn=4.0 * ly * mem * d * n_dec,
        out_head=2.0 * d * v * ly + 2.0 * dd * (2 * ly + k) + 2.0 * ly * k * d,
        backward_multiple=float(backward_multiple),
    )
    # A tree batch reports its node-canvas length as `ly` (`TreeSource.drain_canvases`).
    return _with_slot_graph(_with_tree_head(fc, cfg, ly), cfg, k)


# ══ the resolved run ═════════════════════════════════════════════════════════════════════════════
def _require_exact(where: str, got: Mapping[str, Any], allowed: Sequence[str], *,
                   required: Sequence[str] | None = None) -> None:
    """Refuse an unknown key always; refuse a missing key unless it is optional.

    `required` defaults to `allowed`, which is the original behaviour — exact equality. Passing a
    narrower `required` admits `_OPTIONAL`'s keys without admitting typos: the `unknown` check still
    reads `allowed`, so the only thing that changed is that a config may omit an optional key and
    take its documented default.
    """
    req = allowed if required is None else required
    unknown = sorted(set(got) - set(allowed))
    if unknown:
        raise RunError(
            f"config table [{where}] has key(s) {unknown} that nothing reads (known: "
            f"{sorted(allowed)}). Refusing rather than ignoring: an override typo is caught by "
            "`apply_overrides`, but a key misspelled in the TOML itself has no override to catch "
            "and would silently do nothing for the whole run.")
    missing = sorted(set(req) - set(got))
    if missing:
        raise RunError(f"config table [{where}] is missing {missing}; `configs/base.toml` declares "
                       "every field and a tier file overrides — it does not subset.")


@dataclass(frozen=True)
class RunSpec:
    """One resolved run. Frozen, hashable through `resolved`, and the source of every derived count.

    `resolved` is kept whole rather than reduced to these fields: it is what `config_hash` hashes
    and what a reproduction reads — so it must contain the comments' worth of settings even where
    this dataclass does not surface them. A checkpoint's `config_resolved` is NOT this mapping: it is
    the loop's own `TrainConfig.resolved()` (`train_config`), hashed separately.
    """

    seed: int
    arm: str
    tier: str
    model_tier: str
    epochs: int
    device: str
    gate: bool
    source: str
    shard: str
    tokenizer: str
    n_examples: int
    #: Which splits to hold out, as a comma-separated list of `schemas.SPLITS` names, or `""` for
    #: "train on the whole shard". `[S17]` scores ONE checkpoint on `file`, `temporal` AND
    #: `novel_premises`, so a row is trainable only when it is train-side in every named split —
    #: the three-way intersection, 168,807 of corpus_v2's 192,836 rows (12.46% held out, not the
    #: ~5% any single split suggests). In `MATCHED_FIELDS` because a `--set` on one arm would
    #: otherwise train the two arms on different populations with nothing to notice it.
    split: str
    #: `run.require_cuda`. TO-PLAN §5's F-17, the defect the Xid-79 incident exposed: with the card
    #: gone, `device = "auto"` resolved to CPU SILENTLY, and the only thing that stopped the
    #: matched-AR arm from training R4's baseline on CPU and reporting it as the baseline was the
    #: unrelated `perf.flex_cross_attention` guard refusing a non-CUDA device for a *performance*
    #: reason. A device precondition belongs before the fallback, not downstream of a perf flag —
    #: so the two multi-day configs declare it, and `resolve_device` refuses rather than resolves.
    require_cuda: bool
    micro_batch: int
    accum_steps: int
    peak_lr: float
    floor_lr: float
    warmup_steps: int
    clip_norm: float
    weight_decay: float
    ema_decay: float
    p_tac: float
    ptr_aux_weight: float
    autocast: str
    compile_model: bool
    flex_cross_attention: bool
    gpu_name: str
    peak_tflops: float
    ckpt_every_steps: int
    ckpt_retain: int
    #: how many of the run's EARLIEST checkpoints are exempt from pruning. `retain` is a sliding
    #: window over the newest, so on a 100-epoch run it keeps 85–100 and the early ones are gone by
    #: about epoch 20 — and §9's AR baseline is scored at its BEST epoch, which
    #: `muennighoff2023scaling` puts near epoch 4 under repetition and which is not known until long
    #: after it has been passed. A window that cannot see backwards cannot keep a checkpoint chosen
    #: in hindsight. Pinning the first 16 outright costs 15.0 GB at the pilot tier against 48 TB
    #: free, which is cheaper than being clever about which epoch to save.
    ckpt_pin_first: int
    heartbeat_s: float
    intruder_poll_s: float
    trainer_cpus: str
    loader_cpus: str
    loader_workers: int
    # ── `_OPTIONAL` — defaulted, so they sit after every required field ──────────────────────────
    #: Each default is the literal the code already carried, so a config declaring none of them
    #: resolves and hashes exactly as before. `beta1`/`beta2`/`eps` were hardcoded at
    #: `scmd/train/loop.py:274-275` and absent from `_SCHEMA`, which is why `beta2 = 0.95` — the row
    #: `A-provenance.tex` grades INCONSISTENT with `warmup_steps` by 50x — was unsweepable.
    beta1: float = 0.9
    beta2: float = 0.95
    eps: float = 1e-8
    #: GAP-RUNS-019's repair. 0 means "anneal over `total_steps`", the full `epochs x
    #: steps_per_epoch` schedule — today's behaviour, and why every existing config is inert. A
    #: positive value is what a SWEEP sets, so an arm capped at N optimizer steps also ANNEALS over
    #: N and is scored at its own floor instead of at 99.98% of its peak. Deliberately NOT wired to
    #: `--steps`: that flag caps how many steps RUN, `make s16-smoke` passes `--steps 60280`, and
    #: joining the two would silently redefine S16.
    schedule_total_steps: int = 0
    #: `_OPTIONAL`, in `[run]`. When true, `ScmdConfig.init_seed = seed`, so two seeds of one arm
    #: differ in their initial weights as well as in data order. False keeps `init_seed = 0`.
    init_seed_from_run: bool = False
    #: `_OPTIONAL`, in `[optim]` beside `weight_decay` because it is regularisation and there is
    #: no `[model]` table in `_SCHEMA`. Residual dropout in each DECODER layer. Specified at 0.1 by
    #: §8.1 and never implemented — there was no `nn.Dropout` anywhere in `scmd/` until 2026-08-09,
    #: while `A-provenance.tex` recorded 0.1 as shipped. 0.0 keeps every committed figure exact.
    dropout_dec: float = 0.0
    #: `_OPTIONAL`, in `[data]`. The TRAINING arity distribution as a comma-separated subset of
    #: `K_CHOICES` ("8,16"), or "" for §7.1's `U{8,16,32,64}` — today's behaviour, so every config in
    #: the tree resolves and hashes as before. Applied to the training source ONLY: the in-loop
    #: held-out view and every evaluation tool keep the headline distribution, so an arm trained on
    #: few slots is scored on the same slates as its control unless an eval asks for fixed K.
    k_choices: str = ""
    #: `_OPTIONAL`, in `[data]` (ported by hand from 13dfd81's bucketing half). Pad each
    #: micro-batch's premise axis to its largest `K` rather than to `k_max`, with the epoch's
    #: permutation reordered into single-K micro-batches (`scmd.train.loop.IndexStream`). Same
    #: examples, same `K` draws, same loss function — the pointer columns it drops are `-inf` — and a
    #: different batch composition, so it is a `MATCHED_FIELDS` member and folds into the stream's
    #: digest. The corpus v5e pilot buckets over `K in {16, 32, 64, 128}` (`scmd.train.v5e`).
    k_bucket: bool = False
    #: `_OPTIONAL`, in `[data]` — corpus v5e geometry. Pad each micro-batch's target, proof and
    #: premise axes to the batch's own power-of-two bucket (target >= 32, proof >= 16 with room for
    #: `<eos>`, slots >= 16), capped at the model's `Lt`/`Ly`/`Lp`, instead of to the caps. Same
    #: examples, same loss on the real positions; fewer `<pad>` positions scored and computed. A
    #: `MATCHED_FIELDS` member. `scmd.train.v5e.V5eSource.collate` implements it.
    len_bucket: bool = False
    #: `_OPTIONAL`, in `[data]` — corpus v5e. The `view_id` of the `scmd-view/2` shard this run
    #: trains on, which must equal the shard manifest's (`scmd.train.v5e.check_view_id`; constitution
    #: row 7(iv), CF-34's run half). A v5e view refuses a run that names none; "" for every pre-v5e
    #: config. A v5d view is compared when a config names one.
    view_id: str = ""
    #: `_OPTIONAL`, in `[data]` — WPM-069 (WP-O). The sha256 of the view's `splits.json` this run is
    #: pinned to: a moved partition is refused at launch (`scmd.train.v5e.identity`), and a gate run on
    #: the v6 slices must name one. "" for every config before it.
    splits_sha256: str = ""
    #: `_OPTIONAL`, in `[ckpt]` — corpus v5e, `[S43f]`'s checkpoint policy. Epochs whose
    #: end-of-epoch checkpoint `prune` never deletes, on top of `retain` (the newest) and `pin_first`
    #: (the earliest). `[S43f]` reads epochs 16, 50 and 100: 100 is the last and `retain` keeps it,
    #: 16 is inside `pin_first = 16`, and 50 is kept by nothing else — which is why this exists.
    #: Named by EPOCH and resolved to steps against the realised `steps_per_epoch`, as
    #: `ckpt.every_steps = 0` is; refused unless every named epoch's end IS a checkpoint step.
    ckpt_keep_epochs: tuple[int, ...] = ()
    #: `_OPTIONAL`, in `[ckpt]` — V6 (review F7, r4 change #14). Keep EVERY checkpoint, keyed by
    #: step: the v6 arms are read at a 1x endpoint (a branch's epoch E1 — 30 on v6b, R19) and at 3x, and
    #: `keep_epochs` cannot name that — "epoch" is ill-defined under `[curriculum]`, and `"all"` is a
    #: parse error on a tuple of ints. Mutually implied with `retain = 0`: `keep_all` needs `retain = 0`,
    #: `pin_first = 0` and no `keep_epochs` (every one of them is a second policy wearing the first's
    #: clothes), and `retain = 0` without `keep_all` is refused, so keeping everything is always a
    #: declared intent and never the accident of an empty slice (`ckpt.prune`).
    ckpt_keep_all: bool = False
    #: `_OPTIONAL`, in `[objective]` — P17. See `scmd.model.objective.T_WEIGHTS` / `PAD_NORMS`.
    #: `pad_weight` multiplies the `<pad>` tail's loss; `pad_norm` says whether the denominator
    #: follows it; `eos_terminator` writes `<eos>` at each proof's end; `t_weight` is `inv_t`
    #: (§6), `flat`, or `cart` (`ye2025dream` Eq. 5, with `cart_p` and a virtual clean prefix).
    pad_weight: float = 1.0
    pad_norm: str = "base"
    eos_terminator: bool = False
    t_weight: str = "inv_t"
    cart_p: float = 0.0
    cart_prefix: bool = True
    #: `_OPTIONAL`, in `[objective]` — X-071. With probability `p_block` a row is masked
    #: block-autoregressively (`scmd.model.noise.block_ar`): `block_len`-token blocks, or tactic
    #: spans under `block_unit = "tactic"`. 0.0 is today's objective, and draws nothing.
    p_block: float = 0.0
    block_len: int = 32
    block_unit: str = "fixed"
    #: `_OPTIONAL`, in `[data]` — code-tree training. The `scmd-tree/1` sidecar a `data.source =
    #: "tree"` run reads beside its view (`scmd.train.tree.sidecar_dir`). "" for every other run.
    tree_sidecar: str = ""
    #: `_OPTIONAL`, in `[data]` — V6, X-080 (arm A1 as ONE knob on A0's view). The families, under
    #: `scmd.train.curriculum.module_root_v1` (`mathlib`, `flt`, `ns_euler`, `init`, `std`), whose
    #: train-universe rows the INDEX STREAM iterates. Nothing else moves: the source's universe,
    #: the distractor pool and its frequency table, the held-out slices and the in-loop eval design
    #: stay the full view's, so the assembly of a given `(epoch, row)` is bit-identical with and
    #: without the key. Step semantics, chosen to mirror `[curriculum]`:
    #:   * `data.n_examples` stays the VIEW's full trainable count (`v5e.identity` unchanged), so
    #:     `steps_per_epoch`, `epochs` and `total_steps` are A0's — budget units, not passes over
    #:     the kept rows — and A1 runs A0's steps under A0's `optim.schedule_total_steps` (REQUIRED
    #:     here, so the anneal length is declared, never inferred from an `epochs` whose meaning
    #:     changed);
    #:   * the STREAM's epoch is one pass over the kept rows, and its digest covers exactly them
    #:     (`IndexStream.universe`), so a resume under another filter is a `DataPositionDrift` as
    #:     well as a `ConfigDrift` (`TrainConfig.train_families`);
    #:   * `ckpt.keep_epochs` and `ckpt.every_steps = 0` are refused (they name "epoch" twice over),
    #:     and so is `[curriculum]` (two row filters, one of them silently second).
    #: NOT a `MATCHED_FIELDS` member: it is the arm's knob, as `run.tier` is the arm's name.
    train_families: tuple[str, ...] = ()
    #: `_OPTIONAL`, in `[data]` — V6 X-088 (arm A1b, maintainer ruling R12, 2026-10-20): `(n, seed)`
    #: of a seeded uniform subsample of the train universe's rows (`curriculum.subsample_rows`, keyed
    #: by const id), or `()` (off). EXACTLY `train_families`' plumbing and step semantics — only the
    #: INDEX STREAM is restricted; the distractor pool, the slices, the in-loop eval and `n_examples`
    #: stay the view's; the kept rows are digested into `TrainConfig.train_subsample`; and it is
    #: refused beside `train_families` or `[curriculum]` (two row filters, one silently second). A1b
    #: is A0's population at A1's row count, so A1 vs A1b reads composition and A1b vs A0 repetition.
    #: NOT a `MATCHED_FIELDS` member: the arm's knob.
    train_subsample: tuple[int, ...] = ()
    #: `_OPTIONAL`, in `[objective]` — code-tree training (D14). `frontier` (default), `extension`,
    #: or `preorder` (the TreeAr control, `run.arm = "ar"` only).
    tree_policy: str = "frontier"
    #: `_OPTIONAL`, in `[objective]` — X-074. `ArObjective`'s scored set: `all` (every `Ly`
    #: position, the `<pad>` tail included — every AR run to date) or `natural` (the proof and its
    #: `<eos>`, no `<pad>`; the maintainer's 2026-10-13 ruling). `run.arm = "ar"` only.
    ar_scoring: str = "all"
    #: `_OPTIONAL`, in `[optim]` — P17's schedule / optimiser arms. Inert at their defaults.
    schedule_shape: str = "cosine"
    decay_frac: float = 0.0
    decay_shape: str = "linear"
    cooldown_beta2: float = 0.0
    optimizer: str = "adamw"
    muon_momentum: float = 0.95
    sam_rho: float = 0.0
    sam_adaptive: bool = False
    lr_spread: str = "none"
    lr_spread_ratio: float = 1.0
    lr_spread_block: int = 0

    #: `_OPTIONAL_TABLES`. The in-loop held-out schedule. Absent `[eval]` -> `EvalSpec()` ->
    #: `enabled = False`, which is every config in the tree today and is why this lands inert.
    #:
    #: NOT a `MATCHED_FIELDS` entry, deliberately. §9's matched pair requires the two arms to be
    #: equal in everything that touches the MODEL, and an eval changes no weight: it runs under
    #: `no_grad`, draws its corruptions once at construction, and consumes no RNG during training —
    #: so `train.resume_bitwise` ([S11]) is identical with it on or off. What DOES have to match
    #: between two curves is the design, and `design_sha` is what says so, in the row itself.
    eval_spec: EvalSpec = field(default_factory=EvalSpec)
    #: `_OPTIONAL_TABLES`. V6's data phases (`scmd.train.curriculum`). Absent `[curriculum]` ->
    #: `CurriculumSpec()` -> `enabled = False`, which is every config in the tree today. IN
    #: `MATCHED_FIELDS`, unlike `eval_spec`: it decides which rows a step draws from.
    curriculum_spec: CurriculumSpec = field(default_factory=CurriculumSpec)

    resolved: Mapping[str, Any] = field(default_factory=dict, repr=False)

    # ── parsing ──────────────────────────────────────────────────────────────────────────────────
    @staticmethod
    def from_resolved(cfg: Mapping[str, Any]) -> RunSpec:
        unknown_top = sorted(set(cfg) - set(_TOP_LEVEL) - set(_SCHEMA) - set(_OPTIONAL_TABLES))
        if unknown_top:
            raise RunError(f"config has top-level key(s) {unknown_top} that nothing reads "
                           f"(known: {sorted((*_TOP_LEVEL, *_SCHEMA, *_OPTIONAL_TABLES))})")
        for table, keys in _SCHEMA.items():
            if table not in cfg:
                raise RunError(f"config has no [{table}] table; `configs/base.toml` declares it")
            _require_exact(table, cfg[table], (*keys, *_OPTIONAL.get(table, ())), required=keys)
        # An optional table may be absent entirely; if present, every key in it must be known.
        for table, keys in _OPTIONAL_TABLES.items():
            if table in cfg:
                _require_exact(table, cfg[table], keys, required=())
        r, dat, opt = cfg["run"], cfg["data"], cfg["optim"]
        spec = RunSpec(
            seed=int(cfg["seed"]), arm=str(r["arm"]), tier=str(r["tier"]),
            model_tier=str(r["model_tier"]), epochs=int(r["epochs"]), device=str(r["device"]),
            gate=bool(r["gate"]), require_cuda=bool(r["require_cuda"]),
            source=str(dat["source"]), shard=str(dat["shard"]),
            tokenizer=str(dat["tokenizer"]), n_examples=int(dat["n_examples"]),
            split=str(dat["split"]),
            micro_batch=int(opt["micro_batch"]), accum_steps=int(opt["accum_steps"]),
            peak_lr=float(opt["peak_lr"]), floor_lr=float(opt["floor_lr"]),
            warmup_steps=int(opt["warmup_steps"]), clip_norm=float(opt["clip_norm"]),
            weight_decay=float(opt["weight_decay"]), ema_decay=float(opt["ema_decay"]),
            beta1=float(opt.get("beta1", _OPTIONAL_DEFAULTS["beta1"])),
            beta2=float(opt.get("beta2", _OPTIONAL_DEFAULTS["beta2"])),
            eps=float(opt.get("eps", _OPTIONAL_DEFAULTS["eps"])),
            schedule_total_steps=int(
                opt.get("schedule_total_steps", _OPTIONAL_DEFAULTS["schedule_total_steps"])),
            dropout_dec=float(opt.get("dropout_dec", _OPTIONAL_DEFAULTS["dropout_dec"])),
            **{k: type(_OPTIONAL_DEFAULTS[k])(opt.get(k, _OPTIONAL_DEFAULTS[k]))
               for k in OPTIM_ARM_KNOBS},
            k_choices=str(dat.get("k_choices", _OPTIONAL_DEFAULTS["k_choices"])),
            k_bucket=bool(dat.get("k_bucket", _OPTIONAL_DEFAULTS["k_bucket"])),
            len_bucket=bool(dat.get("len_bucket", _OPTIONAL_DEFAULTS["len_bucket"])),
            view_id=str(dat.get("view_id", _OPTIONAL_DEFAULTS["view_id"])),
            splits_sha256=str(dat.get("splits_sha256", _OPTIONAL_DEFAULTS["splits_sha256"])),
            tree_sidecar=str(dat.get("tree_sidecar", _OPTIONAL_DEFAULTS["tree_sidecar"])),
            train_families=_train_families(dat.get("train_families",
                                                   _OPTIONAL_DEFAULTS["train_families"])),
            train_subsample=_train_subsample(dat.get("train_subsample",
                                                     _OPTIONAL_DEFAULTS["train_subsample"])),
            tree_policy=str(cfg["objective"].get("tree_policy", _OPTIONAL_DEFAULTS["tree_policy"])),
            ar_scoring=str(cfg["objective"].get("ar_scoring", _OPTIONAL_DEFAULTS["ar_scoring"])),
            eval_spec=EvalSpec.from_mapping(cfg.get("eval")),
            curriculum_spec=_curriculum_spec(cfg.get("curriculum")),
            p_tac=float(cfg["objective"]["p_tac"]),
            ptr_aux_weight=float(cfg["objective"]["ptr_aux_weight"]),
            pad_weight=float(cfg["objective"].get("pad_weight", _OPTIONAL_DEFAULTS["pad_weight"])),
            pad_norm=str(cfg["objective"].get("pad_norm", _OPTIONAL_DEFAULTS["pad_norm"])),
            eos_terminator=bool(cfg["objective"].get("eos_terminator",
                                                     _OPTIONAL_DEFAULTS["eos_terminator"])),
            t_weight=str(cfg["objective"].get("t_weight", _OPTIONAL_DEFAULTS["t_weight"])),
            cart_p=float(cfg["objective"].get("cart_p", _OPTIONAL_DEFAULTS["cart_p"])),
            cart_prefix=bool(cfg["objective"].get("cart_prefix",
                                                  _OPTIONAL_DEFAULTS["cart_prefix"])),
            p_block=float(cfg["objective"].get("p_block", _OPTIONAL_DEFAULTS["p_block"])),
            block_len=int(cfg["objective"].get("block_len", _OPTIONAL_DEFAULTS["block_len"])),
            block_unit=str(cfg["objective"].get("block_unit", _OPTIONAL_DEFAULTS["block_unit"])),
            autocast=str(cfg["precision"]["autocast"]),
            compile_model=bool(cfg["perf"]["compile_model"]),
            flex_cross_attention=bool(cfg["perf"]["flex_cross_attention"]),
            gpu_name=str(cfg["hardware"]["gpu_name"]),
            peak_tflops=float(cfg["hardware"]["peak_tflops"]),
            ckpt_every_steps=int(cfg["ckpt"]["every_steps"]), ckpt_retain=int(cfg["ckpt"]["retain"]),
            ckpt_pin_first=int(cfg["ckpt"]["pin_first"]),
            ckpt_keep_epochs=tuple(int(e) for e in cfg["ckpt"].get(
                "keep_epochs", _OPTIONAL_DEFAULTS["keep_epochs"])),
            ckpt_keep_all=bool(cfg["ckpt"].get("keep_all", _OPTIONAL_DEFAULTS["keep_all"])),
            heartbeat_s=float(cfg["supervise"]["heartbeat_s"]),
            intruder_poll_s=float(cfg["supervise"]["intruder_poll_s"]),
            trainer_cpus=str(cfg["supervise"]["trainer_cpus"]),
            loader_cpus=str(cfg["supervise"]["loader_cpus"]),
            loader_workers=int(cfg["supervise"]["loader_workers"]),
            init_seed_from_run=bool(r.get("init_seed_from_run",
                                          _OPTIONAL_DEFAULTS["init_seed_from_run"])),
            resolved=dict(cfg))
        spec.check()
        return spec

    @staticmethod
    def load(path: str | Path, overrides: Sequence[str] = ()) -> RunSpec:
        return RunSpec.from_resolved(config_mod.resolve(path, overrides))

    @property
    def split_names(self) -> tuple[str, ...]:
        """`data.split` parsed. Empty tuple means "train on the whole shard"."""
        return tuple(p.strip() for p in self.split.split(",") if p.strip())

    def check(self) -> None:
        if self.arm not in ARMS:
            raise RunError(f"run.arm {self.arm!r} must be one of {ARMS}; §9 has two arms and a "
                           "third name would reach the comparison table as a third experiment")
        if self.source not in SOURCES:
            raise RunError(f"data.source {self.source!r} must be one of {SOURCES}")
        if self.autocast not in AUTOCASTS:
            raise RunError(f"precision.autocast {self.autocast!r} must be one of {AUTOCASTS}")
        if self.micro_batch <= 0 or self.accum_steps <= 0 or self.n_examples <= 0:
            raise RunError("optim.micro_batch, optim.accum_steps and data.n_examples must all be "
                           "positive")
        if self.peak_tflops <= 0:
            raise RunError("hardware.peak_tflops must be positive: it is the MFU denominator")
        bad = [s for s in self.split_names if s not in schemas.SPLIT_NAMES_ALL]
        if bad:
            raise RunError(
                f"data.split names {bad}, which is not in {list(schemas.SPLIT_NAMES_ALL)}. A typo here is "
                "the worst possible failure mode: `split_indices` would find no row assigned to "
                "the misspelled split, the intersection would be EMPTY, and the run would train on "
                "nothing while reporting a valid-looking config. Refused at parse time instead.")
        if not 0.0 <= self.p_tac <= 1.0:
            raise RunError(f"objective.p_tac must be in [0, 1], got {self.p_tac}")
        if self.ptr_aux_weight < 0.0:
            raise RunError(f"objective.ptr_aux_weight must be >= 0, got {self.ptr_aux_weight}")
        self.check_objective_knobs()
        self.check_tree()
        self.check_optim_arm_knobs()
        if self.flex_cross_attention and not self.compile_model:
            raise RunError(
                "perf.flex_cross_attention = true needs perf.compile_model = true. FlexAttention "
                "is reached THROUGH Inductor: uncompiled, `flex_attention` falls back to an "
                "unfused implementation that materialises the full score matrix — torch warns "
                "about this itself — which is the exact 1.25x this row exists to buy, spent. "
                "`references/gpu/notes/optimizations.md` §4b measured the two together and says so: "
                "'adopt the two together, not separately … there is no measurement of flex without "
                "compile'. The unfused path is still correct and the unit tests exercise it "
                "directly; it is a training configuration this file will not start.")
        self.check_curriculum()
        self.check_train_families()
        self.check_train_subsample()
        self.check_keep_epochs()
        self.check_keep_all()
        if self.warmup_steps >= self.total_steps:
            raise RunError(
                f"optim.warmup_steps ({self.warmup_steps}) is not shorter than the run "
                f"({self.total_steps} steps), so the cosine never runs and the floor is never "
                "reached")
        if self.schedule_total_steps > self.total_steps:
            # `epochs` is re-derived by hand when `n_examples` is re-pinned to a view, and a stale
            # one stops the run before the schedule ends — mid-cooldown, or before the WSD decay
            # starts at all (v6a's `epochs = 73` against the encode view's 8,629 steps/epoch stops
            # at 629,917 of R19's 750,723-step trunk, whose decay begins at 698,949).
            raise RunError(
                f"optim.schedule_total_steps ({self.schedule_total_steps}) is longer than the run "
                f"({self.total_steps} steps = run.epochs {self.epochs} x {self.steps_per_epoch} "
                "steps/epoch), so the run stops before the schedule reaches its floor. Raise "
                "run.epochs to cover it")
        self.check_gate(self.gate)

    def check_curriculum(self) -> None:
        """V6 `[curriculum]`'s run-level refusals — the table's own are `CurriculumSpec`'s."""
        cs = self.curriculum_spec
        if not cs.enabled:
            return
        if self.source != "shards":
            raise RunError(
                f"[curriculum] needs data.source = 'shards' (a v5e/v6 view, whose rows carry a "
                f"module and therefore a family); data.source = {self.source!r} has no family to "
                "phase by")
        if self.ckpt_every_steps <= 0:
            raise RunError(
                "[curriculum] is on and ckpt.every_steps = 0. Zero means 'once per epoch', and under "
                "a curriculum an epoch is a pass over the CURRENT phase's rows — a cadence that "
                "changes at every boundary. Set an explicit ckpt.every_steps.")
        if self.ckpt_keep_epochs:
            raise RunError(
                f"[curriculum] is on and ckpt.keep_epochs = {list(self.ckpt_keep_epochs)}. "
                "`keep_epochs` names 'epoch e' as step e × steps_per_epoch over a FIXED population, "
                "which no step of a phased run is. Pin by step (ckpt.retain / pin_first) instead.")
        if self.schedule_total_steps and self.schedule_total_steps != cs.total_steps:
            # The ONE shorter schedule admitted is a cooldown branch's (A8's 1x read, R19: the arm's
            # own config with `epoch_schedule(...).branch_overrides()` — `run.epochs = 30`,
            # `optim.schedule_total_steps = 248460` on v6b — branched off the 745,380-step trunk): it anneals before the trunk's end but after the curriculum's LAST boundary can
            # fall (the last cap in heldout mode, the last start in schedule mode), so every phase the
            # branch can reach is the trunk's, and `[curriculum]` itself — total_steps included — is
            # unchanged, which is what lets `require_branchable` admit the branch. Longer, or shorter
            # than a boundary, is refused as before.
            bounds = cs.cap_steps()[1:] if cs.advance == "heldout" else cs.schedule_boundaries()
            last = max(bounds) if bounds else 0
            if not last <= self.schedule_total_steps < cs.total_steps:
                raise RunError(
                    f"optim.schedule_total_steps = {self.schedule_total_steps} and "
                    f"[curriculum].total_steps = {cs.total_steps} disagree; the LR anneals over the "
                    "run, and the run's length is the curriculum's (a cooldown branch may anneal "
                    f"EARLIER, but not before the curriculum's last boundary, step {last})")
        if cs.advance == "heldout" and not self.eval_spec.enabled:
            raise RunError(
                "[curriculum].advance = 'heldout' reads the in-loop held-out eval and [eval] is "
                "not enabled: every boundary would silently fall on its cap_frac, which is the "
                "schedule mode wearing the wrong name. Enable [eval] or set advance = 'schedule'.")
        if cs.advance == "heldout":
            # The same state reached through the CADENCE (V09-05): the trigger fires only on the
            # `patience + 1`-th read inside a phase's [floor, cap) window (one sets the best,
            # `patience` fail to improve it), so fewer reads there leave the boundary on its cap.
            floors, caps = cs.floor_steps(), cs.cap_steps()
            for i in range(1, len(cs.phases)):
                reads = sum(map(self.eval_spec.due, range(floors[i], caps[i])))
                if reads < cs.patience + 1:
                    raise RunError(
                        f"[curriculum].phases[{i}] ({cs.phases[i].name!r}) may advance between its "
                        f"floor (step {floors[i]}) and its cap (step {caps[i]}), and [eval]"
                        f".every_steps = {self.eval_spec.every_steps} puts {reads} read(s) there; "
                        f"patience = {cs.patience} needs {cs.patience + 1}. The trigger cannot fire "
                        "there and the boundary would fall on its cap, which is the schedule mode "
                        "wearing the wrong name. Shorten the cadence or set advance = 'schedule'.")

    def check_train_families(self) -> None:
        """V6 `data.train_families`'s run-level refusals. The view-level ones — an unmapped module
        root, a filter that keeps no row — are `curriculum.family_rows`', at `build_runner`."""
        fams = self.train_families
        if not fams:
            return
        from scmd.train.curriculum import FAMILIES
        bad = [f for f in fams if f not in FAMILIES]
        if bad:
            raise RunError(f"data.train_families names {bad}; the families (module_root_v1) are "
                           f"{list(FAMILIES)}")
        if len(set(fams)) != len(fams):
            raise RunError(f"data.train_families lists a family twice: {list(fams)}")
        if self.source != "shards":
            raise RunError(
                f"data.train_families needs data.source = 'shards' (a v5e/v6 view, whose rows carry "
                f"a module and therefore a family); data.source = {self.source!r} has none")
        if self.curriculum_spec.enabled:
            raise RunError(
                "data.train_families and [curriculum] are both set. Each restricts which rows the "
                "index stream iterates; with both, one would silently filter the other's phases. "
                "Express the families as the curriculum's phases, or drop one.")
        if self.ckpt_keep_epochs:
            raise RunError(
                f"data.train_families is set and ckpt.keep_epochs = {list(self.ckpt_keep_epochs)}. "
                "Under a family filter 'epoch' means two things — a pass over the KEPT rows (the "
                "stream) and a budget unit of steps_per_epoch over the view (the schedule) — and "
                "keep_epochs would silently pick one. Pin by step (ckpt.keep_all / retain).")
        if self.ckpt_every_steps <= 0:
            raise RunError(
                "data.train_families is set and ckpt.every_steps = 0 ('once per epoch'), which "
                "would mean the view's steps_per_epoch, not a pass over the kept rows. Set an "
                "explicit ckpt.every_steps.")
        if self.schedule_total_steps <= 0:
            raise RunError(
                "data.train_families is set and optim.schedule_total_steps is not. The LR must "
                "anneal over a DECLARED length (the control arm's), not over epochs x "
                "steps_per_epoch, whose 'epoch' no longer counts passes over what this run trains "
                "on.")

    def check_train_subsample(self) -> None:
        """V6 `data.train_subsample`'s run-level refusals — `check_train_families`' rules, plus the
        two filters together. The view-level one (n above the universe) is `subsample_rows`'."""
        if not self.train_subsample:
            return
        if self.source != "shards":
            raise RunError(
                f"data.train_subsample needs data.source = 'shards' (a v5e/v6 view, whose rows carry "
                f"a const id); data.source = {self.source!r} has none")
        if self.train_families:
            raise RunError(
                "data.train_subsample and data.train_families are both set. Each restricts which rows "
                "the index stream iterates; with both, one would silently filter the other's rows. "
                "A1b is a subsample of A0's population, not of A1's.")
        if self.curriculum_spec.enabled:
            raise RunError(
                "data.train_subsample and [curriculum] are both set: a phase plan over a subsample "
                "is two row filters, one of them silently second.")
        if self.ckpt_keep_epochs:
            raise RunError(
                f"data.train_subsample is set and ckpt.keep_epochs = {list(self.ckpt_keep_epochs)}: "
                "'epoch' would mean a pass over the KEPT rows and a budget unit over the view. Pin by "
                "step (ckpt.keep_all / retain).")
        if self.ckpt_every_steps <= 0:
            raise RunError(
                "data.train_subsample is set and ckpt.every_steps = 0 ('once per epoch'), which "
                "would mean the view's steps_per_epoch, not a pass over the kept rows. Set an "
                "explicit ckpt.every_steps.")
        if self.schedule_total_steps <= 0:
            raise RunError(
                "data.train_subsample is set and optim.schedule_total_steps is not. The LR must "
                "anneal over a DECLARED length (the control arm's), not over epochs x "
                "steps_per_epoch.")

    def check_keep_all(self) -> None:
        """`ckpt.keep_all` and `ckpt.retain = 0` imply each other, and `keep_all` admits no pin.

        `retain = 0` once kept everything by `prune`'s empty slice, documented nowhere; a run that
        meant 16 and typed 0 filled a disk silently. Now the intent has one spelling, and a mix —
        `keep_all` beside `keep_epochs`, `pin_first` or a positive `retain` — is refused as two
        policies, because the second one would never act and a reader would believe it did."""
        if self.ckpt_keep_all:
            extra = {k: v for k, v in (("retain", self.ckpt_retain),
                                       ("pin_first", self.ckpt_pin_first),
                                       ("keep_epochs", list(self.ckpt_keep_epochs))) if v}
            if extra:
                raise RunError(
                    f"ckpt.keep_all = true beside {extra}: keep-all keeps every checkpoint, so a "
                    "retention window, a pinned prefix or a kept epoch is a second policy that "
                    "never acts. Set retain = 0, pin_first = 0 and no keep_epochs with keep_all.")
        elif self.ckpt_retain <= 0:
            raise RunError(
                f"ckpt.retain = {self.ckpt_retain} without ckpt.keep_all = true. Zero used to keep "
                "every checkpoint by the accident of an empty slice; keeping everything is a "
                "declared intent now — say `keep_all = true` (with retain = 0), or retain >= 1.")

    def check_keep_epochs(self) -> None:
        """`ckpt.keep_epochs`: each named epoch in `[1, epochs]`, and its end a checkpoint step —
        otherwise the policy keeps nothing and says it kept something."""
        for e in self.ckpt_keep_epochs:
            if not 1 <= e <= self.epochs:
                raise RunError(f"ckpt.keep_epochs names epoch {e}; the run has epochs 1..{self.epochs}")
            if self.ckpt_every_steps > 0 and (e * self.steps_per_epoch) % self.ckpt_every_steps:
                raise RunError(
                    f"ckpt.keep_epochs names epoch {e}, whose end (step {e * self.steps_per_epoch}) "
                    f"is not a checkpoint step at ckpt.every_steps = {self.ckpt_every_steps}: no "
                    "checkpoint would exist to keep. Use every_steps = 0 (once per epoch).")

    @property
    def ckpt_keep_steps(self) -> tuple[int, ...]:
        """`ckpt.keep_epochs` as the steps their checkpoints are written at: epoch `e` ends at step
        `e * steps_per_epoch` (an optimizer step never straddles two epochs)."""
        return tuple(int(e) * self.steps_per_epoch for e in self.ckpt_keep_epochs)

    def objective_knobs(self) -> dict[str, Any]:
        """The P17 knobs that are OFF their default — `{}` for every config shipped before P17."""
        return {k: getattr(self, k) for k in OBJECTIVE_KNOBS
                if getattr(self, k) != _OPTIONAL_DEFAULTS[k]}

    def check_objective_knobs(self) -> None:
        from scmd.model.objective import AR_SCORINGS, PAD_NORMS, T_WEIGHTS

        if not self.pad_weight > 0.0:
            raise RunError(f"objective.pad_weight must be > 0, got {self.pad_weight}: length is "
                           "expressed only by the <pad> tail, and zero pad loss cannot place it")
        if self.pad_norm not in PAD_NORMS:
            raise RunError(f"objective.pad_norm {self.pad_norm!r} must be one of {PAD_NORMS}")
        if self.t_weight not in T_WEIGHTS:
            raise RunError(f"objective.t_weight {self.t_weight!r} must be one of {T_WEIGHTS}")
        if (self.t_weight == "cart") != (0.0 < self.cart_p < 1.0):
            raise RunError(f"objective.cart_p = {self.cart_p} with t_weight = {self.t_weight!r}: "
                           "cart needs cart_p in (0, 1), and any other weighting needs 0")
        from scmd.model.noise import BLOCK_LEN, BLOCK_UNITS

        if _OPTIONAL_DEFAULTS["block_len"] != BLOCK_LEN:
            raise RunError("objective.block_len's default has drifted from noise.BLOCK_LEN")
        if not 0.0 <= self.p_block <= 1.0:
            raise RunError(f"objective.p_block must be in [0, 1], got {self.p_block}")
        if self.block_len < 1:
            raise RunError(f"objective.block_len must be >= 1, got {self.block_len}")
        if self.block_unit not in BLOCK_UNITS:
            raise RunError(f"objective.block_unit {self.block_unit!r} must be one of {BLOCK_UNITS}")
        if self.p_block == 0.0 and (self.block_len != BLOCK_LEN or self.block_unit != "fixed"):
            raise RunError("objective.block_len / block_unit are set but p_block = 0: a knob that "
                           "does nothing is refused rather than ignored")
        if self.p_block > 0.0 and self.t_weight == "cart":
            raise RunError("objective.p_block > 0 with t_weight = 'cart' is refused (see "
                           "`MdlmObjective`): CART reads the block cut's masked suffix as noise")
        if self.ar_scoring not in AR_SCORINGS:
            raise RunError(f"objective.ar_scoring {self.ar_scoring!r} must be one of {AR_SCORINGS}")
        if self.arm != "ar" and self.ar_scoring != _OPTIONAL_DEFAULTS["ar_scoring"]:
            raise RunError(f"objective.ar_scoring = {self.ar_scoring!r} on run.arm = {self.arm!r}: "
                           "it is the AR arm's scoring rule (ArObjective) and the diffusion arm "
                           "reads none of it — a knob that does nothing is refused rather than "
                           "ignored")
        knobs = self.objective_knobs()
        if knobs.get("tree_policy") == "preorder":
            # The TreeAr control's policy IS its arm (`check_tree`); not a diffusion knob set on AR.
            knobs = {k: v for k, v in knobs.items() if k != "tree_policy"}
        # `ar_scoring` is the AR arm's own knob (X-074), exempt for the same reason. NATURAL AR
        # IMPLIES THE TERMINATOR: `ArObjective(scoring="natural")` writes `<eos>` itself
        # (`with_eos`), so the diffusion knobs `eos_terminator` / `pad_weight` / `pad_norm` stay
        # refused below — an AR config that inherits them from a v5e diffusion config must restore
        # their defaults explicitly (`configs/ar40m-v5e.toml`), which is what makes the
        # difference visible in `matched_pair_diff` rather than silently absorbed.
        knobs = {k: v for k, v in knobs.items() if k != "ar_scoring"}
        if self.arm == "ar" and knobs:
            raise RunError(f"objective knobs {sorted(knobs)} are set on the AR arm, which has no "
                           "analogue for them (ArObjective scores at weight 1, every position "
                           "under ar_scoring = 'all' and the proof plus its <eos> under "
                           "'natural'); a matched pair must change the diffusion arm's objective "
                           "and say so")

    def check_tree(self) -> None:
        """Code-tree training's run-level rules: a tree tier reads a tree source and nothing else,
        and every tree knob means something where it is set (`scmd.train.tree`)."""
        from scmd.data.tree.types import POLICIES
        from scmd.model.scmd import TIERS

        if self.tree_policy not in POLICIES:
            raise RunError(f"objective.tree_policy {self.tree_policy!r} must be one of {POLICIES}")
        mcfg = TIERS.get(self.model_tier)
        tree = bool(getattr(mcfg, "tree", False))
        if not tree:
            if self.source == "tree":
                raise RunError(f"data.source = 'tree' with model tier {self.model_tier!r}, which "
                               "has no tree decoder (ScmdConfig.tree)")
            if self.tree_sidecar or self.tree_policy != _OPTIONAL_DEFAULTS["tree_policy"]:
                raise RunError("data.tree_sidecar / objective.tree_policy are set on a flat tier: "
                               "a knob that does nothing is refused rather than ignored")
            return
        if self.source != "tree":
            raise RunError(
                f"model tier {self.model_tier!r} is a tree tier and data.source is "
                f"{self.source!r}: its batches are node canvases (`scmd.train.tree.TreeSource`), "
                "which neither a synthetic nor a flat shard source produces")
        if not self.tree_sidecar:
            raise RunError("data.source = 'tree' needs data.tree_sidecar (the scmd-tree/1 sidecar)")
        if (self.arm == "ar") != (self.tree_policy == "preorder"):
            raise RunError(
                f"run.arm = {self.arm!r} with objective.tree_policy = {self.tree_policy!r}: the "
                "TreeAr control (K8) is the AR arm under 'preorder', trained causally in one pass "
                "(TreeArObjective); a non-causal 'preorder' arm and an AR arm under any other "
                "policy are refused so K8 means one thing (proposal-arch §1)")
        flat = sorted(k for k in self.objective_knobs() if k != "tree_policy")
        flat += [k for k in ("p_tac", "ptr_aux_weight") if getattr(self, k)]
        if flat:
            raise RunError(
                f"flat-objective knobs {flat} are set on a tree tier, whose objective "
                "(TreeMdlmObjective / TreeArObjective) reads none of them: a knob that does nothing "
                "is refused rather than ignored")
        if self.k_choices:
            raise RunError("data.k_choices draws a pre-v5e arity; a tree tier reads a v5e view")

    def check_optim_arm_knobs(self) -> None:
        from scmd.train.optim import OPTIMIZERS

        if self.schedule_shape not in ("cosine", "wsd"):
            raise RunError(f"optim.schedule_shape {self.schedule_shape!r} must be cosine or wsd")
        if self.decay_shape not in ("linear", "sqrt", "cosine"):
            raise RunError(f"optim.decay_shape {self.decay_shape!r} must be linear/sqrt/cosine")
        if (self.schedule_shape == "wsd") != (0.0 < self.decay_frac <= 1.0):
            raise RunError(f"optim.decay_frac = {self.decay_frac} with schedule_shape = "
                           f"{self.schedule_shape!r}: wsd needs (0, 1], cosine needs 0")
        if self.cooldown_beta2 and not (self.schedule_shape == "wsd" and 0.0 < self.cooldown_beta2 < 1.0):
            raise RunError("optim.cooldown_beta2 needs schedule_shape = wsd and a value in (0, 1)")
        if self.optimizer not in OPTIMIZERS:
            raise RunError(f"optim.optimizer {self.optimizer!r} must be one of {OPTIMIZERS}")
        if not 0.0 <= self.sam_rho < 1.0:
            raise RunError(f"optim.sam_rho must be in [0, 1), got {self.sam_rho}")
        if self.sam_adaptive and self.sam_rho == 0.0:
            raise RunError("optim.sam_adaptive is set but sam_rho is 0: a knob that does nothing")
        if self.lr_spread not in ("none", "loguniform", "cycle"):
            raise RunError(f"optim.lr_spread {self.lr_spread!r} must be none/loguniform/cycle")
        if self.lr_spread != "none" and not 0.0 < self.lr_spread_ratio < 1.0:
            raise RunError("optim.lr_spread needs lr_spread_ratio in (0, 1)")
        if (self.lr_spread == "cycle") != (self.lr_spread_block > 0):
            raise RunError("optim.lr_spread_block must be > 0 exactly when lr_spread = cycle")

    def check_gate(self, gate: bool) -> None:
        """The R4-grade refusals, as a function of the EFFECTIVE gate flag.

        Separate from `check()` because the flag has two sources — `[run].gate` in the file and
        `--gate` on the command line — and only the first is inside the spec. Folding `--gate` into
        the resolved config instead would move `config_hash`, which would make the same file hash
        differently depending on how it was launched; calling this again from `build_runner` with
        `gate or spec.gate` keeps the hash a property of the config and the refusal a property of
        the run. `metrics.open_run(gate=True)` is the third refusal (a dirty tree) and lives there
        because the store is what has to be able to say a row was gate-grade.
        """
        if not gate:
            return
        if self.source != "shards":
            raise RunError(
                f"a gate run may not use data.source={self.source!r}. A number produced from "
                "synthetic batches is a number about this file, not about corpus_v2; a code-tree "
                "run ('tree') reads a sidecar no gates.toml stanza pre-registers yet.")
        if not self.gpu_name:
            raise RunError(
                "a gate run must declare hardware.gpu_name. An empty name is this repo's way of "
                "saying 'the MFU here is not a §2.2 figure', which a gate run may not say.")

    # ── derived ──────────────────────────────────────────────────────────────────────────────────
    @property
    def effective_batch(self) -> int:
        return self.micro_batch * self.accum_steps

    @property
    def steps_per_epoch(self) -> int:
        from scmd.train.loop import steps_per_epoch as _spe
        return _spe(self.n_examples, self.effective_batch)

    @property
    def total_steps(self) -> int:
        """`epochs × steps_per_epoch` — or `[curriculum].total_steps` when the curriculum is on,
        since a phased run has no fixed population for an epoch to be a pass over."""
        if self.curriculum_spec.enabled:
            return self.curriculum_spec.total_steps
        return self.steps_per_epoch * self.epochs

    @property
    def schedule_steps(self) -> int:
        """What the LR cosine anneals over — `schedule_total_steps` when set, else `total_steps`.

        GAP-RUNS-019 IN ONE PROPERTY. `--steps` caps how many optimizer steps RUN and never touched
        this, so a 4,000-step sweep arm of a 100-epoch config annealed over 263,800 and finished at
        >= 99.98% of its peak LR: both committed sweep batches, and S16's 3e-4-vs-6e-4 smoke, ranked
        an early transient rather than a completed schedule. `doc/training-retrospective.md` section
        5 is the reading.

        Kept SEPARATE from `--steps` on purpose. That flag's meaning is load-bearing elsewhere —
        `make s16-smoke` passes `--steps 60280`, and `--resume` runs a slice of a longer schedule,
        where annealing over the slice would be wrong. A sweep opts in; nothing else changes.
        """
        return self.schedule_total_steps or self.total_steps

    @property
    def ckpt_interval(self) -> int:
        """`ckpt.every_steps`, with 0 meaning "once per epoch" resolved against the REALISED count.

        Written as a rule rather than as a number so the cadence follows the corpus: a literal 2,848
        in a config would still be there after `corpus_v2` moved the epoch to 3,014.
        """
        return self.ckpt_every_steps if self.ckpt_every_steps > 0 else self.steps_per_epoch

    @property
    def train_k_choices(self) -> tuple[int, ...] | None:
        """`k_choices` parsed, or None for the headline distribution."""
        if not self.k_choices.strip():
            return None
        return tuple(int(x) for x in self.k_choices.split(",") if x.strip())

    @property
    def peak_flops(self) -> float:
        return self.peak_tflops * 1e12

    def config_hash(self) -> str:
        return config_mod.hash_of(self.resolved)

    def train_config(self, *, tokens_per_example: int, corpus_id: str = "",
                     curriculum: Mapping[str, Any] | None = None,
                     train_rows: Mapping[str, Any] | None = None,
                     subsample_rows: Mapping[str, Any] | None = None) -> Any:
        """The loop's frozen config. `corpus_id` is passed IN rather than read off the spec.

        It is not a config field — it is the identity of the bytes the config points at — but it must
        end up inside `TrainConfig.resolved()`, because that is what `ckpt.require_same_config`
        compares on resume. Without it, resuming into a rebuilt corpus is a valid-looking run whose
        loss curve describes a trajectory that never happened; with it, it is a hard error with a
        diff. (`IndexStream.load_position` catches a changed `n_examples` through the epoch digest;
        this catches a corpus rebuilt to the SAME size.)

        `curriculum` is the same kind of thing for V6's phases: `build_runner` passes the per-phase
        row counts and their digest, which join the resolved table in `TrainConfig.curriculum` —
        so a resume against a view whose family composition moved is a drift, not a silent change.
        `train_rows` is `data.train_families`' equivalent (`n_rows`, `rows_sha`), recorded beside
        the families in `TrainConfig.train_families`.
        """
        from scmd.train.loop import TrainConfig
        cur_kw: dict[str, Any] = {}
        if self.curriculum_spec.enabled:
            rec = {**self.curriculum_spec.resolved(), **dict(curriculum or {})}
            cur_kw = {"curriculum": tuple(sorted(rec.items(), key=lambda kv: kv[0])),
                      "total_steps_override": self.curriculum_spec.total_steps}
        if self.train_families:
            rec = {"families": list(self.train_families), **dict(train_rows or {})}
            cur_kw["train_families"] = tuple(sorted(rec.items(), key=lambda kv: kv[0]))
        if self.train_subsample:
            n, seed = self.train_subsample
            rec = {"n": int(n), "seed": int(seed), **dict(subsample_rows or {})}
            cur_kw["train_subsample"] = tuple(sorted(rec.items(), key=lambda kv: kv[0]))
        return TrainConfig(
            n_examples=self.n_examples, micro_batch=self.micro_batch,
            accum_steps=self.accum_steps, epochs=self.epochs, seed=self.seed,
            peak_lr=self.peak_lr, floor_lr=self.floor_lr, warmup_steps=self.warmup_steps,
            clip_norm=self.clip_norm, weight_decay=self.weight_decay, ema_decay=self.ema_decay,
            betas=(self.beta1, self.beta2), eps=self.eps,
            schedule_total_steps=self.schedule_total_steps,
            tokens_per_example=tokens_per_example, corpus_id=corpus_id, arm=self.arm,
            tier=self.tier, objective=tuple(sorted(self.objective_knobs().items())),
            **{k: getattr(self, k) for k in OPTIM_ARM_KNOBS}, **cur_kw)

    def as_dict(self) -> dict[str, Any]:
        d = {k: v for k, v in dataclasses.asdict(self).items() if k != "resolved"}
        d.update(effective_batch=self.effective_batch, steps_per_epoch=self.steps_per_epoch,
                 total_steps=self.total_steps, ckpt_interval=self.ckpt_interval,
                 ckpt_keep_steps=list(self.ckpt_keep_steps), config_hash=self.config_hash())
        return d


def _train_families(raw: Any) -> tuple[str, ...]:
    """`data.train_families` -> a tuple of family names. A bare string is refused rather than read
    as a list of characters; membership and duplicates are `RunSpec.check_train_families`'."""
    if isinstance(raw, str):
        raise RunError(f"data.train_families must be a list of families, got the string {raw!r}")
    return tuple(str(f) for f in (raw or ()))


def _train_subsample(raw: Any) -> tuple[int, ...]:
    """`data.train_subsample` -> `(n, seed)`, or `()` when absent or `{}`. Exactly the two integer
    keys (a bool is not an integer here), `n >= 1`, `seed >= 0`; anything else is refused."""
    if raw is None or (isinstance(raw, Mapping) and not raw):
        return ()
    if not isinstance(raw, Mapping):
        raise RunError(f"data.train_subsample must be a table {{n = <int>, seed = <int>}}, got {raw!r}")
    if set(raw) != {"n", "seed"}:
        raise RunError(f"data.train_subsample has keys {sorted(raw)}; it takes exactly n and seed")
    vals = []
    for k in ("n", "seed"):
        v = raw[k]
        if not isinstance(v, int) or isinstance(v, bool):
            raise RunError(f"data.train_subsample.{k} must be an integer, got {v!r}")
        vals.append(int(v))
    if vals[0] < 1 or vals[1] < 0:
        raise RunError(f"data.train_subsample: n must be >= 1 and seed >= 0, got n = {vals[0]}, "
                       f"seed = {vals[1]}")
    return tuple(vals)


def _curriculum_spec(raw: Mapping[str, Any] | None) -> CurriculumSpec:
    """`[curriculum]` -> `CurriculumSpec`, every refusal re-raised as this module's `RunError` so a
    config error reads as one whatever table it came from."""
    try:
        return CurriculumSpec.from_mapping(raw)
    except CurriculumError as exc:
        raise RunError(str(exc)) from exc


def matched_pair_diff(a: RunSpec, b: RunSpec) -> dict[str, tuple[Any, Any]]:
    """The `MATCHED_FIELDS` in which two specs differ. `{}` is what §9's comparison requires.

    A function rather than a comment because "matched" is the load-bearing word in R4's claim, and
    `tests/unit/test_train_run.py` asserts it over the two shipped configs. S16 should call it again
    against the two runs that actually happened, since a `--set` on the command line can unmatch a
    pair that the committed files match.
    """
    out: dict[str, tuple[Any, Any]] = {}
    for f in MATCHED_FIELDS:
        x, y = getattr(a, f), getattr(b, f)
        if x != y:
            out[f] = (x, y)
    return out


# ══ where a run lives ════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class RunPaths:
    root: Path

    @property
    def ckpt(self) -> Path:
        return self.root / "ckpt"

    @property
    def run_id_file(self) -> Path:
        return self.root / "run_id"

    def ensure(self) -> RunPaths:
        self.ckpt.mkdir(parents=True, exist_ok=True)
        return self


def resolve_device(spec: RunSpec) -> str:
    """Resolve `run.device`, refusing a non-CUDA result when the config demands the card.

    The refusal exists because the fallback bit, and nearly bit hard (TO-PLAN §5, F-17): after the
    2026-08-07 Xid-79 fault took the card off the bus, a relaunch of the matched-AR arm resolved
    `"auto"` to `"cpu"` silently — a multi-day baseline training slowly on the wrong device,
    producing a garbage comparison nothing downstream would flag. `run.require_cuda = true` in a
    config turns that into a loud error HERE, before anything is allocated, whatever the reason the
    card is missing (fallen off the bus, wrong host, torch without CUDA)."""
    if spec.device != "auto":
        resolved = spec.device
    else:
        try:
            import torch
        except ImportError:
            resolved = "cpu"
        else:
            resolved = "cuda" if torch.cuda.is_available() else "cpu"
    if spec.require_cuda and resolved != "cuda":
        raise RunError(
            f"run.require_cuda is true and the device resolves to {resolved!r} "
            f"(run.device = {spec.device!r}). This config describes a CUDA training run; a CPU "
            "resolution here means the card is gone (the Xid-79 shape), the host is wrong, or "
            "torch has no CUDA — every one of which must fail loudly rather than train slowly on "
            "the wrong device (TO-PLAN §5, F-17).")
    return resolved


def check_host_allows(spec: RunSpec, cfg: HostConfig, device: str) -> None:
    """A tier this host may not claim is a hard error — but only once CUDA is in play.

    `config/hosts/hyperlolipop.toml` allows `tiny` and nothing else, with the reason written into the
    file: pilot-40M's peak would *fit* in 16 GB, and a peak-VRAM assertion measured on a 16 GB laptop
    part at a 150 W cap is not the assertion §2.2 makes. A CPU run is exempt because it claims
    nothing about a card.
    """
    if device != "cuda":
        return
    allowed = tuple(cfg.gpu.tiers_allowed)
    if spec.tier not in allowed:
        raise RunError(
            f"host {cfg.name} does not allow tier {spec.tier!r} on its GPU (allowed: {allowed}, "
            f"from {cfg.source}). This is not a capability limit — it is what stops a run here from "
            "producing a throughput or peak-VRAM number that looks comparable with node1's.")


def check_declared_card(spec: RunSpec, device: str) -> dict[str, Any]:
    """Compare `hardware.gpu_name` with the card underneath. Refused for a gate run, recorded always.

    MFU is a ratio against ONE card's peak. Computing it against another card's is not an
    approximation — it is a different quantity with the same name, and the only place that error can
    be caught is here, before 2.4 days of it are written into a report.
    """
    out: dict[str, Any] = {"declared": spec.gpu_name, "device": device, "found": ""}
    if device != "cuda":
        out["note"] = ("no CUDA device: the MFU in this record is arithmetic about a model, not a "
                       "measurement of a card")
        if spec.gate:
            raise RunError("a gate run must be on cuda; §5.4's figures are about node1's card")
        return out
    import torch
    # Index 0 is right because the unit sets `CUDA_VISIBLE_DEVICES=0`: torch's ordinals are relative
    # to that, so `cfg.gpu.index` selects which physical card is visible and torch always sees it
    # as 0. Reading `cfg.gpu.index` here instead would be an out-of-range index the moment the unit
    # does its job.
    found = torch.cuda.get_device_properties(0).name
    out["found"] = found
    if spec.gpu_name and found != spec.gpu_name:
        msg = (f"hardware.gpu_name is {spec.gpu_name!r} and the device is {found!r}. "
               f"hardware.peak_tflops = {spec.peak_tflops} belongs to the declared card, so every "
               "MFU this run logs would be a ratio against the wrong denominator.")
        if spec.gate:
            raise RunError(msg)
        out["warning"] = msg
    if not spec.gpu_name:
        out["note"] = ("hardware.gpu_name is empty: this run's MFU is deliberately NOT a §2.2 "
                       "figure, and a gate run is refused on that basis")
    return out


# ══ batch sources ════════════════════════════════════════════════════════════════════════════════
class SyntheticSource:
    """Batches of the right SHAPE from a seed. No `$data_root`, no tokenizer, no corpus.

    It exists so the entrypoint — provenance, refusals, lease, supervision, checkpoints, resume,
    finalize — is exercisable on a host with nothing installed, which is most hosts and every CI. It
    is REFUSED for a gate run (`RunSpec.check`) because a number from here is about this class.

    Determinism is per EXAMPLE INDEX, not per call: `IndexStream` hands out a permutation, so a
    generator seeded once per batch would make example 7 depend on which batch it landed in, and the
    bitwise-resume property S11 paid for would stop being testable through this source.

    corpus v5e: the written vocabulary is `[0, V_out)` and pointers start at `V_out` (a D7 core
    arm's core rows are tokens), and a v5e tier's examples carry the slot format its model refuses
    to run without (`_v5e`). Both reduce to the pre-v5e draw, bit for bit, at `n_core = 0` and
    `index_pool = 0` (`tests/unit/test_train_v5e_vout.py`).
    """

    def __init__(self, model_cfg: Any, *, n_examples: int, seed: int = 0,
                 device: str = "cpu") -> None:
        self.cfg = model_cfg
        self.n_examples = int(n_examples)
        self.seed = int(seed)
        self.device = device

    def set_epoch(self, epoch: int) -> None:
        """A no-op with a name: the epoch changes which INDICES arrive, and `__getitem__` here is
        pure in the index, which is exactly the property `ScmdDataset` also guarantees."""

    def _example(self, i: int) -> dict[str, Any]:
        import torch

        from scmd.model.heads import output_vocab

        c = self.cfg
        # `V_out`: the written vocabulary, tokens then a D7 core arm's core rows, and so the first
        # pointer id (corpus v5e). `vocab_size` for every pre-v5e tier, so every pre-v5e draw below
        # is the same draw bit for bit.
        v = output_vocab(c)
        g = torch.Generator().manual_seed((self.seed * 1_000_003 + int(i)) & 0x7FFF_FFFF)
        k = int(torch.randint(1, c.k_max + 1, (1,), generator=g).item())
        n_t = int(torch.randint(c.lt // 2, c.lt + 1, (1,), generator=g).item())
        n_y = int(torch.randint(c.ly // 2, c.ly + 1, (1,), generator=g).item())
        target = torch.zeros(c.lt, dtype=torch.long)
        target[:n_t] = torch.randint(8, v, (n_t,), generator=g)
        tmask = torch.zeros(c.lt, dtype=torch.bool)
        tmask[:n_t] = True
        proof = torch.zeros(c.ly, dtype=torch.long)
        proof[:n_y] = torch.randint(8, v, (n_y,), generator=g)
        # ~8% of proof positions are POINTERS (`V_out + j`, j < k). Without them the pointer half of
        # the output space never receives a gradient and a smoke run would train a model that
        # cannot express the one thing §5.3 is about.
        ptr = torch.rand(n_y, generator=g) < 0.08
        proof[:n_y][ptr] = v + torch.randint(0, k, (int(ptr.sum()),), generator=g)
        prem = torch.zeros(c.k_max, c.lp, dtype=torch.long)
        plen = torch.zeros(c.k_max, dtype=torch.long)
        pmask = torch.zeros(c.k_max, dtype=torch.bool)
        lens = []
        for s in range(k):
            n_p = int(torch.randint(max(1, c.lp // 4), c.lp + 1, (1,), generator=g).item())
            prem[s, :n_p] = torch.randint(8, v, (n_p,), generator=g)
            plen[s] = n_p
            pmask[s] = True
            lens.append(n_p)
        out = {"target": target, "target_mask": tmask, "proof": proof, "premise": prem,
               "premise_len": plen, "premise_mask": pmask}
        if getattr(c, "index_pool", 0):
            out.update(self._v5e(g, k, n_t, lens, target, prem))
        return out

    def _v5e(self, g: Any, k: int, n_t: int, lens: Sequence[int], target: Any,
             prem: Any) -> dict[str, Any]:
        """corpus v5e's slot format, synthetically (the model's contract, `doc/v5e-model-2026-10-04.md`
        §7), drawn AFTER every pre-v5e draw so a pre-v5e batch is untouched: `k` distinct handles out
        of `H`, each slot's view opening with its own; a quarter of the target's and of every view's
        other positions an index token (a handle drawn from `[0, H)`: anchored when a slot carries
        it, unanchored otherwise, as the view writes constants it does not show); and, with a role
        table, each real slot's row kind. A v5e model refuses a batch without them."""
        import torch

        from scmd.model.encoder import ROLE_FIRST_KIND, ROLE_PAD

        c = self.cfg
        h, base = int(c.index_pool), int(c.index_base)
        handles = torch.randperm(h, generator=g)[:k]
        slot_handle = torch.full((c.k_max,), -1, dtype=torch.long)
        slot_handle[:k] = handles
        sel = torch.rand(n_t, generator=g) < 0.25
        target[:n_t][sel] = base + torch.randint(0, h, (int(sel.sum()),), generator=g)
        for s, n_p in enumerate(lens):
            sel = torch.rand(n_p, generator=g) < 0.25
            prem[s, :n_p][sel] = base + torch.randint(0, h, (int(sel.sum()),), generator=g)
            prem[s, 0] = base + handles[s]
        out = {"slot_handle": slot_handle}
        if getattr(c, "n_roles", 0):
            role = torch.full((c.k_max,), ROLE_PAD, dtype=torch.long)
            role[:k] = torch.randint(ROLE_FIRST_KIND, c.n_roles, (k,), generator=g)
            out["premise_role"] = role
        if getattr(c, "pool_own", False):
            # A synthetic slot has no companions: its own statement is the whole slot.
            own = torch.zeros((c.k_max,), dtype=torch.long)
            own[:k] = torch.tensor([int(n) for n in lens][:k], dtype=torch.long)
            out["premise_own_len"] = own
        return out

    def __call__(self, indices: Sequence[int]) -> dict[str, Any]:
        import torch

        rows = [self._example(i) for i in indices]
        out = {k: torch.stack([r[k] for r in rows]) for k in rows[0]}
        return {k: v.to(self.device) for k, v in out.items()}


class ShardSource:
    """The real one: `ScmdDataset` per epoch, `torch_collate` per batch.

    Thin on purpose. Everything that makes a training example — the `K` draw, the tier mixture, the
    randomised slot names, the pointer relabelling — is `scmd.data`'s, and re-deriving any of it here
    would be a second implementation of the thing S8b measured. What this adds is the two seams the
    loop needs: `set_epoch` (ordering rule 1, so the epoch's dataset exists before any index is read
    from it) and index-list -> collated batch.

    `from_host` is the assembly and is node1-only: it walks `records.jsonl` (707 MB) to build the
    premise universe, which is minutes of work and needs `$data_root`. It is deliberately a separate
    classmethod so that everything above it is testable with a fake reader.
    """

    def __init__(self, dataset: Any, *, pad_id: int = 0, device: str = "cpu",
                 universe: Sequence[int] | None = None,
                 dep_index: Any = None, sig_index: Any = None,
                 vocab_size: int | None = None, k_bucket: bool = False) -> None:
        self.base = dataset
        #: Pad the premise axis to the batch's largest drawn `K`. See `RunSpec.k_bucket`.
        self.k_bucket = bool(k_bucket)
        #: `(K, examples)` of each batch served since `drain_shapes` last ran — recorded only when
        #: bucketed, the one case where a batch's `K` is not `k_max` (`Runner.step_row`'s FLOPs).
        self.shapes: list[tuple[int, int]] = []
        #: The shard's vocabulary size, for `collate`'s per-example pointer-slot refusal
        #: (corpus_v5c); `None` for a source built without a shard (the check is then skipped).
        self.vocab_size = vocab_size
        self.ds = dataset
        self.pad_id = int(pad_id)
        self.device = device
        #: S30's run-time channels, or None. Loaded by `from_host` exactly when the MODEL tier
        #: declares the channel (`TIERS[spec.model_tier]`), so a batch can never carry a channel
        #: its model refuses, and a channel model can never silently train without one —
        #: `Scmd.encode`'s two-way refusal is the backstop, this derivation is the policy.
        self.dep_index = dep_index
        self.sig_index = sig_index
        #: The shard rows this run may draw from — `data.split`'s three-way intersection — or
        #: `None` for the whole shard. `__call__` still takes SHARD ROWS and indexes `self.ds`
        #: directly: the subset is applied once, where the permutation is built, so `example_id`
        #: stays the shard row and the same theorem draws the same distractors whichever split it
        #: was trained under. Mapping positions to rows in `__call__` instead would make
        #: `example_id` depend on the split and silently re-roll every example's distractors.
        self.universe = None if universe is None else tuple(int(i) for i in universe)
        #: `drop_undrawable_hard`'s counts, or empty for a source built without a cache.
        self.hard_drop: dict[str, Any] = {}
        self.n_examples = len(dataset) if self.universe is None else len(self.universe)

    def set_epoch(self, epoch: int) -> None:
        self.ds = self.base.epoch(int(epoch))

    def set_heldout_epoch(self, epoch: int) -> None:
        """`set_epoch` at the headline K distribution, whatever the TRAINING arity. The in-loop eval's view."""
        ds = self.base.epoch(int(epoch))
        self.ds = ds.without_k_choices() if hasattr(ds, "without_k_choices") else ds

    def __call__(self, indices: Sequence[int]) -> dict[str, Any]:
        from scmd.data.dataset import torch_collate

        batch = torch_collate([self.ds[int(i)] for i in indices], pad_id=self.pad_id,
                              dep_index=self.dep_index, sig_index=self.sig_index,
                              vocab_size=self.vocab_size, k_bucket=self.k_bucket)
        keep = ("target", "target_mask", "proof", "proof_mask", "premise", "premise_len",
                "premise_mask")
        out = {k: batch[k].to(self.device) for k in keep}
        if self.k_bucket:
            self.shapes.append((int(out["premise"].shape[1]), int(out["premise"].shape[0])))
        for ch in ("slot_adj", "slot_sig"):
            if ch in batch:
                out[ch] = batch[ch].to(self.device)
        # S25: the spans key rides when the collate shipped it — plain pair-lists with no device
        # move (`batch_spans` rebuilds `Span`s at the objective; `corrupt` slices tensors with
        # Python ints). This explicit `keep` list was the THIRD place the spans path was silently
        # severed — collate's key existed, the objective's adapter existed, and the loop dropped
        # the key between them; the smoke's own refusal at step 0 is what found it, which is the
        # S16 run-a-short-real-run lesson collecting for the third time in one stage.
        if "spans" in batch:
            out["spans"] = batch["spans"]
        return out

    def drain_shapes(self) -> list[tuple[int, int]]:
        """The `(K, examples)` of the batches served since the last call, and forget them."""
        out, self.shapes = self.shapes, []
        return out

    def final_k(self, epoch: int, row: int) -> int:
        """Row `row`'s `K` at `epoch`, without assembling it — what the K-bucketed stream keys on.

        The same two steps `ScmdDataset.__getitem__` and `assemble` take, through the same two
        functions (`choose_k`, `raised_k`) and the dataset's own `deps_of`, so the stream and the
        collate cannot disagree about which bucket an example is in. An ablation that overrides the
        arity is refused: its `K` is a function of the rewritten example, which this cannot see
        without assembling it. (Ported by hand from 13dfd81's bucketing half.)
        """
        from scmd.common.schemas import K_CHOICES
        from scmd.data.assemble import choose_k, raised_k

        ds = self.base
        if getattr(ds, "ablation", None) is not None:
            raise RunError("k_bucket is not defined under an ablation; its K depends on the rewrite")
        k = choose_k(ds.spec.run_seed, int(epoch), int(row), ds.k_choices or K_CHOICES)
        n = len(ds.deps_of(ds.reader.example(int(row))))
        got = raised_k(k, n)
        if got is None:
            raise RunError(f"row {row}: {n} gold premises exceed every K choice")
        return got

    @classmethod
    def check_contract(cls, cfg: HostConfig, spec: RunSpec, *,
                       decode_contract: str = "") -> dict[str, Any]:
        """GAP-RUNS-016 at the choke point every consumer passes through, eval tools included.

        `check_shard_vocab_contract` refuses a TRAINING run before the lease; this covers everyone
        else — `sampler_screen`, `heldout_loss`, `scmd.eval.cli`, the probe tools — because they
        all reach the shard through `from_host` and none of them read `manifest.tokenizer_id`
        (which is how the s18 gold-control decoded gold proofs to 0.30 before anyone noticed).

        `decode_contract` is the EXPLICIT forensic acknowledgement, threaded from a CLI flag so it
        lands in the invoking queue's argv rather than defaulting anywhere:

          ""            — full enforcement. Both mismatches refuse.
          "shard-vocab" — the model's vocab may differ from the shard's (decode a mis-trained
                          checkpoint under the shard's own convention: the
                          `main150m-eval-shardvocab.toml` campaign). Tokenizer must still match —
                          there is no honest decode of shard ids with a different tokenizer.
          "run-config"  — both halves relaxed to a loud note: reproduce a broken run's own view of
                          the data (the s18 held-out-loss forensic). Never valid for training;
                          `check_shard_vocab_contract` does not read this and refuses regardless.
        """
        if spec.source == "synthetic":
            return {"checked": False, "reason": "synthetic source"}
        if decode_contract not in ("", "shard-vocab", "run-config"):
            raise RunError(f"unknown decode_contract {decode_contract!r} "
                           "(one of '', 'shard-vocab', 'run-config')")
        from scmd.data.shard import ShardError, vocab_contract
        from scmd.model.scmd import TIERS

        if spec.model_tier not in TIERS:
            raise RunError(f"unknown model tier {spec.model_tier!r}; known: {sorted(TIERS)}")
        try:
            info, problems = vocab_contract(Path(cfg.shard_root) / spec.shard,
                                            tokenizer_key=spec.tokenizer,
                                            model_vocab_size=int(TIERS[spec.model_tier].vocab_size),
                                            tier_label=spec.model_tier)
        except ShardError as exc:
            raise RunError(f"data.shard {spec.shard!r}: {exc}") from exc
        acknowledged: list[str] = []
        if problems and decode_contract:
            keep: list[str] = []
            for p in problems:
                tokenizer_half = p.startswith("data.tokenizer")
                if decode_contract == "run-config" or not tokenizer_half:
                    acknowledged.append(p)
                else:
                    keep.append(p)
            problems = keep
        if problems:
            raise RunError(
                "REFUSED — the shard and this invocation disagree about the vocabulary "
                "(GAP-RUNS-016, reports/gaps/S18.json): " + " · ".join(problems) +
                ". If this is a deliberate forensic decode of a mis-paired checkpoint, say so with "
                "--decode-contract shard-vocab (model half) or run-config (both halves); training "
                "has no such override.")
        for p in acknowledged:
            print(f"DECODE CONTRACT {decode_contract!r} acknowledges: {p}", file=sys.stderr)
        info["checked"] = True
        info["decode_contract"] = decode_contract
        return info

    @classmethod
    def from_host(cls, cfg: HostConfig, spec: RunSpec, *, device: str = "cuda",
                  decode_contract: str = "", ablation: Any = None,
                  k_choices: Sequence[int] | None = None, v5e_ok: bool = False) -> Any:
        """Build the pipeline exactly as `scmd.data.cli.cmd_assemble` does. Minutes, and node1-only.

        Kept as one call sequence rather than reimplemented: `premise_universe`, `_modules_of` and
        `_name_pool` are the pass that S8b's figures were measured through, and a second copy of any
        of them is a second thing that can disagree with the corpus.

        corpus v5e: an `scmd-view/2` shard is read by `scmd.train.v5e.V5eSource`
        (`_from_view_v5e`), and only for a caller that says it reads v5e batches (`v5e_ok`, which
        `build_runner` passes). Every other caller — the eval CLI, the probe and measure tools —
        decodes `ScmdDataset`'s pre-v5e examples through an HF tokenizer and a base-name list, so a
        v5e view is refused there rather than handed over to fail somewhere less legible.
        """
        from scmd.train import v5e as v5e_mod

        if v5e_mod.is_view_v5e(Path(cfg.shard_root) / spec.shard):
            if not v5e_ok:
                raise RunError(
                    f"data.shard {spec.shard!r} is a corpus v5e view ({v5e_mod.VIEW_FORMAT}). It is "
                    "read by scmd.train.v5e.V5eSource for training; this caller reads pre-v5e "
                    "examples (ScmdDataset) and decodes them through an HF tokenizer, which a v5e "
                    "id sequence is not. The v5e evaluation harness (sampling, the view's decode2, "
                    "kernel-mode rowcheck through scmd/lean) is not built yet.")
            from scmd.model.scmd import TIERS as _TIERS
            if getattr(_TIERS.get(spec.model_tier), "dv", False):
                # A6 (X-083): a DV tier serialises the view per load instead of assembling it into
                # a D7 arm's ids (`scmd.train.dv_source`); no §9 ablation is defined there.
                if ablation is not None:
                    raise RunError("a §9 ablation on an A6 (DV) run: none is defined on A6's view")
                return cls._from_view_dv(cfg, spec, device=device, k_choices=k_choices)
            return cls._from_view_v5e(cfg, spec, device=device, ablation=ablation,
                                      k_choices=k_choices)
        cls.check_contract(cfg, spec, decode_contract=decode_contract)
        from scmd.data.cli import (_corpus_inputs, _modules_of, _name_pool,  # noqa: PLC2701
                                   premise_universe)
        from scmd.data.dataset import EpochSpec, ScmdDataset, build_slot_tokens
        from scmd.data.distractors import PremisePools
        from scmd.data.premise import SOURCE, premise_rest
        from scmd.data.shard import ShardReader
        from scmd.tok.corpus import load_deps

        reader = ShardReader(cfg.shard_root / spec.shard)
        view = (reader.manifest.extra or {}).get("view")
        if view:
            return cls._from_view(cfg, spec, reader, view, device=device, ablation=ablation,
                                  k_choices=k_choices)
        # M2 resolves the corpus paths, not M5. Two reasons, and the second is the binding one: the
        # versioned directory names live in `scmd.lean.corpus` and a literal `deps_v3` here is the
        # copy WR-21 was about — and **`scmd.train` must not import `scmd.lean`**, because M5 -> M1
        # inverts the module DAG. `scmd.data.cli._corpus_inputs` already reads both from the one
        # definition and raises naming whichever file is missing.
        # A1: the SHARD names its own inputs. Without it `_corpus_inputs` answers with the one
        # versioned `extract`/`deps` pair `ARTIFACT_DIRS` carries — corpus_v2's — and every
        # corpus_v3 run would build its premise universe and distractor pool from corpus_v2's
        # artifacts (`doc/corpus-review-2026-08-19.md` §6, measured live). `_corpus_input_check`
        # below catches the resulting sha drift and refuses, which is the guard working; passing
        # the shard is what stops it firing on a corpus that is in fact present and correct.
        _cfg, records, deps_path = _corpus_inputs(
            argparse.Namespace(host=cfg.name, records="", deps="", shard=spec.shard))
        types, _cited = premise_universe(records, deps_path)
        rests = {n: premise_rest(n, pp, style=SOURCE, stmt_source=src)
                 for n, (pp, src) in types.items()}
        # S30: a sig-bearing shard's DISTRACTOR slots must carry the same suffix its gold slots
        # were baked with, from the same bytes — rendered gold-with-sig against distractors-without
        # would hand the model a gold/distractor separator worth more than the channel. The
        # manifest names the artifact by sha; a mismatch on disk is refused, not warned.
        sig_channel = (reader.manifest.extra or {}).get("sig_channel")
        # THE DUAL READOUT'S BOTH-WAYS REFUSAL, and it belongs HERE rather than in the model because
        # the split reads its marker out of `premise`, which every batch already carries — there is
        # no `slot_sig`-shaped tensor whose absence the model could notice. A dual-key model on a
        # marker-free shard trains perfectly happily: every slot takes the `no_sig` fallback, the
        # second half is one constant everywhere, and the arm reports a readout it never had.
        from scmd.model.scmd import TIERS as _TIERS
        if _TIERS[spec.model_tier].dual_key and not sig_channel:
            raise RunError(
                f"model_tier {spec.model_tier!r} splits the pointer key at a <sig> marker but shard "
                f"{spec.shard} carries no sig channel — every slot would take the fallback and the "
                "arm would be its own control wearing a wider key")
        if sig_channel:
            import hashlib

            from scmd.data.cli import sigkeys_path_for
            from scmd.data.premise import load_sig_suffixes
            # The family decides the BANK, not only the rendering: `cdepth` lives in a sibling
            # artifact. Resolving v1 for a cdepth shard would trip the sha guard below anyway, but
            # the right path is a better failure than a correct-looking one.
            sig_path = sigkeys_path_for(_cfg.corpus_root, sig_channel.get("family", ""))
            if not sig_path.is_file():
                raise RunError(f"shard {spec.shard} carries a sig channel but {sig_path} is "
                               "missing — the suffix source must be the artifact the build used")
            got_sha = hashlib.sha256(sig_path.read_bytes()).hexdigest()
            if got_sha != sig_channel["sigkeys_sha"]:
                raise RunError(
                    f"sigkeys artifact drift: shard {spec.shard} was built from sigkeys sha "
                    f"{sig_channel['sigkeys_sha'][:16]} but {sig_path} hashes {got_sha[:16]} — "
                    "distractor suffixes from different bytes than the gold slots is the "
                    "separability leak [S30] watches for")
            suffixes = load_sig_suffixes(sig_path, family=sig_channel["family"])
            rests = {n: r + suffixes.get(n, "") for n, r in rests.items()}
        pools = PremisePools.build(_modules_of(records, set(rests) | set(reader.decls)),
                                   drawable=set(rests))
        from scmd.tok.hf import LeanTokenizer
        tok = LeanTokenizer.from_artifact(spec.tokenizer)
        if _TIERS[spec.model_tier].dual_key:
            # THE ID IS TOKENIZER-SPECIFIC AND THE MODEL CANNOT CHECK IT — M3 does not import M4,
            # so `sig_split_id` reaches the config as a bare integer and nothing downstream of the
            # dataclass knows which artifact it was read from. 15848 is `▁<sig>` in ms16ks and an
            # ordinary token in ms16k/ms32k, so a mismatched pair splits every slot at an arbitrary
            # word and calls the result a channel. This is GAP-RUNS-016's shape: a run whose model
            # and shard disagree about what an id MEANS, caught at the one seam that sees both.
            want = int(_TIERS[spec.model_tier].sig_split_id)
            from scmd.tok.sigatoms import SIG_TOKEN
            # THE SPELLING IS THE METASPACE ONE, and looking up the bare form is a real trap rather
            # than a hypothetical: `premise_sig_suffix` writes " <sig> " with a LEADING SPACE (that
            # is what keeps it one token), so the vocabulary holds `▁<sig>` and `token_to_id("<sig>")`
            # returns None — which would make this guard refuse every correct pairing. Both spellings
            # are tried so the check survives an artifact built without Metaspace.
            got = tok.token_to_id("\u2581" + SIG_TOKEN)
            if got is None:
                got = tok.token_to_id(SIG_TOKEN)
            if got != want:
                raise RunError(
                    f"model_tier {spec.model_tier!r} splits at id {want} but tokenizer "
                    f"{spec.tokenizer!r} puts {SIG_TOKEN} at {got} — the split would land on some "
                    "other token and the second half would be text the model reports as structure")
        names, _collisions = _name_pool(cfg, tok, seed=spec.seed)
        # THE BM25 HARD NEGATIVES, AND THEIR ABSENCE FROM THIS CALL WAS A DEFECT. Until S32 this
        # constructor omitted `hard_by_decl`, so `ScmdDataset` defaulted it to `{}`, every example
        # drew `hard=()`, and `draw` redistributed the `retrieval_hard` tier's pre-registered 65%
        # share over `sibling` and `random` — working as designed and saying nothing. Measured over
        # 3,000 corpus_v2 targets at the curriculum endpoint: the assembler realises
        # `retrieval_hard` 0.6566 and the training loop realised 0.0000, with `sibling` 0.2431 ->
        # 0.7900. `[S8b]`'s tier-mix rows passed throughout because `cmd_assemble` computes them
        # and `cmd_assemble` passes the cache: the gate measured a path the run did not take.
        #
        # Absence stays TOLERATED — only corpus_v2's cache exists, so refusing here would block the
        # corpus_v3/v4 runs this repair exists to serve — but it is no longer silent: the
        # provenance travels into the run identity through `_corpus_input_check`.
        from scmd.data.inputs import load_hard_negatives
        hard_by_decl, _hard_why = load_hard_negatives(_cfg.data_root, shard=spec.shard)
        hard_by_decl, hard_drop = drop_undrawable_hard(hard_by_decl, set(rests), shard=spec.shard)
        # `ablation` DEFAULTS TO None AND THAT IS THE UNABLATED ARM — `scmd.eval.ablations.arm`
        # returns None for `headline` and `ScmdDataset` already reads None as "apply nothing".
        #
        # IT WAS NOT A PARAMETER AT ALL UNTIL 2026-09-08, WHICH IS WHY §9 HAS NEVER RUN. This is the
        # only production builder of a dataset over a real shard, so with no way to pass an arm, the
        # four wrappers in `scmd.data.ablate` and the whole of `scmd.eval.ablations` were reachable
        # from tests and from `scmd/eval/gate.py`'s random-init probe and from nowhere else. The
        # committed row says as much: `eval.ablation_arms_complete = 5` in `reports/S15-M7-eval.json`
        # is sourced "at protocol 'probe' with n=4 … from a MINTED tiny checkpoint". So no §9 arm —
        # including `deps_removed`, R1's control, the arm that decides whether the headline number
        # means anything — has ever been drawn against a trained model on the real corpus.
        #
        # `tokenizer=tok` is the other half. `ScmdDataset` passed a hard-coded `tokenizer=None` into
        # `apply`, and `OpaqueNames` and `DepsRemoved` both rewrite premise TEXT and need one; the
        # dataset now refuses those two rather than producing the unablated arm in their name.
        ds = ScmdDataset(reader, pools=pools, slot_tokens=build_slot_tokens(rests, tok),
                         deps_by_decl=load_deps(deps_path), names=names,
                         hard_by_decl=hard_by_decl, ablation=ablation, tokenizer=tok,
                         spec=EpochSpec(spec.seed, 0, spec.epochs), k_choices=k_choices)
        # The model tier decides the channels (see __init__). Derived, never a second config key.
        from scmd.model.scmd import TIERS
        mcfg = TIERS[spec.model_tier]
        dep_index = None
        sig_index = None
        if getattr(mcfg, "encoder_kind", "set") == "gnn_mp":
            from scmd.data.depgraph import load_dep_index
            dep_index = load_dep_index(deps_path)
        if getattr(mcfg, "sig_bag", False):
            from scmd.data.cli import sigkeys_path_for
            from scmd.data.depgraph import load_sig_index
            sig_path = sigkeys_path_for(_cfg.corpus_root)
            if not sig_path.is_file():
                raise RunError(f"model_tier {spec.model_tier} declares the sig-bag channel but "
                               f"{sig_path} is missing — run `make sigkeys-export` first")
            _vocab, sig_index = load_sig_index(sig_path, vocab_size=mcfg.sig_vocab)
        src = cls(ds, device=device, universe=cls.universe_for(cfg, spec, reader),
                  dep_index=dep_index, sig_index=sig_index,
                  vocab_size=int(reader.manifest.geometry.vocab_size), k_bucket=spec.k_bucket)
        #: On the record rather than in a log line: a run whose `retrieval_hard` tier was thinned,
        #: even by 0.02%, should be able to say so from its own `start` event.
        src.hard_drop = hard_drop
        return src

    @classmethod
    def _from_view(cls, cfg: HostConfig, spec: RunSpec, reader: Any, view: Mapping[str, Any], *,
                   device: str, ablation: Any, k_choices: Sequence[int] | None) -> ShardSource:
        """A v5d VIEW shard (plan D-1): BASE by database const_id, distractors from the shard's own
        universe sidecar (`scmd.data.view.universe`). Nothing is read from `records.jsonl` or
        `deps.jsonl` and nothing is joined by name, so corpus_v5c's FR-1 cannot occur: a row's gold
        travels in the shard (`gold.u16`), keyed by id.

        Refused here, not degraded: a model tier whose channel is indexed by premise NAME (the dual
        pointer key, the gnn_mp encoder, the sig bag). A view carries no such index, and those
        channels would silently read their fallback for every slot."""
        from scmd.data.dataset import EpochSpec, ScmdDataset
        from scmd.data.distractors import PremisePools
        from scmd.data.view import universe as U
        from scmd.model.scmd import TIERS

        mcfg = TIERS[spec.model_tier]
        for on, what in ((bool(getattr(mcfg, "dual_key", False)), "a dual pointer key"),
                         (getattr(mcfg, "encoder_kind", "set") == "gnn_mp", "the gnn_mp encoder"),
                         (bool(getattr(mcfg, "sig_bag", False)), "the sig-bag channel")):
            if on:
                raise RunError(f"model_tier {spec.model_tier!r} needs {what}, whose index is keyed "
                               f"by premise NAME; view shard {spec.shard} keys BASE by const_id and "
                               "carries no such index")
        root = cfg.shard_root / spec.shard
        uni = U.load(root, expect_database_id=view["database_id"])
        if view.get("universe_sha") and U.manifest_sha(root) != view["universe_sha"]:
            raise RunError(f"view shard {spec.shard}: its universe sidecar is not the one the build "
                           "wrote (manifest sha differs); distractors from other bytes than the gold "
                           "slots is the separability leak [S43d].gold_slot_universe_equal_frac gates")
        pools = PremisePools.build(uni.module_of, drawable=uni.drawable, namespace_of=uni.namespace_of)
        from scmd.data.names import NamePool
        from scmd.tok.hf import LeanTokenizer
        tok = LeanTokenizer.from_artifact(spec.tokenizer)
        if not uni.taken:
            raise RunError(f"view shard {spec.shard}: its universe carries no name table, and a slot "
                           "name pool built against nothing collides silently ([S7b].name_collision_max)")
        # against the DATABASE's own names: `env_names_v1.tsv` is v4.31's table and knows no FLT name
        names = NamePool.build(tok, size=65536, seed=spec.seed, taken=uni.taken)
        ds = ScmdDataset(reader, pools=pools, slot_tokens=uni.rests, deps_by_decl={}, names=names,
                         hard_by_decl={}, ablation=ablation, tokenizer=tok,
                         spec=EpochSpec(spec.seed, 0, spec.epochs), k_choices=k_choices)
        src = cls(ds, device=device, universe=cls.universe_for(cfg, spec, reader),
                  dep_index=None, sig_index=None,
                  vocab_size=int(reader.manifest.geometry.vocab_size), k_bucket=spec.k_bucket)
        src.hard_drop = {"n_dropped": 0, "view": "no retrieval_hard cache exists for a view: the "
                         "tier's share redistributes over sibling and random, and says so here"}
        return src

    @classmethod
    def _from_view_v5e(cls, cfg: HostConfig, spec: RunSpec, *, device: str, ablation: Any,
                       k_choices: Sequence[int] | None) -> Any:
        """A corpus v5e view (`scmd-view/2`): assembled per load into the model tier's D7 arm by
        the view's own assembly. Every refusal (`scmd.train.v5e.V5eError`) reaches the caller as a
        `RunError`, so `main` prints it without a traceback."""
        from scmd.train import v5e as v5e_mod

        try:
            return v5e_mod.V5eSource.from_host(cfg, spec, device=device, ablation=ablation,
                                               k_choices=k_choices)
        except v5e_mod.V5eError as exc:
            raise RunError(f"data.shard {spec.shard!r}: {exc}") from exc

    @classmethod
    def _from_view_dv(cls, cfg: HostConfig, spec: RunSpec, *, device: str,
                      k_choices: Sequence[int] | None) -> Any:
        """A6's view, read by `scmd.train.dv_source.DvSource`; every refusal as a `RunError`."""
        from scmd.train import dv_source as dv_mod

        try:
            return dv_mod.DvSource.from_host(cfg, spec, device=device, k_choices=k_choices)
        except dv_mod.V5eError as exc:
            raise RunError(f"data.shard {spec.shard!r}: {exc}") from exc

    @staticmethod
    def universe_for(cfg: HostConfig, spec: RunSpec, reader: Any) -> tuple[int, ...] | None:
        """`data.split` -> the shard rows that are TRAIN-side in EVERY named split. GAP-RUNS-004.

        `None` when `data.split` is empty, which is what `configs/base.toml` ships and what every
        synthetic and smoke tier keeps — the whole shard, unchanged.

        `split_indices` is CALLED rather than reimplemented, so the positional scan over
        `reader.decls` (nine duplicate names in corpus_v2, and `{name: index}` is therefore always
        wrong here) has one definition. The intersection is the point: `[S17]` scores one checkpoint
        on `file`, `temporal` and `novel_premises`, so holding out `file` alone leaves
        `novel_premises` test rows in training and condition 3 goes on measuring nothing.
        """
        if not spec.split_names:
            return None
        if (reader.manifest.extra or {}).get("view"):
            # a v5d view: train rows by const_id (`scmd.data.view.splits`), never through decls.txt
            from scmd.data.view.splits import train_rows
            try:
                rows = train_rows(cfg.shard_root / spec.shard, spec.split_names)
            except (OSError, ValueError) as exc:
                raise RunError(f"view shard {spec.shard}: {exc}") from exc
            if not rows:
                raise RunError(f"data.split = {spec.split!r} selects 0 of {len(reader)} view rows")
            return rows
        from scmd.data.splits import load_assignment, split_indices

        rows = split_indices(reader.decls, load_assignment(cfg.shard_root / spec.shard),
                             side="train", splits=spec.split_names)
        if not rows:
            raise RunError(
                f"data.split = {spec.split!r} selects 0 of {len(reader.decls)} shard rows. A run "
                "that trains on nothing is the failure this check exists for — verify the split "
                "names against `splits.json`'s own assignment keys.")
        return rows


# ══ provenance ═══════════════════════════════════════════════════════════════════════════════════
#: A hard-negative cache is refused outright above this fraction of undrawable entries. The RULE is
#: pre-registered here rather than the value being fitted: below the bound is boundary drift, which
#: is expected and is dropped with a count; above it the cache is for a different corpus entirely
#: and silently thinning 1-in-100 of the `retrieval_hard` tier would be a mixture change nobody
#: declared. Measured when this was written: corpus_v2 0.0000%, corpus_v3 0.0236% — 42x headroom.
HARD_UNDRAWABLE_MAX: Final[float] = 0.01


def drop_undrawable_hard(hard_by_decl: Mapping[str, Sequence[str]], drawable: set[str], *,
                         shard: str = "") -> tuple[dict[str, list[str]], dict[str, Any]]:
    """Remove BM25 hard negatives that are not in this shard's premise universe. Counts the loss.

    WHY THIS IS NEEDED AT ALL, and it is not a defect in the cache. Only corpus_v2's
    `hard_negatives.json` exists, and `from_host` deliberately tolerates its absence-of-a-successor
    so corpus_v3/v4 runs are not blocked. But a hard negative is a SLOT, and a slot must be
    renderable: `sample_distractors` returns names from this map unfiltered, and `assemble` then
    raises `DistractorError` on the first one with no token sequence.

    THE CAUSE IS THE AMBIENT BOUNDARY, WHICH IS THE POINT OF `ambient_version`. corpus_v3 widened
    it — `Batteries.*` and 65 further libraries moved from ambient `A` into the premise universe —
    and a widening MOVES NAMES BOTH WAYS: v3's universe is larger (158,326 against 100,853) and yet
    2,911 corpus_v2 hard-negative entries are no longer premises in it. A premise that becomes
    ambient is free, never occupies a `BASE` slot, and therefore has no rendering. So the cache is
    correct for the corpus it was built against and simply names things that are not premises here.

    MEASURED, over the whole 12,340,928-entry cache: corpus_v2 drops **0** — this is inert for
    every run made so far — and corpus_v3 drops **2,911 (0.0236%)** across 2,268 decls (1.18%).
    Left in place, that killed a corpus_v3 run at roughly one micro-batch in 30.

    IT IS A DROP AND NOT A REFUSAL, up to `HARD_UNDRAWABLE_MAX`. The alternative — refuse — blocks
    exactly the runs the tolerated-absence comment above exists to serve, and 0.02% of one tier's
    candidates is far below anything `[S8b]`'s realised mixture could see. Past the bound the
    reading flips: that is not boundary drift but the wrong artifact, and thinning `retrieval_hard`
    by 1-in-100 without saying so is the kind of silent mixture change GAP-M5-013 is about.
    """
    total = sum(len(v) for v in hard_by_decl.values())
    out: dict[str, list[str]] = {}
    dropped = 0
    decls_hit = 0
    for decl, names in hard_by_decl.items():
        keep = [n for n in names if n in drawable]
        if len(keep) != len(names):
            dropped += len(names) - len(keep)
            decls_hit += 1
        out[decl] = keep
    frac = (dropped / total) if total else 0.0
    if frac > HARD_UNDRAWABLE_MAX:
        raise RunError(
            f"{dropped} of {total} BM25 hard negatives ({frac:.4%}) are not in the premise universe of "
            f"shard {shard!r}, above the {HARD_UNDRAWABLE_MAX:.0%} bound. A few tenths of a "
            "percent is ambient-boundary drift and is dropped; this much means the cache was built "
            "against a different corpus, and silently thinning the `retrieval_hard` tier by that "
            "much is a mixture change nobody declared. Rebuild `hard_negatives.json` against this "
            "shard's premise universe.")
    return out, {"total": total, "dropped": dropped, "decls_affected": decls_hit,
                 "fraction": round(frac, 8), "bound": HARD_UNDRAWABLE_MAX}


def shard_identity(cfg: HostConfig, spec: RunSpec, *, gate: bool = False) -> dict[str, Any]:
    """`corpus_id` and `shard_manifest_sha` — and the `n_examples` and corpus-input cross-checks.

    The checks are the interesting half. `data.n_examples` is DECLARED in the config so it lands
    inside `config_hash` and therefore inside every checkpoint; the manifest is what actually ships.
    A mismatch means the corpus was rebuilt under a run whose `steps_per_epoch` was derived from the
    old count, which is a silently different schedule — and 192,836 against 182,250 is a 5.83%
    difference in wall clock that nothing downstream would query.

    THE SECOND CHECK IS THE CORPUS ITSELF, AND `n_examples` IS NOT A PROXY FOR IT.
    `ShardSource.from_host` reads `records.jsonl` and `deps.jsonl` LIVE — `premise_universe` for
    every slot's text, `_modules_of` for the distractor pools, `load_deps` for the gold sets — so
    the artifacts on disk decide what the model trains on at every epoch, not just what the shard
    baked. A `deps.jsonl` that gains one entry for one theorem and loses one from another leaves
    `n_examples` exactly fixed while moving the labels of two examples, and until `deps_sha` entered
    `corpus_id` (`scmd.data.build.build_config_of`) NOTHING compared them: `corpus_id` was equal,
    `shard_manifest_sha` was equal, `config_hash` was equal, and `ProvenanceDrift` compares an id
    that did not move. §9's "the two arms saw the same data" reduces to exactly this comparison, and
    the arms run days apart.

    THE THREE CASES FOLLOW `git_dirty`'s DOCTRINE (`build_provenance`): recorded for every run,
    refused for the one whose whole value is attributability.

      present and equal   -> proceed, and the digests are returned beside `corpus_id`
      present and DIFFER  -> `RunError`, gate or not. There is no honest reading of this one.
      ABSENT              -> recorded, and refused only for a gate run. Every shard built before
                             this change has no `deps_sha` in its manifest, corpus_v2 included, so
                             refusing outright would stop `configs/pilot40m.toml` from running on
                             the day this landed — a guard that blocks the shipped config on day one
                             is a guard that gets reverted.

    `gate` is passed by the caller rather than read off `spec`, because `--gate` is not in the spec
    (`build_runner` computes `gate or spec.gate`) and `configs/base.toml` declares `gate = false`.

    WHAT THIS DOES NOT DO, stated because the neighbouring claim is easy to assume: the digests are
    RETURNED but not written into the run row — `build_provenance` reads only `corpus_id` and
    `shard_manifest_sha` from here. So each arm is checked against the corpus on disk at its own
    start, and the CROSS-ARM assertion (§9's "the two arms saw the same data", which needs both
    arms' digests compared at verdict time in `metrics.decide_comparison`) is not delivered by this
    function. Per-run agreement is not the matched-pair claim; it is what makes it obtainable.
    """
    if spec.source == "synthetic":
        digest = sha256_obj({"synthetic": True, "n": spec.n_examples, "seed": spec.seed,
                             "model_tier": spec.model_tier})
        return {"corpus_id": f"synthetic:{digest[:16]}",
                "shard_manifest_sha": f"synthetic:{digest[:16]}", "n_examples": spec.n_examples}
    from scmd.train import v5e as v5e_mod

    if spec.source == "tree":
        # code-tree training: the view's identity plus the sidecar's, `corpus_id` folding both
        # (`scmd.train.tree.identity`).
        from scmd.train import tree as tree_mod

        try:
            return tree_mod.identity(cfg, spec, gate=gate)
        except tree_mod.TreeError as exc:
            raise RunError(f"data.tree_sidecar {spec.tree_sidecar!r}: {exc}") from exc
    if v5e_mod.is_view_v5e(cfg.shard_root / spec.shard):
        # corpus v5e: `corpus_id` is the `view_id` (database, tokenizer, spec and view code), the
        # trainable count is keyed by const id through the view's `assignment_by_id`, and the
        # config's `data.view_id` must be the manifest's (CF-34). See `scmd.train.v5e.identity`.
        try:
            return v5e_mod.identity(cfg, spec, gate=gate)
        except v5e_mod.V5eError as exc:
            raise RunError(f"data.shard {spec.shard!r}: {exc}") from exc
    manifest = cfg.shard_root / spec.shard / "manifest.json"
    if not manifest.is_file():
        raise RunError(f"no shard manifest at {manifest}. Run `make shards` on node1, or use "
                       "data.source = 'synthetic' for a run that claims nothing about the corpus.")
    meta = json.loads(manifest.read_text(encoding="utf-8"))
    n = int(meta["n_examples"])
    ident: dict[str, Any] = {"corpus_id": str(meta["corpus_id"]),
                             "shard_manifest_sha": sha256_file(manifest), "n_examples": n,
                             "shard_n_examples": n, "split": spec.split}
    # **`data.n_examples` IS COMPARED AGAINST THE TRAINABLE COUNT, NOT THE SHARD'S.** With a split
    # declared, the run draws from the three-way train-side intersection, so the shard's own
    # `n_examples` is no longer the denominator of `steps_per_epoch` — comparing against it would
    # refuse every split run, and comparing against nothing would let a mis-declared count run a
    # schedule for a corpus size that does not exist. `splits.json` therefore becomes a live input
    # deciding what the model trains on, and its sha joins the identity: it is not in `corpus_id`
    # (`scmd.data.build.build_config_of` predates the split) so nothing else would ever compare it,
    # and a re-partition with the same row COUNT would otherwise be invisible to resume.
    if spec.split_names:
        splits_json = cfg.shard_root / spec.shard / "splits.json"
        if not splits_json.is_file():
            raise RunError(
                f"data.split = {spec.split!r} but there is no {splits_json}. It is written beside "
                "the shard by `scmd.data.cli build`; a shard without one cannot be held out from.")
        ident["splits_sha"] = sha256_file(splits_json)
    v5d_view = (meta.get("extra") or {}).get("view") or {}
    if spec.view_id and spec.view_id != v5d_view.get("view_id"):
        raise RunError(f"data.view_id {spec.view_id[:16]}… is not shard {spec.shard!r}'s view_id "
                       f"{str(v5d_view.get('view_id'))[:16]}… (CF-34)")
    if spec.split_names and (meta.get("extra") or {}).get("view"):
        # a v5d view counts its train rows by const_id, not through decls.txt (`scmd.data.view.splits`)
        from scmd.data.view.splits import train_rows
        try:
            n = len(train_rows(cfg.shard_root / spec.shard, spec.split_names))
        except (OSError, ValueError) as exc:
            raise RunError(f"{manifest}: {exc}") from exc
        ident["n_examples"] = n
    elif spec.split_names:
        # `decls.txt` and `splits.json` ARE the two inputs, read directly rather than through a
        # `ShardReader`: this runs before any array is opened, and a provenance check that has to
        # memory-map 192,836 x 64 x 80 int32 to count rows is a check that gets skipped. Same
        # positional scan (`split_indices`) as the loop's, so the count and the universe cannot
        # disagree — `test_the_identity_count_is_the_universe_the_loop_will_train_on` asserts it.
        from scmd.data.splits import load_assignment, split_indices

        decls_txt = cfg.shard_root / spec.shard / "decls.txt"
        if not decls_txt.is_file():
            raise RunError(f"data.split = {spec.split!r} but there is no {decls_txt}, so there is "
                           "no row -> declaration map to partition.")
        decls = decls_txt.read_text(encoding="utf-8").split("\n")[:-1]
        # THE SHARD'S OWN CONSISTENCY IS CHECKED FIRST, and it has to be, because the config's
        # `n_examples` is about to be compared against the TRAINABLE count instead of the manifest's.
        # Without this a corpus rebuild that moves the shard's row count would go unnoticed whenever
        # the partition happened to still yield the declared number — the exact check this whole
        # function exists for, disabled by the split that was supposed to be orthogonal to it.
        if len(decls) != int(meta["n_examples"]):
            raise RunError(
                f"{manifest} declares {meta['n_examples']} examples and {decls_txt} lists "
                f"{len(decls)} declarations. Refusing: the shard disagrees with itself, so nothing "
                "derived from either number can be trusted. Rebuild it (`make shards`).")
        n = len(split_indices(decls, load_assignment(cfg.shard_root / spec.shard),
                              side="train", splits=spec.split_names))
        ident["n_examples"] = n
    if n != spec.n_examples:
        held = "" if not spec.split_names else (
            f" (the shard ships {ident['shard_n_examples']}; data.split = {spec.split!r} holds out "
            f"{ident['shard_n_examples'] - n})")
        raise RunError(
            f"{manifest} yields {n} trainable examples{held} and the config declares "
            f"{spec.n_examples}. Refusing: "
            f"steps_per_epoch is ceil(n / {spec.effective_batch}), so continuing would run "
            f"{spec.steps_per_epoch} steps per epoch over a corpus that needs "
            f"{-(-n // spec.effective_batch)}. Update data.n_examples in the same commit that "
            "records why the corpus moved.")
    ident.update(_corpus_input_check(cfg, meta, manifest, gate=gate))
    return ident


def _bank_for(cfg: HostConfig, manifest: Path) -> Path | None:
    """The hypothesis bank THIS shard was built from, by sha, falling back to the versioned one.

    `hypo_bank_path` spells one versioned directory, and corpus_v3's bank is not in it — the sweep
    writes `v3d/hypo/hypo.jsonl` and `corpus/hypo_v1/hypo.jsonl` is corpus_v2's, dated 2026-08-01.
    So the drift check would compare corpus_v3's recorded `hyp_bank_sha` against corpus_v2's bytes
    and refuse. Same defect as the other two inputs, third artifact.
    """
    from scmd.data.cli import hypo_bank_path  # noqa: PLC2701
    from scmd.data.inputs import InputResolutionError, resolve_corpus_inputs

    try:
        got = resolve_corpus_inputs(Path(cfg.corpus_root), shard_dir=manifest.parent,
                                    want_hyp_bank=True, missing_sha="versioned")
    except InputResolutionError:
        return hypo_bank_path(cfg)
    return got.hyp_bank


def _corpus_input_check(cfg: HostConfig, meta: Mapping[str, Any], manifest: Path, *,
                        gate: bool) -> dict[str, Any]:
    """Re-hash the artifacts this host now holds and compare against what the shard recorded.

    Resolved through `scmd.data.cli._corpus_inputs` rather than by spelling the versioned directory
    names here: they live in `scmd.lean.corpus`, `scmd.train` must not import `scmd.lean` (M5 -> M1
    inverts the module DAG), and a literal `deps_v3` in this file is the copy WR-21 was about.
    `ShardSource.from_host` takes the same route for the same reason.
    """
    view = (meta.get("extra") or {}).get("view")
    if view:
        # A v5d VIEW reads no live corpus artifact: its gold travels in the shard and its slots in
        # the universe sidecar. What it reads live is that sidecar, so that is what is compared.
        from scmd.data.view import universe as U
        want_u = view.get("universe_sha")
        if not want_u:
            if gate:
                raise RunError(f"{manifest} is a view that records no universe sha, so this gate run "
                               "cannot show its distractor slots are the bytes the build wrote")
            return {"corpus_inputs": "unrecorded", "view_id": view.get("view_id"),
                    "database_id": view.get("database_id")}
        try:
            got_u = U.manifest_sha(manifest.parent)
        except OSError as exc:
            raise RunError(f"{manifest} is a view and its universe sidecar is unreadable: {exc}") from exc
        if got_u != want_u:
            raise RunError(f"{manifest}: the universe sidecar on disk ({got_u[:16]}) is not the one "
                           f"the view was built with ({want_u[:16]}). Refusing: distractor slots from "
                           "other bytes than the gold slots is the leak "
                           "[S43d].gold_slot_universe_equal_frac gates. Rebuild the view.")
        return {"corpus_inputs": "verified", "view_id": view.get("view_id"),
                "database_id": view.get("database_id"), "universe_sha": want_u}
    want = {k: v for k, v in (meta.get("extra") or {}).items()
            if k in ("records_sha", "deps_sha", "hyp_bank_sha")}
    if not want:
        # A pre-contract shard, corpus_v2 included. Decided BEFORE the artifacts are touched: a
        # scratch run on a laptop with no `$data_root` must not be made to hash a corpus it does not
        # have in order to learn that the shard recorded nothing about it.
        if gate:
            raise RunError(
                f"{manifest} records no corpus input digests, so this gate run cannot show that "
                f"its corpus is the one the shard was built from. `deps.jsonl` and `records.jsonl` "
                f"are read live at every epoch, so a rebuild since the shard was written would "
                f"change the labels with `corpus_id`, `shard_manifest_sha` and `config_hash` all "
                f"unchanged. Rebuild the shard (`make shards`) so its manifest carries them, or "
                f"drop --gate for a run that claims nothing about §9's matched pair.")
        return {"corpus_inputs": "unrecorded"}

    import argparse as _argparse

    from scmd.data.build import corpus_input_shas
    from scmd.data.cli import _corpus_inputs  # noqa: PLC2701

    # A1: resolved AGAINST THIS SHARD, whose directory is the manifest's parent. Before that the
    # comparison was structurally unable to pass for any corpus but the one `ARTIFACT_DIRS` names:
    # it hashed corpus_v2's artifacts and compared them to corpus_v3's recorded digests, so the
    # refusal below fired on a correct host. The check is unchanged; only what it hashes moved.
    try:
        _c, records, deps_path = _corpus_inputs(
            _argparse.Namespace(host=cfg.name, records="", deps="", shard=manifest.parent.name))
    except SystemExit as exc:
        raise RunError(f"cannot resolve the corpus inputs this shard names: {exc}") from exc

    bank = _bank_for(cfg, manifest) if "hyp_bank_sha" in want else None
    live = corpus_input_shas(records=records, deps=deps_path, hyp_bank=bank)

    drift = {k: (want[k], live.get(k, "<absent>")) for k in want if want[k] != live.get(k)}
    if drift:
        rows = "; ".join(f"{k}: shard {a[:16]} != host {b[:16]}"
                         for k, (a, b) in sorted(drift.items()))
        raise RunError(
            f"{manifest} was built from different corpus bytes than this host now holds — {rows}. "
            f"Refusing: `premise_universe` and `load_deps` are read live at every epoch, so this "
            f"run's slots and gold sets would come from the files on disk while `corpus_id`, "
            f"`shard_manifest_sha` and `config_hash` all describe the corpus the shard was built "
            f"from. Rebuild the shard (`make shards`), or restore the artifacts the manifest names.")
    # S32: what the run will actually draw distractors FROM, recorded beside what it reads them
    # from. Not a refusal — see `load_hard_negatives` — but a fact the record now carries, because
    # a run trained with `retrieval_hard` at 0.0000 and one trained at 0.6566 are different
    # experiments and nothing distinguished them.
    from scmd.data.inputs import load_hard_negatives

    # The shard NAME is the manifest's parent directory — the same derivation `_corpus_inputs`
    # is given above, and the only one available here: this function takes a manifest, not a
    # `RunSpec`.
    _hard, hard_why = load_hard_negatives(cfg.data_root, shard=manifest.parent.name)
    return {"corpus_inputs": "verified", "hard_negatives": hard_why, **want}


def tokenizer_identity(spec: RunSpec, cfg: HostConfig) -> str:
    """`<key>:<sha16>` of the artifact's bytes. The path comes from `scmd.tok.artifacts`, not from
    a second spelling here — WR-21 is what a second copy of an artifact path costs."""
    from scmd.tok.artifacts import artifact_path

    if spec.tokenizer == "cst2k":
        # corpus v5e's tokenizer is not an HF artifact under `ARTIFACTS`: its identity is the
        # card's `tokenizer_id`, re-derived from the artifact's files (`scmd.tok.cst.tokenizer`) —
        # of the artifact the VIEW names (`[tokenizer] artifact`; a v6 view names `cst2k_v6`), the
        # one `v5e.contract` checks the shard against. A synthetic source reads no view and names
        # the committed default (V02-01: every v6 run recorded v5e's `cst2k` here).
        from scmd.train import v5e as v5e_mod

        art = None
        if spec.source != "synthetic":
            root = Path(cfg.shard_root) / spec.shard
            if not v5e_mod.is_view_v5e(root):
                raise RunError(f"data.tokenizer = 'cst2k' and data.shard {spec.shard!r} is not an "
                               f"{v5e_mod.VIEW_FORMAT} view: a cst2k run's tokenizer is the "
                               "artifact its view names")
            art = v5e_mod.view_spec(v5e_mod.read_manifest(root)).tokenizer_artifact
        return f"cst2k:{v5e_mod.repo_cst2k_id(art)[:16]}"
    try:
        art = artifact_path(spec.tokenizer)
    except KeyError as exc:
        raise RunError(str(exc)) from exc
    if not art.is_file():
        raise RunError(f"no tokenizer artifact at {art}; data.tokenizer must name a committed one")
    return f"{spec.tokenizer}:{tokenizer_id_of(art)[:16]}"


def check_shard_vocab_contract(spec: RunSpec, cfg: HostConfig, model_cfg: Any) -> dict[str, Any]:
    """Refuse a run whose tokenizer or model vocabulary is not the shard's. GAP-RUNS-016.

    `scmd.common.ids.tokenizer_id`'s docstring promised this from the start — *"loading a shard
    whose `tokenizer_id` differs from the live tokenizer is a hard error"* — and nothing enforced it:
    `ShardGeometry.assert_current` compares every geometry field EXCEPT `vocab_size` (it builds the
    expected geometry from the shard's own), and `ShardSource.from_host` never read
    `manifest.tokenizer_id`. So `configs/main150m.toml` (`tokenizer = "ms32k"`, MAIN vocab 32,768)
    trained for 263,800 steps on ms16k-encoded corpus_v2 (vocab 16,384), whose pointer labels are
    `16384 + slot`, and read every one of them as an ordinary token — `ptr_frac_gold = 0.0` for the
    whole run. Two facts, both checked here, before the lease and before the store row exists:

      · the shard's `tokenizer_id` is the run tokenizer's (name AND bytes — a re-trained artifact
        under the same key would slip a name check);
      · the shard's `geometry.vocab_size` is the MODEL's `vocab_size`, which is where the pointer
        offset `V + slot` is read from at input (`split_ptr_in_ids`) and output (the joint head).

    Synthetic sources build their own ids from `model_cfg` and have no manifest; they are skipped.
    Returns what it checked so provenance can carry it.
    """
    if spec.source == "synthetic":
        return {"checked": False, "reason": "synthetic source"}
    from scmd.train import v5e as v5e_mod

    root = Path(cfg.shard_root) / spec.shard
    if v5e_mod.is_view_v5e(root):
        # corpus v5e: the two meanings `vocab_size` carried here split. The tokenizer half compares
        # the shard's cst2k (its `tokenizer_id`, and its V inside the model's V_tok); the pointer
        # half is the model's V_out = V_tok + n_core, which the source's assembly is built at and
        # checked equal to (`V5eSource._check_layout`) once the arm's core list is resolved.
        man = v5e_mod.read_manifest(root) or {}
        try:
            v5e_mod.check_view_id(spec.view_id, man, shard=spec.shard)
        except v5e_mod.V5eError as exc:
            raise RunError(f"data.shard {spec.shard!r}: {exc}") from exc
        if getattr(model_cfg, "dv", False):
            # A6 (X-083, WP-E3): the DV run contract — |D|, no index pool, the dynamic tokenizer
            # by the view's artifact, R13/R14 — and a DV tier on a non-DV view is refused there.
            from scmd.train.dv_source import dv_contract

            info, problems = dv_contract(man, model_cfg, tokenizer_key=spec.tokenizer,
                                         tier_label=spec.model_tier)
            if problems:
                raise RunError("REFUSED — the run and its A6 view disagree: " + " · ".join(problems))
            return {"checked": True, **info}
        info, problems = v5e_mod.contract(man, model_cfg, tokenizer_key=spec.tokenizer,
                                          tier_label=spec.model_tier)
        if problems:
            raise RunError("REFUSED — the run and its v5e view disagree: " + " · ".join(problems))
        return {"checked": True, **info}
    if getattr(model_cfg, "dv", False):
        raise RunError(f"model tier {spec.model_tier!r} is a DV tier (A6) and data.shard "
                       f"{spec.shard!r} is not an {v5e_mod.VIEW_FORMAT} view: A6 reads its own "
                       "view only (scmd.train.dv_source)")
    if int(getattr(model_cfg, "index_pool", 0) or 0) and (root / "manifest.json").is_file():
        raise RunError(
            f"model tier {spec.model_tier!r} is a corpus v5e tier (index tokens, roles, slot "
            f"handles) and data.shard {spec.shard!r} is not an {v5e_mod.VIEW_FORMAT} view: its "
            "batches carry no handles, which the model refuses, and its ids are another layout")
    from scmd.data.shard import ShardError, vocab_contract

    try:
        info, problems = vocab_contract(Path(cfg.shard_root) / spec.shard,
                                        tokenizer_key=spec.tokenizer,
                                        model_vocab_size=int(model_cfg.vocab_size),
                                        tier_label=spec.model_tier,
                                        model_target_pointers=bool(
                                            getattr(model_cfg, "target_pointers", False)))
    except ShardError as exc:
        raise RunError(f"data.shard {spec.shard!r}: {exc}") from exc
    if problems:
        raise RunError(
            "REFUSED — the run and its shard disagree about the vocabulary (GAP-RUNS-016, "
            "reports/gaps/S18.json): " + " · ".join(problems) + ". Either re-encode the shard with "
            "the run's tokenizer (`make shards`, a new corpus_id) or point the run at a tier and "
            "tokenizer that match the shard. `s18-main150m` trained 3.96 days this way and never saw "
            "a pointer label; this check exists so no run does it again.")
    return {"checked": True, **info}


def build_provenance(spec: RunSpec, cfg: HostConfig, *, run_id: str = "",
                     n_params: int = 0, gpu_name: str = "", gate: bool = False,
                     stamp: str | None = None) -> metrics_mod.RunProvenance:
    """Everything §9's comparison rests on, captured before the first step.

    `git_dirty` is RECORDED for every run and REFUSED only for a gate one (`metrics.open_run`): a
    scratch run from a dirty tree is normal and honest, and a gate number from one is attributable to
    nothing.
    """
    repo = repo_root()
    sha = git_sha(repo)
    dirty = git_dirty(repo)
    ident = shard_identity(cfg, spec, gate=gate)
    cfg_hash = spec.config_hash()
    rid = run_id or make_run_id(
        tier=spec.tier, arm=spec.arm,
        stamp=stamp or time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()),
        git8=sha if sha != "unknown" else "nogit000", cfg8=cfg_hash)
    notes = "" if spec.gpu_name else ("hardware.gpu_name is unset: the MFU in this run is "
                                      "arithmetic, not a §2.2 measurement of a card")
    if ident.get("splits_sha"):
        # WPM-069 (WP-O): the held-out partition this run trained against, by its bytes, in the run
        # row itself — `RunProvenance` has no column for it, and a scored read must name it
        notes = "; ".join(x for x in (notes, f"splits_sha256={ident['splits_sha']}") if x)
    return metrics_mod.RunProvenance(
        run_id=rid, arm=spec.arm, tier=spec.tier, corpus_id=ident["corpus_id"],
        config_hash=cfg_hash, tokenizer_id=tokenizer_identity(spec, cfg),
        shard_manifest_sha=ident["shard_manifest_sha"], git_sha=sha, git_dirty=dirty,
        host=cfg.name, clip_norm=spec.clip_norm, n_params=int(n_params), pid=os.getpid(),
        gpu_name=gpu_name or spec.gpu_name, notes=notes)


# ══ the run ══════════════════════════════════════════════════════════════════════════════════════
def cuda_memory_peaks(device: str = "cuda") -> dict[str, float]:
    """The CUDA caching allocator's two high-water marks and the card's size, in GB (2026-10-28).

    `vram_peak_gb` (the step rows) is `max_memory_allocated`: the tensors the run held. What a card
    runs OUT of is the allocator's RESERVE, which grows past it with every bucket shape whose blocks do
    not fit the cache — on top's RTX 5080s the first v6 trunks held 13.8 / 15.2 GB of 16.3 against
    allocated peaks of 10.3 / 9.8 (the V6b specialist's FINDING addendum). Recorded as `vram` EVENTS,
    not a step column: a new step column is a metric-schema bump every existing store would refuse."""
    import torch

    idx = torch.device(str(device)).index
    dev = torch.cuda.current_device() if idx is None else idx      # "cuda:N" reads card N, not the default
    return {"allocated_peak_gb": round(torch.cuda.max_memory_allocated(dev) / 1e9, 3),
            "reserved_peak_gb": round(torch.cuda.max_memory_reserved(dev) / 1e9, 3),
            "card_total_gb": round(torch.cuda.get_device_properties(dev).total_memory / 1e9, 3)}


@dataclass
class Runner:
    """Model + trainer + store + lease + supervisor, wired in the order each one must come.

    The order is not incidental. The lease is taken FIRST, before the model exists: allocating 11 GB
    and then discovering the card is busy costs the run that legitimately holds it an OOM. The store
    row is opened before the first step, because a run that crashed in its first minute must still be
    a row somebody can find. And the supervisor starts last, because a heartbeat for a run that has
    not been registered has nothing to write against.
    """

    spec: RunSpec
    host: HostConfig
    store: metrics_mod.MetricStore
    handle: metrics_mod.RunHandle
    trainer: Any
    source: Any
    paths: RunPaths
    flops: FlopCount
    device: str
    lease: Any = None
    #: The config `flops` was computed from (the matched-AR twin for the AR arm). With it, a step's
    #: FLOPs are counted at each batch's own premise axis when the source reports one
    #: (`drain_shapes`: a K-bucketed batch's `K` is its bucket, not `k_max`).
    flops_cfg: Any = None
    supervisor: Any = None
    t0: float = field(default_factory=time.time)
    n_logged: int = 0
    n_skipped: int = 0
    #: GAP-RUNS-016's in-loop half. The pre-lease contract catches a vocabulary MISMATCH; this
    #: catches the same blindness arriving any other way — a shard whose labels are broken, an
    #: objective that stops counting, a future geometry drift — by refusing when the first
    #: `PTR_GUARD_STEPS` logged steps of a real-shard run carry ZERO gold pointer labels. The
    #: pilot's measured rate is 0.0059 with all 265,297 steps nonzero, so 50 consecutive zeros is
    #: not a tail event; `s18-main150m` read 0.0 at step 1 and nothing was watching.
    ptr_gold_seen: int = 0
    ptr_gold_max: float = 0.0
    ptr_guard_done: bool = False
    #: `scmd.eval.inloop.InLoopEval`, or None when `[eval]` is absent/disabled or the source is
    #: synthetic. Built once in `build_runner`, so a broken design fails before the lease is worth
    #: holding rather than at the first cadence hit hours in.
    evaluator: Any = None
    n_evals: int = 0
    #: V-C3a (`ScmdConfig.slot_graph`): `scmd.train.slot_graph_probe.MgraphProbe` over a fixed
    #: train-row batch, or None for every other model. Read at the run's start (an empty graph is
    #: refused), at step 0 and at `[eval].every_steps` (`_maybe_mgraph`).
    mgraph_probe: Any = None
    mgraph_started: bool = False
    #: 2026-10-28: dynamo's silent fallbacks (a frame past its recompile budget runs eager; eager flex
    #: is the unfused reference) recorded as run events — `scmd.train.compile_watch`; None when the
    #: run does not compile
    compile_watch: Any = None
    #: V6 `[curriculum]`, heldout mode: the `curriculum_metric_missing` event is written once.
    curriculum_missing_warned: bool = False

    @property
    def run_id(self) -> str:
        return self.handle.run_id

    # ── one step's record ────────────────────────────────────────────────────────────────────────
    def _vram_peak_gb(self) -> float | None:
        """The run's high-water mark, NOT this step's — and deliberately not reset per step.

        §5.4's "peak VRAM" is a property of the run, and the peak often falls outside a step: a
        checkpoint save, an eval, or the moment an intruder's allocation forces a cache flush. A
        per-step reset would report a series whose maximum is smaller than the number the card
        actually reached, which is the only number that matters on a 24 GB budget at `Lp = 80`.
        """
        if not str(self.device).startswith("cuda"):        # "cuda" or "cuda:N": never a silent skip
            return None
        import torch
        return torch.cuda.max_memory_allocated(self.device) / 1e9

    def _vram_event(self, at: str) -> None:
        """A `vram` event (`cuda_memory_peaks` + the step and the occasion): after each held-out read, each
        checkpoint and the end of each `fit`. Nothing on a CPU run."""
        if not str(self.device).startswith("cuda"):        # "cuda" or "cuda:N" (the specialist's review)
            return
        self.handle.event("vram", {**cuda_memory_peaks(str(self.device)), "step": int(self.trainer.step),
                                   "at": at})

    def step_row(self, out: Any) -> metrics_mod.StepRow:
        """`StepOutcome` -> `StepRow`, with the FLOP count scaled to the EXAMPLES THIS STEP CARRIED.

        See the module docstring: `Trainer._log` uses a constant `flops_per_step`, and the short
        final step of every epoch (4 examples of 64 at `corpus_v2`) would then report `mfu ≈ 6` and
        raise. Scaling by `out.n_examples` makes the ratio correct rather than merely legal, and it
        is the one line that stops a 100-epoch run dying at step 3,014 (GAP-M5-005).
        """
        step_s = max(out.step_ms / 1e3, 1e-9)
        per_example, tokens_per = self._per_example_cost()
        tokens = out.n_examples * tokens_per
        return metrics_mod.StepRow(
            step=out.step, epoch=out.epoch, wall_s=time.time() - self.t0, loss=out.loss,
            loss_by_t=list(out.loss_by_t),
            grad_norm_preclip=out.grad_norm_preclip, grad_norm_postclip=out.grad_norm_postclip,
            lr=out.lr,
            mfu=metrics_mod.mfu(model_flops_per_step=per_example * out.n_examples,
                                step_s=step_s, peak_flops=self.spec.peak_flops),
            tokens=tokens, step_ms=out.step_ms, tok_per_s=tokens / step_s,
            vram_peak_gb=self._vram_peak_gb(),
            # R9. `[S16].required_measurements` names `run.ptr_frac_pred`, and until this line the
            # column, the chart, the CSV field and `queries._r9_state` all existed while nothing
            # ever wrote the number — `metrics.synthetic_run` was its only producer in the repo.
            ptr_frac_pred=getattr(out, "ptr_frac_pred", None),
            ptr_frac_gold=getattr(out, "ptr_frac_gold", None))

    def _drain_shapes(self) -> list[tuple[int, int]]:
        fn = getattr(self.source, "drain_shapes", None)
        return list(fn()) if fn is not None else []

    def _drain_canvases(self) -> list[tuple[int, int, int, int, int]]:
        fn = getattr(self.source, "drain_canvases", None)
        return list(fn()) if fn is not None else []

    def _per_example_cost(self) -> tuple[float, float]:
        """`(FLOPs, tokens)` per example for the step just run.

        Without bucketing every batch is padded to `k_max`, and this is `flops.total` and the
        loop's `tokens_per_example` exactly as before. A K-bucketed step's batches are padded to
        their own buckets, so both are the example-weighted mean over the step's batches at each
        batch's `K` — the dense count would put a K = 16 step 5x too high at the v5e pilot's
        geometry and raise `MfuAboveOne` on a card running it at a fifth of its peak. Weighted to
        the examples the step carried, as `out.n_examples` is (a SAM step's second pass re-serves
        the same batches, and is counted once, as before)."""
        canv = self._drain_canvases()
        pairs = self._drain_shapes()
        if canv and self.flops_cfg is not None:
            # The v5e source reports each example's REAL encoder lengths and the decoder's canvas:
            # priced at those (`real_flops_per_example`), the tokens §2.2's definition counts.
            c = self.flops_cfg
            fl = tok = 0.0
            n = 0
            for ly, ex in canv:
                for t, s1, s2, kr in ex:
                    fl += real_flops_per_example(c, t=t, s1=s1, s2=s2, k=kr, ly=ly).total
                    tok += t + s1 + ly
                    n += 1
            return fl / max(n, 1), tok / max(n, 1)
        if not pairs or self.flops_cfg is None:
            return self.flops.total, float(self.trainer.cfg.tokens_per_example)
        c = self.flops_cfg
        n = sum(b for _k, b in pairs)
        fl = sum(flops_per_example(c, k=k).total * b for k, b in pairs) / n
        tok = sum((int(c.lt) + k * int(c.lp) + int(c.ly)) * b for k, b in pairs) / n
        return fl, tok

    # ── the loop ─────────────────────────────────────────────────────────────────────────────────
    def fit(self, n_steps: int) -> int:
        """`n_steps` optimizer steps, logged and checkpointed. Returns the step reached."""
        target = self.trainer.step + int(n_steps)
        if self.mgraph_probe is not None and not self.mgraph_started:
            # V-C3a: the probe reads the graph BEFORE anything is spent — at step 0 of a fresh run
            # (and logs that read), and at a resume's or a branch's first step (the check only) —
            # so an arm whose graph is empty is refused rather than trained as A0 plus capacity.
            self.mgraph_started = True
            self._maybe_mgraph(start=True)
        if self.trainer.step == 0 and not getattr(self, "_step_zero_evaluated", False):
            # `[eval].at_step_zero` (default true): the held-out read of the INITIALISED model.
            # `_maybe_eval` used to run only after a step, so `due(0)` was never asked and no run
            # had a step-0 row whatever its config said (WP-L, 2026-10-23). It is the read A6's
            # GAP-M3-006 decision names. Scoring draws nothing from the training generators (the
            # corruptions are built once, dropout is off, the mode is restored), so the
            # trajectory is the same with or without it. Fresh runs only: a resume or a branch
            # starts past step 0.
            self._step_zero_evaluated = True
            self._maybe_eval()
            drain_into(self.compile_watch, self.handle, step=self.trainer.step)
        while self.trainer.step < target:
            phase_before = getattr(self.trainer.stream, "phase", None)
            out = self.trainer.run_step()
            if phase_before is not None and self.trainer.stream.phase != phase_before:
                # V6 `[curriculum]`: the stream entered a new phase at this step — in BOTH modes,
                # and whether the boundary was the schedule's, the trigger's or a cap the trigger
                # never fired on (a read without the watched row; a read that FAILS now stops a
                # heldout run instead, R22). The record of the switch itself, beside the record
                # of the decision (`curriculum_advance`).
                self.handle.event("curriculum_phase", {
                    "step": self.trainer.step, "phase_from": phase_before,
                    "phase_to": self.trainer.stream.phase, "epoch": self.trainer.stream.epoch,
                    "n_examples": self.trainer.stream.n_examples,
                    "boundaries": list(self.trainer.stream.boundaries)})
            if self.supervisor is not None:
                # The store has ONE connection and one writer, so the intruder poll's findings are
                # drained HERE rather than written from its own thread — and the heartbeat rides
                # along, which is what makes `heartbeat_at` mean "the loop completed a step" instead
                # of "a timer is still running while the trainer is wedged". Before the skip check,
                # so a run grinding through non-finite steps still beats while it does.
                self.supervisor.pump()
            if out.skipped:
                # `Trainer._abort` writes this through its sink, and this file gives it none — so
                # the event has to be written here or "a NaN loss aborts the step" leaves no trace.
                self.n_skipped += 1
                self._drain_shapes()                # the skipped step's batches price nothing
                self._drain_canvases()
                self.handle.event("nonfinite_step", {"step": out.step, "epoch": out.epoch,
                                                     "reason": out.reason})
                continue
            self.handle.log_step(self.step_row(out))
            self.n_logged += 1
            self._ptr_guard(out)
            self._maybe_eval()
            drain_into(self.compile_watch, self.handle, step=self.trainer.step)
            self._maybe_mgraph()
            if self.trainer.step % self.spec.ckpt_interval == 0:
                self.checkpoint()
        self._vram_event("fit_end")
        return self.trainer.step

    def refuse_stale_index(self) -> None:
        """A FRESH run whose id already has step rows cannot run, and must say so now.

        THE TWO CORRECT RULES THAT COMBINE INTO A DEAD ARM. The store is append-only, so a re-logged
        step is refused — a resume that forgot to roll back would otherwise put two values on one
        point of a curve. And `Runner.resume` rolls the index to 0 when there is no checkpoint,
        which is the whole reason a crash-before-first-checkpoint restart works. Neither is wrong.

        But a caller that decides whether to pass `--resume` by looking at the CHECKPOINT reaches
        the gap between them. `tools/sweep.py:487` reads `done = _steps_done(run_id)` from the
        checkpoint directory and passes `--resume` only `if done` — correctly, because `--resume`
        alone would hand a resumed arm 1.76x the compute of its peers (GAP-RUNS-022). So when a box
        reboots and takes the checkpoints with it while the STORE survives, `done == 0`, no
        `--resume` is passed, nothing rolls the index back, and the arm dies on its first
        `log_step` with `AppendOnly: step 1 was already logged (last = 5884)`.

        MEASURED 2026-09-07: `ws-rtx5080-bottom` rebooted mid-screen and both its arms entered
        exactly this state. Every relaunch died at step 1; `tools/sweep.py` recorded
        `train_rc != 0` and moved on, which is right, so the arms were simply ABSENT from the
        ranking — and both were the `ctl` arm, so it was not one arm of twelve but the
        interpretability of two of five seeds.

        The failure was recoverable in one command and the message did not say so. This is that
        message, raised before the lease is worth holding rather than after the first step.
        """
        row = self.store.last_step(self.run_id)
        if row is None:
            return
        raise RunError(
            f"run {self.run_id!r} already has step rows in the index (last = {row.step:,}) and "
            "--resume was not given, so nothing has rolled the index back. The store is "
            "append-only, so the first `log_step` would die with `AppendOnly: step 1 was already "
            "logged` — after the lease, the model and the source have all been paid for.\n"
            "This is the state a reboot leaves when it takes the checkpoints and spares the "
            f"store. Either resume (if a checkpoint survived), or roll the index back:\n"
            f"    python tools/rollback_run.py --run {self.run_id} --to-step 0\n"
            "The rollback goes through `MetricStore.resume`, so the deletion appends a record and "
            "stays part of the replay rather than being a DELETE behind the store's back.")

    def _maybe_eval(self) -> None:
        """Score the held-out complement when the cadence says so, and write `eval_metric` rows.

        AFTER `log_step`, so the step that triggered the eval is already on the record — a run that
        dies inside the eval then shows the step it reached and an `eval_failed` event, rather than
        a gap that reads as the trainer stalling.

        A FAILING EVAL DOES NOT KILL THE RUN — unless the run's data plan reads it. Where it is a
        diagnostic, losing it costs a curve, and killing a 1.4-day arm over a diagnostic costs the
        arm: the failure is recorded as an `eval_failed` event and the evaluator is dropped so the
        run does not spend the cadence failing repeatedly.

        A HELDOUT-ADVANCE CURRICULUM IS THE EXCEPTION (R22 / WP-M V09-01 option O2, 2026-10-25).
        There the eval is the trigger's input: dropping it would let every remaining boundary fall
        on its cap — the state `check_curriculum` refuses statically as "the schedule mode wearing
        the wrong name" — with nothing a reader sees, and a resume would rebuild the evaluator and
        hand a once-dead arm back to the trigger mid-run. So the read that raises, or that carries a
        non-finite row (V09-02: `log_eval` refuses NaN/inf, so one bad slice row was already a
        failed read, just a partial one), writes `eval_failed` with `stops_run: true` and raises
        `HeldoutEvalFailed`. The rows are validated BEFORE any is written, so the failed read
        leaves no partial read in the append-only store; and the eval runs before the step's
        checkpoint, so no checkpoint carries a trigger state past a read it missed — a `--resume`
        re-runs from the last checkpoint and re-reads this step with the state that checkpoint saved.
        """
        if self.evaluator is None or not self.spec.eval_spec.due(self.trainer.step):
            return
        cs = self.spec.curriculum_spec
        feeds_plan = bool(cs.enabled and cs.advance == "heldout")
        rows_map: dict[str, float] | None = None
        nonfinite: list[str] = []
        try:
            scored = self.evaluator.score(self.trainer.model, step=self.trainer.step,
                                          ema=getattr(self.trainer, "ema", None))
            rows = list(self.evaluator.rows(scored))
            if feeds_plan:
                nonfinite = [str(name) for name, value, _n in rows
                             if value is not None and not math.isfinite(float(value))]
                if nonfinite:
                    raise metrics_mod.NonFiniteMetric(
                        f"non-finite held-out row(s) {nonfinite} at step {self.trainer.step}")
            for name, value, n in rows:
                self.handle.log_eval(name, value, step=self.trainer.step, n=n,
                                     estimator=scored["estimator"],
                                     extra={"design_sha": scored["design_sha"],
                                            "in_loop": True})
            self.n_evals += 1
            self.handle.event("heldout_eval", {"step": self.trainer.step,
                                               "wall_s": scored["wall_s"],
                                               "design_sha": scored["design_sha"],
                                               "union": scored["populations"]["union"].get("loss")})
            self._vram_event("heldout_eval")
            rows_map = {str(name): float(value) for name, value, _n in rows if value is not None}
        except Exception as exc:  # noqa: BLE001 - a diagnostic may not take the run down
            err = f"{type(exc).__name__}: {exc}"[:500]
            payload: dict[str, Any] = {"step": self.trainer.step, "error": err,
                                       "stops_run": feeds_plan}
            if nonfinite:
                payload["nonfinite"] = nonfinite
            self.handle.event("eval_failed", payload)
            if feeds_plan:
                raise HeldoutEvalFailed(
                    f"the in-loop held-out eval failed at step {self.trainer.step} ({err}) in a run "
                    "whose [curriculum].advance = 'heldout'. That eval is the curriculum trigger's "
                    "input, so the run stops here rather than letting every remaining boundary "
                    "fall on its cap (R22 / WP-M V09-01 O2). Nothing past the last checkpoint is "
                    "kept: fix the eval and --resume, which re-reads this step from the trigger "
                    "state that checkpoint saved.") from exc
            self.evaluator = None
        # OUTSIDE the try: the curriculum is not a diagnostic. A trigger that raised would be a
        # defect in the run's data plan, and must stop the run rather than drop the evaluator.
        # Never at step 0: the A8 advance rule was pre-registered against post-step reads, and the
        # initialised model's loss as the trigger's first `best` would make any later read an
        # "improvement" (R2's 0.75% is relative to the best read so far).
        if rows_map is not None and self.trainer.step > 0:
            self._curriculum_observe(rows_map)

    def _maybe_mgraph(self, *, start: bool = False) -> None:
        """V-C3a's diagnostics (`scmd.train.slot_graph_probe`): the five `mgraph_*` rows through
        `log_eval`, at step 0 and every `[eval].every_steps` (the in-loop eval's cadence, read even
        when that eval is off; 0 = step 0 only), AFTER `_maybe_eval` and before the step's checkpoint.

        The probe draws no RNG, encodes a fixed batch through a COPY of the source, eagerly, under
        `no_grad`, and restores the model's mode — so a run's trajectory is the same with or without
        it (`tests/unit/test_train_v6_mgraph_probe.py`). At `start` it is a GATE: an empty graph, or
        a probe that cannot run, raises `RunError` before anything is spent. After the start it is a
        diagnostic, as `_maybe_eval`'s rows are: a failure is an `mgraph_probe_failed` event and the
        probe is dropped. A resume's start reads the graph and logs nothing — the rows at the
        checkpoint's step were written before the run stopped, and the store is append-only."""
        if self.mgraph_probe is None:
            return
        from scmd.train.slot_graph_probe import ROW_NAMES, ProbeError, check_not_empty
        step = self.trainer.step
        every = int(self.spec.eval_spec.every_steps)
        due = step == 0 or (every > 0 and step % every == 0)
        if not (start or due):
            return
        try:
            rows, stats = self.mgraph_probe.read(self.trainer.model)
            if start:
                check_not_empty(stats, step=step)
            if not due or (start and step > 0):
                return
            for name in ROW_NAMES:
                self.handle.log_eval(name, rows[name], step=step, n=int(stats["examples"]),
                                     extra={"in_loop": True, "probe": "mgraph",
                                            "probe_rows": len(self.mgraph_probe.rows),
                                            "edges": stats["edges"]})
        except ProbeError as exc:
            if start:
                raise RunError(f"V-C3a mention-graph probe: {exc}") from exc
            self._mgraph_failed(exc)
        except Exception as exc:  # noqa: BLE001 - after the start, a diagnostic may not take the run down
            if start:
                raise
            self._mgraph_failed(exc)

    def _mgraph_failed(self, exc: BaseException) -> None:
        self.handle.event("mgraph_probe_failed", {"step": self.trainer.step,
                                                  "error": f"{type(exc).__name__}: {exc}"[:500]})
        self.mgraph_probe = None

    def _curriculum_observe(self, rows: Mapping[str, float]) -> None:
        """V6 `[curriculum]`, heldout mode: feed the eval's rows to the trigger and record what it
        decided. The decision lands in the NEXT checkpoint (`Runner.fit` evals before it
        checkpoints); a decision after the last checkpoint is re-made on resume from the same
        rows, which the store rollback deletes and the eval re-produces."""
        stream = self.trainer.stream
        trig = getattr(stream, "trigger", None)
        if trig is None:
            return
        step = self.trainer.step
        adv = trig.observe(step, rows)
        if trig.last_missing and not self.curriculum_missing_warned:
            # The metric WP-C produces is not in this eval's rows: the trigger cannot fire and
            # every boundary will fall on its cap. Said once, as an event, not silently.
            self.curriculum_missing_warned = True
            self.handle.event("curriculum_metric_missing", {
                "step": step, "metric": trig.last_missing, "have": sorted(rows)[:64]})
        if adv is not None:
            self.handle.event("curriculum_advance", {
                "step": step, "phase_from": adv.phase, "phase_to": adv.phase + 1,
                "boundary": adv.boundary, "reason": adv.reason, "metric": adv.metric,
                "value": adv.value, "best": adv.best, "boundaries": list(stream.boundaries)})

    def _ptr_guard(self, out: Any) -> None:
        """Refuse a real-shard run whose first `PTR_GUARD_STEPS` steps saw no gold pointer label."""
        if self.ptr_guard_done or self.spec.source not in ("shards", "tree"):
            return
        g = getattr(out, "ptr_frac_gold", None)
        if g is None:
            return
        self.ptr_gold_seen += 1
        self.ptr_gold_max = max(self.ptr_gold_max, float(g))
        if self.ptr_gold_seen < PTR_GUARD_STEPS:
            return
        self.ptr_guard_done = True
        if self.ptr_gold_max == 0.0:
            self.handle.event("ptr_guard_refused", {"step": self.trainer.step,
                                                    "steps_observed": self.ptr_gold_seen})
            raise RunError(
                f"REFUSED at step {self.trainer.step} — {self.ptr_gold_seen} consecutive real-shard "
                "steps carried ZERO gold pointer labels (GAP-RUNS-016, reports/gaps/S18.json). The "
                "corpus-side rate is ~0.6% of scored positions and the pilot never logged a single "
                "zero step, so this run is not being supervised on premise selection: check the "
                "shard's labels, the objective's `_pointer_counts`, and the vocabulary pairing. "
                "`s18-main150m` trained 263,800 steps like this; this guard is why no run will "
                "again. (A deliberately deps-removed ablation corpus would trip it — no training "
                "config does that today, and when one does, the acknowledgement belongs here, in "
                "code, not in a silent pass.)")

    def checkpoint(self) -> Path:
        from scmd.train import ckpt as ckpt_mod

        prov = self.store.run(self.run_id)
        stem = self.trainer.save(self.paths.ckpt, run_id=self.run_id,
                                 git_sha=prov.git_sha if prov else "",
                                 git_dirty=bool(prov.git_dirty) if prov else False,
                                 host=self.host.name)
        dropped = ckpt_mod.prune(self.paths.ckpt, keep_last=self.spec.ckpt_retain,
                                 keep_steps=self.spec.ckpt_keep_steps,
                                 pin_first=self.spec.ckpt_pin_first,
                                 keep_all=self.spec.ckpt_keep_all)
        payload: dict[str, Any] = {"step": self.trainer.step, "stem": stem.name,
                                   "pruned": len(dropped)}
        if getattr(self.source, "stats", None):
            # corpus v5e: what the data source counted so far — batches per K bucket and every cut
            # at collate (a symbols-stage view, or slot views over `Lp` at any stage).
            payload["data"] = dict(self.source.stats)
        self.handle.event("checkpoint", payload)
        self._vram_event("checkpoint")
        return stem

    def resume_latest(self) -> int | None:
        """Resume from the newest VALID checkpoint, and roll the index back to wherever we land.

        Two halves, and skipping either produces a plausible run that is wrong. `Trainer.resume`
        restores the tensors, the RNG and the data position together and refuses a drifted config;
        `store.resume` deletes the index rows above that step, so the steps the crashed process
        logged after its last checkpoint do not sit in the index beside the ones about to replace
        them. The JSONL keeps both, which is the forensic half.

        **THE ROLLBACK HAPPENS EVEN WHEN THERE IS NO CHECKPOINT, AND THAT CASE IS THE COMMON ONE.**
        `Restart=on-failure` fires within seconds of a crash, and a crash in the first epoch is a
        crash before the first checkpoint — so `latest_valid` returns `None`, the trainer genuinely
        restarts at step 0, and every row the dead process logged is superseded. Without rolling the
        index to 0 the very next `log_step` hits `AppendOnly` ("step 1 was already logged") and the
        restart dies on its first step, in exactly the situation a restart exists for. Found by
        running the unit's own `--resume --run-id-file` sequence end to end, not by reading it.
        """
        from scmd.train import ckpt as ckpt_mod

        stem = ckpt_mod.latest_valid(self.paths.ckpt)
        step = 0
        meta = None
        if stem is not None:
            meta = self.trainer.resume(stem)
            step = int(meta.step)
        # `store.resume` writes its own `resume` event, about the INDEX (how many rows it deleted).
        # The one below is about the BYTES — which stem was loaded, or that there were none. Two
        # facts, two kinds: reusing `resume` for both would put two row shapes under one name.
        rolled = self.handle.resume(step)
        if stem is None:
            self.handle.event("resume_from_scratch", {
                "steps_discarded": rolled.steps_deleted, "evals_discarded": rolled.evals_deleted,
                "detail": "no valid checkpoint under " + str(self.paths.ckpt) + "; the trainer "
                          "restarts at step 0 and every row the previous process logged is "
                          "superseded in the INDEX and kept in the record"})
            return None
        self.handle.event("checkpoint_loaded", {
            "stem": stem.name, "step": step, "pt_sha256": meta.pt_sha256,
            "steps_deleted": rolled.steps_deleted, "evals_deleted": rolled.evals_deleted,
            # CF-18: False means the checkpoint predates the objective-generator field, so this
            # resume re-draws its masks from the seed (not bitwise); None, no private generator
            "objective_rng_restored": getattr(self.trainer, "objective_rng_restored", None)})
        return step

    def branch_from(self, stem: str | Path) -> int:
        """Continue a TRUNK's checkpoint under this run's config and id — or, if this run already
        has a checkpoint of its own, resume that instead.

        The second clause is what makes the queue argv idempotent: `tools/run_until.py` and the
        overnight queue relaunch a stopped job with the SAME argv, so the second launch of a branch
        must continue the branch, not re-read the trunk and replay the cooldown's first hours. The
        first clause does what `resume_latest` does — restore, roll the index to `s` (this id has no
        rows yet, or has the rows a crash-before-first-checkpoint left, which are superseded) — and
        writes `branched_from` with the lineage. The refusals (`ckpt.require_branchable`,
        `loop.require_lr_prefix`) surface as `RunError` so `main` prints them rather than a trace.
        """
        from scmd.train import ckpt as ckpt_mod

        stem = Path(stem)
        # The id refusal comes FIRST, on the meta alone: under the parent's own id the "has its own
        # checkpoint" clause below would otherwise quietly resume the trunk as if it were a branch.
        parent = ckpt_mod.read_meta(stem)
        if parent.run_id and parent.run_id == self.run_id:
            raise RunError(f"--branch-from {stem}: that checkpoint belongs to run {self.run_id!r}, "
                           "which is this run's own id. A branch is a NEW run; use --resume to "
                           "continue this one, or give the branch its own --run-id.")
        if ckpt_mod.latest_valid(self.paths.ckpt) is not None:
            at = self.resume_latest()
            self.handle.event("branch_resumed_own", {
                "parent_stem": str(stem), "step": at,
                "detail": "this branch already has a checkpoint; resumed it rather than re-reading "
                          "the trunk (same-argv relaunch)"})
            return int(at or 0)
        try:
            meta = self.trainer.branch(stem)
        except ckpt_mod.NotBranchable as exc:
            raise RunError(f"--branch-from {stem}: {exc}") from exc
        step = int(meta.step)
        rolled = self.handle.resume(step)
        self.handle.event("branched_from", {
            "stem": stem.name, "parent_stem": str(stem), "step": step,
            "parent_run_id": meta.run_id, "pt_sha256": meta.pt_sha256,
            "lineage": self.trainer.lineage,
            "steps_deleted": rolled.steps_deleted, "evals_deleted": rolled.evals_deleted,
            "objective_rng_restored": getattr(self.trainer, "objective_rng_restored", None)})
        return step

    def close(self) -> None:
        if self.supervisor is not None:
            self.supervisor.stop()          # stops the poll thread, then drains what it left
            self.supervisor = None
        if self.lease is not None:
            self.lease.release()
            self.lease = None


def build_runner(spec: RunSpec, cfg: HostConfig, *, store: metrics_mod.MetricStore,
                 run_id: str = "", gate: bool = False, take_lease: bool = True,
                 supervise: bool = True, stamp: str | None = None,
                 branch_from: str = "", stop: Mapping[str, Any] | None = None) -> Runner:
    """Everything, in the one order that is correct. See `Runner`'s docstring for why it is that one.

    `take_lease` and `supervise` exist for the unit tests and for `--dry-run`; production passes
    neither, which is the only arrangement under which the default is the safe one. `stop` is the
    cap `cmd_run` launches the run with, recorded in the `start` event; a caller that runs its own
    step count passes none.
    """
    import torch

    from scmd.model.scmd import TIERS, build as build_model, compile_model as compile_model_fn

    spec.check_gate(gate or spec.gate)          # `--gate` is not in the spec; the refusals still are
    device = resolve_device(spec)
    check_host_allows(spec, cfg, device)
    card = check_declared_card(spec, device)

    if spec.model_tier not in TIERS:
        raise RunError(f"run.model_tier {spec.model_tier!r} is not one of {sorted(TIERS)}")
    model_cfg = TIERS[spec.model_tier]
    # D25: a tree tier's constructor and slot tables are the sidecar's `TreeVocab`'s, supplied here
    # before anything is priced or built; nothing reads them from a registered constant.
    tree_kw: dict[str, int] = {}
    if model_cfg.tree:
        model_cfg, tree_kw = _tree_model_config(spec, cfg)
    flops_cfg = model_cfg.matched_ar() if spec.arm == "ar" else model_cfg
    flops = flops_per_example(flops_cfg)
    # A6 (WP-M V15-02): a DV tier reads A6's view or nothing — refused HERE, before the lease, the
    # model and the store row (it used to be refused after all three, a store row per refusal)
    if model_cfg.dv and spec.source != "shards":
        raise RunError(f"model tier {spec.model_tier!r} is a DV tier (A6): it trains on A6's view "
                       f"(data.source = 'shards'), not on data.source = {spec.source!r}, whose "
                       "batches are not DV batches")
    # GAP-RUNS-016, before the lease and before any store row: a run whose tokenizer or model vocab
    # is not the shard's does not start.
    check_shard_vocab_contract(spec, cfg, model_cfg)

    lease = None
    if take_lease and device == "cuda":
        lease = daemon_mod.GpuLease.for_host(cfg, run_id=run_id, arm=spec.arm, tier=spec.tier,
                                             store=store)
        lease.acquire()
    try:
        # `run.init_seed_from_run`: the override is passed ONLY when the key is on, so every
        # existing config builds through exactly the call it always made.
        seed_kw = {"init_seed": int(spec.seed)} if spec.init_seed_from_run else {}
        model = build_model(spec.model_tier, causal=(spec.arm == "ar"),
                            dropout_dec=spec.dropout_dec, **seed_kw, **tree_kw).to(device)
        if tree_kw:
            model.cfg.require_tree_vocab(**tree_kw)
        n_params = sum(p.numel() for p in model.parameters())
        # `[perf]`, in this order and after `.to(device)`. The `BlockMask` is built on the device the
        # memory mask lives on, and `torch.compile` should see the parameters where they will be
        # trained rather than trace a CPU graph and re-trace it. Both are counted BEFORE this point:
        # neither changes a parameter, which is the property that makes them safe to apply to a
        # matched pair at all, and `n_params` is read again by the report.
        if spec.flex_cross_attention:
            if device != "cuda":
                # FlexAttention has **no CPU backward** — torch raises `NotImplementedError:
                # FlexAttention does not support backward on CPU` at the first `loss.backward()` —
                # and under Inductor's CPU backend the forward does not lower either
                # (`LoweringException: ValueError: not enough values to unpack`, torch 2.13). Both
                # are checked live in `tests/unit/`. The 1.25x is a CUDA kernel figure in any case.
                # Refused here rather than left to torch: this entrypoint knows the config key's
                # name and torch's message does not, and a run that dies at step 1 with an
                # unattributable Inductor error is an hour of someone's evening.
                raise RunError(
                    f"perf.flex_cross_attention = true needs a CUDA device and this run resolved "
                    f"to {device!r}. FlexAttention has no CPU backward (torch raises "
                    "NotImplementedError at the first loss.backward()) and does not lower on "
                    "Inductor's CPU backend either. The forward path IS exercised on CPU by the "
                    "unit tests, which run under `no_grad`; a TRAINING run cannot.")
            model.use_flex_cross_attention(True)
        if spec.compile_model and not model_cfg.dv:
            model = compile_model_fn(model, mode="default")
        prov = build_provenance(spec, cfg, run_id=run_id, n_params=n_params,
                                gpu_name=card.get("found") or spec.gpu_name,
                                gate=gate or spec.gate, stamp=stamp)
        handle = store.open_run(prov, gate=gate or spec.gate)

        paths = RunPaths(cfg.run_dir(prov.run_id)).ensure()
        paths.run_id_file.write_text(prov.run_id + "\n", encoding="utf-8")
        if lease is not None:
            # The lease was taken before the model existed and therefore before the run id did.
            # `attach_run` writes the id into the document and the store row, so a second trainer's
            # `GpuBusy` can name the holder — which is the only thing that message is for.
            lease.attach_run(prov.run_id)

        if spec.source == "synthetic":
            source = SyntheticSource(model_cfg, n_examples=spec.n_examples, seed=spec.seed,
                                     device=device)
        elif spec.source == "tree":
            source = _tree_source(cfg, spec, device=device, model_cfg=model_cfg)
        else:
            source = ShardSource.from_host(cfg, spec, device=device,
                                           k_choices=spec.train_k_choices, v5e_ok=True)
        loss_fn = _objective_for(spec, source)
        r9_dv = None
        if model_cfg.dv:
            # A6 (WP-E3): R9 RESTATED OVER THE DECLARATION COUNT, re-solved on a sample of REAL
            # examples (the first `r9_cal_examples` served rows of the train universe at epoch 0;
            # deterministic) before anything trains — the construction-time solve read a synthetic
            # batch. Then `torch.compile`, which for a DV model compiles `encode_dv` / `decode_dv`
            # and is deferred to here so the solve runs eager (a compiled entry point would trace a
            # `no_grad` graph only to retrace it at step 1).
            r9_dv = _dv_calibrate_on_source(model, source, device=device)
            if spec.compile_model:
                model = compile_model_fn(model, mode="default")
        # A tree step's decoder positions are the node canvas, capped at `tree_ln` (D8).
        dec_len = model_cfg.tree_ln if model_cfg.tree else model_cfg.ly
        # V6 `[curriculum]`: the phase universes, from the view's per-row module and the source's
        # train universe. Priced into the TrainConfig (row counts + digest) BEFORE the trainer
        # exists, so a resume against a differently-composed view is a `ConfigDrift`.
        phases = _phase_universes(spec, source) if spec.curriculum_spec.enabled else None
        phase_info = None
        if phases is not None:
            from scmd.train.curriculum import phase_rows_sha
            phase_info = {"phase_rows": [len(p) for p in phases],
                          "phase_rows_sha": phase_rows_sha(phases)}
        # V6 `data.train_families` (X-080): the kept rows, priced into the TrainConfig the same
        # way. The SOURCE is untouched — its universe is still the distractor pool and the eval's
        # exclusion set — only the stream below iterates the kept rows.
        kept = _family_universe(spec, source) if spec.train_families else None
        kept_info = None
        if kept is not None:
            from scmd.train.curriculum import family_rows_sha
            kept_info = {"n_rows": len(kept), "rows_sha": family_rows_sha(spec.train_families, kept)}
        # V6 `data.train_subsample` (X-088, A1b): the same plumbing — the kept rows priced into the
        # TrainConfig, the source untouched, the stream below iterating them. `check_train_subsample`
        # refused it beside `train_families`, so at most one of the two `kept`s exists.
        sub_info = None
        if spec.train_subsample:
            kept = _subsample_universe(spec, source)
            from scmd.train.curriculum import subsample_rows_sha
            sub_info = {"n_rows": len(kept), "rows_sha": subsample_rows_sha(*spec.train_subsample, kept),
                        "n_universe": int(source.n_examples)}
        tcfg = spec.train_config(tokens_per_example=model_cfg.mem_len + dec_len,
                                 corpus_id=prov.corpus_id, curriculum=phase_info,
                                 train_rows=kept_info, subsample_rows=sub_info)
        from scmd.train.loop import IndexStream, PhasedIndexStream, Trainer

        # THE UNIVERSE IS THE SOURCE'S, NOT `range(n)`. `ShardSource` resolves `data.split` to the
        # shard rows that are TRAIN-side in every named split and reports them here; a synthetic
        # source has no splits and answers `None`, which reproduces `list(range(n))` bitwise.
        # Shuffling the universe rather than a position range also makes `sampler_index_sha256`
        # depend on WHICH rows — see `IndexStream.universe`.
        # K-bucketing (`data.k_bucket`): the permutation is reordered into single-K micro-batches,
        # keyed by the source's own `final_k` — the same rule its batches are assembled with.
        if spec.k_bucket and not hasattr(source, "final_k"):
            raise RunError("data.k_bucket needs a shard source: a synthetic batch has no K draw")
        # `EpochBuckets` keys an epoch in a forked pool and one epoch ahead (552,219 serial
        # assemblies were ~14 min of idle card per epoch on the v6 view); same keys, same order.
        # The keys are cached under the run's directory (`bucket_keys/`, keyed by `bucket_cache_key`), so
        # a relaunch reads the epochs it already keyed instead of re-assembling them: A6 spent 43 min from
        # `start` to its first step on 2026-11-11, keying epoch 0 and then its checkpoint's epoch.
        from scmd.train.buckets import EpochBuckets
        bucket = ({"bucket_of": EpochBuckets(source.final_k, cache_dir=paths.root / "bucket_keys",
                                             cache_key=bucket_cache_key(spec, source)),
                   "micro_batch": spec.micro_batch}
                  if spec.k_bucket else {})
        if phases is not None:
            # V6 `[curriculum]`: schedule mode's boundaries are the config's; heldout mode's are
            # the trigger's, which `Runner._maybe_eval` feeds. Same seed, same bucketing, same
            # epoch counter — the phase universe is the only thing that differs from the plain
            # stream, and with one phase it would be the plain stream exactly.
            cs = spec.curriculum_spec
            if cs.advance == "schedule":
                plan_kw: dict[str, Any] = {"boundaries": cs.schedule_boundaries()}
            else:
                from scmd.train.curriculum import Trigger
                plan_kw = {"trigger": Trigger(cs)}
            stream = PhasedIndexStream(phases, run_seed=spec.seed, epoch=0, **plan_kw, **bucket)
        elif kept is not None:
            # One phase, no boundary: `IndexStream` over the kept rows. Its epoch is a pass over
            # them and its digest fingerprints them; the source's `set_epoch` follows that epoch
            # counter, so the assembly of `(epoch, row)` is the unfiltered run's for the same pair.
            stream = IndexStream(len(kept), run_seed=spec.seed, epoch=0, universe=kept, **bucket)
        else:
            stream = IndexStream(source.n_examples, run_seed=spec.seed, epoch=0,
                                 universe=getattr(source, "universe", None), **bucket)
        # Ordering rule 1, wired: the source learns the new epoch AT the moment the permutation is
        # built, before `take()` can hand out an index from it.
        stream.on_epoch_start.append(source.set_epoch)
        source.set_epoch(0)
        # `scmd.train.prefetch`: a source with a pure CPU half (A6's `DvSource`, 153 ms per 8-row
        # micro-batch) has its next micro-batches assembled in a forked pool; a miss is the inline
        # call, so the batches, the stats and the order are the inline ones. `SCMD_BATCH_WORKERS=0`
        # is the source unwrapped; any other source is unwrapped already.
        from scmd.train import prefetch as prefetch_mod
        make_batch = prefetch_mod.wrap(source, stream, micro_batch=spec.micro_batch)
        trainer = Trainer(
            model=model, cfg=tcfg, loss_fn=loss_fn, make_batch=make_batch, stream=stream,
            device=device, sink=None,
            autocast_dtype=(torch.bfloat16 if spec.autocast == "bf16" and device == "cuda"
                            else None))

        runner = Runner(spec=spec, host=cfg, store=store, handle=handle, trainer=trainer,
                        source=source, paths=paths, flops=flops, device=device, lease=lease,
                        flops_cfg=flops_cfg)
        if spec.compile_model:
            runner.compile_watch = CompileWatch().install()
        runner.evaluator = _build_evaluator(spec, cfg, source, device)
        runner._drain_shapes()                      # the eval's batches are not a training step
        if model_cfg.slot_graph != "none":
            # V-C3a: the fixed probe batch, chosen now (no RNG); `fit` reads it before step 1.
            from scmd.train.slot_graph_probe import MgraphProbe, ProbeError
            try:
                runner.mgraph_probe = MgraphProbe(source)
            except ProbeError as exc:
                raise RunError(f"V-C3a mention-graph probe: {exc}") from exc
        handle.event("start", {
            "spec": spec.as_dict(), "device": device, "card": card, "n_params": n_params,
            # `--branch-from`: the trunk stem this run continues, or None. The lineage itself is
            # on the `branched_from` event and in every checkpoint's meta.
            "branch": {"from": str(branch_from)} if branch_from else None,
            # where the run was launched to stop (`cmd_run`, V07-02): `--stop-at-step`, `--steps`,
            # or the schedule's end; None when the caller runs its own step count.
            "stop": dict(stop) if stop is not None else None,
            "eval": (runner.evaluator.as_dict() if runner.evaluator is not None
                     else {"enabled": False}),
            "hard_negatives_dropped": getattr(source, "hard_drop", {}),
            # V6 `[curriculum]`: the per-phase row counts and the boundaries as they stand at
            # step 0 (schedule mode: final; heldout mode: every undecided one at its cap).
            "curriculum": ({"enabled": True, "mode": stream.mode, "total_steps": spec.total_steps,
                            "phases": [p.name for p in spec.curriculum_spec.phases],
                            "phase_rows": phase_info["phase_rows"],
                            "phase_rows_sha": phase_info["phase_rows_sha"],
                            "boundaries": list(stream.boundaries)}
                           if phases is not None else {"enabled": False}),
            # V6 `data.train_families`: the filter, the rows it kept, and the universe it kept
            # them from (which is still the pool and n_examples).
            "train_families": ({"enabled": True, "families": list(spec.train_families),
                                "n_rows": kept_info["n_rows"], "rows_sha": kept_info["rows_sha"],
                                "n_universe": int(source.n_examples)}
                               if kept_info is not None else {"enabled": False}),
            # V6 `data.train_subsample` (X-088, A1b): the rule, the rows it kept, and the universe.
            "train_subsample": ({"enabled": True, "n": spec.train_subsample[0],
                                 "seed": spec.train_subsample[1], **sub_info}
                                if sub_info is not None else {"enabled": False}),
            # corpus v5e: the view, the arm, its core list and the id layout, on the record.
            "data": source.describe() if hasattr(source, "describe") else {},
            # A6 (WP-E3): R9's DV solve on real examples; absent (not null) for every other run, so
            # their start events keep their shape.
            **({"r9_dv": r9_dv} if r9_dv is not None else {}),
            # V-C3a: the probe's batch (absent for every other run, so their start events keep
            # their shape).
            **({"mgraph_probe": {"mode": model_cfg.slot_graph, "rows": len(runner.mgraph_probe.rows),
                                 "chunk": runner.mgraph_probe.chunk,
                                 "every_steps": int(spec.eval_spec.every_steps)}}
               if runner.mgraph_probe is not None else {}),
            "flops_per_example": flops.as_dict(),
            "cpu_affinity": list(daemon_mod.pin_cpus(spec.trainer_cpus)),
            "cpu_affinity_requested": spec.trainer_cpus,
            "python": sys.version.split()[0], "torch": torch.__version__,
            "pid": os.getpid(), "hostname": socket.gethostname()})
        if supervise:
            runner.supervisor = daemon_mod.Supervisor(
                handle, heartbeat_s=spec.heartbeat_s, intruder_poll_s=spec.intruder_poll_s,
                gpu_index=cfg.gpu.index).start()
        return runner
    except BaseException:
        if lease is not None:
            lease.release()
        raise


def bucket_cache_key(spec: RunSpec, source: Any) -> str:
    """What a run's K-bucket keys are a function of, as one digest (`scmd.train.buckets`' cache): the
    source kind, the view and shard, the run seed, the training universe, the source's capacity and
    `k_choices`, and the bytes of every module the bucket rule runs through (`scmd/data/**`, the train
    sources). A change to any of them names another cache, so stale keys are recomputed rather than
    read; `IndexStream.load_position`'s digest check stands behind it at resume."""
    import hashlib

    import scmd

    pkg = Path(scmd.__file__).resolve().parent
    files = sorted([*(pkg / "data").rglob("*.py"),
                    *(pkg / "train" / n for n in ("v5e.py", "dv_source.py", "dv.py", "tree.py", "buckets.py"))])
    code = hashlib.sha256()
    for f in files:
        if f.exists():
            code.update(str(f.relative_to(pkg)).encode() + b"\0" + f.read_bytes())
    uni = getattr(source, "universe", None)
    doc = {"source": type(source).__name__, "shard": str(getattr(spec, "shard", "")),
           "view_id": str(getattr(spec, "view_id", "") or ""), "seed": spec.seed,
           "universe": (None if uni is None else
                        hashlib.sha256(",".join(str(int(r)) for r in uni).encode()).hexdigest()),
           "n_examples": int(getattr(source, "n_examples", 0) or 0),
           "capacity": getattr(source, "capacity", None),
           "k_choices": str(getattr(spec, "k_choices", "") or ""), "code": code.hexdigest()}
    return hashlib.sha256(json.dumps(doc, sort_keys=True, default=str).encode()).hexdigest()


def _dv_calibrate_on_source(model: Any, source: Any, *, device: str) -> dict[str, float]:
    """R9 for an A6 run on REAL examples (`scmd.model.dv.dv_r9_calibrate`): the first
    `r9_cal_examples` served rows of the source's universe at epoch 0, collated as a sampling batch
    (the canvas at `Ly / b` positions, as the construction-time solve sizes it). Returns the record
    the run's `start` event carries."""
    from scmd.model.dv import dv_r9_calibrate
    from scmd.train.dv_source import DvSourceError, calibration_rows

    cfg = model.cfg
    try:
        rows = calibration_rows(source, int(cfg.r9_cal_examples), epoch=0)
    except DvSourceError as exc:
        raise RunError(str(exc)) from exc
    batch = source.device_batch(source.collate(rows, sampling=True), device)
    ly = max(1, min(int(cfg.ly), -(-int(cfg.ly) // len(rows))))
    rec = dv_r9_calibrate(model, batch, ly=ly, source="real")
    model.r9_calibration = rec          # the record the report reads is the solve that took effect
    return rec


def _tree_model_config(spec: RunSpec, cfg: HostConfig) -> tuple[Any, dict[str, int]]:
    """D25: the registered tree tier supplied with the sidecar's `n_cons` / `n_slots`, and the
    overrides `build` takes. The sidecar's vocab sha and grammar sha are checked on the way in."""
    from scmd.train import tree as tree_mod

    try:
        vocab = tree_mod.sidecar_vocab(cfg, spec)
        mcfg = tree_mod.model_config(spec.model_tier, vocab)
    except (tree_mod.TreeError, ValueError) as exc:
        raise RunError(f"data.tree_sidecar {spec.tree_sidecar!r}: {exc}") from exc
    return mcfg, {"n_cons": int(vocab.n_cons), "n_slots": int(vocab.n_slots)}


def _phase_universes(spec: RunSpec, source: Any) -> tuple[tuple[int, ...], ...]:
    """V6 `[curriculum]`: each phase's rows over the source's train universe, by the view's
    per-row module (`Shard2.module` / `modules`). Every refusal is a `RunError`: an unmapped
    module root, an empty phase, a family in the universe no phase ever adds, or a source that
    carries no module at all (pre-v5e shards, the synthetic source)."""
    from scmd.train.curriculum import phase_rows

    shard = getattr(source, "shard", None)
    modules = getattr(shard, "modules", None)
    module_of_row = getattr(shard, "module", None)
    if modules is None or module_of_row is None:
        raise RunError(
            f"[curriculum] needs a v5e/v6 view (rows carry a module); data.shard = {spec.shard!r} "
            f"loaded as {type(source).__name__}, which has none")
    try:
        return phase_rows(spec.curriculum_spec, list(modules), module_of_row.tolist(),
                          getattr(source, "universe", None))
    except CurriculumError as exc:
        raise RunError(f"[curriculum] over data.shard {spec.shard!r}: {exc}") from exc


def _family_universe(spec: RunSpec, source: Any) -> tuple[int, ...]:
    """V6 `data.train_families`: the source's train-universe rows whose family is named, by the
    view's per-row module. Refusals as `_phase_universes`'."""
    from scmd.train.curriculum import family_rows

    shard = getattr(source, "shard", None)
    modules = getattr(shard, "modules", None)
    module_of_row = getattr(shard, "module", None)
    if modules is None or module_of_row is None:
        raise RunError(
            f"data.train_families needs a v5e/v6 view (rows carry a module); data.shard = "
            f"{spec.shard!r} loaded as {type(source).__name__}, which has none")
    try:
        return family_rows(spec.train_families, list(modules), module_of_row.tolist(),
                           getattr(source, "universe", None))
    except CurriculumError as exc:
        raise RunError(f"data.train_families over data.shard {spec.shard!r}: {exc}") from exc


def _subsample_universe(spec: RunSpec, source: Any) -> tuple[int, ...]:
    """V6 `data.train_subsample`: the seeded uniform subsample of the source's train universe, keyed
    by the view's per-row const id (`Shard2.const`). Refusals as `_family_universe`'."""
    from scmd.train.curriculum import subsample_rows

    shard = getattr(source, "shard", None)
    const = getattr(shard, "const", None)
    if const is None:
        raise RunError(
            f"data.train_subsample needs a v5e/v6 view (rows carry a const id); data.shard = "
            f"{spec.shard!r} loaded as {type(source).__name__}, which has none")
    universe = getattr(source, "universe", None)
    rows = list(range(len(const))) if universe is None else [int(i) for i in universe]
    n, seed = spec.train_subsample
    try:
        return subsample_rows(n, seed, rows, const.tolist())
    except CurriculumError as exc:
        raise RunError(f"data.train_subsample over data.shard {spec.shard!r}: {exc}") from exc


def _tree_source(cfg: HostConfig, spec: RunSpec, *, device: str, model_cfg: Any) -> Any:
    """`scmd.train.tree.TreeSource`; every refusal reaches the caller as a `RunError`."""
    from scmd.train import tree as tree_mod

    try:
        return tree_mod.TreeSource.from_host(cfg, spec, device=device, model_cfg=model_cfg)
    except tree_mod.TreeError as exc:
        raise RunError(f"data.shard {spec.shard!r} / data.tree_sidecar {spec.tree_sidecar!r}: "
                       f"{exc}") from exc


def _build_evaluator(spec: RunSpec, cfg: HostConfig, source: Any, device: str) -> Any:
    """`[eval]` -> an `InLoopEval`, or None. Raises only when the eval was ASKED for and cannot run.

    REFUSING RATHER THAN SKIPPING is the point. `eval_metric` was empty across eight runs because
    nothing ever called `log_eval` and nothing complained; a config that asks for a held-out curve
    and silently does not get one is that failure with an extra step. So a synthetic source with
    `[eval].enabled` is an error, not a shrug — the held-out population is the complement of a real
    shard's three-way train intersection and a synthetic source has no such thing.
    """
    es = spec.eval_spec
    if not es.enabled:
        return None
    if spec.source == "tree":
        # REFUSED, never skipped (this function's rule): `InLoopEval` scores FLAT MDLM batches over
        # the held-out complement — its corruption draw, its loss and its decode are the flat
        # path's — and nothing builds a tree held-out batch yet. A tree run reads its held-out
        # curve from the sampler and `tree_print` path (workload §5, smoke step 3-6) instead.
        raise RunError(
            "[eval].enabled is true on a code-tree run (data.source = 'tree'). The in-loop held-out "
            "eval (scmd.eval.inloop.InLoopEval) scores flat MDLM batches and has no tree path; "
            "set [eval].enabled = false, or build the tree eval before asking for it.")
    if spec.source != "shards":
        raise RunError(
            f"[eval].enabled is true but data.source is {spec.source!r}. The held-out population is "
            "the complement of the real shard's three-way train intersection (GAP-RUNS-004); a "
            "synthetic source has no splits.json and no complement to hold out.")

    from scmd.data.shard import ShardReader
    from scmd.data.splits import load_assignment
    from scmd.eval.inloop import InLoopEval
    from scmd.train import v5e as v5e_mod

    shard_dir = cfg.shard_root / spec.shard
    if isinstance(source, v5e_mod.V5eSource) or getattr(source, "is_dv", False):
        # corpus v5e: the held-out population keyed by const id through the view's
        # `assignment_by_id` (`decls` are the shard's const ids as strings, which `split_indices`
        # reads positionally), over the VIEW's splits — it has no temporal side. A run that trains
        # on a split the eval does not hold out would score rows it trained on: refused.
        doc = source.splits_doc or v5e_mod.load_splits(shard_dir)
        view_splits = tuple(doc.get("splits") or ())
        train_splits = tuple(spec.split_names)
        # The eval holds out `[eval].splits` (default: every split the run trains on). Each must be
        # one the run TRAINS ON — a row test-side in such a split is outside the training universe
        # (train-side in every training split) by construction — and one the view HAS. Before v6
        # the rule was equality with the view's splits; a v6 run trains on all five slices and a
        # curriculum reads one, so the eval set may be any non-empty subset (WP-C, 2026-10-19).
        want = tuple(es.splits) if es.splits else train_splits
        if not want:
            raise RunError("[eval] on a v5e view needs a split to hold out: data.split names none "
                           "and [eval].splits names none")
        not_trained = [s for s in want if s not in train_splits]
        if not_trained:
            raise RunError(
                f"[eval] on a v5e view holds out {list(want)}, but data.split = {spec.split!r} "
                f"does not train on {not_trained}: a row test-side there may be train-side in "
                "every split the run DOES train on, so the eval would score rows that population "
                "trains on. Name only splits the run trains on.")
        missing = [s for s in want if s not in view_splits]
        if missing:
            raise RunError(f"[eval] holds out {missing}, which the view's splits.json does not "
                           f"have (it has {list(view_splits)})")
        ev = InLoopEval.build(
            eval_spec=es, run_spec=spec, source=source,
            decls=[str(int(c)) for c in source.shard.const.tolist()],
            assignment=doc["assignment_by_id"], device=device, shard=spec.shard,
            corpus_id=str(source.info.get("view_id") or ""), splits=want)
        # THE PROPERTY, CHECKED RATHER THAN ARGUED: no held-out row is in the training universe.
        universe = getattr(source, "universe", None)
        if universe is not None:
            leak = sorted(set(ev.design.rows) & set(int(r) for r in universe))
            if leak:
                raise RunError(f"[eval] on a v5e view: {len(leak)} held-out rows are in the "
                               f"training universe (first {leak[:5]}); refusing a curve that "
                               "scores rows the run trains on")
        return ev
    reader = ShardReader(shard_dir)
    return InLoopEval.build(
        eval_spec=es, run_spec=spec, source=source, decls=reader.decls,
        assignment=load_assignment(shard_dir), device=device,
        shard=spec.shard, corpus_id=str(reader.manifest.corpus_id))


def _objective_for(spec: RunSpec, source: Any = None) -> Any:
    """The run's objective. A tree tier's is its source's (`TreeSource.objective`): the tree
    objectives need the layout and legality tables only the sidecar-backed source holds, so a tree
    spec without one is refused rather than handed a flat objective it would silently train."""
    from scmd.model.objective import ArObjective, MdlmObjective
    from scmd.model.scmd import TIERS

    if getattr(TIERS.get(spec.model_tier), "dv", False):
        return _dv_objective_for(spec)
    if getattr(TIERS.get(spec.model_tier), "tree", False):
        if source is None or not hasattr(source, "objective"):
            raise RunError(f"model tier {spec.model_tier!r} is a tree tier: its objective is built "
                           "by its TreeSource (scmd.train.tree), which was not passed")
        return source.objective(seed=spec.seed)
    if spec.arm == "ar":
        # X-074 (ruled 2026-10-13): `ar_scoring = "natural"` scores the proof and its `<eos>` only.
        # `all` (the default) is `ArObjective()` as every AR run before it trained, bit for bit.
        return ArObjective(scoring=spec.ar_scoring)
    return MdlmObjective(p_tac=spec.p_tac, seed=spec.seed,
                         ptr_aux_weight=spec.ptr_aux_weight, pad_weight=spec.pad_weight,
                         pad_norm=spec.pad_norm, eos_terminator=spec.eos_terminator,
                         t_weight=spec.t_weight, cart_p=spec.cart_p,
                         cart_prefix=spec.cart_prefix, p_block=spec.p_block,
                         block_len=spec.block_len, block_unit=spec.block_unit)


def _dv_objective_for(spec: RunSpec) -> Any:
    """A6's objective (`DvObjective`): `p_tac`, the seed, and the two P17 knobs A0 trains with
    (`eos_terminator`, `pad_weight`). Every other objective knob is REFUSED on a DV tier rather than
    ignored — each is a second decision for A6 and would be its own arm."""
    from scmd.model.objective import DvObjective

    if spec.arm != "scmd":
        raise RunError(f"run.arm = {spec.arm!r} on a DV tier: A6's AR form is a second design, not a "
                       "combination (ScmdConfig refuses causal=True under dv)")
    off = {"ptr_aux_weight": (spec.ptr_aux_weight, 0.0), "pad_norm": (spec.pad_norm, "base"),
           "t_weight": (spec.t_weight, "inv_t"), "cart_p": (spec.cart_p, 0.0),
           "p_block": (spec.p_block, 0.0)}
    bad = [f"{k} = {v!r}" for k, (v, want) in off.items() if v != want]
    if bad:
        raise RunError(f"objective knob(s) {bad} on a DV tier: DvObjective implements p_tac, "
                       "eos_terminator and pad_weight only; the rest are refused, not ignored")
    return DvObjective(p_tac=spec.p_tac, seed=spec.seed, eos_terminator=spec.eos_terminator,
                       pad_weight=spec.pad_weight)


# ══ `[S12]`'s three declared measurements ════════════════════════════════════════════════════════
def s12_measurements(detail: Mapping[str, Any], gate: Mapping[str, Any]) -> list[dict[str, Any]]:
    """`[S12].required_measurements`, in `scmd.train.cli.s11_measurements`'s row shape.

    THE COMPUTATION IS HERE; THE COMMAND IS NOT (GAP-M5-008). `tools/scoreboard.py` refuses `green`
    when a stage's `required_measurements` are absent from the JSON handed to `make report`, and the
    natural home for an `s12-gate` subcommand is `scmd/train/cli.py`, which this stage was scoped out
    of. Putting the arithmetic here means the missing half is three lines of wiring rather than the
    work — and it means the row TEXT, which is where a report says what a number means, is committed
    beside the code that produces it rather than written later from memory.

    `detail` carries whatever was measured: `store` (`write_overhead_frac`, `query_ms`, `n_rows`) and
    `mfu` (`max`, `n_steps`, `flops`, `step_ms`, `peak_tflops`). A missing key produces no row, which
    is what makes the report render INCOMPLETE rather than green-while-silent.
    """
    on = f" [{detail['host']}]" if detail.get("host") else ""
    rows: list[dict[str, Any]] = []

    def row(key: str, measured: Any, target: Any, tol: str, source: str, ok: bool) -> dict[str, Any]:
        return {"key": key, "measured": measured, "target": target, "tol": tol, "source": source,
                "verdict": "pass" if ok else "fail"}

    st = detail.get("store")
    if st is not None:
        want = float(gate["write_overhead_frac_max"])
        rows.append(row(
            "metrics.write_overhead_frac", st["write_overhead_frac"], want, "<=",
            f"wall time inside the store as a fraction of a {st['step_ms']} ms step{on}, over "
            f"{st['n_writes']} step rows. The record is one `os.write` of one complete line to an "
            "O_APPEND fd and the index is one INSERT at `synchronous=NORMAL` under WAL; an fsync per "
            "step would be a real fraction of the 0.68 ms this budget allows, which is why `fsync` "
            "is a constructor flag defaulted off and priced rather than switched on by reflex",
            float(st["write_overhead_frac"]) <= want))
        want_ms = float(gate["query_ms_max"])
        rows.append(row(
            "metrics.query_ms", st["query_ms"], want_ms, "<=",
            f"best of 5 `latest()` calls on a {st['n_rows']}-row store{on}. A property of the SCHEMA "
            "rather than of the host: `step_metric` is `WITHOUT ROWID` with `PRIMARY KEY (run_id, "
            "step)`, so the rows are clustered on the only access pattern anyone has, and the EAV "
            "side is covered by `eval_latest`. Both halves are index seeks whose cost does not grow "
            "with the table, which is why the row count is a parameter",
            float(st["query_ms"]) <= want_ms))

    mf = detail.get("mfu")
    if mf is not None:
        ok = bool(gate.get("mfu_le_one", True))
        rows.append(row(
            "train.mfu_reported", mf["max"], 1.0, "<=",
            f"largest MFU over {mf['n_steps']} logged steps{on}, from a HAND-WRITTEN FLOP count of "
            f"{mf['flops']:.4g} FLOPs/example (six named terms in `flops_per_example`, checked "
            "against an independent recount in `test_train_run.py`) at "
            f"{mf['step_ms']:.1f} ms/step against a {mf['peak_tflops']} TFLOPS peak. §2.2 takes the "
            "definition from `chowdhery2022palm` and EXCLUDES rematerialisation; a value above 1 "
            "means the FLOP count is wrong, not that the card exceeded its own peak, and "
            "`metrics.mfu` raises rather than returning it. The numerator is scaled by the examples "
            "each step actually carried, because the epoch's short final step carries 4 of 64 "
            "(GAP-M5-005)",
            (float(mf["max"]) <= 1.0) if ok else True))
    return rows


# ══ CLI ══════════════════════════════════════════════════════════════════════════════════════════
def _run_id_for(args: argparse.Namespace) -> str:
    """The run id this invocation continues, or `""` to mint a fresh one.

    THE CLAUSE THAT MAKES `Restart=on-failure` WORK. The unit's `ExecStart` carries `--resume` and
    `--run-id-file`, and without reading that file back a restart would mint a NEW id, look for
    checkpoints in a NEW empty directory, find none, and silently begin a 2.4-day run again from
    step 0 — with the first run's 40 hours still on disk under a different name.

    Reading a stale file when the operator meant to start something different is refused rather than
    obeyed, and by the store rather than by a heuristic here: `config_hash` is in
    `IMMUTABLE_PROVENANCE`, so reopening that id under a changed config raises `ProvenanceDrift`
    naming both hashes. Changing the config is the only way to mean "a different run", and it is
    exactly what that check sees.
    """
    if args.run_id:
        return str(args.run_id)
    if args.resume and args.run_id_file:
        p = Path(args.run_id_file)
        if p.is_file() and p.read_text(encoding="utf-8").strip():
            return p.read_text(encoding="utf-8").strip()
    return ""


def cmd_run(args: argparse.Namespace) -> int:
    spec = RunSpec.load(args.config, args.set or ())
    cfg = load_host_config(args.host or None)

    if args.dry_run:
        from scmd.model.scmd import TIERS

        # A missing shard is REPORTED here, not raised. `--dry-run` exists to inspect a config on
        # whatever host you are on, and the laptop has no `$data_root/shards` at all — a traceback
        # would make the one command whose job is "resolve and print" the one that cannot run.
        try:
            shard: dict[str, Any] = shard_identity(cfg, spec)
        except RunError as exc:
            shard = {"unavailable": str(exc)}
        # AND THE DEVICE IS REPORTED HERE TOO, for the reason the shard is, three lines up. F-17's
        # refusal lives in `resolve_device`, and on a host whose card is gone it fires — which made
        # `--dry-run` the one command that could not run on the one host that emits reports. node1's
        # card left the bus on 2026-08-24 and this test has been red ever since, dragging every
        # report emitted from node1 to RED with it for a reason having nothing to do with the stage.
        #
        # THE REFUSAL IS NOT WEAKENED. It still fires in `build_runner` (`resolve_device` at :1514),
        # which is the path that allocates, trains and would have produced the multi-day CPU
        # baseline F-17 exists to prevent. What changes is that "resolve and print" prints the
        # refusal instead of raising it — the same treatment `shard_identity` already gets, and the
        # `--dry-run` docstring's own stated purpose.
        try:
            device: str = resolve_device(spec)
        except RunError as exc:
            device = f"REFUSED: {exc}"
        flop_cfg = TIERS[spec.model_tier]
        if flop_cfg.tree:
            # D25: priced at the sidecar's vocabulary; an unreadable sidecar is REPORTED, as a
            # missing shard is above, and the count falls back to the tier without the n_cons term.
            try:
                flop_cfg, _kw = _tree_model_config(spec, cfg)
            except RunError as exc:
                shard = {**shard, "tree_vocab_unavailable": str(exc)}
        print(json.dumps({"spec": spec.as_dict(), "host": cfg.name,
                          "device": device, "shard": shard,
                          "flops_per_example": flops_per_example(flop_cfg).as_dict()},
                         indent=2, sort_keys=True, default=str))
        return 0

    branch_from = str(getattr(args, "branch_from", "") or "")
    stop_at = int(getattr(args, "stop_at_step", 0) or 0)
    if branch_from:
        from scmd.train import ckpt as ckpt_mod

        if not args.run_id:
            raise RunError("--branch-from needs an explicit --run-id: a branch is a NEW run and "
                           "its id is its name in the record (the trunk's id is refused)")
        try:
            parent = ckpt_mod.read_meta(Path(branch_from))
        except ckpt_mod.CheckpointError as exc:
            raise RunError(f"--branch-from {branch_from}: {exc}") from exc
        if parent.run_id and parent.run_id == str(args.run_id):
            raise RunError(f"--branch-from {branch_from} carries run id {parent.run_id!r}, the "
                           "same as --run-id: a branch may not reuse its parent's id (use --resume "
                           "to continue the parent, or a new --run-id for the branch)")
    if stop_at and args.steps:
        raise RunError("--stop-at-step and --steps are two caps on one run; give one. "
                       "--stop-at-step is ABSOLUTE (optimizer step N), --steps relative to the "
                       "resumed step")
    if stop_at < 0:
        raise RunError(f"--stop-at-step must be >= 0 (0 = the schedule's end), got {stop_at}")
    # Where the run ends. `--stop-at-step` is absolute and `--steps` relative; with neither, the
    # SCHEDULE's end (`spec.schedule_steps`: `optim.schedule_total_steps` when set, else
    # `total_steps`), not `epochs x steps_per_epoch`, which a WSD trunk's epochs only have to cover —
    # an uncapped launch trained on at the floor LR past it (V07-02: the unit's trunk 2,452 steps, an
    # uncapped 1x branch 507,052). The start event records the cap the run was launched with.
    if args.steps:
        stop: dict[str, Any] = {"by": "--steps", "steps": int(args.steps)}
    elif stop_at:
        stop = {"by": "--stop-at-step", "at_step": stop_at}
    else:
        stop = {"by": "optim.schedule_total_steps" if spec.schedule_total_steps else "total_steps",
                "at_step": spec.schedule_steps}

    store = metrics_mod.MetricStore.for_host(cfg)
    runner: Runner | None = None
    try:
        runner = build_runner(spec, cfg, store=store, run_id=_run_id_for(args),
                              gate=bool(args.gate), branch_from=branch_from, stop=stop)
        if args.run_id_file:
            Path(args.run_id_file).parent.mkdir(parents=True, exist_ok=True)
            Path(args.run_id_file).write_text(runner.run_id + "\n", encoding="utf-8")
        print(f"run {runner.run_id}  device={runner.device}  "
              f"{spec.steps_per_epoch} steps/epoch x {spec.epochs} = {spec.total_steps}",
              file=sys.stderr, flush=True)
        if branch_from:
            at = runner.branch_from(Path(branch_from))
            print(f"branched at step {at} (lineage: {runner.trainer.lineage})",
                  file=sys.stderr, flush=True)
        elif args.resume:
            at = runner.resume_latest()
            print(f"resumed at step {at}" if at is not None else "no checkpoint to resume from",
                  file=sys.stderr, flush=True)
        else:
            runner.refuse_stale_index()
        want = (int(args.steps) if args.steps
                else max(0, int(stop["at_step"]) - runner.trainer.step))
        with runner.handle:
            runner.fit(want)
            runner.checkpoint()
        print(f"step {runner.trainer.step}  logged {runner.n_logged}  "
              f"skipped {runner.n_skipped}", file=sys.stderr, flush=True)
        # NOT `finish_run` — `ExecStopPost=finalize` writes the terminal status, and a run that
        # marked itself finished would make a killed run and a completed one look the same.
        return 0
    finally:
        if runner is not None:
            runner.close()
        store.close()


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="python -m scmd.train.run", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True, help="a file under configs/")
    ap.add_argument("--host", default="")
    ap.add_argument("--set", action="append", default=[], metavar="a.b=v",
                    help="override a resolved key; a key that does not exist is an error")
    ap.add_argument("--steps", type=int, default=0,
                    help="0 = the schedule's end (optim.schedule_total_steps, else total_steps)")
    ap.add_argument("--resume", action="store_true", help="continue from the newest valid ckpt")
    ap.add_argument("--gate", action="store_true",
                    help="R4-grade: refuses a dirty tree, a synthetic corpus and an unnamed card")
    ap.add_argument("--run-id", default="", help="reuse an existing run id (with --resume)")
    ap.add_argument("--run-id-file", default="",
                    help="the unit's handle on this run: written at start, read back by "
                         "ExecStopPost=finalize, and read back by --resume so a restart continues "
                         "the run rather than starting a second one")
    ap.add_argument("--dry-run", action="store_true", help="resolve and print, allocate nothing")
    ap.add_argument("--branch-from", default="", metavar="STEM",
                    help="start THIS config (a new --run-id) from a trunk's checkpoint stem, "
                         "e.g. <data_root>/runs/<trunk>/ckpt/step_00123456; only the LR schedule's "
                         "tail may differ from the trunk's config (see the module docstring)")
    ap.add_argument("--stop-at-step", type=int, default=0, metavar="N",
                    help="stop at ABSOLUTE optimizer step N (0 = the schedule's end); "
                         "unlike --steps it does not over-shoot when the same argv is relaunched")
    ap.set_defaults(func=cmd_run)
    return ap


def main(argv: Sequence[str] | None = None) -> int:
    """A refusal prints its reason and exits 2; it does not print a traceback.

    The reader is `journalctl -u scmd-train@pilot40m` at 3 a.m., and every `RunError` in this file
    already says what is wrong and what to do about it. A stack trace above that message buries it
    and adds nothing — the frame that raised is never the interesting part of a refusal. Exit 2
    rather than 1 so `Restart=on-failure` can be told apart from a training divergence if anyone
    ever wants to; systemd restarts on both, and the run record says which.
    """
    from scmd.common.schemas import SchemaMismatch

    args = build_parser().parse_args(list(argv) if argv is not None else None)
    try:
        return int(args.func(args))
    except (RunError, config_mod.ConfigError, SchemaMismatch, daemon_mod.DaemonError,
            metrics_mod.MetricError) as exc:
        # Every one of these already says what is wrong and what to do about it. A `ConfigError` is
        # here for the same reason as a `RunError`: `--set optim.lr_peak=3e-4` against a config whose
        # key is `optim.peak_lr` is the failure `test_common_config.py` calls the sharpest in the
        # repo, and its message names the available keys — which is the whole answer.
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


__all__ = [
    "ARMS",
    "FlopCount",
    "HeldoutEvalFailed",
    "MATCHED_FIELDS",
    "RunError",
    "RunPaths",
    "RunSpec",
    "Runner",
    "ShardSource",
    "SyntheticSource",
    "build_provenance",
    "build_runner",
    "check_declared_card",
    "check_host_allows",
    "flops_per_example",
    "matched_pair_diff",
    "resolve_device",
    "s12_measurements",
    "shard_identity",
    "tokenizer_identity",
]


if __name__ == "__main__":
    raise SystemExit(main())
