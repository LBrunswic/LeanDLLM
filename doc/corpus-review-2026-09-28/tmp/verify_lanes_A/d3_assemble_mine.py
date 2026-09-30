"""D3: my own assembly harness through the REPO's assemble() (the object measured), with MY row sample
(seed 4242), MY assembly seed/epoch (seed=3, epoch=5), MY ranker (seeded random tie-break) and features.
Candidates = slots the target does not point at; positives = proof-pointed gold (R-precision)."""
import sys, re, json, time, argparse, collections, pickle
import numpy as np
from pathlib import Path
sys.path.insert(0,'/home/maxbrain/LeanDLLM/.claude/worktrees/v5c')
from scmd.common.paths import load_host_config
from scmd.data.shard import ShardReader
from scmd.data.distractors import PremisePools, DistractorError
from scmd.data.assemble import assemble
from scmd.data.cli import _corpus_inputs, premise_universe, _modules_of, _name_pool, hypo_bank_path
from scmd.data.premise import SOURCE, HYP, premise_rest
from scmd.tok.align import encode_continuation
from scmd.tok.pure import PureTokenizer
which=sys.argv[1]; NROWS=int(sys.argv[2]) if len(sys.argv)>2 else 1500
t0=time.time(); cfg=load_host_config()
HYPFORM = re.compile(r'^ : (?:∀ |[({\[⦃][^)}\]⦄]*[)}\]⦄] → )|Type u_\d|Sort u_\d|nat_lit|\binst : |\bself : ')
tok=PureTokenizer.from_artifact('ms16k')
if which=='v2':
    _c, records, deps_path = _corpus_inputs(argparse.Namespace(host='', records='', deps='', shard='corpus_v2'))
    reader=ShardReader(Path(cfg.shard_root)/'corpus_v2')
    types,_=premise_universe(records, deps_path)
    rests={n: premise_rest(n,pp,style=SOURCE,stmt_source=src) for n,(pp,src) in types.items()}
    from scmd.tok.corpus import load_deps
    dep_of=load_deps(deps_path); row_deps=lambda i: list(dep_of.get(reader.decls[i],()))
    module_of=_modules_of(records, set(rests)|set(reader.decls))
    from scmd.lean.hypo import load_bank
    bank={n:r.hyp_type for n,r in load_bank(hypo_bank_path(cfg)).items()}
else:
    reader=ShardReader('/data/scmd/shards/corpus_v5c', check_geometry=False)
    A=pickle.load(open('r1_records.pkl','rb')); dn=A['dn']; dline=A['dline']; dflag=A['dflag']; texts=A['texts']; L=A['L']
    names_=pickle.load(open('r0_deps.pkl','rb'))['names']; rr=dict(np.load('r2_rows.npz')); off=rr['dep_off']; flat=rr['dep_flat']
    rests={}; module_of={}
    for o,n in enumerate(dn):
        if n not in module_of: module_of[n]=L[dline[o]][0]
        if (dflag[o]&4) and n not in rests and o in texts:
            rests[n]=premise_rest(n,texts[o][0],style=SOURCE,stmt_source=texts[o][1])
    del texts, A
    row_deps=lambda i: [names_[x] for x in flat[off[i]:off[i+1]].tolist()]
    from scmd.lean.hypo import load_bank
    bank={n:r.hyp_type for n,r in load_bank('/data/scmd/data/v5c/bank_merged_v5c.jsonl').items()}
print(which,'universe',len(rests),'modules',len(module_of),round(time.time()-t0,1),flush=True)
pools=PremisePools.build(module_of, drawable=set(rests))
G=reader.manifest.geometry; V=G.vocab_size; BUDGET=G.lp-G.name_lp
class Lazy(dict):
    def get(self,n,default=None):
        if n in self: return self[n]
        r=rests.get(n)
        if r is None: return default
        self[n]=t=encode_continuation(tok,r)[:BUDGET]; return t
st=Lazy()
from scmd.tok.hf import LeanTokenizer
htok=LeanTokenizer.from_artifact('ms16k')
pool,_=_name_pool(cfg, htok, seed=0)
rng=np.random.default_rng(4242); sample=sorted(int(x) for x in rng.choice(len(reader),NROWS,replace=False))
tie=np.random.default_rng(99)
res=collections.defaultdict(lambda:[0,0,[]]); fails=0; comp=collections.Counter()
for prog in (0.0,1.0):
    for i in sample:
        ex=reader.example(i); ex['deps']=row_deps(i)
        try: a=assemble(ex,pools=pools,slot_tokens=st,vocab_size=V,names=pool,hard=(),progress=prog,seed=3,epoch=5,example_id=i,lp=G.lp)
        except DistractorError: fails+=1; continue
        tp={int(x)-V for x in a.target if x>=V}; pp_={int(x)-V for x in a.proof if x>=V}
        T=set(int(x) for x in a.target if 7<x<V)
        cand=[]
        for s in range(a.k):
            if s in tp: continue
            nm=a.names[s]; nlen=len(htok.encode(a.slot_names[s])); rest=[int(t) for t in a.premises[s]][nlen:]; rs=set(rest)
            txt=rests.get(nm) or (premise_rest(nm,bank[nm],style=HYP) if nm in bank else '')
            gold=a.tiers[s]=='gold'
            cand.append((bool(HYPFORM.search(txt)), len(rs&T)/len(rs) if rs else 0.0, tie.random(), gold and s in pp_))
            comp[(prog,a.tiers[s])]+=1
        m=sum(c[3] for c in cand)
        if not m or m==len(cand): continue
        for key,fn in [('regex_then_cont',lambda c:(c[0],c[1],c[2])),('cont_only',lambda c:(c[1],c[2])),('regex_only',lambda c:(c[0],c[2]))]:
            top=sorted(cand,key=fn,reverse=True)[:m]; R=res[(prog,key)]; R[0]+=sum(c[3] for c in top); R[1]+=m; R[2].append(m/len(cand))
out={}
for k in sorted(res):
    h,t_,ch=res[k]; c=float(np.mean(ch)); rp=h/t_; out[str(k)]=(round(rp,4),round(c,4),round((rp-c)/(1-c),3),len(ch))
    print(which,k,'R-prec',round(rp,4),'chance',round(c,4),'normalised',round((rp-c)/(1-c),3),'rows',len(ch),flush=True)
print(which,'fails',fails,'tier mix',{str(k):v for k,v in comp.items()},round(time.time()-t0,1))
json.dump(out,open(f'd3_mine_{which}.json','w'),indent=1)
