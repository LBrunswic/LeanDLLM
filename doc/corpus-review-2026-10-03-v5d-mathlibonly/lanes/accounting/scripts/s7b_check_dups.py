"""s7b — sanity check of s7's kernel duplicate groups: for a few groups, print each row's statement and
proof expr ids, their alpha and merkle digests, and the DAG tags at those ids."""
import json, mmap
from pathlib import Path
REL = Path("/data/scmd/scratch/v5d/ml-review/release")
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/accounting/out")
G = [json.loads(l) for l in open(OUT / "dup_groups.jsonl")]
want = {}
for g in G[:3] + [g for g in G if g["kind"] == "kernel_alpha_stmt_proof" and len(g["rows"]) == 2][:3]:
    for r in g["rows"][:4]:
        want[r] = g["names"][g["rows"].index(r)]
fa, fm, ft = open(REL / "dag/alpha.b16", "rb"), open(REL / "dag/merkle.b16", "rb"), open(REL / "dag/tag.u8", "rb")
alpha = mmap.mmap(fa.fileno(), 0, access=mmap.ACCESS_READ)
merkle = mmap.mmap(fm.fileno(), 0, access=mmap.ACCESS_READ)
tag = mmap.mmap(ft.fileno(), 0, access=mmap.ACCESS_READ)
with open(REL / "rows.jsonl", "rb") as fh:
    for k, line in enumerate(fh):
        if k in want:
            r = json.loads(line)
            s, p = r["statement"], r["proof"]
            print(k, r["name"], "stmt", s, alpha[16*s:16*s+16].hex()[:12], merkle[16*s:16*s+16].hex()[:12], tag[s],
                  "| proof", p, alpha[16*p:16*p+16].hex()[:12], merkle[16*p:16*p+16].hex()[:12], tag[p])
