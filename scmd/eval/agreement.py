"""`[S23].rl.reward_oracle_agreement`'s producer: M9's adapter against the live oracle chain.

WHY THIS LIVES IN M7 AND NOT IN `scmd/rl/`
──────────────────────────────────────────
M9's contract (`plan/P12-rl/objective.md`, held by `test_scmd_rl_never_imports_scmd_lean`) is
that rewards arrive through an INJECTED callable and nothing in `scmd/rl/` spawns Lean. So the
caller that owns the REPL session — this module — lives on M7's side of the seam, composes
`render_candidate -> lean_verifier` exactly as `EvalHarness` does, hands the composition to
`scmd.rl.reward.VerifyReward`, and what gets measured is the ADAPTER, end to end, against the
same 200-target fixture the gold oracle scores 1.000000 on.

WHAT AGREEMENT MEANS HERE, AND WHY IT IS NOT A TAUTOLOGY
────────────────────────────────────────────────────────
The adapter wraps the verifier, so comparing its reward to the verdict of ITS OWN call would be
circular. The comparison is against the oracle's PRE-REGISTERED expectation instead: every gold
proof is expected verified (S15's repaired 1.000000, re-established live by this run), every
corrupted companion is expected not. What that measures is everything the wrap can get wrong —
the verdict field mapping (`verified`, not `ReplResult.ok` — the defect the first adapter
actually had), the render composition, the example/spec plumbing, the prefix environment — plus
the oracle itself, since any live gold failure drops agreement below 1.0.

THE CORRUPTION IS AT THE IDS LEVEL, BECAUSE THAT IS WHERE A SAMPLED PROOF IS WRONG
──────────────────────────────────────────────────────────────────────────────────
S15's negative arm corrupts the rendered SOURCE (`corrupt_proof`). The adapter's input is ids, so
this pass appends the same `exact scmd_absurd…` line AS TOKEN IDS — decode is concatenative, so
on tactic proofs the rendered result is byte-identical to `corrupt_proof`'s output, and
`test_rl_gate.py` pins that identity on the committed fixture. Term-mode proofs are excluded from
the corrupted arm only (their corruption WRAPS the proof, which no ids suffix can express) and
the exclusion is counted on the row.
"""

from __future__ import annotations

import time
from typing import Any, Mapping, Sequence

__all__ = ["corrupt_ids", "reward_agreement"]


def corrupt_ids(ids: Sequence[int], tokenizer: Any) -> list[int]:
    """The ids-level negative arm: the gold labels plus `\\n  exact <CORRUPTION>` as tokens.

    Appending ENCODED ids and not editing the source keeps the corruption inside the alphabet the
    adapter actually consumes; decode being concatenative makes the rendered result identical to
    `corrupt_proof(source, has_tactic_proof=True)`, which is the claim the fixture test pins.

    The codec string is built as a CONTINUATION fragment — `CODEC.marker(2)` for the newline plus
    its two-space indent, and no `LEAD`. `tokenizer.encode` would prepend `LEAD` (S4's
    fragment-start space, worth 2.74% of the corpus), which lands MID-string here and decodes to
    a literal space before the newline — one byte off `corrupt_proof`, found by the fixture test
    on its first run.
    """
    from scmd.eval.harness import CORRUPTION
    from scmd.tok.codec import CODEC

    tail = f" {CODEC.marker(2)} exact {CORRUPTION}"
    return list(ids) + [int(t) for t in tokenizer.encode_codec(tail)]


def reward_agreement(rows: Sequence[Mapping[str, Any]], *, paths: Any, mathlib_root: Any,
                     universe: Any, tokenizer: Any, vocab_size: int, workers: int = 8,
                     job_timeout_s: int = 1800, sources: Sequence[Any] = ()) -> dict[str, Any]:
    """The gated row's detail: adapter reward vs expected oracle verdict over gold + corrupted.

    One pool job per target (a header is the file cut at the declaration, so no grouping can
    merge two — `scmd.eval.gate._header_groups` measured it), each job pays one header
    environment, runs its 1–2 cases through a fresh `VerifyReward`, and RETIRES its session —
    the S15 OOM lesson, same shape as `verify_throughput`. A failed job's cases count as
    MISMATCHES (`status = "job-failed"`), never as a smaller denominator: an unmeasured case
    reported as absent would let an infrastructure failure read as agreement.
    """
    # `_oracle_rows` is ONE construction of the oracle triples — the same drift argument as
    # `verify_throughput`: this pass must verify the same triples the oracle does, or "over the
    # gold-oracle fixture" stops being true.
    from scmd.eval.gate import _oracle_rows
    from scmd.eval.harness import CORRUPTION, _gold_ids, lean_verifier, render_candidate
    from scmd.lean.corpus import prepare_targets
    from scmd.lean.env_cache import EnvCache
    from scmd.lean.pool import Job, PoolConfig, ReplPool
    from scmd.lean.repl import ReplOutcome, ReplResult
    from scmd.rl.reward import VerifyReward

    prepared = prepare_targets(rows, mathlib_root, sources=sources)
    orows = _oracle_rows(prepared)

    # CPU pre-pass: build every case before any session exists. A row whose gold labels cannot
    # be built is a broken chain UNDER the adapter — recorded as a mismatch with its mechanism,
    # not skipped (at S15's repaired fixture the expected count is zero).
    label_failures: list[dict[str, Any]] = []
    per_target: list[tuple[Any, list[tuple[list[int], bool, str]]]] = []
    n_term_excluded = 0
    for row in orows:
        try:
            ids, _canon = _gold_ids(row, tokenizer, vocab_size)
        except Exception as exc:  # noqa: BLE001 — a label failure IS an agreement failure
            label_failures.append({"decl": row.spec.decl, "arm": "gold", "want": True,
                                   "match": False,
                                   "status": f"label-error: {type(exc).__name__}: {exc}"[:200]})
            continue
        cases: list[tuple[list[int], bool, str]] = [(list(ids), True, "gold")]
        if row.has_tactic_proof:
            cases.append((corrupt_ids(ids, tokenizer), False, "corrupted"))
        else:
            n_term_excluded += 1
        per_target.append((row, cases))

    def make_job(gi: int, row: Any, cases: list[tuple[list[int], bool, str]]) -> Job:
        def work(session: Any, timeout_s: int) -> tuple[ReplResult, Any]:
            del timeout_s
            cache = EnvCache(session, max_envs=2)
            vf = lean_verifier(session=session, cache=cache, universe=universe)

            def composed(proof_ids: Sequence[int], example: Mapping[str, Any]) -> Any:
                spec = example["spec"]
                return vf(render_candidate(proof_ids, spec, vocab_size, tokenizer=tokenizer),
                          spec)

            reward = VerifyReward(composed)
            example = {"decl": row.spec.decl, "spec": row.spec}
            recs = []
            for ids, want, arm in cases:
                try:
                    r = reward(ids, example)
                    status = "ok"
                    match = (r >= 0.5) == want   # `oracle_agreement`'s own predicate
                except Exception as exc:  # noqa: BLE001 — an adapter crash is a mismatch WITH a
                    r, match = None, False       # mechanism, not a smaller denominator
                    status = f"adapter-error: {type(exc).__name__}: {exc}"[:200]
                recs.append({"decl": row.spec.decl, "arm": arm, "reward": r, "want": want,
                             "match": match, "status": status})
            session.retire()
            return (ReplResult(ok=True, outcome=ReplOutcome.CLEAN, raw={"messages": []}),
                    {"recs": recs})

        return Job(key=f"agree-{gi:03d}", work=work, timeout_s=job_timeout_s)

    jobs = [make_job(i, row, cases) for i, (row, cases) in enumerate(per_target)]
    planned = {f"agree-{i:03d}": cases for i, (_row, cases) in enumerate(per_target)}
    decls = {f"agree-{i:03d}": row.spec.decl for i, (row, _cases) in enumerate(per_target)}

    recs: list[dict[str, Any]] = list(label_failures)
    n_failed_jobs = 0
    with ReplPool(PoolConfig(n_workers=workers, warm="none"), paths) as pool:
        pool.warmup()   # spawn outside the window, as [S15] measures it
        t0 = time.perf_counter()
        for res in pool.map(jobs):
            if res.ok and res.value:
                recs.extend(res.value["recs"])
            else:
                n_failed_jobs += 1
                for _ids, want, arm in planned[res.key]:
                    recs.append({"decl": decls[res.key], "arm": arm, "reward": None,
                                 "want": want, "match": False, "status": "job-failed"})
        wall = time.perf_counter() - t0
        stats = pool.stats.as_dict()

    gold = [r for r in recs if r["arm"] == "gold"]
    corr = [r for r in recs if r["arm"] == "corrupted"]
    by_status: dict[str, int] = {}
    for r in recs:
        by_status[r["status"]] = by_status.get(r["status"], 0) + 1
    n_match = sum(1 for r in recs if r["match"])
    return {"n_targets": len(orows), "n_cases": len(recs), "n_gold": len(gold),
            "n_corrupted": len(corr), "n_term_excluded": n_term_excluded,
            "n_match": n_match, "frac": (n_match / len(recs)) if recs else 0.0,
            "gold_verified": sum(1 for r in gold if r["reward"] == 1.0),
            "corrupted_verified": sum(1 for r in corr if r["reward"] == 1.0),
            "by_status": by_status, "corruption": CORRUPTION,
            "mismatches": [r for r in recs if not r["match"]][:12],
            "n_failed_jobs": n_failed_jobs, "workers": workers,
            "wall_s": round(wall, 1), "pool": stats}
