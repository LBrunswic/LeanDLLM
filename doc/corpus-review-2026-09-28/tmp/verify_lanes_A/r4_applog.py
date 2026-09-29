"""verify_lanes_A r4: which append-log line (hence which GCP run) wrote each canonical record line.
Hash every append-log line (raw bytes) and match to the canonical lines' hashes (r1). Run boundaries
from pull.log: <29,235 = v2-v5 (stock, per doc/corpus-v5-gcp-run-2026-09-14-skeleton.md:33 and the
scmd/lean/corpus.py record_provenance docstring); 29,235..32,038 = v6 (skeleton, before the provenance
field existed, 379aded 2026-09-19); >=32,039 = v7/v8 (2026-09-20)."""
import pickle, hashlib, collections, time, sys, json
import numpy as np
t0=time.time()
A=pickle.load(open('r1_records.pkl','rb')); L=A['L']
want={}
for li,t in enumerate(L): want.setdefault(t[11],[]).append(li)
pos={}   # canonical line -> append-log index (last match)
lib_of={}
n=0
with open('/data/scmd/corpus/v5_p2m_gcp/records.jsonl','rb') as fh:
    for idx,raw in enumerate(fh):
        h=hashlib.blake2b(raw,digest_size=16).hexdigest()
        if h in want:
            for li in want[h]: pos[li]=idx
        n+=1
        if idx%10000==0: print(idx,round(time.time()-t0,1),file=sys.stderr,flush=True)
print('append-log lines',n,'canonical lines matched',len(pos),'of',len(L),file=sys.stderr)
r=np.load('r2_rows.npz'); M=pickle.load(open('r2_meta.pkl','rb'))
line=r['line']; lib=np.array(M['libn'])[r['lib_id']]
def run_of(ix):
    if ix is None: return 'unmatched'
    return 'v2-v5 (<29235)' if ix<29235 else ('v6 (29235-32038)' if ix<32039 else 'v7+ (>=32039)')
c=collections.Counter(); cl=collections.Counter()
for li in range(len(L)):
    if L[li][1]=='flt_p2m': cl[(run_of(pos.get(li)), L[li][2] or 'no-sha', L[li][5])]+=1
rowc=collections.Counter()
for i,li in enumerate(line.tolist()):
    rowc[(lib[i], run_of(pos.get(li)), L[li][2][:8] if L[li][2] else 'none')]+=1
print(json.dumps({'p2m_lines_by_run':{str(k):v for k,v in cl.items()},'rows_by_lib_run_sha':{str(k):v for k,v in sorted(rowc.items())}},indent=1))
pickle.dump(pos,open('r4_pos.pkl','wb'))
print('done',round(time.time()-t0,1),file=sys.stderr)
