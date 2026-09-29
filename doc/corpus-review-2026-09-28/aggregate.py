"""Aggregate the hand-review JSONL: verdicts, severities and defect codes by role, with Wilson 95%
intervals, plus role-weighted corpus estimates (weights = each role's share of corpus_v5c's rows)."""
import json, glob, math, sys
from collections import Counter, defaultdict

ROLE_SHARE = {"library (mathlib)": 193253, "solution_helper (local lemma in a P2M solution file)": 430695,
              "solution (FLT/P2M flagship)": 28313, "theorem_shim (FLT Theorems.*)": 29018,
              "definition_support (FLT Definitions.*)": 16114}
N = sum(ROLE_SHARE.values())
def wilson(k, n, z=1.96):
    if n == 0: return (float("nan"),) * 2
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - r) / d, (c + r) / d)
rows, bad = [], 0
for p in sorted(glob.glob("/data/scmd/scratch/v5c-review/results/batch_*.jsonl")):
    for line in open(p, encoding="utf-8"):
        line = line.strip()
        if not line: continue
        try: rows.append(json.loads(line))
        except json.JSONDecodeError: bad += 1
seen = {}
for r in rows: seen[r["row"]] = r        # last write wins if a reviewer re-appended
rows = list(seen.values())
print(f"rows reviewed {len(rows)} (unparseable lines {bad})")
by_role = defaultdict(list)
for r in rows:
    role = next((k for k in ROLE_SHARE if k.split(" ")[0] in (r.get("role") or "")), r.get("role"))
    by_role[role].append(r)
def codes(r): return {d.get("code", "?").split(":")[0].strip() for d in (r.get("defects") or [])}
all_codes = Counter(c for r in rows for c in codes(r))
print("\nverdicts by role")
for role, rs in by_role.items():
    v = Counter(r.get("verdict") for r in rs); s = Counter(r.get("severity") for r in rs)
    print(f"  {role[:40]:40s} n={len(rs):3d} verdict={dict(v)} severity={dict(s)}")
print("\ndefect codes: rows carrying the code, by role (and role-weighted corpus estimate)")
roles = list(by_role)
for code, _ in all_codes.most_common():
    parts, est = [], 0.0
    for role in roles:
        rs = by_role[role]; k = sum(1 for r in rs if code in codes(r))
        parts.append(f"{k}/{len(rs)}")
        if role in ROLE_SHARE and rs: est += ROLE_SHARE[role] / N * k / len(rs)
    print(f"  {code:16s} total {all_codes[code]:3d}  " + "  ".join(parts) + f"  weighted≈{est:.3f}")
print("\ncheck status counts (defect / unsure) over all rows")
for c in [f"C{i}" for i in range(1, 11)]:
    st = Counter((r.get("checks") or {}).get(c, {}).get("status") for r in rows)
    print(f"  {c}: {dict(st)}")
own = Counter(r.get("target_begins_with_own_name") for r in rows); print("\ntarget begins with own name:", dict(own))
cn = [r.get("concepts") or {} for r in rows]
tc = sum(int(c.get("n_concepts") or 0) for c in cn); tb = sum(int(c.get("n_by_name_only") or 0) for c in cn)
print(f"concepts: {tc} total, {tb} by name/type only ({tb / max(tc, 1):.3f})")
pe = sum(len(r.get("pointer_errors") or []) for r in rows); print("pointer errors listed:", pe)
sc = Counter(s.get("kind") for r in rows for s in (r.get("spelled_constants") or []))
print("spelled constants listed by kind:", dict(sc))
json.dump({"n": len(rows), "codes": all_codes, "by_role": {k: len(v) for k, v in by_role.items()}},
          open("/data/scmd/scratch/v5c-review/aggregate.json", "w"), indent=1)
