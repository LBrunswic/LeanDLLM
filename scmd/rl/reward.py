"""The reward adapter: Lean's verdict, binary, one render away from the seam M7 verifies through.

M9 NEVER SPAWNS LEAN. The online path takes an injected callable `(proof_ids, example) -> verdict`
— which is `scmd.eval.harness`'s `VerifyFn` (`(source, spec) -> ProofVerdict`) with the render
folded in by the caller that owns the REPL session: `render_candidate(ids, spec, V, tokenizer)`
then `lean_verifier(...)`, exactly as `EvalHarness` composes them. The composition lives with the
caller (`scmd/eval/agreement.py` is the worked example) and NOT here, because the render and the
verifier are M7's and M1's decisions and a second copy of either in this module would be a second
convention. The offline path reads `tools/measure/verify_pool.py` output as data. Both return the
same thing: 1.0 for a verified proof, 0.0 otherwise — the verdict stays binary, and
`[S23].reward_oracle_agreement_min = 1.0` is the gate that this adapter agrees with S3's verifier
on proofs the gold oracle scores 1.000000 (a reward that disagrees with the oracle trains the
policy against verifier bugs — caveats.md §3).

THE VERDICT FIELD IS `verified`, AND `ok` IS REFUSED ON PURPOSE. The first version of this module
read `.ok`, because every test fed it a stub shaped to match — the exact synthetic-source failure
S16's pre-flight named, one module over. The real objects at the seam (`ProofVerdict`, M1's
`Verdict`) expose `verified = closed ∧ admissible ∧ axioms_ok` and have no `ok` at all; the object
that DOES have `.ok` is `ReplResult`, whose `ok` means "the REPL ran", not "the proof verified" —
scoring it would reward every candidate whose check merely executed. So `binary_reward` reads
`verified`, accepts a bare bool (the offline path's currency), and RAISES on anything else.

Shaped or partial rewards (error position, prefix depth) are a LATER, pre-registered decision:
this module ships the verdict and nothing softer, because every number in the project's
evaluation chain is a verified-or-not and a reward that drifts from that chain is a second
definition of success.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any


def binary_reward(verdict: Any) -> float:
    """One verdict -> one reward. Accepts a bool (offline records) or an object with `verified`.

    An object WITHOUT `verified` is a `TypeError`, not a 0.0: the plausible wrong inputs here are
    `ReplResult` (whose `.ok` is an infrastructure flag) and a raw JSON dict, and both would score
    silently under any fallback — in the direction that trains the policy on noise.
    """
    if isinstance(verdict, bool):
        return 1.0 if verdict else 0.0
    if hasattr(verdict, "verified"):
        return 1.0 if bool(verdict.verified) else 0.0
    raise TypeError(
        f"{type(verdict).__name__} carries no `verified` — not a proof verdict. (If it has `.ok`, "
        "it is probably a ReplResult, whose ok means 'the REPL ran', not 'the proof verified'.)")


class VerifyReward:
    """The online adapter: wraps an injected verifier-shaped callable and never imports what it
    wraps.

    `verify_fn(proof_ids, example)` must return M1's/M7's verdict shape (an object with
    `verified`) or a bool. It is ONE RENDER AWAY from `EvalHarness`'s `VerifyFn`: the caller that
    owns a REPL session composes `render_candidate` with `lean_verifier` and hands the composition
    in — see `scmd/eval/agreement.py`. The example travels with the call because verification
    happens in the TARGET's true prefix environment, not in some global scope — the S3 lesson
    every eval figure already stands on.
    """

    def __init__(self, verify_fn: Callable[..., Any]) -> None:
        self._verify = verify_fn

    def __call__(self, proof_ids: Sequence[int], example: Mapping[str, Any]) -> float:
        return binary_reward(self._verify(proof_ids, example))


#: One `tools/measure/verify_pool.py` record's identity. The pool keys a verdict by which VARIANT
#: drew WHICH DRAW of WHICH TARGET — there is no single `key` field, and the first version of
#: `offline_verdicts` defaulted to one that no real record carries.
POOL_KEY_FIELDS: tuple[str, ...] = ("variant", "decl", "draw")
POOL_OK_FIELD: str = "verified"


def offline_verdicts(path: str | Path, *, key_fields: Sequence[str] = POOL_KEY_FIELDS,
                     ok_field: str = POOL_OK_FIELD) -> dict[tuple, bool]:
    """Read a `verify_pool` verdict JSONL into `{(variant, decl, draw): verified}` — the batch
    reward source.

    The defaults are the pool's OWN record schema (`tools/measure/verify_pool.py` writes
    `{"variant", "decl", "draw", "verified", "admissible", "correct", "status", ...}`), so reading
    a real verdict file needs no arguments. Tolerant of extra fields, intolerant of missing ones:
    a record without its identity or its verdict is a record this must not silently score, so it
    raises rather than skips.
    """
    out: dict[tuple, bool] = {}
    p = Path(path)
    fields = tuple(key_fields)
    for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        rec = json.loads(line)
        missing = [f for f in (*fields, ok_field) if f not in rec]
        if missing:
            raise ValueError(f"{p}:{n}: record lacks {missing} — refusing to score a verdict "
                             "that is not one")
        out[tuple(rec[f] for f in fields)] = bool(rec[ok_field])
    return out


def oracle_agreement(reward_fn: Callable[..., float],
                     cases: Sequence[tuple[Sequence[int], Mapping[str, Any], bool]]) -> float:
    """Fraction of cases where the adapter's reward matches the recorded oracle verdict —
    `[S23].rl.reward_oracle_agreement`'s core. `cases` are `(proof_ids, example, oracle_ok)`."""
    if not cases:
        raise ValueError("no cases — an agreement over nothing is not 1.0, it is unmeasured")
    hits = sum(1 for ids, ex, ok in cases if (reward_fn(ids, ex) >= 0.5) == bool(ok))
    return hits / len(cases)
