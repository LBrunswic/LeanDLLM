"""E4's candidate definitions against the eqns measurement's input (`../eqns/eqns.out.gz`): which
candidates the measurement did not ask about, and how often the kernel needed one.
usage: python3 candidates_vs_eqns.py e4.jsonl.gz ../eqns/eqns.out.gz"""
import collections, gzip, json, sys
rows = [json.loads(l) for l in gzip.open(sys.argv[1], "rt") if l.strip()]
asked = {json.loads(l)["def"] for l in gzip.open(sys.argv[2], "rt") if l.strip()}
cands = {c[0] for r in rows for c in r.get("candidates") or []}
outside = sorted(cands - asked)
needs = collections.Counter()
rows_with = set()
for r in rows:
    for d in (r.get("needs_body") or []) + ((r.get("statement") or {}).get("needs_body") or []):
        if d in set(outside):
            needs[d] += 1
            rows_with.add((r["target"], tuple(r.get("strata", []))))
n_need = sum(len(r.get("needs_body") or []) + len((r.get("statement") or {}).get("needs_body") or []) for r in rows)
print(json.dumps({"n_candidate_definitions": len(cands), "outside_eqns_input": len(outside),
                  "outside_needed": len(needs), "need_occurrences_outside": sum(needs.values()),
                  "need_occurrences_all": n_need, "rows_with_an_outside_need": len(rows_with),
                  "uniform_rows_with_an_outside_need": sum(1 for _, s in rows_with if "uniform" in s),
                  "outside_by_root": dict(collections.Counter(d.split(".")[0] for d in outside).most_common()),
                  "top_outside_needs": needs.most_common(10)}, indent=1))
