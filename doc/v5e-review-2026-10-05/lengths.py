"""Lengths of corpus_v5e's served streams, for the network geometry (Lt, Lp, Ly).

[m] fitted print lengths from cst2k's provisional measurement (714 merges, release 4A texts);
[m] base-symbol lengths from build 5's stand-in view (one id per symbol, a constant one id);
[d] fitted estimates = base x the measured fitted/base ratio per stream class.
"""
import json, sys, numpy as np
from collections import defaultdict
V = "/data/scmd/scratch/v5e/view/v5e-ml-b5"
def rag(p, dt):
    d = np.fromfile(f"{p}.{ {'i32':'i32'}[dt] }", dtype=np.int32); o = np.fromfile(f"{p}.off", dtype=np.int64)
    return d, o
def q(a): a=np.asarray(a); return "/".join(str(int(x)) for x in np.percentile(a,[50,90,99])) + f" mean {a.mean():.1f} n {len(a)}"
def cov(a, cuts): a=np.asarray(a); return {c: round(float((a<=c).mean()),4) for c in cuts}
out = {}
# 1. fitted print lengths [m]
fit = defaultdict(list); base = defaultdict(list)
for line in open("/data/scmd/tok/cst2k_v1/measure_provisional/texts.jsonl"):
    r = json.loads(line)
    if "n_fit" not in r: continue
    k = r["w"].split(":")[-1] if r["s"] == "render" else "proof"
    fit[k].append(r["n_fit"]); base[k].append(r["n_base"])
ratio = {}
for k in fit:
    ratio[k] = sum(fit[k]) / sum(base[k])
    out[f"fitted_{k}"] = {"q": q(fit[k]), "ratio_fit_over_base": round(ratio[k], 4),
                         "cov": cov(fit[k], [64, 80, 96, 128, 160, 192, 256, 384, 512])}
rp = ratio.get("stmt", 0.514); rs = ratio.get("sig", 0.52); rpf = ratio.get("proof", 0.62)
# 2. stand-in view, base symbols
fam = np.fromfile(f"{V}/examples/family.u8", dtype=np.uint8)
_, to = rag(f"{V}/examples/target", "i32"); tl = np.diff(to)
_, po = rag(f"{V}/examples/proof", "i32"); pl = np.diff(po)
for f, name in ((0, "print"), (1, "term")):
    m = fam == f
    out[f"target_{name}_base"] = {"n": int(m.sum()), "q": q(tl[m])}
    est = tl[m] * (rp if f == 0 else rp)  # term ratio unmeasured: print's applied, flagged
    out[f"target_{name}_fitted_est"] = {"q": q(est), "cov": cov(est, [128, 192, 256, 384, 512, 768, 1024])}
out["proof_base"] = {"q": q(pl)}
pe = pl * rpf
out["proof_fitted_est"] = {"q": q(pe), "cov": cov(pe, [64, 96, 128, 192, 256, 384, 512])}
# padding share of a fixed canvas, and of power-of-two buckets
for L in (128, 256, 384):
    x = np.minimum(pe, L); out[f"proof_pad_frac_fixed_{L}"] = round(float(1 - x.sum() / (L * len(x))), 4)
b = np.maximum(16, 2 ** np.ceil(np.log2(np.maximum(pe, 1))))
b = np.minimum(b, 512); out["proof_pad_frac_pow2_cap512"] = round(float(1 - np.minimum(pe, b).sum() / b.sum()), 4)
# 3. universe slots: own segment vs with companions
uf = np.fromfile(f"{V}/universe/family.u8", dtype=np.uint8)
_, vo = rag(f"{V}/universe/view", "i32"); full = np.diff(vo)
sd, so = rag(f"{V}/universe/segs", "i32")
own = np.empty(len(full), dtype=np.int64)
for i in range(len(full)):
    s = sd[so[i]:so[i+1]].reshape(-1, 4)
    own[i] = s[0, 1] - s[0, 0] + 1  # + the slot's own handle
role = np.fromfile(f"{V}/universe/role.u8", dtype=np.uint8)
for f, name in ((0, "print"), (1, "term")):
    m = uf == f
    for lab, a in (("own", own[m]), ("with_companions", full[m])):
        est = a * rs
        out[f"slot_{name}_{lab}_base"] = {"q": q(a)}
        out[f"slot_{name}_{lab}_fitted_est"] = {"q": q(est), "cov": cov(est, [48, 64, 80, 96, 112, 128, 160, 192, 256])}
m = role == 3
out["slot_definition_with_companions_fitted_est"] = {"q": q(full[m] * rs), "cov": cov(full[m] * rs, [80, 128, 192, 256])}
json.dump(out, sys.stdout, indent=1, ensure_ascii=False)
