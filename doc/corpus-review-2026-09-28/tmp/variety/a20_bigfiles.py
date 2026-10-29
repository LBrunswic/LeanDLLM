import os, json, collections, numpy as np
ROOT='/data/scmd/lean/library-v4.33.1/flt'
SH='/data/scmd/shards/corpus_v5c'
A=json.load(open(f'{SH}/atlas.json')); z=np.load(f'{SH}/atlas.npz'); MOD=A['tables']['module']
rows_by_mod=collections.Counter(MOD[x] for x in z['module'].tolist())
big=[]; sizes={}
for dp,dn,fn in os.walk(f'{ROOT}/P2M/Sol'):
    for f in fn:
        if f.endswith('.lean'):
            p=os.path.join(dp,f); s=os.path.getsize(p)
            mod='P2M.Sol.'+os.path.relpath(p, f'{ROOT}/P2M/Sol')[:-5].replace('/','.')
            sizes[mod]=s
            if s>262144: big.append((s,mod))
big.sort(reverse=True)
em=[(s,m,rows_by_mod[m]) for s,m in big]
print('P2M/Sol files >256KB:', len(big), '; of which emit rows:', sum(1 for _,_,r in em if r>0), '; rows from them:', sum(r for _,_,r in em))
print('largest:', em[:5])
# rows vs file size deciles
mods=[m for m in sizes]; s=np.array([sizes[m] for m in mods]); r=np.array([rows_by_mod[m] for m in mods])
for q in [50,90,99]:
    print(f'file-size p{q} {np.percentile(s,q):.0f} B')
order=np.argsort(s)[::-1]; cum=np.cumsum(r[order])
print('top 1% largest P2M files hold', round(100*cum[len(order)//100-1]/r.sum(),2),'% of P2M rows; top 10%:', round(100*cum[len(order)//10-1]/r.sum(),2),'%')
print('rows per KB overall', round(r.sum()/(s.sum()/1024),3), '; in >256KB files', round(sum(x for _,_,x in em)/(sum(a for a,_,_ in em)/1024),3))
SK=A['tables']['solution_key']; role=z['role']; sk=z['solution_key']
bigkeys=set(m[len('P2M.Sol.S_'):] for _,m in big)
shimkeys=set(SK[x] for x in sk[role==3].tolist()); solkeys=set(SK[x] for x in sk[role==1].tolist())
print('big-file problems with a shim row in v5c:', len(bigkeys & shimkeys), '; with a solution row:', len(bigkeys & solkeys), '; with any helper row:', len(bigkeys & set(SK[x] for x in sk[role==2].tolist())))
