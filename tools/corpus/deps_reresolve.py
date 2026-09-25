"""Re-resolve a `deps.jsonl` offline under a stated premise boundary, and write what it is missing.

    python tools/corpus/deps_reresolve.py --records R --deps D --names T \
        --prefixes Mathlib.,P2M.,Definitions.,Theorems. --out DIR [--sample-frac 0.02] [--workers 16]
    python tools/corpus/deps_reresolve.py --records R --deps D --names T --out DIR \
        --arms 'canon_v9=Mathlib.,P2M.;union=Mathlib.,P2M.,Definitions.,Theorems.' --sample-frac 0.05

The first form is the patch's input: one line per target declaration in `DIR/delta.jsonl`, with what
`scmd.data.premise_audit.reresolve_decl` finds that the recorded deps do not carry, BY CLASS, plus
`DIR/index.json` (every declaration's `(module, char_start)` and whether it carries a `pp_type`) so
`deps_patch.py` can apply the builder's own drop rules without re-reading 9 GB of records. The
second form is the root-cause check: which boundary reproduces the recorded file (2026-09-25 on
canon_v9's P2M sample: `(Mathlib., P2M.)` 0.89, the four-prefix union 0.625).

No Lean. `records.jsonl` is streamed in byte ranges, one per task, so the whole of v5's 9 GB runs
in about a minute at 16 workers on node1. `--sample-frac` keeps a module when a stable hash of its
name falls under the fraction — a draw stratified across sources by construction, and the same
draw on every run (`--limit`-style prefixes are one source only on this corpus).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing as mp
import os
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.data import premise_audit as pa        # noqa: E402
from scmd.lean.ambient import NameUniverse       # noqa: E402

# Set in the parent before the pool forks; the workers read them copy-on-write.
_U: dict[str, NameUniverse] = {}
_REC: dict[tuple[str, str], dict] = {}
_ARGS: argparse.Namespace | None = None


def keep_module(module: str, frac: float) -> bool:
    if frac >= 1.0:
        return True
    h = int.from_bytes(hashlib.sha256(module.encode()).digest()[:8], "big")
    return h / 2 ** 64 < frac


def load_recorded(deps_path: Path) -> dict[tuple[str, str], dict]:
    """`(module, full_name) -> the recorded decl row`. Keyed by MODULE too: v5 has 995 names
    declared in more than one module, and `load_deps`' name-only key lets the last one win."""
    out: dict[tuple[str, str], dict] = {}
    with deps_path.open(encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            mod = r.get("module", "")
            for d in r.get("decls") or ():
                out[(d.get("module") or mod, d["full_name"])] = {
                    "deps": d.get("deps") or [],
                    "uncertain": sorted(set(d.get("ambiguous") or ()) & set(d.get("unconfirmed") or ())),
                }
    return out


def _targets(rec: dict):
    for d in rec.get("decls") or ():
        if d.get("is_thm") and d.get("proof_source") and d.get("full_name"):
            yield d


def _work(rng: tuple[int, int]) -> tuple[list[dict], dict, dict]:
    a = _ARGS
    lo, hi = rng
    rows: list[dict] = []
    pos: dict[str, list] = {}
    typed: dict[str, bool] = {}
    with open(a.records, "rb") as f:
        f.seek(lo)
        if lo:
            f.readline()
        while f.tell() <= hi:
            line = f.readline()
            if not line:
                break
            rec = json.loads(line)
            mod_rec = rec.get("module", "")
            for d in rec.get("decls") or ():
                fn = d.get("full_name")
                if fn and d.get("char_start") is not None:
                    pos[fn] = [d.get("module") or mod_rec, int(d["char_start"])]
                if fn and d.get("pp_type"):
                    typed[fn] = True
            if not keep_module(mod_rec, a.sample_frac):
                continue
            for d in _targets(rec):
                mod = d.get("module") or mod_rec
                recd = _REC.get((mod, d["full_name"]))
                if a.arms:
                    if recd is None:
                        continue
                    rows.append({"lib": rec.get("library") or "", "eq": {
                        arm: set(pa.reresolve_decl(d, u, module=mod).deps) == set(recd["deps"])
                        for arm, u in _U.items()}})
                    continue
                rr = pa.reresolve_decl(d, _U["main"], module=mod)
                dl = pa.delta(recd["deps"] if recd else None, rr)
                row = {"n": d["full_name"], "mod": mod, "lib": rec.get("library") or "",
                       "has_rec": recd is not None, "n_rec": len(recd["deps"]) if recd else 0,
                       "added": dl.added, "lost": list(dl.lost),
                       "confirmed": sorted(rr.confirmed), "has_spans": bool(d.get("spans"))}
                if dl.added:
                    row.update(char_start=d.get("char_start"), proof=d["proof_source"],
                               stmt=d.get("stmt_source") or "",
                               uncertain=recd["uncertain"] if recd else [],
                               rec_deps=list(recd["deps"]) if recd else [])
                rows.append(row)
    return rows, pos, typed


def _prefixes(s: str) -> tuple[str, ...]:
    return tuple(p if p.endswith(".") else p + "." for p in s.split(",") if p)


def summarise(rows: list[dict]) -> dict:
    """Per library: rows, how many carry a record, exact agreement, and rows gaining each class."""
    by: dict[str, Counter] = defaultdict(Counter)
    conf: dict[str, Counter] = defaultdict(Counter)
    for r in rows:
        for key in ("ALL", r["lib"]):
            c = by[key]
            c["decls"] += 1
            c["has_rec"] += r["has_rec"]
            if not r["has_rec"]:
                continue
            c["exact"] += not r["added"] and not r["lost"]
            c["rows_lost_any"] += bool(r["lost"])
            c["rows_added_any"] += bool(r["added"])
            for cls, names in r["added"].items():
                c[f"rows_added:{cls}"] += 1
                c[f"names_added:{cls}"] += len(names)
                if r["has_spans"] and key == "ALL":
                    conf[cls]["spanned"] += len(names)
                    conf[cls]["confirmed"] += sum(n in set(r["confirmed"]) for n in names)
    return {"by_library": {k: dict(v) for k, v in by.items()},
            "confirmed_by_class": {k: {**v, "frac": v["confirmed"] / v["spanned"] if v["spanned"] else None}
                                   for k, v in conf.items()}}


def main() -> int:
    global _ARGS
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--records", type=Path, required=True)
    ap.add_argument("--deps", type=Path, required=True, help="the RECORDED deps.jsonl to compare against")
    ap.add_argument("--names", type=Path, required=True, help="env-names TSV (name, module, flags)")
    ap.add_argument("--prefixes", default="Mathlib.,P2M.,Definitions.,Theorems.",
                    help="the boundary to re-resolve under (comma-separated module prefixes)")
    ap.add_argument("--arms", default="", help="'name=p1,p2;name2=...' — boundary-agreement mode")
    ap.add_argument("--sample-frac", type=float, default=1.0)
    ap.add_argument("--workers", type=int, default=min(16, os.cpu_count() or 1))
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    _ARGS = a
    a.out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    if a.arms:
        for part in a.arms.split(";"):
            k, v = part.split("=", 1)
            _U[k] = NameUniverse.load(a.names, premise_prefixes=_prefixes(v))
    else:
        _U["main"] = NameUniverse.load(a.names, premise_prefixes=_prefixes(a.prefixes))
    _REC.update(load_recorded(a.deps))
    print(f"loaded {len(_REC)} recorded decls, {len(_U)} universe(s) in {time.time() - t0:.0f}s",
          file=sys.stderr, flush=True)

    size = a.records.stat().st_size
    step = size // (a.workers * 8) + 1
    ranges = [(i, min(i + step, size)) for i in range(0, size, step)]
    rows: list[dict] = []
    pos: dict[str, list] = {}
    typed: dict[str, bool] = {}
    ctx = mp.get_context("fork")
    with ctx.Pool(a.workers) as pool:
        for rs, p, ty in pool.imap(_work, ranges):   # ORDERED: `pos` is last-wins, as the build's
            rows.extend(rs)
            pos.update(p)
            typed.update(ty)

    meta = {"records": str(a.records), "deps": str(a.deps), "names": str(a.names),
            "sample_frac": a.sample_frac, "elapsed_s": round(time.time() - t0, 1)}
    if a.arms:
        n: Counter = Counter()
        eq: dict[str, Counter] = defaultdict(Counter)
        for r in rows:
            for lib in ("ALL", r["lib"]):
                n[lib] += 1
                for arm, ok in r["eq"].items():
                    eq[lib][arm] += ok
        out = {**meta, "arms": {k: list(v.premise_prefixes) for k, v in _U.items()},
               "agreement": {lib: {"n": n[lib], **{arm: eq[lib][arm] / n[lib] for arm in _U}}
                             for lib in n}}
        (a.out / "boundary_agreement.json").write_text(json.dumps(out, indent=1))
        print(json.dumps(out["agreement"], indent=1))
        return 0

    with (a.out / "delta.jsonl").open("w", encoding="utf-8") as fo:
        for r in rows:
            fo.write(json.dumps(r, ensure_ascii=False) + "\n")
    (a.out / "index.json").write_text(json.dumps({"pos": pos, "typed": sorted(typed)}))
    summ = {**meta, "prefixes": list(_U["main"].premise_prefixes), **summarise(rows)}
    (a.out / "SUMMARY.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ["by_library"].get("ALL"), indent=1))
    print(json.dumps(summ["confirmed_by_class"], indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
