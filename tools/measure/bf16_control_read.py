"""perf/draw-speed: read the bf16 control against A1's [S50] fp32 headline (REPORT-ONLY; doc/draw-speed-2026-11-02.md §4).

Usage: python tools/measure/bf16_control_read.py > control_read.json  (paths are the 2026-11-03 node1 jobs').
"""
import json, sys
from collections import defaultdict
import numpy as np
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2]))
from scmd.eval.passk import pass_at_k
from scmd.eval.v5e_score import bootstrap_means, ci_of, p_two_sided

FP = ("/data/scmd/data/s50_v1/draws/a1/seed1/epoch30/mathlib/draws.jsonl",
      "/data/scmd/data/s50_v1/verdicts/a1/seed1/epoch30/mathlib.jsonl")
BF = ("/data/scmd/scratch/v6/perf-draw/control-a1-bf16/draws/a1/seed1/epoch30/mathlib/draws.jsonl",
      "/data/scmd/scratch/v6/perf-draw/control-a1-bf16/verdicts/a1/seed1/epoch30/mathlib.jsonl")
KS, RES, SEED, CI, CAP = (1, 8, 32, 128), 10000, 20261004, 0.95, 256

def load(dp, vp):
    V = {}
    for l in open(vp):
        r = json.loads(l); V[(r["target"], r["proof_sha"])] = r["verdict"]
    per = defaultdict(list); st = defaultdict(int); n = 0
    for l in open(dp):
        r = json.loads(l); n += 1
        if r.get("decode_error") is not None or r.get("text") is None:
            v = "decode_error"
        else:
            v = V.get((r["target"], r["proof_sha"]), "unverified")
        st["v_" + v] += 1
        eos = r.get("first_eos") is not None
        st["eos"] += eos; st["nonterm"] += not eos
        st["pad_interior_draws"] += int(r.get("n_pad_interior", 0) > 0)
        st["n_real_sum"] += r["n_real"]
        per[r["target"]].append((int(r["draw"]), v == "accepted", r.get("done_step", "absent"), r["n_real"]))
    return per, st, n

fp, sfp, nfp = load(*FP)
bf, sbf, nbf = load(*BF)
keys = sorted(set(fp) & set(bf))
assert len(keys) == len(fp) == len(bf) == 961, (len(keys), len(fp), len(bf))
out = {"n_targets": len(keys), "n_draws": {"fp32": nfp, "bf16": nbf}, "bootstrap": {"resamples": RES, "seed": SEED, "ci": CI}}

def c_of(rows, keep=lambda x: True):
    return sum(1 for d, ok, ds, nr in rows if ok and keep((d, ok, ds, nr)))

kept = lambda x: x[2] is not None and x[2] != "absent" and x[2] <= CAP
pk = {}
for k in KS:
    a = np.array([pass_at_k(160, c_of(fp[t]), k) for t in keys])
    b = np.array([pass_at_k(160, c_of(bf[t]), k) for t in keys])
    bc = np.array([pass_at_k(160, c_of(bf[t], kept), k) for t in keys])
    d = b - a
    stats = bootstrap_means(d, resamples=RES, seed=SEED)
    lo, hi = ci_of(stats, CI)
    dc = bc - b
    sc = bootstrap_means(dc, resamples=RES, seed=SEED)
    clo, chi = ci_of(sc, CI)
    pk[k] = {"fp32": round(a.mean(), 5), "bf16": round(b.mean(), 5), "bf16_minus_fp32": round(d.mean(), 5),
             "ci95": [round(lo, 5), round(hi, 5)], "p": round(p_two_sided(stats, float(d.mean())), 4),
             "bf16_capped": round(bc.mean(), 5), "cap_minus_uncapped": round(dc.mean(), 5),
             "cap_ci95": [round(clo, 5), round(chi, 5)]}
out["pass_at_k"] = pk
sol_fp = {t for t in keys if c_of(fp[t]) > 0}
sol_bf = {t for t in keys if c_of(bf[t]) > 0}
sol_bfc = {t for t in keys if c_of(bf[t], kept) > 0}
out["solved_targets"] = {"fp32": len(sol_fp), "bf16": len(sol_bf), "both": len(sol_fp & sol_bf),
                         "only_fp32": len(sol_fp - sol_bf), "only_bf16": len(sol_bf - sol_fp)}
def rates(st, n):
    return {"accepted": st["v_accepted"], "accepted_frac": round(st["v_accepted"] / n, 5),
            "rejected": st["v_rejected"], "unverified": st["v_unverified"], "decode_error": st["v_decode_error"],
            "eos_rate": round(st["eos"] / n, 5), "nonterm_rate": round(st["nonterm"] / n, 5),
            "pad_interior_draw_frac": round(st["pad_interior_draws"] / n, 5),
            "n_real_mean": round(st["n_real_sum"] / n, 2)}
out["draw_stats"] = {"fp32": rates(sfp, nfp), "bf16": rates(sbf, nbf)}
# the cap, read exactly from done_step on the bf16 draws
allrows = [x for t in keys for x in bf[t]]
assert all(x[2] != "absent" for x in allrows), "bf16 records lack done_step"
ab = [x for x in allrows if not kept(x)]
out["cap_256_on_bf16"] = {"aborted": len(ab), "aborted_frac": round(len(ab) / len(allrows), 5),
                          "never_done": sum(1 for x in ab if x[2] is None),
                          "accepted_draws_lost": sum(1 for x in ab if x[1]),
                          "accepted_draws_total": sum(1 for x in allrows if x[1]),
                          "solved_targets_uncapped": len(sol_bf), "solved_targets_capped": len(sol_bfc),
                          "solved_targets_lost": sorted(sol_bf - sol_bfc)}
print(json.dumps(out, indent=1))
