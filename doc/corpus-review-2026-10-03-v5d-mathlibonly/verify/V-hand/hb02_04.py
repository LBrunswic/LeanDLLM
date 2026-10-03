"""HB-02 markers and HB-04 spanless binder tokens, recomputed over served statements."""
import json, collections
R = "/data/scmd/scratch/v5d/ml-review/release"
ok = {}
with open(f"{R}/text/rows.jsonl") as f:
    for line in f:
        t = json.loads(line)
        if t["status"] == "ok":
            ok[t["c"]] = t["stmt"]
TOK = ["∑", "∏", "⨆", "⨅", "⋂", "⋃", "∃", "∉", "⊆"]
tot = collections.Counter(); spanless = collections.Counter(); rows_spanless = collections.Counter()
univ = 0; scmdb = 0
with open(f"{R}/text/renders.jsonl") as f:
    for line in f:
        r = json.loads(line)
        if r["c"] not in ok or r["form"] != ok[r["c"]]:
            continue
        txt = r["text"] or ""
        if ".{" in txt:
            univ += 1
        if "x_scmdb" in txt:
            scmdb += 1
        cov = [(s, e) for s, e, k, c, p in r["spans"] if c is not None]
        seen = set()
        for tk in TOK:
            i = txt.find(tk)
            while i >= 0:
                # a following prime makes it another notation (∑', ∏'); ⋃₀ / ⋂₀ too
                nxt = txt[i + 1:i + 2]
                if not (tk in "∑∏" and nxt == "'") and not (tk in "⋃⋂" and nxt == "₀"):
                    tot[tk] += 1
                    if not any(s <= i < e for s, e in cov):
                        spanless[tk] += 1
                        seen.add(tk)
                i = txt.find(tk, i + 1)
        for tk in seen:
            rows_spanless[tk] += 1
print("statements with .{ :", univ, " with x_scmdb:", scmdb)
for tk in TOK:
    print(tk, "spanless/total tokens:", spanless[tk], "/", tot[tk], " statements:", rows_spanless[tk])
