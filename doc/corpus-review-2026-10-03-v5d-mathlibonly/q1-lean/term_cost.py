"""What serving the stored kernel term costs, against the print served today.
Over the ok rows of v5d-mathlibonly (258bae4d). Streams the release; no Lean, no DAG load.
  print_chars : length of the served statement text (text/renders.jsonl, form stmt)
  term_tree   : rows.jsonl sizes.statement_tree - nodes of the exact kernel term, sharing expanded
  term_nodes  : rows.jsonl sizes.statement_nodes - distinct nodes (what a shared encoding needs)
  refs_stmt   : distinct constants the statement term uses (references with side 1 or 3), by role
"""
import json, statistics, sys
from collections import Counter
R = "/data/scmd/scratch/v5d/ml-review/release"
ok = {}
for line in open(f"{R}/text/rows.jsonl"):
    t = json.loads(line)
    if t["status"] == "ok":
        ok[t["row"]] = t["c"]
stmt = {}
for line in open(f"{R}/text/renders.jsonl"):
    if '"form":"stmt"' not in line:
        continue
    r = json.loads(line)
    stmt[r["c"]] = (len(r["text"]), r["level"], r["status"])
pc, tt, tn, rs = [], [], [], []
roles = Counter()
per_row_roles = []
for line in open(f"{R}/rows.jsonl"):
    r = json.loads(line)
    if r["row"] not in ok:
        continue
    c = ok[r["row"]]
    if c not in stmt:
        continue
    s = r["sizes"]
    pc.append(stmt[c][0]); tt.append(s["statement_tree"]); tn.append(s["statement_nodes"])
    refs = [(cid, role) for cid, role, side in r["references"] if side in (1, 3)]
    rs.append(len(refs))
    rc = Counter(role for _, role in refs)
    roles.update(rc)
    per_row_roles.append(rc)
def q(xs, p):
    xs = sorted(xs); return xs[min(len(xs) - 1, int(p * len(xs)))]
def line(name, xs):
    return f"{name:12s} n={len(xs):,} median={q(xs,.5):,} p90={q(xs,.9):,} p99={q(xs,.99):,} max={max(xs):,} mean={statistics.fmean(xs):,.1f}"
out = [line("print_chars", pc), line("term_tree", tt), line("term_nodes", tn), line("refs_stmt", rs)]
ratio = [a / b for a, b in zip(tt, pc) if b]
out.append(f"term_tree/print_chars median={q(ratio,.5):.3f} p90={q(ratio,.9):.3f}")
tot = sum(roles.values())
out.append("statement-side references by role: " + ", ".join(f"{k} {v:,} ({v/tot:.1%})" for k, v in roles.most_common()))
mach = [sum(rc[k] for k in ("instance", "projection", "class")) for rc in per_row_roles]
out.append(line("refs_machinery(instance+projection+class)", mach))
print("\n".join(out))
json.dump({"print_chars": [q(pc,p) for p in (.5,.9,.99)], "term_tree": [q(tt,p) for p in (.5,.9,.99)],
           "term_nodes": [q(tn,p) for p in (.5,.9,.99)], "refs_stmt": [q(rs,p) for p in (.5,.9,.99)],
           "roles": dict(roles), "n": len(pc)}, open("/data/scmd/scratch/v5d/ml-review/q1-lean/term_cost.json", "w"), indent=1)
