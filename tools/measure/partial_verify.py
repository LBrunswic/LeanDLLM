"""Verify PARTIAL denoising states with a pooled, target-affine Lean verifier. DB-free; shardable.

    python tools/measure/partial_verify.py --dump OUT/screen-scmd-baseline.jsonl \
        --provenance OUT/screen-scmd-provenance.json --out OUT/partial-checks.jsonl
    # the pilot: a committed entropy-probe dump, BASE joined from its screen twin
    python tools/measure/partial_verify.py --dump /data/scmd/data/ceiling_v1/entropy-s29.jsonl \
        --base-from /data/scmd/data/s29_v1/screen/screen-scmd-baseline.jsonl --tokenizer ms32k \
        --variants baseline --out … --soundness-control

NOT A GATED MEASUREMENT. It reads a trajectory JSONL (`ids` + `resolved_at` per draw), derives every
intermediate frame by the absorbing identity (`scmd.db.frames.frames_of`), renders each with holes
as `sorry` (`scmd.tok.render.render_partial`) and labels it with the pre-registered doom predicate
(`scmd.lean.partial.verify_partial`; the rule is `tests/fixtures/doom_predicate_prereg.json`). It
writes a check JSONL whose `kind == "check"` rows are exactly `lean_check`'s columns
(`scmd.db.ingest.check_record`) and a summary; it satisfies no `required_measurement`. Loading the
checks into the database is `tools/db/ingest_dump.py --checks`, and stays a separate step so this
tool can run on any host with Lean — a `lean8` cloud box included.

THE THREE THINGS THAT MAKE IT AFFORDABLE, and each is a measured lesson rather than a preference:
  1. JOBS ARE `(decl, chunk <= 128 frames)` WITH `affinity = decl`. A target's frames number in the
     hundreds at campaign scale, far past one job's budget, so they must be chunked — and a chunk
     that lands on a worker without its header re-elaborates it. `ReplPool` runs one affinity's jobs
     on one worker, in order; the header is elaborated once per target, and `EnvStats`' misses per
     target are reported as the evidence.
  2. THE `EnvCache` OUTLIVES A CHUNK AND THE SESSION RETIRES AFTER A TARGET'S LAST ONE. Affinity
     alone buys nothing: `verify_pool.verify_group` builds a fresh cache per job and retires the
     session after every job. Here the cache is attached to the session and dies with it.
  3. EIGHT WORKERS, NEVER SIXTEEN; `--timeout-s 60`, NOT 300. A verification worker retains every
     header it elaborates, and 16 OOM-killed node1 while running at half the speed. At 300 s the
     projected ~156 wedges per million checks cost ~18% of the budget for rows that say nothing.
     `--worker-rss-gb` (GAP-RUNS-014), not the timeout, is what catches a runaway.

THE TRUNCATION FALLBACK. When the elaborator reports fewer holes than were injected, it never
reached them (most often the block failed to parse). The frame is re-rendered with everything from
its first hole onward masked — prefix plus one trailing `sorry` — and checked again as
`render_mode = "truncated-fallback"`. The prefix, and therefore every sound family, is unchanged;
the rate is reported because it is itself a measurement.

THE SOUNDNESS CONTROL (`--soundness-control`). Every draw with a `doomed ∧ feedback_valid` frame
has its FINAL proof verified in full. A verified final proof is a completion of that frame that
verifies, which refutes the predicate: the tool prints STOP and exits 3, and per the
pre-registration nothing labelled by it may land until an amendment says why.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
import weakref
from collections import Counter, OrderedDict, defaultdict
from pathlib import Path
from typing import Any, Callable

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.common.paths import load_host_config  # noqa: E402
from scmd.db.frames import Frame, frames_of, live_len  # noqa: E402
from scmd.db.ingest import check_record  # noqa: E402
from scmd.lean.pool import (DEFAULT_POOL_TOTAL_RSS_GB,  # noqa: E402
                            DEFAULT_WORKER_RSS_GB, guarded_candidates, map_rounds)

CHUNK = 128
MAX_WORKERS = 8
_REPO = Path(__file__).resolve().parents[2]


# ── inputs ───────────────────────────────────────────────────────────────────────────────────────

def _jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(ln) for ln in Path(path).read_text(encoding="utf-8").splitlines()
            if ln.strip()]


def base_by_decl(rows: list[dict[str, Any]]) -> dict[str, list[str]]:
    """`decl -> base_names` from a screen dump, asserting BASE is the same for every draw.

    BASE is `assemble(seed, epoch, row)` — a function of the target, not of the draw — so two draws
    of one target carrying different names means the join is between different assemblies and
    would render pointers to the wrong premises. Refused, not averaged.
    """
    out: dict[str, list[str]] = {}
    for r in rows:
        names = list(r.get("base_names") or [])
        prev = out.setdefault(r["decl"], names)
        if prev != names:
            raise SystemExit(f"{r['decl']}: two draws carry different base_names — BASE is a "
                             "function of (seed, epoch, row), so these rows are not one assembly")
    return out


def truncated(frame: Frame) -> Frame:
    """The frame with everything from its first hole onward masked: prefix + one trailing hole."""
    first = next((i for i, m in enumerate(frame.mask_at) if m), len(frame.ids))
    mask_at = tuple(i >= first for i in range(len(frame.ids)))
    from scmd.common.schemas import MASK_ID
    return Frame(frame.step, tuple(MASK_ID if m else t for t, m in zip(frame.ids, mask_at)),
                 mask_at)


def _key(row: dict[str, Any], run_uuid: str | None) -> dict[str, Any]:
    """The fields that name this trajectory — everything `ingest_dump.py --checks` can join on,
    plus `variant`/`decl` so a JSONL-only pilot stays readable."""
    k: dict[str, Any] = {"variant": row.get("variant"), "decl": row["decl"],
                         "draw": row.get("draw")}
    if run_uuid is not None:
        k["run_uuid"] = run_uuid
    for f in ("corpus_row", "parent_state_id", "seed"):
        if row.get(f) is not None:
            k[f] = row[f]
    if "parent_state_id" in k:
        k["seed"] = row.get("seed", row.get("draw_seed"))
    return k


def resume_key(rec: dict[str, Any]) -> str:
    return "\t".join(str(rec.get(f)) for f in (
        "variant", "run_uuid", "corpus_row", "decl", "draw", "parent_state_id", "seed", "step",
        "render_mode"))


def build_items(rows: list[dict[str, Any]], *, run_uuids: dict[str, str] | None,
                bases: dict[str, list[str]] | None, tok: Any, vocab_size: int,
                done: set[str]) -> tuple[OrderedDict, Counter]:
    """`decl -> [item]`, one item per renderable frame not already on disk."""
    from scmd.tok.render import EmptyFrame, PointerError, render_partial

    by_decl: OrderedDict[str, list[dict[str, Any]]] = OrderedDict()
    c: Counter[str] = Counter()
    for row in rows:
        base = list(row["base_names"]) if "base_names" in row else (bases or {}).get(row["decl"])
        if base is None:
            raise SystemExit(f"{row['decl']}: no base_names in the dump and none in --base-from. "
                             "Pointers cannot be rendered to real names without them.")
        uuid = (run_uuids or {}).get(row.get("variant")) if run_uuids else None
        key = _key(row, uuid)
        c["draws"] += 1
        live = int(row["n_live"]) if row.get("n_live") is not None else live_len(row["ids"])
        parent_step = row.get("parent_step")
        for fr in frames_of(row["ids"], row["resolved_at"], live):
            if parent_step is not None and fr.step <= int(parent_step):
                # A branch's frames up to its parent's step ARE the parent's, already checked
                # under the parent's key; the database stores only the branch's own.
                continue
            c["frames"] += 1
            if resume_key({**key, "step": fr.step, "render_mode": "sorry"}) in done:
                c["already_on_disk"] += 1
                continue
            try:
                r = render_partial(list(fr.ids), base, vocab_size, mask_at=list(fr.mask_at),
                                   tokenizer=tok)
            except EmptyFrame:
                c["refused_empty"] += 1
                continue
            except PointerError:
                c["refused_pointer"] += 1
                continue
            by_decl.setdefault(row["decl"], []).append(
                {"key": key, "step": fr.step, "frame": fr, "render": r, "base": base})
    return by_decl, c


# ── the job body ─────────────────────────────────────────────────────────────────────────────────

#: Targets whose HEADER failed to elaborate. Deterministic — the same file cut on the same toolchain
#: fails the same way — so retrying it per frame re-elaborates a broken header once per frame. The
#: s29 pilot measured exactly that: one target (`Finset.truncatedInf_union_left`, `Unknown ident` at
#: header line 131) took 28 header builds and drove its worker past the RSS bound five times.
_BROKEN_HEADERS: set[str] = set()

#: One `EnvCache` per LIVE session, dying with it. Env ids are per REPL process, so a cache must
#: never outlive the session it indexes; a weak key is exactly that lifetime.
_CACHES: "weakref.WeakKeyDictionary[Any, Any]" = weakref.WeakKeyDictionary()


def cache_for(session: Any) -> Any:
    from scmd.lean.env_cache import EnvCache
    c = _CACHES.get(session)
    if c is None:
        c = EnvCache(session, max_envs=2)
        _CACHES[session] = c
    return c


def target_of(ctx: dict[str, Any]) -> Any:
    from scmd.lean.verify import Target
    return Target(full_name=ctx["full_name"], source_name=ctx["source_name"], module=ctx["module"],
                  stmt_source=ctx["stmt_source"], header=ctx.get("header", ""),
                  prefix_source=ctx.get("prefix_source", ""), opens=tuple(ctx.get("opens", ())),
                  value_sep=ctx.get("value_sep", " := "))


Verifier = Callable[[Any, list[str], bool], tuple[Any, Any]]


def verify_chunk(session: Any, decl: str, items: list[dict[str, Any]], ctx: Any, *,
                 universe: Any, timeout_s: int, worker_rss_gb: float | None, last: bool,
                 tok: Any, vocab_size: int, provenance: dict[str, str],
                 verifier: Callable[..., tuple[Any, Any]] | None = None,
                 fallback: bool = True) -> dict[str, Any]:
    """One pool job: one target's chunk of frames on one session, under GAP-RUNS-014's bound.

    `verifier(render, base, render_mode)` is injected for the fast tier; the default is M1's
    `verify_partial` on this session with the session's persistent cache.
    """
    from scmd.tok.render import EmptyFrame, PointerError, render_partial

    cache = None
    if verifier is None:
        from scmd.lean.partial import verify_partial

        cache = cache_for(session)
        target = target_of(ctx)

        def verifier(r: Any, base: list[str], render_mode: str) -> tuple[Any, Any]:
            return verify_partial(r.source, r.prefix, target, base, session=session, cache=cache,
                                  universe=universe, prefix_end=r.prefix_end,
                                  n_holes_injected=len(r.holes),
                                  tactic_mode=r.source.lstrip().startswith("by"),
                                  timeout_s=timeout_s)
    env0 = (cache.stats.hits, cache.stats.misses) if cache is not None else (0, 0)
    memo: dict[str, tuple[Any, Any] | str] = {}
    n_lean = 0

    def one(item: dict[str, Any], r: Any, mode: str) -> dict[str, Any]:
        nonlocal n_lean
        if decl in _BROKEN_HEADERS and r.source not in memo:
            memo[r.source] = "header env: failed earlier for this target; not retried"
        if r.source not in memo:
            try:
                memo[r.source] = verifier(r, item["base"], mode)
                n_lean += 1
            except Exception as exc:  # noqa: BLE001 — a verdict, never a hole (GAP-RUNS-017)
                memo[r.source] = f"{type(exc).__name__}: {exc}"
        got = memo[r.source]
        head = {**item["key"], "step": item["step"], "n_holes": len(r.holes),
                "first_hole_char": r.first_hole_char, "prefix_end": r.prefix_end}
        if isinstance(got, str):
            return {"kind": "infra", **head, "render_mode": mode, "status": "verify-error",
                    "infra_error": got[:400]}
        verdict, label = got
        rec = {**head, **check_record(verdict, label, render_mode=mode, source=r.source,
                                      **provenance)}
        # A verdict with no Lean answer in it (REPL timeout, header failure) labels nothing.
        infra = verdict.status == "error" and not verdict.diagnostics
        rec["kind"] = "infra" if infra else "check"
        if infra:
            rec["infra_error"] = (list(verdict.errors) or [""])[0][:400]
            if rec["infra_error"].startswith("header env"):
                _BROKEN_HEADERS.add(decl)
        rec["needs_truncation_fallback"] = bool(label.needs_truncation_fallback)
        return rec

    def check(item: dict[str, Any]) -> list[dict[str, Any]]:
        first = one(item, item["render"], "sorry")
        out = [first]
        if fallback and first["kind"] == "check" and first["needs_truncation_fallback"]:
            try:
                tr = truncated(item["frame"])
                rt = render_partial(list(tr.ids), item["base"], vocab_size,
                                    mask_at=list(tr.mask_at), tokenizer=tok)
            except (EmptyFrame, PointerError):
                return out
            out.append(one(item, rt, "truncated-fallback"))
        return out

    def mark_unverified(item: dict[str, Any], gb: float) -> list[dict[str, Any]]:
        return [{"kind": "infra", **item["key"], "step": item["step"], "render_mode": "sorry",
                 "status": "memory-bound",
                 "infra_error": f"worker RSS {gb:.2f} GB exceeded worker_rss_gb={worker_rss_gb} "
                                "during this frame; session retired, frame UNLABELLED "
                                "(GAP-RUNS-014)"}]

    groups, remaining, tripped = guarded_candidates(session, items, check, mark_unverified,
                                                    limit_gb=worker_rss_gb, resume_if_dead=True)
    if tripped is None and not remaining and last:
        # The target's last chunk: its header is dead weight from here, and it is anonymous memory
        # the pool's between-jobs RSS guard would otherwise have to discover.
        session.retire()
    env = ({"hits": cache.stats.hits - env0[0], "misses": cache.stats.misses - env0[1]}
           if cache is not None else {"hits": 0, "misses": 0})
    return {"recs": [r for g in groups for r in g], "n_lean": n_lean, "tripped_gb": tripped,
            "env": env, "decl": decl,
            # A resumed chunk runs on a FRESH session next round; it retires after itself.
            "resume": (decl, remaining, True) if remaining else None}


def pool_config(workers: int, worker_rss_gb: float, pool_rss_gb: float) -> Any:
    """GAP-RUNS-014: BOTH bounds explicit, as `verify_pool.py` has them."""
    from scmd.lean.pool import PoolConfig
    return PoolConfig(n_workers=workers, warm="none", recycle_after_rss_gb=worker_rss_gb or 8.0,
                      max_total_rss_gb=pool_rss_gb or None)


def run_pool(pool: Any, by_decl: "OrderedDict[str, list[dict[str, Any]]]", ctxs: dict[str, Any],
             *, chunk: int, universe: Any, tok: Any, vocab_size: int, timeout_s: int,
             worker_rss_gb: float | None, provenance: dict[str, str],
             sink: Any = None, fallback: bool = True) -> dict[str, Any]:
    """Chunk every target, run the chunks with `affinity = decl` through `map_rounds`, and collect.
    `sink` gets each row as it lands and is flushed per job, so a killed pass loses one job."""
    from scmd.lean.pool import Job
    from scmd.lean.repl import ReplOutcome, ReplResult

    items: list[tuple[str, list[dict[str, Any]], bool]] = []
    for decl, its in by_decl.items():
        chunks = [its[i:i + chunk] for i in range(0, len(its), chunk)]
        items += [(decl, ch, i == len(chunks) - 1) for i, ch in enumerate(chunks)]

    def make_job(round_no: int, gi: int, item: tuple[str, list, bool]) -> Any:
        decl, part, last = item

        def work(session: Any, _t: int) -> tuple[Any, Any]:
            value = verify_chunk(session, decl, part, ctxs[decl], universe=universe,
                                 timeout_s=timeout_s, worker_rss_gb=worker_rss_gb, last=last,
                                 tok=tok, vocab_size=vocab_size, provenance=provenance,
                                 fallback=fallback)
            return ReplResult(ok=True, outcome=ReplOutcome.CLEAN, raw={"messages": []}), value

        return Job(key=f"pv-r{round_no}-{gi:06d}", work=work, affinity=decl)

    recs: list[dict[str, Any]] = []
    env_by_decl: dict[str, dict[str, int]] = defaultdict(lambda: {"hits": 0, "misses": 0})
    n_lean = n_failed = n_jobs = 0
    pool.warmup()                       # spawn is outside the window, as `[S15]` measures it
    t0 = time.perf_counter()
    for res in map_rounds(pool, items, make_job):
        n_jobs += 1
        if res.ok and res.value:
            v = res.value
            if sink is not None:
                for rec in v["recs"]:
                    sink.write(json.dumps(rec, sort_keys=True) + "\n")
                sink.flush()
            recs += v["recs"]
            n_lean += v["n_lean"]
            for k in ("hits", "misses"):
                env_by_decl[v["decl"]][k] += v["env"][k]
        else:
            n_failed += 1
            print(f"  FAILED JOB: {str(getattr(res, 'error', res))[:300]}", file=sys.stderr)
        if n_jobs % 20 == 0:
            el = time.perf_counter() - t0
            print(f"  {n_jobs} jobs · {len(recs)} rows · {n_lean} Lean checks · "
                  f"{n_lean / max(el, 1e-9):.2f} checks/s · {el / 60:.1f} min", file=sys.stderr)
    return {"recs": recs, "n_lean": n_lean, "failed": n_failed, "jobs": n_jobs,
            "wall_s": time.perf_counter() - t0, "env_by_decl": dict(env_by_decl)}


# ── the summary ──────────────────────────────────────────────────────────────────────────────────

def _pct(xs: list[float], q: float) -> float | None:
    if not xs:
        return None
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(q * len(xs)))], 1)


def summarise(recs: list[dict[str, Any]], *, wall_s: float, n_lean: int,
              env_by_decl: dict[str, dict[str, int]], frame_counts: Counter) -> dict[str, Any]:
    checks = [r for r in recs if r.get("kind") == "check"]
    first = [r for r in checks if r["render_mode"] == "sorry"]
    fb = [r for r in checks if r["render_mode"] == "truncated-fallback"]
    infra = Counter(r.get("status") for r in recs if r.get("kind") == "infra")
    timeouts = sum(1 for r in recs if r.get("kind") == "infra"
                   and str(r.get("infra_error", "")).startswith("timeout"))
    lat = [r["elapsed_ms"] for r in checks if r.get("decided_at") == "stage2"]
    by_variant: dict[str, Any] = {}
    for v in sorted({str(r.get("variant")) for r in first}):
        rs = [r for r in first if str(r.get("variant")) == v]
        rs_fb = [r for r in fb if str(r.get("variant")) == v]
        fire = Counter(r["doom_reason"] for r in rs if r["doomed"] and r["feedback_valid"])
        fire_fb = Counter(r["doom_reason"] for r in rs_fb if r["doomed"] and r["feedback_valid"])
        n = len(rs)
        by_variant[v] = {
            "frames_checked": n,
            "doomed_valid_frac": round(sum(fire.values()) / n, 6) if n else None,
            "doomed_valid_by_family": dict(fire),
            "doomed_valid_frac_any_mode": round(
                len({(r.get("decl"), r.get("draw"), r["step"]) for r in rs + rs_fb
                     if r["doomed"] and r["feedback_valid"]}) / n, 6) if n else None,
            "fallback_doomed_valid_by_family": dict(fire_fb),
            "holes_underreported_frac": round(
                sum(1 for r in rs if r["n_holes_reported"] < r["n_holes_injected"]) / n, 6)
            if n else None,
            "fallback_frac": round(len(rs_fb) / n, 6) if n else None,
            "error_kind": dict(Counter(r["error_kind"] for r in rs)),
            "draws_with_a_doomed_frame": len({(r.get("decl"), r.get("draw")) for r in rs + rs_fb
                                              if r["doomed"] and r["feedback_valid"]}),
        }
    misses = [e["misses"] for e in env_by_decl.values()]
    return {
        "frames": dict(frame_counts),
        "checks_first_render": len(first), "checks_fallback": len(fb),
        "infra": dict(infra), "timeouts": timeouts,
        "lean_round_trips": n_lean, "wall_s": round(wall_s, 1),
        "checks_per_s": round(n_lean / wall_s, 3) if wall_s > 0 else None,
        "latency_ms": {"p50": _pct(lat, 0.50), "p95": _pct(lat, 0.95), "p99": _pct(lat, 0.99),
                       "mean": round(statistics.fmean(lat), 1) if lat else None},
        "header_env": {"targets": len(misses), "misses_total": sum(misses),
                       "misses_per_target_max": max(misses) if misses else None,
                       "hits_total": sum(e["hits"] for e in env_by_decl.values())},
        "variants": by_variant,
    }


# ── the soundness control ────────────────────────────────────────────────────────────────────────

def soundness_control(pool: Any, doomed_draws: dict[tuple[str, str, Any], dict[str, Any]], *,
                      ctxs: dict[str, Any], universe: Any, tok: Any, vocab_size: int,
                      timeout_s: int) -> list[dict[str, Any]]:
    """Verify, in full, the FINAL proof of every draw that has a `doomed ∧ feedback_valid` frame.

    That final proof IS a completion of the doomed frame (the process is absorbing), so a verified
    one is a counterexample to the label. One job per target with the usual affinity."""
    from scmd.lean.pool import Job
    from scmd.lean.repl import ReplOutcome, ReplResult
    from scmd.lean.verify import verify
    from scmd.tok.render import render_proof

    by_decl: dict[str, list[tuple[tuple, dict[str, Any]]]] = defaultdict(list)
    for k, row in doomed_draws.items():
        by_decl[k[1]].append((k, row))
    out: list[dict[str, Any]] = []

    def make(decl: str, group: list) -> Job:
        def work(session: Any, _t: int) -> tuple[Any, Any]:
            cache, target = cache_for(session), target_of(ctxs[decl])
            recs = []
            for (variant, _d, draw), row in group:
                try:
                    src = render_proof(row["ids"], row["_base"], vocab_size, tokenizer=tok)
                    v = verify(src, target, row["_base"], session=session, cache=cache,
                               universe=universe, timeout_s=timeout_s)
                    recs.append({"kind": "final", "variant": variant, "decl": decl, "draw": draw,
                                 "verified": v.verified, "status": v.status, "source": src})
                except Exception as exc:  # noqa: BLE001
                    recs.append({"kind": "final", "variant": variant, "decl": decl, "draw": draw,
                                 "verified": None, "status": f"error: {exc}"[:200]})
            session.retire()
            return ReplResult(ok=True, outcome=ReplOutcome.CLEAN, raw={"messages": []}), recs
        return Job(key=f"final-{decl}", work=work, affinity=decl)

    for res in pool.map([make(d, g) for d, g in by_decl.items()]):
        if res.ok and res.value:
            out.extend(res.value)
    return out


# ── main ─────────────────────────────────────────────────────────────────────────────────────────

def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dump", type=Path, required=True,
                    help="trajectory JSONL: `sampler_screen.py --record-trajectories` output, an "
                         "`entropy_probe.py` dump, or `branch_resample.py` output")
    ap.add_argument("--provenance", type=Path, default=None,
                    help="screen-<arm>-provenance.json; supplies run_uuid (so checks can be "
                         "loaded), the tokenizer and the model vocab")
    ap.add_argument("--base-from", type=Path, default=None,
                    help="a screen JSONL carrying base_names for a dump that has none (entropy "
                         "probe dumps). Joined by decl; every draw must agree")
    ap.add_argument("--tokenizer", default="", help="the MODEL's tokenizer (default: provenance)")
    ap.add_argument("--variants", default="", help="comma-separated; default all in the dump")
    ap.add_argument("--draws", type=int, default=0, help="0 = all; else draws < this per target")
    ap.add_argument("--limit-targets", type=int, default=0)
    ap.add_argument("--out", type=Path, required=True, help="check JSONL; appended, resumable")
    ap.add_argument("--summary", type=Path, default=None, help="default: <out>.summary.json")
    ap.add_argument("--workers", type=int, default=0, help=f"0 = host's repl_pool_solo; max "
                                                           f"{MAX_WORKERS}")
    ap.add_argument("--chunk", type=int, default=CHUNK)
    ap.add_argument("--timeout-s", type=int, default=0, help="0 = PARTIAL_TIMEOUT_S (60)")
    ap.add_argument("--worker-rss-gb", type=float, default=DEFAULT_WORKER_RSS_GB)
    ap.add_argument("--pool-rss-gb", type=float, default=DEFAULT_POOL_TOTAL_RSS_GB)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--of", type=int, default=1, help="shard TARGETS, never frames")
    ap.add_argument("--records", default="", help="override S2's records.jsonl")
    ap.add_argument("--no-fallback", action="store_true",
                    help="skip the truncation fallback. The pre-registered default is ON; the s29 "
                         "pilot measured it firing on 97.7%% of model frames (an error aborts the "
                         "block before the later holes) and changing 2 labels in 4,032 at ~2x the "
                         "Lean cost — a cost decision, not a soundness one")
    ap.add_argument("--control-all-draws", action="store_true",
                    help="with --soundness-control: verify EVERY draw's final proof, so the control "
                         "has a base rate — 0 verified among doomed draws means little if finals "
                         "almost never verify anyway")
    ap.add_argument("--soundness-control", action="store_true",
                    help="verify the final proof of every draw with a doomed frame; exit 3 on any "
                         "verified one")
    return ap


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)

    from scmd.common.ids import git_dirty, git_sha, sha256_files
    from scmd.common.schemas import PINNED_MATHLIB_REV, PINNED_REPL_COMMIT
    from scmd.eval.smoke import contexts_for
    from scmd.lean.corpus import ARTIFACT_DIRS
    from scmd.lean.partial import PARTIAL_TIMEOUT_S
    from scmd.lean.pool import ReplPool
    from scmd.tok.hf import LeanTokenizer

    cfg = load_host_config()
    workers = args.workers or int(cfg.lean.repl_pool_solo)
    if workers > MAX_WORKERS:
        raise SystemExit(f"--workers {workers}: refused. A verification worker RETAINS every "
                         "header it elaborates; 16 OOM-killed node1 and ran at half the speed of 8.")
    timeout_s = args.timeout_s or PARTIAL_TIMEOUT_S

    prov = json.loads(args.provenance.read_text(encoding="utf-8")) if args.provenance else None
    tok_name = args.tokenizer or (prov or {}).get("checkpoint", {}).get("tokenizer")
    if not tok_name:
        raise SystemExit("--tokenizer is required without a provenance file: it is the MODEL's, "
                         "and its vocab_size is where pointer ids begin (ms32k for s29)")
    tok = LeanTokenizer.from_artifact(tok_name)
    vocab_size = int((prov or {}).get("checkpoint", {}).get("vocab_size") or tok.vocab_size)
    run_uuids = ({v: d["run_uuid"] for v, d in prov["variants"].items()} if prov else None)

    rows = [r for r in _jsonl(args.dump) if not r.get("header")]
    want = {v for v in args.variants.split(",") if v}
    if want:
        rows = [r for r in rows if r.get("variant") in want]
    if args.draws:
        rows = [r for r in rows if int(r.get("draw", 0)) < args.draws]
    targets = sorted({r["decl"] for r in rows})
    if args.limit_targets:
        targets = targets[:args.limit_targets]
    mine = set(targets[args.shard::args.of]) if args.of > 1 else set(targets)
    rows = [r for r in rows if r["decl"] in mine]
    bases = base_by_decl(_jsonl(args.base_from)) if args.base_from else None

    done: set[str] = set()
    if args.out.exists():
        done = {resume_key(r) for r in _jsonl(args.out) if r.get("kind") in ("check", "infra")}
    by_decl, fcount = build_items(rows, run_uuids=run_uuids, bases=bases, tok=tok,
                                  vocab_size=vocab_size, done=done)
    n_items = sum(len(v) for v in by_decl.values())
    print(f"host {cfg.name} · shard {args.shard}/{args.of} · {len(by_decl)} targets · "
          f"{n_items} frames to check · {dict(fcount)} · {workers} workers · timeout "
          f"{timeout_s}s", file=sys.stderr)

    from scmd.lean.ambient import NameUniverse
    from scmd.lean.repl import LeanPaths

    universe = NameUniverse.load(Path(cfg.data_root) / "lean" / "env_names_v1.tsv")
    records = (Path(args.records) if args.records else
               Path(cfg.data_root) / "corpus" / ARTIFACT_DIRS["extract"] / "records.jsonl")
    need = sorted(set(by_decl) | ({r["decl"] for r in rows} if args.soundness_control else set()))
    ctxs = contexts_for(need, records=records, mathlib_root=Path(cfg.lean.mathlib_root))
    missing = [d for d in need if d not in ctxs]
    if missing:
        raise SystemExit(f"{len(missing)} target(s) have no Lean context, e.g. {missing[:3]}")

    provenance = {
        "verifier_sha": sha256_files([_REPO / "scmd/lean/verify.py",
                                      _REPO / "scmd/lean/partial.py"]),
        "repl_commit": str(cfg.lean.repl_commit or PINNED_REPL_COMMIT),
        "mathlib_rev": str(cfg.lean.mathlib_rev or PINNED_MATHLIB_REV),
    }
    header = {"header": True,
              "_doc": "partial_verify.py check rows. NOT A GATED MEASUREMENT.",
              "host": cfg.name, "git_head": git_sha(_REPO), "git_dirty": git_dirty(_REPO),
              **provenance, "dump": str(args.dump), "provenance": str(args.provenance or ""),
              "base_from": str(args.base_from or ""), "tokenizer": tok_name,
              "vocab_size": vocab_size, "timeout_s": timeout_s, "workers": workers,
              "chunk": args.chunk, "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                                                 time.gmtime())}

    args.out.parent.mkdir(parents=True, exist_ok=True)
    finals: list[dict[str, Any]] = []
    with ReplPool(pool_config(workers, args.worker_rss_gb, args.pool_rss_gb),
                  LeanPaths.from_host(cfg)) as pool, args.out.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(header, sort_keys=True) + "\n")
        run = run_pool(pool, by_decl, ctxs, chunk=args.chunk, universe=universe, tok=tok,
                       vocab_size=vocab_size, timeout_s=timeout_s,
                       worker_rss_gb=args.worker_rss_gb or None, provenance=provenance, sink=fh,
                       fallback=not args.no_fallback)
        recs, n_lean, n_failed, wall = run["recs"], run["n_lean"], run["failed"], run["wall_s"]
        env_by_decl = run["env_by_decl"]

        if args.soundness_control:
            prior = [r for r in _jsonl(args.out) if r.get("kind") == "check"]
            hit = {(str(r.get("variant")), r["decl"], r.get("draw")) for r in prior
                   if r["doomed"] and r["feedback_valid"]}
            doomed_draws = {}
            for r in rows:
                k = (str(r.get("variant")), r["decl"], r.get("draw"))
                if k in hit or args.control_all_draws:
                    base = list(r["base_names"]) if "base_names" in r else bases[r["decl"]]
                    doomed_draws[k] = {**r, "_base": base}
            finals = soundness_control(pool, doomed_draws, ctxs=ctxs, universe=universe, tok=tok,
                                       vocab_size=vocab_size, timeout_s=timeout_s)
            for rec in finals:
                rec["had_doomed_frame"] = (rec["variant"], rec["decl"], rec["draw"]) in hit
                fh.write(json.dumps(rec, sort_keys=True) + "\n")

    summary = summarise(recs, wall_s=wall, n_lean=n_lean, env_by_decl=env_by_decl,
                        frame_counts=fcount)
    summary.update({"_doc": "partial_verify.py summary. NOT A GATED MEASUREMENT.",
                    "header": header, "failed_jobs": n_failed,
                    "admission_refusals": pool.stats.refusals})
    stop = False
    if args.soundness_control:
        doomed_f = [f for f in finals if f["had_doomed_frame"]]
        other_f = [f for f in finals if not f["had_doomed_frame"]]
        n_ver = sum(1 for f in doomed_f if f.get("verified"))
        summary["soundness_control"] = {
            "draws_with_a_doomed_frame": len(doomed_f), "final_verified": n_ver,
            "final_unverifiable": sum(1 for f in doomed_f if f.get("verified") is None),
            "refuted": n_ver > 0,
            # The control's POWER: how often a final verifies where no frame was labelled doomed.
            "base_rate": ({"draws": len(other_f),
                           "final_verified": sum(1 for f in other_f if f.get("verified")),
                           "frac": round(sum(1 for f in other_f if f.get("verified"))
                                         / len(other_f), 6) if other_f else None}
                          if args.control_all_draws else None),
        }
        stop = n_ver > 0
    out_summary = args.summary or args.out.with_suffix(".summary.json")
    out_summary.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"DONE {len(recs)} rows · {n_lean} Lean checks in {wall:.0f}s "
          f"({summary['checks_per_s']} checks/s) · {n_failed} failed job(s) -> {args.out}\n"
          f"     summary -> {out_summary}", file=sys.stderr)
    if stop:
        print("STOP: a draw with a `doomed ∧ feedback_valid` frame has a final proof that "
              "VERIFIES. The doom predicate is refuted on model data; nothing it labelled may land "
              "until an amendment to tests/fixtures/doom_predicate_prereg.json says why.",
              file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
