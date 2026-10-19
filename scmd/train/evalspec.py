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
    # v6 (WP-C wires the per-slice stratified `limit`; the key is ADMITTED here so the v6 configs
    # load on this lineage — WP-C's `EvalSpec` supersedes this field at the merge)
    "stratified",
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
    #: v6: `limit` drawn per held-out slice (stratified) rather than over the union (WP-C's
    #: `limit_per_split`); accepted and recorded here, acted on by WP-C's evaluator
    stratified: bool = False

    @classmethod
    def from_mapping(cls, raw: Mapping[str, Any] | None) -> EvalSpec:
        d = dict(raw or {})
        unknown = set(d) - set(EVAL_KEYS)
        if unknown:
            raise InLoopEvalError(
                f"[eval]: unknown key(s) {sorted(unknown)}; known: {list(EVAL_KEYS)}"
            )
        spec = cls(
            enabled=bool(d.get("enabled", False)),
            every_steps=int(d.get("every_steps", 0)),
            limit=int(d.get("limit", 2048)),
            limit_seed=int(d.get("limit_seed", 0)),
            draws=int(d.get("draws", 2)),
            micro_batch=int(d.get("micro_batch", 32)),
            at_step_zero=bool(d.get("at_step_zero", True)),
            stratified=bool(d.get("stratified", False)),
        )
        if spec.enabled:
            if spec.every_steps <= 0:
                raise InLoopEvalError(
                    "[eval].enabled is true but every_steps is 0 — a cadence of zero is a branch "
                    "that never fires, and an eval that never fires is the defect this table was "
                    "added to fix. Set a cadence or set enabled = false."
                )
            if spec.draws <= 0 or spec.micro_batch <= 0 or spec.limit < 0:
                raise InLoopEvalError("[eval]: draws and micro_batch must be > 0, limit >= 0")
        return spec

    def due(self, step: int) -> bool:
        if not self.enabled:
            return False
        if step == 0:
            return self.at_step_zero
        return step % self.every_steps == 0
