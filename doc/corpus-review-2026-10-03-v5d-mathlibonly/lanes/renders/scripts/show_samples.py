"""Pretty-print the seeded reservoir samples with each constant's name, kind and module."""
import json, sys
sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/lanes/renders/scripts")
from lib import Names, constproj, structures, ckind, OUT
N = Names(); C = constproj(); S = structures(C, N)
for src in ("samples_level", "samples_status"):
    out = open(OUT / f"{src}.md", "w")
    cur = None
    for line in open(OUT / f"{src}.jsonl"):
        r = json.loads(line)
        if r["stratum"] != cur:
            cur = r["stratum"]; out.write(f"\n\n# {cur}\n")
        c = r["c"]
        out.write(f"\n## c={c} {N.joined(C['name'][c])}  [{ckind(C, c, S)}; {C['module'][c]}]  L{r['level']} {r['status']} n={r['n']} spans={r['nspans']}/{r['nconst']}\n")
        out.write(f"tries: {r['tries']}\n")
        if r["err"]:
            out.write(f"err: {r['err']}\n")
        out.write("```\n" + r["text"][:2500] + ("\n…[truncated]" if len(r["text"]) > 2500 else "") + "\n```\n")
    out.close()
print("ok")
