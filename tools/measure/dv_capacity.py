"""A6's capacity |D| (X-083 phase 1; ruling R7, 2026-10-20): k's distribution over a v6 view's train rows.

R7: |D| is the smallest power of two with `dynamic_capacity` refusals <= 0.1%, measured on the rebuilt
view before any model work. This pass numbers one load `(seed, epoch)` of each sampled train row with
`scmd.data.view.allocate` and records k under each Q5 option (`allocate.Q5_OPTIONS`), cut at the
view's geometry (what the model is served) and uncut, then reads the rule off the counts.

    python tools/measure/dv_capacity.py --view <view> --out <dir> [--rows 100000] [--workers 12]

Writes `<out>/rows.jsonl` (one line per row) and `<out>/summary.json`. Read-only on the view. The
variants, per row:
  refuse_cut     D3 as the handoff states it: a named, unshown constant refuses (`undeclared_constant`)
  stub_cut       the design note's Q5 proposal: such a constant is declared by a head-only stub
  stub_full      the same, no geometry cut (an upper bound for any merged encoding of the same rows)
  tstub_cut      show what the TARGET names (depth 1), stub the rest
  closure_cut    show the whole cone the universe can show, stub the rest (on `--closure-rows` rows)
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

POWERS = [2 ** j for j in range(9, 17)]          # 512 … 65,536
RULE_SHARE = 0.001

_G: dict = {}


def _setup(view: str, artifact: str, closure_cap: int) -> None:
    from scmd.data.view.allocate import DvSerializer, assembler_for, tokens_for
    from scmd.data.view.shard2 import Shard2
    from scmd.data.view.spec2 import ViewSpec2
    from scmd.data.view.splits2 import slice_of, train_rows
    s = Shard2(view)
    vspec = ViewSpec2.from_dict((s.manifest.get("view") or {}).get("spec") or {})
    doc = json.loads((Path(view) / "splits.json").read_text(encoding="utf-8"))
    pool = train_rows(doc, s, list(doc.get("splits") or ()))
    T = tokens_for(s, artifact)
    asm = assembler_for(s, pool_rows=pool)
    geo = (vspec.lt, vspec.lp, vspec.ly)
    _G.update(s=s, pool=pool, geo=geo, slice_of=slice_of, ser={
        "refuse_cut": DvSerializer(s, T, assembler=asm, geometry=geo, q5="refuse"),
        "stub_cut": DvSerializer(s, T, assembler=asm, geometry=geo, q5="stub"),
        "stub_full": DvSerializer(s, T, assembler=asm, geometry=None, q5="stub"),
        "tstub_cut": DvSerializer(s, T, assembler=asm, geometry=geo, q5="target_stub"),
        "closure_cut": DvSerializer(s, T, assembler=asm, geometry=geo, q5="closure_stub",
                                    closure_cap=closure_cap)})


def _one(job) -> dict:
    i, closure, seed, epoch = job
    s = _G["s"]
    rec = {"i": int(i), "fam": int(s.family[i]), "slice": _G["slice_of"](s.modules[int(s.module[i])])}
    for name, ser in _G["ser"].items():
        if name == "closure_cut" and not closure:
            continue
        x, a = ser.allocate(int(i), seed=seed, epoch=epoch)
        r = {"k": a.k, "k_pre": a.k_pre, "reasons": list(a.reasons), "entries": x.diag.get("entries", 0),
             "stubs": x.diag.get("stubs", 0)}
        if name in ("refuse_cut", "stub_cut"):
            r.update(slots=x.diag.get("slots", 0), slot_cut=x.diag.get("slot_cut", 0),
                     target_cut=x.diag.get("target_cut", 0), proof_cut=x.diag.get("proof_cut", 0),
                     dup=x.diag.get("duplicate_entries_dropped", 0),
                     undeclared=a.refusals.get("undeclared_constant", 0))
        if name == "closure_cut":
            r.update(added=x.diag.get("closure_added", 0), unshowable=x.diag.get("closure_unshowable", 0),
                     capped=x.diag.get("closure_capped", 0))
        rec[name] = r
    return rec


def _pct(xs, q):
    import numpy as np
    return float(np.percentile(np.asarray(xs), q)) if len(xs) else None


def summarise(recs: list[dict]) -> dict:
    import numpy as np
    out: dict = {"n_rows": len(recs)}
    for name in ("refuse_cut", "stub_cut", "stub_full", "tstub_cut", "closure_cut"):
        rs = [r[name] for r in recs if name in r]
        if not rs:
            continue
        ks = np.asarray([r["k"] for r in rs])
        other = [r for r in rs if not r["reasons"]]
        ko = np.asarray([r["k"] for r in other]) if other else np.zeros(0)
        reasons = Counter(x for r in rs for x in r["reasons"])
        share_all = {str(p): float((ks > p).mean()) for p in POWERS}
        share_ok = {str(p): (float((ko > p).mean()) if len(ko) else None) for p in POWERS}
        rule_all = next((p for p in POWERS if (ks > p).mean() <= RULE_SHARE), None)
        rule_ok = next((p for p in POWERS if len(ko) and (ko > p).mean() <= RULE_SHARE), None)
        d = {"n": len(rs),
             "k": {q: _pct(ks, v) for q, v in (("p50", 50), ("p90", 90), ("p99", 99), ("p99_9", 99.9))}
             | {"max": int(ks.max()), "mean": float(ks.mean())},
             "k_pre_p50": _pct([r["k_pre"] for r in rs], 50),
             "entries_p50": _pct([r["entries"] for r in rs], 50),
             "stubs": {"p50": _pct([r["stubs"] for r in rs], 50), "p90": _pct([r["stubs"] for r in rs], 90),
                       "mean": float(np.mean([r["stubs"] for r in rs]))},
             "refused_any_other_reason": len(rs) - len(other),
             "refusals_by_reason": {k: v for k, v in sorted(reasons.items())},
             "refusal_share_by_reason": {k: v / len(rs) for k, v in sorted(reasons.items())},
             "dynamic_capacity_share_over_all_rows": share_all,
             "dynamic_capacity_share_over_rows_not_otherwise_refused": share_ok,
             "rule_D_over_all_rows": rule_all, "rule_D_over_rows_not_otherwise_refused": rule_ok}
        by_fam = {}
        for f in (0, 1):
            kf = np.asarray([r[name]["k"] for r in recs if name in r and r["fam"] == f])
            if len(kf):
                by_fam["print" if f == 0 else "term"] = {"n": int(len(kf)), "p50": _pct(kf, 50), "p99": _pct(kf, 99),
                                                        "max": int(kf.max())}
        d["by_family"] = by_fam
        by_slice = {}
        for sl in sorted({r["slice"] or "-" for r in recs}):
            kf = np.asarray([r[name]["k"] for r in recs if name in r and (r["slice"] or "-") == sl])
            if len(kf):
                by_slice[sl] = {"n": int(len(kf)), "p50": _pct(kf, 50), "p99": _pct(kf, 99), "max": int(kf.max()),
                                "share_gt_2048": float((kf > 2048).mean())}
        d["by_slice"] = by_slice
        if name == "closure_cut":
            d["closure_added_p50"] = _pct([r["added"] for r in rs], 50)
            d["closure_unshowable_p50"] = _pct([r["unshowable"] for r in rs], 50)
            d["closure_rows_with_unshowable"] = sum(1 for r in rs if r["unshowable"])
            d["closure_capped"] = sum(1 for r in rs if r["capped"])
        if name in ("refuse_cut",):
            d["undeclared_constants_per_row"] = {"p50": _pct([r["undeclared"] for r in rs], 50),
                                                 "p90": _pct([r["undeclared"] for r in rs], 90),
                                                 "zero_share": float(np.mean([r["undeclared"] == 0 for r in rs]))}
        out[name] = d
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--view", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--artifact", default=str(REPO / "scmd/tok/artifacts/cst2k_v6"))
    ap.add_argument("--rows", type=int, default=100000, help="train rows drawn uniformly (0: every train row)")
    ap.add_argument("--closure-rows", type=int, default=10000, help="of those, how many also run closure_cut")
    ap.add_argument("--closure-cap", type=int, default=4096)
    ap.add_argument("--sample-seed", type=int, default=20261020)
    ap.add_argument("--seed", type=int, default=1, help="the load's seed")
    ap.add_argument("--epoch", type=int, default=0, help="the load's epoch")
    ap.add_argument("--workers", type=int, default=12)
    a = ap.parse_args(argv)
    t0 = time.time()
    _setup(a.view, a.artifact, a.closure_cap)
    pool = _G["pool"]
    rows = list(pool) if a.rows <= 0 or a.rows >= len(pool) else random.Random(a.sample_seed).sample(pool, a.rows)
    jobs = [(i, j < a.closure_rows, a.seed, a.epoch) for j, i in enumerate(rows)]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    print(f"setup {time.time() - t0:.1f}s: {len(pool)} train rows, {len(jobs)} sampled, geometry {_G['geo']}",
          flush=True)
    recs = []
    import multiprocessing as mp
    ctx = mp.get_context("fork")
    with open(out / "rows.jsonl", "w", encoding="utf-8") as fh, ctx.Pool(a.workers) as P:
        for n, rec in enumerate(P.imap_unordered(_one, jobs, chunksize=32)):
            recs.append(rec)
            fh.write(json.dumps(rec, separators=(",", ":")) + "\n")
            if (n + 1) % 5000 == 0:
                print(f"{n + 1}/{len(jobs)} {time.time() - t0:.0f}s", flush=True)
    summ = summarise(recs)
    summ.update({"view": a.view, "view_id": _G["s"].manifest["view"].get("view_id"),
                 "tokenizer_id": (_G["s"].manifest.get("tokenizer") or {}).get("tokenizer_id"),
                 "n_train_rows": len(pool), "sample_seed": a.sample_seed, "load": [a.seed, a.epoch],
                 "geometry": dict(zip(("lt", "lp", "ly"), _G["geo"])), "rule": "smallest power of two with "
                 "dynamic_capacity share <= 0.001 (R7)", "seconds": round(time.time() - t0, 1),
                 "host": os.uname().nodename})
    (out / "summary.json").write_text(json.dumps(summ, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: (v.get("k"), v.get("rule_D_over_all_rows"), v.get("rule_D_over_rows_not_otherwise_refused"))
                      for k, v in summ.items() if isinstance(v, dict) and "k" in v}, indent=1), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
