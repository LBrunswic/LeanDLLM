"""Coverage of each served stream at candidate caps, in the FITTED cst2k (cst2k_v2 measure, 2026-10-05) [m].
Every text of release-b5 that encodes, before the view's refuse/cut decisions."""
import json, collections, numpy as np
L=collections.defaultdict(list)
for line in open("/data/scmd/tok/cst2k_v2/measure/texts.jsonl"):
    r=json.loads(line)
    if "n_fit" not in r: continue
    s=r["s"]; w=r["w"]
    k = f"render:{w.split(':')[-1]}" if s=="render" else ("proof" if s=="proof" else f"term:{w.split(':')[0]}")
    L[k].append(r["n_fit"])
caps=[32,48,64,80,96,128,192,256,384,512,768,1024,2048]
out={}
for k,a in sorted(L.items()):
    a=np.array(a)
    out[k]={"n":len(a),"p50_p90_p99_max":[int(x) for x in np.percentile(a,[50,90,99,100])],"mean":round(float(a.mean()),1),
            "cov":{c: round(float((a<=c).mean()),4) for c in caps},
            "mean_real_at_cap":{c: round(float(np.minimum(a,c).mean()),1) for c in (64,80,128,192,256,512)}}
print(json.dumps(out,indent=1))
