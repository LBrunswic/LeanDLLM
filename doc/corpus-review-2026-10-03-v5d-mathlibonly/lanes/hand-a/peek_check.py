"""Print the `check` records (row-check verdicts, with err) of a module's records file, for given const ids.
usage: peek_check.py <module> [<const_id> ...]   (streams text/modules/<module>.jsonl)"""
import json, sys
mod = sys.argv[1]
want = set(int(x) for x in sys.argv[2:])
with open(f"/data/scmd/scratch/v5d/ml-review/release/text/modules/{mod}.jsonl") as f:
    for line in f:
        o = json.loads(line)
        if o.get("t") == "check" and (not want or o.get("const") in want):
            print(json.dumps(o, ensure_ascii=False)[:4000])
