import numpy as np, json, re, collections
V="/data/scmd/scratch/v5e/view/v5e-ml-b5"
info={}
for l in open(f"{V}/consts.jsonl"):
    r=json.loads(l); info[r["c"]]=r
def rag(n): return np.fromfile(f"{V}/examples/{n}.i32",np.int32), np.fromfile(f"{V}/examples/{n}.off",np.int64)
fam=np.fromfile(f"{V}/examples/family.u8",np.uint8); const=np.fromfile(f"{V}/examples/const.i64",np.int64)
th,tho=rag("target_holes"); w,wo=rag("w"); ph,pho=rag("proof_holes")
kinds=collections.Counter(); inproof=collections.Counter(); wk=collections.Counter(); rows_w=set(); rows_t=set()
for i in range(len(fam)):
    T=info.get(int(const[i]),{}).get("name","")
    P=set(ph[pho[i]:pho[i+1]].tolist())
    for c in set(th[tho[i]:tho[i+1]].tolist()):
        n=info.get(int(c),{}).get("name","")
        if n.startswith(T+"."):
            suf=re.sub(r"\d+$","N",n[len(T)+1:]); kinds[suf]+=1; rows_t.add(i)
            if c in P: inproof[suf]+=1
    for c in w[wo[i]:wo[i+1]].tolist():
        r=info.get(int(c),{}); n=r.get("name","")
        if n.startswith(T+"."): wk[r.get("kind")]+=1; rows_w.add(i)
print("rows whose TARGET mentions a constant derived from itself:", len(rows_t))
print("  by suffix:", kinds.most_common(8))
print("  of those mentions, also cited by the proof:", sum(inproof.values()), inproof.most_common(5))
print("rows whose BASE (W) holds a constant derived from the target:", len(rows_w), "kinds:", dict(wk))
