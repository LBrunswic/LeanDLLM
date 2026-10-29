"""D3 ranker, recomputed: my own containment (from shard target tokens and my own slot renderings),
my own regex flags, seeded random tie-breaking, over the lane's assembled v5c BASEs (repo assemble())."""
import sys, json, pickle, collections
import numpy as np
sys.path.insert(0,'.'); sys.path.insert(0,'/home/maxbrain/LeanDLLM/.claude/worktrees/v5c')
from show import *
from scmd.tok.align import encode_continuation
from scmd.data.premise import SOURCE, premise_rest
A=pickle.load(open('r1_records.pkl','rb')); dn=A['dn']; dflag=A['dflag']; texts=A['texts']
first={}
for o,n in enumerate(dn):
    if dflag[o]&4 and n not in first: first[n]=o
H=pickle.load(open('d2_hits.pkl','rb')); hs=H['hit_src']; hb=H['hit_bank']
a=json.load(open('/data/scmd/scratch/v5c-review/tmp/distractors/assembled.json'))
cache={}
def dis_tokens(n):
    if n not in cache:
        pp,st=texts[first[n]]; cache[n]=encode_continuation(tok,premise_rest(n,pp,style=SOURCE,stmt_source=st))[:248]
    return cache[n]
rng=np.random.default_rng(7)
res=collections.defaultdict(lambda:[0,0,[]])
for row in a['rows']:
    if row['how']!='uniform': continue
    i=row['row']; t=np.asarray(ta[to[i]:to[i+1]]); T=set(int(x) for x in t if 7<x<V)
    T_noname=set(int(x) for x in encode_continuation(tok, target(i,named=False)[len(decls[i]):]) if 7<x<V) if False else None
    dl=[names[x] for x in deps(i)]; gidx={n:j for j,n in enumerate(dl)}; gs=slots(i)
    cand=[]
    for s in row['slots']:
        if s['t']: continue
        n=s['name']
        rest=gs[gidx[n]].tolist() if s['gold'] else dis_tokens(n)
        rs=set(rest); cont=len(rs&T)/len(rs) if rs else 0.0
        hyp=hb[n] if (n in hb and n not in hs) else hs[n]
        cand.append((hyp,cont,rng.random(),s['gold'] and s['p']))
    m=sum(1 for c in cand if c[3])
    if not m or m==len(cand): continue
    for key,fn in [('regex_then_cont',lambda c:(c[0],c[1],c[2])),('cont_only',lambda c:(c[1],c[2])),('regex_only',lambda c:(c[0],c[2]))]:
        top=sorted(cand,key=fn,reverse=True)[:m]
        R=res[(row['prog'],key)]; R[0]+=sum(1 for c in top if c[3]); R[1]+=m; R[2].append(m/len(cand))
for k in sorted(res):
    h,t_,ch=res[k]; c=float(np.mean(ch)); rp=h/t_
    print(k, 'R-precision', round(rp,4), 'chance', round(c,4), 'normalised', round((rp-c)/(1-c),3), 'rows', len(ch))
