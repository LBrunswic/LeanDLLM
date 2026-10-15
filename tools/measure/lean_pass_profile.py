"""Profile what a corpus Lean pass costs, per file, in CPU and in ANONYMOUS memory — and what reorganising it buys.

NOT A GATED MEASUREMENT. It writes a JSONL of per-(file, mode) rows and satisfies no
`required_measurement`. `lean_pass_profile_report.py` turns the rows into per-stratum figures and
a corpus projection.

WHY CPU AND NOT WALL
────────────────────
node1 is shared — a GPU sampler, other sessions' REPL pools — and the first import after memory
pressure pages ~6 GB of oleans back in: 2026-09-13's calibration saw a 2.5 KB file's header take
370 s wall and 3.1 s CPU. Wall is a fact about the box that hour; CPU (`utime + stime` of the REPL
process, all threads) is a fact about the work. Memory is sampled from `smaps_rollup` every
`--sample-s` during each request, and `Anonymous` is the figure that decides how many workers fit:
the oleans are mmapped and shared, anonymous memory is not (S15, and `ee1091a` at 9.5-11.9 GB).

THE MODES, AND THE QUESTION EACH ONE ANSWERS
───────────────────────────────────────────
`file_full`   `run_file(allTactics, infotree="full")` — exactly `extract_one`'s and `deps_one`'s call,
              through `elaboration_path` so FLT's lakefile options apply (`2b9526f`). Then, timed
              separately, the two post-processing halves: `dump_module_decls` + `extract_from_reply`
              (what `extract_one` does) and `ident_atoms` + `resolve_deps` per target (what `deps_one`
              adds). The corpus pays this elaboration TWICE today; a fused pass pays it once.
`file_plain`  `run_file` with neither flag — how much of `file_full` is the infotree and the tactic dump.
`chain_plain` the file advanced declaration by declaration, one REPL command per declaration, in the
              previous command's env. What every per-target pass (verification, canonicalisation,
              goldhyp, eval) costs if it walks the file once instead of re-elaborating the prefix per
              target. Per-step CPU is kept, so a per-target header's cost can be reconstructed as
              `import + cumulative chain CPU` and checked against `pt_probe`.
`pt_probe`    `header_env(prefix)` for the middle and last declaration, each in a FRESH process — what a
              per-target header costs when nothing is retained (the best per-target can do).
`skel_pair`   the SHIPPED fused call — `extract_one(..., deps_universe=U)`, one reply yielding both the
              extraction record and the deps record — run twice in fresh sessions: once on the pinned
              REPL, once on a REPL built with a `skeleton` flag that serialises only what those records
              read (node kind, syntax kind, range, `isBinder`; tactic position, text, `usedConstants`)
              and pretty-prints no syntax, expression, expected type or goal, and snapshots no proof
              state. Both records are compared field by field, `elapsed_s` aside. Equal records at a
              fraction of the CPU is the claim; any difference is printed, not averaged away.
`chain_full`  `chain_plain` with `allTactics` + `infotree="full"` per command: can extraction run per
              declaration, so that no command ever holds a whole heavy file's infotree? Records peak
              anon, CPU, and the tactic / ident-atom totals to compare against `file_full`.

Every mode runs in its own fresh session, so no mode inherits another's warm state or retention.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import threading
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.common.paths import load_host_config                      # noqa: E402
from scmd.lean.corpus import elaboration_path, file_timeout_for     # noqa: E402
from scmd.lean.env_cache import context_cut                         # noqa: E402
from scmd.lean.extract import (dump_module_decls, extract_from_reply,  # noqa: E402
                               module_name_of, target_blocks)
from scmd.lean.repl import LeanPaths, ReplSession                   # noqa: E402
from scmd.lean.tactics import LineIndex                             # noqa: E402

MODES = ("file_full", "file_plain", "chain_plain", "pt_probe", "chain_full", "skel_pair")
TCK = os.sysconf("SC_CLK_TCK")


# ── process accounting ──────────────────────────────────────────────────────────────────────────
def _cpu_s(pid: int) -> float | None:
    try:
        f = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
        return (int(f[11]) + int(f[12])) / TCK
    except (OSError, IndexError, ValueError):
        return None


def _mem(pid: int) -> dict[str, int]:
    out: dict[str, int] = {}
    try:
        for ln in Path(f"/proc/{pid}/smaps_rollup").read_text().splitlines():
            k = ln.split(":")[0]
            if k in ("Pss", "Anonymous"):
                out[k] = int(ln.split()[1]) * 1024
    except OSError:
        pass
    return out


def _avail_gb() -> float:
    for ln in open("/proc/meminfo"):
        if ln.startswith("MemAvailable"):
            return int(ln.split()[1]) / 2**20
    return 0.0


class Metered:
    """CPU delta and PEAK anonymous memory of the REPL process across one request.

    Peak, not end-of-request: an infotree is built, serialised and dropped inside one command, so the
    value after the reply can be far below what the worker actually needed to hold.
    """

    def __init__(self, session: ReplSession, sample_s: float, kill_anon_gb: float):
        self.s, self.sample_s, self.kill = session, sample_s, kill_anon_gb * 2**30
        self.peak_anon = 0
        self.killed = False

    def __enter__(self) -> Metered:
        self._stop = threading.Event()
        self.cpu0, self.t0 = _cpu_s(self.s.pid), time.perf_counter()
        self._th = threading.Thread(target=self._poll, daemon=True)
        self._th.start()
        return self

    def _poll(self) -> None:
        while not self._stop.is_set():
            a = _mem(self.s.pid).get("Anonymous", 0)
            self.peak_anon = max(self.peak_anon, a)
            if a > self.kill and not self.killed:
                # Over budget: kill the REPL rather than let a measurement OOM a shared box. The row
                # records `killed`, so an over-budget mode is a finding, not a missing number.
                self.killed = True
                try:
                    os.kill(self.s.pid, 9)
                except OSError:
                    pass
            self._stop.wait(self.sample_s)

    def __exit__(self, *exc: object) -> None:
        self._stop.set()
        self._th.join()
        self.wall = time.perf_counter() - self.t0
        c1 = _cpu_s(self.s.pid)
        self.cpu = (c1 - self.cpu0) if (c1 is not None and self.cpu0 is not None) else None
        self.end_anon = _mem(self.s.pid).get("Anonymous")

    def row(self) -> dict[str, Any]:
        return {"cpu_s": None if self.cpu is None else round(self.cpu, 3), "wall_s": round(self.wall, 3),
                "peak_anon_gb": round(self.peak_anon / 2**30, 3),
                "end_anon_gb": None if self.end_anon is None else round(self.end_anon / 2**30, 3),
                "killed_over_budget": self.killed}


# ── what a file is ──────────────────────────────────────────────────────────────────────────────
def ilean_decl_lines(path: Path, package_root: Path) -> list[int]:
    """0-based start lines of the file's declarations, from the `.ilean` lake already wrote (S41)."""
    rel = path.resolve().relative_to(package_root.resolve())
    il = package_root / ".lake" / "build" / "lib" / "lean" / rel.with_suffix(".ilean")
    decls = json.loads(il.read_text())["decls"]
    return sorted({v[0] for v in decls.values()})


def decl_cuts(text: str, lines0: list[int]) -> list[int]:
    offs = [0]
    for ln in text.split("\n"):
        offs.append(offs[-1] + len(ln) + 1)
    cuts = sorted({context_cut(text, offs[i]) for i in lines0 if i < len(offs) - 1})
    return [c for c in cuts if c > 0]


def _session(paths: LeanPaths) -> ReplSession:
    return ReplSession(paths)


# ── modes ───────────────────────────────────────────────────────────────────────────────────────
def mode_file(paths, path, src, universe, a, *, full: bool) -> dict[str, Any]:
    from scmd.lean.deps import ident_atoms, resolve_deps

    source = path.read_text(encoding="utf-8")
    module = module_name_of(path, Path(src.package_root), sources=(src,))
    row: dict[str, Any] = {}
    with _session(paths) as s, elaboration_path(path, src) as elab:
        with Metered(s, a.sample_s, a.kill_anon_gb) as m:
            reply = s.run_file(elab, all_tactics=full, infotree="full" if full else None,
                               timeout_s=max(a.file_timeout_s, file_timeout_for(len(source.encode()))))
        # The production budget is recorded beside the measurement, not used as its limit: under memory
        # pressure a 2.4 KB file took 328 s WALL for 2.98 s CPU (olean page-in), and a row that timed
        # out on I/O would be missing exactly the heavy-box condition the pass runs under.
        row.update(m.row(), ok=reply.ok, outcome=reply.outcome.value,
                   production_timeout_s=file_timeout_for(len(source.encode())),
                   n_errors=len(reply.errors or []) if reply.ok else None)
        if not (full and reply.ok and reply.env is not None):
            return row
        row["reply_json_mb"] = round(len(json.dumps(reply.raw)) / 1e6, 3)
        t = time.perf_counter()
        mods, _ = dump_module_decls(s, reply.env, module=module)
        ex = extract_from_reply(reply, source, path, module, module_decls=mods, strict_spans=False)
        row["post_extract_s"] = round(time.perf_counter() - t, 3)
        t = time.perf_counter()
        idx = LineIndex(source)
        atoms, _ = ident_atoms(reply.infotree, source, idx, char_start=0, char_end=len(source))
        n_resolved = 0
        if universe is not None:
            for d in target_blocks(ex):
                used = {c for sp in d.spans for c in sp.used_constants}
                lo = d.value_char_start if d.value_char_start is not None else d.char_start
                resolve_deps(full_name=d.full_name, source_name=d.source_name, module=module,
                             atoms=[x for x in atoms if lo <= x.char_start and x.char_end <= d.char_end],
                             universe=universe, opens=d.opens, prefix_source=d.prefix_source,
                             used_constants=used)
                n_resolved += 1
        row.update(post_deps_s=round(time.perf_counter() - t, 3), n_atoms=len(atoms),
                   n_tactics=len((reply.raw or {}).get("tactics", []) or []),
                   n_decls=len(ex.decls), n_targets_resolved=n_resolved)
    return row


def mode_chain(paths, path, src, a, *, full: bool) -> dict[str, Any]:
    from scmd.lean.deps import ident_atoms

    with elaboration_path(path, src) as elab:
        text = Path(elab).read_text(encoding="utf-8")      # options on the last import line, no line moved
    cuts = decl_cuts(text, ilean_decl_lines(path, Path(src.package_root))) + [len(text)]
    steps, prev, env = [], 0, None
    n_atoms = n_tactics = n_err = 0
    peak = 0
    with _session(paths) as s:
        for c in cuts:
            code = text[prev:c]
            if not code.strip():
                continue
            with Metered(s, a.sample_s, a.kill_anon_gb) as m:
                payload: dict[str, Any] = {"cmd": code}
                if env is not None:
                    payload["env"] = env
                if full:
                    payload.update(allTactics=True, infotree="full")
                r = s.send(payload, timeout_s=a.step_timeout_s)
            peak = max(peak, m.peak_anon)
            steps.append({"end": c, "cpu_s": m.row()["cpu_s"], "anon_gb": m.row()["end_anon_gb"]})
            if not r.ok or r.env is None or m.killed:
                return {"ok": False, "outcome": r.outcome.value, "killed_over_budget": m.killed,
                        "n_steps_done": len(steps), "steps": steps, "peak_anon_gb": round(peak / 2**30, 3)}
            env, prev = r.env, c
            n_err += len(r.errors or [])
            if full:
                n_tactics += len((r.raw or {}).get("tactics", []) or [])
                atoms, _ = ident_atoms(r.infotree, code, LineIndex(code), char_start=0, char_end=len(code))
                n_atoms += len(atoms)
    cpu = [x["cpu_s"] for x in steps if x["cpu_s"] is not None]
    return {"ok": True, "cpu_s": round(sum(cpu), 3), "n_steps": len(steps), "n_errors": n_err,
            "peak_anon_gb": round(peak / 2**30, 3), "steps": steps,
            **({"n_atoms": n_atoms, "n_tactics": n_tactics} if full else {})}


def mode_pt_probe(paths, path, src, a) -> dict[str, Any]:
    with elaboration_path(path, src) as elab:
        text = Path(elab).read_text(encoding="utf-8")
    cuts = decl_cuts(text, ilean_decl_lines(path, Path(src.package_root)))
    if not cuts:
        return {"ok": False, "outcome": "no-decls"}
    probes = []
    for c in sorted({cuts[len(cuts) // 2], cuts[-1]}):
        with _session(paths) as s:
            with Metered(s, a.sample_s, a.kill_anon_gb) as m:
                r = s.header_env(text[:c], timeout_s=a.step_timeout_s)
            probes.append({"cut": c, "ok": r.ok and r.env is not None, **m.row()})
    return {"ok": all(p["ok"] for p in probes), "probes": probes}


class _SkeletonSession:
    """A `ReplSession` whose `run_file` asks for the skeleton serialisation. Everything else delegates."""

    def __init__(self, s: ReplSession):
        self._s = s

    def run_file(self, path, *, all_tactics=True, infotree="original", timeout_s=3600):
        payload: dict[str, Any] = {"path": str(path), "skeleton": True}
        if all_tactics:
            payload["allTactics"] = True
        if infotree is not None:
            payload["infotree"] = infotree
        return self._s.send(payload, timeout_s=timeout_s)

    def __getattr__(self, name):
        return getattr(self._s, name)


def _canon(rec: dict | None) -> dict | None:
    if rec is None:
        return None
    return {k: v for k, v in rec.items() if k not in ("elapsed_s",)}


def _diff_keys(a: Any, b: Any, path: str = "", out: list[str] | None = None, cap: int = 12) -> list[str]:
    out = [] if out is None else out
    if len(out) >= cap:
        return out
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if a.get(k) != b.get(k):
                _diff_keys(a.get(k), b.get(k), f"{path}.{k}", out, cap)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            if x != y:
                _diff_keys(x, y, f"{path}[{i}]", out, cap)
    else:
        out.append(f"{path}: {str(a)[:80]!r} != {str(b)[:80]!r}")
    return out


def mode_skel_pair(paths, skel_paths, path, src, universe, mathlib_root, a) -> dict[str, Any]:
    from scmd.lean.corpus import FUSED_DEPS_KEY, extract_one

    size = path.stat().st_size
    timeout = max(a.file_timeout_s, file_timeout_for(size))
    res: dict[str, Any] = {}
    recs = {}
    for label, pth, wrap in (("stock", paths, lambda s: s), ("skeleton", skel_paths, _SkeletonSession)):
        with _session(pth) as s:
            with Metered(s, a.sample_s, a.kill_anon_gb) as m:
                reply, out = extract_one(wrap(s), path, mathlib_root, file_timeout_s=timeout, src=src,
                                         deps_universe=universe)
            res[label] = {**m.row(), "ok": reply.ok, "outcome": reply.outcome.value,
                          "reply_json_mb": round(len(json.dumps(reply.raw)) / 1e6, 3) if reply.ok else None}
            if out is not None:
                d = out.pop(FUSED_DEPS_KEY, None)
                recs[label] = (_canon(out), _canon(d))
    if len(recs) == 2:
        (ea, da), (eb, db) = recs["stock"], recs["skeleton"]
        res["extract_equal"] = ea == eb
        res["deps_equal"] = da == db
        res["diff"] = _diff_keys(ea, eb) + _diff_keys(da, db)
        res["n_decls"] = len((ea or {}).get("decls", []))
        res["n_deps_rows"] = len((da or {}).get("decls", []))
    sc, kc = res.get("stock", {}).get("cpu_s"), res.get("skeleton", {}).get("cpu_s")
    res["ok"] = bool(res.get("extract_equal") and res.get("deps_equal"))
    res["cpu_ratio"] = round(sc / kc, 2) if sc and kc else None
    return res


# ── sampling ────────────────────────────────────────────────────────────────────────────────────
STRATA = ((0, 5_000), (5_000, 15_000), (15_000, 40_000), (40_000, 80_000), (80_000, 150_000),
          (150_000, 10**12))


def draw(src, per_stratum: list[int], seed: int) -> list[tuple[str, Path, int]]:
    root = Path(src.package_root) / src.subdir
    files = sorted(p for p in root.rglob("*.lean"))
    if src.name == "flt_p2m":
        files = [p for p in files if "/Sol/" in str(p)]
    sized = [(p.stat().st_size, p) for p in files]
    rng = random.Random(seed)
    out = []
    for (lo, hi), k in zip(STRATA, per_stratum):
        pool = [p for b, p in sized if lo <= b < hi]
        for p in rng.sample(pool, min(k, len(pool))):
            out.append((f"{lo}-{hi}", p, len(pool)))
    return out


def _files_from(fixture: str, src, limit: int) -> list[tuple[str, Path, int]]:
    """Rows of a committed sample fixture -> (stratum, path, stratum population). Accepts a list or a dict
    holding one; each row names its file by `path`/`file`/`rel_path`/`module`."""
    data = json.loads(Path(fixture).read_text())
    rows = data if isinstance(data, list) else data.get("rows") or next(v for v in data.values() if isinstance(v, list))
    root = Path(src.package_root)
    out = []
    for r in rows:
        name = r.get("path") or r.get("file") or r.get("rel_path")
        p = Path(name) if name else root / (str(r["module"]).replace(".", "/") + ".lean")
        if not p.is_absolute():
            p = root / p
        out.append((str(r.get("stratum", "fixture")), p, int(r.get("stratum_population", 0) or 0)))
    return out[:limit] if limit else out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--host", default="node1-v5")
    ap.add_argument("--source", default="flt_p2m")
    ap.add_argument("--modes", default="chain_plain,pt_probe")
    ap.add_argument("--per-stratum", default="8,8,8,8,6,5", help="files drawn per size stratum " + str(STRATA))
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--universe", default="", help="env-names TSV; enables deps post-processing timing")
    ap.add_argument("--out", required=True)
    ap.add_argument("--sample-s", type=float, default=0.25)
    ap.add_argument("--kill-anon-gb", type=float, default=16.0)
    ap.add_argument("--min-avail-gb", type=float, default=22.0)
    ap.add_argument("--step-timeout-s", type=int, default=3600)
    ap.add_argument("--file-timeout-s", type=int, default=5400)
    ap.add_argument("--skeleton-repl-dir", default="/data/scmd/tools/repl-v4.33.1-skel")
    ap.add_argument("--files-from", default="", help="JSON fixture with a list of rows carrying a module path "
                    "(e.g. tests/fixtures/v5_heavy_sample.json); overrides the stratified draw")
    ap.add_argument("--files-limit", type=int, default=0)
    ap.add_argument("--max-bytes", type=int, default=10**12, help="skip files above this size (a cheap first pass)")
    a = ap.parse_args()

    cfg = load_host_config(a.host)
    src = next(s for s in cfg.lean.sources if s.name == a.source)
    paths = LeanPaths.from_source(cfg, src)
    universe = None
    if a.universe:
        from scmd.lean.ambient import NameUniverse
        universe = NameUniverse.load(a.universe, premise_prefixes=cfg.lean.premise_prefixes)
    modes = [m for m in a.modes.split(",") if m]
    assert all(m in MODES for m in modes), modes
    sample = draw(src, [int(x) for x in a.per_stratum.split(",")], a.seed)
    if a.files_from:
        sample = _files_from(a.files_from, src, a.files_limit)
    import dataclasses
    skel_paths = dataclasses.replace(paths, repl_dir=Path(a.skeleton_repl_dir))
    done = set()
    if os.path.exists(a.out):
        done = {(r["file"], r["mode"]) for r in map(json.loads, open(a.out))}
    print(f"{len(sample)} files x {modes}; {len(done)} rows already done", flush=True)
    # Small files first within the run, so an interrupted pass still has every stratum's light end.
    for stratum, path, pop in sorted(sample, key=lambda t: t[1].stat().st_size):
        size = path.stat().st_size
        if size > a.max_bytes:
            continue
        for mode in modes:
            if (str(path), mode) in done:
                continue
            while _avail_gb() < a.min_avail_gb:
                print(f"  [guard] MemAvailable {_avail_gb():.1f} GB < {a.min_avail_gb}; waiting", flush=True)
                time.sleep(30)
            t = time.perf_counter()
            try:
                if mode in ("file_full", "file_plain"):
                    res = mode_file(paths, path, src, universe, a, full=(mode == "file_full"))
                elif mode in ("chain_plain", "chain_full"):
                    res = mode_chain(paths, path, src, a, full=(mode == "chain_full"))
                elif mode == "skel_pair":
                    res = mode_skel_pair(paths, skel_paths, path, src, universe, Path(cfg.lean.mathlib_root), a)
                else:
                    res = mode_pt_probe(paths, path, src, a)
            except Exception as exc:  # noqa: BLE001 — one file must not cost the run; the row says why
                res = {"ok": False, "outcome": f"exception: {type(exc).__name__}: {exc}"[:300]}
            row = {"file": str(path), "bytes": size, "stratum": stratum, "stratum_population": pop,
                   "mode": mode, "host": os.uname().nodename, "harness_s": round(time.perf_counter() - t, 1), **res}
            with open(a.out, "a") as fh:
                fh.write(json.dumps(row) + "\n")
            brief = {k: row.get(k) for k in ("ok", "cpu_s", "peak_anon_gb", "killed_over_budget", "n_steps")}
            print(f"{mode:12s} {size:>7d}B {path.name[:60]} {brief}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
