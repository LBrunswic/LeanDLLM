import sys, os, json, pickle, random
import numpy as np, multiprocessing as mp
from collections import Counter, defaultdict
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
OUT=os.path.dirname(os.path.abspath(__file__)); SH="/data/scmd/shards/corpus_v5c"
def work(items):
    from scmd.lean.verify import strip_attributes
    import leanlex
    res=[]
    for key,stmt in items:
        s=strip_attributes(stmt)
        if "by" not in s: continue
        hz=leanlex.by_block_hazards(s)
        if not hz: continue
        cut=leanlex.body_start(s)
        c=Counter()
        for pos,kind,multi in hz:
            where='body' if (cut>=0 and pos>cut) else 'stmt'
            c[(kind,multi,where)]+=1
        res.append((key,dict(c)))
    return res
def main():
    blocks=pickle.load(open(f"{OUT}/idx_blocks.pkl","rb")); types=pickle.load(open(f"{OUT}/idx_types.pkl","rb"))
    pa=np.fromfile(f"{SH}/prov.u16",dtype=np.uint16); ords=(pa[0::2].astype(np.int64)<<16)|pa[1::2].astype(np.int64)
    need={(blocks[int(o)][0],blocks[int(o)][1]) for o in ords}
    writes=Counter()
    for line in open("/data/scmd/data/v5c/deps_ilean_v5c.jsonl"):
        rec=json.loads(line); mod=rec.get("module") or ""
        for d in rec.get("decls") or ():
            if (d.get("module") or mod,d["full_name"]) in need:
                for x in d.get("deps") or (): writes[x]+=1
    items=[(("t",r),blocks[int(o)][4]) for r,o in enumerate(ords)]+[(("p",p),types[p][1] or types[p][0]) for p in writes if p in types]
    ch=[items[i:i+5000] for i in range(0,len(items),5000)]
    T=Counter(); P=Counter(); PW=Counter(); samp=defaultdict(list)
    with mp.get_context("fork").Pool(12) as pool:
        for out in pool.imap(work,ch):
            for key,c in out:
                multi_rows=any(m for (k,m,w) in c)
                real=any(k!='benign' for (k,m,w) in c)
                real_multi=any(k!='benign' and m for (k,m,w) in c)
                real_stmt=any(k!='benign' and w=='stmt' for (k,m,w) in c)
                tag=[]
                if multi_rows: tag.append('has_by_newline')
                if multi_rows and real_multi: tag.append('by_newline_real')
                if multi_rows and not real_multi: tag.append('by_newline_all_benign')
                if real: tag.append('any_by_real')
                if real_stmt: tag.append('real_in_statement_proper')
                if real and not real_stmt: tag.append('real_only_in_carried_body')
                if multi_rows and any(k=='seq' and m for (k,m,w) in c): tag.append('by_newline_seq')
                if multi_rows and any(k=='dedent_follow' and m for (k,m,w) in c) and not any(k=='seq' and m for (k,m,w) in c): tag.append('by_newline_dedent_only')
                for tg in tag:
                    if key[0]=="t": T[tg]+=1; samp["t:"+tg].append(key[1])
                    else: P[tg]+=1; PW[tg]+=writes[key[1]]; samp["p:"+tg].append(key[1])
    print("targets", dict(T)); print("slots distinct", dict(P)); print("slot writes", dict(PW))
    rng=random.Random(20260928)
    json.dump({"targets":dict(T),"slots_distinct":dict(P),"slot_writes":dict(PW),
               "samples":{k:rng.sample(v,min(30,len(v))) for k,v in samp.items()}},open(f"{OUT}/t2_by.json","w"),indent=1,ensure_ascii=False)
main()
