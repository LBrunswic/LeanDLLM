"""X-064 M0 at equal compute: sequential pass@8 against the default sampler's pass@k_eq on the same targets.

REPORT-ONLY. No gate reads this file, and it moves no `[m]` figure.

k_eq = round(8 x cost ratio), the ratio being the sequential draw's `s_per_candidate` over a
default-schedule draw's, read from the manifests. Two denominators are reported: the [S43f] `off`
draw's own manifest (1,000 targets) and the `seqprefix` draw's (the same 200 targets, the same
session, 32 steps). pass@128 is reported beside both. Bootstrap: paired per target, 10,000
resamples, seed 20261004, 95% percentile -- `x064_m0.bootstrap_ci`. The seed-pooled row averages
the two seeds' per-target differences (two different models; secondary).

    python tools/measure/x064_m0_eqcompute.py   # -> /data/scmd/data/x064/m0_equal_compute.json
"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import x064_m0 as M

OUT = sys.argv[1] if len(sys.argv) > 1 else "/data/scmd/data/x064/m0_equal_compute.json"

out = {}
for s in (1, 2):
    od = M.S43F / f"draws/none/seed{s}/epoch100/draws.jsonl"
    ov = M.S43F / f"verdicts/none/seed{s}/epoch100.jsonl"
    off_man = json.loads((od.parent / "manifest.json").read_text())
    off_ver = {(r["target"], r["proof_sha"]): r for r in M.load_jsonl(ov)}
    off = M.per_target(M.load_jsonl(od), off_ver)
    res = {}
    for name in ("seq", "l1seq"):
        dd = M.D / f"m0-{name}" / f"seed{s}"
        man = json.loads((dd / "manifest.json").read_text())
        ver = {(r["target"], r["proof_sha"]): r for r in M.load_jsonl(M.D / f"m0-{name}/verdicts/seed{s}.jsonl")}
        var = M.per_target(M.load_jsonl(dd / "draws.jsonl"), ver)
        names = sorted(var)
        assert all(len(off[t]) == 160 for t in names) and all(len(var[t]) == 32 for t in names)
        sp = json.loads((M.D / f"m0-seqprefix/seed{s}/manifest.json").read_text())["s_per_candidate"]
        ratios = {"vs_s43f_off_manifest": man["s_per_candidate"] / off_man["s_per_candidate"],
                  "vs_seqprefix_same_targets_manifest": man["s_per_candidate"] / sp}
        pv = np.array([M.pass_at_k(32, var[t].count("accepted"), 8) for t in names])
        r = {"n_targets": len(names), "s_per_candidate": {"variant": man["s_per_candidate"],
             "off_s43f": off_man["s_per_candidate"], "seqprefix": sp},
             "cost_ratio": {k: round(v, 3) for k, v in ratios.items()},
             "variant_pass@8": round(float(pv.mean()), 6), "vs_off": {}}
        ks = sorted({128} | {int(round(8 * v)) for v in ratios.values()})
        for k in ks:
            po = np.array([M.pass_at_k(160, off[t].count("accepted"), k) for t in names])
            d = pv - po
            r["vs_off"][f"pass@{k}"] = {"off": round(float(po.mean()), 6), "diff": round(float(d.mean()), 6),
                                         "ci95": M.bootstrap_ci(d),
                                         "targets_variant_better": int((d > 1e-12).sum()),
                                         "targets_off_better": int((d < -1e-12).sum())}
        res[name] = r
    out[str(s)] = res
json.dump(out, open(OUT, "w"), indent=1)

# seed-pooled: per target, the mean over the two seeds' paired differences (secondary; two different models)
pooled = {}
for name in ("seq",):
    diffs = {}
    for s in (1, 2):
        od = M.S43F / f"draws/none/seed{s}/epoch100/draws.jsonl"
        ov = M.S43F / f"verdicts/none/seed{s}/epoch100.jsonl"
        off_ver = {(r["target"], r["proof_sha"]): r for r in M.load_jsonl(ov)}
        off = M.per_target(M.load_jsonl(od), off_ver)
        dd = M.D / f"m0-{name}" / f"seed{s}"
        ver = {(r["target"], r["proof_sha"]): r for r in M.load_jsonl(M.D / f"m0-{name}/verdicts/seed{s}.jsonl")}
        var = M.per_target(M.load_jsonl(dd / "draws.jsonl"), ver)
        for k in (128,):
            diffs.setdefault(k, {})[s] = {t: M.pass_at_k(32, var[t].count("accepted"), 8) - M.pass_at_k(160, off[t].count("accepted"), k) for t in var}
    for k, d in diffs.items():
        names = sorted(set(d[1]) & set(d[2]))
        v = [(d[1][t] + d[2][t]) / 2 for t in names]
        pooled[f"{name}_pass@8_vs_off_pass@{k}"] = {"n_targets": len(names), "diff": round(float(np.mean(v)), 6), "ci95": M.bootstrap_ci(v)}
out["seed_pooled"] = pooled
json.dump(out, open(OUT, "w"), indent=1)
print(json.dumps(pooled, indent=1))
