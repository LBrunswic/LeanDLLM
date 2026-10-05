"""Price slot/length policies x model shapes on the sampled real loads (geom_view.json). [d]

FLOPs follow `scmd.train.run.flops_per_example`, generalised to ragged slots: the encoder's token
count is the sum of per-slot lengths, its attention the sum of per-slot length^2, and the decoder's
memory the target plus every slot token. Backward = 2x forward. Time = FLOPs / achieved TFLOP/s,
where achieved is calibrated on the RTX 5080 probe of the shipped geometry (52-69 TFLOP/s by K).
Bucketed canvases are priced per example at their power-of-two bucket (an optimistic bound: a
real batch pads to its longest member unless batches are length-sorted).
"""
import json, sys, numpy as np
D = json.load(__import__("gzip").open(sys.argv[1], "rt") if sys.argv[1].endswith(".gz") else open(sys.argv[1])); recs = D["recs"]
fit = json.load(open("fit_cov.json")) if len(sys.argv) < 3 else None
V_OUT = 2560
ACH = {16: 52.1, 32: 59.2, 64: 62.9, 128: 68.5}   # TFLOP/s achieved, 5080, shipped geometry [m]
def p2(x, lo=16, hi=None):
    b = max(lo, 1 << int(np.ceil(np.log2(max(x, 1)))))
    return min(b, hi) if hi else b
def flops(d, ne, nd, lt, ly, slot_lens, K):
    S = sum(slot_lens); mem = lt + S; dd = d * d
    f = (2 * 12 * dd * mem * ne + 4 * d * (lt * lt + sum(l * l for l in slot_lens)) * ne
         + 2 * (14 * dd * ly + 2 * dd * mem) * nd + 4 * ly * ly * d * nd + 4 * ly * mem * d * nd
         + 2 * d * V_OUT * ly + 2 * dd * (2 * ly + K) + 2 * ly * K * d)
    return 3 * f
POL = {
 "P0 shipped: Lt256 · Lp80 padded · Ly384":           dict(lt="fix256", slot=("pad", 80), ly="fix384"),
 "P1 buckets: Lt p2≤256 · Lp80 padded · Ly p2≤512":   dict(lt="p2_256", slot=("pad", 80), ly="p2_512"),
 "P2 packed cap128 · Lt p2≤256 · Ly p2≤512":          dict(lt="p2_256", slot=("pack", 128), ly="p2_512"),
  "P5 slot p2-buckets 16..256 · Lt p2≤1024 · Ly p2≤512": dict(lt="p2_1024", slot=("p2", 256), ly="p2_512"),
 "P3 packed cap256 · Lt p2≤256 · Ly p2≤512":          dict(lt="p2_256", slot=("pack", 256), ly="p2_512"),
 "P4 packed cap256 · Lt p2≤1024 · Ly p2≤512":         dict(lt="p2_1024", slot=("pack", 256), ly="p2_512"),
}
SHAPES = [(512, 4, 6), (512, 6, 6), (512, 8, 8)]
def lt_of(r, how):
    if how == "fix256": return 256
    if how == "p2_256": return p2(r["lt"], 32, 256)
    return p2(r["lt"], 32, 1024)
def ly_of(r, how):
    return 384 if how == "fix384" else p2(r["ly"] + 1, 16, 512)   # +1: an explicit <eos>
print(f"view {D['view']}  sampled loads {D['n']}")
K = np.array([r["K"] for r in recs]); print("K mix", {int(k): round(float((K == k).mean()), 3) for k in (16, 32, 64, 128)},
      "slots p50/p90", *np.percentile([r["n"] for r in recs], [50, 90]))
own = np.concatenate([r["own"] for r in recs]); full = np.concatenate([r["full"] for r in recs])
print("slot own p50/p90/p99", *np.percentile(own, [50, 90, 99]).astype(int), "| with companions", *np.percentile(full, [50, 90, 99]).astype(int))
base = None
for name, P in POL.items():
    for (d, ne, nd) in SHAPES:
        tot = 0.0; t_s = 0.0
        for r in recs:
            kind, cap = P["slot"]
            if kind == "pad":
                sl = [cap] * r["K"]
            elif kind == "p2":
                sl = [p2(min(l, cap), 16, cap) for l in r["full"]]
            else:
                sl = [min(l, cap) for l in r["full"]]
            f = flops(d, ne, nd, lt_of(r, P["lt"]), ly_of(r, P["ly"]), sl, r["K"])
            tot += f; t_s += f / (ACH[r["K"]] * 1e12)
        g = tot / len(recs) / 1e9; ms = t_s / len(recs) * 1e3
        if base is None: base = ms
        kind, cap = P["slot"]
        whole_own = float((own <= cap).mean()); whole_full = float((full <= cap).mean())
        print(f"{name:52s} {d}/{ne}+{nd}: {g:7.0f} GFLOP/ex  {ms:6.2f} ms/ex  x{ms/base:4.2f}  "
              f"slots: own whole {whole_own:.3f}, with companions whole {whole_full:.3f}")
