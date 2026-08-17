"""Verify a candidate dump with a POOLED, TARGET-GROUPED verifier. Shardable across hosts.

NOT A GATED MEASUREMENT. It reads a candidate JSONL and writes a verdict JSONL; it produces no
`measurements.json` and satisfies no `required_measurement`. What it replaces is the verification
half of `scmd.eval.cli s16-pass1`, which is 95% of that command's wall clock.

THE THREE LEVERS, IN THE ORDER THEY MATTER
──────────────────────────────────────────
`node1-pass1-scmd.json` verified 800 candidates in 1,753 s — **0.48 verifications/s**. `[S15]`
measured `eval.verify_per_s` at **31.055/s** over 6,400 verifications at 8 REPL workers on the same
host. That is 64x, and `scmd.eval.gate.verify_throughput`'s own docstring names where it comes from:

  1. **HEADER AMORTISATION, and it is the big one.** A `header` is `declaration_context(src,
     char_start, …)` — the file cut AT the declaration — so it is elaborated once and then every
     candidate for that target is checked against it. `s16-pass1` instead drives a single
     `SessionCycler` that recycles roughly every four candidates (194 recycles over 800), paying
     header environments again and again. Grouping by target pays each header ONCE, and the
     amortisation improves with the draw count: at `n = 64` one header serves 64 candidates against
     `s16-pass1`'s 4. `[S15]`'s own note says its measured rate "can only understate the campaign's"
     for exactly this reason — it grouped 32 where §9 groups ~320.
  2. **EIGHT WORKERS, NOT SIXTEEN.** A VERIFICATION worker retains every environment it elaborates —
     anonymous memory, shared with nothing — where a CORPUS worker is dominated by mathlib's ~5.8 GB
     of mmapped, shared oleans. Reading the corpus pool's "16" as node1's number drove a global OOM
     on 2026-08-03 at `anon-rss 8.3 GB` per worker. Re-measured after the fix: **30.789 checks/s at
     8 workers, peak 10 GB**, against 15.5-23.7/s at 16 with peak ~80 GB. Past the memory cliff more
     workers is SLOWER, and each job retires its session because the pool's RSS guard is only
     consulted BETWEEN jobs. GAP-RUNS-014 added the two bounds that stand INSIDE that window:
     `--worker-rss-gb` (in-job, sampled between candidates; past it the session is retired and the
     in-flight candidate recorded UNVERIFIED — a verdict, not a hole) and `--pool-rss-gb` (total;
     past it the pool refuses to admit new jobs). One malformed candidate drove a worker
     4.5 → 40 GB in 45 s and 8 workers to 89.2 GB on a 93 GB box — twice OOM-killing node1 —
     against a healthy 8-worker peak of 6 GB.
  3. **A SECOND HOST.** Sampling must stay on one machine — GAP-M7-008 measured the same checkpoint
     flipping 11 of 200 targets' solved status across hosts, and that is a GPU-sampling effect.
     Verification is Lean, and both hosts pin the identical `mathlib_rev fabf563a…` and
     `repl_commit 0cc6026`, so it is the deterministic half. Splitting it costs a control rather
     than an argument: `plan/P8-gate/sampler-screen.md` §8 STOP RULE 2 requires node1 to reproduce
     the laptop's committed ambient battery before any cross-host verdict is trusted.

SHARDING IS BY TARGET, NEVER BY CANDIDATE, and that is what makes lever 1 survive lever 3. Splitting
a target's candidates across hosts would make both hosts elaborate the same header, which is the
cost the grouping exists to avoid.

DUPLICATE SOURCES ARE VERIFIED ONCE. `distinct_frac` is 0.87 at baseline and 0.73 under a schedule
variant, so 13-27% of candidates render to a string already checked for that target. The memo is
keyed on `(decl, source)` — never on the source alone, which would score one target's proof against
another's `BASE`, the failure `EvalHarness._repair`'s own cache comments describe.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import OrderedDict
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.common.paths import load_host_config          # noqa: E402
from scmd.lean.pool import (DEFAULT_POOL_TOTAL_RSS_GB,  # noqa: E402
                            DEFAULT_WORKER_RSS_GB, guarded_candidates, map_rounds)


def _load_candidates(paths: list[Path]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for p in paths:
        for ln in p.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                rows.append(json.loads(ln))
    return rows


def _key(r: dict[str, Any]) -> str:
    return f"{r.get('variant', '?')}\t{r['decl']}\t{r['draw']}"


def _lean_bits_no_repl(cfg: Any) -> tuple[Any, Any, Any]:
    """`(LeanPaths, mathlib_root, NameUniverse)` WITHOUT the REPL fallback.

    `scmd.eval.cli._lean_bits` spawns a session and runs `import Mathlib` when
    `$data_root/lean/env_names_v1.tsv` is missing. That is right for a gate whose stage must be
    runnable on a host where no corpus pass ever ran, and wrong here: this tool is supposed to be
    the cheap half, and a silent 6.7 s `import Mathlib` inside a driver advertised as pooled is the
    kind of cost that turns up later as an unexplained constant. Refuse and name the file.
    """
    from scmd.lean.ambient import NameUniverse
    from scmd.lean.repl import LeanPaths

    table = Path(cfg.data_root) / "lean" / "env_names_v1.tsv"
    if not table.is_file():
        raise SystemExit(
            f"{table} is missing. It is the ambient name universe stage 1 admissibility reads. "
            "Build it once with `python -m scmd.eval.cli oracle --n 1` (which spawns a REPL and "
            "dumps it), or copy it from a host that has one — this driver will not spawn a REPL "
            "behind your back to make itself look cheap.")
    return LeanPaths.from_host(cfg), Path(cfg.lean.mathlib_root), NameUniverse.load(table)


class _VerifyRaised:
    """A verifier exception held as a value, so `memo` can serve it per draw like any verdict."""

    def __init__(self, text: str) -> None:
        self.text = text


def verify_group(session: Any, decl: str, group: list[dict[str, Any]], ctx: Any, *,
                 universe: Any = None, timeout_s: int = 300,
                 worker_rss_gb: float | None = DEFAULT_WORKER_RSS_GB,
                 verifier: Any = None) -> dict[str, Any]:
    """One pool job's body: one target's candidates on one session, under GAP-RUNS-014's bound.

    The RSS sample runs BETWEEN candidates (`guarded_candidates` states the sampling point and its
    honest limit). A candidate that drives the worker past `worker_rss_gb` is recorded as a
    VERDICT — `verified: False`, `status: "memory-bound"` — never as a crash and never as a hole,
    because the estimator wants a verdict row; the session is retired on the spot, and the
    un-attempted remainder comes back as `resume` for `map_rounds` to run on a fresh session.

    `verifier` is injected for the fast tier; the default builds M1's real one. Module-level so
    the bound is testable without argparse, a host config, or Lean.
    """
    from scmd.eval.harness import TargetSpec

    if verifier is None:
        from scmd.eval.harness import lean_verifier
        from scmd.lean.env_cache import EnvCache
        cache = EnvCache(session, max_envs=2)
        verifier = lean_verifier(session=session, cache=cache, universe=universe,
                                 timeout_s=timeout_s)
    memo: dict[str, Any] = {}

    def check(r: dict[str, Any]) -> dict[str, Any]:
        spec = TargetSpec(decl=decl, base_names=tuple(r.get("base_names", ())), context=ctx)
        src = str(r.get("source") or "")
        if src not in memo:
            if not src.strip():
                # An empty render is a failure without a Lean question in it. Sending it
                # would spend a round trip to be told so.
                memo[src] = None
            else:
                try:
                    memo[src] = verifier(src, spec)
                except Exception as exc:  # noqa: BLE001 — the whole point is the verdict below
                    # GAP-RUNS-017 (2026-08-17): the class GAP-RUNS-014's guard does not cover. A
                    # candidate whose elaboration TIMES OUT (or crashes the REPL) raised through
                    # here and killed the entire job — on the S27 pilot screen, TWO wedging
                    # candidates (RestrictedProduct.isUnit_of_eventually_isUnit, C1 draws 21/30,
                    # each hanging Lean solo) cost all 512 of their target's verdicts, and the
                    # DONE line said only "1 failed job(s)". Same doctrine as the RSS bound: a
                    # verdict, never a hole. The session may be dead after this; later candidates
                    # on it fail fast into this same branch, and a fresh-session rerun of the
                    # `verify-error` rows is cheap because they are named.
                    memo[src] = _VerifyRaised(f"{type(exc).__name__}: {exc}")
        v = memo[src]
        if isinstance(v, _VerifyRaised):
            return {
                "variant": r.get("variant", "?"), "decl": decl, "draw": r["draw"],
                "verified": False, "admissible": False, "correct": False,
                "status": "verify-error", "decided_at": "exception-guard",
                "errors": [v.text[:400]], "outside_base": [],
            }
        return {
            "variant": r.get("variant", "?"), "decl": decl, "draw": r["draw"],
            "verified": bool(getattr(v, "verified", False)),
            "admissible": bool(getattr(v, "admissible", False)),
            "correct": bool(getattr(v, "correct", False)),
            "status": str(getattr(v, "status", "") or ("empty-render" if v is None else "")),
            "decided_at": str(getattr(v, "decided_at", "")),
            "errors": [str(e)[:400] for e in (getattr(v, "errors", ()) or ())][:3],
            "outside_base": list(getattr(v, "outside_base", ()) or ())[:8],
        }

    def mark_unverified(r: dict[str, Any], gb: float) -> dict[str, Any]:
        return {
            "variant": r.get("variant", "?"), "decl": decl, "draw": r["draw"],
            "verified": False, "admissible": False, "correct": False,
            "status": "memory-bound", "decided_at": "rss-guard",
            "errors": [f"worker RSS {gb:.2f} GB exceeded worker_rss_gb={worker_rss_gb} during "
                       "this candidate; session retired, candidate UNVERIFIED (GAP-RUNS-014)"],
            "outside_base": [],
        }

    recs, remaining, tripped_gb = guarded_candidates(session, group, check, mark_unverified,
                                                     limit_gb=worker_rss_gb)
    if tripped_gb is None:
        # Retire rather than hand back: this session now holds this target's header environment,
        # which is anonymous, and the pool's `recycle_after_rss_gb` guard only runs BETWEEN jobs.
        # (`guarded_candidates` already retired it on the tripped path.)
        session.retire()
    return {"recs": recs, "n_lean": sum(1 for v in memo.values() if v is not None),
            "tripped_gb": tripped_gb,
            "resume": (decl, remaining) if remaining else None}


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--candidates", required=True, nargs="+",
                    help="candidate JSONL(s) — `sampler_screen.py` output or `--dump-candidates`")
    ap.add_argument("--out", required=True, help="verdict JSONL; appended, resumable")
    ap.add_argument("--workers", type=int, default=0,
                    help="0 = the host config's `repl_pool_solo` (node1 8, laptop 4). NEVER 16: a "
                         "verification worker retains anonymous environments and 16 OOMed node1")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--of", type=int, default=1, help="shard TARGETS, never candidates")
    ap.add_argument("--job-timeout-s", type=int, default=3600)
    ap.add_argument("--timeout-s", type=int, default=300)
    ap.add_argument("--worker-rss-gb", type=float, default=DEFAULT_WORKER_RSS_GB,
                    help="GAP-RUNS-014's in-job PER-WORKER bound, sampled between candidates: past "
                         "it the session is retired and the in-flight candidate recorded "
                         "UNVERIFIED (a verdict, not a hole). One runaway hit 40 GB in 45 s, so "
                         "--timeout-s is no substitute")
    ap.add_argument("--pool-rss-gb", type=float, default=DEFAULT_POOL_TOTAL_RSS_GB,
                    help="GAP-RUNS-014's POOL total bound: past it the pool refuses to admit new "
                         "jobs. 0 disables. The healthy 8-worker peak is 6 GB; the runaway "
                         "reached 89.2 GB and OOM-killed node1 twice")
    ap.add_argument("--limit-targets", type=int, default=0, help="0 = all. A calibration knob.")
    ap.add_argument("--records", default="", help="override S2's records.jsonl")
    return ap


def main() -> int:
    args = _parser().parse_args()

    from scmd.eval.smoke import contexts_for
    from scmd.lean.pool import Job, PoolConfig, ReplPool
    from scmd.lean.repl import ReplOutcome, ReplResult

    cfg = load_host_config()
    workers = args.workers or int(cfg.lean.repl_pool_solo)
    if workers > 8:
        raise SystemExit(
            f"--workers {workers}: refused. A verification worker RETAINS every header environment "
            "it elaborates (anonymous, unshared), unlike a corpus worker dominated by shared "
            "oleans. 16 drove a global OOM on node1 (2026-08-03, anon-rss 8.3 GB/worker) and was "
            "also HALF THE SPEED — 15.5-23.7 checks/s against 30.789 at 8 workers.")
    paths, mathlib_root, universe = _lean_bits_no_repl(cfg)
    # The versioned artifact name comes from `scmd.lean.corpus`, never from a literal here.
    # `test_no_versioned_artifact_dir_is_written_twice_in_the_source` caught exactly that in this
    # file: a hardcoded `extract_v2` is a copy that goes stale the day the extraction is re-cut,
    # and it would go stale by silently reading an older corpus rather than by failing.
    from scmd.lean.corpus import ARTIFACT_DIRS

    records = (Path(args.records) if args.records else
               Path(cfg.data_root) / "corpus" / ARTIFACT_DIRS["extract"] / "records.jsonl")

    cands = _load_candidates([Path(p) for p in args.candidates])
    out_path = Path(args.out)
    done: set[str] = set()
    if out_path.exists():
        for ln in out_path.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                done.add(_key(json.loads(ln)))
    todo = [r for r in cands if _key(r) not in done]

    # SHARD BY TARGET so a header is elaborated on exactly one host. Sharding by candidate would
    # make every host pay every header, which is the cost the grouping exists to remove.
    targets = sorted({r["decl"] for r in todo})
    if args.limit_targets:
        targets = targets[:args.limit_targets]
    mine = set(targets[args.shard::args.of]) if args.of > 1 else set(targets)
    todo = [r for r in todo if r["decl"] in mine]
    if not todo:
        print("nothing to do (all verified, or this shard is empty)", file=sys.stderr)
        return 0

    by_target: OrderedDict[str, list[dict[str, Any]]] = OrderedDict()
    for r in todo:
        by_target.setdefault(r["decl"], []).append(r)
    print(f"host {cfg.name} · shard {args.shard}/{args.of} · {len(by_target)} targets · "
          f"{len(todo)} candidates · {workers} workers", file=sys.stderr)

    ctxs = contexts_for(sorted(by_target), records=records, mathlib_root=mathlib_root)
    missing = [d for d in by_target if d not in ctxs]
    if missing:
        raise SystemExit(f"{len(missing)} target(s) have no Lean context, e.g. {missing[:3]}")

    def make_job(round_no: int, gi: int, item: tuple[str, list[dict[str, Any]]]) -> Job:
        decl, group = item

        def work(session: Any, timeout_s: int) -> tuple[ReplResult, Any]:
            del timeout_s
            value = verify_group(session, decl, group, ctxs[decl], universe=universe,
                                 timeout_s=args.timeout_s, worker_rss_gb=args.worker_rss_gb or None)
            return (ReplResult(ok=True, outcome=ReplOutcome.CLEAN, raw={"messages": []}), value)

        return Job(key=f"vt-r{round_no}-{gi:05d}", work=work, timeout_s=args.job_timeout_s)

    items = list(by_target.items())
    out_path.parent.mkdir(parents=True, exist_ok=True)
    n_rec = n_lean = n_failed = n_jobs = n_bound = 0
    t0 = time.perf_counter()
    # GAP-RUNS-014: BOTH bounds are explicit here — the per-worker in-job bound rides inside
    # `verify_group`, and the pool total bound stops admitting jobs. The old code took
    # `PoolConfig`'s default `recycle_after_rss_gb` silently, and that guard is unreachable
    # during a job anyway.
    cfg_pool = PoolConfig(n_workers=workers, warm="none",
                          recycle_after_rss_gb=args.worker_rss_gb or 8.0,
                          max_total_rss_gb=args.pool_rss_gb or None)
    with ReplPool(cfg_pool, paths) as pool, out_path.open("a", encoding="utf-8") as fh:
        pool.warmup()                       # spawn is outside the window, as `[S15]` measures it
        t0 = time.perf_counter()
        # `map_rounds`, not `map`: a job that trips the in-job RSS bound comes back with its
        # un-attempted remainder, which re-runs on a fresh session next round.
        for res in map_rounds(pool, items, make_job):
            n_jobs += 1
            if res.ok and res.value:
                for rec in res.value["recs"]:
                    fh.write(json.dumps(rec, sort_keys=True) + "\n")
                fh.flush()                  # a long pass must survive being killed at any point
                n_rec += len(res.value["recs"])
                n_lean += res.value["n_lean"]
                n_bound += sum(1 for rec in res.value["recs"]
                               if rec.get("status") == "memory-bound")
            else:
                n_failed += 1
                err = getattr(res, "error", None) or getattr(res, "exception", None) or res
                print(f"  FAILED JOB: {str(err)[:300]}", file=sys.stderr)
            if n_jobs % 10 == 0:
                el = time.perf_counter() - t0
                print(f"  {n_jobs} jobs ({len(items)} targets) · {n_rec} verdicts · {n_lean} Lean "
                      f"checks · {n_rec / max(el, 1e-9):.2f} verdicts/s "
                      f"({n_lean / max(el, 1e-9):.2f} checks/s) · {el / 60:.1f} min",
                      file=sys.stderr)
    wall = time.perf_counter() - t0
    print(f"DONE host {cfg.name} shard {args.shard}/{args.of}: {n_rec} verdicts "
          f"({n_lean} Lean checks, {n_bound} memory-bound) in {wall:.0f}s "
          f"= {n_rec / max(wall, 1e-9):.2f} verdicts/s · {n_failed} failed job(s) · "
          f"{pool.stats.refusals} admission refusal(s) -> {out_path}",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
