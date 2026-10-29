"""Index every records.jsonl declaration whose full_name is a dep of (or is) one of my batch rows."""
import json, sys
from pathlib import Path
D = Path("/data/scmd/scratch/v5c-review/dossiers")
rows = [int(x) for x in open("/data/scmd/scratch/v5c-review/batches/batch_02.txt").read().split()]
names = set()
for i in rows:
    d = json.loads((D / f"row_{i}.json").read_text())
    names.add(d["decl"])
    names.update(s["premise"] for s in d["slots"] if s["premise"])
print("names", len(names), file=sys.stderr)
out = {}
ordinal = 0
with open("/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl", encoding="utf-8") as fh:
    for line in fh:
        for dd in (json.loads(line).get("decls") or ()):
            n = dd.get("full_name")
            if n in names:
                out.setdefault(n, []).append({"ord": ordinal, "module": dd.get("module"), "keyword": dd.get("keyword"),
                                              "has_pp": bool(dd.get("pp_type")), "file": dd.get("file"),
                                              "decl_start": dd.get("decl_start"), "decl_end": dd.get("decl_end"),
                                              "stmt_len": len(dd.get("stmt_source") or ""),
                                              "value_sep": dd.get("value_sep"),
                                              "proof_head": (dd.get("proof_source") or "")[:300],
                                              "stmt_source": dd.get("stmt_source") or ""})
            ordinal += 1
json.dump(out, open("/data/scmd/scratch/v5c-review/tmp/reviewer02/name_index.json", "w"), ensure_ascii=False)
print("done", len(out), ordinal, file=sys.stderr)
