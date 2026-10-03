"""V-refs REFS-05: NC-11 hits on bundle150, with the instrument's own functions (as the suite calls them)."""
import json, sys
sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5d-view")
from scmd.data.compliance import database_views, database_name_universe, unreferenced_occurrences
b = json.load(open("/data/scmd/scratch/v5d/ml-review/nc11/bundle150.json"))
uni = database_name_universe(b)
amb = frozenset(b.get("declared_ambient") or ())
n = 0
for v in database_views(b):
    n += 1
    for h in unreferenced_occurrences(v, uni, amb):
        print(v.row, v.name, h.part, h.token, h.constant, h.start, h.shape)
print("rows", n, "statuses", sorted({r.get("status") for r in b["rows"]}), "n_rows_in_bundle", len(b["rows"]))
