"""`python -m scmd.lean.cli` — self-check and pool measurement.

Every number M1 contributes to a stage report comes from here rather than from an ad-hoc script, so
a reviewer can re-run the exact command that produced it. That is not a style preference: the
measurement scripts this project inherited hardcoded an absolute `ROOT` and an `OUT` pointing at a
scratch directory that no longer exists, which makes their figures unreproducible today even though
the figures themselves are correct.

    python -m scmd.lean.cli selfcheck                 # is this host's Lean substrate usable?
    python -m scmd.lean.cli pool-probe --sessions 8   # Pss per worker + speedup; sizes the pool
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from scmd.common.paths import load_host_config, validate
from scmd.lean.pool import Job, PoolConfig, ReplPool, probe_worker_pss, recommend_workers
from scmd.lean.repl import LeanPaths, ReplSession, available, lean_path, repl_revision, verify_pins


def _paths(args: argparse.Namespace) -> tuple[LeanPaths, object]:
    cfg = load_host_config(args.host or None)
    validate(cfg, require_lean=True, require_data=False)
    return LeanPaths.from_host(cfg), cfg


def cmd_selfcheck(args: argparse.Namespace) -> int:
    """The vendored driver's `_self_check`, as a command. Also runs as pytest in the `lean` tier."""
    paths, cfg = _paths(args)
    fails: list[str] = []

    def chk(cond: bool, label: str) -> None:
        print(("  PASS  " if cond else "  FAIL  ") + label)
        if not cond:
            fails.append(label)

    ok, detail = available(paths)
    chk(ok, f"REPL present at the pinned revision ({detail})")
    chk(verify_pins(paths) == [], f"pins verify ({'; '.join(verify_pins(paths)) or 'all good'})")
    chk("mathlib" in lean_path(paths), "LEAN_PATH comes from lake and mentions mathlib")

    if not args.with_lean:
        print("\n(run with --with-lean to exercise a real session)")
        return 1 if fails else 0

    t0 = time.perf_counter()
    with ReplSession(paths) as s:
        imp = s.import_mathlib()
        t_import = time.perf_counter() - t0
        chk(imp.ok and imp.env is not None, f"import Mathlib established an env in {t_import:.2f}s")

        t1 = time.perf_counter()
        good = s.run("theorem _sc_ok (x : Real) : 0 <= |x| := by positivity")
        t_reuse = time.perf_counter() - t1
        chk(good.clean(), f"a true goal closes cleanly ({good.errors or 'no errors'})")
        chk(t_reuse < 2.0, f"the environment is reused ({t_reuse:.3f}s vs {t_import:.2f}s import)")

        bad = s.run("theorem _sc_false (x : Real) : 0 < |x| := by positivity")
        chk(bad.ok and not bad.clean(),
            "a FALSE goal is reported not-clean, never silently accepted")
        chk(bad.first_error_pos() is not None, "an error carries a position for the repair loop")

        hole = s.run("theorem _sc_hole (x : Real) : 0 <= |x| := by sorry")
        chk(bool(hole.sorries) and not hole.clean(), "a `sorry` hole is visible to the caller")

        tac = s.run("theorem _sc_tac (n k : Nat) : n <= n + k := by\n"
                    "  exact Nat.le_add_right n k", all_tactics=True)
        used = {c for t in tac.tactics for c in t.get("usedConstants", [])}
        chk(tac.clean() and bool(tac.tactics), f"allTactics returns spans ({len(tac.tactics)})")
        chk(any("le_add_right" in c for c in used),
            "usedConstants names the real lemma (the over-count detector)")
        chk("n" not in used and "k" not in used,
            "usedConstants excludes local binders")

        # GAP-M1-001, exercised end to end.
        t2 = time.perf_counter()
        to = s.run("#eval (IO.sleep 12000 : IO Unit)", timeout_s=3)
        chk(to.outcome.value == "timeout" and not to.outcome.is_verdict,
            f"a timeout is classified as infrastructure, not as a verdict ({to.outcome.value})")
        chk(s.poisoned is not None,
            "the session is POISONED after a timeout (GAP-M1-001: it used to keep serving, "
            "9.16 s slow, from an abandoned reader)")
        print(f"          (timeout path took {time.perf_counter() - t2:.1f}s)")

    print(f"\n  {'FAIL' if fails else 'ALL GREEN'} — scmd.lean self-check on {cfg.name}, "
          f"{len(fails)} failure(s)")
    return 1 if fails else 0


def cmd_pool_probe(args: argparse.Namespace) -> int:
    """Measure Pss per worker and pool speedup. The numbers that size the production pool.

    §9 budgeted the eval campaign as "1-2 hours across 24 cores", which assumes a core-bound pool.
    It is RAM-bound: mathlib's ~5.8 GB of oleans are mmapped and shared, but each session's private
    elaboration state is several GB, so the achievable worker count is what Pss allows. Measuring it
    is the first thing that re-scopes the eval budget, so it happens here and gets committed.
    """
    paths, cfg = _paths(args)
    out: dict[str, object] = {"host": cfg.name, "ram_gb": cfg.ram_gb}

    m = probe_worker_pss(paths)
    out.update(m)
    print(f"single session : import {m['import_wall_s']}s · reused {m['reused_cmd_s']}s · "
          f"Pss {m['pss_gb']} GB", flush=True)

    n_jobs = args.jobs

    def jobs(tag: str) -> list[Job]:
        return [Job(f"{tag}{i}",
                    {"cmd": f"theorem _bm_{tag}_{i} (n : Nat) : n + 0 = n := by simp", "env": 0})
                for i in range(n_jobs)]

    # `recycle_after_jobs` is disabled for the benchmark so the measurement is of steady-state
    # throughput rather than of restart cost — recycling is a correctness feature, not a throughput
    # one, and mixing them would understate both.
    base_cfg = dict(warm="import", recycle_after_jobs=10 ** 9)

    # Every configuration is WARMED before the clock starts. Otherwise `n x import Mathlib` lands
    # inside the timed region and the reported rate depends on the job count rather than on the pool
    # — which is exactly how this benchmark first produced 67 jobs/s and 38 jobs/s for the same
    # 16-worker pool.
    single = 0.0
    for n in sorted(set([1, *args.sessions])):
        with ReplPool(PoolConfig(n_workers=n, **base_cfg), paths) as p:  # type: ignore[arg-type]
            warm = p.warmup()
            t0 = time.perf_counter()
            res = p.map_ordered(jobs(f"w{n}"))
            tn = time.perf_counter() - t0
            stats = p.stats.as_dict()
            live_in_block = len(p.orphan_pids())
        orphans = p.orphan_pids()
        bad = [r for r in res if not (r.ok and r.result and r.result.clean())]
        if bad:
            print(f"FAIL: {len(bad)} job(s) did not close at n={n}: {bad[0].error}")
            return 1
        rate = n_jobs / tn
        if n == 1:
            single = rate
        speedup = rate / single if single else 1.0
        out[f"w{n}_jobs_per_s"] = round(rate, 2)
        out[f"w{n}_ms_per_job"] = round(1000 * tn / n_jobs, 1)
        out[f"w{n}_speedup"] = round(speedup, 2)
        out[f"w{n}_warmup_wall_s"] = warm["warmup_wall_s"]
        out[f"w{n}_total_pss_gb"] = warm["total_pss_gb"]
        out[f"w{n}_pss_per_worker_gb"] = warm["pss_per_worker_gb"]
        out[f"w{n}_orphans_after_exit"] = len(orphans)
        print(f"{n:2d} workers     : warmup {warm['warmup_wall_s']:5.1f}s  run {tn:6.1f}s  "
              f"{rate:6.2f} jobs/s  {1000 * tn / n_jobs:6.1f} ms/job  speedup {speedup:5.2f}x  "
              f"total Pss {warm['total_pss_gb']:5.2f} GB ({warm['pss_per_worker_gb']:.2f}/worker)  "
              f"orphans-after {len(orphans)}", flush=True)

    out["recommend_workers"] = recommend_workers(float(m["pss_gb"]), cfg.ram_gb)
    print(f"\nrecommend {out['recommend_workers']} workers on {cfg.ram_gb} GB "
          f"(Pss {m['pss_gb']} GB/session, reserving the olean cache and the trainer)")

    if args.out:
        Path(args.out).write_text(json.dumps(out, indent=2, sort_keys=True) + "\n",
                                  encoding="utf-8")
        print(f"wrote {args.out}")
    else:
        print(json.dumps(out, indent=2, sort_keys=True))
    return 0


def cmd_fixtures(args: argparse.Namespace) -> int:
    """Regenerate the committed fixture set.

    Never run as a side effect of anything. Fixtures encode expected OUTPUTS of the code under test,
    so a legitimate extractor improvement makes them red — and regenerating silently would destroy
    exactly the value they have. The commit that changes an expectation must say why.
    """
    from scmd.lean.fixtures import build
    paths, cfg = _paths(args)
    assert paths.mathlib_root is not None
    out = Path(args.out)
    s = ReplSession(paths)
    try:
        manifest = build(s, paths.mathlib_root, out, seed=args.seed, max_files=args.max_files,
                         new_session=lambda: ReplSession(paths))
    finally:
        s.close()
    print(f"\n{manifest['n_decls']} declarations from {manifest['n_modules']} modules -> {out}")
    for k, v in sorted(manifest["categories"].items()):
        print(f"  {k:22s} {v}")
    print(f"  total {manifest.get('total_bytes', 0) / 1024:.0f} KB")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m scmd.lean.cli", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="", help="override host config selection")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sc = sub.add_parser("selfcheck", help="is this host's Lean substrate usable?")
    sc.add_argument("--with-lean", action="store_true", help="also start a real session")
    sc.set_defaults(func=cmd_selfcheck)

    fx = sub.add_parser("fixtures", help="emit tests/fixtures/corpus_mini from real mathlib")
    fx.add_argument("--out", default="tests/fixtures/corpus_mini")
    fx.add_argument("--seed", type=int, default=0)
    fx.add_argument("--max-files", type=int, default=60)
    fx.set_defaults(func=cmd_fixtures)

    pp = sub.add_parser("pool-probe", help="measure Pss per worker and pool speedup")
    pp.add_argument("--sessions", type=int, nargs="+", default=[4, 8, 16])
    pp.add_argument("--jobs", type=int, default=600, help="jobs per configuration")
    pp.add_argument("--out", default="", help="write the measurements as JSON here")
    pp.set_defaults(func=cmd_pool_probe)

    args = ap.parse_args(argv)
    print(f"repl @ {repl_revision(LeanPaths.from_host(load_host_config(args.host or None)))}",
          file=sys.stderr)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
