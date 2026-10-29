"""NC-11 over EVERY row of v5d-mathlibonly, with LeanDLLM's own instrument, exactly as
tools/corpus/compliance_bundle.py::database_bundle builds the rows (members=None takes every row)
and compliance.database_views / database_name_universe read them. One JSON line per hit
(hits.jsonl), and a summary (summary.json). Run on the remote: the bundle holds every row and the
reader's render index (~17 GB)."""
import collections, json, sys, time
sys.path.insert(0, "/home/jiaming/scmd/v5d-ml/LeanDLLM")
sys.path.insert(0, "/home/jiaming/scmd/v5d-ml/LeanDLLM/tools/corpus")
from compliance_bundle import database_bundle
from scmd.data.compliance import database_views, database_name_universe, unreferenced_occurrences
REL = "/home/jiaming/scmd/v5d-ml/releases/v5d-mathlibonly-258bae4d0f4e1d05"
OUT = "/home/jiaming/scmd/v5d-ml/review/nc11"
t0 = time.time()
b = database_bundle(REL, None, None)
status = {r["row"]: r["status"] for r in b["rows"]}
print("bundle", len(b["rows"]), "rows,", len(b["name_table"]), "names", round(time.time() - t0), "s", flush=True)
uni = database_name_universe(b)
amb = frozenset(b["declared_ambient"])
n_rows, n_hit_rows, shapes, by_status = 0, 0, collections.Counter(), collections.Counter()
with open(OUT + "/hits.jsonl", "w") as fh:
    for v in database_views(b):
        n_rows += 1
        by_status[status[v.row]] += 1
        hits = unreferenced_occurrences(v, uni, amb)
        if hits:
            n_hit_rows += 1
        for h in hits:
            text = v.target if h.part == "target" else v.proof
            shapes[(status[v.row], h.part, h.shape or "UNRECORDED")] += 1
            fh.write(json.dumps({"row": v.row, "status": status[v.row], "module": v.module, "name": v.name,
                                 "part": h.part, "token": h.token, "constant": h.constant, "start": h.start,
                                 "shape": h.shape, "gap": h.gap,
                                 "context": text[max(0, h.start - 80):h.start + len(h.token) + 80]},
                                ensure_ascii=False) + "\n")
json.dump({"database_id": b["database_id"], "n_rows_scanned": n_rows, "rows_by_status": by_status,
           "n_rows_with_hits": n_hit_rows,
           "hits_by_status_part_shape": {"|".join(k): v for k, v in sorted(shapes.items())},
           "wall_s": round(time.time() - t0), "leandllm": open("/home/jiaming/scmd/v5d-ml/LeanDLLM/COMMIT").read().strip() + " + UNCOMMITTED.patch (view: skip const-null option occurrences)"},
          open(OUT + "/summary.json", "w"), indent=1)
print("done", n_rows, n_hit_rows, round(time.time() - t0), "s")
