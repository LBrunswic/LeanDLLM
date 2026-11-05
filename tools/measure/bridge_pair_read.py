"""perf/draw-speed: the [S50b] bridge reference (bf16 + cap 256) against the fp32 one, paired by target (REPORT-ONLY)."""
import json, sys
import numpy as np
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from scmd.eval.passk import pass_at_k
from scmd.eval.v5e_score import bootstrap_means, ci_of, p_two_sided
R = "/data/scmd/scratch/v6/bridge-ref"
COL = "none.seed1.e100"
def load(p):
    return {o["target"]: (tuple(o[COL]), bool(o["floor"])) for o in map(json.loads, open(p))}
old, new = load(f"{R}/none-l1seq-s1-e100.per_target.jsonl"), load(f"{R}/none-l1seq-bf16cap256-s1-e100.per_target.jsonl")
keys = sorted(old)
assert set(keys) == set(new) and len(keys) == 1000
assert all(old[t][1] == new[t][1] for t in keys), "floor flags differ"
out = {"n_targets": len(keys), "bootstrap": {"resamples": 10000, "seed": 20261004, "ci": 0.95}, "pass_at_k": {}}
for k in (1, 8, 32, 128):
    a = np.array([pass_at_k(old[t][0][0], old[t][0][1], k) for t in keys])
    b = np.array([pass_at_k(new[t][0][0], new[t][0][1], k) for t in keys])
    d = b - a
    st = bootstrap_means(d, resamples=10000, seed=20261004)
    lo, hi = ci_of(st, 0.95)
    out["pass_at_k"][k] = {"fp32": round(a.mean(), 5), "bf16_cap": round(b.mean(), 5), "delta": round(d.mean(), 5),
                           "ci95": [round(lo, 5), round(hi, 5)], "p": round(p_two_sided(st, float(d.mean())), 4)}
so = {t for t in keys if old[t][0][1] > 0}; sn = {t for t in keys if new[t][0][1] > 0}
out["solved_targets"] = {"fp32": len(so), "bf16_cap": len(sn), "both": len(so & sn), "only_fp32": len(so - sn),
                         "only_bf16_cap": len(sn - so)}
out["accepted_draws"] = {"fp32": sum(old[t][0][1] for t in keys), "bf16_cap": sum(new[t][0][1] for t in keys)}
print(json.dumps(out, indent=1))
