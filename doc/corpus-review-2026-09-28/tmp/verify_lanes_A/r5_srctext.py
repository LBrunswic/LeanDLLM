"""verify_lanes_A r5: LEXICAL keys from the records (the kind of instrument [S41] used): per row, the
whitespace-normalised proof_source and the statement with keyword + written name removed
(_from_source's rule), hashed. Rows found by decl ordinal."""
import json, pickle, hashlib, re, time, sys
import numpy as np
sys.path.insert(0,'/home/maxbrain/LeanDLLM/.claude/worktrees/v5c')
from scmd.data.premise import _from_source
t0=time.time()
ords=np.load('r2_rows.npz')['ords']; want={int(o):i for i,o in enumerate(ords.tolist())}
N=len(ords); pk=np.empty(N,dtype='S12'); sk=np.empty(N,dtype='S12')
WS=re.compile(r'\s+'); o=0
with open('/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl','rb') as fh:
    for raw in fh:
        for d in json.loads(raw).get('decls') or ():
            i=want.get(o)
            if i is not None:
                pk[i]=hashlib.blake2b(WS.sub(' ',d.get('proof_source') or '').strip().encode(),digest_size=12).digest()
                sk[i]=hashlib.blake2b(_from_source('X',d.get('stmt_source') or '').encode(),digest_size=12).digest()
            o+=1
print('done',round(time.time()-t0,1),file=sys.stderr)
np.savez('r5_lex.npz',proof=pk,stmt=sk)
