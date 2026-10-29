"""Article 12: the depth-2 closure of 20 seeded rows through the stored graph (`Database.closure`,
the reader's own function, default graph `type+ctor`), with its cost, and three sanity checks:

1. depth 1 is the row's own constant;
2. depth 2 equals the row's statement-side kernel references (rows.jsonl `references`, side 1 or 3)
   — two stored artifacts computed by different code that must agree;
3. depth 2 recomputed INDEPENDENTLY here from a streamed projection of constants.jsonl (type_refs,
   refs of internal constants, is_internal), without the reader's code;
and how much of depth 2 the statement's text shows (spans of its stmt render).
"""
import json
import random
import resource
import sys
import time

sys.path.insert(0, "/home/maxbrain/scmd-bench-v5d-reader/reader")
sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/lanes/renders/scripts")
from lib import OUT, REL, jsonl, rss_mb  # noqa: E402
from scmdb_reader import Database  # noqa: E402

rng = random.Random(20261003)
n_rows = 254161
pick = sorted(rng.sample(range(n_rows), 20))
rows = {}
for i, r in enumerate(jsonl(REL / "rows.jsonl")):
    if i in pick:
        rows[i] = {"const": r["const"], "name": r["name"], "references": r["references"]}
    if i > pick[-1]:
        break
# the statement render's span constants, for the 20
want = {r["const"] for r in rows.values()}
spans = {}
for r in jsonl(REL / "text" / "renders.jsonl"):
    if r["c"] in want:
        spans.setdefault(r["c"], {})[r["form"]] = ({sp[3] for sp in r["spans"] if sp[3] is not None}, r["status"], r["level"])
print("rows picked", pick, "rss", rss_mb(), flush=True)

# independent projection: type_refs for all, refs for internal ones, is_internal, kind, name parent
t0 = time.time()
TR, INT, REFS = {}, bytearray(), {}
seeds = {r["const"] for r in rows.values()}
for c in jsonl(REL / "constants.jsonl"):
    INT.append(1 if c["is_internal"] else 0)
    if c["id"] in seeds:
        TR[c["id"]] = c["type_refs"]
    if c["is_internal"]:
        REFS[c["id"]] = c["refs"]
t_proj = time.time() - t0
print("projection", round(t_proj, 1), "s rss", rss_mb(), flush=True)


def non_internal(ids, memo):
    out = set()
    for x in ids:
        if not INT[x]:
            out.add(x)
            continue
        if x not in memo:
            acc, seen, st = set(), {x}, list(REFS[x])
            while st:
                y = st.pop()
                if y in seen:
                    continue
                seen.add(y)
                if INT[y]:
                    st.extend(REFS[y])
                else:
                    acc.add(y)
            memo[x] = acc
        out |= memo[x]
    return out


# the reader's closure
t0 = time.time()
db = Database(REL)
res = []
first = None
for i in pick:
    r = rows[i]
    c = r["const"]
    q0 = time.time()
    d = db.closure([c], k=2)
    dt = time.time() - q0
    if first is None:
        first = round(time.time() - t0, 1)
    d1 = {x for x, k in d.items() if k == 1}
    d2 = {x for x, k in d.items() if k == 2}
    R1 = {x for x, role, side in r["references"] if side in (1, 3)}
    # independent depth 2 (a theorem has no constructors; type+ctor adds ctors only for inductives)
    memo = {}
    ind2 = non_internal(set(TR[c]) - {c}, memo) - {c}
    sp = spans.get(c, {})
    form = "stmt" if "stmt" in sp else ("sig" if "sig" in sp else None)
    shown = sp[form][0] if form else set()
    res.append({"row": i, "const": c, "name": r["name"], "depth1_is_seed": d1 == {c},
                "n_depth2": len(d2), "depth2_equals_statement_refs": d2 == R1,
                "only_in_closure": len(d2 - R1), "only_in_refs": len(R1 - d2),
                "independent_equal": d2 == ind2,
                "render_form": form, "render_status": sp[form][1] if form else None,
                "render_level": sp[form][2] if form else None,
                "depth2_shown_in_text": len(d2 & shown), "query_ms": round(1000 * dt, 2)})
    print(res[-1], flush=True)
total = round(time.time() - t0, 1)
out = {"picked_rows": pick, "results": res,
       "first_query_including_load_s": first, "all_20_s": total,
       "projection_s": round(t_proj, 1), "peak_rss_mb": rss_mb(),
       "ru_maxrss_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024}
json.dump(out, open(OUT / "closure_check.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "results"}))
