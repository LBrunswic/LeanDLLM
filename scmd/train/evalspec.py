"""The `[eval]` config table — the SCHEDULE of the in-loop held-out pass.

M5 owns this and M7 owns the estimator. The split follows the direction the rest of the tree
already runs in: `scmd.eval` imports `scmd.train` (lazily, inside functions) and never the other
way. Putting `EvalSpec` here lets `RunSpec.from_resolved` validate the table at module scope
without `scmd.train.run` importing `scmd.eval` — which would invert the layering and, because
`scmd.eval.smoke` imports `scmd.train.run`, would be a real import cycle rather than a stylistic
objection.

The scoring itself is `scmd.eval.inloop.InLoopEval`, imported lazily where it is built.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Final


class InLoopEvalError(RuntimeError):
    """The eval was asked for and cannot be built. Raised rather than silently skipped.

    A held-out branch that quietly does nothing is indistinguishable from one that ran and found
    nothing wrong — which is exactly how `eval_metric` stayed empty for eight runs while
    `MetricStore.log_eval` sat there written and tested.
    """


#: `[eval]` keys, so `RunSpec`'s exact-schema check and this module cannot drift apart.
EVAL_KEYS: Final[tuple[str, ...]] = (
    "enabled", "every_steps", "limit", "limit_seed", "draws", "micro_batch", "at_step_zero",
    # corpus v6 (WP-C, 2026-10-19): which of the run's splits the eval holds out, and how a
    # `limit` is spread over them. All three default to the pre-v6 behaviour.
    "splits", "stratified", "limit_per_split",
)

@dataclass(frozen=True)
class EvalSpec:
    """The `[eval]` table, resolved. Frozen; nothing mutates it after the run starts."""

    enabled: bool = False
    #: Optimizer steps between scorings. Must be > 0 when enabled — a cadence of 0 is a branch
    #: that never fires, which is the state this module exists to end.
    every_steps: int = 0
    #: Rows subsampled from the held-out complement. 0 = all of them (24,029 on corpus_v2), which
    #: is a published-curve pass rather than an in-loop one. The drawn set goes into `design_sha`,
    #: so a subsampled point can never be mistaken for a full one.
    limit: int = 2048
    limit_seed: int = 0
    #: `m`, the number of stratified `t` midpoints. Forced to 1 for the AR arm by `heldout_design`,
    #: whose loss has no `t`.
    draws: int = 2
    micro_batch: int = 32
    #: Score once BEFORE the first optimizer step. The curve then has an origin, and an eval that
    #: is broken is broken at step 0 rather than at hour seven.
    at_step_zero: bool = True
    #: The splits the population is the complement of: a SUBSET of the run's `data.split` names
    #: (so no held-out row is one the run trains on — a row test-side in an eval split is not
    #: train-side in it, and the universe is train-side in every training split). Empty = all of
    #: them, which is every run before v6. On a v6 view a run trains on all five slices and a
    #: curriculum may read the loss of one; naming it here keeps the pass to that slice's rows.
    splits: tuple[str, ...] = ()
    #: Spread `limit` over `splits` by largest remainder with at least one row per split
    #: (`scmd.eval.heldout.stratified_limits`), instead of one uniform draw over the union. Off by
    #: default: a uniform draw is what every committed `design_sha` was computed over.
    stratified: bool = False
    #: An explicit per-split quota, `{split = n}` in TOML, each `1 <= n <= that split's test rows`;
    #: a split not named takes all its rows. Implies a stratified draw. Empty = none.
    limit_per_split: tuple[tuple[str, int], ...] = ()

    @classmethod
    def from_mapping(cls, raw: Mapping[str, Any] | None) -> EvalSpec:
        from scmd.common.schemas import SPLIT_NAMES_ALL

        d = dict(raw or {})
        unknown = set(d) - set(EVAL_KEYS)
        if unknown:
            raise InLoopEvalError(
                f"[eval]: unknown key(s) {sorted(unknown)}; known: {list(EVAL_KEYS)}"
            )
        raw_splits = d.get("splits", ())
        if isinstance(raw_splits, str):
            raw_splits = [x.strip() for x in raw_splits.split(",") if x.strip()]
        splits = tuple(str(x) for x in raw_splits)
        raw_lps = d.get("limit_per_split", {})
        if not isinstance(raw_lps, Mapping):
            raise InLoopEvalError("[eval].limit_per_split must be a table `{ <split> = <n>, ... }`")
        lps = tuple((str(k), int(v)) for k, v in raw_lps.items())
        spec = cls(
            enabled=bool(d.get("enabled", False)),
            every_steps=int(d.get("every_steps", 0)),
            limit=int(d.get("limit", 2048)),
            limit_seed=int(d.get("limit_seed", 0)),
            draws=int(d.get("draws", 2)),
            micro_batch=int(d.get("micro_batch", 32)),
            at_step_zero=bool(d.get("at_step_zero", True)),
            splits=splits, stratified=bool(d.get("stratified", False)), limit_per_split=lps,
        )
        bad = [x for x in spec.splits if x not in SPLIT_NAMES_ALL]
        if bad or len(set(spec.splits)) != len(spec.splits):
            raise InLoopEvalError(
                f"[eval].splits {list(spec.splits)}: {bad or 'a repeated name'} — every name must be "
                f"one of {list(SPLIT_NAMES_ALL)}, once. A misspelled split would hold out nothing.")
        bad = [k for k, _ in spec.limit_per_split if k not in SPLIT_NAMES_ALL]
        if bad or any(v <= 0 for _, v in spec.limit_per_split):
            raise InLoopEvalError(
                f"[eval].limit_per_split {dict(spec.limit_per_split)}: keys must be split names "
                f"({list(SPLIT_NAMES_ALL)}) and every quota > 0")
        if spec.splits and spec.limit_per_split:
            extra = [k for k, _ in spec.limit_per_split if k not in spec.splits]
            if extra:
                raise InLoopEvalError(f"[eval].limit_per_split names {extra}, which [eval].splits "
                                      f"{list(spec.splits)} does not hold out")
        if spec.enabled:
            if spec.every_steps <= 0:
                raise InLoopEvalError(
                    "[eval].enabled is true but every_steps is 0 — a cadence of zero is a branch "
                    "that never fires, and an eval that never fires is the defect this table was "
                    "added to fix. Set a cadence or set enabled = false."
                )
            if spec.draws <= 0 or spec.micro_batch <= 0 or spec.limit < 0:
                raise InLoopEvalError("[eval]: draws and micro_batch must be > 0, limit >= 0")
            if spec.stratified and spec.limit <= 0 and not spec.limit_per_split:
                raise InLoopEvalError("[eval].stratified = true needs a `limit` > 0 (or "
                                      "`limit_per_split`): there is nothing to spread over the "
                                      "splits when every held-out row is scored")
        return spec

    def due(self, step: int) -> bool:
        if not self.enabled:
            return False
        if step == 0:
            return self.at_step_zero
        return step % self.every_steps == 0
