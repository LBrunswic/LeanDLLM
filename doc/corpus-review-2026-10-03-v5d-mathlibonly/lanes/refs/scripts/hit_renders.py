"""Join every NC-11 TARGET hit (nc11/hits.jsonl) to its statement render (text/renders.jsonl), so each
hit can be classified from the render's own spans. Streams both files; keeps only the hit rows' renders.

Output: out/hit_renders.jsonl, one line per target hit: the hit, the render's text, level, status,
every span, and the spans overlapping a +-60 character window around the hit.
"""
import json, re, sys
REL = "/data/scmd/scratch/v5d/ml-review/release"
NC = "/data/scmd/scratch/v5d/ml-review/nc11/hits.jsonl"
OUT = "/data/scmd/scratch/v5d/ml-review/lanes/refs/out/hit_renders.jsonl"

hits = [json.loads(l) for l in open(NC, encoding="utf-8")]
thits = [h for h in hits if h["part"] == "target"]
rows = {h["row"] for h in thits}
want = {}  # (c, form) -> row
row_c = {}
with open(f"{REL}/text/rows.jsonl", encoding="utf-8") as fh:
    for i, line in enumerate(fh):
        if i not in rows:
            continue
        t = json.loads(line)
        assert t["row"] == i
        row_c[i] = (t["c"], t["stmt"])
        want[(t["c"], t["stmt"])] = i
pre = re.compile(r'^\{"c":(\d+),')
got = {}
with open(f"{REL}/text/renders.jsonl", encoding="utf-8") as fh:
    for line in fh:
        m = pre.match(line)
        c = int(m.group(1))
        if not any((c, f) in want for f in ("stmt", "sig")):
            continue
        r = json.loads(line)
        if (r["c"], r["form"]) in want:
            got[(r["c"], r["form"])] = r
print("hit rows", len(rows), "renders found", len(got), file=sys.stderr)
with open(OUT, "w", encoding="utf-8") as out:
    for h in thits:
        r = got[row_c[h["row"]]]
        text = r["text"]
        s, e = h["start"], h["start"] + len(h["token"])
        assert text[s:e] == h["token"], (h, text[s:e])
        near = [sp for sp in r["spans"] if sp[1] > s - 60 and sp[0] < e + 60]
        cover = [sp for sp in r["spans"] if sp[0] <= s and e <= sp[1]]
        out.write(json.dumps({**h, "c": r["c"], "form": r["form"], "level": r["level"],
                              "rstatus": r["status"], "text": text, "spans": r["spans"],
                              "locals": r["locals"], "near": near, "cover": cover},
                             ensure_ascii=False) + "\n")
print("wrote", len(thits), file=sys.stderr)
