"""`python -m scmd.lean.cli` — self-check and pool measurement.

Every number M1 contributes to a stage report comes from here rather than from an ad-hoc script, so
a reviewer can re-run the exact command that produced it. That is not a style preference: the
measurement scripts this project inherited hardcoded an absolute `ROOT` and an `OUT` pointing at a
scratch directory that no longer exists, which makes their figures unreproducible today even though
the figures themselves are correct.

    python -m scmd.lean.cli selfcheck                 # is this host's Lean substrate usable?
    python -m scmd.lean.cli pool-probe --sessions 8   # Pss per worker + speedup; sizes the pool
    python -m scmd.lean.cli extract-corpus -w 16      # all 8,169 files -> $data_root; S2's gate
    python -m scmd.lean.cli corpus-summary            # re-derive the four figures from the records
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from scmd.common.paths import load_host_config, validate
from scmd.lean.corpus import CORPUS_SUBDIR, DEFAULT_RECYCLE_AFTER_FILES
from scmd.lean.extract import DEFAULT_TARGET_POPULATION, TARGET_POPULATIONS
from scmd.lean.pool import Job, PoolConfig, ReplPool, probe_worker_pss, recommend_workers
from scmd.lean.repl import LeanPaths, ReplSession, available, lean_path, repl_revision, verify_pins


def _paths(args: argparse.Namespace) -> tuple[LeanPaths, object]:
    cfg = load_host_config(args.host or None)
    validate(cfg, require_lean=True, require_data=False)
    return LeanPaths.from_host(cfg), cfg


def _select_source(args: argparse.Namespace, cfg: Any, paths: LeanPaths) -> tuple[LeanPaths, tuple]:
    """`(paths, sources)` for `--source NAME`, or the host-wide pair when it is absent.

    ONE WORKSPACE AT A TIME IS NOT A PREFERENCE, IT IS `[S21]`'s STOP CLAUSE. Two mathlib revisions
    are ~5.8 GB of oleans EACH and share no page, so a pass that spanned two workspaces would hold
    both — the S15 OOM one module along. `LeanPaths.from_source` gives the named source's own
    workspace, its own `lake env printenv LEAN_PATH`, and its own pin for `verify_pins` to assert;
    the files are filtered to that source, and the merge happens on the extracted data.

    Selecting nothing keeps the historic behaviour exactly: `from_host` and every configured
    source, which for a one-source host is what every corpus pass has always done.
    """
    name = getattr(args, "source", "") or ""
    if not name:
        return paths, tuple(cfg.lean.sources)
    match = [s for s in cfg.lean.sources if s.name == name]
    if not match:
        raise SystemExit(
            f"--source {name!r} is not configured on host {cfg.name!r}. Configured: "
            f"{[s.name for s in cfg.lean.sources]}. A source is extracted from the [[lean.sources]] "
            "entry that pins it; there is no path from a name alone to a workspace.")
    return LeanPaths.from_source(cfg, match[0]), (match[0],)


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
    # Every configured source, not just the scalar. A second library whose module root is missing
    # enumerates to zero files, which reads as "that library contributed nothing" rather than as a
    # broken path — the corpus_v3 hazard's shape, one layer down from the ambient boundary.
    for s in cfg.lean.sources:
        chk(Path(s.module_root).is_dir(),
            f"source {s.name!r}: module root {s.module_root} exists "
            f"(pin {s.rev[:9] or '—'}, {s.toolchain or '—'}, prefixes {list(s.prefixes)})")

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


def cmd_gold_fixtures(args: argparse.Namespace) -> int:
    """Emit `tests/fixtures/gold_oracle.jsonl` — S3's `gold_oracle_min = 1.0` evidence."""
    from scmd.lean.ambient import NameUniverse
    from scmd.lean.fixtures import build_gold

    paths, cfg = _paths(args)
    # `--source` repoints BOTH halves and they must move together: `from_source` sets
    # `mathlib_root` to that source's `package_root`, so `Mathlib/...` and `ArkLib/...`
    # each resolve against the package that HOLDS them, and `library` to its lake
    # workspace so LEAN_PATH names its oleans. `A` is per-source too, hence the table.
    paths, _sources = _select_source(args, cfg, paths)
    assert paths.mathlib_root is not None
    names = _env_names_path(args, cfg, getattr(args, "source", "") or None)
    if not names.is_file():
        print(f"no name table at {names}. Run `env-names` first.", file=sys.stderr)
        return 2
    universe = NameUniverse.load(names)
    out = Path(args.out)
    if args.names_from:
        # The draw is an INPUT, not a product of the walk — see `build_gold_named`. Re-extracting
        # the committed set is the ONLY mode that keeps a regression fixture comparable to itself
        # across an extractor change, which is exactly when it is needed.
        from scmd.lean.fixtures import build_gold_named

        src = [json.loads(ln) for ln in Path(args.names_from).open(encoding="utf-8") if ln.strip()]
        by_file: dict[str, list[str]] = {}
        for r in src:
            by_file.setdefault(r["file"], []).append(r["full_name"])
        info = build_gold_named(lambda: ReplSession(paths), Path(paths.mathlib_root), universe,
                                out, names_by_file=by_file, population=args.population)
    else:
        info = build_gold(lambda: ReplSession(paths), Path(paths.mathlib_root), universe, out,
                          n_targets=args.n, seed=args.seed, max_files=args.max_files,
                          population=args.population)
    for k, v in info.items():
        print(f"  {k:16s} {v}")
    return 0 if info["n_targets"] >= args.n else 1


def cmd_canon_fixtures(args: argparse.Namespace) -> int:
    """Emit `tests/fixtures/canon_sample.jsonl` — the denominator `canon.yield` is a fraction of."""
    from scmd.lean.ambient import NameUniverse
    from scmd.lean.fixtures import build_canon_sample

    paths, cfg = _paths(args)
    assert paths.mathlib_root is not None
    names = _env_names_path(args, cfg)
    if not names.is_file():
        print(f"no name table at {names}. Run `env-names` first.", file=sys.stderr)
        return 2
    universe = NameUniverse.load(names)
    info = build_canon_sample(lambda: ReplSession(paths), Path(paths.mathlib_root), universe,
                              Path(args.out), n_targets=args.n, seed=args.seed,
                              max_files=args.max_files)
    for k, v in info.items():
        print(f"  {k:16s} {v}")
    return 0 if info["n_targets"] >= args.n // 2 else 1


def cmd_canon_corpus(args: argparse.Namespace) -> int:
    """§3.1 mitigation 1 over the whole corpus — the S3 deliverable deferred to S5.

    Targets come from a JOIN over S2's `records.jsonl` and S3's `deps.jsonl`, so this pass elaborates
    only what it has to: 10,846 canonicalisation attempts, not 8,169 files of re-extraction.
    """
    from scmd.lean.ambient import NameUniverse
    from scmd.lean.canon import canon_measurements
    from scmd.lean.corpus import (CANON_DIR, DEPS_DIR, EXTRACT_DIR, canon_targets,
                                  canonicalise_corpus, summarise_canon)

    paths, cfg = _paths(args)
    names = _env_names_path(args, cfg)
    if not names.is_file():
        print(f"no name table at {names}. Run `env-names` first.", file=sys.stderr)
        return 2
    universe = NameUniverse.load(names)

    corpus = Path(cfg.corpus_root)
    records = Path(args.records) if args.records else corpus / EXTRACT_DIR / "records.jsonl"
    deps = Path(args.deps) if args.deps else corpus / DEPS_DIR / "deps.jsonl"
    for p in (records, deps):
        if not p.is_file():
            print(f"missing input: {p}", file=sys.stderr)
            return 2
    out_dir = Path(args.out) if args.out else corpus / CANON_DIR

    print(f"records:  {records}\ndeps:     {deps}\nout:      {out_dir / 'canon.jsonl'}",
          file=sys.stderr)
    targets = canon_targets(records, deps)
    n = sum(len(v) for v in targets.values())
    print(f"targets:  {n} over {len(targets)} file(s)", file=sys.stderr)

    stats = canonicalise_corpus(paths, out_dir, universe, targets=targets, workers=args.workers,
                                limit=args.limit, resume=not args.no_resume,
                                progress_every=args.progress_every,
                                on_progress=lambda m: print(m, file=sys.stderr, flush=True))
    # Same reason as the deps pass: `make report-S3` re-runs this, and a resumed no-op must not
    # overwrite the record of the run that produced `canon.jsonl`. See `_preserve_run_block`.
    run_block = _preserve_run_block(out_dir / "RUN.json", stats, key=None)
    (out_dir / "RUN.json").write_text(json.dumps(run_block, indent=2, sort_keys=True) + "\n",
                                      encoding="utf-8")
    summary = summarise_canon(out_dir / "canon.jsonl")
    ms = canon_measurements(summary, _gate_thresholds("S3"),
                            n_bare=sum(1 for v in targets.values() for r in v if r["bare"]))
    (out_dir / "measurements.json").write_text(json.dumps(ms, indent=2, sort_keys=True) + "\n",
                                               encoding="utf-8")
    print("\n\u2500\u2500 canonicalisation \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500")
    for k, v in summary.as_dict().items():
        print(f"  {k:22s} {v}")
    print("\n\u2500\u2500 measurements \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500")
    for m in ms:
        print(f"  {m['verdict'].upper():4s} {m['key']:24s} {m['measured']!s:>10s} "
              f"{m['tol']} {m['target']}")
    print(f"\nwrote {out_dir / 'measurements.json'}")
    return 1 if any(m.get("verdict") == "fail" for m in ms) else 0


def cmd_s3_measure(args: argparse.Namespace) -> int:
    """`verify.gold_oracle`, plus the canonicalisation SAMPLE beside the corpus pass.

    Both walk a committed fixture against a live elaborator, so both live here rather than in the
    test suite: `make report` runs the suite, and a suite that took 20 minutes to decide a threshold
    would stop being run. The suite asserts the same oracle over the same fixture; this command is
    what produces the number the report carries.

    The canon rows are emitted as `canon.*_sample`, report-only. `canon.yield` itself is the CORPUS
    pass's — `canon-corpus`, the plan's S3 deliverable — because a 120-proof draw is enough to decide
    whether the rewrite survives the elaborator and is not what §3.1's mitigation 1 claims. Keeping
    both in the report is what makes the gap visible: the sample yielded 0.9333, the corpus 0.8649.
    """
    from scmd.lean.ambient import NameUniverse
    from scmd.lean.canon import canon_measurements
    from scmd.lean.corpus import (oracle_measurements, read_fixture, run_canon_sample,
                                  run_gold_oracle)

    paths, cfg = _paths(args)
    # See `cmd_gold_fixtures`. Verifying a non-mathlib gold row against mathlib's `A` is
    # the [S21] hazard exactly: sufficiency is checked against the ambient it was GIVEN,
    # so a row scored under the wrong `A` can read 1.0 and be unprovable from its `BASE`.
    paths, _sources = _select_source(args, cfg, paths)
    assert paths.mathlib_root is not None
    names = _env_names_path(args, cfg, getattr(args, "source", "") or None)
    if not names.is_file():
        print(f"no name table at {names}. Run `env-names` first.", file=sys.stderr)
        return 2
    universe = NameUniverse.load(names)
    root = Path(paths.mathlib_root)
    th = _gate_thresholds("S3")
    ms: list[dict[str, Any]] = []

    gold_path = Path(args.gold)
    print(f"gold oracle: {gold_path}", file=sys.stderr)
    res = run_gold_oracle(paths, read_fixture(gold_path), root, universe, rss_gb=args.rss_gb)
    ms += oracle_measurements(res, th)
    print(f"  {res['n'] - res['n_failed']}/{res['n']} verified in {res['wall_s']}s "
          f"({res['n_recycles']} recycles); verdicts {res['by_status']}")
    for f in res["failures"][:20]:
        print(f"    FAIL {f['full_name']} [{f['status']}] outside={f['outside_base']} "
              f"{str(f['errors'])[:160]}")

    canon_path = Path(args.canon)
    if canon_path.is_file():
        rows = read_fixture(canon_path)
        print(f"canonicalisation: {canon_path} ({len(rows)} proofs)", file=sys.stderr)
        stats, results = run_canon_sample(paths, rows, root, universe, rss_gb=args.rss_gb)
        ms += canon_measurements(stats, th, n_bare=sum(1 for r in rows if r.get("bare")),
                                 key_suffix="_sample", gated=False)
        print(f"  {stats.as_dict()}")
    else:
        print(f"no canonicalisation sample at {canon_path}; run `canon-fixtures` first. "
              f"the sample rows will be absent (the GATED canon.* rows come from `canon-corpus`).",
              file=sys.stderr)

    out = Path(args.out) if args.out else Path(cfg.data_root) / "lean" / "s3_measurements.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(ms, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("\n── measurements ────────────────────────────────────────────────────────────────")
    for m in ms:
        print(f"  {m['verdict'].upper():4s} {m['key']:24s} {m['measured']!s:>10s} "
              f"{m['tol']} {m['target']}")
    print(f"\nwrote {out}")
    if args.detail:
        Path(args.detail).write_text(json.dumps(res, indent=2, sort_keys=True) + "\n",
                                     encoding="utf-8")
        print(f"wrote {args.detail}")
    return 1 if any(m.get("verdict") == "fail" for m in ms) else 0


def cmd_merge_measurements(args: argparse.Namespace) -> int:
    """Concatenate measurement files into the one JSON `scoreboard.py emit --measurements` reads.

    S3's figures come from two commands on two hosts — the corpus deps pass and the fixture pass —
    and `emit` takes a single file. Merging here rather than in the Makefile keeps the provenance in
    one place; a later file wins on a duplicate key, and the override is printed.
    """
    merged: dict[str, dict[str, Any]] = {}
    for p in args.inputs:
        for m in json.loads(Path(p).read_text(encoding="utf-8")):
            if m["key"] in merged:
                print(f"  override {m['key']}: {merged[m['key']]['measured']} -> {m['measured']} "
                      f"(from {p})", file=sys.stderr)
            merged[m["key"]] = m
    rows = [merged[k] for k in sorted(merged)]
    Path(args.out).write_text(json.dumps(rows, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    n_fail = sum(1 for m in rows if m.get("verdict") == "fail")
    print(f"wrote {args.out}: {len(rows)} measurements, {n_fail} failing")
    return 0


def _corpus_dir(args: argparse.Namespace, cfg: Any) -> Path:
    """Where the corpus records live. Under `$data_root`, never under the repo.

    `corpus_root` comes from `config/hosts/<hostname>.toml`, so the same command writes to
    `/data/scmd/corpus/...` on node1 and to the laptop's secondary NVMe here — and neither path can
    be committed, because neither is inside the repo tree.
    """
    from scmd.lean.corpus import EXTRACT_DIR

    if args.out:
        return Path(args.out)
    return Path(cfg.corpus_root) / EXTRACT_DIR


def _print_enumeration_screen(enum: Any) -> None:
    """Say what the enumeration refused, before the pool spends an hour on what is left.

    Printed unconditionally, including the zero case: a filter whose output is only visible when it
    fired is a filter nobody checks was configured. The counts also reach `SUMMARY.json` through
    `RunStats.filters`; this is the operator's copy, at the moment it could still be corrected.
    """
    d = enum.as_dict()
    print(f"screen: cap {d['file_bytes_max']} B ({d['file_bytes_max_from']})  "
          f"linguist_generated {'on' if d['exclude_linguist_generated'] else 'OFF'}  "
          f"admitted {d['n_files_admitted']}  skipped {d['n_files_skipped']}", flush=True)
    for name, row in d["skipped_by_source"].items():
        print(f"        {name:<14} oversize {row.get('oversize', 0):>4}  "
              f"excluded_path {row.get('excluded_path', 0):>5}  "
              f"linguist_generated {row.get('linguist_generated', 0):>5} "
              f"({row.get('linguist_generated_bytes', 0)} B)  {row.get('bytes', 0):>12} B",
              flush=True)


def _redo_module_filter(args: argparse.Namespace, pairs: Sequence[tuple[Any, Path]],
                        paths: LeanPaths) -> list[tuple[Any, Path]] | None:
    """`--redo-modules`: narrow the enumeration to a named module set, or `None` if not requested.

    A NAMED MODULE THAT MATCHES NOTHING IS A HARD ERROR. The whole point of this flag is to repair
    records that were silently short, so a typo'd or screened-out name resolving to "extract fewer
    files, report success" would reproduce the failure it exists to undo — the same reasoning that
    makes a deselected tier a session error rather than a skip.
    """
    from scmd.lean.extract import module_name_of

    if not args.redo_modules:
        return None
    src = Path(args.redo_modules)
    want = {ln.strip() for ln in src.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.startswith("#")}
    if not want:
        raise SystemExit(f"--redo-modules {src} names no module.")
    named = {p: module_name_of(p, paths.mathlib_root, sources=(s,)) for s, p in pairs}
    sel = [(s, p) for s, p in pairs if named[p] in want]
    missing = sorted(want - {named[p] for _, p in sel})
    if missing:
        raise SystemExit(
            f"--redo-modules: {len(missing)} of {len(want)} module(s) matched no enumerated file: "
            + ", ".join(missing[:10]) + ("" if len(missing) <= 10 else f", +{len(missing) - 10}")
            + ". A module is enumerated only if its source is selected and it survives the size and "
              "subtree screens, so check --source and --file-bytes-max before assuming it is gone.")
    print(f"redo:   {len(sel)} file(s) for {len(want)} named module(s), resume DISABLED for them; "
          f"every other record in the artifact is left untouched", flush=True)
    return sel


def cmd_extract_corpus(args: argparse.Namespace) -> int:
    """The S2 gate measurement: every `Mathlib/**/*.lean` file through the REPL, once.

    Resumable by design — `records.jsonl` IS the checkpoint — so an interrupted run costs only the
    files that were in flight. Re-running with no arguments after a kill continues where it stopped.
    """
    from scmd.lean.corpus import enumerate_sources, extract_corpus, measurements, summarise

    paths, cfg = _paths(args)
    paths, sources = _select_source(args, cfg, paths)
    assert paths.mathlib_root is not None
    out_dir = _corpus_dir(args, cfg)
    out_dir.mkdir(parents=True, exist_ok=True)
    universe = None
    if args.fused_deps:
        # FUSED: deps.jsonl from the same reply as records.jsonl. The name table is the selected
        # source's, for the reason `cmd_resolve_deps` gives, and a missing one is a refusal — a
        # fused run that silently skipped deps would look complete and be half an artifact.
        from scmd.lean.ambient import NameUniverse
        if len(sources) != 1:
            print("--fused-deps needs exactly one --source: the name table `A` is per-source",
                  file=sys.stderr)
            return 2
        names = _env_names_path(args, cfg, sources[0].name)
        if not names.is_file():
            print(f"no name table at {names}. Run `env-names --source {sources[0].name}` first.",
                  file=sys.stderr)
            return 2
        universe = NameUniverse.load(names, premise_prefixes=cfg.lean.premise_prefixes)
        print(f"fused deps: names {names} · {universe.n_public} public · population "
              f"{args.population}", flush=True)
    records = out_dir / "records.jsonl"

    # Enumerated PER SOURCE and SCREENED. With the single synthesized mathlib source this yields
    # exactly what `corpus_files(paths.mathlib_root)` yielded — same order, same 8,169 paths, since
    # mathlib's largest file is 75,441 B against the 262,144 B pin and it excludes nothing — which
    # is what lets the change land without re-extracting anything.
    enum = enumerate_sources(sources, file_bytes_max=args.file_bytes_max)
    pairs = enum.pairs
    redo = _redo_module_filter(args, pairs, paths)
    if redo is not None:
        pairs = redo
    files = [p for _, p in pairs]
    for s in sources:
        n = sum(1 for src, _ in pairs if src.name == s.name)
        print(f"source: {s.name:<14} {n:>6} files under {s.module_root}  "
              f"pin {s.rev[:9] or '—'}  prefixes {list(s.prefixes)}", flush=True)
    _print_enumeration_screen(enum)
    print(f"corpus: {len(files)} files from {len(sources)} source(s)\n"
          f"out:    {records}\n"
          f"pool:   {args.workers} workers, warm=none, recycle every {args.recycle} files",
          flush=True)

    stats = extract_corpus(paths, out_dir, files=files, sources=sources,
                           workers=args.workers, limit=args.limit,
                           resume=not (args.no_resume or args.redo_modules),
                           keep_decls=not args.counts_only,
                           recycle_after_files=args.recycle,
                           heavy_slots=args.heavy_slots, heavy_bytes=args.heavy_bytes,
                           progress_every=args.progress_every,
                           file_bytes_max=args.file_bytes_max,
                           on_progress=lambda m: print(m, flush=True),
                           smallest_first=args.smallest_first,
                           deps_universe=universe, deps_population=args.population,
                           timeout_scale=args.timeout_scale,
                           tolerate_timeouts=args.tolerate_timeouts)
    print("\n" + json.dumps(stats.as_dict(), indent=2, sort_keys=True))

    summary = summarise(records)
    gate = _gate_thresholds("S2")
    ms = measurements(summary, gate)
    # `make report-S2` starts with `make corpus`, exactly as `report-S3` starts with `make deps`, so
    # the same no-op-resume hazard applies here and for the same reason. See `_preserve_run_block`.
    summary_path = out_dir / "SUMMARY.json"
    run_block = _preserve_run_block(summary_path, stats)
    prov = _preserve_provenance(summary_path, run_block,
                                {"host": cfg.name, "mathlib_rev": cfg.lean.mathlib_rev,
                                 "repl_commit": cfg.lean.repl_commit})
    (out_dir / "SUMMARY.json").write_text(
        json.dumps({"run": run_block, "summary": summary.as_dict(), "measurements": ms, **prov},
                   indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (out_dir / "measurements.json").write_text(
        json.dumps(ms, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    _print_summary(summary, ms)
    print(f"\nwrote {out_dir / 'SUMMARY.json'} and {out_dir / 'measurements.json'}")
    failed = [m for m in ms if m.get("verdict") == "fail"]
    if stats.n_failed:
        print(f"\n{stats.n_failed} file(s) produced no record — the run is INCOMPLETE. Re-run the "
              "same command to retry only those.")
    return 1 if (failed or stats.n_failed) else 0


def cmd_corpus_summary(args: argparse.Namespace) -> int:
    """Re-derive the four figures from `records.jsonl`. No Lean, no pool — a pure re-read.

    This is the command a reviewer runs: the measurement is a function of committed thresholds and a
    records file, so it never has to be taken on trust from a run that happened once.
    """
    from scmd.lean.corpus import measurements, summarise

    cfg = load_host_config(args.host or None)
    out_dir = _corpus_dir(args, cfg)
    records = out_dir / "records.jsonl"
    if not records.is_file():
        print(f"no records at {records}. Run `extract-corpus` first.", file=sys.stderr)
        return 2
    summary = summarise(records)
    ms = measurements(summary, _gate_thresholds("S2"))
    _print_summary(summary, ms)
    if args.write:
        (out_dir / "measurements.json").write_text(
            json.dumps(ms, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"\nwrote {out_dir / 'measurements.json'}")
    return 1 if any(m.get("verdict") == "fail" for m in ms) else 0


def _env_names_path(args: argparse.Namespace, cfg: Any, source: str | None = None) -> Path:
    """The name table. ONE PER SOURCE, because `A` is per-source and cannot be merged.

    `[S21]`'s stop clause calls this the row that cannot be caught later: `A` is defined
    operationally by asking the elaborator for every constant after `import Mathlib` and tagging it
    by module — 536,783 rows at our pin — and AT A DIFFERENT TOOLCHAIN IT IS A DIFFERENT SET, with
    names moving between `Init.*` (ambient, free) and `Mathlib.*` (premise, must occupy a slot). A
    row extracted at one pin and scored against another's `A` can be unprovable from its own `BASE`
    while `sufficiency_frac` still reads 1.0, because sufficiency is checked against the ambient it
    was given.

    `source=None` keeps the historic filename `env_names_v1.tsv`, so corpus_v2's table is exactly
    where it has always been and nothing re-dumps; a named source gets `env_names_v1.<name>.tsv`.
    """
    if getattr(args, "names", ""):
        return Path(args.names)
    stem = "env_names_v1" if source in (None, "mathlib") else f"env_names_v1.{source}"
    return Path(cfg.data_root) / "lean" / f"{stem}.tsv"


def _lib_modules(source: Any) -> list[str]:
    """EVERY module of a source — the root module when `<Sub>.lean` exists, PLUS every `.lean` file
    under `<Sub>/` (`Foo/Bar/Baz.lean` → `Foo.Bar.Baz`). Sorted, so the command is reproducible.

    A CANDIDATE LIST, NOT AN IMPORT LIST: `cmd_env_names` filters it through `unbuilt_modules`.

    WHY THE WHOLE TREE, AND WHY IT IS A CORRECTNESS ARGUMENT RATHER THAN A WIDENING
    ───────────────────────────────────────────────────────────────────────────────
    This used to return `[sub]` alone whenever `<Sub>.lean` existed, on lake's convention that the
    root file imports the whole library. Most root files do not: the dumped table then held only
    THAT ONE FILE's transitive closure. `scmd.lean.deps.resolve` answers `None` for a token absent
    from the `NameUniverse`, so a name missing from the table is a LOST dependency and not an
    ambient one — it disappears from `deps.jsonl` with nothing raised. Measured over the 46 tables
    the 2026-08-13/14 sweep had written: **12,985 of 55,431 declarations (23.4%) belong to modules
    absent from their own source's table**. `leanbridge`'s root file is literally
    `import LeanBridge.Example`, and its table carries 379,233 `Mathlib.*` rows and ZERO
    `LeanBridge.*` rows; `BET.lean` imports 3 modules and comments out 12.

    A source file can only cite names in its OWN import closure, or it would not compile. So the
    union of every module's closure is a provable SUPERSET of every name any file of this source can
    cite. That is also why dropping `import Mathlib` (see `cmd_env_names`) loses nothing: the
    mathlib names this source actually uses arrive through the source's own imports, carrying their
    real `Mathlib.*` module attribution, so `is_premise`/`is_ambient` classify them exactly as
    before.

    THE ROOT MODULE IS KEPT BESIDE THE TREE, NEVER INSTEAD OF IT. It is one module and it may import
    packages the tree does not contain. It is also not evidence that it was BUILT, independently of
    any partial build: hawkrobe/linglib's lakefile reads ``lean_lib Linglib where globs :=
    #[.submodules `Linglib]``, and `.submodules` builds the tree and never the root module — so
    after a clean `lake build Linglib` (6,648 jobs, exit 0, measured 2026-08-14) `Linglib.lean`
    exists at the package root and `.lake/build/lib/lean/Linglib.olean` does not, by design. That is
    the third reason the old root-only branch could not work for linglib: it returned `["Linglib"]`,
    the one module guaranteed absent.
    """
    root = Path(source.package_root)
    sub = source.subdir
    mods: set[str] = set()
    if (root / f"{sub}.lean").is_file():
        mods.add(sub)
    tree = root / sub
    if tree.is_dir():
        # `Foo/Bar/Baz.lean` is `Foo.Bar.Baz`. An intermediate DIRECTORY is not importable without
        # its own `Foo/Bar.lean` — and where that file exists `rglob` already yields it, so the set
        # of `.lean` files is exactly the set of nameable modules.
        mods.update(".".join(p.relative_to(root).with_suffix("").parts) for p in tree.rglob("*.lean"))
    return sorted(mods)


def unbuilt_modules(source: Any, mods: Sequence[str]) -> list[str]:
    """Which of `mods` have no compiled `.olean` in this source's workspace.

    A LIBRARY ITS OWN LAKEFILE LEAVES OUT OF `defaultTargets` IS NEVER BUILT BY `lake build`, and
    importing it is indistinguishable from success — see `ReplSession.import_mathlib`, which
    carries the mechanism. This is the cheap half of that guard and the one that names the repair:
    the probe there proves the environment is empty, this says WHICH module is missing and why.
    Measured 2026-08-14: 14 of the 79 configured sources were in this state, every one of them a
    test driver, tutorial, alpha split or deliberately-isolated target.

    Filesystem only — no Lean, no session — so it can run before a 10-minute import is paid for.
    """
    lib = Path(source.package_root) / ".lake" / "build" / "lib" / "lean"
    return [m for m in mods if not (lib / (m.replace(".", "/") + ".olean")).is_file()]


def own_modules_in_table(source: Any, universe: Any) -> set[str]:
    """Which modules of `source`'s own tree actually appear in the table it just wrote.

    THE PROBE THAT WAS SUPPOSED TO CATCH AN EMPTY ENVIRONMENT CANNOT SEE THIS ONE, which is why the
    check lives here and reads the artifact rather than the session. `ReplSession.import_mathlib`
    asks `#check Nat` — a sentinel chosen when the header was `import Mathlib` plus the source, so
    an unresolved import took `Nat` down with it. `import Lean` is now prepended UNCONDITIONALLY
    (the dump snippet's own `CoreM` dependency), and `Nat` is in `import Lean`'s closure, so the
    probe now answers "core is here" for an environment in which none of the source resolved.

    Measured 2026-08-15 on node1, both re-run AFTER the `import Lean` fix: `leanbridge` returned
    `rc 0` in 18.49 s with a table of exactly 153,759 rows — `Lean` 67,188 + `Init` 47,433 + `Std`
    39,138, which is `import Lean`'s closure and nothing else — carrying ZERO `LeanBridge.*` rows
    and ZERO `Mathlib.*` rows, against 2,205 `.lean` files in its tree. `flttest` returned 539,943
    rows including `Mathlib` and `FLT` and ZERO `FLTTest.*`. The sweep recorded both as `done`.

    Private declarations count: a source whose only own rows are private still LOADED, and the
    question here is whether the environment contains the source at all, not whether it is useful.

    Filesystem-free and session-free — one pass over a dict the caller has already built.
    """
    sub = source.subdir
    prefix = sub + "."
    seen: set[str] = set()
    for mapping in (universe.modules, universe.private_modules):
        for module in mapping.values():
            if module == sub or module.startswith(prefix):
                seen.add(module)
    return seen


def cmd_env_names(args: argparse.Namespace) -> int:
    """Dump every constant `import Mathlib` reaches, with its defining module. S3's name table.

    One `import Mathlib` and one `#eval`, not a corpus pass: measured 536,783 rows in 6.7 s. This is
    what turns "resolved against the environment" (§7 step 3) into something a pure function can do.

    THAT 6.7 s IS THE DUMP, NOT THE STEP, and reading it as the step's cost underprices this command
    by ~30x. `t0` is set AFTER `import_mathlib` returns (below), so the figure excludes the header —
    which for `--source` is `import Lean` plus one line per built module of the source, and is where
    essentially all the time goes. Measured over the 79 `env-names` steps of the 2026-08-14/16 v3d
    sweep [m] node1: **median 208.5 s, max 744.9 s (`compfiles`), mathlib 630.5 s**, 298.2 minutes
    for the fleet. Budget a source-sweep accordingly; the per-phase ceiling in
    `tools/corpus/sweep_sources.py` is 1,800 s, which is ~2.4x the worst observed.
    """
    from scmd.common.paths import MODULE_DROPS_PATH, read_lake_manifest, source_module_drops
    from scmd.lean.ambient import NameUniverse, dump_env_names

    paths, cfg = _paths(args)
    paths, sources = _select_source(args, cfg, paths)
    src = sources[0] if getattr(args, "source", "") else None
    out = _env_names_path(args, cfg, src.name if src else None)

    extra = ""
    if src is not None:
        # THE TABLE IS THE SOURCE'S OWN `A`, so it is dumped from the source's own environment. A
        # constant's classification is a function of the module that DEFINES it, and a source's
        # modules exist in no other workspace — extracting its files against mathlib's table would
        # make every one of its own declarations invisible to resolution, which is unfalsifiable
        # later because sufficiency is checked against the ambient it was given (`[S21]`'s clause).
        mods = _lib_modules(src)
        if not mods:
            print(f"--source {src.name}: no importable module found under {src.module_root}",
                  file=sys.stderr)
            return 2
        # A PARTIAL BUILD IS IMPORTED, NOT REFUSED — but it is never silent. `unbuilt_modules`
        # refuses if ANY named module lacks an olean, which was right when `mods` was one root file
        # and is wrong for a full leaf list: `game` has 226 of 415 unbuilt, `leancert` 100 of 270,
        # and refusing those loses the 189 and the 170 that ARE built. The filter happens here, at
        # the call site, so the guard keeps its own tested contract.
        lib_dir = Path(src.package_root) / ".lake" / "build" / "lib" / "lean"
        unbuilt = set(unbuilt_modules(src, mods))
        usable = [m for m in mods if m not in unbuilt]
        if not usable:
            print(f"--source {src.name}: NONE of the {len(mods)} module(s) have an .olean under "
                  f"{lib_dir}. Importing them would SUCCEED against an empty environment rather "
                  f"than fail, so this refuses instead. Build the library in its workspace "
                  f"(`lake build {src.subdir}`) — a lakefile that leaves a lib out of "
                  f"defaultTargets never builds it.", file=sys.stderr)
            return 2
        if unbuilt:
            # Two different facts, reported as two, because only one of them is damage. A missing
            # ROOT olean is the normal state of a ``globs := #[.submodules `Foo]`` library (linglib,
            # measured 2026-08-14: 6,648 jobs, exit 0, no `Linglib.olean` and none intended), so
            # wording it as a partial build would make a fully-built source read as broken in the
            # sweep record. Missing TREE modules are a real partial build and say so.
            bits = []
            if src.subdir in unbuilt:
                bits.append(f"the root module {src.subdir} is not built — NORMAL for a lakefile "
                            f"whose lib is a `globs := #[.submodules `{src.subdir}]` glob, which "
                            f"builds the tree and never the root")
            tree_unbuilt = sorted(unbuilt - {src.subdir})
            if tree_unbuilt:
                bits.append(f"{len(tree_unbuilt)} tree module(s) unbuilt — a PARTIAL BUILD "
                            f"(first: {', '.join(tree_unbuilt[:5])})")
            print(f"--source {src.name}: skipping {len(unbuilt)} of {len(mods)} module(s) with no "
                  f".olean under {lib_dir}: " + "; ".join(bits) + ".", file=sys.stderr)
        # A MODULE LEAN REFUSES TAKES THE WHOLE HEADER DOWN, so the committed drop list is applied
        # here — after the unbuilt filter, because a module can be both and the two facts are
        # different. Without this, one colliding module costs a source ALL of its names: linglib had
        # 20,431 parsed pairs and no table at all from 2026-08-14 because ONE of its 2,948 modules
        # re-declares `Coalgebra.Repr.mul`, which mathlib also declares. The list is config rather
        # than a runtime bisect for a memory reason `scmd.common.paths.source_module_drops` states
        # in full: the REPL retains every environment an import creates, so bisecting in-session
        # holds one mathlib-sized environment per attempt.
        drops = source_module_drops().get(src.name, ())
        if drops:
            # AN UNCLAIMED ENTRY IS AN ERROR, not a no-op — the `exclude_paths` rule. A drop naming
            # a module this source does not have is a list that has drifted off its source, and
            # silently ignoring it would let the file keep dropping something that moved or was
            # renamed while reading as though it still applied.
            unknown = sorted(set(drops) - set(mods))
            if unknown:
                print(f"--source {src.name}: {MODULE_DROPS_PATH} drops {len(unknown)} module(s) "
                      f"this source does not have: {unknown[:5]}. Re-derive the drop set against "
                      f"the current tree.", file=sys.stderr)
                return 2
            before = len(usable)
            usable = [m for m in usable if m not in set(drops)]
            print(f"--source {src.name}: dropping {before - len(usable)} module(s) from the import "
                  f"header per {MODULE_DROPS_PATH} (declaration collisions; their declarations are "
                  f"still extracted, only names no kept module declares leave the table): "
                  f"{sorted(set(drops))[:3]}{' …' if len(drops) > 3 else ''}", file=sys.stderr)
            if not usable:
                print(f"--source {src.name}: the drop list removed every module.", file=sys.stderr)
                return 2
        # `import Lean` IS THE DUMP SNIPPET'S OWN DEPENDENCY, not the source's, and it is required
        # because `import Mathlib` is gone: `DumpEnvNames.lean` is `#eval show CoreM Unit from do`,
        # and `CoreM` lives in the toolchain's `Lean` library. Mathlib imported it transitively, so
        # dropping Mathlib took `CoreM` with it — 9 of 79 sources (coinductive, existentialrules,
        # ffi, foam, heaplang, itree, leanbridge, possiblyinfinitetrees, ssg) died at
        # `DumpEnvNames.lean:59:11` with `Unknown identifier 'CoreM'`, every one of them a library
        # that does not itself import `Lean`. It is a TOOLCHAIN module, present in every workspace
        # by construction and at the same version as the REPL, so it cannot collide the way
        # `Mathlib` did: the collisions measured there were sources re-declaring mathlib lemmas,
        # and a source that re-declared a `Lean.*` core constant could not have compiled.
        # Verified on `foam`: `import Lean` + `import Foam` elaborates the snippet, 203,955
        # constants. Its own names land in the table under module `Lean.*`, outside every
        # configured `premise_prefixes`, so they are ambient — the classification `A` already gave
        # them via Mathlib.
        extra = "\n".join(["import Lean"] + [f"import {m}" for m in usable])
        print(f"source {src.name}: importing {len(usable)} of {len(mods)} module(s) + `Lean`, "
              f"WITHOUT `import Mathlib` (first: {usable[0]})", file=sys.stderr)

    with ReplSession(paths) as s:
        # `import Mathlib` IS DROPPED WHENEVER A SOURCE IS SELECTED, and is kept for the plain
        # mathlib table (no `--source`, `extra == ""`). It is not a free widening of the
        # environment, it is wrong twice over, measured 2026-08-14 over the 79 configured sources:
        #   * 11 sources have no mathlib in their workspace AT ALL (they do not depend on it) —
        #     `error: unknown module prefix 'Mathlib'` (regex, lean4lean, manual, itree,
        #     existentialrules, foam, lentil, coinductive, heaplang, possiblyinfinitetrees,
        #     tutorial);
        #   * 6 that DO have mathlib COLLIDE with it — `import PFR` after `import Mathlib` gives
        #     `import PFR.Mathlib.Probability.IdentDistrib failed, environment already contains
        #     'ProbabilityTheory.IdentDistrib.prodMk' from Mathlib.Probability.IdentDistribIndep`,
        #     a backported declaration (also brownianmotion, primenumbertheoremand,
        #     certifyingdatalog, palamedes, infinitycosmos). The source's own `lake build` never
        #     hits this because it imports mathlib MODULES, not `Mathlib`.
        # Both then land in Lean's empty-environment fallback, which `import_mathlib`'s probe
        # catches. Nothing is lost by dropping it: a source file can only cite names in its own
        # import closure, so importing every one of its modules yields a SUPERSET of what any of
        # its files can name — and the mathlib names it really uses arrive through those imports
        # with their true `Mathlib.*` module tag, so the premise/ambient split is unchanged.
        r = s.import_mathlib(extra=extra, with_mathlib=src is None)
        if not r.ok or r.env is None:
            print(f"import failed: {r.error or r.errors[:1]}", file=sys.stderr)
            return 2
        t0 = time.perf_counter()
        path, n = dump_env_names(s, r.env, out)
    print(f"{n} rows -> {path} ({path.stat().st_size / 1e6:.1f} MB, "
          f"{time.perf_counter() - t0:.1f}s)")
    u = NameUniverse.load(path)
    for k, v in u.as_dict().items():
        print(f"  {k:16s} {v}")
    if src is not None:
        # A TABLE THAT CONTAINS NONE OF ITS OWN SOURCE IS THE ONE FAILURE NOTHING DOWNSTREAM CAN
        # SEE, so it is refused here, at the only phase where the cause is unambiguous. Downstream
        # it is invisible by construction: `resolve()` answers `None` for a token the table does not
        # carry (`scmd/lean/deps.py:753`), so the dependency becomes `unresolved` rather than an
        # error; `scmd/data/build.py:334` emits the row anyway with `deps = ()`; and
        # `sufficiency_violations` compares the shard against that SAME truncated `deps.jsonl`, so
        # `shard.sufficiency_frac` reads 1.0 over rows whose gold premises have no slot. The shard
        # gate is a lagging indicator that cannot tell this apart from "every block over `K_MAX`".
        #
        # The bar is ZERO, not a coverage fraction, and that is deliberate. A module declaring
        # nothing (an `import`-only re-export) contributes no rows, so "the table covers every built
        # module" is false for 69 of the 77 swept sources and would be a bar no healthy source can
        # meet. Coverage is REPORTED below and gated nowhere: choosing a fraction after seeing the
        # distribution is the move WR-20 refuses, and the distribution is already measured (median
        # 0.972 over 77, [m] node1 2026-08-15).
        own = own_modules_in_table(src, u)
        coverage = len(own) / len(mods) if mods else 0.0
        print(f"  {'own_modules':16s} {len(own)} of {len(mods)} in tree, {len(usable)} built "
              f"({coverage:.3f} of tree present in table) — report-only")
        if not own:
            print(f"--source {src.name}: the table has {n} rows and NONE of them come from this "
                  f"source ({len(mods)} module(s) in its tree, {len(usable)} with an .olean, "
                  f"imported without error). The import reported success against an environment "
                  f"that does not contain the source: `import Lean` resolved, so the `#check Nat` "
                  f"probe passed, and the source's own modules did not. This table would resolve "
                  f"NONE of this source's own citations — every one becomes a dropped dependency "
                  f"rather than an error, and `sufficiency_frac` would still read 1.0. Build the "
                  f"library in its workspace (`lake build {src.subdir}`) and re-run, or exclude "
                  f"the source on the record.", file=sys.stderr)
            # THE REFUSED TABLE IS MOVED ASIDE, NOT LEFT WHERE THE NEXT PHASE READS IT.
            # `cmd_resolve_deps` loads `env_names_v1.<source>.tsv` by path and has no way to know
            # this one was refused — a non-zero exit here would stop the sweep step and leave the
            # artifact behind for any later run to consume, which is GAP-M1-008's "v3c tables are
            # DISCARDED rather than reused" one phase earlier. Kept rather than deleted, under a
            # suffix nothing globs, because it is the evidence for the refusal.
            rejected = path.with_suffix(path.suffix + ".rejected")
            path.replace(rejected)
            print(f"--source {src.name}: table moved to {rejected} so no later phase reads it.",
                  file=sys.stderr)
            return 2
    return 0


def cmd_hypo_bank(args: argparse.Namespace) -> int:
    """Render every cited premise as a BINDER TYPE, verified by elaborating it. GAP-M2-006's gate.

    The pass hypothesis-style verification cannot proceed without: §7b writes an instance as
    `theorem τ (p₁ : β₁) … : target := π`, so every slot's text has to be a type the verifier's own
    scope accepts. `scmd.lean.hypo` walks a ladder of pretty-printer option sets and keeps the first
    rendering that elaborates on its own.
    """
    from scmd.lean.corpus import ARTIFACT_DIRS, cited_premise_counts
    from scmd.lean.hypo import build_bank, summarise_bank

    paths, cfg = _paths(args)
    corpus = Path(cfg.corpus_root)
    deps = Path(args.deps) if args.deps else corpus / ARTIFACT_DIRS["deps"] / "deps.jsonl"
    if not deps.is_file():
        print(f"no deps at {deps}. Run `resolve-deps` first.", file=sys.stderr)
        return 2
    out = Path(args.out) if args.out else corpus / ARTIFACT_DIRS["hypo"]
    cited = cited_premise_counts(deps)
    names = sorted(cited)
    if args.sample:
        rng = random.Random(args.seed)
        names = sorted(rng.sample(names, min(args.sample, len(names))))
    print(f"premise universe: {len(cited)} cited, rendering {len(names)}\nout: {out}", flush=True)
    stats = build_bank(paths, out, names, workers=args.workers, chunk=args.chunk,
                       limit=args.limit, resume=not args.no_resume, compact=not args.no_compact,
                       progress_every=args.progress_every,
                       on_progress=lambda m: print(m, flush=True))
    print(f"\n{stats.n_records} chunk(s) written, {stats.n_failed} failed, "
          f"{stats.wall_s / 60:.1f} min")
    st = summarise_bank(out / "hypo.jsonl")
    for k, v in st.as_dict().items():
        print(f"  {k:18s} {v}")
    return 0 if stats.n_failed == 0 else 1


def cmd_hypo_fixtures(args: argparse.Namespace) -> int:
    """Emit `tests/fixtures/hypo_sample.jsonl` — the `cpu` tier's committed hypothesis renderings.

    Drawn from the real cited universe and rendered by the real ladder, so the fixture is a sample
    of the artifact rather than a hand-written imitation of it. Small enough to read: the point is
    that a reviewer can see what a `BASE` slot will actually say.
    """
    from scmd.lean.corpus import ARTIFACT_DIRS, cited_premise_counts
    from scmd.lean.hypo import render_chunk

    paths, cfg = _paths(args)
    deps = Path(args.deps) if args.deps else \
        Path(cfg.corpus_root) / ARTIFACT_DIRS["deps"] / "deps.jsonl"
    if not deps.is_file():
        print(f"no deps at {deps}. Run `resolve-deps` first.", file=sys.stderr)
        return 2
    cited = cited_premise_counts(deps)
    names = sorted(cited)
    rng = random.Random(args.seed)
    sample = sorted(rng.sample(names, min(args.n, len(names))))
    with ReplSession(paths) as s:
        rec = render_chunk(s, sample)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as fh:
        for row in sorted(rec["rows"], key=lambda r: r["name"]):
            row["cited"] = cited.get(row["name"], 0)
            fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    print(f"{len(rec['rows'])}/{len(sample)} rendered -> {out}")
    for row in rec["rows"][:3]:
        print(f"  [{row['rung']}] {row['name']} : {row['hyp_type'][:110]}")
    if rec["failed"]:
        print(f"  {len(rec['failed'])} not rendered: "
              f"{[f['name'] for f in rec['failed']][:5]}")
    return 0


def cmd_hypo_summary(args: argparse.Namespace) -> int:
    """Re-derive the hypothesis pass's figures from `hypo.jsonl`. No Lean toolchain."""
    from scmd.lean.corpus import ARTIFACT_DIRS
    from scmd.lean.hypo import summarise_bank

    cfg = load_host_config(args.host or None)
    out = Path(args.out) if args.out else Path(cfg.corpus_root) / ARTIFACT_DIRS["hypo"]
    path = out / "hypo.jsonl"
    if not path.is_file():
        print(f"no bank at {path}. Run `hypo-bank` first.", file=sys.stderr)
        return 2
    st = summarise_bank(path)
    for k, v in st.as_dict().items():
        print(f"  {k:18s} {v}")
    return 0


def cmd_hypo_joint(args: argparse.Namespace) -> int:
    """Do K premises from K DIFFERENT files elaborate in ONE scope? The check S7 never had to make.

    A premise that is well-formed alone need not be well-formed beside K-1 others, and every earlier
    Lean pass in this project worked inside a single file's context. The collision this looks for is
    universe variables: mathlib's printer names them `u_1, u_2, …` per declaration, so two slots can
    both say `Type u_1` while meaning different universes. `hypo.joint_scope` renumbers per slot; the
    point of running it is that renumbering is a claim about Lean, not a fact about strings.
    """
    from scmd.lean.corpus import ARTIFACT_DIRS
    from scmd.lean.hypo import HYP_BASE_OPTIONS, joint_scope, load_bank, universe_vars

    paths, cfg = _paths(args)
    out = Path(args.out) if args.out else Path(cfg.corpus_root) / ARTIFACT_DIRS["hypo"]
    bank = load_bank(out / "hypo.jsonl")
    if not bank:
        print(f"no bank at {out / 'hypo.jsonl'}. Run `hypo-bank` first.", file=sys.stderr)
        return 2
    names = sorted(bank)
    rng = random.Random(args.seed)
    ok = shared = 0
    errs: dict[str, int] = {}
    with ReplSession(paths) as s:
        r = s.import_mathlib()
        env = (s.run(HYP_BASE_OPTIONS, env=r.env).env or r.env)
        for _ in range(args.groups):
            picked = rng.sample(names, min(args.k, len(names)))
            types = [bank[n].hyp_type for n in picked]
            per_slot = [universe_vars(t) for t in types]
            shared += len({u for us in per_slot for u in us}) < sum(len(us) for us in per_slot)
            rr = s.run(joint_scope(types), env=env, timeout_s=600)
            if rr.ok and not rr.errors:
                ok += 1
            else:
                d = " ".join(str((rr.errors or [{}])[0].get(
                    "data", rr.error or "?")).split())[:90]
                errs[d] = errs.get(d, 0) + 1
    print(f"  joint scope, K={args.k}: {ok}/{args.groups} = {ok / max(1, args.groups):.4f}")
    print(f"  groups whose slots shared a universe NAME before renumbering: {shared}")
    for e, c in sorted(errs.items(), key=lambda kv: -kv[1])[:6]:
        print(f"      {c:4d}x {e}")
    if args.write:
        Path(args.write).parent.mkdir(parents=True, exist_ok=True)
        Path(args.write).write_text(json.dumps(
            {"k": args.k, "groups": args.groups, "joint_ok": ok,
             "joint_frac": round(ok / max(1, args.groups), 6), "name_collisions": shared,
             "errors": dict(sorted(errs.items(), key=lambda kv: -kv[1])[:20])},
            indent=2), encoding="utf-8")
    return 0


def cmd_probes(args: argparse.Namespace) -> int:
    """Run `references/lean/`'s probe registry and record the replies.

    The whole sweep is one session and a few dozen commands — 6.5 s measured on hyperlolipop,
    `import Mathlib` included — so this is cheap enough that the tier runs it live rather than
    trusting the fixture alone. Writing is opt-in (`--write`) because the recorded file IS the
    claim: overwriting it on every invocation would turn a regression into a silent update, which
    is the one failure mode the fixture exists to prevent.
    """
    from scmd.lean.probes import PROBES, dumps, fixture, run_probes

    paths, _cfg = _paths(args)
    out = Path(args.out)
    probes = [p for p in PROBES if not args.only or p.id in set(args.only)]
    if args.only and len(probes) != len(set(args.only)):
        missing = set(args.only) - {p.id for p in probes}
        print(f"no such probe: {sorted(missing)}", file=sys.stderr)
        return 2

    t0 = time.perf_counter()
    with ReplSession(paths) as s:
        obs = run_probes(s, probes,
                         on_progress=lambda pid, o: print(f"  {pid:52s} {o}", file=sys.stderr))
    text = dumps(fixture(obs, probes=probes))
    print(f"{len(probes)} probes in {time.perf_counter() - t0:.1f}s", file=sys.stderr)

    failed = sorted(k for k, v in obs.items() if "error" in v and "outcome" not in v)
    if failed:
        print(f"probes whose HEADER or transport failed: {failed}", file=sys.stderr)
        return 2

    if not args.write:
        sys.stdout.write(text)
        return 0
    if out.exists() and out.read_text(encoding="utf-8") == text and not args.force:
        print(f"unchanged: {out}")
        return 0
    if out.exists() and not args.force:
        print(f"WOULD CHANGE {out} — re-run with --force if the toolchain or a probe moved.\n"
              f"A diff here is a fact about Lean changing, not a file needing an update.",
              file=sys.stderr)
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"wrote {out} ({len(text)} bytes)")
    return 0


def _preserve_run_block(path: Path, stats: Any, *, key: str | None = "run") -> dict[str, Any]:
    """Keep the ORIGINAL run's stats when a resumed pass had nothing left to do.

    `make report-S2` starts with `make corpus` and `make report-S3` with `make deps`, and every
    corpus pass is resumable by design — so on a complete corpus the second invocation attempts zero
    files and returns a `RunStats` of all zeroes. Writing that over `SUMMARY.json` / `RUN.json` would
    replace the record of the pass that actually happened (its wall time, crashes, timeouts,
    retries) with the record of the no-op that checked it was already done, and the loss would be
    invisible: `summarise`, `summarise_deps` and `summarise_canon` all re-read the JSONL, so every
    measurement would be identical and only the provenance would have gone.

    Regenerating a report must not be able to destroy the evidence for it.

    `key` is where the run block sits in the file — `"run"` in `SUMMARY.json`, the whole document in
    `RUN.json`.
    """
    fresh = stats.as_dict()
    if stats.n_attempted or not path.is_file():
        return fresh
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return fresh
    prior = doc.get(key) if key else doc
    if not isinstance(prior, dict) or not prior:
        return fresh
    print(f"resume found {stats.n_skipped_resume} unit(s) already recorded and attempted none; "
          f"keeping the original run block in {path.name}", file=sys.stderr)
    return {**prior, "reverified_no_op": fresh}


def _preserve_provenance(summary_path: Path, run_block: dict[str, Any],
                         fresh: dict[str, Any]) -> dict[str, Any]:
    """`host`/`mathlib_rev`/`repl_commit` describe the RUN, so they travel with the preserved one.

    Caught on real data. `deps_v3` was produced on node1 and its `deps.jsonl` copied to the laptop;
    running `make deps` there resumed to a no-op, `_preserve_run_block` correctly kept node1's
    8,169-file / 5,954.7 s run block — and the surrounding fields were still rewritten from the
    CURRENT host, so the file claimed a node1 run under `host: hyperlolipop`. Mixed provenance is
    worse than either half: preserving the run block and not its host produces a record that looks
    complete and is wrong, where an overwritten one at least looks overwritten.

    The re-verifying host is recorded rather than dropped — it is real information (that machine
    re-derived the same measurements from the same artifact), just not the run's.
    """
    if "reverified_no_op" not in run_block or not summary_path.is_file():
        return fresh
    try:
        prior = json.loads(summary_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return fresh
    kept = {k: prior[k] for k in ("host", "mathlib_rev", "repl_commit", "env_names") if k in prior}
    if not kept:
        return fresh
    if kept.get("host") != fresh.get("host"):
        print(f"keeping provenance of the original run (host {kept.get('host')}); "
              f"{fresh.get('host')} re-derived the measurements from the artifact", file=sys.stderr)
    return {**kept, "reverified_on": fresh.get("host")}


def cmd_corpus_path(args: argparse.Namespace) -> int:
    """Print where a corpus pass writes, resolved through `corpus.ARTIFACT_DIRS`.

    It exists so the `Makefile` does not have to spell a versioned directory name. `report-S3` used
    to interpolate `'deps_v2'` as a literal, which meant the recipe that regenerates the S3 report
    read a different artifact from the one the committed report was made from — the working rule
    *"reports are generated, never written"* pointing at the wrong file (WR-21).
    """
    from scmd.lean.corpus import ARTIFACT_DIRS

    cfg = load_host_config(args.host or None)
    if args.key not in ARTIFACT_DIRS:
        print(f"unknown artifact {args.key!r}; known: {', '.join(sorted(ARTIFACT_DIRS))}",
              file=sys.stderr)
        return 2
    p = Path(cfg.corpus_root) / ARTIFACT_DIRS[args.key]
    print(p / args.file if args.file else p)
    return 0


def cmd_resolve_deps(args: argparse.Namespace) -> int:
    """S3's gate measurement: source-level dependencies for every proof in the corpus."""
    from scmd.lean.ambient import NameUniverse
    from scmd.lean.corpus import (DEPS_DIR, deps_measurements, enumerate_sources, resolve_deps_corpus,
                                  summarise_deps)

    paths, cfg = _paths(args)
    paths, sources = _select_source(args, cfg, paths)
    assert paths.mathlib_root is not None
    # The name table is the SELECTED source's, for the reason `_env_names_path` gives: `A` is
    # per-source and cannot be merged. A source resolved against another's table would have its own
    # declarations invisible to resolution while `sufficiency_frac` still read 1.0.
    names = _env_names_path(args, cfg, sources[0].name if getattr(args, "source", "") else None)
    if not names.is_file():
        print(f"no name table at {names}. Run `env-names"
              f"{' --source ' + args.source if getattr(args, 'source', '') else ''}` first.",
              file=sys.stderr)
        return 2
    out_dir = Path(args.out) if args.out else Path(cfg.corpus_root) / DEPS_DIR
    # A WIDENED POPULATION MAY NOT LAND ON THE DEFAULT ARTIFACT, and this is a refusal rather than a
    # warning. `deps_v3` is what S3's committed report re-derives from and what corpus_v2's
    # `deps_sha` folds into `corpus_id`; appending elaborator-population rows to it in place would
    # void both, silently, in a pass whose resume logic would then skip every already-done module
    # and produce a half-widened artifact. GAP-RUNS-009's repair writes `deps_v4`.
    if args.population != DEFAULT_TARGET_POPULATION and out_dir == Path(cfg.corpus_root) / DEPS_DIR:
        print(f"--population {args.population} writes a DIFFERENT artifact and must not overwrite "
              f"{out_dir}. Pass --out (e.g. {Path(cfg.corpus_root) / 'deps_v4'}).", file=sys.stderr)
        return 2
    out_dir.mkdir(parents=True, exist_ok=True)
    records = out_dir / "deps.jsonl"

    # The premise boundary is the UNION over sources — `cfg.lean.premise_prefixes`, NOT the
    # selected source's alone, and that asymmetry is the point. `--source` narrows which FILES are
    # resolved (one workspace at a time, `[S21]`'s clause); it must not narrow the BOUNDARY, or a
    # source's citation of another admitted library would resolve as ambient and never occupy a
    # slot — the silent failure this phase exists to remove.
    universe = NameUniverse.load(names, premise_prefixes=cfg.lean.premise_prefixes)
    # THE SAME SCREEN AS THE EXTRACTION, and it has to be: a file the extraction never elaborated
    # has no declarations to resolve deps for, so resolving it here would spend REPL-hours producing
    # rows that join to nothing. `enumerate_sources` is the one definition of the population.
    enum = enumerate_sources(sources)
    _print_enumeration_screen(enum)
    files = [p for _, p in enum.pairs]
    if args.sample:
        # A SEEDED DRAW, because `--limit` is not one. `--limit N` slices `corpus_files()` in its
        # own order, which is alphabetical — so it is a `Mathlib/Algebra/…` prefix, and any figure
        # extrapolated from it is a figure about the front of the alphabet. This exists so a
        # 200-file probe can predict what a full pass will measure before 99 minutes are spent on
        # it; a probe that cannot be extrapolated from is not worth the four minutes either.
        import random

        files = sorted(random.Random(args.sample_seed).sample(files, min(args.sample, len(files))))
        print(f"sample:   {len(files)} files, seed {args.sample_seed}", flush=True)
    print(f"corpus:   {len(files)} files\nnames:    {names} ({universe.n_public} public, "
          f"{universe.n_premises} Mathlib-defined)\nout:      {records}\n"
          f"pool:     {args.workers} workers, recycle every {args.recycle} files", flush=True)

    stats = resolve_deps_corpus(paths, out_dir, universe, files=files, sources=sources, workers=args.workers,
                                limit=args.limit, resume=not args.no_resume,
                                population=args.population,
                                recycle_after_files=args.recycle,
                                heavy_slots=args.heavy_slots, heavy_bytes=args.heavy_bytes,
                                progress_every=args.progress_every,
                                on_progress=lambda m: print(m, flush=True))
    print("\n" + json.dumps(stats.as_dict(), indent=2, sort_keys=True))
    summary = summarise_deps(records)
    ms = deps_measurements(summary, _gate_thresholds("S3"))
    summary_path = out_dir / "SUMMARY.json"
    run_block = _preserve_run_block(summary_path, stats)
    prov = {"host": cfg.name, "mathlib_rev": cfg.lean.mathlib_rev,
            "repl_commit": cfg.lean.repl_commit, "env_names": str(names)}
    prov = _preserve_provenance(summary_path, run_block, prov)
    (out_dir / "SUMMARY.json").write_text(
        json.dumps({"run": run_block, "summary": summary.as_dict(), "measurements": ms, **prov},
                   indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (out_dir / "measurements.json").write_text(
        json.dumps(ms, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    _print_deps_summary(summary, ms)
    print(f"\nwrote {out_dir / 'SUMMARY.json'} and {out_dir / 'measurements.json'}")
    failed = [m for m in ms if m.get("verdict") == "fail"]
    if stats.n_failed:
        print(f"\n{stats.n_failed} file(s) produced no record — the run is INCOMPLETE.")
    return 1 if (failed or stats.n_failed) else 0


def cmd_deps_summary(args: argparse.Namespace) -> int:
    """Re-derive S3's dependency figures from `deps.jsonl`. Pure re-read, no Lean.

    This is the command `CLAUDE.md` names as S3's toolchain-free re-derivation, so its default is the
    one thing about it that has to be right: it reads `DEPS_DIR`, and `DEPS_DIR` is what the report
    was generated from. It defaulted to the superseded `deps_v2` until WR-21, where it disagreed with
    the committed report in the fourth significant figure and printed PASS on every row anyway.
    """
    from scmd.lean.corpus import DEPS_DIR, deps_measurements, summarise_deps

    cfg = load_host_config(args.host or None)
    out_dir = Path(args.out) if args.out else Path(cfg.corpus_root) / DEPS_DIR
    records = out_dir / "deps.jsonl"
    if not records.is_file():
        print(f"no records at {records}. Run `resolve-deps` first.", file=sys.stderr)
        return 2
    summary = summarise_deps(records)
    ms = deps_measurements(summary, _gate_thresholds("S3"))
    _print_deps_summary(summary, ms)
    if args.write:
        (out_dir / "measurements.json").write_text(
            json.dumps(ms, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"\nwrote {out_dir / 'measurements.json'}")
    return 1 if any(m.get("verdict") == "fail" for m in ms) else 0


def _print_deps_summary(summary: Any, ms: list[dict[str, Any]]) -> None:
    d = summary.as_dict()
    print("\n── dependencies ────────────────────────────────────────────────────────────────")
    for k in ("n_files", "n_files_ok", "n_proofs", "n_tactic", "n_term", "total_deps", "mean",
              "mean_tactic", "mean_term", "p50", "p75", "p90", "p95", "p99", "max", "zero_frac",
              "confirmed_frac_tactic", "distinct_premises", "n_shadowed", "n_dot_on_local",
              "n_ambiguous", "n_unresolved", "n_ambient", "n_macro_dropped", "n_private_targets"):
        print(f"  {k:26s} {d.get(k)}")
    print(f"  k_coverage                 {d.get('k_coverage')}")
    print("\n── measurements ────────────────────────────────────────────────────────────────")
    for m in ms:
        print(f"  {m['verdict'].upper():4s} {m['key']:30s} {m['measured']!s:>12s} "
              f"{m['tol']} {m['target']}")


def _gate_thresholds(stage: str) -> dict[str, Any]:
    """S2's pre-registered floors, read from `config/gates.toml` — never from a literal here."""
    import tomllib

    from scmd.common.paths import repo_root
    with (repo_root() / "config" / "gates.toml").open("rb") as fh:
        return (tomllib.load(fh).get(stage) or {}).get("thresholds", {})


def _print_summary(summary: Any, ms: list[dict[str, Any]]) -> None:
    d = summary.as_dict()
    print("\n── corpus ──────────────────────────────────────────────────────────────────────")
    for k in ("n_files", "n_files_ok", "n_files_with_problems", "n_files_dump_failed",
              "source_bytes", "theorem_headers_seen", "parsed_blocks", "headers_parsed_frac",
              "declarations", "theorems_joined", "distinct_full_names", "distinct_simple_names",
              "duplicate_full_names", "n_unjoined", "n_unjoined_theorem",
              "n_unjoined_private", "n_example", "n_wrapped_decls", "n_no_declid",
              "n_unmatched_elaborator", "n_tactic_spans", "n_span_mismatched",
              "n_theorems_with_tactic_proof", "n_isthm_disagrees", "n_private_decls"):
        print(f"  {k:30s} {d.get(k)}")
    print(f"  keywords: {d.get('keyword_counts')}")
    print("\n── measurements ────────────────────────────────────────────────────────────────")
    for m in ms:
        print(f"  {m['verdict'].upper():4s} {m['key']:34s} {m['measured']!s:>12s} "
              f"{m['tol']} {m['target']}")
    for p in (d.get("worst_problems") or [])[:10]:
        print(f"  problem: {p}")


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

    ec = sub.add_parser("extract-corpus", help="all 8,169 Mathlib files -> $data_root (S2's gate)")
    ec.add_argument("-w", "--workers", type=int, default=16,
                    help="pool size. node1 measured 11.56x at 16 and 15.09x at 24, ~0.74 GB "
                         "marginal Pss each — CPU-bound, not RAM-bound")
    ec.add_argument("--limit", type=int, default=0, help="attempt only the first N pending files")
    ec.add_argument("--out", default="", help="output dir (default `corpus-path extract`)")
    ec.add_argument("--no-resume", action="store_true",
                    help="re-extract modules already present in records.jsonl (appends duplicates; "
                         "`summarise` keeps the last per module)")
    ec.add_argument("--counts-only", action="store_true",
                    help="drop the per-declaration records, keep names and counts. ~50x smaller, "
                         "and NOT what S3 consumes")
    ec.add_argument("--recycle", type=int, default=DEFAULT_RECYCLE_AFTER_FILES,
                    help="replace a worker after this many files (each run_file leaves an env, so "
                         "memory grows with files served, not with the current file)")
    ec.add_argument("--fused-deps", action="store_true",
                    help="also write deps.jsonl (resolve-deps' record) from the SAME elaboration, "
                         "instead of a second corpus-wide pass. Needs one --source and its name table")
    ec.add_argument("--names", default="",
                    help="name table for --fused-deps (default: <data_root>/lean/env_names_v1.<source>.tsv)")
    ec.add_argument("--population", default=DEFAULT_TARGET_POPULATION,
                    choices=sorted(TARGET_POPULATIONS),
                    help="with --fused-deps: which blocks count as TARGETs (see resolve-deps)")
    ec.add_argument("--timeout-scale", type=float, default=1.0,
                    help="multiply every per-file REPL budget: file_timeout_for is node1-sized, and a "
                         "slower CPU needs proportionally more (v5x measured 2.76x)")
    ec.add_argument("--tolerate-timeouts", action="store_true",
                    help="a timed-out file is reported once: not retried at the same budget, and not "
                         "counted against the worker's failure-restart cap")
    ec.add_argument("--smallest-first", action="store_true",
                    help="schedule ascending by file size instead of interleaving heavy files: the "
                         "most files per hour, for a run a wall-clock cap may cut short")
    ec.add_argument("--heavy-slots", type=int, default=0,
                    help="how many files >= --heavy-bytes may elaborate at once (default workers//3). "
                         "16 measured 71 GB in use and pushed every one past its timeout")
    ec.add_argument("--heavy-bytes", type=int, default=40_000,
                    help="the heavy threshold; above the corpus p90 of 27.9 KB, so ~3%% of files")
    ec.add_argument("--file-bytes-max", type=int, default=None,
                    help="per-file cap; a larger file is EXCLUDED and reported, never silently "
                         "dropped. Default [S19].source_file_bytes_max (262,144 B, 3.5x mathlib's "
                         "largest file). 0 disables the screen, and SUMMARY.json records which of "
                         "the two a zero is. One acquired repo ships a 56,421,608 B LMFDB table, "
                         "for which file_timeout_for would compute a 7.6-DAY budget")
    ec.add_argument("--redo-modules", default="",
                    help="path to a file of module names, one per line: re-extract EXACTLY those "
                         "and nothing else, appending (`summarise` keeps the last record per "
                         "module). Implies --no-resume for the selected modules and leaves every "
                         "other record untouched. This is the repair instrument for a defect that "
                         "was per-MODULE rather than per-source — GAP-M1-010 cost 235 records "
                         "across 18 libraries, one of them a single mathlib module, and "
                         "re-extracting mathlib's other 8,167 files to reach it would be hours "
                         "spent to change nothing")
    ec.add_argument("--progress-every", type=int, default=50)
    ec.add_argument("--source", default="",
                    help="extract only this [[lean.sources]] entry, in ITS OWN workspace. One workspace at a time: two mathlib revisions are ~5.8 GB of oleans each and share no page ([S21])")
    ec.set_defaults(func=cmd_extract_corpus)

    cs = sub.add_parser("corpus-summary", help="re-derive the S2 figures from records.jsonl")
    cs.add_argument("--out", default="", help="the dir holding records.jsonl")
    cs.add_argument("--write", action="store_true", help="also rewrite measurements.json")
    cs.set_defaults(func=cmd_corpus_summary)

    gf = sub.add_parser("gold-fixtures", help="emit tests/fixtures/gold_oracle.jsonl (S3's oracle)")
    gf.add_argument("--out", default="tests/fixtures/gold_oracle.jsonl")
    gf.add_argument("-n", type=int, default=200, help="how many (TARGET, BASE, gold proof) triples")
    gf.add_argument("--seed", type=int, default=0)
    gf.add_argument("--max-files", type=int, default=120)
    gf.add_argument("--names-from", default="",
                    help="a gold_oracle.jsonl whose (file, full_name) pairs FIX the draw; "
                         "everything else is re-derived. Use this to re-extract the committed "
                         "set after an extractor change — a fixture whose membership moves "
                         "with the code cannot separate the two ([S15])")
    gf.add_argument("--names", default="", help="the name table from `env-names`")
    gf.add_argument("--source", default="",
                    help="draw from this [[lean.sources]] entry, in ITS OWN workspace. Without it every file resolves under `mathlib_root` and the host mathlib name table, which is right for a one-source host and WRONG for every other library: `<mathlib_root>/ArkLib/...` does not exist. One workspace at a time ([S21])")
    gf.add_argument("--population", default=DEFAULT_TARGET_POPULATION,
                    choices=sorted(TARGET_POPULATIONS),
                    help="which blocks the draw may contain; see `resolve-deps --population`. "
                         "`elaborator` is how GAP-RUNS-009's pre-flight draws an oracle over the "
                         "14,025 blocks the extraction never saw. Write it to a SEPARATE --out: "
                         "the committed gold_oracle.jsonl is S3's evidence and does not move")
    gf.set_defaults(func=cmd_gold_fixtures)

    pr = sub.add_parser("probes", help="run references/lean/'s probe registry against the pinned REPL")
    pr.add_argument("--out", default="tests/fixtures/lean_probes/replies.json")
    pr.add_argument("--write", action="store_true", help="record the replies (default: print)")
    pr.add_argument("--force", action="store_true",
                    help="overwrite a DIFFERING record. Without it a difference is an error, "
                         "because a changed reply is a fact about Lean and not a stale file")
    pr.add_argument("--only", nargs="*", default=[], help="probe ids, for iterating on one")
    pr.set_defaults(func=cmd_probes)

    en = sub.add_parser("env-names", help="dump the import-Mathlib name table (S3's resolution universe)")
    en.add_argument("--names", default="", help="output TSV ($data_root/lean/env_names_v1.tsv)")
    en.add_argument("--source", default="",
                    help="dump this source's OWN table (env_names_v1.<name>.tsv), from its own "
                         "workspace with its own modules imported. `A` is per-source and cannot "
                         "be merged — [S21]'s stop clause calls this the row that cannot be "
                         "caught later")
    en.set_defaults(func=cmd_env_names)

    cp = sub.add_parser("corpus-path", help="resolve a corpus artifact dir (the Makefile uses this)")
    cp.add_argument("key", help="extract | deps | deps-superseded | canon")
    cp.add_argument("--file", default="", help="append this filename, e.g. measurements.json")
    cp.set_defaults(func=cmd_corpus_path)

    rd = sub.add_parser("resolve-deps", help="source-level deps for every proof (S3's gate)")
    rd.add_argument("-w", "--workers", type=int, default=16)
    rd.add_argument("--limit", type=int, default=0)
    rd.add_argument("--sample", type=int, default=0,
                    help="resolve a SEEDED RANDOM sample of N files instead of the corpus. "
                         "--limit takes an alphabetical prefix and cannot be extrapolated from; "
                         "this can. Use with --out to a scratch dir.")
    rd.add_argument("--sample-seed", type=int, default=0)
    rd.add_argument("--out", default="", help="output dir (default `corpus-path deps`)")
    rd.add_argument("--names", default="", help="the name table from `env-names`")
    rd.add_argument("--no-resume", action="store_true")
    rd.add_argument("--recycle", type=int, default=DEFAULT_RECYCLE_AFTER_FILES)
    rd.add_argument("--heavy-slots", type=int, default=0)
    rd.add_argument("--heavy-bytes", type=int, default=40_000)
    rd.add_argument("--progress-every", type=int, default=50)
    rd.add_argument("--population", default=DEFAULT_TARGET_POPULATION,
                    choices=sorted(TARGET_POPULATIONS),
                    help="which blocks count as TARGETs. `source_keyword` (default) is what "
                         "deps_v3 was written with; `elaborator` widens to the population the "
                         "corpus build already iterates, which is GAP-RUNS-009's repair. Widening "
                         "MUST write to a fresh --out: deps_v3's bytes are what S3's committed "
                         "report re-derives from")
    rd.add_argument("--source", default="",
                    help="resolve only this [[lean.sources]] entry, in ITS OWN workspace. One workspace at a time: two mathlib revisions are ~5.8 GB of oleans each and share no page ([S21])")
    rd.set_defaults(func=cmd_resolve_deps)

    ds = sub.add_parser("deps-summary", help="re-derive S3's figures from deps.jsonl")
    ds.add_argument("--out", default="", help="the dir holding deps.jsonl")
    ds.add_argument("--write", action="store_true")
    ds.set_defaults(func=cmd_deps_summary)

    cf = sub.add_parser("canon-fixtures", help="emit tests/fixtures/canon_sample.jsonl (canon.yield)")
    cf.add_argument("--out", default="tests/fixtures/canon_sample.jsonl")
    cf.add_argument("-n", type=int, default=150, help="how many canonicalisable proofs")
    cf.add_argument("--seed", type=int, default=7)
    cf.add_argument("--max-files", type=int, default=400)
    cf.add_argument("--names", default="", help="the name table from `env-names`")
    cf.set_defaults(func=cmd_canon_fixtures)

    sm = sub.add_parser("s3-measure", help="verify.gold_oracle + canon.yield against a live REPL")
    sm.add_argument("--gold", default="tests/fixtures/gold_oracle.jsonl")
    sm.add_argument("--canon", default="tests/fixtures/canon_sample.jsonl")
    sm.add_argument("--out", default="", help="output JSON ($data_root/lean/s3_measurements.json)")
    sm.add_argument("--detail", default="", help="also write the full per-target oracle result here")
    sm.add_argument("--rss-gb", type=float, default=6.0, help="recycle a session past this Pss")
    sm.add_argument("--names", default="", help="the name table from `env-names`")
    sm.add_argument("--source", default="",
                    help="draw from this [[lean.sources]] entry, in ITS OWN workspace. Without it every file resolves under `mathlib_root` and the host mathlib name table, which is right for a one-source host and WRONG for every other library: `<mathlib_root>/ArkLib/...` does not exist. One workspace at a time ([S21])")
    sm.set_defaults(func=cmd_s3_measure)

    cc = sub.add_parser("canon-corpus", help="canonicalise every whole-proof automation call (S3/S5)")
    cc.add_argument("-w", "--workers", type=int, default=8)
    cc.add_argument("--limit", type=int, default=0, help="first N files only, for a smoke test")
    cc.add_argument("--records", default="", help="S2 records.jsonl (default `corpus-path extract`)")
    cc.add_argument("--deps", default="", help="S3 deps.jsonl (default `corpus-path deps`)")
    cc.add_argument("--out", default="", help="output dir (default `corpus-path canon`)")
    cc.add_argument("--names", default="", help="the name table from `env-names`")
    cc.add_argument("--no-resume", action="store_true")
    cc.add_argument("--progress-every", type=int, default=50)
    cc.set_defaults(func=cmd_canon_corpus)

    mm = sub.add_parser("merge-measurements", help="one measurements.json for `scoreboard emit`")
    mm.add_argument("inputs", nargs="+")
    mm.add_argument("--out", required=True)
    mm.set_defaults(func=cmd_merge_measurements)

    hb = sub.add_parser("hypo-bank", help="every cited premise as a verified BINDER TYPE (S7b)")
    hb.add_argument("-w", "--workers", type=int, default=8)
    hb.add_argument("--chunk", type=int, default=200, help="premises per pool job")
    hb.add_argument("--limit", type=int, default=0, help="first N chunks only, for a smoke test")
    hb.add_argument("--sample", type=int, default=0, help="render a random sample, not the universe")
    hb.add_argument("--seed", type=int, default=4)
    hb.add_argument("--deps", default="", help="S3 deps.jsonl (default `corpus-path deps`)")
    hb.add_argument("--out", default="", help="output dir (default `corpus-path hypo`)")
    hb.add_argument("--no-resume", action="store_true")
    hb.add_argument("--no-compact", action="store_true",
                    help="keep Lean's `[inst : …]` binder names instead of trying to drop them")
    hb.add_argument("--progress-every", type=int, default=10)
    hb.set_defaults(func=cmd_hypo_bank)

    hf = sub.add_parser("hypo-fixtures", help="emit tests/fixtures/hypo_sample.jsonl (the cpu tier)")
    hf.add_argument("--out", default="tests/fixtures/hypo_sample.jsonl")
    hf.add_argument("-n", type=int, default=60)
    hf.add_argument("--seed", type=int, default=17)
    hf.add_argument("--deps", default="")
    hf.set_defaults(func=cmd_hypo_fixtures)

    hs = sub.add_parser("hypo-summary", help="re-derive the S7b figures from hypo.jsonl")
    hs.add_argument("--out", default="", help="the dir holding hypo.jsonl")
    hs.set_defaults(func=cmd_hypo_summary)

    hj = sub.add_parser("hypo-joint", help="do K premises from K files elaborate in ONE scope?")
    hj.add_argument("-k", type=int, default=64, help="slots per group (§5.2's K_MAX)")
    hj.add_argument("--groups", type=int, default=50)
    hj.add_argument("--seed", type=int, default=11)
    hj.add_argument("--out", default="", help="the dir holding hypo.jsonl")
    hj.add_argument("--write", default="", help="write the measurement as JSON here")
    hj.set_defaults(func=cmd_hypo_joint)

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
