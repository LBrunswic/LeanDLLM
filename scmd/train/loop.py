"""S11's training loop: four orderings, one accumulation rule, and no scheduler state.

THE FAILURE THIS WHOLE PHASE IS BUILT AROUND
────────────────────────────────────────────
A run that silently diverges after a crash produces a loss curve describing a trajectory that never
happened, and nothing downstream can detect it. Every design decision in this file is downstream of
that sentence: the accumulation is exact rather than approximately right, the LR is a closed form
rather than an object with state, the data position is a digest rather than a counter, and a
non-finite loss stops the step instead of poisoning the moments.

THE ACCUMULATION RULE, WHICH IS THE ONE THING NOT TO GET WRONG
─────────────────────────────────────────────────────────────
The loss of a batch is a SUM over masked positions divided by the number of them:

    L(batch) = Σ_i w_i · ce_i / Σ_i w_i          (w_i = 1 under uniform weighting, 1/t under §6's)

Split that batch into micro-batches and the familiar `loss = loss / accum_steps; loss.backward()`
computes a MEAN OF MEANS, which equals the true value if and only if every micro-batch carries the
same Σw. Masked-token counts are drawn per example, so they never do. The error is O(1), it
silently reweights the corpus — under `1/t` weighting, towards whichever micro-batches happened to
draw large `t` — and it passes the obvious test, because the obvious test uses equal counts.
`[S11]`'s `do_not_proceed_if` names this explicitly and the gate is measured at 10 vs 90.

What this loop does instead: each micro-batch backprops its own **unnormalised sum**, the loop adds
up the denominators, and after the last micro-batch every gradient is scaled by `1/Σ denom` in one
pass. That is exact — `∇(Σ_m S_m / D) = (1/D) Σ_m ∇S_m` holds because `D` is a count, not a function
of the parameters — and it needs no foreknowledge of the split, which a pre-scaled version would.

THE FOUR ORDERINGS, EACH OF WHICH IS A TEST
───────────────────────────────────────────
1. **`set_epoch` before the epoch's iterator.** `IndexStream` refuses to hand out indices before an
   epoch is set, because the classic sampler bug is not a wrong order — it is the SAME order every
   epoch, which looks like a healthy run with a suspiciously good training loss.
2. **Clip on unscaled grads, after accumulation.** Clipping a micro-batch clips a quantity that is
   not the update, and clipping before `GradScaler.unscale_` clips the scale factor.
3. **EMA once per optimizer step**, not per micro-batch — at `accum = 4` the latter runs the average
   4× fast, shortening its horizon from 1,000 steps to 250 with nothing anywhere looking wrong. The
   loop asserts `ema.n_updates == step` after every step rather than trusting the call site.
4. **LR from a step-indexed closed form**, so a resume needs no scheduler state at all. There is no
   `scheduler.state_dict()` in the checkpoint because there is no scheduler; `lr(step)` is a
   function, and a function cannot be restored wrong.

`steps_per_epoch` AND `total_steps` ARE RE-DERIVED, AND THE SUPERSESSION IS DISCLOSED
────────────────────────────────────────────────────────────────────────────────────
`[S11.thresholds]` pre-registers `steps_per_epoch = 2848` and `total_steps = 284800`, both derived
in §8.1 from **182,250** examples/epoch — which was §3.2's *v1* source-regex parse count. The corpus
this loop actually trains on is `corpus_v2` (`corpus_id 9831f3a0501bc66a`), **192,836** examples
(`shard.n_examples`, `reports/S8b-M2-dataset.json`). Both keys therefore move, and they move here
rather than silently:

    pre-registered   ceil(182,250 / 64) = 2,848        2,848 × 100 = 284,800
    corpus_v2        ceil(192,836 / 64) = 3,014        3,014 × 100 = 301,400   (+5.83%)

The *rule* is unchanged — `ceil(examples / effective_batch)`, 100 epochs — and it is the rule that
was pre-registered in substance, so `steps_per_epoch()` is a function here and the two constants are
its two instantiations. `EFFECTIVE_BATCH` stays 64: §8.1 reaches it as micro 16 × accum 4 and §8.2
as 32 × 2, and P4's re-measurement of the micro-batch at the new 5,248-token encoder geometry moves
the split without moving the product — which is exactly why the derivation is written against the
effective batch and not against the micro-batch.

WEIGHT DECAY: A DISCLOSED DEVIATION FROM §8.1
────────────────────────────────────────────
§8.1 says `wd = 0.1` and says nothing about which parameters it applies to. This loop excludes
LayerNorm gains and biases, every bias, and every `nn.Embedding` — the convention §8.1 omits, pinned
in `plan/P5-train/objective.md` as a deviation to record rather than to assume. One consequence
worth stating out loud because it is not obvious: the vocab head is TIED to the token embedding
(`scmd.model.Scmd.decode` does `F.linear(x, encoder.emb.weight)`), so excluding embeddings also
leaves the output projection undecayed. That is a real choice, not an oversight; the alternative —
decaying a table that is also an embedding — is the one GPT-2's own code makes, and either can be
defended. What cannot be defended is not knowing which one is running, so `param_groups()` returns
the split and `TrainConfig.resolved()` carries it into every checkpoint.

WHAT THIS MODULE DELIBERATELY DOES NOT OWN
──────────────────────────────────────────
**The objective.** `loss_fn` is injected. §9's matched comparison is two arms differing in one flag,
and the AR arm's loss is not the diffusion NELBO — a loop that owned the objective would need a
branch in it, and that branch is where "matched" quietly stops being true. S10 supplies both:
`scmd.model.objective.MdlmObjective.terms` and `ArObjective.terms` satisfy `LossFn` as they stand,
because `LossTerms` carries the same five fields `MicroLoss` does. The contract is stated here
anyway, in `MicroLoss`, so that the accumulation gate can be measured against an objective simple
enough to have a hand-derived answer — and so that a future objective has something to conform to
rather than a call site to imitate.

**The DataLoader.** `IndexStream` owns the epoch's *composition* — the permutation, its digest, and
the cursor — because that is what has to be in the checkpoint. Materialising indices into tensors is
`make_batch`, and the six-worker `DataLoader` that will call it belongs to S12's `run.py` along with
the GPU lease, the systemd units and the intruder poll.

**The store.** `scmd.train.metrics` is the sink and it is complete; this loop hands it a `StepRow`
per step, with the PRE-clip gradient norm, because a post-clip norm is capped at the threshold by
construction and makes R8 undetectable.
"""

from __future__ import annotations

import dataclasses
import hashlib
import math
import sys
import time
from array import array
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final, Protocol

import torch
from torch import Tensor, nn

from scmd.common.ids import config_hash as _config_hash
from scmd.common.rng import derive as _derive
from scmd.common.rng import epoch_seed as _epoch_seed
from scmd.common.rng import python_random
from scmd.common.schemas import K_MAX, LP, LT, LY
from scmd.train import ckpt as ckpt_mod
from scmd.train import metrics as metrics_mod
from scmd.train.ckpt import DataPosition
from scmd.train.curriculum import phase_of as _phase_of
from scmd.train.ema import Ema

# ══ the schedule's arithmetic ════════════════════════════════════════════════════════════════════
#: §8.1 reaches 64 as micro 16 × accum 4, §8.2 as 32 × 2. Every derived count below is a function of
#: the EFFECTIVE batch, so P4's re-measurement of the micro-batch at the 5,248-token geometry moves
#: the split without moving a single step count.
EFFECTIVE_BATCH: Final[int] = 64
#: §8.1's 100 epochs — C2's repetition budget, `prabhudesai2025diffusion`'s regime.
EPOCHS: Final[int] = 100

#: What `[S11.thresholds]` was pre-registered against: §3.2's v1 source-regex parse count.
SPEC_EXAMPLES: Final[int] = 182_250
SPEC_STEPS_PER_EPOCH: Final[int] = 2_848
SPEC_TOTAL_STEPS: Final[int] = 284_800

#: What ships. `shard.n_examples` in `reports/S8b-M2-dataset.json`, whose `corpus_id` is below;
#: `tests/unit/test_train_loop.py` reads both out of the committed report rather than trusting this
#: line, so the disclosure cannot rot into a comment that used to be true.
CORPUS_V2_EXAMPLES: Final[int] = 192_836
CORPUS_V2_ID: Final[str] = "9831f3a0501bc66a"


def steps_per_epoch(n_examples: int, effective_batch: int = EFFECTIVE_BATCH) -> int:
    """`ceil(n / batch)` — the last step of an epoch is short, and it is still a step.

    Truncating instead (`n // batch`) would drop up to 63 examples every epoch, 6,300 over the run,
    chosen by nothing but the shuffle. `IndexStream` produces exactly this many steps per epoch by
    construction: it stops at the epoch boundary rather than letting one optimizer step straddle two
    epochs, which is what makes this closed form and the loop's behaviour the same number.
    """
    if n_examples <= 0 or effective_batch <= 0:
        raise ValueError(f"n_examples and effective_batch must be positive, got {n_examples}, "
                         f"{effective_batch}")
    return -(-int(n_examples) // int(effective_batch))


def total_steps(n_examples: int, *, epochs: int = EPOCHS,
                effective_batch: int = EFFECTIVE_BATCH) -> int:
    return steps_per_epoch(n_examples, effective_batch) * int(epochs)


#: The two instantiations, side by side, so the supersession is a value someone can import rather
#: than a paragraph they have to find.
STEPS_PER_EPOCH_V2: Final[int] = steps_per_epoch(CORPUS_V2_EXAMPLES)          # 3,014
TOTAL_STEPS_V2: Final[int] = total_steps(CORPUS_V2_EXAMPLES)                  # 301,400


# ══ learning rate ════════════════════════════════════════════════════════════════════════════════
def _unit_hash(step: int) -> float:
    """splitmix64 of the step, in [0, 1). Deterministic, platform-independent, no RNG state."""
    z = (int(step) + 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    z ^= z >> 31
    return (z >> 11) / float(1 << 53)


@dataclass(frozen=True)
class LrSchedule:
    """§8.1's warmup + cosine, as a pure function of the step index.

    Two boundary values are pre-registered and both are exact here rather than approached:
    `lr(warmup_steps) == peak` (`[S11].lr_at_warmup_end = 3e-4`) and `lr(total) == floor`
    (`lr_floor = 3e-5`). Past `total` it stays at the floor rather than turning back up, which is
    what a naive `cos` on an unclamped progress does after an over-run.

    Warm-up is `(step + 1) / warmup`, not `step / warmup`. The difference is one step and it is not
    cosmetic: at `lr = 0` the first optimizer step is a no-op that still advances Adam's own step
    counter, so the bias correction spends the rest of the run correcting for a step that did
    nothing.
    """

    peak: float
    floor: float
    warmup_steps: int
    total_steps: int
    #: P17. `"cosine"` is §8.1's schedule, bitwise. `"wsd"` is warmup-stable-decay
    #: (`hu2024minicpm`, `hagele2024cooldown`): hold `peak` until `total · (1 − decay_frac)`, then
    #: decay to `floor` over the last `decay_frac` of the run with `decay_shape` ∈ {linear, sqrt
    #: (hagele's 1−sqrt), cosine}. Both keys are dropped from `as_dict()` at their defaults.
    shape: str = "cosine"
    decay_frac: float = 0.0
    decay_shape: str = "linear"
    #: P17 Phase 0b · D — a SPREAD of learning rates along the descent, after warmup, multiplying the
    #: base schedule: `"loguniform"` draws a per-step multiplier `ratio ** h(step)` with `h` a hash of
    #: the step in [0, 1) (so it is a pure function of the step and bitwise resume holds);
    #: `"cycle"` alternates `block` steps at `ratio` and `block` steps at 1. Low-LR stretches let the
    #: directions whose preconditioned curvature sits above 38/η at full LR relax (ODE-like), high ones
    #: keep the diffusive progress; PEAK-matched, so Σ η is below the control's and that is disclosed.
    spread: str = "none"
    spread_ratio: float = 1.0
    spread_block: int = 0

    def __post_init__(self) -> None:
        if self.spread not in ("none", "loguniform", "cycle"):
            raise ValueError(f"spread must be none/loguniform/cycle, got {self.spread!r}")
        if self.spread != "none" and not 0.0 < self.spread_ratio < 1.0:
            raise ValueError(f"spread needs spread_ratio in (0, 1), got {self.spread_ratio}")
        if self.spread == "cycle" and self.spread_block <= 0:
            raise ValueError("spread = cycle needs spread_block > 0")
        if self.shape not in ("cosine", "wsd"):
            raise ValueError(f"shape must be 'cosine' or 'wsd', got {self.shape!r}")
        if self.decay_shape not in ("linear", "sqrt", "cosine"):
            raise ValueError(f"decay_shape must be linear/sqrt/cosine, got {self.decay_shape!r}")
        if self.shape == "wsd" and not 0.0 < self.decay_frac <= 1.0:
            raise ValueError(f"wsd needs decay_frac in (0, 1], got {self.decay_frac}")
        if self.warmup_steps < 0 or self.total_steps <= 0:
            raise ValueError(f"warmup_steps >= 0 and total_steps > 0 required, got "
                             f"{self.warmup_steps}, {self.total_steps}")
        if self.warmup_steps >= self.total_steps:
            raise ValueError(
                f"warmup ({self.warmup_steps}) must be shorter than the run ({self.total_steps}); "
                "otherwise the cosine never runs and the floor is never reached")
        if not 0 < self.floor <= self.peak:
            raise ValueError(f"require 0 < floor <= peak, got floor={self.floor}, peak={self.peak}")

    def lr(self, step: int) -> float:
        base = self._base_lr(step)
        if self.spread == "none" or int(step) < self.warmup_steps:
            return base
        return base * self.spread_multiplier(int(step))

    def spread_multiplier(self, step: int) -> float:
        if self.spread == "loguniform":
            return self.spread_ratio ** _unit_hash(step)
        if self.spread == "cycle":
            k = (step - self.warmup_steps) // self.spread_block
            return self.spread_ratio if k % 2 == 0 else 1.0
        return 1.0

    def _base_lr(self, step: int) -> float:
        s = int(step)
        if s < 0:
            raise ValueError(f"step must be non-negative, got {s}")
        if s < self.warmup_steps:
            return self.peak * (s + 1) / self.warmup_steps
        if self.shape == "wsd":
            start = self.decay_start
            if s < start:
                return self.peak
            p = min(1.0, (s - start) / max(1, self.total_steps - start))
            if self.decay_shape == "linear":
                f = 1.0 - p
            elif self.decay_shape == "sqrt":
                f = 1.0 - math.sqrt(p)
            else:
                f = 0.5 * (1.0 + math.cos(math.pi * p))
            return self.floor + (self.peak - self.floor) * f
        progress = (s - self.warmup_steps) / max(1, self.total_steps - self.warmup_steps)
        progress = min(1.0, progress)
        return self.floor + 0.5 * (self.peak - self.floor) * (1.0 + math.cos(math.pi * progress))

    @property
    def decay_start(self) -> int:
        """First step of the decay phase: `total` for cosine (it has no stable phase)."""
        if self.shape != "wsd":
            return self.warmup_steps
        return max(self.warmup_steps, int(round(self.total_steps * (1.0 - self.decay_frac))))

    def as_dict(self) -> dict[str, Any]:
        d = dataclasses.asdict(self)
        if self.shape == "cosine":
            for k in ("shape", "decay_frac", "decay_shape"):
                d.pop(k, None)
        if self.spread == "none":
            for k in ("spread", "spread_ratio", "spread_block"):
                d.pop(k, None)
        return d


def schedule_from_resolved(resolved: Mapping[str, Any]) -> LrSchedule:
    """The `LrSchedule` a checkpoint's `config_resolved` describes — a TRUNK's, for `--branch-from`.

    Reads the keys `TrainConfig.resolved()` writes, with the same omission rule in reverse: a P17 key
    absent from the dict is at its default (`_P17_TRAIN_DEFAULTS`), and the anneal length is
    `derived.schedule_steps` when recorded, else `derived.total_steps`.
    """
    d = dict(resolved)
    p17 = {k: d.get(k, v) for k, v in _P17_TRAIN_DEFAULTS.items()}
    derived = d.get("derived", {})
    total = int(derived.get("schedule_steps", derived.get("total_steps", 0)))
    if total <= 0:
        raise ValueError("config_resolved carries no derived.total_steps; not a TrainConfig record")
    return LrSchedule(peak=float(d["peak_lr"]), floor=float(d["floor_lr"]),
                      warmup_steps=int(d["warmup_steps"]), total_steps=total,
                      shape=str(p17["schedule_shape"]), decay_frac=float(p17["decay_frac"]),
                      decay_shape=str(p17["decay_shape"]), spread=str(p17["lr_spread"]),
                      spread_ratio=float(p17["lr_spread_ratio"]),
                      spread_block=int(p17["lr_spread_block"]))


def require_lr_prefix(trunk: LrSchedule, branch: LrSchedule, step: int) -> None:
    """`--branch-from`'s continuity rule: the branch must reproduce the trunk's LR up to the branch
    step, and its decay may not have started before it.

    `branch.lr(k) == trunk.lr(k)` for EVERY `k <= step` — exact equality, not `isclose`, because
    both are the same closed form over the same `peak`/`warmup`, so a difference is a different
    schedule and not rounding. O(step): ~0.3M evaluations at the pilot's scale, well under a second,
    paid once per branch. And `branch.decay_start >= step`, which for a cooldown (`cooldown_recipe`)
    is `== step`: the branch's first step is the decay's first step. A cosine trunk fails the prefix
    test at `warmup_steps + 1` BY DESIGN — its LR has been falling since warmup ended, and no WSD
    branch can reproduce that without being the same cosine.
    """
    s = int(step)
    if s < 0:
        raise ValueError(f"step must be non-negative, got {s}")
    for k in range(s + 1):
        a, b = trunk.lr(k), branch.lr(k)
        if a != b:
            raise ckpt_mod.NotBranchable(
                f"cannot branch at step {s}: the branch schedule gives lr({k}) = {b!r} where the "
                f"trunk gave {a!r}. A branch continues the trunk's trajectory, so its LR must equal "
                f"the trunk's at every step up to the branch point (trunk shape {trunk.shape!r}, "
                f"decay_start {trunk.decay_start}; branch shape {branch.shape!r}, decay_start "
                f"{branch.decay_start}). A cosine trunk cannot be branched past its warmup.")
    if branch.decay_start < s:
        raise ckpt_mod.NotBranchable(
            f"cannot branch at step {s}: the branch schedule's decay starts at "
            f"{branch.decay_start} < {s}, i.e. before the branch point. Re-target the schedule "
            f"(`cooldown_recipe(step, decay_steps)`: schedule_total_steps = step + D, decay_frac = "
            "D / (step + D)) so the decay begins AT the branch.")


def cooldown_recipe(step: int, decay_steps: int) -> dict[str, Any]:
    """The `[optim]` overrides that make a WSD cooldown of `D` steps start exactly at `step`.

    `T' = s + D`, `decay_frac = D / T'`, `schedule_shape = "wsd"`; asserted rather than trusted,
    because `decay_start` is `round(T' · (1 − f'))` and the rounding is where an off-by-one would
    hide. The returned mapping is what a `configs/<trunk>-cd<D>.toml` declares under `[optim]`.
    """
    s, d = int(step), int(decay_steps)
    if s < 0 or d <= 0:
        raise ValueError(f"need step >= 0 and decay_steps > 0, got {s}, {d}")
    total = s + d
    frac = d / total
    start = int(round(total * (1.0 - frac)))
    if start != s:
        raise ValueError(f"cooldown_recipe({s}, {d}): round({total} * (1 - {frac!r})) = {start} "
                         f"!= {s}; the rounding does not land on the branch step")
    return {"schedule_shape": "wsd", "decay_frac": frac, "schedule_total_steps": total}


@dataclass(frozen=True)
class EpochSchedule:
    """The v6 generation's schedule, every read on a WHOLE EPOCH (`epoch_schedule`)."""

    n_examples: int
    batch: int
    spe: int                    # steps per epoch, ceil(n / batch)
    e1: int                     # the 1x read's epoch: the v5e budget, nearest whole epoch
    e3: int                     # the 3x read's epoch (the trunk's end)
    c1: int                     # the 1x cooldown, in epochs
    decay_frac: float           # c1 / e1: the trunk's and the 1x branch's WSD decay fraction
    ckpt_every: int             # one checkpoint per epoch
    read_1x: int                # e1 * spe: the 1x branch's last step
    read_3x: int                # e3 * spe: the trunk's last step
    branch_source: int          # (e1 - c1) * spe: the trunk checkpoint the 1x branch starts from
    trunk_decay_start: int      # (e3 - 3 c1) * spe
    stop16: int                 # 16 * spe: the stop clause's epoch-16 checkpoint

    def branch_overrides(self) -> list[str]:
        """The 1x branch's `--set` values over the arm's OWN config: both keys are schedule-tail keys
        `ckpt.BRANCH_ALLOWED` admits, and `run.epochs = e1` makes the branch's last checkpoint
        `epochs_completed == run_epochs`, the scorer's whole-epoch headline."""
        return [f"run.epochs={self.e1}", f"optim.schedule_total_steps={self.read_1x}"]

    def branch_source_stem(self, ckpt_dir: str | Path) -> Path:
        return ckpt_mod.stem_for(ckpt_dir, self.branch_source)


def epoch_schedule(n_examples: int, batch: int, *, base_steps: int = 252_300,
                   cool: float = 1 / 15) -> EpochSchedule:
    """R19 (the maintainer, 2026-10-25): every v6 read is a WHOLE EPOCH.

    WHY. `v5e-score` selects a headline checkpoint only where `epochs_completed == run_epochs`
    (the whole-epoch rule, ruled for [S43f]), and the stop clause reads "epoch 16". The r4 schedule
    read at fixed steps (252,300 and 756,900, a checkpoint every 8,410), none of which is a whole
    epoch at 8,629 steps/epoch, so no v6 arm could reach a verdict (WP-M V12-01, V12-07). The reads
    move to epochs instead of the scorer moving to steps.

    THE RULE, fixed before the v6b view's row count exists:
      * `spe = ceil(n / batch)` — the loader's steps per epoch;
      * `e1 = round(base_steps / spe)` — the 1x read is the epoch NEAREST the v5e `none` budget
        (252,300 steps = its 100 epochs x 2,523), so 1x stays compute-matched to v5e within half an
        epoch (disclosed per view);
      * `e3 = 3 e1` — the 3x read, the trunk's end;
      * `c1 = max(1, round(e1 / 15))` — r4's cooldown fraction (1/15), in whole epochs, and
        `decay_frac = c1 / e1` for BOTH the trunk (which then decays over its last 3 c1 epochs) and
        the 1x branch (r4: "the trunk's decay_frac is the branch's too");
      * one checkpoint per epoch, so the 1x branch's source `(e1 - c1) spe`, both reads and the
        epoch-16 stop clause are all checkpoint steps.
    Asserted rather than trusted: `LrSchedule.decay_start` is `round(T (1 - f))`, so each schedule's
    decay must round back onto its epoch boundary, and the branch must be `cooldown_recipe`'s.
    """
    n, b = int(n_examples), int(batch)
    if n <= 0:
        raise ValueError(f"n_examples must be positive, got {n}")
    if b <= 0:
        raise ValueError(f"batch must be positive, got {b}")
    spe = -(-n // b)
    e1 = max(1, int(math.floor(base_steps / spe + 0.5)))
    c1 = max(1, int(math.floor(e1 * cool + 0.5)))
    if c1 >= e1:
        raise ValueError(f"epoch_schedule({n}, {b}): the 1x read is epoch {e1} and its cooldown is "
                         f"{c1} epoch(s), which leaves no stable phase before the branch")
    e3 = 3 * e1
    frac = c1 / e1
    s = EpochSchedule(n_examples=n, batch=b, spe=spe, e1=e1, e3=e3, c1=c1, decay_frac=frac,
                      ckpt_every=spe, read_1x=e1 * spe, read_3x=e3 * spe,
                      branch_source=(e1 - c1) * spe, trunk_decay_start=(e3 - 3 * c1) * spe,
                      stop16=16 * spe)
    for total, start in ((s.read_1x, s.branch_source), (s.read_3x, s.trunk_decay_start)):
        got = int(round(total * (1.0 - frac)))
        if got != start:
            raise ValueError(f"epoch_schedule({n}, {b}): round({total} * (1 - {frac!r})) = {got} != "
                             f"{start}; the decay does not start on its epoch boundary")
    rec = cooldown_recipe(s.branch_source, c1 * spe)
    if rec["schedule_total_steps"] != s.read_1x:
        raise ValueError(f"epoch_schedule({n}, {b}): cooldown_recipe disagrees: {rec}")
    return s


# ══ optimizer ════════════════════════════════════════════════════════════════════════════════════
def param_groups(model: nn.Module, *, weight_decay: float) -> list[dict[str, Any]]:
    """§8.1's `wd = 0.1`, applied to matrices only — the deviation the plan asks to be recorded.

    Membership is decided by MODULE TYPE and tensor rank, never by name matching: a `no_decay` list
    built from substrings like `"norm"` or `"bias"` misses `pos_dec.weight` (an embedding whose name
    says neither) and catches `self.normaliser` (a weight matrix whose name says one). The rank test
    covers every bias and gain, the module test covers embeddings, and `PointerHead.balance` — R9's
    scalar — falls out on rank alone.
    """
    if weight_decay < 0.0:
        raise ValueError(f"weight_decay must be non-negative, got {weight_decay}")
    exempt_ids = {
        id(p)
        for m in model.modules() if isinstance(m, (nn.Embedding, nn.LayerNorm, nn.GroupNorm))
        for p in m.parameters(recurse=False)
    }
    decay: list[Tensor] = []
    no_decay: list[Tensor] = []
    for _, p in model.named_parameters():
        if not p.requires_grad:
            continue
        (no_decay if (p.dim() < 2 or id(p) in exempt_ids) else decay).append(p)
    groups = [{"params": decay, "weight_decay": float(weight_decay), "scmd_group": "decay"},
              {"params": no_decay, "weight_decay": 0.0, "scmd_group": "no_decay"}]
    return [g for g in groups if g["params"]]


def build_optimizer(model: nn.Module, cfg: TrainConfig, *,
                    fused: bool | None = None) -> torch.optim.AdamW:
    """§8.1's AdamW: `β = (0.9, 0.95)`, `eps = 1e-8`, `wd = 0.1`, fused on CUDA.

    `fused` defaults to "yes if every parameter is on CUDA" — the kernel refuses CPU tensors, and a
    hard-coded `fused=True` would make this function unusable in exactly the tier the unit tests run
    in. It changes throughput, not arithmetic.
    """
    if getattr(cfg, "optimizer", "adamw") != "adamw":
        from scmd.train import optim as optim_mod

        return optim_mod.build(model, optimizer=cfg.optimizer, lr=cfg.peak_lr,
                               weight_decay=cfg.weight_decay, betas=tuple(cfg.betas), eps=cfg.eps,
                               momentum=cfg.muon_momentum, fused=fused)
    groups = param_groups(model, weight_decay=cfg.weight_decay)
    if fused is None:
        fused = torch.cuda.is_available() and all(p.is_cuda for p in model.parameters())
    return torch.optim.AdamW(groups, lr=cfg.peak_lr, betas=tuple(cfg.betas), eps=cfg.eps,
                             fused=bool(fused))


# ══ config ═══════════════════════════════════════════════════════════════════════════════════════
#: P17's TrainConfig fields and their inert defaults — omitted from `resolved()` when at them.
_P17_TRAIN_DEFAULTS: Final[dict[str, Any]] = {
    "schedule_shape": "cosine", "decay_frac": 0.0, "decay_shape": "linear", "cooldown_beta2": 0.0,
    "optimizer": "adamw", "muon_momentum": 0.95, "sam_rho": 0.0, "sam_adaptive": False,
    "lr_spread": "none", "lr_spread_ratio": 1.0, "lr_spread_block": 0,
}


@dataclass(frozen=True)
class TrainConfig:
    """Everything a step depends on, resolved. Frozen, hashable, and stored inline in every meta.

    `resolved()` carries the DERIVED counts as well as the inputs. They are redundant by
    construction, which is the point: a change to the derivation in this file then shows up as a
    config drift on the next resume instead of as a run whose second half used a different
    `total_steps` than its first.
    """

    n_examples: int
    micro_batch: int = 32
    accum_steps: int = 2
    epochs: int = EPOCHS
    seed: int = 0
    peak_lr: float = 3e-4
    floor_lr: float = 3e-5
    warmup_steps: int = 2_000
    clip_norm: float = 1.0
    weight_decay: float = 0.1
    betas: tuple[float, float] = (0.9, 0.95)
    eps: float = 1e-8
    ema_decay: float = 0.999
    #: §5.4's basis: one example presents `Lt + K·Lp` encoder tokens and `Ly` decoder positions.
    #: 5,248 + 384 at the shipped geometry. Used only for `tok/s`, never for the loss.
    tokens_per_example: int = LT + K_MAX * LP + LY
    corpus_id: str = ""
    arm: str = "scmd"
    tier: str = "pilot40m"
    max_nonfinite_streak: int = 5
    #: What the LR cosine anneals over. 0 means `total_steps`, i.e. the full `epochs x
    #: steps_per_epoch` schedule, which is every run this project has ever made.
    #:
    #: IT IS OMITTED FROM `resolved()` WHEN 0, AND THAT IS LOAD-BEARING RATHER THAN TIDY.
    #: `ckpt.config_diff` unions the two key sets, so a key present in the new config and absent from
    #: a checkpoint written before it existed reads `<absent> -> 0` and `require_same_config` raises
    #: `ConfigDrift`. Adding this field unconditionally would therefore make every existing
    #: checkpoint unresumable — including the two finished R4 arms, whose provenance is in
    #: `IMMUTABLE_PROVENANCE`. Omitting the default keeps `resolved()` byte-identical for them while
    #: still RECORDING the value for any run that sets it, so a sweep arm resumed under a different
    #: schedule is still caught. See GAP-RUNS-019 and `RunSpec.schedule_steps`.
    schedule_total_steps: int = 0
    #: P17's objective knobs that are OFF their default, as sorted `(name, value)` pairs. Recorded
    #: so resuming under a different objective is a `ConfigDrift` rather than a silent change of
    #: loss mid-run, and so an eval can tell from a checkpoint whether it was trained with `<eos>`.
    #: OMITTED from `resolved()` when empty, for `schedule_total_steps`' reason: every checkpoint
    #: written before P17 must still resume.
    objective: tuple[tuple[str, Any], ...] = ()
    #: P17's optimiser and schedule arms. Every default is today's run and is OMITTED from
    #: `resolved()` (the `schedule_total_steps` rule), so every existing checkpoint still resumes.
    #:   schedule_shape / decay_frac / decay_shape   — `LrSchedule`'s WSD (see there);
    #:   cooldown_beta2 > 0                           — AdamW's beta2 switched to this value from the
    #:                                                  decay's first step (2508.01483);
    #:   optimizer = "muon_hybrid", muon_momentum     — `scmd.train.optim.HybridMuonAdamW`;
    #:   sam_rho > 0, sam_adaptive                    — `foret2021sam` / ASAM in `run_step`.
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
    #: V6 `[curriculum]` (`scmd.train.curriculum`): the resolved table plus the per-phase row
    #: counts and their digest, as sorted `(name, value)` pairs, so a resume under a different
    #: phase plan — or against a view whose family composition moved — is a `ConfigDrift`.
    #: OMITTED from `resolved()` when empty (the `schedule_total_steps` rule): every checkpoint
    #: written before the table existed must still resume.
    curriculum: tuple[tuple[str, Any], ...] = ()
    #: `[curriculum].total_steps`: under a curriculum an "epoch" is a pass over the CURRENT
    #: phase's rows, not over `n_examples`, so the run's length is declared rather than derived.
    #: 0 means `epochs × steps_per_epoch`, every run before V6. Omitted from `resolved()` at 0.
    total_steps_override: int = 0
    #: V6 `data.train_families` (X-080, arm A1): the family filter on the index stream, as sorted
    #: `(name, value)` pairs — `families`, `n_rows`, `rows_sha` — so a resume under another filter,
    #: or against a view whose family composition moved, is a `ConfigDrift` before the stream's
    #: digest is even consulted. NOT a length: `n_examples` stays the view's full trainable count
    #: and `total_steps` is A0's. OMITTED from `resolved()` when empty (the `schedule_total_steps`
    #: rule), so every checkpoint written before the key existed still resumes.
    train_families: tuple[tuple[str, Any], ...] = ()
    #: V6 `data.train_subsample` (X-088, arm A1b; ruling R12): the seeded uniform subsample on the
    #: index stream, as sorted `(name, value)` pairs — `n`, `seed`, `n_rows`, `rows_sha` — with
    #: `train_families`' semantics (not a length; a resume under another subsample or a moved view is
    #: a `ConfigDrift`). OMITTED from `resolved()` when empty.
    train_subsample: tuple[tuple[str, Any], ...] = ()

    def __post_init__(self) -> None:
        if self.micro_batch <= 0 or self.accum_steps <= 0:
            raise ValueError("micro_batch and accum_steps must be positive")
        if self.n_examples <= 0:
            raise ValueError("n_examples must be positive")
        if self.total_steps_override < 0:
            raise ValueError("total_steps_override must be >= 0")
        if bool(self.curriculum) != bool(self.total_steps_override):
            raise ValueError("`curriculum` and `total_steps_override` are set together or not at "
                             "all: a phase plan without a declared length, or a length without a "
                             "plan, is half a curriculum")

    @property
    def effective_batch(self) -> int:
        return self.micro_batch * self.accum_steps

    @property
    def steps_per_epoch(self) -> int:
        return steps_per_epoch(self.n_examples, self.effective_batch)

    @property
    def total_steps(self) -> int:
        return self.total_steps_override or self.steps_per_epoch * self.epochs

    @property
    def schedule_steps(self) -> int:
        """What the cosine anneals over. GAP-RUNS-019: this is NOT `--steps`, which caps how many
        steps run and left every sweep arm finishing at >= 99.98% of its peak LR."""
        return self.schedule_total_steps or self.total_steps

    def schedule(self) -> LrSchedule:
        return LrSchedule(peak=self.peak_lr, floor=self.floor_lr,
                          warmup_steps=self.warmup_steps, total_steps=self.schedule_steps,
                          shape=self.schedule_shape, decay_frac=self.decay_frac,
                          decay_shape=self.decay_shape, spread=self.lr_spread,
                          spread_ratio=self.lr_spread_ratio, spread_block=self.lr_spread_block)

    def resolved(self) -> dict[str, Any]:
        d = dataclasses.asdict(self)
        d["betas"] = list(self.betas)
        # Omitted at its default so a checkpoint written before the field existed still resumes —
        # see the field's own comment. `derived.schedule_steps` is likewise added only when it says
        # something `total_steps` does not.
        if not self.schedule_total_steps:
            d.pop("schedule_total_steps", None)
        if self.objective:
            d["objective"] = {k: v for k, v in self.objective}
        else:
            d.pop("objective", None)
        for k, default in _P17_TRAIN_DEFAULTS.items():
            if d.get(k) == default:
                d.pop(k, None)
        # V6 `[curriculum]`: both keys absent at their defaults, for the same resume reason.
        if self.curriculum:
            d["curriculum"] = {k: v for k, v in self.curriculum}
        else:
            d.pop("curriculum", None)
        if not self.total_steps_override:
            d.pop("total_steps_override", None)
        if self.train_families:
            d["train_families"] = {k: v for k, v in self.train_families}
        else:
            d.pop("train_families", None)
        if self.train_subsample:
            d["train_subsample"] = {k: v for k, v in self.train_subsample}
        else:
            d.pop("train_subsample", None)
        d["derived"] = {"effective_batch": self.effective_batch,
                        "steps_per_epoch": self.steps_per_epoch,
                        "total_steps": self.total_steps}
        if self.schedule_total_steps:
            d["derived"]["schedule_steps"] = self.schedule_steps
        return d

    def config_hash(self) -> str:
        return _config_hash(self.resolved())


# ══ the data position ════════════════════════════════════════════════════════════════════════════
class DataPositionDrift(ValueError):
    """A resume whose re-derived epoch index does not match the one the checkpoint recorded."""


class CurriculumDrift(DataPositionDrift):
    """A resume whose phase plan — the phase, the boundaries, or the trigger's decisions — does not
    agree with the one the checkpoint recorded. The same failure as `DataPositionDrift`, one level
    up: the run would continue on a different data composition than the one it was on."""


class EpochNotSet(RuntimeError):
    """Indices were requested before `set_epoch`. Ordering rule 1, as an exception."""


class IndexStream:
    """The epoch's composition and the cursor into it — the half of resume that is not tensors.

    The permutation is a pure function of `(run_seed, epoch)` via `scmd.common.rng.epoch_seed`, so
    epoch 37 built alone equals epoch 37 built after epochs 0..36 and a resume needs no replay. The
    digest over that permutation is what makes the guarantee CHECKABLE: `load_position` re-derives
    the index and refuses to continue if the digest moved, which is what would happen if the corpus
    were rebuilt, `n_examples` changed, or the seed were edited between the crash and the restart.

    Iteration stops at the epoch boundary. An optimizer step therefore never straddles two epochs,
    which is what makes the realised step count exactly `ceil(n / effective_batch)`.
    """

    def __init__(self, n_examples: int, *, run_seed: int | str = 0, epoch: int | None = None,
                 universe: Sequence[int] | None = None,
                 bucket_of: Callable[[int, int], int] | None = None, micro_batch: int = 0):
        if n_examples <= 0:
            raise ValueError(f"n_examples must be positive, got {n_examples}")
        #: The rows this run may draw from, or `None` for "all of them, 0..n-1".
        #:
        #: **THE DIGEST HAS TO FINGERPRINT *WHICH* ROWS, NOT JUST HOW MANY.** Without this the
        #: permutation is a function of `(run_seed, epoch, n_examples)` alone, so two DIFFERENT
        #: subsets of equal size produce the same `sampler_index_sha256` — and `load_position`
        #: re-derives the index and compares that digest to decide whether a resume is honest. A run
        #: that crashed on the full shard and resumed against a held-out subset of coincidentally
        #: equal size would be ACCEPTED, and the checkpoint would claim data provenance it does not
        #: have. Shuffling the universe itself makes the digest a function of the row ids, so the
        #: two cases differ by construction. With `universe=None` the built index is
        #: `list(range(n))` exactly as before, so every committed resume fixture is bitwise
        #: unchanged — the guard costs nothing until a split exists.
        self.universe: tuple[int, ...] | None = None
        if universe is not None:
            self.universe = tuple(int(i) for i in universe)
            if len(self.universe) != int(n_examples):
                raise ValueError(
                    f"universe has {len(self.universe)} rows against n_examples={n_examples}. "
                    "They are the same quantity seen twice; a mismatch means the split and the "
                    "config's `data.n_examples` disagree, which is the schedule silently changing.")
        self.n_examples = int(n_examples)
        self.run_seed = run_seed
        #: K-bucketing (ported by hand from 13dfd81's bucketing half): `bucket_of(epoch, row)` is the
        #: example's final `K`, known before assembly because it is a pure function of `(seed, epoch,
        #: row)`. Each epoch's shuffled permutation is then REORDERED — same rows, same multiset —
        #: into runs of `micro_batch` rows sharing one `K`, so `take(micro_batch)` returns a single-`K`
        #: micro-batch without the loop changing at all, and `steps_per_epoch` is unchanged. See
        #: `bucketed_order`. `None` is today's stream, bit for bit.
        if bucket_of is not None and micro_batch <= 0:
            raise ValueError("bucket_of needs the micro_batch it groups by")
        self.bucket_of = bucket_of
        self.micro_batch = int(micro_batch)
        self._epoch: int | None = None
        self._index: list[int] = []
        self._sha: str = ""
        self._cursor: int = 0
        self.examples_seen: int = 0
        #: Called with the new epoch number the moment the permutation is built — S12's `run.py`
        #: rebuilds its `DataLoader` here, which is the real-world form of "set_epoch first".
        self.on_epoch_start: list[Callable[[int], None]] = []
        if epoch is not None:
            self.set_epoch(epoch)

    # ── epochs ───────────────────────────────────────────────────────────────────────────────────
    def set_epoch(self, epoch: int) -> None:
        """Build epoch `n`'s permutation and reset the cursor. Call before iterating, always."""
        if epoch < 0:
            raise ValueError(f"epoch must be non-negative, got {epoch}")
        seed = _epoch_seed(self.run_seed, int(epoch))
        index = list(range(self.n_examples)) if self.universe is None else list(self.universe)
        python_random(seed).shuffle(index)
        if self.bucket_of is not None:
            many = getattr(self.bucket_of, "many", None)
            keys = (many(int(epoch), index) if many is not None
                    else [self.bucket_of(int(epoch), r) for r in index])
            index = bucketed_order(index, keys, micro_batch=self.micro_batch, seed=seed)
            # `scmd.train.buckets.EpochBuckets`: the next epoch's keys start in its pool now, so
            # from epoch 1 on they are ready when the epoch begins. The keys are pure in
            # (seed, epoch, row): the order is the serial one whenever they are computed.
            pre = getattr(self.bucket_of, "prefetch", None)
            if pre is not None:
                pre(int(epoch) + 1, index)
        self._epoch = int(epoch)
        self._index = index
        # The bucket rule is folded IN, not merely implied by the reordered list: a resume under a
        # different `micro_batch` or with bucketing toggled must refuse, and naming the rule in the
        # digest makes that true even for a corpus small enough that two orders could coincide.
        self._sha = (index_digest(index) if self.bucket_of is None else
                     hashlib.sha256(f"scmd/index/bucketed/v1/mb{self.micro_batch}/"
                                    f"{index_digest(index)}".encode()).hexdigest())
        self._cursor = 0
        for cb in self.on_epoch_start:
            cb(self._epoch)

    def next_epoch(self) -> None:
        self.set_epoch(0 if self._epoch is None else self._epoch + 1)

    def at_step(self, step: int) -> None:
        """Called by `Trainer.run_step` with `trainer.step` BEFORE the exhausted check — i.e. before
        optimizer step `step + 1` reads an index. A plain stream has no phases and does nothing;
        `PhasedIndexStream` switches phase here."""

    # ── reading ──────────────────────────────────────────────────────────────────────────────────
    @property
    def epoch(self) -> int:
        if self._epoch is None:
            raise EpochNotSet(
                "no epoch is set. `set_epoch(n)` must run BEFORE the epoch's iterator — a sampler "
                "that skips it serves the same permutation every epoch and looks like a healthy "
                "run with an unusually good training loss.")
        return self._epoch

    @property
    def cursor(self) -> int:
        return self._cursor

    @property
    def epoch_seed(self) -> int:
        return _epoch_seed(self.run_seed, self.epoch)

    @property
    def index_sha256(self) -> str:
        _ = self.epoch                                  # raises if unset, deliberately
        return self._sha

    @property
    def exhausted(self) -> bool:
        return self._epoch is not None and self._cursor >= self.n_examples

    def take(self, n: int) -> tuple[int, ...]:
        """Up to `n` example ids, never crossing the epoch boundary. Empty when the epoch is done."""
        if self._epoch is None:
            raise EpochNotSet("set_epoch(n) before taking indices")
        end = min(self._cursor + int(n), self.n_examples)
        out = tuple(self._index[self._cursor:end])
        self._cursor = end
        self.examples_seen += len(out)
        return out

    def upcoming(self, n_micro: int, micro_batch: int) -> list[tuple[int, ...]]:
        """The next `n_micro` micro-batches that `take(micro_batch)` would return from here, never
        crossing the epoch boundary, and moving nothing. A READ of the epoch's order for
        `scmd.train.prefetch`, whose guesses are checked against what the trainer then takes (a phase
        switch or a resumed cursor makes a guess wrong, and a wrong guess is only a miss)."""
        if self._epoch is None:
            return []
        out, c = [], self._cursor
        for _ in range(int(n_micro)):
            if c >= self.n_examples:
                break
            end = min(c + int(micro_batch), self.n_examples)
            out.append(tuple(self._index[c:end]))
            c = end
        return out

    def steps_this_epoch(self, effective_batch: int) -> int:
        return steps_per_epoch(self.n_examples, effective_batch)

    # ── checkpoint interop ───────────────────────────────────────────────────────────────────────
    def position(self) -> DataPosition:
        return DataPosition(epoch=self.epoch, epoch_seed=self.epoch_seed,
                            sampler_index_sha256=self.index_sha256, cursor=self._cursor,
                            examples_seen=self.examples_seen)

    def load_position(self, pos: DataPosition) -> None:
        """Rebuild the epoch, CHECK the digest, then seek. The check is the field's whole purpose."""
        self.set_epoch(pos.epoch)
        if self._sha != pos.sampler_index_sha256:
            raise DataPositionDrift(
                f"epoch {pos.epoch} re-derives to index {self._sha} but the checkpoint recorded "
                f"{pos.sampler_index_sha256}. The corpus, `n_examples` ({self.n_examples}) or the "
                f"run seed ({self.run_seed!r}) changed since the checkpoint was written, so "
                "resuming would continue on a different epoch composition — a valid-looking run "
                "whose loss curve describes a trajectory that never happened.")
        if not 0 <= pos.cursor <= self.n_examples:
            raise DataPositionDrift(f"cursor {pos.cursor} is outside [0, {self.n_examples}]")
        self._cursor = int(pos.cursor)
        self.examples_seen = int(pos.examples_seen)


class PhasedIndexStream(IndexStream):
    """`IndexStream` over a sequence of PHASES — V6's `[curriculum]` (`scmd.train.curriculum`).

    Each phase is a universe of rows; the active phase is `phase_of(step + 1, boundaries)`, read
    at the start of every optimizer step (`at_step`). On a change the stream swaps its universe,
    builds the NEXT epoch's permutation — one monotone epoch counter `g` across phases, feeding
    both the permutation seed and the source's `set_epoch` — and resets the cursor; whatever was
    left of the old phase-epoch is dropped. With one phase and no boundary this IS `IndexStream`
    over that universe, digest for digest.

    `boundaries` is either FIXED (schedule mode: a tuple re-derived from the config on every
    resume) or the `Trigger`'s (heldout mode: decided boundaries, with each undecided one standing
    at its cap — a pure function of the step, so a dead evaluator cannot keep the run on its first
    phase). The checkpoint carries the phase (`DataPosition.phase`) and the plan
    (`CheckpointMeta.curriculum`); `load_position` re-derives the phase's epoch and checks the
    digest exactly as the parent does — a wrong phase is a different universe and a different
    digest, so it is refused by the same line.
    """

    def __init__(self, phases: Sequence[Sequence[int]], *, boundaries: Sequence[int] | None = None,
                 trigger: Any | None = None, run_seed: int | str = 0, epoch: int | None = None,
                 bucket_of: Callable[[int, int], int] | None = None, micro_batch: int = 0):
        self.phase_universes: tuple[tuple[int, ...], ...] = tuple(
            tuple(int(i) for i in u) for u in phases)
        if not self.phase_universes:
            raise ValueError("a phased stream needs at least one phase")
        for p, u in enumerate(self.phase_universes):
            if not u:
                raise ValueError(f"phase {p} has no rows")
            if len(set(u)) != len(u):
                raise ValueError(f"phase {p} lists a row twice")
        if (boundaries is None) == (trigger is None):
            raise ValueError("exactly one of `boundaries` (schedule mode) and `trigger` (heldout "
                             "mode) decides the phases")
        self._fixed: tuple[int, ...] | None = None
        self.trigger = trigger
        if boundaries is not None:
            self._fixed = tuple(int(b) for b in boundaries)
        self._check_boundaries(self.boundaries)
        self._phase = 0
        super().__init__(len(self.phase_universes[0]), run_seed=run_seed, epoch=None,
                         universe=self.phase_universes[0], bucket_of=bucket_of,
                         micro_batch=micro_batch)
        if epoch is not None:
            self.set_epoch(epoch)

    def _check_boundaries(self, b: Sequence[int]) -> None:
        if len(b) != len(self.phase_universes) - 1:
            raise ValueError(f"{len(b)} boundaries for {len(self.phase_universes)} phases; a "
                             "boundary ENDS every phase but the last")
        prev = 0
        for x in b:
            if int(x) <= prev:
                raise ValueError(f"boundaries {list(b)} are not strictly increasing from step 1")
            prev = int(x)

    # ── the plan ─────────────────────────────────────────────────────────────────────────────────
    @property
    def mode(self) -> str:
        return "schedule" if self._fixed is not None else "heldout"

    @property
    def boundaries(self) -> tuple[int, ...]:
        return self._fixed if self._fixed is not None else tuple(self.trigger.boundaries())

    @property
    def phase(self) -> int:
        return self._phase

    def phase_of(self, step: int) -> int:
        """The phase optimizer step `step` (1-based) is drawn from under the CURRENT boundaries."""
        return _phase_of(step, self.boundaries)

    def _select(self, phase: int) -> None:
        if not 0 <= phase < len(self.phase_universes):
            raise ValueError(f"phase {phase} is outside 0..{len(self.phase_universes) - 1}")
        self._phase = int(phase)
        self.universe = self.phase_universes[self._phase]
        self.n_examples = len(self.universe)

    def at_step(self, step: int) -> None:
        p = self.phase_of(int(step) + 1)
        if p == self._phase:
            return
        if p < self._phase:
            raise CurriculumDrift(
                f"step {int(step) + 1} is in phase {p} under boundaries {list(self.boundaries)} "
                f"but the stream is already in phase {self._phase}: a boundary moved backwards")
        self._select(p)
        # `g += 1`: the next epoch number, never a replay of one. The source's `on_epoch_start`
        # callback fires inside `set_epoch`, so its assembly load follows the same counter.
        self.set_epoch(0 if self._epoch is None else self._epoch + 1)

    # ── checkpoint interop ───────────────────────────────────────────────────────────────────────
    def position(self) -> DataPosition:
        return dataclasses.replace(super().position(), phase=self._phase)

    def load_position(self, pos: DataPosition) -> None:
        if pos.phase is None:
            raise CurriculumDrift(
                "the checkpoint's data position carries no phase: it was written by a run without "
                "a [curriculum], and a phased stream cannot continue it")
        if not 0 <= int(pos.phase) < len(self.phase_universes):
            raise CurriculumDrift(f"the checkpoint is in phase {pos.phase}; this curriculum has "
                                  f"phases 0..{len(self.phase_universes) - 1}")
        self._select(int(pos.phase))
        super().load_position(pos)

    def plan(self) -> dict[str, Any]:
        """What `CheckpointMeta.curriculum` carries: the phase, the boundaries as they stand, and
        the trigger's state (heldout mode)."""
        return {"mode": self.mode, "phase": self._phase, "boundaries": list(self.boundaries),
                "trigger": None if self.trigger is None else self.trigger.as_dict()}

    def restore_plan(self, plan: Mapping[str, Any] | None, *, step: int) -> None:
        """Re-establish the plan a checkpoint at `step` recorded, refusing one this stream's
        config disagrees with. Schedule mode's boundaries are a function of the config and are
        REFUSED if the meta's differ; heldout mode's decisions are RESTORED, never re-decided."""
        if plan is None:
            raise CurriculumDrift(
                "the checkpoint records no curriculum plan: it was written by a run without a "
                "[curriculum], and a phased stream cannot continue it")
        if str(plan.get("mode")) != self.mode:
            raise CurriculumDrift(f"the checkpoint's curriculum is {plan.get('mode')!r} mode; this "
                                  f"run's is {self.mode!r}")
        if self.trigger is not None:
            self.trigger.load(plan.get("trigger") or {})
        want = tuple(int(b) for b in plan.get("boundaries", ()))
        if want != self.boundaries:
            raise CurriculumDrift(
                f"the checkpoint recorded boundaries {list(want)}; this run re-derives "
                f"{list(self.boundaries)}. In schedule mode the config moved; in heldout mode the "
                "restored decisions and the caps disagree. Either way the run would continue on a "
                "different phase plan than the one it was on.")
        p = self.phase_of(int(step))
        if int(plan.get("phase", -1)) != p:
            raise CurriculumDrift(
                f"the checkpoint says phase {plan.get('phase')} at step {step}; the boundaries "
                f"{list(self.boundaries)} put step {step} in phase {p}")


def bucketed_order(index: Sequence[int], keys: Sequence[int], *, micro_batch: int,
                   seed: int) -> list[int]:
    """`index` reordered into runs of `micro_batch` rows that share a key. A permutation of `index`.

    Rows keep their shuffled order within a key. Each key's rows are cut into full chunks of
    `micro_batch`; the full chunks of every key are shuffled TOGETHER with a stream derived from the
    epoch's own seed, so `K` does not correlate with position in the epoch — and therefore not with
    the LR schedule; and each key's remainder (fewer than `micro_batch` rows) goes last, in
    ascending key order. Every window `take(micro_batch)` reads is then one full chunk until the
    tail, where at most `len(keys) - 1` mixed micro-batches pad to their largest `K`.
    """
    if len(index) != len(keys):
        raise ValueError(f"{len(index)} rows against {len(keys)} keys")
    by_key: dict[int, list[int]] = {}
    for r, k in zip(index, keys, strict=True):
        by_key.setdefault(int(k), []).append(int(r))
    full: list[list[int]] = []
    tail: list[int] = []
    for k in sorted(by_key):
        rows = by_key[k]
        cut = len(rows) - len(rows) % micro_batch
        full.extend(rows[i:i + micro_batch] for i in range(0, cut, micro_batch))
        tail.extend(rows[cut:])
    python_random(_derive("k-bucket-order", int(seed))).shuffle(full)
    return [r for chunk in full for r in chunk] + tail


def index_digest(index: Sequence[int]) -> str:
    """sha256 over an epoch's permutation, byte order included in the domain.

    `array('Q')` is native-endian, so the digest of the same permutation would differ between a
    little- and a big-endian host. Rather than pretend otherwise, the byte order is hashed IN: two
    hosts that disagree produce visibly different digests and the resume refuses, instead of
    agreeing by luck on one corpus size and not another.
    """
    h = hashlib.sha256(f"scmd/index/v1/{sys.byteorder}/{len(index)}/".encode())
    h.update(array("Q", index).tobytes())
    return h.hexdigest()


# ══ the objective's contract ═════════════════════════════════════════════════════════════════════
#: §6's `1/t` weighting spans three orders of magnitude over `t ~ U(0.001, 0.999)`, and R8's exact
#: signature is bucket 0 diverging while the aggregate stays flat. Ten buckets, matching
#: `metrics.N_T_BUCKETS`, which owns the column names.
N_T_BUCKETS: Final[int] = metrics_mod.N_T_BUCKETS


def t_bucket(t: float) -> int:
    """`t ∈ [0, 1)` -> `0..9`. Bucket 0 is `t < 0.1`, where `1/t` weights hardest and R8 shows."""
    return min(N_T_BUCKETS - 1, max(0, int(float(t) * N_T_BUCKETS)))


@dataclass(frozen=True)
class MicroLoss:
    """One micro-batch's contribution. A SUM and its denominator — never a mean.

    `loss_sum` is `Σ_i w_i · ce_i` over this micro-batch's masked positions and is the tensor the
    loop calls `.backward()` on. `denom` is `Σ_i w_i`, the additive quantity the whole batch's loss
    is divided by. Both halves have to be additive across micro-batches or the accumulation cannot
    be exact, which is why this is a sum and a count rather than the mean a loss function usually
    returns: an implementation that returns a mean here reproduces exactly the `loss / accum_steps`
    defect `[S11]`'s `do_not_proceed_if` is about, and no assertion in this file can see it.

    `bucket_sums` / `bucket_denoms` carry the same decomposition per `t` bucket, so the loop can
    report `loss_by_t` without the objective having to know about the metric store's schema.
    """

    loss_sum: Tensor
    denom: float
    n_masked: int
    bucket_sums: tuple[float, ...] = field(default_factory=lambda: (0.0,) * N_T_BUCKETS)
    bucket_denoms: tuple[float, ...] = field(default_factory=lambda: (0.0,) * N_T_BUCKETS)
    #: R9's two counts over this micro-batch's scored positions — predicted pointers and gold
    #: pointers. Counts, for the same reason `loss_sum` is a sum: they are additive across
    #: micro-batches holding unequal numbers of scored positions, and `n_masked` is the shared
    #: denominator. `scmd.model.objective.LossTerms` carries them in the same position, which is
    #: what keeps the two dataclasses positionally interchangeable (see the module docstring).
    #:
    #: `None`, never `0`, when the objective did not count: `LossFn` is duck-typed and `0` is R9's
    #: FIRED reading, so the default has to be distinguishable from a measured collapse.
    ptr_pred_n: int | None = None
    ptr_gold_n: int | None = None

    def check(self) -> None:
        if not isinstance(self.loss_sum, Tensor) or self.loss_sum.dim() != 0:
            raise ValueError(f"loss_sum must be a 0-dim tensor, got {type(self.loss_sum).__name__} "
                             f"{getattr(self.loss_sum, 'shape', None)}")
        if self.denom < 0 or (self.denom == 0 and (
                int(self.n_masked) == 0 or not math.isfinite(float(self.loss_sum.detach())))):
            raise ValueError(
                f"denom must be positive, got {self.denom}. A micro-batch with no masked position "
                "contributes nothing and must not be yielded at all — dividing by it would put a "
                "NaN into the accumulated gradient.")
        # `denom == 0` WITH scored positions is admitted: under `pad_norm = "content"` a
        # micro-batch whose masked positions are all `<pad>` tail has a finite `loss_sum` (the
        # tail is still scored in the numerator) and nothing in the denominator. It is backward-ed
        # and added like any other; the STEP's `Σ denom` is what is divided by, and the step-level
        # `acc.denom <= 0` guard in `Trainer.run_step` still refuses a step made only of them.
        if len(self.bucket_sums) != N_T_BUCKETS or len(self.bucket_denoms) != N_T_BUCKETS:
            raise ValueError(f"bucket vectors must have {N_T_BUCKETS} entries")

    @property
    def mean(self) -> float:
        return float(self.loss_sum.detach()) / self.denom if self.denom > 0 else float("nan")

    @staticmethod
    def from_positions(losses: Tensor, *, weights: Tensor | None = None,
                       t: Tensor | None = None) -> MicroLoss:
        """Build from per-masked-position losses (and optional `1/t` weights and per-position `t`).

        `losses` is already restricted to masked positions — a flat vector, not a padded grid — so
        no mask has to be re-derived here and a position cannot be counted twice.
        """
        if losses.dim() != 1:
            raise ValueError(f"losses must be a flat vector over masked positions, got "
                             f"{tuple(losses.shape)}")
        w = torch.ones_like(losses) if weights is None else weights
        if w.shape != losses.shape:
            raise ValueError(f"weights {tuple(w.shape)} must match losses {tuple(losses.shape)}")
        terms = losses * w
        sums = [0.0] * N_T_BUCKETS
        denoms = [0.0] * N_T_BUCKETS
        if t is not None:
            if t.shape != losses.shape:
                raise ValueError(f"t {tuple(t.shape)} must match losses {tuple(losses.shape)}")
            idx = (t.detach().float() * N_T_BUCKETS).long().clamp_(0, N_T_BUCKETS - 1)
            bs = torch.zeros(N_T_BUCKETS, dtype=torch.float64)
            bd = torch.zeros(N_T_BUCKETS, dtype=torch.float64)
            bs.index_add_(0, idx.cpu(), terms.detach().double().cpu())
            bd.index_add_(0, idx.cpu(), w.detach().double().cpu())
            sums, denoms = bs.tolist(), bd.tolist()
        return MicroLoss(loss_sum=terms.sum(), denom=float(w.detach().double().sum()),
                         n_masked=int(losses.numel()),
                         bucket_sums=tuple(sums), bucket_denoms=tuple(denoms))

    @property
    def ptr_frac_pred(self) -> float | None:
        return self.ptr_pred_n / self.n_masked if self.ptr_pred_n is not None and self.n_masked \
            else None

    @property
    def ptr_frac_gold(self) -> float | None:
        return self.ptr_gold_n / self.n_masked if self.ptr_gold_n is not None and self.n_masked \
            else None


class LossFn(Protocol):
    """`loss_fn(model, batch) -> MicroLoss`. The seam S10's objective plugs into."""

    def __call__(self, model: nn.Module, batch: Any) -> MicroLoss: ...


class MakeBatch(Protocol):
    """`make_batch(indices) -> batch`. S12's `run.py` wires the real `DataLoader` in here."""

    def __call__(self, indices: tuple[int, ...]) -> Any: ...


def _empty_micro(ml: MicroLoss) -> bool:
    """A micro-batch that scored no position: `denom == 0` and `n_masked == 0`, with a finite zero
    `loss_sum`. Anything else with `denom <= 0` is still refused by `MicroLoss.check`."""
    return (float(ml.denom) == 0.0 and int(ml.n_masked) == 0
            and float(ml.loss_sum.detach()) == 0.0)


class Accumulator:
    """Adds micro-batches up. Holds floats, not graph nodes — `backward` already happened."""

    def __init__(self) -> None:
        self.loss_sum = 0.0
        self.denom = 0.0
        self.n_masked = 0
        self.n_micro = 0
        self.n_examples = 0
        self.bucket_sums = [0.0] * N_T_BUCKETS
        self.bucket_denoms = [0.0] * N_T_BUCKETS
        self.ptr_pred_n: int | None = None
        self.ptr_gold_n: int | None = None
        self.ptr_denom = 0

    def add(self, ml: MicroLoss, *, n_examples: int) -> None:
        self.loss_sum += float(ml.loss_sum.detach())
        self.denom += float(ml.denom)
        self.n_masked += int(ml.n_masked)
        self.n_micro += 1
        self.n_examples += int(n_examples)
        pred, gold = getattr(ml, "ptr_pred_n", None), getattr(ml, "ptr_gold_n", None)
        if pred is not None and gold is not None:
            # `ptr_denom` and not `n_masked`: a run whose objective counts on some micro-batches and
            # not others would otherwise divide a partial numerator by the whole step's positions
            # and report a rate that is low by exactly the fraction it failed to measure.
            self.ptr_pred_n = (self.ptr_pred_n or 0) + int(pred)
            self.ptr_gold_n = (self.ptr_gold_n or 0) + int(gold)
            self.ptr_denom += int(ml.n_masked)
        for i in range(N_T_BUCKETS):
            self.bucket_sums[i] += float(ml.bucket_sums[i])
            self.bucket_denoms[i] += float(ml.bucket_denoms[i])

    def ptr_fracs(self) -> tuple[float | None, float | None]:
        """`(predicted, gold)` pointer emission over the step's scored positions, or `(None, None)`.

        `None` and not `0.0`, for the reason `loss_by_t` gives one bucket down: a zero here is R9's
        *fired* state — "pointer emission collapsed to ~0" — so an objective that supplied no counts
        must be distinguishable from one that counted none. The `LossFn` seam is duck-typed, so an
        objective without the two fields is a real case rather than a hypothetical.
        """
        if self.ptr_pred_n is None or self.ptr_gold_n is None or not self.ptr_denom:
            return None, None
        return self.ptr_pred_n / self.ptr_denom, self.ptr_gold_n / self.ptr_denom

    @property
    def loss(self) -> float:
        return self.loss_sum / self.denom if self.denom else float("nan")

    def loss_by_t(self) -> list[float | None]:
        """Per-bucket means, `None` where nothing landed.

        `None` and not `0.0`: with a micro-batch of 16-32 some buckets get no sample in a given
        step, and a zero there paints a LOW loss into bucket 0 — which is precisely the bucket R8 is
        read from. `metrics.StepRow` stores it as SQL NULL for the same reason.
        """
        return [s / d if d > 0 else None for s, d in zip(self.bucket_sums, self.bucket_denoms)]


# ══ clipping ═════════════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class ClipResult:
    preclip: float
    postclip: float
    clipped: bool


def grad_global_norm(params: Iterable[nn.Parameter]) -> float:
    """The L2 norm over every gradient, computed in fp32 regardless of the parameter dtype.

    In fp32 because this number is R8's detector and bf16 has ~3 decimal digits: a norm accumulated
    in bf16 saturates and stops being a signal exactly when it starts being interesting.
    """
    norms = [torch.linalg.vector_norm(p.grad.detach().float())
             for p in params if p.grad is not None]
    if not norms:
        return 0.0
    return float(torch.linalg.vector_norm(torch.stack(norms)))


def clip_grads_(params: Iterable[nn.Parameter], max_norm: float,
                *, preclip: float | None = None) -> ClipResult:
    """Clip in place; return the pre-clip norm, the post-clip norm, and whether anything happened.

    Two properties `[S11]` asks for, and how each is obtained:

      * **exact** — the scale is `max_norm / preclip` with no epsilon, so the resulting norm IS
        `max_norm`. torch's own `clip_grad_norm_` divides by `preclip + 1e-6`, which lands a hair
        under and makes `metrics.StepRow`'s `postclip == min(preclip, clip)` check a near-miss at
        clip 1.0 rather than an identity.
      * **a no-op below threshold** — the multiplication is SKIPPED, not performed with a
        coefficient of 1.0. `torch.equal` on the gradients then holds by construction rather than by
        an appeal to floating-point identity, and 145M parameters are not walked at the ~99% of
        steps that do not clip.
    """
    params = list(params)
    norm = grad_global_norm(params) if preclip is None else float(preclip)
    if not math.isfinite(norm) or norm <= max_norm:
        return ClipResult(preclip=norm, postclip=norm, clipped=False)
    scale = max_norm / norm
    with torch.no_grad():
        for p in params:
            if p.grad is not None:
                p.grad.mul_(scale)
    return ClipResult(preclip=norm, postclip=float(max_norm), clipped=True)


# ══ one step's record ════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class StepOutcome:
    """What one call to `run_step` did. `skipped` is a first-class result, not an exception."""

    step: int
    epoch: int
    loss: float
    loss_by_t: tuple[float | None, ...]
    grad_norm_preclip: float
    grad_norm_postclip: float
    lr: float
    n_examples: int
    n_masked: int
    denom: float
    micro_batches: int
    step_ms: float
    clipped: bool
    #: R9's two rates over this step's scored positions. `None` when the objective supplied no
    #: counts — `LossFn` is duck-typed and `Accumulator.ptr_fracs` says why the distinction matters.
    ptr_frac_pred: float | None = None
    ptr_frac_gold: float | None = None
    skipped: bool = False
    reason: str = ""


class TrainingDiverged(RuntimeError):
    """Consecutive non-finite steps past `max_nonfinite_streak`. Better than an infinite loop."""


# ══ the loop ═════════════════════════════════════════════════════════════════════════════════════
class Trainer:
    """Model + optimizer + EMA + schedule + stream, stepped in the one order that is correct.

    Everything it owns is checkpointable, and `resume()` is the only supported way to continue a
    run: it restores the tensors, the RNG and the data position together, because restoring any two
    of the three is a resume that passes an in-process test and diverges in a real one.
    """

    def __init__(self, *, model: nn.Module, cfg: TrainConfig, loss_fn: LossFn,
                 make_batch: MakeBatch, optimizer: torch.optim.Optimizer | None = None,
                 ema: Ema | None = None, stream: IndexStream | None = None,
                 schedule: LrSchedule | None = None, sink: Any | None = None,
                 flops_per_step: float | None = None, peak_flops: float | None = None,
                 scaler: Any | None = None, autocast_dtype: torch.dtype | None = None,
                 device: torch.device | str | None = None) -> None:
        self.model = model
        self.cfg = cfg
        self.loss_fn = loss_fn
        self.make_batch = make_batch
        self.opt = optimizer if optimizer is not None else build_optimizer(model, cfg)
        self.ema = ema if ema is not None else Ema(model, decay=cfg.ema_decay)
        self.stream = stream if stream is not None else IndexStream(cfg.n_examples,
                                                                    run_seed=cfg.seed, epoch=0)
        self.schedule = schedule if schedule is not None else cfg.schedule()
        self.scaler = scaler
        self.autocast_dtype = autocast_dtype
        self.device = torch.device(device) if device is not None else next(model.parameters()).device
        self.step = 0
        self.nonfinite_streak = 0
        self.n_skipped = 0
        #: set by `resume` (`RngSnapshot.restore_objective`); `None` until a resume happens
        self.objective_rng_restored: bool | None = None
        #: set by `branch`; `None` for a run that started at step 0 or resumed its own checkpoint.
        #: Written into every checkpoint this trainer saves (`CheckpointMeta.lineage`).
        self.lineage: dict[str, Any] | None = None
        self._t0 = time.time()
        self._params = [p for p in model.parameters() if p.requires_grad]

        if sink is not None and (flops_per_step is None or peak_flops is None):
            raise ValueError(
                "a metric sink needs `flops_per_step` and `peak_flops`: `metrics.StepRow` requires "
                "an MFU at every step, and logging 0.0 for 'not measured' is indistinguishable in "
                "the record from a step that really was that inefficient. §2.2 wants a HAND-WRITTEN "
                "FLOP count here, not a library's estimate.")
        self.sink = sink
        self.flops_per_step = flops_per_step
        self.peak_flops = peak_flops

    # ── one optimizer step ───────────────────────────────────────────────────────────────────────
    def run_step(self) -> StepOutcome:
        t_start = time.perf_counter()
        # V6 `[curriculum]`: the phase of the step about to run, decided BEFORE the exhausted
        # check — a phase change builds the next epoch itself, so it is never rolled twice. A
        # plain `IndexStream` does nothing here.
        self.stream.at_step(self.step)
        if self.stream.exhausted:
            # Ordering rule 1: the new epoch's permutation is built here, before anything reads an
            # index from it — never lazily inside the iterator that is already running.
            self.stream.next_epoch()
        epoch = self.stream.epoch
        lr = self.schedule.lr(self.step)

        self.opt.zero_grad(set_to_none=True)
        acc = Accumulator()
        sam = self.cfg.sam_rho > 0.0
        taken: list[tuple[int, ...]] = []
        gen = getattr(self.loss_fn, "generator", None)
        gen_state = gen.get_state() if (sam and gen is not None) else None
        for _ in range(self.cfg.accum_steps):
            idx = self.stream.take(self.cfg.micro_batch)
            if not idx:
                break                                   # epoch boundary: this step is a short one
            taken.append(idx)
            ml = self._micro_loss(idx)
            if _empty_micro(ml):
                # A micro-batch with NO scored position — every row's draw left nothing masked
                # (an all-unmasked draw at small `t`; under X-071's block-AR masking, a block row
                # scores only its own block, so two block rows of a 2-row micro-batch can both
                # come up empty). It adds 0 to `Σ loss_sum` and 0 to `Σ denom`, so dropping it
                # from the backward is EXACT: the step's estimate `Σ loss_sum / Σ denom` is the
                # same number with or without it, and nothing is divided by its own zero. Its
                # examples still count (the per-example NELBO counts an empty draw as a 0
                # contribution — `LossTerms.mean`), so it is added, never backward-ed. A step
                # whose micro-batches are ALL empty has no gradient and is skipped below.
                acc.add(ml, n_examples=len(idx))
                continue
            ml.check()
            if not math.isfinite(float(ml.loss_sum.detach())):
                return self._abort(acc, epoch, lr, t_start, "non-finite loss")
            self._backward(ml.loss_sum)
            acc.add(ml, n_examples=len(idx))

        if acc.n_micro == 0:
            raise RuntimeError("the epoch yielded no examples; `IndexStream` should have rolled it")
        if acc.denom <= 0:
            # Every micro-batch was empty (`_empty_micro`): `1 / Σ denom` is undefined and there is
            # no gradient to take. The step updates nothing, exactly as a non-finite one.
            return self._abort(acc, epoch, lr, t_start, "no scored position in any micro-batch",
                               event="empty_step")

        if self.scaler is not None:
            # Ordering rule 2, first half: unscale before anything reads or rescales a gradient.
            self.scaler.unscale_(self.opt)

        # The accumulation rule: one pass, scaling by 1/Σdenom. NOT 1/n_micro, and not applied
        # per micro-batch — see the module docstring for why the difference is O(1) and silent.
        inv = 1.0 / acc.denom
        with torch.no_grad():
            for p in self._params:
                if p.grad is not None:
                    p.grad.mul_(inv)

        preclip = grad_global_norm(self._params)
        if not math.isfinite(preclip):
            return self._abort(acc, epoch, lr, t_start, "non-finite gradient")

        if sam:
            # `foret2021sam`: ascend to θ + ε̂ on the FULL step gradient, recompute the gradient
            # there on the SAME micro-batches and the SAME corruptions (the objective's generator is
            # rewound, so it ends where a plain step leaves it and bitwise resume holds), step from
            # θ with that gradient. The logged loss is the first pass's (the loss AT θ).
            from scmd.train.optim import sam_perturbation

            eps = sam_perturbation(self._params, self.cfg.sam_rho, adaptive=self.cfg.sam_adaptive)
            with torch.no_grad():
                for p, e in zip(self._params, eps, strict=True):
                    if e is not None:
                        p.add_(e)
            self.opt.zero_grad(set_to_none=True)
            if gen is not None and gen_state is not None:
                gen.set_state(gen_state)
            acc2 = Accumulator()
            ok = True
            for idx in taken:
                ml2 = self._micro_loss(idx)
                if not math.isfinite(float(ml2.loss_sum.detach())):
                    ok = False
                    break
                self._backward(ml2.loss_sum)
                acc2.add(ml2, n_examples=len(idx))
            with torch.no_grad():
                for p, e in zip(self._params, eps, strict=True):
                    if e is not None:
                        p.sub_(e)
            if not ok or acc2.denom <= 0:
                return self._abort(acc, epoch, lr, t_start, "non-finite SAM loss")
            if self.scaler is not None:
                self.scaler.unscale_(self.opt)
            inv2 = 1.0 / acc2.denom
            with torch.no_grad():
                for p in self._params:
                    if p.grad is not None:
                        p.grad.mul_(inv2)
            sam_pre = grad_global_norm(self._params)
            if not math.isfinite(sam_pre):
                return self._abort(acc, epoch, lr, t_start, "non-finite SAM gradient")
            # The LOGGED norms are the SAM pass's — the gradient actually stepped with — because the
            # store checks `postclip == min(preclip, clip)` on one gradient, not across two.
            clip = clip_grads_(self._params, self.cfg.clip_norm, preclip=sam_pre)
        else:
            clip = clip_grads_(self._params, self.cfg.clip_norm, preclip=preclip)
        beta2_now = (self.cfg.cooldown_beta2 if self.cfg.cooldown_beta2 > 0.0
                     and self.step >= self.schedule.decay_start
                     and self.schedule.shape == "wsd" else None)
        for group in self.opt.param_groups:
            group["lr"] = lr
            if beta2_now is not None and "betas" in group:
                group["betas"] = (group["betas"][0], beta2_now)
        if self.scaler is not None:
            self.scaler.step(self.opt)
            self.scaler.update()
        else:
            self.opt.step()
        # Ordering rule 3: AFTER the optimizer, once per optimizer step. The assertion is not
        # decoration — it is the only thing standing between a correct EMA and one running 4× fast.
        self.ema.update(self.model)
        self.step += 1
        if self.ema.n_updates != self.step:
            raise RuntimeError(
                f"EMA has {self.ema.n_updates} updates at step {self.step}: it is being advanced "
                "somewhere other than here, which shortens its horizon by the accumulation factor "
                "and shows up in no metric.")
        self.nonfinite_streak = 0

        out = StepOutcome(
            step=self.step, epoch=epoch, loss=acc.loss, loss_by_t=tuple(acc.loss_by_t()),
            grad_norm_preclip=clip.preclip, grad_norm_postclip=clip.postclip, lr=lr,
            n_examples=acc.n_examples, n_masked=acc.n_masked, denom=acc.denom,
            micro_batches=acc.n_micro, step_ms=(time.perf_counter() - t_start) * 1e3,
            clipped=clip.clipped, ptr_frac_pred=acc.ptr_fracs()[0],
            ptr_frac_gold=acc.ptr_fracs()[1])
        self._log(out)
        return out

    def fit(self, n_steps: int) -> list[StepOutcome]:
        """`n_steps` OPTIMIZER steps. A skipped step does not count towards them."""
        done: list[StepOutcome] = []
        target = self.step + int(n_steps)
        while self.step < target:
            done.append(self.run_step())
        return done

    # ── the parts `run_step` is made of ──────────────────────────────────────────────────────────
    def _micro_loss(self, idx: tuple[int, ...]) -> MicroLoss:
        batch = self.make_batch(idx)
        if self.autocast_dtype is None:
            return self.loss_fn(self.model, batch)
        with torch.autocast(device_type=self.device.type, dtype=self.autocast_dtype):
            return self.loss_fn(self.model, batch)

    def _backward(self, loss_sum: Tensor) -> None:
        (self.scaler.scale(loss_sum) if self.scaler is not None else loss_sum).backward()

    def _abort(self, acc: Accumulator, epoch: int, lr: float, t_start: float,
               reason: str, *, event: str = "nonfinite_step") -> StepOutcome:
        """A non-finite step updates NOTHING: no parameters, no moments, no EMA, no step counter.

        The gradients are dropped rather than clipped into range — a NaN that reaches `opt.step()`
        propagates into Adam's second moment and poisons every subsequent step, so the run would not
        recover even once the offending batch was past. The cursor is deliberately NOT rewound:
        re-feeding the batch that just produced a NaN produces the same NaN forever.
        """
        self.opt.zero_grad(set_to_none=True)
        self.n_skipped += 1
        self.nonfinite_streak += 1
        if self.nonfinite_streak > self.cfg.max_nonfinite_streak:
            raise TrainingDiverged(
                f"{self.nonfinite_streak} consecutive non-finite steps at step {self.step} "
                f"({reason}). Stopping: a run that only produces NaNs is not a run to keep feeding.")
        out = StepOutcome(
            step=self.step, epoch=epoch, loss=acc.loss if acc.denom else float("nan"),
            loss_by_t=tuple(acc.loss_by_t()), grad_norm_preclip=float("nan"),
            grad_norm_postclip=float("nan"), lr=lr, n_examples=acc.n_examples,
            n_masked=acc.n_masked, denom=acc.denom, micro_batches=acc.n_micro,
            step_ms=(time.perf_counter() - t_start) * 1e3, clipped=False, skipped=True,
            reason=reason)
        if self.sink is not None:
            self.sink.event(event, {"step": self.step, "reason": reason,
                                               "epoch": epoch})
        return out

    def _log(self, out: StepOutcome) -> None:
        if self.sink is None:
            return
        step_s = max(out.step_ms / 1e3, 1e-9)
        tokens = out.n_examples * self.cfg.tokens_per_example
        row = metrics_mod.StepRow(
            step=out.step, epoch=out.epoch, wall_s=time.time() - self._t0, loss=out.loss,
            loss_by_t=list(out.loss_by_t),
            # PRE-clip, and the field is named for it. A post-clip norm is capped at `clip_norm` by
            # construction, which does not weaken R8's detector — it deletes it.
            grad_norm_preclip=out.grad_norm_preclip, grad_norm_postclip=out.grad_norm_postclip,
            lr=out.lr, mfu=metrics_mod.mfu(model_flops_per_step=float(self.flops_per_step),
                                           step_s=step_s, peak_flops=float(self.peak_flops)),
            tokens=tokens, step_ms=out.step_ms, tok_per_s=tokens / step_s)
        self.sink.log_step(row)

    # ── checkpoints ──────────────────────────────────────────────────────────────────────────────
    def save(self, directory: str | Path, **provenance: Any) -> Path:
        """Write the checkpoint for the CURRENT state. Named by the step it can be resumed at."""
        # CF-18: the objective's private corruption generator is training state the global
        # `RngSnapshot.capture` cannot see; without it a resumed flat run re-draws its masks from
        # the seed (measured by tools/smoke/tree_micro.py --path flat, 2026-10-12).
        plan = getattr(self.stream, "plan", None)
        return ckpt_mod.save(
            ckpt_mod.stem_for(directory, self.step), model=self.model, optimizer=self.opt,
            ema=self.ema, step=self.step, epoch=self.stream.epoch,
            lr=self.schedule.lr(self.step), data_position=self.stream.position(),
            config_resolved=self.cfg.resolved(),
            rng=ckpt_mod.RngSnapshot.capture().with_objective(self._objective_generator()),
            # V6 `[curriculum]`: the phase plan as it stands — absent (not null) for a plain stream,
            # so a checkpoint without a curriculum is byte-identical to one written before it.
            curriculum=plan() if plan is not None else None,
            lineage=self.lineage, **provenance)

    def _objective_generator(self) -> torch.Generator | None:
        gen = getattr(self.loss_fn, "generator", None)
        return gen if isinstance(gen, torch.Generator) else None

    def _restore_plan(self, meta: ckpt_mod.CheckpointMeta) -> None:
        """V6 `[curriculum]`: the plan BEFORE the position, since the position's phase is read
        against it; a phased stream refuses a meta without one, and a plain stream refuses a meta
        with one (the config check already fired in that case — this is the belt). `resume` and
        `branch` both call it: a heldout branch that skipped it restarted its trigger from the
        caps and re-decided a boundary the trunk had decided (V08-01 / X3-01)."""
        restore_plan = getattr(self.stream, "restore_plan", None)
        if restore_plan is not None:
            restore_plan(meta.curriculum, step=int(meta.step))
        elif meta.curriculum is not None:
            raise CurriculumDrift(
                "the checkpoint carries a curriculum plan and this run's stream has no phases: "
                "the config that wrote it declared [curriculum] and this one does not")

    def resume(self, stem: str | Path, *, map_location: Any = None) -> ckpt_mod.CheckpointMeta:
        """Restore tensors, RNG and data position, refusing a config that has drifted.

        The order matters: the config is checked BEFORE anything is mutated, so a refused resume
        leaves the trainer exactly as it found it rather than half-loaded.
        """
        loaded = ckpt_mod.load(stem, map_location=map_location or self.device)
        ckpt_mod.require_same_config(loaded.meta.config_resolved, self.cfg.resolved())
        meta = ckpt_mod.restore(loaded, model=self.model, optimizer=self.opt, ema=self.ema,
                                rng=True)
        # `True` / `False` (a pre-CF-18 checkpoint: the masking stream restarts) / `None` (no
        # private generator) — `Runner.resume_latest` records it.
        self.objective_rng_restored = meta.rng.restore_objective(self._objective_generator())
        self._restore_plan(meta)
        self.stream.load_position(meta.data_position)
        self.step = int(meta.step)
        self.nonfinite_streak = 0
        # A resume of a BRANCHED run's own checkpoint keeps carrying the lineage it was written with.
        self.lineage = dict(meta.lineage) if meta.lineage else None
        return meta

    def branch(self, stem: str | Path, *, allowed: Iterable[str] = ckpt_mod.BRANCH_ALLOWED,
               map_location: Any = None) -> ckpt_mod.CheckpointMeta:
        """Start THIS config from a trunk's checkpoint — `resume` with the schedule's tail unpinned.

        V6 generation 1, the A7 long-training arm: a WSD trunk holds its peak LR, and a cooldown
        branch at step `s` continues it under `cooldown_recipe(s, D)` with a NEW run id. Three
        checks before anything is mutated, in this order: `require_branchable` (every key outside
        `allowed` equal — see `ckpt.BRANCH_ALLOWED` for why those and no others), then
        `require_lr_prefix` (the branch's `lr(k)` equals the trunk's for every k <= s and its decay
        starts at or after s), then the usual restore of tensors, optimizer, EMA, RNG, the
        objective's private generator, the curriculum plan and the data position — the same
        restore `resume` does, because a branch IS the trunk's trajectory up to s. What differs
        is recorded, not inferred: `self.lineage` names the parent run, step, stem, `.pt` sha,
        config hash, the admitted diff and the parent's own lineage, and every checkpoint saved
        from here on carries it.

        A branch at s run to s + D is bitwise a straight run of the branch config from 0 to s + D
        (`tests/unit/test_train_loop.py`), which is the property that makes the trunk reusable:
        one trunk, many cooldowns, each attributable.
        """
        loaded = ckpt_mod.load(stem, map_location=map_location or self.device)
        old = loaded.meta.config_resolved
        diff = ckpt_mod.require_branchable(old, self.cfg.resolved(), allowed=allowed)
        require_lr_prefix(schedule_from_resolved(old), self.schedule, loaded.meta.step)
        meta = ckpt_mod.restore(loaded, model=self.model, optimizer=self.opt, ema=self.ema,
                                rng=True)
        self.objective_rng_restored = meta.rng.restore_objective(self._objective_generator())
        self._restore_plan(meta)
        self.stream.load_position(meta.data_position)
        self.step = int(meta.step)
        self.nonfinite_streak = 0
        self.lineage = {
            "parent_run_id": meta.run_id, "parent_step": int(meta.step),
            "parent_stem": str(Path(stem)), "parent_pt_sha256": meta.pt_sha256,
            "parent_config_hash": meta.config_hash, "diff": list(diff),
            "parent_lineage": dict(meta.lineage) if meta.lineage else None,
        }
        return meta

    # ── reading the trainer ──────────────────────────────────────────────────────────────────────
    @property
    def lr(self) -> float:
        return self.schedule.lr(self.step)

    def state_summary(self) -> dict[str, Any]:
        out = {"step": self.step, "epoch": self.stream.epoch, "lr": self.lr,
               "cursor": self.stream.cursor, "index_sha256": self.stream.index_sha256,
               "ema_updates": self.ema.n_updates, "skipped": self.n_skipped,
               "config_hash": self.cfg.config_hash()}
        if isinstance(self.stream, PhasedIndexStream):
            out["phase"] = self.stream.phase
            out["boundaries"] = list(self.stream.boundaries)
        return out


__all__ = [
    "CORPUS_V2_EXAMPLES",
    "CORPUS_V2_ID",
    "EFFECTIVE_BATCH",
    "EPOCHS",
    "N_T_BUCKETS",
    "SPEC_EXAMPLES",
    "SPEC_STEPS_PER_EPOCH",
    "SPEC_TOTAL_STEPS",
    "STEPS_PER_EPOCH_V2",
    "TOTAL_STEPS_V2",
    "Accumulator",
    "ClipResult",
    "CurriculumDrift",
    "DataPositionDrift",
    "EpochNotSet",
    "IndexStream",
    "LossFn",
    "LrSchedule",
    "MakeBatch",
    "MicroLoss",
    "PhasedIndexStream",
    "StepOutcome",
    "TrainConfig",
    "Trainer",
    "TrainingDiverged",
    "bucketed_order",
    "build_optimizer",
    "clip_grads_",
    "cooldown_recipe",
    "grad_global_norm",
    "index_digest",
    "param_groups",
    "require_lr_prefix",
    "schedule_from_resolved",
    "steps_per_epoch",
    "t_bucket",
    "total_steps",
]
