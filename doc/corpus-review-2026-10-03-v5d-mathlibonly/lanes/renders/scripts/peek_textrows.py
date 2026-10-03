import collections, json, sys
sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/lanes/renders/scripts")
from lib import text_rows
st = collections.Counter(); stmtf = collections.Counter(); chk = collections.Counter(); keys = collections.Counter()
ex = {}
for t in text_rows():
    st[t["status"]] += 1; stmtf[(t["status"], t.get("stmt"))] += 1; chk[(t["status"], t.get("check"))] += 1
    keys[tuple(sorted(t.keys()))] += 1
    if (t["status"], t.get("check")) not in ex: ex[(t["status"], t.get("check"))] = {k: (str(v)[:120]) for k, v in t.items()}
print(st); print(stmtf); print(chk); print(keys)
for k, v in ex.items(): print(k, v)
