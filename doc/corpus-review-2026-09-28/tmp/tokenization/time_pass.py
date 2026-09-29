import json, time, sys
t=time.time(); n=0; nd=0
with open("/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl","r",encoding="utf-8") as fh:
    for line in fh:
        r=json.loads(line); n+=1; nd+=len(r.get("decls") or ())
print(n, nd, round(time.time()-t,1))
