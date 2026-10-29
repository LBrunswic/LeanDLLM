"""Reviewer 03 helper: print every records.jsonl declaration carrying one of the given full names,
in file order (the build's premise_universe takes the FIRST one carrying a pp_type). Read-only.

usage: python rec.py NAME [NAME ...]    (env FIELDS=stmt,proof,pp,sep  to choose what to print)
"""
import json, os, subprocess, sys

names = sys.argv[1:]
fields = os.environ.get("FIELDS", "stmt,proof,sep").split(",")
pats = []
for n in names:
    pats += ["-e", json.dumps({"full_name": n})[1:-1]]  # '"full_name": "X"'
p = subprocess.run(["grep", "-F", "-n", *pats, "/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl"],
                   capture_output=True, text=True)
seen = {n: 0 for n in names}
for line in p.stdout.splitlines():
    ln, _, body = line.partition(":")
    for d in json.loads(body).get("decls") or ():
        if d.get("full_name") in seen:
            n = d["full_name"]
            seen[n] += 1
            print(f"=== {n}  #{seen[n]}  line {ln}  module={d.get('module')}  keyword={d.get('keyword')}  "
                  f"has_pp_type={bool(d.get('pp_type'))}  decl_start={d.get('decl_start')}  file={d.get('file')}")
            if "stmt" in fields:
                print("  stmt_source:", repr(d.get("stmt_source")))
            if "proof" in fields:
                print("  proof_source:", repr((d.get("proof_source") or "")[:600]))
            if "sep" in fields:
                print("  value_sep:", repr(d.get("value_sep")), " prefix_source:", repr(d.get("prefix_source")))
            if "pp" in fields:
                print("  pp_type:", repr((d.get("pp_type") or "")[:600]))
for n, k in seen.items():
    if not k:
        print(f"=== {n}: NO RECORD")
