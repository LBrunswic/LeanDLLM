"""verify_lanes_A r1: ONE streaming pass over canon_v9/records.jsonl (full JSON parse).
Per line: module, library, provenance, n_decls, ok, file, bytes. Per decl (file order = decl ordinal):
name, line, flags. Texts (pp_type, stmt_source) kept only for decls whose name is a cited dep and
that carry a pp_type (what premise_universe could pick). Output: r1_records.pkl"""
import json, pickle, time, sys, hashlib
t0=time.time()
REC='/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl'
D0=pickle.load(open('r0_deps.pkl','rb')); cited=set(D0['names']); del D0
L=[]   # per line tuples
dn=[]; dline=[]; dflag=[]; dmod={}; dkw=[]
texts={}  # decl ordinal -> (pp_type, stmt_source)
o=0
with open(REC,'rb') as fh:
    for li,raw in enumerate(fh):
        r=json.loads(raw)
        pv=r.get('provenance')
        L.append((r.get('module'), r.get('library'), (pv or {}).get('repl_binary_sha256'),
                  (pv or {}).get('repl_skeleton'), (pv or {}).get('code_sha'), 'provenance' in r,
                  len(r.get('decls') or ()), r.get('ok'), r.get('file'), r.get('source_bytes'),
                  r.get('elapsed_s'), hashlib.blake2b(raw,digest_size=16).hexdigest(), r.get('source_sha256')))
        m0=r.get('module')
        for d in r.get('decls') or ():
            nm=d.get('full_name'); dn.append(nm); dline.append(li)
            pp=d.get('pp_type')
            f=(1 if d.get('is_thm') else 0)|(2 if (d.get('proof_source') or '') else 0)|(4 if pp else 0)|(8 if d.get('is_private') else 0)
            dflag.append(f); dkw.append(d.get('keyword'))
            if d.get('module') and d.get('module')!=m0: dmod[o]=d.get('module')
            if pp and nm in cited:
                texts[o]=(pp, d.get('stmt_source') or '')
            o+=1
        if li%10000==0: print(li,o,round(time.time()-t0,1),file=sys.stderr,flush=True)
print('lines',len(L),'decls',o,'texts',len(texts),'decl-module != line-module',len(dmod),round(time.time()-t0,1),file=sys.stderr)
pickle.dump({'L':L,'dn':dn,'dline':dline,'dflag':dflag,'dkw':dkw,'dmod':dmod,'texts':texts},open('r1_records.pkl','wb'),protocol=5)
print('done',round(time.time()-t0,1),file=sys.stderr)
