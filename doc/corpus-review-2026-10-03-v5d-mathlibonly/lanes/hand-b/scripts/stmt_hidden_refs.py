"""For each hand-b row with a statement render: the kernel references reached by the STATEMENT
(side 1 or 3) that no statement span names, excluding role `instance` (instance arguments are implicit
by design). Reads dossiers only. Writes stmt_hidden_refs.json and prints rows with hidden refs."""
import collections
import json
from pathlib import Path
ROOT = Path("/data/scmd/scratch/v5d/ml-review")
rows = json.load(open(ROOT / "sample.json"))["hand-b"]
res, by_name, by_role = {}, collections.Counter(), collections.Counter()
n_rows = n_with = n_refs = n_hidden = 0
for r in rows:
    j = json.load(open(ROOT / "dossiers" / f"{r}.json"))
    st = j.get("statement")
    if not st or not st.get("text") or j["status"] != "ok":
        continue
    n_rows += 1
    spanned = {s[4] for s in st["spans"] if s[3] is not None}
    want = [(n, role) for _, role, side, n in j["kernel"]["references"] if side in (1, 3) and role != "instance"]
    hidden = sorted({(n, role) for n, role in want if n not in spanned})
    n_refs += len(want)
    n_hidden += len(hidden)
    res[r] = {"n_stmt_refs_noninstance": len(want), "hidden": hidden}
    if hidden:
        n_with += 1
        for n, role in hidden:
            by_name[n] += 1
            by_role[role] += 1
        print(r, j["name"], "| hidden:", [f"{n} ({role})" for n, role in hidden])
summary = {"n_ok_rows_with_statement": n_rows, "n_rows_with_hidden": n_with,
           "n_stmt_refs_noninstance": n_refs, "n_hidden": n_hidden,
           "hidden_by_name": by_name.most_common(), "hidden_by_role": by_role.most_common()}
print(json.dumps(summary, indent=1, ensure_ascii=False))
json.dump({"summary": summary, "rows": res}, open(ROOT / "lanes/hand-b/stmt_hidden_refs.json", "w"),
          indent=1, ensure_ascii=False)
