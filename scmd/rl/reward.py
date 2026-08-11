"""The reward adapter: Lean's verdict, binary, through the same seam M7 verifies through.

M9 NEVER SPAWNS LEAN. The online path takes a `VerifyFn`-shaped callable — `(proof_ids, example)
→ verdict with .ok` — which is `scmd.eval.harness.lean_verifier`'s exact signature, injected by
the caller that owns a REPL session (8 workers on node1; the S15 cliff is `[S24.thresholds]`'s
`verify_workers`). The offline path reads `tools/measure/verify_pool.py` output as data. Both
return the same thing: 1.0 for a verified proof, 0.0 otherwise — the verdict stays binary, and
`[S23].reward_oracle_agreement_min = 1.0` is the gate that this adapter agrees with S3's verifier
on proofs the gold oracle scores 1.000000 (a reward that disagrees with the oracle trains the
policy against verifier bugs — caveats.md §3).

Shaped or partial rewards (error position, prefix depth) are a LATER, pre-registered decision:
this module ships the verdict and nothing softer, because every number in the project's
evaluation chain is a verified-or-not and a reward that drifts from that chain is a second
definition of success.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any, Protocol


class _VerdictLike(Protocol):
    ok: bool


def binary_reward(verdict: _VerdictLike | bool) -> float:
    """One verdict → one reward. Bool accepted so offline records need no wrapper class."""
    ok = verdict if isinstance(verdict, bool) else bool(verdict.ok)
    return 1.0 if ok else 0.0


class VerifyReward:
    """The online adapter: wraps an injected `VerifyFn` and never imports what it wraps.

    `verify_fn(proof_ids, example)` must return an object with `.ok` — `EvalHarness`'s
    `VerifyFn` Protocol, which `lean_verifier` satisfies. The example travels with the call
    because verification happens in the TARGET's true prefix environment, not in some global
    scope — the S3 lesson every eval figure already stands on.
    """

    def __init__(self, verify_fn: Callable[..., Any]) -> None:
        self._verify = verify_fn

    def __call__(self, proof_ids: Sequence[int], example: Mapping[str, Any]) -> float:
        return binary_reward(self._verify(proof_ids, example))


def offline_verdicts(path: str | Path, *, key: str = "key",
                     ok_field: str = "ok") -> dict[str, bool]:
    """Read a `verify_pool` verdict JSONL into `{key: ok}` — the batch reward source.

    Tolerant of extra fields, intolerant of missing ones: a record without the key or the verdict
    is a record this must not silently score, so it raises rather than skips.
    """
    out: dict[str, bool] = {}
    p = Path(path)
    for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        rec = json.loads(line)
        if key not in rec or ok_field not in rec:
            raise ValueError(f"{p}:{n}: record lacks {key!r} or {ok_field!r} — refusing to "
                             "score a verdict that is not one")
        out[str(rec[key])] = bool(rec[ok_field])
    return out


def oracle_agreement(reward_fn: Callable[..., float],
                     cases: Sequence[tuple[Sequence[int], Mapping[str, Any], bool]]) -> float:
    """Fraction of cases where the adapter's reward matches the recorded oracle verdict —
    `[S23].rl.reward_oracle_agreement`'s core. `cases` are `(proof_ids, example, oracle_ok)`."""
    if not cases:
        raise ValueError("no cases — an agreement over nothing is not 1.0, it is unmeasured")
    hits = sum(1 for ids, ex, ok in cases if (reward_fn(ids, ex) >= 0.5) == bool(ok))
    return hits / len(cases)
