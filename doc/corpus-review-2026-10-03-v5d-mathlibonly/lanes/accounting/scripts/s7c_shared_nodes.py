"""s7c — rows that share their statement AND proof expression ids: what constant the proof is, what
the text layer says about each row, and the decl that binds it."""
import json, collections
from pathlib import Path
REL = Path("/data/scmd/scratch/v5d/ml-review/release")
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/accounting/out")
F = [open(REL / f"dag/f{k}.i64", "rb") for k in range(5)]
tagf = open(REL / "dag/tag.u8", "rb")
def field(k, e):
    F[k].seek(8 * e); return int.from_bytes(F[k].read(8), "little", signed=True)
def tag(e):
    tagf.seek(e); return tagf.read(1)[0]
parent, part = [0], [None]
for line in open(REL / "names.jsonl", "rb"):
    p, k, s = json.loads(line); parent.append(p); part.append(str(s))
def nm(i):
    out = []
    while i: out.append(part[i]); i = parent[i]
    return ".".join(reversed(out))
by = collections.defaultdict(list)
rows = []
for k, line in enumerate(open(REL / "rows.jsonl", "rb")):
    r = json.loads(line)
    by[(r["statement"], r["proof"])].append(k)
    rows.append((r["const"], r["name"], r["module"]))
shared = {key: v for key, v in by.items() if len(v) > 1}
n_rows = sum(len(v) for v in shared.values())
stat = {}
for line in open(REL / "text/rows.jsonl", "rb"):
    t = json.loads(line); stat[t["row"]] = t["status"]
print("groups sharing (statement id, proof id):", len(shared), "rows:", n_rows)
st = collections.Counter(stat[k] for v in shared.values() for k in v)
print("their text statuses:", dict(st))
proof_kind = collections.Counter()
for (s, p), v in sorted(shared.items(), key=lambda x: -len(x[1]))[:12]:
    t = tag(p)
    pn = nm(field(0, p)) if t == 2 else f"tag{t}"
    print(len(v), "proof node:", pn, "|", [(rows[k][1], stat[k]) for k in v[:6]])
for (s, p), v in shared.items():
    proof_kind[tag(p)] += 1
print("proof node tag of shared groups:", dict(proof_kind))
json.dump({"groups": len(shared), "rows": n_rows, "statuses": dict(st),
           "examples": [[[rows[k][1] for k in v]] for v in list(shared.values())[:40]]},
          open(OUT / "s7c_shared_nodes.json", "w"), indent=1, ensure_ascii=False)
