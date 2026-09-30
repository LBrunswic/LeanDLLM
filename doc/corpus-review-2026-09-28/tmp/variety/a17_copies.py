import json, collections, re, numpy as np
SH='/data/scmd/shards/corpus_v5c'; OUT='/data/scmd/scratch/v5c-review/tmp/variety'
A=json.load(open(f'{SH}/atlas.json')); z=np.load(f'{SH}/atlas.npz'); kk=np.load(f'{OUT}/a06_namekeys.npz')
role=z['role']; sk=z['solution_key']; SK=A['tables']['solution_key']
decls=open(f'{SH}/decls.txt',encoding='utf-8').read().split('\n')[:-1]
stm=kk['stmtN']; prf=kk['proofN']
H=np.where(role==2)[0]
# redundancy of exact (statement,proof) pairs among helpers
pk=np.char.add(stm[H],prf[H]); d=len(set(pk.tolist()))
print(f'helpers: exact (statement,proof) copies -> distinct {d} of {len(H)}; redundant {len(H)-d} ({100*(len(H)-d)/len(H):.2f}%)')
# local suffix after P2MW.S_<stem>.
suf=[]; nonstd=0
for i in H:
    n=decls[i]; stem='P2MW.S_'+SK[sk[i]]+'.'
    if n.startswith(stem): suf.append(n[len(stem):])
    else:
        # private helpers are demangled? keep full
        nonstd+=1; suf.append(None)
print('helper names not under P2MW.S_<stem>.:', nonstd)
files_by_suf=collections.defaultdict(set); rows_by_suf=collections.Counter()
for i,s in zip(H,suf):
    if s is None: continue
    files_by_suf[s].add(sk[i]); rows_by_suf[s]+=1
shared=[s for s,f in files_by_suf.items() if len(f)>=2]
rows_shared=sum(rows_by_suf[s] for s in shared)
print(f'distinct local suffixes {len(files_by_suf)}; shared by >=2 files {len(shared)}; helper rows carrying a shared suffix {rows_shared} ({100*rows_shared/len(H):.2f}%)')
# namespaces (first component of suffix when >1 component)
ns=collections.defaultdict(set)
for i,s in zip(H,suf):
    if s and '.' in s: ns[s.split('.')[0]].add(sk[i])
top=sorted(ns.items(), key=lambda kv:-len(kv[1]))[:15]
print('top helper sub-namespaces by number of solution files using them:', [(k,len(v)) for k,v in top])
# hex-like pipeline namespaces
hexy=[k for k in ns if re.fullmatch(r'[A-Za-z0-9]{4,8}', k) and re.search(r'[0-9]',k) and re.search(r'[A-Z]',k)]
print('hex-like sub-namespaces (>=1 digit & capital, 4-8 chars):', len(hexy), 'rows under them', sum(1 for i,s in zip(H,suf) if s and '.' in s and s.split('.')[0] in set(hexy)))
# statement-dup classes vs suffix sharing
cls=collections.Counter(stm[H].tolist())
dupstmt=np.array([cls[x]>=2 for x in stm[H].tolist()])
shs=set(shared)
sharedflag=np.array([s in shs if s else False for s in suf])
print(f'helper rows in a cross-row statement class: {dupstmt.sum()}; of those carrying a suffix shared across files: {(dupstmt&sharedflag).sum()} ({100*(dupstmt&sharedflag).sum()/dupstmt.sum():.1f}%)')
