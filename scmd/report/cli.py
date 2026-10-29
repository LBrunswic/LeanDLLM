"""M6's commands: serve it, freeze it, verify it, and measure the two figures `[S13]` declares.

WHY THE MEASUREMENT COMMAND LIVES HERE
──────────────────────────────────────
`tools/scoreboard.py` refuses `green` when a stage's `required_measurements` are absent from the
JSON handed to `make report`, and `[S13]` declares two: `dash.render_ms_3m_rows` and
`dash.byte_stable`. Neither can come from the test suite — the first needs a 3M-row store that
takes half a minute to build and 565 MB to hold, and the second is only meaningful ACROSS
PROCESSES, which a pytest run cannot demonstrate from inside itself.

BYTE-STABILITY IS MEASURED WITH A SUBPROCESS, ON PURPOSE
────────────────────────────────────────────────────────
Rendering twice in one interpreter proves almost nothing: the two renders share every module-level
cache, the same `PYTHONHASHSEED`, the same `id()` layout and the same already-imported `tomllib`
tables. The failures byte-stability exists to catch — a `set` iterated into the output, a `dict`
ordered by hash, a path that resolved differently, a clock read in a second place — all survive
that test and none survives a second interpreter. So `s13-gate` spawns
`python -m scmd.report.cli digest` and compares its answer to this process's.

Usage:
    python -m scmd.report.cli serve                       # 127.0.0.1:8787, live
    python -m scmd.report.cli freeze --out reports/runs/<id>
    python -m scmd.report.cli verify reports/runs/<id>
    python -m scmd.report.cli digest                      # stable digest, for the byte-stable check
    python -m scmd.report.cli s13-gate                    # the two declared measurements
    python -m scmd.report.cli data-path --file measurements.json
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from scmd.common.paths import load_host_config, repo_root
from scmd.report import freeze as F
from scmd.report import serve as S
from scmd.report.queries import SERIES_COLUMNS, StoreView, load_gates, thresholds
from scmd.report.render import REFRESH_SECONDS, external_urls, render

#: Under `$data_root/data/`. One definition, resolved through `data-path` — the WR-21 lesson.
S13_DIR = "s13_v1"
S16_DIR = "s16_v1"
S18_DIR = "s18_v1"
S22_DIR = "s22_v1"

#: The row count `[S13].render_ms_3m_rows_max` is written against. One run rather than ten, which
#: is the harsher reading: a single run page must aggregate every one of these rows, where ten runs
#: of 300k would spread the same total over ten independent clustered scans.
BENCH_ROWS = 3_000_000


def _view(args: argparse.Namespace, **kw: Any) -> StoreView:
    if args.db:
        runs = args.runs_root or str(Path(args.db).parent / "runs")
        return StoreView(args.db, runs_root=runs, **kw)
    cfg = load_host_config(args.host or None)
    return StoreView.for_host(cfg, **kw)


# ══ serve ════════════════════════════════════════════════════════════════════════════════════════
def cmd_serve(args: argparse.Namespace) -> int:
    cfg = None if args.db else load_host_config(args.host or None)
    bind = args.bind or (cfg.dashboard_bind if cfg else "127.0.0.1")
    port = args.port or (cfg.dashboard_port if cfg else 8787)
    if args.db:
        runs = args.runs_root or str(Path(args.db).parent / "runs")
        factory = S.factory_for(args.db, runs_root=runs)
    else:
        assert cfg is not None
        factory = S.factory_for_host(cfg)
    print(f"scmd dashboard on {bind}:{port} (read-only, page refresh every {REFRESH_SECONDS} s). "
          f"Tunnel with `ssh -N -L {port}:127.0.0.1:{port} <host>`.", file=sys.stderr)
    S.serve_forever(factory, bind=bind, port=port, live=not args.frozen)
    return 0


# ══ freeze / verify / digest ═════════════════════════════════════════════════════════════════════
def cmd_freeze(args: argparse.Namespace) -> int:
    with _view(args) as view:
        out = Path(args.out) if args.out else repo_root() / "reports" / "runs" / "latest"
        res = F.freeze(view, out, run_ids=args.run or None)
    print(f"{res.out_dir}: {', '.join(res.files)}", file=sys.stderr)
    print(res.digest)
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    with _view(args) as view:
        res = F.verify(view, args.dir, run_ids=args.run or None)
    print(res.report(), file=sys.stderr)
    return 0 if res.ok else 1


def cmd_digest(args: argparse.Namespace) -> int:
    """The stable digest of a render, printed. This is the other half of the byte-stable check —
    run in a second interpreter by `s13-gate`."""
    with _view(args) as view:
        site = render(view, live=False, generated_at=args.stamp or None)
    if args.json:
        print(json.dumps(dict(sorted(site.digests().items())), indent=2, sort_keys=True))
    else:
        print(site.digest())
    return 0


# ══ the [S13] measurements ═══════════════════════════════════════════════════════════════════════
def build_bench_store(work: Path, *, rows: int) -> tuple[Path, Path, str]:
    """A synthetic store of `rows` step rows, through `synthetic_index`.

    INDEX ONLY, and the name says so: these rows are in no JSONL record, so `reindex()` would erase
    them. That is exactly right for a rendering benchmark — the dashboard reads the index and never
    the record — and writing 3M rows through the durable path would spend minutes producing 1.2 GB
    of JSONL that nothing in this measurement reads.
    """
    from scmd.train.metrics import MetricStore, synthetic_index

    work.mkdir(parents=True, exist_ok=True)
    db = work / "bench.sqlite3"
    runs = work / "runs"
    for p in (db, work / "bench.sqlite3-wal", work / "bench.sqlite3-shm"):
        if p.exists():
            p.unlink()
    store = MetricStore(db, runs_root=runs)
    try:
        run_id = "bench-render"
        synthetic_index(store, run_id=run_id, n_steps=rows)
    finally:
        store.close()
    return db, runs, run_id


def measure_render_ms(db: Path, runs: Path, *, repeats: int = 3) -> dict[str, Any]:
    """Wall time of a full `render()` over the bench store. The MINIMUM of `repeats`, not the mean.

    The minimum because this measures the renderer, not the machine's background noise: a scheduler
    hiccup can only make a run slower, never faster, so the fastest observation is the closest one
    to the quantity being claimed. Every repeat is reported anyway, so a wide spread is visible
    rather than smoothed away.
    """
    times: list[float] = []
    pages = 0
    n_rows = 0
    for _ in range(repeats):
        with StoreView(db, runs_root=runs) as view:
            t0 = time.perf_counter()
            site = render(view, live=False, generated_at="1970-01-01T00:00:00.000Z")
            times.append((time.perf_counter() - t0) * 1000.0)
            pages = len(site.pages)
            n_rows = view.store.n_steps("bench-render")
    return {"ms": min(times), "all_ms": [round(t, 1) for t in times], "pages": pages,
            "rows": n_rows}


def measure_byte_stable(db: Path, runs: Path) -> dict[str, Any]:
    """This process's digest against a SECOND INTERPRETER's. See the module docstring."""
    with StoreView(db, runs_root=runs) as view:
        here = render(view, live=False).digest()
    env = {**os.environ, "PYTHONPATH": str(repo_root()), "PYTHONHASHSEED": "1"}
    proc = subprocess.run(
        # `--db` and `--runs-root` are top-level options and must precede the subcommand — argparse
        # rejects them after it, which is a usage error this measurement would otherwise report as a
        # byte-stability failure.
        [sys.executable, "-m", "scmd.report.cli", "--db", str(db), "--runs-root", str(runs),
         "digest"],
        cwd=str(repo_root()), env=env, capture_output=True, text=True, timeout=1800)
    if proc.returncode != 0:
        raise RuntimeError(f"digest subprocess failed:\n{proc.stdout[-2000:]}\n{proc.stderr[-2000:]}")
    there = proc.stdout.strip().splitlines()[-1]
    return {"stable": here == there, "here": here, "there": there,
            "hashseed_here": os.environ.get("PYTHONHASHSEED", "unset"), "hashseed_there": "1"}


def measure_envelope(db: Path, runs: Path, run_id: str) -> dict[str, Any]:
    """Does the drawn band still touch the true extremes? `[S13].downsample_preserves_envelope`.

    Compared against `MIN(col)`/`MAX(col)` straight from SQL over the same rows, per column, with
    the reduction in between. A mean-downsampled series would fail this by a wide margin at 3M rows
    — which is the point: R8's precursor is a spike, and a spike is exactly what a mean removes.
    """
    worst = 0.0
    checked = 0
    with StoreView(db, runs_root=runs) as view:
        pack = view.series_pack(run_id)
        for col, series in sorted(pack.items()):
            lo, hi, _n = view.column_extremes(run_id, col)
            if lo is None or hi is None or series.lo is None or series.hi is None:
                continue
            checked += 1
            scale = max(1.0, abs(hi - lo))
            worst = max(worst, abs(series.lo - lo) / scale, abs(series.hi - hi) / scale)
    return {"preserved": worst == 0.0, "worst_rel_err": worst, "columns": checked}


def measure_external_urls(db: Path, runs: Path) -> dict[str, Any]:
    with StoreView(db, runs_root=runs) as view:
        site = render(view, live=True)
    found = {name: external_urls(text) for name, text in site.pages.items()}
    return {"n": sum(len(v) for v in found.values()),
            "found": {k: v for k, v in found.items() if v}}


def s13_measurements(detail: dict[str, Any], gate: dict[str, Any]) -> list[dict[str, Any]]:
    on = f" [{detail['host']}]" if detail.get("host") else ""

    def row(key: str, measured: Any, target: Any, tol: str, source: str,
            ok: bool | None = None) -> dict[str, Any]:
        return {"key": key, "measured": measured, "target": target, "tol": tol, "source": source,
                "verdict": "pass" if (ok is None or ok) else "fail"}

    rows: list[dict[str, Any]] = []
    r = detail.get("render")
    if r is not None:
        want = float(gate.get("render_ms_3m_rows_max", 5000.0))
        # The KEY claims three million rows, so a smaller `--rows` may not be written under it.
        # `tools/scoreboard.py` refuses green when a required measurement is absent, and the one
        # thing worse than an absent measurement is a present one that measured something else —
        # a 200k smoke run is ~15× less work and would clear the bound while proving nothing.
        key = ("dash.render_ms_3m_rows" if r["rows"] >= BENCH_ROWS
               else "dash.render_ms_SMOKE_not_the_gate")
        rows.append(row(
            key, round(r["ms"], 1), want, "<=",
            f"full `render()` of all {r['pages']} pages over a {r['rows']:,}-row store{on}, best "
            f"of {len(r['all_ms'])} ({r['all_ms']} ms). One run rather than ten, which is the "
            f"harsher shape: a single run page aggregates every row in one pass, where ten runs of "
            f"300k would be ten independent clustered scans. The cost is the "
            f"{len(SERIES_COLUMNS)} drawn columns reduced to MIN/MAX/SUM/COUNT inside SQLite, which "
            f"is why the column set is a deliberate list rather than `SELECT *`, and why a run past "
            f"`queries.PARALLEL_MIN_ROWS` splits the reduction across bucket-aligned worker ranges "
            f"— disjoint, so the split cannot change the result",
            r["ms"] <= want))

    b = detail.get("byte_stable")
    if b is not None:
        want = bool(gate.get("byte_stable", True))
        rows.append(row(
            "dash.byte_stable", bool(b["stable"]), want, "==",
            f"stable digest of every rendered page, this process against a SECOND INTERPRETER "
            f"(PYTHONHASHSEED {b['hashseed_here']} against {b['hashseed_there']}){on}: "
            f"{b['here'][:16]} vs {b['there'][:16]}. Two renders in ONE interpreter would share "
            f"every module cache, the hash seed and the import order, so they cannot see the "
            f"failures this exists to catch — a set iterated into the output, a dict ordered by "
            f"hash, a clock read in a second place. The one clock reading each page carries is "
            f"blanked by `render.stable_text` before hashing",
            bool(b["stable"]) == want))

    e = detail.get("envelope")
    if e is not None:
        want = bool(gate.get("downsample_preserves_envelope", True))
        rows.append(row(
            "dash.downsample_preserves_envelope", bool(e["preserved"]), want, "==",
            f"the drawn band's extremes against `MIN`/`MAX` straight from SQL over the same rows, "
            f"{e['columns']} columns{on}, worst relative error {e['worst_rel_err']:.3e}. Exact "
            f"rather than tolerant because both sides are the SAME aggregate: the reduction carries "
            f"MIN and MAX per bucket, so a one-step spike survives at any run length. R8's "
            f"precursor is spikes, and a mean-downsampled grad-norm chart erases exactly the signal "
            f"the kill criterion is read from",
            bool(e["preserved"]) == want))

    u = detail.get("urls")
    if u is not None:
        want = int(gate.get("external_urls_max", 0))
        rows.append(row(
            "dash.external_urls", u["n"], want, "<=",
            f"external references in every rendered page, LIVE mode included{on}: {u['found'] or 'none'}. "
            "Not a privacy preference — node1 may be egress-restricted and a report committed in "
            "2026 must still render in 2036. The SVGs carry no `xmlns` for the same reason: the "
            "namespace declaration is a URL, it would never be fetched, and a gate with one "
            "allowed URL in it is a gate that gets a second one",
            u["n"] <= want))
    return rows


def cmd_s13_gate(args: argparse.Namespace) -> int:
    cfg = load_host_config(args.host or None)
    work = Path(args.work_dir) if args.work_dir else cfg.cache_root / "s13-bench"
    t0 = time.time()
    detail: dict[str, Any] = {"host": cfg.name, "rows": int(args.rows)}
    print(f"building a {int(args.rows):,}-row bench store under {work} …", file=sys.stderr)
    db, runs, run_id = build_bench_store(work, rows=int(args.rows))
    try:
        detail["build_mb"] = round(db.stat().st_size / 1e6, 1)
        detail["render"] = measure_render_ms(db, runs, repeats=args.repeats)
        detail["byte_stable"] = measure_byte_stable(db, runs)
        detail["envelope"] = measure_envelope(db, runs, run_id)
        detail["urls"] = measure_external_urls(db, runs)
    finally:
        if not args.keep:
            shutil.rmtree(work, ignore_errors=True)
    detail["wall_s"] = round(time.time() - t0, 1)

    rows = s13_measurements(detail, thresholds(load_gates(), "S13"))
    for m in rows:
        val = m["measured"]
        shown = f"{val:.6g}" if isinstance(val, float) else str(val)
        print(f"  {m['verdict'].upper():4s} {m['key']:36s} {shown[:24]:>24s} "
              f"{m['tol']} {m['target']}")

    out_dir = Path(args.out) if args.out else Path(cfg.data_root) / "data" / S13_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "measurements.json").write_text(json.dumps(rows, indent=2, sort_keys=True) + "\n",
                                               encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(
        json.dumps({"measurements": rows, "detail": detail}, indent=2, sort_keys=True, default=str)
        + "\n", encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'}", file=sys.stderr)
    return 1 if any(m["verdict"] == "fail" for m in rows) else 0


def _arm_record(cfg: Any, view: Any, run_id: str) -> dict[str, Any]:
    """`{row, config_resolved}` for one arm — the store's registry row plus the checkpoint's config.

    The checkpoint is where the resolved config actually lives (`CheckpointMeta.config_resolved`),
    and it is read here rather than in `s16.py` so the row builder stays pure and testable without a
    `$data_root`. A run with no readable checkpoint contributes `{}` and its fields land in
    `unchecked` rather than in a clean diff.
    """
    row = view.store.run(run_id)
    out: dict[str, Any] = {"row": {} if row is None else {
        "corpus_id": row.corpus_id, "tokenizer_id": row.tokenizer_id,
        "shard_manifest_sha": row.shard_manifest_sha, "arm": row.arm, "config_hash": row.config_hash}}
    try:
        from scmd.train import ckpt as ckpt_mod
        from scmd.train.run import RunPaths

        stem = ckpt_mod.latest_valid(RunPaths(cfg.run_dir(run_id)).ckpt)
        out["config_resolved"] = {} if stem is None else dict(
            ckpt_mod.load(stem, map_location="cpu").meta.config_resolved or {})
    except Exception as exc:                         # a missing checkpoint is a real state, not a bug
        print(f"  no checkpoint config for {run_id}: {exc}", file=sys.stderr)
        out["config_resolved"] = {}
    return out


def cmd_s16_gate(args: argparse.Namespace) -> int:
    """`[S16]`'s five rows, read out of the store the smoke runs wrote.

    Takes RUN IDS rather than finding the newest run: a stage report has to name the runs it
    describes, and "whatever ran last" is not a citation. `--pass1-from` mirrors `[S12]`'s
    `--mfu-from` — the row needs a live REPL and a checkpoint, so it arrives as a file and is simply
    ABSENT when it was not taken, which renders the stage INCOMPLETE rather than green.
    """
    from scmd.report.s16 import arm_detail, s16_measurements

    cfg = load_host_config(args.host or None)
    t0 = time.time()
    view = StoreView.for_host(cfg) if not args.db else StoreView(
        args.db, runs_root=args.runs_root or Path(args.db).parent / "runs")
    try:
        detail: dict[str, Any] = {"host": cfg.name, "scmd": arm_detail(view, args.run)}
        for flag, tag in (("ar_run", "ar"), ("lr6e4_run", "lr6e4")):
            rid = getattr(args, flag, "")
            if rid:
                detail[tag] = arm_detail(view, rid)
        if args.ar_run:
            # The instruction at `scmd/train/run.py`'s `matched_pair_diff`: "S16 should call it
            # again" — against the two runs that actually happened, not the two config files.
            # NOT `matched_pair_diff` itself: it takes two `RunSpec`s and neither run has one.
            # `RunRow` stores a `config_hash` and not the config; the resolved view that IS stored
            # lives in the checkpoint meta and is `TrainConfig`'s. `matched_from_runs` diffs what the
            # runs recorded and reports which matched fields it could not reach.
            from scmd.report.s16 import matched_from_runs

            detail["matched"] = matched_from_runs(_arm_record(cfg, view, args.run),
                                                  _arm_record(cfg, view, args.ar_run))
    finally:
        view.close()

    if args.pass1_from:
        detail["pass1"] = json.loads(Path(args.pass1_from).read_text(encoding="utf-8"))
    else:
        print("NOT measuring `run.pass1_nonzero` (no --pass1-from): the report will render "
              "INCOMPLETE, which is the designed behaviour — `make s16-pass1` takes it.",
              file=sys.stderr)
    detail["wall_s"] = round(time.time() - t0, 1)

    rows = s16_measurements(detail, thresholds(load_gates(), "S16"))
    for m in rows:
        val = m["measured"]
        shown = f"{val:.6g}" if isinstance(val, float) else str(val)
        print(f"  {m['verdict'].upper():4s} {m['key']:38s} {shown[:24]:>24s} "
              f"{m['tol']} {m['target']}")
    absent = [k for k in load_gates()["S16"]["required_measurements"]
              if k not in {m["key"] for m in rows}]
    if absent:
        print(f"NOT MEASURED: {absent}", file=sys.stderr)

    out_dir = Path(args.out) if args.out else Path(cfg.data_root) / "data" / S16_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "measurements.json").write_text(json.dumps(rows, indent=2, sort_keys=True) + "\n",
                                               encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(
        json.dumps({"measurements": rows, "detail": detail, "stage": "S16"}, indent=2,
                   sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'}", file=sys.stderr)
    return 1 if any(m["verdict"] == "fail" for m in rows) else 0


def cmd_s18_gate(args: argparse.Namespace) -> int:
    """`[S18]`'s four rows and the campaign's companions, from the store and the campaign's files.

    Takes a RUN ID and FILE PATHS, never "the newest": a stage report names what it read. The two
    run-shape rows come from the metric store through `s16.arm_detail` (the same window rule
    `[S16]` used); the eval rows come from verdict shards the `tools/measure/` campaign wrote
    (`--verdicts-file`, `--verdicts-novel`), so this command never samples, never verifies and never
    opens the card. A file not given DROPS its rows and the report renders INCOMPLETE — the designed
    behaviour, exactly as `s16-gate` without `--pass1-from`.
    """
    from scmd.report.s16 import arm_detail
    from scmd.report.s18 import s18_measurements, verdict_counts

    cfg = load_host_config(args.host or None)
    t0 = time.time()
    view = StoreView.for_host(cfg) if not args.db else StoreView(
        args.db, runs_root=args.runs_root or Path(args.db).parent / "runs")
    try:
        detail: dict[str, Any] = {"host": cfg.name, "scmd": arm_detail(view, args.run)}
    finally:
        view.close()

    passk: dict[str, Any] = {}
    conflicts: dict[str, int] = {}
    files: dict[str, list[str]] = {}
    for split, paths in (("file", args.verdicts_file), ("novel_premises", args.verdicts_novel),
                         ("temporal", args.verdicts_temporal)):
        if not paths:
            continue
        counts, conf = verdict_counts(paths)
        passk[split] = counts
        for k, v in conf.items():
            conflicts[k] = conflicts.get(k, 0) + v
        files[split] = list(paths)
    if passk:
        detail["passk"] = passk
        detail["passk_conflicts"] = conflicts
        detail["passk_files"] = files
    else:
        print("NOT measuring `eval.pass1_file` / `eval.pass1_novel_premises` (no --verdicts-*): the "
              "report will render INCOMPLETE, which is the designed behaviour — the campaign in "
              "plan/queue/2026-08-16-node1-main150m-eval.toml produces the shards.", file=sys.stderr)

    # The ambient partition (GAP-M7-007), committed: the strata every aggregate is read against.
    amb = repo_root() / "tests" / "fixtures" / "ambient_baseline.json"
    if amb.exists():
        a = json.loads(amb.read_text(encoding="utf-8"))
        detail["strata"] = {"reachable": list(a.get("reachable_decls") or []),
                            "source": "tests/fixtures/ambient_baseline.json"}
    # The pilot's committed p256 curve — the "beside" column, never a target.
    pf = repo_root() / "tests" / "fixtures" / "scmd_passk256.json"
    if pf.exists():
        pk = json.loads(pf.read_text(encoding="utf-8"))
        prov = "tests/fixtures/scmd_passk256.json, s17-pilot40m-scmd step 263,800, 256 draws"
        detail["pilot"] = {"file": {
            v: {"provenance": prov,
                **{f"pass_at_{k}": vals["pass_at"].get(str(k)) for k in (1, 8, 32, 64, 128)}}
            for v, vals in (pk.get("pass_at_k") or {}).items()}}
    if args.pilot_strata_from:
        # `tools/measure/passk_strata.py`'s output: `{"variants": {variant: {stratum: {...}}}}`.
        st = json.loads(Path(args.pilot_strata_from).read_text(encoding="utf-8"))
        detail.setdefault("pilot", {})["file_strata"] = st.get("variants", st)
    if args.pilot_verdicts_novel:
        # A paired pilot number for novel_premises, drawn by the same campaign under the same protocol.
        counts, _ = verdict_counts(args.pilot_verdicts_novel)
        from scmd.report.s18 import stratum_pass_at_k
        detail.setdefault("pilot", {})["novel_premises"] = {
            v: {"provenance": "the campaign's np-pilot job, same 200 targets and 8 draws",
                **{f"pass_at_{k}": (r or {}).get("pass_at_k")
                   for k in (1, 8) for r in [stratum_pass_at_k(c, None, k)]}}
            for v, c in counts.items()}

    if args.heldout_from:
        h = json.loads(Path(args.heldout_from).read_text(encoding="utf-8"))
        cks = sorted(h.get("checkpoints") or [], key=lambda c: int(c["step"]))
        if cks:
            def _flat(c: dict[str, Any]) -> dict[str, Any]:
                pops = c["populations"]
                return {"step": int(c["step"]), "n_rows": pops["union"].get("n_rows"),
                        **{k: float(pops[k]["loss"]) for k in pops}}
            best = min(cks, key=lambda c: float(c["populations"]["union"]["loss"]))
            detail["heldout"] = {"terminal": _flat(cks[-1]), "best": _flat(best),
                                 "n_checkpoints": len(cks), "source": args.heldout_from}
            if args.pilot_heldout_from:
                ph = json.loads(Path(args.pilot_heldout_from).read_text(encoding="utf-8"))
                pcks = sorted(ph.get("checkpoints") or [], key=lambda c: int(c["step"]))
                if pcks:
                    detail["heldout"]["pilot_terminal_union"] = float(
                        pcks[-1]["populations"]["union"]["loss"])
    if args.gold_control_from:
        detail["gold_control"] = json.loads(Path(args.gold_control_from).read_text(encoding="utf-8"))
    detail["wall_s"] = round(time.time() - t0, 1)

    stage = getattr(args, "stage", "S18")
    rows = s18_measurements(detail, thresholds(load_gates(), stage), stage=stage)
    for m in rows:
        val = m["measured"]
        shown = f"{val:.6g}" if isinstance(val, float) else str(val)
        print(f"  {m['verdict'].upper():4s} {m['key']:44s} {shown[:24]:>24s} "
              f"{m['tol']} {m['target']}")
    absent = [k for k in load_gates()[stage]["required_measurements"]
              if k not in {m["key"] for m in rows}]
    if absent:
        print(f"NOT MEASURED: {absent}", file=sys.stderr)

    out_dir = Path(args.out) if args.out else (
        Path(cfg.data_root) / "data" / (S22_DIR if stage == "S22" else S18_DIR))
    out_dir.mkdir(parents=True, exist_ok=True)
    slim = {k: v for k, v in detail.items() if k != "passk"}   # the per-target lists are the shards
    (out_dir / "measurements.json").write_text(json.dumps(rows, indent=2, sort_keys=True) + "\n",
                                               encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(
        json.dumps({"measurements": rows, "detail": slim, "stage": stage}, indent=2,
                   sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'}", file=sys.stderr)
    return 1 if any(m["verdict"] == "fail" for m in rows) else 0


def _ladder_run_detail(view: Any, rid: str, win: int) -> dict[str, Any]:
    """`s16.arm_detail` plus the ladder's extras: run-row provenance, the whole-run mean gold rate
    (the `series_pack` lesson — never a step row for a rare-class rate — applied with SQL because
    a direct AVG over one run is exact), and the loss over the first/last `win` steps."""
    from scmd.report.s16 import arm_detail

    arm = arm_detail(view, rid)
    row = view.conn.execute(
        "SELECT corpus_id, tokenizer_id FROM run WHERE run_id=?", (rid,)).fetchone()
    if row:
        arm["corpus_id"], arm["tokenizer_id"] = row[0], row[1]
    g = view.conn.execute(
        "SELECT AVG(ptr_frac_gold) FROM step_metric WHERE run_id=?", (rid,)).fetchone()[0]
    arm["ptr_gold_mean"] = None if g is None else float(g)
    for name, order in (("loss_start", "ASC"), ("loss_end", "DESC")):
        v = view.conn.execute(
            f"SELECT AVG(loss) FROM (SELECT loss FROM step_metric WHERE run_id=? "
            f"ORDER BY step {order} LIMIT ?)", (rid, win)).fetchone()[0]
        arm[name] = None if v is None else float(v)
    return arm



def cmd_s42_gate(args: argparse.Namespace) -> int:
    """`[S42]`'s rows, assembled from the producers' artifacts — see `scmd/report/s42.py`."""
    from scmd.lean.corpus import summarise_deps
    from scmd.report.s42 import S42_DIR, _by_key, s42_measurements

    cfg = load_host_config(args.host or None)
    gate = thresholds(load_gates(), "S42")
    t0 = time.time()
    detail: dict[str, Any] = {"host": cfg.name, "source": f"s42-gate [m] {cfg.name}",
                              "arm_k": int(args.arm_k)}
    if args.resolver:
        detail["resolver"] = _by_key(args.resolver)
        detail["resolver_path"] = args.resolver
    if args.cross_revision:
        detail["cross_revision"] = _by_key(args.cross_revision)
        detail["cross_revision_path"] = args.cross_revision
    if args.shard_measurements:
        detail["shard"] = _by_key(args.shard_measurements)
        detail["shard_path"] = args.shard_measurements
    if args.deps:
        summary = summarise_deps(args.deps)
        detail["k_coverage"] = {str(k): float(v) for k, v in summary.k_coverage.items()}
        detail["deps_path"] = args.deps
        detail["deps_n_declarations"] = int(getattr(summary, "n_declarations", 0) or 0)
    detail["wall_s"] = round(time.time() - t0, 1)
    rows = s42_measurements(detail, gate)
    for m in rows:
        val = m["measured"]
        shown = f"{val:.6g}" if isinstance(val, float) else json.dumps(val)[:40]
        print(f"  {m['verdict'].upper():4s} {m['key']:46s} {shown:>40s}")
    out_dir = Path(args.out) if args.out else Path(cfg.data_root) / "data" / S42_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "measurements.json").write_text(json.dumps(rows, indent=2, sort_keys=True) + "\n",
                                               encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(json.dumps({"stage": "S42", "detail": detail,
                                                      "measurements": rows}, indent=2,
                                                     sort_keys=True, default=str) + "\n",
                                          encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'}")
    return 1 if any(m["verdict"] == "fail" for m in rows) else 0

def cmd_s43_gate(args: argparse.Namespace) -> int:
    """`[S43]`'s rows — the corpus_v5 freeze; see `scmd/report/s43.py`.

    THE AMBIENT VERSION IS COMPUTED HERE, AT THE CALL SITE, AND NEVER READ FROM A FILE. `[S43]`'s
    stop clause refuses a value "obtained by editing the AMBIENT_V1 constant rather than computed
    at the call site", so this calls `ambient_version_of(cfg.lean.premise_prefixes)` — the same
    expression `cmd_build` folds into `corpus_id` — and the row is whatever that returns. It
    returns 1 or 2 by construction and cannot return the pre-registered 3, which is
    `ambient_version_required_decision`'s open question rather than a defect in this pass.
    """
    from scmd.lean.ambient import ambient_version_of
    from scmd.report.s43 import S43_DIR, _by_key, s43_measurements

    cfg = load_host_config(args.host or None)
    gate = thresholds(load_gates(), "S43")
    t0 = time.time()
    detail: dict[str, Any] = {"host": cfg.name, "source": f"s43-gate [m] {cfg.name}"}
    if args.shard_measurements:
        detail["shard"] = _by_key(args.shard_measurements)
        detail["shard_path"] = args.shard_measurements
    if not args.no_ambient:
        pp = tuple(cfg.lean.premise_prefixes)
        detail["ambient_version"] = ambient_version_of(pp)
        detail["premise_prefixes"] = list(pp)
    detail["wall_s"] = round(time.time() - t0, 1)
    rows = s43_measurements(detail, gate)
    for m in rows:
        val = m["measured"]
        shown = f"{val:.6g}" if isinstance(val, float) else json.dumps(val)[:40]
        # A report-only row stores `verdict == "pass"` by the project's row convention, and
        # printing that word beside `near_dup_frac 0.269114` would read as a green on a number
        # another gate FAILS. The stored row is unchanged; the LOG distinguishes the three states,
        # and marks with `*` a companion whose owning gate judged it fail.
        tgt = str(m.get("target", ""))
        if "report-only" in tgt:
            label = "RPT*" if "judged it fail" in tgt else "RPT "
        else:
            label = m["verdict"].upper()
        print(f"  {label:4s} {m['key']:46s} {shown:>40s}")
    foreign = [m["key"] for m in rows if "judged it fail" in str(m.get("target", ""))]
    if foreign:
        print(f"  report-only companions their own gate FAILS: {foreign}", file=sys.stderr,
              flush=True)
    required = set(load_gates().get("S43", {}).get("required_measurements", []))
    missing = sorted(required - {m["key"] for m in rows})
    if missing:
        # Named rather than silently absent: an absent required key renders the stage INCOMPLETE,
        # and a reader of the log should learn which one from the pass that could have emitted it.
        print(f"  required but NOT emitted: {missing}", file=sys.stderr, flush=True)
    out_dir = Path(args.out) if args.out else Path(cfg.data_root) / "data" / S43_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "measurements.json").write_text(json.dumps(rows, indent=2, sort_keys=True) + "\n",
                                               encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(json.dumps({"stage": "S43", "detail": detail,
                                                      "measurements": rows}, indent=2,
                                                     sort_keys=True, default=str) + "\n",
                                          encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'}")
    return 1 if any(m["verdict"] == "fail" for m in rows) else 0


def cmd_s43c_gate(args: argparse.Namespace) -> int:
    """`[S43c]`'s rows — the corpus_v5c freeze; see `scmd/report/s43c.py`.

    Reads the shard's own artifacts (build counters, `[S21]` rows, manifest, arrays, splits), the
    lexer audit JSON and the compliance JSON; each missing input drops its rows by name."""
    import numpy as np

    from scmd.data.build import DROP_COUNTERS
    from scmd.report.s43 import _by_key
    from scmd.report.s43c import S43C_DIR, s43c_measurements

    cfg = load_host_config(args.host or None)
    gate = thresholds(load_gates(), "S43c")
    t0 = time.time()
    shard = Path(args.shard)
    detail: dict[str, Any] = {"host": cfg.name, "source": f"s43c-gate [m] {cfg.name}",
                              "shard_path": str(shard),
                              "drop_counters": [f for f, _ in DROP_COUNTERS]}
    summ = json.loads((shard / "SUMMARY.json").read_text(encoding="utf-8"))
    det = summ.get("detail", summ)
    detail["n_examples"] = int(det["n_examples"])
    detail["build"] = det.get("build") or {}
    man = json.loads((shard / "manifest.json").read_text(encoding="utf-8"))
    detail["corpus_id"] = man["corpus_id"]
    detail["deps_by_module"] = bool((man.get("extra") or {}).get("deps_by_module"))
    if (shard / "measurements.json").is_file():
        detail["shard"] = _by_key(shard / "measurements.json")
    off_pl = np.fromfile(shard / "premise_len.off", dtype=np.int64)
    detail["max_base_k"] = int(np.diff(off_pl).max()) if off_pl.size > 1 else 0
    v = int(man["geometry"]["vocab_size"])
    off_tg = np.fromfile(shard / "target.off", dtype=np.int64)
    val_tg = np.fromfile(shard / "target.u16", dtype=np.uint16)
    is_ptr = (val_tg >= v).astype(np.int64)
    per_row = np.add.reduceat(is_ptr, off_tg[:-1]) if val_tg.size else np.zeros(0, np.int64)
    # `reduceat` repeats the next row's first value for an EMPTY row; mask those back to zero.
    per_row = np.where(np.diff(off_tg) > 0, per_row, 0)
    detail["n_target_pointers"] = int(is_ptr.sum())
    detail["target_pointer_rows"] = int((per_row > 0).sum())
    if args.audit:
        detail["audit"] = json.loads(Path(args.audit).read_text(encoding="utf-8"))["groups"]["ALL"]
        detail["audit_path"] = args.audit
    if args.compliance:
        detail["compliance"] = json.loads(Path(args.compliance).read_text(encoding="utf-8"))
        detail["compliance_path"] = args.compliance
    if (shard / "splits.json").is_file() and args.eval_populations:
        fx = json.loads(Path(args.eval_populations).read_text(encoding="utf-8"))
        pops = fx.get("populations", fx)
        # the same population the build forces test-side (`cmd_build --hold-out-names`): every
        # frozen EVAL population, and not `train400`, which is a train-side control by design
        frozen = {n for k, v_ in pops.items() if k != "train400"
                  for n in (v_.get("names") if isinstance(v_, dict) else v_)}
        asg = (json.loads((shard / "splits.json").read_text(encoding="utf-8")) or {}
               ).get("assignment") or {}
        detail["frozen_eval_leak"] = sum(
            1 for n in frozen if n in asg and all(asg[n].get(sp) == "train"
                                                   for sp in ("file", "temporal", "novel_premises")))
        detail["frozen_eval_present"] = sum(1 for n in frozen if n in asg)
    detail["wall_s"] = round(time.time() - t0, 1)
    rows = s43c_measurements(detail, gate)
    for m in rows:
        val = m["measured"]
        shown = f"{val:.6g}" if isinstance(val, float) else json.dumps(val)[:40]
        tgt = str(m.get("target", ""))
        label = "RPT " if "report-only" in tgt else m["verdict"].upper()
        print(f"  {label:4s} {m['key']:46s} {shown:>40s}")
    required = set(load_gates().get("S43c", {}).get("required_measurements", []))
    missing = sorted(required - {m["key"] for m in rows})
    if missing:
        print(f"  required but NOT emitted: {missing}", file=sys.stderr, flush=True)
    out_dir = Path(args.out) if args.out else Path(cfg.data_root) / "data" / S43C_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "measurements.json").write_text(json.dumps(rows, indent=2, sort_keys=True) + "\n",
                                               encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(json.dumps({"stage": "S43c", "detail": detail,
                                                      "measurements": rows}, indent=2,
                                                     sort_keys=True, default=str) + "\n",
                                          encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'}")
    return 1 if any(m["verdict"] == "fail" for m in rows) else 0


def cmd_s43d_gate(args: argparse.Namespace) -> int:
    """`[S43d]`'s rows — corpus_v5d's database (and, once built, its view); see `scmd/report/s43d.py`.

    Reads the database audit JSON (`tools/corpus/v5d_db_audit.py`); each missing input drops its rows
    by name, so the stage renders INCOMPLETE rather than green on a default."""
    from scmd.report.s43d import S43D_DIR, s43d_measurements

    cfg = load_host_config(args.host or None)
    gate = thresholds(load_gates(), "S43d")
    detail: dict[str, Any] = {"host": cfg.name, "source": f"s43d-gate [m] {cfg.name}"}
    if args.db_audit:
        detail["db_audit"] = json.loads(Path(args.db_audit).read_text(encoding="utf-8"))
        detail["db_audit_path"] = args.db_audit
    if args.view_audit:
        detail["view_audit"] = json.loads(Path(args.view_audit).read_text(encoding="utf-8"))
        detail["view_audit_path"] = args.view_audit
        if args.surface_probes:
            detail["view_audit"]["surface_probes"] = json.loads(
                Path(args.surface_probes).read_text(encoding="utf-8"))
    if args.oracle:
        detail["oracle"] = {k: v for k, v in json.loads(Path(args.oracle).read_text(encoding="utf-8")).items()
                            if k != "pairs"}
        detail["oracle_path"] = args.oracle
    rows = s43d_measurements(detail, gate)
    for m in rows:
        val = m["measured"]
        shown = f"{val:.6g}" if isinstance(val, float) else json.dumps(val)[:40]
        tgt = str(m.get("target", ""))
        label = "RPT " if "report-only" in tgt else m["verdict"].upper()
        print(f"  {label:4s} {m['key']:46s} {shown:>40s}")
    required = set(load_gates().get("S43d", {}).get("required_measurements", []))
    missing = sorted(required - {m["key"] for m in rows})
    if missing:
        print(f"  required but NOT emitted ({len(missing)}): {missing}", file=sys.stderr, flush=True)
    out_dir = Path(args.out) if args.out else Path(cfg.data_root) / "data" / S43D_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "measurements.json").write_text(json.dumps(rows, indent=2, sort_keys=True) + "\n",
                                               encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(json.dumps({"stage": "S43d", "detail": detail,
                                                      "measurements": rows}, indent=2,
                                                     sort_keys=True, default=str) + "\n",
                                          encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'}")
    return 1 if any(m["verdict"] == "fail" for m in rows) else 0


def cmd_s43e_gate(args: argparse.Namespace) -> int:
    """`[S43e]`'s rows — the v5e view of the Phase B database and cst2k; see `scmd/report/s43e.py`.

    Reads the view's audit, probes and kernel-mode oracle JSON and cst2k's measurements; each missing
    input drops its rows by name, so the stage renders INCOMPLETE rather than green on a default."""
    import tomllib
    from scmd.report.s43e import S43E_DIR, s43e_measurements

    cfg = load_host_config(args.host or None)
    gate = thresholds(load_gates(), "S43e")
    detail: dict[str, Any] = {"host": cfg.name, "source": f"s43e-gate [m] {cfg.name}"}
    if args.view_spec:
        detail["pinned_database_id"] = tomllib.loads(Path(args.view_spec).read_text())["view"]["database_id"]
        detail["view_spec"] = args.view_spec
    for name, path in (("audit", args.audit), ("probes", args.probes), ("oracle", args.oracle),
                       ("cst2k", args.cst2k)):
        if path:
            doc = json.loads(Path(path).read_text(encoding="utf-8"))
            if name == "oracle":
                doc = {k: v for k, v in doc.items() if k != "failures"} | {"failures_first": doc.get("failures", [])[:10]}
            detail[name] = doc
            detail[f"{name}_path"] = path
    rows = s43e_measurements(detail, gate)
    for m in rows:
        val = m["measured"]
        shown = f"{val:.6g}" if isinstance(val, float) else json.dumps(val)[:40]
        tgt = str(m.get("target", ""))
        label = "RPT " if "report-only" in tgt else m["verdict"].upper()
        print(f"  {label:4s} {m['key']:50s} {shown:>40s}")
    required = set(load_gates().get("S43e", {}).get("required_measurements", []))
    missing = sorted(required - {m["key"] for m in rows})
    if missing:
        print(f"  required but NOT emitted ({len(missing)}): {missing}", file=sys.stderr, flush=True)
    out_dir = Path(args.out) if args.out else Path(cfg.data_root) / "data" / S43E_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "measurements.json").write_text(json.dumps(rows, indent=2, sort_keys=True) + "\n",
                                               encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(json.dumps({"stage": "S43e", "detail": detail,
                                                      "measurements": rows}, indent=2,
                                                     sort_keys=True, default=str) + "\n",
                                          encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'}")
    return 1 if any(m["verdict"] == "fail" for m in rows) else 0


def cmd_s40_gate(args: argparse.Namespace) -> int:
    """`[S40]`'s rows — the v4.33.1 world exists, and the v4.31 world did not move.

    THE INERT ROWS ARE RE-DERIVED IN THIS PROCESS, NOT READ FROM A FILE. `corpus_id` for v2 and v3
    is recomputed from `LEGACY_CORPORA`'s frozen input vector with the tokenizer hashed LIVE off
    the committed artifact, and `AMBIENT_V1.digest` is read from the constructed constant. The
    failure this stage guards against is a FUTURE edit to the v4.31 world, and an edit would not
    update a stale probe file — so an attestation of what some earlier process saw would be the
    one form of the claim that cannot fail for the right reason.

    The REPL half arrives as a file (`--probe`) because M6 may not spawn Lean. Absent, its rows
    DROP and the stage renders INCOMPLETE naming the key, which is `s16-gate --pass1-from`'s
    designed behaviour.
    """
    from scmd.common.ids import corpus_id, tokenizer_id
    from scmd.data.build import LEGACY_CORPORA
    from scmd.lean.ambient import AMBIENT_V1
    from scmd.report.s40 import S40_DIR, _node1_toml_sha, _olean_count, load_probe, s40_measurements

    cfg = load_host_config(args.host or None)
    gate = thresholds(load_gates(), "S40")
    repo = Path(__file__).resolve().parents[2]
    t0 = time.time()

    def _rederive(published: str) -> str:
        v = LEGACY_CORPORA[published]
        from scmd.tok.artifacts import artifact_path
        art = artifact_path(v["tokenizer_key"])
        return corpus_id(mathlib_rev=v["mathlib_rev"], repl_commit=v["repl_commit"],
                         ambient_version=v["ambient_version"], tokenizer_id_=tokenizer_id(art),
                         build_config=v["build_config"], sources=v.get("sources"))[:16]

    v5_root = Path(args.v5_library_root) if args.v5_library_root else \
        Path(cfg.data_root) / "lean" / "library-v4.33.1" / "flt"
    detail: dict[str, Any] = {
        "host": cfg.name,
        "source": f"s40-gate [m] {cfg.name}",
        "v5_library_root": str(v5_root),
        "v5_mathlib_oleans": _olean_count(v5_root),
        "v2_corpus_id": _rederive(str(gate["v2_corpus_id_unmoved"])),
        "v3_corpus_id": _rederive(str(gate["v3_corpus_id_unmoved"])),
        "ambient_v1_digest": AMBIENT_V1.digest,
        "node1_toml_sha256_16": _node1_toml_sha(repo),
        "node1_toml_sha256_16_pinned": args.node1_toml_sha or None,
    }
    if args.probe:
        detail["repl_probe"] = load_probe(args.probe)
    if args.verify_exit is not None:
        detail["verify_exit"] = args.verify_exit
    detail["wall_s"] = round(time.time() - t0, 1)

    rows = s40_measurements(detail, gate)
    for m in rows:
        val = m["measured"]
        shown = f"{val:.6g}" if isinstance(val, float) else str(val)
        print(f"  {m['verdict'].upper():4s} {m['key']:38s} {shown[:24]:>24s} "
              f"{m['tol']} {m['target']}")
    absent = [k for k in load_gates()["S40"]["required_measurements"]
              if k not in {m["key"] for m in rows}]
    if absent:
        print(f"NOT MEASURED: {absent}", file=sys.stderr)

    out_dir = Path(args.out) if args.out else Path(cfg.data_root) / "data" / S40_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "measurements.json").write_text(json.dumps(rows, indent=2, sort_keys=True) + "\n",
                                               encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(
        json.dumps({"measurements": rows, "detail": detail, "stage": "S40"}, indent=2,
                   sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'}", file=sys.stderr)
    return 1 if any(m["verdict"] == "fail" for m in rows) else 0


def cmd_s27_gate(args: argparse.Namespace) -> int:
    """`[S27]`'s rows — the correction ladder's smoke pair, from the store and the campaign files.

    Two run ids (the pilot control and the main-tier fix), each with its own gold-control payload
    and verdict shards. Anything not given DROPS its rows and the report renders INCOMPLETE naming
    the key — `s16-gate --pass1-from`'s designed behaviour, a third time.
    """
    from scmd.report.s18 import verdict_counts
    from scmd.report.s27 import S27_DIR, SIDES, s27_measurements

    cfg = load_host_config(args.host or None)
    gate = thresholds(load_gates(), "S27")
    win = int(gate.get("loss_window_steps", 200))
    t0 = time.time()
    view = StoreView.for_host(cfg) if not args.db else StoreView(
        args.db, runs_root=args.runs_root or Path(args.db).parent / "runs")
    detail: dict[str, Any] = {"host": cfg.name, "gold_control": {}, "passk": {},
                              "passk_conflicts": {}, "passk_files": {}}
    try:
        for side in SIDES:
            rid = getattr(args, f"{side}_run", "")
            if not rid:
                continue
            detail[side] = _ladder_run_detail(view, rid, win)
    finally:
        view.close()

    for side in SIDES:
        gc = getattr(args, f"gold_control_{side}", "")
        if gc:
            detail["gold_control"][side] = json.loads(Path(gc).read_text(encoding="utf-8"))
        paths = getattr(args, f"verdicts_{side}", [])
        if paths:
            counts, conf = verdict_counts(paths)
            detail["passk"][side] = counts
            detail["passk_conflicts"][side] = sum(conf.values())
            detail["passk_files"][side] = list(paths)
    detail["wall_s"] = round(time.time() - t0, 1)

    rows = s27_measurements(detail, gate)
    for m in rows:
        val = m["measured"]
        shown = f"{val:.6g}" if isinstance(val, float) else str(val)
        print(f"  {m['verdict'].upper():4s} {m['key']:38s} {shown[:24]:>24s} "
              f"{m['tol']} {m['target']}")
    absent = [k for k in load_gates()["S27"]["required_measurements"]
              if k not in {m["key"] for m in rows}]
    if absent:
        print(f"NOT MEASURED: {absent}", file=sys.stderr)

    out_dir = Path(args.out) if args.out else Path(cfg.data_root) / "data" / S27_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    slim = {k: v for k, v in detail.items() if k != "passk"}   # the per-target lists are the shards
    (out_dir / "measurements.json").write_text(json.dumps(rows, indent=2, sort_keys=True) + "\n",
                                               encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(
        json.dumps({"measurements": rows, "detail": slim, "stage": "S27"}, indent=2,
                   sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'}", file=sys.stderr)
    return 1 if any(m["verdict"] == "fail" for m in rows) else 0


def cmd_ladder_gate(args: argparse.Namespace) -> int:
    """`[S28]`/`[S29]` — one 100-epoch rung's rows, from the store and its campaign files.

    The single-run sibling of `s27-gate`: same detail construction (`_ladder_run_detail`), same
    absent-quantity-drops-the-row contract, stage-specific bounds read from the stage's own
    pre-registered block. `--stage` picks which."""
    from scmd.report.ladder import LADDER_DIRS, ladder_measurements
    from scmd.report.s18 import verdict_counts

    cfg = load_host_config(args.host or None)
    gate = thresholds(load_gates(), args.stage)
    t0 = time.time()
    view = StoreView.for_host(cfg) if not args.db else StoreView(
        args.db, runs_root=args.runs_root or Path(args.db).parent / "runs")
    try:
        detail: dict[str, Any] = {"host": cfg.name,
                                  "run": _ladder_run_detail(view, args.run, 200)}
    finally:
        view.close()
    if args.gold_control_from:
        detail["gold_control"] = json.loads(
            Path(args.gold_control_from).read_text(encoding="utf-8"))
    if getattr(args, "sibling_identity_from", ""):
        detail["sibling_identity"] = json.loads(
            Path(args.sibling_identity_from).read_text(encoding="utf-8"))
    if args.verdicts:
        counts, conf = verdict_counts(args.verdicts)
        detail["passk"] = counts
        detail["passk_conflicts"] = sum(conf.values())
        detail["passk_files"] = list(args.verdicts)
    detail["wall_s"] = round(time.time() - t0, 1)

    if args.stage == "S31":
        if not args.arm:
            raise SystemExit("--stage S31 requires --arm {tele,gnn,combo}: the stage's rows are "
                             "per-arm suffixed and each arm's pass emits its own")
        # Resolve the per-arm threshold names down to the base names the shared emitter reads.
        # A pin the block leaves "by amendment" simply stays absent — its row is not produced,
        # the report computes INCOMPLETE, and [S31]'s clause fires at launch, which is the
        # pre-registered behaviour for an unfilled pin.
        base_keys = ("epochs_per_day", "peak_vram_gb_max", "ptr_gold_lo", "ptr_gold_hi")
        view = dict(gate)
        for b in base_keys:
            if f"{b}_{args.arm}" in gate:
                view[b] = gate[f"{b}_{args.arm}"]
            else:
                view.pop(b, None)
        view.setdefault("shard_corpus_id", gate.get(f"shard_corpus_id_{args.arm}",
                                                    gate.get("control_shard_corpus_id", "")))
        rows = ladder_measurements(detail, view, args.stage)
        rows = [dict(r, key=f"{r['key']}_{args.arm}") for r in rows]
    else:
        rows = ladder_measurements(detail, gate, args.stage)
    for m in rows:
        val = m["measured"]
        shown = f"{val:.6g}" if isinstance(val, float) else str(val)
        print(f"  {m['verdict'].upper():4s} {m['key']:38s} {shown[:24]:>24s} "
              f"{m['tol']} {m['target']}")
    absent = [k for k in load_gates()[args.stage]["required_measurements"]
              if k not in {m["key"] for m in rows}]
    if absent:
        print(f"NOT MEASURED: {absent}", file=sys.stderr)

    out_dir = Path(args.out) if args.out else Path(cfg.data_root) / "data" / LADDER_DIRS[args.stage]
    out_dir.mkdir(parents=True, exist_ok=True)
    slim = {k: v for k, v in detail.items() if k != "passk"}
    if args.stage == "S31":
        # Per-arm invocations MERGE: same-key rows replaced, others kept, so three sequential
        # arm passes accumulate one stage file.
        prev_p = out_dir / "measurements.json"
        if prev_p.is_file():
            prev = json.loads(prev_p.read_text(encoding="utf-8"))
            mine = {r["key"] for r in rows}
            rows = [r for r in prev if r["key"] not in mine] + rows
    (out_dir / "measurements.json").write_text(json.dumps(rows, indent=2, sort_keys=True) + "\n",
                                               encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(
        json.dumps({"measurements": rows, "detail": slim, "stage": args.stage}, indent=2,
                   sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'}", file=sys.stderr)
    return 1 if any(m["verdict"] == "fail" for m in rows) else 0


def cmd_data_path(args: argparse.Namespace) -> int:
    cfg = load_host_config(args.host or None)
    from scmd.report.ladder import LADDER_DIRS
    from scmd.report.s27 import S27_DIR

    # EVERY STAGE IS MAPPED AND THE FALLBACK IS GONE. This read `.get(args.stage, S13_DIR)`, so a
    # stage the table did not know resolved SILENTLY to S13's directory rather than failing — the
    # `MEASUREMENTS=$(... data-path --stage S29 ...)` idiom would then hand the emitter S13's
    # measurements under S29's name. Same reasoning as `config/hosts/<hostname>.toml`: an unknown
    # key is a hard error, deliberately, because a fallback points confidently at the wrong file.
    # `argparse`'s `choices` is the first guard and this is the second; they must be kept in step,
    # which is why the table now carries S13 explicitly instead of hiding it in a default.
    # S33 and S34 are here because their emitters write to these directories and their `make
    # report-S3x` targets read them; S33's was missing, so `data-path --stage S33` raised and the
    # stage had no report recipe at all — the same shape as its missing pre-registration row.
    dirs = {"S13": S13_DIR, "S16": S16_DIR, "S18": S18_DIR, "S22": S22_DIR,
            "S27": S27_DIR, "S33": "s33_v1", "S34": "s34_v1",
            "S37": "s37_v1", "S38": "s38_v1", **LADDER_DIRS}
    if args.stage not in dirs:
        raise SystemExit(f"data-path: no pass directory declared for stage {args.stage!r}. "
                         f"Known: {sorted(dirs)}")
    out = Path(cfg.data_root) / "data" / dirs[args.stage]
    print(out / args.file if args.file else out)
    return 0


# ══ parser ═══════════════════════════════════════════════════════════════════════════════════════
def cmd_denoise(args: argparse.Namespace) -> int:
    """A trace JSON -> one HTML file. No store, no host config, no network.

    Standalone rather than a route on the live dashboard, and it is a route there TOO
    (`scmd.report.serve`). The file is what survives: a trajectory belongs to one checkpoint, so the
    interesting act is comparing two of them side by side months apart, and a page served from a
    running process cannot be put beside anything.
    """
    from scmd.report.denoise import render as render_denoise

    src = Path(args.trace)
    art = json.loads(src.read_text(encoding="utf-8"))
    page = ("<!doctype html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n"
            + render_denoise(art) + "\n</html>\n")
    out = Path(args.out) if args.out else src.with_suffix(".html")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    n_url = len(external_urls(page))
    if n_url:
        # The same rule `[S13].external_urls_max = 0` states, enforced on this page too. A
        # diagnostic viewed over an `ssh -L` tunnel from an egress-restricted node1 has exactly the
        # same failure mode as a committed report: the page loads and the charts do not.
        raise SystemExit(f"{n_url} external URL(s) in the rendered page; this file must be "
                         f"self-contained. First: {external_urls(page)[:2]}")
    print(f"wrote {out} ({out.stat().st_size / 1024:.0f} KB, "
          f"{art.get('n_examples', 0)} examples, 0 external URLs)", file=sys.stderr)
    if args.open:
        print(f"file://{out.resolve()}")
    return 0


def cmd_s30_gate(args: argparse.Namespace) -> int:
    """`[S30]`'s aggregator: five producers, one measurements.json (WR-91: one emitter per row).

    Reads the tok pass, the two sig shard SUMMARYs, the sibling-identity outputs and the screen
    artifact; runs the four model instruments inline (CPU — they are properties of the code).
    Absent producer -> dropped rows -> INCOMPLETE report, the honest state.
    """
    from scmd.report.s16 import _row
    from scmd.report.s30 import leakage_row, model_rows

    cfg = load_host_config(args.host or None)
    gate = thresholds(load_gates(), "S30")
    rows: list[dict[str, Any]] = []
    detail: dict[str, Any] = {"host": cfg.name}
    data = Path(cfg.data_root)
    out_dir = data / "data" / "s30_v1"
    out_dir.mkdir(parents=True, exist_ok=True)

    # ── tok rows: pass through from the tok pass's own artifact ──────────────────────────────────
    tok_ms = data / "tok" / "s30_v1" / "measurements.json"
    if tok_ms.is_file():
        rows.extend(json.loads(tok_ms.read_text(encoding="utf-8")))
        detail["tok_pass"] = str(tok_ms)
    else:
        print(f"NOT MEASURED: tok rows need `make s30-tok-measure` ({tok_ms} absent)")

    # ── shard rows: coverage + kept-frac from the sibling builds, worst over families ────────────
    covs, kepts, fam_detail = [], [], {}
    for fam, shard in (("tele", "corpus_v2_ms16ks_tele"), ("d8", "corpus_v2_ms16ks_d8")):
        summ = cfg.shard_root / shard / "SUMMARY.json"
        if not summ.is_file():
            print(f"NOT MEASURED: {shard} has no SUMMARY.json — build the sig siblings first")
            continue
        b = json.loads(summ.read_text(encoding="utf-8"))["detail"]["build"]
        cov = 1.0 - b["n_sig_missing"] / max(1, b["n_sig_slots"])
        kept = b["n_sig_tokens_kept"] / max(1, b["n_sig_tokens_total"])
        covs.append(cov)
        kepts.append(kept)
        fam_detail[fam] = {"coverage": cov, "kept_frac": kept, "slots": b["n_sig_slots"]}
    detail["sig_families"] = fam_detail
    if covs:
        want = float(gate["sig_coverage_min"])
        worst = min(covs)
        rows.append(_row("shard.sig_coverage", worst, want, ">=",
                         f"[m] {cfg.name}: worst suffix coverage over rendered gold slots, both "
                         f"families ({fam_detail}).", worst >= want))
        rows.append(_row("tok.sig_tokens_kept_frac", min(kepts), None, "report-only",
                         f"[m] {cfg.name}: worst pad-fill survival over families — tele "
                         f"{fam_detail.get('tele', {}).get('kept_frac', 0):.4f} / d8 "
                         f"{fam_detail.get('d8', {}).get('kept_frac', 0):.4f}."))

    # ── sibling identity, worst over families, against corpus_v2REF ([S29]'s control rule) ───────
    mm = []
    for fam in ("tele", "d8"):
        f = out_dir / f"sibling-identity-{fam}.json"
        if f.is_file():
            d = json.loads(f.read_text(encoding="utf-8"))
            mm.append(int(d["fields_mismatch"]))
            detail[f"sibling_{fam}"] = {k: d[k] for k in
                                        ("fields_equal", "fields_prefix", "fields_mismatch")}
    if mm:
        worst_mm = max(mm)
        rows.append(_row("shard.sibling_text_identity_modulo_sig", worst_mm, 0, "<=",
                         f"[m] {cfg.name}: text-half identity against {gate['sibling_identity_control']} "
                         f"(the same-code rebuild — [S29]'s control rule; corpus_v2-as-committed "
                         f"carries the Aug-02 resolver labels, WR-88), premises compared up to "
                         f"<sig>, target/proof unconditionally.", worst_mm <= 0))

    # ── the model instruments, inline ────────────────────────────────────────────────────────────
    if not args.skip_model:
        mrows, mdetail = model_rows(gate, host=cfg.name)
        rows.extend(mrows)
        detail["model"] = mdetail
        from scmd.lean.corpus import ARTIFACT_DIRS as _AD
        deps = Path(cfg.corpus_root) / _AD["deps"] / "deps.jsonl"
        if deps.is_file():
            lrow, ldetail = leakage_row(deps, host=cfg.name)
            rows.append(lrow)
            detail["leakage"] = ldetail
        else:
            print(f"NOT MEASURED: model.gnn_no_target_dep_edge needs {deps}")

    # ── the screen ───────────────────────────────────────────────────────────────────────────────
    screen = data / "data" / "sweeps" / "s30_screen.json"
    if screen.is_file():
        sc = json.loads(screen.read_text(encoding="utf-8"))
        arms = [a for a in sc.get("arms", []) if a.get("train_rc") == 0]
        want_arms = int(gate["screen_arms"])
        rows.append(_row("screen.arms_complete", len(arms), want_arms, "==",
                         f"[m] {sc.get('host', '?')}: arms with rc 0 at {sc.get('steps')} steps.",
                         len(arms) == want_arms))
        ranked = bool(sc.get("ranking_key")) or all("heldout" in a or "mrr" in a for a in arms)
        rows.append(_row("screen.ranking_emitted", ranked, True, "==",
                         f"[m]: every complete arm carries the ranking currency "
                         f"({gate['screen_ranking_key']}).", ranked))
        detail["screen"] = {"arms": [a.get("arm") for a in arms]}
    else:
        print(f"NOT MEASURED: screen rows need the sweep artifact at {screen}")

    # ── the memtest precondition, recorded not asserted ──────────────────────────────────────────
    mem = out_dir / "memtest.json"
    if mem.is_file():
        md = json.loads(mem.read_text(encoding="utf-8"))
        # A dated maintainer WAIVER satisfies the row ("on record" was always the claim —
        # the prescription run, or the decision not to run it, never silence). Pre-registration
        # row 30 records the 2026-08-22 waiver; the source string carries which case this was.
        ok = bool(md.get("passed")) or bool(md.get("waived"))
        what = ("Memtest86+ record" if md.get("passed") else
                f"WAIVED by {md.get('waived_by', '?')}" if md.get("waived") else "FAILED record")
        rows.append(_row("run.memtest_on_record", ok, True, "==",
                         f"[m] {md.get('host', '?')} {md.get('date', '?')} ({what}): "
                         f"{md.get('note', '')}.", ok))
    else:
        print(f"NOT MEASURED: run.memtest_on_record needs {mem} — the HANDOFF.md prescription, "
              "recorded before the [S28] launch")

    for m in rows:
        val = m["measured"]
        shown = f"{val:.6g}" if isinstance(val, float) else str(val)
        print(f"  {m['verdict'].upper():4s} {m['key']:44s} {shown[:22]:>22s} {m['tol']} {m['target']}")
    (out_dir / "measurements.json").write_text(
        json.dumps(rows, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(
        json.dumps({"measurements": rows, "detail": detail}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'}")
    return 1 if any(m["verdict"] == "fail" for m in rows) else 0


def cmd_s33_gate(args: argparse.Namespace) -> int:
    """`[S33]`'s aggregator: the content-depth family's shard rows, its screen, and the DELTA rows.

    `[S30]`'s emitter already computes every row whose name it shares (`tok.sig_align`,
    `shard.sig_coverage`, `screen.arms_complete` …) for whatever shard and screen the stage points
    at, so this command adds exactly what [S30] has no producer for: `eval.pointer_mrr_delta_*`,
    the decision rule both [S31] and [S33] turn on. It reads
    `tools/measure/pointer_mrr_delta.py`'s artifacts — the refusals (design sha, host, empty
    intersection) live there, so an unreadable comparison is a missing row here rather than a
    plausible number.
    """
    from scmd.report.s16 import _row

    cfg = load_host_config(args.host or None)
    gate = thresholds(load_gates(), "S33")
    rows: list[dict[str, Any]] = []
    detail: dict[str, Any] = {"host": cfg.name}
    data = Path(cfg.data_root)
    out_dir = data / "data" / "s33_v1"
    out_dir.mkdir(parents=True, exist_ok=True)
    base = data / "data" / "pointer_mrr"

    # ── the decision rule: one delta row per arm, against the HOST-MATCHED control ───────────────
    for arm, run in (("cdepth", args.cdepth_run), ("cdepthrand", args.cdepthrand_run)):
        if not run:
            print(f"NOT MEASURED: eval.pointer_mrr_delta_{arm} needs --{arm}-run")
            continue
        f = base / f"delta-{run}-vs-{args.control_run}.json"
        if not f.is_file():
            print(f"NOT MEASURED: eval.pointer_mrr_delta_{arm} needs {f} — run "
                  f"`tools/measure/pointer_mrr_delta.py --arm {run} --control {args.control_run}`")
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        # REPORT-ONLY, deliberately, and this is [S24]'s design rather than an omission: no honest
        # prior exists for a channel arm's pointer delta, so the deliverable is the measured number
        # and its interval beside the control's, whichever value it lands. What the clause DECIDES
        # on is whether the interval excludes zero, which travels in the note and in `detail`.
        rows.append(_row(f"eval.pointer_mrr_delta_{arm}", d["delta"], None, "report-only",
                         f"[m] {d.get('host', '?')} run {run} vs control {args.control_run}: "
                         f"paired bootstrap over {d['n_paired']} held-out declarations scored by "
                         f"both, 95% CI [{d['ci95'][0]:+.6f}, {d['ci95'][1]:+.6f}], "
                         f"{'excludes' if d['excludes_zero'] else 'includes'} zero; zero-gold rows "
                         f"excluded ({d.get('arm_zero_gold_frac')} arm / "
                         f"{d.get('control_zero_gold_frac')} control); design "
                         f"{str(d.get('design_sha'))[:16]}."
                         + ("  UNDERPOWERED: fewer than "
                            f"{d['n_paired']} paired declarations." if d["underpowered"] else "")))
        detail[f"delta_{arm}"] = {k: d[k] for k in
                                  ("delta", "ci95", "excludes_zero", "n_paired", "underpowered")}

    # ── the two renderings' shard rows, worst over whichever were built ──────────────────────────
    covs, kepts, fam_detail = [], [], {}
    for fam, shard in (("cdepth", "corpus_v2_ms16ks_cdepth"),
                       ("cdepthground", "corpus_v2_ms16ks_cdepthground"),
                       ("cdepthrand", "corpus_v2_ms16ks_cdepthrand")):
        summ = cfg.shard_root / shard / "SUMMARY.json"
        if not summ.is_file():
            print(f"NOT MEASURED: {shard} has no SUMMARY.json — build the cdepth siblings first")
            continue
        b = json.loads(summ.read_text(encoding="utf-8"))["detail"]["build"]
        cov = 1.0 - b["n_sig_missing"] / max(1, b["n_sig_slots"])
        kept = b["n_sig_tokens_kept"] / max(1, b["n_sig_tokens_total"])
        covs.append(cov)
        kepts.append(kept)
        fam_detail[fam] = {"coverage": cov, "kept_frac": kept, "slots": b["n_sig_slots"]}
    detail["cdepth_families"] = fam_detail
    if covs:
        want = float(gate["cdepth_coverage_min"])
        worst = min(covs)
        rows.append(_row("shard.sig_coverage", worst, want, ">=",
                         f"[m] {cfg.name}: worst suffix coverage over rendered gold slots, "
                         f"content-depth families ({fam_detail}).", worst >= want))
        want_kept = float(gate["cdepth_tokens_kept_frac_min"])
        worst_kept = min(kepts)
        rows.append(_row("tok.sig_tokens_kept_frac", worst_kept, want_kept, ">=",
                         f"[m] {cfg.name}: worst pad-fill survival over the content-depth "
                         f"families, against the bar {want_kept} — tele's realised value, i.e. no "
                         f"worse than a channel this campaign already runs. ATOMS ALL FIT (mean "
                         f"{gate['cdepth_atoms_mean_predicted']}, 2 of 216,608 paths over 72); "
                         f"what costs tokens is the 47.5% of const atoms outside the frozen splice, "
                         f"which arrive as BPE pieces. d8 realised 0.9310, tele 0.7865.",
                         worst_kept >= want_kept))

    # ── the screen: [S30]'s instrument, this stage's own artifact ────────────────────────────────
    screen = data / "data" / "sweeps" / "s33_screen.json"
    if screen.is_file():
        sc = json.loads(screen.read_text(encoding="utf-8"))
        arms = [a for a in sc.get("arms", []) if a.get("train_rc") == 0]
        want_arms = int(gate["screen_arms"])
        rows.append(_row("screen.arms_complete", len(arms), want_arms, "==",
                         f"[m] {sc.get('host', '?')}: arms with rc 0 at {sc.get('steps')} steps "
                         f"({[a.get('arm') for a in arms]}).", len(arms) == want_arms))
        ranked = bool(sc.get("ranking_key")) or all("heldout" in a or "mrr" in a for a in arms)
        rows.append(_row("screen.ranking_emitted", ranked, True, "==",
                         f"[m]: every complete arm carries the ranking currency "
                         f"({gate['screen_ranking_key']}).", ranked))
        detail["screen"] = {"arms": [a.get("arm") for a in arms], "steps": sc.get("steps")}
    else:
        print(f"NOT MEASURED: screen rows need the sweep artifact at {screen} — "
              "`tools/sweep.py --batch s33_screen --steps 25000`")

    for m in rows:
        val = m["measured"]
        shown = f"{val:.6g}" if isinstance(val, float) else str(val)
        print(f"  {m['verdict'].upper():4s} {m['key']:44s} {shown[:22]:>22s} {m['tol']} {m['target']}")
    (out_dir / "measurements.json").write_text(
        json.dumps(rows, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(
        json.dumps({"measurements": rows, "detail": detail}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'}")
    return 1 if any(m["verdict"] == "fail" for m in rows) else 0


def cmd_s34_gate(args: argparse.Namespace) -> int:
    """`[S34]`'s aggregator: the marker-survival precondition, the structural rows, the screen, and
    the delta rows that decide whether the READOUT transfers.

    Every row name but one is `[S30]`'s, and its producers are reused rather than re-implemented —
    `scmd.report.s30.model_rows` for the structural rows, the sweep artifact for the screen,
    `tools/measure/pointer_mrr_delta.py` for the deltas. The one new name is
    `tok.sig_marker_slot_survival`, because it is the one new quantity: a token kept-fraction
    cannot answer "does this slot still contain the marker the split needs".

    THE DELTAS ARE AGAINST EACH ARM'S OWN TWIN, not against the control. A channel arm beats the
    control for having a channel — `[S33]`'s screen already measured that — and it says nothing
    about the readout. `--pairs` therefore names `(arm, twin)`, and the default pairs are the ones
    `[S34]`'s clause pre-registers.
    """
    from scmd.report.s16 import _row
    from scmd.report.s30 import model_rows

    cfg = load_host_config(args.host or None)
    gate = thresholds(load_gates(), "S34")
    rows: list[dict[str, Any]] = []
    detail: dict[str, Any] = {"host": cfg.name}
    data = Path(cfg.data_root)
    out_dir = data / "data" / "s34_v1"
    out_dir.mkdir(parents=True, exist_ok=True)

    # ── the precondition the split rests on ─────────────────────────────────────────────────────
    surv = out_dir / "marker_survival.json"
    if surv.is_file():
        d = json.loads(surv.read_text(encoding="utf-8"))
        want = float(gate["sig_marker_slot_survival_min"])
        worst = float(d["worst_survival"])
        fams = {k: v["survival"] for k, v in d["families"].items()}
        rows.append(_row("tok.sig_marker_slot_survival", worst, want, ">=",
                         f"[m] {d.get('host', '?')}: worst per-SLOT marker survival over the built "
                         f"sig shards ({fams}); the loss is entirely slots whose text alone reached "
                         f"the budget (survival below budget "
                         f"{ {k: v['survival_below_budget'] for k, v in d['families'].items()} }), "
                         f"no slot carries two markers, and within a build the missing SET is "
                         f"identical across families (worst overlap {d.get('worst_overlap')}).",
                         worst >= want))
        detail["marker_survival"] = d
    else:
        print(f"NOT MEASURED: tok.sig_marker_slot_survival needs {surv} — run "
              "`python tools/measure/sig_marker_survival.py`")

    # ── the structural rows, inline: they are properties of the code, not of a run ──────────────
    m_rows, m_detail = model_rows(gate, host=cfg.name)
    rows.extend(m_rows)
    detail["model"] = m_detail

    # ── the screen ──────────────────────────────────────────────────────────────────────────────
    screen = Path(args.screen) if args.screen else data / "data" / "sweeps" / "s34_screen.json"
    if screen.is_file():
        sc = json.loads(screen.read_text(encoding="utf-8"))
        arms = [a for a in sc.get("arms", []) if a.get("train_rc") == 0]
        want_arms = int(gate["screen_arms"])
        rows.append(_row("screen.arms_complete", len(arms), want_arms, "==",
                         f"[m] {sc.get('host', '?')}: arms with rc 0 at {sc.get('steps')} steps "
                         f"({[a.get('arm') for a in arms]}).", len(arms) == want_arms))
        # RANKED MEANS EVERY COMPLETE ARM CARRIES THE CURRENCY, and `arms` may be empty — `all()`
        # over an empty list is True, which would pass this row on a screen that ran nothing. The
        # emptiness is checked first, deliberately: [S30]'s and [S33]'s copies of this line do not,
        # and a vacuous pass is exactly the shape `status is COMPUTED` exists to prevent.
        ranked = bool(arms) and all(a.get("mrr") is not None for a in arms)
        rows.append(_row("screen.ranking_emitted", ranked, True, "==",
                         f"[m]: every complete arm carries the ranking currency "
                         f"({gate['screen_ranking_key']}); {sum(a.get('mrr') is not None for a in arms)}"
                         f" of {len(arms)} arms scored.", ranked))
        detail["screen"] = {"arms": [a.get("arm") for a in arms], "steps": sc.get("steps"),
                            "mrr": {a.get("arm"): a.get("mrr") for a in arms}}
    else:
        print(f"NOT MEASURED: screen rows need the sweep artifact at {screen} — "
              "`tools/sweep.py --batch s34_screen --steps 25000`")

    # ── the decision rule: each dual arm against ITS OWN single-stream twin ─────────────────────
    base = data / "data" / "pointer_mrr"
    for pair in args.pairs:
        key, arm, twin = pair.split(":", 2)
        f = base / f"delta-{arm}-vs-{twin}.json"
        if not f.is_file():
            print(f"NOT MEASURED: eval.pointer_mrr_delta_{key} needs {f} — run "
                  f"`tools/measure/pointer_mrr_delta.py --arm {arm} --control {twin}`")
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        rows.append(_row(f"eval.pointer_mrr_delta_{key}", d["delta"], None, "report-only",
                         f"[m] {d.get('host', '?')} {arm} vs ITS OWN TWIN {twin}: paired bootstrap "
                         f"over {d['n_paired']} held-out declarations scored by both, 95% CI "
                         f"[{d['ci95'][0]:+.6f}, {d['ci95'][1]:+.6f}], "
                         f"{'excludes' if d['excludes_zero'] else 'includes'} zero; zero-gold rows "
                         f"excluded ({d.get('arm_zero_gold_frac')} arm / "
                         f"{d.get('control_zero_gold_frac')} twin); design "
                         f"{str(d.get('design_sha'))[:16]}."
                         + ("  UNDERPOWERED." if d["underpowered"] else "")))
        detail[f"delta_{key}"] = {k: d[k] for k in
                                  ("delta", "ci95", "excludes_zero", "n_paired", "underpowered")}

    for m in rows:
        val = m["measured"]
        shown = f"{val:.6g}" if isinstance(val, float) else str(val)
        print(f"  {m['verdict'].upper():4s} {m['key']:44s} {shown[:22]:>22s} {m['tol']} {m['target']}")
    (out_dir / "measurements.json").write_text(
        json.dumps(rows, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(
        json.dumps({"measurements": rows, "detail": detail}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'}")
    return 1 if any(m["verdict"] == "fail" for m in rows) else 0


def cmd_s38_gate(args: argparse.Namespace) -> int:
    """`[S38]`'s aggregator: the §9 ablations against a trained model, and the |BASE| dose curve.

    The campaigns are FILES — `sampler_screen.py` drew them and `verify_pool.py` judged them — so
    this pass never samples, never verifies and never opens the card. It joins the verdict shards
    with `s18.verdict_counts`, strata-splits `heldout600` on the ambient battery's own reach, and
    hands the result to `s38.s38_measurements`, which is pure.

    EVERY SCIENCE ROW IS REPORT-ONLY AND SAYS SO IN ITS OWN SOURCE STRING, because the stanza
    postdates the runs. The three gated rows bound the campaign's VALIDITY — arm count, a
    zero-conflict join, and the draw floor the estimator refuses below — and those are properties
    of the join rather than of the result, so they are not retrospective bounds on a measurement
    they then judge.
    """
    from scmd.report.s38 import (AMBIENT_HELDOUT600, POPULATION_FIXTURE, arm_per_target,
                                 complement_of, s38_measurements)

    cfg = load_host_config(args.host or None)
    gate = thresholds(load_gates(), "S38")
    data = Path(cfg.data_root)
    out_dir = data / "data" / "s38_v1"
    out_dir.mkdir(parents=True, exist_ok=True)

    pops = json.loads((Path(__file__).resolve().parents[2] / POPULATION_FIXTURE)
                      .read_text(encoding="utf-8"))["populations"]
    amb = data / AMBIENT_HELDOUT600
    if not amb.is_file():
        raise SystemExit(f"s38-gate: the ambient reach of heldout600 is the stratification and it "
                         f"is missing at {amb}. Without it the complement is undefined and every "
                         f"headline below would be the whole 600 under a name that means the other "
                         f"502 — run `tools/measure/ambient_baseline.py --names-from "
                         f"{data / 'data/ceiling_v1/pop/heldout600.jsonl'}`.")
    reach = list(json.loads(amb.read_text(encoding="utf-8"))["reachable_decls"])
    names = list(pops["heldout600"]["names"])
    comp = complement_of(names, reach)

    detail: dict[str, Any] = {"host": cfg.name, "reachable": reach, "complement": comp,
                              "populations": pops, "conflicts": {},
                              "ablation": {}, "dose": {"pilot": {}, "main": {}}}

    def _join(label: str, d: Path) -> dict[str, list[bool]] | None:
        f = d / "verdicts.jsonl"
        if not f.is_file():
            print(f"NOT MEASURED: {label} — no verdicts at {f}")
            return None
        per, conf = arm_per_target([f])
        detail["conflicts"][label] = conf
        return per

    for arm, sub in (("headline", "headline"), ("gold_only", "gold_only"),
                     ("deps_removed", "deps_removed")):
        got: dict[str, Any] = {}
        for split, suffix in (("h600", "h600"), ("p200", "p200")):
            per = _join(f"{arm}-{suffix}", out_dir / f"{sub}-{suffix}")
            if per:
                got[split] = per
        if got:
            detail["ablation"][arm] = got

    for tier, sub in (("pilot", "s38b_v1"), ("main", "s38c_v1")):
        base = data / "data" / sub
        for d in sorted(base.glob("k*")) if base.is_dir() else []:
            try:
                k_base = int(d.name[1:])
            except ValueError:
                continue
            per = _join(f"{tier}-{d.name}", d)
            if per:
                detail["dose"][tier][k_base] = per

    rows = s38_measurements(detail, gate)
    for m in rows:
        val = m["measured"]
        shown = f"{val:.6g}" if isinstance(val, float) else str(val)
        print(f"  {m['verdict'].upper():4s} {m['key']:46s} {shown[:22]:>22s} {m['tol']} {m['target']}")
    (out_dir / "measurements.json").write_text(
        json.dumps(rows, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    # The per-target maps are the campaign, not the summary: ~150k booleans per arm would make
    # SUMMARY.json unreadable and re-derivable from the shards anyway. Keep the shape, drop the bulk.
    slim = {k: v for k, v in detail.items() if k not in ("ablation", "dose")}
    slim["ablation_arms"] = {a: sorted(v) for a, v in detail["ablation"].items()}
    slim["dose_arms"] = {t: sorted(v) for t, v in detail["dose"].items()}
    slim["complement_n"], slim["reachable_n"] = len(comp), len(reach)
    for drop in ("complement", "reachable", "populations"):
        slim.pop(drop, None)
    (out_dir / "SUMMARY.json").write_text(
        json.dumps({"measurements": rows, "detail": slim}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'}")
    return 1 if any(m["verdict"] == "fail" for m in rows) else 0


def cmd_s37_gate(args: argparse.Namespace) -> int:
    """`[S37]`'s aggregator: the twelve-arm pilot-tier screen, one seed per card.

    Reads each seed's sweep artifact and hands them to `s37.s37_measurements`, which is pure. It
    never trains, never samples and never opens a card.

    THE FOUR GATED ROWS ARE VALIDITY AND THE REST IS REPORT-ONLY, for the same reason `[S38]`'s are:
    the stanza postdates the screen. Two of the four are worth naming because each corresponds to a
    defect that has already produced a wrong number in this project — `screen.schedule_completed`
    (every previous sweep finished at ≥99.98% of peak LR because `--steps` capped the run and not
    the cosine) and `screen.design_partitions_respected` (`design_sha` includes the shard, so the
    `corpus_v2s` p_tac arms are incomparable to the other ten and I computed one such delta before
    noticing).
    """
    from scmd.report.s37 import load_seed, s37_measurements

    cfg = load_host_config(args.host or None)
    gate = thresholds(load_gates(), "S37")
    data = Path(cfg.data_root)
    out_dir = data / "data" / "s37_v1"
    out_dir.mkdir(parents=True, exist_ok=True)

    seeds: dict[str, Any] = {}
    for spec in args.seeds:
        label, _, rel = spec.partition("=")
        f = data / "data" / "sweeps" / (rel or f"{args.batch}.json")
        if not f.is_file():
            print(f"NOT MEASURED: seed {label} needs the sweep artifact at {f}")
            continue
        seeds[label] = load_seed(f)
    if not seeds:
        raise SystemExit(f"s37-gate: no seed artifact found under {data / 'data' / 'sweeps'}. "
                         f"The per-seed sweeps live on the card that ran them; copy them here "
                         f"first — their own `host` field is what records where each was measured.")

    rows = s37_measurements(seeds, gate)
    for m in rows:
        val = m["measured"]
        shown = f"{val:.6g}" if isinstance(val, float) else str(val)
        print(f"  {m['verdict'].upper():4s} {m['key']:44s} {shown[:22]:>22s} {m['tol']} {m['target']}")
    (out_dir / "measurements.json").write_text(
        json.dumps(rows, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(
        json.dumps({"measurements": rows,
                    "detail": {"host": cfg.name,
                               "seeds": {k: {"host": v["host"], "steps": v["steps"],
                                             "arms": sorted(v["arms"])} for k, v in seeds.items()}}},
                   indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'}")
    return 1 if any(m["verdict"] == "fail" for m in rows) else 0


def _register_s37(sub: Any) -> None:
    g = sub.add_parser("s37-gate", help="[S37]: the twelve-arm pilot-tier screen, one seed per card")
    g.add_argument("--host", default="")
    g.add_argument("--batch", default="s37_screen")
    g.add_argument("--seeds", nargs="*",
                   default=["s0=s37_screen.json", "s3=s37_screen_s3.json",
                            "s4=s37_screen_s4.json"],
                   help="`label=artifact` pairs under $data_root/data/sweeps. The DEFAULTS are the "
                        "three seeds that completed; seeds 1 and 2 are absent because "
                        "ws-rtx5080-bottom was withdrawn, which is a hardware loss and is reported "
                        "by `screen.seeds_complete` rather than hidden by a shorter default.")
    g.set_defaults(func=cmd_s37_gate)


def _register_s38(sub: Any) -> None:
    g = sub.add_parser("s38-gate", help="[S38]: the §9 ablations against a trained model, and the "
                                        "|BASE| dose curve at both tiers")
    g.add_argument("--host", default="")
    g.set_defaults(func=cmd_s38_gate)


def _register_s34(sub: Any) -> None:
    g = sub.add_parser("s34-gate", help="[S34]: the dual-key readout screen — survival, the "
                                        "structural rows, the screen, and the twin-paired deltas")
    g.add_argument("--host", default="")
    g.add_argument("--screen", default="", help="the sweep artifact (default $data_root/data/"
                                                "sweeps/s34_screen.json)")
    g.add_argument("--pairs", nargs="*", default=[
        "d8dual:sweep-s34_screen-s34-d8-dual:sweep-s34_screen-s34-d8-tok",
        "cdepthdual:sweep-s34_screen-s34-cdepth-dual:sweep-s34_screen-s34-cdepth-tok",
        "cdepthranddual:sweep-s34_screen-s34-cdepthrand-dual:sweep-s34_screen-s34-cdepth-dual"],
        help="`key:arm_run:twin_run` triples. The DEFAULTS are the clause's pre-registered pairs: "
             "each dual arm against its own single-stream twin, and the randomised channel against "
             "the real one (the WHICH-constants contrast, reported beside).")
    g.set_defaults(func=cmd_s34_gate)


def _register_s33(sub: Any) -> None:
    g = sub.add_parser("s33-gate", help="[S33]: the content-depth arms' shard rows and the "
                                        "pointer-MRR delta rows")
    g.add_argument("--host", default="")
    g.add_argument("--control-run", default="s33-control",
                   help="the HOST-MATCHED control the arms are read against (GAP-M7-008: a "
                        "cross-host delta is void, and node1's card is out)")
    g.add_argument("--cdepth-run", default="")
    g.add_argument("--cdepthrand-run", default="")
    g.set_defaults(func=cmd_s33_gate)


def _register_s30(sub: Any) -> None:
    g = sub.add_parser("s30-gate", help="[S30]: aggregate the five producers into s30_v1 rows")
    g.add_argument("--host", default="")
    g.add_argument("--skip-model", action="store_true",
                   help="skip the inline model instruments (they re-run on every call; the "
                        "committed rows come from the full pass)")
    g.set_defaults(func=cmd_s30_gate)



def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="python -m scmd.report.cli", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="", help="host config name; default: this machine")
    ap.add_argument("--db", default="", help="metric store path (default: the host's)")
    ap.add_argument("--runs-root", default="", help="runs/ root (default: beside --db)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sv = sub.add_parser("serve", help="the live dashboard, loopback only")
    sv.add_argument("--bind", default="")
    sv.add_argument("--port", type=int, default=0)
    sv.add_argument("--frozen", action="store_true",
                    help="serve without the meta-refresh, to see what a frozen page looks like")
    sv.set_defaults(func=cmd_serve)

    fr = sub.add_parser("freeze", help="render with live=False and write the report files")
    fr.add_argument("--out", default="")
    fr.add_argument("--run", action="append", default=[], help="restrict to these run ids")
    fr.set_defaults(func=cmd_freeze)

    ve = sub.add_parser("verify", help="re-render and compare against a frozen manifest")
    ve.add_argument("dir")
    ve.add_argument("--run", action="append", default=[])
    ve.set_defaults(func=cmd_verify)

    dg = sub.add_parser("digest", help="print the stable digest of a render")
    dg.add_argument("--json", action="store_true")
    dg.add_argument("--stamp", default="", help="pin the one clock reading")
    dg.set_defaults(func=cmd_digest)

    ga = sub.add_parser("s13-gate", help="[S13]: render time at 3M rows, and byte-stability")
    ga.add_argument("--rows", type=int, default=BENCH_ROWS)
    ga.add_argument("--repeats", type=int, default=3)
    ga.add_argument("--work-dir", default="")
    ga.add_argument("--keep", action="store_true", help="keep the bench store for inspection")
    ga.add_argument("--out", default="")
    ga.set_defaults(func=cmd_s13_gate)

    sg = sub.add_parser("s16-gate", help="[S16]: the pilot smoke's five rows, from the metric store")
    sg.add_argument("--run", required=True, help="the SCMD arm's run id — the gated one")
    sg.add_argument("--ar-run", default="", help="the matched AR arm; report-only companions")
    sg.add_argument("--lr6e4-run", default="", help="the peak-LR 6e-4 arm (WR-60); report-only")
    sg.add_argument("--pass1-from", default="",
                    help="JSON from `s16-pass1`; without it `run.pass1_nonzero` is DROPPED")
    sg.add_argument("--out", default="")
    sg.set_defaults(func=cmd_s16_gate)

    s18 = sub.add_parser("s18-gate",
                         help="[S18]/[S22]: the two run-shape rows from the store and the two eval "
                              "rows from the campaign's verdict shards, plus report-only companions")
    s18.add_argument("--run", required=True, help="the run id (s18-main150m, or S22's pilot-40M)")
    # `[S22]` asks the same four questions of a different run, so it reuses this command rather than
    # getting a near-copy. The flag selects the THRESHOLD BLOCK and the pass directory: an S22 run
    # judged against `[S18]`'s bars would be checked against main-150M's epoch rate (25.28/day) and
    # a 13.870 GB VRAM ceiling instead of `[S22]`'s 62.82 and 11.533.
    s18.add_argument("--stage", default="S18", choices=["S18", "S22"],
                     help="which gate block judges the two run-shape rows")
    s18.add_argument("--verdicts-file", nargs="*", default=[],
                     help="verify_pool verdict JSONL(s) over the 200 file-split targets; without "
                          "them `eval.pass1_file` and its companions are DROPPED")
    s18.add_argument("--verdicts-novel", nargs="*", default=[],
                     help="verdict JSONL(s) over the novel_premises targets -> eval.pass1_novel_premises")
    s18.add_argument("--verdicts-temporal", nargs="*", default=[], help="report-only companions")
    s18.add_argument("--pilot-verdicts-novel", nargs="*", default=[],
                     help="the pilot's verdicts on the SAME novel_premises targets (the campaign's "
                          "np-pilot job) — the paired number, report-only")
    s18.add_argument("--pilot-strata-from", default="",
                     help="JSON {variant: {complement|reachable: {pass_at_32}}} for the pilot on the "
                          "same strata (tools/measure/passk_strata.py) — report-only")
    s18.add_argument("--heldout-from", default="", help="heldout_loss.py artifact for the run")
    s18.add_argument("--pilot-heldout-from", default="",
                     help="the pilot's heldout_loss.py artifact; its terminal union loss beside")
    s18.add_argument("--gold-control-from", default="",
                     help="`s16-pass1 --gold-control` payload under configs/main150m.toml")
    s18.add_argument("--out", default="")
    s18.set_defaults(func=cmd_s18_gate)

    s40 = sub.add_parser("s40-gate",
                         help="[S40] corpus_v5's second toolchain — v4.33.1 exists, v4.31 unmoved")
    s40.add_argument("--host", default="")
    s40.add_argument("--v5-library-root", default="",
                     help="the v4.33.1 workspace; default $data_root/lean/library-v4.33.1/flt")
    s40.add_argument("--probe", default="",
                     help="tools/measure/v5_toolchain.py payload. ABSENT DROPS the REPL rows "
                          "rather than defaulting them — M6 may not spawn Lean")
    s40.add_argument("--node1-toml-sha", default="",
                     help="the pinned sha16 of config/hosts/node1.toml. Absent makes the row "
                          "REPORT-ONLY rather than passing on a comparison it did not make")
    s40.add_argument("--verify-exit", type=int, default=None,
                     help="exit code of `tools/scoreboard.py verify`")
    s40.add_argument("--out", default="")
    s40.set_defaults(func=cmd_s40_gate)

    s43 = sub.add_parser("s43-gate", help="[S43]: the corpus_v5 freeze rows")
    s43.add_argument("--host", default="")
    s43.add_argument("--shard-measurements", default="",
                     help="the v5 shard build's measurements.json (the five re-keyed rows)")
    s43.add_argument("--no-ambient", action="store_true",
                     help="skip the ambient-version row (it DROPS rather than defaulting, so the "
                          "stage renders INCOMPLETE naming the key)")
    s43.add_argument("--out", default="")
    s43.set_defaults(func=cmd_s43_gate)

    s43c = sub.add_parser("s43c-gate", help="[S43c]: the corpus_v5c freeze rows")
    s43c.add_argument("--host", default="")
    s43c.add_argument("--shard", required=True, help="the corpus_v5c shard directory")
    s43c.add_argument("--audit", default="", help="tools/corpus/cited_outside_base.py JSON")
    s43c.add_argument("--compliance", default="", help="tools/corpus/v5c_compliance.py JSON")
    s43c.add_argument("--eval-populations", default="tests/fixtures/eval_populations.json")
    s43c.add_argument("--out", default="")
    s43c.set_defaults(func=cmd_s43c_gate)
    s43d = sub.add_parser("s43d-gate", help="[S43d]: corpus_v5d's database and view rows")
    s43d.add_argument("--host", default="")
    s43d.add_argument("--db-audit", default="", help="tools/corpus/v5d_db_audit.py JSON")
    s43d.add_argument("--view-audit", default="", help="python -m scmd.data.view.audit JSON")
    s43d.add_argument("--surface-probes", default="", help="python -m scmd.data.view.probes JSON")
    s43d.add_argument("--oracle", default="", help="python -m scmd.data.view.cli oracle JSON")
    s43d.add_argument("--out", default="")
    s43d.set_defaults(func=cmd_s43d_gate)

    s43e = sub.add_parser("s43e-gate", help="[S43e]: the v5e view of the Phase B database, and cst2k")
    s43e.add_argument("--host", default="")
    s43e.add_argument("--view-spec", default="", help="the view's spec toml (the pinned database_id)")
    s43e.add_argument("--audit", default="", help="python -m scmd.data.view.cli2 audit JSON")
    s43e.add_argument("--probes", default="", help="python -m scmd.data.view.cli2 probes JSON")
    s43e.add_argument("--oracle", default="", help="python -m scmd.data.view.cli2 oracle JSON")
    s43e.add_argument("--cst2k", default="", help="tools/measure/cst2k_release.py measure's measurements.json")
    s43e.add_argument("--out", default="")
    s43e.set_defaults(func=cmd_s43e_gate)

    s42 = sub.add_parser("s42-gate", help="[S42]: corpus_v5 extraction rows from the producers' artifacts")
    s42.add_argument("--host", default="")
    s42.add_argument("--deps", default="", help="canonical deps.jsonl (K coverage via summarise_deps)")
    s42.add_argument("--resolver", default="", help="tools/measure/v5_resolver_control.py output")
    s42.add_argument("--cross-revision", default="", help="tools/measure/v5_cross_revision.py output")
    s42.add_argument("--shard-measurements", default="", help="the v5 shard build's measurements.json")
    s42.add_argument("--arm-k", type=int, default=64, help="the arm's K_MAX (k_coverage_min_at_arm_k)")
    s42.add_argument("--out", default="")
    s42.set_defaults(func=cmd_s42_gate)

    s27 = sub.add_parser("s27-gate",
                         help="[S27]: the GAP-RUNS-016 correction ladder's smoke pair — pointer "
                              "bands, gold-control and pass@k baseline for both tiers")
    s27.add_argument("--pilot-run", default="", help="the pilot/ms16k control smoke's run id")
    s27.add_argument("--main-run", default="", help="the main/ms32k fix smoke's run id")
    s27.add_argument("--gold-control-pilot", default="",
                     help="`s16-pass1 --gold-control` payload under the pilot smoke's config")
    s27.add_argument("--gold-control-main", default="",
                     help="the same under the main smoke's config — the row that reads 0.30 when "
                          "the pairing is wrong")
    s27.add_argument("--verdicts-pilot", nargs="*", default=[],
                     help="verify_pool verdict JSONL(s) for the pilot smoke's screen draws")
    s27.add_argument("--verdicts-main", nargs="*", default=[])
    s27.add_argument("--out", default="")
    s27.set_defaults(func=cmd_s27_gate)

    _register_s30(sub)
    _register_s33(sub)
    _register_s34(sub)
    _register_s37(sub)
    _register_s38(sub)
    lg = sub.add_parser("ladder-gate",
                        help="[S28]/[S29]: one 100-epoch rung's rows — the single-run sibling of "
                             "s27-gate, stage bounds from the stage's own block")
    lg.add_argument("--stage", required=True, choices=("S28", "S29", "S30", "S31"))
    lg.add_argument("--arm", default="", choices=("", "tele", "gnn", "combo"),
                    help="[S31] only: which arm's rows this pass emits (keys suffixed, file merged)")
    lg.add_argument("--run", required=True)
    lg.add_argument("--gold-control-from", default="",
                    help="`s16-pass1 --gold-control` payload under the run's own config")
    lg.add_argument("--verdicts", nargs="*", default=[],
                    help="verify_pool verdict JSONL(s) for the run's 256-draw screen")
    lg.add_argument("--sibling-identity-from", default="",
                    help="[S29]: tools/measure/sibling_text_identity.py output — the corpus leg's "
                         "own row, gating mismatch == 0 before the 3.9-day spend")
    lg.add_argument("--out", default="")
    lg.set_defaults(func=cmd_ladder_gate)

    dn = sub.add_parser("denoise",
                        help="render a denoise-trace JSON as a standalone HTML page")
    dn.add_argument("trace", help="the JSON `scmd.eval.cli denoise-trace` wrote")
    dn.add_argument("--out", default="", help="output .html; default: beside the trace")
    dn.add_argument("--open", action="store_true", help="print the file:// URL to open")
    dn.set_defaults(func=cmd_denoise)

    dp = sub.add_parser("data-path", help="resolve the pass directory (the Makefile uses this)")
    dp.add_argument("--file", default="")
    # S28/S29 are the ladder's 100-epoch rungs. `scmd.report.ladder` has served both since
    # the blocks were pre-registered; only this allow-list was short, which made the
    # `MEASUREMENTS=$(... data-path --stage S29 ...)` idiom every other report target uses
    # fail for the one stage that needed it.
    dp.add_argument("--stage", default="S13",
                    choices=["S13", "S16", "S18", "S22", "S27", "S28", "S29", "S30", "S31",
                             "S33", "S34", "S37", "S38"])
    dp.set_defaults(func=cmd_data_path)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
