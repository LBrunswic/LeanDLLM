"""NC-11 hits on the lead's 150-row database bundle (nc11/bundle150.json), with the suite's own functions,
and how they compare with nc11/hits.jsonl for the same rows."""
import json, sys
sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5d-view")
from scmd.data.compliance import database_views, database_name_universe, unreferenced_occurrences
b = json.load(open("/data/scmd/scratch/v5d/ml-review/nc11/bundle150.json"))
uni = database_name_universe(b); amb = frozenset(b["declared_ambient"])
mine = []
for v in database_views(b):
    for h in unreferenced_occurrences(v, uni, amb):
        mine.append((v.row, h.part, h.token, h.constant, h.start, h.shape))
rows = {r["row"] for r in b["rows"]}
lead = [(h["row"], h["part"], h["token"], h["constant"], h["start"], h["shape"])
        for h in map(json.loads, open("/data/scmd/scratch/v5d/ml-review/nc11/hits.jsonl")) if h["row"] in rows]
print("bundle150 hits", sorted(mine)); print("lead hits on these rows", sorted(lead)); print("equal", sorted(mine) == sorted(lead))
