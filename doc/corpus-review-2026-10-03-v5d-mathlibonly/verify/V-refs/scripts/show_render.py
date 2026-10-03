"""Print chosen renders with every span (kind, const name, pos, text). Usage: show_render.py c[:form] ...
or rows: show_render.py row=80667 ... (the row's statement render). Streams renders.jsonl."""
import json, pickle, sys

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-refs/out"
T = pickle.load(open(f"{OUT}/ctab.pkl", "rb"))
want = {}
rows = {}
for a in sys.argv[1:]:
    if a.startswith("row="):
        rows[int(a[4:])] = None
    else:
        c, _, f = a.partition(":")
        want[(int(c), f or "stmt")] = None
if rows:
    with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
        for i, line in enumerate(fh):
            if i in rows:
                t = json.loads(line)
                rows[i] = t
                want[(t["c"], t["stmt"] or "sig")] = i
with open(f"{REL}/text/renders.jsonl", encoding="utf-8") as fh:
    for line in fh:
        r = json.loads(line)
        k = (r["c"], r["form"])
        if k not in want:
            continue
        txt = r["text"] or ""
        print("=" * 100)
        print(f"c={r['c']} {T[r['c']]['full']} form={r['form']} level={r['level']} status={r['status']} row={want[k]}")
        print(txt)
        print("-- spans")
        for s, e, kind, cid, pos in r["spans"]:
            if kind in ("bvar",):
                continue
            nm = T[cid]["full"] if cid is not None else ""
            print(f"  [{s},{e}) {kind:9s} pos={pos:<10} {nm:40s} {txt[s:e]!r}"[:220])
        print("-- locals", r["locals"][:40])
