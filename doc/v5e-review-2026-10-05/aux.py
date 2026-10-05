import numpy as np, json, re, collections
V="/data/scmd/scratch/v5e/view/v5e-ml-b5"
names={}
for l in open(f"{V}/consts.jsonl"):
    r=json.loads(l); names[r["c"]]=r["name"]
def rag(n): return np.fromfile(f"{V}/examples/{n}.i32",np.int32), np.fromfile(f"{V}/examples/{n}.off",np.int64)
fam=np.fromfile(f"{V}/examples/family.u8",np.uint8); const=np.fromfile(f"{V}/examples/const.i64",np.int64)
th,tho=rag("target_holes"); w,wo=rag("w")
aux=re.compile(r"(\._proof_\d+|\.match_\d+|\._aux|\.proof_\d+|_auxLemma|\._lambda|\._unary|\._sunfold|\.eq_\d+|\.eq_def)")
cnt=collections.Counter(); ex=collections.defaultdict(list)
n=len(fam)
for i in range(n):
    T=names.get(int(const[i]),"")
    f=["print","term"][fam[i]]
    th_names=[names.get(int(c),"") for c in th[tho[i]:tho[i+1]]]
    w_names=[names.get(int(c),"") for c in w[wo[i]:wo[i+1]]]
    if any(aux.search(x) for x in th_names): cnt[f+": target mentions an aux constant"]+=1; ex[f+"_t"].append((T,[x for x in th_names if aux.search(x)][:3]))
    own=[x for x in th_names if x.startswith(T+".")]
    if own: cnt[f+": target mentions a constant derived from ITSELF"]+=1; ex[f+"_self"].append((T,own[:3]))
    wown=[x for x in w_names if x.startswith(T+".")]
    if wown: cnt[f+": BASE (W) holds a constant derived from the target"]+=1; ex[f+"_w"].append((T,wown[:3]))
print("examples:", n, dict(collections.Counter(["print","term"][x] for x in fam)))
for k,v in sorted(cnt.items()): print(k, v)
for k,v in ex.items(): print(k, v[:4])
