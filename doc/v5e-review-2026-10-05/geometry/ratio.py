"""Encoder vs decoder ("reasoning") split, in parameters [m-derived] and in training compute [d].

Compute per example follows `flops_per_example`'s terms, split three ways:
  encoder      = projections + FFN + self-attention over target and every slot token;
  dec_read     = the decoder's cross-attention K/V projections of the memory + cross scores
                 (decoder weights spent READING the encoder's output, ∝ memory size);
  dec_reason   = the decoder's work on proof positions: self-attention projections and scores,
                 cross-attention Q/O, FFN (∝ Ly) — the part that writes the proof;
  head         = output and pointer heads.
Parameters: encoder layer 3,147,776; decoder layer 4,197,376 at d 512 (counted from the built
pilot_v5e); the rest (embeddings, index table, pointer, positions) 2,957,825 at V 2,560.
"""
import json, gzip, sys, numpy as np
recs = json.load(gzip.open("geom_view.json.gz","rt"))["recs"]
def p2(x, lo=16, hi=None):
    b = max(lo, 1 << int(np.ceil(np.log2(max(x, 1))))); return min(b, hi) if hi else b
def comps(d, ne, nd, lt, ly, sl, K, V):
    S = sum(sl); mem = lt + S; dd = d*d
    enc = 2*12*dd*(lt+S)*ne + 4*d*(lt*lt + sum(l*l for l in sl))*ne
    read = 2*2*dd*mem*nd + 4*ly*mem*d*nd
    reason = 2*14*dd*ly*nd + 4*ly*ly*d*nd
    head = 2*d*V*ly + 2*dd*(2*ly+K) + 2*ly*K*d
    return np.array([enc, read, reason, head]) * 3
ENC_L, DEC_L = 3_147_776, 4_197_376
def params(ne, nd, V):
    other = 2_957_825 + (V - 2560) * 512
    return ne*ENC_L, nd*DEC_L, other
rows = []
# corpus_v2 pilot: V 16,384, Lt 128, K 64 padded at Lp 80, Ly 384, no bucketing
f = comps(512, 4, 6, 128, 384, [80]*64, 64, 16384); rows.append(("corpus_v2 pilot (V 16,384 · K64×Lp80 · Ly384)", 4, 6, 16384, f))
def v5e(name, ne, nd, pol):
    tot = np.zeros(4)
    for r in recs:
        if pol == "P0":
            tot += comps(512, ne, nd, 256, 384, [80]*r["K"], r["K"], 2560)
        else:
            tot += comps(512, ne, nd, p2(r["lt"], 32, 1024), p2(r["ly"]+1, 16, 512), [min(l, 256) for l in r["full"]], r["K"], 2560)
    rows.append((name, ne, nd, 2560, tot/len(recs)))
v5e("v5e shipped (Lt256 · Lp80 padded · Ly384)", 4, 6, "P0")
for ne, nd in [(4,6),(6,6),(4,8),(3,8),(2,9),(3,10),(2,12),(4,10)]:
    v5e(f"v5e packed cap256 · bucketed canvases", ne, nd, "P3")
base = rows[1][4].sum()
print(f"{'geometry':48s} {'shape':6s} {'params':>8s} {'enc:dec params':>14s} | {'GFLOP/ex':>8s} {'×v5e':>5s} | compute share: enc / dec-read / dec-reason / head | reason:enc")
for name, ne, nd, V, f in rows:
    pe, pd, po = params(ne, nd, V); tot = f.sum(); s = f/tot
    print(f"{name:48s} {ne}+{nd:<4d} {(pe+pd+po)/1e6:7.2f}M {pe/pd:13.2f} | {tot/1e9:8.0f} {tot/base:5.2f} | "
          f"{s[0]:.3f} / {s[1]:.3f} / {s[2]:.3f} / {s[3]:.3f} | {f[2]/f[0]:.2f}")
